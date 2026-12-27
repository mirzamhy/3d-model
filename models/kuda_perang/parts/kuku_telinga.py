"""Telinga, kuku, dan tapal: permukaan parametrik, dibuat per sisi lalu dicerminkan."""
import numpy as np

from bentuk import P, PP, spline, unit
from tubuh import K


def kisi(A, tutup_u=False, tutup_v=False):
    """Kisi titik (nu, nv, 3) menjadi (V, F)."""
    nu, nv = A.shape[:2]
    i = np.arange(nu * nv).reshape(nu, nv)
    if tutup_u:
        i = np.vstack([i, i[:1]])
    if tutup_v:
        i = np.hstack([i, i[:, :1]])
    F = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    return A.reshape(-1, 3), F


def gabung(parts):
    V, F, n = [], [], 0
    for v, f in parts:
        V.append(v)
        F.append(f + n)
        n += len(v)
    return np.vstack(V), np.vstack(F)


def cermin(v, f):
    return v * (-1, 1, 1), f[:, ::-1]


def arah_luar(V, F):
    """Balik urutan muka bila volumenya negatif."""
    p = V[F]
    vol = np.einsum("ij,ij->i", p[:, 0], np.cross(p[:, 1], p[:, 2]) + np.cross(p[:, 2], p[:, 3])).sum()
    return F if vol > 0 else F[:, ::-1]


def telinga():
    a = P(*K(.052, -.066, .050))
    b = P(.846, 2.140, .080)
    m = (a + b) / 2 + P(-.004, 0, .014)
    ns, m2 = 30, 15
    c = spline([a, m, b], ns)
    T = np.gradient(c, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    buka = unit(P(.80, .0, .60))
    s = np.linspace(0, 1, ns)
    r = np.interp(s, [0, .12, .3, .5, .68, .82, .92, .98, 1], [.024, .029, .0350, .0340, .0270, .0175, .009, .0035, .0006])
    r = np.convolve(np.pad(r, 2, mode="edge"), np.ones(5) / 5, "valid")
    r[-1] = .0005
    celah = np.interp(s, [0, .12, .35, .6, .85, 1], [6, 12, 52, 72, 84, 90])
    A = np.empty((ns, 2 * m2, 3))
    for i in range(ns):
        v = unit(buka - T[i] * (T[i] @ buka))
        u = np.cross(T[i], v)
        q = np.radians(np.linspace(celah[i], 360 - celah[i], m2))
        d = np.cos(q)[:, None] * v + np.sin(q)[:, None] * u
        bibir = 1 + .10 * np.cos(q * 1.0)[:, None] ** 2
        t = min(.0032, r[i] * .45)
        A[i, :m2] = c[i] + d * r[i] * bibir
        A[i, m2:] = c[i] + (d * (r[i] * bibir - t))[::-1]
    V, F = kisi(A, tutup_v=True)
    return V, arah_luar(V, F)


def kuku(depan=True):
    """Kuku: dinding miring sekitar 52 derajat, tumit rendah, telapak tertutup. Alas di atas tapal setebal 11 mm."""
    f0, x0 = (.416, .137) if depan else (-.934, .138)
    n, q = 44, np.linspace(0, 2 * np.pi, 44, endpoint=False)
    cq, sq = np.cos(q), np.sin(q)  # cq = 1 di ujung depan
    rings = []
    tingkat = np.r_[np.linspace(0, 1, 16)]
    rx0, rx1 = (.063, .080) if depan else (.062, .075)
    for t in tingkat:
        z_atas = .064 + .024 * cq  # mahkota kuku turun ke belakang
        z = z_atas * (1 - t) + .0112 * t
        rx = rx0 + (rx1 - rx0) * t
        rf = np.where(cq > 0, .061 + .030 * t, .060 + .006 * t)
        maju = .012 + .026 * t
        cincin = 1 + .0045 * np.sin(t * 34) * (t < .95) + .012 * np.exp(-(t / .07) ** 2)
        lekuk = 1 - .16 * t * np.exp(-((np.abs(q - np.pi)) / .22) ** 2)  # belahan tumit
        rings.append(np.stack([x0 + rx * sq * cincin * np.abs(sq) ** .0, -(f0 + maju - .012 + rf * cq * cincin * lekuk), z], 1))
    atas = rings[0].copy()
    pusat = np.array((x0, -(f0 + .004), .070))
    dalam = [pusat + (atas - pusat) * k + (0, 0, .004 * (1 - k)) for k in (.05, .55, .9)]
    dasar = rings[-1]
    pb = np.array((x0, -(f0 + .026), .0112))
    alas = [pb + (dasar - pb) * k + np.array((0, 0, .008 * (1 - k ** 3))) for k in (.92, .6, .3, .04)]
    V, F = kisi(np.array(dalam + rings + alas), tutup_v=True)
    return V, arah_luar(V, F)


def tapal(depan=True):
    """Tapal besi berbentuk U dengan alur paku; bagian terbawah model, tepat di Z = 0."""
    f0, x0 = (.416, .137) if depan else (-.934, .138)
    rx = .081 if depan else .076
    q = np.radians(np.linspace(-152, 152, 45))
    A = []
    for a in q:
        ca, sa = np.cos(a), np.sin(a)
        rf = .092 if ca > 0 else .066
        lebar = .022 - .006 * abs(a / q[-1]) ** 2
        luar = np.array((x0 + rx * sa, -(f0 + .026 + rf * ca)))
        d = np.array((sa, -ca))
        g = lambda k, z: (*(luar - d * lebar * k), z)
        A.append([g(-.05, .0115), g(-.08, .009), g(-.08, .001), g(-.02, 0), g(.40, 0), g(.46, .0035), g(.58, .0035), g(.64, 0),
                  g(.96, 0), g(1.0, .001), g(1.0, .0115)])
    A = np.array(A)
    V, F = kisi(A, tutup_v=True)
    m = A.shape[1]
    ujung = []
    for i0, balik in ((0, False), ((len(q) - 1) * m, True)):
        k = [i0 + j for j in range(m)]
        for j in range(1, m - 1):
            t = [k[0], k[j], k[j + 1], k[j + 1]]
            ujung.append(t[::-1] if balik else t)
    F = np.vstack([F, ujung])
    return V, arah_luar(V, F)


def rapatkan(V, F, pilih, proyek):
    """Belah segi empat terpilih menjadi empat; tetangganya ditutup kipas segitiga."""
    e = {}
    baru = []

    def tengah(a, b):
        k = (min(a, b), max(a, b))
        if k not in e:
            e[k] = len(V) + len(baru)
            baru.append((V[a] + V[b]) / 2)
        return e[k]

    out = []
    for f in F[pilih].tolist():
        if f[2] == f[3]:
            m = [tengah(f[0], f[1]), tengah(f[1], f[2]), tengah(f[2], f[0])]
            out += [(f[0], m[0], m[2], m[2]), (f[1], m[1], m[0], m[0]), (f[2], m[2], m[1], m[1]), (m[0], m[1], m[2], m[2])]
            continue
        m = [tengah(f[k], f[(k + 1) % 4]) for k in range(4)]
        c = len(V) + len(baru)
        baru.append(V[f].mean(0))
        out += [(f[k], m[k], c, m[k - 1]) for k in range(4)]
    for f in F[~pilih].tolist():
        g = f[:3] if f[2] == f[3] else f
        ring = []
        for k in range(len(g)):
            a, b = g[k], g[(k + 1) % len(g)]
            ring.append(a)
            m = e.get((min(a, b), max(a, b)))
            if m is not None:
                ring.append(m)
        if len(ring) == 4:
            out.append(tuple(ring))
        elif len(ring) == 3:
            out.append((*ring, ring[-1]))
        else:  # mulai dari titik tengah supaya segitiganya tidak pipih
            s = next(i for i, v in enumerate(ring) if v >= len(V))
            ring = ring[s:] + ring[:s]
            out += [(ring[0], ring[k], ring[k + 1], ring[k + 1]) for k in range(1, len(ring) - 1)]
    b = proyek(np.array(baru))
    return np.vstack([V, b]), np.array(out)
