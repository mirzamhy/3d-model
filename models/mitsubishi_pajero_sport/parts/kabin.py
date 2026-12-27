"""Lapisan dalam kabin Pajero Sport: plafon dengan bukaan sunroof, pilar, panel pintu maron, trim belakang, karpet, sabuk, perlengkapan plafon. Letak dibaca dari foto kabin."""
import math
import bmesh, numpy as np
from .ruang import *
from .common import add_cyl
from .bantu import cekung
from .dasar import Medan, di, lembar
from .bentuk import MA, KACAA, KACAD, zatap
from .kolong import kotak, pipa
from .setir import W as BSETIR
SAB = lambda s: 1.214+.0985*(s-.738)                                            # garis sabuk dalam
class Dalam(Medan):
    """Dinding dalam x = f(s,z): ikut kaca di atas sabuk, panel pintu di bawahnya; normal ke dalam."""
    def __init__(m, tarik=0.): m.j = 'S'; m.a, m.b, m.c, m.t = m.U['S']; m.tambah = []; m.k = tarik
    def dasar(m, q):
        s, z = np.atleast_2d(np.array(q, float)).T; zk = np.interp(s, KACAA[:, 1], KACAA[:, 2], left=1.36, right=1.672); a = MA.f(np.c_[np.clip(s, .62, 3.55), np.clip(z, 1.24, zk)])-.032; b = np.interp(z, (.45, .60, .95, 1.10, 1.22), (.736, .736, .730, .736, .752)); sb = 1.214+.0985*(np.minimum(s, 2.6)-.738); w = mulus((z-sb+.015)/.055); k = np.interp(s, (2.55, 2.80, 3.7), (0, .055, .075)); return (b-k)*(1-w)+a*w-m.k
    def n(m, q): return -Medan.n(m, q)
D = Dalam()
def ke(foto, q, naik=0.):
    """Piksel foto -> (s,z) pada dinding dalam."""
    q = uv(q); x = np.full(len(q), .70); kiri = foto in ('K_kiri', 'K_laci') or (foto == 'K_depan' and q[:, 0].mean() < 600)
    for _ in range(12): P = di(foto, q, x=x, kiri=kiri); x = D.f(P[:, 1:])-naik
    return [tuple(p) for p in P[:, 1:]]
def titik(L, naik=0., sx=1): L = np.array(L, float); return np.c_[sx*(D.f(L)-naik), L]
def bidm(c, a, b, foto, bawah=False):
    q = Bid(c); q.a = np.array(a, float)/np.linalg.norm(a); b = np.array(b, float); b = b-q.a*(b@q.a); q.b = b/np.linalg.norm(b); q.n = np.cross(q.a, q.b); q.foto = foto
    if bawah and q.n[2] > 0: q.n = -q.n
    return q
SR = (.402, 1.300, 1.720)                                                       # bukaan sunroof di plafon: setengah lebar, s depan, s belakang
def zplafon(x, s):
    zc = interp(s, (.955, 1.03, 1.12, 1.25, 1.50, 1.80, 2.2, 2.6, 3.0, 3.3, 3.5, 3.62), (1.608, 1.640, 1.668, 1.690, 1.722, 1.742, 1.748, 1.746, 1.738, 1.722, 1.690, 1.655)); xe, ze = tepi(s); w = float(mulus((abs(x)/xe-.70)/.30)); return (zc-.012*(x/.6)**2)*(1-w)+ze*w
def tepi(s): return interp(s, (.955, 1.05, 1.20, 1.45, 1.8, 2.45, 2.7, 3.1, 3.5, 3.62), (.600, .602, .605, .604, .610, .606, .585, .570, .565, .560)), interp(s, (.955, 1.05, 1.20, 1.45, 1.8, 2.45, 2.7, 3.1, 3.35, 3.62), (1.535, 1.575, 1.628, 1.672, 1.690, 1.690, 1.672, 1.655, 1.640, 1.590))
def plafon():
    def bag(nama, ss, tt): loft(nama, [[(t*tepi(s)[0] if abs(t) > 1e-9 else 0, s, zplafon(t*tepi(s)[0], s)) for t in tt(s)] for s in ss], 'Plafon', uv=9., sudut=60, tebal=.003)
    bag('Plafon_Depan', np.linspace(.955, SR[1], 14), lambda s: np.linspace(-1, 1, 41)); bag('Plafon_Belakang', np.linspace(SR[2], 3.495, 38), lambda s: np.linspace(-1, 1, 41))
    for sg, t in ((-1, 'Kiri'), (1, 'Kanan')): bag(f'Plafon_Sisi_{t}', np.linspace(SR[1], SR[2], 14), lambda s, sg=sg: sg*np.linspace(SR[0]/tepi(s)[0], 1, 12))
    q = bulat([(-SR[0], SR[1]), (SR[0], SR[1]), (SR[0], SR[2]), (-SR[0], SR[2])], .035, 6); q = contoh2(np.array(q+[q[0]]), 121)[:-1]; c = np.mean(q, 0); k = lambda d, dz: [(*(c+(p-c)*(1+d/np.linalg.norm(p-c))), zplafon(*(c+(p-c)*(1+d/np.linalg.norm(p-c))))+dz) for p in q]; loft('Plafon_Bibir_Sunroof', [k(.040, .002), k(.022, -.006), k(.008, -.007), k(0, .002), k(-.002, .030)], 'Trim_Gelap', tutup=True, sudut=60)
    strip('Plafon_Rel_Sunroof', [(x, 1.262, zplafon(x, 1.262)+.030) for x in np.linspace(-.40, .40, 15)], .010, .004, 'Perak', (0, .5, -.85))
    # isi celah tepi plafon ke bingkai pintu
    R = []
    for s in np.linspace(.965, 3.49, 58): x, z = tepi(s); xd = float(D.f([(s, z-.012)])[0]); R.append([(x-.012, s, z+.004), (x+.002, s, z-.002), (max(x+.010, xd-.002), s, z-.010), (max(x+.014, xd+.010), s, z+.004)])
    loft('Plafon_Tepi', R, 'Karet', cermin=True, sudut=50)
def _kd(q, turun=.022):
    """Piksel K_depan -> muka dalam kaca depan."""
    o, d = sinar('K_depan', uv(q)); O = []
    for e in d: s = np.linspace(.30, 1.02, 500); P = o+e*((s-o[1])/e[1])[:, None]; ok = np.abs(P[:, 0]) < .74; g = np.where(ok, P[:, 2]-KACAD.f(np.c_[np.clip(P[:, 0], -.74, .74), s])+turun, 9); i = np.where(np.diff(np.sign(g)) != 0)[0]; O.append(P[i[-1]] if len(i) else P[np.argmin(np.abs(g))])
    return np.array(O)
_dA = lambda: ke('K_depan', '0,217 60,266 120,314 180,362 222,398')+[(.735, 1.290), (.715, 1.245), (.700, 1.205)]
def pilar():
    a = np.vstack([[(-.565, .955, 1.600)], _kd('183,224 200,250 230,290 262,328 292,362 318,392 334,408'), [(-.66, .50, 1.245)]]); e = np.array([(1.16, 1.630), (1.09, 1.598)]+_dA()+[(.700, 1.150)]); b = titik(e, .002, -1); a, b = halusi(a, 40), halusi(b, 40); R = []; N_ = []
    for i_, (p, q) in enumerate(zip(a, b)): k = np.linalg.norm(q-p); n = np.array([1, .55, -.15]); n /= np.linalg.norm(n); N_.append(n); R.append([p+(q-p)*t+n*(k*.26*float(mulus(i_/9))*math.sin(math.pi*t)**.75) for t in np.linspace(0, 1, 13)])
    loft('Pilar_A', R, 'Trim_Gelap', cermin=True, sudut=60, uv=14., tebal=.002); R = np.array(R)
    # pegangan di pilar A
    P = R[9:24, 6]; N = np.array(N_[9:24]); u = np.linspace(-1, 1, len(P)); h = .034*np.clip((1-u**6), 0, 1); strip('Pilar_A_Pegangan', P+N*h[:, None], .024, .011, 'Trim_Gelap', N, c=.3)
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')):
        strip(f'Pilar_A_Pegangan_{t}', (P+N*h[:, None])*[-sx, 1, 1], .024, .011, 'Trim_Gelap', N*[-sx, 1, 1], c=.3)
        # tweeter di segitiga spion
        X = tempel_D(.688, 1.178, sx); duri(f'Tweeter_{t}', X, lingkar(0, 0, .030, 48), 'Plastik', -.004, .008, .003); knop(f'Tweeter_{t}_Kisi', X, 0, 0, .024, .0092, 'Kisi_Titik', 40)
    import bpy; bpy.data.objects.remove(bpy.data.objects['Pilar_A_Pegangan']); from .common import STATE; STATE['ALL_OBJS'][:] = [o for o in STATE['ALL_OBJS'] if _hidup(o)]
    # pilar B
    lembar('Pilar_B_Atas', D, bulat([(1.500, 1.700), (1.742, 1.700), (1.742, 1.30), (1.775, 1.17), (1.545, 1.17), (1.500, 1.30)], .02, 4), (), 'Trim_Gelap', naik=.020, r=.012, sisip=.014, h=.025, uv=14.); lembar('Pilar_B_Bawah', D, [(1.558, 1.185), (1.768, 1.185), (1.768, .50), (1.558, .50)], (), 'Dasbor_Gelap', naik=.016, r=.010, sisip=.03, h=.035, uv=14.)
    # bingkai jendela pintu
    A = _dA()[:5][::-1]; j1 = [(.738, 1.222), (1.488, 1.290), (1.488, 1.60), (1.478, 1.655), (1.440, 1.672), (1.37, 1.672), (1.28, 1.660), (1.182, 1.636)]+[tuple(p) for p in A[::-1][1:]]; j1 = bulat(j1, .012, 3); luar = [(.690, 1.190), (1.505, 1.270), (1.505, 1.690), (1.37, 1.690), (1.26, 1.676), (1.165, 1.655)]+[(s-.022, z+.022) for s, z in A[::-1]]+[(.70, 1.33)]; lembar('Bingkai_Dalam_Depan', D, luar, [j1], 'Karet', naik=.004, r=.003, sisip=.02, h=.03)
    j2 = bulat([(1.800, 1.302), (2.404, 1.327), (2.440, 1.420), (2.470, 1.527), (2.481, 1.684), (1.746, 1.690), (1.732, 1.633)], .018, 4); lembar('Bingkai_Dalam_Belakang', D, [(1.735, 1.285), (2.520, 1.310), (2.515, 1.700), (1.725, 1.700)], [j2], 'Karet', naik=.004, r=.003, sisip=.02, h=.03)
def _hidup(o):
    try: return bool(o.name)
    except ReferenceError: return False
def tempel_D(s, z, sx, naik=0.):
    """Koordinat (a ke belakang, b ke atas, n ke dalam) menempel di dinding dalam."""
    x = float(D.f([(s, z)])[0])-naik; e = .02; ns = (D.f([(s+e, z)])[0]-D.f([(s-e, z)])[0])/2/e; nz = (D.f([(s, z+e)])[0]-D.f([(s, z-e)])[0])/2/e; return lambda a, b, h: B(sx*(x+ns*a+nz*b-h), s+a, z+b)
def _lis(nama, L, w, mat, naik=.006, t=.006, n=60, c=.3):
    L = halusi(np.array(L, float), n); w = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(w)), w) if np.ndim(w) else w
    for sx, q in ((-1, 'L'), (1, 'R')): strip(f'{nama}_{q}', titik(L, naik, sx), w, t, mat, (-sx, 0, .12), c=c)
def _jahitan(nama, L, naik, n=40, mat='Jahitan_Maron'):
    L = halusi(np.array(L, float), n) if len(L) > 2 else contoh2(np.array(L, float), n)
    for sx, q in ((-1, 'L'), (1, 'R')): strip(f'{nama}_Alur_{q}', titik(L, naik-.0003, sx), .0015, .0005, mat, (-sx, 0, 0)); jahit(f'{nama}_{q}', titik(np.array(L)+[0, -.0036], naik, sx), (-sx, 0, 0), mat, w=.0013, p=.0052, jarak=.0082, t=.0009)
def _sandaran(nama, s0, s1, zt, w=.078, turun=.095, mat='Maron', n=26):
    R = []
    for i in range(n):
        t = i/(n-1); s = s0+(s1-s0)*t; k = float(mulus(t/.05)**.5*mulus((1-t)/.05)**.5); g = w*(.55+.45*k); z = zt(s) if callable(zt) else zt; xi = float(D.f([(s, z)])[0]); R.append([(xi+.006, s, z+.004), (xi-g*.45, s, z+.006), (xi-g*.80, s, z+.003), (xi-g*.96, s, z-.007), (xi-g, s, z-.022), (xi-g*.94, s, z-.040), (xi-g*.72, s, z-.060), (xi-g*.30, s, z-turun*.9), (xi+.006, s, z-turun)])
    R = np.array(R); loft(nama, np.array([contoh2(halusi(r, 30), 24) for r in R]), mat, cermin=True, uv=14., sudut=60, ujung=(True, True))
    if mat == 'Maron':
        for j, k in enumerate((.86, .94)):
            for sx, q in ((-1, 'L'), (1, 'R')): P = np.array([[interp(k*w, np.abs(r[:4, 0]-r[0, 0]), r[:4, 0]), r[0, 1], interp(k*w, np.abs(r[:4, 0]-r[0, 0]), r[:4, 2])] for r in R[3:-3]])*[sx, 1, 1]; jahit(f'{nama}_Jahitan_{j+1}{q}', P, (-sx*.4, 0, 1), 'Jahitan_Maron', w=.0012, p=.005, jarak=.008)
def _gagang(n, g):
    """Mangkuk gagang dalam dan tuas krom; g = kontur mangkuk (s,z)."""
    g = bulat(g, .010, 5); lembar(f'Pintu_{n}_Mangkuk_Bingkai', D, [(s+(s-np.mean(np.array(g)[:, 0]))*.10, z+(z-np.mean(np.array(g)[:, 1]))*.16) for s, z in g], [g], 'Plastik_Halus', naik=.0095, r=.003, sisip=.008, h=.02); lembar(f'Pintu_{n}_Mangkuk', D, g, (), 'Gelap_Halus', naik=-.006, r=.002, sisip=.004, h=.02); q = np.array(g); a0, b0 = q.min(0); a1, b1 = q.max(0); w, h = (a1-a0)/2, (b1-b0)/2
    for sx, t in ((-1, 'L'), (1, 'R')): X = tempel_D((a0+a1)/2, (b0+b1)/2, sx); duri(f'Gagang_Dalam_{n}_{t}', X, bulat([(-w*.86, -h*.10), (w*.80, -h*.05), (w*.86, h*.35), (-w*.86, h*.42)], .005), 'Krom_Satin', .004, .013, .003); duri(f'Gagang_Dalam_{n}_{t}_Bawah', X, bulat([(-w*.86, -h*.62), (w*.80, -h*.62), (w*.86, -h*.24), (-w*.86, -h*.24)], .004), 'Plastik_Halus', .0, .008, .002)
def _saklar(nama, L, foto, n4, sx, c):
    """Panel saklar hitam kilap miring di sandaran pintu; kontur piksel; n4 = sakelar jendela [(piksel tengah)]."""
    K = bidm(c, (0, 1, c_mir(c)), (1, 0, .38), foto); K.n = K.n if K.n[2] > 0 else -K.n; p = lambda q: K.px(uv(q)); q = bulat(p(L), .006, 4); return K, q
c_mir = lambda c: -.05
def pintu():
    dep = [(1.560, 1.292), (1.560, .535), (.760, .535), (.700, .60), (.672, .85), (.662, 1.10), (.668, 1.206)]; lembar('Pintu_Depan_Dasar', D, dep, (), 'Dasbor_Gelap', naik=.004, r=.004, sisip=.03, h=.03, uv=14.); lembar('Pintu_Depan_Atas', D, bulat([(1.558, 1.294), (1.558, 1.180), (1.075, 1.146), (1.040, 1.180), (.98, 1.204), (.90, 1.203), (.80, 1.182), (.672, 1.128), (.668, 1.205), (.740, 1.219)], .012, 4), (), 'Dasbor', naik=.018, r=.012, sisip=.014, h=.022, uv=14.)
    lembar('Pintu_Depan_Sisipan', D, bulat([(1.556, 1.177), (1.075, 1.142), (1.120, 1.02), (1.150, .972), (1.556, .972)], .010, 4), (), 'Maron', naik=.013, r=.006, sisip=.012, h=.02, uv=14.); _jahitan('Pintu_Depan_Jahitan_Atas', [(1.095, 1.112), (1.30, 1.128), (1.550, 1.145)], .0135)
    for i, (a, b) in enumerate((((1.125, 1.108), (1.225, 1.012)), ((1.255, 1.118), (1.350, 1.010)), ((1.385, 1.128), (1.480, 1.008)), ((1.500, 1.136), (1.552, 1.060)))): _jahitan(f'Pintu_Depan_Jahitan_{i+1}', [a, b], .0135, 24)
    _sandaran('Pintu_Depan_Sandaran', 1.150, 1.556, lambda s: .985-.010*(s-1.15)/.4)
    # bilah perunggu melengkung lalu turun di sisi gagang
    _lis('Pintu_Depan_Perunggu', [(.672, 1.112), (.74, 1.142), (.82, 1.172), (.90, 1.188), (.965, 1.190), (1.000, 1.176), (1.026, 1.118), (1.060, 1.030), (1.105, .925)], (.012, .016, .020, .024, .032, .040, .038, .030, .020), 'Perunggu', .008, .008, 80); _lis('Pintu_Depan_Garis_Perunggu', [(.672, 1.122), (.74, 1.153), (.82, 1.184), (.90, 1.200), (.985, 1.196)], .0022, 'Garis_Gelap', .010, .008)
    # gagang tarik miring berlapis kulit maron
    J = halusi(np.array([(1.010, 1.206), (1.030, 1.175), (1.066, 1.090), (1.106, .995), (1.150, .905)]), 34); T = np.gradient(J, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; R = []
    for i, ((s, z), (ts, tz)) in enumerate(zip(J, T)):
        u = i/33; k = float(min(1, mulus(u/.03)**.4, mulus((1-u)/.05)**.5)); w = .0205*(.88+.12*k); h = (.026+.026*float(mulus(u/.45)))*k+.010; x = float(D.f([(s, z)])[0]); no = np.array([1., -.22]); no = no/abs(no@np.array([tz, -ts])); no = -no if tz < 0 else no; R.append([(x+.004-hh*h, *(np.array([s, z])+no*w*a)) for a, hh in ((-1, 0), (-1.02, .55), (-.92, .84), (-.60, .98), (0, 1.03), (.60, .98), (.92, .84), (1.02, .55), (1, 0))])
    R = np.array(R); loft('Pintu_Depan_Tarikan', R, 'Maron', cermin=True, uv=14., sudut=60, ujung=(True, True))
    for j, a in enumerate((3, 5)):
        for sx, q in ((-1, 'L'), (1, 'R')): jahit(f'Pintu_Depan_Tarikan_Jahitan_{j+1}{q}', R[2:-2, a]*[sx, 1, 1], (-sx, 0, 0), 'Jahitan_Maron', w=.0012, p=.005, jarak=.008)
    _gagang('Depan', [(.822, 1.128), (.950, 1.121), (.952, 1.082), (.835, 1.080)])
    # bidang saklar: rumah miring + panel hitam kilap + lis perunggu di bibirnya
    def rumah(n, s0, s1, z0, z1, w, m=22):
        R = []
        for i in range(m): t = i/(m-1); s = s0+(s1-s0)*t; z = z0+(z1-z0)*t; k = w*float(mulus(t/.22))**.8; x = float(D.f([(s, z)])[0]); R.append([(x+.006, s, z+.024), (x-k*.55, s, z+.024-k*.20), (x-k, s, z+.024-k*.38), (x-k*1.04, s, z+.010-k*.38), (x-k*.92, s, z-.030), (x-k*.45, s, z-.080), (x+.006, s, z-.120)])
        R = np.array(R); loft(f'Pintu_{n}_Rumah_Saklar', np.concatenate([R[:, :3], np.array([contoh2(halusi(r[2:], 16), 14) for r in R])[:, 1:]], 1), 'Dasbor_Gelap', cermin=True, uv=14., sudut=40); return R
    R = rumah('Depan', .790, 1.125, 1.000, .955, .066)
    def muka(n, R, i0, i1, sx, tb, ik=None):
        """Panel kilap di atas rumah; tb = [(u,v,pu,pv)] sakelar, u sepanjang s 0..1, v 0 dekat pintu."""
        a = R[i0:i1]*[sx, 1, 1]; P = lambda u, v, h=0.: (lambda k: (lambda f: (a[k, 0]*(1-f)+a[min(k+1, len(a)-1), 0]*f)*(1-v)+(a[k, 2]*(1-f)+a[min(k+1, len(a)-1), 2]*f)*v)(u*(len(a)-1)-k))(min(int(u*(len(a)-1)), len(a)-2))+np.array([-sx*.35, 0, .94])*h
        loft(f'Saklar_Pintu_{n}_Panel', [[P(u, v, .0022) for v in np.linspace(.16, .93, 6)] for u in np.linspace(0, 1, 14)], 'Plastik_Halus', sudut=60, tebal=.002)
        for i, (u, v, pu, pv) in enumerate(tb):
            L_ = np.linalg.norm(P(1, .5)-P(0, .5)); w_ = np.linalg.norm(P(u, 1)-P(u, 0)); X = lambda b, c, h, u=u, v=v: B(*P(np.clip(u+b/L_, 0, 1), v+c/max(w_, .02), .0022+h+max(0, b)*.22)); duri(f'Saklar_Pintu_{n}_{i+1}', X, bulat([(-pu, -pv), (pu, -pv), (pu, pv), (-pu, pv)], .0025), 'Plastik_Tombol', -.001, .0060, .0014)
        if ik: u0, u1, v0, v1 = ik; X = lambda b, c, h: B(*P(u0+(u1-u0)*b, v0+(v1-v0)*c, .0092+h)); kartu(f'Saklar_Pintu_{n}_Ikon', X, 0, 1, 0, 1, 'Ikon_Jendela')
        strip(f'Saklar_Pintu_{n}_Lis', [P(u, 1.0, .001) for u in np.linspace(0, 1, 14)], .006, .003, 'Perunggu', (-sx*.6, 0, .8))
    empat = [(.52, .34, .010, .0080), (.52, .72, .010, .0080), (.74, .34, .010, .0080), (.74, .72, .010, .0080), (.30, .34, .008, .0065), (.30, .70, .008, .0065)]; muka('Pengemudi', R, 4, 21, 1, empat); muka('Penumpang', R, 4, 21, -1, [(.62, .52, .012, .010), (.34, .52, .008, .007)])
    # ---- pintu belakang
    bel = [(1.752, 1.302), (1.752, .535), (2.27, .535), (2.35, .70), (2.47, .86), (2.585, .97), (2.600, 1.330)]; lembar('Pintu_Belakang_Dasar', D, bel, (), 'Dasbor_Gelap', naik=.004, r=.004, sisip=.03, h=.03, uv=14.); lembar('Pintu_Belakang_Atas', D, bulat([(1.754, 1.304), (1.754, 1.222), (1.87, 1.238), (1.98, 1.256), (2.055, 1.238), (2.090, 1.215), (2.596, 1.200), (2.598, 1.332)], .010, 4), (), 'Dasbor', naik=.018, r=.012, sisip=.014, h=.022, uv=14.)
    lembar('Pintu_Belakang_Sisipan', D, bulat([(2.094, 1.211), (2.594, 1.196), (2.590, 1.045), (2.17, 1.045), (2.150, 1.085)], .008, 4), (), 'Maron', naik=.013, r=.006, sisip=.012, h=.02, uv=14.); _jahitan('Pintu_Belakang_Jahitan_Atas', [(2.118, 1.188), (2.35, 1.180), (2.585, 1.172)], .0135)
    for i, (a, b) in enumerate((((2.17, 1.180), (2.250, 1.068)), ((2.29, 1.178), (2.365, 1.066)), ((2.41, 1.175), (2.480, 1.064)))): _jahitan(f'Pintu_Belakang_Jahitan_{i+1}', [a, b], .0135, 24)
    _sandaran('Pintu_Belakang_Sandaran', 2.150, 2.560, lambda s: 1.050-.004*(s-2.15)/.4, .070, .085); _lis('Pintu_Belakang_Perunggu', [(1.756, 1.206), (1.85, 1.224), (1.94, 1.240), (2.000, 1.240), (2.045, 1.215), (2.085, 1.150), (2.125, 1.085), (2.165, 1.040)], (.014, .017, .022, .030, .036, .034, .028, .018), 'Perunggu', .008, .008, 70)
    _gagang('Belakang', [(1.838, 1.206), (1.955, 1.206), (1.950, 1.148), (1.840, 1.150)]); R = rumah('Belakang', 1.800, 2.165, 1.045, 1.030, .060); [muka(f'Belakang_{q}', R, 4, 21, sx, [(.45, .52, .012, .010)]) for sx, q in ((-1, 'L'), (1, 'R'))]
    # saku dan pengeras suara
    for n, s0, s1, sp in (('Depan', .98, 1.54, .845), ('Belakang', 2.03, 2.26, 1.885)):
        lembar(f'Pintu_{n}_Saku', D, bulat([(s0, .535), (s1, .535), (s1-.005, .70 if n == 'Depan' else .66), (s0+.05, .735 if n == 'Depan' else .70)], .03, 5), (), 'Dasbor_Gelap', naik=.020, r=.012, sisip=.024, h=.03, uv=14.)
        for sx, t in ((-1, 'L'), (1, 'R')):
            X = tempel_D(sp, .665, sx); duri(f'Speaker_{n}_{t}', X, lingkar(0, 0, .085, 56), 'Plastik', 0, .012, .004); bm = bmesh.new()
            for r_ in np.arange(.010, .074, .0085):
                for k in range(max(6, int(r_*math.tau/.0095))): f = k/max(6, int(r_*math.tau/.0095))*math.tau; pelat(bm, lambda a, b, h, f=f, r_=r_: X(r_*math.cos(f)+a, r_*math.sin(f)+b, h), lingkar(0, 0, .0026, 6), (), .0118, .0128, .0002)
            new_obj(f'Speaker_{n}_{t}_Lubang', bm, 'Gelap')
def belakang():
    """Trim pilar C, jendela samping belakang, sisi bagasi, pintu bagasi bagian dalam."""
    kj = bulat([(2.655, 1.392), (2.672, 1.600), (2.80, 1.594), (3.02, 1.572), (3.092, 1.560), (3.112, 1.528), (3.06, 1.496), (2.82, 1.415)], .010, 4); lembar('Trim_Jendela_Belakang', D, [(2.500, 1.700), (2.492, 1.53), (2.425, 1.312), (3.66, 1.300), (3.65, 1.42), (3.56, 1.56), (3.46, 1.690), (3.38, 1.715)], [kj], 'Trim_Gelap', naik=.018, r=.012, sisip=.016, h=.035, uv=14.)
    lembar('Trim_Samping_Belakang', D, [(2.400, 1.322), (2.400, .97), (2.30, .80), (2.30, .52), (2.36, .52)]+[(2.80+.44*math.cos(t), .45+.42*math.sin(t)) for t in np.linspace(math.radians(171), math.radians(10), 34)]+[(3.30, .72), (3.66, .72), (3.66, 1.325)], (), 'Dasbor_Gelap', naik=.010, r=.008, sisip=.02, h=.045, uv=14.); R = []
    for t in np.linspace(math.radians(176), 0, 26): c, s_ = math.cos(t), math.sin(t); f = lambda k, x: (x, 2.80+c*.44*k, .45+s_*.42*k); R.append([f(1.03, .70), f(1.0, .56), f(.985, .530), f(.95, .515), f(.05, .512)])
    loft('Rumah_Roda_Dalam', R, 'Dasbor_Gelap', cermin=True, uv=14., sudut=50)
    # sisi dalam pintu bagasi
    n = 96; T = np.linspace(0, math.tau, n, endpoint=False); se = lambda z: interp(z, (.80, 1.28, 1.36, 1.45, 1.52, 1.60, 1.68), (3.800, 3.735, 3.722, 3.700, 3.655, 3.600, 3.545)); sq = lambda t, k: (np.sign(math.cos(t))*abs(math.cos(t))**k, np.sign(math.sin(t))*abs(math.sin(t))**k); L, D2 = [], []
    for t in T: a, b = sq(t, .24); z = 1.485+.185*b; L.append((a*interp(z, (1.30, 1.67), (.600, .545)), se(z)+.006, z)); a, b = sq(t, .42); z = 1.470+.138*b; D2.append((a*interp(z, (1.35, 1.60), (.445, .425)), se(z), z))
    L, D2 = np.array(L), np.array(D2); loft('Bagasi_Dalam_Atas', [L, L*.6+D2*.4-[0, .008, 0], L*.15+D2*.85-[0, .012, 0], D2-[0, .006, 0], D2+[0, .018, 0]], 'Trim_Gelap', tutup=True, sudut=50, uv=14.)
    R = [[(x, s, z) for x in np.linspace(-w, w, 21)] for s, z, w in ((3.735, 1.312, .600), (3.722, 1.29, .612), (3.720, 1.20, .615), (3.738, 1.05, .610), (3.775, .90, .600), (3.790, .815, .59), (3.810, .800, .58))]; loft('Bagasi_Dalam_Bawah', R, 'Dasbor_Gelap', uv=14., sudut=40, tebal=.003); duri('Bagasi_Dalam_Tarikan', lambda a, b, h: B(a, 3.768-h, .93+b), bulat([(.16, -.022), (.30, -.022), (.30, .022), (.16, .022)], .010), 'Gelap_Halus', -.004, .004, .002)
    # bingkai bukaan bagasi, karet, lantai bagasi, ambang
    L = []
    for t in T: a, b = sq(t, .46 if math.sin(t) > 0 else .34); z = 1.232+.452*b; L.append((a*interp(z, (.78, 1.00, 1.25, 1.45, 1.69), (.575, .555, .505, .470, .445)), interp(z, (.78, 1.28, 1.45, 1.69), (3.735, 3.690, 3.655, 3.520)), z))
    KU = []
    for k, ds in ((1., .0), (1.12, .012)):
        for_ = []
        for t in T: a, b = sq(t, .22); z = 1.185+.530*b; for_.append((a*.655*(k if k == 1. else 1.0), interp(z, (.655, .90, 1.20, 1.30, 1.45, 1.60, 1.715), (3.775, 3.742, 3.694, 3.690, 3.640, 3.560, 3.490)), z))
        KU.append(np.array(for_))
    KD = np.array(L); cd = KD.mean(0); KD = np.c_[cd[0]+(KD[:, 0]-cd[0])*1.06, KD[:, 1]+.020, cd[2]+(KD[:, 2]-cd[2])*1.06]; loft('Bukaan_Bagasi_Kusen', [KD, KD*.5+KU[0]*.5, KU[0], KU[0]-[0, .05, 0]], 'Plastik_Halus', tutup=True, sudut=40)
    L = np.array(L); c = L.mean(0); u = lambda k, ds: np.c_[c[0]+(L[:, 0]-c[0])*k, L[:, 1]+ds, c[2]+(L[:, 2]-c[2])*k]; loft('Bukaan_Bagasi', [u(1.075, .030), u(1.05, .010), u(1.0, .0), u(.985, -.012), u(.985, -.050), u(1.02, -.080)], 'Trim_Gelap', tutup=True, sudut=50); strip('Karet_Bagasi', np.vstack([u(.992, .004), u(.992, .004)[:1]])[:-1], .014, .020, 'Karet', (0, 1, 0), tutup=True, c=.45)
    duri('Lantai_Bagasi', lambda a, b, h: B(a, b, .800+h), bulat([(-.545, 3.44), (.545, 3.44), (.545, 3.575), (-.545, 3.575)], .004), 'Karpet_Alas', -.016, .002, .003); duri('Kotak_Bagasi_Tutup', lambda a, b, h: B(a, b, .800+h), bulat([(-.40, 3.579), (-.060, 3.579), (-.050, 3.612), (.050, 3.612), (.060, 3.579), (.40, 3.579), (.40, 3.672), (-.40, 3.672)], .005), 'Dasbor', -.016, .003, .003); duri('Kotak_Bagasi_Lubang', lambda a, b, h: B(a, b, .800+h), [(-.062, 3.576), (.062, 3.576), (.062, 3.618), (-.062, 3.618)], 'Gelap', -.020, -.010, .001); [duri(f'Kotak_Bagasi_Sisi_{q}', lambda a, b, h, sx=sx: B(sx*a, b, .800+h), bulat([(.403, 3.579), (.530, 3.579), (.520, 3.672), (.403, 3.672)], .005), 'Dasbor_Gelap', -.016, .003, .003) for q, sx in (('L', -1), ('R', 1))]; duri('Ambang_Bagasi', lambda a, b, h: B(a, 3.700+b, .800+h), bulat([(-.56, -.03), (.56, -.03), (.56, .045), (-.56, .045)], .01), 'Dasbor_Gelap', -.03, .010, .005); pipa('Ambang_Bagasi_Kait', [(-.018, 3.735, .806), (-.018, 3.735, .824), (.018, 3.735, .824), (.018, 3.735, .806)], .0035, 'Krom_Satin')
    lembar('Bagasi_Sekat_Lantai', D, [(3.38, .73), (3.70, .73), (3.70, .81), (3.38, .81)], (), 'Dasbor_Gelap', naik=.05, r=.004, sisip=.03, h=.04)
def lantai():
    X = np.array([-.72, -.712, -.66, -.45, -.30, -.20, -.16, -.10, 0, .10, .16, .20, .30, .45, .66, .712, .72]); R = []
    for s, z, t, w in ((.385, .82, .02, .72), (.40, .72, .05, .72), (.45, .60, .09, .72), (.54, .510, .11, .72), (.70, .474, .115, .72), (.95, .466, .115, .72), (1.8, .466, .10, .72), (2.18, .470, .09, .72), (2.28, .50, .05, .70), (2.36, .60, .02, .515), (2.44, .688, 0, .515), (3.0, .694, 0, .515), (3.30, .694, 0, .53), (3.38, .73, 0, .60), (3.70, .76, 0, .60)):
        R.append([(max(-w, min(w, x)), s, z+t*math.exp(-(x/.155)**4)+(.06 if abs(x) > .715 and w > .7 else 0)) for x in X])
    loft('Karpet', R, 'Karpet', uv=12., sudut=60, tebal=.003); kotak('Trim_Kaki', (.700, .730), (.42, .69), (.49, 1.13), 'Dasbor_Gelap', .008, True); kotak('Ambang_Pintu_Dalam', (.700, .760), (.66, 2.24), (.470, .515), 'Dasbor_Gelap', .008, True)
    for n, x0, x1, s0, s1 in (('Kiri', -.64, -.21, .60, 1.18), ('Kanan', .21, .64, .60, 1.18), ('Kiri_2', -.62, -.20, 1.72, 2.12), ('Kanan_2', .20, .62, 1.72, 2.12)): duri(f'Alas_Kaki_{n}', lambda a, b, h: B(a, b, .477+max(0, .70-b)*.35+h), bulat([(x0, s0), (x1, s0), (x1, s1), (x0, s1)], .05), 'Karpet_Alas', -.002, .007, .003)
    loft('Dinding_Kaki', [[(x, s, z) for x in np.linspace(-.72, .72, 15)] for s, z in ((.385, .82), (.40, .95), (.43, 1.10), (.45, 1.22))], 'Karpet', sudut=60, tebal=.002)
def sabuk():
    for sx, t in ((-1, 'L'), (1, 'R')):
        xd = lambda s, z, o: sx*(float(D.f([(s, z)])[0])-o)
        for n, s0, zc, L in (('Depan', 1.640, 1.520, [(1.640, 1.505, .036), (1.645, 1.25, .036), (1.650, .95, .032), (1.655, .60, .030)]), ('Tengah', 2.575, 1.505, [(2.575, 1.49, .042), (2.555, 1.30, .046), (2.470, 1.09, .050), (2.41, .90, .055), (2.375, .72, .058)])):
            X = tempel_D(s0, zc, sx, .018); duri(f'Sabuk_{n}_Cincin_{t}', X, bulat([(-.036, -.014), (.036, -.014), (.030, .022), (.014, .046), (-.014, .046), (-.030, .022)], .012, 5), 'Trim_Gelap', -.012, .010, .005); duri(f'Sabuk_{n}_Ring_{t}', X, bulat([(-.034, -.030), (.034, -.030), (.031, -.002), (-.031, -.002)], .010, 5), 'Trim_Gelap', .006, .020, .004)
            J = halusi([(xd(s, z, o), s, z) for s, z, o in L], 22); strip(f'Sabuk_{n}_{t}', J, .047, .0014, 'Sabuk', (-sx, -.15, 0), c=.05); i = int(len(J)*(.52 if n == 'Tengah' else .5)); x0, s1, z1 = J[i]; T = J[i+1]-J[i-1]; T /= np.linalg.norm(T); S = np.cross(T, (-sx, -.15, 0)); S /= np.linalg.norm(S); S = S if S[1] > 0 else -S; Y = lambda a, b, h, o=J[i], T=T, S=S: B(*(o+S*a-T*b+np.array([-sx, 0, 0])*h)); duri(f'Sabuk_{n}_Lidah_{t}', Y, bulat([(-.034, .012), (.034, .012), (.030, -.012), (.012, -.018), (-.012, -.018), (-.030, -.012)], .005, 4), 'Plastik_Halus', -.004, .006, .002); duri(f'Sabuk_{n}_Lidah_Logam_{t}', Y, [(-.012, -.016), (.012, -.016), (.011, -.050), (-.011, -.050)], 'Krom_Satin', .0, .0022, .0005, [[(-.006, -.030), (.006, -.030), (.006, -.042), (-.006, -.042)]], sr=.003)
        G = sx*.118; kotak(f'Gesper_{t}', tuple(sorted((G-.013, G+.013))), (1.425, 1.480), (.66, .842), 'Plastik_Halus', .005); duri(f'Gesper_Tombol_{t}', lambda a, b, h: B(G+a, 1.452+b, .840+h), [(-.0095, -.016), (.0095, -.016), (.0095, .016), (-.0095, .016)], 'Tombol_Gesper', 0, .0055, .0012, sr=.002)
def perlengkapan():
    # pelindung matahari
    zm = lambda s: 1.622+.27*(s-1.0); V = bidm((0, 1.0, zm(1.0)-.010), (1, 0, 0), (0, -1, -.27), 'K_depan', True); p = lambda q: V.px(uv(q)); L = bulat(p('98,150 130,148 440,151 462,160 476,190 480,212 470,219 240,221 185,220 140,196 104,172'), .010, 4)
    for sx, n in ((1, 'Kiri'), (-1, 'Kanan')): X = lambda a, b, h, sx=sx: V.X(sx*a, b, h); duri(f'Pelindung_Matahari_{n}', X, L, 'Plafon', -.004, .015, .007, box=9.); c = p('448,217')[0]; duri(f'Pelindung_Jepit_{n}', X, bulat([(c[0]+a, c[1]+b) for a, b in ((-.026, -.006), (.026, -.006), (.026, .008), (-.026, .008))], .004), 'Trim_Gelap', 0, .021, .004)
    q = np.array(p('243,183 340,183 367,211 270,211')); c = q.mean(0); kartu('Label_Kantung_Udara', V.geser(.0154).X, c[0]-.052, c[0]+.052, c[1]+.026, c[1]-.026, 'Label_Udara'); 
    # konsol plafon
    K = bidm((0, 1.08, zm(1.08)-.006), (1, 0, 0), (0, -1, -.27), 'K_lampu', True); p = lambda q: K.px(uv(q)); O = bulat(p('352,610 366,565 410,525 480,510 605,505 740,510 805,525 848,565 862,610 850,665 815,715 770,735 605,738 445,735 400,715 364,665'), .02, 5); O2 = bulat(p('382,612 394,575 430,545 490,532 605,528 722,532 780,545 818,575 830,612 818,668 790,722 760,732 605,734 455,732 424,722 394,668'), .02, 5)
    R = [[K.P(*(np.array(q)*f), h) for q in O] for f, h in ((1.16, -.012), (1.04, .004), (1.0, .010))]; loft('Konsol_Plafon_Kaki', R, 'Plafon', tutup=True, sudut=60); duri('Konsol_Plafon_Bingkai', K.X, O, 'Trim_Gelap', -.004, .018, .006, [O2]); duri('Konsol_Plafon_Dasar', K.X, O2, 'Kisi_Titik', -.004, .0125, .002, box=30.); duri('Konsol_Plafon_Tengah', K.X, bulat(p('508,600 520,570 560,558 648,558 690,570 702,600 706,690 690,735 522,735 504,690'), .014, 5), 'Trim_Gelap', .006, .026, .009); duri('Konsol_Plafon_Tutup', K.X, bulat(p('545,590 665,590 668,684 542,684'), .006, 5), 'Plastik_Halus', .020, .0275, .003); duri('Konsol_Plafon_Saklar', K.X, bulat(p('560,692 654,692 652,730 562,730'), .003, 4), 'Plastik_Tombol', .020, .0300, .002)
    for i, q in enumerate(('402,688 545,694 550,733 420,730', '665,694 808,688 792,730 660,733')): duri(f'Konsol_Plafon_Lampu_{i+1}', K.X, bulat(p(q), .004, 4), 'Lensa_Lampu', .010, .0195, .003)
    # spion tengah
    qm = uv('527,252 684,252 690,262 681,292 672,299 541,299 531,292 521,262'); ms = .785
    for _ in range(4): M = Bid((0, ms, 0), -4., 0., 'K_depan'); q = np.array(M.px(qm)); ms = 1.817-(1.817-ms)*.262/np.ptp(q[:, 0])          # letak spion dari lebar nyata 262 mm
    f = bulat([tuple(a) for a in q], .008, 5); c = np.mean(f, 0); duri('Spion_Tengah_Rumah', M.X, f, 'Plastik_Halus', -.028, .004, .010); duri('Spion_Tengah_Kaca', M.X, [tuple(c+(np.array(a)-c)*[.968, .90]) for a in f], 'Cermin', .0035, .0048, .0006); print('SPION s', round(ms, 3), 'z', np.round(c, 3))
    for i, x in enumerate((-.036, .030)): pipa(f'Spion_Tengah_Kaki_{i+1}', [(x, ms-.024, c[1]+.010), (x, ms-.026, c[1]+.040), (x, .968, 1.618)], .009, 'Plastik')
    E = [_kd(np_px, .010) for np_px in ('470,212 540,212 606,212 672,212 738,212', '490,236 548,236 606,236 664,236 722,236', '512,258 560,258 606,258 652,258 700,258')]; print('FRIT', np.round(E[0][0], 3), np.round(E[2][-1], 3)); loft('Penutup_Sensor', E, 'Kisi_Titik', sudut=60, tebal=.001)
    # pegangan tangan, kisi atap, lampu
    for n, sx, s in (('Depan_L', -1, 1.375), ('Belakang_L', -1, 2.395), ('Belakang_R', 1, 2.395), ('Bagasi_L', -1, 3.20), ('Bagasi_R', 1, 3.20)):
        xe, ze = tepi(s); J = halusi([(sx*(xe-.020), s-.115, ze+.022), (sx*(xe-.075), s-.112, ze+.004), (sx*(xe-.112), s-.088, ze-.006), (sx*(xe-.120), s, ze-.008), (sx*(xe-.112), s+.088, ze-.006), (sx*(xe-.075), s+.112, ze+.004), (sx*(xe-.020), s+.115, ze+.022)], 31); strip(f'Pegangan_{n}', J, np.interp(np.abs(np.linspace(-1, 1, 31)), (0, .7, 1), (.024, .025, .034)), .014, 'Trim_Gelap', (-sx*.55, 0, -.83), c=.3)
    for n, s, w, l in (('Depan', 2.080, .027, .104), ('Bagasi', 3.02, .022, .075)):
        for sx, t in ((-1, 'L'), (1, 'R')):
            xe, ze = tepi(s); xc = xe-(.115 if n == 'Depan' else .035); e = .012; zp = zplafon(xc, s); m = (zplafon(xc+e, s)-zplafon(xc-e, s))/2/e; ax = np.array([1, 0, m])/math.hypot(1, m); no = np.array([ax[2], 0, -ax[0]]); X = lambda a, b, h, ax=ax, no=no, xc=xc, zp=zp, s=s, sx=sx: B(*((np.array([xc, s, zp])+ax*b+np.array([0, a, 0])+no*h)*[sx, 1, 1])); duri(f'Kisi_Atap_{n}_{t}_Bingkai', X, bulat([(-l, -w*1.25), (l, -w*1.25), (l*.94, w*1.25), (-l*.94, w*1.25)], .006), 'Trim_Gelap', -.006, .010, .004, [bulat([(-l*.86, -w*.82), (l*.86, -w*.82), (l*.82, w*.82), (-l*.82, w*.82)], .003)]); duri(f'Kisi_Atap_{n}_{t}_Dasar', X, [(-l*.9, -w), (l*.9, -w), (l*.9, w), (-l*.9, w)], 'Gelap', -.004, .0008, .0002); bm = bmesh.new()
            for i in np.linspace(-l*.78, l*.78, int(l/.0075)): pelat(bm, X, [(i-.0012, -w*.84), (i+.0012, -w*.84), (i+.0012, w*.84), (i-.0012, w*.84)], (), .0, .0078, .0004)
            new_obj(f'Kisi_Atap_{n}_{t}_Bilah', bm, 'Hitam_Kisi', sharp_angle=30); duri(f'Kisi_Atap_{n}_{t}_Knop', X, [(-l*.02-.004, -.010), (.004, -.010), (.004, .010), (-l*.02-.004, .010)], 'Perak', .004, .0105, .001)
    zl = zplafon(0, 2.255); X = lambda a, b, h: B(-.010+a, 2.255+b, zl+.001-h); duri('Lampu_Tengah_Rumah', X, bulat([(-.074, -.052), (.074, -.052), (.074, .058), (-.074, .058)], .016), 'Trim_Gelap', -.01, .012, .006); [duri(f'Lampu_Tengah_{i+1}', X, bulat([(a-.028, -.044), (a+.028, -.044), (a+.028, .000), (a-.028, .000)], .006), 'Lensa_Lampu', .006, .0145, .002) for i, a in enumerate((-.033, .033))]; duri('Lampu_Tengah_Saklar', X, bulat([(-.052, .014), (.052, .014), (.052, .038), (-.052, .038)], .005), 'Plastik_Tombol', .006, .0145, .002)
    zl = zplafon(0, 3.42); duri('Lampu_Bagasi', lambda a, b, h: B(a, 3.42+b, zl-h), bulat([(-.036, -.016), (.036, -.016), (.036, .016), (-.036, .016)], .005), 'Lensa_Lampu', -.004, .008, .002)
def semua(): plafon(); pilar(); pintu(); belakang(); lantai(); sabuk(); perlengkapan()
