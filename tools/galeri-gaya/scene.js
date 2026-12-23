// Satu model, banyak gaya. window.grab(model, gaya) -> JPEG base64. Tidak memakai jam: input sama, gambar sama.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const OUT = 800, S = OUT * 2; // render 2x lalu dikecilkan
const MODELS = {
  walle: { url: '../../models/walle/walle.glb', cam: [2.35, 1.75, 3.9], at: [0, 0.76, 0], fov: 28, low: 0.085, vox: 0.034, voxKeep: ['#dc3428', '#3aa7e0', '#ffdf4d', '#ffffff'], plate: (x, z) => ((x >> 2) + (z >> 2)) & 1 ? '#c9a673' : '#c19c68', plateSide: '#8d6a45', clay: { c: 0.0085, r: 0.014, size: 1, fine: { '#f6f1e6': [0.3, 0.36, 0.017], '#ffdf4d': [0.35, 0.36, 0.014], '#ffffff': [0.5, 0.8], '#3aa7e0': [0.6, 0.8], '#dc3428': [0.5, 0.45, 0.013] } }, keepMap: false },
  skyline: { url: '../../models/skyline_r34/skyline_r34.glb', cam: [-4.6, 2.5, -7.0], at: [0.12, 0.45, -0.2], fov: 34, low: 0.125, vox: 0.062, voxKeep: ['#c9281f', '#f08a24', '#f4f7fa'], plate: (x, z) => (Math.abs(x + 0.5) > 17 && Math.abs(x + 0.5) < 19 && ((z % 12) + 12) % 12 < 7 ? '#f1efe6' : '#565b63'), plateSide: '#3a3e45', clay: { c: 0.0155, r: 0.026, size: 2.5, fine: { ["#1f5fd6"]: [1, 1.22], '#f4f7fa': [0.7, 0.9], '#c9281f': [0.7, 1], '#2c4256': [1, 0.72], '#26282d': [0.8, 1.12] } }, keepMap: true },
};

const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
renderer.setSize(S, S, false); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
document.body.append(renderer.domElement); renderer.domElement.style.width = OUT + 'px';
const env = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.03).texture;
const colorRT = new THREE.WebGLRenderTarget(S, S, { type: THREE.HalfFloatType, samples: 4 });
const normRT = new THREE.WebGLRenderTarget(S, S, { depthTexture: new THREE.DepthTexture(S, S), minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
const small = Object.assign(document.createElement('canvas'), { width: OUT, height: OUT }), ctx = small.getContext('2d');

const post = new THREE.ShaderMaterial({
  uniforms: { c: { value: colorRT.texture }, n: { value: normRT.texture }, d: { value: normRT.depthTexture }, mode: { value: 0 }, near: { value: 1 }, far: { value: 40 }, ink: { value: new THREE.Color() }, width: { value: 2 }, exposure: { value: 1 }, vig: { value: 0 }, ao: { value: 0 }, aoR: { value: 0.1 }, tanF: { value: 1 } },
  vertexShader: 'varying vec2 v; void main(){ v=uv; gl_Position=vec4(position.xy,0.,1.); }',
  fragmentShader: `
  varying vec2 v; uniform sampler2D c,n,d; uniform int mode; uniform float near,far,width,exposure,vig,ao,aoR,tanF; uniform vec3 ink;
  const float S=${S.toFixed(1)};
  float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
  float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y); }
  float dep(vec2 u){ float z=texture2D(d,u).r; return near*far/(far-z*(far-near)); }
  vec3 aces(vec3 x){ x*=exposure; return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.); }
  vec3 srgb(vec3 x){ x=clamp(x,0.,1.); return mix(x*12.92,1.055*pow(x,vec3(1./2.4))-.055,step(.0031308,x)); }
  vec3 raw(vec2 u){ return srgb(texture2D(c,u).rgb*exposure); }
  float lum(vec3 x){ return dot(x,vec3(.299,.587,.114)); }
  float edge(vec2 u,float w){ vec2 e=vec2(w/S,0.); float z=dep(u); vec3 a=texture2D(n,u).rgb*2.-1.; float r=0.;
    for(int i=0;i<4;i++){ vec2 o=i==0?e.xy:i==1?-e.xy:i==2?e.yx:-e.yx; r=max(r,smoothstep(.012,.03,abs(dep(u+o)-z)/z)); r=max(r,smoothstep(.35,.7,1.-dot(a,texture2D(n,u+o).rgb*2.-1.))); } return r; }
  float dots(vec2 p,float ang,float cell,float amt){ float s=sin(ang),k=cos(ang); vec2 q=mat2(k,-s,s,k)*p/cell; float r=length(fract(q)-.5); return smoothstep(.06,-.06,r-sqrt(clamp(amt,0.,1.))*.70); }
  float hatch(vec2 p,float ang,float gap){ float s=sin(ang),k=cos(ang); vec2 q=mat2(k,-s,s,k)*p; q.y+=vn(q*.012)*7.; float l=abs(fract(q.y/gap)-.5)*2.; return smoothstep(.62,.95,l)*(.55+.45*vn(q*vec2(.03,.2))); }
  vec3 vpos(vec2 u){ float z=dep(u); return vec3((u*2.-1.)*tanF*z,-z); }
  float occ(vec2 u){ if(texture2D(d,u).r>.9999) return 0.; vec3 P=vpos(u),N=normalize(texture2D(n,u).rgb*2.-1.); float a=0.,r0=h(gl_FragCoord.xy)*6.283; for(int i=0;i<40;i++){ float f=(float(i)+.5)/40.,t=float(i)*2.39996+r0; vec3 q=normalize(vec3(cos(t)*sqrt(1.-f*f),sin(t)*sqrt(1.-f*f),f)+N*1.02-vec3(0.,0.,0.)); q*=sign(dot(q,N)); vec3 X=P+N*aoR*.03+q*aoR*(.12+.88*fract(f*7.3)); vec2 w=X.xy/(-X.z*tanF)*.5+.5; float z=dep(w); a+=step(z+aoR*.02,-X.z)*smoothstep(2.2,.6,abs(P.z+z)/aoR); } return a/40.; }
  void main(){ vec2 p=v*S; vec3 o;
    if(mode==0){ vec3 q=texture2D(c,v).rgb; if(ao>0.){ float k=clamp(1.-occ(v)*ao,0.,1.); q*=pow(vec3(k),vec3(1.,1.08,1.14)); } o=srgb(aces(q)); }
    else if(mode==1) o=mix(raw(v),ink,edge(v,width));
    else if(mode==2){ vec3 q=raw(v); q=floor(q*5.+.5)/5.; float l=lum(raw(v)); o=mix(q,q*vec3(.30,.28,.42),dots(p,.6,13.,(.62-l)*1.5)); o=mix(o,vec3(.07,.06,.09),edge(v,width)); }
    else if(mode==3){ vec2 w=v+vec2(vn(p*.018)-.5,vn(p*.018+40.)-.5)*3./S; float l=lum(raw(w)); vec3 paper=vec3(.955,.94,.905)-.05*vn(p*.45); float k=0.;
      k=max(k,hatch(p,.75,11.)*smoothstep(.80,.55,l)*.65); k=max(k,hatch(p,-.55,11.)*smoothstep(.52,.32,l)*.8); k=max(k,hatch(p,1.6,8.)*smoothstep(.30,.12,l)); k=max(k,edge(w,width)*(.7+.3*vn(p*.06))); o=mix(paper,vec3(.17,.16,.18),k*.9); }
    else if(mode==4){ vec2 g=abs(fract(p/80.)-.5); float gr=smoothstep(.488,.5,max(g.x,g.y))*.16; vec2 g2=abs(fract(p/400.)-.5); gr+=smoothstep(.4965,.5,max(g2.x,g2.y))*.22; o=vec3(.045,.17,.36)+gr*vec3(.6,.8,1.)+vec3(.05,.08,.10)*lum(raw(v)); o=mix(o,vec3(.88,.95,1.),edge(v,width)); }
    else if(mode==5){ float best=9.; vec3 m=vec3(0.); vec2 j=(vec2(vn(p*.02),vn(p*.02+9.))-.5)*10.; for(int q=0;q<4;q++){ vec2 sg=vec2(q==0||q==2?-1.:1.,q<2?-1.:1.); vec3 a=vec3(0.),b=vec3(0.); for(int i=0;i<6;i++) for(int k=0;k<6;k++){ vec3 s=raw(v+(j+sg*vec2(float(i),float(k))*2.6)/S); a+=s; b+=s*s; } a/=36.; b=abs(b/36.-a*a); float t=b.r+b.g+b.b; if(t<best){best=t;m=a;} }
      float pg=vn(p*.32)*.6+vn(p*.11)*.4; m=mix(vec3(lum(m)),m,1.45); o=mix(clamp(m,0.,1.),vec3(1.,.985,.95),.16+.22*vn(p*.006))*(1.03-.09*pg); o=mix(o,o*.55,edge(v+j/S,1.5)*.45); }
    else if(mode==6){ float r=smoothstep(.20,.52,abs(v.y-.52))*15.; vec3 a=vec3(0.); for(int i=0;i<48;i++){ float f=float(i),g=f*2.39996; a+=min(texture2D(c,v+vec2(cos(g),sin(g))*sqrt(f/48.)*r*2./S).rgb,vec3(4.)); } o=srgb(aces(a/48.)); float l=lum(o); o=mix(vec3(l),o,1.28); }
    else if(mode==7){ float px=S/150.; vec2 b=floor(p/px); vec2 u=(b+.5)*px/S; vec3 q=raw(u); float e=max(edge(u,px*.8),0.); vec2 m=mod(b,4.); vec2 b1=mod(m,2.),b2=floor(m/2.); float by=(4.*mod(2.*b1.x+3.*b1.y,4.)+mod(2.*b2.x+3.*b2.y,4.))/16.-.47; if(texture2D(d,u).r>.9999) by=0.; o=floor(clamp(q+by*.10,0.,1.)*7.+.5)/7.; o=mix(o,o*.35,e*.75); }
    else { vec3 q=texture2D(c,v).rgb; float sl=.72+.28*step(.42,fract(p.y/9.)); o=srgb(vec3(.004,.012,.022)+q*sl)+edge(v,width)*vec3(.35,.95,1.)*.75; }
    float r=length(v-.5); o*=1.-vig*smoothstep(.32,.78,r); gl_FragColor=vec4(o,1.); }`,
});
const quad = new THREE.Scene(); quad.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), post)); quad.children[0].frustumCulled = false;
const flatCam = new THREE.Camera(), normalMat = new THREE.MeshNormalMaterial({ side: THREE.DoubleSide });

// ---- warna rata-rata dan pembacaan tekstur
const texels = new Map();
function pixels(map, blur = 0) {
  const id = blur ? map : map.source;
  if (!texels.has(id)) { const k = Object.assign(document.createElement('canvas'), { width: 512, height: 512 }), g = k.getContext('2d', { willReadFrequently: true }); if (blur) g.filter = `blur(${blur}px)`; g.drawImage(map.image, 0, 0, 512, 512); texels.set(id, g.getImageData(0, 0, 512, 512).data); }
  return texels.get(id);
}
const isGlass = (m) => m.transmission > 0.2 || (m.transparent && m.opacity < 0.85);
function average(m) {
  if (isGlass(m)) return new THREE.Color('#26323d');
  const k = m.color.clone(); if (m.emissive && m.emissiveIntensity > 0 && m.emissive.getHex()) k.lerp(m.emissive, 0.6);
  if (m.map) { const q = pixels(m.map), a = [0, 0, 0]; let w = 0; for (let i = 0; i < q.length; i += 404) { if (q[i + 3] < 40) continue; w++; for (let j = 0; j < 3; j++) a[j] += q[i + j]; } if (w) k.multiply(new THREE.Color().setRGB(a[0] / w / 255, a[1] / w / 255, a[2] / w / 255, THREE.SRGBColorSpace)); }
  return k;
}
const vivid = (k, s = 1.35, l = 1.1) => { const q = {}; k.getHSL(q); return new THREE.Color().setHSL(q.h, Math.min(1, q.s * s), Math.min(0.9, q.l * l + 0.015)); };

// ---- model + segitiga ruang dunia
const cache = {};
async function load(name) {
  if (cache[name]) return cache[name];
  const root = (await new GLTFLoader().loadAsync(MODELS[name].url)).scene; root.updateMatrixWorld(true);
  const meshes = []; root.traverse((o) => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; o.userData.mat = o.material; meshes.push(o); } });
  return (cache[name] = { root, meshes, cfg: MODELS[name] });
}
function eachTriangle(M, fn, blur = 0) {
  const P = [0, 1, 2].map(() => new THREE.Vector3()), k = new THREE.Color();
  for (const o of M.meshes) {
    const g = o.geometry, p = g.attributes.position, uv = g.attributes.uv, ix = g.index, m = o.userData.mat, n = (ix ? ix.count : p.count) / 3, avg = average(m), px = m.map && uv && !isGlass(m) ? pixels(m.map, blur) : null;
    for (let t = 0; t < n; t++) {
      const id = [0, 1, 2].map((j) => (ix ? ix.getX(t * 3 + j) : t * 3 + j)); id.forEach((q, j) => P[j].fromBufferAttribute(p, q).applyMatrix4(o.matrixWorld));
      const at = (a, b, c) => { if (!px) return avg; let u = 0, w = 0; [a, b, c].forEach((q, j) => { u += q * uv.getX(id[j]); w += q * uv.getY(id[j]); }); u -= Math.floor(u); w -= Math.floor(w); const i = (Math.min(511, w * 512 | 0) * 512 + Math.min(511, u * 512 | 0)) * 4; return k.setRGB(px[i] / 255, px[i + 1] / 255, px[i + 2] / 255, THREE.SRGBColorSpace).multiply(m.color); };
      fn(P, at, o, t);
    }
  }
}
const flatGeo = (pos, col) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); return g; };
const solid = (g, m) => { const o = new THREE.Mesh(g, m); o.castShadow = o.receiveShadow = true; return o; };

function lowPoly(M) { // gabungkan titik per sel, buang segitiga yang gepeng
  const c = M.cfg.low, sums = new Map(), tris = [], q = (v, o) => `${o.id}|${Math.round(v.x / c)},${Math.round(v.y / c)},${Math.round(v.z / c)}`;
  eachTriangle(M, (P, at, o) => { const key = P.map((v) => { const k = q(v, o); let s = sums.get(k); if (!s) sums.set(k, (s = [0, 0, 0, 0])); s[0] += v.x; s[1] += v.y; s[2] += v.z; s[3]++; return k; }); if (key[0] !== key[1] && key[1] !== key[2] && key[0] !== key[2]) tris.push([key, vivid(at(1 / 3, 1 / 3, 1 / 3).clone(), 1.25, 1.05)]); });
  const pos = [], col = []; for (const [key, k] of tris) for (const s of key) { const a = sums.get(s); pos.push(a[0] / a[3], a[1] / a[3], a[2] / a[3]); col.push(k.r, k.g, k.b); }
  const g = flatGeo(pos, col); g.computeVertexNormals(); return solid(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.9, flatShading: true, side: THREE.DoubleSide }));
}
// ---- palet mainan: satu warna bersih per bahan (null = tidak ikut dibuat). Dipakai plastisin dan voxel.
const hex = (s) => new THREE.Color(s), K = '#26282d', SILVER = '#dfe4ea', METAL = '#b4bbc4', BLUE = '#1f5fd6';
const TOY = {
  WALLE_Chrome: '#c4c9cf', WALLE_DarkGunmetal: '#454a52', WALLE_DarkBrushedSteel: '#454a52', WALLE_BrushedAluminum: '#a3a9b0', WALLE_YellowPaint: '#f4ae1a', WALLE_PanelBlack: K, WALLE_RedAccent: '#dc3428', WALLE_SolarGaugeGlow: '#ffdf4d', WALLE_SolarGaugeDim: null, WALLE_PlateWhite: '#f6f1e6', WALLE_LensCatchlight: '#ffffff', WALLE_LensGlass: null, WALLE_LensGlintAmber: '#8a4b1c', WALLE_LensGlintBlue: '#3aa7e0', WALLE_RustAccent: null, WALLE_TreadRubber: '#6b4c39',
  R34_Matte_Black: K, R34_Carbon_Trim: K, R34_Tire_Rubber: K, R34_Rubber_Trim: K, R34_Taillight_Bezel: K, R34_Brembo_YellowGold: '#f0b429', R34_GTR_Red: '#d8352a', R34_Taillight_Red: '#c9281f', R34_Taillight_Core: '#c9281f', R34_Turn_Signal: '#f08a24', R34_Exhaust_BurntBlue: METAL, R34_Exhaust_Titanium: METAL, R34_Intercooler_Alum: METAL, R34_Chrome: METAL, R34_Rim_HyperChrome: METAL, R34_Brake_Rotor: '#6d747d', R34_Silver_Metallic: SILVER, R34_Headlight_ChromeHousing: METAL, R34_Clear_Signal: '#f4f7fa', R34_Headlight_LED: '#f4f7fa', R34_Reverse_Light: '#f4f7fa', R34_Tinted_Glass: '#2c4256', R34_2F2F_Blue: BLUE, R34_Plate_White: '#f4f7fa',
  R34_Headlight_Lens: null, R34_Interior_Alcantara: null, R34_Bride_Blue: null, R34_RollCage_Blue: null, R34_MFD_Screen: null, R34_Plate_JDMGreen: null,
};
// titik-titik di permukaan luar: posisi, luas yang diwakili, warna palet
function samples(M, gap) {
  const A = new THREE.Vector3(), B = new THREE.Vector3(), X = new THREE.Vector3(), out = { p: [], a: [], k: [] };
  eachTriangle(M, (P, at, o) => {
    const name = o.userData.mat.name, livery = name === 'R34_2F2F_Livery', col = TOY[name]; if (!livery && !col) return;
    A.subVectors(P[1], P[0]); B.subVectors(P[2], P[0]); const area = X.crossVectors(A, B).length() / 2, n = Math.min(400, Math.max(1, Math.ceil(Math.max(A.length(), B.length(), P[1].distanceTo(P[2])) / gap))), each = area / ((n + 1) * (n + 2) / 2);
    for (let i = 0; i <= n; i++) for (let j = 0; j <= n - i; j++) {
      const u = i / n, w = j / n; let k = col; if (livery) { const q = at(1 - u - w, u, w); k = q.b > 0.12 && q.b > q.r * 2.2 ? BLUE : SILVER; }
      out.p.push(P[0].x + A.x * u + B.x * w, P[0].y + A.y * u + B.y * w, P[0].z + A.z * u + B.z * w); out.a.push(each); out.k.push(k);
    }
  }, 2.5);
  return out;
}
// Voxel: isi kotak hanya bila cukup banyak permukaan di dalamnya; warnanya dari suara terbanyak permukaan yang terlihat dari luar.
function voxels(M) {
  const c = M.cfg.vox, s = samples(M, c * 0.3), N = s.a.length, cell = new Map(), front = [0, 1, 2, 3, 4, 5].map(() => new Map()), key = (i, d) => { const a = d >> 1, q = s.p, h = c / 2; return Math.floor(q[i * 3 + (a + 1) % 3] / h) * 4096 + Math.floor(q[i * 3 + (a + 2) % 3] / h); };
  for (let i = 0; i < N; i++) for (let d = 0; d < 6; d++) { const v = s.p[i * 3 + (d >> 1)] * (d & 1 ? -1 : 1), q = key(i, d), f = front[d].get(q); if (f === undefined || v > f) front[d].set(q, v); }
  const keep = new Set(M.cfg.voxKeep), seenAt = new Uint8Array(N), ids = new Map();
  for (let i = 0; i < N; i++) for (let d = 0; d < 6 && !seenAt[i]; d++) if (s.p[i * 3 + (d >> 1)] * (d & 1 ? -1 : 1) > front[d].get(key(i, d)) - c * 0.04) seenAt[i] = 1;
  // geser kisi supaya batas warna dan bidang datar jatuh tepat di sela kubus (x tetap simetris)
  let off = [0, 0, 0], best = -1; const kid = s.k.map((k) => { if (!ids.has(k)) ids.set(k, ids.size); return ids.get(k); });
  for (const ox of [0, 0.5]) for (const oy of [0, 0.25, 0.5, 0.75]) for (const oz of [0, 0.25, 0.5, 0.75]) { const m = new Map(); for (let i = 0; i < N; i += 7) if (seenAt[i]) { const q = (((Math.floor(s.p[i * 3] / c + ox) + 512) * 1024 + Math.floor(s.p[i * 3 + 1] / c + oy) + 8) * 1024 + Math.floor(s.p[i * 3 + 2] / c + oz) + 512) * 32 + kid[i]; m.set(q, (m.get(q) ?? 0) + s.a[i]); } let v = 0; for (const a of m.values()) v += Math.min(a, c * c * 1.5) ** 2; if (v > best) { best = v; off = [ox, oy, oz]; } }
  for (let i = 0; i < N; i++) {
    const seen = seenAt[i];
    const x = Math.floor(s.p[i * 3] / c + off[0]), y = Math.max(0, Math.floor(s.p[i * 3 + 1] / c + off[1])), z = Math.floor(s.p[i * 3 + 2] / c + off[2]), q = `${x},${y},${z}`; let e = cell.get(q); if (!e) cell.set(q, (e = { x, y, z, area: 0, votes: {} })); e.area += s.a[i]; e.votes[s.k[i]] = (e.votes[s.k[i]] ?? 0) + s.a[i] * (seen ? (keep.has(s.k[i]) ? 5 : 1) : 0.02);
  }
  const list = [...cell.values()].filter((e) => e.area > c * c * 0.3).map((e) => ({ ...e, k: Object.entries(e.votes).sort((a, b) => b[1] - a[1])[0][0] }));
  // buang bintik: kubus yang tidak punya tetangga sewarna ikut warna tetangga terbanyak
  const at = new Map(list.map((e) => [`${e.x},${e.y},${e.z}`, e])), small = keep;
  for (const e of list) { const n = {}; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (let d = -1; d < 2; d++) if (a || b || d) { const t = at.get(`${e.x + a},${e.y + b},${e.z + d}`); if (t) n[t.k] = (n[t.k] ?? 0) + 1; } const top = Object.entries(n).sort((a, b) => b[1] - a[1])[0]; if (top && !small.has(e.k) && (n[e.k] ?? 0) < 2 && top[1] > 4) e.fix = top[0]; }
  list.forEach((e) => { e.k = e.fix ?? e.k; });
  const lim = [Infinity, -Infinity, Infinity, -Infinity]; for (const e of list) { lim[0] = Math.min(lim[0], e.x); lim[1] = Math.max(lim[1], e.x); lim[2] = Math.min(lim[2], e.z); lim[3] = Math.max(lim[3], e.z); }
  const m = 3; for (let x = lim[0] - m; x <= lim[1] + m; x++) for (let z = lim[2] - m; z <= lim[3] + m; z++) list.push({ x, y: -1, z, k: M.cfg.plate(x, z) }, { x, y: -2, z, k: M.cfg.plateSide });
  const o = new THREE.InstancedMesh(new RoundedBoxGeometry(1, 1, 1, 2, 0.08), new THREE.MeshStandardMaterial({ roughness: 0.5 }), list.length), t = new THREE.Matrix4();
  // kubus dibuat ukuran 1 lalu diskalakan: RoundedBoxGeometry r178 salah bentuk bila sisinya jauh di bawah 1
  list.forEach((e, i) => { const r = Math.sin(e.x * 127.1 + e.y * 311.7 + e.z * 74.7) * 43758.5; o.setMatrixAt(i, t.makeScale(c, c, c).setPosition((e.x + 0.5 - off[0]) * c, (e.y + 0.5) * c, (e.z + 0.5 - off[2]) * c)); o.setColorAt(i, hex(e.k).multiplyScalar(0.94 + 0.1 * (r - Math.floor(r)))); });
  o.castShadow = o.receiveShadow = true; return o;
}
// Plastisin: tiap warna jadi gumpalan sendiri (jarak ke permukaan < r), jadi tepinya bulat dan batas warnanya tegas.
function lump(pts, c, r) {
  const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9], uniq = new Map(), h = c * 0.55;
  for (let i = 0; i < pts.length; i += 3) { const k = (Math.round(pts[i] / h) + 4096) * 67108864 + (Math.round(pts[i + 1] / h) + 4096) * 8192 + Math.round(pts[i + 2] / h) + 4096; let e = uniq.get(k); if (!e) uniq.set(k, (e = [0, 0, 0, 0])); for (let a = 0; a < 3; a++) { e[a] += pts[i + a]; lo[a] = Math.min(lo[a], pts[i + a]); hi[a] = Math.max(hi[a], pts[i + a]); } e[3]++; }
  const far = r + 2 * c, R = Math.ceil(far / c), pad = R + 3; for (let a = 0; a < 3; a++) lo[a] -= pad * c; const [nx, ny, nz] = [0, 1, 2].map((a) => Math.ceil((hi[a] - lo[a]) / c) + pad), step = [1, nx, nx * ny]; let D = new Float32Array(nx * ny * nz).fill(far * far);
  for (const e of uniq.values()) { const X = (e[0] / e[3] - lo[0]) / c, Y = (e[1] / e[3] - lo[1]) / c, Z = (e[2] / e[3] - lo[2]) / c; for (let z = Math.ceil(Z - R); z <= Z + R; z++) for (let y = Math.ceil(Y - R); y <= Y + R; y++) { const b = (z - Z) ** 2 + (y - Y) ** 2; for (let x = Math.ceil(X - R), k = x + nx * (y + ny * z); x <= X + R; x++, k++) { const d = ((x - X) ** 2 + b) * c * c; if (d < D[k]) D[k] = d; } } }
  for (let k = 0; k < D.length; k++) D[k] = Math.sqrt(D[k]);
  for (let q = 0; q < 2; q++) for (const s of step) { const b = D.slice(); for (let k = s; k < D.length - s; k++) b[k] = (D[k - s] + 2 * D[k] + D[k + s]) / 4; D = b; }
  const f = 0.42 / c / 8; for (let z = 0, k = 0; z < nz; z++) for (let y = 0; y < ny; y++) for (let x = 0; x < nx; x++, k++) if (D[k] < far) { const X = lo[0] + x * c, Y = lo[1] + y * c, Z = lo[2] + z * c; D[k] += r * 0.16 * (Math.sin(X * f * 5 + 2 * Math.sin(Y * f * 3.1)) * Math.sin(Y * f * 4.3 + 1.7 * Math.sin(Z * f * 3.7)) + Math.sin(Z * f * 4.7 + 1.9 * Math.sin(X * f * 2.9))) * 0.6; }
  const V = new Int32Array(D.length).fill(-1), pos = [], ix = [];
  for (let z = 1; z < nz - 1; z++) for (let y = 1; y < ny - 1; y++) for (let x = 1; x < nx - 1; x++) { const k = x + nx * (y + ny * z); let n = 0; const sum = [0, 0, 0];
    for (let e = 0; e < 12; e++) { const ax = e >> 2, o1 = (ax + 1) % 3, o2 = (ax + 2) % 3, i = k + (e & 1) * step[o1] + (e >> 1 & 1) * step[o2], p = D[i], q = D[i + step[ax]]; if (p < r === q < r) continue; sum[ax] += (r - p) / (q - p); sum[o1] += e & 1; sum[o2] += e >> 1 & 1; n++; }
    if (n) { V[k] = pos.length / 3; pos.push(lo[0] + (x + sum[0] / n) * c, lo[1] + (y + sum[1] / n) * c, lo[2] + (z + sum[2] / n) * c); } }
  for (let z = 2; z < nz - 2; z++) for (let y = 2; y < ny - 2; y++) for (let x = 2; x < nx - 2; x++) { const k = x + nx * (y + ny * z), p = D[k] < r; for (let ax = 0; ax < 3; ax++) { if (p === D[k + step[ax]] < r) continue; const a = step[(ax + 1) % 3], b = step[(ax + 2) % 3], q = [V[k], V[k - a], V[k - a - b], V[k - b]]; if (p) ix.push(q[0], q[1], q[2], q[0], q[2], q[3]); else ix.push(q[0], q[2], q[1], q[0], q[3], q[2]); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(ix); g.computeVertexNormals(); return solid(g, null);
}
function clayMaterial(color, c) {
  const m = new THREE.MeshPhysicalMaterial({ color, roughness: 0.58, sheen: 0.35, sheenRoughness: 0.5, sheenColor: new THREE.Color(color).lerp(hex('#ffffff'), 0.5) });
  m.onBeforeCompile = (s) => { s.uniforms.sz = { value: c.size }; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 wp;').replace('#include <begin_vertex>', '#include <begin_vertex>\nwp=position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 wp; uniform float sz;
float hh(vec3 p){ return fract(sin(dot(p,vec3(12.98,78.23,37.7)))*43758.54); }
float nn(vec3 p){ vec3 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(mix(hh(i),hh(i+vec3(1,0,0)),f.x),mix(hh(i+vec3(0,1,0)),hh(i+vec3(1,1,0)),f.x),f.y),mix(mix(hh(i+vec3(0,0,1)),hh(i+vec3(1,0,1)),f.x),mix(hh(i+vec3(0,1,1)),hh(i+1.),f.x),f.y),f.z); }
float bmp(vec3 w){ vec3 p=w/sz; float o=nn(p*9.)*.9+nn(p*31.)*.16+nn(p*90.)*.05; // tekanan jari + butiran
  vec3 q=p*5.5+vec3(nn(p*3.),nn(p*3.+7.),nn(p*3.+13.))*.8, i=floor(q), f=fract(q)-.5; float pick=step(.52,hh(i+3.)); vec3 ctr=vec3(hh(i+11.),hh(i+17.),hh(i+23.))-.5; // sidik jari
  return o+pick*smoothstep(.46,.2,length(f))*sin(length((f-ctr*1.3)*vec3(1.,1.35,1.))*62.+nn(p*14.)*2.5)*.055; }`)
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nvec3 px=dFdx(-vViewPosition),py=dFdy(-vViewPosition); float b0=bmp(wp),bx=bmp(wp+dFdx(wp))-b0,by=bmp(wp+dFdy(wp))-b0; vec3 r1=cross(py,normal),r2=cross(normal,px); float dt=dot(px,r1); normal=normalize(abs(dt)*normal-sign(dt)*(bx*r1+by*r2)*sz*.016);'); };
  return m;
}
function plasticine(M) {
  const { c, r, size, fine } = M.cfg.clay, s = samples(M, c * 0.6), by = {}; for (let i = 0; i < s.a.length; i++) { const p = [s.p[i * 3], s.p[i * 3 + 1], s.p[i * 3 + 2]]; (by[s.k[i]] ??= []).push(...p); if (s.k[i] === BLUE) (by[SILVER] ??= []).push(...p); }
  const g = new THREE.Group(); for (const [k, p] of Object.entries(by)) { const q = fine[k] ?? [1, 1], o = lump(p, c * q[0], r * q[1]); o.position.z = q[2] ?? 0; o.material = clayMaterial(k, { size }); g.add(o); } return g;
}

// ---- gaya
const PASTEL = ['#9fd8c4', '#f3b6a5', '#f5d98c', '#a9b8e8', '#d3b0e0', '#b9dba0', '#f2c6d8'].map((x) => new THREE.Color(x));
const ramp = (a) => { const t = new THREE.DataTexture(new Uint8Array(a), a.length, 1, THREE.RedFormat); t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t; };
const toon = (M, a) => M.meshes.forEach((o) => { const m = o.userData.mat, keep = M.cfg.keepMap && m.map && !isGlass(m); o.material = new THREE.MeshToonMaterial({ color: keep ? '#fff' : vivid(average(m), 1.5, 1.25), map: keep ? m.map : null, gradientMap: ramp(a), side: m.side }); });
const paint = (M, fn) => M.meshes.forEach((o, i) => { o.material = fn(o.userData.mat, i, o); });
const pbr = { sky: 0.7, sun: 2.6, key: [3, 5, 3.5], tint: '#ffffff', env: 0.75 };
const STYLES = {
  realistis: { bg: '#8b929b', ground: '#8b929b', rough: 0.55, light: pbr, mode: 0, vig: 0.35, exposure: 0.85 },
  sinematik: { bg: '#05080d', ground: '#0c1016', rough: 0.62, light: { sky: 0.02, sun: 0.55, key: [-2, 4, 5], tint: '#8fb4ff', env: 0.07 }, rim: true, mode: 0, vig: 0.75, exposure: 1.15 },
  diorama: { bg: '#d9b98c', ground: '#b98b57', rough: 0.95, light: { sky: 0.6, sun: 3.6, key: [4, 3.6, 2.5], tint: '#ffd9a0', env: 0.45 }, props: true, mode: 6, vig: 0.3, exposure: 0.8 },
  kartun: { bg: '#8fd3f0', ground: '#8fd3f0', shadow: 0.28, light: { sky: 0.9, sun: 2.6, key: [3, 5, 3.5], tint: '#fff6e0', env: 0 }, set: (M) => toon(M, [120, 200, 255]), mode: 1, ink: '#1d1a2b', width: 3.2 },
  komik: { bg: '#f6d13d', ground: '#f6d13d', shadow: 0.45, light: { sky: 0.7, sun: 2.8, key: [3.5, 4, 2.5], tint: '#ffffff', env: 0 }, set: (M) => toon(M, [70, 255]), mode: 2, width: 4 },
  'clay-pastel': { bg: '#3b424b', ground: '#3b424b', rough: 1, light: { sky: 1.0, sun: 2.0, key: [3, 5, 3.5], tint: '#fff4e6', env: 0.3 }, set: (M) => { const seen = new Map(); paint(M, (m) => { if (!seen.has(m)) seen.set(m, new THREE.MeshStandardMaterial({ color: PASTEL[seen.size % PASTEL.length], roughness: 0.95 })); return seen.get(m); }); }, mode: 0, vig: 0.3, exposure: 0.8 },
  plastisin: { bg: '#8cc0bb', ground: '#8cc0bb', rough: 1, light: { sky: 0.55, sun: 2.7, key: [3.6, 4.2, 2.4], tint: '#fff0dc', env: 0.42 }, build: plasticine, ao: 1.1, aoR: 0.11, mode: 0, vig: 0.3, exposure: 0.8 },
  'low-poly': { bg: '#bfe0d6', ground: '#bfe0d6', rough: 1, light: { sky: 0.9, sun: 2.6, key: [4, 4, 2], tint: '#fff0d8', env: 0.25 }, build: lowPoly, mode: 0, exposure: 0.8 },
  voxel: { bg: '#a9c6ea', ground: '#a9c6ea', drop: 2, rough: 1, light: { sky: 0.7, sun: 2.8, key: [3.4, 4.6, 2.2], tint: '#fff2dc', env: 0.4 }, build: voxels, ao: 1.0, aoR: 0.12, wide: { walle: 7, skyline: 1 }, mode: 0, exposure: 0.8 },
  'pixel-retro': { bg: '#34506b', ground: '#34506b', shadow: 0.5, light: { sky: 0.9, sun: 2.4, key: [3, 5, 3.5], tint: '#ffffff', env: 0 }, set: (M) => toon(M, [80, 170, 255]), mode: 7 },
  'cat-air': { bg: '#efe8dc', ground: '#efe8dc', shadow: 0.3, light: { sky: 2.0, sun: 3.4, key: [3, 5, 3.5], tint: '#fff1dc', env: 0.8 }, mode: 5, exposure: 1.05 },
  pensil: { bg: '#ffffff', ground: '#ffffff', shadow: 0.55, light: { sky: 1.0, sun: 2.2, key: [3.5, 4.5, 2.5], tint: '#ffffff', env: 0 }, set: (M) => paint(M, (m) => new THREE.MeshLambertMaterial({ color: average(m).lerp(new THREE.Color('#fff'), 0.45) })), mode: 3, width: 2.6 },
  blueprint: { bg: '#000000', ground: null, light: { sky: 1, sun: 2, key: [3, 5, 3.5], tint: '#ffffff', env: 0 }, set: (M) => paint(M, () => new THREE.MeshLambertMaterial({ color: '#fff' })), mode: 4, width: 2 },
  hologram: { bg: '#000000', ground: null, light: { sky: 0, sun: 0, key: [3, 5, 3], tint: '#ffffff', env: 0 }, set: (M) => { const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexShader: 'varying vec3 a,b; void main(){ vec4 p=modelViewMatrix*vec4(position,1.); a=normalize(normalMatrix*normal); b=normalize(-p.xyz); gl_Position=projectionMatrix*p; }', fragmentShader: 'varying vec3 a,b; void main(){ float f=pow(1.-abs(dot(normalize(a),normalize(b))),2.2); gl_FragColor=vec4(vec3(.03,.42,.62)*(.035+f*.55),1.); }' }); paint(M, () => m); }, mode: 8, width: 2, vig: 0.4 },
};

async function draw(model, style) {
  const M = await load(model), s = STYLES[style], { cfg } = M, scene = new THREE.Scene(), k = model === 'skyline' ? 2.1 : 1, made = [];
  scene.background = new THREE.Color(s.bg); scene.environment = env; scene.environmentIntensity = s.light.env;
  const cam = new THREE.PerspectiveCamera(cfg.fov + (s.wide?.[model] ?? 0), 1, 1, 40); cam.position.set(...cfg.cam); cam.lookAt(...cfg.at);
  const flip = model === 'skyline' ? -1 : 1, sun = new THREE.DirectionalLight(s.light.tint, s.light.sun); sun.position.set(s.light.key[0] * k * flip, s.light.key[1] * k, s.light.key[2] * k * flip); sun.castShadow = true; sun.shadow.mapSize.set(4096, 4096); sun.shadow.radius = 5; sun.shadow.normalBias = 0.012 * k;
  Object.assign(sun.shadow.camera, { left: -2.6 * k, right: 2.6 * k, top: 2.6 * k, bottom: -2.6 * k, near: 0.5, far: 18 * k }); scene.add(sun, new THREE.HemisphereLight('#ffffff', '#8a7f78', s.light.sky));
  if (s.rim) for (const [x, y, z, c, e] of [[-2.4, 1.7, -2.2, '#ff7a2a', 26], [2.6, 1.9, -1.8, '#2f8cff', 34]]) { const l = new THREE.SpotLight(c, e * k * k, 0, 0.9, 0.7); l.position.set(x * k * flip, y * k, z * k * flip); l.target.position.set(0, 0.6, 0); scene.add(l, l.target); }
  if (s.ground) { const g = new THREE.Mesh(new THREE.CircleGeometry(30, 64), s.shadow ? new THREE.ShadowMaterial({ opacity: s.shadow }) : new THREE.MeshStandardMaterial({ color: s.ground, roughness: s.rough })); g.position.y = -(s.drop ?? 0) * cfg.vox; g.rotation.x = -Math.PI / 2; g.receiveShadow = true; g.userData.skip = true; scene.add(g); if (!s.shadow) scene.fog = new THREE.Fog(s.bg, 6 * k, 15 * k); }
  if (s.props) { let r = 7; const rnd = () => (r = (r * 16807) % 2147483647) / 2147483647, bx = new THREE.BoxGeometry(1, 1, 1), cols = ['#8c5a3a', '#6f7f86', '#b7772f', '#7b8a5a', '#a34f3a']; for (let i = 0; i < 260; i++) { const a = rnd() * 6.283, d = (1.35 + rnd() * 3.4) * k, w = (0.05 + rnd() * 0.17) * k, hgt = (0.03 + rnd() * 0.16) * k * (d > 2.6 * k ? 2 : 1); const o = solid(bx, new THREE.MeshStandardMaterial({ color: cols[i % 5], roughness: 0.85 })); o.scale.set(w, hgt, w * (0.6 + rnd())); o.position.set(Math.cos(a) * d, hgt / 2, Math.sin(a) * d); o.rotation.y = rnd() * 3; const v = new THREE.Vector3(...cfg.cam).setY(0).normalize(); if (o.position.dot(v) > 1.9 * k) continue; scene.add(o); } }
  if (s.build) { const o = s.build(M); made.push(o); scene.add(o); } else { M.meshes.forEach((o) => { o.material = o.userData.mat; }); s.set?.(M); scene.add(M.root); }
  const u = post.uniforms; u.mode.value = s.mode; u.width.value = s.width ?? 2; u.exposure.value = s.exposure ?? 1; u.vig.value = s.vig ?? 0; u.ink.value.set(s.ink ?? '#000').convertLinearToSRGB(); u.ao.value = s.ao ?? 0; u.aoR.value = (s.aoR ?? 0.1) * k; u.tanF.value = Math.tan(cam.fov * Math.PI / 360); u.near.value = cam.near; u.far.value = cam.far;
  renderer.toneMapping = THREE.NoToneMapping; renderer.setRenderTarget(colorRT); renderer.render(scene, cam);
  const bg = scene.background; scene.background = new THREE.Color('#8080ff'); scene.overrideMaterial = normalMat; const hidden = s.ao ? [] : scene.children.filter((o) => o.userData.skip); hidden.forEach((o) => { o.visible = false; }); renderer.shadowMap.autoUpdate = false; renderer.setRenderTarget(normRT); renderer.render(scene, cam); renderer.shadowMap.autoUpdate = true; hidden.forEach((o) => { o.visible = true; }); scene.overrideMaterial = null; scene.background = bg;
  renderer.setRenderTarget(null); renderer.render(quad, flatCam); scene.remove(M.root); made.forEach((g) => g.traverse((o) => { o.geometry?.dispose(); o.material?.dispose(); })); sun.shadow.map?.dispose();
}
window.grab = async (model, style) => { await draw(model, style); ctx.imageSmoothingQuality = 'high'; ctx.imageSmoothingEnabled = style !== 'pixel-retro'; ctx.drawImage(renderer.domElement, 0, 0, OUT, OUT); return small.toDataURL('image/jpeg', 0.9).split(',')[1]; };
window.LIST = { models: Object.keys(MODELS), styles: Object.keys(STYLES) }; window.__READY__ = true;
const q = new URLSearchParams(location.search); if (q.has('gaya')) draw(q.get('model') ?? 'walle', q.get('gaya'));
