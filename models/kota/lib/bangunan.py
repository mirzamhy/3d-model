"""bangunan.py: alat gedung dan rumah. Muka bangunan menghadap -Y (di Three.js: +Z, ke arah penonton).

Denah = poligon berlawanan jarum jam dilihat dari atas. Muka(g, t, a, b) memakai koordinat (u ke kanan, v ke atas, n keluar).
Ukuran patokan: lantai rumah 3,0-3,2 m, kantor 4,0 m; pagar tangga 1,0-1,1 m; tanjakan anak tangga 17-18 cm; genteng 30-40 derajat.
"""
import math

import numpy as np

from kit import *

# ------------------------------------------------------------------ material
bahan("BG_Dinding", "#efe9dd", 0.88, tekstur="plester", ubin=3.0)
bahan("BG_Dinding_Dua", "#cfc6b4", 0.88, tekstur="plester", ubin=3.0)
bahan("BG_Aksen", "#d9822b", 0.7, tekstur="plester", ubin=3.0)
bahan("BG_Beton", "#b7b4ad", 0.88, tekstur="beton", ubin=3.0)
bahan("BG_Beton_Gelap", "#7f7e7a", 0.88, tekstur="beton", ubin=3.0)
bahan("BG_Dak", "#a3a09a", 0.92, tekstur="beton", ubin=3.0)
bahan("BG_Batu_Alam", "#8d8881", 0.85, tekstur="batu_kali", ubin=2.0)
bahan("BG_Bata", "#ab5a41", 0.88, tekstur="bata", ubin=0.96)
bahan("BG_Kaca", "#35505d", 0.07, 0.35)
bahan("BG_Kaca_Dua", "#4d6f7f", 0.08, 0.4)
bahan("BG_Kaca_Tirai", "#9aa19c", 0.30)
bahan("BG_Kaca_Lampu", "#f3d08a", 0.35, pijar=0.35)
bahan("BG_Kaca_Bening", "#a9c3cd", 0.04, alpha=0.26, dua_sisi=True)
bahan("BG_Kusen", "#f4f3ee", 0.5)
bahan("BG_Kaca_A", "#b3cfdc", 0.08, 0.85)
bahan("BG_Kaca_B", "#9dbfcf", 0.09, 0.85)
bahan("BG_Kaca_C", "#c7dde6", 0.10, 0.8)
bahan("BG_Kaca_Spandrel", "#6c8c9c", 0.24, 0.55)
bahan("BG_Kaca_Hijau", "#9fcabd", 0.09, 0.8)
bahan("BG_Kusen_Gelap", "#2b2f32", 0.45, 0.4)
bahan("BG_Kayu", "#8d5f39", 0.7, tekstur="kayu", ubin=1.2)
bahan("BG_Kayu_Tua", "#5d3d26", 0.75, tekstur="kayu", ubin=1.2)
bahan("BG_Genteng_Lembar", "#b4553c", 0.78, tekstur="genteng", ubin=0.96, timbul=1.15)
bahan("BG_Genteng", "#b4553c", 0.78, tekstur="genteng_kecil", ubin=2.88, timbul=0.70)
bahan("BG_Genteng_B", "#a1472f", 0.8, tekstur="genteng_kecil", ubin=2.88, timbul=0.70)
bahan("BG_Genteng_C", "#c4684c", 0.78, tekstur="genteng_kecil", ubin=2.88, timbul=0.70)
bahan("BG_Bubungan", "#9a4530", 0.8)
bahan("BG_Seng", "#aab3b8", 0.42, 0.55, tekstur="seng", ubin=0.76)
bahan("BG_Logam", "#aeb4b8", 0.38, 0.75)
bahan("BG_Logam_Gelap", "#3b4044", 0.5, 0.6)
bahan("BG_Putih", "#f5f5f1", 0.5)
bahan("BG_Ubin", "#c8c2b6", 0.75, tekstur="ubin", ubin=1.6)
bahan("BG_Keramik", "#dcd5c8", 0.35, tekstur="keramik", ubin=1.2)
bahan("BG_Aspal", "#4b4d50", 0.92, tekstur="aspal", ubin=4.0)
bahan("BG_Rumput", "#7ba544", 0.95, tekstur="rumput", ubin=4.0)
bahan("BG_Tanah", "#a3835c", 0.95, tekstur="tanah", ubin=4.0)
bahan("BG_Paving", "#b3aea4", 0.85, tekstur="paving", ubin=1.2)
bahan("BG_Gelap", "#1f2326", 0.85)
bahan("BG_Rongga", "#4a453d", 0.9)
bahan("BG_Lampu", "#fff1cf", 0.4, pijar=1.6)
bahan("BG_Toren", "#e2711d", 0.45)
bahan("BG_Toren_Biru", "#2b6cb8", 0.45)
bahan("BG_Merah", "#c8202b", 0.5)
bahan("BG_Hijau", "#2f8a4b", 0.55)
bahan("BG_Biru", "#1f5fae", 0.5)
bahan("BG_Kuning", "#f2b632", 0.5)
bahan("BG_Daun", "#5f9440", 0.9)
bahan("BG_Daun_Dua", "#83b04e", 0.9)


# ------------------------------------------------------------------ denah
def persegi(x0, y0, x1, y1):
    return A([x0, y0], [x1, y0], [x1, y1], [x0, y1])


def geser_dalam(poly, d):
    """Geser semua sisi poligon ke dalam sejauh d (negatif = ke luar)."""
    p = np.asarray(poly, float)
    e = satuan(np.roll(p, -1, 0) - p)
    n = np.c_[-e[:, 1], e[:, 0]]  # normal ke dalam untuk poligon berlawanan jarum jam
    m = np.roll(n, 1, 0)
    k = n + m
    return p + k * (d / np.maximum(1e-6, (k * n).sum(1)))[:, None]


def rata(n, L, tepi=0.0):
    """Pusat n bagian sama lebar di sepanjang L."""
    return tepi + (L - 2 * tepi) * (np.arange(n) + 0.5) / n


# ------------------------------------------------------------------ fasad
class Muka:
    """Satu bidang fasad dari a ke b (searah denah). u ke kanan dilihat dari luar, v ke atas, n keluar."""

    def __init__(self, g, t, a, b, z=0.0):
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = b - a
        self.g, self.t, self.L = g, t, float(np.hypot(*d))
        self.o = np.array([a[0], a[1], z])
        self.U = np.array([d[0], d[1], 0]) / self.L
        self.N = np.array([d[1], -d[0], 0]) / self.L
        self.M = np.stack([self.U, [0, 0, 1], self.N], 1)

    def titik(self, u, v, n=0.0):
        return self.o + self.U * u + np.array([0, 0, 1.0]) * v + self.N * n

    def pasang(self, o, uv, n=0.0):
        """Salin satuan o (x kanan, y atas, z keluar) ke titik-titik (u, v)."""
        uv = np.asarray(uv, float).reshape(-1, 2)
        if len(uv):
            self.g.ulang(o, self.o + uv[:, :1] * self.U + uv[:, 1:] * [0, 0, 1] + self.N * n, self.M)
        return self

    def acak(self, pilihan, uv, benih=1, n=0.0):
        """pilihan = [(bobot, satuan)]: tiap titik mendapat satu satuan secara acak tetapi tetap."""
        uv = np.asarray(uv, float).reshape(-1, 2)
        b = np.array([p[0] for p in pilihan], float)
        k = np.random.default_rng(benih).choice(len(pilihan), len(uv), p=b / b.sum())
        for i, (_, o) in enumerate(pilihan):
            self.pasang(o, uv[k == i], n)
        return self

    def dinding(self, lubang, v0, v1, mat, d=0.14, mat_bibir=None, u0=0.0, u1=None, n=0.0, selalu=False):
        """Dinding dengan lubang persegi [(u0, u1, v0, v1)] beserta tebal kusennya. Tingkat sederhana: dinding polos."""
        u1 = self.L if u1 is None else u1
        lb = [l for l in lubang if l[1] > u0 and l[0] < u1 and l[3] > v0 and l[2] < v1] if self.t or selalu else []
        U = np.unique(np.round(np.clip([u0, u1, *[x for l in lb for x in l[:2]]], u0, u1), 4))
        V = np.unique(np.round(np.clip([v0, v1, *[x for l in lb for x in l[2:4]]], v0, v1), 4))
        cu, cv = (U[:-1] + U[1:]) / 2, (V[:-1] + V[1:]) / 2
        isi = np.ones((len(cu), len(cv)), bool)
        for a, b, c, e in lb:
            isi[np.ix_((cu > a) & (cu < b), (cv > c) & (cv < e))] = False
        uu, vv = np.meshgrid(U, V, indexing="ij")
        P = self.o + uu[..., None] * self.U + vv[..., None] * [0, 0, 1] + self.N * n
        i, j = np.nonzero(isi)
        k = len(V)
        self.g.tambah(P.reshape(-1, 3), np.stack([i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1], 1), mat)
        if lb and d:
            q = np.array(lb, float)
            c = np.stack([q[:, [0, 2]], q[:, [1, 2]], q[:, [1, 3]], q[:, [0, 3]]], 1).reshape(-1, 2)
            D = self.o + c[:, :1] * self.U + c[:, 1:] * [0, 0, 1] + self.N * n
            m = np.arange(len(lb))[:, None] * 4 + np.arange(4)
            r, h = np.roll(m, -1, 1), len(D)
            self.g.tambah(np.vstack([D, D - self.N * d]), np.stack([m, r, r + h, m + h], -1).reshape(-1, 4), mat_bibir or mat)
        return self

    def balok(self, u0, u1, v0, v1, n0, n1, mat, r=0.0):
        """Balok pada koordinat fasad."""
        return self.pasang(Geo().balok((0, 0, 0), (u1 - u0, v1 - v0, n1 - n0), mat, r), [(u0, v0)], n0)

    def tulis(self, teks, u, v, tinggi, mat, tebal=0.06, n=0.0, lebar_maks=None, tebal_huruf=0.0):
        self.g.gabung(Geo().tulisan(teks, (0, 0, 0), tinggi, mat, tebal, "xy", tebal_huruf, lebar_maks), self.M, self.titik(u, v, n))
        return self


def muka_semua(g, t, poly, z=0.0):
    """Muka untuk setiap sisi denah. persegi(): 0 depan (-Y), 1 kanan, 2 belakang, 3 kiri."""
    p = np.asarray(poly, float)
    return [Muka(g, t, a, b, z) for a, b in zip(p, np.roll(p, -1, 0))]


def fasad(m, t, v0, lantai, n, nk, w, h, ambang, mat, sat, tepi=0.6, d=0.14, benih=1, us=None, lewati=None):
    """Fasad berulang: n lantai, nk jendela w x h per lantai dengan ambang setinggi `ambang`. sat = satuan atau [(bobot, satuan)]."""
    us = rata(nk, m.L, tepi) if us is None else np.asarray(us, float)
    uv = [(u, v0 + lantai * i + ambang) for i in range(n) for j, u in enumerate(us) if not (lewati and lewati(i, j))]
    m.dinding([(u - w / 2, u + w / 2, v, v + h) for u, v in uv], v0, v0 + lantai * n, mat, d)
    m.acak(sat if isinstance(sat, list) else [(1, sat)], uv, benih)
    return uv


def tirai_kaca(m, t, v0, n, lantai, modul=1.5, spandrel=1.0, kaca=("BG_Kaca_A", "BG_Kaca_B", "BG_Kaca_C"), sp="BG_Kaca_Spandrel", rangka_="BG_Logam", tegak=0.06, datar=0.06, benih=1, u0=0.0, u1=None, miring=0.010):
    """Dinding tirai: panel kaca dan panel lantai per modul; tiap panel sedikit miring supaya pantulannya hidup."""
    u1 = m.L if u1 is None else u1
    k = 1 if t == SEDERHANA else max(1, round((u1 - u0) / (modul * pilih(t, 1, 2, 1))))
    U, b = np.linspace(u0, u1, k + 1), np.arange(n) * lantai + v0
    ns = 2 if spandrel else 1
    lo = np.stack([b, b + spandrel], 1).ravel() if spandrel else b
    hi = np.append(lo[1:], v0 + n * lantai)
    rng = np.random.default_rng(benih)
    i, j = (x.ravel() for x in np.meshgrid(np.arange(k), np.arange(ns * n), indexing="ij"))
    q = len(i)
    dn = rng.normal(size=(q, 4)) * (miring if t == DETAIL else 0)
    uu, vv = np.stack([U[i], U[i + 1], U[i + 1], U[i]], 1), np.stack([lo[j], lo[j], hi[j], hi[j]], 1)
    P = m.o + uu[..., None] * m.U + vv[..., None] * [0, 0, 1] + dn[..., None] * m.N
    mat = np.array(kaca, object)[rng.choice(len(kaca), q, p=np.array([0.62, 0.24, 0.14])[:len(kaca)] / np.array([0.62, 0.24, 0.14])[:len(kaca)].sum())]
    if spandrel:
        mat[j % 2 == 0] = sp
    m.g.tambah(P.reshape(-1, 3), np.arange(q * 4).reshape(-1, 4), mat)
    if t:
        H = n * lantai
        if tegak:
            m.pasang(Geo().balok((-tegak / 2, 0, 0), (tegak / 2, H, tegak * 1.7), rangka_), [(u, v0) for u in U])
        if datar:
            m.pasang(Geo().balok((0, -datar / 2, 0), (u1 - u0, datar / 2, datar), rangka_), [(u0, v) for v in lo])
    return m


def bingkai(g, x0, y0, x1, y1, k, z, dz, mat):
    """Bingkai persegi: muka depan dan sisi dalam."""
    O, I = A([x0, y0], [x1, y0], [x1, y1], [x0, y1]), A([x0 + k, y0 + k], [x1 - k, y0 + k], [x1 - k, y1 - k], [x0 + k, y1 - k])
    V = np.vstack([np.c_[O, np.full(4, z)], np.c_[I, np.full(4, z)], np.c_[I, np.full(4, z - dz)]])
    i = np.arange(4)
    j = (i + 1) % 4
    return g.tambah(V, np.vstack([np.stack([i, j, j + 4, i + 4], 1), np.stack([i + 4, j + 4, j + 8, i + 8], 1)]), mat)


def jendela(t, w, h, d=0.12, bagi=(2, 1), kusen="BG_Kusen", kaca="BG_Kaca", k=0.055, ambang=0.06, tirai=0.0, mat_ambang=None, atas=0.0, jeruji=None):
    """Satuan jendela: x -w/2..w/2, y 0..h, muka dinding di z = 0, kaca di z = -d. tirai = bagian atas yang tertutup tirai."""
    g, x0, x1 = Geo(), -w / 2, w / 2
    if t == SEDERHANA:
        return g.bidang((x0, 0, 0.05), (x1, 0, 0.05), (x1, h, 0.05), (x0, h, 0.05), kaca)
    ht = h * (1 - tirai)
    g.bidang((x0, 0, -d), (x1, 0, -d), (x1, ht, -d), (x0, ht, -d), kaca)
    if tirai:
        g.bidang((x0, ht, -d), (x1, ht, -d), (x1, h, -d), (x0, h, -d), "BG_Kaca_Tirai")
    if k:
        bingkai(g, x0, 0, x1, h, k, -d + 0.05, 0.05, kusen)
        if t == DETAIL:
            nx, ny = bagi
            for i in range(1, nx):
                x = x0 + w * i / nx
                g.balok((x - k * 0.42, k, -d), (x + k * 0.42, h - k, -d + 0.042), kusen)
            for i in range(1, ny):
                y = h * i / ny if not atas else h - atas
                g.balok((x0 + k, y - k * 0.42, -d), (x1 - k, y + k * 0.42, -d + 0.046), kusen)
    if ambang and t == DETAIL:
        g.balok((x0 - 0.05, -0.07, -d), (x1 + 0.05, 0.0, ambang), mat_ambang or kusen)
    if jeruji and t == DETAIL:
        for x in np.arange(x0 + 0.11, x1 - 0.05, 0.11):
            g.balok((x - 0.006, 0.02, -0.035), (x + 0.006, h - 0.02, -0.023), jeruji)
        for y in (h * 0.3, h * 0.7):
            g.balok((x0, y - 0.008, -0.036), (x1, y + 0.008, -0.022), jeruji)
    return g


def pintu(t, w, h, d=0.14, daun=1, mat="BG_Kayu", kusen="BG_Kusen", kaca=None, gagang="BG_Logam", panel=3):
    """Pintu kayu/kaca pada bukaan. kaca = material bila berpanel kaca."""
    g, x0, x1, k = Geo(), -w / 2, w / 2, 0.06
    if t == SEDERHANA:
        return g.bidang((x0, 0, 0.05), (x1, 0, 0.05), (x1, h, 0.05), (x0, h, 0.05), kaca or mat)
    bingkai(g, x0, -k, x1, h, k, -d + 0.07, 0.07, kusen)
    lw = (w - 2 * k) / daun
    for i in range(daun):
        a, b = x0 + k + lw * i, x0 + k + lw * (i + 1)
        g.balok((a + 0.004, 0.006, -d - 0.02), (b - 0.004, h - k - 0.004, -d + 0.02), mat)
        if kaca:
            g.bidang((a + 0.09, 0.2, -d + 0.022), (b - 0.09, 0.2, -d + 0.022), (b - 0.09, h - k - 0.1, -d + 0.022), (a + 0.09, h - k - 0.1, -d + 0.022), kaca)
        elif t == DETAIL:
            H = (h - k - 0.14) / panel
            for j in range(panel):
                bingkai(g, a + 0.10, 0.10 + H * j, b - 0.10, 0.04 + H * (j + 1), 0.035, -d + 0.030, 0.014, mat)
        x = b - 0.07 if i == 0 else a + 0.07
        g.balok((x - 0.012, 0.95, -d + 0.02), (x + 0.012, 1.13, -d + 0.055), gagang)
    return g


def rolling(t, w, h, d=0.10, mat="BG_Logam", kotak="BG_Logam_Gelap", buka=0.0, gelap=True):
    """Pintu gulung bersirip; buka = bagian yang tergulung (0..1)."""
    g, x0, x1 = Geo(), -w / 2, w / 2
    y0 = h * buka
    if t == SEDERHANA:
        return g.bidang((x0, y0, 0.05), (x1, y0, 0.05), (x1, h, 0.05), (x0, h, 0.05), mat)
    n = max(2, int((h - 0.25 - y0) / pilih(t, 1, 0.22, 0.085)))
    y = np.linspace(y0, h - 0.25, n + 1)
    p = []
    for a, b in zip(y[:-1], y[1:]):
        m = (b - a)
        p += [(a, -d), (a + m * 0.25, -d + 0.016), (a + m * 0.75, -d + 0.016)]
    p.append((y[-1], -d))
    g.kisi(np.array([[(x, a, b) for a, b in p] for x in (x0, x1)]), mat)
    g.balok((x0, h - 0.27, -d - 0.02), (x1, h, -0.01), kotak)
    if buka > 0.05 and gelap:
        g.bidang((x0, 0, -d - 0.5), (x1, 0, -d - 0.5), (x1, y0, -d - 0.5), (x0, y0, -d - 0.5), "BG_Gelap")
    return g


# ------------------------------------------------------------------ dak, parapet, pagar
def dak(g, poly, z0, z1, mat, mat_atas=None):
    g.lempeng(poly, z0, z1, mat_atas or mat, mat_sisi=mat)
    return g


def parapet(g, poly, z, h, mat, tebal=0.15, topi=0.05, mat_topi=None, t=DETAIL):
    """Dinding tepi atap keliling denah, dengan penutup atas menjorok."""
    p, q = np.asarray(poly, float), geser_dalam(poly, tebal)
    def gelang(a, za, b, zb, m):
        k, i = len(a), np.arange(len(a))
        j = (i + 1) % k
        g.tambah(np.vstack([np.c_[a, np.full(k, za)], np.c_[b, np.full(k, zb)]]), np.stack([i, j, j + k, i + k], 1), m)
    gelang(p, z, p, z + h, mat)
    gelang(q, z + h, q, z, mat)
    if t == SEDERHANA or not topi:
        gelang(p, z + h, q, z + h, mat)
        return g
    a, b, m = geser_dalam(poly, -topi), geser_dalam(poly, tebal + topi), mat_topi or mat
    gelang(a, z + h - 0.002, a, z + h + 0.07, m)
    gelang(a, z + h + 0.07, b, z + h + 0.07, m)
    gelang(b, z + h + 0.07, b, z + h - 0.002, m)
    gelang(b, z + h - 0.002, a, z + h - 0.002, m)
    return g


def pagar(g, t, titik, h=1.0, gaya="besi", mat="BG_Kusen_Gelap", jarak=0.12, r=0.018, kaca="BG_Kaca_Bening"):
    """Railing mengikuti titik-titik 3D (tepi bawah)."""
    p = np.asarray(titik, float)
    for a, b in zip(p[:-1], p[1:]):
        L = np.linalg.norm(b - a)
        g.batang(a + [0, 0, h], b + [0, 0, h], r * 2.6, r * 2.2, mat, 0)
        if gaya == "kaca":
            g.tambah([a + [0, 0, 0.06], b + [0, 0, 0.06], b + [0, 0, h - 0.04], a + [0, 0, h - 0.04]], [(0, 1, 2, 3)], kaca if t == DETAIL else "BG_Kaca_Tirai")
            if t < DETAIL:
                g.tambah([a + [0, 0, 0.06], b + [0, 0, 0.06], b + [0, 0, h - 0.04], a + [0, 0, h - 0.04]], [(3, 2, 1, 0)], "BG_Kaca_Tirai")
            js = 1.2
        else:
            g.batang(a + [0, 0, 0.09], b + [0, 0, 0.09], r * 1.6, r * 1.6, mat)
            js = pilih(t, 1.2, max(0.38, jarak * 3.0), jarak)
        n = max(1, int(round(L / js)))
        f = np.linspace(0, 1, n + 1)
        s = r * (1.0 if gaya != "kaca" else 1.8)
        q = Geo().balok((-s / 2, -s / 2, 0.0), (s / 2, s / 2, h), mat)
        g.ulang(q, a + (b - a) * f[:, None])
    return g


def tangga(g, a, arah, lebar, n, mat, tanjak=0.175, injak=0.28, mat_injak=None):
    """Tangga lurus: a = tengah tepi bawah, arah = vektor xy naik."""
    d = satuan(np.array([*arah, 0.0]))
    s = np.array([d[1], -d[0], 0])  # (s, d, z) tangan kanan, supaya muka balok tidak terbalik
    for i in range(n):
        c = np.asarray(a, float) + d * (injak * (i + (n - i) / 2)) + [0, 0, tanjak * (i + 0.5)]
        g.kotak(c, (lebar, injak * (n - i), tanjak), mat, R=np.stack([s, d, [0, 0, 1]], 1) * [1, 1, 1])
    return np.asarray(a, float) + d * injak * n + [0, 0, tanjak * n]


# ------------------------------------------------------------------ atap
def atap_bidang(g, t, P, mat=("BG_Genteng", "BG_Genteng_B", "BG_Genteng_C"), baris=0.27, lebar=0.24, rinci=True, bawah="BG_Kusen", tebal=0.05, benih=3):
    """Satu bidang atap datar miring. Sederhana: polos. Semi: pita undak maket. Detail: tekstur PBR + normal map & lis gelombang teritisan."""
    P = np.asarray(P, float)
    m1 = mat if isinstance(mat, str) else mat[0]
    n = satuan(np.cross(P[1] - P[0], P[-1] - P[0]))
    D, k = P - n * tebal, len(P)
    g.tambah(D, [tuple(range(k))[::-1]], bawah)
    i = np.arange(k)
    j = (i + 1) % k
    g.tambah(np.vstack([P, D]), np.stack([i, i + k, j + k, j], 1), bawah)
    if t == SEDERHANA:
        g.tambah(P, [tuple(range(k))], m1)
        return
    e1 = satuan(P[1] - P[0])
    e2 = np.cross(n, e1)
    q = np.c_[(P - P[0]) @ e1, (P - P[0]) @ e2]
    H = float(q[:, 1].max())
    if H < 1e-4:
        return

    def rentang(y):
        y = np.clip(np.asarray(y, float), 1e-6, H - 1e-6)
        lo, hi = np.full(len(y), np.inf), np.full(len(y), -np.inf)
        for a, b in zip(q, np.roll(q, -1, 0)):
            if abs(a[1] - b[1]) < 1e-9:
                continue
            f = (y - a[1]) / (b[1] - a[1])
            ok = (f >= -1e-9) & (f <= 1 + 1e-9)
            u = a[0] + (b[0] - a[0]) * f
            lo, hi = np.where(ok, np.minimum(lo, u), lo), np.where(ok, np.maximum(hi, u), hi)
        return lo, hi

    if t == SEMI:
        c = max(0.65, baris * 2.4)
        nc = max(1, int(round(H / c)))
        v = np.linspace(0, H, nc + 1)
        lo, hi = rentang(v)
        naik = 0.045
        for r in range(nc):
            a0, b0, a1, b1 = lo[r], hi[r], lo[r + 1], hi[r + 1]
            if b0 <= a0 + 1e-5 and b1 <= a1 + 1e-5:
                continue
            pt = lambda u, vv, zz: P[0] + u * e1 + vv * e2 + zz * n
            g.tambah([pt(a0, v[r], 0.0), pt(b0, v[r], 0.0), pt(b0, v[r], naik), pt(a0, v[r], naik)], [(0, 1, 2, 3)], m1)
            g.tambah([pt(a0, v[r], naik), pt(b0, v[r], naik), pt(b1, v[r + 1], 0.003), pt(a1, v[r + 1], 0.003)], [(0, 1, 2, 3)], m1)
        return

    # DETAIL: bidang seragam m1 ber-UV sejajar teritisan (normal map genteng/seng) + lis gelombang 3D di tepi bawah
    ubin = MAT[m1].get("ubin", 0.96)
    tek = MAT[m1].get("tekstur")
    is_genteng = rinci and tek in ("genteng", "genteng_kecil", "genteng_tua")
    v_start = 0.0
    if is_genteng:
        kecil_t = tek in ("genteng_kecil", "genteng_tua")
        lebar_e = 0.24 if kecil_t else lebar
        v1_e = 0.288 if kecil_t else 0.24
        v1 = min(v1_e, H)
        lo_e, hi_e = rentang([0.0, v1])
        u0_e, u1_e = float(lo_e[0]), float(hi_e[0])
        k0, k1 = int(math.floor(u0_e / lebar_e)), int(math.ceil(u1_e / lebar_e))
        fz, pr = np.array([0.0, 0.25, 0.5, 0.75]), np.array([0.0, 0.011, 0.022, 0.011] if kecil_t else [0.0, 0.015, 0.030, 0.015])
        us = np.append(((np.arange(k0, k1)[:, None] + fz) * lebar_e).ravel(), k1 * lebar_e)
        pz = np.append(np.tile(pr, k1 - k0), 0.0)
        ue0 = np.clip(us, lo_e[0], hi_e[0])
        ue1 = np.clip(us, lo_e[1], hi_e[1])
        p_bot = P[0] + ue0[:, None] * e1 + 0.0 * e2 + 0.0 * n
        p_lip = P[0] + ue0[:, None] * e1 + 0.0 * e2 + pz[:, None] * n
        p_top = P[0] + ue1[:, None] * e1 + v1 * e2 + (pz * 0.15 + 0.003)[:, None] * n
        K = len(us)
        V = np.concatenate([p_bot, p_lip, p_top], 0)
        s = np.arange(K - 1)
        F_lip = np.stack([s, s + 1, s + 1 + K, s + K], 1)
        F_top = np.stack([s + K, s + 1 + K, s + 1 + 2 * K, s + 2 * K], 1)
        uv_lip = np.stack([np.c_[ue0[s] / ubin, np.zeros(K - 1)], np.c_[ue0[s + 1] / ubin, np.zeros(K - 1)], np.c_[ue0[s + 1] / ubin, np.full(K - 1, 0.03 / ubin)], np.c_[ue0[s] / ubin, np.full(K - 1, 0.03 / ubin)]], 1).reshape(-1, 2)
        uv_top = np.stack([np.c_[ue0[s] / ubin, np.zeros(K - 1)], np.c_[ue0[s + 1] / ubin, np.zeros(K - 1)], np.c_[ue1[s + 1] / ubin, np.full(K - 1, v1 / ubin)], np.c_[ue1[s] / ubin, np.full(K - 1, v1 / ubin)]], 1).reshape(-1, 2)
        M_e = np.full(K - 1, m1, object)
        a_l = np.linalg.norm(np.cross(V[F_lip[:, 2]] - V[F_lip[:, 0]], V[F_lip[:, 3]] - V[F_lip[:, 1]]), axis=1) > 1e-7
        a_t = np.linalg.norm(np.cross(V[F_top[:, 2]] - V[F_top[:, 0]], V[F_top[:, 3]] - V[F_top[:, 1]]), axis=1) > 1e-7
        if a_l.any():
            g.tambah(V, F_lip[a_l], M_e[a_l], uv=uv_lip.reshape(-1, 4, 2)[a_l].reshape(-1, 2))
        if a_t.any():
            g.tambah(V, F_top[a_t], M_e[a_t], uv=uv_top.reshape(-1, 4, 2)[a_t].reshape(-1, 2))
        v_start = v1

    if v_start >= H - 1e-5:
        return
    lo_m, hi_m = rentang([v_start, H])
    lo0, hi0, lo1, hi1 = float(lo_m[0]), float(hi_m[0]), float(lo_m[1]), float(hi_m[1])
    if hi0 <= lo0 + 1e-5 and hi1 <= lo1 + 1e-5:
        return
    p0 = P[0] + lo0 * e1 + v_start * e2
    p1 = P[0] + hi0 * e1 + v_start * e2
    if abs(hi1 - lo1) < 1e-4:
        um = 0.5 * (lo1 + hi1)
        p2 = P[0] + um * e1 + H * e2
        g.tambah([p0, p1, p2], [(0, 1, 2)], m1, uv=[(lo0 / ubin, v_start / ubin), (hi0 / ubin, v_start / ubin), (um / ubin, H / ubin)])
    else:
        p2 = P[0] + hi1 * e1 + H * e2
        p3 = P[0] + lo1 * e1 + H * e2
        g.tambah([p0, p1, p2, p3], [(0, 1, 2, 3)], m1, uv=[(lo0 / ubin, v_start / ubin), (hi0 / ubin, v_start / ubin), (hi1 / ubin, H / ubin), (lo1 / ubin, H / ubin)])


def bubungan(g, t, a, b, r=0.12, mat="BG_Bubungan"):
    """Genteng bubung sepanjang nok atau jurai."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    if t == SEDERHANA:
        return
    X = rangka(b - a)
    m = pilih(t, 0, 5, 6)
    w = np.linspace(-0.12 * math.pi, 1.12 * math.pi, m)
    lk = lambda q, s: np.stack([np.cos(w) * q, np.sin(w) * q * 0.9, np.full(m, s)], 1)
    n = 1 if t == SEMI else max(1, int(round(L / 0.65)))
    l = L / n
    q = Geo().kisi(np.array([lk(r, -0.02), lk(r * (1.0 if n == 1 else 0.86), l + 0.01)]), mat, balik=True)
    q.tambah(lk(r, -0.02), [tuple(range(m))[::-1]], mat)
    up = X[1] if X[1][2] > 0 else -X[1]
    R = np.stack([np.cross(up, X[2]), up, X[2]], 1)
    g.ulang(q, a + (b - a) * (np.arange(n) / n)[:, None], R)


def limas(g, t, x0, y0, x1, y1, z, miring=35, teritis=0.8, mat=("BG_Genteng", "BG_Genteng_B", "BG_Genteng_C"), bub="BG_Bubungan", **k):
    """Atap limas (perisai). Mengembalikan tinggi nok."""
    X0, X1, Y0, Y1 = x0 - teritis, x1 + teritis, y0 - teritis, y1 + teritis
    s = math.tan(math.radians(miring))
    zt = z - teritis * s
    w, d = X1 - X0, Y1 - Y0
    h = min(w, d) / 2
    zr = zt + h * s
    a, b = ((X0 + h, (Y0 + Y1) / 2), (X1 - h, (Y0 + Y1) / 2)) if w >= d else (((X0 + X1) / 2, Y0 + h), ((X0 + X1) / 2, Y1 - h))
    a, b = np.array([*a, zr]), np.array([*b, zr])
    sama = np.linalg.norm(b - a) < 1e-3
    p = [np.array([X0, Y0, zt]), np.array([X1, Y0, zt]), np.array([X1, Y1, zt]), np.array([X0, Y1, zt])]
    if w >= d:
        B = [[p[0], p[1]] + ([a] if sama else [b, a]), [p[1], p[2], b], [p[2], p[3]] + ([a] if sama else [a, b]), [p[3], p[0], a]]
        J = [(p[0], a), (p[1], b), (p[2], b), (p[3], a)]
    else:
        B = [[p[0], p[1], a], [p[1], p[2], b, a], [p[2], p[3], b], [p[3], p[0], a, b]]
        J = [(p[0], a), (p[1], a), (p[2], b), (p[3], b)]
    for i, q in enumerate(B):
        atap_bidang(g, t, q, mat, benih=3 + i, **k)
    if not isinstance(mat, str):
        for u, v in J:
            bubungan(g, t, u + [0, 0, 0.02], v + [0, 0, 0.02], 0.11, bub)
        if not sama:
            bubungan(g, t, a + [0, 0, 0.02], b + [0, 0, 0.02], 0.13, bub)
    return zr


def pelana(g, t, x0, y0, x1, y1, z, miring=35, teritis=0.8, samping=0.4, mat=("BG_Genteng", "BG_Genteng_B", "BG_Genteng_C"), gevel=None, arah="x", bub="BG_Bubungan", **k):
    """Atap pelana dengan nok sejajar `arah`. gevel = material dinding segitiga. Mengembalikan tinggi nok."""
    o = Geo()
    if arah == "y":  # bangun dengan nok sejajar x lalu putar 90 derajat
        X0, X1, Y0, Y1 = y0, y1, -x1, -x0
    else:
        X0, X1, Y0, Y1 = x0, x1, y0, y1
    s, ym = math.tan(math.radians(miring)), (Y0 + Y1) / 2
    zr, zt = z + (Y1 - Y0) / 2 * s, z - teritis * s
    a0, a1, b0, b1 = X0 - samping, X1 + samping, Y0 - teritis, Y1 + teritis
    atap_bidang(o, t, [(a0, b0, zt), (a1, b0, zt), (a1, ym, zr), (a0, ym, zr)], mat, benih=3, **k)
    atap_bidang(o, t, [(a1, b1, zt), (a0, b1, zt), (a0, ym, zr), (a1, ym, zr)], mat, benih=4, **k)
    if not isinstance(mat, str):
        bubungan(o, t, (a0, ym, zr + 0.02), (a1, ym, zr + 0.02), 0.13, bub)
    if gevel:
        o.tambah([(X0, Y1, z), (X0, Y0, z), (X0, ym, zr - 0.04)], [(0, 1, 2)], gevel).tambah([(X1, Y0, z), (X1, Y1, z), (X1, ym, zr - 0.04)], [(0, 1, 2)], gevel)
    g.gabung(o, putar(0, 0, 90) if arah == "y" else None)
    return zr


# ------------------------------------------------------------------ perlengkapan
def ac_luar(t, s=1.0):
    """Unit luar AC: x lebar, y atas, z keluar; menempel di z = 0."""
    g = Geo()
    if t == SEDERHANA:
        return g.balok((-0.4 * s, 0, 0.05), (0.4 * s, 0.55 * s, 0.35 * s), "BG_Putih")
    g.balok((-0.4 * s, 0, 0.06), (0.4 * s, 0.55 * s, 0.34 * s), "BG_Putih")
    a = np.linspace(0, TAU, pilih(t, 0, 8, 12), endpoint=False)
    c, r = np.array([-0.08 * s, 0.275 * s]), 0.215 * s
    g.lempeng(np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)], 0.34 * s, 0.348 * s, "BG_Gelap")
    if t == DETAIL:
        for dy in (-0.11, 0.0, 0.11):
            hw = math.sqrt(max(0.0, r * r - (dy * s) ** 2))
            g.balok((c[0] - hw, c[1] + dy * s - 0.012 * s, 0.349 * s), (c[0] + hw, c[1] + dy * s + 0.012 * s, 0.355 * s), "BG_Putih")
        g.balok((-0.34 * s, -0.05, 0.0), (-0.30 * s, 0.0, 0.33 * s), "BG_Logam_Gelap").balok((0.30 * s, -0.05, 0.0), (0.34 * s, 0.0, 0.33 * s), "BG_Logam_Gelap")
    return g


def toren(g, t, c, r=0.55, h=1.35, mat="BG_Toren", kaki=0.0):
    """Tangki air plastik beralur, opsional di atas menara kaki."""
    x, y, z = c
    n = pilih(t, 8, 14, 24)
    if kaki:
        for sx in (-1, 1):
            for sy in (-1, 1):
                g.balok((x + sx * r * 0.8 - 0.04, y + sy * r * 0.8 - 0.04, z), (x + sx * r * 0.8 + 0.04, y + sy * r * 0.8 + 0.04, z + kaki), "BG_Logam_Gelap")
        g.balok((x - r, y - r, z + kaki - 0.05), (x + r, y + r, z + kaki), "BG_Logam_Gelap")
    z += kaki
    p = [(0, 0), (r, 0)]
    if t:
        k = pilih(t, 0, 3, 5)
        for i in range(k):
            a, b = h * 0.86 * i / k, h * 0.86 * (i + 1) / k
            p += [(r, a + 0.02), (r, b - 0.06), (r - 0.025, b - 0.04), (r - 0.025, b)]
    p += [(r, h * 0.86), (r * 0.62, h * 0.96), (r * 0.3, h * 0.97), (r * 0.3, h), (0, h)]
    g.bubut(p, mat, n, (x, y, z))


def kotak_atap(g, t, c, s, mat="BG_Logam", bilah=True):
    """Mesin pendingin/generator di atap dengan kisi-kisi."""
    x, y, z = c
    g.balok((x - s[0] / 2, y - s[1] / 2, z + 0.12), (x + s[0] / 2, y + s[1] / 2, z + s[2]), mat, 0.03 if t == DETAIL else 0)
    if t:
        for sx in (-1, 1):
            g.balok((x + sx * s[0] * 0.38 - 0.05, y - s[1] / 2, z), (x + sx * s[0] * 0.38 + 0.05, y + s[1] / 2, z + 0.12), "BG_Logam_Gelap")
        r = min(s[0], s[1]) * 0.36
        k = max(1, int(s[0] / (2.4 * r)))
        for u in rata(k, s[0]):
            q = (x - s[0] / 2 + u, y, z + s[2])
            g.bubut([(r, 0), (r, 0.10), (r * 0.9, 0.12), (r * 0.88, 0.04), (0, 0.04)], "BG_Logam_Gelap", pilih(t, 8, 12, 24), q)
            if t == DETAIL:
                for a in range(4):
                    g.kotak((q[0], q[1], q[2] + 0.07), (r * 1.7, r * 0.22, 0.02), mat, R=(12, 0, a * 45))
        if bilah and t == DETAIL:
            for h in np.arange(0.25, s[2] - 0.1, 0.09):
                g.balok((x - s[0] * 0.42, y - s[1] / 2 - 0.012, z + h), (x + s[0] * 0.42, y - s[1] / 2, z + h + 0.035), "BG_Logam_Gelap")


def papan_nama(m, t, teks, u, v, w, h, dasar="BG_Biru", huruf="BG_Putih", n=0.02, tebal=0.18, tinggi_huruf=None, lampu=True):
    """Papan toko di fasad: kotak lampu dengan huruf timbul."""
    m.balok(u - w / 2, u + w / 2, v, v + h, n, n + tebal, dasar, 0.02 if t == DETAIL else 0)
    if t:
        m.tulis(teks, u, v + h / 2, tinggi_huruf or h * 0.5, huruf, 0.03 if t == DETAIL else 0.015, n + tebal, w * 0.88)


def semak(g, t, c, r=0.4, mat="BG_Daun", benih=1):
    """Semak bulat bergelombang."""
    q = Geo().bola((0, 0, 0), 1, mat, pilih(t, 7, 10, 18), pilih(t, 4, 6, 10), -35, 90).rakit()
    v = q.V[0]
    f = np.random.default_rng(benih).normal(size=(4, 3)) * 3.2
    q.V[0] = v * (1 + 0.10 * np.sin(v @ f.T).sum(1, keepdims=True) * 0.6)
    g.gabung(q, geser=(c[0], c[1], c[2] + r * 0.45), skala=(r, r, r * 0.85) if np.isscalar(r) else r)


def bendera(induk, t, c, h=8.0, lebar=1.5):
    """Tiang bendera Merah Putih; kain pada simpul sendiri agar bisa berkibar."""
    g = Geo()
    g.kotak((0, 0, 0.12), (0.9, 0.9, 0.24), "BG_Beton", 0.02 if t else 0).silinder((0, 0, 0.24), (0, 0, h), 0.045, "BG_Putih", pilih(t, 6, 10, 16), 0.03).bola((0, 0, h), 0.07, "BG_Kuning", 10, 6)
    objek("Tiang_Bendera", g, induk, c)
    n, m = pilih(t, 4, 10, 20), pilih(t, 2, 4, 8)
    x = np.linspace(0, lebar, n + 1)
    k = Geo()
    for z0, mat in ((-lebar / 3, "BG_Merah"), (-lebar * 2 / 3, "BG_Putih")):
        z = np.linspace(0, lebar / 3, m + 1)
        P = np.array([[(a, 0.10 * a * math.sin(a * 4.2 + b * 0.6), z0 + b - 0.05 * a) for b in z] for a in x])
        k.kisi(P, mat, balik=True).kisi(P - [0, 0.004, 0], mat)
    objek("Bendera", k, induk, (c[0] + 0.045, c[1], c[2] + h - 0.12), berkibar=1)


def tapak(g, t, poly, z=0.12, mat="BG_Ubin", mat_sisi="BG_Beton", z0=0.0):
    """Lantai dasar/plesteran sekeliling bangunan."""
    g.lempeng(poly, z0, z, mat, mat_sisi=mat_sisi)


def akar_bangunan(nama, **k):
    return simpul(nama, muka="-Y", jenis="bangunan", **k)
