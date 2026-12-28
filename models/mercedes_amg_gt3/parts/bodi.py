"""Panel bodi: kap, spatbor, bumper, pintu, samping, atap, bagasi."""
from .bentuk import *
from .kulit import kulit
from .dasar import mulus, jarak_garis
import os, math
KW = dict(h=float(os.environ.get('AMG_H', '.022')), r=.0022, celah=.0018, sisip=.012)
def kap(): kulit('Kap_Mesin', [KAP], 'Cat', **KW)
KAP = alir([hfF, hfC, R(wsb), R(kpC)], (0, -.2, 1), [(.30, .30, .800), (.498, -.50, .643), (.352, .489, .800), (.646, .60, .800), (.45, -.2, .727), (.30, -.62, .650), (.60, 0, .757)], genap=True)
SPA = alir([hfC, lurus(W1, DT, 8), dF1, R(dpl), R(gT), gF1, R(fln), R(arF1), R(ffl), hb2, R(hl2), R(hbl)], (.6, -.05, .8), [(.80, .13, .776), (.93, .28, .728), (.86, -.10, .752), (.95, -.1, .715), (.90, .60, .775), (.95, .75, .715)], halus=1e-3, lam=3.)
def spatbor(): kulit('Spatbor_Depan', [SPA], 'Cat', **KW)
CAP = alir([hfF, hbl, R(hl1), lurus(N, K1, 12), R(gO1), emC], (0, -.6, .8), [(.55, -.62, .585)], genap=True)
BIB = muka([gO3, chC, ch1, R(kq)], (0, -.4, .9), genap=True)
MKA = alir([lurus(K1, N, 12), hb1, ffl, R(arF0), R(ch2), R(kq), R(gO2)], (.55, -.75, .30), [(.644, -.702, .374), (.868, -.585, .372), (.915, -.538, .225), (.72, -.670, .209), (.79, -.655, .30), (.975, -.47, .33), (.80, -.70, .125), (.92, -.59, .135)], lam=2.)
def bumper(): kulit('Bumper_Depan', [CAP, BIB, MKA], 'Cat', **KW)
def _tiang(p=1.6):
    """Titik bantu antara busur roda depan dan bukaan samping; tanpa ini kulit menggelembung 40 mm melewati lebar resmi."""
    a, g = np.array(arF2), np.array(gF2); zg = g[:, 2].min(); O = []; di_z = lambda c, z: np.array([np.interp(z, c[c[:, 2].argsort(), 2], c[c[:, 2].argsort(), j]) for j in (0, 1)])
    for z in (.12, .17, .22, .27, .32, .37, .42):
        A, G = di_z(a, z), di_z(g, max(z, zg)); r = 1 if z >= zg else ((z-.07)/(zg-.07))**.7
        O += [(A[0]+(G[0]-A[0])*t**p*r, A[1]+(G[1]-A[1])*t, z) for t in (.3, .5, .7, .88)]
    return O
SID = alir([fln, gF2, gR, dpl, dF2, dB, R(dR2), qln, R(arR0), R(sk), R(arF2)], (1, 0, .05), [(1.004, 1.0, .17), (1.004, 1.5, .18), (1.006, 2.0, .20), (.975, .86, .50)]+_tiang(), halus=7e-4, lam=3.5)
def sisi(): kulit('Sisi_Bawah', [SID], 'Cat', **KW)
PIN = alir([lurus(DT, KF, 8), kB1, dR1, dR2, R(dB), R(dF2), R(dF1)], (1, 0, .1), [(.949, 1.922, .762), (.985, 1.5, .60), (.978, 1.4, .45), (.955, 1.5, .745)], halus=1e-3, lam=3.)
def pintu(): kulit('Pintu_Kulit', [PIN], 'Cat', **KW)
def _lengkung_atap(s, x):
    i = np.argsort(kT1[:, 1]); xe, ze = (float(np.interp(s, kT1[i, 1], kT1[i, k])) for k in (0, 2)); zc = float(np.interp(s, atC[:, 1], atC[:, 2])); return (x*xe, s, zc-(zc-ze)*x**3.6)
_ATP = [_lengkung_atap(s, x) for s in (1.62, 1.78, 1.94, 2.10, 2.26) for x in (.25, .5, .75)]
ATP = alir([wst, R(wsS), lurus(W1, DT, 6), lurus(DT, KF, 8), kT1, lurus(T2, HF, 10), R(hF), R(atC)], (0, 0, 1), _ATP, genap=True, lam=2.)
QUA = alir([lurus(HF, T2, 10), kT2, R(kB2), dR1, qln, arR1, R(tq), R(tU2), R(tS2), R(tS1)], (.65, .05, .75), [(.818, 2.917, .874), (.686, 2.70, .985), (.96, 2.62, .800), (.90, 2.45, .855), (.93, 3.02, .775), (.70, 3.05, .925), (.70, 3.30, .850)], halus=1.2e-3, lam=4.)
def samping(): kulit('Bodi_Samping', [ATP, QUA], 'Cat', **KW)
kcb = [lewat((0, 3.061, .93), (.30, 3.045, .93), (.42, 3.0, .94), (.478, 2.91, .97)), lewat((.478, 2.91, .97), (.492, 2.75, 1.03), (.492, 2.60, 1.08), (.480, 2.53, 1.11), (.44, 2.492, 1.13), n=40), lewat((.44, 2.492, 1.13), (.22, 2.488, 1.155), (0, 2.487, 1.165))]
DEK = alir([hF, tS1, R(lip), R(dkC)], (0, .3, 1), genap=True); kcb = [DEK['M'].X(DEK['M'].ke(c)) for c in kcb]; [c.__setitem__((slice(None), 0), np.abs(c[:, 0])) for c in kcb]
MBG = alir([lip, tS2, R(tU1), R(lidB), R(ldC)], (0, 1, .1), [(.3, 3.530, .80), (.40, 3.52, .77)], genap=True)
def bagasi():
    a = [lewat(kcb[0][0], *dkC[dkC[:, 1] > 3.09][::12], LPC), lip, R(tS1), R(hF), lewat(RT, kcb[2][-1], n=6), R(kcb[2]), R(kcb[1]), R(kcb[0])]; kulit('Tutup_Bagasi', [dict(k=a, M=DEK['M']), MBG], 'Cat', **KW)
BBL = alir([lidB, tD1, bsm, R(bb1), R(bmC)], (0, 1, 0), genap=True)
BSD = alir([tD2, tq, arR2, spT, oI, R(bb2), R(bsm)], (.7, .7, 0), [(.80, 3.37, .60), (.95, 3.18, .62)])
SPL = muka([spT, spB, R(spD), R(arR3)], (1, .15, 0), [(1.003, 3.12, .33)])
def bumperb(): kulit('Bumper_Belakang', [BBL, BSD, SPL], 'Cat', **KW)
KACAD = muka([wsb, wsS, R(wst), R(lewat(WC, (0, .99, 1.003), WTC, n=40))], (0, -.6, .8), genap=True)
KACAB = dict(k=[kcb[0], kcb[1], kcb[2], R(lewat(kcb[0][0], (0, 2.938, 1.0), (0, 2.776, 1.068), (0, 2.613, 1.131), kcb[2][-1], n=40))], M=DEK['M'])
KSP = muka([kB1, kB2, R(kT2), R(kT1)], (1, 0, .4), [(.752, 1.75, 1.0), (.745, 2.2, 1.0)])
# ---- lubang: jejak piksel foto dijatuhkan ke medan panel, sudutnya dibulatkan
from .alat import bulat as _bl, _luas
LB = {}
def lubangi(F, nama, P3, r=.008, n=4):
    M = F['M']; q = [tuple(p) for p in M.ke(np.asarray(P3, float))]; q = q if _luas(q) > 0 else q[::-1]; q = _bl(q, r, n) if r else q; L = M.X(np.array(q)); L = np.vstack([L, L[:1]]); m = len(L)//2; F.setdefault('lubang', []).append([L[:m+1], L[m:]]); LB[nama] = L; return L
def px(F, c, *T): f, u = pt(c, *T); return tembus(F['M'], f, u)
_I = halusi(px(SPA, 'a2', (770, 918), (815, 845), (865, 775), (920, 715), (975, 668)), 40); _O = halusi(px(SPA, 'a2', (1122, 868), (1150, 815), (1168, 765), (1176, 725), (1165, 692)), 40)
_p = lambda L, t: np.array([np.interp(t, np.linspace(0, 1, len(L)), L[:, k]) for k in range(3)])
KIS = 6
for k in range(KIS):
    t0, t1 = k/KIS*1.03, k/KIS*1.03+.62/KIS; lubangi(SPA, f'kisi{k}', [_p(_I, t0), _p(_O, t0), _p(_O, t1), _p(_I, t1)], .006)
lubangi(KAP, 'kap_kisi', px(KAP, 'a2', (560, 535), (620, 495), (935, 495), (880, 530)), .008)
_c = px(KAP, 'c1', (120, 399), (280, 392), (400, 375), (440, 345), (425, 330), (385, 352), (280, 371), (120, 377)); _c[:, 0] = np.abs(_c[:, 0])
_dp, _bk = halusi(np.vstack([[0, _c[0, 1]-.002, _c[0, 2]], _c[:4]]), 24), halusi(np.vstack([_c[4:], [0, _c[-1, 1]+.002, _c[-1, 2]]]), 24); SLOT = [_dp, lurus(_dp[-1], _bk[0], 4), _bk]
KUB = halusi(np.vstack([[_bk[0]], [[_bk[0, 0]+.035, _bk[0, 1]+.10, .74], [_bk[0, 0]+.03, _bk[0, 1]+.30, .77], [_bk[0, 0]-.02, .34, .80], [.15, .50, .81], [0, .53, .815]]]), 50); KUB = np.vstack([_bk[::-1][:-1], KAP['M'].X(KAP['M'].ke(KUB))])
def _kubah(M, P3, t, l):
    """Naikkan medan setinggi t di dalam poligon P3 (dicerminkan), melandai selebar l dari tepinya."""
    q = M.ke(np.vstack([P3, (P3*[-1, 1, 1])[::-1]])); T = np.vstack([q, q[:1]])
    from .kulit import _dalam
    def f(Q, y):
        o = []
        for c in np.array_split(np.atleast_2d(Q), len(np.atleast_2d(Q))//1500+1): d = jarak_garis(c, T)[0]; o.append(np.where(_dalam(c, [q]), mulus(np.clip(d/l, 0, 1)), 0)*t)
        return y+np.concatenate(o)
    M.tambah.append(f)
_kubah(KAP['M'], KUB, .011, .075)
SID_V = []
for k in range(7):
    x0 = 218+72*k; y0 = 838-(x0-215)*.105; lubangi(SID, f'dek{k}', px(SID, 'd2', (x0, y0), (x0+50, y0-5), (x0+98, y0+44), (x0+48, y0+50)), .006)
_t = np.linspace(0, math.tau, 24, endpoint=False) if 'math' in globals() else np.linspace(0, 2*np.pi, 24, endpoint=False)
lubangi(SID, 'knalpot', px(SID, 'd2', *[(757+50*np.cos(t), 808+26*np.sin(t)) for t in _t]), 0)
lubangi(SID, 'bukaan', px(SID, 'd2', (962, 735), (1062, 727), (1110, 762), (1152, 818), (1125, 826), (1040, 790)), .012)
lubangi(QUA, 'sendok', px(QUA, 'e3', (512, 362), (600, 353), (690, 358), (704, 372), (690, 383), (650, 384), (570, 375)), .006)
def BC_(x): i = np.argsort(bb1[:, 0]); return [float(np.interp(x, bb1[i, 0], bb1[i, k])) for k in (1, 2)]
def kaca():
    kulit('Kaca_Depan', [KACAD], 'Kaca_Depan', **{**KW, 'h': .04}); kulit('Kaca_Belakang', [KACAB], 'Kaca', **{**KW, 'h': .04})
    kulit('Kaca_Samping', [KSP], 'Kaca', **{**KW, 'h': .035})
