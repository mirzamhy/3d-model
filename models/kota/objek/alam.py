"""alam.py: tumbuhan, sawah, dan benda desa. Daun memakai bidang tipis dua sisi dengan normal menghadap luar tajuk."""
from bangunan import *

for n_, w_, k_ in (("AL_Batang", "#6f563f", 0.9), ("AL_Batang_Muda", "#8a6d4d", 0.9), ("AL_Kelapa", "#97836a", 0.9), ("AL_Kelapa_Gurat", "#7d6a53", 0.92), ("AL_Raja", "#b9b4a8", 0.85), ("AL_Raja_Pelepah", "#6fa03c", 0.55),
                   ("AL_Gedebog", "#9aa657", 0.65), ("AL_Gedebog_Tua", "#8b6a42", 0.85), ("AL_Buah_Pisang", "#c9cc3f", 0.6), ("AL_Jantung", "#7a2746", 0.5), ("AL_Bambu", "#9db04b", 0.5), ("AL_Bambu_Ruas", "#dfe0a8", 0.6),
                   ("AL_Bambu_Kering", "#c69d5c", 0.7), ("AL_Bambu_Tua", "#a67d45", 0.75), ("AL_Buah_Kelapa", "#86a03a", 0.55), ("AL_Buah_Kelapa_Tua", "#c08a3a", 0.6), ("AL_Lumpur", "#6e5a43", 0.55), ("AL_Batu", "#8d8a83", 0.9),
                   ("AL_Kerbau", "#5a5552", 0.75), ("AL_Kerbau_Muda", "#86796d", 0.8), ("AL_Tanduk", "#3a3633", 0.45), ("AL_Hidung", "#2b2726", 0.5), ("AL_Mata", "#120f0e", 0.2), ("AL_Tali", "#d8c08a", 0.9), ("AL_Ember", "#2f86c8", 0.45),
                   ("AL_Mesin_Merah", "#c8321f", 0.4), ("AL_Mesin_Hitam", "#26282a", 0.5), ("AL_Besi", "#7f868a", 0.45), ("AL_Ban", "#26272a", 0.9), ("AL_Kuning", "#edb92e", 0.45), ("AL_Biru", "#2c62a8", 0.5)):
    bahan(n_, w_, k_, 0.5 if n_ == "AL_Besi" else 0.0)
for n_, w_ in (("AL_Daun_A", "#579c35"), ("AL_Daun_B", "#74b542"), ("AL_Daun_C", "#45862f"), ("AL_Daun_Dalam", "#38722c"), ("AL_Palem_A", "#5c9a34"), ("AL_Palem_B", "#79ad40"), ("AL_Palem_Tua", "#b59a4a"),
               ("AL_Pisang_A", "#74b53c"), ("AL_Pisang_B", "#8cc64a"), ("AL_Tulang", "#cfe08a"), ("AL_Daun_Bambu_A", "#7fae3c"), ("AL_Daun_Bambu_B", "#99c04e"), ("AL_Padi_Muda", "#7cc242"), ("AL_Padi_Hijau", "#5fa632"),
               ("AL_Padi_Kuning", "#dcb23c"), ("AL_Padi_Emas", "#c8922c"), ("AL_Jerami", "#d8b865"), ("AL_Kain_Merah", "#c8402f"), ("AL_Kain_Kotak", "#3b6fa5")):
    bahan(n_, w_, 0.8, dua_sisi=True)
bahan("AL_Air_Sawah", "#7fa7a6", 0.06, 0.15)
bahan("AL_Rumbia", "#a88f5d", 0.95, tekstur="rumbia", ubin=1.0)
bahan("AL_Kayu", "#8d6238", 0.8, tekstur="kayu", ubin=1.0)
bahan("AL_Kayu_Tua", "#5f422b", 0.85, tekstur="kayu", ubin=1.0)
bahan("AL_Gedek", "#c6a56c", 0.85, tekstur="gedek", ubin=0.4)
bahan("AL_Tanah", "#a98a62", 0.95, tekstur="tanah", ubin=4.0)
bahan("AL_Rumput", "#86ad4c", 0.95, tekstur="rumput", ubin=4.0)
bahan("AL_Batu_Kali", "#8f8a80", 0.9, tekstur="batu_kali", ubin=1.2)


# ------------------------------------------------------------------ daun
def gumpal(g, c, r, mat, n=10, m=6, benih=0, kuat=0.16, datar=0.22):
    """Gumpalan tajuk: bola bergelombang dengan sisi bawah agak datar; normal halus."""
    rng = np.random.default_rng(benih)
    f = rng.uniform(1.4, 3.2, (4, 3)) * rng.choice((-1, 1), (4, 3))
    h = rng.random(4) * TAU
    r = np.broadcast_to(np.asarray(r, float), 3)
    th = np.linspace(0, math.pi, m + 1)
    ph = np.linspace(0, TAU, n, endpoint=False)
    P = np.array([[(math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)) for b in ph] for a in th])
    d = 1 + kuat * sum(np.sin(P @ f[i] * 1.6 + h[i]) for i in range(4)) / 2
    Q = P * d[..., None]
    Q[..., 2] = np.where(Q[..., 2] < 0, Q[..., 2] * (1 - datar), Q[..., 2])
    Q = Q * r + c
    return g.kisi(Q, mat, tutup_v=True, balik=False)


def helai(g, P, arah, U, pj, lb, mat, nrm):
    """Banyak daun belah ketupat sekaligus. P pangkal, arah sumbu daun, U sisi lebar, pj panjang, lb lebar; nrm normal titik."""
    pj, lb = np.asarray(pj)[:, None], np.asarray(lb)[:, None]
    A_, B_ = P + arah * pj * 0.45 + U * lb / 2, P + arah * pj * 0.45 - U * lb / 2
    V = np.stack([P, B_, P + arah * pj, A_], 1)
    n = len(P)
    F = np.arange(4 * n).reshape(n, 4)
    return g.tambah(V.reshape(-1, 3), F, mat, nrm=np.repeat(nrm, 4, 0))


def tajuk(g, t, gumpalan, kerapatan=30, daun=0.32, mats=("AL_Daun_A", "AL_Daun_B", "AL_Daun_C"), dalam="AL_Daun_Dalam", benih=0, kuat=0.16):
    """Tajuk pohon dari daftar (pusat, jari). Sederhana dan semi: gumpalan. Detail: gumpalan gelap di dalam dan ribuan helai daun."""
    rng = np.random.default_rng(benih)
    pusat = np.mean([c for c, _ in gumpalan], 0)
    for i, (c, r) in enumerate(gumpalan):
        c, r = np.asarray(c, float), np.broadcast_to(np.asarray(r, float), 3)
        if t < DETAIL:
            gumpal(g, c, r, mats[i % len(mats)], pilih(t, 6, 12), pilih(t, 4, 7), benih + i, kuat)
            continue
        gumpal(g, c, r * 0.86, dalam, 12, 7, benih + i, kuat)
        n = int(kerapatan * 4 * math.pi * float(np.mean(r)) ** 2)
        d = satuan(rng.normal(size=(n, 3)))
        d[:, 2] = np.where(d[:, 2] < -0.45, -d[:, 2], d[:, 2])
        P = c + d * r * rng.uniform(0.80, 1.04, n)[:, None]
        nn = satuan(d * 0.75 + satuan(P - pusat) * 0.5 + [0, 0, 0.35])
        a = satuan(np.cross(d, satuan(rng.normal(size=(n, 3)))))
        a = satuan(a + d * rng.uniform(0.0, 0.7, n)[:, None] + [0, 0, -0.25])
        u = satuan(np.cross(a, d + rng.normal(size=(n, 3)) * 0.35))
        pilihan = rng.integers(len(mats), size=n)
        for k, w in enumerate(mats):
            s = pilihan == k
            helai(g, P[s], a[s], u[s], daun * rng.uniform(0.7, 1.25, s.sum()), daun * 0.55 * rng.uniform(0.8, 1.2, s.sum()), w, nn[s])
    return g


def cabang(g, t, a, b, ra, rb, mat="AL_Batang", lengkung=0.12, benih=0):
    rng = np.random.default_rng(benih)
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    m = (a + b) / 2 + rng.normal(size=3) * L * lengkung * [1, 1, 0.4] + [0, 0, L * 0.06]
    p = kurva([a, m, b], pilih(t, 1, 3, 5))
    return g.pipa(p, np.linspace(ra, rb, len(p)), mat, pilih(t, 4, 7, 12))


def pohon_peneduh(t):
    akar = simpul("Pohon_Peneduh", jenis="alam", tinggi=9.2, tajuk=9.5)
    g = Geo()
    n = pilih(t, 6, 10, 18)
    k = pilih(t, 3, 6, 10)
    z = np.linspace(0, 3.1, k + 1)
    r = 0.24 + 0.26 * np.exp(-z / 0.32)
    a = np.linspace(0, TAU, n, endpoint=False)
    P = np.array([[((rr * (1 + 0.22 * math.exp(-zz / 0.45) * math.cos(5 * b))) * math.cos(b) + 0.08 * math.sin(zz * 1.1), (rr * (1 + 0.22 * math.exp(-zz / 0.45) * math.cos(5 * b))) * math.sin(b) + 0.05 * zz * 0.3, zz) for b in a] for zz, rr in zip(z, r)])
    g.kisi(P, "AL_Batang", tutup_v=True, balik=True)
    c0 = P[-1].mean(0)
    rng = np.random.default_rng(3)
    ujung = []
    for i in range(6):
        b = TAU * i / 6 + 0.3
        e = c0 + [2.5 * math.cos(b), 2.5 * math.sin(b), 2.0 + 0.5 * (i % 2)]
        cabang(g, t, c0 + [0, 0, -0.35], e, 0.17, 0.07, benih=i)
        ujung.append(e)
        if t:
            for j in (-1, 1):
                cabang(g, t, c0 * 0.35 + e * 0.65, e + [1.1 * math.cos(b + j * 0.7), 1.1 * math.sin(b + j * 0.7), 0.9], 0.075, 0.03, benih=20 + i * 2 + j)
    cabang(g, t, c0 + [0, 0, -0.35], c0 + [0.2, 0.1, 3.4], 0.18, 0.07, benih=9)
    objek("Batang", g, akar)
    d = Geo()
    B = [((c0[0], c0[1], 7.85), (2.25, 2.25, 1.55))]
    for i in range(6):
        b = TAU * i / 6 + 0.3
        B.append(((c0[0] + 2.65 * math.cos(b), c0[1] + 2.65 * math.sin(b), 5.85 + 0.55 * (i % 3)), (1.7 + 0.2 * (i % 2), 1.7 + 0.2 * (i % 2), 1.25)))
    if t:
        for i in range(7):
            b = TAU * i / 7 + 0.75
            B.append(((c0[0] + 1.65 * math.cos(b), c0[1] + 1.65 * math.sin(b), 7.15 + 0.45 * (i % 3)), (1.35, 1.35, 1.15)))
        for i in range(3):
            b = TAU * i / 3 + 0.4
            B.append(((c0[0] + 0.9 * math.cos(b), c0[1] + 0.9 * math.sin(b), 8.25 + 0.2 * (i % 2)), (1.25, 1.25, 0.95)))
    tajuk(d, t, B, 26, 0.36, benih=5)
    objek("Tajuk", d, akar)


def pelepah(g, t, p0, az, panjang, naik, jatuh, lebar, mats=("AL_Palem_A", "AL_Palem_B"), benih=0, kerut=0.5, tulang="AL_Palem_B", mulai=0.16):
    """Pelepah palem menyirip: tulang melengkung karena beratnya, anak daun menggantung di dua sisi."""
    rng = np.random.default_rng(benih)
    n = pilih(t, 4, 8, 14)
    s = np.linspace(0, 1, n + 1)
    e = np.radians(naik - (naik + jatuh) * s ** 1.25)
    h = np.array([math.cos(az), math.sin(az), 0])
    T = np.cos(e)[:, None] * h + np.sin(e)[:, None] * [0, 0, 1]
    P = np.vstack([p0, p0 + np.cumsum((T[:-1] + T[1:]) / 2 * panjang / n, 0)])
    S = np.array([-h[1], h[0], 0])
    U = np.cross(T, -S)
    if t < DETAIL:  # helaian berlipat V bergerigi
        l = lebar * np.sin(math.pi * np.clip(0.10 + 0.88 * s, 0, 1)) ** 0.7
        l[0] = 0.04
        for sg in (-1, 1):
            E = P + sg * S * l[:, None] - U * (l * kerut)[:, None]
            Q = np.array([P, E]) if sg > 0 else np.array([E, P])
            g.kisi(Q, mats[(benih + (sg > 0)) % len(mats)], balik=True)
        return g
    g.pipa(P, np.linspace(0.035, 0.006, n + 1), tulang, 5)
    k = max(10, int(panjang * 8.5))
    q = np.linspace(mulai, 0.995, k)
    I = lambda M: np.stack([np.interp(q, s, M[:, j]) for j in range(3)], 1)
    Pk, Tk, Uk = I(P), satuan(I(T)), satuan(I(U))
    l = lebar * np.sin(math.pi * np.clip(0.14 + 0.80 * q, 0, 1)) ** 0.6 * rng.uniform(0.88, 1.08, k)
    for sg in (-1, 1):
        a = satuan(sg * S * 0.86 + Tk * (0.42 + 0.35 * q[:, None]) - Uk * kerut * rng.uniform(0.5, 1.0, k)[:, None])
        u = satuan(np.cross(a, Uk))
        m = Pk + a * (l * 0.55)[:, None]
        e_ = m + satuan(a - [0, 0, 0.55]) * (l * 0.45)[:, None]
        w = 0.038 * (0.7 + 0.5 * np.sin(math.pi * q))[:, None]
        V = np.stack([Pk - u * w * 0.6, Pk + u * w * 0.6, m + u * w, m - u * w, e_], 1).reshape(-1, 3)
        j = np.arange(k)[:, None] * 5
        nr = satuan(Uk + sg * S * 0.35 + [0, 0, 0.25])
        for kk, w_ in enumerate(mats):
            b = (np.arange(k) + benih) % len(mats) == kk
            vi = np.where(b)[0]
            VV = V.reshape(-1, 5, 3)[vi].reshape(-1, 3)
            jj = np.arange(len(vi))[:, None] * 5
            F = [tuple(x) for x in jj + [0, 1, 2, 3]] + [tuple(x) for x in jj + [3, 2, 4]]
            g.tambah(VV, F, w_, nrm=np.repeat(nr[vi], 5, 0))
    return g


def kelapa(t):
    akar = simpul("Pohon_Kelapa", jenis="alam", tinggi=10.5)
    g = Geo()
    k = pilih(t, 5, 12, 56)
    s = np.linspace(0, 1, k + 1)
    H = 8.6
    P = np.c_[1.7 * s ** 1.7, 0.25 * np.sin(s * 2.2), H * s]
    r = 0.155 + 0.16 * np.exp(-s * H / 0.55) - 0.03 * s
    P[0] = (0, 0, 0)
    n = pilih(t, 6, 10, 16)
    if t == DETAIL:  # bekas pelepah: modulasi halus tanpa lipatan segmen di pangkal
        rr = r * (1.0 + 0.045 * np.sin(s * 28.0 * TAU))
        rr[0] = r[0]
        g.pipa(P, rr, "AL_Kelapa", n)
    else:
        g.pipa(P, r, "AL_Kelapa", n)
    c = P[-1]
    objek("Batang", g, akar)
    d = Geo()
    d.bola(c + [0, 0, 0.10], (0.2, 0.2, 0.32), "AL_Batang_Muda", pilih(t, 6, 8, 12), pilih(t, 3, 5, 8))
    m = pilih(t, 9, 15, 20)
    for i in range(m):
        f = i / (m - 1)
        az = i * 2.39996
        pelepah(d, t, c + [0.12 * math.cos(az), 0.12 * math.sin(az), 0.18 + 0.12 * (1 - f)], az, 3.4 + 0.5 * math.sin(i * 1.7), 68 - 72 * f, 58 + 24 * f, 0.72, benih=i, mats=("AL_Palem_A", "AL_Palem_B") if f < 0.92 or t == 0 else ("AL_Palem_Tua", "AL_Palem_Tua"))
    o = Geo().bola((0, 0, 0), (0.12, 0.12, 0.145), "AL_Buah_Kelapa", pilih(t, 6, 9, 16), pilih(t, 4, 6, 10))
    o2 = Geo().bola((0, 0, 0), (0.12, 0.12, 0.145), "AL_Buah_Kelapa_Tua", pilih(t, 6, 9, 16), pilih(t, 4, 6, 10))
    for i in range(pilih(t, 4, 8, 12)):
        a = i * 1.9
        d.gabung(o if i % 3 else o2, geser=c + [0.27 * math.cos(a), 0.27 * math.sin(a), -0.10 - 0.13 * (i % 3)])
    objek("Tajuk", d, akar)


def palem_raja(t):
    akar = simpul("Palem_Raja", jenis="alam", tinggi=12.0)
    g = Geo()
    n = pilih(t, 7, 12, 24)
    g.bubut([(0.36, 0), (0.34, 0.12), (0.25, 0.45), (0.22, 1.4), (0.235, 3.4), (0.25, 5.0), (0.20, 7.6), (0.17, 8.4), (0.17, 8.4)], "AL_Raja", n)
    if t == DETAIL:
        for z in np.arange(0.6, 8.3, 0.42):
            rr = float(np.interp(z, [0.45, 1.4, 3.4, 5.0, 7.6, 8.4], [0.25, 0.22, 0.235, 0.25, 0.20, 0.17]))
            g.bubut([(rr + 0.001, -0.012), (rr + 0.006, 0), (rr + 0.001, 0.012)], "AL_Kelapa_Gurat", n, (0, 0, z))
    g.bubut([(0.17, 8.38), (0.20, 8.5), (0.19, 9.1), (0.13, 9.7), (0.06, 10.0), (0, 10.0)], "AL_Raja_Pelepah", n)
    objek("Batang", g, akar)
    d = Geo()
    m = pilih(t, 8, 13, 16)
    for i in range(m):
        f = i / (m - 1)
        az = i * 2.39996
        pelepah(d, t, A(0.07 * math.cos(az), 0.07 * math.sin(az), 9.95 - 0.25 * f), az, 3.1 + 0.3 * math.sin(i * 2.1), 74 - 62 * f, 38 + 22 * f, 0.62, benih=i, kerut=0.35, mulai=0.10)
    d.silinder((0, 0, 9.9), (0.03, 0.02, 11.6), 0.05, "AL_Palem_B", pilih(t, 4, 6, 8), 0.005)
    objek("Tajuk", d, akar)


def daun_pisang(g, t, p0, az, panjang, naik, jatuh, lebar, mat, benih=0):
    rng = np.random.default_rng(benih)
    n = pilih(t, 4, 8, 18)
    s = np.linspace(0, 1, n + 1)
    e = np.radians(naik - (naik + jatuh) * s ** 1.4)
    h = np.array([math.cos(az), math.sin(az), 0])
    T = np.cos(e)[:, None] * h + np.sin(e)[:, None] * [0, 0, 1]
    P = np.vstack([p0, p0 + np.cumsum((T[:-1] + T[1:]) / 2 * panjang / n, 0)])
    P[1:, 2] = np.maximum(P[1:, 2], 0.10 + 0.25 * lebar)  # daun yang terkulai rebah di tanah, tidak menembusnya
    S = np.array([-h[1], h[0], 0])
    U = np.cross(T, -S)
    l = lebar / 2 * np.clip(np.sin(math.pi * np.clip((s - 0.13) / 0.87, 0, 1)) ** 0.45, 0, 1)
    if t == DETAIL:
        g.pipa(P, np.linspace(0.045, 0.006, n + 1), "AL_Tulang", 6)
    else:
        g.pipa(P[:3], np.linspace(0.045, 0.03, 3), mat, 4)
    for sg in (-1, 1):
        if t == DETAIL:  # helaian sobek: tiap ruas berdiri sendiri dengan turun acak
            for i in range(2, n):
                j = rng.uniform(0.0, 0.18)
                sobek = rng.random() < 0.30
                b0, b1 = P[i], P[i + 1] - T[i] * (0.02 if sobek else 0)
                e0 = P[i] + sg * S * l[i] - U[i] * l[i] * (0.16 + j) + T[i] * 0.10 * l[i]
                e1 = P[i + 1] + sg * S * l[i + 1] - U[i + 1] * l[i + 1] * (0.16 + j) + T[i] * 0.10 * l[i + 1] - T[i] * (0.03 if sobek else 0)
                m0, m1 = (b0 + e0) / 2 + U[i] * l[i] * 0.10, (b1 + e1) / 2 + U[i] * l[i + 1] * 0.10
                V = np.array([b0, b1, m1, m0, e1, e0])
                F = [(0, 1, 2, 3), (3, 2, 4, 5)] if sg < 0 else [(3, 2, 1, 0), (5, 4, 2, 3)]
                g.tambah(V, F, mat, nrm=np.tile(satuan(U[i] + sg * S * 0.25), (6, 1)))
        else:
            E = P + sg * S * l[:, None] - U * (l * 0.25)[:, None]
            g.kisi(np.array([P, E]) if sg > 0 else np.array([E, P]), mat, balik=True)
    return P


def pisang(t):
    akar = simpul("Pohon_Pisang", jenis="alam", tinggi=4.4)
    g, d = Geo(), Geo()
    rng = np.random.default_rng(2)
    for i, (x, y, H, m) in enumerate(((0, 0, 2.7, 9), (0.62, 0.35, 2.0, 7), (-0.55, 0.42, 1.5, 6), (-0.2, -0.62, 0.8, 4))):
        c = A(x + 0.10 * H * (x or 0.1), y + 0.05 * H * (y or -0.3), H)
        p = kurva([(x, y, 0), (x * 1.05, y * 1.02, H * 0.5), c], pilih(t, 1, 3, 5))
        g.pipa(p, np.linspace(0.13, 0.075, len(p)) * (0.6 + 0.4 * H / 2.7), "AL_Gedebog", pilih(t, 6, 9, 16))
        if t == DETAIL:
            for k in range(3):  # pelepah kering
                a = k * 2.1 + i
                q = p[1] + [0.10 * math.cos(a), 0.10 * math.sin(a), 0]
                g.batang(q, q + [0.14 * math.cos(a), 0.14 * math.sin(a), -min(0.55, q[2] - 0.04)], 0.08, 0.01, "AL_Gedebog_Tua")
        for j in range(pilih(t, max(4, m - 3), m, m)):
            f = j / m
            az = j * 2.39996 + i
            daun_pisang(d, t, c - [0, 0, 0.05], az, (1.35 + 0.75 * H / 2.7) * rng.uniform(0.9, 1.08), 78 - 42 * f, 22 + 45 * f, 0.52 * (0.75 + 0.25 * H / 2.7), ("AL_Pisang_A", "AL_Pisang_B")[j % 2], i * 20 + j)
        if i == 0:  # tandan dan jantung
            q = kurva([c, c + [0.28, -0.22, 0.16], c + [0.46, -0.36, -0.20], c + [0.48, -0.38, -1.05]], pilih(t, 2, 4, 7))
            g.pipa(q, 0.028, "AL_Gedebog", pilih(t, 4, 6, 8))
            e = c + [0.48, -0.38, -1.05]
            g.bubut([(0, -0.26), (0.05, -0.17), (0.075, -0.06), (0.05, 0.03), (0, 0.06)], "AL_Jantung", pilih(t, 5, 8, 14), e)
            for k in range(pilih(t, 3, 5, 6)):
                z = -0.30 - 0.11 * k
                m2 = pilih(t, 5, 8, 12)
                for u in range(m2):
                    a = TAU * u / m2 + k * 0.3
                    b = c + [0.47, -0.37, z] + A(math.cos(a), math.sin(a), 0) * 0.05
                    f_ = b + A(math.cos(a) * 0.12, math.sin(a) * 0.12, 0.05)
                    w = f_ + A(math.cos(a) * 0.03, math.sin(a) * 0.03, 0.11)
                    g.pipa([b, f_, w], [0.016, 0.026, 0.010], "AL_Buah_Pisang", pilih(t, 3, 4, 6))
    objek("Batang", g, akar)
    objek("Tajuk", d, akar)


def bambu(t):
    akar = simpul("Rumpun_Bambu", jenis="alam", tinggi=9.0)
    g, d = Geo(), Geo()
    rng = np.random.default_rng(4)
    m = pilih(t, 9, 20, 30)
    PP, AA, UU, NN = [], [], [], []
    for i in range(m):
        a, r = i * 2.39996, 0.75 * math.sqrt((i + 0.5) / m)
        H = rng.uniform(6.6, 9.2) * (1 - 0.12 * r)
        b = A(r * math.cos(a), r * math.sin(a), 0)
        o = A(math.cos(a), math.sin(a), 0)
        l = rng.uniform(0.9, 2.3) * (0.45 + r)
        s = np.linspace(0, 1, pilih(t, 4, 7, 11))
        P = b + o * (l * s ** 2.4)[:, None] + A(0, 0, 1) * (H * (s - 0.12 * s ** 4))[:, None]
        R = np.linspace(0.055, 0.012, len(s))
        g.pipa(P, R, "AL_Bambu", pilih(t, 4, 6, 9))
        if t == DETAIL:
            q = np.arange(0.35, H * 0.86, 0.42) / H
            for f in q:
                c = np.array([np.interp(f, s, P[:, j]) for j in range(3)])
                rr = np.interp(f, s, R)
                g.bubut([(rr * 0.98, -0.010), (rr * 1.16, 0), (rr * 0.98, 0.010)], "AL_Bambu_Ruas", 7, c)
        # rumpun daun di paruh atas
        k = pilih(t, 3, 5, 9)
        for j in range(k):
            f = 0.42 + 0.58 * (j + rng.random() * 0.6) / k
            c = np.array([np.interp(f, s, P[:, q_]) for q_ in range(3)])
            if t == SEDERHANA:
                gumpal(d, c + o * 0.15, A(0.62, 0.62, 0.42) * rng.uniform(0.8, 1.15) * 1.25, ("AL_Daun_Bambu_A", "AL_Daun_Bambu_B")[(i + j) % 2], 5, 3, i * 9 + j, 0.3)
            elif t == SEMI:
                # Ranting daun bambu bergaya rapi yang menempel langsung pada ruas batang
                for q_i in range(5):
                    az = math.atan2(o[1], o[0]) + rng.uniform(-1.35, 1.35)
                    pj = rng.uniform(0.65, 1.15)
                    lb = rng.uniform(0.09, 0.14)
                    pitch = rng.uniform(0.18, 0.58)
                    dr = satuan(A(math.cos(az), math.sin(az), pitch))
                    side = satuan(np.cross(dr, [0, 0, 1]))
                    mid = c + dr * (pj * 0.48)
                    tip = c + dr * pj + [0, 0, -pj * 0.24]
                    nn = satuan(np.cross(side, tip - c))
                    mat_d = ("AL_Daun_Bambu_A", "AL_Daun_Bambu_B")[(i + j + q_i) % 2]
                    d.tambah([c, mid + side * lb, tip, mid - side * lb], [(0, 1, 2, 3)], mat_d, nrm=np.tile(nn, (4, 1)))
            else:
                z = 26
                u = satuan(rng.normal(size=(z, 3)) * [1, 1, 0.5] + o * 0.5)
                jr = rng.uniform(0.08, 0.60, z)
                PP.append(c + u * jr[:, None])
                for e in (c + u * jr[:, None])[jr > 0.30]:  # ranting halus pembawa daun terluar
                    g.pipa([c, e], [0.007, 0.003], "AL_Bambu", 3)
                v = satuan(u * 0.7 + [0, 0, -0.75] + rng.normal(size=(z, 3)) * 0.25)
                AA.append(v), UU.append(satuan(np.cross(v, rng.normal(size=(z, 3))))), NN.append(satuan(u * 0.6 + o * 0.4 + [0, 0, 0.6]))
    if t == DETAIL:
        P, a, u, nn = map(np.vstack, (PP, AA, UU, NN))
        for k, w in enumerate(("AL_Daun_Bambu_A", "AL_Daun_Bambu_B")):
            s = np.arange(len(P)) % 2 == k
            helai(d, P[s], a[s], u[s], rng.uniform(0.24, 0.40, s.sum()), rng.uniform(0.045, 0.065, s.sum()), w, nn[s])
    objek("Batang", g, akar)
    objek("Tajuk", d, akar)


# ------------------------------------------------------------------ sawah
def padi(g, t, titik, h, mat, bulir=None, benih=0, n=None):
    """Rumpun padi di banyak titik sekaligus. Tiap helai dua segitiga melengkung; bulir merunduk bila sudah tua."""
    rng = np.random.default_rng(benih)
    T = np.asarray(titik, float)
    n = n or pilih(t, 3, 4, 6)
    P = np.repeat(T, n, 0)
    k = len(P)
    a = rng.random(k) * TAU
    d = np.c_[np.cos(a), np.sin(a), np.zeros(k)]
    s = np.c_[-d[:, 1], d[:, 0], np.zeros(k)]
    hh = h * rng.uniform(0.75, 1.1, k)
    P = P + d * (rng.uniform(0.01, 0.05, k) * h / 0.5)[:, None]
    w = h * pilih(t, 0.085, 0.055, 0.032)
    m = P + d * (hh * 0.16)[:, None] + A(0, 0, 1) * (hh * 0.62)[:, None]
    e = P + d * (hh * 0.46)[:, None] + A(0, 0, 1) * (hh * 0.92)[:, None]
    V = np.stack([P - s * w / 2, P + s * w / 2, m + s * w * 0.45, m - s * w * 0.45, e], 1).reshape(-1, 3)
    j = np.arange(k)[:, None] * 5
    nr = np.repeat(satuan(d * 0.35 + [0, 0, 1.0]), 5, 0)
    g.tambah(V, [tuple(x) for x in j + [0, 1, 2, 3]] + [tuple(x) for x in j + [3, 2, 4]], mat, nrm=nr)
    if bulir and t:
        q = rng.random(k) < 0.45
        P, d, s, hh, m = P[q], d[q], s[q], hh[q], m[q]
        b = P + d * (hh * 0.26)[:, None] + A(0, 0, 1) * (hh * 1.02)[:, None]
        c = b + d * (hh * 0.20)[:, None] - A(0, 0, 1) * (hh * 0.02)[:, None]
        e = c + d * (hh * 0.10)[:, None] - A(0, 0, 1) * (hh * 0.20)[:, None]
        w = h * 0.05
        k = len(P)
        V = np.stack([b - s * w / 3, b + s * w / 3, c + s * w / 2, c - s * w / 2, e], 1).reshape(-1, 3)
        j = np.arange(k)[:, None] * 5
        g.tambah(V, [tuple(x) for x in j + [0, 1, 2, 3]] + [tuple(x) for x in j + [3, 2, 4]], bulir, nrm=np.repeat(satuan(d * 0.35 + [0, 0, 1.0]), 5, 0))
    return g


def pematang(g, t, a, b, z, lebar=0.5, tinggi=0.22, mat="AL_Rumput"):
    a, b = np.asarray(a, float), np.asarray(b, float)
    pr = [(-lebar / 2 - 0.10, -0.25), (-lebar / 2, tinggi * 0.75), (-lebar / 4, tinggi), (lebar / 4, tinggi), (lebar / 2, tinggi * 0.75), (lebar / 2 + 0.10, -0.25)]
    n = pilih(t, 1, 5, 12)
    q = np.linspace(0, 1, n + 1)
    p = np.c_[a + (b - a) * q[:, None], np.full(n + 1, z)]
    return g.sapu(pr, p, mat, tegak=True)


def sawah(t):
    akar = simpul("Sawah", jenis="alam", ukuran="16 x 12 m", petak=4)
    g, d = Geo(), Geo()
    rng = np.random.default_rng(8)
    zs = {(0, 0): 0.42, (1, 0): 0.42, (0, 1): 0.62, (1, 1): 0.62}
    jenis = {(0, 0): "muda", (1, 0): "hijau", (0, 1): "emas", (1, 1): "hijau2"}
    X, Y = 8.0, 6.0
    xt, yt = -0.8, 0.2
    for i in (0, 1):
        for j in (0, 1):
            x0, x1 = ((-X, xt), (xt, X))[i]
            y0, y1 = ((-Y, yt), (yt, Y))[j]
            z = zs[i, j]
            g.tambah([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], "AL_Air_Sawah" if jenis[i, j] != "emas" else "AL_Lumpur")
            jr = {"muda": pilih(t, 0.75, 0.42, 0.30), "hijau": pilih(t, 0.65, 0.36, 0.25), "hijau2": pilih(t, 0.65, 0.36, 0.25), "emas": pilih(t, 0.65, 0.36, 0.26)}[jenis[i, j]]
            xs, ys = np.arange(x0 + 0.55, x1 - 0.45, jr), np.arange(y0 + 0.55, y1 - 0.45, jr)
            Q = np.array([(a, b, z - 0.02) for a in xs for b in ys]) + np.c_[rng.normal(size=(len(xs) * len(ys), 2)) * 0.018, np.zeros(len(xs) * len(ys))]
            if jenis[i, j] == "muda":
                padi(d, t, Q, 0.30, "AL_Padi_Muda", None, i * 2 + j)
            elif jenis[i, j] == "emas":
                padi(d, t, Q, 0.82, "AL_Padi_Kuning", "AL_Padi_Emas", 5, pilih(t, 4, 6, 9))
            else:
                padi(d, t, Q, 0.62, "AL_Padi_Hijau" if jenis[i, j] == "hijau" else "AL_Padi_Muda", None, i * 2 + j, pilih(t, 4, 6, 8))
    for a, b, z in (((-X, -Y + 0.25), (X, -Y + 0.25), 0.42), ((-X, Y - 0.25), (X, Y - 0.25), 0.62), ((-X, yt), (X, yt), 0.62), ((-X + 0.25, -Y), (-X + 0.25, yt), 0.42), ((-X + 0.25, yt), (-X + 0.25, Y), 0.62), ((X - 0.25, -Y), (X - 0.25, yt), 0.42), ((X - 0.25, yt), (X - 0.25, Y), 0.62), ((xt, -Y), (xt, yt), 0.42), ((xt, yt), (xt, Y), 0.62)):
        pematang(g, t, a, b, z)
    # sisi tanah modul
    for a, b in (((-X, -Y), (X, -Y)), ((X, -Y), (X, Y)), ((X, Y), (-X, Y)), ((-X, Y), (-X, -Y))):
        a, b = A(*a), A(*b)
        q = [a, b]
        if a[0] == b[0]:
            y_ = yt
            q = [a, A(a[0], y_), b]
        for u, v in zip(q[:-1], q[1:]):
            z = 0.62 if (u[1] + v[1]) / 2 > yt else 0.42
            g.tambah([(*u, 0), (*v, 0), (*v, z + 0.05), (*u, z + 0.05)], [(0, 1, 2, 3)], "AL_Tanah")
    g.tambah([(-X, -Y, 0), (X, -Y, 0), (X, Y, 0), (-X, Y, 0)], [(3, 2, 1, 0)], "AL_Tanah")
    if t:  # pintu air bambu antarpetak
        for x in (-4.6, 3.6):
            g.silinder((x, yt + 0.42, 0.67), (x, yt - 0.46, 0.60), 0.05, "AL_Bambu_Kering", 8)
    objek("Lahan", g, akar)
    objek("Padi", d, akar)


def tiang_bambu(g, t, a, b, r=0.045, mat="AL_Bambu_Kering"):
    """Batang bambu kering beruas."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    g.silinder(a, b, r, mat, pilih(t, 5, 8, 12), r * 0.9)
    if t == DETAIL:
        L = np.linalg.norm(b - a)
        d = (b - a) / L
        for s in np.arange(0.22, L - 0.05, 0.38):
            g.bubut([(r * 0.97, -0.009), (r * 1.14, 0), (r * 0.97, 0.009)], "AL_Bambu_Tua", 10, a + d * s, d)
    return g


def rumbia(g, t, P, tebal=0.16, mat="AL_Rumbia", lapis=3):
    """Atap jerami bersusun: P = empat titik (bawah kiri, bawah kanan, atas kanan, atas kiri)."""
    P = np.asarray(P, float)
    n = satuan(np.cross(P[1] - P[0], P[3] - P[0]))
    k = pilih(t, 1, lapis, lapis + 2)
    rng = np.random.default_rng(int(abs(P.sum()) * 10) % 999)
    for i in range(k):
        f0, f1 = i / k, min(1, (i + 1) / k + 0.10 * (k > 1))
        a, b = P[0] + (P[3] - P[0]) * f0, P[1] + (P[2] - P[1]) * f0
        c, d = P[1] + (P[2] - P[1]) * f1, P[0] + (P[3] - P[0]) * f1
        m = pilih(t, 1, 8, 22)
        u = np.linspace(0, 1, m + 1)
        j = (rng.uniform(-0.05, 0.05, m + 1) if t else np.zeros(m + 1))
        turun = satuan(P[0] - P[3])
        B0 = a + (b - a) * u[:, None] + turun * j[:, None]
        T0 = d + (c - d) * u[:, None]
        g.kisi(np.array([B0 + n * tebal, T0 + n * tebal * 0.35]), mat, balik=True).kisi(np.array([B0, B0 + n * tebal]), mat, balik=True)
        for e, bl in ((0, False), (-1, True)):
            g.tambah([B0[e], T0[e], T0[e] + n * tebal * 0.35, B0[e] + n * tebal], [(0, 1, 2, 3) if not bl else (3, 2, 1, 0)], mat)
    g.tambah(P - n * 0.01, [(3, 2, 1, 0)], mat)
    return g


def gubuk(t):
    akar = simpul("Gubuk_Sawah", jenis="alam", ukuran="2.6 x 2.4 m")
    g = Geo()
    X, Y, zf, H = 1.2, 1.1, 0.7, 2.35
    for x in (-X, X):
        for y in (-Y, Y):
            g.kotak((x, y, 0.06), (0.26, 0.26, 0.12), "AL_Batu", 0.02 if t else 0)
            tiang_bambu(g, t, (x, y, 0.10), (x, y, H), 0.05)
    for y in (-Y, Y):
        tiang_bambu(g, t, (-X - 0.12, y, zf - 0.08), (X + 0.12, y, zf - 0.08), 0.045)
        tiang_bambu(g, t, (-X - 0.2, y, H), (X + 0.2, y, H), 0.045)
    for x in (-X, 0, X):
        tiang_bambu(g, t, (x, -Y - 0.1, zf - 0.02), (x, Y + 0.1, zf - 0.02), 0.035)
    n = pilih(t, 1, 14, 26)
    if t:
        for i in range(n):
            y = -Y + 2 * Y * (i + 0.5) / n
            g.silinder((-X - 0.06, y, zf + 0.03), (X + 0.06, y, zf + 0.03), Y / n * 0.92, "AL_Bambu_Kering" if i % 3 else "AL_Bambu_Tua", pilih(t, 0, 5, 7))
    else:
        g.balok((-X, -Y, zf), (X, Y, zf + 0.05), "AL_Bambu_Kering")
    for a, b in (((-X, Y), (X, Y)), ((-X, -Y), (-X, Y)), ((X, -Y), (X, Y))):
        tiang_bambu(g, t, (*a, zf + 0.55), (*b, zf + 0.55), 0.03)
    # gedek separuh di belakang
    g.balok((-X, Y - 0.02, zf + 0.05), (X, Y + 0.02, zf + 0.52), "AL_Gedek")
    zr = H + 1.05
    for s in (-1, 1):
        P = [(-X - 0.45, s * (Y + 0.55), H - 0.30), (X + 0.45, s * (Y + 0.55), H - 0.30), (X + 0.35, 0, zr), (-X - 0.35, 0, zr)]
        rumbia(g, t, P if s < 0 else [P[1], P[0], P[3], P[2]])
    for x in (-X, X):
        tiang_bambu(g, t, (x, -Y, H), (x, 0, zr - 0.05), 0.035), tiang_bambu(g, t, (x, Y, H), (x, 0, zr - 0.05), 0.035)
    g.silinder((-X - 0.42, 0, zr + 0.06), (X + 0.42, 0, zr + 0.06), 0.13, "AL_Rumbia", pilih(t, 6, 10, 16))
    for i in range(3):  # tangga
        tiang_bambu(g, t, (-0.32, -Y - 0.55 + 0.17 * i, 0.12 + 0.2 * i), (0.32, -Y - 0.55 + 0.17 * i, 0.12 + 0.2 * i), 0.028)
    for x in (-0.3, 0.3):
        tiang_bambu(g, t, (x, -Y - 0.65, 0.045), (x, -Y - 0.02, zf + 0.02), 0.032)
    if t:  # caping dan kendi
        g.bubut([(0.24, 0), (0.235, 0.012), (0.02, 0.16), (0, 0.165)], "AL_Jerami", pilih(t, 0, 14, 28), (0.75, 0.55, zf + 0.065)).bubut([(0.23, 0.0), (0.0, 0.14)][::-1], "AL_Jerami", 14, (0.75, 0.55, zf + 0.062))
        g.bubut([(0, 0), (0.07, 0), (0.11, 0.07), (0.09, 0.15), (0.035, 0.19), (0.035, 0.24), (0.05, 0.25), (0.0, 0.25)], "BG_Bubungan", pilih(t, 0, 10, 20), (-0.8, 0.6, zf + 0.065))
    objek("Gubuk", g, akar)


def lumbung(t):
    """Lumbung padi bergaya Sasak: badan bertudung atap lengkung di atas empat tiang berpiringan antitikus."""
    akar = simpul("Lumbung_Padi", jenis="alam", tinggi=6.4)
    g = Geo()
    X, Y, zf = 1.15, 1.35, 2.0
    g.lempeng(bulat(kotak2(4.4, 4.8), 0.2, pilih(t, 1, 3, 5)), 0, 0.32, "AL_Batu_Kali")
    g.lempeng(bulat(kotak2(4.2, 4.6), 0.2, pilih(t, 1, 3, 5)), 0.32, 0.38, "AL_Tanah")
    n = pilih(t, 8, 16, 30)
    for x in (-X, X):
        for y in (-Y, Y):
            g.silinder((x, y, 0.38), (x, y, zf - 0.02), 0.11, "AL_Kayu_Tua", n, 0.10)
            g.bubut([(0.10, 0), (0.40, 0.02), (0.42, 0.05), (0.40, 0.08), (0.10, 0.10)], "AL_Kayu", n, (x, y, zf - 0.38))
    for y in (-Y, Y):
        g.balok((-X - 0.45, y - 0.08, zf - 0.02), (X + 0.45, y + 0.08, zf + 0.16), "AL_Kayu_Tua", 0.01 if t == DETAIL else 0)
    for x in (-X, X):
        g.balok((x - 0.07, -Y - 0.55, zf + 0.16), (x + 0.07, Y + 0.55, zf + 0.30), "AL_Kayu_Tua", 0.01 if t == DETAIL else 0)
    g.balok((-X - 0.40, -Y - 0.40, zf + 0.30), (X + 0.40, Y + 0.40, zf + 0.36), "AL_Kayu")
    # balai di kolong
    g.balok((-X + 0.05, -Y + 0.05, 0.86), (X - 0.05, Y - 0.05, 0.94), "AL_Bambu_Kering")
    if t:
        for y in np.linspace(-Y + 0.1, Y - 0.1, pilih(t, 0, 12, 24)):
            g.silinder((-X + 0.02, y, 0.95), (X - 0.02, y, 0.95), 0.03, "AL_Bambu_Kering", 5)
    # profil atap tapal kuda
    m = pilih(t, 5, 10, 22)
    s = np.linspace(-1, 1, 2 * m + 1)
    W, z0, H = 1.62, zf + 0.10, 3.35
    def prof(k, dz=0.0):
        u = np.abs(s)
        x = np.sign(s) * W * k * np.where(u > 0.45, 1.0 + 0.13 * np.sin((u - 0.45) / 0.55 * math.pi), np.sin(np.clip(u / 0.45, 0, 1) * math.pi / 2) ** 0.86)
        z = z0 + H * k ** 0.6 * np.where(u > 0.45, 0.62 * (1 - u) / 0.55, 0.62 + 0.38 * np.cos(np.clip(u / 0.45, 0, 1) * math.pi / 2) ** 0.9)
        return np.c_[x, z + dz]
    a, b = prof(1.0), prof(0.90)
    Yr = Y + 0.72
    k = pilih(t, 1, 5, 9)
    ys = np.linspace(-Yr, Yr, 3 if not t else 5)
    S = np.array([np.c_[a[:, 0], np.full(len(a), y), a[:, 1]] for y in ys])
    g.kisi(S, "AL_Rumbia", balik=True)
    S2 = np.array([np.c_[b[:, 0], np.full(len(b), y), b[:, 1]] for y in ys])
    g.kisi(S2, "AL_Rumbia")
    for y, bl in ((-Yr, False), (Yr, True)):
        q = np.array([np.c_[a[:, 0], np.full(len(a), y), a[:, 1]], np.c_[b[:, 0], np.full(len(b), y), b[:, 1]]])
        g.kisi(q, "AL_Rumbia", balik=bl)
    for e in (0, -1):
        g.tambah([(*[a[e, 0]], -Yr, a[e, 1]), (a[e, 0], Yr, a[e, 1]), (b[e, 0], Yr, b[e, 1]), (b[e, 0], -Yr, b[e, 1])], [(0, 1, 2, 3) if e == -1 else (3, 2, 1, 0)], "AL_Rumbia")
    # dinding muka gedek dengan pintu kecil
    c = prof(0.90)
    c = c[c[:, 1] >= zf + 0.33]
    c = np.vstack([[c[0, 0], zf + 0.34], c, [c[-1, 0], zf + 0.34]])
    for y, sg in ((-Y - 0.28, -1), (Y + 0.28, 1)):
        g.lempeng(c if np.sum(c[:, 0] * np.roll(c[:, 1], -1) - np.roll(c[:, 0], -1) * c[:, 1]) > 0 else c[::-1], y - 0.02, y + 0.02, "AL_Gedek", "xz")
        g.balok((-0.36, min(y, y + sg * 0.05), zf + 1.25), (0.36, max(y, y + sg * 0.05), zf + 2.15), "AL_Kayu").balok((-0.42, min(y, y + sg * 0.035), zf + 1.19), (0.42, max(y, y + sg * 0.035), zf + 2.21), "AL_Kayu_Tua")
        if t:
            for x in (-0.95, 0.95):
                g.balok((x - 0.05, min(y, y + sg * 0.045), zf + 0.36), (x + 0.05, max(y, y + sg * 0.045), zf + 2.35), "AL_Bambu_Tua")
            g.balok((-1.35, min(y, y + sg * 0.045), zf + 0.95), (1.35, max(y, y + sg * 0.045), zf + 1.03), "AL_Bambu_Tua")
    g.silinder((0, -Yr - 0.05, a[:, 1].max() + 0.03), (0, Yr + 0.05, a[:, 1].max() + 0.03), 0.12, "AL_Rumbia", pilih(t, 6, 10, 16))
    # tangga
    for x in (-0.28, 0.28):
        g.batang((x, -3.25, 0.03), (x, -Y - 0.42, zf + 0.30), 0.06, 0.09, "AL_Kayu_Tua")
    for i in range(1, 7):
        f = i / 7
        g.silinder((-0.28, -3.25 + (3.25 - Y - 0.42) * f, 0.03 + (zf + 0.27) * f), (0.28, -3.25 + (3.25 - Y - 0.42) * f, 0.03 + (zf + 0.27) * f), 0.025, "AL_Bambu_Kering", pilih(t, 4, 6, 10))
    objek("Lumbung", g, akar)


def jembatan_bambu(t):
    akar = simpul("Jembatan_Bambu", jenis="alam", bentang=8.0, lebar=1.3)
    g = Geo()
    L, W = 4.2, 0.65
    zt = lambda x: 1.55 + 0.32 * (1 - (x / L) ** 2)
    xs = np.linspace(-L, L, pilih(t, 5, 9, 15))
    for y in (-W, 0, W):
        g.pipa([(x, y, zt(x) - 0.07) for x in xs], 0.055, "AL_Bambu_Tua", pilih(t, 5, 8, 12))
    n = pilih(t, 14, 44, 76)
    if t:
        for i in range(n):
            x = -L + 2 * L * (i + 0.5) / n
            g.silinder((x, -W - 0.12, zt(x) + 0.01), (x, W + 0.12, zt(x) + 0.01), L / n * 0.95, ("AL_Bambu_Kering", "AL_Bambu_Kering", "AL_Bambu_Tua")[i % 3], pilih(t, 0, 5, 8))
    else:
        P = np.array([[(x, y, zt(x) + 0.03) for x in xs] for y in (-W - 0.12, W + 0.12)])
        g.kisi(P, "AL_Bambu_Kering", balik=False).kisi(P, "AL_Bambu_Kering", balik=True)
    # rangka A dan pagar
    for x in (-2.5, 0, 2.5):
        for s in (-1, 1):
            tiang_bambu(g, t, (x, s * (W + 0.55), 0.0), (x, s * (W - 0.02), zt(x) + 1.0), 0.05)
            tiang_bambu(g, t, (x + 0.0, s * (W + 0.02), 0.0), (x, s * (W + 0.10), zt(x) + 0.95), 0.045)
        tiang_bambu(g, t, (x, -W - 0.35, zt(x) - 0.17), (x, W + 0.35, zt(x) - 0.17), 0.045)
    for s in (-1, 1):
        for x in (-L + 0.1, L - 0.1):
            tiang_bambu(g, t, (x, s * (W + 0.06), 0.0), (x, s * (W + 0.06), zt(x) + 0.95), 0.05)
        for h in (0.45, 0.88):
            g.pipa([(x, s * (W + 0.06), zt(x) + h) for x in xs], 0.032, "AL_Bambu_Kering", pilih(t, 4, 7, 10))
        if t:
            for i in range(pilih(t, 0, 8, 16)):
                x = -L + 0.3 + (2 * L - 0.6) * i / (pilih(t, 0, 8, 16) - 1)
                g.silinder((x, s * (W + 0.06), zt(x)), (x, s * (W + 0.06), zt(x) + 0.88), 0.018, "AL_Bambu_Tua", 5)
        if t == DETAIL:  # ikatan ijuk
            for x in (-2.5, 0, 2.5):
                for h in (0.45, 0.88):
                    g.bubut([(0.052, -0.035), (0.060, 0), (0.052, 0.035)], "AL_Hidung", 8, (x, s * (W + 0.055), zt(x) + h), (1, 0, 0))
    objek("Jembatan", g, akar)


def sumur(t):
    r_k = 0.11
    akar = simpul("Sumur", jenis="alam", jari_katrol=r_k, dalam_timba=2.6)
    g = Geo()
    n = pilih(t, 10, 20, 40)
    g.lempeng(bulat(kotak2(2.9, 2.9), 0.25, pilih(t, 1, 3, 6)), 0, 0.14, "BG_Beton")
    g.bubut([(0.68, 0.14), (0.68, 0.92), (0.72, 0.92), (0.72, 1.0), (0.50, 1.0), (0.50, 0.18)], "AL_Batu_Kali", n)
    g.bubut([(0.50, 0.2), (0, 0.2)], "AL_Hidung", n).bubut([(0.50, 0.30), (0, 0.30)], "AL_Air_Sawah", n)
    for x in (-0.86, 0.86):
        g.balok((x - 0.06, -0.06, 0.14), (x + 0.06, 0.06, 2.30), "AL_Kayu_Tua", 0.008 if t == DETAIL else 0)
    g.balok((-1.0, -0.05, 2.18), (1.0, 0.05, 2.30), "AL_Kayu_Tua")
    for s in (-1, 1):
        P = [(-1.2, s * 0.72, 2.24), (1.2, s * 0.72, 2.24), (1.2, 0, 2.78), (-1.2, 0, 2.78)]
        atap_bidang(g, t, P if s < 0 else [P[1], P[0], P[3], P[2]], tebal=0.04)
    bubungan(g, t, (-1.2, 0, 2.80), (1.2, 0, 2.80), 0.09)
    for x in (-0.86, 0.86):  # tiang ajuk dan kaki kuda-kuda memikul atap
        g.balok((x - 0.04, -0.04, 2.28), (x + 0.04, 0.04, 2.76), "AL_Kayu_Tua")
        for s in (-1, 1):
            g.batang((x, s * 0.70, 2.225), (x, 0, 2.735), 0.05, 0.05, "AL_Kayu_Tua").batang((x, 0, 2.20), (x, s * 0.70, 2.225), 0.05, 0.05, "AL_Kayu_Tua")
    g.balok((-0.04, -0.035, 2.04), (0.04, 0.035, 2.18), "AL_Besi")
    if t:
        g.bubut([(0.17, 0), (0.20, 0.24), (0.205, 0.24), (0.19, 0.22), (0.16, 0.02)], "AL_Ember", pilih(t, 0, 12, 24), (1.0, -0.95, 0.14))
    objek("Sumur", g, akar)
    k = Geo().bubut([(0.03, -0.03), (r_k + 0.02, -0.03), (r_k, -0.008), (r_k, 0.008), (r_k + 0.02, 0.03), (0.03, 0.03)], "AL_Besi", n, sumbu=(0, 1, 0))
    if t == DETAIL:
        for i in range(4):
            a = TAU * i / 4
            k.silinder((0.055 * math.cos(a), -0.032, 0.055 * math.sin(a)), (0.055 * math.cos(a), 0.032, 0.055 * math.sin(a)), 0.016, "AL_Hidung", 8)
    objek("Katrol", k, akar, (0, 0, 1.96), gerak="putar", sumbu="y", jari=r_k, pasangan="Timba")
    tl = Geo()
    tl.silinder((r_k, 0, 0.22), (r_k, 0, 0.86), 0.010, "AL_Tali", pilih(t, 4, 6, 8))
    tl.bubut([(0, 0.0), (0.115, 0), (0.15, 0.20), (0.155, 0.20), (0.14, 0.18), (0.10, 0.015), (0, 0.015)], "AL_Ember", pilih(t, 8, 14, 28), (r_k, 0, -0.10))
    tl.pipa(kurva([(r_k - 0.145, 0, 0.09), (r_k - 0.09, 0, 0.20), (r_k, 0, 0.24), (r_k + 0.09, 0, 0.20), (r_k + 0.145, 0, 0.09)], pilih(t, 1, 3, 6)), 0.006, "AL_Besi", 5)
    objek("Timba", tl, akar, (0, 0, 1.10), gerak="geser", sumbu="z", maks=-0.75, fungsi="timba")
    tr = Geo().silinder((-r_k, 0, 0.0), (-r_k, 0, 0.86), 0.010, "AL_Tali", pilih(t, 4, 6, 8))
    objek("Tali_Tarik", tr, akar, (0, 0, 1.10))


def orang_sawah(t):
    akar = simpul("Orang_Sawah", jenis="alam", tinggi=2.0)
    g = Geo()
    tiang_bambu(g, t, (0, 0, 0), (0, 0, 1.86), 0.03)
    tiang_bambu(g, t, (-0.72, 0, 1.32), (0.72, 0, 1.36), 0.025)
    n = pilih(t, 8, 14, 24)
    # baju dari jerami berbalut kain
    pr = [(0.20, 0.72), (0.23, 0.80), (0.20, 1.10), (0.22, 1.30), (0.12, 1.42), (0.05, 1.45)]
    g.bubut(pr, "AL_Kain_Merah", n)
    for s in (-1, 1):
        g.pipa([(s * 0.12, 0, 1.33), (s * 0.40, 0, 1.34), (s * 0.62, 0, 1.35)], [0.105, 0.085, 0.095], "AL_Kain_Merah", n)
    g.bola((0, 0, 1.60), (0.135, 0.13, 0.15), "AL_Jerami", n, pilih(t, 5, 8, 14))
    g.bubut([(0.33, 0), (0.32, 0.015), (0.03, 0.21), (0, 0.215)], "AL_Bambu_Kering", n, (0, 0, 1.66)).bubut([(0, 0.19), (0.32, 0.0)], "AL_Bambu_Tua", n, (0, 0, 1.66))
    if t:
        rng = np.random.default_rng(3)
        def berkas(c, d, m, l, s):
            for i in range(m):
                v = satuan(np.asarray(d, float) + rng.normal(size=3) * s)
                u = satuan(np.cross(v, rng.normal(size=3))) * 0.008
                p = np.asarray(c, float) + rng.normal(size=3) * 0.025
                g.tambah([p - u, p + u, p + v * l * rng.uniform(0.7, 1.1)], [(0, 1, 2)], "AL_Jerami")
        k = pilih(t, 0, 24, 70)
        berkas((0.62, 0, 1.35), (1, 0, -0.1), k, 0.26, 0.28), berkas((-0.62, 0, 1.35), (-1, 0, -0.1), k, 0.26, 0.28)
        for a in np.linspace(0, TAU, 8, endpoint=False):
            berkas((0.13 * math.cos(a), 0.13 * math.sin(a), 0.74), (0.3 * math.cos(a), 0.3 * math.sin(a), -1), k // 3, 0.34, 0.16)
        for x in (-0.05, 0.05):
            g.bola((x, -0.122, 1.625), 0.016, "AL_Mata", 8, 6)
        g.pipa([(-0.05, -0.122, 1.545), (0, -0.130, 1.53), (0.05, -0.122, 1.545)], 0.006, "AL_Mata", 5)
        g.bubut([(0.145, 0), (0.155, 0.03), (0.145, 0.06)], "AL_Kain_Kotak", n, (0, 0, 1.42))
    objek("Orang_Sawah", g, akar)
