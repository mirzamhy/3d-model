"""Mesin eSP 110 pendingin udara, CVT, saringan udara, sokbreker, knalpot, pijakan, standar, penutup bawah.
Garis dibaca langsung dari foto S (kiri) dan R (kanan); kedalaman x dari pasangan foto B+S dan A+R."""
import math
import bmesh, numpy as np
from mathutils import Vector
from .common import B, new_obj, add_tube, add_cyl, add_box, ellipse_2d, rounded_rect_2d, catmull, R_R, WB
from .alat import pelat, bulat, lingkar, baut, putar, rangka3, pegas, klem, karet, _geser
from .bantu import baca, sisi, cor, cekung, foto, teks3d, papan
KI, KN = Vector((-1, 0, 0)), Vector((1, 0, 0))
def saringan():
    f = sisi(0, -1); b = lambda P, x: baca('S9', P, x); hi = bmesh.new(); bt = bmesh.new()
    lu = bulat(b([(425,335),(485,190),(705,105),(960,33),(1035,22),(1082,60),(1105,250),(1152,445),(1120,468),(980,440),(480,405)], .171), [.012,.02,.02,.02,.012,.012,.03,.010,.010,.02,.010], 6)
    cor(hi, f, lu, (), .070, .1640, .006, .0015); cor(hi, f, _geser(lu if _l(lu) else lu[::-1], .0010), (), .1652, .1700, .0010, .0025)
    cekung(hi, lambda a, c, n=0.: f(a, c, .1690+n), bulat(b([(450,338),(500,205),(712,125),(960,55),(1028,48),(1062,85),(1085,255),(1118,425),(980,428),(485,392)], .172), .012, 6), .0160, .0100)
    cekung(hi, lambda a, c, n=0.: f(a, c, .1840+n), bulat(b([(478,392),(484,365),(560,280),(645,222),(718,205),(1035,197),(1062,222),(1092,415),(1070,432),(620,402)], .200), [.006,.010,.03,.03,.02,.014,.012,.012,.010,.02], 7), .0250, .0170, 10)
    cekung(hi, lambda a, c, n=0.: f(a, c, .1838+n), bulat(b([(760,150),(1000,68),(1040,110),(1062,150)], .180), .006, 5), .0045, .0060, 5)
    for q in ((711,135),(1054,73),(1141,482)):
        s, z = b(q, .172); putar(hi, f(s, z, .160), KI, [(0, .0098), (.0150, .0092), (.0160, .0080)], 28); baut(bt, f(s, z, .1758), KI, .0046, .0032, 'plus')
    new_obj('Saringan', hi, 'Plastik', sharp_angle=36); new_obj('Saringan_Baut', bt, 'Satin_Hitam', sharp_angle=30)
    s, z = b((978,372), .2144); s2, z2 = b((1066,362), .2144); a = math.atan2(z2-z, s2-s); X = lambda u, v, n=0.: f(s+u*math.cos(a)-v*math.sin(a), z+u*math.sin(a)+v*math.cos(a), .2094+n); lb = bmesh.new(); cor(lb, X, bulat([(-.0350,-.0105),(.0350,-.0105),(.0350,.0105),(-.0350,.0105)], .002, 3), (), -.0030, .0010, .0002, .0004); new_obj('Lencana_eSP_Dasar', lb, 'Hitam_Kilap', sharp_angle=30); papan('Lencana_eSP', lambda u, v, n=0.: X(u, v, .0012+n), .0680, .0200, 'Lencana_eSP')
def _l(P): return sum(P[i][0]*P[(i+1) % len(P)][1]-P[(i+1) % len(P)][0]*P[i][1] for i in range(len(P))) > 0
def cvt():
    f = sisi(0, -1); al = bmesh.new(); hi = bmesh.new(); bt = bmesh.new(); gl = bmesh.new(); kr = bmesh.new(); b9 = lambda P, x: baca('S9', P, x)
    P = foto('S', [(1290,1202),(1408,1194),(1595,1198),(1640,1204),(1682,1220),(1716,1252),(1724,1278),(1713,1306),(1685,1328),(1601,1350),(1526,1336),(1407,1332),(1332,1332),(1290,1313),(1269,1272),(1269,1228)], .185); P = bulat(P, [.02,.03,.03,.03,.03,.02,.02,.02,.03,.03,.03,.03,.03,.03,.03,.03], 6)
    cor(al, f, P, (), .1000, .1560, .002, .0020); g = lambda a, c, n=0.: f(a, c, .1545+n); cekung(al, g, _geser(P if _l(P) else P[::-1], .0030), .0230, .0150, 8)
    # bidang tengah menonjol dengan bahu miring di atas (rusuk terbaca di S dan B)
    Q = foto('S', [(1478,1240),(1560,1230),(1640,1240),(1695,1258),(1714,1280),(1692,1300),(1560,1318),(1478,1302)], .196); lg = [lingkar(*foto('S', [q], .197)[0], .0098, 28) for q in ((1523,1266),(1701,1278))]
    cekung(al, lambda a, c, n=0.: f(a, c, .1765+n), bulat(Q, .014, 6), .0215, .0190, 7)
    for (a, c) in (foto('S', [q], .197)[0] for q in ((1523,1266),(1701,1278))): putar(al, f(a, c, .1960), KI, [(0, .0118), (.0024, .0112), (.0026, .0096), (.0004, .0090)], 36); putar(gl, f(a, c, .1970), KI, [(0, .0092), (.0008, .0090)], 28); baut(bt, f(a, c, .1972), KI, .0050, .0010, 'L', ring=False)
    s, z = foto('S', [(1626,1277)], .198)[0]; a = -.045; teks3d('CVT_HONDA', 'HONDA', lambda u, v, n=0.: f(s+u*math.cos(a)-v*math.sin(a), z+u*math.sin(a)+v*math.cos(a), .1980+n), .0800, 'Alu_CVT', .0012)
    for q in ((1424,1174),(1503,1175),(1613,1181),(1330,1330),(1420,1340),(1497,1345)):      # kuping baut di tepi
        u, v = foto('S', [q], .165)[0]; putar(al, f(u, v, .1100), KI, [(0, .0088), (.0500, .0084), (.0520, .0074)], 24); m_ = Vector(f(1.13, .250, .1300))-Vector(f(u, v, .1300)); putar(al, f(u, v, .1300), m_.normalized(), [(0, .0060), (.022, .0060)], 16); baut(bt, f(u, v, .1622), KI, .0062, .0052, 'hex')
    # tutup depan hitam + tutup bundar + tiga baut dalam ceruk
    K = bulat(b9([(108,640),(96,700),(105,790),(140,850),(230,890),(455,905),(560,858),(680,775),(686,695),(620,640),(470,560),(440,540),(300,538),(215,565),(150,600)], .181), [.02,.03,.03,.03,.03,.02,.03,.008,.008,.03,.010,.010,.03,.03,.03], 6)
    cor(hi, f, K, (), .1200, .1800, .002, .002); cekung(hi, lambda a, c, n=0.: f(a, c, .1790+n), _geser(K if _l(K) else K[::-1], .0020), .0160, .0120, 8); s, z = b9((480,720), .190); cekung(hi, lambda a, c, n=0.: f(a, c, .1940+n), [(s+math.cos(t)*.052*(1 if math.cos(t) > 0 else 1.1), z+math.sin(t)*.036) for t in np.linspace(0, math.tau, 48, endpoint=False)], .0040, .0080, 6)
    s, z = b9((487,718), .195); putar(hi, f(s, z, .1945), KI, [(0, .0300), (.0050, .0300), (.0052, .0288), (.0044, .0284), (.0062, .0276), (.0070, .0262), (.0070, .0050)], 56)
    for q in ((325,590),(602,728),(223,805)): s, z = b9(q, .185); putar(gl, f(s, z, .1905), KI, [(0, .0108), (.0056, .0108), (.0060, .0100), (.0012, .0092)], 32); baut(bt, f(s, z, .1935), KI, .0058, .0036, 'L')
    # corong isap berkisi
    L = bulat(b9([(262,520),(352,414),(425,414),(437,432),(437,540),(300,545)], .165), .005, 4); D = bulat(b9([(322,508),(398,440),(424,440),(424,512)], .165), .004, 4); cor(hi, f, L, [D], .1200, .1680, .002, .002); pelat(gl, f, D, (), .1500, .1520, .0002)
    for y in (452, 470, 488, 503): (s0, z0), (s1, z1) = b9((390-(y-440)*1.0, y), .165), b9((424, y), .165); add_tube(hi, [f(s0-.004, z0, .161), f(s1+.002, z1, .161)], rounded_rect_2d(.0100, .0032, .001, 2))
    cor(hi, f, bulat(b9([(430,430),(1180,500),(1190,600),(900,575),(450,560)], .13), .008, 4), (), .0800, .1480, .002, .003)      # bak engkol hitam di antara
    for q in ((457,450),(937,483)): s, z = b9(q, .150); putar(hi, f(s, z, .1300), KI, [(0, .0105), (.0200, .0098)], 24); baut(bt, f(s, z, .1500), KI, .0062, .0040, 'hex')
    for n, m, mt, a in (('CVT', al, 'Alu_CVT', 40), ('CVT_Hitam', hi, 'Plastik', 38), ('CVT_Baut', bt, 'Baut_Seng', 30), ('CVT_Gelap', gl, 'Gelap', 40)): new_obj(n, m, mt, sharp_angle=a)
def gir():
    """Rumah gir akhir, panel rem tromol, tuas dan kabel rem, sokbreker."""
    f = sisi(0, -1); al = bmesh.new(); hi = bmesh.new(); bt = bmesh.new(); ka = bmesh.new(); bx = lambda P, x: baca('SA', P, x)
    cor(al, f, bulat(bx([(660,250),(715,270),(765,300),(790,345),(800,400),(775,450),(735,490),(690,500),(640,470),(630,330)], .088), .012, 5), (), .0480, .0800, .003, .006); cekung(al, lambda a, c, n=0.: f(a, c, .0790+n), bulat(bx([(690,300),(745,315),(775,360),(780,405),(745,460),(700,470)], .092), .012, 5), .0140, .0120, 6)
    for q in ((745,317),(785,397),(754,425),(735,475),(722,322)): s, z = bx(q, .090); putar(al, f(s, z, .0600), KI, [(0, .0100), (.0230, .0092), (.0245, .0080)], 24); baut(bt, f(s, z, .0845), KI, .0062, .0050, 'hex')
    putar(al, B(-.0385, WB, R_R), KI, [(0, .0715), (.0100, .0715), (.0140, .0680), (.0160, .0500), (.0220, .0420), (.0300, .0400)], 64)
    for k in range(5): g = math.radians(40+72*k); add_tube(al, [B(-.0560, WB+math.cos(g)*.030, R_R+math.sin(g)*.030), B(-.0520, WB+math.cos(g)*.066, R_R+math.sin(g)*.066)], ellipse_2d(.0040, .0034, 10))
    # dudukan sok
    s0, z0 = 1.2560, .3440; cor(al, f, bulat([(1.205,.300),(1.232,.372),(1.246,.362),(1.262,.355),(1.285,.305),(1.292,.270),(1.215,.270)], .008, 5), (), .0900, .1040, .003, .003)
    q = foto('S', [(1624, 980)], .113)[0]; m = (.640-z0)/(q[1]-z0); a, b = B(-.1130, s0, z0), B(-.1130, s0+(q[0]-s0)*m, .640); d = (b-a).normalized(); L = (b-a).length; p = lambda t: a+(b-a)*t; kb = bmesh.new(); pg = bmesh.new()
    putar(al, p(.045), d, [(0, .0120), (.006, .0170), (.034, .0185), (.038, .0225), (.046, .0225), (.050, .0190), (.060, .0185)], 36); putar(hi, p(.235), d, [(0, .0190), (.0015, .0285), (.0070, .0296), (.0085, .0285), (.0085, .0180)], 40); putar(hi, p(.22), d, [(0, .0150), (L*.40, .0150)], 28); putar(kb, p(.55), d, [(0, .0060), (L*.40, .0060)], 20)
    pegas(pg, p(.258), p(.900), .0245, .0044, 9.0); putar(hi, p(.900), d, [(0, .0295), (.006, .0295), (.010, .0190), (.030, .0150)], 36); putar(al, a-KI*-.0150, KI*-1, [(0, .0150), (.030, .0150)], 30); putar(ka, a+KI*.0165, -KI, [(0, .0112), (.033, .0112)], 26); baut(bt, a+KI*.0165, KI, .0086, .0066, 'hex')
    # tuas rem + kabel + pegas balik
    cor(al, f, bulat(bx([(742,462),(760,440),(790,440),(790,480),(808,528),(806,548),(786,552),(774,530),(764,480)], .066), .004, 4), (), .0560, .0640, .0015, .0015); s, z = bx((795,534), .066); putar(bt, f(s, z, .0530), KI, [(0, .0074), (.0160, .0074), (.0168, .0064)], 24); s1, z1 = bx((768,458), .066); putar(bt, f(s1, z1, .0540), KI, [(0, .0088), (.0130, .0088)], 24)
    R = lambda i, j, x: B(-x, *bx((i, j), x)); add_tube(bt, [R(826,535,.0600), R(690,531,.0600)], ellipse_2d(.0024, .0024, 8)); karet(ka, R(702,531,.060), R(632,530,.060), .0058, 9, 18); add_tube(ka, catmull([R(632,530,.060), R(560,540,.064), R(440,552,.075), R(260,552,.085), R(130,545,.090), R(60,490,.095), R(10,455,.100), R(-60,430,.110)], 7), ellipse_2d(.0046, .0046, 12)); baut(bt, R(818,535,.0600)-KI*0, B(0, 1, 0)-B(0, 0, 0), .0060, .0080, 'hex'); pegas(bt, R(760,488,.068), R(700,492,.074), .0042, .0008, 9, seg=10, m=6)
    cor(hi, f, bulat(bx([(690,225),(745,165),(800,178),(806,235),(765,290),(752,305),(712,298)], .080), .005, 4), (), .0520, .0640, .003, .003); s, z = bx((737,287), .092); baut(bt, f(s, z, .0640), KI, .0056, .0040, 'hex')
    for n, m, mt, g in (('Gir_Cor', al, 'Alu_Cor', 34), ('Gir_Hitam', hi, 'Satin_Hitam', 34), ('Gir_Baut', bt, 'Baut_Seng', 30), ('Gir_Karet', ka, 'Karet', 45), ('Sok_Per', pg, 'Pegas', 60), ('Sok_Krom', kb, 'Krom', 40)): new_obj(n, m, mt, sharp_angle=g)
def inti():
    """Bak engkol, silinder bersirip miring ke depan, kepala silinder, kipas berkisi sarang lebah."""
    al = bmesh.new(); hi = bmesh.new(); bt = bmesh.new(); gl = bmesh.new(); ka = bmesh.new(); f = sisi(0, 1); C = (.9104, .2687)
    add_box(al, B(.005, .930, .262), (.170, .150, .140), (0, 0, 0), bev=.020); add_box(al, B(-.0890, 1.060, .250), (.046, .190, .110), (0, 0, 0), bev=.008)      # rumah transmisi di kiri, bebas dari ban (setengah lebar 55 mm)
    a, e = B(0, .870, .262), B(0, .700, .300); d = (e-a).normalized(); u = Vector((1, 0, 0)); v = d.cross(u); v = v if v.z > 0 else -v
    for i in range(9): g = .058+.003*(i % 2); pelat(al, rangka3(a+d*(.014+i*.0108), u, v, d), bulat([(-g, -.050), (g, -.050), (g, .050), (-g, .050)], .012, 5), (), 0, .0034, .0008)
    putar(al, a, d, [(0, .046), (.112, .046)], 36); q = rangka3(a+d*.112, u, v, d); pelat(al, q, bulat([(-.060, -.054), (.060, -.054), (.060, .054), (-.060, .054)], .012, 5), (), 0, .036, .0030); pelat(hi, q, bulat([(-.052, -.044), (.052, -.044), (.052, .044), (-.052, .044)], .014, 5), (), .0365, .0600, .0070)
    for x in (-.046, .046):
        for y in (-.036, .036): baut(bt, q(x, y, .0560), d, .0046, .0040, 'hex')
    putar(hi, q(.062, .010, .018), KN, [(0, .0100), (.012, .0100), (.013, .0075), (.030, .0072), (.032, .0050)], 20); add_tube(ka, catmull([q(.094, .010, .018), B(.110, .790, .330), B(.080, .860, .380), B(.040, .930, .400)], 8), ellipse_2d(.0036, .0036, 10))
    # rumah kipas: kerucut hitam, cincin mulut, kisi heksagon, baling-baling di belakangnya
    c = lambda n: f(*C, n); co = baca('R3', (482,715), .145); putar(hi, f(*co, .0850), KN, [(0, .0700), (.0420, .0695), (.0560, .0660), (.0620, .0600), (.0620, .0540)], 72, False); putar(hi, c(.0950), KN, [(0, .0590), (.0640, .0580), (.0690, .0560), (.0705, .0535), (.0695, .0512), (.0590, .0505), (.0010, .0505)], 72)
    R = .0505; H = []; sx, sz = .0182, .0112; w = .0010
    for i in range(-4, 5):
        for j in range(-6, 7):
            x, z = i*sx*.76, (j+(i % 2)*.5)*sz
            if math.hypot(x, z) > R-.0035: continue
            h = [(-sx/2+w, 0), (-sx*.26+w*.5, -sz/2+w), (sx*.26-w*.5, -sz/2+w), (sx/2-w, 0), (sx*.26-w*.5, sz/2-w), (-sx*.26+w*.5, sz/2-w)]; o = []
            for p, r in h: k = math.hypot(x+p, z+r); m = min(1, (R-.0012)/k); o.append((C[0]+(x+p)*m, C[1]+(z+r)*m))
            H.append(o)
    pelat(hi, f, lingkar(*C, R+.0005, 72), H, .1560, .1602, .0003); putar(gl, c(.1000), KN, [(0, .0505), (.0010, .0505)], 48); putar(al, c(.1010), KN, [(0, .0300), (.010, .0290), (.016, .0140), (.022, .0130)], 40)
    for k in range(16):
        g = k*math.tau/16; P = [c(.1010+.0*t)+Vector((0, -math.cos(g+t*.55)*(.018+t*.031), math.sin(g+t*.55)*(.018+t*.031))) for t in np.linspace(0, 1, 6)]; add_tube(al, [x+KN*.018 for x in P], rounded_rect_2d(.0024, .0300, .0008, 2), up_hint=KN)
    # gantungan mesin perak + lengan
    b3 = lambda P, x: baca('R3', P, x); cor(al, f, bulat(b3([(280,318),(330,312),(425,425),(365,470),(360,492),(330,535),(280,605),(240,585),(290,520),(262,490),(350,470),(292,350)], .115), .005, 4), (), .0850, .1080, .003, .003); s, z = b3((320,340), .115); baut(bt, f(s, z, .1080), KN, .0070, .0050, 'hex')
    s, z = b3((372,447), .115); putar(hi, f(s, z, .100), KN, [(0, .0110), (.0160, .0104)], 24)
    putar(bt, B(.0490, WB, R_R), KN, [(0, .0150), (.0030, .0150)], 28); baut(bt, B(.0520, WB, R_R), KN, .0115, .0100, 'hex'); putar(bt, B(.0620, WB, R_R), KN, [(0, .0070), (.008, .0070)], 20)
    for n, m, mt, g in (('Mesin_Cor', al, 'Alu_Cor', 34), ('Mesin_Hitam', hi, 'Plastik', 34), ('Mesin_Baut', bt, 'Baut_Seng', 30), ('Mesin_Gelap', gl, 'Gelap', 40), ('Mesin_Selang', ka, 'Karet', 50)): new_obj(n, m, mt, sharp_angle=g)
def knalpot():
    f = sisi(0, 1); b = lambda P, x: baca('R2', P, x); hi = bmesh.new(); bt = bmesh.new(); st = bmesh.new()
    P = bulat(b([(246,395),(262,360),(330,322),(480,275),(565,282),(700,322),(850,382),(935,432),(985,520),(1012,622),(1060,665),(1050,712),(960,772),(830,735),(640,668),(345,538),(268,462)], .185), [.010,.012,.03,.03,.03,.03,.03,.03,.03,.02,.010,.012,.014,.03,.03,.02,.02], 6)
    X = lambda a, c, n=0.: f(a, c, .1600-n); cekung(hi, X, P, .0420, .0400, 9); cor(hi, f, P, (), .1595, .1660, 0, 0)
    Q = bulat(b([(246,395),(262,360),(330,322),(480,275),(565,282),(700,322),(850,382),(935,432),(985,520),(1006,640),(985,672),(880,668),(640,600),(345,498),(268,455)], .200), [.010,.012,.03,.03,.03,.03,.03,.03,.03,.012,.012,.03,.03,.03,.02], 6); cekung(hi, lambda a, c, n=0.: f(a, c, .1655+n), Q, .0500, .0420, 12)
    # ceruk hiasan di sekitar baut belakang
    D = bulat(b([(302,392),(330,350),(470,310),(560,322),(620,400),(692,505),(668,540),(600,528),(480,480),(345,430)], .213), .012, 6); cekung(hi, lambda a, c, n=0.: f(a, c, .2120+n), D, .0046, .0120, 6)
    for q, x in (((446,372), .2160), ((908,557), .2165)):
        s, z = b(q, x); putar(hi, f(s, z, x-.0120), KN, [(0, .0165), (.0128, .0148), (.0142, .0138), (.0134, .0122), (.0060, .0110)], 40); baut(bt, f(s, z, x-.0050), KN, .0078, .0050, 'L')
    Y = sisi(0, 1); cor(hi, Y, bulat(b([(900,428),(1130,360),(1172,380),(1175,418),(1120,448),(1010,492),(960,560),(930,500)], .141), [.01,.014,.014,.014,.03,.02,.01,.01], 6), (), .1220, .1390, .003, .004); s, z = b((1145,400), .141); putar(hi, f(s, z, .100), KN, [(0, .0165), (.0420, .0165), (.0435, .0150)], 36); baut(st, f(s, z, .1430), KN, .0088, .0056, 'hex')
    s, z = b((1040,690), .175); add_tube(hi, catmull([B(.172, s, z), B(.165, s-.030, z-.010), B(.150, .955, .1850), B(.128, .880, .1700), B(.095, .800, .1660), B(.060, .740, .1760), B(.030, .700, .2050), B(.012, .688, .2450)], 9), ellipse_2d(.0140, .0140, 22)); putar(hi, B(.168, s-.012, z-.003), B(0, -1, -.33)-B(0, 0, 0), [(0, .0215), (.020, .0205), (.026, .0150)], 32); putar(st, B(.012, .689, .232), Vector((0, 0, 1)), [(0, .0240), (.006, .0240)], 28)
    new_obj('Knalpot', hi, 'Satin_Hitam', sharp_angle=36); new_obj('Knalpot_Baut', bt, 'Krom', sharp_angle=30); new_obj('Knalpot_Mur', st, 'Baut_Seng', sharp_angle=30)
def pijakan():
    al = bmesh.new(); hi = bmesh.new(); bt = bmesh.new()
    for sx, win, lu, lb, pn, xa, xb in ((1, 'R3', [(362,190),(376,182),(432,190),(472,215),(560,328),(574,365),(575,408),(616,505),(572,530),(522,412),(482,388),(438,350),(372,225)], [(388,222),(426,224),(512,360),(498,373),(468,352)], [(200,70),(345,72),(412,105),(470,185),(555,292),(645,430),(690,500),(640,515),(578,545),(520,470),(440,395),(300,215)], .2215, .2200),
                                        (-1, 'S9', [(420,205),(405,200),(345,215),(312,240),(225,350),(228,395),(188,480),(222,496),(270,410),(330,382),(362,340),(415,230)], [(396,235),(372,235),(282,360),(300,368),(330,340)], [(652,40),(560,55),(440,80),(355,125),(290,210),(210,320),(120,478),(170,495),(210,520),(300,470),(420,330),(560,110)], .2190, .2060)):
        f = sisi(0, sx); (s0, z0), (s1, z1) = baca(win, lu[1], .22), baca(win, lu[7], .21); X = lambda a, c, n=0.: f(a, c, xb+(xa-xb)*max(0, min(1, (c-z1)/(z0-z1)))+n); r = [.004]*len(lu)
        cor(al, X, bulat(baca(win, lu, .220), .0045, 4), [bulat(baca(win, lb, .220), .003, 4)], -.0070, .0045, .0020, .0026); P = bulat(baca(win, pn, .205), .006, 4); cor(hi, f, P, (), .1750, .1985, .002, .003)
        q = baca(win, (555,455) if sx > 0 else (232,430), .212); add_tube(al, [X(q[0], q[1], -.004), X(q[0], q[1], .0052)], rounded_rect_2d(.018, .010, .003, 3)); q = baca(win, (600,512) if sx > 0 else (210,480), .205); putar(hi, f(q[0], q[1], .185), Vector((sx, 0, 0)), [(0, .0125), (.0230, .0120), (.0245, .0105)], 28); baut(bt, f(q[0], q[1], .2095), Vector((sx, 0, 0)), .0062, .0040, 'hex')
    new_obj('Pijakan', al, 'Perak', sharp_angle=34); new_obj('Pijakan_Panel', hi, 'Plastik', sharp_angle=36); new_obj('Pijakan_Baut', bt, 'Baut_Seng', sharp_angle=30)
def standar():
    hi = bmesh.new(); bt = bmesh.new(); ka = bmesh.new(); R = lambda i, j, x: B(-x, *baca('SA', (i, j), x)); r2 = lambda i, j, x: B(x, *baca('R2', (i, j), x))
    p, q = r2(1188,795,.098), r2(845,893,.150); m = Vector((-1, 1, 1)); 
    for sx in (1, -1): k = Vector((sx, 1, 1)); add_tube(hi, catmull([p*k, (p*.55+q*.45)*k, q*k], 6), ellipse_2d(.0098, .0098, 18)); putar(hi, q*k-Vector((sx*.012, 0, .004)), Vector((sx, .0, 0)), [(0, .0125), (.030, .0125)], 24); add_box(hi, q*k+Vector((0, 0, -.0095)), (.034, .032, .0060), (0, 0, 0), bev=.002); baut(bt, p*k+Vector((sx*.010, 0, 0)), Vector((sx, 0, 0)), .0080, .0060, 'hex')
    add_cyl(hi, p*Vector((-1, 1, 1)), p, .0125, seg=24); add_box(hi, B(0, .985, .200), (.120, .050, .040), (0, 0, 0), bev=.008)
    add_tube(hi, catmull([R(395,598,.118), R(430,575,.150), R(452,520,.178), R(478,450,.204), R(505,408,.210)], 7), ellipse_2d(.0066, .0066, 16)); add_tube(hi, [R(466,462,.204), R(492,424,.211), R(516,398,.212)], rounded_rect_2d(.020, .0090, .003, 3))
    cor(hi, sisi(0, -1), bulat(baca('SA', [(245,545),(420,575),(545,612),(542,640),(500,640),(390,600),(230,570)], .125), .005, 4), (), .1180, .1300, .003, .003); add_box(hi, R(528,622,.142), (.040, .024, .0065), (0, 0, 0), bev=.002); baut(bt, R(42,520,.105), KI, .0085, .0070, 'hex'); add_tube(hi, [R(42,520,.100), R(250,556,.122)], rounded_rect_2d(.022, .0110, .003, 3))
    pegas(bt, R(200,520,.128), R(335,565,.134), .0058, .0013, 13, seg=10, m=6); new_obj('Standar', hi, 'Satin_Hitam', sharp_angle=34); new_obj('Standar_Baut', bt, 'Baut_Seng', sharp_angle=30)
def standar_samping():
    """Standar samping terlipat di bawah dek kiri: dudukan pelat, baut poros, kaki pipa, pegas (jendela SC)."""
    hi = bmesh.new(); bt = bmesh.new(); x0 = .132; b = lambda q, x=x0: baca('SC', q, x); R = lambda i, j, x=x0: B(-x, *b((i, j), x)); f = sisi(0, -1)
    cor(hi, f, bulat(b([(478,262),(600,262),(618,345),(585,385),(500,392),(466,360)]), .005, 4), (), x0-.006, x0, .0015, .0015); cor(hi, f, bulat(b([(486,300),(520,262),(575,268),(606,318),(585,350),(520,356)]), .006, 4), (), x0, x0+.0050, .0015, .002)
    s, z = b((545,313)); putar(bt, f(s, z, x0+.004), KI, [(0, .0086), (.0022, .0086), (.0024, .0080)], 32); baut(bt, f(s, z, x0+.0060), KI, .0062, .0058, 'hex')
    add_tube(hi, catmull([R(560,330,x0+.006), R(615,347,x0+.008), R(760,346,x0+.010), R(930,342,x0+.012), R(985,318,x0+.012), R(1025,280,x0+.012)], 8), ellipse_2d(.0056, .0056, 18)); cor(hi, f, bulat(b([(862,306),(900,268),(960,262),(1010,276),(985,306),(930,326),(868,316)]), .004, 4), (), x0+.006, x0+.0095, .0010, .0012)
    pegas(bt, R(588,282,x0+.010), R(716,286,x0+.010), .0052, .0010, 17, seg=12, m=7); [add_tube(bt, catmull(P, 6), ellipse_2d(.0010, .0010, 8)) for P in ([R(498,270,x0+.004), R(504,280,x0+.009), R(530,278,x0+.010), R(560,258,x0+.010), R(590,264,x0+.010)], [R(714,280,x0+.010), R(728,264,x0+.010), R(748,264,x0+.010), R(758,280,x0+.010), R(745,292,x0+.010), R(728,288,x0+.008), R(722,276,x0+.006)])]
    add_tube(hi, [R(752,288,x0+.004), R(772,330,x0+.006)], ellipse_2d(.0030, .0030, 10)); new_obj('Standar_Samping', hi, 'Satin_Hitam', sharp_angle=34); new_obj('Standar_Samping_Pegas', bt, 'Baut_Seng', sharp_angle=40)
def bawah():
    """Penutup kolong hitam: kulit bawah di depan sampai dudukan standar, lalu pelat belakang yang menyempit."""
    b = lambda q, x=.12: baca('SC', q, x); (sa, za), (sb, zb), (sc, zc), (sd, zd), (se, ze) = b([(0,393),(330,388),(452,407),(770,420),(820,358)])
    S = [(.2500,.345,.300,.118),(.2560,.325,.235,.128),(.2780,.290,.182,.140),(.310,.272,.160,.148),(.360,.262,za+.002,.152),(sa,.256,za,.154),(sb,.256,zb,.152),(sc-.004,.258,zc,.146),(sc+.006,.258,zc+.004,.118),(.5*sc+.5*sd,.258,.5*zc+.5*zd+.001,.112),(sd-.010,.258,zd,.106),(sd,.258,zd+.003,.102),(se,.262,ze,.094),(se+.028,.262,.225,.086)]
    bm = bmesh.new(); R = []
    for s, zt, z0, w in S:
        h = zt-z0; P = [(-w, zt), (-w, z0+h*.40), (-w*.985, z0+h*.20), (-w*.93, z0+h*.07), (-w*.82, z0), (-w*.4, z0-.0005), (0, z0-.0005)]; P += [(-x, z) for x, z in P[:-1]][::-1]; R.append([bm.verts.new(B(x, s, z)) for x, z in P])
    n = len(R[0])
    for a, c in zip(R, R[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i+1) % n], c[(i+1) % n], c[i]))
    bm.faces.new(R[0]); bm.faces.new(R[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for s in (.44, .52, .60):          # rusuk melintang
        add_tube(bm, [B(-.105, s, za+.0004), B(.105, s, za+.0004)], rounded_rect_2d(.006, .004, .001, 2))
    new_obj('Penutup_Bawah', bm, 'Plastik', sharp_angle=40)
def bangun(): saringan(); cvt(); gir(); inti(); knalpot(); pijakan(); standar(); standar_samping(); bawah()
