"""Lapisan dalam kabin Brio RS: plafon abu terang, pilar, panel pintu hitam, trim belakang, karpet, sabuk, spion tengah. Garis jendela diambil dari bodi terukur, bentuk pintu dari foto oto.com."""
import math
import bmesh, bpy, numpy as np
from .ruang import *
from .bantu import cekung
from .dasar import Medan, lembar
from . import bentuk as bt
from .bentuk import KACAD, zatap, KELW, KELT, KELF, KELR, KACAS, PINA, PINB, PINC, BAWAH
from .kolong import kotak, pipa
SAB = lambda s: float(np.interp(s, KELW[:, 1], KELW[:, 2]))                      # garis sabuk luar
_kl = np.vstack([KELW, KELT, KELF, KELR]); _f = lambda s, z: np.stack([np.ones_like(s), s, z, s*s, z*z, s*z, s*z*z], -1); _k = np.linalg.lstsq(_f(_kl[:, 1]-1.4, _kl[:, 2]-1.1), _kl[:, 0], rcond=None)[0]
class Dalam(Medan):
    """Dinding dalam x = f(s,z): ikut kaca di atas sabuk, panel pintu di bawahnya; normal ke dalam."""
    def __init__(m): m.j = 'S'; m.a, m.b, m.c, m.t = m.U['S']; m.tambah = []
    def dasar(m, q):
        s, z = np.atleast_2d(np.array(q, float)).T; a = _f(np.clip(s, .3, 2.5)-1.4, np.clip(z, .92, 1.42)-1.1)@_k-.030; b = np.interp(z, (.28, .45, .70, .85, .95), (.742, .752, .748, .738, .722)); sb = np.interp(s, KELW[:, 1], KELW[:, 2])+.004; w = mulus((z-sb+.02)/.055); return b*(1-w)+np.minimum(a, .755)*w
    def n(m, q): return -Medan.n(m, q)
D = Dalam()
class Samping(Medan):
    """Trim samping bagasi: menyempit di rumah roda, kembali ke bodi di atasnya."""
    def __init__(m): m.j = 'S'; m.a, m.b, m.c, m.t = m.U['S']; m.tambah = []
    def dasar(m, q):
        s, z = np.atleast_2d(np.array(q, float)).T; x = np.interp(z, (.40, .72, .86, .98, 1.06), (.582, .584, .612, .655, .660)); return x-np.interp(s, (2.45, 2.60, 2.72, 2.82), (0, .012, .060, .125))*np.interp(z, (.7, 1.0), (.55, 1.))
    def n(m, q): return -Medan.n(m, q)
DB = Samping()
def titik(L, naik=0., sx=1): L = np.array(L, float); return np.c_[sx*(D.f(L)-naik), L]
def bidm(c, a, b, foto, bawah=False):
    q = Bid(c); q.a = np.array(a, float)/np.linalg.norm(a); b = np.array(b, float); b = b-q.a*(b@q.a); q.b = b/np.linalg.norm(b); q.n = np.cross(q.a, q.b); q.foto = foto
    if bawah and q.n[2] > 0: q.n = -q.n
    return q
def tempel_D(s, z, sx, naik=0.):
    """Koordinat (a ke belakang, b ke atas, n ke dalam) menempel di dinding dalam."""
    x = float(D.f([(s, z)])[0])-naik; e = .02; ns = (D.f([(s+e, z)])[0]-D.f([(s-e, z)])[0])/2/e; nz = (D.f([(s, z+e)])[0]-D.f([(s, z-e)])[0])/2/e; return lambda a, b, h: B(sx*(x+ns*a+nz*b-h), s+a, z+b)

def tepi(s): return interp(s, (.86, .95, 1.10, 1.45, 1.80, 2.10, 2.30, 2.50), (.535, .575, .583, .580, .560, .545, .520, .490)), interp(s, (.86, .95, 1.10, 1.45, 1.80, 2.10, 2.30, 2.50), (1.318, 1.342, 1.366, 1.386, 1.382, 1.352, 1.318, 1.300))
def zplafon(x, s):
    zc = float(zatap(0, s))-interp(s, (.86, .95, 1.2, 1.6, 2.2, 2.5), (.030, .036, .045, .045, .042, .040)); xe, ze = tepi(s); w = float(mulus((abs(x)/xe-.66)/.34)); return min((zc-.035*(x/.5)**2)*(1-w)+ze*w, float(zatap(min(abs(x), .5), s))-.012)
def plafon():
    loft('Plafon', [[(t*tepi(s)[0], s, zplafon(t*tepi(s)[0], s)) for t in np.linspace(-1, 1, 43)] for s in np.linspace(.862, 2.500, 60)], 'Plafon', uv=9., sudut=60, tebal=.003); R = []
    for s in np.linspace(.90, 2.12, 50): x, z = tepi(s); xd = float(D.f([(s, min(z+.004, 1.40))])[0]); R.append([(x-.010, s, z+.004), (x+.002, s, z-.003), (max(x+.010, xd-.004), s, z-.008), (max(x+.014, xd+.010), s, z+.006)])
    loft('Plafon_Tepi', R, 'Karet', cermin=True, sudut=50)
def pilar():
    # pilar A: dari tepi kaca depan ke tepi depan jendela pintu (hitam seperti di K1)
    a = np.array([(x-.016, s, float(KACAD.f([(x-.016, s)])[0])-.014) for x, s, _ in KACAS[::-1]]); a = np.vstack([a, [(.668, .275, 1.005)]]); e = KELF[KELF[:, 1] > .30][::-1]; b = np.array([(float(D.f([(s+.006, z-.004)])[0]), s+.006, z-.004) for _, s, z in e]); a, b = halusi(a, 40), halusi(b, 40); R = []
    for p, q in zip(a, b): k = np.linalg.norm(q-p); n = np.array([-1, .75, -.60]); n /= np.linalg.norm(n); R.append([p+(q-p)*t+n*((k*.06+.010)*math.sin(math.pi*t)**.5) for t in np.linspace(0, 1, 13)])
    # sambungan ke plafon: tepi dalam ikut tepi plafon, tepi luar ikut garis atas jendela, ujungnya menyelip di balik karet
    ka = KELT[KELT[:, 1].argsort()]; sa, sb = a[0][1], b[0][1]; s2 = 1.24
    for t in np.linspace(0, 1, 17)[1:]:
        u = sa+(s2-sa)*t; v = sb+(s2-sb)*t; m = float(mulus(t/.35)); xt, zt = tepi(max(u, .862)); p = np.array([a[0][0]*(1-m)+(xt-.004)*m, u, a[0][2]*(1-m)+(zt+.003)*m]); zq = float(np.interp(v, ka[:, 1], ka[:, 2]))-.004; q = np.array([float(D.f([(v, zq)])[0]), v, zq])
        k = np.linalg.norm(q-p); n = np.array([-1, .75*(1-t), -.60]); n /= np.linalg.norm(n); R.insert(0, [p+(q-p)*w+n*((k*.06+.010)*(1-t)*math.sin(math.pi*w)**.5) for w in np.linspace(0, 1, 13)])
    loft('Pilar_A', R, 'Trim_Gelap', cermin=True, sudut=60, uv=14., tebal=.002)
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')): X = tempel_D(.455, .952, sx); duri(f'Segitiga_Spion_{t}', X, bulat([(-.004, -.050), (.075, -.045), (.075, .075), (.058, .085), (.040, .085), (.014, .015)], .010), 'Trim_Gelap', -.006, .008, .004)
    # pilar B: atas hitam, bawah melebar ke ambang
    lembar('Pilar_B_Atas', D, bulat([(1.402, 1.400), (1.530, 1.400), (1.540, 1.10), (1.565, .97), (1.392, .97), (1.400, 1.10)], .02, 4), (), 'Trim_Gelap', naik=.020, r=.012, sisip=.014, h=.025, uv=14.); lembar('Pilar_B_Bawah', D, [(1.405, .985), (1.555, .985), (1.570, .60), (1.590, .29), (1.385, .29), (1.400, .60)], (), 'Dasbor_Gelap', naik=.014, r=.010, sisip=.03, h=.035, uv=14.)
    # bingkai dalam jendela pintu
    g = lambda L, ds, dz: [(float(s)+ds, float(z)+dz) for _, s, z in L]; f = KELF[(KELF[:, 1] > .43)]; t1 = KELT[(KELT[:, 1] > 1.10) & (KELT[:, 1] < 1.40)][::-1]; j1 = bulat([(1.394, SAB(1.394)+.012), (.500, SAB(.5)+.012)]+g(f[::4], .014, -.014)+g(t1[::4], 0, -.014)+[(1.394, 1.389)], .008, 3); l1 = [(1.420, SAB(1.42)-.02), (.40, SAB(.45)-.02)]+g(KELF[KELF[:, 1] > .33][::4], -.004, .004)+g(t1[::4], 0, .010)+[(1.420, 1.414)]; lembar('Bingkai_Dalam_Depan', D, l1, [j1], 'Karet', naik=.004, r=.003, sisip=.02, h=.03)
    t2 = KELT[(KELT[:, 1] > 1.56) & (KELT[:, 1] < 2.10)][::-1]; k2 = KELR[KELR[:, 1] < 2.36][::-1]; j2 = bulat([(1.560, SAB(1.56)+.012)]+[(1.560, 1.389)]+g(t2[::4], 0, -.014)+g(k2[::3], -.010, -.014)+[(2.320, SAB(2.30)+.040), (2.18, SAB(2.18)+.012), (1.886, SAB(1.886)+.012)], .008, 3); l2 = [(1.535, SAB(1.535)-.02), (1.535, 1.414)]+g(t2[::4], 0, .010)+g(k2[::3], .004, .008)+[(2.400, 1.20), (2.375, 1.08), (2.18, SAB(2.18)-.02), (1.886, SAB(1.886)-.02)]; lembar('Bingkai_Dalam_Belakang', D, l2, [j2], 'Karet', naik=.004, r=.003, sisip=.02, h=.03)
    # pilar C abu terang dan lis atas pintu bagasi
    L = halusi(np.array([(float(D.f([(s_, z_)])[0])-.004, s_, z_) for s_, z_ in ((2.10, 1.352), (2.20, 1.315), (2.30, 1.268), (2.372, 1.215), (2.392, 1.150), (2.384, 1.085), (2.376, 1.030))]), 30); U = halusi(np.array([(.530, 2.12, 1.358), (.512, 2.33, 1.314), (.488, 2.500, 1.300), (.506, 2.585, 1.225), (.545, 2.660, 1.120), (.560, 2.700, 1.030)]), 30); loft('Pilar_C_Dalam', [[p+(q-p)*t-np.array([.6, .25, .55])*.022*math.sin(math.pi*t) for t in np.linspace(0, 1, 11)] for p, q in zip(L, U)], 'Plafon', cermin=True, sudut=60, uv=9., tebal=.002)
    xe, ze = tepi(2.5); loft('Plafon_Lis_Belakang', [[(x, 2.495, zplafon(x, 2.495)+.001), (x, 2.522, zplafon(x, 2.495)-.006), (x, 2.548, zplafon(x, 2.495)+.004), (x, 2.552, zplafon(x, 2.495)+.022)] for x in np.linspace(-.488, .488, 31)], 'Plafon', sudut=50, uv=9.)
def _lis(nama, L, w, mat, naik=.006, t=.006, n=60, c=.3):
    L = halusi(np.array(L, float), n)
    for sx, q in ((-1, 'L'), (1, 'R')): strip(f'{nama}_{q}', titik(L, naik, sx), w, t, mat, (-sx, 0, .12), c=c)
def _sandaran(nama, s0, s1, zt, w=.070, turun=.10, mat='Dasbor', n=26):
    """Sandaran tangan pintu dengan ceruk tarik di atasnya."""
    R = []
    for i in range(n): t = i/(n-1); s = s0+(s1-s0)*t; k = float(mulus(t/.10)**.5*mulus((1-t)/.06)**.5); g = w*(.25+.75*k); z = zt(s); xi = float(D.f([(s, z)])[0]); R.append([(xi+.006, s, z+.012), (xi-g*.30, s, z+.012), (xi-g*.62, s, z+.010), (xi-g*.90, s, z+.004), (xi-g, s, z-.010), (xi-g*.96, s, z-.030), (xi-g*.74, s, z-.058), (xi-g*.30, s, z-turun*.88), (xi+.006, s, z-turun)])
    loft(nama, np.array([contoh2(halusi(r, 30), 24) for r in R]), mat, cermin=True, uv=14., sudut=60, ujung=(True, True)); return lambda s, u: (float(D.f([(s, zt(s))])[0])-w*u, zt(s)+.0125-.010*max(0, (u-.6)/.4)**2)
def _speaker(n, s, z, r):
    for sx, t in ((-1, 'L'), (1, 'R')):
        X = tempel_D(s, z, sx); duri(f'Speaker_{n}_{t}', X, lingkar(0, 0, r, 64), 'Plastik', 0, .016, .004, [lingkar(0, 0, r*.86, 64)]); duri(f'Speaker_{n}_{t}_Dasar', X, lingkar(0, 0, r*.87, 64), 'Gelap', 0, .008, .001); bm = bmesh.new(); h = .0074
        for i in range(-int(r/h), int(r/h)+1):                          # kisi segi enam terbuka seperti foto
            y = i*h; w = math.sqrt(max(0, (r*.86)**2-y*y))
            if w > .004: pelat(bm, X, [(-w, y-.0009), (w, y-.0009), (w, y+.0009), (-w, y+.0009)], (), .0095, .0135, .0003)
        for i in range(-int(r/.0125), int(r/.0125)+1):
            x = i*.0125; w = math.sqrt(max(0, (r*.86)**2-x*x))
            if w > .004: pelat(bm, X, [(x-.0008, -w), (x+.0008, -w), (x+.0008, w), (x-.0008, w)], (), .0095, .0130, .0003)
        new_obj(f'Speaker_{n}_{t}_Kisi', bm, 'Hitam_Kisi', sharp_angle=30)
def _botol(n, s0, s1, z0, z1, d=.058):
    """Kantong botol menonjol dengan bibir terbuka."""
    for sx, t in ((-1, 'L'), (1, 'R')):
        X = tempel_D((s0+s1)/2, (z0+z1)/2, sx); w, h = (s1-s0)/2, (z1-z0)/2; FF = np.linspace(0, math.pi, 25); f = lambda y, k, g: [((-w*k*math.cos(q)), y+.012*math.cos(q), g*math.sin(q)**.55) for q in FF]; Y = lambda p: (lambda v: (v.x, 1.2025-v.y, v.z))(X(*p)); R = [[Y(p) for p in f(y, k, g)] for y, k, g in ((-h, .55, .002), (-h*.94, .66, d*.35), (-h*.75, .78, d*.70), (-h*.2, .92, d*.92), (h*.6, 1., d), (h*.93, 1.02, d*1.03), (h, 1.02, d*1.02), (h*.99, .97, d*.92), (h*.6, .93, d*.86), (-h*.5, .80, d*.70))]; loft(f'Pintu_{n}_Botol_{t}', R, 'Dasbor_Gelap', sudut=60, uv=14.)
def _gagang(n, s, z):
    """Gagang dalam: mangkuk lonjong dan tuas perak."""
    g = bulat([(s-.062, z-.020), (s+.058, z-.024), (s+.062, z+.022), (s-.058, z+.026)], .012, 5); c = np.mean(g, 0); lembar(f'Pintu_{n}_Mangkuk_Bingkai', D, [tuple(c+(np.array(p)-c)*[1.13, 1.26]) for p in g], [g], 'Plastik_Halus', naik=.0135, r=.003, sisip=.008, h=.02); lembar(f'Pintu_{n}_Mangkuk', D, g, (), 'Gelap_Halus', naik=.000, r=.002, sisip=.004, h=.02)
    for sx, t in ((-1, 'L'), (1, 'R')): X = tempel_D(s, z, sx); duri(f'Gagang_Dalam_{n}_{t}', X, bulat([(-.052, -.010), (.030, -.012), (.044, .000), (.034, .012), (-.050, .014)], .005), 'Krom_Satin', .006, .0165, .004); duri(f'Gagang_Dalam_{n}_{t}_Kunci', X, bulat([(.046, -.008), (.056, -.008), (.056, .012), (.046, .012)], .002), 'Plastik_Tombol', .002, .012, .002)
def _saklar(n, zf, s0, s1, sx, tb, ikon=None):
    """Panel saklar jendela di permukaan sandaran; tb = [(pecahan s, pecahan u, setengah panjang, setengah lebar)]."""
    P = lambda a, u, h=0.: (lambda q: np.array([sx*(q[0]+0), s0+(s1-s0)*a, q[1]+h]))(zf(s0+(s1-s0)*a, u)); no = np.array([-sx*.10, 0, 1.]); loft(f'Saklar_Pintu_{n}_Panel', [[P(a, u, .0010) for u in np.linspace(.16, .82, 6)] for a in np.linspace(0, 1, 14)], 'Hitam_Kilap', sudut=60, tebal=.002); L = s1-s0; W_ = abs(zf(s0, .1)[0]-zf(s0, .9)[0])/.8
    for i, (a, u, pa, pu) in enumerate(tb): X = lambda b, c, h, a=a, u=u: B(*P(a+b/L, u+c/W_, .0018+h+max(0, -b)*.28)); duri(f'Saklar_Pintu_{n}_{i+1}', X, bulat([(-pa, -pu), (pa, -pu), (pa, pu), (-pa, pu)], .0022), 'Plastik_Tombol', -.001, .0050, .0014)
    if ikon: kartu(f'Saklar_Pintu_{n}_Ikon', lambda b, c, h: B(*P(b, .16+.66*c, .0112+h)), 0, 1, 0, 1, 'Ikon_Jendela')
def pintu():
    zb = lambda s, d: (s, SAB(s)+d); dep = [(1.408, SAB(1.40)-.001), (1.412, .60), (1.418, .312), (.520, .312), (.460, .40), (.440, .60), (.446, .80), (.462, SAB(.56)-.030)]; atas = [zb(s, -.001) for s in np.linspace(.56, 1.39, 9)]; lembar('Pintu_Depan_Dasar', D, atas+dep, (), 'Dasbor_Gelap', naik=.004, r=.004, sisip=.03, h=.03, uv=14.)
    lembar('Pintu_Depan_Atas', D, bulat([zb(s, 0) for s in np.linspace(.50, 1.402, 9)]+[(1.404, .800), (1.20, .782), (1.00, .770), (.84, .770), (.70, .785), (.56, .800), (.470, .815), (.474, .875)], .010, 4), (), 'Dasbor', naik=.018, r=.014, sisip=.016, h=.024, uv=14.)
    z1 = lambda s: .735-.022*(s-.9)/.5; f1 = _sandaran('Pintu_Depan_Sandaran', .800, 1.402, z1); None
    for sx, t in ((-1, 'L'), (1, 'R')): loft(f'Pintu_Depan_Tarikan_{t}', [[(sx*(f1(s, u)[0]), s, f1(s, u)[1]+.0004+dz) for u, dz in ((.16, 0), (.18, -.022), (.52, -.022), (.55, 0))] for s in np.linspace(1.075, 1.215, 12)], 'Gelap', sudut=30)
    _gagang('Depan', .660, .838); _saklar('Pengemudi', f1, .870, 1.055, 1, [(.60, .34, .010, .0085), (.60, .66, .010, .0085), (.82, .34, .010, .0085), (.82, .66, .010, .0085), (.32, .34, .0075, .0065), (.32, .66, .0075, .0065)]); _saklar('Penumpang', f1, .960, 1.050, -1, [(.5, .5, .014, .0095)])
    lembar('Pintu_Depan_Saku', D, bulat([(.66, .318), (1.36, .318), (1.365, .43), (1.10, .455), (.78, .47), (.70, .44)], .03, 5), (), 'Dasbor_Gelap', naik=.030, r=.014, sisip=.030, h=.03, uv=14.); lembar('Pintu_Depan_Saku_Celah', D, bulat([(.96, .468), (1.33, .444), (1.33, .458), (.96, .484)], .005), (), 'Gelap', naik=.0055, r=.001, sisip=.004, h=.01); _speaker('Depan', .600, .505, .088); _botol('Depan', .705, .855, .350, .545)
    # ---- pintu belakang; tepi belakang mengikuti celah bodi
    c = PINC[(PINC[:, 2] > .33) & (PINC[:, 2] < 1.10)]; blk = [(float(s)-.030, float(z)) for _, s, z in c[::5]]; blk = blk if blk[0][1] < blk[-1][1] else blk[::-1]; at = [zb(s, -.001) for s in np.linspace(2.30, 1.55, 9)]; lembar('Pintu_Belakang_Dasar', D, blk+at+[(1.545, .60), (1.560, .318), (1.88, .318)], (), 'Dasbor_Gelap', naik=.004, r=.004, sisip=.03, h=.03, uv=14.)
    lembar('Pintu_Belakang_Atas', D, bulat([zb(s, 0) for s in np.linspace(2.27, 1.552, 8)]+[(1.550, .830), (1.72, .812), (1.92, .806), (2.10, .815), (2.24, .850), (2.305, .915)], .010, 4), (), 'Dasbor', naik=.018, r=.014, sisip=.016, h=.024, uv=14.); z2 = lambda s: .755-.014*(s-1.6)/.4; f2 = _sandaran('Pintu_Belakang_Sandaran', 1.640, 2.120, z2, .060, .092); _gagang('Belakang', 1.700, .872); [_saklar(f'Belakang_{t}', f2, 1.735, 1.815, sx, [(.5, .5, .014, .0095)]) for sx, t in ((-1, 'L'), (1, 'R'))]
    for sx, t in ((-1, 'L'), (1, 'R')): loft(f'Pintu_Belakang_Tarikan_{t}', [[(sx*(f2(s, u)[0]), s, f2(s, u)[1]+.0004+dz) for u, dz in ((.16, 0), (.18, -.020), (.52, -.020), (.55, 0))] for s in np.linspace(1.850, 1.975, 12)], 'Gelap', sudut=30)
    _botol('Belakang', 1.600, 1.745, .355, .540, .052); _speaker('Belakang', 1.880, .520, .075)
def belakang():
    """Trim samping bagasi, rak, bukaan dan sisi dalam pintu bagasi."""
    lembar('Trim_Samping_Belakang', DB, bulat([(2.120, .42), (2.785, .42), (2.790, .86), (2.750, 1.045), (2.46, 1.045), (2.385, .98), (2.330, .80), (2.20, .66), (2.120, .60)], .02, 4), (), 'Dasbor_Gelap', naik=.0, r=.008, sisip=.02, h=.05, uv=14.)
    for sx, t in ((-1, 'L'), (1, 'R')): loft(f'Trim_Bahu_Belakang_{t}', [[(sx*x, s, z) for x, z in ((float(DB.f([(s, 1.03)])[0])-.004, 1.032), (float(DB.f([(s, 1.03)])[0])+.010, 1.048), (float(DB.f([(s, 1.03)])[0])+.045, 1.050))] for s in np.linspace(2.45, 2.76, 12)], 'Dasbor_Gelap', sudut=50)
    kotak('Isi_Rumah_Roda', (.572, .612), (2.02, 2.36), (.40, .66), 'Dasbor_Gelap', .012, True); kotak('Isi_Rumah_Roda_Atas', (.600, .745), (2.02, 2.36), (.625, .66), 'Dasbor_Gelap', .010, True)
    # rak penutup bagasi bertumpu di bahu trim
    lu = bulat([(-.585, 2.515), (.585, 2.515), (.560, 2.690), (.520, 2.735), (-.520, 2.735), (-.560, 2.690)], .02, 5); duri('Rak_Bagasi', lambda a, b, h: B(a, b, 1.000+h), lu, 'Dasbor_Gelap', -.012, .004, .004, box=14.); [strip(f'Rak_Alur_{i+1}', [(-.50, s, 1.0042), (.50, s, 1.0042)], .004, .0008, 'Garis_Gelap', (0, 0, 1)) for i, s in enumerate((2.56, 2.69))]
    for sx, t in ((-1, 'L'), (1, 'R')): pipa(f'Rak_Tali_{t}', [(sx*.42, 2.728, 1.004), (sx*.44, 2.745, 1.05), (sx*.455, 2.742, 1.10)], .0022, 'Karet')
    n = 96; T = np.linspace(0, math.tau, n, endpoint=False); sq = lambda t, k: (np.sign(math.cos(t))*abs(math.cos(t))**k, np.sign(math.sin(t))*abs(math.sin(t))**k)
    # bingkai bukaan bagasi mengikuti garis celah pintu bagasi terukur
    G = np.vstack([bt.BAG, ]); print('BAG', bt.BAG[0].round(3), bt.BAG[-1].round(3)); se = lambda z: interp(z, (.56, .70, .85, 1.03, 1.12, 1.25, 1.34, 1.40), (2.835, 2.835, 2.812, 2.755, 2.715, 2.635, 2.580, 2.535)); xw = lambda z: interp(z, (.56, .70, .85, 1.03, 1.12, 1.25, 1.36), (.455, .470, .500, .520, .510, .478, .445)); L = []
    for t in T: a, b = sq(t, .40); z = .955+.395*b; L.append((a*xw(z), se(z), z))
    L = np.array(L); c = L.mean(0); u = lambda k, ds: np.c_[c[0]+(L[:, 0]-c[0])*k, L[:, 1]+ds, c[2]+(L[:, 2]-c[2])*k]; loft('Bukaan_Bagasi', [u(1.10, .012), u(1.06, .014), u(1.0, .004), u(.985, -.010), u(.985, -.045), u(1.03, -.075)], 'Trim_Gelap', tutup=True, sudut=50); strip('Karet_Bagasi', u(1.012, .012), .013, .016, 'Karet', (0, 1, 0), tutup=True, c=.45)
    duri('Lantai_Bagasi', lambda a, b, h: B(a, b, .545+h), bulat([(-.575, 2.46), (.575, 2.46), (.560, 2.70), (.465, 2.815), (-.465, 2.815), (-.560, 2.70)], .01), 'Karpet_Alas', -.012, .004, .003, box=12.); duri('Lantai_Bagasi_Tarikan', lambda a, b, h: B(a, 2.765+b, .5485+h), bulat([(-.045, -.012), (.045, -.012), (.045, .012), (-.045, .012)], .008), 'Karpet', -.002, .0016, .001); duri('Ambang_Bagasi', lambda a, b, h: B(a, 2.822+b, .560+h), bulat([(-.47, -.022), (.47, -.022), (.45, .022), (-.45, .022)], .01), 'Dasbor_Gelap', -.05, .012, .005); pipa('Ambang_Bagasi_Kait', [(-.018, 2.826, .570), (-.018, 2.826, .590), (.018, 2.826, .590), (.018, 2.826, .570)], .0035, 'Krom_Satin')
def bagasi_dalam():
    """Sisi dalam pintu bagasi: bingkai kaca dan panel bawah hitam, mengikuti kulit luar terukur."""
    from .buntut import MBG, MKB, _kt, GLS
    zb = np.linspace(.700, 1.015, 12); b = bt.BAG[np.argsort(bt.BAG[:, 2])]; w = lambda z: float(np.interp(z, b[:, 2], np.abs(b[:, 0]))); R = []
    for z in zb:
        k = w(z)-.030; x = np.r_[-1, -.985, -.95, np.linspace(-.88, .88, 17), .95, .985, 1]*k; P = bt.jatuh(MBG, np.c_[x, np.full(len(x), 2.92), np.full(len(x), z)]); e = np.clip((1-np.abs(x)/k)/.10, 0, 1); v = min(1, (z-.695)/.03, (1.03-z)/.03); P[:, 1] -= .020+.030*mulus(e)*max(0, v)**.5; R.append(P)
    loft('Bagasi_Dalam_Bawah', R, 'Dasbor_Gelap', uv=14., sudut=40, tebal=.003); m = R[4]; duri('Bagasi_Dalam_Tarikan', lambda a, c, h: B(a, float(np.interp(a, m[:, 0], m[:, 1]))-.001-h, float(zb[4])+c), bulat([(.13, -.022), (.27, -.022), (.27, .022), (.13, .022)], .010), 'Gelap_Halus', -.004, .004, .002)
    L = np.vstack([bt.KCT[::-1], GLS[::-1][1:], _kt[::-1][1:]]); L[0, 0] = 0; L = np.vstack([L, (L*[-1, 1, 1])[::-1][1:-1]]); L = contoh2(np.vstack([L, L[:1]]), 141)[:-1]; c = L.mean(0); q = lambda k, d: (lambda P: np.array([[p[0], p[1]-d*.72, p[2]-d*.70] for p in P]))(bt.jatuh(MKB, c+(L-c)*k)); loft('Bagasi_Dalam_Atas', [q(1.0, .022), q(.985, .034), q(.93, .038), q(.885, .026), q(.875, .008)], 'Trim_Gelap', tutup=True, sudut=50, uv=14.)
def lantai():
    X = np.array([-.735, -.728, -.68, -.48, -.32, -.20, -.16, -.10, 0, .10, .16, .20, .32, .48, .68, .728, .735]); R = []
    for s, z, t, w in ((.300, .700, .0, .70), (.330, .560, .03, .72), (.375, .430, .08, .735), (.450, .315, .12, .735), (.54, .262, .13, .735), (.70, .248, .125, .735), (1.4, .247, .10, .735), (1.80, .250, .085, .735), (1.88, .275, .07, .735), (1.96, .345, .03, .60), (2.04, .405, .0, .585), (2.50, .420, 0, .585), (2.52, .520, 0, .585), (2.82, .520, 0, .47)): R.append([(max(-w, min(w, x)), s, z+t*math.exp(-(x/.15)**4)+(.04 if abs(x) > .73 and w > .72 else 0)) for x in X])
    loft('Karpet', R, 'Karpet', uv=12., sudut=60, tebal=.003); kotak('Trim_Kaki', (.700, .742), (.40, .52), (.27, .80), 'Dasbor_Gelap', .012, True); kotak('Ambang_Pintu_Dalam', (.690, .765), (.50, 1.93), (.246, .292), 'Dasbor_Gelap', .010, True)
    for n, x0, x1, s0, s1 in (('Kiri', -.66, -.17, .52, .98), ('Kanan', .17, .66, .52, .98), ('Kiri_2', -.62, -.17, 1.50, 1.80), ('Kanan_2', .17, .62, 1.50, 1.80)): duri(f'Alas_Kaki_{n}', lambda a, b, h: B(a, b, .254+max(0, .60-b)*.55+h), bulat([(x0+.03, s0), (x1-.03, s0), (x1, s0+.10), (x1, s1), (x0, s1), (x0, s0+.10)], .04), 'Karpet_Alas', -.002, .007, .003, box=12.)
    K = Bid((.205, .475, .345), 40.); duri('Pijakan_Kaki', K.X, bulat([(-.036, -.085), (.036, -.085), (.036, .085), (-.036, .085)], .008), 'Karet', -.03, .006, .003)
def sabuk():
    for sx, t in ((-1, 'L'), (1, 'R')):
        for n, s0, zc, L in (('Depan', 1.468, 1.225, [(1.468, 1.212, .036), (1.472, 1.00, .034), (1.476, .75, .030), (1.480, .42, .030)]), ('Belakang', 2.400, 1.165, [(2.400, 1.150, .040), (2.395, 1.00, .075), (2.350, .82, .135), (2.300, .62, .150), (2.285, .56, .150)])):
            xd = lambda s, z, o: sx*(float(D.f([(s, z)])[0])-o); X = tempel_D(s0, zc, sx, .018 if n == 'Depan' else .030); duri(f'Sabuk_{n}_Cincin_{t}', X, bulat([(-.034, -.014), (.034, -.014), (.028, .022), (.013, .042), (-.013, .042), (-.028, .022)], .012, 5), 'Trim_Gelap', -.014, .010, .005); duri(f'Sabuk_{n}_Ring_{t}', X, bulat([(-.032, -.028), (.032, -.028), (.029, -.002), (-.029, -.002)], .010, 5), 'Trim_Gelap', .006, .019, .004)
            J = halusi([(xd(s, z, o), s, z) for s, z, o in L], 24); strip(f'Sabuk_{n}_{t}', J, .047, .0014, 'Sabuk', (-sx, -.15 if n == 'Depan' else -.55, .2 if n != 'Depan' else 0), c=.05); i = int(len(J)*(.55 if n == 'Depan' else .80)); d = J[i+1]-J[i-1]; d /= np.linalg.norm(d); nr = np.array((-sx, -.15 if n == 'Depan' else -.55, 0.)); nr -= d*(nr@d); nr /= np.linalg.norm(nr); S = np.cross(d, nr); S = S if S[1] > 0 else -S; Y = lambda a, b, h, o=J[i], d=d, S=S, nr=nr: B(*(o+S*a-d*b+nr*h)); duri(f'Sabuk_{n}_Lidah_{t}', Y, bulat([(-.032, .012), (.032, .012), (.028, -.012), (.012, -.018), (-.012, -.018), (-.028, -.012)], .005, 4), 'Plastik_Halus', -.004, .006, .002); duri(f'Sabuk_{n}_Lidah_Logam_{t}', Y, [(-.012, -.016), (.012, -.016), (.011, -.048), (-.011, -.048)], 'Krom_Satin', .0, .0022, .0005, [[(-.006, -.028), (.006, -.028), (.006, -.040), (-.006, -.040)]], sr=.003)
        G = sx*.098; kotak(f'Gesper_{t}', tuple(sorted((G-.012, G+.012))), (1.330, 1.378), (.40, .590), 'Plastik_Halus', .005); duri(f'Gesper_Tombol_{t}', lambda a, b, h: B(G+a, 1.354+b, .588+h), [(-.0085, -.015), (.0085, -.015), (.0085, .015), (-.0085, .015)], 'Tombol_Gesper', 0, .0055, .0012, sr=.002)
def _kaca(q, turun):
    """Piksel K1 -> titik di bawah kaca depan."""
    o, d = sinar('K1', uv(q)); O = []
    for e in d: s = np.linspace(.20, .95, 500); p = o+e*((s-o[1])/e[1])[:, None]; g = p[:, 2]-KACAD.f(np.c_[np.clip(p[:, 0], -.6, .6), s])+turun; i = np.where(np.diff(np.sign(g)) != 0)[0]; O.append(p[i[-1]] if len(i) else p[np.argmin(np.abs(g))])
    return np.array(O)
def perlengkapan():
    # spion tengah: letak dari K1, lebar nyata 245 mm
    qm = uv('445,8 700,6 709,16 708,85 700,98 446,103 437,92 435,18'); ms = .75
    for _ in range(5): M = Bid((0, ms, 0), -3., 0., 'K1'); q = np.array(M.px(qm)); ms = 1.300-(1.300-ms)*.245/np.ptp(q[:, 0])
    f = bulat([tuple(a) for a in q], .008, 5); c = np.mean(f, 0); print('spion tengah s z', round(ms, 3), np.round(c, 3)); duri('Spion_Tengah_Rumah', M.X, f, 'Plastik_Halus', -.026, .004, .010); duri('Spion_Tengah_Kaca', M.X, [tuple(c+(np.array(a)-c)*[.966, .90]) for a in f], 'Cermin', .0035, .0048, .0006); sg = max(.62, ms-.06); pipa('Spion_Tengah_Kaki', [(c[0], ms-.020, c[1]+.005), (c[0], ms-.045, c[1]+.020), (c[0], sg, float(KACAD.f([(0, sg)])[0])-.006)], .008, 'Plastik_Halus'); knop('Spion_Tengah_Tuas', lambda a, b, h: B(c[0]+a, .644+b, 1.238-h), 0, 0, .009, .020, 'Plastik_Tombol', 24)
    # pelindung matahari, lampu plafon, pegangan tangan
    sl = (zplafon(.3, 1.10)-zplafon(.3, .90))/.20
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')):
        V = lambda a, b, h, sx=sx: B(sx*a, .985+b, zplafon(a, .985+b)-.004-h); duri(f'Pelindung_Matahari_{t}', V, bulat([(.080, -.095), (.420, -.095), (.455, -.060), (.450, .060), (.430, .075), (.080, .075)], .018, 5), 'Plafon', -.004, .014, .006, box=9.); pipa(f'Pelindung_Batang_{t}', [(sx*.43, .895, zplafon(.43, .895)-.010), (sx*.25, .893, zplafon(.25, .893)-.012), (sx*.085, .893, zplafon(.085, .893)-.010)], .0045, 'Plafon')
        for n, s in (('Depan', 1.16), ('Belakang', 1.90)):
            if n == 'Depan' and sx > 0: continue
            xe, ze = tepi(s); J = halusi([(sx*(xe-.030), s-.095, ze+.016), (sx*(xe-.062), s-.092, ze-.004), (sx*(xe-.080), s-.070, ze-.014), (sx*(xe-.084), s, ze-.016), (sx*(xe-.080), s+.070, ze-.014), (sx*(xe-.062), s+.092, ze-.004), (sx*(xe-.030), s+.095, ze+.016)], 31); strip(f'Pegangan_{n}_{t}', J, np.interp(np.abs(np.linspace(-1, 1, 31)), (0, .7, 1), (.020, .021, .028)), .012, 'Plafon', (-sx*.55, 0, -.83), c=.3)
    zl = zplafon(0, 1.42); X = lambda a, b, h: B(a, 1.42+b, zplafon(0, 1.42+b)+.001-h); duri('Lampu_Plafon_Rumah', X, bulat([(-.055, -.040), (.055, -.040), (.055, .040), (-.055, .040)], .012), 'Plafon', -.01, .012, .005); duri('Lampu_Plafon', X, bulat([(-.046, -.030), (.020, -.030), (.020, .030), (-.046, .030)], .006), 'Lensa_Lampu', .006, .0150, .003); duri('Lampu_Plafon_Saklar', X, bulat([(.028, -.016), (.044, -.016), (.044, .016), (.028, .016)], .003), 'Plastik_Tombol', .006, .0155, .002)
def semua(): plafon(); pilar(); pintu(); belakang(); bagasi_dalam(); lantai(); sabuk(); perlengkapan()
