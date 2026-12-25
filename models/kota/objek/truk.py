"""truk.py: truk kontainer (kepala truk 4x2 + kereta tempelan 40 kaki) dan peti kemas ISO 668."""
import math

import numpy as np

from van import *

WARNA_PETI = {"KT_Peti": "#9c2f24"}
bahan("KT_Peti", "#9c2f24", 0.55, 0.1)
bahan("KT_Peti_Lantai", "#4a3a2b", 0.9)

HINO = dict(
    sumbu=(1.79, -1.79), lengkung_di=(1.79,), tengah=2.1, lengkung=0.61, belok=40, massa=6200, flare=0.02, kolong=False,
    roda=dict(r=0.525, lebar=0.28, velg=0.286, jejak=2.04),
    badan=dict(d=(3.07, 0.98, 0.06), b=(1.02, 1.10, 0.0), sisi=(2.82, 2.52, 2.24, 1.98, 1.76, 1.58, 1.42, 1.30, 1.20, 1.11), lebar=[(2.82, 1.165), (2.4, 1.205), (1.6, 1.215), (1.11, 1.21)]),
    baris=[
        ((0.52, 0.80, 0.90), (0.22, 0.24, 0.16)), ((0.44, 0.74, 0.84), (0.07, 0.035, 0.02)), ((0.49, 0.80, 0.90), (0.014, 0.012, 0.006)), ((0.66, 0.96, 1.04), (0.0, 0.016, 0.0)),
        ((0.84, 1.12, 1.18), (0.0, 0.012, 0.0)), ((1.02, 1.26, 1.32), (0.035, 0.004, 0.0)), ((1.24, 1.42, 1.48), (0.045, 0.0, 0.0)), ((1.44, 1.56, 1.62), (0.06, 0.008, 0.0)),
    ],
    pinggang=dict(d=(2.985, 1.0, 0.09), b=(1.03, 1.08, 0.0), sisi=(2.70, 2.42, 2.17, 1.94, 1.73, 1.56, 1.41, 1.29, 1.20, 1.115), lebar=[(2.70, 1.14), (2.2, 1.185), (1.115, 1.18)], z=(1.72, [(2.70, 1.665), (1.1, 1.70)], 1.71), zmin=1.55),
    atap=dict(d=(2.68, 0.94, 0.10), b=(1.06, 1.00, 0.0), sisi=(2.44, 2.24, 2.04, 1.85, 1.68, 1.54, 1.41, 1.31, 1.22, 1.15), lebar=[(2.44, 1.06), (1.8, 1.11), (1.15, 1.105)], z=(2.58, [(2.44, 2.55), (1.15, 2.61)], 2.60), tengah=[(2.68, 2.60), (2.3, 2.70), (1.7, 2.745), (1.06, 2.70)]),
    cembung=(0.02, 0.01, 0.0), gembung=(0.02, 0.015, 0.0),
    kaca_samping=[[(2.60, 1.70), (1.56, 1.74), (1.52, 1.78), (1.52, 2.42), (1.59, 2.48), (2.30, 2.46), (2.42, 2.40)]], r_kaca=0.06,
    kaca_depan=[(0.0, 1.73), (1.09, 1.70), (1.01, 2.47), (0.0, 2.52)], kaca_belakang=[(0.0, 1.90), (0.50, 1.90), (0.50, 2.35), (0.0, 2.35)],
    lampu_depan=[dict(depan=[(0.70, 0.68), (1.5, 0.66), (1.5, 0.92), (0.72, 0.90)], samping=[(2.74, 0.91), (2.82, 0.67), (3.7, 0.66), (3.7, 0.92)], r=0.03, bola=[(0.83, 0.79, 0.075)], mangkuk=[(1.0, 0.79, 0.06)])], lampu_belakang=[],
    gril=[dict(depan=[(0.0, 1.08), (0.72, 1.08), (0.76, 1.42), (0.0, 1.45)], simetris=True, r=0.03, bilah=5, tebal=0.02, dalam=0.06),
          dict(depan=[(0.0, 0.57), (0.60, 0.575), (0.60, 0.72), (0.0, 0.725)], simetris=True, r=0.03, bilah=2, dalam=0.05)],
    celah=[dict(samping=[(1.42, 2.53), (1.42, 1.12), (1.55, 1.14), (1.74, 1.20), (2.14, 1.20), (2.55, 1.12), (2.66, 1.24), (2.70, 1.64), (2.50, 2.42), (2.34, 2.52)], r=0.05), dict(samping=[(2.40, 0.98), (3.7, 0.98), (3.7, 0.0), (2.40, 0.0)], r=0),
           dict(depan=[(0.0, 1.0), (0.98, 1.0), (1.05, 1.64), (0.0, 1.67)], simetris=True, r=0.04)],
    gagang=[(1.56, 1.50)], mat_gagang="KT_Plastik", spion=((1.40, 2.62, 2.08), (0.18, 0.1, 0.44)), mat_spion="KT_Plastik", sein_samping=(2.68, 0.80),
    pelat_depan=(0.86, 0.01), warna_pelat="kuning", nomor="L 8520 UT",
    cat_logam=0.18, cat_kasar=0.18, lencana_depan=(1.28, "kotak", 1.6),
    wiper=[((0.1, 1.74), (-0.66, 1.84)), ((0.86, 1.72), (0.08, 1.84))],
    dalam=dict(lantai=1.22, y=(1.12, 2.85), jok=[(1.80, 2, 0.6)], tinggi_jok=0.62, sandar=6, dasbor=(2.52, 1.72, 1.06), tebal_dasbor=0.32, miring_setir=52),
)


def peti_kemas(g, akar, t, panjang=12.192, tinggi=2.591, mat="KT_Peti", merek="KOTA LINE", nomor="KTLU 408215 6", pintu=True, awal=(0, 0, 0)):
    """Peti kemas ISO: dinding bergelombang trapesium, tiang dan tuang sudut, pintu berpalang. Pusat alas di awal, pintu menghadap -Y."""
    L, W, H = panjang / 2, 2.438 / 2, tinggi
    q = Geo()
    if t == SEDERHANA:
        q.balok((-W, -L, 0), (W, L, H), mat)
        for sx in (1, -1):
            for y in np.linspace(-L + 0.5, L - 0.5, 8 if panjang > 8 else 5):
                q.balok((sx * W, y - 0.1, 0.2), (sx * (W - 0.03), y + 0.1, H - 0.2), mat)
    else:
        # gelombang: periode 0,278 m, dalam 36 mm
        def gelombang(p, dalam):
            n = max(4, int(round(p / 0.278)))
            u = np.linspace(0, p, n + 1)
            w = p / n
            return np.array([v for a in u[:-1] for v in ((a, 0), (a + w * 0.26, 0), (a + w * 0.5, -dalam), (a + w * 0.76, -dalam))] + [(p, 0)])
        z0, z1 = 0.155, H - 0.10
        for sx in (1, -1):
            u = gelombang(2 * L - 0.30, 0.036)
            P = np.array([[(sx * (W - 0.006 + d), -L + 0.15 + a, z) for z in (z0, z1)] for a, d in u])
            q.kisi(P, mat, balik=sx < 0)
        u = gelombang(2 * W - 0.24, 0.045)
        q.kisi(np.array([[(-W + 0.12 + a, L - 0.012 + d, z) for z in (z0, z1)] for a, d in u]), mat, balik=True)
        # atap bergelombang tipis
        u = gelombang(2 * L - 0.24, 0.02)
        q.kisi(np.array([[(x, -L + 0.12 + a, H - 0.022 + d) for x in (-W + 0.06, W - 0.06)] for a, d in u]), mat, balik=True)
        for sx in (1, -1):
            q.balok((sx * W, -L + 0.1, 0.0), (sx * (W - 0.055), L - 0.1, 0.155), mat, 0.006)
            q.balok((sx * W, -L + 0.1, H - 0.10), (sx * (W - 0.06), L - 0.1, H - 0.02), mat, 0.006)
            for sy in (1, -1):
                q.balok((sx * W, sy * L, 0.1), (sx * (W - 0.12), sy * (L - 0.15), H - 0.1), mat, 0.01)
        for y in (L, -L):
            s = 1 if y > 0 else -1
            q.balok((-W + 0.1, y, 0.0), (W - 0.1, y - s * 0.06, 0.155), mat, 0.006)
            q.balok((-W + 0.1, y, H - 0.10), (W - 0.1, y - s * 0.06, H - 0.015), mat, 0.006)
        q.balok((-W + 0.05, -L + 0.05, 0.12), (W - 0.05, L - 0.05, 0.15), "KT_Peti_Lantai")
    # tuang sudut 178 x 162 x 118 mm, berlubang
    for sx in (1, -1):
        for sy in (1, -1):
            for z in (0, H - 0.118):
                q.balok((sx * (W + 0.004), sy * (L + 0.004), z), (sx * (W - 0.162), sy * (L - 0.178), z + 0.118), "KT_Peti_Sudut" if t else mat, 0.008 if t == DETAIL else 0)
                if t == DETAIL:
                    q.kotak((sx * (W + 0.004), sy * (L - 0.089), z + 0.059), (0.006, 0.08, 0.055), "KT_Karet", 0.002)
                    q.kotak((sx * (W - 0.08), sy * (L + 0.004), z + 0.059), (0.08, 0.006, 0.055), "KT_Karet", 0.002)
    if t:
        for sx in (1, -1):
            arah = "yz" if sx > 0 else "-yz"
            q.tulisan(merek, (sx * (W + 0.0005), 0.0, H * 0.56), 0.62 if panjang > 8 else 0.42, "KT_Stiker", 0.003, arah, 0.02, panjang * 0.62)
            if t == DETAIL:
                q.tulisan(nomor, (sx * (W + 0.0005), sx * (L - 1.0), H - 0.32), 0.11, "KT_Stiker", 0.002, arah)
    g.gabung(q, geser=awal)
    if not pintu or t == SEDERHANA:
        return g
    a = np.asarray(awal, float)
    for sx, n in ((1, "Pintu_Peti_R"), (-1, "Pintu_Peti_L")):
        d = Geo()
        w = W - 0.125
        d.balok((0, 0.0, 0.17), (-sx * (w - 0.006), 0.045, H - 0.115), mat, 0.004)
        for z in np.linspace(0.45, H - 0.45, 4):  # tekukan daun pintu
            d.kotak((-sx * w / 2, 0.002, z), (w * 0.86, 0.03, 0.30), mat, 0.012)
        for f in (0.24, 0.72):
            x = -sx * w * f
            d.pipa([(x, -0.035, 0.12), (x, -0.035, H - 0.06)], 0.017, "KT_Baja", 8 if t == DETAIL else 6)
            d.balok((x - 0.02, -0.055, 1.02), (x - sx * 0.30, -0.04, 1.06), "KT_Baja", 0.004)
            for z in (0.4, 1.0, 1.7, H - 0.3) if t == DETAIL else ():
                d.kotak((x, -0.03, z), (0.09, 0.03, 0.06), "KT_Baja", 0.004)
        if t == DETAIL:
            for z in (0.35, 0.95, 1.6, H - 0.35):
                d.kotak((0.0, -0.005, z), (0.05, 0.05, 0.12), "KT_Baja", 0.006)
            if sx > 0:
                d.tulisan(nomor, (-sx * w * 0.5, -0.02, H - 0.36), 0.09, "KT_Stiker", 0.004, "xz")
        p = simpul(n, akar, a + [sx * w, -L + 0.012, 0], gerak="putar", sumbu_gerak=[0, 0, -sx], sudut_gerak=110)
        objek(n + "_Panel", d, p)
    return g


def _peti(t, panjang, warna, nama, merek, nomor, tinggi=2.591):
    MAT["KT_Peti"]["warna"] = warna
    bahan("KT_Peti_Sudut", warna, 0.5, 0.2)
    a = simpul(nama, massa=2300 if panjang < 8 else 3800, panjang=panjang)
    g = Geo()
    peti_kemas(g, a, t, panjang, tinggi, merek=merek, nomor=nomor)
    objek("Badan", g, a)


def kontainer(t):
    _peti(t, 12.192, "#1f5d93", "Kontainer_40", "KOTA LINE", "KTLU 408215 6")


def kontainer_20(t):
    _peti(t, 6.058, "#a8402c", "Kontainer_20", "NUSA CARGO", "NSCU 205118 3")


def truk_kontainer(t):
    """Kepala truk + kereta tempelan. Simpul Kingpin adalah engsel gandengan; roda kereta di bawah simpul Kereta."""
    s = HINO
    bahan("KT_Peti_Sudut", "#1f5d93", 0.5, 0.2)
    MAT["KT_Peti"]["warna"] = "#1f5d93"
    def ekstra(o):
        g, r = o.g, 0.525
        merah, sein = Geo(), (Geo(), Geo())
        rangka_sasis(g, t, -2.62, 2.75, 0.80, 0.42, 0.24, 0.08, 6)
        g.balok((-1.1, 1.14, 1.08), (1.1, 2.8, 1.19), "KT_Besi_Hitam").balok((-0.46, 1.2, 1.00), (0.46, 2.7, 1.12), "KT_Besi_Hitam")
        ruang_roda(g, t, 1.79, r, 0.612, x_belok(s["roda"], s["belok"]), 1.17)
        g.balok((-0.98, -2.64, 0.74), (0.98, -2.60, 0.86), "KT_Besi_Hitam")  # palang lampu belakang
        for y in (-0.05, 0.40):  # siku aki dan tangki
            g.balok((-0.66, y - 0.03, 0.82), (0.66, y + 0.03, 0.90), "KT_Besi_Hitam")
        if t:
            for y in (1.79, -1.79):
                pegas_daun(g, t, y, r, 0.42, 1.4, 6)
                g.silinder((-0.86, y, r), (0.86, y, r), 0.065, "KT_Besi_Hitam", 12)
            g.bola((0, -1.79, r), 0.24, "KT_Besi_Hitam", pilih(t, 8, 12, 20), 8)
            g.silinder((0, -1.6, r + 0.06), (0, 0.9, 0.84), 0.06, "KT_Baja", 12)
            g.silinder((0.92, -0.75, 0.72), (0.92, 0.55, 0.72), 0.30, "KT_Baja", pilih(t, 8, 16, 32), tumpul=0.03)
            for y in (-0.45, 0.25):
                g.bubut([(0.308, -0.03), (0.308, 0.03)], "KT_Besi_Hitam", 24, (0.92, y, 0.72), (0, 1, 0))
            g.balok((-1.18, -0.2, 0.46), (-0.62, 0.55, 0.96), "KT_Besi_Hitam", 0.03)
            g.pipa([(-0.98, 0.86, 0.9), (-0.98, 0.86, 2.75), (-0.98, 0.80, 2.92)], 0.065, "KT_Baja", 14)
            if t == DETAIL:
                g.bubut([(0.056, 0.0), (0.068, 0.0), (0.068, 0.12), (0.058, 0.12), (0.058, 0.01)], "KT_Krom", 18, (-0.98, 0.84, 2.82), (0, -0.35, 0.94))
                g.silinder((-0.98, 0.84, 2.82), (-0.98, 0.805, 2.915), 0.057, "KT_Karet", 16)
            sepatbor(g, t, -1.79, r, 0.70, 1.23, 0.60)
            for z in (0.48, 0.80):  # tangga kabin
                for sx in (1, -1):
                    g.balok((sx * 1.02, 2.46, z), (sx * 1.17, 2.86, z + 0.03), "KT_Baja", 0.006)
            for x, m in ((-0.25, "KT_Garis_Merah"), (0.0, "KT_Garis_Biru"), (0.25, "KT_Plastik")):  # selang rem
                g.pipa(kurva([(x, 1.0, 1.55), (x, 0.55, 1.42), (x * 0.6, 0.0, 1.62), (x * 0.3, -0.7, 1.60)], 6), 0.016, m, 8)
        # roda kelima
        p = [(math.cos(a) * 0.48, math.sin(a) * 0.48) for a in np.radians(np.linspace(-50, 230, pilih(t, 10, 18, 32)))]
        p = [*p, (-0.30, -0.62), (-0.10, -0.62), (0, -0.12), (0.10, -0.62), (0.30, -0.62)]
        q = Geo().lempeng(np.array(p)[::-1] if False else np.array(cembung_pelat(p)), 1.20, 1.25, "KT_Besi_Hitam")
        g.gabung(q, geser=(0, -1.70, 0))
        g.balok((-0.50, -1.95, 1.04), (0.50, -1.45, 1.20), "KT_Besi_Hitam")
        lampu_kotak(merah, sein, g, t, 0.80, -2.64, 0.78, 0.34, 0.13)
        objek("Lampu_Rem", merah, o.akar)
        objek("Sein_R_Belakang", sein[0], o.akar)
        objek("Sein_L_Belakang", sein[1], o.akar)
    o = rakit(s, t, "Truk_Kontainer", "#d8dde0", ekstra, roda=False)
    pasang_roda_truk(o.akar, t, [("F", 1.79, 2.04, False), ("R", -1.79, 1.82, True)], 0.525, 0.28, 0.286)
    # kereta tempelan
    yk, rk = -1.70, 0.525
    k = simpul("Kingpin", o.akar, (0, yk, 1.25))
    # asal kereta = kingpin; roda belakang di 8,95 dan 10,26 m di belakangnya
    g, merah, sein = Geo(), Geo(), (Geo(), Geo())
    Z = -1.25
    for sx in (1, -1):
        prof = [(1.0, 1.30), (1.0, 1.48), (-11.35, 1.48), (-11.35, 1.12), (-2.3, 1.12), (-1.6, 1.30)]
        g.lempeng(np.array(prof) + [0, Z], sx * 0.42, sx * 0.52, "KT_Rangka", "yz")
    for y in np.linspace(0.8, -11.2, pilih(t, 5, 9, 13)):
        g.balok((-1.19, y - 0.06, 1.34 + Z), (1.19, y + 0.06, 1.48 + Z), "KT_Rangka", 0.004 if t == DETAIL else 0)
    g.balok((-0.55, -0.6, 1.25 + Z), (0.55, 0.95, 1.30 + Z), "KT_Rangka")
    g.silinder((0, 0, 1.13 + Z), (0, 0, 1.26 + Z), 0.045, "KT_Baja", 16)
    g.balok((-0.84, -2.81, 1.12 + Z), (0.84, -2.69, 1.34 + Z), "KT_Rangka")  # palang kaki penyangga
    kaki = simpul("Kaki_Penyangga", k, (0, -2.75, 1.12 + Z), gerak="geser", sumbu_gerak=[0, 0, -1], jarak_gerak=0.42)
    q = Geo()
    for sx in (1, -1):
        g.balok((sx * 0.72, -2.83, 0.62 + Z), (sx * 0.86, -2.67, 1.34 + Z), "KT_Rangka")
        q.balok((sx * 0.74, -0.06, -0.62), (sx * 0.84, 0.06, 0.1), "KT_Baja").balok((sx * 0.64, -0.14, -0.66), (sx * 0.94, 0.14, -0.62), "KT_Baja")
    objek("Kaki", q, kaki)
    poros = (-8.95, -10.26)
    if t:
        for y in poros:
            pegas_daun(g.ubah(geser=(0, 0, -Z)), t, y, rk, 0.47, 1.1, 5)
            g.silinder((-0.86, y, rk), (0.86, y, rk), 0.07, "KT_Besi_Hitam", 12)
            g.ubah(geser=(0, 0, Z))
        h = Geo()
        for y in poros:
            sepatbor(h, t, y, rk, 0.70, 1.23, 0.58)
        g.gabung(h, geser=(0, 0, Z))
        for sx in (1, -1):  # pelindung samping dan siku penyangganya
            for y in (-7.9, -5.7, -3.5):
                g.balok((sx * 0.42, y - 0.03, 0.88 + Z), (sx * 1.195, y + 0.03, 0.96 + Z), "KT_Rangka").balok((sx * 0.43, y - 0.03, 0.88 + Z), (sx * 0.51, y + 0.03, 1.32 + Z), "KT_Rangka").balok((sx * 1.15, y - 0.03, 0.58 + Z), (sx * 1.195, y + 0.03, 0.96 + Z), "KT_Rangka")
            for z in (0.62, 0.92):
                g.balok((sx * 1.19, -8.1, z + Z - 0.04), (sx * 1.22, -3.3, z + Z + 0.04), "KT_Karoseri", 0.006)
    h, m2, s2 = Geo(), Geo(), (Geo(), Geo())
    h.balok((-1.15, -11.42, 0.66), (1.15, -11.34, 0.80), "KT_Garis_Merah" if t else "KT_Rangka")
    if t == DETAIL:
        for i in range(10):
            xm = -1.0 + i * 0.20 + 0.10
            h.kotak((xm, -11.426, 0.73), (0.18, 0.008, 0.044), "KT_Reflektor_Merah" if i % 2 == 0 else "KT_Reflektor_Putih", 0.002)
        for sx in (1, -1):
            for ym in (-1.6, -4.4, -7.2, -10.4):
                h.kotak((sx * 0.528, ym, 1.38), (0.014, 0.09, 0.036), "KT_Lampu_Sein", 0.004)
    for sx in (1, -1):
        h.balok((sx * 0.42, -11.40, 0.72), (sx * 0.52, -11.30, 1.30), "KT_Rangka")
    h.balok((-1.08, -11.415, 0.92), (1.08, -11.36, 1.08), "KT_Rangka")  # papan lampu dan pelat
    lampu_kotak(m2, s2, h, t, 0.86, -11.43, 1.0, 0.36, 0.13)
    pelat(h, (0, -11.42, 1.0), -1, t, "kuning", "L 9310 UX")
    g.gabung(h, geser=(0, 0, Z))
    objek("Kereta", g, k)
    objek("Lampu_Rem_Kereta", m2.ubah(geser=(0, 0, Z)), k)
    for n, q in (("Sein_R_Kereta", s2[0]), ("Sein_L_Kereta", s2[1])):
        objek(n, q.ubah(geser=(0, 0, Z)), k)
    pasang_roda_truk(k, t, [("T1", poros[0], 1.82, True), ("T2", poros[1], 1.82, True)], rk, 0.28, 0.286, setir=())
    for n in ("T1", "T2"):
        for h_ in "LR":
            bpy.data.objects[f"Hub_{n}{h_}"].location.z = rk + Z
    kt = simpul("Kontainer", k, (0, -5.18, 1.48 + Z))
    q = Geo()
    peti_kemas(q, kt, t)
    objek("Kontainer_Badan", q, kt)
    return o


def cembung_pelat(p):
    """Urutan titik pelat roda kelima (busur lalu celah masuk kingpin), berlawanan jarum jam."""
    return np.asarray(p, float)


bahan("KT_Rangka", "#b3261e", 0.5, 0.2)
