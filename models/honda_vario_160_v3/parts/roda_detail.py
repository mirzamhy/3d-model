"""Detail roda: alur ban sungguhan, cakram dan dudukan berjendela, kaliper, naf. Acuan: foto roda depan Vario 160."""
import math
import bmesh, bpy, numpy as np
from mathutils import Matrix, Vector
from . import common
from .common import B, new_obj, add_tube, add_cyl, add_box, ellipse_2d, catmull, R_F, R_R, W_F, W_R, RIM_R, WB, CASTER_DEG
from .alat import *
def buang(*n):
    for k in n: bpy.data.objects.remove(bpy.data.objects[k])
def telapak(bm, R, W, pitch, dalam=.0046, lebar=.0056, maju=.30):
    """Telapak ban: kisi mengikuti arah alur, jadi tepi alur tajam. Tiap pitch: panjang kanan, panjang kiri, pendek kanan, pendek kiri."""
    hw = W/2; pr = [(R-.034, hw*.990), (R-.026, hw*.975), (R-.016, hw*.872), (R-.0085, hw*.705), (R-.0035, hw*.485), (R-.0008, hw*.24)]; P = np.array([(r, -x) for r, x in pr]+[(R, 0)]+[(r, x) for r, x in pr[::-1]])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; c = s[-1]/2; v = np.unique(np.r_[np.linspace(-1, 1, 41), 0]); q = common.pchip(list(s), P, (v+1)*c); q2 = common.pchip(list(s), P, np.clip((v+1)*c+1e-4, 0, s[-1])); q1 = common.pchip(list(s), P, np.clip((v+1)*c-1e-4, 0, s[-1])); tg = q2-q1; nr = np.stack([tg[:, 1], -tg[:, 0]], 1); nr /= np.linalg.norm(nr, axis=1)[:, None]
    if nr[len(v)//2, 0] < 0: nr = -nr
    S = 4*pitch; dq = math.tau/S; G = []
    def prof(k, a):          # (kedalaman, setengah lebar) nisbi pada |v|=a
        lo, hi = ((.10, .90), (.10, .90), (.46, .97), (.46, .97))[k]
        if a <= lo or a >= hi: return 0., .25
        f = (a-lo)/(hi-lo); e = min(1, f/.30)*min(1, (1-f)/.12); return min(1., e*1.4), .25+.75*e
    for j, vj in enumerate(v):
        a = abs(vj); br = []; geser = -maju*(1-a)**1.55
        for k in range(S):
            sisi = 1 if k%2 == 0 else -1; d, w = prof(k%4, a) if vj*sisi > 0 else (0., .25); t = k*dq+geser; hwid = lebar/2*w/R
            for dt, dd in ((-hwid, 0), (-hwid*.55, d), (hwid*.55, d), (hwid, 0)):
                rr, x = q[j]-nr[j]*dd*dalam; br.append(bm.verts.new((x, math.cos(t+dt)*rr, math.sin(t+dt)*rr)))
        G.append(br)
    M = len(G[0])
    for a, b in zip(G, G[1:]):
        for i in range(M): bm.faces.new((a[i], b[i], b[(i+1)%M], a[(i+1)%M]))
def ban(nama, R, W, pitch):
    o = bpy.data.objects[nama]; bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == 0], context='FACES')      # telapak lama
    for f in bm.faces: f.material_index = 1
    n0 = len(bm.faces); telapak(bm, R, W, pitch); bm.faces.ensure_lookup_table()
    for f in list(bm.faces)[n0:]: f.material_index = 0; f.smooth = True
    hw = W/2; h = R-RIM_R
    for sx in (1, -1):         # rusuk pelindung pelek, garis bahu, gerigi halus bahu
        for fr, fx, t in ((.115, .868, .0011), (.60, .990, .0007), (.52, .998, .0007)):
            add_tube(bm, [Vector((sx*hw*fx, math.cos(a)*(RIM_R+h*fr), math.sin(a)*(RIM_R+h*fr))) for a in np.linspace(0, math.tau, 120, endpoint=False)], ellipse_2d(t, t, 6), closed=True, up_hint=Vector((1, 0, 0)))
    for f in list(bm.faces)[n0:]:
        if len(f.verts) == 4 and f.material_index not in (0, 1): f.material_index = 0
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)[n0:]); bm.normal_update()
    # tepi tajam alur
    for e in bm.edges:
        if len(e.link_faces) == 2: e.smooth = e.calc_face_angle(0.) < math.radians(28)
    bm.to_mesh(o.data); bm.free(); o.data.materials[0] = common.STATE['MATS']['Ban_Karet']; o.data.update()
def cakram(nama, rc, sisi, xc):
    ob = bpy.data.objects[nama]; buang(nama+'_Cakram', nama+'_ABS_Ring', nama+'_Baut'); X = lambda u, v, n=0.: Vector((xc+sisi*n, u, v)); r0 = rc*.66
    N = 120; luar = lingkar(0, 0, rc, N); lb = [lingkar(0, 0, r0, 90)]; K = 12
    P = lambda f, g: (math.cos(math.radians(g))*rc*f, math.sin(math.radians(g))*rc*f)
    for k in range(K):       # foto: dua lubang bulat di tepi, satu di tengah, satu lonjong
        g = k*360/K; lb += [lingkar(*P(.945, g+4), .0031, 14), lingkar(*P(.945, g+18), .0031, 14), lingkar(*P(.735, g+7), .0033, 14), lonjong(*P(.845, g+15), .0115, .0060, math.radians(g+15+62)), lingkar(*P(.845, g+1), .0027, 12)]
    bm = bmesh.new(); pelat(bm, X, luar, lb, -.0020, .0020, .0005); new_obj(nama+'_Cakram', bm, 'Cakram_Baja', parent=ob, sharp_angle=24)
    # dudukan: cincin berjendela + kancing lepas
    bm = bmesh.new(); li = []; ln = []; 
    for k in range(360): g = k; pu = max(0, math.cos(math.radians(g*6)))**6; li.append(P((.625+.065*pu), g))
    for k in range(6): g = 30+60*k; ln.append(bulat([P(.40, g-17), P(.56, g-19), P(.58, g), P(.56, g+19), P(.40, g+17), P(.385, g)], .0045, 5))
    pelat(bm, X, li, [lingkar(0, 0, .0200, 40)]+ln, -.0032, .0016, .0006); putar(bm, (sisi*.036, 0, 0), (sisi, 0, 0), [(0, .034), (abs(xc)-.040, .034), (abs(xc)-.038, .032)], 40); new_obj(nama+'_Dudukan_Cakram', bm, 'Satin_Hitam', parent=ob, sharp_angle=30)
    bm = bmesh.new()
    for k in range(6): p = P(.660, 60*k); putar(bm, X(*p, -.0038), (sisi, 0, 0), [(0, .0052), (.0008, .0062), (.0068, .0062), (.0076, .0052), (.0076, .0026), (.0060, .0024)], 24)
    for k in range(6): p = P(.300, 60*k+30); baut(bm, X(*p, .0016), (sisi, 0, 0), .0044, .0038, 'L')
    new_obj(nama+'_Baut', bm, 'Chrome', parent=ob, sharp_angle=30)
    # cincin sensor ABS: 48 celah
    bm = bmesh.new(); ri, ru = rc*.455, rc*.560; ce = []
    for k in range(48): g = k*7.5; w = math.degrees(.0017/(rc*.5)); ce.append([(math.cos(math.radians(a))*r, math.sin(math.radians(a))*r) for r, a in ((ri+.0018, g-w), (ru-.0018, g-w), (ru-.0018, g+w), (ri+.0018, g+w))])
    pelat(bm, X, lingkar(0, 0, ru, 96), [lingkar(0, 0, ri, 72)]+ce, .0030, .0044, .0002); new_obj(nama+'_ABS_Ring', bm, 'Cakram_Baja', parent=ob, sharp_angle=24)
def naf(nama, xl, xr):
    """Seal, kerah krom, bantalan, sirip naf, bobot timbang."""
    ob = bpy.data.objects[nama]; kr = bmesh.new(); hi = bmesh.new(); pl = bmesh.new()
    for sx, xo in ((1, xr), (-1, xl)):
        putar(hi, (sx*.0445, 0, 0), (sx, 0, 0), [(0, .0240), (.0030, .0240), (.0042, .0225), (.0042, .0185), (.0030, .0180)], 36)
        if xo > .050: putar(kr, (sx*.0455, 0, 0), (sx, 0, 0), [(0, .0125), (.0040, .0165), (xo-.0480, .0165), (xo-.0468, .0155), (xo-.0455, .0155)], 32)
        for k in range(10):
            a = math.radians(36*k+18); c = Vector((sx*.0335, math.cos(a)*.0400, math.sin(a)*.0400)); d = Vector((0, math.cos(a), math.sin(a))); add_tube(pl, [c-d*.0065+Vector((sx*.0060, 0, 0)), c+d*.0090-Vector((sx*.0070, 0, 0))], ellipse_2d(.0014, .0022, 8), up_hint=Vector((1, 0, 0)))
    for k in range(4):
        a = math.radians(118+4.2*k); r = RIM_R-.0238; X = rangka3((.004, math.cos(a)*r, math.sin(a)*r), (1, 0, 0), (0, -math.sin(a), math.cos(a)), (0, -math.cos(a), -math.sin(a))); pelat(kr, X, bulat([(-.008, -.0048), (.008, -.0048), (.008, .0048), (-.008, .0048)], .0012, 3), (), -.0005, .0028, .0005)
    new_obj(nama+'_Kerah', kr, 'Chrome', parent=ob, sharp_angle=30); new_obj(nama+'_Seal', hi, 'Rubber_Grip', parent=ob, sharp_angle=34); new_obj(nama+'_Sirip', pl, 'Wheel_BurntTitanium', parent=ob, sharp_angle=40)
def kaliper(nm, C, er, xc, sx, tl=None, parent=None, k=1.):
    """Kaliper dua piston. C pusat (Blender YZ), er arah menjauhi as, xc bidang cakram, sx sisi luar."""
    er = Vector((0, er[0], er[1])).normalized(); et = Vector((0, -er.z, er.y)); X = lambda u, v, n=0.: Vector((xc+sx*n, C[0], C[1]))+er*u*k+et*v*k
    bd = bmesh.new(); bt = bmesh.new(); kr = bmesh.new(); br = bmesh.new(); kp = bmesh.new()
    lu = bulat([(-.026, -.030), (-.008, -.041), (.013, -.041), (.021, -.030), (.021, .030), (.013, .041), (-.008, .041), (-.026, .030), (-.021, 0)], [.008, .006, .005, .006, .006, .005, .006, .008, .010], 5)
    pelat(bd, X, lu, (), .0080, .0290, .0030); pelat(bd, X, [(a*.92, b*.92) for a, b in lu], (), -.0230, -.0080, .0025)
    pelat(bd, X, bulat([(.0135, -.036), (.0245, -.030), (.0245, .030), (.0135, .036)], .003, 4), (), -.0200, .0260, .0020)
    for v in (-.0185, .0185):       # rumah piston
        putar(bd, X(-.004, v, .028), (sx, 0, 0), [(0, .0170*k), (.0045, .0165*k), (.0060, .0150*k), (.0060, .0098*k), (.0045, .0092*k)], 36); pelat(kr, X, lingkar(-.004, v, .0088, 24), [lingkar(-.004, v, .0040, 6)], .0325, .0345, .0005)
    add_tube(bd, [X(.0215, v, n) for v, n in ((-.020, .012), (.020, .012))], ellipse_2d(.0022, .0022, 8)); add_tube(bd, [X(.0215, v, n) for v, n in ((-.020, .020), (.020, .020))], ellipse_2d(.0022, .0022, 8))
    for n in (-.0052, .0052): pelat(kp, X, bulat([(-.015, -.027), (.012, -.029), (.012, .029), (-.015, .027)], .004, 4), (), n-.0026, n+.0026, .0005)
    # braket + pin geser berkaret
    pelat(br, X, bulat([(-.034, -.050), (.004, -.054), (.010, -.044), (-.012, -.036), (-.022, 0), (-.012, .036), (.010, .044), (.004, .054), (-.034, .050), (-.046, .020), (-.046, -.020)], .005, 4), [lingkar(-.030, -.036, .0052, 16), lingkar(-.030, .036, .0052, 16), lonjong(-.034, 0, .022, .008, math.pi/2)], .0060, .0110, .0010)
    for v in (-.046, .046): karet(kr, X(.0005, v, .009), X(.0005, v, .025), .0068*k, 4, 20); baut(bt, X(.0005, v, .0250), (sx, 0, 0), .0056*k, .0045, 'hex'); baut(bt, X(-.030, math.copysign(.036, v), .0110), (sx, 0, 0), .0060*k, .0048, 'hex')
    # nipel angin + tutup karet, baut banjo
    q = X(.020, .030, .021); d = (er*.8+et*.6).normalized(); putar(bt, q, d, [(0, .0046), (.004, .0046), (.004, .0030), (.010, .0026)], 16); putar(kr, q+d*.0085, d, [(0, .0042), (.006, .0040), (.008, .0030)], 16)
    b = X(.014, 0, .030); putar(bt, b, (sx, 0, 0), [(0, .0078), (.0050, .0078)], 24); baut(bt, b+Vector((sx*.005, 0, 0)), (sx, 0, 0), .0058, .0045, 'hex')
    for n, bm, m, a in (('', bd, 'Gunmetal_CVT', 30), ('_Braket', br, 'Satin_Hitam', 30), ('_Baut', bt, 'Chrome', 28), ('_Karet', kr, 'Rubber_Grip', 36), ('_Kampas', kp, 'Cakram_Baja', 30)):
        if tl is not None:
            for v in bm.verts: v.co = tl@v.co
        new_obj(nm+n, bm, m, parent=parent, sharp_angle=a)
    return b+Vector((sx*.0025, 0, 0)), er, et
def garpu_detail():
    em = common.STATE['STEER_EMPTY']; tl = common.STEER_INV; tn = math.tan(math.radians(CASTER_DEG)); L = lambda z: .030+(z-R_F)*tn; X = .0775; a = bmesh.new(); h = bmesh.new(); k = bmesh.new(); d = (B(0, L(.6), .6)-B(0, L(.3), .3)).normalized()
    for sx in (1, -1):
        for z in (.498, .455): putar(h, B(sx*X, L(z), z), d, [(0, .0165), (.0010, .0186), (.0070, .0186), (.0085, .0168)], 32)          # gelang tabung
        putar(k, B(sx*X, L(.500), .500), d, [(0, .0175), (.0020, .0200), (.0060, .0200), (.0068, .0186), (.0115, .0186), (.0125, .0195), (.0160, .0190), (.0190, .0140)], 32)
        baut(a, B(sx*X, L(.204), .204), -d, .0060, .0040, 'L')
        for s, z in ((-.018, .238), (.040, .238)): baut(a, B(sx*(X+.0148), s*.6+.010, z), (sx, 0, 0), .0036, .0030, 'L')
        for i in range(5): putar(a, B(sx*(X+.0305+i*.0011), 0, R_F), (sx, 0, 0), [(0, .0060), (.0005, .0066), (.0010, .0060)], 20)
        baut(a, B(sx*.1035, .062, .347), (sx, 0, 0), .0058, .0040, 'plus')
    for n, bm, m in (('Garpu_Gelang', h, 'Satin_Hitam'), ('Garpu_Karet', k, 'Rubber_Grip'), ('Garpu_Baut_Detail', a, 'Chrome')):
        for v in bm.verts: v.co = tl@v.co
        new_obj(n, bm, m, parent=em, sharp_angle=32)
def detail_roda():
    ban('Wheel_F', R_F, W_F, 19); ban('Wheel_R', R_R, W_R, 16)
    cakram('Wheel_F', .110, -1, -.0505); cakram('Wheel_R', .095, 1, .056); naf('Wheel_F', .0615, .0615); naf('Wheel_R', 0, 0)
    buang('Kaliper_Depan', 'Kaliper_Braket', 'Kaliper_Baut', 'Rear_Caliper_Nissin', 'Rear_Brake_Hose')
    HW = common.HALF_WB; em = common.STATE['STEER_EMPTY']; s, z = .096, .300
    b, er, et = kaliper('Kaliper_Depan', (HW-s, z), (-s, z-R_F), -.0505, -1, common.STEER_INV, em); garpu_detail(); b = Vector(b); bm = bmesh.new(); kr = bmesh.new()
    P = [Vector(p) for p in catmull([b, b+er*.022-Vector((.0015, 0, 0)), B(-.0900, .168, .378), B(-.0890, .190, .450), B(-.0840, .205, .530), B(-.070, .225, .610)], 8)]; add_tube(bm, P, ellipse_2d(.0042, .0042, 12)); putar(kr, P[1], P[7]-P[1], [(0, .0052), (.014, .0052), (.016, .0044)], 18); klem(kr, P[24], P[25]-P[23], .0044, .007)
    for n, q, m in (('Selang_Rem_Kaliper', bm, 'Rubber_Grip'), ('Selang_Rem_Ujung', kr, 'Baut_Seng')):
        for v in q.verts: v.co = common.STEER_INV@v.co
        new_obj(n, q, m, parent=em, sharp_angle=50)
    s, z = -.053, .066; b, er, et = kaliper('Kaliper_Belakang', (HW-(WB+s), R_R+z), (-s, z), .056, 1, k=.86)
    bm = bmesh.new(); b = Vector(b); add_tube(bm, catmull([b, b+Vector((.010, .020, .012)), B(.104, WB-.16, R_R+.092), B(.100, .97, R_R+.110)], 8), ellipse_2d(.0042, .0042, 12)); new_obj('Selang_Rem_Belakang', bm, 'Rubber_Grip', sharp_angle=60)
