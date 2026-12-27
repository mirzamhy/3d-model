"""Mesin Blue Core NMAX Turbo: saringan udara, CVT (YECVT), gir, sok ganda bertabung, lengan ayun, knalpot, radiator samping, standar, pijakan, dinding ruang roda.
K = piksel f23 pada bidang samping kiri, N = piksel f5 pada bidang samping kanan."""
import math
import bmesh, numpy as np
from mathutils import Vector
from .common import B, new_obj, add_tube, add_cyl, add_box, ellipse_2d, rounded_rect_2d, catmull, R_R, WB
from .alat import pelat, bulat, lingkar, baut, putar, rangka3, pegas, klem, karet, _luas
from .bantu import sisi, cor, cekung, teks3d
from .garis import _sinar
from .tambal import loft, halus
KI, KN = Vector((-1, 0, 0)), Vector((1, 0, 0)); f, r = sisi(0, -1), sisi(0, 1)
def _px(k, P, x):
    p, d = _sinar(k, np.atleast_2d(np.array(P, float))); q = p+d*((x-p[0])/d[:, 0])[:, None]; return [(float(a[1]), float(a[2])) for a in q]
K = lambda P, x: _px(23, P, -x); N = lambda P, x: _px(5, P, x)
def arah(P): P = [tuple(q) for q in P]; return P if _luas(P) > 0 else P[::-1]
def lubang_baut(hi, bt, s, z, x, R=.0085, sg=-1, jn='L'):
    F = f if sg < 0 else r; d = KI if sg < 0 else KN; putar(hi, F(s, z, x-.010), d, [(0, R+.0030), (.0102, R+.0026), (.0108, R+.0014), (.0106, R), (.0040, R-.0004), (.0036, .0002)], 32); baut(bt, F(s, z, x-.0058), d, R*.66, .0042, jn, ring=False)
def cvt():
    hi, mt, bt = bmesh.new(), bmesh.new(), bmesh.new(); C = (1.2491, .2870)
    P = K([(1097,825),(1110,803),(1128,787),(1290,784),(1312,772),(1337,768),(1362,773),(1384,792),(1408,800),(1420,820),(1405,846),(1386,852),(1365,863),(1337,868),(1310,864),(1288,860),(1250,869),(1200,869),(1160,879),(1112,877)], .205); P = arah(bulat(P, [.014,.010,.012,.02,.02,.03,.02,.02,.012,.014,.014,.02,.02,.03,.02,.02,.012,.012,.012,.012], 5)); cor(hi, f, P, (), .0900, .1980, .003, .0040); cekung(hi, lambda a, c, n=0.: f(a, c, .1965+n), P, .0230, .0200, 8)
    # dua bidang muka segi enam dengan alur di antaranya
    for q, t, e in (([(1113,806),(1131,791),(1226,789),(1211,818),(1221,845),(1134,846),(1116,826)], .2140, .0440), ([(1234,789),(1300,790),(1296,843),(1234,844),(1218,818)], .2140, .0410)):
        Q = arah(bulat(K(q, .2550), .0050, 5)); cekung(mt, lambda a, c, n=0.: f(a, c, t+n), Q, e, .0120, 9)
    Q = arah(bulat(K([(1112,852),(1140,853),(1205,857),(1290,850),(1286,859),(1250,866),(1200,866),(1160,876),(1115,872)], .2300), .0040, 4)); cekung(mt, lambda a, c, n=0.: f(a, c, .2120+n), Q, .0230, .0080, 6)
    for i, y in enumerate((768.5, 773, 777.5, 782)): q = K([(1186-i*7, y-.6), (1312-i*3, y+3.4-i*.6)], .2400); add_tube(hi, [f(*q[0], .2320), f(*q[1], .2320)], rounded_rect_2d(.0180, .0036, .0012, 3), up_hint=Vector((0, 0, 1))); add_tube(hi, [f(*q[0], .2140), f(*q[1], .2140)], rounded_rect_2d(.0240, .0030, .0010, 2), up_hint=Vector((0, 0, 1)))
    q = arah(bulat(K([(1160,762),(1300,766),(1318,784),(1140,788)], .2100), .004, 4)); cor(hi, f, q, (), .1200, .2180, .002, .002)
    putar(hi, f(*C, .2000), KI, [(0, .0790), (.0220, .0775), (.0360, .0745), (.0440, .0710), (.0470, .0680), (.0480, .0640)], 96, False); putar(mt, f(*C, .2440), KI, [(0, .0650), (.0030, .0640), (.0036, .0600), (.0060, .0590), (.0125, .0580), (.0145, .0560), (.0152, .0520), (.0156, .0002)], 96)
    Q = arah(bulat(K([(1376,800),(1402,803),(1415,818),(1404,840),(1378,846)], .2140), .006, 4)); cekung(mt, lambda a, c, n=0.: f(a, c, .1900+n), Q, .0220, .0140, 7)
    teks3d('CVT_Yamaha', 'YAMAHA', lambda u, v, n=0.: f(C[0]-.012+u, C[1]+.0225+v, .2590+n), .0400, 'Alu_CVT', .0007, 'C:/Windows/Fonts/ariblk.ttf')
    add_tube(hi, [f(C[0]-.0505, C[1]+.0125, .2592), f(C[0]+.0505, C[1]+.0125, .2592)], ellipse_2d(.0006, .0006, 8)); add_tube(hi, [f(C[0]+.0520*math.cos(a), C[1]+.0520*math.sin(a), .2590) for a in np.linspace(0, math.tau, 73)], ellipse_2d(.0006, .0006, 8))
    for s, z, x in ((1.0448, .3249, .2580), (1.0431, .2612, .2580), (1.3407, .2846, .2118), (1.1706, .2857, .2560)): lubang_baut(hi, bt, s, z, x)
    s, z = K([(1142,861)], .2300)[0]; lubang_baut(hi, bt, s, z, .2350, .0068); s, z = K([(1376,858)], .2050)[0]; baut(bt, f(s, z, .1980), KI, .0056, .0040, 'hex')
    for n, m, t, a in (('CVT', hi, 'Satin_Hitam', 34), ('CVT_Muka', mt, 'Cor_Hitam', 34), ('CVT_Baut', bt, 'Baut_Hitam', 30)): new_obj(n, m, t, sharp_angle=a)
def saringan():
    hi, bt, mk = bmesh.new(), bmesh.new(), bmesh.new(); U = arah(bulat(K([(1166,760),(1186,732),(1226,691),(1272,674),(1319,667),(1368,668),(1412,683),(1446,712),(1476,746),(1452,770),(1430,772),(1412,757),(1240,762)], .1950), [.006,.02,.03,.03,.04,.04,.04,.04,.006,.01,.01,.012,.01], 5))
    cor(hi, f, U, (), .0980, .1900, .004, .0020); cor(hi, f, arah(bulat(K([(1262,672),(1319,663),(1370,664),(1416,680),(1450,709),(1480,746),(1470,751),(1444,718),(1410,691),(1366,676),(1319,675),(1268,684)], .1950), .003, 3)), (), .1780, .1860, .001, .001)
    M = arah(bulat(K([(1180,756),(1214,716),(1240,703),(1300,697),(1352,696),(1398,701),(1438,727),(1464,747),(1440,751),(1250,753)], .2380), [.004,.012,.012,.03,.03,.02,.02,.005,.006,.01], 5)); cekung(mk, lambda a, c, n=0.: f(a, c, .1880+n), M, .0480, .0300, 11)
    W = arah(bulat(K([(1186,753),(1217,718),(1246,708),(1297,704),(1246,750)], .2550), .0040, 4)); cekung(mk, lambda a, c, n=0.: f(a, c, .2320+n), W, .0065, .0080, 5)
    for p in ((1319,670),(1411,688),(1228,694),(1471,746)): s, z = K([p], .1920)[0]; putar(hi, f(s, z, .1700), KI, [(0, .0095), (.0225, .0090), (.0235, .0078)], 28); baut(bt, f(s, z, .1932), KI, .0052, .0040, 'L')
    q = arah(bulat(K([(1245,756),(1320,752),(1440,756),(1432,778),(1400,786),(1370,768),(1270,770)], .1700), .008, 4)); cor(hi, f, q, (), .1000, .1600, .003, .003)          # saluran isap di bawah saringan
    a, b = f(1.0350, .4050, .1200), f(.9450, .4300, .0600); karet(hi, a, b, .0340, 7, 32); X = lambda u, v, n=0.: f(1.0730+u*.91+v*.30, .4180+v*.92-u*.02, .2392+n)
    for n, m, t, g in (('Saringan', hi, 'Plastik', 34), ('Saringan_Muka', mk, 'Plastik_Kulit', 40), ('Saringan_Baut', bt, 'Baut_Hitam', 30)): new_obj(n, m, t, sharp_angle=g)
def gir():
    al, hi, bt, ka = (bmesh.new() for _ in range(4)); C = (WB, R_R); pg, kb, tb, tp = (bmesh.new() for _ in range(4))
    # rumah gir perak, leher ke CVT, rusuk, baut keliling
    putar(al, f(*C, .0600), KI, [(0, .0820), (.0220, .0820), (.0240, .0800), (.0250, .0760), (.0330, .0720), (.0410, .0640), (.0460, .0520), (.0480, .0300), (.0480, .0002)], 88); cor(al, f, arah(bulat([(1.330,.345),(1.290,.352),(1.225,.330),(1.215,.240),(1.260,.196),(1.330,.176)], .020, 5)), (), .0600, .1250, .003, .006); cor(hi, f, arah(bulat([(1.200,.345),(1.292,.335),(1.318,.300),(1.318,.255),(1.290,.225),(1.200,.220)], .016, 5)), (), .1150, .1960, .003, .004)
    for k in range(9):
        g = math.radians(-118+k*37); s, z = C[0]+math.cos(g)*.0820, C[1]+math.sin(g)*.0820; putar(al, f(s, z, .0600), KI, [(0, .0095), (.0260, .0088), (.0272, .0078)], 24); baut(bt, f(s, z, .0870), KI, .0058, .0050, 'hex')
    for k in range(6): g = math.radians(20+k*60); add_tube(al, [f(C[0]+math.cos(g)*.030, C[1]+math.sin(g)*.030, .1050), f(C[0]+math.cos(g)*.0700, C[1]+math.sin(g)*.0700, .0900)], ellipse_2d(.0036, .0050, 10))
    putar(al, f(C[0]+.012, C[1]+.004, .1060), KI, [(0, .0200), (.0080, .0190), (.0095, .0160), (.0095, .0002)], 40)
    # poros roda belakang, dari rumah gir menembus naf ke lengan ayun kanan
    putar(bt, f(*C, .0700), Vector((1, 0, 0)), [(0, .0085), (.1700, .0085)], 24)
    # lengan ayun kanan dengan cincin as
    A_ = arah(bulat([(1.010,.300),(1.120,.292),(1.250,.296),(1.312,.312),(1.372,.292),(1.388,.255),(1.366,.222),(1.318,.212),(1.240,.224),(1.120,.226),(1.010,.232)], .016, 5)); cor(hi, r, A_, (), .0940, .1140, .004, .004); putar(hi, r(*C, .0900), KN, [(0, .0390), (.0280, .0390), (.0300, .0370), (.0300, .0240)], 48); putar(bt, r(*C, .1150), KN, [(0, .0190), (.0040, .0190), (.0044, .0170)], 36); baut(bt, r(*C, .1190), KN, .0125, .0090, 'hex'); cor(hi, r, arah(bulat([(1.352,.296),(1.386,.262),(1.446,.262),(1.452,.300),(1.436,.336),(1.400,.330)], .008, 4)), (), .0900, .0980, .002, .002)
    putar(bt, r(1.2711, .2338, .1080), KN, [(0, .0120), (.0070, .0120), (.0075, .0110)], 28); baut(bt, r(1.2711, .2338, .1150), KN, .0085, .0060, 'hex')
    for sx in (-1, 1):
        F = sisi(0, sx); a, b = F(1.3245, .3720, .1195), F(1.3055, .6350, .1318); d = (b-a).normalized(); L = (b-a).length; p = lambda t: a+(b-a)*t; dx = Vector((sx, 0, 0))
        cor(al if sx < 0 else hi, F, arah(bulat([(1.300,.300),(1.348,.300),(1.340,.384),(1.3245,.392),(1.309,.384)], .008, 4)), (), .0975, .1060, .002, .002); cor(al if sx < 0 else hi, F, arah(bulat([(1.306,.318),(1.342,.318),(1.340,.384),(1.3245,.392),(1.309,.384)], .008, 4)), (), .1330, .1400, .002, .002); add_box(al if sx < 0 else hi, F(1.324, .322, .1190), (.040, .034, .020), (0, 0, 0), bev=.003)
        putar(ka, a-dx*.0125, dx, [(0, .0135), (.0250, .0135)], 28); putar(bt, a-dx*.0230, dx, [(0, .0058), (.0500, .0058)], 20); baut(bt, a+dx*.0205, dx, .0085, .0062, 'hex'); putar(hi, p(.03), d, [(0, .0100), (.0060, .0145), (.0180, .0160), (.0220, .0270), (.0265, .0275), (.0285, .0262), (.0285, .0150)], 40); putar(kb, p(.12), d, [(0, .0088), (L*.62, .0088)], 24)
        pegas(pg, p(.140), p(.775), .0258, .0046, 9.2); putar(hi, p(.765), d, [(0, .0180), (0, .0290), (.0060, .0295), (.0080, .0282), (.0300, .0282), (.0310, .0268), (.0325, .0268), (.0335, .0282), (.0560, .0278), (.0580, .0262), (.0580, .0130)], 48)
        for k in range(12): g = k*math.tau/12; u = d.cross(dx).normalized(); q = u*math.cos(g)+dx*math.sin(g); add_tube(hi, [p(.80)+q*.0282, p(.95)+q*.0276], rounded_rect_2d(.0040, .0022, .0006, 2))
        putar(ka, p(1.)-dx*.0130, dx, [(0, .0130), (.0260, .0130)], 28); baut(bt, p(1.)+dx*.0130, dx, .0085, .0062, 'hex'); putar(hi, p(1.)-dx*.075, dx, [(0, .0070), (.0880, .0070)], 20)
        # tabung gas perunggu bertutup perak di belakang per
        e = F(1.3055+.0520, .6000, .1318); g0 = e-d*.0980; putar(tb, g0, d, [(0, .0120), (.0020, .0165), (.0050, .0178), (.0880, .0178), (.0900, .0170)], 44); putar(tp, e-d*.0085, d, [(0, .0172), (.0010, .0190), (.0100, .0190), (.0125, .0172), (.0130, .0060)], 44); putar(tp, g0-d*.0040, d, [(0, .0060), (.0020, .0110), (.0062, .0125)], 32)
        add_tube(hi, catmull([F(1.060,.590,.1180), F(1.200,.625,.1270), p(1.)+d*.004, F(1.420,.700,.1240)], 9), ellipse_2d(.0120, .0120, 18))
        for t in (.0180, .0660): c = g0+d*t; o = p(.80)+(c-p(.80)).project(d); klem(hi, c, d, .0178, .0080); add_tube(hi, [c+(o-c)*.35, c+(o-c)*.70], rounded_rect_2d(.0110, .0080, .002, 3), up_hint=dx)
    for n, m, t, g in (('Gir_Cor', al, 'Alu_Cor', 34), ('Gir_Hitam', hi, 'Satin_Hitam', 34), ('Gir_Baut', bt, 'Baut_Seng', 30), ('Gir_Karet', ka, 'Karet', 45), ('Sok_Per', pg, 'Pegas_Hitam', 60), ('Sok_Krom', kb, 'Krom', 40), ('Sok_Tabung', tb, 'Perunggu', 40), ('Sok_Tutup', tp, 'Perak', 36)): new_obj(n, m, t, sharp_angle=g)
def knalpot():
    hi, bt, gl, pl = (bmesh.new() for _ in range(4)); T = N([(466,662),(482,656),(540,676),(610,704),(676,744),(722,790),(750,826),(762,846)], .2450); D = N([(462,722),(474,735),(528,757),(590,792),(650,827),(700,853),(742,868),(764,872)], .2450); T, D = (halus(np.c_[np.array(q), np.zeros(8)], 57)[:, :2] for q in (T, D)); u = np.linspace(0, 1, 57); R = []
    xc = np.interp(u, [0, .15, .5, .8, 1], [.2300, .2400, .2430, .2350, .2180]); hw = np.interp(u, [0, .06, .25, .55, .8, 1], [.0520, .0610, .0720, .0700, .0560, .0260])
    for t, d, x, w in zip(T, D, xc, hw): c, h = (t+d)/2, (t-d)/2; R.append([(x+math.copysign(abs(math.cos(a))**.78, math.cos(a))*w, *(c+h*math.copysign(abs(math.sin(a))**.78, math.sin(a)))) for a in np.linspace(0, math.tau, 64, endpoint=False)])
    R = np.array(R); cen = R.mean(1, keepdims=True); loft('Knalpot', R, 'Knalpot_Hitam', tutup=True, ujung=(False, True), sudut=40)
    # pelindung panas depan dan sarung ujung, mengikuti badan knalpot
    a = np.linspace(0, math.tau, 64, endpoint=False); ds = np.cos(a)
    SB = (cen[3, 0]-cen[0, 0])/3*np.array([.0, 1, 1])
    def kulit(nama, f0, f1, ja, jb, t=.0060, mat='Plastik_Kulit', n=26, tb=.002):
        J_ = np.arange(ja, jb+1); o = []; dj = np.minimum(J_-ja, jb-J_)/2.5
        for m in range(n):
            q = m/(n-1); i = np.array([f0(k)+(f1(k)-f0(k))*q for k in J_]); i0 = np.floor(i).astype(int).clip(0, 55); w = np.maximum(i-i0, 0)[:, None]; k = J_ % 64; ek = np.minimum(i, 0)[:, None]*SB; P = R[i0, k]*(1-w)+R[i0+1, k]*w; c = cen[i0, 0]*(1-w)+cen[i0+1, 0]*w; v = P-c; P = P+ek; c = c+ek; l = np.linalg.norm(v, axis=1); h = np.minimum(1, np.minimum(dj, min(m, n-1-m)/2.5)); o.append(c+v*(1+(.0010+t*np.sqrt(np.clip(1-(1-h)**2, 0, 1)))/l)[:, None])
        loft(nama, o, mat, tebal=tb, sudut=42)
    I = lambda *q: (lambda k: np.interp(k, [a[0] for a in q], [a[1] for a in q])); kulit('Knalpot_Pelindung', I((-14, 49), (-8, 41), (-2, 34), (5, 30), (12, 24), (17, 19)), lambda k: 54, -14, 17); kulit('Knalpot_Sarung', I((-6, 4), (-2, 2), (3, -.6), (8, -2.6), (14, -3.4), (20, -2.6)), I((-6, 14.6), (0, 13.8), (5, 12.8), (12, 7.5), (20, 5)), -6, 20, .0085, n=34)
    celah_sarung()
    for p, x in (((683,802), .3144),): s, z = N([p], x)[0]; putar(pl, r(s, z, x-.010), KN, [(0, .0110), (.0085, .0105), (.0092, .0090), (.0070, .0080), (.0070, .0002)], 32); baut(bt, r(s, z, x-.0030), KN, .0060, .0040, 'L', ring=False)
    # tutup ujung lonjong dengan lubang buang
    c0 = cen[0, 0]; w = (c0-cen[4, 0]); w = B(*c0)-B(*cen[4, 0]); w.normalize(); u_ = Vector((1, 0, 0)); u_ = (u_-w*u_.dot(w)).normalized(); v_ = w.cross(u_); v_ = v_ if v_.z > 0 else -v_; X = rangka3(B(*c0), u_, v_, w); h0 = np.linalg.norm(T[0]-D[0])/2; O = [(math.copysign(abs(math.cos(q))**.78, math.cos(q))*hw[0], math.copysign(abs(math.sin(q))**.78, math.sin(q))*h0) for q in a]
    RR = [[X(p*k, q*k, n) for p, q in O] for k, n in ((1, 0), (.985, .0035), (.95, .0055), (.90, .0055), (.87, .0030), (.85, -.0060), (.80, -.0100), (.55, -.0100))]; V = [[hi.verts.new(p) for p in q] for q in RR]
    for p, q in zip(V, V[1:]):
        for i in range(64): hi.faces.new((p[i], p[(i+1) % 64], q[(i+1) % 64], q[i]))
    hi.faces.new(V[-1]); bmesh.ops.recalc_face_normals(hi, faces=hi.faces); putar(hi, X(.002, .018, -.0110), w, [(0, .0150), (.0120, .0140), (.0135, .0125), (.0130, .0108), (.0010, .0104)], 40, False); putar(gl, X(.002, .018, -.0095), w, [(0, .0106), (.0004, .0002)], 32)
    # pipa: kepala silinder - tabung katalis - masuk knalpot; braket ke lengan ayun
    add_tube(hi, catmull([B(.030,.780,.215), B(.050,.800,.185), B(.085,.850,.160), B(.115,.910,.158)], 9), ellipse_2d(.0165, .0165, 24)); e = catmull([B(.115,.905,.158), B(.140,.960,.160), B(.160,1.020,.170)], 10); add_tube(hi, e, ellipse_2d(1, 1, 32), scale_list=list(np.interp(np.linspace(0, 1, len(e)), [0, .12, .85, 1], [.017, .028, .028, .020]))); add_tube(hi, catmull([B(.158,1.012,.169), B(.180,1.060,.188), B(.200,1.095,.212), B(*(cen[-1, 0])), B(*(cen[-4, 0]))], 9), ellipse_2d(.0190, .0190, 26)); klem(bt, B(.186,1.070,.194), B(.200,1.095,.212)-B(.180,1.060,.188), .0190, .012)
    cor(hi, r, arah(bulat([(1.225,.250),(1.290,.222),(1.300,.250),(1.262,.330),(1.232,.332)], .008, 4)), (), .1140, .1210, .002, .002); add_box(hi, r(1.247, .318, .1500), (.080, .030, .022), (0, 0, 0), bev=.003)
    for n, m, t, g in (('Knalpot_Rinci', hi, 'Satin_Hitam', 38), ('Knalpot_Baut', bt, 'Baut_Seng', 30), ('Knalpot_Gelap', gl, 'Gelap', 40), ('Knalpot_Cincin', pl, 'Satin_Hitam', 32)): new_obj(n, m, t, sharp_angle=g)
def celah_sarung():
    """Dua lubang angin bersudut di sarung ujung: konturnya piksel f5, dijatuhkan ke kulit sarung lewat sinar."""
    import bpy
    from mathutils.bvhtree import BVHTree
    b = bmesh.new(); b.from_mesh(bpy.data.objects['Knalpot_Sarung'].data); bv = BVHTree.FromBMesh(b); b.free(); o, _ = _sinar(5, np.zeros((1, 2))); rim, gel = bmesh.new(), bmesh.new()
    def jatuh(uv, h):
        p, d = _sinar(5, np.array([uv], float)); e = (B(*(p+d[0]))-B(*p)).normalized(); q, n, _, _ = bv.ray_cast(B(*p), e)
        if q is None: raise RuntimeError(f'celah sarung meleset {uv}')
        return q+(n if n.dot(e) < 0 else -n)*h
    for P in ([(464,664),(480,662),(494,672),(501,686),(484,678),(466,671)], [(462,676),(481,683),(500,692),(498,703),(480,699),(468,688)]):
        P = np.array(bulat(P, [2., 4., 4., 2., 6., 2.], 5)); c = P.mean(0); n = len(P)
        for bm, K_ in ((rim, ((1.16, -.0004), (1.13, .0016), (1.06, .0030), (1.00, .0030), (.965, .0004))), (gel, ((1.0, .0008), (.85, .0012), (.6, .0014), (.4, .0014), (.12, .0014)))):
            V = [[bm.verts.new(jatuh(c+(q-c)*k, h)) for q in P] for k, h in K_]
            for u, v in zip(V, V[1:]):
                for i in range(n): bm.faces.new((u[i], u[(i+1) % n], v[(i+1) % n], v[i]))
            if bm is gel: bm.faces.new(V[-1])
    uv = (524, 713); q = jatuh(uv, 0); n = (jatuh(uv, .01)-q).normalized(); pl, bt = bmesh.new(), bmesh.new(); putar(pl, q-n*.004, n, [(0, .0110), (.0060, .0105), (.0068, .0092), (.0052, .0080), (.0046, .0002)], 32); baut(bt, q+n*.0004, n, .0062, .0036, 'L', ring=False); new_obj('Sarung_Cincin', pl, 'Plastik_Kulit', sharp_angle=32); new_obj('Sarung_Baut', bt, 'Baut_Seng', sharp_angle=30)
    for m in (rim, gel): bmesh.ops.recalc_face_normals(m, faces=m.faces)
    for f_ in (rim, gel):
        if sum(q.normal.x*q.calc_area() for q in f_.faces) < 0: bmesh.ops.reverse_faces(f_, faces=f_.faces)
    new_obj('Knalpot_Celah_Bibir', rim, 'Plastik_Kulit', sharp_angle=50); new_obj('Knalpot_Celah', gel, 'Hitam_Lubang', sharp_angle=50)
def radiator():
    hi, gl, bt, sr = (bmesh.new() for _ in range(4)); X_ = .1900; U = arah(bulat(N([(738,731),(762,718),(822,718),(868,744),(884,762),(921,846),(908,860),(862,877),(765,869),(757,846),(772,822),(772,770)], X_), [.006,.008,.02,.012,.012,.010,.010,.010,.010,.012,.03,.03], 5)); G = bulat(N([(814,757),(872,757),(913,843),(840,851)], X_), .006, 5); G2 = bulat(N([(797,784),(810,784),(822,826),(800,826)], X_), .003, 4)
    cor(hi, r, U, [G, G2], .1500, .1960, .003, .0055); q = arah(bulat(N([(744,731),(764,720),(822,720),(862,744),(806,752),(796,776),(776,772)], X_), .006, 4)); cekung(hi, lambda a, c, n=0.: r(a, c, .1940+n), q, .0075, .0120, 6); q = arah(bulat(N([(768,858),(800,846),(838,858),(905,857),(862,874),(770,867)], X_), .005, 4)); cekung(hi, lambda a, c, n=0.: r(a, c, .1940+n), q, .0100, .0100, 6)
    c = N([(806,750),(872,750),(918,850),(834,858)], .1600); cor(gl, r, arah(c), (), .1300, .1520, 0, 0)
    P0, P1, P2, P3 = (np.array(v) for v in N([(814,757),(872,757),(913,843),(840,851)], X_))
    for k in range(6): t = (k+.35)/6; a, b = P0+(P3-P0)*t, P1+(P2-P1)*t; a, b = a+(b-a)*-.02, b+(a-b)*-.02; m = (a+b)/2+np.array([0, .004]); add_tube(hi, catmull([r(*a, .1880), r(*m, .1930), r(*b, .1880)], 8), rounded_rect_2d(.0180, .0052, .0018, 3), up_hint=Vector((0, 0, 1)))
    for k in range(34): t = (k+.5)/34; a, b = P0+(P1-P0)*t, P3+(P2-P3)*t; add_tube(sr, [r(*a, .1545), r(*b, .1545)], rounded_rect_2d(.0050, .0007, .0002, 1), up_hint=KN)
    Q0, Q1, Q2, Q3 = (np.array(v) for v in N([(797,784),(810,784),(822,826),(800,826)], X_))
    for k in range(5): t = (k+.5)/5; add_tube(hi, [r(*(Q0+(Q3-Q0)*t), .1860), r(*(Q1+(Q2-Q1)*t), .1860)], rounded_rect_2d(.0100, .0026, .0008, 2), up_hint=Vector((0, 0, 1)))
    for (s, z), x in zip(N([(787,727),(788,843)], .1950), (.2010, .1990)): lubang_baut(hi, bt, s, z, x, .0068, 1)
    s, z = N([(757,842)], .1700)[0]; putar(hi, r(1.080, .330, .0800), KN, [(0, .0850), (.0600, .0850), (.0750, .0780), (.0760, .0400)], 64); putar(bt, r(1.130, .305, .1500), KN, [(0, .0140), (.0080, .0130), (.0090, .0100)], 28)
    add_tube(hi, catmull([r(1.000, .408, .1600), r(1.030, .440, .1450), r(1.010, .470, .1000), r(.940, .470, .0600)], 8), ellipse_2d(.0110, .0110, 20))
    for n, m, t, g in (('Radiator_Rumah', hi, 'Plastik', 34), ('Radiator_Gelap', gl, 'Gelap', 40), ('Radiator_Baut', bt, 'Baut_Hitam', 30), ('Radiator_Sirip', sr, 'Alu_CVT', 40)): new_obj(n, m, t, sharp_angle=g)
def inti():
    """Bak mesin, silinder, gantungan mesin perak, standar tengah dan samping, pijakan penumpang."""
    al, hi, bt, pg, pr = (bmesh.new() for _ in range(5)); add_box(hi, B(0, .990, .300), (.200, .150, .200), (0, 0, 0), bev=.025); add_box(al, B(-.108, 1.080, .235), (.060, .240, .110), (0, 0, 0), bev=.010); a, e = B(0, .930, .290), B(0, .740, .305); d = (e-a).normalized(); u = Vector((1, 0, 0)); v = d.cross(u); v = v if v.z > 0 else -v
    for t in np.linspace(.004, .100, 9): pelat(al, rangka3(a+d*t, u, v, d), bulat([(-.062, -.056), (.062, -.056), (.062, .056), (-.062, .056)], .014, 4), (), 0, .0045, .0010)
    putar(al, a, d, [(0, .046), (.112, .046)], 32); pelat(al, rangka3(a+d*.108, u, v, d), bulat([(-.060, -.056), (.060, -.056), (.060, .056), (-.060, .056)], .014, 5), (), 0, .064, .0060); add_box(hi, B(0, 1.020, .420), (.060, .120, .060), (0, 0, 0), bev=.012)
    # pipa kepala rangka mengelilingi poros setang, tulang rangka turun ke bak mesin
    from .common import s_steer_axis as sa
    o_, u_ = B(0, sa(.650), .650), (B(0, sa(.74), .74)-B(0, sa(.65), .65)).normalized(); putar(hi, o_, u_, [(0, .0314), (0, .0380), (.0900, .0380), (.0900, .0314), (0, .0314)], 40, False); add_tube(hi, catmull([B(0, sa(.70)+.053, .690), B(0, .345, .560), B(0, .400, .400), B(0, .500, .262), B(0, .700, .235), B(0, .930, .260)], 9), ellipse_2d(.0190, .0190, 20))
    # gantungan mesin (perak) di kiri depan CVT
    cor(al, f, arah(bulat(K([(1084,840),(1100,830),(1112,848),(1118,876),(1140,884),(1128,898),(1100,902),(1086,884)], .1900), .006, 4)), (), .1300, .1880, .004, .004); s, z = .8901, .1980; putar(al, f(s, z, .1860), KI, [(0, .0160), (.0060, .0155), (.0070, .0140)], 36); baut(bt, f(s, z, .1930), KI, .0095, .0070, 'hex')
    for x in (-.150, .120): add_tube(hi, [B(x, .895, .200), B(x*.9, .980, .240)], rounded_rect_2d(.018, .030, .004, 3))
    putar(hi, B(-.180, .892, .198), KN, [(0, .0110), (.320, .0110)], 24)
    # standar tengah terlipat: poros, dua kaki, palang, telapak, tuas injak kiri
    putar(hi, B(-.105, 1.030, .172), KN, [(0, .0140), (.210, .0140)], 28)
    for sx in (-1, 1): add_tube(hi, catmull([B(sx*.092, 1.030, .172), B(sx*.095, 1.090, .148), B(sx*.108, 1.150, .130), B(sx*.121, 1.196, .124)], 8), ellipse_2d(.0110, .0110, 18)); add_box(hi, B(sx*.1210, 1.200, .1200), (.0580, .0420, .0230), (math.radians(8), 0, 0), bev=.003); cor(hi, sisi(.080, sx), arah(bulat([(1.000,.215),(1.055,.215),(1.052,.160),(1.030,.152),(1.008,.160)], .010, 4)), (), 0, .0080, .002, .002)
    add_tube(hi, [B(-.094, 1.076, .153), B(.094, 1.076, .153)], ellipse_2d(.0100, .0100, 16)); add_tube(hi, catmull([B(-.108, 1.170, .130), B(-.1588, 1.140, .1320), B(-.2050, 1.125, .1700), B(-.2620, 1.118, .2250), B(-.2960, 1.115, .2850)], 9), rounded_rect_2d(.0150, .0110, .0040, 4)); putar(hi, B(-.2920, 1.115, .2800), Vector((-.42, .05, .90)), [(0, .0110), (.0060, .0165), (.0200, .0165), (.0240, .0140), (.0250, .0002)], 32)
    a, b = f(1.012, .182, .1420), f(1.118, .142, .1420); pegas(pg, a, b, .0110, .0028, 17); add_tube(pg, [a+(a-b).normalized()*.016, a+(b-a)*.06], ellipse_2d(.0028, .0028, 10)); add_tube(pg, [b+(a-b)*.06, b+(b-a).normalized()*.016], ellipse_2d(.0028, .0028, 10))
    for q, d in ((a, (b-a).normalized()), (b, (a-b).normalized())): putar(pg, q-d*.0015, d, [(0, .0132), (.0040, .0132)], 24)
    # standar samping terlipat ke belakang
    q = f(.992, .172, .1500); putar(al, f(.985, .178, .1180), KI, [(0, .0200), (.0400, .0190), (.0420, .0170)], 36); baut(bt, f(.985, .178, .1600), KI, .0100, .0070, 'hex'); add_tube(hi, catmull([f(.985, .178, .1480), f(1.060, .146, .1500), f(1.130, .122, .1560), f(1.170, .118, .1680)], 9), rounded_rect_2d(.0180, .0130, .0045, 4)); add_box(hi, f(1.176, .1170, .1760), (.044, .034, .008), (0, 0, 0), bev=.002)
    # pijakan penumpang perak, terlipat ke atas
    for sx in (-1, 1):
        o, t = B(sx*.2500, .9410, .4075), B(sx*.2560, 1.0070, .5030); d = (t-o).normalized(); u = Vector((sx, 0, 0)); u = (u-d*u.dot(d)).normalized(); w = d.cross(u); X = rangka3(o, w, d, u); P = [(-.0135, .014), (.0135, .014), (.0165, .050), (.0150, .106), (.0080, .118), (-.0080, .118), (-.0150, .106), (-.0165, .050)]; cor(pr, X, bulat(P, .006, 5), (), -.0050, .0070, .002, .003)
        for k in range(7): add_tube(pr, [X(-.0115, .038+k*.0098, .0072), X(.0115, .034+k*.0098, .0072)], rounded_rect_2d(.0030, .0024, .0008, 2), up_hint=u)
        add_box(pr, X(0, .004, .0005), (.022, .026, .024), (math.radians(35), 0, 0), bev=.003); putar(bt, X(-.0190, .004, .0010), w, [(0, .0048), (.0380, .0048)], 18); baut(bt, X(.0170, .004, .0010), w, .0070, .0050, 'hex')
        F = sisi(0, sx); cor(hi, F, arah(bulat([(.900,.420),(.930,.440),(.962,.415),(.958,.385),(.930,.372),(.905,.385)], .008, 4)), (), .2080, .2420, .003, .003)
    for n, m, t, g in (('Mesin_Cor', al, 'Alu_Cor', 34), ('Mesin_Hitam', hi, 'Satin_Hitam', 34), ('Mesin_Baut', bt, 'Baut_Seng', 30), ('Standar_Per', pg, 'Alu_CVT', 60), ('Pijakan_Belakang', pr, 'Perak', 34)): new_obj(n, m, t, sharp_angle=g)
def dinding():
    """Dinding di belakang roda depan dengan kisi, dan bak bawah lantai."""
    J = halus(np.array([(.259,.632,.140),(.264,.590,.155),(.285,.500,.180),(.312,.400,.185),(.338,.300,.180),(.380,.215,.146),(.450,.170,.130),(.560,.160,.122)]), 49); maju = lambda z: np.interp(z, [.2, .3, .4, .5, .59, .632], [0, 0, .022, .080, .046, .040]); R = [[(x*w, s-maju(z)*abs(x)**2.4, z) for x in np.linspace(-1, 1, 33)] for s, z, w in J]; loft('Penutup_Roda', R, 'Plastik', tebal=.0026, sudut=40)
    R = [[(x*w, s, z+.035*max(0, abs(x)-.55)/.45) for x in np.linspace(-1, 1, 21)] for s, z, w in halus(np.array([(.550,.160,.168),(.700,.162,.170),(.800,.172,.165),(.880,.195,.150)]), 17)]; loft('Bak_Bawah', R, 'Plastik', tebal=.0026, sudut=40)
def bangun(): cvt(); saringan(); gir(); knalpot(); radiator(); inti(); dinding()
