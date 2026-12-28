"""Garis bodi BMW M4 GT3 EVO dalam (x, s, z): hasil jejak foto (data/garis.json) dengan simpul yang disamakan antar panel."""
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
KC0 = P(0, -.742, .664); N1 = P(.602, -.645, .635); N2 = P(.745, -.535, .662); N3 = P(.978, -.358, .694); N0 = P(.397, -.757, .570)
W1 = P(.722, .775, .888); WC = P(0, .475, .913); Dt = P(.800, .825, .850)
K1 = P(.299, -.803, .612); K5 = P(.062, -.820, .615); K4 = P(.050, -.803, .162); K3 = P(.238, -.793, .174); K2 = P(.338, -.813, .335); C1 = P(0, -.828, .612); C2 = P(0, -.812, .158)
I0 = P(.529, -.782, .345); B0 = P(.545, -.748, .162); B3 = P(1.017, -.325, .172); A0 = P(1.006, -.305, .600); A1 = P(1.012, .372, .706); F1 = P(1.013, .582, .650); P1 = P(1.004, .705, .245); P0 = P(1.010, .470, .200); G0 = P(.872, -.462, .612)
hfF = np.vstack([lewat(KC0, (.145, -.740, .672), (.237, -.731, .673)), tarik(G['hfF'], (.237, -.731, .673), N1)[1:]])
hl1, hl2, hl3 = tarik(G['hlT'], N0, N1), tarik(G['hlT'], N1, N2), tarik(G['hlT'], N2, N3)
hfC = tarik(G['hfC'], N2, W1)
hlB = np.vstack([tarik(G['hlB'], N0, G0), lewat(G0, (.93, -.41, .648), N3, n=20)[1:]])
kT = tarik(G['kT'], K1, K5); kO1 = tarik(G['kO'], K1, K2); kO2 = tarik(G['kO'], K2, K3); kI = lewat(K5, (.034, -.842, .560), (.021, -.850, .47), (.019, -.850, .36), (.024, -.840, .25), K4)
emb = lewat(C1, (0, -.808, .624), (0, -.772, .643), KC0, n=20)
bar = lewat(C1, (0, -.852, .55), (0, -.862, .44), (0, -.860, .30), (0, -.840, .20), C2, n=40)
arF0, arF1 = tarik(G['arF'], B3, A0), tarik(G['arF'], A0, A1)
bbE = lewat(B0, (.70, -.700, .156), (.85, -.610, .158), (.95, -.495, .163), B3)
liF = tarik(G['liF'], I0, B0); itk = lewat(K2, (.39, -.805, .350), (.46, -.795, .352), I0, n=20)
fTR1 = lewat(Dt, (.800, .700, .770), (.842, .615, .712), (.925, .580, .696), (1.000, .572, .682), F1); fTR2 = tarik(G['fTR'], F1, P1); fTR2[:, 0] = 1.013-.009*np.linspace(0, 1, len(fTR2))**2; plF = lewat(P0, (1.012, .418, .40), (1.013, .384, .58), A1)
# ---- kabin
WT = P(.569, 1.400, 1.243); WTC = P(0, 1.310, 1.272); R0 = P(.446, 2.550, 1.176); RTC = P(0, 2.780, 1.224); T = P(.703, 2.885, .996); R1 = P(.558, 3.060, 1.058); R2 = P(.562, 3.425, .957); RWC = P(0, 3.430, 1.004)
wsb = lewat(WC, (.20, .495, .915), (.40, .565, .912), (.58, .668, .903), W1); wsS = tarik(G['wsS'], W1, WT); wst = lewat(WTC, (.20, 1.318, 1.270), (.40, 1.350, 1.260), WT)
D2 = P(.772, 1.985, .905); D3 = P(.872, 2.105, .757); D4 = P(.898, 1.930, .245); D0 = P(.832, .790, .165)
kW1, kW2 = tarik(G['kW'], Dt, D2), tarik(G['kW'], D2, T); kTo = tarik(G['kTo'], Dt, T, 90)
rwt = lewat(RTC, (.18, 2.755, 1.221), (.34, 2.670, 1.204), R0); rwS1 = tarik(G['rwS'], R0, R1); rwS2 = lewat(R1, (.583, 3.20, 1.022), (.588, 3.34, .980), R2); rwb = lewat(RWC, (.25, 3.428, .996), (.45, 3.426, .976), R2)
atp = lewat(WTC, (0, 1.55, 1.297), (0, 1.80, 1.306), (0, 2.06, 1.306), (0, 2.38, 1.283), (0, 2.62, 1.250), RTC)
# ---- pintu dan samping belakang
dF = np.vstack([lewat(Dt, (.826, .770, .800), (.867, .732, .750), (.905, .718, .68)), tarik(G['dF'], (.905, .718, .68), D0)[1:]])
dR1 = lewat(D2, (.830, 2.055, .850), D3); dR2 = tarik(G['dRB'], D3, D4); dB = tarik(G['dRB'], D4, D0)
L1 = P(.838, 3.420, .800); L2 = P(.752, 3.722, .697); S1 = P(.608, 3.778, .914); S2 = P(.605, 3.800, .826); S3 = P(.588, 3.835, .728); TI = P(.273, 3.862, .790)
hSh = lewat(D3, (.925, 2.38, .776), (.978, 2.66, .796), (1.000, 2.93, .800), (.985, 3.16, .784), (.920, 3.33, .787), L1)
V1 = P(.792, 3.762, .640); V2 = P(.866, 3.728, .640); V3 = P(.886, 3.688, .385); V4 = P(.805, 3.728, .391); AR1 = P(.972, 3.300, .288); AR0 = P(1.004, 2.545, .270); H2 = P(.923, 1.995, .262); H3 = P(.940, 2.322, .390); H1 = P(.947, 2.402, .655); I2 = P(.884, 2.290, .388); I1 = P(.866, 2.318, .668)
tU2 = tarik(G['tlU'], S2, L1); tU1 = tarik(G['tlU'], TI, S2); tD1 = tarik(G['tlD'], TI, S3); tD2 = tarik(G['tlD'], S3, L2); tD3 = tarik(G['tlD'], L2, L1)
arR = tarik(G['arR'], AR0, AR1, 90); arR[:, 0] = np.interp(arR[:, 1], (2.50, 2.65, 2.80, 2.95, 3.10, 3.20, 3.30), (1.004, 1.010, 1.016, 1.018, 1.012, .998, .972)); rfB = lewat(V3, (.921, 3.56, .352), (.950, 3.43, .318), AR1); rvO = lewat(V2, (.878, 3.722, .56), V3); rvI = tarik(G['rvI'], V1, V4)
hBk = lewat(H2, (.975, 2.20, .262), AR0); hFr = lewat(H2, (.950, 2.110, .300), (.962, 2.235, .360), H3); hIn = lewat(H3, (.955, 2.365, .52), H1); hUp = lewat(H1, (.922, 2.290, .705), D3)
TLC = P(0, 3.905, .550); LPC = P(0, 3.922, .943); BBC = P(0, 3.990, .414)
trS1 = tarik(np.vstack([R2, G['trS']]), R2, S1); trS2 = tarik(G['trS'], S1, S2); lip = lewat(LPC, (.25, 3.905, .940), (.45, 3.855, .930), S1); trL = np.vstack([tarik(G['trL'], S3, (.40, 3.89, .557)), lewat((.40, 3.89, .557), (.25, 3.900, .551), TLC)[1:]])
rbB = np.vstack([lewat(BBC, (.27, 3.987, .414), (.42, 3.975, .413)), tarik(G['rbB'], (.42, 3.975, .413), V4)[1:]])
emrC = lewat(LPC, (0, 3.930, .905), (0, 3.913, .855), (0, 3.905, .78), (0, 3.893, .66), TLC, n=30); dekC = lewat(RWC, (0, 3.60, .978), (0, 3.78, .955), LPC, n=30); bmC = lewat(TLC, (0, 3.960, .530), (0, 3.992, .475), BBC, n=20)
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
_a = arF1[-1].copy(); arF1[:, 0] = np.minimum(arF1[:, 0], np.interp(np.linspace(0, 1, len(arF1)), (0, .4, 1), (1.006, 1.011, 1.012))); arF1[-1] = _a
from .dasar import sinar
def tembus(M, foto, uv):
    """Sinar piksel foto -> titik (|x|, s, z) pada medan M (tembusan pertama dari arah kamera)."""
    o, d = sinar(foto, uv); O = []
    for v in np.atleast_2d(d):
        v = v/np.linalg.norm(v); c = None
        def g(t): P = o+v*np.reshape(t, (-1, 1)); P = np.c_[np.abs(P[:, 0]), P[:, 1:]]; q = M.ke(P); return np.einsum('ij,j->i', P-M.X(q), M.R[2]), P
        t = np.linspace(1., 9., 1200); y, P = g(t); ok = (P[:, 0] < 1.15) & (P[:, 1] > -1.1) & (P[:, 1] < 4.3) & (P[:, 2] > -.1) & (P[:, 2] < 1.5); i = np.where((y[:-1] > 0) & (y[1:] <= 0) & ok[:-1])[0][0]; a, b = t[i], t[i+1]
        for _ in range(30): m = (a+b)/2; a, b = (m, b) if g([m])[0][0] > 0 else (a, m)
        O.append(g([a])[1][0])
    return np.array(O)
