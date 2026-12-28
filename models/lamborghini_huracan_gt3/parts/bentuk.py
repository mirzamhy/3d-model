"""Garis bodi Lamborghini Huracán GT3 EVO2 dalam (x, s, z): hasil jejak foto (data/garis.json) dengan simpul yang disamakan antar panel."""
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
E0 = P(0, -.882, .485); hC = P(.439, -.822, .489); lA = P(.473, -.817, .487); lB = P(.540, -.833, .440); lT = P(.785, -.482, .600); nM = P(0, -1.068, .320); nC = P(.307, -1.070, .334)
A0 = P(.992, -.200, .638); A2 = P(1.000, -.343, .430); B3 = P(1.022, -.372, .135); bL = P(.720, -.790, .112)
wB = P(.778, .092, .780); wM = P(0, -.210, .760); qF = P(.788, .230, .779); Dt = P(.808, .325, .744); F1 = P(.988, .425, .662); A1 = P(.972, .150, .666); P0 = P(.990, .388, .190); P1 = P(.990, .472, .190)
hdF = np.vstack([lewat(E0, (.09, -.880, .484), (.173, -.873, .483), n=16), tarik(G['hdF'], (.173, -.873, .483), hC)[1:]])
hlU = tarik(G['hlU'], lA, lT); hlL = np.vstack([lewat(lB, (.587, -.803, .450), (.638, -.768, .462), (.676, -.739, .472), (.700, -.7205, .4785), n=30), lewat((.700, -.7205, .4785), (.7105, -.7085, .4845), (.7175, -.692, .4945), n=10)[1:], lewat((.7175, -.692, .4945), (.729, -.661, .514), (.753, -.586, .554), lT, n=30)[1:]])          # tepi bawah lampu: sudut tegas, dibaca di foto B1
fdS = lewat(lT, (.827, -.398, .627), (.878, -.352, .649), (.930, -.300, .660), (.970, -.243, .652), A0)
nsB = lewat(nM, (.12, -1.070, .326), (.22, -1.072, .331), nC); nsS = tarik(G['nsS'], nC, lA); stB = tarik(G['stB'], nC, bL)
bmC = lewat(nC, (.445, -1.012, .356), (.583, -.940, .360), (.721, -.834, .367), (.860, -.690, .380), (.950, -.520, .402), A2)
hid = lewat(nM, (0, -1.052, .350), (0, -1.002, .394), (0, -.941, .441), E0, n=30)
hdS = tarik(G['hdS'], hC, wB)
def _ar(L, xs): L = L.copy(); L[:, 0] = np.interp(np.linspace(0, 1, len(L)), *xs); return L
_af = G['arF']; arF0 = tarik(_af, B3, A2); arFm = tarik(_af, A2, A0); arF1 = tarik(_af, A0, A1); arF2 = tarik(_af, A1, P0); arF2[:, 0] = np.interp(np.linspace(0, 1, 60), (0, .3, .7, 1), (.972, .966, .974, .990))
bbB = lewat(bL, (.840, -.700, .098), (.945, -.570, .098), (1.005, -.440, .115), B3)
fdR = lewat(qF, (.794, .285, .761), Dt, (.862, .372, .714), (.930, .402, .686), F1); blR = lewat(F1, (.994, .440, .60), (1.000, .444, .45), (.998, .456, .30), P1)
# ---- kabin
wT = P(.638, .751, 1.012); wTC = P(0, .560, 1.074); T = P(.599, 2.000, .859); RC = P(.572, 1.905, 1.004); RCC = P(0, 1.800, 1.098)
wsb = lewat(wM, (.149, -.205, .761), (.306, -.160, .763), (.463, -.090, .766), (.621, .000, .771), wB); wsS = lewat(wB, (.749, .220, .832), (.723, .350, .884), (.692, .480, .930), (.663, .620, .974), wT); wst = lewat(wTC, (.122, .572, 1.071), (.251, .600, 1.066), (.380, .645, 1.056), (.509, .700, 1.040), wT)
D2 = P(.690, 1.615, .801); D3 = P(.806, 1.782, .705); D5 = P(.834, 1.778, .534); D4 = P(.797, 1.614, .178); D0 = P(.830, .468, .160)
kTb1, kTb2 = lewat(qF, (.803, .400, .741), (.808, .575, .721), (.795, .780, .731), (.775, .980, .746), (.744, 1.270, .769), D2), tarik(G['kTb'], D2, T); kTo = tarik(G['kTo'], qF, T, 90)
atp = lewat(wTC, (0, .840, 1.109), (0, 1.080, 1.119), (0, 1.320, 1.118), (0, 1.560, 1.112), RCC); rfR = lewat(RCC, (.20, 1.815, 1.092), (.40, 1.850, 1.064), (.52, 1.885, 1.030), RC, n=30); rcT = lewat(RC, (.594, 1.955, .935), T, n=16)
TT = kTo[int(np.abs(kTo[:, 1]-1.845).argmin())]; rcA = lewat(RC, RC*.5+TT*.5+[.012, 0, .010], TT, n=12)                      # batas atap - pilar belakang
# ---- pintu dan samping belakang
dF = lewat(Dt, (.838, .400, .690), (.862, .440, .600), (.868, .452, .450), (.852, .460, .300), D0); dB = lewat(D0, (.826, .800, .156), (.814, 1.200, .163), D4)
dR1 = lewat(D2, (.760, 1.722, .757), D3, n=20); dR2 = lewat(D3, (.829, 1.804, .620), D5, n=20); dR3 = lewat(D5, (.833, 1.732, .420), (.820, 1.672, .290), D4)
M1 = P(.876, 1.965, .538); M2 = P(.811, 1.909, .524); M3 = P(.842, 1.795, .325); M4 = P(.896, 1.883, .291); M5 = P(.800, 1.640, .165); M6 = P(.900, 1.812, .142); M7 = P(.930, 1.998, .172)
AR0 = P(.958, 2.288, .185); AR1 = P(.954, 3.030, .230); LC = P(.708, 3.262, .806); LM = P(0, 3.430, .836); OC = P(.813, 3.103, .650); RE1 = P(.900, 3.088, .668); RE3 = P(.932, 3.146, .250); FA = P(.948, 2.896, .603)
crs = np.vstack([lewat(D3, (.772, 1.930, .768), (.752, 2.060, .795), (.775, 2.210, .818), (.794, 2.350, .829), n=40), tarik(G['shU'], (.794, 2.350, .829), LC)[1:]])
lip = lewat(LM, (.25, 3.422, .834), (.454, 3.397, .828), (.60, 3.340, .816), LC, n=40); tlE = lewat(LC, (.752, 3.205, .755), (.785, 3.150, .702), OC, n=24); opR = lewat(OC, (.860, 3.094, .660), RE1, n=10); rEd = lewat(RE1, (.915, 3.140, .634), (.925, 3.168, .595), (.934, 3.172, .491), (.935, 3.160, .36), RE3, n=30); fsL = lewat(RE1, (.930, 3.005, .636), FA, n=16); rBt = lurus(RE3, AR1, 6)
_rr = G['arR']; arR = tarik(_rr, AR0, AR1, 90); arR[:, 0] = np.interp(np.linspace(0, 1, 90), (0, .25, .5, .8, 1), (.958, .966, .960, .950, .954))
arRa, arRb = tarik(arR, AR0, FA), tarik(arR, FA, AR1)
rSl = lewat(AR0, (.950, 2.16, .182), (.940, 2.08, .177), M7, n=20)
# ---- kap mesin: tepi samping dari celah yang terlihat di foto A2 dan C2, ditembakkan ke medan kap mesin
ecS = lewat(RC, (.550, 2.120, .996), (.500, 2.320, .960), (.455, 2.560, .915), (.405, 2.800, .874), (.396, 2.950, .852), (.412, 3.100, .838), P(.436, 3.398, .829))
dkC = lewat(RCC, (0, 2.071, 1.040), (0, 2.45, .972), (0, 2.85, .900), (0, 3.15, .853), (0, 3.30, .838), LM, n=40)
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
