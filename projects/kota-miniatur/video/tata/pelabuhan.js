// Pelabuhan: dermaga peti kemas, dua derek STS dan RTG yang bekerja, feri, kapal tunda, pinisi, nelayan, mercusuar. Muka air = 0.
import { THREE, K, V3, RAD } from '../dunia.js';
import { arus, acak, berdiri, buih, burung, kapal, pohon, siklusDerek, trukTunggu } from '../alat.js';

const CAT = ['#1f5f93', '#b23a2c', '#d98a24', '#2f7d5b', '#8d9aa3', '#5b3f78', '#c9c6bd'];
export default async function (D) {
  const DEK = 2.6, X = 108; D.batas = [-X, -96, X, 118]; const beton = 'BG_Beton';
  D.lempeng([-X, 26, X, 118], -9, DEK - 0.35, '#6f665c'); D.lempeng([-X, 26, X, 118], DEK - 0.35, DEK, beton, 3); D.lempeng([-X, -96, X, 0], -11.5, -9, '#a58d62'); D.lempeng([-X, 0, X, 118], -11.5, -9, '#6f665c'); D.lempeng([-X - 1.6, -97.6, X + 1.6, 119.6], -13.3, -11.5, '#3c3029'); D.dasar = -13.3;
  D.laut([-X, -96, X, 2], 0, -9); D.airBatas = [-X, -96, X, 0]; D.sisiAir([-X, -96], [X, -96]); D.sisiAir([X, -96], [X, 0]); D.sisiAir([-X, 0], [-X, -96]);
  for (let i = 0; i < 6; i++) D.taruh('dermaga', -90 + i * 36, 0, -90, { z: -9 });
  // kapal peti kemas sandar, dua STS
  const kk = await kapal(D, 'kapal_kontainer', [[-94, -12.4], [60, -12.4]], () => 62, { ekor: false });
  const peti = async (n, w) => { const o = await D.hidup(n); o.traverse((m) => { if (m.isMesh) m.material = D.cat(m.material, ['KT_Peti', w]); }); return { o, t: n === 'kontainer' ? 2.6 : 2.6 }; };
  const letak = (o, x, y, z, r) => { o.position.set(x, z, -y); o.rotation.y = r * RAD; o.updateMatrixWorld(true); return o; };
  for (const [i, x] of [-58, -12].entries()) { const o = letak(await D.hidup('derek_sts'), x, 0, DEK, -90), d = new K.Derek(o); d.pose(0, 0); o.updateMatrixWorld(true); const u0 = d.sp.getWorldPosition(V3()).z, p = await peti('kontainer', CAT[i ? 2 : 1]), kx = (y) => -y - u0; // geser troli = arah laut
    const tr = await trukTunggu(D, x, 7.6, DEK, -90); await siklusDerek(D, o, { ambil: { u: kx(7.6), z: tr.atas }, taruh: { u: kx(-9.8), z: i ? 17.84 : 15.22 }, peti: p, mulai: i ? -30 : -8, jeda: 88, sisa: 5.4, naik: 8 }); }
  // lapangan penumpukan
  const r = acak(21), baris = [0, 1, 2, 3, 4], blok = (yb, x0, n, buang = () => false) => { for (let b = 0; b < n; b++) for (const k of baris) { const x = x0 + b * 13.0, y = yb + 3.0 + (k - 2) * 2.9 + 0.6, m = 1 + Math.floor(r() * 3.3); for (let j = 0; j < m; j++) if (!buang(b, k, j)) { const w = CAT[Math.floor(r() * 7)]; if (r() < 0.25) for (const s of [-1, 1]) D.taruh('kontainer_20', x + s * 3.08, y, 90, { z: DEK + j * 2.61, cat: ['KT_Peti', w] }); else D.taruh('kontainer', x, y, r() < 0.5 ? 90 : -90, { z: DEK + j * 2.61, cat: ['KT_Peti', w] }); } } };
  blok(44, -58, 9, (b, k, j) => b === 3 && k === 1 && j > 0); blok(74, -58, 5);
  { const o = letak(await D.hidup('derek_rtg'), -19, 44, DEK, 90), d = new K.Derek(o); d.pose(0, 0); o.updateMatrixWorld(true); const z0 = d.sp.getWorldPosition(V3()).z, p = await peti('kontainer', '#d98a24'), ke = (y) => { d.pose(1, 0); o.updateMatrixWorld(true); const s = d.sp.getWorldPosition(V3()).z - z0; return (-y - z0) / s; }, ty = 44 + 3.0 - 2.9 + 0.6; const tr = await trukTunggu(D, -19, 35.6, DEK, 90); await siklusDerek(D, o, { ambil: { u: ke(35.6), z: tr.atas }, taruh: { u: ke(ty), z: DEK + 2.61 * 2 }, peti: p, mulai: 2, jeda: 88, v: 1.1, a: 0.3, vh: 0.5, ah: 0.3, sisa: 6 }); }
  letak(await D.hidup('derek_rtg'), 6, 74, DEK, 90);
  // gudang, alat, kantor
  D.taruh('gudang', 78, 101, 0, { z: DEK, s: 0.98 }).taruh('gudang', 26, 101, 0, { z: DEK, s: 0.98 }).taruh('gedung_kantor', -84, 100, 0, { z: DEK, s: 0.72 });
  for (const [n, x, y, a, c] of [['truk_boks', 66, 79, 180], ['truk_boks', 84, 80, 180], ['mobil_pikap', 96, 80, 180], ['mobil_mpv', -96, 80, 0], ['mobil_city', -92.8, 80, 0], ['mobil_suv', -80, 80, 0]]) { const k = await D.kendaraan(n, { isi: false }); letak(k.akar, x, y, DEK + (x > 60 ? 0.1 : 0), a); }
  // truk peti: putaran berlawanan jarum jam lewat bawah STS lalu kembali di belakang tumpukan
  const lo = (g) => new K.Lintasan([[-92 + g, -(15.2 - g)], [92 - g, -(15.2 - g)], [92 - g, -(63 - g)], [-92 + g, -(63 - g)]], { r: 15, tutup: true }), P1 = lo(0);
  await arus(D, {}, [0.02, 0.2, 0.41, 0.62, 0.82].map((f, i) => ({ n: 'truk_kontainer', P: P1, f, v0: 6.5, cat: ['KT_Peti', CAT[(i * 2 + 1) % 7]], amiring: 1.4 })), { tinggi: () => DEK });
  // forklift membawa palet di pelataran gudang; reach stacker berputar pelan
  { const P = new K.Lintasan([[44, -71.4], [58, -71.4], [58, -67.6], [44, -67.6]], { r: 1.8, tutup: true }), kd = new K.Kendaraan(await D.hidup('forklift')).pasang(P), g = K.cari(kd.akar, 'Garpu'), m = K.cari(kd.akar, 'Tiang_Dalam'), anak = (() => { let p = g; while (p) { if (p === m) return true; p = p.parent; } return false; })(); D.gerak.push((t) => { kd.pose(t * 1.6, 0, DEK); const h = 0.25 + 1.1 * (0.5 - 0.5 * Math.cos(t * 0.35)); K.geser(m, 0, h / 2, 0); K.geser(g, 0, anak ? h / 2 : h, 0); }); }
  { const o = letak(await D.hidup('reach_stacker'), 30, 72, DEK, 60), b = K.cari(o, 'Boom'), kp = K.cari(o, 'Kepala'), H = ['L', 'R'].map((s) => K.cari(o, 'Hidrolik_' + s)); D.gerak.push((t) => { const a = 0.30 + 0.22 * Math.sin(t * 0.22); K.putar(b, V3(1), a); K.putar(kp, V3(1), -a); o.updateMatrixWorld(true); }); for (const h of H) h.visible = true; }
  // perairan
  const halus = (t, a, T) => { const u = Math.max(0, t - a); return u < T ? u * u / (2 * T) : u - T / 2; };
  await kapal(D, 'kapal_feri', [[-120, -47], [120, -47]], (t) => 58 + 1.4 * t);
  await kapal(D, 'kapal_tunda', [[-70, -82], [20, -82], [110, -76]], (t) => 26 + 1.5 * t);
  await kapal(D, 'pinisi', [[120, -63], [-120, -63]], (t) => 32 + 1.5 * t);
  for (const [i, q] of [[[44, -10], [70, -9], [72, -31], [46, -32]], [[82, -10], [101, -9], [102, -31], [80, -32]], [[-103, -58], [-82, -58], [-80, -71], [-101, -69]]].entries()) await kapal(D, 'perahu_nelayan', q, (t) => i * 14 + (1.5 + 0.2 * i) * t, { r: 6, tutup: true });
  // pemecah gelombang dan mercusuar
  const g = new THREE.DodecahedronGeometry(1, 0), bt = new THREE.InstancedMesh(g, new THREE.MeshStandardMaterial({ color: '#8b8780', roughness: 0.95, flatShading: true }), 900), m4 = new THREE.Matrix4(), q4 = new THREE.Quaternion(); let nb = 0; for (let i = 0; i < 900; i++) { const u = r(), x = -X + 1.4 + u * 34, h = -9 + r() * 10.2, lb = (1.4 - h) * 0.95 + 3.2, y = -84 + (r() * 2 - 1) * lb; if (x + (1.4 - h) * 0.7 > -X + 36 || y < -95 || y > -40) continue; q4.setFromEuler(new THREE.Euler(r() * 6, r() * 6, r() * 6)); m4.compose(V3(x, h, -y), q4, V3(1.1 + r() * 0.9, 0.9 + r() * 0.6, 1.1 + r() * 0.8)); bt.setMatrixAt(nb++, m4); } bt.count = nb; bt.castShadow = bt.receiveShadow = true; D.sc.add(bt); D.lempeng([-X, -87.4, -80, -80.6], -9, 1.5, beton, 3);
  { const o = letak(await D.hidup('mercusuar'), -94, -84, 1.4, 0), l = K.cari(o, 'Lampu_Putar'); D.gerak.push((t) => K.putar(l, V3(0, 1), t * l.userData.rpm / 60 * 2 * Math.PI)); }
  // marka lapangan, pohon, orang
  for (const y of [58.4, 67.6]) D.lempeng([-88, y - 0.08, 88, y + 0.08], DEK - 0.1, DEK + 0.012, '#e8e4d8'); D.lempeng([-88, 31.2, 88, 31.36], DEK - 0.1, DEK + 0.012, '#e2b32c');
  const T = []; for (let x = -104; x < 106; x += 14) if (x < -58) T.push([x, 115.4, 0.55]); for (const y of [36, 50, 64, 78, 92]) T.push([105.2, y, 0.5], [-105.2, y, 0.5]); pohon(D, T, { z: DEK - 0.02, s: 0.75 });
  await berdiri(D, [[1, 46, 73, 90, DEK], [6, 47.4, 73.4, -120, DEK], [2, -40, 5.4, 0, DEK], [1, -37, 5.6, 20, DEK], [6, 20, 24.6, 180, DEK], [2, 70, 73.6, 40, DEK]]);
  burung(D, [-50, -60], 30, 22, 9, 8); burung(D, [50, -40], 26, 30, 6, 4); D.pusat = [0, 0, -10];
  D.langit({ atas: '#7db7dd', bawah: '#f5ead8', meja: '#c9d2d4', jangkau: 158, arah: [-0.5, 0.6, 0.62], kabut: [380, 1300] });
}
