"""Lapisan dalam kabin HR-V RS: plafon hitam dengan dua kaca atap, pilar, empat panel pintu berlis merah, trim bagasi, karpet, sabuk, spion tengah.
Garis jendela dari bodi terukur; pintu depan diukur di K1 dan K2 (gagang, lis merah, bibir sandaran, tweeter); pintu belakang mengikuti bahasa bentuk yang sama (perkiraan)."""
import math
import bmesh, bpy, numpy as np
from .ruang import *
from .bantu import cekung, teks3d
from .dasar import Medan, lembar, sinar, HALF_WB
from .alat import _geser, _luas
from . import bentuk as bt, jendela as jd, kolong as _kl
from .bentuk import KACAD, KELW, KELT, KACAS, PINA, PINB, PINC, PAR, ATAPD, SPS, BAGA, BAGB, MBG, MKB, z0, jatuh
from .bodi import KACA_ATAP
from .ruang import jahit
kotak, pipa = _kl.datar(_kl.kotak), _kl.datar(_kl.pipa)
_ur = lambda L: L[L[:, 1].argsort()]
KELW, KELT = _ur(KELW), _ur(KELT); KW1 = KELW[-1]
SAB = lambda s: float(np.interp(s, KELW[:, 1], KELW[:, 2]))                      # garis sabuk luar
_kl_ = np.vstack([KELW, KELT]); _f = lambda s, z: np.stack([np.ones_like(s), s, z, s*s, z*z, s*z, s*z*z], -1); _k = np.linalg.lstsq(_f(_kl_[:, 1]-1.4, _kl_[:, 2]-1.1), _kl_[:, 0], rcond=None)[0]
_ccw = lambda P: (lambda Q: Q if _luas(Q) > 0 else Q[::-1])([tuple(p) for p in P])
KD, KB = (_ccw(jd.S3(r(q))) for q in (jd.KD, jd.KB)); lj = lambda q, d: _ccw(_geser(q, d))     # kaca pintu (s,z); d negatif = melebar
class Dalam(Medan):
    """Dinding dalam x = f(s,z): ikut kaca di atas sabuk, panel pintu di bawahnya; normal ke dalam."""
    def __init__(m): m.j = 'S'; m.a, m.b, m.c, m.t = m.U['S']; m.tambah = []
    def dasar(m, q):
        s, z = np.atleast_2d(np.array(q, float)).T; a = _f(np.clip(s, .45, 2.72)-1.4, np.clip(z, 1.05, 1.47)-1.1)@_k-.030; b = np.interp(z, (.38, .50, .70, .90, 1.0, 1.06), (.768, .776, .776, .770, .764, .756)); sb = np.interp(s, KELW[:, 1], KELW[:, 2])+.004; w = mulus((z-sb+.02)/.055); return b*(1-w)+np.minimum(a, .770)*w
    def n(m, q): return -Medan.n(m, q)
D = Dalam()
class Samping(Medan):
    """Trim samping bagasi: di dalam rumah roda (x 0,600), menyempit ke bukaan pintu bagasi."""
    def __init__(m): m.j = 'S'; m.a, m.b, m.c, m.t = m.U['S']; m.tambah = []
    def dasar(m, q):
        s, z = np.atleast_2d(np.array(q, float)).T; x = np.interp(z, (.60, .82, .92, 1.02, 1.10), (.586, .588, .606, .628, .634)); return x-np.interp(s, (2.95, 3.12, 3.24, 3.32), (0, .014, .052, .092))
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


_pa = _ur(PAR); zatap = lambda x, s: float(z0(s))-(float(z0(s))-float(np.interp(s, _pa[:, 1], _pa[:, 2])))*(abs(x)/float(np.interp(s, _pa[:, 1], _pa[:, 0])))**2.3
_ad = ATAPD[ATAPD[:, 0].argsort()]; SDEP = lambda x: float(np.interp(abs(x), _ad[:, 0], _ad[:, 1]))+.018                     # tepi depan plafon ikut tepi atas kaca depan
def tepi(s): return interp(s, (.86, .95, 1.10, 1.45, 1.80, 2.10, 2.30, 2.50, 2.60), (.560, .585, .592, .590, .580, .566, .550, .522, .505)), interp(s, (.86, .95, 1.10, 1.45, 1.80, 2.10, 2.30, 2.50, 2.60), (1.392, 1.414, 1.434, 1.452, 1.446, 1.428, 1.410, 1.392, 1.384))
def zplafon(x, s):
    zc = float(z0(s))-interp(s, (.86, .95, 1.2, 1.6, 2.2, 2.6), (.022, .034, .042, .042, .042, .046)); xe, ze = tepi(s); w = float(mulus((abs(x)/xe-.70)/.32)); return min((zc-.035*(x/.5)**2)*(1-w)+ze*w, zatap(min(abs(x), .54), s)-.012)
class Langit(Medan):
    def __init__(m): m.j = 'T'; m.a, m.b, m.c, m.t = m.U['T']; m.tambah = []
    def dasar(m, q): return np.array([zplafon(a, b) for a, b in np.atleast_2d(np.array(q, float))])
    def n(m, q): return -Medan.n(m, q)
DL = Langit()
def plafon():
    """Plafon hitam satu lembar dengan dua bukaan kaca atap; dinding bukaan naik sampai kulit atap."""
    x = np.linspace(-.578, .578, 41); dp = [(a, SDEP(a)) for a in x]; s = np.linspace(1.02, 2.52, 40); kn = [(tepi(b)[0], b) for b in s]; bl = [(a, 2.565-.020*(a/.5)**2) for a in np.linspace(.50, -.50, 21)]; H = [KACA_ATAP[3], KACA_ATAP[4]]
    lembar('Plafon', DL, dp+kn+bl+[(-a, b) for a, b in kn[::-1]], [lj(q, -.004) for q in H], 'Plafon', naik=0., r=.003, sisip=.006, h=.035, uv=9., cermin=False)
    for n, q in zip(('Depan', 'Belakang'), H):
        q = np.array(_kl.rapat(lj(q, -.004), .03)); q = np.vstack([q, q[:1]]); zb = [zplafon(a, b) for a, b in q]; za = [zatap(a, b)-.004 for a, b in q]; loft(f'Plafon_Bukaan_{n}', [[(a, b, z+.002) for (a, b), z in zip(q, zb)], [(a, b, z) for (a, b), z in zip(q, za)]], 'Plafon', sudut=50, uv=9., tebal=.002)
    R = []
    for s in np.linspace(.99, 2.44, 56): x, z = tepi(s); xd = float(D.f([(s, min(z+.004, 1.46))])[0]); R.append([(x-.010, s, z+.004), (x+.002, s, z-.003), (max(x+.010, xd-.004), s, z-.008), (max(x+.014, xd+.010), s, z+.006)])
    loft('Plafon_Tepi', R, 'Karet', cermin=True, sudut=50)
def pilar():
    # pilar A: dari tepi kaca depan ke tepi depan jendela pintu
    a = np.array([(x-.016, s, float(KACAD.f(KACAD.ke([(x-.016, s, z)]))[0]) if 0 else z-.016) for x, s, z in KACAS[::-1]]); a = a if a[0][2] < a[-1][2] else a[::-1]; e = KELT[(KELT[:, 1] < 1.02)]; e = e if e[0][2] < e[-1][2] else e[::-1]; b = np.array([(float(D.f([(s+.006, z-.004)])[0]), s+.006, z-.004) for _, s, z in e]); a, b = halusi(a, 40), halusi(b, 40); R = []; a, b = a[::-1], b[::-1]
    for p, q in zip(a, b): k = np.linalg.norm(q-p); n = np.array([-1, .75, -.60]); n /= np.linalg.norm(n); R.append([p+(q-p)*t+n*((k*.06+.010)*math.sin(math.pi*t)**.5) for t in np.linspace(0, 1, 13)])
    ka = KELT; sa, sb = a[0][1], b[0][1]; s2 = 1.24                     # sambungan ke plafon
    for t in np.linspace(0, 1, 17)[1:]:
        u = sa+(s2-sa)*t; v = sb+(s2-sb)*t; m = float(mulus(t/.35)); xt, zt = tepi(max(u, .862)); p = np.array([a[0][0]*(1-m)+(xt-.004)*m, u, a[0][2]*(1-m)+(zt+.003)*m]); zq = float(np.interp(v, ka[:, 1], ka[:, 2]))-.004; q = np.array([float(D.f([(v, zq)])[0]), v, zq])
        k = np.linalg.norm(q-p); n = np.array([-1, .75*(1-t), -.60]); n /= np.linalg.norm(n); R.insert(0, [p+(q-p)*w+n*((k*.06+.010)*(1-t)*math.sin(math.pi*w)**.5) for w in np.linspace(0, 1, 13)])
    loft('Pilar_A', R, 'Trim_Gelap', cermin=True, sudut=60, uv=14., tebal=.002)
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')):
        c = np.array([.655, .480, 1.104]); m = bidm(c*[sx, 1, 1], (sx*.52, .84, 0), (0, .10, 1.), 'K2'); m = m if m.n[0]*sx < 0 else bidm(c*[sx, 1, 1], (-sx*.52, -.84, 0), (0, .10, 1.), 'K2')       # tweeter berbingkai krom, letak dari K2
        duri(f'Tweeter_Rumah_{t}', m.X, lingkar(0, 0, .044, 56), 'Trim_Gelap', -.030, .010, .005, [lingkar(0, 0, .0335, 56)]); duri(f'Tweeter_Cincin_{t}', m.X, lingkar(0, 0, .0345, 56), 'Krom_Satin', .002, .0122, .0010, [lingkar(0, 0, .0310, 56)]); duri(f'Tweeter_Kisi_{t}', m.X, lingkar(0, 0, .0312, 48), 'Hitam_Kisi', -.004, .0085, .003)
        X = tempel_D(.60, 1.12, sx); duri(f'Segitiga_Spion_Dalam_{t}', lambda a, b, h, sx=sx: (lambda P: B(sx*(P[0]-h), P[1], P[2]))((float(D.f([(a, b)])[0]), a, b)), bulat([(.508, 1.076), (.626, 1.088), (.612, 1.126), (.655, 1.182), (.650, 1.194), (.585, 1.148)], .006, 4), 'Trim_Gelap', -.006, .010, .003, sr=.012)
    lembar('Pilar_B_Atas', D, bulat([(1.500, .985), (1.506, 1.10), (1.548, 1.440), (1.655, 1.440), (1.633, 1.10), (1.630, .985)], .02, 4), (), 'Trim_Gelap', naik=.020, r=.012, sisip=.014, h=.025, uv=14.); lembar('Pilar_B_Bawah', D, [(1.509, .995), (1.637, .995), (1.616, .60), (1.624, .335), (1.490, .335), (1.509, .60)], (), 'Dasbor_Gelap', naik=.012, r=.010, sisip=.03, h=.035, uv=14.)
    lembar('Bingkai_Dalam_Depan', D, lj(KD, -.026), [lj(KD, .003)], 'Karet', naik=.004, r=.003, sisip=.02, h=.03); lembar('Bingkai_Dalam_Belakang', D, lj(KB, -.026), [lj(KB, .003)], 'Karet', naik=.004, r=.003, sisip=.02, h=.03)
    # pilar C dan D jadi satu: dari pintu belakang ke bukaan pintu bagasi
    L = halusi(np.array([(float(D.f([(s_, z_)])[0])-.006, s_, z_) for s_, z_ in ((2.24, 1.418), (2.38, 1.385), (2.470, 1.325), (2.530, 1.245), (2.556, 1.165), (2.556, 1.085))]), 30); U = halusi(np.array([(.512, 2.545, 1.424), (.512, 2.660, 1.372), (.516, 2.790, 1.302), (.524, 2.910, 1.234), (.536, 3.050, 1.152), (.548, 3.165, 1.085)]), 30); loft('Pilar_C_Dalam', [[p+(q-p)*t-np.array([.75, .10, .45])*(.030*math.sin(math.pi*t)) for t in np.linspace(0, 1, 15)] for p, q in zip(L, U)], 'Trim_Gelap', cermin=True, sudut=60, uv=14., tebal=.002)
    loft('Plafon_Lis_Belakang', [[(x, 2.545-.020*(x/.5)**2, zplafon(x, 2.54)-.002), (x, 2.566-.020*(x/.5)**2, zplafon(x, 2.54)-.008), (x, 2.584-.020*(x/.5)**2, zplafon(x, 2.54)+.002), (x, 2.586-.020*(x/.5)**2, zplafon(x, 2.54)+.024)] for x in np.linspace(-.510, .510, 31)], 'Trim_Gelap', sudut=50, uv=9.)
def _lis(nama, L, w, mat, naik=.006, t=.006, n=60, c=.3):
    L = halusi(np.array(L, float), n)
    for sx, q in ((-1, 'L'), (1, 'R')): strip(f'{nama}_{q}', titik(L, naik, sx), w, t, mat, (-sx, 0, .12), c=c)
def _sandaran(nama, s0, s1, zt, zb, w, mat='Dasbor', n=34):
    """Tonjolan sandaran tangan: puncak zt(s), dasar zb(s), lebar w(s). Bibir atasnya turun ke belakang seperti di K2."""
    R = []
    for i in range(n): t = i/(n-1); s = s0+(s1-s0)*t; g = max(w(s)*float(mulus((1-t)/.05)**.5), .003); z = zt(s); H = z-zb(s); xi = float(D.f([(s, z)])[0])-.004; R.append([(xi+.012, s, z+.002), (xi-g*.30, s, z+.002), (xi-g*.62, s, z), (xi-g*.88, s, z-.004), (xi-g, s, z-.016), (xi-g*.97, s, z-.034), (xi-g*.80, s, z-H*.55), (xi-g*.45, s, z-H*.84), (xi+.012, s, z-H)])
    loft(nama, np.array([contoh2(halusi(q, 30), 24) for q in R]), mat, cermin=True, uv=14., sudut=60, ujung=(True, True)); return lambda s, u: (float(D.f([(s, zt(s))])[0])-.004-w(s)*u, zt(s)+.0022-.007*max(0, (u-.55)/.45)**2)
def _bantal(nama, f, s0, s1, tb=.017):
    """Bantal kulit di atas sandaran, berjahitan merah di tepi luar."""
    R = []; J = []; N = []
    for t in np.linspace(0, 1, 40):
        s = s0+(s1-s0)*t; k = max(.02, float(min(1, (t/.10))*(2-min(1, t/.10)))**.5*float(min(1, (1-t)/.05))**.5); R.append([(f(s, u)[0], s, f(s, u)[1]-.004+(tb+.004)*k*(1-abs(2*(u-.09)/.93-1)**5)**.6) for u in np.linspace(.09, 1.02, 21)])
        if .10 < t < .96: p = R[-1][-4]; J.append((p[0]-.0006, p[1], p[2]+.0006)); N.append((-.5, 0, .85))
    loft(nama, R, 'Kain_Sisi', cermin=True, uv=9.5, sudut=60, ujung=(True, True)); jahit(nama+'_Jahitan', J, N, 'Jahitan_Merah', w=.0012, p=.0050, jarak=.0080, t=.0009, cermin=True)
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
        X = tempel_D((s0+s1)/2, (z0+z1)/2, sx); w, h = (s1-s0)/2, (z1-z0)/2; FF = np.linspace(0, math.pi, 25); f = lambda y, k, g: [((-w*k*math.cos(q)), y+.012*math.cos(q), g*math.sin(q)**.55) for q in FF]; Y = lambda p: (lambda v: (v.x, HALF_WB-v.y, v.z))(X(*p)); R = [[Y(p) for p in f(y, k, g)] for y, k, g in ((-h, .55, .002), (-h*.94, .66, d*.35), (-h*.75, .78, d*.70), (-h*.2, .92, d*.92), (h*.6, 1., d), (h*.93, 1.02, d*1.03), (h, 1.02, d*1.02), (h*.99, .97, d*.92), (h*.6, .93, d*.86), (-h*.5, .80, d*.70))]; loft(f'Pintu_{n}_Botol_{t}', R, 'Dasbor_Gelap', sudut=60, uv=14.)
MKK = [(.924, .975), (.91, 1.001), (.879, 1.007), (.711, 1.000), (.688, .976), (.689, .942), (.706, .906), (.737, .896), (.883, .904), (.912, .934)]   # K2
KRM = [(.899, .966), (.888, .984), (.863, .986), (.713, .979), (.708, .969), (.732, .957), (.765, .922), (.786, .916), (.869, .925), (.891, .947)]
LBG = [(.881, .964), (.868, .9765), (.780, .9765), (.761, .968), (.756, .951), (.773, .930), (.790, .925), (.868, .934), (.877, .943)]
def _gagang(n, ds, dz):
    """Mangkuk gagang, cincin krom penarik, dan tuas kunci bertanda merah; kontur dari K2."""
    q = lambda L, rr: bulat([(a+ds, b+dz) for a, b in L], rr, 5); m = q(MKK, .016); lembar(f'Pintu_{n}_Mangkuk_Bingkai', D, lj(m, -.004), [lj(m, .007)], 'Plastik_Halus', naik=.0125, r=.003, sisip=.012, h=.02); lembar(f'Pintu_{n}_Mangkuk', D, m, (), 'Trim_Gelap', naik=-.012, r=.002, sisip=.004, h=.02)
    lembar(f'Gagang_Dalam_{n}', D, q(KRM, .008), [q(LBG, .007)], 'Krom_Satin', naik=.0085, r=.0030, sisip=.008, h=.012)
    for sx, t in ((-1, 'L'), (1, 'R')): X = tempel_D(.859+ds, .956+dz, sx); duri(f'Gagang_Dalam_{n}_{t}_Kunci', X, bulat([(-.013, -.014), (.012, -.013), (.011, .012), (-.014, .013)], .003), 'Plastik_Tombol', -.010, .002, .002); duri(f'Gagang_Dalam_{n}_{t}_Tanda', X, bulat([(-.0135, -.011), (-.0095, -.011), (-.0100, .010), (-.0140, .010)], .001), 'Merah_Emblem', .001, .0026, .0004)
    return lj(m, .004)
def _saklar(n, zf, s0, s1, sx, tb, ikon=None):
    """Panel saklar jendela di permukaan sandaran; tb = [(pecahan s, pecahan u, setengah panjang, setengah lebar)]."""
    P = lambda a, u, h=0.: (lambda q: np.array([sx*(q[0]+0), s0+(s1-s0)*a, q[1]+h]))(zf(s0+(s1-s0)*a, u)); no = np.array([-sx*.10, 0, 1.]); loft(f'Saklar_Pintu_{n}_Panel', [[P(a, u, .0010) for u in np.linspace(.16, .82, 6)] for a in np.linspace(0, 1, 14)], 'Hitam_Kilap', sudut=60, tebal=.002); L = s1-s0; W_ = abs(zf(s0, .1)[0]-zf(s0, .9)[0])/.8
    for i, (a, u, pa, pu) in enumerate(tb): X = lambda b, c, h, a=a, u=u: B(*P(a+b/L, u+c/W_, .0018+h+max(0, -b)*.28)); duri(f'Saklar_Pintu_{n}_{i+1}', X, bulat([(-pa, -pu), (pa, -pu), (pa, pu), (-pa, pu)], .0022), 'Plastik_Tombol', -.001, .0050, .0014)
    if ikon: kartu(f'Saklar_Pintu_{n}_Ikon', lambda b, c, h: B(*P(b, .16+.66*c, .0112+h)), 0, 1, 0, 1, 'Ikon_Jendela')
_g = lambda *p: halusi(np.array(p, float), 40)
_pas = lambda L, d: [(float(a), float(b)+d) for a, b in L]
C1 = _g((.505, 1.004), (.62, 1.008), (.71, 1.013), (.87, 1.019), (1.01, 1.025), (1.12, 1.017), (1.22, .990), (1.32, .947), (1.40, .917), (1.45, .911)); LM = _g((.555, .870), (.623, .873), (.721, .879), (.885, .888), (1.03, .895), (1.20, .901), (1.34, .905), (1.45, .906)); L3 = _g((.520, .819), (.671, .829), (.851, .841), (1.034, .857), (1.25, .866), (1.50, .870))
C1B = _g((1.632, 1.030), (1.80, 1.040), (2.05, 1.042), (2.20, 1.026), (2.32, .990), (2.42, .950), (2.48, .938)); LMB = _g((1.622, .910), (1.80, .916), (2.05, .923), (2.30, .930), (2.48, .933)); L3B = _g((1.622, .872), (1.85, .880), (2.15, .890), (2.500, .896))
def _panel(n, dasar_, C, M, G, s0, s1, lub, blk):
    """Empat lapis panel pintu: dasar, bantalan atas, sisipan sekitar gagang, lajur bawah, dan lis merah di antaranya."""
    lembar(f'Pintu_{n}_Dasar', D, dasar_, [lub], 'Dasbor_Gelap', naik=.004, r=.004, sisip=.03, h=.03, uv=14.); at = [(s, SAB(s)) for s in np.linspace(s0, s1, 14)]
    lembar(f'Pintu_{n}_Atas', D, _pas(C, .0012)+blk+at[::-1], (), 'Dasbor', naik=.018, r=.011, sisip=.014, h=.024, uv=14.)
    i = [k for k in range(len(C)) if C[k][0] >= M[0][0]-.03]; lembar(f'Pintu_{n}_Sisipan', D, _pas(M, .0062)+_pas(C[i][::-1], -.0012), [lub], 'Trim_Gelap', naik=.0105, r=.004, sisip=.012, h=.022, uv=14.)
    lembar(f'Pintu_{n}_Lajur', D, _pas(G, .0012)+_pas(M[::-1], -.0062), (), 'Dasbor', naik=.0125, r=.005, sisip=.012, h=.022, uv=14.); lembar(f'Pintu_{n}_Lis_Merah', D, _pas(M, -.0052)+_pas(M[::-1], .0052), (), 'Lis_Merah', naik=.0140, r=.0030, sisip=.008, h=.02)
def pintu():
    lb = _gagang('Depan', 0, 0); dasar_ = [(.508, 1.050), (.480, .92), (.468, .78), (.474, .60), (.50, .46), (.56, .402), (1.492, .418), (1.502, .60), (1.500, 1.070)]; dasar_ = dasar_[:-1]+[(s, SAB(s)-.012) for s in np.linspace(1.498, .515, 9)]
    _panel('Depan', dasar_, C1, LM, L3, .512, 1.497, lb, [(1.498, .911)])
    zt = lambda s: interp(s, (.655, .70, .74, .82, .88, .95, 1.02, 1.10, 1.465), (.790, .799, .796, .762, .736, .713, .700, .694, .694)); zb = lambda s: interp(s, (.60, .74, .82, .92, 1.06, 1.465), (.690, .640, .604, .586, .592, .604)); w = lambda s: interp(s, (.655, .70, .78, .90, 1.0, 1.465), (.004, .034, .054, .066, .074, .074))
    f1 = _sandaran('Pintu_Depan_Sandaran', .655, 1.468, zt, zb, w); _bantal('Pintu_Depan_Bantal', f1, .945, 1.452)
    _saklar('Pengemudi', f1, .705, .930, 1, [(.52, .34, .011, .0085), (.52, .68, .011, .0085), (.74, .34, .011, .0085), (.74, .68, .011, .0085), (.32, .34, .0080, .0070), (.32, .68, .0080, .0070)]); _saklar('Penumpang', f1, .705, .930, -1, [(.62, .52, .013, .0095)])
    xk, zk = f1(.732, .52); knop('Saklar_Pintu_Pengemudi_Spion', lambda a, b, h: B(xk-a, .732+b, zk+.002+h+b*.10), 0, 0, .0105, .010, 'Plastik_Tombol', 32); duri('Saklar_Pintu_Pengemudi_Spion_Tanda', lambda a, b, h: B(xk-a, .732+b, zk+.0115+h+b*.10), bulat([(-.0012, -.008), (.0012, -.008), (.0012, -.002), (-.0012, -.002)], .0005), 'Huruf_Putih', .0002, .0008, .0002)
    lembar('Pintu_Depan_Saku', D, bulat([(.900, .420), (1.440, .428), (1.448, .515), (1.20, .528), (.95, .536), (.900, .520)], .03, 5), (), 'Dasbor_Gelap', naik=.034, r=.014, sisip=.034, h=.03, uv=14.); lembar('Pintu_Depan_Saku_Celah', D, bulat([(.96, .540), (1.43, .520), (1.43, .534), (.96, .554)], .005), (), 'Gelap', naik=.0055, r=.001, sisip=.004, h=.01); _speaker('Depan', .610, .520, .084); _botol('Depan', .735, .885, .425, .575)
    # ---- pintu belakang; tepi belakang mengikuti celah bodi dan lengkung roda
    lb = _gagang('Belakang', 1.030, .030); at = [(s, SAB(s)-.012) for s in np.linspace(2.535, 1.640, 9)]; dasar_ = [(1.612, .60), (1.622, .420), (2.095, .432), (2.135, .53), (2.20, .628), (2.30, .716), (2.40, .772), (2.485, .816), (2.520, .88), (2.546, .96), (2.553, 1.04)]+at
    _panel('Belakang', dasar_, C1B, LMB, L3B, 1.636, 2.538, lb, [(2.532, .938), (2.551, 1.03)])
    zt2 = lambda s: interp(s, (1.66, 1.71, 1.76, 1.86, 1.95, 2.05, 2.28), (.800, .808, .800, .764, .736, .722, .722)); zb2 = lambda s: interp(s, (1.66, 1.80, 1.95, 2.28), (.715, .665, .632, .650)); w2 = lambda s: interp(s, (1.66, 1.72, 1.82, 1.95, 2.28), (.004, .030, .050, .064, .064)); f2 = _sandaran('Pintu_Belakang_Sandaran', 1.660, 2.280, zt2, zb2, w2); _bantal('Pintu_Belakang_Bantal', f2, 1.930, 2.262)
    for sx, t in ((-1, 'L'), (1, 'R')): _saklar(f'Belakang_{t}', f2, 1.725, 1.905, sx, [(.55, .52, .013, .0095)])
    _botol('Belakang', 1.650, 1.800, .440, .590, .052); _speaker('Belakang', 1.945, .535, .072)
def _bukaan():
    """Garis pintu bagasi terukur (setengah), dari atap ke bibir bawah."""
    at = np.array([(0, 2.600, 1.508), (.20, 2.598, 1.505), (.40, 2.592, 1.493)]); return np.vstack([at, _ur(SPS)[::3], _ur(BAGA)[1::4], BAGB[::-1][::6]])
def belakang():
    """Trim samping bagasi, bukaan pintu bagasi, lantai bagasi."""
    lembar('Trim_Samping_Belakang', DB, bulat([(2.40, .640), (3.295, .640), (3.300, .88), (3.262, 1.02), (3.175, 1.090), (2.60, 1.098), (2.52, 1.05), (2.46, .95), (2.41, .80)], .02, 4), (), 'Dasbor_Gelap', naik=.0, r=.008, sisip=.02, h=.05, uv=14.)
    loft('Trim_Bahu_Belakang', [[(x0+dx, s, z) for dx, z in ((-.004, 1.080), (.006, 1.094), (.050, 1.099), (.12, 1.100))] for s in np.linspace(2.540, 3.175, 22) for x0 in (float(DB.f([(s, 1.075)])[0]),)], 'Dasbor_Gelap', sudut=50, cermin=True)
    # penutup rumah roda antara pintu belakang dan bangku
    zz = np.linspace(.420, 1.100, 24); s0 = np.interp(zz, (.43, .64, .80, .95, 1.05, 1.10), (2.400, 2.402, 2.412, 2.462, 2.525, 2.600)); s1 = np.interp(zz, (.42, .53, .628, .716, .772, .816, .88, .96, 1.04, 1.10), (2.100, 2.142, 2.207, 2.307, 2.405, 2.490, 2.525, 2.552, 2.560, 2.558)); x0 = DB.f(np.c_[s0, zz])+.002; x1 = D.f(np.c_[s1, zz])+.004
    loft('Trim_Rumah_Roda', [[(a+(c-a)*t, b+(d-b)*t-.018*math.sin(math.pi*t), z) for t in np.linspace(0, 1, 13)] for a, b, c, d, z in zip(x0, s0, x1, s1, zz)], 'Dasbor_Gelap', cermin=True, sudut=60, uv=14., tebal=.002)
    H = _bukaan(); L = np.vstack([H, (H*[-1, 1, 1])[::-1][1:-1]]); L = contoh2(np.vstack([L, L[:1]]), 181)[:-1]; cz = 1.06; u = lambda k, ds: np.c_[L[:, 0]*k, L[:, 1]+ds-.030*np.clip((.74-L[:, 2])/.05, 0, 1), cz+(L[:, 2]-cz)*(1-(1-k)*1.25)]
    loft('Bukaan_Bagasi', [u(.985, -.040), u(.955, -.030), u(.930, -.036), u(.915, -.052), u(.912, -.085), u(.960, -.120)], 'Trim_Gelap', tutup=True, sudut=50); strip('Karet_Bagasi', u(.948, -.030), .013, .016, 'Karet', (0, 1, .3), tutup=True, c=.45)
    lt = bulat([(-.592, 2.385), (.592, 2.385), (.588, 3.02), (.570, 3.17), (.535, 3.265), (.500, 3.325), (-.500, 3.325), (-.535, 3.265), (-.570, 3.17), (-.588, 3.02)], .01); duri('Lantai_Bagasi', lambda a, b, h: B(a, b, .650+h), lt, 'Karpet_Alas', -.012, .004, .003, box=12.); duri('Lantai_Bagasi_Tarikan', lambda a, b, h: B(a, 3.225+b, .6535+h), bulat([(-.045, -.012), (.045, -.012), (.045, .012), (-.045, .012)], .008), 'Karpet', -.002, .0016, .001)
    R = [[(x, s-.055*(abs(x)/.55)**2.5, z) for s, z in ((3.318, .640), (3.322, .668), (3.336, .672), (3.352, .670), (3.362, .656), (3.364, .600))] for x in np.linspace(-.520, .520, 31)]; loft('Ambang_Bagasi', R, 'Dasbor_Gelap', sudut=45, uv=14.); pipa('Ambang_Bagasi_Kait', [(-.018, 3.350, .670), (-.018, 3.350, .690), (.018, 3.350, .690), (.018, 3.350, .670)], .0035, 'Krom_Satin')
def bagasi_dalam():
    """Sisi dalam pintu bagasi: bingkai kaca dan panel bawah hitam, mengikuti kulit luar terukur."""
    hb = np.vstack([_ur(BAGA)[_ur(BAGA)[:, 2] < 1.14], BAGB[::-1]]); hb = hb[(hb[:, 0] > .3)]; hb = hb[hb[:, 2].argsort()]; w = lambda z: float(np.interp(z, hb[:, 2], hb[:, 0])); R = []
    def luar(x, z):
        a = jatuh(MBG, np.c_[x, np.full(len(x), 3.38), np.full(len(x), min(z, 1.0))])[:, 1]
        if z <= 1.0: return a
        b = np.array([(lambda q: q[0, 1])(_turun(MKB, xi, 1.150)) for xi in x]); t = (z-1.0)/.15; return a*(1-t)+b*t
    zs = np.linspace(.690, 1.142, 19)
    for z in zs:
        k = w(z)-.034; x = np.r_[-1, -.985, -.95, np.linspace(-.88, .88, 17), .95, .985, 1]*k; e = np.clip((1-np.abs(x)/k)/.10, 0, 1); v = min(1, max(0, (z-.688)/.03), max(0, (1.146-z)/.03)); s = luar(x, z)-.026-.044*mulus(e)*max(0, v)**.5; R.append(np.c_[x, s, np.full(len(x), z)])
    loft('Bagasi_Dalam_Bawah', R, 'Dasbor_Gelap', uv=14., sudut=40, tebal=.003); m = R[4]; duri('Bagasi_Dalam_Tarikan', lambda a, c, h: B(a, float(np.interp(a, m[:, 0], m[:, 1]))-.001-h, float(zs[4])+c), bulat([(.13, -.022), (.27, -.022), (.27, .022), (.13, .022)], .010), 'Gelap_Halus', -.004, .004, .002)
    # bingkai kaca: tepi luar ikut bukaan, tepi dalam ikut frit kaca
    d = np.array([(0, 3.185), (.20, 3.180), (.36, 3.150), (.44, 3.09), (.475, 3.02), (.480, 2.95), (.462, 2.89), (.42, 2.845), (.30, 2.83), (0, 2.838)]); d = halusi(np.c_[d, 0*d[:, 0]+1.2], 70)
    for _ in range(12): d[:, 2] = MKB.X(MKB.ke(d))[:, 2]
    g = _ur(SPS); g = g[g[:, 2] < 1.40]; o = np.vstack([(0, 3.235, 1.165), (.30, 3.200, 1.160), (.50, 3.140, 1.162), g[::-1]*[.955, 1, 1], (.44, 2.735, 1.40), (.28, 2.765, 1.41), (0, 2.780, 1.415)]); o = np.array(contoh2(o, 160)); qd, qo = MKB.ke(d), MKB.ke(o); c = np.array([0, qd[:, 1].mean()]); ph = np.linspace(-math.pi/2, math.pi/2, 60)
    def polar(q): v = q-c; t = np.arctan2(v[:, 1], np.abs(v[:, 0])); i = t.argsort(); return np.interp(ph, t[i], np.linalg.norm(v, axis=1)[i])
    rd, ro = polar(qd), polar(qo); K = lambda m_, n: (lambda P: np.vstack([P, (P*[-1, 1, 1])[::-1][1:-1]]))(MKB.X(c+np.c_[np.cos(ph), np.sin(ph)]*(rd+(ro-rd)*m_)[:, None], n))
    sg = 1 if (MKB.X(c[None], .05)-MKB.X(c[None], 0.))[0, 1] > 0 else -1; loft('Bagasi_Dalam_Atas', [K(m_, -sg*n) for m_, n in ((.98, .014), (.97, .034), (.80, .044), (.25, .042), (.06, .030), (.02, .010))], 'Trim_Gelap', tutup=True, sudut=50, uv=14.)
    xs = np.linspace(-1, 1, 25); at = lambda s, dz, k: [(x*k, s, zatap(min(abs(x*k), .54), min(s, 2.60))-(.012*(s-2.60)/.05 if s > 2.6 else 0)-dz) for x in xs]; zk = [float(_turun(MKB, abs(x)*.47, 1.385)[0, 1]) for x in xs]
    loft('Bagasi_Dalam_Palang', [at(2.628, .020, .505), at(2.636, .046, .500), at(2.700, .058, .490), [(x*.480, s-.030, 1.372) for x, s in zip(xs, zk)], [(x*.475, s+.012, 1.352) for x, s in zip(xs, zk)]], 'Trim_Gelap', sudut=60, uv=14., tebal=.002)
def _turun(M, x, z):
    """Titik medan M di x dan tinggi z (cari s)."""
    q = np.array([[x, 3.2, z]])
    for _ in range(14): p = M.X(M.ke(q)); q[0, 1] += (p[0, 2]-z)*1.2; q[0, 2] = p[0, 2]
    return M.X(M.ke(q))
def lantai():
    u = np.array([-1, -.985, -.92, -.65, -.43, -.27, -.215, -.135, 0, .135, .215, .27, .43, .65, .92, .985, 1]); R = []
    for s, z, t, w in ((.085, .76, .0, .548), (.120, .62, .02, .548), (.165, .495, .06, .548), (.235, .380, .10, .548), (.320, .304, .12, .550), (.400, .281, .13, .566), (.455, .276, .13, .640), (.500, .274, .13, .735), (.58, .273, .13, .770), (.80, .272, .125, .772), (1.5, .272, .10, .772), (1.94, .276, .085, .772), (2.02, .300, .07, .770), (2.10, .372, .03, .600), (2.19, .432, .0, .592), (2.40, .440, 0, .592), (2.42, .600, 0, .592), (3.10, .600, 0, .560)): R.append([(x*w, s, z+t*math.exp(-(x*w/.15)**4)+(.04 if abs(x) > .98 and w > .73 else 0)) for x in u])
    loft('Karpet', R, 'Karpet', uv=12., sudut=60, tebal=.003); kotak('Ambang_Pintu_Dalam', (.715, .790), (.55, 2.02), (.268, .335), 'Dasbor_Gelap', .010, True)
    # trim sisi kaki: melingkari rumah roda depan lalu ke ambang (bentuk dari K2)
    P = halusi(np.array([(.545, .070, 0), (.545, .230, 0), (.546, .340, 0), (.560, .420, 0), (.605, .480, 0), (.672, .512, 0), (.728, .540, 0), (.756, .580, 0)]), 26); loft('Trim_Kaki', [[(x+dx, s, z) for z, dx in ((.265, .0), (.40, .0), (.55, .002), (.68, .008), (.80, .014))] for x, s, _ in P], 'Dasbor_Gelap', cermin=True, sudut=60, uv=14., tebal=.002)
    for i, (n, z, s) in enumerate((('Kap', .585, .500), ('Bensin', .515, .492))):             # dua tuas di trim kaki kanan (K1)
        m = bidm((.655, s, z), (.80, .60, 0), (0, 0, 1), 'K1'); m = m if m.n[0] < 0 else bidm((.655, s, z), (-.80, -.60, 0), (0, 0, 1), 'K1'); duri(f'Tuas_{n}_Alas', m.X, bulat([(-.036, -.026), (.036, -.026), (.036, .026), (-.036, .026)], .008), 'Plastik_Halus', -.03, .005, .003); duri(f'Tuas_{n}', m.X, bulat([(-.028, -.012), (.028, -.012), (.028, .012), (-.028, .012)], .005), 'Plastik_Tombol', .003, .013, .004)
    zl = lambda s: float(np.interp(s, (.20, .235, .320, .400, .455, .50, .58), (.432, .380, .304, .281, .276, .274, .273)))+.004
    for n, K in (('Kanan', [(.205, .235), (.540, .235), (.552, .37), (.600, .445), (.680, .52), (.690, .90), (.205, .90)]), ('Kiri', [(-.690, .90), (-.680, .52), (-.600, .445), (-.552, .37), (-.540, .235), (-.135, .235), (-.135, .90)]), ('Kanan_2', [(.17, 1.52), (.66, 1.52), (.66, 1.86), (.17, 1.86)]), ('Kiri_2', [(-.66, 1.52), (-.17, 1.52), (-.17, 1.86), (-.66, 1.86)])):
        q = bulat(K, .035, 5); lembar(f'Alas_Kaki_{n}', _Alas(zl), q, (), 'Karpet_Alas', naik=.007, r=.003, sisip=.004, h=.03, uv=12., cermin=False); L = np.array(contoh2(np.vstack([q, q[:1]]), 160)); strip(f'Alas_Kaki_{n}_Tepi', [(a, b, zl(b)+.0066) for a, b in np.array(lj(L[:-1], .004))], .008, .003, 'Karet', (0, 0, 1), tutup=True, c=.4)
    X = lambda a, b, h: B(.498+b, .345+a*.985, zl(.345+a*.985)+.0075+h); duri('Alas_Kaki_Emblem', X, bulat([(-.062, -.013), (.062, -.013), (.062, .013), (-.062, .013)], .005), 'Merah_Gelap', -.001, .0022, .0008); teks3d('Alas_Kaki_Huruf', 'HR-V', lambda a, b, h: X(a, b, h+.0022), .088, 'Huruf_Putih', .0008, font='C:/Windows/Fonts/arialbd.ttf')
    K = bidm((.205, .285, .385), (1, 0, 0), (0, -.66, .75), 'K1'); K = K if K.n[2] > 0 else bidm((.205, .285, .385), (-1, 0, 0), (0, -.66, .75), 'K1'); duri('Pijakan_Kaki', K.X, bulat([(-.036, -.085), (.036, -.085), (.036, .085), (-.036, .085)], .008), 'Karet', -.03, .006, .003)
class _Alas(Medan):
    def __init__(m, f): m.g = f; m.j = 'T'; m.a, m.b, m.c, m.t = m.U['T']; m.tambah = []
    def dasar(m, q): return np.array([m.g(b) for a, b in np.atleast_2d(np.array(q, float))])
def sabuk():
    for sx, t in ((-1, 'L'), (1, 'R')):
        for n, s0, zc, L in (('Depan', 1.590, 1.270, [(1.590, 1.257, .036), (1.586, 1.05, .034), (1.572, .75, .030), (1.560, .42, .030)]), ('Belakang', 2.505, 1.215, [(2.505, 1.200, .046), (2.490, 1.08, .085), (2.440, .90, .150), (2.350, .66, .160), (2.330, .58, .160)])):
            xd = lambda s, z, o: sx*(float(D.f([(s, z)])[0])-o); X = tempel_D(s0, zc, sx, .018 if n == 'Depan' else .034)
            if n == 'Depan': duri(f'Sabuk_Depan_Rel_{t}', X, bulat([(-.017, -.060), (.017, -.060), (.015, .075), (-.015, .075)], .010, 5), 'Plastik_Halus', -.004, .012, .005)
            duri(f'Sabuk_{n}_Cincin_{t}', X, bulat([(-.034, -.014), (.034, -.014), (.028, .022), (.013, .042), (-.013, .042), (-.028, .022)], .012, 5), 'Trim_Gelap', -.014, .016, .005); duri(f'Sabuk_{n}_Ring_{t}', X, bulat([(-.032, -.028), (.032, -.028), (.029, -.002), (-.029, -.002)], .010, 5), 'Trim_Gelap', .006, .022, .004)
            J = halusi([(xd(s, z, o), s, z) for s, z, o in L], 24); strip(f'Sabuk_{n}_{t}', J, .047, .0014, 'Sabuk', (-sx, -.15 if n == 'Depan' else -.55, .2 if n != 'Depan' else 0), c=.05); i = int(len(J)*(.55 if n == 'Depan' else .80)); d = J[i+1]-J[i-1]; d /= np.linalg.norm(d); nr = np.array((-sx, -.15 if n == 'Depan' else -.55, 0.)); nr -= d*(nr@d); nr /= np.linalg.norm(nr); S = np.cross(d, nr); S = S if S[1] > 0 else -S; Y = lambda a, b, h, o=J[i], d=d, S=S, nr=nr: B(*(o+S*a-d*b+nr*h)); duri(f'Sabuk_{n}_Lidah_{t}', Y, bulat([(-.032, .012), (.032, .012), (.028, -.012), (.012, -.018), (-.012, -.018), (-.028, -.012)], .005, 4), 'Plastik_Halus', -.004, .006, .002); duri(f'Sabuk_{n}_Lidah_Logam_{t}', Y, [(-.012, -.016), (.012, -.016), (.011, -.048), (-.011, -.048)], 'Krom_Satin', .0, .0022, .0005, [[(-.006, -.028), (.006, -.028), (.006, -.040), (-.006, -.040)]], sr=.003)
        G = .043+sx*.118; kotak(f'Gesper_{t}', tuple(sorted((G-.012, G+.012))), (1.255, 1.303), (.285, .590), 'Plastik_Halus', .005); duri(f'Gesper_Tombol_{t}', lambda a, b, h: B(G+a, 1.279+b, .588+h), [(-.0085, -.015), (.0085, -.015), (.0085, .015), (-.0085, .015)], 'Tombol_Gesper', 0, .0055, .0012, sr=.002)
def perlengkapan():
    # spion tengah: tepi bawahnya tampak di K1 (s 0,74 bila lebarnya 250 mm); miring ke pengemudi
    m = bidm((.020, .745, 1.288), (1, .11, .035), (0, .10, 1), 'K1'); m = m if m.n[1] > 0 else bidm((.020, .745, 1.288), (-1, -.11, -.035), (0, .10, 1), 'K1'); f = bulat([(-.125, -.018), (-.110, -.032), (.110, -.032), (.125, -.018), (.121, .024), (.104, .032), (-.104, .032), (-.121, .024)], .010, 5)
    duri('Spion_Tengah_Rumah', m.X, f, 'Plastik_Halus', -.026, .004, .010); duri('Spion_Tengah_Kaca', m.X, [(a*.968, b*.90) for a, b in f], 'Cermin', .0035, .0048, .0006); zk = lambda s: _turun_z(s); pipa('Spion_Tengah_Kaki', [(.020, .722, 1.292), (.014, .695, 1.312), (0, .655, zk(.655)-.006)], .008, 'Plastik_Halus'); R = [[(x*k, s, zk(s)-.004-d) for x in np.linspace(-.045, .045, 9)] for s, k, d in ((.600, .7, .004), (.612, .9, .030), (.70, 1., .040), (.775, 1.1, .034), (.800, 1., .006))]; loft('Rumah_Kamera_Depan', R, 'Plastik_Halus', sudut=45, tebal=.002)
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')):
        V = lambda a, b, h, sx=sx: B(sx*a, 1.045+b, zplafon(a, 1.045+b)-.004-h); duri(f'Pelindung_Matahari_{t}', V, bulat([(.105, -.090), (.400, -.075), (.455, -.045), (.450, .072), (.430, .086), (.105, .086)], .018, 5), 'Plafon', -.004, .014, .006, box=9.); pipa(f'Pelindung_Batang_{t}', [(sx*.43, .985, zplafon(.43, .985)-.010), (sx*.25, .948, zplafon(.25, .948)-.012), (sx*.110, .948, zplafon(.110, .948)-.010)], .0045, 'Plafon')
        for n, s in (('Depan', 1.27), ('Belakang', 2.06)):
            if n == 'Depan' and sx > 0: continue
            xe, ze = tepi(s); J = halusi([(sx*(xe-.030), s-.095, ze+.016), (sx*(xe-.062), s-.092, ze-.004), (sx*(xe-.080), s-.070, ze-.014), (sx*(xe-.084), s, ze-.016), (sx*(xe-.080), s+.070, ze-.014), (sx*(xe-.062), s+.092, ze-.004), (sx*(xe-.030), s+.095, ze+.016)], 31); strip(f'Pegangan_{n}_{t}', J, np.interp(np.abs(np.linspace(-1, 1, 31)), (0, .7, 1), (.020, .021, .028)), .012, 'Trim_Gelap', (-sx*.55, 0, -.83), c=.3)
    # lampu peta LED sentuh di depan, lampu tengah di palang antara dua kaca atap
    for n, s, a, b in (('Depan', 1.040, .075, .058), ('Belakang', 1.748, .078, .042)):
        X = lambda p, q, h, s=s: B(p, s+q, zplafon(p, s+q)+.001-h); duri(f'Lampu_Plafon_Rumah_{n}', X, bulat([(-a, -b), (a, -b), (a, b), (-a, b)], .016), 'Trim_Gelap', -.01, .012, .005)
        for sg in (-1, 1): duri(f'Lampu_Plafon_{n}_{"AB"[sg > 0]}', X, bulat([(sg*.040-.022, -.020), (sg*.040+.022, -.020), (sg*.040+.022, .020), (sg*.040-.022, .020)], .010), 'Lensa_Lampu', .006, .0136, .002)
    X = lambda p, q, h: B(p, 1.040+q, zplafon(p, 1.040+q)+.001-h); [duri(f'Lampu_Plafon_Tombol_{i+1}', X, bulat([(x-.010, .030), (x+.010, .030), (x+.010, .044), (x-.010, .044)], .003), 'Plastik_Tombol', .006, .0132, .001) for i, x in enumerate((-.045, -.015, .015, .045))]
def _turun_z(s):
    q = np.array([[0, s, 1.3]])
    for _ in range(14): p = KACAD.X(KACAD.ke(q)); q[0, 2] += (p[0, 2]-q[0, 2])+(s-p[0, 1])*.7
    return float(q[0, 2])
def tiang():
    """Tiang pintu berwarna bodi yang terlihat saat pintu dibuka. Jarak ke kulit pintu dan spatbor diukur dari bangun jadi (z, x luar, s tepi depan kulit pintu)."""
    Z = np.array([.40, .46, .52, .65, .78, .90, .97, 1.02]); XL = np.interp(Z, (.40, .65, .90, 1.02), (.842, .848, .822, .772)); F = np.interp(Z, (.40, .52, .65, .90, 1.02), (.462, .446, .430, .414, .440)); D = np.interp(Z, (.40, .50, .62, .90, 1.02), (.485, .478, .460, .460, .486)); X0 = np.interp(Z, (.40, .70, .78, .97, 1.02), (.752, .752, .749, .747, .741)); BL = np.interp(Z, (.40, .66, .78, 1.02), (.560, .555, .518, .512))
    loft('Tiang_A', [[(x0, bl, z), (x0+.001, d+.022, z), (x0+.010, d+.002, z), (xl-.040, d, z), (xl-.012, (d+f)/2, z), (xl, f+.004, z)] for z, xl, f, d, x0, bl in zip(Z, XL, F, D, X0, BL)], 'Cat', cermin=True, sudut=50, tebal=.002); pipa('Tiang_A_Karet', [(x0, bl+.004, z) for z, x0, bl in zip(Z, X0, BL)], .0075, 'Karet', True)
    Z = np.array([.34, .45, .60, .75, .90, .98, 1.04]); XL = np.interp(Z, (.34, .60, .90, 1.04), (.838, .836, .826, .782))
    loft('Tiang_B', [[(xl-.045, 1.506, z), (xl-.006, 1.508, z), (xl, 1.514, z), (xl, 1.600, z), (xl-.006, 1.606, z), (xl-.045, 1.608, z)] for z, xl in zip(Z, XL)], 'Cat', cermin=True, sudut=50, tebal=.002)
    for i, z in enumerate((.56, .84)):
        kotak(f'Tiang_A_Engsel_{i}', (.775, .822), (D[3]-.004, D[3]+.012) if z > .6 else (.462, .478), (z-.028, z+.028), 'Besi_Gelap', .004, True); kotak(f'Tiang_B_Engsel_{i}', (.780, .822), (1.600, 1.612), (z-.028, z+.028), 'Besi_Gelap', .004, True)
    # kaki pilar A: menutup celah antara ujung dasbor, pilar, dan pintu; jepit() menahannya di balik kulit luar dan kaca
    loft('Pilar_A_Kaki', [[(x, s, z+max(0, s-.42)*.25) for x, z in ((.738, .955), (.736, 1.000), (.731, 1.040), (.724, 1.075), (.712, 1.110))] for s in np.linspace(.235, .560, 18)], 'Trim_Gelap', cermin=True, sudut=60, uv=14., tebal=.002)
    kotak('Tiang_B_Kait', (.785, .818), (1.499, 1.510), (.900, .945), 'Baja', .004, True)
def semua(): plafon(); pilar(); pintu(); belakang(); bagasi_dalam(); lantai(); tiang(); sabuk(); perlengkapan()
