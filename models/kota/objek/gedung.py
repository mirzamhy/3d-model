"""gedung.py: gedung bertingkat (menara kantor, apartemen, rusun, hotel). Muka bangunan -Y."""
from bangunan import *

bahan("GD_Batu", "#dccfb8", 0.8, tekstur="plester", ubin=3.0)
bahan("GD_Batu_Tua", "#b7a88f", 0.8, tekstur="plester", ubin=3.0)
bahan("GD_Bidang_Gelap", "#4d4a45", 0.6, 0.2)
bahan("GD_Perunggu", "#8a6a3c", 0.38, 0.8)
bahan("GD_Oranye", "#df8a3b", 0.85, tekstur="plester", ubin=3.0)
bahan("GD_Biru_Muda", "#6fa8c4", 0.85, tekstur="plester", ubin=3.0)
bahan("GD_Hijau_Muda", "#8fb98a", 0.85, tekstur="plester", ubin=3.0)
bahan("GD_Bata_Muda", "#c9744f", 0.85, tekstur="plester", ubin=3.0)
bahan("GD_Suar", "#ff3b2e", 0.4, pijar=2.0)
for i, w in enumerate(("#d9534f", "#4f86c6", "#f0e6d2", "#5fa777", "#e7b84b", "#9067a8")):
    bahan(f"GD_Kain_{i}", w, 0.9, dua_sisi=True)


def var_jendela(t, w, h, tirai=(0.34, 0.6), **k):
    """Tiga ragam jendela: terbuka, tirai sebagian, tirai lebih rendah."""
    return [(6, jendela(t, w, h, **k)), (2, jendela(t, w, h, tirai=tirai[0], **k)), (1, jendela(t, w, h, tirai=tirai[1], **k))]


def ruang_mesin(g, t, x0, y0, x1, y1, z, h, mat="BG_Beton", kisi=True):
    """Rumah lift/mesin di atap dengan kisi udara."""
    p = persegi(x0, y0, x1, y1)
    g.lempeng(p, z, z + h, mat, mat_sisi=mat)
    if t and kisi:
        for m in muka_semua(g, t, p, z)[:2]:
            w = min(m.L * 0.6, 5)
            m.balok(m.L / 2 - w / 2, m.L / 2 + w / 2, h * 0.25, h * 0.8, 0, 0.03, "BG_Gelap")
            n = pilih(t, 0, 5, 14)
            m.pasang(Geo().balok((-w / 2, 0, 0.0), (w / 2, h * 0.55 / n * 0.45, 0.07), "BG_Logam"), [(m.L / 2, h * 0.25 + h * 0.55 * i / n) for i in range(n)])


def antena(g, t, c, h=6.0, lampu=True):
    """Tiang antena atap dengan lampu suar."""
    x, y, z = c
    g.silinder((x, y, z), (x, y, z + h), 0.09, "BG_Logam", pilih(t, 5, 8, 12), 0.04)
    if t:
        for a in (0, 120, 240):
            d = putar(0, 0, a) @ A(1, 0, 0)
            g.pipa([(x, y, z + h * 0.6), A(x, y, z) + d * h * 0.28], 0.012, "BG_Logam", 4)
        for f in (0.55, 0.72, 0.86):
            g.batang((x - 0.45 * (1.4 - f), y, z + h * f), (x + 0.45 * (1.4 - f), y, z + h * f), 0.03, 0.03, "BG_Logam")
    if lampu:
        g.bola((x, y, z + h + 0.08), 0.13, "GD_Suar", pilih(t, 6, 10, 14), pilih(t, 4, 6, 8))


def menara_kaca(t):
    akar = akar_bangunan("Menara_Kaca", lantai=33, tinggi_lantai=4.0)
    g, q = Geo(), Geo()
    s = pilih(t, 1, 2, 5)
    dA = bulat(persegi(-17, -15, 3.2, 15), [6, 0, 0, 6], s)
    dB = bulat(persegi(3.2, -12, 18, 12), [0, 5, 5, 0], s)
    z0, L, nA, nB = 10.0, 4.0, 33, 27
    # menara A: sirip tegak
    for i, m in enumerate(muka_semua(g, t, dA, z0)):
        tirai_kaca(m, t, 0, nA, L, 1.45, 1.05, tegak=0.05, datar=0.05, benih=i)
        if t and m.L > 3:
            k = max(1, round(m.L / pilih(t, 0, 5.8, 2.9)))
            m.pasang(Geo().balok((-0.05, 0, 0), (0.05, nA * L, pilih(t, 0, 0.4, 0.42)), "BG_Kusen"), [(m.L * j / k, 0) for j in range(k + 1)])
    # menara B: tabir mendatar
    for i, m in enumerate(muka_semua(g, t, dB, z0)):
        if i == len(dB) - 1:
            continue
        tirai_kaca(m, t, 0, nB, L, 1.45, 0.9, kaca=("BG_Kaca_B", "BG_Kaca_A", "BG_Kaca_C"), tegak=0.04, datar=0.05, benih=40 + i)
        if t:
            m.pasang(Geo().balok((-0.02, -0.06, 0), (m.L + 0.02, 0.06, 0.45), "BG_Kusen"), [(0, L * j) for j in range(1, nB + 1)])
    zA, zB = z0 + nA * L, z0 + nB * L
    g.lempeng(dA, zA - 0.1, zA, "BG_Dak")
    g.lempeng(dB, zB - 0.1, zB, "BG_Dak")
    # mahkota menara A: tabir kaca miring
    def mahkota(d, z, ha, hb, x0, x1):
        p = np.asarray(d, float)
        r = np.roll(p, -1, 0)
        top = lambda v: z + ha + (hb - ha) * (v[:, 0] - x0) / (x1 - x0)
        for a, b in ((p, r),):
            V = np.concatenate([np.c_[a, np.full(len(a), z)], np.c_[b, np.full(len(b), z)], np.c_[b, top(b)], np.c_[a, top(a)]])
            k = len(a)
            i = np.arange(k)
            F = np.stack([i, i + k, i + 2 * k, i + 3 * k], 1)
            g.tambah(V, F, "BG_Kaca_C").tambah(V, F[:, ::-1], "BG_Kaca_Spandrel")
        if t:
            P = np.c_[p, top(p)]
            g.sapu([(-0.12, -0.12), (0.12, -0.12), (0.12, 0.12), (-0.12, 0.12)], P, "BG_Kusen", tutup=True)
    mahkota(dA, zA, 9.5, 3.5, -17, 3.2)
    parapet(g, dB, zB, 1.6, "BG_Kusen", 0.25, 0.05, t=t)
    # inti penghubung batu gelap di belakang dan depan
    for y0, y1 in ((-13.4, -11.0), (11.0, 13.4)):
        g.lempeng(persegi(2.2, y0, 4.6, y1), z0, zA + 2.5, "GD_Bidang_Gelap")
    ruang_mesin(g, t, -12, -7, -2, 8, zA, 4.2)
    if t:
        kotak_atap(g, t, (8, -5, zB), (4, 3, 2.2))
        kotak_atap(g, t, (8, 3, zB), (4, 3, 2.2))
        kotak_atap(g, t, (13.5, -1, zB), (3, 5, 1.8))
        # gondola pembersih kaca
        g.balok((-15.0, -3, zA), (-13.6, 3, zA + 0.4), "BG_Logam_Gelap").balok((-15, -0.8, zA + 0.4), (-13.4, 0.8, zA + 2.6), "BG_Kuning", 0.1)
        g.batang((-14.2, 0, zA + 2.4), (-14.2, -9, zA + 5.0), 0.35, 0.35, "BG_Kuning")
    antena(g, t, (-7, 0, zA + 4.2), 12)
    # podium
    P = persegi(-26, -21, 26, 21)
    dalam = persegi(-24.2, -19.2, 24.2, 19.2)
    for i, m in enumerate(muka_semua(q, t, dalam, 0.0)):
        tirai_kaca(m, t, 0.3, 1, 5.6, 2.9, 0.0, kaca=("BG_Kaca", "BG_Kaca_Dua"), rangka_="BG_Kusen_Gelap", tegak=0.12, datar=0.12, benih=90 + i, miring=0.004)
    for i, m in enumerate(muka_semua(q, t, P, 0.0)):
        n = round(m.L / 6.5)
        us = rata(n, m.L)
        m.dinding([(u - 2.35, u + 2.35, 7.2, 8.9) for u in us], 6.0, 10.9, "GD_Batu", 0.5)
        m.pasang(jendela(t, 4.7, 1.7, 0.5, (3, 1), "BG_Kusen_Gelap", ambang=0), [(u, 7.2) for u in us])
        for u in us - m.L / n / 2:
            m.balok(u - 0.45, u + 0.45, 0, 6.0, -0.9, 0, "GD_Batu", 0.04 if t == DETAIL else 0)
        m.balok(m.L - 0.45, m.L, 0, 6.0, -0.9, 0, "GD_Batu")
        if t:
            m.balok(-0.12, m.L + 0.12, 5.9, 6.15, 0, 0.14, "GD_Batu_Tua").balok(-0.12, m.L + 0.12, 10.75, 11.0, 0, 0.14, "GD_Batu_Tua")
    q.lempeng(geser_dalam(P, 0.02), 6.0, 6.02, "BG_Kusen")
    q.lempeng(P, 10.0, 10.05, "BG_Dak")
    parapet(q, P, 10.05, 0.95, "GD_Batu", 0.35, 0, t=t)
    # kanopi lobi
    q.balok((-8, -26.5, 4.6), (8, -19.5, 5.05), "BG_Kusen", 0.06 if t else 0)
    for x in (-7, 7):
        q.silinder((x, -25.6, 0.15), (x, -25.6, 4.6), 0.28, "BG_Logam", pilih(t, 6, 12, 24))
    f = Muka(q, t, (-24.2, -19.2), (24.2, -19.2))
    f.pasang(pintu(t, 2.4, 3.0, 0.05, 2, "BG_Kusen_Gelap", "BG_Kusen_Gelap", "BG_Kaca_Dua"), [(24.2 - 3, 0.3), (24.2, 0.3), (24.2 + 3, 0.3)], 0.12)
    if t:
        Muka(q, t, (-8, -26.5), (8, -26.5)).tulis("MENARA KOTA", 8, 5.75, 0.95, "BG_Logam", 0.12, -0.3)
        for y in (-15, 15):
            for x in rata(6, 44, 3) - 22:
                semak(q, t, (x, y * 1.31, 10.05), 0.8, benih=int(x) + 50)
    tapak(q, t, persegi(-29, -29, 29, 24), 0.15, "BG_Ubin")
    objek("Menara", g, akar)
    objek("Podium", q, akar)


def menara_setback(t):
    akar = akar_bangunan("Menara_Setback", lantai=30, tinggi_lantai=3.8)
    g = Geo()
    L = 3.8
    tingkat = [(18.0, 15.0, 0.0, 9), (14.4, 12.0, 9, 9), (10.8, 9.0, 18, 8), (7.2, 6.0, 26, 4)]
    z0 = 6.4
    for k, (a, b, mulai, n) in enumerate(tingkat):
        P, z, H = persegi(-a, -b, a, b), z0 + mulai * L, n * L
        for i, m in enumerate(muka_semua(g, t, P, z)):
            nb = int(round(m.L / 3.0))
            w = m.L / nb
            # jendela tegak menjorok ke dalam di antara tiang batu
            sat = [(5, jendela(t, w - 0.95, 2.35, 0.10, (2, 1), "GD_Perunggu", "BG_Kaca", 0.05, 0, atas=0.6)), (2, jendela(t, w - 0.95, 2.35, 0.10, (2, 1), "GD_Perunggu", "BG_Kaca", 0.05, 0, 0.4, atas=0.6))]
            us = rata(nb, m.L)
            if t == SEDERHANA:
                m.dinding([], 0, H, "GD_Batu")
                m.pasang(Geo().bidang((-w * 0.33, 0, 0.14), (w * 0.33, 0, 0.14), (w * 0.33, H - 1.2, 0.14), (-w * 0.33, H - 1.2, 0.14), "BG_Kaca"), [(u, 0.5) for u in us])
                m.pasang(Geo().bidang((-w * 0.33, 0, 0.22), (w * 0.33, 0, 0.22), (w * 0.33, 1.1, 0.22), (-w * 0.33, 1.1, 0.22), "GD_Batu_Tua"), [(u, L * j) for u in us for j in range(n)])
            else:
                M2 = Muka(g, t, P[i], P[(i + 1) % 4], z)
                fasad(M2, t, 0, L, n, nb, w - 0.95, 2.35, 1.15, "GD_Batu_Tua", sat, tepi=0, benih=k * 7 + i)
                r = 0.03 if t == DETAIL else 0
                m.pasang(Geo().balok((-0.42, 0, 0), (0.42, H + 0.9, 0.34), "GD_Batu", r), [(w * j, 0) for j in range(1, nb)])
                if t == DETAIL:  # alur tegak dan panel pelat perunggu di bawah jendela (tajam tanpa bevel)
                    m.pasang(Geo().balok((-0.09, 0, 0.34), (0.09, H + 1.25, 0.46), "GD_Batu"), [(w * j, 0) for j in range(1, nb)])
                    pl = Geo()
                    for x in (-0.42, 0.42):
                        pl.balok((x - 0.22, 0.22, 0), (x + 0.22, 0.86, 0.05), "GD_Perunggu")
                    m.pasang(pl, [(u, L * j) for u in us for j in range(n)])
        for sx in (-1, 1):  # tiang sudut menerus
            for sy in (-1, 1):
                g.balok((sx * (a - 0.75), sy * (b - 0.75), z), (sx * (a + 0.35), sy * (b + 0.35), z + H + 1.3), "GD_Batu", 0.05 if t == DETAIL else 0)
        g.lempeng(P, z + H - 0.05, z + H, "BG_Dak")
        parapet(g, P, z + H, 0.75, "GD_Batu", 0.3, 0.06, t=t)
    # mahkota berundak dan puncak
    z = z0 + 30 * L
    for r, h in ((4.6, 5.0), (3.4, 3.6), (2.3, 2.6)):
        seg = 8
        a = np.radians(np.arange(8) * 45 + 22.5)
        P = np.c_[np.cos(a), np.sin(a)] * r
        for m in muka_semua(g, t, P, z):
            m.dinding([(m.L * 0.24, m.L * 0.76, 0.5, h - 0.7)], 0, h, "GD_Batu", 0.3, "GD_Batu_Tua")
            m.pasang(jendela(t, m.L * 0.52, h - 1.2, 0.28, (1, 3), "GD_Perunggu", "BG_Kaca_Lampu", 0.06, 0), [(m.L / 2, 0.5)])
            if t:
                m.balok(-0.1, m.L + 0.1, h - 0.3, h + 0.05, -0.05, 0.22, "GD_Batu")
        g.lempeng(P, z + h - 0.05, z + h, "BG_Dak")
        z += h
    g.bubut([(1.7, 0, "GD_Perunggu"), (1.5, 0.9), (0.85, 1.9), (0.5, 3.6), (0.26, 6.5), (0.1, 11), (0, 11.4)], "GD_Perunggu", pilih(t, 6, 12, 24), (0, 0, z))
    g.bola((0, 0, z + 11.6), 0.22, "GD_Suar", 10, 6)
    # kaki gedung: lobi dan toko
    a, b = 19.6, 16.6
    P = persegi(-a, -b, a, b)
    for i, m in enumerate(muka_semua(g, t, P, 0)):
        nb = int(round(m.L / 5.6))
        us = rata(nb, m.L)
        w = m.L / nb - 1.4
        m.dinding([(u - w / 2, u + w / 2, 0.5, 4.7) for u in us], 0, z0, "GD_Batu", 0.45, "GD_Batu_Tua")
        for j, u in enumerate(us):
            if i == 0 and j == nb // 2:
                m.pasang(pintu(t, w, 4.2, 0.4, 4, "GD_Perunggu", "GD_Perunggu", "BG_Kaca_Dua"), [(u, 0.5)])
            else:
                m.pasang(jendela(t, w, 4.2, 0.4, (3, 2), "GD_Perunggu", "BG_Kaca_Dua", 0.08, 0.0, atas=1.0), [(u, 0.5)])
        if t:
            m.balok(-0.2, m.L + 0.2, z0 - 0.7, z0 - 0.3, 0, 0.3, "GD_Batu").balok(-0.1, m.L + 0.1, 0, 0.5, 0, 0.12, "GD_Batu_Tua")
            m.pasang(Geo().balok((-0.55, 0, 0), (0.55, z0 - 0.7, 0.22), "GD_Batu", 0.03 if t == DETAIL else 0), [(m.L * j / nb, 0) for j in range(1, nb)])
    g.lempeng(P, z0 - 0.05, z0, "BG_Dak")
    parapet(g, P, z0, 0.7, "GD_Batu", 0.3, 0.06, t=t)
    f = Muka(g, t, (-a, -b), (a, -b))
    f.balok(a - 3.6, a + 3.6, 4.75, 5.15, 0, 3.0, "GD_Perunggu", 0.05 if t else 0)
    if t:
        f.tulis("GRAHA NIAGA", a, 5.55, 0.62, "GD_Perunggu", 0.10, 2.7)
        for x in (-3.4, 3.4):
            g.pipa([(x, -b - 2.8, 5.1), (x, -b, 7.4)], 0.04, "GD_Perunggu", 6)
        kotak_atap(g, t, (-12.6, 0, z0 + 9 * L), (2.2, 5, 1.6))
        kotak_atap(g, t, (12.6, 0, z0 + 18 * L - 0), (1.4, 4, 1.4))
    tapak(g, t, persegi(-22.5, -21, 22.5, 19), 0.15, "BG_Ubin")
    objek("Gedung", g, akar)


def gedung_kantor(t):
    akar = akar_bangunan("Gedung_Kantor", lantai=8, tinggi_lantai=4.0)
    g = Geo()
    L, z0, n = 4.0, 5.0, 7
    x0, x1, y0, y1 = -20, 20, -9, 9
    P = persegi(x0, y0, x1, y1)
    Z = z0 + n * L
    M = muka_semua(g, t, P, 0)
    for i, m in enumerate(M):
        us0 = 8.4 if i == 0 else 0.6
        # pita jendela menerus dan pita dinding putih
        lb = [(us0, m.L - 0.6, z0 + L * k + 1.0, z0 + L * k + 3.0) for k in range(n)]
        m.dinding(lb, z0, Z + 1.2, "BG_Dinding", 0.35, "BG_Kusen_Gelap", selalu=True)
        for a, b, c, d in lb:
            nk = max(1, round((b - a) / 1.45))
            w = (b - a) / nk
            sat = [(5, jendela(t, w, d - c, 0.30, (1, 1), "BG_Kusen_Gelap", "BG_Kaca", 0.035, 0)), (2, jendela(t, w, d - c, 0.30, (1, 1), "BG_Kusen_Gelap", "BG_Kaca", 0.035, 0, 0.45)), (1, jendela(t, w, d - c, 0.30, (1, 1), "BG_Kusen_Gelap", "BG_Kaca_Dua", 0.035, 0, 0.2))]
            if t == SEDERHANA:
                m.g.bidang(m.titik(a, c, -0.3), m.titik(b, c, -0.3), m.titik(b, d, -0.3), m.titik(a, d, -0.3), "BG_Kaca")
            else:
                m.acak(sat, [(a + w * (j + 0.5), c) for j in range(nk)], int(c * 10) + i)
                m.balok(a, b, d, d + 0.10, 0, 0.55, "BG_Dinding").balok(a, b, d + 0.02, d + 0.07, 0.55, 0.60, "BG_Kusen_Gelap")
        if t:
            m.pasang(Geo().balok((-0.18, 0, 0), (0.18, Z - z0 + 0.6, 0.20), "BG_Dinding"), [(us0 + (m.L - us0 - 0.6) * j / 4, z0) for j in range(1, 4)] if i in (0, 2) else [])
    # inti tangga dan lift: bidang aksen dengan sirip
    g.lempeng(persegi(x0 - 0.5, y0 - 1.1, x0 + 7.6, y0 + 7), 0, Z + 4.4, "BG_Aksen")
    c = Muka(g, t, (x0 - 0.5, y0 - 1.1), (x0 + 7.6, y0 - 1.1), 0)
    c.balok(1.1, 3.0, z0 + 0.6, Z + 2.2, 0, 0.04, "BG_Kaca")
    if t:
        c.pasang(Geo().balok((0, 0, 0.0), (1.9, 0.10, 0.16), "BG_Kusen_Gelap"), [(1.1, v) for v in np.arange(z0 + 0.6, Z + 2.25, pilih(t, 9, 2.0, 1.0))])
        c.pasang(Geo().balok((-0.07, 0, 0), (0.07, Z + 1.8 - z0, 0.35), "BG_Dinding"), [(u, z0 + 0.6) for u in np.arange(3.9, 7.7, pilih(t, 9, 1.2, 0.6))])
        c.tulis("GRAHA KOTA", 4.05, Z + 3.35, 0.85, "BG_Putih", 0.10, 0.02, 6.8)
    # lantai dasar: kaca mundur, kolom, kanopi
    dalam = persegi(x0 + 1.6, y0 + 1.8, x1 - 1.2, y1 - 0.4)
    for i, m in enumerate(muka_semua(g, t, dalam, 0)):
        tirai_kaca(m, t, 0.3, 1, z0 - 0.3, 1.8, 0, ("BG_Kaca", "BG_Kaca_Dua"), rangka_="BG_Kusen_Gelap", tegak=0.08, datar=0.08, benih=7 + i, miring=0.003)
    g.lempeng(P, z0 - 0.25, z0, "BG_Dinding")
    for x in np.linspace(x0 + 9, x1 - 0.5, 5):
        for y in (y0 + 0.5, y1 - 0.5):
            g.silinder((x, y, 0.15), (x, y, z0 - 0.2), 0.36, "BG_Beton", pilih(t, 6, 14, 28))
    g.balok((-2, y0 - 6.0, 3.9), (11, y0 + 1.9, 4.3), "BG_Kusen_Gelap", 0.05 if t else 0)
    for x in (-1, 10):
        g.balok((x - 0.2, y0 - 5.6, 0.15), (x + 0.2, y0 - 5.2, 3.9), "BG_Kusen_Gelap")
    Muka(g, t, (0, y0 + 1.8), (10, y0 + 1.8)).pasang(pintu(t, 2.4, 2.7, 0.03, 2, "BG_Kusen_Gelap", "BG_Kusen_Gelap", "BG_Kaca_Dua"), [(3.0, 0.3), (6.0, 0.3)], 0.10)
    g.lempeng(P, Z - 0.05, Z + 0.1, "BG_Dak")
    parapet(g, P, Z + 1.1, 0.1, "BG_Dinding", 0.3, 0.05, t=t)
    parapet(g, P, Z + 0.1, 1.05, "BG_Dinding", 0.3, 0, t=t)
    # perlengkapan atap
    ruang_mesin(g, t, -6, -1, 3, 6, Z + 0.1, 3.4)
    if t:
        for x in (8, 12.5, 17):
            kotak_atap(g, t, (x, 3.5, Z + 0.1), (3.4, 2.6, 2.0))
        toren(g, t, (-9.5, 5, Z + 0.1), 0.95, 2.1, "BG_Toren", 1.0)
        for x, y in ((8, -1.5), (13, -1.5)):
            g.pipa([(x, y + 3.5, Z + 1.0), (x, y, Z + 1.0), (-1, y, Z + 1.0), (-1, 0, Z + 1.0)], 0.14, "BG_Logam", 8)
    antena(g, t, (-1.5, 3, Z + 3.5), 6)
    tapak(g, t, persegi(x0 - 4, y0 - 8, x1 + 3, y1 + 2.5), 0.15, "BG_Ubin")
    objek("Gedung", g, akar)


def balkon(t, w, d, h=1.05, mat="BG_Dinding", gaya="besi", kain=None, benih=0, ac=False):
    """Balkon: pelat, pagar tiga sisi, dan jemuran opsional. x tengah, y = 0 lantai, z keluar."""
    g = Geo().balok((-w / 2, -0.16, 0), (w / 2, 0, d), mat)
    M = A([1, 0, 0], [0, 0, 1], [0, -1, 0]).T @ np.eye(3)
    o = Geo()
    if t == SEDERHANA:
        o.tambah([(-w / 2, 0, -0.1), (w / 2, 0, -0.1), (w / 2, 0, h), (-w / 2, 0, h)], [(0, 1, 2, 3)], mat)
        g.gabung(o, A([1, 0, 0], [0, 0, 1], [0, -1, 0]), (0, 0, d + 0.01))
        return g
    jalur = [(-w / 2 + 0.04, d - 0.04 - (d - 0.04), 0), (-w / 2 + 0.04, d - 0.04, 0), (w / 2 - 0.04, d - 0.04, 0), (w / 2 - 0.04, 0, 0)]
    if gaya == "tembok":
        for a, b in (((-w / 2, 0, 0), (-w / 2 + 0.1, h * 0.8, d)), ((w / 2 - 0.1, 0, 0), (w / 2, h * 0.8, d)), ((-w / 2, 0, d - 0.1), (w / 2, h * 0.8, d))):
            g.balok(a, b, mat)
        g.balok((-w / 2, h * 0.92, d - 0.08), (w / 2, h, d - 0.03), "BG_Kusen_Gelap")
    else:
        pagar(o, t, jalur, h, gaya, jarak=0.14, r=0.014)
        g.gabung(o, A([1, 0, 0], [0, 0, 1], [0, 1, 0]))
    if kain is not None:
        rng = np.random.default_rng(benih)
        g.balok((-w / 2 + 0.05, h + 0.42, d - 0.22), (w / 2 - 0.05, h + 0.45, d - 0.19), "BG_Logam")
        x = -w / 2 + 0.25
        while x < w / 2 - 0.5:
            b, p = rng.uniform(0.35, 0.7), rng.uniform(0.5, 1.0)
            q = np.linspace(0, 1, pilih(t, 2, 2, 5))
            z = d - 0.205 + 0.03 * np.sin(q * 6 + benih)
            g.kisi(np.array([[(x + b * f, h + 0.44 - p * e, zz) for e in (0, 0.5, 1)] for f, zz in zip(q, z)]), f"GD_Kain_{rng.integers(6)}")
            x += b + 0.08
    if ac:
        g.gabung(ac_luar(t, 0.85), None, (w / 2 - 0.45, 0.02, 0.02))
    return g


def apartemen(t):
    akar = akar_bangunan("Apartemen", lantai=24, tinggi_lantai=3.1)
    g = Geo()
    L, z0, n = 3.1, 8.0, 24
    Z = z0 + n * L
    # dua sayap yang saling geser dihubungkan inti
    for k, (x0, y0, x1, y1, nn) in enumerate(((-17, -8, 1, 8, 24), (1, -5.5, 18, 10.5, 21))):
        P, z1 = persegi(x0, y0, x1, y1), z0 + nn * L
        for i, m in enumerate(muka_semua(g, t, P, z0)):
            if (k, i) in ((0, 1), (1, 3)):
                m.dinding([], 0, nn * L, "BG_Dinding")
                continue
            if i in (0, 2):
                nb = 3
                us = rata(nb, m.L, 0.5)
                bl = us + 1.35
                jd = us - 1.65
                lb = [(u - 1.2, u + 1.2, L * f + 0.08, L * f + 2.4) for f in range(nn) for u in bl] + [(u - 0.75, u + 0.75, L * f + 0.95, L * f + 2.4) for f in range(nn) for u in jd]
                m.dinding(lb, 0, nn * L, "BG_Dinding", 0.16)
                m.acak([(4, jendela(t, 2.4, 2.32, 0.14, (2, 1), "BG_Kusen_Gelap", "BG_Kaca", 0.05, 0)), (3, jendela(t, 2.4, 2.32, 0.14, (2, 1), "BG_Kusen_Gelap", "BG_Kaca", 0.05, 0, 0.55)), (1, jendela(t, 2.4, 2.32, 0.14, (2, 1), "BG_Kusen_Gelap", "BG_Kaca_Lampu", 0.05, 0))], [(u, L * f + 0.08) for f in range(nn) for u in bl], 5 + i + k)
                m.acak(var_jendela(t, 1.5, 1.45, kusen="BG_Kusen_Gelap", mat_ambang="BG_Dinding"), [(u, L * f + 0.95) for f in range(nn) for u in jd], 9 + i + k)
                if t == DETAIL:
                    bk = [(3, balkon(t, 2.9, 1.25, mat="BG_Dinding", gaya="kaca", ac=False)),
                          (2, balkon(t, 2.9, 1.25, mat="BG_Dinding", gaya="kaca", ac=True)),
                          (1, balkon(t, 2.9, 1.25, mat="BG_Dinding", gaya="kaca", kain=1, benih=4)),
                          (1, balkon(t, 2.9, 1.25, mat="BG_Dinding", gaya="kaca", kain=1, benih=9, ac=True))]
                    m.acak(bk, [(u, L * f) for f in range(nn) for u in bl], 3 + i)
                else:
                    bk = balkon(t, 2.9, 1.25, mat="BG_Dinding", gaya="tembok", ac=False)
                    m.pasang(bk, [(u, L * f) for f in range(nn) for u in bl])
                if t:  # lajur aksen tegak (AC hanya di detail, terpasang di balkon)
                    m.pasang(Geo().balok((-0.35, 0, 0), (0.35, nn * L + 1.6, 0.35), "GD_Bata_Muda" if k == 0 else "GD_Batu_Tua"), [(u - 0.14, 0) for u in us])
                else:
                    m.pasang(Geo().bidang((-0.35, 0, 0.04), (0.35, 0, 0.04), (0.35, nn * L, 0.04), (-0.35, nn * L, 0.04), "GD_Bata_Muda" if k == 0 else "GD_Batu_Tua"), [(u - 0.14, 0) for u in us])
            else:
                fasad(m, t, 0, L, nn, 4, 1.2, 1.35, 1.0, "BG_Dinding", var_jendela(t, 1.2, 1.35, kusen="BG_Kusen_Gelap", mat_ambang="BG_Dinding"), 1.0, benih=20 + k)
                m.balok(m.L / 2 - 0.5, m.L / 2 + 0.5, 0, nn * L + 1.6, 0, 0.12, "GD_Bata_Muda" if k == 0 else "GD_Batu_Tua")
            if t == DETAIL:
                m.pasang(Geo().balok((0, -0.05, 0), (m.L, 0.05, 0.05), "BG_Dinding_Dua"), [(0, L * f) for f in range(0, nn + 1, 3)])
        g.lempeng(P, z1 - 0.05, z1, "BG_Dak")
        parapet(g, P, z1, 1.2, "BG_Dinding", 0.2, 0.08, t=t)
        # mahkota: kerangka pergola beton
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        ruang_mesin(g, t, cx - 4, cy - 3, cx + 4, cy + 3, z1, 3.2, "BG_Dinding")
        for sx in (-1, 1):
            for sy in (-1, 1):
                g.balok((cx + sx * 6.6 - 0.25, cy + sy * 5.6 - 0.25, z1), (cx + sx * 6.6 + 0.25, cy + sy * 5.6 + 0.25, z1 + 5.0), "GD_Bata_Muda" if k == 0 else "GD_Batu_Tua")
        for sy in (-1, 1):
            g.balok((cx - 7.4, cy + sy * 5.6 - 0.25, z1 + 5.0), (cx + 7.4, cy + sy * 5.6 + 0.25, z1 + 5.5), "BG_Dinding")
        if t:
            for x in np.arange(cx - 7, cx + 7.1, pilih(t, 9, 2.0, 1.0)):
                g.balok((x - 0.1, cy - 6.2, z1 + 5.5), (x + 0.1, cy + 6.2, z1 + 5.8), "BG_Dinding")
            toren(g, t, (cx - 6, cy + 1, z1), 0.9, 1.9, "BG_Toren_Biru", 0.5)
            toren(g, t, (cx + 6, cy + 1, z1), 0.9, 1.9, "BG_Toren_Biru", 0.5)
    # podium: lobi, ritel, dan parkir berkisi
    P = persegi(-22, -14, 23, 14)
    for i, m in enumerate(muka_semua(g, t, P, 0)):
        nb = round(m.L / 5.6)
        us, w = rata(nb, m.L), m.L / nb - 0.9
        m.dinding([(u - w / 2, u + w / 2, 0.3, 3.7) for u in us] + [(u - w / 2, u + w / 2, 4.7, 7.0) for u in us], 0, 8.0, "BG_Dinding_Dua", 0.35)
        m.pasang(jendela(t, w, 3.4, 0.3, (3, 1), "BG_Kusen_Gelap", "BG_Kaca_Dua", 0.06, 0), [(u, 0.3) for u in us])
        m.pasang(Geo().bidang((-w / 2, 0, -0.34), (w / 2, 0, -0.34), (w / 2, 2.3, -0.34), (-w / 2, 2.3, -0.34), "BG_Gelap"), [(u, 4.7) for u in us]) if t else m.pasang(Geo().bidang((-w / 2, 0, 0.05), (w / 2, 0, 0.05), (w / 2, 2.3, 0.05), (-w / 2, 2.3, 0.05), "BG_Gelap"), [(u, 4.7) for u in us])
        if t:
            k = round(w / pilih(t, 9, 0.7, 0.32))
            m.pasang(Geo().balok((-0.05, 0, -0.15), (0.05, 2.3, 0.05), "GD_Bata_Muda"), [(u - w / 2 + w * (j + 0.5) / k, 4.7) for u in us for j in range(k)])
            m.balok(-0.1, m.L + 0.1, 3.95, 4.2, 0, 0.25, "BG_Dinding")
    g.lempeng(P, 7.95, 8.0, "BG_Paving")
    parapet(g, P, 8.0, 1.1, "BG_Dinding", 0.25, 0.06, t=t)
    if t:  # kolam dan taman di atap podium
        g.balok((4, -13, 8.0), (20, -8.2, 8.35), "BG_Ubin")
        g.bidang((4.5, -12.6, 8.37), (19.5, -12.6, 8.37), (19.5, -8.6, 8.37), (4.5, -8.6, 8.37), "BG_Kolam", None)
        for i, x in enumerate(np.linspace(-20.5, 0, 9)):
            semak(g, t, (x, -12.8, 8.0), 0.7 + 0.15 * (i % 2), ("BG_Daun", "BG_Daun_Dua")[i % 2], i)
    g.balok((-6, -18.5, 3.9), (6, -13.9, 4.3), "BG_Kusen_Gelap", 0.05 if t else 0)
    for x in (-5.4, 5.4):
        g.silinder((x, -17.9, 0.1), (x, -17.9, 3.9), 0.22, "BG_Logam", pilih(t, 6, 12, 20))
    if t:
        Muka(g, t, (-6, -18.5), (6, -18.5)).tulis("APARTEMEN KOTA RAYA", 6, 4.72, 0.6, "BG_Putih", 0.08, -0.25, 11)
    tapak(g, t, persegi(-25, -20, 26, 16.5), 0.12, "BG_Ubin")
    objek("Gedung", g, akar)


bahan("BG_Kolam", "#4fb3cf", 0.05)


def rusun(t):
    akar = akar_bangunan("Rusun", lantai=6, tinggi_lantai=3.0)
    g = Geo()
    L, z0, n = 3.0, 3.4, 5
    Z = z0 + n * L
    warna = ("BG_Dinding", "GD_Oranye", "BG_Dinding", "GD_Biru_Muda", "BG_Dinding", "GD_Oranye", "BG_Dinding")
    x0, x1, y0, y1 = -28.0, 28.0, -6.5, 6.5
    for s, (a, b) in enumerate((((x0, y0), (x1, y0)), ((x1, y1), (x0, y1)))):
        m = Muka(g, t, a, b, z0)
        ub = m.L / 14
        for k in range(14):  # tiap unit: balkon, pintu balkon, jendela
            u = ub * k
            lb = [(u + 0.45, u + 1.35, L * f + 0.06, L * f + 2.15) for f in range(n)] + [(u + 1.75, u + 3.45, L * f + 0.85, L * f + 2.15) for f in range(n)]
            m.dinding(lb, 0, n * L, warna[(k // 2) % 7], 0.15, u0=u, u1=u + ub)
        U = np.arange(14) * ub
        m.acak([(1, pintu(t, 0.9, 2.09, 0.12, 1, "BG_Kayu", "BG_Kusen")), (1, pintu(t, 0.9, 2.09, 0.12, 1, "GD_Biru_Muda", "BG_Kusen"))], [(u + 0.9, L * f + 0.06) for f in range(n) for u in U], 3)
        m.acak(var_jendela(t, 1.7, 1.3, bagi=(3, 1)), [(u + 2.6, L * f + 0.85) for f in range(n) for u in U], 4)
        if t == DETAIL:
            bk = [(2, balkon(t, 3.3, 1.2, 1.0, "BG_Dinding_Dua", "tembok" if s else "besi", ac=False)),
                  (2, balkon(t, 3.3, 1.2, 1.0, "BG_Dinding_Dua", "tembok" if s else "besi", ac=True))] + [(1, balkon(t, 3.3, 1.2, 1.0, "BG_Dinding_Dua", "tembok" if s else "besi", 1, i, i % 2 == 0)) for i in range(3)]
            m.acak(bk, [(u + ub / 2, L * f) for f in range(n) for u in U], 11 + s)
        else:
            m.pasang(balkon(t, 3.3, 1.2, 1.0, "BG_Dinding_Dua", "tembok", ac=False), [(u + ub / 2, L * f) for f in range(n) for u in U])
        if t:
            m.pasang(Geo().balok((-0.12, 0, 0), (0.12, n * L + 0.6, 0.30), "BG_Dinding"), [(u, 0) for u in [*U, m.L]])
    for i, (a, b) in enumerate((((x1, y0), (x1, y1)), ((x0, y1), (x0, y0)))):
        m = Muka(g, t, a, b, z0)
        m.dinding([(m.L / 2 - 1.0, m.L / 2 + 1.0, L * f + 0.9, L * f + 2.3) for f in range(n)], 0, n * L, "GD_Oranye" if i else "GD_Biru_Muda", 0.2)
        # rooster tangga
        r = Geo()
        k = pilih(t, 1, 3, 6)
        r.bidang((-1.0, 0, -0.2), (1.0, 0, -0.2), (1.0, 1.4, -0.2), (-1.0, 1.4, -0.2), "BG_Gelap") if t else r.bidang((-1.0, 0, 0.05), (1.0, 0, 0.05), (1.0, 1.4, 0.05), (-1.0, 1.4, 0.05), "BG_Gelap")
        if t:
            for j in range(1, k):
                r.balok((-1.0 + 2.0 * j / k - 0.03, 0, -0.14), (-1.0 + 2.0 * j / k + 0.03, 1.4, -0.02), "BG_Dinding")
            for j in range(1, k * 2 // 3):
                r.balok((-1.0, 1.4 * j / (k * 2 // 3) - 0.03, -0.14), (1.0, 1.4 * j / (k * 2 // 3) + 0.03, -0.02), "BG_Dinding")
        m.pasang(r, [(m.L / 2, L * f + 0.9) for f in range(n)])
        if t:
            m.tulis("AB"[i], m.L / 2, n * L - 0.2, 1.5, "BG_Putih", 0.05, 0.0)
    P = persegi(x0, y0, x1, y1)
    # lantai dasar terbuka bertiang (parkir motor)
    g.lempeng(P, z0 - 0.35, z0, "BG_Beton")
    for x in np.linspace(x0 + 0.4, x1 - 0.4, 15):
        for y in (y0 + 0.4, 0, y1 - 0.4):
            g.balok((x - 0.22, y - 0.22, 0.1), (x + 0.22, y + 0.22, z0 - 0.35), "BG_Beton")
    for x in (-14, 14):
        g.lempeng(persegi(x - 2.6, y0 + 1.2, x + 2.6, y1 - 1.2), 0.1, z0 - 0.35, "BG_Dinding_Dua")
        Muka(g, t, (x - 2.6, y0 + 1.2), (x + 2.6, y0 + 1.2)).pasang(pintu(t, 1.6, 2.2, 0.02, 2, "BG_Kusen_Gelap", "BG_Kusen", "BG_Kaca"), [(2.6, 0.1)], 0.10)
    # atap pelana landai dan tangki air
    if t:
        pelana(g, t, x0, y0, x1, y1, Z, 16, 1.5, 0.8, "BG_Seng", "BG_Dinding", rinci=False)
        g.lempeng(P, Z - 0.05, Z, "BG_Dak")
    else:
        pelana(g, t, x0, y0, x1, y1, Z, 16, 1.5, 0.8, "BG_Seng", "BG_Dinding")
    for x in (-14, 14):
        g.lempeng(persegi(x - 2.8, -2.4, x + 2.8, 2.4), Z, Z + 3.6, "BG_Dinding")
        g.lempeng(persegi(x - 3.1, -2.7, x + 3.1, 2.7), Z + 3.6, Z + 3.75, "BG_Beton")
        for d in (-1.3, 1.3):
            toren(g, t, (x + d, 0, Z + 3.75), 0.85, 1.8, "BG_Toren")
    tapak(g, t, persegi(x0 - 2, y0 - 3, x1 + 2, y1 + 3), 0.1, "BG_Paving")
    objek("Gedung", g, akar)


def hotel(t):
    akar = akar_bangunan("Hotel", lantai=14, tinggi_lantai=3.3)
    g = Geo()
    L, z0, n = 3.3, 9.0, 12
    Z = z0 + n * L
    # muka melengkung cekung ke arah jalan
    k = 11
    R, a = 46.0, np.radians(np.linspace(-27, 27, k + 1))
    dp = np.c_[R * np.sin(a), -R + R * 0 + 0 * a] * 0 + np.c_[R * np.sin(a), 39.0 - R * np.cos(a)]
    bl = np.c_[(R - 13) * np.sin(a[::-1]), 39.0 - (R - 13) * np.cos(a[::-1])]
    P = np.vstack([dp, bl])
    rr = len(P)
    kamar = [(5, jendela(t, 2.5, 2.1, 0.32, (2, 1), "BG_Kusen_Gelap", "BG_Kaca", 0.05, 0)), (3, jendela(t, 2.5, 2.1, 0.32, (2, 1), "BG_Kusen_Gelap", "BG_Kaca", 0.05, 0, 0.5)), (1, jendela(t, 2.5, 2.1, 0.32, (2, 1), "BG_Kusen_Gelap", "BG_Kaca_Lampu", 0.05, 0))]
    kecil = var_jendela(t, 1.5, 1.6, kusen="BG_Kusen_Gelap", mat_ambang="GD_Batu")
    for i, m in enumerate(muka_semua(g, t, P, z0)):
        if i < k:
            fasad(m, t, 0, L, n, 1, 2.5, 2.1, 0.7, "GD_Batu", kamar, 0, 0.32, 30 + i)
            if t:
                bk = Geo()
                bingkai(bk, -1.42, -0.14, 1.42, 2.24, 0.17, 0.16, 0.16, "BG_Dinding")
                bk.balok((-1.42, -0.14, 0), (-1.41, 2.24, 0.16), "BG_Dinding").balok((1.41, -0.14, 0), (1.42, 2.24, 0.16), "BG_Dinding").balok((-1.42, 2.23, 0), (1.42, 2.24, 0.16), "BG_Dinding").balok((-1.42, -0.14, 0), (1.42, -0.13, 0.16), "BG_Dinding")
                m.pasang(bk, [(m.L / 2, L * f + 0.7) for f in range(n)])
                m.pasang(Geo().balok((-0.13, 0, 0), (0.13, n * L + 1.4, 0.38), "GD_Perunggu"), [(0, 0)] if i else [])
        elif k < i < rr - 1:
            fasad(m, t, 0, L, n, 1, 1.5, 1.6, 0.9, "GD_Batu_Tua", kecil, 0, 0.16, 60 + i)
        else:
            m.dinding([(m.L / 2 - 0.7, m.L / 2 + 0.7, L * f + 0.6, L * f + 2.8) for f in range(n)], 0, n * L, "GD_Batu", 0.2)
            m.pasang(jendela(t, 1.4, 2.2, 0.18, (1, 2), "BG_Kusen_Gelap", "BG_Kaca", 0.05, 0), [(m.L / 2, L * f + 0.6) for f in range(n)])
    g.lempeng(P, Z - 0.05, Z, "BG_Dak")
    parapet(g, P, Z, 1.5, "GD_Batu", 0.3, 0.12, t=t)
    # mahkota dan papan nama
    q = np.vstack([np.c_[(R - 3) * np.sin(a[3:9]), 39 - (R - 3) * np.cos(a[3:9])], np.c_[(R - 10) * np.sin(a[3:9][::-1]), 39 - (R - 10) * np.cos(a[3:9][::-1])]])
    for i, m in enumerate(muka_semua(g, t, q, Z)):
        tirai_kaca(m, t, 0, 1, 4.6, 1.5, 0.8, benih=i, miring=0.004) if i < 5 else m.dinding([], 0, 4.6, "GD_Batu_Tua")
    g.lempeng(q, Z + 4.6, Z + 5.1, "BG_Dinding")
    s = Muka(g, t, q[1], q[4], Z + 5.1)
    if t:
        s.tulis("HOTEL NUSANTARA", s.L / 2, 1.15, 1.7, "BG_Kuning", 0.25, 0.1, s.L * 1.25)
        for u in np.linspace(0.5, s.L - 0.5, 7):
            s.balok(u - 0.04, u + 0.04, 0, 0.6, 0.0, 0.08, "BG_Logam_Gelap")
        kotak_atap(g, t, (-15.5, 2.6, Z), (3.4, 2.6, 2.0))
        kotak_atap(g, t, (15.5, 2.6, Z), (3.4, 2.6, 2.0))
    else:
        s.balok(1, s.L - 1, 0.2, 1.8, 0, 0.2, "BG_Kuning")
    # podium: lobi tinggi, balairung, dan kanopi drop-off
    PD = persegi(-26, -13.5, 26, 12)
    for i, m in enumerate(muka_semua(g, t, PD, 0)):
        nb = round(m.L / 5.2)
        us, w = rata(nb, m.L), m.L / nb - 0.8
        m.dinding([(u - w / 2, u + w / 2, 0.4, 6.8) for u in us], 0, z0, "GD_Batu", 0.6, "GD_Batu_Tua")
        m.acak([(1, jendela(t, w, 6.4, 0.55, (3, 4), "GD_Perunggu", "BG_Kaca_Dua", 0.07, 0)), (1, jendela(t, w, 6.4, 0.55, (3, 4), "GD_Perunggu", "BG_Kaca", 0.07, 0))], [(u, 0.4) for u in us], i)
        if t:
            m.balok(-0.15, m.L + 0.15, 7.3, 7.6, 0, 0.25, "GD_Perunggu").balok(-0.2, m.L + 0.2, 8.6, z0, 0, 0.3, "BG_Dinding")
    g.lempeng(PD, z0 - 0.05, z0, "BG_Dak")
    parapet(g, PD, z0, 0.9, "BG_Dinding", 0.25, 0.05, t=t)
    e = np.radians(np.linspace(180, 360, pilih(t, 7, 13, 25)))
    kn = np.vstack([[(9.5, -13.4)], np.c_[-9.5 * np.cos(e[::-1]) * 1.0, -13.4 + 7.5 * np.sin(e[::-1])], [(-9.5, -13.4)]])
    kn = np.c_[9.5 * np.cos(e), -13.4 + 7.5 * np.sin(e)]
    g.lempeng(kn, 5.0, 5.55, "BG_Dinding", mat_sisi="GD_Perunggu")
    for x, y in ((-6.6, -17.6), (6.6, -17.6), (-2.4, -20.0), (2.4, -20.0)):
        g.silinder((x, y, 0.1), (x, y, 5.0), 0.30, "GD_Batu", pilih(t, 6, 14, 28))
        if t:
            g.silinder((x, y, 0.1), (x, y, 0.5), 0.42, "GD_Perunggu", pilih(t, 6, 14, 28)).silinder((x, y, 4.7), (x, y, 5.0), 0.42, "GD_Perunggu", pilih(t, 6, 14, 28), 0.5)
    f = Muka(g, t, (-26, -13.5), (26, -13.5))
    f.pasang(pintu(t, 3.4, 3.2, 0.05, 4, "GD_Perunggu", "GD_Perunggu", "BG_Kaca_Dua"), [(26, 0.4)], -0.35)
    if t:
        for x in (-22, -17.5, 17.5, 22):
            g.balok((x - 1.6, -15.6, 0.1), (x + 1.6, -14.4, 0.6), "GD_Batu_Tua", 0.03)
            for d in (-1.0, 0, 1.0):
                semak(g, t, (x + d, -15.0, 0.55), 0.55, benih=int(x + d * 3) + 40)
    tapak(g, t, persegi(-29, -23, 29, 14.5), 0.1, "BG_Ubin")
    objek("Gedung", g, akar)
