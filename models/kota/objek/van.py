"""van.py: kendaraan niaga bermuka pendek: angkot, ambulans, pikap, truk boks, truk kontainer.

Ukuran: angkot dari Carry Futura (3,72 x 1,56 m, jarak sumbu 1,97), pikap New Carry (4,195 m, 2,205), van HiAce Commuter
(5,38 x 1,88 x 2,285, 3,11), truk Canter FE 74 (5,96 x 1,97 x 2,245), kepala truk Hino 500 (5,785 x 2,49 x 2,75).
"""
import math

import numpy as np

from rakit import *

bahan("KT_Karoseri", "#e9ecee", 0.42, 0.1)
bahan("KT_Kayu_Bak", "#7a5a3a", 0.8)
bahan("KT_Stiker", "#f7f8f8", 0.45)
bahan("KT_Stiker_Tinta", "#18212b", 0.5)
bahan("KT_Garis_Merah", "#c4161f", 0.35)
bahan("KT_Garis_Biru", "#173f73", 0.35)
bahan("KT_Rotator_Biru", "#1b46d8", 0.2, pijar=1.5)
bahan("KT_Rotator_Merah", "#d81b28", 0.2, pijar=1.5)
bahan("KT_Tangki", "#2a2d30", 0.5, 0.4)

ANGKOT = dict(
    sumbu=(0.985, -0.985), lengkung=0.325, belok=36, massa=1050, flare=0.018,
    roda=dict(r=0.285, lebar=0.158, velg=0.172, jejak=1.36, jari=5, gaya="kaleng", mat="KT_Baja"),
    badan=dict(d=(1.785, 0.50, 0.055), b=(-1.935, 0.62, 0.04), sisi=(1.50, 1.26, 0.98, 0.62, 0.2, -0.25, -0.7, -1.1, -1.42, -1.74),
               lebar=[(1.5, 0.745), (1.2, 0.768), (0.4, 0.775), (-1.0, 0.775), (-1.74, 0.758)]),
    baris=[
        ((0.31, 0.32, 0.38), (0.22, 0.2, 0.2)),
        ((0.265, 0.27, 0.34), (0.11, 0.035, 0.04)),
        ((0.31, 0.31, 0.39), (0.035, 0.01, 0.01)),
        ((0.43, 0.42, 0.49), (0.0, 0.016, 0.0)),
        ((0.55, 0.56, 0.62), (0.004, 0.012, 0.0)),
        ((0.655, 0.71, 0.77), (0.04, 0.003, 0.006)),
        ((0.79, 0.85, 0.91), (0.05, 0.0, 0.012)),
        ((0.90, 0.97, 1.03), (0.085, 0.008, 0.02)),
    ],
    pinggang=dict(d=(1.565, 0.55, 0.10), b=(-1.905, 0.60, 0.035), sisi=(1.29, 1.09, 0.85, 0.55, 0.18, -0.25, -0.68, -1.08, -1.42, -1.72),
                  lebar=[(1.29, 0.722), (0.8, 0.748), (-1.0, 0.75), (-1.72, 0.73)], z=(1.09, [(1.29, 1.055), (-1.72, 1.11)], 1.12), zmin=0.98),
    atap=dict(d=(0.90, 0.50, 0.07), b=(-1.80, 0.52, 0.03), sisi=(0.70, 0.57, 0.42, 0.2, -0.05, -0.36, -0.74, -1.10, -1.40, -1.64),
              lebar=[(0.70, 0.612), (0.0, 0.642), (-1.64, 0.62)], z=(1.69, [(0.70, 1.665), (0, 1.735), (-1.64, 1.725)], 1.71),
              tengah=[(0.90, 1.715), (0.4, 1.815), (-0.4, 1.86), (-1.2, 1.85), (-1.80, 1.75)]),
    cembung=(0.02, 0.01, 0.0), gembung=(0.02, 0.015, 0.012),
    lekuk=[dict(garis=[(1.45, 0.90), (0.2, 0.93), (-1.85, 0.97)], dalam=0.007, lebar=0.09)],
    kaca_samping=[
        [(1.225, 1.085), (0.50, 1.095), (0.47, 1.12), (0.47, 1.58), (0.52, 1.615), (0.70, 1.60), (0.80, 1.545)],
        [(0.32, 1.10), (-0.66, 1.105), (-0.66, 1.625), (0.32, 1.62)],
        [(-0.80, 1.108), (-1.66, 1.12), (-1.62, 1.55), (-1.54, 1.62), (-0.80, 1.625)],
    ],
    r_kaca=0.045,
    kaca_depan=[(0.0, 1.10), (0.655, 1.065), (0.555, 1.64), (0.0, 1.67)],
    kaca_belakang=[(0.0, 1.15), (0.60, 1.15), (0.53, 1.575), (0.0, 1.60)],
    lampu_depan=[dict(depan=[(0.415, 0.675), (1.0, 0.665), (1.0, 0.845), (0.415, 0.85)], samping=[(1.585, 0.85), (1.64, 0.66), (2.3, 0.66), (2.3, 0.85)], r=0.014, bola=[(0.53, 0.762, 0.05)], mangkuk=[(0.65, 0.762, 0.04)])],
    lampu_belakang=[dict(samping=[(-1.80, 0.70), (-2.6, 0.70), (-2.6, 1.04), (-1.80, 1.04)], belakang=[(0.60, 0.70), (1.0, 0.70), (1.0, 1.04), (0.60, 1.04)], r=0.02,
                         pita=[(lambda V: V[:, 2] - 0.79, "KT_Lampu_Mundur", "lampu"), (lambda V: 0.955 - V[:, 2], "KT_Lampu_Sein", "sein")])],
    gril=[dict(depan=[(0.0, 0.685), (0.375, 0.68), (0.385, 0.835), (0.0, 0.85)], simetris=True, r=0.02, bilah=3, tebal=0.01, dalam=0.035, bingkai="KT_Reflektor", lebar_bingkai=0.02),
          dict(depan=[(0.0, 0.345), (0.40, 0.35), (0.40, 0.40), (0.0, 0.405)], simetris=True, r=0.015, dalam=0.03)],
    celah=[dict(samping=[(0.40, 1.66), (0.40, 0.42), (0.60, 0.42), (0.70, 0.58), (0.92, 0.66), (1.24, 0.70), (1.31, 1.05), (0.86, 1.555), (0.72, 1.65)], r=0.03),
           dict(belakang=[(0.0, 0.64), (0.585, 0.645), (0.60, 1.14), (0.545, 1.64), (0.0, 1.67)], simetris=True, r=0.05),
           dict(samping=[(1.29, 0.615), (2.6, 0.615), (2.6, 0.0), (1.29, 0.0)], r=0),
           dict(samping=[(-1.29, 0.60), (-2.8, 0.60), (-2.8, 0.0), (-1.29, 0.0)], r=0)],
    gagang=[(0.50, 0.95)], mat_gagang="KT_Plastik", spion=((0.845, 1.13, 1.17), (0.13, 0.07, 0.2)), mat_spion="KT_Plastik", sein_samping=(1.38, 0.80),
    pelat_depan=(0.52, 0.01), pelat_belakang=(0.545, 0.01), warna_pelat="kuning", nomor="L 1971 UK", z_kolong=0.30,
    cat_logam=0.18, cat_kasar=0.18, lencana_depan=(0.77, "kotak", 1.1),
    wiper=[((0.05, 1.10), (-0.42, 1.155)), ((0.48, 1.085), (0.02, 1.155))],
    dalam=dict(lantai=0.50, y=(-1.8, 1.42), jok=[(0.66, 2, 0.48)], tinggi_jok=0.5, sandar=10, dasbor=(1.22, 1.07, 0.62), tebal_dasbor=0.2, miring_setir=52),
)
_bangku = lambda y0, y1, x, z=0.50, mat="KT_Jok": (lambda g: g.balok((x - 0.17, y0, z + 0.30), (x + 0.17, y1, z + 0.40), mat, 0.03, 2).balok((x - 0.14, y0 + 0.05, z), (x + 0.14, y1 - 0.05, z + 0.30), "KT_Interior")
                                                    .kotak((x + math.copysign(0.185, x), (y0 + y1) / 2, z + 0.62), (0.07, y1 - y0, 0.4), mat, 0.03, 2))
ANGKOT["isi_dalam"] = [_bangku(-1.72, 0.25, 0.47), _bangku(-1.72, -0.55, -0.47)]
ANGKOT["kiri"] = dict(
    kaca_samping=[ANGKOT["kaca_samping"][0],
                  [(0.29, 1.03), (0.05, 1.03), (0.05, 1.60), (0.29, 1.60)], [(-0.09, 1.03), (-0.33, 1.03), (-0.33, 1.60), (-0.09, 1.60)],
                  [(-0.52, 1.105), (-1.12, 1.112), (-1.12, 1.625), (-0.52, 1.625)], [(-1.21, 1.113), (-1.68, 1.12), (-1.64, 1.55), (-1.56, 1.62), (-1.21, 1.625)]],
    kaca_pintu={1: "Pintu_Kiri", 2: "Pintu_Kiri"},
    celah=[ANGKOT["celah"][0], dict(samping=[(0.355, 1.665), (0.355, 0.36), (-0.40, 0.36), (-0.40, 1.67)], r=0.03, lepas="Pintu_Kiri"), *ANGKOT["celah"][1:]],
    gagang=[(0.50, 0.95), (-0.29, 0.93, "Pintu_Kiri")],
)
ANGKOT["gerak_pintu"] = {"Pintu_Kiri": dict(gerak="geser", sumbu_gerak=[0, -1, 0], jarak_gerak=0.74, keluar=0.055)}


def angkot(t):
    def ekstra(o):
        g = o.g
        # rel bagasi atap dan pijakan pintu
        if t:
            for sx in (1, -1):
                g.pipa([(sx * 0.42, 0.45, 1.80), (sx * 0.42, 0.40, 1.885), (sx * 0.42, -1.35, 1.905), (sx * 0.42, -1.40, 1.82)], 0.014, "KT_Baja", 8)
            for y in (0.2, -0.45, -1.1):
                g.pipa([(-0.42, y, 1.89), (0.42, y, 1.89)], 0.011, "KT_Baja", 6)
            g.kotak((-0.70, -0.02, 0.345), (0.16, 0.74, 0.03), "KT_Baja", 0.006)
        if t:
            q = Geo()
            q.gabung(cakram(0.115, "KT_Stiker", 32)).gabung(Geo().bubut([(0.103, 0.0025), (0.098, 0.0035), (0.093, 0.0025)], "KT_Stiker_Tinta", 32))
            q.tulisan("12", (0, 0.004, 0.002), 0.085, "KT_Stiker_Tinta", 0.0015, "xy", 0.02)
            for sx in (1, -1):
                tempel(o, g, "samping", 0.86, 0.85, q, 0.004, sx)
            tempel(o, g, "depan", 0.42, 0.97, q, 0.004)
            b = Geo().lempeng(kotak2(0.98, 0.115), 0, 0.0015, "KT_Stiker")
            b.tulisan("PELABUHAN - TERMINAL KOTA", (-0.1, 0.0, 0.001), 0.04, "KT_Stiker_Tinta", 0.0012, "xy", 0.012, 0.7).tulisan("12", (0.38, 0, 0.001), 0.075, "KT_Garis_Merah", 0.0012, "xy", 0.02)
            tempel(o, g, "depan", 0.0, 1.60, b, 0.012)
    return rakit(ANGKOT, t, "Angkot", "#1787c9", ekstra)


AMBULANS = dict(
    sumbu=(1.555, -1.555), lengkung=0.385, belok=36, massa=2100, flare=0.015,
    roda=dict(r=0.340, lebar=0.195, velg=0.197, jejak=1.64, jari=6, gaya="tunggal"),
    badan=dict(d=(2.635, 0.56, 0.09), b=(-2.745, 0.74, 0.04), sisi=(2.24, 1.93, 1.55, 1.05, 0.45, -0.25, -0.95, -1.55, -2.05, -2.52),
               lebar=[(2.24, 0.88), (1.93, 0.915), (1.2, 0.932), (-1.6, 0.932), (-2.52, 0.905)]),
    baris=[
        ((0.31, 0.34, 0.42), (0.26, 0.24, 0.22)),
        ((0.235, 0.29, 0.37), (0.13, 0.045, 0.05)),
        ((0.29, 0.34, 0.43), (0.045, 0.014, 0.01)),
        ((0.44, 0.47, 0.55), (0.005, 0.018, 0.0)),
        ((0.60, 0.62, 0.70), (0.0, 0.015, 0.0)),
        ((0.75, 0.80, 0.88), (0.03, 0.004, 0.006)),
        ((0.90, 0.97, 1.04), (0.065, 0.0, 0.012)),
        ((1.01, 1.10, 1.17), (0.12, 0.012, 0.02)),
    ],
    pinggang=dict(d=(2.235, 0.66, 0.15), b=(-2.70, 0.72, 0.035), sisi=(1.87, 1.62, 1.31, 0.92, 0.42, -0.2, -0.88, -1.5, -2.04, -2.50),
                  lebar=[(1.87, 0.852), (1.3, 0.888), (-1.6, 0.892), (-2.50, 0.868)], z=(1.285, [(1.87, 1.225), (0.9, 1.25), (-2.5, 1.27)], 1.27), zmin=1.12),
    atap=dict(d=(1.34, 0.58, 0.12), b=(-2.56, 0.62, 0.03), sisi=(1.05, 0.9, 0.7, 0.44, 0.08, -0.4, -0.98, -1.54, -2.0, -2.38),
              lebar=[(1.05, 0.735), (0.4, 0.765), (-1.5, 0.765), (-2.38, 0.735)], z=(2.05, [(1.05, 1.985), (0.3, 2.085), (-1.5, 2.09), (-2.38, 2.06)], 2.06),
              tengah=[(1.34, 2.085), (0.8, 2.215), (0.1, 2.28), (-1.4, 2.28), (-2.56, 2.16)]),
    cembung=(0.05, 0.012, 0.0), gembung=(0.035, 0.018, 0.015),
    lekuk=[dict(garis=[(2.05, 1.00), (0.4, 1.06), (-2.6, 1.10)], dalam=0.010, lebar=0.12), dict(garis=[(1.1, 0.55), (0, 0.56), (-1.1, 0.58)], dalam=-0.009, lebar=0.07, ujung=0.25)],
    kaca_samping=[
        [(1.79, 1.265), (0.86, 1.285), (0.83, 1.31), (0.83, 1.88), (0.89, 1.925), (1.02, 1.90), (1.16, 1.82)],
        [(0.62, 1.29), (-0.72, 1.30), (-0.72, 1.93), (0.62, 1.935)],
        [(-0.86, 1.30), (-2.34, 1.31), (-2.29, 1.86), (-2.20, 1.925), (-0.86, 1.93)],
    ],
    r_kaca=0.06,
    kaca_depan=[(0.0, 1.30), (0.79, 1.255), (0.665, 1.97), (0.0, 2.02)],
    kaca_belakang=[(0.0, 1.31), (0.70, 1.31), (0.64, 1.87), (0.0, 1.90)],
    lampu_depan=[dict(depan=[(0.55, 0.80), (0.80, 0.76), (1.2, 0.75), (1.2, 1.06), (0.80, 1.04), (0.54, 0.95)], samping=[(2.17, 1.045), (2.33, 0.77), (3.2, 0.75), (3.2, 1.06)], r=0.025, bola=[(0.665, 0.88, 0.055)], mangkuk=[(0.775, 0.90, 0.045)], drl=lambda V: V[:, 2] - 0.79)],
    lampu_belakang=[dict(samping=[(-2.60, 0.86), (-3.4, 0.86), (-3.4, 1.42), (-2.58, 1.42)], belakang=[(0.745, 0.86), (1.2, 0.86), (1.2, 1.42), (0.735, 1.42)], r=0.02,
                         pita=[(lambda V: V[:, 2] - 0.97, "KT_Lampu_Mundur", "lampu"), (lambda V: 1.27 - V[:, 2], "KT_Lampu_Sein", "sein")])],
    gril=[dict(depan=[(0.0, 0.80), (0.45, 0.81), (0.50, 0.93), (0.0, 0.96)], simetris=True, r=0.025, bilah=2, mat_bilah="KT_Krom", tebal=0.014, dalam=0.05, bingkai="KT_Krom", lebar_bingkai=0.016),
          dict(depan=[(0.0, 0.48), (0.50, 0.49), (0.46, 0.70), (0.0, 0.725)], simetris=True, r=0.03, bilah=4, tebal=0.012, dalam=0.05),
          dict(depan=[(0.63, 0.41), (0.78, 0.43), (0.77, 0.53), (0.64, 0.53)], r=0.025, dalam=0.02, kabut=(0.705, 0.47, 0.036))],
    celah=[dict(samping=[(0.765, 1.955), (0.765, 0.44), (1.10, 0.43), (1.20, 0.55), (1.33, 0.75), (1.58, 0.80), (1.80, 0.84), (1.87, 1.10), (1.87, 1.23), (1.20, 1.85), (1.03, 1.945)], r=0.04),
           dict(samping=[(0.70, 1.99), (0.70, 0.42), (-0.80, 0.42), (-0.80, 2.0)], r=0.05),
           dict(belakang=[(0.0, 0.66), (0.70, 0.67), (0.73, 1.25), (0.665, 1.97), (0.0, 2.02)], simetris=True, r=0.06),
           dict(samping=[(2.0, 0.70), (3.4, 0.73), (3.4, 0.0), (2.0, 0.0)], r=0), dict(samping=[(-1.98, 0.66), (-3.4, 0.62), (-3.4, 0.0), (-1.98, 0.0)], r=0)],
    gagang=[(0.93, 1.10)], spion=((1.03, 1.66, 1.40), (0.2, 0.11, 0.25)), sein_samping=(2.03, 0.92),
    pelat_depan=(0.40, 0.012), pelat_belakang=(0.78, 0.01), warna_pelat="putih", nomor="L 118 KT", z_kolong=0.32,
    cat_logam=0.15, cat_kasar=0.18, lencana_depan=(0.885, "oval", 1.25), lencana_belakang=(1.12, "oval", 1.1),
    wiper=[((0.05, 1.31), (-0.55, 1.37)), ((0.60, 1.285), (0.02, 1.37))],
    dalam=dict(lantai=0.62, y=(-2.6, 1.9), jok=[(1.05, 2, 0.5)], tinggi_jok=0.55, sandar=12, dasbor=(1.66, 1.27, 0.76), tebal_dasbor=0.32, miring_setir=45),
)
AMBULANS["kiri"] = dict(kaca_pintu={1: "Pintu_Geser"}, celah=[AMBULANS["celah"][0], {**AMBULANS["celah"][1], "lepas": "Pintu_Geser"}, *AMBULANS["celah"][2:]], gagang=[(0.93, 1.10), (0.55, 1.10, "Pintu_Geser")])
AMBULANS["gerak_pintu"] = {"Pintu_Geser": dict(gerak="geser", sumbu_gerak=[0, -1, 0], jarak_gerak=1.35, keluar=0.07)}


def ambulans(t):
    """Van atap tinggi: pita merah, lampu rotator, tulisan depan dicerminkan supaya terbaca lewat kaca spion."""
    def usungan(g):
        g.balok((-0.28, -2.45, 0.92), (0.28, -0.55, 1.02), "KT_Stiker", 0.04, 2).kotak((0, -0.72, 1.08), (0.4, 0.28, 0.09), "KT_Stiker", 0.03, 2)
        for x in (-0.26, 0.26):
            g.pipa([(x, -2.5, 0.88), (x, -0.5, 0.88)], 0.016, "KT_Baja", 8)
            for y in (-2.3, -0.75):
                g.pipa([(x, y, 0.88), (x, y + 0.12, 0.66)], 0.014, "KT_Baja", 8)
        g.balok((0.62, -2.4, 0.62), (0.84, -0.9, 1.22), "KT_Stiker", 0.02)
    s = {**AMBULANS, "isi_dalam": [usungan],
         "trim": [dict(samping=[(2.36, 0.62), (2.36, 0.72), (-2.70, 0.74), (-2.70, 0.64)], r=0, mat="KT_Garis_Merah"), dict(samping=[(1.95, 0.76), (1.95, 0.79), (-2.70, 0.815), (-2.70, 0.785)], r=0, mat="KT_Garis_Merah")]}

    def ekstra(o):
        g = o.g
        zt = lambda y: float(nilai(s["atap"]["tengah"], y))
        g.kotak((0, 0.86, zt(0.86) + 0.035), (1.24, 0.3, 0.06), "KT_Plastik", 0.012 if t else 0)
        for sx, m, n in ((1, "KT_Rotator_Merah", "Rotator_R"), (-1, "KT_Rotator_Biru", "Rotator_L")):
            objek(n, Geo().kotak((sx * 0.37, 0.86, zt(0.86) + 0.12), (0.5, 0.26, 0.115), m, 0.035 if t else 0, 2), o.akar)
        g.kotak((0, 0.86, zt(0.86) + 0.115), (0.22, 0.22, 0.1), "KT_Stiker", 0.02 if t else 0)
        if t:
            q = Geo().tulisan("AMBULANS", (0, 0, 0), 0.125, "KT_Garis_Merah", 0.0015, "xy", 0.02)
            tempel(o, g, "samping", -1.45, 1.17, q, 0.004, 1)
            tempel(o, g, "samping", -1.45, 1.17, q, 0.004, -1)
            c = Geo().tulisan("AMBULANS", (0, 0, 0), 0.085, "KT_Garis_Merah", 0.0015, "xy", 0.015).rakit()
            c = c.pantul(0)  # terbalik kiri-kanan di moncong
            tempel(o, g, "depan", 0.0, 1.10, c, 0.006)
            n = Geo().tulisan("118", (0, 0, 0), 0.16, "KT_Garis_Biru", 0.0015, "xy", 0.02)
            for sx in (1, -1):
                tempel(o, g, "samping", 1.30, 1.03, n, 0.004, sx)
    return rakit(s, t, "Ambulans", "#f4f5f6", ekstra)


# ------------------------------------------------------------------ kabin di atas rangka
PIKAP = dict(
    sumbu=(1.1025, -1.1025), lengkung_di=(1.1025,), tengah=0.66, tepi_kaca=0.24, lengkung=0.335, belok=38, massa=1070, flare=0.012, kolong=False,
    roda=dict(r=0.295, lebar=0.165, velg=0.178, jejak=1.435, jari=5, gaya="kaleng", mat="KT_Velg"),
    badan=dict(d=(1.93, 0.64, 0.055), b=(0.30, 0.72, 0.0), sisi=(1.72, 1.46, 1.22, 1.02, 0.84, 0.68, 0.56, 0.48, 0.42, 0.37), lebar=[(1.72, 0.80), (1.4, 0.828), (0.8, 0.832), (0.37, 0.828)]),
    baris=[
        ((0.31, 0.47, 0.52), (0.20, 0.20, 0.12)), ((0.245, 0.42, 0.47), (0.065, 0.03, 0.02)), ((0.285, 0.465, 0.52), (0.014, 0.008, 0.006)), ((0.43, 0.56, 0.60), (0.0, 0.014, 0.0)),
        ((0.57, 0.67, 0.70), (0.0, 0.01, 0.0)), ((0.69, 0.79, 0.82), (0.035, 0.003, 0.0)), ((0.83, 0.91, 0.94), (0.055, 0.0, 0.0)), ((0.95, 1.02, 1.06), (0.10, 0.008, 0.0)),
    ],
    pinggang=dict(d=(1.69, 0.66, 0.10), b=(0.31, 0.70, 0.0), sisi=(1.43, 1.24, 1.07, 0.92, 0.78, 0.65, 0.55, 0.48, 0.42, 0.375), lebar=[(1.43, 0.785), (0.9, 0.81), (0.375, 0.806)], z=(1.14, [(1.43, 1.095), (0.37, 1.13)], 1.14), zmin=1.02),
    atap=dict(d=(1.11, 0.60, 0.07), b=(0.33, 0.64, 0.0), sisi=(0.97, 0.86, 0.76, 0.68, 0.61, 0.55, 0.50, 0.465, 0.435, 0.41), lebar=[(0.97, 0.70), (0.41, 0.725)], z=(1.80, [(0.97, 1.775), (0.41, 1.825)], 1.82), tengah=[(1.11, 1.815), (0.85, 1.878), (0.55, 1.90), (0.33, 1.875)]),
    cembung=(0.03, 0.01, 0.0), gembung=(0.02, 0.015, 0.0),
    kaca_samping=[[(1.33, 1.12), (0.56, 1.145), (0.53, 1.17), (0.53, 1.67), (0.59, 1.715), (0.92, 1.70), (1.01, 1.65)]], r_kaca=0.045,
    kaca_depan=[(0.0, 1.15), (0.735, 1.12), (0.64, 1.74), (0.0, 1.77)], kaca_belakang=[(0.0, 1.24), (0.60, 1.24), (0.54, 1.58), (0.0, 1.60)],
    lampu_depan=[dict(depan=[(0.49, 0.715), (0.70, 0.70), (1.1, 0.69), (1.1, 0.93), (0.72, 0.91), (0.455, 0.88)], samping=[(1.55, 0.915), (1.70, 0.70), (2.5, 0.69), (2.5, 0.93)], r=0.02, bola=[(0.60, 0.80, 0.05)], mangkuk=[(0.70, 0.808, 0.04)], drl=lambda V: V[:, 2] - 0.735)],
    gril=[dict(depan=[(0.0, 0.70), (0.45, 0.70), (0.425, 0.86), (0.0, 0.89)], simetris=True, r=0.02, bilah=3, tebal=0.014, dalam=0.04), dict(depan=[(0.0, 0.395), (0.50, 0.40), (0.45, 0.485), (0.0, 0.50)], simetris=True, r=0.02, bilah=1, dalam=0.03)],
    celah=[dict(samping=[(0.44, 1.71), (0.44, 0.52), (0.66, 0.51), (0.75, 0.60), (0.92, 0.70), (1.35, 0.76), (1.40, 0.92), (1.42, 1.09), (1.07, 1.64), (0.94, 1.735), (0.52, 1.75)], r=0.035), dict(samping=[(1.40, 0.64), (2.6, 0.64), (2.6, 0.0), (1.40, 0.0)], r=0)],
    lampu_belakang=[], gagang=[(0.55, 0.99)], mat_gagang="KT_Plastik", spion=((0.92, 1.20, 1.24), (0.16, 0.08, 0.22)), mat_spion="KT_Plastik", sein_samping=(1.45, 0.83),
    pelat_depan=(0.56, 0.01), warna_pelat="putih", nomor="L 8205 KP",
    cat_logam=0.18, cat_kasar=0.18, lencana_depan=(0.80, "kotak", 1.2),
    wiper=[((0.05, 1.155), (-0.48, 1.215)), ((0.52, 1.14), (0.02, 1.215))],
    dalam=dict(lantai=0.60, y=(0.42, 1.55), jok=[(0.78, 2, 0.5)], tinggi_jok=0.5, sandar=8, dasbor=(1.32, 1.12, 0.68), tebal_dasbor=0.2, miring_setir=50),
)


def rangka_sasis(g, t, y0, y1, z, x=0.36, tinggi=0.13, lebar=0.05, palang=6):
    """Dua balok kanal dan palang melintang."""
    for sx in (1, -1):
        g.balok((sx * x - lebar / 2, y0, z), (sx * x + lebar / 2, y1, z + tinggi), "KT_Besi_Hitam", 0.004 if t == DETAIL else 0)
    if t:
        for y in np.linspace(y0 + 0.1, y1 - 0.2, palang):
            g.balok((-x, y - 0.03, z + 0.02), (x, y + 0.03, z + tinggi - 0.02), "KT_Besi_Hitam")


def pegas_daun(g, t, y, r, x, pj=0.9, daun=4):
    """Pegas daun setengah elips di atas poros."""
    for sx in (1, -1):
        for i in range(pilih(t, 1, 3, daun)):
            l = pj / 2 * (1 - 0.2 * i)
            q = np.linspace(-l, l, 9)
            pts = np.c_[np.full(9, sx * x), y + q, r + 0.10 - i * 0.012 + 0.10 * (q / (pj / 2)) ** 2]
            g.sapu(kotak2(0.055, 0.010), pts, "KT_Besi_Hitam", tegak=True)
        g.kotak((sx * x, y, r + 0.05), (0.09, 0.12, 0.1), "KT_Besi_Hitam", 0.008 if t else 0)


def sepatbor(g, t, y, r, x0, x1, ra, mat="KT_Plastik"):
    a = np.radians(np.linspace(18, 162, pilih(t, 6, 12, 20)))
    for sx in (1, -1):
        P = np.array([[(sx * x, y + ra * math.cos(q), r + ra * math.sin(q)) for x in (x0, x1)] for q in a])
        g.kisi(P, mat, balik=sx > 0)
        g.kisi(P * [1, 1, 1] + [0, 0, -0.006], mat, balik=sx < 0)
        g.balok((sx * x0, y - ra - 0.012, r - ra * 0.42), (sx * x1, y - ra, r + 0.10), "KT_Karet")


def lampu_kotak(o_merah, o_sein, g, t, x, y, z, w=0.26, h=0.12):
    """Lampu belakang kotak kendaraan niaga."""
    for sx in (1, -1):
        g.kotak((sx * x, y + 0.02, z), (w + 0.02, 0.05, h + 0.02), "KT_Plastik", 0.006 if t else 0)
        o_merah.kotak((sx * (x + w * 0.08), y - 0.012, z), (w * 0.5, 0.03, h), "KT_Lampu_Merah", 0.006 if t else 0)
        (o_sein[0] if sx > 0 else o_sein[1]).kotak((sx * (x + w * 0.41), y - 0.012, z), (w * 0.17, 0.03, h), "KT_Lampu_Sein", 0.005 if t else 0)
        g.kotak((sx * (x - w * 0.33), y - 0.012, z), (w * 0.28, 0.03, h), "KT_Lampu_Mundur", 0.005 if t else 0)


def mobil_pikap(t):
    """Pikap bak datar: bak 2,505 x 1,745 m, dinding 0,36 m, pintu belakang bisa diturunkan."""
    def ekstra(o):
        g, r = o.g, PIKAP["roda"]["r"]
        merah, sein = Geo(), (Geo(), Geo())
        rangka_sasis(g, t, -2.18, 1.55, 0.44)
        xb = x_belok(PIKAP["roda"], PIKAP["belok"])
        g.balok((-xb, 0.42, 0.42), (xb, 1.62, 0.50), "KT_Besi_Hitam")
        g.balok((-0.72, 0.40, 0.50), (0.72, 0.76, 0.62), "KT_Besi_Hitam")
        for sx in (1, -1):  # ruang roda depan
            a = np.radians(np.linspace(-10, 190, pilih(t, 8, 12, 20)))
            P = np.array([[(sx * x, 1.1025 + 0.337 * math.cos(q), r + 0.337 * math.sin(q)) for x in (0.80, xb)] for q in a])
            g.kisi(P, "KT_Karet", balik=sx < 0)
            pts = [(sx * xb, *p[0, 1:]) for p in P]
            g.tambah(pts, [tuple(range(len(pts)))[::sx]], "KT_Karet")
        if t:
            pegas_daun(g, t, -1.1025, r, 0.36 + 0.07)
            g.silinder((-0.62, -1.1025, r), (0.62, -1.1025, r), 0.035, "KT_Besi_Hitam", 12)
            g.bola((0.0, -1.1025, r), 0.12, "KT_Besi_Hitam", pilih(t, 8, 12, 20), 8)
            g.balok((0.42, -0.35, 0.36), (0.70, 0.22, 0.58), "KT_Tangki", 0.03, 2)
            g.pipa(kurva([(-0.25, 0.5, 0.40), (-0.25, -0.6, 0.40), (-0.42, -1.5, 0.42), (-0.42, -2.1, 0.40)], 5), 0.022, "KT_Baja", 8)
        # bak
        y0, y1, w, z0, h = -2.255, 0.25, 0.8725, 0.70, 0.36
        g.balok((-w + 0.02, y0 + 0.03, z0 - 0.02), (w - 0.02, y1 - 0.03, z0 + 0.012), "KT_Cat")
        for y in np.linspace(y0 + 0.2, y1 - 0.2, pilih(t, 3, 5, 7)):
            g.balok((-w + 0.05, y - 0.025, z0 - 0.10), (w - 0.05, y + 0.025, z0 - 0.02), "KT_Besi_Hitam")
        def dinding(g, a, b, sumbu, ribs=True):
            """Panel bak berusuk mendatar. sumbu 0: dinding samping (sepanjang y)."""
            a, b = np.array(a, float), np.array(b, float)
            g.balok(a, b, "KT_Cat", 0.006 if t else 0)
            if t:
                c, s = (a + b) / 2, b - a
                for f in (0.12, 0.5, 0.88):
                    q = s.copy()
                    q[2], q[sumbu] = 0.045, s[sumbu] + 0.016
                    g.kotak((c[0], c[1], a[2] + s[2] * f), q, "KT_Cat", 0.007)
        for sx in (1, -1):
            dinding(g, (sx * w - 0.014, y0 + 0.05, z0 + 0.01), (sx * w + 0.014, y1, z0 + h), 0)
            if t:
                for y in np.linspace(y0 + 0.25, y1 - 0.25, 4):
                    g.kotak((sx * (w + 0.012), y, z0), (0.03, 0.06, 0.07), "KT_Baja", 0.006)
        dinding(g, (-w + 0.02, y1 - 0.03, z0 + 0.01), (w - 0.02, y1, z0 + h), 1)
        for x in (-0.55, 0.0, 0.55) if t else ():  # pelindung kabin
            g.pipa([(x, y1 - 0.015, z0 + h - 0.02), (x, y1 - 0.015, 1.62)], 0.016, "KT_Cat", 8)
        if t:
            g.pipa(kurva([(-w + 0.06, y1 - 0.015, z0 + h), (-w + 0.06, y1 - 0.015, 1.58), (-w + 0.12, y1 - 0.015, 1.64), (0, y1 - 0.015, 1.64), (w - 0.12, y1 - 0.015, 1.64), (w - 0.06, y1 - 0.015, 1.58), (w - 0.06, y1 - 0.015, z0 + h)], 3), 0.02, "KT_Cat", 8)
        p = simpul("Pintu_Bak", o.akar, (0, y0 + 0.02, z0 + 0.012), gerak="putar", sumbu_gerak=[1, 0, 0], sudut_gerak=95)
        q = Geo()
        dinding(q, (-w + 0.02, -0.014, 0.0), (w - 0.02, 0.014, h - 0.012), 1)
        if t == DETAIL:
            q.tulisan("KOTA JAYA", (0, -0.0235, h * 0.31), 0.075, "KT_Stiker_Tinta", 0.001, "xz", 0.015)
        objek("Pintu_Bak_Panel", q, p)
        sepatbor(g, t, -1.1025, r, 0.62, 0.82, 0.37) if t else None
        lampu_kotak(merah, sein, g, t, 0.66, y0 + 0.02, 0.585, 0.24, 0.10)
        if t == DETAIL:
            for i in range(6):
                xm = -0.39 + i * 0.13 + 0.065
                g.kotak((xm, y0 + 0.044, 0.50), (0.115, 0.008, 0.036), "KT_Reflektor_Merah" if i % 2 == 0 else "KT_Reflektor_Putih", 0.002)
        pelat(g, (0, y0 + 0.03, 0.575), -1, t, "putih", PIKAP["nomor"])
        g.balok((-0.82, y0 + 0.05, 0.50), (0.82, y0 + 0.09, 0.64), "KT_Besi_Hitam")
        objek("Lampu_Rem", merah, o.akar)
        for n, q in (("Sein_R_Belakang", sein[0]), ("Sein_L_Belakang", sein[1])):
            objek(n, q, o.akar)
    return rakit(PIKAP, t, "Mobil_Pikap", "#f2f3f3", ekstra)


CANTER = dict(
    sumbu=(1.675, -1.675), lengkung_di=(1.675,), tengah=1.95, lengkung=0.50, belok=40, massa=3000, flare=0.02, kolong=False,
    roda=dict(r=0.4025, lebar=0.205, velg=0.215, jejak=1.665),
    badan=dict(d=(2.785, 0.80, 0.06), b=(1.08, 0.88, 0.0), sisi=(2.57, 2.30, 2.05, 1.85, 1.66, 1.50, 1.38, 1.28, 1.21, 1.15), lebar=[(2.57, 0.93), (2.2, 0.965), (1.6, 0.972), (1.15, 0.965)]),
    baris=[
        ((0.44, 0.62, 0.70), (0.20, 0.22, 0.14)), ((0.37, 0.56, 0.65), (0.06, 0.03, 0.02)), ((0.415, 0.62, 0.70), (0.012, 0.01, 0.006)), ((0.56, 0.73, 0.80), (0.0, 0.016, 0.0)),
        ((0.70, 0.86, 0.92), (0.0, 0.012, 0.0)), ((0.83, 1.00, 1.06), (0.03, 0.004, 0.0)), ((1.03, 1.15, 1.20), (0.04, 0.0, 0.0)), ((1.21, 1.29, 1.34), (0.065, 0.008, 0.0)),
    ],
    pinggang=dict(d=(2.685, 0.82, 0.08), b=(1.09, 0.86, 0.0), sisi=(2.44, 2.20, 1.98, 1.80, 1.63, 1.48, 1.37, 1.28, 1.21, 1.155), lebar=[(2.44, 0.905), (1.9, 0.945), (1.155, 0.94)], z=(1.43, [(2.32, 1.385), (1.15, 1.42)], 1.43), zmin=1.28),
    atap=dict(d=(2.34, 0.76, 0.08), b=(1.12, 0.80, 0.0), sisi=(2.14, 1.98, 1.80, 1.68, 1.56, 1.46, 1.37, 1.30, 1.24, 1.20), lebar=[(2.14, 0.845), (1.6, 0.885), (1.2, 0.88)], z=(2.12, [(2.14, 2.09), (1.2, 2.14)], 2.13), tengah=[(2.34, 2.135), (2.0, 2.21), (1.5, 2.235), (1.12, 2.19)]),
    cembung=(0.02, 0.01, 0.0), gembung=(0.02, 0.015, 0.0),
    kaca_samping=[[(2.29, 1.42), (1.36, 1.45), (1.33, 1.48), (1.33, 1.98), (1.39, 2.025), (2.02, 2.01), (2.11, 1.965)]], r_kaca=0.05,
    kaca_depan=[(0.0, 1.43), (0.865, 1.405), (0.80, 2.045), (0.0, 2.075)], kaca_belakang=[(0.0, 1.52), (0.62, 1.52), (0.60, 1.90), (0.0, 1.91)],
    lampu_depan=[dict(depan=[(0.55, 0.79), (1.2, 0.77), (1.2, 0.99), (0.58, 0.985)], samping=[(2.42, 0.985), (2.52, 0.78), (3.3, 0.77), (3.3, 0.99)], r=0.025, bola=[(0.67, 0.885, 0.06)], mangkuk=[(0.80, 0.885, 0.05)])], lampu_belakang=[],
    gril=[dict(depan=[(0.0, 0.80), (0.50, 0.805), (0.53, 0.975), (0.0, 0.98)], simetris=True, r=0.02, bilah=3, tebal=0.016, dalam=0.05),
          dict(depan=[(0.0, 1.16), (0.60, 1.16), (0.60, 1.235), (0.0, 1.24)], simetris=True, r=0.02, bilah=2, tebal=0.01, dalam=0.03),
          dict(depan=[(0.0, 0.50), (0.46, 0.505), (0.46, 0.60), (0.0, 0.605)], simetris=True, r=0.02, bilah=1, dalam=0.04)],
    celah=[dict(samping=[(1.24, 2.03), (1.24, 0.84), (1.32, 0.86), (1.50, 0.96), (1.95, 0.98), (2.24, 0.95), (2.34, 1.05), (2.36, 1.38), (2.13, 1.95), (2.0, 2.02)], r=0.04), dict(samping=[(2.16, 0.725), (3.3, 0.725), (3.3, 0.0), (2.16, 0.0)], r=0),
           dict(depan=[(0.0, 1.05), (0.80, 1.05), (0.84, 1.36), (0.0, 1.385)], simetris=True, r=0.03)],
    gagang=[(1.36, 1.26)], mat_gagang="KT_Plastik", spion=((1.10, 2.30, 1.68), (0.16, 0.09, 0.34)), mat_spion="KT_Plastik", sein_samping=(2.40, 0.89),
    pelat_depan=(0.66, 0.01), warna_pelat="kuning", nomor="L 9074 UB",
    cat_logam=0.18, cat_kasar=0.18, lencana_depan=(1.20, "kotak", 1.35),
    wiper=[((0.08, 1.44), (-0.56, 1.51)), ((0.70, 1.42), (0.05, 1.51))],
    dalam=dict(lantai=0.98, y=(1.2, 2.5), jok=[(1.55, 2, 0.55)], tinggi_jok=0.55, sandar=6, dasbor=(2.26, 1.42, 0.82), tebal_dasbor=0.26, miring_setir=55),
)


def ruang_roda(g, t, y, r, ra, x0, x1):
    for sx in (1, -1):
        a = np.radians(np.linspace(-8, 188, pilih(t, 8, 12, 20)))
        P = np.array([[(sx * x, y + ra * math.cos(q), r + ra * math.sin(q)) for x in (x1, x0)] for q in a])
        g.kisi(P, "KT_Karet", balik=sx < 0)
        pts = [(sx * x0, *p[0, 1:]) for p in P]
        g.tambah(pts, [tuple(range(len(pts)))[::sx]], "KT_Karet")


def boks(g, akar, t, y0, y1, w, z0, z1, mat="KT_Karoseri", pintu=True):
    """Kotak karoseri aluminium: rangka tepi, rusuk samping, dua daun pintu belakang."""
    g.balok((-w, y0 + 0.03, z0), (w, y1, z1), mat, 0.012 if t else 0)
    if t:
        for sx in (1, -1):
            for y in np.linspace(y0 + 0.06, y1 - 0.04, pilih(t, 0, 6, 11)):
                g.balok((sx * w, y - 0.02, z0 + 0.06), (sx * (w + 0.012), y + 0.02, z1 - 0.06), "KT_Baja" if t == SEMI else mat, 0.004)
            for z in (z0 + 0.03, z1 - 0.03):
                g.balok((sx * (w - 0.01), y0 + 0.03, z - 0.035), (sx * (w + 0.018), y1 + 0.006, z + 0.035), "KT_Baja", 0.006)
        for x in (-w, w):
            g.balok((x - 0.02, y1 - 0.02, z0), (x + 0.02, y1 + 0.012, z1), "KT_Baja", 0.006)
    if not pintu:
        return
    for sx, n in ((1, "Pintu_Boks_R"), (-1, "Pintu_Boks_L")):
        p = simpul(n, akar, (sx * (w - 0.02), y0 + 0.02, 0), gerak="putar", sumbu_gerak=[0, 0, -sx], sudut_gerak=110)
        q = Geo().balok((-sx * 0.0, -0.03, z0 + 0.04), (-sx * (w - 0.03), 0.0, z1 - 0.04), mat, 0.008 if t else 0)
        if t:
            for f in (0.3, 0.72):
                x = -sx * (w - 0.03) * f
                q.pipa([(x, -0.045, z0 + 0.06), (x, -0.045, z1 - 0.06)], 0.012, "KT_Baja", 8)
                q.balok((x - 0.09, -0.055, z0 + 0.55), (x + 0.03, -0.045, z0 + 0.58), "KT_Baja", 0.003)
            for z in np.linspace(z0 + 0.25, z1 - 0.25, 3):
                q.balok((0.0, -0.042, z - 0.03), (-sx * 0.12, -0.028, z + 0.03), "KT_Baja", 0.004)
        objek(n + "_Panel", q, p)


def truk_boks(t):
    s = CANTER
    def ekstra(o):
        g, r = o.g, s["roda"]["r"]
        merah, sein = Geo(), (Geo(), Geo())
        rangka_sasis(g, t, -3.10, 2.45, 0.62, 0.40, 0.17, 0.065, 7)
        g.balok((-0.86, 1.18, 0.84), (0.86, 2.5, 0.95), "KT_Besi_Hitam").balok((-0.43, 1.25, 0.76), (0.43, 2.4, 0.86), "KT_Besi_Hitam")
        ruang_roda(g, t, 1.675, r, 0.502, x_belok(s["roda"], s["belok"]), 0.94)
        if t:
            for y in (1.675, -1.675):
                pegas_daun(g, t, y, r, 0.40, 1.15, 5)
                g.silinder((-0.74, y, r), (0.74, y, r), 0.05, "KT_Besi_Hitam", 12)
            g.bola((0, -1.675, r), 0.19, "KT_Besi_Hitam", pilih(t, 8, 12, 20), 8)
            g.silinder((0, -1.5, r + 0.05), (0, 0.9, 0.66), 0.045, "KT_Baja", 12)
            g.balok((0.55, -0.30, 0.45), (0.90, 0.55, 0.80), "KT_Tangki", 0.05, 2)
            g.balok((-0.88, 0.0, 0.48), (-0.56, 0.5, 0.80), "KT_Besi_Hitam", 0.02)
            for sx in (1, -1):  # pelindung samping
                for z in (0.55, 0.75):
                    g.balok((sx * 0.93, -1.0, z - 0.035), (sx * 0.955, 0.9, z + 0.035), "KT_Karoseri", 0.006)
            sepatbor(g, t, -1.675, r, 0.60, 0.98, 0.48)
        boks(g, o.akar, t, -3.175, 1.02, 1.0, 0.95, 3.05)
        for y in np.linspace(-2.9, 0.8, pilih(t, 3, 6, 9)):
            g.balok((-0.95, y - 0.03, 0.79), (0.95, y + 0.03, 0.95), "KT_Besi_Hitam")
        lampu_kotak(merah, sein, g, t, 0.74, -3.10, 0.70, 0.30, 0.11)
        g.balok((-0.9, -3.12, 0.60), (0.9, -3.06, 0.64), "KT_Besi_Hitam")
        if t == DETAIL:
            for i in range(8):
                xm = -0.80 + i * 0.20 + 0.10
                g.kotak((xm, -3.125, 0.62), (0.18, 0.008, 0.036), "KT_Reflektor_Merah" if i % 2 == 0 else "KT_Reflektor_Putih", 0.002)
            for sx in (1, -1):
                for ym in (-2.95, -1.05, 0.85):
                    g.kotak((sx * 1.016, ym, 1.02), (0.012, 0.075, 0.032), "KT_Lampu_Sein", 0.004)
                    g.kotak((sx * 1.016, ym, 2.98), (0.012, 0.075, 0.032), "KT_Lampu_Sein", 0.004)
        pelat(g, (0, -3.12, 0.70), -1, t, "kuning", s["nomor"])
        if t:
            for sx, arah in ((1, "yz"), (-1, "-yz")):
                g.tulisan("KOTA LOGISTIK", (sx * 1.014, -1.05, 2.2), 0.30, "KT_Garis_Biru", 0.002, arah, 0.02).tulisan("antar barang dalam dan luar kota", (sx * 1.014, -1.05, 1.88), 0.11, "KT_Stiker_Tinta", 0.002, arah)
        objek("Lampu_Rem", merah, o.akar)
        objek("Sein_R_Belakang", sein[0], o.akar)
        objek("Sein_L_Belakang", sein[1], o.akar)
    o = rakit(s, t, "Truk_Boks", "#e8b41c", ekstra, roda=False)
    pasang_roda_truk(o.akar, t, [("F", 1.675, 1.665, False), ("R", -1.675, 1.55, True)], 0.4025, 0.205, 0.215)
    return o
