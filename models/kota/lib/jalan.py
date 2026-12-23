"""jalan.py: potongan melintang jalan, marka, kereb, trotoar, dan rel. Dipakai modul jalan dan pembuat tapak miniatur.

Patokan: lajur 3,5 m; kemiringan melintang 2 %; kereb 15 cm; trotoar minimal 1,8 m; landai kursi roda paling curam 1:12;
zebra cross garis 30 cm berselang 30 cm didahului garis henti; marka putus 3 m garis 5 m jeda.
"""
import math

import numpy as np

from bangunan import *

bahan("JL_Aspal", "#54565a", 0.93, tekstur="aspal", ubin=4.0)
bahan("JL_Aspal_Tua", "#66676a", 0.95, tekstur="aspal", ubin=4.0)
bahan("JL_Marka", "#f3f2ea", 0.75)
bahan("JL_Marka_Kuning", "#eebb30", 0.75)
bahan("JL_Kereb", "#c4c1b8", 0.85, tekstur="beton", ubin=3.0)
bahan("JL_Kereb_Hitam", "#2c2d2f", 0.85)
bahan("JL_Kereb_Putih", "#eeeee8", 0.8)
bahan("JL_Trotoar", "#c9b9a4", 0.85, tekstur="paving", ubin=1.2)
bahan("JL_Pemandu", "#e9b824", 0.75)
bahan("JL_Tutup", "#5b5f61", 0.6, 0.55)
bahan("JL_Rumput", "#86ad4c", 0.95, tekstur="rumput", ubin=4.0)
bahan("JL_Tanah", "#a98a62", 0.95, tekstur="tanah", ubin=4.0)
bahan("JL_Air_Got", "#5d6f62", 0.15)
KEREB = 0.15
MIRING = 0.02


def jalur(titik, n=None):
    """Garis tengah halus 2D menjadi (titik, arah, kanan, jarak kumulatif)."""
    p = np.asarray(titik, float)
    e = np.diff(p, axis=0)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(e, axis=1))])
    if n:
        q = np.linspace(0, s[-1], n)
        p = np.stack([np.interp(q, s, p[:, k]) for k in range(p.shape[1])], 1)
        s = q
    d = satuan(np.gradient(p[:, :2], axis=0)) if len(p) > 2 else np.tile(satuan(p[1, :2] - p[0, :2]), (len(p), 1))
    return p, d, np.c_[d[:, 1], -d[:, 0]], s


def pita(g, titik, a, b, mat, za=0.0, zb=0.0, dasar=0.0, bagi=1):
    """Pita permukaan sepanjang garis dari geseran a ke b (kanan positif) dengan tinggi za..zb di atas `dasar`."""
    p, d, r, s = jalur(titik)
    z = p[:, 2] if p.shape[1] > 2 else np.zeros(len(p))
    f = np.linspace(0, 1, bagi + 1)
    S = np.array([np.c_[p[:, :2] + r * (a + (b - a) * k), z + dasar + za + (zb - za) * k] for k in f])
    return g.kisi(S, mat, balik=b < a)


def garis(g, titik, geser, lebar, mat="JL_Marka", putus=None, z=0.012, mulai=0.0, akhir=None):
    """Marka memanjang. putus = (panjang garis, jeda)."""
    p, d, r, s = jalur(titik)
    akhir = s[-1] if akhir is None else akhir
    seg = [(mulai, akhir)] if putus is None else [(a, min(a + putus[0], akhir)) for a in np.arange(mulai, akhir - 0.4, sum(putus))]
    for a, b in seg:
        q = np.unique(np.r_[a, s[(s > a) & (s < b)], b])
        t = np.stack([np.interp(q, s, p[:, k]) for k in range(p.shape[1])], 1)
        rr = satuan(np.stack([np.interp(q, s, r[:, k]) for k in range(2)], 1))
        h = t[:, 2] if t.shape[1] > 2 else np.zeros(len(t))
        g.kisi(np.array([np.c_[t[:, :2] + rr * (geser + w), h + z] for w in (-lebar / 2, lebar / 2)]), mat)
    return g


def punggung(x, w, m=MIRING):
    """Tinggi permukaan aspal pada geseran x untuk jalan selebar w (punggung di tengah)."""
    return m * (w / 2 - abs(x))


def kereb(g, t, titik, geser, sisi, tinggi=KEREB, lebar=0.18, belang=False, dasar=0.0):
    """Kereb beton miring tumpul; sisi +1 bila trotoar di sebelah kanan garis. belang: cat hitam putih."""
    p, d, r, s = jalur(titik)
    z = (p[:, 2] if p.shape[1] > 2 else np.zeros(len(p))) + dasar
    pr = [(0, -0.05), (0.02, tinggi - 0.03), (0.05, tinggi), (lebar, tinggi)] if t else [(0, -0.05), (0.0, tinggi), (lebar, tinggi)]
    S = np.array([np.c_[p[:, :2] + r * (geser + sisi * a), z + b] for a, b in pr])
    if not belang or not t:
        return g.kisi(S, "JL_Kereb", balik=sisi < 0)
    q = np.arange(0, s[-1] + 1e-6, 0.6)
    q = np.unique(np.r_[q, s[-1]])
    S = np.array([np.stack([np.interp(q, s, l[:, k]) for k in range(3)], 1) for l in S])
    M = np.array(["JL_Kereb_Hitam", "JL_Kereb_Putih"], object)[np.tile(np.arange(len(q) - 1) % 2, len(pr) - 1)]
    return g.kisi(S, M, balik=sisi < 0)


def zebra(g, c, arah, panjang, lebar=3.0, garis_=0.30, jeda=0.30, z=0.013):
    """Penyeberangan: panjang = lebar jalan yang dilintasi, arah = vektor menyeberang."""
    d = satuan(np.asarray(arah, float))
    r = np.array([d[1], -d[0]])
    n = int((panjang + jeda) / (garis_ + jeda))
    a0 = -(n * garis_ + (n - 1) * jeda) / 2
    for i in range(n):
        a = a0 + i * (garis_ + jeda)
        q = [np.asarray(c, float)[:2] + d * u + r * v for u, v in ((a, lebar / 2), (a + garis_, lebar / 2), (a + garis_, -lebar / 2), (a, -lebar / 2))]
        k = np.cross(np.r_[q[1] - q[0], 0], np.r_[q[2] - q[1], 0])[2]
        g.tambah([(*x, z) for x in (q if k > 0 else q[::-1])], [(0, 1, 2, 3)], "JL_Marka")
    return g


def panah(g, c, arah, jenis="lurus", z=0.013, s=1.0):
    """Panah lajur: lurus, kiri, kanan."""
    d = satuan(np.asarray(arah, float))
    r = np.array([d[1], -d[0]])
    B = {"lurus": [[(-0.08, -2.0), (0.08, -2.0), (0.08, 0.6), (-0.08, 0.6)], [(-0.35, 0.6), (0.35, 0.6), (0, 2.0)]],
         "kanan": [[(-0.08, -2.0), (0.08, -2.0), (0.08, 0.42), (-0.08, 0.62)], [(-0.08, 0.62), (0.08, 0.42), (0.55, 0.42), (0.55, 0.62)], [(0.55, 0.15), (1.15, 0.52), (0.55, 0.89)]]}
    B["kiri"] = [[(-x, y) for x, y in p][::-1] for p in B["kanan"]]
    for p in B[jenis]:
        g.tambah([(*(np.asarray(c, float)[:2] + r * x * s + d * y * s), z) for x, y in p], [tuple(range(len(p)))], "JL_Marka")
    return g


def pemandu(g, t, a, b, titik_henti=False, lebar=0.30):
    """Ubin pemandu kuning: garis timbul (jalan terus) atau bulatan (berhenti)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = satuan(b - a)
    r = np.array([d[1], -d[0], 0])
    L = np.linalg.norm(b - a)
    q = [a + r * lebar / 2, b + r * lebar / 2, b - r * lebar / 2, a - r * lebar / 2]
    g.tambah([x + [0, 0, 0.006] for x in q], [(0, 1, 2, 3)], "JL_Pemandu")
    if t < DETAIL:
        return g
    if titik_henti:
        o = Geo().bubut([(0.0145, 0), (0.011, 0.005), (0, 0.005)], "JL_Pemandu", 6)
        nx, ny = int(L / 0.06), int(lebar / 0.06)
        g.ulang(o, [a + d * (0.03 + 0.06 * i) + r * (-lebar / 2 + 0.03 + 0.06 * j) + [0, 0, 0.006] for i in range(nx) for j in range(ny)])
    else:
        n = max(1, int(L / 0.30))
        o = Geo().kotak((0, 0, 0.0025), (0.028, 0.26, 0.005), "JL_Pemandu", lancip=(0.6, 0.96))
        M = np.stack([r, d, [0, 0, 1.0]], 1)
        g.ulang(o, [a + d * (0.15 + 0.30 * i) + r * (-0.1125 + 0.075 * j) + [0, 0, 0.006] for i in range(n) for j in range(4)], M)
    return g


def tutup_got(g, t, c, s=0.62, z=None):
    """Tutup lubang got besi berkisi."""
    x, y, h = c
    g.balok((x - s / 2, y - s / 2, h), (x + s / 2, y + s / 2, h + 0.008), "JL_Tutup")
    if t == DETAIL:
        for i in range(7):
            g.balok((x - s * 0.42 + i * s * 0.14 - 0.016, y - s * 0.42, h + 0.008), (x - s * 0.42 + i * s * 0.14 + 0.016, y + s * 0.42, h + 0.014), "BG_Gelap")


def ruas(g, t, titik, lebar=7.0, trotoar=(2.4, 2.4), marka="dua", belang=False, mat="JL_Aspal", dasar=0.0, bahu=0.0, bahu_mat="JL_Rumput", pandu=True, tepi_bawah=True):
    """Ruas jalan lengkap sepanjang garis tengah: aspal berpunggung, marka, kereb, trotoar berubin pemandu.

    dasar = tinggi tepi aspal. trotoar = lebar (kiri, kanan), 0 = tanpa. marka: dua, empat, satu, None.
    """
    P = np.asarray(titik, float)
    w = lebar / 2
    k = MIRING * w
    for s in (-1, 1):
        pita(g, P, 0, s * w, mat, k, 0, dasar)
    z = lambda x: dasar + punggung(x, lebar) + 0.012
    if marka == "dua":
        garis(g, P, 0, 0.12, "JL_Marka", (3.0, 5.0), z(0), 1.0)
    elif marka == "penuh":
        garis(g, P, 0, 0.12, "JL_Marka", None, z(0))
    elif marka == "empat":
        for x in (-0.14, 0.14):
            garis(g, P, x, 0.10, "JL_Marka_Kuning" if False else "JL_Marka", None, z(0.14))
        for x in (-lebar / 4, lebar / 4):
            garis(g, P, x, 0.12, "JL_Marka", (3.0, 5.0), z(x), 1.0)
    elif marka == "searah":
        n = max(1, round(lebar / 3.5))
        for i in range(1, n):
            x = -w + lebar * i / n
            garis(g, P, x, 0.12, "JL_Marka", (3.0, 5.0), z(x), 1.0)
    if marka:
        for x in (-w + 0.25, w - 0.25):
            garis(g, P, x, 0.12, "JL_Marka", None, z(x))
    for s, l in zip((-1, 1), trotoar):
        if l > 0:
            kereb(g, t, P, s * w, s, belang=belang, dasar=dasar)
            pita(g, P, s * (w + 0.18), s * (w + l), "JL_Trotoar", KEREB, KEREB + 0.01, dasar)
            if tepi_bawah:
                pita(g, P, s * (w + l), s * (w + l + 1e-4), "JL_Kereb", KEREB + 0.01, -dasar, dasar)
            if pandu and l >= 1.8:
                p, d, r, S = jalur(P)
                q = np.c_[p[:, :2] + r * s * (w + l * 0.62), (p[:, 2] if p.shape[1] > 2 else 0) + np.full(len(p), dasar + KEREB + 0.006)]
                for a, b in ruas_panjang(q, 1.2):
                    pemandu(g, t, a, b)
        elif bahu:
            pita(g, P, s * w, s * (w + bahu), bahu_mat, 0, -0.05 * bahu, dasar)
    return g


def busur_titik(c, r, a0, a1, n):
    a = np.radians(np.linspace(a0, a1, n + 1))
    return np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)]


def tepi_trotoar(g, t, titik, sisi, lebar=3.0, belang=False, pandu=True, mat="JL_Trotoar", henti=(), landai=()):
    """Kereb dan trotoar sepanjang garis kereb terbuka. landai = [(jarak pusat, lebar)] tempat kereb diturunkan (landai kursi roda).

    Landai: kereb turun ke 1 cm, permukaan trotoar turun 1:12 selebar `lebar_landai` melintang.
    """
    p, d, r, s = jalur(titik)
    if landai:  # sisipkan titik di batas landai
        q = np.unique(np.r_[s, *[[c - w / 2 - 0.35, c - w / 2, c + w / 2, c + w / 2 + 0.35] for c, w in landai]])
        q = q[(q >= 0) & (q <= s[-1])]
        p = np.stack([np.interp(q, s, p[:, k]) for k in range(p.shape[1])], 1)
        r = satuan(np.stack([np.interp(q, s, r[:, k]) for k in range(2)], 1))
        s = q
    h = np.full(len(s), KEREB)
    for c, w in landai:
        x = np.abs(s - c)
        h = np.minimum(h, np.clip(0.01 + (x - w / 2) / 0.35 * (KEREB - 0.01), 0.01, KEREB))
    at = lambda a, z: np.c_[p[:, :2] + r * sisi * a, z]
    g.kisi(np.array([at(0, np.full(len(s), -0.05)), at(0.02, h - np.minimum(0.03, h * 0.3)), at(0.05, h), at(0.18, h)]), _belang(s, 3, belang and t), balik=sisi < 0)
    lr = 1.75  # panjang landai 1:12 untuk 14 cm
    z0 = KEREB + 0.006
    g.kisi(np.array([at(0.18, h), at(min(lr, lebar - 0.4), np.full(len(s), z0)), at(lebar, np.full(len(s), z0 + 0.004))]), mat, balik=sisi < 0)
    if pandu:
        q = at(lebar * 0.72, np.full(len(s), z0 + 0.002))
        for a, b in ruas_panjang(q, 1.2):
            pemandu(g, t, a, b)
        for c, w in landai:
            i = [np.interp(c + e * w / 2, s, np.arange(len(s))) for e in (-1, 1)]
            f = lambda j, a: np.array([*[np.interp(j, np.arange(len(s)), at(a, z0 * np.ones(len(s)))[:, m]) for m in range(2)], 0])
            a, b = f(i[0], 0.42), f(i[1], 0.42)
            zz = 0.01 + (0.42 - 0.18) / (lr - 0.18) * (z0 - 0.01) + 0.004
            a[2] = b[2] = zz
            pemandu(g, t, a, b, True, 0.36)
            m = (f(i[0], 0.62) + f(i[1], 0.62)) / 2
            e = (f(i[0], lebar * 0.72) + f(i[1], lebar * 0.72)) / 2
            m[2], e[2] = zz + 0.02, z0 + 0.002
            pemandu(g, t, m, e)
    return p, r, s


def ruas_panjang(q, minimal=1.2, belok=4.0):
    """Gabungkan ruas pendek yang segaris; lengkung tetap diikuti dengan ruas sepanjang `minimal`."""
    a, out = 0, []
    for i in range(1, len(q)):
        l = np.linalg.norm(q[i] - q[a])
        akhir = i == len(q) - 1
        lurus = not akhir and np.degrees(np.arccos(np.clip(satuan(q[i] - q[a])[:2] @ satuan(q[i + 1] - q[i])[:2], -1, 1))) < 0.05
        if akhir or (l >= minimal and not lurus):
            if l > 0.05:
                out.append((q[a], q[i]))
            a = i
    return out


def _belang(s, baris, ya):
    if not ya:
        return "JL_Kereb"
    m = ((s[:-1] + s[1:]) / 2 // 0.6).astype(int) % 2
    return np.array(["JL_Kereb_Hitam", "JL_Kereb_Putih"], object)[np.tile(m, baris)]


def rapat(titik, langkah=0.6):
    """Sisipkan titik supaya tiap ruas tidak lebih panjang dari langkah."""
    p = np.asarray(titik, float)
    out = []
    for a, b in zip(p[:-1], p[1:]):
        n = max(1, int(math.ceil(np.linalg.norm(b - a) / langkah - 1e-6)))
        out.append(a + (b - a) * (np.arange(n) / n)[:, None])
    return np.vstack(out + [p[-1:]])


def isi_poli(g, titik, z, mat, uv=True):
    q = np.asarray(titik, float)
    a = 0.5 * np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])
    q = q if a > 0 else q[::-1]
    return g.tambah(np.c_[q, np.full(len(q), z)], [tuple(range(len(q)))], mat)


def blok(g, t, x0, y0, x1, y1, R=6.0, lebar=3.0, isi="BG_Paving", belang=False, pandu=True, landai=None, sudut=(1, 1, 1, 1)):
    """Blok kota: kereb berkeliling bersudut bulat, trotoar, dan isi. landai=True memberi landai di tiap sudut penyeberangan."""
    seg = pilih(t, 3, 6, 10)
    P = bulat(persegi(x0, y0, x1, y1), [R if s else 0.01 for s in sudut], seg)
    # mulai dari tengah sisi bawah agar sambungan lurus
    m = np.array([(x0 + x1) / 2, y0])
    k = int(np.argmin(np.where(P[:, 1] < y0 + 1e-6, np.where(P[:, 0] > m[0], P[:, 0], 1e9), 1e9)))
    P = np.vstack([m, np.roll(P, -k, 0), m])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    ld = []
    if landai:
        for c in (np.array([x1 - R - 2.2, y0]), np.array([x1, y0 + R + 2.2]), np.array([x1, y1 - R - 2.2]), np.array([x1 - R - 2.2, y1]), np.array([x0 + R + 2.2, y1]), np.array([x0, y1 - R - 2.2]), np.array([x0, y0 + R + 2.2]), np.array([x0 + R + 2.2, y0])):
            j = [i for i in range(len(P) - 1) if abs(np.linalg.norm(c - P[i]) + np.linalg.norm(P[i + 1] - c) - np.linalg.norm(P[i + 1] - P[i])) < 1e-6]
            if j:
                ld.append((s[j[0]] + np.linalg.norm(c - P[j[0]]), 1.8))
    Q = rapat(P, 0.6) if belang and t else P
    p, r, _ = tepi_trotoar(g, t, Q, -1, lebar, belang, pandu, landai=ld)
    isi_poli(g, (p[:, :2] - r * lebar)[:-1], KEREB + 0.01, isi)
    return g
