"""Panel bodi HR-V: pintu, spatbor, sisi belakang + pilar, kap, hidung, atap, spoiler, bumper, pintu bagasi, kaca."""
from .bentuk import *
from .tambal import loft
from mathutils import Vector
from .common import HALF_WB
S_ = lambda L: jatuh(SISI, L)
SB = lambda *A: [jatuh(SISI, k) for q in rantai(*A) for k in pecah(q)]
def J(*A): return np.vstack([np.atleast_2d(np.asarray(a)[i]) for a, i in A])
def sb(a, b):
    """Garis penghubung dari ujung a ke awal b."""
    return np.vstack([np.atleast_2d(a)[-1:], np.atleast_2d(b)[:1]])
def rantai(*K):
    """Kurva berurutan: ujung tiap kurva ditarik tepat ke awal kurva berikutnya bila dekat, kalau jauh diberi garis penghubung."""
    K = [np.array(k, float) for k in K]; o = []
    for i, k in enumerate(K):
        n = K[(i+1) % len(K)]; o.append(k)
        d = np.linalg.norm(k[-1]-n[0])
        if d < 1e-9: continue
        if d < .012: k[-1] = n[0]
        else: o.append(np.vstack([k[-1:], n[:1]]))
    return o
KW = dict(mat='Cat', h=.022, r=.0022, celah=.0019, sisip=.012)
# simpul bersama
_a, _b, _c = PINA, PINB, PINC
iB = lambda s: int(np.abs(KELW[:, 1]-s).argmin())
KWD = KELW[(KELW[:, 1] > PINA[0, 1]+.02) & (KELW[:, 1] < PINB[0, 1]-.01)]; KWB = KELW[(KELW[:, 1] > PINB[0, 1]+.01) & (KELW[:, 1] < PINC[0, 1]-.01)]; KWR = KELW[KELW[:, 1] > PINC[0, 1]+.01]
_ar = ARB[ARB[:, 1].argsort()] if 0 else ARB; _ic = dekat(_ar, PINC[-1]); _is = dekat(_ar, SEMB[-1]); _ib = dekat(_ar, BAWAH[-1])
ARB1, ARB2, ARB3 = _ar[:_ic+1], _ar[_ic:_is+1], _ar[_is:]
_id = dekat(ARD, SEMD[-1]); ARD1, ARD2 = ARD[:_id+1], ARD[_id:]
def pintu():
    kulit('Pintu_Depan_Kulit', [dict(k=[k_ for k_ in SB(np.vstack([PINA[:1], KWD, PINB[:1]]), PINB, BAWAH[(BAWAH[:, 1] < PINB[-1, 1]-.01) & (BAWAH[:, 1] > PINA[-1, 1]+.01)][::-1], PINA[::-1])], M=SISI, baris=BARIS)], **KW)
    kulit('Pintu_Belakang_Kulit', [dict(k=[k_ for k_ in SB(np.vstack([PINB[:1], KWB, PINC[:1]]), PINC, ARB1[::-1], BAWAH[(BAWAH[:, 1] > PINB[-1, 1]+.01) & (BAWAH[:, 1] < ARB1[0, 1]-.01)][::-1], PINB[::-1])], M=SISI, baris=BARIS)], **KW)
KAPS = KAP[:dekat(KAP, U_['lpT'])+1]; KAPS[-1] = U_['lpT']; PIL = halusi(P(U_['pAt'], (.748, .42, 1.081), U_['hoK']), 10)
def spatbor(): kulit('Spatbor_Depan', [dict(k=[k_ for k_ in SB(KAPS, LPF, SEMD, ARD2, PINA[::-1], PIL, _sgr(), )], M=SISI, baris=BARIS)], **KW)
def _sgr(): return halusi(P(U_['hoK'], (.775, .262, 1.040), KAP[0]), 12)
def samping():
    par = PAR[(PAR[:, 1] > 1.10)]; par = np.vstack([KACAS[0], (.583, 1.00, 1.462), (.576, 1.05, 1.482), par[1:]]); par = licin(par, .5, 70)
    kt = KELT if KELT[0, 1] < KELT[-1, 1] else KELT[::-1]
    bt = [jatuh(SISI, np.array([(.65, a, 1.382+d) for a in np.linspace(2.30, 2.74, 60)])) for d in (0, .004, -.004)]
    kulit('Bodi_Samping', [dict(k=[k_ for k_ in SB(PINC, ARB2, SEMB[::-1], LTB, SUD[::-1], par[::-1], KACAS, PIL[::-1], kt, KWR[::-1])], M=SISI, baris=BARIS+bt), dict(k=rantai(S_(SUD), LTA, BAGA[::-1], SPS[::-1]), M=MSD)], **{**KW, 'sisip': .008}, dua=(lambda x, s, z: z-1.382 if s > 2.40 else 1., 'Cat_Hitam'))
def _cermin(nama, M, K, **kw):
    """Panel tengah: K = kurva separuh kanan mulai dari x=0 sampai kembali ke x=0, dijatuhkan ke medan M lalu dicerminkan."""
    q = np.vstack([np.asarray(k)[:-1] for k in K]+[np.asarray(K[-1])[-1:]]); q = M.ke(q) if hasattr(M, 'R') else q[:, :2]; q[0, 0] = q[-1, 0] = 0; m = np.c_[-q[:, 0], q[:, 1]][::-1][1:-1]
    lembar(nama, M, np.vstack([q, m]), **{**dict(mat='Cat', h=.030, r=.0022, celah=.0019, cermin=False, sisip=.012), **kw})
def kap():
    f = KAPF[KAPF[:, 0] < KAP[-1, 0]-.004]; _cermin('Kap_Mesin', KAPM, [np.vstack([f, KAP[-1:]]), KAP[::-1], _sgr()[::-1], KAPB[::-1]])
def hidung():
    f = KAPF[KAPF[:, 0] < LPN[0, 0]-.004] if LPN[0, 0] > LPN[-1, 0] else KAPF; _cermin('Hidung', MNOS, [NOS, LPN[::-1], np.vstack([LPN[:1], f[::-1]])], h=.02)
BLK_ = 2.600
def _kotak(x, s0, s1, r, bel=0.):
    """Persegi bersudut bulat (x, s) di atap; bel = lengkung tepi depan."""
    from .alat import bulat
    u = np.linspace(-1, 1, 15); return [tuple(p) for p in bulat([(x*a*(1-.0*a), s0+bel*a*a) for a in u]+[(x*a, s1) for a in u[::-1]], [r]+[0]*13+[r, r]+[0]*13+[r], 6)]
# atap panorama: dua kaca tetap berpalang di pilar B (letak dibaca dari foto interior; tepi luar mengikuti bingkai hitam)
KACA_ATAP = [_kotak(.475, 1.055, 2.285, .05, .022), _kotak(.475, 1.055, 1.750, .05, .022), _kotak(.475, 1.750, 2.285, .05), _kotak(.400, 1.150, 1.655, .05, .018), _kotak(.385, 1.840, 2.205, .06)]
def atap():
    e = PAR[(PAR[:, 1] > 1.02) & (PAR[:, 1] < SPS[0, 1]-.004)]; d = ATAPD[ATAPD[:, 0] < e[0, 0]-.01]; b = P((SPS[0, 0], SPS[0, 1], 0), (.40, 2.594, 0), (0, BLK_, 0)); _cermin('Atap', ATAP, [d, e, halusi(b, 14)], mat='Cat_Hitam', h=.05, sisip=.010, r=.002, lubang=[KACA_ATAP[0]])
    for nm, lb, bk in (('Depan', KACA_ATAP[1], KACA_ATAP[3]), ('Belakang', KACA_ATAP[2], KACA_ATAP[4])): lembar('Atap_Bingkai_Kaca_'+nm, ATAP, lb, [bk], mat='Hitam_Kilap', h=.05, r=.0014, celah=.0020, sisip=.006, cermin=False); lembar('Atap_Kaca_'+nm, ATAP, bk, mat='Asap', h=.05, r=0., sisip=0., naik=-.0002, cermin=False)
MSP = None
def spoiler():
    """Spoiler atap hitam: muka atas dari sambungan atap ke tepi melengkung, bibir setebal 16 mm, muka bawah ke kaca, sirip samping kilap, lampu rem ketiga."""
    s = SPS[:SJ+1]; b = halusi(P((SPS[0, 0], SPS[0, 1], 0), (.40, 2.594, 0), (0, BLK_, 0)), 14); b[:, 2] = ATAP.X(ATAP.ke(np.c_[b[:, :2], np.full(14, 1.5)]))[:, 2]; b2 = ATAP.X(ATAP.ke(b-[0, .05, 0])); b[0] = s[0]
    global MSP; q, h = gab((b, 4e-4), (b2, 4e-4), (TE[::2], 8e-4), (s[::3], 1e-3)); MSP = Licin((0, .25, 1), q, halus=h, genap=True, atas=(0, 1, 0)); _cermin('Spoiler', MSP, [b[::-1], s, TE[::-1]], mat='Cat_Hitam', h=.025, r=.0025, celah=.0008, sisip=.004)
    t = TE[:28]; t = np.vstack([t, TE[28:]]); n = len(t); u = np.linspace(0, 1, n); tb = np.interp(t[:, 0], [0, .40, .47, .52, .57], [.017, .017, .015, .008, .001]); m = np.gradient(t, axis=0); m = np.c_[-m[:, 1], m[:, 0]]*-1; m /= np.linalg.norm(m, axis=1)[:, None]; m = m*np.sign(m[:, 1:2]); K_ = lambda d, z: t+np.c_[m*np.reshape(np.broadcast_to(d, (n,)), (-1, 1)), -np.broadcast_to(z, (n,))]
    ks = np.interp(t[:, 0], [0, .3, .47, .57], [2.80, 2.79, 2.745, 2.70]); al = np.c_[t[:, 0]*.985, np.minimum(ks, t[:, 1]-.002), np.zeros(n)]; al[:, 2] = np.minimum(MKB.X(MKB.ke(np.c_[al[:, :2], np.full(n, 1.40)]))[:, 2]+.012, t[:, 2]-tb-.004); tg = K_(-.035, tb+.009); tg[:, 2] = np.maximum(tg[:, 2], al[:, 2]); i = t[:, 0] < .50
    loft('Spoiler_Bibir', [K_(-.003, .0016)[i], K_(-.0004, .0030)[i], K_(.0002, tb*.5)[i], K_(-.0012, tb-.0025)[i], K_(-.006, tb)[i], tg[i], al[i]], 'Cat_Hitam', cermin=True, sudut=42)
    # sirip samping: dari celah pilar ke tepi terang, lalu berbalik ke kaca
    a = SPS[SJ-1:dekat(SPS, SIR[-1])+1]; a = halusi(a, 40)+[-.0012, .0006, 0]; e = SIR; md = (a+e)/2+np.c_[np.full(40, .003), np.full(40, .004), np.full(40, .003)]*np.sin(np.linspace(0, np.pi, 40))[:, None]; w = np.linalg.norm(a-e, axis=1)[:, None]; dl = np.minimum(w*.35, .010)
    loft('Spoiler_Sirip', [a-[.002, 0, .010], a-[.0006, 0, .001], a*.5+md*.5+[.0006, .0008, .0006], md, md*.25+e*.75+[.0015, .002, .001], e, e-[.0045, .0005, .001], e-[.016, .006, .012]-dl*[1, 0, 0], e-[.022, .030, .020]-dl*[1, 0, 0]], 'Cat_Hitam', cermin=True, sudut=40)
    from .bidang import duri; X = lambda a_, b_, n_=0.: Vector((a_, HALF_WB-(np.interp(abs(a_), TE[:28, 0], TE[:28, 1])-.030+n_), np.interp(abs(a_), TE[:28, 0], TE[:28, 2])-.036+b_)); k = lambda w, h, n=16: [(x, -h) for x in np.linspace(-w, w, n)]+[(x, h) for x in np.linspace(w, -w, n)]
    duri('Lampu_Rem_Tiga_Rumah', X, k(.170, .0100), 'Hitam_Kilap', -.030, .0010, .0012); duri('Lampu_Rem_Tiga_Lensa', X, k(.162, .0062), 'Merah_Kaca', -.002, .0026, .0012)
def bumper():
    i = dekat(GRI, (.497, -.855, .735)); g = GRI[:i+1]; g = g[g[:, 0] > .012]; g = np.vstack([[0, g[0, 1], g[0, 2]], g]); bw = BWH[BWH[:, 0] > .012]; bw = np.vstack([[0, bw[0, 1], bw[0, 2]], bw]) if bw[0, 0] < bw[-1, 0] else np.vstack([[0, bw[-1, 1], bw[-1, 2]], bw[::-1]]); ld = LPD[LPD[:, 0] > .520]; gt = np.vstack([GRI[i], P((.496, -.845, .752), (.4940, -.837, .7640), (.475, -.839, .784), (.4565, -.841, .8035), (.4600, -.825, .8065), (.468, -.800, .8085), (.476, -.775, .8085), (.483, -.748, .807), (.493, -.732, .8015)), ld[-1]])
    kulit('Bumper_Depan', [dict(k=[jatuh(MBD, q) for q in rantai(SEMD, ARD1[::-1], bw[::-1], P(bw[0], g[0]), g, gt, ld[::-1])], M=MBD, baris=[jatuh(MBD, L[1:-1]+[0, 0, u]) for L in (LC1, LC2) for u in (-.0075, 0, .0075)])], **{**KW, 'sisip': .014})
    from .jendela import satu_sisi, cetak, Tp, lj_
    T = Tp(MBD, 'F3'); L = [tuple(q) for q in np.array(T.px([(1855+30.5*np.cos(t), 937+30.5*np.sin(t)) for t in np.linspace(0, 2*np.pi, 40, endpoint=False)]))]
    satu_sisi(cetak('Lubang_Derek', T, lj_(L, -.0018), 'Gelap', -.004, .0002, ab=True, h=.012, rt=.0001), 1); satu_sisi(lembar('Tutup_Derek', MBD, lj_(L, -.0002), mat='Cat', h=.012, r=.0012, sisip=.004, naik=.0010), 1)
def bumperb():
    lt = TLLS.copy(); lt[-1] = BAGB[-1]; bb = BBA
    kulit('Bumper_Belakang', [dict(k=[jatuh(MBB, q) for q in rantai(lt, BAGB[::-1], P(BAGB[0], BBA[0]), bb, ARB3[::-1], SEMB[::-1])], M=MBB)], **{**KW, 'sisip': .014})
def bagasi():
    tl = TLLT[TLLT[:, 0] < .604]; L = CERUK[:, [0, 2]]; T_ = np.gradient(L, axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]; N_ = np.c_[T_[:, 1], -T_[:, 0]]; br = [MBG.ke(np.c_[(L+N_*d)[:, 0]*c, CERUK[:, 1], (L+N_*d)[:, 1]]) for d in (-.0035, 0, .0028, .0057, .0085, .012) for c in (1, -1)]; _cermin('Pintu_Bagasi_Bawah', MBG, [BAGB, tl[::-1]], h=.022, baris=br); bg = BAGA[BAGA[:, 2] < KCB[KCB[:, 0] < .607][-1, 2]]; k = KCB[KCB[:, 0] < .600]; t = TLA[TLA[:, 0] < .600]
    _cermin('Pintu_Bagasi_Atas', MDK, [t, bg[::-1], k[::-1]], h=.022)
def kaca():
    s = KACAS[::-1]; at = ATAPD[ATAPD[:, 0] < s[-1, 0]-.01]; b = P((0, .110, 1.075), (.3, .118, 1.075), (.55, .200, 1.072), (.70, .300, 1.066)); K = [halusi(b, 20), np.vstack([b[-1:], s]), at[::-1]]
    _cermin('Kaca_Depan', KACAD, K, mat='Kaca_Depan', h=.05, r=.001, naik=-.004, sisip=.004)
    g = SPS[SPS[:, 2] < 1.385]; e = P((g[0, 0]-.02, 2.700, 1.39), (.46, 2.735, 1.40), (.30, 2.768, 1.41), (.15, 2.780, 1.41), (0, 2.785, 1.41)); L = [KCB[KCB[:, 0] < .60], BAGA[BAGA[:, 2] > 1.170][::-1], g[::-1], halusi(e, 24)]; _cermin('Kaca_Belakang', MKB, L, mat='Kaca', h=.05, r=.001, celah=.003, naik=-.003, sisip=.004)
    q = MKB.ke(np.vstack([k[:-1] for k in L]+[L[-1][-1:]])); G = np.vstack([q, (q*[-1, 1])[::-1][1:-1]]); d = P((0, 3.185), (.20, 3.180), (.36, 3.150), (.44, 3.09), (.475, 3.02), (.480, 2.95), (.462, 2.89), (.42, 2.845), (.30, 2.83), (0, 2.838)); d = halusi(np.c_[d, 0*d[:, 0]+1.2], 70); d = np.vstack([d, (d*[-1, 1, 1])[::-1][1:-1]])
    for _ in range(12): d[:, 2] = MKB.X(MKB.ke(d))[:, 2]
    lembar('Kaca_Belakang_Frit', MKB, G, [MKB.ke(d)], mat='Frit', h=.03, r=0, celah=.004, naik=-.0052, cermin=False, sisip=.002)
