"""Panel bodi: hidung, kap depan, spatbor, bumper, pintu, atap, bahu dan samping belakang, kap mesin."""
from .bentuk import *
from .kulit import kulit
from .dasar import mulus, jarak_garis
import os, math
KW = dict(h=float(os.environ.get('HURACAN_H', '.022')), r=.0022, celah=.0018, sisip=.012); WF = 2560/1500
from .alat import bulat as _bl
def tutup(M, L, r=.008, k=4):
    """Titik -> dua lengkung tertutup di medan M, sudut dibulatkan."""
    q = [tuple(p) for p in M.ke(np.asarray(L, float))]; q = _bl(q, r, k) if r else q; Q = M.X(np.array(q)); Q = np.vstack([Q, Q[:1]]); n = len(Q)//2; return [Q[:n+1], Q[n:]]
# ---- kap depan dan lubangnya (tepi dibaca di foto B1, koordinat lembar 1500)
KAP = alir([hdF, hdS, R(wsb), lewat(wM, (0, -.420, .682), (0, -.640, .592), (0, -.800, .521), E0, n=30)], (0, -.4, 1), [(.123, -.627, .597), (.332, -.599, .607), (.375, -.779, .524), (.447, -.217, .728), (.25, -.45, .672)], genap=True)
LK = tembus(KAP['M'], 'B1', np.array([(697, 506), (733, 440), (773, 385), (792, 377), (938, 383), (957, 396), (949, 422), (880, 476), (806, 513)])*WF); SL = tembus(KAP['M'], 'B1', np.array([(869, 524), (937, 546), (848, 640)])*WF)
print('lubang kap', LK.round(3).tolist(), 'celah', SL.round(3).tolist()); lbK, lbS = tutup(KAP['M'], LK, .012), tutup(KAP['M'], SL, .004); KAP['lubang'] = [lbK, lbS]
SPA = alir([hdS, lurus(wB, qF, 8), fdR, lurus(F1, A1, 14), R(arF1), R(fdS), R(hlU), lurus(lA, hC, 4)], (.5, -.15, .83), [(.852, -.182, .705), (.814, .160, .772), (.90, .05, .735), (.93, .25, .706), (.88, -.25, .693)])
LV = tembus(SPA['M'], 'B1', np.array([(1187, 358), (1246, 374), (1210, 437), (1128, 431)])*WF); print('kisi spatbor', LV.round(3).tolist()); lbV = tutup(SPA['M'], LV, .010); SPA['lubang'] = [lbV]
SPB = muka([lurus(A1, F1, 14), blR, lurus(P1, P0, 6), R(arF2)], (1, 0, .05))
def kap(): kulit('Kap_Depan', [KAP], 'Cat', **KW)
def spatbor(): kulit('Spatbor_Depan', [SPA, SPB, PIL], 'Cat', **KW)
NOS = alir([nsB, nsS, lurus(lA, hC, 4), R(hdF), R(hid)], (0, -.55, .8), [(.388, -.880, .467), (.16, -.945, .441)], genap=True)
MUK = alir([nsS, lurus(lA, lB, 8), hlL, fdS, R(arFm), R(bmC)], (.6, -.75, .3), [(.74, -.745, .47), (.90, -.52, .53)])
BWH = alir([bmC, R(arF0), R(bbB), R(stB)], (.6, -.8, 0), [(.80, -.755, .24), (.93, -.58, .24)])
def bumper(): kulit('Bumper_Depan', [NOS, MUK, BWH], 'Cat', **KW)
PIN = alir([lewat(Dt, (.809, .45, .732), (.808, .575, .721), n=10), kTb1[titik(kTb1, (.808, .575, .721)):], dR1, dR2, dR3, R(dB), R(dF)], (1, 0, .05), [(.837, 1.686, .553), (.834, 1.645, .468), (.831, 1.594, .383), (.837, 1.741, .642), (.868, .80, .56), (.866, 1.15, .56), (.850, 1.0, .35)])
PIL = muka([lurus(qF, qF+[0, .001, 0], 3), kTb1[:titik(kTb1, (.808, .575, .721))+1], R(lewat(Dt, (.809, .45, .732), (.808, .575, .721), n=10)), R(fdR[:titik(fdR, Dt)+1])], (1, 0, .4))
def pintu(): kulit('Pintu_Kulit', [PIN], 'Cat', **KW)
_U = alir([kTo[len(kTo)//3:], rfR, atp, ecS, crs], (.45, .05, .9), [(.67, 2.071, .812)]+[tuple(p) for p in G['rfE'][len(G['rfE'])//3:-2:4]])['M']; _k = _U.ke(lurus(RC, TT, 14)); _s = np.sin(np.linspace(0, math.pi, len(_k)))[:, None]**.5
rcA = lurus(RC, TT, 14)*(1-_s)+_U.X(_k)*_s; print('batas atap-pilar', (rcA-lurus(RC, TT, 14)).round(4)[len(_k)//2].tolist())          # garis batas atap - pilar jatuh di bidang yang mengalir, bukan ditebak
ATP = alir([wst, R(wsS), lurus(wB, qF, 8), kTo[:titik(kTo, TT)+1], R(rcA), R(rfR), R(atp)], (0, 0, 1), [tuple(p) for p in G['rfE'][2:-2:4]]+[(.18, 1.08, 1.115), (.18, 1.32, 1.115), (.18, 1.56, 1.106), (.36, .84, 1.086), (.36, 1.08, 1.102), (.36, 1.32, 1.106), (.36, 1.56, 1.092), (.18, .84, 1.103)], genap=True, h=.06)
_bh = [(.680+.6*.084*math.cos(t)-.8*.043*math.sin(t), 2.074+.8*.084*math.cos(t)+.6*.043*math.sin(t), .812) for t in np.linspace(0, math.tau, 32, endpoint=False)]      # lubang oval bahu, rata dengan bodi (foto D1, E1, C2)
QUA = alir([R(kTb2), dR1, crs, R(lip[titik(lip, ecS[-1]):]), R(ecS), rcA, kTo[titik(kTo, TT):]], (.6, .12, .75), [(.67, 2.071, .812)])
PLT = muka([R(fsL), rEd, rBt, R(arRb)], (1, 0, 0))
SMP = alir([crs, tlE, opR, fsL, R(arRa), rSl, lurus(M7, M4, 10), lurus(M4, M1, 12), lurus(M1, M2, 6), lurus(M2, D5, 8), R(dR2)], (.8, .1, .58), [(.820, 1.841, .618), (.915, 2.063, .314), (.90, 2.45, .752), (.905, 2.7, .752), (.885, 2.95, .735)])
RMP = muka([lurus(D5, M2, 8), lurus(M2, M3, 12), lurus(M3, M5, 12), lurus(M5, D4, 4), R(dR3)], (1, 0, .1))
lbB = tutup(QUA['M'], _bh, 0); QUA['lubang'] = [lbB]
def samping(): kulit('Bodi_Samping', [ATP, QUA, SMP, RMP, PLT], 'Cat', **KW)
KMS = alir([rfR, ecS, R(lip[:titik(lip, ecS[-1])+1]), R(dkC)], (0, 0, 1), [(.32, 3.243, .834), (.45, 3.23, .826), (.15, 3.26, .838), (.474, 2.071, 1.015), (.287, 3.022, .848), (.255, 2.139, 1.010), (.424, 2.191, .985)], genap=True)
def mesin(): kulit('Kap_Mesin', [KMS], 'Cat', **KW)
KACAD = muka([wsb, wsS, R(wst), R(lewat(wM, (0, .160, .925), wTC, n=40))], (0, -.6, .8), genap=True)
KSP = muka([kTb1, kTb2, R(kTo)], (1, 0, .4), [(.735, 1.0, .88), (.700, 1.4, .92)])
# ---- buritan: bidang cat bumper, rangka trapesium, bidang serat karbon di sekitar lampu
f1, f2, f3, f4 = P(.371, 3.318, .634), P(.751, 3.127, .257), P(.341, 3.366, .622), P(.598, 3.255, .286); o1, o2, o3, o4 = P(.433, 3.297, .651), P(.612, 3.222, .568), P(.739, 3.102, .558), P(.806, 3.094, .643)
v0, v1, v2, v3 = P(.900, 3.097, .663), P(.884, 3.170, .582), P(.870, 3.162, .391), P(.872, 3.157, .275); p1, p2 = P(.655, 3.175, .352), P(.836, 3.110, .350)
BMP = muka([lurus(f1, o1, 5), lurus(o1, o2, 12), lurus(o2, o3, 10), lurus(o3, o4, 6), lurus(o4, v0-[.012, 0, 0], 6), lurus(v0-[.012, 0, 0], v1-[.012, 0, 0], 6), lurus(v1-[.012, 0, 0], p2, 12), lurus(p2, p1, 10), lurus(p1, f1, 18)], (.35, 1, 0), halus=2e-5)
_bs = lambda s0, e, z0: np.array([(x, s0+(e[1]-s0)*(x/e[0])**2, z0+(e[2]-z0)*(x/e[0])**2) for x in np.linspace(0, e[0], 14)])          # palang atas melengkung halus, mendatar di garis tengah
RGK = muka([_bs(3.368, f1, .652), lurus(f1, f2, 24), lurus(f2, f4, 8), lurus(f4, f3, 24), _bs(3.400, f3, .637)[::-1], lurus(P(0, 3.400, .637), P(0, 3.368, .652), 3)], (0, 1, .2), genap=True, halus=2e-5)
def buritan(): kulit('Bumper_Belakang', [BMP], 'Cat', **KW); kulit('Rangka_Belakang', [RGK], 'Cat_Putih', **{**KW, 'h': .03})
def kaca(): kulit('Kaca_Depan', [KACAD], 'Kaca_Depan', **{**KW, 'h': .04}); kulit('Kaca_Samping', [KSP], 'Kaca', **{**KW, 'h': .035})
