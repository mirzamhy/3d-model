"""Splitter, dek samping, difuser, sayap leher angsa."""
from .kecil import *
from .bentuk import *
from .kulit import bagi
_e = [(0, -1.115, .086), (.20, -1.105, .085), (.40, -1.070, .081), (.60, -1.003, .074), (.76, -.915, .071), (.88, -.805, .078), (.96, -.685, .092), (1.005, -.560, .102), (1.026, -.450, .102), (1.032, -.365, .100)]
def tepi_split(n=80): return halusi(np.array(_e), n)
def splitter():
    E = tepi_split(); G = []; T = np.gradient(E, axis=0)
    for (x, s, z), t in zip(E, T):                                       # penampang: bibir bulat terangkat, cekung di belakang bibir, lalu lantai rata
        d = np.array([-t[1], t[0]]); d /= np.linalg.norm(d); d = d if d[1] > 0 else -d; k = z-.070
        if x < 1e-6: d = np.array([0., 1.])
        pr = [(.012, -.010), (.002, -.006), (0, .002), (.003, .010), (.010, .014), (.022, .012), (.045, .002-k*.3), (.080, .000-k*.6), (.13, .004-k*.7), (.20, .008-k*.8), (.30, .010-k), (.42, .010-k), (.42, -.004-k), (.20, -.004-k), (.05, -.006-k*.7)]
        G.append([(max(0, x+d[0]*a), min(s+d[1]*a, -.36+a*.3) if x > .9 else s+d[1]*a, z+b) for a, b in pr])
    G = [[(-p[0], p[1], p[2]) for p in r] for r in G[:0:-1]]+G; lof('Splitter', G, 'Karbon', sudut=50)
    L = bagi(bbB, .02); G = [[(x*(1-.012*t), s+.012*t, z+.006-(z+.006-.072)*t) for t in (0, .5, 1)] for x, s, z in L]; muka_kisi('Splitter_Dinding', G, 'Karbon', .004, True)
    A = halusi(np.array([(.775, -.752, .143), (.860, -.690, .168), (.945, -.585, .222), (1.008, -.462, .300)]), 18); Q = halusi(np.array([(.786, -.772, .128), (.888, -.716, .146), (.980, -.605, .200), (1.026, -.456, .306)]), 18); muka_kisi('Sirip_Depan', [[tuple(a*(1-t)+q*t+np.array([0, 0, -.006*math.sin(math.pi*t)])) for t in (-.12, .2, .5, .8, 1)] for a, q in zip(A, Q)], 'Cat_Putih', .0035, True, uv=0)
    bauts('Splitter_Baut', [((x, s, z), (0, -.1, 1)) for x, s, z in ((.12, -1.02, .084), (.36, -.985, .081), (.58, -.915, .079), (.76, -.815, .081))], r=.005)
def samping():
    S = np.linspace(.480, 2.318, 46); dz = np.interp(S, (.48, .8, 1.2, 1.6, 1.81, 2.0, 2.29), (.166, .160, .167, .180, .160, .180, .190)); dx = np.interp(S, (.48, .8, 1.2, 1.6, 1.81, 2.0, 2.29), (.832, .828, .816, .800, .885, .925, .955)); G = []
    for i, s in enumerate(S):
        o = float(np.interp(s, (.48, .60, 1.2, 2.0, 2.318), (.945, .955, .962, .968, .967))); m = dx[i]*.55+o*.45; k = max(0., min(1, (s-1.62)/.2)); zm = (.105 if k == 0 else .105+.03*k); G.append([(dx[i]-.050, s, dz[i]+.018), (dx[i]-.012, s, dz[i]-.006), (m-.030, s, zm+.014), (m, s, zm), (o-.016, s, .094), (o-.004, s, .088), (o, s, .083), (o, s, .073), (o-.014, s, .069), (.66, s, .069)])
    lof('Dek_Samping', G, 'Karbon', True, sudut=30); kotak('Dek_Tanda', [((.9625, 1.76, .083), (.010, .010, .022))], 'Merah', .001, True, uv=0)
    muka_kisi('Dek_Ujung', [[(x, 2.318, z) for x in (.60, .80, .952)] for z in (.072, .13, .185)], 'Karbon_Doff', .003, True); muka_kisi('Dek_Ujung_Depan', [[(x, .480, z) for x in (.60, .80, .925)] for z in (.072, .11, .16)], 'Karbon_Doff', .003, True)
def difuser():
    X = np.linspace(-.425, .425, 11); G = [[(x, s, z) for x in X] for s, z in ((2.55, .074), (2.75, .092), (2.95, .150), (3.15, .222), (3.32, .274), (3.425, .294), (3.447, .294))]; muka_kisi('Difuser', G, 'Karbon', .006); kotak('Difuser_Bibir', [((0, 3.445, .291), (.86, .010, .016))], 'Karbon', .002)
    P = [(2.72, .074), (2.95, .078), (3.20, .088), (3.440, .105), (3.446, .118), (3.444, .292), (3.32, .272), (3.15, .220), (2.95, .148), (2.78, .096)]
    for i, x in enumerate((.257, .430)): pel(f'Difuser_Sirip_{i}', sisi_x(x), P, 'Karbon', -.002, .002, .0008, cermin=True, sr=.010)
    pel('Difuser_Sirip_Luar', sisi_x(.580), [(2.76, .080), (3.045, .096), (3.062, .144), (3.055, .232), (2.95, .225), (2.80, .12)], 'Karbon', -.002, .002, .0008, cermin=True, sr=.010); muka_kisi('Difuser_Luar', [[(x, s, z) for x in (.425, .58, .76)] for s, z in ((2.62, .074), (2.80, .125), (2.98, .215), (3.09, .236))], 'Karbon', .004, True); muka_kisi('Difuser_Sisi', [[(.427, s, z), (.427, s, zz)] for s, z, zz in ((2.60, .074, .080), (2.80, .10, .125), (2.98, .155, .215), (3.09, .20, .240))], 'Karbon', .003, True)
    bauts('Difuser_Baut', [((x, 3.415, .298), (0, 0, 1)) for x in (.05, .24, .40)], r=.006)
def _naca(n=26, t=.115, m=.085):
    """Penampang terbalik (sisi hisap di bawah): (sepanjang tali 0..1, tegak lurus)."""
    b = np.linspace(0, math.pi, n); x = (1-np.cos(b))/2; y = 5*t*(.2969*np.sqrt(x)-.126*x-.3516*x**2+.2843*x**3-.1036*x**4); p = .42; c = np.where(x < p, m/p**2*(2*p*x-x*x), m/(1-p)**2*(1-2*p+2*p*x-x*x)); return np.r_[np.c_[x, -c+y][::-1], np.c_[x, -c-y][1:-1]]
SA, SB = (3.262, 1.030), (3.572, 1.078)                                                       # ujung depan dan belakang tali sayap
def sayap():
    N = _naca(); d = np.array(SB)-SA; t = np.array([-d[1], d[0]]); G = [[(x, *(np.array(SA)+d*u+t*v)) for u, v in N] for x in np.linspace(-.862, .862, 13)]; lof('Sayap', G, 'Karbon', sudut=60); kotak('Sayap_Gurney', [((0, 3.571, 1.085), (1.72, .003, .014), (9, 0, 0))], 'Karbon', .0005)
    U = [(3.220, 1.048), (3.580, 1.090), (3.594, 1.041), (3.572, .962), (3.272, .930)]; pel('Sayap_Pelat', sisi_x(.862), U, 'Cat_Hijau', 0, .007, .0015, cermin=True, sr=.010, uv=0); bauts('Sayap_Pelat_Baut', [((.869, s, z), (1, 0, 0)) for s, z in ((3.30, 1.02), (3.40, 1.018), (3.50, 1.038))], r=.0045)
    L = [(2.905, .888), (3.061, 1.044), (3.180, 1.146), (3.232, 1.168), (3.306, 1.172), (3.360, 1.152), (3.470, 1.096), (3.474, 1.062), (3.380, 1.062), (3.368, 1.094), (3.309, 1.122), (3.276, 1.120), (3.255, 1.102), (3.172, .840)]; H = [[(3.069, .985), (2.985, .902), (3.112, .872)], [(3.106, 1.026), (3.160, .994), (3.130, .926), (3.090, .998)], [(3.196, 1.106), (3.226, 1.104), (3.180, 1.018), (3.128, 1.046)]]
    pel('Sayap_Tiang', sisi_x(.408), [tuple(p) for p in rapat(bulat(L, .016, 5), .02)], 'Hitam', -.0045, .0045, .0012, [bulat(h if luas(h) > 0 else h[::-1], .008, 4) for h in H], cermin=True, uv=0)
    P = [(3.362, 1.098), (3.482, 1.098), (3.482, 1.044), (3.372, 1.021)]; pel('Sayap_Dudukan', sisi_x(.418), P, 'Aluminium', -.002, .003, .0006, [lingkar(3.385+.018*i, 1.080-.016*j, .0042, 10) for i in range(5) for j in range(3)], cermin=True, sr=.004, uv=0); M = None
    from . import bodi
    K = bodi.KMS['M']; g = lambda s: float(K.X(K.ke(np.array([[.408, s, .87]])))[0][2]); kotak('Sayap_Kaki', [((.408, s, g(s)+.004), (.040, .050, .010), (10, 0, 0)) for s in (2.935, 3.145)], 'Hitam', .002, True, uv=0); bauts('Sayap_Baut', [((.408+q, s, g(s)+.009), (0, .18, 1)) for s in (2.935, 3.145) for q in (-.013, .013)]+[((.4215, s, z), (1, 0, 0)) for s, z in ((3.392, 1.045), (3.455, 1.048))], r=.0045)
BAGIAN = dict(splitter=splitter, dek=samping, difuser=difuser, sayap=sayap)
