"""Buritan: lampu, sarang dan knalpot, lampu hujan, dek mesin, celah di belakang roda."""
from .kecil import *
from . import bodi
from .bentuk import *
from .kulit import kulit
from .alat import _geser
from .muka import _ccw
M = bodi.FAS['M']; X = ab(M); ke = lambda L: [tuple(p) for p in M.ke(np.atleast_2d(L))]
def lampu():
    q = _ccw(ke(np.vstack([tlU, tlL[::-1][1:-1]]))); pel('Lampu_Belakang_Rumah', X, q, 'Rumah_Lampu', -.004, .003, .001, cermin=True, uv=0, kisi_=.03); pel('Lampu_Belakang_Lensa', X, _geser(q, .004), 'Lensa_Merah', .010, .0125, .0015, cermin=True, uv=0, kisi_=.03); u = np.array(ke(tlU)); d = np.gradient(u, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; n = np.c_[-d[:, 1], d[:, 0]]; n *= np.sign(-n[:, 1:2]); u = u[3:-3]; n = n[3:-3]
    pel('Lampu_Belakang_LED', X, _ccw(np.vstack([u+n*.010, (u+n*.018)[::-1]])), 'LED_Merah', .003, .0065, .001, cermin=True, uv=0); pel('Lampu_Belakang_Strip', X, _ccw(np.vstack([u+n*.0225, (u+n*.0250)[::-1]])), 'LED_Redup', .003, .005, .0005, cermin=True, uv=0)
def fasia():
    q = _ccw(rapat(ke(bodi.msL[:-1]), .012)); sarang('Buritan_Sarang', lambda u, v, w=0.: X(u, v, w-.004), q, .0125, True, .06); pel('Buritan_Sarang_Tepi', X, q, 'Aluminium', -.004, .0022, .0008, [_geser(q, .007)], cermin=True, uv=0); corong('Buritan_Dalam', bodi.msL[:-1], (0, -.10, 0), 'Gelap', .95, h=.03)
    a = Vector(B(.253, 3.30, .574)); n = Vector((.03, -1, .10)).normalized(); bm = bmesh.new(); putar(bm, a, n, [(0, .049), (.110, .050), (.126, .0535), (.130, .0525), (.128, .0480), (.110, .0455), (.010, .0440)], 40, False); jd('Knalpot', bm, 'Titanium', True, uv=0); bm = bmesh.new(); putar(bm, a, n, [(.030, .0445), (.031, .0003)], 32); jd('Knalpot_Dalam', bm, 'Gelap', True, uv=0); Y = bidang((.253, 3.384, .578), (1, 0, 0), (0, 1, 0)); pel('Knalpot_Cincin', Y, lingkar(0, 0, .066, 40), 'Aluminium', -.002, .003, .001, [lingkar(0, 0, .055, 40)[::-1]], cermin=True, uv=0)
    c = M.ke(np.array([[0, 3.38, .598]]))[0]; Xh = lambda u, v, w=0.: X(c[0]+u, c[1]+v, w); pel('Lampu_Hujan', Xh, [(-.061, -.040), (.061, -.040), (.061, .040), (-.061, .040)], 'Hitam', -.002, .008, .002, sr=.008, uv=0); bm = bmesh.new()
    for i in (-.046, -.026, .026, .046):
        for j in (-.027, -.009, .009, .027): e = Xh(i, j, .0075); putar(bm, e, Xh(i, j, 1)-Xh(i, j, 0), [(0, .0070), (.002, .0062), (.0028, .0003)], 12)
    jd('Lampu_Hujan_LED', bm, 'LED_Merah', uv=0); gambar('Emblem_Belakang', lambda u, v, w=0.: X(c[0]-u, c[1]+.092+v, w), .046, .066, 'T_emblem', 2, 2, .0022)
    z = lambda x: .7535-.014*(x/.49)**2+.020*math.exp(-(x/.034)**2); L = np.linspace(-.488, .488, 61); G_ = [[(lambda p: tuple(p))(M.X(M.ke(np.array([[abs(x), 3.38, zz]])))[0]*[math.copysign(1, x), 1, 1]+[0, w, 0]) for zz, w in ((z(x)-.016, .000), (z(x)-.014, .011), (z(x)-.002, .015), (z(x)+.003, .012), (z(x)+.006, .000))] for x in L]; muka_kisi('Buritan_Bilah', G_, 'Karbon', .002, sudut=60)
    a = B(0, 3.392, .764); n = Vector((0, -1, 0)); bm = bmesh.new(); putar(bm, a, n, [(0, .0215), (.012, .0215), (.0145, .019), (.012, .015)], 28); jd('Kamera_Mundur', bm, 'Hitam', uv=0); bm = bmesh.new(); putar(bm, a, n, [(.004, .0145), (.012, .013), (.016, .008), (.017, .0003)], 20); jd('Kamera_Mundur_Lensa', bm, 'Hitam_Kilap', uv=0)
    bauts('Buritan_Baut', [(tuple(M.X(M.ke(np.array([p])))[0]+[0, .001, 0]), (0, 1, 0)) for p in ((.145, 3.38, .50), (.36, 3.38, .682), (.60, 3.35, .680), (.795, 3.27, .672))], r=.006)
    pipa('Tali_Derek_Belakang', [[(-.285, 3.36, .505), (-.285, 3.425, .500), (-.265, 3.438, .498), (-.215, 3.438, .498), (-.195, 3.425, .500), (-.195, 3.36, .505)]], .0065, 'Merah', False, 8, uv=0)
    A = np.vstack([lip1, lip2[1:]]); A = np.r_[A, [TS]]; F = bodi.FAS['k'][0]; b = np.stack([np.interp(np.linspace(0, 1, len(A)), np.linspace(0, 1, len(F)), F[:, k]) for k in range(3)], 1); muka_kisi('Ekor_Bawah', [[tuple(p+[0, -.002, -.010]), tuple((p+q)/2+[0, 0, -.008]), tuple(q+[0, -.004, -.002])] for p, q in zip(A, b)], 'Karbon', .002, True)
    K = np.vstack([tfB, tfS[1:]]); muka_kisi('Fasia_Tepi', [[tuple(p), tuple(p+[0, -.034, 0])] for p in K], 'Cat_Bodi', .002, True, uv=0)
def bumper():
    N = bodi.BBL['M']; Y = di(N, (0, 3.410, .372), (1, 0, 0)); pel('Papan_Bumper', Y, [tuple(p) for p in rapat(bulat([(-.232, -.034), (.232, -.034), (.262, .036), (-.262, .036)], .010, 4), .03)], 'Hitam', -.002, .0025, .001, uv=0, kisi_=.04); gambar('Papan_Bumper_Tulisan', Y, .30, .0446, 'T_f296_terang', 8, 2, .0032); bauts('Papan_Bumper_Baut', [((.232, 3.408, .395), (0, 1, 0)), ((.214, 3.414, .352), (0, 1, 0))], r=.007)
    t = np.linspace(0, 1, 24); r = lambda L: np.stack([np.interp(t, np.linspace(0, 1, len(L)), L[:, k]) for k in range(3)], 1); a, b = r(vbi), r(vb); d = np.array([-.01, -.09, 0]); muka_kisi('Celah_Roda', [[tuple(p+[0, -.012, 0]), tuple(p+d), tuple(q+d), tuple(q+[-.008, -.012, 0])] for p, q in zip(a, b)], 'Gelap', .002, True, uv=0)
def dek():
    """Dek mesin karbon: bak cekung di bawah tepi atap, rata dengan bodi di belakang, punuk di tengah dan bilah angin."""
    from .kulit import Halus
    K = np.vstack([bk1, bk2[1:], bk3[1:]]); g = lambda p: p-np.array([0, 0, np.interp(p[1], (1.94, 2.25, 2.55, 2.72, 3.13), (.165, .105, .035, .006, .003))]); T_ = np.array([g(p) for p in K]); I = np.array([(0, 2.92, .812), (.30, 2.90, .812), (.33, 2.757, .836), (.12, 2.757, .846), (0, 2.60, .865), (.20, 2.55, .868), (.27, 2.50, .852), (.40, 2.50, .842), (0, 2.38, .878), (.22, 2.30, .872), (.32, 2.30, .846), (.46, 2.30, .838), (.20, 2.05, .875), (.40, 2.05, .842), (0, 2.05, .880)]); Mh = Halus((0, 0, 1), np.vstack([T_, I]), halus=3e-4, atas=(0, -1, 0), genap=True, h=.07); z = lambda x, s: float(Mh.X(Mh.ke(np.array([[abs(x), s, 0]])))[0][2])
    W = np.array([p for p in K]); br = lambda s: float(np.interp(s, *(lambda q: (q[:, 1], q[:, 0]))(np.vstack([[.48, 1.78, 0], RA[None], bk2[1:], bk3[1:]])))); S = np.r_[np.linspace(1.78, 3.05, 40), np.linspace(3.06, 3.129, 10)]; muka_kisi('Dek_Mesin', [[(u*br(s), s, z(u*br(s), s)) for u in np.linspace(-1, 1, 29)] for s in S], 'Karbon', .003, sudut=60); dl = [p for p in K if p[1] < 2.80]; muka_kisi('Dek_Mesin_Dinding', [[tuple(p+[0, 0, -.010]), tuple((p+[p[0]*.985-p[0], 0, g(p)[2]-p[2]])*.5+p*.5+[-.010, 0, 0]), (p[0]*.985, p[1], z(p[0]*.985, p[1])-.003)] for p in dl], 'Karbon_Doff', .002, True)
    muka_kisi('Dek_Mesin_Sekat', [[(x*t, 1.785, zz) for x in np.linspace(-.54, .54, 9)] for zz, t in ((.80, 1.), (.95, .98), (1.005, .90), (1.040, .62))], 'Hitam', .003, uv=0); bm = bmesh.new()
    for s in np.linspace(2.335, 2.515, 6): kisi(bm, [[(x, s+d, z(x, s)+w) for d, w in ((-.004, .001), (.012, .012), (.017, .011), (.003, 0))] for x in np.linspace(.405, .405+(br(s)-.018-.405), 4)], True, True)
    jd('Dek_Mesin_Bilah', bm, 'Hitam', True, uv=0); muka_kisi('Dek_Mesin_Lubang', [[(x, s, z(x, s)+.0015) for x in np.linspace(.398, br(s)-.014, 5)] for s in np.linspace(2.322, 2.538, 9)], 'Gelap', .001, True, uv=0)
    H = [[(x*(.150+.045*t), s, z(x*.18, s)+.006+h*(1-abs(x)**4)) for x in np.linspace(-1, 1, 15)] for t, s, h in ((1, 2.12, .010), (.8, 2.22, .034), (.5, 2.32, .044), (.2, 2.40, .040), (0, 2.445, .030))]; muka_kisi('Dek_Mesin_Punuk', H, 'Karbon', .003, sudut=60); muka_kisi('Dek_Mesin_Punuk_Mulut', [[tuple(np.array(p)+[0, -.006, -.002]) for p in H[-1]], [(p[0], 2.435, z(p[0], 2.435)) for p in H[-1]]], 'Gelap', .001, uv=0)
    for sx in (1, -1):
        for i, t in enumerate(((.30, 1.96), (.03, 2.115))): pass
    pipa('Dek_Mesin_Lipatan', [[(.30, 1.93, z(.30, 1.93)+.004), (.16, 2.02, z(.16, 2.02)+.008), (.02, 2.12, z(.02, 2.12)+.012)]], .008, 'Karbon', True, 8)
    from .muka import kunci; Y = lambda u, v, w=0.: B(.330+u, 2.757-v, z(.330+u, 2.757-v)+w); kancing('Kancing_Dek', Y, .086, .040); kancing('Kancing_Ekor', di(bodi.QUA['M'], (.665, 3.215, .789), (1, 0, 0)), .046, .020, True, 2)
    bauts('Dek_Mesin_Baut', [((p[0]-.016, p[1], z(p[0]-.016, p[1])+.001), (0, 0, 1)) for p in bk3[8:52:9]], r=.004)
BAGIAN = dict(lampu_belakang=lampu, buritan=fasia, papan_bumper=bumper, dek=dek)
