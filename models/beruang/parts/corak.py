"""Peta bulu grizzly: arah tumbuh, panjang, warna pangkal dan ujung. Dipakai tekstur kulit dan lembar bulu supaya keduanya cocok."""
import numpy as np

import tubuh
from raster import derau, fbm

L = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1)
S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(L(a, b, x))


def letak(p):
    """f, z, |x|, s dan v kepala, serta seberapa 'kepala' titik itu (0..1)."""
    f, z, x = -p[:, 1], p[:, 2], np.abs(p[:, 0])
    q = np.stack([f, z], 1) - tubuh.HIDUNG
    s, v = q @ tubuh.HD, q @ tubuh.HN
    kepala = S(.44, .33, s) * S(.52, .60, z)
    return f, z, x, s, v, kepala


def telinga(p):
    q = p * [1, 1, 1]
    q = np.abs(q * [1, 0, 0]) + q * [0, 1, 1]
    d = np.linalg.norm(q - tubuh.P(*tubuh.TELINGA), axis=1)
    atas = (q - tubuh.P(*tubuh.TELINGA)) @ tubuh.unit(tubuh.P(*tubuh.TEL_ATAS))
    return S(.080, .066, d) * S(-.040, -.012, atas), atas


def hidung(p):
    """1 di bantalan hidung yang gundul."""
    f, z, x, s, v, _ = letak(p)
    r = ((x / .036) ** 2.6 + (np.abs(v - .003) / np.where(v > .003, .034, .027)) ** 2.6) ** (1 / 2.6)
    return S(1.03, .97, r) * S(.041, .038, s) * (z > .5)


def lubang(p):
    """1 di dalam lubang hidung."""
    f, z, x, s, v, _ = letak(p)
    return np.exp(-(((x - .0175) / .0062) ** 2 + ((v + .004) / .0058) ** 2)) * S(.034, .026, s) * (z > .5)


def mulut(p):
    """1 di bibir gelap sekitar celah mulut."""
    f, z, x, s, v, _ = letak(p)
    garis = np.interp(s, [.018, .036, .060, .088, .112], [-.040, -.047, -.053, -.053, -.043])
    return np.exp(-((v - garis) / .0048) ** 2) * S(.125, .108, s) * (z > .5) * (s > .008)


def mata(p):
    f, z, x, s, v, _ = letak(p)
    a, b = s - tubuh.MATA[0], v - tubuh.MATA[1]
    return a, b, (z > .5) & (x > .03)


def garis_mata(p, tebal):
    """1 di garis kelopak yang tertutup."""
    a, b, m = mata(p)
    return np.exp(-((b - tubuh.lipat(a)) / tebal) ** 2) * S(.0235, .0195, np.abs(a)) * m


def panjang(p):
    f, z, x, s, v, kep = letak(p)
    badan = .062 + .020 * S(.05, .30, f) * S(.80, .98, z) + .022 * S(.56, .44, z) * S(.36, .42, z) + .010 * S(.45, .60, f)
    badan = badan + .012 * S(-.55, -.72, f)
    kaki = np.interp(z, [.02, .06, .12, .22, .40, .60], [.012, .020, .036, .050, .064, .068])
    k = S(.50, .38, z)
    h = badan * (1 - k) + kaki * k
    jari = S(.40, .44, f) + S(-.38, -.34, f) * S(-.10, -.2, f)
    h = h * (1 - S(.09, .06, z) * np.clip(jari, 0, 1) * .35)
    muka = np.interp(s, [.02, .05, .10, .14, .18, .24, .32, .42], [.0060, .0085, .0125, .0170, .0230, .0340, .046, .064])
    muka = muka * (1 + .45 * S(.02, -.06, v) * S(.12, .20, s)) * (1 - .30 * S(.06, .11, v) * S(.34, .22, s))
    h = h * (1 - kep) + muka * kep
    a, b, m = mata(p)
    h = np.where(m, h * (.34 + .66 * S(.012, .040, np.hypot(a, b * 1.3))), h)
    t, atas = telinga(p)
    return h * (1 - t) + (.016 + .008 * S(.0, .055, atas)) * t


def arah(p, N=None):
    """Arah tumbuh bulu (vektor dunia); dirapatkan ke bidang kulit bila N diberikan."""
    f, z, x, s, v, kep = letak(p)
    turun = S(.10, .27, x) + .25
    d = np.stack([np.sign(p[:, 0]) * .15 * S(.8, 1.0, z), np.full_like(f, .85), -.75 * turun], 1)
    kaki = S(.62, .42, z)[:, None]
    d = d * (1 - kaki) + np.stack([0 * f, .22 + 0 * f, -1.0 + 0 * f], 1) * kaki
    dada = (S(.38, .52, f) * S(.80, .66, z) * (1 - kaki[:, 0]))[:, None]
    d = d * (1 - dada) + np.array((0, .30, -1.0)) * dada
    perut = (S(.50, .42, z) * S(.20, .10, x) * S(.24, .30, z))[:, None]
    d = d * (1 - perut) + np.array((0, .9, -.55)) * perut
    # punggung telapak: bulu maju ke jari
    tel = (S(.105, .060, z))[:, None]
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


GELAP, SEDANG, TERANG, PIRANG = (np.array(c) for c in ((.0165, .0092, .0055), (.056, .031, .017), (.132, .077, .042), (.37, .245, .140)))


def warna(p):
    """(pangkal, ujung) linear RGB."""
    f, z, x, s, v, kep = letak(p)
    n1, n2 = fbm(p * 4.2, 4, 11), fbm(p * 15, 3, 21)
    atas = S(.42, .95, z + .12 * (n1 - .5))
    kaki = S(.52, .26, z + .10 * (n1 - .5))
    g = np.clip(.25 + .75 * atas + .55 * (n1 - .5) + .45 * (n2 - .5), 0, 1)[:, None]
    c = GELAP * (1 - g) + SEDANG * 1.15 * g
    # punuk dan leher lebih gelap; jalur keemasan di belakang bahu
    punuk = np.exp(-((f - .30) / .10) ** 2) * S(.90, 1.04, z)
    c = c * (1 - .45 * punuk[:, None])
    emas = np.exp(-((f - .08 + .12 * (z - .7)) / .11) ** 2) * S(.50, .72, z) * S(1.10, .98, z) * S(.25, .6, n2 + .2)
    c = c + (TERANG - c) * (.55 * emas)[:, None]
    c = c + (GELAP - c) * (.92 * kaki)[:, None]
    ujung_k = np.clip(.16 + .34 * S(.55, .95, z) + .45 * emas + .22 * (n2 - .5) + .10 * S(.35, .5, f) - .10 * punuk, .04, .85) * (1 - .82 * kaki)
    u = c + (PIRANG - c) * (ujung_k * .55)[:, None]
    # muka: cokelat keemasan, moncong lebih terang, gelap sekitar mata dan dekat bibir
    muka = SEDANG * .9 + (TERANG * 1.05 - SEDANG * .9) * np.clip(.62 * S(.34, .16, s) + .25 * S(.02, .10, v) + .5 * (n2 - .5), 0, 1)[:, None]
    muka = muka + (np.array((.200, .130, .080)) - muka) * (.70 * S(.135, .085, s))[:, None]
    a, b, m = mata(p)
    ling = np.exp(-(((a + .008) / .034) ** 2 + ((b + .005) / .023) ** 2)) * m
    muka = muka * (1 - .86 * ling)[:, None]
    muka = muka * (1 - .45 * S(-.045, -.085, v) * S(.05, .10, s))[:, None]
    c = c * (1 - kep[:, None]) + muka * kep[:, None]
    um = muka + (PIRANG - muka) * (.20 + .22 * S(.12, .24, s))[:, None] * (1 - .8 * ling)[:, None]
    u = u * (1 - kep[:, None]) + um * kep[:, None]
    t, at = telinga(p)
    ct = SEDANG * 1.05 + 0 * c
    c = c * (1 - t[:, None]) + ct * t[:, None]
    ut = ct + (PIRANG * .75 - ct) * (.25 + .50 * S(.020, .060, at))[:, None]
    u = u * (1 - t[:, None]) + ut * t[:, None]
    return c, u
