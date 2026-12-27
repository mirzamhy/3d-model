"""Anatomi grizzly jantan besar sebagai medan jarak (kulit, tanpa tebal bulu). Titik ditulis (f, z, x): f = maju, z = atas, x = kiri.

Ditulis dalam satuan kerja; ukuran sebenarnya = satuan x SK (dikalikan saat dirakit). Punuk berbulu 1,19 satuan = 1,45 m.
Proporsi dibaca dari dua foto jantan besar berkisi (lihat README). Mulut dibentuk terbuka BUKA derajat supaya rongganya ada;
rangka menutupnya kembali. Hanya sisi kiri yang ditulis; sisi kanan cermin."""
import os
import sys

import numpy as np

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "kuda_perang", "parts"))
from bentuk import P, PP, Bump, Chain, Ellipsoid, Field, Ridge, Sweep, basis, spline, unit  # noqa: E402

ATAS, DEPAN = P(0, 1), P(1, 0)
SK = 1.22                              # satuan kerja -> meter

# ---- kepala: s = jarak mundur dari ujung hidung, v = naik, x = samping; semuanya dikali KS
KS = 1.34
HIDUNG = np.array((1.075, .640))
MIRING = np.radians(20)
HD = np.array((-np.cos(MIRING), np.sin(MIRING)))
HN = np.array((np.sin(MIRING), np.cos(MIRING)))


def K(s, v, x=0.0):
    q = HIDUNG + (HD * s + HN * v) * KS
    return (q[0], q[1], x * KS)


# ---- rahang bawah: berputar pada engsel ES (s, v). J() memakai koordinat mulut tertutup.
BUKA = 27.0
ES = (.205, -.030)


def putar_rahang(s, v, sudut):
    """Putar titik (s, v) membuka sebesar sudut derajat di sekitar engsel."""
    c, d = np.cos(np.radians(sudut)), np.sin(np.radians(sudut))
    a, b = s - ES[0], v - ES[1]
    return ES[0] + a * c - b * d, ES[1] + b * c + a * d


def J(s, v, x=0.0):
    return K(*putar_rahang(s, v, BUKA), x)


def bibir(s):
    """Tinggi garis bibir (mulut tertutup)."""
    return np.interp(s, [.010, .036, .060, .090, .130], [-.045, -.060, -.067, -.067, -.057])


def lebar_mulut(s):
    """Setengah lebar rongga di antara kedua bibir."""
    return np.interp(s, [.008, .020, .040, .070, .100, .140], [.012, .026, .034, .039, .044, .046])


def sv(p):
    """Titik dunia -> koordinat kepala s, v, |x| (satuan tanpa KS)."""
    q = np.stack([-p[:, 1], p[:, 2]], 1) - HIDUNG
    return q @ HD / KS, q @ HN / KS, np.abs(p[:, 0]) / KS


def sudut_mulut(s, v):
    """Sudut titik di sekitar engsel, derajat: 0 lurus ke depan, positif ke bawah."""
    return np.degrees(np.arctan2(ES[1] - v, ES[0] - s))


def ikut_rahang(p):
    """0..1 seberapa titik kulit ikut rahang bawah."""
    s, v, x = sv(p)
    a = sudut_mulut(s, v)
    t = lambda q: np.clip(q, 0, 1) ** 2 * (3 - 2 * np.clip(q, 0, 1))
    depan = t((a - 13) / 13) * t((.215 - s) / .055)
    return np.where((v > -.32) & (s > -.1) & (a > 0) & (a < 120), depan, 0)


def torso():
    # f, atas, bawah, setengah lebar, eksponen
    r = [(-.86, .77, .71, .020, 2.0), (-.83, .87, .63, .110, 2.0), (-.79, .955, .54, .180, 2.05), (-.71, 1.035, .43, .262, 2.15),
         (-.58, 1.095, .365, .325, 2.2), (-.42, 1.115, .345, .358, 2.25), (-.24, 1.108, .338, .368, 2.25), (-.06, 1.080, .350, .360, 2.25),
         (.10, 1.065, .378, .335, 2.2), (.26, 1.080, .415, .300, 2.15), (.40, 1.050, .455, .258, 2.1), (.51, .980, .510, .200, 2.05),
         (.585, .885, .600, .120, 2.0), (.615, .79, .70, .012, 2.0)]
    rows = []
    for f, a, b, w, n in r:
        c = b + .48 * (a - b)
        rows.append((f, c, 0, w, w, a - c, c - b, n))
    return Sweep(rows, ATAS, k=0.0, n=90)


def leher():
    rows = [(.32, .825, 0, .250, .250, .270, .265, 2.1), (.46, .815, 0, .240, .240, .258, .250, 2.1), (.58, .805, 0, .216, .216, .230, .226, 2.1),
            (.68, .798, 0, .188, .188, .186, .196, 2.0), (.76, .785, 0, .140, .140, .125, .140, 2.0)]
    return Sweep(rows, P(-.1, 1), k=.09, n=70)


def kepala():
    # s, tepi atas, tepi bawah, setengah lebar, eksponen. Bagian bawah di depan s = 0,13 adalah bibir atas.
    r = [(.000, .024, -.024, .026, 2.2), (.010, .038, -.048, .044, 2.4), (.032, .045, -.066, .054, 2.7), (.060, .051, -.071, .061, 2.8),
         (.090, .062, -.071, .071, 2.8), (.115, .078, -.070, .085, 2.6), (.140, .096, -.080, .100, 2.4), (.170, .112, -.100, .112, 2.3),
         (.205, .125, -.116, .121, 2.2), (.250, .137, -.122, .128, 2.15), (.300, .143, -.116, .126, 2.05), (.350, .137, -.096, .110, 2.0),
         (.395, .114, -.062, .074, 2.0), (.420, .070, -.010, .015, 2.0)]
    rows = []
    for s, a, b, w, n in r:
        c = b + .48 * (a - b)
        rows.append((*K(s, c), w * KS, w * KS, (a - c) * KS, (c - b) * KS, n))
    return Sweep(rows, P(*HN), k=.050, n=90)


def rahang():
    """Rahang bawah dengan dagu tebal, ditulis pada posisi tertutup lalu diputar membuka."""
    r = [(.010, -.054, -.074, .020, 2.2), (.019, -.054, -.096, .037, 2.5), (.042, -.063, -.112, .048, 2.7), (.070, -.069, -.116, .054, 2.7),
         (.100, -.068, -.119, .065, 2.5), (.135, -.062, -.122, .082, 2.3), (.175, -.050, -.120, .092, 2.1), (.205, -.042, -.100, .062, 2.0)]
    rows = []
    for s, a, b, w, n in r:
        c = b + .5 * (a - b)
        rows.append((*J(s, c), w * KS, w * KS, (a - c) * KS, (c - b) * KS, n))
    m = MIRING - np.radians(-BUKA)
    return Sweep(rows, P(np.sin(m), np.cos(m)), k=.022, n=70)


def rongga():
    """Alur di langit-langit, di atas rahang bawah, dan tenggorokan. Dipotong dari kepala."""
    L = []
    for T, tanda in ((K, 1), (J, -1)):
        rows = []
        for s in (.020, .040, .070, .100, .140):
            w = lebar_mulut(s) * .92 * KS
            q = T(s, bibir(s) + tanda * (.002 if tanda > 0 else -.001))
            rows.append((*q, w, w, .013 * KS, .013 * KS, 2.6))
        L.append(Sweep(rows, P(*HN), k=.006, n=50, op="cut"))
    m = MIRING + np.radians(BUKA / 2)
    e = Ellipsoid(P(*K(.135, -.078)), np.array((.062, .024, .040)) * KS, None, .012, False, basis((np.cos(m), -np.sin(m), 0), (np.sin(m), np.cos(m), 0)))
    e.op = "cut"
    d = e.dist
    e.dist = lambda p: -d(p)
    return L + [e]


def lidah():
    rows = []
    for s, v, w, h in ((.165, -.072, .020, .012), (.130, -.070, .028, .013), (.090, -.069, .029, .012), (.058, -.066, .024, .010), (.040, -.065, .012, .006)):
        rows.append((*J(s, v), w * KS, w * KS, h * KS, h * KS, 2.2))
    m = MIRING + np.radians(BUKA)
    return Sweep(rows, P(np.sin(m), np.cos(m)), k=.006, n=40)


def kaki_depan():
    rows = [(.315, .86, .185, .107, .128, .171, .182, 2.0), (.335, .73, .225, .126, .123, .190, .190, 2.0), (.345, .60, .238, .126, .112, .173, .182, 2.0),
            (.335, .49, .234, .118, .103, .148, .163, 2.0), (.335, .38, .226, .107, .094, .124, .136, 2.0), (.340, .28, .217, .095, .086, .104, .112, 2.05),
            (.345, .19, .211, .086, .079, .091, .095, 2.1), (.352, .12, .209, .083, .079, .088, .088, 2.1), (.366, .065, .209, .090, .086, .092, .092, 2.1)]
    return Sweep(rows, DEPAN, k=.055, both=True, n=90)


def kaki_belakang():
    rows = [(-.660, .84, .165, .134, .134, .225, .214, 2.0), (-.655, .71, .210, .148, .134, .255, .241, 2.0), (-.630, .58, .238, .144, .124, .238, .241, 2.0),
            (-.608, .47, .242, .129, .112, .195, .216, 2.0), (-.612, .37, .233, .109, .097, .151, .170, 2.0), (-.635, .27, .224, .093, .085, .119, .129, 2.05),
            (-.653, .18, .216, .083, .078, .102, .105, 2.1), (-.655, .11, .213, .081, .078, .096, .092, 2.1), (-.645, .055, .212, .081, .078, .092, .083, 2.1)]
    return Sweep(rows, DEPAN, k=.06, both=True, n=90)


# jari: geser x dari sumbu kaki, f ujung, jari-jari. Jari ke-1 (dalam) paling kecil.
JARI_D = [(-.082, .455, .0215), (-.043, .489, .0245), (.000, .501, .0258), (.043, .492, .0250), (.082, .461, .0235)]
JARI_B = [(-.068, -.424, .0195), (-.036, -.398, .0225), (.000, -.390, .0232), (.036, -.397, .0225), (.068, -.421, .0205)]
SUMBU_D, SUMBU_B = .209, .212


def telapak():
    L = [
        ell((.408, .056, SUMBU_D), (.084, .046, .094), None, .040), ell((.330, .044, SUMBU_D + .014), (.052, .038, .054), None, .040),
        Chain(PP([(-.668, .058, .212), (-.580, .054, .213), (-.495, .053, SUMBU_B)]), (.058, .062, .065), None, .050, True),
        ell((-.480, .050, SUMBU_B), (.080, .041, .081), None, .040),
    ]
    for J_, x0, mundur in ((JARI_D, SUMBU_D, .064), (JARI_B, SUMBU_B, .060)):
        for dx, f, r in J_:
            L.append(Chain(PP([(f - mundur, .064, x0 + dx * .90), (f - mundur * .4, .056, x0 + dx * .98), (f, r - .001, x0 + dx)]), (r * 1.0, r * 1.05, r), None, .011, True))
    return L


def ell(c, r, ax=None, k=.05, both=True):
    """r mengikuti sumbu ax; tanpa ax urutannya (maju, atas, samping)."""
    return Ellipsoid(P(*c), r, None, k, both, basis(*(ax or ((1, 0, 0), (0, 1, 0)))))


hd, hn = (HD[0], HD[1], 0), (HN[0], HN[1], 0)
TELINGA = K(.318, .140, .112)          # tengah daun telinga
TEL_ATAS, TEL_SAMPING = (-.10, .84, .53), (-.40, -.42, .80)


def otot():
    h = lambda c, r, k, ax=(hd, hn): ell(K(*c), tuple(q * KS for q in r), ax, k)
    alis = tuple(np.add(np.multiply(hd, .80), np.multiply(hn, .36))[:2]) + (.48,)   # miring: dalam rendah, luar tinggi
    return [
        # punuk: otot rhomboid di atas tulang belikat
        Chain(PP([(.10, 1.000), (.23, 1.040), (.35, 1.048), (.47, .985)]), (.060, .085, .088, .070), None, .12),
        ell((.290, .960, 0), (.300, .175, .190), None, .10, False),
        # belikat, deltoid, trisep, ujung bahu
        ell((.310, .880, .185), (.200, .140, .100), ((-.30, .95, -.18), (.95, .30, 0)), .08),
        ell((.225, .710, .248), (.195, .142, .092), ((-.62, .78, 0), (.78, .62, 0)), .07),
        ell((.440, .735, .205), (.170, .108, .102), ((.55, -.83, -.1), (.83, .55, 0)), .08),
        # dada
        ell((.500, .640, .090), (.140, .120, .125), ((.2, .98, 0), (.98, -.2, 0)), .08),
        # lengan bawah
        ell((.380, .420, .238), (.130, .070, .066), ((-.05, -.99, 0), (.99, -.05, 0)), .04),
        ell((.280, .420, .230), (.130, .070, .066), ((.12, -.99, 0), (.99, .12, 0)), .04),
        # pinggul, paha, lutut, betis
        ell((-.570, .910, .175), (.220, .140, .150), ((.9, .1, .1), (0, 1, 0)), .08),
        ell((-.705, .690, .222), (.225, .158, .125), ((-.10, -.99, 0), (.99, -.10, 0)), .08),
        ell((-.510, .560, .248), (.175, .125, .092), ((.25, -.96, 0), (.96, .25, 0)), .07),
        ell((-.690, .365, .228), (.145, .070, .070), ((-.12, -.99, 0), (.99, -.12, 0)), .045),
        # tumit
        ell((-.706, .130, .212), (.040, .066, .050), None, .035),
        ell((-.690, .715, 0), (.225, .310, .270), None, .10, False),
        # perut menggantung
        ell((-.220, .510, 0), (.420, .180, .290), None, .12, False),
        # ekor pendek
        Chain(PP([(-.880, .800), (-.928, .750), (-.942, .690)]), (.034, .030, .019), None, .035),
        # otot rahang (masseter) dan pelipis
        h((.245, -.030, .092), (.088, .084, .056), .060), h((.265, .085, .072), (.090, .058, .056), .060),
        # tulang alis miring ke dalam, pangkal hidung, bibir atas
        h((.146, .087, .060), (.047, .024, .028), .026, (alis, hn)),
        
        # bantalan hidung menonjol
        h((.0135, .013, 0), (.0195, .0265, .0355), .009),
        # telinga bulat, kecil untuk ukuran kepalanya
        ell(TELINGA, (.062, .056, .0260), (TEL_ATAS, TEL_SAMPING), .026),
    ]


class Garis:
    """Garis alur/tonjolan yang titiknya nanti ditempelkan ke kulit dasar."""

    def __init__(self, rows, r, h, n=14):
        self.p = spline(PP(rows), n)
        self.r, self.h = np.full(n, r), h * np.sin(np.linspace(0, np.pi, n)) ** .5


MATA = (.145, .058, .074)              # s, v, x


def lipat(a):
    """Tinggi garis kelopak terpejam relatif ke tengah mata, a = jarak mundur dari tengah mata. Miring: sudut dalam rendah."""
    return np.interp(a, [-.021, -.012, 0, .012, .020], [-.014, -.0115, -.0075, -.0015, .005])


def halus():
    B = lambda c, r, h, ax=(hd, hn), both=False: Bump(P(*K(*c)), tuple(q * KS for q in r), h * KS, None, both, basis(*ax))
    k = lambda rows, r, h: Garis([K(*q) for q in rows], r * KS, h * KS)
    normal_tel = np.cross(unit(P(*TEL_ATAS)), unit(P(*TEL_SAMPING)))
    normal_tel *= np.sign(-normal_tel[1])                      # menghadap depan
    c = P(*TELINGA) + normal_tel * .018 + unit(P(*TEL_ATAS)) * .002
    es, ev, ex = MATA
    return [
        Bump(c, (.039, .033, .018), -.0175, None, False, basis(TEL_ATAS, TEL_SAMPING)),  # mangkuk telinga
        # batas otot besar
        Garis([(.11, .98, .27), (.11, .82, .33), (.15, .64, .33), (.22, .50, .29)], .040, -.018),
        Garis([(.38, 1.00, .17), (.48, .87, .23), (.52, .73, .21)], .036, -.012),
        Garis([(-.42, .95, .33), (-.40, .76, .37), (-.38, .56, .33)], .050, -.018),
        Garis([(-.82, .82, .17), (-.82, .62, .21), (-.74, .45, .22)], .034, -.010),
        # lekuk mata dan pipi
        B((es - .012, ev - .020, .058), (.026, .020, .020), -.010),
        k([(.115, -.012, .060), (.150, -.004, .080), (.190, .010, .098)], .016, .0024),
        # kelopak terpejam: bantalan bulat, garis lipat, kerut
        B((es, ev, ex), (.0150, .0115, .013), .0068),
        k([(es + a, ev + lipat(a), ex) for a in (-.021, -.012, 0, .012, .020)], .0024, -.0062),
        k([(es + a, ev + lipat(a) + .0065, ex) for a in (-.017, 0, .014)], .0034, .0022),
        # alis mengerut dan garis marah di antara alis
        
        k([(.120, .070, .010), (.150, .096, .014), (.180, .112, .016)], .0050, -.0046),
        # hidung mengernyit: kerut melintang di batang hidung
        *[k([(s, .05, 0), (s + .003, .046, .028), (s - .008, .012, .058)], .0042, .0040) for s in (.062, .079, .097)],
        *[k([(s, .05, 0), (s + .003, .046, .028), (s - .008, .012, .058)], .0032, -.0036) for s in (.0705, .088)],
        # lubang hidung: corong dalam, celah ke samping luar, dan alur tengah
        B((-.003, .008, .0175), (.0130, .0088, .0080), -.0185),
        k([(-.004, .006, .020), (.003, .004, .031), (.015, .004, .044)], .0040, -.0075),
        k([(-.007, .012, 0), (-.003, -.012, 0), (.004, -.040, 0)], .0026, -.0050),
        # bibir atas terangkat: lipatan dari hidung ke sudut mulut
        k([(.030, -.014, .046), (.062, -.026, .062), (.096, -.032, .074)], .0060, -.0055),
        k([(.036, -.046, .054), (.066, -.056, .062), (.096, -.056, .072)], .0070, .0036),
    ]


def medan():
    dasar = [torso(), leher(), kaki_depan(), kaki_belakang(), kepala()] + otot() + telapak()
    detail = halus()
    g = [d for d in detail if isinstance(d, Garis)]
    p = Field(dasar).project(np.concatenate([d.p for d in g]), None, 10, .02)
    potong = np.split(p, np.cumsum([len(d.p) for d in g])[:-1])
    jadi = [Ridge(q, d.r, d.h, None, np.abs(q[:, 0]).min() < 2.5 * d.r[0]) for q, d in zip(potong, g)]
    langit, bawah, tenggorok = rongga()
    return Field(dasar + [d for d in detail if not isinstance(d, Garis)] + jadi + [langit, tenggorok, rahang(), bawah, lidah()])


BATAS = (-.46, -1.18, -.03), (.46, 1.02, 1.24)
