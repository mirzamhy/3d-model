// alat.js: susunan yang dipakai beberapa miniatur: arus kendaraan, pejalan, kereta, jalan modul, pohon.
import * as THREE from 'three';
import { K, RAD, V3 } from './dunia.js';
import { Jaringan, simulasi } from './lalin.js';

export const acak = (b) => { let s = b >>> 0; return () => { s = (s + 0x6d2b79f5) >>> 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
const TROTOAR = 0.46;
/** Modul jalan lurus 20 m dari a ke b (denah), pusat simpul dikurangi 20 m tiap ujung. */
export function ruas(D, a, b, { p0 = 20, p1 = 20, tk } = {}) { const L = Math.hypot(b[0] - a[0], b[1] - a[1]), u = [(b[0] - a[0]) / L, (b[1] - a[1]) / L], l = L - p0 - p1, n = Math.max(1, Math.round(l / 20)), rot = Math.atan2(u[1], u[0]) / RAD - 90; for (let i = 0; i < n; i++) { const s = p0 + l * (i + 0.5) / n; D.taruh('jalan_lurus', a[0] + u[0] * s, a[1] + u[1] * s, rot, { sy: l / n / 20, tk }); } }

/** armada: [{ n, rute, f, v0, isi }] f = pecahan panjang rute. tinggi(x, y) = muka jalan. */
export async function arus(D, simpul, armada, { lampu = null, palang = [], tinggi = () => 0.30, T = 90, geserMotor = 3.0 } = {}) {
  const J = new Jaringan(simpul), jalur = new Map(), M = [];
  for (const q of armada) { const dua = /^(motor|sepeda|becak)/.test(q.n), g = dua ? geserMotor : 2.0, k = q.P ? '' : q.rute.join('>') + g; if (!q.P && !jalur.has(k)) jalur.set(k, J.rute(q.rute, g)); const P = q.P ?? jalur.get(k), kd = await D.kendaraan(q.n, { penumpang: q.penumpang, isi: q.isi !== false, cat: q.cat }); kd.pasang(P);
    const b = new THREE.Box3().setFromObject(kd.akar); if (kd.sopir) b.min.z = Math.min(b.min.z, -0.9); M.push({ kd, P, s0: q.f * P.L, v0: q.v0 ?? 8, depan: kd.z0 - b.min.z, belakang: Math.min(b.max.z - kd.z0, 13), lebar: q.lebar ?? (dua ? 1.15 : 1.75), amiring: q.amiring }); }
  const sim = simulasi(M, { T, lampu, palang }); D.arus = { sim, M, J };
  D.gerak.push((t) => { M.forEach((m, i) => { const { s, v } = sim(i, t), q = m.P.di(s), L = m.kd.L, c = Math.cos(q.th), d = Math.sin(q.th), h0 = tinggi(q.x, -q.z), h1 = tinggi(q.x - d * L, -(q.z - c * L)); m.kd.pose(s, v, h0); const an = Math.atan2(h1 - h0, L); if (Math.abs(an) > 1e-4) { m.kd.akar.rotation.x = an; m.kd.akar.position.y = h0 + Math.sin(an) * m.kd.z0; } m.v = v; if (m.kd.sopir) { m.kd.akar.updateMatrixWorld(true); m.kd.sopir.pose(); } }); });
  return D.arus;
}
/** Pejalan mengelilingi blok: kotak denah, arah +1/-1. */
export async function pejalan(D, daftar, { tinggi = () => TROTOAR } = {}) {
  for (const [i, titik, f, v = 1.25, r = 5] of daftar) { const o = await D.orang(i), P = new K.Lintasan(titik.map(([x, y]) => [x, -y]), { r, tutup: true }); const lj = v * o.skala; D.gerak.push((t) => { const s = f * P.L + t * lj, q = P.di(s); o.akar.position.set(q.x, tinggi(q.x, -q.z), q.z); o.akar.rotation.set(0, q.th, 0); o.jalan(s); }); }
}
export async function berdiri(D, daftar) { for (const [i, x, y, rot, z = TROTOAR] of daftar) { const o = await D.orang(i); o.akar.position.set(x, z, -y); o.akar.rotation.set(0, rot * RAD, 0); D.gerak.push((t) => o.diri(t, x * 1.7 + y)); } }
/** Kereta dari arah -x ke +x (arah = 1) atau sebaliknya; rangkaian n kereta, berhenti di s0 selama diam detik. */
export async function kereta(D, n, { x0, x1, y, muka, arah = 1, jumlah = 4, v = 14, henti = null, diam = 18, mulai = 0, jeda = 90, a = 0.9 } = {}) {
  const klip = [new THREE.Plane(V3(1), -x0), new THREE.Plane(V3(-1), x1)], Lr = 20.65, P = new K.Lintasan(arah > 0 ? [[x0 - 200, -y], [x1 + 200, -y]] : [[x1 + 200, -y], [x0 - 200, -y]], { halus: 0 }), R = []; for (let i = 0; i < jumlah; i++) { const o = await D.hidup(n, { klip }), k = new K.Kereta(o).pasang(P); R.push({ k, balik: i === jumlah - 1 }); D.uji.push({ n, j: 'kereta', o }); }
  const S0 = 200 - 12, S1 = 200 + (x1 - x0) + jumlah * Lr + 12, sh = henti === null ? null : 200 + (arah > 0 ? henti - x0 : x1 - henti) + jumlah * Lr / 2 - 3.4; // tengah rangkaian di henti
  const tb = v / a, sb = v * v / (2 * a), t1 = sh === null ? 0 : (sh - sb - S0) / v, gerakS = (u) => { if (u < 0) return S0; if (sh === null) return S0 + v * u; if (u < t1) return S0 + v * u; if (u < t1 + tb) { const w = u - t1; return sh - sb + v * w - a * w * w / 2; } if (u < t1 + tb + diam) return sh; const w = u - t1 - tb - diam; if (w < tb) return sh + a * w * w / 2; return sh + sb + v * (w - tb); };
  const kaki = (t) => gerakS((((t - mulai) % jeda) + jeda) % jeda);
  D.gerak.push((t) => { const s = kaki(t), ada = s > S0 + 0.01 && s < S1; R.forEach(({ k, balik }, i) => { k.akar.visible = ada; if (!ada) return; const c = s - i * Lr; if (!balik) k.pose(c - 3.4, muka); else { k.pose(c - 3.4, muka); k.akar.rotation.y += Math.PI; const q = P.di(c - 3.4 - k.d / 2); k.akar.position.set(q.x, muka, q.z); } }); });
  /** Waktu masuk dan keluar kereta di perlintasan pada x. */
  const lewat = (x, T = 240) => { const d = 200 + (arah > 0 ? x - x0 : x1 - x), O = []; let di = false, m = 0; for (let t = -60; t < T; t += 0.1) { const s = kaki(t), ada = s > d - 9 && s - jumlah * Lr < d + 9 && s > S0 + 0.01 && s < S1; if (ada && !di) { di = true; m = t; } if (!ada && di) { di = false; O.push([m, t]); } } return O; };
  return { lewat, kaki };
}
/** Lampu lalu lintas di tiap lengan simpang; mengembalikan fungsi izin untuk simulasi. */
export async function lampuSimpang(D, simpul, { hijau = 12, z = 0.46 } = {}) {
  const L = []; for (const [k, q] of Object.entries(simpul)) if (q.fase) for (const [ar, f] of Object.entries(q.fase)) { const o = await D.hidup('lampu_lalin'), a = { S: 0, T: 90, U: 180, B: 270 }[ar] * RAD, c = Math.cos(a), s = Math.sin(a), lx = -4.65, ly = -14.4; o.position.set(q.x + lx * c - ly * s, z, -(q.y + lx * s + ly * c)); o.rotation.y = a; L.push({ o, q, f, ny: ['Merah', 'Kuning', 'Hijau'].map((w) => [w, K.semua(o, new RegExp('^Nyala_' + w))]), hm: K.cari(o, 'Hitung_Mundur') }); }
  const HJ = (q) => q.hijau ?? Object.keys(q.fase).map(() => hijau), st = (t, q, f) => K.lampu(t + (q.geser ?? 0), f, HJ(q));
  D.gerak.push((t) => { for (const l of L) { const w = st(t, l.q, l.f).w; for (const [n, os] of l.ny) for (const o of os) o.scale.setScalar(n === w ? 1 : 0.001); } });
  return (t, q, a) => { const k = Math.abs(a[0]) > 0.5 ? (a[0] > 0 ? 'B' : 'T') : a[1] > 0 ? 'S' : 'U', f = q.fase[k]; return f === undefined || st(t, q, f).w === 'Hijau'; };
}
/** Perlintasan rel hidup: palang turun dan lampu silang berkedip menurut jadwal kereta. */
export async function perlintasan(D, x, y, lewat, { awal = 20 } = {}) {
  const o = await D.hidup('rel_perlintasan'); o.position.set(x, 0, -y); D.pijak.push(o); const P = ['Selatan', 'Utara'].map((n) => K.cari(o, 'Palang_' + n)), L = K.semua(o, /^Lampu_(Selatan|Utara)_/), W = lewat;
  D.gerak.push((t) => { const p = K.palang(t, W, { awal }), si = K.sirene(t, W, { awal }); for (const q of P) K.putar(q, K.sumbuB(q.userData), (1 - p) * q.userData.maks * RAD); L.forEach((l) => l.scale.setScalar(si && ((Math.floor(t * 1.5) + (+K.nama(l).slice(-1))) % 2) ? 1 : 0.001)); });
  return { x, y, r: 7.6, tutup: (t) => K.sirene(t, W, { awal }) };
}
export const tinggiPerlintasan = (y0) => { const Y = [-16, -11, -8, -5, -3.6, 3.6, 5, 8, 11, 16], Z = [0, 0, 0.10, 0.32, 0.41, 0.41, 0.32, 0.10, 0, 0]; return (x, y) => { const d = y - y0; if (d <= -11 || d >= 11) return 0.30; let i = 0; while (Y[i + 1] < d) i++; return 0.30 + Z[i] + (Z[i + 1] - Z[i]) * (d - Y[i]) / (Y[i + 1] - Y[i]); }; };
/** Sebar pohon di titik denah dengan ukuran dan putaran acak. */
export const pohon = (D, titik, { n = 'pohon_peneduh', z = 0.44, s = 0.8, b = 1 } = {}) => { const r = acak(b); for (const [x, y, k] of titik) D.taruh(n, x, y, r() * 360, { z, s: s * (0.85 + 0.35 * r()) * (k ?? 1) }); };
/** Deretan tiang listrik dengan kabel melengkung (lendutan 1,6% bentang). */
export function listrik(D, titik, z = () => 0.46) {
  const n = titik.length, T = titik.map(([x, y], i) => { const a = titik[Math.max(0, i - 1)], b = titik[Math.min(n - 1, i + 1)], r = Math.atan2(b[1] - a[1], b[0] - a[0]) - Math.PI / 2; const h = z(x, y); D.taruh('tiang_listrik', x, y, r / RAD, { z: h }); return { x, y, h, c: Math.cos(r), s: Math.sin(r) }; }), P = [], m = new THREE.MeshStandardMaterial({ color: '#23282b', roughness: 0.7 });
  for (let i = 0; i + 1 < n; i++) for (const [k, q, tb] of [[-0.85, 10.93, 0.022], [0, 11.33, 0.022], [0.85, 10.93, 0.022], [0.19, 8.0, 0.045]]) { const a = T[i], b = T[i + 1], p = (o) => V3(o.x + k * o.c, o.h + q, -(o.y + k * o.s)), A = p(a), B = p(b), L = A.distanceTo(B), C = Array.from({ length: 13 }, (_, j) => { const u = j / 12, v = A.clone().lerp(B, u); v.y -= 4 * u * (1 - u) * L * 0.016; return v; }); const g = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(C), 16, tb, 4), o = new THREE.Mesh(g, m); o.castShadow = true; o.userData.kabel = true; D.sc.add(o); }
}
/** Truk peti yang parkir; mengembalikan letak peti di atas sasisnya lalu melepas petinya. */
export async function trukTunggu(D, x, y, z, rot) { const o = await D.hidup('truk_kontainer'), b = new THREE.Box3(); o.updateMatrixWorld(true); const L = []; o.traverse((m) => { if (m.isMesh && /^KT_/.test(m.material.name)) { b.expandByObject(m); L.push(m); } }); for (const m of L) m.removeFromParent(); const c = b.getCenter(V3()), a = rot * RAD; o.position.set(x - (c.x * Math.cos(a) + c.z * Math.sin(a)), z, -y - (-c.x * Math.sin(a) + c.z * Math.cos(a))); o.rotation.y = a; o.updateMatrixWorld(true); D.diam.push({ n: 'truk_tunggu', o }); return { o, atas: z + b.max.y }; }
/** Burung sederhana mengepak, terbang melingkar. */
export function burung(D, c, r, h, n = 7, b = 3) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, -0.5, 0, 0, 0.45, 1.05, 0, 0.1, 0, 0, -0.5, -1.05, 0, 0.1, 0, 0, 0.45], 3)); g.computeVertexNormals(); const m = new THREE.MeshStandardMaterial({ color: '#f4f4f0', roughness: 0.8, side: 2 }), a = acak(b), B = []; for (let i = 0; i < n; i++) { const o = new THREE.Mesh(g.clone(), m); o.castShadow = true; D.sc.add(o); B.push({ o, f: i * 0.12 + a() * 0.08, d: a() * 5, k: a() * 4 }); }
  D.gerak.push((t) => B.forEach(({ o, f, d, k }) => { const u = t * 0.16 - f, R = r + d; o.position.set(c[0] + R * Math.cos(u), h + k + 1.2 * Math.sin(t * 0.5 + f * 9), -(c[1] + R * Math.sin(u))); o.rotation.set(0, u, 0.25, 'YXZ'); const w = Math.sin(t * 7.5 + f * 30) * 0.42 * (Math.sin(t * 0.7 + f * 20) > -0.2 ? 1 : 0.15), p = o.geometry.attributes.position; p.setY(2, w); p.setY(4, w); p.needsUpdate = true; })); }
/** Peralihan 0..d dengan laju v dan percepatan a (trapesium). Hasil { T, s(t), langkah } untuk ayunan. */
const pindah = (d, v, a) => { const D = Math.abs(d), g = Math.sign(d) || 1, tb = Math.min(v / a, Math.sqrt(D / a)), vm = a * tb, tc = D > 0 ? (D - vm * tb) / Math.max(vm, 1e-6) : 0, T = 2 * tb + tc; return { T, s: (t) => { if (t <= 0) return 0; if (t >= T) return d; if (t < tb) return g * a * t * t / 2; if (t < tb + tc) return g * (vm * tb / 2 + vm * (t - tb)); const u = T - t; return g * (D - a * u * u / 2); }, langkah: (t0) => [[t0, g * a], [t0 + tb, -g * a], [t0 + tb + tc, -g * a], [t0 + T, g * a]] }; };
/**
 * Siklus derek memindah satu peti: ambil dan taruh = { u, z } dengan u = geser troli (m), z = muka atas peti (dunia).
 * Pengait turun, mengunci, naik, troli berjalan sambil peti mengayun, turun, lepas, kembali.
 */
export async function siklusDerek(D, akar, { ambil, taruh, peti, mulai = 0, jeda = 88, v = 2.6, a = 0.45, vh = 1.1, ah = 0.5, sisa = 3.2, naik = 0 } = {}) {
  D.peti.push({ ...peti, jeda }); D.diam.push({ n: 'derek', o: akar }); const d = new K.Derek(akar); d.pose(0, 0); akar.updateMatrixWorld(true); const y0 = d.sp.getWorldPosition(V3()).y, l0 = Math.abs(d.sp.userData.p0.y), T = [], ha = y0 - ambil.z, ht = y0 - taruh.z, hs = Math.max(-naik, Math.min(ha, ht) - sisa); let t = 0, u = ambil.u, h = hs; const lk = [];
  const troli = (ke) => { const p = pindah(ke - u, v, a), u0 = u; T.push({ t0: t, T: p.T, j: 'u', f: (x) => u0 + p.s(x) }); lk.push(...p.langkah(t)); t += p.T; u = ke; }, kait = (ke) => { const p = pindah(ke - h, vh, ah), h0 = h; T.push({ t0: t, T: p.T, j: 'h', f: (x) => h0 + p.s(x) }); t += p.T; h = ke; };
  t += 1; kait(ha); t += 2; const tk = t; kait(hs); troli(taruh.u); t += 5; kait(ht); t += 2; const tl = t; kait(hs); troli(ambil.u); const C = t;
  const nilai = (j, x, aw) => { let r = aw; for (const s of T) if (s.j === j) { if (x >= s.t0) r = s.f(x - s.t0); } return r; }, tempat = (U, z) => { const q = akar.localToWorld(V3(d.troli.userData.p0.x + U, 0, 0)); return [q.x, z - peti.t, q.z]; };
  const awalU = ambil.u; D.gerak.push((w) => { const x = Math.min(C, Math.max(0, (((w - mulai) % jeda) + jeda) % jeda)), U = nilai('u', x, awalU), H = nilai('h', x, hs), ay = K.ayunan(x, lk, Math.max(4, l0 + H - 1)); d.pose(U, H, ay); akar.updateMatrixWorld(true);
    if (x < tk) peti.o.position.set(...tempat(ambil.u, ambil.z)); else if (x > tl) peti.o.position.set(...tempat(taruh.u, taruh.z)); else { const p = d.sp.getWorldPosition(V3()); peti.o.position.set(p.x, p.y - peti.t, p.z); } peti.o.rotation.y = akar.rotation.y; });
  return { C, d };
}
/** Buih haluan dan ekor kapal: pita di muka air sepanjang jejaknya. jejak(t) -> { x, z, th, v }. */
export function buih(D, jejak, { panjang, lebar, tahan = 16 }) {
  const n = 40, P = new Float32Array((n + 1) * 4 * 3), C = new Float32Array((n + 1) * 4 * 4), I = []; for (let i = 0; i < n; i++) for (const b of [0, 2]) { const q = i * 4 + b; I.push(q, q + 1, q + 4, q + 1, q + 5, q + 4); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('color', new THREE.BufferAttribute(C, 4)); g.setIndex(I);
  const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: '#eef7f8', vertexColors: true, transparent: true, depthWrite: false, side: 2, polygonOffset: true, polygonOffsetFactor: -2 })); m.frustumCulled = false; m.renderOrder = 3; D.sc.add(m);
  D.gerak.push((t) => { const [bx0, by0, bx1, by1] = D.airBatas; for (let i = 0; i <= n; i++) { const u = i / n, q = jejak(t - u * tahan), kx = Math.cos(q.th), kz = -Math.sin(q.th), fx = -Math.sin(q.th), fz = -Math.cos(q.th), w = lebar * (0.42 + 0.9 * u), tb = lebar * (0.10 + 0.30 * u), al = Math.min(1, q.v / 3) * (1 - u) ** 1.6 * 0.55; [[-1, w], [-1, w - tb], [1, w - tb], [1, w]].forEach(([s, r], k) => { const j = i * 4 + k, X = q.x + kx * s * r + fx * panjang * 0.28, Z = q.z + kz * s * r + fz * panjang * 0.28, dl = X > bx0 && X < bx1 && -Z > by0 && -Z < by1; P[j * 3] = X; P[j * 3 + 1] = D.mukaAir + D.air.tinggi(X, Z, t) + 0.05; P[j * 3 + 2] = Z; C[j * 4] = C[j * 4 + 1] = C[j * 4 + 2] = 1; C[j * 4 + 3] = dl ? al * (k === 0 || k === 3 ? 0.15 : 1) : 0; }); } g.attributes.position.needsUpdate = g.attributes.color.needsUpdate = true; });
}
/** Kapal menyusuri lintasan; s(t) = jarak. */
export async function kapal(D, n, titik, s, { muka = 0, r = 40, tutup = false, ekor = true, skala = 1 } = {}) {
  const o = await D.hidup(n), k = new K.Kapal(o), P = (D.uji.push({ n, j: 'kapal', o }), new K.Lintasan(titik.map(([x, y]) => [x, -y]), { r, tutup, halus: 6, ds: 0.25 })), jejak = (t) => { const a = s(t), v = (s(t + 0.05) - s(t - 0.05)) / 0.1, q = P.di(a); return { ...q, v }; };
  D.gerak.push((t) => { const q = jejak(t); k.pose({ x: q.x, z: q.z, th: q.th, v: q.v, k: q.k, kemudi: Math.max(-0.5, Math.min(0.5, -q.k * k.e.panjang * 0.9)), t, air: D.air, muka }); }); if (ekor) buih(D, jejak, { panjang: k.e.panjang, lebar: k.e.lebar }); return { k, jejak };
}
/** Pita jalan di atas medan: mengikuti Lintasan, tinggi dari fungsi h. */
export function pita(D, P, a, b, h, bahan, { naik = 0.05, ubin = 4, langkah = 0.8, dari = 0, ke = null } = {}) {
  const L = (ke ?? P.L) - dari, n = Math.ceil(L / langkah), m = Math.max(2, Math.ceil(Math.abs(b - a) / 0.6)), p = [], u = [], I = []; for (let i = 0; i <= n; i++) { const s = dari + L * i / n, q = P.di(s); for (let j = 0; j <= m; j++) { const w = a + (b - a) * j / m, x = q.x + Math.cos(q.th) * w, z = q.z - Math.sin(q.th) * w; p.push(x, h(x, -z) + naik, z); u.push(x / ubin, -z / ubin); if (i < n && j < m) { const e = i * (m + 1) + j; I.push(e, e + 1, e + m + 1, e + 1, e + m + 2, e + m + 1); } } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(u, 2)); g.setIndex(I); g.computeVertexNormals(); const o = new THREE.Mesh(g, typeof bahan === 'string' ? D.nm(bahan) ?? new THREE.MeshStandardMaterial({ color: bahan, roughness: 0.9 }) : bahan); o.receiveShadow = true; D.sc.add(o); return o;
}
