"""Roda 12 inci lima palang, cakram, garpu, kaliper, spakbor depan. Ukuran dari foto S, R, G."""
import math
import bmesh, numpy as np
from mathutils import Matrix, Vector
from . import common
from .common import B, new_obj, add_tube, add_cyl, lathe_uv, ellipse_2d, rounded_rect_2d, catmull, R_F, R_R, W_F, W_R, WB
from .alat import pelat, bulat, lingkar, lonjong, baut, putar, rangka3, pegas, klem
from .bantu import baca, sisi, cor, px
from .panel import tri
from .ban import ban
from .permukaan import Kulit, panel
TN = math.tan(math.radians(26.32)); LG = lambda z: .033+(z-R_F)*TN             # garis sumbu garpu
def velg(nama, ob, fase, r_dalam):
    P = lambda r, g: (math.cos(math.radians(g))*r, math.sin(math.radians(g))*r); X = lambda u, v, n=0.: Vector((n, u, v)); bm = bmesh.new()
    h = [(.1520, .0300), (.1570, .0345), (.1600, .0362), (.1648, .0366), (.1655, .0374), (.1650, .0386), (.1612, .0392), (.1580, .0376), (.1556, .0338), (.1520, .0312), (.1494, .0300), (.1482, .0272), (.1468, .0268), (.1445, .0262), (.1405, .0212), (.1378, .0150), (.1372, .0100)]
    lathe_uv(bm, [(.1500, 0)]+h+[(.1370, 0)]+[(r, -x) for r, x in h[::-1]]+[(.1500, 0)], seg=144, uv_mode='side'); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    w = .0192; sd = lambda r: math.degrees(math.asin(w/r)); jd = []; bt = []
    for k in range(5):                                  # jendela di antara palang
        c = fase+36+72*k; a1 = 36-sd(.1375)-1.2; a0 = max(3., 36-sd(r_dalam)); q = [P(.1376, c-a1*.0+a) for a in (-a1, -a1*.42, 0, a1*.42, a1)]+[P(r_dalam, c+a) for a in (a0, -a0)]
        jd.append(bulat(q, [.0185, .02, .02, .02, .0185, .011, .011], 7))
    stad = lambda k, r0, r1, l: (lambda g: [(P((r0+r1)/2, g)[0]+x*math.cos(math.radians(g))-y*math.sin(math.radians(g)), P((r0+r1)/2, g)[1]+x*math.sin(math.radians(g))+y*math.cos(math.radians(g))) for x, y in bulat([(-(r1-r0)/2, -l), ((r1-r0)/2, -l), ((r1-r0)/2, l), (-(r1-r0)/2, l)], l*.92, 9)])(fase+72*k)
    luar = lingkar(0, 0, .1460, 180); r2 = max(.056, r_dalam+.004)
    cor(bm, X, luar, jd, -.0098, .0150, 0, .0048, 5); ko = [stad(k, r2, .1305, .0108) for k in range(5)]; cor(bm, lambda u, v, n=0.: X(u, v, -n), luar, jd+ko, .0098, .0150, 0, .0036, 4)
    for k in range(5): cor(bm, X, stad(k, r2-.004, .1322, .0118), (), .0140, .0182, 0, .0030, 4)
    if r_dalam < .06: pr = [(.014, .046), (.0225, .046), (.0240, .0445), (.0240, .0400), (.0300, .0385), (.0370, .0330), (.0420, .0250), (.0445, .0140), (.0450, 0), (.0445, -.0140), (.0420, -.0260), (.0400, -.0400), (.0360, -.0432), (.014, -.0432)]
    else: pr = [(.014, .052), (.0250, .052), (.0268, .0500), (.0300, .0400), (.0420, .0330), (.0600, .0290), (.0705, .0250), (.0745, .0190), (.0755, 0), (.0755, -.0180), (.0740, -.0340), (.0715, -.0370), (.014, -.0370)]
    lathe_uv(bm, pr+[pr[0]], seg=72, uv_mode='side'); new_obj(nama+'_Pelek', bm, 'Pelek', parent=ob, sharp_angle=36)
    bm = bmesh.new(); a = Vector((0, *P(.1375, fase+36))); u = a.normalized(); add_cyl(bm, a+u*.002, a-u*.010, .0060, seg=16); add_cyl(bm, a-u*.009, a-u*.026+Vector((.008, 0, 0)), .0041, seg=14); add_cyl(bm, a-u*.025+Vector((.0075, 0, 0)), a-u*.032+Vector((.0105, 0, 0)), .0050, seg=14); new_obj(nama+'_Pentil', bm, 'Karet', parent=ob, sharp_angle=40)
def cakram(ob):
    xc, rc = -.0470, .0945; X = lambda u, v, n=0.: Vector((xc-n, -u, v)); P = lambda r, g: (math.cos(math.radians(g))*r, math.sin(math.radians(g))*r); lb = [lingkar(0, 0, .0290, 60)]
    for k in range(12):         # pola terbaca di foto S: tiga lubang bergeser tiap 30 derajat + celah miring
        for r, g in ((.0826, 0), (.0779, 9.8), (.0734, 20)): lb.append(lingkar(*P(r, 88.5+30*k+g), .0040, 18))
        if k % 3 != 1 or True: lb.append(lonjong(*P(.0530, 102+30*k), .0290, .0088, math.radians(102+30*k-57), 7))
    lb = lb[:1]+[h for h in lb[1:]]; bm = bmesh.new(); pelat(bm, X, lingkar(0, 0, rc, 160), lb, -.0018, .0018, .0004); new_obj('Cakram_Dpn', bm, 'Cakram', parent=ob, sharp_angle=24)
    bm = bmesh.new()
    for k in range(4): p = P(.0355, 72+90*k); baut(bm, X(*p, .0018), (-1, 0, 0), .0058, .0048, 'L')
    new_obj('Cakram_Baut', bm, 'Baut_Seng', parent=ob, sharp_angle=30)
    bm = bmesh.new(); putar(bm, (-.0425, 0, 0), (-1, 0, 0), [(0, .0288), (.0085, .0288), (.0095, .0275), (.0095, .0200), (.0060, .0195), (.0060, .0130), (.0240, .0125)], 40); putar(bm, (.0440, 0, 0), (1, 0, 0), [(0, .0230), (.0040, .0230), (.0050, .0215), (.0050, .0140), (.0180, .0135)], 40); new_obj('Naf_Seal', bm, 'Karet', parent=ob, sharp_angle=34)
def garpu():
    tl = common.STEER_INV; par = common.STATE['STEER_EMPTY']; X = .0785; b = lambda x, s, z: tl@B(x, s, z); hi = bmesh.new(); kr = bmesh.new(); st = bmesh.new(); ka = bmesh.new(); al = bmesh.new(); ax = (b(0, LG(.4), .4)-b(0, LG(.2), .2)).normalized(); p = lambda sx, z: b(sx*X, LG(z), z); S8 = lambda P, x=.082: baca('S8', P, x, True)
    for sx in (1, -1):
        z0, z1 = .1845, .4420; L = (p(sx, z1)-p(sx, z0)).length
        putar(hi, p(sx, z0), ax, [(0, .0105), (.0012, .0142), (.0040, .0160), (.0100, .0166), (L*.80, .0166), (L*.815, .0176), (L*.835, .0188), (L*.985, .0192), (L, .0180), (L, .0140)], 48)
        putar(kr, p(sx, z1)-ax*.002, ax, [(0, .0130), (.190, .0130)], 40); putar(ka, p(sx, z1)-ax*.001, ax, [(0, .0172), (.0035, .0165), (.0060, .0142), (.0062, .0131)], 40); putar(hi, p(sx, z1)+ax*.150, ax, [(0, .0135), (0, .0230), (.030, .0230), (.030, .0135)], 32)
        f = sisi(X, sx, tl); q = [(LG(R_F)+.004, R_F-.016), (LG(R_F)+.006, R_F+.026), (.010, R_F+.0195), (-.0125, R_F+.0125), (-.0165, R_F), (-.0125, R_F-.0125), (.004, R_F-.0175)]
        cor(hi, f, bulat(q, [.004, .006, .010, .010, .010, .010, .010], 5), (), -.0145, .0145, .003, .003); putar(st, f(0, R_F, .0145), tl.to_3x3()@Vector((sx, 0, 0)), [(0, .0148), (.0022, .0148), (.0026, .0140)], 32); baut(st, f(0, R_F, .0165), tl.to_3x3()@Vector((sx, 0, 0)), .0098, .0085, 'hex'); putar(st, f(0, R_F, .0230), tl.to_3x3()@Vector((sx, 0, 0)), [(0, .0062), (.0065, .0062), (.0075, .0052)], 24)
    putar(st, b(-.075, 0, R_F), tl.to_3x3()@Vector((1, 0, 0)), [(0, .0062), (.150, .0062)], 24)
    cor(hi, lambda s, z, n=0.: b(s, LG(.545)+n, z), bulat([(-.100, .530), (.100, .530), (.100, .560), (.030, .578), (-.030, .578), (-.100, .560)], .010, 5), (), -.018, .018, .004, .004); putar(hi, b(0, LG(.55)+.004, .545), ax, [(0, .021), (.24, .021), (.241, .0150), (.440, .0150)], 32)      # poros kemudi terus sampai setang
    # braket kaliper + kaliper satu piston (kiri), kontur dibaca dari foto S
    f = sisi(.0560, -1, tl); d = tl.to_3x3()@Vector((-1, 0, 0)); cor(hi, f, bulat(S8([(700,560),(905,425),(985,535),(965,590),(880,610),(800,700),(772,800),(735,800),(690,690)]), .004, 4), (), 0, .0070, .0015, .0015)
    c = S8((880,676), .078); cor(al, f, bulat(S8([(845,600),(1000,590),(1012,640),(940,650),(945,705),(1010,712),(1015,750),(930,755),(860,745),(820,690)], .076), .004, 4), (), .0060, .0270, .003, .004)
    putar(al, f(*c, .012), d, [(0, .0205), (.0190, .0205), (.0215, .0190), (.0220, .0165)], 44); putar(al, f(*c, .0335), d, [(0, .0162), (.0012, .0160), (.0018, .0148)], 44); cor(al, f, [(a, z) for a, z in bulat(S8([(850,640),(935,640),(935,712),(850,712)], .078), .003, 3)], (), -.0300, -.0140, .003, .003)
    cor(al, f, bulat(S8([(930,610),(1008,600),(1014,745),(935,742)], .076), .004, 4), (), -.0260, .0080, .003, .003)
    for q, r in (((955,570), .0072), ((912,778), .0070), ((895,515), .0074), ((755,780), .0076)): s, z = S8(q, .080); putar(al, f(s, z, .0050), d, [(0, r+.0016), (.0120, r+.0014)], 26); baut(st, f(s, z, .0170), d, r*.72, .0056, 'L' if q[1] > 700 or q[1] < 520 else 'hex')
    for q, w in (((1000,600), 1), ((1005,732), 1)): s, z = S8(q, .080); putar(ka, f(s-.012, z, .016), tl.to_3x3()@Vector((0, -1, 0)), [(0, .0070), (.010, .0076), (.014, .0068), (.022, .0072), (.024, .0050)], 20)
    P3 = lambda i, j, x: tl@B(-x, *baca('S8', (i, j), x, True)); s, z = S8((1052,628), .080)
    add_tube(ka, catmull([P3(1005,672,.078), P3(1040,640,.084), P3(1080,590,.085), P3(1065,500,.084), P3(1020,430,.083), P3(985,370,.083), P3(985,320,.084), P3(1010,270,.085), P3(1030,180,.080), P3(1040,60,.072)], 8), ellipse_2d(.0046, .0046, 14)); add_tube(st, [P3(985,690,.078), P3(1022,655,.081)], ellipse_2d(.0062, .0062, 16))
    q = S8((1040,225), .080); cor(hi, f, bulat(S8([(975,250),(1000,175),(1060,150),(1080,190),(1062,250),(1040,310),(1000,310)], .080), .004, 4), (), .008, .0130, .001, .001); baut(st, f(*q, .0130), d, .0066, .0050, 'hex')
    # kabel sensor putaran di kaki kanan
    R1 = lambda i, j, x: tl@B(x, *baca('R1', (i, j), x, True)); cor(hi, sisi(.0560, 1, tl), bulat(baca('R1', [(600,640),(650,640),(664,700),(640,735),(600,725)], .06, True), .005, 4), (), 0, .0080, .002, .002); add_tube(ka, catmull([R1(620,650,.060), R1(585,600,.066), R1(540,545,.066), R1(480,430,.064), R1(400,300,.062), R1(350,200,.060)], 8), ellipse_2d(.0030, .0030, 10))
    for n, m, mt, a in (('Garpu_Tabung', hi, 'Satin_Hitam', 34), ('Garpu_Krom', kr, 'Krom', 40), ('Garpu_Baut', st, 'Baut_Seng', 28), ('Garpu_Karet', ka, 'Karet', 45), ('Kaliper', al, 'Alu_Cor', 32)): new_obj(n, m, mt, parent=par, sharp_angle=a)
def spakbor():
    LP = [(.012,-.1890,.4712),(.034,-.1795,.4709),(.050,-.158,.4705),(.0645,-.105,.4705),(.0765,-.048,.4710),(.0860,.010,.4714),(.0935,.070,.4706),(.1040,.120,.4655),(.1200,.176,.4500)]; TP = [(-.1908,.4722),(-.1845,.4785),(-.1690,.4980),(-.1400,.5270),(-.0950,.5555),(-.0400,.5795),(.0150,.5940),(.0650,.6020),(.1120,.6030)]
    C = []
    for t in (0, .2, .4, .6, .8, 1.):       # 0 tengah atas -> 1 bibir samping
        a = t*math.pi/2; g = math.cos(a)**1.05; w_ = math.sin(a)**.80; C.append([(l[0]*w_, l[1]+(q[0]-l[1])*g, l[2]+(q[1]-l[2])*g**.92) for l, q in zip(LP, TP)])
    k = Kulit(C, simetris=True, ke=(0, 0, 1)); e = np.linspace(0, 1, 50); n = np.ones(50); u = np.linspace(-1, 1, 40)
    kn = np.vstack([np.stack([n, e], 1), np.stack([u[::-1], np.ones(40)], 1)[1:-1], np.stack([-n, e[::-1]], 1), np.stack([u, np.zeros(40)], 1)[1:-1]]); panel('Spakbor_Dpn', k, kn, 'Cat', celah=0, tebal=.0026, r=.0011, tepi=.005, parent=common.STATE['STEER_EMPTY'], lokal=common.STEER_INV)
def bangun():
    a = ban('Wheel_F', R_F, W_F, 18, 'Ban_F', common.STATE['STEER_EMPTY'], common.STEER_INV@Matrix.Translation(B(0, 0, R_F))); velg('Wheel_F', a, 90, .050); cakram(a)
    b = ban('Wheel_R', R_R, W_R, 18, 'Ban_R', None, Matrix.Translation(B(0, WB, R_R))); velg('Wheel_R', b, 100, .0790); garpu(); spakbor()
