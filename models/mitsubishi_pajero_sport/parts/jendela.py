"""Kaca samping, pilar hitam, lis sabuk krom satin, gagang, tutup bensin, spion, rel atap, antena, ambang dan pijakan samping. Kontur dari foto samping P7."""
from .bentuk import *
from .bodi import S7, SB, DEPAN_HITAM, _off, BARIS
from .dasar import satu_sisi
from .alat import _luas, _geser
from .tambal import loft
from .tempel import *
_ccw = lambda P: (lambda Q: Q if _luas(Q) > 0 else Q[::-1])([tuple(p) for p in P])
class Licin(Medan):
    """Permukaan kaca: polinom (s^3 z^2) yang dicocokkan ke MA di dalam kontur kaca, supaya pantulannya mulus."""
    def __init__(m, A, L):
        m.j, m.a, m.b, m.c, m.t = A.j, A.a, A.b, A.c, A.t; m.tambah = []; L = np.array(L, float); m.o = L.mean(0); q = np.array(rapat([tuple(p) for p in L], .02)); q = np.vstack([m.o+(q-m.o)*k for k in np.linspace(.05, 1, 14)]); m.w = np.linalg.lstsq(m._A(q), A.f(q), rcond=None)[0]
    def _A(m, q): d = np.atleast_2d(np.array(q, float))-m.o; return np.stack([d[:, 0]**i*d[:, 1]**j for i in range(4) for j in range(3)], 1)
    def dasar(m, q): return m._A(q)@m.w
def _dlo():
    """Lubang jendela lengkap: tepi atas dari bukaan bodi, tepi bawah dari sabuk pintu."""
    ka, ku = KACAA[:, 1:], KUART[:, 1:]; ku = ku if ku[0, 1] > ku[-1, 1] or 1 else ku[::-1]; sb = SB[SB[:, 0].argsort()]; sb = sb[(sb[:, 0] > .82) & (sb[:, 0] < ku[-1, 0]-.01)]; return _ccw(np.vstack([DEPAN_HITAM[::-1], ka[(ka[:, 0] > DEPAN_HITAM[0, 0]+.01) & (ka[:, 0] < ku[0, 0]-.01)], ku, sb[::-1]]))
def kaca():
    T = Tp(MA, 'P7'); D = _dlo(); c = lambda n, uv, m, a, b, **k: cetak(n, T, uv, m, a, b, h=.035, **k)
    KD = '893,407 913,380 950,350 983,330 1015,315.5 1048,304.5 1080,296 1115,288 1150,282 1180,278.5 1215,275.5 1262,273.5 1250,360 1236,474 1100,481 886,489'; KB = '1343,268.5 1450,267.5 1560,267.5 1640,268 1655,310 1665,360 1668,434 1560,443.5 1450,452 1345,460.5'; KQ = '1694,268.5 1760,270 1850,273.5 1950,277.5 2026,282 2040,302 2056,323 2012,344 1960,365.5 1912,384 1870,399.5 1840,408 1800,416.5 1757,423 1735,370 1712,312'
    g = [_ccw(rapat(T.px(q), .03)) for q in (KD, KB, KQ)]
    c('Bingkai_Jendela', _ccw(_geser(D, -.004)), 'Hitam_Kilap', -.016, -.0062, rt=.0005, ab=True, lubang=g)
    for n, q in zip(('Pintu_Depan', 'Pintu_Belakang', 'Seperempat'), g): cetak('Kaca_'+n, Tp(Licin(MA, q), 'P7'), _geser(q, -.004), 'Kaca', -.0142, -.0105 if n != 'Seperempat' else -.0090, rt=.0005, ab=True, h=.03)
    # pilar: tiga pelat hitam satin dengan celah, karet di tepi kaca
    for n, uv, m, t in (('Pilar_B_Depan', '1271,269.5 1301,268.5 1289,466 1247,470', 'Plastik_Halus', -.0022), ('Pilar_B_Belakang', '1306,268.5 1332,268 1333,460 1293,464', 'Plastik_Halus', -.0022), ('Pilar_C', '1652,268 1689,268 1710,317 1731,370 1753,425 1679,431 1677,350 1667,305', 'Plastik_Halus', -.0022)): c(n, uv, m, -.014, t, rt=.0018, sr=.002)
    for i, (uv, w) in enumerate((('1264.5,273 1252,360 1238.5,473', .008), ('1339,268 1339,360 1340,460', .008), ('1644,268 1659,312 1669.5,360 1672,433', .008))): lis(f'Karet_Kaca_{i+1}', T, uv, w, 'Karet', -.013, -.0035, rt=.002, h=.03)
    lis('Karet_Kaca_Atas', T, '888,405 910,379 948,347.5 982,327.5 1014,313 1047,302 1080,293.5 1115,285.5 1150,279.5 1180,276 1215,273 1266,270.5', .010, 'Karet', -.013, -.0030, rt=.002, h=.03); lis('Karet_Kaca_Atas_Belakang', T, '1338,266.5 1450,265.3 1560,265.3 1642,266', .007, 'Karet', -.013, -.0030, rt=.002, h=.03)
    # ujung putih di belakang kaca seperempat
    J = np.array(JEJAK['kuart']['P7']); J = J[(J[:, 0] > 2022) | (J[:, 1] > 330)]; J = J[J[:, 0] > 1762]; luar = _ccw(_geser(_ccw([tuple(p) for p in np.vstack([T.px([tuple(p) for p in J]), T.px('1764,425.5 1800,419.5 1840,411.5 1870,403.5 1912,388 1960,369.5 2012,348 2062,324 2045,300 2029.5,279.5')])]), .002)); cetak('Garnis_Seperempat', T, luar, 'Cat', -.014, -.0008, rt=.0015, ab=True, h=.02)
    # segitiga dudukan spion
    c('Dudukan_Spion', _ccw(_geser(_ccw(np.vstack([DEPAN_HITAM[1:-1], S7('868,484 872,450 877,420')])), .003)), 'Plastik_Halus', -.014, -.0005, rt=.002, ab=True)
    # lis sabuk krom satin (terputus di celah pintu)
    zb = lambda s: np.interp(s, SB[SB[:, 0].argsort(), 0], SB[SB[:, 0].argsort(), 1])
    for n, a, b in (('Depan', .855, 1.643), ('Belakang', 1.652, S7('1757,427')[0, 0]-.012)):
        s = np.linspace(a, b, 24); lo = zb(s)+.0025; w = np.interp(s, [.855, .95, 1.643, 2.55], [.012, .0165, .0175, .0165]); hi = lo+w; hi[0] -= .006 if n == 'Depan' else 0; R = [np.stack([MA.f(np.c_[s, z])+d, s, z], 1) for z, d in ((lo, -.012), (lo, -.0010), (lo+.0016, .0012), ((lo+hi)/2, .0026), (hi-.0016, .0010), (hi, -.0010), (hi, -.012))]; loft('Lis_Sabuk_'+n, R, 'Krom_Satin', cermin=True, sudut=45); loft('Lis_Sabuk_Ujung_'+n, [np.array([r[0] for r in R]), np.repeat(np.array([r[0] for r in R]).mean(0)[None], 7, 0)], 'Krom_Satin', cermin=True)
GAG = (('1131,557 1135,553 1145,551 1165,549 1190,548 1205,545.5 1215,543 1250,543 1254,550', '1131,558.5 1135,564 1158,567 1165,562 1208,561 1215,567 1235,565 1250,562 1254,555', 1187, 549), ('1620,522 1625,517 1650,513 1680,508 1695,506 1739,506 1745,515', '1620,525 1625,531 1648,532 1657,524 1698,521 1704,529 1735,524 1745,518', 1677, 519))                     # tepi atas, tepi bawah, pusat cekungan
_GC = [S7(f'{u},{v}', .86)[0] for _, _, u, v in GAG]
def cekungan(q, y):
    for c, z in _GC: r_ = np.hypot((q[:, 0]-c)/.054, (q[:, 1]-z)/.047); y = y-.020*mulus((1.03-r_)/.55)
    return y
def baris_cekungan():
    t = np.linspace(0, 2*np.pi, 37); return [np.c_[c+.054*k*np.cos(t), z+.047*k*np.sin(t)] for c, z in _GC for k in (.25, .5, .66, .82, .96, 1.05)]
def gagang():
    """Gagang hitam: dua kaki tebal, batang tengah lebih tipis, tutup kunci di belakang, tombol tanpa kunci di depan. Tepi atas dan bawah persis dari foto."""
    for nm, (at_, bw_, uc, vc) in zip(('Depan', 'Belakang'), GAG):
        A, Bw = S7(at_, .885), S7(bw_, .885); a, b = min(A[0, 0], Bw[0, 0]), max(A[-1, 0], Bw[-1, 0]); L = b-a; ks = b-.062
        fa = halusi(np.c_[np.zeros(len(A)), A], 60); fa = np.maximum.accumulate(fa[:, 1]), fa[:, 2]; fb = np.maximum.accumulate(Bw[:, 0]), Bw[:, 1]
        for bagian, u0, u1 in (('Gagang_Pintu_'+nm, 0., (ks-a)/L-.0022/L), ('Tutup_Kunci_'+nm, (ks-a)/L, 1.)):
            R = []; us = u0+(u1-u0)*(1-np.cos(np.linspace(0, np.pi, 44)))/2
            for u in us:
                s = a+L*u; z1, z0_ = np.interp(s, *fa), np.interp(s, *fb); zc, h = (z1+z0_)/2, max((z1-z0_)/2, .002); e = min(1, max(0, min(u-u0, u1-u)*L/.010)); w = np.sqrt(max(0, 1-(1-e)**2)); eu = min(1, max(0, (u if u0 == 0 else 1-u)*L/.012)); h = h*(.45+.55*np.sqrt(max(0, 1-(1-eu)**2))); kaki = max(mulus(np.array([(.060-u*L)/.020]))[0], mulus(np.array([(u*L-(L-.088))/.020]))[0]); dt = 1 if (u-u0)*L < .001 or (u1-u)*L < .001 else 0; h = h*(1-.12*dt)
                x0 = SISI.f([(s, zc)])[0]+.020*float(mulus(np.array([(1.03-np.hypot((s-_GC[nm == 'Belakang'][0])/.054, (zc-_GC[nm == 'Belakang'][1])/.047))/.55]))[0])-.004; nk = .038-.012*(2*u-1)**2; tb = .013*(.3+.7*w); dl = (nk-2*tb)*(1-kaki)-.004*kaki
                t = np.linspace(0, 2*np.pi, 23)[:-1]; ct, st = np.cos(t), np.sin(t); sq = lambda v, p: np.sign(v)*np.abs(v)**p; X = np.where(ct > 0, nk-tb+tb*sq(ct, .65), dl+(nk-tb-dl)*(1+sq(ct, .5))); Z = h*sq(st, .55); R.append(np.stack([x0+X-.16*Z, np.full(22, s), zc+Z], 1))
            loft(bagian, R, 'Plastik_Halus', tutup=True, ujung=(True, True), cermin=True, sudut=48)
        if nm == 'Depan':
            for n, uv, pr, mt in (('Tombol_Tanpa_Kunci', '1213.5,552', [(-.004, .0068), (.0012, .0066), (.0018, .0055), (.0012, .0005)], 'Karet'), ('Lubang_Kunci', '1240,551', [(-.006, .0125), (.0030, .0120), (.0042, .0105), (.0026, .0085), (.0030, .0005)], 'Plastik')): s, z = S7(uv, .885)[0]; u = (s-a)/L; benda_putar(n, (SISI.f([(s, z)])[0]+.032-.012*(2*u-1)**2, s, z), (1, 0, .06), pr, mt, 28)
def bensin():
    satu_sisi(lembar('Tutup_Bensin', SISI, _ccw(_geser(_ccw(BENSIN[:, 1:]), .0022)), mat='Cat', baris=BARIS, h=.02, r=.0018, sisip=.008, celah=.0004), -1); T = Tp(SISI, 'P7'); satu_sisi(cetak('Lubang_Bensin', T, _ccw(_geser(_ccw(BENSIN[:, 1:]), -.012)), 'Cat', -.026, -.020, ab=True, h=.03), -1)
    c = np.r_[SISI.f([tuple(BENSIN[:, 1:].mean(0))])[0]-.034, BENSIN[:, 1:].mean(0)]; satu_sisi(benda_putar('Tutup_Tangki', c, (1, 0, 0), [(-.004, .036), (.004, .035), (.006, .031), (.006, .001)], 'Plastik', 32), -1)
_CAP = np.array([(1.071, 1.298), (1.058, 1.342), (1.037, 1.371), (1.005, 1.381), (.952, 1.390), (.90, 1.394), (.874, 1.391), (.858, 1.379), (.841, 1.345), (.829, 1.303)])
def spion():
    """Spion: tutup hitam satin, celah tengah hitam kilap dengan lampu sein, dasar bawah menyatu ke lengan, kaca di belakang."""
    up = halusi(np.c_[_CAP[::-1, 0], np.zeros(len(_CAP)), _CAP[::-1, 1]], 80); up = np.vstack([up, [(1.078, 0, 1.292)]]); dn = halusi(P((.806, 0, 1.2205), (.838, 0, 1.1985), (.90, 0, 1.202), (.954, 0, 1.2065), (.996, 0, 1.2145), (1.038, 0, 1.2245), (1.057, 0, 1.241), (1.069, 0, 1.268), (1.0785, 0, 1.290)), 80)
    zu = lambda x: np.interp(x, up[:, 0], up[:, 2]); zd = lambda x: np.interp(x, dn[:, 0], dn[:, 2]); sr = lambda x: .812+.012*(x-.83)/.25; muka = halusi(P((.829, .700, 0), (.845, .672, 0), (.88, .657, 0), (.93, .653, 0), (.98, .662, 0), (1.02, .682, 0), (1.05, .712, 0), (1.068, .750, 0), (1.0785, .790, 0)), 60); dp = lambda x: np.maximum(sr(x)-np.interp(x, muka[:, 0], muka[:, 1]), .012)
    xs_ = .829+(1.0785-.829)*np.sin(np.linspace(0, np.pi/2, 34)); xs_[0] = .829; za, zb = (lambda x: np.interp(x, [.825, .953, 1.031, 1.079], [1.286, 1.289, 1.292, 1.2945])), (lambda x: np.interp(x, [.80, .953, .995, 1.012, 1.031, 1.079], [1.249, 1.2555, 1.262, 1.2665, 1.2685, 1.271]))
    def ring(x, off, z):
        """Titik muka pada ketinggian z (penampang tegak elips datar)."""
        zz = 1.283; ha, hb = max(zu(x)-zz, .004)+off, max(zz-zd(x), .004)+off; z = np.asarray(z, float); q = np.where(z > zz, (z-zz)/ha, (zz-z)/hb); q = np.clip(q, 0, 1); k = np.where(z > zz, 2.3, 2.7); return np.stack([np.full(z.shape, x), sr(x)-(dp(x)+off)*(1-q**k)**(1/2.4), z], -1)
    def bagian(nm, a, b, off, mat, n=16, xx=xs_, tepi=.004):
        R = []
        for x in xx:
            za_, zb_ = a(x), b(x); z = zb_+(za_-zb_)*(1-np.cos(np.linspace(0, np.pi, n)))/2; r_ = ring(x, off, z); i0, i1 = ring(x, off-tepi, z[:1]), ring(x, off-tepi, z[-1:]); R.append(np.vstack([i0, r_, i1]))
        loft(nm, R, mat, cermin=True, sudut=38, ujung=(False, False))
    bagian('Spion_Tutup', lambda x: zu(x)-.0002, lambda x: min(za(x), zu(x)-.001), 0, 'Plastik_Halus', 22); bagian('Spion_Celah', lambda x: min(za(x)+.004, zu(x)-.0004), lambda x: max(zb(x)-.004, zd(x)+.0002), -.0045, 'Hitam_Kilap', 8, tepi=.002); bagian('Spion_Dasar', lambda x: max(zb(x), zd(x)+.001), lambda x: zd(x)+.0002, -.001, 'Plastik_Halus', 16)
    xl = np.linspace(1.008, 1.0775, 22); bagian('Lampu_Sein_Spion', lambda x: za(x)-.0012, lambda x: np.interp(x, [1.008, 1.034, 1.079], [1.2905, 1.2715, 1.2735]), .0005, 'Lampu_Susu', 8, xl, .004); bagian('Lampu_Sein_Spion_Lis', lambda x: 1.2835, lambda x: 1.2800, .0011, 'Krom', 5, np.linspace(1.030, 1.076, 14), .002)
    # tutup sisi dalam dan bingkai belakang
    z = np.linspace(zd(.829)+.0002, zu(.829)-.0002, 24); a = ring(.829, -.0004, z); loft('Spion_Sisi_Dalam', [a, np.c_[np.full(24, .832), np.full(24, sr(.829)), z]], 'Plastik_Halus', cermin=True)
    L = [(x, zu(x)) for x in xs_[::2]]+[(x, zd(x)) for x in xs_[::-1][1::2]]; L = L if _luas(L) > 0 else L[::-1]; Xr = lambda a, b, n=0.: Vector((a, HALF_WB-(sr(a)+n), b)); from .bidang import duri
    k0 = bulat(_geser(L, .002), .012, 4); k1 = bulat(_geser(L, .011), .016, 5); k2 = bulat(_geser(L, .0135), .016, 5); mir = lambda K: [(-a, b) for a, b in K][::-1]; Xl = lambda a, b, n=0.: Vector((a, HALF_WB-(sr(-a)+n), b))
    for t, X, f in (('R', Xr, lambda K: K), ('L', Xl, mir)): duri(f'Spion_Bingkai_{t}', X, f(k0), 'Plastik_Halus', -.012, .003, .002, [f(k1)]); duri(f'Spion_Alas_{t}', X, f(k0), 'Plastik', -.014, -.009, 0); duri(f'Spion_Kaca_{t}', X, f(k2), 'Cermin', -.010, -.004, .0008)
    # lengan ke segitiga pintu
    R = []
    for x, s0, s1, z0_, z1_ in ((.862, .690, .806, 1.2015, 1.248), (.835, .688, .806, 1.2000, 1.247), (.812, .684, .800, 1.2035, 1.246), (.792, .676, .795, 1.2060, 1.248), (.772, .660, .790, 1.206, 1.252)):
        t = np.linspace(0, 2*np.pi, 29)[:-1]; sq = lambda v: np.sign(v)*np.abs(v)**.55; R.append(np.stack([np.full(28, x), (s0+s1)/2+(s1-s0)/2*sq(np.cos(t)), (z0_+z1_)/2+(z1_-z0_)/2*sq(np.sin(t))], 1))
    loft('Spion_Lengan', R, 'Plastik_Halus', tutup=True, ujung=(True, True), cermin=True, sudut=45)
def rel():
    """Rel atap hitam menempel rapat ke atap."""
    s = np.r_[1.166, 1.19, 1.22, 1.251, 1.30, 1.358, 1.464, np.linspace(1.676, 2.94, 9), 3.03, 3.132, 3.20, 3.258, 3.30, 3.325]; zt = halusi(P((0, 1.166, 1.6945), (0, 1.251, 1.736), (0, 1.358, 1.763), (0, 1.464, 1.776), (0, 1.676, 1.790), (0, 1.888, 1.797), (0, 2.1, 1.7995), (0, 2.522, 1.7995), (0, 2.943, 1.793), (0, 3.132, 1.7855), (0, 3.258, 1.767), (0, 3.325, 1.742)), 120); xc = np.interp(s, [1.10, 1.30, 1.6, 2.3, 2.8, 3.33], [.553, .572, .582, .580, .562, .533]); R = []
    for a, x in zip(s, xc):
        w = .0195*np.clip(min((a-1.150)/.10, (3.345-a)/.10), .28, 1)**.6; zz = np.interp(a, zt[:, 1], zt[:, 2]); za = lambda q: zatap(q, a); R.append([(x+w, a, za(x+w)-.006), (x+w, a, za(x+w)+.002), (x+w*.92, a, max(zz-.010, za(x+w)+.003)), (x+w*.55, a, zz-.0018), (x+w*.1, a, zz), (x-w*.45, a, zz-.0012), (x-w*.9, a, max(zz-.008, za(x-w)+.003)), (x-w, a, za(x-w)+.002), (x-w, a, za(x-w)-.006)])
    loft('Rel_Atap', R, 'Plastik_Halus', ujung=(True, True), cermin=True, sudut=40)
    for i, a in enumerate((1.62, 2.92)):
        x = np.interp(a, [1.10, 1.30, 1.6, 2.3, 2.8, 3.33], [.553, .572, .582, .580, .562, .533]); zz = np.interp(a, zt[:, 1], zt[:, 2]); q = [(x+.0200, a, zatap(x+.02, a)), (x+.0190, a, zz-.0098), (x+.011, a, zz-.0013), (x+.002, a, zz+.0005), (x-.0090, a, zz-.0008), (x-.0180, a, zz-.0078)]; loft(f'Rel_Atap_Celah_{i+1}', [np.array(q)-[0, .0012, 0], np.array(q)+[0, .0012, 0]], 'Gelap', cermin=True, tebal=.0004)
def antena():
    """Antena sirip hiu putih di belakang atap."""
    s0 = 3.075; Q = [(0, .003, .010, .016), (.018, .014, .013, .025), (.040, .021, .016, .031), (.080, .029, .019, .036), (.110, .044, .022, .039), (.150, .061, .023, .041), (.190, .067, .022, .041), (.236, .070, .019, .040), (.2385, .064, .016, .039), (.262, .012, .012, .030)]; R = []
    for d, h, w, wb in Q: z = zatap(0, s0+d)-.002; R.append([(x*wb if k == 0 else x, s0+d-0*(1-k), z+h*k) for x, k in ((-1, 0), (-w*.72, .18), (-w*.38, .5), (-w*.17, .82), (-w*.08, .96), (0, 1), (w*.08, .96), (w*.17, .82), (w*.38, .5), (w*.72, .18), (1, 0))])
    loft('Antena', R, 'Cat', ujung=(True, True), sudut=60)
def pijakan():
    """Penutup ambang putih yang masuk ke dalam di tengah, papan pijak hitam, dua lajur aluminium."""
    s = np.r_[.445, .50, .56, .62, .655, .672, .69, .705, .72, .738, .78, np.linspace(.9, 1.9, 9), 1.97, 2.03, 2.05, 2.068, 2.085, 2.10, 2.12, 2.14, 2.20, 2.27, 2.335]; zb = np.interp(s, BAWAH[:, 1], BAWAH[:, 2]); zb = np.where(s < .62, np.interp(s, [.44, .62], [.497, zb[3]]), zb); xb = np.array([SISI.f([(a, max(z, .47)+.02)])[0] for a, z in zip(s, zb)]); zp = np.interp(s, [.44, 2.336], [.3725, .3885]); c = mulus((s-.660)/.075)*mulus((2.135-s)/.085); xo = np.interp(s, [.44, .60, 2.2, 2.336], [.872, .893, .893, .885]); R = []
    for a, z, x, p, k, o in zip(s, zb, xb, zp, c, xo):
        xi = x-.050*k; ab = o-.006-(o-.006-(x-.062))*k; R.append([(x-.030, a, z+.012), (x-.010, a, z-.002), (x-.002, a, z-.006), (x+.001, a, z-.014), (x+.001-.004*k, a, z-.022-.008*(1-k)), (x+(xi-x)*.55*k+(ab-x)*.35*(1-k), a, z-.029-.02*(1-k)), (x+(xi-x)*k+(ab-x)*.7*(1-k), a, z-.040-.02*(1-k)), (ab-(.006*k), a, p+.030), (ab, a, p+.001), (ab-.03, a, p-.002)])
    R = np.array(R); loft('Ambang_Samping', R, 'Cat', cermin=True, sudut=42, tebal=.0018)
    for i in (0, -1): loft('Ambang_Ujung_'+'DB'[i], [R[i], np.repeat(np.array([[.76, R[i][0][1], .43]]), len(R[i]), 0)], 'Cat', cermin=True, sudut=40)
    s2 = np.r_[.437, .46, np.linspace(.55, 2.25, 14), 2.32, 2.338]; R = []; zp = np.interp(s2, [.44, 2.336], [.3725, .3885]); xo = np.interp(s2, [.437, .46, .60, 2.2, 2.32, 2.338], [.860, .876, .8985, .8985, .890, .876])
    for a, p, o in zip(s2, zp, xo): R.append([(.70, a, p-.003), (o-.012, a, p), (o-.004, a, p-.0015), (o, a, p-.006), (o+.0005, a, p-.020), (o-.002, a, p-.034), (o-.007, a, p-.0405), (o-.016, a, p-.0425), (.70, a, p-.0425)])
    loft('Pijakan_Samping', R, 'Plastik', tutup=True, ujung=(True, True), cermin=True, sudut=42)
    s3 = np.linspace(.70, 2.10, 16); p3 = np.interp(s3, [.44, 2.336], [.3725, .3885])
    for i, d in enumerate((.017, .031, .045)): loft(f'Pijakan_Lajur_{i+1}', [np.c_[np.full(16, .8985-d+w), s3, p3+h] for w, h in ((-.0045, -.001), (-.0040, .0022), (.0040, .0022), (.0045, -.001))], 'Alumunium', cermin=True, sudut=40)
def sunroof():
    """Kaca sunroof hitam rata atap; lebar dan tepi depan dari foto P1, panjang dari bukaan plafon."""
    q = lambda d: bulat([(-.418+d, 1.285+d), (.418-d, 1.285+d), (.418-d, 1.735-d), (-.418+d, 1.735-d)], .035-d, 6); from .bodi import ATAP
    lembar('Sunroof_Karet', ATAP, q(-.006), [q(.002)], mat='Karet', h=.04, r=.001, sisip=.004, naik=.0022, cermin=False); lembar('Sunroof_Kaca', ATAP, q(.0025), mat='Kaca_Gelap', h=.04, r=.0012, sisip=.004, naik=.0040, cermin=False)
def wiper():
    """Dua wiper depan: karet, bilah, lengan, poros (letak dari P1)."""
    T = Tp(KACAD, 'P1', m=(-1.6, .2))
    for nm, bl, lg, pv in (('Kanan', '1008,450.5 1060,447.5 1120,444 1196,441', '965,453 1010,447 1060,443.5 1108,443', '963,452.5'), ('Kiri', '1262,452 1330,449 1400,445.5 1452,443', '1207,450 1255,446 1310,443.5 1356,443.5', '1205,449.5')):
        lis(f'Wiper_Karet_{nm}', T, bl, .005, 'Karet', .0005, .006, rt=.001, cermin=False); lis(f'Wiper_Bilah_{nm}', T, bl, np.array([.007, .013, .013, .007]), 'Plastik', .006, .017, rt=.003, cermin=False); lis(f'Wiper_Lengan_{nm}', T, lg, np.array([.024, .018, .013, .010]), 'Plastik_Halus', .017, .027, rt=.003, cermin=False)
        a, s = T.px(pv)[0]; benda_putar(f'Wiper_Poros_{nm}', (a, s-.004, float(KACAD.f([(a, s)])[0])-.01), (0, -.5, .87), [(-.02, .016), (.026, .016), (.032, .013), (.034, .001)], 'Plastik_Halus', 24, cermin=False)
def semua(): kaca(); gagang(); bensin(); spion(); rel(); antena(); pijakan(); sunroof(); wiper()
