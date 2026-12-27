"""Ekor NMAX: jok bertingkat berjahit, behel bersudut, tutup ekor, dua lampu rem terpisah, sein bawah, rumah pelat dan reflektor."""
import math
import bmesh, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from . import common
from .common import B, new_obj, HALF_WB
from .alat import bulat, baut, putar, lingkar, _geser, _luas
from .bantu import cor, sisi
from .garis import pasang, turun, _sinar, bidang
from .medan import MedanB, lembar, penuh
from .tambal import panel, garis as lurus, sambung, halus, loft, contoh
from .bodi_belakang import FB
_C = {}
SIL = [(1.4593,.8326),(1.48,.8167),(1.4991,.8071),(1.5102,.7944),(1.5278,.7753),(1.5469,.7594)]; BWH = [(1.5469,.7594),(1.5326,.7403),(1.512,.7165),(1.4724,.6799),(1.4374,.664)]
LIPAT = np.array([(.1475,1.4552,.7646),(.1571,1.442,.7472),(.1698,1.3827,.7162),(.1811,1.3294,.6849),(.1941,1.2751,.6534)])
def medan():
    if not _C:
        _C['atas'] = MedanB([(0, s, z) for s, z in SIL]+[(.1678,1.4093,.7845),(.0320,1.5042,.7910),(.0280,1.5200,.7756),(.0834,1.5021,.7759),(.0940,1.4962,.7646),(.1475,1.4552,.7646),(.1763,1.3498,.8032),(.10,1.440,.8040)], 4e-5)
        r = _C['atas'].f14([(1000,524),(1030,525),(1060,527),(1085,528.5)]); _C['rabung'] = r
        _C['bawah'] = MedanB([(0, s, z) for s, z in BWH]+[(x, float(_C['atas'].s([(x, z)])[0]), z) for x, z in r]+[(.1226,1.47,.7407),(.0904,1.4931,.7434),(.119,1.4495,.6924),(.1451,1.4267,.6925),(.1328,1.3783,.657)]+[tuple(p) for p in LIPAT[1:4]], 6e-5)
    return _C
def jok():
    T = np.array([(.6422,.6148),(.6613,.6434),(.6931,.6784),(.7249,.7071),(.7567,.7341),(.7885,.7564),(.8203,.7611),(.9157,.7627),(1.0111,.7659),(1.0429,.7738),(1.0905,.7865),(1.1382,.8135),(1.1779,.8421),(1.2065,.858),(1.2653,.8628),(1.3606,.8691),(1.456,.8739),(1.475,.874)])
    q = np.linspace(.6422, 1.475, 300); t = np.interp(q, T[:, 0], T[:, 1]); t = np.convolve(np.pad(t, 5, 'edge'), np.ones(11)/11, 'valid'); zt = lambda s: np.interp(s, q, t)
    A = turun(FB, 23, [(1082,607.5),(1100,598),(1150,578),(1200,559),(1220,549),(1250,533),(1280,519),(1310,508),(1350,497)], 60); u = np.r_[.642, .80, A[:, 1], 1.36, 1.42, 1.47]; zb_ = np.r_[.608, .610, A[:, 2]+.002, .824, .830, .834]; zb = lambda s: np.interp(s, u, zb_)
    pl = np.array([(.642,.046),(.648,.060),(.66,.072),(.70,.098),(.75,.128),(.80,.152),(.853,.171),(.92,.188),(1.0,.199),(1.08,.205),(1.15,.202),(1.22,.186),(1.30,.160),(1.36,.146),(1.41,.132),(1.44,.114),(1.46,.084),(1.473,.030)]); pw = lambda s: np.interp(s, halus(np.c_[pl, pl[:, 0]*0], 200)[:, 0], halus(np.c_[pl, pl[:, 0]*0], 200)[:, 1])
    S = np.r_[.6422+np.linspace(0, 1, 14)**1.8*.06, np.linspace(.71, 1.40, 70), 1.40+.073*np.sin(np.linspace(0, math.pi/2, 16))[1:]]; R = []
    for s in S:
        a, b, w = zt(s), zb(s), pw(s); e = max(0., (s-1.415)/.058); a -= .024*(1-math.sqrt(max(0., 1-min(1, e)**2))); a = max(a, b+.006); r = []; atas = np.interp(s, [.65, .8, 1.0, 1.12, 1.22, 1.45], [.80, .86, .86, .82, .84, .86])
        for t_ in np.linspace(-1, 1, 49):
            v = abs(t_); g = math.copysign(1, t_)
            if v > .62: k = (1-v)/.38; x = w*(1-(1-atas)*k**1.25); z = b+(a-b)*.80*k                         # dinding samping sedikit miring
            else: k = v/.62; h = (1-k**5.5)**(1/2.6); x = w*atas*k**.94; z = b+(a-b)*(.80+.20*h)               # muka duduk, bahu bulat
            r.append((x*g, s, z))
        R.append(r)
    o = loft('Jok', R, 'Jok_Hitam', uv=30., sudut=62, ujung=(True, True)); loft('Jok_Alas', [[(x*.985, s, r[0][2]-.004+dz) for x, dz in ((r[0][0], .006), (r[0][0], -.006), (0, -.010), (-r[0][0], -.006), (-r[0][0], .006))] for r, s in zip(R[3:-18], S[3:-18])], 'Plastik', sudut=60)
    # jahitan: garis dibaca di f23, dijatuhkan ke kulit jok
    bm = bmesh.new(); bm.from_mesh(o.data); bv = BVHTree.FromBMesh(bm); bm.free(); al = bmesh.new(); bj = bmesh.new()
    def turunkan(uv):
        p, d = _sinar(23, uv); O = B(*p); o_ = []
        for q in d:
            D = (B(*(p+q))-O).normalized(); h = bv.ray_cast(O, D)
            if h[0]: o_.append((h[0], h[1]))
        return o_
    def jahit(P):
        P = [(p, n) for p, n in P if n is not None]; pts = [p+n*.0002 for p, n in P]; common.add_tube(al, pts, common.ellipse_2d(.0014, .0010, 6)); L = np.r_[0, np.cumsum([(b-a).length for a, b in zip(pts, pts[1:])])]; m = int(L[-1]/.0062)
        for i in range(m):
            for g in (-.0030, ):
                a, b = i*.0062, i*.0062+.0040; c = [Vector([np.interp(x, L, [p[k] for p in pts]) for k in range(3)]) for x in (a, (a+b)/2, b)]; j = min(int(np.searchsorted(L, a)), len(P)-1); n = P[j][1]; t = (c[2]-c[0]).normalized(); o2 = t.cross(n).normalized()*g; common.add_tube(bj, [c[0]+o2, c[1]+o2+n*.0006, c[2]+o2], common.ellipse_2d(.00050, .00045, 5))
    for uv in ([(1301,451),(1290,461),(1268,484),(1248,508),(1232,532),(1221,547)], [(1350,451),(1338,462),(1325,478),(1314,494),(1309,502)]):
        P = turunkan(halus(np.c_[np.array(uv, float), np.zeros(len(uv))], 40)[:, :2]); jahit(P); jahit([(Vector((-p.x, p.y, p.z)), Vector((-n.x, n.y, n.z))) for p, n in P][::-1])
    def lintang(s, x1, k=0.):                                                                         # jahitan melintang di atas
        o_ = []
        for x in np.linspace(-x1, x1, 41): h = bv.ray_cast(B(x, s+k*(x/x1)**2, 1.2), Vector((0, 0, -1))); o_ += [(h[0], h[1])] if h[0] else []
        return o_
    jahit(lintang(1.196, .150, .030)); jahit(lintang(1.262, .125, .05)); new_obj('Jok_Alur', al, 'Gelap', sharp_angle=60); new_obj('Jok_Jahitan', bj, 'Benang', sharp_angle=60)
def behel():
    """Batang pegangan bersudut: tepi luar atas dari f14 + f23, penampang kotak miring yang melebar ke belakang."""
    O = pasang(14, [(1148,497),(1140,481),(1135,471),(1122,463),(1110,456),(1096,449.5),(1085,445.2),(1080,443.5)], 23, [(1308,499),(1338,485),(1365,472.5),(1390,462),(1415,453.5),(1440,446.5),(1465,440),(1477,437.5)], der=4, lapor='behel')
    P = np.vstack([O[::6], [(.098,1.512,.8782),(.070,1.531,.8775),(.040,1.538,.8772),(0,1.541,.8770)]]); e = np.array([p for p in P]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))]; t = np.linspace(0, L[-1], 70); Q = np.stack([np.interp(t, L, e[:, k]) for k in range(3)], 1); K = np.ones(3)/3; Q[1:-1] = np.stack([np.convolve(Q[:, k], K, 'valid') for k in range(3)], 1); R = []
    for i, p in enumerate(Q):
        a, b = Q[max(i-1, 0)], Q[min(i+1, len(Q)-1)]; d = b-a if i < len(Q)-1 else np.array([-1., 0, 0]); d /= np.linalg.norm(d); d[2] *= .3; n = np.array([-d[1], d[0], 0]); n /= np.linalg.norm(n); u = min(1., i/14); w = .008+.019*u; h = .005+.010*u; dn = np.array([0, 0, -1.])        # n = ke dalam
        s = [p+n*.0015, p+n*w+dn*.0012, p+n*(w+.001)+dn*(h*.75), p+n*(w*.55)+dn*(h+.004*u), p-n*.0045*u+dn*(h*.80), p-n*.0045*u+dn*(h*.42)]; z = []
        for m in range(6): q, x, y = s[m], s[m-1], s[(m+1) % 6]; r = min(.0022, .3*np.linalg.norm(x-q), .3*np.linalg.norm(y-q)); p1, p2 = q+(x-q)/np.linalg.norm(x-q)*r, q+(y-q)/np.linalg.norm(y-q)*r; z += [p1*(1-k)**2+q*2*k*(1-k)+p2*k*k for k in (0, .5, 1)]
        R.append(z)
    R += [[np.array(p)*[-1, 1, 1] for p in r] for r in R[:-1]][::-1]; loft('Behel', R, 'Satin_Hitam', tutup=True, ujung=(True, True), sudut=30)
    # dua kaki behel turun ke rangka di bawah jok
    kk = bmesh.new()
    for sg in (1, -1): common.add_tube(kk, [B(sg*.158, 1.345, .838), B(sg*.150, 1.36, .815), B(sg*.140, 1.375, .795)], common.ellipse_2d(.012, .007, 12)); common.add_tube(kk, [B(sg*.172, 1.262, .802), B(sg*.160, 1.27, .790), B(sg*.150, 1.28, .775)], common.ellipse_2d(.012, .006, 12))
    new_obj('Behel_Kaki', kk, 'Satin_Hitam', sharp_angle=50)
LAMPU = [(1114,506),(1110,501),(1030,500.5),(1026,503),(1018.5,514),(1057,514),(1064,520),(1088,521),(1100,519)]
def tutup():
    C = medan(); M, N = C['atas'], C['bawah']; F = lambda M, uv: [tuple(p) for p in M.f14(uv)]
    H = [(1000,468),(1030,471),(1060,479.5),(1095,489.5),(1121.5,493),(1112.5,507),(1103.5,520),(1105,527),(1085,528.5),(1060,527),(1030,525),(1000,524)]; L = bulat(F(M, LAMPU), [.004,.004,.004,.002,.002,.004,.004,.006,.006], 5); K = penuh(M.f14(H)); lb = [L, [(-x, z) for x, z in L][::-1]]
    lembar('Tutup_Ekor', M, bulat(K, .0015, 3), lb, 'Satin_Hitam', -.0026, 0, .0012, .007); g = lambda d: _geser(L if _luas(L) > 0 else L[::-1], d)
    lembar('Bingkai_Rem', M, g(.0004), [g(.0032)], 'Hitam_Kilap', -.020, .0008, .0007, .006, cermin=True); lembar('Rumah_Rem', M, g(.0006), (), 'Merah_Gelap', -.0215, -.0195, 0, .007, cermin=True); lembar('Kaca_Rem', M, g(.0030), (), 'Kaca_Rem', -.0022, -.0004, .0004, .007, cermin=True)
    for n, uv in (('Batang_Rem_Atas', [(1108,506),(1103,503.5),(1030,503.5),(1025.5,509),(1098,509.5)]), ('Batang_Rem_Bawah', [(1097,512.3),(1063,512.3),(1067,517.5),(1088,518)])): lembar(n, M, bulat(F(M, uv), .0015, 3), (), 'Merah_Rusuk', -.0120, -.0060, .0010, .005, cermin=True, uv=42.)
    c = np.array([0, float(M.s([(0, .7985)])[0]), .7985]); n = M.n([(0, .7985)])[0]; a = B(*(c+n))-B(*c); p = B(*c); e = bmesh.new(); putar(e, p-a*.004, a, [(0, .0200), (.0052, .0200), (.0066, .0188), (.0066, .0165), (.0050, .0160)], 48); new_obj('Emblem_Ekor_Dudukan', e, 'Satin_Hitam', sharp_angle=34); C['emblem'] = (p+a*.0012, a, .0155)
    # bagian bawah: muka belakang, sein, sisi
    V = lambda uv: F(N, uv); Hb = [(1000,524),(1030,525),(1060,527),(1085,528.5),(1105,529)]; q = N.f14(Hb); q = np.vstack([q, LIPAT[1:4][:, [0, 2]], [(.176, .664), (.150, .652), (.118, .652), (.100, .668), (.082, .6705), (0, .6700)]]); sn = bulat(V([(1066,535),(1087,535.5),(1092,540),(1104,569),(1075,570),(1073.5,561)]), .003, 4)
    lembar('Bawah_Ekor', N, bulat(penuh(q), .0015, 3), [sn, [(-x, z) for x, z in sn][::-1]], 'Satin_Hitam', -.0026, 0, .0010, .008); h = lambda d: _geser(sn if _luas(sn) > 0 else sn[::-1], d)
    lembar('Bingkai_Sein_Blk', N, h(.0004), [h(.0026)], 'Hitam_Kilap', -.018, .0010, .0008, .006, cermin=True); lembar('Reflektor_Sein_Blk', N, h(.0008), (), 'Reflektor_Rusuk', -.0165, -.0145, 0, .006, cermin=True, uv=42.); lembar('Kaca_Sein_Blk', N, h(.0024), (), 'Kaca_Bening', -.0020, .0002, .0006, .006, cermin=True)
    lembar('Rusuk_Sein_Blk', N, bulat(V([(1099,541),(1103,541),(1119,574),(1107,583),(1104.5,580.5),(1113.5,573)]), .0008, 3), (), 'Satin_Hitam', -.001, .0040, .0012, .005, cermin=True)
    b = bmesh.new()
    for sg in (1, -1): x, z = .1328, .657; s = float(N.s([(x, z)])[0]); d = N.n([(x, z)])[0]; p = B(sg*x, s, z); baut(b, p, Vector((sg*d[0], -d[1], d[2])), .0062, .004, 'L')
    new_obj('Baut_Ekor', b, 'Baut_Hitam', sharp_angle=30)
    # sisi hitam di bawah buntut abu-abu: dari tepi abu-abu ke lipatan belakang
    ats = turun(FB, 23, [(1467,509),(1458,513),(1440,524),(1395,550),(1350,578),(1328,590),(1310,594)], 41)-[.0016, 0, .0006]; dl = LIPAT.copy(); dl[1:4, 1] = N.s(LIPAT[1:4][:, [0, 2]]); dl[0] = ats[0]; dl[4] = (.1960, 1.2850, .6440); bw = halus(dl, 41); bw[-1] = (.1985, 1.262, .6385)
    panel('Sisi_Ekor', [dict(sisi=[ats, lurus(ats[-1], bw[-1], (.002, 0, 0)), bw[::-1], ats[:1]], n=(41, 9), gembung=.002)], 'Satin_Hitam', r=.003)
def lidah():
    """Lidah pemegang pelat: penampang dari f23 (sisi) dan f14 (lebar); drum reflektor, lampu pelat, braket, reflektor merah."""
    S = lambda uv, x: bidang(23, [uv], x=-x)[0]; W = lambda px, y, s: abs(bidang(14, [(1000+px, y)], s=s)[0][0])
    st = [((1424,592),(1450,600),(1500,604),68,610,60),((1445,624),(1475,632),(1528,640),84,640,57),((1485,660),(1508,660),(1541,668),77,670,50),((1522,702),(1540,693),(1557,697),69,705,40),((1558,740),(1567,724),(1574,722),59,745,31),((1590,766),(1588,752),(1592,753),48,785,38),((1605,778),(1604,775),(1606,776),42,812,30)]; Q = []
    for f, c, k, w, y, w2 in st:
        s0 = S(f, .1)[1]; a = W(w, y, s0); b = W(w2, y, s0); F, C, K = S(f, a), S(c, b), S(k, 0); Q.append([(a, F[1], F[2]), (a*.99, F[1]*.6+C[1]*.4, F[2]*.6+C[2]*.4), (b+.003, C[1], C[2]), (b-.004, C[1]*.35+K[1]*.65, C[2]*.35+K[2]*.65), (b*.55, K[1], K[2]), (0, K[1]+.001, K[2])])
    Q = np.array(Q); D = np.stack([np.stack([halus(np.c_[Q[:, j]], 40)[:, k] for k in range(3)], 1) for j in range(6)], 1); R = [np.vstack([r, r[:-1][::-1]*[-1, 1, 1]]) for r in D]; loft('Lidah_Pelat', R, 'Plastik', tebal=.003, sudut=20)
    f = sisi(0, 1); b = bmesh.new(); P = [S(q, .06)[1:] for q in [(1418,594),(1436,580),(1452,575),(1532,575),(1530,601),(1515,606),(1498,624),(1470,622),(1445,612)]]; cor(b, f, bulat([tuple(p) for p in P], .004, 4), (), -.062, .062, .003, .003); new_obj('Drum_Reflektor', b, 'Plastik', sharp_angle=34)
    c = (1.469, .633); r = bmesh.new(); k = bmesh.new()
    for sg in (1, -1): a = B(sg, 0, 0)-B(0, 0, 0); p = B(sg*.058, *c); putar(k, p, a, [(0, .031), (.0125, .031), (.0145, .0298), (.0145, .0275), (.0120, .0272)], 48); putar(r, p, a, [(.006, .0270), (.0136, .0270), (.0150, .0255), (.0154, .0005)], 48)
    new_obj('Reflektor_Samping_Bingkai', k, 'Plastik', sharp_angle=34); new_obj('Reflektor_Samping', r, 'Reflektor_Jingga', sharp_angle=40)
    # tudung lampu pelat
    q = S((1524,576), 0); e = S((1549,576), 0); L = e[1]-q[1]; R = []
    for t in np.linspace(0, 1, 14): h = math.sqrt(max(0, 1-t**3.2)); R.append([(math.cos(g)*.0265*(.55+.45*h), q[1]-.004+t*(L+.004), q[2]-.003+math.sin(g)*.0095*max(h, .05)) for g in np.linspace(0, math.tau, 25)[:-1]])
    loft('Lampu_Pelat_Tudung', R, 'Satin_Hitam', tutup=True, ujung=(True, True), sudut=40); m = bmesh.new(); z = q[2]-.010; cor(m, sisi(0, 1), [(q[1]-.016, z), (q[1]+.012, z), (q[1]+.010, z-.030), (q[1]-.012, z-.036)], (), -.024, .024, .002, .002); new_obj('Lampu_Pelat_Rumah', m, 'Plastik', sharp_angle=34)
    m = bmesh.new(); cor(m, sisi(0, 1), [(q[1]+.0115, z-.006), (q[1]+.0145, z-.006), (q[1]+.0125, z-.024), (q[1]+.0095, z-.024)], (), -.018, .018, .001, .001); new_obj('Lampu_Pelat_Kaca', m, 'Kaca_Susu', sharp_angle=34)
    # braket pelat berlubang lonjong
    from .alat import lonjong
    A = S((1536,612), 0); Z = S((1536,650), 0); X = lambda u, v, n=0.: B(u, A[1]+(Z[1]-A[1])*v+n, A[2]+(Z[2]-A[2])*v); g = bmesh.new(); s0 = A[1]; u1, u0 = W(66, 640, s0), W(14, 640, s0); H = np.linalg.norm(Z-A); Y = lambda u, v, n=0.: X(u, .5-v/H, n)
    for sg in (1, -1): cor(g, lambda u, v, n=0., sg=sg: Y(sg*u, v, n), bulat([(u0*.8, .5*H*.95), (u1, .5*H*.9), (u1, -.5*H*.80), (u0*1.15, -.5*H*.9)], [.001, .010, .010, .001], 6), [lonjong(u1-.030, 0, .042, .0085, 0)], 0, .0030, .0008, .0008)
    cor(g, Y, bulat([(-.021, H*.55), (.021, H*.55), (.012, -H*.75), (-.012, -H*.75)], .003, 4), (), -.002, .0060, .001, .0015); new_obj('Braket_Pelat', g, 'Plastik', sharp_angle=34)
    p = S((1546,668), 0); g = bmesh.new(); baut(g, B(0, p[1]+.004, p[2]), B(0, 1, .35)-B(0, 0, 0), .0062, .004, 'hex'); new_obj('Baut_Braket', g, 'Baut_Hitam', sharp_angle=30)
    a, d = S((1572,724), 0), S((1589,752), 0); h = np.linalg.norm((d-a)[1:]); t = (d-a)/h; n = np.array([0, -t[2], t[1]]); n = n if n[1] > 0 else -n; o = (a+d)/2; X = lambda u, v, w=0.: B(u, *(o+t*-v+n*w)[1:]); w1, w2 = W(39, 780, o[1]), W(29, 780, o[1])
    g = bmesh.new(); cor(g, X, bulat([(-w1, h/2), (w1, h/2), (w1*.88, -h/2), (-w1*.88, -h/2)], .004, 5), (), -.010, .0065, .001, .003); new_obj('Reflektor_Merah_Rumah', g, 'Plastik', sharp_angle=34); g = bmesh.new(); cor(g, X, bulat([(-w2, h*.34), (w2, h*.34), (w2, -h*.34), (-w2, -h*.34)], .002, 4), (), .004, .0082, .0005, .001); new_obj('Reflektor_Belakang', g, 'Reflektor_Merah', sharp_angle=34)
def dalam():
    """Bak di bawah jok dan atap dalam di atas ban belakang."""
    P = halus(np.array([(0,.905,.350),(0,.950,.420),(0,1.03,.470),(0,1.115,.500),(0,1.165,.538),(0,1.21,.566),(0,1.26,.578),(0,1.32,.612),(0,1.42,.655)]), 44); R = []
    for _, s, z in P: w = np.interp(s, [.9, 1.1, 1.2, 1.3, 1.42], [.094, .094, .098, .108, .108]); t = max(z+.012, np.interp(s, [.9, 1.0, 1.2, 1.42], [.500, .580, .625, .668])); R.append([(w, s, t), (w, s, z+.010), (w*.9, s, z), (w*.45, s, z), (0, s, z), (-w*.45, s, z), (-w*.9, s, z), (-w, s, z+.010), (-w, s, t)])
    loft('Spakbor_Dalam', R, 'Plastik', tebal=.002, sudut=30)
    A = np.vstack([turun(FB, 23, [(1082,607.5),(1100,598),(1150,578),(1200,559),(1250,533),(1310,508),(1350,497),(1398,485)], 30)+[-.004, 0, -.004], [(.160,1.38,.802),(.140,1.42,.806),(.110,1.452,.812)]]); loft('Bak_Jok', [[(x*k, s, z-.012*(1-abs(k)**6)) for k in np.linspace(-1, 1, 11)] for x, s, z in A], 'Gelap', tebal=.002)

def tengah():
    """Panel gelap di antara panel samping dan buntut."""
    from .garis import jangkar
    tr = lambda a, b: tuple(np.abs(__import__('parts.panel', fromlist=['tri']).tri(f23=a, f19=b)))
    f = jangkar([(.2268,.8860,.5600), (.2180,.9622,.6096), (.2320,1.0600,.6360), (.2320,.9900,.5130), (.2300,1.1161,.6420), (.2180,1.1850,.6380)], 6e-3); print('sisa tengah', np.abs(f.sisa).round(1).tolist()); L = lambda uv, n=31: turun(f, 23, uv, n)
    t1 = L([(1105,641),(1120,629),(1140,618),(1160,608.5),(1180,602),(1210,598.5),(1240,598)]); t2 = L([(1240,598),(1270,598),(1297,599)], 11); bk = L([(1297,599),(1270,613),(1240,631),(1200,655),(1179,668)]); b2 = L([(1179,668),(1171,666)], 5); b1 = L([(1171,666),(1140,658),(1113,649.5),(1105,641)]); c = L([(1240,598),(1225,609),(1200,631),(1171,666)])
    panel('Panel_Tengah', [dict(sisi=[t1, c, b1, t1[:1]], n=(31, 17), gembung=.002), dict(sisi=[t2, bk, b2, c[::-1]], n=(9, 17), gembung=.0005)], 'Plastik', tajam=[c], r=.003)
    n = len(bk); q = halus(np.array([(.108,1.330,.632),(.104,1.250,.598),(.098,1.150,.550),(.094,1.050,.500),(.094,.960,.450)]), n); g = lambda a, b, m: a+(b-a)*np.linspace(0, 1, m)[:, None]; b_ = bk+[-.004, 0, .002]; panel('Sisi_Dalam', [dict(sisi=[b_, g(b_[-1], q[-1], 11), q[::-1], g(q[0], b_[0], 11)], n=(31, 11), gembung=.004)], 'Plastik', keluar=(.6, 0, -.8), r=.003)
def bangun(): jok(); behel(); tutup(); lidah(); dalam(); tengah()
