"""Dasbor Brio RS: bantalan dua tingkat, sisipan bertekstur, kisi angin dengan aksen merah, layar 7 inci, panel AC, wadah, laci, tudung dan tiga lingkaran meter. Kontur dari foto K0 dan K1."""
import math
import bmesh, bpy, numpy as np
from .ruang import *
from .bentuk import KACAD
from .dasar import Medan, lembar
from .bantu import teks3d
TZ = np.array([.30, .55, .60, .66, .74, .78, .83, .86, .90, .955, .985, 1.02, 1.10]); TS = np.array([.60, .625, .642, .672, .708, .716, .720, .716, .694, .668, .650, .622, .575])
class Muka(Medan):
    """Muka dasbor s = f(x,z) menghadap ke belakang; menjauh di dekat pintu."""
    def __init__(m): m.j = 'B'; m.a, m.b, m.c, m.t = m.U['B']; m.tambah = []
    def dasar(m, q): x, z = np.atleast_2d(np.array(q, float)).T; e = np.abs(x); return halus1(z)-.055*np.clip((e-.42)/.30, 0, 1.3)**2
_zz = np.linspace(.28, 1.12, 200); _w = np.hanning(19); _ss = np.convolve(np.pad(np.interp(_zz, TZ, TS), 9, 'edge'), _w/_w.sum(), 'valid'); halus1 = lambda z: np.interp(z, _zz, _ss)
M = Muka()
def dm(foto, q, naik=0.):
    """Piksel -> (x,z) pada muka dasbor + naik."""
    o, d = sinar(foto, uv(q)); s = np.full(len(d), .68)
    for _ in range(25): P = o+d*((s-o[1])/d[:, 1])[:, None]; s = .5*s+.5*(M.f(P[:, [0, 2]])+naik)
    return [(float(p[0]), float(p[2])) for p in P]
X3 = lambda L, n=0.: M.X(np.array(L, float), n)
def pel(nama, L, mat, naik=0., lubang=(), sr=0., r=.0018, sisip=.010, h=.014, uvs=14., n=5): return lembar(nama, M, bulat([tuple(p) for p in L], sr, n) if sr else [tuple(p) for p in L], [bulat([tuple(p) for p in q], sr, n) if sr else q for q in lubang], mat, naik=naik, r=r, sisip=sisip, h=h, cermin=False, uv=uvs)
def garis(nama, L, w, mat, naik=0., t=.002, n=60, c=.3, **k): Q = contoh2(np.array(L, float), n); return strip(nama, M.X(Q), w, t, mat, M.n(Q), c=c, naik=naik, **k)
mir = lambda L: [(-x, z) for x, z in L][::-1]
# garis bersama (piksel K1 kecuali disebut lain)
LIP = '60,352 100,349.5 150,346 200,342 250,337.5 300,332.5 350,328 400,322.5 430,318 480,313 560,307 640,301 700,297 727,294'
SIS = '107,418 150,421 200,425 250,427.5 300,430 350,434 362,437 370,441 395,463 410,485 413,489'
BWH = '0,460 30,463 55,466 70,473 80,481 95,490 110,494 130,497 200,501 250,506 300,512 350,517 414,524'
def bantal():
    """Bantalan atas dari kaki kaca ke bibir, plus muka kantung udara dan kerangka tengah."""
    L = np.array(dm('K1', LIP)); L = L[np.argsort(L[:, 0])]; xl = np.r_[-.705, L[:, 0]]; zl = np.r_[L[0, 1]-.012, L[:, 1]]; zf = lambda x: float(np.interp(-abs(x) if x < 0 else x, xl, zl)); R = []; K_ = {}
    global zlip; zlip = zf
    def penampang(x, z1, s1):
        e = abs(x)/.70; s0 = .235+.10*e*e; z0 = float(KACAD.f([(np.clip(x, -.62, .62), s0)])[0])-.010; zc = 1.056-.034*e**2; zc = max(zc, z1+.010); a = [(s0, z0), (s0+.05, min(zc-.004, z0+.020)), (max(s0+.09, min(s0+.14, s1-.16)), zc), (s1-.13, zc-.001), (s1-.06, zc-(zc-z1)*.30), (s1-.018, zc-(zc-z1)*.72), (s1-.003, z1+.007)]; return np.vstack([halusi(a, 26), [(s1, z1+.0025), (s1-.0015, z1), (s1-.010, z1-.002), (s1-.040, z1-.003)]])
    X = np.r_[np.linspace(-.70, .165, 60), .172, .180, .20, .24, .30]
    for x in X: z1 = zf(x); s1 = float(M.f([(x, z1)])[0])+.016-.20*float(mulus((x-.165)/.02)); R.append([(x, s, z) for s, z in penampang(x, z1, s1)])
    loft('Dasbor_Atas', R, 'Dasbor', uv=14., sudut=45); global ATAS; ATAS = R; R = []
    for x in np.r_[.40, .46, .485, .495, np.linspace(.503, .70, 14)]: z1 = float(np.interp(x, (.50, .53, .60, .66, .70), (1.040, 1.040, 1.038, 1.030, 1.016))); s1 = float(M.f([(x, z1)])[0])+.016-.20*float(mulus((.503-x)/.02)); R.append([(x, s, z) for s, z in penampang(x, z1, s1)])
    loft('Dasbor_Atas_Kanan', R, 'Dasbor', uv=14., sudut=45); global ATASR; ATASR = R
    loft('Dasbor_Atas_Tengah', [[(x, s, z-.0015) for s, z in penampang(x, float(np.interp(x, (.16, .50), (1.020, 1.040))), float(M.f([(x, 1.02)])[0])-.15)] for x in np.linspace(.160, .506, 18)], 'Dasbor', uv=14., sudut=45)
    # dasar gelap di belakang semua panel
    B_ = [(-.700, zf(-.7)+.004)]+[(x, zf(x)+.003) for x in np.linspace(-.65, .16, 18)]+[(.165, 1.022), (.172, 1.0), (.176, .835), (.49, .835), (.50, 1.036), (.66, 1.030), (.700, 1.014), (.700, .605), (-.700, .605)]; lembar('Dasbor_Dasar', M, B_, [*KT, KSL, KSR, WDH, KNT], 'Dasbor_Gelap', naik=-.012, r=.001, sisip=.01, h=.03, cermin=False, uv=14.)
    loft('Dasbor_Sekat', [[(x, .545-.055*(abs(x)/.66)**2, z) for x in np.linspace(-.66, .66, 15)] for z in (.61, .80, .985)], 'Gelap', sudut=60, tebal=.002)
    # muka kantung udara + kolom + kerangka U
    top = [(x, z-.004) for x, z in dm('K1', '152,346 200,342 250,337.5 300,332.5 350,328 400,322.5 430,318')]; luar = top+dm('K1', '416,342 407,370 424,377 431,380')+[(-.1500, .955), (-.1415, .86), (-.1405, .838), (-.1405, .772), (-.1265, .742), (-.110, .735)]
    luar = luar+[(.086, .742), (.106, .753), (.1265, .80), (.1280, .84), (.1270, .962), (.139, .985), (.157, 1.012), (.164, 1.020)]+KOLR+dm('K1', '505,641 470,618 440,580 422,535 416,505 414,492 410,484 393,462 369,440 350,432.5 300,428.5 250,426 200,423.5 150,419.5 110,416.5 126,385'); pel('Dasbor_Muka', luar, 'Dasbor', .010, [WDH], sr=.004, r=.005, sisip=.018, h=.012)
    c = dm('K1', '236,318')[0]; j = int(np.argmin([abs(r[0][0]-c[0]) for r in R])); r_ = min(ATAS, key=lambda r: abs(r[0][0]-c[0])); a, b = np.array(r_[17]), np.array(r_[21]); u = a-b; u /= np.linalg.norm(u); m = (a+b)/2; nn = np.array([0, -u[2]*-1, u[1]*-1]); nn = nn if nn[2] > 0 else -nn
    for t, q, w in ((.0085, 'SRS', .020), (0, 'AIRBAG', .034)): teks3d(f'Huruf_{q}', q, lambda a_, b_, h, t=t: B(*(m+np.array([1, 0, 0])*a_+u*(b_+t)+nn*(h+.0006))), w, 'Dasbor_Gelap', .0004, font='C:/Windows/Fonts/arialbd.ttf')
def sisipan():
    """Panel bertekstur dua bidang: rata di atas, miring di bawah, dengan bibir menonjol."""
    a = [(-.700, dm('K1', '0,424')[0][1])]+dm('K1', '72,426 100,421')+dm('K1', SIS); b = dm('K1', '412,497.5 330,494.5 250,487.5 150,474 60,464.5 0,456.5'); a[0] = (-.700, a[1][1]+.001); b = [q for q in b if q[0] > -.70]+[(-.700, dm('K1', '0,457')[0][1])]; pel('Sisipan_Atas', a+b, 'Sisipan', .002, r=.0012, sisip=.006, uvs=30.)
    g = np.array(b[::-1]); w = np.array(sorted(dm('K1', BWH))); w = w[w[:, 0] > -.70]; w = np.vstack([[-.70, np.interp(-.70, w[:, 0], w[:, 1])], w]); X = np.linspace(-.700, w[-1, 0], 70); zg = np.interp(X, g[:, 0], g[:, 1]); zw = np.interp(X, w[:, 0], w[:, 1]); global ZW; ZW = lambda x: np.interp(x, X, zw)
    R = [[M.X([(x, p+(q-p)*t)], n)[0] for t, n in ((0, .0018), (.03, .0026), (.5, .0100), (.97, .0170), (1., .0165), (1.03, .010))] for x, p, q in zip(X, zg, zw)]; loft('Sisipan_Bawah', R, 'Sisipan', uv=30., sudut=30)
    # garis gelap atas sisipan dan tepi terang bibir bawah
    garis('Sisipan_Garis', a[1:], .0022, 'Hitam_Kilap', .0025, .0012, 90)
def laci():
    z1 = lambda x: float(ZW(x))-.0035; X = np.linspace(-.692, dm('K1', '414,526')[0][0]-.004, 30); top = [(x, z1(x)) for x in X]; kn = dm('K1', '418,536 428,563 444,592 462,603'); L = top+[(kn[0][0]-.006, kn[0][1]), (kn[1][0]-.006, kn[1][1]), (kn[2][0]-.006, kn[2][1]), (kn[2][0]-.010, .622), (-.640, .622), (-.692, .70)]
    lg = bulat(dm('K1', '190,542.5 207,548.5 266,549 284,573 216,570 200,558'), .004, 4); pel('Laci', L, 'Dasbor_Gelap', .013, [lg], sr=.006, r=.007, sisip=.022, h=.016); c = np.mean(lg, 0); loft('Laci_Gagang_Dinding', [M.X(np.array(lg), .010), M.X(c+(np.array(lg)-c)*.94, -.014)], 'Gelap_Halus', tutup=True); lembar('Laci_Gagang_Dasar', M, [tuple(c+(np.array(q)-c)*1.02) for q in lg], (), 'Gelap', naik=-.013, r=0, sisip=0, h=.02, cermin=False)
    t = dm('K1', '207,560 268,560 284,573 217,569.5'); pel('Laci_Tuas', t, 'Plastik_Halus', .0125, sr=.002, r=.003, sisip=.008, h=.008)
    # sisi pengemudi: panel di bawah kisi, wadah, panel saklar dan tombol mesin
    PKN = dm('K0', '1600,236 1622,275 1650,322 1680,347 1700,351')+[(.700, dm('K0', '1780,352')[0][1]), (.700, dm('K0', '1780,528')[0][1])]+dm('K0', '1600,524')+[(.492, .84), (.494, .91)]; pel('Panel_Kanan', PKN, 'Dasbor', .010, [KNT, KRT], sr=.004, r=.004, sisip=.018, h=.014); zp = PKN[6][1]-.004; pel('Panel_Lutut', [(.700, zp), (.700, .72), (.640, .622), (.156, .622), (.168, .70), (.178, .780), (.182, .828), (.49, .828), (.50, zp)], 'Dasbor_Gelap', .012, sr=.012, r=.006, sisip=.02, h=.016)
    c = np.mean(KNT, 0); q = np.array(KNT); loft('Kantong_Dinding', [M.X(q, .006), M.X(c+(q-c)*[.97, .94], -.02), M.X(c+(q-c)*[.94, .86], -.075)], 'Gelap_Halus', tutup=True, sudut=60); lembar('Kantong_Dasar', M, [tuple(c+(p-c)*[.95, .88]) for p in q], (), 'Gelap', naik=-.074, r=0, sisip=0, h=.02, cermin=False); c = np.mean(KRT, 0); lembar('Tempat_Kartu', M, KRT, (), 'Gelap', naik=-.004, r=0, sisip=.004, h=.01, cermin=False); pel('Tempat_Kartu_Lidah', [(c[0]+a, c[1]+b) for a, b in ((-.014, -.0035), (.014, -.0035), (.014, .0025), (-.014, .0025))], 'Plastik_Halus', .009, sr=.001, r=.001, sisip=.006, h=.006)
    # tombol start/stop merah bercincin perak dan tiga penutup saklar
    a, b = dm('K0', '1662,622')[0]; K = bidang(a, b, .012); knop('Mesin_Cincin', K.X, 0, 0, .0195, .0055, 'Krom_Satin', 72, .0022); knop('Mesin_Cincin_Dalam', K.X, 0, 0, .0156, .0058, 'Gelap', 64, .0004); knop('Mesin_Tombol', K.X, 0, 0, .0145, .0072, 'Merah_Emblem', 64, .0014); piring('Mesin_Tulisan', K.geser(.0074).X, 0, 0, .0128, 'Mesin_Merah')
    for i, s in enumerate(('1731,588 1781,590 1783,662 1733,660', '1785,590 1838,592 1840,664 1787,662')): L = dm('K0', s, .012); pel(f'Saklar_Kosong_{i+1}', L, 'Plastik_Halus', .0135, sr=.0015, r=.0012, sisip=.004, h=.01)
    # kisi kecil di kiri kolom setir
    L = dm('K0', '958,592 990,594 992,635 962,633', .012); q = np.array(L); x0, x1, z0, z1_ = q[[0, 3], 0].mean(), q[[1, 2], 0].mean(), q[[2, 3], 1].mean(), q[[0, 1], 1].mean(); [lembar(f'Kisi_Kolom_{i+1}', M, [(x0, z), (x1, z), (x1, z+.0022), (x0, z+.0022)], (), 'Gelap', naik=.0128, r=.0003, sisip=.002, h=.01, cermin=False) for i, z in enumerate(np.linspace(z0, z1_-.002, 7))]
def bidang(x, z, n=0., foto='K0'):
    N = M.n([(x, z)])[0]; K = Bid(M.X([(x, z)], n)[0], math.degrees(math.asin(N[2])), 0., foto); return K
def piring(nama, X, a, b, r, mat, n=64, uvr=1.):
    """Cakram bertekstur penuh (UV 0..1)."""
    bm = bmesh.new(); ul = bm.loops.layers.uv.new('UVMap'); c = bm.verts.new(X(a, b, 0)); T = np.linspace(0, math.tau, n, endpoint=False); V = [bm.verts.new(X(a+r*math.cos(t), b+r*math.sin(t), 0)) for t in T]; q = {c: (.5, .5)}; q.update({v: (.5+.5*uvr*math.cos(t), .5+.5*uvr*math.sin(t)) for v, t in zip(V, T)})
    for i in range(n):
        f = bm.faces.new((c, V[i], V[(i+1) % n]))
        for l in f.loops: l[ul].uv = q[l.vert]
    bm.normal_update()
    if sum(((f.normal) for f in bm.faces), bm.faces[:][0].normal*0).dot(X(0, 0, 1)-X(0, 0, 0)) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return new_obj(nama, bm, mat, sharp_angle=60)
def kisi_tengah():
    """Dua kisi berdampingan dalam satu rumah hitam, bilah merah di bawah yang naik di ujung kanan."""
    lu = dm('K1', '428,374 432,345 446,322 462,314.5')+dm('K1', '560,305.5 640,299.5 700,295 716,296')+dm('K1', '702,338 694,352 680,360 640,363 560,366.5 480,370'); pel('Kisi_Tengah_Rumah', lu, 'Plastik_Halus', .003, [bulat(q, .004, 4) for q in KT], sr=.004, r=.003, sisip=.012, h=.012)
    for i, q in enumerate(KT): _kisi(f'Kisi_Tengah_{"AB"[i]}', bulat(q, .004, 4), 4)
    # rel merah: penampang segitiga menonjol, mengikuti jalur L
    J = bulat3(M.X(np.array([(-.1585, .9705), (-.08, .9735), (0, .9765), (.118, .9805), (.1365, .9945), (.1605, 1.0335)])), .022, 8); J = contoh2(J, 90); N = M.n(J[:, [0, 2]]); T = np.gradient(J, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; S_ = np.cross(N, T); w = np.interp(np.linspace(0, 1, 90), (0, .06, .8, 1), (.0055, .0075, .0080, .0070)); _rel('Aksen_Tengah', J, N, S_, w)
def _rel(nama, J, N, S_, w):
    R = [[p+n*h*.001+s*b*k for b, h in ((-1, -4), (-1.02, 9), (-.86, 12.6), (-.30, 13.6), (.55, 11), (.92, 7.5), (1, 4), (1, -4))] for p, n, s, k in zip(J, N, S_, w)]; loft(nama, R, 'Aksen', sudut=35, ujung=(True, True), tutup=True)
def _kisi(nama, q, nd, nt=5, knob=True, dalam=.045):
    q = np.array(q); c = q.mean(0); lembar(nama+'_Dasar', M, [tuple(p) for p in q], (), 'Gelap', naik=-dalam, r=0, sisip=0, h=.02, cermin=False); loft(nama+'_Dinding', [M.X(q, .001), M.X(c+(q-c)*.99, -dalam)], 'Gelap_Halus', tutup=True); K = bidang(*c, 0.); d = (M.X(q)-K.c)@np.c_[K.a, K.b]; y0, y1 = d[:, 1].min(), d[:, 1].max()
    def tp(y, f): s = [a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]) for a, b in zip(d, np.roll(d, -1, 0)) if (a[1]-y)*(b[1]-y) <= 0 and a[1] != b[1]]; return f(s) if s else 0.
    kl = lambda y: np.clip(y, y0+.0015, y1-.0015); vana(nama+'_Bilah', K.X, lambda y: tp(kl(y), min)+.0008, lambda y: tp(kl(y), max)-.0008, y0, y1, nd, nt, mat='Hitam_Kisi', dalam=dalam*.8, tebal=.0013)
    # garis terang tepi bilah dan tombol geser
    ys = np.linspace(y0, y1, nd+2)[1:-1]
    for i, y in enumerate(ys): strip(f'{nama}_Tepi_{i+1}', [K.P(tp(kl(y), min)+.002, y, -.0004), K.P(tp(kl(y), max)-.002, y, -.0004)], .0012, .0006, 'Perak_Gelap', K.n)
    if knob: a = (tp(ys[nd//2-1], min)+tp(ys[nd//2-1], max))/2; duri(nama+'_Knop', K.X, [(a-.0165, ys[nd//2-1]-.0032), (a+.0165, ys[nd//2-1]-.0032), (a+.0165, ys[nd//2-1]+.0032), (a-.0165, ys[nd//2-1]+.0032)], 'Perak_Gelap', -.010, .0022, .0012, sr=.001)
def kisi_samping():
    q = dm('K1', '18,364 40,357 80,354.5 128,352 104,384 73,421 0,419')[:-1]; q = [(max(x, -.690), z) for x, z in q]+[(-.690, q[-1][1]+.001), (-.690, q[0][1]-.010)]; bl = dm('K1', '150,352 128,384 109,416'); at = dm('K1', '131,351 75,422.5 100,419')
    lb = KSL; lu = [(-.700, q[0][1]-.004)]+[(x, z+.0065) for x, z in q[1:4]]+[bl[0], bl[1], bl[2], at[2], (at[1][0], at[1][1]-.003), (-.700, at[1][1]-.003)]; pel('Kisi_Kiri_Rumah', lu, 'Dasbor', .006, [lb], sr=.002, r=.003, sisip=.014, h=.012); _kisi('Kisi_Kiri', lb, 4, 4)
    s = bulat(dm('K1', '112,372.5 117,373 104,396 98,396.5'), .002, 4); lembar('Kisi_Kiri_Roda_Celah', M, s, (), 'Gelap', naik=.0066, r=0, sisip=.002, h=.008, cermin=False); a = np.mean(s, 0); K = bidang(*a, .0); u = np.array(s[0])-np.array(s[len(s)//2]); th = math.atan2(u[1], u[0]); Y = lambda a_, b_, h: K.X(a_*math.cos(th)-h*math.sin(th), a_*math.sin(th)+h*math.cos(th), b_); knop('Kisi_Kiri_Roda', Y, 0, -.008, .0165, .0022, 'Plastik_Tombol', 40, .0006, -.0011)
    # kanan: letaknya lebih tinggi daripada kiri; aksen merah turun lalu mendatar
    J = np.array(dm('K0', '1615,222 1638,262 1662,305 1682,332 1702,340 1780,344 1858,347')); J = J[J[:, 0] < .69]; J = np.vstack([J, [.698, J[-1, 1]-.0005]]); zb = J[-3, 1]+.0045
    lb = KSR; lu = [(J[0, 0]-.008, J[0, 1]+.004)]+[(x, z+.007) for x, z in dm('K0', '1660,232 1700,228 1775,230 1825,240')]+[(.700, J[0, 1]-.012), (.700, zb-.010), (J[4, 0], zb-.008), (J[2, 0]-.004, J[2, 1]-.004)]; pel('Kisi_Kanan_Rumah', lu, 'Plastik_Halus', .006, [lb], sr=.003, r=.003, sisip=.014, h=.012); _kisi('Kisi_Kanan', lb, 4, 4)
    Q = contoh2(bulat3(M.X(J, .004), .014, 8), 80); N = M.n(Q[:, [0, 2]]); T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; _rel('Aksen_Kanan', Q, N, np.cross(N, T), np.interp(np.linspace(0, 1, 80), (0, .1, .4, 1), (.0055, .0072, .0068, .0062))); print('aksen kanan', J.round(3).tolist(), 'kantong', np.round(KNT, 3).min(0), np.round(KNT, 3).max(0))
def layar():
    """Panel hitam kilap, layar 7 inci dengan lajur tombol, tombol hazard."""
    P = [(-.1500, .957), (.1270, .965), (.1280, .8425), (-.1405, .8405)]; pel('Tengah_Panel', P, 'Hitam_Kilap', .008, sr=.002, r=.0016, sisip=.012, h=.012); K = bidang(-.036, .903, .009); p = lambda s: K.px(uv(s)); L = np.array(p('460,335 775,343 757,526 438,509')); x0, x1, y0, y1 = L[[0, 3], 0].mean(), L[[1, 2], 0].mean(), L[[2, 3], 1].mean(), L[[0, 1], 1].mean(); x0, x1 = K.px(uv('449,420'))[0][0], K.px(uv('767,430'))[0][0]; print('rumah layar mm', round((x1-x0)*1e3), round((y1-y0)*1e3)); duri('Layar_Rumah', K.X, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 'Plastik_Halus', -.012, .0085, .0022, sr=.003)
    m = np.array(p('464,352 729,360 717,503 459,487')); a0, a1, b0, b1 = m[[0, 3], 0].mean(), m[[1, 2], 0].mean(), m[[2, 3], 1].mean(), m[[0, 1], 1].mean(); print('layar mm', round((a1-a0)*1e3), round((b1-b0)*1e3)); duri('Layar_Bibir', K.X, [(a0-.004, b0-.004), (a1+.004, b0-.004), (a1+.004, b1+.004), (a0-.004, b1+.004)], 'Gelap', .008, .0089, .0004, sr=.001); kartu('Layar_Muka', K.geser(.0092).X, a0, a1, b0, b1, 'Layar')
    c0 = a1+.0065; c1 = x1-.0045; h = (b1-b0)/5
    for i in range(5): duri(f'Layar_Tombol_{i+1}', K.X, [(c0, b0+h*i+.0006), (c1, b0+h*i+.0006), (c1, b0+h*(i+1)-.0006), (c0, b0+h*(i+1)-.0006)], 'Plastik_Tombol', .006, .0102, .0010, sr=.0008)
    kartu('Layar_Tombol_Ikon', K.geser(.0104).X, c0, c1, b0, b1, 'Ikon_Layar'); a, b = dm('K0', '836,380')[0]; H = bidang(a, b, .008); knop('Hazard_Cincin', H.X, 0, 0, .0140, .0030, 'Perak_Gelap', 64, .0012); knop('Hazard_Tombol', H.X, 0, 0, .0122, .0048, 'Plastik_Tombol', 64, .0014); piring('Hazard_Muka', H.geser(.0050).X, 0, 0, .0100, 'Hazard')
def ac():
    """Panel AC digital: layar, deret tombol, dua blok tombol bersudut, bingkai krom, laci tarik."""
    lu = [(-.1405, .8375), (.1278, .8395), (.1262, .800), (.1055, .7535), (.086, .743), (-.110, .7362), (-.1265, .7425), (-.1403, .772)]; pel('AC_Rumah', lu, 'Hitam_Kilap', .009, sr=.004, r=.004, sisip=.016, h=.012)
    f = lambda s, n=.010: dm('K0', s, n); garis('AC_Lis_Atas', f('426,540 640,549 850,552'), .0032, 'Krom_Satin', .0088, .0022, 30)
    # bingkai krom luar bentuk U dan bingkai layar
    garis('AC_Lis_Bawah', f('430,645 445,668 474,690 520,697 640,703 760,710 800,711 818,703 850,672'), .0026, 'Krom_Satin', .0085, .0030, 90); garis('AC_Lis_Layar', f('498,556 505,585 512,617 640,624 755,629 768,600 780,570'), .0024, 'Krom_Satin', .0085, .0030, 80)
    garis('AC_Lis_Kiri', f('440,560 440,615 470,650 508,655 520,662 640,668 740,671 758,672 795,672 822,650 846,610 846,574 786,574'), .0024, 'Krom_Satin', .0085, .0030, 160)
    # pita krom lebar di bawah tombol (melebar di kiri dan kanan)
    A = contoh2(np.array(f('474,648 508,650 525,650 640,655 750,662 765,668 800,668')), 60); C = contoh2(np.array(f('478,668 505,684 522,664 640,671 742,676 752,696 803,690')), 60); pita2('AC_Pita_Krom', M.X(A, .009), M.X(C, .009), 'Krom_Satin', M.n(A), t=.0026, n=60, cembung=.0008)
    pel('AC_Laci_Muka', f('524,668 742,680 748,700 640,697 520,690'), 'Plastik_Halus', .0135, sr=.003, r=.002, sisip=.006, h=.01)
    L = f('508,556 776,572 760,620 518,612', .011); q = np.array(L); x0, x1 = q[[0, 3], 0].mean(), q[[1, 2], 0].mean(); y1 = q[[0, 1], 1].mean(); y0 = q[[2, 3], 1].mean(); K = bidang((x0+x1)/2, (y0+y1)/2, .0110); w, h = (x1-x0)/2, (y1-y0)/2/abs(K.b[2]); print('layar AC mm', round(2e3*w), round(2e3*h)); kartu('AC_Layar', K.X, -w, w, -h, h, 'AC_Muka')
    L = f('516,622 754,634 750,660 522,650', .011); q = np.array(L); x0, x1 = q[[0, 3], 0].mean(), q[[1, 2], 0].mean(); y1 = q[[0, 1], 1].mean(); y0 = q[[2, 3], 1].mean(); K = bidang((x0+x1)/2, (y0+y1)/2, .0095); w, h = (x1-x0)/2, (y1-y0)/2/abs(K.b[2])
    for i in range(6): a = -w+i*w/3; duri(f'AC_Tombol_{i+1}', K.X, [(a+.0006, -h), (a+w/3-.0006, -h), (a+w/3-.0006, h), (a+.0006, h)], 'Plastik_Tombol', -.002, .0032, .0009, sr=.0008)
    kartu('AC_Tombol_Ikon', K.geser(.0034).X, -w, w, -h, h, 'Ikon_AC')
    for t, s, u in (('Kiri', ('446,562 490,563 497,590 450,589', '451,592 498,593 503,618 455,617', '456,620 504,621 508,650 476,648 456,628'), 0), ('Kanan', ('792,577 842,579 842,606 786,604', '785,607 841,609 838,633 779,631', '778,634 836,636 815,664 798,669 770,667'), 1)):
        Q = []
        for i, k in enumerate(s): L = f(k, .011); Q += L; pel(f'AC_{t}_Tombol_{i+1}', L, 'Plastik_Tombol', .0128, sr=.0014, r=.0012, sisip=.004, h=.008)
        q = np.array(Q); c = (q.min(0)+q.max(0))/2; H = bidang(*c, .0131); w, h = np.ptp(q[:, 0])/2, np.ptp(q[:, 1])/2/abs(H.b[2]); m = min(w*1.05, h/1.55); kartu(f'AC_{t}_Ikon', H.X, -m, m, -h, h, 'Ikon_AC_Samping', (u*.5, 0, .5+u*.5, 1))
def wadah():
    """Wadah terbuka di bawah panel AC."""
    q = np.array(bulat(WDH, .012, 5)); c = q.mean(0); loft('Wadah_Dinding', [M.X(q, .009), M.X(c+(q-c)*[.985, .97], -.01), M.X(c+(q-c)*[.95, .92], -.10)], 'Gelap_Halus', tutup=True, sudut=60); lembar('Wadah_Dasar', M, [tuple(c+(p-c)*[.96, .94]) for p in q], (), 'Gelap', naik=-.099, r=0, sisip=0, h=.02, cermin=False); n = len(q); garis('Wadah_Bibir', [tuple(p) for p in np.vstack([q, q[:1]])], .0045, 'Plastik_Halus', .0085, .0035, 110)
    L = [(-.03, .645), (.078, .647), (.078, .672), (-.028, .670)]; lembar('Wadah_Tulisan', M, L, (), 'Plastik_Halus', naik=-.092, r=.002, sisip=.006, h=.01, cermin=False)
# bukaan: kisi tengah, wadah, kantong kanan, tempat kartu, tepi kanan kerangka tengah
KT = [dm('K1', '451,329 480,322 557,317 558,357 444,360.5'), dm('K1', '579,315.5 640,310.5 693,307 686,340 678,350 579,355.5')]
WDH = dm('K1', '484,584 650,582 642,610 634,618 622,623 524,625 510,622 501,614')
KNT = bulat(dm('K0', '1668,408 1688,400 1845,404 1845,511 1666,505'), .008, 4)
KRT = dm('K0', '1746,386 1830,390 1832,376 1744,371')
_q = dm('K1', '18,364 40,357 80,354.5 128,352 104,384 73,421 0,419')[:-1]; _q = [(max(x, -.690), z) for x, z in _q]; KSL = bulat(_q+[(-.690, _q[-1][1]+.001), (-.690, _q[0][1]-.010)], .005, 4)
_zb = dm('K0', '1702,340')[0][1]+.0045; KSR = bulat(dm('K0', '1657,238 1700,232 1775,235 1822,246 1845,262')+[(.688, dm('K0', '1845,280')[0][1]), (.688, _zb+.004)]+dm('K0', '1712,325 1695,320 1682,302 1668,272'), .006, 4)
KOLR = [(.172, 1.018), (.166, .995), (.158, .97), (.154, .944), (.156, .915), (.152, .87), (.150, .80)]+dm('K1', '690,585 668,622 645,640 560,643')
# ---------- meter ----------
G = Bid((.336, .567, .925), 14., 0., 'K0'); HT = Bid((.336, .640, .925), 4., 0., 'K1')
def meter():
    p = G.px; c1, c2, c3 = np.array(p(uv('1279,371 1058,402')))[0], np.array(p(uv('1058,402')))[0], np.array(p(uv('1504,412')))[0]; tp = lambda s, c: float(np.mean([np.linalg.norm(np.array(q)-c) for q in p(uv(s))])); r1, r2, r3 = tp('1279,262 1161,372 1404,372', c1), tp('1064,328 983,395 1144,385', c2), tp('1420,400 1504,342', c3); print('meter', np.round([c1, c2, c3], 3).tolist(), 'jari-jari', np.round([r1, r2, r3], 4)); 
    # tudung: bukaan dari K1, bibir tebal menyambung ke bantalan
    lu = HT.px(uv('716,428 702,398 700,372 712,350 745,325 790,298 830,283 870,275 915,273 960,277 1000,291 1027,320 1043,360 1040,392 1026,428')); dl = HT.px(uv('724,424 712,398 708,376 720,357 752,335 797,311 835,297 872,290 915,288 957,292 992,306 1014,332 1027,364 1024,392 1012,424')); yb = -.108; lu = bulat([(lu[0][0]+.012, yb)]+lu+[(lu[-1][0]-.012, yb)], .012, 4); dl = bulat([(dl[0][0]+.014, yb+.012)]+dl+[(dl[-1][0]-.014, yb+.012)], .012, 4); n = 110; rap = lambda L: contoh2(np.array(L+[L[0]]), n+1)[:-1]; lu, dl = rap(lu), rap(dl); print('tudung x', lu[:, 0].min().round(3), lu[:, 0].max().round(3), 'z', lu[:, 1].max().round(3)); c = dl.mean(0)
    P = lambda L, h: np.array([HT.P(a, b, h) for a, b in L]); at = np.clip((lu[:, 1]-(-.02))/.06, 0, 1); K1 = P(lu, .000); bk = lambda d, dz, k: K1*[1, 1, 1]+np.c_[(lu[:, 0]-c[0])*k, -d*np.ones(n), dz*at-.004*(1-at)]
    loft('Tudung_Meter', [P(dl, -.012), P(dl, -.002), P(dl+(lu-dl)*.12, .0035), P(dl+(lu-dl)*.5, .0060), P(dl+(lu-dl)*.86, .0035), bk(.004, .001, 0), bk(.03, .003, .01), bk(.09, .000, .03), bk(.17, -.010, .05), bk(.27, -.030, .06)], 'Dasbor', tutup=True, uv=14., sudut=60)
    g = lambda k, h: np.array([G.P(a, b, h) for a, b in (dl-c)*[.985, .92]*k+[0, c[1]-.006]]); D = P(dl, -.011); loft('Tudung_Dalam', [D, D*.5+g(1, .004)*.5, g(1, .004)], 'Gelap_Halus', tutup=True, sudut=60); duri('Meter_Dasar', G.X, [tuple(q) for q in (dl-c)*[.985, .92]*1.02+[0, c[1]-.006]], 'Plastik_Halus', -.006, .004, .001)
    for nm, q, rr, tex, h in (('Kecepatan', c1, r1, 'Meter_Kec', .016), ('Putaran', c2, r2, 'Meter_Rpm', .011), ('Mid', c3, r3, 'Meter_Mid', .011)):
        o = G.X(q[0], q[1], 0); nn = G.X(0, 0, 1)-G.X(0, 0, 0); bm = bmesh.new(); putar(bm, o, nn, [(.002, rr*1.06), (h*.75, rr*1.05), (h, rr*1.015), (h+.0012, rr*.985), (h, rr*.955), (h-.003, rr*.945)], 96, False); new_obj(f'Meter_{nm}_Cincin', bm, 'Krom', sharp_angle=40); bm = bmesh.new(); putar(bm, o, nn, [(h-.003, rr*.946), (.0045, rr*.93)], 96, False); new_obj(f'Meter_{nm}_Dinding', bm, 'Gelap', sharp_angle=40); piring(f'Meter_{nm}_Muka', G.geser(.0050).X, q[0], q[1], rr*.935, tex, 96)
        if nm != 'Mid':
            th = math.radians(205.6 if nm == 'Kecepatan' else 208); L = rr*(.80 if nm == 'Kecepatan' else .78); w = rr*.022; J = lambda a, b, h_, th=th, q=q: G.X(q[0]+a*math.cos(th)-b*math.sin(th), q[1]+a*math.sin(th)+b*math.cos(th), h_); duri(f'Jarum_{nm}', J, [(0, -w*1.5), (L, -w*.55), (L, w*.55), (0, w*1.5)], 'Jarum', .0085, .0098, .0004); rk = rr*(.28 if nm == 'Kecepatan' else .26); knop(f'Jarum_{nm}_Pusat', G.X, q[0], q[1], rk, .0125, 'Plastik_Halus', 56, .0018); bm = bmesh.new(); putar(bm, o, nn, [(.0126, rk*.86), (.0131, rk*.83), (.0126, rk*.80)], 56, False); new_obj(f'Jarum_{nm}_Garis', bm, 'Aksen')
    a, b = G.px(uv('1435,260'))[0]; duri('Meter_Tombol_Alas', G.X, bulat([(a-.006, b-.022), (a+.006, b-.022), (a+.006, b+.022), (a-.006, b+.022)], .004), 'Gelap', .002, .0055, .001); knop('Meter_Tombol', G.X, a, b-.008, .0042, .020, 'Plastik_Tombol', 28)
def semua(): bantal(); sisipan(); laci(); kisi_tengah(); kisi_samping(); layar(); ac(); wadah(); meter()
