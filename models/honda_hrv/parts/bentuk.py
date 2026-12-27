"""Bentuk bodi Honda HR-V RS e:HEV: medan permukaan dan garis kontur dari garis 3D terukur (data/garis.json) dan titik sudut."""
import json, numpy as np
from .dasar import *
from .dasar import _dalam
from .kulit import Miring, Halus, Rata, bingkai, kulit, bagi, garis3, jatuh, gab
P = lambda *a: np.array(a, float)
import os
from pathlib import Path
LAM = float(os.environ.get('LAM', 1.))
def Licin(n, P, d=4, halus=4e-4, genap=False, atas=(0, 0, 1), redam=0, lam=1., tahan=.0015): return Halus(n, P, halus, atas, genap, lam=lam*LAM, tahan=tahan)
U_ = UKUR
KIRI = dict(F0=False, F1=True, F2=True, F3=False, F4=True, F5=True, F6=True, F7=False, F8=False, F9=True, G1=True, G2=True)
def licin(Q, lam=3., n=60):
    """Lengkung 3D dihaluskan (Whittaker, turunan kedua) tanpa menggeser ujung."""
    Q = halusi(np.asarray(Q, float), n); D = np.diff(np.eye(n), 2, axis=0); W = np.eye(n); W[0, 0] = W[-1, -1] = 1e6; return np.linalg.solve(W+10**lam*D.T@D, W@Q)
def tengah(L):
    """Garis melintang simetris -> separuh kanan dari x = 0 keluar, tepat di x = 0."""
    L = np.array(L, float); a = L[L[:, 0] >= 0]; b = L[L[:, 0] <= 0]*[-1, 1, 1]; a, b = a[a[:, 0].argsort()], b[b[:, 0].argsort()]; return a, b
def separuh(nama, x1=9., lam=1., n=60):
    """Rata-rata separuh kiri dan kanan garis tertutup terhadap panjang busur."""
    L = K(nama); m = np.abs(L[:, 0]).argmin() if nama not in ('gri', 'bwh') else np.abs(L[:, 0]+(np.abs(L[:, 1]+L[:, 2]) > 9)).argmin(); H = []
    for q in (L[m:], (L[:m+1]*[-1, 1, 1])[::-1]):
        if q[-1, 0] < 0: q = q*[-1, 1, 1]
        c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; u = np.linspace(0, c[-1], 120); H.append(np.stack([np.interp(u, c, q[:, k]) for k in range(3)], 1))
    q = (H[0]+H[1])/2; q[0, 0] = 0; q = q[:np.argmax(q[:, 0] > x1)] if (q[:, 0] > x1).any() else q; return licin(q, lam, n)
def tembus(M, uv, k, t0=.80, t1=1.25, n=500, akhir=False, m=None, c=(0, 1.3, .9)):
    """Titik pertama sinar foto menembus medan M (dicari dengan melangkah, aman untuk sudut landai)."""
    uv = r(uv) if isinstance(uv, str) else np.atleast_2d(uv); o, d = sinar(k, uv); J_ = np.linalg.norm(o-np.array(c)); L = J_/np.linalg.norm(d, axis=1); t0, t1 = (1+m[0]/J_, 1+m[1]/J_) if m else (t0, t1); t = np.linspace(t0, t1, n); P_ = o+d[:, None]*(L[:, None]*t)[..., None]; P_[..., 0] = np.abs(P_[..., 0]); q = P_.reshape(-1, 3); q = q@M.R.T if hasattr(M, 'R') else q; g = (q[:, M.c]-M.f(np.c_[q[:, M.a], q[:, M.b]])).reshape(len(uv), n); O_ = []
    for i in range(len(uv)):
        j = np.where(g[i, :-1]*g[i, 1:] <= 0)[0]
        if not len(j): O_.append([np.nan]*3); continue
        j = j[-1 if akhir else 0]; w = g[i, j]/(g[i, j]-g[i, j+1]); O_.append(P_[i, j]*(1-w)+P_[i, j+1]*w)
    O_ = np.array(O_); O_[:, 0] = np.abs(O_[:, 0]); return O_
def ke(M, uv, k, n=16, x0=.82):
    """Titik foto -> titik di medan samping M (x,s,z)."""
    uv = r(uv) if isinstance(uv, str) else np.atleast_2d(uv); x = np.full(len(uv), x0)
    for _ in range(n): Q = di(k, uv, KIRI[k], x=x); x = .4*x+.6*M.X(M.ke(Q))[:, 0]
    return di(k, uv, KIRI[k], x=x)
def potong(L, a=None, b=None, k=1):
    """Potong garis pada koordinat k dari a ke b (titik ujung tepat)."""
    L = np.asarray(L, float); t = L[:, k]; L, t = (L, t) if t[-1] > t[0] else (L[::-1], t[::-1]); lo = t[0] if a is None else min(a, b if b is not None else t[-1]); hi = t[-1] if b is None else max(a if a is not None else t[0], b)
    u = np.r_[lo, t[(t > lo+1e-4) & (t < hi-1e-4)], hi]; o = np.stack([np.interp(u, t, L[:, j]) for j in range(3)], 1); return o if (a is None or b is None or b > a) else o[::-1]
def dekat(L, p): return int(np.linalg.norm(np.asarray(L)-np.asarray(p), axis=1).argmin())
# ---------------------------------------------------------------- garis terukur, dihaluskan
PINA, PINB, PINC = (licin(K(n), 1., 70) for n in ('pintuA', 'pintuB', 'pintuC')); BAWAH = licin(K('pbawah'), 3)
ARD, ARB = licin(K('arD'), .8, 90), licin(K('arB'), .8, 90); SEMD, SEMB = licin(K('smF'), 1.5, 24), licin(K('smt'), 1.5, 24)
def _ulang(nama, foto, Z, X):
    L = np.array(JEJAK[nama][foto]); x = np.full(len(L), .84)
    for _ in range(14): Q = di(foto, L, KIRI[foto], x=x); x = .5*x+.5*np.interp(Q[:, 2], Z, X)
    return di(foto, L, KIRI[foto], x=x)
_q = np.vstack([_ulang('smF', f, [.731, .752, .775, .797, .816], [.873, .862, .847, .827, .805]) for f in ('F1', 'F3')]); _q = _q[_q[:, 2].argsort()[::-1]]; _z = np.linspace(.808, .738, 9); SEMD = licin(np.vstack([U_['lpS'], [_q[np.abs(_q[:, 2]-z) < .006].mean(0) for z in _z], U_['spA']]), .8, 30)
KELW, KELT = licin(K('kelW'), 2., 90), licin(K('kelT'), 1.2, 110); KACAS = licin(K('kacaS'), 2, 40); KAP = licin(K('kap'), 1.2, 60)
SPS, BAGA = licin(K('spS'), 1.5, 40), licin(K('bagA'), .8, 40); PAR = licin(K('par'), 2, 70)
KAPF, NOS, ATAPD, TLA, KCB, BBA, KRM, KRB = separuh('kapF', .60), separuh('nos', .46, 1.5), separuh('atapD', .66, 2), separuh('tlA'), separuh('kcB', .70), separuh('bbA'), separuh('krm', .80, 1.5), separuh('krB')
# garis bawah jendela dan garis bawah pintu hampir sejajar arah pandang: setengah lebar dari titik sudut pilar, tinggi dari sinar beberapa foto
def _garis_s(nama, foto, sx, d=3, n=90, a=None, b=None):
    X = np.polyfit([p[0] for p in sx], [p[1] for p in sx], min(2, len(sx)-1)); Q = []
    for f in foto:
        L = np.array(JEJAK[nama][f]); x = np.full(len(L), .8)
        for _ in range(12): q = di(f, L, KIRI[f], x=x); x = np.polyval(X, q[:, 1])
        Q.append(q)
    Q = np.vstack(Q); s = np.linspace(sx[0][0] if a is None else a, sx[-1][0] if b is None else b, n); w = np.ones(len(Q))
    for _ in range(8): c = np.polyfit(Q[:, 1]-1.5, Q[:, 2], d, w=w); e = np.polyval(c, Q[:, 1]-1.5)-Q[:, 2]; w = 1/np.maximum(np.abs(e), .002)*.002
    print(nama, 'sebaran tinggi antar foto mm', round(float(np.median(np.abs(e)))*1000, 1)); return np.c_[np.polyval(X, s), s, np.polyval(c, s-1.5)]
_kw = _garis_s('kelW', ('F1', 'F2', 'F3', 'G1'), [(U_['pAt'][1], U_['pAt'][0]), (U_['pBt'][1], U_['pBt'][0]), (U_['pCt'][1], U_['pCt'][0])], 5); _e = KELW[KELW[:, 1] > 2.60]; KELW = licin(np.vstack([U_['pAt'], _kw[_kw[:, 1] > .57][::3], _e]), 1., 110)
BAWAH = _garis_s('pbawah', ('F1', 'F2', 'F3'), [(.49, .867), (1.525, .879), (2.13, .870)], 3, 60)
# ---------------------------------------------------------------- medan samping: satu bidang dari ambang sampai talang atap
def _seksi():
    """Badan pintu: di tiap ketinggian, ketiga celah pintu dihubungkan lengkung kuadrat."""
    o = []
    for z in np.arange(.43, 1.075, .035):
        q = [[np.interp(z, L[L[:, 2].argsort(), 2], L[L[:, 2].argsort(), k]) for k in (1, 0)] for L in (PINA, PINB, PINC) if L is not PINC or z > .84]
        c = np.polyfit([a[0] for a in q], [a[1] for a in q], len(q)-1); o += [(np.polyval(c, s), s, z) for s in (np.arange(.60, 2.5, .13) if len(q) == 3 else np.arange(.60, 2.02, .13)) if abs(s-q[1][0]) > .06]
    return np.array(o)
_wt, _hs = gab((PINA[::3], 4e-4), (PINB[::3], 4e-4), (PINC[::3], 4e-4), (_seksi(), 1.5e-3), (BAWAH[2:-2:4], 2e-3), (KELW[2:-1:4], 1e-3), (KELT[2:-2:4], 1e-3), (ARD[2:-3:4], 1e-3), (ARB[4:-3:4], 1e-3), (SEMD[1::4], 5e-4), (SEMB[1::4], 5e-4), (KAP[KAP[:, 1] > -.27][::4], 1e-3), (SPS[::6], 1e-3), (PAR[PAR[:, 1] > 1.12][::6], 3e-3), (P(U_['fdB'], U_['fdD'], U_['tlF'], U_['smB']), 2e-3), (KACAS[::4], 1e-3), (P(U_['hoK'], (.775, .262, 1.040), U_['hoC']), 1e-3))
_fd = np.array([((lambda a, b: (a[0]+b[0])/2+.012)(q, w), s, (q[2]+w[2])/2) for s in (-.25, -.15, -.05, .05, .15) for q in [KAP[np.abs(KAP[:, 1]-s).argmin()]] for w in [ARD[np.abs(ARD[:, 1]-s).argmin()]]]+[(.826, -.38, .858), (.848, -.40, .80)])
_wt, _hs = np.vstack([_wt, _fd, U_['lpT'], U_['lpS']]), np.r_[_hs, np.full(len(_fd), 4e-3), 1e-3, 1e-3]
SISI = Licin((1, 0, .30), _wt, d=6, halus=_hs, redam=1e-5)
def selisih(n, M, L):
    q = np.asarray(L)@M.R.T; e = (M.f(q[:, :2])-q[:, 2])*1000; print(n.ljust(10), 'maks %.1f rata %.1f |' % (np.abs(e).max(), np.abs(e).mean()), np.round(e[::max(1, len(e)//9)], 1))
def cek():
    for n, L in dict(PINA=PINA, PINB=PINB, PINC=PINC, BAWAH=BAWAH, KELW=KELW, KELT=KELT, ARD=ARD, ARB=ARB, SEMD=SEMD, SEMB=SEMB, KAP=KAP, SPS=SPS, PAR=PAR).items(): selisih(n, SISI, L)
    for s in (0, .2, .45, .8, 1.1, 1.35, 1.6, 1.9, 2.2, 2.45, 2.6, 2.8):
        o = []
        for z in (.40, .5, .6, .7, .8, .9, .95, 1., 1.05):
            x = .85
            for _ in range(20): x = SISI.X(SISI.ke([(x, s, z)]))[0, 0]*.5+x*.5
            o.append(x)
        print(s, np.round(o, 3))
# ---------------------------------------------------------------- hidung, kap mesin, kaca depan, atap
LPN = K('lpN'); LPN = licin(LPN[LPN[:, 0] > .41], .5, 24)
def _permukaan(uv, k, f, n=30000):
    o, d = sinar(k, np.atleast_2d(uv)); O = []
    for dd in d:
        t = np.linspace(.5, 9, n)/np.linalg.norm(dd); Q = o+dd*t[:, None]; g = Q[:, 1]-f(np.abs(Q[:, 0])); ok = (np.abs(Q[:, 0]) < 1) & (Q[:, 2] > 0) & (Q[:, 2] < 1.7); i = np.where((g[1:]*g[:-1] <= 0) & ok[1:])[0]; O.append(Q[i[0]] if len(i) else [np.nan]*3)
    return np.array(O)
_n = np.vstack([_permukaan(np.array(JEJAK['nos'][k])[::6], k, lambda x: -.885+.30*x*x) for k in ('F1', 'F3')]); _n = _n[~np.isnan(_n[:, 0])]; _n[:, 0] = np.abs(_n[:, 0]); _c = np.polyfit(_n[:, 0]**2, _n[:, 2], 1)
_x = np.linspace(0, .405, 40); NOS = np.c_[_x, -.885+.30*_x**2, np.polyval(_c, _x**2)]; TIP = LPN[-1].copy() if LPN[-1, 0] < LPN[0, 0] else LPN[0].copy(); NOS[-1] = TIP
_kt = P((0, -.755, .938), (0, -.72, .961), (0, -.63, 1.002), (0, -.43, 1.041), (0, -.23, 1.071), (0, -.03, 1.090))
KAPB = halusi(P((0, .045, 1.093), (.30, .048, 1.0925), (.55, .150, 1.088), (.68, .255, 1.084), U_['hoK']), 40)
_kd = np.vstack([_kt+[x, 0, 0]+np.c_[np.zeros(6), .32*x*x*np.array([1, 1, .9, .75, .6, .5]), np.full(6, -.045*x*x)] for x in (0, .15, .30)]); HOC = U_['hoC']; _sg = halusi(P(HOC, (.775, .262, 1.040), U_['hoK']), 12)
_kq, _kh = gab((KAP[::3], 6e-4), (KAPF[KAPF[:, 0] < .60][::4], 1e-3), (KAPB[::4], 2e-3), (_kd, 6e-3), (_sg[::3], 1e-3))
KAPM = Licin((0, -.25, 1), _kq, d=6, halus=_kh, genap=True, atas=(0, 1, 0), redam=1e-5)
MNOS = Licin((0, -.75, .65), np.vstack([KAPF[KAPF[:, 0] < .60][::3], LPN[::2], NOS[::4], [(x, -.846+.31*x*x, .888+.01*x*x) for x in (0, .15, .3)]]), d=4, halus=5e-4, genap=True)
_kc = P((0, .361, 1.200), (0, .558, 1.321), (0, .70, 1.398), (0, .200, 1.096), (.3, .22, 1.097))
KACAD = Licin((0, -.55, .83), np.vstack([KACAS[::4], ATAPD[::4], _kc]), d=4, halus=np.r_[np.full(len(KACAS[::4])+len(ATAPD[::4]), 5e-4), np.full(5, 4e-3)], genap=True)
_za = P((.90, 1.487), (.95, 1.502), (1.147, 1.541), (1.343, 1.557), (1.54, 1.560), (1.736, 1.557), (1.932, 1.553), (2.128, 1.545), (2.325, 1.532), (2.521, 1.517), (2.717, 1.494), (2.87, 1.472)); _pz = np.polyfit(_za[:, 0]-1.8, _za[:, 1], 5); z0 = lambda s: np.polyval(_pz, np.asarray(s, float)-1.8)
_ap = PAR[PAR[:, 1] > 1.0]
ATAP = Licin((0, 0, 1), np.vstack([_ap[::4], ATAPD[::4]+[0, 0, .002], [(x, s, z0(s)-(z0(s)-np.interp(s, _ap[_ap[:, 1].argsort(), 1], _ap[_ap[:, 1].argsort(), 2]))*(x/np.interp(s, _ap[_ap[:, 1].argsort(), 1], _ap[_ap[:, 1].argsort(), 0]))**2.3) for s in np.arange(1.05, 2.8, .15) for x in (0, .2, .38)]]), d=6, halus=1e-3, genap=True, atas=(0, 1, 0), redam=1e-5)
# ---------------------------------------------------------------- bumper depan
LPB = K('lpB'); _i = dekat(LPB, U_['lpS']); LPF = tembus(SISI, np.array(JEJAK['lpB']['F1'])[:22], 'F1', m=(-.35, .35), c=(-.82, -.37, .87)); LPF = LPF[~np.isnan(LPF[:, 0])]; LPF = licin(np.vstack([U_['lpT'], LPF[(LPF[:, 2] < U_['lpT'][2]-.012) & (LPF[:, 2] > U_['lpS'][2]+.006)], U_['lpS']]), .5, 24)
BWH0, GRI0 = separuh('bwh', 9., .3, 110), separuh('gri', 9., .3, 90)
_cer = lambda Q, j=1: (np.asarray(Q)*[-1, 1, 1])[::j]
_bl = SEMD[:, None]+np.array([[0, .02, 0], [0, .05, 0]]); _bl = SISI.X(SISI.ke(_bl.reshape(-1, 3)))
_bb, _gb = BWH0[(BWH0[:, 0] < .47) | (BWH0[:, 0] > .52)], GRI0[GRI0[:, 2] < .74]
# tiga bidang bumper bertemu di dua lipatan terukur (F1 x F3, sisa < 0.7 px): LC1 di bawah lampu, LC2 di atas lampu kabut
_lp = {k: np.array(v) for k, v in json.load(open(Path(__file__).parents[1]/'ukur'/'lipatan.json')).items()}; LC1 = _lp['LC1']; LC1 = LC1[(LC1[:, 0] > .515) & (LC1[:, 1] < -.490)]; LC1 = licin(np.vstack([(.494, -.837, .7640), LC1, U_['lpS']]), .02, 60)
LC2 = _lp['LC2']; LC2 = licin(LC2, .02, 40)
def smin(a, b, k): h = np.maximum(k-np.abs(a-b), 0)/k; return np.minimum(a, b)-h*h*k/4
_bl = SEMD[:, None]+np.array([[0, .02, 0], [0, .05, 0]]); _bl = SISI.X(SISI.ke(_bl.reshape(-1, 3)))
_lpk = _lp['LPB']; _lpk = _lpk[_lpk[:, 0] < .768]; _lpk = halusi(np.vstack([_lpk[::4], U_['lpS']])[::-1], 30)
_bL, _gS = BWH0[(BWH0[:, 0] > .805) & (BWH0[:, 1] > -.58)], GRI0[(GRI0[:, 2] < .74) & (GRI0[:, 0] > .43)]
_sil = np.array(_lp.get('SIL', np.zeros((0, 3)))).reshape(-1, 3)
_bd, _bh = gab((LC1[::2], 4e-4), (LC2[::2], 4e-4), (_cer(_gb[_gb[:, 0] < .30], 3), 2e-3), (_gb[_gb[:, 0] < .43][::3], 2e-3), (P(U_['chF']), 6e-3), *([(_sil, 5e-4)] if len(_sil) else []), (SEMD[::3], 3e-4), (_bl[::4], 3e-4), (ARD[ARD[:, 1] < -.30][::3], 1e-3), (_bL[::3], 1.5e-3), (_gS[::2], 1.5e-3), (P(*[(x*c, y, z) for z in (.60, .57, .54) for x, y in ((0, -.912), (.1, -.911), (.2, -.908), (.35, -.897)) for c in ((1, -1) if 0 < x < .3 else (1,))]), 1.5e-3))
MBD = Licin((.6, -.78, .06), _bd, halus=_bh, lam=float(os.environ.get('LB', .3)), tahan=.05)
_bw0 = BWH0[(BWH0[:, 0] < .47) | ((BWH0[:, 0] > .52) & (BWH0[:, 0] < .80))]; _gb0 = GRI0[(GRI0[:, 0] < .43) & (GRI0[:, 2] < .61)]
_at = np.vstack([_lpk, P((.476, -.775, .8085), (.468, -.800, .8085), (.456, -.841, .804)), LC1]); _pa = Halus((.6, -.78, .06), _at, halus=np.r_[np.full(30, 8e-4), np.full(3, 1.5e-3), np.full(60, 6e-4)], lam=.5, h=.10, tahan=.05)
_mc = lambda Q: Q[(Q[:, 0] > .01) & (Q[:, 0] < .30)]*[-1, 1, 1]; _bm, _gm = _mc(_bw0[::2]), _mc(_gb0[::2]); _bw0, _gb0 = np.vstack([_bw0[::2], _bm]), np.vstack([_gb0[::2], _gm]); _bw_ = np.vstack([_bw0, LC2, _gb0+[0, -.001, -.004]]); _pb = Halus((.6, -.78, .06), _bw_, halus=np.r_[np.full(len(_bw0), 1e-3), np.full(40, 1e-3), np.full(len(_gb0), 2e-3)], lam=float(os.environ.get('LP', .15)), h=.075, tahan=.05)
_zq = lambda q, y: q[:, 0]*MBD.R[0, 2]+q[:, 1]*MBD.R[1, 2]+y*MBD.R[2, 2]
def potong(A_, B_, L, lebar=.022):
    """Garis perpotongan sebenarnya dua medan di dekat L (dicari tegak lurus L), dilicinkan."""
    q = MBD.ke(L); b = np.linspace(-lebar, lebar, 89); O_ = []
    for a in q:
        g = A_(np.c_[np.full(89, a[0]), a[1]+b])-B_(np.c_[np.full(89, a[0]), a[1]+b]); j = np.where(g[:-1]*g[1:] <= 0)[0]
        if len(j): j = j[np.abs(b[j]).argmin()]; O_.append((a[0], a[1]+b[j]+(b[j+1]-b[j])*g[j]/(g[j]-g[j+1])))
    O_ = np.array(O_); return licin(np.c_[O_, MBD.dasar(O_)]@MBD.R, .02, 90)
LCX1, LCX2 = potong(MBD.dasar, _pa.dasar, LC1[1:-2]), potong(MBD.dasar, _pb.dasar, LC2)
def _batas(L):
    q = MBD.ke(L); q = q[q[:, 0].argsort()]; return lambda a: np.interp(a, q[:, 0], q[:, 1])
_b1, _b2 = _batas(LCX1), _batas(LCX2)   # tiap bidang hanya berlaku di sisi garis lipatannya sendiri
MBD.tambah = [lambda q, y: smin(y, _pa.dasar(q)+6*np.maximum(_b1(q[:, 0])-.010-q[:, 1], 0), .006), lambda q, y: smin(y, _pb.dasar(q)+6*np.maximum(q[:, 1]-_b2(q[:, 0])-.010, 0), .006)]
def tembak_garis(M, nama, foto, urut, lam=.3, n=60, dari=None):
    """Jejak satu garis di beberapa foto ditembakkan ke medan M, dicampur, diurut menurut fungsi urut(P)."""
    Q = np.vstack([tembus(M, np.array(JEJAK[nama][f]), f[:2], m=(-.95, .95), c=(0, -.70, .8) if M is MBD else (0, 3.25, .9)) for f in foto]); Q = Q[~np.isnan(Q[:, 0])]
    if dari is not None: Q = Q[dari(Q)]
    u = urut(Q); i = u.argsort(); Q, u = Q[i], u[i]; g = np.linspace(u[0], u[-1], n); w = (g[1]-g[0])*1.2; O = np.array([(np.exp(-((u-a)/w)**2)[:, None]*Q).sum(0)/np.exp(-((u-a)/w)**2).sum() for a in g]); return licin(O, lam, n)
LPD = tembak_garis(MBD, 'lpB', ('F1', 'F3'), lambda q: -q[:, 0], dari=lambda q: (q[:, 1] < U_['lpS'][1]-.012) & (q[:, 2] < .85) & (q[:, 0] > .5)); LPD = jatuh(MBD, np.vstack([_lpk[1:], [(.483, -.748, .807)]]) if 0 else _lpk[1:-1]); LPD = np.vstack([U_['lpS'], LPD[LPD[:, 0] > .505]])
def _lewat(M, L): return jatuh(M, L)
BWH, GRI = jatuh(MBD, BWH0), jatuh(MBD, GRI0); _n0 = np.linalg.norm; print('lipatan geser mm', [round(float(max(_n0(X_-a, axis=1).min() for a in L_)*1000), 1) for X_, L_ in ((LCX1, LC1[1:-2]), (LCX2, LC2))], 'turun', [round(float(np.abs(MBD.f(MBD.ke(L_))-MBD.dasar(MBD.ke(L_))).max()*1000), 1) for L_ in (LCX1, LCX2)]); LC1, LC2 = jatuh(MBD, LCX1), jatuh(MBD, LCX2)
# ---------------------------------------------------------------- buritan
BAGB = separuh('bagB', 9., .4, 110); BAGB = BAGB[BAGB[:, 2] < U_['tlB'][2]+.01]
# tepi bawah dari potongan F4 (kiri) dan F7 (kanan): lebih ke depan daripada perkiraan pertama, karena ceruk pelat turun sampai tepi ini
_bw = (np.arange(len(BAGB)) < BAGB[:, 0].argmax()) & (BAGB[:, 2] < .665) & (BAGB[:, 0] < .533); BAGB[_bw, 1] = np.interp(BAGB[_bw, 0], (0, .2, .3, .4, .45, .48, .509, .533), (3.411, 3.407, 3.394, 3.380, 3.371, 3.3645, 3.3545, 3.343)); BAGB[_bw, 2] = np.interp(BAGB[_bw, 0], (0, .2, .3, .4, .45, .48, .509, .533), (.645, .643, .6405, .637, .636, .6375, .6425, .654)); BAGB = licin(BAGB, .25, 110)
BWB = separuh('bwB')
SPK = separuh('spK', .60, 1.5)
_bk = np.vstack([SEMB[::2], SISI.X(SISI.ke((SEMB[:, None]-np.array([[0, .02, 0], [0, .05, 0]])).reshape(-1, 3)))[::4]])
_bq, _bz = gab((_cer(BAGB[BAGB[:, 0] < .25], 4), 2e-3), (_cer(BBA[BBA[:, 0] < .25], 4), 2e-3), (_bk, 4e-4), (P(U_['tlB'], U_['tlF']), 1e-3), (BAGB[::4], 1e-3), (BBA[::3], 1e-3), (ARB[(ARB[:, 1] > 2.9) & (ARB[:, 2] < .72)][::3], 1e-3))
MBB = Licin((.62, .78, .05), _bq, halus=_bz, lam=.1)
MBG = Licin((0, 1, .05), np.vstack([BAGB[::3], U_['tlB'], U_['hrv']-[0, .003, 0], (.44, 3.325, .975), (0, 3.372, .992), (.2, 3.365, .985)]), halus=1e-3, genap=True)
TLLS = tembak_garis(MBB, 'tlL', ('F2', 'F9'), lambda q: q[:, 1], dari=lambda q: (q[:, 0] > .612) & (q[:, 1] > U_['smT'][1]+.012) & (q[:, 1] < U_['tlB'][1]-.008) & (q[:, 2] < 1.01)); TLLS = np.vstack([U_['smT'], TLLS, U_['tlB']])
_t = [tembus(MBG, np.array(JEJAK['tlL'][f]), f, m=(-.9, .9), c=(0, 3.35, .95)) for f in ('F2', 'F9', 'F7', 'F8')]; _t = np.vstack([q[(q[:, 0] < .604) & (q[:, 2] > .9)] for q in _t if len(q)]); _g = np.linspace(.03, .60, 58); TLLT = np.array([(x, 0, np.median(_t[np.abs(_t[:, 0]-x) < .014, 2]) if (np.abs(_t[:, 0]-x) < .014).any() else np.nan) for x in _g]); TLLT = TLLT[~np.isnan(TLLT[:, 2])]; TLLT = np.vstack([(0, 0, TLLT[:4, 2].mean()), TLLT, (.608, 0, U_['tlB'][2])])
def _jx(M, L):
    """Isi s supaya titik (x, z) terletak di medan M."""
    L = np.array(L, float)
    for _ in range(12): L[:, 1] = M.X(M.ke(L))[:, 1]
    return L
TLLT[:, 1] = 3.35; TLLT = licin(_jx(MBG, TLLT), .1, 80)
MDK = Licin((0, .5, .85), np.vstack([KCB[::3], TLA[TLA[:, 0] < .61][::3], BAGA[BAGA[:, 2] < 1.17][::3], [(0, 3.315, 1.118), (.25, 3.305, 1.117), (.45, 3.265, 1.118)]]), d=4, halus=1e-3, genap=True)
_tx = np.linspace(0, .47, 28); TE = np.c_[_tx, 2.893-.282*_tx**2-.094*_tx**4, 1.469-.085*_tx**2-.244*_tx**4]                      # tepi belakang spoiler: dicocokkan ke F0, F4, F7, F9
SJ = dekat(SPS, (.568, 2.678, 1.395)); TE = np.vstack([TE, halusi(P(TE[-1], (.500, 2.800, 1.428), (.535, 2.752, 1.413), SPS[SJ]), 12)[1:]])
SIR = halusi(P(TE[27]-[0, .003, .008], (.500, 2.828, 1.417), (.521, 2.832, 1.399), (.536, 2.841, 1.382), (.548, 2.854, 1.364), (.574, 2.894, 1.318), (.588, 2.925, 1.291), SPS[dekat(SPS, (.596, 2.935, 1.262))]), 40)     # tepi sirip samping spoiler (F0 x F4)
_kg = P((0, 3.112, 1.250), (0, 3.045, 1.286), (0, 2.950, 1.333), (0, 2.80, 1.398), (.3, 2.785, 1.390), (.3, 3.08, 1.248))
MKB = Licin((0, .85, .5), np.vstack([KCB[::3], SPS[SJ+2::2]-[.004, 0, .004], BAGA[BAGA[:, 2] > 1.165][::3], _kg]), halus=np.r_[np.full(len(KCB[::3]), 1e-3), np.full(len(SPS[SJ+2::2]), 1.5e-3), np.full((BAGA[:, 2] > 1.165).sum()//3+((BAGA[:, 2] > 1.165).sum() % 3 > 0), 1e-3), np.full(6, 3e-3)], genap=True, lam=.3)
# ---------------------------------------------------------------- sudut belakang: pilar C sampai atas lampu, bodi berbelok ke belakang
LTS = tembus(SISI, r('1300,705 1280,684 1265,660 1256,640 1254,631 1258,626'), 'F2', m=(-.3, .3), c=(-.79, 3.03, 1.03)); LTS = LTS[~np.isnan(LTS[:, 0])]
_ta = TLA[(TLA[:, 0] > .612) & (TLA[:, 1] > LTS[-1, 1]+.03)]; _ta = _ta[_ta[:, 1].argsort()[::-1]][::-1]
LTA = licin(np.vstack([LTS[-1], _ta, BAGA[-1]]), .1, 40); LTB = licin(np.vstack([U_['smT'], LTS[1:]]), .05, 24); LTA[0] = LTB[-1]
SUD = np.linspace(SPS[0], LTB[-1], 26); SUD = jatuh(SISI, SUD); SUD[0], SUD[-1] = SPS[0], LTB[-1]
_s2 = np.vstack([jatuh(SISI, SUD[1:-1]-[0, d, 0]) for d in (0, .03, .07, .11)])
MSD = Licin((.76, .52, .38), np.vstack([SPS[::2], BAGA[::2], LTA[::2], _s2[::2]]), halus=np.r_[np.full(len(SPS[::2])+len(BAGA[::2])+len(LTA[::2]), 1e-3), np.full(len(_s2[::2]), 6e-4)], lam=.1)
# ---------------------------------------------------------------- lekukan sisi: pita bahu, cincin lengkung roda, ceruk gagang (setelah semua garis dasar dihitung)
import copy as _cp
SISI0 = _cp.copy(SISI); SISI0.tambah = []
PUND = P((-.30, .985), (-.05, .989), (.20, .995), (.40, 1.002), (.54, 1.007), (.76, 1.015), (1.12, 1.024), (1.40, 1.028), (1.70, 1.031), (2.06, 1.033), (2.30, 1.035), (2.60, 1.041), (2.93, 1.049), (3.05, 1.055))
zpund = lambda s: np.interp(s, PUND[:, 0], PUND[:, 1])
_ug = np.linspace(-.12, .12, 961); _fg = np.interp(_ug, [-.12, -.080, -.011, .011, .080, .12], [0, 0, -1, 1, 0, 0]); _kr = np.exp(-(np.arange(-40, 41)*.00025/.0022)**2/2); _fg = np.convolve(_fg, _kr/_kr.sum(), 'same')
def _dunia(q, y): W = q@SISI.R[:2]+np.asarray(y)[:, None]*SISI.R[2]; return W[:, 1], W[:, 2]
def pundak(q, y): s, z = _dunia(q, y); return y+.0036*mulus((s-.02)/.25)*mulus((3.0-s)/.10)*np.interp(z-zpund(s), _ug, _fg)
_ARS = [L[:, 1:] for L in (ARD[(ARD[:, 1] > -.44)], ARB)]
def cincin(q, y):
    s, z = _dunia(q, y); d = np.min([np.abs(jarak_garis(np.c_[s, z], L)[0]) for L in _ARS], 0); return y-.0034*mulus((d-.040)/.022)*(1-mulus((d-.062)/.10))
GC = [(1.383, 1.004, .067, .054)]
def cekungan(q, y):
    s, z = _dunia(q, y)
    for c, k, a, b in GC: y = y-.017*mulus((1.03-np.hypot((s-c)/a, (z-k)/b))/.55)
    return y
SISI.tambah = [cincin, pundak]; SISIU = _cp.copy(SISI); SISI.tambah = [cincin, pundak, cekungan]
def disisi(s, z, n=0.):
    """(s, z) -> titik di permukaan samping (tanpa ceruk) sejauh n keluar."""
    s, z = np.broadcast_arrays(np.asarray(s, float), np.asarray(z, float)); L = np.stack([np.full(s.shape, .83), s, z], -1).reshape(-1, 3)
    for _ in range(14): L[:, 0] = .3*L[:, 0]+.7*(L[:, 0]+(SISIU.X(SISIU.ke(L))-L)@SISIU.R[2]/SISIU.R[2, 0])
    return L+[1, 0, 0]*np.reshape(n, (-1, 1))
UB = (-.022, -.013, -.009, 0, .009, .013, .022)
_sb = np.linspace(-.02, 2.98, 260); BARIS = [disisi(_sb, zpund(_sb)+u) for u in UB]
for L in _ARS:
    t = np.gradient(L, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; m = np.c_[-t[:, 1], t[:, 0]]; m = m*np.sign((m*(L-L.mean(0)*[1, 0])).sum(1))[:, None]
    for d in (.030, .042, .051, .062, .085): Q = L+m*d; BARIS.append(disisi(Q[:, 0], Q[:, 1]))
for c, z, a, b in GC: BARIS += [disisi(c+a*k*np.cos(t), z+b*k*np.sin(t)) for k in (.25, .5, .66, .82, .96, 1.05) for t in [np.linspace(0, 2*np.pi, 37)]]
def pecah(L):
    """Potong garis tepi tepat di lipatan bahu supaya tepi panel mengikuti lekukannya."""
    L = np.atleast_2d(np.asarray(L, float)); g = L[:, 2]-zpund(L[:, 1]); t = []
    for u in UB:
        for i in np.where((g[:-1]-u)*(g[1:]-u) < 0)[0]: t.append(i+(u-g[i])/(g[i+1]-g[i]))
    if not t: return [L]
    t = np.unique(np.r_[0, np.sort(t), len(L)-1]); k = np.arange(len(L)); f = lambda x: np.array([np.interp(x, k, L[:, j]) for j in range(3)]); return [np.vstack([f(a), L[int(np.floor(a))+1:int(np.ceil(b))], f(b)]) for a, b in zip(t, t[1:]) if b-a > 1e-6]
# ---------------------------------------------------------------- bidang kaca samping
_mw = KELW[2:-1]; _mt = KELT if KELT[0, 1] < KELT[-1, 1] else KELT[::-1]
def _mjp():
    o = []
    for s in np.arange(.72, 2.5, .14):
        a = np.array([np.interp(s, _mw[:, 1], _mw[:, k]) for k in (0, 2)]); b = np.array([np.interp(s, _mt[:, 1], _mt[:, k]) for k in (0, 2)])
        for t in (.25, .5, .75): p = a*(1-t)+b*t; o.append((p[0]+.028*t*(1-t), s, p[1]+.012*t*(1-t)))
    return np.array(o)
_mq, _mh = gab((KELW[1:-1:3], 6e-4), (KELT[1:-1:3], 6e-4), (_mjp(), 2e-3)); MJ = Licin((1, 0, .50), _mq, halus=_mh)
def cek3():
    selisih('MJ bawah', MJ, KELW); selisih('MJ atas', MJ, KELT)
    for n, L in (('sud', SUD), ('sps', SPS), ('baga', BAGA), ('lampu', LTA)): selisih('MSD '+n, MSD, L)
    print('LTB', LTB[::5].round(3).tolist()); print('LTA', LTA[::6].round(3).tolist())
def cek2():
    for n, M, L in (('KAPM kap', KAPM, KAP), ('KAPM kapf', KAPM, KAPF), ('KAPM kapb', KAPM, KAPB), ('KAPM tengah', KAPM, _kt), ('MNOS kapf', MNOS, KAPF[KAPF[:, 0] < .6]), ('MNOS lpn', MNOS, LPN), ('MNOS nos', MNOS, NOS), ('KACAD s', KACAD, KACAS), ('KACAD atap', KACAD, ATAPD), ('KACAD tgh', KACAD, _kc), ('ATAP par', ATAP, _ap), ('ATAP dpn', ATAP, ATAPD), ('MBD semd', MBD, SEMD), ('MBD ard', MBD, ARD[ARD[:, 1] < -.30]), ('MBD bwh', MBD, BWH0), ('MBD gri', MBD, GRI0), ('MBB smt', MBB, SEMB), ('MBB bagb', MBB, BAGB[BAGB[:, 0] > .3]), ('MBB bba', MBB, BBA[BBA[:, 0] > .25]), ('MBG bagb', MBG, BAGB), ('MDK kcb', MDK, KCB), ('MDK tla', MDK, TLA[TLA[:, 0] < .61]), ('MKB kcb', MKB, KCB), ('MKB sps', MKB, SPS), ('SISI par', SISI, _ap[_ap[:, 1] > 1.12])): selisih(n, M, L)
# ---------------------------------------------------------------- ceruk pelat di pintu bagasi (F7): dinding atas tegas, sisi miring memudar ke bawah
CERUK = licin(P((0, 3.41, .8430), (.12, 3.41, .8430), (.24, 3.40, .8425), (.295, 3.39, .8390), (.325, 3.39, .8270), (.345, 3.39, .8050), (.372, 3.385, .7700), (.400, 3.385, .7300), (.418, 3.385, .6950)), .01, 60)
def _ceruk(q, y):
    x = np.abs(q[:, 0]); z = q[:, 0]*MBG.R[0, 2]+q[:, 1]*MBG.R[1, 2]+y*MBG.R[2, 2]; L = CERUK[:, [0, 2]]; T_ = np.diff(L, axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]; N_ = np.c_[-T_[:, 1], T_[:, 0]]; Q_ = np.c_[x, z]
    d = ((L[:-1][None]-Q_[:, None])*N_[None]).sum(2).min(1); u = np.clip(d/.0085, 0, 1); s = q[:, 0]*MBG.R[0, 1]+q[:, 1]*MBG.R[1, 1]+y*MBG.R[2, 1]
    dasar = np.interp(z, (.640, .670, .700, .7335, .800, .832, .850), (3.413, 3.380, 3.370, 3.3585, 3.340, 3.3335, 3.332))+(np.interp(x, BAGB[:60, 0], BAGB[:60, 1])-BAGB[0, 1])*np.clip((.80-z)/.15, .25, 1); return y+np.minimum(0, dasar-s)/MBG.R[2, 1]*u*u*(3-2*u)
MBG.tambah = list(MBG.tambah)+[_ceruk]
