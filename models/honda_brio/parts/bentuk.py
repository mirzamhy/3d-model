"""Bentuk bodi Honda Brio RS: medan permukaan dan garis kontur dari garis 3D terukur (data/garis.json, garisb.json) dan titik sudut."""
import json, numpy as np
from .dasar import *
from .dasar import _dalam
from .kulit import Miring, Licin, Rata, bingkai, kulit, bagi, garis3, jatuh, gab
P = lambda *a: np.array(a, float)
U_ = UKUR
def ke(M, uv, k='F9', n=14, x0=.8):
    """Titik foto samping -> titik di medan samping M (x,s,z)."""
    uv = r(uv) if isinstance(uv, str) else np.atleast_2d(uv); x = np.full(len(uv), x0); kr = k != 'F0'
    for _ in range(n): Q = di(k, uv, kr, x=x); x = .4*x+.6*M.f(Q[:, 1:])
    return di(k, uv, kr, x=x)
def poles(Q, d=4, n=40, k=1):
    """Lengkung polinom halus lewat titik terurut menurut koordinat k."""
    Q = np.array(Q, float); t = Q[:, k]; c, w = (t.min()+t.max())/2, np.ptp(t)/2; u = np.linspace(t[0], t[-1], n); o = np.zeros((n, 3)); o[:, k] = u
    for j in range(3):
        if j != k: o[:, j] = np.polyval(np.polyfit((t-c)/w, Q[:, j], d), (u-c)/w)
    return o
def licin(Q, lam=3., n=60):
    """Lengkung 3D dihaluskan (Whittaker, turunan kedua) tanpa menggeser ujung."""
    Q = halusi(np.asarray(Q, float), n); D = np.diff(np.eye(n), 2, axis=0); W = np.eye(n); W[0, 0] = W[-1, -1] = 1e6; return np.linalg.solve(W+10**lam*D.T@D, W@Q)
# ---------------------------------------------------------------- garis terukur, dihaluskan
PINB = K('pintuB'); PINB = licin(PINB[PINB[:, 2] < .995], 1.5); PINC = licin(K('pintuC'), .8, 80); PINA = licin(K('pintuA'), 1.5); BAWAH = licin(K('pbawah'), 3)
ARB = licin(K('arB'), .6, 80); SEMB = licin(K('semB'), 2, 24)
def ulang(nama, foto, Z, X, ax=2):
    """Garis foto dengan |x| yang ditentukan sebagai fungsi z (atau s): letak s,z ikut sinar foto."""
    L = np.array(JEJAK[nama][foto]); x = np.full(len(L), .8)
    for _ in range(12): Q = di(foto, L, foto != 'F0', x=x); x = np.interp(Q[:, ax], Z, X)
    return di(foto, L, foto != 'F0', x=x)
ARD = licin(ulang('arD', 'F9', [.20, .30, .42, .55, .66], [.800, .812, .826, .835, .836]), .6, 80); SEMD = licin(ulang('semD', 'F9', [.60, .64, .68, .72, .75], [.834, .815, .785, .752, .735]), 2, 24)
KELF, KELT, KELR, KELW = licin(ulang('kelF', 'F9', [.86, .95, 1.05, 1.12, 1.22, 1.30, 1.39], [.765, .755, .737, .72, .69, .665, .628]), 2.), licin(K('kelT'), 2.5), licin(K('kelR'), 1.5, 40), licin(K('kelW'), 2.5, 70)
KACAS = poles(K('kacaS'), 3, 40); KAP = licin(K('kap'), 2, 40); _kf0 = K('kapF'); KAPF = licin(np.vstack([_kf0[_kf0[:, 0] > .40], P((.33, -.665, .764), (.25, -.688, .760), (.15, -.706, .757), (0, -.716, .755))]), .3, 70); KAPB = licin(K('kapB'), 2, 40); ATAPD, ATAPB = poles(K('atapD'), 3, 30, 0), poles(K('atapB'), 3, 30, 0)
KCT = licin(K('kcT'), .5, 60); BAG = licin(K('bag'), .8, 80); TLO = K('tlO'); SPK = licin(K('spK'), 1.2, 40); SKB = licin(K('skB'), 3)
for L in (KAPF, KAPB, ATAPD, ATAPB, KCT, BAG): L[-1, 0] = 0.
# ---------------------------------------------------------------- medan samping: x = f(s,z)
_L = np.vstack([PINB[::2], PINC[::2], PINA[::2], BAWAH[::3], KELW[(KELW[:, 1] > .5)][::4]])
def _bas(s, z):
    a, b = (np.asarray(s, float)-1.35)/1.15, (np.clip(z, .15, 1.30)-.75)/.55; return np.stack([b**j for j in range(7)]+[a, a*a, a**3, a**4, a*b, a*a*b, a*b*b], -1)
_A = _bas(_L[:, 1], _L[:, 2]); _w = np.ones(len(_L))
for _ in range(12):                                                                    # cocok kokoh, sedikit diredam
    _c = np.linalg.solve(_A.T@(_A*_w[:, None])+np.diag([1e-4]*7+[.05, .05, .4, .4, .2, .2, .2]), _A.T@(_L[:, 0]*_w)); _e = _A@_c-_L[:, 0]; _w = 1/np.maximum(np.abs(_e), .003)*.003
utama = lambda s, z: _bas(np.clip(s, .15, 2.55), z)@_c
_ks = np.vstack([ARB[2:-2:4], SEMB[::3], ARD[ARD[:, 1] > -.2][:-2:4], SEMD[::3], P(U_['tlF'], U_['tlU'], U_['tlS'], U_['gg'], (.690, 2.71, 1.010))])
_nol = np.array([(utama(s, z), s, z) for L in (PINB, PINC, PINA) for _, s, z in L[::6]]+[(utama(s, z), s, z) for s in (.6, .8, 1.0, 1.2, 1.7, 1.9, 2.1) for z in (.3, .5, .7, .9)]+[(utama(s, z), s, z) for s, z in ((1.7, 1.02), (2.0, 1.05), (2.2, 1.1))])
_ds = np.vstack([_ks, _nol]); _ds = np.c_[_ds[:, 0]-utama(_ds[:, 1], _ds[:, 2]), _ds[:, 1:]]; _sisa = Medan('S', _ds, halus=1e-3)
SISI = Rata(lambda q: utama(q[:, 0], q[:, 1])+_sisa.f(q), -.75, 3.1, .10, 1.42, .025)
def di_sisi(L): return np.c_[SISI.f(np.asarray(L)[:, 1:3]), np.asarray(L)[:, 1:3]]
def cek():
    for n, L in dict(PINA=PINA, PINB=PINB, PINC=PINC, BAWAH=BAWAH, KELW=KELW, KELR=KELR, ARD=ARD, ARB=ARB, SEMB=SEMB, SEMD=SEMD).items():
        e = (SISI.f(L[:, 1:])-L[:, 0])*1000; print(n, 'mm', np.round(e[::max(1, len(e)//9)], 1))
    for s in (.5, 1., 1.45, 2., 2.4): print(s, np.round(SISI.f([(s, z) for z in np.arange(.25, 1.21, .1)]), 3))
    for z in (.4, .6, .8, .95): print(z, np.round(SISI.f([(s, z) for s in np.arange(-.3, 2.9, .3)]), 3))
# ---------------------------------------------------------------- lipatan karakter (dibaca di F9)
def _g9(t): q = r(t); return np.c_[300+q[:, 0]*1730/1500, 100+(q[:, 1]-456)*753/653]
GARA = licin(ke(SISI, _g9('195,702 240,685 300,672 360,664 430,655 490,641 600,612 700,586 800,563 878,548')), 1.5); GARB = licin(ke(SISI, _g9('893,605 950,583 1000,562 1050,538 1100,508')), 1.5)
GARC = licin(ke(SISI, _g9('500,823 600,800 700,775 800,750 880,728 960,702 1040,674')), 2)
def _punggung(q, y):
    s = q[:, 0]
    for L, H, l, a, b in ((GARA, .0065, .034, (-.10, .25), (1.52, 1.30)), (GARB, .0065, .034, (1.47, 1.70), (2.60, 2.42)), (GARC, .0075, .038, (.42, .62), (2.12, 1.95))):
        d = jarak_garis(q, L[:, 1:])[0]; t = mulus((s-a[0])/(a[1]-a[0]))*mulus((b[0]-s)/(b[0]-b[1])); y = y+H*np.exp((.005-np.hypot(d, .005))/l)*t
    return y
SISI.tambah = [_punggung]
# ---------------------------------------------------------------- spatbor depan: bidang miring, menyambung mulus ke pintu
LPO = K('lpO'); LPB = K('lpB'); LPK = K('lpK'); _sp = np.array([(s, z) for s in (.46, .52, .58) for z in (.32, .45, .58, .70, .80, .88)]); _sp = np.c_[SISI.f(_sp), _sp]
_pa = di_sisi(PINA); _pa = _pa[_pa[:, 2] < .84]; KELF_ = KELF[(KELF[:, 1] < .40)]
HOC = KAP[-1]; TIP = LPO[-1].copy()
_mf = np.vstack([_pa[::4], _sp, di_sisi(ARD[2:-3])[::4], di_sisi(SEMD)[::4], LPO[2::6], KAP[::4], KELF_[::4], P(U_['pAt'], (.700, .24, .985), (.715, .30, .985)), ke(SISI, '640,430 560,452 480,475 420,498', x0=.84) if 0 else P((.845, -.10, .665), (.845, .05, .68))])
MSF = Licin((1, 0, .55), _mf, d=4, halus=np.r_[np.full(len(_pa[::4])+len(_sp), 5e-4), np.full(len(_mf)-len(_pa[::4])-len(_sp), 6e-3)])
KAP, LPO, SEMD = jatuh(MSF, KAP), jatuh(MSF, LPO), jatuh(MSF, SEMD); TIP = LPO[-1].copy(); KAP[0] = TIP; HOC = KAP[-1]
# ---------------------------------------------------------------- bidang atas: pilar A, sisi atap, pilar C
PAR = P((.545, .905), (.520, 1.05), (.498, 1.30), (.482, 1.60), (.470, 1.95), (.455, 2.25), (.436, 2.50))
_z0 = np.array([(.80, 1.398), (.95, 1.428), (1.15, 1.458), (1.4, 1.478), (1.65, 1.485), (1.95, 1.481), (2.25, 1.463), (2.5, 1.438), (2.6, 1.425)]); _c0 = np.polyfit(_z0[:, 0]-1.65, _z0[:, 1], 5); z0 = lambda s: np.polyval(_c0, np.asarray(s, float)-1.65)
def zatap(x, s): return z0(s)-.030*(np.abs(x)/.50)**2.4-.018*mulus((1.25-np.asarray(s, float))/.45)*(np.abs(x)/.5)**2
ATAP = Medan('T', [(x, s, zatap(x, s)) for s in (.76, .9, 1.1, 1.35, 1.6, 1.9, 2.2, 2.45, 2.62) for x in (0, .15, .3, .42, .5, .56)], halus=1e-7)
PARL = halusi(PAR, 60); PARL = np.c_[PARL, zatap(PARL[:, 0], PARL[:, 1])]
_rel = P(*[(x-dx, s, zatap(x-dx, s)) for x, s in PAR[1:-1] for dx in (0, .03)])
_cb = P(*[(SISI.f([(s, z)])[0], s, z) for s, z in ((2.50, .98), (2.55, 1.02), (2.50, 1.05), (2.60, .985), (2.48, 1.12))])
_mt = np.vstack([KELF[KELF[:, 1] > .30][::4], KELT[::5], KELR[3::4], KACAS[::4], SPK[6::4], _rel, KCT[:14:3], BAG[:12:3], P(U_['tlF'], U_['tlU'], U_['spB'], (.690, 2.715, 1.006)), _cb, KELF_[::5]])
_pc = di_sisi(PINC); _pc = _pc[_pc[:, 2] > .975]; _pd = np.vstack([_pc[::2], di_sisi(_pc[::3]+[0, .030, 0]), di_sisi(_pc[::3]-[0, .020, 0])])      # pilar C menyambung rata dengan pintu belakang
MT = Licin((1, .15, .75), np.vstack([_mt, _pd]), d=4, halus=np.r_[np.full(len(_mt), 4e-3), np.full(len(_pd), 3e-4)])
KELR, KELT, SPK, PARL, KACAS = (jatuh(MT, L) for L in (KELR, KELT, SPK, PARL, KACAS))
# garis atas dan garis belakang jendela bertemu dalam satu lengkung (dua foto berselisih 9 mm di sambungannya)
_ka = KELT[KELT[:, 1].argsort()]; _kr = KELR[KELR[:, 1].argsort()]; _nt, _nr = len(KELT), len(KELR); _dt = np.vstack([_ka[(_ka[:, 1] > 1.35) & (_ka[:, 1] < 2.02)], _kr[_kr[:, 1] > 2.15]]); _s1 = _kr[-1, 1]
_f = [np.polyfit(_dt[:, 1]-1.9, _dt[:, k], 5) for k in (0, 2)]; _ss = np.linspace(1.42, _s1, 60); _bl = mulus((_ss-1.42)/.18)[:, None]; _q = np.c_[np.polyval(_f[0], _ss-1.9), _ss, np.polyval(_f[1], _ss-1.9)]
_as = np.stack([np.interp(_ss, _ka[:, 1], _ka[:, k]) for k in range(3)], 1); _q = _q*_bl+_as*(1-_bl); _q[-1] = _kr[-1]; print('garis jendela belakang, selisih fit mm', round(np.abs(np.polyval(_f[1], _dt[:, 1]-1.9)-_dt[:, 2]).max()*1e3, 1))
_sm = np.vstack([_ka[_ka[:, 1] < 1.415], _q]); _iu = np.abs(_sm[:, 1]-2.10).argmin(); KELT = halusi(_sm[:_iu+1], _nt)[::-1]; KELR = halusi(_sm[_iu:], _nr)[::-1]
# ---------------------------------------------------------------- kaca depan
KACAD = Medan('T', np.vstack([KACAS[::4], ATAPD[::4], P((0, .16, .985), (.3, .165, .985), (.55, .195, .985), (0, .50, 1.243), (.3, .515, 1.236))]), halus=2e-4)
# ---------------------------------------------------------------- kap mesin: tepi terukur + profil siluet F9
_sl = r('92,344 111,320 149,285 208,254 277,228 350,209 416,197'); SILK = P(*[di('F9', [q], x=.12)[0] for q in _sl])
_kp = np.vstack([KAP[::4], KAPF[::4], np.c_[KAPB[::4, :2], KAPB[::4, 2]], *[np.c_[np.full(5, x), SILK[2:, 1], SILK[2:, 2]-.10*x**2] for x in (0, .13, .27)]]); _kp, _hk = gab((KAP[::4], 1e-3), (KAPF[::4], 5e-3), (KAPB[::4], 5e-3), *[(np.c_[np.full(5, x), SILK[2:, 1], SILK[2:, 2]-.10*x**2], .01) for x in (0, .13, .27)]); KAPM = Licin((0, 0, 1), _kp, d=4, halus=_hk, genap=True, atas=(0, 1, 0)); KAPF, KAPB = jatuh(KAPM, KAPF), jatuh(KAPM, KAPB)
def cek2():
    for n, M, L in (('MSF pinA', MSF, _pa), ('MSF arD', MSF, di_sisi(ARD[2:-3])), ('MSF semD', MSF, SEMD), ('MSF kap', MSF, KAP), ('MSF lpO', MSF, LPO), ('MT kelF', MT, KELF), ('MT kelT', MT, KELT), ('MT kelR', MT, KELR), ('MT kacaS', MT, KACAS), ('MT spK', MT, SPK), ('MT kct', MT, KCT[:14]), ('MT bag', MT, BAG[:12]), ('MT par', MT, PARL)):
        q = L@M.R.T; e = (M.f(q[:, :2])-q[:, 2])*1000; print(n, np.round(e[::max(1, len(e)//9)], 1))
    print('SILK', SILK.round(3).tolist()); print('kap tengah', [(round(s, 2), round(float(KAPM.f([(0, s)])[0]), 3), round(float(KAPM.f([(.3, s)])[0]), 3), round(float(KAPM.f([(.55, s)])[0]), 3)) for s in (-.65, -.55, -.45, -.3, -.15, 0, .1)])
    print('kaca', [(s, round(float(KACAD.f([(0, s)])[0]), 3), round(float(KACAD.f([(.5, s)])[0]), 3)) for s in (.1, .25, .4, .55, .7, .8)]); print('GARA', GARA[::12].round(3).tolist(), 'GARB', GARB[::15].round(3).tolist(), 'GARC', GARC[::15].round(3).tolist()); print('HOC', HOC, 'KAPB0', KAPB[0], 'KACAS', KACAS[0], KACAS[-1], 'ATAPD0', ATAPD[0], 'KAPF', KAPF[0], KAPF[-1], 'BAG', BAG[0], BAG[-1], 'KCT', KCT[0], KCT[-1], 'SPK', SPK[0], SPK[-1], 'ATAPB', ATAPB[0])
def tembus(M, uv, k, t0=.80, t1=1.25, n=400, akhir=False, m=None):
    """Titik pertama sinar foto menembus medan M (dicari dengan melangkah, aman untuk sudut landai)."""
    uv = r(uv) if isinstance(uv, str) else np.atleast_2d(uv); o, d = sinar(k, uv); J_ = np.linalg.norm(o-[0, 1.2, .9]); L = J_/np.linalg.norm(d, axis=1); t0, t1 = (1+m[0]/J_, 1+m[1]/J_) if m else (t0, t1); t = np.linspace(t0, t1, n); P_ = o+d[:, None]*(L[:, None]*t)[..., None]; P_[..., 0] = np.abs(P_[..., 0]); q = P_.reshape(-1, 3); q = q@M.R.T if hasattr(M, 'R') else q; g = (q[:, M.c]-M.f(np.c_[q[:, M.a], q[:, M.b]])).reshape(len(uv), n); O_ = []
    for i in range(len(uv)):
        j = np.where(g[i, :-1]*g[i, 1:] <= 0)[0]
        if not len(j): O_.append([np.nan]*3); continue
        j = j[-1 if akhir else 0]; w = g[i, j]/(g[i, j]-g[i, j+1]); O_.append(P_[i, j]*(1-w)+P_[i, j+1]*w)
    O_ = np.array(O_); O_[:, 0] = np.abs(O_[:, 0]); return O_
# ---------------------------------------------------------------- cekungan gagang pintu (pusat dan ukuran dari F9)
GC = [(*ke(SISI, P((u, v)))[0, 1:], a, b) for u, v, a, b in ((1258, 303.5, .066, .054), (1580, 238, .062, .050))]
def cekungan(q, y):
    for c, z, a, b in GC: y = y-.019*mulus((1.03-np.hypot((q[:, 0]-c)/a, (q[:, 1]-z)/b))/.55)
    return y
CEK_BARIS = [np.c_[c+a*k*np.cos(t), z+b*k*np.sin(t)] for c, z, a, b in GC for k in (.25, .5, .66, .82, .96, 1.05) for t in [np.linspace(0, 2*np.pi, 37)]]
# ---------------------------------------------------------------- bidang kaca samping
MJ = Licin((1, .05, .42), np.vstack([KELF[KELF[:, 1] > .28][::2], KELT[::3], KELR[::3], KELW[(KELW[:, 1] > .32)][::3]]), d=3, halus=.02)
