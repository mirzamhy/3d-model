"""bus.py: bus kota 12 m lantai rendah, bus gandeng 18 m, KRL, dan MRT.

Bus: sasis jarak sumbu 5,95 m, badan 12 x 2,5 x 3,3 m, ban 11.00 R22.5. KRL: 20 x 2,8 m, spur 1.067 mm. MRT: 20 x 2,95 m.
"""
import math

import numpy as np

from rakit import *

bahan("KT_LED", "#ffb02e", 0.4, pijar=2.2)
bahan("KT_Tiang_Kuning", "#f4b416", 0.35)
bahan("KT_Bus_Dalam", "#d9dcdc", 0.7)
bahan("KT_Lantai", "#7d8286", 0.85)
bahan("KT_Jok_Biru", "#28558c", 0.75)
bahan("KT_Harmonika", "#26282a", 0.8, dua_sisi=True)
bahan("KT_Stiker", "#f7f8f8", 0.45)
bahan("KT_Stiker_Tinta", "#18212b", 0.5)
bahan("KT_Pita_A", "#0f5fae", 0.3, pernis=1.0)
bahan("KT_Baja_KRL", "#c3c8cc", 0.34, 0.75)
bahan("KT_Alas_KRL", "#3a3e42", 0.7, 0.3)

persegi = lambda y0, y1, z0, z1: [(y1, z0), (y0, z0), (y0, z1), (y1, z1)]


def badan_kotak(y1, y0, w, z, zp, za, zt, *, ns=11, miring_depan=0.16, miring_belakang=0.06, muka=0.96, sudut=0.34, wa=0.92, lk=0.06):
    """Spesifikasi kulit kotak (bus/kereta). z = z ambang, zp = pinggang, za = tepi atap, zt = puncak atap."""
    s0, s1 = y1 - sudut, y0 + sudut * 0.8
    sisi = np.linspace(s0, s1, ns)
    geser = lambda d, b: tuple(np.linspace(s0 - d, s1 + b, ns))
    h = zp - z
    f = (0.10, 0.0, 0.05, 0.22, 0.40, 0.58, 0.74, 0.88)
    i = ((0.10, 0.09, 0.09), (0.03, 0.02, 0.02), (0.006, 0.004, 0.004), (0, 0, 0), (0, 0, 0), (0.004, 0, 0), (0.008, 0, 0), (0.014, 0, 0))
    return dict(
        badan=dict(d=(y1, w * muka, lk), b=(y0, w * muka, lk * 0.5), sisi=tuple(sisi), lebar=w),
        baris=[((z + h * a, z + h * a, z + h * a), b) for a, b in zip(f, i)],
        pinggang=dict(d=(y1 - miring_depan * 0.2, w * muka, lk), b=(y0 + miring_belakang * 0.2, w * muka, lk * 0.5), sisi=geser(miring_depan * 0.2, miring_belakang * 0.2), lebar=w, z=(zp, zp, zp), zmin=z),
        atap=dict(d=(y1 - miring_depan, w * muka * wa, lk), b=(y0 + miring_belakang, w * muka * wa, lk * 0.5), sisi=geser(miring_depan, miring_belakang), lebar=w * wa, z=(za, za, za), tengah=[(y1 - miring_depan, za + (zt - za) * 0.55), (y1 - miring_depan - 0.7, zt), (y0 + 0.6, zt), (y0 + miring_belakang, za + (zt - za) * 0.6)]),
        cembung=(0, 0, 0), gembung=(0.012, 0.006, 0.006))


def jendela_pintu(daftar, mat="KT_Plastik"):
    """[(nama, y0, y1, z0, z1)] -> (jendela daun pintu, peta nama, celah lepas)."""
    kc, peta, cl = [], {}, []
    for n, (nama, y0, y1, z0, z1, kaca) in enumerate(daftar):
        kc.append(persegi(y0 + 0.07, y1 - 0.07, *kaca))
        peta[n] = nama
        cl.append(dict(samping=persegi(y0, y1, z0, z1), r=0.02, lepas=nama, mat=mat))
    return kc, peta, cl


Y1, Y0 = 5.625, -6.375
_pj = [("Pintu_1A", 4.80, 5.28, 0.36, 2.52, (0.62, 2.40)), ("Pintu_1B", 4.30, 4.78, 0.36, 2.52, (0.62, 2.40)), ("Pintu_2A", 0.01, 0.63, 0.36, 2.52, (0.62, 2.40)), ("Pintu_2B", -0.63, -0.01, 0.36, 2.52, (0.62, 2.40))]
_kc, _pt, _cl = jendela_pintu(_pj)
_z = (1.18, 2.56)
_kiri_j = [persegi(3.42, 4.18, 1.18, 2.56), persegi(1.98, 3.34, *_z), persegi(0.80, 1.90, *_z), persegi(-1.98, -0.80, *_z), persegi(-3.42, -2.06, *_z), persegi(-4.86, -3.50, 1.42, 2.56), persegi(-6.02, -4.94, 1.55, 2.56)]
_kanan_j = [[(5.36, 1.16), (4.42, 1.16), (4.42, 2.56), (5.30, 2.56)], persegi(3.02, 4.34, *_z), persegi(1.62, 2.94, *_z), persegi(0.22, 1.54, *_z), persegi(-1.18, 0.14, *_z), persegi(-2.58, -1.26, *_z), persegi(-3.98, -2.66, *_z), persegi(-5.0, -4.06, 1.42, 2.56), persegi(-6.02, -5.08, 1.55, 2.56)]
_bumper = [dict(samping=[(3.75, 0.62), (7.0, 0.62), (7.0, 0.0), (3.75, 0.0)], r=0), dict(samping=[(-3.75, 0.62), (-7.0, 0.62), (-7.0, 0.0), (-3.75, 0.0)], r=0)]

BUS = dict(
    **badan_kotak(Y1, Y0, 1.245, 0.30, 1.16, 3.00, 3.22, miring_depan=0.20, lk=0.09),
    sumbu=(2.975, -2.975), lengkung=0.60, belok=46, massa=11500, flare=0.006, sel=(None, 0.22, 0.10), sel_dalam=0.3, mat_dalam="KT_Bus_Dalam", kolong=False,
    roda=dict(r=0.525, lebar=0.28, velg=0.286, jejak=2.12),
    kaca_samping=_kanan_j, hitam_akhir=[persegi(-6.10, 5.40, 1.08, 2.63)], r_kaca=0.05,
    kaca_depan=[(0.0, 1.18), (1.13, 1.20), (1.06, 2.50), (0.0, 2.53)], kaca_belakang=[(0.0, 1.95), (0.92, 1.95), (0.90, 2.62), (0.0, 2.64)], r_kaca_depan=0.09,
    lampu_depan=[dict(depan=[(0.70, 0.66), (1.4, 0.70), (1.4, 0.95), (0.86, 0.90)], samping=[(5.30, 0.95), (5.36, 0.66), (6.5, 0.66), (6.5, 0.95)], r=0.03, bola=[(0.90, 0.78, 0.055), (1.04, 0.80, 0.055)], drl=lambda V: V[:, 2] - 0.715)],
    lampu_belakang=[dict(belakang=[(1.0, 0.86), (1.14, 0.86), (1.14, 1.46), (1.0, 1.46)], r=0.03, pita=[(lambda V: V[:, 2] - 1.02, "KT_Lampu_Mundur", "lampu"), (lambda V: 1.29 - V[:, 2], "KT_Lampu_Sein", "sein")])],
    gril=[dict(depan=[(0.0, 0.42), (0.62, 0.42), (0.58, 0.56), (0.0, 0.57)], simetris=True, r=0.03, bilah=2, dalam=0.04), dict(belakang=[(0.0, 0.62), (0.80, 0.62), (0.80, 1.36), (0.0, 1.36)], simetris=True, r=0.04, bilah=9, tebal=0.03, dalam=0.05),
          dict(samping=persegi(-5.75, -4.75, 0.72, 1.18), r=0.03, bilah=5, tebal=0.03, dalam=0.05)],
    trim=[dict(depan=[(0.0, 1.10), (1.19, 1.12), (1.10, 2.98), (0.0, 3.0)], simetris=True, r=0.08, mat="KT_Kaca_Gelap")],
    celah=[*_bumper, dict(belakang=[(0.0, 0.58), (0.92, 0.58), (0.92, 1.80), (0.0, 1.80)], simetris=True, r=0.05), dict(samping=persegi(-0.6, 1.0, 0.42, 0.98), r=0.04), dict(samping=persegi(-2.1, -0.7, 0.42, 0.98), r=0.04)],
    spion=None, pelat_depan=(0.50, 0.012), pelat_belakang=(0.45, 0.012), warna_pelat="kuning", nomor="L 7012 UB",
    cat_logam=0.20, cat_kasar=0.18, lencana_depan=(0.94, "kotak", 1.6),
    wiper=[((0.12, 1.20), (-0.92, 1.42)), ((1.02, 1.22), (0.16, 1.42))],
    dalam=dict(lantai=0.38, y=(-2.2, 5.3), jok=[]),
)
del BUS["spion"]
BUS["kiri"] = dict(kaca_samping=[*_kc, *_kiri_j], kaca_pintu=_pt, hitam_akhir=[persegi(-6.10, -0.66, 1.08, 2.63), persegi(0.66, 4.27, 1.08, 2.63)], celah=[*_cl, *BUS["celah"][:3]])
BUS["gerak_pintu"] = {n: dict(gerak="geser", sumbu_gerak=[0, 1 if n.endswith("A") else -1, 0], jarak_gerak=0.44 if "_1" in n else 0.60, keluar=0.075) for n, *_ in _pj}


def isi_bus(y0, y1, lantai=0.38, naik=-2.2, pintu=((-0.75, 0.75), (4.2, 5.4)), supir=4.55, poros=(2.975, -2.975), depan=True):
    """Lantai, kursi 2+2, tiang pegangan, dan kemudi."""
    def f(g):
        if naik is not None and naik > y0:
            g.balok((-1.18, y0, lantai + 0.32), (1.18, naik, lantai + 0.36), "KT_Lantai").balok((-1.18, naik - 0.02, lantai), (1.18, naik + 0.02, lantai + 0.36), "KT_Lantai")
        ra, xb, awal = 0.60, x_belok(BUS["roda"], BUS["belok"]), naik if naik is not None else y0
        for i, y in enumerate(sorted(poros)):  # lantai terpotong rumah roda; rumah roda ditutup kotak di sisi penumpang
            xi = xb if depan and y == max(poros) else 0.78
            if y - ra > awal:
                g.balok((-1.18, awal, lantai), (1.18, y - ra, lantai + 0.012), "KT_Lantai")
            if y + ra > awal:
                g.balok((-xi, max(awal, y - ra), lantai), (xi, y + ra, lantai + 0.012), "KT_Lantai")
                awal = y + ra
            for sx in (1, -1):
                g.balok((sx * (xi - 0.025), y - ra - 0.03, lantai), (sx * (xi - 0.005), y + ra + 0.03, 1.155), "KT_Bus_Dalam").balok((sx * (xi - 0.025), y - ra - 0.03, 1.133), (sx * 1.2, y + ra + 0.03, 1.155), "KT_Bus_Dalam")
                for s in (1, -1):
                    g.balok((sx * (xi - 0.025), y + s * (ra + 0.008), lantai), (sx * 1.2, y + s * (ra + 0.03), 1.155), "KT_Bus_Dalam")
        g.balok((-1.18, awal, lantai), (1.18, y1, lantai + 0.012), "KT_Lantai")
        k = Geo().kotak((0, 0, 0.42), (0.40, 0.40, 0.07), "KT_Jok_Biru", 0.025).kotak((0, -0.21, 0.76), (0.40, 0.06, 0.66), "KT_Jok_Biru", 0.025, R=(8, 0, 0))
        k.balok((-0.03, -0.12, 0), (0.03, 0.12, 0.40), "KT_Interior")
        P = []
        for y in np.arange(y1 - 2.0, y0 + 0.3, -0.80):
            z = lantai + (0.36 if naik is not None and y < naik - 0.1 else 0)
            for x in (-0.95, -0.53, 0.53, 0.95):
                if x < 0 and any(a - 0.2 < y < b + 0.2 for a, b in pintu):
                    continue
                j = min((abs(y - 0.05 - p), p) for p in poros)
                if j[0] < ra + 0.24:  # di atas roda: kursi duduk di kotak roda belakang, ditiadakan di roda depan yang membelok
                    if (depan and j[1] == max(poros)) or j[0] > ra - 0.16:
                        continue
                    z = max(z, 0.77)
                P.append((x, y, z))
        g.ulang(k, P)
        for x in (-0.42, 0.42):
            for y in np.arange(y1 - 2.2, y0 + 0.4, -1.6):
                z = lantai + (0.36 if naik is not None and y < naik else 0)
                g.silinder((x, y, z), (x, y, 2.92), 0.017, "KT_Tiang_Kuning", 8)
            g.silinder((x, y0 + 0.4, 2.12), (x, y1 - 1.6, 2.12), 0.015, "KT_Tiang_Kuning", 8)
            for y in np.arange(y1 - 1.9, y0 + 0.6, -0.4):
                g.kotak((x, y, 2.0), (0.02, 0.10, 0.14), "KT_Tiang_Kuning", 0.008)
        if supir:
            jok(g, (0.62, supir, lantai + 0.25), 0.5)
            g.balok((0.42, supir - 0.22, lantai), (0.82, supir + 0.20, lantai + 0.32), "KT_Interior", 0.02)
            g.balok((0.18, supir + 0.45, lantai), (1.12, supir + 0.75, 1.20), "KT_Interior", 0.05, 2)
            roda_setir(g, (0.62, supir + 0.40, 1.22), 0.22, 50)
            g.balok((0.14, supir - 0.62, lantai), (0.18, supir + 0.2, 1.5), "KT_Interior", 0.01).balok((0.14, supir - 0.66, lantai), (1.18, supir - 0.62, 2.2), "KT_Kaca_Mobil")
    return f


def rangka_bus(g, t, y0, y1, poros, r, ra=0.60, z=0.34):
    """Alas badan dan ruang roda."""
    tepi = sorted([y0 + 0.15, y1 - 0.15, *[y + s * ra for y in poros for s in (1, -1)]])
    for a, b in zip(tepi[::2], tepi[1::2]):
        g.balok((-1.16, a, z), (1.16, b, z + 0.05), "KT_Besi_Hitam")
    for y in poros:
        xi = x_belok(BUS["roda"], BUS["belok"]) if len(poros) > 1 and y == max(poros) else 0.78
        g.balok((-xi, y - ra, z), (xi, y + ra, z + 0.05), "KT_Besi_Hitam")
        for sx in (1, -1):
            a = np.radians(np.linspace(-16, 196, pilih(t, 8, 12, 24)))
            P = np.array([[(sx * x, y + (ra + 0.004) * math.cos(q), r + (ra + 0.004) * math.sin(q)) for x in (1.215, xi)] for q in a])
            g.kisi(P, "KT_Karet", balik=sx < 0)
            pts = [(sx * xi, *p[0, 1:]) for p in P]
            g.tambah(pts, [tuple(range(len(pts)))[::sx]], "KT_Karet")
        if t:
            g.silinder((-0.9, y, r), (0.9, y, r), 0.08, "KT_Besi_Hitam", 12)


def spion_bus(g, t, y, z0=2.45, x=1.18):
    for sx in (1, -1):
        if t:
            g.pipa(kurva([(sx * (x - 0.10), y - 0.02, z0 + 0.12), (sx * (x + 0.04), y + 0.20, z0 + 0.10), (sx * (x + 0.10), y + 0.30, z0 - 0.02)], 5), 0.022, "KT_Plastik", 8)
        else:
            g.batang((sx * (x - 0.12), y - 0.02, z0 + 0.0), (sx * (x + 0.11), y + 0.30, z0 - 0.06), 0.05, 0.05, "KT_Plastik")
        g.kotak((sx * (x + 0.11), y + 0.30, z0 - 0.26), (0.20, 0.11, 0.46), "KT_Plastik", 0.05 if t else 0, 2)
        if t:
            g.kotak((sx * (x + 0.11), y + 0.243, z0 - 0.26), (0.16, 0.006, 0.40), "KT_Krom", 0.002)


def bus_kota(t):
    def ekstra(o):
        g = o.g
        rangka_bus(g, t, Y0, Y1, (2.975, -2.975), 0.525)
        spion_bus(g, t, 5.42)
        # pendingin dan baterai di atap
        r = 0.06 if t else 0
        g.kotak((0, 1.7, 3.30), (1.7, 2.7, 0.22), "KT_Cat_Dua", r, 2, lancip=(0.92, 0.95)).kotak((0, -2.9, 3.31), (1.8, 3.6, 0.24), "KT_Cat_Dua", r, 2, lancip=(0.92, 0.96))
        if t:
            for x in (-0.42, 0.42):
                for y in (1.1, 2.2):
                    g.bubut([(0.27, 0.0), (0.27, 0.03), (0.24, 0.035), (0.23, 0.01), (0, 0.01)], "KT_Plastik", 24, (x, y, 3.405))
                    for a in range(6):
                        g.kotak((x, y, 3.418), (0.46, 0.03, 0.006), "KT_Baja", 0, R=(0, 0, a * 30))
            if t == DETAIL:
                for sx in (1, -1):
                    for ym in (4.8, 1.5, -2.0, -5.8):
                        g.kotak((sx * 1.248, ym, 0.88), (0.012, 0.085, 0.032), "KT_Lampu_Sein", 0.004)
                        g.kotak((sx * 1.138, ym, 2.94), (0.012, 0.085, 0.032), "KT_Lampu_Sein", 0.004)
            q = Geo().tulisan("1A  TERMINAL - PELABUHAN", (0, 0, 0), 0.17, "KT_LED", 0.002, "xy", 0.004, 1.62)
            tempel(o, g, "depan", 0.0, 2.74, q, 0.004)
            for sx in (1, -1):
                tempel(o, g, "samping", -1.52, 0.80, Geo().tulisan("BUS KOTA", (0, 0, 0), 0.24, "KT_Stiker", 0.002, "xy", 0.012, 1.35), 0.004, sx)
                tempel(o, g, "samping", 1.6, 2.80, Geo().tulisan("1A  TERMINAL - PELABUHAN", (0, 0, 0), 0.10, "KT_LED", 0.002, "xy"), 0.004, sx)
    s = {**BUS, "trim": [*BUS["trim"], dict(samping=[(-6.4, 0.0), (-6.4, 1.07), (-3.8, 1.07), (-3.4, 0.0)], r=0, mat="KT_Pita_A"), dict(samping=persegi(0.62, 2.58, 2.71, 2.89), r=0.02, mat="KT_Kaca_Gelap", sederhana=False)]}
    s["dalam"] = {**s["dalam"]}
    s["isi_dalam"] = [isi_bus(-6.1, 5.4)]
    o = rakit(s, t, "Bus_Kota", "#2f7fd0", ekstra, roda=False)
    pasang_roda_truk(o.akar, t, [("F", 2.975, 2.12, False), ("R", -2.975, 1.82, True)], 0.525, 0.28, 0.286)
    return o


# ------------------------------------------------------------------ bus gandeng 18 m
def bus_gandeng(t):
    """Badan depan 10,75 m dan badan belakang 6,9 m; Sendi adalah engsel, Lipat_n rusuk harmonika."""
    ya, yb, sd = 5.40, -5.05, -5.45  # muka depan, ujung badan depan, sendi
    f1, f2 = 2.80, -3.10
    pd = [("Pintu_1A", 4.60, 5.08, 0.36, 2.52, (0.62, 2.40)), ("Pintu_1B", 4.10, 4.58, 0.36, 2.52, (0.62, 2.40)), ("Pintu_2A", 0.01, 0.63, 0.36, 2.52, (0.62, 2.40)), ("Pintu_2B", -0.63, -0.01, 0.36, 2.52, (0.62, 2.40))]
    kc, pt, cl = jendela_pintu(pd)
    merah = "#c5202b"
    z = _z
    dasar = {k: BUS[k] for k in ("lengkung", "sel", "sel_dalam", "mat_dalam", "kolong", "r_kaca", "r_kaca_depan", "flare", "warna_pelat")}
    geser = lambda poly, d: [(y + d, q) for y, q in poly]
    d = ya - Y1
    depan = dict(
        **badan_kotak(ya, yb, 1.245, 0.30, 1.16, 3.00, 3.22, miring_depan=0.20, miring_belakang=0.0, lk=0.09, ns=10), **dasar, sumbu=(f1, f2), belok=46, massa=10500,
        roda=BUS["roda"], hitam_akhir=[persegi(-4.72, 5.18, 1.08, 2.63)],
        kaca_samping=[geser(BUS["kaca_samping"][0], d), persegi(2.76, 4.12, *z), persegi(1.32, 2.68, *z), persegi(-0.12, 1.24, *z), persegi(-1.56, -0.20, *z), persegi(-3.00, -1.64, *z), persegi(-4.62, -3.08, *z)],
        kaca_depan=BUS["kaca_depan"], lampu_depan=[{**BUS["lampu_depan"][0], "samping": geser(BUS["lampu_depan"][0]["samping"], d)}], lampu_belakang=[], gril=BUS["gril"][:1], trim=BUS["trim"][:1],
        celah=[dict(samping=geser(_bumper[0]["samping"], d), r=0), dict(samping=persegi(-0.6, 1.0, 0.42, 0.98), r=0.04)], pelat_depan=(0.50, 0.012), nomor="L 7105 UG", wiper=BUS["wiper"], dalam=dict(lantai=0.38, y=(-4.9, 5.1), jok=[]),
        isi_dalam=[isi_bus(-4.9, 5.2, naik=None, pintu=((-0.75, 0.75), (4.0, 5.2)), supir=4.35, poros=(f1, f2))],
        kiri=dict(kaca_samping=[*kc, persegi(3.30, 4.0, *z), persegi(1.96, 3.22, *z), persegi(0.80, 1.88, *z), persegi(-1.98, -0.80, *z), persegi(-3.36, -2.06, *z), persegi(-4.62, -3.44, *z)], kaca_pintu=pt, hitam_akhir=[persegi(-4.72, -0.66, 1.08, 2.63), persegi(0.66, 4.07, 1.08, 2.63)], celah=[*cl, dict(samping=geser(_bumper[0]["samping"], d), r=0)]),
        gerak_pintu={n: dict(gerak="geser", sumbu_gerak=[0, 1 if n.endswith("A") else -1, 0], jarak_gerak=0.44 if "_1" in n else 0.60, keluar=0.075) for n, *_ in pd})

    def isi1(o):
        g = o.g
        rangka_bus(g, t, yb, ya, (f1, f2), 0.525)
        spion_bus(g, t, ya - 0.2)
        r = 0.06 if t else 0
        g.kotak((0, 1.6, 3.30), (1.7, 2.9, 0.22), "KT_Cat_Dua", r, 2, lancip=(0.92, 0.95)).kotak((0, -2.6, 3.30), (1.7, 2.9, 0.22), "KT_Cat_Dua", r, 2, lancip=(0.92, 0.95))
        if t:
            tempel(o, g, "depan", 0.0, 2.74, Geo().tulisan("2  ALUN-ALUN - PLAZA KOTA", (0, 0, 0), 0.17, "KT_LED", 0.002, "xy", 0.004, 1.62), 0.004)
            for sx in (1, -1):
                tempel(o, g, "samping", -1.70, 0.80, Geo().tulisan("KOTA RAYA", (0, 0, 0), 0.24, "KT_Stiker", 0.002, "xy", 0.012, 1.35), 0.004, sx)
    o = rakit(depan, t, "Bus_Gandeng", merah, isi1, roda=False)
    pasang_roda_truk(o.akar, t, [("F", f1, 2.12, False), ("R", f2, 1.82, True)], 0.525, 0.28, 0.286)
    sendi = simpul("Sendi", o.akar, (0, sd, 0))
    y1, y0 = -0.40, -7.15  # relatif sendi
    pe = [("Pintu_3A", -2.55 + 0.01, -2.55 + 0.63, 0.36, 2.52, (0.62, 2.40)), ("Pintu_3B", -2.55 - 0.63, -2.55 - 0.01, 0.36, 2.52, (0.62, 2.40))]
    kc, pt, cl = jendela_pintu(pe)
    rb = -4.45
    mundur = lambda poly: [(y - (Y0 - y0), q) for y, q in poly]
    belakang = dict(
        **badan_kotak(y1, y0, 1.245, 0.30, 1.16, 3.00, 3.22, miring_depan=0.0, lk=0.05, ns=8), **dasar, sumbu=(rb, rb), lengkung_di=(rb,), tengah=-3.7, belok=0, massa=6000,
        roda=BUS["roda"], hitam_akhir=[persegi(-6.85, -0.72, 1.08, 2.63)], kaca_samping=[persegi(-2.10, -0.82, *z), persegi(-3.55, -2.18, *z), persegi(-5.10, -3.63, *z), persegi(-6.78, -5.18, 1.42, 2.56)], kaca_belakang=BUS["kaca_belakang"],
        lampu_depan=[], lampu_belakang=BUS["lampu_belakang"], gril=[BUS["gril"][1], dict(samping=persegi(-6.7, -5.6, 0.72, 1.18), r=0.03, bilah=5, tebal=0.03, dalam=0.05)], trim=[],
        celah=[dict(belakang=[(0.0, 0.58), (0.92, 0.58), (0.92, 1.80), (0.0, 1.80)], simetris=True, r=0.05)], pelat_belakang=(0.45, 0.012), nomor="L 7105 UG", dalam=dict(lantai=0.38, y=(-6.9, -0.5), jok=[]),
        isi_dalam=[isi_bus(-6.9, 0.2, naik=-3.7, pintu=((-3.3, -1.8),), supir=None, poros=(rb,), depan=False)],
        kiri=dict(kaca_samping=[*kc, persegi(-1.80, -0.82, *z), persegi(-4.90, -3.36, *z), persegi(-6.78, -4.98, 1.42, 2.56)], kaca_pintu=pt, hitam_akhir=[persegi(-6.85, -3.21, 1.08, 2.63), persegi(-1.89, -0.72, 1.08, 2.63)], celah=[*cl, dict(belakang=[(0.0, 0.58), (0.92, 0.58), (0.92, 1.80), (0.0, 1.80)], simetris=True, r=0.05)]),
        gerak_pintu={n: dict(gerak="geser", sumbu_gerak=[0, 1 if n.endswith("A") else -1, 0], jarak_gerak=0.60, keluar=0.075) for n, *_ in pe})

    def isi2(o2):
        g = o2.g
        rangka_bus(g, t, y0, y1, (rb,), 0.525)
        g.kotak((0, -3.4, 3.30), (1.7, 2.9, 0.22), "KT_Cat_Dua", 0.06 if t else 0, 2, lancip=(0.92, 0.95))
    rakit(belakang, t, "Belakang", merah, isi2, roda=False, akar=sendi)
    pasang_roda_truk(sendi, t, [("R2", rb, 1.82, True)], 0.525, 0.28, 0.286, setir=())
    # harmonika: rusuk U yang masing-masing diputar sebagian sudut sendi
    n = pilih(t, 5, 9, 13)
    for i in range(n):
        f = (i + 0.5) / n
        p = simpul(f"Lipat_{i}", o.akar, (0, sd, 0), bagian=round(f, 4))
        y = 0.40 - 0.80 * f
        q, h = Geo(), 0.40 / n
        lintas = np.array(bulat([(-1.20, 0.36), (-1.20, 3.05), (1.20, 3.05), (1.20, 0.36)], [0, 0.22, 0.22, 0], pilih(t, 1, 3, 6)))
        dalam = np.array(bulat([(-1.10, 0.36), (-1.10, 2.95), (1.10, 2.95), (1.10, 0.36)], [0, 0.20, 0.20, 0], pilih(t, 1, 3, 6)))
        P = np.array([[(a[0], y + h, a[1]), (b[0], y, b[1]), (a[0], y - h, a[1])] for a, b in zip(dalam, lintas)])
        q.kisi(P, "KT_Harmonika")
        q.balok((-1.05, y - h, 0.34), (1.05, y + h, 0.40), "KT_Besi_Hitam")
        objek(f"Rusuk_{i}", q, p)
    return o


# ------------------------------------------------------------------ kereta
def bogie(t, spur, r, jarak=2.1, warna="KT_Alas_KRL"):
    """Bogie dua poros. Mengembalikan (geo rangka, geo pasangan roda)."""
    g, w = Geo(), Geo()
    n = pilih(t, 12, 24, 44)
    for sx in (1, -1):
        x = sx * (spur / 2 + 0.0355)  # tengah kepala rel
        p = [(0, -0.07), (r * 0.86, -0.07), (r, -0.062), (r, 0.03), (r + 0.028, 0.045), (r + 0.028, 0.068), (0, 0.068)]
        w.bubut([(a, b) for a, b in p], "KT_Baja", n, (x, 0, 0), (-sx, 0, 0))
        if t:
            w.bubut([(r * 0.82, 0.0), (r * 0.6, 0.012), (r * 0.3, 0.0), (r * 0.22, 0.04), (0, 0.04)], "KT_Alas_KRL", n, (x + sx * 0.07, 0, 0), (sx, 0, 0))
    w.silinder((-spur / 2 - 0.2, 0, 0), (spur / 2 + 0.2, 0, 0), 0.075, "KT_Baja", pilih(t, 6, 10, 16))
    xo = spur / 2 + 0.24
    for sx in (1, -1):
        prof = [(-jarak / 2 - 0.35, r + 0.02), (-jarak / 2 - 0.35, r + 0.18), (-jarak / 2 + 0.3, r + 0.18), (-0.5, r - 0.02), (0.5, r - 0.02), (jarak / 2 - 0.3, r + 0.18), (jarak / 2 + 0.35, r + 0.18), (jarak / 2 + 0.35, r + 0.02), (jarak / 2 - 0.22, r + 0.02), (0.42, r - 0.17), (-0.42, r - 0.17), (-jarak / 2 + 0.22, r + 0.02)]
        for a, b in ((prof[:6] + prof[6:], 0),):
            g.gabung(Geo().lempeng(np.array([prof[0], prof[1], prof[2], prof[11]][::-1]), sx * (xo - 0.06), sx * (xo + 0.06), warna, "yz"))
            g.gabung(Geo().lempeng(np.array([prof[2], prof[3], prof[10], prof[11]][::-1]), sx * (xo - 0.06), sx * (xo + 0.06), warna, "yz"))
            g.gabung(Geo().lempeng(np.array([prof[3], prof[4], prof[9], prof[10]][::-1]), sx * (xo - 0.06), sx * (xo + 0.06), warna, "yz"))
            g.gabung(Geo().lempeng(np.array([prof[4], prof[5], prof[8], prof[9]][::-1]), sx * (xo - 0.06), sx * (xo + 0.06), warna, "yz"))
            g.gabung(Geo().lempeng(np.array([prof[5], prof[6], prof[7], prof[8]][::-1]), sx * (xo - 0.06), sx * (xo + 0.06), warna, "yz"))
        for y in (-jarak / 2, jarak / 2):
            g.kotak((sx * xo, y, r), (0.17, 0.3, 0.27), warna, 0.02 if t else 0)
            if t:
                g.silinder((sx * (xo + 0.085), y, r), (sx * (xo + 0.11), y, r), 0.09, "KT_Baja", 12)
                for d in (-0.21, 0.21):
                    g.silinder((sx * xo, y + d, r - 0.02), (sx * xo, y + d, r + 0.14), 0.05, "KT_Karet", 10)
        if t:  # pegas udara
            g.silinder((sx * xo, 0, r + 0.0), (sx * xo, 0, r + 0.30), 0.22, "KT_Karet", pilih(t, 8, 14, 24), tumpul=0.04)
    g.balok((-xo, -0.2, r - 0.12), (xo, 0.2, r + 0.06), warna)
    g.silinder((0, 0, r), (0, 0, r + 0.60), 0.20, warna, pilih(t, 6, 10, 20))  # pasak tengah ke badan kereta
    return g, w


def pasang_bogie(induk, t, daftar, spur, r, jarak=2.1):
    g, w = bogie(t, spur, r, jarak)
    mg, mw = mesh("Bogie_Rangka", g, 40), mesh("Pasangan_Roda", w, 40)
    for n, y in daftar:
        b = simpul(f"Bogie_{n}", induk, (0, y, 0))
        objek(f"Rangka_{n}", mg, b)
        for k, d in (("a", jarak / 2), ("b", -jarak / 2)):
            objek(f"Wheel_{n}{k}", mw, b, (0, d, r))


def pantograf(g_induk, t, y, z, naik=0.0):
    """Pantograf satu lengan pada atap; simpul Pantograf_* memutar lengan."""
    g = Geo()
    for x in (-0.55, 0.55):
        g.balok((x - 0.03, y - 0.6, z), (x + 0.03, y + 0.6, z + 0.05), "KT_Baja")
        for yy in (y - 0.5, y + 0.5):
            g.silinder((x, yy, z - 0.12), (x, yy, z), 0.05, "KT_Garis_Isolator", 8)
    for yy in (y - 0.55, y + 0.45):
        g.balok((-0.58, yy, z), (0.58, yy + 0.05, z + 0.05), "KT_Baja")
    a, b, c = (0, y - 0.45, z + 0.08), (0, y + 0.62, z + 0.52), (0, y - 0.35, z + 1.02)
    for u, v, r in ((a, b, 0.035), (b, c, 0.026)):
        g.silinder(u, v, r, "KT_Baja", 8)
    for x in (-0.36, 0.36):
        g.silinder((x * 0.4, b[1], b[2]), (x, c[1], c[2]), 0.014, "KT_Baja", 6)
    for d in (-0.14, 0.14):
        g.pipa(kurva([(-0.82, c[1] + d, c[2] - 0.12), (-0.6, c[1] + d, c[2] + 0.02), (0, c[1] + d, c[2] + 0.04), (0.6, c[1] + d, c[2] + 0.02), (0.82, c[1] + d, c[2] - 0.12)], 5), 0.017, "KT_Karet", 6)
    objek("Pantograf", g, g_induk)


bahan("KT_Garis_Isolator", "#7a3b22", 0.4)


def kereta(t, nama, *, warna, panjang, lebar, z0, zp, za, zt, spur, r, bog, pintu_y, wp, zkaca, zpintu, muka, pita, kabin, trim_muka=(), cat2=None, **kw):
    """Satu kereta penggerak berkabin di ujung +Y. pintu_y = tengah pintu; wp = lebar bukaan."""
    L = panjang / 2
    pd = []
    for i, y in enumerate(pintu_y):
        pd += [(f"Pintu_{i + 1}A", y + 0.005, y + wp / 2, *zpintu, (zkaca[0], zkaca[1])), (f"Pintu_{i + 1}B", y - wp / 2, y - 0.005, *zpintu, (zkaca[0], zkaca[1]))]
    kc, pt, cl = jendela_pintu(pd, "KT_Cat")
    tepi = [kabin, *[y + s * (wp / 2 + 0.24) for y in pintu_y for s in (1, -1)], -L + 0.35]
    jd = [persegi(b, a, *zkaca) for a, b in zip(tepi[::2], tepi[1::2]) if a - b > 0.5]
    s = dict(**badan_kotak(L, -L, lebar / 2, z0, zp, za, zt, ns=12, **muka["kulit"]), sumbu=(bog, -bog), lengkung_di=(), lengkung=0.5, belok=0, massa=kw.get("massa", 28000), kolong=False,
             cat_logam=kw.get("cat_logam", 0.40), cat_kasar=kw.get("cat_kasar", 0.22), cat_pernis=kw.get("cat_pernis", 0.65),
             sel=(None, 0.30, 0.15), sel_dalam=0.4, mat_dalam="KT_Bus_Dalam", roda=dict(r=r, lebar=0.13, velg=0.3, jejak=spur), r_kaca=0.05, kaca_samping=[*kc, *jd, *kw.get("jendela_kabin", ())], kaca_pintu=pt,
             celah=[*cl, *kw.get("celah", ())], trim=[*trim_muka, *pita], lampu_belakang=[], gril=[], kaca_depan=muka.get("kaca"), r_kaca_depan=0.08, lampu_depan=muka.get("lampu", []), dalam=dict(lantai=z0 + 0.12, y=(-L + 0.1, L - 0.6), jok=[]),
             gerak_pintu={n + x: dict(gerak="geser", sumbu_gerak=[0, 1 if n.endswith("A") else -1, 0], jarak_gerak=round(wp / 2 - 0.03, 3), keluar=0.0) for n, *_ in pd for x in ("", "_L")})
    def isi(g):
        z = z0 + 0.13
        g.balok((-lebar / 2 + 0.05, -L + 0.08, z), (lebar / 2 - 0.05, kabin + 0.35, z + 0.012), "KT_Lantai")
        for a, b in zip(tepi[::2], tepi[1::2]):
            if a - b < 0.5:
                continue
            for sx in (1, -1):
                g.balok((sx * (lebar / 2 - 0.10), b - 0.1, z + 0.38), (sx * (lebar / 2 - 0.55), a + 0.1, z + 0.46), "KT_Jok_Biru", 0.03, 2)
                g.balok((sx * (lebar / 2 - 0.08), b - 0.1, z + 0.46), (sx * (lebar / 2 - 0.17), a + 0.1, z + 0.92), "KT_Jok_Biru", 0.03, 2)
                for y in (a + 0.12, b - 0.12):
                    g.silinder((sx * (lebar / 2 - 0.55), y, z), (sx * (lebar / 2 - 0.55), y, zt - 0.35), 0.016, "KT_Baja", 8)
        for sx in (1, -1):
            g.silinder((sx * 0.75, -L + 0.4, z + 1.85), (sx * 0.75, kabin, z + 1.85), 0.014, "KT_Baja", 6)
            for y in np.arange(-L + 0.8, kabin, 1.6):  # penggantung ke langit-langit
                g.silinder((sx * 0.75, y, z + 1.85), (sx * 0.75, y, zt - 0.02), 0.012, "KT_Baja", 6)
            P = [(sx * 0.75, y, z + 1.72) for y in np.arange(-L + 0.6, kabin - 0.2, 0.45)]
            g.ulang(Geo().kotak((0, 0, 0), (0.016, 0.09, 0.15), "KT_Bus_Dalam", 0.006), P)
        g.balok((-lebar / 2 + 0.08, kabin + 0.33, z), (lebar / 2 - 0.08, kabin + 0.38, za), "KT_Bus_Dalam")
        g.balok((-lebar / 2 + 0.2, L - 0.95, z), (lebar / 2 - 0.2, L - 0.45, z + 0.95), "KT_Interior", 0.05, 2)
        jok(g, (0.45, L - 1.45, z + 0.2), 0.48)
    s["isi_dalam"] = [isi]
    def ekstra(o):
        g = o.g
        w = lebar / 2
        g.balok((-w + 0.06, -L + 0.12, z0 + 0.02), (w - 0.06, L - 0.25, z0 + 0.14), "KT_Alas_KRL")
        kotak_bawah = [(-4.6, -3.2, 0.95), (-2.9, -0.8, 0.8), (-0.4, 1.6, 1.0), (2.0, 3.4, 0.75), (3.7, 4.6, 0.9)]
        for a, b, x in kotak_bawah:
            for sx in (1, -1):
                g.balok((sx * 0.12, a, z0 - 0.52 + 0.1 * (x < 0.9)), (sx * (x + 0.32), b, z0 + 0.03), "KT_Alas_KRL", 0.03 if t else 0)
                if t == DETAIL:
                    for y in np.arange(a + 0.15, b - 0.1, 0.12):
                        g.kotak((sx * (x + 0.322), y, z0 - 0.22), (0.012, 0.05, 0.3), "KT_Besi_Hitam")
        for sy in (1, -1):  # alat perangkai
            y = sy * L
            g.balok((-0.12, y - sy * 0.3, z0 - 0.33), (0.12, y + sy * 0.18, z0 - 0.08), "KT_Alas_KRL", 0.03 if t else 0)
            g.kotak((0, y + sy * 0.2, z0 - 0.2), (0.3, 0.14, 0.34), "KT_Baja", 0.03 if t else 0)
        # pembuang halangan
        g.lempeng(np.array([(-w + 0.25, 0.16), (w - 0.25, 0.16), (w - 0.12, z0 - 0.36), (-w + 0.12, z0 - 0.36)]), L - 0.52, L - 0.46, "KT_Alas_KRL", "xz")
        g.balok((-w + 0.2, L - 0.6, z0 - 0.4), (w - 0.2, L - 0.3, z0 + 0.05), "KT_Alas_KRL")
        # pendingin atap
        for y in kw.get("ac", (3.6, -3.6)):
            g.kotak((0, y, zt + 0.13), (1.6, 3.2, 0.3), "KT_Baja_KRL" if not cat2 else "KT_Cat_Dua", 0.06 if t else 0, 2, lancip=(0.9, 0.96))
            if t == DETAIL:
                for d in (-0.8, 0.0, 0.8):
                    g.bubut([(0.32, 0.0), (0.32, 0.025), (0.28, 0.03), (0.27, 0.005), (0, 0.005)], "KT_Alas_KRL", 24, (0, y + d, zt + 0.275))
        # gang penghubung di belakang
        g.balok((-0.62, -L - 0.10, z0 + 0.05), (0.62, -L + 0.05, z0 + 2.2), "KT_Harmonika").balok((-0.45, -L - 0.12, z0 + 0.15), (0.45, -L - 0.09, z0 + 2.05), "KT_Kaca_Gelap")
        for x, z, m in kw.get("lampu_ekor", ()):
            for sx in (1, -1):
                q = Geo().silinder((0, 0, 0), (0, 0, 0.02), 0.055, m, pilih(t, 8, 14, 24))
                tempel(o, g if m != "KT_Lampu_Merah" else merah, "depan", sx * x if sx > 0 else x, z, q, 0.002, 1) if sx > 0 else None
        if kw.get("hias") and t:
            kw["hias"](o, g)
    merah = Geo()
    o = rakit(s, t, nama, warna, ekstra, roda=False)
    if merah.V:
        objek("Lampu_Ekor", merah.cermin(), o.akar)
    pasang_bogie(o.akar, t, (("F", bog), ("R", -bog)), spur, r, kw.get("jarak_bogie", 2.1))
    pantograf(o.akar, t, kw.get("panto", 7.9), zt + 0.13) if kw.get("panto") else None
    # kepala rel di z = 0,028: flens roda menjadi titik terendah
    for c in o.akar.children:
        c.location.z += 0.028
    o.akar["kepala_rel"] = 0.028
    return o


def krl(t):
    """KRL baja tahan karat: 20 m, 4 pintu per sisi, muka rata berpanel hitam."""
    L = 10.0
    muka = dict(kulit=dict(miring_depan=0.10, miring_belakang=0.0, muka=0.93, sudut=0.22, wa=0.90, lk=0.05), kaca=[(0.0, 2.32), (1.12, 2.32), (1.08, 3.10), (0.0, 3.12)],
                lampu=[dict(depan=[(0.80, 1.72), (1.14, 1.72), (1.14, 1.90), (0.80, 1.90)], r=0.03, bola=[(0.89, 1.81, 0.06), (1.04, 1.81, 0.05)])])
    hitam = dict(depan=[(0.0, 2.24), (1.22, 2.24), (1.16, 3.34), (0.0, 3.36)], simetris=True, r=0.06, mat="KT_Kaca_Gelap")
    pita = [dict(samping=persegi(-9.98, 10.4, 2.0, 2.16), r=0, mat="KT_Pita_Kuning"), dict(samping=persegi(-9.98, 10.4, 1.86, 2.0), r=0, mat="KT_Pita_Merah"), dict(samping=persegi(-9.98, 10.4, 3.46, 3.56), r=0, mat="KT_Pita_Merah"),
            dict(depan=[(0.0, 1.50), (1.5, 1.50), (1.5, 2.12), (0.0, 2.12)], simetris=True, r=0, mat="KT_Pita_Merah", batas=(lambda V: 9.80 - V[:, 1],))]
    def hias(o, g):
        q = Geo().tulisan("KOTA", (0, 0, 0), 0.16, "KT_LED", 0.002, "xy", 0.006)
        tempel(o, g, "depan", 0.0, 3.22, q, 0.006)
        for sx in (1, -1):
            tempel(o, g, "samping", 8.2, 1.52, Geo().tulisan("KRL 205-12", (0, 0, 0), 0.13, "KT_Stiker_Tinta", 0.002, "xy", 0.006), 0.004, sx)
    return kereta(t, "KRL", warna="#c6cbcf", panjang=20.0, lebar=2.80, z0=1.02, zp=1.95, za=3.42, zt=3.72, spur=1.067, r=0.43, bog=6.9, pintu_y=(6.35, 1.75, -2.85, -7.45), wp=1.30, zkaca=(2.22, 3.10), zpintu=(1.12, 3.02 + 0.12),
                  muka=muka, pita=pita, kabin=8.15, trim_muka=[hitam], jendela_kabin=[persegi(8.55, 9.35, 2.30, 3.06)], celah=[dict(samping=persegi(8.42, 9.48, 1.12, 3.14), r=0.04)],
                  lampu_ekor=[(0.62, 1.81, "KT_Lampu_Merah")], ac=(3.4, -3.4), panto=-7.7, hias=hias)


bahan("KT_Pita_Kuning", "#f3b81d", 0.35)
bahan("KT_Pita_Merah", "#c62127", 0.35)


def mrt(t):
    """MRT: badan 20 x 2,95 m, muka melandai, kaca gelap menyatu, pita biru."""
    muka = dict(kulit=dict(miring_depan=0.95, miring_belakang=0.0, muka=0.80, sudut=0.75, wa=0.88, lk=0.20), kaca=[(0.0, 2.02), (1.10, 2.05), (0.98, 3.08), (0.0, 3.14)],
                lampu=[dict(depan=[(0.82, 1.50), (1.30, 1.56), (1.36, 1.78), (0.98, 1.72)], samping=[(9.2, 1.9), (9.2, 1.45), (11, 1.45), (11, 1.9)], r=0.03, bola=[(1.0, 1.61, 0.05), (1.14, 1.65, 0.05)], drl=lambda V: V[:, 2] - 1.56)])
    hitam = dict(depan=[(0.0, 1.92), (1.28, 1.96), (1.12, 3.24), (0.0, 3.30)], simetris=True, r=0.1, mat="KT_Kaca_Gelap")
    pita = [dict(samping=persegi(-9.98, 10.4, 1.92, 2.04), r=0, mat="KT_Pita_A"), dict(samping=persegi(-9.98, 10.4, 3.30, 3.40), r=0, mat="KT_Pita_A")]
    def hias(o, g):
        tempel(o, g, "depan", 0.0, 1.62, Geo().tulisan("KOTA MRT", (0, 0, 0), 0.13, "KT_Pita_A", 0.002, "xy", 0.008), 0.005)
        for sx in (1, -1):
            tempel(o, g, "samping", 4.0, 1.55, Geo().tulisan("KOTA MRT", (0, 0, 0), 0.22, "KT_Pita_A", 0.002, "xy", 0.01), 0.004, sx)
    return kereta(t, "MRT", warna="#d5d9dc", panjang=20.0, lebar=2.95, z0=0.98, zp=1.90, za=3.40, zt=3.655, spur=1.067, r=0.43, bog=6.9, pintu_y=(5.75, 1.25, -3.25, -7.75), wp=1.40, zkaca=(2.10, 3.02), zpintu=(1.10, 3.02 + 0.12),
                  muka=muka, pita=pita, kabin=7.6, trim_muka=[hitam], jendela_kabin=[[(8.75, 2.10), (7.95, 2.10), (7.95, 3.02), (8.45, 3.02)]], lampu_ekor=[(0.74, 1.60, "KT_Lampu_Merah")], ac=(3.0, -4.0), hias=hias,
                  cat_logam=0.20, cat_kasar=0.18, cat_pernis=0.85)
