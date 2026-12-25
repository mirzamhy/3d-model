"""kendaraan.py: perakit kendaraan (mobil, van, truk, bus) dari angka ukur.

Kulit utuh dari ambang sampai garis tengah atap memakai satu kerangka kotak yang mengelilingi mobil. Muka depan, sisi, dan
muka belakang diberi angka sendiri (D, S, B) lalu dilebur di sudut. S boleh berupa daftar (y, nilai).
"""
import math

import numpy as np

from kit import *
from kulit import Kulit, kisi_halus, normal_kisi

# ------------------------------------------------------------------ material kendaraan
bahan("KT_Cat", "#c81e2b", 0.18, 0.18, pernis=1.0)
bahan("KT_Cat_Dua", "#eef0f2", 0.22, 0.14, pernis=1.0)
bahan("KT_Cat_Dalam", "#34373b", 0.55)
bahan("KT_Plastik", "#1d2024", 0.46)
bahan("KT_Piano", "#0b0d10", 0.04, 0.05, pernis=1.0)
bahan("KT_Karet", "#0a0b0c", 0.9)
bahan("KT_Ban", "#17181a", 0.82)
bahan("KT_Ban_Tapak", "#17181a", 0.82, tekstur="ban_tapak", ubin=0.42, timbul=0.90)
bahan("KT_Ban_Sisi", "#17181a", 0.76, tekstur="ban_sisi", ubin=0.65, timbul=0.75)
bahan("KT_Cakram", "#a4aab0", 0.26, 0.88, tekstur="cakram_rem", ubin=0.34, timbul=0.70)
bahan("KT_Kisi_Gril", "#181a1e", 0.45, 0.20, tekstur="kisi_gril", ubin=0.24, timbul=0.85)
bahan("KT_Velg", "#d4d8dc", 0.22, 0.92, pernis=0.5)
bahan("KT_Velg_Gelap", "#2a2e33", 0.34, 0.78)
bahan("KT_Kaliper", "#b82328", 0.26, 0.45, pernis=0.8)
bahan("KT_Krom", "#edf0f2", 0.07, 1.0)
bahan("KT_Baja", "#93989d", 0.38, 0.86)
bahan("KT_Besi_Hitam", "#222529", 0.55, 0.35)
bahan("KT_Kaca_Gelap", "#0b1217", 0.03, 0.08, pernis=1.0)
bahan("KT_Kaca_Mobil", "#091318", 0.015, 0.08, alpha=0.48, pernis=1.0, dua_sisi=True)
bahan("KT_Lensa", "#dce8f0", 0.01, 0.05, alpha=0.18, pernis=1.0)
bahan("KT_Lensa_Merah", "#6b050b", 0.015, 0.04, alpha=0.54, pernis=1.0)
bahan("KT_Lampu", "#fff8e6", 0.22, pijar=1.4)
bahan("KT_LED_DRL", "#f5fbff", 0.10, pijar=2.2)
bahan("KT_LED_Merah", "#b80812", 0.14, pijar=0.55)
bahan("KT_Lampu_Mati", "#d4dee4", 0.10, 0.25)
bahan("KT_Lampu_Merah", "#b3101a", 0.14, pijar=0.32)
bahan("KT_Lampu_Sein", "#f58f1a", 0.15, pijar=0.30)
bahan("KT_Lampu_Mundur", "#f3f5f7", 0.12, 0.1)
bahan("KT_Reflektor", "#e3e7ea", 0.08, 1.0)
bahan("KT_Reflektor_Merah", "#d81b22", 0.14, 0.25, pijar=0.18)
bahan("KT_Reflektor_Putih", "#f4f6f8", 0.14, 0.25, pijar=0.14)
bahan("KT_Interior", "#26282c", 0.78)
bahan("KT_Jok", "#4f4a45", 0.85)
bahan("KT_Jok_Tengah", "#3d3f44", 0.88, tekstur="kanvas", ubin=0.18, timbul=0.35)
bahan("KT_Layar", "#2a86d8", 0.14, pijar=0.45)
bahan("KT_Layar_Panel", "#e6f4ff", 0.18, pijar=0.55)
bahan("KT_Plat", "#f4f4f2", 0.45)
bahan("KT_Plat_Hitam", "#121314", 0.48)
bahan("KT_Plat_Kuning", "#f2c016", 0.45)
bahan("KT_Tinta", "#101112", 0.55)


def nilai(v, y):
    """Angka tetap, atau daftar (y, nilai) yang diinterpolasi halus (monoton)."""
    if np.isscalar(v):
        return np.full(np.shape(y), float(v))
    t = np.array(sorted(v))
    x, f = t[:, 0], t[:, 1]
    if len(x) < 3:
        return np.interp(y, x, f)
    h, d = np.diff(x), np.diff(f) / np.diff(x)
    m = np.concatenate([[d[0]], np.where(d[:-1] * d[1:] > 0, 2 * d[:-1] * d[1:] / np.where(d[:-1] + d[1:] == 0, 1, d[:-1] + d[1:]), 0), [d[-1]]])
    y = np.clip(y, x[0], x[-1])
    i = np.clip(np.searchsorted(x, y) - 1, 0, len(x) - 2)
    s = (y - x[i]) / h[i]
    return (2 * s ** 3 - 3 * s ** 2 + 1) * f[i] + (s ** 3 - 2 * s ** 2 + s) * h[i] * m[i] + (3 * s ** 2 - 2 * s ** 3) * f[i + 1] + (s ** 3 - s ** 2) * h[i] * m[i + 1]


def denah(d, b, sisi, lebar):
    """Garis keliling setengah badan. d, b = (y, x_muka, lengkung) muka depan dan belakang; sisi = daftar y; lebar(y) = setengah lebar."""
    sisi = np.asarray(sisi, float)
    w = nilai(lebar, sisi)
    out = []
    for (y0, xm, lk), ys, ws, s in ((d, sisi[0], w[0], 1), (b, sisi[-1], w[-1], -1)):
        t = np.array([0, 1 / 3, 2 / 3, 1.0])
        muka = np.c_[xm * t, y0 - s * lk * t ** 2]
        E, S = muka[-1], np.array([ws, ys])
        Q = np.array([ws, E[1] - s * (ws - xm) * 2 * lk / max(xm, 1e-3)])
        Q[1] = max(Q[1], ys) if s > 0 else min(Q[1], ys)
        sudut = [E * (1 - u) ** 2 + 2 * Q * u * (1 - u) + S * u ** 2 for u in (1 / 3, 2 / 3)]
        out.append(np.vstack([muka, sudut]))
    return np.vstack([out[0], np.c_[w, sisi], out[1][::-1]])


def bobot_muka(ns):
    """Bobot (depan, sisi, belakang) untuk tiap stasiun: 4 muka + 2 sudut + ns sisi + 2 sudut + 4 muka."""
    d = np.concatenate([[1, 1, 1, 1, 0.72, 0.28], np.zeros(ns + 6)])
    b = d[::-1].copy()
    return d, 1 - d - b, b


def kerangka(s):
    """Titik kendali [stasiun, baris, 3] dari spesifikasi mobil."""
    B, P, R = (denah(o["d"], o["b"], o["sisi"], o["lebar"]) for o in (s["badan"], s["pinggang"], s["atap"]))
    ns = len(s["badan"]["sisi"])
    D, S, K = bobot_muka(ns)
    n = len(D)
    y = B[:, 1]
    tg = np.gradient(B, axis=0)
    tg[0], tg[-1] = [1, 0], [-1, 0]
    nm = satuan(np.c_[-tg[:, 1], tg[:, 0]]) * 1.0
    nm = np.where((nm * B).sum(1, keepdims=True) < 0, -nm, nm)
    campur = lambda v, yy=y: D * v[0] + S * nilai(v[1], yy) + K * v[2]
    C = []
    for z, i in s["baris"]:
        C.append(np.c_[B - nm * campur(i)[:, None], campur(z)])
    tepi = C[-1]
    zp = campur(s["pinggang"]["z"], P[:, 1])
    sab = np.c_[P, zp]
    cem = campur(s.get("cembung", (0.03, 0.01, 0.01)))
    for f in s.get("dek", (0.14, 0.5, 0.86)):
        q = tepi * (1 - f) + sab * f
        q[:, 2] += 4 * f * (1 - f) * cem
        C.append(q)
    C.append(sab)
    zr = campur(s["atap"]["z"], R[:, 1])
    at = np.c_[R, zr]
    tr = np.gradient(P, axis=0)
    tr[0], tr[-1] = [1, 0], [-1, 0]
    nr = satuan(np.c_[-tr[:, 1], tr[:, 0]])
    nr = np.where((nr * P).sum(1, keepdims=True) < 0, -nr, nr)
    gb = campur(s.get("gembung", (0.03, 0.02, 0.02)))
    for f in (0.1, 0.42, 0.76, 0.95):
        q = sab * (1 - f) + at * f
        q[:, :2] += nr * (4 * f * (1 - f) * gb)[:, None]
        C.append(q)
    # atap: dari tepi menuju garis tengah
    yt = np.clip(R[:, 1], s["atap"]["b"][0] + 0.02, s["atap"]["d"][0] - 0.02)
    tengah = np.c_[np.zeros(n), yt, nilai(s["atap"]["tengah"], yt)]
    for f, a in ((0.1, 0.3), (0.34, 0.62), (0.68, 0.9), (1, 1)):
        q = at * (1 - f) + tengah * f
        q[:, 2] = at[:, 2] * (1 - a) + tengah[:, 2] * a
        C.append(q)
    return np.stack(C, 1)


def kompensasi(C, kali=1, kuat=0.85):
    """Geser titik kendali supaya permukaan halusnya melewati titik ukur."""
    A0 = C.copy()
    for _ in range(kali):
        L, _, _ = kisi_halus(C, su=np.arange(C.shape[0]), sv=np.arange(C.shape[1]))
        C = C + kuat * (A0 - L)
    C[0, :, 0] = C[-1, :, 0] = C[:, -1, 0] = 0
    return C


def permukaan(s, t, sel=None):
    """Titik permukaan padat dan normalnya."""
    C = kompensasi(kerangka(s), s.get("kompensasi", 1))
    if isinstance(sel, (tuple, list)):  # ukuran sel per tingkat
        sel = sel[t]
    if t == SEDERHANA:
        u, v = np.arange(C.shape[0]), np.array(s.get("baris_sederhana", range(1, C.shape[1])), float)
        P, _, _ = kisi_halus(C, su=u[s.get("stasiun_sederhana", slice(None))], sv=v)
    else:
        P, _, _ = kisi_halus(C, sel or pilih(t, 0, 0.095, 0.052), min_v=1)
    return P, normal_kisi(P)


# ------------------------------------------------------------------ roda
def roda_mobil(t, r, lebar, r_velg, jari=5, gaya="ganda", mat_velg="KT_Velg", sisi=1):
    """Roda di pusat (0,0,0), poros X, muka luar menghadap +X. Mengembalikan (geo berputar, geo rem diam)."""
    g, rem = Geo(), Geo()
    w, n = lebar / 2, pilih(t, 16, 24, 36)  # kelipatan 4: ada titik tepat di bawah, jadi min_z = 0
    X = (1, 0, 0)
    if t == SEDERHANA:
        g.bubut([(r_velg, -w), (r * 0.97, -w), (r, -w * 0.6), (r, w * 0.6), (r * 0.97, w), (r_velg, w)], "KT_Ban", n, sumbu=X)
        g.bubut([(r_velg, w), (r_velg * 0.9, w * 0.72), (0, w * 0.72)], mat_velg, n, sumbu=X)
        if gaya != "kaleng":  # velg cakram polos dengan jendela gelap di antara palang lebar
            for i in range(jari):
                a = (i + 0.5) * 2 * math.pi / jari
                d = math.pi / jari
                g.tambah([(w * 0.73, q * math.sin(a + e * d), q * math.cos(a + e * d)) for q, e in ((r_velg * 0.36, 0.30), (r_velg * 0.36, -0.30), (r_velg * 0.80, -0.62), (r_velg * 0.84, 0), (r_velg * 0.80, 0.62))], [(4, 3, 2, 1, 0)], "KT_Besi_Hitam")
        g.bubut([(0, -w), (r_velg, -w)], "KT_Besi_Hitam", n, sumbu=X)
        return (g.pantul() if sisi < 0 else g), rem
    # ban: dinding samping menggembung, telapak bertekstur radial & chevron di DETAIL
    h = r - r_velg
    if t == DETAIL:
        side_in = [(r_velg - 0.004, -w * 0.78), (r_velg + 0.006, -w * 0.90), (r_velg + h * 0.35, -w * 1.02), (r_velg + h * 0.62, -w * 1.0), (r - 0.012, -w * 0.90)]
        tread = [(r - 0.012, -w * 0.90), (r - 0.0015, -w * 0.72), (r, -w * 0.62), (r, -w * 0.25), (r, 0.0), (r, w * 0.25), (r, w * 0.62), (r - 0.0015, w * 0.72), (r - 0.012, w * 0.90)]
        side_out = [(r - 0.012, w * 0.90), (r_velg + h * 0.62, w * 1.0), (r_velg + h * 0.35, w * 1.02), (r_velg + 0.006, w * 0.90), (r_velg - 0.004, w * 0.78)]
        g.bubut(side_in, "KT_Ban_Sisi", n, sumbu=X, uv="sisi")
        g.bubut(tread, "KT_Ban_Tapak", n, sumbu=X, uv="putar", ulang_u=6.0)
        g.bubut(side_out, "KT_Ban_Sisi", n, sumbu=X, uv="sisi")
    else:
        tap = [(r - 0.012, -w * 0.9), (r - 0.0015, -w * 0.72), (r, -w * 0.62), (r, w * 0.62), (r - 0.0015, w * 0.72), (r - 0.012, w * 0.9)]
        prof = [(r_velg - 0.004, -w * 0.78), (r_velg + 0.006, -w * 0.9), (r_velg + h * 0.35, -w * 1.02), (r_velg + h * 0.62, -w * 1.0)] + tap + [(r_velg + h * 0.62, w), (r_velg + h * 0.35, w * 1.02), (r_velg + 0.006, w * 0.9), (r_velg - 0.004, w * 0.78)]
        g.bubut(prof, "KT_Ban", n, sumbu=X)
    # pelek: tabung dalam gelap + bibir luar cerah two-tone
    rv, d = r_velg, w * 0.62
    if t == DETAIL:
        g.bubut([(rv - 0.002, -w * 0.8), (rv - 0.02, -w * 0.7), (rv - 0.03, w * 0.3), (rv - 0.022, w * 0.56)], "KT_Velg_Gelap", n, sumbu=X)
        g.bubut([(rv - 0.022, w * 0.56), (rv - 0.006, w * 0.72), (rv, w * 0.8), (rv + 0.004, w * 0.86), (rv - 0.004, w * 0.86), (rv - 0.012, w * 0.78), (rv - 0.03, w * 0.55), (rv - 0.04, w * 0.2)], mat_velg, n, sumbu=X)
        # pentil ban
        g.silinder((w * 0.62, 0.0, rv - 0.004), (w * 0.66, 0.0, rv - 0.022), 0.0042, "KT_Karet", 8)
        g.silinder((w * 0.66, 0.0, rv - 0.022), (w * 0.675, 0.0, rv - 0.028), 0.0052, "KT_Krom", 8)
    else:
        g.bubut([(rv - 0.002, -w * 0.8), (rv - 0.02, -w * 0.7), (rv - 0.03, w * 0.3), (rv - 0.022, w * 0.62), (rv - 0.006, w * 0.72), (rv, w * 0.8), (rv + 0.004, w * 0.86), (rv - 0.004, w * 0.86), (rv - 0.012, w * 0.78)], mat_velg, n, sumbu=X)
        g.bubut([(rv - 0.012, w * 0.78), (rv - 0.03, w * 0.55), (rv - 0.04, w * 0.2)], mat_velg, n, sumbu=X)
    rh = rv * 0.26
    if gaya == "kaleng":  # pelek besi berlubang
        g.bubut([(rv - 0.03, w * 0.35), (rv * 0.8, w * 0.6), (rv * 0.62, w * 0.42), (rv * 0.45, w * 0.36), (rv * 0.3, w * 0.5), (0, w * 0.5)], mat_velg, n, sumbu=X)
        m = 10
        l = Geo().silinder((w * 0.52, 0, rv * 0.72), (w * 0.575, 0, rv * 0.72), rv * 0.085, "KT_Karet", 10)
        g.ulang(l, np.zeros((m, 3)), [putar(a * 360 / m) for a in range(m)])
    else:
        g.bubut([(rh * 1.15, w * 0.2), (rh * 1.1, w * 0.56), (rh * 0.9, w * 0.66), (rh * 0.42, w * 0.6), (0, w * 0.6)], mat_velg, pilih(t, 8, 16, 24), sumbu=X)
        # satu jari: penampang trapesium dari poros ke bibir
        def jari2(a0, a1, l0, l1):
            m, P = pilih(t, 2, 3, 7), []
            for f in np.linspace(0, 1, m):
                q, a, l = rh * 0.7 + (rv - 0.018 - rh * 0.7) * f, a0 + (a1 - a0) * f ** 1.2, l0 + (l1 - l0) * f
                x = w * (0.62 + 0.16 * math.sin(f * math.pi * 0.62) - 0.06 * f)
                c, e = A(0, math.sin(a), math.cos(a)), A(0, math.cos(a), -math.sin(a))
                P.append([c * q - e * l + A(x - 0.03, 0, 0), c * q - e * l * 0.8 + A(x - 0.004, 0, 0), c * q - e * l * 0.55 + A(x, 0, 0), c * q + e * l * 0.55 + A(x, 0, 0), c * q + e * l * 0.8 + A(x - 0.004, 0, 0), c * q + e * l + A(x - 0.03, 0, 0)])
            return Geo().kisi(np.array(P), mat_velg, balik=True)
        sp, st = Geo(), TAU / jari
        if gaya == "ganda":
            sp.gabung(jari2(-0.05, -st * 0.2, 0.017, 0.013)).gabung(jari2(0.05, st * 0.2, 0.017, 0.013))
        elif gaya == "puntir":
            sp.gabung(jari2(0, st * 0.32, 0.03, 0.022))
        else:
            sp.gabung(jari2(0, 0, 0.034, 0.026))
        g.ulang(sp, np.zeros((jari, 3)), [putar(-a * 360 / jari) for a in range(jari)])
        if t == DETAIL:
            baut = Geo().silinder((w * 0.5, 0, rh * 0.62), (w * 0.66, 0, rh * 0.62), 0.009, "KT_Krom", 6)
            g.ulang(baut, np.zeros((5, 3)), [putar(a * 72) for a in range(5)])
            g.silinder((w * 0.55, 0, 0), (w * 0.70, 0, 0), rh * 0.36, "KT_Piano", 24, tumpul=0.003)
            g.bubut([(rh * 0.38, w * 0.69), (rh * 0.38, w * 0.712), (rh * 0.30, w * 0.712), (rh * 0.30, w * 0.69)], "KT_Krom", 24, sumbu=X)
    # rem cakram (berputar) dan kaliper berdetail (diam)
    if t == DETAIL:
        g.bubut([(0, w * 0.0), (rv * 0.70, w * 0.0), (rv * 0.70, w * 0.08), (rv * 0.36, w * 0.08), (rv * 0.36, w * 0.12), (0, w * 0.12)], "KT_Cakram", 36, sumbu=X, uv="sisi")
        a = np.radians(np.linspace(-34, 34, 9))
        P = [[(x, q * math.sin(b), q * math.cos(b)) for q, x in ((rv * 0.46, w * 0.24), (rv * 0.73, w * 0.24), (rv * 0.76, w * 0.06), (rv * 0.73, -w * 0.12), (rv * 0.46, -w * 0.12))] for b in a]
        rem.kisi(np.array(P), "KT_Kaliper", balik=False)
        rem.tambah(np.array(P[0]), [(0, 1, 2, 3, 4)], "KT_Kaliper").tambah(np.array(P[-1]), [(4, 3, 2, 1, 0)], "KT_Kaliper")
        for s_deg in (-16, 16):
            sb = math.radians(s_deg)
            rem.silinder((w * 0.22, rv * 0.60 * math.sin(sb), rv * 0.60 * math.cos(sb)), (w * 0.285, rv * 0.60 * math.sin(sb), rv * 0.60 * math.cos(sb)), rv * 0.075, "KT_Kaliper", 10, tumpul=0.004)
        rem.kotak((w * 0.08, 0.0, rv * 0.56), (w * 0.18, rv * 0.34, rv * 0.12), "KT_Besi_Hitam", 0.004)
    else:
        g.bubut([(0, w * 0.0), (rv * 0.66, w * 0.0), (rv * 0.66, w * 0.12), (0, w * 0.12)], "KT_Baja", pilih(t, 10, 20, 40), sumbu=X)
    if sisi < 0:
        for q in (g, rem):
            if q.V:
                q.rakit()
                V = q.V[0].copy()
                q.V[0] = V * [-1, 1, 1]
                q.balik()
                if q is g and len(q.M[0]):
                    f_idx = np.repeat(np.arange(len(q.T[0])), q.T[0])
                    m_sisi = q.M[0][f_idx] == "KT_Ban_Sisi"
                    if m_sisi.any():
                        q.U[0][m_sisi, 0] = 1.0 - q.U[0][m_sisi, 0]
    return g, rem


def roda_truk(t, r, lebar, r_velg, ganda=False, sisi=1, mat="KT_Velg", celah=0.05):
    """Roda truk/bus, poros X, muka luar +X. ganda = dua ban berdampingan (pusat di tengah pasangan)."""
    g, n, X = Geo(), pilih(t, 16, 24, 36), (1, 0, 0)
    w = lebar / 2
    pusat = [-(w + celah / 2), w + celah / 2] if ganda else [0]
    for c in pusat:
        h = r - r_velg
        if t == SEDERHANA:
            pr = [(r_velg, c - w), (r * 0.97, c - w), (r, c - w * 0.7), (r, c + w * 0.7), (r * 0.97, c + w), (r_velg, c + w)]
            g.bubut(pr, "KT_Ban", n, sumbu=X)
        elif t == DETAIL:
            si = [(r_velg - 0.005, c - w * 0.8), (r_velg + 0.008, c - w * 0.92), (r_velg + h * 0.4, c - w * 1.02), (r_velg + h * 0.7, c - w), (r - 0.02, c - w * 0.94)]
            tr = [(r - 0.02, c - w * 0.94), (r, c - w * 0.78), (r, c - w * 0.28), (r, c), (r, c + w * 0.28), (r, c + w * 0.78), (r - 0.02, c + w * 0.94)]
            so = [(r - 0.02, c + w * 0.94), (r_velg + h * 0.7, c + w), (r_velg + h * 0.4, c + w * 1.02), (r_velg + 0.008, c + w * 0.92), (r_velg - 0.005, c + w * 0.8)]
            g.bubut(si, "KT_Ban_Sisi", n, sumbu=X, uv="sisi")
            g.bubut(tr, "KT_Ban_Tapak", n, sumbu=X, uv="putar", ulang_u=8.0)
            g.bubut(so, "KT_Ban_Sisi", n, sumbu=X, uv="sisi")
        else:
            tap = [(r - 0.02, c - w * 0.94), (r, c - w * 0.78), (r, c + w * 0.78), (r - 0.02, c + w * 0.94)]
            pr = [(r_velg - 0.005, c - w * 0.8), (r_velg + 0.008, c - w * 0.92), (r_velg + h * 0.4, c - w * 1.02), (r_velg + h * 0.7, c - w)] + tap + [(r_velg + h * 0.7, c + w), (r_velg + h * 0.4, c + w * 1.02), (r_velg + 0.008, c + w * 0.92), (r_velg - 0.005, c + w * 0.8)]
            g.bubut(pr, "KT_Ban", n, sumbu=X)
        g.bubut([(r_velg - 0.003, c - w * 0.82), (r_velg - 0.03, c - w * 0.7), (r_velg - 0.035, c + w * 0.55), (r_velg - 0.012, c + w * 0.78), (r_velg + 0.004, c + w * 0.92), (r_velg - 0.006, c + w * 0.92), (r_velg - 0.02, c + w * 0.76)], mat, n, sumbu=X)
    c, d = pusat[-1], w
    rv = r_velg
    if ganda:  # cakram cekung, poros menonjol di tengah
        muka = [(rv - 0.02, c + d * 0.7), (rv * 0.9, c + d * 0.1), (rv * 0.82, c - d * 0.55), (rv * 0.5, c - d * 0.62), (rv * 0.46, c - d * 0.5), (rv * 0.44, c + d * 0.1), (rv * 0.36, c + d * 0.42), (0, c + d * 0.46)]
        xm, xb = c - d * 0.6, 0.7
    else:
        muka = [(rv - 0.02, c + d * 0.7), (rv * 0.88, c + d * 0.42), (rv * 0.74, c + d * 0.62), (rv * 0.55, c + d * 0.78), (rv * 0.36, c + d * 0.8), (rv * 0.32, c + d * 1.02), (rv * 0.26, c + d * 1.12), (0, c + d * 1.14)]
        xm, xb = c + d * 0.6, 0.76
    g.bubut(muka, mat, n, sumbu=X)
    g.bubut([(rv - 0.02, pusat[0] - d * 0.5), (0, pusat[0] - d * 0.5)][::-1], "KT_Besi_Hitam", n, sumbu=X)
    if t:
        k = 10
        lb = Geo().silinder((xm + 0.004, 0, rv * xb), (xm + 0.035 if not ganda else xm + 0.03, 0, rv * xb), rv * 0.075, "KT_Karet", 8 if t == SEMI else 12)
        g.ulang(lb, np.zeros((k, 3)), [putar(a * 36) for a in range(k)])
        if t == DETAIL:
            xh = c + d * (0.76 if not ganda else -0.62)
            mu = Geo().silinder((xh, 0, rv * 0.42 if not ganda else rv * 0.55), (xh + 0.03, 0, rv * 0.42 if not ganda else rv * 0.55), rv * 0.048, "KT_Krom", 6)
            g.ulang(mu, np.zeros((k, 3)), [putar(a * 36 + 18) for a in range(k)])
            if not ganda:
                g.bubut([(rv * 0.30, c + d * 1.12), (rv * 0.30, c + d * 1.16), (rv * 0.24, c + d * 1.16), (rv * 0.24, c + d * 1.12)], "KT_Krom", 24, sumbu=X)
    if sisi < 0:
        g = g.pantul()
        if g.V and len(g.M[0]):
            f_idx = np.repeat(np.arange(len(g.T[0])), g.T[0])
            m_sisi = g.M[0][f_idx] == "KT_Ban_Sisi"
            if m_sisi.any():
                g.U[0][m_sisi, 0] = 1.0 - g.U[0][m_sisi, 0]
    return g, Geo()


def pasang_roda_truk(induk, t, poros, r, lebar, r_velg, setir=("F",), mat="KT_Velg"):
    """poros = [(nama, y, jejak, ganda)]. Nama roda: Wheel_<nama>L/R."""
    me, out = {}, []
    for nama, y, jejak, ganda in poros:
        for sisi, h in ((-1, "L"), (1, "R")):
            if (sisi, ganda) not in me:
                me[sisi, ganda] = mesh(f"Roda_{'Ganda_' if ganda else ''}{h}", roda_truk(t, r, lebar, r_velg, ganda, sisi, mat)[0], 40)
            b = simpul(("Steer_" if nama in setir else "Hub_") + nama + h, induk, (sisi * jejak / 2, y, r))
            out.append(objek(f"Wheel_{nama}{h}", me[sisi, ganda], b))
    return out


def tempel(o, g, arah, a, b, q, naik=0.003, sisi=1):
    """Pasang q (bidang xy, menghadap +z) pada kulit di titik proyeksi (a, b), mengikuti kemiringan permukaan."""
    p, n = o.titik(arah, a, b)
    if sisi < 0:
        p, n = p * [-1, 1, 1], n * [-1, 1, 1]
    up = satuan(A(0, 0, 1) - n * n[2])
    g.gabung(q, np.stack([np.cross(up, n), up, n], 1), p + n * naik)


def cakram(r, mat, n=28, z=0.002):
    """Lingkaran pipih di bidang xy untuk stiker."""
    a = np.linspace(0, TAU, n, endpoint=False)
    return Geo().lempeng(np.c_[np.cos(a) * r, np.sin(a) * r], 0, z, mat)


def pasang_roda(induk, t, poros, jejak, r, lebar, r_velg, setir=True, kaliper=True, **k):
    """Empat roda + kaliper. poros = [(nama, y)], jejak = jarak antar tengah roda."""
    me = {}
    for sisi in (1, -1):
        g, rem = roda_mobil(t, r, lebar, r_velg, sisi=sisi, **k)
        me[sisi] = mesh(f"Roda_{'R' if sisi > 0 else 'L'}", g, 40), mesh(f"Kaliper_{'R' if sisi > 0 else 'L'}", rem, 40) if rem.V else None
    out = []
    for nama, y in poros:
        for sisi, h in ((-1, "L"), (1, "R")):
            pos = (sisi * jejak / 2, y, r)
            belok = simpul(f"Steer_{nama}{h}", induk, pos) if nama == "F" and setir else simpul(f"Hub_{nama}{h}", induk, pos)
            out.append(objek(f"Wheel_{nama}{h}", me[sisi][0], belok))
            if me[sisi][1] and kaliper:
                objek(f"Brake_{nama}{h}", me[sisi][1], belok, rot=(35 if nama == "F" else -35, 0, 0))
    return out


# ------------------------------------------------------------------ bagian kecil
def lencana(g, o, arah, z, gaya="oval", skala=1.0, naik=0.008):
    """Lencana krom geometris orisinal (bukan logo merek) menempel rata di garis tengah kulit utuh."""
    C0 = o.P[0] if arah > 0 else o.P[-1]
    i0, i1 = int(np.argmin(C0[:, 2])), int(np.argmax(C0[:, 2])) + 1
    prof = C0[i0:i1] if i0 < i1 else C0[i1 - 1:i0 + 1][::-1]
    y0 = float(np.interp(z, prof[:, 2], prof[:, 1]))
    y_out = y0 + arah * naik
    ang = np.linspace(0, TAU, 24, endpoint=False)
    q = Geo()
    if gaya == "perisai":
        hw, hh = 0.036 * skala, 0.040 * skala
        out_p = np.array([(-hw * 0.65, hh), (hw * 0.65, hh), (hw, hh * 0.15), (0.0, -hh), (-hw, hh * 0.15)])
        in_p = out_p * 0.78
        q.lempeng(out_p, 0.0, 0.006, "KT_Krom", "xz", lubang=[in_p[::-1]])
        q.lempeng(in_p, 0.0, 0.0035, "KT_Piano", "xz")
        q.kotak((0, 0.005, 0.0), (0.009 * skala, 0.005, hh * 1.4), "KT_Krom")
    elif gaya == "kotak":
        hw, hh = 0.056 * skala, 0.030 * skala
        out_p = bulat(kotak2(hw * 2, hh * 2), hh * 0.45, 3)
        in_p = out_p * 0.80
        q.lempeng(out_p, 0.0, 0.006, "KT_Krom", "xz", lubang=[in_p[::-1]])
        q.lempeng(in_p, 0.0, 0.0035, "KT_Piano", "xz")
        for dx in (-0.016 * skala, 0.016 * skala):
            q.kotak((dx, 0.005, 0.0), (0.010 * skala, 0.005, hh * 1.15), "KT_Krom", R=(0, 18, 0))
    else:
        rx, rz = 0.048 * skala, 0.030 * skala
        out_p = np.c_[np.cos(ang) * rx, np.sin(ang) * rz]
        in_p = np.c_[np.cos(ang) * rx * 0.78, np.sin(ang) * rz * 0.76]
        q.lempeng(out_p, 0.0, 0.006, "KT_Krom", "xz", lubang=[in_p[::-1]])
        q.lempeng(in_p, 0.0, 0.0035, "KT_Piano", "xz")
        q.kotak((0, 0.005, 0.0), (rx * 1.65, 0.005, rz * 0.24), "KT_Krom")
        q.kotak((0, 0.005, 0.0), (rx * 0.26, 0.005, rz * 1.10), "KT_Krom")
    if arah < 0:
        q.ubah(putar(0, 0, 180))
    g.gabung(q, geser=(0.0, y_out, z))


def pelat(g, c, arah, t, warna="hitam", teks="L 1234 KT", lebar=0.43, tinggi=0.135):
    """Pelat nomor. arah +1 = menghadap depan (+Y), -1 = belakang."""
    dasar, huruf = {"putih": ("KT_Plat", "KT_Tinta"), "hitam": ("KT_Plat_Hitam", "KT_Plat"), "kuning": ("KT_Plat_Kuning", "KT_Tinta")}[warna]
    if t == DETAIL:
        g.kotak((c[0], c[1] - arah * 0.002, c[2]), (lebar + 0.022, 0.010, tinggi + 0.020), "KT_Plastik", 0.006)
    g.kotak(c, (lebar, 0.008, tinggi), dasar, 0.003 if t else 0)
    if t == DETAIL:
        for sx in (-1, 1):
            g.silinder((c[0] + sx * lebar * 0.34, c[1] + arah * 0.003, c[2] + tinggi * 0.26), (c[0] + sx * lebar * 0.34, c[1] + arah * 0.0065, c[2] + tinggi * 0.26), 0.0045, "KT_Krom", 8)
        q = Geo().tulisan(teks, (0, 0, 0), tinggi * 0.44, huruf, 0.0015, "-xz" if arah > 0 else "xz", 0.012, lebar * 0.86)
        g.gabung(q, geser=(c[0], c[1] + arah * 0.004, c[2] + tinggi * 0.06))
        q = Geo().tulisan("09 29", (0, 0, 0), tinggi * 0.15, huruf, 0.0015, "-xz" if arah > 0 else "xz", 0.012)
        g.gabung(q, geser=(c[0], c[1] + arah * 0.004, c[2] - tinggi * 0.32))
    elif t == SEMI:
        g.kotak((c[0], c[1] + arah * 0.004, c[2] + tinggi * 0.06), (lebar * 0.64, 0.002, tinggi * 0.22), huruf)
        g.kotak((c[0], c[1] + arah * 0.004, c[2] - tinggi * 0.30), (lebar * 0.22, 0.002, tinggi * 0.10), huruf)


def jok(g, c, lebar=0.5, t=DETAIL, mat="KT_Jok", sandar=14, tinggi=0.6):
    """Jok menghadap +Y, c = titik tengah alas di lantai."""
    x, y, z = c
    r = 0.045 if t == DETAIL else 0.03
    sg = 2 if t == DETAIL else 1
    g.kotak((x, y, z + 0.2), (lebar, 0.5, 0.15), mat, r, sg, (4, 0, 0))
    if t == DETAIL:
        g.kotak((x, y + 0.01, z + 0.268), (lebar * 0.56, 0.38, 0.025), "KT_Jok_Tengah", 0.01, 1, (4, 0, 0))
    R = putar(sandar, 0, 0)
    q = Geo().kotak((0, 0, tinggi / 2), (lebar * 0.96, 0.13, tinggi), mat, r, sg)
    if t == DETAIL:
        q.kotak((0, 0.056, tinggi * 0.48), (lebar * 0.52, 0.026, tinggi * 0.72), "KT_Jok_Tengah", 0.01, 1)
        for sx in (-1, 1):
            q.silinder((sx * 0.075, 0.0, tinggi - 0.02), (sx * 0.075, 0.0, tinggi + 0.05), 0.007, "KT_Krom", 8)
    q.kotak((0, 0.0, tinggi + 0.1), (lebar * 0.52, 0.09, 0.17), mat, 0.035, sg)
    g.gabung(q, R, (x, y - 0.24, z + 0.24))
    g.kotak((x, y, z + 0.07), (lebar * 0.8, 0.42, 0.12), "KT_Interior")


def setir(g, c, r=0.185, miring=24, t=DETAIL):
    n = pilih(t, 10, 16, 32)
    a = np.linspace(0, TAU, n, endpoint=False)
    q = Geo().pipa(np.c_[np.cos(a) * r, np.zeros(n), np.sin(a) * r], 0.014, "KT_Interior", 6 if t < DETAIL else 10, tutup=True, atas=(0, 1, 0))
    q.kotak((0, 0.02, 0), (0.11, 0.05, 0.1), "KT_Interior", 0.02)
    for s in ((-r, 0), (r, 0), (0, -r)):
        q.batang((0, 0.012, 0), (s[0], 0, s[1]), 0.03, 0.012, "KT_Baja" if t == DETAIL and s[1] < 0 else "KT_Interior", atas=(0, 1, 0))
    if t == DETAIL:
        q.bubut([(0.028, -0.008), (0.028, -0.002), (0.022, -0.002), (0.022, -0.008)], "KT_Krom", 18, (0, -0.002, 0), (0, 1, 0))
        for sx in (-1, 1):
            q.silinder((sx * 0.04, 0.07, 0.01), (sx * 0.145, 0.07, 0.02), 0.008, "KT_Plastik", 6)
    q.silinder((0, 0.02, 0), (0, 0.4, 0), 0.02, "KT_Interior", 8)
    g.gabung(q, putar(-miring, 0, 0), c)


def x_belok(roda, sudut):
    """Setengah lebar ruang bebas di antara roda depan saat setir penuh (m)."""
    a = math.radians(sudut)
    x = roda["jejak"] / 2 - roda["lebar"] / 2 * math.cos(a) - roda["r"] * math.sin(a) - 0.02
    return min(x, roda["jejak"] / 2 - roda["lebar"] / 2 - 0.05)


def spion(g, c, t, mat="KT_Cat", s=(0.2, 0.09, 0.135)):
    """Kaca spion kanan (sisi +X); cermin menghadap -Y."""
    if t == SEDERHANA:
        g.kotak(c, s, mat, 0.02, lancip=(0.85, 0.8))
        g.balok((c[0] - s[0] * 0.5 - 0.10, c[1] - 0.02, c[2] - s[2] * 0.42), (c[0], c[1] + 0.02, c[2] - s[2] * 0.12), mat)  # lengan ke badan
        return
    x, y, z = c
    n, m = pilih(t, 6, 14, 22), pilih(t, 3, 6, 9)
    q = Geo().bola((0, 0, 0), 1, mat, n, m)
    V = q.rakit().V[0]
    # telur kotak: superelips, bagian belakang dipotong rata untuk cermin
    V = np.sign(V) * np.abs(V) ** 0.72 * (A(*s) / 2)
    V[:, 1] = np.maximum(V[:, 1], -s[1] * 0.28)
    V[:, 0] *= 1 - 0.18 * (V[:, 2] < 0) * np.abs(V[:, 2]) / (s[2] / 2)
    q.V[0] = V
    g.gabung(q, putar(0, 0, -8), c)
    p = bulat(kotak2(s[0] * 0.84, s[2] * 0.8), 0.035, 4)
    k = Geo().lempeng(p, -s[1] * 0.28 - 0.002, -s[1] * 0.28 - 0.004, "KT_Krom", "xz")
    g.gabung(k, putar(0, 0, -8), c)
    if t == DETAIL:
        g.kotak((x + s[0] * 0.04, y + s[1] * 0.36, z - s[2] * 0.04), (s[0] * 0.56, 0.014, 0.012), "KT_Lampu_Sein", 0.004, R=(0, 0, -8))
    g.batang((x - s[0] * 0.3, y + 0.01, z - s[2] * 0.3), (x - s[0] * 0.75 - (0.16 if s[2] > 0.3 else 0), y + 0.015, z - s[2] * 0.62), 0.05, 0.035, "KT_Plastik", 0.008)


def gagang(g, c, t, mat="KT_Cat", panjang=0.2, arah=(0, 1, 0)):
    """Gagang pintu di sisi +X beserta cekungannya."""
    x, y, z = c
    if t == SEMI:
        g.kotak((x + 0.012, y, z), (0.02, panjang, 0.024), mat, 0.008)
        return
    P = kurva([(x - 0.006, y - panjang / 2, z), (x + 0.024, y - panjang * 0.4, z), (x + 0.032, y, z + 0.002), (x + 0.024, y + panjang * 0.4, z), (x - 0.006, y + panjang / 2, z)], 4)
    lk = [(math.cos(a) * 0.009, math.sin(a) * 0.017) for a in np.linspace(0, TAU, 10, endpoint=False)]
    g.sapu(lk, P, mat, tegak=True)
    if t == DETAIL and mat == "KT_Cat":
        g.kotak((x + 0.034, y, z + 0.006), (0.004, panjang * 0.68, 0.007), "KT_Krom", 0.002)
    # cekungan jari di belakang gagang
    c = Geo().bola((0, 0, 0), (0.004, panjang * 0.36, 0.036), "KT_Cat_Dalam", 18, 6)
    g.gabung(c, geser=(x + 0.0005, y, z))


def penghapus(g, titik, t, r=0.006):
    """Lengan penghapus kaca aero: pangkal engsel, lengan pipih, bilah karet tipis."""
    p = np.asarray(titik, float)
    if t == DETAIL and len(p) >= 2:
        g.silinder(p[0] - [0, 0.008, 0.006], p[0] + [0, 0.006, 0.006], 0.014, "KT_Plastik", 10)
        g.pipa(p, r * 0.85, "KT_Plastik", 6)
        m = (p[0] + p[-1]) * 0.5
        a_b, b_b = p[0] * 0.25 + m * 0.75, p[-1]
        g.batang(a_b - [0, 0.004, 0.002], b_b - [0, 0.004, 0.002], 0.010, 0.018, "KT_Karet", 0.002, atas=(0, 1, 0))
    else:
        g.pipa(p, r, "KT_Plastik", 6)


def spoiler(g, o, y, z, w, panjang=0.15, tebal=0.032, turun=0.03, t=DETAIL, mat="KT_Cat"):
    """Sirip di ujung belakang atap: pangkal menempel di (y, z), menjorok ke belakang. w = setengah lebar."""
    n, P = pilih(t, 3, 7, 13), []
    for x in np.linspace(0, w, n):
        f = (x / w) ** 2
        y0, z0, l = y + 0.02 * f, z - 0.045 * f, panjang * (1 - 0.3 * f ** 3)
        pr = [(0.05, 0.004), (0, 0.006), (-l * 0.5, 0.002), (-l * 0.94, -turun * 0.6), (-l, -turun), (-l * 0.96, -turun - tebal * 0.5), (-l * 0.5, -tebal), (0, -tebal * 1.1), (0.05, -tebal * 0.8)]
        P.append([(x, y0 + a, z0 + b) for a, b in pr])
    q = Geo().kisi(np.array(P), mat, tutup_v=True, balik=True)
    q.tambah(P[-1], [tuple(range(len(P[-1])))], mat)
    g.gabung(q)
