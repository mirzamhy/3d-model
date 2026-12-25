"""roda_dua.py: bagian motor, sepeda, dan becak: cangkang mulus, tameng, spatbor, ban bundar, setang."""
import math

import numpy as np

from kendaraan import *

bahan("KT_Jok_Hitam", "#1b1c1e", 0.78)
bahan("KT_Mesin", "#85898d", 0.42, 0.75)
bahan("KT_Knalpot", "#b4b8bb", 0.25, 0.95)
bahan("KT_Knalpot_Hitam", "#232527", 0.45, 0.5)
bahan("KT_Lensa_Motor", "#dfe8ee", 0.06)
bahan("KT_Rantai", "#4c4f52", 0.5, 0.8)
bahan("KT_Lampu_Dalam", "#b9c4cb", 0.2, 0.35)
bahan("KT_Mika", "#dfe9ef", 0.03, alpha=0.22)
bahan("KT_Kulit_Coklat", "#7a4a28", 0.7)


def luar(g, P, mat, tutup_v=True, uv=None):
    """Kisi tertutup dengan bidang selalu menghadap keluar dari pusat penampangnya."""
    P = np.asarray(P, float)
    c = P.mean(1, keepdims=True)
    n = np.cross(P[1:, :-1] - P[:-1, :-1], P[:-1, 1:] - P[:-1, :-1])
    return g.kisi(P, mat, tutup_v=tutup_v, balik=bool((n * (P[:-1, :-1] - c[:-1])).sum() < 0), uv=uv)


def tutupan(g, loop, arah, mat):
    """Bidang penutup yang menghadap `arah`."""
    loop = np.asarray(loop, float)
    n = np.cross(loop, np.roll(loop, -1, 0)).sum(0)
    i = tuple(range(len(loop)))
    return g.tambah(loop, [i if n @ np.asarray(arah, float) > 0 else i[::-1]], mat)


def cangkang(g, st, mat, t, seg=None, n=None, pangkat=(2.5, 2.3), miring=True, tutup=True, x=0.0):
    """Badan mulus dari penampang berurutan: st = [(y, z, setengah lebar, tinggi atas, tinggi bawah[, geser x])]."""
    st = np.array([list(s) + [0.0] * (6 - len(s)) for s in st], float)
    q = kurva(st, seg or pilih(t, 2, 4, 8))
    a = np.linspace(0, TAU, n or pilih(t, 8, 16, 30), endpoint=False) + (math.pi / 8 if t == SEDERHANA and not n else 0)
    cx, sz = (np.sign(f(a)) * np.abs(f(a)) ** (2 / k) for f, k in ((np.cos, pangkat[0]), (np.sin, pangkat[1])))
    d = satuan(np.gradient(q[:, :2], axis=0))
    s = np.where(d[:, 0] >= 0, 1, -1)
    up = np.c_[-d[:, 1] * s, d[:, 0] * s] if miring else np.tile([0.0, 1.0], (len(q), 1))
    h = np.where(sz > 0, q[:, 3:4], q[:, 4:5]) * sz
    P = np.stack([x + q[:, 5:6] + np.maximum(q[:, 2:3], 1e-3) * cx, q[:, :1] + up[:, :1] * h, q[:, 1:2] + up[:, 1:] * h], -1)
    if callable(mat):  # warna per jalur sudut: mat(derajat) -> nama; 0 = sisi kanan, 90 = atas
        m = np.degrees(a + (a[1] - a[0]) / 2)
        kolom = [mat(((x_ + 180) % 360) - 180) for x_ in m]
        luar(g, P, np.tile(np.array(kolom, object), len(P) - 1))
        mat = kolom[0]
    else:
        luar(g, P, mat)
    if tutup:
        tutupan(g, P[0], P[0].mean(0) - P[1].mean(0), mat)
        tutupan(g, P[-1], P[-1].mean(0) - P[-2].mean(0), mat)
    return P


def tameng(g, baris, mat, t, tebal=0.006, mat_dalam=None, ruas=None, pangkat=2.0):
    """Pelat lengkung menghadap +Y: baris = [(z, y, setengah lebar, mundur di tepi)] dari bawah ke atas."""
    q = kurva(np.array(baris, float), pilih(t, 2, 4, 7))
    s = np.linspace(-1, 1, ruas or pilih(t, 5, 11, 21))
    P = np.stack([q[:, 2:3] * s, q[:, 1:2] - q[:, 3:4] * np.abs(s) ** pangkat, np.repeat(q[:, :1], len(s), 1)], -1)
    n = satuan(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    n = np.where((n[..., 1:2] < 0), -n, n)
    D = P - n * tebal
    a = np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0]) @ n[0, 0] > 0
    g.kisi(P, mat, balik=not a).kisi(D, mat_dalam or mat, balik=bool(a))
    tepi = lambda X: np.vstack([X[0], X[1:, -1], X[-1, ::-1][1:], X[::-1, 0][1:-1]])
    A0, B0 = tepi(P), tepi(D)
    g.kisi(np.stack([A0, B0], 1), mat, tutup_u=True, balik=bool(a))
    return P


def spatbor_motor(g, c, R, a0, a1, w, mat, t, turun=0.045, tebal=0.004, ujung=0.45):
    """Spatbor mengelilingi roda. Sudut derajat dari depan (+Y) ke atas."""
    a = np.radians(np.linspace(a0, a1, pilih(t, 6, 14, 28)))
    pr = np.array([(-1, -turun), (-0.99, -turun * 0.5), (-0.82, -turun * 0.14), (-0.45, 0), (0, 0.003), (0.45, 0), (0.82, -turun * 0.14), (0.99, -turun * 0.5), (1, -turun)]) if t else np.array([(-1, -turun), (-0.6, 0), (0.6, 0), (1, -turun)])
    f = 1 - ujung * np.abs(np.linspace(-1, 1, len(a))) ** 5
    def lap(o):
        r = R + pr[:, 1] - o
        return np.stack([f[:, None] * w * pr[:, 0] * (1 - o / w * 0.9), c[0] + np.cos(a)[:, None] * r, c[1] + np.sin(a)[:, None] * r], -1)
    L, D = lap(0), lap(tebal)
    maju, a0, a1 = a1 > a0, 0, (0 if a1 > a0 else 1) * 2 - 1  # arah putar dibalik: muka luar menghadap keluar
    g.kisi(L, mat, balik=not maju).kisi(D, mat, balik=maju)
    for i in (0, -1):
        g.kisi(np.stack([L[i], D[i]]), mat, balik=(i == 0) ^ (a1 > a0))
    for j in (0, -1):
        g.kisi(np.stack([L[:, j], D[:, j]], 1), mat, balik=(j == -1) ^ (a1 > a0))


def ban_bundar(g, r, rv, lebar, t, n=None, mat="KT_Ban", alur=True):
    """Ban berpenampang lonjong (motor/sepeda), poros X."""
    n = n or pilih(t, 16, 28, 56)
    rm, h, w = (r + rv) / 2, (r - rv) / 2, lebar / 2
    f = np.radians(np.linspace(-148, 148, pilih(t, 6, 10, 16)))
    p = [(rm + h * math.cos(x), w * math.sin(x)) for x in f]
    p = [(q, -v) for q, v in p][::-1]
    if t == SEDERHANA:
        p = [(rv, -w * 0.7), (rm, -w), (r, -w * 0.42), (r, w * 0.42), (rm, w), (rv, w * 0.7)]
    elif t == SEMI:
        p = [(q if abs(v) > w * 0.35 else r, v) for q, v in p]
    p[len(p) // 2 - 1:len(p) // 2 + 1] = [(r, p[len(p) // 2 - 1][1]), (r, p[len(p) // 2][1])]
    if t == DETAIL and alur and lebar > 0.05:
        g.bubut(p, "KT_Ban_Tapak", n, sumbu=(1, 0, 0), uv="putar", ulang_u=6.0)
    else:
        g.bubut(p, mat, n, sumbu=(1, 0, 0))


def roda_motor(t, r, lebar, rv, gaya="palang", jari=5, mat="KT_Velg_Gelap", cakram=0.12, tromol=False, xc=0.055):
    """Roda motor/sepeda di pusat, poros X. gaya: palang (tuang), ganda (Y), jari (kawat)."""
    g, X = Geo(), (1, 0, 0)
    ban_bundar(g, r, rv, lebar, t)
    n, wr = pilih(t, 16, 28, 56), lebar * 0.34
    th = 0.016 if gaya != "jari" else 0.010
    g.bubut([(rv + 0.010, -wr), (rv + 0.010, wr), (rv - 0.002, wr * 1.08), (rv - th, wr * 0.55), (rv - th, -wr * 0.55), (rv - 0.002, -wr * 1.08), (rv + 0.010, -wr)], mat, n, sumbu=X)
    if gaya == "jari":
        k = pilih(t, 10, 20, 36)
        rh = 0.05 if lebar > 0.05 else 0.024
        q = []
        for i in range(k):
            s, d = (1 if i % 2 else -1), (1 if i % 4 < 2 else -1) * (0.36 if t else 0)
            b, c = i * TAU / k, i * TAU / k + d
            q.append(((s * wr * 1.0 if lebar > 0.05 else s * 0.028, rh * math.sin(c), rh * math.cos(c)), (s * wr * 0.15, (rv - th) * math.sin(b), (rv - th) * math.cos(b))))
        for a, b in q:
            g.silinder(a, b, 0.0024 if t == SEDERHANA else 0.0016 if lebar > 0.05 else 0.0012, "KT_Krom", pilih(t, 3, 3, 5), tutup=False)
        g.silinder((-0.035, 0, 0), (0.035, 0, 0), rh * 0.62, "KT_Baja", pilih(t, 8, 12, 20))
        for s in (1, -1):
            g.silinder((s * 0.024 if lebar < 0.05 else s * wr * 0.8, 0, 0), (s * 0.029 if lebar < 0.05 else s * wr * 1.05, 0, 0), rh * 1.12, "KT_Baja", pilih(t, 8, 12, 24))
    else:
        pr = bulat(kotak2(2, 2), 0.5, pilih(t, 0, 1, 3)) if t else kotak2(2, 2)
        sp = Geo()
        def palang(a0, a1, l0, l1):
            f = np.linspace(0, 1, pilih(t, 2, 4, 8))
            q = 0.032 + (rv - th * 0.6 - 0.032) * f
            a = a0 + (a1 - a0) * f ** 1.1
            sp.sapu(pr, np.c_[np.zeros_like(f), q * np.sin(a), q * np.cos(a)], mat, np.c_[l0 + (l1 - l0) * f, 0.011 - 0.003 * f][:, ::1], ujung=False, atas=(1, 0, 0))
        if gaya == "ganda":
            palang(0, 0.17, 0.011, 0.008)
            palang(0, -0.17, 0.011, 0.008)
        else:
            palang(0, 0.10, 0.017, 0.011)
        g.ulang(sp, np.zeros((jari, 3)), [putar(i * 360 / jari) for i in range(jari)])
        g.silinder((-0.036, 0, 0), (0.036, 0, 0), 0.036, mat, pilih(t, 8, 14, 24), tumpul=0.005 if t == DETAIL else 0)
    if tromol:
        g.bubut([(0, -0.045), (0.066, -0.045), (0.072, -0.03), (0.072, 0.012), (0, 0.02)], "KT_Mesin", pilih(t, 10, 18, 32), sumbu=X)
    if cakram:  # piringan rem
        if t == DETAIL:
            g.bubut([(cakram * 0.56, xc - 0.002), (cakram, xc - 0.002), (cakram, xc + 0.002), (cakram * 0.56, xc + 0.002), (cakram * 0.56, xc - 0.002)], "KT_Cakram", 44, sumbu=X, uv="sisi")
        else:
            g.bubut([(cakram * 0.62, xc - 0.002), (cakram, xc - 0.002), (cakram, xc + 0.002), (cakram * 0.62, xc + 0.002), (cakram * 0.62, xc - 0.002)], "KT_Baja", pilih(t, 12, 24, 44), sumbu=X)
        if t:
            for i in range(5):
                a = i * TAU / 5
                g.batang((xc, 0.02 * math.sin(a), 0.02 * math.cos(a)), (xc, cakram * 0.68 * math.sin(a + 0.25), cakram * 0.68 * math.cos(a + 0.25)), 0.014, 0.004, "KT_Baja", atas=(1, 0, 0))
            g.silinder((0.03, 0, 0), (xc + 0.004, 0, 0), 0.026, "KT_Mesin", 14)
    return g


def garpu(g, t, atas, poros, x, r_dalam=0.0155, r_luar=0.022, lebar_segitiga=0.05, mat="KT_Mesin", mat_dalam="KT_Krom"):
    """Sepasang teleskopik dari titik atas (y, z) ke poros roda (y, z), dalam ruang dunia."""
    a, b = np.array(atas, float), np.array(poros, float)
    m = a + (b - a) * 0.52
    n = pilih(t, 6, 10, 18)
    for s in (1, -1):
        g.silinder((s * x, *a), (s * x, *m), r_dalam, mat_dalam, n)
        g.silinder((s * x, *(m - (b - a) * 0.02)), (s * x, *b), r_luar, mat, n, tumpul=0.003 if t == DETAIL else 0)
        g.kotak((s * x, *b), (0.03, 0.05, 0.055), mat, 0.008 if t else 0)
        if t == DETAIL:
            g.silinder((s * x, *(m - (b - a) * 0.035)), (s * x, *(m + (b - a) * 0.005)), r_luar + 0.003, "KT_Karet", n)
    g.silinder((-x - 0.02, *b), (x + 0.02, *b), 0.008, "KT_Baja", 8)


def setang(g, t, titik, r=0.011, grip=0.115, mat="KT_Besi_Hitam", tuas=True):
    """Setang dari titik tengah ke ujung kanan (x > 0), dicerminkan. titik = [(x, y, z)]."""
    p = kurva(titik, pilih(t, 2, 4, 8))
    p = np.vstack([p[::-1] * [-1, 1, 1], p[1:] if abs(p[0][0]) < 1e-6 else p])
    g.pipa(p, r, mat, pilih(t, 6, 8, 12))
    e, d = np.array(titik[-1], float), satuan(np.array(titik[-1], float) - np.array(titik[-2], float))
    for s in (1, -1):
        S = np.array([s, 1, 1])
        g.silinder((e - d * grip) * S, (e + d * 0.006) * S, r + 0.0055, "KT_Karet", pilih(t, 6, 10, 18), tumpul=0.003 if t == DETAIL else 0)
        if t and tuas:
            a = (e - d * (grip + 0.02)) * S
            g.kotak(a, (0.05, 0.035, 0.034), "KT_Plastik", 0.008)
            g.pipa(kurva([a + [0, 0.03, -0.002], a + [s * 0.05, 0.062, -0.008], a + [s * 0.125, 0.058, -0.012]], 4), 0.0045, "KT_Mesin", 6)


def spion_motor(g, t, x, y, z, tinggi=0.17, keluar=0.06, s=(0.115, 0.07)):
    for q in (1, -1):
        c = np.array([q * (x + keluar), y - 0.015, z + tinggi])
        g.pipa(kurva([(q * x, y, z), (q * (x + keluar * 0.4), y + 0.012, z + tinggi * 0.5), c + [-q * 0.02, 0.015, -0.03]], pilih(t, 1, 3, 6)), 0.0045, "KT_Plastik", pilih(t, 4, 6, 8))
        k = Geo().bola((0, 0, 0), (s[0] / 2, 0.022, s[1] / 2), "KT_Plastik", pilih(t, 8, 14, 24), pilih(t, 4, 6, 10))
        k.rakit()
        k.V[0][:, 1] = np.maximum(k.V[0][:, 1], -0.004)
        g.gabung(k, putar(0, 0, -q * 10), c)
        if t:
            g.gabung(Geo().lempeng(bulat(kotak2(s[0] * 0.86, s[1] * 0.84), s[1] * 0.4, 4), -0.0045, -0.0055, "KT_Krom", "xz"), putar(0, 0, -q * 10), c)


def kemudi(akar, kepala, caster, **sifat):
    """Simpul Steer dengan sumbu Z sejajar batang kemudi. Mengembalikan (simpul, fungsi dunia->lokal untuk Geo)."""
    s = simpul("Steer", akar, (0, *kepala), (caster, 0, 0), caster=caster, **sifat)
    R = putar(-caster, 0, 0)
    def lokal(g):
        return g.ubah(None, (0, -kepala[0], -kepala[1])).ubah(R)
    lokal.titik = lambda p: tuple(R @ (np.asarray(p, float) - [0, *kepala]))
    return s, lokal


def rantai(g, t, a, ra, b, rb, x, mat="KT_Rantai", lebar=0.012):
    """Rantai keliling dua gir di (y, z)."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    L = np.linalg.norm(d)
    f, k = math.atan2(d[1], d[0]), math.acos((ra - rb) / L)
    n = pilih(t, 4, 7, 14)
    P = [a + ra * np.array([math.cos(q), math.sin(q)]) for q in np.linspace(f + k, f + TAU - k, n)] + [b + rb * np.array([math.cos(q), math.sin(q)]) for q in np.linspace(f - k, f + k, n)]
    g.sapu(kotak2(lebar, 0.008), [(x, *p) for p in P], mat, tutup=True, atas=(1, 0, 0))
    if t == DETAIL:
        c = np.array([(x, *p) for p in P])
        s = np.linalg.norm(np.roll(c, -1, 0) - c, axis=1)
        u = np.concatenate([[0], np.cumsum(s)])
        w = np.arange(0, u[-1], 0.0127 * 2)
        q = np.stack([np.interp(w, u, np.append(c[:, i], c[0, i])) for i in range(3)], 1)
        g.ulang(Geo().kotak((0, 0, 0), (lebar + 0.005, 0.013, 0.011), mat), q)


def gir(g, t, c, r, x, mat="KT_Baja", gigi=None, tebal=0.004, lubang=True):
    n = gigi or max(8, int(round(TAU * r / 0.0127)))
    if t == DETAIL:
        a = np.linspace(0, TAU, n * 4, endpoint=False)
        q = r + 0.0035 * np.where(np.arange(n * 4) % 4 < 2, 1, -1)
        p = np.c_[c[0] + q * np.cos(a), c[1] + q * np.sin(a)]
    else:
        a = np.linspace(0, TAU, pilih(t, 10, 20), endpoint=False)
        p = np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)]
    lb = []
    if lubang and t == DETAIL and r > 0.05:
        for i in range(5):
            m = i * TAU / 5
            b = np.linspace(0, TAU, 12, endpoint=False)
            lb.append(np.c_[c[0] + r * 0.6 * math.cos(m) + r * 0.2 * np.cos(b), c[1] + r * 0.6 * math.sin(m) + r * 0.2 * np.sin(b)])
    g.lempeng(p, x - tebal / 2, x + tebal / 2, mat, "yz", lb)


class Dada:
    """Selubung tegak menghadap +Y (tameng motor, moncong bajaj). baris = [(z, y muka, ½ lebar, mundur tepi, y belakang, mundur belakang)]."""

    def __init__(self, baris, pangkat=2.2):
        b = np.array(baris, float)
        self.b, self.p = b, pangkat
        self.kol = [list(zip(b[:, 0], b[:, i])) for i in range(1, 6)]

    def q(self, i, z):
        return nilai(self.kol[i], np.asarray(z, float))

    def muka(self, x, z):
        return self.q(0, z) - self.q(2, z) * (np.abs(x) / np.maximum(self.q(1, z), 1e-6)) ** self.p

    def titik(self, x, z, naik=0.0):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        P, e = np.stack([x, self.muka(x, z), z], -1), 1e-3
        dx = np.stack([np.full_like(x, 2 * e), self.muka(x + e, z) - self.muka(x - e, z), 0 * x], -1)
        dz = np.stack([0 * x, self.muka(x, z + e) - self.muka(x, z - e), np.full_like(x, 2 * e)], -1)
        n = satuan(np.cross(dz, dx))
        return P + n * naik, n

    def badan(self, g, t, mat, mat_b, baris=None, ruas=None):
        """Badan tertutup: muka memakai mat, sisi pengendara memakai mat_b."""
        z = np.linspace(self.b[0, 0], self.b[-1, 0], baris or pilih(t, 7, 14, 28))
        u = np.linspace(-1, 1, (ruas or pilih(t, 6, 12, 22)) + 1)
        w = self.q(1, z)[:, None]
        zz = np.repeat(z[:, None], len(u), 1)
        F = np.stack([w * u, self.muka(w * u, zz), zz], -1)
        B = np.stack([w * u * 0.985, self.q(3, z)[:, None] - self.q(4, z)[:, None] * np.abs(u) ** 2, zz], -1)[:, ::-1]
        B[..., 1] = np.minimum(B[..., 1], F[:, ::-1, 1] - 0.004)
        P = np.concatenate([F, B], 1)
        k = len(u)
        luar(g, P, np.tile(np.array([mat] * (k - 1) + [mat_b] * (k + 1), object), len(z) - 1))
        tutupan(g, P[0], (0, 0, -1), mat_b)
        tutupan(g, P[-1], (0, 0, 1), mat_b)
        return self

    def tambal(self, g, baris, mat, t, naik=0.002, dua=True, halus=True, ruas=None, dalam=0.004):
        """Tambalan mengikuti muka (lampu, garis). baris = [(z, x0, x1)] dari bawah ke atas."""
        q = kurva(np.array(baris, float), pilih(t, 2, 3, 6)) if halus and len(baris) > 2 else np.array(baris, float)
        f = np.linspace(0, 1, ruas or pilih(t, 3, 5, 9))
        x = q[:, 1:2] + (q[:, 2:3] - q[:, 1:2]) * f
        z = np.repeat(q[:, :1], len(f), 1)
        P, n = self.titik(x, z, naik)
        D = P - n * dalam
        o = Geo()
        a = (np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0]) @ n[0, 0]) < 0
        o.kisi(P, mat, balik=bool(a))
        tepi = lambda X: np.vstack([X[0], X[1:, -1], X[-1, ::-1][1:], X[::-1, 0][1:-1]])
        o.kisi(np.stack([tepi(P), tepi(D)], 1), mat, tutup_u=True, balik=not a)
        g.gabung(o)
        if dua:
            g.gabung(o.pantul())
        return P


def kapsul2(a, ra, b, rb, n=8):
    """Selubung cembung dua lingkaran (poligon berlawanan jarum jam)."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    f, k = math.atan2(d[1], d[0]), math.acos(np.clip((ra - rb) / np.linalg.norm(d), -1, 1))
    p, q = np.linspace(f + k, f + TAU - k, n), np.linspace(f - k, f + k, n)
    return np.vstack([a + ra * np.c_[np.cos(p), np.sin(p)], b + rb * np.c_[np.cos(q), np.sin(q)]])


def peredam(g, t, a, b, r=0.026, mat="KT_Krom", tabung="KT_Besi_Hitam"):
    """Peredam kejut berpegas dari a (bawah) ke b (atas)."""
    a, b = np.array(a, float), np.array(b, float)
    d, n = b - a, pilih(t, 6, 10, 14)
    if t == SEDERHANA:
        g.silinder(a, b, r * 0.85, mat, n)
        return
    g.silinder(a, a + d * 0.55, r * 0.5, tabung, n).silinder(a + d * 0.5, b, r * 0.36, "KT_Krom", n)
    for f in (0.12, 0.90):
        g.silinder(a + d * (f - 0.02), a + d * (f + 0.02), r * 1.06, tabung, n)
    X = rangka(d)
    k, u = pilih(t, 0, 6, 9), pilih(t, 0, 7, 12)
    f = np.linspace(0, 1, k * u + 1)
    P = a + d * (0.13 + 0.76 * f)[:, None] + r * 0.82 * (np.cos(f * k * TAU)[:, None] * X[0] + np.sin(f * k * TAU)[:, None] * X[1])
    g.pipa(P, r * 0.17, mat, pilih(t, 3, 4, 6), atas=d)


def standar(induk, t, nama, titik, kaki, sudut, r=0.010, dua=False):
    """Kaki standar pada porosnya. kaki = daftar titik dunia; sudut_gerak = sudut melipat ke atas."""
    g = Geo()
    p = [np.array(k, float) - titik for k in kaki]
    g.pipa(kurva(p, pilih(t, 1, 3, 5)) if len(p) > 2 else p, r, "KT_Besi_Hitam", pilih(t, 5, 8, 10))
    g.kotak(p[-1] + [0, 0, 0.004], (0.045, 0.05, 0.008), "KT_Besi_Hitam", 0.003 if t else 0)
    if dua:
        g.cermin().silinder((-abs(p[0][0]), 0, 0), (abs(p[0][0]), 0, 0), r, "KT_Besi_Hitam", 8)
    return objek(nama, g, induk, titik, gerak="putar", sumbu_gerak=[1, 0, 0], sudut_gerak=sudut)
