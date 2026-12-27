"""Bagian belakang: bumper, pintu bagasi, kaca belakang, spoiler, pilar hitam."""
from .bentuk import *
from .bentuk import _mulusp
from .tambal import panel, tetap, sambung, loft
from .muka import bagi_n
from .alat import bulat
T = {k: np.array(v, float) for k, v in dict(a=(.779, 3.424, 1.014), b=(.760, 3.492, .999), c=(.600, 3.556, .995), c2=(.601, 3.566, .935), d=(.601, 3.567, .711), e=(.532, 3.578, .642), e4=(.532, 3.582, .624), e5=(.345, 3.601, .626), oh=(0, 3.610, .626), o1=(0, 3.598, .640),
     E1=(.789, 3.484, .494), E2=(.749, 3.522, .548), E3=(.345, 3.600, .545), E4=(.746, 3.518, .471), E5=(.547, 3.586, .475), o2=(0, 3.612, .526), C1=(.820, 3.458, .523), C2=(.758, 3.540, .423), C3=(.502, 3.598, .413), C4=(.319, 3.612, .490), o3=(0, 3.622, .497),
     B0=(.754, 3.512, .372), B1=(.533, 3.575, .366), B2=(.320, 3.585, .384), o4=(0, 3.590, .386), ARe=(.846, 3.170, .322), Q=(.852, 3.262, .622)).items()}
SG = {}
def sg(a, b, n, *lw): p = bagi_n(halusi([T[a]]+[np.array(q, float) for q in lw]+[T[b]], 60), n); SG[a+'-'+b] = p; SG[b+'-'+a] = p[::-1]; return p
def tiga(a, b, titik, bantu, n):
    """Garis a->b dibagi tiga ruas di dua titik tekuk supaya indeks tekukan sama dengan garis di bawahnya."""
    k1, k2 = [np.array(p, float) for p in titik]; P = halusi([T[a], np.array(bantu[1], float)]*(1)+[k1, np.array(bantu[0], float), k2, T[b]], 200) if a != 'a' else halusi([T[a], k1, np.array(bantu[1], float), np.array(bantu[0], float), k2, T[b]], 200)
    i, j = np.linalg.norm(P-k1, axis=1).argmin(), np.linalg.norm(P-k2, axis=1).argmin(); p = sambung(bagi_n(P[:i+1], n[0]), bagi_n(P[i:j+1], n[1]), bagi_n(P[j:], n[2])); SG[a+'-'+b] = p; SG[b+'-'+a] = p[::-1]
S = lambda *k: tetap(sambung(*[SG[q] for q in k]))
def _potong(P, i, j): return P[i:j+1]
def _ikut_sudut(garis):
    """Permukaan sudut (sama dengan lampu) + koreksi halus supaya tepat melewati garis tepi: tidak ada gelombang di antara garis."""
    from .sudut import titik
    P = np.vstack(garis); q = np.c_[P[:, 1]-P[:, 0], P[:, 2]]; _, i = np.unique(np.round(q/2e-3).astype(int), axis=0, return_index=True); P, q = P[i], q[i]; d = P[:, 0]-titik(q[:, 0], q[:, 1])[:, 0]
    U = lambda a, b: (lambda r2: .5*r2*np.log(r2+1e-12))(((a[:, None]-b[None])**2).sum(2)); n = len(q); A = np.zeros((n+3, n+3)); A[:n, :n] = U(q, q)+np.eye(n)*1e-7; A[:n, n:] = np.c_[np.ones(n), q]; A[n:, :n] = A[:n, n:].T; w = np.linalg.solve(A, np.r_[d, 0, 0, 0])
    def f(V): Q = np.c_[V[:, 1]-V[:, 0], V[:, 2]]; e = U(Q, q)@w[:n]+np.c_[np.ones(len(Q)), Q]@w[n:]; return titik(Q[:, 0], Q[:, 1])+e[:, None]*np.array([1., 1., 0])
    return f
def bumper():
    sB = J_['semB']; q = halusi(sB[:, 1:], 80); ar = ARB[:, 1:]; D = np.linalg.norm(ar[:, None]-q[None], axis=2); i, j = np.unravel_index(D.argmin(), D.shape); q = q[:j]; ar = ar[i:]
    km = np.abs(q[:, 1]-.935).argmin(); kq = np.abs(ar[:, 1]-.622).argmin(); lf = lambda P: np.c_[SISI.f(P), P]
    qa = lf(q); qa[0] = T['a']; w = np.linspace(1, 0, 12)[:, None]; qa[:12, :1] = qa[:12, :1]*(1-w)+w*np.interp(qa[:12, 2], [.935, 1.014], [qa[11, 0], T['a'][0]])[:, None]
    ara = lf(ar); T['m'] = qa[km]; T['s'] = qa[-1]; T['q4'] = ara[kq]; ara = np.vstack([ara, T['ARe'][None]])
    def put(n, P, c): SG[n] = bagi_n(P, c); SG['-'.join(n.split('-')[::-1])] = SG[n][::-1]
    put('a-m', qa[:km+1], 4); kn = np.abs(q[:, 1]-.785).argmin(); T['n'] = qa[kn]; T['d2'] = np.array((.601, 3.5695, .785)); put('m-n', qa[km:kn+1], 7); put('n-s', qa[kn:], 4); put('s-q4', np.vstack([qa[-1:], ara[1:kq+1]]), 4); put('q4-ARe', ara[kq:], 6)
    tiga('a', 'c', [(.7735, 3.462, 1.008), (.690, 3.530, .998)], [(.732, 3.512, .9990), (.760, 3.492, 1.001)], (6, 5, 3)); sg('c', 'c2', 4, (.6005, 3.562, .965)); sg('c2', 'd2', 7); sg('d2', 'd', 3); tiga('n', 'd2', [(.803, 3.468, .785), (.700, 3.527, .785)], [(.764, 3.496, .785), (.827, 3.425, .785)], (6, 5, 3)); sg('d', 'e', 4, (.590, 3.571, .675), (.565, 3.575, .652)); sg('e', 'e4', 1)
    tiga('m', 'c2', [(.800, 3.455, .936), (.700, 3.527, .935)], [(.764, 3.493, .936), (.815, 3.40, .936)], (6, 5, 3))
    sg('q4', 'Q', 3); tiga('Q', 'e4', [(.823, 3.448, .621), (.706, 3.537, .624)], [(.778, 3.497, .623), (.846, 3.365, .620)], (3, 5, 3)); sg('e4', 'e5', 3); sg('e5', 'oh', 10); sg('e', 'o1', 13, (.3, 3.595, .641)); sg('o1', 'oh', 1)
    sg('e5', 'E3', 7); sg('E3', 'E2', 9, (.50, 3.578, .543), (.65, 3.549, .543), (.715, 3.533, .545)); sg('E2', 'E1', 5, (.775, 3.505, .530)); sg('E1', 'C1', 4); sg('C1', 'Q', 3, (.8445, 3.365, .580), (.834, 3.42, .550)); sg('oh', 'o2', 7); sg('o2', 'E3', 10, (.2, 3.609, .527), (.29, 3.604, .531))
    sg('E3', 'C4', 4); sg('C4', 'o3', 10, (.25, 3.618, .4965)); sg('o3', 'o2', 4); sg('E3', 'E5', 6, (.415, 3.602, .521), (.475, 3.600, .503)); sg('E5', 'E4', 6); sg('E4', 'E1', 3, (.773, 3.497, .478))
    sg('C1', 'C2', 5, (.808, 3.490, .488), (.789, 3.518, .452)); sg('C2', 'C3', 6, (.63, 3.578, .418)); sg('C3', 'C4', 4, (.43, 3.603, .447)); sg('o3', 'o4', 6); sg('o4', 'B2', 10, (.2, 3.588, .387)); sg('B2', 'B1', 4); sg('B1', 'B0', 11); sg('B0', 'C1', 6, (.797, 3.482, .44)); sg('B0', 'ARe', 6, (.812, 3.41, .352), (.842, 3.28, .332))
    md = lambda V: np.c_[SISI.f(V[:, 1:]), V[:, 1:]]; bd = lambda *s, n, g=0., **k: dict(sisi=list(s), n=n, gembung=g, **k); mA = _ikut_sudut([SG[k] for k in ('a-c', 'a-m', 'c-c2', 'm-c2')]); mB = _ikut_sudut([SG[k] for k in ('m-c2', 'm-n', 'n-s', 's-q4', 'c2-d2', 'd2-d', 'd-e', 'Q-e4')])
    bid = [bd(S('a-c'), S('c-c2'), S('c2-m'), S('m-a'), n=(15, 5), medan=mA), bd(S('m-c2'), S('c2-d2'), S('d2-n'), S('n-m'), n=(15, 8), medan=mB), bd(S('n-d2'), S('d2-d', 'd-e', 'e-e4'), S('e4-Q', 'Q-q4'), S('q4-s', 's-n'), n=(15, 9), medan=mB),
           bd(S('e-o1'), S('o1-oh'), S('oh-e5', 'e5-e4'), S('e4-e'), n=(14, 2)), bd(S('Q-e4', 'e4-e5'), S('e5-E3'), S('E3-E2', 'E2-E1'), S('E1-C1', 'C1-Q'), n=(15, 8), g=.002), bd(S('e5-oh'), S('oh-o2'), S('o2-E3'), S('E3-e5'), n=(11, 8)),
           bd(S('o2-E3'), S('E3-C4'), S('C4-o3'), S('o3-o2'), n=(11, 5)), bd(S('E3-E5', 'E5-E4', 'E4-E1'), S('E1-C1'), S('C1-C2', 'C2-C3', 'C3-C4'), S('C4-E3'), n=(16, 5)),
           bd(S('C1-C2', 'C2-C3', 'C3-C4', 'C4-o3'), S('o3-o4'), S('o4-B2', 'B2-B1', 'B1-B0'), S('B0-C1'), n=(26, 7)), bd(S('ARe-q4'), S('q4-Q', 'Q-C1'), S('C1-B0'), S('B0-ARe'), n=(7, 7), g=.004)]
    tj = [SG[k] for k in ('m-c2', 'Q-C1', 'C1-C2', 'C2-C3', 'C3-C4', 'C4-o3', 'E3-C4')]
    panel('Bumper_Belakang', bid, 'Cat', tajam=tj, kunci=[SG[k] for k in ('Q-e4', 'e4-e5', 'e5-oh')], simetris=True, r=.005, celah=.0009, tebal=.0026, sudut=34, keluar=(0, -1, 0))
# ---------------------------------------------------------------- pintu bagasi
KBB = P((0, 3.524, 1.151), (.15, 3.520, 1.1515), (.274, 3.506, 1.154), (.36, 3.488, 1.161), (.437, 3.468, 1.172), (.545, 3.437, 1.190), (.643, 3.408, 1.205))
class Rumus(Medan):
    """Medan dari rumus g(a,b) langsung."""
    def __init__(m, sumbu, g, tambah=()): m.j = sumbu; m.a, m.b, m.c, m.t = m.U[sumbu]; m.g = g; m.tambah = list(tambah)
    def dasar(m, q): q = np.atleast_2d(np.array(q, float)); return m.g(q[:, 0], q[:, 1])
_BR = np.array([(.60, 3.599, .024), (.642, 3.601, .026), (.70, 3.603, .034), (.80, 3.606, .037), (.90, 3.609, .042), (.935, 3.6105, .0445), (.966, 3.608, .043), (1.000, 3.598, .041), (1.045, 3.584, .030), (1.075, 3.578, .026), (1.107, 3.572, .032)])
from .common import pchip
def _bag(x, z):
    x = np.abs(x); zz = np.clip(z, .60, 1.107); bw = pchip(_BR[:, 0], _BR[:, 1], zz)-(x/.60)**2.4*pchip(_BR[:, 0], _BR[:, 2], zz)
    zg = np.interp(x, KBH[:, 0], KBH[:, 2]); sg_ = np.interp(x, KBH[:, 0], KBH[:, 1]); v = np.clip((z-1.107)/(zg-1.107), 0, 1.6); return bw+(sg_-bw)*v**1.45
KBH = _mulusp(np.vstack([KBB[1:][::-1]*[-1, 1, 1], KBB])[:, [1, 0, 2]], 6, 121)[:, [1, 0, 2]]
def _ceruk(q, y):
    """Ceruk pelat nomor: dasar miring, paling dalam di atas, rata di bawah."""
    x, z = np.abs(q[:, 0]), q[:, 1]; T_ = np.interp(x, [0, .303, .385, .455, .53, .64], [.990, .990, .935, .868, .800, .772]); dl = np.clip((z-.772)/(.945-.772), 0, 1)*.050; m = mulus((T_-z)/.034)*((z > .772)); return y-dl*m
BAG = Rumus('B', _bag, tambah=[_ceruk])
def bagasi():
    ki = np.vstack([KBB[:, [0, 2]], [(.652, 1.170), (.661, 1.137)], [(.601, 1.1345), (.50, 1.1335), (.40, 1.130), (.32, 1.124), (.2555, 1.118)], [(.289, 1.080)], [(.38, 1.067), (.44, 1.055), (.50, 1.036), (.55, 1.016), (.594, .998)], [(.5965, .93), (.5965, .80), (.5965, .711), (.588, .682), (.564, .656), (.532, .6445), (.40, .643), (.2, .642), (0, .642)]])
    br = [[(-.62, z), (.62, z)] for z in (1.107, .966, .935, 1.0)]+[[(sx*x, z+dz) for x, z in ((0, .990), (.303, .990), (.385, .935), (.455, .868), (.53, .800), (.63, .773))] for sx in (1, -1) for dz in (0, -.012, -.024, -.034)]+[[(-.6, .772), (.6, .772)]]
    lembar('Pintu_Bagasi_Kulit', BAG, np.vstack([ki, [(-x, z) for x, z in ki[::-1][1:-1]]]), mat='Cat', h=.024, r=.0022, celah=.0016, cermin=False, sisip=.014, baris=br)
KACAB = Medan('B', np.vstack([KBB, [(0, 3.478, 1.25), (0, 3.390, 1.37), (0, 3.300, 1.47), (.30, 3.455, 1.25), (.30, 3.365, 1.37), (.30, 3.275, 1.47), (.612, 3.350, 1.30), (.570, 3.285, 1.40), (.535, 3.236, 1.475), (.50, 3.41, 1.25)]]), halus=2e-6)
KBT = P((.535, 1.475), (.3, 1.479), (0, 1.481))
def kaca_blk():
    sp = [(.638, 1.222), (.612, 1.30), (.571, 1.40)]; lu = np.vstack([KBB[:, [0, 2]]+[0, .004], sp, KBT]); c = lambda K: np.vstack([K, [(-x, z) for x, z in np.array(K)[::-1][1:-1]]])
    dl = bulat([(0, 1.195), (.36, 1.200), (.475, 1.225), (.545, 1.30), (.475, 1.440), (0, 1.452)], [0, .10, .09, .10, .10, 0], 8); dl = np.array([p for p in dl])
    L1 = c(lu); L2 = np.vstack([dl, [(-x, z) for x, z in dl[::-1] if x > 1e-6]])
    lembar('Kaca_Belakang_Frit', KACAB, L1, [L2], mat='Frit', h=.03, r=.0015, cermin=False, sisip=.004); lembar('Kaca_Belakang', KACAB, L2, mat='Kaca', h=.06, r=0, sisip=0, cermin=False, naik=-.0004)
def spoiler():
    """Spoiler atap: tepi samping menempel di rel atap, bibir belakang menggantung di atas kaca."""
    xs_ = np.r_[np.linspace(0, .84, 11), np.linspace(.88, 1., 6)]; sr_ = lambda s: np.interp(s, REL[:, 1], REL[:, 0]); zr_ = lambda s: np.interp(s, REL[:, 1], REL[:, 2])
    z0 = ATAP.f([(0, 3.099)])[0]; vz = np.array([0, .02, .25, .5, .75, .93, .985, 1.]); zc = np.array([z0, z0, z0-.006, z0-.014, z0-.026, 1.5800, 1.5765, 1.5735]); R = []
    for t in xs_:
        sj = 3.099-.056*t**2.4; st = 3.330-.060*t**2.6; sl = 3.262-.026*t**2; zl = 1.4915-.0145*t**2; r = []
        def tp(v): s = sj+(st-sj)*v; z = np.interp(v, vz, zc); zs_ = zr_(s); return ((sr_(s)-.0025)*t, s, z+(zs_-z)*t**2.3+(.004*(1-t**2.3) if 0 else 0))
        a = tp(0); r += [(a[0], a[1]+.0016, a[2]-.014), (a[0], a[1]+.0018, a[2]-.0025)]+[tp(v) for v in (.02, .12, .25, .4, .55, .7, .83, .93, .975)]; e = tp(1.); x = e[0]
        r += [(x, e[1]-.001, e[2]-.002), (x, e[1]+.0005, e[2]-.007), (x, e[1]-.0015, e[2]-.013), (x, (e[1]*.45+sl*.55), (e[2]*.45+zl*.55)-.004), (x, sl+.006, zl+.009), (x, sl, zl+.0015), (x, sl-.010, zl), (x, sl-.10, zl+.006)]; R.append(r)
    R = np.array(R); loft('Spoiler', np.concatenate([R[::-1]*[-1, 1, 1], R[1:]]), 'Cat', sudut=50, ujung=(True, True))
def garnis():
    """Sirip hitam di belakang pilar C: tepi depan persis tepi rangka, tepi belakang menempel kaca."""
    from .bodi import AKHIR
    A = AKHIR-[.0012, 0, 0]; Bq = halusi([(.500, 3.262, 1.540), (.505, 3.250, 1.505), (.512, 3.243, 1.478), (.548, 3.262, 1.44), (.573, 3.291, 1.40), (.614, 3.356, 1.30), (.641, 3.402, 1.222), (.645, 3.409, 1.207)], len(A))
    u = np.linspace(0, 1, len(A)); lb = np.sin(np.pi*np.clip(u, 0, 1))**.5; G = [A+[-.016, -.006, 0], A]
    for t, o in ((.25, .006), (.52, .0125), (.60, .0125), (.80, .005), (1., 0)): G.append(A*(1-t)+Bq*t+(o*lb)[:, None]*np.array([.80, .55, .15]))
    G.append(Bq+[-.014, -.012, 0]); loft('Pilar_Hitam', np.swapaxes(np.array(G), 0, 1), 'Cat_Hitam', cermin=True, sudut=32)
