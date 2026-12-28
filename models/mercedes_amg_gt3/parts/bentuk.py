"""Garis bodi Mercedes-AMG GT3 Evo dalam (x, s, z): hasil jejak foto (data/garis.json) dengan simpul yang disamakan antar panel."""
import numpy as np
import re
from pathlib import Path
from .dasar import KURVA, halusi, di as _foto
from .kulit import Miring, bagi
P = lambda *a: np.array(a, float)
G = KURVA
POT = eval(re.search(r'^POT = (dict\(.*?\)\))$', open(Path(__file__).resolve().parent.parent/'ukur'/'kurva.py', encoding='utf8').read(), re.S | re.M).group(1))
def titik(L, p): return int(np.linalg.norm(L-np.asarray(p, float), axis=1).argmin())
def tarik(L, a, b, n=60):
    """Potongan kurva L dari dekat a ke dekat b, ujungnya digeser halus tepat ke a dan b."""
    a, b = np.asarray(a, float), np.asarray(b, float); u = np.linspace(0, len(L)-1, 900); L = np.stack([np.interp(u, np.arange(len(L)), L[:, k]) for k in range(3)], 1); i, j = titik(L, a), titik(L, b); Q = L[i:j+1] if i < j else L[j:i+1][::-1]
    if len(Q) < 3: return lurus(a, b)
    c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; t = c/c[-1]; Q = Q+(a-Q[0])*((1-t)**2)[:, None]+(b-Q[-1])*(t**2)[:, None]; u = np.linspace(0, c[-1], n); return np.stack([np.interp(u, c, Q[:, k]) for k in range(3)], 1)
def lewat(*p, n=60): return halusi(np.array(p, float), n)
def lurus(a, b, n=24): a, b = np.asarray(a, float), np.asarray(b, float); return a+(b-a)*np.linspace(0, 1, n)[:, None]
R = lambda L: np.asarray(L)[::-1]
def pt(c, *T):
    """Piksel potongan foto (lihat POT di ukur/kurva.py) -> (nama foto, piksel foto)."""
    f, x, y, s, _ = POT[c]; return f, np.array(T, float)/s+[x, y]
def dix(c, x, *T): f, u = pt(c, *T); return _foto(f, u, POT[c][4] < 0, x=x)
L3 = lambda s: [tuple(map(float, p.split(','))) for p in s.split()]
def jepit(L, m=1.0225): L = np.array(L, float); d = L[:, 0]-(m-.012); L[:, 0] = np.where(d > 0, m-.012+.012*(1-np.exp(-np.maximum(d, 0)/.012)), L[:, 0]); return L
# ---- hidung, kap, lampu
KC0, GT, GB, CB = P(0, -.755, .613), P(0, -.835, .482), P(0, -.838, .116), P(0, -.893, .090)
NH, N2, N, O, FH, A0, B3 = P(.628, -.480, .626), P(.762, -.462, .648), P(.571, -.693, .505), P(.866, -.312, .659), P(.877, -.380, .583), P(1.019, -.300, .540), P(1.012, -.365, .112)
K1, Kq, Cq, W1, DT = P(.508, -.780, .405), P(.450, -.757, .108), P(.450, -.868, .093), P(.782, 1.085, .827), P(.842, 1.085, .841)
hfF = lewat(KC0, *L3('.165,-.750,.612 .30,-.728,.607 .42,-.692,.603 .52,-.635,.603 .588,-.565,.611'), NH)
hfC = lewat(NH, *L3('.645,-.41,.676 .672,-.28,.702 .697,-.14,.726 .728,.10,.758 .750,.40,.788 .765,.75,.809'), W1, n=90)
hbl = lurus(NH, N2, 8); hl1, hl2 = tarik(G['hlT'], N, N2), tarik(G['hlT'], N2, O); hb1, hb2 = tarik(G['hlB'], N, FH), tarik(G['hlB'], FH, O); ffl = lewat(FH, (.940, -.365, .576), A0, n=16)
gO1 = lewat(GT, (.15, -.829, .480), (.30, -.822, .466), (.42, -.803, .441), K1); gO2 = lewat(K1, *L3('.585,-.742,.344 .637,-.720,.283 .660,-.710,.232 .652,-.703,.170 .610,-.708,.132 .56,-.722,.117'), Kq); gO3 = lewat(Kq, (.30, -.797, .108), (.15, -.828, .114), GB)
ch1 = lewat(CB, (.237, -.884, .090), Cq); ch2 = lewat(Cq, *L3('.579,-.848,.097 .72,-.800,.103 .84,-.738,.107 .93,-.655,.109 .985,-.560,.110 1.006,-.460,.111'), B3); kq = lurus(Kq, Cq, 8)
A1, B4 = P(1.013, .290, .545), P(1.010, .368, .062)
arF0, arF1, arF2 = jepit(lewat(B3, *L3('1.012,-.385,.22 1.014,-.382,.325 1.017,-.350,.44'), A0)), jepit(lewat(A0, *L3('1.022,-.24,.594 1.022,-.16,.639 1.021,-.07,.662 1.018,.02,.666 1.012,.10,.656 1.008,.18,.628 1.008,.25,.582'), A1)), jepit(lewat(A1, *L3('1.018,.335,.445 1.018,.36,.312 1.014,.368,.18'), B4))
G1, G2, G3 = P(.962, .437, .605), P(.989, .497, .486), P(.958, .800, .220)
gF1 = tarik(G['gF'], G1, G2); gF2 = np.minimum(tarik(G['gF'], G2, G3), [1.012, 9, 9]); fln = lurus(A1, G2, 10)
_g = dix('d1', .955, (1037, 370), (1041, 430), (1060, 500), (1100, 570), (1160, 625)); G4 = P(.958, _g[0, 1], .622); gR = lewat(G3, *_g[::-1][:-1], G4); gT = lewat(G1, (.964, .475, .616), (.962, .55, .622), G4, n=20)
# ---- kabin
WTC, WT, WC = P(0, 1.307, 1.171), P(.602, 1.480, 1.122), P(0, .700, .819)
wsb = lewat(WC, *L3('.15,.712,.819 .30,.746,.818 .44,.800,.815 .573,.872,.813 .69,.965,.817'), W1); wsS = lewat(W1, *L3('.774,1.150,.885 .735,1.240,.962 .680,1.340,1.034'), WT); wst = lewat(WTC, (.15, 1.328, 1.168), (.30, 1.385, 1.156), (.45, 1.440, 1.140), WT)
KF, KE, T2, T, D2, HF, RT = P(.812, 1.195, .851), P(.700, 1.460, 1.024), P(.653, 2.330, 1.099), P(.688, 2.668, .981), P(.824, 2.100, .875), P(.560, 2.450, 1.140), P(0, 2.450, 1.184)
kB1 = lewat(KF, *L3('.838,1.32,.856 .850,1.50,.861 .852,1.70,.867 .845,1.90,.872'), D2); kB2 = lewat(D2, *L3('.800,2.215,.875 .764,2.365,.884 .723,2.510,.908'), T); kT1 = lewat(KF, *L3('.780,1.280,.880 .731,1.370,.964 .690,1.490,1.041 .655,1.650,1.107 .642,1.840,1.135 .642,2.010,1.136 .648,2.200,1.120'), T2, n=80); kT2 = lewat(T2, (.659, 2.510, 1.050), (.670, 2.610, 1.012), T, n=30)
hF = lewat(RT, (.20, 2.448, 1.181), (.40, 2.447, 1.168), HF)
# ---- pintu dan samping
D4, D0, Dp, Dq, AR0, ARm, ARt, ARs = P(.985, 2.065, .438), P(.957, .985, .296), P(.974, .955, .622), P(.998, 2.172, .575), P(1.010, 2.250, .068), P(1.021, 2.315, .575), P(1.022, 2.885, .640), P(1.018, 2.985, .490)
dF1 = lewat(DT, *L3('.905,1.035,.815 .948,.993,.770 .966,.965,.700'), Dp); dF2 = lewat(Dp, *L3('.973,.950,.52 .964,.950,.44 .957,.950,.37 .954,.957,.32'), D0)
dB = np.minimum(tarik(G['dB'], D0, D4), [.996, 9, 9]); dR1 = lewat(D2, *L3('.885,2.170,.850 .937,2.208,.812 .975,2.212,.745 .992,2.198,.66'), Dq); dR2 = lewat(Dq, (.998, 2.140, .515), (.994, 2.110, .475), D4); qln = lurus(Dq, ARm, 10); dpl = lurus(G4, Dp, 12)
sk = lewat(B4, *L3('1.012,.54,.066 1.016,.80,.074 1.018,1.10,.080 1.018,1.40,.081 1.018,1.75,.078'), AR0, n=80)
arR0 = jepit(lewat(AR0, (1.015, 2.238, .22), (1.018, 2.245, .38), (1.020, 2.275, .49), ARm)); arR1 = jepit(lewat(ARm, *L3('1.022,2.355,.625 1.022,2.41,.676 1.022,2.48,.719 1.020,2.57,.745 1.018,2.66,.752 1.017,2.74,.741 1.018,2.815,.709'), ARt)); arR2 = jepit(lewat(ARt, (1.022, 2.935, .580), ARs))
# ---- buritan
OUT, IN, LP, LS = P(.869, 3.125, .738), P(.353, 3.592, .711), P(.530, 3.420, .822), P(.519, 3.482, .768)
tS1 = lewat(HF, *L3('.557,2.55,1.108 .557,2.72,1.052 .562,2.91,.979 .565,3.04,.937 .557,3.20,.892 .546,3.33,.855'), LP); tS2 = lurus(LP, LS, 8); tU1, tU2 = tarik(G['tlU'], IN, LS), tarik(G['tlU'], LS, OUT); Mq = P(.560, 3.538, .681); tD1, tD2 = tarik(G['tlD'], IN, Mq), tarik(G['tlD'], Mq, OUT); tq = lewat(OUT, (.935, 3.115, .712), (.985, 3.080, .690), (1.012, 3.00, .663), ARt)
LPC, LDC, BC, Bq = P(0, 3.531, .886), P(0, 3.628, .713), P(0, 3.643, .432), P(.560, 3.563, .424)
lip = lewat(LPC, (.15, 3.522, .880), (.30, 3.497, .866), (.42, 3.462, .846), LP); lidB = lewat(LDC, (.13, 3.622, .713), (.25, 3.608, .712), IN); bb1 = lewat(BC, (.26, 3.628, .432), (.45, 3.592, .431), Bq); OE = P(.768, 3.390, .195); bb2 = lewat(Bq, *L3('.620,3.548,.405 .665,3.525,.362 .707,3.480,.294'), OE)
SC, SE, SD = P(.998, 3.180, .511), P(.965, 3.352, .165), P(1.008, 2.995, .132); spT = lewat(ARs, (1.010, 3.08, .498), SC, n=16); spB = lewat(SC, *L3('.994,3.23,.396 .989,3.27,.328 .985,3.30,.261 .979,3.33,.200'), SE); spD = lewat(SD, (.990, 3.10, .133), (.975, 3.24, .143), SE, n=20); arR3 = lewat(ARs, (1.018, 3.0, .37), (1.014, 3.0, .25), SD)
oI = lewat(SC, *L3('.978,3.265,.527 .930,3.340,.532 .857,3.395,.524 .795,3.437,.497 .757,3.450,.462 .735,3.448,.409 .734,3.432,.346 .746,3.412,.275'), OE, n=60); bsm = lewat(Mq, (.560, 3.578, .62), (.560, 3.605, .54), (.560, 3.598, .47), Bq, n=30); bmC = lewat(LDC, (0, 3.665, .66), (0, 3.690, .58), (0, 3.690, .50), (0, 3.668, .455), BC, n=30)
atC = lewat(WTC, *L3('0,1.42,1.193 0,1.60,1.221 0,1.80,1.236 0,1.95,1.240 0,2.12,1.234 0,2.30,1.213'), RT); dkC = lewat(RT, *L3('0,2.613,1.131 0,2.776,1.068 0,2.938,1.000 0,3.061,.945 0,3.20,.910 0,3.38,.892'), LPC); ldC = lewat(LPC, (0, 3.552, .855), (0, 3.578, .80), (0, 3.604, .76), LDC, n=20)
kpC = lewat(KC0, *L3('0,-.60,.667 0,-.45,.706 0,-.25,.745 0,0,.779 0,.30,.808 0,.50,.818'), WC); emC = lewat(GT, (0, -.822, .530), (0, -.793, .585), KC0, n=20); chC = lewat(GB, (0, -.866, .101), CB, n=8)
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
