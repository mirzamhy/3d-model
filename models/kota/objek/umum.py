"""umum.py: bangunan umum (masjid, gereja, sekolah, rumah sakit, gedung kolonial, stasiun, balai desa, pos ronda). Muka -Y."""
from bangunan import *
from gedung import antena, ruang_mesin, var_jendela
from niaga import garis_parkir

bahan("UM_Kubah", "#1f8f8a", 0.32, 0.25)
bahan("UM_Kubah_Dua", "#f1ead6", 0.36, 0.1)
bahan("UM_Kubah_Tiga", "#d6a531", 0.32, 0.5)
bahan("UM_Emas", "#d9a93a", 0.28, 0.85)
bahan("UM_Marmer", "#f3f1ea", 0.5, tekstur="plester", ubin=3.0)
bahan("UM_Hijau", "#2c8466", 0.55)
bahan("UM_Hijau_Tua", "#1d5a47", 0.55)
bahan("UM_Bata", "#a9553d", 0.88, tekstur="bata", ubin=0.96)
bahan("UM_Batu_Putih", "#ebe5d8", 0.75, tekstur="plester", ubin=3.0)
bahan("UM_Sirap", "#4c5560", 0.7)
bahan("UM_Sirap_B", "#424a54", 0.7)
bahan("UM_Sirap_C", "#59636f", 0.7)
for i, w in enumerate(("#c7473f", "#3b78c2", "#e4b43f", "#3c9b68", "#7a58a8")):
    bahan(f"UM_Patri_{i}", w, 0.25, pijar=0.12)
bahan("UM_Rel", "#8b7e74", 0.42, 0.75)
bahan("UM_Rel_Atas", "#c9ccd0", 0.22, 0.95)
bahan("UM_Bantalan", "#9b968c", 0.9)
bahan("UM_Balas", "#8a847b", 0.95, tekstur="kerikil", ubin=2.0)
bahan("UM_Lantai_Lapangan", "#3f7f5e", 0.85)
bahan("UM_Pudar", "#f6f1e3", 0.8, tekstur="plester", ubin=3.0)


def busur(w, h, gaya="bulat", n=10, cx=0.0, y0=0.0):
    """Poligon bukaan berkepala lengkung selebar w, tinggi total h, alas di y0. gaya: bulat, lancip, tapal."""
    r = w / 2
    if gaya == "lancip":
        R = w * 0.82
        a = np.linspace(0, math.acos((R - r) / R), n // 2 + 1)
        top = R * math.sin(a[-1])
        kn = np.c_[-(R - r) + R * np.cos(a), R * np.sin(a)]
        k = np.vstack([kn, (kn * [-1, 1])[::-1][1:]])
    else:
        a = np.linspace(0, math.pi, n + 1)
        top, k = r, np.c_[r * np.cos(a), r * np.sin(a)]
    k[:, 1] += h - top
    return np.vstack([[(-r, 0), (r, 0)], k]) + [cx, y0]


def panel_busur(t, w, h, bw, bh, gaya, mat, d=0.3, y0=0.0, bingkai_mat=None, tonjol=0.08):
    """Panel dinding w x h dengan satu bukaan lengkung bw x bh; x tengah, z = 0 muka luar."""
    n = pilih(t, 4, 8, 16)
    b = busur(bw, bh, gaya, n, 0, y0)
    b = b if y0 > 0 else b + [0, 1e-4]
    g = Geo().lempeng(A([-w / 2, 0], [w / 2, 0], [w / 2, h], [-w / 2, h]), -d, 0, mat, lubang=[b])
    if bingkai_mat and t:
        lr = busur(bw + 0.34, bh + 0.17, gaya, n, 0, y0)
        i = np.append(np.arange(1, len(b)), 0)  # kaki kanan, lengkung, kaki kiri
        P = np.array([np.c_[b[i], np.full(len(i), 0.0)], np.c_[b[i], np.full(len(i), tonjol)], np.c_[lr[i], np.full(len(i), tonjol)], np.c_[lr[i], np.full(len(i), 0.0)]])
        g.kisi(P, bingkai_mat, balik=False)
    return g


def isi_busur(t, bw, bh, gaya, z, mat, kusen=None, y0=0.0, bagi=(2, 3), k=0.05, patri=False):
    """Kaca/daun pada bukaan lengkung, dengan palang bagi."""
    g, n = Geo(), pilih(t, 4, 8, 16)
    p = busur(bw, bh, gaya, n, 0, y0)
    if patri and t:  # kaca patri: mosaik per petak
        U, V = np.linspace(-bw / 2, bw / 2, pilih(t, 0, 3, 5)), np.linspace(y0, y0 + bh, pilih(t, 0, 7, 14))
        for i in range(len(U) - 1):
            for j in range(len(V) - 1):
                c = ((U[i] + U[i + 1]) / 2, (V[j] + V[j + 1]) / 2)
                if sdf([c], p)[0] < 0.02:
                    g.bidang((U[i], V[j], z), (U[i + 1], V[j], z), (U[i + 1], V[j + 1], z), (U[i], V[j + 1], z), f"UM_Patri_{(i * 2 + j * 3 + (i * j) % 3) % 5}")
        g.tambah(np.c_[p, np.full(len(p), z - 0.004)], [tuple(range(len(p)))], "BG_Kaca")
    else:
        g.tambah(np.c_[p, np.full(len(p), z)], [tuple(range(len(p)))], mat)
    if kusen and t:
        for i in range(1, bagi[0]):
            x = -bw / 2 + bw * i / bagi[0]
            y1 = max(q[1] for q in p if abs(q[0] - x) < bw / n + 0.02)
            g.balok((x - k / 2, y0, z), (x + k / 2, y1 - 0.02, z + 0.05), kusen)
        for j in range(1, bagi[1]):
            y = y0 + (bh - bw / 2) * j / (bagi[1] - 0.4)
            if y < y0 + bh - bw * 0.42:
                g.balok((-bw / 2, y - k / 2, z), (bw / 2, y + k / 2, z + 0.045), kusen)
    return g


def kubah(g, t, c, R, mat=("UM_Kubah", "UM_Kubah_Dua", "UM_Kubah_Tiga"), puncak=True, pola=True):
    """Kubah bawang: sederhana polos, semi berlis emas, detail berusuk meridian elegan."""
    p = kurva([(0.84, 0.0), (0.95, 0.14), (1.0, 0.36), (0.97, 0.60), (0.85, 0.86), (0.62, 1.12), (0.36, 1.32), (0.14, 1.50), (0.0, 1.66)], pilih(t, 1, 2, 4)) * R
    p[:, 0] = np.maximum(p[:, 0], 0)
    n, m = pilih(t, 12, 24, 36), len(p) - 1
    a = np.linspace(0, TAU, n, endpoint=False)
    S = np.array([[(r * math.cos(x), r * math.sin(x), z) for r, z in p] for x in a]) + c
    i, j = (x.ravel() for x in np.meshgrid(np.arange(n), np.arange(m), indexing="ij"))
    if pola and t == DETAIL:
        # Panel tegak enamel pirus dengan rusuk emas tipis + sabuk dasar ganda + mahkota atas emas
        band_dasar = (j == 1) | (j == 2)
        band_atas = (j >= m - 7) & (j <= m - 6)
        panel_krem = ((i // 3) % 2 == 1) & (j > 3) & (j < m - 7) & (j % 4 < 2)
        M = np.array(mat, object)[np.where(band_dasar | band_atas, 2, np.where(panel_krem & False, 1, 0))]
    elif pola and t == SEMI:
        M = np.array(mat, object)[np.where(j < 2, 2, 0)]
    else:
        M = np.full(len(i), mat[0], object)
    g.kisi(S, M, tutup_u=True)
    if pola and t == DETAIL and R > 3.0:
        for k_ in range(0, n, 3):
            rib = S[k_, 2:-3].copy()
            d_xy = rib[:, :2] - np.asarray(c[:2], float)
            dl = np.maximum(np.linalg.norm(d_xy, axis=1, keepdims=True), 1e-6)
            rib[:, :2] += (d_xy / dl) * (0.018 * R)
            g.pipa(rib, 0.018 * R, mat[2], 4)
    if puncak:
        z = c[2] + 1.62 * R
        g.silinder((c[0], c[1], z - 0.1 * R), (c[0], c[1], z + 0.42 * R), 0.028 * R, "UM_Emas", pilih(t, 5, 8, 14))
        for h, r in ((0.05, 0.085), (0.17, 0.06), (0.26, 0.045)):
            g.bola((c[0], c[1], z + h * R), r * R, "UM_Emas", pilih(t, 6, 10, 16), pilih(t, 4, 6, 8))
        w = np.linspace(math.radians(120), math.radians(420), pilih(t, 6, 14, 28))
        o = np.c_[np.cos(w), np.sin(w)] * 0.17 * R
        w2 = np.linspace(math.radians(420), math.radians(120), len(w))
        l = np.c_[np.cos(w2) * 0.135, np.sin(w2) * 0.135 + 0.035] * R
        g.gabung(Geo().lempeng(np.vstack([o, l]), -0.012 * R, 0.012 * R, "UM_Emas", "xz"), geser=(c[0], c[1], z + 0.56 * R))


def masjid(t):
    akar = akar_bangunan("Masjid")
    g = Geo()
    zt = 0.9
    g.lempeng(persegi(-17, -20, 17, 17), 0.1, zt, "BG_Keramik", mat_sisi="BG_Batu_Alam")
    for i in range(5):  # tangga depan
        g.balok((-7, -20 - 0.32 * (5 - i), 0.1), (7, -20, 0.1 + 0.16 * (i + 1)), "BG_Keramik")
    # ruang salat utama
    P = persegi(-12, -11, 12, 13)
    H, nb = 9.2, 5
    for i, m in enumerate(muka_semua(g, t, P, zt)):
        w = m.L / nb
        us = rata(nb, m.L)
        if t == SEDERHANA:
            m.dinding([], 0, H, "UM_Marmer")
            m.pasang(isi_busur(t, 2.3, 5.6, "lancip", 0.03, "BG_Kaca"), [(u, 1.2) for u in us])
            continue
        m.pasang(panel_busur(t, w, H, 2.5, 6.0, "lancip", "UM_Marmer", 0.35, 0.9, "UM_Kubah"), [(u, 0) for u in us])
        m.pasang(isi_busur(t, 2.5, 6.0, "lancip", -0.3, "BG_Kaca_Dua", "UM_Emas", 0.9, (4, 6), 0.05), [(u, 0) for u in us])
        m.pasang(Geo().balok((-0.32, 0, 0), (0.32, H, 0.24), "UM_Marmer", 0.02 if t == DETAIL else 0), [(w * j, 0) for j in range(nb + 1)])
        m.balok(-0.3, m.L + 0.3, H - 0.75, H - 0.45, 0, 0.32, "UM_Kubah").balok(-0.45, m.L + 0.45, H - 0.2, H + 0.12, 0, 0.45, "UM_Marmer")
        if t == DETAIL:  # kerawang geometris di atas lengkung
            r = Geo()
            for k in range(8):
                r.kotak((0, 0, 0), (0.9, 0.05, 0.05), "UM_Kubah", R=(0, 0, k * 22.5))
            m.pasang(r, [(w * j, 7.4) for j in range(1, nb)], 0.27)
    g.lempeng(geser_dalam(P, 0.1), zt + H - 0.1, zt + H, "BG_Dak")
    z = zt + H
    for i, m in enumerate(muka_semua(g, t, P, z)):  # gerigi mercon
        k = pilih(t, 8, 16, 24)
        m.balok(0, m.L, 0, 0.55, -0.25, 0, "UM_Marmer")
        m.pasang(Geo().lempeng(A([-0.32, 0], [0.32, 0], [0.32, 0.35], [0, 0.78], [-0.32, 0.35]), -0.22, -0.03, "UM_Marmer"), [(u, 0.5) for u in rata(k, m.L)])
    # tingkat dua dan tambur
    Q = persegi(-7.6, -6.6, 7.6, 8.6)
    for m in muka_semua(g, t, Q, z):
        m.dinding([], 0, 3.0, "UM_Marmer")
        m.pasang(isi_busur(t, 1.1, 1.9, "lancip", 0.02, "BG_Kaca_Dua", "UM_Emas", 0.5, (2, 2)), [(u, 0) for u in rata(5, m.L)])
        m.balok(-0.25, m.L + 0.25, 2.75, 3.1, 0, 0.3, "UM_Marmer")
    g.lempeng(Q, z + 2.95, z + 3.0, "BG_Dak")
    z += 3.0
    n = 12
    a = np.radians(np.arange(n) * 30 + 15)
    T = np.c_[np.cos(a), np.sin(a)] * 6.3 + [0, 1]
    for m in muka_semua(g, t, T, z):
        m.dinding([], 0, 2.4, "UM_Marmer")
        m.pasang(isi_busur(t, 1.3, 1.7, "lancip", 0.02, "BG_Kaca_Lampu", "UM_Emas", 0.3, (2, 2)), [(m.L / 2, 0)])
        m.balok(-0.1, m.L + 0.1, 2.15, 2.5, -0.1, 0.28, "UM_Emas" if t else "UM_Marmer")
    g.lempeng(T, z + 2.35, z + 2.4, "BG_Dak")
    kubah(g, t, (0, 1, z + 2.4), 6.7)
    for sx in (-1, 1):  # kubah kecil di sudut
        for y in (-9.0, 11.0):
            c = (sx * 10.0, y, zt + H)
            g.bubut([(1.55, 0), (1.55, 1.5), (1.72, 1.55), (1.72, 1.8), (0, 1.8)], "UM_Marmer", pilih(t, 8, 12, 24), c)
            kubah(g, t, (c[0], c[1], c[2] + 1.8), 1.6, pola=t == DETAIL)
    # serambi berlengkung
    S = [((-15.6, -18.4), (15.6, -18.4), 7), ((15.6, -18.4), (15.6, 13), 7), ((-15.6, 13), (-15.6, -18.4), 7)]
    hs = 5.6
    for a, b, k in S:
        m = Muka(g, t, a, b, zt)
        w = m.L / k
        m.pasang(panel_busur(t, w, hs, w - 1.0, 4.7, "lancip", "UM_Marmer", 0.5, 0, "UM_Kubah_Tiga" if t else None, 0.06), [(u, 0) for u in rata(k, m.L)])
        m.balok(-0.25, m.L + 0.25, hs - 0.1, hs + 0.35, -0.55, 0.3, "UM_Marmer")
        if t:
            m.pasang(Geo().lempeng(A([-0.25, 0], [0.25, 0], [0.25, 0.25], [0, 0.55], [-0.25, 0.25]), -0.2, 0.0, "UM_Marmer"), [(u, hs + 0.35) for u in rata(pilih(t, 0, 20, 32), m.L)])
    g.lempeng(np.array([(-15.6, -18.4), (15.6, -18.4), (15.6, 13), (12, 13), (12, -11), (-12, -11), (-12, 13), (-15.6, 13)]), zt + hs - 0.15, zt + hs, "BG_Dak")
    f = Muka(g, t, (-12, -11), (12, -11), zt)
    f.pasang(pintu(t, 2.5, 4.2, 0.0, 2, "BG_Kayu_Tua", "UM_Emas"), [(u, 0.0) for u in rata(5, 24)[1:4]], 0.08)
    s = Muka(g, t, (-15.6, -18.4), (15.6, -18.4), zt)
    s.balok(9.6, 21.6, hs + 0.35, hs + 2.1, -0.5, 0.05, "UM_Marmer")
    s.tulis("MASJID AL-HIKMAH", 15.6, hs + 1.22, 0.85, "UM_Hijau_Tua", 0.06, 0.05, 11.0)
    # menara
    cx, cy = -20.0, -15.0
    g.lempeng(persegi(cx - 2.4, cy - 2.4, cx + 2.4, cy + 2.4), 0.1, zt, "BG_Batu_Alam")
    B = persegi(cx - 1.9, cy - 1.9, cx + 1.9, cy + 1.9)
    for i, m in enumerate(muka_semua(g, t, B, zt)):
        m.dinding([], 0, 8.0, "UM_Marmer")
        if t:
            m.pasang(panel_busur(t, 2.6, 7.0, 1.6, 6.2, "lancip", "UM_Marmer", 0.14, 0.3, "UM_Kubah", 0.05), [(m.L / 2, 0.4)], 0.14)
        m.balok(-0.2, m.L + 0.2, 7.7, 8.1, 0, 0.25, "UM_Marmer")
    a = np.radians(np.arange(8) * 45 + 22.5)
    O = lambda r: np.c_[np.cos(a), np.sin(a)] * r + [cx, cy]
    z = zt + 8.0
    def ruas(r, h, z, lb=1):
        for m in muka_semua(g, t, O(r), z):
            m.dinding([], 0, h, "UM_Marmer")
            if t and lb:
                m.pasang(isi_busur(t, m.L * 0.42, 1.8, "lancip", 0.015, "BG_Gelap"), [(m.L / 2, v) for v in np.arange(1.2, h - 1.8, 4.2)])
                m.balok(-0.02, m.L + 0.02, h * 0.5 - 0.12, h * 0.5 + 0.12, 0, 0.08, "UM_Kubah")
    def galeri(r, z):
        for k in range(3):
            g.lempeng(O(r + 0.25 + 0.28 * k), z - 0.75 + 0.25 * k, z - 0.5 + 0.25 * k, "UM_Marmer")
        q = O(r + 0.85)
        pagar(g, t, np.c_[np.vstack([q, q[:1]]), np.full(9, z)], 1.0, "besi", "UM_Marmer", 0.18, 0.03)
    ruas(1.75, 13.0, z)
    z += 13.0
    galeri(1.75, z)
    ruas(1.35, 6.0, z)
    z += 6.0
    galeri(1.35, z)
    for m in muka_semua(g, t, O(1.1), z):  # ruang azan terbuka
        m.pasang(panel_busur(t, m.L, 2.8, m.L * 0.62, 2.3, "lancip", "UM_Marmer", 0.14, 0), [(m.L / 2, 0)])
    g.lempeng(O(1.35), z + 2.8, z + 3.0, "UM_Marmer")
    if t:
        for k in range(4):  # pengeras suara
            d = putar(0, 0, k * 90 + 45) @ A(1, 0, 0)
            g.bubut([(0.05, 0), (0.09, 0.12), (0.24, 0.42), (0.26, 0.44), (0.07, 0.14)], "BG_Logam", pilih(t, 0, 10, 18), A(cx, cy, z + 2.0) + d * 1.0, d)
    kubah(g, t, (cx, cy, z + 3.0), 1.55, pola=t == DETAIL)
    tapak(g, t, persegi(-24, -24, 20, 19), 0.1, "BG_Paving")
    objek("Bangunan", g, akar)


def salib(g, c, h, mat="UM_Batu_Putih", k=0.09):
    x, y, z = c
    g.balok((x - h * k, y - h * k, z), (x + h * k, y + h * k, z + h), mat).balok((x - h * 0.34, y - h * k, z + h * 0.56), (x + h * 0.34, y + h * k, z + h * (0.56 + 2 * k)), mat)


def gereja(t):
    akar = akar_bangunan("Gereja")
    g = Geo()
    zt, H, W, L = 0.6, 8.0, 6.2, 27.0
    sr = ("UM_Sirap", "UM_Sirap_B", "UM_Sirap_C")
    g.lempeng(persegi(-W - 3.8, -3.8, W + 3.8, L + 3), 0.1, zt, "BG_Ubin", mat_sisi="UM_Batu_Putih")
    for i in range(3):
        g.balok((-4, -3.8 - 0.35 * (3 - i), 0.1), (4, -3.8, 0.1 + 0.166 * (i + 1)), "UM_Batu_Putih")
    # nave
    nb = 6
    for a, b in (((W, 0), (W, L)), ((-W, L), (-W, 0))):
        m = Muka(g, t, a, b, zt)
        w = m.L / nb
        us = rata(nb, m.L)
        if t == SEDERHANA:
            m.dinding([], 0, H, "UM_Bata")
            m.pasang(isi_busur(t, 1.6, 4.8, "lancip", 0.03, "BG_Kaca"), [(u, 1.8) for u in us])
        else:
            m.pasang(panel_busur(t, w, H, 1.7, 4.9, "lancip", "UM_Bata", 0.3, 1.7, "UM_Batu_Putih", 0.07), [(u, 0) for u in us])
            m.pasang(isi_busur(t, 1.7, 4.9, "lancip", -0.22, "BG_Kaca", "BG_Kusen_Gelap", 1.7, (2, 5), 0.05, patri=True), [(u, 0) for u in us])
            m.balok(0, m.L, 0, 0.7, 0, 0.12, "UM_Batu_Putih").balok(0, m.L, H - 0.35, H, 0, 0.22, "UM_Batu_Putih")
        # penopang (buttress) bertingkat
        q = Geo().balok((-0.35, 0, 0), (0.35, 4.4, 1.25), "UM_Bata").balok((-0.35, 4.4, 0), (0.35, 6.8, 0.75), "UM_Bata")
        if t:
            for y, z0, z1 in ((4.4, 1.32, 0.7), (6.8, 0.82, 0.0)):
                q.tambah([(-0.4, y, z0), (0.4, y, z0), (0.4, y + (z0 - z1) * 0.9, z1), (-0.4, y + (z0 - z1) * 0.9, z1)], [(0, 1, 2, 3)], "UM_Batu_Putih")
                for s in (-1, 1):
                    q.tambah([(s * 0.4, y, z0), (s * 0.4, y, z1), (s * 0.4, y + (z0 - z1) * 0.9, z1)], [(0, 1, 2) if s > 0 else (2, 1, 0)], "UM_Batu_Putih")
        m.pasang(q, [(w * j, 0) for j in range(nb + 1)])
    zr = pelana(g, t, -W, 0, W, L, zt + H, 50, 0.55, 0.0, sr, None, "y", lebar=0.3, rinci=False)
    # muka depan dan belakang: gevel
    s = math.tan(math.radians(50))
    for y, sg in ((0.0, -1), (L, 1)):
        gv = A([-W, zt], [W, zt], [W, zt + H], [0, zt + H + W * s + 0.5], [-W, zt + H])
        n = pilih(t, 8, 14, 28)
        a = np.linspace(0, TAU, n, endpoint=False)
        mawar = np.c_[1.75 * np.cos(a), zt + 9.6 + 1.75 * np.sin(a)]
        pt = busur(2.4, 4.4, "lancip", pilih(t, 4, 8, 16), 0, zt + 0.001)
        g.lempeng(gv, y + sg * 0.25, y - sg * 0.2, "UM_Bata", "xz", lubang=[mawar, pt] if sg < 0 else [mawar])
        yk = y + sg * 0.02
        for k in range(n):  # jendela mawar
            j = (k + 1) % n
            for r0, r1, w in ((0.0, 0.62, k // 2), (0.62, 1.28, k), (1.28, 1.78, k + 2)):
                q = [(r0 * math.cos(a[k]), yk, zt + 9.6 + r0 * math.sin(a[k])), (r1 * math.cos(a[k]), yk, zt + 9.6 + r1 * math.sin(a[k])), (r1 * math.cos(a[j]), yk, zt + 9.6 + r1 * math.sin(a[j])), (r0 * math.cos(a[j]), yk, zt + 9.6 + r0 * math.sin(a[j]))]
                g.tambah(q, [(0, 1, 2, 3) if sg < 0 else (3, 2, 1, 0)], f"UM_Patri_{w % 5}")
        if t:
            for r, d in ((1.86, 0.13), (1.28, 0.05), (0.62, 0.05)):
                g.pipa(np.c_[r * np.cos(a), np.full(n, y + sg * 0.22 if r > 1.5 else yk + sg * 0.03), zt + 9.6 + r * np.sin(a)], d, "UM_Batu_Putih", pilih(t, 0, 5, 8), tutup=True)
            for k in range(8):
                w = TAU * k / 8
                g.batang((0.6 * math.cos(w), yk + sg * 0.03, zt + 9.6 + 0.6 * math.sin(w)), (1.75 * math.cos(w), yk + sg * 0.03, zt + 9.6 + 1.75 * math.sin(w)), 0.09, 0.09, "UM_Batu_Putih", atas=(0, 1, 0))
        for sx in (-1, 1):  # lis batu di miringan gevel
            g.batang((sx * (W + 0.5), y + sg * 0.02, zt + H - 0.35), (0, y + sg * 0.02, zt + H + W * s + 0.55), 0.62, 0.32, "UM_Batu_Putih", atas=(0, 1, 0)) if t else None
        salib(g, (0, y, zt + H + W * s + 0.6), 1.7)
    # pintu utama
    m = Muka(g, t, (-1.2, 0.0), (1.2, 0.0), zt)
    m.pasang(isi_busur(t, 2.4, 4.4, "lancip", 0.0, "BG_Kayu_Tua", "UM_Emas", 0, (2, 4), 0.05), [(1.2, 0)], 0.03)
    if t:
        for k in range(3):
            r = 0.18 * k
            p = busur(2.4 + 2 * r + 0.18, 4.4 + r + 0.09, "lancip", pilih(t, 0, 8, 16), 0, zt)
            p = np.vstack([p[1:], p[:1]])
            g.pipa(np.c_[p[:, 0], np.full(len(p), -0.30 - 0.09 * k), p[:, 1]], 0.10, "UM_Batu_Putih", pilih(t, 0, 5, 8))
    # menara lonceng di sisi kiri depan
    cx, cy, w = -W - 1.4, 1.2, 2.5
    P = persegi(cx - w, cy - w, cx + w, cy + w)
    for i, m in enumerate(muka_semua(g, t, P, zt)):
        m.dinding([], 0, 15.0, "UM_Bata")
        if t:
            for u in (0.0, m.L):
                m.balok(u - 0.42, u + 0.42, 0, 15.0, -0.42, 0.28, "UM_Bata").balok(u - 0.5, u + 0.5, 0, 0.9, -0.5, 0.36, "UM_Batu_Putih")
            for v in (5.2, 10.2, 14.7):
                m.balok(-0.5, m.L + 0.5, v, v + 0.32, 0, 0.36, "UM_Batu_Putih")
        m.pasang(isi_busur(t, 1.0, 3.0, "lancip", 0.02, "BG_Kaca", "BG_Kusen_Gelap", 0, (1, 3)), [(m.L / 2, 1.4), (m.L / 2, 6.4)])
        if i in (0, 3) and t:
            m.pasang(Geo().silinder((0, 0, 0), (0, 0, 0.1), 0.95, "UM_Batu_Putih", pilih(t, 0, 16, 32)).silinder((0, 0, 0.1), (0, 0, 0.12), 0.8, "BG_Putih", pilih(t, 0, 16, 32)).balok((-0.03, 0, 0.12), (0.03, 0.6, 0.15), "BG_Kusen_Gelap").kotak((0.2, 0.12, 0.14), (0.45, 0.05, 0.03), "BG_Kusen_Gelap", R=(0, 0, 30)), [(m.L / 2, 12.4)])
    z = zt + 15.0
    for m in muka_semua(g, t, P, z):  # ruang lonceng
        m.pasang(panel_busur(t, m.L, 5.0, 1.7, 3.8, "lancip", "UM_Bata", 0.35, 0.5, "UM_Batu_Putih"), [(m.L / 2, 0)])
        if t:
            m.pasang(Geo().kotak((0, 0, 0), (1.7, 0.05, 0.3), "BG_Kayu_Tua", R=(35, 0, 0)), [(m.L / 2, v) for v in np.arange(0.8, 3.3, pilih(t, 9, 0.5, 0.28))], -0.25)
        m.balok(-0.35, m.L + 0.35, 4.75, 5.15, 0, 0.4, "UM_Batu_Putih")
    z += 5.0
    e = w + 0.35
    p = [np.array([cx + sx * e, cy + sy * e, z + 0.1]) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    pc = np.array([cx, cy, z + 9.5])
    for i in range(4):
        atap_bidang(g, t, [p[i], p[(i + 1) % 4], pc], sr, rinci=False, benih=i)
    for q in p:
        g.bubut([(0.34, 0), (0.34, 1.3), (0.42, 1.35), (0.0, 3.0)], "UM_Batu_Putih", 8, q + [np.sign(cx - q[0]) * 0.3, np.sign(cy - q[1]) * 0.3, -0.1])
    salib(g, (cx, cy, z + 9.2), 2.2, "UM_Emas", 0.05)
    # altar belakang (apsis) dan lonceng
    n = pilih(t, 6, 10, 16)
    a = np.linspace(0, math.pi, n + 1)
    ap = np.c_[4.0 * np.cos(a), L + 4.0 * np.sin(a)]
    g.lempeng(ap, zt, zt + 6.4, "UM_Bata")
    q = np.c_[4.4 * np.cos(a), L + 4.4 * np.sin(a), np.full(n + 1, zt + 6.4)]
    g.tambah(np.vstack([q, [(0, L, zt + 9.8)]]), [(i, i + 1, n + 1) for i in range(n)], "UM_Sirap")
    tapak(g, t, persegi(-14, -7, 12, L + 6.5), 0.1, "BG_Paving")
    objek("Bangunan", g, akar)
    l = Geo().bubut([(0.62, 0), (0.60, 0.06), (0.46, 0.3), (0.38, 0.7), (0.25, 0.88), (0, 0.93)], "UM_Emas", pilih(t, 8, 14, 28)).bola((0, 0, 0.02), 0.11, "BG_Kusen_Gelap", 10, 6).silinder((0, 0, 0.93), (0, 0, 1.15), 0.06, "UM_Emas", 8)
    l.ubah(geser=(0, 0, -1.15))
    objek("Balok_Lonceng", Geo().balok((cx - w - 0.1, cy - 0.10, zt + 18.88), (cx + w + 0.1, cy + 0.10, zt + 19.10), "BG_Kayu_Tua"), akar)
    objek("Lonceng", l, akar, (cx, cy, zt + 15.0 + 3.9), gerak="ayun", sumbu="y", maks=28.0, fungsi="lonceng")


def sekolah(t):
    akar = akar_bangunan("Sekolah")
    g = Geo()
    x0, x1, y0, y1, zt, L = -24, 24, 0, 9.2, 0.55, 3.6
    P = persegi(x0, y0, x1, y1)
    nk = 6
    w = (x1 - x0) / nk
    g.lempeng(persegi(x0 - 0.6, y0 - 0.6, x1 + 0.6, y1 + 0.6), 0.1, zt, "BG_Keramik", mat_sisi="BG_Beton")
    ys = y0 + 2.3  # dinding kelas mundur, selasar di depan
    m = Muka(g, t, (x0, ys), (x1, ys), zt)
    for f in range(2):
        v = L * f
        pt = [w * k + 1.2 for k in range(nk)]
        jd = [w * k + u for k in range(nk) for u in (3.7, 6.1)]
        m.dinding([(u - 0.55, u + 0.55, v + 0.001, v + 2.35) for u in pt] + [(u - 1.0, u + 1.0, v + 1.0, v + 2.5) for u in jd], v, v + L, "BG_Dinding", 0.15)
        m.pasang(pintu(t, 1.1, 2.35, 0.1, 1, "UM_Hijau", "BG_Kusen", panel=2), [(u, v) for u in pt])
        m.acak(var_jendela(t, 2.0, 1.5, bagi=(4, 2), kusen="UM_Hijau_Tua", atas=0.45), [(u, v + 1.0) for u in jd], f + 1)
        m.balok(0, m.L, v, v + 0.9, 0, 0.02, "UM_Hijau")
        if t:
            for k in range(nk):
                m.balok(w * k + 1.95, w * k + 2.5, v + 1.9, v + 2.25, 0, 0.03, "BG_Putih").tulis(("KELAS " + "123456"[k]) if f == 0 else ("LAB", "UKS", "PERPUS", "MUSIK", "SENI", "GURU")[k], w * k + 2.22, v + 2.08, 0.12, "UM_Hijau_Tua", 0.01, 0.03, 0.5)
    g.balok((x0, y0, zt + L - 0.18), (x1, ys, zt + L), "BG_Beton")
    for k in range(nk + 1):
        for u in ((0, 0.5) if k < nk else (0,)):
            x = min(max(x0 + w * (k + u), x0 + 0.18), x1 - 0.18)
            g.balok((x - 0.17, y0, zt), (x + 0.17, y0 + 0.34, zt + 2 * L), "BG_Dinding", 0.01 if t == DETAIL else 0)
            if t:
                g.balok((x - 0.19, y0 - 0.02, zt), (x + 0.19, y0 + 0.36, zt + 0.9), "UM_Hijau")
    pagar(g, t, [(x0, y0 + 0.1, zt + L), (x1, y0 + 0.1, zt + L)], 1.0, "besi", "UM_Hijau_Tua", 0.13, 0.016)
    M = muka_semua(g, t, P, zt)
    fasad(M[2], t, 0, L, 2, 12, 2.0, 1.4, 1.1, "BG_Dinding", var_jendela(t, 2.0, 1.4, bagi=(4, 1), kusen="UM_Hijau_Tua"), 0.6, benih=5)
    for i in (1, 3):
        a = Muka(g, t, *(((x1, ys), (x1, y1)) if i == 1 else ((x0, y1), (x0, ys))), zt)
        a.dinding([], 0, 2 * L, "BG_Dinding").balok(0, a.L, 0, 0.9, 0, 0.02, "UM_Hijau")
        if t:
            a.tulis("RAJIN PANGKAL PANDAI", a.L / 2, 5.4, 0.42, "UM_Hijau_Tua", 0.03, 0, 6.2)
    g.lempeng(P, zt + 2 * L - 0.12, zt + 2 * L, "BG_Dinding")
    limas(g, t, x0, y0, x1, y1, zt + 2 * L, 33, 1.0)
    # tangga luar di sisi kanan
    tangga(g, (x1 + 0.8, y0 + 8.4, zt), (0, -1), 1.5, 10, "BG_Beton", 0.18, 0.28) if False else None
    e = tangga(g, (x1 + 5.2, y0 + 1.0, 0.1), (-1, 0), 1.6, 22, "BG_Beton", (zt + L - 0.1) / 22, 0.235)
    pagar(g, t, [(x1 + 5.2, y0 + 0.25, 0.1), (x1 + 0.05, y0 + 0.25, zt + L)], 1.0, "besi", "UM_Hijau_Tua", 0.16, 0.016)
    # lapangan, tiang bendera, ring basket, papan nama, pagar
    yl = -21.0
    g.bidang((-18, yl + 2.5, 0.112), (8, yl + 2.5, 0.112), (8, -4.5, 0.112), (-18, -4.5, 0.112), "UM_Lantai_Lapangan", None)
    if t:
        gr = lambda a, b, c, d: g.bidang((a, b, 0.118), (c, b, 0.118), (c, d, 0.118), (a, d, 0.118), "BG_Putih", None)
        for a, b, c, d in ((-17.5, yl + 3, -17.42, -5), (7.42, yl + 3, 7.5, -5), (-17.5, yl + 3, 7.5, yl + 3.08), (-17.5, -5.08, 7.5, -5), (-5.04, yl + 3, -4.96, -5)):
            gr(a, b, c, d)
        n = pilih(t, 0, 20, 40)
        a = np.linspace(0, TAU, n, endpoint=False)
        for c, r in (((-5.0, -11.5), 1.8),):
            o, i_ = np.c_[c[0] + (r + 0.04) * np.cos(a), c[1] + (r + 0.04) * np.sin(a)], np.c_[c[0] + (r - 0.04) * np.cos(a), c[1] + (r - 0.04) * np.sin(a)]
            k = np.arange(n)
            g.tambah(np.vstack([np.c_[o, np.full(n, 0.118)], np.c_[i_, np.full(n, 0.118)]]), np.stack([k, (k + 1) % n, (k + 1) % n + n, k + n], 1), "BG_Putih")
    for x, s in ((-18.4, 1), (8.4, -1)):  # ring basket
        g.silinder((x, -11.5, 0.1), (x, -11.5, 3.2), 0.08, "BG_Logam_Gelap", pilih(t, 5, 8, 14)).batang((x, -11.5, 3.1), (x + s * 1.1, -11.5, 3.4), 0.08, 0.08, "BG_Logam_Gelap").balok((x + s * 1.1 - 0.03, -12.4, 2.9), (x + s * 1.1 + 0.03, -10.6, 3.95), "BG_Putih")
        a = np.linspace(0, TAU, pilih(t, 6, 12, 20), endpoint=False)
        g.pipa(np.c_[x + s * 1.38 + 0.225 * np.cos(a), -11.5 + 0.225 * np.sin(a), np.full(len(a), 3.05)], 0.012, "NG_Jingga", 5, tutup=True)
    f = Muka(g, t, (11, -19.6), (21, -19.6), 0.1)
    f.balok(0, 10, 0, 0.6, -0.5, 0, "BG_Batu_Alam").balok(0.4, 9.6, 0.6, 2.6, -0.4, -0.1, "UM_Hijau", 0.04 if t else 0)
    f.tulis("SD NEGERI 1 KOTA", 5, 1.85, 0.62, "BG_Putih", 0.05, -0.1, 8.6)
    if t:
        f.tulis("SEKOLAH ADIWIYATA", 5, 1.05, 0.34, "UM_Emas", 0.03, -0.1, 7.5)
    for a, b in ((-25.5, 9.0), (15.0 + 7.5, 25.5)):  # pagar tembok rendah dan besi
        g.balok((a, yl - 0.1, 0.1), (b, yl + 0.1, 0.6), "BG_Dinding")
        pagar(g, t, [(a, yl, 0.6), (b, yl, 0.6)], 1.1, "besi", "UM_Hijau_Tua", 0.16, 0.014)
        for x in np.linspace(a, b, max(2, int((b - a) / 4) + 1)):
            g.balok((x - 0.18, yl - 0.18, 0.1), (x + 0.18, yl + 0.18, 1.95), "BG_Dinding").balok((x - 0.24, yl - 0.24, 1.95), (x + 0.24, yl + 0.24, 2.05), "UM_Hijau")
    if t:
        for i, x in enumerate(np.linspace(-22, 22, 12)):
            semak(g, t, (x, -1.3, 0.08), 0.55, ("BG_Daun", "BG_Daun_Dua")[i % 2], i)
    tapak(g, t, persegi(-26, -22, 31, 11.5), 0.1, "BG_Paving")
    objek("Bangunan", g, akar)
    bendera(akar, t, (13.0, -11.5, 0.1), 8.5, 1.8)
    q = Geo()  # gerbang geser
    for z in (0.12, 1.75):
        q.balok((-3.1, -0.03, z), (3.1, 0.03, z + 0.07), "UM_Hijau_Tua")
    for x in np.linspace(-3.07, 3.07, pilih(t, 6, 16, 34)):
        q.balok((x - 0.02, -0.02, 0.12), (x + 0.02, 0.02, 1.8), "UM_Hijau_Tua")
    objek("Gerbang", q, akar, (12.3, yl + 0.35, 0.1), gerak="geser", sumbu="x", maks=6.2, fungsi="gerbang") if False else objek("Gerbang", q, akar, (15.75, yl + 0.35, 0.1), gerak="geser", sumbu="x", maks=6.0, fungsi="gerbang")


def rumah_sakit(t):
    akar = akar_bangunan("Rumah_Sakit", lantai=8, tinggi_lantai=3.8)
    g = Geo()
    L, z0, n = 3.8, 8.6, 6
    x0, x1, y0, y1 = -23, 23, -7, 9
    Z = z0 + n * L
    P = persegi(x0, y0, x1, y1)
    for i, m in enumerate(muka_semua(g, t, P, z0)):
        if i in (0, 2):
            for a, b in ((0, 18.5), (27.5, m.L)):
                k = round((b - a) / 3.1)
                us = a + rata(k, b - a, 0.4)
                fasad(m, t, 0, L, n, k, 2.4, 1.7, 1.0, "BG_Dinding", var_jendela(t, 2.4, 1.7, bagi=(2, 1), kusen="BG_Kusen"), us=us, benih=i + int(a)) if False else None
                lb = [(u - 1.2, u + 1.2, L * f + 1.0, L * f + 2.7) for f in range(n) for u in us]
                m.dinding(lb, 0, n * L, "BG_Dinding", 0.18, u0=a, u1=b)
                m.acak(var_jendela(t, 2.4, 1.7, bagi=(2, 1), kusen="BG_Kusen_Gelap", mat_ambang="BG_Dinding"), [(u, L * f + 1.0) for f in range(n) for u in us], i + int(a))
                if t:
                    m.pasang(Geo().balok((a + 0.1, 2.75, 0), (b - 0.1, 2.85, 0.75), "UM_Hijau"), [(0, L * f) for f in range(n)])
                    m.pasang(Geo().balok((a, -0.08, 0), (b, 0.10, 0.10), "BG_Dinding"), [(0, L * f) for f in range(1, n + 1)])
            q = Muka(g, t, m.titik(18.5, 0, 1.0)[:2], m.titik(27.5, 0, 1.0)[:2], z0)
            tirai_kaca(q, t, 0, n, L, 1.5, 0.9, benih=i, kaca=("BG_Kaca_Hijau", "BG_Kaca_A"))
            m.balok(18.2, 18.5, 0, n * L + 2.6, 0, 1.15, "UM_Hijau").balok(27.5, 27.8, 0, n * L + 2.6, 0, 1.15, "UM_Hijau")
            if i == 0:  # palang hijau dan nama
                m.balok(18.5, 27.5, n * L, n * L + 2.6, -0.4, 1.1, "BG_Dinding")
                for a, b, c, d in ((22.55, 23.45, 0.35, 2.25), (22.05, 23.95, 0.85, 1.75)):
                    m.balok(a, b, n * L + c, n * L + d, 1.1, 1.28, "UM_Hijau")
        else:
            fasad(m, t, 0, L, n, 2, 1.6, 1.7, 1.0, "BG_Dinding_Dua", var_jendela(t, 1.6, 1.7, kusen="BG_Kusen_Gelap"), 3.0, benih=9 + i)
    g.lempeng(P, Z - 0.1, Z, "BG_Dak")
    parapet(g, P, Z, 1.1, "BG_Dinding", 0.25, 0.06, t=t)
    # helipad di atas kaki rangka
    hx, hy, hz = -12.5, 1.0, Z + 3.2
    s = pilih(t, 12, 24, 48)
    g.silinder((hx, hy, hz), (hx, hy, hz + 0.35), 8.4, "BG_Beton_Gelap", s)
    for r0, r1, m in ((7.3, 7.7, "BG_Kuning"), (4.3, 4.6, "BG_Putih")):
        a = np.linspace(0, TAU, s, endpoint=False)
        k = np.arange(s)
        g.tambah(np.vstack([np.c_[hx + r1 * np.cos(a), hy + r1 * np.sin(a), np.full(s, hz + 0.365)], np.c_[hx + r0 * np.cos(a), hy + r0 * np.sin(a), np.full(s, hz + 0.365)]]), np.stack([k, (k + 1) % s, (k + 1) % s + s, k + s], 1), m)
    for a, b, c, d in ((-1.6, -2.4, -0.9, 2.4), (0.9, -2.4, 1.6, 2.4), (-0.9, -0.35, 0.9, 0.35)):
        g.bidang((hx + a, hy + b, hz + 0.366), (hx + c, hy + b, hz + 0.366), (hx + c, hy + d, hz + 0.366), (hx + a, hy + d, hz + 0.366), "BG_Putih", None)
    for a in range(8):
        w = TAU * a / 8 + 0.4
        g.batang((hx + 5.8 * math.cos(w), hy + 5.8 * math.sin(w), Z), (hx + 7.4 * math.cos(w), hy + 7.4 * math.sin(w), hz), 0.22, 0.22, "BG_Logam_Gelap")
    if t:
        q = np.linspace(0, TAU, 25)
        S = np.array([np.c_[hx + r * np.cos(q), hy + r * np.sin(q), np.full(25, z)] for r, z in ((8.4, hz + 0.2), (9.6, hz + 0.45))])
        g.kisi(S, "BG_Logam", balik=False).kisi(S - [0, 0, 0.03], "BG_Logam", balik=True)
        for w in q[:-1:2]:
            g.bola((hx + 8.2 * math.cos(w), hy + 8.2 * math.sin(w), hz + 0.4), 0.09, "UM_Hijau", 8, 5)
    ruang_mesin(g, t, 3.5, 0, 13, 7, Z, 3.6, "BG_Dinding")
    if t:
        for x in (16, 19.5):
            kotak_atap(g, t, (x, 3, Z), (2.8, 3.6, 2.0))
    # podium dan IGD
    PD = persegi(-29, -15, 29, 13)
    for i, m in enumerate(muka_semua(g, t, PD, 0)):
        k = round(m.L / 4.8)
        us, w = rata(k, m.L), m.L / k - 0.9
        m.dinding([(u - w / 2, u + w / 2, 0.3, 3.4) for u in us] + [(u - w / 2, u + w / 2, 5.0, 7.2) for u in us], 0, z0, "BG_Dinding", 0.25)
        sat = lambda h: [(3, jendela(t, w, h, 0.2, (3, 1), "BG_Kusen_Gelap", "BG_Kaca_Dua", 0.06, 0)), (1, jendela(t, w, h, 0.2, (3, 1), "BG_Kusen_Gelap", "BG_Kaca", 0.06, 0, 0.3))]
        m.acak(sat(3.1), [(u, 0.3) for u in us], i).acak(sat(2.2), [(u, 5.0) for u in us], i + 4)
        m.balok(-0.15, m.L + 0.15, 3.9, 4.6, 0, 0.18, "UM_Hijau")
    g.lempeng(PD, z0 - 0.1, z0, "BG_Dak")
    parapet(g, PD, z0, 1.0, "BG_Dinding", 0.25, 0.06, t=t)
    f = Muka(g, t, (-29, -15), (29, -15))
    f.tulis("RUMAH SAKIT KOTA SEHAT", 29, z0 + 0.35, 1.05, "UM_Hijau", 0.12, 0.05, 22)
    # kanopi IGD (kanan) dan lobi utama (tengah)
    for u, w, d, c, nm in ((29, 12, 7.0, "UM_Hijau", None), (49.5, 9, 6.5, "BG_Merah", "IGD")):
        f.balok(u - w / 2, u + w / 2, 3.9, 4.75, 0, d, c, 0.06 if t else 0)
        for s_ in (-1, 1):
            f.balok(u + s_ * (w / 2 - 0.5) - 0.2, u + s_ * (w / 2 - 0.5) + 0.2, 0.1, 3.9, d - 1.0, d - 0.6, "BG_Kusen")
        if nm:
            f.tulis(nm, u, 5.3, 1.0, "BG_Merah", 0.15, d - 0.4).tulis("24 JAM", u, 4.33, 0.42, "BG_Putih", 0.04, d)
        elif t:
            f.tulis("LOBI UTAMA", u, 4.33, 0.45, "BG_Putih", 0.04, d)
    f.pasang(pintu(t, 2.8, 2.9, 0.0, 2, "BG_Kusen_Gelap", "BG_Kusen_Gelap", "BG_Kaca_Dua"), [(27.2, 0.3), (30.8, 0.3), (49.5, 0.3)], 0.1)
    g.lempeng(persegi(14, -24, 26.5, -15), 0.1, 0.14, "UM_Hijau_Tua" if False else "BG_Aspal")
    if t:
        for x in (15.4, 25.2):
            g.balok((x - 0.08, -23.8, 0.14), (x + 0.08, -15.2, 0.146), "BG_Merah")
        for i, x in enumerate((-24, -19, -14, -9)):
            g.balok((x - 1.8, -17.6, 0.1), (x + 1.8, -16.2, 0.6), "BG_Beton", 0.04)
            for d in (-1.2, 0, 1.2):
                semak(g, t, (x + d, -16.9, 0.55), 0.62, ("BG_Daun", "BG_Daun_Dua")[i % 2], int(i * 3 + d * 2) + 9)
    tapak(g, t, persegi(-32, -25, 32, 15), 0.1, "BG_Ubin")
    objek("Gedung", g, akar)


def gedung_kolonial(t):
    akar = akar_bangunan("Gedung_Kolonial")
    g = Geo()
    zt, h1, h2 = 0.7, 5.0, 4.4
    x0, x1, y0, y1 = -19, 19, -6.5, 8.0
    mt = ("BG_Genteng", "BG_Genteng_B", "BG_Genteng_C")
    g.lempeng(persegi(x0 - 0.8, y0 - 3.4, x1 + 0.8, y1 + 0.8), 0.1, zt, "BG_Keramik", mat_sisi="BG_Batu_Alam")
    for i in range(4):
        g.balok((-4.4, y0 - 3.4 - 0.33 * (4 - i), 0.1), (4.4, y0 - 3.4, 0.1 + 0.15 * (i + 1)), "UM_Batu_Putih")
    def jendela_krepyak(w, h):
        """Jendela tinggi berdaun krepyak hijau terbuka."""
        j = jendela(t, w, h, 0.18, (2, 2), "BG_Kusen", "BG_Kaca", 0.06, 0.08, atas=0.65)
        if t:
            for s in (-1, 1):
                d = Geo()
                l = w * 0.48
                bingkai(d, 0, 0, l, h - 0.1, 0.07, 0.04, 0.04, "UM_Hijau_Tua")
                for y in np.arange(0.12, h - 0.2, pilih(t, 9, 0.22, 0.09)):
                    d.balok((0.06, y, 0.0), (l - 0.06, y + pilih(t, 0, 0.16, 0.06), 0.03), "UM_Hijau")
                d.ubah(putar(0, -14, 0))
                if s < 0:
                    d = d.pantul(0)
                j.gabung(d, geser=(s * w / 2, 0.05, 0.03))
        return j
    P = persegi(x0, y0, x1, y1)
    M = muka_semua(g, t, P, zt)
    for i, m in enumerate(M):
        k = 11 if i in (0, 2) else 4
        us = rata(k, m.L, 0.3)
        for f, (v, h, jh, amb) in enumerate(((0, h1, 2.9, 0.8), (h1, h2, 2.4, 0.9))):
            lw = [u for u in us if not (i == 0 and abs(u - m.L / 2) < 3.9)]
            m.dinding([(u - 0.7, u + 0.7, v + amb, v + amb + jh) for u in lw], v, v + h, "UM_Pudar", 0.22)
            m.pasang(jendela_krepyak(1.4, jh), [(u, v + amb) for u in lw])
        if t:
            m.balok(-0.12, m.L + 0.12, 0, 0.6, 0, 0.12, "UM_Batu_Putih").balok(-0.2, m.L + 0.2, h1 - 0.2, h1 + 0.1, 0, 0.2, "UM_Batu_Putih").balok(-0.35, m.L + 0.35, h1 + h2 - 0.35, h1 + h2, 0, 0.35, "UM_Batu_Putih")
    M[0].pasang(pintu(t, 1.5, 3.4, 0.0, 2, "UM_Hijau_Tua", "UM_Batu_Putih"), [(u, 0) for u in (16.1, 19.0, 21.9)], 0.10)
    # serambi lengkung di depan (dua lantai: bawah lengkung, atas bertiang)
    ys = y0 - 2.9
    for a, b, k in (((x0, ys), (-4.4, ys), 4), ((4.4, ys), (x1, ys), 4)):
        m = Muka(g, t, a, b, zt)
        w = m.L / k
        m.pasang(panel_busur(t, w, h1 - 0.3, w - 0.95, 3.9, "bulat", "UM_Pudar", 0.45, 0, "UM_Batu_Putih", 0.05), [(u, 0) for u in rata(k, m.L)])
        m.balok(-0.1, m.L + 0.1, h1 - 0.35, h1, -0.6, 0.15, "UM_Batu_Putih")
        # langkan balkon
        for u in np.linspace(0.2, m.L - 0.2, k + 1):
            m.balok(u - 0.2, u + 0.2, h1, h1 + 1.0, -0.45, -0.05, "UM_Batu_Putih")
        m.balok(0, m.L, h1 + 0.85, h1 + 1.0, -0.42, -0.08, "UM_Batu_Putih").balok(0, m.L, h1, h1 + 0.12, -0.42, -0.08, "UM_Batu_Putih")
        q = Geo().bubut([(0.09, 0), (0.09, 0.05), (0.05, 0.12), (0.10, 0.30), (0.06, 0.50), (0.09, 0.68), (0.09, 0.73)], "UM_Batu_Putih", pilih(t, 4, 6, 12), sumbu=(0, 1, 0), pusat=(0, 0, 0))
        m.pasang(q, [(u, h1 + 0.12) for u in np.arange(0.5, m.L - 0.3, pilih(t, 1.2, 0.5, 0.32))], -0.25)
    g.balok((x0, ys, zt + h1 - 0.18), (x1, y0, zt + h1 - 0.02), "BG_Keramik")
    for x in (x0, x1):
        s = 1 if x > 0 else -1
        m = Muka(g, t, *(((x, ys), (x, y0)) if s > 0 else ((x, y0), (x, ys))), zt)
        m.pasang(panel_busur(t, m.L, h1 - 0.3, m.L - 1.0, 3.7, "bulat", "UM_Pudar", 0.45, 0), [(m.L / 2, 0)])
        m.balok(0, m.L, h1, h1 + 1.0, -0.4, -0.1, "UM_Batu_Putih")
    # paviliun tengah: tiga lengkung tinggi, pilaster, gevel berjam
    yp = y0 - 3.4
    m = Muka(g, t, (-4.4, yp), (4.4, yp), zt)
    hp = h1 + h2 + 0.6
    if t:
        m.pasang(panel_busur(t, 8.8 / 3, h1, 1.95, 4.1, "bulat", "UM_Pudar", 0.45, 0, "UM_Batu_Putih", 0.05), [(u, 0) for u in rata(3, 8.8)])
        m.dinding([(u - 0.75, u + 0.75, h1 + 0.7, h1 + 3.5) for u in rata(3, 8.8)], h1, hp, "UM_Pudar", 0.25)
    else:
        m.dinding([], 0, hp, "UM_Pudar")
        m.pasang(isi_busur(t, 1.9, 4.0, "bulat", 0.03, "BG_Gelap"), [(u, 0) for u in rata(3, 8.8)])
    m.pasang(jendela(t, 1.5, 2.8, 0.2, (2, 3), "BG_Kusen", "BG_Kaca", 0.06, 0.08), [(u, h1 + 0.7) for u in rata(3, 8.8)])
    for u in (0.0, 8.8 / 3, 17.6 / 3, 8.8):
        m.balok(u - 0.28, u + 0.28, 0, hp, 0, 0.2, "UM_Batu_Putih", 0.02 if t == DETAIL else 0)
        if t:
            m.balok(u - 0.36, u + 0.36, hp - 0.4, hp, 0, 0.3, "UM_Batu_Putih").balok(u - 0.36, u + 0.36, 0, 0.7, 0, 0.3, "UM_Batu_Putih")
    m.balok(-0.4, 9.2, h1 - 0.12, h1 + 0.16, 0, 0.3, "UM_Batu_Putih").balok(-0.5, 9.3, hp, hp + 0.35, -0.3, 0.45, "UM_Batu_Putih")
    for x, s in ((-4.4, -1), (4.4, 1)):
        q = Muka(g, t, *(((x, yp), (x, y0 + 1)) if s > 0 else ((x, y0 + 1), (x, yp))), zt)
        q.dinding([], 0, hp, "UM_Pudar")
    zg = zt + hp + 0.35
    gv = A([-4.9, zg], [4.9, zg], [3.5, zg + 0.9], [2.9, zg + 2.2], [1.6, zg + 3.0], [0.9, zg + 3.9], [-0.9, zg + 3.9], [-1.6, zg + 3.0], [-2.9, zg + 2.2], [-3.5, zg + 0.9])
    g.lempeng(gv, yp + 0.05, yp + 0.55, "UM_Pudar", "xz")
    if t:
        g.sapu([(-0.13, -0.32), (0.13, -0.32), (0.13, 0.32), (-0.13, 0.32)], np.c_[gv[1:, 0], np.full(9, yp + 0.3), gv[1:, 1]], "UM_Batu_Putih", atas=(0, 1, 0))
        k = pilih(t, 0, 16, 32)
        m.pasang(Geo().silinder((0, 0, 0), (0, 0, 0.09), 1.02, "UM_Batu_Putih", k).silinder((0, 0, 0.09), (0, 0, 0.11), 0.86, "BG_Putih", k).balok((-0.035, -0.05, 0.11), (0.035, 0.64, 0.14), "BG_Kusen_Gelap").kotak((0.2, 0.1, 0.13), (0.48, 0.06, 0.03), "BG_Kusen_Gelap", R=(0, 0, 26)).ulang(Geo().balok((-0.02, 0.68, 0.11), (0.02, 0.80, 0.13), "BG_Kusen_Gelap"), np.zeros((12, 3)), np.array([putar(0, 0, 30 * i) for i in range(12)])), [(4.4, hp + 0.35 + 1.75)], -0.05)
    pelana(g, t, -4.4, yp + 0.55, 4.4, y0 + 7, zt + hp, 36, 0.3, 0.0, mt, None, "y")
    # atap utama limas dengan dormer dan menara kecil
    zr = limas(g, t, x0, y0 - 0.0, x1, y1, zt + h1 + h2, 38, 0.9)
    for x in (-11.5, 11.5):
        for a in (-0.8, 0.8):
            pass
        yd, zd = y0 + 1.0, zt + h1 + h2 + 1.0
        g.balok((x - 0.9, yd, zd - 1.0), (x + 0.9, yd + 3.4, zd + 1.0), "UM_Pudar")
        Muka(g, t, (x - 0.9, yd), (x + 0.9, yd), zd).pasang(jendela(t, 1.2, 1.1, 0.0, (2, 1), "UM_Hijau_Tua", "BG_Kaca", 0.06, 0.05), [(0.9, -0.25)], 0.06)
        pelana(g, t, x - 0.9, yd, x + 0.9, yd + 3.6, zd + 1.0, 38, 0.3, 0.3, mt, "UM_Pudar", "y")
    a = np.radians(np.arange(8) * 45 + 22.5)
    O = np.c_[np.cos(a), np.sin(a)] * 1.7 + [0, (y0 + y1) / 2]
    zm = zr - 0.8
    for m in muka_semua(g, t, O, zm):
        m.dinding([], 0, 3.2, "UM_Batu_Putih")
        m.pasang(isi_busur(t, 0.72, 1.7, "bulat", 0.02, "BG_Kaca", "BG_Kusen", 0, (2, 2), 0.04), [(m.L / 2, 1.0)])
        m.balok(-0.15, m.L + 0.15, 2.95, 3.25, 0, 0.22, "UM_Batu_Putih")
    c = (0, (y0 + y1) / 2, zm + 3.2)
    g.bubut([(1.95, 0), (1.75, 0.5), (1.35, 1.1), (0.7, 1.6), (0.2, 1.85), (0.12, 2.6), (0.0, 3.6)], "UM_Hijau", pilih(t, 8, 16, 32), c)
    tapak(g, t, persegi(x0 - 4, y0 - 9, x1 + 4, y1 + 3), 0.1, "BG_Paving")
    objek("Bangunan", g, akar)
    bendera(akar, t, (12.5, y0 - 7.2, 0.1), 9.0, 1.8)


H_REL = 0.42


def rel(g, t, titik, bentang=1.067, balas=True, z0=0.0):
    """Jalan rel sepanjang titik 2D: balas, bantalan, dan dua batang rel (kepala rel di H_REL)."""
    p = np.asarray(titik, float)
    P = np.c_[p, np.zeros(len(p))]
    if balas:
        g.sapu([(-1.75, z0), (1.75, z0), (1.25, 0.24), (-1.25, 0.24)][::-1], P, "UM_Balas", tegak=True)
    e = np.diff(P, axis=0)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(e, axis=1))])
    j = pilih(t, 2.4, 0.6, 0.6)
    q = np.arange(j / 2, s[-1], j)
    c = np.stack([np.interp(q, s, P[:, k]) for k in range(3)], 1)
    i = np.clip(np.searchsorted(s, q) - 1, 0, len(e) - 1)
    d = satuan(e[i])
    R = np.stack([np.cross(d, [0, 0, 1]), d, np.tile([0, 0, 1.0], (len(d), 1))], -1)
    b = Geo().kotak((0, 0, 0.18), (2.0, 0.24, 0.18), "UM_Bantalan", lancip=(1, 0.8))
    if t == DETAIL:
        for x in (-1, 1):
            for y in (-0.09, 0.09):
                b.kotak((x * (bentang / 2 + 0.035) + np.sign(y) * 0.075, y * 0.3, 0.28), (0.05, 0.10, 0.03), "BG_Logam_Gelap")
    g.ulang(b, c, R)
    h = H_REL
    pr = [(-0.062, h - 0.15), (0.062, h - 0.15), (0.062, h - 0.135), (0.012, h - 0.12), (0.012, h - 0.045), (0.035, h - 0.035), (0.035, h - 0.004), (-0.035, h - 0.004), (-0.035, h - 0.035), (-0.012, h - 0.045), (-0.012, h - 0.12), (-0.062, h - 0.135)] if t == DETAIL else [(-0.05, h - 0.15), (0.05, h - 0.15), (0.035, h - 0.004), (-0.035, h - 0.004)]
    n = satuan(np.cross(satuan(np.gradient(P, axis=0)) if len(P) > 2 else np.tile(satuan(P[1] - P[0]), (len(P), 1)), [0, 0, 1]))
    for sg in (-1, 1):
        Q = P + n * sg * (bentang / 2 + 0.035)
        g.sapu(pr[::-1], Q, "UM_Rel", tegak=True)
        g.sapu([(-0.030, h - 0.005), (0.030, h - 0.005), (0.030, h), (-0.030, h)][::-1], Q, "UM_Rel_Atas", tegak=True)


def stasiun(t):
    akar = akar_bangunan("Stasiun", kepala_rel=H_REL, peron=1.40)
    g = Geo()
    X = 33.0
    zp = H_REL + 0.98
    kf = "BG_Logam_Gelap"
    # rel sejajar X: dua sepur di antara peron
    for y in (9.2, 13.0):
        rel(g, t, [(-X, y), (X, y)])
    # peron 1 (menyatu bangunan) dan peron 2
    for a, b, s in ((2.0, 7.55, 1), (14.65, 19.6, -1)):
        g.lempeng(persegi(-X, a, X, b), 0.0, zp, "BG_Ubin", mat_sisi="BG_Beton")
        e = b if s > 0 else a
        g.balok((-X, min(e, e - s * 0.45), zp), (X, max(e, e - s * 0.45), zp + 0.006), "BG_Beton")
        g.balok((-X, min(e - s * 0.62, e - s * 0.92), zp), (X, max(e - s * 0.62, e - s * 0.92), zp + 0.012), "BG_Kuning")
        if t:
            g.balok((-X, min(e, e - s * 0.10), zp), (X, max(e, e - s * 0.10), zp + 0.010), "BG_Kuning")
    # atap peron lengkung melintasi dua peron
    n, m = pilih(t, 6, 14, 26), 9
    a = np.linspace(-1, 1, n + 1)
    yc, wd = 10.8, 9.9
    pr = np.c_[yc + wd * a, 6.9 + 3.4 * (1 - a ** 2)]
    xs = np.linspace(-X + 2, X - 2, m)
    S = np.array([np.c_[np.full(n + 1, x), pr] for x in (-X + 1, X - 1)])
    k0, k1 = int(n * 0.36), int(n * 0.64)
    for i0, i1, mt in ((0, k0, "BG_Seng"), (k0, k1, "BG_Kaca_A"), (k1, n, "BG_Seng")):
        g.kisi(S[:, i0:i1 + 1], mt).kisi(S[:, i0:i1 + 1] - [0, 0, 0.05], "BG_Kusen" if mt == "BG_Seng" else mt, balik=True)
    for x in xs:
        g.sapu([(-0.09, -0.16), (0.09, -0.16), (0.09, 0.16), (-0.09, 0.16)], np.c_[np.full(n + 1, x), pr[:, 0], pr[:, 1] - 0.22], kf, atas=(1, 0, 0))
        if t:
            g.batang((x, pr[0, 0] + 0.2, 6.75), (x, pr[-1, 0] - 0.2, 6.75), 0.07, 0.07, kf)
            for f in (-0.5, 0, 0.5):
                y = yc + wd * f
                g.batang((x, y, 6.75), (x, y, 6.7 + 3.4 * (1 - f * f)), 0.05, 0.05, kf)
        for y in (2.6, 19.0):
            g.silinder((x, y, zp), (x, y, 6.9), 0.15, kf, pilih(t, 6, 10, 18))
            if t:
                g.silinder((x, y, zp), (x, y, zp + 0.4), 0.24, "BG_Beton", pilih(t, 6, 10, 18))
    if t:
        for i in range(0, n + 1, 2):
            g.batang((-X + 1, pr[i, 0], pr[i, 1] - 0.10), (X - 1, pr[i, 0], pr[i, 1] - 0.10), 0.05, 0.08, kf)
        # kawat trolley dan gantungan
        for y in (9.2, 13.0):
            g.pipa([(-X, y, H_REL + 4.93), (X, y, H_REL + 4.93)], 0.012, "BG_Kusen_Gelap", 4)
            for x in xs[::2]:
                g.batang((x, y, H_REL + 4.93), (x, y, 6.75), 0.02, 0.02, "BG_Kusen_Gelap").kotak((x, y, 6.45), (0.14, 0.14, 0.3), "BG_Kayu_Tua")
        for y, s in ((3.4, 1), (18.2, -1)):  # bangku, papan nama, tempat sampah, lampu
            for x in (-24, -12, 12, 24):
                for i in range(4):
                    g.kotak((x + i * 0.55 - 0.8, y, zp + 0.45), (0.48, 0.45, 0.05), "BG_Biru", 0.02).kotak((x + i * 0.55 - 0.8, y - s * 0.24, zp + 0.72), (0.48, 0.05, 0.45), "BG_Biru", 0.02, R=(s * 10, 0, 0))
                g.balok((x - 1.1, y - 0.04, zp + 0.34), (x + 1.1, y + 0.04, zp + 0.40), kf)
                for d in (-0.8, 0.8):
                    g.balok((x + d - 0.03, y - 0.2, zp), (x + d + 0.03, y + 0.2, zp + 0.36), kf)
            for x in (-18, 0, 18):
                g.balok((x - 1.7, y - 0.05, 5.0), (x + 1.7, y + 0.05, 5.7), "BG_Biru", 0.02)
                za = 6.9 + 3.4 * (1 - ((y - yc) / wd) ** 2) - 0.03
                for d in (-1.4, 1.4):
                    g.batang((x + d, y, 5.66), (x + d, y, za), 0.03, 0.03, kf)
                g.tulisan("KOTA BARU", (x, y - 0.05, 5.35), 0.34, "BG_Putih", 0.015, "xz").tulisan("KOTA BARU", (x, y + 0.05, 5.35), 0.34, "BG_Putih", 0.015, "-xz")
    # bangunan stasiun
    P = persegi(-15, -9, 15, 2.0)
    zt, H = 0.45, 5.6
    g.lempeng(persegi(-X + 6, -10.2, X - 6, 2.0), 0.1, zt, "BG_Keramik", mat_sisi="BG_Beton")
    for i, m in enumerate(muka_semua(g, t, P, zt)):
        if i == 0:
            us = rata(7, m.L)
            m.pasang(panel_busur(t, m.L / 7, H, 3.0, 4.4, "bulat", "UM_Pudar", 0.35, 0, "UM_Batu_Putih", 0.06), [(u, 0) for u in us]) if t else m.dinding([], 0, H, "UM_Pudar")
            m.pasang(isi_busur(t, 3.0, 4.4, "bulat", -0.25 if t else 0.03, "BG_Kaca_Dua", "BG_Kusen_Gelap", 0, (3, 3), 0.06), [(u, 0) for u in us])
        else:
            fasad(m, t, 0, H, 1, 6 if i == 2 else 3, 1.8, 2.6, 1.0, "UM_Pudar", jendela(t, 1.8, 2.6, 0.15, (2, 2), "BG_Kusen_Gelap", "BG_Kaca", 0.06, 0.05, atas=0.6), 0.6, benih=i)
        m.balok(-0.3, m.L + 0.3, H - 0.3, H, 0, 0.35, "UM_Batu_Putih").balok(-0.05, m.L + 0.05, 0, 0.7, 0, 0.1, "BG_Batu_Alam")
    limas(g, t, -15, -9, 15, 2.0, zt + H, 32, 0.9)
    # menara jam di tengah
    B = persegi(-2.6, -9.8, 2.6, -4.6)
    for i, m in enumerate(muka_semua(g, t, B, zt)):
        m.dinding([], 0, 11.6, "UM_Pudar")
        if i == 0:
            m.pasang(isi_busur(t, 2.8, 4.6, "bulat", 0.03, "BG_Kaca_Dua", "BG_Kusen_Gelap", 0, (4, 3), 0.07), [(2.6, 0)])
        if t:
            k = pilih(t, 0, 16, 32)
            m.pasang(Geo().silinder((0, 0, 0), (0, 0, 0.09), 1.12, "BG_Kusen_Gelap", k).silinder((0, 0, 0.09), (0, 0, 0.11), 1.0, "BG_Putih", k).balok((-0.04, -0.05, 0.11), (0.04, 0.72, 0.14), "BG_Kusen_Gelap").kotak((-0.2, 0.14, 0.13), (0.52, 0.07, 0.03), "BG_Kusen_Gelap", R=(0, 0, -32)), [(2.6, 9.6)])
            for u in (0, 5.2):
                m.balok(u - 0.3, u + 0.3, 0, 11.6, -0.3, 0.14, "UM_Batu_Putih")
        m.balok(-0.35, m.L + 0.35, 11.3, 11.7, 0, 0.4, "UM_Batu_Putih")
    q = [np.array([sx * 3.1, -7.2 + sy * 3.1, zt + 11.7]) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4):
        atap_bidang(g, t, [q[i], q[(i + 1) % 4], np.array([0, -7.2, zt + 14.6])], ("BG_Genteng", "BG_Genteng_B", "BG_Genteng_C"), benih=i)
    f = Muka(g, t, (-15, -9), (15, -9), zt)
    f.balok(16.5 + 2.2, 28.5, 4.75, 5.35, 0.06, 0.2, "BG_Biru") if t else None
    Muka(g, t, (-2.6, -9.8), (2.6, -9.8), zt).tulis("STASIUN", 2.6, 7.3, 0.62, "BG_Biru", 0.08, 0.0, 4.4).tulis("KOTA BARU", 2.6, 6.45, 0.62, "BG_Biru", 0.08, 0.0, 4.4)
    g.lempeng(persegi(-X, -14, X, 20.4), 0.0, 0.1, "BG_Paving")
    # penyeberangan antar peron (JPO kecil)
    if t:
        for x in (-X + 5.0,):
            g.balok((x - 1.2, 6.0, 10.4), (x + 1.2, 16.0, 10.6), "BG_Beton") if False else None
    objek("Bangunan", g, akar)


def balai_desa(t):
    akar = akar_bangunan("Balai_Desa")
    g = Geo()
    zt = 0.5
    mt = ("BG_Genteng", "BG_Genteng_B", "BG_Genteng_C")
    # pendopo
    a, h = 5.6, 3.3
    g.lempeng(persegi(-a - 0.5, -a - 0.5, a + 0.5, a + 0.5), 0.1, zt, "BG_Keramik", mat_sisi="BG_Batu_Alam")
    for i in range(2):
        g.balok((-2, -a - 0.5 - 0.35 * (2 - i), 0.1), (2, -a - 0.5, 0.1 + 0.133 * (i + 1)), "BG_Keramik")
    def tiang(x, y, h, s, z=zt):
        g.kotak((x, y, z + 0.16), (s * 2.0, s * 2.0, 0.32), "BG_Beton_Gelap", 0.02 if t else 0, lancip=(0.7, 0.7)).balok((x - s / 2, y - s / 2, z + 0.32), (x + s / 2, y + s / 2, z + h), "BG_Kayu_Tua", 0.012 if t == DETAIL else 0)
        if t == DETAIL:
            for v in (0.45, h - 0.55):
                g.balok((x - s / 2 - 0.012, y - s / 2 - 0.012, z + v), (x + s / 2 + 0.012, y + s / 2 + 0.012, z + v + 0.16), "UM_Hijau")
    c = 2.2
    for sx in (-1, 1):
        for sy in (-1, 1):
            tiang(sx * c, sy * c, 5.0, 0.26)
    e = np.linspace(-a, a, 4)
    for x in e:
        for y in e:
            if max(abs(x), abs(y)) > a - 0.01:
                tiang(x, y, h, 0.18)
    for s in (-1, 1):
        g.balok((-a - 0.1, s * a - 0.08, zt + h - 0.24), (a + 0.1, s * a + 0.08, zt + h), "BG_Kayu_Tua").balok((s * a - 0.08, -a - 0.1, zt + h - 0.24), (s * a + 0.08, a + 0.1, zt + h), "BG_Kayu_Tua")
        g.balok((-c - 0.35, s * c - 0.1, zt + 4.7), (c + 0.35, s * c + 0.1, zt + 5.0), "BG_Kayu_Tua").balok((s * c - 0.1, -c - 0.35, zt + 4.7), (s * c + 0.1, c + 0.35, zt + 5.0), "BG_Kayu_Tua")
    atap_joglo(g, t, 0, 0, a + 0.9, zt + h + 0.02 - 0.3, c + 0.5, zt + 5.05, 1.35, 0.35, zt + 8.0, mt)
    # kantor di belakang
    x0, x1, y0, y1, H = -11, 11, a + 2.2, a + 10.2, 3.5
    g.lempeng(persegi(x0 - 0.5, y0 - 1.9, x1 + 0.5, y1 + 0.5), 0.1, zt, "BG_Keramik", mat_sisi="BG_Batu_Alam")
    for i, m in enumerate(muka_semua(g, t, persegi(x0, y0, x1, y1), zt)):
        if i == 0:
            us, pt = (2.6, 6.6, 15.4, 19.4), 11.0
            m.dinding([(u - 0.9, u + 0.9, 0.9, 2.5) for u in us] + [(pt - 0.9, pt + 0.9, 0.001, 2.5)], 0, H, "UM_Pudar", 0.15)
            m.pasang(jendela(t, 1.8, 1.6, 0.1, (3, 2), "UM_Hijau_Tua", "BG_Kaca", 0.06, 0.05, atas=0.4), [(u, 0.9) for u in us]).pasang(pintu(t, 1.8, 2.5, 0.1, 2, "BG_Kayu", "UM_Hijau_Tua"), [(pt, 0.0)])
        else:
            fasad(m, t, 0, H, 1, 5 if i == 2 else 2, 1.5, 1.4, 1.0, "UM_Pudar", jendela(t, 1.5, 1.4, 0.1, (2, 1), "UM_Hijau_Tua", "BG_Kaca", 0.06, 0.05), 0.8, benih=i)
        m.balok(0, m.L, 0, 0.85, 0, 0.025, "UM_Hijau")
    for x in np.linspace(x0, x1, 7):
        if abs(x) > 2:
            tiang(x, y0 - 1.6, 2.9, 0.16)
    g.balok((x0 - 0.1, y0 - 1.68, zt + 2.75), (x1 + 0.1, y0 - 1.52, zt + 2.95), "BG_Kayu_Tua")
    limas(g, t, x0, y0 - 1.0, x1, y1, zt + H, 33, 1.0, mt)
    # papan nama, bendera, taman
    f = Muka(g, t, (-3.6, -a - 6.4), (3.6, -a - 6.4), 0.1)
    for u in (0.3, 6.9):
        f.balok(u - 0.08, u + 0.08, 0, 2.6, -0.1, 0.06, "BG_Kayu_Tua")
    f.balok(0.1, 7.1, 1.0, 2.4, -0.03, 0.05, "UM_Hijau", 0.02 if t else 0)
    f.tulis("BALAI DESA", 3.6, 1.98, 0.42, "BG_Putih", 0.03, 0.05).tulis("MEKAR JAYA", 3.6, 1.36, 0.42, "UM_Emas", 0.03, 0.05)
    if t:
        for i, x in enumerate((-9.5, -8.2, -6.9, 6.9, 8.2, 9.5)):
            semak(g, t, (x, -a - 5.4, 0.08), 0.55, ("BG_Daun", "BG_Daun_Dua")[i % 2], i)
    tapak(g, t, persegi(-14, -a - 7.6, 14, y1 + 2), 0.1, "BG_Paving")
    objek("Bangunan", g, akar)
    bendera(akar, t, (8.0, -a - 3.2, 0.1), 7.5, 1.6)


def atap_joglo(g, t, cx, cy, r0, z0, r1, z1, r2x, r2y, z2, mat, bub="BG_Bubungan", miring=None):
    """Atap joglo: emper landai (r0, z0) -> (r1, z1), lalu brunjung curam ke nok pendek (r2x, z2). Persegi, nok sejajar x."""
    r0x, r0y = (r0, r0) if np.isscalar(r0) else r0
    r1x, r1y = (r1, r1) if np.isscalar(r1) else r1
    k = lambda x, y, z: np.array([cx + x, cy + y, z])
    B = [k(-r0x, -r0y, z0), k(r0x, -r0y, z0), k(r0x, r0y, z0), k(-r0x, r0y, z0)]
    T = [k(-r1x, -r1y, z1), k(r1x, -r1y, z1), k(r1x, r1y, z1), k(-r1x, r1y, z1)]
    D = [k(-r1x, -r1y, z1 + 0.10), k(r1x, -r1y, z1 + 0.10), k(r1x, r1y, z1 + 0.10), k(-r1x, r1y, z1 + 0.10)]
    a, b = k(-r2x, 0, z2), k(r2x, 0, z2)
    for i in range(4):
        j = (i + 1) % 4
        atap_bidang(g, t, [B[i], B[j], T[j], T[i]], mat, benih=i + 5)
        bubungan(g, t, B[i] + [0, 0, 0.02], T[i] + [0, 0, 0.02], 0.10, bub)
    for i, q in enumerate(([D[0], D[1], b, a], [D[1], D[2], b], [D[2], D[3], a, b], [D[3], D[0], a])):
        atap_bidang(g, t, q, mat, benih=i + 15)
    for i, e in enumerate((a, b, b, a)):
        bubungan(g, t, D[i] + [0, 0, 0.02], e + [0, 0, 0.02], 0.10, bub)
    bubungan(g, t, a + [0, 0, 0.02], b + [0, 0, 0.02], 0.13, bub)
    if t:  # hiasan ujung nok
        for e, s in ((a, -1), (b, 1)):
            g.lempeng(A([0, 0], [0.35 * s, 0.05], [0.5 * s, 0.35], [0.38 * s, 0.62], [0.25 * s, 0.35], [0, 0.22])[::s], -0.05, 0.05, bub, "xz") if False else g.kotak(e + [s * 0.05, 0, 0.22], (0.22, 0.16, 0.42), bub, 0.03, lancip=(0.4, 0.7))


def pos_ronda(t):
    akar = akar_bangunan("Pos_Ronda")
    g = Geo()
    a, zt = 1.25, 0.6
    g.lempeng(persegi(-a - 0.15, -a - 0.15, a + 0.15, a + 0.15), 0.06, zt, "BG_Bata", mat_sisi="BG_Bata").lempeng(persegi(-a - 0.18, -a - 0.18, a + 0.18, a + 0.18), zt, zt + 0.05, "BG_Keramik")
    g.balok((-0.5, -a - 0.55, 0.06), (0.5, -a - 0.15, 0.33), "BG_Bata")
    H = 2.45
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.balok((sx * a - 0.06, sy * a - 0.06, zt), (sx * a + 0.06, sy * a + 0.06, zt + H), "UM_Hijau_Tua", 0.008 if t == DETAIL else 0)
    # dinding setengah: papan di tiga sisi, gedek di atasnya bagian belakang
    for p, q, tinggi in (((a, -a), (a, a), 0.85), ((a, a), (-a, a), H), ((-a, a), (-a, -a), 0.85)):
        m = Muka(g, t, p, q, zt + 0.05)
        n = pilih(t, 1, 8, 16)
        for i in range(n):
            m.balok(m.L * i / n + 0.004, m.L * (i + 1) / n - 0.004, 0, 0.85, -0.03, 0.01, "UM_Hijau" if i % 2 or not t else "BG_Kuning_Muda")
        m.balok(0, m.L, 0.85, 0.93, -0.06, 0.05, "UM_Hijau_Tua")
        if tinggi > 1:
            m.balok(0, m.L, 0.93, H - 0.1, -0.02, 0.0, "BG_Gedek")
    for s in (-1, 1):
        g.balok((-a - 0.1, s * a - 0.05, zt + H - 0.12), (a + 0.1, s * a + 0.05, zt + H), "UM_Hijau_Tua").balok((s * a - 0.05, -a - 0.1, zt + H - 0.12), (s * a + 0.05, a + 0.1, zt + H), "UM_Hijau_Tua")
    limas(g, t, -a, -a, a, a, zt + H, 34, 0.55, lebar=0.2, baris=0.24)
    f = Muka(g, t, (-a, -a), (a, -a), zt)
    f.balok(0.35, 2.15, H - 0.52, H - 0.14, 0.06, 0.10, "BG_Putih", 0.01 if t else 0).tulis("POS RONDA", 1.25, H - 0.27, 0.13, "BG_Merah", 0.01, 0.10, 1.6).tulis("RT 03 / RW 05", 1.25, H - 0.44, 0.085, "BG_Kusen_Gelap", 0.01, 0.10, 1.5)
    if t:
        g.balok((-a, -0.03, zt + H - 0.07), (a, 0.03, zt + H), "UM_Hijau_Tua")  # balok gantungan lampu
        g.bola((0, 0, zt + H - 0.25), 0.07, "BG_Lampu", 10, 6).silinder((0, 0, zt + H - 0.18), (0, 0, zt + H), 0.02, "BG_Kusen_Gelap", 6)
        g.balok((-a + 0.1, a - 0.75, zt + 0.42), (a - 0.1, a - 0.08, zt + 0.48), "BG_Kayu")  # balai duduk
        for x in (-1, 1):
            g.balok((x * (a - 0.15) - 0.03, a - 0.7, zt + 0.05), (x * (a - 0.15) + 0.03, a - 0.12, zt + 0.42), "BG_Kayu_Tua")
        g.balok((-0.9, a - 0.65, zt + 0.48), (0.2, a - 0.2, zt + 0.485), "NG_Terpal_A")
    tapak(g, t, persegi(-2.2, -2.5, 2.2, 2.0), 0.06, "BG_Paving")
    objek("Bangunan", g, akar)
    k = Geo()  # kentongan bambu tergantung
    s = pilih(t, 8, 14, 24)
    k.silinder((0, 0, -0.78), (0, 0, -0.10), 0.075, "BG_Kayu", s, tumpul=0.012).balok((-0.016, -0.078, -0.68), (0.016, -0.05, -0.22), "BG_Gelap").silinder((0, 0, -0.12), (0, 0, 0), 0.008, "BG_Kusen_Gelap", 5)
    objek("Gantungan", Geo().balok((-a + 0.29, -a - 0.36, zt + H - 0.06), (-a + 0.35, -a + 0.06, zt + H - 0.01), "BG_Kayu_Tua"), akar)
    objek("Kentongan", k, akar, (-a + 0.32, -a - 0.30, zt + H - 0.05), gerak="ayun", sumbu="x", maks=16.0, fungsi="kentongan")


bahan("BG_Gedek", "#c6a56c", 0.85, tekstur="gedek", ubin=0.4)
