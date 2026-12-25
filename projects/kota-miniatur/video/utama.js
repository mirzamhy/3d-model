// utama.js: pemutar miniatur. ?peta=kota|perkotaan|pelabuhan|pedesaan &tingkat=auto|sederhana|semi|detail &rekam=1 untuk render.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { Dunia, RAD } from './dunia.js';
const Q = new URLSearchParams(location.search), PETA = { kota: 'Kota', perkotaan: 'Perkotaan', pelabuhan: 'Pelabuhan', pedesaan: 'Pedesaan' }, peta = PETA[Q.get('peta')] ? Q.get('peta') : 'kota', rekam = Q.has('rekam'), tingkat = Q.get('tingkat') ?? 'auto';
const kv = document.getElementById('c'), muat = document.getElementById('muat'); if (rekam) document.body.classList.add('rekam');
let W = rekam ? +(Q.get('w') ?? 1920) : innerWidth, H = rekam ? +(Q.get('h') ?? 1080) : innerHeight;
const R = new THREE.WebGLRenderer({ canvas: kv, antialias: false, preserveDrawingBuffer: rekam, powerPreference: 'high-performance' }); R.setPixelRatio(1); R.setSize(W, H, false);
const D = window.D = await new Dunia(R, { tingkat, tkHidup: rekam ? 'detail' : 'semi', bayang: rekam ? 8192 : 4096 }).mulai(), kam = new THREE.PerspectiveCamera(30, W / H, 1, 6000);
await D.bahanDasar(); const tata = await import(`./tata/${peta}.js`); await tata.default(D); await D.bangunStatis(); D.pasca(kam, W, H);
const proyek = await (await fetch('../project.json', { cache: 'no-store' })).json(), adegan = window.ADEGAN = proyek.shots.filter((s) => s.peta === peta);
const halus = (u) => u * u * (3 - 2 * u), camp = (a, b, u) => a.map((x, i) => x + (b[i] - x) * u);
/** Kamera menurut naskah: t = detik di dalam miniatur ini. */
function sutradara(t) { const s = adegan.find((q) => t < q.akhir) ?? adegan.at(-1), u = Math.min(1, Math.max(0, (t - s.mulai) / (s.akhir - s.mulai))), e = s.linear ? u : 0.35 * u + 0.65 * halus(u); atur(camp(s.camStart, s.camEnd, e), camp(s.targetStart, s.targetEnd, e), s.fov + ((s.fovEnd ?? s.fov) - s.fov) * e, s); return s; }
function atur(p, l, fov, s = {}) { kam.position.set(...p); kam.lookAt(...l); kam.fov = fov; const d = Math.hypot(p[0] - l[0], p[1] - l[1], p[2] - l[2]); kam.near = Math.max(0.3, d * 0.02); kam.updateProjectionMatrix(); kam.updateMatrixWorld(); D.bk.uniforms.focus.value = s.fokus ?? d; D.bk.uniforms.aperture.value = (s.bukaan ?? 0.6) * 0.012 / d; D.bk.uniforms.maxblur.value = s.kabur ?? 0.0045; const c = new THREE.Vector3(...l); if (s.bayang) D.fokusBayang(c, s.bayang); else D.fokusBayang(new THREE.Vector3(...(D.pusat ?? [0, 0, 0])), D.jangkau); }
const clay = new THREE.MeshStandardMaterial({ color: '#c9c4bd', roughness: 0.9 }), wire = new THREE.MeshBasicMaterial({ color: '#1a2730', wireframe: true });
/** pas: beauty | pbr (tanpa kabut, blur, bloom) | clay | wire */
window.pas = (m = 'beauty') => { D.rp.overrideMaterial = null; D.sc.overrideMaterial = m === 'clay' ? clay : m === 'wire' ? wire : null; const b = m === 'beauty'; D.kabut ??= D.sc.fog; D.sc.fog = b ? D.kabut : null; D.bk.enabled = b; D.bl.enabled = b; D.ao.enabled = m !== 'wire'; D.kubah.visible = m !== 'clay' && m !== 'wire'; D.sc.background = D.kubah.visible ? null : new THREE.Color('#e4e8ea'); };
const gambar = () => { D.lod(kam); D.cp.render(0); };
window.seek = async (t) => { D.waktu(t); sutradara(t); gambar(); return true; };
window.potret = async (t, p, l, fov = 30, o = {}) => { D.waktu(t); if (p) atur(p, l, fov, o); else sutradara(t); gambar(); return kv.toDataURL('image/jpeg', o.mutu ?? 0.9); };
window.uji = async (o) => { D.lod(null); return (await import('./uji.js')).uji(D, o); };
window.info = () => ({ detail: D.nd, semi: D.ns, panggilan: R.info.render.calls, segitiga: R.info.render.triangles, tekstur: R.info.memory.textures, geometri: R.info.memory.geometries, minJarak: D.arus?.sim.minJarak, tempuh: D.arus?.sim.tempuh.map((x) => Math.round(x)) });
R.info.autoReset = false; const asli = D.cp.render.bind(D.cp); D.cp.render = (x) => { R.info.reset(); asli(x); };
muat.remove(); window.__READY__ = true;
if (!rekam) { // penjelajah
  const oc = new OrbitControls(kam, kv); oc.enableDamping = true; oc.maxPolarAngle = 88 * RAD; oc.minDistance = 8; oc.maxDistance = 700; oc.keyPanSpeed = 30; oc.listenToKeyEvents(window); const s0 = adegan[0]; kam.position.set(...s0.camStart); oc.target.set(...s0.targetStart); kam.fov = s0.fov; kam.updateProjectionMatrix();
  const menu = document.getElementById('menu'), pilih = (label, isi, kini, kunci) => { const s = document.createElement('select'); s.setAttribute('aria-label', label); for (const [v, n] of Object.entries(isi)) s.append(new Option(n, v, false, v === kini)); s.onchange = () => { Q.set(kunci, s.value); location.search = Q; }; menu.append(s); };
  pilih('Miniatur', PETA, peta, 'peta'); pilih('Tingkat bentuk', { auto: 'Detail otomatis', sederhana: 'Sederhana', semi: 'Semi detail', detail: 'Detail penuh' }, tingkat, 'tingkat');
  let film = false, jeda = false, t = 0, lalu = performance.now(), skala = 1, lambat = 0; const tombol = (n, f) => { const b = document.createElement('button'); b.textContent = n; b.setAttribute('aria-pressed', 'false'); b.onclick = () => b.setAttribute('aria-pressed', String(f())); menu.append(b); return b; };
  tombol('Kamera otomatis', () => (film = !film)); tombol('Jeda', () => (jeda = !jeda)); const T = adegan.at(-1).akhir;
  addEventListener('resize', () => { W = innerWidth; H = innerHeight; ukur(); }); const ukur = () => { R.setSize(Math.round(W * skala), Math.round(H * skala), false); D.ukuran(Math.round(W * skala), Math.round(H * skala)); kam.aspect = W / H; kam.updateProjectionMatrix(); };
  const putar = (kini) => { const dt = Math.min(0.1, (kini - lalu) / 1000); lalu = kini; if (!jeda) t = (t + dt) % 88; D.waktu(t); if (film) sutradara(t % T); else { oc.update(); atur(kam.position.toArray(), oc.target.toArray(), kam.fov, { bukaan: 0.35, kabur: 0.003 }); } gambar(); lambat = lambat * 0.95 + dt * 0.05; if (lambat > 0.045 && skala > 0.5) { skala = Math.max(0.5, skala - 0.1); lambat = 0.03; ukur(); } requestAnimationFrame(putar); }; requestAnimationFrame(putar);
}
