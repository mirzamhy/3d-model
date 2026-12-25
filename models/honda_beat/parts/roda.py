"""Roda 14 inci empat batang Y, cakram, garpu, kaliper, spakbor depan. Ukuran dari foto S, R, G."""
import math
import bmesh, numpy as np
from mathutils import Matrix, Vector
from . import common
from .common import B, new_obj, add_tube, add_cyl, lathe_uv, ellipse_2d, rounded_rect_2d, catmull, R_F, R_R, W_F, W_R, WB, RIM_R
from .alat import pelat, bulat, lingkar, lonjong, baut, putar, rangka3, pegas, klem
from .bantu import baca, sisi, cor, px
from .panel import tri
from .ban import ban
from .permukaan import Kulit, panel
TN = math.tan(common.CASTER); LG = lambda z: .033+(z-R_F)*TN             # garis sumbu garpu
def velg(nama, ob, fase, blk=False):
    """Velg 14 inci empat batang Y (delapan cabang). Sudut dan jari-jari dibaca dari foto S5 dan S7."""
    P = lambda r, g: (math.cos(math.radians(g))*r, math.sin(math.radians(g))*r); X = lambda u, v, n=0.: Vector((n, u, v)); bm = bmesh.new(); k_ = RIM_R-.1524; hw = .0262 if blk else .0232
    h = [(.1520, .0300), (.1570, .0345), (.1600, .0362), (.1648, .0366), (.1655, .0374), (.1650, .0386), (.1612, .0392), (.1580, .0376), (.1556, .0338), (.1520, .0312), (.1494, .0300), (.1482, .0272), (.1468, .0268), (.1445, .0262), (.1405, .0212), (.1378, .0150), (.1372, .0100)]; h = [(r+k_, x*hw/.0300) for r, x in h]; r0 = .1370+k_
    lathe_uv(bm, [(.1500+k_, 0)]+h+[(r0, 0)]+[(r, -x) for r, x in h[::-1]]+[(.1500+k_, 0)], seg=160, uv_mode='side'); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ra, jd, rg = r0+.0010, [], []; hub = .0560 if not blk else .0580
    for k in range(4):
        c = fase+90*k; m = c+45
        jd.append(bulat([P(ra, c+g) for g in (-20.5, -10, 0, 10, 20.5)]+[P(.0790, c+4.5), P(.0790, c-4.5)], [.016, .02, .02, .02, .016, .0065, .0065], 7))
        jd.append(bulat([P(ra, m+g) for g in (-18.2, -9, 0, 9, 18.2)]+[P(.0800, m+33.4), P(.0650, m+31.0), P(hub, m+16), P(hub, m-16), P(.0650, m-31.0), P(.0800, m-33.4)], [.015, .02, .02, .02, .015, .012, .010, .016, .016, .010, .012], 7))
        for sg in (1, -1):              # alur di muka tiap cabang
            a_, b_ = np.array(P(.0930, c+sg*8.2)), np.array(P(r0-.004, c+sg*23.6)); d = (b_-a_)/np.linalg.norm(b_-a_); n = np.array([-d[1], d[0]]); rg.append(bulat([tuple(a_-n*.0022), tuple(b_-n*.0030), tuple(b_+n*.0030), tuple(a_+n*.0022)], .0020, 4))
    luar = lingkar(0, 0, r0+.0085, 200); t = .0118
    cor(bm, X, luar, jd, -.0085, t, 0, .0042, 5); cor(bm, lambda u, v, n=0.: X(u, v, -n), luar, jd, .0085, t, 0, .0042, 5)
    for q in rg:
        for s_ in (1, -1): cor(bm, lambda u, v, n=0., s_=s_: X(u, v, s_*n), q, (), .0105, .0142, 0, .0020, 3)
    if not blk: pr = [(.014, .046), (.0225, .046), (.0240, .0445), (.0240, .0400), (.0300, .0385), (.0400, .0320), (.0480, .0240), (.0520, .0150), (.0530, 0), (.0520, -.0150), (.0450, -.0260), (.0400, -.0400), (.0360, -.0432), (.014, -.0432)]
    else: pr = [(.014, .048), (.0250, .048), (.0268, .0460), (.0300, .0380), (.0440, .0310), (.0560, .0230), (.0640, .0170), (.0745, .0140), (.0755, 0), (.0755, -.0180), (.0740, -.0340), (.0715, -.0370), (.014, -.0370)]
    lathe_uv(bm, pr+[pr[0]], seg=80, uv_mode='side'); new_obj(nama+'_Pelek', bm, 'Pelek', parent=ob, sharp_angle=36)
    bm = bmesh.new(); a = Vector((0, *P(r0, fase+45))); u = a.normalized(); add_cyl(bm, a+u*.002, a-u*.010, .0060, seg=16); add_cyl(bm, a-u*.009, a-u*.026+Vector((.008, 0, 0)), .0041, seg=14); add_cyl(bm, a-u*.025+Vector((.0075, 0, 0)), a-u*.032+Vector((.0105, 0, 0)), .0050, seg=14); new_obj(nama+'_Pentil', bm, 'Karet', parent=ob, sharp_angle=40)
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
    """Garpu teleskopik. Kaliper satu piston di kaki kiri; bentuknya sama keluarga dengan Scoopy, jadi angka meternya dipakai lagi (dicek ke foto S7 dan A3)."""
    tl = common.STEER_INV; par = common.STATE['STEER_EMPTY']; X = .0720; b = lambda x, s, z: tl@B(x, s, z); hi = bmesh.new(); kr = bmesh.new(); st = bmesh.new(); ka = bmesh.new(); al = bmesh.new(); ax = (b(0, LG(.4), .4)-b(0, LG(.2), .2)).normalized(); p = lambda sx, z: b(sx*X, LG(z), z); dz = R_F-.2396; g = lambda P: [(s, z+dz) for s, z in P]
    for sx in (1, -1):
        z0, z1 = R_F-.052, .4270; L = (p(sx, z1)-p(sx, z0)).length
        putar(hi, p(sx, z0), ax, [(0, .0105), (.0012, .0142), (.0040, .0168), (.0100, .0176), (L*.80, .0176), (L*.815, .0184), (L*.835, .0196), (L*.985, .0200), (L, .0188), (L, .0140)], 48)
        putar(kr, p(sx, z1)-ax*.002, ax, [(0, .0130), (.190, .0130)], 40); putar(ka, p(sx, z1)-ax*.001, ax, [(0, .0180), (.0035, .0172), (.0060, .0146), (.0062, .0131)], 40); putar(hi, p(sx, z1)+ax*.150, ax, [(0, .0135), (0, .0230), (.030, .0230), (.030, .0135)], 32)
        f = sisi(X, sx, tl); q = [(LG(R_F)+.004, R_F-.016), (LG(R_F)+.006, R_F+.026), (.010, R_F+.0195), (-.0125, R_F+.0125), (-.0165, R_F), (-.0125, R_F-.0125), (.004, R_F-.0175)]
        cor(hi, f, bulat(q, [.004, .006, .010, .010, .010, .010, .010], 5), (), -.0145, .0145, .003, .003); putar(st, f(0, R_F, .0145), tl.to_3x3()@Vector((sx, 0, 0)), [(0, .0148), (.0022, .0148), (.0026, .0140)], 32); baut(st, f(0, R_F, .0165), tl.to_3x3()@Vector((sx, 0, 0)), .0098, .0085, 'hex'); putar(st, f(0, R_F, .0230), tl.to_3x3()@Vector((sx, 0, 0)), [(0, .0062), (.0065, .0062), (.0075, .0052)], 24)
    putar(st, b(-.070, 0, R_F), tl.to_3x3()@Vector((1, 0, 0)), [(0, .0062), (.140, .0062)], 24)
    cor(hi, lambda s, z, n=0.: b(s, LG(.545)+n, z), bulat([(-.094, .530), (.094, .530), (.094, .560), (.030, .578), (-.030, .578), (-.094, .560)], .010, 5), (), -.018, .018, .004, .004); putar(hi, b(0, LG(.55)+.004, .545), ax, [(0, .021), (.24, .021), (.241, .0150), (.420, .0150)], 32)
    f = sisi(.0520, -1, tl); d = tl.to_3x3()@Vector((-1, 0, 0)); cor(hi, f, bulat(g([(.0215,.2595),(.0897,.305),(.1164,.2684),(.1098,.25),(.0815,.2431),(.0549,.2129),(.0456,.1794),(.0333,.1793),(.0183,.216)]), .004, 4), (), 0, .0070, .0015, .0015)
    c = g([(.0809, .2208)])[0]; cor(al, f, bulat(g([(.0689,.246),(.1206,.2496),(.1246,.2329),(.1006,.2294),(.1023,.211),(.124,.2088),(.1257,.1961),(.0973,.1943),(.074,.1975),(.0606,.2158)]), .004, 4), (), .0060, .0270, .003, .004)
    putar(al, f(*c, .012), d, [(0, .0205), (.0190, .0205), (.0215, .0190), (.0220, .0165)], 44); putar(al, f(*c, .0335), d, [(0, .0162), (.0012, .0160), (.0018, .0148)], 44); cor(al, f, bulat(g([(.0709,.2327),(.0992,.2329),(.0993,.2088),(.0709,.2086)]), .003, 3), (), -.0300, -.0140, .003, .003); cor(al, f, bulat(g([(.0972,.2428),(.1232,.2463),(.1253,.1978),(.099,.1986)]), .004, 4), (), -.0260, .0080, .003, .003)
    for (s, z), r, j in zip(g([(.1062,.2565),(.092,.1869),(.0861,.2748),(.0396,.1859)]), (.0072, .0070, .0074, .0076), ('hex', 'L', 'L', 'L')): putar(al, f(s, z, .0050), d, [(0, r+.0016), (.0120, r+.0014)], 26); baut(st, f(s, z, .0170), d, r*.72, .0056, j)
    for s, z in g([(.1212,.2466),(.1229,.2024)]): putar(ka, f(s-.012, z, .016), tl.to_3x3()@Vector((0, -1, 0)), [(0, .0070), (.010, .0076), (.014, .0068), (.022, .0072), (.024, .0050)], 20)
    H = [(.074,.1226,.2223),(.080,.1351,.2336),(.081,.1486,.2504),(.081,.1433,.2804),(.081,.1282,.3036),(.080,.1165,.3236),(.080,.1166,.3403),(.081,.125,.3571),(.078,.1308,.387),(.070,.1329,.4267)]
    add_tube(ka, catmull([tl@B(-x, s, z+dz) for x, s, z in H], 8), ellipse_2d(.0046, .0046, 14)); add_tube(st, [tl@B(-.074, .1159, .2163+dz), tl@B(-.077, .1287, .2283+dz)], ellipse_2d(.0062, .0062, 16))
    cor(hi, f, bulat(g([(.1126,.3635),(.1209,.3886),(.1408,.397),(.1475,.3837),(.1416,.3637),(.1343,.3436),(.121,.3435)]), .004, 4), (), .008, .0130, .001, .001); baut(st, f(.1342, .372+dz, .0130), d, .0066, .0050, 'hex')
    cor(al, sisi(.0480, 1, tl), bulat([(.018,R_F+.018),(.040,R_F+.030),(.044,R_F+.012),(.020,R_F-.004)], .004, 4), (), 0, .0080, .002, .002)
    for n, m, mt, a in (('Garpu_Tabung', hi, 'Satin_Hitam', 34), ('Garpu_Krom', kr, 'Krom', 40), ('Garpu_Baut', st, 'Baut_Seng', 28), ('Garpu_Karet', ka, 'Karet', 45), ('Kaliper', al, 'Satin_Hitam', 32)): new_obj(n, m, mt, parent=par, sharp_angle=a)
def bangun():
    a = ban('Wheel_F', R_F, W_F, 26, 'Ban_F', common.STATE['STEER_EMPTY'], common.STEER_INV@Matrix.Translation(B(0, 0, R_F))); velg('Wheel_F', a, 90); cakram(a)
    b = ban('Wheel_R', R_R, W_R, 26, 'Ban_R', None, Matrix.Translation(B(0, WB, R_R))); velg('Wheel_R', b, 90, True); garpu()
