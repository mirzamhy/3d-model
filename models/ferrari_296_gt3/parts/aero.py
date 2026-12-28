"""Splitter, sirip bumper, rok samping, difuser, sayap leher angsa."""
from .kecil import *
from .bentuk import *
from .kulit import bagi
def tepi_split(n=90): return halusi(np.array([(0, -1.142, .204), (.20, -1.135, .199), (.33, -1.120, .188), (.50, -1.080, .154), (.631, -1.030, .122), (.765, -.960, .103), (.90, -.862, .099), (.980, -.750, .098), (1.006, -.620, .098), (1.008, -.430, .098)]), n)
def splitter():
    E_ = tepi_split(); d = np.gradient(E_[:, :2], axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; N = np.c_[-d[:, 1], d[:, 0]]; N[N[:, 1] < 0] *= -1; N[:, 0] = -np.abs(N[:, 0]); G = []
    for (x, s, z), (nx, ns) in zip(E_, N):
        k = min(z-.070, .026); pr = [(.020, -k+.002), (.006, -k*.80), (.000, -k*.40), (-.001, -.006), (.003, .001), (.010, .003), (.030, .001), (.070, -.004), (.130, -.012 if z > .12 else -.004), (.21, -.014 if z > .12 else -.004), (.21, -(z-.070)), (.10, -k-(z-.070-k)*.35)]; G.append([(max(0., x+nx*a) if x > 0 else 0., s+(ns if x > 0 else 1.)*a, z+b) for a, b in pr])
    G = [[(-p[0], p[1], p[2]) for p in r] for r in G[:0:-1]]+G; lof('Splitter', G, 'Karbon', sudut=50); pel('Splitter_Lantai', lambda u, v, w=0.: B(u, v, .074+w), [(-.80, -.86), (.80, -.86), (.93, -.70), (.96, -.42), (-.96, -.42), (-.93, -.70)], 'Karbon', -.004, .010, 0)
    pel('Splitter_Sirip', lambda u, v, w=0.: B(.992+w-max(0, -.62-u)*.42, u, v), [(-.800, .100), (-.41, .092), (-.41, .176), (-.56, .206), (-.775, .206), (-.800, .185)], 'Karbon', -.0022, .0022, .001, cermin=True, sr=.012, kisi_=.04); bauts('Splitter_Baut', [((x, s, z), (0, 0, 1)) for x, s, z in ((.45, -.985, .163), (.62, -.955, .121), (.80, -.82, .100))], r=.005)
    U = lambda *p: halusi(np.array(p, float), 18)
    for n, a, b in (('Atas', U((.770, -.725, .345), (.862, -.655, .358), (.915, -.600, .395), (.940, -.560, .462)), U((.905, -.843, .340), (.955, -.752, .350), (.985, -.665, .385), (.996, -.590, .458))), ('Bawah', U((.690, -.800, .230), (.800, -.690, .236), (.885, -.585, .262), (.940, -.480, .325), (.955, -.405, .402)), U((.818, -.927, .232), (.910, -.835, .236), (.968, -.700, .258), (.992, -.540, .318), (.997, -.412, .402)))):
        muka_kisi('Sirip_Bumper_'+n, [[tuple(p+(q-p)*t-np.array([0, 0, .006*math.sin(math.pi*t)])) for t in np.linspace(0, 1, 6)] for p, q in zip(a, b)], 'Karbon', .0045, True, sudut=60); muka_kisi(f'Sirip_Bumper_{n}_Kaki', [[tuple(p+[0, 0, .001]), tuple(p+[.004, -.004, .020])] for p in a], 'Karbon', .003, True)
def samping():
    S = np.linspace(.455, 2.300, 46); k = np.vstack([skD, skR[1:]]); o = G['skO']; f = lambda L, s, j: float(np.interp(s, L[:, 1], L[:, j])); H = []
    for s in S:
        xb, zb, xo, zo = f(k, s, 0), f(k, s, 2), min(1.012, f(o, s, 0)+.012), f(o, s, 2)-.004; t = np.clip((s-.455)/.20, 0, 1); xo = xb+(xo-xb)*(.25+.75*t**.6); D, Z = xo-xb, zb-zo; H.append([(xb-.030, s, zb+.030), (xb-.007, s, zb-.002), (xb+D*.10, s, zb-Z*.34), (xb+D*.26, s, zb-Z*.62), (xb+D*.52, s, zb-Z*.83), (xb+D*.80, s, zo+Z*.05+.003), (xo-.002, s, zo+.003), (xo, s, zo), (xo-.004, s, zo-.006), (xo-.05, s, .068), (.70, s, .068)])
    lof('Rok_Samping', H, 'Karbon', True, sudut=30); pipa('Rok_Tepi', [[(h[7][0]+.0005, h[7][1], h[7][2]) for h in H[1:-1]]], .0034, 'Merah', True, 6, halus=False, uv=0); bauts('Rok_Baut', [(tuple(np.array(H[i][4])+[0, 0, .001]), (.35, 0, .93)) for i in (6, 14, 22, 30, 38)], r=.0042)
def difuser():
    muka_kisi('Difuser', [[(x, s, z) for x in np.linspace(-.455, .455, 11)] for s, z in ((2.80, .070), (2.95, .084), (3.10, .135), (3.25, .205), (3.38, .275), (3.452, .320))], 'Karbon', .006); muka_kisi('Difuser_Luar', [[(x, s+(-.30*(x-.455)), z) for x in np.linspace(.455, .800, 6)] for s, z in ((2.95, .070), (3.10, .100), (3.25, .150), (3.38, .192), (3.445, .212))], 'Karbon', .006, True)
    for i, (x, q) in enumerate(((.455, [(3.02, .072), (3.440, .090), (3.455, .098), (3.455, .322), (3.38, .280), (3.25, .210), (3.10, .140)]), (.285, [(2.98, .074), (3.32, .110), (3.36, .150), (3.36, .268), (3.25, .210), (3.10, .140)]), (.800, [(2.92, .068), (3.30, .084), (3.335, .095), (3.335, .222), (3.22, .175), (3.05, .105)]))): pel(f'Difuser_Sirip_{i}', sisi_x(x), q, 'Karbon', -.0025, .0025, .001, cermin=True, sr=.008)
    pipa('Difuser_Tepi', [[(-.455, 3.455, .3225), (.455, 3.455, .3225)]], .0040, 'Merah', False, 6, halus=False, uv=0)
    pel('Difuser_Kotak', sisi_x(.606), [(2.98, .16), (3.215, .205), (3.232, .225), (3.232, .400), (2.98, .400)], 'Karbon', -.003, .003, .001, cermin=True); X = lambda u, v, w=0.: B(u, 3.318-.40*(u-.37)+w*.9, v); q = [(.372, .322), (.415, .285), (.500, .232), (.596, .226), (.598, .362), (.372, .362)]; sarang('Difuser_Sarang', lambda u, v, w=0.: X(u, v, w), q, .012, True, .03); pipa('Difuser_Sarang_Tepi', [[(u, 3.322-.40*(u-.37), v) for u, v in q[:4]]], .006, 'Karbon', True, 8, halus=False)
    kotak('Difuser_Balok', [((0, 3.20, .372), (1.18, .30, .10))], 'Gelap', .0)
def _naca(n=26, t=.105, m=.075):
    """Penampang terbalik (sisi hisap di bawah): (sepanjang tali 0..1, tegak lurus)."""
    b = np.linspace(0, math.pi, n); x = (1-np.cos(b))/2; y = 5*t*(.2969*np.sqrt(x)-.126*x-.3516*x**2+.2843*x**3-.1036*x**4); p = .42; c = np.where(x < p, m/p**2*(2*p*x-x*x), m/(1-p)**2*(1-2*p+2*p*x-x*x)); return np.r_[np.c_[x, -c+y][::-1], np.c_[x, -c-y][1:-1]]
SA, SB = (3.248, 1.094), (3.578, 1.118)
def sayap():
    N = _naca(); a, b = SA, SB; d = np.array(b)-a; t = np.array([-d[1], d[0]]); H = [[(x, *(np.array(a)+d*u+t*v)) for u, v in N] for x in np.linspace(-.924, .924, 13)]; lof('Sayap', H, 'Karbon', sudut=60); kotak('Sayap_Gurney', [((0, 3.576, 1.123), (1.84, .003, .012), (4, 0, 0))], 'Karbon', .0005)
    U = [(3.585, 1.126), (3.255, 1.130), (3.235, 1.113), (3.235, 1.012), (3.252, 1.000), (3.437, 1.004), (3.572, 1.052)]; pel('Sayap_Pelat', sisi_x(.924), U, 'Cat_Bodi', 0, .007, .0015, cermin=True, sr=.012, uv=0)
    L = [(3.100, .765), (3.100, .950), (3.112, 1.040), (3.150, 1.105), (3.215, 1.141), (3.290, 1.151), (3.360, 1.138), (3.405, 1.112), (3.360, 1.099), (3.270, 1.098), (3.232, 1.090), (3.213, 1.040), (3.210, .950), (3.233, .765)]
    pel('Sayap_Tiang', sisi_x(.390), [tuple(p) for p in rapat(bulat(L, .016, 5), .02)], 'Titanium', -.0055, .0055, .003, cermin=True, uv=0); pel('Sayap_Kaki', bidang((.390, 3.166, .790), (0, 1, -.07), (0, .07, 1)), [(-.082, -.020), (.082, -.020), (.082, .020), (-.082, .020)], 'Hitam', -.012, .004, .002, cermin=True, sr=.008); bauts('Sayap_Baut', [((.3965, s, z), (1, 0, 0)) for s, z in ((3.245, 1.122), (3.300, 1.124), (3.345, 1.118))]+[((.932, s, z), (1, 0, 0)) for s, z in ((3.32, 1.075), (3.42, 1.080))], r=.0045)
BAGIAN = dict(splitter=splitter, rok=samping, difuser=difuser, sayap=sayap)
