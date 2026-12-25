"""Bodi belakang: panel putih, dek samping, kolom bawah jok, jok, behel, lampu rem, spakbor belakang, sein, knalpot."""
import math
import bmesh, bpy, numpy as np
from mathutils import Vector, Matrix, Euler
from .panel import T, tri, campur, geser, panel, kulit, _akhiri
from . import common
from .common import B, new_obj, add_tube, add_cyl, add_box, ellipse_2d, rounded_rect_2d, catmull, WB, R_R
W, K, G = 'Paint_MatteWhite', 'Plastic_MatteBlack', 'Piano_Black'
c = lambda x, y: (x/2, y/2+150)      # koordinat potongan belakang foto A -> foto asli

def titik_belakang(P):
    P['rd1'] = tri(A=c(858, 752), C=(836, 811)); P['rd2'] = tri(C=(1030, 715), x=.218); P['rd3'] = tri(A=c(430, 600), x=.226)
    P['jokb'] = tri(A=c(560, 570), C=(1000, 690)); P['le3'] = tri(A=c(450, 770), x=.224); P['le2'] = tri(A=c(400, 690), x=.208); P['le1'] = tri(A=c(320, 590), x=.186)
    P['ek_bwh'] = tri(A=c(250, 492), x=.163); P['ek_ats'] = tri(A=c(215, 380), x=.150); P['up2'] = tri(A=c(330, 480), x=.200); P['up1'] = tri(A=c(270, 425), x=.178)
    return P
def pilih(P, *n): return {k: P[k] for k in n}

def loft(nama, cincin, mat, *, cermin=False, tutup=True, sudut=40, uv=0., parent=None, to_local=None, tertutup=True):
    """cincin: list daftar titik kerja (x,s,z) yang jumlahnya sama."""
    bm = bmesh.new(); L = [[bm.verts.new(B(*p)) for p in r] for r in cincin]; n = len(L[0])
    for a, b in zip(L, L[1:]):
        for i in range(n if tertutup else n-1): bm.faces.new((a[i], a[(i+1)%n], b[(i+1)%n], b[i]))
    if tutup and tertutup: bm.faces.new(list(reversed(L[0]))); bm.faces.new(L[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(nama); bm.to_mesh(me); bm.free()
    if to_local is not None: me.transform(to_local)
    o = bpy.data.objects.new(nama, me); common.STATE['ROOT_COL'].objects.link(o); return _akhiri(o, mat, cermin, 0, 0, sudut, uv, parent)

def halus(xs, ys, x):                   # interpolasi pchip lewat titik
    return common.pchip(xs, np.array(ys, float), x)

def bangun_belakang(P):
    # 1 panel putih samping
    a = pilih(P, 'rs_ujung','rs_jok_dpn','rs_tekuk','rs_takik','rd1','rd2','rd3','jokb','sirip_ujung','up2','up1','ek_ats','ek_bwh','le1','le2','le3')
    panel('Panel_Belakang', a, [('rs_ujung','rs_jok_dpn','rd1'),('rs_jok_dpn','jokb','rd2','rd1'),('jokb','sirip_ujung','rd3','rd2'),('rs_ujung','rd1','rd2','rs_tekuk'),
        ('rs_tekuk','rd2','rd3','le3'),('rs_tekuk','le3','rs_takik'),('rd3','sirip_ujung','up2','le2'),('le3','rd3','le2'),('le2','up2','up1','le1'),('le1','up1','ek_ats','ek_bwh')],
        {('rd1','rd2'):.55,('rd2','rd3'):.55,('rd3','le2'):.4}, W)
    # 2 kolom bawah jok (kulit hitam) sampai dek
    d = dict(t0=(0, .560, .612), t1=(.085, .565, .614), t2=geser(P['rs_ujung'], -.006, 0, .016), t3=geser(P['rs_tekuk'], -.006, 0, .014), t4=geser(P['rs_takik'], -.006, .004, .008),
             m0=(0, .556, .450), m1=(.092, .562, .452), m2=(.128, .690, .462), b0=(0, .560, .285), b1=(.098, .572, .285), b2=tri(A=c(1030, 1085), x=.132),
             b3=tri(A=c(850, 965), x=.166), b4=tri(A=c(610, 895), x=.203), b5=geser(P['sisip_blk'], -.004, .028, .0))
    panel('Kolom_Jok', d, [('t0','t1','m1','m0'),('m0','m1','b1','b0'),('t1','t2','m2','m1'),('m1','m2','b2','b1'),('t2','t3','b3','m2'),('m2','b3','b2'),('t3','t4','b4','b3'),('t4','b5','b4')],
          {('t2','m2'):.45,('m2','b2'):.45}, K, simetris=True, keluar=(0, 1, 0), celah=0, uv=9)
    # 3 sisipan dek (di Indonesia hitam) + lubang udara palsu
    e = dict(a=geser(P['sisip_blk'], .003, 0, .003), b=geser(d['b4'], .003, 0, 0), c=geser(d['b3'], .003, 0, 0), d=geser(d['b2'], .003, 0, 0), e=tri(A=c(1050, 1120), x=.137), f=tri(A=c(790, 1115), x=.197), g=tri(A=c(740, 1040), x=.212))
    e['m'] = campur(e['c'], e['f'], .5, (.007, 0, 0))
    panel('Dek_Sisipan', e, [('a','b','m','g'),('b','c','m'),('c','d','e','m'),('g','m','e','f')], {('b','m'):.3,('m','e'):.4}, 'Satin_Hitam')
    # 4 dek samping (perut)
    f = dict(f0=geser(P['uc_siku'], -.006, .014, .001), f1=(.095, .368, .184), g1=tri(A=c(1240, 1312), x=.192), g2=tri(A=c(810, 1152), x=.202), g3=tri(A=c(712, 1042), x=.213), g4=geser(P['sisip_blk'], .002, .012, -.004),
             h1=tri(A=c(560, 960), x=.207), h2=tri(A=c(650, 1110), x=.202), h3=tri(A=c(700, 1240), x=.192), h4=tri(A=c(740, 1292), x=.172), k1=tri(A=c(830, 1325), x=.160), k2=tri(A=c(1060, 1372), x=.146))
    f['n1'] = campur(f['g1'], f['k2'], .42, (-.010, 0, 0)); f['n2'] = campur(f['g2'], f['h3'], .45, (.006, 0, 0)); f['n0'] = campur(f['f0'], f['f1'], .45, (-.024, .030, .008))
    panel('Dek_Samping', f, [('f0','g1','n1','n0'),('n0','n1','k2','f1'),('g1','g2','n2','n1'),('n1','n2','k1','k2'),('g2','g3','h2','n2'),('g3','g4','h1','h2'),('n2','h2','h3'),('n2','h3','h4','k1')],
          {('n0','n1'):.5,('n1','n2'):.5}, K, uv=9)
    P['_dek'] = f; P['_kol'] = d
    # lantai pijakan
    lt = dict(a0=(0, .318, .268), a1=(.186, .318, .268), b0=(0, .45, .262), b1=geser(f['g1'], -.004, 0, .000), c0=(0, .590, .285), c1=(.110, .592, .288), c2=geser(f['g2'], -.004, -.06, -.006), d2=geser(e['f'], -.004, 0, -.004), d1=geser(e['e'], -.004, .006, -.006))
    lt['b1'] = (lt['b1'][0], .45, max(lt['b1'][2], .262))
    panel('Dek_Lantai', lt, [('a0','a1','b1','b0'),('b0','b1','c2','c1'),('b0','c1','c0'),('c1','c2','d2','d1')], {}, 'Plastic_DeckGrip', simetris=True, keluar=(0, 0, 1), celah=0, uv=6)
    # tutup bawah
    ub = dict(a0=(0, .312, .162), a1=(.085, .318, .172), b0=(0, .55, .160), b1=geser(f['k2'], -.002, 0, 0), c0=(0, .76, .165), c1=geser(f['k1'], -.002, 0, 0))
    panel('Tutup_Bawah', ub, [('a0','a1','b1','b0'),('b0','b1','c1','c0')], {}, K, simetris=True, keluar=(0, 0, -1), celah=0, uv=9)
    # rusuk karet lantai
    from mathutils.bvhtree import BVHTree
    m = bpy.data.objects['Dek_Lantai'].data; bv = BVHTree.FromPolygons([v.co for v in m.vertices], [p.vertices for p in m.polygons]); bm = bmesh.new()
    def alas(x, s):         # tinggi lantai di titik itu, supaya rusuk duduk tepat di permukaan
        h = bv.ray_cast(B(x, s, .60), Vector((0, 0, -1)), .5)[0]; return None if h is None else h.z
    for sx in (1, -1):
        for i in range(7):
            s = .345+i*.030; z, z0, z1 = alas(sx*.105, s), alas(sx*.105, s-.01), alas(sx*.105, s+.01)
            if None not in (z, z0, z1): add_box(bm, B(sx*.105, s, z+.0008), (.090-i*.004, .0065, .0050), (-math.degrees(math.atan2(z1-z0, .02)), 0, sx*14), bev=.0012)
        for x, s in ((.150, .345), (.165, .372)):
            z = alas(sx*x, s)
            if z is not None: add_cyl(bm, B(sx*x, s, z-.002), B(sx*x, s, z+.0030), .0085, seg=20)
    new_obj('Dek_Rusuk', bm, 'Rubber_Grip', sharp_angle=35)

SK = [.526,.545,.590,.660,.740,.815,.900,.960,1.02,1.08,1.14,1.27,1.36,1.405]
SV = [[.046,.656,.690],[.082,.641,.722],[.122,.627,.760],[.142,.620,.786],[.158,.630,.778],[.178,.672,.764],[.196,.722,.788],[.202,.746,.826],[.200,.764,.864],[.192,.779,.877],[.182,.793,.881],[.152,.822,.887],[.122,.842,.877],[.092,.851,.863]]
def penampang_jok(s, n=11):
    w, zb, zt = halus(SK, SV, s)[0]; h = zt-zb; pts = [(0, zt), (.40*w, zt-.001), (.70*w, zt-.009), (.90*w, zt-.030*min(1, h/.1)), (1.0*w, zt-.062*min(1, h/.13)), (1.01*w, zb+.35*h), (.985*w, zb+.010), (.955*w, zb)]
    q = catmull([Vector((x, 0, z)) for x, z in pts], 3); return [(v.x, s, v.z) for v in q]
def bangun_jok():
    r = []
    for s in np.concatenate([np.linspace(.526, .60, 7), np.linspace(.62, 1.36, 38), np.linspace(1.372, 1.405, 4)]):
        h = penampang_jok(float(s)); r.append(h+[(-x, a, z) for x, a, z in reversed(h[1:])])
    loft('Jok', r, 'Seat_Leather', uv=4.)
    # jahitan & alas
    bm = bmesh.new()
    def kelim(sa, sb):     # kelim melintang: di puncak pada s=sa, turun ke tepi bawah pada s=sb
        m = len(penampang_jok(.7)); L = []
        for i in range(m-1): q = penampang_jok(sa+(sb-sa)*(i/(m-2))**1.6)[i]; L.append((q[0], q[1], q[2]))
        N = [B(*p) for p in L]; M = [B(-p[0], p[1], p[2]) for p in reversed(L[1:])]; add_tube(bm, M+N, ellipse_2d(.0014, .0014, 6))
    kelim(.640, .572); kelim(1.115, 1.020)
    for sx in (1, -1):
        L = [B(sx*(penampang_jok(float(s))[-1][0]*1.012), float(s), penampang_jok(float(s))[-1][2]-.004) for s in np.linspace(.545, 1.39, 50)]
        add_tube(bm, L, rounded_rect_2d(.010, .011, .003, 2))
    new_obj('Jok_Jahitan', bm, 'Rubber_Grip', sharp_angle=50)

def bangun_buntut(P):
    # behel: batang utama kiri-kanan menyatu di belakang
    L = [(.206,1.066,.762),(.202,1.12,.790),(.190,1.21,.822),(.171,1.300,.852),(.140,1.390,.893),(.106,1.452,.925),(.060,1.476,.936),(0,1.480,.938)]
    L = L+[(-x, s, z) for x, s, z in reversed(L[:-1])]; pts = catmull([B(*p) for p in L], 6); n = len(pts)
    sk = [float(np.interp(abs(i/(n-1)-.5)*2, [0, .35, .6, .8, .93, 1], [.86, .92, 1.05, 1.22, .95, .30])) for i in range(n)]
    bm = bmesh.new(); add_tube(bm, pts, rounded_rect_2d(.020, .032, .007, 3), scale_list=sk, up_hint=Vector((0, 0, 1)))
    for sx in (1, -1):
        add_tube(bm, catmull([B(sx*.062, 1.385, .858), B(sx*.058, 1.43, .900), B(sx*.050, 1.474, .932)], 4), rounded_rect_2d(.016, .020, .005, 2), up_hint=Vector((0, 0, 1)))
        for s, x, z in ((1.33, .150, .866), (1.175, .185, .815)): add_cyl(bm, B(sx*x, s, z-.012), B(sx*x, s, z+.012), .009, seg=16)
    new_obj('Behel', bm, 'Satin_Hitam', sharp_angle=38)
    # penutup atas buntut (hitam) antara jok, behel, lampu
    d = dict(a0=(0, 1.385, .846), a1=(.105, 1.350, .836), a2=(.176, 1.215, .806), a3=(.196, 1.085, .765), b0=(0, 1.446, .888), b1=(.108, 1.425, .884), b2=geser(P['ek_ats'], -.004, 0, .003), b3=geser(P['up1'], -.004, 0, .003), b4=geser(P['up2'], -.004, 0, .003), b5=geser(P['sirip_ujung'], -.004, 0, .003))
    panel('Buntut_Atas', d, [('a0','a1','b1','b0'),('a1','a2','b3','b2'),('a1','b2','b1'),('a2','a3','b4','b3'),('a3','b5','b4')], {}, K, simetris=True, keluar=(0, 0, 1), celah=.0008, uv=9)
    # lampu rem: rumah, LED, lensa merah; dua sisi dengan sekat tengah
    L0 = dict(a=(.020, 1.449, .880), b=(.106, 1.428, .876), c=geser(P['ek_ats'], -.001, .001, -.003), d=geser(P['ek_bwh'], -.001, .001, .001), e=(.100, 1.392, .796), f=(.020, 1.412, .806), g=(.115, 1.418, .836), h=(.020, 1.438, .845))
    qs = [('a','b','g','h'),('h','g','e','f'),('b','c','d','g'),('g','d','e')]
    panel('Lampu_Rem_Lensa', L0, qs, {('h','g'):.6,('g','d'):.4}, 'Ruby_Lens', celah=.0010, tebal=.0025, bevel=0, keluar=(.3, -1, 0))
    n = (0, -.020, 0); H = {k: (v[0]*.965, v[1]-.026, v[2]) for k, v in L0.items()}
    panel('Lampu_Rem_Rumah', H, qs, {}, 'Merah_Dalam', celah=0, tebal=.003, bevel=0, keluar=(.3, -1, 0))
    bm = bmesh.new(); led = bmesh.new()
    for sx in (1, -1):
        for f, z in ((0, .866), (1, .818)):
            pts = [(.026, 1.437-.032*f, z), (.070, 1.428-.032*f, z-.001), (.104, 1.412-.032*f, z-.002), (.132, 1.392-.036*f, z-.006)]
            add_tube(led, catmull([B(sx*x, s, zz) for x, s, zz in pts], 5), rounded_rect_2d(.004, .007, .0015, 2), up_hint=Vector((0, 0, 1)))
        for i in range(9):
            x = .030+i*.011; add_box(bm, B(sx*x, 1.415-.010*i/9-.012, .842), (.0085, .004, .014), (0, 0, 0), bev=.001)
    new_obj('Lampu_Rem_LED', led, 'LED_Ruby', sharp_angle=40); new_obj('Lampu_Rem_Ubin', bm, 'Reflector_Red', sharp_angle=30)
    # sekat tengah
    t = bmesh.new(); add_box(t, B(0, 1.424, .842), (.040, .024, .084), (18, 0, 0), bev=.005); new_obj('Lampu_Rem_Sekat', t, G, sharp_angle=35)
    # spakbor belakang + dudukan pelat
    q = dict(a0=(0,1.385,.802), a1=(.088,1.372,.794), a2=(.142,1.325,.776), b0=(0,1.470,.742), b1=(.078,1.462,.738), c0=(0,1.548,.712), c1=(.072,1.540,.708), d0=(0,1.590,.600), d1=(.082,1.580,.598), e0=(0,1.622,.470), e1=(.072,1.610,.456), f0=(0,1.625,.440), f1=(.050,1.612,.430),
             g1=(.080,1.319,.647), g2=(.074,1.433,.563), g3=(.066,1.556,.436), h1=(.110,1.260,.720))
    panel('Spakbor_Belakang', q, [('a0','a1','b1','b0'),('b0','b1','c1','c0'),('c0','c1','d1','d0'),('d0','d1','e1','e0'),('e0','e1','f1','f0'),('a1','a2','h1','b1'),('b1','h1','g1'),('b1','g1','g2','c1'),('c1','g2','d1'),('d1','g2','g3','e1'),('e1','g3','f1')],
          {('b1','c1'):.7,('c1','d1'):.7,('d1','e1'):.6,('c0','c1'):.7}, K, simetris=True, keluar=(0, -1, 0), celah=0, tebal=.004, uv=9)
    bm = bmesh.new(); add_box(bm, B(0, 1.6085, .556), (.060, .008, .030), (13, 0, 0), bev=.003); new_obj('Reflektor_Belakang', bm, 'Reflector_Red', sharp_angle=35)
    # lampu pelat
    bm = bmesh.new(); add_box(bm, B(0, 1.556, .716), (.050, .034, .016), (-12, 0, 0), bev=.004); new_obj('Lampu_Pelat', bm, G, sharp_angle=35)
    # sein belakang
    h = bmesh.new(); l = bmesh.new()
    for sx in (1, -1):
        add_tube(h, catmull([B(sx*.066, 1.462, .706), B(sx*.100, 1.462, .704), B(sx*.150, 1.466, .700), B(sx*.206, 1.470, .696)], 5), rounded_rect_2d(.030, .026, .009, 3), scale_list=list(np.interp(np.linspace(0, 1, 16), [0, .25, .4, .85, 1], [.55, .6, 1., .92, .55])), up_hint=Vector((0, 0, 1)))
        add_tube(l, catmull([B(sx*.112, 1.4765, .7030), B(sx*.155, 1.4800, .6995), B(sx*.200, 1.4825, .6960)], 5), rounded_rect_2d(.016, .020, .005, 3), scale_list=list(np.interp(np.linspace(0, 1, 11), [0, .15, .85, 1], [.5, 1., .92, .5])), up_hint=Vector((0, 0, 1)))
    new_obj('Sein_Blk_Rumah', h, K, sharp_angle=40); new_obj('Sein_Blk_Lensa', l, 'Sein_Bening', sharp_angle=45)
    # spakbor dalam di atas ban
    r = []
    for g in np.linspace(28, 150, 26):
        a = math.radians(g); R = .284; r.append([(x, WB-math.cos(a)*(R-dr), R_R+math.sin(a)*(R-dr)) for x, dr in ((-.076,.034),(-.070,.010),(-.045,0),(0,-.003),(.045,0),(.070,.010),(.076,.034))])
    o = loft('Spakbor_Dalam', r, K, tutup=False, tertutup=False, sudut=0, uv=9)
    bk = bmesh.new()       # braket baja spakbor dalam ke rumah CVT dan lengan ayun
    for x0, x1 in ((-.0665, -.094), (.0665, .098)): add_tube(bk, [B(x0, 1.045, .392), B((x0+x1)/2, 1.050, .386), B(x1, 1.056, .372)], rounded_rect_2d(.024, .0050, .0015, 2), up_hint=Vector((0, 0, 1)))
    new_obj('Spakbor_Dalam_Braket', bk, 'Satin_Hitam', sharp_angle=36)

def bangun_knalpot():
    ax = [(.150,1.135,.236,.030,.034),(.158,1.170,.258,.052,.062),(.164,1.235,.296,.088,.118),(.168,1.330,.345,.104,.150),(.170,1.440,.392,.104,.140),(.170,1.530,.428,.096,.112),(.170,1.556,.439,.084,.096)]
    def cincin(p, d, w, h, k=5):
        d = Vector(d).normalized(); s = Vector((1, 0, 0)); u = s.cross(d).normalized(); u = u if u.z > 0 else -u; out = []
        for i in range(32):
            a = 2*math.pi*i/32; ca, sa = math.cos(a), math.sin(a); e = 2/4.6; x = math.copysign(abs(ca)**e, ca)*w/2; y = math.copysign(abs(sa)**e, sa)*h/2; q = Vector((p[0], p[1], p[2]))+s*x+u*y; out.append(tuple(q))
        return out
    N = 34; t = np.linspace(0, 1, N); k = np.linspace(0, 1, len(ax)); V = halus(k, ax, t); r = [cincin(V[i][:3], V[min(i+1, N-1)][:3]-V[max(i-1, 0)][:3], V[i][3], V[i][4]) for i in range(N)]
    loft('Knalpot_Tabung', r, 'Muffler_Black', sudut=40)
    d = V[-1][:3]-V[-3][:3]; d /= np.linalg.norm(d); p = V[-1][:3]
    loft('Knalpot_Tutup', [cincin(p-d*.004, d, .088, .100), cincin(p+d*.004, d, .086, .098), cincin(p+d*.013, d, .070, .080), cincin(p+d*.0135, d, .058, .066), cincin(p+d*.002, d, .050, .056)], 'Brushed_Alu', sudut=30)
    bm = bmesh.new(); a = p+d*.000; add_cyl(bm, B(*(a+[0, 0, .004])), B(*(a+d*.022+[0, 0, .004])), .016, seg=24); new_obj('Knalpot_Pipa', bm, 'Exhaust_Bore', sharp_angle=40)
    # pelindung panas luar: mengikuti sisi luar tabung, berjarak 5 mm
    M = {}; tt = [.30, .46, .66, .86, .965]; vv = [-46, -16, 18, 52]
    for i, a in enumerate(tt):
        q = halus(k, ax, a)[0]; q2 = halus(k, ax, min(a+.02, 1))[0]; dd = Vector(q2[:3]-q[:3]).normalized(); u = Vector((1, 0, 0)).cross(dd).normalized(); u = u if u.z > 0 else -u
        for j, g in enumerate(vv):
            g = math.radians(g); e = 2/4.6; x = math.cos(g)**e*(q[3]/2+.006); y = math.copysign(abs(math.sin(g))**e, math.sin(g))*(q[4]/2+.004); M[f'{i}{j}'] = tuple(Vector(q[:3])+Vector((1, 0, 0))*x+u*y)
    panel('Knalpot_Pelindung', M, [(f'{i}{j}', f'{i+1}{j}', f'{i+1}{j+1}', f'{i}{j+1}') for i in range(4) for j in range(3)], {(f'{i}1', f'{i+1}1'):.35 for i in range(4)}, 'Satin_Hitam', cermin=False, celah=0, tebal=.004, bevel=.0012)
    bt = bmesh.new(); rg = bmesh.new()
    for a, g in ((.38, 4), (.90, 6)):
        q = halus(k, ax, a)[0]; o = Vector((q[0]+q[3]/2+.0055, q[1], q[2]+.006))
        add_cyl(rg, B(*o), B(o.x+.0030, o.y, o.z), .0125, seg=28); add_cyl(bt, B(o.x+.0025, o.y, o.z), B(o.x+.0062, o.y, o.z), .0082, seg=24, r2=.0070); add_cyl(rg, B(o.x+.0061, o.y, o.z), B(o.x+.0065, o.y, o.z), .0042, seg=6)
    new_obj('Knalpot_Baut', bt, 'Dark_Steel', sharp_angle=35); new_obj('Knalpot_Ring', rg, 'Exhaust_Bore', sharp_angle=35)
    # footstep penumpang (lipat, perak)
    bm = bmesh.new()
    for sx in (1, -1):
        add_tube(bm, [B(sx*.196, .945, .392), B(sx*.204, .985, .345), B(sx*.206, 1.012, .312)], rounded_rect_2d(.022, .030, .006, 3), scale_list=[1., .95, .75], up_hint=Vector((1, 0, 0))); add_cyl(bm, B(sx*.080, .948, .390), B(sx*.212, .948, .390), .011, seg=20)
        for i in range(5): add_box(bm, B(sx*.2175, .957+i*.0095, .378-i*.0112), (.003, .0035, .022), (-40, 0, 0), bev=.0008)
    new_obj('Footstep_Belakang', bm, 'Brushed_Alu', sharp_angle=35)
