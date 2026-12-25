"""alat_berat.py: derek dermaga (STS), derek lapangan (RTG), reach stacker, forklift, traktor tangan, mercusuar, dermaga."""
from kapal import *

for n_, w_, k_, l_ in (("AB_Biru", "#1f63a6", 0.5, 0.05), ("AB_Kuning", "#f0ae22", 0.5, 0.05), ("AB_Merah", "#c8352a", 0.5, 0.0), ("AB_Putih", "#eeeeea", 0.5, 0.0), ("AB_Abu", "#8d959a", 0.55, 0.3),
                       ("AB_Hitam", "#24272a", 0.6, 0.1), ("AB_Ban", "#25262a", 0.92, 0.0), ("AB_Kaca", "#1d3140", 0.12, 0.25), ("AB_Kabel", "#33373a", 0.5, 0.5), ("AB_Oranye", "#ec7424", 0.5, 0.0),
                       ("AB_Krom", "#c4cacd", 0.2, 0.95), ("AB_Hijau", "#2e8b4f", 0.5, 0.0), ("AB_Karang", "#7d776c", 0.95, 0.0)):
    bahan(n_, w_, k_, l_)
bahan("AB_Beton", "#b9b6ad", 0.88, tekstur="beton", ubin=3.0)
bahan("AB_Berkas", "#fff4c9", 0.5, pijar=1.4, alpha=0.08, dua_sisi=True)
bahan("AB_Air", "#2f7f9d", 0.06, 0.1, alpha=0.8)


def spreader(t, L=12.0, mat="AB_Kuning"):
    """Kerangka pengunci kontainer; permukaan bawah pengunci di z = 0, memanjang Y."""
    g = Geo()
    b = 0.02 if t == DETAIL else 0
    for x in (-0.55, 0.55):
        g.balok((x - 0.12, -L / 2 + 0.2, 0.18), (x + 0.12, L / 2 - 0.2, 0.52), mat, b)
    for y in (-L / 2 + 0.12, L / 2 - 0.12):
        g.balok((-1.22, y - 0.16, 0.10), (1.22, y + 0.16, 0.45), mat, b)
        for x in (-1.13, 1.13):
            g.balok((x - 0.10, y - 0.10, -0.02), (x + 0.10, y + 0.10, 0.12), "AB_Hitam")
            if t:
                g.balok((x + math.copysign(0.10, x) - 0.02, y - 0.12, -0.32), (x + math.copysign(0.10, x) + 0.02, y + 0.12, 0.16), "AB_Hitam")
    g.balok((-1.1, -1.6, 0.52), (1.1, 1.6, 0.82), mat, b)
    if t:
        for y in (-1.2, 1.2):
            for x in (-0.8, 0.8):
                g.silinder((x - 0.10, y, 1.02), (x + 0.10, y, 1.02), 0.24, "AB_Abu", pilih(t, 0, 12, 24))
        g.balok((-0.5, -0.4, 0.82), (0.5, 0.4, 1.3), "AB_Abu", b)
    else:  # rumah puli polos, tempat tali menempel
        for y in (-1.2, 1.2):
            g.balok((-0.95, y - 0.2, 0.82), (0.95, y + 0.2, 1.04), "AB_Abu")
    return g


def kabin_operator(g, t, c, s=(2.0, 2.4, 2.3), mat="AB_Putih"):
    """Kabin gantung dengan kaca depan miring dan lantai kaca."""
    x, y, z = c
    X, Y, Z = s[0] / 2, s[1] / 2, s[2]
    g.balok((x - X, y - Y, z + Z - 0.25), (x + X, y + Y, z + Z), mat).balok((x - X, y - Y, z), (x - X * 0.2, y + Y, z + Z - 0.25), mat)
    q = [(x - X * 0.2, z), (x + X * 0.72, z), (x + X * 0.98, z + Z - 0.25), (x - X * 0.2, z + Z - 0.25)]
    g.lempeng(q, y - Y + 0.05, y + Y - 0.05, "AB_Kaca", "xz")
    if t:
        for yy in (y - Y, y + Y - 0.08):
            g.batang((x + X * 0.72, yy + 0.04, z), (x + X * 0.98, yy + 0.04, z + Z - 0.25), 0.08, 0.08, mat)
        g.balok((x - X * 0.2, y - Y, z - 0.06), (x + X * 0.75, y + Y, z), mat)


def tangga_lipat(g, t, x, y0, y1, z0, z1, mat="AB_Abu", lebar=0.7):
    """Tangga zigzag di samping kaki derek."""
    n = max(1, int(round((z1 - z0) / 3.4)))
    h = (z1 - z0) / n
    for i in range(n):
        a, b = (y0, y1) if i % 2 == 0 else (y1, y0)
        za, zb = z0 + h * i, z0 + h * (i + 1)
        for d in (-lebar / 2, lebar / 2):
            g.batang((x + d, a, za), (x + d, b, zb), 0.05, 0.16, mat)
            if t == DETAIL:
                g.batang((x + d, a, za + 0.95), (x + d, b, zb + 0.95), 0.035, 0.035, "AB_Kuning")
        m = pilih(t, 0, 5, 13)
        for k in range(m):
            f = (k + 0.5) / m
            g.balok((x - lebar / 2, a + (b - a) * f - 0.12, za + h * f - 0.02), (x + lebar / 2, a + (b - a) * f + 0.12, za + h * f + 0.02), mat)
        g.balok((x - lebar / 2 - 0.05, min(b, b + math.copysign(0.7, b - a)), zb - 0.05), (x + lebar / 2 + 0.05, max(b, b + math.copysign(0.7, b - a)), zb), mat)


def derek_sts(t):
    """Ship-to-shore crane: rel 18,2 m; jangkauan 32 m dari rel laut; angkat 25 m di atas rel."""
    X, Y = 9.1, 8.4
    zg = 28.6
    xh, xu = X + 2.2, X + 33.0
    akar = simpul("Derek_STS", jenis="derek", lebar_rel=2 * X, jangkauan=32.0, jangkauan_belakang=12.0, tinggi_angkat=25.0, kecepatan_troli=3.0, kecepatan_angkat=0.83)
    g = Geo()
    m, b = "AB_Biru", 0.06 if t == DETAIL else 0
    # kaki, balok ambang, portal
    for x in (-X, X):
        g.balok((x - 0.65, -Y - 3.2, 1.75), (x + 0.65, Y + 3.2, 3.05), m, b)
        for y in (-Y, Y):
            g.balok((x - 0.7, y - 0.65, 3.0), (x + 0.7, y + 0.65, zg), m, b)
        g.balok((x - 0.6, -Y, zg - 1.5), (x + 0.6, Y, zg), m, b).balok((x - 0.5, -Y, 13.6), (x + 0.5, Y, 14.9), m, b)
        if x < 0:
            for s in (-1, 1):
                g.batang((x, s * Y, 15.0), (x, 0, zg - 1.3), 0.6, 0.6, m, b)
    for y in (-Y, Y):
        g.balok((-X, y - 0.5, 13.6), (X, y + 0.5, 15.0), m, b)
        g.batang((-X, y, 15.0), (X, y, zg - 0.8), 0.55, 0.55, m, b)
    # gelagar tetap (jangkauan belakang) sepasang
    x0 = -X - 13.0
    for y in (-3.3, 3.3):
        g.balok((x0, y - 0.45, zg + 0.1), (xh, y + 0.45, zg + 1.9), m, b)
    for x in np.linspace(x0 + 0.3, xh - 0.3, pilih(t, 3, 5, 7)):
        g.balok((x - 0.25, -3.0, zg + 1.2), (x + 0.25, 3.0, zg + 1.8), m)
    # rangka A dan tali penahan belakang
    zp = zg + 19.0
    for s in (-1, 1):
        g.batang((X, s * 5.6, zg - 0.2), (X + 0.6, s * 1.6, zp), 0.75, 0.75, m, b)
        g.batang((-X, s * 3.4, zg + 1.8), (X + 0.5, s * 1.6, zp - 0.6), 0.32, 0.32, m)
        g.batang((x0 + 1.5, s * 3.3, zg + 1.9), (X + 0.4, s * 1.6, zp), 0.12, 0.12, "AB_Kabel")
    g.balok((X + 0.1, -2.1, zp - 0.5), (X + 1.1, 2.1, zp + 0.4), m, b)
    for f in (0.35, 0.68):
        yy = 5.6 + (1.6 - 5.6) * f
        g.balok((X + 0.6 * f - 0.25, -yy, zg + 19 * f - 0.25), (X + 0.6 * f + 0.25, yy, zg + 19 * f + 0.25), m)
    # rumah mesin
    g.balok((x0 + 1.2, -4.4, zg + 2.0), (x0 + 10.2, 4.4, zg + 2.2), "AB_Abu").balok((x0 + 1.6, -4.0, zg + 2.2), (x0 + 9.6, 4.0, zg + 6.2), "AB_Putih", 0.08 if t == DETAIL else 0).balok((x0 + 1.3, -4.3, zg + 6.2), (x0 + 9.9, 4.3, zg + 6.4), m)
    if t:
        reling(g, t, [(x0 + 1.25, -4.35, zg + 2.2), (x0 + 10.15, -4.35, zg + 2.2), (x0 + 10.15, 4.35, zg + 2.2), (x0 + 1.25, 4.35, zg + 2.2)], 1.05, 2, 1.8, "AB_Kuning", tutup=True)
        for s in (-1, 1):
            reling(g, t, [(x0 + 10.4, s * 4.4, zg + 1.95), (xh - 0.2, s * 4.4, zg + 1.95)], 1.05, 2, 1.8, "AB_Kuning")
            g.balok((x0 + 10.2, min(s * 3.7, s * 4.45), zg + 1.85), (xh, max(s * 3.7, s * 4.45), zg + 1.95), "AB_Abu")
            g.tulisan("PELABUHAN KOTA", (-X - 5.2 if False else -1.5, s * (3.3 + 0.46), zg + 1.0), 1.15, "AB_Putih", 0.03, "-xz" if s > 0 else "xz", 0.012)
        tangga_lipat(g, t, -X - 1.35, 4.6, 7.6, 3.05, zg - 0.6)
        g.bola((X + 0.6, 0, zp + 0.8), 0.3, "KP_Lampu_Merah", 10, 6)
        for y in (-5.5, 0, 5.5):
            g.kotak((X + 0.75, y, 13.4), (0.4, 0.9, 0.35), "KP_Lampu", R=(0, 30, 0))
    objek("Portal", g, akar)
    # boogie dan roda
    rd = mesh("Roda_Rel", Geo().bubut([(0.20, -0.09), (0.40, -0.09), (0.40, 0.055), (0.46, 0.06), (0.46, 0.095), (0.20, 0.095)], "AB_Abu", pilih(t, 12, 16, 32), sumbu=(1, 0, 0)))
    bg = Geo()
    i = 0
    for x in (-X, X):
        for y in (-Y - 1.0, Y + 1.0):
            bg.balok((x - 0.42, y - 1.8, 1.05), (x + 0.42, y + 1.8, 1.45), "AB_Kuning", b).balok((x - 0.25, y - 0.3, 1.4), (x + 0.25, y + 0.3, 1.8), "AB_Kuning")
            for d in (-1.05, 1.05):
                bg.balok((x - 0.36, y + d - 0.75, 0.38), (x - 0.24, y + d + 0.75, 0.95), "AB_Kuning").balok((x + 0.24, y + d - 0.75, 0.38), (x + 0.36, y + d + 0.75, 0.95), "AB_Kuning").balok((x - 0.36, y + d - 0.3, 0.88), (x + 0.36, y + d + 0.3, 1.1), "AB_Kuning")
                for e in (-0.5, 0.5):
                    i += 1
                    objek(f"Roda_{i}", rd, akar, (x, y + d + e, 0.40), gerak="putar", sumbu="x", jari=0.40)
    objek("Bogie", bg, akar)
    # boom berengsel di atas laut
    p = simpul("Boom", akar, (xh, 0, zg + 1.0), gerak="putar", sumbu="y", maks=-80.0, fungsi="boom", panjang=xu - xh)
    B = Geo()
    Lb = xu - xh
    for y in (-3.3, 3.3):
        B.lempeng([(0, -0.9), (Lb - 7, -0.9), (Lb, -0.1), (Lb, 0.9), (0, 0.9)], y - 0.45, y + 0.45, m, "xz")
        B.silinder((0, y - 0.55, 0), (0, y + 0.55, 0), 0.5, "AB_Kuning", pilih(t, 8, 12, 24))
    for x in np.linspace(1.6, Lb - 0.4, pilih(t, 3, 5, 8)):
        B.balok((x - 0.22, -3.0, 0.25), (x + 0.22, 3.0, 0.85), m)
    if t:
        for s in (-1, 1):
            reling(B, t, [(0.6, s * 4.35, 0.95), (Lb - 0.1, s * 4.35, 0.95)], 1.05, 2, 1.8, "AB_Kuning")
            B.balok((0.4, min(s * 3.7, s * 4.4), 0.85), (Lb, max(s * 3.7, s * 4.4), 0.95), "AB_Abu")
        B.kotak((Lb + 0.1, 0, 0.5), (0.3, 6.4, 0.4), "AB_Kuning").bola((Lb, 0, 1.2), 0.22, "KP_Lampu_Merah", 10, 6)
    objek("Boom_Badan", B, p)
    for k, xb in enumerate((14.0, 27.0)):  # tali penahan depan; ujung bawah mengikuti boom
        for s in (-1, 1):
            a, c = A(X + 0.8, s * 1.7, zp), A(xh + xb, s * 3.3, zg + 1.9)
            q = Geo().silinder((0, 0, 0), (0, 0, 1), 0.09, "AB_Kabel", pilih(t, 4, 6, 8))
            ob = objek(f"Tali_Boom_{k * 2 + (s > 0) + 1}", q, akar, tuple(a), fungsi="tali", ujung=[xb, s * 3.3, 0.9])
            d = Vector(c - a)
            ob.rotation_mode = "QUATERNION"
            ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
            ob.scale = (1, 1, d.length)
    # troli, kabin, kabel, spreader
    tr = simpul("Troli", akar, (20.0, 0, zg + 0.2), gerak="geser", sumbu="x", fungsi="troli", dari=-X - 9.0, ke=xu - 3.0)
    T = Geo()
    T.balok((-2.4, -2.75, -0.1), (2.4, 2.75, 0.55), "AB_Kuning", b)
    for x in (-1.9, 1.9):
        for s in (-1, 1):
            T.silinder((x, s * 2.75, 0.18), (x, s * 2.95, 0.18), 0.36, "AB_Abu", pilih(t, 8, 12, 24))
    kabin_operator(T, t, (3.9, 0.9, -3.0), (2.2, 2.2, 2.6))
    T.balok((2.3, 0.4, -0.45), (4.9, 1.5, -0.2), "AB_Kuning").balok((3.0, 0.6, -0.42), (3.3, 1.2, 0.4), "AB_Kuning")
    objek("Troli_Badan", T, tr)
    H = 14.0
    kb = Geo()
    for x in (-0.8, 0.8):
        for y in (-1.2, 1.2):
            kb.silinder((x, y, -1), (x, y, 0), 0.035, "AB_Kabel", pilih(t, 4, 4, 6), tutup=False)
    objek("Kabel", kb, tr, (0, 0, 0), fungsi="kabel").scale = (1, 1, H - 1.0)
    objek("Spreader", spreader(t), tr, (0, 0, -H), gerak="geser", sumbu="z", fungsi="spreader", dari=-(zg + 0.2) + 2.6, ke=-3.8, panjang_kabel=H)
    # kepala rel di z = 0,06: flens roda (r = 0,46) menjadi titik terendah dan tetap bulat utuh
    for ch in akar.children:
        ch.location.z += 0.06
    akar["kepala_rel"] = 0.06


def derek_rtg(t):
    """Rubber-tyred gantry: bentang 23,47 m (6 baris + 1 lajur), angkat 1 di atas 5."""
    X, Y, zg = 11.735, 3.4, 20.6
    akar = simpul("Derek_RTG", jenis="derek", bentang=2 * X, tinggi_angkat=18.1)
    g = Geo()
    m, b = "AB_Kuning", 0.05 if t == DETAIL else 0
    for x in (-X, X):
        g.balok((x - 0.45, -Y - 2.6, 1.85), (x + 0.45, Y + 2.6, 2.75), m, b)
        for y in (-Y, Y):
            g.balok((x - 0.42, y - 0.40, 2.7), (x + 0.42, y + 0.40, zg), m, b)
        g.balok((x - 0.35, -Y, zg - 1.0), (x + 0.35, Y, zg), m, b)
        if t:
            for s in (-1, 1):
                g.balok((x - 0.25, s * (Y - 0.1) - 0.25, 10.5), (x + 0.25, s * (Y - 0.1) + 0.25, 11.0), m)
            g.balok((x - 0.25, -Y, 10.5), (x + 0.25, Y, 11.0), m)
    for y in (-Y, Y):
        g.balok((-X - 1.2, y - 0.45, zg), (X + 1.2, y + 0.45, zg + 1.5), m, b)
        if t:
            s = np.sign(y)
            g.balok((-X - 1.2, min(y + s * 0.45, y + s * 1.2), zg + 1.35), (X + 1.2, max(y + s * 0.45, y + s * 1.2), zg + 1.45), "AB_Abu")
            reling(g, t, [(-X - 1.15, y + s * 1.15, zg + 1.45), (X + 1.15, y + s * 1.15, zg + 1.45)], 1.05, 2, 1.8, "AB_Abu")
            g.tulisan("RTG 07", (-4.0, y + s * 0.46, zg + 0.75), 0.95, "AB_Hitam", 0.03, "-xz" if s > 0 else "xz", 0.012)
    # genset dan panel di ambang
    g.balok((-X - 1.7, -1.9, 2.0), (-X - 0.4, 1.9, 4.5), "AB_Putih", b).balok((X + 0.4, -1.2, 2.0), (X + 1.4, 1.2, 4.2), "AB_Abu", b)
    if t:
        for i in range(pilih(t, 0, 5, 10)):
            z = 2.4 + i * 1.7 / pilih(t, 0, 5, 10)
            g.balok((-X - 1.72, -1.5, z), (-X - 1.69, 0.8, z + 0.07), "AB_Hitam")
        tangga_lipat(g, t, X + 0.95, -2.6, 2.6, 4.2, zg + 0.4, lebar=0.6)
    objek("Portal", g, akar)
    n = pilih(t, 12, 24, 48)
    r = 0.74
    rb = r - 0.012 if t == DETAIL else r
    w = Geo().bubut([(0.36, -0.22), (0.66, -0.22), (0.72, -0.17), (rb, -0.10), (rb, 0.10), (0.72, 0.17), (0.66, 0.22), (0.36, 0.22)], "AB_Ban", n, sumbu=(1, 0, 0)).bubut([(0, -0.10), (0.24, -0.10), (0.34, -0.2), (0.365, -0.2), (0.365, 0.2), (0.34, 0.2), (0.24, 0.10), (0, 0.10)], "AB_Putih", n, sumbu=(1, 0, 0))
    if t == DETAIL:
        for i in range(30):
            a = TAU * i / 30
            for s in (-1, 1):
                w.kotak((s * 0.09, (r - 0.0109) * math.cos(a + s * 0.05), (r - 0.0109) * math.sin(a + s * 0.05)), (0.17, 0.05, 0.02), "AB_Ban", R=(math.degrees(a + s * 0.05) + 90, 0, 0))
        for i in range(10):
            a = TAU * i / 10
            for s in (-1, 1):
                w.silinder((s * 0.10, 0.17 * math.cos(a), 0.17 * math.sin(a)), (s * 0.13, 0.17 * math.cos(a), 0.17 * math.sin(a)), 0.02, "AB_Abu", 6)
    ms = mesh("Roda_RTG", w)
    k = 0
    for i, (x, y) in enumerate(((-X, -Y - 1.3), (X, -Y - 1.3), (-X, Y + 1.3), (X, Y + 1.3))):
        p = simpul(f"Steer_{i + 1}", akar, (x, y, 0), gerak="putar", sumbu="z", maks=90.0, fungsi="setir")
        f = Geo().balok((-0.30, -1.25, 1.55), (0.30, 1.25, 1.85), m, b)
        for d in (-0.85, 0.85):
            f.balok((-0.36, d - 0.14, 0.60), (-0.26, d + 0.14, 1.6), m).balok((0.26, d - 0.14, 0.60), (0.36, d + 0.14, 1.6), m)
        objek(f"Garpu_{i + 1}", f, p)
        for d in (-0.85, 0.85):
            k += 1
            objek(f"Wheel_{k}", ms, p, (0, d, r), gerak="putar", sumbu="x", jari=r)
    tr = simpul("Troli", akar, (3.0, 0, zg + 1.5), gerak="geser", sumbu="x", fungsi="troli", dari=-X + 2.6, ke=X - 2.2)
    T = Geo().balok((-2.0, -Y - 0.5, 0.05), (2.0, Y + 0.5, 0.5), "AB_Abu", b).balok((-1.5, -1.6, 0.5), (1.5, 1.6, 2.4), "AB_Putih", b)
    kabin_operator(T, t, (2.7, -1.9, -3.6), (1.9, 1.9, 2.3))
    T.balok((1.8, -2.4, -1.35), (3.5, -1.4, -1.15), "AB_Abu").balok((1.8, -2.0, -1.3), (2.0, -1.7, 0.2), "AB_Abu")
    objek("Troli_Badan", T, tr)
    H = 11.5
    kb = Geo()
    for x in (-0.8, 0.8):
        for y in (-1.2, 1.2):
            kb.silinder((x, y, -1), (x, y, 0), 0.03, "AB_Kabel", pilih(t, 4, 4, 6), tutup=False)
    objek("Kabel", kb, tr, fungsi="kabel").scale = (1, 1, H - 1.0)
    objek("Spreader", spreader(t, mat="AB_Merah"), tr, (0, 0, -H), gerak="geser", sumbu="z", fungsi="spreader", dari=-(zg + 1.5) + 2.6, ke=-4.2, panjang_kabel=H)


def ban_besar(t, r, w, rv, velg="AB_Putih", alur=True):
    n = pilih(t, 12, 24, 48)
    r0, alur = r, alur and t == DETAIL
    if alur:  # badan ban lebih kecil supaya puncak kembang tepat di jari-jari r
        r = math.sqrt(r * r - (0.0225 * max(1, r / 0.6)) ** 2) - 0.015 * r
    g = Geo().bubut([(rv, -w / 2 + 0.02), (r * 0.90, -w / 2), (r * 0.97, -w * 0.40), (r, -w * 0.28), (r, w * 0.28), (r * 0.97, w * 0.40), (r * 0.90, w / 2), (rv, w / 2 - 0.02)], "AB_Ban", n, sumbu=(1, 0, 0))
    g.bubut([(0, -w * 0.18), (rv * 0.62, -w * 0.18), (rv * 0.94, -w * 0.42), (rv * 1.01, -w * 0.44), (rv * 1.01, w * 0.44), (rv * 0.94, w * 0.42), (rv * 0.62, w * 0.18), (0, w * 0.18)], velg, n, sumbu=(1, 0, 0))
    if alur:
        k = int(TAU * r / 0.11)
        for i in range(k):
            a = TAU * i / k
            s = 1 if i % 2 else -1
            g.kotak((s * w * 0.20, r * math.cos(a), r * math.sin(a)), (w * 0.42, 0.045 * max(1, r0 / 0.6), 0.03 * r0), "AB_Ban", R=(math.degrees(a) + 90, 0, 0))
        for i in range(8):
            a = TAU * i / 8
            for s in (-1, 1):
                g.silinder((s * w * 0.18, rv * 0.42 * math.cos(a), rv * 0.42 * math.sin(a)), (s * (w * 0.18 + 0.03), rv * 0.42 * math.cos(a), rv * 0.42 * math.sin(a)), rv * 0.05, "AB_Abu", 6)
    return g


def reach_stacker(t):
    R = 0.85
    yf, yr = 2.55, -3.45
    akar = simpul("Reach_Stacker", jenis="alat_berat", jarak_sumbu=yf - yr, jari_roda=R, belok_maks=48.0, setir="belakang", sudut_boom=24.0)
    g = Geo()
    b = 0.05 if t == DETAIL else 0
    m = "AB_Merah"
    for s in (-1, 1):
        g.lempeng([(-5.2, 0.85), (3.3, 0.60), (3.3, 1.30), (1.2, 1.75), (-5.2, 1.85)], s * 0.95 - 0.10, s * 0.95 + 0.10, m, "yz")
    g.balok((-1.05, -4.0, 0.72), (1.05, 3.0, 0.9), "AB_Hitam")
    # pemberat dan ruang mesin
    q = bulat(np.array([(-5.6, 0.75), (-4.2, 0.75), (-4.2, 2.35), (-5.25, 2.35), (-5.6, 1.9)]), 0.12, pilih(t, 1, 2, 5))
    g.lempeng(q, -1.65, 1.65, m, "yz").balok((-1.35, -4.3, 1.75), (1.35, -0.9, 2.45), m, b)
    if t:
        for i in range(pilih(t, 0, 5, 9)):
            for s in (-1, 1):
                g.balok((s * 1.36 - 0.015, -4.0, 1.86 + i * 0.5 / pilih(t, 0, 5, 9)), (s * 1.36 + 0.015, -2.4, 1.89 + i * 0.5 / pilih(t, 0, 5, 9)), "AB_Hitam")
        g.silinder((1.05, -1.2, 2.45), (1.05, -1.2, 3.3), 0.09, "AB_Krom", pilih(t, 0, 10, 18))
        for s in (-1, 1):  # sayap roda depan dan tangga
            g.balok((s * 1.32 - 0.66, 1.4, 1.86), (s * 1.32 + 0.66, 3.65, 1.92), m, 0.02)
            for y in (1.7, 3.0):  # siku sayap roda
                g.balok((s * 0.98, y - 0.05, 1.10), (s * 1.05, y + 0.05, 1.90), m)
            g.balok((s * 1.0, -1.56, 0.56), (s * 1.10, -1.44, 1.30), "AB_Hitam").balok((s * 1.05, -1.56, 0.57), (s * 1.3, -1.44, 0.61), "AB_Hitam").balok((s * 1.05, -1.56, 1.07), (s * 1.3, -1.44, 1.11), "AB_Hitam")
            g.balok((s * 1.5 - 0.35, -2.1, 0.55), (s * 1.5 + 0.35, -0.9, 0.62), "AB_Hitam").balok((s * 1.45 - 0.3, -2.0, 1.05), (s * 1.45 + 0.3, -1.0, 1.12), "AB_Hitam")
            g.kotak((s * 1.35, 3.55, 1.70), (0.34, 0.12, 0.2), "KP_Lampu", 0.02)
            g.kotak((s * 1.4, -5.62, 1.55), (0.3, 0.05, 0.16), "KP_Lampu_Merah")
    # garis bahaya di pemberat
    for i in range(8):
        x = -1.6 + 0.4 * i
        g.balok((x, -5.625, 0.82), (x + 0.4, -5.60, 1.12), ("AB_Kuning", "AB_Hitam")[i % 2])
    # kabin tinggi di kiri-tengah
    z0 = 1.75
    g.balok((-0.95, -0.75, z0 - 0.4), (0.95, 1.05, z0), "AB_Hitam")
    K = [(-0.75, z0), (1.0, z0), (1.15, z0 + 0.85), (0.72, z0 + 1.85), (-0.75, z0 + 1.85)]
    g.lempeng(K, -0.70, 0.70, "AB_Kaca", "yz")
    g.balok((-0.78, -0.85, z0 + 1.85), (0.78, 0.85, z0 + 1.97), m, b)
    for x in (-0.72, 0.72):
        for a, c in zip(K, K[1:] + K[:1]):
            g.batang((x, *a), (x, *c), 0.07, 0.07, m)
    # dudukan boom
    for s in (-1, 1):
        g.lempeng([(-4.2, 2.3), (-2.9, 2.3), (-3.25, 3.75), (-3.75, 3.75)], s * 0.78 - 0.08, s * 0.78 + 0.08, m, "yz")
    g.silinder((-0.95, -3.5, 3.5), (0.95, -3.5, 3.5), 0.16, "AB_Abu", pilih(t, 8, 12, 24))
    objek("Badan", g, akar)
    ms = mesh("Ban_RS", ban_besar(t, R, 0.50, 0.40))
    for s, w in ((-1, "L"), (1, "R")):
        h = simpul(f"Hub_F{w}", akar, (s * 1.32, yf, R), gerak="putar", sumbu="x", jari=R)
        for d in (-0.28, 0.28):
            objek(f"Wheel_F{w}_{'IO'[d * s > 0]}", ms, h, (d, 0, 0))
        st = simpul(f"Steer_R{w}", akar, (s * 1.30, yr, R), gerak="putar", sumbu="z", maks=48.0, fungsi="setir")
        objek(f"Wheel_R{w}", ms, st, gerak="putar", sumbu="x", jari=R)
    # boom teleskopik
    a0 = 24.0
    p = simpul("Boom", akar, (0, -3.5, 3.5), rot=(a0, 0, 0), gerak="putar", sumbu="x", maks=60.0, fungsi="boom")
    B = Geo().balok((-0.42, -0.35, -0.42), (0.42, 6.6, 0.42), m, 0.05 if t == DETAIL else 0).balok((-0.47, 6.1, -0.47), (0.47, 6.6, 0.47), "AB_Hitam", b)
    if t:
        for s, a in ((1, "yz"), (-1, "-yz")):
            B.tulisan("KOTA PORT 45T", (s * 0.42, 3.0, 0.0), 0.42, "AB_Putih", 0.012, a, 0.006)
    objek("Boom_Luar", B, p)
    d = simpul("Boom_Dalam", p, (0, 6.6, 0), gerak="geser", sumbu="y", maks=5.4, fungsi="teleskop")
    D = Geo().balok((-0.33, -6.2, -0.33), (0.33, 1.4, 0.33), "AB_Hitam", b).batang((0, 1.2, 0.1), (0, 1.9, -0.5), 0.5, 0.4, m, b, atas=(1, 0, 0))
    objek("Boom_Isi", D, d)
    kp = simpul("Kepala", d, (0, 1.9, -0.62), rot=(-a0, 0, 0), gerak="putar", sumbu="x", fungsi="penyeimbang")
    k = Geo().balok((-0.45, -0.35, -0.75), (0.45, 0.35, 0.12), m, b).silinder((0, 0, -1.0), (0, 0, -0.7), 0.5, "AB_Hitam", pilih(t, 10, 18, 36))
    objek("Kepala_Badan", k, kp)
    objek("Spreader", spreader(t).ubah(putar(0, 0, 90)), kp, (0, 0, -1.85), gerak="putar", sumbu="z", maks=90.0, fungsi="spreader")
    # silinder angkat: runtime mengarahkan ulang dari `dari` ke `ujung` (koordinat boom)
    for s, w in ((-1, "L"), (1, "R")):
        a = A(s * 0.62, 0.9, 1.75)
        c = np.array(putar(a0, 0, 0) @ [s * 0.62, 4.6, -0.45]) + [0, -3.5, 3.5]
        q = Geo().silinder((0, 0, 0), (0, 0, 0.56), 0.13, "AB_Hitam", pilih(t, 6, 10, 18)).silinder((0, 0, 0.5), (0, 0, 1), 0.085, "AB_Krom", pilih(t, 6, 10, 18))
        ob = objek(f"Hidrolik_{w}", q, akar, tuple(a), fungsi="hidrolik", ujung=[s * 0.62, 4.6, -0.45])
        v = Vector(c - a)
        ob.rotation_mode, ob.rotation_quaternion, ob.scale = "QUATERNION", Vector((0, 0, 1)).rotation_difference(v), (1, 1, v.length)


def forklift(t):
    yf, yr = 0.62, -1.08
    akar = simpul("Forklift", jenis="alat_berat", jarak_sumbu=yf - yr, jari_depan=0.335, jari_belakang=0.27, belok_maks=78.0, setir="belakang", kapasitas="3 ton", angkat_maks=3.0)
    g = Geo()
    b = 0.03 if t == DETAIL else 0
    m = "AB_Oranye"
    q = bulat(np.array([(-1.62, 0.22), (-1.18, 0.18), (-1.18, 1.05), (-1.52, 1.05), (-1.66, 0.8)]), 0.10, pilih(t, 1, 3, 6))
    g.lempeng(q, -0.55, 0.55, "AB_Hitam", "yz")
    g.lempeng(bulat(np.array([(-1.2, 0.42), (-0.12, 0.42), (-0.12, 0.98), (-0.3, 1.08), (-1.2, 1.08)]), 0.06, pilih(t, 1, 2, 5)), -0.50, 0.50, m, "yz")
    g.balok((-0.52, -0.15, 0.20), (0.52, 0.78, 0.44), m, b).balok((-0.48, 0.52, 0.44), (0.48, 0.70, 1.12), m, b)
    for s in (-1, 1):
        g.lempeng([(0.20, 0.40), (1.02, 0.40), (0.98, 0.66), (0.80, 0.78), (0.42, 0.78), (0.24, 0.66)], s * 0.53 - 0.13, s * 0.53 + 0.13, m, "yz") if t else None
        g.balok((s * 0.60 - 0.10, -0.18, 0.22), (s * 0.60 + 0.10, 0.18, 0.27), "AB_Hitam")
    # jok, setir, rangka pelindung
    g.balok((-0.24, -0.62, 1.08), (0.24, -0.12, 1.20), "AB_Hitam", 0.03 if t else 0, 2).kotak((0, -0.66, 1.42), (0.46, 0.10, 0.50), "AB_Hitam", 0.03 if t else 0, 2, R=(8, 0, 0))
    if t:
        g.silinder((0, 0.55, 1.08), (0, 0.30, 1.32), 0.02, "AB_Hitam", 6)
        n = pilih(t, 0, 12, 24)
        a = np.linspace(0, TAU, n, endpoint=False)
        Q = np.c_[0.15 * np.cos(a), 0.30 + 0.15 * np.sin(a) * math.cos(math.radians(40)), 1.32 + 0.15 * np.sin(a) * math.sin(math.radians(40))]
        g.pipa(Q, 0.013, "AB_Hitam", 6, tutup=True)
        for i in range(3):  # jari setir
            g.batang(np.mean(Q, 0), Q[i * len(Q) // 3], 0.022, 0.010, "AB_Hitam")
        for x in (0.30, 0.36, 0.42):
            g.silinder((x, 0.48, 1.05), (x, 0.42, 1.30), 0.008, "AB_Abu", 5).bola((x, 0.42, 1.31), 0.018, "AB_Hitam", 8, 5)
    zt = 2.10
    for s in (-1, 1):
        g.pipa([(s * 0.48, 0.66, 1.08), (s * 0.46, 0.44, zt), (s * 0.46, -0.98, zt), (s * 0.48, -1.12, 1.06)], 0.030, "AB_Hitam", pilih(t, 4, 6, 10))
    for y in np.linspace(-0.92, 0.38, pilih(t, 3, 6, 8)):
        g.balok((-0.46, y - 0.02, zt - 0.02), (0.46, y + 0.02, zt + 0.02), "AB_Hitam")
    if t:
        g.bola((0.0, -0.98, zt + 0.06), 0.05, "AB_Oranye", 10, 6)
        for s in (-1, 1):
            g.kotak((s * 0.40, 0.50, zt - 0.14), (0.14, 0.07, 0.10), "KP_Lampu", 0.01).kotak((s * 0.42, -1.18, 1.12), (0.12, 0.05, 0.08), "KP_Lampu_Merah")
            g.tulisan("30", (s * 0.501, -0.68, 0.76), 0.22, "AB_Hitam", 0.004, "yz" if s > 0 else "-yz", 0.004)
        g.bubut([(0, 0), (0.17, 0.0), (0.17, 0.72), (0, 0.76)], "AB_Hijau", pilih(t, 0, 12, 24), (-0.36, -1.36, 1.24), (1, 0, 0))
    objek("Badan", g, akar)
    rf, rr = mesh("Ban_Depan", ban_besar(t, 0.335, 0.23, 0.17)), mesh("Ban_Belakang", ban_besar(t, 0.27, 0.18, 0.13))
    for s, w in ((-1, "L"), (1, "R")):
        objek(f"Wheel_F{w}", rf, akar, (s * 0.52, yf, 0.335), gerak="putar", sumbu="x", jari=0.335)
        st = simpul(f"Steer_R{w}", akar, (s * 0.47, yr, 0.27), gerak="putar", sumbu="z", maks=78.0, fungsi="setir")
        objek(f"Wheel_R{w}", rr, st, gerak="putar", sumbu="x", jari=0.27)
    # tiang: condong, tahap dalam (setengah laju), kereta garpu (laju penuh)
    c = simpul("Tiang_Condong", akar, (0, 0.92, 0.36), gerak="putar", sumbu="x", maks=-6.0, fungsi="condong")
    o = Geo()
    for s in (-1, 1):
        o.lempeng([(s * 0.36 - 0.05, -0.02), (s * 0.36 + 0.05, -0.02), (s * 0.36 + 0.05, 0.10), (s * 0.36 - 0.05, 0.10)], -0.28, 1.80, "AB_Hitam")
    o.balok((-0.40, -0.02, 1.72), (0.40, 0.04, 1.80), "AB_Hitam").balok((-0.40, -0.02, -0.26), (0.40, 0.04, -0.16), "AB_Hitam")
    for s in (-1, 1):
        o.silinder((s * 0.20, 0.0, -0.2), (s * 0.20, 0.0, 1.0), 0.035, "AB_Hitam", pilih(t, 5, 8, 14))
    objek("Tiang_Luar", o, c)
    d = simpul("Tiang_Dalam", c, (0, 0, 0), gerak="geser", sumbu="z", maks=1.5, fungsi="tiang", rasio=0.5)
    i_ = Geo()
    for s in (-1, 1):
        i_.balok((s * 0.27 - 0.035, 0.02, -0.26), (s * 0.27 + 0.035, 0.11, 1.78), "AB_Abu")
        i_.silinder((s * 0.20, 0.0, 0.2), (s * 0.20, 0.0, 1.74), 0.022, "AB_Krom", pilih(t, 5, 8, 14))
    i_.balok((-0.30, 0.02, 1.66), (0.30, 0.10, 1.76), "AB_Abu")
    objek("Tiang_Dalam_Badan", i_, d)
    k = simpul("Garpu", c, (0, 0.12, 0), gerak="geser", sumbu="z", maks=3.0, fungsi="garpu", rasio=1.0)
    f = Geo()
    for z in (-0.20, 0.18):
        f.balok((-0.52, 0.02, z), (0.52, 0.07, z + 0.10), "AB_Hitam", b / 2)
    for x in np.linspace(-0.48, 0.48, pilih(t, 2, 5, 7)):
        f.balok((x - 0.015, 0.02, -0.12), (x + 0.015, 0.05, 0.85), "AB_Hitam")
    f.balok((-0.50, 0.02, 0.83), (0.50, 0.05, 0.88), "AB_Hitam")
    for x in (-0.28, 0.28):
        f.lempeng([(0.07, -0.34), (1.17, -0.34), (1.17, -0.325), (0.12, -0.295), (0.12, 0.30), (0.07, 0.30)], x - 0.06, x + 0.06, "AB_Abu", "yz")
    objek("Garpu_Badan", f, k)


def traktor_tangan(t):
    """Traktor tangan roda dua dengan mesin diesel datar, setang panjang, dan bajak singkal."""
    R = 0.36
    akar = simpul("Traktor_Tangan", jenis="alat_berat", jari_roda=R, jejak=0.72, maju="+Y")
    g = Geo()
    b = 0.02 if t == DETAIL else 0
    n = pilih(t, 8, 14, 28)
    # rangka dan mesin
    for x in (-0.13, 0.13):
        g.balok((x - 0.025, -0.25, 0.46), (x + 0.025, 1.02, 0.53), "AB_Merah", b / 2)
    g.balok((-0.16, -0.24, 0.24), (0.16, 0.16, 0.62), "AB_Merah", b * 1.5, 2)  # peti gigi
    g.balok((-0.17, 0.30, 0.53), (0.15, 0.86, 0.86), "AB_Hijau", b * 1.5, 2).balok((-0.14, 0.36, 0.86), (0.12, 0.74, 1.04), "AB_Merah", b * 2, 2)  # mesin dan tangki
    g.silinder((-0.17, 0.62, 0.70), (-0.235, 0.62, 0.70), 0.20, "AB_Hitam", n)  # roda gila
    g.kotak((0, 1.00, 0.62), (0.34, 0.08, 0.28), "AB_Hijau", b)
    if t:
        g.silinder((0.05, 0.80, 1.0), (0.05, 0.80, 1.14), 0.03, "AB_Hitam", 8).silinder((0.08, 0.45, 0.98), (0.08, 0.45, 1.05), 0.03, "AB_Hitam", 10)
        g.pipa([(0.15, 0.70, 0.80), (0.24, 0.70, 0.82), (0.24, 0.62, 0.95), (0.24, 0.48, 1.0)], 0.028, "AB_Abu", 8)
        g.bola((0.0, 1.06, 0.80), 0.075, "KP_Lampu", 12, 8)
        g.kotak((0, 1.18, 0.44), (0.42, 0.03, 0.06), "AB_Hitam").batang((-0.13, 1.0, 0.50), (-0.16, 1.18, 0.44), 0.03, 0.03, "AB_Hitam").batang((0.13, 1.0, 0.50), (0.16, 1.18, 0.44), 0.03, 0.03, "AB_Hitam")
        # sabuk dan tutup
        g.lempeng(bulat(np.array([(-0.18, 0.36), (0.12, 0.30), (0.80, 0.52), (0.80, 0.88), (0.44, 0.90), (-0.18, 0.62)]), 0.08, pilih(t, 0, 2, 5)), -0.30, -0.25, "AB_Merah", "yz")
    # setang
    for s in (-1, 1):
        q = kurva([(s * 0.12, -0.12, 0.60), (s * 0.20, -0.55, 0.78), (s * 0.34, -1.15, 0.94), (s * 0.36, -1.55, 0.98)], pilih(t, 1, 3, 6))
        g.pipa(q, 0.018, "AB_Hitam", pilih(t, 5, 8, 12)).silinder((s * 0.36, -1.55, 0.98), (s * 0.36, -1.72, 0.985), 0.024, "AB_Merah", pilih(t, 6, 8, 14))
        if t:
            g.pipa([(s * 0.35, -1.52, 0.955), (s * 0.35, -1.60, 0.93), (s * 0.35, -1.70, 0.935)], 0.007, "AB_Abu", 5)
    g.silinder((-0.31, -1.02, 0.905), (0.31, -1.02, 0.905), 0.015, "AB_Hitam", 8)
    # bajak singkal dan roda penyangga
    g.balok((-0.03, -0.95, 0.36), (0.03, -0.2, 0.42), "AB_Biru", b / 2).batang((0, -0.78, 0.40), (0, -0.86, 0.06), 0.03, 0.10, "AB_Biru", atas=(1, 0, 0))
    w = np.linspace(0, 1, pilih(t, 3, 5, 9))
    S = np.array([[(-0.02 + 0.20 * v * (0.35 + 0.65 * u), -0.72 - 0.30 * v + 0.10 * u, 0.02 + 0.26 * u + 0.03 * math.sin(v * 2)) for v in w] for u in w])
    g.kisi(S, "AB_Abu").kisi(S, "AB_Abu", balik=True)
    objek("Badan", g, akar)
    r = Geo()
    m = pilih(t, 12, 24, 48)
    r.bubut([(0.18, -0.075), (0.31, -0.085), (0.335, -0.06), (0.338, 0.06), (0.31, 0.085), (0.18, 0.075)], "AB_Ban", m, sumbu=(1, 0, 0)).bubut([(0, -0.03), (0.10, -0.03), (0.17, -0.07), (0.185, -0.07), (0.185, 0.07), (0.17, 0.07), (0.10, 0.03), (0, 0.03)], "AB_Kuning", m, sumbu=(1, 0, 0))
    k = pilih(t, 8, 11, 11)
    for i in range(k):  # sirip pertanian berbentuk V
        for s in (-1, 1):
            a = TAU * (i + (0.5 if s > 0 else 0)) / k
            r.kotak((s * 0.042, (R - 0.018) * math.cos(a), (R - 0.018) * math.sin(a)), (0.10, 0.030, 0.036), "AB_Ban", R=(math.degrees(a) + 90, 0, 0)) if t < DETAIL else r.gabung(Geo().kotak((0, 0, 0), (0.108, 0.028, 0.036), "AB_Ban", R=(0, 0, s * 28)), putar(math.degrees(a) - 90, 0, 0), (s * 0.040, (R - 0.018) * math.cos(a), (R - 0.018) * math.sin(a)))
    ms = mesh("Roda_Traktor", r)
    for s, w in ((-1, "L"), (1, "R")):
        objek("Wheel_" + w, ms, akar, (s * 0.36, 0, R), gerak="putar", sumbu="x", jari=R)


def mercusuar(t):
    akar = simpul("Mercusuar", jenis="bangunan", tinggi=33.5, tinggi_fokus=28.6, periode_kilat=5.0)
    g = Geo()
    n = pilih(t, 10, 24, 48)
    # karang dan pelataran
    rng = np.random.default_rng(2)
    a = np.linspace(0, TAU, pilih(t, 9, 18, 34), endpoint=False)
    P = np.array([np.c_[(r + rng.uniform(-0.5, 0.5, len(a)) * j) * np.cos(a), (r + rng.uniform(-0.5, 0.5, len(a)) * j) * np.sin(a), z + rng.uniform(-0.2, 0.2, len(a)) * j * (z > 0)] for r, z, j in ((9.2, 0.0, 1.2), (8.6, 0.7, 1.4), (7.6, 1.25, 1.2), (6.5, 1.6, 0.4))])
    g.kisi(P, "AB_Karang", tutup_v=True, balik=True)
    g.tambah(P[-1], [tuple(range(len(a)))], "AB_Karang")
    g.bubut([(6.0, 1.3), (6.0, 1.9), (0, 1.9)], "AB_Beton", n)
    z0 = 1.9
    H = 23.6
    jari = lambda z: 3.05 - 1.15 * (z / H) ** 0.85
    tk = 6
    for i in range(tk):
        k = pilih(t, 1, 2, 4)
        q = [(float(jari(H * (i + j / k) / tk)), H * (i + j / k) / tk) for j in range(k + 1)]
        g.bubut(q, ("AB_Putih", "AB_Merah")[i % 2], n, (0, 0, z0))
    g.bubut([(3.35, 0), (3.35, 0.5), (3.05, 0.7)], "AB_Beton", n, (0, 0, z0))
    # pintu dan jendela
    g.balok((-0.6, -3.25, z0 + 0.5), (0.6, -2.7, z0 + 2.8), "AB_Putih", 0.03 if t else 0).balok((-0.45, -3.30, z0 + 0.5), (0.45, -3.2, z0 + 2.6), "AB_Biru").balok((-0.9, -3.95, z0), (0.9, -3.1, z0 + 0.25), "AB_Beton").balok((-0.75, -3.6, z0 + 0.25), (0.75, -3.1, z0 + 0.5), "AB_Beton")
    for i, z in enumerate((5.6, 9.6, 13.4, 17.2, 20.8)):
        az = math.radians(-90 + (0, 90, 180, 270, 0)[i])
        r = float(jari(z))
        c = A(r * math.cos(az), r * math.sin(az), z0 + z)
        R = putar(0, 0, math.degrees(az) + 90)
        o = Geo().balok((-0.42, -0.10, -0.62), (0.42, 0.25, 0.62), "AB_Putih").balok((-0.30, -0.12, -0.50), (0.30, 0.1, 0.50), "AB_Kaca")
        g.gabung(o, R, c)
    # galeri
    zt = z0 + H
    g.bubut([(1.9, -0.9), (2.7, -0.15), (2.95, 0.0), (2.95, 0.22), (0, 0.22)], "AB_Beton", n, (0, 0, zt))
    q = np.linspace(0, TAU, pilih(t, 10, 18, 30), endpoint=False)
    reling(g, t, np.c_[2.82 * np.cos(q), 2.82 * np.sin(q), np.full(len(q), zt + 0.22)], 1.1, 3, 0.75, "AB_Merah", tutup=True)
    # ruang lampu
    g.bubut([(1.45, 0.22), (1.45, 1.1), (1.6, 1.1), (1.6, 1.25), (0.0, 1.25)], "AB_Putih", n, (0, 0, zt))
    m = pilih(t, 8, 12, 12)
    rr = 1.45
    ang = TAU * np.arange(m) / m
    g.kisi(np.array([np.c_[rr * np.cos(ang), rr * np.sin(ang), np.full(m, zt + z)] for z in (1.25, 3.55)]), "BG_Kaca_Bening", tutup_v=True, balik=True)
    for u in ang:
        g.batang((rr * math.cos(u), rr * math.sin(u), zt + 1.25), (rr * math.cos(u), rr * math.sin(u), zt + 3.55), 0.07, 0.07, "AB_Merah")
    if t:
        for z in (2.0, 2.8):
            g.pipa(np.c_[rr * np.cos(ang), rr * np.sin(ang), np.full(m, zt + z)], 0.025, "AB_Merah", 4, tutup=True)
    g.bubut([(1.75, 3.5), (1.78, 3.6), (1.55, 4.0), (1.0, 4.65), (0.3, 5.0), (0.26, 5.25), (0.34, 5.45), (0.2, 5.65), (0.05, 5.75), (0.03, 7.0), (0, 7.0)], "AB_Merah", n, (0, 0, zt)).bubut([(0, 3.5), (1.75, 3.5)], "AB_Putih", n, (0, 0, zt))
    g.silinder((0, 0, zt + 1.25), (0, 0, zt + 1.75), 0.35, "AB_Abu", pilih(t, 8, 12, 24))
    # rumah penjaga
    for m_ in (muka_semua(g, t, persegi(-2.6, 2.4, 2.6, 5.2), z0) if t else ()):
        pass
    objek("Menara", g, akar)
    p = simpul("Lampu_Putar", akar, (0, 0, zt + 2.45), gerak="putar", sumbu="z", rpm=6.0, fungsi="lampu_suar")
    l = Geo()
    for s in (-1, 1):  # lensa Fresnel dua muka: gelang bertingkat
        k = pilih(t, 2, 4, 8)
        l.bubut([(0.62, 0.0), *[x for i in range(k) for x in ((0.62 * (1 - i / k), 0.10 + 0.20 * i / k), (0.62 * (1 - i / k) - 0.02, 0.13 + 0.20 * i / k + 0.05))], (0, 0.36)], "BG_Kaca_Bening", pilih(t, 10, 18, 36), (0, s * 0.18, 0), (0, s, 0))
    l.bola((0, 0, 0), 0.20, "KP_Lampu", 14, 8).silinder((0, 0, -0.75), (0, 0, -0.6), 0.55, "AB_Abu", pilih(t, 8, 14, 28)).balok((-0.68, -0.05, -0.7), (-0.62, 0.05, 0.6), "AB_Abu").balok((0.62, -0.05, -0.7), (0.68, 0.05, 0.6), "AB_Abu")
    objek("Lensa", l, p)
    k = Geo()
    for s in (-1, 1):
        k.bubut([(0.45, 0.6), (1.75, 11.0)], "AB_Berkas", pilih(t, 8, 16, 28), sumbu=(0, s, 0))
    objek("Berkas", k, p, fungsi="berkas_malam")


def dermaga(t):
    """Potongan dermaga 36 x 26 m di atas tiang pancang; tepi laut di x = 0 (laut di +X). Dasar laut di z = 0."""
    zd, za = 11.6, 9.0
    akar = simpul("Dermaga", jenis="pelabuhan", muka_dek=zd, muka_air=za, kedalaman=9.0, rel_laut=-3.0, rel_darat=-21.2)
    g = Geo()
    L, W = 18.0, 26.0
    b = 0.03 if t == DETAIL else 0
    g.balok((-W, -L, zd - 0.45), (0, L, zd), "AB_Beton", b)
    for x in (-2.2, -8.5, -15.0, -21.5):
        g.balok((x - 0.6, -L, zd - 1.35), (x + 0.6, L, zd - 0.45), "AB_Beton")
        for y in np.arange(-L + 3, L, 6.0):
            g.silinder((x, y, 0), (x, y, zd - 1.35), 0.45, "AB_Beton", pilih(t, 7, 12, 22))
    # lereng batu di bawah dek
    g.lempeng([(-W, 0), (-9.0, 0), (-19.0, 7.4), (-W, 7.4)], -L, L, "AB_Karang", "xz")
    g.balok((-W, -L, 7.4), (-W + 0.6, L, zd - 0.45), "AB_Beton")
    # rel derek
    for x in (-3.0, -21.2):
        g.balok((x - 0.32, -L, zd - 0.01), (x + 0.32, L, zd + 0.012), "AB_Hitam").balok((x - 0.05, -L, zd + 0.012), (x + 0.05, L, zd + 0.06), "AB_Abu")
    # tepi, bolder, dapra
    g.balok((-0.5, -L, zd), (0, L, zd + 0.28), "AB_Kuning", b)
    for i, y in enumerate(np.arange(-L + 4.5, L, 9.0)):
        bolder(g, t, (-1.25, y, zd), 1.5, "AB_Hitam", ganda=False)
        g.balok((0.0, y - 1.1, zd - 3.4), (0.35, y + 1.1, zd - 0.2), "AB_Beton")
        for z in (zd - 2.7, zd - 1.0):
            g.silinder((0.3, y, z), (1.15, y, z), 0.52, "AB_Ban", pilih(t, 8, 14, 28))
        g.balok((1.15, y - 1.0, zd - 3.6), (1.40, y + 1.0, zd - 0.1), "AB_Hitam", b)
        g.balok((1.40, y - 0.95, zd - 3.55), (1.45, y + 0.95, zd - 0.15), "AB_Biru")
    for y in (0.0,):  # tangga ke air
        for d in (-0.25, 0.25):
            g.balok((0.05, y + d - 0.03, 6.5), (0.14, y + d + 0.03, zd + 0.28), "AB_Kuning")
        for z in np.arange(6.8, zd, pilih(t, 1.2, 0.6, 0.35)):
            g.balok((0.05, y - 0.25, z), (0.13, y + 0.25, z + 0.04), "AB_Kuning")
    # marka lajur
    for x in (-6.2, -10.0, -13.8, -17.6):
        for y in np.arange(-L + 0.8, L - 1, 4.0):
            g.balok((x - 0.08, y, zd), (x + 0.08, y + 2.4, zd + 0.006), "AB_Putih")
    if t:
        for x, y in ((-8.0, -9.0), (-15.8, 6.0)):
            g.balok((x - 0.5, y - 0.5, zd), (x + 0.5, y + 0.5, zd + 0.01), "AB_Hitam")
        # tiang lampu sorot
        g.balok((-24.6, -0.6, zd), (-23.4, 0.6, zd + 0.7), "AB_Beton").silinder((-24.0, 0, zd + 0.7), (-24.0, 0, zd + 22), 0.28, "AB_Abu", pilih(t, 6, 10, 18), 0.14)
        g.balok((-24.5, -1.6, zd + 21.6), (-23.5, 1.6, zd + 21.8), "AB_Abu")
        for y in (-1.3, -0.45, 0.45, 1.3):
            for s in (-1, 1):
                g.kotak((-24.0 + s * 0.6, y, zd + 22.1), (0.25, 0.6, 0.5), "KP_Lampu", 0.03, R=(0, s * 30, 0))
    objek("Dermaga", g, akar)
