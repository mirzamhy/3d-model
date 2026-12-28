"""Makasih Tuhan, 5 detik pertama, clay previs versi 2: huruf buatan sendiri + kamera terbang satu tarikan.
blender -b --factory-startup --python clay_5detik_v2.py -- --out <dir> [--res 1280x720] [--spp 20]
        [--frames 0-119] [--step 1] [--list 0,8,16] [--save file.blend]
24 fps, 134 BPM (1 ketuk = 10,75 frame). Dadu memimpin; kamera merayap, terbang, menembus UANG, terjun berputar, mendarat."""
import bpy, sys, math, random
from mathutils import Vector, Quaternion, Matrix
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import huruf as HR
A = sys.argv[sys.argv.index('--')+1:]
def arg(k, d): return A[A.index(k)+1] if k in A else d
OUT = arg('--out', '//frame'); W, H = map(int, arg('--res', '640x360').split('x'))
SPP = int(arg('--spp', 16)); STEP = int(arg('--step', 1)); F0, F1 = map(int, arg('--frames', '0-119').split('-'))
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = 24; sc.frame_start = 0; sc.frame_end = 119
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
      (110, (26.8, -7.2, DZ+3.15), (27.15, .0, DZ+.75), Z3, 1, 23), (150, (27.5, -6.2, DZ+2.75), (27.4, .3, DZ+.85), Z3, 3, 24)]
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
for f in range(0, 120, 2):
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
    o.shape_key_add(name='asli'); k1 = o.shape_key_add(name='melorot'); k2 = o.shape_key_add(name='bungkuk')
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
def sq(f): return .15*ss(LAND+3, LAND+24, f)
for f in FR:
    k = 1-sq(f); g_ = ss(LAND+4, LAND+22, f)
    for i, (o, cx, w, k1, k2) in enumerate(sl):
        t = f-LAND-1-abs(cx-1.5)*.7; lompat = .30*4*(t/9)*(1-t/9) if 0 < t < 9 else 0            # kaget saat dadu jatuh
        q_ = f-LAND-6-(4-i)*2.0; m = 0 if q_ <= 0 else 1-math.exp(-.16*q_)*math.cos(.38*q_)       # himpitan merambat dari buku
        gt = 1.1*math.sin(f*2.3+i*2)*ss(LAND+6, LAND+12, f)*(1-ss(LAND+20, LAND+27, f))
        bake(o, f, (SX+cx*k, 1.25, DZ+.01+lompat), (0, math.radians((-1.5, .5, -1.5, -.5, -1.5)[i]*g_+gt), math.radians((6, -5, 4, -6, 3)[i]*g_)), (1-sq(f), 1, 1+sq(f)*.3))
        k1.value = m*.9; k1.keyframe_insert('value', frame=f); k2.value = m*.8; k2.keyframe_insert('value', frame=f)
    bake(book, f, (SX+SW*k+.34, 1.2, DZ))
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
r.use_motion_blur = True; r.motion_blur_shutter = .28; r.use_persistent_data = True
r.resolution_x, r.resolution_y = W, H; r.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - High Contrast'
if '--save' in A: bpy.ops.wm.save_as_mainfile(filepath=arg('--save', ''))
for f in ([int(v) for v in arg('--list', '').split(',')] if '--list' in A else range(F0, F1+1, STEP)):
    sc.frame_set(f); r.filepath = f'{OUT}/f_{f:04d}.png'; bpy.ops.render.render(write_still=True)
