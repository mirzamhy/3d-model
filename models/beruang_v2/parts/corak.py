"""Peta bulu grizzly: arah tumbuh, panjang, warna pangkal dan ujung. Dipakai tekstur kulit dan lembar bulu supaya keduanya cocok."""
import numpy as np

import tubuh
from raster import derau, fbm

L = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1)
S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(L(a, b, x))


def letak(p):
    """f, z, |x|, s dan v kepala, serta seberapa 'kepala' titik itu (0..1)."""
    s, v, _ = tubuh.sv(p)
    return -p[:, 1], p[:, 2], np.abs(p[:, 0]), s, v, S(.44, .33, s) * S(-.30, -.24, v)


def telinga(p):
    q = np.abs(p * [1, 0, 0]) + p * [0, 1, 1]
    d = np.linalg.norm(q - tubuh.P(*tubuh.TELINGA), axis=1)
    atas = (q - tubuh.P(*tubuh.TELINGA)) @ tubuh.unit(tubuh.P(*tubuh.TEL_ATAS))
    return S(.080, .064, d) * S(-.034, -.010, atas), atas


def perut(p):
    """Dada bawah dan perut: meregang saat berdiri, jadi bulunya dirapatkan dan kulitnya digelapkan."""
    f, z = -p[:, 1], p[:, 2]
    return S(-.66, -.54, f) * S(.50, .40, f) * S(.74, .62, z) * S(.22, .28, z)


def hidung(p, dalam=.023):
    """1 di bantalan hidung yang gundul."""
    s, v, x = tubuh.sv(p)
    r = ((x / .0365) ** 2.4 + (np.abs(v - .010) / np.where(v > .010, .0290, .0300)) ** 2.4) ** (1 / 2.4)
    return S(1.03, .97, r) * S(dalam + .003, dalam, s) * (v > -.2)


def lubang(p):
    """1 di dalam lubang hidung."""
    s, v, x = tubuh.sv(p)
    return np.exp(-(((x - .0180) / .0068) ** 2 + ((v - .007) / .0066) ** 2)) * S(.020, .012, s) * (v > -.2)


def mulut_dalam(p):
    """(rongga, lidah): 1 di langit-langit, gusi, dan lidah."""
    s, v, x = tubuh.sv(p)
    a = tubuh.sudut_mulut(s, v)
    st, vt = tubuh.putar_rahang(s, v, -tubuh.BUKA)      # koordinat rahang pada posisi tertutup
    bawah = a > 17
    w = tubuh.lebar_mulut(np.where(bawah, st, s))
    dalam = S(1.06, .94, x / w)
    atas_ = dalam * S(-.004, .000, tubuh.bibir(s) + .016 - v) * ~bawah
    bawah_ = dalam * S(-.004, .000, vt - tubuh.bibir(st) + .020) * bawah
    r = np.where(bawah, bawah_, atas_) * (s > .006) * S(.200, .185, s) * (np.abs(a) < 60) * (v > -.3) * (x < .06)
    lid = S(.031, .027, x) * S(.034, .040, st) * S(-.016, -.009, vt - tubuh.bibir(st)) * bawah
    return r, r * lid


def mulut(p):
    """1 di bibir gelap: pinggir atas dan bawah mulut."""
    s, v, x = tubuh.sv(p)
    a = tubuh.sudut_mulut(s, v)
    st, vt = tubuh.putar_rahang(s, v, -tubuh.BUKA)
    atas_ = np.exp(-((v - tubuh.bibir(s) + .001) / .0062) ** 2) * S(.150, .135, s) * (a <= 17)
    bawah_ = np.exp(-((vt - tubuh.bibir(st) + .003) / .0060) ** 2) * S(.150, .135, st) * (a > 17)
    sudut = np.exp(-((s - .138) / .016) ** 2 - ((a - 17) / 13) ** 2)
    return np.clip(atas_ + bawah_ + sudut, 0, 1) * (s > -.004) * (v > -.3) * (np.abs(a) < 60) * (x > -1)


def mata(p):
    s, v, x = tubuh.sv(p)
    return s - tubuh.MATA[0], v - tubuh.MATA[1], (x > .03) & (v > -.2)


def garis_mata(p, tebal):
    """1 di garis kelopak yang tertutup."""
    a, b, m = mata(p)
    return np.exp(-((b - tubuh.lipat(a)) / tebal) ** 2) * S(.0235, .0195, np.abs(a)) * m


def panjang(p):
    """Panjang bulu (satuan kerja). Pendek relatif terhadap badan: itu yang membuat beruang terbaca besar."""
    f, z, x, s, v, kep = letak(p)
    badan = .054 + .018 * S(.02, .28, f) * S(.85, 1.02, z) + .022 * S(.56, .42, z) * S(.34, .40, z) + .014 * S(.42, .58, f)
    badan = badan + .006 * S(-.68, -.84, f)
    kaki = np.interp(z, [.02, .07, .13, .22, .40, .60], [.011, .018, .031, .046, .056, .058])
    k = S(.50, .38, z)
    h = badan * (1 - k) + kaki * k
    jari = S(.42, .47, f) + S(-.47, -.43, f) * S(-.10, -.2, f)
    h = h * (1 - S(.11, .07, z) * np.clip(jari, 0, 1) * .35)
    muka = np.interp(s, [.02, .05, .10, .14, .18, .24, .32, .42], [.0060, .0080, .0115, .0150, .0200, .0320, .046, .058])
    muka = muka * (1 + .55 * S(.02, -.06, v) * S(.15, .23, s)) * (1 - .25 * S(.06, .11, v) * S(.34, .22, s))
    h = h * (1 - kep) + muka * kep
    a, b, m = mata(p)
    h = np.where(m, h * (.34 + .66 * S(.012, .040, np.hypot(a, b * 1.3))), h)
    t, atas = telinga(p)
    return h * (1 - t) + (.015 + .011 * S(.0, .050, atas)) * t


def arah(p, N=None):
    """Arah tumbuh bulu (vektor dunia); dirapatkan ke bidang kulit bila N diberikan."""
    f, z, x, s, v, kep = letak(p)
    turun = S(.12, .34, x) + .25
    d = np.stack([np.sign(p[:, 0]) * .15 * S(.8, 1.0, z), np.full_like(f, .85), -.75 * turun], 1)
    kaki = S(.62, .42, z)[:, None]
    d = d * (1 - kaki) + np.stack([0 * f, .22 + 0 * f, -1.0 + 0 * f], 1) * kaki
    dada = (S(.42, .56, f) * S(.80, .66, z) * (1 - kaki[:, 0]))[:, None]
    d = d * (1 - dada) + np.array((0, .30, -1.0)) * dada
    perut = (S(.50, .42, z) * S(.20, .10, x) * S(.24, .30, z))[:, None]
    d = d * (1 - perut) + np.array((0, .9, -.55)) * perut
    # punggung telapak: bulu maju ke jari
    tel = (S(.125, .075, z))[:, None]
    d = d * (1 - tel) + np.array((0, -1.0, -.35)) * tel
    bl = np.stack([np.sign(p[:, 0]) * (.10 + .5 * S(.10, .30, s)), .9 + 0 * f, .30 - 1.1 * S(.04, -.08, v)], 1)
    d = d * (1 - kep[:, None]) + bl * kep[:, None]
    t, _ = telinga(p)
    u = tubuh.unit(tubuh.P(*tubuh.TEL_ATAS))
    ut = np.stack([np.sign(p[:, 0]) * u[0], np.full_like(f, u[1]), np.full_like(f, u[2])], 1)
    d = d * (1 - t[:, None]) + ut * t[:, None]
    if N is not None:
        d = d - N * (d * N).sum(1)[:, None]
    return d / (np.linalg.norm(d, axis=1)[:, None] + 1e-9)


GELAP, SEDANG, TERANG, PIRANG = (np.array(c) for c in ((.0150, .0088, .0055), (.046, .0262, .0148), (.098, .058, .033), (.215, .140, .082)))


def warna(p):
    """(pangkal, ujung) linear RGB. Pangkal dan ujung dibuat dekat: beda yang tajam membuat bulu terbaca sebagai duri."""
    f, z, x, s, v, kep = letak(p)
    n1, n2 = fbm(p * 3.2, 4, 11), fbm(p * 9, 3, 21)
    atas = S(.42, 1.0, z + .14 * (n1 - .5))
    kaki = S(.54, .26, z + .12 * (n1 - .5))
    g = np.clip(.18 + .72 * atas + .50 * (n1 - .5) + .28 * (n2 - .5), 0, 1)[:, None]
    c = GELAP * (1 - g) + SEDANG * 1.05 * g
    # semburat keperakan khas grizzly di punuk, bahu, dan punggung atas
    perak = np.clip(np.exp(-((f - .28) / .24) ** 2) * S(.72, 1.02, z) + .45 * S(.90, 1.10, z), 0, 1) * S(.22, .62, n2)
    c = c + (TERANG - c) * (.42 * perak)[:, None]
    c = c + (GELAP * .9 - c) * (.90 * kaki)[:, None]
    ujung_k = np.clip(.12 + .20 * S(.55, .95, z) + .50 * perak + .14 * (n2 - .5), .04, .8) * (1 - .85 * kaki)
    u = c * 1.12 + (PIRANG - c) * (ujung_k * .50)[:, None]
    # muka: cokelat tua, moncong sedikit lebih terang, gelap di sekitar mata dan alis
    muka = SEDANG * .80 + (TERANG * .95 - SEDANG * .80) * np.clip(.40 * S(.34, .20, s) + .20 * S(.04, .12, v) + .5 * (n2 - .5), 0, 1)[:, None]
    muka = muka + (np.array((.128, .080, .048)) - muka) * (.62 * S(.128, .080, s) * S(-.20, -.02, v))[:, None]
    a, b, m = mata(p)
    ling = np.exp(-(((a + .010) / .038) ** 2 + ((b + .001) / .026) ** 2)) * m
    muka = muka * (1 - .84 * ling)[:, None]
    muka = muka * (1 - .50 * S(-.06, -.12, v) * S(.06, .14, s))[:, None]
    c = c * (1 - kep[:, None]) + muka * kep[:, None]
    um = muka * 1.06 + (PIRANG - muka) * (.10 + .14 * S(.14, .28, s))[:, None] * (1 - .85 * ling)[:, None]
    u = u * (1 - kep[:, None]) + um * kep[:, None]
    t, at = telinga(p)
    ct = SEDANG * .80 + 0 * c
    c = c * (1 - t[:, None]) + ct * t[:, None]
    ut = ct + (PIRANG * .6 - ct) * (.12 + .30 * S(.020, .056, at))[:, None]
    u = u * (1 - t[:, None]) + ut * t[:, None]
    return c, u
