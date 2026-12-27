"""Muka depan: lampu utama, pita hitam, emblem, gril, pelat nomor, lampu kabut, lidah bawah. Detail lampu ditembakkan dari foto W13 ke permukaan lensa."""
import math
import bmesh
from mathutils import Vector
from . import muka, common
from .bentuk import *
from .muka import bagi_n, T_, SEG
from .tambal import loft
from .alat import bulat, lingkar, _geser, _luas, putar, pelat
from .bantu import cor, teks3d
from .common import new_obj, B, add_tube, ellipse_2d
def _p(s): return np.array([tuple(map(float, q.split(','))) for q in s.split()])
class Kulit:
    """Permukaan lampu dari kurva atas dan bawah; koordinat (a,b) meter sepanjang dan tegak; n = ke luar."""
    def __init__(k, atas, bawah, param, gembung=.006, n=161):
        t = np.linspace(0, 1, n); f = lambda C: (lambda p: np.stack([np.interp(t, (p-p[0])/(p[-1]-p[0]), C[:, c]) for c in range(3)], 1))(np.array([param(q) for q in C])); k.A, k.B, k.t = f(atas), f(bawah), t; k.g = gembung
        m = (k.A+k.B)/2; k.L = np.linalg.norm(np.diff(m, axis=0), axis=1).sum(); k.H = np.linalg.norm(k.A-k.B, axis=1).mean()
    def P(k, u, v): i = lambda C: np.stack([np.interp(u, k.t, C[:, c]) for c in range(3)], -1); a, b = i(k.A), i(k.B); return b+(a-b)*np.asarray(v)[..., None]
    def N(k, u, v):
        e = .004; q = lambda x: np.clip(x, 0, 1); du = k.P(q(u+e), v)-k.P(q(u-e), v); dv = k.P(u, np.asarray(v)+e)-k.P(u, np.asarray(v)-e); N = np.cross(du, dv); N /= np.linalg.norm(N, axis=-1)[..., None]; return N
    def X(k, u, v, n=0.): u, v = np.asarray(u, float), np.asarray(v, float); N = k.N(u, v); w = np.clip(4*v*(1-v), 0, 1)*k.g; return k.P(u, v)+N*(np.asarray(n)+w)[..., None]*k.arah
    arah = 1.
    def pas(k, luar):
        N = k.N(np.array(.5), np.array(.5)); k.arah = 1. if N@np.array(luar) > 0 else -1.; return k
    def balik(k, foto, uv, n=0.):
        """Piksel foto -> (u,v) di kulit."""
        U, V_ = np.meshgrid(np.linspace(0, 1, 401), np.linspace(-.25, 1.25, 151), indexing='ij'); Q = k.X(U.ravel(), V_.ravel(), n); Q = Q*[-1, 1, 1] if foto in KIRI else Q; p = proy(foto, Q); uv = np.atleast_2d(uv); i = np.array([((p-q)**2).sum(1).argmin() for q in uv]); return np.c_[U.ravel()[i], V_.ravel()[i]]
KIRI = ('W13', 'e03', 'e05', 'W6', 'W3', 'e07', 'e09', 'e18', 'e01', 'e02', 'e04', 'e08')
def bidang(k):
    """Fungsi X(a,b,n) meter untuk cor/pelat di atas kulit."""
    return lambda a, b, n=0.: Vector(B(*k.X(np.array(a/k.L), np.array(b/k.H), n)))
def kisi(nama, k, u, v, n, mat, **kw):
    """Lembar kisi: u, v larik; n skalar/larik (kedalaman)."""
    U, V_ = np.meshgrid(u, v, indexing='ij'); return loft(nama, k.X(U, V_, np.broadcast_to(n, U.shape)), mat, cermin=True, **kw)
def bilah(nama, k, atas, bawah, n0, mat, m=40, tebal=.006, r=.0025, cb=.0006):
    """Bilah di kulit antara dua garis (u,v): muka cembung kecil dan sisi masuk sedalam tebal."""
    f = lambda P: bagi_n(np.c_[np.array(P)*[k.L, k.H], np.zeros(len(P))], m)[:, :2]/[k.L, k.H]; a, b = f(atas), f(bawah); R = []
    for t, d in ((0, -tebal), (0, -r), (.08, -r*.25), (.22, cb*.6), (.5, cb), (.78, cb*.6), (.92, -r*.25), (1, -r), (1, -tebal)): q = a*(1-t)+b*t; R.append(k.X(q[:, 0], q[:, 1], n0+d))
    return loft(nama, np.array(R), mat, cermin=True, sudut=50)
def kulit_depan():
    if not SEG: muka.garis2()
    a = halusi(np.vstack([[(.4665, -.7045, .9125)], HKS[1:-1]-[0, 0, .0075], [(.7425, -.4155, .953), tuple(SISI.X([(-.4035, .9455)])[0]-[.003, 0, 0])]]), 60); b = np.vstack([SEG['L2L3'], SEG['L3L4'][1:]])+[0, 0, .0045]; b[0] += [.0015, 0, 0]
    return Kulit(a, b, lambda q: q[0]+q[1]).pas((.5, -.8, .2))
def lampu_depan():
    k = kulit_depan(); f = lambda s, n=-.004: k.balik('W13', _p(s), n); u = np.linspace(0, 1, 50); X = bidang(k)
    # rumah hitam: dinding dan dasar
    kisi('Lampu_Depan_Rumah', k, np.linspace(-0., 1, 40), np.linspace(-.02, 1.02, 7), np.array([0, -.050, -.056, -.058, -.056, -.050, 0])-.001, 'Gelap', sudut=60)
    # lensa bening + bibir hitam keliling
    kisi('Lampu_Depan_Lensa', k, u, np.linspace(0, 1, 13), 0., 'Lensa', sudut=60)
    for nm, v0, v1 in (('Atas', .955, 1.0), ('Bawah', 0., .035)): bilah('Lampu_Depan_Bibir_'+nm, k, [(q, v1) for q in u], [(q, v0) for q in u], .0004, 'Plastik_Halus', tebal=.004, r=.0008)
    # krom L atas, krom L bawah
    at = f('763,820 850,805 960,786 1060,769 1160,752 1190,740 1213,729'); bw = f('763,833 850,820 960,801 1060,783 1115,776 1140,777 1160,783 1190,772 1213,732'); bilah('Lampu_Depan_Krom_Atas', k, at, bw, -.004, 'Krom', m=60, tebal=.016, cb=.0032)
    b1 = f('773,861 850,871 915,881 1000,871 1060,864 1115,856 1134,846 1149,826 1163,804 1186,796'); b2 = f('773,869 850,879 916,890 1000,881 1060,874 1120,866 1160,859 1194,851 1191,830 1187,800'); bilah('Lampu_Depan_Krom_Bawah', k, b1, b2, -.004, 'Krom', m=60, tebal=.016, cb=.0032)
    # sein di ujung dalam dan bingkai ruang lampu
    q = f('775,838 826,831 826,866 775,858', -.012); bm = bmesh.new(); cor(bm, X, [(a*k.L, b*k.H) for a, b in q], (), -.030, -.010, 0, .001); new_obj('Lampu_Depan_Sein', bm, 'Sein', mirror=True, sharp_angle=40)
    # empat reflektor: corong miring dengan dudukan LED dan pelat bergaris
    batas = [f(s, -.012) for s in ('830,830 895,820 903,874 830,863', '903,819 966,809 970,874 910,877', '974,808 1040,798 1052,866 978,873', '1048,797 1108,788 1118,856 1060,865')]
    for i, c in enumerate(batas):
        c = c*[k.L, k.H]; m = c.mean(0); c = np.array(bulat([tuple(p) for p in c], .008, 5)); c = c if _luas(c) > 0 else c[::-1]; R = []; fok = m+[.006, .004]
        for t, d in ((1, -.010), (.965, -.0115), (.93, -.018), (.84, -.028), (.68, -.037), (.48, -.0425), (.26, -.045)): q = fok*(1-t)+c*t; R.append([k.X(a/k.L, b/k.H, d) for a, b in q])
        loft(f'Lampu_Depan_Reflektor_{i+1}', R, 'Krom_Satin' if 0 else 'Reflektor', tutup=True, ujung=(False, True), cermin=True, sudut=35)
        bm = bmesh.new(); L_ = [(fok[0]-.010, fok[1]-.013), (fok[0]+.011, fok[1]-.012), (fok[0]+.008, fok[1]+.004), (fok[0]-.006, fok[1]+.004)]; cor(bm, X, bulat(L_, .002, 3), (), -.046, -.020, 0, .0015); new_obj(f'Lampu_Depan_Dudukan_{i+1}', bm, 'Plastik_Halus', mirror=True, sharp_angle=40)
        bm = bmesh.new(); cor(bm, X, bulat([(fok[0]-.006, fok[1]-.001), (fok[0]+.007, fok[1]-.001), (fok[0]+.0055, fok[1]+.003), (fok[0]-.0045, fok[1]+.003)], .001, 2), (), -.021, -.0188, 0, .0005); new_obj(f'Lampu_Depan_LED_{i+1}', bm, 'LED', mirror=True, sharp_angle=40)
        # rusuk pembaur halus di sisi luar tiap corong
        for j in range(5): t = .16+.17*j; a, b = batas[i][0]*(1-t)+batas[i][3]*t, batas[i][1]*(1-t)+batas[i][2]*t; a, b = a*(1-.62)+b*.62, b; q = np.linspace(a, b, 8); w = .010; P0 = k.X(q[:, 0], q[:, 1]+w, -.0165-.010*np.sin(np.linspace(.2, 1.2, 8))); P1 = k.X(q[:, 0], q[:, 1]-w, -.0165-.010*np.sin(np.linspace(.2, 1.2, 8))); loft(f'Lampu_Depan_Rusuk_{i+1}_{j+1}', [P0, (P0+P1)/2+(P0-(P0+P1)/2)*0+k.N(q[:, 0], q[:, 1])*k.arah*.0016, P1], 'Reflektor', cermin=True, sudut=20, tebal=.0008)
    # bingkai hitam di antara reflektor dan krom
    mk = k.balik('W13', _p('772,834 850,822 960,803 1060,785 1115,778 1138,780 1158,786 1160,802 1146,825 1130,845 1113,854 1060,862 1000,869 915,879 850,869 772,859'), -.010)*[k.L, k.H]; mk = [tuple(p) for p in mk]; lb = [bulat([tuple(p) for p in c*[k.L, k.H]], .008, 5) for c in batas]+[[tuple(p) for p in f('777,838 826,831 826,866 777,857', -.010)*[k.L, k.H]]]
    bm = bmesh.new(); cor(bm, X, _rapat(mk, .012), [_rapat(q, .012) for q in lb], -.013, -.010, 0, .0006); new_obj('Lampu_Depan_Bingkai', bm, 'Plastik_Halus', mirror=True, sharp_angle=40)
def _rapat(P, h): return rapat(P, h)
PITA = Medan('D', np.vstack([HKF-[0, 0, .004], [(0, -.765, .862), (.108, -.765, .8615), (.20, -.7605, .8625), (.32, -.748, .8635), (.40, -.728, .863), (.465, -.702, .860)], [(0, -.7700, .888), (.22, -.7665, .888), (.42, -.7185, .888)]]), halus=2e-6)
def _c(P): P = [tuple(p) for p in P]; return P+[(-x, z) for x, z in P[::-1] if abs(x) > 1e-6]
def lambang(nama, X, w, h, mat='Krom', d=.004):
    """Lambang tiga elips Toyota: w, h = setengah lebar/tinggi luar; pita bertepi lengkung dengan tebal garis berubah."""
    bm = bmesh.new()
    def elips(cx, cy, a, b, ta, tb, z=0.):
        """ta = tebal garis di ujung mendatar, tb = tebal di atas/bawah."""
        n = 72; R = []
        for i in range(n):
            t = i/n*math.tau; c, s = math.cos(t), math.sin(t); q = []
            for f, e in ((0, 0), (.0, .55), (.18, .9), (.5, 1.), (.82, .9), (1, .55), (1, 0)): q.append(bm.verts.new(X(cx+(a-ta*f)*c, cy+(b-tb*f)*s, z+d*e)))
            R.append(q)
        for i in range(n):
            for j in range(6): bm.faces.new((R[i][j], R[(i+1) % n][j], R[(i+1) % n][j+1], R[i][j+1]))
    elips(0, 0, w, h, .15*w, .14*h); elips(0, .455*h, .715*w, .455*h, .12*w, .175*h, .0002); elips(0, 0, .325*w, .92*h, .135*w, .10*h, .0004); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return new_obj(nama, bm, mat, sharp_angle=45)
def pita():
    ka = np.vstack([HKF[:, [0, 2]]-[0, .0035]]); bwh = [(.4655, .8625), (.40, .8655), (.32, .866), (.20, .865), (.113, .8635), (.098, .828), (.0895, .797), (.078, .779), (.058, .766), (.030, .759), (0, .757)]
    P2 = Medan('D', np.vstack([PITA.X([(x, z) for x in (0, .1, .2, .32, .42, .46) for z in (.865, .888, .912)]), [(0, -.778, .84), (0, -.783, .80), (0, -.780, .762), (.05, -.778, .83), (.05, -.782, .80), (.085, -.771, .80), (.07, -.776, .775), (.10, -.768, .84), (.03, -.780, .765)]]), halus=4e-6)
    lembar('Pita_Depan', P2, _c(np.vstack([ka, bwh])), mat='Cat_Hitam', h=.018, r=.002, sisip=.018, cermin=False)
    xs_ = np.linspace(0, .462, 40); X_ = lambda xs_, z, n: PITA.X(np.c_[xs_, z], n)
    for nm, z, x0 in (('Atas', .9065, 0), ('Bawah', .8665, .118)):
        x = np.linspace(x0, .463, 40); zz = np.interp(x, [0, .30, .463], [z, z, z+(.0005 if nm == 'Bawah' else .0)]); R = [P2.X(np.c_[x, zz+dz], n) for dz, n in ((.0032, .0), (.0026, .0022), (0, .0032), (-.0026, .0022), (-.0032, .0))]; loft('Pita_Krom_'+nm, R, 'Krom', cermin=True, sudut=50)
    x = np.linspace(.0845, .110, 6); loft('Pita_Krom_Kecil', [P2.X(np.c_[x, .8375+dz+0*x], n) for dz, n in ((.0032, 0), (.0025, .0022), (0, .003), (-.0025, .0022), (-.0032, 0))], 'Krom', cermin=True, sudut=50)
    X = lambda a, b, n=0.: Vector(B(*(P2.X([(a, .8275+b)], .0015+n)[0]))); lambang('Emblem_Depan', X, .0735, .0505)
def _tepi_gril(): return np.vstack([SEG['G1G2']])
def gril():
    if not SEG: muka.garis2()
    E = _tepi_gril(); G = Medan('D', np.vstack([E[::2], SEG['N1G1r'][::2], SEG['O1G3'][::2], SEG['G3G2'], [(0, -.777, .796), (0, -.776, .62), (0, -.774, .48), (.3, -.765, .62), (.3, -.763, .48)]]), halus=1e-5); xe = lambda z: np.interp(-z, -E[:, 2], E[:, 0]); D = lambda x, z, d: np.c_[x, G.f(np.c_[x, np.full(len(x), z) if np.isscalar(z) else z])+d, z if not np.isscalar(z) else np.full(len(x), z)]
    ZZ = (.737, .671, .609, .550, .484, .418); XS = (.366, .374, .389, .402, .420, .430)
    for i, (z, xs_) in enumerate(zip(ZZ, XS)):
        x1 = xe(z-.006)-.002; x = np.r_[np.linspace(0, xs_-.004, 14), np.linspace(xs_, xs_+.031, 7), np.linspace(xs_+.036, x1, 9)]; w = np.clip((x-xs_)/.031, 0, 1); hb = .0075+.0185*w; ha = .0045+.0015*w
        R = [D(x, z+dz, d) for dz, d in ((ha*.6, .070+0*x), (ha*.9, .024+0*x), (ha, .0205+0*x), (ha-.0012, .0185+0*x), (-hb+.0025, .0125-.002*w), (-hb+.0006, .0128-.002*w), (-hb, .0142-.002*w), (-hb-.0015, .022+0*x), (-hb-.004, .070+0*x))]
        loft(f'Gril_Bilah_{i+1}', np.array(R), 'Plastik_Gril', cermin=True, sudut=35)
        for j, (a, b) in enumerate(((.040, .142), (.218, .315+.004*i))):                      # rusuk pendek di bawah tiap bilah
            if i in (3, 4) and j == 0: continue
            q = np.linspace(a, b, 7); loft(f'Gril_Rusuk_{i+1}_{j+1}', [D(q, z-.0115, .040+0*q), D(q, z-.0115, .0185+0*q), D(q, z-.0135, .0170+0*q), D(q, z-.0155, .0185+0*q), D(q, z-.0160, .040+0*q)], 'Plastik_Gril', cermin=True, sudut=40)
    # alis atas, latar, sirip tegak
    x = np.linspace(0, .455, 30); al = [D(np.minimum(x, xe(z)-.001), z, d) for z, d in ((.7945, .006), (.788, .009), (.772, .020), (.755, .030), (.750, .070))]; loft('Gril_Alis', al, 'Plastik_Gril', cermin=True, sudut=40)
    zz = np.linspace(.800, .330, 14); loft('Gril_Latar', [D(np.linspace(0, xe(z)+.02, 24), z, .072) for z in zz], 'Gelap', cermin=True, sudut=60)
    tp = np.vstack([SEG['O1G3'], SEG['G3G2'][1:], SEG['G1G2'][::-1][1:], bagi_n(np.array([T_['G1'], T_['N1'], (0, -.7755, .7955)]), 14)[1:]]); loft('Gril_Dinding', [tp+[0, d, 0]-(tp-[0, 0, .57])*[1, 0, 1]*k_ for d, k_ in ((.004, -.004), (.030, 0), (.078, .01))], 'Plastik_Gril', cermin=True, sudut=40)
    # dudukan dan pelat nomor
    sp = -.770; Xp = lambda a, b, n=0.: Vector(B(-a, sp-n, .498+b)); bm = bmesh.new(); cor(bm, Xp, bulat([(-.236, -.080), (.236, -.080), (.236, .082), (-.236, .082)], .006, 4), (), -.040, -.002, .001, .002); new_obj('Dudukan_Pelat_Depan', bm, 'Plastik_Halus', sharp_angle=40); pelat_nomor('Depan', Xp)
def pelat_nomor(nm, X):
    bm = bmesh.new(); cor(bm, X, bulat([(-.215, -.0675), (.215, -.0675), (.215, .0675), (-.215, .0675)], .009, 6), (), -.009 if nm == 'Belakang' else -.002, .0002, .0003, .0004); new_obj('Pelat_'+nm, bm, 'Pelat_Putih', sharp_angle=40)
    bm = bmesh.new(); cor(bm, X, bulat([(-.212, -.0645), (.212, -.0645), (.212, .0645), (-.212, .0645)], .008, 6), [bulat([(-.2085, -.061), (.2085, -.061), (.2085, .061), (-.2085, .061)], .006, 6)], .0002, .0009, 0, .0003); new_obj('Pelat_Bingkai_'+nm, bm, 'Huruf', sharp_angle=40)
    for i, (a, b) in enumerate(((-.115, .049), (.115, .049))): bm = bmesh.new(); u = X(0, 0, 1)-X(0, 0, 0); putar(bm, X(a, b, 0), u, [(0, .0065), (.0016, .0062), (.0024, .0045)], 20); new_obj(f'Pelat_Baut_{nm}_{i+1}', bm, 'Krom_Satin', sharp_angle=40)
    teks3d('Pelat_Huruf_'+nm, 'AVANZA', lambda a, b, n: X(a, b-.010, .0004+n), .330, 'Huruf', tebal=.0008, font='C:/Windows/Fonts/arialbd.ttf')
def kabut():
    if not SEG: muka.garis2()
    tep = np.vstack([SEG['F1F7b'], SEG['F7bF6'][1:], SEG['F6F5'][1:], SEG['F5F2'][1:], SEG['F2F1'][1:-1]]); c, r = (.7165, .634), .0465
    isi = [(c[0]+q*np.cos(t), -.573-.10*(-q*np.cos(t)) if 0 else -.573+.10*q*np.cos(t), c[1]+q*np.sin(t)) for q in (.030, .050) for t in np.arange(0, 6.28, .7)]+[(.768, -.540, .585), (.770, -.538, .53), (.768, -.542, .475), (.625, -.632, .682), (.60, -.655, .688)]
    F_ = Medan('D', np.vstack([tep+[0, .013, 0], isi]), halus=2e-5); lembar('Bezel_Kabut', F_, [(p[0], p[2]) for p in tep], [lingkar(*c, r, 40)], mat='Plastik', h=.014, r=.0025, sisip=.012, celah=.0015)
    pt_ = np.vstack([tep, tep[:1]]); loft('Bezel_Kabut_Dinding', [pt_+[0, d, 0] for d in (.0035, .012, .034)], 'Plastik', cermin=True, sudut=50)
    s0 = -.5745; a = Vector((0, 1, 0)); o = lambda d: Vector(B(c[0], s0+d, c[1])); par = lambda *P: [(z, q) for z, q in P]
    for nm, prof, mat, t in (('Reflektor', par((.004, .0462), (.001, .0455), (-.004, .0440), (-.014, .0395), (-.024, .0300), (-.030, .0160)), 'Reflektor', True), ('Cincin', par((-.020, .0475), (.006, .0475), (.0075, .0465), (.006, .0450), (-.002, .0445)), 'Plastik_Halus', False), ('Lampu', par((-.030, .0150), (-.012, .0150), (-.006, .0135), (-.0015, .0085), (0, .0004)), 'Lensa', False), ('LED', par((-.028, .006), (-.020, .006), (-.019, .004)), 'LED', True), ('Lensa', par((.0005, .0450), (.0030, .0440), (.0065, .0340), (.0085, .0200), (.0092, .0004)), 'Lensa', False)):
        bm = bmesh.new(); putar(bm, o(0), a, prof, 40, t); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); new_obj('Lampu_Kabut_'+nm, bm, mat, mirror=True, sharp_angle=40)
def lidah():
    """Karet penahan angin hitam di bawah bumper."""
    x = np.r_[np.linspace(0, .40, 14), np.linspace(.42, .475, 5)]; s = np.interp(x, [0, .25, .42, .475], [-.735, -.728, -.700, -.678]); zb = np.interp(x, [0, .39, .455, .475], [.190, .190, .212, .232]); R = [np.c_[x, s+d, zb*(1-t)+.262*t] for d, t in ((.012, 1), (0, .92), (-.002, .5), (0, .06), (.003, 0), (.008, 0), (.012, .5))]; loft('Lidah_Bawah', R, 'Plastik', cermin=True, sudut=45)
