"""Grip dan rumah saklar Vario 160 ABS (35200-K2S-N11 kiri, 35130-K2S-N11 kanan). Ukuran dari ukur/ukur_saklar.py.
Sumbu: t = sepanjang setang ke luar, v = ke atas, n = ke pengendara; angka di sini mm."""
import math
import bmesh, numpy as np
from mathutils import Vector
from .common import B, add_tube, add_loft_rings, ellipse_2d, catmull
from .alat import bulat, putar, pelat
from .pola_grip import PANJANG, AWAL_TITIK, LENGKUNG, alur

# penampang rumah (v, n) searah jarum jam dari puncak depan: laras membulat, bidang bawah condong
PROFIL = {-1: ([(29,-10),(29,7),(20,21),(6,27),(-5,27.5),(-41,20),(-49,15),(-49,-8),(-40,-20),(-10,-25),(14,-25),(26,-20)], [9,13,15,13,5,9,2.6,6,8,8,8,8]),
          1: ([(30,-10),(30,7),(21,21),(6,28),(-14,28.5),(-40,25.6),(-44,23),(-44,-8),(-38,-18),(-10,-24),(14,-25),(27,-20)], [9,13,15,15,12,6,1.6,6,8,8,8,8])}
# (t, puncak, dasar, skala tebal): garis luar rumah dibaca dari foto pabrik (ukur/garis_saklar.py)
STASIUN = {-1: [(20.6,14,21,.72),(21.0,18,25,.82),(21.9,22,28.5,.90),(23.6,27,32,.96),(26.2,31,35.5,.99),(30,33.8,39.5,1),(36,34.4,43.6,1),(42,33.4,46.2,1),(48,31.8,47.2,1),(56,29.8,47.0,1),(64,27.6,46.6,1),(70,25.6,46.0,.99),(74.5,23.0,45.2,.96),(77.4,20.0,44.0,.91),(79,17,43.6,.86),(79.6,14,42.6,.80)],
           1: [(20.4,16,39.4,.76),(20.8,20,40,.84),(21.7,24.5,39.6,.90),(23.4,29.4,40.4,.96),(26,32.6,40.6,.99),(30,34.8,40.4,1),(37,35.2,39.8,1),(46,34.2,39.0,1),(56,32.8,38.2,1),(66,31.0,37.4,1),(73,28.8,36.8,.985),(77.6,25.6,36.2,.95),(80.6,22.2,36.0,.91),(82.2,19,35.8,.86),(82.8,16,35.4,.80)]}

# kaki rumah kanan: (t, panjang tambahan mm) di bawah v = -37,6; nol di tengah = ceruk starter terbuka
KAKI = [(20.4, 9), (20.8, 11.5), (21.7, 14.5), (23.4, 18), (26, 20.6), (28, 21.4), (32.6, 21.6), (33.8, 21.2), (34.3, 0), (65.6, 0), (66.1, 17.4), (67.6, 18.2), (73, 18.4), (77.6, 17.6), (80.6, 14.6), (82.2, 11), (82.8, 8)]

class Rumah:
    """Permukaan rumah saklar: P(t, a, h) -> titik Blender; a = panjang busur dari v = 0 (naik positif), h = tinggi dari kulit."""
    def __init__(s, S, sx):
        s.S, s.sx = S, sx; p, r = PROFIL[sx]; s.q = np.array(bulat(p, r, 9)); s.st = np.array(STASIUN[sx], float); s.top = s.q[:, 0].max(); s.bot = -s.q[:, 0].min()
        n = len(s.q); i0 = int(np.argmax(s.q[:, 0]-(s.q[:, 1] < -9)*99)); L = [s.q[(i0+k) % n] for k in range(n)]; e = next(k for k, x in enumerate(L) if k > 5 and x[1] < -7); q = np.array(L[:e])[::-1]
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; u = np.linspace(0, d[-1], 500); s.jl = np.c_[np.interp(u, d, q[:, 0]), np.interp(u, d, q[:, 1])]
        g = np.gradient(s.jl, axis=0); g /= np.linalg.norm(g, axis=1)[:, None]; s.nr = np.c_[-g[:, 1], g[:, 0]]; k = int(np.argmin(abs(s.jl[:, 0])+(s.jl[:, 1] < 0)*99)); s.a = u-u[k]
    def skala(s, t): return [float(np.interp(t, s.st[:, 0], s.st[:, i])) for i in (1, 2, 3)]
    def turun(s, t, vm, n):
        """Lipatan di atas klakson: bidang bawah mundur 1,8 mm, hilang ke arah grip."""
        if s.sx > 0 or n < 5: return 0.
        x = max(0., min(1., (52-t)/12)); vc = -4.6-(t-22)*.10; y = max(0., min(1., (vc-vm)/1.6)); return 1.8*x*x*(3-2*x)*y*y*(3-2*y)
    def kaki(s, t, v): return 0. if s.sx < 0 else float(np.interp(t, *zip(*KAKI)))*max(0., min(1., (-37.6-v)/2.2))
    def titik(s, t, v, n): a, b, c = s.skala(t); return B(*s.S(s.sx*t/1000, (v*(a/s.top if v > 0 else b/s.bot)-s.kaki(t, v))/1000, (n*c-s.turun(t, v, n))/1000))
    def busur(s, t, v):
        """v nyata di foto -> a."""
        a, b, _ = s.skala(t); vm = v/(a/s.top if v > 0 else b/s.bot); i = int(np.argmax(s.jl[:, 0])); return float(np.interp(vm, s.jl[:i, 0], s.a[:i]))
    def P(s, t, a, h=0.):
        v, n, e, f = (float(np.interp(a, s.a, c)) for c in (s.jl[:, 0], s.jl[:, 1], s.nr[:, 0], s.nr[:, 1])); o = s.titik(t, v, n); w = Vector(B(*s.S(0, e, f)))-Vector(B(*s.S(0, 0, 0))); return o+w.normalized()*h/1000
    def badan(s, bm):
        t = s.st[:, 0]; T = sorted(set(list(t)+list(np.arange(28, 73, 2.))+([x for x, _ in KAKI] if s.sx > 0 else []))); q = []; n = len(s.q)
        for i in range(n):       # rapatkan titik di muka depan supaya lipatan dan lengkungnya halus
            a, b = s.q[i], s.q[(i+1) % n]; m = max(1, int(np.linalg.norm(b-a)/1.2)) if min(a[1], b[1]) > 5 else 1; q += [a+(b-a)*k/m for k in range(m)]
        add_loft_rings(bm, [[s.titik(x, v, z) for v, z in q] for x in T])
class Datar:
    """Bidang datar di sumbu setang: P(t, v, n)."""
    def __init__(s, S, sx): s.S, s.sx = S, sx
    def P(s, t, v, n=0.): return B(*s.S(s.sx*t/1000, v/1000, n/1000))

def rapat(P, d=2.5):
    o = []
    for i, p in enumerate(P):
        q = P[(i+1) % len(P)]; m = max(1, int(math.hypot(q[0]-p[0], q[1]-p[1])/d)); o += [(p[0]+(q[0]-p[0])*k/m, p[1]+(q[1]-p[1])*k/m) for k in range(m)]
    return o
def bantal(bm, R, poli, h, r=2., c=.8, kubah=0., n0=-1.5, mekar=0.):
    """Tombol yang mengikuti lengkung rumah. poli (t, a); h angka atau fungsi (t, a)."""
    P = rapat(bulat(poli, r, 5)); H = h if callable(h) else (lambda t, a: h); cx, cy = np.mean(P, axis=0); L = max(math.hypot(x-cx, y-cy) for x, y in P)
    def cincin(ins, dh, f=None):
        o = []
        for x, y in P:
            l = math.hypot(x-cx, y-cy); k = (l-ins)/l if f is None else f; X, Y = cx+(x-cx)*k, cy+(y-cy)*k; o.append(R.P(X, Y, (H(X, Y)+dh) if dh is not None else n0))
        return o
    G = [cincin(-mekar, None), cincin(-mekar*.5, -c), cincin(c*.3, -c*.3), cincin(c, 0)]+[cincin(0, kubah*(1-f*f), f) for f in (.72, .44, .18)]; add_loft_rings(bm, G)
def jungkit(bm, R, kiri, kanan, t_of, h, c=1., r=2.4, n0=-1.5, patah=()):
    """Tombol jungkit. Ujung bawah/atas boleh miring: kiri=(a0,a1) di sisi dalam, kanan=(a0,a1) di sisi luar; t_of(f) -> (t dalam, t luar) untuk f 0..1. patah: nilai f yang jadi garis lipat."""
    L = min(kiri[1]-kiri[0], kanan[1]-kanan[0]); E = [0, .12, .35, .7, 1.2, 1.8, 2.6, 3.4]; D = sorted(set([x/L for x in E]+[1-x/L for x in E]+list(np.linspace(3.6/L, 1-3.6/L, max(3, int(L/1.1))))+[p+q for p in patah for q in (-.012, 0, .012)])); G = []
    for f in D:
        e = min(f, 1-f)*L; k = max(0., r-e); ins = r-math.sqrt(max(0., r*r-k*k)); j = max(0., c-e); tr = c-math.sqrt(max(0., c*c-j*j)); a, b = t_of(f); a, b = a+ins, b-ins; q = []
        W = [(a, None), (a, c+tr), (a+c*.12, c*.55+tr), (a+c*.45, c*.16+tr), (a+c, tr)]+[(a+c+(b-a-2*c)*g, tr) for g in (.14, .3, .5, .7, .86)]+[(b-c, tr), (b-c*.45, c*.16+tr), (b-c*.12, c*.55+tr), (b, c+tr), (b, None)]; t0, t1 = t_of(f)
        for t, z in W: g = (t-t0)/(t1-t0); y = (kiri[0]+(kiri[1]-kiri[0])*f)*(1-g)+(kanan[0]+(kanan[1]-kanan[0])*f)*g; q.append(R.P(t, y, n0 if z is None else h(t, f, g)-z))
        G.append(q)
    add_loft_rings(bm, G)
def celah(bm, R, poli, g=.9, r=2.6):
    cx, cy = np.mean(poli, axis=0); bantal(bm, R, [(x+math.copysign(g, x-cx), y+math.copysign(g, y-cy)) for x, y in poli], .22, r=r, c=.12)
def cap(bm, R, t, a, w, h, z, kotak, N=4):
    """Cetakan ikon tipis di atas kulit; w ke kanan pengendara, h ke atas."""
    uv = bm.loops.layers.uv.verify(); x0, y0, x1, y1 = kotak; V = {}
    for i in range(N+1):
        for j in range(N+1): x, y = t+R.sx*(i/N-.5)*w, a+(j/N-.5)*h; V[i, j] = bm.verts.new(R.P(x, y, z(x, y)+.12 if callable(z) else z))
    for i in range(N):
        for j in range(N):
            f = bm.faces.new((V[i, j], V[i+1, j], V[i+1, j+1], V[i, j+1]))
            for l, (p, q) in zip(f.loops, ((i, j), (i+1, j), (i+1, j+1), (i, j+1))): l[uv].uv = (x0+(x1-x0)*p/N, y0+(y1-y0)*q/N)

lembut = lambda x: (lambda y: y*y*(3-2*y))(max(0., min(1., x)))
def saklar_kiri(R, B_, IK):
    b = R.busur
    # lampu dekat/jauh: muka cekung, bibir tebal di atas, lalu muka atas turun ke belakang
    ki, ka = (b(48.4, 3.8), b(48.6, 29.4)), (b(66.8, -3.6), b(67.6, 25.6)); tt = lambda f: (48.2+.5*f, 66.9+.9*f)
    hd = lambda t, f, g: (2.6+4.6*lembut((f-.12)/.62)**1.35 if f < .76 else 7.2-5.2*((f-.76)/.24)**1.5)-.55*(1-(2*g-1)**2)*lembut(f/.2)*lembut((.8-f)/.2)
    celah(B_['celah'], R, [(48.2, ki[0]), (66.9, ka[0]), (67.8, ka[1]), (48.7, ki[1])], g=.8, r=3.6); jungkit(B_['kilap'], R, ki, ka, tt, hd, c=1.35, r=3.2, patah=(.76,))
    # klakson: segitiga abu berhidung bulat di sisi grip
    kl = [(39.0, b(39, -6.4)), (52, b(52, -9.2)), (61.5, b(61, -13.0)), (67.6, b(66, -16.6)), (66.6, b(66, -21.6)), (58, b(58, -25.4)), (40.6, b(41, -31.4)), (38.0, b(38, -28.2)), (36.9, b(37, -17.))]
    celah(B_['celah'], R, kl, g=.7, r=[2.4, 8, 8, 4.2, 4.2, 8, 2.4, 2.4, 8]); bantal(B_['klakson'], R, kl, 3.0, r=[2.2, 8, 8, 4, 4, 8, 2.2, 2.2, 8], c=.9, kubah=.45)
    cap(B_['gelap'], R, 46.8, b(47, -19.4), 11.5, 11.5, lambda t, a: 3.42, (0, 0, 1, 1), 6)
    cap(B_['ikon'], R, 43.0, b(43, 23.6), 7.6, 7.6, .15, IK['dekat_garis']); cap(B_['ikon'], R, 41.9, b(42, 9.6), 8.4, 8.4, .15, IK['jauh_garis'])
    cap(B_['ikon'], R, 64.6, b(64, -30.6), 6.6, 6.6, .15, IK['kiri_garis']); cap(B_['ikon'], R, 52.8, b(53, -32.2), 6.6, 6.6, .15, IK['kanan_garis'])
    # tuas sein: ceruk gelap, kenop melebar ke depan dengan muka rata bertalang
    al = [(54.6, b(56, -36.0)), (69.4, b(68, -35.2)), (69.8, b(68, -43.6)), (55.2, b(56, -44.2))]; bantal(B_['celah'], R, al, .3, r=1.8, c=.2)
    F = Datar(R.S, R.sx); G = []
    for n, (t0, t1, v1, v0), rr_ in ((4, (57.0, 68.2, -39.5, -50.0), 1.6), (24, (57.0, 68.2, -39.5, -50.0), 1.6), (30, (57.0, 68.6, -41.6, -53.0), 1.8), (34.6, (56.8, 69.2, -43.2, -55.6), 2.), (35.8, (57.3, 68.7, -43.8, -55.0), 2.), (36.2, (58.4, 67.8, -44.8, -54.0), 1.8)):
        G.append([F.P(t, v, n+(v+46)*.28) for t, v in bulat([(t0, v1), (t1, v1+.6), (t1+.5, v0+.4), (t0-.3, v0)], rr_, 6)])
    add_loft_rings(B_['sein'], G)
    sl = [(41.0, b(43, -34.5)), (43.4, b(43, -34.8)), (44.8, b(45, -45.6)), (43.9, b(45, -45.8))]; bantal(B_['celah'], R, sl, .25, r=.4, c=.15)

def saklar_kanan(R, B_, IK):
    b = R.busur
    # idling stop: muka rata mengilap, sepertiga bawah menekuk ke dalam
    ki, ka = (b(38.4, -.6), b(41, 27.2)), (b(59, -7.4), b(60.4, 24.0)); tt = lambda f: (38.2+3.0*f, 59.0+1.4*f)
    hd = lambda t, f, g: (2.9 if f > .20 else 2.9-(.20-f)*9.5)-.25*lembut((f-.75)/.25)
    celah(B_['celah'], R, [(38.2, ki[0]), (59.0, ka[0]), (60.4, ka[1]), (41.2, ki[1])], g=.7, r=3.); jungkit(B_['kilap'], R, ki, ka, tt, hd, c=.8, r=2.6, patah=(.20,))
    y = lambda t, v: b(t, v)
    for t, v, w, n in ((50.2, 20.4, 8.8, 'a_mati'), (49.2, 14.0, 8.4, 'off'), (48.4, 6.8, 7.6, 'a_ring')): cap(B_['ikon'], R, t, y(t, v), w, w, 3.02, IK[n], 8)
    # kotak starter: ceruk terbuka ke bawah, diapit dua dinding, tombol baji di dalamnya
    F = Datar(R.S, R.sx); S = R.S; X = lambda t, v, n: B(*S(R.sx*t/1000, v/1000, n/1000))
    dinding = lambda P, n0, n1, r, c: pelat(B_['rumah'], X, bulat(P, r, 5), (), n0, n1, c)
    dinding([(22.0, -32), (81.0, -28), (79.6, -55), (27.0, -61)], -19, 8, [3, 3, 4, 4], 2.)
    bantal(B_['celah'], F, [(33, -38), (67, -36), (67, -57), (33, -60)], 8.6, r=1.5, c=.2, n0=6)
    jungkit(B_['kilap'], F, (-62.8, -52.2), (-58.4, -47.6), lambda f: (35.6+.2*f, 62.6+2.6*f), lambda t, f, g: 21.0+5.6*lembut(g*1.05)**1.2-2.0*(1-f)**2, c=1.2, r=1.8, n0=6)
    h = lambda t, v: 21.0+5.6*lembut((t-35.7)/28*1.05)**1.2-.35; cap(B_['ikon'], F, 54.6, -55.2, 8.6, 8.6, h, IK['starter_ring'], 8)
    for t in (38.5, 47.0): dinding([(t, -60.5), (t+4.2, -60.0), (t+4.0, -65.2), (t+.6, -65.6)], 4, 16, .6, .5)

def kabel_gas(S, sx, B_):
    """Dua kabel gas di bawah saklar kanan: siku logam, selongsong karet, mur penyetel dan ulir. Jalur dari foto pabrik."""
    p = lambda t, v, n: B(*S(sx*(t+4)/1000, v/1000, n/1000)); K = B_['kabel']; H = B_['kilap']
    a, b = p(24, -53, 2), p(-32, -65.5, -5); d = (b-a).normalized(); L = (b-a).length*1000; Q = lambda x: a+d*x/1000
    putar(H, Q(-4), d, [(0, .0042), (.009, .0042)], 6); putar(H, Q(4), d, [(0, .0050), (.0004, .0056), (.0116, .0056), (.012, .0050)], 6); putar(B_['bandul'], Q(16), d, [(k*.0006, .0030 if k % 2 else .0024) for k in range(13)], 18)
    putar(K, Q(23), d, [(0, .0040), (.0004, .0056), (.0022, .0056), (.0026, .0046), ((L-29)/1000, .0046), ((L-28.6)/1000, .0056), ((L-26.6)/1000, .0056), ((L-26)/1000, .0040)], 24)
    add_tube(K, catmull([b-d*.010, b+d*.010, p(-58, -72, -14), p(-84, -80, -30)], 8), ellipse_2d(.0032, .0032, 14))
    add_tube(H, catmull([p(73, -50, 0), p(73.5, -58, 1), p(69, -66, 3), p(60, -70.4, 4), p(47, -72, 4)], 8), ellipse_2d(.0041, .0041, 18))
    e, f = p(50, -71.8, 4), p(24, -75, 2); d = (f-e).normalized(); putar(K, e, d, [(0, .0044), (.0003, .0061), (.0190, .0061), (.0194, .0066), (.0236, .0066), (.0240, .0050), (.0256, .0044)], 26)
    add_tube(K, catmull([f-d*.004, p(8, -76.4, 0), p(-10, -78.6, -4), p(-22, -79.4, -8)], 8), ellipse_2d(.0029, .0029, 14)); g = p(-18, -79.2, -7); d = (p(-34, -80, -12)-g).normalized(); putar(K, g, d, [(0, .0036), (.0003, .0046), (.030, .0046)], 22); add_tube(K, catmull([g+d*.028, p(-60, -84, -24), p(-84, -88, -36)], 8), ellipse_2d(.0030, .0030, 14))

def dudukan_spion(S, sx, a, d, tiang, H, K):
    """Dudukan cor mengilap: cawan batang spion, lengan ke poros tuas rem, sirip ke arah kowl, dan kaki ke klem setang. a = titik batang, d = arah batang."""
    d = d.normalized(); u = tiang-(a-d*.013); w = u.length; W = w*1000; u = u.normalized(); v = d.cross(u).normalized(); X = lambda x, y, n: a+u*x/1000+v*y/1000+d*n/1000; m = u.cross(v); Y = lambda x, y, n: a-d*.013+u*x/1000+v*y/1000+m*n/1000
    putar(H, X(0, 0, -20), d, [(0, .0110), (.0020, .0142), (.0130, .0150), (.0166, .0146), (.0180, .0134), (.0184, .0104), (.0186, .0098), (.0290, .0098)], 40)
    P = [(-14.0, -7), (-6, -13.6), (6, -13.4), (W-3, -8.4), (W+6.4, -6), (W+8.6, 0), (W+6.4, 6), (W-3, 8.4), (6, 13.4), (-6, 13.6), (-14.0, 7)]
    pelat(H, Y, bulat(P, [6, 7, 9, 9, 3, 5, 3, 9, 9, 7, 6], 6), (), -6, 5.5, 2.6)
    q = B(*S(sx*.017, .004, .004)); e = q-X(3, 0, -14); add_tube(H, [X(3, 0, -14), X(3, 0, -14)+e*.5, q], ellipse_2d(1, 1, 24), scale_list=[.0128, .0122, .0128])
    D = (B(*S(sx*.1, 0, 0))-B(*S(0, 0, 0))).normalized(); putar(H, B(*S(sx*.009, 0, 0)), D, [(0, .0128), (.0010, .0142), (.0100, .0142), (.0110, .0128)], 36)

SKALA_T, SKALA_R = 108.5/120, .955       # grip 108,5 mm, diameter 31,5 mm: lebar setang jadi 679 mm (data resmi)
def grip(bm, S, sx, t0, phi0):
    """Karet grip: flens terompet, badan silinder, tiga alur melengkung, flens ujung. Titik intan lewat tekstur normal."""
    pr = [(0, 17.5), (.05, 23.2), (.5, 24.4), (1.3, 24.8), (2.1, 24.4), (2.6, 23.4), (3.0, 23.0), (3.5, 22.8), (4.3, 21.4), (5.6, 19.3), (7.6, 17.6), (9.6, 16.75), (10.1, 16.2), (10.6, 16.2), (11.1, 16.6), (60, 16.5), (108.6, 16.4), (109.6, 16.0), (110.6, 16.6), (112, 18.0), (113.6, 19.2), (115.4, 19.8), (117.4, 19.8), (118.9, 19.0), (119.7, 17.6), (120, 15.)]
    T = sorted(set([t for t, _ in pr]+list(np.arange(12, 108, .9)))); N = 96; F = np.linspace(0, math.tau, N, endpoint=False); uv = bm.loops.layers.uv.verify(); G = []
    for t in T:
        r = np.full(N, np.interp(t, *zip(*pr)))
        if 11 < t < 108.7:
            for k in range(3):
                a = alur(k, F); g = np.gradient(np.r_[a[-1], a, a[0]], math.tau/N)[1:-1]/16.5; d = np.abs(t-a)/np.sqrt(1+g*g); r = r-1.15*np.exp(-(d/.95)**2)+.42*np.exp(-((d-2.3)/.95)**2)
        r = r*(1-(1-SKALA_R)*min(1., t/10))
        G.append([bm.verts.new(B(*S(sx*(t0+t*SKALA_T/1000), math.sin(f+phi0)*q/1000, math.cos(f+phi0)*q/1000))) for f, q in zip(F, r)])
    fs = []
    for i in range(len(T)-1):
        for j in range(N):
            f = bm.faces.new((G[i][j], G[i][(j+1) % N], G[i+1][(j+1) % N], G[i+1][j])); fs.append(f)
            for l, (p, q) in zip(f.loops, ((j, i), (j+1, i), (j+1, i+1), (j, i+1))): l[uv].uv = (p/N, T[q]/PANJANG)
    fs.append(bm.faces.new(G[0])); fs.append(bm.faces.new(G[-1])); bmesh.ops.recalc_face_normals(bm, faces=fs)

def bangun_saklar(S, sx, B_, IK):
    R = Rumah(S, sx); R.badan(B_['rumah']); (saklar_kiri if sx < 0 else saklar_kanan)(R, B_, IK); kabel_gas(S, sx, B_) if sx > 0 else None
    grip(B_['grip'], S, sx, .0820, math.radians(40 if sx < 0 else -30)); p = lambda t: B(*S(sx*t, 0, 0))
    add_tube(B_['setang'], [p(t) for t in (-.012, .024, .110, .1940)], ellipse_2d(1, 1, 28), scale_list=[.0111]*4); d = (p(.2)-p(.1)).normalized()
    putar(B_['bandul'], p(.1900), d, [(0, .0120), (.0010, .0144), (.0019, .0153), (.0053, .0153), (.0063, .0145), (.0065, .0098), (.0054, .0090), (.0054, .0030)], 40)
