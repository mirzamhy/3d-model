"""kapal.py: lambung kapal dari tabel ujung dan kepenuhan, hidrostatika, serta perlengkapan geladak.

Sumbu: haluan +Y, lunas di z = 0, tengah kapal di y = 0. Kapal mengapung dengan menurunkan akar sebesar `sarat`.
"""
from bangunan import *

for n_, w_, k_, l_ in (
    ("KP_Bawah", "#a63a2b", 0.7, 0.0), ("KP_Garis_Air", "#2a2c2e", 0.6, 0.0), ("KP_Biru", "#1e4f8c", 0.45, 0.05), ("KP_Hitam", "#25282b", 0.5, 0.05), ("KP_Putih", "#f1f1ec", 0.45, 0.0),
    ("KP_Hijau_Dek", "#3f6f5c", 0.8, 0.0), ("KP_Merah_Dek", "#8d4236", 0.8, 0.0), ("KP_Abu", "#8b9398", 0.6, 0.15), ("KP_Abu_Tua", "#565d62", 0.6, 0.2), ("KP_Oranye", "#ee6a24", 0.45, 0.0),
    ("KP_Kuning", "#f0b92a", 0.5, 0.0), ("KP_Kaca", "#1c2f3d", 0.12, 0.25), ("KP_Perunggu", "#b88a3e", 0.3, 0.85), ("KP_Karet", "#1f2022", 0.9, 0.0), ("KP_Merah", "#c9302a", 0.5, 0.0),
    ("KP_Kayu", "#9a6a3c", 0.7, 0.0), ("KP_Kayu_Tua", "#6a4427", 0.75, 0.0), ("KP_Kayu_Dek", "#c39a63", 0.8, 0.0), ("KP_Tali", "#d2bd8e", 0.9, 0.0), ("KP_Hijau", "#1f8a5b", 0.5, 0.0), ("KP_Toska", "#2aa198", 0.5, 0.0), ("KP_Baja", "#a9b0b4", 0.4, 0.6)):
    bahan(n_, w_, k_, l_)
bahan("KP_Papan_Dek", "#b98a55", 0.8, tekstur="kayu", ubin=1.2)
bahan("KP_Papan_Lambung", "#8a5a33", 0.7, tekstur="kayu", ubin=1.6)
bahan("KP_Layar", "#f3ead6", 0.85, dua_sisi=True)
bahan("KP_Lampu", "#fff0c8", 0.4, pijar=2.0)
bahan("KP_Lampu_Merah", "#ff2a1c", 0.4, pijar=2.5)
bahan("KP_Lampu_Hijau", "#24e07a", 0.4, pijar=2.5)


class Lambung:
    """Lambung: haluan dan buritan = daftar (z, y); kepenuhan = daftar (z, uf, nf, ua, na, transom)."""

    def __init__(self, L, B, T, dek, haluan, buritan, penuh, rb=None, bentuk=None):
        self.L, self.B, self.T, self.rb, self.bentuk = L, B, T, rb, bentuk
        self.dek = dek if callable(dek) else (lambda y, d=dek: np.interp(y, *np.array(d, float).T))
        self.hal, self.bur, self.p = (np.array(x, float) for x in (haluan, buritan, penuh))

    def ujung(self, z):
        return np.interp(z, self.bur[:, 0], self.bur[:, 1]), np.interp(z, self.hal[:, 0], self.hal[:, 1])

    def tengah(self, z):
        z = np.asarray(z, float)
        if self.bentuk:
            return self.bentuk(z)
        r = self.rb
        q = np.clip(r - z, 0, r)
        return (self.B / 2 - r + np.sqrt(np.maximum(r * r - q * q, 0))) / (self.B / 2)

    def b(self, y, z):
        """Setengah lebar pada posisi memanjang y dan tinggi z."""
        y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float))
        ya, yf = self.ujung(z)
        u = np.clip((y - ya) / (yf - ya), 0, 1)
        uf, nf, ua, na, tr = (np.interp(z, self.p[:, 0], self.p[:, k]) for k in range(1, 6))
        f = 1 - np.clip((u - uf) / (1 - uf), 0, 1) ** nf
        a = tr + (1 - tr) * (1 - np.clip((ua - u) / ua, 0, 1) ** na)
        return self.B / 2 * self.tengah(z) * f * a

    def tepi(self, y):
        return self.b(y, self.dek(y))

    def baris(self, z_fungsi, u):
        """Titik (b, y, z) sepanjang satu garis air umum; z_fungsi(y) boleh berubah sepanjang kapal."""
        y = np.linspace(-self.L / 2, self.L / 2, len(u))
        for _ in range(6):
            z = z_fungsi(y)
            ya, yf = self.ujung(z)
            y = ya + u * (yf - ya)
        return np.c_[self.b(y, z), y, z]

    def pasang(self, g, t, pita, n=None, m=None, dek_mat="KP_Merah_Dek"):
        """Kulit lambung. pita = [(z atas, material)...]; pita terakhir berlaku sampai geladak."""
        n = n or pilih(t, 12, 26, 56)
        a = np.linspace(0, 1, n + 1)
        u = 0.5 - 0.5 * np.cos(math.pi * a)
        u = 0.55 * u + 0.45 * a
        batas = [0.0] + [z for z, _ in pita[:-1]]
        R, W = [], []
        rb = self.rb or batas[1] * 0.6
        lv = sorted({0.0, *[rb * f for f in pilih(t, (0.35, 1.0), (0.12, 0.45, 1.0), (0.05, 0.16, 0.34, 0.6, 1.0))], *[z for z in np.linspace(rb, batas[-1], m or pilih(t, 2, 4, 8))], *batas})
        lv = [z for z in lv if z <= batas[-1] + 1e-9]
        for z in lv:
            R.append(self.baris(lambda y, z=z: np.minimum(z, self.dek(y)), u))
        z0 = batas[-1]
        k = pilih(t, 1, 3, 6)
        for i in range(1, k + 1):
            R.append(self.baris(lambda y, f=i / k: z0 + (self.dek(y) - z0) * f, u))
        zc = [(lv + [z0 + 1e-3] * k)[i] for i in range(len(R))]
        for i in range(len(R) - 1):
            zm = lv[i] + 1e-6 if i < len(lv) else z0 + 1e-3
            zm = zm if i < len(lv) - 1 else z0 + 1e-3
            j = next((j for j, (z, _) in enumerate(pita[:-1]) if zm < z), len(pita) - 1)
            W.append(pita[j][1])
        R = np.array(R)
        M = np.repeat(np.array(W, object), n)
        K = R * [-1, 1, 1]
        g.kisi(R, M, balik=True).kisi(K, M)
        g.kisi(np.array([K[0], R[0]]), pita[0][1], balik=True)
        q = np.stack([K[:, 0], R[:, 0]], 1)
        g.kisi(q, np.array(W, object), balik=True)
        if dek_mat:
            g.kisi(np.array([K[-1], R[-1]]), dek_mat)
        self.R = R
        return self

    def tingkat(self, g, t, y0, y1, z0, z1, mat, dek_mat=None, n=None, belakang=True, tebal=0.0, m=1):
        """Dinding mengikuti tepi lambung dari y0 ke y1 (None = ujung), setinggi z0(y)..z1(y); untuk akil, kimbul, dan kubu-kubu."""
        n = n or pilih(t, 5, 10, 22)
        f0 = z0 if callable(z0) else (lambda y: np.full(np.shape(y), float(z0)))
        f1 = z1 if callable(z1) else (lambda y: np.full(np.shape(y), float(z1)))
        w = np.linspace(0, 1, n + 1)
        R = []
        for i in range(m + 1):
            y = np.linspace(-self.L / 2 if y0 is None else y0, self.L / 2 if y1 is None else y1, n + 1)
            for _ in range(6):
                z = f0(y) + (f1(y) - f0(y)) * i / m
                ya, yf = self.ujung(z)
                a, b = (ya if y0 is None else np.maximum(ya, y0)), (yf if y1 is None else np.minimum(yf, y1))
                ww = w if y1 is not None else 1 - (1 - w) ** 1.5
                y = a + ww * (b - a)
            R.append(np.c_[self.b(y, z), y, z])
        R = np.array(R)
        K = R * [-1, 1, 1]
        g.kisi(R, mat, balik=True).kisi(K, mat)
        if tebal:
            D = R.copy()
            D[..., 0] = np.maximum(D[..., 0] - tebal, 0)
            if y1 is None:
                D[:, -3:, 1] -= tebal * 2
            E = D * [-1, 1, 1]
            g.kisi(D, mat).kisi(E, mat, balik=True)
            g.kisi(np.array([D[-1], R[-1]]), mat).kisi(np.array([K[-1], E[-1]]), mat)
        if belakang and not tebal:
            q = np.stack([K[:, 0], R[:, 0]], 1)
            g.kisi(q, mat, balik=True)
            if y1 is not None:
                g.kisi(np.stack([K[:, -1], R[:, -1]], 1), mat)
        if dek_mat:
            g.kisi(np.array([K[-1], R[-1]]), dek_mat)
        return R

    def hidrostatika(self, T=None, KG=None, rho=1.025, n=600, m=160):
        """Volume, benaman (ton), titik apung, jari metasentrum, dan perkiraan periode oleng dan angguk."""
        T = T or self.T
        z = (np.arange(m) + 0.5) / m * T
        dz = T / m
        A_, S, Ix, Mz = np.zeros(m), np.zeros(m), 0, 0
        for i, zz in enumerate(z):
            ya, yf = self.ujung(zz)
            y = ya + (np.arange(n) + 0.5) / n * (yf - ya)
            b = self.b(y, zz)
            dy = (yf - ya) / n
            A_[i], S[i] = 2 * b.sum() * dy, 2 * (b * y).sum() * dy
        V = A_.sum() * dz
        KB, LCB = (A_ * z).sum() * dz / V, S.sum() * dz / V
        ya, yf = self.ujung(T)
        y = ya + (np.arange(n) + 0.5) / n * (yf - ya)
        b, dy = self.b(y, T), (yf - ya) / n
        Aw = 2 * b.sum() * dy
        LCF = 2 * (b * y).sum() * dy / Aw
        It, Il = 2 / 3 * (b ** 3).sum() * dy, 2 * (b * (y - LCF) ** 2).sum() * dy
        KG = KG or 0.62 * float(self.dek(0.0))
        GM, GML = KB + It / V - KG, KB + Il / V - KG
        k, kl = 0.38 * self.B, 0.25 * self.L
        g_ = 9.81
        o = dict(sarat=T, volume=V, benaman=V * rho, kb=KB, kg=KG, gm=GM, gm_memanjang=GML, luas_garis_air=Aw, lcb=LCB, cb=V / (self.L * self.B * T))
        o["periode_oleng"] = TAU * k * 1.08 / math.sqrt(g_ * max(GM, 0.05))
        o["periode_angguk"] = TAU * kl * 1.05 / math.sqrt(g_ * GML)
        o["periode_naik_turun"] = TAU * math.sqrt(V * 1.9 / (g_ * Aw))
        return {a: round(float(b), 4) for a, b in o.items()}


# ------------------------------------------------------------------ perlengkapan
def reling(g, t, titik, h=1.05, baris=3, jarak=1.6, mat="KP_Putih", r=0.022, tutup=False):
    """Reling kapal: tiang tegak dan beberapa pipa mendatar."""
    p = np.asarray(titik, float)
    if tutup:
        p = np.vstack([p, p[:1]])
    n = pilih(t, 3, 4, 6)
    for i in range(baris if t else 1):
        g.pipa(p + [0, 0, h * (i + 1) / baris if t else h], r * pilih(t, 1.6, 1.2, 1.0), mat, n)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    k = max(1, int(s[-1] / (jarak * pilih(t, 3.0, 1.5, 1.0))))
    q = np.linspace(0, s[-1], k + 1)
    Q = np.stack([np.interp(q, s, p[:, j]) for j in range(3)], 1)
    o = Geo().silinder((0, 0, 0), (0, 0, h), r * pilih(t, 1.4, 1.1, 1.0), mat, n, tutup=False)
    g.ulang(o, Q)
    return g


def deret_jendela(g, t, a, b, z, w, h, jarak, mat="KP_Kaca", bingkai_="KP_Putih", r=0.08, naik=0.05):
    """Deretan jendela bersudut bulat sepanjang garis mendatar a-b (dinding di kiri arah a ke b menghadap keluar kanan)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    d = (b - a) / L
    luar = np.array([d[1], -d[0]])
    n = max(1, int(L / jarak))
    o = Geo().lempeng(bulat(kotak2(w, h), min(r, w * 0.3, h * 0.3), pilih(t, 1, 2, 4)), 0, naik, mat)
    if t == DETAIL and bingkai_:
        q = bulat(kotak2(w + 0.10, h + 0.10), min(r, w * 0.3) + 0.03, 4)
        o.lempeng(q, 0, naik * 0.3, bingkai_)
    M = np.stack([[*d, 0], [0, 0, 1], [*luar, 0]], 1).astype(float)
    P = [np.r_[a + d * (L * (i + 0.5) / n), z + h / 2] for i in range(n)]
    g.ulang(o, P, M)
    return g


def baling_kapal(t, r=1.8, daun=4, mat="KP_Perunggu"):
    """Baling-baling; sumbu Y. Sudut daun berubah dari pangkal ke ujung (puntiran heliks)."""
    g = Geo()
    n = pilih(t, 6, 12, 24)
    g.bubut([(0, -0.35 * r), (0.10 * r, -0.30 * r), (0.17 * r, -0.1 * r), (0.18 * r, 0.16 * r), (0, 0.16 * r)], mat, n, sumbu=(0, 1, 0))
    k, m = pilih(t, 2, 5, 10), pilih(t, 2, 5, 10)
    P_ = 1.0 * 2 * r  # kisar
    for i in range(daun):
        S = []
        for j in range(k + 1):
            f = j / k
            rr = r * (0.15 + 0.85 * f)
            c = r * (0.34 + 0.75 * math.sin(math.pi * (0.10 + 0.80 * f)) ** 1.2) * (1 - 0.65 * f ** 6)
            ph = math.atan(P_ / (TAU * rr))
            q = np.linspace(-0.5, 0.5, m + 1) * c
            a = TAU * i / daun + q * math.cos(ph) / rr + 0.35 * f * f
            S.append(np.c_[rr * np.cos(a), q * math.sin(ph), rr * np.sin(a)])
        S = np.array(S)
        th = 0.035 * r
        g.kisi(S + [0, th / 2, 0], mat).kisi(S - [0, th / 2, 0], mat, balik=True)
        for e, bl in ((0, False), (-1, True)):
            g.kisi(np.array([S[:, e] - [0, th / 2, 0], S[:, e] + [0, th / 2, 0]]), mat, balik=bl)
        g.kisi(np.array([S[-1] - [0, th / 2, 0], S[-1] + [0, th / 2, 0]]), mat, balik=True)
    return g


def kemudi_kapal(induk, t, nama, c, tinggi, panjang, mat="KP_Bawah", tebal=0.35):
    """Daun kemudi berpenampang sayap; poros tegak di c (ujung atas daun)."""
    k = pilih(t, 3, 5, 9)
    s = np.linspace(0, 1, k + 1)
    y = 0.28 * panjang - s * panjang
    w = tebal * (1.4845 * np.sqrt(s) - 0.63 * s - 1.758 * s ** 2 + 1.4215 * s ** 3 - 0.5075 * s ** 4)
    q = np.vstack([np.c_[w, y], np.c_[-w[1:-1], y[1:-1]][::-1]])
    g = Geo().lempeng(q[::-1] if np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]) < 0 else q, -tinggi, 0, mat)
    g.silinder((0, 0, -0.1), (0, 0, 0.8), tebal * 0.45, "KP_Abu_Tua", pilih(t, 6, 10, 16))
    return objek(nama, g, induk, c, gerak="putar", sumbu="z", maks=35.0, fungsi="kemudi")


def radar(induk, t, nama, c, panjang=2.6):
    g = Geo().kotak((0, 0, 0.16), (panjang, 0.18, 0.22), "KP_Putih", pilih(t, 0, 0.03, 0.06), pilih(t, 1, 1, 3)).silinder((0, 0, 0), (0, 0, 0.1), 0.12, "KP_Abu", pilih(t, 6, 10, 16))
    return objek(nama, g, induk, c, gerak="putar", sumbu="z", rpm=24.0, fungsi="radar")


def bolder(g, t, c, s=1.0, mat="KP_Abu_Tua", ganda=True, arah=0):
    o = Geo()
    n = pilih(t, 6, 10, 18)
    if ganda:
        o.balok((-0.55 * s, -0.22 * s, 0), (0.55 * s, 0.22 * s, 0.06 * s), mat)
    for x in ((-0.32, 0.32) if ganda else (0,)):
        o.bubut([(0.15 * s, 0), (0.13 * s, 0.10 * s), (0.13 * s, 0.42 * s), (0.18 * s, 0.46 * s), (0.18 * s, 0.52 * s), (0, 0.54 * s)], mat, n, (x * s, 0, 0.04 * s))
    g.gabung(o, putar(0, 0, arah), c)
    return g


def derek_jangkar(g, t, c, s=1.0, mat="KP_Hijau"):
    """Mesin derek tambat: tromol, dudukan, motor."""
    o = Geo()
    n = pilih(t, 7, 12, 24)
    o.balok((-1.1 * s, -0.5 * s, 0), (1.1 * s, 0.5 * s, 0.12 * s), mat)
    for x in (-0.75, 0.0, 0.75):
        o.lempeng([(-0.4 * s, 0.1 * s), (0.4 * s, 0.1 * s), (0.18 * s, 0.85 * s), (-0.18 * s, 0.85 * s)], (x - 0.05) * s, (x + 0.05) * s, mat, "yz")
    o.bubut([(0.2 * s, -0.62 * s), (0.42 * s, -0.62 * s), (0.42 * s, -0.56 * s), (0.26 * s, -0.54 * s), (0.26 * s, -0.12 * s), (0.42 * s, -0.10 * s), (0.42 * s, -0.05 * s), (0.2 * s, -0.05 * s)], "KP_Tali", n, (0, 0, 0.6 * s), (1, 0, 0))
    o.bubut([(0.2 * s, 0.08 * s), (0.4 * s, 0.08 * s), (0.36 * s, 0.2 * s), (0.28 * s, 0.3 * s), (0.36 * s, 0.4 * s), (0.4 * s, 0.5 * s), (0.2 * s, 0.5 * s)], "KP_Abu_Tua", n, (0, 0, 0.6 * s), (1, 0, 0))
    o.balok((0.82 * s, -0.25 * s, 0.35 * s), (1.35 * s, 0.25 * s, 0.85 * s), mat, 0.03 * s if t else 0)
    return g.gabung(o, geser=c)


def pelampung(g, t, c, arah=(1, 0, 0), r=0.36):
    """Ban penolong oranye dengan pita putih."""
    n = pilih(t, 8, 14, 28)
    v = np.linspace(0, TAU, pilih(t, 4, 6, 10), endpoint=False)
    o = Geo().bubut([(r - 0.08 + 0.08 * math.cos(a), 0.08 * math.sin(a)) for a in [*v, v[0]]], "KP_Oranye", n)
    if t:
        for i in range(4):
            a = TAU * i / 4 + 0.4
            o.kotak(((r - 0.08) * math.cos(a), (r - 0.08) * math.sin(a), 0), (0.175, 0.10, 0.175), "KP_Putih", 0.03, R=(0, 0, math.degrees(a)))
    return g.gabung(o, rangka(np.asarray(arah, float)).T, c)


def sekoci(t, L=7.5, mat="KP_Oranye"):
    """Sekoci tertutup."""
    g = Geo()
    k, m = pilih(t, 4, 8, 16), pilih(t, 6, 10, 20)
    S = []
    for i in range(k + 1):
        f = -1 + 2 * i / k
        w = 1.25 * (1 - abs(f) ** 2.6) ** 0.55 + 0.02
        h0, h1 = 1.05 * (1 - 0.55 * abs(f) ** 3), 1.35 * (1 - abs(f) ** 3.2) ** 0.6 + 0.05
        a = np.linspace(0, TAU, m, endpoint=False)
        z = np.where(np.sin(a) > 0, np.sin(a) * h1, np.sin(a) * h0)
        S.append(np.c_[w * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.75, np.full(m, f * L / 2), 1.1 + z])
    S = np.array(S)
    g.kisi(S, mat, tutup_v=True, balik=False)
    g.tambah(S[0], [tuple(range(m))], mat).tambah(S[-1], [tuple(range(m))[::-1]], mat)
    if t:
        for s in (-1, 1):
            g.balok((s * 1.24 - 0.04, -L * 0.36, 1.02), (s * 1.24 + 0.04, L * 0.36, 1.16), "KP_Putih")
            deret_jendela(g, t, (s * 1.02, -1.8 * s), (s * 1.02, 1.8 * s), 1.75, 0.34, 0.24, 0.9, naik=0.10)
        g.kotak((0, -L * 0.30, 2.35), (1.1, 1.0, 0.55), mat, 0.15, 3)
    return g


def jangkar(g, t, c, s=1.0, sisi=1):
    """Jangkar tanpa galah menempel di ulup."""
    x, y, z = c
    g.silinder((x, y, z + 0.9 * s), (x + sisi * 0.05, y, z - 0.6 * s), 0.13 * s, "KP_Hitam", pilih(t, 5, 8, 12))
    g.kotak((x + sisi * 0.08, y, z - 0.7 * s), (0.35 * s, 1.5 * s, 0.35 * s), "KP_Hitam", 0.05 * s if t else 0)
    for d in (-1, 1):
        g.kotak((x + sisi * 0.10, y + d * 0.62 * s, z - 0.25 * s), (0.16 * s, 0.30 * s, 1.0 * s), "KP_Hitam", 0.03 * s if t else 0, R=(d * 10, 0, 0))
    return g


def peti_kapal(t, L=12.192, mat="PK_0"):
    """Kontainer untuk tumpukan: dinding bergelombang hanya di tingkat detail. Memanjang Y, dasar di z = 0."""
    W, H = 2.438, 2.591
    g = Geo()
    if t < DETAIL:
        g.balok((-W / 2, -L / 2, 0), (W / 2, L / 2, H), mat)
        if t:
            g.balok((-W / 2 - 0.004, -L / 2 - 0.02, 0.05), (W / 2 + 0.004, -L / 2 + 0.1, H - 0.05), mat)
        return g
    d, b = 0.045, 0.14
    n = int(round((L - 2 * b) / 0.62))
    y = [-L / 2 + b]
    x = [0]
    p = (L - 2 * b) / n
    for i in range(n):
        y += [y[0] + p * (i + 0.25), y[0] + p * (i + 0.42), y[0] + p * (i + 0.75), y[0] + p * (i + 0.92)] if False else [-L / 2 + b + p * (i + 0.2), -L / 2 + b + p * (i + 0.35), -L / 2 + b + p * (i + 0.7), -L / 2 + b + p * (i + 0.85)]
        x += [0, d, d, 0]
    y.append(L / 2 - b)
    x.append(0)
    y, x = np.array(y), np.array(x)
    for s in (-1, 1):
        S = np.array([np.c_[np.full(len(y), s * (W / 2 - 0.01)) - s * x, y, np.full(len(y), z)] for z in (0.16, H - 0.11)])
        g.kisi(S, mat, balik=s > 0)
        g.balok((s * W / 2 - 0.05, -L / 2, 0), (s * W / 2 + 0.05, L / 2, 0.16), mat).balok((s * W / 2 - 0.05, -L / 2, H - 0.11), (s * W / 2 + 0.05, L / 2, H), mat) if False else g.balok((min(s * W / 2, s * (W / 2 - 0.1)), -L / 2, 0), (max(s * W / 2, s * (W / 2 - 0.1)), L / 2, 0.16), mat).balok((min(s * W / 2, s * (W / 2 - 0.1)), -L / 2, H - 0.11), (max(s * W / 2, s * (W / 2 - 0.1)), L / 2, H), mat)
        for e in (-1, 1):
            g.balok((min(s * W / 2, s * (W / 2 - 0.12)), min(e * L / 2, e * (L / 2 - b)), 0), (max(s * W / 2, s * (W / 2 - 0.12)), max(e * L / 2, e * (L / 2 - b)), H), mat)
    g.tambah([(-W / 2 + 0.1, -L / 2, H - 0.03), (W / 2 - 0.1, -L / 2, H - 0.03), (W / 2 - 0.1, L / 2, H - 0.03), (-W / 2 + 0.1, L / 2, H - 0.03)], [(0, 1, 2, 3)], mat)
    for e in (-1, 1):
        ye = e * (L / 2 - 0.05)
        g.balok((-W / 2 + 0.1, min(ye, ye - e * 0.02), 0.05), (W / 2 - 0.1, max(ye, ye - e * 0.02), H - 0.05), mat).balok((-W / 2 + 0.1, min(e * L / 2, ye), H - 0.14), (W / 2 - 0.1, max(e * L / 2, ye), H), mat).balok((-W / 2 + 0.1, min(e * L / 2, ye), 0), (W / 2 - 0.1, max(e * L / 2, ye), 0.14), mat)
    for x in (-0.85, -0.35, 0.35, 0.85):  # batang kunci pintu
        g.batang((x, -L / 2 + 0.02, 0.1), (x, -L / 2 + 0.02, H - 0.1), 0.045, 0.045, "KP_Baja")
    return g


for i, w in enumerate(("#b5362b", "#1f5fa8", "#2f8a57", "#e0862a", "#8b9196", "#d9d8d2", "#6b2f5c", "#17786f")):
    bahan(f"PK_{i}", w, 0.6, 0.1)


def tumpukan(g, t, kolom, benih=1, L=12.192, warna=8):
    """Tumpukan kontainer: kolom = [(x, y, z dasar, jumlah tingkat)]. Kontainer tertutup penuh tidak dibuat detail."""
    rng = np.random.default_rng(benih)
    P = [[] for _ in range(warna)]
    for x, y, z, k in kolom:
        for i in range(k):
            P[rng.integers(warna)].append((x, y, z + 2.61 * i))
    for i, q in enumerate(P):
        if q:
            g.ulang(peti_kapal(t, L, f"PK_{i}"), q)
    return g
