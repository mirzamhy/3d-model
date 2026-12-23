// Lembar potret: tiap petak = satu GLB dari satu sudut, atau satu foto acuan. Dipanggil lewat window.lembar(tugas).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const R = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap; R.toneMapping = THREE.NeutralToneMapping; R.toneMappingExposure = 1.0;
const sc = new THREE.Scene(); sc.background = new THREE.Color('#d3d8dc');

// studio: langit lembut + tiga softbox, supaya pantulan bodi terbaca
{ const e = new THREE.Scene(), box = (w, h, x, y, z, k) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(k, k, k), side: 2 })); m.position.set(x, y, z); m.lookAt(0, 0, 0); e.add(m); };
  const dome = new THREE.Mesh(new THREE.SphereGeometry(50, 32, 16), new THREE.ShaderMaterial({ side: 1, vertexShader: 'varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying vec3 p;void main(){float h=p.y;vec3 c=mix(vec3(.78,.84,.9),vec3(.42,.56,.78),smoothstep(0.,.8,h));c=mix(vec3(.36,.35,.34),c,smoothstep(-.06,.03,h));gl_FragColor=vec4(c*.95,1.);}' }));
  e.add(dome); box(26, 9, 0, 24, 6, 5.5); box(12, 20, -28, 12, 10, 2.6); box(10, 16, 26, 10, -14, 2.2);
  const g = new THREE.PMREMGenerator(R); sc.environment = g.fromScene(e, 0.02).texture; sc.environmentIntensity = 0.72; }
const sun = new THREE.DirectionalLight('#fff3e2', 2.6); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.radius = 4; sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.02; sc.add(sun, sun.target);
const floor = new THREE.Mesh(new THREE.CircleGeometry(1, 64), new THREE.MeshStandardMaterial({ color: '#b9bfc4', roughness: 0.95, envMapIntensity: 0.6 })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; sc.add(floor);
const cam = new THREE.PerspectiveCamera(24, 1, 0.1, 2000), holder = new THREE.Group(); sc.add(holder);
const loader = new GLTFLoader(), cache = new Map();
const load = async (u) => { if (!cache.has(u)) { if (cache.size > 5) { const [k, o] = cache.entries().next().value; o.traverse((m) => { m.geometry?.dispose(); for (const t of [].concat(m.material ?? [])) t.dispose(); }); cache.delete(k); } const g = await loader.loadAsync(u + '?' + Date.now()); g.scene.traverse((o) => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; o.userData.asli = o.material; for (const m of [].concat(o.material)) { if (m.transparent) o.castShadow = false; for (const k of ['map', 'normalMap']) if (m[k]) m[k].anisotropy = Math.min(16, R.capabilities.getMaxAnisotropy()); } } }); cache.set(u, g.scene); } return cache.get(u); };

const clay = new THREE.MeshStandardMaterial({ color: '#c9c4bd', roughness: 0.85, side: 2 }), wire = new THREE.MeshBasicMaterial({ color: '#101418', wireframe: true }), dasar = new THREE.MeshStandardMaterial({ color: '#dfe3e6', roughness: 0.9, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 });
const zebra = new THREE.ShaderMaterial({ side: 2, vertexShader: 'varying vec3 n,v;void main(){vec4 q=modelMatrix*vec4(position,1.);n=normalize(mat3(modelMatrix)*normal);v=q.xyz-cameraPosition;gl_Position=projectionMatrix*viewMatrix*q;}', fragmentShader: 'varying vec3 n,v;void main(){vec3 m=normalize(n);if(!gl_FrontFacing)m=-m;vec3 r=reflect(normalize(v),m);float s=sin(atan(r.y,length(r.xz))*26.);float w=fwidth(s);gl_FragColor=vec4(vec3(mix(.03,.95,smoothstep(-w,w,s))),1.);}' });
const SUDUT = { tiga: [35, 14], tigab: [145, 14], samping: [90, 2], sampingk: [-90, 2], depan: [0, 2], belakang: [180, 2], atas: [0, 89], atas3: [40, 42], bawah: [35, -20], rendah: [28, 5], tinggi: [45, 30] };

async function petak(t, W, H) {
  const [src, view = 'tiga', mode = 'pbr', zoom = '1', geser = ''] = t.split('@');
  if (/\.(jpe?g|png)$/i.test(src)) { const i = new Image(); i.src = src; await i.decode(); return i; }
  const [berkas, untuk, belok = '0'] = src.split('#'), o = await load(berkas); holder.clear(); holder.add(o); o.updateMatrixWorld(true);
  if (untuk) { // pengendara atau pengemudi di kendaraannya: "glb_v2/kendaraan/motor_matik_detail.glb#Motor_Matik#12,7" (angka = jari-jari tikungan, laju)
    const K = await import('../gerak/gerak.js'), tk = berkas.match(/_(detail|semi|sederhana)\.glb/)[1], file = ['pengendara', 'pengemudi'].map((n) => `../glb_v2/orang/${n}_${tk}.glb`);
    if (!o.userData.isi) { o.userData.isi = []; for (const x of file) { const p = await load(x); for (const n of untuk.split('+')) { const u = K.cari(p, 'Untuk_' + n); if (u) { const c = u.clone(true); c.traverse((m) => { if (m.isMesh) m.userData.asli = m.material; }); c.position.set(0, 0, 0); c.quaternion.identity(); const kd = (o.userData.kd ??= new K.Kendaraan(o)); kd.badan.add(c); o.userData.isi.push(/pengendara/.test(x) && !/Penumpang|Traktor/.test(n) ? new K.Pengendara(c.children[0], kd) : null); } } } }
    const kd = o.userData.kd; if (belok !== '0') { const [rr, v] = belok.split(',').map(Number); kd.pasang(new K.Lintasan([[-rr, rr], [rr, rr], [rr, -rr], [-rr, -rr]], { r: rr, tutup: true, halus: 0 })); kd.pose(rr * 3, v); }
    o.updateMatrixWorld(true); o.userData.isi.forEach((p) => p?.pose()); o.updateMatrixWorld(true); }
  const [az, el] = SUDUT[view] ?? view.split(',').map(Number);
  const extra = []; o.traverse((m) => { if (!m.isMesh || m.userData.garis) return; m.material = mode === 'clay' ? clay : mode === 'zebra' ? zebra : mode === 'wire' ? dasar : m.userData.asli; if (mode === 'wire') { const l = new THREE.Mesh(m.geometry, wire); l.userData.garis = true; extra.push([m, l]); } });
  extra.forEach(([m, l]) => m.add(l));
  const b = new THREE.Box3().setFromObject(o), c = b.getCenter(new THREE.Vector3()), s = b.getSize(new THREE.Vector3()), rad = s.length() / 2;
  if (geser) { const g = geser.split(',').map(Number); c.set(g[0], g[1], g[2]); }
  const a = THREE.MathUtils.degToRad(180 - az), e = THREE.MathUtils.degToRad(el), dir = new THREE.Vector3(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e));
  cam.aspect = W / H; cam.up.set(0, 1, 0); if (el > 85) cam.up.set(0, 0, -1);
  cam.position.copy(c).addScaledVector(dir, rad * 6); cam.lookAt(c); cam.updateMatrixWorld(); cam.updateProjectionMatrix();
  // jarak pas: proyeksikan delapan sudut kotak pembatas
  const inv = cam.matrixWorld.clone().invert(), tv = Math.tan(THREE.MathUtils.degToRad(cam.fov / 2)), th = tv * cam.aspect; let d = 0, q = new THREE.Vector3();
  for (let i = 0; i < 8; i++) { q.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).applyMatrix4(inv); const z = q.z + rad * 6; d = Math.max(d, Math.abs(q.x) / th + z, Math.abs(q.y) / tv + z); }
  if (geser) d = rad * 2.6; d *= 1.08 / Number(zoom); cam.position.copy(c).addScaledVector(dir, d); cam.near = Math.max(0.02, d - rad * 3); cam.far = d + rad * 12; cam.updateProjectionMatrix();
  floor.scale.setScalar(rad * 30); floor.position.set(c.x, Math.min(b.min.y, 0) - 0.002, c.z); floor.visible = el > -5; sc.fog = new THREE.Fog('#d3d8dc', d + rad * 2, d + rad * 11);
  sun.position.copy(c).add(new THREE.Vector3(Math.sin(a + 0.75), 1.25, Math.cos(a + 0.75)).normalize().multiplyScalar(rad * 4)); sun.target.position.copy(c); const sh = sun.shadow.camera; sh.left = sh.bottom = -rad * 1.5; sh.right = sh.top = rad * 1.5; sh.near = rad; sh.far = rad * 8; sh.updateProjectionMatrix();
  const S = 2; R.setSize(W * S, H * S, false);
  if (mode === 'zebra' || mode === 'wire') R.render(sc, cam);
  else { const rt = new THREE.WebGLRenderTarget(W * S, H * S, { type: THREE.HalfFloatType, samples: 4 }), cp = new EffectComposer(R, rt); cp.setSize(W * S, H * S); cp.addPass(new RenderPass(sc, cam)); const ao = new GTAOPass(sc, cam, W * S, H * S); ao.updateGtaoMaterial({ radius: rad * 0.09, distanceExponent: 1.4, thickness: rad * 0.05, scale: 1.1, samples: 16 }); cp.addPass(ao); cp.addPass(new OutputPass()); cp.render(); cp.dispose(); rt.dispose(); ao.dispose(); }
  extra.forEach(([m, l]) => m.remove(l));
  return createImageBitmap(R.domElement);
}

window.lembar = async ({ tugas, kolom = 4, lebar = 480, tinggi = 330, label = [], mutu = 0.86 }) => {
  const c = document.createElement('canvas'), x = c.getContext('2d'); c.width = lebar * kolom; c.height = tinggi * Math.ceil(tugas.length / kolom); x.fillStyle = '#15181d'; x.fillRect(0, 0, c.width, c.height); x.imageSmoothingQuality = 'high';
  for (let i = 0; i < tugas.length; i++) { const im = await petak(tugas[i], lebar, tinggi), w = im.width, h = im.height, k = Math.min(lebar / w, tinggi / h), X = (i % kolom) * lebar, Y = Math.floor(i / kolom) * tinggi; x.drawImage(im, X + (lebar - w * k) / 2, Y + (tinggi - h * k) / 2, w * k, h * k);
    if (label[i]) { x.font = '600 15px Arial'; const m = x.measureText(label[i]).width; x.fillStyle = 'rgba(0,0,0,.62)'; x.fillRect(X + 4, Y + 4, m + 12, 22); x.fillStyle = '#fff'; x.fillText(label[i], X + 10, Y + 20); } }
  return c.toDataURL('image/jpeg', mutu).split(',')[1];
};
window.__READY__ = true;
