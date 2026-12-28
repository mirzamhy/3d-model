"""Splitter, sayap canard, bibir samping, difuser, sayap leher angsa."""
from .kecil import *
from .bentuk import *
from . import bodi
_x = [0, .15, .30, .485, .65, .80, .90, .965, 1.005, 1.020, 1.022]; _s = [-.945, -.945, -.942, -.930, -.903, -.848, -.778, -.690, -.585, -.45, -.345]; _z = [.078, .078, .079, .080, .081, .081, .080, .078, .076, .074, .073]
def tepi_split(n=70): return halusi(np.c_[_x, _s, _z], n)
def splitter():
    E = tepi_split(); G = []
    for x, s, z in E:
        d = np.array([-.55*(x/1.022)**6, 1.]); d /= np.linalg.norm(d); f = .050; k = z-f; pr = [(.012, -.010), (.003, -.006), (0, .002), (.002, .010), (.008, .0135), (.020, .012), (.05, .012), (.10, .012), (.20, .010), (.40, .010), (.40, -k*.9), (.20, -k*.9), (.05, -k*.7)]; G.append([(max(0, x+d[0]*a), s+d[1]*a, z+b) for a, b in pr])
    G = [[(-p[0], p[1], p[2]) for p in r] for r in G[:0:-1]]+G; lof('Splitter', G, 'Karbon', sudut=50)
    from .kulit import bagi
    L = bagi(np.vstack([ch1, ch2[1:]]), .02); muka_kisi('Splitter_Dinding', [[(x*(1-.006*t), s+.010*t, z+.004-(z-.080)*t) for t in (0, .5, 1)] for x, s, z in L], 'Karbon', .004, True)
    M = bodi.MKA['M']; b = halusi(tembus(M, *pt('a4', (592, 880), (750, 838), (900, 790), (1060, 715), (1157, 645))), 24); q = P(.986, -.689, .168); r_ = P(1.020, -.424, .327); e = np.vstack([lurus(b[0], q, 13), lurus(q, r_, 12)[1:]]); G = []
    for i, (u, v) in enumerate(zip(b, e)): m = (u+v)/2; t = i/23; m = m+np.array([-.25, .55, -.5])*.05*math.sin(math.pi*t); G.append([tuple(u+(b[0]-u)*0-np.array([.004, 0, 0])), tuple(u*.5+m*.5+np.array([0, 0, -.006])*math.sin(math.pi*t)), tuple(m), tuple(m*.5+v*.5), tuple(v)])
    muka_kisi('Sirip_Depan', G, 'Karbon', .0035, True, sudut=60)
    n = nrm(M, M.ke(np.array([b[5]]))[0]); bauts('Sirip_Depan_Baut', [(b[i]+n*.001, n) for i in (3, 9, 15, 20)], r=.004)
def samping():
    from .kulit import bagi
    L = bagi(sk, .03); lof('Dek_Samping', [[(x-.10, s, z+.012), (x-.004, s, z+.010), (x+.0045, s, z+.006), (x+.0055, s, z-.002), (x+.001, s, z-.007), (x-.10, s, z-.007)] for x, s, z in L], 'Karbon', True, sudut=30); M = bodi.SID['M']; X = ab(M)
    kotak('Dek_Isi', [((.90, .95, .145), (.05, .66, .12))], 'Gelap', 0, True)
    for k in range(7): C = bodi.LB[f'dek{k}'][:-1]; corong(f'Dek_Kisi_{k}', C, (-.030, .006, 0), 'Hitam', .97, h=.02)
    q = M.ke(np.vstack([bodi.LB[f'dek{k}'][:-1] for k in range(7)])); lo, hi = q.min(0), q.max(0); w = lambda u, v, w=0.: X(u, v, w-.012); pts = [tuple(p) for p in M.ke(tembus(M, *pt('d2', (205, 836), (640, 786), (745, 838), (290, 892))))]; sarang('Dek_Sarang', w, pts, .007)
    C = bodi.LB['knalpot'][:-1]; c = C.mean(0); corong('Knalpot_Rumah', C, (-.055, .012, 0), 'Gelap', .96, h=.012)
    f = lambda k, w: [tuple(c+(p-c)*k+np.array([w, 0, 0])) for p in rapat3(C, .012)]; lof('Knalpot', [f(.80, -.05), f(.80, .001), f(.86, .006), f(.93, .003), f(.93, -.05)], 'Titanium', True, tutup=False, sudut=50, uv=0); q = [tuple(p) for p in M.ke(C)]; q = q if luas(q) > 0 else q[::-1]; from .alat import _geser; pel('Knalpot_Pelindung', X, rapat(_geser(q, -.012), .012), 'Baja', -.001, .0014, 0, [rapat(_geser(q, .0005), .012)], cermin=True, uv=0)
    corong('Bukaan_Belakang', bodi.LB['bukaan'][:-1], (-.10, .05, 0), 'Karbon', .92, h=.014)
def difuser():
    prf = halusi(np.array([(2.95, .080), (3.10, .094), (3.28, .144), (3.44, .212), (3.57, .276), (3.672, .328)]), 16); G = [[(x, s, z-.030*max(0, (abs(x)-.50)/.09)**2*(s-2.95)/.8) for x in np.r_[-.59, -.57, np.linspace(-.54, .54, 15), .57, .59]] for s, z in prf]; muka_kisi('Difuser', G, 'Karbon', .006)
    pf = [tuple(p) for p in prf[2:-1]+[0, -.004]]
    for i, x in enumerate((.166, .323, .463)): pel(f'Difuser_Sirip_{i}', sisi_x(x), [(3.02, .082), (3.60, .092), (3.640, .100), (3.664, .290), (3.668, .322)]+pf[::-1], 'Karbon', -.002, .002, .0008, cermin=True)
    pel('Difuser_Pipi', sisi_x(.594), [(3.00, .080), (3.52, .084), (3.565, .092), (3.650, .235), (3.667, .295)]+[(s, z-.026*(s-2.95)/.8) for s, z in pf[::-1]], 'Karbon', -.003, .003, .001, cermin=True)
    from .kulit import bagi
    L = bagi(np.vstack([bb1, bb2[1:]]), .02); L = np.vstack([[.160, *bodi.BC_(.160)], L[L[:, 0] > .175]]); d = np.gradient(L, axis=0); G = []
    for p, t in zip(L, d):
        n = np.array([t[2], 0, -t[0]]); n /= np.linalg.norm(n); n = n if n[2] < 0 else -n; f = .75+.25*min(1, abs(t[2])/max(1e-6, abs(t[0]))); G.append([tuple(p+[0, -.012, .006]), tuple(p+n*.002+[0, .008, 0]), tuple(p+n*.018*f+[0, .016, 0]), tuple(p+n*.040*f+[0, .012, 0]), tuple(p+n*.046*f+[0, 0, 0]), tuple(p+n*.040*f+[0, -.09, 0])])
    muka_kisi('Rim_Belakang', G, 'Karbon', .004, True, sudut=50); kotak('Rim_Tiang', [((.160, 3.640, .372), (.006, .10, .085))], 'Karbon', .001, True)
    G = [[tuple(OE*(1-t)+SE*t+np.array([0, a, b])) for t in np.linspace(-.02, 1, 8)] for a, b in ((-.26, -.020), (-.10, -.004), (0, .002), (.008, -.004), (.004, -.016))]; muka_kisi('Lantai_Sudut', G, 'Karbon', .004, True, sudut=50)
    kotak('Ruang_Belakang', [((0, 3.36, .345), (1.46, .10, .33))], 'Gelap', 0); bm = bmesh.new(); putar(bm, B(.02, 3.44, .405), Vector((0, -1, 0)), [(0, .060), (.10, .060), (.11, .052), (.15, .050), (.16, .034), (.19, .030), (.195, .018)], 28); jd('Girboks', bm, 'Aluminium', uv=0); bauts('Girboks_Baut', [((.02+.052*math.cos(t), 3.555, .405+.052*math.sin(t)), (0, 1, 0)) for t in np.linspace(0, math.tau, 8, endpoint=False)], r=.005, cermin=False); pipa('Pipa_Oli', [[(-.10, 3.46, .43), (-.06, 3.56, .44), (-.02, 3.58, .42)], [(.14, 3.46, .38), (.10, 3.57, .38), (.05, 3.59, .40)]], .009, 'Biru', False, 10, uv=0)
    pipa('Tali_Derek_Belakang', [(.420, 3.60, .425), (.420, 3.690, .428), (.404, 3.700, .408), (.392, 3.700, .380), (.404, 3.700, .358), (.422, 3.700, .354), (.440, 3.700, .366), (.444, 3.700, .388), (.432, 3.695, .412), (.424, 3.60, .418)], .0065, 'Merah', uv=0)
def _naca(n=26, t=.105, m=.075):
    """Penampang terbalik (sisi hisap di bawah): (sepanjang tali 0..1, tegak lurus)."""
    b = np.linspace(0, math.pi, n); x = (1-np.cos(b))/2; y = 5*t*(.2969*np.sqrt(x)-.126*x-.3516*x**2+.2843*x**3-.1036*x**4); p = .42; c = np.where(x < p, m/p**2*(2*p*x-x*x), m/(1-p)**2*(1-2*p+2*p*x-x*x)); return np.r_[np.c_[x, -c+y][::-1], np.c_[x, -c-y][1:-1]]
SYA, SYB = (3.348, 1.212), (3.792, 1.262)
def sayap():
    N = _naca(); d = np.array(SYB)-SYA; t = np.array([-d[1], d[0]]); lof('Sayap', [[(x, *(np.array(SYA)+d*u+t*v)) for u, v in N] for x in np.linspace(-.935, .935, 13)], 'Karbon', sudut=60); kotak('Sayap_Gurney', [((0, 3.790, 1.2705), (1.86, .003, .016), (5, 0, 0))], 'Karbon', .0005)
    U = [(3.330, 1.262), (3.336, 1.030), (3.800, 1.100), (3.800, 1.272)]; pel('Sayap_Pelat', sisi_x(.935), U, 'Cat_Hitam', 0, .006, .0015, cermin=True, sr=.018, uv=0); pel('Sayap_Garis', sisi_x(.9412), [(3.352, 1.050), (3.785, 1.115), (3.785, 1.128), (3.352, 1.063)], 'Kuning', 0, .0006, 0, cermin=True, uv=0)
    L = [(3.400, .868), (3.408, .950), (3.365, 1.030), (3.312, 1.090), (3.278, 1.165), (3.272, 1.240), (3.305, 1.288), (3.380, 1.302), (3.480, 1.297), (3.590, 1.284), (3.590, 1.262), (3.480, 1.262), (3.395, 1.262), (3.345, 1.245), (3.332, 1.195), (3.368, 1.125), (3.430, 1.072), (3.505, 1.022), (3.556, .960), (3.575, .868)]
    pel('Sayap_Tiang', sisi_x(.432), [tuple(p) for p in rapat(bulat(L, .016, 5), .02)], 'Karbon', -.0055, .0055, .003, [bulat([(3.445, .890), (3.530, .890), (3.522, .945), (3.462, .985)], .012, 4)], cermin=True)
    M = bodi.DEK['M']; X = di(M, (.432, 3.42, .87), (0, 1, 0)); pel('Sayap_Kaki', X, [(-.050, -.030), (.10, -.030), (.10, .030), (-.050, .030)], 'Hitam', -.004, .008, .002, cermin=True, sr=.012, uv=0); pel('Sayap_Braket', sisi_x(.432), bulat([(3.385, .880), (3.418, .880), (3.440, 1.000), (3.400, 1.060), (3.345, 1.050), (3.395, .960)], .01, 4), 'Hitam', -.012, .012, .003, cermin=True, uv=0)
    bauts('Sayap_Baut', [((.4445, s, z), (1, 0, 0)) for s, z in ((3.405, 1.03), (3.385, 1.00), (3.42, .955), (3.408, .915))]+[((.4395, s, z), (1, 0, 0)) for s, z in ((3.42, 1.281), (3.50, 1.279), (3.56, 1.273))]+[((.9415, s, z), (1, 0, 0)) for s, z in ((3.42, 1.215), (3.55, 1.225), (3.70, 1.24))], r=.0055)
BAGIAN = dict(splitter=splitter, dek=samping, difuser=difuser, sayap=sayap)
