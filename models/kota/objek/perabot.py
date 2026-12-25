"""perabot.py: perabot jalan dan dagangan kaki lima. Muka benda menghadap -Y, kecuali gerobak yang maju ke +Y."""
from bangunan import *

for n_, w_, k_, l_, *x_ in (
    ("PJ_Galvanis", "#aab2b6", 0.45, 0.6), ("PJ_Tiang", "#4c5357", 0.5, 0.35), ("PJ_Hitam", "#1d1f22", 0.55, 0.1), ("PJ_Merah", "#cf2b22", 0.45, 0.0),
    ("PJ_Kuning", "#f2c21d", 0.5, 0.0), ("PJ_Biru", "#1f62b5", 0.45, 0.0), ("PJ_Hijau", "#1c7f4b", 0.5, 0.0), ("PJ_Putih", "#f4f4ef", 0.5, 0.0),
    ("PJ_Porselen", "#6b3e2b", 0.18, 0.0), ("PJ_Karat", "#8a6a4c", 0.8, 0.2), ("PJ_Lensa_Merah", "#4d1310", 0.2, 0.0), ("PJ_Lensa_Kuning", "#523f0e", 0.2, 0.0),
    ("PJ_Lensa_Hijau", "#0f3d25", 0.2, 0.0), ("PJ_Aluminium", "#c9cfd2", 0.32, 0.8), ("PJ_Oranye", "#e8792a", 0.55, 0.0), ("PJ_Krem", "#f3e2bd", 0.7, 0.0),
    ("PJ_Cokelat", "#5d3421", 0.6, 0.0), ("PJ_Plastik_Biru", "#2f86c8", 0.45, 0.0), ("PJ_Plastik_Merah", "#d9402e", 0.45, 0.0), ("PJ_Nasi", "#f7f3e6", 0.8, 0.0),
    ("PJ_Melon", "#7fbf3b", 0.45, 0.0), ("PJ_Kuah", "#a9753a", 0.25, 0.0), ("PJ_Emas", "#e8b93c", 0.35, 0.2), ("PJ_Bata_Merah", "#a8452f", 0.85, 0.0)):
    bahan(n_, w_, k_, l_)
bahan("PJ_Nyala_Merah", "#ff2417", 0.4, pijar=3.0)
bahan("PJ_Nyala_Kuning", "#ffb716", 0.4, pijar=3.0)
bahan("PJ_Nyala_Hijau", "#22e27a", 0.4, pijar=2.6)
bahan("PJ_Nyala_Lampu", "#fff1cf", 0.4, pijar=2.2)
bahan("PJ_Terpal", "#2c74bd", 0.7, dua_sisi=True)
bahan("PJ_Terpal_Oranye", "#e77b28", 0.7, dua_sisi=True)
bahan("PJ_Spanduk", "#f0c02c", 0.75, dua_sisi=True)
bahan("PJ_Kayu", "#a87446", 0.75, tekstur="kayu", ubin=1.0)
bahan("PJ_Bata", "#b3593f", 0.88, tekstur="bata", ubin=1.0)
for i, w in enumerate(("#d9402e", "#f2c21d", "#3a9a54", "#2f86c8", "#e87fa8", "#f4f4ef")):
    bahan(f"PJ_Jajan_{i}", w, 0.45, dua_sisi=True)


def pelat_kaki(g, t, c, s=0.42, mat="PJ_Galvanis"):
    """Pelat dasar tiang dengan baut angkur."""
    x, y, z = c
    g.balok((x - s / 2, y - s / 2, z), (x + s / 2, y + s / 2, z + 0.025), mat, 0.005 if t == DETAIL else 0)
    if t == DETAIL:
        o = Geo().silinder((0, 0, 0), (0, 0, 0.05), 0.012, "PJ_Tiang", 6).silinder((0, 0, 0), (0, 0, 0.018), 0.024, "PJ_Tiang", 6)
        g.ulang(o, [(x + a * s * 0.38, y + b * s * 0.38, z + 0.025) for a in (-1, 1) for b in (-1, 1)])


def kepala_lampu(akar, t, c, arah, nomor, isi=("Merah", "Kuning", "Hijau"), r=0.145, papan=True):
    """Kepala lampu lalu lintas: kotak, pelat latar, kerudung, lensa gelap, dan cakram nyala sebagai simpul terpisah."""
    n = pilih(t, 8, 16, 32)
    d = r * 2 + 0.055
    H = d * len(isi) + 0.03
    g = Geo()
    R = putar(0, 0, arah)
    b = Geo().kotak((0, 0.06, 0), (d + 0.04, 0.17, H), "PJ_Hitam", pilih(t, 0, 0.02, 0.035), pilih(t, 1, 2, 4))
    if papan:
        b.lempeng(bulat(kotak2(d + 0.30, H + 0.26), 0.09, pilih(t, 1, 3, 6)), 0.0, 0.012, "PJ_Hitam", "xz")
        if t:
            u = bulat(kotak2(d + 0.29, H + 0.25), 0.085, pilih(t, 1, 3, 6))
            b.lempeng(u, -0.004, 0.0, "PJ_Putih", "xz", lubang=[geser_dalam(u, 0.03)])
    zs = [H / 2 - 0.015 - d * (i + 0.5) for i in range(len(isi))]
    for z, w in zip(zs, isi):
        b.bubut([(r + 0.012, 0), (r + 0.012, 0.022), (r, 0.022), (r, 0.008), (0, 0.004)], "PJ_Hitam" if False else f"PJ_Lensa_{w}", n, (0, -0.025, z), (0, -1, 0))
        if t:  # kerudung silinder terpotong miring
            m = pilih(t, 0, 10, 20)
            a = np.radians(np.linspace(-20, 200, m + 1))
            L = 0.24 * (0.45 + 0.55 * np.sin(np.clip((np.linspace(0, 1, m + 1)), 0, 1) * math.pi))
            P = np.array([np.c_[np.cos(a) * (r + 0.014), np.full(m + 1, -0.03), z + np.sin(a) * (r + 0.014)], np.c_[np.cos(a) * (r + 0.018), -0.03 - L, z + np.sin(a) * (r + 0.018)]])
            b.kisi(P, "PJ_Hitam").kisi(P, "PJ_Hitam", balik=True)
    g.gabung(b, R, c)
    objek(f"Kepala_{nomor}", g, akar)
    for z, w in zip(zs, isi):
        o = Geo().bubut([(r * 0.97, 0), (r * 0.7, 0.012), (0, 0.018)], f"PJ_Nyala_{w}", n, sumbu=(0, -1, 0)).ubah(R)
        objek(f"Nyala_{w}_{nomor}", o, akar, np.asarray(c, float) + R @ [0, -0.032, z], fungsi="lampu", warna=w.lower(), kepala=nomor).scale = [1.0 if w == "Merah" else 0.001] * 3


def orang_datar(g, mat, s=0.2, jalan=False, y=-0.004):
    """Lambang orang (pejalan kaki) datar menghadap -Y; tinggi 1 satuan dikali s."""
    def p(q):
        g.lempeng(np.array(q, float) * s, y, y + 0.003, mat, "xz")
    k = 10
    a = np.linspace(0, TAU, k, endpoint=False)
    p(np.c_[0.085 * np.cos(a), 0.40 + 0.085 * np.sin(a)])
    if jalan:
        p([(-0.09, -0.02), (0.09, -0.02), (0.10, 0.28), (-0.08, 0.28)])
        p([(-0.09, 0.0), (0.02, 0.0), (-0.14, -0.48), (-0.24, -0.46)])
        p([(-0.02, 0.0), (0.09, 0.0), (0.25, -0.42), (0.14, -0.48)])
        p([(0.06, 0.26), (0.10, 0.20), (0.27, 0.02), (0.22, -0.02)][::-1])
        p([(-0.08, 0.27), (-0.26, 0.06), (-0.21, 0.02), (-0.06, 0.18)])
    else:
        p([(-0.11, -0.05), (0.11, -0.05), (0.13, 0.28), (-0.13, 0.28)])
        p([(-0.10, -0.05), (-0.01, -0.05), (-0.01, -0.5), (-0.09, -0.5)][::-1][::-1])
        p([(0.01, -0.05), (0.10, -0.05), (0.09, -0.5), (0.01, -0.5)])
        p([(-0.19, -0.04), (-0.14, -0.04), (-0.13, 0.27), (-0.18, 0.25)])
        p([(0.14, -0.04), (0.19, -0.04), (0.18, 0.25), (0.13, 0.27)])
    return g


def lampu_lalin(t):
    akar = simpul("Lampu_Lalu_Lintas", jenis="perabot", tinggi=6.3, jangkauan=4.6)
    g = Geo()
    n = pilih(t, 6, 12, 24)
    pelat_kaki(g, t, (0, 0, 0))
    g.silinder((0, 0, 0.02), (0, 0, 5.4), 0.105, "PJ_Galvanis", n, 0.075)
    p = kurva([(0, 0, 5.2), (0.12, 0, 5.75), (0.75, 0, 6.12), (2.2, 0, 6.26), (4.75, 0, 6.32)], pilih(t, 2, 5, 9))
    g.pipa(p, np.linspace(0.072, 0.042, len(p)), "PJ_Galvanis", n)
    if t:
        for i in range(8):  # cat belang hitam kuning di pangkal
            g.silinder((0, 0, 0.35 + i * 0.16), (0, 0, 0.35 + (i + 1) * 0.16), 0.107, ("PJ_Hitam", "PJ_Kuning")[i % 2], n)
        g.balok((-0.08, -0.13, 1.95), (0.08, -0.09, 2.35), "PJ_Tiang", 0.01).kotak((0, 0.24, 0.9), (0.36, 0.26, 0.8), "PJ_Galvanis", 0.02, 2)
        g.silinder((0, 0, 3.16), (0, -0.14, 3.16), 0.03, "PJ_Galvanis", 8).silinder((0, 0, 3.75), (0, -0.14, 3.75), 0.03, "PJ_Galvanis", 8)
        # tombol penyeberang
        g.balok((0.095, -0.06, 1.0), (0.165, 0.06, 1.24), "PJ_Kuning", 0.015, 2).silinder((0.165, 0, 1.08), (0.185, 0, 1.08), 0.028, "PJ_Galvanis", n)
        g.kotak((0, -0.20, 4.32), (0.46, 0.14, 0.36), "PJ_Hitam", 0.02, 2)
    g.silinder((4.2, 0, 6.31), (4.2, 0, 5.92), 0.024, "PJ_Galvanis", pilih(t, 4, 8, 8)).silinder((0, 0, 3.45), (0, -0.16, 3.45), 0.03, "PJ_Galvanis", 6)
    objek("Tiang", g, akar)
    kepala_lampu(akar, t, (4.2, -0.10, 5.42), 0, 1)
    kepala_lampu(akar, t, (0, -0.20, 3.45), 0, 2)
    # kepala pejalan kaki menghadap +X (dilihat dari seberang jalan)
    h = Geo().kotak((0.19, 0, 2.62), (0.16, 0.30, 0.60), "PJ_Hitam", pilih(t, 0, 0.02, 0.03), pilih(t, 1, 2, 3))
    if t:
        for z in (2.76, 2.48):
            h.kotak((0.33, 0, z + 0.125), (0.14, 0.28, 0.012), "PJ_Hitam")
    objek("Kepala_Pejalan", h, akar)
    R = putar(0, 0, 90)
    for z, w, j in ((2.76, "Merah", False), (2.48, "Hijau", True)):
        o = orang_datar(Geo(), f"PJ_Nyala_{w}", 0.22, j).ubah(R)
        objek(f"Nyala_Orang_{w}", o, akar, (0.272, 0, z), fungsi="lampu", warna="orang_" + w.lower(), kepala=3).scale = [0.001 if w == "Merah" else 1.0] * 3
    if t:
        o = Geo().tulisan("25", (0, 0, 0), 0.24, "PJ_Nyala_Merah", 0.004, "xz", 0.008)
        objek("Hitung_Mundur", o, akar, (0, -0.272, 4.32), fungsi="hitung_mundur")


def lampu_jalan(t):
    akar = simpul("Lampu_Jalan", jenis="perabot", tinggi=9.0, jangkauan=2.1)
    g = Geo()
    n = pilih(t, 6, 8, 16)
    g.bubut([(0.21, 0), (0.21, 0.05), (0.17, 0.10), (0.155, 0.55), (0.17, 0.60), (0.12, 0.72), (0.105, 0.9), (0.062, 8.3), (0, 8.3)], "PJ_Tiang", n)
    p = kurva([(0, 0, 7.9), (0.05, 0, 8.5), (0.55, 0, 8.93), (1.55, 0, 9.05)], pilih(t, 2, 5, 10))
    g.pipa(p, np.linspace(0.055, 0.036, len(p)), "PJ_Tiang", n)
    if t:
        q = kurva([(0.05, 0, 7.60), (0.34, 0, 7.86), (0.62, 0, 8.36), (0.80, 0, 8.95)], pilih(t, 0, 5, 10))  # penyangga lengkung
        g.pipa(q, 0.026, "PJ_Tiang", 8).bola((0, 0, 8.42), 0.09, "PJ_Emas", 12, 8)
        g.balok((-0.06, -0.165, 0.16), (0.06, -0.14, 0.46), "PJ_Galvanis", 0.006)
        g.silinder((1.9, 0, 9.12), (1.9, 0, 9.18), 0.035, "PJ_Hitam", 10)
    # kepala LED
    s = [(1.45, 0.045, 0.05), (1.62, 0.12, 0.075), (1.9, 0.155, 0.08), (2.2, 0.13, 0.055), (2.28, 0.05, 0.03)]
    pr = lambda w, h: np.array([(-w, -0.02), (w, -0.02), (w * 0.9, h * 0.6), (w * 0.45, h), (-w * 0.45, h), (-w * 0.9, h * 0.6)])
    P = np.array([np.c_[np.full(6, x), pr(w, h)[:, 0], 9.05 + 0.03 * (x - 1.45) + pr(w, h)[:, 1]] for x, w, h in s])
    g.kisi(P, "PJ_Tiang", tutup_v=True, balik=True)
    g.tambah(P[0], [tuple(range(6))[::-1]], "PJ_Tiang").tambah(P[-1], [tuple(range(6))], "PJ_Tiang")
    objek("Tiang", g, akar)
    o = Geo().balok((-0.24, -0.105, -0.008), (0.24, 0.105, 0.0), "PJ_Nyala_Lampu")
    objek("Nyala_Lampu", o, akar, (1.9, 0, 9.044), rot=(0, -1.7, 0), fungsi="lampu_malam", warna="lampu")


def halte(t):
    akar = simpul("Halte", jenis="perabot", panjang=7.0, lebar=2.4)
    g = Geo()
    L, W = 3.5, 1.2
    g.balok((-L, -W, 0), (L, W, 0.04), "BG_Ubin")
    g.balok((-L, -W + 0.05, 0.04), (L, -W + 0.35, 0.047), "PJ_Kuning")
    H = 2.75
    # rangka: empat tiang belakang dengan lengan melayang
    xs = np.linspace(-L + 0.35, L - 0.35, 4)
    for x in xs:
        g.balok((x - 0.05, 0.86, 0.04), (x + 0.05, 0.98, H - 0.1), "PJ_Tiang", 0.008 if t == DETAIL else 0)
        g.lempeng([(1.0, H - 0.1), (1.0, H - 0.34), (0.85, H - 0.34), (-1.15, H - 0.14), (-1.15, H - 0.06), (1.0, H - 0.02)][::-1], x - 0.035, x + 0.035, "PJ_Tiang", "yz")
    # atap lengkung tipis
    v = np.linspace(-1, 1, pilih(t, 3, 7, 13))
    P = lambda dz: np.array([[(x, 1.32 * q - 0.03, H + dz + 0.10 * (1 - q * q) + 0.05 * -q) for q in v] for x in (-L - 0.15, L + 0.15)])
    a, b = P(0.07), P(0.0)
    g.kisi(a, "PJ_Biru").kisi(b, "PJ_Putih", balik=True)
    for i, s in ((0, 1), (-1, 0)):
        q = np.array([b[:, i], a[:, i]])
        g.kisi(q, "PJ_Kuning", balik=bool(s) if False else i != 0)
    for i in (0, 1):
        q = np.array([b[i], a[i]])
        g.kisi(q, "PJ_Kuning", balik=i == 1)
    # kaca belakang
    for x0, x1 in zip(xs[:-1], xs[1:]):
        g.balok((x0 + 0.09, 0.915, 0.35), (x1 - 0.09, 0.927, 2.25), "BG_Kaca_Bening")
        for z in (0.33, 2.25):
            g.balok((x0 + 0.05, 0.90, z), (x1 - 0.05, 0.942, z + 0.035), "PJ_Galvanis")
        if t == DETAIL:
            g.balok((x0 + 0.09, 0.912, 1.42), (x1 - 0.09, 0.914, 1.50), "PJ_Putih")
    # bangku
    for y in np.linspace(0.42, 0.74, pilih(t, 1, 4, 5)):
        g.balok((-2.6, y - (0.16 if not t else 0.032), 0.45), (1.2, y + (0.16 if not t else 0.032), 0.48), "PJ_Kayu", 0.005 if t == DETAIL else 0)
    for x in (-2.3, -0.7, 0.9):
        g.balok((x - 0.03, 0.42, 0.40), (x + 0.03, 0.74, 0.45), "PJ_Galvanis").balok((x - 0.03, 0.54, 0.04), (x + 0.03, 0.62, 0.42), "PJ_Galvanis")
    # kotak iklan berlampu di kiri, berdiri di dua kaki
    for y in (-0.60, 0.50):
        g.balok((-L + 0.13, y - 0.04, 0.04), (-L + 0.23, y + 0.04, 0.20), "PJ_Tiang")
    g.balok((-L + 0.10, -0.72, 0.18), (-L + 0.26, 0.62, 2.18), "PJ_Tiang", 0.02 if t else 0)
    for s in (-1, 1):
        x = -L + 0.18 + s * 0.082
        g.balok((x - 0.003, -0.62, 0.30), (x + 0.003, 0.52, 2.06), "PJ_Krem")
        if t:
            o = Geo().tulisan("KOPI", (0, 0.42, 0), 0.22, "PJ_Cokelat", 0.004, "xy", 0.012, lebar_maks=0.88).tulisan("KOTA", (0, 0.14, 0), 0.22, "PJ_Cokelat", 0.004, "xy", 0.012, lebar_maks=0.88)
            cangkir(o, 0, -0.42, 0.30)
            R = np.stack([[0, s, 0], [0, 0, 1], [s, 0, 0]], 1).astype(float)
            g.gabung(o, R, (x + s * 0.003, -0.05, 1.28))
    # papan nama dan rambu
    g.balok((-1.9, -1.30, H + 0.02), (1.9, -1.24, H + 0.40), "PJ_Biru", 0.01 if t else 0)
    if t:
        g.tulisan("HALTE TAMAN KOTA", (0, -1.30, H + 0.21), 0.24, "PJ_Putih", 0.012, "xz", lebar_maks=3.5)
    x = L + 0.42
    g.balok((x - 0.16, -1.11, 0), (x + 0.16, -0.79, 0.05), "BG_Beton").silinder((x, -0.95, 0.04), (x, -0.95, 3.0), 0.035, "PJ_Galvanis", pilih(t, 6, 10, 18))
    g.lempeng(bulat(kotak2(0.52, 0.66, x, 2.72), 0.06, pilih(t, 1, 3, 6)), -1.00, -0.975, "PJ_Biru", "xz")
    if t:
        lambang_bus(g, x, -1.002, 2.80, 0.17)
        g.tulisan("BUS", (x, -1.0, 2.50), 0.12, "PJ_Putih", 0.004, "xz")
        g.balok((x - 0.22, -0.995, 1.35), (x + 0.22, -0.98, 2.0), "PJ_Putih", 0.0)
        for i, c in enumerate(("PJ_Merah", "PJ_Biru", "PJ_Hijau")):
            g.balok((x - 0.19, -1.0, 1.86 - i * 0.16), (x - 0.09, -0.994, 1.96 - i * 0.16), c)
            g.balok((x - 0.06, -0.999, 1.895 - i * 0.16), (x + 0.18, -0.994, 1.925 - i * 0.16), "PJ_Hitam")
        g.balok((-0.5, 0.0, H - 0.02), (0.5, 0.10, H + 0.02), "PJ_Nyala_Lampu").balok((-0.54, -0.01, H + 0.02), (0.54, 0.11, H + 0.10), "PJ_Tiang")
    objek("Halte", g, akar)


def cangkir(o, x, y, s, z=0.0):
    """Gambar cangkir kopi datar pada bidang xy."""
    k = 14
    a = np.linspace(math.pi, TAU, k)
    o.lempeng(np.vstack([np.c_[x + s * np.cos(a), y + s * 0.95 * np.sin(a)], [(x + s, y + 0.18 * s), (x - s, y + 0.18 * s)]]), z, z + 0.004, "PJ_Cokelat")
    b = np.linspace(0, TAU, 18, endpoint=False)
    ring = np.c_[np.cos(b), np.sin(b)]
    o.lempeng(ring * s * 0.36 + [x + s * 1.02, y - 0.22 * s], z, z + 0.003, "PJ_Cokelat", lubang=[ring[::-1] * s * 0.22 + [x + s * 1.02, y - 0.22 * s]])
    o.lempeng(kotak2(s * 2.5, s * 0.12, x, y - s * 1.06), z, z + 0.004, "PJ_Cokelat")
    for dx in (-0.4, 0.0, 0.4):
        q = np.linspace(0, 1, 8)
        w = np.c_[x + s * (dx + 0.09 * np.sin(q * TAU)), y + s * (0.34 + 0.55 * q)]
        o.lempeng(np.vstack([w + [-0.035 * s, 0], (w + [0.035 * s, 0])[::-1]])[::-1], z, z + 0.004, "PJ_Oranye")


def lambang_bus(g, x, y, z, s, mat="PJ_Putih", gelap="PJ_Biru"):
    """Lambang bus tampak depan pada bidang xz menghadap -Y."""
    g.lempeng(bulat(kotak2(1.6 * s, 1.7 * s, x, z), 0.25 * s, 3), y - 0.003, y, mat, "xz")
    g.lempeng(bulat(kotak2(1.3 * s, 0.75 * s, x, z + 0.12 * s), 0.1 * s, 3), y - 0.006, y - 0.003, gelap, "xz")
    for d in (-1, 1):
        g.lempeng(kotak2(0.25 * s, 0.18 * s, x + d * 0.5 * s, z - 0.55 * s), y - 0.006, y - 0.003, gelap, "xz").lempeng(kotak2(0.28 * s, 0.3 * s, x + d * 0.5 * s, z - 0.95 * s), y - 0.003, y, mat, "xz")


def rambu(t):
    akar = simpul("Rambu_Lalu_Lintas", jenis="perabot", tinggi_bawah=1.9)
    n = pilih(t, 14, 24, 48)
    a = np.linspace(0, TAU, n, endpoint=False)
    C = lambda r: np.c_[r * np.cos(a), r * np.sin(a)]
    y0 = -0.045
    def papan(poly, luar, dalam=None, tepi=0.05):
        g = Geo()
        g.lempeng(poly, -0.035, -0.030, "PJ_Galvanis", "xz").lempeng(poly, y0 + 0.005, -0.035, luar, "xz")
        if dalam:
            g.lempeng(geser_dalam(np.asarray(poly, float), tepi) if len(poly) < 12 else np.asarray(poly) * (1 - tepi / 0.3), y0 + 0.002, y0 + 0.005, dalam, "xz")
        return g
    def taruh(nama, i, isi, z=2.25, tinggi=2.62):
        g = Geo()
        if t:
            g.silinder((0, 0, 0), (0, 0, 0.10), 0.10, "BG_Beton", pilih(t, 0, 10, 20), 0.07)
        g.silinder((0, 0, 0), (0, 0, tinggi), 0.030, "PJ_Galvanis", pilih(t, 6, 10, 18))
        g.gabung(isi, geser=(0, 0, z))
        objek("Rambu_" + nama, g, akar, ((i - 4) * 1.3, 0, 0))
    y1 = y0 - 0.001
    def pan(g, q, mat):
        q = np.asarray(q, float)
        s = np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])
        g.lempeng(q if s > 0 else q[::-1], y1, y0 + 0.003, mat, "xz")
        return g
    okt = 0.33 * np.c_[np.cos(np.radians(np.arange(8) * 45 + 22.5)), np.sin(np.radians(np.arange(8) * 45 + 22.5))]
    ketupat = bulat(A([0, -0.42], [0.42, 0], [0, 0.42], [-0.42, 0]), 0.06, pilih(t, 1, 3, 5))
    g = papan(okt, "PJ_Putih", "PJ_Merah", 0.022)
    taruh("Stop", 0, g.tulisan("STOP", (0, y0 + 0.002, 0), 0.20, "PJ_Putih", 0.003, "xz", 0.006, 0.50))
    g = papan(C(0.30), "PJ_Merah")
    taruh("Dilarang_Masuk", 1, pan(g, kotak2(0.42, 0.10), "PJ_Putih"))
    g = papan(C(0.30), "PJ_Merah", "PJ_Putih", 0.045).tulisan("P", (0, y0 + 0.002, 0), 0.34, "PJ_Hitam", 0.002, "xz", 0.01)
    d = np.array([math.cos(math.radians(-45)), math.sin(math.radians(-45))])
    m = np.array([-d[1], d[0]]) * 0.022
    taruh("Dilarang_Parkir", 2, pan(g, [-d * 0.27 - m, d * 0.27 - m, d * 0.27 + m, -d * 0.27 + m], "PJ_Merah"))
    taruh("Kecepatan_40", 3, papan(C(0.30), "PJ_Merah", "PJ_Putih", 0.045).tulisan("40", (0, y0 + 0.002, 0), 0.26, "PJ_Hitam", 0.003, "xz", 0.008))
    g = papan(ketupat, "PJ_Kuning")
    b = geser_dalam(ketupat, 0.025)
    if t:
        g.lempeng(b, y1, y0 + 0.003, "PJ_Hitam", "xz", lubang=[geser_dalam(ketupat, 0.042)[::-1]])
    orang_datar(g, "PJ_Hitam", 0.42, True, y1)
    if t:
        for x in (-0.16, -0.05, 0.06, 0.17):
            pan(g, [(x - 0.02, -0.26 + abs(x) * 0.0), (x + 0.02, -0.26), (x + 0.02, -0.225), (x - 0.02, -0.225)], "PJ_Hitam") if abs(x) < 0.15 else None
    taruh("Penyeberangan", 4, g)
    g = papan(ketupat, "PJ_Kuning")
    if t:
        g.lempeng(b, y1, y0 + 0.003, "PJ_Hitam", "xz", lubang=[geser_dalam(ketupat, 0.042)[::-1]])
    k = np.radians(np.linspace(180, 90, 8))
    lu, da = np.c_[0.12 + 0.17 * np.cos(k), 0.0 + 0.17 * np.sin(k)], np.c_[0.12 + 0.11 * np.cos(k), 0.0 + 0.11 * np.sin(k)]
    for i in range(7):
        pan(g, [lu[i], lu[i + 1], da[i + 1], da[i]], "PJ_Hitam")
    pan(g, [(-0.05, -0.20), (0.01, -0.20), (0.01, 0.0), (-0.05, 0.0)], "PJ_Hitam")
    pan(g, [(0.12, 0.05), (0.24, 0.14), (0.12, 0.23)], "PJ_Hitam")
    taruh("Tikungan_Kanan", 5, g)
    g = papan(C(0.30), "PJ_Putih", "PJ_Biru", 0.015)
    pan(g, [(-0.03, -0.17), (0.03, -0.17), (0.03, 0.06), (-0.03, 0.06)], "PJ_Putih")
    pan(g, [(-0.11, 0.05), (0.11, 0.05), (0, 0.19)], "PJ_Putih")
    taruh("Wajib_Lurus", 6, g)
    kt = bulat(kotak2(0.56, 0.56), 0.05, pilih(t, 1, 3, 5))
    taruh("Parkir", 7, papan(kt, "PJ_Putih", "PJ_Biru", 0.018).tulisan("P", (0, y0 + 0.002, 0), 0.38, "PJ_Putih", 0.003, "xz", 0.012))
    # papan petunjuk arah pada dua tiang
    g = Geo()
    for x in (-1.0, 1.0):
        g.silinder((x, 0, 0), (x, 0, 4.0), 0.055, "PJ_Galvanis", pilih(t, 6, 10, 18))
        if t:
            g.silinder((x, 0, 0), (x, 0, 0.14), 0.16, "BG_Beton", pilih(t, 0, 10, 20), 0.12)
    p = bulat(kotak2(3.0, 1.7), 0.08, pilih(t, 1, 3, 5))
    k = papan(p, "PJ_Putih").ubah(geser=(0, -0.03, 3.1))
    k.lempeng(geser_dalam(p, 0.035) + [0, 3.1], y0 - 0.03, y0 - 0.025, "PJ_Hijau", "xz")
    for i, (s, ar) in enumerate((("PUSAT KOTA", 0), ("PELABUHAN", 90), ("DESA SUKAMAJU", -90))):
        z = 3.1 + 0.50 - i * 0.50
        q = np.array([(-0.03, -0.14), (0.03, -0.14), (0.03, 0.03), (0.10, 0.03), (0, 0.15), (-0.10, 0.03), (-0.03, 0.03)])
        k.lempeng(q @ putar(0, 0, ar)[:2, :2].T + [-1.18 if ar >= 0 else 1.18, z], y0 - 0.034, y0 - 0.03, "PJ_Putih", "xz")
        k.tulisan(s, (0.12 if ar >= 0 else -0.12, y0 - 0.03, z), 0.23, "PJ_Putih", 0.004, "xz", lebar_maks=2.0)
        if i:
            k.balok((-1.42, y0 - 0.033, z + 0.24), (1.42, y0 - 0.03, z + 0.255), "PJ_Putih")
    g.gabung(k)
    objek("Rambu_Petunjuk", g, akar, (4 * 1.3 + 1.6, 0, 0))


def bangku(t):
    akar = simpul("Bangku_Taman", jenis="perabot", tinggi_duduk=0.44)
    g = Geo()
    pr = [(-0.02, -0.025), (0.02, -0.025), (0.02, 0.025), (-0.02, 0.025)]
    n = pilih(t, 2, 4, 8)
    for x in (-0.72, 0.72) if t < DETAIL else (-0.72, 0.0, 0.72):
        for q in (kurva([(x, -0.27, 0.008), (x, -0.235, 0.20), (x, -0.21, 0.40)], n), kurva([(x, 0.30, 0.008), (x, 0.24, 0.20), (x, 0.205, 0.40), (x, 0.25, 0.62), (x, 0.31, 0.86)], n), np.array([(x, -0.23, 0.40), (x, 0.22, 0.385)])):
            g.sapu(pr, q, "PJ_Hitam", atas=(1, 0, 0))
        if t:
            g.pipa(kurva([(x, -0.22, 0.40), (x, -0.27, 0.58), (x, -0.18, 0.655), (x, 0.05, 0.655), (x, 0.265, 0.66)], n), 0.016, "PJ_Hitam", pilih(t, 0, 6, 10)) if x else None
            g.pipa(kurva([(x, -0.19, 0.12), (x, 0.0, 0.24), (x, 0.21, 0.12)], n), 0.012, "PJ_Hitam", pilih(t, 0, 6, 10))
            for y in (-0.27, 0.30):
                g.balok((x - 0.035, y - 0.04, 0), (x + 0.035, y + 0.04, 0.02), "PJ_Hitam", 0.004)
    b = 0.006 if t == DETAIL else 0
    k = pilih(t, 2, 5, 5)
    for y in np.linspace(-0.20, 0.17, k):
        w = 0.40 / k * 0.42
        g.balok((-0.85, y - w, 0.415), (0.85, y + w, 0.445), "PJ_Kayu", b, 2)
    k = pilih(t, 1, 3, 4)
    for i in range(k):
        f = (i + 0.5) / k
        z = 0.52 + 0.36 * f
        y = 0.215 + 0.075 * f ** 1.2 - 0.02
        g.kotak((0, y, z), (1.70, 0.028, 0.36 / k * 0.80), "PJ_Kayu", b, 2, R=(-14, 0, 0))
    objek("Bangku", g, akar)


def tempat_sampah(t):
    akar = simpul("Tempat_Sampah", jenis="perabot", bagian="organik, anorganik, B3")
    g = Geo()
    r = 0.010 if t == DETAIL else 0
    # Rangka galvanis rendah 4 tiang (sederhana: 2 tiang luar) dengan dudukan bawah rapat di z = 0,195
    xs_post = (-0.81, -0.27, 0.27, 0.81) if t else (-0.81, 0.81)
    for xp in xs_post:
        g.balok((xp - 0.016, -0.016, 0.025), (xp + 0.016, 0.016, 0.72), "PJ_Galvanis", r * 0.4)
        g.balok((xp - 0.022, -0.20, 0.0), (xp + 0.022, 0.20, 0.025), "PJ_Galvanis", r * 0.3)
        g.balok((xp - 0.014, -0.115, 0.167), (xp + 0.014, 0.115, 0.193), "PJ_Galvanis")
        if t == DETAIL:
            for sy in (-1, 1):
                g.balok((xp - 0.024, min(sy * 0.18, sy * 0.202), 0.0), (xp + 0.024, max(sy * 0.18, sy * 0.202), 0.028), "PJ_Hitam")
    for yc in (-0.10, 0.10):
        g.balok((-0.81, yc - 0.015, 0.165), (0.81, yc + 0.015, 0.195), "PJ_Galvanis")
    if t == SEDERHANA:
        g.balok((-0.81, 0.175, 0.625), (0.81, 0.205, 0.655), "PJ_Galvanis")
        for xp in xs_post:
            g.balok((xp - 0.014, -0.01, 0.627), (xp + 0.014, 0.20, 0.653), "PJ_Galvanis")
    tilt = math.degrees(math.atan2(0.04, 0.565))
    side_prof = [(-0.195, 0.80), (-0.195, 0.835), (-0.080, 1.035), (-0.015, 1.055), (0.065, 1.055), (0.125, 1.035), (0.195, 0.80)]
    crown_prof = [(-0.095, 1.008), (-0.080, 1.035), (-0.015, 1.055), (0.065, 1.055), (0.125, 1.035), (0.195, 0.80), (0.135, 0.80), (0.090, 0.990), (-0.085, 0.990)]
    for i, (w, s) in enumerate((("PJ_Hijau", "ORGANIK"), ("PJ_Kuning", "ANORGANIK"), ("PJ_Merah", "B3"))):
        x = (i - 1) * 0.54
        b = Geo()
        # Badan tong fiberglass meruncing duduk pas di atas palang bawah (z = 0,195) sampai bibir (z = 0,80)
        q_bot = bulat(kotak2(0.33, 0.29), 0.04, pilih(t, 1, 3, 5))
        q_top = bulat(kotak2(0.42, 0.37), 0.048, pilih(t, 1, 3, 5))
        q_rim = bulat(kotak2(0.45, 0.40), 0.052, pilih(t, 1, 3, 5))
        q_in = bulat(kotak2(0.39, 0.34), 0.044, pilih(t, 1, 3, 5))
        rings = [(q_bot, 0.195), (q_bot, 0.210), (q_top, 0.76), (q_rim, 0.76), (q_rim, 0.80), (q_in, 0.80)]
        P = np.array([np.c_[q * 1.0, np.full(len(q), z)] for q, z in rings])
        b.kisi(P, w, tutup_v=True, balik=True)
        b.tambah(P[0], [tuple(range(len(q_bot)))[::-1]], w)
        b.tambah(P[-1], [tuple(range(len(q_in)))], "BG_Gelap")
        # Tudung lengkung berlubang depan (mulut nyata untuk tutup ayun)
        b.lempeng(side_prof, -0.22, -0.155, w, "yz")
        b.lempeng(side_prof, 0.155, 0.22, w, "yz")
        b.balok((-0.155, -0.195, 0.80), (0.155, -0.135, 0.835), w)
        b.lempeng(crown_prof, -0.155, 0.155, w, "yz")
        b.balok((-0.155, -0.01, 0.80), (0.155, 0.02, 1.005), "BG_Gelap")
        b.balok((-0.20, -0.15, 0.80), (0.20, 0.15, 0.815), "BG_Gelap")
        # Pin engsel samping penghubung tong ke tiang
        if t:
            for sx in (-1, 1):
                b.silinder((sx * 0.195, 0, 0.64), (sx * 0.27, 0, 0.64), 0.012, "PJ_Galvanis", 8)
                if t == DETAIL:
                    b.silinder((sx * 0.284, 0, 0.64), (sx * 0.292, 0, 0.64), 0.018, "PJ_Hitam", 6)
            lbl = Geo()
            lbl.balok((-0.145, -0.004, -0.070), (0.145, 0.004, 0.070), "PJ_Putih", 0.002 if t == DETAIL else 0)
            if t == SEMI:
                lbl.balok((-0.115, -0.006, 0.018), (0.115, -0.003, 0.042), w)
                lbl.balok((-0.115, -0.006, -0.030), (0.115, -0.003, -0.006), "PJ_Hitam")
            else:
                lbl.tulisan(s, (0, -0.006, 0.0), 0.052, "PJ_Hitam", 0.002, "xz", lebar_maks=0.25)
            b.gabung(lbl, putar(tilt, 0, 0), (0, -0.172, 0.52))
        g.gabung(b, geser=(x, 0, 0))
        d = Geo().kotak((0, 0, -0.0825), (0.295, 0.014, 0.165), "PJ_Hitam", r * 0.4)
        if t == DETAIL:
            d.kotak((0, -0.009, -0.145), (0.22, 0.008, 0.018), "PJ_Tiang", 0.003)
        objek(f"Tutup_{i + 1}", d, akar, (x, -0.082, 1.005), rot=(-28.0, 0, 0), gerak="ayun", sumbu="x", maks=55.0, fungsi="tutup")
    objek("Rangka", g, akar)


def isolator(g, t, c, s=1.0):
    n = pilih(t, 5, 10, 18)
    g.bubut([(0.022 * s, 0), (0.022 * s, 0.08 * s), (0.055 * s, 0.09 * s), (0.075 * s, 0.10 * s), (0.05 * s, 0.13 * s), (0.065 * s, 0.145 * s), (0.04 * s, 0.18 * s), (0.045 * s, 0.21 * s), (0.02 * s, 0.24 * s), (0, 0.24 * s)][::pilih(t, 2, 1, 1)] if t else [(0.05 * s, 0), (0.06 * s, 0.12 * s), (0, 0.24 * s)], "PJ_Porselen", n, c)


def tiang_listrik(t):
    akar = simpul("Tiang_Listrik", jenis="perabot", tinggi=11.0, kawat=[-0.85, 10.93, 0.0, 11.33, 0.85, 10.93], kabel_rendah=[0.19, 8.0])
    g = Geo()
    n = pilih(t, 6, 14, 28)
    g.silinder((0, 0, 0), (0, 0, 11.0), 0.17, "BG_Beton", n, 0.105)
    for y in (-0.10, 0.10):  # palang baja ganda
        g.balok((-1.0, y - 0.03, 10.58), (1.0, y + 0.03, 10.68), "PJ_Galvanis")
    for x in (-0.85, 0.85):
        isolator(g, t, (x, 0, 10.68))
        g.batang((x * 0.65, -0.1, 10.6), (0, -0.11, 10.05), 0.03, 0.03, "PJ_Galvanis")
    isolator(g, t, (0, 0, 11.0), 1.35)
    # klem kabel tegangan rendah (kabel pilin)
    g.silinder((0, 0, 7.95), (0, 0, 8.03), 0.14, "PJ_Galvanis", n).balok((0.10, -0.02, 7.95), (0.22, 0.02, 8.02), "PJ_Hitam")
    if t:
        # trafo tiang dengan sirip pendingin
        z = 6.2
        g.balok((-0.75, -0.62, z - 0.10), (0.75, -0.52, z), "PJ_Galvanis").balok((-0.75, -0.20, z - 0.10), (0.75, -0.10, z), "PJ_Galvanis")
        for x in (-0.6, 0.6):
            g.batang((x, -0.57, z - 0.08), (x * 0.25, -0.1, z - 0.95), 0.05, 0.05, "PJ_Galvanis")
        c = (0, -0.60, z + 0.45)
        g.kotak(c, (0.72, 0.42, 0.86), "PJ_Tiang", 0.02, 2)
        k = pilih(t, 0, 6, 11)
        for i in range(k):
            x = -0.32 + 0.64 * i / (k - 1)
            g.balok((x - 0.012, c[1] - 0.33, z + 0.12), (x + 0.012, c[1] - 0.20, z + 0.78), "PJ_Tiang")
            g.balok((x - 0.012, c[1] + 0.20, z + 0.12), (x + 0.012, c[1] + 0.30, z + 0.78), "PJ_Tiang")
        for x in (-0.22, 0, 0.22):
            isolator(g, t, (x, c[1], z + 0.88), 1.1)
        g.pipa(kurva([(-0.22, c[1], z + 1.13), (-0.5, -0.4, 8.6), (-0.85, -0.05, 10.70)], pilih(t, 0, 5, 10)), 0.009, "PJ_Hitam", 5).pipa(kurva([(0, c[1], z + 1.13), (0.02, -0.35, 8.8), (0, -0.14, 11.0)], pilih(t, 0, 5, 10)), 0.009, "PJ_Hitam", 5).pipa(kurva([(0.22, c[1], z + 1.13), (0.5, -0.4, 8.6), (0.85, -0.05, 10.70)], pilih(t, 0, 5, 10)), 0.009, "PJ_Hitam", 5)
        # kotak panel dan tanda bahaya
        g.kotak((0, -0.29, 1.65), (0.46, 0.24, 0.62), "PJ_Galvanis", 0.015, 2).pipa([(0.1, -0.22, 1.96), (0.1, -0.17, 3.0), (0.1, -0.16, 6.1)], 0.028, "PJ_Hitam", 8)
        q = A([-0.10, -0.08], [0.10, -0.08], [0, 0.10])
        g.lempeng(q + [0, 1.70], -0.416, -0.411, "PJ_Kuning", "xz").lempeng(np.array([(0.012, 0.055), (-0.03, -0.012), (0.0, -0.012), (-0.012, -0.06), (0.03, 0.008), (0.004, 0.008)])[::1] + [0, 1.70], -0.418, -0.416, "PJ_Hitam", "xz")
        g.tulisan("JTM 17", (0, -0.160, 2.9), 0.10, "PJ_Hitam", 0.012, "xz")
    objek("Tiang", g, akar)


def papan_iklan(t):
    akar = simpul("Papan_Iklan", jenis="perabot", tinggi=14.2, papan="10 x 5 m")
    g = Geo()
    n = pilih(t, 8, 18, 36)
    z0, W, H = 8.8, 5.0, 5.0
    g.balok((-0.9, -0.9, 0), (0.9, 0.9, 0.3), "BG_Beton", 0.03 if t else 0).silinder((0, 0, 0.3), (0, 0, z0 + 3.2), 0.42, "PJ_Tiang", n)
    if t:
        for i in range(pilih(t, 0, 8, 12)):
            a = TAU * i / pilih(t, 0, 8, 12)
            g.balok((0.52 * math.cos(a) - 0.03, 0.52 * math.sin(a) - 0.03, 0.3), (0.52 * math.cos(a) + 0.03, 0.52 * math.sin(a) + 0.03, 0.42), "PJ_Galvanis")
        for z in np.arange(1.0, z0 - 0.4, pilih(t, 1, 0.9, 0.35)):  # tangga
            g.silinder((-0.2, 0.62, z), (0.2, 0.62, z), 0.012, "PJ_Galvanis", 6)
        for x in (-0.2, 0.2):
            g.balok((x - 0.02, 0.60, 0.7), (x + 0.02, 0.64, z0), "PJ_Galvanis")
    for z in (z0 + 0.5, z0 + H / 2, z0 + H - 0.5):
        g.balok((-W + 0.3, -0.36, z - 0.09), (W - 0.3, 0.36, z + 0.09), "PJ_Tiang")
    for s in (-1, 1):
        y = s * 0.42
        g.balok((-W, min(y, y + s * 0.10), z0), (W, max(y, y + s * 0.10), z0 + H), "PJ_Galvanis")
        # titian perawatan di atas siku yang menempel ke bingkai papan
        for x in np.linspace(-W + 0.3, W - 0.3, pilih(t, 3, 5, 6)):
            g.balok((x - 0.04, min(s * 0.40, y + s * 0.95), z0 - 0.50), (x + 0.04, max(s * 0.40, y + s * 0.95), z0 - 0.42), "PJ_Tiang").balok((x - 0.04, min(s * 0.40, s * 0.48), z0 - 0.50), (x + 0.04, max(s * 0.40, s * 0.48), z0 + 0.04), "PJ_Tiang")
        g.balok((-W, min(y + s * 0.1, y + s * 0.95), z0 - 0.42), (W, max(y + s * 0.1, y + s * 0.95), z0 - 0.36), "PJ_Galvanis")
        if t:
            pagar(g, t, [(-W, y + s * 0.92, z0 - 0.36), (W, y + s * 0.92, z0 - 0.36)], 0.95, "besi", "PJ_Galvanis", 0.8, 0.018)
        for x in np.linspace(-W + 1, W - 1, pilih(t, 2, 4, 5)):
            g.pipa([(x, y + s * 0.10, z0 - 0.30), (x, y + s * 1.25, z0 - 0.20), (x, y + s * 1.45, z0 + 0.05)], 0.025, "PJ_Tiang", pilih(t, 4, 6, 8))
            g.kotak((x, y + s * 1.45, z0 + 0.12), (0.42, 0.16, 0.14), "PJ_Hitam", R=(-s * 35, 0, 0))
    for k, s in ((0, -1), (1, 1)):
        o = Geo().balok((-W + 0.12, 0.12, 0), (W - 0.12, H - 0.12, 0.02), ("PJ_Krem", "PJ_Biru")[k])
        if k == 0:
            o.balok((-W + 0.12, 0.12, 0.02), (W - 0.12, 1.22, 0.03), "PJ_Oranye")
            o.tulisan("KOPI KOTA", (-1.25, 3.25, 0.02), 1.15, "PJ_Cokelat", 0.02, "xy", 0.03, 6.6).tulisan("Hangatnya pagi Nusantara", (-1.25, 1.95, 0.02), 0.55, "PJ_Cokelat", 0.015, "xy", 0.0, 6.4).tulisan("Seduh. Duduk. Ngobrol.", (0, 0.88, 0.03), 0.42, "PJ_Putih", 0.012, "xy", 0.0, 6.0)
            cangkir(o, 3.15, 2.55, 0.95, 0.021)
        else:
            o.tulisan("AYO NAIK BUS!", (1.0, 3.45, 0.02), 0.95, "PJ_Kuning", 0.02, "xy", 0.03, 6.4).tulisan("Kota lancar, udara bersih", (1.0, 2.35, 0.02), 0.5, "PJ_Putih", 0.015, "xy", 0.0, 6.0)
            q = Geo()
            lambang_bus(q, 0, 0, 0, 1.15, "PJ_Putih", "PJ_Merah")
            o.gabung(q, np.array([[1, 0, 0], [0, 0, 1.0], [0, -1.0, 0]]), (-3.35, 2.75, 0.021))
            o.balok((-W + 0.12, 0.12, 0.02), (W - 0.12, 0.75, 0.03), "PJ_Merah")
        R = np.stack([[-s, 0, 0], [0, 0, 1], [0, s, 0]], 1).astype(float)
        g.gabung(o, R, (0, s * 0.52, z0))
    objek("Papan", g, akar)


def hidran(t):
    akar = simpul("Hidran", jenis="perabot", tinggi=0.95)
    n = pilih(t, 8, 18, 36)
    g = Geo()
    m = "PJ_Merah"
    g.bubut([(0.17, 0), (0.17, 0.03), (0.115, 0.03), (0.10, 0.07), (0.10, 0.30), (0.125, 0.31), (0.125, 0.35), (0.10, 0.36), (0.10, 0.70), (0.135, 0.71), (0.135, 0.75), (0.12, 0.76), (0.11, 0.82), (0.075, 0.87), (0.03, 0.89), (0.03, 0.94), (0, 0.95)], m, n)
    for s in (-1, 1):
        g.bubut([(0.052, 0.0), (0.052, 0.13), (0.066, 0.13), (0.066, 0.19), (0.045, 0.20), (0.02, 0.20), (0.02, 0.225), (0, 0.225)], "PJ_Kuning", n, (0, 0, 0.55), (s, 0, 0))
    g.bubut([(0.072, 0.0), (0.072, 0.12), (0.088, 0.12), (0.088, 0.19), (0.06, 0.20), (0.025, 0.20), (0.025, 0.23), (0, 0.23)], "PJ_Kuning", n, (0, 0, 0.55), (0, -1, 0))
    if t:
        b = Geo().silinder((0, 0, 0), (0, 0, 0.018), 0.012, "PJ_Tiang", 6)
        k = 8
        for z, r in ((0.03, 0.145), (0.35, 0.112), (0.75, 0.120)):
            g.ulang(b, [(r * math.cos(TAU * i / k + 0.2), r * math.sin(TAU * i / k + 0.2), z) for i in range(k)])
        if t == DETAIL:  # rantai tutup
            for s in (-1, 1):
                q = kurva([(s * 0.17, -0.055, 0.52), (s * 0.15, -0.10, 0.40), (s * 0.09, -0.095, 0.44), (s * 0.075, -0.075, 0.50)], 6)
                for i in range(0, len(q) - 1):
                    g.batang(q[i], q[i + 1], 0.012 if i % 2 else 0.005, 0.005 if i % 2 else 0.012, "PJ_Galvanis")
    objek("Hidran", g, akar)


def roda_gerobak(t, r=0.31, lebar=0.045):
    """Roda sepeda kecil berjeruji; sumbu X."""
    g = Geo()
    n = pilih(t, 12, 24, 48)
    g.bubut([(r - 0.045, -lebar * 0.35), (r - 0.02, -lebar / 2), (r, -lebar * 0.22), (r, lebar * 0.22), (r - 0.02, lebar / 2), (r - 0.045, lebar * 0.35)], "PJ_Hitam", n, sumbu=(1, 0, 0))
    g.bubut([(r - 0.065, -0.016), (r - 0.044, -0.018), (r - 0.044, 0.018), (r - 0.065, 0.016), (r - 0.065, -0.016)], "PJ_Aluminium", n, sumbu=(1, 0, 0))
    g.silinder((-0.045, 0, 0), (0.045, 0, 0), 0.026, "PJ_Tiang", pilih(t, 6, 10, 18))
    k = pilih(t, 6, 10, 18)
    for i in range(k):
        a = TAU * i / k
        s = 0.03 if i % 2 else -0.03
        g.silinder((s, 0.022 * math.cos(a), 0.022 * math.sin(a)), (0, (r - 0.055) * math.cos(a), (r - 0.055) * math.sin(a)), pilih(t, 0.008, 0.004, 0.0028), "PJ_Aluminium", pilih(t, 3, 4, 6), tutup=False)
    return g


def panci(g, t, c, r=0.2, h=0.24, isi="PJ_Kuah", tutup=False):
    n = pilih(t, 8, 18, 36)
    x, y, z = c
    g.bubut([(0, 0), (r * 0.95, 0), (r, 0.02), (r, h), (r + 0.012, h), (r + 0.012, h + 0.006), (r - 0.008, h + 0.006), (r - 0.008, h * 0.75), (0, h * 0.75)], [], n, c) if False else g.bubut([(0, 0), (r * 0.95, 0), (r, 0.02), (r, h), (r + 0.012, h), (r + 0.012, h + 0.006), (r - 0.008, h + 0.006), (r - 0.008, h * 0.75)], "PJ_Aluminium", n, c)
    if tutup:
        g.bubut([(r + 0.01, h + 0.006), (r * 0.6, h + 0.05), (0.025, h + 0.06), (0.025, h + 0.085), (0, h + 0.088)], "PJ_Aluminium", n, c)
    else:
        g.bubut([(r - 0.008, h * 0.76), (0, h * 0.76)], isi, n, c)
    if t:
        for s in (-1, 1):
            g.pipa([(x + s * r, y - 0.05, z + h * 0.75), (x + s * (r + 0.05), y - 0.04, z + h * 0.78), (x + s * (r + 0.05), y + 0.04, z + h * 0.78), (x + s * r, y + 0.05, z + h * 0.75)], 0.008, "PJ_Aluminium", 6)


def bangku_plastik(g, t, c, mat="PJ_Plastik_Merah"):
    x, y, z = c
    o = Geo().lempeng(bulat(kotak2(0.28, 0.28), 0.06, pilih(t, 1, 3, 5)), 0.42, 0.45, mat)
    for a in (-1, 1):
        for b in (-1, 1):
            o.batang((a * 0.16, b * 0.16, 0), (a * 0.115, b * 0.115, 0.42), 0.045, 0.03, mat)
    if t:
        for a, b in (((-0.145, -0.145), (0.145, -0.145)), ((0.145, -0.145), (0.145, 0.145)), ((0.145, 0.145), (-0.145, 0.145)), ((-0.145, 0.145), (-0.145, -0.145))):
            o.batang((*a, 0.16), (*b, 0.16), 0.02, 0.035, mat)
    g.gabung(o, geser=c)


def gerobak(t):
    akar = simpul("Gerobak", jenis="perabot", jari_roda=0.31, maju="+Y")
    g = Geo()
    b = pilih(t, 0, 0.008, 0.012)
    z0, z1 = 0.36, 0.98
    X, Y = 0.36, 0.82
    g.kotak((0, 0, (z0 + z1) / 2), (2 * X, 2 * Y, z1 - z0), "PJ_Plastik_Biru", b, 2)
    g.balok((-X - 0.05, -Y - 0.04, z1), (X + 0.05, Y + 0.04, z1 + 0.035), "PJ_Aluminium", b / 2)
    # panel kiri kanan
    for s in (-1, 1):
        if t:
            o = Geo().balok((-Y + 0.06, z0 + 0.07, 0), (Y - 0.06, z1 - 0.05, 0.008), "PJ_Putih").balok((-Y + 0.09, z0 + 0.10, 0.008), (Y - 0.09, z1 - 0.08, 0.012), "PJ_Merah")
            o.tulisan("BAKSO", (s * 0.24, 0.77, 0.012), 0.20, "PJ_Kuning", 0.006, "xy", 0.010, 0.82).tulisan("& MIE AYAM", (s * 0.42, 0.565, 0.012), 0.12, "PJ_Putih", 0.005, "xy", 0.004, 0.52)
            R = np.stack([[0, s, 0], [0, 0, 1], [s, 0, 0]], 1).astype(float)
            g.gabung(o, R, (s * X, 0, 0))
        else:
            g.balok((s * X - 0.01, -Y + 0.1, z0 + 0.1), (s * X + 0.01, Y - 0.1, z1 - 0.08), "PJ_Merah")
    # lemari kaca di depan
    c0, c1, zt = 0.10, Y - 0.02, 1.62
    for x in (-X + 0.02, X - 0.02):
        for y in (c0, c1):
            g.balok((x - 0.014, y - 0.014, z1 + 0.03), (x + 0.014, y + 0.014, zt), "PJ_Aluminium")
    g.balok((-X, c0 - 0.02, zt - 0.02), (X, c1 + 0.02, zt), "PJ_Aluminium").balok((-X + 0.02, c0, 1.30), (X - 0.02, c1, 1.312), "BG_Kaca_Bening")
    for a, q in (((-X + 0.012, c0, z1 + 0.04), (-X + 0.018, c1, zt - 0.02)), ((X - 0.018, c0, z1 + 0.04), (X - 0.012, c1, zt - 0.02)), ((-X + 0.02, c1 - 0.003, z1 + 0.04), (X - 0.02, c1 + 0.003, zt - 0.02))):
        g.balok(a, q, "BG_Kaca_Bening")
    if t:
        rng = np.random.default_rng(5)
        o = Geo().bola((0, 0, 0), 0.036, "PJ_Kuah", pilih(t, 0, 7, 12), pilih(t, 0, 4, 8))
        g.ulang(o, [(-0.24 + 0.08 * i + 0.02 * (j % 2), 0.20 + 0.075 * j, z1 + 0.07) for i in range(3) for j in range(4)] + [(-0.20 + 0.08 * i, 0.24 + 0.075 * j, z1 + 0.125) for i in range(2) for j in range(3)])
        for i in range(pilih(t, 0, 3, 8)):  # gulungan mi
            g.bubut([(0.07, 0), (0.075, 0.03), (0.05, 0.06), (0.02, 0.05), (0.02, 0.0)], "PJ_Kuning", 10, (0.05 + 0.16 * (i % 2), 0.22 + 0.15 * (i // 2), z1 + 0.036))
        for i in range(pilih(t, 0, 4, 9)):  # mangkuk bertumpuk
            g.bubut([(0.035, 0), (0.04, 0.012), (0.078, 0.05), (0.082, 0.05), (0.045, 0.008), (0, 0.008)], "PJ_Putih", pilih(t, 0, 10, 20), (-0.20, 0.26, 1.312 + i * 0.016))
        for i in range(3):  # botol saus
            y = 0.52 + i * 0.10
            g.bubut([(0.03, 0), (0.03, 0.13), (0.012, 0.17), (0.012, 0.20), (0, 0.20)], ("PJ_Merah", "PJ_Hitam", "PJ_Oranye")[i], pilih(t, 0, 8, 16), (0.18, y, 1.312))
    panci(g, t, (0.0, -0.22, z1 + 0.035), 0.25, 0.30, tutup=False)
    panci(g, t, (0.0, -0.64, z1 + 0.035), 0.13, 0.16, tutup=True)
    # atap
    for x in (-X + 0.02, X - 0.02):
        g.balok((x - 0.012, -Y, z1), (x + 0.012, -Y + 0.025, 2.078), "PJ_Aluminium").balok((x - 0.012, c1 - 0.012, zt), (x + 0.012, c1 + 0.012, 2.125), "PJ_Aluminium")
    v = np.linspace(-1, 1, pilih(t, 3, 7, 13))
    P = np.array([[(q * (X + 0.22), y, 2.04 + 0.07 * (1 - q * q) + 0.05 * (y + Y) / (2 * Y)) for q in v] for y in (-Y - 0.14, Y + 0.18)])
    g.kisi(P, "PJ_Merah", balik=True).kisi(P - [0, 0, 0.012], "PJ_Putih")
    if t:
        for s in (-1, 1):  # rumbai papan nama
            o = Geo().balok((-Y, 0, 0), (Y, 0.17, 0.01), "PJ_Kuning").tulisan("BAKSO PAK KUMIS", (0, 0.085, 0.01), 0.115, "PJ_Merah", 0.004, "xy", 0.004, 1.5)
            g.gabung(o, np.stack([[0, s, 0], [0, 0, 1], [s, 0, 0]], 1).astype(float), (s * (X + 0.20), 0, 1.89))
    # rangka, gagang, kaki
    for x in (-X + 0.03, X - 0.03):
        g.pipa([(x, Y - 0.05, z0 - 0.02), (x, -Y, z0 - 0.02), (x, -Y - 0.18, 0.88), (x, -Y - 0.42, 0.96)], 0.018, "PJ_Tiang", pilih(t, 5, 8, 12))
    g.silinder((-X + 0.03, -Y - 0.42, 0.96), (X - 0.03, -Y - 0.42, 0.96), 0.018, "PJ_Tiang", pilih(t, 5, 8, 12))
    for x in (-X + 0.05, X - 0.05):
        g.balok((x - 0.018, Y - 0.14, 0), (x + 0.018, Y - 0.10, z0), "PJ_Tiang")
    g.silinder((-X - 0.12, -0.12, 0.31), (X + 0.12, -0.12, 0.31), 0.014, "PJ_Tiang", 8)
    if t:  # tabung gas melon
        g.bubut([(0.10, 0), (0.11, 0.02), (0.135, 0.06), (0.14, 0.14), (0.12, 0.21), (0.05, 0.245), (0.05, 0.26), (0.09, 0.26), (0.09, 0.32), (0.08, 0.32), (0.08, 0.27), (0, 0.27)], "PJ_Melon", pilih(t, 0, 12, 24), (0.0, -Y - 0.05, z0 + 0.0))
        g.balok((-0.17, -Y - 0.21, z0 - 0.03), (0.17, -Y + 0.02, z0), "PJ_Tiang")
        bangku_plastik(g, t, (0.95, 0.35, 0.005)), bangku_plastik(g, t, (0.98, -0.30, 0.005), "PJ_Plastik_Biru"), bangku_plastik(g, t, (-0.95, 0.10, 0.005))
    objek("Gerobak", g, akar)
    r = mesh("Roda_Gerobak", roda_gerobak(t))
    for s, w in ((-1, "L"), (1, "R")):
        objek("Wheel_" + w, r, akar, (s * (X + 0.075), -0.12, 0.31), gerak="putar", sumbu="x")


def warung(t):
    akar = simpul("Warung", jenis="perabot", ukuran="4 x 3 m")
    g = Geo()
    X, Y = 2.0, 1.4
    g.balok((-X - 0.15, -Y - 0.1, 0), (X + 0.15, Y + 0.15, 0.10), "BG_Beton")
    for x in (-X, -0.66, 0.66, X):
        g.balok((x - 0.045, -Y - 0.045, 0.1), (x + 0.045, -Y + 0.045, 2.55), "PJ_Kayu").balok((x - 0.045, Y - 0.045, 0.1), (x + 0.045, Y + 0.045, 2.2), "PJ_Kayu")
    # dinding papan: belakang penuh, samping penuh, depan separuh
    def papan(a, b, z0, z1):
        a, b = np.asarray(a, float), np.asarray(b, float)
        k = pilih(t, 1, 5, 11) if z1 - z0 > 1.2 else pilih(t, 1, 3, 5)
        for i in range(k):
            h0, h1 = z0 + (z1 - z0) * i / k, z0 + (z1 - z0) * (i + 1) / k - (0.008 if t else 0)
            g.batang((*a, (h0 + h1) / 2), (*b, (h0 + h1) / 2), 0.022, h1 - h0, "PJ_Kayu", atas=(0, 0, 1)) if False else g.balok((min(a[0], b[0]) - 0.011, min(a[1], b[1]) - 0.011, h0), (max(a[0], b[0]) + 0.011, max(a[1], b[1]) + 0.011, h1), "PJ_Kayu")
    papan((-X, Y), (X, Y), 0.12, 2.15)
    papan((-X, -Y), (-X, Y), 0.12, 2.2)
    papan((X, -Y), (X, Y), 0.12, 1.2)
    papan((-X, -Y), (X, -Y), 0.12, 0.92)
    g.balok((-X - 0.06, -Y - 0.34, 0.92), (X + 0.06, -Y + 0.14, 0.97), "PJ_Kayu", 0.01 if t else 0)
    # atap seng miring dan terpal depan
    atap_bidang(g, t, [(X + 0.4, Y + 0.45, 2.18), (-X - 0.4, Y + 0.45, 2.18), (-X - 0.4, -Y - 0.35, 2.72), (X + 0.4, -Y - 0.35, 2.72)], ("BG_Seng",) * 3, rinci=False)
    k = pilih(t, 2, 8, 16)
    u = np.linspace(0, 1, k + 1)
    P = np.array([[(x, -Y - 0.30 - 1.35 * v, 2.62 - 0.52 * v - 0.07 * math.sin(math.pi * v) + (0.03 * math.sin(x * 4.2) * v)) for x in -X - 0.35 + (2 * X + 0.7) * u] for v in np.linspace(0, 1, pilih(t, 2, 4, 8))])
    g.kisi(P, "PJ_Terpal_Oranye")
    for x in (-X - 0.3, X + 0.3):
        g.silinder((x, -Y - 1.62, 0), (x, -Y - 1.62, 2.12), 0.028, "PJ_Kayu", pilih(t, 5, 8, 12))
    # spanduk
    n = pilih(t, 2, 8, 16)
    xs = np.linspace(-X + 0.05, X - 0.05, n + 1)
    S = np.array([[(x, -Y - 1.68 - 0.02 * math.sin(x * 5), z - 0.03 * math.sin((x + X) / (2 * X) * math.pi)) for x in xs] for z in (1.62, 2.10)])
    g.kisi(S, "PJ_Spanduk", balik=True)
    if t:
        g.tulisan("WARUNG NASI & KOPI", (0, -Y - 1.708, 1.84), 0.28, "PJ_Merah", 0.004, "xz", 0.008, 3.5)
        # etalase, stoples, nasi bungkus, pisang, renteng sachet
        g.balok((-1.75, -Y - 0.24, 0.97), (-0.75, -Y + 0.06, 0.985), "PJ_Aluminium")
        for a, q in (((-1.75, -Y - 0.24, 0.98), (-0.75, -Y - 0.235, 1.42)), ((-1.75, -Y - 0.24, 0.98), (-1.745, -Y + 0.06, 1.42)), ((-0.755, -Y - 0.24, 0.98), (-0.75, -Y + 0.06, 1.42)), ((-1.75, -Y - 0.24, 1.42), (-0.75, -Y + 0.06, 1.428)), ((-1.74, -Y - 0.23, 1.19), (-0.76, -Y + 0.05, 1.196))):
            g.balok(a, q, "BG_Kaca_Bening")
        for i in range(5):
            x = -1.62 + i * 0.185
            g.bubut([(0.07, 0), (0.078, 0.03), (0.05, 0.022), (0, 0.02)], "PJ_Putih", pilih(t, 0, 10, 18), (x, -Y - 0.09, 0.988)).bola((x, -Y - 0.09, 1.012), (0.055, 0.055, 0.035), ("PJ_Nasi", "PJ_Kuah", "PJ_Jajan_2", "PJ_Oranye", "PJ_Cokelat")[i], 10, 6)
            g.bubut([(0.06, 0), (0.066, 0.02), (0.05, 0.015), (0, 0.014)], "PJ_Putih", pilih(t, 0, 10, 18), (x, -Y - 0.09, 1.198)).bola((x, -Y - 0.09, 1.215), (0.045, 0.045, 0.028), ("PJ_Kuning", "PJ_Cokelat", "PJ_Oranye", "PJ_Jajan_2", "PJ_Nasi")[i], 10, 6)
        for i in range(6):
            x = -0.45 + i * 0.17
            g.bubut([(0.062, 0), (0.066, 0.02), (0.066, 0.15), (0.05, 0.17), (0.055, 0.175), (0.055, 0.20), (0, 0.205)], ("PJ_Kuning", "PJ_Merah", "PJ_Krem", "PJ_Oranye", "PJ_Cokelat", "PJ_Jajan_4")[i], pilih(t, 0, 10, 20), (x, -Y - 0.18, 0.97))
        g.bubut([(0.075, 0), (0.08, 0.02), (0.08, 0.26), (0.05, 0.30), (0.045, 0.34), (0, 0.345)], "PJ_Plastik_Merah", pilih(t, 0, 12, 24), (0.95, -Y - 0.12, 0.97))
        panci(g, t, (1.45, -Y - 0.10, 0.97), 0.16, 0.18, tutup=True)
        rng = np.random.default_rng(6)
        yk = -Y - 0.32  # kawat gantungan renteng, digantung ke atap
        g.silinder((-X, yk, 2.462), (X, yk, 2.462), 0.005, "PJ_Hitam", 5)
        for x in (-X + 0.02, -0.66, 0.66, X - 0.02):
            g.batang((x, yk, 2.46), (x, -Y, 2.50), 0.02, 0.02, "PJ_Kayu").silinder((x, yk, 2.46), (x, yk, 2.70), 0.005, "PJ_Hitam", 5)
        g.silinder((1.78, -Y - 0.30, 2.28), (1.78, yk, 2.462), 0.006, "PJ_Hitam", 5)
        for i in range(pilih(t, 0, 12, 22)):
            x = -1.85 + 3.7 * i / (pilih(t, 0, 12, 22) - 1)
            k = 6
            for j in range(k):
                z = 2.42 - j * 0.085
                g.tambah([(x - 0.035, -Y - 0.32, z - 0.04), (x + 0.035, -Y - 0.32, z - 0.04), (x + 0.035, -Y - 0.32, z + 0.04), (x - 0.035, -Y - 0.32, z + 0.04)], [(0, 1, 2, 3)], f"PJ_Jajan_{(i * 7 + i // 3) % 6}")
        for i in range(9):  # sisir pisang gantung
            a = -0.9 + 1.8 * i / 8
            q = kurva([(1.78 + 0.02 * a, -Y - 0.30, 2.30), (1.78 + 0.05 * a, -Y - 0.36 , 2.22), (1.78 + 0.085 * a, -Y - 0.36, 2.12)], 4)
            g.pipa(q, [0.010, 0.018, 0.021, 0.022, 0.021, 0.020, 0.018, 0.012, 0.005][:len(q)], "PJ_Kuning", 6)
        g.silinder((0, 0.1, 2.45), (0, 0.1, 2.10), 0.004, "PJ_Hitam", 4).bola((0, 0.1, 2.05), 0.05, "PJ_Nyala_Lampu", 12, 8)
        # rak belakang
        for z in (0.9, 1.35, 1.8):
            g.balok((-1.8, Y - 0.30, z), (1.8, Y - 0.03, z + 0.025), "PJ_Kayu")
            for i in range(pilih(t, 0, 9, 16)):
                x = -1.68 + 3.36 * i / (pilih(t, 0, 9, 16) - 1)
                g.balok((x - 0.07, Y - 0.24, z + 0.025), (x + 0.07, Y - 0.10, z + 0.025 + rng.uniform(0.14, 0.30)), f"PJ_Jajan_{rng.integers(6)}")
    # bangku panjang
    g.balok((-1.7, -Y - 0.98, 0.42), (1.3, -Y - 0.72, 0.46), "PJ_Kayu", 0.006 if t == DETAIL else 0)
    for x in (-1.55, 1.15):
        for y in (-0.95, -0.76):
            g.balok((x - 0.025, -Y + y - 0.025, 0), (x + 0.025, -Y + y + 0.025, 0.42), "PJ_Kayu")
    if t:
        g.bubut([(0.10, 0), (0.11, 0.02), (0.135, 0.06), (0.14, 0.14), (0.12, 0.21), (0.05, 0.245), (0.05, 0.26), (0.09, 0.26), (0.09, 0.32), (0.08, 0.32), (0.08, 0.27), (0, 0.27)], "PJ_Melon", pilih(t, 0, 12, 24), (2.35, -0.9, 0))
        g.bubut([(0.10, 0), (0.11, 0.02), (0.135, 0.06), (0.14, 0.14), (0.12, 0.21), (0.05, 0.245), (0.05, 0.26), (0.09, 0.26), (0.09, 0.32), (0.08, 0.32), (0.08, 0.27), (0, 0.27)], "PJ_Melon", pilih(t, 0, 12, 24), (2.42, -0.55, 0))
        for i in range(3):  # krat minuman
            g.balok((2.2, 0.2, i * 0.27), (2.62, 0.55, i * 0.27 + 0.25), ("PJ_Plastik_Merah", "PJ_Plastik_Biru", "PJ_Plastik_Merah")[i], 0.012)
    objek("Warung", g, akar)


def gapura(t):
    akar = simpul("Gapura", jenis="perabot", lebar_bersih=6.4, tinggi_bersih=4.7)
    g = Geo()
    b = 0.012 if t == DETAIL else 0
    for s in (-1, 1):
        x = s * 4.0
        def tumpuk(w, d, z0, z1, mat, r=b):
            g.balok((x - w / 2, -d / 2, z0), (x + w / 2, d / 2, z1), mat, r)
        tumpuk(1.9, 1.7, 0, 0.35, "BG_Batu_Alam")
        tumpuk(1.7, 1.5, 0.35, 0.55, "PJ_Putih")
        tumpuk(1.35, 1.2, 0.55, 4.2, "PJ_Bata")
        for z in (0.95, 3.75):
            tumpuk(1.47, 1.32, z, z + 0.12, "PJ_Putih")
        for sy in (-1, 1):
            g.balok((x - 0.42, min(sy * 0.6, sy * 0.63), 1.25), (x + 0.42, max(sy * 0.6, sy * 0.63), 3.5), "PJ_Putih").balok((x - 0.34, min(sy * 0.6, sy * 0.645), 1.33), (x + 0.34, max(sy * 0.6, sy * 0.645), 3.42), "PJ_Bata_Merah")
            if t:  # hiasan belah ketupat bertingkat
                for k, w in enumerate((0.26, 0.18, 0.09)):
                    q = A([0, -w * 1.5], [w, 0], [0, w * 1.5], [-w, 0])
                    y = sy * (0.645 + 0.012 * k)
                    g.lempeng(q + [x, 2.4], min(y, y + sy * 0.014), max(y, y + sy * 0.014), ("PJ_Emas", "PJ_Bata_Merah", "PJ_Emas")[k], "xz")
        # mahkota bersusun
        z = 4.2
        for w, d, h, m in ((1.75, 1.55, 0.16, "PJ_Putih"), (1.5, 1.32, 0.34, "PJ_Bata"), (1.62, 1.44, 0.12, "PJ_Putih"), (1.2, 1.06, 0.34, "PJ_Bata"), (1.3, 1.16, 0.10, "PJ_Putih"), (0.85, 0.75, 0.32, "PJ_Bata"), (0.95, 0.85, 0.09, "PJ_Putih"), (0.5, 0.45, 0.3, "PJ_Bata")):
            tumpuk(w, d, z, z + h, m)
            z += h
        g.bubut([(0.2, 0), (0.24, 0.08), (0.12, 0.16), (0.17, 0.32), (0.08, 0.5), (0.0, 0.72)], "PJ_Emas", pilih(t, 6, 10, 20), (x, 0, z))
        if t:
            for sx in (-1, 1):
                for sy in (-1, 1):
                    g.lempeng(A([0, 0], [0.30, 0], [0.34, 0.42], [0.18, 0.2], [0.05, 0.16]) * [sx, 1] + [x + sx * 0.5, 4.36] if sx > 0 else (A([0, 0], [0.30, 0], [0.34, 0.42], [0.18, 0.2], [0.05, 0.16]) * [sx, 1] + [x + sx * 0.5, 4.36])[::-1], sy * 0.68 - 0.04, sy * 0.68 + 0.04, "PJ_Emas", "xz")
            g.balok((x - 0.09, -0.80, 2.95), (x + 0.09, -0.645, 3.2), "PJ_Nyala_Lampu", 0.02)
    # balok melintang dan papan tulisan
    g.balok((-3.35, -0.35, 4.72), (3.35, 0.35, 5.0), "PJ_Putih", b).balok((-3.35, -0.28, 5.0), (3.35, 0.28, 6.4), "PJ_Bata_Merah", b).balok((-3.35, -0.35, 6.4), (3.35, 0.35, 6.54), "PJ_Putih", b)
    for s, a in ((-1, "xz"), (1, "-xz")):
        g.balok((-2.95, min(s * 0.28, s * 0.31), 5.07), (2.95, max(s * 0.28, s * 0.31), 5.98), "PJ_Hijau")
        g.tulisan("SELAMAT DATANG", (0, s * 0.31, 5.68), 0.36, "PJ_Emas", 0.02, a, 0.008, 5.4).tulisan("DESA SUKAMAJU", (0, s * 0.31, 5.29), 0.30, "PJ_Putih", 0.02, a, 0.006, 4.6)
    # atap kecil
    limas(g, t, -2.7, -0.45, 2.7, 0.45, 6.54, 40, 0.42)
    objek("Gapura", g, akar)
