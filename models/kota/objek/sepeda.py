"""sepeda.py: sepeda kota (rangka rendah) dan becak Jawa (penumpang di depan, pengayuh di belakang).

Sepeda: roda 28 inci (r = 0,345), jarak sumbu 1,12 m, sudut kepala 68 derajat. Becak: dua roda depan ikut belok bersama bak.
"""
import math

import numpy as np

from roda_dua import *

bahan("KT_Kanvas_Hitam", "#1d2126", 0.85, dua_sisi=True, tekstur="kanvas", ubin=0.25, timbul=0.65)
bahan("KT_Rotan", "#8a5a30", 0.8)
bahan("KT_Tapak_Krem", "#cdb48a", 0.8)


def roda_sepeda(t, r=0.345, w=0.042, mat="KT_Velg", tapak=True):
    g = roda_motor(t, r, w, r - 0.038, gaya="jari", mat=mat, cakram=0)
    if t and tapak:  # dinding ban krem
        for s in (1, -1):
            g.bubut([(r - 0.030, s * w * 0.40), (r - 0.022, s * w * 0.505), (r - 0.012, s * w * 0.40)][::s], "KT_Tapak_Krem", pilih(t, 16, 28, 56), sumbu=(1, 0, 0))
    return g


def engkol(induk, t, c, rg=0.088, x=0.052, lengan=0.17, q=0.085):
    """Poros engkol: gir, dua lengan, dan pedal pada porosnya sendiri (supaya tetap datar)."""
    g = Geo()
    gir(g, t, (0, 0), rg, x, "KT_Krom")
    g.silinder((-0.062, 0, 0), (0.062, 0, 0), 0.016, "KT_Baja", pilih(t, 6, 10, 18))
    for s in (1, -1):
        g.batang((s * 0.068, 0, 0), (s * 0.074, 0, -s * lengan), 0.024, 0.012, "KT_Krom", 0.004 if t else 0, atas=(1, 0, 0))
    e = objek("Engkol", g, induk, c, rasio=1.0)
    p = Geo().silinder((0, 0, 0), (0.05, 0, 0), 0.006, "KT_Baja", 6)
    if t == DETAIL:
        for y in (-0.034, 0.034):
            p.kotak((0.058, y, 0), (0.088, 0.018, 0.024), "KT_Karet", 0.005)
        p.kotak((0.017, 0, 0), (0.006, 0.075, 0.014), "KT_Krom", 0.002).kotak((0.100, 0, 0), (0.006, 0.075, 0.014), "KT_Krom", 0.002)
    else:
        p.kotak((0.058, 0, 0), (0.09, 0.082, 0.024), "KT_Karet", 0.005 if t else 0)
    mk, mr = mesh("Pedal", p, 35), mesh("Pedal_Kiri", p.pantul(), 35)
    objek("Pedal_R", mk, e, (0.080, 0, -lengan))
    objek("Pedal_L", mr, e, (-0.080, 0, lengan))
    return e


def sadel(g, t, c, mat="KT_Jok_Hitam", s=1.0):
    q = Geo()
    cangkang(q, [(-0.135, 0.004, 0.070, 0.012, 0.03), (-0.09, 0.012, 0.092, 0.020, 0.036), (-0.02, 0.004, 0.066, 0.020, 0.034), (0.06, 0.000, 0.030, 0.018, 0.028), (0.125, 0.000, 0.022, 0.014, 0.022), (0.145, -0.004, 0.010, 0.006, 0.012)], mat, t, pangkat=(2.4, 2.2))
    if t:
        for x in (-0.055, 0.055):
            q.gabung(Geo().pipa(kurva([(x, -0.10, -0.025), (x * 0.9, -0.085, -0.058), (x * 0.5, 0, -0.062)], 4), 0.004, "KT_Krom", 6))
    g.gabung(q, geser=c, skala=s)


def sepeda(t, warna="#8e1f4d"):
    bahan("KT_Cat", warna, 0.18, 0.38, pernis=1.0)
    r, wb = 0.345, 1.12
    yf, yr = wb / 2, -wb / 2
    akar = simpul("Sepeda", None, jarak_sumbu=wb, jari_roda=r, massa=18, belok_maks=60, caster=22, trail=0.062, gir_depan=44, gir_belakang=18, lebar=0.62)
    n = pilih(t, 5, 8, 14)
    g = Geo()
    bb, jk, kp0, kp1 = (0, -0.115, 0.285), (0, -0.255, 0.660), (0, 0.375, 0.660), (0, 0.318, 0.800)
    pj = lambda p, q, R: g.pipa(p, R, "KT_Cat", n)
    pj([kp0, kp1], None, 0.0205)
    pj([bb, jk], None, 0.0155)
    pj(kurva([(0, 0.362, 0.690), (0, 0.255, 0.500), (0, 0.07, 0.360), bb], pilih(t, 3, 6, 10)), None, 0.0165)  # pipa utama melengkung
    pj(kurva([(0, 0.335, 0.762), (0, 0.235, 0.600), (0, 0.06, 0.470), (0, -0.182, 0.462)], pilih(t, 3, 6, 10)), None, 0.0125)
    for s in (1, -1):
        g.pipa(kurva([(s * 0.020, -0.135, 0.285), (s * 0.044, -0.24, 0.30), (s * 0.058, yr, r)], pilih(t, 1, 3, 5)), 0.0095, "KT_Cat", n)
        g.pipa(kurva([(s * 0.018, -0.245, 0.625), (s * 0.042, -0.33, 0.555), (s * 0.058, yr, r)], pilih(t, 1, 3, 5)), 0.0085, "KT_Cat", n)
    g.silinder((-0.036, *bb[1:]), (0.036, *bb[1:]), 0.024, "KT_Cat", n * 2)
    # tiang sadel, sadel, boncengan, spatbor, penutup rantai
    g.pipa([(0, -0.250, 0.645), (0, -0.300, 0.780)], 0.0125, "KT_Krom", n)
    sadel(g, t, (0, -0.305, 0.835))
    spatbor_motor(g, (yr, r), r + 0.018, 18, 205, 0.030, "KT_Plastik", t, 0.012, 0.002, 0.2)
    for s in (1, -1):
        g.pipa([(s * 0.062, yr, r), (s * 0.060, yr + 0.04, 0.725)], 0.005, "KT_Besi_Hitam", max(4, n // 2)).pipa([(s * 0.062, yr, r), (s * 0.060, yr - 0.17, 0.725)], 0.005, "KT_Besi_Hitam", max(4, n // 2))
        g.pipa(kurva([(s * 0.030, -0.27, 0.690), (s * 0.062, -0.40, 0.728), (s * 0.062, yr - 0.22, 0.728), (s * 0.02, yr - 0.28, 0.728), (0, yr - 0.283, 0.728)], pilih(t, 1, 3, 5)), 0.0055, "KT_Besi_Hitam", max(4, n // 2))
    for x in ((-0.025, 0.025) if t else ()):
        g.pipa([(x, -0.40, 0.728), (x, yr - 0.27, 0.728)], 0.004, "KT_Besi_Hitam", 5)
    for y in ((-0.42, -0.55, -0.70) if t else (-0.5,)):
        g.pipa([(-0.062, y, 0.728), (0.062, y, 0.728)], 0.004, "KT_Besi_Hitam", 5)
    if t:
        g.lempeng(kapsul2((yr + 0.03, r), 0.045, bb[1:], 0.098, pilih(t, 5, 8, 14)), 0.072, 0.082, "KT_Plastik", "yz", tumpul=0.004)
        g.bola((0, yr - 0.32, 0.665), (0.022, 0.014, 0.030), "KT_Lampu_Merah", 12, 6).pipa([(-0.025, yr - 0.268, 0.728), (0, yr - 0.312, 0.70), (0.025, yr - 0.268, 0.728)], 0.004, "KT_Besi_Hitam", 5).batang((0, yr - 0.312, 0.703), (0, yr - 0.316, 0.67), 0.012, 0.006, "KT_Besi_Hitam")
        rantai(g, t, (yr, r), 0.036, bb[1:], 0.088, 0.052)
    else:
        rantai(g, t, (yr, r), 0.036, bb[1:], 0.088, 0.052)
    objek("Rangka", g, akar, sudut=45)
    # kemudi
    c = 22
    st, lk = kemudi(akar, (0.318, 0.800), c)
    k = Geo()
    for s in (1, -1):  # garpu melengkung ke depan di ujungnya
        k.pipa(kurva([(s * 0.012, 0.372, 0.665), (s * 0.046, 0.388, 0.625), (s * 0.052, 0.452, 0.480), (s * 0.052, 0.505, 0.395), (s * 0.052, yf, r)], pilih(t, 2, 4, 7)), 0.0095, "KT_Cat", n)
    k.pipa([(0, 0.372, 0.665), (0, 0.290, 0.870)], 0.012, "KT_Krom", n)
    k.pipa(kurva([(0, 0.290, 0.870), (0, 0.282, 0.905), (0, 0.330, 0.985)], pilih(t, 1, 3, 5)), 0.0125, "KT_Krom", n)
    setang(k, t, [(0, 0.330, 0.985), (0.10, 0.338, 1.000), (0.215, 0.270, 1.035), (0.285, 0.150, 1.030), (0.300, 0.020, 1.000)], 0.0105, 0.115, "KT_Krom", tuas=False)
    spatbor_motor(k, (yf, r), r + 0.018, 38, 196, 0.028, "KT_Plastik", t, 0.012, 0.002, 0.2)
    k.gabung(Geo().bola((0, 0, 0), (0.030, 0.040, 0.030), "KT_Krom", pilih(t, 8, 14, 22), pilih(t, 4, 7, 11)), geser=(0, 0.440, 0.735))
    if t:
        k.bubut([(0.029, 0), (0.030, 0.004), (0.0, 0.010)], "KT_LED_DRL" if t == DETAIL else "KT_Lampu_Mati", 18, (0, 0.462, 0.735), (0, 1, 0))
        if t == DETAIL:
            k.bubut([(0.029, 0.005), (0.024, 0.014), (0.0, 0.018)], "KT_Lensa", 18, (0, 0.462, 0.735), (0, 1, 0))
        k.pipa(kurva([(0.10, 0.345, 0.99), (0.05, 0.42, 0.93), (0.02, 0.41, 0.78)], 4), 0.0025, "KT_Karet", 5)
        k.silinder((-0.055, 0.334, 1.012), (-0.055, 0.334, 1.035), 0.022, "KT_Krom", 16, tumpul=0.006)
        for s in (1, -1):
            k.pipa(kurva([(s * 0.275, 0.175, 1.008), (s * 0.285, 0.10, 0.985), (s * 0.295, 0.035, 0.968)], 4), 0.004, "KT_Krom", 6)
    objek("Kemudi", lk(k), st, sudut=45)
    m = mesh("Roda_Sepeda", roda_sepeda(t, r), 40)
    objek("Wheel_F", m, st, lk.titik((0, yf, r)), rot=(-c, 0, 0))
    objek("Wheel_R", m, simpul("Hub_R", akar, (0, yr, r)))
    engkol(akar, t, bb)
    standar(akar, t, "Standar_Samping", np.array((-0.045, -0.16, 0.262)), [(-0.045, -0.16, 0.262), (-0.085, -0.15, 0.13), (-0.130, -0.145, 0.004)], -85, 0.007)
    return akar


# ------------------------------------------------------------------ becak
bahan("KT_Spatbor_Becak", "#5aa02c", 0.32, pernis=0.6)
bahan("KT_Kawat_Putih", "#eef0ea", 0.35)
bahan("KT_Jok_Merah", "#a8202a", 0.55)


def pagar_kawat(e, t, x, n):
    """Pagar kawat berukir: beberapa kawat sejajar dari ujung pijakan ke atas sandaran, diisi ulir."""
    dasar_ = kurva([(1.300, 0.300), (1.190, 0.560), (1.020, 0.800), (0.800, 0.985), (0.570, 1.080), (0.350, 1.105)], pilih(t, 2, 4, 8))
    d = satuan(np.gradient(dasar_, axis=0))
    nm = np.c_[d[:, 1], -d[:, 0]]
    nm *= -np.sign(nm[0, 1] or 1)  # ke arah dalam (bawah-belakang)
    for i in range(pilih(t, 2, 4, 5)):
        k = pilih(t, 0.10, 0.045, 0.036) * i
        p = dasar_ + nm * k * np.clip(np.linspace(0.6, 1.25, len(dasar_)), 0, 1)[:, None]
        e.pipa(np.c_[np.full(len(p), x), p], 0.0055, "KT_Kawat_Putih", max(4, n // 2))
    if t:  # ulir di bawah pagar
        for y, z, s_, r in ((1.030, 0.500, 1, 0.055), (0.880, 0.645, -1, 0.060), (0.710, 0.760, 1, 0.058), (0.545, 0.885, -1, 0.052)):
            a = np.linspace(0, 1.6 * TAU, pilih(t, 0, 16, 30))
            q = r * (1 - 0.62 * a / a[-1])
            e.pipa(np.c_[np.full(len(a), x), y + s_ * q * np.cos(a), z + q * np.sin(a)], 0.004, "KT_Kawat_Putih", max(4, n // 3))


def kap_becak(k, t, n):
    """Kap kanvas di atas dua lengan besi, pinggirnya melengkung turun."""
    g = kurva([(-0.02, 1.430), (0.14, 1.565), (0.40, 1.660), (0.72, 1.650), (0.98, 1.560), (1.12, 1.455)], pilih(t, 2, 4, 7))
    v = np.linspace(-1, 1, pilih(t, 5, 11, 21))
    L = lambda o: np.stack([np.stack([v * 0.50, np.full(len(v), y), z - o - 0.105 * np.abs(v) ** 2.4], -1) for y, z in g])
    P, D = L(0), L(0.012)
    k.kisi(P, "KT_Kanvas_Hitam", balik=True).kisi(D, "KT_Kanvas_Hitam")
    tepi = np.vstack([P[0], P[1:, -1], P[-1, ::-1][1:], P[::-1, 0][1:-1]])
    k.pipa(tepi - [0, 0, 0.006], 0.011, "KT_Kanvas_Hitam", max(4, n // 2), tutup=True)
    for s in (1, -1):
        a = np.array((s * 0.425, 0.33, 1.02))
        for y, z in ((0.10, 1.385), (0.48, 1.535), (0.92, 1.455)):
            k.pipa(kurva([a, (s * 0.452, (0.33 + y) / 2, (1.02 + z) / 2), (s * 0.480, y, z)], pilih(t, 1, 3, 5)), 0.008, "KT_Kawat_Putih", max(4, n // 2))
    for y, z in ((0.10, 1.385), (0.48, 1.535), (0.92, 1.455)):
        k.pipa(kurva([(-0.48, y, z), (-0.25, y, z + 0.072), (0, y, z + 0.086), (0.25, y, z + 0.072), (0.48, y, z)], pilih(t, 1, 3, 5)), 0.007, "KT_Kawat_Putih", max(4, n // 2))


def becak(t, warna="#d8641f"):
    """Bak penumpang dan dua roda depan menyatu pada simpul Steer; pengayuh duduk di rangka belakang."""
    bahan("KT_Cat", warna, 0.18, 0.28, pernis=1.0)
    r, wb, jj = 0.345, 1.32, 0.94
    yf, yr, py = 0.62, 0.62 - wb, 0.50
    akar = simpul("Becak", None, jarak_sumbu=wb, jejak=jj, jari_roda=r, massa=95, belok_maks=45, gir_depan=48, gir_belakang=22, poros_belok=py, lebar=1.08)
    n, q = pilih(t, 5, 8, 14), 0.010 if t else 0
    g = Geo()
    hj = "KT_Spatbor_Becak"
    pj = lambda p, R=0.016, m=hj: g.pipa(p, R, m, n)
    bb, jk = (0, -0.235, 0.300), (0, -0.345, 0.700)
    pj([bb, jk])
    pj(kurva([(0, 0.50, 0.390), (0, 0.20, 0.350), (0, -0.05, 0.310), bb], pilih(t, 2, 4, 6)), 0.021)
    pj(kurva([(0, 0.48, 0.420), (0, 0.15, 0.520), (0, -0.315, 0.600)], pilih(t, 2, 4, 6)), 0.015)
    for s in (1, -1):
        pj(kurva([(s * 0.022, -0.255, 0.300), (s * 0.052, -0.42, 0.315), (s * 0.062, yr, r)], pilih(t, 1, 3, 5)), 0.0105)
        pj(kurva([(s * 0.020, -0.335, 0.668), (s * 0.052, -0.45, 0.590), (s * 0.062, yr, r)], pilih(t, 1, 3, 5)), 0.0095)
        g.pipa([(s * 0.066, yr, r), (s * 0.044, yr - 0.24, 0.602)], 0.005, "KT_Krom", max(4, n // 2))
    g.silinder((-0.036, *bb[1:]), (0.036, *bb[1:]), 0.026, hj, n * 2).silinder((0, py, 0.355), (0, py, 0.445), 0.034, "KT_Besi_Hitam", n * 2)
    g.pipa([(0, -0.340, 0.68), (0, -0.372, 0.800)], 0.013, "KT_Krom", n)
    sadel(g, t, (0, -0.375, 0.862), "KT_Kulit_Coklat", 1.12)
    spatbor_motor(g, (yr, r), r + 0.022, 28, 205, 0.040, hj, t, 0.016, 0.0025, 0.2)
    rantai(g, t, (yr, r), 0.044, bb[1:], 0.097, 0.052)
    objek("Rangka", g, akar, sudut=45)
    m = mesh("Roda_Becak", roda_sepeda(t, r, 0.046, "KT_Velg", True), 40)
    objek("Wheel_R", m, simpul("Hub_R", akar, (0, yr, r)))
    engkol(akar, t, bb, 0.097)
    # bak penumpang pada simpul Steer
    st = simpul("Steer", akar, (0, py, 0), tegak=1)
    k, W = Geo(), 0.395
    k.kotak((0, 0.640, 0.575), (2 * W - 0.03, 0.47, 0.11), "KT_Jok_Merah", 0.035 if t else 0, 2).kotak((0, 0.405, 0.830), (2 * W - 0.03, 0.10, 0.48), "KT_Jok_Merah", 0.035 if t else 0, 2, R=(9, 0, 0))
    if t == DETAIL:  # jahitan jok
        for x in (-0.19, 0, 0.19):
            k.kotak((x, 0.640, 0.6305), (0.006, 0.43, 0.004), "KT_Jok", 0.001).batang((x, 0.448, 0.640), (x, 0.384, 1.040), 0.006, 0.004, "KT_Jok", atas=(1, 0, 0))
    k.balok((-W, 0.34, 0.455), (W, 0.885, 0.520), "KT_Cat", q)
    k.kotak((0, 0.338, 0.800), (2 * W, 0.020, 0.66), "KT_Cat", 0.005 if t else 0, R=(9, 0, 0))
    k.balok((-W, 0.865, 0.245), (W, 0.888, 0.520), "KT_Cat", 0.004 if t else 0)
    if t:  # celah angin di papan depan
        for x in np.linspace(-0.24, 0.24, 7):
            k.kotak((x, 0.8885, 0.385), (0.038, 0.004, 0.13), "KT_Besi_Hitam")
    k.kotak((0, 1.085, 0.235), (2 * W, 0.44, 0.026), "KT_Rotan", 0.005 if t else 0).kotak((0, 1.302, 0.290), (2 * W + 0.02, 0.022, 0.13), "KT_Cat", 0.005 if t else 0, R=(-20, 0, 0))
    if t:
        for y in np.linspace(0.92, 1.26, 9):
            k.kotak((0, y, 0.2495), (2 * W - 0.02, 0.006, 0.004), "KT_Interior")
    # piring setengah lingkaran + spatbor di tiap roda
    e = Geo()
    a = np.radians(np.linspace(-6, 186, pilih(t, 9, 20, 40)))
    R, xi, xo = r + 0.040, W + 0.004, W + 0.135
    pr = np.c_[yf + R * np.cos(a), r + R * np.sin(a)]
    e.lempeng(pr, xi, xi + 0.006, hj, "yz")
    P = np.array([[(x, yf + (R + d) * math.cos(b), r + (R + d) * math.sin(b)) for x, d in ((xi, 0), (xi + 0.02, 0.006), (xo - 0.02, 0.006), (xo, -0.004), (xo, -0.012), (xo - 0.02, 0.001), (xi, -0.005))] for b in a])
    luar(e, P, hj)
    for u, w in ((P[0], P[1]), (P[-1], P[-2])):
        tutupan(e, u, u.mean(0) - w.mean(0), hj)
    if t:  # pinggiran putih dan hiasan
        e.pipa(np.array([(xo, yf + (R - 0.002) * math.cos(b), r + (R - 0.002) * math.sin(b)) for b in a]), 0.0065, "KT_Kawat_Putih", max(5, n // 2))
        for f0, f1, mt in ((0.80, 0.86, "KT_Cat_Kuning"), (0.90, 0.925, "KT_Kawat_Putih")):
            b = np.radians(np.linspace(12, 168, pilih(t, 0, 14, 30)))
            P = np.array([[(xi - 0.0015, yf + R * f * math.cos(c), r + R * f * math.sin(c)) for f in (f0, f1)] for c in b])
            e.kisi(P, mt)
    pagar_kawat(e, t, W + 0.030, n)
    e.pipa(kurva([(W + 0.028, 0.350, 1.090), (W + 0.028, 0.345, 0.80), (W + 0.028, 0.345, 0.47)], 2), 0.010, "KT_Kawat_Putih", n)
    e.pipa([(W + 0.028, 1.300, 0.300), (W + 0.028, 0.880, 0.245), (W + 0.02, 0.36, 0.44)], 0.010, hj, n)
    # poros dan as roda depan
    e.pipa([(0, yf, r), (jj / 2 + 0.03, yf, r)], 0.011, "KT_Baja", n).pipa([(W - 0.05, yf, r), (W - 0.05, yf, 0.46)], 0.012, hj, n)
    k.gabung(e.cermin())
    kap_becak(k, t, n)
    # setang pengayuh di belakang sandaran
    for s in (1, -1):
        k.pipa(kurva([(s * 0.335, 0.345, 0.84), (s * 0.350, 0.265, 0.965), (s * 0.355, 0.205, 1.000)], pilih(t, 1, 3, 5)), 0.0125, "KT_Krom", n)
        k.silinder((s * 0.250, 0.205, 1.0), (s * 0.385, 0.205, 1.0), 0.0175, "KT_Karet", max(6, n))
    k.pipa([(-0.36, 0.205, 1.0), (0.36, 0.205, 1.0)], 0.0125, "KT_Krom", n)
    objek("Bak", k.ubah(geser=(0, -py, 0)), st, sudut=42)
    for s, h in ((-1, "L"), (1, "R")):
        objek(f"Wheel_F{h}", m, simpul(f"Hub_F{h}", st, (s * jj / 2, yf - py, r)))
    return akar


bahan("KT_Cat_Kuning", "#f0c02a", 0.35)
