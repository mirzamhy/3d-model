"""Kaca samping dengan bingkai pintu sewarna bodi, pilar hitam, gagang, tutup bensin, spion, antena, pelapis ambang. Kontur dari foto samping F9."""
from .bentuk import *
from .bodi import BARIS, _off, ZF
from .dasar import satu_sisi
from .alat import _luas, _geser
from .tambal import loft
from .tempel import *
_ccw = lambda P: (lambda Q: Q if _luas(Q) > 0 else Q[::-1])([tuple(p) for p in P])
S9 = lambda uv, x=.8: ke(SISI, uv, 'F9', x0=x)[:, 1:]
KD = '945,121.5 972,102 1000,84 1025,68.5 1050,54.5 1075,42 1100,31 1125,22.5 1150,17.5 1185,13.5 1220,11.5 1255,10.5 1279,10.5 1282,60 1285,120 1288,193.5 1240,198.5 1200,204 1150,211 1100,219.5 1060,228 1018,238.5 980,247 938,254'
KB = '1328,10.5 1350,11 1380,13 1410,16 1440,20 1470,26.5 1500,35 1525,45 1551,58 1556,80 1561,108 1565.5,132 1562,140 1552,149 1538,155 1510,161.5 1480,167 1440,173.5 1400,180 1345,188.5 1339,130 1333,70'
KQ = '1561,66 1580,75 1603,89 1591,106 1575,127.5 1571,122 1566,95'
def kaca():
    T = Tp(MJ); dk = lambda L: [tuple(p) for p in MJ.ke(L)]; c = lambda n, uv, m, a, b, **k: cetak(n, T, uv, m, a, b, h=.035, **k)
    kf = KELF[KELF[:, 1] > .24]; kt = KELT[KELT[:, 1].argsort()]; kr = KELR[KELR[:, 1].argsort()]; kt = kt[(kt[:, 1] > kf[-1, 1]+.01) & (kt[:, 1] < kr[0, 1]-.01)]; kw = KELW[KELW[:, 1].argsort()]; kw = kw[(kw[:, 1] > .27) & (kw[:, 1] < kr[-1, 1]-.004)]
    D = _ccw(dk(np.vstack([kf, kt, kr, kw[::-1]]))); rq = lambda q: np.array(rapat([tuple(v) for v in r(q)], 12.)); g = [_ccw(rapat(T.px(rq(q)), .03)) for q in (KD, KB, KQ)]
    c('Bingkai_Jendela', _ccw(_geser(D, -.003)), 'Hitam_Kilap', -.018, -.0085, rt=.0005, ab=True, lubang=g)
    for n, q in zip(('Pintu_Depan', 'Pintu_Belakang', 'Seperempat'), g): cetak('Kaca_'+n, T, _geser(q, -.005), 'Kaca', -.0165, -.0125, rt=.0005, ab=True, h=.03)
    # bingkai pintu sewarna bodi mengikuti lengkung atap
# strip belakang dihitung dari garis bukaan sendiri: sinar foto samping terlalu sejajar atap di daerah ini
    def strip(L, s0, s1, w):
        A = np.array(dk(L)); A = A[(A[:, 0] > s0) & (A[:, 0] < s1)]; A = A[A[:, 0].argsort()]; A = halusi(np.c_[A, 0*A[:, 0]], 80)[:, :2]; t = np.gradient(A, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; m = np.c_[t[:, 1], -t[:, 0]]; w = np.interp(A[:, 0], *w)[:, None]
        return lambda a, b, k=slice(None): _ccw([tuple(v) for v in np.vstack([(A+m*a)[k], (A+m*b)[k][::-1]])]), w, A[:, 0]
    pd_, wd, sd = strip(np.vstack([kf, kt]), .612, 1.496, ([.6, .9, 1.5], [.0200, .0235, .0245])); pb_, wb, sb = strip(np.vstack([kr, kt]), 1.512, 2.262, ([1.5, 2.0, 2.262], [.0245, .0235, .0150]))
    c('Bingkai_Pintu_Depan', pd_(.0042, wd), 'Cat', -.016, -.0022, rt=.0022, ab=True); c('Bingkai_Pintu_Belakang', pb_(.0042, wb), 'Cat', -.016, -.0022, rt=.0022, ab=True)
    c('Karet_Kaca_Depan', pd_(wd+.0006, wd+.0070, sd < 1.425), 'Karet', -.014, -.0048, rt=.0018, ab=True); c('Karet_Kaca_Belakang', pb_(wb+.0006, wb+.0070, sb > 1.605), 'Karet', -.014, -.0048, rt=.0018, ab=True)
    # pilar B dua pelat, pembatas kaca seperempat, segitiga depan
    for n, uv in (('Pilar_B_Depan', '1282,9.5 1301.5,9.5 1306,60 1311,120 1317,190.5 1289.5,194.5 1286.5,120 1284,60'), ('Pilar_B_Belakang', '1305.5,9.5 1326,9.5 1331,70 1337,130 1343,188 1321,190 1315,120 1310,60')): c(n, rq(uv), 'Plastik_Halus', -.016, -.0038, rt=.0018, sr=.002)
    lis('Pembatas_Kaca', T, '1555,58.5 1562,95 1569.5,135', .0095, 'Karet', -.014, -.0045, rt=.002)
    lis('Bingkai_Seperempat', T, '1560,61 1582,72.5 1608,88 1592,109.5 1574,132', .007, 'Plastik_Halus', -.014, -.0045, rt=.002)
    c('Segitiga_Spion', '893.5,150.5 942.5,112 943.5,250 935,255.5 900,262 869,268.5 868,252 880,200', 'Plastik_Halus', -.016, -.0035, rt=.002, sr=.002)
    c('Segitiga_Depan', '889,153.5 877,200 865.5,250 866,269 830,275 796,280 822,245 855,206', 'Plastik_Halus', -.016, -.0045, rt=.002, sr=.002); c('Segitiga_Depan_Kaca', '880,176 871,212 863,249.5 830,258.5 798,266 820,241 850,207', 'Hitam_Kilap', -.012, -.0036, rt=.0012, sr=.003)
    # lis sabuk hitam, terputus di celah pintu
    zw = lambda s: np.interp(s, kw[:, 1], kw[:, 2])
    for n, a, b in (('Depan', .462, 1.458), ('Belakang', 1.466, kw[-1, 1]-.035)):
        s = np.linspace(a, b, 26); lo = zw(s)+.0025; w = np.interp(s, [.46, .6, 1.4, 2.35], [.016, .019, .017, .014]); hi = lo+w; M = SISI; xx = lambda z, d: np.interp(s, KELW[KELW[:, 1].argsort(), 1], KELW[KELW[:, 1].argsort(), 0])-.45*(z-zw(s))+d
        loft('Lis_Sabuk_'+n, [np.stack([xx(z, d), s, z], 1) for z, d in ((lo, -.016), (lo, -.0018), (lo+.0020, .0004), ((lo+hi)/2, .0012), (hi-.0022, -.0002), (hi, -.0026), (hi, -.016))], 'Karet', cermin=True, sudut=45)
GAG = (('1216.5,303 1222,300.5 1245,295.5 1268,291 1284,288 1287,284 1318,282.5', '1217.5,316 1222,318 1245,313.5 1268,308.5 1284,304.5 1290,303.5 1318.5,292'), ('1545.5,238.5 1551,236 1570,232 1590,228 1598,226.5 1601,222.5 1628.5,221.5', '1547,249.5 1551,250.5 1570,246 1590,241.5 1600,240 1606,238 1629,231'))
def gagang():
    """Gagang tarik sewarna bodi: batang menjembatani cekungan, tutup kunci terpisah di belakang."""
    for i, (nm, (at_, bw_)) in enumerate(zip(('Depan', 'Belakang'), GAG)):
        A, Bw = S9(at_, .84), S9(bw_, .84); a, b = min(A[0, 0], Bw[0, 0]), max(A[-1, 0], Bw[-1, 0]); L = b-a; ks = np.interp(286 if i == 0 else 1600, r(at_)[:, 0], A[:, 0]); gc, gz = GC[i][:2]
        for bagian, u0, u1 in (('Gagang_Pintu_'+nm, 0., (ks-a)/L-.0022/L), ('Tutup_Kunci_'+nm, (ks-a)/L, 1.)):
            R = []
            for u in u0+(u1-u0)*(1-np.cos(np.linspace(0, np.pi, 44)))/2:
                s = a+L*u; z1, z0_ = np.interp(s, A[:, 0], A[:, 1]), np.interp(s, Bw[:, 0], Bw[:, 1]); zc, h = (z1+z0_)/2, max((z1-z0_)/2, .002); e = min(1, max(0, min(u-u0, u1-u)*L/.010)); w = np.sqrt(max(0, 1-(1-e)**2)); eu = min(1, max(0, (u if u0 == 0 else 1-u)*L/.012)); h = h*(.45+.55*np.sqrt(max(0, 1-(1-eu)**2))); kaki = max(mulus(np.array([(.052-u*L)/.020]))[0], mulus(np.array([(u*L-(L-.072))/.020]))[0]); h = h*(1-.12*((u-u0)*L < .001 or (u1-u)*L < .001))
                x0 = utama(np.array([s]), np.array([zc]))[0]-.004; nk = .034-.011*(2*u-1)**2; tb = .0125*(.3+.7*w); dl = (nk-2*tb)*(1-kaki)-.010*kaki
                t = np.linspace(0, 2*np.pi, 23)[:-1]; ct, st = np.cos(t), np.sin(t); sq = lambda v, p: np.sign(v)*np.abs(v)**p; X = np.where(ct > 0, nk-tb+tb*sq(ct, .65), dl+(nk-tb-dl)*(1+sq(ct, .5))); Z = h*sq(st, .55); R.append(np.stack([x0+X-.16*Z, np.full(22, s), zc+Z], 1))
            loft(bagian, R, 'Cat', tutup=True, ujung=(True, True), cermin=True, sudut=48)
        if nm == 'Depan': s, z = S9('1305.5,289.5', .85)[0]; u = (s-a)/L; satu_sisi(benda_putar('Lubang_Kunci', (utama(np.array([s]), np.array([z]))[0]+.0285-.011*(2*u-1)**2, s, z), (1, 0, .06), [(-.006, .0088), (.0022, .0085), (.0030, .0074), (.0018, .0062), (.0020, .0005)], 'Plastik', 28), 1)
BENSIN = ke(SISI, '1690,212 1680,213.5 1672,220 1667,231 1666,245 1669.5,259 1677,271 1687,278.5 1697,280 1705.5,275 1711,264 1712.5,250 1711,235 1706,221.5 1699,214')
BENSIN = np.vstack([licin(np.vstack([BENSIN, BENSIN, BENSIN]), .5, 180)[60:120]])
def bensin():
    L = _ccw(BENSIN[:, 1:]); satu_sisi(lembar('Tutup_Bensin', SISI, _ccw(_geser(L, -.0010)), mat='Cat', baris=BARIS, h=.018, r=.0016, sisip=.008, celah=.0004), -1); T = Tp(SISI); satu_sisi(cetak('Lubang_Bensin', T, _ccw(_geser(L, .016)), 'Gelap', -.024, -.0005, ab=True, h=.03), -1)
def _pet(Q):
    """Bentuk spion diukur di F3, F7, F9: lebar .790-.992, tinggi .915-1.068, tebal dari s .50 ke .63."""
    Q = np.array(Q, float); return np.stack([.790+(Q[..., 0]-.829)*.8096, .500+(Q[..., 1]-.653)*.80, .915+(Q[..., 2]-1.1985)*.783], -1)
_CAP = np.array([(1.071, 1.298), (1.060, 1.330), (1.040, 1.355), (1.005, 1.374), (.955, 1.387), (.90, 1.394), (.874, 1.3935), (.853, 1.391), (.836, 1.380), (.829, 1.345)])
def spion():
    """Spion: tutup hitam kilap, lampu sein LED tipis di celah, dasar hitam doff menyatu ke lengan, kaca di belakang."""
    lf = lambda nm, R, *a, **k: loft(nm, _pet(R), *a, **k)
    up = halusi(np.c_[_CAP[::-1, 0], np.zeros(len(_CAP)), _CAP[::-1, 1]], 80); up = np.vstack([up, [(1.078, 0, 1.292)]]); dn = halusi(P((.829, 0, 1.2085), (.845, 0, 1.2000), (.90, 0, 1.1985), (.954, 0, 1.2045), (.996, 0, 1.2125), (1.038, 0, 1.2255), (1.057, 0, 1.241), (1.069, 0, 1.264), (1.0785, 0, 1.290)), 80)
    zu = lambda x: np.interp(x, up[:, 0], up[:, 2]); zd = lambda x: np.interp(x, dn[:, 0], dn[:, 2]); sr = lambda x: .812+.012*(x-.83)/.25; muka = halusi(P((.829, .690, 0), (.845, .668, 0), (.88, .655, 0), (.93, .653, 0), (.98, .662, 0), (1.02, .682, 0), (1.05, .712, 0), (1.068, .750, 0), (1.0785, .790, 0)), 60); dp = lambda x: np.maximum(sr(x)-np.interp(x, muka[:, 0], muka[:, 1]), .012)
    xs_ = .829+(1.0785-.829)*np.sin(np.linspace(0, np.pi/2, 34)); xs_[0] = .829; za, zb = (lambda x: np.interp(x, [.825, .953, 1.031, 1.079], [1.262, 1.270, 1.281, 1.2925])), (lambda x: np.interp(x, [.825, .953, 1.031, 1.079], [1.250, 1.257, 1.268, 1.281]))
    def ring(x, off, z):
        zz = 1.283; ha, hb = max(zu(x)-zz, .004)+off, max(zz-zd(x), .004)+off; z = np.asarray(z, float); q = np.clip(np.where(z > zz, (z-zz)/ha, (zz-z)/hb), 0, 1); k = np.where(z > zz, 2.3, 2.7); return np.stack([np.full(z.shape, x), sr(x)-(dp(x)+off)*(1-q**k)**(1/2.4), z], -1)
    def bagian(nm, a, b, off, mat, n=16, xx=xs_, tepi=.004):
        R = []
        for x in xx: za_, zb_ = a(x), b(x); z = zb_+(za_-zb_)*(1-np.cos(np.linspace(0, np.pi, n)))/2; R.append(np.vstack([ring(x, off-tepi, z[:1]), ring(x, off, z), ring(x, off-tepi, z[-1:])]))
        lf(nm, R, mat, cermin=True, sudut=38)
    bagian('Spion_Tutup', lambda x: zu(x)-.0002, lambda x: min(za(x), zu(x)-.001), 0, 'Hitam_Kilap', 24); bagian('Spion_Celah', lambda x: min(za(x)+.004, zu(x)-.0004), lambda x: max(zb(x)-.004, zd(x)+.0002), -.0045, 'Hitam_Kilap', 8, tepi=.002); bagian('Spion_Dasar', lambda x: max(zb(x), zd(x)+.001), lambda x: zd(x)+.0002, -.001, 'Plastik_Halus', 16)
    bagian('Lampu_Sein_Spion', lambda x: za(x)-.0012, lambda x: zb(x)+.0012, .0002, 'Lampu_Susu', 6, np.linspace(.965, 1.0765, 24), .004)
    z = np.linspace(zd(.829)+.0002, zu(.829)-.0002, 24); a = ring(.829, -.0004, z); lf('Spion_Sisi_Dalam', [a, np.c_[np.full(24, .832), np.full(24, sr(.829)), z]], 'Plastik_Halus', cermin=True)
    from .bidang import duri
    L = [(x, zu(x)) for x in xs_[::2]]+[(x, zd(x)) for x in xs_[::-1][1::2]]; L = L if _luas(L) > 0 else L[::-1]; V = lambda sx: lambda a, b, n=0.: (lambda p: Vector((sx*p[0], HALF_WB-p[1]-n, p[2])))(_pet([sx*a, sr(sx*a), b])); k0, k1, k2 = bulat(_geser(L, .002), .012, 4), bulat(_geser(L, .011), .016, 5), bulat(_geser(L, .0135), .016, 5); mir = lambda K: [(-a, b) for a, b in K][::-1]
    for t, sx, f in (('R', 1, lambda K: K), ('L', -1, mir)): duri(f'Spion_Bingkai_{t}', V(sx), f(k0), 'Plastik_Halus', -.012, .003, .002, [f(k1)]); duri(f'Spion_Alas_{t}', V(sx), f(k0), 'Plastik', -.014, -.009, 0); duri(f'Spion_Kaca_{t}', V(sx), f(k2), 'Cermin', -.010, -.004, .0008)
    R = []; t = np.linspace(0, 2*np.pi, 29)[:-1]; sq = lambda v: np.sign(v)*np.abs(v)**.55
    for x, s0, s1, z0_, z1_ in ((.868, .545, .610, .905, .930), (.845, .530, .612, .899, .932), (.815, .515, .612, .895, .934), (.795, .500, .610, .893, .934), (.772, .485, .608, .892, .934), (.748, .478, .606, .892, .936)): R.append(np.stack([np.full(28, x), (s0+s1)/2+(s1-s0)/2*sq(np.cos(t)), (z0_+z1_)/2+(z1_-z0_)/2*sq(np.sin(t))], 1))
    loft('Spion_Lengan', R, 'Plastik_Halus', tutup=True, ujung=(True, True), cermin=True, sudut=45)
def antena():
    """Antena pendek hitam di tengah belakang atap (letak dari F4 dan F8)."""
    s = 2.36; z = float(zatap(0, s)); loft('Antena_Dasar', [[(a*w, s+b*l, z+h) for a, b in [(np.cos(t), np.sin(t)) for t in np.linspace(0, 2*np.pi, 25)[:-1]]] for w, l, h in ((.026, .040, -.003), (.0255, .039, .004), (.022, .034, .012), (.014, .022, .020), (.001, .002, .023))], 'Plastik', tutup=True, sudut=50)
    benda_putar('Antena_Batang', (0, s-.004, z+.014), (0, .62, .78), [(0, .0085), (.012, .0080), (.018, .0055), (.022, .0050), (.150, .0036), (.156, .0046), (.166, .0044), (.170, .001)], 'Karet', 18, cermin=False)
def ambang():
    """Pelapis ambang RS sewarna bodi: tepi atas mengikuti bawah pintu, tab depan naik ke spatbor."""
    at = di('F9', r('836,590 872,589 880,598 890,607 1000,591.5 1100,576.5 1200,561.5 1300,547 1400,533 1500,521.5 1535,516'), x=.822); bw = di('F9', r('836,652 900,642 1000,626 1100,608 1200,592 1300,577 1400,564 1480,556 1527,554'), x=.817)
    s = np.r_[.3535, .358, .375, .405, .425, .44, .455, .47, np.linspace(.55, 1.95, 15), 2.0, 2.03, 2.043]; zt = np.interp(s, at[:, 1], at[:, 2]); zb = np.interp(s, bw[:, 1], bw[:, 2]); zt = np.where(s < .41, .3255, zt); xs_ = SISI.f(np.c_[s, np.full(len(s), .31)]); u = np.minimum(1, np.minimum(s-.3525, 2.0445-s)/.012); u = np.sqrt(np.clip(1-(1-u)**2, .02, 1)); R = []
    for a, t, b, x, e in zip(s, zt, zb, xs_, u):
        o = max(x+.004, .818); h = t-b; q = lambda d: o-.022*(1-e)-d; R.append([(x-.040, a, t-.001), (q(.010), a, t), (q(.0035), a, t-.0015), (q(.0008), a, t-.006), (q(-.0025), a, t-h*.30), (q(-.0040), a, t-h*.58), (q(-.0015), a, t-h*.86), (q(.004), a, b+.0045), (q(.011), a, b+.0008), (q(.030), a, b), (.735, a, b+.012)])
    loft('Pelapis_Ambang', R, 'Cat', cermin=True, sudut=40, tebal=.002)
    for i in (0, -1): p = np.array(R[i]); loft('Pelapis_Ambang_Ujung_'+'DB'[i], [p, np.repeat(p[[0]]*0+[[.76, p[0, 1], (p[0, 2]+p[-1, 2])/2]], len(p), 0)], 'Cat', cermin=True, sudut=40)
    s = np.linspace(.40, 2.05, 24); x = SISI.f(np.c_[s, np.full(24, .32)]); zb = np.interp(s, BAWAH[BAWAH[:, 1].argsort(), 1], BAWAH[BAWAH[:, 1].argsort(), 2]); loft('Ambang_Dalam', [np.c_[x-.030, s, zb+.05], np.c_[x-.013, s, zb+.012], np.c_[x-.010, s, zb-.004], np.c_[x-.012, s, zb-.030], np.c_[x-.060, s, zb-.045]], 'Cat', cermin=True, sudut=45, tebal=.002)
def semua(): kaca(); gagang(); bensin(); spion(); antena(); ambang()
