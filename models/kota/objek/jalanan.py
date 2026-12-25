"""jalanan.py: modul jalan (kota, simpang, bundaran, trotoar, desa, jembatan, JPO, perlintasan rel)."""
from jalan import *
from umum import H_REL, rel

bahan("JL_Air", "#3f8fa8", 0.06, 0.1)
bahan("JL_Air_Muncrat", "#dff1f6", 0.2, alpha=0.55, dua_sisi=True)
bahan("JL_Baja", "#d9a62e", 0.5, 0.25)
bahan("JL_Baja_Abu", "#7f8b92", 0.5, 0.45)
bahan("JL_Baja_Biru", "#2f6fa8", 0.5, 0.25)
bahan("JL_Sinyal_Mati", "#4a1512", 0.35)
bahan("JL_Sinyal_Merah", "#ff2a1c", 0.35, pijar=2.5)
bahan("JL_Granit", "#8f8a84", 0.5)
bahan("RM_Papan", "#a87446", 0.75, tekstur="kayu", ubin=1.2)
bahan("JL_Bunga", "#e2588b", 0.85)
bahan("JL_Bunga_Kuning", "#f3c53a", 0.85)
for i, w in enumerate(("#7fb23f", "#5b9433", "#a3c659")):
    bahan(f"JL_Padi_{i}", w, 0.9)


def alas(g, x0, y0, x1, y1, z0=-0.0, z1=0.0, mat="BG_Beton_Gelap"):
    g.lempeng(persegi(x0, y0, x1, y1), z0, z1, mat)


def dasar_modul(g, x0, y0, x1, y1, h=0.4, mat="BG_Beton_Gelap"):
    """Bantalan modul supaya aset berdiri sendiri: tepi bawah tepat di z = 0, permukaan jalan di z = h."""
    m = muka_semua(g, 0, persegi(x0, y0, x1, y1), 0)
    for k in m:
        k.dinding([], 0, h, mat)
    g.tambah([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], [(3, 2, 1, 0)], mat)


TD = 0.30  # tebal alas modul


def naikkan(g, z=TD):
    return g.ubah(geser=(0, 0, z))


def pohon_kecil(g, t, c, h=0.9, benih=0):
    """Tanaman pembatas jalan."""
    for i in range(pilih(t, 1, 2, 3)):
        semak(g, t, (c[0] + (i - 1) * 0.28, c[1] + ((i * 7) % 3 - 1) * 0.15, c[2]), h * (0.42 + 0.1 * ((i + benih) % 2)), ("BG_Daun", "BG_Daun_Dua")[(i + benih) % 2], benih + i)


def jalan_kota(t):
    akar = simpul("Jalan_Kota", jenis="jalan", lebar_jalur=14.0, lebar_lajur=3.5, kereb=KEREB, muka_aspal=TD)
    g, L, W = Geo(), 12.0, 8.2  # 4 lajur dengan median 1,2 m + tali air
    P = [(0, -L), (0, L)]
    for s in (-1, 1):
        pita(g, P, s * 0.7, s * W, "JL_Aspal", 0.10, 0.0)
        z = lambda x: 0.10 * (1 - (abs(x) - 0.7) / (W - 0.7)) + 0.012
        garis(g, P, s * 0.95, 0.12, "JL_Marka", None, z(0.95))
        garis(g, P, s * 4.45, 0.12, "JL_Marka", (3.0, 5.0), z(4.45), 1.5)
        garis(g, P, s * (W - 0.35), 0.12, "JL_Marka", None, z(W - 0.35))
        tepi_trotoar(g, t, rapat([(s * W, -L), (s * W, L)], 0.6 if t else 99), s, 3.0, belang=True)
        for y in (-6, 6):
            tutup_got(g, t, (s * (W - 0.5), y, 0.018), 0.5)
        panah(g, (s * 2.7, s * 5.0), (0, 1 if s < 0 else -1), "lurus", z(2.7))
        panah(g, (s * 6.2, s * 5.0), (0, 1 if s < 0 else -1), "lurus", z(6.2)) if t else None
    # median: kereb belang dan tanaman
    for s in (-1, 1):
        kereb(g, t, [(s * 0.7, -L), (s * 0.7, L)], 0, -s, 0.16, 0.15, belang=True, dasar=0.10)
    pita(g, P, -0.55, 0.55, "JL_Rumput", 0.23, 0.23)
    if t:
        for i, y in enumerate(np.arange(-L + 0.8, L, pilih(t, 9, 1.6, 1.1))):
            pohon_kecil(g, t, (0, y, 0.21), 0.8, i)
            if i % 2 and t == DETAIL:
                for k in range(5):
                    g.bola((0.25 * math.cos(k * 2.4), y + 0.4 + 0.25 * math.sin(k * 1.7), 0.42 + 0.05 * (k % 3)), 0.045, ("JL_Bunga", "JL_Bunga_Kuning")[i // 2 % 2], 6, 4)
    naikkan(g)
    dasar_modul(g, -W - 3.0, -L, W + 3.0, L, TD)
    for s in (-1, 1):
        g.tambah([(s * (W + 3), -L, TD), (s * (W + 3), L, TD), (s * (W + 3), L, TD + KEREB + 0.01), (s * (W + 3), -L, TD + KEREB + 0.01)], [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)], "BG_Beton_Gelap")
        for y in (-L, L):
            q = [(s * W, y, TD), (s * (W + 3), y, TD), (s * (W + 3), y, TD + KEREB + 0.01), (s * W, y, TD + KEREB)]
            g.tambah(q, [(0, 1, 2, 3) if (y < 0) == (s > 0) else (3, 2, 1, 0)], "BG_Beton_Gelap")
    objek("Jalan", g, akar)


def persimpangan(t):
    akar = simpul("Persimpangan", jenis="jalan", radius_sudut=6.0, lebar_jalan=8.0, muka_aspal=TD)
    g, E, w, R, tr = Geo(), 20.0, 4.0, 6.0, 3.0
    isi_poli(g, persegi(-E, -E, E, E), 0.0, "JL_Aspal")
    n = pilih(t, 4, 8, 14)
    for q in range(4):
        M = putar(0, 0, 90 * q)[:2, :2]
        P = np.vstack([[(E, w)], busur_titik((w + R, w + R), R, 270, 180, n), [(w, E)]])
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        ld = [(E - w - R - 2.0, 1.8), (s[-1] - (E - w - R - 2.0), 1.8)]
        p, r, _ = tepi_trotoar(g, t, rapat(P @ M.T, 0.6 if t else 99), 1, tr, True, landai=ld)
        o = p[:, :2] + r * tr
        isi_poli(g, np.vstack([o, [M @ (E, E)]]), KEREB + 0.01, ("BG_Rumput", "BG_Paving", "BG_Rumput", "BG_Paving")[q])
        for a, b in ((o[0], M @ (E, E)), (M @ (E, E), o[-1])):
            pass
    for q in range(4):
        d = putar(0, 0, 90 * q)[:2, :2]
        zebra(g, d @ (0, w + R + 2.0), d @ (1, 0), 2 * w - 0.5, 3.0)
        y0 = w + R + 4.6
        a, b = d @ (0.1, y0), d @ (w - 0.3, y0)  # lajur kiri bagi yang menuju simpang (lalu lintas kiri, Indonesia)
        c = d @ (0, 1)
        k = [a, b, b + c * 0.3, a + c * 0.3]
        z_ = np.cross(np.r_[k[1] - k[0], 0], np.r_[k[2] - k[1], 0])[2]
        g.tambah([(*x, 0.013) for x in (k if z_ > 0 else k[::-1])], [(0, 1, 2, 3)], "JL_Marka")
        S = [d @ (0, y0 + 0.3), d @ (0, E)]
        garis(g, S, 0, 0.12, "JL_Marka", None)
        for x in (-w + 0.25, w - 0.25):
            garis(g, [d @ (x, w + R + 0.2), d @ (x, E)], 0, 0.12, "JL_Marka", None)
        panah(g, d @ (w / 2, y0 + 2.9), d @ (0, -1), ("lurus", "kanan", "lurus", "kiri")[q])
    if t:  # kotak kuning dilarang berhenti
        for i in np.arange(-w, w + 0.01, 1.6):
            for s in (-1, 1):
                a, b = np.array([i, -w * s]), np.array([w, (-i) * s if s > 0 else i]) if False else (None, None)
        k = w - 0.15
        m = np.arange(-2 * k, 2 * k + 0.01, 1.55)
        for c in m:
            a, b = (max(-k, c - k), min(k, c + k))
            if b - a > 0.2:
                garis(g, [(a, a - c), (b, b - c)], 0, 0.12, "JL_Marka_Kuning", None, 0.010)
                garis(g, [(a, c - a), (b, c - b)], 0, 0.12, "JL_Marka_Kuning", None, 0.011)
        for a, b in (((-k, -k), (k, -k)), ((k, -k), (k, k)), ((k, k), (-k, k)), ((-k, k), (-k, -k))):
            garis(g, [a, b], 0, 0.14, "JL_Marka_Kuning", None, 0.0115)
    naikkan(g)
    dasar_modul(g, -E, -E, E, E, TD)
    for q in range(4):  # penutup tepi trotoar di batas modul
        M = putar(0, 0, 90 * q)
        for a, b in (((E, w), (E, E)), ((E, E), (w, E))):
            q0, q1 = M[:2, :2] @ a, M[:2, :2] @ b
            g.tambah([(*q0, TD), (*q1, TD), (*q1, TD + KEREB + 0.01), (*q0, TD + KEREB + 0.01)], [(0, 1, 2, 3)], "BG_Beton_Gelap")
    objek("Simpang", g, akar)


def tugu(akar, t, c, s=1.0):
    """Tugu kota dengan kolam dan air mancur; semburan pada simpul sendiri."""
    g = Geo()
    n = pilih(t, 12, 28, 56)
    g.bubut([(5.2 * s, 0), (5.2 * s, 0.55), (4.8 * s, 0.55), (4.8 * s, 0.12)], "JL_Granit", n, c)
    g.bubut([(4.8 * s, 0.38), (0, 0.38)], "JL_Air", n, c)
    x, y, z = c
    for r, h0, h1 in ((2.6, 0.0, 0.75), (2.0, 0.75, 1.1), (1.5, 1.1, 1.45)):
        g.bubut([(r * s, h0), (r * s, h1), (0, h1)], "BG_Dinding", 8, c)
    a = np.radians(np.arange(4) * 90 + 45)
    b0, b1, H = 0.95 * s, 0.42 * s, 15.0 * s
    P = [np.c_[np.cos(a), np.sin(a)] * r * 1.2 for r in (b0, b1)]
    for i in range(4):
        j = (i + 1) % 4
        q = [(*P[0][i], z + 1.45), (*P[0][j], z + 1.45), (*P[1][j], z + H), (*P[1][i], z + H)]
        g.tambah([(x + u, y + v, w) for u, v, w in q], [(0, 1, 2, 3)], "BG_Dinding")
        if t:
            m = [(np.array(q[0]) * (1 - f) + np.array(q[3]) * f, np.array(q[1]) * (1 - f) + np.array(q[2]) * f) for f in (0.10, 0.90)]
            e = satuan(np.array([*(P[0][i] + P[0][j]), 0])) * 0.02
            k = [m[0][0] * 0.62 + m[0][1] * 0.38 + e, m[0][0] * 0.38 + m[0][1] * 0.62 + e, m[1][0] * 0.38 + m[1][1] * 0.62 + e, m[1][0] * 0.62 + m[1][1] * 0.38 + e]
            g.tambah([v + [x, y, 0] for v in k], [(0, 1, 2, 3)], "UM_Emas")
    g.bubut([(0.55 * s, 0), (0.95 * s, 0.35), (0.95 * s, 0.5), (0.3 * s, 0.6), (0.55 * s, 1.2), (0.42 * s, 2.0), (0.12 * s, 2.8), (0, 3.1)], "UM_Emas", pilih(t, 8, 14, 28), (x, y, z + H))
    objek("Tugu", g, akar)
    w = Geo()
    k = pilih(t, 6, 10, 14)
    f = np.linspace(0, 1, pilih(t, 4, 7, 12))
    for i in range(k):
        a = TAU * i / k
        r = (4.3 - 1.6 * f) * s
        h = 0.38 + 7.2 * f * (1 - f) * s * 1.0
        w.pipa(np.c_[x + r * math.cos(a), y + r * math.sin(a), z + h], np.maximum(0.03 + 0.05 * f, 0.03), "JL_Air_Muncrat", pilih(t, 4, 5, 7))
    objek("Air_Mancur", w, akar, fungsi="air_mancur")


bahan("UM_Emas", "#d9a93a", 0.28, 0.85)


def bundaran(t):
    akar = simpul("Bundaran", jenis="jalan", radius_luar=19.0, radius_dalam=10.0, muka_aspal=TD)
    g = Geo()
    E, w, Ro, rf, Ri, tr = 34.0, 4.2, 19.0, 12.0, 10.0, 3.0
    isi_poli(g, persegi(-E, -E, E, E), 0.0, "JL_Aspal")
    n = pilih(t, 3, 7, 12)
    xc = math.sqrt((Ro + rf) ** 2 - (w + rf) ** 2)
    th = math.degrees(math.atan2(w + rf, xc))
    P = np.vstack([[(E, w)], busur_titik((xc, w + rf), rf, 270, 180 + th, n), busur_titik((0, 0), Ro, th, 90 - th, n * 2)[1:], busur_titik((w + rf, xc), rf, 270 - th, 180, n)[1:], [(w, E)]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    for q in range(4):
        M = putar(0, 0, 90 * q)[:2, :2]
        ld = [(3.5, 1.8), (s[-1] - 3.5, 1.8)]
        p, r, _ = tepi_trotoar(g, t, rapat(P @ M.T, 0.6 if t else 99), 1, tr, True, landai=ld)
        isi_poli(g, np.vstack([p[:, :2] + r * tr, [M @ (E, E)]]), KEREB + 0.01, "BG_Rumput")
        d = M
        zebra(g, d @ (0, E - 3.5), d @ (1, 0), 2 * w - 0.5, 3.0)
        # pulau pemisah berbentuk tetes
        y0, y1 = Ro + 1.6, E - 5.6
        pl = bulat(A([-0.25, y1], [0.25, y1], [1.7, y0], [-1.7, y0])[::-1], [0.5, 0.5, 0.2, 0.2], pilih(t, 1, 3, 5)) @ d.T
        g.lempeng(pl, 0, 0.17, "JL_Kereb")
        isi_poli(g, geser_dalam(pl if np.cross(np.r_[pl[1] - pl[0], 0], np.r_[pl[2] - pl[1], 0])[2] > 0 else pl[::-1], 0.18), 0.175, "JL_Rumput")
        garis(g, [d @ (0, E - 5.2), d @ (0, E - 5.0)], 0, 0.12)
        for x in (-w + 0.25, w - 0.25):
            garis(g, [d @ (x, xc), d @ (x, E)], 0, 0.12)
        a = np.radians(np.linspace(90 - 13, 90 + 13, 9))  # garis beri jalan putus-putus
        garis(g, np.c_[(Ro + 0.3) * np.cos(a), (Ro + 0.3) * np.sin(a)] @ d.T, 0, 0.3, "JL_Marka", (0.6, 0.5))
    k = pilih(t, 24, 56, 112)
    L = busur_titik((0, 0), 1.0, 0, 360, k)
    garis(g, L * 14.6, 0, 0.12, "JL_Marka", (2.0, 2.5))
    garis(g, L * (Ri + 0.35), 0, 0.12)
    # pulau tengah: kereb, taman berlapis, tugu
    tepi_trotoar(g, t, rapat(L * Ri, 0.6 if t else 99), -1, 1.6, True, pandu=False)
    isi_poli(g, (L * (Ri - 1.6))[:-1], KEREB + 0.01, "JL_Rumput")
    if t:
        for i in range(pilih(t, 0, 22, 40)):
            a = TAU * i / pilih(t, 0, 22, 40)
            semak(g, t, (7.3 * math.cos(a), 7.3 * math.sin(a), KEREB), 0.46, ("BG_Daun", "BG_Daun_Dua")[i % 2], i)
        if t == DETAIL:
            o = Geo().bola((0, 0, 0), 0.07, "JL_Bunga", 6, 4)
            o2 = Geo().bola((0, 0, 0), 0.07, "JL_Bunga_Kuning", 6, 4)
            rng = np.random.default_rng(2)
            for u, r0 in ((o, 6.2), (o2, 6.7)):
                a = rng.random(150) * TAU
                g.ulang(u, np.c_[(r0 + rng.normal(size=150) * 0.14) * np.cos(a), (r0 + rng.normal(size=150) * 0.14) * np.sin(a), np.full(150, KEREB + 0.09)])
    naikkan(g)
    dasar_modul(g, -E, -E, E, E, TD)
    for q in range(4):
        M = putar(0, 0, 90 * q)[:2, :2]
        for a, b in (((E, w), (E, E)), ((E, E), (w, E))):
            q0, q1 = M @ a, M @ b
            g.tambah([(*q0, TD), (*q1, TD), (*q1, TD + KEREB + 0.01), (*q0, TD + KEREB + 0.01)], [(0, 1, 2, 3)], "BG_Beton_Gelap")
    objek("Jalan", g, akar)
    tugu(akar, t, (0, 0, TD + KEREB), 0.85)


def trotoar(t):
    """Potongan trotoar 12 m dari dekat: landai 1:12, ubin pemandu, lubang pohon, bolar, tutup got."""
    akar = simpul("Trotoar", jenis="jalan", lebar=3.6, landai="1:12", muka_aspal=TD)
    g, L, w = Geo(), 6.0, 3.6
    isi_poli(g, persegi(-L, -3.0, L, 0.0), 0.0, "JL_Aspal")
    P = rapat([(-L, 0), (L, 0)], 0.6 if t else 99)
    tepi_trotoar(g, t, P, -1, w, True, landai=[(9.4, 1.8)])
    garis(g, [(-L, -0.35), (1.5, -0.35)], 0, 0.12)
    zebra(g, (3.4, -1.75), (0, 1), 2.4, 3.0)
    for x in (2.35, 3.4, 4.45):  # bolar di mulut landai
        pass
    for x in (2.1, 4.7):
        o = Geo().bubut([(0.075, 0), (0.075, 0.72), (0.085, 0.74), (0.085, 0.80), (0.05, 0.86), (0, 0.87)], "BG_Kusen_Gelap", pilih(t, 6, 12, 24)).silinder((0, 0, 0.55), (0, 0, 0.63), 0.078, "JL_Marka_Kuning", pilih(t, 6, 12, 24))
        g.gabung(o, geser=(x, 0.45, KEREB))
    # lubang pohon berkisi
    for x in (-4.2, -0.6):
        g.balok((x - 0.6, 0.42, KEREB), (x + 0.6, 1.62, KEREB + 0.03), "JL_Kereb").balok((x - 0.52, 0.50, KEREB + 0.03), (x + 0.52, 1.54, KEREB + 0.036), "JL_Tanah")
        if t:
            k = pilih(t, 0, 5, 10)
            for i in range(k):
                y = 0.52 + 1.0 * (i + 0.5) / k
                g.balok((x - 0.52, y - 0.028, KEREB + 0.036), (x + 0.52, y + 0.028, KEREB + 0.05), "JL_Tutup")
    for x in (-2.6, 5.4):
        tutup_got(g, t, (x, -0.42, 0.0), 0.5)
    tutup_got(g, t, (-2.4, 1.0, KEREB + 0.006), 0.7)
    naikkan(g)
    dasar_modul(g, -L, -3.0, L, w, TD)
    h = TD + KEREB + 0.01
    for a, b in (((L, 0), (L, w)), ((L, w), (-L, w)), ((-L, w), (-L, 0))):
        g.tambah([(*a, TD), (*b, TD), (*b, h), (*a, h)], [(0, 1, 2, 3)], "BG_Beton_Gelap")
    objek("Trotoar", g, akar)


def rumpun(g, t, c, h=0.35, n=9, mat="JL_Padi_0", benih=0, sebar=0.12, lengkung=0.5):
    """Rumpun helai (rumput atau padi): tiap helai segitiga melengkung dua sisi."""
    rng = np.random.default_rng(benih)
    for i in range(n):
        a, r = rng.random() * TAU, sebar * math.sqrt(rng.random())
        d = np.array([math.cos(a), math.sin(a), 0])
        p = np.array(c, float) + d * r
        hh, l = h * rng.uniform(0.7, 1.1), lengkung * h * rng.uniform(0.3, 1.0)
        s = np.array([-d[1], d[0], 0]) * h * 0.035
        m, e = p + d * l * 0.3 + [0, 0, hh * 0.62], p + d * l + [0, 0, hh]
        g.tambah([p - s, p + s, m + s * 0.8, m - s * 0.8, e], [(0, 1, 2, 3), (3, 2, 4), (3, 2, 1, 0), (4, 2, 3)], mat)


def jalan_desa(t):
    akar = simpul("Jalan_Desa", jenis="jalan", lebar_jalan=3.6, muka_aspal=TD)
    g, L = Geo(), 12.0
    n = pilih(t, 8, 20, 40)
    y = np.linspace(-L, L, n + 1)
    env = np.cos(y / (2 * L) * math.pi) ** 2
    P = np.c_[0.85 * np.sin(y / L * math.pi) * env, y, 0.03 * np.sin(y / L * math.pi) * env]
    X = 7.0
    w, zd = 1.8, TD
    rng = np.random.default_rng(1)
    acak = np.interp(np.arange(n + 1), np.arange(0, n + 1, 1), rng.normal(size=n + 1)) * 0.07 * (t > 0) * env
    p, d, r, s = jalur(P)
    def baris(a, z, goyang=0.0):
        a = np.asarray(a) if np.ndim(a) else np.full(n + 1, a)
        return np.c_[p[:, :2] + r * (a + acak * goyang)[:, None], p[:, 2] + z + zd]
    g.kisi(np.array([baris(-w, 0.0, -1), baris(-0.9, 0.03), baris(0, 0.045), baris(0.9, 0.03), baris(w, 0.0, 1)]), "JL_Aspal_Tua")
    tepi = lambda sx, z: np.c_[np.full(n + 1, sx * X), y, np.full(n + 1, zd + z)]
    # kanan: bahu rumput lalu parit irigasi; kiri: bahu rumput dan pagar bambu
    for a, b, za, zb, m in ((w, 2.9, 0.0, -0.02, "JL_Rumput"), (2.9, 3.35, -0.02, -0.24, "JL_Tanah"), (3.35, 4.05, -0.16, -0.16, "JL_Air"), (4.05, 4.5, -0.24, 0.0, "JL_Tanah")):
        A0, A1 = baris(a, za, 1 if a == w else 0), baris(b, zb)
        if m == "JL_Air":
            A0, A1 = baris(3.17, -0.16), baris(4.22, -0.16)
        g.kisi(np.array([A0, A1]), m)
    g.kisi(np.array([baris(4.5, 0.0), tepi(1, 0.02)]), "JL_Rumput")
    g.kisi(np.array([tepi(-1, 0.04), baris(-w, 0.0, -1)]), "JL_Rumput")
    # batu tepi parit
    if t:
        for a in (3.0, 4.42):
            q = baris(a, -0.03)
            g.sapu([(-0.11, -0.06), (0.11, -0.06), (0.09, 0.07), (-0.09, 0.07)], q, "BG_Beton", tegak=True)
        m = pilih(t, 0, 60, 260)
        for i in range(m):
            yy, sx = rng.uniform(-L + 0.3, L - 0.3), rng.choice((-1, 1))
            xx = np.interp(yy, y, p[:, 0]) + (rng.uniform(-6.2 + 1.3, -w - 0.15) if sx < 0 else rng.choice((rng.uniform(w + 0.1, 2.75), rng.uniform(4.7, 5.6))))
            if abs(xx) < X - 0.15:
                rumpun(g, t, (xx, yy, zd + 0.0), rng.uniform(0.14, 0.34), pilih(t, 0, 4, 7), f"JL_Padi_{rng.integers(3)}", i, 0.07)
    # pagar bambu di kiri
    k = pilih(t, 7, 13, 13)
    q = np.linspace(-L + 0.4, L - 0.4, k)
    Q = np.c_[np.interp(q, y, p[:, 0]) - 4.1, q, np.full(k, zd)]
    Q[:, 0] = np.maximum(Q[:, 0], -X + 0.3)
    for v in Q:
        g.silinder(v, v + [0, 0, 1.05], 0.045, "RM_Papan", pilih(t, 4, 6, 10))
    for h in (0.45, 0.88):
        g.pipa(Q + [0.05, 0, h], 0.03, "RM_Papan", pilih(t, 4, 6, 8))
    # patok kilometer
    x = np.interp(6.0, y, p[:, 0]) + 2.45
    g.balok((x - 0.13, 5.9, zd - 0.05), (x + 0.13, 6.1, zd + 0.55), "BG_Putih", 0.05 if t else 0).balok((x - 0.135, 5.895, zd + 0.38), (x + 0.135, 6.105, zd + 0.56), "JL_Marka_Kuning", 0.05 if t else 0)
    if t:
        g.tulisan("KM", (x, 5.89, zd + 0.28), 0.07, "BG_Kusen_Gelap", 0.004, "xz").tulisan("7", (x, 5.89, zd + 0.15), 0.12, "BG_Kusen_Gelap", 0.004, "xz")
    # dinding tanah di tepi modul mengikuti permukaan
    for yy, sg in ((0, -1), (n, 1)):
        prof = [tepi(-1, 0.04)[yy], baris(-w, 0.0, -1)[yy], baris(0, 0.045)[yy], baris(w, 0.0, 1)[yy], baris(2.9, -0.02)[yy], baris(3.35, -0.24)[yy], baris(4.05, -0.24)[yy], baris(4.5, 0)[yy], tepi(1, 0.02)[yy]]
        for a, b in zip(prof[:-1], prof[1:]):
            v = [(a[0], a[1], 0), (b[0], b[1], 0), b, a]
            g.tambah(v, [(0, 1, 2, 3) if sg < 0 else (3, 2, 1, 0)], "JL_Tanah")
        v = [baris(3.35, -0.24)[yy], baris(4.05, -0.24)[yy], baris(4.22, -0.16)[yy], baris(3.17, -0.16)[yy]]
        g.tambah(v, [(0, 1, 2, 3) if sg < 0 else (3, 2, 1, 0)], "JL_Air")
    for sx in (-1, 1):
        v = tepi(sx, 0.04 if sx < 0 else 0.02)
        g.kisi(np.array([np.c_[v[:, :2], np.zeros(n + 1)], v]), "JL_Tanah", balik=sx > 0)
    g.tambah([(-X, -L, 0), (X, -L, 0), (X, L, 0), (-X, L, 0)], [(3, 2, 1, 0)], "JL_Tanah")
    objek("Jalan", g, akar)


def jembatan(t):
    """Jembatan rangka baja Warren bentang 42 m: jalan 7 m dan trotoar gantung."""
    zd, B, H, L = 5.6, 4.3, 5.6, 21.0
    akar = simpul("Jembatan", jenis="jalan", bentang=42.0, dek=zd, lebar_jalan=7.0)
    g = Geo()
    b = "JL_Baja"
    n = 8
    x = np.linspace(-L, L, n + 1)
    prof = (0.34, 0.30)
    def btg(p, q, l=0.34, d=0.30):
        """Batang profil H (detail) atau kotak."""
        if t == DETAIL:
            v = satuan(np.asarray(q, float) - p)
            u = satuan(np.cross(v, [0, 1, 0]))
            for s in (-1, 1):
                g.batang(np.asarray(p) + u * s * l * 0.45, np.asarray(q) + u * s * l * 0.45, d, l * 0.10, b, atas=u)
            g.batang(p, q, l * 0.08, l * 0.9, b, atas=u) if False else g.batang(p, q, d * 0.10, l * 0.9, b, atas=u)
        else:
            g.batang(p, q, d, l, b, atas=(0, 0, 1) if abs(q[2] - p[2]) < 0.1 else (0, 1, 0)) if False else g.batang(p, q, l * 0.9, d, b, atas=(0, 1, 0))
    for s in (-1, 1):
        y = s * B
        z0, z1 = zd - 0.25, zd + H
        btg((-L, y, z0), (L, y, z0), 0.46, 0.36)
        btg((x[1] - (x[1] - x[0]) / 2, y, z1), (x[-2] + (x[1] - x[0]) / 2, y, z1), 0.46, 0.36)
        for i in range(n):
            m = (x[i] + x[i + 1]) / 2
            btg((x[i], y, z0), (m, y, z1), 0.36, 0.30)
            btg((m, y, z1), (x[i + 1], y, z0), 0.36, 0.30)
        if t == DETAIL:  # pelat buhul berbaut
            for i in range(n + 1):
                g.balok((x[i] - 0.55, y - 0.20, z0 - 0.2), (x[i] + 0.55, y + 0.20, z0 + 0.55), b, 0.01)
                g.ulang(Geo().silinder((0, -0.225, 0), (0, 0.225, 0), 0.022, "JL_Baja_Abu", 6), [(x[i] + u, y, z0 + v) for u in (-0.42, -0.28, 0.28, 0.42) for v in (0.0, 0.18, 0.36)])
                if i < n:
                    m = (x[i] + x[i + 1]) / 2
                    g.balok((m - 0.5, y - 0.20, z1 - 0.5), (m + 0.5, y + 0.20, z1 + 0.2), b, 0.01)
    for i in range(n):  # ikatan angin atas dan portal
        m = (x[i] + x[i + 1]) / 2
        g.batang((m, -B, zd + H), (m, B, zd + H), 0.24, 0.28, b)
        if t and i < n - 1:
            k = (x[i + 1] + x[i + 2]) / 2
            g.batang((m, -B, zd + H), (k, B, zd + H), 0.12, 0.12, b).batang((m, B, zd + H), (k, -B, zd + H), 0.12, 0.12, b)
    for i in range(n + 1):  # gelagar melintang
        g.batang((x[i], -B - 1.6, zd - 0.55), (x[i], B + 1.6, zd - 0.55), 0.26, 0.6, b)
    for y in np.linspace(-3, 3, pilih(t, 2, 4, 5)):
        g.batang((-L, y, zd - 0.42), (L, y, zd - 0.42), 0.18, 0.36, b)
    # lantai kendaraan, kereb, trotoar gantung
    g.balok((-L, -3.95, zd - 0.24), (L, 3.95, zd - 0.02), "BG_Beton")
    P = [(-L, 0, 0), (L, 0, 0)]
    for s in (-1, 1):
        pita(g, P, 0, s * 3.5, "JL_Aspal", 0.05, 0.0, zd)
        g.balok((-L, s * 3.5 if s > 0 else -3.95, zd - 0.02), (L, 3.95 if s > 0 else s * 3.5, zd + 0.25), "BG_Beton", 0.02 if t else 0)
        garis(g, P, s * 3.25, 0.12, z=zd + 0.016)
        g.balok((-L, s * (B + 0.3) if s > 0 else -B - 1.65, zd - 0.24), (L, B + 1.65 if s > 0 else s * (B + 0.3), zd + 0.02), "BG_Beton")
        pagar(g, t, [(-L, s * (B + 1.6), zd + 0.02), (L, s * (B + 1.6), zd + 0.02)], 1.1, "besi", "JL_Baja_Abu", 0.16, 0.016)
        if t:  # pagar pengaman W
            for xx in np.arange(-L + 1, L, 2.0):
                g.balok((xx - 0.05, s * 3.72 - 0.05, zd + 0.25), (xx + 0.05, s * 3.72 + 0.05, zd + 0.85), "JL_Baja_Abu")
            w = [(-0.02, 0), (0.05, 0.05), (0.0, 0.15), (0.05, 0.25), (-0.02, 0.30)]
            S = np.array([[(q, s * (3.64 - a), zd + 0.52 + c) for a, c in w] for q in (-L, L)])
            g.kisi(S, "BG_Logam", balik=s < 0).kisi(S, "BG_Logam", balik=s > 0)
    garis(g, P, 0, 0.12, "JL_Marka", (3.0, 5.0), zd + 0.063, 1.0)
    # kepala jembatan dan pilar
    for s in (-1, 1):
        q = A([s * (L - 0.6), 0], [s * (L + 5.0), 0], [s * (L + 5.0), zd - 0.02], [s * (L + 0.1), zd - 0.02], [s * (L + 0.1), zd - 1.1], [s * (L - 0.6), zd - 1.1])
        g.lempeng(q, -B - 1.7, B + 1.7, "BG_Beton", "xz")
        for y in (-B, B):
            g.balok((s * (L - 0.25) - 0.35, y - 0.4, zd - 1.1), (s * (L - 0.25) + 0.35, y + 0.4, zd - 0.86), "JL_Kereb_Hitam")
        R = [(s * L, 0, 0), (s * (L + 5.0), 0, 0)]
        for k in (-1, 1):
            pita(g, R if s > 0 else R[::-1], 0, k * 3.5, "JL_Aspal", 0.05, 0.0, zd)
            g.balok((s * L, k * 3.5 if k > 0 else -B - 1.65, zd - 0.05), (s * (L + 5.0), B + 1.65 if k > 0 else k * 3.5, zd + 0.17), "BG_Beton")
        garis(g, R, 0, 0.12, z=zd + 0.063)
    if t:
        m = Muka(g, t, (L + 3.4, -B - 1.72), (L + 4.8, -B - 1.72), zd + 0.17)
    objek("Jembatan", g, akar)


def jpo(t):
    """Jembatan penyeberangan orang: bentang 22 m, ruang bebas 5,2 m, tangga dua sisi sejajar jalan."""
    zf, X, W = 5.75, 11.0, 2.6
    akar = simpul("JPO", jenis="jalan", ruang_bebas=5.2, bentang=22.0, lebar=W)
    g = Geo()
    b = "JL_Baja_Biru"
    g.balok((-X - 1.6, -W / 2, zf - 0.22), (X + 1.6, W / 2, zf), "BG_Beton")
    for y in (-W / 2 + 0.12, W / 2 - 0.12):
        g.batang((-X, y, zf - 0.36), (X, y, zf - 0.36), 0.22, 0.36, b)
    if t:
        for x in np.linspace(-X, X, pilih(t, 0, 9, 15)):
            g.batang((x, -W / 2, zf - 0.30), (x, W / 2, zf - 0.30), 0.12, 0.2, b)
    # pilar T
    for x in (-X, X):
        g.balok((x - 0.6, -0.9, 0), (x + 0.6, 0.9, 0.35), "BG_Beton", 0.04 if t else 0).silinder((x, 0, 0.35), (x, 0, zf - 0.85), 0.32, "BG_Beton", pilih(t, 8, 16, 32)).kotak((x, 0, zf - 0.70), (0.7, W + 0.1, 0.36), "BG_Beton", 0.02 if t else 0)
    # pagar, rangka atap, atap lengkung
    k = pilih(t, 6, 10, 16)
    xs = np.linspace(-X - 1.45, X + 1.45, k)
    for s in (-1, 1):
        y = s * (W / 2 - 0.06)
        for x in xs:
            g.batang((x, y, zf), (x, y, zf + 2.5), 0.07, 0.07, b)
        pagar(g, t, [(xs[0], y, zf), (xs[-1], y, zf)], 1.15, "besi", b, 0.13, 0.014)
        g.batang((xs[0], y, zf + 2.5), (xs[-1], y, zf + 2.5), 0.08, 0.10, b)
        if s < 0 and t:
            pass
    a = np.linspace(-1, 1, pilih(t, 5, 9, 15))
    pr = np.c_[a * (W / 2 + 0.35), zf + 2.55 + 0.42 * (1 - a * a)]
    S = np.array([np.c_[np.full(len(a), x), pr] for x in (xs[0] - 0.3, xs[-1] + 0.3)])
    g.kisi(S, "BG_Kaca_A").kisi(S - [0, 0, 0.03], "BG_Kaca_A", balik=True)
    if t:
        for x in xs:
            g.sapu([(-0.03, -0.04), (0.03, -0.04), (0.03, 0.04), (-0.03, 0.04)], np.c_[np.full(len(a), x), pr[:, 0], pr[:, 1] - 0.05], b, atas=(1, 0, 0))
    # tangga: dua lari dengan bordes, di kedua ujung, sejajar jalan (arah Y)
    n = 16
    tj, ij = zf / (2 * n), 0.30
    for sx in (-1, 1):
        xc = sx * (X + 0.55)
        for sy in ((1,) if t == -1 else (1, -1)):
            y0 = sy * W / 2
            for f in (0, 1):  # f=0 lari atas, f=1 lari bawah
                yy = y0 + sy * f * (n * ij + 1.5)
                zz = zf - f * n * tj
                p = np.array([xc, yy + sy * n * ij, zz - n * tj])
                # pelat tangga sebagai sapuan gerigi
                q = []
                for i in range(n):
                    q += [(sy * (n - i) * ij, i * tj), (sy * (n - i) * ij, (i + 1) * tj)]
                q += [(0.0, n * tj), (0.0, n * tj - 0.34), (sy * n * ij, -0.0 if f else -0.18)]
                q = np.array(q) + [yy, zz - n * tj]
                q[:, 1] = np.maximum(q[:, 1], 0)
                g.lempeng(q, xc - 0.9, xc + 0.9, "BG_Beton", "yz")
                for dx in (-0.88, 0.88):
                    g.batang((xc + dx, yy, zz + 1.0), (xc + dx, yy + sy * n * ij, zz - n * tj + 1.0), 0.05, 0.05, b)
                    for i in range(0, n + 1, pilih(t, 8, 3, 1)):
                        h = zz - i * tj
                        g.batang((xc + dx, yy + sy * i * ij, max(0.0, h - 0.02)), (xc + dx, yy + sy * i * ij, h + 1.0), 0.025, 0.025, b)
                if f == 0:  # bordes
                    a0, a1 = yy + sy * n * ij, yy + sy * (n * ij + 1.5)
                    zz2 = zz - n * tj
                    g.balok((xc - 0.95, min(a0, a1), zz2 - 0.2), (xc + 0.95, max(a0, a1), zz2), "BG_Beton")
                    for dx in (-0.88, 0.88):
                        pagar(g, t, [(xc + dx, a0, zz2), (xc + dx, a1, zz2)], 1.0, "besi", b, 0.15, 0.013)
                    g.silinder((xc, (a0 + a1) / 2, 0), (xc, (a0 + a1) / 2, zz2 - 0.2), 0.2, "BG_Beton", pilih(t, 6, 12, 20))
        for dx in (1.55 * sx,):
            pagar(g, t, [(sx * X + dx, -W / 2, zf), (sx * X + dx, W / 2, zf)], 1.15, "besi", b, 0.13, 0.014)
    if t:  # rambu ruang bebas dan papan nama
        for s, a in ((-1, "xz"), (1, "-xz")):
            g.balok((-4.2, s * (W / 2 + 0.02) - 0.03, zf + 0.12), (4.2, s * (W / 2 + 0.02) + 0.03, zf + 1.02), "BG_Hijau").tulisan("UTAMAKAN KESELAMATAN", (0, s * (W / 2 + 0.05), zf + 0.57), 0.42, "BG_Putih", 0.02, a, lebar_maks=7.6)
            g.silinder((-6.5, s * (W / 2 + 0.05), zf + 0.55), (-6.5, s * (W / 2 + 0.09), zf + 0.55), 0.42, "BG_Merah", 24).silinder((-6.5, s * (W / 2 + 0.06), zf + 0.55), (-6.5, s * (W / 2 + 0.10), zf + 0.55), 0.32, "BG_Putih", 24).tulisan("5,1 m", (-6.5, s * (W / 2 + 0.10), zf + 0.55), 0.17, "BG_Kusen_Gelap", 0.01, a)
    objek("JPO", g, akar)


def palang_rel(akar, t, nama, c, L, arah, bahan_=("BG_Merah", "BG_Putih")):
    """Palang pintu kereta: tiang, silang Andreas, dua lampu merah bergantian, lengan berporos."""
    x, y, z = c
    g = Geo()
    s = pilih(t, 6, 12, 20)
    g.balok((x - 0.35, y - 0.35, z), (x + 0.35, y + 0.35, z + 0.12), "BG_Beton").kotak((x, y, z + 0.66), (0.42, 0.42, 1.08), "BG_Kuning", 0.03 if t else 0).silinder((x, y + 0.36 * -np.sign(y) * -1, z), (x, y + 0.36 * np.sign(y), z + 3.9), 0.06, "BG_Putih", s)
    yy, f = y + 0.36 * np.sign(y), np.sign(y)
    for a in (35, -35):
        g.kotak((x, yy + f * 0.09, z + 3.55), (1.35, 0.03, 0.17), "BG_Putih", R=(0, a, 0)).kotak((x, yy + f * 0.092, z + 3.55), (0.72, 0.034, 0.17), "BG_Merah", R=(0, a, 0))
    g.kotak((x, yy + f * 0.10, z + 2.75), (1.05, 0.05, 0.42), "BG_Kusen_Gelap", 0.02 if t else 0)
    if t:
        for d in (-0.30, 0.30):
            g.bubut([(0.17, 0), (0.17, 0.16), (0.155, 0.16), (0.155, 0)], "BG_Kusen_Gelap", s, (x + d, yy + f * 0.12, z + 2.75), (0, f, 0), None)
    g.bubut([(0.02, 0.26), (0.10, 0.2), (0.17, 0.08), (0.19, 0.0), (0, 0)], "BG_Logam", s, (x, yy, z + 3.9))
    objek("Tiang_" + nama, g, akar)
    for i, d in enumerate((-0.30, 0.30)):
        l = Geo().bubut([(0.135, 0), (0.11, 0.03), (0, 0.045)], "JL_Sinyal_Merah", s, sumbu=(0, f, 0))
        objek(f"Lampu_{nama}_{i + 1}", l, akar, (x + d, yy + f * 0.125, z + 2.75), fungsi="lampu_silang", fase=i)
    p = Geo()
    n = 10
    for i in range(n):
        p.balok((arah * (0.25 + (L - 0.25) * i / n), -0.03, -0.055), (arah * (0.25 + (L - 0.25) * (i + 1) / n), 0.03, 0.055), bahan_[i % 2])
    p.balok((-arah * 0.95, -0.05, -0.07), (arah * 0.25, 0.05, 0.07), "BG_Kusen_Gelap").kotak((-arah * 0.85, 0, -0.05), (0.42, 0.22, 0.34), "BG_Logam_Gelap", 0.02 if t else 0)
    if t:
        for i in range(1, n, 2):
            p.bola((arah * (0.25 + (L - 0.25) * i / n), 0, 0.08), 0.03, "JL_Sinyal_Merah", 8, 5)
    objek("Palang_" + nama, p, akar, (x, y - f * 0.27, z + 1.02), gerak="putar", sumbu="y", maks=-85.0 * arah, fungsi="palang_rel")


def rel_perlintasan(t):
    akar = simpul("Perlintasan_Rel", jenis="jalan", kepala_rel=H_REL + TD, muka_aspal=TD, sepur=2)
    g, X, Y, w = Geo(), 14.0, 16.0, 3.5
    ys = (-1.9, 1.9)
    # tanah rumput dengan lembah balas; jalan naik ke muka kepala rel
    P = np.array([(0, -Y, 0), (0, -11, 0), (0, -8, 0.10), (0, -5, 0.32), (0, -3.6, H_REL - 0.01), (0, 3.6, H_REL - 0.01), (0, 5, 0.32), (0, 8, 0.10), (0, 11, 0), (0, Y, 0)], float)
    for s in (-1, 1):
        for a, b in ((-Y, -4.0), (4.0, Y)):
            q = np.array([p for p in P if a - 1e-6 <= p[1] <= b + 1e-6] + ([[0, a, np.interp(a, P[:, 1], P[:, 2])]] if a not in P[:, 1] else []) + ([[0, b, np.interp(b, P[:, 1], P[:, 2])]] if b not in P[:, 1] else []))
            q = q[np.argsort(q[:, 1])]
            pita(g, q, 0, s * w, "JL_Aspal", 0.05, 0.0)
            pita(g, q, s * w, s * (w + 1.6), "JL_Rumput", 0.0, -0.04)
            z = np.zeros(len(q))
            S = np.array([np.c_[np.full(len(q), s * (w + 1.6)), q[:, 1], q[:, 2] - 0.04], np.c_[np.full(len(q), s * (w + 3.0)), q[:, 1], z]])
            g.kisi(S, "JL_Rumput", balik=s < 0)
            xa, xb = sorted((s * (w + 3.0), s * X))
            isi_poli(g, persegi(xa, a, xb, b), 0.0, "JL_Rumput")
            garis(g, q, s * (w - 0.25), 0.12, z=0.016)
    for a, b in ((-Y, -8.6), (8.6, Y)):
        q = [(0, y, np.interp(y, P[:, 1], P[:, 2]) + 0.05) for y in np.linspace(a, b, 6)]
        garis(g, q, 0, 0.12)
    for s in (-1, 1):  # garis henti dan huruf KA
        y = s * 7.2
        z = np.interp(abs(y), (5, 8), (0.32, 0.10)) + 0.045
        x0, x1 = (0.1, w - 0.3) if s > 0 else (-w + 0.3, -0.1)  # sisi kiri bagi yang mendekat
        g.bidang((x0, y - 0.2, z + 0.03), (x1, y - 0.2, z + 0.03 - 0.0), (x1, y + 0.2, z + 0.0), (x0, y + 0.2, z + 0.0), "JL_Marka", None)
        if t:
            g.tulisan("KA", (w / 2 if s > 0 else -w / 2, s * 12.6, 0.040), 1.3, "JL_Marka", 0.003, "xy", R=None) if s < 0 else g.gabung(Geo().tulisan("KA", (0, 0, 0), 1.3, "JL_Marka", 0.003, "xy"), putar(0, 0, 180), (w / 2, 12.6, 0.040))
    # balas menerus dan rel
    g.lempeng(A([-4.0, 0.0], [4.0, 0.0], [3.4, 0.24], [-3.4, 0.24]), -X, X, "UM_Balas", "yz")
    for y in ys:
        rel(g, t, [(-X, y), (X, y)], balas=False)
    # panel perlintasan dari beton dengan alur flens
    h = H_REL - 0.006
    for y0 in ys:
        for a, b in ((-0.455, 0.455), (-1.35, -0.62), (0.62, 1.35)):
            k = pilih(t, 1, 4, 4)
            for i in range(k):
                x0, x1 = -4.4 + 8.8 * i / k, -4.4 + 8.8 * (i + 1) / k
                g.balok((x0 + 0.01, y0 + a, 0.2), (x1 - 0.01, y0 + b, h), "BG_Beton_Gelap", 0.008 if t == DETAIL else 0)
    g.balok((-4.4, -0.50, 0.2), (4.4, 0.50, h), "JL_Aspal").balok((-4.4, -4.05, 0.05), (4.4, -3.27, h), "JL_Aspal").balok((-4.4, 3.27, 0.05), (4.4, 4.05, h), "JL_Aspal")
    # gardu jaga
    x, y = 8.6, 6.6
    g.balok((x - 1.3, y - 1.1, 0), (x + 1.3, y + 1.1, 0.35), "BG_Beton").balok((x - 1.1, y - 0.9, 0.35), (x + 1.1, y + 0.9, 2.95), "BG_Kuning_Muda")
    for i, m in enumerate(muka_semua(g, t, persegi(x - 1.1, y - 0.9, x + 1.1, y + 0.9), 0.35)):
        m.pasang(jendela(t, m.L - 0.6, 1.0, 0.0, (2, 1), "BG_Kusen_Gelap", "BG_Kaca", 0.05, 0.05), [(m.L / 2, 1.1)], 0.07) if i != 1 else m.pasang(pintu(t, 0.8, 2.0, 0.0, 1, "BG_Biru", "BG_Kusen_Gelap"), [(m.L / 2, 0.02)], 0.07)
    limas(g, t, x - 1.1, y - 0.9, x + 1.1, y + 0.9, 2.95, 28, 0.45)
    if t:
        rng = np.random.default_rng(4)
        for i in range(pilih(t, 0, 40, 160)):
            a, b = rng.uniform(-X + 0.3, X - 0.3), rng.choice((-1, 1)) * rng.uniform(4.4, Y - 0.4)
            if abs(a) > w + 3.1 and not (abs(a - x) < 1.7 and abs(b - y) < 1.6):
                rumpun(g, t, (a, b, 0), rng.uniform(0.14, 0.32), pilih(t, 0, 4, 7), f"JL_Padi_{rng.integers(3)}", i, 0.07)
    naikkan(g)
    dasar_modul(g, -X, -Y, X, Y, TD, "JL_Tanah")
    for yy, sg in ((-Y, -1), (Y, 1)):
        q = [(-w - 3, yy, TD), (-w - 1.6, yy, TD - 0.04), (-w, yy, TD), (0, yy, TD + 0.05), (w, yy, TD), (w + 1.6, yy, TD - 0.04), (w + 3, yy, TD)]
        g.tambah([(-w, yy, TD), (w, yy, TD), (0, yy, TD + 0.05)], [(0, 1, 2) if sg < 0 else (2, 1, 0)], "BG_Beton_Gelap")
    for sx in (-1, 1):
        q = [(sx * X, -4.0, TD), (sx * X, 4.0, TD), (sx * X, 3.4, TD + 0.24), (sx * X, -3.4, TD + 0.24)]
        g.tambah(q, [(0, 1, 2, 3) if sx > 0 else (3, 2, 1, 0)], "UM_Balas")
    objek("Perlintasan", g, akar)
    palang_rel(akar, t, "Selatan", (-w - 0.75, -5.0, TD + 0.24), 2 * w + 0.6, 1)
    palang_rel(akar, t, "Utara", (w + 0.75, 5.0, TD + 0.24), 2 * w + 0.6, -1)

# ------------------------------------------------------------------ modul sambung untuk miniatur (jalan 2 lajur 8 m, trotoar 3 m)
def tutup_ujung(g, a, b):
    """Muka tegak penutup tepi trotoar di batas modul, dari a ke b berlawanan jarum jam."""
    g.tambah([(*a, TD), (*b, TD), (*b, TD + KEREB + 0.01), (*a, TD + KEREB + 0.01)], [(0, 1, 2, 3)], "BG_Beton_Gelap")


def jalan_lurus(t):
    akar = simpul("Jalan_Lurus", jenis="jalan", lebar_jalan=8.0, panjang=20.0, muka_aspal=TD)
    g, L, w = Geo(), 10.0, 4.0
    P = [(0, -L), (0, L)]
    pita(g, P, -w, w, "JL_Aspal")
    for y in (-7.5, -2.5, 2.5, 7.5):
        garis(g, [(0, y - 1.5), (0, y + 1.5)], 0, 0.12)
    for s in (-1, 1):
        garis(g, P, s * (w - 0.25), 0.12)
        tepi_trotoar(g, t, rapat([(s * w, -L), (s * w, L)], 0.6 if t else 99), s, 3.0, belang=True)
        if t:
            tutup_got(g, t, (s * (w - 0.5), 0, 0.012), 0.5)
    naikkan(g)
    dasar_modul(g, -w - 3, -L, w + 3, L, TD)
    for a, b in (((w, -L), (w + 3, -L)), ((w + 3, -L), (w + 3, L)), ((w + 3, L), (w, L)), ((-w, L), (-w - 3, L)), ((-w - 3, L), (-w - 3, -L)), ((-w - 3, -L), (-w, -L))):
        tutup_ujung(g, a, b)
    objek("Jalan", g, akar)


def pertigaan(t):
    """Simpang tiga: lengan barat, timur, dan selatan."""
    akar = simpul("Pertigaan", jenis="jalan", radius_sudut=6.0, lebar_jalan=8.0, muka_aspal=TD)
    g, E, w, R, tr = Geo(), 20.0, 4.0, 6.0, 3.0
    isi_poli(g, persegi(-E, -E, E, E), 0.0, "JL_Aspal")
    n = pilih(t, 4, 8, 14)
    for q in (2, 3):
        M = putar(0, 0, 90 * q)[:2, :2]
        P = np.vstack([[(E, w)], busur_titik((w + R, w + R), R, 270, 180, n), [(w, E)]])
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        ld = [(E - w - R - 2.0, 1.8), (s[-1] - (E - w - R - 2.0), 1.8)]
        p, r, _ = tepi_trotoar(g, t, rapat(P @ M.T, 0.6 if t else 99), 1, tr, True, landai=ld)
        isi_poli(g, np.vstack([p[:, :2] + r * tr, [M @ (E, E)]]), KEREB + 0.01, "BG_Paving" if q == 2 else "BG_Rumput")
    tepi_trotoar(g, t, rapat([(E, w), (-E, w)], 0.6 if t else 99), 1, tr, True, landai=[(E - w - R - 2.0, 1.8), (E + w + R + 2.0, 1.8)])
    isi_poli(g, persegi(-E, w + tr, E, E), KEREB + 0.01, "BG_Rumput")
    for q in (1, 2, 3):
        d = putar(0, 0, 90 * q)[:2, :2]
        zebra(g, d @ (0, w + R + 2.0), d @ (1, 0), 2 * w - 0.5, 3.0)
        y0 = w + R + 4.6
        a, b, c = d @ (0.1, y0), d @ (w - 0.3, y0), d @ (0, 0.3)
        g.tambah([(*x, 0.013) for x in (a, b, b + c, a + c)], [(0, 1, 2, 3)], "JL_Marka")
        garis(g, [d @ (0, y0 + 0.3), d @ (0, E)], 0, 0.12)
        for x in (-w + 0.25, w - 0.25):
            garis(g, [d @ (x, w + R + 0.2), d @ (x, E)], 0, 0.12)
        panah(g, d @ (w / 2, y0 + 2.9), d @ (0, -1), {1: "lurus", 2: "kiri", 3: "lurus"}[q])
    garis(g, [(-w - R, w - 0.25), (w + R, w - 0.25)], 0, 0.12)
    naikkan(g)
    dasar_modul(g, -E, -E, E, E, TD)
    for a, b in (((E, w), (E, E)), ((E, E), (-E, E)), ((-E, E), (-E, w)), ((-E, -w), (-E, -E)), ((-E, -E), (-w, -E)), ((w, -E), (E, -E)), ((E, -E), (E, -w))):
        tutup_ujung(g, a, b)
    objek("Simpang", g, akar)


def tikungan(t):
    """Belokan 90 derajat antara lengan selatan dan timur, jari-jari garis tengah 14 m."""
    akar = simpul("Tikungan", jenis="jalan", radius=14.0, lebar_jalan=8.0, muka_aspal=TD)
    g, E, w, Rc, tr = Geo(), 20.0, 4.0, 14.0, 3.0
    n = pilih(t, 6, 12, 22)
    C = (Rc, -Rc)
    dalam = np.vstack([[(w, -E)], busur_titik(C, Rc - w, 180, 90, n), [(E, -w)]])
    luar = np.vstack([[(E, w)], busur_titik(C, Rc + w, 90, 180, n), [(-w, -E)]])
    isi_poli(g, np.vstack([dalam, luar]), 0.0, "JL_Aspal")
    p, r, _ = tepi_trotoar(g, t, rapat(dalam, 0.6 if t else 99), 1, tr, True)
    isi_poli(g, np.vstack([p[:, :2] + r * tr, [(E, -E)]]), KEREB + 0.01, "BG_Rumput")
    p, r, _ = tepi_trotoar(g, t, rapat(luar, 0.6 if t else 99), 1, tr, True)
    isi_poli(g, np.vstack([p[:, :2] + r * tr, [(-E, -E), (-E, E), (E, E)]]), KEREB + 0.01, "BG_Rumput")
    for ra, putus in ((Rc - w + 0.25, None), (Rc + w - 0.25, None), (Rc, (3.0, 2.0))):
        k = ra - Rc
        garis(g, np.vstack([[(k * -1, -E)], busur_titik(C, ra, 180, 90, n * 2), [(E, k)]]), 0, 0.12, "JL_Marka", putus)
    naikkan(g)
    dasar_modul(g, -E, -E, E, E, TD)
    for a, b in (((E, w), (E, E)), ((E, E), (-E, E)), ((-E, E), (-E, -E)), ((-E, -E), (-w, -E)), ((w, -E), (E, -E)), ((E, -E), (E, -w))):
        tutup_ujung(g, a, b)
    objek("Jalan", g, akar)


def rel_lurus(t):
    akar = simpul("Rel_Lurus", jenis="jalan", kepala_rel=H_REL + TD, panjang=28.0, sepur=2)
    g, X = Geo(), 14.0
    for s in (-1, 1):
        a, b = sorted((s * 3.9, s * 5.0))
        isi_poli(g, persegi(-X, a, X, b), 0.0, "JL_Rumput")
    g.lempeng(A([-4.0, 0.0], [4.0, 0.0], [3.4, 0.24], [-3.4, 0.24]), -X, X, "UM_Balas", "yz")
    for y in (-1.9, 1.9):
        rel(g, t, [(-X, y), (X, y)], balas=False)
    if t:
        rng = np.random.default_rng(8)
        for i in range(pilih(t, 0, 14, 60)):
            rumpun(g, t, (rng.uniform(-X + 0.3, X - 0.3), rng.choice((-1, 1)) * rng.uniform(4.15, 4.85), 0), rng.uniform(0.12, 0.28), pilih(t, 0, 4, 7), f"JL_Padi_{rng.integers(3)}", i, 0.07)
    naikkan(g)
    dasar_modul(g, -X, -5.0, X, 5.0, TD, "JL_Tanah")
    objek("Rel", g, akar)


def jalur_layang(t):
    """Jalur layang MRT 20 m: tiang T, gelagar kotak beton, dua sepur, parapet."""
    H = 8.0
    akar = simpul("Jalur_Layang", jenis="jalan", kepala_rel=H + H_REL - 0.2, panjang=20.0, sepur=2)
    g, X = Geo(), 10.0
    b = 0.06 if t == DETAIL else 0
    k = pilih(t, 8, 16, 32)
    g.lempeng(bulat(persegi(-1.9, -1.9, 1.9, 1.9), [0.15] * 4, 2) if t else persegi(-1.9, -1.9, 1.9, 1.9), 0, 0.5, "BG_Beton")
    g.silinder((0, 0, 0.5), (0, 0, 5.0), 0.95, "BG_Beton", k)
    g.lempeng(A([-0.95, 4.6], [0.95, 4.6], [2.6, 5.75], [2.6, 6.15], [-2.6, 6.15], [-2.6, 5.75]), -0.95, 0.95, "BG_Beton", "yz", tumpul=b)
    for y in (-1.5, 1.5):
        for x in (-0.5, 0.5):
            g.balok((x - 0.25, y - 0.3, 6.15), (x + 0.25, y + 0.3, 6.25), "BG_Kusen_Gelap")
    g.lempeng(A([-1.9, 6.25], [1.9, 6.25], [2.7, 7.35], [4.4, 7.72], [4.4, H], [-4.4, H], [-4.4, 7.72], [-2.7, 7.35]), -X, X, "BG_Beton", "yz")
    for s in (-1, 1):
        g.balok((-X, s * 4.25 - 0.13, H - 0.02), (X, s * 4.25 + 0.13, H + 1.05), "BG_Beton")
        if t:
            g.balok((-X, s * 4.40 - 0.03, H + 0.35), (X, s * 4.40 + 0.03, H + 0.62), "JL_Baja_Biru")
            for x in np.arange(-X + 1.25, X, 2.5):
                g.balok((x - 0.02, s * 4.385 - 0.012, H + 0.02), (x + 0.02, s * 4.385 + 0.012, H + 1.03), "BG_Beton_Gelap")
    r = Geo()
    for y in (-1.9, 1.9):
        rel(r, t, [(-X, y), (X, y)], balas=False)
    g.gabung(r, np.eye(3), (0, 0, H - 0.2))
    objek("Layang", g, akar)
