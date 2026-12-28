"""Bandingkan sudut kaki depan klip Jalan dengan grizzly asli (Shine dkk. 2017, JEB 220:1322, Gambar 3, kurva jalan dibaca dari grafik).
blender -b --factory-startup --python cek_sendi.py"""
import os, sys
A = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(A, "parts")]
sys.path.append(os.path.join(A, "..", "kuda_perang", "parts"))
sys.path.append(os.path.join(A, "..", "manekin"))
import numpy as np
import kerangka as k

ASLI = {"lengan atas thd datar": (85, 60, 43, 35, 22), "siku": (150, 141, 143, 152, 130), "pergelangan": (130, 117, 108, 105, 200)}


def sudut3(a, b, c):
    u, v = a - b, c - b
    return np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1)))


def titik(t, fungsi):
    D, g = fungsi(t)
    G, H = k.global_(D, g)
    p = {n: H[n] for n in k.TULANG}
    p.update({n + "_u": H[n] + G[n] @ (k.TULANG[n][1] - k.TULANG[n][0]) for n in k.TULANG})
    return p


def jalan():
    k.KURANG[0] = 0
    d = {n: [] for n in ASLI}
    belikat, paha, lutut = [], [], []
    for q in np.linspace(0, 1, 5):
        p = titik((q * k.TAPAK * .999 + getattr(k, "JEDA", .20)) % 1, k.jalan)
        b, s, w, j = p["Depan_Lengan_L"], p["Depan_Hasta_L"], p["Depan_Telapak_L"], p["Depan_Jari_L_u"]
        v = s - b
        d["lengan atas thd datar"].append(np.degrees(np.arctan2(-v[2], v[1])))
        d["siku"].append(sudut3(b, s, w))
        a = np.array(sudut3(s, w, j))
        n = np.cross(s - w, j - w)[0]
        d["pergelangan"].append(a if n > 0 else 360 - a)
        v = b - p["Depan_Belikat_L"]
        belikat.append(np.degrees(np.arctan2(-v[1], -v[2])))
    for q in np.linspace(0, 1, 41):
        p = titik(q, k.jalan)
        v = p["Belakang_Betis_L"] - p["Belakang_Paha_L"]
        paha.append(np.degrees(np.arctan2(-v[1], -v[2])))
        lutut.append(sudut3(p["Belakang_Paha_L"], p["Belakang_Betis_L"], p["Belakang_Telapak_L"]))
    for n in ASLI:
        print(f"SENDI {n:22s} model {[round(float(x)) for x in d[n]]}  asli {list(ASLI[n])}")
    print(f"SENDI belikat {[round(float(x)) for x in belikat]}; paha {min(paha):.0f}..{max(paha):.0f}, lutut {min(lutut):.0f}..{max(lutut):.0f}; "
          f"laju {k.LANGKAH / k.DETIK:.2f} m/d, menapak {k.TAPAK * k.DETIK:.2f} d, jangkauan kurang {k.KURANG[0] * 1000:.0f} mm")


if __name__ == "__main__":
    jalan()
