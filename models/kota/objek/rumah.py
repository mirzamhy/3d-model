"""rumah.py: rumah tinggal (minimalis dua lantai, tipe 36, rumah kampung, joglo, panggung). Muka -Y."""
from bangunan import *
from gedung import balkon, var_jendela
from umum import atap_joglo

bahan("RM_Abu", "#6d7276", 0.8, tekstur="plester", ubin=3.0)
bahan("RM_Krem", "#efe3c8", 0.88, tekstur="plester", ubin=3.0)
bahan("RM_Hijau", "#b9d1a5", 0.88, tekstur="plester", ubin=3.0)
bahan("RM_Biru", "#a9c9d8", 0.88, tekstur="plester", ubin=3.0)
bahan("RM_Genteng_Abu", "#555b61", 0.62)
bahan("RM_Genteng_Abu_B", "#4b5157", 0.62)
bahan("RM_Genteng_Abu_C", "#60676d", 0.62)
bahan("RM_Genteng_Tua", "#a85239", 0.88, tekstur="genteng_tua", ubin=2.88, timbul=0.70)
bahan("RM_Genteng_Tua_B", "#96452f", 0.9, tekstur="genteng_tua", ubin=2.88, timbul=0.70)
bahan("RM_Genteng_Tua_C", "#b86146", 0.88, tekstur="genteng_tua", ubin=2.88, timbul=0.70)
bahan("RM_Papan", "#a87446", 0.75, tekstur="kayu", ubin=1.2)
bahan("RM_Papan_Biru", "#5f9bb0", 0.75, tekstur="kayu", ubin=1.2)
bahan("RM_Gedek", "#c6a56c", 0.85, tekstur="gedek", ubin=0.4)
bahan("RM_Rumbia", "#a08a5c", 0.95, tekstur="rumbia", ubin=1.2)
bahan("RM_Polikarbonat", "#8fb7c9", 0.2, alpha=0.55, dua_sisi=True)
bahan("RM_Gerabah", "#a8573a", 0.85)
ABU = ("RM_Genteng_Abu", "RM_Genteng_Abu_B", "RM_Genteng_Abu_C")
TUA = ("RM_Genteng_Tua", "RM_Genteng_Tua_B", "RM_Genteng_Tua_C")


def gerbang_geser(akar, t, c, w, h, mat="BG_Kusen_Gelap", panel=None, nama="Gerbang", maks=None):
    """Gerbang dorong beroda; tengah bawah di c, geser sepanjang x."""
    q = Geo()
    for z in (0.06, h - 0.06):
        q.balok((-w / 2, -0.025, z), (w / 2, 0.025, z + 0.06), mat)
    for x in np.linspace(-w / 2 + 0.03, w / 2 - 0.03, pilih(t, 6, 12, max(8, int(w / 0.12)))):
        q.balok((x - 0.014, -0.014, 0.06), (x + 0.014, 0.014, h), mat)
    if panel:
        q.balok((-w / 2, -0.012, 0.12), (w / 2, 0.012, h * 0.5), panel)
    if t:
        for x in (-w / 2 + 0.3, w / 2 - 0.3):
            q.silinder((x, -0.02, 0.045), (x, 0.02, 0.045), 0.045, "BG_Logam", pilih(t, 0, 10, 16))
    objek(nama, q, akar, c, gerak="geser", sumbu="x", maks=w * 0.92 if maks is None else maks, fungsi="gerbang")


def pot(g, t, c, r=0.22, mat="RM_Gerabah", benih=1):
    g.bubut([(0, 0), (r * 0.7, 0), (r, r * 1.5), (r * 1.08, r * 1.5), (r * 1.08, r * 1.7), (r * 0.85, r * 1.7), (r * 0.8, r * 1.45), (0, r * 1.45)], mat, pilih(t, 6, 10, 20), c)
    semak(g, t, (c[0], c[1], c[2] + r * 1.35), r * 1.7, ("BG_Daun", "BG_Daun_Dua")[benih % 2], benih)


def rumah_minimalis(t):
    akar = akar_bangunan("Rumah_Minimalis", lantai=2, tinggi_lantai=3.2)
    g = Geo()
    z, L = 0.25, 3.2
    # tapak: halaman, jalur mobil
    tapak(g, t, persegi(-4.6, -5.6, 4.6, 11.2), 0.08, "BG_Paving")
    g.lempeng(persegi(0.1, -5.2, 4.35, -1.6), 0.08, 0.16, "BG_Rumput", mat_sisi="BG_Beton")
    g.lempeng(persegi(-4.2, -0.2, 4.2, 10.6), 0.08, z, "BG_Ubin", mat_sisi="BG_Beton")
    # lantai bawah
    P = persegi(-4, 0, 4, 10)
    M = muka_semua(g, t, P, z)
    f = M[0]
    f.dinding([(0.5, 1.6, 0.001, 2.4), (1.9, 3.3, 0.5, 2.3)], 0, L, "BG_Dinding", 0.16, u1=4.3)
    f.dinding([(5.0, 7.5, 0.35, 2.5)], 0, L, "BG_Batu_Alam", 0.2, "BG_Dinding", u0=4.3, n=0.06)
    f.pasang(pintu(t, 1.1, 2.4, 0.1, 1, "BG_Kayu", "BG_Kusen_Gelap", panel=5), [(1.05, 0)])
    f.pasang(jendela(t, 1.4, 1.8, 0.1, (2, 1), "BG_Kusen_Gelap", "BG_Kaca", 0.05, 0.05), [(2.6, 0.5)])
    f.pasang(jendela(t, 2.5, 2.15, 0.16, (3, 1), "BG_Kusen_Gelap", "BG_Kaca", 0.055, 0.05, 0.0), [(6.25, 0.35)], 0.06)
    # lantai atas: kotak putih menjorok dan kotak abu-abu dengan balkon
    za = z + L
    A_ = persegi(-4.0, -0.9, 0.9, 10.0)
    B_ = persegi(0.9, 1.3, 4.0, 10.0)
    ha, hb = 3.0, 3.7
    ma, mb = muka_semua(g, t, A_, za), muka_semua(g, t, B_, za)
    ma[0].dinding([(0.55, 3.0, 0.75, 2.35)], -0.1, ha, "BG_Dinding", 0.2)
    ma[0].pasang(jendela(t, 2.45, 1.6, 0.14, (3, 1), "BG_Kusen_Gelap", "BG_Kaca", 0.05, 0.0, 0.3), [(1.775, 0.75)])
    if t:  # bingkai menonjol dan kisi kayu
        k = Geo()
        bingkai(k, -1.42, -0.2, 1.42, 1.8, 0.18, 0.28, 0.28, "RM_Abu")
        for a, b in (((-1.42, -0.2, 0), (-1.41, 1.8, 0.28)), ((1.41, -0.2, 0), (1.42, 1.8, 0.28)), ((-1.42, 1.79, 0), (1.42, 1.8, 0.28)), ((-1.42, -0.2, 0), (1.42, -0.19, 0.28))):
            k.balok(a, b, "RM_Abu")
        ma[0].pasang(k, [(1.775, 0.75)])
        n = pilih(t, 0, 7, 13)
        ma[0].pasang(Geo().balok((-0.022, 0, 0.02), (0.022, ha + 0.1, 0.09), "BG_Kayu"), [(3.45 + 1.3 * i / (n - 1), -0.1) for i in range(n)])
    else:
        ma[0].balok(3.4, 4.8, -0.1, ha, 0, 0.05, "BG_Kayu")
    g.lempeng(persegi(-4.0, -0.9, 0.9, 0.0), za - 0.1, za - 0.02, "BG_Dinding")
    mb[0].dinding([(0.5, 2.6, 0.001, 2.35)], 0, hb, "RM_Abu", 0.16)
    mb[0].pasang(jendela(t, 2.1, 2.35, 0.12, (2, 1), "BG_Kusen_Gelap", "BG_Kaca", 0.055, 0), [(1.55, 0)])
    if t:
        mb[0].balok(0.2, 2.95, 2.62, 2.74, 0, 0.8, "BG_Kayu").balok(0.35, 0.75, 2.52, 2.62, 0.3, 0.45, "BG_Lampu")
    g.balok((0.9, -0.05, za - 0.16), (4.0, 1.3, za), "BG_Dinding")
    pagar(g, t, [(0.95, 0.03, za), (3.95, 0.03, za), (3.95, 1.3, za)], 1.0, "kaca", "BG_Kusen_Gelap", r=0.016)
    for m, h, w in ((ma[3], ha, "BG_Dinding"), (ma[2], ha, "BG_Dinding"), (mb[1], hb, "RM_Abu"), (mb[2], hb, "RM_Abu")):
        us = rata(3 if m.L > 6 else 1, m.L, 0.5)
        m.dinding([(u - 0.5, u + 0.5, 0.95, 2.25) for u in us], 0, h, w, 0.14)
        m.pasang(jendela(t, 1.0, 1.3, 0.1, (2, 1), "BG_Kusen_Gelap", "BG_Kaca", 0.05, 0.04), [(u, 0.95) for u in us])
    ma[1].dinding([], ha - 0.01, ha, "BG_Dinding")
    mb[3].dinding([], 0, hb, "RM_Abu")
    for i in (1, 2, 3):
        us = rata(2, M[i].L, 1.2)
        M[i].dinding([(u - 0.5, u + 0.5, 1.1, 2.3) for u in us], 0, L, "BG_Dinding", 0.14)
        M[i].pasang(jendela(t, 1.0, 1.2, 0.1, (2, 1), "BG_Kusen_Gelap", "BG_Kaca", 0.05, 0.04), [(u, 1.1) for u in us])
    # atap
    pelana(g, t, -4.0, -0.9, 0.9, 10.0, za + ha, 32, 0.45, 0.35, ABU, "BG_Dinding", "y", "RM_Genteng_Abu_B", lebar=0.3, baris=0.3)
    g.lempeng(B_, za + hb - 0.35, za + hb - 0.3, "BG_Dak")
    parapet(g, B_, za + hb - 0.3, 0.3, "RM_Abu", 0.14, 0.03, t=t)
    toren(g, t, (3.0, 8.6, za + hb - 0.3), 0.5, 1.15, "BG_Toren", 0.45)
    # kanopi mobil
    for x in (-3.95, -0.15):
        g.balok((x - 0.05, -4.7, 0.08), (x + 0.05, -4.6, 2.75), "BG_Kusen_Gelap")
    for y in (-4.65, -0.95) if t else (-4.65,):
        g.balok((-4.0, y - 0.05, 2.68), (-0.1, y + 0.05, 2.8), "BG_Kusen_Gelap")
    for x in np.linspace(-3.95, -0.15, pilih(t, 2, 4, 6)):
        g.balok((x - 0.03, -4.7, 2.72), (x + 0.03, 0.0, 2.82), "BG_Kusen_Gelap")
    g.balok((-4.15, -4.95, 2.83), (0.05, -0.02 if False else -0.9, 2.86), "RM_Polikarbonat" if t else "BG_Kaca_C")
    # pagar depan
    f = Muka(g, t, (-4.5, -5.5), (4.5, -5.5), 0.08)
    f.balok(4.75, 9.0, 0, 0.75, -0.16, 0, "BG_Batu_Alam").balok(4.3, 4.75, 0, 1.75, -0.24, 0.04, "RM_Abu", 0.02 if t else 0).balok(0, 0.25, 0, 1.75, -0.24, 0.04, "RM_Abu").balok(8.75, 9.0, 0, 1.75, -0.24, 0.04, "RM_Abu")
    f.balok(4.75, 8.75, 1.5, 1.56, -0.11, -0.05, "BG_Kusen_Gelap")
    f.pasang(Geo().balok((-0.014, 0, -0.10), (0.014, 0.76, -0.06), "BG_Kusen_Gelap"), [(u, 0.75) for u in np.arange(4.9, 8.75, pilih(t, 0.9, 0.24, 0.13))])
    if t:
        f.balok(4.42, 4.62, 1.2, 1.36, 0.04, 0.05, "BG_Putih").tulis("17", 4.52, 1.28, 0.1, "BG_Kusen_Gelap", 0.006, 0.05).balok(4.40, 4.65, 1.75, 1.95, -0.22, 0.02, "BG_Lampu", 0.02)
        for i, x in enumerate((1.0, 1.9, 2.8, 3.7)):
            semak(g, t, (x, -5.0, 0.12), 0.34, ("BG_Daun", "BG_Daun_Dua")[i % 2], i)
        for i in range(4):
            g.lempeng(bulat(kotak2(0.7, 0.34, 0.75, -4.6 + i * 0.75), 0.06, 2), 0.16, 0.19, "BG_Beton")
        for i, x in enumerate((0.55, 3.95)):
            pot(g, t, (x, -0.45, 0.08), 0.2, "RM_Abu", i + 3)
        M[3].pasang(ac_luar(t, 0.85), [(3.0, 2.4)])
        ma[3].pasang(ac_luar(t, 0.85), [(8.9, 0.15)])
        f = Muka(g, t, (-4, 0), (4, 0), z)
        f.balok(0.18, 0.42, 1.3, 1.7, 0, 0.08, "BG_Putih", 0.01).balok(1.0, 1.1, 2.55, 2.75, 0, 0.1, "BG_Lampu", 0.01)
    objek("Bangunan", g, akar)
    gerbang_geser(akar, t, (-2.3, -5.30, 0.08), 4.0, 1.6, panel="BG_Kayu", maks=3.9)


def rumah_tipe36(t):
    akar = akar_bangunan("Rumah_Tipe_36", lantai=1)
    g = Geo()
    z, H = 0.3, 3.0
    tapak(g, t, persegi(-4.0, -5.0, 4.0, 8.2), 0.08, "BG_Paving")
    g.lempeng(persegi(-3.8, -4.7, -0.2, -1.8), 0.08, 0.15, "BG_Rumput", mat_sisi="BG_Beton")
    g.lempeng(persegi(-3.2, -1.7, 3.2, 7.2), 0.08, z, "BG_Keramik", mat_sisi="BG_Beton")
    # badan: ruang tamu maju di kiri, teras di kanan
    P = np.array([(-3, -1.5), (0.2, -1.5), (0.2, 0.0), (3, 0.0), (3, 7), (-3, 7)], float)
    M = muka_semua(g, t, P, z)
    M[0].dinding([(0.85, 2.35, 0.75, 2.2)], 0, H, "RM_Krem", 0.14)
    M[0].pasang(jendela(t, 1.5, 1.45, 0.1, (3, 1), "BG_Kusen", "BG_Kaca", 0.055, 0.06, atas=0.0), [(1.6, 0.75)])
    M[0].balok(0, M[0].L, 0, 0.6, 0, 0.03, "BG_Batu_Alam")
    M[1].dinding([], 0, H, "RM_Krem")
    M[2].dinding([(0.35, 1.3, 0.001, 2.15), (1.6, 2.5, 0.75, 2.15)], 0, H, "RM_Krem", 0.14)
    M[2].pasang(pintu(t, 0.95, 2.15, 0.1, 1, "BG_Kayu", "BG_Kusen"), [(0.825, 0)]).pasang(jendela(t, 0.9, 1.4, 0.1, (2, 1), "BG_Kusen", "BG_Kaca", 0.05, 0.05), [(2.05, 0.75)])
    for i in (3, 4, 5):
        us = rata(2, M[i].L, 0.8)
        M[i].dinding([(u - 0.55, u + 0.55, 0.95, 2.15) for u in us], 0, H, "RM_Krem", 0.14)
        M[i].pasang(jendela(t, 1.1, 1.2, 0.1, (2, 1), "BG_Kusen", "BG_Kaca", 0.05, 0.05), [(u, 0.95) for u in us])
    zr = pelana(g, t, -3, 0, 3, 7, z + H, 34, 0.75, 0.35, arah="x", gevel="RM_Krem")
    pelana(g, t, -3, -1.5, 0.2, 3.0, z + H, 34, 0.35, 0.55, arah="y", gevel="RM_Krem")
    m = Muka(g, t, (-3, -1.5), (0.2, -1.5), z)
    if t:
        m.pasang(Geo().silinder((0, 0, 0), (0, 0, 0.04), 0.26, "BG_Kusen", pilih(t, 0, 14, 24)).silinder((0, 0, 0.04), (0, 0, 0.05), 0.2, "BG_Gelap", pilih(t, 0, 14, 24)), [(1.6, H + 0.42)])
    for x in (2.85,):
        g.balok((x - 0.11, -1.5, z), (x + 0.11, -1.28, z + H - 0.5), "BG_Batu_Alam").balok((x - 0.09, -1.48, z + H - 0.5), (x + 0.09, -1.30, z + H - 0.05), "RM_Krem")
    atap_bidang(g, t, [(0.35, -2.1, z + H - 0.55), (3.4, -2.1, z + H - 0.55), (3.4, -0.3, z + H + 0.35), (0.35, -0.3, z + H + 0.35)], ("BG_Genteng", "BG_Genteng_B", "BG_Genteng_C"), benih=9)
    # pagar rendah, jemuran, toren
    f = Muka(g, t, (-3.9, -4.9), (3.9, -4.9), 0.08)
    f.balok(0, 3.9, 0, 0.55, -0.12, 0, "RM_Krem")
    for u in (0.12, 3.95, 7.68):
        f.balok(u - 0.14, u + 0.14, 0, 1.25, -0.2, 0.08, "RM_Krem").balok(u - 0.18, u + 0.18, 1.25, 1.31, -0.24, 0.12, "BG_Bubungan")
    f.balok(0.2, 3.85, 1.02, 1.07, -0.09, -0.04, "BG_Kusen_Gelap")
    f.pasang(Geo().balok((-0.012, 0, -0.08), (0.012, 0.5, -0.05), "BG_Kusen_Gelap"), [(u, 0.55) for u in np.arange(0.35, 3.8, pilih(t, 0.8, 0.24, 0.13))])
    toren(g, t, (2.2, 6.0, 0.08 + z), 0.45, 1.05, "BG_Toren_Biru", 0) if False else None
    if t:
        for i, x in enumerate((-3.4, -2.6, -1.8, -1.0)):
            semak(g, t, (x, -2.1, 0.12), 0.32, ("BG_Daun", "BG_Daun_Dua")[i % 2], i + 4)
        pot(g, t, (0.55, -1.15, z), 0.17, benih=1)
        pot(g, t, (0.95, -1.35, z), 0.14, benih=2)
        g.balok((1.5, -0.75, z + 0.36), (2.5, -0.3, z + 0.42), "BG_Kayu", 0.01)
        for x in (1.55, 2.45):
            g.balok((x - 0.03, -0.72, z), (x + 0.03, -0.33, z + 0.36), "BG_Kayu_Tua")
        Muka(g, t, (3, 0), (3, 7), z).pasang(ac_luar(t, 0.8), [(3.5, 2.3)])
    objek("Bangunan", g, akar)
    gerbang_geser(akar, t, (1.95, -4.72, 0.08), 3.6, 1.15, "BG_Kusen_Gelap", maks=3.4)


def daun_jendela(m, t, u, v, w, h, mat="BG_Kayu", buka=70):
    """Dua daun jendela kayu terbuka keluar di kiri dan kanan bukaan."""
    d = Geo().balok((0, 0, 0), (w / 2, h, 0.03), mat)
    if t:
        for y in (0.12, h - 0.18):
            d.balok((0.02, y, 0.03), (w / 2 - 0.02, y + 0.07, 0.045), mat)
        if t == DETAIL:
            for x in np.linspace(0, w / 2, 4)[1:-1]:
                d.balok((x - 0.004, 0.0, 0.029), (x + 0.004, h, 0.031), "BG_Kayu_Tua")
    kanan = d.salin().ubah(putar(0, -buka, 0))
    m.pasang(kanan, [(u + w / 2, v)], 0.01).pasang(kanan.pantul(0), [(u - w / 2, v)], 0.01)


def gentong(g, t, c, r=0.32):
    g.bubut([(0, 0), (r * 0.6, 0), (r * 0.95, r * 0.6), (r, r * 1.0), (r * 0.85, r * 1.5), (r * 0.7, r * 1.75), (r * 0.78, r * 1.85), (r * 0.66, r * 1.85), (r * 0.6, r * 1.6), (0, r * 1.6)], "RM_Gerabah", pilih(t, 7, 12, 24), c)


def rumah_kampung(t):
    akar = akar_bangunan("Rumah_Kampung", lantai=1)
    g = Geo()
    z, H = 0.45, 2.9
    tapak(g, t, bulat(persegi(-6.2, -5.4, 6.2, 8.8), 1.2, pilih(t, 1, 3, 6)), 0.06, "BG_Tanah", "BG_Tanah")
    g.lempeng(persegi(-4.3, -2.3, 4.3, 7.3), 0.06, z, "BG_Beton", mat_sisi="BG_Batu_Alam")
    g.balok((-0.8, -2.65, 0.06), (0.8, -2.3, 0.26), "BG_Beton")
    P = persegi(-4, 0, 4, 7)
    M = muka_semua(g, t, P, z)
    for i, m in enumerate(M):
        lb = [(1.0, 2.2, 0.9, 2.1), (5.8, 7.0, 0.9, 2.1), (3.45, 4.55, 0.001, 2.1)] if i == 0 else [(u - 0.5, u + 0.5, 1.0, 2.05) for u in rata(2, m.L, 0.9)]
        m.dinding(lb, 0, 0.95, "BG_Dinding", 0.12, n=0.03).dinding(lb, 0.95, H, "RM_Gedek", 0.12)
        if t:
            m.balok(0, m.L, 0.93, 1.0, 0, 0.06, "BG_Kayu_Tua")
            for u in np.linspace(0.06, m.L - 0.06, 5 if i in (0, 2) else 4):
                m.balok(u - 0.06, u + 0.06, 0, H, 0.0, 0.05, "BG_Kayu_Tua")
        for a, b, c, d in lb:
            if c < 0.5:
                m.pasang(pintu(t, b - a, d, 0.08, 2, "BG_Kayu", "BG_Kayu_Tua", panel=3), [((a + b) / 2, 0)])
            else:
                w, h = b - a, d - c
                m.pasang(jendela(t, w, h, 0.10, (1, 1), "BG_Kayu_Tua", "BG_Rongga", 0.05, 0.03, jeruji="BG_Kayu_Tua"), [((a + b) / 2, c)])
                if t:
                    daun_jendela(m, t, (a + b) / 2, c, w, h, "RM_Papan_Biru", 100 if i == 0 else 60)
    zr = limas(g, t, -4, 0, 4, 7, z + H, 36, 0.5, TUA)
    # emper depan
    atap_bidang(g, t, [(-4.6, -2.75, z + 2.05), (4.6, -2.75, z + 2.05), (4.6, 0.1, z + 2.95), (-4.6, 0.1, z + 2.95)], TUA, benih=8)
    for x in np.linspace(-4.0, 4.0, 5):
        if abs(x) < 0.1:
            continue
        g.kotak((x, -2.0, z + 0.1), (0.26, 0.26, 0.2), "BG_Beton_Gelap", lancip=(0.7, 0.7)).balok((x - 0.06, -2.06, z + 0.2), (x + 0.06, -1.94, z + 2.2), "BG_Kayu_Tua")
    g.balok((-4.4, -2.06, z + 2.14), (4.4, -1.94, z + 2.26), "BG_Kayu_Tua")
    # perabot halaman
    g.balok((1.6, -1.1, z + 0.4), (3.4, -0.35, z + 0.45), "RM_Papan")
    for x in (1.7, 3.3):
        for y in (-1.02, -0.42):
            g.balok((x - 0.035, y - 0.035, z), (x + 0.035, y + 0.035, z + 0.4), "BG_Kayu_Tua")
    gentong(g, t, (-3.6, -2.75, 0.06), 0.34)
    gentong(g, t, (-4.35, -2.4, 0.06), 0.27)
    if t:
        for i, (x, y) in enumerate(((-2.4, -2.6), (2.2, -2.7), (3.2, -2.65))):
            pot(g, t, (x, y, 0.06), 0.17, benih=i)
        for x in (4.9, 5.9):  # jemuran
            pass
        for y in (1.0, 4.6):
            g.silinder((5.2, y, 0.06), (5.2, y, 1.9), 0.03, "RM_Papan", 6).balok((4.85, y - 0.025, 1.83), (5.55, y + 0.025, 1.89), "RM_Papan")
        rng = np.random.default_rng(3)
        for x in (4.9, 5.5):
            g.pipa([(x, 1.0, 1.9), (x, 2.8, 1.84), (x, 4.6, 1.9)], 0.005, "BG_Putih", 4)
            y = 1.25
            while y < 4.1:
                b, p = rng.uniform(0.4, 0.75), rng.uniform(0.55, 1.0)
                q = np.linspace(0, 1, pilih(t, 2, 3, 6))
                g.kisi(np.array([[(x + 0.03 * math.sin(f * 7 + y), y + b * f, 1.86 - p * e) for e in (0, 0.5, 1)] for f in q]), f"GD_Kain_{rng.integers(6)}")
                y += b + 0.12
        for i in range(3):  # tumpukan kayu bakar
            for k in range(6 - i):
                g.silinder((-5.6, 3.0 + k * 0.17 + i * 0.085, 0.15 + i * 0.15), (-4.7, 3.0 + k * 0.17 + i * 0.085, 0.15 + i * 0.15), 0.08, "RM_Papan", pilih(t, 0, 6, 10))
    objek("Bangunan", g, akar)


def rumah_joglo(t):
    akar = akar_bangunan("Rumah_Joglo", lantai=1)
    g = Geo()
    z, a = 0.6, 5.4
    tapak(g, t, persegi(-8.0, -8.6, 8.0, 8.0), 0.06, "BG_Paving")
    g.lempeng(persegi(-a - 0.9, -a - 0.9, a + 0.9, a + 0.9), 0.06, z - 0.16, "BG_Ubin", mat_sisi="BG_Batu_Alam").lempeng(persegi(-a - 0.4, -a - 0.4, a + 0.4, a + 0.4), z - 0.16, z, "BG_Keramik", mat_sisi="BG_Batu_Alam")
    for i in range(2):
        g.balok((-1.6, -a - 0.9 - 0.36 * (2 - i), 0.06), (1.6, -a - 0.9, 0.06 + 0.127 * (i + 1)), "BG_Ubin")
    def tiang(x, y, h, s):
        g.kotak((x, y, z + 0.17), (s * 2.1, s * 2.1, 0.34), "BG_Beton_Gelap", 0.02 if t else 0, lancip=(0.68, 0.68)).balok((x - s / 2, y - s / 2, z + 0.34), (x + s / 2, y + s / 2, z + h), "BG_Kayu_Tua", 0.012 if t == DETAIL else 0)
        if t == DETAIL:
            for v, w in ((0.36, 0.22), (h - 0.62, 0.22)):
                g.balok((x - s / 2 - 0.012, y - s / 2 - 0.012, z + v), (x + s / 2 + 0.012, y + s / 2 + 0.012, z + v + w), "BG_Kayu")
    c, H1, H2 = 1.75, 3.0, 4.7
    for x in np.linspace(-a, a, 6):
        for y in np.linspace(-a, a, 6):
            if max(abs(x), abs(y)) > a - 0.01 and (y < -1.5 or abs(x) > a - 0.01 or y > a - 0.01):
                tiang(x, y, H1, 0.17)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tiang(sx * c, sy * c, H2, 0.28)
    for s in (-1, 1):
        g.balok((-a - 0.15, s * a - 0.08, z + H1 - 0.22), (a + 0.15, s * a + 0.08, z + H1), "BG_Kayu_Tua").balok((s * a - 0.08, -a - 0.15, z + H1 - 0.22), (s * a + 0.08, a + 0.15, z + H1), "BG_Kayu_Tua")
        for k in range(3):  # tumpang sari
            q = c + 0.14 * k
            g.balok((-q - 0.25, s * q - 0.09, z + H2 - 0.6 + 0.2 * k), (q + 0.25, s * q + 0.09, z + H2 - 0.42 + 0.2 * k), "BG_Kayu_Tua" if k % 2 == 0 else "BG_Kayu").balok((s * q - 0.09, -q - 0.25, z + H2 - 0.6 + 0.2 * k), (s * q + 0.09, q + 0.25, z + H2 - 0.42 + 0.2 * k), "BG_Kayu_Tua" if k % 2 == 0 else "BG_Kayu")
    # dinding gebyok: panel kayu berukir di tiga sisi, serambi terbuka di depan
    y0 = -2.2
    for i, m in enumerate(muka_semua(g, t, persegi(-a + 0.12, y0, a - 0.12, a - 0.12), z)):
        n = 7 if i in (0, 2) else 5
        w = m.L / n
        m.dinding([], 0, H1, "BG_Kayu")
        pn = Geo()
        if t:
            for x0, y_0, x1, y1 in ((-w / 2 + 0.10, 0.12, w / 2 - 0.10, 0.85), (-w / 2 + 0.10, 0.97, w / 2 - 0.10, 2.15), (-w / 2 + 0.10, 2.27, w / 2 - 0.10, H1 - 0.12)):
                bingkai(pn, x0, y_0, x1, y1, 0.07, 0.05, 0.05, "BG_Kayu_Tua")
            if t == DETAIL:  # ukiran: kelopak dan jeruji
                for k in range(8):
                    pn.kotak((0, 1.56, 0.012), (0.11, 0.42, 0.03), "BG_Kayu_Tua", 0.01, R=(0, 0, k * 22.5))
                pn.bola((0, 1.56, 0.02), 0.09, "UM_Emas", 10, 6)
                for x in np.linspace(-w / 2 + 0.22, w / 2 - 0.22, 7):
                    pn.balok((x - 0.012, 2.34, 0.0), (x + 0.012, H1 - 0.19, 0.03), "BG_Kayu_Tua")
        pt = (1, 3, 5) if i == 0 else ()
        m.pasang(pn, [(w * (k + 0.5), 0) for k in range(n) if k not in pt])
        m.pasang(pintu(t, w - 0.16, 2.3, 0.0, 2, "BG_Kayu", "BG_Kayu_Tua", panel=4), [(w * (k + 0.5), 0) for k in pt], 0.09)
        if t:
            m.pasang(Geo().balok((-0.07, 0, 0), (0.07, H1, 0.08), "BG_Kayu_Tua"), [(w * k, 0) for k in range(n + 1)])
    atap_joglo(g, t, 0, 0, a + 1.0, z + H1 - 0.42, c + 0.85, z + H2 - 0.05, 0.95, 0, z + 7.9, TUA, "RM_Genteng_Tua_B")
    if t:
        for x in (-3.9, 3.9):  # bangku dan pot
            g.balok((x - 0.85, -4.7, z + 0.42), (x + 0.85, -4.2, z + 0.47), "BG_Kayu", 0.01).balok((x - 0.85, -4.22, z + 0.47), (x + 0.85, -4.18, z + 0.85), "BG_Kayu")
            for d in (-0.75, 0.75):
                g.balok((x + d - 0.03, -4.65, z), (x + d + 0.03, -4.25, z + 0.42), "BG_Kayu_Tua")
        for i, x in enumerate((-6.9, -5.6, 5.6, 6.9)):
            semak(g, t, (x, -7.2, 0.05), 0.5, ("BG_Daun", "BG_Daun_Dua")[i % 2], i)
        for x in (-2.1, 2.1):
            pot(g, t, (x, -a - 0.7, z - 0.16), 0.22, benih=int(x * 3) + 9)
        gentong(g, t, (6.7, -3.0, 0.06), 0.38)
    objek("Bangunan", g, akar)


def rumah_panggung(t):
    akar = akar_bangunan("Rumah_Panggung", lantai=1, tinggi_kolong=2.0)
    g = Geo()
    zf, H = 2.1, 2.7
    x0, x1, y0, y1 = -3.4, 3.4, 0.0, 9.0
    tapak(g, t, bulat(persegi(-5.4, -5.4, 5.4, 10.4), 1.0, pilih(t, 1, 3, 6)), 0.06, "BG_Tanah", "BG_Tanah")
    # tiang di atas umpak batu
    for x in (x0 + 0.15, 0, x1 - 0.15):
        for y in (-1.95, y0 + 0.15, 3.0, 6.0, y1 - 0.15):
            g.kotak((x, y, 0.16), (0.42, 0.42, 0.2), "BG_Beton_Gelap", 0.02 if t else 0, lancip=(0.75, 0.75)).balok((x - 0.09, y - 0.09, 0.26), (x + 0.09, y + 0.09, zf - 0.12), "BG_Kayu_Tua")
    for y in (-1.95, y0 + 0.15, 3.0, 6.0, y1 - 0.15):
        g.balok((x0 - 0.2, y - 0.06, zf - 0.32), (x1 + 0.2, y + 0.06, zf - 0.14), "BG_Kayu_Tua")
    g.balok((x0 - 0.1, -2.15, zf - 0.14), (x1 + 0.1, y1 + 0.1, zf), "RM_Papan")
    P = persegi(x0, y0, x1, y1)
    for i, m in enumerate(muka_semua(g, t, P, zf)):
        lb = [(2.85, 3.95, 0.001, 2.1), (0.7, 1.6, 0.5, 2.0), (5.2, 6.1, 0.5, 2.0)] if i == 0 else [(u - 0.45, u + 0.45, 0.6, 2.0) for u in rata(3 if i in (1, 3) else 2, m.L, 0.6)]
        m.dinding(lb, 0, H, "RM_Papan", 0.08, "BG_Kayu_Tua")
        for a, b, c, d in lb:
            if c < 0.4:
                m.pasang(pintu(t, b - a, d, 0.05, 2, "RM_Papan_Biru", "BG_Putih", panel=3), [((a + b) / 2, 0)])
            else:
                m.pasang(jendela(t, b - a, d - c, 0.07, (1, 1), "BG_Putih", "BG_Rongga", 0.05, 0.03, jeruji="BG_Putih"), [((a + b) / 2, c)])
                if t:
                    daun_jendela(m, t, (a + b) / 2, c, b - a, d - c, "RM_Papan_Biru", 110)
        if t:
            for u in (0.05, m.L - 0.05):
                m.balok(u - 0.07, u + 0.07, 0, H, -0.02, 0.05, "BG_Putih")
            m.balok(0, m.L, H - 0.14, H, 0, 0.05, "BG_Putih").balok(0, m.L, -0.1, 0.06, 0, 0.05, "BG_Kayu_Tua")
    # atap pelana curam dengan gevel bersusun
    g.lempeng(persegi(x0, y0 - 2.1, x1, y1), zf + H - 0.02, zf + H + 0.02, "RM_Papan")
    zr = pelana(g, t, x0, y0 - 2.1, x1, y1, zf + H, 38, 0.6, 0.5, "BG_Seng", None, "y", rinci=False)
    s = math.tan(math.radians(38))
    for y, sg in ((y0 - 2.1, -1), (y1, 1)):
        n = 3
        for k in range(n):  # timpalaja: susunan papan miring
            z0, z1 = zf + H + (zr - zf - H) * k / n, zf + H + (zr - zf - H) * (k + 1) / n - 0.03
            w0, w1 = x1 - (z0 - zf - H) / s, x1 - (z1 - zf - H) / s
            yy = y + sg * (0.10 * (n - 1 - k) - 0.02)
            q = [(-w0, yy + sg * 0.10, z0), (w0, yy + sg * 0.10, z0), (max(w1, 0.02), yy, z1), (-max(w1, 0.02), yy, z1)]
            g.tambah(q, [(0, 1, 2, 3) if sg < 0 else (3, 2, 1, 0)], "RM_Papan_Biru" if k % 2 == 0 else "RM_Papan")
            g.balok((-w0 - 0.05, yy + sg * 0.02 - 0.05, z0 - 0.05), (w0 + 0.05, yy + sg * 0.12 + 0.05 * sg, z0 + 0.02), "BG_Putih")
    # hiasan silang di ujung nok
    for y in (y0 - 2.6, y1 + 0.5):
        for d in (-1, 1):
            g.batang((0, y, zr - 0.1), (d * 0.42, y, zr + 0.62), 0.10, 0.04, "BG_Kayu_Tua", atas=(0, 1, 0))
    # serambi: pagar dan tiang
    for x in (x0 + 0.08, -0.95, 0.95, x1 - 0.08):
        g.balok((x - 0.055, -2.1, zf), (x + 0.055, -1.99, zf + H), "BG_Putih")
    for a, b in (((x0 + 0.08, -2.05, zf), (-0.95, -2.05, zf)), ((0.95, -2.05, zf), (x1 - 0.08, -2.05, zf)), ((x0 + 0.08, -2.05, zf), (x0 + 0.08, 0, zf)), ((x1 - 0.08, -2.05, zf), (x1 - 0.08, 0, zf))):
        pagar(g, t, [a, b], 0.85, "besi", "RM_Papan_Biru", 0.15, 0.022)
    # tangga kayu
    for x in (-0.85, 0.85):
        g.batang((x, -4.42, 0.20), (x, -2.12, zf - 0.02), 0.07, 0.22, "BG_Kayu_Tua")
        g.batang((x, -4.45, 1.0), (x, -2.12, zf + 0.9), 0.05, 0.07, "RM_Papan_Biru")
        for f in (0.03, 0.5):
            y = -4.45 + 2.33 * f
            g.balok((x - 0.035, y - 0.035, 0.06 + (zf - 0.06) * f), (x + 0.035, y + 0.035, 0.98 + (zf + 0.02) * f), "RM_Papan_Biru")
    n = 9
    for i in range(1, n + 1):
        y, zz = -4.5 + 2.38 * i / (n + 1), 0.06 + (zf - 0.06) * i / (n + 1)
        g.balok((-0.84, y - 0.13, zz - 0.02), (0.84, y + 0.13, zz + 0.02), "RM_Papan")
    # kolong: balai, kayu bakar, gentong
    g.balok((-2.6, 3.6, 0.5), (-0.6, 5.2, 0.56), "RM_Papan")
    for x in (-2.5, -0.7):
        for y in (3.7, 5.1):
            g.balok((x - 0.04, y - 0.04, 0.06), (x + 0.04, y + 0.04, 0.5), "BG_Kayu_Tua")
    gentong(g, t, (3.9, -1.2, 0.06), 0.34)
    if t:
        for i in range(4):
            for k in range(7 - i):
                g.silinder((1.2, 6.6 + k * 0.19 + i * 0.095, 0.16 + i * 0.165), (2.6, 6.6 + k * 0.19 + i * 0.095, 0.16 + i * 0.165), 0.09, "RM_Papan", pilih(t, 0, 6, 10))
        for i, (x, y) in enumerate(((-4.3, -2.6), (-4.2, -3.6), (4.2, -3.4))):
            semak(g, t, (x, y, 0.12), 0.45, ("BG_Daun", "BG_Daun_Dua")[i % 2], i + 7)
    objek("Bangunan", g, akar)
