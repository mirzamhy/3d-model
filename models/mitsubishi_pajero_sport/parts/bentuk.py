"""Bentuk bodi Pajero Sport: medan permukaan dan garis kontur, semua dari garis 3D terukur (data/kurva.json) dan titik sudut."""
import json, numpy as np
from .dasar import *
from .dasar import _dalam
from .kulit import Miring, Rata, bingkai, kulit, bagi, garis3
P = lambda *a: np.array(a, float)
U_ = UKUR
def ke(M, uv, k='P7', n=14, x0=.8):
    """Titik foto -> titik di medan samping M (x,s,z)."""
    uv = r(uv) if isinstance(uv, str) else np.atleast_2d(uv); x = np.full(len(uv), x0)
    for _ in range(n): Q = di(k, uv, x=x); x = M.f(Q[:, 1:])
    return di(k, uv, x=x)
def X7(s, x): return di('P7', r(s) if isinstance(s, str) else s, x=x)
def poles(Q, d=4, n=40, k=1):
    """Lengkung polinom halus lewat titik terurut menurut koordinat k."""
    Q = np.array(Q, float); t = Q[:, k]; c, w = t.mean(), np.ptp(t)/2; u = np.linspace(t[0], t[-1], n); o = np.zeros((n, 3)); o[:, k] = u
    for j in range(3):
        if j != k: o[:, j] = np.polyval(np.polyfit((t-c)/w, Q[:, j], d), (u-c)/w)
    return o
def pas(nama, X, Y, ax=1):
    """Garis foto P7 dengan |x| halus yang diberikan: X = kunci (s atau z), Y = |x|."""
    L = np.array(JEJAK[nama]['P7']); x = np.full(len(L), .8)
    for _ in range(8): Q = di('P7', L, x=x); x = np.interp(Q[:, ax], X, Y)
    return di('P7', L, x=x)
# ---------------------------------------------------------------- penampang utama: x = X0(z) + o(s), dari garis pintu A, B, C yang tegak (paling pasti)
_zx = np.array([(.64, .853), (.68, .8535), (.73, .8535), (.78, .855), (.83, .858), (.88, .862), (.93, .864), (.98, .863), (1.03, .859), (1.08, .851), (1.14, .839), (1.19, .825), (1.24, .809), (1.30, .790), (1.36, .769), (1.42, .746)])
_cx = np.polyfit((_zx[:, 0]-1.03)/.39, _zx[:, 1], 6); X0 = lambda z: np.polyval(_cx, (np.clip(z, .60, 1.45)-1.03)/.39)
_so = np.array([(-.75, -.040), (-.55, -.022), (-.35, -.012), (.10, -.005), (.51, -.002), (1.1, 0), (1.65, .0003), (2.2, 0), (2.67, -.001), (3.1, -.005), (3.35, -.0115), (3.5, -.019), (3.65, -.0325), (3.8, -.050), (3.9, -.063)])
class _Lentur:
    """Spline kubik alami satu peubah."""
    def __init__(m, x, y): n = len(x); h = np.diff(x); A = np.eye(n); b = np.zeros(n); m.x, m.y, m.h = x, y, h; [A.__setitem__((i, slice(i-1, i+2)), [h[i-1], 2*(h[i-1]+h[i]), h[i]]) or b.__setitem__(i, 6*((y[i+1]-y[i])/h[i]-(y[i]-y[i-1])/h[i-1])) for i in range(1, n-1)]; m.M = np.linalg.solve(A, b)
    def __call__(m, t): t = np.clip(t, m.x[0], m.x[-1]); i = np.clip(np.searchsorted(m.x, t)-1, 0, len(m.h)-1); h, a, b = m.h[i], m.x[i+1]-t, t-m.x[i]; return m.M[i]*a**3/6/h+m.M[i+1]*b**3/6/h+(m.y[i]/h-m.M[i]*h/6)*a+(m.y[i+1]/h-m.M[i+1]*h/6)*b
OS = _Lentur(_so[:, 0], _so[:, 1])
def utama(s, z): return X0(z)+OS(s)
def pas2(nama, tambah=0.):
    """Garis foto P7 dijatuhkan ke penampang utama."""
    L = np.array(JEJAK[nama]['P7']); x = np.full(len(L), .8)
    for _ in range(10): Q = di('P7', L, x=x); x = utama(Q[:, 1], Q[:, 2])+tambah
    return di('P7', L, x=x)
# ---------------------------------------------------------------- garis fitur (x halus dari pasangan foto)
SABUK = pas2('sabuk')
GARF = pas('garF', [-.35, .1, .5, .9, 1.1], [.852, .853, .846, .842, .842])
GARB = pas2('garB', .004)
LIPB = pas2('lipB')
BAWAH = pas('bawah', [.6, 1.1, 1.6, 2.0, 2.35], [.827, .826, .826, .831, .842])
ARD = pas('arD', [-.45, -.40, -.2, 0, .2, .32, .40, .44], [.902, .905, .907, .9075, .905, .899, .888, .872])
ARB = pas('arB', [2.34, 2.38, 2.45, 2.56, 2.70, 2.95, 3.08, 3.20], [.880, .888, .896, .903, .907, .907, .905, .904])
FLF = pas('flarF', [-.55, -.40, -.1, .15, .30, .42, .47, .50], [.904, .905, .906, .903, .899, .893, .885, .877]); FLF = FLF[FLF[:, 1] > -.56]
FLB = pas('flarB', [2.26, 2.30, 2.36, 2.5, 2.7, 3.1, 3.25, 3.37], [.880, .890, .898, .904, .906, .906, .906, .904])
KELIM = pas('kelim', [.58, .75, .90, 1.07, 1.25, 1.5, 2.0, 2.4, 2.50, 2.56, 2.64], [.782, .743, .709, .673, .650, .641, .645, .640, .640, .672, .772])
KACAA = pas('kacaA', [.78, .90, 1.02, 1.15, 1.28, 1.5, 2.0, 2.4, 2.5], [.742, .720, .696, .672, .655, .656, .663, .652, .645])
_ku = K('kuart'); _ku = _ku[(_ku[:, 1] < 3.27) | (_ku[:, 2] > 1.5)]
KUART = pas('kuart', [2.5, 2.7, 2.9, 3.1, 3.25], [.642, .634, .625, .619, .620]); _i = KUART[:, 1].argmax()
_z = K('kuart', True); KUART = np.vstack([KUART[:_i-8], di('P7', np.array(JEJAK['kuart']['P7'])[_i-8:], x=np.interp(np.arange(_i-8, len(KUART)), np.arange(len(_z)), np.where(KURVA['kuart'][1], _z[:, 0], np.nan) if KURVA['kuart'][1][_i-8:].all() else _z[:, 0]))])
RELB = pas('relB', [1.05, 1.25, 1.5, 2.0, 2.4, 2.8, 3.1, 3.33], [.598, .597, .600, .602, .598, .578, .556, .535])
KACAF = poles(K('kacaF')[::-1], 3, 30)
LAMA, LAMB = K('lamA'), K('lamB'); BENSIN = pas('bensin', [2.83, 2.95, 3.06], [.855, .855, .855]); 
_b = K('bensin'); BENSIN = np.c_[np.interp(BENSIN[:, 2], [1.045, 1.10, 1.15, 1.21], [.894, .878, .855, .820]), BENSIN[:, 1:]]; BENSIN = di('P7', np.array(JEJAK['bensin']['P7']), x=BENSIN[:, 0])
PINA, PINB, PINC, SEMB, SEMD = K('pintuA', True), K('pintuB', True), K('pintuC', True), K('semB', True), K('semD', True)
KAP = K('kap'); KAP = KAP[KAP[:, 1] > -.27]; KAP = np.vstack([[(.826, -.262, 1.112)], KAP])
# ---------------------------------------------------------------- medan sisi atas (miring 45 derajat): sabuk, pilar, rel atap
_z0 = np.array([(1.05, 1.675), (1.15, 1.707), (1.3, 1.742), (1.6, 1.774), (2.0, 1.792), (2.4, 1.796), (2.8, 1.790), (3.2, 1.772), (3.5, 1.746), (3.7, 1.72)])
_c0 = np.polyfit(_z0[:, 0]-2.4, _z0[:, 1], 5); z0 = lambda s: np.polyval(_c0, np.asarray(s, float)-2.4)
def zatap(x, s): return z0(s)-.036*(np.abs(x)/.60)**2.6
_rel = P(*[(x, s, zatap(x, s)) for s in (1.25, 1.5, 1.8, 2.1, 2.4, 2.7, 3.0, 3.3, 3.5) for x in (.44, .50, .56)])
L2 = P(.688, 3.650, 1.447); PILD = P(L2, (.660, 3.625, 1.49), (.642, 3.598, 1.55), U_['sp1'], (.606, 3.545, 1.655), (.588, 3.52, 1.695))                       # lipatan pilar D
_mt = [SABUK[::3], KELIM[(KELIM[:, 1] < 2.45)][::3], KACAA[::3], KUART[::3], RELB[(RELB[:, 1] > 1.2)][::4], KACAF[::2], LAMA[::3], PILD, GARB[GARB[:, 1] > 2.0][::4], _rel, KAP[KAP[:, 1] > .12][::3], P((.79, .45, 1.19), (.775, .52, 1.262), (.745, .565, 1.315), (.612, 1.09, 1.655))]
MT = Miring((1, 0, 1), np.vstack(_mt), halus=1.5e-6)
def _ma(q):
    s, z = np.atleast_2d(q).T; x = np.full(len(s), .70)
    for _ in range(7):
        a = MT.ke(np.c_[x, s, z]); Pq = MT.X(a); g = Pq[:, 0]-x; dz = Pq[:, 2]-z; N = MT.n(a); x = x+np.clip(((Pq-np.c_[x, s, z])*N).sum(1)/np.maximum(N[:, 0], .12), -.06, .06)
    return x
# ---------------------------------------------------------------- medan sisi bawah
_lz = poles(LIPB, 2, 40); LZ = lambda s: np.interp(s, _lz[:, 1], _lz[:, 2])
def _mb(q):
    s, z = np.atleast_2d(q).T; zl = LZ(s); y = utama(s, np.maximum(z, zl)); t = np.maximum(zl-z, 0); y = y-(.13*t+1.0*t*t)
    for L, w in ((FLF, .22), (FLB, .30)):                                             # bahu cekung menuju lipatan spatbor
        d, t, _ = jarak_garis(q, L[:, 1:]); i = np.clip((t*(len(L)-1)), 0, len(L)-1.001); k = i.astype(int); xf = L[k, 0]*(1-i+k)+L[k+1, 0]*(i-k); A = np.maximum(xf-utama(s, np.maximum(z, zl)), 0); y = y+A*np.clip(1-d/w, 0, 1)**2*1.
    return y
# spatbor: bidang datar antara lipatan luar dan lubang roda; bagian depan menerus jadi sisi bumper
_mf = [FLF[::3], ARD[::4], P(U_['q2'], U_['q3'], U_['c1'], (.877, -.45, .355), (.882, -.45, .42), (.874, -.585, .76))]
MF_ = Medan('S', np.vstack(_mf), halus=1e-5)
_mr = [FLB[::3], ARB[::4], P((.900, 3.27, .60), (.890, 3.28, .50), (.886, 3.45, .60), (.880, 3.45, .70), (.852, 3.62, .72), (.852, 3.62, .60))]
MR_ = Medan('S', np.vstack(_mr), halus=1e-5)
MF, MR = Rata(MF_.f, -.75, .65, .28, 1.15, .02), Rata(MR_.f, 2.1, 3.9, .28, 1.2, .02)
MA = Rata(_ma, .05, 3.8, 1.10, 1.72, .02)
_zs = lambda s: np.interp(s, SABUK[:, 1], SABUK[:, 2], left=1.21, right=1.33)
def _gelung(L, dl):
    """Lebar luar garis untuk uji dalam: bidang spatbor ditutup jauh ke bawah roda."""
    return np.vstack([L[:, 1:], [(L[-1, 1], .1), (L[0, 1], .1)]])
_RD, _RB = _gelung(FLF, 0), _gelung(FLB, 0)
class Sisi(Medan):
    def __init__(m): m.j = 'S'; m.a, m.b, m.c, m.t = m.U['S']; m.tambah = []
    def ke(m, P): return np.atleast_2d(np.array(P, float))[:, 1:]
    def dasar(m, q):
        q = np.atleast_2d(np.array(q, float)); s, z = q.T; w = mulus((z-_zs(s)+.03)/.07)*mulus((s-.10)/.25); w = np.where(z > 1.40, np.where(s > .1, 1., w), w); y = _mb(q); y = np.where(w > 0, y*(1-w)+MA.f(q)*w, y)
        # punggung lipatan: naik lembut ke garis lalu turun
        for L, H, l, a, b in ((GARF, .0042, .030, (-.45, -.30), (.95, .45)), (GARB, .0050, .030, (1.35, 1.95), (3.42, 3.34)), (LIPB, .0030, .030, (.35, .50), (2.42, 2.15))):
            d = jarak_garis(q, L[:, 1:])[0]; t = mulus((s-a[0])/(a[1]-a[0]))*mulus((b[0]-s)/(b[0]-b[1])); y = y+H*np.exp((.004-np.hypot(d, .004))/l)*t
        for R, M in ((_RD, MF), (_RB, MR)):
            i = (s > R[:, 0].min()-.02) & (s < R[:, 0].max()+.02) & (z < R[:, 1].max()+.02)
            if i.any(): d = jarak_garis(q[i], np.vstack([R, R[:1]]))[0]; w = mulus(.5+np.where(_dalam(q[i], [R]), d, -d)/.012); y[i] = y[i]*(1-w)+M.f(q[i])*w
        return y
SISI = Sisi()
# bahu spatbor depan: menekuk masuk ke tepi kap dan ujung lampu. x tepi dari P1 (siluet), x sambungan bumper dari P8 dan P2; s,z tetap dari foto samping
E1 = U_['m1']+.25*(KAP[0]-U_['m1'])
def _bahu():
    sm = SEMD[:5].copy(); sm[:, 0] = (.828, .842, .857, .871, .884); g = E1+(KAP[0]-E1)*np.linspace(0, 1, 7)[:, None]; T = np.vstack([sm, g, KAP[1::3]]); T[:, 0] -= SISI.f(T[:, 1:])
    kz = np.interp(np.linspace(-.20, .32, 14), KAP[:, 1], KAP[:, 2]); O = [(0, s, z-d) for s, z in zip(np.linspace(-.20, .32, 14), kz) for d in (.11, .14, .18, .23)]+[(0, a, b) for a, b in SEMD[6:16:2, 1:]]+[(0, -.25, z) for z in (.90, .94, .98)]+[(0, s, z) for s in (.42, .47, .52) for z in (.95, 1.0, 1.05, 1.1, 1.15, 1.2, 1.25)]
    M = Medan('S', np.vstack([T, O]), halus=2e-6); return Rata(M.f, -.42, .54, .84, 1.32, .01)
_BH = _bahu()
SISI.tambah = [lambda q, y: y+np.minimum(_BH.f(np.c_[np.clip(q[:, 0], -.40, .52), np.clip(q[:, 1], .86, 1.30)]), 0)*mulus((.50-q[:, 0])/.10)*mulus((q[:, 1]-.93)/.06)]
def di_sisi(L): return np.c_[SISI.f(np.asarray(L)[:, 1:]), np.asarray(L)[:, 1:]]
def tembak(nama, x0=.75): return ke(SISI, np.array(JEJAK[nama]['P7']), x0=x0, n=10)
_i = KELIM[:, 1] > 2.44; KELIM[_i] = tembak('kelim', .68)[_i]; KUART = tembak('kuart', .66)
def cek():
    for n, L in dict(SABUK=SABUK, KACAA=KACAA, KELIM=KELIM, KUART=KUART, PINA=PINA, PINB=PINB, PINC=PINC, SEMB=SEMB, GARB=GARB, FLB=FLB, ARB=ARB, ARD=ARD, FLF=FLF, LAMB=LAMB, LAMA=LAMA, BENSIN=BENSIN, KACAF=KACAF, PILD=PILD).items():
        e = (SISI.f(L[:, 1:])-L[:, 0])*1000; print(n, len(L), 'selisih mm rata %.1f maks %.1f di %s'%(np.abs(e).mean(), np.abs(e).max(), np.round(L[np.abs(e).argmax()], 2)))
# ---------------------------------------------------------------- kap mesin: tepi depan + dua pasang lipatan (P1 x P8), profil tengah dari siluet P7
KFR = P((.821, -.268, 1.1145), (.813, -.350, 1.1130), (.780, -.455, 1.1095), (.72, -.547, 1.1035), (.62, -.632, 1.0955), (.508, -.710, 1.0890), (.36, -.759, 1.0850), (.2, -.790, 1.0825), (0, -.803, 1.081))
KFR = halusi(np.vstack([KFR, [(-.2, -.790, 1.0825)]]), 80); KFR = KFR[KFR[:, 0] >= 0]; KFR = np.vstack([KFR, [(0, -.803, 1.081)]])
KLA = P((.507, -.706, 1.0885), (.518, -.678, 1.112), (.530, -.643, 1.131), (.545, -.598, 1.149), (.555, -.553, 1.161), (.565, -.505, 1.172), (.574, -.455, 1.181), (.583, -.367, 1.1905), (.590, -.275, 1.197), (.599, -.16, 1.204), (.618, 0, 1.217), (.645, .16, 1.234))
SIL = r('188,543 192,539 200,533 210,526 220,519.5 230,513.5 240,508 260,501.5 280,497 300,493 320,489 360,482.5 380,480 420,475 480,467.5')      # siluet kap di P7
def sil(x, turun): q = di('P7', SIL, x=np.full(len(SIL), x)); q[:, 2] -= turun; return q
_sb = np.vstack([sil(.42, .004), [(.42, .10, 1.264), (.42, .30, 1.276)]]); KLB = P(*[(x, np.interp(z, _sb[:, 2], _sb[:, 1])+.004, z) for x, z in ((.398, 1.156), (.412, 1.176), (.424, 1.192), (.436, 1.206), (.455, 1.224), (.472, 1.239), (.492, 1.252), (.515, 1.263), (.54, 1.272))])
_ka = halusi(KLA, 40); _kb = halusi(KLB, 40)
def _kap(q, y):
    q = np.abs(np.atleast_2d(q)*[1, 0])+np.atleast_2d(q)*[0, 1]; s = q[:, 1]
    d, t, g = jarak_garis(q, _ka[:, :2]); y = y+.0024*np.exp((.005-np.hypot(d, .005))/.040)*mulus((.10-s)/.25)
    d, t, g = jarak_garis(q, _kb[:, :2]); f = mulus((s+.70)/.12)*mulus((.24-s)/.30); luar = q[:, 0] > np.interp(s, _kb[:, 1], _kb[:, 0]); return y+f*np.where(luar, .0032*np.exp((.003-np.hypot(d, .003))/.022), .0032)
_tp = np.vstack([KAP[1::2], [(.752, .345, 1.268), (.6, .345, 1.2755), (.3, .335, 1.2785), (0, .33, 1.280)], KFR[::4]])
import sys as _sys
if 'tulis_tepi' in _sys.argv: json.dump(dict(wl=.02, tepi=_tp.tolist(), lipat=np.vstack([KLA[2:-2:2], KLB[1::2]-[0, 0, .0032]]).tolist(), kontur=[], depan=KFR[::2].tolist(), samping=np.vstack([KAP, [(.752, .345, 1.268)]]).tolist()), open(DATA/'kap_tepi.json', 'w')); raise SystemExit
_kp = np.array(json.load(open(DATA/'kap.json')))
_kd = Medan('T', _kp, halus=1e-7); _sg = np.linspace(-.62, .10, 73); _xe = np.interp(_sg, KFR[::-1, 1], KFR[::-1, 0]); _xe = np.where(_sg > -.268, np.interp(_sg, KAP[:, 1], KAP[:, 0]), _xe); _g = lambda x: _kd.f(np.c_[np.broadcast_to(x, _sg.shape), _sg]); _z6, _m6, _ze = _g(.63), (_g(.64)-_g(.62))/.02, _g(_xe)
def _sisi_kap(q, y):
    """Sisi kap di atas lampu: dari lipatan turun lurus ke tepi, tanpa cekungan."""
    x, sq = np.abs(q[:, 0]), q[:, 1]; I = lambda v: np.interp(sq, _sg, v); L = np.maximum(I(_xe)-.63, .02); t = np.clip((x-.63)/L, 0, 1); z6, m, ze = I(_z6), I(_m6), I(_ze); T = z6+m*L*t+(ze-z6-m*L)*t*t; lama = _kd.f(np.c_[np.minimum(np.maximum(x, .63), .63+L), sq])
    return y+np.maximum(T-lama, 0)*mulus((sq+.54)/.12)*mulus((.06-sq)/.20)
KAPM = Medan('T', _kp, halus=1e-7, tambah=[_kap, _sisi_kap])
# ---------------------------------------------------------------- kaca depan
_kf = poles(KACAF, 2, 12); KACAD = Medan('T', np.vstack([_kf[::2], [(.762, .405, 1.232)], np.c_[np.zeros(7), P((.422, 1.317), (.545, 1.384), (.656, 1.454), (.767, 1.525), (.878, 1.591), (.989, 1.649), (1.056, 1.682))-[0, .003]]]), halus=1e-4)
def tembus(M, uv, k, t0=.80, t1=1.25, n=400, akhir=False, m=None):
    """Titik pertama sinar foto menembus medan M (dicari dengan melangkah, aman untuk sudut landai)."""
    uv = r(uv) if isinstance(uv, str) else np.atleast_2d(uv); o, d = sinar(k, uv); J_ = np.linalg.norm(o-[0, 1.4, 1.2]); L = J_/np.linalg.norm(d, axis=1); t0, t1 = (1+m[0]/J_, 1+m[1]/J_) if m else (t0, t1); t = np.linspace(t0, t1, n); P_ = o+d[:, None]*(L[:, None]*t)[..., None]; P_[..., 0] = np.abs(P_[..., 0]); q = P_.reshape(-1, 3); q = q@M.R.T if hasattr(M, 'R') else q; g = (q[:, M.c]-M.f(np.c_[q[:, M.a], q[:, M.b]])).reshape(len(uv), n); O_ = []
    for i in range(len(uv)):
        j = np.where(g[i, :-1]*g[i, 1:] <= 0)[0]
        if not len(j): O_.append([np.nan]*3); continue
        j = j[-1 if akhir else 0]; w = g[i, j]/(g[i, j]-g[i, j+1]); O_.append(P_[i, j]*(1-w)+P_[i, j+1]*w)
    O_ = np.array(O_); O_[:, 0] = np.abs(O_[:, 0]); return O_
KTA = tembus(KACAD, '945,289 1000,286 1060,283.8 1120,282.5 1198,282', 'P1', akhir=False)
