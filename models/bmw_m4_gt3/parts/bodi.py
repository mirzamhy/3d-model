"""Panel bodi: kap, spatbor, bumper, pintu, samping, atap, bagasi."""
from .bentuk import *
from .kulit import kulit
from .dasar import mulus, jarak_garis
import os
KW = dict(h=float(os.environ.get('M4_H', '.022')), r=.0022, celah=.0018, sisip=.012)
# bukaan kap
oT, oI, oM, oO = P(.340, .256, .889), P(.207, -.428, .796), P(.610, -.345, .772), P(.668, -.222, .790)
lbK = [lewat(oT, (.290, .03, .868), (.245, -.20, .836), oI), lewat(oI, (.300, -.420, .787), (.45, -.400, .779), oM, n=30), lewat(oM, (.655, -.29, .778), oO, n=8), lewat(oO, (.590, -.05, .828), (.47, .10, .861), oT)]
v1L, v1R, v1A, v2L, v2R, v2A = P(.075, .395, .908), P(0, .395, .911), P(0, .076, .885), P(.052, -.065, .867), P(0, -.065, .870), P(0, -.230, .843)
def _dome(q, y):
    x, b = np.abs(q[:, 0]), -q[:, 1]              # sumbu b medan kira-kira -s
    return y
tgK = [lurus(WC, v1R, 6), lurus(v1R, v1L, 6), lurus(v1L, v1A), lurus(v1A, v2R, 10), lurus(v2R, v2L, 6), lurus(v2L, v2A), lewat(v2A, (0, -.42, .800), (0, -.60, .742), KC0, n=30)]
KAP = alir([hfF, hl2, hfC, R(wsb)]+tgK, (0, -.2, 1), [(.30, .30, .905), (.55, .45, .885), (.62, .10, .845), (.45, -.52, .733), (.479, -.636, .672), (.12, -.42, .801), (.15, -.60, .745)], genap=True, lubang=[lbK])
SPA = alir([hfC, lurus(W1, Dt, 8), fTR1, lurus(F1, A1, 12), R(arF1), lewat(A0, (.997, -.335, .655), N3, n=8), R(hl3)], (.55, -.05, .83), [(.990, -.178, .748), (.775, -.258, .755), (.816, .285, .817), (.93, .10, .772), (.95, .35, .745), (.90, -.10, .782), (.88, .52, .762)])
SPB = muka([lurus(A1, F1, 12), fTR2, lewat(P1, (1.009, .58, .215), P0, n=14), plF], (1, 0, 0))
def kap(): kulit('Kap_Mesin', [KAP], 'Cat', **KW)
def spatbor(): kulit('Spatbor_Depan', [SPA, SPB], 'Cat', **KW)
BAR = muka([lurus(C1, K5, 6), kI, lurus(K4, C2, 5), R(bar)], (0, -1, 0), genap=True)
FBU = [(1056.3, 1287.3), (1063.1, 1270.5), (1089.5, 1241.2), (1114.8, 1236.7), (1300.4, 1233.3), (1328.6, 1240.1), (1345.4, 1257), (1353.9, 1308.7), (1363.4, 1404.3), (1356.7, 1414.5), (1325.7, 1421.2), (1315.1, 1410), (1297.6, 1365), (1279.1, 1343.6), (1244.2, 1332.3), (1075.4, 1304.2)]     # tepi lampu bawah di foto B7
FBT = [P(.618, -.752, .413), P(.655, -.725, .468), P(.75, -.690, .483), P(.882, -.612, .490), P(.925, -.560, .478), P(.935, -.535, .40), P(.905, -.570, .27), P(.865, -.619, .268), P(.850, -.640, .33), P(.825, -.660, .375), P(.77, -.690, .392)]
MKA = alir([lurus(K1, N0, 10), hlB, R(lewat(A0, (.997, -.335, .655), N3, n=8)), R(arF0), R(bbE), R(liF), R(itk), R(kO1)], (.55, -.83, .1), [(.391, -.809, .444), (.473, -.787, .450), (.510, -.774, .400), (.618, -.752, .413), (.882, -.607, .470), (.865, -.619, .268), (.987, -.44, .42), (.965, -.47, .30), (.64, -.722, .25)])
from .alat import bulat as _bl
FBT = tembus(MKA['M'], 'B7', FBU); print('lampu bawah', np.round(FBT[[1, 5, 8, 12]], 3).tolist()); _lp = MKA['M'].X(np.array(_bl([tuple(q) for q in MKA['M'].ke(FBT)], .010, 4))); _lp = np.vstack([_lp, _lp[:1]]); MKA['lubang'] = [[_lp[:len(_lp)//2+1], _lp[len(_lp)//2:]]]
_n0, _k1 = MKA['k'][0][-1], MKA['k'][0][0]; hl1 = geser(hl1, _n0); kT = geser(kT, _k1)
CAP = alir([hfF, R(hl1), R(MKA['k'][0]), kT, lurus(K5, C1, 6), emb], (0, -.5, .86), genap=True)
def bumper(): kulit('Bumper_Depan', [CAP, BAR, MKA], 'Cat', **KW)
PIN = alir([kW1, dR1, dR2, dB, R(dF)], (1, 0, .05), [(.893, 1.30, .72), (.912, 1.30, .56), (.905, 1.35, .40), (.866, 1.40, .25)])
def pintu(): kulit('Pintu_Kulit', [PIN], 'Cat', **KW)
ATP = alir([wst, R(wsS), lurus(W1, Dt, 8), kTo, lurus(T, R1, 10), R(rwS1), R(rwt), R(atp)], (0, 0, 1), [(.35, 1.55, 1.275), (.35, 2.0, 1.284), (.35, 2.4, 1.248), (.52, 1.8, 1.252), (.52, 2.2, 1.240)], genap=True)
QUA = alir([lurus(R1, T, 10), R(kW2), dR1, hSh, R(tU2), R(trS2), R(trS1), R(rwS2)], (.6, .1, .8), [(.69, 3.40, .88), (.75, 3.38, .851), (.809, 3.36, .827), (.737, 3.2, .872), (.80, 3.2, .842), (.86, 3.2, .816), (.92, 3.15, .800), (.83, 2.6, .86), (.90, 2.7, .822)])
SMP = alir([hSh, R(tD3), lurus(L2, V1, 8), lurus(V1, V2, 6), rvO, rfB, R(arR), R(hBk), hFr, hIn, hUp], (.95, .3, .05), [(.965, 3.30, .68), (.94, 3.45, .60), (.93, 3.52, .45), (.985, 2.52, .62)])
RMP = alir([dR2, lurus(D4, H2, 6), hFr, lurus(H3, I2, 5), lewat(I2, (.878, 2.303, .53), I1, n=20), lurus(I1, H1, 8), hUp], (1, 0, .05))
def samping(): kulit('Bodi_Samping', [ATP, QUA, SMP, RMP], 'Cat', **KW)
DEK = alir([rwb, trS1, R(lip), R(dekC)], (0, 0, 1), genap=True)
MBG = alir([lip, trS2, R(tU1), tD1, trL, R(emrC)], (0, 1, 0), [(.3, 3.905, .905), (.3, 3.885, .66), (.45, 3.86, .64)], genap=True)
def bagasi(): kulit('Tutup_Bagasi', [DEK, MBG], 'Cat', **KW)
BBL = alir([R(trL), tD2, lurus(L2, V1, 8), rvI, R(rbB), R(bmC)], (.2, 1, 0), [(.3, 3.955, .53), (.3, 3.988, .475), (.55, 3.905, .53), (.68, 3.838, .577)], genap=True)
def bumperb(): kulit('Bumper_Belakang', [BBL], 'Cat', **KW)
KACAD = muka([wsb, wsS, R(wst), R(lewat(WC, (0, .90, 1.125), WTC, n=40))], (0, -.6, .8), genap=True)
KACAB = muka([rwt, rwS1, rwS2, R(rwb), R(lewat(RTC, (0, 3.10, 1.125), RWC, n=30))], (0, .3, 1), genap=True)
KSP = muka([kW1, kW2, R(kTo)], (1, 0, .4), [(.745, 1.9, 1.03), (.69, 1.9, 1.14)])
def kaca():
    kulit('Kaca_Depan', [KACAD], 'Kaca_Depan', **{**KW, 'h': .04}); kulit('Kaca_Belakang', [KACAB], 'Kaca', **{**KW, 'h': .04})
    kulit('Kaca_Samping', [KSP], 'Kaca', **{**KW, 'h': .035})
