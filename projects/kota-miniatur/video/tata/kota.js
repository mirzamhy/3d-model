// Kota kecil: stasiun di jantung kota, jalan lingkar dengan dua perlintasan rel, masjid, gereja, sekolah, pasar, rumah.
import { arus, burung, berdiri, kereta, listrik, pejalan, perlintasan, pohon, ruas, tinggiPerlintasan, acak } from '../alat.js';

export default async function (D) {
  const X = 70, Y = 56, S = { SW: { x: -X, y: -Y, jenis: 'tikungan' }, NW: { x: -X, y: Y, jenis: 'tikungan' }, NE: { x: X, y: Y, jenis: 'tikungan' }, SE: { x: X, y: -Y, jenis: 'tikungan' } };
  D.alas([-112, -107, 112, 107], 0.0, { tebal: 3.4 });
  const R = 'BG_Rumput', P = 'BG_Paving', L = (a, b = R, z = 0.45) => D.lempeng(a, 0, z, b, b === P ? 1.2 : 4);
  for (const s of [-1, 1]) { const f = (y0, y1) => (s > 0 ? [y0, y1] : [-y1, -y0]), k = (x0, y0, x1, y1, b, z) => { const [a, c] = f(y0, y1); L([x0, a, x1, c], b, z); };
    k(-63, 16, 63, 49, R); k(-56, 5, 56, 16, R); k(-112, 63, 112, 107, R); for (const e of [-1, 1]) { const g = (x0, x1) => (e > 0 ? [x0, x1] : [-x1, -x0]), q = (x0, y0, x1, y1) => { const [a, c] = g(x0, x1); k(a, y0, c, y1); }; q(77, 16, 112, 63); q(84, 5, 112, 16); } }
  L([-34, -49, 34, -24.8], P, 0.46); L([-57, 9.7, 57, 12.1], P, 0.465);
  // jalan
  D.taruh('tikungan', -X, -Y, 0 - 270).taruh('tikungan', -X, Y, 0).taruh('tikungan', X, Y, -90).taruh('tikungan', X, -Y, 180);
  ruas(D, [-X, -Y], [X, -Y]); ruas(D, [-X, Y], [X, Y]); for (const x of [-X, X]) { ruas(D, [x, -Y], [x, 0], { p1: 16 }); ruas(D, [x, 0], [x, Y], { p0: 16 }); }
  // rel dan stasiun
  D.taruh('stasiun', 0, -11.1, 0, { z: 0.30 }); for (const s of [-1, 1]) D.taruh('rel_lurus', s * 44.5, 0, 0, { sx: 23 / 28 }).taruh('rel_lurus', s * 98, 0, 0);
  const A = await kereta(D, 'krl', { x0: -112, x1: 112, y: -1.9, muka: 0.72 - 0.028, arah: 1, jumlah: 3, v: 13, henti: 0, diam: 14, mulai: -8, jeda: 90 }), B = await kereta(D, 'krl', { x0: -112, x1: 112, y: 1.9, muka: 0.72 - 0.028, arah: -1, jumlah: 3, v: 13, henti: 0, diam: 14, mulai: 2, jeda: 90 });
  const pl = []; for (const x of [-X, X]) { const w = [...A.lewat(x), ...B.lewat(x)].sort((a, b) => a[0] - b[0]); pl.push(await perlintasan(D, x, 0, w, { awal: 14 })); (D.jadwal ??= {})[x] = w.filter((q) => q[1] > 0 && q[0] < 90).map((q) => q.map((v) => +v.toFixed(1))); }
  // blok dalam
  const z = 0.45; D.taruh('minimarket', -50, -38.4, 0, { z }).taruh('ruko', 49, -45.7, 0, { z }).taruh('sekolah', -30, 27, 180, { z }).taruh('gereja', 14.5, 42, 180, { z }).taruh('ruko', 46.5, 45.7, 180, { z });
  // lingkar luar
  D.taruh('masjid', -86, 87, 0, { z }).taruh('rusun', 45, 96, 0, { z }).taruh('spbu', 94, 77, 0, { z }).taruh('rumah_sakit', -20, 88, 0, { z }).taruh('pasar', 32, -79.6, 180, { z }).taruh('gedung_kolonial', 88, -78.6, 180, { z });
  const rm = ['rumah_minimalis', 'rumah_tipe36', 'rumah_minimalis', 'rumah_kampung', 'rumah_tipe36'], muka = { rumah_minimalis: 5.6, rumah_tipe36: 5.0, rumah_kampung: 5.4 };
  for (let i = 0; i < 4; i++) { const n = rm[(i * 3 + 1) % 5]; D.taruh(n, 20 + i * 11.6, 63 + muka[n], 0, { z }); }
  for (let i = 0; i < 9; i++) { const n = rm[(i * 3 + 2) % 5]; D.taruh(n, -100 + i * 11.6, -63 - muka[n], 180, { z }); }
  for (const [i, y] of [-52, -40.5, -29, -19, 19, 30, 41.5, 53].entries()) { const n = rm[(i * 2) % 5]; D.taruh(n, -77 - muka[n], y, 90, { z }); }
  for (const y of [-44, 27, 50.4]) D.taruh('ruko', 77 + 3.2, y, -90, { z }); D.taruh('balai_desa', 95.4, -21.5 + 2, -90, { z, s: 0.8 });
  // perabot jalan
  const l = (x, y, r) => D.taruh('lampu_jalan', x, y, r, { z: 0.46 }); for (const x of [-42, -21, 0, 21, 42]) { l(x, -Y - 4.6, 90); l(x + 10, -Y + 4.6, -90); l(x, Y + 4.6, -90); l(x + 10, Y - 4.6, 90); } for (const s of [-1, 1]) for (const y of [-31, 31]) { l(s * (X + 4.6), y, s > 0 ? 180 : 0); }
  D.taruh('halte', -14, -50.5, 0, { z: 0.46 }).taruh('papan_iklan', 62, -72, 200, { z }).taruh('gerobak', 22, -29, 20, { z: 0.46 }).taruh('gerobak', 25.4, -35, -40, { z: 0.46 }).taruh('warung', -36.6, -28.5, 0, { z }).taruh('tempat_sampah', -20, -28, 0, { z: 0.46 }).taruh('tempat_sampah', 24, -50, 0, { z: 0.46 });
  for (const x of [-46, -30, -14, 40]) D.taruh('bangku', x, 12.9, 0, { z }); for (const x of [-9, 9]) D.taruh('bangku', x, -30, 0, { z: 0.46 }); D.taruh('hidran', -30, -49.6, 0, { z: 0.46 }).taruh('hidran', 40, 49.8, 180, { z: 0.46 });
  listrik(D, [[-111, 62.2], [-66, 62.2], [-33, 62.2], [0, 62.2], [33, 62.2], [66, 62.2], [111, 62.2]]); listrik(D, [[-111, -62.2], [-66, -62.2], [-33, -62.2], [0, -62.2], [33, -62.2], [66, -62.2], [111, -62.2]]);
  // pohon
  const r = acak(5), T = []; for (const x of [-22, -11, 11, 22]) T.push([x, -36, 0.7]); for (let x = -58; x < 60; x += 9.5) if (Math.abs(x - 14) > 15) T.push([x + r() * 3, 14.0, 0.62]); for (const x of [-60, -34]) T.push([x, -20], [x - 2, -11]); for (const [x, y] of [[40, -22], [50, -18], [44, -11], [54, -28], [34, 24], [44, 22], [54, 26], [34, 18]]) T.push([x, y]);
  for (let x = -104; x < 4; x += 12) T.push([x + r() * 4, -87 - r() * 4], [x + 6 + r() * 4, -98 - r() * 4]); for (let y = -98; y < 60; y += 13) { if (Math.abs(y) > 8) T.push([-106 + r() * 3, y + r() * 4]); } for (const [x, y] of [[106, -48], [105, 8], [107, 38], [106, 52], [100, 22], [107, 101], [58, -101], [6, -68], [-58, 98], [-57, 72], [16, 100]]) T.push([x, y]); pohon(D, T, { s: 0.72 });
  for (const [x, y] of [[-27.4, -31], [27.4, -41], [-27, -45], [27, -46]]) D.taruh('palem_raja', x, y, x * 7, { z: 0.44, s: 0.8 });
  // lalu lintas: arah jarum jam di lajur luar, sebaliknya di lajur dalam
  const J = ['SW', 'NW', 'NE', 'SE'], K_ = ['SW', 'SE', 'NE', 'NW'], isi = ['mobil_mpv', 'angkot', 'motor_matik', 'mobil_city', 'motor_bebek', 'mobil_taksi', 'bus_kota', 'motor_matik', 'mobil_suv', 'bajaj', 'mobil_pikap'], balik = ['mobil_sedan', 'motor_sport', 'angkot', 'mobil_mpv', 'truk_boks', 'motor_bebek', 'mobil_polisi', 'mobil_city', 'ambulans', 'motor_matik', 'becak'];
  await arus(D, S, [...isi.map((n, i) => ({ n, rute: J, f: i / isi.length, v0: /motor/.test(n) ? 10 : /bajaj/.test(n) ? 7 : 9 })), ...balik.map((n, i) => ({ n, rute: K_, f: (i + 0.4) / balik.length, v0: /becak/.test(n) ? 3.6 : /motor/.test(n) ? 10 : 9, penumpang: n === 'becak' }))], { palang: pl, tinggi: tinggiPerlintasan(0) });
  // diam di pelataran stasiun
  for (const [n, x, y, a] of [['becak', -17, -41, 60], ['becak', -14.5, -41.5, 70], ['angkot', 8, -44.5, 90], ['mobil_taksi', 15, -44.5, 90], ['sepeda', -4, -26.6, 10], ['motor_bebek', 45, -30.5, 170], ['motor_matik', 46.2, -30.5, 172], ['ambulans', -2, 64.9, 90]]) { const k = await D.kendaraan(n, { isi: false }); k.akar.position.set(x, n === 'ambulans' ? 0.59 : 0.46, -y); k.akar.rotation.y = a * Math.PI / 180; }
  const pz = [[-30, -47.6], [30, -47.6], [30, -26.6], [-30, -26.6]], ut = [[-64, 50.6], [64, 50.6], [64, 18], [60, 10.9], [-60, 10.9], [-64, 18]], bl = (a) => [...a].reverse(), H = (x, y) => (Math.abs(x) > 56 && Math.abs(y) < 16 ? 0.30 : 0.465);
  await pejalan(D, [[1, pz, 0.02], [2, pz, 0.08, 1.1], [3, pz, 0.44, 1.35], [4, bl(pz), 0.2], [5, bl(pz), 0.62, 1.15], [6, pz, 0.75], [1, ut, 0.1], [4, ut, 0.13, 1.2], [2, bl(ut), 0.33], [3, bl(ut), 0.55], [6, ut, 0.7, 1.35], [5, bl(ut), 0.86]], { tinggi: H });
  await berdiri(D, [[1, -15.4, -51.7, 180], [4, -12.6, -51.8, 170], [5, 22.5, -31.2, 20], [3, -10, 1.6 - 6.2, 0, 1.71], [2, 3, -4.7, 10, 1.71], [6, 12, -4.6, -8, 1.71]]);
  burung(D, [20, 20], 55, 46, 8, 3);
  D.langit({ atas: '#8fbfe6', bawah: '#f6e6cf', meja: '#cdd6d8', jangkau: 160, arah: [-0.55, 0.62, 0.50] });
}
