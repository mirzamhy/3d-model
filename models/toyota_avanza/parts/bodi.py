"""Panel bodi luar: pintu, spatbor, panel belakang, atap, kap, kaca."""
from .bentuk import *
from .tambal import panel, halus, loft, sambung, pot, garis, tetap, coons
from . import common
sz = lambda P: [tuple(p) for p in np.asarray(P)[:, 1:3]]
xs = lambda P: [tuple(p) for p in np.asarray(P)[:, 0:2]]
S5 = lambda s: ke(SISI, s)[:, 1:]
K5 = lambda s: ke(KACA, s, x0=.65)[:, 1:]
PA = np.vstack([[(.430, 1.071)], S5('346,431 347.4,440 348.4,449 347.4,462 346.6,476 347.4,495 348.4,515 349.6,533 351.4,551 353.6,568')])
PB = np.vstack([[(1.532, 1.116)], S5('627,405 625,416 625.2,428 625.6,440 624.6,460 623.8,479 624.4,530 625.8,562')])
PC = np.vstack([[(2.584, 1.151)], S5('904,390.5 907.5,396 910.4,404 910.4,416 909.4,428 907.8,440 905.5,452 902.8,465 899.5,477.5 892,486.5 884,492.5 875.5,498.5 867,505.8 859,513.5 852.6,521.5 847,530 842,541.5 838,554 835.6,564')])
def _bwh(a, b): t = np.linspace(a, b, 8); return np.c_[t, np.interp(t, BAWAH[:, 1], BAWAH[:, 2])]
def _sabuk(a, b, n=10): t = np.linspace(a, b, n); return np.c_[t, np.interp(t, SABUK[:, 1], SABUK[:, 2])]
LIPAT = [BAHU[:, 1:]]
def _pinggir(A, d): return [tuple(p) for p in _off(A[:, 1:], d)]
def _off(P, d):
    P = np.array(P); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; return P+np.c_[t[:, 1], -t[:, 0]]*d
def _cek():
    from .jendela import cekungan, baris_cekungan
    if cekungan not in SISI.tambah: SISI.tambah.append(cekungan)
    return baris_cekungan()
BARIS = LIPAT+[_off(BAHU[:, 1:], d) for d in (-.011, -.0045, .0045, .011)]+[_off(np.c_[LB][:0] if 0 else np.c_[LB[0], LB[1]], d) for d in (-.012, -.005, 0, .006)]+[np.c_[LC[0], LC[1]+d] for d in (0, .02)]+[_off(halusi(A[:, 1:], 40), -d) for A in (ARD, ARB) for d in (.040, .051, .062)]
def sisi():
    bc = _cek(); from .alat import lingkar
    arD, arB = halusi(ARD[:, 1:], 40), halusi(ARB[:, 1:], 40)
    kw = dict(mat='Cat', h=.022, celah=.0019, r=.0022, sisip=.012, baris=BARIS+bc)
    # pintu depan, pintu belakang
    def sudut(P, q, n): return P
    dA = np.vstack([PA, S5('356.5,584 360,594 368,599.7')]); dB = np.vstack([PB, S5('626.8,582')])
    lembar('Pintu_Depan_Kulit', SISI, np.vstack([dA, _bwh(dA[-1, 0]+.03, dB[-1, 0]-.015), dB[::-1], _sabuk(1.525, .44)]), **kw)
    dC = np.vstack([PC, S5('831.5,579 826,587 814,591')])
    lembar('Pintu_Belakang_Kulit', SISI, np.vstack([PB, S5('626.8,582'), _bwh(dB[-1, 0]+.015, dC[-1, 0]-.03), dC[::-1], _sabuk(2.575, 1.54)]), **kw)
    # spatbor depan: garis kap, cowl, dudukan pilar A, sudut segitiga, garis pintu, lengkung roda, sambungan bumper
    kapk = halusi(J_['kap'][~np.isnan(J_['kap'][:, 0])][:, 1:], 24); kapk = kapk[(kapk[:, 0] > -.40) & (kapk[:, 0] < .03)]
    semD = halusi(J_['semD'][:, 1:], 14); i = np.argmin(np.linalg.norm(arD-semD[-1], axis=1))
    lembar('Spatbor_Depan', SISI, np.vstack([[(-.409, .945)], kapk, [(.071, 1.079), (.13, 1.108), (.24, 1.165), (.357, 1.224), (.405, 1.165), (.352, 1.115), (.300, 1.066), (.315, 1.059)], [(.36, 1.065), (.424, 1.070)], dA, S5('364,603 345,606'), arD[::-1][1:-i], semD[::-1], [(-.409, .870)]]), **kw)
    # panel belakang: garis pintu C, sabuk, tepi pintu bagasi, tepi lampu, sambungan bumper, lengkung roda
    semB = halusi(J_['semB'][:, 1:], 16); k = np.argmin(np.linalg.norm(arB-semB[-1], axis=1))
    from .sudut import SDT, tepi
    xb, zb = np.array([(.6475, 1.200), (.650, 1.190), (.6545, 1.170), (.659, 1.153), (.6625, 1.139)]).T; bl = np.c_[tepi(xb, zb), zb]; xl = np.array([.668, .68, .69, .70, .71, .72]); zl = np.full(6, 1.1335); bl = np.vstack([bl, np.c_[tepi(xl, zl), zl], [(3.45, 1.1325)]])
    kw['baris'] = kw['baris']+[np.c_[tepi(np.full(8, x), z8), z8] for z8 in [np.linspace(1.135, 1.198, 8)] for x in (.672, .682, .692, .702, .712)]
    kontur = np.vstack([_sabuk(2.594, 3.404, 14)[:-1], bl, [(3.40, 1.131), (3.33, 1.124), (3.262, 1.110), (3.241, 1.095), (3.262, 1.080), (3.34, 1.046)], semB, arB[::-1][len(arB)-1-k+1:], S5('846,600'), dC[::-1]])
    satu_sisi(lembar('Panel_Belakang_L', SDT, kontur, [lingkar(2.910, .906, .0935, 72)], **kw), -1); satu_sisi(lembar('Panel_Belakang_R', SDT, kontur, **kw), 1)      # tutup bensin hanya di kiri
def _busur(A, Bq, t, naik, arah):
    """Penampang dari A ke B dengan lengkung naik ke arah."""
    t = np.linspace(0, 1, t)[:, None, None]; A, Bq = np.asarray(A), np.asarray(Bq); return A[None]*(1-t)+Bq[None]*t+4*t*(1-t)*np.asarray(naik)[None, :, None]*arah[None]
AKHIR = halusi(np.vstack([(.503, 3.27, 1.549), (.548, 3.215, 1.520), UKUR['PA'], (.606, 3.195, 1.426), (.621, 3.244, 1.381), (.635, 3.303, 1.315), UKUR['PB']]), 25)
def rangka_atap():
    """Pilar A, rel atap, dan pilar C sampai spoiler: dibentang dari parit atap / tepi kaca ke tepi jendela."""
    A = halusi(np.vstack([PS1, (PS1+WT)/2+[.004, 0, .004], REL]), 70)
    T = K5('341.5,384 349,379 357.4,371 365.5,363.5 381,350.5 400,336.5 430,320 460,303.5 490,292.4 520,287.6 580,285.5 640,284 700,283 790,284 838,286.4 856,290 868,293.5 904,295 934,301 970,314 1000,327.5 1030,342.5 1054,353.6')
    Tq = np.c_[KACA.f(T), T]; Tq[0] = PS2; Tb = halusi(np.vstack([Tq, UKUR['PB']]), 200)
    # pasangkan titik rel dengan titik jendela: bagian depan menurut s, belakang menurut panjang
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Tb, axis=0), axis=1))]; La = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))]
    kunci = [(PS1, PS2), (WT, None), ((.602, 1.20, 1.562), None), ((.590, 2.15, 1.581), None), ((.570, 2.80, 1.563), (.650, 2.95, 1.375)), ((.503, 3.27, 1.549), tuple(UKUR['PB']))]
    ka, kt = [], []
    for a, b in kunci:
        i = np.linalg.norm(A-np.array(a), axis=1).argmin(); q = np.array(b) if b is not None else np.array([.64, a[1]+(.03 if a[1] < 1 else .01), a[2]-.05]); j = np.linalg.norm(Tb-q, axis=1).argmin(); ka.append(La[i]); kt.append(L[j])
    lt = np.interp(La, ka, kt); T2 = np.stack([np.interp(lt, L, Tb[:, c]) for c in range(3)], 1)
    akhir = AKHIR
    naik = np.interp(A[:, 1], [.35, .85, 1.2, 2.2, 2.8, 3.27], [.010, .014, .012, .012, .016, .010]); ar = np.tile(np.array([.72, 0, .70]), (len(A), 1)); ar[:, 1] = -np.interp(A[:, 1], [.35, .85, 1.2], [.35, .3, 0]); G = _busur(A, T2, 25, naik, ar); O_ = G[:, -1].copy()
    # haluskan perpindahan ke tepi belakang
    ds_ = np.linalg.norm(np.diff(G, axis=1), axis=2)[:, ::-1]; ds_ = np.c_[np.zeros(len(G)), np.cumsum(ds_, 1)][:, ::-1]; G = G+(akhir-O_)[:, None]*(1-mulus(ds_/.50))[..., None]
    loft('Rangka_Atap', np.swapaxes(G, 0, 1), 'Cat', cermin=True, tebal=.0014, sudut=35)
    lembar('Atap', ATAP, np.vstack([xs(REL[:-2]), [(.548, 3.04)], [(.4, 3.075), (.2, 3.09), (0, 3.095)], [(-.2, 3.09), (-.4, 3.075), (-.548, 3.04)], [(-p[0], p[1]) for p in REL[:-2][::-1]], [(-.52, .868), (-.3, .905), (0, .925), (.3, .905), (.52, .868)]]), mat='Cat', h=.04, r=.002, celah=.0015, cermin=False, sisip=.010)
def cowl():
    """Kisi plastik hitam di antara kap dan kaca depan."""
    a = np.vstack([KCB[1:][::-1]*[-1, 1, 1], KCB]); a = halusi(a, 60); R = []
    bw = lambda x: np.interp(abs(x), [0, .3, .56, .68, .75], [.075, .062, .082, .108, .135])
    for t, dz in ((-.03, -.030), (0., -.014), (.25, -.010), (.55, -.006), (1., None)):
        q = a.copy(); q[:, 0] *= .985; sb = np.array([bw(x) for x in q[:, 0]]); q[:, 1] = a[:, 1]+(sb+.012-a[:, 1])*t
        zk = KACAD.f(np.c_[q[:, 0], sb+.012])-.006; q[:, 2] = (a[:, 2]+(dz or 0))*(1-max(t, 0))+zk*max(t, 0); R.append(q)
    loft('Kisi_Kaca_Depan', R, 'Plastik', sudut=50, tebal=.002)
def kap():
    lp = LIPK[:, :2]; b = [lp]+[_off(lp, d) for d in (-.012, -.005, .005, .012)]; b += [np.c_[-p[:, 0], p[:, 1]] for p in b]
    ka = [tuple(p) for p in KAP[(KAP[:, 1] > -.40)][::3, :2]]; ki = np.vstack([HKF[:, :2], HKS[1:, :2], ka, [(.752, -.03), (.722, .02)], KCB[::-1][1:, :2]])
    lembar('Kap_Mesin', KAPM, np.vstack([ki, [(-x, s) for x, s in ki[::-1][1:-1]]]), mat='Cat', h=.030, r=.0025, celah=.0019, cermin=False, baris=b, sisip=.014)
def kaca():
    ps = np.linspace((.708, .185), WT[:2]-[.004, .004], 6); at = [(.52, .860), (.3, .897), (0, .917)]; bw = [(.68, .10), (.56, .075), (.3, .055), (0, .068)]
    k = np.vstack([ps, at]); ki = np.vstack([bw[::-1], ps, at]); ki = np.vstack([ki, [(-x, s) for x, s in ki[::-1][1:-1]]])
    lembar('Kaca_Depan', KACAD, ki, mat='Kaca_Depan', h=.05, r=.001, cermin=False, naik=-.004, sisip=.004)
