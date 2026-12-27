"""Bentuk bodi Avanza: medan permukaan dan garis kontur, semua dari titik ukur foto (piksel e05 ditembakkan ke medan)."""
import numpy as np
from .dasar import *
P = lambda *a: np.array(a, float)
J_ = {n: lem(n) for n in ('pintuA', 'pintuB', 'pintuC', 'semB', 'semD', 'kap')}
def ke(M, uv, k='e05', n=12, x0=.8):
    """Titik foto -> titik di medan samping M (x,s,z)."""
    uv = r(uv) if isinstance(uv, str) else np.atleast_2d(uv); x = np.full(len(uv), x0)
    for _ in range(n): P = di(k, uv, x=x); x = M.f(P[:, 1:])
    return di(k, uv, x=x)
X5 = lambda s, x: di('e05', r(s), x=x)
# ---------------------------------------------------------------- garis bahu (lipatan) dan sabuk jendela
SABUK = np.array([(.761, .300, 1.063), (.773, .43, 1.071), (.771, .70, 1.082), (.769, 1.05, 1.097), (.766, 1.534, 1.116), (.760, 2.0, 1.134), (.751, 2.45, 1.148), (.747, 2.586, 1.151), (.737, 2.86, 1.158), (.722, 3.03, 1.175), (.700, 3.19, 1.194), (.661, 3.404, 1.206)])
_b = X5('154,441.5 190,439 250,435.5 298,434 347.5,429.8 400,426.5 460,423 535,419.6 625,416.2 700,413 820,409 910,404 970,400.4 1072,396.5', [.790, .806, .816, .822, .828, .829, .830, .830, .830, .826, .813, .802, .790, .763])
def _mulusp(P, d=5, n=60):
    P = np.array(P); s_ = np.linspace(P[0, 1], P[-1, 1], n); c = P[:, 1].mean(); return np.c_[np.polyval(np.polyfit(P[:, 1]-c, P[:, 0], d), s_-c), s_, np.polyval(np.polyfit(P[:, 1]-c, P[:, 2], d), s_-c)]
BAHU = _mulusp(_b)
class Lewat(Medan):
    """Medan samping yang digeser supaya persis melewati lengkung C (s -> x,z)."""
    def __init__(m, M, C): m.M, m.C, m.tambah = M, C, []; m.j, m.a, m.b, m.c, m.t = M.j, M.a, M.b, M.c, M.t
    def dasar(m, q):
        C = m.C; s_ = np.clip(q[:, 0], C[0, 1], C[-1, 1]); z = np.interp(s_, C[:, 1], C[:, 2]); return m.M.f(q)+np.interp(s_, C[:, 1], C[:, 0])-m.M.f(np.c_[s_, z])
KAP = J_['kap']; KAP = KAP[KAP[:, 1] < -.02]
_ats = P((.790, -.409, .858), (.761, .300, 1.063), (.741, .405, 1.165), (.677, .357, 1.224), (.731, .071, 1.079))
def _bw(N, z): Q = J_[N]; return Q[Q[:, 2] < z][::3]
ARD = X5('143.5,575 151,548 166,525.5 190,509 214,501 238,499 262,501 286,509 307,525.5 322,548 332.5,575 338.5,605', .852); ARB = X5('848.5,597.5 851.5,566 862,539 880,516.5 904,501.5 928,496 950,495 976,498 1000,507.5 1021,525.5 1036,548 1043.5,575', .855)
ARD, ARB = (_mulusp(A, 7, 160) if 0 else halusi(A, 160) for A in (ARD, ARB))
BAWAH = X5('364,600 460,598.8 550,597 637,595.6 700,594.3 790,591.5 814,590.6', .822)
_low = np.vstack([_bw('pintuA', .985), _bw('pintuB', 1.0), _bw('pintuC', .99)[1:], _bw('semB', .99), _bw('semD', .84), BAHU[2:], BAWAH, ARD[::12]*[0, 1, 1]+[.853, 0, 0], ARB[::12]*[0, 1, 1]+[.857, 0, 0], [*[(.807, -.552, .762), (.811, -.543, .70), (.815, -.536, .60), (.814, -.536, .50), (.811, -.546, .435), (.813, -.525, .34), (.806, -.505, .246), (.822, -.383, .242), (.801, -.475, .815)]*3, (.846, .95, .60), (.846, 2.05, .62), (.829, 2.05, .40), (.829, .95, .40), (.842, .95, .82), (.848, 2.05, .84), (.852, 2.95, .80), (.846, .16, .82), (.838, -.12, .85), (.824, -.33, .84)]])
HB, HA = 4e-2, 6e-3
MB0 = Medan('S', _low, halus=HB); MB = Lewat(MB0, BAHU)                          # sisi di bawah bahu
_up = np.vstack([SABUK, BAHU[1:], KAP[::4], _ats[1:], [(.8015, 1.0, 1.078), (.8, 1.8, 1.10), (.783, 2.6, 1.12)]])
MA0 = Medan('S', _up, halus=HA); MA = Lewat(MA0, BAHU)                           # rak di atas bahu
def _lengkung(q, y):
    """Bibir spatbor: pita 45 mm mengitari lubang roda, naik 7 mm."""
    for A, m in ((ARD, .0070), (ARB, .0080)): d = jarak_garis(q, A[:, 1:])[0]; y = y+m*(1-mulus((d-.040)/.022))
    return y
def _tekuk(q, y): return y-.012*mulus((.40-q[:, 1])/.09)*((q[:, 0] > .3) & (q[:, 0] < 2.6))
# lipatan kedua: tegak dari bahu ke garis B (cekung), lalu melebar ke garis C yang mengikuti gembung spatbor
def _zs(uv, x=.836): P_ = X5(uv, x)[:, 1:]; t = np.linspace(P_[0, 0], P_[-1, 0], 160); z = np.interp(t, P_[:, 0], P_[:, 1]); k = np.ones(13)/13; return t, np.convolve(np.r_[[z[0]]*6, z, [z[-1]]*6], k, 'valid')
LB = _zs('100,465 132,459.5 165,455 200,452 230,449.5 260,448.3 285,448.8 305,450.3 330,455 350,457.3 370,457.6 400,457 500,451 620,444 720,441 800,438 820,435.8 840,431.8 870,426 900,421 960,414 1040,407 1080,404.5 1110,402')
LC = _zs('100,490 125,485 140,481 170,474 200,469.5 230,467.3 260,467 285,468 300,470 315,473.5 330,477 350,479.6 370,480 400,478.6 500,473 620,465 720,461 800,457.5 830,457.5 855,457.8 880,455 900,451 925,447.8 950,446.5 975,446.8 1000,447 1060,440.5 1110,435')
def _lekuk(q, y):
    s_, z = q[:, 0], q[:, 1]; za, xa = np.interp(s_, BAHU[:, 1], BAHU[:, 2]), np.interp(s_, BAHU[:, 1], BAHU[:, 0]); zb, zc = np.interp(s_, *LB), np.interp(s_, *LC); zb = np.minimum(zb, za-.02); zc = np.minimum(zc, zb-.03)
    xc = Medan.dasar(MB0, np.c_[s_, zc])+xa-Medan.dasar(MB0, np.c_[s_, za]); d = .0035; xb = xa-d; v = np.clip((zb-z)/(zb-zc), 0, 1); g = np.where(z > zb, xb+d*(z-zb)/(za-zb), xb+(xc-xb)*(1-(1-v)**1.7))
    w = mulus((s_+.42)/.06)*mulus((3.36-s_)/.14); return np.where(z > zc, y+(g-y)*w, y)
MB.tambah = [_lekuk]
SISI = Gabung(MA, MB, k=.0045, tambah=[_lengkung, _tekuk])
# ---------------------------------------------------------------- rumah kaca (jendela)
TIAN = P((.681, .747, 1.412), (.700, .642, 1.355), (.723, .547, 1.283), (.743, .483, 1.223), (.741, .405, 1.165), (.645, .90, 1.487), (.630, 1.10, 1.536), (.618, 1.57, 1.545), (.613, 2.0, 1.542), (.614, 2.3, 1.525), (.620, 2.60, 1.491), (.634, 2.80, 1.437), (.650, 2.95, 1.375), (.672, 3.182, 1.262), (.648, 3.353, 1.262))
_teng = [( .5*(a[0]+b[0])+.006, .5*(a[1]+b[1]), .5*(a[2]+b[2])) for a, b in (((.766, 1.10, 1.10), (.630, 1.10, 1.536)), ((.766, 1.57, 1.117), (.618, 1.57, 1.545)), ((.756, 2.2, 1.14), (.614, 2.2, 1.53)))]
KACA = Medan('S', np.vstack([SABUK, TIAN, _teng]), halus=3e-6)
# ---------------------------------------------------------------- profil tengah, atap, kaca depan, kap
TENGAH = X5('68.5,447.5 100,431 130,420.5 160,413 190,407 220,402.5 256,399.5 289,390.5 310,380 340,357.5 370,339.5 400,323 430,306.5 460,293 490,281.6 520,274 550,270.5 595,267 640,264 700,261.5 760,260.3 820,260.3 880,261 934,260.6 982,263.6 1024,267.5 1075,275', 0.)
WT = UKUR['WT']; KR = UKUR['KR']; PS1 = UKUR['PS1']; PS2 = UKUR['PS2']; SA = UKUR['SA']
z0 = lambda s: np.interp(s, TENGAH[:, 1], TENGAH[:, 2])
REL = P(WT, (.600, 1.00, 1.538), (.602, 1.20, 1.562), (.600, 1.45, 1.576), (.596, 1.80, 1.582), (.590, 2.15, 1.581), (.582, 2.50, 1.573), (.570, 2.80, 1.563), (.552, 3.02, 1.558), (.503, 3.27, 1.549))   # parit atap
_at = [(x, s, z0(s)-(x/.6)**2.3*(z0(s)-np.interp(s, REL[:, 1], REL[:, 2])) if s > 1 else 0) for s in (1.03, 1.2, 1.45, 1.8, 2.15, 2.5, 2.8, 3.05, 3.27) for x in (0, .15, .30, .42, .52)]
ATAP = Medan('T', np.vstack([_at, REL, [(0, .93, z0(.93)), (.3, .92, 1.559), (.5, .885, 1.533)]]), halus=2e-6)
KCB = P((0, .020, 1.092), (.15, .012, 1.092), (.30, .0, 1.091), (.45, -.012, 1.089), (.58, .018, 1.089), (.68, .045, 1.082), (.731, .071, 1.079))     # tepi belakang kap / cowl
_kd = [(0, s, z0(s)) for s in (.10, .19, .315, .44, .565, .69, .815, .90)]+[(.3, .10, 1.128), (.3, .315, 1.258), (.3, .565, 1.396), (.3, .81, 1.514), (.30, .888, 1.545)]+[tuple(p) for p in np.linspace((.708, .185, 1.128), WT, 7)]+[(.52, .858, 1.522), (.56, .13, 1.122)]
KACAD = Medan('T', _kd, halus=2e-6)
# kap: bidang tengah + bidang sayap bertemu di lipatan
LIPK = P((.660, -.02, 1.088), (.622, -.17, 1.062), (.575, -.36, 1.025), (.528, -.54, .981), (.470, -.700, .926))
HKF = P((0, -.774, .916), (.11, -.776, .916), (.22, -.772, .916), (.33, -.752, .916), (.42, -.722, .917), (.464, -.708, .918))   # tepi depan kap di atas pita hitam
HKS = P((.464, -.708, .918), (.55, -.652, .932), (.63, -.575, .945), (.70, -.484, .956), (.745, -.415, .962))                        # di atas lampu
_kt = [(0, s, z0(s)) for s in (-.68, -.56, -.434, -.31, -.185, -.06)]+[(.3, s, z0(s)-.008) for s in (-.62, -.434, -.31, -.185, -.06)]
KAPT = Medan('T', np.vstack([_kt, HKF[:-1], LIPK, KCB[:5]]), halus=2e-6)
KAPS = Medan('T', np.vstack([LIPK, HKS[1:], KAP[::4], KCB[5:], [(.70, -.25, 1.028), (.685, -.42, .985)]]), halus=2e-6)
KAPM = Gabung(KAPT, KAPS, k=.004)

if __name__ != '__main__':
    e = MB0.f(_low[:, 1:])-_low[:, 0]; g = MA0.f(_up[:, 1:])-_up[:, 0]; print('sisa medan bawah mm', round(1000*np.sqrt((e**2).mean()), 1), round(1000*np.abs(e).max(), 1), 'atas', round(1000*np.sqrt((g**2).mean()), 1), round(1000*np.abs(g).max(), 1), _up[np.abs(g).argmax()])
