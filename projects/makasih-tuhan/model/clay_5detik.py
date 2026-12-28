"""Makasih Tuhan, 5 detik pertama, clay previs. Satu dunia, satu kamera, tanpa potongan.
blender -b --factory-startup --python clay_5detik.py -- --out <dir> [--res 1280x720] [--spp 32]
        [--frames 0-119] [--step 1] [--save file.blend]
Waktu: 24 fps, 134 BPM (1 ketuk = 10,75 frame). Dadu memimpin, kamera mengikuti."""
import bpy, sys, math, random
from mathutils import Vector, Euler
A = sys.argv[sys.argv.index('--')+1:]
def arg(k, d): return A[A.index(k)+1] if k in A else d
OUT = arg('--out', '//frame'); W, H = map(int, arg('--res', '640x360').split('x'))
SPP = int(arg('--spp', 16)); STEP = int(arg('--step', 1)); F0, F1 = map(int, arg('--frames', '0-119').split('-'))
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = 24; sc.frame_start = 0; sc.frame_end = 119
FONT = 'C:/Windows/Fonts/'
BIG = bpy.data.fonts.load(FONT+'GILLUBCD.TTF'); SER = bpy.data.fonts.load(FONT+'BOD_BI.TTF')
G = .034                     # gravitasi per frame kuadrat
S = .84                      # sisi dadu
YD = -1.1                    # jalur dadu
DZ = -7.2                    # permukaan meja kerja
HIT, LAND = 54, 86

# ---------- alat ----------
def ss(a, b, x):
    t = max(0, min(1, (x-a)/(b-a))); return t*t*t*(t*(6*t-15)+10)
def spring(t):               # bangun cepat, lewat sedikit, lalu tenang
    return 0 if t <= 0 else 1-math.exp(-.36*t)*math.cos(.42*t)
def clay(name, v, rough=.72, tint=(1, .985, .96)):
    m = bpy.data.materials.new(name); nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (v*tint[0], v*tint[1], v*tint[2], 1)
    p.inputs['Roughness'].default_value = rough
    c = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); b = nt.nodes.new('ShaderNodeBump')
    n.inputs['Scale'].default_value = 5; n.inputs['Detail'].default_value = 4
    b.inputs['Strength'].default_value = .10; b.inputs['Distance'].default_value = .05
    nt.links.new(c.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs[0], b.inputs['Height'])
    nt.links.new(b.outputs[0], p.inputs['Normal']); return m
def glow(name, v):
    m = bpy.data.materials.new(name); p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (0, 0, 0, 1); p.inputs['Emission Color'].default_value = (1, .97, .9, 1)
    p.inputs['Emission Strength'].default_value = v; return m
M_W, M_L, M_M, M_D, M_K = clay('putih', .80), clay('terang', .55), clay('sedang', .30), clay('felt', .018, .95), clay('hitam', .02, .5)
M_DESK = clay('mejakerja', .20)
def fin(o, mat, bev=0, seg=3, smooth=True):
    o.data.materials.clear(); o.data.materials.append(mat)
    if bev:
        m = o.modifiers.new('b', 'BEVEL'); m.width = bev; m.segments = seg; m.limit_method = 'ANGLE'
    if smooth and o.type == 'MESH':
        for p in o.data.polygons: p.use_smooth = True
        m = o.modifiers.new('n', 'WEIGHTED_NORMAL') if bev else None
        if not bev: o.data.set_sharp_from_angle(angle=.7)
    return o
def box(c, d, mat, bev=.04, rot=(0, 0, 0), par=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=rot); o = bpy.context.object
    o.scale = d; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    fin(o, mat, bev); o.parent = par; return o
def cyl(c, r, h, mat, bev=.03, rot=(0, 0, 0), par=None, r2=None, n=48):
    bpy.ops.mesh.primitive_cone_add(vertices=n, radius1=r, radius2=r if r2 is None else r2, depth=h, location=c, rotation=rot)
    o = fin(bpy.context.object, mat, bev); o.parent = par; return o
def tor(c, R, r, mat, rot=(0, 0, 0), par=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=56, minor_segments=16, location=c, rotation=rot)
    o = fin(bpy.context.object, mat); o.parent = par; return o
def rod(a, b, r, mat, par=None):
    a, b = Vector(a), Vector(b); d = b-a
    return cyl((a+b)/2, r, d.length, mat, .01, d.to_track_quat('Z', 'Y').to_euler(), par, n=20)
def letters(txt, font, width, depth, bev, mat, gap=.05):
    """Kembalikan [(objek, x_tengah, lebar)], asal di tengah alas, berdiri menghadap -Y, mulai x=0."""
    res = []; x = 0
    for ch in txt:
        if ch == ' ': x += .28; continue
        if ch == 'p' and x: x -= .12      # serif kaki p menonjol ke kiri
        cu = bpy.data.curves.new(ch, 'FONT'); cu.body = ch; cu.font = font; cu.size = 1; cu.resolution_u = 5
        o = bpy.data.objects.new(ch, cu); sc.collection.objects.link(o); bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(o); xs = [v.co.x for v in me.vertices]; w = max(xs)-min(xs); x0 = min(xs)
        bpy.data.meshes.remove(me); res.append([cu, o, x, x0, w]); x += w+gap
    k = width/(x-gap); out = []
    for cu, o, xx, x0, w in res:
        cu.size = k; cu.extrude = depth/2; cu.bevel_depth = bev; cu.bevel_resolution = 3; cu.offset = -bev*.75
        bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o)
        bpy.data.objects.remove(o); n = bpy.data.objects.new('huruf_'+cu.body, me); sc.collection.objects.link(n)
        for v in me.vertices:
            a, b, c = v.co; v.co = (a-(x0+w/2)*k, -c, b)
        for p in me.polygons: p.use_smooth = True
        me.set_sharp_from_angle(angle=.6); me.materials.clear(); me.materials.append(mat)
        out.append((n, (xx+w/2)*k, w*k))
    return out
def bake(o, f, loc=None, rot=None, scl=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)
    if scl is not None: o.scale = scl; o.keyframe_insert('scale', frame=f)
FR = range(-4, 125)

# ---------- meja judi ----------
X0, X1 = -9, 20.4
box(((X0+X1)/2, -.7, -.25), (X1-X0, 8.6, .5), M_D, .08)
box(((X0+X1)/2, 3.75, .1), (X1-X0+.3, .5, 1.0), M_M, .2)          # bibir belakang
box(((X0+X1)/2, -5.15, -.1), (X1-X0+.3, .5, .75), M_M, .2)         # bibir depan
box(((X0+X1)/2, -.7, -.95), (X1-X0-.5, 8.1, 1.0), M_L, .1)
for i in range(9): box((X1-.27, -4.2+i*.88, -.95), (.12, .62, .7), M_M, .04)
for y in (-4.0, 2.6): cyl((X1-1.4, y, -8), .42, 14, M_L, .05)
box(((X0+X1)/2, -2.0, .004), (X1-X0-1, .05, .012), M_L, 0); box(((X0+X1)/2, 2.1, .004), (X1-X0-1, .05, .012), M_L, 0)
def chips(x, y, n, r=.42):
    for i in range(n):
        a = random.uniform(-.03, .03)
        o = cyl((x+a, y+random.uniform(-.03, .03), .055+i*.112), r, .1, M_W if i % 2 else M_M, .02)
        t = tor((o.location.x, o.location.y, o.location.z+.05), r*.62, .012, M_K)
for x, y, n in ((-3.6, 2.6, 9), (-2.7, 2.9, 5), (8.6, 2.6, 7), (9.6, 2.95, 11), (10.5, 2.55, 4), (13.0, 2.7, 6), (-5.6, -3.9, 4), (4.4, -4.2, 3), (17.2, -4.2, 4), (18.9, 2.5, 8), (17.9, 2.8, 5)): chips(x, y, n)
for i, (x, y, r) in enumerate(((14.9, 1.5, .3), (15.7, 1.7, .05), (16.5, 1.6, -.22))):   # kartu
    box((x, y, .03+i*.02), (.95, 1.35, .025), M_W, .01, (0, 0, r)); cyl((x, y, .045+i*.02), .16, .012, M_K, 0)

# ---------- dadu ----------
die = bpy.data.objects.new('dadu', None); sc.collection.objects.link(die)
o = box((0, 0, 0), (S, S, S), M_W, .11, par=die); o.modifiers['b'].segments = 6
q = .235*S; h = S/2
P = {1: [(0, 0)], 2: [(-q, -q), (q, q)], 3: [(-q, -q), (0, 0), (q, q)], 4: [(-q, -q), (-q, q), (q, -q), (q, q)]}
P[5] = P[4]+[(0, 0)]; P[6] = P[4]+[(-q, 0), (q, 0)]
for n, fn in ((6, lambda a, b: (a, b, h)), (1, lambda a, b: (a, b, -h)), (5, lambda a, b: (a, -h, b)), (2, lambda a, b: (a, h, b)), (4, lambda a, b: (h, a, b)), (3, lambda a, b: (-h, a, b))):
    for a, b in P[n]:
        c = Vector(fn(a, b)); ax = max(range(3), key=lambda i: abs(c[i]) if abs(abs(c[i])-h) < 1e-6 else 0)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.082*S*1.15, segments=20, ring_count=12, location=c); e = fin(bpy.context.object, M_K)
        s = [1, 1, 1]; s[ax] = .22; e.scale = s; e.parent = die
def hc(deg):                 # tinggi pusat saat sudut dadu menyentuh lantai
    r = math.radians(deg); return h*(abs(math.cos(r))+abs(math.sin(r)))*.965
# frame, sudut, lantai (None = kontak bukan di lantai)
K = [(-6, 20, 3.0), (8, 200, 0.), (21.5, 385, 0.), (32.2, 520, 0.), (43, 655, 0.), (HIT, 800, 1.28), (LAND, 1215, DZ), (97, 1330, DZ), (104, 1395, DZ)]
def dz(i):
    f, a, z = K[i]; return z if i in (0, 5) else z+hc(a)
def vx(f):
    v = .355-.055*ss(0, 50, f)
    if f > LAND: v = .20 if f < 97 else .13
    return v
XS = {}; x = -2.0; N = 20
for j in range(0, 125*N): 
    f = j/N; XS[j] = x
    if f < 104: x += vx(f)/N
XROLL = x
def die_at(f):
    f = max(f, -4)
    if f >= 104:
        u = (f-104)/9.; u = max(0, min(1, u)); ph = 45+45*(u*u*(1+.15*(1-u))) if u < 1 else 90
        r = math.radians(ph); R = S/math.sqrt(2)
        t = f-113; wob = 2.2*math.exp(-t*.55)*abs(math.sin(t*1.1)) if t > 0 else 0
        px = XROLL+R*math.sin(r-math.pi/4)
        return Vector((px, YD, DZ+h*(abs(math.cos(r))+abs(math.sin(r))))), 1350+ph-wob, 0
    i = max(k for k in range(len(K)-1) if K[k][0] <= f); a, b = K[i], K[i+1]; T = b[0]-a[0]; t = f-a[0]
    za, zb = dz(i), dz(i+1); v0 = (zb-za)/T+G*T/2
    u = t/T; tilt = (12 if T < 20 else 55)*math.sin(math.pi*u)*(1 if i % 2 else -1)
    xx = XS[max(0, int(round(f*N)))] if f >= 0 else -2+.355*f
    return Vector((xx, YD, za+v0*t-G*t*t/2)), a[1]+(b[1]-a[1])*u, tilt
YAW = math.radians(-20)
for f in FR:
    p, a, t = die_at(f); bake(die, f, p, (math.radians(t), math.radians(a), YAW))
def f_at(x):
    return min(range(0, 104*4), key=lambda j: abs(die_at(j/4)[0].x-x))/4

# ---------- lirik di meja judi ----------
for o, cx, w in letters('aku', SER, 2.1, .2, .025, M_W, .02): o.location = (-3.5+cx, .2, .02)
tl = letters('TARUHAN', BIG, 7.7, .5, .05, M_K, .035)
for o, cx, w in tl:          # rebah menghadap atas, bangun saat dadu lewat
    x = -.9+cx; t0 = f_at(x)-7
    for f in FR:
        a = spring(f-t0); bake(o, f, (x, .95, .03), (math.radians(-90*(1-a)), 0, 0))
def painted(txt, x, y, w, t0, mat, font=SER, z=0., st=1.75):
    for o, cx, ww in letters(txt, font, w, .05, .006, mat, .02):
        for v in o.data.vertices: v.co = (v.co.x, v.co.z*st, -v.co.y)
        for f in FR:
            a = ss(t0+cx*.9, t0+cx*.9+6, f); o.location = (x+cx, y-(1-a)*.35, z-.09+.11*a); o.keyframe_insert('location', frame=f)
painted('tapi', 7.3, -4.05, 2.2, 22, M_W); painted('gak', 9.9, -4.05, 1.85, 28, M_W); painted('pake', 12.15, -4.05, 2.4, 34, M_W)
ul = letters('UANG', BIG, 4.3, .5, .05, M_W, .05)
UX = die_at(HIT)[0].x+S*.62
V = [(.35, .20, .28), (.38, -.165, .33), (.38, .215, .24), (.43, -.15, .29)]; SP = [(-7, 9, 4), (6, 11, -5), (-9, 7, 6), (8, 10, -3)]
for i, (o, cx, w) in enumerate(ul):
    hh = max(v.co.z for v in o.data.vertices)/2
    o.data.materials.append(M_K)     # muka putih, sisi hitam: tetap terbaca di langit terang
    for q_ in o.data.polygons: q_.material_index = 0 if abs(q_.normal.y) > .6 else 1
    for v in o.data.vertices: v.co.z -= hh
    t0 = HIT+i*1.3
    for f in FR:
        t = max(0, f-t0); v = V[i]
        bake(o, f, (UX+cx+v[0]*t, YD+v[1]*t, hh+.02+v[2]*t-G*t*t/2), [math.radians(s*t) for s in SP[i]])

# ---------- meja kerja, malam ----------
dx0, dx1 = 21.3, 35
box(((dx0+dx1)/2, 0, DZ-.18), (dx1-dx0, 6.8, .36), M_DESK, .07)
for x in (dx0+.6, dx1-.6):
    for y in (-2.8, 2.8): box((x, y, DZ-4.3), (.35, .35, 8), M_DESK, .05)
LX = 23.6                    # laptop dengan layar musik
lap = bpy.data.objects.new('laptop', None); sc.collection.objects.link(lap); lap.location = (LX, 1.3, DZ); lap.rotation_euler = (0, 0, .2)
box((0, -.2, .07), (3.1, 2.1, .12), M_L, .05, par=lap)
for r in range(4):
    for c in range(11): box((-1.25+c*.25, -.05-r*.24+.35, .145), (.2, .19, .05), M_K, .02, par=lap)
box((0, -.92, .135), (.9, .42, .012), M_M, .0, par=lap)
box((0, .98, 1.08), (3.1, .1, 2.0), M_L, .05, (-.2, 0, 0), lap)
scr = box((0, .915, 1.08), (2.85, .02, 1.76), M_K, 0, (-.2, 0, 0), lap)
M_G, M_G2 = glow('layar', 1.5), glow('layar2', .45)
for r in range(5):
    y0 = .70-r*.32; cx = -1.3
    while cx < 1.15:
        w = random.uniform(.25, .75); w = min(w, 1.32-cx)
        b = box((cx+w/2, -.02, y0-.05), (w-.05, .012, .22), M_G if random.random() < .4 else M_G2, 0, par=None); b.parent = scr; cx += w
ph = box((0, -.03, 0), (.025, .012, 1.7), M_G, 0); ph.parent = scr
for f in FR: bake(ph, f, (-1.35+f*.018, -.03, 0))
# SUSAH terjepit buku
sl = letters('SUSAH', BIG, 1, .5, .05, M_W, 0.0)
for o, *_ in sl: bpy.data.objects.remove(o)
sl = letters('SUSAH', BIG, 6.0, .55, .05, M_W, .05)
SX = 25.55
book = bpy.data.objects.new('buku', None); sc.collection.objects.link(book)
z = 0
for w, d, t, r, m in ((2.3, 2.6, .42, .03, M_M), (2.1, 2.4, .34, -.05, M_L), (2.2, 2.5, .5, .04, M_K), (1.9, 2.3, .3, -.03, M_L), (2.0, 2.2, .4, .06, M_M)):
    box((w/2, 0, z+t/2), (w, d, t), m, .035, (0, 0, r*.4), book); box((w/2+.04, -.02, z+t/2), (w-.03, d+.01, t-.12), M_W, .0, (0, 0, r*.4), book); z += t
ck = (1.0, -.2, z+.55); cyl(ck, .5, .3, M_L, .05, (math.pi/2, 0, 0), book); cyl((1.0, -.36, z+.55), .42, .03, M_W, 0, (math.pi/2, 0, 0), book)
rod((1.0, -.39, z+.55), (1.17, -.39, z+.70), .025, M_K, book); rod((1.0, -.39, z+.55), (.72, -.39, z+.62), .018, M_K, book)
for s in (-1, 1):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.17, location=(1.0+s*.3, -.2, z+1.08)); e = fin(bpy.context.object, M_M); e.scale.z = .7; e.parent = book
def sq(f): return .27*ss(LAND+3, LAND+27, f)
for f in FR:
    k = 1-sq(f)
    for i, (o, cx, w) in enumerate(sl):
        lean = math.radians((-3, 2.5, -2, 3, -5)[i])*ss(LAND+8, LAND+27, f)
        bake(o, f, (SX+cx*k, 1.25, DZ+.01), (0, lean, 0), (k, 1, 1+sq(f)*.35))
    bake(book, f, (SX+6.0*k+.1, 1.2, DZ))
# kertas dan lirik kecil
box((25.3, -2.25, DZ+.012), (4.6, 2.1, .02), M_W, 0, (0, 0, .05)); box((24.3, -2.0, DZ+.006), (4.2, 2.0, .012), M_L, 0, (0, 0, -.09))
painted('dulu', 23.3, -2.62, 1.7, LAND-2, M_K, z=DZ+.02, st=1.5); painted('hidup', 25.3, -2.55, 2.0, LAND+3, M_K, z=DZ+.02, st=1.5)
# cangkir, pensil, headphone
cyl((31.6, -1.9, DZ+.5), .42, 1.0, M_W, .05, r2=.48); cyl((31.6, -1.9, DZ+.985), .41, .05, M_K, 0); tor((32.12, -1.9, DZ+.52), .27, .075, M_W, (math.pi/2, 0, 0))
rod((28.2, -2.75, DZ+.07), (30.3, -2.45, DZ+.07), .065, M_M); cyl((30.4, -2.435, DZ+.07), .065, .22, M_W, 0, (0, math.pi/2, .14), r2=.005, n=20)
hp = bpy.data.objects.new('hp', None); sc.collection.objects.link(hp); hp.location = (33.4, -.7, DZ+.2); hp.rotation_euler = (0, 0, .5)
bpy.ops.mesh.primitive_torus_add(major_radius=.85, minor_radius=.075, major_segments=56, location=(0, 0, 0)); e = fin(bpy.context.object, M_M); e.parent = hp
for s in (-1, 1): cyl((s*.62, -.62, .08), .38, .3, M_K, .08, (.0, 1.2*s, 0), hp)
# lampu belajar
lb = Vector((31.9, 2.75, DZ)); j1 = lb+Vector((.9, .1, 2.7)); hd = Vector((28.6, .3, DZ+4.25))
cyl(lb+Vector((0, 0, .1)), .7, .2, M_K, .06); rod(lb+Vector((0, 0, .2)), j1, .07, M_K); rod(j1, hd+Vector((.25, .1, .45)), .07, M_K)
bpy.ops.mesh.primitive_uv_sphere_add(radius=.14, location=j1); fin(bpy.context.object, M_L)
cyl(hd+Vector((.1, .05, .2)), .85, .8, M_K, .0, (.12, -.2, 0), r2=.28); M_B = glow('bohlam', 0)
bpy.ops.mesh.primitive_uv_sphere_add(radius=.3, location=hd+Vector((0, 0, -.1))); bulb = fin(bpy.context.object, M_B); bulb.visible_shadow = False

# ---------- cahaya ----------
wd = bpy.data.worlds.new('w'); sc.world = wd; bg = next(n for n in wd.node_tree.nodes if n.type == 'BACKGROUND')
# langit terang untuk kamera, isi cahaya lebih redup untuk benda: bentuk clay tetap punya bayangan
lp = wd.node_tree.nodes.new('ShaderNodeLightPath'); mr = wd.node_tree.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .34
wd.node_tree.links.new(lp.outputs['Is Camera Ray'], mr.inputs['Value']); wd.node_tree.links.new(mr.outputs[0], bg.inputs['Strength'])
def light(kind, loc, tgt, e, size, col=(1, 1, 1)):
    l = bpy.data.lights.new('l', kind); l.energy = e; l.color = col; o = bpy.data.objects.new('l', l); sc.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if kind == 'AREA': l.shape = 'DISK'; l.size = size
    if kind == 'SUN': l.angle = size
    if kind == 'SPOT': l.shadow_soft_size = size
    return l
sun = light('SUN', (-9, -5, 10), (0, 0, 0), 2.6, .12)
spot = light('SPOT', hd+Vector((0, 0, -.3)), (27.4, -.4, DZ), 1, .35, (1, .93, .82)); spot.spot_size = math.radians(118); spot.spot_blend = .7
moon = light('AREA', (20, 7, DZ+7), (28, 0, DZ), 1, 4, (.75, .85, 1))
bE = next(n for n in M_B.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength']
for f in FR:
    n = ss(HIT+6, LAND-3, f); on = ss(LAND-1, LAND+6, f)
    c = [1.75*(1-n)+.010*n, 1.77*(1-n)+.011*n, 1.80*(1-n)+.015*n]; bg.inputs[0].default_value = (*c, 1); bg.inputs[0].keyframe_insert('default_value', frame=f)
    sun.energy = 3.6*(1-n)+.02; sun.keyframe_insert('energy', frame=f)
    spot.energy = 1250*on; spot.keyframe_insert('energy', frame=f); bE.default_value = 9*on; bE.keyframe_insert('default_value', frame=f)
    moon.energy = 900*n; moon.keyframe_insert('energy', frame=f)

# ---------- kamera: satu lintasan, dihaluskan gauss supaya tak ada sentakan ----------
CK = [(-20, (-3.4, -6.2, 1.0), (-2.6, 0, 1.25), -4), (0, (-1.6, -6.6, 1.2), (-.9, 0, 1.1), -4), (14, (1.9, -9.4, 2.3), (2.5, 0, .8), -2), (27, (4.6, -10.6, 3.5), (5.1, -.4, .4), 0),
      (42, (12.8, -10.2, 4.3), (13.2, -1, .1), 2), (54, (17.2, -10.2, 4.0), (17.6, -1, .7), 3)]
for f, dx, up, bk, rl in ((61, 1.2, 1.9, -10.6, 3), (67, 1.2, 1.7, -10.8, 2), (73, 1.0, 1.6, -10.8, 1), (79, .7, 1.8, -10.6, 0), (84, .4, 2.3, -10.4, -1)):
    d = die_at(f)[0]; CK.append((f, (d.x+dx*.6, bk, d.z+up), (d.x+dx, -.8, d.z-.5), rl))
CK += [(92, (26.5, -10.0, DZ+3.2), (26.8, -.4, DZ+.75), -2), (108, (26.8, -9.6, DZ+3.2), (27.0, -.2, DZ+.75), 0), (150, (27.1, -8.3, DZ+2.8), (27.2, 0, DZ+.8), 0)]
def raw(f):
    f = max(CK[0][0], min(CK[-1][0]-.001, f)); i = max(k for k in range(len(CK)-1) if CK[k][0] <= f); a, b = CK[i], CK[i+1]; u = (f-a[0])/(b[0]-a[0])
    return [p+(q-p)*u for p, q in zip((*a[1], *a[2], a[3]), (*b[1], *b[2], b[3]))]
def smooth(f, s=4.2):
    acc = [0]*7; wt = 0
    for k in range(-36, 37):
        d = k/2; w = math.exp(-d*d/(2*s*s)); r = raw(f+d); wt += w; acc = [a+w*c for a, c in zip(acc, r)]
    return [a/wt for a in acc]
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.lens = 32
cam.rotation_mode = 'QUATERNION'; prev = None; path = []
for f in FR:
    r = smooth(f); p, t = Vector(r[:3]), Vector(r[3:6]); qn = (t-p).to_track_quat('-Z', 'Y') @ Euler((0, 0, math.radians(r[6]))).to_quaternion()
    if prev and prev.dot(qn) < 0: qn.negate()
    prev = qn; cam.location = p; cam.rotation_quaternion = qn; cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f); path.append((f, p.copy()))
sc.render.resolution_x, sc.render.resolution_y = W, H; cd.dof.use_dof = True; cd.dof.aperture_fstop = .75; cd.dof.focus_distance = 9
for f in FR:
    cd.dof.focus_distance = (die_at(f)[0]*.45+Vector((die_at(f)[0].x, .9, die_at(f)[0].z))*.55-Vector(smooth(f)[:3])).length; cd.dof.keyframe_insert('focus_distance', frame=f)
v = [(path[i+1][1]-path[i][1]).length for i in range(len(path)-1)]; print('KAMERA kecepatan maks %.3f, perubahan maks per frame %.4f' % (max(v), max(abs(v[i+1]-v[i]) for i in range(len(v)-1))))
from bpy_extras.object_utils import world_to_camera_view as wv
luar = []
for f in range(0, 120, 3):
    sc.frame_set(f); c = wv(sc, cam, die_at(f)[0]); luar += [(f, round(c.x, 2), round(c.y, 2))] if not (.05 < c.x < .95 and .06 < c.y < .94) else []
print('DADU KELUAR LAYAR', luar)
print('KONTAK', [(k[0], round(die_at(k[0])[0].x, 2)) for k in K], 'UANG x', round(UX, 2), 'dadu berhenti', [round(c, 2) for c in die_at(119)[0]])

# ---------- render ----------
r = sc.render; r.engine = 'CYCLES'; cy = sc.cycles; cy.samples = SPP; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .03
cy.use_denoising = True; cy.max_bounces = 4; cy.diffuse_bounces = 3; cy.glossy_bounces = 2; cy.transmission_bounces = 0
pf = bpy.context.preferences.addons['cycles'].preferences
try:
    pf.compute_device_type = 'HIP'; pf.get_devices()
    for d in pf.devices: d.use = d.type == 'HIP'
    if any(d.type == 'HIP' for d in pf.devices): cy.device = 'GPU'
except Exception as ex: print('HIP', ex)
print('DEVICE', cy.device)
r.use_motion_blur = True; r.motion_blur_shutter = .4; r.use_persistent_data = True
r.resolution_x, r.resolution_y = W, H; r.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - High Contrast'
if '--save' in A: bpy.ops.wm.save_as_mainfile(filepath=arg('--save', ''))
for f in ([int(v) for v in arg('--list', '').split(',')] if '--list' in A else range(F0, F1+1, STEP)):
    sc.frame_set(f); r.filepath = f'{OUT}/f_{f:04d}.png'; bpy.ops.render.render(write_still=True)
