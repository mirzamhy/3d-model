"""motor.py: skuter matik, bebek, dan sport telanjang.

Ukuran: matik 1877 x 669 x 1074, sumbu 1256, ban 80/90-14; bebek 1918 x 709 x 1101, ban 70/90-17 dan 80/90-17;
sport 2024 x 796 x 1083, sumbu 1298, ban 100/80-17 dan 130/70-17. Sudut kemudi 25,5-26,5 derajat.
"""
import math

import numpy as np

from roda_dua import *


def dasar(nama, warna, wb, rf, rr, caster, trail, massa, lebar, cat2=None):
    bahan("KT_Cat", warna, 0.16, 0.45, pernis=1.0)
    bahan("KT_Cat_Dua", cat2 or "#eef0f2", 0.22, 0.22, pernis=1.0)
    MAT["KT_Kaliper"]["warna"] = "#c49a3a" if "Sport" in nama else "#9aa0a6"
    akar = simpul(nama, None, jarak_sumbu=wb, jari_roda=rf, jari_roda_belakang=rr, caster=caster, trail=trail, massa=massa, belok_maks=40, lebar=lebar)
    tg = math.tan(math.radians(caster))
    sumbu = lambda z: wb / 2 + trail - z * tg  # y sumbu kemudi pada ketinggian z
    return akar, wb / 2, -wb / 2, sumbu


def pasang_roda_motor(akar, steer, lokal, t, yf, rf, wf, vf, yr, rr, wr, vr, caster, **k):
    dpn, blk = dict(k), dict(k)
    dpn.update(k.get("depan", {})), blk.update(k.get("belakang", {}))
    for d in (dpn, blk):
        d.pop("depan", 0), d.pop("belakang", 0)
    objek("Wheel_F", roda_motor(t, rf, wf, vf, **dpn), steer, lokal.titik((0, yf, rf)), rot=(-caster, 0, 0), sudut=40)
    h = simpul("Hub_R", akar, (0, yr, rr))
    objek("Wheel_R", roda_motor(t, rr, wr, vr, **blk), h, sudut=40)


def kaliper(g, t, c, x, a, r=0.105):
    """Kaliper rem di sudut a (derajat) pada piringan berpusat c."""
    a = math.radians(a)
    p = (x, c[0] + r * math.cos(a), c[1] + r * math.sin(a))
    g.kotak(p, (0.05, 0.075, 0.05), "KT_Kaliper" if t == DETAIL else "KT_Besi_Hitam", 0.012 if t else 0, R=(math.degrees(a) - 90, 0, 0))
    if t == DETAIL:
        for d in (-0.02, 0.02):
            g.silinder((x + 0.024, p[1] + d * math.sin(a), p[2] - d * math.cos(a)), (x + 0.032, p[1] + d * math.sin(a), p[2] - d * math.cos(a)), 0.011, "KT_Krom", 10)


def lampu_ekor(g, t, c, s, mat="KT_Lampu_Merah"):
    g.bola(c, s, mat, pilih(t, 8, 14, 24), pilih(t, 4, 6, 10))


def sein(g, t, a, b, r=0.02):
    """Sein bertangkai: a = pangkal, b = ujung (sisi kanan; dicerminkan pemanggil)."""
    a, b = np.array(a, float), np.array(b, float)
    if t:
        g.silinder(a, b, 0.006, "KT_Plastik", 6)
    else:
        g.batang(a, b, 0.016, 0.016, "KT_Plastik")
    g.bola(b, (r * 1.25, r * 1.05, r), "KT_Lampu_Sein", pilih(t, 6, 10, 16), pilih(t, 4, 5, 8))


def pelat_motor(g, t, c, arah, miring, teks):
    q = Geo()
    pelat(q, (0, 0, 0), arah, t, "putih", teks, 0.275, 0.11)
    g.gabung(q, putar(miring, 0, 0), c)


def meteran(g, t, c, s, miring=50):
    """Panel meter menghadap pengendara."""
    q = Geo().lempeng(bulat(kotak2(s[0], s[1]), min(s) * 0.48, pilih(t, 1, 3, 6)), 0, 0.012, "KT_Kaca_Gelap")
    if t == DETAIL:
        q.lempeng(bulat(kotak2(s[0] * 0.84, s[1] * 0.80), min(s) * 0.36, 5), 0.010, 0.0125, "KT_Layar_Panel")
        a = np.radians(np.linspace(215, -35, 26))
        R = s[1] * 0.36
        for i, x in enumerate(a):
            q.kotak((R * math.cos(x), R * math.sin(x), 0.0125), (0.006 if i % 5 else 0.010, 0.0016, 0.001), "KT_Plat", R=(0, 0, math.degrees(x)))
        q.kotak((R * 0.3 * math.cos(2.2), R * 0.3 * math.sin(2.2), 0.0135), (R * 0.95, 0.0022, 0.0012), "KT_Lampu_Merah", R=(0, 0, math.degrees(2.2)))
    g.gabung(q, putar(miring, 0, 0), c)


# ------------------------------------------------------------------ matik
def motor_matik(t, warna="#1f6fd0", nama="Motor_Matik"):
    wb, rf, rr, c, tr = 1.256, 0.250, 0.259, 26.5, 0.085
    akar, yf, yr, sb = dasar(nama, warna, wb, rf, rr, c, tr, 90, 0.669)
    g, r = Geo(), 0.01 if t else 0
    # bodi belakang: atas berwarna, bawah hitam
    cangkang(g, [(-0.945, 0.765, 0.028, 0.02, 0.02), (-0.86, 0.742, 0.072, 0.036, 0.045), (-0.68, 0.692, 0.112, 0.058, 0.085), (-0.44, 0.632, 0.138, 0.080, 0.135), (-0.19, 0.562, 0.147, 0.112, 0.165), (-0.03, 0.500, 0.138, 0.150, 0.165), (0.055, 0.470, 0.108, 0.165, 0.150), (0.095, 0.455, 0.040, 0.130, 0.110)],
             lambda a: "KT_Cat" if -32 < a < 212 or a < -148 else "KT_Plastik", t, pangkat=(2.6, 2.3))
    cangkang(g, [(-0.30, 0.44, 0.115, 0.10, 0.075), (-0.10, 0.40, 0.142, 0.13, 0.115), (0.05, 0.385, 0.132, 0.20, 0.120), (0.10, 0.39, 0.106, 0.22, 0.125), (0.125, 0.39, 0.060, 0.20, 0.110)], "KT_Plastik", t, pangkat=(3.2, 2.6))
    # jok berundak
    cangkang(g, [(-0.775, 0.800, 0.052, 0.014, 0.03), (-0.69, 0.800, 0.110, 0.034, 0.048), (-0.52, 0.782, 0.134, 0.046, 0.055), (-0.36, 0.752, 0.140, 0.048, 0.055), (-0.18, 0.728, 0.140, 0.046, 0.052), (0.0, 0.712, 0.122, 0.040, 0.050), (0.085, 0.700, 0.082, 0.018, 0.036)], "KT_Jok_Hitam", t, pangkat=(2.8, 2.4))
    # pijakan kaki
    g.kotak((0, 0.215, 0.272), (0.335, 0.37, 0.045), "KT_Plastik", 0.018 if t else 0, 2).kotak((0, 0.17, 0.232), (0.21, 0.46, 0.065), "KT_Besi_Hitam", r)
    if t == DETAIL:
        for x in np.linspace(-0.13, 0.13, 9):
            g.kotak((x, 0.215, 0.296), (0.010, 0.27, 0.006), "KT_Karet", 0.002)
    # tameng depan
    D = Dada([(0.255, 0.352, 0.120, 0.015, 0.305, 0.0), (0.34, 0.366, 0.165, 0.030, 0.322, 0.01), (0.44, 0.392, 0.190, 0.055, 0.330, 0.03), (0.53, 0.462, 0.202, 0.105, 0.322, 0.04), (0.61, 0.535, 0.203, 0.150, 0.305, 0.05), (0.69, 0.555, 0.196, 0.170, 0.285, 0.05), (0.77, 0.522, 0.176, 0.150, 0.260, 0.05), (0.85, 0.440, 0.135, 0.095, 0.232, 0.04), (0.91, 0.352, 0.085, 0.045, 0.212, 0.02)])
    D.badan(g, t, "KT_Cat", "KT_Plastik")
    if t == SEDERHANA:
        D.tambal(g, [(0.635, 0.030, 0.105), (0.70, 0.040, 0.165), (0.755, 0.095, 0.158)], "KT_Lampu_Mati", t, 0.006)
    else:
        lensa = [(0.622, 0.022, 0.070), (0.655, 0.022, 0.125), (0.695, 0.030, 0.165), (0.735, 0.062, 0.168), (0.765, 0.112, 0.154)]
        D.tambal(g, lensa, "KT_Besi_Hitam", t, 0.0015)
        kecil = [(z, a + 0.007, b - 0.007) for z, a, b in lensa[1:-1]]
        D.tambal(g, [(0.640, 0.030, 0.080), *kecil, (0.755, 0.115, 0.145)], "KT_Lampu_Dalam", t, 0.0035)
        P, n = D.titik([0.062, 0.110], [0.668, 0.700], 0.004)
        for p, m, q in zip(P, n, (0.025, 0.021)):
            for s in (1, -1):
                S = np.array([s, 1, 1])
                g.bubut([(q, 0.0), (q * 1.02, 0.004), (q * 0.88, 0.005), (q * 0.72, 0.001), (0, 0.0)], "KT_Besi_Hitam", pilih(t, 8, 14, 24), p * S, m * S)
                g.bola(p * S + m * S * 0.001, q * 0.62, "KT_Lampu_Mati", 14, 7)
        D.tambal(g, [(0.648, 0.032, 0.100), (0.652, 0.032, 0.112)], "KT_Lampu", t, 0.0055, halus=False)
        D.tambal(g, [(0.637, 0.028, 0.082), *kecil, (0.758, 0.113, 0.149)], "KT_Mika", t, 0.011, dalam=0.009)
        D.tambal(g, [(0.772, 0.055, 0.125), (0.785, 0.045, 0.130), (0.797, 0.050, 0.112)], "KT_Lampu_Sein", t, 0.003)
        D.tambal(g, [(0.555, -0.05, 0.05), (0.585, -0.075, 0.075), (0.60, -0.06, 0.06)], "KT_Plastik", t, 0.002, dua=False)
        D.tambal(g, [(0.33, 0.055, 0.115), (0.42, 0.050, 0.140), (0.475, 0.075, 0.150)], "KT_Plastik", t, 0.002)
    if t == DETAIL:  # kait barang dan lubang kunci
        g.pipa(kurva([(0, 0.285, 0.70), (0, 0.262, 0.695), (0, 0.255, 0.675), (0, 0.268, 0.662)], 4), 0.006, "KT_Krom", 8)
        g.silinder((0.055, 0.275, 0.80), (0.055, 0.232, 0.81), 0.014, "KT_Mesin", 14)
    # mesin menyatu dengan lengan ayun
    n = pilih(t, 6, 10, 18)
    g.lempeng(kapsul2((yr, rr), 0.098, (-0.225, 0.315), 0.088, n), -0.165, -0.085, "KT_Besi_Hitam", "yz", tumpul=0.014 if t else 0)
    if t:
        g.lempeng(kapsul2((yr + 0.02, rr + 0.004), 0.062, (-0.23, 0.315), 0.058, n), -0.172, -0.16, "KT_Mesin", "yz", tumpul=0.004)
    g.kotak((-0.005, -0.18, 0.315), (0.17, 0.24, 0.19), "KT_Mesin", 0.03 if t else 0, 2).batang((0, -0.08, 0.31), (0, 0.055, 0.325), 0.12, 0.12, "KT_Mesin", 0.01 if t else 0)
    if t:
        for y in np.arange(-0.06, 0.03, 0.018):
            g.kotak((0, y, 0.316), (0.145, 0.006, 0.142), "KT_Mesin", 0.002)
    g.batang((0.085, -0.10, 0.30), (0.085, yr, rr), 0.05, 0.03, "KT_Mesin", r)
    # knalpot
    g.pipa(kurva([(0.03, 0.04, 0.265), (0.06, 0.0, 0.205), (0.10, -0.18, 0.185), (0.135, -0.40, 0.235)], pilih(t, 2, 4, 8)), 0.0155, "KT_Knalpot_Hitam", pilih(t, 6, 8, 12))
    cangkang(g, [(-0.955, 0.418, 0.040, 0.045, 0.045), (-0.93, 0.411, 0.050, 0.055, 0.055), (-0.70, 0.345, 0.052, 0.060, 0.062), (-0.48, 0.283, 0.046, 0.052, 0.055), (-0.40, 0.25, 0.026, 0.028, 0.028)], "KT_Knalpot_Hitam", t, pangkat=(2.4, 2.4), x=0.158)
    if t:
        cangkang(g, [(-0.90, 0.420, 0.012, 0.026, 0.026), (-0.70, 0.362, 0.016, 0.034, 0.034), (-0.53, 0.312, 0.012, 0.024, 0.024)], "KT_Knalpot", t, pangkat=(3, 3), x=0.202)
        g.silinder((0.158, -0.948, 0.417), (0.158, -0.985, 0.428), 0.015, "KT_Knalpot", 12)
        if t == DETAIL:
            g.silinder((0.158, -0.975, 0.425), (0.158, -0.987, 0.429), 0.012, "KT_Karet", 12)
    peredam(g, t, (-0.115, yr - 0.035, rr + 0.06), (-0.108, -0.50, 0.60), 0.029, "KT_Lampu_Merah" if t == DETAIL else "KT_Krom")
    # ekor: lampu, sein, sepatbor, pelat, pegangan
    lampu_ekor(g, t, (0, -0.905, 0.752), (0.080, 0.052, 0.026))
    e = Geo()
    sein(e, t, (0.05, -0.90, 0.735), (0.095, -0.905, 0.735), 0.019)
    g.gabung(e.cermin())
    sp = Geo().lempeng(bulat([(-0.075, 0.0), (0.075, 0.0), (0.066, -0.33), (-0.066, -0.33)], 0.02, pilih(t, 0, 2, 4)), 0, 0.007, "KT_Plastik", "xz")
    g.gabung(sp, putar(-24, 0, 0), (0, -0.865, 0.725))
    pelat_motor(g, t, (0, -0.952, 0.562), -1, -24, "L 2204 KT")
    spatbor_motor(g, (yr, rr), rr + 0.022, 60, 168, 0.055, "KT_Plastik", t, 0.03)
    g.pipa(kurva([(0.096, -0.60, 0.752), (0.118, -0.74, 0.792), (0.098, -0.885, 0.825), (0, -0.925, 0.832), (-0.098, -0.885, 0.825), (-0.118, -0.74, 0.792), (-0.096, -0.60, 0.752)], pilih(t, 2, 4, 8)), 0.0115, "KT_Mesin", pilih(t, 5, 8, 12))
    if t:  # pijakan pembonceng
        for s in (1, -1):
            g.batang((s * 0.13, -0.30, 0.315), (s * 0.205, -0.315, 0.32), 0.028, 0.018, "KT_Karet", 0.006)
    objek("Bodi", g, akar, sudut=40)
    # kemudi
    st, lk = kemudi(akar, (sb(0.80), 0.80), c)
    k = Geo()
    tp = 0.40
    garpu(k, t, (yf - tp * math.sin(math.radians(c)), rf + tp * math.cos(math.radians(c))), (yf, rf), 0.072, 0.0145, 0.020)
    spatbor_motor(k, (yf, rf), rf + 0.032, 26, 170, 0.066, "KT_Cat", t, 0.05)
    k.kotak((0, sb(0.56) + 0.035, 0.565), (0.17, 0.06, 0.03), "KT_Besi_Hitam", r)
    k.silinder((0, sb(0.56), 0.56), (0, sb(0.96), 0.96), 0.02, "KT_Besi_Hitam", pilih(t, 6, 8, 12))
    y0 = sb(0.955)
    b = Geo().bola((0, 0, 0), 1, "KT_Cat", pilih(t, 10, 18, 30), pilih(t, 6, 10, 16)).rakit()
    b.V[0] = np.sign(b.V[0]) * np.abs(b.V[0]) ** 0.78 * [0.165, 0.074, 0.058]
    b.V[0][:, 1] -= 0.10 * (np.abs(b.V[0][:, 0]) / 0.165) ** 2 * 0.5
    k.gabung(b, putar(-14, 0, 0), (0, y0 + 0.018, 0.962))
    meteran(k, t, (0, y0 - 0.016, 1.000), (0.165, 0.075), 32)
    setang(k, t, [(0, y0, 0.965), (0.13, y0 - 0.012, 0.972), (0.22, y0 - 0.052, 0.985), (0.325, y0 - 0.092, 0.972)])
    spion_motor(k, t, 0.205, y0 - 0.045, 0.985)
    if t:
        kaliper(k, t, (yf, rf), 0.056, 140)
    objek("Kemudi", lk(k), st, sudut=40)
    pasang_roda_motor(akar, st, lk, t, yf, rf, 0.080, 0.180, yr, rr, 0.090, 0.180, c, gaya="ganda", jari=5, mat="KT_Velg_Gelap", depan=dict(cakram=0.095), belakang=dict(cakram=0, tromol=True))
    standar(akar, t, "Standar_Samping", np.array((-0.105, 0.02, 0.235)), [(-0.105, 0.02, 0.235), (-0.135, 0.055, 0.12), (-0.175, 0.075, 0.004)], -82)
    standar(akar, t, "Standar_Tengah", np.array((0.0, -0.21, 0.205)), [(0.085, -0.21, 0.205), (0.105, -0.27, 0.12), (0.125, -0.42, 0.115)], 62, 0.011, True)
    return akar


# ------------------------------------------------------------------ mesin mendatar bebek
def mesin_bebek(g, t, y, z):
    n, q = pilih(t, 8, 16, 30), 0.012 if t else 0
    g.silinder((-0.115, y, z), (0.115, y, z), 0.098, "KT_Mesin", n, tumpul=q)
    g.kotak((0, y - 0.10, z + 0.01), (0.19, 0.20, 0.15), "KT_Mesin", 0.03 if t else 0, 2)
    g.silinder((0.10, y - 0.115, z + 0.005), (0.128, y - 0.115, z + 0.005), 0.062, "KT_Mesin", n, tumpul=q * 0.6)
    g.batang((0, y + 0.06, z + 0.012), (0, y + 0.27, z + 0.05), 0.115, 0.115, "KT_Mesin", q)
    if t:
        for f in np.linspace(0.12, 0.24, pilih(t, 0, 5, 9)):
            g.kotak((0, y + f, z + 0.012 + f * 0.18), (0.142, 0.0055, 0.142), "KT_Mesin", 0.0015, R=(10, 0, 0))
        g.kotak((0, y + 0.285, z + 0.055), (0.10, 0.03, 0.10), "KT_Mesin", 0.012, R=(10, 0, 0))
        g.silinder((0.12, y, z), (0.132, y, z), 0.062, "KT_Besi_Hitam", n)
        g.silinder((-0.132, y, z), (-0.115, y, z), 0.085, "KT_Mesin", n, tumpul=0.006)
    if t == DETAIL:
        for s in (1, -1):
            for i in range(7):
                a = i * TAU / 7
                g.silinder((s * 0.118, y + 0.086 * math.cos(a), z + 0.086 * math.sin(a)), (s * 0.124, y + 0.086 * math.cos(a), z + 0.086 * math.sin(a)), 0.006, "KT_Baja", 6)
        g.pipa(kurva([(0.03, y + 0.16, z + 0.11), (0.03, y + 0.10, z + 0.19), (0.02, y - 0.02, z + 0.2)], 5), 0.017, "KT_Karet", 8)


def motor_bebek(t, warna="#c9202c", nama="Motor_Bebek"):
    wb, rf, rr, c, tr = 1.242, 0.279, 0.288, 26.5, 0.072
    akar, yf, yr, sb = dasar(nama, warna, wb, rf, rr, c, tr, 106, 0.709)
    g, r = Geo(), 0.008 if t else 0
    # ekor sampai rangka tengah
    cangkang(g, [(-0.915, 0.822, 0.018, 0.012, 0.012), (-0.82, 0.790, 0.056, 0.028, 0.040), (-0.64, 0.726, 0.092, 0.044, 0.070), (-0.44, 0.652, 0.112, 0.055, 0.092), (-0.24, 0.572, 0.114, 0.062, 0.100), (-0.05, 0.496, 0.098, 0.070, 0.090), (0.09, 0.452, 0.066, 0.070, 0.062)],
             lambda a: "KT_Cat" if -40 < a < 220 or a < -140 else "KT_Plastik", t, pangkat=(2.7, 2.3))
    if t:  # garis kontras di sisi
        e = Geo()
        cangkang(e, [(-0.74, 0.735, 0.010, 0.010, 0.010), (-0.50, 0.660, 0.012, 0.020, 0.020), (-0.24, 0.560, 0.012, 0.026, 0.026), (0.0, 0.468, 0.010, 0.010, 0.010)], "KT_Cat_Dua", t, n=pilih(t, 6, 8, 14), pangkat=(2.5, 2.5))
        V = e.rakit().V[0]
        w = nilai([(-0.82, 0.056), (-0.64, 0.092), (-0.44, 0.112), (-0.24, 0.114), (-0.05, 0.098), (0.09, 0.066)], V[:, 1])
        V[:, 0] = V[:, 0] * 0.35 + w - 0.001
        g.gabung(e.cermin())
    cangkang(g, [(-0.755, 0.838, 0.045, 0.010, 0.026), (-0.66, 0.830, 0.098, 0.028, 0.042), (-0.50, 0.800, 0.122, 0.040, 0.050), (-0.32, 0.765, 0.128, 0.044, 0.052), (-0.14, 0.735, 0.118, 0.042, 0.052), (-0.01, 0.712, 0.088, 0.030, 0.045), (0.035, 0.695, 0.050, 0.010, 0.028)], "KT_Jok_Hitam", t, pangkat=(2.8, 2.4))
    # bawah jok sampai rangka: penutup hitam
    cangkang(g, [(-0.18, 0.62, 0.080, 0.08, 0.06), (-0.04, 0.60, 0.082, 0.09, 0.07), (0.02, 0.585, 0.066, 0.09, 0.07)], "KT_Plastik", t, pangkat=(3, 2.5))
    # batang tengah dari jok ke komstir
    cangkang(g, [(-0.02, 0.485, 0.066, 0.055, 0.060), (0.10, 0.488, 0.058, 0.050, 0.065), (0.195, 0.565, 0.055, 0.050, 0.075), (0.245, 0.690, 0.056, 0.050, 0.075), (0.255, 0.830, 0.052, 0.040, 0.050)], "KT_Plastik", t, pangkat=(3, 2.6))
    # sayap (tameng kaki)
    D = Dada([(0.165, 0.262, 0.100, 0.020, 0.235, 0.0), (0.24, 0.282, 0.150, 0.040, 0.240, 0.0), (0.36, 0.305, 0.190, 0.065, 0.240, 0.01), (0.48, 0.345, 0.205, 0.095, 0.238, 0.02), (0.60, 0.425, 0.192, 0.140, 0.242, 0.03), (0.69, 0.455, 0.150, 0.140, 0.238, 0.03), (0.78, 0.395, 0.098, 0.080, 0.222, 0.02), (0.86, 0.320, 0.062, 0.035, 0.205, 0.01)])
    D.badan(g, t, "KT_Cat", "KT_Plastik")
    D.tambal(g, [(0.655, 0.045, 0.085), (0.685, 0.040, 0.120), (0.715, 0.070, 0.112)], "KT_Lampu_Sein", t, pilih(t, 0.009, 0.004, 0.003))
    if t:  # sirip hitam di tengah, garis putih mengikuti tepi luar
        D.tambal(g, [(0.205, -0.040, 0.040), (0.36, -0.062, 0.062), (0.50, -0.048, 0.048), (0.60, -0.018, 0.018)], "KT_Plastik", t, 0.002, dua=False)
        D.tambal(g, [(0.26, 0.108, 0.124), (0.36, 0.130, 0.160), (0.48, 0.140, 0.176), (0.585, 0.140, 0.160)], "KT_Cat_Dua", t, 0.0025)
    mesin_bebek(g, t, 0.0, 0.300)
    # knalpot krom
    n = pilih(t, 6, 10, 16)
    g.pipa(kurva([(0.02, 0.245, 0.29), (0.05, 0.235, 0.215), (0.10, 0.06, 0.185), (0.125, -0.22, 0.200), (0.140, -0.42, 0.262)], pilih(t, 2, 4, 8)), 0.0155, "KT_Knalpot", n)
    a, b = np.array((0.145, -0.42, 0.262)), np.array((0.158, -0.865, 0.452))
    d = b - a
    g.bubut([(0.016, 0), (0.040, 0.05), (0.047, 0.07), (0.047, np.linalg.norm(d) - 0.03), (0.043, np.linalg.norm(d) - 0.012), (0.030, np.linalg.norm(d)), (0.016, np.linalg.norm(d)), (0.016, np.linalg.norm(d) + 0.03), (0, np.linalg.norm(d) + 0.028)], "KT_Knalpot", pilih(t, 8, 16, 30), a, d)
    if t:
        for f in (0.2, 0.86):
            g.silinder(a + d * f, a + d * (f + 0.03), 0.0485, "KT_Besi_Hitam", pilih(t, 8, 16, 30))
    # lengan ayun, peredam, rantai
    for s in (1, -1):
        g.batang((s * 0.085, -0.12, 0.315), (s * 0.085, yr - 0.03, rr), 0.026, 0.045, "KT_Besi_Hitam", r)
        peredam(g, t, (s * 0.098, yr + 0.045, rr + 0.055), (s * 0.095, -0.44, 0.61), 0.025)
    if t:
        g.lempeng(kapsul2((yr, rr), 0.088, (-0.11, 0.305), 0.050, pilih(t, 5, 8, 14)), -0.083, -0.050, "KT_Plastik", "yz", tumpul=0.006)
        gir(g, t, (yr, rr), 0.075, -0.06)
    # ekor
    lampu_ekor(g, t, (0, -0.835, 0.762), (0.055, 0.052, 0.030))
    e = Geo()
    sein(e, t, (0.045, -0.82, 0.748), (0.085, -0.83, 0.744), 0.018)
    g.gabung(e.cermin())
    sp = Geo().lempeng(bulat([(-0.070, 0.0), (0.070, 0.0), (0.060, -0.33), (-0.060, -0.33)], 0.02, pilih(t, 0, 2, 4)), 0, 0.007, "KT_Plastik", "xz")
    g.gabung(sp, putar(-26, 0, 0), (0, -0.79, 0.745))
    pelat_motor(g, t, (0, -0.880, 0.585), -1, -26, "L 5410 KT")
    spatbor_motor(g, (yr, rr), rr + 0.025, 42, 150, 0.055, "KT_Plastik", t, 0.03)
    g.pipa(kurva([(0.088, -0.56, 0.775), (0.108, -0.70, 0.828), (0.088, -0.83, 0.862), (0, -0.862, 0.868), (-0.088, -0.83, 0.862), (-0.108, -0.70, 0.828), (-0.088, -0.56, 0.775)], pilih(t, 2, 4, 8)), 0.0105, "KT_Mesin", pilih(t, 5, 8, 12))
    # pijakan kaki depan dan belakang, tuas persneling
    g.silinder((-0.20, 0.02, 0.215), (0.20, 0.02, 0.215), 0.009, "KT_Besi_Hitam", 8)
    for s in (1, -1):
        g.silinder((s * 0.135, 0.02, 0.222), (s * 0.235, 0.02, 0.222), 0.0155, "KT_Karet", pilih(t, 6, 8, 14))
        if t:
            g.batang((s * 0.10, -0.32, 0.335), (s * 0.205, -0.34, 0.34), 0.026, 0.018, "KT_Karet", 0.006)
    if t:
        g.pipa([(-0.14, 0.12, 0.235), (-0.145, -0.02, 0.25), (-0.14, -0.13, 0.225)], 0.006, "KT_Baja", 6)
        g.pipa(kurva([(0.135, -0.04, 0.235), (0.145, 0.08, 0.205), (0.15, 0.14, 0.222)], 4), 0.006, "KT_Baja", 6)
    objek("Bodi", g, akar, sudut=40)
    # kemudi
    st, lk = kemudi(akar, (sb(0.80), 0.80), c)
    k = Geo()
    S, C = math.sin(math.radians(c)), math.cos(math.radians(c))
    garpu(k, t, (yf - 0.46 * S, rf + 0.46 * C), (yf, rf), 0.070, 0.0135, 0.0185)
    spatbor_motor(k, (yf, rf), rf + 0.034, 18, 160, 0.060, "KT_Cat", t, 0.05)
    k.kotak((0, yf - 0.40 * S, rf + 0.40 * C), (0.17, 0.05, 0.03), "KT_Besi_Hitam", r, R=(c, 0, 0))
    k.silinder((0, sb(0.62), 0.62), (0, sb(0.96), 0.96), 0.02, "KT_Besi_Hitam", pilih(t, 6, 8, 12))
    y0 = sb(0.965)
    b = Geo().bola((0, 0, 0), 1, "KT_Cat", pilih(t, 10, 18, 32), pilih(t, 6, 10, 18)).rakit()
    b.V[0] = np.sign(b.V[0]) * np.abs(b.V[0]) ** 0.80 * [0.138, 0.112, 0.086]
    k.gabung(b, putar(-16, 0, 0), (0, y0 + 0.050, 0.972))
    # lampu depan di batok
    L = Geo().bola((0, 0, 0), 1, pilih(t, "KT_Lampu_Mati", "KT_Lampu_Dalam"), pilih(t, 10, 18, 32), pilih(t, 6, 10, 18)).rakit()
    L.V[0] = np.sign(L.V[0]) * np.abs(L.V[0]) ** 0.76 * [0.108, 0.075, 0.058]
    k.gabung(L, putar(-14, 0, 0), (0, y0 + 0.098, 0.962))
    if t:
        k.gabung(Geo().bubut([(0.040, 0.0), (0.041, 0.004), (0.036, 0.005), (0.022, -0.002), (0, -0.002)], "KT_Reflektor", pilih(t, 8, 16, 28), sumbu=(0, 1, -0.16)).bola((0, 0.001, 0), 0.014, "KT_Lampu_Mati", 14, 7), geser=(0, y0 + 0.1735, 0.950))
        for s in (1, -1):  # garis pemisah sein di sudut lensa
            k.gabung(Geo().bola((0, 0, 0), (0.026, 0.020, 0.020), "KT_Lampu_Sein", 14, 7), geser=(s * 0.080, y0 + 0.140, 0.952))
        q = Dada([(1.005, y0 + 0.135, 0.090, 0.05, y0 + 0.10, 0.0), (1.045, y0 + 0.105, 0.086, 0.05, y0 + 0.075, 0.0), (1.095, y0 + 0.055, 0.060, 0.03, y0 + 0.04, 0.0)])
        q.badan(k, t, "KT_Kaca_Gelap", "KT_Kaca_Gelap", ruas=8, baris=6)
    meteran(k, t, (0, y0 - 0.024, 1.030), (0.150, 0.085), 36)
    setang(k, t, [(0, y0, 0.972), (0.13, y0 - 0.012, 0.978), (0.23, y0 - 0.062, 0.982), (0.345, y0 - 0.112, 0.960)])
    spion_motor(k, t, 0.205, y0 - 0.045, 0.985)
    if t:
        kaliper(k, t, (yf, rf), 0.056, 150)
        k.pipa(kurva([(0.066, yf - 0.03, rf + 0.14), (0.085, yf - 0.14, rf + 0.28), (0.05, sb(0.7) + 0.03, 0.70), (0.03, y0 + 0.02, 0.93)], pilih(t, 2, 4, 8)), 0.004, "KT_Karet", 6)
    objek("Kemudi", lk(k), st, sudut=40)
    pasang_roda_motor(akar, st, lk, t, yf, rf, 0.070, 0.2159, yr, rr, 0.080, 0.2159, c, gaya="palang", jari=6, mat="KT_Velg_Gelap", depan=dict(cakram=0.11), belakang=dict(cakram=0, tromol=True))
    standar(akar, t, "Standar_Samping", np.array((-0.105, 0.0, 0.225)), [(-0.105, 0.0, 0.225), (-0.145, 0.04, 0.11), (-0.185, 0.06, 0.004)], -80)
    standar(akar, t, "Standar_Tengah", np.array((0.0, -0.16, 0.225)), [(0.080, -0.16, 0.225), (0.100, -0.23, 0.13), (0.120, -0.38, 0.135)], 58, 0.011, True)
    return akar


# ------------------------------------------------------------------ sport
def motor_sport(t, warna="#1b1d20", nama="Motor_Sport", aksen="#d3222c"):
    wb, rf, rr, c, tr = 1.298, 0.296, 0.307, 25.5, 0.098
    akar, yf, yr, sb = dasar(nama, warna, wb, rf, rr, c, tr, 136, 0.796, aksen)
    g, r = Geo(), 0.01 if t else 0
    # tangki
    cangkang(g, [(-0.165, 0.742, 0.070, 0.045, 0.060), (-0.10, 0.765, 0.100, 0.066, 0.090), (0.0, 0.800, 0.132, 0.100, 0.115), (0.12, 0.822, 0.150, 0.118, 0.130), (0.235, 0.820, 0.142, 0.110, 0.125), (0.325, 0.798, 0.105, 0.078, 0.095), (0.365, 0.778, 0.058, 0.040, 0.050)], "KT_Cat", t, pangkat=(2.9, 2.3))
    if t:
        g.silinder((0, 0.13, 0.934), (0, 0.13, 0.946), 0.042, "KT_Baja", pilih(t, 8, 18, 30), tumpul=0.004)
        g.silinder((0, 0.13, 0.944), (0, 0.13, 0.949), 0.020, "KT_Krom", 16)
    # sayap tangki (shroud)
    e = Geo()
    cangkang(e, [(0.02, 0.695, 0.010, 0.012, 0.012), (0.14, 0.700, 0.024, 0.060, 0.060), (0.28, 0.692, 0.030, 0.098, 0.085), (0.40, 0.690, 0.026, 0.092, 0.062), (0.495, 0.705, 0.010, 0.030, 0.020)], "KT_Cat_Dua", t, n=pilih(t, 6, 12, 22), pangkat=(3.0, 2.6), x=0.152)
    if t:
        cangkang(e, [(0.10, 0.662, 0.006, 0.006, 0.006), (0.24, 0.652, 0.008, 0.020, 0.020), (0.37, 0.660, 0.008, 0.018, 0.018), (0.44, 0.674, 0.005, 0.005, 0.005)], "KT_Cat", t, n=pilih(t, 6, 8, 14), x=0.180)
    # rangka delta
    p = kurva([(0.045, 0.335, 0.800), (0.100, 0.215, 0.705), (0.122, 0.02, 0.585), (0.118, -0.150, 0.470), (0.095, -0.200, 0.345)], pilih(t, 2, 4, 8))
    e.sapu(bulat(kotak2(0.030, 0.075), 0.010, pilih(t, 0, 1, 3)) if t else kotak2(0.030, 0.075), p, "KT_Besi_Hitam", atas=(0, 0, 1))
    e.pipa(kurva([(0.075, -0.13, 0.55), (0.085, -0.45, 0.70), (0.060, -0.80, 0.83)], pilih(t, 2, 4, 6)), 0.012, "KT_Besi_Hitam", pilih(t, 5, 8, 12))
    # penutup samping bawah jok
    cangkang(e, [(-0.33, 0.655, 0.008, 0.012, 0.012), (-0.22, 0.655, 0.016, 0.055, 0.055), (-0.08, 0.640, 0.018, 0.070, 0.055), (0.03, 0.660, 0.008, 0.02, 0.02)], "KT_Plastik", t, n=pilih(t, 6, 10, 18), x=0.112)
    # lengan ayun kotak
    e.sapu(kotak2(0.032, 0.062), kurva([(0.075, -0.195, 0.415), (0.105, -0.36, 0.385), (0.112, yr - 0.02, rr)], pilih(t, 2, 4, 6)), "KT_Mesin" if t else "KT_Besi_Hitam", np.linspace(1.15, 0.82, pilih(t, 2, 4, 6) * 2 + 1))
    e.silinder((0.085, yr, rr), (0.135, yr, rr), 0.020, "KT_Baja", pilih(t, 6, 10, 16))
    e.batang((0.10, -0.17, 0.30), (0.205, -0.185, 0.305), 0.03, 0.02, "KT_Mesin", 0.006 if t else 0)
    if t:
        e.batang((0.10, -0.46, 0.47), (0.20, -0.475, 0.475), 0.028, 0.018, "KT_Karet", 0.006).batang((0.108, -0.46, 0.47), (0.114, -0.22, 0.40), 0.020, 0.012, "KT_Mesin", 0.004)
        e.lempeng(bulat([(-0.10, 0.33), (-0.23, 0.30), (-0.25, 0.40), (-0.16, 0.44)], 0.02, 3), 0.112, 0.120, "KT_Mesin", "yz")
    g.gabung(e.cermin())
    # jok dan ekor
    cangkang(g, [(-0.845, 0.902, 0.050, 0.014, 0.026), (-0.72, 0.880, 0.090, 0.028, 0.040), (-0.56, 0.846, 0.108, 0.032, 0.045), (-0.44, 0.805, 0.126, 0.034, 0.050), (-0.28, 0.785, 0.120, 0.034, 0.052), (-0.15, 0.790, 0.080, 0.032, 0.050), (-0.095, 0.800, 0.045, 0.012, 0.030)], "KT_Jok_Hitam", t, pangkat=(2.8, 2.4))
    cangkang(g, [(-1.005, 0.930, 0.016, 0.010, 0.010), (-0.90, 0.898, 0.050, 0.022, 0.030), (-0.70, 0.838, 0.084, 0.030, 0.050), (-0.48, 0.768, 0.108, 0.036, 0.064), (-0.28, 0.715, 0.108, 0.040, 0.066), (-0.13, 0.690, 0.076, 0.040, 0.050)],
             lambda a: "KT_Cat_Dua" if -30 < a < 210 or a < -150 else "KT_Plastik", t, pangkat=(2.8, 2.3))
    # mesin tegak
    n, q = pilih(t, 8, 18, 32), 0.012 if t else 0
    g.kotak((0, -0.02, 0.345), (0.23, 0.34, 0.185), "KT_Mesin", 0.04 if t else 0, 2).kotak((0, -0.06, 0.45), (0.17, 0.18, 0.09), "KT_Mesin", 0.02 if t else 0)
    for x, y, z, R in ((0.118, 0.055, 0.335, 0.085), (0.118, -0.090, 0.355, 0.060), (-0.118, 0.055, 0.335, 0.078), (-0.118, -0.095, 0.345, 0.055)):
        s = np.sign(x)
        g.silinder((x - s * 0.02, y, z), (x + s * 0.028, y, z), R, "KT_Mesin", n, tumpul=q)
        if t == DETAIL:
            g.silinder((x + s * 0.026, y, z), (x + s * 0.031, y, z), R * 0.62, "KT_Besi_Hitam", n)
            for i in range(6):
                a = i * TAU / 6 + 0.3
                g.silinder((x + s * 0.024, y + R * 0.84 * math.cos(a), z + R * 0.84 * math.sin(a)), (x + s * 0.032, y + R * 0.84 * math.cos(a), z + R * 0.84 * math.sin(a)), 0.0055, "KT_Baja", 6)
    a, b = np.array((0, 0.085, 0.42)), np.array((0, 0.185, 0.665))
    g.batang(a, b, 0.150, 0.150, "KT_Mesin", q)
    if t:
        R = rangka(b - a).T
        for f in np.linspace(0.16, 0.62, pilih(t, 0, 5, 9)):
            g.kotak(a + (b - a) * f, (0.172, 0.172, 0.006), "KT_Mesin", 0.0015, R=R)
        g.kotak(a + (b - a) * 0.93, (0.145, 0.130, 0.055), "KT_Besi_Hitam", 0.014, R=R)
    # radiator dan pipa buang
    g.kotak((0, 0.345, 0.560), (0.235, 0.032, 0.215), "KT_Besi_Hitam", r, R=(-14, 0, 0))
    if t == DETAIL:
        for z in np.linspace(-0.09, 0.09, 24):
            g.kotak(A(0, 0.345, 0.560) + putar(-14, 0, 0) @ A(0, 0.0175, z), (0.205, 0.002, 0.0028), "KT_Baja", R=(-14, 0, 0))
    g.pipa(kurva([(0.0, 0.225, 0.590), (0.03, 0.300, 0.500), (0.05, 0.285, 0.330), (0.055, 0.180, 0.205), (0.070, -0.02, 0.180), (0.105, -0.24, 0.205), (0.140, -0.36, 0.262)], pilih(t, 2, 4, 8)), 0.0185, "KT_Knalpot", pilih(t, 6, 10, 16))
    cangkang(g, [(-0.840, 0.452, 0.034, 0.045, 0.045), (-0.815, 0.446, 0.046, 0.060, 0.060), (-0.62, 0.382, 0.050, 0.066, 0.066), (-0.44, 0.312, 0.044, 0.056, 0.056), (-0.35, 0.262, 0.022, 0.024, 0.024)], "KT_Knalpot_Hitam", t, pangkat=(2.6, 2.6), x=0.162)
    if t:
        g.silinder((0.162, -0.83, 0.45), (0.162, -0.868, 0.462), 0.024, "KT_Knalpot", 16)
        if t == DETAIL:
            g.silinder((0.162, -0.858, 0.459), (0.162, -0.870, 0.463), 0.019, "KT_Karet", 14)
        cangkang(g, [(-0.76, 0.436, 0.008, 0.028, 0.028), (-0.62, 0.390, 0.010, 0.036, 0.036), (-0.48, 0.338, 0.008, 0.026, 0.026)], "KT_Knalpot", t, n=pilih(t, 6, 10, 18), pangkat=(3, 3), x=0.206)
    # pelindung bawah mesin
    cangkang(g, [(-0.12, 0.215, 0.080, 0.05, 0.030), (0.08, 0.215, 0.105, 0.060, 0.035), (0.22, 0.255, 0.105, 0.075, 0.040), (0.315, 0.335, 0.070, 0.050, 0.030)], "KT_Cat_Dua", t, pangkat=(3.0, 2.4))
    # rantai (kiri), peredam tunggal
    if t:
        gir(g, t, (yr, rr), 0.095, -0.075, gigi=44)
        rantai(g, t, (yr, rr), 0.097, (-0.095, 0.345), 0.036, -0.075)
        peredam(g, t, (0, -0.33, 0.42), (0, -0.215, 0.655), 0.034, "KT_Lampu_Merah")
    spatbor_motor(g, (yr, rr), rr + 0.026, 38, 118, 0.070, "KT_Plastik", t, 0.03)
    lampu_ekor(g, t, (0, -0.965, 0.902), (0.052, 0.030, 0.020))
    e = Geo()
    sein(e, t, (0.03, -0.955, 0.80), (0.105, -0.96, 0.80), 0.019)
    g.gabung(e.cermin())
    sp = Geo().lempeng(bulat([(-0.070, 0.0), (0.070, 0.0), (0.085, -0.36), (-0.085, -0.36)], 0.02, pilih(t, 0, 2, 4)), 0, 0.007, "KT_Plastik", "xz")
    g.gabung(sp, putar(-30, 0, 0), (0, -0.88, 0.875))
    pelat_motor(g, t, (0, -1.018, 0.665), -1, -30, "L 6150 KT")
    objek("Bodi", g, akar, sudut=40)
    # kemudi
    st, lk = kemudi(akar, (sb(0.86), 0.86), c)
    k = Geo()
    S, C = math.sin(math.radians(c)), math.cos(math.radians(c))
    garpu(k, t, (yf - 0.735 * S, rf + 0.735 * C), (yf, rf), 0.092, 0.0185, 0.0265, mat="KT_Besi_Hitam")
    for d in (0.555, 0.715):
        k.kotak((0, yf - d * S - 0.022, rf + d * C), (0.235, 0.085, 0.032), "KT_Besi_Hitam", r, R=(c, 0, 0))
    k.silinder((0, sb(0.78), 0.78), (0, sb(0.95), 0.95), 0.024, "KT_Besi_Hitam", pilih(t, 6, 10, 14))
    spatbor_motor(k, (yf, rf), rf + 0.026, 30, 148, 0.066, "KT_Cat", t, 0.05)
    y0 = sb(0.99)
    # lampu depan
    yl = sb(0.86) + 0.155
    b = Geo().bola((0, 0, 0), 1, "KT_Cat", pilih(t, 10, 18, 32), pilih(t, 6, 10, 18)).rakit()
    b.V[0] = np.sign(b.V[0]) * np.abs(b.V[0]) ** 0.70 * [0.114, 0.100, 0.100]
    b.V[0][:, 0] *= 1 - 0.34 * (b.V[0][:, 2] < 0) * np.abs(b.V[0][:, 2]) / 0.100
    k.gabung(b, putar(-10, 0, 0), (0, yl, 0.862))
    L = Geo().bola((0, 0, 0), 1, pilih(t, "KT_Lampu_Mati", "KT_Lampu_Dalam"), pilih(t, 10, 18, 32), pilih(t, 6, 10, 18)).rakit()
    L.V[0] = np.sign(L.V[0]) * np.abs(L.V[0]) ** 0.62 * [0.100, 0.076, 0.080]
    L.V[0][:, 0] *= 1 - 0.36 * (L.V[0][:, 2] < 0) * np.abs(L.V[0][:, 2]) / 0.080
    k.gabung(L, putar(-12, 0, 0), (0, yl + 0.040, 0.848))
    if t:
        k.gabung(Geo().kotak((0, 0, 0), (0.105, 0.010, 0.010), "KT_Lampu", 0.004), putar(-12, 0, 0), (0, yl + 0.112, 0.866))
        k.gabung(Geo().bubut([(0.036, 0.0), (0.037, 0.005), (0.031, 0.006), (0.024, 0.001), (0, 0.0)], "KT_Reflektor", pilih(t, 8, 16, 28), sumbu=(0, 1, -0.2)).bola((0, 0.001, 0), 0.016, "KT_Lampu_Mati", 16, 8), geser=(0, yl + 0.112, 0.826))
        q = Dada([(0.955, yl + 0.045, 0.085, 0.05, yl + 0.01, 0.0), (0.990, yl + 0.020, 0.080, 0.05, yl - 0.012, 0.0), (1.035, yl - 0.030, 0.055, 0.03, yl - 0.045, 0.0)])
        q.badan(k, t, "KT_Kaca_Gelap", "KT_Kaca_Gelap", ruas=8, baris=6)
    e = Geo()
    sein(e, t, (0.07, yl - 0.05, 0.86), (0.165, yl - 0.03, 0.86), 0.020)
    k.gabung(e.cermin())
    meteran(k, t, (0, y0 + 0.055, 0.985), (0.130, 0.090), 52)
    setang(k, t, [(0, y0 - 0.005, 1.000), (0.075, y0 - 0.005, 1.005), (0.165, y0 - 0.030, 1.045), (0.392, y0 - 0.115, 1.035)], 0.0125, 0.12)
    spion_motor(k, t, 0.235, y0 - 0.045, 1.055, 0.16, 0.085, (0.125, 0.078))
    if t:
        kaliper(k, t, (yf, rf), 0.066, 150, 0.125)
        k.pipa(kurva([(0.075, yf - 0.05, rf + 0.13), (0.115, yf - 0.16, rf + 0.33), (0.07, sb(0.86) + 0.03, 0.86), (0.05, y0 + 0.02, 0.98)], pilih(t, 2, 4, 8)), 0.004, "KT_Karet", 6)
    objek("Kemudi", lk(k), st, sudut=40)
    pasang_roda_motor(akar, st, lk, t, yf, rf, 0.100, 0.2159, yr, rr, 0.130, 0.2159, c, gaya="ganda", jari=5, mat="KT_Velg_Gelap", depan=dict(cakram=0.138, xc=0.064), belakang=dict(cakram=0.110, xc=0.070))
    standar(akar, t, "Standar_Samping", np.array((-0.115, -0.10, 0.255)), [(-0.115, -0.10, 0.255), (-0.155, -0.05, 0.12), (-0.200, -0.03, 0.004)], -78)
    return akar
