"""Kaca samping, bingkai jendela hitam, pilar, gagang (belakang tersembunyi di pilar C), tutup bensin, spion, sirip antena. Kontur dari F3 (sisi kanan) dan F2."""
from .bentuk import *
from .dasar import satu_sisi
from .alat import _luas, _geser, bulat
from .tambal import loft
from .tempel import *
_ccw = lambda P: (lambda Q: Q if _luas(Q) > 0 else Q[::-1])([tuple(p) for p in P])
S3 = lambda uv: ke(SISI0, uv, 'F3')[:, 1:]
utama = lambda s, z: disisi(s, z)[:, 0]
KD = '613,383 620,320 633,250 649,165 653,155 700,153.5 750,155.5 775,159 800,165 825,173 850,184.5 870,201 890,228 905,254 925,293 945,333 958,357 969,378 966,400 961,424 915,419 850,411 780,402 715,395.5 660,389'
KB = '546,376 553,330 568,250 583,190 593,157 560,159 520,162.5 470,169.5 430,177.5 395,187.5 370,201 345,221.5 328,238.5 318,280 308,320 302,349.5 350,354 400,359.5 450,364.5 500,370'
def _potong(P, a, b, tanda, g=.0018):
    """Potong kontur (a,b) dengan garis lurus a-b; tanda +1 menyimpan sisi kiri; g = setengah celah."""
    P = np.array(P, float); a, b = np.array(a, float), np.array(b, float); t = (b-a)/np.linalg.norm(b-a); n = np.array([-t[1], t[0]])*tanda; d = (P-a)@n-g; o = []
    for i in range(len(P)):
        j = (i+1) % len(P)
        if d[i] >= 0: o.append(P[i])
        if d[i]*d[j] < 0: o.append(P[i]+(P[j]-P[i])*d[i]/(d[i]-d[j]))
    return _ccw(o)
def kaca():
    T = Tp(MJ, 'F3'); T2 = Tp(MJ, 'F2'); kt = KELT if KELT[0, 1] < KELT[-1, 1] else KELT[::-1]; kw = KELW[KELW[:, 1].argsort()]; c = lambda n, uv, m, a, b, **k: cetak(n, T, uv, m, a, b, h=.035, ab=True, **k); HP = 'Plastik_Halus'
    rq = lambda q: np.array(rapat([tuple(v) for v in r(q)], 12.)); gd, gb = (_ccw(rapat(T.px(rq(q)), .03)) for q in (KD, KB))
    D = _ccw(MJ.ke(np.vstack([kt[1:-1], kw[::-1][1:-1]]))); D = _ccw(_geser(D, .0028)); s0 = np.array(D)
    pb = [np.array(T.px(q)[0]) for q in ('627,137', '566,381')]; pc = [np.array(T2.px(q)[0]) for q in ('1079,328', '1020,474')]; sd = lambda a, b, p: np.sign((b-a)[0]*(p-a)[1]-(b-a)[1]*(p-a)[0]); md, mb = np.mean(gd, 0), np.mean(gb, 0)
    A = _potong(D, *pb, sd(*pb, md)); B_ = _potong(_potong(D, *pb, sd(*pb, mb)), *pc, sd(*pc, mb)); C = _potong(D, *pc, -sd(*pc, mb))
    lj = lambda q, d: _ccw(_geser(q, d))
    for n, k, q in (('Depan', A, gd), ('Belakang', B_, gb)):
        c('Bingkai_Pintu_'+n, k, HP, -.018, -.0022, rt=.0016, lubang=[lj(q, -.0085)]); c('Karet_Kaca_'+n, lj(q, -.0088), 'Karet', -.018, -.0062, rt=.0022, lubang=[lj(q, .0008)]); c('Kaca_Pintu_'+n, lj(q, -.0030), 'Kaca', -.0160, -.0120, rt=.0004)
    # gagang belakang tersembunyi: penutup di pintu, ceruk hitam di segitiga pilar C
    fl = _ccw(bulat(T2.px('1043,329 1050,333 1063,352 1024,447 996,457 1000,440 1020,390'), .004, 4)); c('Gagang_Pintu_Belakang_Alur', lj(fl, -.0030), 'Gelap', -.004, -.0018, rt=.0002); c('Gagang_Pintu_Belakang', fl, HP, -.004, .0022, rt=.0022)
    cr = _ccw(bulat(T2.px('1066,353 1074,366 1081,382 1082,398 1066,431 1050,446 1030,451 1048,404'), .004, 4)); C = lj(C, .0); c('Segitiga_C', C, HP, -.016, -.0018, rt=.0016, lubang=[cr]); c('Segitiga_C_Ceruk', lj(cr, -.004), 'Gelap', -.034, -.026, rt=.0005)
    q = np.array(rapat(cr, .015)); loft('Segitiga_C_Dinding', [T.P(np.c_[np.vstack([q, q[:1]]), np.full(len(q)+1, d)]) for d in (-.002, -.030)], 'Gelap', cermin=True, sudut=50)
    l = _ccw(T2.px('1022,470.5 1023,474 1060,463 1100,449 1127,440.5 1133,430 1131,424 1100,435.5 1060,449 1026,459.5')); c('Segitiga_C_Lis', lj(l, .0032), 'Karet', -.004, .0004, rt=.0012)
    for n, a in (('B', pb), ('C', pc)): c('Pilar_Celah_'+n, pita(np.array([a[0]+(a[0]-a[1])*.03, (a[0]+a[1])/2, a[1]+(a[1]-a[0])*.03]), .026), 'Gelap', -.026, -.0205, rt=.0002)
    # pelat pilar B: dua muka licin dengan tepi terang tipis di sisi kaca depan
    for n, uv in (('Depan', '629,154 649,154 632.5,250 619.5,320 611.5,384 571,379.5 598,265'), ('Belakang', '594,156 622.5,154.5 592,264 565,379 547.5,377 569,250')): c('Pilar_B_'+n, _ccw(T.px(uv)), 'Hitam_Kilap', -.006, -.0008, rt=.0012, sr=.0015)
    lis('Pilar_B_Depan_Lis', T, '650,156 633.5,250 620.5,320 612.5,383', .0028, 'Krom_Satin', -.006, .0002, rt=.0010)
    c('Segitiga_Spion', _ccw(T.px('972,381 990,408 1004,427 1003,430.5 964.5,425.5 968,400')), HP, -.012, .0002, rt=.0018, sr=.002)
    # lis sabuk bawah kaca, terputus di celah pintu
    zw = lambda s: np.interp(s, kw[:, 1], kw[:, 2]); xw = lambda s: np.interp(s, kw[:, 1], kw[:, 0]); sb_, sc = PINB[0, 1], PINC[0, 1]
    for n, a, b in (('Depan', kw[0, 1]+.012, sb_-.002), ('Belakang', sb_+.002, sc-.003)):
        s = np.linspace(a, b, 30); lo = zw(s)+.0022; w = np.interp(s, [.5, .62, 1.6, 2.45, 2.6], [.010, .0165, .0175, .0190, .0170]); X = lambda z, d: np.stack([xw(s)-.50*(z-zw(s))+d, s, z], 1)
        loft('Lis_Sabuk_'+n, [X(lo, -.018), X(lo, -.0022), X(lo+.0016, -.0004), X(lo+w*.5, .0010), X(lo+w-.0022, .0002), X(lo+w, -.0024), X(lo+w, -.018)], HP, cermin=True, sudut=45)
GAG = (('549.5,470 551,460 556,454 562,452.5 585,452.5 610,456 640,461 648,464 651.5,469', '549.7,471 551,478 557,482.5 580,486.5 600,487.5 620,489.5 640,490 647,484 651.3,471'),)
def gagang():
    """Gagang tarik sewarna bodi: batang menjembatani cekungan, tutup kunci terpisah di belakang."""
    for i, (nm, (at_, bw_)) in enumerate(zip(('Depan',), GAG)):
        A, Bw = (q[q[:, 0].argsort()] for q in (S3(at_), S3(bw_))); a, b = min(A[0, 0], Bw[0, 0]), max(A[-1, 0], Bw[-1, 0]); L = b-a; ks = S3('584,453')[0, 0]; gc, gz = GC[i][:2]
        for bagian, u0, u1 in (('Gagang_Pintu_'+nm, 0., (ks-a)/L-.0022/L), ('Tutup_Kunci_'+nm, (ks-a)/L, 1.)):
            R = []
            for u in u0+(u1-u0)*(1-np.cos(np.linspace(0, np.pi, 44)))/2:
                s = a+L*u; z1, z0_ = np.interp(s, A[:, 0], A[:, 1]), np.interp(s, Bw[:, 0], Bw[:, 1]); zc, h = (z1+z0_)/2, max((z1-z0_)/2, .002); e = min(1, max(0, min(u-u0, u1-u)*L/.010)); w = np.sqrt(max(0, 1-(1-e)**2)); eu = min(1, max(0, (u if u0 == 0 else 1-u)*L/.012)); h = h*(.45+.55*np.sqrt(max(0, 1-(1-eu)**2))); kaki = max(mulus(np.array([(.052-u*L)/.020]))[0], mulus(np.array([(u*L-(L-.072))/.020]))[0]); h = h*(1-.12*((u-u0)*L < .001 or (u1-u)*L < .001))
                x0 = utama(np.array([s]), np.array([zc]))[0]-.004; nk = .034-.011*(2*u-1)**2; tb = .0125*(.3+.7*w); dl = (nk-2*tb)*(1-kaki)-.010*kaki
                t = np.linspace(0, 2*np.pi, 23)[:-1]; ct, st = np.cos(t), np.sin(t); sq = lambda v, p: np.sign(v)*np.abs(v)**p; X = np.where(ct > 0, nk-tb+tb*sq(ct, .65), dl+(nk-tb-dl)*(1+sq(ct, .5))); Z = h*sq(st, .55); R.append(np.stack([x0+X-.16*Z, np.full(22, s), zc+Z], 1))
            loft(bagian, R, 'Cat', tutup=True, ujung=(True, True), cermin=True, sudut=48)
        if nm == 'Depan': s, z = ks+.022, float(np.interp(ks+.022, A[:, 0], A[:, 1])+np.interp(ks+.022, Bw[:, 0], Bw[:, 1]))/2; u = (s-a)/L; satu_sisi(benda_putar('Lubang_Kunci', (utama(np.array([s]), np.array([z]))[0]+.0285-.011*(2*u-1)**2, s, z), (1, 0, .06), [(-.006, .0088), (.0022, .0085), (.0030, .0074), (.0018, .0062), (.0020, .0005)], 'Plastik', 28), 1)
_bs = ke(SISI0, r('1060,499 1095,503 1160,513 1168,517 1172,528 1165,545 1147,574 1130,603 1124,625 1110,650 1092,672 1080,677 1065,676 1030,669 1000,662 985,655 980,640 985,620 998,600 1003,572 1015,548 1040,513 1050,502'), 'F2')[:, 1:]
def bensin():
    """Tutup bensin jajar genjang di sisi kiri belakang, mengikuti lipatan bahu."""
    X = disisi(_bs[:, 0], _bs[:, 1]); L = _ccw(licin(np.vstack([X, X, X]), -1.2, 330)[110:220]@SISI.R[:2].T); br = [b@SISI.R.T for b in BARIS[:7]]; br = [q[(q[:, 1] > min(p[1] for p in L)) & (q[:, 0] > min(p[0] for p in L)-.02) & (q[:, 0] < max(p[0] for p in L)+.02)][:, :2] for q in br]; br = [q for q in br if len(q) > 1]
    T = Tp(SISI); satu_sisi(cetak('Lubang_Bensin', T, lj_(L, -.0032), 'Gelap', -.004, .0003, ab=True, h=.018, rt=.0001), -1); satu_sisi(lembar('Tutup_Bensin', SISI, lj_(L, -.0002), mat='Cat', baris=br, h=.016, r=.0014, sisip=.004, naik=.0012), -1)
lj_ = lambda q, d: _ccw(_geser(q, d))
def _pet(Q):
    """Spion diukur di F0, F5, F6, F7, G2: lebar .815-1.014, tinggi 1.067-1.243, tebal s .64-.848."""
    Q = np.array(Q, float); return np.stack([.815+(Q[..., 0]-.829)*.7976, .640+(Q[..., 1]-.653)*1.29, 1.067+(Q[..., 2]-1.1985)*.900], -1)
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
    for x, s0, s1, z0_, z1_ in ((.915, .690, .800, 1.068, 1.090), (.890, .675, .800, 1.055, 1.090), (.860, .655, .795, 1.036, 1.080), (.835, .640, .785, 1.018, 1.066), (.812, .628, .775, 1.006, 1.058), (.780, .620, .770, 1.002, 1.056)): R.append(np.stack([np.full(28, x), (s0+s1)/2+(s1-s0)/2*sq(np.cos(t)), (z0_+z1_)/2+(z1_-z0_)/2*sq(np.sin(t))], 1))
    loft('Spion_Lengan', R, 'Plastik_Halus', tutup=True, ujung=(True, True), cermin=True, sudut=45)
def antena():
    """Antena sirip hiu di atap belakang: puncak s 2.51, tinggi 1.582 (F0, F7)."""
    z0_ = lambda s: float(z0(s)); R = []; s0_, s1_ = 2.305, 2.560
    for t in np.r_[0, .01, .03, np.linspace(.07, .93, 20), .97, .99, 1.]:
        s = s0_+(s1_-s0_)*t; h = np.interp(t, [0, .08, .30, .55, .75, .86, .93, 1], [.002, .010, .028, .049, .063, .0645, .046, .002]); w = np.interp(t, [0, .06, .25, .6, .85, 1], [.003, .013, .024, .030, .029, .012]); a = np.linspace(0, np.pi, 15); R.append([(w*np.cos(u)*(1-.72*np.sin(u)**.8), s, z0_(s)-.004+(h+.004)*np.sin(u)**.75) for u in a])
    loft('Antena_Sirip', R, 'Cat_Hitam', cermin=False, sudut=50)
def semua(): kaca(); gagang(); bensin(); spion(); antena()
