// gerak.js: kinematika aset kota. Dipakai uji fungsi (alat/uji.js) dan miniatur, supaya yang diuji = yang tampil.
// Sumbu Three.js: maju = -Z, kanan = +X, atas = +Y. Semua fungsi pose menerima keadaan mutlak (jarak, waktu), tanpa Clock.
import * as THREE from 'three';

export const G = 9.81;
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), X = V(1), Y = V(0, 1), Z = V(0, 0, 1);
export const nama = (o) => o.name.replace(/\.?\d{3}$/, '');
export const cari = (akar, n) => { let h = null; akar.traverse((o) => { if (!h && nama(o) === n) h = o; }); return h; };
// GLTFLoader memecah mesh multi-material jadi anak bernama <induk>_1, _2, ...; anak itu bukan simpul rig
const pecahan = (o) => o.isMesh && o.parent && o.name.startsWith(o.parent.name + '_') && /^\d+$/.test(o.name.slice(o.parent.name.length + 1));
export const semua = (akar, re) => { const h = []; akar.traverse((o) => { if (re.test(nama(o)) && !pecahan(o)) h.push(o); }); return h; };
const diam = (o) => (o.userData.q0 ??= o.quaternion.clone(), o.userData.p0 ??= o.position.clone(), o);
const Q = new THREE.Quaternion();
export const putar = (o, sumbu, sudut) => { diam(o); o.quaternion.copy(o.userData.q0).multiply(Q.setFromAxisAngle(sumbu, sudut)); };
export const geser = (o, x, y, z) => { diam(o); o.position.set(o.userData.p0.x + x, o.userData.p0.y + y, o.userData.p0.z + z); };
export const mulus = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
// sumbu Blender (x, y, z) ke Three.js (x, z, -y)
export const sumbuB = (e) => (e.sumbu_gerak ? V(e.sumbu_gerak[0], e.sumbu_gerak[2], -e.sumbu_gerak[1]) : { x: X, y: V(0, 0, -1), z: Y }[e.sumbu]);

// ---------------------------------------------------------------- lintasan
/** Lintasan panjang busur di bidang tanah dari titik [x, z] (sudut dibulatkan radius r), dihaluskan supaya kelengkungan kontinu. */
export class Lintasan {
  constructor(titik, { r = 8, tutup = false, ds = 0.1, halus = 1.2 } = {}) {
    const P = titik.map(([x, z, q]) => ({ x, z, r: q ?? r })), n = P.length, raw = [];
    for (let i = 0; i < n; i++) {
      const b = P[i], a = P[(i - 1 + n) % n], c = P[(i + 1) % n];
      if (!tutup && (i === 0 || i === n - 1)) { raw.push([b.x, b.z]); continue; }
      const la = Math.hypot(a.x - b.x, a.z - b.z), lc = Math.hypot(c.x - b.x, c.z - b.z), ux = (a.x - b.x) / la, uz = (a.z - b.z) / la, wx = (c.x - b.x) / lc, wz = (c.z - b.z) / lc;
      const cs = Math.min(1, Math.max(-1, ux * wx + uz * wz)), th = Math.acos(cs);
      if (Math.PI - th < 1e-3) { raw.push([b.x, b.z]); continue; }
      const d = Math.min(b.r / Math.tan(th / 2), la * 0.499, lc * 0.499), rr = d * Math.tan(th / 2), bis = Math.hypot(ux + wx, uz + wz), h = rr / Math.sin(th / 2), ox = b.x + (ux + wx) / bis * h, oz = b.z + (uz + wz) / bis * h;
      const a0 = Math.atan2(b.z + uz * d - oz, b.x + ux * d - ox); let da = Math.atan2(b.z + wz * d - oz, b.x + wx * d - ox) - a0; da = Math.atan2(Math.sin(da), Math.cos(da));
      const m = Math.max(2, Math.ceil(Math.abs(da) * rr / ds)); for (let j = 0; j <= m; j++) raw.push([ox + rr * Math.cos(a0 + da * j / m), oz + rr * Math.sin(a0 + da * j / m)]);
    }
    if (tutup) raw.push(raw[0].slice());
    this.tutup = tutup;
    let S = this.#ratakan(raw, ds);
    const w = Math.round(halus / ds);
    if (w > 0) for (let k = 0; k < 2; k++) { // dua kali rata-rata geser: kelengkungan naik linear seperti klotoid
      const N = S.length - (tutup ? 1 : 0), T = [];
      for (let i = 0; i < N; i++) { let x = 0, z = 0, c = 0; const ww = tutup ? w : Math.min(w, i, N - 1 - i); for (let j = -ww; j <= ww; j++) { const q = S[tutup ? (i + j + N * 4) % N : i + j]; x += q[0]; z += q[1]; c++; } T.push([x / c, z / c]); }
      if (tutup) T.push(T[0].slice()); S = this.#ratakan(T, ds);
    }
    const N = S.length; this.n = N; this.P = S; this.ds = this.L / (N - 1); this.th = new Float64Array(N); this.k = new Float64Array(N);
    const at = (i) => (tutup ? S[(i + (N - 1) * 4) % (N - 1)] : S[Math.min(N - 1, Math.max(0, i))]);
    for (let i = 0; i < N; i++) { const a = at(i - 1), b = at(i + 1); let t = Math.atan2(-(b[0] - a[0]), -(b[1] - a[1])); if (i) t += Math.round((this.th[i - 1] - t) / (2 * Math.PI)) * 2 * Math.PI; this.th[i] = t; }
    this.putaran = this.th[N - 1] - this.th[0]; if (tutup) this.putaran = Math.round(this.putaran / (2 * Math.PI)) * 2 * Math.PI;
    for (let i = 0; i < N; i++) { const lo = tutup ? i - 2 : Math.max(0, i - 2), hi = tutup ? i + 2 : Math.min(N - 1, i + 2); this.k[i] = (this.#th(hi) - this.#th(lo)) / ((hi - lo) * this.ds); }
  }
  #ratakan(R, ds) { const c = [0]; for (let i = 1; i < R.length; i++) c.push(c[i - 1] + Math.hypot(R[i][0] - R[i - 1][0], R[i][1] - R[i - 1][1])); this.L = c.at(-1); const n = Math.max(2, Math.round(this.L / ds)), O = []; for (let i = 0, j = 0; i <= n; i++) { const s = this.L * i / n; while (j < c.length - 2 && c[j + 1] < s) j++; const f = c[j + 1] > c[j] ? (s - c[j]) / (c[j + 1] - c[j]) : 0; O.push([R[j][0] + (R[j + 1][0] - R[j][0]) * f, R[j][1] + (R[j + 1][1] - R[j][1]) * f]); } return O; }
  #th(i) { const m = this.n - 1; return this.tutup ? this.th[((i % m) + m) % m] + Math.floor(i / m) * this.putaran : this.th[Math.min(m, Math.max(0, i))]; }
  /** Keadaan di jarak s: posisi, arah hadap (rotasi Y), kelengkungan (+ = belok kiri). */
  di(s) {
    const m = this.n - 1; let put = 0, u = s / this.ds;
    if (this.tutup) { put = Math.floor(s / this.L); u = (s - put * this.L) / this.ds; }
    const luar = this.tutup ? 0 : u < 0 ? u : u > m ? u - m : 0; u = Math.min(m, Math.max(0, u));
    const i = Math.min(m - 1, Math.floor(u)), f = u - i, a = this.P[i], b = this.P[i + 1], th = this.th[i] + (this.th[i + 1] - this.th[i]) * f + put * this.putaran, d = luar * this.ds;
    return { x: a[0] + (b[0] - a[0]) * f - Math.sin(th) * d, z: a[1] + (b[1] - a[1]) * f - Math.cos(th) * d, th, k: this.k[i] + (this.k[i + 1] - this.k[i]) * f };
  }
  /** Tabel integral f(kelengkungan) ds, dipakai untuk jarak gelinding tiap roda. */
  integral(f) {
    const m = this.n - 1, T = new Float64Array(m + 1); for (let i = 0; i < m; i++) T[i + 1] = T[i] + (f(this.k[i]) + f(this.k[i + 1])) / 2 * this.ds; const tot = T[m];
    return (s) => { let put = 0, u = s / this.ds; if (this.tutup) { put = Math.floor(s / this.L); u = (s - put * this.L) / this.ds; } const l = this.tutup ? 0 : u < 0 ? u : u > m ? u - m : 0; u = Math.min(m, Math.max(0, u)); const i = Math.min(m - 1, Math.floor(u)); return T[i] + (T[i + 1] - T[i]) * (u - i) + put * tot + l * this.ds; };
  }
  /** Arah gandengan (traktriks): titik gandeng berjarak c di belakang poros penarik, L ke poros gandengan. */
  gandengan(L, c = 0) {
    const m = this.n - 1, T = new Float64Array(m + 1); let p = this.th[0];
    for (let lap = 0; lap < (this.tutup ? 3 : 1); lap++) { if (lap) p -= this.putaran; for (let i = 0; i <= m; i++) { T[i] = p; if (i < m) { const g = (q, j) => (Math.sin(this.th[j] - q) - c * this.k[j] * Math.cos(this.th[j] - q)) / L, k1 = g(p, i), k2 = g(p + k1 * this.ds, i + 1); p += (k1 + k2) / 2 * this.ds; } } }
    return (s) => { let put = 0, u = s / this.ds; if (this.tutup) { put = Math.floor(s / this.L); u = (s - put * this.L) / this.ds; } u = Math.min(m, Math.max(0, u)); const i = Math.min(m - 1, Math.floor(u)); return T[i] + (T[i + 1] - T[i]) * (u - i) + put * this.putaran; };
  }
}

// ---------------------------------------------------------------- kendaraan beroda
const RODA = /^Wheel_/;
/** Sudut setir Ackermann tiap roda depan terhadap poros belakang. k = kelengkungan lintasan poros belakang (+ kiri). */
export const ackermann = (L, x, k) => Math.atan2(L * k, 1 + x * k); // x = posisi roda (kanan +); belok kiri: roda kanan lebih jauh dari pusat
export class Kendaraan {
  constructor(akar) {
    this.akar = akar; akar.updateMatrixWorld(true);
    let d = null; akar.traverse((o) => { if (!d && o.userData.jarak_sumbu) d = o; }); this.badan = d ?? akar; const e = this.e = this.badan.userData;
    const inv = this.badan.matrixWorld.clone().invert(), lok = (o) => o.getWorldPosition(V()).applyMatrix4(inv), roda = semua(akar, RODA).filter((o) => !/_T\d/.test(nama(o)));
    // poros tak bersetir = titik acuan lintasan (roda di sana tidak boleh bergeser menyamping)
    const setir = (o) => { for (let p = o; p && p !== akar; p = p.parent) if (/^Steer/.test(nama(p))) return p; return null; };
    this.roda = roda.map((o) => { const g = new THREE.Box3(); o.traverse((m) => { if (m.isMesh) { m.geometry.computeBoundingBox(); g.union(m.geometry.boundingBox); } }); const p = lok(o); return { o, setir: setir(o), x: p.x, z: p.z, r: (g.max.y - g.min.y) / 2, T: /^Wheel_R2/.test(nama(o)) }; });
    const mati = this.roda.filter((r) => !r.setir && !r.T); this.z0 = mati.reduce((a, r) => a + r.z, 0) / mati.length; this.duaRoda = !!e.caster && !e.roda_tiga;
    this.L = Math.max(...this.roda.map((r) => Math.abs(r.z - this.z0))); this.kmax = e.belok_maks ? Math.tan(e.belok_maks * Math.PI / 180) / this.L : 0;
    // roda setir di belakang (forklift, reach stacker): poros tetap ada di depan, L negatif
    this.roda.forEach((r) => { r.dz = this.z0 - r.z; }); this.engkol = cari(akar, 'Engkol'); this.pedal = ['Pedal_L', 'Pedal_R'].map((n) => cari(akar, n));
    this.belakang = cari(akar, 'Sendi'); this.king = cari(akar, 'Kingpin');
    // becak: seluruh bak berputar di satu pasak, porosnya p meter di depan pasak itu
    this.becak = e.poros_belok !== undefined ? cari(akar, 'Steer') : null; if (this.becak) { this.Lp = this.z0 - lok(this.becak).z; this.pp = this.L - this.Lp; }
  }
  pasang(L) {
    this.jalur = L; for (const r of this.roda) if (!r.T) { const f = this.becak && r.setir ? (k) => Math.sqrt(Math.max(0, 1 + (this.Lp ** 2 - this.pp ** 2) * k * k)) + r.x * k : (k) => Math.hypot(1 + r.x * k, r.dz * k); r.jarak = L.integral(f); }
    const inv = this.badan.matrixWorld.clone().invert(), lz = (o) => o.getWorldPosition(V()).applyMatrix4(inv).z;
    if (this.king) { const T = semua(this.king, /^Hub_T/), zk = lz(this.king); this.Lt = T.reduce((a, o) => a + lz(o), 0) / T.length - zk; this.ck = zk - this.z0; this.sudutG = L.gandengan(this.Lt, this.ck); }
    if (this.belakang) { const T = semua(this.belakang, /^Hub_R2/), zk = lz(this.belakang); this.Lt = T.reduce((a, o) => a + lz(o), 0) / T.length - zk; this.ck = zk - this.z0; this.sudutG = L.gandengan(this.Lt, this.ck); }
    if (this.sudutG) { // jarak gelinding roda gandengan: cos(beda sudut) dan putarannya
      const m = L.n - 1; this.rodaG = (this.king ? semua(this.king, /^Wheel_T/) : this.roda.filter((r) => r.T).map((r) => r.o)).map((o) => { const T = new Float64Array(m + 1), x = o.getWorldPosition(V()).applyMatrix4(inv).x; for (let i = 0; i < m; i++) { const s = (i + 0.5) * L.ds, b = L.di(s).th - this.sudutG(s), dp = (this.sudutG(s + 0.05) - this.sudutG(s - 0.05)) / 0.1, vk = Math.cos(b) + this.ck * L.di(s).k * Math.sin(b); T[i + 1] = T[i] + (vk + x * dp) * L.ds; } const bb = new THREE.Box3(); o.traverse((q) => { if (q.isMesh) { q.geometry.computeBoundingBox(); bb.union(q.geometry.boundingBox); } }); return { o, r: (bb.max.y - bb.min.y) / 2, T }; });
    }
    return this;
  }
  /** Letakkan kendaraan: s = jarak poros belakang di lintasan, v = laju (untuk rebah), y = tinggi permukaan jalan. */
  pose(s, v = 0, y = 0) {
    const L = this.jalur, q = L.di(s), a = this.akar, sudut = {};
    this.keadaan = q; a.rotation.order = 'YZX';
    const miring = this.duaRoda ? Math.atan(v * v * q.k / G) : 0; this.miring = miring; // tan(rebah) = v^2 k / g
    a.rotation.set(0, q.th, miring); a.position.set(q.x - Math.sin(q.th) * this.z0, y, q.z - Math.cos(q.th) * this.z0);
    for (const r of this.roda) {
      if (r.T) continue;
      if (r.setir && !this.becak) { const c = (this.e.caster ?? 0) * Math.PI / 180, d = ackermann(r.dz, r.x, q.k); putar(r.setir, Y, this.duaRoda ? Math.atan(Math.tan(d) * Math.cos(miring) / Math.cos(c)) : d); sudut[nama(r.o)] = d; }
      putar(r.o, X, -r.jarak(s) / r.r);
    }
    if (this.becak) { const k = Math.abs(q.k); putar(this.becak, Y, Math.sign(q.k) * (k < 1e-6 ? 0 : Math.asin(this.pp * k / Math.hypot(1, this.Lp * k)) + Math.atan(this.Lp * k))); }
    if (this.king) putar(this.king, Y, this.sudutG(s) - q.th);
    if (this.belakang) { const b = this.sudutG(s) - q.th; putar(this.belakang, Y, b); for (const o of (this.lipat ??= semua(a, /^Lipat_/))) putar(o, Y, b * o.userData.bagian); }
    if (this.rodaG) for (const r of this.rodaG) { const m = L.n - 1; let p = 0, u = s; if (L.tutup) { p = Math.floor(s / L.L); u -= p * L.L; } u /= L.ds; const i = Math.min(m - 1, Math.max(0, Math.floor(u))); putar(r.o, X, -(r.T[i] + (r.T[i + 1] - r.T[i]) * (u - i) + p * r.T[m]) / r.r); }
    if (this.engkol) { const b = this.roda.find((r) => !r.setir), th = -b.jarak(s) / b.r * this.e.gir_belakang / this.e.gir_depan; putar(this.engkol, X, th); for (const p of this.pedal) if (p) putar(p, X, -th); }
    return sudut;
  }
}

/** Kereta di lintasan: tiap bogie mengikuti rel, badan mengikuti tali busur dua bogie. */
export class Kereta {
  constructor(akar) { this.akar = akar; akar.updateMatrixWorld(true); const f = this.f = cari(akar, 'Bogie_F'), r = this.r = cari(akar, 'Bogie_R'); this.zf = f.getWorldPosition(V()).z; this.zr = r.getWorldPosition(V()).z; this.d = this.zr - this.zf; let e = null; akar.traverse((o) => { if (!e && o.userData.jari_roda) e = o.userData; }); this.rr = e.jari_roda; this.roda = semua(akar, /^Wheel_/); }
  pasang(L) { this.jalur = L; return this; }
  pose(s, y = 0) { // s = jarak bogie depan
    const a = this.jalur.di(s); let sb = s - this.d; for (let i = 0; i < 3; i++) { const b = this.jalur.di(sb); sb += Math.hypot(a.x - b.x, a.z - b.z) - this.d; }
    const b = this.jalur.di(sb), th = Math.atan2(-(a.x - b.x), -(a.z - b.z)), zc = (this.zf + this.zr) / 2, mx = (a.x + b.x) / 2, mz = (a.z + b.z) / 2; this.akar.rotation.set(0, th, 0); this.akar.position.set(mx - Math.sin(th) * zc, y, mz - Math.cos(th) * zc);
    putar(this.f, Y, a.th - th); putar(this.r, Y, b.th - th); for (const w of this.roda) putar(w, X, -s / this.rr);
  }
}

// ---------------------------------------------------------------- orang dan kerbau
const arah = (o, R, v, kutub) => { // -Y lokal ke v, muka (-Z lokal) condong ke kutub
  const y = v.clone().normalize().negate(), f = kutub.clone().addScaledVector(y, -kutub.dot(y)).normalize(), z = f.negate(), x = V().crossVectors(y, z);
  o.quaternion.setFromRotationMatrix(R.makeBasis(x, y, z)); };
const M4 = new THREE.Matrix4();
export const ik = (a, b, l1, l2, kutub) => { const d = b.clone().sub(a), D = d.length(), e = Math.min(D, (l1 + l2) * 0.9998), u = d.divideScalar(D), x = (l1 * l1 - l2 * l2 + e * e) / (2 * e), k = kutub.clone().addScaledVector(u, -kutub.dot(u)).normalize(); return { p: a.clone().addScaledVector(u, x).addScaledVector(k, Math.sqrt(Math.max(0, l1 * l1 - x * x))), kurang: D - l1 - l2 }; };
export class Orang {
  constructor(akar) { this.akar = akar; const c = (n) => cari(akar, n); this.e = akar.userData; this.pg = c('Pinggul'); this.bd = c('Badan'); this.kp = c('Kepala'); this.k = ['L', 'R'].map((s) => ({ s: s === 'L' ? -1 : 1, paha: c('Paha_' + s), lutut: c('Lutut_' + s), tapak: c('Telapak_' + s), lengan: c('Lengan_' + s), siku: c('Siku_' + s) })); this.y0 = this.pg.position.y; this.skala = this.e.tinggi / 1.66; }
  /** Kaki ke titik mata kaki (kerangka akar orang). pitch = sudut telapak, + = ujung naik. */
  kaki(i, t, pitch = 0) { const k = this.k[i], pk = k.paha.position, c = t.clone().sub(this.pg.position), h = ik(pk, c, this.e.paha, this.e.betis, V(k.s * 0.08, 0.35, -1)); arah(k.paha, M4, h.p.clone().sub(pk), V(0, 0.4, -1)); const q = k.paha.quaternion.clone().invert(), b = c.clone().sub(h.p).applyQuaternion(q); arah(k.lutut, M4, b, V(0, 0.2, -1).applyQuaternion(q)); const w = k.paha.quaternion.clone().multiply(k.lutut.quaternion).invert(); k.tapak.quaternion.copy(w).multiply(Q.setFromEuler(new THREE.Euler(pitch, -k.s * 0.1, 0, 'YXZ'))); return h.kurang; }
  tangan(i, t, kutub = V(this.k[i].s * 0.55, -0.75, 0.35)) { const k = this.k[i], R = this.bd.quaternion.clone().invert(), c = t.clone().sub(this.pg.position).sub(this.bd.position).applyQuaternion(R), a = k.lengan.position, h = ik(a, c, this.e.lengan_atas, this.e.lengan_bawah, kutub.clone().applyQuaternion(R)); arah(k.lengan, M4, h.p.clone().sub(a), V(0, 0.2, -1).applyQuaternion(R)); const q = k.lengan.quaternion.clone().invert(); arah(k.siku, M4, c.clone().sub(h.p).applyQuaternion(q), V(0, 1, -0.3).applyQuaternion(R).applyQuaternion(q)); return h.kurang; }
  /** Berjalan: s = jarak tempuh. Kaki tumpu bergerak mundur tepat secepat badan maju, jadi tidak menyeret. */
  jalan(s, fase = 0) {
    const p = this.e.langkah, c = s / (2 * p) + fase, m = this.skala, T = 0.62, turun = 0.047 * m, bola = 0.172 * m, tm = 0.060 * m, ta = this.e.tapak; let kurang = -9;
    this.pg.position.y = this.y0 - turun + 0.012 * m * Math.cos(4 * Math.PI * (c - 0.31)); this.pg.position.x = 0.014 * m * Math.sin(2 * Math.PI * (c - 0.06));
    for (const i of [0, 1]) { const f = (((c + i * 0.5) % 1) + 1) % 1, k = this.k[i], x = k.paha.position.x * 0.8; let maju, y = ta, pitch = 0;
      if (f < T) { maju = p * (T - 2 * f); const u = f / T; if (u > 0.60) { const a = 0.46 * mulus(0.60, 1.10, u); pitch = -a; maju += bola - (bola * Math.cos(a) - ta * Math.sin(a)); y = bola * Math.sin(a) + ta * Math.cos(a); } else if (u < 0.14) { const a = 0.26 * (1 - mulus(0, 0.14, u)); pitch = a; maju += -tm + tm * Math.cos(a) - ta * Math.sin(a) + 0; y = tm * Math.sin(a) + ta * Math.cos(a); } }
      else { const u = (f - T) / (1 - T), e0 = 0.46 * mulus(0.60, 1.10, 1), a0 = p * -T + bola - (bola * Math.cos(e0) - ta * Math.sin(e0)), y0 = bola * Math.sin(e0) + ta * Math.cos(e0), a1 = p * T - tm + tm * Math.cos(0.26) - ta * Math.sin(0.26), y1 = tm * Math.sin(0.26) + ta * Math.cos(0.26), w = mulus(0, 1, u); maju = a0 + (a1 - a0) * w; y = y0 + (y1 - y0) * u + 0.055 * m * Math.sin(Math.PI * u); pitch = -e0 * (1 - mulus(0, 0.45, u)) + 0.26 * mulus(0.35, 1, u); }
      kurang = Math.max(kurang, this.kaki(i, V(x, y, -maju), pitch)); const ay = 0.36 * Math.sin(2 * Math.PI * (c + i * 0.5 + 0.44)); arah(k.lengan, M4, V(k.s * 0.10, -1, ay * 0.9), V(0, 0, -1)); arah(k.siku, M4, V(-k.s * 0.04, -1, -0.18 - 0.16 * Math.max(0, -ay * 2)), V(0, 0, -1)); }
    diam(this.bd); this.bd.quaternion.setFromEuler(new THREE.Euler(-0.03, 0.06 * Math.sin(2 * Math.PI * (c + 0.44)), 0)); return kurang;
  }
  diri(t = 0, fase = 0) { const m = this.skala; this.pg.position.set(0.012 * m * Math.sin(t * 0.7 + fase), this.y0 - 0.006 * m, 0); for (const i of [0, 1]) { const k = this.k[i]; this.kaki(i, V(k.paha.position.x * 1.15, this.e.tapak, i ? 0.02 : -0.02), 0); arah(k.lengan, M4, V(k.s * 0.12, -1, 0.02 * Math.sin(t + fase)), V(0, 0, -1)); arah(k.siku, M4, V(-k.s * 0.04, -1, -0.16), V(0, 0, -1)); } this.bd.quaternion.setFromEuler(new THREE.Euler(-0.02 + 0.006 * Math.sin(t * 1.6 + fase), 0, 0)); this.kp.quaternion.setFromEuler(new THREE.Euler(0, 0.35 * Math.sin(t * 0.43 + fase * 3), 0)); }
}
/** Pengendara mengikuti kendaraan: tangan menempel di setang, kaki di pedal atau pijakan. */
export class Pengendara {
  constructor(orang, kend, { tangan = true } = {}) { for (const o of semua(kend.akar, /^Standar_Samping/)) putar(o, sumbuB(o.userData), o.userData.sudut_gerak * Math.PI / 180); // standar dilipat saat dikendarai
    this.o = new Orang(orang); this.kd = kend; const a = kend.badan; a.updateMatrixWorld(true); const st = this.st = tangan ? cari(kend.akar, 'Steer') : null; if (st) { diam(st); const q = st.quaternion.clone(); st.quaternion.copy(st.userData.q0); a.updateMatrixWorld(true); this.g = this.o.k.map((k) => { const p = V(0, -this.o.e.lengan_bawah, 0); k.siku.localToWorld(p); return st.worldToLocal(p); }); st.quaternion.copy(q); a.updateMatrixWorld(true); }
    if (kend.engkol) { this.p = this.o.k.map((k, i) => kend.pedal[i]); this.off = V(0, this.o.e.tapak + 0.012, 0.105 * this.o.skala); } }
  pose() { const w = this.o.akar; w.updateWorldMatrix(true, true); let kurang = -9; if (this.st) { this.st.updateWorldMatrix(true, false); this.g.forEach((g, i) => { kurang = Math.max(kurang, this.o.tangan(i, w.worldToLocal(this.st.localToWorld(g.clone())))); }); } if (this.p) this.p.forEach((p, i) => { p.updateWorldMatrix(true, false); kurang = Math.max(kurang, this.o.kaki(i, w.worldToLocal(p.getWorldPosition(V())).add(this.off), 0)); }); return kurang; }
}
export class Kerbau {
  constructor(akar) { this.akar = akar; let e = null; akar.traverse((o) => { if (!e && o.userData.langkah) e = o.userData; }); this.e = e; this.k = ['RL', 'FL', 'RR', 'FR'].map((n) => ({ a: diam(cari(akar, 'Kaki_' + n)), b: cari(akar, 'Lutut_' + n), depan: n[0] === 'F' })); this.badan = this.k[0].a.parent; this.kp = cari(akar, 'Kepala'); this.ek = cari(akar, 'Ekor'); }
  jalan(s, t = 0) { const p = this.e.langkah, T = 0.68; geser(this.badan, 0, -0.045, 0); let kurang = -9; this.k.forEach((k, i) => { const f = (((s / (p / T * 1) + i * 0.25) % 1) + 1) % 1; let maju, y = 0; if (f < T) maju = p * (0.5 - f / T); else { const u = (f - T) / (1 - T); maju = -p / 2 + p * mulus(0, 1, u); y = 0.10 * Math.sin(Math.PI * u); } const c = V(0, y - k.a.userData.p0.y + 0.045, -maju), h = ik(V(), c, this.e.paha, this.e.betis, V(0, 0, k.depan ? -1 : 1)); kurang = Math.max(kurang, h.kurang); arah(k.a, M4, h.p, V(0, 0, -1)); const q = k.a.quaternion.clone().invert(); arah(k.b, M4, c.sub(h.p).applyQuaternion(q), V(0, 0, -1).applyQuaternion(q)); });
    putar(this.kp, X, 0.06 * Math.sin(s / p * T * 4 * Math.PI)); putar(this.ek, Z, 0.35 * Math.sin(t * 2.1) * (0.5 + 0.5 * Math.sin(t * 0.37))); return kurang; }
  merumput(t) { geser(this.badan, 0, 0, 0); for (const k of this.k) { k.a.quaternion.copy(k.a.userData.q0); diam(k.b); k.b.quaternion.copy(k.b.userData.q0); } putar(this.kp, X, -0.55 + 0.05 * Math.sin(t * 1.7)); putar(this.ek, Z, 0.4 * Math.sin(t * 2.3)); }
}

// ---------------------------------------------------------------- air dan kapal
/** Jumlah gelombang Airy (dispersi perairan dalam w^2 = g k). */
export class Air { constructor(g = [[0.10, 22, 20], [0.07, 13, 70], [0.05, 8, -35], [0.03, 4.6, 110]]) { this.g = g.map(([a, l, d], i) => { const k = 2 * Math.PI / l; return { a, k, w: Math.sqrt(G * k), dx: Math.sin(d * Math.PI / 180), dz: Math.cos(d * Math.PI / 180), f: i * 1.7 }; }); }
  tinggi(x, z, t) { let y = 0; for (const g of this.g) y += g.a * Math.sin(g.k * (g.dx * x + g.dz * z) - g.w * t + g.f); return y; } }
/** Kapal: sarat tetap + respons oleng, angguk, naik-turun sebagai osilator teredam yang digerakkan gelombang (keadaan tunak, jadi langsung fungsi t). */
export class Kapal {
  constructor(akar) { this.akar = akar; let e = null; akar.traverse((o) => { if (!e && o.userData.sarat) e = o.userData; }); this.e = e; this.bal = semua(akar, /^Baling/); this.kem = semua(akar, /^(Kemudi|Azimut)/); this.rad = semua(akar, /^Radar/); }
  respons(w, T, z) { const r = w * T / (2 * Math.PI), d = Math.hypot(1 - r * r, 2 * z * r); return [1 / d, Math.atan2(2 * z * r, 1 - r * r)]; }
  pose({ x, z, th = 0, v = 0, t = 0, air = null, kemudi = 0, k = 0, muka = 0 }) {
    const e = this.e; let naik = 0, ol = 0, ang = 0; const fx = -Math.sin(th), fz = -Math.cos(th);
    if (air) for (const g of air.g) { const al = g.dx * fx + g.dz * fz, ly = g.dx * fz * -1 + g.dz * fx, we = Math.abs(g.w - g.k * v * al), ph = g.k * (g.dx * x + g.dz * z) - g.w * t + g.f; // penyaring panjang badan (Froude-Krylov): gelombang pendek saling meniadakan di sepanjang lambung
      const si = (u) => (Math.abs(u) < 1e-4 ? 1 : Math.sin(u) / u), kl = g.k * al * e.panjang / 2, kb = g.k * ly * e.lebar / 2, sm = Math.exp(-g.k * e.sarat), F = si(kl) * si(kb) * sm, A = F, B = si(kb) * sm * (Math.abs(kl) < 0.05 ? 0 : 3 * (Math.sin(kl) / kl - Math.cos(kl)) / (kl * kl)) * Math.sign(al), C = si(kl) * sm * Math.abs(Math.cos(kb));
      let [m, d] = this.respons(we, e.periode_naik_turun, 0.35); naik += g.a * A * m * Math.sin(ph + d); [m, d] = this.respons(we, e.periode_angguk, 0.35); ang += g.a * g.k * Math.abs(al) * B * m * Math.cos(ph + d); [m, d] = this.respons(we, e.periode_oleng, 0.12); ol += g.a * g.k * ly * C * m * Math.cos(ph + d); }
    // miring keluar saat berbelok: tan(miring) = v^2 k (KG - T/2) / (g GM)
    const belok = Math.atan(v * v * k * (e.kg - e.sarat / 2) / (G * e.gm)); this.hasil = { naik, oleng: ol, angguk: ang, belok };
    this.akar.rotation.order = 'YXZ'; this.akar.rotation.set(ang, th, ol - belok); const c = V(0, e.sarat, 0).applyEuler(this.akar.rotation); this.akar.position.set(x - c.x, muka + naik - c.y, z - c.z);
    for (const b of this.bal) putar(b, V(0, 0, -1), t * b.userData.rpm / 60 * 2 * Math.PI * (v > 0.01 ? 1 : 0)); for (const q of this.kem) putar(q, Y, kemudi); for (const r of this.rad) putar(r, Y, t * r.userData.rpm / 60 * 2 * Math.PI);
  }
}

// ---------------------------------------------------------------- derek peti kemas
/** Bandul tali di bawah troli yang dipercepat: solusi Duhamel untuk percepatan sepotong-sepotong, jadi langsung fungsi t. */
export const ayunan = (t, langkah, l, z = 0.05) => { const w = Math.sqrt(G / l), wd = w * Math.sqrt(1 - z * z); let y = 0; for (const [t0, a] of langkah) if (t > t0) { const u = t - t0; y -= a / (w * w) * (1 - Math.exp(-z * w * u) * (Math.cos(wd * u) + z * w / wd * Math.sin(wd * u))); } return y / l; };
export class Derek {
  constructor(akar) { const c = (n) => cari(akar, n); this.akar = akar; this.troli = diam(c('Troli')); this.kabel = diam(c('Kabel')); this.sp = diam(c('Spreader')); this.boom = c('Boom'); this.tali = semua(akar, /^Tali_Boom_/); }
  /** x = geser troli, h = turun spreader dari posisi atas (m, positif ke bawah), ay = sudut ayun. */
  pose(x, h, ay = 0) { geser(this.troli, x, 0, 0); const s = this.sp, k = this.kabel; s.position.y = s.userData.p0.y - h; const l0 = Math.abs(s.userData.p0.y - k.userData.p0.y), t0 = this.t0 ??= k.scale.y; k.scale.y = t0 + h; putar(k, Z, ay); const L = l0 + h; s.position.x = s.userData.p0.x + Math.sin(ay) * L; s.position.y = k.userData.p0.y - Math.cos(ay) * L; }
  /** Angkat boom (radian positif ke atas) dan arahkan ulang batang penarik. */
  angkat(a) { const e = this.boom.userData; putar(this.boom, sumbuB(e), a * Math.sign(e.maks)); this.akar.updateMatrixWorld(true); this.tali.forEach((o) => { if (!o.userData.ujung) return; diam(o); const u = o.userData.ujung, q = this.boom.localToWorld(V(u[0], u[2], -u[1])), p = o.getWorldPosition(V()); const d = q.sub(p); o.scale.y = d.length(); d.transformDirection(o.parent.matrixWorld.clone().invert()); o.quaternion.setFromUnitVectors(Y, d); }); }
}

// ---------------------------------------------------------------- lampu lalu lintas dan palang
/** Siklus fase: tiap fase hijau g, kuning 3 s, semua merah 2 s. */
export const lampu = (t, fase, hijau) => { const K = 3, M = 2, D = hijau.map((h) => h + K + M), C = D.reduce((a, b) => a + b, 0); let u = ((t % C) + C) % C, mulai = 0; for (let i = 0; i < D.length; i++) { if (i === fase) { const w = u - mulai; if (w >= 0 && w < hijau[i]) return { w: 'Hijau', sisa: hijau[i] - w, C }; if (w >= hijau[i] && w < hijau[i] + K) return { w: 'Kuning', sisa: hijau[i] + K - w, C }; let s = mulai - u; if (s <= 0) s += C; return { w: 'Merah', sisa: s, C }; } mulai += D[i]; } };
/** Palang kereta: 0 terbuka .. 1 tertutup. datang = daftar [masuk, keluar] saat kereta ada di perlintasan. */
export const palang = (t, datang, { awal = 22, turun = 8 } = {}) => { let p = 0; for (const [a, b] of datang) p = Math.max(p, mulus(a - awal + 6, a - awal + 6 + turun, t) * (1 - mulus(b + 2, b + 2 + turun, t))); return p; };
export const sirene = (t, datang, { awal = 22 } = {}) => datang.some(([a, b]) => t > a - awal && t < b + 4);

// ---------------------------------------------------------------- arus lalu lintas (Intelligent Driver Model)
/** Simulasi IDM pada satu lintasan tertutup. mobil: [{ s, L, v0 }], henti: [{ s, buka(t) }]. Hasil: fungsi (i, t) => { s, v }. */
export function arus(P, mobil, henti = [], { T = 120, dt = 1 / 30, a = 1.2, b = 1.8, s0 = 2.0, th = 1.3, batas = null } = {}) {
  const n = mobil.length, N = Math.ceil(T / dt) + 1, S = mobil.map(() => new Float64Array(N)), W = mobil.map(() => new Float32Array(N)), s = mobil.map((m) => m.s), v = mobil.map((m) => m.v ?? 0), lap = P.tutup ? P.L : Infinity; let minJ = 1e9;
  for (let j = 0; j < N; j++) { const t = j * dt, ac = [];
    for (let i = 0; i < n; i++) { S[i][j] = s[i]; W[i][j] = v[i]; const m = mobil[i]; let g = 1e6, dv = 0; for (let q = 0; q < n; q++) if (q !== i) { let d = s[q] - s[i]; if (P.tutup) d = ((d % lap) + lap) % lap; if (d > 0 && d < lap) { const e = d - mobil[q].belakang - m.depan; if (e < g) { g = e; dv = v[i] - v[q]; } } } minJ = Math.min(minJ, g);
      let v0 = m.v0; if (batas) v0 = Math.min(v0, batas(s[i] + v[i] * 1.2), batas(s[i])); 
      for (const h of henti) { let d = h.s - s[i] - m.depan; if (P.tutup) d = ((d % lap) + lap) % lap; if (d < 90 && !h.buka(t) && d > 0) { if (v[i] * v[i] / (2 * d + 0.01) < 3.2 && d + 0.6 < g) { g = d + 0.6; dv = v[i]; } } }
      const st = s0 + Math.max(0, v[i] * th + v[i] * dv / (2 * Math.sqrt(a * b))); ac[i] = Math.max(-6, a * (1 - (v[i] / v0) ** 4 - (st / Math.max(0.3, g)) ** 2)); }
    for (let i = 0; i < n; i++) { const vn = Math.max(0, v[i] + ac[i] * dt); s[i] += (v[i] + vn) / 2 * dt; v[i] = vn; } }
  const f = (i, t) => { const u = Math.min(N - 1.001, Math.max(0, t / dt)), j = Math.floor(u), q = u - j; return { s: S[i][j] + (S[i][j + 1] - S[i][j]) * q, v: W[i][j] + (W[i][j + 1] - W[i][j]) * q }; }; f.minJarak = minJ; return f;
}
