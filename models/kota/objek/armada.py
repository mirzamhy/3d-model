"""armada.py: kapal kontainer, feri RoRo, kapal tunda, perahu nelayan, pinisi. Haluan +Y, lunas di z = 0."""
from kapal import *


def akar_kapal(nama, h, KG=None, **k):
    d = h.hidrostatika(KG=KG)
    return simpul(nama, jenis="kapal", panjang=h.L, lebar=h.B, **d, **k)


def cerobong(g, t, c, s, h, mat="KP_Biru", pita="KP_Kuning"):
    """Cerobong bersudut bulat dengan pita warna dan pipa gas buang."""
    x, y, z = c
    q = bulat(kotak2(s[0], s[1], x, y), min(s) * 0.32, pilih(t, 1, 4, 8))
    for a, b, m in ((0, 0.45, mat), (0.45, 0.72, pita), (0.72, 1.0, mat)):
        g.lempeng(q, z + h * a, z + h * b, m)
    if t:
        for i in range(3):
            xx = x + (i - 1) * s[0] * 0.24
            g.silinder((xx, y - s[1] * 0.1, z + h), (xx, y - s[1] * 0.2, z + h + 0.9), min(s) * 0.09, "KP_Hitam", pilih(t, 0, 8, 14))


def anjungan(g, t, x0, y0, x1, y1, z, h, mat="KP_Putih", kaca=1.15, ambang=1.05, miring=0.18):
    """Anjungan dengan kaca keliling; dinding depan condong ke luar di atas."""
    g.balok((x0, y0, z), (x1, y1, z + ambang), mat).balok((x0, y0, z + ambang + kaca), (x1, y1, z + h), mat)
    q, q2 = persegi(x0 + 0.06, y0 + 0.06, x1 - 0.06, y1 - 0.06), persegi(x0 - 0.02, y0, x1 + 0.02, y1 + miring)
    P = np.array([np.c_[q, np.full(4, z + ambang)], np.c_[q2, np.full(4, z + ambang + kaca)]])
    g.kisi(P, "KP_Kaca", tutup_v=True, balik=True)
    if t:
        for i in range(4):
            a, b = P[0][i], P[0][(i + 1) % 4]
            c, d = P[1][i], P[1][(i + 1) % 4]
            n = max(2, int(np.linalg.norm(b - a) / 1.3))
            for k in range(n + 1):
                f = k / n
                g.batang(a + (b - a) * f, c + (d - c) * f, 0.09, 0.09, mat)
    g.balok((x0 - 0.35, y0 - 0.2, z + h), (x1 + 0.35, y1 + 0.55, z + h + 0.14), mat)


def tiang_radar(akar, g, t, c, h, awalan="", mat="KP_Putih"):
    x, y, z = c
    g.silinder((x, y, z), (x, y, z + h), 0.18, mat, pilih(t, 5, 8, 14), 0.10)
    g.balok((x - 1.3, y - 0.05, z + h * 0.62), (x + 1.3, y + 0.05, z + h * 0.62 + 0.1), mat).balok((x - 0.5, y + 0.0, z + h * 0.42), (x + 0.5, y + 1.1, z + h * 0.42 + 0.08), mat)
    if t:
        for d in (-1.2, 1.2):
            g.silinder((x + d, y, z + h * 0.62), (x + d, y, z + h * 0.62 + 1.3), 0.025, mat, 5)
        g.bola((x, y, z + h + 0.12), 0.14, "KP_Lampu", 10, 6)
        g.bola((x - 0.85, y - 0.6, z + 0.55), 0.42, mat, pilih(t, 0, 10, 18), pilih(t, 0, 6, 10)).silinder((x - 0.85, y - 0.6, z), (x - 0.85, y - 0.6, z + 0.3), 0.12, mat, 8)
    radar(akar, t, "Radar" + awalan, (x, y + 0.75, z + h * 0.42 + 0.08), 2.4)


def lampu_navigasi(g, t, x, y, z):
    """Lampu lambung: merah di kiri (-X), hijau di kanan (+X)."""
    if t:
        for s, m in ((-1, "KP_Lampu_Merah"), (1, "KP_Lampu_Hijau")):
            g.balok((s * x - 0.12, y - 0.35, z), (s * x + 0.12, y + 0.35, z + 0.4), "KP_Hitam").kotak((s * (x + 0.14), y + 0.05, z + 0.2), (0.10, 0.3, 0.22), m)


# ------------------------------------------------------------------ kapal kontainer
def kapal_kontainer(t):
    L, B, T, D = 118.0, 20.4, 7.0, 10.4
    h = Lambung(L, B, T, lambda y: D + 0.9 * np.clip((np.abs(y) - 38) / 21, 0, 1) ** 2,
                haluan=[(0, 51.0), (1.0, 52.6), (3.2, 53.0), (5.0, 52.4), (7.0, 53.2), (10.4, 56.0), (14.5, 59.0)],
                buritan=[(0, -47.5), (2.2, -49.5), (4.6, -51.5), (6.2, -55.0), (7.0, -57.6), (8.0, -58.6), (14.5, -59.0)],
                penuh=[(0, 0.56, 1.7, 0.42, 1.9, 0.02), (3.5, 0.62, 1.8, 0.38, 2.0, 0.05), (7.0, 0.68, 2.0, 0.28, 2.4, 0.42), (10.4, 0.76, 2.5, 0.20, 2.6, 0.82), (14.5, 0.80, 2.8, 0.16, 2.6, 0.90)], rb=1.9)
    akar = akar_kapal("Kapal_Kontainer", h, KG=8.3, daya_dorong="baling tunggal")
    g = Geo()
    h.pasang(g, t, [(6.4, "KP_Bawah"), (7.3, "KP_Garis_Air"), (99, "KP_Biru")])
    n = pilih(t, 6, 12, 22)
    g.bola((0, 52.2, 2.55), (1.45, 4.6, 2.0), "KP_Bawah", n, pilih(t, 4, 7, 12))  # haluan gembung
    zf = lambda y: h.dek(y) + 2.6
    h.tingkat(g, t, 43.5, None, h.dek, zf, "KP_Biru", "KP_Merah_Dek", m=pilih(t, 1, 2, 3))  # akil
    h.tingkat(g, t, 47.0, None, zf, lambda y: zf(y) + 1.15, "KP_Biru", tebal=0.12)
    if t:
        for s, a in ((1, "yz"), (-1, "-yz")):
            y = 34.0
            g.tulisan("NUSANTARA LINE", (s * (h.b(0, 9.0) + 0.02), -2.0, 8.95), 1.75, "KP_Putih", 0.03, a, 0.02)
            g.tulisan("KM KOTA MANDIRI", (s * float(h.b(45.0, 12.0) + 0.05), 45.0 + 2.2, 11.9), 0.75, "KP_Putih", 0.35, a, 0.01) if False else None
            jangkar(g, t, (s * float(h.b(48.5, 9.4) + 0.10), 48.5, 9.4), 1.0, s)
            for i in range(pilih(t, 0, 5, 9)):  # tanda sarat
                g.balok((min(s * (B / 2), s * (B / 2 + 0.015)), 24.0, 4.2 + 0.4 * i), (max(s * (B / 2), s * (B / 2 + 0.015)), 24.0 + (0.5 if i % 2 else 0.8), 4.32 + 0.4 * i), "KP_Putih")
    objek("Lambung", g, akar)
    # geladak: palka, reling, jalan samping
    g = Geo()
    zt = D + 1.35
    ys = [36.0 - 13.55 * i for i in range(5)]
    for y in ys:
        w = float(min(h.tepi(y + 6.2), h.tepi(y - 6.2))) - 1.0
        g.balok((-w, y - 6.35, D - 0.05), (w, y + 6.35, zt - 0.25), "KP_Abu").balok((-w - 0.15, y - 6.45, zt - 0.25), (w + 0.15, y + 6.45, zt), "KP_Merah_Dek", 0.05 if t == DETAIL else 0)
        for s in (-1, 1):  # tiang penyangga pengikat (lashing bridge)
            for yy in (y - 6.62,):
                for x in np.linspace(-w, w, pilih(t, 3, 5, 9)) if s > 0 else ():
                    g.balok((x - 0.11, yy - 0.12, D), (x + 0.11, yy + 0.12, zt + 3.0), "KP_Abu")
        g.balok((-w, y - 6.80, zt + 2.65), (w, y - 6.44, zt + 2.78), "KP_Abu")
        if t == DETAIL:
            reling(g, t, [(-w, y - 6.78, zt + 2.78), (w, y - 6.78, zt + 2.78)], 1.0, 2, 2.2, "KP_Kuning")
    # reling samping
    yy = np.linspace(-31, 43, pilih(t, 6, 14, 30))
    for s in (-1, 1):
        reling(g, t, np.c_[s * (h.tepi(yy) - 0.12), yy, h.dek(yy)], 1.05, 3, 1.8)
    # rumah geladak di buritan
    zb = D
    z = zb
    y0, y1 = -46.5, -35.0
    W = 8.6
    g.balok((-W, y0, z), (W, y1, z + 2.7), "KP_Putih")
    z += 2.7
    for i in range(4):
        w, a, b = W - 0.6 - 0.35 * i, y0 + 1.2 + 0.5 * i, y1 - 0.2
        g.balok((-w - 0.9, a - 0.8, z - 0.10), (w + 0.9, b + 0.2, z + 0.06), "KP_Putih").balok((-w, a, z), (w, b, z + 2.7), "KP_Putih")
        deret_jendela(g, t, (w - 0.5, b), (-w + 0.5, b), z + 1.15, 0.62, 0.62, 1.9)
        for s in (-1, 1):
            deret_jendela(g, t, (s * w, a + 0.8 if s > 0 else b - 0.8), (s * w, b - 0.8 if s > 0 else a + 0.8), z + 1.15, 0.62, 0.62, 2.2)
        if t:
            for s in (-1, 1):
                reling(g, t, [(s * (w + 0.85), b + 0.1, z + 0.06), (s * (w + 0.85), a - 0.75, z + 0.06), (0, a - 0.75, z + 0.06)], 1.0, 3, 1.8)
        z += 2.7
    anjungan(g, t, -6.6, y0 + 4.2, 6.6, y1 + 0.3, z, 2.75)
    for s in (-1, 1):  # sayap anjungan
        g.balok((min(s * 6.6, s * 10.3), y1 - 2.2, z - 0.1), (max(s * 6.6, s * 10.3), y1 + 0.2, z + 0.06), "KP_Putih")
        g.balok((s * 10.24 - 0.05, y1 - 2.2, z), (s * 10.24 + 0.05, y1 + 0.2, z + 1.1), "KP_Putih").balok((min(s * 6.6, s * 10.3), y1 + 0.1, z), (max(s * 6.6, s * 10.3), y1 + 0.2, z + 1.1), "KP_Putih")
    lampu_navigasi(g, t, 10.2, y1 - 0.9, z + 1.1)
    zt2 = z + 2.89
    if t:
        reling(g, t, [(-6.8, y1 + 0.6, zt2), (6.8, y1 + 0.6, zt2), (6.8, y0 + 4.2, zt2), (-6.8, y0 + 4.2, zt2)], 1.0, 3, 2.0, tutup=True)
    tiang_radar(akar, g, t, (0, y1 - 3.0, zt2), 6.0)
    cerobong(g, t, (0, y0 + 2.0, zb + 2.7), (3.6, 3.0), 12.6)
    # sekoci terjun bebas di buritan
    if t:
        o = sekoci(t, 7.0)
        g.gabung(o, putar(-32, 0, 0), (3.6, -50.6, zb + 3.6))
        for x in (2.7, 4.5):
            g.batang((x, -47.0, zb + 5.4), (x, -54.4, zb + 0.8), 0.18, 0.28, "KP_Putih").batang((x, -47.6, zb), (x, -47.6, zb + 5.0), 0.2, 0.2, "KP_Putih").batang((x, -53.4, zb), (x, -53.4, zb + 1.4), 0.2, 0.2, "KP_Putih")
        for s in (-1, 1):
            pelampung(g, t, (s * 8.64, -40.5, zb + 1.5), (s, 0, 0))
        reling(g, t, [(s_ * (float(h.tepi(yy_)) - 0.12), yy_, float(h.dek(yy_))) for s_, yy_ in [(1, -47), (1, -52), (1, -57), (-1, -57), (-1, -52), (-1, -47)]], 1.05, 3, 1.8)
    # perlengkapan tambat
    zq = float(zf(48.0))
    derek_jangkar(g, t, (-2.3, 47.2, zq), 1.0), derek_jangkar(g, t, (2.3, 47.2, zq), 1.0)
    derek_jangkar(g, t, (-4.6, -53.5, float(h.dek(-53.5))), 1.0)
    for s in (-1, 1):
        bolder(g, t, (s * 4.2, 50.0, float(zf(50.0))), 1.3), bolder(g, t, (s * 7.2, -55.2, float(h.dek(-55.2))), 1.3)
        if t:
            for y in (-28, 0, 28):
                bolder(g, t, (s * (float(h.tepi(y)) - 0.65), y, D), 1.0, arah=90)
    g.silinder((0, 51.5, float(zf(51.5))), (0, 51.5, float(zf(51.5)) + 7.5), 0.22, "KP_Putih", pilih(t, 5, 8, 14), 0.12)
    if t:
        g.balok((-0.9, 51.45, float(zf(51.5)) + 5.6), (0.9, 51.55, float(zf(51.5)) + 5.7), "KP_Putih").bola((0, 51.75, float(zf(51.5)) + 6.8), 0.16, "KP_Lampu", 8, 6)
        reling(g, t, [(-float(h.tepi(43.7)) + 0.2, 43.7, float(zf(43.7))), (float(h.tepi(43.7)) - 0.2, 43.7, float(zf(43.7)))], 1.05, 3, 1.8)
    objek("Bangunan_Atas", g, akar)
    # muatan
    g = Geo()
    kol = []
    tinggi = (3, 4, 4, 4, 3)
    rng = np.random.default_rng(12)
    for y, k in zip(ys, tinggi):
        w = float(min(h.tepi(y + 6.2), h.tepi(y - 6.2))) - 0.9
        m = int(2 * w / 2.52)
        for i in range(m):
            x = (i - (m - 1) / 2) * 2.50
            kol.append((x, y, zt, max(1, k - (1 if rng.random() < 0.28 else 0) - (1 if rng.random() < 0.10 else 0))))
    tumpukan(g, t, kol, 3)
    objek("Muatan", g, akar, fungsi="kontainer")
    b = baling_kapal(t, 2.1, 4)
    b.silinder((0, 0, 0), (0, 3.2, 0), 0.36, "KP_Bawah", pilih(t, 6, 10, 18))
    objek("Baling", b, akar, (0, -50.9, 2.75), gerak="putar", sumbu="y", rpm=110.0, fungsi="baling")
    kemudi_kapal(akar, t, "Kemudi", (0, -54.3, 5.9), 4.9, 3.6)


# ------------------------------------------------------------------ feri
def kapal_feri(t):
    L, B, T, D = 86.0, 15.6, 3.9, 5.6
    h = Lambung(L, B, T, lambda y: D + 0.0 * np.abs(y),
                haluan=[(0, 35.5), (1.5, 37.0), (3.9, 38.6), (5.6, 40.6), (12.0, 42.6)],
                buritan=[(0, -31.0), (1.4, -34.0), (2.9, -40.5), (3.4, -42.4), (12.0, -43.0)],
                penuh=[(0, 0.52, 1.7, 0.40, 1.8, 0.05), (2.0, 0.60, 1.9, 0.34, 2.0, 0.30), (3.9, 0.70, 2.2, 0.22, 2.6, 0.80), (5.6, 0.78, 2.8, 0.10, 3.0, 0.98), (12.0, 0.88, 3.6, 0.05, 3.0, 1.0)], rb=1.3)
    akar = akar_kapal("Kapal_Feri", h, KG=5.7, daya_dorong="baling ganda")
    g = Geo()
    h.pasang(g, t, [(3.55, "KP_Bawah"), (4.15, "KP_Garis_Air"), (99, "KP_Biru")], dek_mat="KP_Abu_Tua")
    objek("Lambung", g, akar)
    g = Geo()
    z1 = D + 5.0  # dek penumpang pertama
    ya, yb = -42.0, 33.0
    # dinding dek kendaraan: putih dengan garis biru, terbuka di buritan dan haluan
    m = pilih(t, 6, 14, 30)
    yy = np.linspace(ya, yb, m)
    X = np.minimum(h.b(yy, D), h.b(yy, D + 5.0))
    X = np.where(yy < 26, B / 2, X)
    for s in (-1, 1):
        for z0, z2, w in ((D, D + 0.9, "KP_Biru"), (D + 0.9, D + 1.5, "KP_Toska"), (D + 1.5, z1, "KP_Putih")):
            S = np.array([np.c_[s * X, yy, np.full(m, z)] for z in (z0, z2)])
            g.kisi(S, w, balik=s > 0)
            g.kisi(S - [s * 0.16, 0, 0], "KP_Putih", balik=s < 0)
        if t:
            q = np.arange(-36, 24, pilih(t, 9, 6, 4))
            o = Geo().lempeng(bulat(kotak2(1.5, 1.0), 0.25, pilih(t, 1, 3, 5)), 0, 0.02, "KP_Kaca")
            M = np.array([[0, 0, s], [s, 0, 0], [0, 1.0, 0]], float)
            g.ulang(o, [(s * B / 2, y, D + 3.2) for y in q], M)
            g.tulisan("KMP. BAHARI KOTA", (s * (B / 2 + 0.02), 24.5, D + 2.55), 0.95, "KP_Biru", 0.03, "yz" if s > 0 else "-yz", 0.01, 9.0) if False else None
    # bibir ujung dinding
    for s in (-1, 1):
        for y, x in ((ya, X[0]), (yb, X[-1])):
            g.balok((min(s * x, s * (x - 0.16)), y - 0.05, D), (max(s * x, s * (x - 0.16)), y + 0.05, z1), "KP_Putih")
    # langit-langit dan lampu dek kendaraan
    g.balok((-B / 2 + 0.05, ya, z1 - 0.18), (B / 2 - 0.05, 26.0, z1), "KP_Putih")
    P = np.array([[(-x, y, z1) for x, y in zip(X, yy)], [(x, y, z1) for x, y in zip(X, yy)]])
    g.kisi(P, "KP_Hijau_Dek").kisi(P - [0, 0, 0.18], "KP_Putih", balik=True)
    if t:
        for y in np.arange(-38, 26, pilih(t, 0, 10, 6)):
            for x in (-4.5, 0, 4.5):
                g.balok((x - 0.12, y - 0.9, z1 - 0.26), (x + 0.12, y + 0.9, z1 - 0.18), "KP_Lampu")
        for x in (-3.9, 0.0, 3.9):  # garis lajur
            g.balok((x - 0.08, -40, D + 0.005), (x + 0.08, 32, D + 0.012), "KP_Kuning")
    # dua dek penumpang
    z = z1
    for i, (a, b, w) in enumerate(((-37.0, 27.5, 7.2), (-33.0, 22.0, 6.7))):
        q = bulat(persegi(-w, a, w, b), [0.6, 0.6, 2.6, 2.6], pilih(t, 1, 3, 7))
        g.lempeng(q, z, z + 2.75, "KP_Putih")
        q2 = bulat(persegi(-w - 0.55, a - 2.6, w + 0.55, b + 1.0), [0.4, 0.4, 2.9, 2.9], pilih(t, 1, 3, 7))
        g.lempeng(q2, z + 2.75, z + 2.92, "KP_Putih", mat_sisi="KP_Biru")
        for s in (-1, 1):
            deret_jendela(g, t, (s * w, (a + 1.5) if s > 0 else (b - 3.2)), (s * w, (b - 3.2) if s > 0 else (a + 1.5)), z + 1.05, 1.15, 0.95, 1.75)
        deret_jendela(g, t, (w - 2.7, b), (-w + 2.7, b), z + 1.05, 1.15, 0.95, 1.7)
        if t:
            g.balok((-w - 0.02, a + 0.6, z + 0.45), (w + 0.02, b - 2.8, z + 0.62), "KP_Toska")
            reling(g, t, [(-w - 0.45, b - 1.5, z + 0.02), (-w - 0.45, a - 2.4, z + 0.02), (w + 0.45, a - 2.4, z + 0.02), (w + 0.45, b - 1.5, z + 0.02)], 1.05, 3, 1.7)
            for s in (-1, 1):
                for y in np.arange(a, b - 3, pilih(t, 0, 12, 6.0)):
                    g.balok((s * (w + 0.42) - 0.05, y - 0.05, z), (s * (w + 0.42) + 0.05, y + 0.05, z + 2.75), "KP_Putih")
        z += 2.92
    if t:
        reling(g, t, [(-7.0, 22.2, z), (-7.0, -35.2, z), (7.0, -35.2, z), (7.0, 22.2, z)], 1.05, 3, 1.7, tutup=True)
        # bangku dek terbuka
        for y in np.arange(-31, -8, 2.4):
            for s in (-1, 1):
                g.balok((s * 3.6 - 1.6, y - 0.22, z + 0.38), (s * 3.6 + 1.6, y + 0.22, z + 0.44), "KP_Oranye").balok((s * 3.6 - 1.6, y - 0.26, z + 0.44), (s * 3.6 + 1.6, y - 0.20, z + 0.85), "KP_Oranye")
    # anjungan
    g.lempeng(bulat(persegi(-5.2, 9.0, 5.2, 19.0), [0.4, 0.4, 1.8, 1.8], pilih(t, 1, 3, 6)), z, z + 0.4, "KP_Putih")
    anjungan(g, t, -5.0, 10.0, 5.0, 18.2, z + 0.4, 2.75)
    lampu_navigasi(g, t, 5.2, 15.0, z + 1.1)
    tiang_radar(akar, g, t, (0, 12.0, z + 3.3), 5.2)
    for s in (-1, 1):
        cerobong(g, t, (s * 4.6, -16.0, z), (2.0, 3.2), 5.4, "KP_Biru", "KP_Toska")
        # sekoci dan dewi-dewi
        for y in (-24.0, -5.5, 2.5) if t else (-24.0, 0.0):
            o = sekoci(min(t, 1) if t < 2 else 2, 6.0)
            g.gabung(o, geser=(s * 7.9, y, z1 + 4.0), skala=0.82)
            if t:
                for d in (-2.0, 2.0):
                    g.pipa([(s * 7.1, y + d, z - 0.02), (s * 7.2, y + d, z + 1.5), (s * 8.0, y + d, z + 1.75), (s * 8.5, y + d, z + 1.35)], 0.11, "KP_Putih", pilih(t, 0, 5, 8)).silinder((s * 8.2, y + d, z + 1.6), (s * 7.95, y + d, z1 + 5.8), 0.02, "KP_Abu_Tua", 4)
        if t:
            pelampung(g, t, (s * 7.24, 8.0, z1 + 1.4), (s, 0, 0)), pelampung(g, t, (s * 7.24, -14.0, z1 + 1.4), (s, 0, 0))
            bolder(g, t, (s * 5.4, 34.5, D), 1.1, arah=90), bolder(g, t, (s * 6.6, -41.0, D), 1.1, arah=90)
    # kubu-kubu haluan
    for z0, z2, w in ((D, D + 0.9, "KP_Biru"), (D + 0.9, D + 1.5, "KP_Toska"), (D + 1.5, D + 4.6, "KP_Putih")):
        h.tingkat(g, t, 32.9, 39.75, z0, z2, w, tebal=0.12, belakang=False)
    if t:
        for s, a in ((1, "yz"), (-1, "-yz")):
            g.tulisan("KMP. BAHARI KOTA", (s * (B / 2 + 0.01), 12.0, D + 2.08), 0.78, "KP_Biru", 0.03, a, 0.012)
        deret_jendela(g, t, (0, 0), (0.1, 0), 0, 0.01, 0.01, 9) if False else None
    objek("Bangunan_Atas", g, akar)
    # pintu rampa buritan dan haluan (engsel di bibir geladak); posisi asal: tertutup tegak
    for nama, y, s, lebar, pj in (("Rampa_Buritan", -42.6, -1, 11.0, 8.6), ("Rampa_Haluan", 39.4, 1, 5.6, 7.2)):
        r = Geo()
        r.balok((-lebar / 2, -0.14, 0.0), (lebar / 2, 0.14, pj * 0.82), "KP_Biru" if s < 0 else "KP_Putih", 0.03 if t else 0)
        r.lempeng([(-lebar / 2, pj * 0.82), (lebar / 2, pj * 0.82), (lebar / 2 - 0.4, pj), (-lebar / 2 + 0.4, pj)], -0.08, 0.08, "KP_Kuning", "xz")
        if t:
            for i in range(pilih(t, 0, 8, 16)):  # rusuk antiselip di sisi dalam
                zz = 0.4 + (pj * 0.82 - 0.7) * i / (pilih(t, 0, 8, 16) - 1)
                r.balok((-lebar / 2 + 0.2, min(-s * 0.14, -s * 0.18), zz - 0.04), (lebar / 2 - 0.2, max(-s * 0.14, -s * 0.18), zz + 0.04), "KP_Abu_Tua")
        objek(nama, r, akar, (0, y, D + 0.12), gerak="putar", sumbu="x", maks=(97.0 if s < 0 else -97.0), fungsi="rampa", panjang=pj)
    for i, s in enumerate((-1, 1)):
        b = baling_kapal(t, 1.25, 4)
        b.silinder((0, 0, 0), (0, 4.5, 0), 0.18, "KP_Baja", pilih(t, 6, 8, 14))
        objek(f"Baling_{'LR'[i]}", b, akar, (s * 3.3, -36.8, 1.55), gerak="putar", sumbu="y", rpm=220.0 * s, fungsi="baling")
        kemudi_kapal(akar, t, f"Kemudi_{'LR'[i]}", (s * 3.3, -39.3, 3.0), 2.7, 1.9, tebal=0.2)


# ------------------------------------------------------------------ kapal tunda
def kapal_tunda(t):
    L, B, T = 28.0, 10.4, 4.2
    dek = [(-14, 5.35), (-4, 5.25), (6, 5.7), (14, 7.1)]
    h = Lambung(L, B, T, dek,
                haluan=[(0, 8.5), (1.2, 10.6), (4.2, 12.6), (5.5, 13.3), (8.5, 14.0)],
                buritan=[(0, -1.5), (1.0, -4.4), (2.3, -7.4), (2.95, -10.4), (3.5, -12.6), (4.2, -13.5), (8.5, -14.0)],
                penuh=[(0, 0.42, 1.8, 0.45, 1.9, 0.10), (2.0, 0.48, 2.0, 0.36, 2.1, 0.50), (3.0, 0.52, 2.2, 0.30, 2.3, 0.74), (4.2, 0.55, 2.5, 0.22, 2.6, 0.80), (7.0, 0.62, 3.0, 0.16, 3.0, 0.88), (8.5, 0.64, 3.2, 0.16, 3.0, 0.90)], rb=1.9)
    akar = akar_kapal("Kapal_Tunda", h, KG=3.6, daya_tarik="50 ton")
    g = Geo()
    h.pasang(g, t, [(3.9, "KP_Bawah"), (4.4, "KP_Garis_Air"), (99, "KP_Hitam")], dek_mat="KP_Merah_Dek", n=pilih(t, 12, 24, 44))
    kub = lambda y: h.dek(y) + 1.0
    h.tingkat(g, t, None, None, h.dek, kub, "KP_Hitam", tebal=0.14, n=pilih(t, 8, 18, 40), belakang=False)
    # dapra karet keliling: silinder besar di haluan, sabuk di lambung
    u = np.linspace(-13.8, 13.6, pilih(t, 8, 18, 40))
    def garis_tepi(y, z, luar):
        return np.c_[h.b(y, z) + luar, y, z]
    yy = np.linspace(4.0, 14.0, pilih(t, 6, 12, 26))
    for z, r, mat in ((6.55, 0.42, "KP_Karet"),):
        zz = h.dek(np.minimum(yy, 13.5)) + 0.35
        ya, yf = h.ujung(zz)
        y_ = np.minimum(yy, yf)
        P = np.c_[h.b(y_, zz) + 0.12, y_ + np.where(y_ > 12.8, 0.18, 0), zz]
        P = P[P[:, 0] > 0.13] if t else P
        Q = np.vstack([P, [[0, float(h.ujung(zz[-1])[1]) + 0.30, zz[-1]]], (P * [-1, 1, 1])[::-1]])
        g.pipa(Q, r, mat, pilih(t, 5, 8, 14))
    yb = np.linspace(-13.6, 5.0, pilih(t, 5, 10, 22))
    for s in (-1, 1):
        g.pipa(np.c_[s * (h.b(yb, 4.95) + 0.08), yb, np.full(len(yb), 4.95)], 0.22, "KP_Karet", pilih(t, 4, 6, 10))
        for y in np.linspace(-11, 3.0, pilih(t, 3, 5, 7)):  # ban bekas
            o = Geo().bubut([(0.30, -0.13), (0.50, -0.13), (0.55, 0), (0.50, 0.13), (0.30, 0.13), (0.26, 0), (0.30, -0.13)], "KP_Karet", pilih(t, 8, 14, 26))
            zz = 4.15
            g.gabung(o, rangka((s, 0, 0)).T, (s * (float(h.b(y, zz)) + 0.36), y, zz))
            if t:
                g.silinder((s * (float(h.b(y, 5.0)) + 0.15), y, 5.6), (s * (float(h.b(y, zz)) + 0.36), y, zz + 0.45), 0.02, "KP_Abu", 4)
    if t:
        for s, a in ((1, "yz"), (-1, "-yz")):
            g.tulisan("TB. KOTA PERKASA", (s * 5.06, -6.5, 6.0), 0.40, "KP_Putih", 0.16, a, 0.006)
    g.lempeng([(-1.2, 0.02), (-7.2, 0.35), (-8.3, 0.9), (-8.6, 2.7), (-1.0, 2.7)][::-1], -0.16, 0.16, "KP_Bawah", "yz")  # sirip buritan
    objek("Lambung", g, akar)
    g = Geo()
    z0 = 5.35
    q = bulat(persegi(-3.3, -6.0, 3.3, 6.2), [0.5, 0.5, 2.0, 2.0], pilih(t, 1, 3, 7))
    g.lempeng(q, z0, z0 + 2.9, "KP_Putih").lempeng(bulat(persegi(-3.7, -6.4, 3.7, 6.7), [0.5, 0.5, 2.2, 2.2], pilih(t, 1, 3, 7)), z0 + 2.9, z0 + 3.05, "KP_Oranye")
    for s in (-1, 1):
        deret_jendela(g, t, (s * 3.3, -4.2 if s > 0 else 3.6), (s * 3.3, 3.6 if s > 0 else -4.2), z0 + 1.55, 0.5, 0.5, 1.55, r=0.25)
    deret_jendela(g, t, (1.4, 6.2), (-1.4, 6.2), z0 + 1.55, 0.5, 0.5, 1.2, r=0.25)
    if t:
        g.balok((-0.4, -6.06, z0 + 0.15), (0.4, -6.0, z0 + 2.1), "KP_Oranye", 0.02).balok((3.28, -5.3, z0 + 0.15), (3.35, -4.6, z0 + 2.1), "KP_Oranye")
    z1 = z0 + 3.05
    g.lempeng(bulat(persegi(-2.5, -1.2, 2.5, 5.0), [0.4, 0.4, 1.6, 1.6], pilih(t, 1, 3, 7)), z1, z1 + 1.7, "KP_Putih")
    # ruang kemudi segi delapan berkaca miring
    z2 = z1 + 1.7
    c = np.array([0, 2.0])
    pw = lambda k: np.array([(-1.7, -2.2), (1.7, -2.2), (2.35, -1.2), (2.35, 1.2), (1.3, 2.5), (-1.3, 2.5), (-2.35, 1.2), (-2.35, -1.2)]) * k + c
    lap = [(pw(1.0), z2), (pw(1.0), z2 + 0.95), (pw(1.09), z2 + 2.15), (pw(1.09), z2 + 2.4)]
    for (a, za), (b, zb), m in zip(lap[:-1], lap[1:], ("KP_Putih", "KP_Kaca", "KP_Putih")):
        g.kisi(np.array([np.c_[a, np.full(8, za)], np.c_[b, np.full(8, zb)]]), m, tutup_v=True, balik=True)
    if t:
        for i in range(8):
            a, b = lap[1][0], lap[2][0]
            g.batang((*a[i], z2 + 0.95), (*b[i], z2 + 2.15), 0.12, 0.12, "KP_Putih")
            for f in ((0.5,) if i in (0, 2, 4, 6) else ()):
                p, q_ = a[i] * (1 - f) + a[(i + 1) % 8] * f, b[i] * (1 - f) + b[(i + 1) % 8] * f
                g.batang((*p, z2 + 0.95), (*q_, z2 + 2.15), 0.08, 0.08, "KP_Putih")
    g.lempeng(pw(1.2), z2 + 2.4, z2 + 2.55, "KP_Oranye")
    lampu_navigasi(g, t, 2.6, 2.0, z2 + 2.55)
    tiang_radar(akar, g, t, (0, 1.0, z2 + 2.55), 4.2)
    for s in (-1, 1):
        cerobong(g, t, (s * 2.1, -3.6, z1), (1.0, 1.5), 3.2, "KP_Hitam", "KP_Oranye")
        if t:
            pelampung(g, t, (s * 2.54, 0.6, z1 + 0.9), (s, 0, 0))
            g.silinder((s * 1.1, 4.2, z2 + 2.55), (s * 1.1, 4.2, z2 + 3.0), 0.05, "KP_Abu", 6).kotak((s * 1.1, 4.3, z2 + 3.15), (0.4, 0.35, 0.35), "KP_Lampu", 0.05)
    if t:
        reling(g, t, [(-3.55, 5.0, z1), (-3.55, -6.25, z1), (3.55, -6.25, z1), (3.55, 5.0, z1)], 1.0, 3, 1.4, "KP_Oranye")
    # mesin tarik depan dan kait buritan
    zd = float(h.dek(9.0))
    derek_jangkar(g, t, (0, 9.2, zd), 1.55, "KP_Oranye")
    g.balok((-0.9, 11.4, zd), (-0.6, 11.7, zd + 1.9), "KP_Abu_Tua").balok((0.6, 11.4, zd), (0.9, 11.7, zd + 1.9), "KP_Abu_Tua").balok((-1.2, 11.38, zd + 1.45), (1.2, 11.72, zd + 1.75), "KP_Abu_Tua")
    zd = float(h.dek(-9.0))
    derek_jangkar(g, t, (0, -8.2, zd), 1.2, "KP_Oranye"), bolder(g, t, (0, -11.6, zd), 1.7)
    for s in (-1, 1):
        bolder(g, t, (s * 3.4, -10.6, zd), 1.0, arah=90)
    objek("Bangunan_Atas", g, akar)
    for i, s in enumerate((-1, 1)):  # pendorong azimut bercorong
        p = simpul(f"Azimut_{'LR'[i]}", akar, (s * 2.4, -9.9, 1.36), gerak="putar", sumbu="z", maks=180.0, fungsi="azimut")
        n = pilih(t, 8, 16, 32)
        c_ = Geo().bubut([(1.12, 0.55), (1.14, 0.0), (1.16, -0.5), (1.28, -0.4), (1.30, 0.48), (1.12, 0.55)], "KP_Bawah", n, sumbu=(0, 1, 0)).silinder((0, 0.75, 0), (0, 0.75, 1.9), 0.3, "KP_Bawah", pilih(t, 6, 10, 16)).silinder((0, -0.1, 0), (0, 1.3, 0), 0.32, "KP_Bawah", pilih(t, 6, 10, 16), 0.2)
        objek(f"Corong_{'LR'[i]}", c_, p)
        objek(f"Baling_{'LR'[i]}", baling_kapal(t, 1.10, 4), p, gerak="putar", sumbu="y", rpm=250.0 * s, fungsi="baling")


# ------------------------------------------------------------------ perahu nelayan
def perahu_nelayan(t):
    L, B, T = 11.0, 2.7, 0.62
    dek = lambda y: 1.05 + 1.05 * np.clip(y / 5.5, 0, 1) ** 2.4 + 0.75 * np.clip(-y / 5.5, 0, 1) ** 2.4
    h = Lambung(L, B, T, dek,
                haluan=[(0, 3.4), (0.3, 4.0), (0.62, 4.45), (1.1, 4.95), (2.1, 5.5), (2.9, 5.8)],
                buritan=[(0, -3.4), (0.3, -3.9), (0.62, -4.3), (1.1, -4.75), (1.8, -5.3), (2.9, -5.6)],
                penuh=[(0, 0.35, 1.7, 0.45, 1.7, 0.04), (0.62, 0.45, 2.0, 0.42, 2.0, 0.10), (1.1, 0.50, 2.2, 0.40, 2.2, 0.14), (2.9, 0.55, 2.4, 0.38, 2.4, 0.2)],
                bentuk=lambda z: np.clip(0.18 + 0.82 * np.clip(z / 1.05, 0, 1) ** 0.52, 0, 1.06))
    akar = akar_kapal("Perahu_Nelayan", h, KG=0.80, bahan="kayu")
    g = Geo()
    h.pasang(g, t, [(0.55, "KP_Merah"), (0.72, "KP_Putih"), (99, "KP_Toska")], dek_mat=None, n=pilih(t, 10, 20, 40), m=pilih(t, 2, 3, 4))
    # bagian dalam dan lantai
    R = h.R[-1]
    n = len(R)
    D = np.c_[np.maximum(R[:, 0] - 0.07, 0), R[:, 1], R[:, 2]]
    F = np.c_[np.maximum(h.b(R[:, 1], 0.62) - 0.05, 0), np.clip(R[:, 1], -4.1, 4.2), np.full(n, 0.60)]
    for s in (1, -1):
        k = np.array([F, D]) * [s, 1, 1]
        g.kisi(k, "KP_Kayu", balik=s < 0)
    g.kisi(np.array([F * [-1, 1, 1], F]), "KP_Papan_Dek")
    # lis tepi berwarna
    for s in (-1, 1):
        g.sapu([(-0.07, -0.06), (0.06, -0.06), (0.06, 0.05), (-0.07, 0.05)], R[::pilih(t, 2, 1, 1)] * [s, 1, 1] + [0, 0, 0.02], "KP_Kuning", tegak=True)
        if t:
            zz = lambda f: 0.72 + (R[:, 2] - 0.72) * f
            for f, m in ((0.72, "KP_Merah"), (0.45, "KP_Kuning")):
                q = np.c_[s * (h.b(R[:, 1], zz(f)) + 0.012), R[:, 1], zz(f)]
                j = slice(2, -2)
                g.kisi(np.array([q[j] - [0, 0, 0.035], q[j] + [0, 0, 0.035]]), m, balik=s > 0)
            q = np.linspace(-3.6, 3.6, pilih(t, 0, 9, 15))  # hiasan ketupat
            for i, y in enumerate(q):
                z = 0.72 + (float(dek(y)) - 0.72) * 0.585
                x = s * (float(h.b(y, z)) + 0.014)
                w = 0.11
                V = [(x, y - w, z), (x, y, z - 0.055), (x, y + w, z), (x, y, z + 0.055)]
                g.tambah(V, [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)], ("KP_Putih", "KP_Merah", "KP_Kuning")[i % 3])
    # linggi menjulang di haluan dan buritan
    g.sapu([(-0.06, -0.10), (0.06, -0.10), (0.06, 0.10), (-0.06, 0.10)], kurva([(0, 4.55, 0.75), (0, 5.15, 1.45), (0, 5.62, 2.2), (0, 5.85, 3.0)], pilih(t, 1, 3, 6)), "KP_Merah", atas=(1, 0, 0))
    g.sapu([(-0.06, -0.10), (0.06, -0.10), (0.06, 0.10), (-0.06, 0.10)], kurva([(0, -4.4, 0.75), (0, -4.95, 1.4), (0, -5.35, 2.0), (0, -5.5, 2.5)], pilih(t, 1, 3, 6)), "KP_Merah", atas=(1, 0, 0))
    objek("Lambung", g, akar)
    g = Geo()
    # gading dan bangku
    for y in np.linspace(-3.4, 3.4, pilih(t, 3, 5, 7)):
        w = float(h.tepi(y)) - 0.04
        g.balok((-w, y - 0.09, float(dek(y)) - 0.16), (w, y + 0.09, float(dek(y)) - 0.11), "KP_Kayu")
    # kabin kecil dengan atap
    for x in (-0.72, 0.72):
        for y in (-3.0, -1.1):
            g.balok((x - 0.035, y - 0.035, 0.6), (x + 0.035, y + 0.035, 2.45), "KP_Kayu_Tua")
    g.balok((-0.76, -3.05, 0.62), (0.76, -1.05, 1.45), "KP_Putih").balok((-0.78, -3.07, 1.40), (0.78, -1.03, 1.50), "KP_Merah")
    v = np.linspace(-1, 1, pilih(t, 3, 5, 9))
    P = np.array([[(q * 0.95, y, 2.45 + 0.12 * (1 - q * q)) for q in v] for y in (-3.3, -0.7)])
    g.kisi(P + [0, 0, 0.05], "KP_Biru", balik=True).kisi(P, "KP_Putih")
    if t:
        for y, bl in ((-3.3, True), (-0.7, False)):
            q = np.array([[(p * 0.95, y, 2.45 + 0.12 * (1 - p * p)) for p in v], [(p * 0.95, y, 2.50 + 0.12 * (1 - p * p)) for p in v]])
            g.kisi(q, "KP_Kuning", balik=not bl)
        # tiang lampu, bendera, jaring, pelampung, peti ikan, jangkar
        g.silinder((0, 0.9, 0.6), (0, 0.9, 3.5), 0.05, "KP_Kayu_Tua", 8, 0.03).balok((-0.7, 0.87, 2.9), (0.7, 0.93, 2.96), "KP_Kayu_Tua")
        for x in (-0.6, -0.2, 0.2, 0.6):
            g.bubut([(0.02, 0.10), (0.06, 0.06), (0.10, 0), (0, 0)], "KP_Baja", 8, (x, 0.9, 2.78)).bola((x, 0.9, 2.77), 0.05, "KP_Lampu", 8, 5)
        rng = np.random.default_rng(1)
        gump = Geo()
        for i in range(3):
            P_ = np.array([[(0.75 * math.cos(a) * r, 2.1 + 0.6 * math.sin(a) * r, 0.62 + (0.34 * (1 - r ** 2.2) + 0.03 * math.sin(a * 5 + i)) + 0.02 * i) for a in np.linspace(0, TAU, pilih(t, 0, 10, 22), endpoint=False)] for r in (1.0, 0.72, 0.4, 0.05)])
            gump.kisi(P_, ("KP_Hijau", "KP_Toska", "KP_Hijau")[i], tutup_v=True, balik=False) if i == 0 else None
        g.gabung(gump)
        for i in range(pilih(t, 0, 5, 11)):
            a = i * 1.1
            g.bola((0.62 * math.cos(a), 2.1 + 0.5 * math.sin(a), 0.78 + 0.05 * (i % 2)), 0.06, ("KP_Oranye", "KP_Putih")[i % 2], 8, 5)
        for x, y, m in ((-0.42, 0.25, "KP_Biru"), (0.42, 0.2, "KP_Oranye"), (0.0, -0.45, "KP_Putih")):
            g.kotak((x, y, 0.78), (0.52, 0.42, 0.34), m, 0.03, 2)
        g.pipa(kurva([(0, 3.6, 1.3), (0.2, 3.3, 0.85), (-0.15, 3.0, 0.70), (0.15, 2.8, 0.68)], 5), 0.018, "KP_Tali", 5)
        for i, m in enumerate(("KP_Merah", "KP_Putih")):
            z = 3.38 - 0.16 * i
            S = np.array([[(0, 0.93 - u, z - 0.16 * k + 0.02 * math.sin(u * 9)) for u in np.linspace(0, 0.5, 6)] for k in (0, 1)])
            g.kisi(S, m).kisi(S, m, balik=True)
    objek("Perlengkapan", g, akar)
    # mesin tempel berporos panjang
    p = simpul("Kemudi", akar, (0.45, -4.35, 1.55), gerak="putar", sumbu="z", maks=35.0, fungsi="kemudi")
    m = Geo().kotak((0, 0.05, 0.22), (0.30, 0.50, 0.34), "KP_Merah", 0.05 if t else 0, 3).silinder((0, 0.05, 0.0), (0, 0.05, 0.1), 0.06, "KP_Abu_Tua", 8).silinder((0, -0.1, 0.12), (0, -1.62, -1.22), 0.028, "KP_Abu_Tua", pilih(t, 5, 8, 12)).silinder((0, 0.25, 0.25), (0.05, 1.15, 0.42), 0.016, "KP_Hitam", 6)
    objek("Mesin_Tempel", m, p)
    d = satuan(np.array([0, -1.52, -1.34]))
    s = simpul("Poros", p, (0, -1.62, -1.22), rot=(math.degrees(math.atan2(-d[2], -d[1])) * -1.0, 0, 0)) if False else simpul("Poros", p, (0, -1.62, -1.22), rot=(41.4, 0, 0))
    objek("Baling", baling_kapal(t, 0.16, 3), s, gerak="putar", sumbu="y", rpm=900.0, fungsi="baling")


# ------------------------------------------------------------------ pinisi
def layar(g, t, a, b, c, d=None, kembung=0.10, mat="KP_Layar", garis=5):
    """Layar segitiga (a tack, b head, c clew) atau segi empat (a, b, c, d) menggembung ke samping +X."""
    P = np.array([a, b, c] if d is None else [a, b, c, d], float)
    n = pilih(t, 3, 7, 14)
    q = np.linspace(0, 1, n + 1)
    # a bawah depan, b atas depan, c atas belakang (atau titik sama), d bawah belakang
    if d is None:
        A0, A1, B1, B0 = P[0], P[1], P[1], P[2]
    else:
        A0, A1, B1, B0 = P
    S = np.array([[(1 - v) * ((1 - u) * A0 + u * B0) + v * ((1 - u) * A1 + u * B1) for u in q] for v in q])
    U, V = np.meshgrid(q, q)
    w = np.linalg.norm(P.max(0) - P.min(0))
    S[..., 0] += kembung * w * (4 * U * (1 - U)) ** 0.8 * (1 - 0.55 * V) * np.clip(V * 5, 0.25, 1)
    g.kisi(S, mat)
    if t == DETAIL:
        for i in range(1, garis):  # jahitan layar
            k = int(round(i * n / garis))
            for s in (-0.012, 0.012):
                g.pipa(S[k] + [s, 0, 0], 0.012, "KP_Tali", 3)
    return S


def pinisi(t):
    L, B, T = 27.0, 7.2, 2.5
    dek = lambda y: 3.55 + 1.55 * np.clip(y / 13.5, 0, 1) ** 2 + 1.0 * np.clip(-y / 13.5, 0, 1) ** 2
    h = Lambung(L, B, T, dek,
                haluan=[(0, 6.5), (0.8, 8.8), (2.5, 11.2), (3.6, 12.3), (5.2, 13.5), (6.4, 14.0)],
                buritan=[(0, -8.0), (0.8, -9.4), (2.5, -11.2), (3.6, -12.4), (4.6, -13.2), (6.4, -13.8)],
                penuh=[(0, 0.35, 1.6, 0.42, 1.6, 0.03), (1.2, 0.42, 1.8, 0.42, 1.8, 0.05), (2.5, 0.50, 2.1, 0.38, 2.1, 0.22), (3.6, 0.56, 2.4, 0.32, 2.4, 0.55), (6.4, 0.60, 2.6, 0.30, 2.6, 0.62)],
                bentuk=lambda z: np.clip(0.06 + 0.94 * np.clip(z / 3.2, 0, 1) ** 0.62, 0, 1.03))
    akar = akar_kapal("Kapal_Pinisi", h, KG=2.75, layar=7)
    g = Geo()
    h.pasang(g, t, [(2.35, "KP_Bawah"), (2.62, "KP_Putih"), (99, "KP_Papan_Lambung")], dek_mat="KP_Papan_Dek", n=pilih(t, 12, 26, 52))
    kub = lambda y: h.dek(y) + 0.75
    h.tingkat(g, t, None, None, h.dek, kub, "KP_Putih", tebal=0.10, n=pilih(t, 9, 20, 44), belakang=False)
    R = h.R[-1]
    for s in (-1, 1):  # lis kayu
        for dz, r in ((0.0, 0.10), (0.78, 0.08)):
            y = R[:, 1][:-1]
            q = np.c_[s * (h.b(y, h.dek(y) + dz) + 0.02), y, h.dek(y) + dz]
            g.pipa(q, r, "KP_Kayu_Tua", pilih(t, 4, 5, 8))
    g.batang((0, 10.6, 5.1), (0, 19.4, 7.9), 0.34, 0.34, "KP_Kayu_Tua", 0.05 if t else 0)  # cucur (bowsprit)
    g.batang((0, -11.8, 0.4), (0, -13.3, 4.2), 0.18, 0.45, "KP_Kayu_Tua", atas=(1, 0, 0))
    objek("Lambung", g, akar)
    g = Geo()
    zd = 3.55
    # rumah geladak
    q = persegi(-2.3, -9.8, 2.3, -3.4)
    g.lempeng(q, zd, zd + 2.25, "KP_Putih").balok((-2.7, -10.2, zd + 2.25), (2.7, -3.0, zd + 2.40), "KP_Kayu_Tua", 0.03 if t else 0)
    for s in (-1, 1):
        deret_jendela(g, t, (s * 2.3, -9.4 if s > 0 else -3.8), (s * 2.3, -3.8 if s > 0 else -9.4), zd + 1.0, 0.7, 0.75, 1.1, bingkai_="KP_Kayu_Tua")
    deret_jendela(g, t, (1.9, -3.4), (-1.9, -3.4), zd + 1.0, 0.7, 0.75, 1.2, bingkai_="KP_Kayu_Tua")
    g.lempeng(persegi(-1.7, -8.6, 1.7, -5.4), zd + 2.40, zd + 4.35, "KP_Putih").balok((-2.1, -9.0, zd + 4.35), (2.1, -4.9, zd + 4.48), "KP_Kayu_Tua", 0.03 if t else 0)
    for s in (-1, 1):
        deret_jendela(g, t, (s * 1.7, -8.3 if s > 0 else -5.7), (s * 1.7, -5.7 if s > 0 else -8.3), zd + 3.3, 0.65, 0.65, 0.95, bingkai_="KP_Kayu_Tua")
    deret_jendela(g, t, (1.5, -5.4), (-1.5, -5.4), zd + 3.3, 0.75, 0.65, 0.95, bingkai_="KP_Kayu_Tua")
    # palka
    g.balok((-1.3, 1.2, zd), (1.3, 4.2, zd + 0.55), "KP_Kayu", 0.03 if t else 0)
    if t:
        reling(g, t, [(-2.6, -3.1, zd + 2.4), (-2.6, -10.1, zd + 2.4), (2.6, -10.1, zd + 2.4), (2.6, -3.1, zd + 2.4)], 0.8, 2, 1.1, "KP_Kayu_Tua", 0.03)
        for s in (-1, 1):
            pelampung(g, t, (s * 1.74, -7.0, zd + 2.75 + 0.35), (s, 0, 0), 0.3)
        derek_jangkar(g, t, (0, 8.6, float(dek(8.6))), 0.7, "KP_Kayu_Tua")
        for x, y in ((-0.7, 6.0), (0.6, 6.3), (0.1, 5.5)):
            g.bubut([(0.24, 0), (0.30, 0.35), (0.24, 0.7), (0, 0.7)], "KP_Kayu", pilih(t, 0, 10, 18), (x, y, float(dek(y))))
    # dua tiang dengan tiang topang
    M = ((4.9, 19.5, 17.0), (-2.4, 17.5, 15.0))
    n = pilih(t, 6, 10, 18)
    for y, zt, zs in M:
        g.silinder((0, y, zd), (0, y - 0.25, 14.6), 0.21, "KP_Kayu_Tua", n, 0.16).silinder((0, y - 0.05, 13.4), (0, y - 0.35, zt), 0.13, "KP_Kayu_Tua", n, 0.06).balok((-0.3, y - 0.45, 13.5), (0.3, y + 0.1, 13.7), "KP_Kayu_Tua")
        for s in (-1, 1):
            for dy in (-0.9, 0.0, 0.9) if t else (0.0,):
                x = float(h.tepi(y + dy)) - 0.05
                g.silinder((s * x, y + dy, float(kub(y + dy))), (0, y - 0.2, 13.5), 0.022, "KP_Hitam", 4)
            if t == DETAIL:  # anak tangga tali
                for f in np.linspace(0.06, 0.82, 16):
                    p = [np.array([s * (float(h.tepi(y + dy)) - 0.05), y + dy, float(kub(y + dy))]) * (1 - f) + np.array([0, y - 0.2, 13.5]) * f for dy in (-0.9, 0.9)]
                    g.silinder(p[0], p[1], 0.012, "KP_Tali", 3)
    for a, b in (((0, 19.2, 7.85), (0, 4.65, 14.4)), ((0, 16.6, 7.05), (0, 4.65, 12.4)), ((0, 14.0, 6.25), (0, 4.65, 10.4)), ((0, 19.2, 7.85), (0, 4.6, 19.2)), ((0, 4.55, 19.0), (0, -2.75, 17.2)), ((0, -2.8, 17.2), (0, -13.4, 5.6)), ((0, 19.3, 7.7), (0, 12.6, 2.9))):
        g.silinder(a, b, 0.02, "KP_Hitam", 4)
    # andang-andang (gaf) dan bom
    G = []
    for y, bm, zb, zg, pj in ((4.9, 6.6, zd + 2.3, 11.9, 5.6), (-2.4, 8.6, zd + 5.4, 11.4, 6.2)):
        a, b = A(0, y - 0.25, zg), A(0, y - 0.25 - pj * 0.92, zg + pj * 0.38)
        c, d = A(0, y - 0.2, zb), A(0, y - 0.2 - bm, zb + 0.25)
        g.silinder(a, b, 0.09, "KP_Kayu", pilih(t, 5, 8, 12), 0.06).silinder(c, d, 0.10, "KP_Kayu", pilih(t, 5, 8, 12), 0.07)
        G.append((a, b, c, d))
    objek("Bangunan_Atas", g, akar)
    s = Geo()
    for (a, b, c, d), (y, zt, zs) in zip(G, M):
        layar(s, t, c + [0, -0.12, 0.15], a + [0, -0.12, -0.05], b + [0, 0.1, -0.08], d + [0, 0.25, 0.12], 0.10)
        layar(s, t, a + [0, -0.15, 0.22], A(0, y - 0.45, zt - 0.4), b + [0, 0.25, 0.12], None, 0.08, garis=4)
    for tk, hd, cl in (((0, 18.9, 7.95), (0, 5.4, 13.9), (0.25, 10.2, 7.4)), ((0, 16.3, 7.15), (0, 5.3, 11.9), (0.25, 8.6, 6.4)), ((0, 13.7, 6.4), (0, 5.3, 10.0), (0.2, 7.2, 5.9))):
        layar(s, t, tk, hd, cl, None, 0.09, garis=4)
    objek("Layar", s, akar, fungsi="layar", jumlah=7)
    b = baling_kapal(t, 0.62, 4)
    objek("Baling", b, akar, (0, -11.45, 1.15), gerak="putar", sumbu="y", rpm=320.0, fungsi="baling")
    kemudi_kapal(akar, t, "Kemudi", (0, -12.35, 2.55), 2.1, 1.15, "KP_Kayu_Tua", 0.14)
