// dunia.js: mesin miniatur. Aset statis digabung per bahan lalu di-instance; aset bergerak dipadatkan per simpul rig.
// Tata letak memakai denah meter: x = timur, y = utara, rot = derajat berlawanan jarum jam. Three.js: (x, tinggi, -y).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { BokehPass } from 'three/addons/postprocessing/BokehPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import * as K from '../../../models/kota/gerak/gerak.js';
export { THREE, K };

const ASET = new URL('../../../models/kota/glb_v2/', import.meta.url).href;
export const RAD = Math.PI / 180, V3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const RIG = /^(Wheel_|Steer|Hub_|Bogie|Sendi|Lipat_|Kingpin|Engkol|Pedal|Kaliper|Standar_Samping|Pinggul|Badan$|Kepala$|Lengan_|Siku_|Paha_|Lutut_|Telapak_|Kaki_|Ekor|Baling|Kemudi|Azimut|Radar|Troli|Kabel|Spreader|Boom|Tali_|Nyala_|Hitung|Palang_|Lampu_|Turbin|Lonceng|Kentongan|Katrol|Timba|Garpu|Tiang_|Untuk_|Orang_|Kepala_Kerbau|Hidrolik|Gerbang)/;
const kelas = (r) => Math.max(0, Math.min(2, r));

export class Dunia {
  constructor(R, { tingkat = 'auto', tkHidup = 'detail', bayang = 4096 } = {}) {
    this.R = R; this.tingkat = tingkat; this.tkHidup = tingkat === 'auto' ? tkHidup : tingkat; this.sc = new THREE.Scene(); this.loader = new GLTFLoader(); this.glb = new Map(); this.bahan = new Map(); this.jenis = new Map(); this.uT = { value: 0 };
    this.gerak = []; this.air = new K.Air(); this.siap = []; this.tm = V3(); this.kotak = []; this.uji = []; this.pijak = []; this.diam = []; this.peti = [];
    R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap; R.localClippingEnabled = true; R.toneMapping = THREE.NeutralToneMapping;
    const sun = this.sun = new THREE.DirectionalLight('#ffe9c9', 3.1); sun.castShadow = true; sun.shadow.mapSize.set(bayang, bayang); sun.shadow.radius = 3; sun.shadow.bias = -0.0003; sun.shadow.normalBias = 0.06; this.sc.add(sun, sun.target);
  }
  async mulai() { this.kat = await (await fetch(new URL('../model/aset.json', import.meta.url))).json(); return this; }

  // ------------------------------------------------------------ bahan dan muat
  /** Bahan yang sama dari GLB berbeda dipakai bersama; daun diberi angin halus (deterministik lewat uT). */
  #bahan(m) {
    const k = [m.name.replace(/\.\d+$/, ''), m.color?.getHexString(), m.roughness?.toFixed(2), m.metalness?.toFixed(2), m.opacity?.toFixed(2), m.side, m.map ? m.map.image?.width : 0, m.normalMap ? 1 : 0].join('|');
    if (this.bahan.has(k)) return this.bahan.get(k);
    for (const t of [m.map, m.normalMap, m.roughnessMap, m.emissiveMap]) if (t) t.anisotropy = Math.min(16, this.R.capabilities.getMaxAnisotropy());
    if (/^AL_Daun|^AL_Padi|^JL_Padi/.test(m.name)) { m.onBeforeCompile = (s) => { s.uniforms.uT = this.uT; s.vertexShader = 'uniform float uT;\n' + s.vertexShader.replace('#include <project_vertex>', `
        #ifdef USE_INSTANCING
          vec3 pw=(modelMatrix*instanceMatrix*vec4(transformed,1.)).xyz;
        #else
          vec3 pw=(modelMatrix*vec4(transformed,1.)).xyz;
        #endif
        float am=min(0.16,0.012*max(0.,transformed.y-0.3)); transformed.x+=am*sin(uT*1.7+pw.x*0.21+pw.z*0.17); transformed.z+=am*0.7*sin(uT*2.3+pw.z*0.26+pw.y*0.5);
        #include <project_vertex>`); }; m.customProgramCacheKey = () => 'angin'; }
    if (/_Rumput$/.test(m.name)) { m.color.offsetHSL(-0.022, -0.26, 0.03); // bercak ubin dilembutkan dan dicampur skala besar supaya tidak terbaca berulang
      m.onBeforeCompile = (s) => { s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', `#ifdef USE_MAP
        vec3 g1=texture2D(map,vMapUv).rgb, g2=texture2D(map,vMapUv*0.173+vec2(0.37,0.11)).rgb, g3=textureLod(map,vMapUv,7.0).rgb;
        diffuseColor.rgb*=mix(g3,g1,0.42)*mix(vec3(1.0),g2/max(g3,vec3(0.02)),0.38);
      #endif`); }; m.customProgramCacheKey = () => 'rumput'; }
    if (m.emissiveIntensity > 1.2) m.emissiveIntensity = Math.min(m.emissiveIntensity, 1.6);
    this.bahan.set(k, m); return m;
  }
  /** Salinan bahan dengan warna lain: cat = [nama bahan, warna]. */
  cat(m, c0) { if (Array.isArray(c0[0])) { for (const c of c0) { const q = this.cat(m, c); if (q !== m) return q; } return m; } const [n, w] = c0; if (m.name.replace(/\.\d+$/, '') !== n) return m; const k = `cat|${n}|${w}|${m.uuid}`; if (!this.bahan.has(k)) { const c = m.clone(); c.color.set(w); this.bahan.set(k, c); } return this.bahan.get(k); }
  nm(n) { for (const [k, m] of this.bahan) if (k.startsWith(n + '|')) return m; return null; }
  async #muat(n, tk) {
    const u = `${ASET}${this.kat[n]}/${n}_${tk}.glb`; if (!this.kat[n]) throw new Error('aset tidak ada: ' + n);
    if (!this.glb.has(u)) this.glb.set(u, this.loader.loadAsync(u).then((g) => { g.scene.updateMatrixWorld(true); g.scene.traverse((o) => { if (o.isMesh) o.material = this.#bahan(o.material); }); return g.scene; }));
    return this.glb.get(u);
  }
  #gabung(daftar) { // [{ geo, mat, m4 }] -> [{ geo, mat }] satu geometri per bahan
    const g = new Map(); for (const d of daftar) { if (!g.has(d.mat)) g.set(d.mat, []); g.get(d.mat).push(d); }
    return [...g].map(([mat, L]) => { const pakai = ['position', 'normal', 'uv'].filter((a) => L.every((d) => d.geo.attributes[a])); const gs = L.map((d) => { const q = new THREE.BufferGeometry(); for (const a of pakai) q.setAttribute(a, d.geo.attributes[a].clone()); const ix = d.geo.index ? Array.from(d.geo.index.array) : [...Array(d.geo.attributes.position.count).keys()]; if (d.m4.determinant() < 0) for (let i = 0; i < ix.length; i += 3) [ix[i], ix[i + 1]] = [ix[i + 1], ix[i]]; q.setIndex(ix); q.applyMatrix4(d.m4); return q; }); return { mat, geo: gs.length > 1 ? mergeGeometries(gs) : gs[0] }; });
  }

  // ------------------------------------------------------------ aset statis
  /** Taruh satu aset statis. tk memaksa tingkat tertentu. */
  taruh(n, x, y, rot = 0, { z = 0, s = 1, sx = 1, sy = 1, tk = null, buang = null, cat = null } = {}) {
    const k = n + '|' + (buang ?? '') + '|' + (cat ?? ''); if (!this.jenis.has(k)) this.jenis.set(k, { n, buang: buang ? new RegExp(buang) : null, cat, isi: [] });
    const m = new THREE.Matrix4().compose(V3(x, z, -y), new THREE.Quaternion().setFromAxisAngle(V3(0, 1), rot * RAD), V3(s * sx, s, s * sy)); this.jenis.get(k).isi.push({ m, tk, p: V3(x, z, -y) }); return this;
  }
  async bangunStatis() {
    const LV = this.tingkat === 'auto' ? ['semi', 'detail'] : [this.tingkat];
    await Promise.all([...this.jenis.values()].map(async (j) => {
      j.lv = {}; for (const tk of LV) {
        const a = await this.#muat(j.n, tk), L = []; a.traverse((o) => { if (!o.isMesh) return; for (let p = o; p; p = p.parent) if (j.buang?.test(K.nama(p))) return; L.push({ geo: o.geometry, mat: j.cat ? this.cat(o.material, j.cat) : o.material, m4: o.matrixWorld }); });
        const g = this.#gabung(L); if (!j.r) { const b = new THREE.Box3(); g.forEach((q) => { q.geo.computeBoundingBox(); b.union(q.geo.boundingBox); }); j.b = b; j.c = b.getCenter(V3()); j.r = b.getSize(V3()).length() / 2; }
        j.lv[tk] = g.map((q) => { const im = new THREE.InstancedMesh(q.geo, q.mat, j.isi.length); im.frustumCulled = false; im.castShadow = !q.mat.transparent; im.receiveShadow = true; im.count = 0; this.sc.add(im); return im; });
      }
      for (const i of j.isi) i.c = j.c.clone().applyMatrix4(i.m);
    })); this.lod(null);
  }
  /** Pilih tingkat detail menurut ukuran di layar (piksel jari-jari aset pada tinggi 1080). */
  lod(kam) {
    const tv = kam ? Math.tan(kam.fov * RAD / 2) : 1; let nd = 0, ns = 0;
    for (const j of this.jenis.values()) {
      const isi = {}; for (const i of j.isi) { let tk = i.tk ?? this.tingkat; if (tk === 'auto') { const px = kam ? Math.min(j.r, 9) / (Math.max(1, i.c.distanceTo(kam.position) - j.r * 0.8) * tv) * 540 : 0; i.d = px > (i.d ? 24 : 30); tk = i.d ? 'detail' : 'semi'; } if (!j.lv[tk]) tk = Object.keys(j.lv)[0]; (isi[tk] ??= []).push(i); tk === 'detail' ? nd++ : ns++; }
      for (const tk in j.lv) { const L = isi[tk] ?? []; for (const im of j.lv[tk]) { im.count = L.length; im.visible = L.length > 0; L.forEach((i, k) => im.setMatrixAt(k, i.m)); im.instanceMatrix.needsUpdate = true; } }
    } this.nd = nd; this.ns = ns;
  }

  // ------------------------------------------------------------ aset bergerak
  /** Salinan aset dengan rig utuh; mesh diam digabung ke simpul rig terdekat supaya hemat panggilan gambar. */
  async hidup(n, { tk = this.tkHidup, rig = null, klip = null } = {}) {
    const k = `padat|${n}|${tk}|${rig ?? ''}`; if (!this.glb.has(k)) this.glb.set(k, this.#muat(n, tk).then((a) => {
      const re = rig ? new RegExp(`${RIG.source}|${rig}`) : RIG, s = a.clone(true); s.updateMatrixWorld(true); const per = new Map(), buang = [];
      const pecah = (o) => o.isMesh && o.parent && o.name.startsWith(o.parent.name + '_') && /^\d+$/.test(o.name.slice(o.parent.name.length + 1)), adaRig = (o) => { let h = false; o.traverse((c) => { if (c !== o && re.test(K.nama(c)) && !pecah(c)) h = true; }); return h; };
      s.traverse((o) => { if (!o.isMesh || ((re.test(K.nama(o)) && !pecah(o)) || adaRig(o))) return; let p = o.parent; while (p !== s && !re.test(K.nama(p))) p = p.parent; while (pecah(p)) p = p.parent; if (!per.has(p)) per.set(p, []); per.get(p).push({ geo: o.geometry, mat: o.material, m4: p.matrixWorld.clone().invert().multiply(o.matrixWorld) }); buang.push(o); });
      for (const o of buang) o.removeFromParent();
      for (const [p, L] of per) for (const q of this.#gabung(L)) { const m = new THREE.Mesh(q.geo, q.mat); m.name = ''; p.add(m); }
      s.traverse((o) => { if (o.isMesh) { o.castShadow = !o.material.transparent; o.receiveShadow = true; } }); return s; }));
    const o = (await this.glb.get(k)).clone(true); if (klip) o.traverse((m) => { if (m.isMesh) { m.material = m.material.clone(); m.material.clippingPlanes = klip; m.material.clipShadows = true; m.material.side = 2; } });
    this.sc.add(o); return o;
  }
  /** Kendaraan dengan sopir atau pengendara yang pas untuknya. */
  async kendaraan(n, { isi = true, penumpang = false, tk = this.tkHidup, cat = null } = {}) {
    const o = await this.hidup(n, { tk }); this.uji.push({ n, j: 'mobil', o }); if (cat) o.traverse((m) => { if (m.isMesh) m.material = this.cat(m.material, cat); }); const kd = new K.Kendaraan(o); kd.nama = n; if (!isi) return kd; const nm = n.replace(/(^|_)([a-z])/g, (_, a, b) => a + b.toUpperCase()).replace('Mpv', 'MPV').replace('Suv', 'SUV').replace('Mobil_Taksi', 'Mobil_Sedan').replace('Mobil_Polisi', 'Mobil_Sedan');
    for (const f of ['pengendara', 'pengemudi']) { const p = await this.hidup(f, { tk }); p.removeFromParent(); for (const q of [nm, ...(penumpang ? [nm + '_Penumpang'] : [])]) { const u = K.cari(p, 'Untuk_' + q); if (!u) continue; u.position.set(0, 0, 0); u.quaternion.identity(); kd.badan.add(u); if (f === 'pengendara' && !/Penumpang|Traktor/.test(q)) kd.sopir = new K.Pengendara(u.children[0], kd); } }
    return kd;
  }
  async orang(i) { const p = await this.hidup('pejalan'); const o = K.cari(p, 'Orang_' + i); p.removeFromParent(); this.sc.add(o); o.traverse((m) => { if (m.isMesh) m.castShadow = true; }); const q = new K.Orang(o); this.uji.push({ n: 'orang_' + i, j: 'orang', o: q.akar }); return q; }

  // ------------------------------------------------------------ tanah, air, langit
  async bahanDasar() { for (const [n, f] of [['persimpangan', 1], ['rel_lurus', 1], ['dermaga', 1], ['jalan_desa', 1]]) await this.#muat(n, this.tingkat === 'auto' ? 'detail' : this.tingkat); }
  /** Lempeng tanah: [x0, y0, x1, y1], muka atas di z1, dasar di z0. */
  lempeng([x0, y0, x1, y1], z0, z1, bahan, ubin = 4) {
    const m = typeof bahan === 'string' ? (this.nm(bahan) ?? new THREE.MeshStandardMaterial({ color: bahan, roughness: 0.9 })) : bahan, g = new THREE.BoxGeometry(x1 - x0, z1 - z0, y1 - y0); g.translate((x0 + x1) / 2, (z0 + z1) / 2, -(y0 + y1) / 2);
    const p = g.attributes.position, n = g.attributes.normal, u = g.attributes.uv; for (let i = 0; i < p.count; i++) { const a = Math.abs(n.getY(i)) > 0.5; u.setXY(i, (a || Math.abs(n.getZ(i)) > 0.5 ? p.getX(i) : p.getZ(i)) / ubin, (a ? -p.getZ(i) : p.getY(i)) / ubin); }
    const o = new THREE.Mesh(g, m); o.castShadow = o.receiveShadow = true; this.sc.add(o); return o;
  }
  /** Alas maket: lapisan tanah bertingkat dan bingkai kayu tipis. */
  alas([x0, y0, x1, y1], muka, { tebal = 3.2, tanah = '#8a6a4a', batu = '#6f665c', kayu = '#3c3029' } = {}) {
    this.lempeng([x0, y0, x1, y1], muka - tebal * 0.45, muka, tanah); this.lempeng([x0 - 0.02, y0 - 0.02, x1 + 0.02, y1 + 0.02], muka - tebal, muka - tebal * 0.45, batu); this.lempeng([x0 - 1.6, y0 - 1.6, x1 + 1.6, y1 + 1.6], muka - tebal - 1.8, muka - tebal, kayu); this.dasar = muka - tebal - 1.8; this.batas = [x0, y0, x1, y1]; return this;
  }
  /** Volume air: muka bergelombang (sama persis dengan K.Air yang menggerakkan kapal) dan sisi potongan bening. */
  laut([x0, y0, x1, y1], muka, dasar, { warna = '#1f7f93', dalam = '#0f4a5e', k = 1 } = {}) {
    this.air.g.forEach((g) => { g.a *= k; }); const G = this.air.g, w = x1 - x0, h = y1 - y0, g = new THREE.PlaneGeometry(w, h, Math.min(300, Math.round(w / 0.9)), Math.min(300, Math.round(h / 0.9))); g.rotateX(-Math.PI / 2); g.translate((x0 + x1) / 2, muka, -(y0 + y1) / 2);
    const jum = (f) => G.map(f).join('+'), F = (q) => q.toFixed(6), fs = (q) => `${F(q.k)}*(${F(q.dx)}*p.x+${F(q.dz)}*p.z)-${F(q.w)}*uT+${F(q.f)}`;
    const m = new THREE.MeshPhysicalMaterial({ color: warna, roughness: 0.12, metalness: 0, transparent: true, opacity: 0.86, envMapIntensity: 0.9, specularIntensity: 0.8 });
    m.onBeforeCompile = (s) => { s.uniforms.uT = this.uT; s.vertexShader = `uniform float uT;\nfloat tinggiAir(vec3 p){return ${jum((q) => `${F(q.a)}*sin(${fs(q)})`)};}\nvec2 lereng(vec3 p){return vec2(${jum((q) => `${F(q.a * q.k * q.dx)}*cos(${fs(q)})`)},${jum((q) => `${F(q.a * q.k * q.dz)}*cos(${fs(q)})`)});}\n` + s.vertexShader.replace('#include <beginnormal_vertex>', `vec2 lr=lereng(position); vec3 objectNormal=normalize(vec3(-lr.x,1.,-lr.y));`).replace('#include <begin_vertex>', `vec3 transformed=position; transformed.y+=tinggiAir(position); vP=position;`).replace('#include <common>', '#include <common>\nvarying vec3 vP;');
      s.fragmentShader = 'uniform float uT; varying vec3 vP;\n' + s.fragmentShader.replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        { vec2 q=vP.xz; vec2 r=vec2(0.); for(int i=0;i<4;i++){ float a=float(i)*2.1+0.4; vec2 d=vec2(cos(a),sin(a)); float k=2.2+float(i)*1.35; r+=d*cos(dot(d,q)*k-uT*(1.6+float(i)*0.55)+sin(dot(d.yx,q)*0.7)*1.5)*0.045; } normal=normalize(normal+(viewMatrix*vec4(r.x,0.,r.y,0.)).xyz); }`); };
    const o = new THREE.Mesh(g, m); o.receiveShadow = true; o.renderOrder = 2; this.sc.add(o);
    const sisi = new THREE.MeshPhysicalMaterial({ color: dalam, transparent: true, opacity: 0.80, roughness: 0.18, side: 2 }), S = (a, b) => { const n = 160, P = [], I = []; for (let i = 0; i <= n; i++) { const x = a[0] + (b[0] - a[0]) * i / n, z = -(a[1] + (b[1] - a[1]) * i / n); P.push(x, dasar, z, x, muka, z); if (i < n) I.push(2 * i, 2 * i + 2, 2 * i + 1, 2 * i + 1, 2 * i + 2, 2 * i + 3); } const q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); q.setIndex(I); q.computeVertexNormals(); const t = new THREE.Mesh(q, sisi); t.renderOrder = 1; this.sc.add(t); this.gerak.push((T) => { const p = q.attributes.position; for (let i = 0; i <= n; i++) p.setY(2 * i + 1, muka + this.air.tinggi(p.getX(2 * i), p.getZ(2 * i), T)); p.needsUpdate = true; }); };
    this.sisiAir = S; this.mukaAir = muka; return o;
  }
  /** Langit studio: gradasi lembut, meja bulat, kabut tipis. warna = [atas, cakrawala, meja]. */
  langit({ atas = '#9cc4e4', bawah = '#f3e6d2', meja = '#cfc6b8', kabut = [420, 1500], arah = [-0.55, 0.62, 0.56], jangkau = 150, terang = 0.62, paparan = 1.0 } = {}) {
    const e = new THREE.Scene(), kubah = (r) => new THREE.Mesh(new THREE.SphereGeometry(r, 48, 24), new THREE.ShaderMaterial({ side: 1, depthWrite: false, fog: false, uniforms: { a: { value: new THREE.Color(atas) }, b: { value: new THREE.Color(bawah) }, s: { value: V3(...arah).normalize() } }, vertexShader: 'varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'uniform vec3 a,b,s;varying vec3 p;void main(){vec3 d=normalize(p);float h=smoothstep(-0.05,0.55,d.y);vec3 c=mix(b,a,h);c+=vec3(1.,.82,.55)*pow(max(0.,dot(d,s)),24.)*.35;gl_FragColor=vec4(c,1.);}' }));
    e.add(kubah(50)); const lt = new THREE.Mesh(new THREE.CircleGeometry(48, 48), new THREE.MeshBasicMaterial({ color: new THREE.Color(meja).multiplyScalar(0.55) })); lt.rotation.x = -Math.PI / 2; lt.position.y = -2; e.add(lt);
    const g = new THREE.PMREMGenerator(this.R); this.sc.environment = g.fromScene(e, 0.02).texture; this.sc.environmentIntensity = terang; const q = kubah(1); q.scale.setScalar(2600); q.renderOrder = -9; this.sc.add(q); this.kubah = q; this.sc.fog = new THREE.Fog(new THREE.Color(bawah).lerp(new THREE.Color(atas), 0.22), ...kabut);
    const mj = new THREE.Mesh(new THREE.CircleGeometry(2400, 96), new THREE.MeshStandardMaterial({ color: meja, roughness: 0.92 })); mj.rotation.x = -Math.PI / 2; mj.position.y = this.dasar; mj.receiveShadow = true; this.sc.add(mj); this.R.toneMappingExposure = paparan; this.arah = V3(...arah).normalize(); this.jangkau = jangkau; this.fokusBayang(V3(), jangkau);
  }
  fokusBayang(c, r) { const s = this.sun, k = s.shadow.camera; s.target.position.copy(c); s.position.copy(c).addScaledVector(this.arah, 420); s.target.updateMatrixWorld(); k.left = k.bottom = -r; k.right = k.top = r; k.near = 60; k.far = 900; k.updateProjectionMatrix(); }

  // ------------------------------------------------------------ jalan waktu dan gambar
  waktu(t) { this.t = t; this.uT.value = t; for (const f of this.gerak) f(t); }
  pasca(kam, W, H) {
    const rt = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 }), c = this.cp = new EffectComposer(this.R, rt); this.kam = kam; c.addPass(this.rp = new RenderPass(this.sc, kam));
    const ao = this.ao = new GTAOPass(this.sc, kam, W, H); ao.updateGtaoMaterial({ radius: 2.6, distanceExponent: 1.4, thickness: 2, scale: 1.25, samples: 12, screenSpaceRadius: false }); ao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 6, radiusExponent: 1.5, rings: 2, samples: 12 }); ao.blendIntensity = 0.85; c.addPass(ao);
    this.bk = new BokehPass(this.sc, kam, { focus: 100, aperture: 0.00002, maxblur: 0.006 }); c.addPass(this.bk); c.addPass(this.bl = new UnrealBloomPass(new THREE.Vector2(W, H), 0.22, 0.5, 2.75)); c.addPass(new OutputPass()); c.setSize(W, H); return this;
  }
  ukuran(W, H) { this.cp.setPixelRatio(1); this.cp.setSize(W, H); }
}
