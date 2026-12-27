"""Zirah dan perlengkapan -> data/zirah.pkl. Semua pelat dicetak dari bentuk tubuh. python zirah.py"""
import os, pickle, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts"))
import numpy as np
import tubuh
from bentuk import P, PP, Paralel, spline, unit
from kuku_telinga import arah_luar, cermin, gabung, kisi
from plat import *
from tubuh import HD, HN, K

D = np.radians
HD3, HN3, X3, Z3 = P(*HD), P(*HN), np.array((1.0, 0, 0)), np.array((0, 0, 1.0))
isi = []
F = None  # medan paralel


def kirim(nama, m, bahan, tulang, halus=True, dua=False):
    """dua=True menambahkan cerminannya sebagai bagian _R."""
    if nama.endswith("_Bibir") and bahan == "Kuningan":
        bahan = "Kuningan_Pilin"
    V, f, uv = m
    pas = [(nama, V, f)] if not dua else [(nama + "_L", V, f), (nama + "_R", *cermin(V, f))]
    for nm, v, g in pas:
        isi.append(dict(nama=nm, V=np.asarray(v), F=np.asarray(g), uv=np.asarray(uv), bahan=bahan, tulang=tulang, halus=halus))


def satu(*L):
    n, V, G, U = 0, [], [], []
    for v, f, u in L:
        V.append(v); G.append(np.asarray(f) + n); U.append(u)
        n += len(v)
    return np.vstack(V), np.vstack(G), np.vstack(U)


def hias(nama, A, N, tulang, bibir=.0045, sisi=("keliling",), pk=None, dalam=2, r_paku=.0055, dua=False, bahan="Kuningan"):
    """Bibir gulung di tepi dan barisan paku di sebelah dalamnya."""
    L = []
    for s in sisi:
        C = tepi_kisi(A, s) - tepi_kisi(N, s) * .0015
        L.append(pipa(C, bibir, 8, tutup=s == "keliling", jalin=True))
    kirim(nama + "_Bibir", satu(*L), bahan, tulang, dua=dua)
    if pk:
        Q = []
        for s, langkah in pk:
            pot = {"u0": (dalam, slice(None)), "u1": (-1 - dalam, slice(None)), "v0": (slice(None), dalam), "v1": (slice(None), -1 - dalam)}[s]
            c, n = A[pot][dalam:len(A[pot]) - dalam], N[pot][dalam:len(A[pot]) - dalam]
            i = jarang(c, langkah)
            Q.append(paku(c[i], n[i], r_paku))
        kirim(nama + "_Paku", satu(*Q), bahan, tulang, dua=dua)


# ------------------------------------------------------------------ kepala
def pusat_kepala(s):
    v = np.interp(s, [0, .2, .35, .55], [-.080, -.120, -.090, -.062])
    q = np.stack([tubuh.POLL[0] + HD[0] * s + HN[0] * v, tubuh.POLL[1] + HD[1] * s + HN[1] * v], -1)
    return np.stack([np.zeros_like(s), -q[..., 0], q[..., 1]], -1)


def arah_kepala(phi):
    return np.cos(phi)[..., None] * HN3 + np.sin(phi)[..., None] * X3


def chanfron():
    na, nt = 73, 78
    a, t = np.meshgrid(np.linspace(-1, 1, na), np.linspace(0, 1, nt), indexing="ij")
    b = np.abs(a)
    s0 = -.020 + .098 * np.clip((b - .20) / .22, 0, 1) ** 1.5 - .035 * np.clip((b - .75) / .25, 0, 1)
    s1 = .555 - .085 * b ** 1.4
    s = s0 + (s1 - s0) * t
    phimax = D(np.interp(s, [-.02, .05, .12, .20, .28, .35, .43, .50, .555], [62, 84, 102, 106, 97, 82, 70, 60, 46]))
    phi = a * phimax
    A = tembak(F, pusat_kepala(s), arah_kepala(phi), .013)
    A = licin(A, 14)
    N = normal_kisi(A, arah_kepala(phi))
    x = np.degrees(phi)
    # punggung tengah, alur kipas dari dahi ke hidung, dan tulang alis pelat
    t1 = np.clip((s - .19) / .10, 0, 1) * np.clip((.535 - s) / .05, 0, 1)
    h = .0085 * np.exp(-(x / 5.0) ** 2) + .0030 * np.exp(-((np.abs(x) - 13) / 3.2) ** 2) * t1
    kipas = np.sin((np.abs(a) * 6.5 + (s - .26) * 9.0) * 2 * np.pi)
    h += .0021 * kipas * t1 * np.clip((np.abs(x) - 18) / 8, 0, 1) * np.clip((1 - b) / .15, 0, 1)
    A = A + N * h[..., None]
    N = normal_kisi(A, arah_kepala(phi))
    # lubang mata, ditutup tudung berlubang
    e = pusat_kepala(np.array(.205)), arah_kepala(np.array(D(63.0)))
    i = np.unravel_index(np.argmin(((A - tembak(F, *e, .013)) ** 2).sum(-1)), A.shape[:2])
    kirim("Chanfron", cangkang(A, N, .0028), "Baja", "Kepala")
    hias("Chanfron", A, N, "Kepala", .0046, pk=(("v0", .034), ("v1", .034), ("t", 0)) if False else (("v0", .034), ("v1", .034)), dalam=3)
    # pita ukir di dahi, mengikuti lengkung di bawah kuping
    m = tembak(F, pusat_kepala(np.full(60, .082)), arah_kepala(D(np.linspace(-80, 80, 60))), .0155)
    kirim("Chanfron_Pita", pita(m, arah_kepala(D(np.linspace(-80, 80, 60))), .030, .0022), "Ukiran", "Kepala")
    # tudung mata: kubah dengan celah melingkar
    c, n = A[i], unit(N[i])
    naik = unit(HD3 * -1)
    e1 = unit(naik - n * (n @ naik))
    e2 = np.cross(n, e1)
    nr, ns = 15, 64
    r, q = np.meshgrid(np.linspace(.0, 1, nr), np.linspace(0, 2 * np.pi, ns + 1), indexing="ij")
    R = .050
    T = c + (e1 * np.cos(q)[..., None] * 1.12 + e2 * np.sin(q)[..., None] * .92) * (np.maximum(r, .02) * R)[..., None]
    T = T + n * (.034 * np.sqrt(np.clip(1 - (r * .97) ** 2, 0, 1)) - .010 * r ** 2 + .002 * (r > .93))[..., None]
    NT = normal_kisi(T, n)
    ir, iq = np.meshgrid(np.arange(nr - 1), np.arange(ns), indexing="ij")
    lubang = (ir >= 5) & (ir <= 10) & (iq % 8 >= 2) & (iq % 8 <= 5)
    kirim("Tudung_Mata", cangkang(T, NT, .0026, buang=lubang), "Baja", "Kepala", dua=True)
    kirim("Tudung_Mata_Bibir", pipa(T[-1, :-1], .0045, 8, True, jalin=True), "Kuningan", "Kepala", dua=True)
    kirim("Tudung_Mata_Dalam", putaran(c + n * .0035, n, [(.0405, 0), (.02, .004), (.0005, .005)], 24, naik), "Gelap", "Kepala", dua=True)
    kirim("Tudung_Mata_Bintang", bintang(T[0, 0] + n * .0005, n, naik, .0135, .004), "Kuningan", "Kepala", halus=False, dua=True)
    # mawar bintang dan tanduk berpilin
    j = np.unravel_index(np.argmin(((A - tembak(F, pusat_kepala(np.array(.135)), HN3, .02)) ** 2).sum(-1)), A.shape[:2])
    p = A[j] + HN3 * .001
    p[0] = 0
    kirim("Lambang_Dahi", satu(putaran(p, HN3, [(.049, -.004), (.050, .003), (.044, .0055), (.040, .0035), (.001, .0035)], 40)), "Baja_Gelap", "Kepala")
    kirim("Lambang_Dahi_Bintang", bintang(p + HN3 * .0035, HN3, -HD3, .041, .009), "Kuningan", "Kepala", halus=False)
    g = unit(HN3 + Z3 * .30)
    L = np.linspace(0, 1, 46)
    kirim("Tanduk", pipa(p + HN3 * .010 + g * (L * .185)[:, None], .0160 * (1 - L) ** .85 + .0006, 12, pilin=95), "Baja_Terang", "Kepala")
    kirim("Tanduk_Cincin", putaran(p + HN3 * .010, g, [(.020, -.004), (.021, .004), (.017, .008), (.014, .010)], 24), "Kuningan", "Kepala")


def pelat_pipi():
    n = 34
    u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n), indexing="ij")
    x, y = u * np.sqrt(1 - v ** 2 / 2), v * np.sqrt(1 - u ** 2 / 2)  # kotak ke cakram
    s, w = .235 + x * .120, -.196 + y * .070 + x * .012
    O = np.stack([0 * s, -(tubuh.POLL[0] + HD[0] * s + HN[0] * w), tubuh.POLL[1] + HD[1] * s + HN[1] * w], -1)
    A = licin(tembak(F, O, X3, .011, .35), 25)
    r = np.hypot(x, y)
    N = normal_kisi(A, X3)
    sudut = np.arctan2(y + 1.15, x)
    A = A + N * (.0026 * np.cos(sudut * 22) * np.clip((.92 - r) / .2, 0, 1) * np.clip(r * 3 + .4, 0, 1) + .004 * (1 - r ** 2))[..., None]
    N = normal_kisi(A, X3)
    kirim("Pelat_Pipi", cangkang(A, N, .0026), "Baja", "Kepala", dua=True)
    hias("Pelat_Pipi", A, N, "Kepala", .0042, dua=True, pk=(("v0", .03), ("v1", .03), ("u0", .03), ("u1", .03)), dalam=3, r_paku=.0045)


def pelindung_telinga():
    a, b = P(*K(.052, -.066, .050)), P(.846, 2.140, .080)
    m = (a + b) / 2 + P(-.004, 0, .014)
    ns, m2 = 26, 21
    c = spline([a, m, b], 60)[6:45]
    c = c[np.linspace(0, len(c) - 1, ns).astype(int)] if False else spline(c, ns)
    T = nrm(np.gradient(c, axis=0))
    s = np.linspace(.10, .74, ns)
    r = np.interp(s, [0, .12, .3, .5, .68, .82], [.028, .033, .040, .039, .033, .024]) + .003
    buka = unit(P(.80, 0, .60))
    A = np.empty((ns, m2, 3))
    for i in range(ns):
        v = unit(buka - T[i] * (T[i] @ buka))
        w = np.cross(T[i], v)
        k = (i / (ns - 1))
        q0 = 92 + 60 * np.clip((k - .55) / .45, 0, 1) ** 1.7  # meruncing ke atas di punggung telinga
        q = D(np.linspace(q0, 360 - q0, m2))
        A[i] = c[i] + (np.cos(q)[:, None] * v + np.sin(q)[:, None] * w) * r[i] * (1 + .05 * np.cos(q * 6)[:, None] * min(1, 3 * k))
    N = normal_kisi(A, A - c[:, None])
    kirim("Pelindung_Telinga", cangkang(A, N, .0022), "Baja", "Kepala", dua=True)
    hias("Pelindung_Telinga", A, N, "Kepala", .0032, dua=True)


def kekang():
    """Tali kepala, kekang berbatang lengkung, dan tali kendali sampai pelana."""
    phi = D(np.linspace(-180, 180, 73))
    s = np.full(73, .455)
    C = tembak(F, pusat_kepala(s), arah_kepala(phi), .0025, .15)  # mulai dekat, kalau tidak kena leher
    kirim("Tali_Hidung", tali(C, C - pusat_kepala(s), .024, .004), "Samak", "Kepala")
    sv = spline(np.array([(.315, -.165, 0), (.38, -.128, 0), (.45, -.104, 0), (.522, -.088, 0)]), 40)
    O = np.stack([0 * sv[:, 0], -(tubuh.POLL[0] + HD[0] * sv[:, 0] + HN[0] * sv[:, 1]), tubuh.POLL[1] + HD[1] * sv[:, 0] + HN[1] * sv[:, 1]], -1)
    C = tembak(F, O, X3, .003, .35)
    kirim("Tali_Pipi", tali(C, np.broadcast_to(X3, C.shape), .020, .004), "Samak", "Kepala", dua=True)
    x = tembak(F, P(*K(.528, -.088)), X3, .004, .3)[0]
    q = lambda s, v, d=0: P(*K(s, v, x + d))
    batang = spline([q(.470, -.080, .004), q(.500, -.094, .007), q(.530, -.088, .009), q(.580, -.104, .010), q(.632, -.145, .012), q(.690, -.150, .014)], 40)
    kirim("Kekang", satu(pipa(batang, np.interp(np.linspace(0, 1, 40), [0, .35, 1], [.0045, .0062, .0040]), 10),
                         pipa(batang[-1] + np.stack([np.sin(z := np.linspace(0, 2 * np.pi, 25)[:-1]) * 0, np.cos(z) * .012, np.sin(z) * .012 - .010], 1), .0028, 8, True),
                         pipa(np.stack([np.linspace(0, x + .006, 8), np.full(8, q(.530, -.088)[1]), np.full(8, q(.530, -.088)[2])], 1), .006, 8)), "Baja_Terang", "Kepala", dua=True)
    kirim("Kekang_Tombol", putaran(q(.530, -.088, .012), X3, [(.021, -.003), (.022, .002), (.018, .005), (.001, .006)], 24), "Baja_Gelap", "Kepala", dua=True)
    kirim("Kekang_Bintang", bintang(q(.530, -.088, .0165), X3, -HD3, .0165, .004), "Kuningan", "Kepala", halus=False, dua=True)
    u = batang[-1] + (0, 0, -.012)
    C = spline([u, P(.93, 1.330, .125), P(.76, 1.455, .185), P(.55, 1.600, .215), P(.34, 1.700, .175), P(.215, 1.735, .095), P(.175, 1.735, .030)], 90)
    lewat = F(C) < .034
    lewat[:12] = False
    g = nrm(F.gradient(C))
    C = C + g * np.clip(.034 - F(C), 0, None)[:, None] * lewat[:, None]
    C = licin(C[:, None].repeat(3, 1), 4)[:, 1]
    ns = nrm(np.stack([np.ones(90), 0 * C[:, 0], .5 + 0 * C[:, 0]], 1))
    kirim("Kendali", tali(C, ns, .021, .0035), "Samak", "kendali", dua=True)
    T = nrm(np.gradient(C, axis=0))
    nn = ns - T * (ns * T).sum(1)[:, None]
    i = jarang(C, .060)[1:-1]
    kirim("Kendali_Paku", paku(C[i] + nrm(nn)[i] * .0036, nn[i], .0062, .5), "Kuningan", "kendali", dua=True)


# ------------------------------------------------------------------ leher
def crinet():
    sw = tubuh.leher()
    c, T, Vv = sw.c[::-1], -sw.T[::-1], sw.V[::-1]  # dari poll ke gumba
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    s /= s[-1]
    f = lambda A, u: np.stack([np.interp(u, s, A[:, k]) for k in range(3)], -1)
    batas = np.linspace(.105, .69, 10)
    na, nt = 45, 9
    for i in range(9):
        u0, u1 = batas[i] - .012, batas[i + 1] + .006
        a, t = np.meshgrid(np.linspace(-1, 1, na), np.linspace(0, 1, nt), indexing="ij")
        pm = D(np.interp(i, [0, 3, 8], [66, 60, 50]))
        phi = a * pm
        u = u0 + (u1 - u0) * t - .030 * np.abs(a) ** 2.2 * 0
        o, v = f(c, u), nrm(f(Vv, u))
        d = np.cos(phi)[..., None] * v + np.sin(phi)[..., None] * X3
        A = tembak(F, o, d, .030 + .0085 * t + .004 * t ** 4)
        A = licin(A, 8)
        N = normal_kisi(A, d)
        x = np.degrees(phi)
        lk = np.sin(np.pi * np.clip(t, 0, 1)) ** .6
        h = .011 * np.exp(-(x / 5.5) ** 2) + .0030 * np.exp(-((np.abs(x) - 17) / 3.0) ** 2) * lk + .0022 * np.exp(-((np.abs(x) - 29) / 2.6) ** 2) * lk
        A = A + N * h[..., None]
        N = normal_kisi(A, d)
        tl = ("leher", float((batas[i] + batas[i + 1]) / 2))
        nm = f"Crinet_{i + 1}"
        kirim(nm, cangkang(A, N, .0026), "Baja", tl)
        L = [pipa(tepi_kisi(A, "v1") - N[:, -1] * .001, .0042, 8, jalin=True)] + [pipa(tepi_kisi(A, q), .0036, 8, jalin=True) for q in ("u0", "u1")]
        kirim(nm + "_Bibir", satu(*L), "Kuningan", tl)
        k = [2, na - 3, na // 2 - 13, na // 2 + 13]
        kirim(nm + "_Paku", paku(A[k, 4], N[k, 4], .0062), "Kuningan", tl)
        if i % 2 == 0:
            q = A[na // 2, 5]
            kirim(nm + "_Duri", putaran(q - N[na // 2, 5] * .002, N[na // 2, 5], [(.010, 0), (.0095, .004), (.0055, .012), (.0004, .030)], 12), "Baja_Terang", tl)


# ------------------------------------------------------------------ dada
def poros_dada(z):
    return np.stack([0 * z, np.full_like(z, -.20), z], -1)


def arah_datar(th):
    return np.stack([np.sin(th), -np.cos(th), 0 * th], -1)


def peytral():
    for nama, a0, a1, na, dua in (("Peytral_Tengah", -.40, .40, 109, False), ("Peytral_Sisi", .375, 1.0, 85, True)):
        nt = 44
        a, t = np.meshgrid(np.linspace(a0, a1, na), np.linspace(0, 1, nt), indexing="ij")
        b = np.abs(a)
        zt = 1.225 + .150 * b ** 1.5 - .05 * np.clip((b - .86) / .14, 0, 1) ** 2
        zb = .925 + .030 * np.cos(np.clip(b, 0, .4) / .4 * np.pi) * -1 + .055 * b ** 2 + .10 * np.clip((b - .80) / .20, 0, 1) ** 2
        z = zt + (zb - zt) * t
        zc = np.maximum(z, 1.02)
        th = a * D(99)
        d = arah_datar(th)
        A = tembak(F, poros_dada(zc), d, .031 + (.0 if not dua else .006))
        A = licin(A, 160)
        for _ in range(3):  # pelat datar, tetapi tetap di luar kulit
            q = F(A.reshape(-1, 3)).reshape(A.shape[:2])
            A = licin(A + d * np.clip(.020 - q, 0, None)[..., None], 6)
        A[..., 2] = z
        A = A + d * (.055 * t ** 3.2 + .010 * np.clip(1 - t * 7, 0, 1) ** 2)[..., None]
        N = normal_kisi(A, d)
        # sinar beralur memancar dari tengah bawah, meredup ke tepi
        kipas = a * (1.22 - .42 * t)  # alur melebar ke atas seperti kipas
        gel = 1 - np.abs(np.sin(np.pi * 12.5 * kipas))
        m = np.clip((b - a0 if dua else .40 - b) / .06, 0, 1) * np.clip((1.0 - b) / .06, 0, 1) * np.clip((t - .30) / .07, 0, 1) * np.clip((.88 - t) / .07, 0, 1)
        h = .0062 * gel ** 1.6 * m
        if not dua:
            h += .015 * np.exp(-(a / .022) ** 2) * np.clip(t * 6, 0, 1)
        A = A + N * h[..., None]
        N = normal_kisi(A, d)
        kirim(nama, cangkang(A, N, .0032), "Baja", "Dada", dua=dua)
        hias(nama, A, N, "Dada", .0060, sisi=("v0", "v1") + (("u1",) if dua else ()), dua=dua,
             pk=(("v0", .042), ("v1", .042)) + ((("u1", .042),) if dua else ()), dalam=4, r_paku=.0066)
        if not dua:
            kirim("Peytral_Pita", pita(A[2:-2, 8] + N[2:-2, 8] * .001, N[2:-2, 8], .040, .0030), "Ukiran", "Dada")
        else:
            kirim("Peytral_Pita_Sisi", pita(A[3:-3, 8] + N[3:-3, 8] * .001, N[3:-3, 8], .040, .0030), "Ukiran", "Dada", dua=True)
            # engsel dan bos bundar
            for j in (13, 32):
                p, n = A[1, j] + N[1, j] * .003, N[1, j]
                w = nrm(A[4, j] - A[1, j])
                kirim(f"Peytral_Engsel_{j}", satu(pipa(np.linspace(-.026, .026, 6)[:, None] * Z3 + p, .0055, 8),
                                                  tali(np.linspace(-.034, .034, 6)[:, None] * w + p, np.broadcast_to(n, (6, 3)), .046, .0025),
                                                  paku([p + w * k + Z3 * g + n * .002 for k in (-.026, .026) for g in (-.014, .014)], [n] * 4, .0045)), "Kuningan", "Dada", dua=True)
            i, j = 34, 26
            p, n = A[i, j] + unit(N[i, j]) * .010, unit(N[i, j])
            kirim("Bos_Dada", putaran(p, n, [(.081, -.022), (.083, .002), (.078, .008), (.072, .006), (.064, .016), (.046, .029), (.024, .036), (.001, .038)], 48), "Baja_Gelap", "Dada", dua=True)
            kirim("Bos_Dada_Bibir", pipa(p + n * .006 + .0805 * (np.cos(q := np.linspace(0, 2 * np.pi, 65)[:-1])[:, None] * unit(np.cross(n, Z3)) + np.sin(q)[:, None] * np.cross(n, unit(np.cross(n, Z3)))), .0048, 8, True, jalin=True), "Kuningan", "Dada", dua=True)
            kirim("Bos_Dada_Bintang", bintang(p + n * .0300, n, Z3, .046, .010), "Kuningan", "Dada", halus=False, dua=True)
            kirim("Bos_Dada_Duri", putaran(p + n * .038, n, [(.013, 0), (.012, .006), (.007, .018), (.0004, .052)], 16), "Baja_Terang", "Dada", dua=True)
        if not dua:
            p, n = A[na // 2, 24], unit(N[na // 2, 24] * (0, 1, 1))
            p = p + n * .004
            kirim("Lambang_Dada", putaran(p, n, [(.070, -.012), (.071, .003), (.064, .007), (.058, .004), (.001, .004)], 48), "Baja_Gelap", "Dada")
            kirim("Lambang_Dada_Bintang", bintang(p + n * .004, n, Z3, .058, .012), "Kuningan", "Dada", halus=False)
            kirim("Lambang_Dada_Permata", putaran(p + n * .018, n, [(.0165, -.004), (.0160, .003), (.0115, .0085), (.005, .0112), (.0004, .0118)], 24), "Permata", "Dada")


# ------------------------------------------------------------------ pinggul, pelana, kain
def poros_badan(f, z=1.23):
    return np.stack([0 * f, -f, np.full_like(f, z)], -1)


def arah_badan(th):
    return np.stack([np.sin(th), 0 * th, np.cos(th)], -1)


def crupper():
    e = [-.375, -.505, -.625, -.735, -.835, -.925]
    na, nt = 91, 12
    for i in range(5):
        a, t = np.meshgrid(np.linspace(-1, 1, na), np.linspace(0, 1, nt), indexing="ij")
        b = np.abs(a)
        tm = D((112, 116, 118, 117, 112)[i])
        th = a * tm
        f0, f1 = e[i] + (.030 if i else 0), e[i + 1]
        f = f0 + (f1 - f0) * t - .055 * b ** 2.4 + (.030 * np.exp(-(a * 5) ** 2) if i == 4 else 0) * t
        th = th * (1 - .035 * (1 - np.sin(np.pi * t)))  # tepi bawah tiap bilah melengkung
        d = arah_badan(th)
        A = tembak(F, poros_badan(f), d, .027 + .0085 * t + .035 * np.clip((b - .80) / .20, 0, 1) ** 2.2)
        A = licin(A, 14)
        N = normal_kisi(A, d)
        lk = np.clip(t * 5, 0, 1) * np.clip((1 - t) * 4, 0, 1)
        h = .010 * np.exp(-(a / .030) ** 2)
        for pos in (.16, .32, .48, .64, .80):
            h = h + .0032 * np.exp(-((b - pos - .012 * np.sin(t * np.pi)) / .016) ** 2) * lk
        A = A + N * h[..., None]
        N = normal_kisi(A, d)
        nm = f"Crupper_{i + 1}"
        kirim(nm, cangkang(A, N, .0030), "Baja", "Pinggul")
        L = [pipa(tepi_kisi(A, "v1") - N[:, -1] * .001, .0052, 8, jalin=True)] + [pipa(tepi_kisi(A, q), .0046, 8, jalin=True) for q in ("u0", "u1")]
        if i == 0:
            L.append(pipa(tepi_kisi(A, "v0"), .0046, 8, jalin=True))
        kirim(nm + "_Bibir", satu(*L), "Kuningan", "Pinggul")
        k = [int(na / 2 + s * p * na / 2) for p in (.08, .24, .40, .56, .72, .90) for s in (-1, 1)]
        kirim(nm + "_Paku", paku(A[k, -3], N[k, -3], .0064), "Kuningan", "Pinggul")
        if i in (0, 4):
            j = 3 if i == 0 else 6
            for sisi, ptg in (("L", slice(48, 88)), ("R", slice(3, 43))):
                kirim(f"{nm}_Pita_{sisi}", pita(A[ptg, j] + N[ptg, j] * .0015, N[ptg, j], .036, .0032), "Ukiran", "Pinggul")
        if i == 2:
            for sisi, ia in ((1, 66), (-1, 24)):
                p, n = A[ia, 6], unit(N[ia, 6])
                s = "L" if sisi > 0 else "R"
                kirim(f"Bos_Pinggul_{s}", putaran(p, n, [(.070, -.008), (.071, .005), (.066, .009), (.060, .006), (.050, .018), (.028, .027), (.001, .030)], 40), "Baja_Gelap", "Pinggul")
                kirim(f"Bos_Pinggul_Bintang_{s}", bintang(p + n * .0235, n, Z3, .038, .009), "Kuningan", "Pinggul", halus=False)


def kain_badan(nama, f0, f1, nf, tmax, jarak, hem, lipat, tulang="kulit", gerigi=.034, lebar_gerigi=.125, mundur=0.0):
    """Kain dari punggung jatuh ke kedua sisi; bagian bawah menggantung dan berlipat."""
    f = np.linspace(f0, f1, nf)
    nt, nd = 15, 17
    setengah = []
    for sisi in (1, -1):
        ff, th = np.meshgrid(f, D(np.linspace(2.5, tmax, nt)), indexing="ij")
        ff = ff - mundur * np.clip((f0 - ff) / (f0 - f1), 0, 1) ** 4 * np.clip(th / D(60), 0, 1) ** 1.5
        A = tembak(F, poros_badan(ff), arah_badan(th * sisi), jarak)
        A = licin(A, 10)
        p0 = A[:, -1]
        geser = np.abs(f - f0)
        ujung = hem + gerigi * np.abs(np.sin(np.pi * geser / lebar_gerigi)) ** .8 * -1 + gerigi
        k = np.linspace(0, 1, nd + 1)[1:]
        B = np.repeat(p0[:, None], nd, 1)
        B[..., 2] = p0[:, None, 2] + (ujung - p0[:, 2])[:, None] * k
        B[..., 0] += sisi * .012 * k
        for _ in range(4):
            s = F(B.reshape(-1, 3)).reshape(B.shape[:2])
            g = nrm(F.gradient(B.reshape(-1, 3)).reshape(B.shape)) * (1, .35, 0)
            B = B + g * np.clip(jarak - s, 0, None)[..., None]
        # kain tidak ikut masuk lagi: jarak keluar hanya boleh bertambah ke bawah
        B[..., 0] = sisi * np.maximum.accumulate(np.abs(np.c_[p0[:, 0], B[..., 0]]), 1)[:, 1:]
        C = licin(np.concatenate([A, B], 1), 10)
        kk = np.r_[np.linspace(-.35, 0, nt).clip(0), k] ** 1.15
        gel = .5 + .5 * np.sin(2 * np.pi * geser / .118 + 1.1 * np.sin(geser * 13) + (0 if sisi > 0 else 1.7))
        gel2 = np.cos(2 * np.pi * geser / .118 + 1.1 * np.sin(geser * 13) + (0 if sisi > 0 else 1.7))
        C[..., 0] += sisi * (lipat * gel)[:, None] * kk
        C[..., 1] += (lipat * .30 * gel2)[:, None] * kk
        setengah.append(C)
    A = np.concatenate([setengah[1][:, ::-1], setengah[0]], 1)
    for _ in range(3):  # tidak ada kulit yang boleh menembus kain
        s = F(A.reshape(-1, 3)).reshape(A.shape[:2])
        A = A + (nrm(F.gradient(A.reshape(-1, 3))) * np.clip(jarak * .9 - s, 0, .02).reshape(-1, 1)).reshape(A.shape)
    N = normal_kisi(A, lambda q: q - (0, 0, 1.0) * np.minimum(q[..., 2:], 1.23) * (0, 0, 1) - q * (0, 1, 0))
    v = np.c_[np.zeros(nf), np.cumsum(np.linalg.norm(np.diff(A, axis=1), axis=2), 1)]
    v = np.minimum(v, v[:, -1:] - v)
    u = np.r_[[np.zeros(A.shape[1])], np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=2), 0)].mean(1)[:, None] * np.ones_like(v)
    kirim(nama, cangkang(A, N, .0035, np.stack([u / .5, np.clip(v / 1.0, .001, .999)], -1)), "Kain", tulang)


def kain_dada():
    na, nt, nd = 121, 13, 13
    a, t = np.meshgrid(np.linspace(-1, 1, na), np.linspace(0, 1, nt), indexing="ij")
    b = np.abs(a)
    zt = 1.205 + .150 * b ** 1.5 - .05 * np.clip((b - .86) / .14, 0, 1) ** 2
    zb = np.full_like(zt, 1.03)
    th = a * D(101)
    A = tembak(F, poros_dada(zt + (zb - zt) * t), arah_datar(th), .013)
    A = licin(A, 14)
    p0, d = A[:, -1], arah_datar(th[:, -1])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p0, axis=0), axis=1))]
    hem = .800 + .030 * b[:, 0] ** 2 + .034 * (1 - np.abs(np.sin(np.pi * (s - s[na // 2]) / .125)) ** .8) * 1
    k = np.linspace(0, 1, nd + 1)[1:]
    B = np.repeat(p0[:, None], nd, 1) + d[:, None] * (.055 * k ** 1.3)[None, :, None]
    B[..., 2] = p0[:, None, 2] + (hem - p0[:, 2])[:, None] * k
    for _ in range(4):
        q = F(B.reshape(-1, 3)).reshape(B.shape[:2])
        B = B + d[:, None] * np.clip(.016 - q, 0, None)[..., None]
    C = licin(np.concatenate([A, B], 1), 8)
    kk = np.r_[np.zeros(nt), k ** 1.1]
    w = 2 * np.pi * s / .112 + 1.2 * np.sin(s * 11)
    C = C + d[:, None] * ((.024 * (.5 + .5 * np.sin(w)))[:, None] * kk)[..., None]
    N = normal_kisi(C, d[:, None] * np.ones((1, C.shape[1], 1)))
    v = np.cumsum(np.linalg.norm(np.diff(C, axis=1), axis=2)[:, ::-1], 1)[:, ::-1]
    v = np.c_[v, np.zeros(na)]
    kirim("Kain_Dada", cangkang(C, N, .0035, np.stack([s[:, None] * np.ones_like(v) / .5, np.clip(v, .001, .999)], -1)), "Kain", "kulit")


def pelana():
    # lapik samak di atas kain
    na, nt = 61, 30
    a, t = np.meshgrid(np.linspace(-1, 1, na), np.linspace(0, 1, nt), indexing="ij")
    b = np.abs(a)
    sudut = 1 - np.sqrt(np.clip(1 - np.clip((b - .72) / .28, 0, 1) ** 2, 0, 1))
    f0, f1 = .125 - .13 * sudut, -.325 + .13 * sudut
    f = f0 + (f1 - f0) * t
    d = arah_badan(a * D(84))
    A = licin(tembak(F, poros_badan(f), d, .024), 16)
    N = normal_kisi(A, d)
    kirim("Pelana_Lapik", cangkang(A, N, .010), "Samak", "Punggung")
    hias("Pelana_Lapik", A, N, "Punggung", .0055, bahan="Samak_Gelap", pk=(("u0", .035), ("u1", .035)), dalam=3, r_paku=.006)
    # dudukan
    na, nt = 31, 30
    a, t = np.meshgrid(np.linspace(-1, 1, na), np.linspace(0, 1, nt), indexing="ij")
    b = np.abs(a)
    w = np.interp(t, [0, .3, .7, 1], [.105, .125, .165, .170])
    zc = np.interp(t, [0, .15, .35, .55, .8, 1], [1.690, 1.640, 1.605, 1.600, 1.625, 1.680])
    A = np.stack([a * w, -(.105 - .385 * t), zc - .105 * b ** 2.6 - .010 * np.exp(-(a / .10) ** 2)], -1)
    A = licin(A, 4)
    N = normal_kisi(A, Z3)
    kirim("Pelana_Dudukan", cangkang(A, N, .034), "Samak_Gelap", "Punggung")
    kirim("Pelana_Jahitan", satu(*[paku(A[[4, -5]][i][3:-3:2], N[[4, -5]][i][3:-3:2], .0042) for i in (0, 1)]), "Kuningan", "Punggung")

    def busur(nama, f_dasar, sudut, atas, maju, zt, gembung, cek):
        na, nh = 57, 26
        a, h = np.meshgrid(np.linspace(-1, 1, na), np.linspace(0, 1, nh), indexing="ij")
        dasar = tembak(F, poros_badan(np.full(na, f_dasar)), arah_badan(np.linspace(-1, 1, na) * D(sudut)), .030)
        dasar = licin(dasar[:, None].repeat(3, 1), 10)[:, 1]
        puncak = np.stack([np.linspace(-1, 1, na) * atas, np.full(na, -(f_dasar + maju)), zt - .055 * np.abs(np.linspace(-1, 1, na)) ** 2.5], 1)
        A = dasar[:, None] * (1 - h[..., None]) + puncak[:, None] * h[..., None]
        A[..., 0] += a * gembung * np.sin(np.pi * h ** .8)
        A[..., 1] += cek * (.060 * a ** 2 - .022 * np.sin(np.pi * h) * (1 - a ** 2))
        A = licin(A, 6)
        n0 = (0, -cek, .15)
        N = normal_kisi(A, np.array(n0, float))
        bb = np.abs(a)
        m = np.clip((.93 - bb) / .1, 0, 1) * np.clip((.90 - h) / .1, 0, 1) * np.clip(h / .12, 0, 1)
        alur = .0030 * np.cos(np.arctan2(a * 1.0, h + .25) * 24) * m
        A = A + N * alur[..., None]
        N = normal_kisi(A, np.array(n0, float))
        kirim(nama, cangkang(A, N, .004), "Baja", "Punggung")
        kirim(nama + "_Alas", cangkang(A - N * .0045, N, .014), "Samak_Gelap", "Punggung")
        hias(nama, A - N * .006, N, "Punggung", .0105, bahan="Kuningan")
        k = tepi_kisi(A[3:-3, 2:-2]) + tepi_kisi(N[3:-3, 2:-2]) * .001
        i = jarang(k, .040)
        kirim(nama + "_Paku", paku(k[i], tepi_kisi(N[3:-3, 2:-2])[i], .0062), "Kuningan", "Punggung")
        p, n = A[na // 2, 14], unit(N[na // 2, 14] * (0, 1, 1))
        kirim(nama + "_Lambang", putaran(p, n, [(.056, -.010), (.057, .003), (.052, .006), (.047, .0035), (.001, .0035)], 40), "Baja_Gelap", "Punggung")
        kirim(nama + "_Bintang", bintang(p + n * .0035, n, Z3, .047, .010), "Kuningan", "Punggung", halus=False)
    busur("Pelana_Depan", .125, 58, .085, .055, 1.835, .055, 1.0)
    busur("Pelana_Belakang", -.300, 62, .165, -.060, 1.800, .040, -1.0)
    # tali perut
    th = D(np.linspace(102, 258, 61))  # bagian atas tertutup kain
    C = tembak(F, poros_badan(np.full(61, .045), 1.2), arah_badan(th), .003)
    kirim("Tali_Perut", tali(C, arah_badan(th), .070, .005), "Samak", "Punggung")
    # sanggurdi
    f0 = -.045
    C = tembak(F, poros_badan(np.full(24, f0)), arah_badan(D(np.linspace(52, 92, 24))), .038)
    z = np.linspace(C[-1, 2] - .02, .905, 16)
    B = np.stack([np.full(16, C[:, 0].max() + .004), np.full(16, -f0), z], 1)
    C = spline(np.vstack([C[::4], B[::4], B[-1:]]), 60)
    kirim("Tali_Sanggurdi", tali(C, np.broadcast_to(X3 + Z3 * .2, C.shape), .034, .005), "Samak", "Punggung", dua=True)
    x, zt = C[-1, 0] + .001, C[-1, 2]
    q = np.linspace(-np.pi, np.pi, 49)[:-1]
    lk = np.stack([np.full(48, x), -f0 + np.sin(q) * .062 * (1 - .22 * np.cos(q)), zt - .075 + np.cos(q) * .085 * np.where(np.cos(q) < 0, .80, 1)], 1)
    kirim("Sanggurdi", satu(pipa(lk, .0072, 10, True),
                            cangkang(*(lambda G: (G, normal_kisi(G, Z3)))(np.stack(np.meshgrid(np.linspace(x - .042, x + .042, 9), np.linspace(-f0 - .060, -f0 + .060, 13), [zt - .143], indexing="ij"), -1)[:, :, 0] + np.array((0, 0, 1.0)) * (.006 * np.cos(np.linspace(0, 12 * np.pi, 13)))[None, :, None] * .3), .006),
                            putaran(np.array((x, -f0, zt + .008)), X3, [(.021, -.006), (.022, 0), (.018, .005), (.001, .006)], 24)), "Baja_Terang", "Punggung", dua=True)
    kirim("Sanggurdi_Bintang", bintang(np.array((x + .0055, -f0, zt + .008)), X3, Z3, .0165, .004), "Kuningan", "Punggung", halus=False, dua=True)


def main():
    global F
    t = time.time()
    F = Paralel(tubuh.medan_dasar)
    for g in (chanfron, pelat_pipi, pelindung_telinga, kekang, crinet, peytral, crupper, kain_dada, pelana):
        g()
        print(f"{g.__name__} {time.time()-t:.0f}s", flush=True)
    kain_badan("Kain_Belakang", -.345, -.950, 97, 97, .015, .735, .050, mundur=.075)
    kain_badan("Kain_Pelana", .155, -.430, 71, 92, .009, .985, .016, gerigi=.022, lebar_gerigi=.101)
    n = sum(np.where(q["F"][:, 2] == q["F"][:, 3], 1, 2).sum() for q in isi)
    with open("data/zirah.pkl", "wb") as h:
        pickle.dump(isi, h)
    print(f"{len(isi)} bagian, {n} segitiga, {time.time()-t:.0f}s")


if __name__ == "__main__":
    main()
