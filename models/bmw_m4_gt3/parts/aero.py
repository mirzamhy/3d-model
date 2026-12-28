"""Splitter, dek samping, difuser, sayap leher angsa."""
from .kecil import *
from .bentuk import bbE, P, dB, B0, hBk
from .kulit import bagi
_x = [0, .15, .30, .45, .60, .75, .85, .93, .985, 1.012, 1.018]; _s = [-.937, -.935, -.926, -.910, -.880, -.828, -.770, -.690, -.580, -.440, -.310]; _z = [.082, .083, .087, .096, .108, .116, .118, .117, .115, .113, .111]
def tepi_split(n=70): return halusi(np.c_[_x, _s, _z], n)
def splitter():
    E = tepi_split(); c = np.array([0, -.10, 0]); G = []
    for x, s, z in E:                                                     # penampang: bibir bulat di depan, turun ke lantai rata, terus ke belakang
        d = np.array([-x*.35, 1.0]); d = np.array([-.55*(x/1.018)**6, 1.]); d /= np.linalg.norm(d); f = .072; k = z-f
        pr = [(.016, -.006), (.004, -.004), (0, .003), (.002, .010), (.008, .0135), (.018, .012), (.035, .012-k*.45), (.060, .012-k*.85), (.085, .012-k), (.16, .012-k), (.30, .012-k), (.44, .012-k), (.44, -k), (.20, -k), (.05, -k)]
        G.append([(max(0, x+d[0]*a), s+d[1]*a, z+b) for a, b in pr])
    G = [[(-p[0], p[1], p[2]) for p in r] for r in G[:0:-1]]+G; lof('Splitter', G, 'Karbon', sudut=50)
    L = bagi(bbE[bbE[:, 0] > .545], .02); G = [[(x*(1-.012*t), s+.012*t, z+.006-(z+.006-.082)*t) for t in (0, .5, 1)] for x, s, z in L]; muka_kisi('Splitter_Dinding', G, 'Karbon', .004, True)
    A = [(.985, -.46, .300), (.955, -.545, .262), (.905, -.625, .240)]; Q = [(1.017, -.44, .316), (1.000, -.555, .270), (.930, -.665, .242)]; muka_kisi('Sirip_Depan', list(zip(halusi(np.array(A), 12), halusi(np.array(Q), 12))), 'Karbon', .0035, True)
    bauts('Splitter_Baut', [((x, s+.055, .0855), (0, 0, 1)) for x, s in ((.10, -.93), (.30, -.92), (.52, -.89), (.70, -.84), (.86, -.75))], r=.005)
def samping():
    S = np.linspace(.700, 2.235, 40); f = lambda k, v: np.interp(S, k, v); kb = np.vstack([bagi(dB, .03)[::-1], bagi(hBk, .03)]); dz = np.interp(S, kb[:, 1], kb[:, 2]); dx = np.interp(S, kb[:, 1], kb[:, 0]); G = []
    for i, s in enumerate(S):
        a = np.interp(s, (.70, .95, 1.8, 2.05, 2.235), (.965, .945, .945, .972, 1.000)); zt = np.interp(s, (.70, 1.6, 2.0, 2.235), (.172, .160, .135, .118)); xl = np.interp(s, (.70, 2.24), (.975, .990)); G.append([(dx[i]-.030, s, dz[i]+.030), (dx[i]-.010, s, dz[i]-.004), (a-.045, s, zt+.006), (a-.012, s, zt), (a, s, zt-.012), (a+.002, s, .118), (a+.008, s, .102), (xl+.018, s, .093), (xl+.030, s, .088), (xl+.030, s, .081), (xl, s, .078), (.70, s, .078)])
    lof('Dek_Samping', G, 'Karbon', True, sudut=30)
    t = bagi(hBk, .03); G = [[(x+.002*k, s, z+.004-(z+.004-.088)*k) for k in (0, .33, .66, 1)] for x, s, z in t]; G = [[(1.004*0+a[0]+(.985-a[0])*.0, a[1], a[2]) for a in g] for g in G]; muka_kisi('Dek_Belakang', G, 'Karbon', .004, True)
    G = [[(1.012, .470, z), (1.015, .590, z), (1.006, .712, z), (.90, .716, z)] for z in (.225, .20, .15, .11, .082)]; muka_kisi('Dek_Pipi', G, 'Karbon', .004, True)
    kotak('Dek_Pipi_Bawah', [((.912, .59, .083), (.20, .25, .010))], 'Karbon', .002, True)
    for sx, n in ((1, 'Knalpot'), (-1, 'Tutup_Bulat')):
        X = bidang((sx*1.0125, .600, .155), (0, 1, 0), (sx, -.10, .0)); el = [(.052*math.cos(t), .034*math.sin(t)) for t in np.linspace(0, math.tau, 40, endpoint=False)]; k = lambda q: [(a*q, b*q) for a, b in el]
        if sx > 0: pel(n+'_Cincin', X, k(1.), 'Titanium', -.045, .010, .003, [k(.90)]); pel(n+'_Dalam', X, k(.92), 'Gelap', -.050, -.040); pel(n+'_Pelindung', X, k(1.28), 'Baja', -.004, .0025, .001, [k(1.04)])
        else: pel(n, X, lingkar(0, 0, .030, 32), 'Hitam', -.004, .003, .001); bauts(n+'_Baut', [((-1.016, .600+.022*math.cos(t), .155+.022*math.sin(t)), (-1, 0, 0)) for t in (0, 2.1, 4.2)], r=.0035, cermin=False)
def difuser():
    G = [[(x, s, z) for x in np.linspace(-.70, .70, 15)] for s, z in ((3.02, .082), (3.20, .088), (3.40, .120), (3.60, .175), (3.75, .228), (3.86, .268))]; muka_kisi('Difuser', G, 'Karbon', .005)
    for i, x in enumerate((.297, .640)): pel(f'Difuser_Sirip_{i}', sisi_x(x), [(3.12, .078), (3.60, .100), (3.84, .142), (3.880, .160), (3.868, .272), (3.60, .182), (3.30, .108)], 'Karbon', -.002, .002, .0008, cermin=True, sr=.012)
    pel('Difuser_Pipi', sisi_x(.702), [(3.22, .085), (3.62, .110), (3.850, .165), (3.880, .200), (3.862, .400), (3.72, .400), (3.50, .260), (3.28, .150)], 'Karbon', -.003, .003, .001, cermin=True, sr=.015)
    kotak('Difuser_Balok', [((0, 3.80, .352), (1.36, .035, .045)), ((0, 3.70, .30), (1.36, .02, .16))], 'Hitam', .004); kotak('Difuser_Gantung', [((.30, 3.815, .312), (.012, .020, .10)), ((.60, 3.815, .312), (.012, .020, .10))], 'Aluminium', .002, True)
    pipa('Tali_Derek_Belakang', [(.455, 3.80, .345), (.455, 3.90, .350), (.455, 3.965, .325), (.455, 3.975, .275), (.455, 3.93, .262), (.455, 3.87, .29), (.455, 3.80, .335)], .011, 'Merah')
    kotak('Lampu_Hujan', [((0, 3.823, .352), (.13, .016, .045))], 'Lensa_Merah', .004); kotak('Lampu_Hujan_LED', [((-.045+.018*i, 3.819, .342+.018*j), (.009, .012, .009)) for i in range(6) for j in range(2)], 'LED_Merah', .001)
def _naca(n=26, t=.105, m=.075):
    """Penampang terbalik (sisi hisap di bawah): (sepanjang tali 0..1, tegak lurus)."""
    b = np.linspace(0, math.pi, n); x = (1-np.cos(b))/2; y = 5*t*(.2969*np.sqrt(x)-.126*x-.3516*x**2+.2843*x**3-.1036*x**4); p = .42; c = np.where(x < p, m/p**2*(2*p*x-x*x), m/(1-p)**2*(1-2*p+2*p*x-x*x)); return np.r_[np.c_[x, -c+y][::-1], np.c_[x, -c-y][1:-1]]
def sayap():
    N = _naca(); a = (3.662, 1.292); b = (4.066, 1.330); d = np.array(b)-a; t = np.array([-d[1], d[0]]); G = [[(x, *(np.array(a)+d*u+t*v)) for u, v in N] for x in np.linspace(-.905, .905, 13)]; lof('Sayap', G, 'Karbon', sudut=60)
    kotak('Sayap_Gurney', [((0, 4.064, 1.3375), (1.80, .003, .016), (5, 0, 0))], 'Karbon', .0005)
    U = [(3.651, 1.332), (3.660, 1.150), (3.737, 1.088), (3.892, 1.080), (4.082, 1.206), (4.084, 1.335), (4.010, 1.300), (3.905, 1.342)]; pel('Sayap_Pelat', sisi_x(.905), U, 'Cat_Putih', 0, .007, .0015, cermin=True, sr=.010, uv=0)
    for i, w in enumerate(('Biru', 'Hitam_Kilap', 'Merah')): pel(f'Sayap_Garis_{i}', sisi_x(.912), [(3.735+.036*i, 1.118-.004*i), (3.763+.036*i, 1.115-.004*i), (3.845+.036*i, 1.305), (3.817+.036*i, 1.305)], w, 0, .0006, 0, cermin=True, uv=0)
    L = [(3.441, .945), (3.468, 1.09), (3.512, 1.235), (3.545, 1.320), (3.575, 1.362), (3.625, 1.382), (3.715, 1.376), (3.800, 1.352), (3.905, 1.322), (3.900, 1.300), (3.800, 1.300), (3.722, 1.306), (3.680, 1.318), (3.655, 1.316), (3.638, 1.288), (3.622, 1.20), (3.618, 1.06), (3.643, .915)]
    pel('Sayap_Tiang', sisi_x(.588), [tuple(p) for p in rapat(bulat(L, .02, 5), .02)], 'Karbon', -.0055, .0055, .003, cermin=True); pel('Sayap_Kaki', bidang((.594, 3.545, .940), (0, 1, -.12), (0, .12, 1)), [(-.115, -.026), (.112, -.026), (.112, .026), (-.115, .026)], 'Hitam', -.012, .006, .002, cermin=True, sr=.008)
    bauts('Sayap_Baut', [((.612, 3.545+d, .9465-.12*d), (0, .12, 1)) for d in (-.095, -.03, .035, .095)]+[((.912, s, z), (1, 0, 0)) for s, z in ((3.70, 1.272), (3.80, 1.262), (3.95, 1.28))], r=.0045)
BAGIAN = dict(splitter=splitter, dek=samping, difuser=difuser, sayap=sayap)
