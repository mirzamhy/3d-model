"""Makasih Tuhan, 10,75 detik pertama, clay previs: TARUHAN sampai TUANG, satu tarikan kamera.
blender -b --factory-startup --python clay_11detik.py -- --out <dir> [--res 1280x720] [--spp 16]
        [--frames 0-257] [--step 1] [--list 0,8,16] [--save file.blend]
24 fps, 134 BPM (1 ketuk = 10,75 frame). Frame 0-181 sama dengan clay_9detik.py."""
import bpy, sys, math, random
from mathutils import Vector, Quaternion, Matrix
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import huruf as HR
A = sys.argv[sys.argv.index('--')+1:]
def arg(k, d): return A[A.index(k)+1] if k in A else d
OUT = arg('--out', '//frame'); W, H = map(int, arg('--res', '640x360').split('x'))
SPP = int(arg('--spp', 16)); STEP = int(arg('--step', 1)); F0, F1 = map(int, arg('--frames', '0-257').split('-'))
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = 24; sc.frame_start = 0; sc.frame_end = 257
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
M_W, M_L, M_M, M_D, M_K = clay('putih', .80), clay('terang', .55), clay('sedang', .30), clay('felt', .018, .95), clay('hitam', .03, .42)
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
def bake(o, f, loc=None, rot=None, scl=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)
    if scl is not None: o.scale = scl; o.keyframe_insert('scale', frame=f)
AKHIR = 262; FR = range(-4, AKHIR+1)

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
for x, y, n in ((-3.6, 2.6, 9), (-2.7, 2.9, 5), (8.6, 2.6, 7), (9.6, 2.95, 11), (10.5, 2.55, 4), (13.0, 2.7, 6), (-5.6, -3.9, 4), (.5, -2.75, 3), (18.9, 2.5, 8), (17.9, 2.8, 5)): chips(x, y, n)
for i, (x, y, r) in enumerate(((10.3, 1.05, .3), (11.1, 1.25, .05), (11.9, 1.15, -.22))):   # kartu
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

# ---------- lanjutan dadu: SUSAH melenting, dadu mengejar di jalan, masuk pintu, mendarat di atas MENANG ----------
XC, YW, YM = 26.4, 42.0, 60.0     # sumbu jalan, tembok pintu PELUANG, huruf MENANG
LEPAS = 120.5; MH, MW, NL = 4.2, 10.8, 27
ML = HR.susun('MENANG', MW, MH, lambda u: (0, 1+.16*math.cos(2*math.pi*u)), rapat=.06)
XE = XC-MW/2+ML[1][2]; HE = max(p[1] for q in ML[1][1] for p in q)
def getar(f, x):                  # tumpukan chip mengempis lalu membal saat dadu mendarat
    t = f-194-abs(x-XE)*.5
    return 1 if t <= 0 else 1-.13*math.exp(-.16*t)*math.cos(.55*t-.9)*(1-math.exp(-.9*t))*math.exp(-abs(x-XE)/7)*1.5
die0 = die_at; P0 = die0(LEPAS)[0]; R0 = Matrix.Rotation(YAW, 3, 'Z') @ Matrix.Rotation(math.radians(1440), 3, 'Y')
K2 = [(LEPAS, P0.x, P0.y, 0, 0), (131, 26.5, 6.6, 165, 4.0), (140, 25.7, 14.6, 310, 1.5), (150.5, 27.0, 24.0, 480, 1.9), (161, 26.3, 33.5, 640, 1.8), (172, 26.4, 43.6, 800, 1.6), (183, 25.4, 52.4, 925, 1.9), (194, XE, YM, 1055, 3.2)]
def putar_dadu(f):
    if f <= LEPAS: return 0.
    if f >= 194: t = f-194; return 1080-25*math.exp(-.35*t)*math.cos(.5*t)
    i = max(k for k in range(len(K2)-1) if K2[k][0] <= f); a, b = K2[i], K2[i+1]; return a[3]+(b[3]-a[3])*(f-a[0])/(b[0]-a[0])
def rot_dadu(th): return Matrix.Rotation(-math.radians(th), 3, 'X') @ R0
def tumpu(th):
    M = rot_dadu(th); z = max(abs(M[2][0]*a+M[2][1]*b+M[2][2]*c) for a in (-h, h) for b in (-h, h) for c in (-h, h)); return h+(z-h)*.93
def die_at(f):
    if f <= LEPAS: return die0(f)
    th = putar_dadu(f)
    if f >= 194: return Vector((XE, YM, DZ+HE*getar(f, XE)+tumpu(th))), 0, 0
    i = max(k for k in range(len(K2)-1) if K2[k][0] <= f); a, b = K2[i], K2[i+1]; u = (f-a[0])/(b[0]-a[0])
    za = DZ+tumpu(a[3]); zb = DZ+tumpu(b[3])+(HE if b[0] == 194 else 0)
    return Vector((a[1]+(b[1]-a[1])*u, a[2]+(b[2]-a[2])*u, za+(zb-za)*u+4*b[4]*u*(1-u))), 0, 0
# ---------- lanjutan dadu: dari atas MENANG, dua lompatan, nyemplung ke gelas huruf A ----------
XT, YT, TW, TH_, TZ = 39.5, 55.6, 14.0, 3.0, 4.75    # kata TUANG: pusat, lebar, tinggi, tinggi alas dari lantai
TL = HR.susun('TUANG', TW, TH_, lambda u: (0, 1+.10*math.cos(2*math.pi*u)), ('wajik',), rapat=.05)
KUCUR = [.0, .0, -.33, -.31, .0]                      # titik kucur relatif lebar huruf (kaki kiri untuk A dan N)
XG = [XT-TW/2+cx+kc*w for (c, ko, cx, w), kc in zip(TL, KUCUR)]; SG = 1.15; NYEMPLUNG = 247
die9, putar9 = die_at, putar_dadu
K4 = [(216, 0, 0, 1080, 0), (226, 35.6, 54.6, 1235, .7), (236.5, 37.4, 52.6, 1400, .8), (NYEMPLUNG, XG[2], YT, 1585, 2.7)]
def putar_dadu(f):
    if f <= 216: return putar9(f)
    if f >= NYEMPLUNG: t = f-NYEMPLUNG; return 1585+22*(1-math.exp(-.2*t))+9*math.exp(-.08*t)*math.sin(.45*t)
    i = max(k for k in range(3) if K4[k][0] <= f); a, b = K4[i], K4[i+1]; return a[3]+(b[3]-a[3])*(f-a[0])/(b[0]-a[0])
def die_at(f):
    if f <= 216: return die9(f)
    if f >= NYEMPLUNG:
        t = f-NYEMPLUNG; return Vector((XG[2], YT, DZ+2.50+.52*ss(NYEMPLUNG+3, 257, f)-.55*math.exp(-.22*t)*math.sin(.52*t))), 0, 0
    i = max(k for k in range(3) if K4[k][0] <= f); a, b = K4[i], K4[i+1]; u = (f-a[0])/(b[0]-a[0]); p0 = die9(216)[0]
    ax_, ay_ = (p0.x, p0.y) if i == 0 else a[1:3]; za = p0.z if i == 0 else DZ+tumpu(a[3]); zb = DZ+tumpu(b[3]) if i < 2 else DZ+2.50
    return Vector((ax_+(b[1]-ax_)*u, ay_+(b[2]-ay_)*u, za+(zb-za)*u+4*b[4]*u*(1-u))), 0, 0

pe = None
for f in FR:
    if f <= LEPAS: pe = die.rotation_euler.copy() if False else pe; continue
    if pe is None: p_, a_, t_ = die0(120); from mathutils import Euler; pe = Euler((math.radians(t_), math.radians(a_), YAW))
    pe = rot_dadu(putar_dadu(f)).to_euler('XYZ', pe); bake(die, f, die_at(f)[0], pe.copy())

# ---------- kamera: satu tarikan. Kunci = frame, posisi, sasaran, arah atas, miring, lensa ----------
Z3 = (0, 0, 1)
CK = [(-24, (-4.4, -4.3, .36), (-2.6, .9, 1.45), Z3, -9, 20), (0, (-3.1, -4.6, .36), (-1.3, .9, 1.5), Z3, -9, 20),        # merayap di atas felt
      (9, (-.3, -5.2, .5), (1.5, .9, 1.4), Z3, -6, 20), (19, (2.9, -6.3, 1.25), (3.3, .9, 1.15), Z3, 2, 20),
      (26, (6.0, -6.9, 4.6), (6.5, -1.3, .3), Z3, 7, 20),                                                                  # terangkat
      (33, (9.9, -5.3, 7.7), (10.6, -2.95, 0), (.12, 1, 0), 0, 22), (39, (10.2, -4.4, 7.7), (11.2, -2.6, 0), (.35, 1, .05), 0, 21),   # tepat dari atas, mulai berputar
      (47, (9.6, -2.1, 4.1), (15.6, -1.1, .9), Z3, -7, 21), (54, (11.2, -1.4, 2.7), (16.4, -1.1, 1.15), Z3, 0, 21),    # menukik ke belakang dadu
      (60, (13.8, -1.3, 3.0), (18.4, -1.1, 1.5), Z3, 5, 18), (67, (17.0, -1.4, 4.5), (20.8, -1.1, .2), Z3, 6, 17),        # menembus UANG
      (73, (20.3, -1.6, 5.0), (22.7, -1.25, -5), (.8, .75, .35), 0, 17), (80, (23.4, -2.5, 2.2), (24.6, -1.6, DZ), (.2, 1, 0), 0, 18),   # terjun, badan berputar 90 derajat
      (88, (25.5, -4.3, DZ+5.3), (26.1, -1.6, DZ), (-.08, 1, .2), 0, 20), (98, (26.1, -6.9, DZ+3.7), (26.6, -.5, DZ+.6), Z3, -3, 22),
      (110, (26.8, -7.2, DZ+3.15), (27.15, .0, DZ+.75), Z3, 1, 23), (120, (26.975, -6.95, DZ+3.05), (27.21, .075, DZ+.775), Z3, 1.5, 23.2),
      (127, (26.5, -4.8, DZ+3.9), (26.5, 3.0, DZ+1.9), Z3, -2, 21), (134, (25.9, 1.0, DZ+4.9), (26.3, 9.5, DZ+.6), Z3, -9, 20),       # melompati SUSAH
      (142, (25.9, 7.6, DZ+3.6), (26.5, 17.5, DZ+.6), Z3, -5, 19), (151, (26.9, 15.8, DZ+2.4), (26.4, 30, DZ+2.4), Z3, 5, 19),       # mengejar di jalan
      (160, (26.5, 24.6, DZ+2.0), (26.4, 42, DZ+3.2), Z3, 0, 20), (168, (26.35, 34.6, DZ+2.5), (26.4, 48, DZ+2.4), Z3, 0, 19),       # masuk pintu U
      (175, (26.4, 42.4, DZ+4.6), (26.5, 51.8, DZ+.3), Z3, -1, 19), (184, (25.2, 47.4, DZ+4.0), (26.3, 60, DZ+1.7), Z3, -6, 20),
      (195, (23.9, 51.0, DZ+1.5), (26.2, 60, DZ+2.9), Z3, -5, 21), (207, (25.5, 50.2, DZ+1.7), (26.6, 60, DZ+2.8), Z3, 0, 22), (216, (26.18, 49.98, DZ+1.864), (26.68, 60, DZ+2.745), Z3, .8, 22), (223, (29.4, 50.6, DZ+2.2), (34.6, 58.0, DZ+2.7), Z3, -5, 22),       # menoleh ke tulisan
      (230, (32.9, 49.2, DZ+2.7), (36.0, 57.6, DZ+3.1), Z3, -3, 21), (237, (36.4, 46.4, DZ+1.7), (37.6, 55.6, DZ+4.0), Z3, 5, 21),       # terbang di depan gelas
      (244, (39.2, 44.5, DZ+1.6), (39.6, 55.6, DZ+4.3), Z3, 3, 21), (251, (40.4, 44.3, DZ+2.4), (39.7, 55.6, DZ+4.3), Z3, 0, 21), (285, (42.8, 45.6, DZ+4.8), (39.7, 56, DZ+4.1), Z3, -4, 22)]
def arah(p, t, up, rl):
    d = (Vector(t)-Vector(p)).normalized(); x = d.cross(Vector(up)).normalized(); y = x.cross(d)
    return Matrix((x, y, -d)).transposed().to_quaternion() @ Quaternion((0, 0, 1), math.radians(rl))
CQ = []
for k in CK:
    q_ = arah(*k[1:5])
    if CQ and CQ[-1].dot(q_) < 0: q_.negate()
    CQ.append(q_)
def raw(f):
    f = max(CK[0][0], min(CK[-1][0]-.001, f)); i = max(k for k in range(len(CK)-1) if CK[k][0] <= f); a, b = CK[i], CK[i+1]; u = (f-a[0])/(b[0]-a[0])
    fa, fb = (Vector(a[2])-Vector(a[1])).length, (Vector(b[2])-Vector(b[1])).length
    return [p+(q-p)*u for p, q in zip((*a[1], *CQ[i], a[5], fa), (*b[1], *CQ[i+1], b[5], fb))]
def smooth(f, s=3.6):        # rata-rata gauss: posisi, putaran, lensa sekaligus
    acc = [0]*9; wt = 0
    for k in range(-30, 31):
        d = k/2; w = math.exp(-d*d/(2*s*s)); r = raw(f+d); wt += w; acc = [a+w*c for a, c in zip(acc, r)]
    return [a/wt for a in acc]
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.rotation_mode = 'QUATERNION'; cd.dof.use_dof = True; cd.dof.aperture_fstop = 1.1; CAM = {}
sc.render.resolution_x, sc.render.resolution_y = W, H; path = []; prev = None; putar = []
for f in FR:
    r = smooth(f); p, qn = Vector(r[:3]), Quaternion(r[3:7]).normalized(); CAM[f] = p
    cam.location = p; cam.rotation_quaternion = qn; cd.lens = r[7]; cd.dof.focus_distance = r[8]
    for w_ in ('location', 'rotation_quaternion'): cam.keyframe_insert(w_, frame=f)
    cd.keyframe_insert('lens', frame=f); cd.dof.keyframe_insert('focus_distance', frame=f); path.append(p)
    if prev: putar.append(math.degrees(prev.rotation_difference(qn).angle))
    prev = qn
v = [(b-a).length for a, b in zip(path, path[1:])]
print('KAMERA maks/frame: geser %.2f, ubah geser %.3f, putar %.1f der, ubah putar %.2f der' % (max(v), max(abs(b-a) for a, b in zip(v, v[1:])), max(putar), max(abs(b-a) for a, b in zip(putar, putar[1:]))))
from bpy_extras.object_utils import world_to_camera_view as wv
luar = []
for f in range(200, 258, 2):
    sc.frame_set(f); c = wv(sc, cam, die_at(f)[0]); luar += [(f, round(c.x, 2), round(c.y, 2))] if not (.04 < c.x < .96 and .05 < c.y < .95 and c.z > 0) else []
print('DADU KELUAR LAYAR', luar)

# ---------- lirik di meja judi (huruf dari huruf.py) ----------
def tulis(ss_, f0, f1, tempat):
    """Goresan ditulis berurutan dari f0 ke f1. Kembalikan jadwal [(mulai, selesai, goresan)]."""
    pj = [sum(math.dist(a[:2], b[:2]) for a, b in zip(s, s[1:]))+.25 for s in ss_]; tot = sum(pj); t = f0; jd = []
    for s, l in zip(ss_, pj):
        e = t+(f1-f0)*l/tot; o = tempat(s); cu = o.data
        for f in FR:
            u = max(0, min(1, (f-t)/(e-t))); cu.bevel_factor_end = u; cu.keyframe_insert('bevel_factor_end', frame=f)
            o.hide_render = u <= 0; o.keyframe_insert('hide_render', frame=f)
        jd.append((t, e, s)); t = e
    return jd
def tegak(s): o = HR.kuas('aku', s, .15, M_K); o.location = (-3.75, .15, .75); return o
tulis(HR.goresan('aku', 2.5), -14, 2, tegak)
# TARUHAN: poster dangdut, lubang huruf = lambang kartu, pelat putih di belakang
tl = HR.susun('TARUHAN', 8.2, 2.25, lambda u: (0, 1.10-.40*math.sin(math.pi*u)**1.2+.14*u), ('sekop', 'hati', 'wajik'))
pantul = [(k[0], die_at(k[0])[0].x) for k in K[1:5]]
for i, (c, ko, cx, w) in enumerate(tl):
    o = HR.pahat('T_'+c, ko, .5, M_K, empuk=.09, seed=i); b = HR.pahat('T_pelat_'+c, ko, .34, M_W, lebih=.10, y=.22, bulat=.08, seed=i); b.parent = o
    x = -.9+cx; t0 = f_at(x)-12; sg = 1 if i % 2 else -1
    for f in FR:
        t = f-t0; a = 0 if t <= 0 else 1-math.exp(-.27*t)*math.cos(.47*t)
        sz = 1+(.34*math.exp(-.20*t)*math.sin(.62*t) if t > 0 else 0); tw = 16*sg*math.exp(-.16*t)*math.sin(.42*t) if t > 0 else 0
        hop = 0
        for fb, xb in pantul:         # meja bergetar tiap dadu memantul: huruf terdekat ikut lompat
            u = (f-fb-abs(x-xb)*.8)/8
            if 0 < u < 1 and t > 9: hop += .55*math.exp(-abs(x-xb)/1.8)*4*u*(1-u)
        bake(o, f, (x, .95, .12+hop), (math.radians(-90*(1-a)), math.radians(tw*.45), math.radians(tw)), (sz**-.5, sz**-.5, sz))
# tapi gak pake: kapur di atas felt
def felt(s):
    o = HR.kuas('kapur', s, .15, M_W, .3, True); o.location = (7.35, -3.75, .02); o.rotation_euler = (0, 0, math.radians(4)); return o
tulis(HR.goresan('tapi gak pake', 7.0, goyang=.09), 17, 35, felt)
# UANG: tiap huruf setumpuk lembar uang, menghadang dadu
UW, UH, NS = 5.2, 2.15, 9
ul = HR.susun('UANG', UW, UH, lambda u: (0, 1+.08*math.sin(7*u)), ('wajik',)); UX = die_at(HIT)[0].x+S*.62+.27; R1 = random.Random(5); uang = []; dekat = 9
for i, (c, ko, cx, w) in enumerate(ul):
    yc = YD-(cx-UW/2)
    for j in range(NS):
        pl = j in (1, 2); o = HR.lembar(f'U_{c}{j}', ko, .045, M_K if pl else (M_W if j % 2 == 0 else M_M), lebih=.075 if pl else 0)
        if j == 0:
            for le, m, yy in ((-.055, M_K, -.028), (-.085, M_W, -.036)):
                q_ = HR.lembar('bingkai', ko, .012, m, lebih=le, y=yy); q_.parent = o; q_.location = (0, 0, -UH/2)
        for v_ in o.data.vertices: v_.co.z -= UH/2
        sd = 1 if yc > YD else -1; vv = Vector(((.20+.62*(j/(NS-1))**.8)*R1.uniform(.9, 1.1), sd*R1.uniform(.05, .42)+R1.uniform(-.08, .08), R1.uniform(.12, .62)))
        sp = [R1.uniform(-9, 9), R1.uniform(-11, 11), R1.uniform(-7, 7)]; ph, om = R1.uniform(0, 6.3), R1.uniform(.16, .30)
        t0 = HIT+abs(yc-YD)*.8+(NS-1-j)*.22; yb = 3.0+R1.uniform(-.3, .2) if j % 4 == 3 else 7.5; ts = 27+(NS-j)*.75+i*1.0; dg, kd = .0175, .055; diam = None
        for f in FR:
            u = ss(ts, ts+10, f); t = max(0, f-t0); e = (1-math.exp(-kd*t))/kd
            p = Vector((UX-.27+j*.06+7*(1-u), yc+(.012*math.sin(j*5+i)), UH/2+.1+2.6*(1-u)*(1-u)))     # lembar dihitung satu-satu ke tumpukan
            rt = [0, 0, 0]
            if t > 0:
                p += Vector((vv.x*e, vv.y*e, vv.z*e-dg/kd*(t-e))); am = 1-math.exp(-.08*t)
                p.x += .45*am*math.sin(om*t+ph); p.y += .45*am*math.cos(om*t*.8+ph)
                rt = [math.radians(s*(1-math.exp(-.035*t))/.035)+am*.5*math.sin(om*t+ph) for s in sp]
                if 20.8 < p.x < 35 and p.z < DZ+5: p.y += (yb-p.y)*ss(0, 1, (DZ+5-p.z)/2.4)     # jangan menimpa SUSAH
                lt = .06+j*.02 if p.x < X1 and -5 < p.y < 3.6 else (DZ+.05+j*.02 if 21.4 < p.x < 34.9 and abs(p.y) < 3.3 else None)
                if diam: p, rt = diam
                elif lt is not None and lt-.8 < p.z < lt+1.2:           # rebah saat menyentuh meja
                    w_ = ss(0, 1, 1-(p.z-lt)/1.2); fl = math.pi*(round((rt[0]-math.pi/2)/math.pi)+.5); rt = [rt[0]+(fl-rt[0])*w_, rt[1]+(math.pi*round(rt[1]/math.pi)-rt[1])*w_, rt[2]]
                    if p.z <= lt: p.z = lt; diam = (p.copy(), rt)
                if not diam:
                    ax_ = die_at(f)[0]-CAM[f]; L_ = ax_.length; ax_ /= L_; s_ = (p-CAM[f]).dot(ax_)      # lorong pandang ke dadu selalu terbuka
                    pr = p-CAM[f]-ax_*s_; r_ = pr.length; mn = 1.25+.30*max(0, s_)
                    if r_ < mn: p = p+pr/max(r_, .05)*(mn-r_)*ss(3, 14, t)*ss(-1.5, .5, s_)*(1-ss(L_, L_+2.5, s_))
                    d = p-CAM[f]; l = d.length                          # menyingkir halus dari lensa
                    if l < 2.6: p = p+d/l*(2.6-l)*.75
                    dekat = min(dekat, (p-CAM[f]).length)
            kc = 1 if t == 0 else max(.001, ss(DZ+5.3, DZ+7.1, p.z))      # habis di gelap sebelum sampai meja kerja, tidak menutupi SUSAH
            bake(o, f, p, (rt[0], rt[1], rt[2]-math.pi/2), (kc, kc, kc))
print('LEMBAR terdekat ke lensa %.2f' % dekat, 'UANG x %.2f' % UX)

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
# SUSAH: bengkak, retak, melorot, dihimpit buku
SX = 25.55; SW = 5.9; SH = 2.05
RT = {0: [[(-.45, 1.75), (-.25, 1.5), (-.42, 1.3), (-.2, 1.12)]], 3: [[(.28, .05), (.2, .4), (.42, .7), (.26, 1.05)]], 4: [[(.42, 2.0), (.34, 1.65), (.5, 1.4), (.34, 1.15), (.44, .9)]], 1: [[(-.3, .1), (-.12, .35), (-.2, .6)]]}
sl = []
for i, (c, ko, cx, w) in enumerate(HR.susun('SUSAH', SW, SH, lambda u: (0, 1-.09*math.sin(9*u)), ('-',), rapat=.05, goyang=[(1, 2), (.95, -1), (1.0, 2), (1, -1), (1.02, 1)])):
    o = HR.pahat('S_'+c, ko, .55, M_W, empuk=.15, bulat=.16, penyok=.034, retak=RT.get(i, ()), seed=i+9)
    zz = min(v_.co.z for v_ in o.data.vertices)
    for v_ in o.data.vertices: v_.co.z -= zz
    o.shape_key_add(name='asli'); k1 = o.shape_key_add(name='melorot'); k2 = o.shape_key_add(name='bungkuk'); k1.slider_min = k2.slider_min = -1
    for a_, b_, v_ in zip(k1.data, k2.data, o.data.vertices):
        x_, y_, z_ = v_.co; h_ = z_/SH
        a_.co = (x_*(1+.10*(1-h_)**2-.04*h_), y_*(1+.45*(1-h_)**2), z_*(.88-.05*x_*(1 if i % 2 else -1)))
        b_.co = (x_+-.20*h_*h_, y_-.22*h_*h_, z_*(1-.05*h_))
    sl.append((o, cx, w, k1, k2))
book = bpy.data.objects.new('buku', None); sc.collection.objects.link(book)
z = 0
for w, d, t, r, m in ((2.3, 2.6, .42, .03, M_M), (2.1, 2.4, .34, -.05, M_L), (2.2, 2.5, .5, .04, M_K), (1.9, 2.3, .3, -.03, M_L), (2.0, 2.2, .4, .06, M_M)):
    box((w/2, 0, z+t/2), (w, d, t), m, .035, (0, 0, r*.4), book); box((w/2+.04, -.02, z+t/2), (w-.03, d+.01, t-.12), M_W, .0, (0, 0, r*.4), book); z += t
ck = (1.0, -.2, z+.55); cyl(ck, .5, .3, M_L, .05, (math.pi/2, 0, 0), book); cyl((1.0, -.36, z+.55), .42, .03, M_W, 0, (math.pi/2, 0, 0), book)
rod((1.0, -.39, z+.55), (1.17, -.39, z+.70), .025, M_K, book); rod((1.0, -.39, z+.55), (.72, -.39, z+.62), .018, M_K, book)
for s in (-1, 1):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.17, location=(1.0+s*.3, -.2, z+1.08)); e = fin(bpy.context.object, M_M); e.scale.z = .7; e.parent = book
def sisa(f): t = f-LEPAS; return 1 if t <= 0 else math.exp(-.20*t)*math.cos(.60*t)     # himpitan lepas: melenting balik
def sq(f): return .15*ss(LAND+3, LAND+24, f)*sisa(f)
for f in FR:
    k = 1-sq(f); g_ = ss(LAND+4, LAND+22, f)*sisa(f)
    for i, (o, cx, w, k1, k2) in enumerate(sl):
        t = f-LAND-1-abs(cx-1.5)*.7; lompat = .30*4*(t/9)*(1-t/9) if 0 < t < 9 else 0; tl_ = (f-LEPAS-(4-i)*.5)/10; lompat += .75*4*tl_*(1-tl_) if 0 < tl_ < 1 else 0            # kaget saat dadu jatuh
        q_ = f-LAND-6-(4-i)*2.0; m = 0 if q_ <= 0 else (1-math.exp(-.16*q_)*math.cos(.38*q_))*sisa(f)       # himpitan merambat dari buku
        gt = 1.1*math.sin(f*2.3+i*2)*ss(LAND+6, LAND+12, f)*(1-ss(LAND+20, LAND+27, f))
        bake(o, f, (SX+cx*k, 1.25, DZ+.01+lompat), (0, math.radians((-1.5, .5, -1.5, -.5, -1.5)[i]*g_+gt), math.radians((6, -5, 4, -6, 3)[i]*g_)), (1-sq(f), 1, 1+sq(f)*.3))
        k1.value = m*.9; k1.keyframe_insert('value', frame=f); k2.value = m*.8; k2.keyframe_insert('value', frame=f)
    bake(book, f, (SX+SW*k+.34+1.3*(1-sisa(f))*(f > LEPAS), 1.2, DZ))
# dulu hidup: pensil menulis di kertas
box((26.2, -2.35, DZ+.012), (5.0, 2.2, .02), M_W, 0, (0, 0, .05)); box((25.2, -2.05, DZ+.006), (4.2, 2.0, .012), M_L, 0, (0, 0, -.09))
KX, KY = 24.15, -2.72; TK = math.radians(3)
def kertas(s): o = HR.kuas('tinta', s, .105, M_K, .22, True); o.location = (KX, KY, DZ+.03); o.rotation_euler = (0, 0, TK); return o
jd = tulis(HR.goresan('dulu hidup', 4.2, goyang=.09), LAND-9, LAND+12, kertas)
pen = bpy.data.objects.new('pensil', None); sc.collection.objects.link(pen); pen.rotation_mode = 'QUATERNION'; pen.scale = (.8, .8, .8)
cyl((0, 0, .17), .012, .34, M_W, 0, par=pen, r2=.085, n=6); cyl((0, 0, 1.45), .085, 2.25, M_M, 0, par=pen, n=6); cyl((0, 0, 2.66), .088, .2, M_K, .01, par=pen, n=24); cyl((0, 0, .035), .004, .07, M_K, 0, par=pen, r2=.018, n=12)
def ujung(f):
    if f <= jd[0][0]: s, u = jd[0][2], 0
    else:
        a, e, s = [j for j in jd if j[0] <= f][-1]; u = min(1, (f-a)/(e-a))
    L = [0]
    for a_, b_ in zip(s, s[1:]): L.append(L[-1]+math.dist(a_[:2], b_[:2]))
    n = next((k for k, l in enumerate(L) if l >= u*L[-1]), len(s)-1); x_, y_ = s[n][:2]
    return Vector((KX+x_*math.cos(TK)-y_*math.sin(TK), KY+x_*math.sin(TK)+y_*math.cos(TK), DZ+.05))
for f in FR:
    p = sum((ujung(f+d) for d in (-1, -.5, 0, .5, 1)), Vector())/5; e = ss(LAND+12, LAND+21, f); da = 1-ss(LAND-15, LAND-8, f)
    q0 = Vector((.95+.10*math.sin(f*.9), .10, .62)).to_track_quat('Z', 'Y'); q1 = Vector((1, .16, .012)).to_track_quat('Z', 'Y')
    pen.location = p.lerp(Vector((29.2, -2.5, DZ+.075)), e)+Vector((.5*da, 0, 1.6*da+.5*math.sin(math.pi*e))); pen.rotation_quaternion = q0.slerp(q1, e)
    pen.keyframe_insert('location', frame=f); pen.keyframe_insert('rotation_quaternion', frame=f)
# cangkir, pensil, headphone
cyl((31.6, -1.9, DZ+.5), .42, 1.0, M_W, .05, r2=.48); cyl((31.6, -1.9, DZ+.985), .41, .05, M_K, 0); tor((32.12, -1.9, DZ+.52), .27, .075, M_W, (math.pi/2, 0, 0))
hp = bpy.data.objects.new('hp', None); sc.collection.objects.link(hp); hp.location = (33.4, -.7, DZ+.2); hp.rotation_euler = (0, 0, .5)
bpy.ops.mesh.primitive_torus_add(major_radius=.85, minor_radius=.075, major_segments=56, location=(0, 0, 0)); e = fin(bpy.context.object, M_M); e.parent = hp
for s in (-1, 1): cyl((s*.62, -.62, .08), .38, .3, M_K, .08, (.0, 1.2*s, 0), hp)
# lampu belajar
lb = Vector((31.9, 2.75, DZ)); j1 = lb+Vector((.9, .1, 2.7)); hd = Vector((28.6, .3, DZ+4.25))
cyl(lb+Vector((0, 0, .1)), .7, .2, M_K, .06); rod(lb+Vector((0, 0, .2)), j1, .07, M_K); rod(j1, hd+Vector((.25, .1, .45)), .07, M_K)
bpy.ops.mesh.primitive_uv_sphere_add(radius=.14, location=j1); fin(bpy.context.object, M_L)
cyl(hd+Vector((.1, .05, .2)), .85, .8, M_K, .0, (.12, -.2, 0), r2=.28); M_B = glow('bohlam', 0)
bpy.ops.mesh.primitive_uv_sphere_add(radius=.3, location=hd+Vector((0, 0, -.1))); bulb = fin(bpy.context.object, M_B); bulb.visible_shadow = False

# ================= KEJAR SEMUA PELUANG =================
BARU0 = set(bpy.data.objects)
from bpy import context as C_
def tepi_bulat(w, d, r, n=7):
    out = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for k in range(n+1):
            a = math.radians(a0+90*k/n); out.append((sx*(w/2-r)+r*math.cos(a), sy*(d/2-r)+r*math.sin(a)))
    return out
def keping(nama, w, d, t, r, mat, mat2=None, b=.028):
    """Chip bertumpuk: prisma bersudut bulat, pinggirnya tumpul."""
    o_, i_ = tepi_bulat(w, d, r), tepi_bulat(w-2*b, d-2*b, max(r-b, .01)); n = len(o_); V = []
    for ring, z in ((i_, 0), (o_, b), (o_, t-b), (i_, t)): V += [(x, y, z) for x, y in ring]
    F = [tuple(range(n-1, -1, -1)), tuple(range(3*n, 4*n))]+[(s*n+k, s*n+(k+1) % n, (s+1)*n+(k+1) % n, (s+1)*n+k) for s in range(3) for k in range(n)]
    me = bpy.data.meshes.new(nama); me.from_pydata(V, [], F); me.update(); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = p.index > 1
    me.set_sharp_from_angle(angle=.9); ob = bpy.data.objects.new(nama, me); sc.collection.objects.link(ob); return ob
box((XC, (3.75+YW+.2)/2, DZ-.4), (6.6, YW+.2-3.75, .8), M_D, .06)                       # jalan
for s in (-1, 1):
    for i in range(13): box((XC+s*2.85, 5.2+i*2.85, DZ+.008), (.13, 1.5, .02), M_L, 0)
def jalan(y0, skala, lebar, mat, tb=.14):
    def buat(s):
        o = HR.kuas('marka', s, tb, mat, .16, True); o.location = (XC-lebar/2, y0, DZ+.015); o.scale = (1, skala, .16); return o
    return buat
tulis(HR.goresan('kejar', 4.3, goyang=.05), 117, 131, jalan(10.6, 2.5, 4.3, M_W))
tulis(HR.goresan('semua', 4.6, goyang=.05), 128, 142, jalan(20.0, 3.3, 4.6, M_W))
# PELUANG: tujuh pintu, hurufnya lubang bercahaya
DW, DH = 2.9, 6.3; pl = HR.susun('PELUANG', 7*DW*.93, DH*.80, None, ('sekop', 'wajik')); M_P = clay('pintu', .34, .6); M_KS = clay('kusen', .05, .7)
for i, (c, ko, cx, w) in enumerate(pl):
    lb = DW*.80; k_ = min(1.12, lb/w); isi = [[(DW/2+a*k_, b+DH*.10) for a, b in q] for q in ko]
    d_ = HR.lembar('pintu_'+c, [[(.03, .03), (DW-.03, .03), (DW-.03, DH-.03), (.03, DH-.03)]]+isi, .34, M_P)
    mg = glow('cahaya_'+c, 0); e_ = next(n for n in mg.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength']
    if i > 3:                                   # pintu kanan berengsel di kanan supaya jalan masuk terbuka lebar
        for v_ in d_.data.vertices: v_.co.x -= DW
    g_ = box((DW/2-DW*(i > 3), .15, DH/2), (DW-.2, .02, DH-.2), mg, 0); g_.parent = d_
    x0 = XC-3.5*DW+i*DW; tn = 137+i*1.9; tb_ = 159+abs(i-3)*1.7
    for f in FR:
        if f < 118: continue
        t = f-tn; nyala = 0 if t < 0 else (1-math.exp(-.55*t))*(1+.9*math.exp(-.30*t)); e_.default_value = 2.6*nyala; e_.keyframe_insert('default_value', frame=f)
        maju = -.95*math.exp(-.20*t)*math.sin(.50*t) if t > 0 else 0                      # pintu terdorong cahaya lalu membal
        v_ = f-tb_; ayun = 0 if v_ <= 0 else 104*(1-math.exp(-.30*v_)*(math.cos(.22*v_)+.5*math.sin(.22*v_)))
        kn = i > 3; bake(d_, f, (x0+DW*kn, YW+maju, DZ), (0, 0, math.radians(-ayun if kn else ayun)))
XL, XR, YB, ZT = 4, 49, 92, 26
box(((XL+XC-3.5*DW)/2, YW+.2, DZ+ZT/2), (XC-3.5*DW-XL, .4, ZT), M_KS, 0); box(((XR+XC+3.5*DW)/2, YW+.2, DZ+ZT/2), (XR-XC-3.5*DW, .4, ZT), M_KS, 0)
box((XC, YW+.2, DZ+(DH+ZT)/2), (7*DW, .4, ZT-DH), M_KS, 0)

# ================= SEKARANG KU MENANG =================
M_R = bpy.data.materials.new('ruang'); nt = M_R.node_tree; nt.nodes.clear(); N_ = nt.nodes.new
em, ou, lp2, mr2, ge, mu, wo = N_('ShaderNodeEmission'), N_('ShaderNodeOutputMaterial'), N_('ShaderNodeLightPath'), N_('ShaderNodeMapRange'), N_('ShaderNodeNewGeometry'), N_('ShaderNodeMath'), None
em.inputs[0].default_value = (1, 1.01, 1.03, 1); mr2.inputs['To Min'].default_value = .62; mr2.inputs['To Max'].default_value = 1.75; mu.operation = 'MULTIPLY_ADD'
nt.links.new(lp2.outputs['Is Camera Ray'], mr2.inputs['Value']); nt.links.new(ge.outputs['Backfacing'], mu.inputs[0]); mu.inputs[1].default_value = -1; mu.inputs[2].default_value = 1; saklar = N_('ShaderNodeMath'); saklar.operation = 'MULTIPLY'
for f in range(120, 162): saklar.inputs[1].default_value = ss(149, 158, f); saklar.inputs[1].keyframe_insert('default_value', frame=f)
m3 = N_('ShaderNodeMath'); m3.operation = 'MULTIPLY'; nt.links.new(mr2.outputs[0], m3.inputs[0]); nt.links.new(mu.outputs[0], m3.inputs[1]); nt.links.new(m3.outputs[0], saklar.inputs[0]); nt.links.new(saklar.outputs[0], em.inputs[1]); nt.links.new(em.outputs[0], ou.inputs[0])
def dinding(v):
    me = bpy.data.meshes.new('ruang'); me.from_pydata(v, [], [(0, 1, 2, 3)]); me.materials.append(M_R); o = bpy.data.objects.new('ruang', me); sc.collection.objects.link(o); me.update()
    t = Vector((XC, 65, DZ+8))-Vector(v[0]); 
    if me.polygons[0].normal.dot(t) < 0: me.flip_normals()
z0, z1 = DZ-.02, DZ+ZT; y0 = YW+.45
dinding([(XL, YB, z0), (XR, YB, z0), (XR, YB, z1), (XL, YB, z1)]); dinding([(XL, y0, z0), (XL, YB, z0), (XL, YB, z1), (XL, y0, z1)]); dinding([(XR, y0, z0), (XR, YB, z0), (XR, YB, z1), (XR, y0, z1)]); dinding([(XL, y0, z1), (XR, y0, z1), (XR, YB, z1), (XL, YB, z1)])
M_F = clay('lantai', .62, .6); box(((XL+XR)/2, (YW+.2+YB)/2, DZ-.2), (XR-XL, YB-YW-.2, .4), M_F, 0)
tulis(HR.goresan('sekarang ku', 6.6, goyang=.06), 155, 172, jalan(50.0, 2.3, 6.6, M_K, .14))
# MENANG: tumpukan chip kemenangan, disusun lapis demi lapis
def lapis(ko, z):
    X = []
    for q in ko:
        for (ax, ay), (bx, by) in zip(q, q[1:]+q[:1]):
            if (ay > z) != (by > z): X.append(ax+(z-ay)*(bx-ax)/(by-ay))
    X.sort(); return [(a, b) for a, b in zip(X[::2], X[1::2]) if b-a > .16]
R2 = random.Random(11)
for i, (c, ko, cx, w) in enumerate(ML):
    hh = max(p[1] for q in ko for p in q); n_ = round(hh/MH*NL); tb = hh/n_; xb = XC-MW/2+cx
    for l in range(n_):
        for a, b in lapis(ko, (l+.5)*tb):
            wd_ = b-a+.05; o = keping('chip_'+c, wd_, .98, tb*1.03, min(wd_, .98)*.46, M_W if l in (1, n_-2) else M_K)
            tl_ = 232.5+(5-i)*.7+(1-l/n_)*2.5; vl_ = (R2.uniform(.25, .85) if R2.random() < .30 else R2.uniform(-.95, -.35), R2.uniform(.12, .50), R2.uniform(.45, .62)+.42*l/n_); wl_ = [R2.uniform(-.30, .30) for _ in range(3)]      # tumpukan bubar jadi hujan chip saat pesta
            t0 = 170+i*1.1+l*.46; dx, dy, rz = R2.uniform(-.012, .012), R2.uniform(-.03, .03), R2.uniform(-.012, .012); tz = R2.uniform(-1, 1)
            for f in range(166, FR[-1]+1):
                u = max(0, min(1, (f-t0)/6.5)); jt = (1-u*u); gt = getar(f, xb)
                if f > tl_:
                    t = f-tl_; bake(o, f, (xb+(a+b)/2+dx+vl_[0]*t, YM+dy+vl_[1]*t, max(DZ+.05, DZ+l*tb+vl_[2]*t-.0155*t*t)), [q*t for q in wl_], (1, 1, 1)); continue
                bake(o, f, (xb+(a+b)/2+dx, YM+dy-2.5*jt*(1-u), DZ+l*tb*gt+5.5*jt), (0, 0, rz+tz*jt), (1, 1, max(.02, gt)) if u > .0 else (.001, .001, .001))
# hujan chip saat dadu mendarat
for k in range(46):
    x_ = XC+R2.uniform(-5.6, 5.6); y_ = YM+R2.uniform(1.2, 3.0); r_ = .36
    o = keping('hujan', 2*r_, 2*r_, .10, r_*.98, M_W if k % 3 else M_K, b=.018); cc = keping('hujan_i', 1.2*r_, 1.2*r_, .116, r_*.58, M_K if k % 3 else M_W, b=.01); cc.parent = o; cc.location.z = -.008
    v0 = Vector(((x_-XC)*.018+R2.uniform(-.03, .03), (.05 if y_ > YM else -.055)*R2.uniform(.3, 1), R2.uniform(.50, .80))); w0 = [math.radians(R2.uniform(-22, 22)) for _ in range(3)]; t0 = 194+abs(x_-XE)*.45
    for f in range(186, FR[-1]+1):
        t = max(0, f-t0); z_ = v0.z*t-.030*t*t/2; tj = v0.z*2/.030; tt = min(t, tj)
        bake(o, f, (x_+v0.x*tt, y_+v0.y*tt, DZ+max(0, z_)+.01), [q*tt*(1 if t < tj else 1) if t < tj else 0 for q in w0], (1, 1, 1) if t > 0 else (.001,)*3)
# gelas kosong, siap dituang
M_GL = bpy.data.materials.new('gelas'); p = next(n for n in M_GL.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); p.inputs['Transmission Weight'].default_value = 1; p.inputs['Roughness'].default_value = 0; p.inputs['IOR'].default_value = 1.45; p.inputs['Base Color'].default_value = (.93, .95, .96, 1)
def bubut(prof, mat, n=72):
    V = [(r*math.cos(2*math.pi*k/n), r*math.sin(2*math.pi*k/n), z) for r, z in prof for k in range(n)]; m = len(prof)
    F = [(s*n+k, s*n+(k+1) % n, (s+1)*n+(k+1) % n, (s+1)*n+k) for s in range(m-1) for k in range(n)]
    me = bpy.data.meshes.new('gelas'); me.from_pydata(V, [], F); me.update(); me.materials.append(mat)
    for q in me.polygons: q.use_smooth = True
    o = bpy.data.objects.new('gelas', me); sc.collection.objects.link(o); return o
luar_ = [(.001, 0), (.62, 0), (.64, .03), (.55, .07), (.16, .13), (.07, .25), (.06, .75), (.08, 1.12), (.25, 1.24), (.52, 1.45), (.70, 1.78), (.72, 2.15), (.62, 2.75), (.585, 2.80)]
dalam_ = [(.56, 2.75), (.67, 2.15), (.65, 1.80), (.48, 1.50), (.23, 1.31), (.001, 1.26)]
gls = bubut(HR.mulus(luar_, 5)+HR.mulus(dalam_, 5), M_GL); gls.location = (30.0, 55.6, DZ+.005); gls.scale = (1.15,)*3

# ================= AMBIL GELAS KU TUANG =================
TB, AWAL = 236.5, 205
def pegas(t, a=.30, b=.55): return 0 if t <= 0 else 1-math.exp(-a*t)*math.cos(b*t)
def denyut(f, k=1.):              # goyang jeli di tiap ketukan pesta
    s = 0
    for fb in (NYEMPLUNG, 257.75):
        t = f-fb; s += math.exp(-.28*t)*math.sin(.75*t) if t > 0 else 0
    return k*s
# gelas pertama = gelas kosong tadi: terangkat, berputar, mendarat di bawah huruf T
def gelas1(f):
    a = ss(216, 227, f); b = max(0, min(1, (f-227)/(TB-227)))
    x = 30.0+1.2*a+(XG[0]-31.2)*b; z = 1.25*a if b == 0 else 1.25*(1-b)+4*.75*b*(1-b)
    return Vector((x, YT, DZ+.005+z)), math.radians(13)*math.sin(math.pi*ss(216, TB, f))*math.sin(.5*(f-216))
gelas_ = [gls]
for i in range(1, 5): o = bpy.data.objects.new('gelas', gls.data); sc.collection.objects.link(o); gelas_.append(o)
for i, o in enumerate(gelas_):
    for f in range(AWAL, AKHIR+1):
        if i == 0: p, r_ = gelas1(f); s = SG*(1+.10*math.exp(-.35*(f-TB))*math.sin(1.0*(f-TB)) if f > TB else 1); bake(o, f, p, (0, r_, 0), (SG, SG, s)); continue
        t = f-(231+i*1.5); g = pegas(t, .34, .62); hop = .22*max(0, denyut(f-i*.35))
        bake(o, f, (XG[i], YT, DZ+.005+hop), (0, 0, 0), (max(.001, SG*g),)*3)
# ambil / gelas ku: goresan kuas besar berdiri di latar, ditulis lalu terhapus dari belakang
def tulis2(kata, lebar, x0, z0_, f0, f1, h0, h1):
    gr_ = HR.goresan(kata, lebar, goyang=.05); pj = [sum(math.dist(a[:2], b[:2]) for a, b in zip(s, s[1:]))+.15 for s in gr_]; tj_ = 0
    for s, l in zip(gr_, pj):
        o = HR.kuas('pita', s, .16, M_K); o.location = (x0, 59.8, DZ+z0_); cu = o.data; cu.bevel_factor_mapping_start = 'SPLINE'; m0, m1 = tj_/sum(pj), (tj_+l)/sum(pj); tj_ += l
        for f in range(AWAL, AKHIR+1):
            u = max(0, min(1, ((f-f0)/(f1-f0)-m0)/(m1-m0))); v_ = max(0, min(1, ((f-h0)/(h1-h0)-m0)/(m1-m0)))
            cu.bevel_factor_end = u; cu.bevel_factor_start = min(v_, u); cu.keyframe_insert('bevel_factor_end', frame=f); cu.keyframe_insert('bevel_factor_start', frame=f)
            o.hide_render = u <= 0 or v_ >= 1; o.keyframe_insert('hide_render', frame=f)
tulis2('ambil', 5.8, 33.9, 3.75, 212, 219.5, 231, 236.5); tulis2('gelas ku', 8.7, 34.3, 1.25, 216, 225.5, 231.5, 237.5)
# TUANG: cairan kental berbentuk huruf, kakinya meleleh dan mengucur
M_AG = clay('anggur', .022, .16); pa = next(n for n in M_AG.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); pa.inputs['Coat Weight'].default_value = .6; pa.inputs['Coat Roughness'].default_value = .05
R3 = random.Random(4); TT = {'T': [(0, .55, .17), (-.72, .0, .11), (.80, .0, .13)], 'U': [(0, .60, .18), (-.55, .30, .11), (.60, .22, .10)], 'A': [(-.33, .55, .17), (.36, .32, .12)], 'N': [(-.31, .55, .17), (.36, .36, .12)], 'G': [(0, .58, .18), (.42, .25, .11), (-.45, .16, .10)]}
kucur = []
for i, (c, ko, cx, w) in enumerate(TL):
    tt = []
    for kx, pn, r_ in TT[c]:
        x_ = kx*w if c in 'AN' else kx*w/1.6; z_ = .12 if not (c == 'T' and kx) else TH_*.72
        tt.append((x_, z_+.25, z_-.12-pn, r_))
    o = HR.pahat('L_'+c, ko, .62, M_AG, empuk=.20, bulat=.22, penyok=.03, seed=i+30, tetes=tt)
    o.shape_key_add(name='asli'); k1 = o.shape_key_add(name='leleh'); k2 = o.shape_key_add(name='ayun'); k2.slider_min = -1; k2.slider_max = 1.5
    for a_, b_, v_ in zip(k1.data, k2.data, o.data.vertices):
        x_, y_, z_ = v_.co; a_.co = (x_, y_, z_*2.0 if z_ < 0 else z_); b_.co = (x_*(1+.16*(1-2*z_/TH_)), y_, z_)
    xb = XT-TW/2+cx; t0 = 227.5+i*1.35; tk = TB+.5+i*1.35
    for f in range(AWAL, AKHIR+1):
        u = max(0, min(1, (f-t0)/8)); t = f-t0-8; j_ = 1+(.30*math.exp(-.22*t)*math.sin(.62*t) if t > 0 else .22*math.sin(math.pi*u)) + .10*denyut(f-i*.5)
        bake(o, f, (xb, YT, DZ+TZ+8*(1-u*u)+.18*max(0, denyut(f-i*.5))), (0, math.radians(3*(1 if i % 2 else -1))*denyut(f), 0), (j_**-.5, j_**-.5, j_) if u > 0 else (.001,)*3)
        k1.value = ss(tk-4, tk+5, f)*(1-.45*ss(252, 260, f)); k1.keyframe_insert('value', frame=f); k2.value = max(-1, min(1.5, 1.2*math.exp(-.2*t)*math.sin(.5*t) if t > 0 else 0)); k2.keyframe_insert('value', frame=f)
    kucur.append((XG[i], tk))
def alir(r, n=40, m=20, sd=0):    # satu kolom cairan sepanjang 1, bergelombang
    V = []; 
    for a in range(n+1):
        z_ = -a/n
        for b in range(m):
            q = 2*math.pi*b/m; rr = r*(1+.16*math.sin(9*z_+q+sd)+.10*math.sin(17*z_-2*q))*(1+.9*math.exp(-(a/n)*9)); V.append((rr*math.cos(q), rr*math.sin(q), z_))
    F = [(a*m+b, (a+1)*m+b, (a+1)*m+(b+1) % m, a*m+(b+1) % m) for a in range(n) for b in range(m)]+[tuple(range(m)), tuple(range(n*m+m-1, n*m-1, -1))]
    me = bpy.data.meshes.new('alir'); me.from_pydata(V, [], F); me.update(); me.materials.append(M_AG)
    for q in me.polygons: q.use_smooth = True
    o = bpy.data.objects.new('alir', me); sc.collection.objects.link(o); return o
# isi gelas: penampang dalam gelas, permukaan naik
din = HR.mulus(dalam_, 5); 
def jari(z):
    for (r1, z1), (r2, z2) in zip(din, din[1:]):
        if min(z1, z2)-1e-9 <= z <= max(z1, z2)+1e-9: return r1+(r2-r1)*(0 if z1 == z2 else (z-z1)/(z2-z1))
    return .5
ZB, NA, NK, NT = 1.275, 12, 48, 9; LEVEL = [ZB+.02+(2.28-ZB)*k/(NT-1) for k in range(NT)]
def isi(lv): return [(.95*jari(ZB+(lv-ZB)*a/NA)*math.cos(2*math.pi*b/NK), .95*jari(ZB+(lv-ZB)*a/NA)*math.sin(2*math.pi*b/NK), ZB+(lv-ZB)*a/NA) for a in range(NA+1) for b in range(NK)]
def tinggi_isi(i, f): return ss(kucur[i][1]+2, 254.5, f)**.85 if f > kucur[i][1]+2 else 0
for i, (xg, tk) in enumerate(kucur):
    me = bpy.data.meshes.new('isi'); me.from_pydata(isi(LEVEL[0]), [], [(a*NK+b, a*NK+(b+1) % NK, (a+1)*NK+(b+1) % NK, (a+1)*NK+b) for a in range(NA) for b in range(NK)]+[tuple(range(NA*NK, NA*NK+NK)), tuple(range(NK-1, -1, -1))]); me.update(); me.materials.append(M_AG)
    for q in me.polygons: q.use_smooth = len(q.vertices) == 4
    o = bpy.data.objects.new('isi', me); sc.collection.objects.link(o); o.shape_key_add(name='0'); KS = []
    for lv in LEVEL[1:]:
        k_ = o.shape_key_add(name='l'); [setattr(d, 'co', c_) for d, c_ in zip(k_.data, isi(lv))]; KS.append(k_)
    al = alir(.115, sd=i)
    for f in range(AWAL, AKHIR+1):
        lv = tinggi_isi(i, f)*(NT-1); n0 = int(lv); fr = lv-n0
        for j, k_ in enumerate(KS, 1): k_.value = fr if j == n0+1 else (1-fr if j == n0 else 0); k_.keyframe_insert('value', frame=f)
        gg = gelas_[i]; hop = .22*max(0, denyut(f-i*.35)) if i else 0
        bake(o, f, (xg, YT, DZ+.005+hop), (0, 0, .2*f), (SG,)*3 if lv > 0 else (.001,)*3)
        zs = DZ+(LEVEL[0]+(LEVEL[-1]-LEVEL[0])*lv/(NT-1))*SG-.05; at = DZ+TZ-.75; t = f-tk; tp = 251 if i != 2 else NYEMPLUNG-4       # kucuran untuk dadu berhenti lebih dulu
        bw = max(zs, at-.12*t-.09*t*t); aw = at-(.10*(f-tp)+.10*(f-tp)**2 if f > tp else 0); pjg = aw-bw
        bake(al, f, (xg, YT, aw), (0, 0, 1.1*f+i), (1, 1, pjg) if t > 0 and pjg > .03 else (.001,)*3)
# cipratan mahkota saat dadu nyemplung
ZR = DZ+2.28*SG; nm = 96; V = []
for a in range(7):
    s_ = a/6
    for b in range(nm):
        q = 2*math.pi*b/nm; gerigi = (.5+.5*math.cos(11*q))**2; r_ = .52+.42*s_*s_; V.append((r_*math.cos(q), r_*math.sin(q), s_*(.55+.60*gerigi)))
me = bpy.data.meshes.new('mahkota'); me.from_pydata(V, [], [(a*nm+b, a*nm+(b+1) % nm, (a+1)*nm+(b+1) % nm, (a+1)*nm+b) for a in range(6) for b in range(nm)]); me.update(); me.materials.append(M_AG)
for q in me.polygons: q.use_smooth = True
mk_ = bpy.data.objects.new('mahkota', me); sc.collection.objects.link(mk_); so = mk_.modifiers.new('s', 'SOLIDIFY'); so.thickness = .07
for f in range(AWAL, AKHIR+1):
    t = f-NYEMPLUNG; h_ = max(0, math.sin(math.pi*min(1, t/10.5))) if t > 0 else 0; bake(mk_, f, (XG[2], YT, ZR-.05), (0, 0, .3), (.74+.006*max(t, 0), .74+.006*max(t, 0), 1.35*h_) if h_ > .12 else (.001,)*3)
for k in range(30):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R3.uniform(.05, .13), segments=16, ring_count=10); o = fin(bpy.context.object, M_AG); o.name = 'percik'; q = R3.uniform(0, 6.28); vr, vz = R3.uniform(.05, .17), R3.uniform(.22, .42); t0 = NYEMPLUNG+R3.uniform(0, 1.5)
    for f in range(AWAL, AKHIR+1):
        t = f-t0; bake(o, f, (XG[2]+math.cos(q)*(.4+vr*t), YT+math.sin(q)*(.4+vr*t), max(DZ+.05, ZR+vz*t-.017*t*t)) if t > 0 else (XG[2], YT, ZR), None, (1, 1, 1+.5*math.exp(-.2*t)) if t > 0 else (.001,)*3)

# ================= PESTA: barisan gelas ikut melompat, konfeti dan pita kertas =================
gc = bubut(HR.mulus(luar_, 4)+HR.mulus(dalam_, 4), M_L); ic = bubut([(.001, 2.02)]+[(.64, 2.02), (.655, 2.0)], M_AG); gc.name = 'tamu'; ic.name = 'tamu_isi'; ic.parent = gc; tamu = [gc]
rap = [(y_, x_) for y_, n_, off in ((60.6, 7, 0), (64.0, 8, 1.1), (67.8, 9, 0)) for x_ in [34.2+off+k*2.35 for k in range(n_)] if x_ < 48]
for k in range(1, len(rap)):
    o = bpy.data.objects.new('tamu', gc.data); q_ = bpy.data.objects.new('tamu_isi', ic.data); sc.collection.objects.link(o); sc.collection.objects.link(q_); q_.parent = o; tamu.append(o)
for (y_, x_), o in zip(rap, tamu):
    sk = R3.uniform(1.15, 1.55); fs = R3.uniform(-1.2, 1.2); jx = R3.uniform(-.25, .25)
    o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = R3.choice((M_M, M_M, M_L, M_K))
    for f in range(AWAL, AKHIR+1):
        g = pegas(f-(237+abs(x_-XT)*.45+(y_-60)*.4), .30, .6); u = ((f-fs-TB)/10.75) % 1; lp = 4*u*(1-u)*(.75 if f > TB+4 else 0)
        bake(o, f, (x_+jx, y_, DZ+lp), (0, math.radians(9)*math.sin(math.pi*(f-fs-TB)/10.75), 0), (max(.001, sk*g*(1-.10*(1-min(1, lp*4)))),)*2+(max(.001, sk*g*(1+.10*min(1, lp*2)-.05)),))
def ledak(o, asal, v0, t0, k=.075, g=.020, w=None):
    ph = R3.uniform(0, 6.3); w = w or [R3.uniform(-.35, .35) for _ in range(3)]
    for f in range(AWAL, AKHIR+1):
        t = f-t0; e = (1-math.exp(-k*t))/k if t > 0 else 0
        bake(o, f, Vector(asal)+Vector((v0[0]*e+.10*math.sin(.3*t+ph), v0[1]*e, v0[2]*e-g/k*(t-e))) if t > 0 else asal, [a*t for a in w] if t > 0 else (0, 0, 0), (1, 1, 1) if t > 0 else (.001,)*3)
for k in range(190):
    ki = k % 2; b_ = R3.random(); bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = 'konfeti'; dx = R3.uniform(.20, .38)
    for v_ in o.data.vertices: v_.co = (v_.co.x*dx, v_.co.y*dx*R3.choice((1, .5)) if False else v_.co.y*dx*.6, v_.co.z*.015)
    fin(o, M_K if b_ < .5 else (M_M if b_ < .75 else M_W), 0, smooth=False)
    ledak(o, (31.2 if ki else 47.6, 57.6, DZ+.5), ((1 if ki else -1)*R3.uniform(.10, .95), R3.uniform(-.40, .30), R3.uniform(.45, 1.05)), R3.uniform(240, 246))
for k in range(12):
    ki = k % 2; pt = [(.17*math.cos(j*.55), .17*math.sin(j*.55), j*.045, 1.) for j in range(46)]; cu = bpy.data.curves.new('pitakertas', 'CURVE'); cu.dimensions = '3D'; cu.extrude = .05; cu.bevel_depth = .006; s = cu.splines.new('POLY'); s.points.add(len(pt)-1)
    for p_, c_ in zip(s.points, pt): p_.co = c_
    cu.materials.append(M_K if k % 3 else M_M); o = bpy.data.objects.new('pitakertas', cu); sc.collection.objects.link(o)
    ledak(o, (31.2 if ki else 47.6, 58.0, DZ+.5), ((1 if ki else -1)*R3.uniform(.2, .85), R3.uniform(-.2, .3), R3.uniform(.6, 1.0)), R3.uniform(240, 245), w=[R3.uniform(-.16, .16) for _ in range(3)])

# semua benda baru belum ada sebelum frame 121: bagian lama tidak berubah
for o in set(bpy.data.objects)-BARU0:
    if o.name.startswith(('marka', 'pita')): continue
    o.hide_render = True; o.keyframe_insert('hide_render', frame=120); o.hide_render = False; o.keyframe_insert('hide_render', frame=121)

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

# lampu sorot mengejar dadu, lampu ruang menang
ks = light('SPOT', (0, 0, 0), (0, 0, -1), 0, .5, (1, .95, .88)); ks.spot_size = math.radians(74); ks.spot_blend = .8; kso = next(o for o in bpy.data.objects if o.data == ks); kso.rotation_mode = 'QUATERNION'
for f in FR:
    if f < 116: continue
    y_ = sum(die_at(f+d)[0].y for d in range(-4, 5))/9; x_ = sum(die_at(f+d)[0].x for d in range(-4, 5))/9
    bake(kso, f, (x_-1.5, y_-3.0, DZ+10)); kso.rotation_quaternion = Vector((1.5, 5.5, -10)).to_track_quat('-Z', 'Y'); kso.keyframe_insert('rotation_quaternion', frame=f)
    ks.energy = 6500*ss(120, 128, f)*(1-ss(162, 171, f)); ks.keyframe_insert('energy', frame=f)
rm = light('AREA', (12, 47, DZ+17), (XC, 58, DZ), 1, 5, (1, .985, .95))
rt_ = light('AREA', (31, 45, DZ+17), (XT, 57, DZ+2), 1, 4, (1, .985, .95))
for f in FR:
    if f > 200: rt_.energy = 2600*ss(222, 236, f); rt_.keyframe_insert('energy', frame=f)
mk = light('AREA', (XC-7, 27, DZ+13), (XC, YW, DZ+2.5), 1, 5, (.86, .92, 1))      # mengisi muka pintu
for f in FR:
    if f < 116: continue
    rm.energy = 3900*ss(149, 158, f); rm.keyframe_insert('energy', frame=f); mk.energy = 2600*ss(132, 150, f)*(1-ss(160, 170, f)); mk.keyframe_insert('energy', frame=f)
    if f > 119: q_ = 1-ss(119, 127, f); bg.inputs[0].default_value = (.010*q_, .011*q_, .015*q_, 1); bg.inputs[0].keyframe_insert('default_value', frame=f)

# ---------- render ----------
r = sc.render; r.engine = 'CYCLES'; cy = sc.cycles; cy.samples = SPP; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .03
cy.use_denoising = True; cy.max_bounces = 8; cy.diffuse_bounces = 3; cy.glossy_bounces = 2; cy.transmission_bounces = 8
pf = bpy.context.preferences.addons['cycles'].preferences
try:
    pf.compute_device_type = 'HIP'; pf.get_devices()
    for d in pf.devices: d.use = d.type == 'HIP'
    if any(d.type == 'HIP' for d in pf.devices): cy.device = 'GPU'
except Exception as ex: print('HIP', ex)
print('DEVICE', cy.device)
r.use_motion_blur = True; r.motion_blur_shutter = .28; r.use_persistent_data = True
r.resolution_x, r.resolution_y = W, H; r.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - High Contrast'
if '--save' in A: bpy.ops.wm.save_as_mainfile(filepath=arg('--save', ''))
# --buang depan / belakang: lepas benda yang pasti di luar pandangan supaya render lebih cepat (hanya di memori)
bg_ = arg('--buang', '')
if bg_ == 'belakang': assert F1 <= 145 and '--list' not in A; bu = [o for o in bpy.data.objects if o.name.startswith(('chip_', 'hujan'))]
elif bg_ == 'depan':
    assert F0 >= 146 and '--list' not in A; sc.frame_set(F0); bu = [o for o in bpy.data.objects if o.type in ('MESH', 'CURVE') and max((o.matrix_world @ Vector(c)).y for c in o.bound_box) < 4.6 and not o.name.startswith(('chip_', 'hujan', 'marka'))]
else: bu = []
print('BUANG', len(bu))
for o in bu: bpy.data.objects.remove(o)
for f in ([int(v) for v in arg('--list', '').split(',')] if '--list' in A else range(F0, F1+1, STEP)):
    sc.frame_set(f); r.filepath = f'{OUT}/f_{f:04d}.png'; bpy.ops.render.render(write_still=True)
