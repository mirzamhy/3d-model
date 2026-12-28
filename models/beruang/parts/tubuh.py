"""Anatomi grizzly sebagai medan jarak (kulit, tanpa tebal bulu). Titik ditulis (f, z, x): f = maju, z = atas, x = kiri.

Angka dibaca dari foto acuan berkisi (lihat README). Skala: punuk berbulu 1,15 m dari tanah, di dalam rentang 0,90-1,50 m
untuk beruang cokelat. Panjang moncong ke ujung ekor 1,80 m. Hanya sisi kiri yang ditulis; sisi kanan cermin."""
import os
import sys

import numpy as np

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "kuda_perang", "parts"))
from bentuk import P, PP, Bump, Chain, Ellipsoid, Field, Ridge, Sweep, basis, spline, unit  # noqa: E402

ATAS, DEPAN = P(0, 1), P(1, 0)

# ---- kepala: s = jarak mundur dari ujung hidung, v = naik. Dibaca dari foto profil, 0,574 mm per satuan foto.
HIDUNG = np.array((.985, .755))
MIRING = np.radians(7)
HD = np.array((-np.cos(MIRING), np.sin(MIRING)))
HN = np.array((np.sin(MIRING), np.cos(MIRING)))


def K(s, v, x=0.0):
    q = HIDUNG + HD * s + HN * v
    return (q[0], q[1], x)


def torso():
    # f, atas, bawah, setengah lebar, eksponen
    r = [(-.770, .735, .690, .012, 2.0), (-.755, .82, .61, .075, 2.0), (-.70, .905, .52, .150, 2.0), (-.60, .975, .455, .212, 2.1),
         (-.46, 1.025, .415, .258, 2.15), (-.30, 1.055, .392, .288, 2.2), (-.14, 1.062, .388, .300, 2.2), (.02, 1.045, .402, .292, 2.2),
         (.16, 1.035, .425, .262, 2.15), (.30, 1.040, .455, .225, 2.1), (.42, 1.000, .500, .190, 2.1), (.51, .930, .560, .145, 2.0),
         (.565, .860, .640, .085, 2.0), (.590, .775, .725, .012, 2.0)]
    rows = []
    for f, a, b, w, n in r:
        c = b + .48 * (a - b)
        rows.append((f, c, 0, w, w, a - c, c - b, n))
    return Sweep(rows, ATAS, k=0.0, n=90)


def leher():
    rows = [(.30, .800, 0, .190, .190, .235, .230, 2.0), (.42, .815, 0, .182, .182, .222, .205, 2.0), (.53, .832, 0, .168, .168, .190, .188, 2.0),
            (.62, .850, 0, .150, .150, .152, .172, 2.0), (.70, .858, 0, .128, .128, .118, .145, 2.0), (.76, .858, 0, .095, .095, .085, .105, 2.0)]
    return Sweep(rows, P(-.1, 1), k=.09, n=70)


def kepala():
    # s, tepi atas, tepi bawah, setengah lebar, eksponen
    r = [(.000, .012, -.022, .016, 2.0), (.012, .023, -.040, .033, 2.1), (.032, .029, -.062, .042, 2.3), (.060, .040, -.077, .052, 2.4),
         (.090, .052, -.086, .061, 2.4), (.115, .068, -.094, .073, 2.3), (.140, .090, -.102, .086, 2.2), (.170, .109, -.110, .097, 2.15),
         (.205, .126, -.115, .104, 2.1), (.250, .143, -.116, .113, 2.1), (.300, .152, -.110, .113, 2.05), (.350, .146, -.092, .098, 2.0),
         (.395, .120, -.060, .066, 2.0), (.420, .070, -.010, .015, 2.0)]
    rows = []
    for s, a, b, w, n in r:
        c = b + .48 * (a - b)
        rows.append((*K(s, c), w, w, a - c, c - b, n))
    return Sweep(rows, P(*HN), k=.055, n=90)


def kaki_depan():
    rows = [(.315, .84, .150, .080, .09, .13, .14, 2.0), (.335, .72, .185, .090, .085, .145, .145, 2.0), (.345, .60, .192, .088, .078, .130, .138, 2.0),
            (.335, .49, .186, .081, .072, .108, .122, 2.0), (.335, .38, .178, .072, .064, .088, .098, 2.0), (.340, .28, .171, .063, .057, .072, .079, 2.05),
            (.345, .19, .166, .057, .053, .063, .066, 2.1), (.352, .12, .164, .057, .055, .062, .061, 2.1), (.366, .065, .164, .063, .060, .066, .066, 2.1)]
    return Sweep(rows, DEPAN, k=.055, both=True, n=90)


def kaki_belakang():
    rows = [(-.545, .82, .135, .10, .10, .17, .17, 2.0), (-.545, .70, .168, .108, .10, .195, .195, 2.0), (-.525, .58, .186, .104, .092, .180, .195, 2.0),
            (-.505, .47, .190, .092, .082, .145, .170, 2.0), (-.512, .37, .184, .076, .069, .108, .128, 2.0), (-.535, .27, .176, .063, .058, .083, .094, 2.05),
            (-.553, .18, .170, .056, .053, .070, .074, 2.1), (-.555, .11, .167, .055, .053, .068, .066, 2.1), (-.545, .055, .166, .055, .053, .066, .060, 2.1)]
    return Sweep(rows, DEPAN, k=.06, both=True, n=90)


# jari: geser x dari sumbu kaki, f ujung, jari-jari. Jari ke-1 (dalam) paling kecil.
JARI_D = [(-.064, .428, .0170), (-.034, .456, .0195), (.000, .466, .0205), (.034, .459, .0200), (.064, .434, .0190)]
JARI_B = [(-.052, -.336, .0155), (-.028, -.314, .0180), (.000, -.307, .0185), (.028, -.313, .0180), (.053, -.333, .0165)]
SUMBU_D, SUMBU_B = .166, .168


def telapak():
    L = [
        # depan: bantalan lebar, tumit kecil
        ell((.392, .046, SUMBU_D), (.066, .036, .074), None, .035), ell((.330, .036, SUMBU_D + .012), (.040, .030, .042), None, .035),
        # belakang: telapak panjang sampai tumit
        Chain(PP([(-.560, .046, .166), (-.480, .044, .167), (-.400, .043, SUMBU_B)]), (.046, .050, .052), None, .045, True),
        ell((-.385, .040, SUMBU_B), (.066, .032, .064), None, .035),
    ]
    for J, x0, mundur in ((JARI_D, SUMBU_D, .052), (JARI_B, SUMBU_B, .050)):
        for dx, f, r in J:
            L.append(Chain(PP([(f - mundur, .054, x0 + dx * .90), (f - mundur * .4, .046, x0 + dx * .98), (f, r - .001, x0 + dx)]), (r * 1.0, r * 1.05, r), None, .010, True))
    return L


def ell(c, r, ax=None, k=.05, both=True):
    """r mengikuti sumbu ax; tanpa ax urutannya (maju, atas, samping)."""
    return Ellipsoid(P(*c), r, None, k, both, basis(*(ax or ((1, 0, 0), (0, 1, 0)))))


hd, hn = (HD[0], HD[1], 0), (HN[0], HN[1], 0)
TELINGA = K(.318, .172, .112)          # tengah daun telinga
TEL_ATAS, TEL_SAMPING = (-.18, .86, .48), (-.42, -.42, .80)


def otot():
    return [
        # punuk: otot rhomboid di atas tulang belikat
        Chain(PP([(.10, .985), (.22, 1.018), (.32, 1.028), (.42, .985)]), (.050, .070, .072, .055), None, .11),
        # belikat, deltoid, trisep, ujung bahu
        ell((.300, .905, .135), (.200, .110, .078), ((-.30, .95, -.18), (.95, .30, 0)), .08),
        ell((.235, .700, .195), (.165, .115, .070), ((-.62, .78, 0), (.78, .62, 0)), .07),
        ell((.420, .720, .160), (.140, .085, .080), ((.55, -.83, -.1), (.83, .55, 0)), .08),
        # dada
        ell((.480, .640, .070), (.115, .100, .095), ((.2, .98, 0), (.98, -.2, 0)), .08),
        # lengan bawah
        ell((.372, .420, .190), (.115, .055, .052), ((-.05, -.99, 0), (.99, -.05, 0)), .04),
        ell((.288, .420, .184), (.115, .055, .052), ((.12, -.99, 0), (.99, .12, 0)), .04),
        # pinggul, paha, lutut, betis
        ell((-.470, .880, .140), (.185, .115, .120), ((.9, .1, .1), (0, 1, 0)), .08),
        ell((-.600, .680, .175), (.200, .130, .100), ((-.10, -.99, 0), (.99, -.10, 0)), .08),
        ell((-.415, .560, .195), (.155, .100, .075), ((.25, -.96, 0), (.96, .25, 0)), .07),
        ell((-.585, .365, .180), (.130, .055, .055), ((-.12, -.99, 0), (.99, -.12, 0)), .045),
        # tumit
        ell((-.598, .110, .166), (.034, .055, .040), None, .035),
        # perut menggantung
        ell((-.130, .530, 0), (.340, .155, .235), None, .12, False),
        # ekor pendek
        Chain(PP([(-.740, .790), (-.785, .745), (-.800, .690)]), (.030, .026, .016), None, .035),
        # otot rahang (masseter) dan pelipis
        ell(K(.225, -.020, .078), (.085, .078, .052), (hd, hn), .045), ell(K(.262, .098, .060), (.080, .052, .050), (hd, hn), .045),
        # tulang alis, pangkal hidung, bibir atas, dagu
        ell(K(.150, .074, .044), (.034, .022, .026), (hd, hn), .030),
        ell(K(.050, -.026, .024), (.040, .032, .026), (hd, hn), .022), ell(K(.040, -.066, .008), (.032, .016, .026), (hd, hn), .016),
        # telinga bulat
        ell(TELINGA, (.064, .054, .0220), (TEL_ATAS, TEL_SAMPING), .024),
    ]


class Garis:
    """Garis alur/tonjolan yang titiknya nanti ditempelkan ke kulit dasar."""

    def __init__(self, rows, r, h, n=14):
        self.p = spline(PP(rows), n)
        self.r, self.h = np.full(n, r), h * np.sin(np.linspace(0, np.pi, n)) ** .5


MATA = (.145, .055, .060)              # s, v, x


def lipat(a):
    """Tinggi garis kelopak terpejam relatif ke tengah mata, a = jarak mundur dari tengah mata."""
    return np.interp(a, [-.021, -.012, 0, .012, .020], [-.011, -.0095, -.0075, -.0035, .002])


def halus():
    B = lambda c, r, h, ax=None, both=False: Bump(P(*c), r, h, None, both, None if ax is None else basis(*ax))
    k = lambda rows, r, h: Garis([K(*q) for q in rows], r, h)
    normal_tel = np.cross(unit(P(*TEL_ATAS)), unit(P(*TEL_SAMPING)))
    normal_tel *= np.sign(-normal_tel[1])                      # menghadap depan
    c = P(*TELINGA) + normal_tel * .016 + unit(P(*TEL_ATAS)) * .002
    es, ev, ex = MATA
    return [
        Bump(c, (.037, .030, .017), -.0165, None, False, basis(TEL_ATAS, TEL_SAMPING)),  # mangkuk telinga
        # batas otot besar
        Garis([(.13, .95, .22), (.13, .80, .27), (.17, .62, .27), (.24, .50, .24)], .035, -.012),
        Garis([(.36, .98, .13), (.45, .86, .18), (.49, .73, .17)], .032, -.009),
        Garis([(-.32, .92, .27), (-.30, .74, .30), (-.28, .56, .27)], .045, -.015),
        Garis([(-.70, .82, .13), (-.70, .62, .17), (-.63, .45, .18)], .030, -.008),
        # lekuk mata dan pipi
        B(K(es - .012, ev - .020, .058), (.026, .020, .020), -.008, (hd, hn)),
        k([(.115, -.012, .060), (.150, -.004, .080), (.190, .010, .098)], .016, .0018),
        # kelopak terpejam: bantalan bulat, garis lipat, bulu mata, kerut
        B(K(es, ev, ex), (.0150, .0115, .013), .0068, (hd, hn)),
        k([(es - .021, ev - .011, ex), (es - .012, ev - .0095, ex), (es, ev - .0075, ex), (es + .012, ev - .0035, ex), (es + .020, ev + .002, ex)], .0024, -.0062),
        k([(es - .017, ev - .005, ex), (es, ev - .001, ex), (es + .014, ev + .003, ex)], .0034, .0022),
        k([(es - .018, ev + .007, ex), (es, ev + .014, ex), (es + .017, ev + .010, ex)], .0036, -.0022),
        # lubang hidung: corong dalam, celah ke samping luar, dan alur tengah
        B(K(.010, -.004, .0165), (.011, .0075, .0068), -.0150, (hd, hn)),
        k([(.010, -.003, .019), (.017, .001, .027), (.027, .001, .033)], .0040, -.0075),
        k([(-.001, -.006, 0), (.006, -.022, 0), (.016, -.036, 0)], .0026, -.0050),
        # celah mulut
        k([(.018, -.040, 0), (.022, -.041, .014), (.036, -.047, .030), (.060, -.053, .045), (.088, -.053, .054), (.112, -.043, .062)], .0036, -.0100),
        k([(.026, -.033, .018), (.048, -.040, .038), (.082, -.043, .052)], .0070, .0028),
    ]


def medan():
    dasar = [torso(), leher(), kaki_depan(), kaki_belakang(), kepala()] + otot() + telapak()
    detail = halus()
    g = [d for d in detail if isinstance(d, Garis)]
    p = Field(dasar).project(np.concatenate([d.p for d in g]), None, 10, .02)
    potong = np.split(p, np.cumsum([len(d.p) for d in g])[:-1])
    jadi = [Ridge(q, d.r, d.h, None, np.abs(q[:, 0]).min() < 2.5 * d.r[0]) for q, d in zip(potong, g)]
    return Field(dasar + [d for d in detail if not isinstance(d, Garis)] + jadi)


BATAS = (-.40, -1.06, -.03), (.40, .88, 1.17)
