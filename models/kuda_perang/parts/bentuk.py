"""Alat bentuk tambahan di atas models/manekin/field.py: tabung melengkung, dan jaring permukaan dari medan jarak.

Koordinat dunia: x = kiri kuda, -Y = depan, Z = atas, satuan meter.
Titik anatomi ditulis (f, z, x) dengan f = maju, supaya cocok dengan foto tampak samping.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "manekin"))
from field import MARGIN, Bump, Chain, Ellipsoid, Field, Part, Ridge, smooth_profile, unit  # noqa: E402,F401


def P(f, z, x=0.0):
    return np.array((x, -f, z), float)


def PP(rows):
    return np.array([P(*r) for r in rows])


def spline(pts, n):
    """Catmull-Rom sentripetal lewat titik-titik, diambil n contoh berjarak sama."""
    p = np.asarray(pts, float)
    if len(p) == 2:
        return p[0] + (p[1] - p[0]) * np.linspace(0, 1, n)[:, None]
    ext = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(ext) - 2):
        a, b, c, d = ext[i - 1:i + 3]
        t0 = 0.0
        t1 = t0 + np.linalg.norm(b - a) ** .5
        t2 = t1 + np.linalg.norm(c - b) ** .5
        t3 = t2 + np.linalg.norm(d - c) ** .5
        t = np.linspace(t1, t2, 40, endpoint=False)[:, None]
        A1 = (t1 - t) / (t1 - t0) * a + (t - t0) / (t1 - t0) * b
        A2 = (t2 - t) / (t2 - t1) * b + (t - t1) / (t2 - t1) * c
        A3 = (t3 - t) / (t3 - t2) * c + (t - t2) / (t3 - t2) * d
        B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2
        B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3
        out.append((t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2)
    out = np.vstack(out + [p[-1:]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))]
    g = np.linspace(0, s[-1], n)
    return np.stack([np.interp(g, s, out[:, k]) for k in range(out.shape[1])], 1)


class Sweep(Part):
    """Tabung sepanjang garis lengkung. rows: (f, z, x, r_luar, r_dalam, r_depan, r_belakang, n).

    'depan' mengikuti arah `front` yang ditegakluruskan pada garis; 'luar' = +x."""

    def __init__(self, rows, front, group=None, k=0.0, both=False, n=72, op="add"):
        super().__init__(group, k, both)
        self.op = op
        rows = np.asarray(rows, float)
        pts = PP(rows[:, :3])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        fine = spline(pts, 600)
        # posisi baris pada garis halus, supaya jari-jari jatuh tepat di titiknya
        si = np.array([np.argmin(((fine - q) ** 2).sum(1)) for q in pts]) / 599.0
        si[0], si[-1] = 0, 1
        self.c = spline(pts, n)
        g = np.linspace(0, 1, n)
        self.R = np.stack([smooth_profile(si, rows[:, j], g, 0.012) for j in range(3, 8)], 1)
        t = np.gradient(self.c, axis=0)
        self.T = t / np.linalg.norm(t, axis=1)[:, None]
        fr = np.asarray(front, float)
        v = fr - self.T * (self.T @ fr)[:, None]
        self.V = v / np.linalg.norm(v, axis=1)[:, None]
        u = np.cross(self.V, self.T)
        u *= np.sign(u[:, :1] + 1e-12)
        self.U = u
        r = self.R[:, :4].max()
        self.lo, self.hi = self.c.min(0) - r, self.c.max(0) + r

    def dist(self, p):
        out = np.empty(len(p))
        a, ab = self.c[:-1], np.diff(self.c, axis=0)
        L2 = (ab * ab).sum(1)
        for i in range(0, len(p), 20000):
            q = p[i:i + 20000]
            t = np.clip((q @ ab.T - (a * ab).sum(1)) / L2, 0, 1)
            aa = (a * a).sum(1) + 2 * t * (a * ab).sum(1) + t * t * L2
            d2 = (q * q).sum(1)[:, None] - 2 * (q @ a.T + t * (q @ ab.T)) + aa
            j = d2.argmin(1)
            u, top = j + t[np.arange(len(q)), j], len(a)
            for _ in range(3):  # luncurkan ke titik yang tegak lurus garis halusnya, bukan patahannya
                j = np.minimum(u.astype(int), top - 1)
                w = (u - j)[:, None]
                e = q - (self.c[j] * (1 - w) + self.c[j + 1] * w)
                T = self.T[j] * (1 - w) + self.T[j + 1] * w
                u = np.clip(u + np.clip((e * T).sum(1) / np.sqrt(L2[j]), -2, 2), 0, top)
            j = np.minimum(u.astype(int), top - 1)
            w = (u - j)[:, None]
            mix = lambda A: A[j] * (1 - w) + A[j + 1] * w
            e = q - mix(self.c)
            U, V, T, R = mix(self.U), mix(self.V), mix(self.T), mix(self.R)
            du, dv, dt = (e * U).sum(1), (e * V).sum(1), np.abs((e * T).sum(1))
            ends = (u <= 0) | (u >= top)
            ru = np.where(du > 0, R[:, 0], R[:, 1])
            rv = np.where(dv > 0, R[:, 2], R[:, 3])
            m = R[:, 4]
            rho = np.sqrt(du * du + dv * dv) + 1e-7
            k0 = ((np.abs(du) / ru) ** m + (np.abs(dv) / rv) ** m) ** (1 / m) + 1e-9
            d = rho - rho / k0
            dt = np.where(ends, dt, 0)
            out[i:i + 20000] = np.where(ends, np.hypot(np.maximum(d, 0), dt) + np.minimum(d, 0) * (dt < 1e-9), d)
        return -out if self.op == "cut" else out  # Field menafsirkan 'cut' sebagai jarak yang sudah dibalik


def basis(*ax):
    """Kolom = sumbu lokal; dipakai Ellipsoid dan Bump yang miring. Sumbu ditulis (f, z, x)."""
    a = unit(P(*ax[0]))
    b = P(*ax[1])
    b = unit(b - a * (a @ b))
    return np.stack([a, b, np.cross(a, b)], 1)


_F = None


def _siap(buat):
    global _F
    _F = buat()


def _hitung(p):
    return _F(p)


class Paralel:
    """Menghitung medan di beberapa proses. buat = fungsi tingkat modul yang membuat Field."""

    def __init__(self, buat, n=7):
        import multiprocessing as mp
        self.n, self.pool = n, mp.Pool(n, _siap, (buat,))

    def __call__(self, p, *_):
        p = np.asarray(p, float).reshape(-1, 3)
        k = max(1, int(np.ceil(len(p) / 12000)))
        return np.concatenate(self.pool.map(_hitung, np.array_split(p, k), 1))

    gradient, project = Field.gradient, Field.project

    def tutup(self):
        self.pool.close()
        self.pool.join()


def jaring(field, lo, hi, h, blok=None):
    """Surface nets jarang: hanya blok di dekat permukaan yang dihitung. Hasil segi empat."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    blok = blok or max(3, int(.068 / h))
    nb = np.ceil((hi - lo) / (h * blok)).astype(int)
    n = nb * blok + 1
    B = np.stack(np.meshgrid(*[np.arange(k) for k in nb], indexing="ij"), -1).reshape(-1, 3)
    d = field(lo + (B + .5) * blok * h)
    B = B[np.abs(d) < min(blok * h * 1.1, .0795)]
    val = np.full(n, 1.0, np.float32)
    o = np.stack(np.meshgrid(*[np.arange(blok + 1)] * 3, indexing="ij"), -1).reshape(-1, 3)
    for i in range(0, len(B), 1500):
        idx = (B[i:i + 1500, None] * blok + o).reshape(-1, 3)
        val[idx[:, 0], idx[:, 1], idx[:, 2]] = field(lo + idx * h)
    # isi bagian dalam yang tidak dihitung supaya tandanya benar
    done = np.zeros(nb, bool)
    done[tuple(B.T)] = True
    A = np.stack(np.nonzero(~done), 1)
    inner = A[field(lo + (A + .5) * blok * h) < 0]
    for b in inner:
        s = tuple(slice(c * blok + 1, (c + 1) * blok) for c in b)
        val[s] = -1.0
    for b in inner:
        s = tuple(slice(c * blok, (c + 1) * blok + 1) for c in b)
        w = val[s]
        w[w == 1.0] = -1.0
    # sudut yang tandanya berpola papan catur membuat tepi bermuka empat; tutup celahnya
    for _ in range(12):
        neg, ubah = val < 0, 0
        for ax in range(3):
            a, b = (ax + 1) % 3, (ax + 2) % 3
            def g(i, j):
                t = [slice(None)] * 3
                t[a], t[b] = slice(i, n[a] - 1 + i), slice(j, n[b] - 1 + j)
                return tuple(t)
            p00, p11, p01, p10 = neg[g(0, 0)], neg[g(1, 1)], neg[g(0, 1)], neg[g(1, 0)]
            for m, isi in (((p00 & p11 & ~p01 & ~p10), g(0, 1)), ((~p00 & ~p11 & p01 & p10), g(0, 0))):
                w = val[isi]
                w[m] = -1e-5
                ubah += m.sum()
        if not ubah:
            break
    neg = val < 0
    corner = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    cut = lambda c: tuple(slice(c[a], n[a] - 1 + c[a]) for a in range(3))
    cnt = sum(neg[cut(c)].astype(np.int8) for c in corner)
    cell = np.stack(np.nonzero((cnt > 0) & (cnt < 8)), 1)
    vid = np.full(n - 1, -1, np.int64)
    vid[tuple(cell.T)] = np.arange(len(cell))
    acc, num = np.zeros((len(cell), 3)), np.zeros(len(cell))
    for ax in range(3):
        for u in (0, 1):
            for v in (0, 1):
                c0 = [0, 0, 0]
                c0[(ax + 1) % 3], c0[(ax + 2) % 3] = u, v
                c1 = list(c0)
                c1[ax] = 1
                a, b = val[tuple((cell + c0).T)], val[tuple((cell + c1).T)]
                m = (a < 0) != (b < 0)
                t = np.where(m, a / np.where(m, a - b, 1), 0)
                q = np.tile(np.array(c0, float), (len(cell), 1))
                q[:, ax] = t
                acc[m] += q[m]
                num += m
    V = lo + (cell + acc / num[:, None]) * h
    F = []
    for ax in range(3):
        a, b = (ax + 1) % 3, (ax + 2) % 3
        s0, s1 = [slice(None)] * 3, [slice(None)] * 3
        s0[ax], s1[ax] = slice(0, -1), slice(1, None)
        x = neg[tuple(s0)] != neg[tuple(s1)]
        e = np.stack(np.nonzero(x), 1)
        e = e[(e[:, a] > 0) & (e[:, b] > 0) & (e[:, a] < n[a] - 1) & (e[:, b] < n[b] - 1)]
        s = neg[tuple(e.T)]
        da, db = np.eye(3, dtype=int)[a], np.eye(3, dtype=int)[b]
        q = np.stack([vid[tuple((e - da - db).T)], vid[tuple((e - db).T)], vid[tuple(e.T)], vid[tuple((e - da).T)]], 1)
        F.append(np.where(s[:, None], q, q[:, ::-1]))
    F = np.vstack(F)
    F = F[(F >= 0).all(1)]
    return V, F
