"""niaga.py: bangunan niaga (mal, ruko, gedung parkir, minimarket, SPBU, pasar, gudang). Muka bangunan -Y. Semua merek rekaan."""
from bangunan import *
from gedung import antena, balkon, ruang_mesin, var_jendela

bahan("NG_Merah", "#c8332b", 0.5)
bahan("NG_Kuning", "#f3b929", 0.5)
bahan("NG_Hijau", "#2d8f55", 0.5)
bahan("NG_Biru", "#2367b5", 0.5)
bahan("NG_Ungu", "#74479b", 0.5)
bahan("NG_Jingga", "#e87b27", 0.5)
bahan("NG_Toska", "#1f9a9a", 0.5)
bahan("NG_Panel", "#e9e7e1", 0.42, 0.15)
bahan("NG_Panel_Gelap", "#50565b", 0.42, 0.35)
bahan("NG_Lantai_Hijau", "#5d8f70", 0.8)
bahan("NG_Garis", "#f4f4ef", 0.8)
bahan("NG_Garis_Kuning", "#f0c02c", 0.8)
bahan("NG_Layar", "#3f8fe0", 0.3, pijar=0.7)
bahan("NG_Karet", "#26282a", 0.9)
bahan("NG_Sayur_A", "#5e9a3a", 0.85)
bahan("NG_Sayur_B", "#d8482f", 0.7)
bahan("NG_Sayur_C", "#eda22f", 0.7)
bahan("NG_Sayur_D", "#e9dfc3", 0.8)
bahan("NG_Terpal_A", "#2f74c0", 0.75, dua_sisi=True)
bahan("NG_Terpal_B", "#d6603a", 0.75, dua_sisi=True)
bahan("NG_Terpal_C", "#e9e4d6", 0.75, dua_sisi=True)
for i, w in enumerate(("#c23b33", "#2f6fb5", "#e3b23a", "#f1efe8", "#3c8f5a", "#6b6f74")):
    bahan(f"NG_Barang_{i}", w, 0.6)


def garis_parkir(g, x0, y0, n, w=2.5, p=5.0, z=0.13, mat="NG_Garis", arah=1):
    for i in range(n + 1):
        g.bidang((x0 + w * i - 0.05, y0, z), (x0 + w * i + 0.05, y0, z), (x0 + w * i + 0.05, y0 + p * arah, z), (x0 + w * i - 0.05, y0 + p * arah, z), mat, None) if arah > 0 else g.bidang((x0 + w * i - 0.05, y0 - p, z), (x0 + w * i + 0.05, y0 - p, z), (x0 + w * i + 0.05, y0, z), (x0 + w * i - 0.05, y0, z), mat, None)


def mal(t):
    akar = akar_bangunan("Mal", lantai=4, tinggi_lantai=5.0)
    g = Geo()
    H = 21.0
    x0, x1, y0, y1 = -36, 36, -20, 24
    P = persegi(x0, y0, x1, y1)
    M = muka_semua(g, t, P, 0)
    # muka depan: panel logam berpola di kiri dan kanan atrium
    f = M[0]
    rng = np.random.default_rng(4)
    for a, b, w in ((0, 26, ("NG_Panel", "NG_Panel", "NG_Toska")), (46, 72, ("NG_Panel", "NG_Panel", "NG_Jingga"))):
        f.dinding([], 0, 5.4, "BG_Kusen_Gelap", u0=a, u1=b)
        nu, nv = pilih(t, 4, 9, 13), pilih(t, 2, 4, 6)
        U, V = np.linspace(a, b, nu + 1), np.linspace(5.4, H, nv + 1)
        for i in range(nu):
            for j in range(nv):
                m = w[rng.choice(3, p=(0.5, 0.33, 0.17))]
                d = rng.choice((0.12, 0.3, 0.5)) if t else 0.05
                f.balok(U[i] + 0.02, U[i + 1] - 0.02, V[j] + 0.02, V[j + 1] - 0.02, 0, d, m, 0.03 if t == DETAIL else 0)
        # etalase toko di lantai dasar
        n = 5
        k = (b - a) / n
        sat = [(1, jendela(t, k - 0.8, 3.6, 0.25, (3, 1), "BG_Kusen_Gelap", x, 0.06, 0)) for x in ("BG_Kaca_Dua", "BG_Kaca", "BG_Kaca_Lampu")]
        f.acak(sat, [(a + k * (i + 0.5), 0.35) for i in range(n)], 3, 0.28)
        for i, (nm, c) in enumerate(zip(("KOPI KITA", "BATIK 88", "SEPATU", "GAWAI", "ROTI PAGI") if a == 0 else ("BIOSKOP", "MAINAN", "BUKU", "OPTIK", "BUSANA"), ("NG_Hijau", "NG_Merah", "NG_Biru", "BG_Kusen_Gelap", "NG_Kuning"))):
            papan_nama(f, t, nm, a + k * (i + 0.5), 4.15, k - 0.6, 0.95, c, "BG_Putih" if c != "NG_Kuning" else "BG_Kusen_Gelap", 0.3, 0.16, 0.42)
    # atrium kaca melengkung menonjol
    s = np.radians(np.linspace(-90, 90, pilih(t, 5, 9, 15)))
    d = np.c_[10.0 * np.sin(s), y0 - 5.5 * np.cos(s)]
    for i, m in enumerate(muka_semua(g, t, d, 0)[:-1]):
        tirai_kaca(m, t, 0.3, 4, 5.6, 1.6, 0.0, tegak=0.10, datar=0.12, rangka_="BG_Kusen", benih=i, miring=0.004)
    g.lempeng(np.vstack([d, [(10, y0 + 6), (-10, y0 + 6)]]), 22.7, 23.7, "NG_Panel")
    g.lempeng(np.vstack([d * [1.05, 1] - [0, 0.6], [(10.5, y0 + 6), (-10.5, y0 + 6)]]), 23.7, 24.1, "NG_Merah")
    a = Muka(g, t, (-10, y0 - 5.6), (10, y0 - 5.6), 24.1)
    a.tulis("KOTA MALL", 10, 1.75, 2.9, "NG_Merah", 0.45, 0.0, 19)
    for u in np.linspace(2, 18, 7):
        a.balok(u - 0.06, u + 0.06, 0, 0.5, 0.1, 0.25, "BG_Logam_Gelap")
    e = Muka(g, t, (-6, y0 - 4.6), (6, y0 - 4.6))
    g.balok((-6.5, y0 - 9.2, 4.4), (6.5, y0 - 4.2, 4.85), "NG_Merah", 0.08 if t else 0)
    for x in (-5.6, 5.6):
        g.silinder((x, y0 - 8.4, 0.1), (x, y0 - 8.4, 4.4), 0.22, "BG_Logam", pilih(t, 6, 12, 24))
    e.pasang(pintu(t, 3.0, 3.2, 0.04, 4, "BG_Kusen_Gelap", "BG_Kusen_Gelap", "BG_Kaca_Dua"), [(3, 0.3), (9, 0.3)], 1.15)
    f.dinding([], 0, H, "BG_Dinding_Dua", u0=26, u1=46)
    # layar iklan di sayap kanan
    f.balok(52, 66, 9.6, 17.6, 0.5, 0.95, "BG_Kusen_Gelap", 0.08 if t else 0)
    f.balok(52.4, 65.6, 10.0, 17.2, 0.95, 1.0, "NG_Layar")
    if t:
        f.tulis("DISKON", 59, 14.6, 1.9, "BG_Putih", 0.05, 1.0).tulis("AKHIR TAHUN", 59, 12.2, 1.0, "NG_Kuning", 0.05, 1.0)
        # huruf penanda sayap kiri
        f.balok(3.5, 22.5, 18.3, 20.3, 0.4, 0.62, "NG_Toska", 0.05).tulis("SUPERMARKET", 13, 19.3, 1.15, "BG_Putih", 0.10, 0.62, 17.5)
    # sisi lain: panel bergelombang berpita dan kisi parkir
    for i in (1, 2, 3):
        m = M[i]
        m.dinding([], 0, H, "NG_Panel")
        if t:
            m.pasang(Geo().balok((-0.04, 0, 0), (0.04, H - 6.0, 0.10), "BG_Dinding_Dua"), [(u, 5.6) for u in np.arange(1.0, m.L, pilih(t, 9, 3.0, 1.5))])
            m.balok(0, m.L, 5.2, 5.6, 0, 0.18, "NG_Toska").balok(0, m.L, 0, 1.0, 0, 0.08, "NG_Panel_Gelap")
        if i == 2:  # bongkar muat
            m.pasang(rolling(t, 4.4, 4.2, 0.0), [(u, 1.0) for u in (10, 17, 24)], 0.12)
            m.balok(6, 28, 0, 1.0, 0, 2.6, "BG_Beton")
            m.balok(6, 28, 5.4, 5.65, 0, 3.4, "BG_Logam_Gelap")
    # atap: parkir, tangga, lampu langit
    g.lempeng(P, H - 0.1, H, "BG_Dak")
    parapet(g, P, H, 1.3, "NG_Panel", 0.3, 0.06, t=t)
    ruang_mesin(g, t, 20, 12, 30, 21, H, 4.0, "NG_Panel")
    ruang_mesin(g, t, -31, 12, -21, 21, H, 4.0, "NG_Panel")
    n = pilih(t, 4, 8, 14)
    w = np.linspace(0, math.pi, pilih(t, 5, 9, 15))
    yy = np.linspace(y0 + 7, y1 - 3, n + 1)
    S = np.array([[(-7 * math.cos(q), y, H + 0.4 + 3.2 * math.sin(q)) for q in w] for y in yy])
    g.kisi(S, "BG_Kaca_A", balik=True)
    if t:
        for r in S:
            g.sapu([(-0.06, -0.06), (0.06, -0.06), (0.06, 0.06), (-0.06, 0.06)], r, "BG_Kusen")
        for j in range(0, len(w), 2):
            g.pipa(S[:, j], 0.05, "BG_Kusen", 5)
        for q in (S[0], S[-1]):
            g.tambah(q, [tuple(range(len(q))) if q is S[0] else tuple(range(len(q)))[::-1]], "BG_Kaca_A").tambah(q, [tuple(range(len(q)))[::-1] if q is S[0] else tuple(range(len(q)))], "BG_Kaca_A")
        for s_ in (-1, 1):
            g.balok((s_ * 7 - 0.2, y0 + 7, H), (s_ * 7 + 0.2, y1 - 3, H + 0.45), "BG_Kusen")
        garis_parkir(g, 10.5, y0 + 2, 9, z=H + 0.012)
        garis_parkir(g, -33, y0 + 2, 9, z=H + 0.012)
        garis_parkir(g, 10.5, y0 + 18, 9, z=H + 0.012)
        garis_parkir(g, -33, y0 + 18, 9, z=H + 0.012)
        for x in (12, 16.5):
            for y in (13, 18):
                kotak_atap(g, t, (x, y, H), (3.2, 2.6, 1.9))
        for x in (-12, -16.5):
            for y in (13, 18):
                kotak_atap(g, t, (x, y, H), (3.2, 2.6, 1.9))
    tapak(g, t, persegi(x0 - 3, y0 - 14, x1 + 3, y1 + 6), 0.1, "BG_Ubin")
    if t:
        for x in (-30, -24, -18, 18, 24, 30):
            g.balok((x - 2, y0 - 10, 0.1), (x + 2, y0 - 8.2, 0.65), "BG_Beton", 0.04)
            for d in (-1.3, 0, 1.3):
                semak(g, t, (x + d, y0 - 9.1, 0.6), 0.7, ("BG_Daun", "BG_Daun_Dua")[int(d > 0)], int(x + d * 3) + 60)
    objek("Gedung", g, akar)


TOKO = (("TOKO MAJU", "NG_Merah", "BG_Putih"), ("APOTEK SEHAT", "NG_Hijau", "BG_Putih"), ("KAFE SENJA", "BG_Kusen_Gelap", "NG_Kuning"), ("FOTOKOPI", "NG_Kuning", "BG_Kusen_Gelap"), ("BENGKEL JAYA", "NG_Biru", "BG_Putih"), ("SALON AYU", "NG_Ungu", "BG_Putih"))


def ruko(t):
    akar = akar_bangunan("Ruko", lantai=3, tinggi_lantai=3.6, unit=5)
    g = Geo()
    w, d, n = 4.5, 13.0, 5
    X0 = -w * n / 2
    z1, L = 4.0, 3.4
    H = z1 + 2 * L
    warna = ("BG_Dinding", "BG_Dinding_Dua", "BG_Dinding", "BG_Kuning_Muda", "BG_Dinding")
    for i in range(n):
        a = X0 + w * i
        m = Muka(g, t, (a, 0), (a + w, 0), 0.15)
        c = warna[i]
        lb = [(0.25, w - 0.25, 0.0, 3.1)]
        gaya = i % 3
        for f in range(2):
            v = z1 - 0.15 + L * f
            lb += [(0.55, 1.45, v + 0.05, v + 2.25), (1.75, 3.95, v + 0.9, v + 2.25)] if gaya == 0 else [(0.6, 3.9, v + 0.9, v + 2.4)] if gaya == 1 else [(0.5, 2.0, v + 0.7, v + 2.4), (2.5, 4.0, v + 0.7, v + 2.4)]
        m.dinding(lb, 0, H - 0.15, c, 0.18)
        buka = (0.86, 0.0, 0.9, 0.55, 0.88)[i]
        m.pasang(rolling(t, 4.0, 3.1, 0.16, ("BG_Logam", "NG_Biru", "BG_Logam", "NG_Hijau", "BG_Logam")[i], buka=buka, gelap=False), [(w / 2, 0)])
        if buka > 0.5 and t:  # isi toko tampak dari depan
            o = Geo()
            o.balok((-1.8, 0, -1.7), (1.8, 0.95, -1.2), "BG_Kayu", 0.02 if t == DETAIL else 0)
            rng = np.random.default_rng(i)
            for lv in (0.4, 0.95, 1.5, 2.05):
                o.balok((-1.95, lv - 0.03, -0.62 - 2.2), (1.95, lv, -0.22 - 2.2), "BG_Kayu")
                for x in np.arange(-1.85, 1.8, pilih(t, 9, 0.6, 0.27)):
                    hh = rng.uniform(0.2, 0.4)
                    o.balok((x, lv, -2.7), (x + pilih(t, 0, 0.5, 0.21), lv + hh, -2.5), f"NG_Barang_{rng.integers(6)}")
            m.pasang(o, [(w / 2, 0.02)])
            a0, a1 = 0.25, w - 0.25
            m.g.bidang(m.titik(a0, 0, -3.0), m.titik(a1, 0, -3.0), m.titik(a1, 3.1, -3.0), m.titik(a0, 3.1, -3.0), "BG_Dinding", None)
            m.g.bidang(m.titik(a0, 0.01, -0.1), m.titik(a1, 0.01, -0.1), m.titik(a1, 0.01, -3.0), m.titik(a0, 0.01, -3.0), "BG_Keramik", None)
            m.g.bidang(m.titik(a0, 3.1, -3.0), m.titik(a1, 3.1, -3.0), m.titik(a1, 3.1, -0.1), m.titik(a0, 3.1, -0.1), "BG_Lampu_Lemah", None)
            m.g.bidang(m.titik(a0, 0, -0.1), m.titik(a0, 0, -3.0), m.titik(a0, 3.1, -3.0), m.titik(a0, 3.1, -0.1), "BG_Dinding", None)
            m.g.bidang(m.titik(a1, 0, -3.0), m.titik(a1, 0, -0.1), m.titik(a1, 3.1, -0.1), m.titik(a1, 3.1, -3.0), "BG_Dinding", None)
        nm, cl, ch = TOKO[i]
        papan_nama(m, t, nm, w / 2, 3.12, w - 0.16, 0.86, cl, ch, 0.02, 0.24, 0.40)
        for f in range(2):
            v = z1 - 0.15 + L * f
            if gaya == 0:
                m.pasang(pintu(t, 0.9, 2.2, 0.15, 1, "BG_Kayu", "BG_Kusen", "BG_Kaca"), [(1.0, v + 0.05)])
                m.pasang(jendela(t, 2.2, 1.35, bagi=(3, 1), tirai=0.3 * f), [(2.85, v + 0.9)])
                m.pasang(balkon(t, 4.2, 1.05, 0.95, c, "besi", ac=True, kain=1 if f else None, benih=i), [(w / 2, v)])
            elif gaya == 1:
                m.pasang(jendela(t, 3.3, 1.5, bagi=(4, 1), kusen="BG_Kusen_Gelap", tirai=0.35 * (1 - f)), [(2.25, v + 0.9)])
                m.pasang(ac_luar(t, 0.95), [(3.4, v + 0.15)])
            else:
                m.pasang(jendela(t, 1.5, 1.7, bagi=(2, 2), atas=0.5, jeruji="BG_Putih"), [(1.25, v + 0.7), (3.25, v + 0.7)])
                m.pasang(ac_luar(t, 0.9), [(2.25, v + 0.05)])
            if t:
                m.balok(0, w, v - 0.10, v + 0.06, 0, 0.12, "BG_Dinding")
        if t:
            m.balok(-0.12, 0.12, 0, H - 0.15 + 0.9, 0, 0.22, "BG_Dinding")
            # kanopi kain bergaris
            if i in (0, 2, 3):
                kn, B = Geo(), pilih(t, 0, 6, 10)
                for k in range(B):
                    x, y = -2.05 + 4.1 * k / B, -2.05 + 4.1 * (k + 1) / B
                    kn.tambah([(x, 0, 0), (y, 0, 0), (y, -0.55, 1.5), (x, -0.55, 1.5), (y, -0.80, 1.5), (x, -0.80, 1.5)], [(3, 2, 1, 0), (5, 4, 2, 3), (0, 1, 2, 3), (3, 2, 4, 5)], (cl if k % 2 == 0 else "NG_Terpal_C"))
                m.pasang(kn, [(w / 2, 3.05)], 0.05)
    # tembok samping dan belakang
    P = persegi(X0, 0, X0 + w * n, d)
    M = muka_semua(g, t, P, 0.15)
    for i in (1, 3):
        M[i].dinding([], 0, H - 0.15 + 0.9, "BG_Dinding_Dua")
        if t and i == 1:
            M[i].balok(3.0, 11.0, 4.6, 9.4, 0, 0.06, "NG_Biru")
            M[i].tulis("DIJUAL / DISEWAKAN", 7.0, 7.6, 0.75, "BG_Putih", 0.03, 0.06, 7.4).tulis("HUBUNGI PEMILIK", 7.0, 6.1, 0.5, "NG_Kuning", 0.03, 0.06, 7.0)
    fasad(M[2], t, z1 - 0.15, L, 2, n * 2, 1.1, 1.2, 1.0, "BG_Dinding_Dua", var_jendela(t, 1.1, 1.2), 0.3, benih=2)
    M[2].dinding([], 0, z1 - 0.15, "BG_Dinding_Dua")
    M[2].pasang(pintu(t, 0.9, 2.1, 0.0, 1, "NG_Panel_Gelap", "BG_Kusen"), [(w * i + 1.2, 0) for i in range(n)], 0.05)
    if t:
        M[2].pasang(ac_luar(t, 0.9), [(w * i + 3.4, z1 + L * f + 0.1) for i in range(n) for f in (0, 1)])
        for i in range(n):
            M[2].balok(w * i + 2.2, w * i + 2.3, 0, H, 0.02, 0.12, "BG_Logam")
    g.lempeng(P, H - 0.1, H, "BG_Dak")
    for i in range(n):  # tembok pembatas dak, tandon, penutup tangga
        a = X0 + w * i
        m = Muka(g, t, (a, 0), (a + w, 0), H)
        h = (1.0, 1.35, 1.0, 1.6, 1.0)[i]
        m.balok(0, w, 0, h, -0.15, 0, warna[i]).balok(-0.05, w + 0.05, h, h + 0.1, -0.2, 0.1, "BG_Dinding")
        g.balok((a, 0, H), (a + 0.12, d, H + 0.9), "BG_Dinding_Dua")
        g.balok((a + 1.2, d - 4.4, H), (a + 4.2, d - 1.4, H + 2.3), "BG_Dinding").balok((a + 1.0, d - 4.6, H + 2.3), (a + 4.4, d - 1.2, H + 2.42), "BG_Beton")
        toren(g, t, (a + 2.7, d - 2.9, H + 2.42), 0.62, 1.4, ("BG_Toren", "BG_Toren_Biru")[i % 2], 0.35 if t else 0)
        if t:
            for x in (a + 1.5, a + 3.3):
                g.gabung(ac_luar(t), putar(90, 0, 0), (x, 3.0, H))
            g.pipa([(a + 0.6, 6, H), (a + 0.6, 6, H + 0.7), (a + 3.9, 6, H + 0.7), (a + 3.9, 6, H)], 0.02, "BG_Logam", 5)  # jemuran
    g.balok((X0 + w * n - 0.12, 0, H), (X0 + w * n, d, H + 0.9), "BG_Dinding_Dua").balok((X0, d - 0.12, H), (X0 + w * n, d, H + 0.9), "BG_Dinding_Dua")
    tapak(g, t, persegi(X0 - 0.4, -3.2, X0 + w * n + 0.4, d + 1.0), 0.15, "BG_Ubin")
    objek("Gedung", g, akar)


bahan("BG_Kuning_Muda", "#ecd9a0", 0.88, tekstur="plester", ubin=3.0)


def palang(induk, t, nama, c, L=3.4, arah=1):
    """Palang otomatis: Kotak diam, lengan pada poros sendiri (naik 0..85 derajat terhadap sumbu Y)."""
    k = Geo().kotak((0, 0, 0.52), (0.34, 0.30, 1.04), "NG_Kuning", 0.03 if t else 0, 2 if t == DETAIL else 1).kotak((0, 0, 0.03), (0.44, 0.40, 0.06), "BG_Beton")
    objek("Kotak_" + nama, k, induk, c)
    l, n = Geo(), pilih(t, 3, 8, 8)
    for i in range(n):
        l.balok((arah * (0.1 + (L - 0.1) * i / n), -0.03, -0.05), (arah * (0.1 + (L - 0.1) * (i + 1) / n), 0.03, 0.05), ("NG_Merah", "BG_Putih")[i % 2])
    l.balok((-arah * 0.45, -0.06, -0.08), (arah * 0.12, 0.06, 0.08), "BG_Kusen_Gelap")
    objek("Palang_" + nama, l, induk, (c[0], c[1] - 0.20, c[2] + 0.92), gerak="putar", sumbu="y", maks=-85.0 * arah, fungsi="palang")


def gedung_parkir(t):
    akar = akar_bangunan("Gedung_Parkir", lantai=5, tinggi_lantai=3.0)
    g = Geo()
    L, n = 3.0, 5
    x0, x1, y0, y1 = -22, 14, -15, 15
    P = persegi(x0, y0, x1, y1)
    s = pilih(t, 14, 28, 48)
    cx, cy, R0, R1 = 23.2, 2.0, 5.2, 9.6
    for f in range(1, n + 1):
        z = L * f
        g.lempeng(P, z - 0.35, z, "BG_Beton")
        for i, m in enumerate(muka_semua(g, t, P, z)):
            bagian = [(0, m.L)] if i != 1 else [(0, cy - y0 - 5.0), (cy - y0 + 5.0, m.L)]
            for a, b in bagian:
                m.balok(a, b, -0.55, 0.95, -0.18, 0.02, "BG_Dinding" if f % 2 else "BG_Dinding_Dua")
                if t:
                    m.balok(a, b, 0.95, 1.02, -0.22, 0.06, "BG_Kusen_Gelap")
                    if i in (0, 3) and f < n:  # tirai sirip berwarna
                        k = pilih(t, 0, 1.6, 0.8)
                        q = np.arange(a + 0.4, b - 0.2, k)
                        for w, mt in enumerate(("NG_Jingga", "NG_Kuning", "BG_Dinding")):
                            m.pasang(Geo().balok((-0.05, 0, 0), (0.05, L - 0.2, 0.32), mt), [(u, -0.35) for j, u in enumerate(q) if (j * 7 + f * 3) % 5 % 3 == w], 0.02)
        if t:
            for y in (y0 + 0.6, y1 - 5.6):
                garis_parkir(g, x0 + 1.4, y, 13, 2.5, 5.0, z + 0.012)
            garis_parkir(g, x0 + 1.4, -5.0, 11, 2.5, 5.0, z + 0.012)
            garis_parkir(g, x0 + 1.4, 0.2, 11, 2.5, 5.0, z + 0.012)
    for x in np.linspace(x0 + 0.5, x1 - 0.5, 6):
        for y in (y0 + 0.5, -5.2, 5.4, y1 - 0.5):
            g.balok((x - 0.27, y - 0.27, 0.1), (x + 0.27, y + 0.27, L * n), "BG_Beton")
            if t:
                g.balok((x - 0.29, y - 0.29, 0.1), (x + 0.29, y + 0.29, 1.0), "NG_Kuning")
    # jalur melingkar (heliks) naik satu lantai per putaran
    m_ = s * n
    a = np.linspace(math.pi, math.pi + TAU * n, m_ + 1)
    z = np.linspace(0.1, L * n, m_ + 1)
    c, q = np.cos(a), np.sin(a)
    pr = [(R0, -0.30), (R1, -0.30), (R1, 0.0), (R0, 0.0)]
    S = np.stack([np.stack([cx + r * c, cy + r * q, np.maximum(z + d, 0)], 1) for r, d in pr], 1)
    g.kisi(S, "BG_Beton", tutup_v=True, balik=True)
    for r, sg in ((R0 + 0.08, 1), (R1 - 0.08, 1)):
        pr = [(r - 0.08, 0), (r + 0.08, 0), (r + 0.08, 0.95), (r - 0.08, 0.95)]
        S = np.stack([np.stack([cx + e * c, cy + e * q, z + d], 1) for e, d in pr], 1)
        # celah pagar di mulut jalur menuju tiap lantai
        buka = np.abs((a + 1e-6) % TAU - math.pi) < 0.50
        for i0 in range(m_):
            if r > R0 + 1 and (buka[i0] or buka[i0 + 1]):
                continue
            g.tambah(S[i0:i0 + 2].reshape(-1, 3), [(0, 4, 5, 1)[::-1], (1, 5, 6, 2)[::-1], (2, 6, 7, 3)[::-1], (3, 7, 4, 0)[::-1]], "BG_Dinding" if r > 6 else "BG_Dinding_Dua")
    for k in range(8):
        w = TAU * k / 8 + math.pi / 8
        g.silinder((cx + R0 * 0.94 * math.cos(w), cy + R0 * 0.94 * math.sin(w), 0.1), (cx + R0 * 0.94 * math.cos(w), cy + R0 * 0.94 * math.sin(w), L * n + 0.6), 0.24, "BG_Beton", pilih(t, 6, 10, 16))
    # menara tangga dan lift dengan huruf P
    T = persegi(x0 - 4.2, y0 - 0.6, x0, y0 + 6.4)
    g.lempeng(T, 0.1, L * n + 4.2, "NG_Biru")
    g.lempeng(geser_dalam(T, -0.2), L * n + 4.2, L * n + 4.4, "BG_Dinding")
    m = Muka(g, t, T[0], T[1], 0.1)
    m.tulis("P", 2.1, L * n + 1.8, 2.8, "BG_Putih", 0.12, 0.0, tebal_huruf=0.02)
    for f in range(n):
        m.balok(0.6, 3.6, L * f + 0.7, L * f + 2.4, 0, 0.03, "BG_Kaca")
    if t:
        m.pasang(Geo().balok((-0.03, 0, 0), (0.03, 1.7, 0.08), "BG_Kusen"), [(u, L * f + 0.7) for f in range(n) for u in (0.6, 1.6, 2.6, 3.6)])
        Muka(g, t, T[3], T[0], 0.1).tulis("P", 3.5, L * n + 1.8, 2.8, "BG_Putih", 0.12, 0.0, tebal_huruf=0.02)
        f = Muka(g, t, (x0, y0), (x1, y0))
        f.balok(18, 33.5, 2.55, 3.35, 0.05, 0.4, "NG_Biru", 0.03).tulis("PARKIR UMUM", 23.2, 2.95, 0.5, "BG_Putih", 0.03, 0.4).tulis("TINGGI MAKS 2,1 M", 30.0, 2.95, 0.30, "NG_Kuning", 0.03, 0.4)
        for x in (x0 + 4, x0 + 13):  # penerangan dan sprinkler di dak
            g.silinder((x, 0, L * n), (x, 0, L * n + 5), 0.09, "BG_Logam", 8).balok((x - 0.9, -0.12, L * n + 4.95), (x + 0.9, 0.12, L * n + 5.07), "BG_Kusen").balok((x - 0.85, -0.09, L * n + 4.93), (x - 0.2, 0.09, L * n + 4.95), "BG_Lampu").balok((x + 0.2, -0.09, L * n + 4.93), (x + 0.85, 0.09, L * n + 4.95), "BG_Lampu")
    g.balok((-3.1, y0 - 3.4, 0.1), (-1.9, y0 - 1.4, 0.24), "BG_Beton").kotak((-2.5, y0 - 2.4, 1.29), (1.1, 1.7, 2.1), "BG_Dinding", 0.04 if t else 0).balok((-3.3, y0 - 3.5, 2.34), (-1.7, y0 - 1.3, 2.46), "NG_Biru")
    if t:
        for sx in (-1, 1):
            g.bidang(*[(-2.5 + sx * 0.555, y0 - 2.4 + sx * a, b) for a, b in ((-0.6, 1.25), (0.6, 1.25), (0.6, 2.1), (-0.6, 2.1))], "BG_Kaca", None)
    palang(akar, t, "Masuk", (-3.35, y0 - 2.0, 0.1), 3.4, -1)
    palang(akar, t, "Keluar", (-1.65, y0 - 2.0, 0.1), 3.4, 1)
    tapak(g, t, bulat(persegi(x0 - 5.5, y0 - 6, 34.5, y1 + 2), [0, 0, 0, 0], 0), 0.1, "BG_Aspal")
    objek("Gedung", g, akar)


def minimarket(t):
    akar = akar_bangunan("Minimarket", lantai=1)
    g = Geo()
    x0, x1, d, h = -7.5, 7.5, 13.0, 3.6
    P, z = persegi(x0, 0, x1, d), 0.25
    M = muka_semua(g, t, P, z)
    f = M[0]
    f.dinding([(0.4, 5.6, 0.1, 2.75), (6.1, 8.9, 0.0, 2.75), (9.4, 14.6, 0.1, 2.75)], 0, h, "BG_Dinding", 0.16, "BG_Kusen_Gelap", selalu=True)
    for u in (3.0, 12.0):
        k = jendela(t, 5.2, 2.65, 0.12, (4, 1), "BG_Kusen_Gelap", "BG_Kaca_Bening" if t else "BG_Kaca_Dua", 0.05, 0)
        if t == SEDERHANA:
            f.pasang(k, [(u, 0.1)], -0.1)
        else:
            f.pasang(k, [(u, 0.1)])
            f.balok(u - 2.6, u + 2.6, 0.1, 0.62, -0.14, -0.11, "NG_Merah").balok(u - 2.6, u + 2.6, 0.62, 0.74, -0.14, -0.11, "NG_Kuning")
    if t:
        bingkai_ = Geo()
        bingkai(bingkai_, -1.4, 0, 1.4, 2.75, 0.07, -0.06, 0.08, "BG_Kusen_Gelap")
        f.pasang(bingkai_, [(7.5, 0)])
        # isi toko: rak dan kasir
        rng = np.random.default_rng(5)
        g.bidang((x0 + 0.2, 0.2, z + 0.01), (x1 - 0.2, 0.2, z + 0.01), (x1 - 0.2, d - 3, z + 0.01), (x0 + 0.2, d - 3, z + 0.01), "BG_Keramik", None)
        g.bidang((x1 - 0.2, d - 3, z), (x0 + 0.2, d - 3, z), (x0 + 0.2, d - 3, z + h - 0.5), (x1 - 0.2, d - 3, z + h - 0.5), "BG_Dinding", None) if False else g.bidang((x0 + 0.2, d - 3, z), (x1 - 0.2, d - 3, z), (x1 - 0.2, d - 3, z + h - 0.5), (x0 + 0.2, d - 3, z + h - 0.5), "BG_Dinding", None)
        g.bidang((x0 + 0.2, d - 3, z + h - 0.5), (x1 - 0.2, d - 3, z + h - 0.5), (x1 - 0.2, 0.2, z + h - 0.5), (x0 + 0.2, 0.2, z + h - 0.5), "BG_Lampu_Lemah", None)
        for x in (-5.6, -3.4, -1.2, 1.0):
            g.balok((x - 0.05, 2.6, z), (x + 0.05, 8.6, z + 1.7), "BG_Kusen")
            for lv in (0.15, 0.55, 0.95, 1.35):
                g.balok((x - 0.42, 2.6, z + lv - 0.03), (x + 0.42, 8.6, z + lv), "BG_Kusen")
                for s in (-1, 1):
                    for y in np.arange(2.65, 8.5, pilih(t, 9, 0.75, 0.32)):
                        g.balok((x + s * 0.10, y, z + lv), (x + s * 0.38, y + pilih(t, 0, 0.62, 0.25), z + lv + rng.uniform(0.17, 0.33)), f"NG_Barang_{rng.integers(6)}")
        g.balok((3.2, 2.2, z), (6.4, 2.9, z + 1.0), "NG_Merah", 0.03).balok((3.1, 2.1, z + 1.0), (6.5, 3.0, z + 1.06), "BG_Putih", 0.01)
        for x in (4.0, 5.5):
            g.balok((x - 0.2, 2.4, z + 1.06), (x + 0.2, 2.7, z + 1.36), "BG_Kusen_Gelap", 0.02)
        for x in np.arange(3.0, 7.0, 0.95):  # lemari pendingin
            g.balok((x, d - 3.7, z), (x + 0.9, d - 3.05, z + 2.1), "BG_Kusen").balok((x + 0.06, d - 3.72, z + 0.25), (x + 0.84, d - 3.7, z + 1.95), "BG_Kaca_Lampu")
    # pita merek menonjol
    for i, (a, b, c) in enumerate(((2.85, 3.15, "NG_Biru"), (3.15, 4.35, "NG_Merah"), (4.35, 4.62, "NG_Kuning"))):
        g.balok((x0 - 0.35 - 0.02 * i, -1.25 - 0.02 * i, z + a), (x1 + 0.35 + 0.02 * i, 0.4, z + b), c, 0.02 if t == DETAIL else 0)
        g.balok((x1, 0.4, z + a), (x1 + 0.35, d * 0.6, z + b), c)
    m = Muka(g, t, (x0, -1.27), (x1, -1.27), z)
    m.tulis("KotaMart", 7.5, 3.74, 0.82, "BG_Putih", 0.08, 0.0, tebal_huruf=0.012)
    if t:
        m.balok(1.0, 2.6, 3.3, 4.2, 0, 0.06, "NG_Kuning", 0.02).tulis("24", 1.62, 3.75, 0.55, "NG_Merah", 0.03, 0.06).tulis("JAM", 2.25, 3.75, 0.2, "NG_Merah", 0.03, 0.06)
        for u in rata(6, 15):
            g.balok((x0 + u - 0.12, -0.9, z + 2.81), (x0 + u + 0.12, -0.6, z + 2.85), "BG_Lampu")
        for i, (a, b) in enumerate(((0.55, 1.75), (1.95, 3.15), (3.4, 5.4))):  # poster promo
            f.balok(9.5 + a - 0.4, 9.5 + b - 0.5, 1.15, 2.5, -0.105, -0.095, ("NG_Kuning", "NG_Hijau", "NG_Toska")[i])
    for i in (1, 2, 3):
        M[i].dinding([], 0, h, "BG_Dinding")
        if t:
            M[i].balok(0, M[i].L, 0, 0.6, 0, 0.03, "NG_Barang_5")
    M[2].pasang(pintu(t, 1.0, 2.1, 0.0, 1, "NG_Panel_Gelap", "BG_Kusen"), [(3, 0)], 0.05)
    if t:
        M[3].pasang(ac_luar(t, 1.2), [(u, 2.2) for u in (4.5, 6.5, 8.5)])
    g.lempeng(P, z + h - 0.1, z + h, "BG_Dak")
    parapet(g, P, z + h, 1.0, "BG_Dinding", 0.2, 0.05, t=t)
    toren(g, t, (5.5, d - 2, z + h), 0.6, 1.4, "BG_Toren", 0.8)
    if t:
        kotak_atap(g, t, (-3, d - 3.5, z + h), (2.2, 1.6, 1.2))
        kotak_atap(g, t, (0.5, d - 3.5, z + h), (2.2, 1.6, 1.2))
    # teras, parkir, tiang merek
    g.balok((x0 - 0.3, -1.8, 0.1), (x1 + 0.3, 0.2, z), "BG_Ubin")
    tapak(g, t, persegi(x0 - 2.5, -10.5, x1 + 2.5, d + 1), 0.1, "BG_Paving")
    if t:
        garis_parkir(g, x0 + 0.2, -7.2, 5, 2.5, 5.0, 0.112)
        for x in np.arange(x0 + 1.45, x1 - 1, 2.5):
            g.balok((x - 0.8, -2.55, 0.1), (x + 0.8, -2.4, 0.22), "NG_Garis_Kuning", 0.02)
        g.balok((5.4, -1.5, z), (7.3, -1.1, z + 0.45), "BG_Kayu", 0.02)
        for x in (5.55, 7.15):
            g.balok((x - 0.05, -1.45, z), (x + 0.05, -1.15, z + 0.4), "BG_Kusen_Gelap")
    g.silinder((-9.0, -9.2, 0.1), (-9.0, -9.2, 5.6), 0.09, "BG_Logam", pilih(t, 6, 10, 16))
    g.balok((-10.0, -9.38, 5.0), (-8.0, -9.02, 6.6), "NG_Merah", 0.05 if t else 0).balok((-10.02, -9.40, 5.0), (-7.98, -9.0, 5.35), "NG_Kuning")
    for s, a in ((-1, "xz"), (1, "-xz")):
        g.tulisan("KotaMart", (-9.0, -9.2 + s * 0.18 + (0 if s > 0 else 0), 5.95), 0.42, "BG_Putih", 0.02, a, lebar_maks=1.75)
    objek("Gedung", g, akar)
    for s, nm in ((-1, "Pintu_Geser_L"), (1, "Pintu_Geser_R")):
        q = Geo()
        a, b = (0.0, 1.38) if s > 0 else (-1.38, 0.0)
        if t:
            bingkai(q, a, 0.02, b, 2.6, 0.06, 0.02, 0.04, "BG_Kusen_Gelap")
            q.bidang((a, 0.02, 0.0), (b, 0.02, 0.0), (b, 2.6, 0.0), (a, 2.6, 0.0), "BG_Kaca_Bening", None)
            q.balok((s * 0.10 - 0.015, 0.95, 0.02), (s * 0.10 + 0.015, 1.35, 0.06), "BG_Logam")
        else:
            q.bidang((a, 0.02, 0.0), (b, 0.02, 0.0), (b, 2.6, 0.0), (a, 2.6, 0.0), "BG_Kaca", None)
        o = Geo().gabung(q, A([1, 0, 0], [0, 0, -1], [0, 1, 0]))
        objek(nm, o, akar, (0, 0.13, z), gerak="geser", sumbu="x", maks=s * 1.3, fungsi="pintu")


bahan("BG_Lampu_Lemah", "#fbf6e8", 0.5, pijar=0.55)


def spbu(t):
    akar = akar_bangunan("SPBU")
    g = Geo()
    # kanopi
    kx, ky0, ky1, zt = 13.0, -7.5, 7.5, 5.2
    K = bulat(persegi(-kx, ky0, kx, ky1), 0.8, pilih(t, 0, 3, 6))
    g.lempeng(K, zt, zt + 0.15, "BG_Kusen")
    n = len(K)
    for m in muka_semua(g, t, K, zt):
        for a, b, c, d in ((0.0, 0.42, "NG_Merah", 0.02), (0.42, 0.62, "BG_Putih", 0.0), (0.62, 1.12, "NG_Biru", 0.03)):
            m.balok(0, m.L, a, b, -0.1, d, c)
    g.lempeng(geser_dalam(K, 0.06), zt + 1.0, zt + 1.05, "BG_Dak")
    f = Muka(g, t, (-kx, ky0), (kx, ky0), zt)
    f.tulis("KOTA ENERGI", 5.0, 0.86, 0.36, "BG_Putih", 0.03, 0.03, 6).tulis("24 JAM", 21.5, 0.86, 0.32, "NG_Kuning", 0.03, 0.03)
    for x in (-8.0, 8.0):
        for y in (-3.6, 3.6):
            g.balok((x - 0.24, y - 0.24, 0.1), (x + 0.24, y + 0.24, zt), "BG_Kusen", 0.04 if t else 0)
            if t:
                g.balok((x - 0.26, y - 0.26, 0.1), (x + 0.26, y + 0.26, 1.1), "NG_Merah", 0.04)
    if t:
        for x in np.linspace(-10.5, 10.5, 6):
            for y in (-5, 0, 5):
                g.balok((x - 0.5, y - 0.3, zt - 0.05), (x + 0.5, y + 0.3, zt), "BG_Lampu")
    # pulau pompa dan dispenser
    for j, x in enumerate((-8.0, 0.0, 8.0)):
        for y in (-3.6, 3.6):
            g.lempeng(bulat(persegi(x - 0.75, y - 2.6, x + 0.75, y + 2.6), 0.7, pilih(t, 2, 4, 8)), 0.1, 0.28, "BG_Beton", mat_sisi="NG_Garis_Kuning")
            for s in ((-1, 1) if x == 0 else (-1.0, 1.0)):
                yy = y + s * 1.45
                p = Geo()
                p.kotak((0, 0, 0.78), (0.72, 0.52, 1.56), "BG_Putih", 0.05 if t else 0, 2 if t == DETAIL else 1).kotak((0, 0, 1.78), (0.72, 0.40, 0.46), "NG_Merah", 0.05 if t else 0).kotak((0, 0, 0.14), (0.76, 0.56, 0.28), "NG_Biru")
                if t:
                    for d in (-1, 1):
                        p.balok((-0.27, d * 0.262 - 0.004, 1.05), (0.27, d * 0.262 + 0.004, 1.42), "BG_Kusen_Gelap").balok((-0.22, d * 0.27 - 0.004, 1.12), (0.12, d * 0.27 + 0.004, 1.22), "BG_Kaca_Lampu").balok((-0.22, d * 0.27 - 0.004, 1.27), (0.12, d * 0.27 + 0.004, 1.37), "BG_Kaca_Lampu")
                    for d in (-1, 1):  # gagang isi dan selang
                        for q, c in ((-0.14, "NG_Kuning"), (0.12, "NG_Hijau")):
                            p.kotak((d * 0.39, q, 0.98), (0.07, 0.09, 0.26), c, 0.015).batang((d * 0.39, q, 1.06), (d * 0.39, q - 0.02, 0.82), 0.03, 0.03, "BG_Logam")
                            u = np.linspace(0, 1, pilih(t, 0, 7, 14))
                            p.pipa(np.c_[d * (0.40 + 0.10 * np.sin(u * math.pi)), q + 0.10 * u, 0.86 - 0.62 * np.sin(u * math.pi) + 0.75 * u], 0.016, "NG_Karet", pilih(t, 0, 5, 8))
                g.gabung(p, geser=(x, yy, 0.28))
    # toko dan kantor
    P = persegi(-9, 13, 9, 20)
    for i, m in enumerate(muka_semua(g, t, P, 0.25)):
        if i == 0:
            m.dinding([(0.6, 7.2, 0.1, 2.6), (7.9, 10.1, 0, 2.6), (10.8, 17.4, 0.1, 2.6)], 0, 3.4, "BG_Dinding", 0.2)
            m.pasang(jendela(t, 6.6, 2.5, 0.15, (5, 1), "BG_Kusen_Gelap", "BG_Kaca_Dua", 0.05, 0), [(3.9, 0.1), (14.1, 0.1)])
            m.pasang(pintu(t, 2.2, 2.6, 0.15, 2, "BG_Kusen_Gelap", "BG_Kusen_Gelap", "BG_Kaca_Dua"), [(9, 0)])
            m.balok(-0.3, m.L + 0.3, 2.75, 3.75, 0, 0.7, "NG_Biru", 0.03 if t else 0).balok(-0.32, m.L + 0.32, 2.75, 2.9, 0, 0.72, "NG_Merah")
            m.tulis("WARUNG KOTA", 9, 3.33, 0.46, "BG_Putih", 0.04, 0.7)
        else:
            m.dinding([], 0, 3.4, "BG_Dinding")
    g.lempeng(P, 3.6, 3.65, "BG_Dak")
    parapet(g, P, 3.65, 0.6, "BG_Dinding", 0.2, 0.05, t=t)
    toren(g, t, (6.5, 18, 3.65), 0.6, 1.4, "BG_Toren", 0.5)
    g.lempeng(persegi(-10, 11.2, 10, 21), 0.1, 0.25, "BG_Ubin")
    # totem harga
    x, y = -15.5, -12.0
    g.balok((x - 1.1, y - 0.25, 0.1), (x + 1.1, y + 0.25, 7.2), "BG_Putih", 0.06 if t else 0).balok((x - 1.12, y - 0.27, 5.6), (x + 1.12, y + 0.27, 7.22), "NG_Merah", 0.06 if t else 0).balok((x - 1.12, y - 0.27, 5.35), (x + 1.12, y + 0.27, 5.6), "NG_Biru")
    for s, a in ((-1, "xz"), (1, "-xz")):
        g.tulisan("KOTA", (x, y + s * 0.27, 6.65), 0.5, "BG_Putih", 0.03, a).tulisan("ENERGI", (x, y + s * 0.27, 6.05), 0.32, "BG_Putih", 0.03, a)
        if t:
            for i, (nm, hr) in enumerate((("REGULER", "10.000"), ("SUPER", "12.900"), ("DIESEL", "6.800"))):
                g.balok((x - 0.95, y + s * 0.255, 4.1 - i * 1.15), (x + 0.95, y + s * 0.262, 5.05 - i * 1.15), "BG_Kusen_Gelap")
                g.tulisan(nm, (x, y + s * 0.262, 4.85 - i * 1.15), 0.18, "BG_Putih", 0.012, a).tulisan(hr, (x, y + s * 0.262, 4.42 - i * 1.15), 0.34, "NG_Kuning", 0.012, a)
    # taman tepi dan tutup tangki
    for a, b in (((-17.5, -13.2), (-13, -10.6)), ((-6, -13.2), (6, -10.6)), ((13, -13.2), (17.5, -10.6))):
        g.lempeng(bulat(persegi(*a, *b), 0.8, pilih(t, 1, 3, 6)), 0.1, 0.25, "BG_Rumput", mat_sisi="BG_Beton")
    if t:
        for i, x in enumerate(np.linspace(-5, 5, 7)):
            semak(g, t, (x, -11.9, 0.2), 0.62, ("BG_Daun", "BG_Daun_Dua")[i % 2], i)
        for x in (-13.5, -12.0, 12.0, 13.5):
            g.silinder((x, 3, 0.1), (x, 3, 0.13), 0.38, "NG_Biru" if x < 0 else "NG_Merah", pilih(t, 0, 12, 24))
    tapak(g, t, persegi(-18, -14, 18, 22), 0.1, "BG_Aspal")
    objek("Bangunan", g, akar)


def tumpuk(g, t, c, w, d, mat, benih=0, r=0.05):
    """Gundukan buah/sayur di atas nampan."""
    rng = np.random.default_rng(benih)
    x, y, z = c
    g.balok((x - w / 2, y - d / 2, z), (x + w / 2, y + d / 2, z + 0.05), "BG_Kayu")
    if t < DETAIL:
        g.kotak((x, y, z + 0.13), (w * 0.88, d * 0.88, 0.17), mat, lancip=(0.6, 0.6))
        return
    g.bola((x, y, z + 0.05), (w * 0.44, d * 0.44, 0.14), mat, 6, 2, 0)


def lapak(t, w=2.6, d=1.7, terpal="NG_Terpal_A", benih=0, tenda=True):
    """Lapak pasar: meja miring berisi dagangan dengan tenda terpal."""
    g = Geo()
    rng = np.random.default_rng(benih)
    g.balok((-w / 2, -d / 2, 0.72), (w / 2, d / 2, 0.78), "BG_Kayu")
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.balok((sx * (w / 2 - 0.08) - 0.03, sy * (d / 2 - 0.08) - 0.03, 0), (sx * (w / 2 - 0.08) + 0.03, sy * (d / 2 - 0.08) + 0.03, 0.72), "BG_Kayu_Tua")
    n = 4
    for i in range(n):
        for j in range(2):
            tumpuk(g, t, (-w / 2 + w * (i + 0.5) / n, -d / 4 + j * d / 2, 0.78 + j * 0.10), w / n * 0.92, d / 2 * 0.9, f"NG_Sayur_{'ABCD'[rng.integers(4)]}", benih * 10 + i * 2 + j, rng.uniform(0.04, 0.065))
    if tenda:
        for sx in (-1, 1):
            g.silinder((sx * (w / 2 + 0.05), -d / 2 - 0.35, 0), (sx * (w / 2 + 0.05), -d / 2 - 0.35, 2.05), 0.025, "BG_Kayu", pilih(t, 4, 6, 8)).silinder((sx * (w / 2 + 0.05), d / 2 + 0.2, 0), (sx * (w / 2 + 0.05), d / 2 + 0.2, 2.5), 0.025, "BG_Kayu", pilih(t, 4, 6, 8))
        k = pilih(t, 1, 5, 12)
        u, v = np.linspace(-1, 1, k + 1), np.linspace(0, 1, k + 1)
        S = np.array([[(a * (w / 2 + 0.2), -d / 2 - 0.55 + b * (d + 0.95), 2.0 + 0.48 * b - 0.10 * (1 - a * a) * math.sin(b * math.pi)) for b in v] for a in u])
        g.kisi(S, terpal)
    return g


def pasar(t):
    akar = akar_bangunan("Pasar")
    g = Geo()
    x0, x1, y0, y1 = -20, 20, -10, 14
    z = 0.25
    g.lempeng(persegi(x0 - 0.6, y0 - 0.6, x1 + 0.6, y1 + 0.6), 0.1, z, "BG_Keramik", mat_sisi="BG_Beton")
    # rangka atap: kolom dan kuda-kuda; atap pelana bertumpuk dengan celah angin
    for x in np.linspace(x0 + 0.4, x1 - 0.4, 8):
        for y in (y0 + 0.4, -2.2, 6.2, y1 - 0.4):
            h = 4.4 if y in (y0 + 0.4, y1 - 0.4) else 6.6 if t else 8.42
            g.balok((x - 0.17, y - 0.17, z), (x + 0.17, y + 0.17, h), "BG_Dinding")
            if t:
                g.balok((x - 0.19, y - 0.19, z), (x + 0.19, y + 0.19, z + 1.1), "NG_Toska")
        if t:
            for a, b in ((( y0 + 0.4, 4.35), (2, 8.1)), ((y1 - 0.4, 4.35), (2, 8.1))):
                g.batang((x, a[0], a[1]), (x, b[0], b[1] - 0.9), 0.10, 0.18, "BG_Logam_Gelap")
            g.batang((x, y0 + 0.4, 4.45), (x, y1 - 0.4, 4.45), 0.10, 0.16, "BG_Logam_Gelap")
            for y in (-5, 2, 9):
                g.batang((x, y, 4.45), (x, y, 7.6 - abs(y - 2) * 0.34 - 0.7), 0.07, 0.07, "BG_Logam_Gelap")
    merah = ("BG_Genteng_Lembar", "BG_Genteng_Lembar", "BG_Genteng_Lembar")
    s = math.tan(math.radians(20))
    for sg, ya, yb in ((-1, y0, -2.6), (1, y1, 6.6)):
        za, zb = 4.6, 4.6 + (abs(ya - yb)) * s
        a, b = (x0 - 0.8, x1 + 0.8)
        yo, zo = ya + sg * 1.4, za - 1.4 * s
        Q = [(a, yo, zo), (b, yo, zo), (b, yb, zb), (a, yb, zb)] if sg < 0 else [(b, yo, zo), (a, yo, zo), (a, yb, zb), (b, yb, zb)]
        atap_bidang(g, t, Q, merah)
    pelana(g, t, x0, -2.6, x1, 6.6, 8.35, 20, 0.9, 0.8, merah)
    if t:  # kisi angin
        for y in (-2.6, 6.6):
            for k in range(pilih(t, 0, 3, 6)):
                g.balok((x0, y - 0.04, 7.35 + k * pilih(t, 0, 0.32, 0.17)), (x1, y + 0.04, 7.43 + k * pilih(t, 0, 0.32, 0.17)), "BG_Kayu")
    # gevel depan dan tulisan
    for x in (x0, x1):
        g.lempeng([(y0 + 0.4, 4.4), (y1 - 0.4, 4.4), (6.6, 7.2), (-2.6, 7.2)], x - 0.05, x + 0.05, "BG_Dinding", "yz")
    # lapak di dalam
    w = [("NG_Terpal_A", 1), ("NG_Terpal_B", 2), ("NG_Terpal_C", 3), ("NG_Terpal_A", 4)]
    k = 0
    for y in (-7.4, -3.6, 0.6, 4.4, 8.2, 11.6):
        for x in np.arange(-17.6, 18, 3.55):
            if abs(x) < 1.7 or (t == SEDERHANA and k % 2):
                k += 1
                continue
            g.gabung(lapak(t, 2.6, 1.6, "NG_Terpal_C", k, tenda=False), putar(0, 0, 180 if k % 2 else 0), (x, y, z))
            k += 1
    # kios sepanjang sisi belakang
    m = Muka(g, t, (x0, y1 + 0.1), (x1, y1 + 0.1), z)
    # gerbang utama
    f = Muka(g, t, (-8, y0 - 3.4), (8, y0 - 3.4), 0)
    for u in (0.5, 15.5):
        f.balok(u - 0.5, u + 0.5, 0.1, 6.0, -1.0, 0, "NG_Toska", 0.04 if t else 0).balok(u - 0.62, u + 0.62, 0.1, 0.9, -1.1, 0.1, "BG_Beton").balok(u - 0.6, u + 0.6, 5.7, 6.0, -1.1, 0.1, "BG_Dinding")
    f.balok(0, 16, 4.6, 6.75, -0.75, -0.2, "BG_Dinding", 0.05 if t else 0)
    f.tulis("PASAR RAKYAT", 8, 5.72, 0.85, "NG_Merah", 0.08, -0.2, 14)
    if t:
        f.tulis("KOTA BAHAGIA", 8, 4.98, 0.36, "NG_Toska", 0.05, -0.2)
        pelana(g, t, -8.4, y0 - 4.3, 8.4, y0 - 2.4, 6.75, 34, 0.5, 0.3, merah, "BG_Dinding")
    # lapak tenda di halaman
    for i, x in enumerate((-17, -13.2, -9.6, 9.6, 13.2, 17)):
        g.gabung(lapak(t, 2.7, 1.6, w[i % 3][0], 50 + i), None, (x, y0 - 3.6, 0.1))
    tapak(g, t, persegi(x0 - 2, y0 - 6.5, x1 + 2, y1 + 2), 0.1, "BG_Paving")
    objek("Bangunan", g, akar)


def turbin_atap(induk, t, nama, c, r=0.42):
    """Ventilator turbin: kubah sirip pada poros tegak, berputar oleh udara panas."""
    k = Geo().silinder((0, 0, -0.2), (0, 0, 0.16), r * 0.72, "BG_Logam", pilih(t, 8, 14, 24))
    objek("Leher_" + nama, k, induk, c)
    g, n = Geo(), pilih(t, 8, 14, 24)
    for i in range(n):
        a = TAU * i / n
        p = [(math.cos(a + 0.35 * f) * r * math.sin(0.35 + 2.3 * f), math.sin(a + 0.35 * f) * r * math.sin(0.35 + 2.3 * f), 0.04 + 0.62 * r * 2 * (1 - math.cos(math.pi * f)) / 2) for f in np.linspace(0, 1, pilih(t, 4, 5, 9))]
        q = [(math.cos(math.atan2(y, x) + TAU / n * 0.72) * math.hypot(x, y), math.sin(math.atan2(y, x) + TAU / n * 0.72) * math.hypot(x, y), z) for x, y, z in p]
        g.kisi(np.array([p, q]), "BG_Logam")
    g.silinder((0, 0, 1.24 * r), (0, 0, 1.30 * r), r * 0.4, "BG_Logam", pilih(t, 8, 12, 20))
    objek("Turbin_" + nama, g, induk, (c[0], c[1], c[2] + 0.16), gerak="putar", sumbu="z", maks=360.0, fungsi="turbin")


def gudang(t):
    akar = akar_bangunan("Gudang")
    g = Geo()
    x0, x1, y0, y1, h = -22, 22, -13, 13, 8.0
    z = 0.1
    P = persegi(x0, y0, x1, y1)
    M = muka_semua(g, t, P, z)
    def lapis(m, lb):
        m.dinding([l for l in lb if l[2] < 1.2], 0, 1.2, "BG_Beton", 0.2)
        m.dinding(lb, 1.2, h, "NG_Panel", 0.2)
        if t:  # gelombang dinding metal
            k = pilih(t, 9, 1.0, 0.35)
            q = Geo().balok((-0.05, 0, 0), (0.05, h - 1.2, 0.05), "NG_Panel")
            m.pasang(q, [(u, 1.2) for u in np.arange(k / 2, m.L, k) if not any(a - 0.1 < u < b + 0.1 for a, b, *_ in lb)])
            for a, b, c, d in lb:
                m.pasang(Geo().balok((-0.05, 0, 0), (0.05, h - d - 0.05, 0.05), "NG_Panel"), [(u, d + 0.05) for u in np.arange(k / 2, m.L, k) if a - 0.1 < u < b + 0.1])
            m.balok(0, m.L, 1.1, 1.25, 0, 0.10, "NG_Biru").balok(0, m.L, h - 1.1, h - 0.7, 0.0, 0.08, "NG_Biru")
    pt = [(4.2, 8.2, 1.2, 5.4), (11.2, 15.2, 1.2, 5.4), (18.2, 22.2, 1.2, 5.4), (25.2, 29.2, 1.2, 5.4)]
    lapis(M[0], pt + [(34.5, 40.5, 0.0, 5.6), (41.6, 42.7, 0.0, 2.2)])
    M[0].dinding([(34.5, 40.5, 0.0, 5.6)], 0, 0.001, "BG_Beton")
    for i, (a, b, c, d) in enumerate(pt):
        M[0].pasang(rolling(t, 4.0, 4.2, 0.12, "BG_Logam", "NG_Biru", (0, 0.0, 0.75, 0)[i]), [((a + b) / 2, 1.2)])
        M[0].balok(a - 0.4, a, 1.0, 5.7, 0, 0.45, "NG_Karet").balok(b, b + 0.4, 1.0, 5.7, 0, 0.45, "NG_Karet").balok(a - 0.4, b + 0.4, 5.4, 5.85, 0, 0.5, "NG_Karet")
        if t:
            M[0].tulis(str(i + 1), (a + b) / 2, 6.35, 0.65, "NG_Biru", 0.03, 0.06)
            for u in (a + 0.3, b - 0.3):
                M[0].balok(u - 0.15, u + 0.15, 0.55, 1.05, 0, 0.18, "NG_Karet")
    M[0].pasang(rolling(t, 6.0, 5.6, 0.12, "NG_Biru", "NG_Biru", 0.0), [(37.5, 0)])
    M[0].pasang(pintu(t, 1.1, 2.2, 0.1, 1, "NG_Panel_Gelap", "BG_Kusen_Gelap"), [(42.15, 0)])
    M[0].balok(2.8, 30.6, 0, 1.05, 0.0, 0.05, "BG_Beton")
    M[0].balok(2.6, 30.8, 6.95, 7.1, 0, 3.0, "BG_Logam")  # kanopi dok
    if t:
        for u in np.linspace(3.2, 30.2, 5):
            g.pipa([M[0].titik(u, 7.0, 2.9), M[0].titik(u, 8.0, 0.05)], 0.04, "BG_Logam_Gelap", 6)
    for i in (1, 2, 3):
        lapis(M[i], [])
        if t:
            for u in rata(6 if i == 2 else 3, M[i].L, 2):
                M[i].balok(u - 1.6, u + 1.6, 5.3, 6.3, 0, 0.08, "BG_Kaca_Dua").balok(u - 1.65, u + 1.65, 5.25, 5.3, 0, 0.12, "BG_Kusen").balok(u - 1.65, u + 1.65, 6.3, 6.35, 0, 0.12, "BG_Kusen")
    zr = pelana(g, t, x0, y0, x1, y1, z + h, 12, 0.6, 0.5, "BG_Seng", None, rinci=False)
    s = math.tan(math.radians(12))
    for x, sg in ((x0, -1), (x1, 1)):  # gevel
        q = [(x, y1, z + h), (x, y0, z + h), (x, 0, z + h + 13 * s - 0.05)]
        g.tambah(q, [(0, 1, 2) if sg < 0 else (2, 1, 0)], "NG_Panel")
    m = Muka(g, t, (x0, y0), (x1, y0), z)
    for a, s_, w in ((M[1], 1, 13), (M[3], 1, 13)):
        a.tulis("GUDANG KOTA LOGISTIK", 13, 7.9, 0.95, "NG_Biru", 0.06, 0.09, 17)
    if t:  # lembar bening di atap, talang
        for x in np.linspace(x0 + 4, x1 - 4, 6):
            for sg in (-1, 1):
                a, b = (3.0, 10.0)
                q = [(x - 0.45, sg * b, z + h + (13 - b) * s + 0.06), (x + 0.45, sg * b, z + h + (13 - b) * s + 0.06), (x + 0.45, sg * a, z + h + (13 - a) * s + 0.06), (x - 0.45, sg * a, z + h + (13 - a) * s + 0.06)]
                g.tambah(q, [(0, 1, 2, 3) if sg < 0 else (3, 2, 1, 0)], "BG_Kaca_C")
        for sg in (-1, 1):
            g.balok((x0 - 0.5, sg * 13.62 - 0.1, z + h - 0.28), (x1 + 0.5, sg * 13.62 + 0.1, z + h - 0.10), "NG_Biru")
            for x in np.linspace(x0 + 0.4, x1 - 0.4, 5):
                g.balok((x - 0.06, sg * 13.1 - 0.06, z), (x + 0.06, sg * 13.1 + 0.06, z + h - 0.2), "NG_Biru")
    tapak(g, t, persegi(x0 - 3, y0 - 14, x1 + 3, y1 + 3), 0.1, "BG_Aspal")
    if t:
        for a in (4.2, 11.2, 18.2, 25.2):
            for u in (a, a + 4.0):
                g.bidang((x0 + u - 0.06, y0 - 13, 0.112), (x0 + u + 0.06, y0 - 13, 0.112), (x0 + u + 0.06, y0 - 0.1, 0.112), (x0 + u - 0.06, y0 - 0.1, 0.112), "NG_Garis_Kuning", None)
        for i, x in enumerate((8.6, 9.9, 8.6)):  # palet
            zz, yy = 0.1 + (0.62 if i == 2 else 0) * 0, y0 - 2.2 - (1.4 if i == 2 else 0)
            for k in range(3):
                g.balok((x - 0.5, yy - 0.5, zz + k * 0.62), (x + 0.5, yy + 0.5, zz + k * 0.62 + 0.12), "BG_Kayu").balok((x - 0.47, yy - 0.47, zz + k * 0.62 + 0.12), (x + 0.47, yy + 0.47, zz + k * 0.62 + 0.60), f"NG_Barang_{(i + k) % 6}")
    objek("Bangunan", g, akar)
    for i, x in enumerate((-15, -5, 5, 15)):
        turbin_atap(akar, t, str(i + 1), (x, 0.0, zr + 0.15), 0.55)
