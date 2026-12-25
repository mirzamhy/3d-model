"""Mesin eSP 110 BeAT: saringan udara, CVT, gir, sokbreker (foto L1, B3, K4), penutup kipas, knalpot, pijakan (foto S5, P1)."""
import math
import bmesh, numpy as np
from mathutils import Vector
from .common import B, new_obj, add_tube, add_cyl, add_box, ellipse_2d, rounded_rect_2d, catmull, R_R, WB
from .alat import pelat, bulat, lingkar, baut, putar, rangka3, pegas, klem, karet, _geser, _luas
from .bantu import baca, sisi, cor, cekung, teks3d, papan
from .panel import T
KI, KN = Vector((-1, 0, 0)), Vector((1, 0, 0)); f, r = sisi(0, -1), sisi(0, 1)
L = lambda P, x: baca('L1', [(60+a*.7238, 120+(b-780)*.7238) for a, b in P], x)              # layar potongan L1
S8 = lambda P, x: baca('S5', [(60+(a-1288)*.6988, b*.6988) for a, b in P], x)                 # layar potongan S5 (kanan foto)
S9 = lambda P, x: baca('S5', [(500+a*.677, 180+b*.677) for a, b in P], x)
def arah(P): P = [tuple(q) for q in P]; return P if _luas(P) > 0 else P[::-1]
def saringan():
    hi = bmesh.new(); bt = bmesh.new()
    D = arah(bulat(L([(150,1138),(160,1090),(215,1015),(322,932),(490,842),(528,838),(552,862),(605,1010),(642,1165),(630,1200),(540,1185),(300,1168)], .168), [.008,.02,.03,.03,.010,.010,.012,.03,.008,.006,.02,.02], 6)); cor(hi, f, D, (), .070, .1660, .004, .0020)
    # bidang atas miring, lalu badan utama yang menonjol dengan bahu lebar
    cekung(hi, lambda a, c, n=0.: f(a, c, .1650+n), arah(bulat(L([(168,1120),(250,1010),(335,945),(492,858),(520,866),(545,935),(590,1060),(618,1160),(500,1158),(180,1135)], .172), .008, 6)), .0130, .0080, 7)
    U = arah(bulat(L([(158,1130),(178,1085),(262,990),(395,948),(540,950),(560,975),(612,1140),(604,1158),(530,1162)], .195), [.005,.016,.022,.016,.008,.008,.012,.008,.008], 6)); cekung(hi, lambda a, c, n=0.: f(a, c, .1700+n), U, .0460, .0170, 10)
    M = arah(bulat(L([(172,1128),(190,1090),(268,998),(300,990),(500,974),(503,1040),(524,1120),(520,1150)], .2190), [.004,.012,.016,.010,.004,.010,.010,.006], 5)); cekung(hi, lambda a, c, n=0.: f(a, c, .2150+n), M, .0110, .0080, 6)
    for q in ((530,862),(326,933),(632,1186)): s, z = L([q], .172)[0]; putar(hi, f(s, z, .150), KI, [(0, .0095), (.0240, .0088), (.0250, .0076)], 28); baut(bt, f(s, z, .1752), KI, .0048, .0034, 'plus')
    new_obj('Saringan', hi, 'Plastik', sharp_angle=34); new_obj('Saringan_Baut', bt, 'Satin_Hitam', sharp_angle=30)
    (s0, z0), (s1, z1) = L([(370,1112),(503,1120)], .2210); a = math.atan2(z1-z0, s1-s0); s, z = (s0+s1)/2, (z0+z1)/2; w = math.hypot(s1-s0, z1-z0); X = lambda u, v, n=0.: f(s+u*math.cos(a)-v*math.sin(a), z+u*math.sin(a)+v*math.cos(a), .2262+n); lb = bmesh.new(); h = w*.29; cor(lb, X, bulat([(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)], .002, 3), (), -.0030, .0010, .0002, .0004); new_obj('Lencana_eSP_Dasar', lb, 'Hitam_Kilap', sharp_angle=30); papan('Lencana_eSP', lambda u, v, n=0.: X(u, v, .0012+n), w-.001, h-.001, 'Lencana_eSP')
def cvt():
    al = bmesh.new(); hi = bmesh.new(); bt = bmesh.new(); gl = bmesh.new(); K4 = lambda P, x: baca('K4', P, x)
    P = arah(bulat(L([(50,1278),(78,1256),(130,1248),(250,1250),(420,1258),(560,1266),(640,1300),(698,1348),(718,1400),(715,1445),(690,1492),(640,1524),(560,1540),(470,1535),(380,1510),(300,1490),(180,1478),(112,1455),(62,1400),(45,1330)], .185), .02, 5))
    cor(al, f, P, (), .1000, .1700, .002, .0020); cekung(al, lambda a, c, n=0.: f(a, c, .1690+n), P, .0270, .0160, 9)
    Q = arah(bulat(L([(330,1290),(430,1290),(520,1345),(600,1372),(690,1368),(702,1410),(690,1470),(630,1512),(520,1520),(420,1500),(395,1440),(340,1400)], .200), [.02,.02,.02,.02,.01,.02,.02,.03,.03,.02,.03,.02], 6)); cekung(al, lambda a, c, n=0.: f(a, c, .1950+n), Q, .0130, .0140, 7)
    # garis sambungan tutup depan + bidang lonjong dengan tutup bundar
    J = [f(s, z, .1962) for s, z in L([(195,1258),(300,1352),(302,1410),(232,1470)], .193)]; add_tube(gl, catmull(J, 8), rounded_rect_2d(.0016, .0016, .0003, 2))
    V = arah(bulat(K4([(503,352),(530,334),(588,334),(645,356),(700,356),(714,368),(714,394),(700,404),(645,405),(600,427),(540,427),(505,402)], .200), [.012,.014,.014,.008,.006,.006,.006,.006,.008,.014,.014,.012], 5)); cekung(al, lambda a, c, n=0.: f(a, c, .1950+n), V, .0110, .0060, 6)
    s, z = K4([(561,381)], .200)[0]; putar(al, f(s, z, .2045), KI, [(0, .0370), (.0040, .0370), (.0044, .0352), (.0036, .0346), (.0052, .0338), (.0072, .0310), (.0078, .0200), (.0078, .0040)], 64)
    for n, R0 in (('lubang_k', .0088), ('lubang_b', .0112)): _, s, z = T[n]; x = .2050 if n == 'lubang_k' else .2070; putar(al, f(s, z, x-.004), KI, [(0, R0+.0040), (.0062, R0+.0032), (.0066, R0+.0010), (.0010, R0)], 40); putar(gl, f(s, z, x-.002), KI, [(0, R0), (.0012, R0-.0002)], 36)
    for n, x in (('cvt_a', .1945), ('cvt_b', .1920), ('cvt_c', .2060)): _, s, z = T[n]; putar(gl, f(s, z, x-.004), KI, [(0, .0105), (.0056, .0105), (.0062, .0096), (.0014, .0090)], 32); baut(bt, f(s, z, x-.0010), KI, .0060, .0042, 'L')
    (s0, z0), (s1, z1) = L([(440,1412),(597,1425)], .2040); a = math.atan2(z1-z0, s1-s0); s, z = (s0+s1)/2, (z0+z1)/2; teks3d('CVT_HONDA', 'HONDA', lambda u, v, n=0.: f(s+u*math.cos(a)-v*math.sin(a), z+u*math.sin(a)+v*math.cos(a), .2080+n), math.hypot(s1-s0, z1-z0), 'Satin_Hitam', .0009)
    # tepi blok di belakang tutup, deretan baut di atas CVT, corong isap berkisi
    cor(hi, f, arah(bulat(L([(80,1240),(110,1180),(640,1175),(700,1260),(735,1340),(740,1440),(690,1530),(560,1560),(330,1520),(130,1490),(60,1420),(36,1330)], .150), .014, 5)), (), .0800, .1480, .003, .003)
    for q, jn in (((236,1197),'hex'),((358,1203),'hex'),((388,1178),'hex'),((506,1190),'L'),((541,1214),'hex'),((633,1186),'hex')): s, z = L([q], .158)[0]; putar(hi, f(s, z, .1300), KI, [(0, .0105), (.0200, .0095)], 24); baut(bt, f(s, z, .1500), KI, .0062, .0046, jn)
    G = arah(bulat(L([(72,1236),(120,1166),(152,1164),(166,1236)], .170), .004, 4)); I = arah(bulat(L([(92,1228),(126,1174),(146,1173),(156,1228)], .170), .003, 4)); cor(hi, f, G, [I], .1200, .1700, .002, .002); pelat(gl, f, I, (), .1500, .1520, .0002)
    for y in (1186, 1200, 1214): (s0, z0), (s1, z1) = L([(126-(y-1174)*.62, y), (149+(y-1174)*.18, y)], .168); add_tube(hi, [f(s0-.002, z0, .165), f(s1+.002, z1, .165)], rounded_rect_2d(.0100, .0032, .001, 2))
    for n, m, mt, a in (('CVT', al, 'Satin_Hitam', 40), ('CVT_Hitam', hi, 'Plastik', 38), ('CVT_Baut', bt, 'Baut_Seng', 30), ('CVT_Gelap', gl, 'Gelap', 40)): new_obj(n, m, mt, sharp_angle=a)
def gir():
    al = bmesh.new(); hi = bmesh.new(); bt = bmesh.new(); ka = bmesh.new(); C = (WB, R_R)
    # rumah gir perak (di belakang CVT), panel rem, dudukan sok
    cor(al, f, arah(bulat(L([(640,1250),(775,1235),(858,1232),(905,1300),(925,1360),(915,1430),(880,1460),(800,1482),(748,1476),(742,1516),(700,1515),(640,1500)], .092), .010, 5)), (), .0500, .0860, .003, .005); cekung(al, lambda a, c, n=0.: f(a, c, .0770+n), arah(bulat(L([(690,1290),(770,1270),(845,1268),(880,1320),(895,1380),(870,1430),(800,1455),(720,1450)], .096), .012, 5)), .0150, .0140, 7)
    cor(hi, f, arah(bulat(L([(640,1290),(700,1318),(752,1350),(768,1420),(745,1480),(690,1520),(620,1520)], .120), .012, 5)), (), .0850, .1500, .003, .003)          # leher hitam antara CVT dan gir
    for q in ((822,1267),(850,1387),(787,1444),(824,1443),(890,1350)): s, z = L([q], .092)[0]; putar(al, f(s, z, .0650), KI, [(0, .0100), (.0270, .0092), (.0285, .0080)], 24); baut(bt, f(s, z, .0930), KI, .0062, .0050, 'hex')
    for a_, b_ in (((790,1300),(860,1262)),((800,1360),(885,1340)),((800,1400),(850,1440))): p, q = L([a_, b_], .096); add_tube(al, [f(*p, .0960), f(*q, .0900)], ellipse_2d(.0040, .0030, 10))
    putar(al, B(-.0385, *C), KI, [(0, .0760), (.0080, .0760), (.0120, .0725), (.0140, .0540), (.0190, .0450), (.0240, .0400)], 72)
    s0, z0 = T['sok_bwh'][1:]; xs = T['sok_bwh'][0]; q = arah(bulat(L([(662,1138),(742,1104),(752,1118),(772,1242),(860,1240),(845,1300),(700,1300),(665,1240)], xs), [.004,.004,.004,.014,.01,.012,.012,.01], 5)); cor(al, f, q, (), xs-.022, xs-.013, .003, .003); cor(al, f, arah(bulat(L([(662,1138),(742,1104),(752,1118),(765,1210),(735,1245),(690,1235)], xs), .005, 5)), (), xs+.011, xs+.019, .002, .003)
    (s2, z2) = L([(604,790)], xs)[0]; a, b0 = B(-xs, s0, z0), B(-xs, s2, z2); d = (b0-a).normalized(); k = (.665-z0)/d.z; b_ = a+d*k; Lp = (b_-a).length; p = lambda t: a+(b_-a)*t; kb = bmesh.new(); pg = bmesh.new()
    putar(al, p(.03), d, [(0, .0120), (.006, .0150), (.030, .0170), (.034, .0200), (.050, .0200), (.054, .0170), (.070, .0165)], 36); putar(hi, p(.24), d, [(0, .0180), (.0015, .0265), (.0070, .0275), (.0085, .0265), (.0085, .0180)], 40); putar(hi, p(.22), d, [(0, .0165), (Lp*.72, .0165)], 28); putar(kb, p(.6), d, [(0, .0060), (Lp*.36, .0060)], 20)
    pegas(pg, p(.262), p(.92), .0232, .0042, 10.0); putar(hi, p(.92), d, [(0, .0275), (.006, .0275), (.012, .0200), (.040, .0170)], 36); putar(ka, a+KI*.0110, -KI, [(0, .0112), (.0230, .0112)], 26); baut(bt, a+KI*.0190, KI, .0086, .0066, 'hex')
    # tuas rem, kabel dengan karet bergelang, batang ulir, mur
    cor(al, f, arah(bulat(L([(880,1375),(905,1362),(925,1395),(945,1418),(952,1450),(940,1475),(950,1520),(938,1540),(918,1536),(915,1480),(925,1440),(900,1420)], .090), .004, 4)), (), .0800, .0880, .0015, .0015); s, z = L([(932,1522)], .090)[0]; putar(bt, f(s, z, .0770), KI, [(0, .0074), (.0160, .0074), (.0168, .0064)], 24); s1, z1 = L([(902,1385)], .090)[0]; putar(bt, f(s1, z1, .0780), KI, [(0, .0088), (.0130, .0088)], 24)
    R = lambda i, j, x: B(-x, *L([(i, j)], x)[0]); add_tube(bt, [R(985,1519,.0850), R(830,1500,.0850)], ellipse_2d(.0024, .0024, 8)); karet(ka, R(838,1501,.085), R(745,1496,.085), .0058, 9, 18); add_tube(ka, catmull([R(745,1496,.085), R(640,1510,.090), R(520,1552,.095), R(380,1520,.110), R(260,1525,.120), R(150,1490,.120), R(80,1430,.115), R(40,1360,.110)], 7), ellipse_2d(.0046, .0046, 12)); baut(bt, R(972,1518,.0850), B(0, 1, 0)-B(0, 0, 0), .0060, .0090, 'hex'); pegas(bt, R(918,1447,.092), R(855,1447,.092), .0042, .0008, 9, seg=10, m=6)
    # kotak karet hitam pemegang spakbor dalam
    cor(hi, f, arah(bulat(L([(778,1165),(792,1135),(880,1140),(872,1240),(845,1270),(790,1250)], .100), .005, 4)), (), .0780, .1040, .003, .003); _, s, z = T['gir_b']; putar(bt, f(s, z, .1040), KI, [(0, .0105), (.0020, .0105), (.0024, .0096)], 32); baut(bt, f(s, z, .1055), KI, .0070, .0030, 'plus')
    _, s, z = T['cvt_d']; putar(al, f(s, z, .1300), KI, [(0, .0100), (.0280, .0092)], 24); baut(bt, f(s, z, .1580), KI, .0066, .0056, 'hex')
    for n, m, mt, g in (('Gir_Cor', al, 'Alu_Cor', 34), ('Gir_Hitam', hi, 'Satin_Hitam', 34), ('Gir_Baut', bt, 'Baut_Seng', 30), ('Gir_Karet', ka, 'Karet', 45), ('Sok_Per', pg, 'Pegas_Hitam', 60), ('Sok_Krom', kb, 'Krom', 40)): new_obj(n, m, mt, sharp_angle=g)
def inti():
    """Bak engkol, silinder bersirip, kepala silinder; penutup kipas bundar berkisi sarang lebah (foto S5 dan P1)."""
    al = bmesh.new(); hi = bmesh.new(); bt = bmesh.new(); gl = bmesh.new(); ka = bmesh.new(); C = S9([(880,415)], .175)[0]; ds, dz = C[0]-.9104, C[1]-.2687; Bg = lambda x, s, z: B(x, s+ds, z+dz)
    add_box(hi, Bg(.005, .923, .262), (.170, .136, .140), (0, 0, 0), bev=.020); add_box(al, Bg(-.0890, 1.060, .250), (.046, .190, .110), (0, 0, 0), bev=.008)
    a, e = Bg(0, .870, .262), Bg(0, .700, .300); d = (e-a).normalized(); u = Vector((1, 0, 0)); v = d.cross(u); v = v if v.z > 0 else -v
    pelat(hi, rangka3(a+d*.012, u, v, d), bulat([(-.064, -.056), (.064, -.056), (.064, .056), (-.064, .056)], .020, 6), (), 0, .098, .0060)
    putar(al, a, d, [(0, .046), (.112, .046)], 36); q = rangka3(a+d*.112, u, v, d); pelat(al, q, bulat([(-.060, -.054), (.060, -.054), (.060, .054), (-.060, .054)], .012, 5), (), 0, .036, .0030); pelat(hi, q, bulat([(-.052, -.044), (.052, -.044), (.052, .044), (-.052, .044)], .014, 5), (), .0365, .0600, .0070)
    putar(hi, q(.062, .010, .018), KN, [(0, .0100), (.012, .0100), (.013, .0075), (.030, .0072), (.032, .0050)], 20); add_tube(ka, catmull([q(.094, .010, .018), Bg(.110, .790, .330), Bg(.080, .860, .380), Bg(.040, .930, .400)], 8), ellipse_2d(.0036, .0036, 10))
    # tabung penutup kipas: badan lebar, bahu, lalu bibir mulut menggulung ke dalam
    c = lambda n: r(*C, n); pr = [(0, .0790), (.0480, .0785), (.0600, .0745), (.0660, .0705), (.0800, .0700), (.0880, .0680), (.0910, .0640), (.0900, .0590), (.0850, .0550), (.0740, .0505), (.0700, .0490)]; putar(hi, c(.0850), KN, pr, 96, False); q = arah(bulat([(C[0]-.02, C[1]+.07), (C[0]+.055, C[1]+.105), (C[0]+.092, C[1]+.080), (C[0]+.110, C[1]+.02), (C[0]+.07, C[1]-.05), (C[0]-.02, C[1]-.075)], .02, 5)); cor(hi, r, q, (), .0800, .1230, .003, .010)
    R = .0490; H = []; sx, sz = .0186, .0124; w = .0011
    for i in range(-4, 5):
        for j in range(-6, 7):
            x, z = i*sx*.76, (j+(i % 2)*.5)*sz
            if math.hypot(x, z) > R-.0030: continue
            h = [(-sx/2+w, 0), (-sx*.26+w*.5, -sz/2+w), (sx*.26-w*.5, -sz/2+w), (sx/2-w, 0), (sx*.26-w*.5, sz/2-w), (-sx*.26+w*.5, sz/2-w)]; o = []
            for p, y in h: k = math.hypot(x+p, z+y); m = min(1, (R-.0012)/k); o.append((C[0]+(x+p)*m, C[1]+(z+y)*m))
            H.append(o)
    pelat(hi, r, lingkar(*C, R+.0008, 72), H, .1550, .1592, .0004); putar(gl, c(.1000), KN, [(0, .0500), (.0010, .0500)], 48); putar(al, c(.1010), KN, [(0, .0300), (.010, .0290), (.016, .0140), (.022, .0130)], 40)
    for k in range(16):
        g = k*math.tau/16; P = [c(.1010)+Vector((0, -math.cos(g+t*.55)*(.018+t*.030), math.sin(g+t*.55)*(.018+t*.030))) for t in np.linspace(0, 1, 6)]; add_tube(al, [x+KN*.018 for x in P], rounded_rect_2d(.0024, .0300, .0008, 2), up_hint=KN)
    for q in ((835,585),(975,370)): s, z = S9([q], .150)[0]; putar(hi, r(s, z, .110), KN, [(0, .0105), (.0150, .0100)], 24); baut(bt, r(s, z, .125), KN, .0060, .0046, 'hex')
    # blok perak di bawah kipas dan lengan mesin
    cor(al, r, arah(bulat(S9([(705,590),(760,565),(830,600),(930,590),(1050,560),(1160,560),(1200,610),(1150,650),(900,665),(760,655)], .110), .010, 5)), (), .0700, .1080, .003, .004)
    for q in ((773,612),(960,612),(1040,620)): s, z = S9([q], .110)[0]; baut(bt, r(s, z, .1080), KN, .0062, .0050, 'hex')
    putar(bt, B(.0440, WB, R_R), KN, [(0, .0150), (.0030, .0150)], 28); baut(bt, B(.0470, WB, R_R), KN, .0115, .0100, 'hex'); putar(bt, B(.0570, WB, R_R), KN, [(0, .0070), (.008, .0070)], 20)
    for n, m, mt, g in (('Mesin_Cor', al, 'Alu_Cor', 34), ('Mesin_Hitam', hi, 'Plastik', 34), ('Mesin_Baut', bt, 'Baut_Seng', 30), ('Mesin_Gelap', gl, 'Gelap', 40), ('Mesin_Selang', ka, 'Karet', 50)): new_obj(n, m, mt, sharp_angle=g)
def knalpot():
    """Tabung bersudut, pelindung panas berangka dengan bidang serat karbon, lengan ke mesin, pipa depan."""
    hi = bmesh.new(); bt = bmesh.new(); st = bmesh.new(); gl = bmesh.new()
    P = arah(bulat(S8([(1620,362),(1735,340),(1770,343),(2060,478),(2300,590),(2470,770),(2500,835),(2345,890),(2200,842),(2030,782),(1760,648),(1690,603),(1628,520),(1620,420)], .180), [.006,.006,.01,.03,.03,.02,.008,.010,.03,.03,.02,.012,.012,.02], 6)); cor(hi, r, P, (), .1240, .1900, .012, .006); cekung(hi, lambda a, c, n=0.: r(a, c, .1880+n), P, .0180, .0190, 8)
    F = arah(bulat(S8([(1636,362),(1745,344),(2055,500),(2245,540),(2360,640),(2480,790),(2490,822),(2390,812),(2235,745),(2060,730),(1925,612),(1722,535),(1668,430)], .212), [.005,.006,.02,.02,.02,.01,.004,.012,.012,.01,.02,.010,.02], 5)); cekung(hi, lambda a, c, n=0.: r(a, c, .2100+n), F, .0080, .0060, 5)
    U = arah(bulat(S8([(1644,368),(1742,352),(2098,540),(2170,612),(2268,702),(2440,796),(2378,792),(2228,722),(2066,716),(1922,602),(1722,526),(1672,425)], .220), [.004,.005,.012,.010,.010,.002,.004,.008,.010,.012,.008,.012], 5))
    X = lambda a, c, n=0.: r(a, c, .2166+n); kb = bmesh.new(); ul = kb.loops.layers.uv.new('UVMap'); cekung(kb, X, U, .0044, .0034, 4)
    s0, z0 = np.mean(U, 0)
    for fc in kb.faces:
        for l in fc.loops: l[ul].uv = ((l.vert.co.y)*60, l.vert.co.z*60)
    new_obj('Knalpot_Karbon', kb, 'Karbon', sharp_angle=36)
    for q in ([(2112,546),(2180,566),(2222,604),(2230,648),(2185,622)], [(2092,722),(2192,716),(2196,722),(2112,738)], [(2272,792),(2330,790),(2388,810),(2384,816),(2320,806)]): cor(gl, r, arah(bulat(S8(q, .218), .002, 3)), (), .2120, .2184, .0003, .0003)
    for q in ((1925,507),(2343,703)): s, z = S8([q], .220)[0]; putar(hi, r(s, z, .1980), KN, [(0, .0130), (.0115, .0130), (.0118, .0160), (.0235, .0148), (.0250, .0138), (.0242, .0122), (.0170, .0110)], 40); baut(bt, r(s, z, .2160), KN, .0078, .0050, 'L')
    A = arah(bulat(S9([(300,310),(470,270),(640,190),(690,210),(690,280),(560,325),(520,350),(512,430),(560,470),(600,560),(590,600),(420,560),(330,450)], .165), [.01,.03,.014,.014,.012,.02,.02,.02,.02,.012,.012,.03,.03], 6)); cor(hi, r, A, (), .1450, .1660, .003, .006); s, z = S9([(660,243)], .166)[0]; putar(hi, r(s, z, .110), KN, [(0, .0165), (.0540, .0165), (.0555, .0150)], 36); baut(st, r(s, z, .1650), KN, .0088, .0056, 'hex')
    q = lambda a, b, x: B(x, *S9([(a, b)], x)[0]); add_tube(hi, catmull([B(.158, *S8([(2400,815)], .158)[0]), q(570,592,.166), q(620,612,.166), q(720,650,.158), q(900,652,.150), q(1040,640,.140), q(1200,625,.120), q(1420,620,.085), q(1560,590,.050), B(.018, .720, .235), B(.012, .712, .262)], 9), ellipse_2d(.0140, .0140, 22)); putar(hi, q(575,592,.168), q(700,645,.160)-q(575,592,.168), [(0, .0205), (.020, .0190), (.030, .0150)], 32); putar(st, B(.012, .712, .245), Vector((0, 0, 1)), [(0, .0240), (.006, .0240)], 28)
    for n, m, mt, a in (('Knalpot', hi, 'Satin_Hitam', 36), ('Knalpot_Baut', bt, 'Krom', 30), ('Knalpot_Mur', st, 'Baut_Seng', 30), ('Knalpot_Celah', gl, 'Gelap', 30)): new_obj(n, m, mt, sharp_angle=a)
def pijakan():
    """Pijakan kaki penumpang karet hitam terlipat ke belakang, poros dan dudukan hitam di bawah panel tekstur."""
    al = bmesh.new(); hi = bmesh.new(); bt = bmesh.new()
    for sx in (1, -1):
        g = sisi(0, sx); a, b = (np.array(q) for q in S9([(935,205),(735,75)], .190)); d = (b-a)/np.linalg.norm(b-a); n = np.array([-d[1], d[0]]); n = n if n[1] > 0 else -n; l = np.linalg.norm(b-a); X = lambda u, v, k=0.: g(*(a+d*u+n*v), k)
        cor(hi, X, arah(bulat([(.004, -.0170), (l*.86, -.0150), (l*.98, -.006), (l*.98, .008), (l*.86, .0165), (.004, .0150)], [.004, .010, .008, .008, .010, .004], 5)), (), .1720, .1840, .003, .003)
        cor(al, X, arah(bulat([(-.006, -.0190), (l*.88, -.0175), (l+.004, -.008), (l+.004, .010), (l*.88, .0190), (-.006, .0170)], [.005, .012, .010, .010, .012, .005], 5)), (), .1840, .1900, .001, .0035)
        for i in range(7):
            for j in (-1, 0, 1): u = .010+i*(l-.026)/6; add_box(al, X(u, j*.0088, .1903), (.0030, .0070, .0070), (math.radians(45), 0, 0), bev=.0012)
        p = S9([(960,215)], .190)[0]; cor(hi, g, arah(bulat([(p[0]-.026, p[1]-.018), (p[0]+.016, p[1]-.018), (p[0]+.018, p[1]+.020), (p[0]-.020, p[1]+.030)], .005, 4)), (), .1300, .1700, .002, .002); putar(bt, g(p[0], p[1]-.016, .180), Vector((0, 0, 1)), [(0, .0052), (.0320, .0052), (.0330, .0074), (.0370, .0070)], 24)
    new_obj('Pijakan', al, 'Satin_Hitam', sharp_angle=34); new_obj('Pijakan_Panel', hi, 'Satin_Hitam', sharp_angle=36); new_obj('Pijakan_Baut', bt, 'Baut_Seng', sharp_angle=30)
def standar():
    """Standar tengah terlipat: poros di bawah mesin, dua kaki ke belakang, tuas injak kiri; standar samping kiri."""
    hi = bmesh.new(); bt = bmesh.new(); q = lambda a, b, x: B(x, *S9([(a, b)], x)[0]); p0 = q(690,688,.095); k0 = q(150,790,.150)
    for sx in (1, -1): m = Vector((sx, 1, 1)); add_tube(hi, catmull([p0*m, (p0*.55+k0*.45)*m+Vector((0, 0, -.004)), k0*m], 6), ellipse_2d(.0098, .0098, 18)); putar(hi, k0*m-Vector((sx*.012, 0, .004)), Vector((sx, 0, 0)), [(0, .0125), (.030, .0125)], 24); add_box(hi, k0*m+Vector((0, 0, -.0095)), (.034, .032, .0060), (0, 0, 0), bev=.002); baut(bt, p0*m+Vector((sx*.022, 0, 0)), Vector((sx, 0, 0)), .0080, .0060, 'hex'); putar(hi, p0*m, Vector((sx, 0, 0)), [(0, .0190), (.0210, .0180)], 28)
    add_cyl(hi, p0*Vector((-1, 1, 1)), p0, .0125, seg=24); s0 = HALF(p0); add_box(hi, B(0, s0-.006, p0.z+.018), (.120, .036, .040), (0, 0, 0), bev=.008)
    R = lambda i, j, x: B(-x, *L([(i, j)], x)[0]); add_tube(hi, catmull([R(318,1425,.2160), R(322,1450,.2170), R(345,1505,.2150), R(385,1545,.2050), R(450,1570,.1980), R(520,1590,.1960)], 7), ellipse_2d(.0066, .0066, 16)); cor(hi, f, arah(bulat(L([(500,1600),(560,1572),(600,1560),(606,1575),(560,1618),(512,1625)], .190), .003, 3)), (), .1750, .2020, .002, .002)
    # standar samping
    x0 = .150; y = lambda i, j, x=x0: B(-x, *baca('L1', (i, j), x)); s, z = .640, .174; cor(hi, f, bulat([(s-.018, z-.022), (s+.018, z-.022), (s+.022, z+.016), (s-.022, z+.016)], .005, 4), (), .1240, .1300, .0015, .0015); putar(bt, f(s, z, .130), KI, [(0, .0086), (.0022, .0086), (.0024, .0080)], 32); baut(bt, f(s, z, .132), KI, .0062, .0058, 'hex')
    add_tube(hi, catmull([B(-.137, s, z-.006), B(-.140, s+.060, z-.012), B(-.143, s+.150, z-.012), B(-.146, s+.195, z-.004), B(-.148, s+.215, z+.004)], 8), ellipse_2d(.0062, .0062, 18)); cor(hi, f, bulat([(s+.150, z-.016), (s+.200, z-.016), (s+.224, z+.004), (s+.214, z+.012), (s+.165, z-.004)], .004, 4), (), .1420, .1500, .0010, .0012); pegas(bt, B(-.144, s+.012, z+.010), B(-.144, s+.085, z-.002), .0052, .0010, 17, seg=12, m=7)
    new_obj('Standar', hi, 'Satin_Hitam', sharp_angle=34); new_obj('Standar_Baut', bt, 'Baut_Seng', sharp_angle=30)
def HALF(v):
    from .common import HALF_WB
    return HALF_WB-v.y
def bangun(): saringan(); cvt(); gir(); inti(); knalpot(); pijakan(); standar()
