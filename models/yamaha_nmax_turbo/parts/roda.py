"""Roda 13 inci tiga pasang batang Y, cakram ABS kanan, kaliper, garpu depan. Sudut batang dibaca dari f23, garis garpu dari tepi tabung f23."""
import math
import bmesh, numpy as np
from mathutils import Matrix, Vector
from . import common
from .common import B, new_obj, add_tube, add_cyl, lathe_uv, ellipse_2d, catmull, R_F, R_R, W_F, W_R, WB
from .alat import pelat, bulat, lingkar, lonjong, baut, putar, rangka3, klem
from .bantu import sisi, cor
from .ban import ban
TN = math.tan(common.CASTER); LG = lambda z: .010+(z-R_F)*TN; KN = Vector((1, 0, 0))
POL = lambda r, g: (math.cos(math.radians(g))*r, math.sin(math.radians(g))*r)
def velg(nama, ob, blk=False):
    """Pusat pasangan batang di f23: 103, 223, 343 derajat (0 = belakang motor, ke atas positif)."""
    P = lambda r, g: POL(r, 180-g); X = lambda u, v, n=0.: Vector((n, u, v)); bm = bmesh.new(); k_ = .0120; hw = .0390 if blk else .0340
    h = [(.1520, .0300), (.1570, .0345), (.1600, .0362), (.1648, .0366), (.1655, .0374), (.1650, .0386), (.1612, .0392), (.1580, .0376), (.1556, .0338), (.1520, .0312), (.1494, .0300), (.1482, .0272), (.1468, .0268), (.1445, .0262), (.1405, .0212), (.1378, .0150), (.1372, .0100)]; h = [(r+k_, x*hw/.0300) for r, x in h]; r0 = .1370+k_
    lathe_uv(bm, [(.1500+k_, 0)]+h+[(r0, 0)]+[(r, -x) for r, x in h[::-1]]+[(.1500+k_, 0)], seg=168, uv_mode='side'); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); ra = r0+.0010; jd, rg = [], []
    jd.append(lingkar(0, 0, .0200, 40))
    for c in (103, 223, 343):
        jd.append(bulat([P(ra, c+g) for g in (-18, -9, 0, 9, 18)]+[P(.0850, c+6.5), P(.0850, c-6.5)], [.012, .02, .02, .02, .012, .0070, .0070], 7)); m = c+60
        jd.append(bulat([P(ra, m+g) for g in (-34.8, -23, -11, 0, 11, 23, 34.8)]+[P(.0900, m+43.5), P(.0720, m+45.5), P(.0415, m+16), P(.0415, m-16), P(.0720, m-45.5), P(.0900, m-43.5)], [.013, .02, .02, .02, .02, .02, .013, .014, .010, .020, .020, .010, .014], 7))
        for sg in (1, -1):
            a_, b_ = np.array(P(.0860, c+sg*10.5)), np.array(P(r0-.006, c+sg*21.4)); d = (b_-a_)/np.linalg.norm(b_-a_); n = np.array([-d[1], d[0]]); rg.append(bulat([tuple(a_-n*.0016), tuple(b_-n*.0028), tuple(b_+n*.0028), tuple(a_+n*.0016)], .0015, 4))
        q = [P(.0780, c+4), P(.0780, c-4), P(.0480, c-19), P(.0480, c+19)]; rg.append(bulat(q, [.003, .003, .008, .008], 5))
    luar = lingkar(0, 0, r0+.0085, 210); t = .0145 if blk else .0130
    for s_ in (1, -1):
        cor(bm, lambda u, v, n=0., s_=s_: X(u, v, s_*n), luar, jd, -.0085, t, 0, .0045, 5)
        for q in rg: cor(bm, lambda u, v, n=0., s_=s_: X(u, v, s_*n), q, (), t-.0015, t+.0026, 0, .0022, 4)
    pr = [(.014, .058), (.0300, .058), (.0330, .0550), (.0340, .0420), (.0380, .0300), (.0440, .0190), (.0460, .0100), (.0460, -.0100), (.0440, -.0190), (.0360, -.0300), (.0300, -.0450), (.0280, -.0500), (.014, -.0500)] if not blk else [(.014, .072), (.0330, .072), (.0360, .0690), (.0380, .0450), (.0420, .0300), (.0470, .0180), (.0470, -.0180), (.0440, -.0300), (.0420, -.0480), (.014, -.0480)]
    lathe_uv(bm, pr+[pr[0]], seg=88, uv_mode='side'); new_obj(nama+'_Pelek', bm, 'Pelek', parent=ob, sharp_angle=36)
    bm = bmesh.new(); a = Vector((0, *P(r0, 270))); u = a.normalized(); add_cyl(bm, a+u*.002, a-u*.010, .0060, seg=16); add_cyl(bm, a-u*.009, a-u*.026, .0041, seg=14); add_cyl(bm, a-u*.025, a-u*.033, .0050, seg=14); new_obj(nama+'_Pentil', bm, 'Karet', parent=ob, sharp_angle=40)
def cakram(nama, ob, xc):
    X = lambda u, v, n=0.: Vector((xc+n, -u, v)); rc = .1150; lb = [lingkar(0, 0, .0560, 72)]
    for k in range(10):
        g = 36*k
        for r, d in ((.1075, 4), (.1000, 13), (.0925, 22), (.1075, 24)): lb.append(lingkar(*POL(r, g+d), .0036, 14))
        lb.append(lonjong(*POL(.0795, g+4), .0190, .0095, math.radians(g+4+72), 6)); lb.append(lonjong(*POL(.0700, g+22), .0130, .0070, math.radians(g+22+90), 5))
    bm = bmesh.new(); pelat(bm, X, lingkar(0, 0, rc, 168), lb, -.0020, .0020, .0004); new_obj(nama+'_Cakram', bm, 'Cakram', parent=ob, sharp_angle=24)
    # cincin sensor ABS bercelah dan dudukan cakram hitam
    bm = bmesh.new(); pelat(bm, X, lingkar(0, 0, .0545, 120), [lingkar(0, 0, .0400, 72)]+[lonjong(*POL(.0480, 9*k), .0085, .0033, math.radians(9*k), 4) for k in range(40)], .0010, .0030, .0003); new_obj(nama+'_ABS', bm, 'Perak', parent=ob, sharp_angle=24)
    bm = bmesh.new(); st = bmesh.new(); q = []
    for k in range(5): q += [POL(.0400, 72*k-25), POL(.0640, 72*k-9), POL(.0640, 72*k+9), POL(.0400, 72*k+25)]
    pelat(bm, X, bulat(q, .005, 4), [lingkar(0, 0, .0200, 40)], -.0090, -.0020, .0012); putar(bm, X(0, 0, -.004), KN, [(0, .0330), (.0100, .0330), (.0120, .0310), (.0120, .0200), (.0080, .0195)], 48)
    for k in range(5): baut(st, X(*POL(.0605, 72*k), .0020), (1, 0, 0), .0056, .0044, 'L')
    new_obj(nama+'_Dudukan', bm, 'Satin_Hitam', parent=ob, sharp_angle=34); new_obj(nama+'_Baut', st, 'Baut_Seng', parent=ob, sharp_angle=30)
def kaliper(hi, st, X, ka=None):
    """Kaliper dua piston menjepit tepi cakram. X(r, g, n): kutub dari as roda, n = 0 di bidang cakram, keluar positif."""
    Y = lambda u, v, n=0.: X(u, v, n); a0, a1 = -14, 34; busur = lambda r, a, b, n=9: [POL(r, g) for g in np.linspace(a, b, n)]
    cor(hi, Y, bulat(busur(.1290, a0, a1)+[POL(.0830, a1-3), POL(.0790, 10), POL(.0830, a0+3)], [.012]+[.01]*7+[.012, .010, .012, .010], 4), (), .0050, .0290, .002, .0050); cor(hi, Y, bulat(busur(.1310, a0+2, a1-2)+busur(.1190, a0+2, a1-2)[::-1], .004, 3), (), -.0220, .0240, .003, .003); cor(hi, Y, bulat(busur(.1290, a0+4, a1-4)+[POL(.0860, a1-6), POL(.0860, a0+6)], .006, 4), (), -.0260, -.0050, .003, .001)
    for g in (-1, 21): p = POL(.1030, g); n = (Y(0, 0, 1)-Y(0, 0, 0)).normalized(); putar(hi, Y(*p, .0270), n, [(0, .0165), (.0050, .0165), (.0068, .0150), (.0072, .0120)], 36); putar(st, Y(*p, .0330), n, [(0, .0060), (.0024, .0056), (.0026, .0002)], 20)
    for g in (a0-4, a1+4): p = POL(.1240, g); n = (Y(0, 0, 1)-Y(0, 0, 0)).normalized(); putar(hi, Y(*p, -.012), n, [(0, .0090), (.0300, .0090)], 24); baut(st, Y(*p, .0180), n, .0070, .0055, 'L')
def garpu():
    tl = common.STEER_INV; par = common.STATE['STEER_EMPTY']; X = .0940; b = lambda x, s, z: tl@B(x, s, z); hi, kr, st, ka, al, bt = (bmesh.new() for _ in range(6)); ax = (b(0, LG(.4), .4)-b(0, LG(.2), .2)).normalized(); p = lambda sx, z: b(sx*X, LG(z), z); R3 = tl.to_3x3(); z0, z1 = R_F-.034, .4700
    for sx in (1, -1):
        L = (p(sx, z1)-p(sx, z0)).length; putar(hi, p(sx, z0), ax, [(0, .0120), (.0015, .0160), (.0050, .0182), (.0120, .0190), (L*.82, .0190), (L*.84, .0200), (L*.985, .0205), (L, .0192), (L, .0150)], 48); putar(kr, p(sx, z1)-ax*.002, ax, [(0, .0143), (.215, .0143)], 40); putar(ka, p(sx, z1)-ax*.001, ax, [(0, .0186), (.0035, .0178), (.0060, .0160), (.0062, .0144)], 40); putar(hi, p(sx, .585), ax, [(0, .0140), (0, .0240), (.036, .0240), (.036, .0140)], 32)
        f = sisi(X, sx, tl); cor(hi, f, bulat([(LG(R_F)+.026, R_F+.050), (LG(R_F)-.006, R_F+.050), (-.0180, R_F+.004), (-.0140, R_F-.0170), (.0060, R_F-.0220), (LG(R_F)+.012, R_F-.010)], .010, 5), (), -.0165, .0165, .003, .003); d = R3@Vector((sx, 0, 0)); putar(st, f(0, R_F, .0160), d, [(0, .0160), (.0022, .0160), (.0026, .0150)], 32); baut(st, f(0, R_F, .0182), d, .0110, .0085, 'hex'); [baut(st, b(sx*.0850, LG(.585)-.0215, z_), R3@Vector((0, 1, 0)), .0076, .0060, 'L') for z_ in (.5830, .6100)]
        for s, z in ((.038, .447), (-.003, .367)):          # tonjolan dudukan tutup garpu, dari tabung ke baut tutup
            e = b(sx*.1020, s, z); c = b(sx*X, LG(z)-.004, z); add_tube(hi, [c, c*.35+e*.65, e], ellipse_2d(.0075, .0075, 16)); pass
    putar(st, b(-.095, 0, R_F), R3@KN, [(0, .0075), (.190, .0075)], 24); cor(hi, lambda s, z, n=0.: b(s, LG(.585)+n, z), bulat([(-.112, .568), (-.060, .568), (-.046, .580), (.046, .580), (.060, .568), (.112, .568), (.112, .624), (-.112, .624)], [.010, .008, .010, .010, .008, .010, .010, .010], 5), (), -.022, .020, .004, .004); sk = lambda z: common.s_steer_axis(z); putar(hi, b(0, sk(.600), .600), (b(0, sk(.9), .9)-b(0, sk(.6), .6)).normalized(), [(0, .030), (.200, .030), (.202, .0180), (.300, .0180), (.306, .0090), (.440, .0090)], 36)
    xc = .0600; T = lambda u, v, n=0.: b(xc+n, u, R_F+v); kaliper(al, st, T); f = sisi(.0820, 1, tl); cor(hi, f, bulat([(.020, R_F-.012), (.060, R_F-.026), (.104, R_F-.012), (.098, R_F+.020), (.070, R_F+.070), (.078, R_F+.098), (.050, R_F+.090), (.018, R_F+.030)], .006, 4), (), -.0060, .0040, .002, .002)
    H = [(.086, .118, .270), (.090, .134, .300), (.092, .130, .345), (.090, .122, .390), (.088, .140, .440), (.070, .172, .500), (.040, .190, .560)]; add_tube(ka, catmull([b(*q) for q in H], 8), ellipse_2d(.0050, .0050, 14)); klem(st, b(.0900, .122, .390), b(.0880, .140, .440)-b(.0900, .122, .390), .0052)
    cb = [(.0700, .030, .256), (.0880, .046, .290), (.0960, .080, .350), (.0940, .108, .410), (.070, .150, .490), (.030, .185, .560)]; add_tube(ka, catmull([b(*q) for q in cb], 8), ellipse_2d(.0026, .0026, 10)); cor(hi, sisi(.0745, 1, tl), bulat([(.020, R_F+.020), (.046, R_F+.038), (.054, R_F+.024), (.030, R_F+.002)], .004, 4), (), 0, .0060, .002, .002)
    for n, m, mt, a in (('Garpu_Tabung', hi, 'Satin_Hitam', 34), ('Garpu_Krom', kr, 'Krom', 40), ('Garpu_Baut', st, 'Baut_Seng', 28), ('Garpu_Karet', ka, 'Karet', 45), ('Kaliper_Depan', al, 'Kaliper', 32)): new_obj(n, m, mt, parent=par, sharp_angle=a)
    bt.free(); al, st = bmesh.new(), bmesh.new(); kaliper(al, st, lambda u, v, n=0.: B(.0780+n, WB+u, R_R+v)); new_obj('Kaliper_Belakang', al, 'Kaliper', sharp_angle=32); new_obj('Kaliper_Blk_Baut', st, 'Baut_Seng', sharp_angle=30)
def bangun():
    a = ban('Wheel_F', R_F, W_F, 26, 'Ban_F', common.STATE['STEER_EMPTY'], common.STEER_INV@Matrix.Translation(B(0, 0, R_F))); velg('Wheel_F', a); cakram('Wheel_F', a, .0600)
    b = ban('Wheel_R', R_R, W_R, 26, 'Ban_R', None, Matrix.Translation(B(0, WB, R_R))); velg('Wheel_R', b, True); cakram('Wheel_R', b, .0780); garpu()
