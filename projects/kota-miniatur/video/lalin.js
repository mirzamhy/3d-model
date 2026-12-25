// lalin.js: jaringan jalan modul 40 m, rute lajur kiri (Indonesia), dan simulasi arus bergaya IDM dengan lampu, palang, dan aturan bundaran.
import { K, RAD } from './dunia.js';

const LAJUR = 2.0; // jarak garis tengah lajur dari sumbu jalan 8 m
export class Jaringan {
  /** simpul: { A: { x, y, jenis: 'tikungan' | 'simpang' | 'bundaran' | 'lewat', hijau, fase: { S: 0, ... } } } */
  constructor(simpul) { this.S = simpul; }
  /** Rute tertutup melalui daftar simpul -> Lintasan lajur kiri. */
  rute(L, geser = LAJUR) {
    const n = L.length, N = L.map((k) => ({ k, ...this.S[k] })), arah = N.map((a, i) => { const b = N[(i + 1) % n], d = Math.hypot(b.x - a.x, b.y - a.y); return [(b.x - a.x) / d, (b.y - a.y) / d]; }), T = [], henti = [];
    N.forEach((q, i) => {
      const a = arah[(i - 1 + n) % n], b = arah[i], ka = [-a[1], a[0]], kb = [-b[1], b[0]], kr = a[0] * b[1] - a[1] * b[0], lurus = Math.abs(kr) < 1e-6;
      henti.push({ q, a, ka });
      if (q.jenis === 'bundaran') {
        const p0 = Math.atan2(-a[1], -a[0]), p1 = Math.atan2(b[1], b[0]); let d = p0 - p1; while (d <= 1e-6) d += 2 * Math.PI; const Rr = q.r ?? 14.8, m = 30 * RAD, P = [];
        P.push([q.x - a[0] * 27 + ka[0] * (geser + 0.3), q.y - a[1] * 27 + ka[1] * (geser + 0.3), 14]); const k = Math.max(1, Math.round((d - 2 * m) / (12 * RAD))); if (d > 2 * m) for (let j = 0; j <= k; j++) { const f = p0 - m - (d - 2 * m) * j / k; P.push([q.x + Rr * Math.cos(f), q.y + Rr * Math.sin(f), 9]); }
        P.push([q.x + b[0] * 27 + kb[0] * (geser + 0.3), q.y + b[1] * 27 + kb[1] * (geser + 0.3), 14]); T.push(...P);
      } else if (lurus) T.push([q.x + geser * ka[0], q.y + geser * ka[1], 0]);
      else { const kiri = kr > 0, r = q.jenis === 'tikungan' ? 14 + (kiri ? -geser : geser) : 10 + (kiri ? -geser : geser); T.push([q.x + geser * (ka[0] + kb[0]), q.y + geser * (ka[1] + kb[1]), r]); }
    });
    const P = new K.Lintasan(T.map(([x, y, r]) => [x, -y, r]), { tutup: true, halus: 1.6 }); P.henti = henti; return P;
  }
}
/** Jarak di lintasan tempat garis henti (r meter sebelum pusat simpul) dilewati. */
const garisHenti = (P, { q, a, ka }, r) => { const x = q.x - a[0] * r + ka[0] * LAJUR, z = -(q.y - a[1] * r + ka[1] * LAJUR); let b = 1e9, s = 0; for (let i = 0; i < P.n - 1; i += 2) { const p = P.P[i], d = Math.hypot(p[0] - x, p[1] - z), h = -Math.sin(P.th[i]) * a[0] + Math.cos(P.th[i]) * a[1]; if (h > 0.6 && d < b) { b = d; s = i * P.ds; } } return b < 3 ? s : null; };

/**
 * mobil: [{ P, s0, v0, depan, belakang }] depan/belakang = jarak bemper dari poros belakang (m).
 * aturan: lampu(t, simpul, arah) -> boleh jalan; palang: [{ x, y, r, tutup(t) }]. Hasil: fungsi (i, t) -> { s, v }.
 */
export function simulasi(mobil, { T = 90, dt = 0.1, awal = 25, lampu = null, palang = [], a = 1.3, b = 2.0, jarak0 = 1.8, th = 1.2 } = {}) {
  const n = mobil.length, N = Math.ceil((T + awal) / dt) + 1, S = [], W = [], s = mobil.map((m) => m.s0), v = mobil.map(() => 0); let minJ = 1e9;
  const mod = (x, L) => ((x % L) + L) % L;
  mobil.forEach((m) => { const P = m.P; m.stop = []; for (const h of P.henti ?? []) { if (h.q.fase) { const g = garisHenti(P, h, 15.3); if (g !== null) m.stop.push({ s: g, jenis: 'lampu', h }); } if (h.q.jenis === 'bundaran') { const g = garisHenti(P, h, 24); if (g !== null) m.stop.push({ s: g, jenis: 'beri', h }); } }
    for (const g of palang) for (let i = 1; i < P.n; i++) { const p = P.P[i - 1], q = P.P[i], d = (w) => Math.abs(-w[1] - g.y); if (Math.abs(p[0] - g.x) < 4 && d(p) >= g.r && d(q) < g.r) m.stop.push({ s: i * P.ds, jenis: 'palang', g }); }
    // batas laju dari kelengkungan: percepatan samping 2,2 m/s2, dibaca 14 m ke depan
    m.vk = new Float32Array(P.n); for (let i = 0; i < P.n; i++) m.vk[i] = Math.sqrt((m.amiring ?? 2.2) / Math.max(1e-4, Math.abs(P.k[i]))); });
  const pos = (m, x) => { const P = m.P, u = mod(x, P.L) / P.ds, i = Math.min(P.n - 2, Math.floor(u)), f = u - i, p = P.P[i], q = P.P[i + 1]; return [p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f]; };
  for (let j = 0; j < N; j++) {
    const t = j * dt - awal, badan = mobil.map((m, i) => { const L = []; for (let q = -m.belakang; q <= m.depan + 0.01; q += Math.min(1.6, (m.belakang + m.depan) / 2)) L.push(pos(m, s[i] + q)); L.push(pos(m, s[i] + m.depan)); return L; });
    const lihat = mobil.map((m, i) => { // kendaraan terdekat di koridor lajur sendiri
      const h = Math.min(45, 8 + v[i] * 3.2), at = pos(m, s[i]), dekat = []; for (let k = 0; k < n; k++) if (k !== i) { const q = badan[k][0]; if (Math.hypot(q[0] - at[0], q[1] - at[1]) < h + 26) dekat.push(k); } const hasil = [];
      for (const k of dekat) { let g = null; for (let d = 0; d <= h && g === null; d += 0.8) { const p = pos(m, s[i] + m.depan + d); for (const q of badan[k]) { const dx = q[0] - p[0], dz = q[1] - p[1]; if (dx * dx + dz * dz < (m.lebar ?? 1.75) ** 2) { const e = pos(m, s[i] + m.depan + d + 0.5), l = Math.hypot(e[0] - p[0], e[1] - p[1]) || 1; const u = (dx * (e[0] - p[0]) + dz * (e[1] - p[1])) / l; g = g === null ? d + u : Math.min(g, d + u); } } } if (g !== null) hasil.push([k, Math.max(0.05, g)]); }
      return hasil; });
    const ac = mobil.map((m, i) => { let g = 1e6, dv = 0; const P = m.P;
      for (const [k, d] of lihat[i]) { const balik = lihat[k].find((q) => q[0] === i); if (balik && (balik[1] > d + 0.3 ? false : balik[1] < d - 0.3 || i < k)) continue; if (d < g) { g = d; const p0 = pos(m, s[i] + m.depan + d), p1 = pos(m, s[i] + m.depan + d + 0.5), q0 = pos(mobil[k], s[k]), q1 = pos(mobil[k], s[k] + 0.5), c = ((p1[0] - p0[0]) * (q1[0] - q0[0]) + (p1[1] - p0[1]) * (q1[1] - q0[1])) / 0.25; dv = v[i] - v[k] * Math.max(0, Math.min(1, c)); } }
      for (const h of m.stop) { const d = mod(h.s - s[i] - m.depan, P.L); if (d > 80) continue; let tahan = false;
        if (h.jenis === 'lampu') tahan = !lampu(t, h.h.q, h.h.a); else if (h.jenis === 'palang') tahan = h.g.tutup(t);
        else { const q = h.h.q, w = Math.atan2(-h.h.a[1], -h.h.a[0]); if (d < 14) for (let k = 0; k < n && !tahan; k++) if (k !== i) for (const c of badan[k]) { const x = c[0] - q.x, y = -c[1] - q.y, r = Math.hypot(x, y); if (r > 19.5 || r < 10) continue; let f = Math.atan2(y, x) - w; f = Math.atan2(Math.sin(f), Math.cos(f)); if (f > -0.30 && f < 1.15) { tahan = true; break; } } }
        if (tahan && v[i] * v[i] / (2 * d + 0.01) < 3.4 && d + 0.4 < g) { g = d + 0.4; dv = v[i]; } }
      let v0 = m.v0; for (const d of [0, 4, 8, 13]) if (d <= 2 + v[i] * 1.6) v0 = Math.min(v0, Math.sqrt(m.vk[Math.floor(mod(s[i] + d, P.L) / P.ds)] ** 2 + 2 * 1.2 * d));
      const st = jarak0 + Math.max(0, v[i] * th + v[i] * dv / (2 * Math.sqrt(a * b))); return Math.max(-6, a * (1 - (v[i] / v0) ** 4 - (st / Math.max(0.25, g)) ** 2)); });
    for (let i = 0; i < n; i++) if (t >= 0) for (const [, d] of lihat[i]) minJ = Math.min(minJ, d);
    S.push(Float64Array.from(s)); W.push(Float32Array.from(v));
    for (let i = 0; i < n; i++) { const w = Math.max(0, v[i] + ac[i] * dt); s[i] += (v[i] + w) / 2 * dt; v[i] = w; }
  }
  const f = (i, t) => { const u = Math.min(N - 1.001, Math.max(0, (t + awal) / dt)), j = Math.floor(u), q = u - j, h = (S[j + 1][i] - S[j][i]), v0 = W[j][i] * dt, v1 = W[j + 1][i] * dt; // Hermite supaya laju mulus
    const s = S[j][i] + v0 * q + (3 * h - 2 * v0 - v1) * q * q + (v0 + v1 - 2 * h) * q * q * q; return { s, v: W[j][i] + (W[j + 1][i] - W[j][i]) * q }; };
  f.minJarak = minJ; f.T = T; f.jumlah = n; f.tempuh = mobil.map((m, i) => S[N - 1][i] - S[Math.round(awal / dt)][i]); return f;
}
