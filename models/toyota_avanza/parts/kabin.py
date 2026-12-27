"""Lapisan dalam kabin: plafon, pilar, panel pintu, trim belakang, karpet, sabuk, konsol belakang, perlengkapan plafon."""
import math
import bmesh, numpy as np
from .common import B, new_obj, add_cyl
from .alat import bulat, lingkar, putar, pelat
from .bantu import cor, cekung
from .dasar import Medan, di, sinar, lembar, halusi, mulus, KAM
from .tambal import loft
from .bentuk import KACA, ATAP, KACAD
from .kolong import kotak, pipa
from .bidang import Bid, duri, strip, bulat3, kartu, interp, contoh2
class Dalam(Medan):
    """Dinding dalam: ikut kaca di atas sabuk, melebar 10 cm dari bodi di bawahnya; normal ke dalam kabin."""
    def __init__(m, tarik=0.): m.j = 'S'; m.a, m.b, m.c, m.t = m.U['S']; m.tambah = []; m.k = tarik
    def dasar(m, q):
        z = q[:, 1]; a = KACA.f(np.c_[q[:, 0], np.maximum(z, 1.10)])-.030; b = np.interp(z, (.30, .45, .60, .95, 1.10), (.700, .700, .698, .704, .716)); w = mulus((z-1.02)/.09); return b*(1-w)+a*w-m.k
    def n(m, q): return -Medan.n(m, q)
D = Dalam()
def _ke(foto, uv, n=10):
    """Piksel foto -> (s,z) pada dinding dalam."""
    uv = np.atleast_2d(np.array(uv, float)); x = np.full(len(uv), .65)
    for _ in range(n): P = di(foto, uv, x=x, kiri=foto in ('Kf', 'Kl')); x = D.f(P[:, 1:])
    return P[:, 1:]
kl = lambda *p: [tuple(q) for q in _ke('Kl', p)]
def bid3(c, a, b, foto='Kf'):
    q = Bid(c); q.a = np.array(a, float)/np.linalg.norm(a); b = np.array(b, float); b = b-q.a*(b@q.a); q.b = b/np.linalg.norm(b); q.n = np.cross(q.a, q.b); q.foto = foto; return q
_tepiA = lambda: _ke('Kl', [(590, 235), (700, 238), (800, 243), (900, 250), (1000, 265), (1050, 283), (1100, 305), (1160, 331), (1200, 350)]); _tepiB = lambda: _ke('Kf', [(8, 370), (50, 395), (100, 426), (135, 456), (155, 480), (166, 505), (170, 540), (168, 577)])
def plafon():
    R = []
    for s in np.r_[.752, .775, .80, .83, .87, .91, np.linspace(.96, 3.13, 34)]:
        xe = interp(s, (.752, .90, 1.02, 3.0, 3.24), (.545, .575, .612, .592, .565)); ze = interp(s, (.752, .85, .95, 1.05, 2.9, 3.24), (1.462, 1.470, 1.482, 1.500, 1.498, 1.485)); r = []
        for t in np.linspace(-1, 1, 41):
            x = t*xe; zr = min(float(ATAP.f([(x, max(s, .93))])[0])-.032, float(KACAD.f([(x, min(s, .93))])[0])-.016 if s < .97 else 9); w = float(mulus((abs(t)-.82)/.18)); r.append((x, s, zr*(1-w)+min(zr, ze)*w))
        R.append(r)
    loft('Plafon', R, 'Plafon', uv=9., sudut=60, tebal=.003)
def _kd(uv, turun=.020):
    """Piksel Kf -> titik di muka dalam kaca depan."""
    o, d = sinar('Kf', uv); O = []
    for q in d: s = np.linspace(.02, .93, 400); P = o+q*((s-o[1])/q[1])[:, None]; ok = np.abs(P[:, 0]) < .72; g = np.where(ok, P[:, 2]-KACAD.f(np.c_[np.clip(P[:, 0], -.72, .72), s])+turun, 9); i = np.where(np.diff(np.sign(g)) != 0)[0]; O.append(P[i[-1]] if len(i) else P[np.argmin(np.abs(g))])
    return np.array(O)
def pilar():
    # pilar A: antara tepi kaca depan dan bukaan pintu
    a = _kd([(120, 262), (92, 268), (83, 282), (100, 305), (150, 365), (200, 430), (240, 481), (262, 508), (285, 526), (300, 534), (312, 546)]); e = np.vstack([_tepiA()[5:], _tepiB()]); b = np.c_[-D.f(e)+.004, e]; b = np.vstack([b, [(-.700, .43, 1.03)]]); a, b = halusi(a, 30), halusi(b, 30); R = []
    for p, q in zip(a, b): m = (p+q)/2; k = np.linalg.norm(q-p); n = np.array([1, .55, -.1]); n /= np.linalg.norm(n); R.append([p+(q-p)*t+n*(k*.30*math.sin(math.pi*t)**.8) for t in np.linspace(0, 1, 9)])
    loft('Pilar_A', R, 'Trim_Terang', cermin=True, sudut=60, tebal=.002)
    for sx in (-1, 1): K = bid3((-.60, .46, 1.155), (.25, .80, .0), (.28, .0, .6)); 
    # pilar B: atas terang, bawah gelap
    lembar('Pilar_B_Atas', D, bulat(kl((420, 238), (545, 238), (552, 372), (590, 606), (474, 606), (446, 360)), .024, 5), (), 'Trim_Terang', naik=.022, r=.010, sisip=.03, h=.02); lembar('Pilar_B_Bawah', D, [(1.462, 1.128), (1.628, 1.128), (1.660, .80), (1.660, .33), (1.425, .33), (1.425, .80)], (), 'Dasbor_Gelap', naik=.018, r=.010, sisip=.03, h=.03, uv=14.)
    # bingkai jendela pintu (gelap)
    A = _tepiA(); K = [tuple(p) for p in A]+[tuple(p) for p in _tepiB()[:5]]+[(.52, 1.10), (1.445, 1.10)]; lb = bulat([(1.462, 1.470), (1.432, 1.112), (.755, 1.108), (.745, 1.335), (.80, 1.372), (.90, 1.425), (1.0, 1.460), (1.10, 1.473)], .012, 4); lembar('Bingkai_Dalam_Depan', D, K, [lb], 'Karet', naik=.004, r=.003, sisip=.02, h=.03)
    lembar('Bingkai_Dalam_Belakang', D, bulat([(1.600, 1.496), (1.622, 1.10), (2.500, 1.10), (2.470, 1.485), (2.42, 1.497)], .03, 4), [bulat([(1.636, 1.468), (1.628, 1.118), (2.395, 1.125), (2.345, 1.462)], .014, 4)], 'Karet', naik=.004, r=.003, sisip=.02, h=.03)
    # karet bukaan pintu
    q = np.vstack([A, _tepiB()]); q = np.vstack([[(1.455, 1.12), (1.47, 1.30), (1.462, 1.45), (1.448, 1.488)], q]); strip('Karet_Pintu_Depan_L', np.c_[-D.f(q)+.010, halusi(q, len(q))], .014, .010, 'Karet', (1, 0, 0), c=.4); strip('Karet_Pintu_Depan_R', np.c_[D.f(q)-.010, halusi(q, len(q))], .014, .010, 'Karet', (-1, 0, 0), c=.4)
def _daun(n, luar, atas, sisip_, garis_k, gag, sand, saku):
    """Panel pintu: dasar, bantalan atas, sisipan cokelat, mangkuk gagang, sandaran tangan, saku."""
    lembar(f'Pintu_{n}_Dasar', D, bulat(luar, .03, 5), (), 'Dasbor_Gelap', naik=.004, r=.004, sisip=.03, h=.03, uv=14.); lembar(f'Pintu_{n}_Atas', D, bulat(atas, .024, 5), (), 'Dasbor', naik=.016, r=.012, sisip=.014, h=.025, uv=14.)
    g0, g1, h0, h1 = gag; mk = bulat([(g0, h0), (g1, h0+.002), (g1+.012, h1), (g0-.004, h1)], .010, 5); lembar(f'Pintu_{n}_Sisipan', D, bulat(sisip_, .016, 5), [mk], 'Coklat', naik=.0125, r=.005, sisip=.012, h=.02); lembar(f'Pintu_{n}_Mangkuk', D, mk, (), 'Coklat_Gelap', naik=-.004, r=.002, sisip=.004, h=.02)
    sm = (g0+g1)/2; zm = (h0+h1)/2; xg = float(D.f([(sm, zm)])[0])
    for sx, t in ((-1, 'L'), (1, 'R')):
        X = lambda a, b, h, sx=sx: B(sx*(xg-h), sm+a, zm+b); strip(f'Pintu_{n}_Mangkuk_Lis_{t}', [(sx*(xg-.0125), a, b) for a, b in mk], .0035, .0025, 'Krom_Satin', (-sx, 0, 0), tutup=True); w = (g1-g0)/2
        bm = bmesh.new(); cor(bm, X, bulat([(-w*.80, -.012), (w*.35, -.017), (w*.80, -.010), (w*.84, .010), (w*.60, .013), (w*.30, -.002), (-w*.80, .001)], .004), (), .006, .017, .003, .004); new_obj(f'Gagang_Dalam_{n}_{t}', bm, 'Krom', sharp_angle=40); duri(f'Kunci_Dalam_{n}_{t}', X, [(w*.35, .010), (w*.80, .014), (w*.80, .021), (w*.35, .021)], 'Krom_Satin', -.002, .012, .002, sr=.002)
    # sandaran tangan
    a, b, z = sand; ss = np.linspace(a, b, 22); R = []
    for i, s in enumerate(ss):
        t = i/21; w = .072*float(mulus(t/.18))*float(mulus((1-t)/.10))**.7+.004; zz = z+.028*float(mulus((t-.55)/.35)); xi = float(D.f([(s, zz)])[0]); R.append([(xi+.004, s, zz+.006), (xi-w*.5, s, zz+.007), (xi-w*.86, s, zz+.004), (xi-w, s, zz-.008), (xi-w*.97, s, zz-.030), (xi-w*.70, s, zz-.056), (xi-w*.25, s, zz-.085), (xi+.004, s, zz-.110)])
    R = np.array(R); loft(f'Pintu_{n}_Sandaran', np.array([contoh2(halusi(r, 24), 20) for r in R]), 'Dasbor_Gelap', cermin=True, uv=14., sudut=50)
    # saku bawah dan pengeras suara
    p0, p1 = saku; lembar(f'Pintu_{n}_Saku', D, bulat([(p0, .425), (p1, .425), (p1+.01, .555), (p0+.05, .570)], .03, 5), (), 'Dasbor_Gelap', naik=.045, r=.022, sisip=.045, h=.03, uv=14.)
def pintu():
    _daun('Depan', [(1.408, 1.122), (1.372, .82), (1.392, .395), (.60, .395), (.575, .70), (.545, 1.10)], [(1.402, 1.120), (1.398, 1.004), (1.15, .997), (.60, 1.012), (.552, 1.098)], kl((820, 686), (1211, 666))+[(.62, 1.018), (.60, .905)]+kl((1211, 806), (960, 790), (908, 775), (880, 752)), None, (.842, .955, .930, .984), (1.36, .70, .835), (.82, 1.36))
    _daun('Belakang', [(1.668, 1.122), (1.668, .395), (2.23, .395), (2.33, .60), (2.425, .80), (2.470, 1.125)], [(1.675, 1.120), (1.675, 1.010), (2.445, 1.018), (2.462, 1.122)], [(2.20, .998), (1.69, .998), (1.69, .905), (2.12, .905), (2.17, .93)], None, (1.80, 1.905, .925, .976), (2.36, 1.70, .835), (1.72, 2.12))
    # saklar: empat jendela + kunci di pintu pengemudi, satu di pintu lain
    def bez(n, sx, s0, s1, z, tb, w=.030):
        sm = (s0+s1)/2; x = float(D.f([(sm, z)])[0]); X = lambda a, b, h: B(sx*(x-.036-a), sm+b, z+h+.0075); L = (s1-s0)/2; duri(f'Saklar_Pintu_{n}', X, bulat([(-w, -L), (w*.8, -L), (w*.8, L), (-w, L)], .008), 'Hitam_Kilap', -.012, .0035, .0015)
        for i, (a, b, p, q) in enumerate(tb): bm = bmesh.new(); Y = lambda u, v, h, a=a, b=b: X(a+u, b+v, h+max(0, -v)*.28); cor(bm, Y, bulat([(-p, -q), (p, -q), (p, q), (-p, q)], .003), (), .002, .0085, 0, .002); new_obj(f'Saklar_Pintu_{n}_{i+1}', bm, 'Plastik_Tombol')
    empat = [(-.014, .012, .0095, .0125), (.010, .012, .0095, .0125), (-.014, .046, .0095, .0125), (.010, .046, .0095, .0125), (-.014, -.018, .0085, .0080), (.010, -.018, .0085, .0080), (-.002, -.046, .0110, .0110)]
    bez('Pengemudi', 1, .745, .895, .862, empat); bez('Kiri', -1, .775, .845, .862, [(-.002, 0, .010, .016)], .022); bez('Belakang_L', -1, 1.76, 1.83, .862, [(-.002, 0, .010, .016)], .022); bez('Belakang_R', 1, 1.76, 1.83, .862, [(-.002, 0, .010, .016)], .022)
    for sx, t in ((-1, 'L'), (1, 'R')):
        for n, s in (('Depan', .715), ('Belakang', 1.765)):
            x = float(D.f([(s, .54)])[0]); X = lambda a, b, h, sx=sx, x=x, s=s: B(sx*(x-h), s+a, .54+b); duri(f'Speaker_{n}_{t}', X, lingkar(0, 0, .082, 48), 'Plastik', 0, .012, .004); bm = bmesh.new()
            for r in np.arange(.010, .072, .0085):
                m = max(6, int(r*math.tau/.009)); 
                for k in range(m): f = k/m*math.tau; pelat(bm, lambda a, b, h, f=f, r=r: X(r*math.cos(f)+a, r*math.sin(f)+b, h), lingkar(0, 0, .0026, 6), (), .0118, .0128, .0002)
            new_obj(f'Speaker_{n}_{t}_Lubang', bm, 'Gelap')
def belakang():
    lembar('Trim_Jendela_Belakang', D, bulat([(2.462, 1.505), (2.492, 1.12), (3.36, 1.13), (3.33, 1.30), (3.215, 1.492)], .02, 4), [bulat([(2.560, 1.226), (2.556, 1.438), (2.70, 1.430), (2.85, 1.380), (2.975, 1.290), (3.010, 1.245), (2.975, 1.222)], .015, 5)], 'Trim_Terang', naik=.012, r=.008, sisip=.02, h=.03)
    lembar('Trim_Samping_Belakang', D, [(2.440, 1.128)]+[(2.75+.402*math.cos(t), .33+.402*math.sin(t)) for t in np.linspace(math.radians(140), math.radians(5), 30)]+[(3.42, .365), (3.42, 1.135)], (), 'Dasbor_Gelap', naik=.006, r=.006, sisip=.02, h=.04, uv=14.)
    R = []
    for t in np.linspace(0, math.pi, 21): c, s_ = math.cos(t), math.sin(t); f = lambda k, x: (x, 2.75+c*.40*k, .33+s_*.40*k*(1 if s_ > .0 else 0)); R.append([f(1.02, .70), f(1.0, .53), f(.985, .505), f(.95, .492), f(.10, .490)])
    loft('Rumah_Roda_Dalam', R, 'Dasbor_Gelap', cermin=True, uv=14., sudut=50)
    # pintu bagasi sisi dalam dan bingkai kaca belakang
    K = bid3((0, 3.352, 1.30), (1, 0, 0), (0, -.80, 1), 'Kb'); K.n = K.n if K.n[1] < 0 else -K.n; p = lambda L: [tuple(q) for q in K.px(L)]
    lb = bulat(p([(452, 440), (460, 412), (488, 394), (560, 391), (660, 391), (735, 394), (764, 412), (774, 440), (762, 470), (735, 481), (605, 484), (478, 481), (458, 468)]), .012, 4); duri('Bingkai_Kaca_Belakang', K.X, bulat(p([(452, 488), (452, 415), (478, 372), (530, 360), (605, 357), (690, 360), (745, 372), (775, 415), (775, 488)]), .02, 5), 'Trim_Terang', -.010, .010, .006, [lb]); duri('Penutup_Lampu_Rem', K.geser(.010).X, p([(577, 370), (648, 370), (645, 395), (636, 404), (588, 404), (580, 395)]), 'Dasbor_Gelap', -.004, .022, .006, sr=.008)
    R = [[(x, s, z) for x in np.linspace(-w, w, 15)] for s, z, w in ((3.395, 1.165, .66), (3.425, 1.12, .68), (3.432, 1.00, .68), (3.440, .75, .66), (3.440, .50, .62), (3.43, .44, .60))]; loft('Bagasi_Dalam', R, 'Dasbor_Gelap', uv=14., sudut=50, tebal=.003)
def lantai():
    X = np.array([-.70, -.695, -.66, -.45, -.30, -.17, -.13, -.09, 0, .09, .13, .17, .30, .45, .66, .695, .70]); R = []
    for s, z in ((.285, .80), (.30, .60), (.34, .44), (.42, .345), (.55, .300), (.90, .288), (1.6, .288), (2.20, .295), (2.33, .310), (2.40, .385), (2.55, .420), (3.0, .425), (3.13, .425), (3.17, .425), (3.42, .425)):
        t = interp(s, (.34, .5, 2.2, 2.4), (.13, .12, .085, .0)); R.append([(x, s, z+t*math.exp(-(x/.135)**4)+(.055 if abs(x) > .69 else 0)) for x in X]); lb = interp(s, (2.33, 2.39, 3.13, 3.17), (.70, .488, .488, .70)); R[-1] = [(max(-lb, min(lb, x)), s_, z_) for x, s_, z_ in R[-1]]
    loft('Karpet', R, 'Karpet', uv=12., sudut=60, tebal=.003); kotak('Trim_Kaki', (.690, .712), (.43, .60), (.30, .98), 'Dasbor_Gelap', .006, True)
    for n, x0, x1, s0, s1 in (('Kiri', -.62, -.20, .50, 1.02), ('Kanan', .20, .62, .50, 1.02), ('Kiri_2', -.60, -.18, 1.52, 1.84), ('Kanan_2', .18, .60, 1.52, 1.84)): duri(f'Alas_Kaki_{n}', lambda a, b, h: B(a, b, .296+h), [(x0, s0), (x1, s0), (x1, s1), (x0, s1)], 'Karpet_Alas', -.002, .006, .003, sr=.05)
def konsol_belakang():
    # badan antara tuas dan sandaran tangan
    sek = lambda s, w, z: [(-w-.012, s, .33), (-w-.006, s, z-.10), (-w, s, z-.012), (-w+.012, s, z)]+[(x, s, z+.001) for x in (-w*.4, 0, w*.4)]+[(w-.012, s, z), (w, s, z-.012), (w+.006, s, z-.10), (w+.012, s, .33)]
    loft('Konsol_Badan', [sek(*q) for q in ((.925, .092, .640), (.955, .088, .652), (1.03, .080, .640), (1.12, .078, .618), (1.20, .078, .600), (1.60, .078, .560))], 'Dasbor_Gelap', uv=14., sudut=40)
    lt = lambda a, b, h: B(a, b, interp(b, (1.0, 1.03, 1.12, 1.20), (.646, .640, .618, .600))+h+.0015); duri('Konsol_Celah', lt, [(-.052, 1.045), (-.014, 1.045), (-.014, 1.17), (-.052, 1.17)], 'Gelap', -.002, .0008, .0003, sr=.006); strip('Konsol_Celah_Lis', [(a, b, interp(b, (1.03, 1.12, 1.20), (.640, .618, .600))+.001) for a, b in bulat([(-.053, 1.044), (-.013, 1.044), (-.013, 1.17), (-.053, 1.17)], .007, 4)], .003, .002, 'Plastik_Halus', (0, .2, 1), tutup=True)
    # rem tangan
    a, b = np.array([.037, 1.185, .588]), np.array([.034, 1.000, .690]); d = b-a; L = np.linalg.norm(d); bm = bmesh.new(); putar(bm, B(*a), B(*b)-B(*a), [(0, .010), (L*.22, .0110), (L*.25, .0148), (L*.30, .0160), (L*.70, .0160), (L*.93, .0152), (L*.965, .0140), (L*.985, .0110)], 32); new_obj('Rem_Tangan', bm, 'Kulit', sharp_angle=50); bm = bmesh.new(); putar(bm, B(*(a+d*.97)), B(*b)-B(*a), [(0, .0082), (.013, .0082), (.0165, .0070), (.0175, .004)], 24); new_obj('Rem_Tangan_Tombol', bm, 'Krom'); duri('Rem_Tangan_Celah', lt, [(.022, 1.085), (.052, 1.085), (.052, 1.20), (.022, 1.20)], 'Karet', -.002, .003, .001, sr=.012)
    # kotak sandaran tangan dengan tutup miring (kontur dari foto lantai)
    q = [(p[0], p[1]) for p in (lambda o, d: o+d*((.690-o[2])/d[:, 2])[:, None])(*sinar('Kd', [(521, 172), (546, 162), (585, 166), (620, 192), (664, 240), (683, 282), (686, 420), (684, 560), (668, 600), (522, 600), (508, 560), (509, 290), (514, 200)]))]
    bm = bmesh.new(); X = lambda a, b, h: B(a, b, .664+h); cekung(bm, X, bulat(q, .012, 5), .034, .022); new_obj('Sandaran_Tangan', bm, 'Kulit', sharp_angle=50, box_uv_scale=14.); duri('Sandaran_Tangan_Bibir', X, q, 'Plastik_Halus', -.012, .0005, .001, sr=.012); c = np.mean(q, 0); R = [[(c[0]+(a-c[0])*k, c[1]+(b-c[1])*k+dz, z) for a, b in bulat(q, .012, 5)] for z, k, dz in ((.655, .975, 0), (.55, .955, .034), (.40, .93, .055))]; loft('Sandaran_Kotak', R, 'Dasbor_Gelap', tutup=True, uv=14., sudut=50)
    sz = np.array([(r[0][2], max(p[1] for p in r)) for r in R]); sl = float(np.interp(.605, sz[::-1, 0], sz[::-1, 1])); kartu('Label_Avanza', lambda a, b, h: B(-.013+a, sl+.0006+h*.93-b*.29, .605+b*.93+h*.36), -.055, .055, -.0094, .0094, 'Label_Avanza')
def sabuk():
    for sx, t in ((-1, 'L'), (1, 'R')):
        # depan: cincin atas, anyaman, lidah
        x = lambda s, z, o=.030: sx*(float(D.f([(s, z)])[0])-o); zc, sc = 1.292, 1.512; X = lambda a, b, h: B(sx*(abs(x(sc, zc))-h), sc+a, zc+b); duri(f'Sabuk_Cincin_{t}', X, bulat([(-.040, -.010), (.040, -.010), (.030, .030), (.014, .060), (-.014, .060), (-.030, .030)], .012, 5), 'Trim_Terang', -.012, .008, .005); duri(f'Sabuk_Ring_{t}', X, bulat([(-.038, -.026), (.038, -.026), (.034, .004), (-.034, .004)], .010, 5), 'Trim_Terang', .006, .017, .003)
        J = [(x(1.512, 1.27, .046), 1.512, 1.272), (x(1.514, 1.10, .046), 1.514, 1.10), (x(1.52, .80, .046), 1.520, .80), (x(1.53, .46, .035), 1.530, .46)]; J = halusi(J, 14); strip(f'Sabuk_Depan_{t}', J, .047, .0014, 'Sabuk', (-sx, 0, 0), c=.05)
        z = 1.045; xl = float(np.interp(-z, -np.array(J)[:, 2], np.array(J)[:, 0])); Y = lambda a, b, h: B(sx*(abs(xl)-h), 1.514+a, z+b); duri(f'Sabuk_Lidah_{t}', Y, bulat([(-.035, .010), (.035, .012), (.030, -.012), (.012, -.018), (-.012, -.018), (-.030, -.012)], .005, 4), 'Plastik_Halus', -.004, .005, .002); duri(f'Sabuk_Lidah_Logam_{t}', Y, [(-.012, -.016), (.012, -.016), (.011, -.052), (-.011, -.052)], 'Krom_Satin', .0, .0022, .0005, [[(-.006, -.032), (.006, -.032), (.006, -.044), (-.006, -.044)]], sr=.003)
        # baris kedua
        J = [(x(2.52, 1.33, .030), 2.520, 1.322), (x(2.50, 1.15, .035), 2.500, 1.15), (sx*.655, 2.44, .95), (sx*.655, 2.36, .70)]; strip(f'Sabuk_Belakang_{t}', halusi(J, 14), .046, .0014, 'Sabuk', (-sx, -.3, 0), c=.05); xx = x(2.52, 1.33, .012); Z = lambda a, b, h: B(sx*(abs(xx)-h), 2.52+a, 1.335+b); duri(f'Sabuk_Belakang_Cincin_{t}', Z, bulat([(-.034, -.022), (.034, -.022), (.026, .030), (-.026, .030)], .010, 5), 'Trim_Terang', -.006, .022, .005)
        # gesper merah di samping sandaran
        G = lambda a, b, h: B(sx*.098+a, 1.265+b, .640+h); kotak(f'Gesper_{t}', tuple(sorted((sx*.098-.013, sx*.098+.013))), (1.245, 1.300), (.52, .662), 'Plastik_Halus', .005); duri(f'Gesper_Tombol_{t}', lambda a, b, h: B(sx*.098+a, 1.272+b, .660+h), [(-.0095, -.012), (.0095, -.012), (.0095, .012), (-.0095, .012)], 'Tombol_Gesper', 0, .0045, .0012, sr=.002)
def perlengkapan():
    # pelindung matahari
    zp = lambda s: interp(s, (.78, .97), (1.462, 1.512)); V = bid3((0, .875, zp(.875)), (1, 0, 0), (0, zp(.78)-zp(.97), 0) if 0 else (0, -.19, zp(.78)-zp(.97))); V.n = V.n if V.n[2] < 0 else -V.n; p = V.px
    L = bulat(p([(12, 122), (100, 116), (340, 116), (400, 121), (430, 142), (450, 185), (472, 250), (465, 259), (420, 260), (100, 259), (40, 240), (8, 205)]), .010, 4)
    for sx, n in ((1, 'Kiri'), (-1, 'Kanan')):
        X = lambda a, b, h, sx=sx: V.X(sx*a, b, h); duri(f'Pelindung_Matahari_{n}', X, L, 'Trim_Terang', -.004, .013, .006); c = p([(408, 253)])[0]; duri(f'Pelindung_Jepit_{n}', X, [(c[0]+a, c[1]+b) for a, b in ((-.014, -.005), (.014, -.005), (.014, .005), (-.014, .005))], 'Trim_Terang', 0, .019, .003, sr=.002)
    q = p([(250, 195)])[0]; kartu('Label_Kantung_Udara', V.geser(.0134).X, q[0]-.044, q[0]+.044, q[1]-.056, q[1]+.056, 'Label_Udara', (0, 1, 1, 0))
    # konsol lampu depan
    zp2 = lambda s: 1.503+.16*(s-.82); K = bid3((0, .94, zp2(.94)), (1, 0, 0), (0, -1, -.16)); K.n = K.n if K.n[2] < 0 else -K.n; p = K.px
    duri('Lampu_Kabin_Rumah', K.X, bulat(p([(490, 30), (605, 22), (722, 30), (735, 60), (722, 170), (700, 192), (605, 196), (512, 192), (490, 170), (478, 60)]), .012, 5), 'Trim_Terang', -.03, .012, .008); duri('Lampu_Kabin_Panel', K.X, bulat(p([(503, 52), (709, 52), (700, 182), (516, 182)]), .006, 4), 'Trim_Terang', .004, .0145, .0015)
    for i, Q in enumerate(([(508, 118), (574, 118), (574, 181), (517, 181)], [(639, 118), (704, 118), (697, 181), (639, 181)])): duri(f'Lampu_Kabin_{i+1}', K.X, p(Q), 'Lensa_Lampu', .008, .0165, .002, sr=.003)
    bm = bmesh.new(); c = p([(603, 135)])[0]; cor(bm, lambda a, b, h: K.X(c[0]+a, c[1]+b, h), bulat([(-.012, -.004), (.012, -.004), (.012, .004), (-.012, .004)], .003), (), .012, .0215, 0, .002); new_obj('Lampu_Kabin_Saklar', bm, 'Plastik_Abu'); bm = bmesh.new()
    for u in list(range(512, 570, 7))+list(range(645, 702, 7)):
        for v in range(58, 114, 8): c = p([(u, v)])[0]; pelat(bm, lambda a, b, h, c=c: K.X(c[0]+a, c[1]+b, h), lingkar(0, 0, .0013, 6), (), .0140, .0149, .0002)
    new_obj('Lampu_Kabin_Kisi', bm, 'Plastik_Halus')
    # spion tengah
    M = Bid((0, .735, 1.396), -8., 2.); q = [(u-607, 344-v) for u, v in ((500, 330), (505, 315), (560, 314), (650, 318), (705, 322), (717, 332), (716, 365), (706, 376), (640, 375), (560, 372), (505, 370), (498, 352))]; k = .25/219; f = [(a*k, b*k) for a, b in q]; duri('Spion_Tengah_Rumah', M.X, bulat(f, .006, 4), 'Plastik_Halus', -.030, .004, .010); duri('Spion_Tengah_Kaca', M.X, bulat([(a*.965, b*.90) for a, b in f], .006, 4), 'Cermin', .0035, .0048, .0006); duri('Spion_Tengah_Tuas', M.X, [(-.010, -.038), (.010, -.038), (.012, -.026), (-.012, -.026)], 'Plastik_Halus', -.012, .002, .002)
    pipa('Spion_Tengah_Kaki', [(0, .715, 1.40), (0, .70, 1.425), (0, .700, 1.455)], .009, 'Plastik_Halus'); duri('Penutup_Sensor', lambda a, b, h: B(a, .715+b, float(KACAD.f([(0, .715+b)])[0])-.012-h), bulat([(-.062, -.055), (.062, -.055), (.075, .055), (-.075, .055)], .012), 'Plastik', -.004, .022, .008)
    # pegangan tangan
    for n, sx, s in (('Depan_L', -1, 1.13), ('Belakang_L', -1, 2.10), ('Belakang_R', 1, 2.10)):
        J = halusi([(sx*.578, s-.092, 1.503), (sx*.548, s-.082, 1.520), (sx*.518, s-.060, 1.532), (sx*.510, s, 1.534), (sx*.518, s+.060, 1.532), (sx*.548, s+.082, 1.520), (sx*.578, s+.092, 1.503)], 25); strip(f'Pegangan_{n}', J, np.interp(np.abs(np.linspace(-1, 1, 25)), (0, .7, 1), (.020, .021, .030)), .013, 'Trim_Terang', (-sx*.75, 0, -.66), c=.3)
        for ds in (-.088, .088): kotak(f'Pegangan_{n}_{"AB"[ds > 0]}', tuple(sorted((sx*.560, sx*.592))), (s+ds*1.02-.018, s+ds*1.02+.018), (1.494, 1.535), 'Trim_Terang', .006)
    # peniup udara plafon
    za = lambda s: float(ATAP.f([(0, s)])[0])-.033; R = []
    for t in np.linspace(0, 1, 15): s = 1.55+t*.46; g = float(mulus(t/.18))*float(mulus((1-t)/.18)); w = .085+.030*g; h = .078*g+.002; R.append([(x*w, s, za(s)-h*float(mulus((1.0-abs(x))/.38))+.004) for x in np.linspace(-1, 1, 17)])
    loft('Peniup_Plafon', R, 'Trim_Terang', sudut=60, tebal=.002); bm = bmesh.new(); P0 = lambda x, s, h: B(x, s, za(s)-.0790-h)
    for sx in (-1, 1):
        for i in range(4):
            for j in range(9): x0 = sx*(.044+i*.0075); s0 = 1.665+j*.0265; pelat(bm, lambda a, b, h: P0(x0+a, s0+b, h), [(-.0022, -.0115), (.0022, -.0115), (.0022, .0115), (-.0022, .0115)], (), .0, .0012, .0002)
    for i in range(6): pelat(bm, lambda a, b, h, i=i: P0(-.0225+i*.009+a, 1.815+b, h), [(-.0024, -.035), (.0024, -.035), (.0024, .035), (-.0024, .035)], (), .0, .0012, .0002)
    new_obj('Peniup_Lubang', bm, 'Gelap'); bm = bmesh.new(); putar(bm, P0(0, 1.70, -.002), (0, 0, -1), [(0, .019), (.008, .018), (.010, .015), (.022, .0135), (.024, .011)], 32); new_obj('Peniup_Kenop', bm, 'Plastik_Abu')
    for n, s in (('Tengah', 2.06),): z = za(s); duri('Lampu_Tengah_Rumah', lambda a, b, h: B(a, s+b, z-h), [(-.052, -.026), (.052, -.026), (.052, .026), (-.052, .026)], 'Trim_Terang', -.01, .010, .004, sr=.008); duri('Lampu_Tengah', lambda a, b, h: B(a, s+b, z-h), [(-.046, -.020), (.046, -.020), (.046, .020), (-.046, .020)], 'Lensa_Susu', .004, .0125, .002, sr=.006)
def bukaan():
    """Bingkai bukaan bagasi warna bodi, karet keliling, papan lantai, dan pelat ambang (bentuk dari foto bagasi terbuka)."""
    sj = lambda z: 3.352+(1.30-z)*.8-.050 if z > 1.215 else 3.370; n = 120; T = np.linspace(0, math.tau, n, endpoint=False); L, D2 = [], []
    for t in T:
        c, s_ = math.cos(t), math.sin(t); a = abs(c)**(2/5)*np.sign(c); b = abs(s_)**(2/5)*np.sign(s_); z = 1.070+(.435 if b > 0 else .432)*b; x = a*interp(z, (.64, .90, 1.15, 1.50), (.545, .575, .560, .505)); D2.append((x, sj(z), z))
        zo = 1.075+(.470 if b > 0 else .455)*(abs(s_)**(2/9)*np.sign(s_)); xo = abs(c)**(2/9)*np.sign(c)*interp(zo, (.62, 1.10, 1.20, 1.54), (.650, .655, .640, .560)); L.append((xo, sj(zo), zo))
    L, D2 = np.array(L), np.array(D2); luar = L.copy(); luar[:, 1] += np.interp(L[:, 2], (1.02, 1.20), (.135, .050)); luar[:, 0] *= 1.008
    loft('Bukaan_Bagasi', [luar, L, L*.75+D2*.25-[0, .004, 0], L*.3+D2*.7-[0, .006, 0], D2, D2-[0, .022, 0]], 'Cat', tutup=True, sudut=40); q = D2+[0, .004, 0]; strip('Karet_Bagasi', np.vstack([q, q[:1]])[:-1], .016, .020, 'Karet', (0, 1, 0), tutup=True, c=.45)
    duri('Lantai_Bagasi', lambda a, b, h: B(a, b, .588+h), [(-.50, 3.135), (.50, 3.135), (.50, 3.350), (-.50, 3.350)], 'Karpet_Alas', -.014, .002, .003, sr=.03); kotak('Lantai_Bagasi_Kaki', (.470, .490), (3.15, 3.34), (.420, .580), 'Plastik', .003, True)
    duri('Ambang_Bagasi', lambda a, b, h: B(a, 3.338+h, .612+b), [(-.40, -.03), (.40, -.03), (.40, .012), (.33, .030), (-.33, .030), (-.40, .012)], 'Dasbor_Gelap', -.02, .012, .004, sr=.01); duri('Ambang_Bagasi_Kait_Dasar', lambda a, b, h: B(a, 3.350+h, .620+b), [(-.050, -.018), (.050, -.018), (.050, .018), (-.050, .018)], 'Plastik', -.004, .003, .001, sr=.006); pipa('Ambang_Bagasi_Kait', [(-.018, 3.350, .620), (-.018, 3.366, .620), (.018, 3.366, .620), (.018, 3.350, .620)], .0035, 'Krom_Satin')
def rel_pintu():
    """Isi celah antara tepi plafon dan rel atap di atas pintu."""
    R = []
    for s in np.linspace(.95, 2.60, 30): xe = interp(s, (.752, .90, 1.02, 3.0, 3.24), (.545, .575, .612, .592, .565)); ze = interp(s, (.85, .95, 1.05, 2.9), (1.470, 1.482, 1.500, 1.498)); zr = lambda x: float(min(ATAP.f([(x, s)])[0], 9))-.014; R.append([(xe-.006, s, ze+.004), (xe+.006, s, ze+.002), (xe+.014, s, min(ze+.010, zr(xe+.014))), (xe+.014, s, min(ze+.022, zr(xe+.014))), (xe-.010, s, min(ze+.040, zr(xe-.010)))])
    loft('Rel_Pintu', R, 'Karet', cermin=True, sudut=50, tebal=.002)
def kabin(): bukaan(); rel_pintu(); plafon(); pilar(); pintu(); belakang(); lantai(); konsol_belakang(); sabuk(); perlengkapan()
