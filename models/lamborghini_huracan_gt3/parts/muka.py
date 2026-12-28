"""Muka: mulut udara, tiang, gril samping, lampu, lubang kap, kisi spatbor, emblem, panel hidung."""
from .kecil import *
from . import bodi
from .bentuk import *
from .kulit import kulit
from .alat import _geser
WF = 2560/1500
def _atas(L): L = [tuple(p) for p in L]; return L if luas(L) > 0 else L[::-1]
def _ring(nama, M, P, w, mat, t=.0012, sr=.01, **k): L = rapat(bulat(_atas(M.ke(np.asarray(P, float))), sr, 4), .012); pel(nama, ab(M), L, mat, -.002, t, 0, [rapat(_geser(L, w), .012)], uv=0, **k)
ST = lewat(nC+[.004, .004, -.002], (.326, -1.045, .26), (.340, -1.010, .165), (.345, -.992, .088), n=24)
def mulut():
    q = [(-.330, .325), (-.342, .085), (.342, .085), (.330, .325)]; sarang('Mulut_Sarang', bidang((0, -.955, 0), (1, 0, 0), (0, -1, 0)), q, .0095, cermin=False, alas=.05); G = [[tuple(p+[0, d, -.004-.10*d]) for d in (0, .05, .12)] for p in nsB]; muka_kisi('Mulut_Langit', G, 'Karbon_Doff', .003, True)
    G = [[tuple(p+[-.004, .002, 0]), tuple(p+[.002, -.004, 0]), tuple(p+[.012, .002, 0]), tuple(p+[.018, .060, 0]), tuple(p+[.006, .125, 0])] for p in ST]; muka_kisi('Tiang_Hidung', G, 'Karbon', .003, True)
    a, b, c = P(.374, -1.004, .272), P(.622, -.852, .160), P(.366, -.978, .160); bw = P(.345, -.992, .088); F = muka([stB, lewat(bL, (.60, -.880, .092), (.45, -.955, .088), bw, n=20), lurus(bw, nC, 14)], (.45, -.9, 0)); M = F['M']; H = bodi.tutup(M, [a, b, c], .010); F['lubang'] = [H]; kulit('Gril_Samping_Panel', [F], 'Karbon', h=.022, r=.0014, celah=.001, sisip=.006)
    C = gelung(*H); corong('Gril_Samping_Saluran', C, (-.02, .055, 0), 'Karbon', .94, h=.012); q = np.array([(p[0], p[2]) for p in C]); m = q.mean(0); q = m+(q-m)*.99; s0 = lambda x: float(np.interp(x, (.36, .63), (-.978, -.840))); sarang('Gril_Samping_Sarang', lambda u, v, w=0.: B(u, s0(u)+.022-w, v), [tuple(p) for p in rapat(q, .02)], .0125)
def _pusat(M, foto, uv): return tembus(M, foto, np.atleast_2d(np.array(uv, float))*WF)
def hidung():
    M = bodi.NOS['M']; _ring('Panel_Hidung', M, _pusat(M, 'B1', [(395, 652), (643, 703), (600, 786), (366, 738)])*[1, 1, 1] if False else [(.215, -.985, .41), (.170, -1.052, .345), (-.170, -1.052, .345), (-.215, -.985, .41)], .0022, 'Hitam', .0006, .02)
    bauts('Panel_Hidung_Baut', [(M.X(M.ke(np.array([p])))[0]*[1, 1, 1], nrm(M, M.ke(np.array([p]))[0])) for p in ((.198, -.995, .40), (.163, -1.043, .353), (.05, -1.045, .353), (.09, -.990, .405))], r=.0036, h=.0012)
    X = di(M, (0, -.941, .441), (1, 0, 0)); T = [(-.030, .036), (0, .041), (.030, .036), (.031, .004), (.020, -.026), (0, -.041), (-.020, -.026), (-.031, .004)]; pel('Emblem_Dasar', X, bulat(T, .008, 4), 'Emas', -.003, .0024, .001, uv=0, kisi_=.012); gambar('Emblem', X, .058, .078, 'T_emblem', 6, 8, t=.0030)
    for n, p, a in (('Kancing_Kecil_Hidung', (.388, -.880, .467), (1, .4, 0)),): pel(n, di(M, p, a), bulat([(-.016, 0), (0, .009), (.016, 0), (0, -.009)], .005, 4), 'Baja', -.001, .0022, .0006, cermin=True, uv=0); bauts(n+'_Baut', [(M.X(M.ke(np.array([p])))[0], nrm(M, M.ke(np.array([p]))[0]))], r=.0050, h=.0022)
    X = di(M, (.215, -.975, .420), (1, 0, 0)); Y = lambda u, v, w=0.: (lambda p: Vector((-p.x, p.y, p.z)))(X(u, v, w)); pel('Tali_Derek_Lubang', Y, bulat([(-.028, -.010), (.028, -.010), (.028, .010), (-.028, .010)], .006, 4), 'Gelap', -.002, .0012, 0, uv=0); G = [[(-(.215+u), s, z) for u in (-.021, 0, .021)] for s, z in ((-.970, .424), (-.990, .432), (-1.012, .420), (-1.040, .388), (-1.062, .352))]; muka_kisi('Tali_Derek', G, 'Merah', .004, uv=0)
def lampu():
    C = gelung(hlU, R(hlL), lurus(lB, lA, 8)); F = muka([hlU, R(hlL), lurus(lB, lA, 8)], (.55, -.72, .42), halus=1e-5); kulit('Lampu_Lensa', [F], 'Lensa', h=.022, r=.0012, celah=.0022, sisip=.006); corong('Lampu_Rumah', C, (-.055, .080, -.014), 'Rumah_Lampu', .88, 'Rumah_Lampu', h=.012); M = F['M']; ft = lambda p: tembus(M, 'B1', np.atleast_2d(np.array(p, float))/1.25+[1300, 900]); dl = np.array([-.42, .80, -.30])          # pola lampu dibaca di foto B1, lalu dimasukkan ke dalam rumah lampu
    def pita(n, L, w, t, m):
        L = halusi(np.array(L, float), 14); d = np.gradient(L, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; k = np.c_[-d[:, 1], d[:, 0]]*w; A, B_ = ft(L+k)+dl*t, ft(L-k)+dl*t; muka_kisi(n, [[tuple(a), tuple((a+b)/2-dl*.0035), tuple(b)] for a, b in zip(A, B_)], m, .003, True, uv=0)
    gz = lambda *L: [(x/2.4+200, y/2.4+12.5) for x, y in L]                    # titik dibaca pada pembesaran 3x foto B1: dua lampu, masing-masing sepasang batang yang bertemu di bawah (huruf Y)
    for n, L in (('A0', gz((300, 540), (322, 640), (348, 730))), ('A1', gz((468, 728), (560, 632), (650, 535), (712, 440), (752, 350))), ('B0', gz((785, 405), (800, 500), (822, 580), (775, 655), (700, 738))), ('B1', gz((862, 684), (1000, 530), (1130, 372), (1215, 240), (1280, 130)))): pita('Lampu_DRL_'+n, L, 5.5, .018, 'LED'); pita('Lampu_DRL_Bingkai_'+n, L, 11, .022, 'LED_Redup')
    for i, p in enumerate(gz((490, 495), (1015, 285))):
        a = ft(p)[0]+dl*.046; n = B(*(a-dl*.02))-B(*a); a = B(*a)
        for nm, pr, m in (('Cincin', [(0, .027), (.022, .026), (.024, .023), (.012, .019)], 'Hitam_Kilap'), ('Cermin', [(.004, .022), (.011, .0205), (.012, .0185)], 'Reflektor'), ('Proyektor', [(.009, .0185), (.016, .0165), (.021, .0105), (.0225, .0004)], 'LED_Redup')): bm = bmesh.new(); putar(bm, a, n, pr, 24, nm != 'Cincin'); jd(f'Lampu_{nm}_{i}', bm, m, True, uv=0)
def panel_bumper():
    M = bodi.BWH['M']; P = tembus(M, 'B1', np.array([(196, 622), (225, 604), (610, 545), (655, 556), (757, 636), (748, 660), (580, 706), (490, 712), (210, 646)])/1.25+[1300, 900]); _ring('Panel_Bumper', M, P, .0022, 'Gelap', .0006, .006, cermin=True); Q = tembus(M, 'B1', np.array([(246, 604), (425, 584), (582, 556), (697, 594), (755, 640), (714, 660), (612, 688), (498, 705), (345, 668)])/1.25+[1300, 900]); bauts('Panel_Bumper_Baut', [(M.X(M.ke(q[None]))[0], nrm(M, M.ke(q[None])[0])) for q in Q], 'Hitam', r=.0036, h=.0010)
def lubang_kap():
    M = bodi.KAP['M']; C = rapat3(gelung(*bodi.lbK), .02); k = bodi.LK; s0, s1 = C[:, 1].min(), C[:, 1].max(); dl = lambda s: .010+.085*np.clip((s1-s)/(s1-s0), 0, 1)**.85; D = C.copy(); c0 = C.mean(0); D = C+(c0-C)*.03; D[:, 2] = [float(M.X(M.ke(p[None]))[0][2])-dl(p[1]) for p in D]; bm = bmesh.new(); kisi(bm, [C, C*.5+D*.5, D], True); bm.normal_update()
    if sum(f.normal.dot(B(*c0)-f.calc_center_median()) for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    jd('Lubang_Kap_Dinding', bm, 'Karbon', True, pas=False); q = _atas(np.asarray(D)[:, :2]); f = lambda x, s: float(M.X(M.ke(np.array([[x, s, .65]])))[0][2]); pel('Lubang_Kap_Dasar', lambda u, v, w=0.: B(u, v, f(u, v)-dl(v)+w), q, 'Karbon_Doff', -.003, 0, 0, cermin=True, kisi_=.035)
    # tiga bilah melengkung dari dasar ke bibir belakang, condong keluar
    L = np.asarray(D)[:, :2]
    def tepi_s(x): y = [a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0]) for a, b in zip(L, np.roll(L, -1, 0)) if (a[0]-x)*(b[0]-x) < 0]; return (min(y), max(y)) if len(y) > 1 else None
    x0, x1 = L[:, 0].min(), L[:, 0].max()
    for i, t in enumerate((.24, .47, .70)):
        xa, xb = x0+(x1-x0)*t, x0+(x1-x0)*(t+.10); e, g = tepi_s(xa), tepi_s(xb); G = []
        for u in np.linspace(0, 1, 14): x = xa+(xb-xa)*u; s = e[0]+.022+(g[1]-.012-e[0]-.022)*u; h = dl(s)*(.10+.74*math.sin(math.pi*min(1, u*1.15+.05))**.8); z = f(x, s)-dl(s); G.append([(x-.004, s, z), (x+.010, s, z+h*.6), (x+.030, s, z+h), (x+.034, s, z+h-.003), (x+.018, s, z+h*.45), (x+.010, s, z)])
        lof(f'Lubang_Kap_Bilah_{i}', G, 'Karbon', True, sudut=60)
    X = di(M, (.375, -.779, .524), (.62, .78, .25)); kancing('Kancing_Kap', X, .112, .056)
    C = gelung(*bodi.lbS); corong('Celah_Kap', C, (0, .012, -.030), 'Karbon', .96, 'Gelap', h=.010); a, b, c = bodi.SL; G = [[tuple(c+(a-c)*t+((b-a)*t)*v-np.array([0, 0, .0015+.024*t**1.4])) for v in np.linspace(.03, .97, 5)] for t in np.linspace(.06, .96, 10)]; muka_kisi('Celah_Kap_Lantai', G, 'Cat_Hijau', .001, True, uv=0)
def spatbor():
    M = bodi.SPA['M']; rI, rO, fO, fI = bodi.LV; f = lambda u, t, w: (lambda q: tuple(M.X(q[None])[0]+nrm(M, q)*w))(M.ke(((fI*(1-u)+fO*u)*(1-t)+(rI*(1-u)+rO*u)*t)[None])[0]); muka_kisi('Kisi_Spatbor_Alas', [[f(u, t, -.030) for u in np.linspace(0, 1, 6)] for t in np.linspace(0, 1, 16)], 'Gelap', .001, True, uv=0); C = gelung(*bodi.lbV); corong('Kisi_Spatbor_Dinding', C, (0, 0, -.032), 'Karbon', .99, 'Gelap', h=.02); bm = bmesh.new()
    for t in np.linspace(.035, .845, 7): kisi(bm, [[f(u, t+d, w) for d, w in ((-.010, -.020), (.030, -.006), (.075, .0045), (.120, .0075), (.124, .0055), (.080, .0020), (.034, -.009))] for u in np.linspace(.02, .98, 8)], True, True)
    jd('Kisi_Spatbor', bm, 'Karbon', True); G = [f(u, t, .0008) for u, t in ((0, 0), (1, 0), (1, 1), (0, 1))]; _ring('Kisi_Spatbor_Bingkai', M, bodi.LV, .010, 'Karbon_Doff', .0022, .012, cermin=True); bauts('Kisi_Spatbor_Baut', [(f(u, t, .0022), (0, -.2, 1)) for t in (.03, .5, .97) for u in (.03, .97)], r=.0035, h=.0012)
    p = (.905, -.245, .688); pel('Kancing_Kecil_Spatbor', di(M, p, (0, 1, 0)), bulat([(-.016, 0), (0, .009), (.016, 0), (0, -.009)], .005, 4), 'Baja', -.001, .0022, .0006, cermin=True, uv=0)
BAGIAN = dict(mulut=mulut, hidung=hidung, lampu_depan=lampu, panel_bumper=panel_bumper, lubang_kap=lubang_kap, kisi_spatbor=spatbor)
