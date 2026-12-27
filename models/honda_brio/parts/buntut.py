"""Bagian belakang: pintu bagasi, kaca belakang, bumper belakang, pelindung bawah hitam."""
from .bentuk import *
from .muka import J, sb, pchip_
from .bentuk import tembus
from .tambal import loft
_c = P((0, 2.918, 1.034), (0, 2.934, .96), (0, 2.948, .89), (0, 2.960, .81), (0, 2.965, .75), (0, 2.963, .705), (0, 2.957, .664))
def _cer(Q): Q = np.atleast_2d(Q); return np.vstack([Q, Q[np.abs(Q[:, 0]) > .02]*[-1, 1, 1]])
MBG = Licin((0, 1, .15), np.vstack([BAG[::4], KCT[14::4], _c]), d=4, halus=np.r_[np.full(len(BAG[::4])+len(KCT[14::4]), .006), np.full(len(_c), .15)], genap=True); _kc = jatuh(MBG, KCT[14:]); KCT = np.vstack([KCT[:14]+np.linspace(0, 1, 14)[:, None]*(_kc[0]-KCT[14]), _kc]); KCT[-1, 0] = 0
_kt = P((0, 2.632, 1.330), (.3, 2.612, 1.322), (.5, 2.570, 1.305), (.57, 2.535, 1.295)); GLS = P(SPK[-1], U_['spB'], KCT[0])
MKB = Licin((0, .75, .7), np.vstack([KCT[::4], _kt, GLS]), d=3, halus=.006, genap=True)
TLB = halusi(P(U_['tlI'], (.53, 2.902, .757), (.62, 2.853, .771), (.69, 2.803, .789), U_['tlS']), 30)
DA = halusi(P(U_['dO'], (.655, 2.907, .365), (.612, 2.932, .418), U_['d1'], (.45, 2.968, .458), U_['d2'], U_['d3']), 40); DW = halusi(P((.795, 2.742, .322), (.766, 2.80, .306), (.725, 2.855, .303), U_['dO']), 14)
OU = halusi(P(U_['d3'], (.334, 2.966, .505), (.303, 2.975, .562), (.270, 2.979, .588), (.235, 2.981, .592), (.12, 2.985, .589), (0, 2.986, .587)), 40); IN = halusi(P(U_['d3'], (.318, 2.950, .503), (.283, 2.950, .550), (.255, 2.949, .567), (.225, 2.950, .570), (.12, 2.954, .568), (0, 2.955, .567)), 40)
DB = licin(K('dkB'), 1, 40); DB[0] = U_['d3']; DB[-1, 0] = 0
def pintu_bagasi():
    b = BAG.copy(); i = np.abs(b[:, 2]-U_['gg'][2]).argmin(); kc = KCT[KCT[:, 0] < U_['gg'][0]+.004]; b[0] = kc[0]; q = jatuh(MBG, b); q[0] = kc[0]; q[-1, 0] = 0
    tg = jatuh(MBG, np.linspace(q[-1], kc[-1], 26)[1:-1]); tg[:, 0] = 0      # garis tengah mengikuti permukaan, bukan tali lurus
    kulit('Pintu_Bagasi', [dict(k=[q, np.vstack([q[-1:], tg, kc[-1:]]), kc[::-1]], M=MBG)], 'Cat', h=.024, r=.0022, celah=.0016, sisip=.014)
def kaca_belakang():
    L = np.vstack([KCT[::-1], GLS[::-1][1:], _kt[::-1][1:]]); L[0, 0] = 0; q = MKB.ke(L); m = MKB.ke(L*[-1, 1, 1])[::-1][1:-1]; G = np.vstack([q, m]); lembar('Kaca_Belakang', MKB, G, mat='Kaca', h=.05, r=.001, celah=.003, naik=-.003, cermin=False, sisip=.004); c = (G.min(0)+G.max(0))/2; lembar('Kaca_Belakang_Frit', MKB, G, [c+(G-c)*[.895, .84]], mat='Frit', h=.03, r=0, celah=.004, naik=-.0052, cermin=False, sisip=.002)
MBB = MPL = None
def bumper_belakang():
    bg = BAG[BAG[:, 2] < U_['tlI'][2]+.001]; bg = jatuh(MBG, bg); tl = TLB.copy(); tl[0] = bg[0]; ta = P((.094, 2.966, bg[np.abs(bg[:, 0]-.10).argmin(), 2]), (.080, 2.972, .634), (.066, 2.974, .627), (0, 2.975, .626)); bg = np.vstack([bg[bg[:, 0] > .10], ta]); sm = di_sisi(SEMB); sm[0] = tl[-1]
    ar = di_sisi(ARB); ar = ar[ar[:, 1] > 2.45]; ar = ar[ar[:, 1].argsort()] if 0 else ar; ar = ar[(ar[:, 2] < sm[-1, 2]-.004) & (ar[:, 2] > .34)]; ar = ar[ar[:, 2].argsort()[::-1]]
    ket = np.vstack([tl[::4], sm[::4], ar[::4], DW[::4], DA[::4], bg[::5], OU[::5]]); lun = P((.790, 2.70, .66), (.770, 2.765, .62), (.735, 2.830, .62), (.66, 2.890, .62), (.55, 2.932, .625), (.42, 2.960, .625), U_['sr'], (.75, 2.835, .50), (.70, 2.875, .45), (.60, 2.935, .50), (.45, 2.968, .53), (.10, 2.990, .62), (.66, 2.898, .70), (.55, 2.930, .71))
    _q, _h = gab((tl[::3], 2e-3), (sm[::2], 3e-4), (ar[::4], 1e-3), (DW[::4], 4e-3), (DA[::4], 4e-3), (bg[::5], 2e-3), (OU[::5], 4e-3), (lun, .02), (P((-.1, 2.990, .62), (-.12, 2.985, .589), (-.12, 2.975, .64)), 6e-3))
    global MBB; M = MBB = Licin((.62, .78, .05), _q, d=4, halus=_h); tl, DWj, DAj, OUj, bg = (jatuh(M, L) for L in (tl, DW, DA, OU, bg)); DW[:], DA[:], OU[:] = DWj, DAj, OUj; DA[0] = DW[-1]; OU[0] = DA[-1]; OU[-1, 0] = bg[-1, 0] = 0; IN[0] = DB[0] = OU[0]
    kulit('Bumper_Belakang', [dict(k=[tl, sm, np.vstack([sm[-1:], ar, DW[:1]]), DW, DA, OU, J(OU, bg[-1:]), bg[::-1]], M=M), dict(k=[IN, J(IN, OU[::-1]), OU[::-1]], n=(0, .7, -.6), halus=1e-6), dict(k=[DB, J(DB, IN[::-1]), IN[::-1]], n=(0, 1, .2), halus=1e-6)], 'Cat', h=.022, r=.0022, celah=.0012, sisip=.014)
TE = halusi(P((0, 2.805, 1.3725), (.12, 2.804, 1.3730), (.24, 2.799, 1.3730), (.335, 2.791, 1.3710), (.38, 2.791, 1.3655), (.42, 2.783, 1.3530), (.45, 2.767, 1.3370), (.473, 2.742, 1.3170), (.484, 2.718, 1.2980)), 70)      # tepi belakang spoiler (F4, F8, F9)
def spoiler():
    """Spoiler atap: permukaan atas dari tepi belakang atap ke ujung, bibir tebal 4 cm, sirip samping turun ke kaca, lampu rem LED di bibir."""
    atp = ATAPB[ATAPB[:, 0].argsort()]; atp = atp[atp[:, 0] < SPK[0, 0]-.004]; atp[:, 2] = zatap(atp[:, 0], atp[:, 1]); atp[0, 0] = 0; sm = np.vstack([SPK, halusi(P(SPK[-1], GLS[1]), 6)[1:]]); fn = halusi(P(GLS[1], (.572, 2.654, 1.218), (.527, 2.692, 1.260), TE[-1]), 14)
    kulit('Spoiler', [dict(k=[TE[::-1], np.vstack([TE[:1], atp[:1]]), atp, np.vstack([atp[-1:], sm]), fn], n=(.45, .45, .75), halus=2e-5)], 'Cat', h=.022, r=.002, celah=.0012, sisip=.010)
    L = np.vstack([TE, fn[::-1][1:]]); n = len(L); u = np.r_[np.zeros(len(TE)), np.linspace(0, 1, len(fn))[1:]]; tb = np.interp(L[:, 0], [0, .33, .42, .484, .595], [.040, .040, .036, .022, .004]); ds = np.c_[-np.interp(L[:, 0], [.38, .484, .595], [0, .55, .8]), -np.interp(L[:, 0], [0, .38, .595], [.10, .15, .3])]; ds = np.c_[ds, -np.ones(n)]; dl = np.interp(L[:, 0], [0, .484, .595], [1, 1, .1])[:, None]
    alas = np.c_[np.minimum(L[:, 0], .552), np.interp(L[:, 0], [0, .3, .5, .595], [2.640, 2.625, 2.585, 2.60]), np.interp(L[:, 0], [0, .3, .5, .595], [1.334, 1.328, 1.300, 1.195])]
    a = L-[0, .0008, .0006]; q = lambda k, e: L+ds*(tb*k)[:, None]+np.c_[np.zeros(n), np.full(n, e), np.zeros(n)]*dl; loft('Spoiler_Bibir', [a, q(.05, .0010), q(.5, .0004), q(.90, -.0010), q(1.0, -.006), q(1.02, -.016), (q(1.02, -.016)*.35+alas*.65), alas], 'Cat', cermin=True, sudut=48)
    # lampu rem ketiga: F8 kolom 435-670, baris 87-100
    from .bidang import duri; from mathutils import Vector; from .common import HALF_WB; from .tempel import lingkar
    X = lambda a, b, n=0.: Vector((a, HALF_WB-(np.interp(abs(a), TE[:, 0], TE[:, 1])-.0035+b*.10+n), 1.3445+b)); r_ = lambda w, h, n=16: [(x, -h) for x in np.linspace(-w, w, n)]+[(x, h) for x in np.linspace(w-.008, -w+.008, n)]
    duri('Lampu_Rem_Tiga_Rumah', X, r_(.232, .0125), 'Hitam_Kilap', -.012, .0040, .0015); duri('Lampu_Rem_Tiga_Lensa', X, r_(.222, .0085), 'Merah_Kaca', -.002, .0062, .0015)
    for i in range(12): duri(f'Lampu_Rem_Tiga_LED_{i+1}', X, lingkar(-.198+i*.036, 0, .0045, 12), 'LED_Merah', .0, .0045, .0006)
BO = halusi(P(U_['dO'], (.655, 2.878, .275), (.60, 2.870, .252), (.53, 2.875, .245), (.42, 2.915, .270), (.29, 2.945, .301), (.16, 2.975, .322), (0, 2.985, .335)), 60)
def pelindung():
    """Pelindung bawah hitam dengan empat sirip."""
    at = sb(DA, DB); at[-1, 0] = 0; h = lambda L, d: L+[0, d, 0]; tb = P((.60, 2.925, .33), (.50, 2.945, .35), (.40, 2.965, .37), (.28, 2.980, .365), (.15, 2.995, .368), (0, 3.002, .372))
    global MPL; M = MPL = Miring((.1, 1, -.1), _cer(np.vstack([at[::4], BO[::4], tb])), halus=1e-4)
    kulit('Pelindung_Belakang', [dict(k=[BO, J(BO, at[-1:]), at[::-1]], M=M)], 'Plastik', h=.022, r=.003, celah=.0, sisip=.03)
    for i, x in enumerate((.08, .24)):
        z0 = np.interp(x, BO[::-1, 0], BO[::-1, 2]); s0 = np.interp(x, BO[::-1, 0], BO[::-1, 1]); loft(f'Sirip_Belakang_{i+1}', [[(x+a, s0-.20, z0-.012), (x+a, s0-.17, z0-.040), (x+a, s0-.03, z0-.034), (x+a, s0+.004, z0+.002), (x+a, s0+.006, z0+.05)] for a in (-.005, .005)], 'Plastik', cermin=True, sudut=30, tutup=True, ujung=(True, True))
