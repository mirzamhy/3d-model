"""bajaj.py: bajaj roda tiga (RE 4 langkah) biru beratap kanvas hitam.

2,635 x 1,300 x 1,700 m, jarak sumbu 2,000, ban 4.00-8, radius putar 2,88 m. Roda depan tunggal pada setang.
"""
import math

import numpy as np

from rakit import *
from roda_dua import kemudi, setang, spatbor_motor

bahan("KT_Kanvas", "#23272b", 0.85, tekstur="kanvas", ubin=0.25, timbul=0.65)
bahan("KT_Jok_Bajaj", "#1d1f22", 0.7)
bahan("KT_Stiker", "#f7f8f8", 0.45)
_bundar = lambda x, z, r, n=16: [(x + r * math.cos(a), z + r * math.sin(a)) for a in np.linspace(0, TAU, n, endpoint=False)]

BAJAJ = dict(
    sumbu=(1.0, -1.0), lengkung_di=(-1.0,), lengkung=0.262, belok=50, massa=390, flare=0.016, sel=(None, 0.075, 0.030), sel_dalam=0.12, kolong=False, dalam_semi=True,
    cat_logam=0.20, cat_kasar=0.18,
    roda=dict(r=0.203, lebar=0.10, velg=0.112, jejak=1.14), tengah=0.25, tepi_kaca=0.20,
    badan=dict(d=(1.000, 0.27, 0.045), b=(-1.335, 0.50, 0.025), sisi=(0.80, 0.63, 0.45, 0.22, -0.05, -0.35, -0.65, -0.90, -1.08, -1.24), lebar=[(0.80, 0.505), (0.63, 0.580), (0.45, 0.622), (0.2, 0.636), (-1.0, 0.638), (-1.24, 0.622)]),
    baris=[
        ((0.31, 0.32, 0.39), (0.58, 0.12, 0.16)),
        ((0.275, 0.285, 0.36), (0.48, 0.035, 0.06)),
        ((0.30, 0.31, 0.385), (0.38, 0.010, 0.02)),
        ((0.41, 0.41, 0.47), (0.23, 0.0, 0.0)),
        ((0.54, 0.54, 0.60), (0.115, 0.0, 0.0)),
        ((0.68, 0.68, 0.73), (0.04, 0.0, 0.0)),
        ((0.81, 0.81, 0.85), (0.006, 0.0, 0.0)),
        ((0.92, 0.92, 0.95), (0.0, 0.004, 0.004)),
    ],
    pinggang=dict(d=(0.965, 0.30, 0.055), b=(-1.325, 0.50, 0.025), sisi=(0.77, 0.60, 0.43, 0.20, -0.05, -0.35, -0.65, -0.90, -1.08, -1.23), lebar=[(0.77, 0.505), (0.60, 0.575), (0.43, 0.612), (0.2, 0.626), (-1.23, 0.612)], z=(1.03, 1.03, 1.04), zmin=0.95),
    atap=dict(d=(0.735, 0.31, 0.055), b=(-1.215, 0.46, 0.030), sisi=(0.575, 0.47, 0.34, 0.14, -0.08, -0.35, -0.62, -0.86, -1.02, -1.13), lebar=[(0.575, 0.505), (0.34, 0.568), (0.1, 0.585), (-1.13, 0.560)], z=(1.545, 1.55, 1.475),
              tengah=[(0.735, 1.590), (0.45, 1.655), (-0.2, 1.700), (-0.9, 1.670), (-1.215, 1.545)]),
    cembung=(0.01, 0.004, 0.0), gembung=(0.030, 0.010, 0.012), r_kaca=0.05, r_kaca_depan=0.09, r_bukaan=0.06,
    kaca_samping=[], bukaan=[[(0.455, 1.045), (0.265, 1.485), (-0.80, 1.485), (-0.80, 1.045)]],
    kaca_depan=[(0.0, 1.085), (0.485, 1.075), (0.445, 1.490), (0.0, 1.520)], kaca_belakang=[(0.0, 1.155), (0.255, 1.155), (0.245, 1.345), (0.0, 1.345)],
    trim=[dict(atas=[(0.0, 0.520), (0.9, 0.520), (0.9, -2.0), (0.0, -2.0)], r=0, batas=(lambda V: np.maximum(1.045 - V[:, 2], np.where(V[:, 2] < 1.485, V[:, 1] + 0.80, -1.0)),), sederhana_samping=[[(1.0, 1.045), (1.0, 2.0), (-2.0, 2.0), (-2.0, 1.045)]], mat="KT_Kanvas", naik=0.006),
          dict(depan=[(0.0, 0.570), (0.200, 0.590), (0.460, 0.695), (0.560, 0.815), (0.530, 0.880), (0.330, 0.868), (0.0, 0.845)], simetris=True, r=0.03, mat="KT_Plastik", naik=0.004)],
    lampu_depan=[dict(depan=_bundar(0.345, 0.765, 0.070), r=0, bola=[(0.345, 0.765, 0.052)])],
    lampu_belakang=[dict(belakang=[(0.485, 0.660), (0.585, 0.660), (0.585, 0.880), (0.485, 0.880)], r=0.015, pita=[(lambda V: V[:, 2] - 0.705, "KT_Lampu_Mundur", "lampu"), (lambda V: 0.815 - V[:, 2], "KT_Lampu_Sein", "sein")])],
    gril=[dict(belakang=[(0.0, 0.620), (0.350, 0.620), (0.350, 0.900), (0.0, 0.900)], simetris=True, r=0.02, bilah=7, tebal=0.022, dalam=0.03, mat_bilah="KT_Cat")],
    celah=[dict(samping=[(0.440, 1.30), (0.440, 0.350), (-0.190, 0.350), (-0.190, 1.30)], r=0.04), dict(samping=[(-0.225, 1.30), (-0.225, 0.350), (-0.650, 0.350), (-0.735, 0.480), (-0.735, 1.30)], r=0.04),
           dict(belakang=[(0.0, 0.560), (0.440, 0.560), (0.440, 0.955), (0.0, 0.955)], simetris=True, r=0.03)],
    spion=((0.655, 0.700, 1.150), (0.10, 0.055, 0.175)), mat_spion="KT_Plastik", pelat_depan=(0.955, 0.012), pelat_belakang=(0.500, 0.012), warna_pelat="kuning", nomor="B 1096 FM",
    wiper=[((0.02, 1.10), (-0.27, 1.40))],
    dalam=dict(lantai=0.335, y=(-0.72, 0.50), jok=[]),
)
BAJAJ["kiri"] = dict(celah=[{**BAJAJ["celah"][0], "lepas": "Pintu_Depan"}, {**BAJAJ["celah"][1], "lepas": "Pintu_Belakang"}, BAJAJ["celah"][2]])
BAJAJ["gerak_pintu"] = {n: dict(gerak="putar", sumbu_gerak=[0, 0, -1], sudut_gerak=72, poros=[-0.63, y, 0.7]) for n, y in (("Pintu_Depan", 0.44), ("Pintu_Belakang", -0.225))}


def _dalam(g):
    b = "KT_Jok_Bajaj"
    g.kotak((0, 0.06, 0.52), (0.44, 0.42, 0.36), "KT_Cat", 0.02).kotak((0, 0.06, 0.735), (0.50, 0.44, 0.10), b, 0.035, 2).kotak((0, -0.185, 0.96), (0.46, 0.07, 0.30), b, 0.03, 2, R=(8, 0, 0))
    g.balok((-0.57, -0.98, 0.335), (0.57, -0.62, 0.60), "KT_Interior").kotak((0, -0.70, 0.655), (1.12, 0.46, 0.12), b, 0.04, 2).kotak((0, -0.935, 0.930), (1.12, 0.09, 0.50), b, 0.04, 2, R=(8, 0, 0))
    g.balok((-0.56, -0.275, 0.335), (0.56, -0.255, 0.80), "KT_Cat").silinder((-0.52, -0.265, 0.99), (0.52, -0.265, 0.99), 0.014, "KT_Krom", 10)
    for x in (-0.5, 0.5):
        g.silinder((x, -0.265, 0.78), (x, -0.265, 0.99), 0.014, "KT_Krom", 10)
    g.balok((-0.50, 0.60, 0.335), (0.50, 0.66, 0.95), "KT_Cat_Dalam")


BAJAJ["isi_dalam"] = [_dalam]


def bajaj(t):
    c, r = 22.0, 0.203
    sb = lambda z: 1.06 - z * math.tan(math.radians(c))

    def ekstra(o):
        g = o.g
        # lantai, gardan belakang, knalpot
        g.lempeng([(-0.55, -0.70), (0.55, -0.70), (0.55, 0.42), (0.30, 0.60), (-0.30, 0.60), (-0.55, 0.42)], 0.285, 0.325, "KT_Besi_Hitam")
        g.balok((-0.44, -1.24, 0.30), (0.44, -0.72, 0.62), "KT_Besi_Hitam")
        g.silinder((-0.52, -1.0, r), (0.52, -1.0, r), 0.035, "KT_Besi_Hitam", pilih(t, 6, 10, 16))
        for sx in (1, -1):  # rumah roda
            a = np.radians(np.linspace(-8, 188, pilih(t, 8, 12, 24)))
            P = np.array([[(sx * x, -1.0 + 0.266 * math.cos(q), r + 0.266 * math.sin(q)) for x in (0.600, 0.44)] for q in a])
            g.kisi(P, "KT_Karet", balik=sx < 0)
            pts = [(sx * 0.44, *p[0, 1:]) for p in P]
            g.tambah(pts, [tuple(range(len(pts)))[::sx]], "KT_Karet")
            if t:
                g.kotak((sx * 0.57, -1.295, 0.215), (0.16, 0.008, 0.20), "KT_Karet", 0.003)
        if t:
            g.silinder((-0.12, -1.24, 0.30), (0.26, -1.24, 0.30), 0.055, "KT_Baja", pilih(t, 8, 12, 20), tumpul=0.012)
            g.pipa([(0.26, -1.24, 0.30), (0.34, -1.26, 0.29), (0.34, -1.36, 0.28)], 0.017, "KT_Baja", 8)
            # bumper belakang, sein, lis karet
            g.pipa(kurva([(-0.60, -1.22, 0.475), (-0.55, -1.345, 0.475), (0, -1.375, 0.475), (0.55, -1.345, 0.475), (0.60, -1.22, 0.475)], pilih(t, 2, 4, 8)), 0.016, "KT_Plastik", 8)
            for sx in (1, -1):
                q = Geo().kotak((0, 0, 0.004), (0.135, 0.046, 0.014), "KT_Plastik", 0.004).kotak((0, 0, 0.011), (0.120, 0.034, 0.014), "KT_Lampu_Sein", 0.005)
                tempel(o, g, "depan", sx * 0.34, 0.955, q, 0.004) if sx > 0 else tempel(o, g, "depan", 0.34, 0.955, q, 0.004, -1)
            for sx in (1, -1):  # stiker bulat dan nomor lambung
                tempel(o, g, "samping", 0.14, 0.745, _cap(t), 0.0035, sx)
                tempel(o, g, "samping", 0.12, 0.475, Geo().tulisan("P 2727", (0, 0, 0), 0.055, "KT_Stiker", 0.0015, "xy", 0.008), 0.0035, sx)
            # jahitan kanvas: rusuk atap
            for y in (0.42, 0.06, -0.33, -0.74):
                p = [o.titik("atas", x, y)[0] + [0, 0, 0.005] for x in np.linspace(0.02, 0.50, pilih(t, 0, 6, 10))]
                p = np.array(p)
                g.pipa(np.vstack([p[::-1] * [-1, 1, 1], p]), 0.007, "KT_Kanvas", 6)
    o = rakit(BAJAJ, t, "Bajaj", "#1f7fd6", ekstra, roda=False)
    a = o.akar
    a["jari_roda"], a["caster"], a["trail"], a["roda_tiga"] = r, c, 0.06, 1
    me = {s: mesh(f"Roda_{'R' if s > 0 else 'L'}", roda_mobil(t, r, 0.10, 0.112, gaya="kaleng", mat_velg="KT_Baja", sisi=s)[0], 40) for s in (1, -1)}
    for s, h in ((-1, "L"), (1, "R")):
        objek(f"Wheel_R{h}", me[s], simpul(f"Hub_R{h}", a, (s * 0.57, -1.0, r)))
    st, lk = kemudi(a, (sb(0.90), 0.90), c)
    k = Geo()
    k.silinder((0, sb(0.46), 0.46), (0, sb(0.93), 0.93), 0.022, "KT_Besi_Hitam", pilih(t, 6, 10, 16))
    for s in (1, -1):
        k.sapu(kotak2(0.022, 0.05), kurva([(s * 0.03, sb(0.47), 0.47), (s * 0.082, 0.93, 0.42), (s * 0.085, 0.985, 0.30), (s * 0.085, 1.0, r)], pilih(t, 1, 3, 5)), "KT_Besi_Hitam", atas=(1, 0, 0))
    k.silinder((-0.10, 1.0, r), (0.10, 1.0, r), 0.012, "KT_Baja", 8)
    spatbor_motor(k, (1.0, r), r + 0.045, 12, 172, 0.092, "KT_Cat", t, 0.055, 0.004, 0.25)
    y0 = sb(0.94)
    setang(k, t, [(0, y0, 0.945), (0.12, y0 + 0.01, 0.955), (0.24, y0 - 0.07, 0.950), (0.34, y0 - 0.14, 0.935)], 0.013, 0.12, tuas=True)
    if t:
        k.kotak((0, y0 + 0.01, 0.965), (0.18, 0.09, 0.07), "KT_Plastik", 0.02, 2)
    objek("Kemudi", lk(k), st, sudut=40)
    objek("Wheel_F", me[1], st, lk.titik((0, 1.0, r)), rot=(-c, 0, 0))
    return a


def _cap(t):
    """Cap bulat bergerigi khas bajaj Jakarta, isinya nama fiktif."""
    n = pilih(t, 0, 20, 40)
    a = np.linspace(0, TAU, n, endpoint=False)
    R = 0.115 * (1 + 0.035 * np.cos(a * 10))
    luar_, dalam_ = np.c_[R * np.cos(a), R * np.sin(a)], np.c_[0.098 * np.cos(a), 0.098 * np.sin(a)]
    q = Geo().lempeng(luar_, 0, 0.0015, "KT_Stiker", lubang=[dalam_])
    q.tulisan("BAJAJ", (0, 0.018, 0), 0.034, "KT_Stiker", 0.0015, "xy", 0.008, 0.15).tulisan("KOTA", (0, -0.030, 0), 0.034, "KT_Stiker", 0.0015, "xy", 0.008, 0.13)
    return q
