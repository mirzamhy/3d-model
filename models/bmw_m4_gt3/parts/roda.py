"""Roda balap 18 inci: ban licin, velg lima jari-jari Y dengan kunci tengah, cakram dan kaliper diam."""
from .kecil import *
from .common import kosong, WB
from mathutils import Matrix
from .alat import _geser, _luas
def _X(f): return lambda a, b, n=0.: Vector((f(math.hypot(a, b))+n, a, b))
def _putar(P, t): c, s = math.cos(t), math.sin(t); return [(x*c-y*s, x*s+y*c) for x, y in P]
def roda(pre, R, w, dalam):
    h = w/2; o = []; RB = .2286; xr = h-.028; f = lambda r: float(np.interp(r, (0, .050, .10, .16, .205, .236), (dalam, dalam, dalam+(xr-dalam)*.20, dalam+(xr-dalam)*.58, xr-.006, xr)))
    bm = bmesh.new(); pr = [(.2335, h-.022), (.2400, h-.012), (.2520, h-.004), (.2750, h+.002), (.2950, h+.001), (.3130, h-.004), (R-.018, h-.012), (R-.008, h-.022), (R-.0025, h-.036), (R-.0004, h-.058), (R, 0)]; pr += [(r, -x) for r, x in pr[::-1][1:]]; lathe_uv(bm, pr[:7], seg=84); lathe_uv(bm, pr[6:-6], seg=84); lathe_uv(bm, pr[-7:], seg=84); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); uv = bm.loops.layers.uv.verify()
    for F in bm.faces: F.material_index = 0 if all(abs(v.co.x) > h-.0225 for v in F.verts) else 1
    for F in bm.faces:
        for l in F.loops: c = l.vert.co; l[uv].uv = (.5+.5*c.y/R, .5+.5*c.z/R)
    o.append(jd(f'{pre}_Ban', bm, ['Ban_Sisi', 'Ban'], sudut=50, uv=0))
    bm = bmesh.new(); p = [(.2320, xr-.002), (.2415, xr+.004), (.2425, xr+.001), (.2405, xr-.006), (.2360, xr-.010), (.2345, xr-.030), (.2290, xr-.045), (.2240, xr-.085), (.2240, -xr+.040), (.2330, -xr+.012), (.2410, -xr), (.2310, -xr), (.2200, -xr+.040), (.2195, xr-.080), (.2235, xr-.044), (.2270, xr-.020), (.2320, xr-.002)]; lathe_uv(bm, p, seg=72); o.append(jd(f'{pre}_Pelek', bm, 'Velg', uv=0))
    ka = [(.0235, .038), (.0165, .072), (.0170, .098), (.0305, .140), (.0520, .186), (.0765, .2260)]; da = [(.0600, .2305), (.0405, .190), (.0195, .149), (0, .124)]; Y = ka+da+[(-x, y) for x, y in da[::-1][1:]]+[(-x, y) for x, y in ka[::-1]]; Y = bulat(Y, .009, 4); T = rapat(np.array(Y), .012)
    ki = [(.0062, .060), (.0058, .096), (-.0002, .112), (-.0058, .096), (-.0062, .060)]; al = [(.0125, .118), (.0245, .144), (.0445, .186), (.0605, .2130), (.0565, .2150), (.0390, .1880), (.0195, .1480), (.0095, .124)]
    bm = bmesh.new(); b2 = bmesh.new()
    for k in range(5):
        t = k*math.tau/5+math.pi; q = lambda Z: [tuple(v) for v in _putar(Z, t)]; cor(bm, _X(f), q(T), [q(bulat(ki, .002, 2)), q(bulat(al, .0025, 2)), q([(-x, y) for x, y in bulat(al, .0025, 2)][::-1])], -.0065, 0, 0, .0022, 3); S = _geserin(Y); cor(b2, _X(lambda r: f(r)), q(rapat(np.array(S), .014)), [], -.034, -.0055, .003, 0, 2)
    o.append(jd(f'{pre}_Jari', bm, 'Velg', pas=False, uv=0, sudut=32)); o.append(jd(f'{pre}_Jari_Badan', b2, 'Velg', pas=False, uv=0, sudut=32)); a = Vector((1, 0, 0))
    bm = bmesh.new(); putar(bm, Vector((dalam, 0, 0)), a, [(-.045, .052), (-.010, .052), (.001, .049), (.003, .044)], 40); o.append(jd(f'{pre}_Naf', bm, 'Velg', uv=0))
    e = .148-dalam if pre[-2] == 'F' else .143-dalam; bm = bmesh.new(); putar(bm, Vector((dalam, 0, 0)), a, [(.002, .041), (.012, .040), (.013, .030)], 40, False); g = []
    for k in range(18): u = k*math.tau/18; add_box(bm, (dalam+.0085, .0365*math.cos(u), .0365*math.sin(u)), (.013, .010, .006), (math.degrees(u), 0, 0))
    o.append(jd(f'{pre}_Mur_Gerigi', bm, 'Titanium', uv=0)); bm = bmesh.new(); putar(bm, Vector((dalam, 0, 0)), a, [(.010, .029), (e*.45, .027), (e*.55, .0225), (e*.86, .0205), (e*.96, .0150), (e, .0060), (e+.0005, .0003)], 32); o.append(jd(f'{pre}_Mur_Pusat', bm, 'Aluminium', uv=0))
    bm = bmesh.new()
    for k in range(5): u = k*math.tau/5+math.pi/5+math.pi; putar(bm, Vector((xr-.012, .2262*math.sin(u), .2262*math.cos(u))), a, [(0, .005), (.006, .005), (.0065, .003)], 10)
    q = Vector((xr-.018, 0, .2150)); putar(bm, q, Vector((1, 0, -.5)), [(0, .004), (.020, .004), (.021, .0055), (.031, .005)], 10); o.append(jd(f'{pre}_Pentil', bm, 'Baja', uv=0)); return o
def _geserin(Y):
    Y = [tuple(y) for y in Y]; Y = Y if _luas(Y) > 0 else Y[::-1]; return _geser(Y, .0004)
def rem(pre, rr, arah, xk):
    """Cakram berlubang angin + kaliper enam piston. arah = sudut kaliper dari depan mobil."""
    o = []; a = Vector((1, 0, 0)); bm = bmesh.new(); p = [(rr, .016), (rr, -.016), (rr*.62, -.016), (rr*.62, .016), (rr, .016)]; lathe_uv(bm, [(r, x+xk) for r, x in ((rr, .0165), (rr, .006), (rr-.004, .005), (rr-.004, -.005), (rr, -.006), (rr, -.0165), (rr*.60, -.0165), (rr*.60, .0165), (rr, .0165))], seg=72); o.append(jd(f'{pre}_Cakram', bm, 'Rotor', uv=0))
    bm = bmesh.new()
    for k in range(12):
        t = k*math.tau/12; q = [(rr*(.66+.06*i), t+.09*i) for i in range(6)]; add_tube(bm, [Vector((xk+.0166, r*math.cos(u), r*math.sin(u))) for r, u in q], ellipse_2d(.0014, .0014, 4))
    o.append(jd(f'{pre}_Alur', bm, 'Gelap', uv=0)); bm = bmesh.new(); putar(bm, Vector((xk, 0, 0)), a, [(-.012, rr*.61), (.012, rr*.61), (.034, rr*.42), (.036, .045), (.036, .03)], 48, False)
    for k in range(10): t = k*math.tau/10; putar(bm, Vector((xk+.0125, rr*.605*math.cos(t), rr*.605*math.sin(t))), a, [(0, .008), (.006, .008), (.007, .005)], 10)
    o.append(jd(f'{pre}_Mangkuk', bm, 'Hitam', uv=0)); W = .52; ar = lambda r0, r1, w, n=14: [(r1*math.cos(t), r1*math.sin(t)) for t in np.linspace(arah-w, arah+w, n)]+[(r0*math.cos(t), r0*math.sin(t)) for t in np.linspace(arah+w, arah-w, n)]; X = lambda u, v, n=0.: Vector((xk+n, u, v))
    for nm, t0, t1 in (('Luar', .020, .056), ('Dalam', -.056, -.020)): bm = bmesh.new(); cor(bm, X, bulat(ar(rr*.60, rr+.012, W), .008, 3), [], t0, t1, .004, .007, 3); o.append(jd(f'{pre}_Kaliper_{nm}', bm, 'Kaliper', pas=False, uv=0))
    bm = bmesh.new()
    for t in (-W*.82, -W*.28, W*.28, W*.82): L = ar(rr+.002, rr+.013, .055, 3); c, s = math.cos(t), math.sin(t); cor(bm, X, [(x*c-y*s, x*s+y*c) for x, y in L], [], -.030, .030, 0, 0, 2)
    for t in (-.30, 0, .30): putar(bm, Vector((xk+.052, rr*.80*math.cos(arah+t), rr*.80*math.sin(arah+t))), a, [(0, .019), (.006, .018), (.007, .015)], 20)
    o.append(jd(f'{pre}_Kaliper_Jembatan', bm, 'Kaliper', uv=0)); bm = bmesh.new()
    for x in (-.0185, .0185): cor(bm, lambda u, v, n=0., x=x: Vector((xk+x+n, u, v)), ar(rr*.62, rr-.004, W*.80), [], -.0016, .0016, 0, 0, 2)
    o.append(jd(f'{pre}_Kampas', bm, 'Hitam', uv=0)); return o
def semua():
    import bpy
    for d, s0, z, R, w, dl, rr, ar, xk in (('F', 0., .345, .345, .300, .062, .195, math.pi, -.010), ('R', WB, .350, .350, .325, .030, .185, 0., -.045)):
        a = roda(f'Roda_{d}L', R, w, dl); b = rem(f'Rem_{d}L', rr, ar, xk)
        for sx, nm in ((-1, d+'L'), (1, d+'R')):
            xc = .993-.1485 if d == 'F' else .993-.1435; M = Matrix.Translation(B(sx*xc, s0, z))@(Matrix.Rotation(math.pi, 4, 'Z') if sx < 0 else Matrix.Identity(4)); W = kosong('Wheel_'+nm, matriks=M); C = kosong('Brake_'+nm, matriks=M)
            for L, e in ((a, W), (b, C)):
                for o in L:
                    if sx > 0: o = o.copy(); o.name = o.name.replace(d+'L', nm); common.STATE['ROOT_COL'].objects.link(o); common.STATE['ALL_OBJS'].append(o)
                    o.parent = e
        for o in b: o.matrix_basis = Matrix.Rotation(math.pi, 4, 'X')                 # rangka kiri diputar 180 derajat: kaliper dibalik supaya tetap di sisi depan/belakang yang sama
BAGIAN = dict(roda=semua)
