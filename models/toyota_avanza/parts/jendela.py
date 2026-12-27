"""Kaca samping, bingkai hitam, talang air, gagang pintu, tutup bensin, spion, antena, sekirt. Kontur dibaca dari foto samping e05."""
import bmesh
from mathutils import Vector
from .bentuk import *
from .bodi import S5, K5, BARIS, _sabuk, _off, halusi
from .tambal import loft
from .alat import bulat, lingkar, _geser, _luas
from .bantu import cor
from .common import new_obj, B
from .kolong import pipa
from .dasar import _rapi, satu_sisi
def bl(P, r, n=6): return bulat([tuple(p) for p in P], r, n)
def rata(P):
    """Buang tikungan sisa: haluskan kontur kaca tetap di titik ukur."""
    return [tuple(p) for p in P]
ATAS_D = '361,364 366,358.5 380,350.5 400,338 420,326.5 440,315 460,304.5 480,296 500,291 520,288.3 550,286.6 580,285.6 637,284.8'
ATAS_B = '637,284.8 700,283.4 760,283.6 800,284.4 830,285.8 846,288 856,291 866,294.8'
def hal(s, n): return halusi(np.c_[np.zeros(len(s.split())), K5(s)], n)[:, 1:]
def kaca():
    kw = dict(mat='Cat_Hitam', h=.030, r=.0014, sisip=.010, celah=.0012); kg = dict(mat='Kaca', h=.035, r=.0008, sisip=.003, naik=-.0045)
    at, ab = hal(ATAS_D, 26), hal(ATAS_B, 22); sb = lambda a, b, d=0.: np.array(_sabuk(a, b, 14))+[0, d]
    # pintu depan
    g1 = bl(np.vstack([K5('430,399 428.5,342 445,331.5 460,323 480,312.5 500,304.5 520,300.5 560,298.5 616.6,297.6 605.5,397')]), [.004, .02, .05, .08, .10, .10, .08, .03, .012, .004]); sg = K5('351.5,408 358.5,374')
    lembar('Bingkai_Pintu_Depan', KACA, np.vstack([sg, at, K5('632.8,340'), [(1.528, 1.117)], sb(1.50, .45)[1:-1]]), [g1], **kw); lembar('Kaca_Pintu_Depan', KACA, _geser(_ccw(g1), -.006), **kg)
    lembar('Segitiga_Spatbor', KACA, bl(np.vstack([K5('313,411.5 357,375'), sg[::-1][1:]*1.0-[.004, 0]]), [.012, .003, .002]), **kw)
    # pintu belakang
    g2 = bl(K5('651.5,395 656.8,297.4 700,296.2 760,296.4 820,297.5 838.5,299.5 850,350 850.5,392'), [.004, .012, .05, .05, .04, .02, .06, .004]); pc = K5('866.6,295.4 898,385.6')
    lembar('Bingkai_Pintu_Belakang', KACA, np.vstack([K5('637.6,284.8'), ab[1:-1], pc, sb(2.56, 1.56)[1:-1], [(1.537, 1.1175)], K5('634,340')]), [g2], **kw); lembar('Kaca_Pintu_Belakang', KACA, _geser(_ccw(g2), -.006), **kg)
    # list karet sabuk
    for n, a, b in (('Depan', .418, 1.527), ('Belakang', 1.537, 2.583)):
        q = np.array(_sabuk(a, b, 24)); lembar('List_Sabuk_'+n, KACA, np.vstack([q-[0, .0005], q[::-1]+[0, .026]]), mat='Plastik_Halus', h=.03, r=.0018, sisip=.006, naik=.0022)
    # kaca seperempat + pita hitam di bawah pilar C
    q0 = hal('868,295.6 904,296.8 934,302 970,315 1000,328.5 1030,343.5 1053,354.5', 24); bw = hal('1053,354.5 1040,363 1020,370.5 1000,375.5 960,381.3 940,383 899.5,384.8', 18); lu = np.vstack([q0, bw[1:]])
    g3 = bl(K5('887,305 912,306 940,312 975,325.5 1003,340 1015,349 1012,356 985,362.5 945,367 917,368 906,362 896,336'), [.03, .05, .1, .1, .05, .02, .02, .06, .1, .04, .04, .1])
    lembar('Kaca_Seperempat_Frit', KACA, lu, [g3], mat='Frit', h=.03, r=.0012, sisip=.008, celah=.0014, naik=-.001); lembar('Kaca_Seperempat', KACA, g3, mat='Kaca', h=.035, r=0, sisip=0, naik=-.0013)
def _ccw(P): P = [tuple(p) for p in P]; return P if _luas(P) > 0 else P[::-1]
def pita():
    """Pita hitam mengilap dari ujung kaca seperempat ke pilar belakang."""
    a = hal('1054,353.2 1075,352.7 1097.5,352.4', 10); b = hal('1111,366.3 1085,366.8 1060,367.7 1040,370.8 1015,375.5 990,379.5 962,382.8', 18); c = hal('1000,377 1021,372 1041,364.5 1054,356', 12)
    lembar('Pita_C_Hitam', KACA, np.vstack([a, b, c]), mat='Cat_Hitam', h=.02, r=.0014, sisip=.008, celah=.0008)
def talang():
    """Talang air akrilik asap di atas kaca pintu; menempel di bingkai, bibir bawah menonjol."""
    def bilah(nama, ata, baw, n=34, akhir=(1., 1.)):
        A, Bw = hal(ata, n), hal(baw, n); R = []
        for t, tn in ((0, .0015), (.04, .0045), (.12, .0075), (.35, .0125), (.62, .0165), (.85, .0185), (.95, .0180), (1., .0160), (.99, .0135)):
            q = A*(1-t)+Bw*t; u = np.linspace(0, 1, n); w = np.minimum(1, np.minimum(u/.05, (1-u)/.05)); w = np.sqrt(np.clip(w*(2-w), 0, 1)); w = np.maximum(w, np.where(u < .5, 1-akhir[0], 1-akhir[1])); R.append(KACA.X(q, .0015+(tn-.0015)*w))
        loft(nama, np.array(R), 'Asap', cermin=True, sudut=50, tebal=.0016)
    bilah('Talang_Air_Depan', '364,360.5 380,351.2 400,338.8 420,327.3 440,315.8 460,305.3 480,296.8 500,291.8 520,289.1 550,287.4 580,286.4 636.4,285.6', '362,369 380,361.5 400,354 420,345.5 440,337 460,328.8 480,321.5 500,316 520,313 550,311.2 580,310.2 635.4,309', akhir=(1., .25))
    bilah('Talang_Air_Belakang', '638.4,285.6 700,284.2 760,284.4 800,285.2 830,286.6 846,288.8 856,291.8 865,296', '637.4,309 700,307.8 760,306.8 800,306 830,305.6 846,305.2 856,303.6 862.5,300', akhir=(.25, 1.))
GAG = ((1.192, 1.441, 1.003, 1.276), (2.280, 2.522, 1.0415, 2.376))                       # s depan, s belakang, z tengah, s tengah cekungan
def _alas(q, a, b, z): h = (b-a)/2-.018; u = np.maximum(np.abs(q[:, 0]-(a+b)/2)-h, 0); return np.hypot(u, q[:, 1]-z-(q[:, 0]-(a+b)/2)*.045)
def cekungan(q, y):
    """Cekungan jari bulat (jari-jari 55 mm, dalam 19 mm) dan alur dangkal keliling gagang."""
    for a, b, z, c in GAG: r = np.hypot(q[:, 0]-c, q[:, 1]-z+.002)/.055; y = y-np.maximum(.019*mulus((1.03-r)/.50), .0045*mulus((.0265-_alas(q, a, b, z))/.007))
    return y
def baris_cekungan():
    o = []
    for a, b, z, c in GAG:
        for k in (.3, .53, .68, .83, .96, 1.04): t = np.linspace(0, 2*np.pi, 37); o.append(np.c_[c+.055*k*np.cos(t), z-.002+.055*k*np.sin(t)])
        for d in (.019, .023, .027): h = (b-a)/2-.018; m = (a+b)/2; L = lambda u: z+(u-m)*.045; t = np.linspace(-np.pi/2, np.pi/2, 9); o.append(np.vstack([np.c_[m+h+d*np.cos(t), L(m+h)+d*np.sin(t)], np.c_[m-h-d*np.cos(t), L(m-h)-d*np.sin(t)*-1*-1][::1]*1.0, [(m+h, L(m+h)-d)]]))
    return o
def gagang():
    """Gagang tarik sewarna bodi: batang melengkung bertumpu di dua kaki, plus rumah kunci di ujung belakang gagang depan."""
    for nm, (a, b, z, c) in zip(('Depan', 'Belakang'), GAG):
        L = b-a; R = []; ks = b-.052
        for bagian, u0, u1 in (('Gagang_Pintu_'+nm, 0., (ks-a)/L-.0025), ('Tutup_Kunci_'+nm, (ks-a)/L, 1.)):
            R = []; us = u0+(u1-u0)*(1-np.cos(np.linspace(0, np.pi, 26)))/2
            for i, u in enumerate(us):
                s = a+L*u; x0 = np.interp(s, BAHU[:, 1], BAHU[:, 0])-.004; e = min(1, max(0, min((u-u0)*L/.008, 1.))); f = min(1, max(0, (u1-u)*L/.008)); w = np.sqrt(max(0, 1-(1-min(e, f))**2)); hz = .0170*(.35+.65*w); nk = .029-.011*(2*u-1)**2; tb = .013*(.25+.75*w)
                if i in (0, 25): hz, tb = hz*.55, tb*.45
                kaki = max(0, 1-min(u, 1-u)*L/.052); dl = nk-2*tb*(1-kaki)-kaki*(nk+.004)
                t = np.linspace(0, 2*np.pi, 21)[:-1]; ct, st = np.cos(t), np.sin(t); sq = lambda v, p: np.sign(v)*np.abs(v)**p
                X = np.where(ct > 0, nk-tb+tb*sq(ct, .62), dl+(nk-tb-dl)*(1+sq(ct, .5))); R.append([(x0+X[j]-.10*hz*sq(st, .62)[j], s, z+hz*sq(st[j], .62)+(u-.5)*L*.045) for j in range(20)])
            loft(bagian, R, 'Cat', tutup=True, ujung=(True, True), cermin=True, sudut=48)
def bensin():
    c, r = (2.910, .906), .0935; satu_sisi(lembar('Tutup_Bensin', SISI, lingkar(*c, r, 72), mat='Cat', baris=BARIS, h=.02, r=.0018, sisip=.008, celah=.0014), -1); pipa('Engsel_Bensin', [(-.820, 2.812, .906), (-.800, 2.822, .906), (-.800, 2.850, .906), (-.8300, 2.862, .906)], .004, 'Besi_Gelap')
def spion():
    """Spion bermotor: tutup sewarna bodi, rumah hitam, lampu sein, kaca, dan kaki di pintu. Ukuran dari foto depan + samping."""
    X0, X1 = .803, 1.013; kx = [.803, .846, .916, .974, 1.004, 1.013]; zt = lambda x: np.interp(x, _h[0], _h[1]); 
    up = halusi([(.803, 0, 1.2485), (.846, 0, 1.2525), (.916, 0, 1.242), (.974, 0, 1.2235), (1.013, 0, 1.199)], 60); dn = halusi([(.812, 0, 1.092), (.845, 0, 1.090), (.885, 0, 1.0935), (.945, 0, 1.108), (.992, 0, 1.127), (1.010, 0, 1.160), (1.0135, 0, 1.1985)], 60)
    zu = lambda x: np.interp(x, up[:, 0], up[:, 2]); zd = lambda x: np.interp(x, dn[:, 0], dn[:, 2]); zc = lambda x: np.interp(x, [.803, .812, .826, .850, .90, .96, 1.013], [1.206, 1.172, 1.157, 1.1555, 1.1655, 1.180, 1.194])
    _fr = halusi([(.803, .548, 0), (.815, .520, 0), (.840, .507, 0), (.880, .513, 0), (.925, .535, 0), (.965, .573, 0), (.995, .624, 0), (1.010, .665, 0), (1.013, .690, 0)], 80); sr = lambda x: .668+.030*(x-.80)/.21; dp = lambda x: np.maximum(sr(x)-np.interp(x, _fr[:, 0], _fr[:, 1]), .010)
    xs_ = X0+(X1-X0)*np.sin(np.linspace(0, np.pi/2, 26)); n = 25; K, T, Rm = [], [], []
    def ring(x, off, t):
        zz = (zu(x)+zd(x))/2+.012; ha, hb = zu(x)-zz, zz-zd(x); c, s = np.cos(t), np.sin(t); return np.stack([np.full(len(t), x), sr(x)-(dp(x)+off)*np.abs(s)**.72, zz+np.where(c > 0, (ha+off)*np.abs(c)**.80, -(hb+off)*np.abs(c)**.70)], 1)
    tt = np.linspace(0, np.pi, 400); H = []
    for x in xs_: H.append(ring(x, 0, np.linspace(0, np.pi, n)))
    H = np.array(H); dl = H[0].copy(); dl[:, 1] = sr(X0)-(sr(X0)-dl[:, 1])*.80; dl[:, 0] = X0-.004; dl[:, 2] = 1.17+(dl[:, 2]-1.17)*.86; pus = np.tile([X0-.005, .61, 1.17], (n, 1)); loft('Spion_Rumah', np.concatenate([pus[None], dl[None], H]), 'Plastik_Halus', cermin=True, sudut=42)
    for i, x in enumerate(xs_[:-1]):
        P = ring(x, .0016, tt); j = np.where(P[:, 2] >= zc(x))[0]; j = j[-1] if len(j) else 1; q = np.linspace(.0, tt[j], 18); T.append(ring(x, .0016, q))
    e = T[-1]*1.0; e[:, 0] = 1.0142; e[:, 1:] = e.mean(0)[1:]+(e[:, 1:]-e.mean(0)[1:])*.5; T = np.array(T+[e]); i0 = T[0].copy(); i0[:, 0] -= .003; i0[:, 1] += .003; loft('Spion_Tutup', np.concatenate([i0[None], T]), 'Cat', cermin=True, sudut=45, tebal=.0014)
    # lampu sein
    S = []
    for x in np.linspace(.928, 1.000, 14):
        P = ring(x, .0022, tt); w = np.sqrt(max(0, 1-((x-.964)/.0365)**2)); zm = np.interp(x, [.928, 1.0], [1.1245, 1.1475]); u = np.linspace(zm+.0065*w+.0003, zm-.0065*w-.0003, 8); k = tt > np.pi*.5; S.append(np.stack([np.interp(-u, -P[k][:, 2], P[k][:, c]) for c in range(3)], 1))
    loft('Lampu_Sein_Spion', S, 'Lensa_Bening', cermin=True, sudut=50, tebal=.001)
    # bingkai belakang dan kaca
    L = [(x, zu(x)) for x in xs_[::2]]+[(x, zd(x)) for x in xs_[::-1][1::2]]; L = _rapi(L, .002); L = L if _luas(L) > 0 else L[::-1]
    def lk(d, ds, isi=1.): q = bulat(_geser(L, d), .02*isi, 3) if d > .008 else [p for p in _geser(L, d) for _ in range(3)]; return [(x, sr(min(max(x, .8), 1.02))+ds, z) for x, z in q]
    D = [lk(0, 0), lk(.0025, .0035), lk(.007, .0035)]; n3 = [lk(.0095, -.002), lk(.010, -.012)]; loft('Spion_Bingkai', np.array(D+n3), 'Plastik_Halus', tutup=True, cermin=True, sudut=40)
    q = bulat(_geser(L, .0105), .03, 6); bm = bmesh.new(); cor(bm, lambda a, b, h=0.: Vector(B(a, sr(a)-.0085+h, b)), q, (), 0., .002, 0, .0006); new_obj('Spion_Kaca', bm, 'Cermin', mirror=True, sharp_angle=40)
    # kaki
    kk = [((.880, .600, 1.112), .034, .066), ((.872, .600, 1.098), .034, .067), ((.858, .599, 1.080), .036, .072), ((.840, .598, 1.062), .039, .080), ((.822, .599, 1.048), .040, .087), ((.804, .600, 1.040), .038, .088), ((.780, .600, 1.034), .036, .084)]; R = []
    for (x, s, z), a, b in kk: t = np.linspace(0, 2*np.pi, 25)[:-1]; R.append([(x+a*.62*np.sign(np.cos(k))*abs(np.cos(k))**.7, s+b*np.sign(np.sin(k))*abs(np.sin(k))**.7, z-a*.70*np.sign(np.cos(k))*abs(np.cos(k))**.7) for k in t])
    loft('Spion_Kaki', R, 'Plastik_Halus', tutup=True, ujung=(True, True), cermin=True, sudut=45)
def antena():
    """Antena sirip hiu."""
    P = [(2.772, 1.6345, .004, .008), (2.79, 1.6455, .012, .016), (2.825, 1.6600, .020, .024), (2.887, 1.6800, .027, .030), (2.925, 1.6900, .028, .032), (2.945, 1.6960, .026, .031), (2.950, 1.6900, .022, .028)]; R = []
    for s, zt, w, wb in P:
        z0 = ATAP.f([(0, s)])[0]-.002; h = max(zt+.004-z0, .003); R.append([(x*wb if k == 0 else x, s-(.010 if s > 2.94 else 0)*(1-k), z0+h*k) for x, k in ((-1, 0), (-w*.72, .18), (-w*.38, .5), (-w*.17, .82), (-w*.08, .96), (0, 1), (w*.08, .96), (w*.17, .82), (w*.38, .5), (w*.72, .18), (1, 0))])
    loft('Antena', R, 'Cat', ujung=(True, True), sudut=60)
def sekirt():
    """Ambang bawah pintu (sewarna bodi) dengan lipatan masuk ke lantai."""
    ss = np.r_[np.linspace(.415, .60, 7), np.linspace(.75, 2.0, 9), np.linspace(2.15, 2.335, 7)]; R = []
    for s in ss:
        z1 = np.interp(s, BAWAH[:, 1], BAWAH[:, 2])+.004; x1 = SISI.f([(s, z1+.02)])[0]; zb = np.interp(s, [.38, .50, 1.5, 1.8, 2.34], [.218, .222, .236, .243, .252]); R.append([(x1-.030, s, z1+.030), (x1-.012, s, z1+.004), (x1-.006, s, z1-.004), (x1-.0015, s, z1-.013), (x1+.001, s, (z1*.6+zb*.4)), (x1-.002, s, zb+.022), (x1-.008, s, zb+.008), (x1-.018, s, zb), (x1-.05, s, zb-.002), (x1-.10, s, zb+.006)])
    loft('Ambang_Bawah', R, 'Cat', cermin=True, sudut=40, tebal=.002)
