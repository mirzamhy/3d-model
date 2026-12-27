"""Panel bodi: pintu, spatbor, bodi samping satu lembar (pilar A, sisi atap, pilar D, panel belakang), atap, kap, kaca."""
from .bentuk import *
from .bentuk import _ka, _kb, _kf
from .tambal import loft
from .dasar import satu_sisi
sz = lambda Q: [tuple(p) for p in np.asarray(Q)[:, 1:3]]
def S7(s, x0=.8): return ke(SISI, s, x0=x0)[:, 1:]
def _off(Q, d):
    Q = np.array(Q, float); Q = Q[np.r_[True, np.linalg.norm(np.diff(Q, axis=0), axis=1) > 1e-6]]; t = np.gradient(Q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; return Q+np.c_[t[:, 1], -t[:, 0]]*d
def potong(L, a=None, b=None, k=1):
    """Potong garis pada koordinat k dari a ke b (titik ujung tepat)."""
    L = np.asarray(L, float); t = L[:, k]; L, t = (L, t) if t[-1] > t[0] else (L[::-1], t[::-1]); lo = t[0] if a is None else min(a, b if b is not None else t[-1]); hi = t[-1] if b is None else max(a if a is not None else t[0], b)
    u = np.r_[lo, t[(t > lo+1e-4) & (t < hi-1e-4)], hi]; o = np.stack([np.interp(u, t, L[:, j]) for j in range(3)], 1); return o if (a is None or b is None or b > a) else o[::-1]
def dekat(L, p): return int(np.linalg.norm(np.asarray(L)[:, -2:]-np.asarray(p)[-2:], axis=1).argmin())
def _sama(Q, h):
    """Titik berjarak sama; barisan sejajar di kiri-kanannya jadi berpasangan lurus, pantulan lipatan tidak bergerigi."""
    Q = np.asarray(Q, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; t = np.linspace(0, L[-1], int(L[-1]/h)+1); return np.stack([np.interp(t, L, Q[:, k]) for k in range(Q.shape[1])], 1)
BARIS = [_off(L[:, 1:], d) for L in (GARF, GARB, LIPB) for d in (-.014, -.006, 0, .006, .014)]+[_off(_sama(L[:, 1:], .0135), d) for L in (FLF, FLB) for d in (-.0135, -.0075, -.0028, .0028, .0075, .0135)]
KW = dict(mat='Cat', h=.022, celah=.0019, r=.0022, sisip=.012, baris=BARIS)
SB = SABUK[:, 1:]
DEPAN_HITAM = S7('876,401 850,420 820,440 799,459 786,473 783,482 790,491.5 805,494.5 840,492.5 868,490.5')
PA = PINA[:, 1:]; PB = PINB[:, 1:]; PC = PINC[:, 1:]
_iB = np.argmin(np.abs(KELIM[:, 1]-ke(SISI, [(1303, 251)], x0=.65)[0, 1])); SBT = KELIM[_iB, 1]
def _cekung():
    from .jendela import cekungan, baris_cekungan
    if cekungan not in SISI.tambah: SISI.tambah.append(cekungan)
    return baris_cekungan()
def pintu():
    KW_ = {**KW, 'baris': BARIS+_cekung()}
    KL = KELIM[:, 1:]; ka = KACAA[:, 1:]; kd = ka[ka[:, 0] < SBT]; sb = SB[SB[:, 0] < PB[0, 0]-.004]; bw = BAWAH[:, 1:]
    lembar('Pintu_Depan_Kulit', SISI, np.vstack([KL[:_iB], [(SBT, np.interp(SBT, ka[:, 0], ka[:, 1]))], kd[::-1], DEPAN_HITAM[1:-1], sb[2:], PB, bw[(bw[:, 0] > .64) & (bw[:, 0] < PB[-1, 0]-.01)][::-1], PA[::-1][:-2]]), **KW_)
    kb = ka[ka[:, 0] > SBT]; j = np.argmax(KL[:, 0] > kb[-1, 0]-.012); lembar('Bingkai_Atas_Belakang', SISI, np.vstack([KL[_iB:j], kb[::-1][2:], [(SBT, np.interp(SBT, ka[:, 0], ka[:, 1]))]]), **KW_)
    ar = ARB[:, 1:]; k = dekat(ar, PC[-1]); sb = SB[(SB[:, 0] > PB[0, 0]+.004) & (SB[:, 0] < PC[0, 0]-.004)]
    lembar('Pintu_Belakang_Kulit', SISI, np.vstack([sb, PC[:-1], ar[:k][::-1], bw[(bw[:, 0] > PB[-1, 0]+.01) & (bw[:, 0] < ar[0, 0]-.006)][::-1], PB[::-1]]), **KW_)
def spatbor():
    ar = ARD[:, 1:]; k = dekat(ar, SEMD[-1]); j = dekat(PA, (.0, 1.19))
    atas = S7('665,458 700,452 738,441.5 766,431.5 784,446', .78); bw = S7('764,815 735,816 706,817')
    lembar('Spatbor_Depan', SISI, np.vstack([sz(KAP), atas[1:], PA[1:-4], bw, ar[k:][::-1][3:-1], sz(SEMD)[::-1], sz(E1+(KAP[0]-E1)*np.linspace(0, .9, 6)[:, None])]), **KW)
def bodi_samping():
    iu = KUART[:, 1].argmax(); tip = LAMA[0]; c = dekat(KELIM, KUART[0]); cg = np.interp(1.236, PC[::-1][:, 1], PC[::-1][:, 0]); G = LAMB[np.argmin(np.abs(LAMB[:, 1]-3.715))]; PC3 = di_sisi(PINC)
    gb = di_sisi(potong(GARB, cg, 3.355)); gb = np.vstack([gb, tip[None]]); pc_at = PC3[PC3[:, 2] > gb[0, 2]+.004]; pc_bw = PC3[PC3[:, 2] < gb[0, 2]-.004]
    bawahA = di_sisi(np.c_[np.zeros(2), S7('784,446 766,431.5', .78)]); sr = np.linspace(1.12, 3.44, 60); rel = np.c_[np.full(60, .545), sr, zatap(.545, sr)]; pj = P((.600, 1.085, 1.654))
    F1 = [bawahA, np.vstack([bawahA[-1:], KACAF, pj]), np.vstack([pj, rel]), np.vstack([rel[-1:], PILD[::-1]]), np.vstack([PILD[:1], LAMA[::-1]]), gb[::-1], np.vstack([gb[:1], pc_at[::-1], KUART[-1:]]), KUART[::-1], np.vstack([KUART[:1], KELIM[:c-1][::-1]])]
    ar = ARB; k = dekat(ar, PINC[-1]); lb = LAMB[LAMB[:, 1] <= G[1]+1e-6]; lb = np.vstack([tip[None], lb]); lr = np.vstack([LAMB[LAMB[:, 1] >= G[1]-1e-6], U_['L5'][None]]); kq = halusi([U_['kq1'], (.803, 3.792, 1.05), U_['kq2']], 12); sb = di_sisi(SEMB); sb = np.vstack([kq[-1:], sb[sb[:, 1] < 3.775]])
    F2 = [gb, lb, np.vstack([G[None], kq[:1]]), kq, sb, np.vstack([sb[-1:], ARB[k+1:dekat(ar, SEMB[-1])][::-1], pc_bw[-1:]]), np.vstack([pc_bw[::-1], gb[:1]])]
    F3 = [kq[::-1], np.vstack([kq[:1], G[None]]), lr, np.vstack([U_['L5'], U_['L6']]), np.vstack([U_['L6'], kq[-1:]])]
    sk = K('sisiK')[::-1]; F4 = [PILD[:4][::-1], np.vstack([PILD[:1], U_['L1']]), np.vstack([U_['L1'], sk]), np.vstack([sk[-1:], PILD[3:4]])]
    br = [np.c_[np.zeros(len(b)), b] for b in BARIS]
    for sx, lub in ((-1, [[BENSIN]]), (1, [])): satu_sisi(kulit(f'Bodi_Samping_{"KR"[sx > 0]}', [dict(k=F1, M=MT), dict(k=F2, M=SISI, lubang=lub, baris=br), dict(k=F3, n=(.45, 1, 0)), dict(k=F4, n=(.35, 1, .3))], 'Cat', h=.022, sisip=.007), sx)
def atap():
    sr = np.linspace(1.115, 3.44, 50); dp = [(.545, 1.115), (.40, 1.075), (.2, 1.052), (0, 1.045)]; bl = [(.4, 3.452), (.2, 3.458), (0, 3.46)]; q = [(x, s) for x, s in dp[::-1]]+[(.545, s) for s in sr[1:]]+bl; q = q+[(-x, s) for x, s in q[::-1][1:-1]]
    lembar('Atap', ATAP, q, mat='Cat', h=.045, r=.002, celah=.001, cermin=False, sisip=.010)
_x = np.array([0, .15, .3, .44, .5, .56, .6]); ATAP = Medan('T', [(x, s, zatap(x, s)) for s in (1.02, 1.15, 1.35, 1.6, 1.9, 2.2, 2.5, 2.8, 3.1, 3.3, 3.5) for x in _x], halus=1e-7)
def kap():
    e = halusi(KFR, 60)[:, :2]; ka = [tuple(p) for p in KAP[1::3, :2]]; bl = [(.752, .345), (.742, .366), (.725, .372), (.60, .362), (.45, .350), (.3, .340), (.15, .333), (0, .331)]; ki = np.vstack([e[::-1], ka, bl]); b = [_off(L[:, :2], d) for L in (_ka, _kb) for d in (-.014, -.005, .0, .005, .014)]; b += [p*[-1, 1] for p in b]
    lembar('Kap_Mesin', KAPM, np.vstack([ki, [(-x, s) for x, s in ki[::-1][1:-1]]]), mat='Cat', h=.028, r=.0025, celah=.0017, cermin=False, baris=b, sisip=.014)
def kaca():
    ps = _off(_kf[:, :2], 0); ps = np.vstack([[(.752, .43)], ps[ps[:, 1].argsort()]])-[.004, 0]; at = KTA[1:, :2]; bw = [(0, .392), (.3, .400), (.6, .418)]
    ki = np.vstack([bw, ps, at]); ki[-1, 0] = 0; lembar('Kaca_Depan', KACAD, np.vstack([ki, [(-x, s) for x, s in ki[::-1][1:-1]]]), mat='Kaca_Depan', h=.05, r=.001, cermin=False, naik=-.004, sisip=.004)
def cowl():
    x = np.linspace(-.735, .735, 60); a = np.abs(x); sb = np.interp(a, [0, .15, .3, .45, .6, .725], [.331, .333, .340, .350, .362, .372]); se = np.interp(a, [0, .3, .6, .735], [.415, .423, .440, .452]); zb = KAPM.f(np.c_[x, sb]); ze = KACAD.f(np.c_[x, se])-.005
    loft('Kisi_Kaca_Depan', [np.c_[x, sb-.03, zb-.045], np.c_[x, sb+.004, zb-.022], np.c_[x, sb+.018, zb-.018], np.c_[x, se-.02, ze-.018], np.c_[x, se, ze]], 'Plastik', sudut=50, tebal=.002)
