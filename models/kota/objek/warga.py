"""warga.py: pejalan kaki, pengendara roda dua dan tiga, pengemudi mobil, serta kerbau."""
from orang import *


def pejalan(t):
    akar = simpul("Pejalan", jenis="orang", jumlah=6)
    x = lambda i: ((i - 2.5) * 0.95, 0, 0)
    orang(akar, "Orang_1", t, x(0), 1.68, "OR_Kulit_A", "pendek", baju="OR_Batik", celana="OR_Hitam", sepatu="OR_Kulit_Sepatu", hiasan=(motif_batik, kancing("OR_Batik_Motif", "OR_Batik")))
    orang(akar, "Orang_2", t, x(1), 1.56, "OR_Kulit_C", "hijab", "OR_Merah_Muda", baju="OR_Ungu", lengan="panjang", rok="OR_Ungu", celana="OR_Ungu", lebar=0.95)
    orang(akar, "Orang_3", t, x(2), 1.72, "OR_Kulit_C", "pendek", baju="OR_Putih", lengan="panjang", celana="OR_Navy", hiasan=(kancing("OR_Putih"), ransel("OR_Tas")))
    orang(akar, "Orang_4", t, x(3), 1.26, "OR_Kulit_A", "topi", baju="OR_Putih", celana="OR_Merah", kaki="pendek", hiasan=(kancing("OR_Putih"), ransel("OR_Biru")))
    orang(akar, "Orang_5", t, x(4), 1.58, "OR_Kulit_C", "kuncir", baju="OR_Kuning", celana="OR_Jin", sepatu="OR_Putih", hiasan=(selempang(),), lebar=0.93)
    orang(akar, "Orang_6", t, x(5), 1.63, "OR_Kulit_B", "caping", baju="OR_Krem", celana="OR_Hitam", kaki="pendek", sandal=1)
    return akar


def dua(x, y, z):
    return (-x, y, z), (x, y, z)


def pengendara(t):
    """Satu simpul Untuk_<Kendaraan> per kendaraan; asalnya sama dengan asal kendaraan itu."""
    akar = simpul("Pengendara", jenis="orang")
    U = lambda n: simpul("Untuk_" + n, akar)
    orang(U("Motor_Matik"), "Pengendara_Matik", t, kulit="OR_Kulit_A", kepala_="helm", warna_kepala="OR_Helm", baju="OR_Hijau", lengan="panjang", celana="OR_Hitam", hiasan=(pita_pantul,),
          pose=dict(pinggul=(0, -0.19, 0.838), condong=5, tangan=dua(0.268, 0.088, 1.000), kaki=dua(0.105, 0.165, 0.362)))
    orang(U("Motor_Bebek"), "Pengendara_Bebek", t, kulit="OR_Kulit_B", kepala_="helm", warna_kepala="OR_Helm_Merah", baju="OR_Biru", celana="OR_Abu", hiasan=(kancing("OR_Biru"),),
          pose=dict(pinggul=(0, -0.21, 0.872), condong=7, tangan=dua(0.288, 0.046, 0.992), kaki=dua(0.182, -0.045, 0.304)))
    orang(U("Motor_Sport"), "Pengendara_Sport", t, kulit="OR_Kulit_C", kepala_="helm", warna_kepala="OR_Helm_Putih", baju="OR_Hitam", lengan="panjang", celana="OR_Jin",
          pose=dict(pinggul=(0, -0.29, 0.903), condong=20, tangan=dua(0.325, 0.102, 1.062), kaki=dua(0.178, -0.238, 0.386), sarung="OR_Hitam"))
    orang(U("Sepeda"), "Pesepeda", t, H=1.62, kulit="OR_Kulit_C", kepala_="pendek", baju="OR_Merah", celana="OR_Abu", kaki="pendek", sepatu="OR_Putih",
          pose=dict(pinggul=(0, -0.285, 0.935), condong=9, tangan=dua(0.288, -0.004, 1.030), kaki=((-0.122, -0.222, 0.555), (0.122, -0.222, 0.215)), telapak=-8))
    orang(U("Becak"), "Penggowes_Becak", t, H=1.64, kulit="OR_Kulit_B", kepala_="caping", baju="OR_Oranye", celana="OR_Navy", kaki="pendek", sandal=1,
          pose=dict(pinggul=(0, -0.340, 0.968), condong=29, tangan=dua(0.285, 0.132, 1.028), kaki=((-0.122, -0.342, 0.570), (0.122, -0.342, 0.230)), telapak=-8))
    orang(U("Becak_Penumpang"), "Penumpang_Becak", t, H=1.54, kulit="OR_Kulit_C", kepala_="hijab", warna_kepala="OR_Toska", baju="OR_Merah_Muda", lengan="panjang", celana="OR_Merah_Muda", lebar=0.95,
          pose=dict(pinggul=(0, 0.575, 0.712), condong=-6, tangan=dua(0.10, 0.80, 0.830), kaki=dua(0.085, 0.985, 0.420), siku=(0, -0.7, -0.7)))
    orang(U("Bajaj"), "Pengemudi_Bajaj", t, kulit="OR_Kulit_B", kepala_="topi", baju="OR_Biru", celana="OR_Hitam", sandal=1,
          pose=dict(pinggul=(0, 0.075, 0.862), condong=12, tangan=dua(0.286, 0.495, 0.965), kaki=dua(0.140, 0.395, 0.392)))
    orang(U("Traktor_Tangan"), "Petani_Traktor", t, H=1.64, kulit="OR_Kulit_B", kepala_="caping", baju="OR_Toska", lengan="panjang", celana="OR_Navy", kaki="pendek", sandal=1,
          pose=dict(pinggul=(0, -2.05, 0.862), condong=8, tangan=dua(0.355, -1.735, 0.998), kaki=((-0.09, -1.86, 0.066), (0.09, -2.24, 0.080)), telapak=(0, -12)))
    return akar


PENGEMUDI = {  # objek: (y alas jok, z muka jok, lantai, pusat setir y z, miring setir, x)
    "Mobil_City": (-0.08, 0.575, 0.30, 0.35, 0.88, 26, 0.34), "Mobil_MPV": (0.0, 0.635, 0.36, 0.43, 0.96, 26, 0.34), "Mobil_Sedan": (-0.02, 0.585, 0.31, 0.38, 0.87, 26, 0.34), "Mobil_SUV": (-0.05, 0.855, 0.58, 0.41, 1.165, 26, 0.34),
    "Angkot": (0.66, 0.775, 0.50, 1.05, 1.02, 52, 0.34), "Ambulans": (1.05, 0.895, 0.62, 1.49, 1.22, 45, 0.34), "Mobil_Pikap": (0.78, 0.875, 0.60, 1.15, 1.07, 50, 0.34), "Truk_Boks": (1.55, 1.255, 0.98, 2.09, 1.37, 55, 0.34),
    "Truk_Kontainer": (1.80, 1.495, 1.22, 2.35, 1.67, 52, 0.34)}


def pengemudi(t):
    """Pengemudi untuk mobil dan truk (setir kanan). Asal tiap simpul sama dengan asal kendaraannya."""
    akar = simpul("Pengemudi", jenis="orang")
    baju = ("OR_Biru", "OR_Putih", "OR_Abu", "OR_Hijau", "OR_Oranye", "OR_Putih", "OR_Krem", "OR_Navy", "OR_Merah")
    for i, (n, (y, z, lt, ys, zs, mr, x)) in enumerate(PENGEMUDI.items()):
        c, s = math.cos(math.radians(mr)), math.sin(math.radians(mr))
        r = 0.165
        tg = [(x + d * r, ys - 0.075 * c - 0.02, zs + 0.045 + 0.02 * c) for d in (-1, 1)]
        ky = min(y + 0.60, ys + 0.24)
        orang(simpul("Untuk_" + n, akar), "Pengemudi_" + n, t, H=1.62, kulit=("OR_Kulit_A", "OR_Kulit_B", "OR_Kulit_C")[i % 3], kepala_="pendek", baju=baju[i], celana="OR_Hitam",
              pose=dict(pinggul=(x, y - 0.115, z + 0.075), condong=-9, tangan=tg, kaki=[(x + d * 0.095, ky, lt + 0.105) for d in (-1, 1)], telapak=16, tunduk=0))
    return akar


# ------------------------------------------------------------------ kerbau
bahan("HW_Kerbau", "#4b4541", 0.85)
bahan("HW_Kerbau_Terang", "#8f8279", 0.85)
bahan("HW_Tanduk", "#2d2a29", 0.5)
bahan("HW_Hidung", "#1e1b1b", 0.4)
bahan("HW_Tali", "#c9a567", 0.9)


def kerbau(t):
    """Kerbau lumpur: tinggi pundak 1,32 m, tanduk sabit melebar ke samping-belakang, muka ke +Y."""
    akar = simpul("Kerbau", jenis="hewan", tinggi=1.32, panjang=2.5, paha=0.50, betis=0.42, langkah=0.56)
    n = pilih(t, 8, 14, 28)
    g = Geo()
    cangkang(g, [(-1.02, 0.98, 0.03, 0.03, 0.05), (-0.97, 1.00, 0.17, 0.15, 0.24), (-0.80, 0.98, 0.28, 0.265, 0.36), (-0.45, 0.92, 0.345, 0.305, 0.36), (0.0, 0.86, 0.375, 0.345, 0.37), (0.38, 0.92, 0.335, 0.365, 0.38), (0.66, 0.99, 0.265, 0.330, 0.36), (0.86, 1.04, 0.190, 0.225, 0.30), (1.00, 1.08, 0.12, 0.15, 0.20)],
             "HW_Kerbau", t, n=n, pangkat=(2.2, 2.2), miring=False)
    if t:  # tulang punggung, pinggul menonjol, bulan sabit di dada
        g.pipa(kurva([(0, -0.92, 1.150), (0, -0.70, 1.250), (0, -0.2, 1.205), (0, 0.35, 1.285), (0, 0.72, 1.300)], pilih(t, 0, 2, 4)), 0.030, "HW_Kerbau", pilih(t, 0, 6, 10))
        for s in (-1, 1):
            g.bola((s * 0.18, -0.74, 1.13), (0.10, 0.15, 0.085), "HW_Kerbau", pilih(t, 0, 8, 14), pilih(t, 0, 5, 8)).bola((s * 0.175, 0.62, 0.95), (0.13, 0.17, 0.24), "HW_Kerbau", pilih(t, 0, 10, 18), pilih(t, 0, 6, 10)).bola((s * 0.185, -0.70, 0.86), (0.15, 0.20, 0.26), "HW_Kerbau", pilih(t, 0, 10, 18), pilih(t, 0, 6, 10))
    objek("Badan", g, akar, sudut=50)
    k = Geo()  # asal di pangkal leher (0; 0,90; 1,06)
    cangkang(k, [(-0.10, 0.00, 0.165, 0.20, 0.25), (0.14, 0.055, 0.140, 0.155, 0.20), (0.34, 0.10, 0.130, 0.125, 0.155), (0.44, 0.10, 0.128, 0.118, 0.150), (0.56, 0.04, 0.108, 0.105, 0.120), (0.72, -0.07, 0.082, 0.080, 0.085), (0.82, -0.15, 0.080, 0.070, 0.070)], "HW_Kerbau", t, n=n, pangkat=(2.3, 2.2))
    cangkang(k, [(0.795, -0.125, 0.082, 0.074, 0.074), (0.86, -0.175, 0.080, 0.062, 0.062), (0.90, -0.205, 0.050, 0.036, 0.036)], "HW_Hidung", t, n=n, pangkat=(2.5, 2.3))
    for s in (-1, 1):
        q = kurva([(s * 0.085, 0.40, 0.185), (s * 0.27, 0.36, 0.225), (s * 0.47, 0.20, 0.270), (s * 0.56, -0.03, 0.345), (s * 0.49, -0.24, 0.440)], pilih(t, 1, 3, 6))
        k.pipa(q, np.interp(np.linspace(0, 1, len(q)), (0, 0.5, 1), (0.058, 0.042, 0.006)), "HW_Tanduk", pilih(t, 4, 7, 12))
        d = np.array([(0, 0), (0.5, 0.085), (0.85, 0.055), (1.0, 0.0), (0.85, -0.055), (0.5, -0.085)])
        o = Geo().lempeng(np.c_[d[:, 0] * 0.24, d[:, 1]], -0.010, 0.010, "HW_Kerbau")
        k.gabung(o if s > 0 else o.pantul(), putar(18, s * 16, -s * 14), (s * 0.115, 0.375, 0.085))
        if t:
            k.bola((s * 0.118, 0.500, 0.105), (0.014, 0.022, 0.020), "HW_Hidung", 10, 6).bola((s * 0.040, 0.888, -0.170), (0.017, 0.012, 0.014), "HW_Kerbau", 8, 5)
    if t:
        a = np.linspace(0, TAU, pilih(t, 0, 10, 18), endpoint=False)
        k.pipa(np.c_[0.112 * np.cos(a), 0.635 + 0.055 * np.sin(a), -0.01 + 0.112 * np.sin(a)], 0.011, "HW_Tali", 5, tutup=True)
    objek("Kepala", k, akar, (0, 0.90, 1.06), gerak="ayun", sumbu="x", maks=18.0, sudut=50)
    for nama, x, y in (("FL", -0.185, 0.60), ("FR", 0.185, 0.60), ("RL", -0.190, -0.70), ("RR", 0.190, -0.70)):
        a, b = Geo(), Geo()  # sendi atas di dalam badan (z 0,92), lutut di z 0,42
        loft(a, [(0.02, 0, 0, 0.05, 0.08), (-0.11, 0, 0, 0.098, 0.145), (-0.26, 0, 0, 0.092, 0.125), (-0.42, 0, 0, 0.070, 0.082), (-0.50, 0, 0, 0.062, 0.068)], "HW_Kerbau", t, pilih(t, 6, 9, 16))
        loft(b, [(0.05, 0, 0, 0.030, 0.034), (0.02, 0, 0, 0.060, 0.066), (-0.04, 0, 0, 0.060, 0.064), (-0.19, 0, 0, 0.045, 0.047), (-0.31, 0, 0, 0.052, 0.056)], "HW_Kerbau", t, pilih(t, 6, 9, 16), atas=False)
        loft(b, [(-0.29, 0, 0, 0.050, 0.054), (-0.35, 0, 0.004, 0.056, 0.064), (-0.42, 0, 0.012, 0.070, 0.086)], "HW_Hidung", t, pilih(t, 6, 9, 16))
        p = objek("Kaki_" + nama, a, akar, (x, y, 0.92), gerak="ayun", sumbu="x", maks=24.0, sudut=50)
        objek("Lutut_" + nama, b, p, (0, 0, -0.50), gerak="ayun", sumbu="x", maks=40.0, sudut=50)
    e = Geo().pipa(kurva([(0, 0, 0), (0, -0.075, -0.06), (0, -0.085, -0.32), (0, -0.07, -0.58)], pilih(t, 1, 3, 5)), np.linspace(0.030, 0.014, 3 * pilih(t, 1, 3, 5) + 1), "HW_Kerbau", pilih(t, 4, 6, 10))
    e.bola((0, -0.07, -0.66), (0.032, 0.032, 0.11), "HW_Tanduk", pilih(t, 5, 8, 14), pilih(t, 4, 6, 9))
    objek("Ekor", e, akar, (0, -0.98, 1.08), gerak="ayun", sumbu="y", maks=30.0)
    return akar
