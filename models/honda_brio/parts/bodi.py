"""Panel bodi: pintu, spatbor, sisi atas dan pilar C satu lembar, atap hitam, kap, kaca depan."""
from .bentuk import *
from .tambal import loft
from .dasar import satu_sisi
sz = lambda Q: [tuple(p) for p in np.asarray(Q)[:, 1:3]]
def _off(Q, d):
    Q = np.array(Q, float); Q = Q[np.r_[True, np.linalg.norm(np.diff(Q, axis=0), axis=1) > 1e-6]]; t = np.gradient(Q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; return Q+np.c_[t[:, 1], -t[:, 0]]*d
def potong(L, a=None, b=None, k=1):
    """Potong garis pada koordinat k dari a ke b (titik ujung tepat)."""
    L = np.asarray(L, float); t = L[:, k]; L, t = (L, t) if t[-1] > t[0] else (L[::-1], t[::-1]); lo = t[0] if a is None else min(a, b if b is not None else t[-1]); hi = t[-1] if b is None else max(a if a is not None else t[0], b)
    u = np.r_[lo, t[(t > lo+1e-4) & (t < hi-1e-4)], hi]; o = np.stack([np.interp(u, t, L[:, j]) for j in range(3)], 1); return o if (a is None or b is None or b > a) else o[::-1]
def dekat(L, p): return int(np.linalg.norm(np.asarray(L)[:, -2:]-np.asarray(p)[-2:], axis=1).argmin())
BARIS = [_off(L[:, 1:], d) for L in (GARA, GARB, GARC) for d in (-.014, -.006, 0, .006, .014)]
SISI.tambah.append(cekungan) if cekungan not in SISI.tambah else None
BARIS = BARIS+CEK_BARIS
KW = dict(mat='Cat', h=.022, celah=.0019, r=.0022, sisip=.012, baris=BARIS)
KLW = KELW[:, 1:]; SBT = 1.462                                                         # celah pilar B di garis jendela
_kd = np.linspace(.36, SBT, 30); _kz = np.poly1d(np.polyfit(KLW[(KLW[:, 0] > .5) & (KLW[:, 0] < 1.46), 0], KLW[(KLW[:, 0] > .5) & (KLW[:, 0] < 1.46), 1], 2))
KWD = np.c_[_kd, _kz(_kd)]; KWB = licin(np.c_[np.zeros(len(KLW[KLW[:, 0] > 1.47])), KLW[KLW[:, 0] > 1.47]], 1, 40)[:, 1:]; KWB[0] = (SBT, _kz(SBT))
def pintu():
    PA, PB, PC = PINA[:, 1:], PINB[:, 1:], PINC[:, 1:]; bw = BAWAH[:, 1:]
    lembar('Pintu_Depan_Kulit', SISI, np.vstack([KWD[KWD[:, 0] > PA[0, 0]-.005], PB[PB[:, 1] < KWD[-1, 1]-.006], bw[(bw[:, 0] > PA[-1, 0]+.012) & (bw[:, 0] < PB[-1, 0]-.01)][np.argsort(bw[(bw[:, 0] > PA[-1, 0]+.012) & (bw[:, 0] < PB[-1, 0]-.01)][:, 0])][::-1], PA[::-1][:-1]]), **KW)
    b2 = bw[(bw[:, 0] > PB[-1, 0]+.01) & (bw[:, 0] < PC[-1, 0]-.01)]; b2 = b2[b2[:, 0].argsort()]; kr = KELR[:, 1:]; e = KWB[-1]
    lembar('Pintu_Belakang_Kulit', SISI, np.vstack([KWB, PC[PC[:, 1] < min(e[1], PC[0, 1])+.02], b2[::-1], PB[PB[:, 1] < KWB[0, 1]-.006][::-1]]), **KW)
def spatbor():
    sm = SEMD; ar = ARD; ar = ar[~((ar[:, 1] > 0) & (ar[:, 2] < ZF))]; k = dekat(ar, sm[-1]); kf = KELF[(KELF[:, 1] < .38) & (KELF[:, 1] > .21)]; kf = kf[kf[:, 1].argsort()]; pa = _pa_()
    dp = P(HOC, (.700, .235, 1.000)); a0 = np.vstack([dp, P((.716, .272, .984)), KELF[np.abs(KELF[:, 1]-.315).argmin()][None]]); kf = kf[kf[:, 1] < .312][::-1]
    e = np.vstack([kf[-1:], P((.800, .222, .866), (.795, .30, .866)), pa[:1]]); j = np.abs(ar[:, 2]-.312).argmin() if 0 else -1; bw = np.vstack([pa[-1:], ar[-1:]]); tp = LPO[LPO[:, 1] <= TIP[1]+1e-6]
    kulit('Spatbor_Depan', [dict(k=[KAP, a0, np.vstack([a0[-1:], kf]), e, pa, bw, ar[k:][::-1], np.vstack([ar[k:k+1], sm[::-1]]), np.vstack([sm[:1], LPO]), np.vstack([LPO[-1:], KAP[:1]])], M=MSF)], 'Cat', h=.022, sisip=.010)
ZF = .3275                                                                              # batas bawah spatbor: di sini pelapis ambang mulai (F9)
def _pa_(): L = di_sisi(PINA); return L[L[:, 2] > ZF]
GB = halusi(P((0, 2.443, .985), (0, 2.50, .978), (0, 2.555, .974), (0, U_['tlF'][1], U_['tlF'][2])), 20)
def bodi_samping():
    pc = di_sisi(PINC); i = np.abs(pc[:, 2]-.985).argmin(); gb = GB.copy(); gb[:, 0] = SISI.f(gb[:, 1:]); gb[0] = pc[i]; gb[-1] = U_['tlF']; ua = UJ = np.vstack([PARL[:1]*0+KACAS[0]])
    rel = PARL[(PARL[:, 1] > .92)]; rel = rel[rel[:, 1] < SPK[0, 1]-.004]; kr = KELR[::-1]; pct = pc[:i+1]; kw = np.vstack([KELR[:1], pct[:1]]); kt = KELT[::-1]; kf = KELF[KELF[:, 1] > .316][::-1]; kf0 = KELF[np.abs(KELF[:, 1]-.315).argmin()][None]
    lt = halusi(P(U_['tlF'], (.690, 2.715, 1.000), (.615, 2.80, .994), U_['tlU']), 16); sp = np.vstack([SPK, halusi(P(SPK[-1], U_['spB'], KCT[0]), 8)[1:]]); kc = KCT[KCT[:, 0] > U_['gg'][0]+.002]; bg = BAG[BAG[:, 2] > U_['tlU'][2]+.003]
    a0 = P(kf0[0], (.716, .272, .984), (.702, .262, .998), KACAS[-1])
    kl = np.vstack([kf0, KELF[KELF[:, 1] > .32][KELF[KELF[:, 1] > .32][:, 1].argsort()], (lambda t: t[t[:, 1] < KELR[:, 1].min()-.012])(KELT[KELT[:, 1].argsort()][2:-2]), KELR[KELR[:, 1].argsort()], pct[:1]]); kl = kl[np.r_[True, np.linalg.norm(np.diff(kl, axis=0), axis=1) > .004]]
    F1 = [kl[::-1], a0, KACAS[::-1], np.vstack([KACAS[:1], rel]), np.vstack([rel[-1:], sp]), kc, np.vstack([kc[-1:], bg]), np.vstack([bg[-1:], lt[::-1]]), gb[::-1], pct[::-1]]
    ar = ARB[::-1] if ARB[0, 1] > ARB[-1, 1] else ARB; k = dekat(ar, PINC[-1]); lo = halusi(P(U_['tlF'], (.763, 2.68, .905), U_['tlS']), 12); sb = di_sisi(SEMB); sb[0] = lo[-1]; j = dekat(ar, sb[-1])
    F2 = [gb, lo, sb, np.vstack([sb[-1:], di_sisi(ar[k+1:j])[::-1], pc[-1:]]), pc[i:][::-1]]
    br = [np.c_[np.zeros(len(b)), b] for b in BARIS[5:10]]
    kulit('Bodi_Samping', [dict(k=F1, M=MT), dict(k=F2, M=SISI, baris=br)], 'Cat', h=.022, sisip=.008)
def atap():
    e = PARL[(PARL[:, 1] > .905) & (PARL[:, 1] < 2.49)]; dp = ATAPD[ATAPD[:, 0] < .53]; bl = ATAPB[ATAPB[:, 0] < .43]; dp = dp[dp[:, 0].argsort()]; bl = bl[bl[:, 0].argsort()[::-1]]
    q = np.vstack([dp[:, :2], e[:, :2], bl[:, :2]]); lembar('Atap', ATAP, np.vstack([q, (q*[-1, 1])[::-1][1:-1]]), mat='Cat_Hitam', h=.05, r=.002, celah=.0015, cermin=False, sisip=.012)
def kap():
    f = KAPF[KAPF[:, 0].argsort()]; f[0, 0] = 0; k = KAP; b = KAPB[KAPB[:, 0].argsort()[::-1]]; b[-1, 0] = 0; q = np.vstack([f[:, :2], TIP[None, :2]*[1.004, 1], k[::2, :2], b[1:, :2]])
    lembar('Kap_Mesin', KAPM, np.vstack([q, (q*[-1, 1])[::-1][1:-1]]), mat='Cat', h=.030, r=.0025, celah=.0018, cermin=False, sisip=.014)
def kaca():
    s = KACAS[::-1]; at = ATAPD[ATAPD[:, 0] < .53]; at = at[at[:, 0].argsort()[::-1]]; q = np.vstack([[(0, .150), (.3, .155), (.55, .185), (.665, .235)], s[2:, :2]-[.003, 0], at[:, :2]+[0, .001]]); q[-1, 0] = 0
    G = np.vstack([q, (q*[-1, 1])[::-1][1:-1]]); lembar('Kaca_Depan', KACAD, G, mat='Kaca_Depan', h=.05, r=.001, cermin=False, naik=-.004, sisip=.004)
    c = (G.min(0)+G.max(0))/2+[0, .006]; lembar('Kaca_Depan_Frit', KACAD, G, [c+(G-c)*[.945, .90]], mat='Frit', h=.03, r=0, celah=.001, cermin=False, naik=-.0062, sisip=.002)
def cowl():
    x = np.linspace(-.66, .66, 50); a = np.abs(x); sb = np.interp(a, KAPB[::-1, 0], KAPB[::-1, 1]) if KAPB[0, 0] > KAPB[-1, 0] else np.interp(a, KAPB[:, 0], KAPB[:, 1]); zb = KAPM.f(np.c_[x, sb]); se = np.interp(a, [0, .3, .55, .66], [.175, .182, .212, .262]); ze = KACAD.f(np.c_[x, se])-.005
    loft('Kisi_Kaca_Depan', [np.c_[x, sb-.03, zb-.045], np.c_[x, sb+.004, zb-.022], np.c_[x, sb+.018, zb-.018], np.c_[x, se-.02, ze-.018], np.c_[x, se, ze]], 'Plastik', sudut=50, tebal=.002)
