"""Samping: lubang udara dua tingkat, mulut bahu, jendela, spion, gagang, wiper, antena."""
from .kecil import *
from . import bodi
from .bentuk import *
from .kulit import kulit
_urut = lambda L, k=1: L[np.argsort(L[:, k])]
def _bil(a, b, c, d): return lambda u, v: (a*(1-u)+b*u)*(1-v)+(d*(1-u)+c*u)*v          # segi empat a-b-c-d
def lubang():
    # jaring atas (M2-M1-M4-M3) dan bawah, masing-masing agak masuk; bilah karbon mendatar di antaranya
    ms = np.array([-.020, .004, 0]); f = _bil(M2+ms, M1+ms+[-.012, 0, 0], M4+ms+[-.012, 0, 0], M3+ms); n = lambda w: np.array([.93, -.36, 0])*w; sarang('Lubang_Atas_Sarang', lambda u, v, w=0.: B(*(f(u/.10, v/.24)+n(w))), [(0, 0), (.10, 0), (.10, .24), (0, .24)], .0145, alas=.02)
    A3, A4, C5, C6 = P(.838, 1.780, .300), P(.888, 1.880, .272), M6, M5; f2 = _bil(A3+ms*.6, A4+ms*.6, C5+ms*.6, C6+ms*.6); sarang('Lubang_Bawah_Sarang', lambda u, v, w=0.: B(*(f2(u/.14, v/.17)+n(w))), [(0, 0), (.14, 0), (.14, .17), (0, .17)], .0145, alas=.02)
    G = [[tuple(p) for p in r] for r in ((P(.800, 1.735, .352), P(.832, 1.728, .346), P(.838, 1.735, .340)), (P(.812, 1.800, .328), P(.866, 1.785, .322), P(.874, 1.792, .315)), (P(.840, 1.880, .306), P(.890, 1.862, .302), P(.898, 1.872, .294)), (P(.850, 1.930, .298), P(.893, 1.905, .294), P(.900, 1.905, .288)))]; muka_kisi('Lubang_Bilah', G, 'Karbon', .010, True, bevel=None) if False else muka_kisi('Lubang_Bilah', G, 'Karbon', .010, True)
    G = [[tuple(_bil(M4, M7, M7+[0, .001, -.001], M6)(u, v)+np.array([.012*math.sin(math.pi*u)*(1-v)*1.0, 0, 0])) for u in np.linspace(0, 1, 9)] for v in np.linspace(0, 1, 9)]; muka_kisi('Lubang_Bidang_Segitiga', G, 'Karbon', .003, True)
    for nm, L in (('Belakang', lurus(M1, M4, 8)), ('Atas', lurus(M2, M1, 5)), ('Bawah', lurus(A4, C5, 8)), ('Depan', lurus(M2, M3, 8)), ('Depan_Bawah', lurus(A3, C6, 8))): muka_kisi('Lubang_Dinding_'+nm, [[tuple(p), tuple(p+[-.028, .006, 0])] for p in L], 'Hitam', .0015, True, uv=0)
    muka_kisi('Lubang_Lantai', [[tuple(a), tuple(b)] for a, b in zip(lurus(M5, M6, 6)+[0, 0, .004], lurus(P(.76, 1.64, .17), P(.80, 1.85, .15), 6))], 'Karbon', .002, True)
def bahu():
    """Lubang oval di bahu: rata dengan bodi, dinding gelap, pipa pengisian berjaring di dalamnya (foto D1, A2, E1)."""
    M = bodi.QUA['M']; C = np.vstack(bodi.lbB); C = C[:-1] if np.linalg.norm(C[0]-C[-1]) < 1e-6 else C; c = C.mean(0); k = M.ke(C); N = np.array([nrm(M, q) for q in k]); n = N.mean(0); n /= np.linalg.norm(n); o = C-c; o -= (o@n)[:, None]*n; o /= np.linalg.norm(o, axis=1)[:, None]
    bm = bmesh.new(); kisi(bm, [C+o*.0005-N*.004, C+o*.0005+N*.0008, C-o*.002+N*.0014, C-o*.005+N*.0002, C-o*.006-N*.010], True); jd('Mulut_Bahu_Cincin', bm, 'Hitam_Kilap', True, uv=0); corong('Mulut_Bahu', C-o*.005-N*.006, -n*.062, 'Hitam', .92, h=.01)
    d = n*.80+np.array([.42, -.42, .10]); d /= np.linalg.norm(d); p = B(*(c-n*.050+np.array([.010, -.010, 0]))); ar = B(*(c+d))-B(*c)
    for nm, pr, m in (('Pipa', [(0, .040), (.026, .040), (.0285, .0385), (.0285, .036), (.026, .0345), (.012, .034)], 'Baja'), ('Saringan', [(.0125, .034), (.0135, .020), (.014, .0004)], 'Aluminium')): bm = bmesh.new(); putar(bm, p, ar, pr, 28, False); jd('Mulut_Bahu_'+nm, bm, m, True, uv=0)
def pintu():
    M = bodi.PIN['M']; X = di(M, (.862, 1.662, .637), (0, 1, .02)); pel('Gagang_Cekung', X, [(-.086, -.018), (.076, -.018), (.088, 0), (.076, .018), (-.080, .018), (-.092, 0)], 'Gelap', -.001, .0012, 0, cermin=True, uv=0, kisi_=.02, sr=.004); pel('Gagang', X, [(-.080, -.013), (.036, -.013), (.036, .013), (-.074, .013), (-.084, 0)], 'Hitam_Kilap', .001, .0055, .0016, cermin=True, sr=.003, uv=0, kisi_=.03); pel('Gagang_Panah', X, [(-.03, -.003), (0, -.003), (0, -.008), (.016, 0), (0, .008), (0, .003), (-.03, .003)], 'Merah', .0054, .0062, 0, cermin=True, uv=0)
    for i, p in enumerate(((.837, 1.686, .553), (.834, 1.645, .468), (.831, 1.594, .383))):
        X = di(M, p, (0, 1, 0)); pel(f'Pintu_Lubang_{i}', X, lingkar(0, 0, .0205, 28), 'Hitam', -.001, .0016, .0005, cermin=True, uv=0); bm = bmesh.new()
        for r, k in ((.0065, 5), (.0140, 10)):
            for j in range(k): t = j*math.tau/k; a = X(r*math.cos(t), r*math.sin(t), .0014); putar(bm, a, X(0, 0, 1)-X(0, 0, 0), [(0, .0024), (.0004, .0023), (.0005, .0002)], 8)
        jd(f'Pintu_Lubang_{i}_Titik', bm, 'Gelap', True, uv=0)
    for n, m_, p in (('A', bodi.SMP['M'], (.82, 1.841, .618)), ('B', bodi.SMP['M'], (.915, 2.063, .314)), ('C', bodi.SMP['M'], (.92, 2.985, .665))): pel('Kancing_Kecil_'+n, di(m_, p, (0, .3, 1)), bulat([(-.016, 0), (0, .009), (.016, 0), (0, -.009)], .005, 4), 'Baja', -.001, .0022, .0006, cermin=True, uv=0)
    bauts('Pelat_Belakang_Baut', [((float(bodi.PLT['M'].X(bodi.PLT['M'].ke(np.array([[.94, s, z]])))[0][0]), s, z), (1, 0, 0)) for s, z in ((3.06, .52), (3.085, .52), (3.075, .34), (3.10, .34))], 'Hitam', r=.0036, h=.0010)
def jendela():
    M = bodi.KSP['M']; W = _urut(np.vstack([kTb1, kTb2])); A = _urut(kTo); b = lambda s: float(np.interp(s, W[:, 1], W[:, 2])); a = lambda s: float(np.interp(s, A[:, 1], A[:, 2])); f = lambda s, z, w: (lambda q: tuple(M.X(q[None])[0]+nrm(M, q)*w))(M.ke(np.array([[.7, s, z]]))[0]); nn = lambda s, z: nrm(M, M.ke(np.array([[.7, s, z]]))[0])
    # pilar belakang jendela + tiga bilah di jendela kecil belakang
    d = lambda s, t: b(s)+.003+(a(s)-b(s)-.006)*t; muka_kisi('Pilar_B', [[f(s0+k*t, d(s0+k*t, t), .0012) for t in np.linspace(0, 1, 9)] for s0, k in ((1.420, .055), (1.445, .055), (1.470, .055), (1.500, .055))], 'Karbon_Doff', .001, True); S = np.linspace(1.50, 1.985, 26); muka_kisi('Panel_Jendela', [[f(s, d(s, t), .0006) for t in np.linspace(0, 1, 8)] for s in S], 'Hitam_Kilap', .0008, True, uv=0)
    for i, s0 in enumerate((1.560, 1.645, 1.730)):
        G = [[f(s0+q+.05*t, d(min(1.96, s0+q+.05*t), .06+.88*t), w) for q, w in ((0, .001), (.004, .0060), (.045, .0150), (.052, .0130), (.030, .0040))] for t in np.linspace(0, 1, 9)]; lof(f'Jendela_Bilah_{i}', G, 'Hitam', True, sudut=60, uv=0)
    muka_kisi('Pilar_Depan', [[f(s0+k*t, d(s0+k*t, t), .0012) for t in np.linspace(0, 1, 9)] for s0, k in ((.505, .13), (.522, .13), (.545, .13))], 'Karbon_Doff', .001, True); S = np.linspace(.60, 1.475, 34)
    muka_kisi('Bingkai_Kaca_Atas', [[f(s, a(s)-q, .0010) for q in (.003, .018, .034)] for s in np.linspace(.665, 1.475, 34)], 'Karbon_Doff', .0006, True); muka_kisi('Bingkai_Kaca_Bawah', [[f(s, b(s)+q, .0010) for q in (.003, .016, .030)] for s in S], 'Karbon_Doff', .0006, True)
    bauts('Baut_Kaca', [(f(s, a(s)-.019, .0014), nn(s, a(s)-.019)) for s in np.linspace(.74, 1.42, 7)]+[(f(s, b(s)+.016, .0014), nn(s, b(s)+.016)) for s in np.linspace(.64, 1.42, 7)], 'Baja', .0045, .0013)
    X = di(M, (.72, 1.10, .885), (0, 1, 0)); pel('Kaca_Geser_Bingkai', X, bulat([(-.13, -.075), (.13, -.075), (.13, .070), (-.10, .070)], .02, 4), 'Hitam', .0008, .0040, .0008, [bulat([(-.118, -.064), (.118, -.064), (.118, .059), (-.092, .059)], .016, 4)[::1]], cermin=True, uv=0, kisi_=.05)
def spion():
    a, b = P(.900, .560, .785), P(1.094, .762, .786); d = b-a; l = np.linalg.norm(d); u = d/l; v = np.array([-u[1], u[0], 0]); n = 22; G = []; H = []
    for t in np.linspace(0, 1, n):
        k = max(1e-3, (math.sin(math.pi*min(1, t*.86+.0)))**.42 if t < .58 else (1-((t-.58)/.42)**2.6*.72)); w = .068*k if t > .02 else .012; h = .040*k if t > .02 else .008; c = a+d*t
        # sisi depan membulat, sisi belakang rata (kaca)
        r = [(math.cos(q), math.sin(q)) for q in np.linspace(0, math.tau, 28, endpoint=False)]; G.append([tuple(c+v*(w*x*(1.0 if x < 0 else .55))+np.array([0, 0, h*(y if y > 0 else y*.92)])) for x, y in r])
    lof('Spion', G, 'Cat_Hijau', True, sudut=60, uv=0); G = [[tuple(np.array(p)+np.array([0, 0, -.0012])+(np.array(p)-(a+d*t))*.012) for p in r[14:]+r[:1]] for r, t in zip(G, np.linspace(0, 1, n))]; muka_kisi('Spion_Bawah', G, 'Karbon', .0008, True)
    L = halusi(np.array([(.836, .682, .668), (.880, .668, .650), (.930, .660, .649), (.968, .660, .672), (.985, .662, .715), (.992, .664, .755)]), 24); T = np.gradient(L, axis=0); G = []
    for p, t in zip(L, T): t = t/np.linalg.norm(t); e = np.array([0., 1, 0]); m = np.cross(t, e); m /= np.linalg.norm(m); G.append([tuple(p+e*.024*math.cos(q)+m*.0085*math.sin(q)) for q in np.linspace(0, math.tau, 14, endpoint=False)])
    lof('Spion_Tangkai', G, 'Karbon', True, sudut=60); c = a+d*.52+v*.0385; pel('Spion_Kaca', lambda x, y, w=0.: B(*(c+u*x+np.array([0, 0, y])+v*w)), [(-.095, -.024), (.090, -.028), (.096, .022), (-.090, .024)], 'Krom', -.004, .0012, .0005, cermin=True, sr=.012, uv=0)
def atap():
    M = bodi.KACAD['M']; f = lambda x, s, w: (lambda q: M.X(q[None])[0]+nrm(M, q)*w)(M.ke(np.array([[abs(x), s, 1.]]))[0])*np.array([math.copysign(1, x), 1, 1]); a, b = f(-.03, -.165, .016), f(.30, .05, .024); lof('Wiper_Lengan', [[(p[0]+w*.5*math.cos(t), p[1]+w*math.cos(t), p[2]+w*.5*math.sin(t)) for t in np.linspace(0, math.tau, 10, endpoint=False)] for p, w in ((a, .012), (a*.5+b*.5+[0, 0, .006], .008), (b, .005))], 'Hitam', uv=0); L = [f(.02+.54*t, -.055+.13*t, .008) for t in np.linspace(0, 1, 12)]; muka_kisi('Wiper_Bilah', [[tuple(p-[0, .005, 0]), tuple(p+[0, 0, .008]), tuple(p+[0, .005, 0])] for p in L], 'Karet', .002, uv=0)
    T_ = bodi.ATP['M']; g = lambda x, s: float(T_.X(T_.ke(np.array([[abs(x), s, 1.1]])))[0][2]); bm = bmesh.new()
    for x, s, h in ((.17, 1.62, .035), (-.17, 1.62, .035), (-.24, 1.72, .30)): p = B(x, s, g(x, s)-.002); putar(bm, p, Vector((0, 0, 1)), [(0, .018), (.008, .016), (.012, .008), (h*.4, .0032), (h, .0022)], 14)
    jd('Antena', bm, 'Hitam', uv=0); X = di(T_, (.0, 1.16, 1.15), (1, 0, 0)); q = bulat([(-.21, -.20), (.21, -.20), (.21, .20), (-.21, .20)], .03, 5); q = [tuple(p) for p in rapat(q, .03)]; from .alat import _geser; pel('Palka_Atap', X, q, 'Hitam', -.002, .0012, 0, [rapat(_geser(q, .0022), .03)], uv=0)
    bauts('Kaca_Depan_Baut', [(tuple(f(x, s, .001)), (0, -.5, .85)) for x, s in ((.60, .70), (.36, .625), (.66, .52), (.71, .32))], 'Hitam', r=.006, h=.002)
BAGIAN = dict(lubang_samping=lubang, bahu=bahu, pintu_detail=pintu, jendela=jendela, spion=spion, atap_kecil=atap)
