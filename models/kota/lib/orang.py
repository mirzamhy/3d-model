"""orang.py: orang dari bagian kaku per sendi, supaya bisa berjalan, duduk, dan mengayuh.

Simpul: Pinggul > Badan > Kepala, Lengan_L/R > Siku_L/R; Pinggul > Paha_L/R > Lutut_L/R > Telapak_L/R.
Tiap anggota badan memanjang ke -Z lokal, muka ke +Y. Panjang ruas memakai perbandingan tinggi badan (Drillis dan Contini).
"""
from mathutils import Matrix

from roda_dua import *

for n_, w_, k_ in (
    ("OR_Kulit_A", "#c98d62", 0.62), ("OR_Kulit_B", "#a86f48", 0.62), ("OR_Kulit_C", "#ddab82", 0.62), ("OR_Bibir", "#a4584a", 0.6), ("OR_Rambut", "#201a18", 0.55), ("OR_Uban", "#8d8a86", 0.6),
    ("OR_Putih", "#f2f1ec", 0.8), ("OR_Merah", "#b8272c", 0.8), ("OR_Biru", "#2d6fb7", 0.8), ("OR_Navy", "#26324a", 0.8),
    ("OR_Jin", "#3c5f8a", 0.85), ("OR_Hijau", "#1f8a4c", 0.75), ("OR_Kuning", "#e9b23a", 0.8), ("OR_Oranye", "#e06f2c", 0.8), ("OR_Ungu", "#6d4a86", 0.8), ("OR_Merah_Muda", "#d98a93", 0.8),
    ("OR_Toska", "#3f9a93", 0.8), ("OR_Batik", "#7a4327", 0.8), ("OR_Batik_Motif", "#d8a95c", 0.8), ("OR_Abu", "#7b8086", 0.8), ("OR_Hitam", "#26272b", 0.75), ("OR_Krem", "#cdb994", 0.85),
    ("OR_Sol", "#e6e3dc", 0.85), ("OR_Kulit_Sepatu", "#4a3022", 0.5), ("OR_Tas", "#33506b", 0.8), ("OR_Tas_Merah", "#a8323a", 0.75), ("OR_Pantul", "#dfe6e6", 0.35)):
    bahan(n_, w_, k_)
bahan("OR_Caping", "#d3b479", 0.85, tekstur="gedek", ubin=0.35, dua_sisi=True)
bahan("OR_Helm", "#1c1d20", 0.22, pernis=1.0)
bahan("OR_Helm_Merah", "#b3242a", 0.22, pernis=1.0)
bahan("OR_Helm_Putih", "#eceae4", 0.22, pernis=1.0)
bahan("OR_Kaca_Helm", "#35424c", 0.08, 0.1, alpha=0.38)

KEPALA = np.array([  # z dari dagu, tengah y, setengah lebar, depan, belakang
    (0.000, 0.050, 0.026, 0.020, 0.030), (0.014, 0.036, 0.045, 0.041, 0.040), (0.040, 0.020, 0.059, 0.064, 0.058), (0.075, 0.006, 0.067, 0.083, 0.078), (0.110, -0.002, 0.072, 0.089, 0.090),
    (0.145, -0.006, 0.073, 0.088, 0.093), (0.176, -0.009, 0.064, 0.074, 0.082), (0.200, -0.010, 0.042, 0.048, 0.056), (0.213, -0.010, 0.006, 0.006, 0.008)])


def loft(g, baris, mat, t, n=None, seg=None, k=2.3, bawah=True, atas=True):
    """Selongsong tegak dari cincin (z, x, y, setengah lebar, depan, belakang)."""
    q = np.array([list(b) + [b[4]] * (6 - len(b)) for b in baris], float)
    q = kurva(q, seg or pilih(t, 1, 2, 3))
    a = np.linspace(0, TAU, n or pilih(t, 6, 10, 18), endpoint=False) + (math.pi / 6 if t == SEDERHANA and not n else 0)
    c, s = (np.sign(f(a)) * np.abs(f(a)) ** (2 / k) for f in (np.cos, np.sin))
    P = np.stack([q[:, 1:2] + np.maximum(q[:, 3:4], 1e-3) * c, q[:, 2:3] + np.where(s > 0, q[:, 4:5], q[:, 5:6]) * s, np.repeat(q[:, :1], len(a), 1)], -1)
    luar(g, P, mat)
    naik = 1 if q[-1, 0] > q[0, 0] else -1
    if bawah:
        tutupan(g, P[0], (0, 0, -naik), mat)
    if atas:
        tutupan(g, P[-1], (0, 0, naik), mat)
    return P


def di_kepala(az, z, tebal=0.0):
    """Titik di permukaan kepala; az derajat dari depan, positif ke kanan."""
    az, z = np.broadcast_arrays(np.asarray(az, float), np.asarray(z, float))
    y0, w, d, b = (np.interp(z, KEPALA[:, 0], KEPALA[:, i]) for i in range(1, 5))
    s, c = np.sin(np.radians(az)), np.cos(np.radians(az))
    return np.stack([(w + tebal) * s, y0 + (np.where(c > 0, d, b) + tebal) * c, z + tebal * np.clip((z - 0.12) / 0.09, 0, 1)], -1)


def tudung(g, t, tepi, tebal, mat, dalam=0.004, tebal_tepi=None):
    """Lapisan di atas kepala dari ubun-ubun sampai garis tepi z = tepi(az). Dipakai rambut, helm, dan topi."""
    az = np.linspace(-180, 180, pilih(t, 10, 18, 36), endpoint=False)
    s = np.linspace(0, 1, pilih(t, 3, 5, 9))[:, None]
    zt = np.interp(np.abs(az), *np.array(tepi, float).T)
    puncak = 0.213
    z = puncak - (puncak - zt) * s ** 1.6
    td = tebal + ((tebal if tebal_tepi is None else tebal_tepi) - tebal) * s ** 2
    P = np.concatenate([di_kepala(az, z, td), di_kepala(az, zt[None], -dalam)])
    g.kisi(P, mat, tutup_v=True, balik=bool(np.cross(P[1, 0] - P[0, 0], P[1, 1] - P[1, 0]) @ (P[1, 0] - [0, 0, 0.1]) < 0))
    tutupan(g, P[0], (0, 0, 1), mat)


RAMBUT = [(0, 0.166), (38, 0.160), (58, 0.140), (72, 0.092), (82, 0.090), (92, 0.128), (112, 0.118), (128, 0.052), (180, 0.034)]


def kepala(t, kulit="OR_Kulit_A", tutup="pendek", warna="OR_Rambut", kecil=1.0):
    """Kepala dan leher; asal di pangkal leher. tutup: pendek, kuncir, hijab, helm, caping, topi."""
    g, h = Geo(), Geo()
    luar_kepala = np.c_[KEPALA[:, 0], np.zeros(len(KEPALA)), KEPALA[:, 1:]]
    loft(h, luar_kepala if t else luar_kepala[[0, 2, 4, 6, 8]], kulit, t, pilih(t, 8, 14, 26), pilih(t, 1, 1, 2), 2.15)
    yz = lambda z: float(di_kepala(0, z)[1])
    if t:
        n = 0.105
        V = [(0, yz(0.112) - 0.004, 0.112), (-0.013, yz(0.074) - 0.006, 0.074), (0.013, yz(0.074) - 0.006, 0.074), (0, yz(0.078) + 0.019, 0.079), (0, yz(0.068) - 0.004, 0.068)]
        h.tambah(V, [(0, 1, 3), (0, 3, 2), (1, 4, 3), (4, 2, 3)], kulit)
        for s in (-1, 1):
            if t == DETAIL:  # figur manusia di proyek ini sengaja tanpa mata; alis ikut ditiadakan karena dari jauh terbaca sebagai mata
                h.bola((s * 0.073, -0.004, 0.092), (0.010, 0.017, 0.028), kulit, 10, 6)
        if t == DETAIL:
            h.kotak((0, yz(0.042) + 0.0005, 0.042), (0.036, 0.004, 0.006), "OR_Bibir", 0.0015)
    if tutup in ("pendek", "kuncir", "topi"):
        tudung(h, t, RAMBUT if tutup != "kuncir" else [(0, 0.168), (40, 0.158), (70, 0.112), (100, 0.090), (130, 0.060), (180, 0.030)], 0.016, warna, tebal_tepi=0.007)
    if tutup == "kuncir":
        loft(h, [(0.150, 0, -0.105, 0.016, 0.014), (0.135, 0, -0.130, 0.026, 0.024), (0.06, 0, -0.142, 0.028, 0.024), (-0.05, 0, -0.128, 0.010, 0.010)], warna, t, pilih(t, 6, 8, 12))
    if tutup == "topi":
        tudung(h, t, [(0, 0.150), (180, 0.128)], 0.021, "OR_Merah")
        a = np.radians(np.linspace(-58, 58, pilih(t, 4, 7, 13)))
        d = di_kepala(np.degrees(a), 0.151, 0.020)
        l = d + np.c_[np.sin(a) * 0.022, np.cos(a) * 0.075, -0.012 * np.cos(a)]
        h.kisi(np.array([d, l]), "OR_Merah").kisi(np.array([d, l]) - [0, 0, 0.004], "OR_Merah", balik=True)
    if tutup == "helm":
        tudung(h, t, [(0, 0.158), (55, 0.150), (75, 0.060), (110, 0.020), (180, 0.034)], 0.034, warna, dalam=-0.006)
        az = np.linspace(-66, 66, pilih(t, 5, 9, 17))
        P = di_kepala(az[None], np.linspace(0.026, 0.166, pilih(t, 2, 4, 6))[:, None], 0.036)
        P[..., 2] = np.linspace(0.026, 0.172, len(P))[:, None]
        h.kisi(P, "OR_Kaca_Helm", balik=True)
        if t:
            for s in (-1, 1):
                h.pipa([di_kepala(s * 80, 0.066, 0.004), di_kepala(s * 62, 0.020, 0.004), (0, 0.030, -0.006)], 0.005, "OR_Hitam", 5)
    if tutup == "caping":
        tudung(h, t, RAMBUT, 0.012, "OR_Rambut", tebal_tepi=0.006)
        n = pilih(t, 10, 18, 36)
        h.bubut([(0.225, 0.118), (0.12, 0.196), (0, 0.275)], "OR_Caping", n).bubut([(0, 0.266), (0.12, 0.187), (0.225, 0.110), (0.225, 0.118)], "OR_Caping", n)
    if tutup == "hijab":
        n, m = pilih(t, 10, 18, 32), pilih(t, 4, 7, 12)
        psi = np.linspace(0, TAU, n, endpoint=False)
        ta = np.radians(np.where(np.sin(psi) < 0, 47 + 24 * np.abs(np.sin(psi)), 47 - 1 * np.sin(psi)))
        P = []
        for i in range(-1, m + 1):
            f = max(i, 0) / m
            th = ta + (math.pi - ta) * f
            R = np.array([0.091, 0.116, 0.124]) * (0.93 if i < 0 else 1)
            P.append(np.stack([R[0] * np.sin(th) * np.cos(psi), -0.004 + R[1] * np.cos(th), 0.104 + R[2] * np.sin(th) * np.sin(psi)], -1))
        P = np.array(P)
        h.kisi(P, warna, tutup_v=True, balik=bool(np.cross(P[2, 0] - P[1, 0], P[1, 1] - P[1, 0]) @ (P[1, 0] - [0, 0, 0.1]) < 0))
        loft(h, [(0.045, 0, -0.006, 0.084, 0.088, 0.098), (-0.005, 0, -0.004, 0.080, 0.080, 0.092), (-0.050, 0, -0.004, 0.108, 0.094, 0.104), (-0.100, 0, -0.004, 0.186, 0.124, 0.122), (-0.190, 0, 0.0, 0.196, 0.142, 0.130), (-0.250, 0, 0.004, 0.170, 0.146, 0.126)], warna, t, n, k=2.2)
    if tutup != "hijab":
        loft(g, [(-0.030, 0, -0.012, 0.056, 0.052), (0.02, 0, -0.006, 0.048, 0.050), (0.085, 0, 0.004, 0.047, 0.050)], kulit, t, pilih(t, 6, 10, 18))
    g.gabung(h, geser=(0, 0.004, 0.044), skala=1.08 * kecil)
    return g


def telapak(t, sepatu="OR_Hitam", sandal=None):
    """Kaki; asal di mata kaki, tapak di z = -0,065."""
    g = Geo()
    a = np.array([(-0.034, -0.062), (0.034, -0.062), (0.040, 0.02), (0.050, 0.115), (0.034, 0.182), (-0.026, 0.190), (-0.046, 0.115), (-0.036, 0.02)])
    if t == SEDERHANA:
        g.kotak((0, 0.062, -0.045), (0.09, 0.25, 0.04), sepatu).kotak((0, -0.01, -0.015), (0.075, 0.11, 0.05), sepatu)
        return g
    g.lempeng(bulat(a, 0.022, pilih(t, 0, 2, 4)), -0.065, -0.046, "OR_Sol" if not sandal else "OR_Kulit_Sepatu")
    m = sepatu if not sandal else sandal
    cangkang(g, [(-0.060, -0.030, 0.028, 0.045, 0.014), (-0.020, -0.028, 0.038, 0.066, 0.017), (0.040, -0.030, 0.041, 0.046, 0.015), (0.110, -0.036, 0.045, 0.026, 0.009), (0.160, -0.038, 0.038, 0.018, 0.007), (0.186, -0.040, 0.018, 0.008, 0.005)], m, t, n=pilih(t, 6, 10, 16), miring=False)
    if sandal:
        g.pipa(kurva([(-0.040, 0.035, -0.045), (-0.020, 0.072, -0.004), (0, 0.105, -0.010), (0.022, 0.072, -0.004), (0.042, 0.035, -0.045)], pilih(t, 1, 2, 4)), 0.008, "OR_Hitam", 5)
    return g


def arah(ob, v, kutub):
    """Arahkan -Z lokal ke v dan +Y lokal condong ke kutub (kerangka induk)."""
    z = -satuan(v)
    y = np.asarray(kutub, float)
    y = satuan(y - z * (y @ z))
    R = np.stack([np.cross(y, z), y, z], 1)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = Matrix(R.tolist()).to_quaternion()
    return R


def ik(a, b, L1, L2, kutub):
    """Titik tengah (siku atau lutut) dua ruas dari a ke b, menekuk ke arah kutub. Mengembalikan (titik, sisa jangkauan)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = np.linalg.norm(b - a)
    e = min(d, (L1 + L2) * 0.9995)
    u = (b - a) / d
    x = (L1 * L1 - L2 * L2 + e * e) / (2 * e)
    k = np.asarray(kutub, float)
    k = satuan(k - u * (k @ u))
    return a + u * x + k * math.sqrt(max(L1 * L1 - x * x, 0)), L1 + L2 - d


def orang(induk, nama, t, pos=(0, 0, 0), H=1.66, kulit="OR_Kulit_A", kepala_="pendek", warna_kepala="OR_Rambut", baju="OR_Biru", lengan="pendek", celana="OR_Navy", kaki="panjang", sepatu="OR_Hitam", sandal=None,
          rok=None, hiasan=(), lebar=1.0, pose=None):
    """Satu orang. pose: dict(pinggul, condong, tangan=((L),(R)) pergelangan, kaki=((L),(R)) mata kaki, telapak=derajat, tunduk)."""
    s, w = H / 1.66, lebar
    L1, L2, U1, U2 = 0.395 * s, 0.408 * s, 0.312 * s, 0.253 * s  # rasio ANSUR II: lutut 0,281 H, akromion-radiale 0,190 H, radiale-stylion 0,153 H
    wanita = kepala_ in ("hijab", "kuncir")
    bh, pg = (0.169, 1.07) if wanita else (0.176, 1.0)  # lebar biakromial wanita 0,96 kali pria, pinggul 1,1 kali (ANSUR II)
    P = pose or {}
    hip = np.array(P.get("pinggul", (0, 0, 0.868 * s)), float)
    akar = simpul(nama, induk, pos, jenis="orang", tinggi=H, paha=L1, betis=L2, lengan_atas=U1, lengan_bawah=U2, tapak=0.065 * s, pinggul=0.868 * s, langkah=0.30 * H if not rok else 0.24 * H)
    Q = lambda x, y, z: (x * s * w, y * s, z * s)
    # pinggul
    g = Geo()
    loft(g, [(z * s, 0, 0, a * s * w * pg, b * s, c * s) for z, a, b, c in ((-0.085, 0.060, 0.050, 0.060), (-0.040, 0.142, 0.092, 0.108), (0.030, 0.152, 0.100, 0.116), (0.125, 0.128, 0.084, 0.086))], celana, t)
    if rok:
        rr = [(0.12, 0.150, 0.104), (0.02, 0.172, 0.124), (-0.25, 0.190, 0.158), (-0.55, 0.206, 0.190), (-0.775, 0.220, 0.215)]
        loft(g, [(z * s, 0, 0, a * s * w, b * s) for z, a, b in rr], rok, t, pilih(t, 8, 14, 26), atas=False, bawah=True, k=2.1)
    p = objek("Pinggul", g, akar, tuple(hip))
    # badan
    b = simpul("Badan", p, (0, 0, 0.128 * s), rot=(-P.get("condong", 0), 0, 0))
    Rb = putar(-P.get("condong", 0), 0, 0)
    g = Geo()
    q = [(-0.105, 0.170, 0.120, 0.134), (0.0, 0.156, 0.109, 0.112), (0.14, 0.162, 0.112, 0.108), (0.255, 0.174, 0.116, 0.112), (0.335, 0.168, 0.098, 0.102), (0.385, 0.120, 0.072, 0.080), (0.415, 0.062, 0.050, 0.060)]
    B = loft(g, [(z * s, 0, 0, a * s * w, d * s, c * s) for z, a, d, c in q], baju, t)
    for f in hiasan:
        f(g, t, s, w)
    objek("Badan_Isi", g, b)
    objek("Kepala", kepala(t, kulit, kepala_, warna_kepala, max(s, 0.86) / 1), b, Q(0, 0, 0.408), rot=(P.get("condong", 0) - P.get("tunduk", 0), 0, 0))
    # lengan
    la, lb = Geo(), Geo()
    n = pilih(t, 6, 9, 16)
    r = lambda *x: [(z * s, 0, 0, a * s, a * s) for z, a in x]
    panjang = lengan == "panjang"
    if panjang or t == SEDERHANA:
        loft(la, r((0.050, 0.014), (0.036, 0.040), (0.0, 0.057), (-0.12, 0.052), (-0.312, 0.042)), baju, t, n)
    else:
        loft(la, r((0.050, 0.014), (0.036, 0.040), (0.0, 0.058), (-0.10, 0.057), (-0.185, 0.058)), baju, t, n)
        loft(la, r((-0.15, 0.044), (-0.24, 0.041), (-0.312, 0.037)), kulit, t, n)
    m = baju if panjang else kulit
    k = 0.006 if panjang else 0
    loft(lb, r((0.036, 0.016), (0.018, 0.034 + k), (-0.03, 0.039 + k), (-0.12, 0.036 + k), (-0.225 if panjang else -0.242, 0.026 + k * 1.4)), m, t, n)
    gengg = "tangan" in P
    if gengg:
        loft(lb, [(z * s, 0, y * s, a * s, c * s) for z, y, a, c in ((-0.232, 0, 0.024, 0.030), (-0.262, 0.002, 0.032, 0.040), (-0.305, 0.004, 0.034, 0.043), (-0.335, 0.004, 0.022, 0.030))], P.get("sarung", kulit), t, n)
    else:
        loft(lb, [(z * s, 0, y * s, a * s, c * s) for z, y, a, c in ((-0.232, 0, 0.022, 0.026), (-0.275, 0.002, 0.018, 0.041), (-0.325, 0.002, 0.016, 0.040), (-0.375, 0.004, 0.013, 0.032), (-0.415, 0.008, 0.007, 0.016))], kulit, t, n)
        if t:
            lb.pipa([(0, 0.026 * s, -0.262 * s), (-0.004, 0.052 * s, -0.295 * s), (-0.004, 0.056 * s, -0.330 * s)], np.array([0.013, 0.011, 0.007]) * s, kulit, pilih(t, 0, 5, 9))
    lb.ubah(skala=(1, 1, 0.253 / 0.242))
    mla, mlb = mesh(nama + "_Lengan", la, 45), mesh(nama + "_Siku", lb, 45)
    # kaki
    ka, kb = Geo(), Geo()
    if kaki == "panjang":
        loft(ka, [(z * s, 0, y * s, a * s, c * s) for z, y, a, c in ((0.060, 0, 0.040, 0.050), (0.02, 0, 0.076, 0.090), (-0.08, 0, 0.083, 0.092), (-0.24, 0, 0.074, 0.080), (-0.395, 0, 0.062, 0.066))], celana, t, n)
        loft(kb, [(z * s, 0, y * s, a * s, c * s, d * s) for z, y, a, c, d in ((0.055, 0, 0.026, 0.028, 0.028), (0.035, 0, 0.056, 0.060, 0.058), (-0.03, 0, 0.062, 0.064, 0.066), (-0.15, -0.004, 0.060, 0.060, 0.070), (-0.375, 0, 0.055, 0.060, 0.062))], celana, t, n)
        kb.silinder((0, 0, -0.36 * s), (0, 0, -0.41 * s), 0.036 * s, kulit if sandal else "OR_Putih", n, tutup=False)
    else:
        loft(ka, [(z * s, 0, 0, a * s, c * s) for z, a, c in ((0.060, 0.040, 0.050), (0.02, 0.078, 0.092), (-0.08, 0.088, 0.096), (-0.24, 0.084, 0.090), (-0.345, 0.082, 0.086))], celana, t, n)
        loft(ka, r((-0.30, 0.058), (-0.395, 0.050)), kulit, t, n)
        loft(kb, [(z * s, 0, y * s, a * s, c * s, d * s) for z, y, a, c, d in ((0.050, 0, 0.022, 0.024, 0.024), (0.030, 0, 0.044, 0.048, 0.046), (-0.03, 0, 0.050, 0.052, 0.054), (-0.13, -0.006, 0.050, 0.046, 0.062), (-0.28, 0, 0.036, 0.038, 0.042), (-0.41, 0, 0.032, 0.035, 0.036))], kulit, t, n)
        if sandal is None and t:
            kb.silinder((0, 0, -0.32 * s), (0, 0, -0.41 * s), 0.038 * s, "OR_Putih", n, tutup=False)
    mka, mkb = mesh(nama + "_Paha", ka, 45), mesh(nama + "_Betis", kb, 45)
    tl = telapak(t, sepatu, sandal and kulit)
    mt, mtk = mesh(nama + "_Kaki", tl.salin().ubah(skala=s), 40), mesh(nama + "_Kaki_Kiri", tl.pantul().ubah(skala=s), 40)
    sisa = []
    for i, (sg, h) in enumerate(((-1, "L"), (1, "R"))):
        bahu = np.array(Q(sg * bh, -0.004, 0.340))
        a = objek("Lengan_" + h, mla, b, tuple(bahu))
        e = objek("Siku_" + h, mlb, a, (0, 0, -U1))
        if gengg:
            c = np.array(P["tangan"][i], float)
            c = Rb.T @ (c - hip - [0, 0, 0.128 * s])
            sk, d = ik(bahu, c, U1, U2, Rb.T @ np.array(P.get("siku", (sg * 0.55, -0.35, -0.75))) * [1, 1, 1])
            Ra = arah(a, sk - bahu, Rb.T @ np.array((0, 1, 0.2)))
            arah(e, Ra.T @ (c - sk), Ra.T @ Rb.T @ np.array((0, 0.3, 1)))
            sisa.append(d)
        else:
            Ra = arah(a, (sg * 0.10, 0.0, -1), (0, 1, 0))
            arah(e, (-sg * 0.03, 0.10, -1), (0, 1, 0))
        pk = np.array((sg * 0.085 * s * w, 0, 0))
        a = objek("Paha_" + h, mka, p, tuple(pk))
        e = objek("Lutut_" + h, mkb, a, (0, 0, -L1))
        f = objek("Telapak_" + h, mt if sg > 0 else mtk, e, (0, 0, -L2))
        if "kaki" in P:
            c = np.array(P["kaki"][i], float) - hip
            lt, d = ik(pk, c, L1, L2, P.get("lutut", (sg * 0.12, 1, 0.5)))
            Ra = arah(a, lt - pk, (0, 1, 0.6))
            Rk = Ra @ arah(e, Ra.T @ (c - lt), Ra.T @ np.array((0, 1, 0.3)))
            Rt = Rk.T @ putar(P.get("telapak", 0) if np.isscalar(P.get("telapak", 0)) else P["telapak"][i], 0, -sg * 6)
            f.rotation_mode, f.rotation_quaternion = "QUATERNION", Matrix(Rt.tolist()).to_quaternion()
            sisa.append(d)
        else:
            f.rotation_euler = (0, 0, math.radians(-sg * 7))
    if sisa and min(sisa) < 0:
        print(f"[ORANG] {nama}: jangkauan kurang {min(sisa):.3f} m", flush=True)
    return akar


# ------------------------------------------------------------------ hiasan badan
def kancing(mat="OR_Putih", kerah=None):
    def f(g, t, s, w):
        if t == DETAIL:
            for z in (0.02, 0.10, 0.18, 0.26):
                g.bola((0, (0.104 + 0.05 * z) * s, z * s), (0.006, 0.003, 0.006), mat, 8, 4)
            g.kotak((0, 0.1085 * s, 0.13 * s), (0.030, 0.006, 0.40 * s), kerah or mat, 0.002, R=(-3, 0, 0))
        if t:
            for x in (-1, 1):
                g.batang((x * 0.052 * s, 0.035 * s, 0.405 * s), (x * 0.012 * s, 0.076 * s, 0.355 * s), 0.036, 0.012, kerah or mat, 0.004)
    return f


def motif_batik(g, t, s, w):
    if t == DETAIL:
        for i, z in enumerate(np.linspace(-0.07, 0.30, 9)):
            lb, dp, bl = (np.interp(z, *np.array(q).T) for q in (((-0.105, 0.170), (0, 0.156), (0.14, 0.162), (0.255, 0.174), (0.335, 0.168)), ((-0.105, 0.120), (0, 0.109), (0.14, 0.112), (0.255, 0.116), (0.335, 0.098)), ((-0.105, 0.134), (0, 0.112), (0.14, 0.108), (0.255, 0.112), (0.335, 0.102))))
            for a in np.linspace(0, TAU, 12, endpoint=False) + (i % 2) * TAU / 24:
                c, d = math.cos(a), math.sin(a)
                y = dp if d > 0 else bl
                x_, y_ = (np.sign(v) * abs(v) ** (2 / 2.3) for v in (c, d))
                nx, ny = np.sign(c) * abs(x_) ** 1.3 / lb, np.sign(d) * abs(y_) ** 1.3 / y
                g.kotak((lb * x_ * s * w, y * y_ * s, z * s), (0.030, 0.006, 0.030), "OR_Batik_Motif", 0.0, R=putar(0, 0, math.degrees(math.atan2(ny, nx)) - 90) @ putar(0, 45, 0))


def ransel(mat="OR_Tas"):
    def f(g, t, s, w):
        g.kotak((0, -0.185 * s, 0.17 * s), (0.28 * s, 0.13 * s, 0.38 * s), mat, 0.04 * s if t else 0, pilih(t, 1, 2, 4))
        if t:
            g.kotak((0, -0.255 * s, 0.11 * s), (0.20 * s, 0.05 * s, 0.17 * s), mat, 0.02 * s, 2)
            for x in (-1, 1):
                g.sapu(kotak2(0.036 * s, 0.010 * s), kurva([(x * 0.10 * s, -0.12 * s, 0.33 * s), (x * 0.108 * s, -0.03 * s, 0.412 * s), (x * 0.115 * s, 0.075 * s, 0.355 * s), (x * 0.128 * s, 0.112 * s, 0.22 * s), (x * 0.150 * s, 0.03 * s, 0.05 * s), (x * 0.12 * s, -0.12 * s, 0.03 * s)], pilih(t, 1, 3, 6)), mat, atas=(1, 0, 0))
    return f


def selempang(mat="OR_Tas_Merah"):
    def f(g, t, s, w):
        g.kotak((0.200 * s, 0.01 * s, -0.115 * s), (0.075 * s, 0.20 * s, 0.15 * s), mat, 0.02 if t else 0, 2)
        if t:
            q = [(0.185, 0.02, -0.05), (0.10, 0.118, 0.10), (-0.04, 0.122, 0.27), (-0.105, 0.05, 0.395), (-0.10, -0.04, 0.395), (0.02, -0.116, 0.22), (0.15, -0.09, 0.02), (0.188, -0.01, -0.05)]
            g.sapu(kotak2(0.024, 0.008), kurva(np.array(q) * s, pilih(t, 1, 3, 6)), mat, atas=(1, 0, 0))
    return f


def pita_pantul(g, t, s, w):
    """Garis reflektif jaket pengemudi ojek (tanpa merek)."""
    if t:
        a = np.linspace(0, TAU, pilih(t, 0, 14, 26), endpoint=False)
        g.kisi(np.array([np.c_[0.177 * s * w * np.cos(a), np.where(np.sin(a) > 0, 0.123, 0.121) * s * np.sin(a), np.full(len(a), z * s)] for z in (0.175, 0.205)]), "OR_Pantul", tutup_v=True, balik=True)
