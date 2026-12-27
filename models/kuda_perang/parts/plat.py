"""Alat zirah: menembak kisi ke tubuh, memberi tebal, bibir gulung, paku keling, tali."""
import numpy as np

from bentuk import P, PP, spline, unit
from kuku_telinga import arah_luar, gabung, kisi

_id = np.eye(3)


def nrm(v):
    return v / (np.linalg.norm(v, axis=-1)[..., None] + 1e-12)


def tembak(field, o, d, jarak, jauh=.55):
    """Dari luar masuk sepanjang -d sampai berjarak `jarak` dari kulit. o, d: (..., 3)."""
    o, d = np.broadcast_arrays(np.asarray(o, float), np.asarray(d, float))
    bentuk = o.shape
    o, d = o.reshape(-1, 3), nrm(d.reshape(-1, 3))
    j = np.broadcast_to(np.asarray(jarak, float), bentuk[:-1]).ravel()
    t = np.full(len(o), float(jauh))
    jl = np.minimum(j, .07)
    for _ in range(40):
        s = field(o + d * t[:, None]) - jl
        t -= s * .9
        if np.abs(s).max() < 2e-4:
            break
    return (o + d * (t + j - jl)[:, None]).reshape(bentuk)


def licin(A, n=6, tetap=False, u=False):
    """Ratakan kisi (nu, nv, 3) supaya pelat tidak ikut berotot."""
    A = A.copy()
    for _ in range(n):
        B = np.pad(A, ((1, 1), (1, 1), (0, 0)), mode="reflect", reflect_type="odd")
        if u:
            B[0], B[-1] = B[-3], B[2]
        L = (B[:-2, 1:-1] + B[2:, 1:-1] + B[1:-1, :-2] + B[1:-1, 2:]) / 4 - A
        if tetap:
            L[0] = L[-1] = 0
            L[:, 0] = L[:, -1] = 0
        A += .6 * L
    return A


def normal_kisi(A, luar):
    """Normal kisi, dihadapkan ke arah `luar` (fungsi titik atau vektor)."""
    du, dv = np.gradient(A, axis=0), np.gradient(A, axis=1)
    n = nrm(np.cross(du, dv))
    ref = luar(A) if callable(luar) else np.broadcast_to(luar, A.shape)
    return n * np.where((n * ref).sum() < 0, -1.0, 1.0)


def panjang_uv(A, skala=.5):
    """UV menurut panjang busur dalam meter / skala, supaya tekstur tidak meregang."""
    u = np.r_[[np.zeros(A.shape[1])], np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=2), 0)]
    v = np.c_[np.zeros(A.shape[0]), np.cumsum(np.linalg.norm(np.diff(A, axis=1), axis=2), 1)]
    return np.stack([u - u[:1].mean(), v - v[:, A.shape[1] // 2][:, None]], -1) / skala


def cangkang(A, N, tebal=.003, uv=None, buang=None):
    """Pelat dua sisi dengan tepi tertutup. buang: topeng muka (nu-1, nv-1) yang dilubangi."""
    nu, nv = A.shape[:2]
    V0, F0 = kisi(A)
    V1 = (A - N * tebal).reshape(-1, 3)
    p = V0[F0[len(F0) // 2]]
    if np.dot(np.cross(p[1] - p[0], p[3] - p[0]), N.reshape(-1, 3)[F0[len(F0) // 2, 0]]) < 0:
        F0 = F0[:, ::-1]
    if buang is not None:
        F0 = F0[~buang.reshape(-1)]
    n = len(V0)
    e = np.concatenate([F0[:, [k, (k + 1) % 4]] for k in range(4)])
    kode = e[:, 0].astype(np.int64) * n + e[:, 1]
    tepi = e[~np.isin(e[:, 1].astype(np.int64) * n + e[:, 0], kode)]
    F = np.vstack([F0, F0[:, ::-1] + n, np.stack([tepi[:, 1], tepi[:, 0], tepi[:, 0] + n, tepi[:, 1] + n], 1)])
    uv = panjang_uv(A) if uv is None else uv
    return np.vstack([V0, V1]), F, np.vstack([uv.reshape(-1, 2)] * 2)


def pipa(C, r, sisi=8, tutup=False, pilin=0.0, datar=1.0, acuan=None, jalin=False):
    """Tabung sepanjang garis C. pilin > 0 memberi alur tambang. datar < 1 memipihkan.
    jalin=True memberi UV untuk pilinan_normal.jpg: v bolak-balik supaya tidak ada sambungan."""
    C = np.asarray(C, float)
    n = len(C)
    T = np.roll(C, -1, 0) - np.roll(C, 1, 0) if tutup else np.gradient(C, axis=0)
    T = nrm(T)
    r = np.broadcast_to(np.asarray(r, float), n)
    if acuan is None:
        a = np.array((0, 0, 1.0)) if abs(T[0, 2]) < .9 else np.array((1.0, 0, 0))
        X = np.empty_like(C)
        x = unit(a - T[0] * (T[0] @ a))
        for i in range(n):  # kerangka tanpa puntiran
            x = unit(x - T[i] * (T[i] @ x))
            X[i] = x
    else:
        X = nrm(np.broadcast_to(acuan, C.shape) - T * (np.broadcast_to(acuan, C.shape) * T).sum(1)[:, None])
    Y = np.cross(T, X)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    q = np.arange(sisi) / sisi * 2 * np.pi
    k = 1 + (.22 * np.cos(3 * (q[None] - s[:, None] * pilin)) if pilin else 0)
    A = C[:, None] + (X[:, None] * np.cos(q)[None, :, None] * datar + Y[:, None] * np.sin(q)[None, :, None]) * r[:, None, None] * (k[..., None] if pilin else 1)
    V, F = kisi(A, tutup_u=tutup, tutup_v=True)
    F = arah_luar(V, F)
    uv = np.stack([np.broadcast_to(s[:, None], (n, sisi)), np.broadcast_to(np.arange(sisi) / sisi * .1, (n, sisi))], -1).reshape(-1, 2) / .5
    if jalin:
        naik_turun = 1 - np.abs(np.arange(sisi) / sisi * 2 - 1)
        putar = s[-1] / (float(np.mean(r)) * 5.0)
        uv = np.stack([np.broadcast_to(s[:, None] * round(putar) / s[-1], (n, sisi)), np.broadcast_to(naik_turun, (n, sisi))], -1).reshape(-1, 2)
    if not tutup:  # tutup ujung
        c = [[i0 + 0, i0 + j, i0 + j + 1, i0 + j + 1] for i0 in (0, (n - 1) * sisi) for j in range(1, sisi - 1)]
        m = len(c) // 2
        c = [t[::-1] if i < m else t for i, t in enumerate(c)]
        f0 = V[np.array(c[0])]
        if np.dot(np.cross(f0[1] - f0[0], f0[2] - f0[0]) + np.cross(f0[2] - f0[0], f0[3] - f0[0]), T[0]) > 0:
            c = [t[::-1] for t in c]
        F = np.vstack([F, c])
    return V, F, uv


def tepi_kisi(A, sisi="keliling"):
    if sisi == "keliling":
        return np.vstack([A[0, :-1], A[:-1, -1], A[-1, :0:-1], A[:0:-1, 0]])
    return {"u0": A[0], "u1": A[-1], "v0": A[:, 0], "v1": A[:, -1]}[sisi]


def jarang(C, langkah):
    """Titik berjarak sama sepanjang garis; mengembalikan indeks."""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    n = max(2, int(round(s[-1] / langkah)))
    return np.unique(np.searchsorted(s, (np.arange(n) + .5) / n * s[-1]).clip(0, len(C) - 1))


def paku(titik, normal, r=.0055, tinggi=.55):
    """Kepala paku keling: kubah kecil."""
    m = 8
    q = np.arange(m) / m * 2 * np.pi
    V, F = [], []
    for p, n in zip(np.asarray(titik).reshape(-1, 3), nrm(np.asarray(normal).reshape(-1, 3))):
        a = unit(np.cross(n, _id[np.argmin(np.abs(n))]))
        b = np.cross(n, a)
        c = np.cos(q)[:, None] * a + np.sin(q)[:, None] * b
        k = len(V) * (2 * m + 1)
        V.append(np.vstack([p + c * r - n * .001, p + c * r * .68 + n * r * tinggi * .8, p + n * r * tinggi * 1.1]))
        for i in range(m):
            j = (i + 1) % m
            F += [(k + i, k + j, k + m + j, k + m + i), (k + m + i, k + m + j, k + 2 * m, k + 2 * m)]
    V = np.vstack(V)
    return V, np.array(F), np.zeros((len(V), 2)) + .5


def tali(C, N, lebar, tebal=.004, skala=.25):
    """Sabuk pipih mengikuti garis C, permukaannya menghadap N."""
    C, N = np.asarray(C, float), nrm(np.asarray(N, float))
    T = nrm(np.gradient(C, axis=0))
    W = nrm(np.cross(T, N))
    N = np.cross(W, T)
    lb = np.broadcast_to(np.asarray(lebar, float), len(C))[:, None] / 2
    prof = [(-1, 0), (-1, .75), (-.86, 1), (.86, 1), (1, .75), (1, 0)]
    A = np.stack([C + W * lb * a + N * tebal * b for a, b in prof], 1)
    V, F = kisi(A, tutup_v=True)
    m = len(prof)
    e = (len(C) - 1) * m
    F = np.vstack([F, [(0, 1, 4, 5), (1, 2, 3, 4), (e + 5, e + 4, e + 1, e), (e + 4, e + 3, e + 2, e + 1)]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    uv = np.stack([np.broadcast_to(s[:, None], (len(C), m)), np.broadcast_to(np.array([0, .04, .1, .9, .96, 1]) * lb * 2, (len(C), m))], -1)
    return V, arah_luar(V, F), uv.reshape(-1, 2) / skala


def pita(C, N, lebar, angkat=.0012):
    """Pita ukir tipis di atas pelat: u sepanjang garis, v melintang 0..1."""
    C, N = np.asarray(C, float), nrm(np.asarray(N, float))
    T = nrm(np.gradient(C, axis=0))
    W = nrm(np.cross(T, N))
    lb = np.broadcast_to(np.asarray(lebar, float), len(C))[:, None] / 2
    A = np.stack([C - W * lb - N * .001, C - W * lb * .97 + N * angkat, C + N * angkat * 1.25, C + W * lb * .97 + N * angkat, C + W * lb - N * .001], 1)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    putar = max(1, round(s[-1] / (np.mean(lebar) * 2))) / s[-1] if s[-1] else 1
    uv = np.stack([np.broadcast_to(s[:, None] * putar, (len(C), 5)), np.broadcast_to([0, .02, .5, .98, 1], (len(C), 5))], -1).reshape(-1, 2)
    V, F = kisi(A)
    p = V[F[2]]
    if np.dot(np.cross(p[1] - p[0], p[3] - p[0]), N[0]) < 0:
        F = F[:, ::-1]
    return V, F, uv


def bintang(pusat, n, naik, r, tebal=.006, lubang=0.0):
    """Lempeng bintang delapan timbul dengan punggung di tiap sinar."""
    n = unit(n)
    a = unit(naik - n * (n @ naik))
    b = np.cross(n, a)
    q = np.arange(16) / 16 * 2 * np.pi
    rr = np.where(np.arange(16) % 2 == 0, r, r * .765)
    arah = np.cos(q)[:, None] * a + np.sin(q)[:, None] * b
    h = np.where(np.arange(16) % 2 == 0, tebal * .55, tebal * .30)[:, None] * n
    R = [arah * rr[:, None] - n * .004, arah * rr[:, None] + h, arah * r * .45 + n * tebal * np.where(np.arange(16) % 2 == 0, 1.1, .8)[:, None], arah * r * .05 + n * tebal * 1.5]
    V, F = kisi(pusat + np.array(R), tutup_v=True)
    return V, arah_luar(V, F), np.zeros((len(V), 2)) + .3


def putaran(pusat, n, profil, sisi=24, naik=(0, 0, 1.0), lonjong=1.0):
    """Benda putar: profil [(jari-jari, tinggi)]."""
    n = unit(np.asarray(n, float))
    naik = np.asarray(naik, float)
    a = unit(naik - n * (n @ naik)) if abs(n @ unit(naik)) < .95 else unit(np.cross(n, (1.0, 0, 0)))
    b = np.cross(n, a)
    q = np.arange(sisi) / sisi * 2 * np.pi
    c = np.cos(q)[:, None] * a * lonjong + np.sin(q)[:, None] * b
    A = np.array([pusat + c * r + n * h for r, h in profil])
    V, F = kisi(A, tutup_v=True)
    uv = np.stack([np.broadcast_to(np.arange(len(profil))[:, None] * .02, A.shape[:2]), np.broadcast_to(q / 6.283 * .5, A.shape[:2])], -1).reshape(-1, 2)
    return V, arah_luar(V, F), uv
