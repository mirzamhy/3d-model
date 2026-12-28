"""Panel bodi: kap, spatbor, bumper, pintu, samping, atap, buritan."""
from .bentuk import *
from .kulit import kulit
from .dasar import mulus, jarak_garis, rapat
import os
KW = dict(h=float(os.environ.get('F2_H', '.022')), r=.0022, celah=.0018, sisip=.012)
# bukaan kap: mulut lebar di depan, jembatan di dalamnya
hvF, hvB, hvR = P(.276, -.655, .600), P(.290, -.540, .640), P(.300, -.275, .716); hv0, hv1 = P(0, -.700, .604), P(0, -.215, .728)
lb1 = lewat(hv0, (.14, -.692, .604), hvF, n=24); lb2 = lewat(hvF, hvB, (.300, -.40, .682), hvR, n=24); lb3 = lewat(hvR, (.15, -.225, .727), hv1, n=24)
KAP = alir([hfF, hl1, hfC, R(wsb), lewat(WC, (0, -.17, .735), hv1, n=8)] and [hfF, hl1, hfC, R(wsb), lewat(WC, (0, -.170, .734), hv1, n=8), R(lb3), R(lb2), R(lb1), lewat(hv0, (0, -.80, .568), (0, -.90, .525), KC0, n=24)], (0, -.45, .9), [(.377, -.79, .548), (.45, -.55, .648), (.50, -.25, .738), (.55, 0., .755), (.40, -.15, .735), (.62, -.40, .672), (.70, .10, .765)], genap=True)
SPA = alir([hfC, lurus(W1, Dt, 6), fTR, arF1, R(fT), R(hl2)], (.45, -.12, .88), [(.90, 0., .770), (.905, .20, .757), (.895, -.18, .725), (.88, .38, .720)])
def kap(): kulit('Kap_Mesin', [KAP], 'Cat', **KW)
JB = lambda P_: np.asarray(P_)
def _jembatan():
    """Jembatan di dalam mulut kap: tepi depan tebal, menyatu rata di belakang."""
    M = KAP['M']; f = lambda x, s, d: M.X(M.ke(np.array([[x, s, .68]])))[0]-np.array([0, 0, d]); a = [f(x, -.560+.02*(x/.28)**2, .004) for x in np.linspace(0, .272, 14)]; b = [f(x, s, d) for x, s, d in ((.272, -.540, .004), (.280, -.45, .010), (.283, -.36, .008), (.284, -.283, .001))]; c = [f(x, -.283+.060*(1-(x/.284)**2), .001) for x in np.linspace(.284, 0, 14)]; g = [f(0, s, d) for s, d in ((-.223, .001), (-.35, .004), (-.45, .004), (-.560, .004))]; a, c = np.array(a), np.array(c); a[-1] = b[0]; c[0] = b[-1]; c[-1] = g[0]; a[0] = g[-1]
    return alir([a, lewat(*b, n=20), c, lewat(*g, n=20)], (0, -.4, .9), genap=True)
def jembatan(): kulit('Kap_Jembatan', [_jembatan()], 'Cat', **{**KW, 'sisip': .030, 'r': .005})
def spatbor(): kulit('Spatbor_Depan', [SPA], 'Cat', **KW)
CAP = alir([hfF, bel, R(mT1), R(bar)], (0, -.8, .6), [(.25, -1.030, .437), (.25, -1.058, .390), (.42, -.975, .44), (.25, -1.066, .345)], genap=True)
MKA = alir([R(hlJ), R(hlB), fT, arF0, R(bwh), fin, R(mT2), R(bel)], (.6, -.78, .2), [(.700, -.795, .400), (.80, -.700, .400), (.86, -.610, .430), (.925, -.470, .420), (.94, -.42, .30), (.80, -.700, .200)])
def bumper(): kulit('Bumper_Depan', [CAP, MKA], 'Cat', **KW, rata=[(bel, .15, 1.), (None, 0, .5)])
PIN = alir([kW1, dR1, dR2, R(skD), R(dF)], (1, 0, .1), [(.918, 1.471, .600), (.905, 1.0, .600), (.912, 1.0, .450), (.925, 1.40, .440), (.895, .70, .55)])
def pintu(): kulit('Pintu_Kulit', [PIN], 'Cat', **KW)
ATP = alir([wst, R(wsS), lurus(W1, Dt, 6), kTo, rf, R(bk1), R(atp)], (0, 0, 1), [(.30, 1.35, 1.105), (.45, 1.35, 1.082), (.30, 1.0, 1.090), (.45, 1.65, 1.060), (.30, 1.75, 1.072)], genap=True)
REC = alir([dR1, reD, siI, R(reU)], (1, -.3, .2), [(.800, 1.80, .745)])
QUA = alir([rf, bk2, sq, lip2, lip3, R(sm), R(arR1), R(skR), R(dR2), lurus(Db, siB, 8), siD, siE, siU, R(reU), kW2], (.7, .05, .7), [(.728, 2.25, .862), (.738, 2.44, .871), (.745, 2.60, .869), (.75, 2.76, .854), (.75, 2.93, .826), (.90, 2.45, .815), (.90, 2.65, .838), (.90, 2.85, .800), (.965, 2.45, .745), (.965, 2.75, .772), (.945, 2.15, .60), (.93, 2.05, .72), (.950, 2.05, .45), (.66, 1.95, .905), (.64, 2.15, .915), (.80, 3.10, .782)])
def samping(): kulit('Bodi_Atap', [ATP], 'Cat', **KW); kulit('Bodi_Samping', [QUA, REC], 'Cat', **KW, rata=[(np.vstack([reU, reD]), .10, 1.), (np.array([siT, siA]), .12, .8), (None, 0, .5)])
DEK = alir([bk3, dekC, lip1, R(sq)], (0, 0, 1), [(.3, 3.20, .795)], genap=True)
def ekor(): kulit('Ekor', [DEK], 'Cat', **KW)
POD = alir([sm, vb, vbB, R(arR2)], (1, .15, 0), [(1.000, 3.09, .55), (1.004, 3.09, .40)])
def pod(): kulit('Spatbor_Belakang_Bawah', [POD], 'Cat', **KW)
BBL = alir([tfB, tfS, lip4, vbi, R(bbB), R(bmC)], (0, 1, .05), [(.22, 3.398, .405), (.22, 3.407, .353), (.30, 3.424, .455), (.55, 3.392, .475), (.75, 3.300, .48)], genap=True)
def bumperb(): kulit('Bumper_Belakang', [BBL], 'Cat', **KW)
_d = np.array([0, -.022, 0]); FAS = alir([lip1+_d+[0, 0, -.008], lip2[1:-1]*0+lip2[1:-1]+_d+[0, 0, -.008], R(tfS)+_d, R(tfB)+_d, lurus(TLC+_d, LC+_d+[0, 0, -.008], 20)] and [geser(np.vstack([lip1, lip2[1:]])+_d+[0, 0, -.008], None, TS+_d+[0, 0, -.004]), geser(R(tfS)+_d, TS+_d+[0, 0, -.004]), R(tfB)+_d, lurus(TLC+_d, LC+_d+[0, 0, -.008], 20)], (0, 1, 0), [(.30, 3.375, .70), (.30, 3.375, .56)], genap=True)
_m = FAS['M'].X(FAS['M'].ke(rapat(msh, .012, False))); _m[-1] = _m[0]; msL = _m; FAS['lubang'] = [[_m[:len(_m)//2+1], _m[len(_m)//2:]]]
def fasia(): kulit('Panel_Belakang', [FAS], 'Karbon', **KW, uv=18.)
KACAD = muka([wsb, wsS, R(wst), R(lewat(WC, (0, .20, .853), (0, .50, .968), WTC, n=40))], (0, -.55, .83), genap=True)
KSP = muka([kW1, kW2, R(kTo)], (1, 0, .5), [(.70, 1.2, .90)])
def kaca():
    kulit('Kaca_Depan', [KACAD], 'Kaca_Depan', **{**KW, 'h': .04}); kulit('Kaca_Samping', [KSP], 'Kaca', **{**KW, 'h': .035})
