"""Garis bodi Ferrari 296 GT3 dalam (x, s, z): hasil jejak foto (data/garis.json) dengan simpul yang disamakan antar panel."""
import numpy as np
from .dasar import KURVA, halusi
from .kulit import Miring, bagi
P = lambda *a: np.array(a, float)
G = KURVA
def titik(L, p): return int(np.linalg.norm(L-np.asarray(p, float), axis=1).argmin())
def tarik(L, a, b, n=60):
    """Potongan kurva L dari dekat a ke dekat b, ujungnya digeser halus tepat ke a dan b."""
    a, b = np.asarray(a, float), np.asarray(b, float); u = np.linspace(0, len(L)-1, 900); L = np.stack([np.interp(u, np.arange(len(L)), L[:, k]) for k in range(3)], 1); i, j = titik(L, a), titik(L, b); Q = L[i:j+1] if i < j else L[j:i+1][::-1]
    if len(Q) < 3: return lurus(a, b)
    c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; t = c/c[-1]; Q = Q+(a-Q[0])*((1-t)**2)[:, None]+(b-Q[-1])*(t**2)[:, None]; u = np.linspace(0, c[-1], n); return np.stack([np.interp(u, c, Q[:, k]) for k in range(3)], 1)
def lewat(*p, n=60): return halusi(np.array(p, float), n)
def lurus(a, b, n=24): a, b = np.asarray(a, float), np.asarray(b, float); return a+(b-a)*np.linspace(0, 1, n)[:, None]
R = lambda L: np.asarray(L)[::-1]
# ---- simpul depan
KC0 = P(0, -.980, .480); N0 = P(.522, -.826, .494); N2 = P(.676, -.640, .565); N3 = P(.882, -.424, .599); HJ = P(.663, -.850, .457)
W1 = P(.728, .410, .716); WC = P(0, -.120, .740); Dt = P(.757, .510, .722); F1 = P(.984, .490, .654); A0 = P(.990, -.262, .600); B3 = P(.955, -.345, .110)
MX = P(.487, -.960, .345); mT0 = P(0, -1.072, .312); mC = P(.787, -.718, .264); finI = P(.533, -.911, .150)
hfF = tarik(G['hfF'], KC0, N0); hl1 = tarik(G['hlT'], N0, N2); hl2 = tarik(G['hlT'], N2, N3); hfC = tarik(G['hfC'], N2, W1); hlB = tarik(G['hlB'], N3, HJ); hlJ = tarik(G['hlJ'], HJ, N0); fT = tarik(G['fT'], N3, A0)
wsb = tarik(G['wsb'], WC, W1); mT1 = tarik(G['mT'], mT0, MX); mT2 = lewat(MX, (.579, -.895, .354), (.678, -.822, .346), (.748, -.752, .316), mC)
bar = lewat(KC0, (0, -1.020, .461), (0, -1.055, .436), (0, -1.076, .395), (0, -1.080, .350), mT0, n=36)
bel = lewat(N0, (.520, -.880, .478), (.512, -.930, .445), (.500, -.955, .400), MX, n=30)
arF1 = tarik(G['arF'], F1, A0, 80); arF0 = tarik(G['arF'], A0, B3); arF1[:, 0] = np.minimum(arF1[:, 0], 1.012)
bwh = lewat(finI, (.66, -.835, .112), (.80, -.690, .108), (.90, -.530, .108), B3); fin = lewat(finI, (.62, -.850, .172), (.715, -.783, .213), mC, n=24)
fTR = lewat(Dt, (.800, .512, .708), (.880, .506, .690), F1, n=24)
# ---- kabin
WT = P(.555, .930, 1.044); WTC = P(0, .790, 1.058); T = P(.584, 1.720, .994); RA = P(.515, 2.085, .985); RC = P(0, 1.940, 1.030)
wsS = tarik(G['wsS'], W1, WT); wst = tarik(G['wst'], WTC, WT); kTo = tarik(G['kTo'], Dt, T, 90)
D2 = P(.690, 1.605, .868); kW1, kW2 = tarik(G['kW'], Dt, D2), tarik(G['kW'], D2, T)
atp = lewat(WTC, (0, 1.05, 1.100), (0, 1.35, 1.120), (0, 1.65, 1.100), (0, 1.82, 1.066), RC, n=50); rf = lewat(T, (.572, 1.85, .998), (.548, 1.98, .992), RA, n=24)
SQ = P(.560, 2.700, .845); BC = P(0, 3.130, .786); bk1 = tarik(G['bk'], RC, RA); bk2 = tarik(G['bk'], RA, SQ); bk3 = tarik(G['bk'], SQ, BC)
# ---- pintu dan samping
D0 = P(.872, .470, .195); D4 = P(.892, 1.570, .245); Db = P(.918, 1.690, .600); AR0 = P(.985, 2.300, .130)
dF = lewat(Dt, (.802, .493, .690), (.839, .488, .615), (.866, .486, .500), (.884, .482, .360), D0); dR1 = tarik(G['dR'], D2, Db); dR2 = tarik(G['dR'], Db, D4)
skD = lewat(D0, (.880, .80, .206), (.885, 1.15, .220), (.888, 1.40, .234), D4); skR = lewat(D4, (.905, 1.80, .256), (.935, 2.02, .240), (.965, 2.18, .185), AR0)
siA = P(.742, 1.940, .836); siB = P(.838, 1.748, .641); siO = P(.892, 1.822, .637); siC = P(.905, 1.880, .720); siT = P(.879, 1.930, .800)
siI = lewat(siB, (.792, 1.835, .715), (.758, 1.905, .785), siA, n=24); siE = lewat(siO, siC, siT, n=24); siU = lewat(siT, (.830, 1.950, .826), siA, n=14); siD = lurus(siB, siO, 8); reU = lewat(D2, (.700, 1.78, .850), siA, n=24); reD = lurus(Db, siB, 8)
AR1 = P(1.012, 3.060, .262); ARs = P(1.006, 2.905, .652); E = P(.905, 3.262, .735); PB = P(.962, 3.212, .335)
arR1 = tarik(G['arR'], AR0, ARs, 90); arR2 = tarik(G['arR'], ARs, AR1, 40)
for _q in (arR1, arR2): _q[1:-1, 0] = np.interp(_q[1:-1, 1], (2.28, 2.42, 2.60, 2.80, 2.92, 3.06), (.987, 1.000, 1.010, 1.012, 1.008, 1.012))
_sm = lewat(ARs, (.992, 3.02, .690), (.955, 3.16, .718), E, n=30); sm = _sm
LQ = P(.600, 3.325, .777); LC = P(0, 3.425, .797); TS = P(.838, 3.262, .748); lip1 = tarik(G['lip'], LC, LQ); lip2 = tarik(G['lip'], LQ, TS); lip3 = lurus(TS, E, 6); dekC = lewat(BC, (0, 3.24, .792), (0, 3.34, .796), LC, n=20)
sq = lewat(SQ, (.628, 2.800, .834), (.650, 2.900, .822), (.655, 3.060, .806), (.632, 3.220, .790), LQ)
vb = lewat(E, (.938, 3.240, .690), (.955, 3.222, .600), (.962, 3.214, .480), PB, n=40); vbB = lewat(PB, (.978, 3.175, .262), (.998, 3.110, .240), AR1, n=24)
# ---- buritan
TLC = P(0, 3.400, .467); VI = P(.915, 3.232, .720); VJ = P(.925, 3.190, .345); BBC = P(0, 3.424, .326); TX = P(.812, 3.262, .575)
tfB = tarik(G['tfB'], TLC, TX); tfS = tarik(G['tfS'], TX, TS); lip4 = lurus(TS, VI, 6); vbi = lewat(VI, (.930, 3.215, .620), (.934, 3.202, .480), VJ, n=40)
bbB = lewat(BBC, (.24, 3.414, .318), (.32, 3.395, .345), (.40, 3.385, .401), (.52, 3.362, .432), (.66, 3.315, .418), (.80, 3.255, .383), VJ)
bmC = lewat(TLC, (0, 3.420, .455), (0, 3.426, .435), (0, 3.420, .400), (0, 3.414, .355), BBC, n=24)
msh = np.vstack([tarik(G['msU'], G['msU'][0], G['msU'][-1]), tarik(G['msD'], G['msD'][-1], G['msD'][0])[1:]]); tlU = lewat((.497, 3.352, .752), (.62, 3.318, .748), (.73, 3.285, .744), (.806, 3.250, .738)); tlL = tarik(G['tlD'], tlU[0], tlU[-1])
def cermin(*L): L = np.vstack([np.atleast_2d(l) for l in L]); return np.vstack([L, L*[-1, 1, 1]])
def muka(k, n, isi=(), genap=False, halus=1e-6, lubang=(), h=.022, tambah=(), **kw):
    """Satu bidang: medan licin lewat semua tepinya (+ titik dalam), dicerminkan bila menyentuh garis tengah."""
    A = np.vstack([bagi(c, .02) for c in k]+([np.atleast_2d(np.array(isi, float))] if len(isi) else []))
    if genap: A = cermin(A)
    M = Miring(n, A, halus=halus, tambah=tambah, atas=(0, -1, 0) if abs(n[2]) > 3*max(abs(n[0]), abs(n[1])) else (0, 0, 1)); f = dict(k=list(k), M=M, **kw)
    if len(lubang): f['lubang'] = lubang
    return f

def geser(L, a=None, b=None):
    """Geser ujung kurva tepat ke a / b, melandai ke tengah."""
    L = np.array(L, float); t = np.linspace(0, 1, len(L))[:, None]
    if a is not None: L = L+(np.asarray(a)-L[0])*(1-t)**2
    if b is not None: L = L+(np.asarray(b)-L[-1])*t**2
    return L
def licin(k, n, isi=(), genap=False, halus=2e-4, **kw):
    """Seperti muka, tetapi medan boleh menyimpang sedikit dari garis ukur supaya pantulan mengalir; tepinya lalu dijatuhkan ke medan itu."""
    f = muka(k, n, isi, genap, halus, **kw); M = f['M']; K = [M.X(M.ke(c)) for c in f['k']]
    if genap: K = [np.where(np.abs(np.asarray(c)[:, :1]) < 1e-9, d*[0, 1, 1], d) for c, d in zip(f['k'], K)]
    d = np.concatenate([np.linalg.norm(a-b, axis=1) for a, b in zip(f['k'], K)]); f['k'] = K; print('licin geser rata %.1f maks %.1f mm' % (d.mean()*1e3, d.max()*1e3)); return f
from .kulit import Halus
from .dasar import mulus as _mu
def alir(k, n, isi=(), genap=False, halus=6e-4, lubang=(), h=.07, lam=1., lebar=.14, **kw):
    """Medan spline yang diperhalus (pantulan mengalir), lalu selisih kecil ke garis tepi disebar melandai ke dalam sehingga tepi tetap tepat di garis bersama."""
    A = np.vstack([bagi(c, .02) for c in k]+([np.atleast_2d(np.array(isi, float))] if len(isi) else [])); M = Halus(n, A, halus=halus, atas=(0, -1, 0) if abs(n[2]) > 3*max(abs(n[0]), abs(n[1])) else (0, 0, 1), genap=genap, h=h, lam=lam)
    E = np.vstack([bagi(c, .012) for c in k]); E = E[np.abs(E[:, 0]) > 1e-6] if genap else E; E = cermin(E) if genap else E; Q = E@M.R.T; S, dl = Q[:, :2], Q[:, 2]-M.f(Q[:, :2]); print('alir selisih rata %.1f maks %.1f mm' % (np.abs(dl).mean()*1e3, np.abs(dl).max()*1e3))
    def kor(q, y):
        o = []
        for c in np.array_split(np.atleast_2d(q), len(q)//1500+1):
            d2 = ((c[:, None]-S)**2).sum(2); w = 1/(d2+4e-6)**2; o.append((w@dl)/w.sum(1)*(1-_mu(np.sqrt(d2.min(1))/lebar)))
        return y+np.concatenate(o)
    M.tambah.append(kor); f = dict(k=list(k), M=M, **kw)
    if len(lubang): f['lubang'] = lubang
    return f
def jepit_x(L, m=1.013): L = L.copy(); d = L[:, 0]-(m-.02); L[:, 0] = np.where(d > 0, m-.02+.02*(1-np.exp(-np.maximum(d, 0)/.02)), L[:, 0]); L[0], L[-1] = L[0]*0+L[0], L[-1]; return L
from .dasar import sinar
def tembus(M, foto, uv, zm=1.5):
    """Sinar piksel foto -> titik (|x|, s, z) pada medan M (tembusan pertama dari arah kamera)."""
    o, d = sinar(foto, uv); O = []
    for v in np.atleast_2d(d):
        v = v/np.linalg.norm(v); c = None
        def g(t): P = o+v*np.reshape(t, (-1, 1)); P = np.c_[np.abs(P[:, 0]), P[:, 1:]]; q = M.ke(P); return np.einsum('ij,j->i', P-M.X(q), M.R[2]), P
        D_ = float(np.linalg.norm(o-np.array([0, 1.3, .5]))); t = np.linspace(max(.3, D_-3.2), D_+3.2, 1600); y, P = g(t); ok = (P[:, 0] < 1.15) & (P[:, 1] > -1.22) & (P[:, 1] < 4.3) & (P[:, 2] > -.1) & (P[:, 2] < zm); i = np.where((y[:-1] > 0) & (y[1:] <= 0) & ok[:-1])[0][0]; a, b = t[i], t[i+1]
        for _ in range(30): m = (a+b)/2; a, b = (m, b) if g([m])[0][0] > 0 else (a, m)
        O.append(g([a])[1][0])
    return np.array(O)
