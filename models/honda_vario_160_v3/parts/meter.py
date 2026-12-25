"""Rumah meter Vario 160 ABS (37100-K2S-N11 + cover 53207-K2S): cover cekung, mika, muka, tombol, tiang lambang, lengan setang hitam.
Titik (u, v, n) milimeter dari tengah LCD, n ke arah pengendara; angka dari ukur/kedalaman_meter.py (tiga foto)."""
import math
import bmesh, bpy, numpy as np
from mathutils import Matrix, Vector
from . import common
from .common import B
from .panel import kulit, AKAR
N0 = -4.0      # LCD 4 mm di belakang titik asal kerangka setang
R_ = dict(r0=(0, 60.6, 11), r1=(52.6, 59, 10), r2=(92, 30, 2), r3=(70, -41, 14), r4=(30, -63.8, 11), r5=(0, -63.8, 8),       # bibir luar
          e0=(0, 50.5, 8.2), e1=(31, 49.6, 7.6),                                                                               # kelopak di atas takik
          o0=(0, 42.4, 3.6), o1=(31, 42, 3.6), o2=(39.4, 45.4, 3.8), o3=(69, 30.2, 4.4), o4=(74, 20.4, 3.6), o5=(57, -17.6, 4.6), o6=(0, -17.6, 4.6),
          p5=(58.6, -20.6, 9.2), p6=(0, -20.6, 9.2), q1=(55.5, -40, 10), q2=(31.5, -49.5, 10), q3=(0, -49.5, 10))
TB = [(28.0, -25.4), (52.9, -25.4), (48.6, -36.4), (35.2, -36.4)]                                                              # tombol trapesium
TEPI = ('o0', 'o1', 'o2', 'o3', 'o4', 'o5', 'o6')

def bangun_meter(M, stir, kk):
    m = lambda u, v, n=0.: M(u*.001, v*.001, (n+N0)*.001); P = lambda u, v, n=0.: B(*m(u, v, n)); T = lambda s, sx=1: (R_[s][0]*sx, R_[s][1], R_[s][2])
    def cermin(f):
        for sx in (1, -1): f(sx)
    def poli(bm, C, titik, muka, sx):
        """Muka dengan simpul bersama; urutan dibalik di sisi cermin."""
        for q in muka:
            vs = []
            for k in q:
                p = titik[k]; kunci = (round(p[0]*sx, 3), p[1], p[2])
                if kunci not in C: C[kunci] = bm.verts.new(P(*kunci))
                if C[kunci] not in vs: vs.append(C[kunci])
            if sx < 0: vs = vs[::-1]
            bm.faces.new(vs)
    def tumpul(bm, lebar, seg=2, sudut=9.):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); e = [e for e in bm.edges if len(e.link_faces) == 2 and math.degrees(e.calc_face_angle(0.)) > sudut]
        bmesh.ops.bevel(bm, geom=e, offset=lebar*.001, segments=seg, profile=.6, affect='EDGES', clamp_overlap=True)
    # --- cover: bibir -> dinding miring -> bukaan mika, pelat tombol berlubang
    ti = dict(R_); hub = {'b1': TB[0], 'b2': TB[1], 'b3': TB[2], 'b4': TB[3]}
    def luar(P2, d):        # geser poligon ke luar d mm (urutan searah jarum jam di sisi kanan)
        c = np.mean(P2, 0); o = []
        for i, p in enumerate(P2):
            a, b = np.array(P2[i-1]), np.array(P2[(i+1) % len(P2)]); p = np.array(p, float); n1 = p-a; n2 = b-p; n1 = np.array([n1[1], -n1[0]])/np.linalg.norm(n1); n2 = np.array([n2[1], -n2[0]])/np.linalg.norm(n2)
            if n1@(p-c) < 0: n1 = -n1
            if n2@(p-c) < 0: n2 = -n2
            h = n1+n2; o.append(tuple(p+h*d/(h@n1)))
        return o
    LB = luar(TB, 1.1); z = lambda v: 9.2+(v+20.6)/(-49.5+20.6)*.8
    for i, (u, v) in enumerate(LB): ti[f'h{i}'] = (u, v, z(v)); ti[f'd{i}'] = (u, v, z(v)-6.5)
    kulit_luar = [('r0', 5, .8), ('r1', 5, .8), ('r2', 5, 0), ('r3', 5, 0), ('r4', 5, 0), ('r5', 5, 0)]
    pu = luar([R_[k][:2] for k in ('r1', 'r2', 'r3', 'r4')]+[(-R_[k][0], R_[k][1]) for k in ('r4', 'r3', 'r2', 'r1')], 2.6)[:4]
    for k, (u, v) in zip(('r1', 'r2', 'r3', 'r4'), pu): ti['l'+k] = (u, v, R_[k][2]-.7); ti['s'+k] = (u, v, R_[k][2]-15)
    ti['lr0'] = (0, R_['r0'][1]+2.6, 10.3); ti['sr0'] = (0, R_['r0'][1]+2.6, -4); ti['lr5'] = (0, -65.5, 7.1); ti['sr5'] = (0, -65.5, -7)
    for k in TEPI: u, v, n = R_[k]; ti['g'+k] = (u, v, -1.5)
    muka = [('r0', 'r1', 'e1', 'e0'), ('r1', 'o2', 'e1'), ('e0', 'e1', 'o1', 'o0'), ('e1', 'o2', 'o1'), ('r1', 'r2', 'o3', 'o2'), ('r2', 'o4', 'o3'), ('r2', 'p5', 'o5', 'o4'), ('r2', 'r3', 'q1', 'p5'), ('o5', 'p5', 'p6', 'o6'),
            ('q1', 'r3', 'r4', 'q2'), ('q2', 'r4', 'r5', 'q3'), ('p6', 'p5', 'h1', 'h0'), ('p5', 'q1', 'h2', 'h1'), ('q1', 'q2', 'h3', 'h2'), ('q2', 'q3', 'p6', 'h0', 'h3')]
    muka += [(f'h{i}', f'h{(i+1) % 4}', f'd{(i+1) % 4}', f'd{i}') for i in range(4)]
    urut = ('r0', 'r1', 'r2', 'r3', 'r4', 'r5'); muka += [(a, b, 'l'+b, 'l'+a) for a, b in zip(urut, urut[1:])]+[('l'+a, 'l'+b, 's'+b, 's'+a) for a, b in zip(urut, urut[1:])]
    muka += [(a, b, 'g'+b, 'g'+a) for a, b in zip(TEPI, TEPI[1:])]
    bm = bmesh.new(); C = {}; cermin(lambda sx: poli(bm, C, ti, muka, sx)); tumpul(bm, .9, 3)
    stir('Speedo_Cover', bm, 'Satin_Hitam', sharp_angle=36)
    # --- muka meter bertekstur + dinding gelap di belakang mika
    K = [T(k) for k in TEPI]+[T(k, -1) for k in TEPI[::-1][1:-1]]; uv_ = lambda u, v: (.5+u/156, .5+(v-13)/68)
    def halus(Q, r=3.2, k=5):
        o = []
        for i, p in enumerate(Q):
            p, a, b = Vector(p), Vector(Q[i-1]), Vector(Q[(i+1) % len(Q)])
            if (p-a).normalized().dot((b-p).normalized()) > .999: o.append(p); continue
            f = min(r, (p-a).length*.45, (b-p).length*.45); s, t = p+(a-p).normalized()*f, p+(b-p).normalized()*f
            o += [s*(1-x)**2+p*2*x*(1-x)+t*x*x for x in np.linspace(0, 1, k)]
        return o
    def susut(Q, d):
        o = []; n = len(Q)
        for i in range(n):
            p, a, b = (Vector(Q[(i+j) % n][:2]) for j in (0, -1, 1)); n1, n2 = (p-a).normalized(), (b-p).normalized(); n1, n2 = Vector((n1.y, -n1.x)), Vector((n2.y, -n2.x)); h = n1+n2; o.append(p+h*(d/max(h.dot(n1), .4)))
        return o
    bm = bmesh.new(); lap = bm.loops.layers.uv.verify(); f = bm.faces.new([bm.verts.new(P(u, v, 0)) for u, v, _ in K][::-1])
    for l, (u, v, _) in zip(f.loops, K[::-1]): l[lap].uv = uv_(u, v)
    stir('Speedo_Muka', bm, 'Meter', sharp_angle=180, weighted=False)
    # --- mika: pinggir tebal bertingkat dua lalu bidang datar, sudut membulat
    L0 = halus([(u, v) for u, v, _ in K]); bm = bmesh.new(); lp = [(susut(L0, d), n) for d, n in ((.25, -1.), (.25, 2.6), (.75, 3.2), (2.7, 3.2), (3.5, 2.3), (4.3, 2.3))]
    G = [[bm.verts.new(P(p.x, p.y, n)) for p in Q] for Q, n in lp]; j = len(G[0])
    for a, b in zip(G, G[1:]):
        for i in range(j): bm.faces.new((a[i], b[i], b[(i+1) % j], a[(i+1) % j]))
    bm.faces.new(G[-1][::-1]); stir('Speedo_Kaca', bm, 'Kaca_Meter', sharp_angle=30)
    # garis pantul tipis di tangga mika (bibir akrilik yang menangkap cahaya)
    bm = bmesh.new()
    for d in (.55, 2.95):
        a, b = susut(L0, d), susut(L0, d+.32); A = [bm.verts.new(P(p.x, p.y, 3.28 if d < 1 else 3.05)) for p in a]; D = [bm.verts.new(P(p.x, p.y, 3.28 if d < 1 else 2.75)) for p in b]
        for i in range(j): bm.faces.new((A[i], D[i], D[(i+1) % j], A[(i+1) % j]))
    stir('Speedo_Kaca_Tepi', bm, 'Mika_Tepi', sharp_angle=180, weighted=False)
    # --- tombol SELECT / SET: karet trapesium, muka turun sedikit, huruf timbul
    bm = bmesh.new(); tx = bmesh.new()
    def tombol(sx):
        Q = [(u*sx, v) for u, v in TB]; Q = Q if sx > 0 else Q[::-1]; G = []
        for d, n in ((0, 3.5), (0, 10.6), (.5, 11.5), (1.1, 11.9)): G.append([bm.verts.new(P(p.x, p.y, n+(p.y+30)*-.03)) for p in halus([tuple(p) for p in susut(Q, d)], 2.0-d*.6, 4)])
        k = len(G[0])
        for a, b in zip(G, G[1:]):
            for i in range(k): bm.faces.new((a[i], b[i], b[(i+1) % k], a[(i+1) % k]))
        bm.faces.new(G[-1][::-1])
        cu = bpy.data.curves.new('_t', 'FONT'); cu.body = 'SELECT' if sx < 0 else 'SET'; cu.font = bpy.data.fonts.load('C:/Windows/Fonts/arialbi.ttf', check_existing=True); cu.size = 3.5; cu.extrude = .16; cu.align_x = 'LEFT' if sx < 0 else 'RIGHT'; cu.resolution_u = 3
        ob = bpy.data.objects.new('_t', cu); bpy.context.scene.collection.objects.link(ob); me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(ob); t = len(tx.verts); tx.from_mesh(me); tx.verts.ensure_lookup_table()
        for w in tx.verts[t:]: x, y, h = w.co; w.co = P(x+(-49.8 if sx < 0 else 49.9), y-29.4, 11.95+h)
        bpy.data.meshes.remove(me)
    cermin(tombol); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); stir('Speedo_Tombol', bm, 'Rubber_Grip', sharp_angle=35); stir('Speedo_Tombol_Huruf', tx, 'Satin_Hitam', sharp_angle=30, weighted=False)
    # --- tiang lambang: satu bongkah dari bawah mika sampai batang setang
    w = dict(a0=(0, -23.2, 12.6), a1=(17.6, -23.2, 12.6), b0=(0, -28.8, 18), b1=(16, -28.8, 18), c1=(31.5, -51, 12.5), f0=(0, -73.6, 13.9), f1=(29, -73.6, 13.9), s1=(40.2, -69.4, 13), g0=(0, -110, 6), g1=(20.5, -110, 6), k1=(26.5, -108, 2.5), h0=(0, -143, -13), h1=(13.5, -143, -13), i1=(16.5, -143.5, -16),
             a0x=(0, -23.2, 2), a1x=(17.6, -23.2, 2), c1x=(31.5, -51, 2), s1x=(40, -70, 0), k1x=(26.5, -108, -9), i1x=(16.5, -143.5, -28), h0x=(0, -145, -28))
    mk = [('a0', 'a1', 'b1', 'b0'), ('a1', 'c1', 'b1'), ('c1', 's1', 'f1', 'b1'), ('b0', 'b1', 'f1', 'f0'), ('f0', 'f1', 'g1', 'g0'), ('f1', 's1', 'k1', 'g1'), ('g0', 'g1', 'h1', 'h0'), ('g1', 'k1', 'i1', 'h1'),
          ('a0x', 'a1x', 'a1', 'a0'), ('a1x', 'c1x', 'c1', 'a1'), ('c1x', 's1x', 's1', 'c1'), ('s1x', 'k1x', 'k1', 's1'), ('k1x', 'i1x', 'i1', 'k1'), ('i1x', 'h0x', 'h0', 'h1', 'i1')]
    bm = bmesh.new(); C = {}; cermin(lambda sx: poli(bm, C, w, mk, sx)); tumpul(bm, 1.5, 3, 5.); stir('Speedo_Tiang', bm, 'Hitam_Kilap', sharp_angle=40)
    return lengan(m, kk, stir)

def lengan(m, kk, stir):
    """Kulit setang belakang: strip putih sempit di atas, lengan hitam dengan ceruk segitiga, selubung batang."""
    X = lambda u, v, n: m(u, v, n-N0)      # n langsung di kerangka M
    # garis lipat, tepi bawah, dan ceruk dibaca dari foto pabrik (ukur/garis_saklar.py)
    d = dict(h2=X(97, 31, -4), ou2=X(142, 23, -6), w1=X(100, 21, 1), w2=X(146, 16.5, -2), a1=X(96.5, 23, -5), ow=X(147.5, -1, -7), sm=X(159, -18, -15), fs=X(157, -37, -26), b1=X(52, -108, -14),
             c2=X(73, -43.8, 5), c3=X(40, -63, 6), c4=X(38, -69, 5.2), e1=X(105, -27.5, 3.2), e2=X(130, -19.5, 0), em=X(84, -47.5, .4), f1=X(113, -36.5, -5), f2=X(133, -31.5, -11),
             p1=X(121.5, 12.5, .4), p2=X(136.5, 12, -1), p3=X(133.5, -9.5, -.8), p4=X(102, -22.8, 2.8), qp1=X(121.8, 11, -21), qp2=X(135.8, 10.5, -21), qp3=X(134, -2.5, -15), qp4=X(119.5, -7, -12),
             g1=X(153, -55, -33), g2=X(124, -58, -30), g3=X(107, -62, -26), g4=X(87, -76, -20), g5=X(72, -88, -17),
             k2=X(21, -111, -4), k3=X(12, -141, -22), k0=X(0, -141, -22), t1=X(38, -150, -31), t0=X(0, -165, -44))
    d['sw1'] = d['ow']; d['sw2'] = d['g1']
    atas = [('a1', 'w1', 'p1', 'p4'), ('w1', 'w2', 'p2', 'p1'), ('w2', 'ow', 'p3', 'p2'), ('ow', 'sm', 'e2', 'p3'), ('p4', 'p3', 'e2', 'e1'), ('a1', 'p4', 'e1', 'c2')]
    bawah = [('c3', 'c2', 'em', 'c4'), ('c2', 'e1', 'f1', 'em'), ('e1', 'e2', 'f2', 'f1'), ('e2', 'sm', 'fs', 'f2'), ('f2', 'fs', 'g1', 'g2'), ('f1', 'f2', 'g2', 'g3'), ('em', 'f1', 'g3', 'g4'), ('c4', 'em', 'g4', 'g5'), ('c4', 'g5', 'b1', 'k2'), ('b1', 't1', 'k3', 'k2'), ('t1', 't0', 'k0', 'k3')]
    kulit(d, {'Kowl_Setang_Putih_Blk': ('Paint_MatteWhite', [('h2', 'ou2', 'w2', 'w1')])}, {}, keluar=(0, -1, .3), celah=.0005, tebal=.0022, tajam=('h2', 'ou2', 'w1', 'w2'), **kk())
    # lengan hitam: bidang tegas berlipatan lurus, ceruk segitiga menyatu (turun 11 mm di sisi luar, habis di ujung dalam)
    ring = ('p1', 'p2', 'p3', 'p4'); sisi = [(ring[i], ring[(i+1) % 4], 'q'+ring[(i+1) % 4], 'q'+ring[i]) for i in range(4)]+[tuple('q'+k for k in ring)]
    bm = bmesh.new(); C = {}; ce = bm.edges.layers.float.new('crease_edge'); cv = bm.verts.layers.float.new('crease_vert')
    for sx in (1, -1):
        for f in atas+bawah+sisi:
            vs = []
            for k in f:
                p = (round(d[k][0]*sx, 6)+0., round(d[k][1], 6), round(d[k][2], 6))
                if p not in C: C[p] = bm.verts.new(B(*p))
                vs.append(C[p])
            bm.faces.new(vs if sx > 0 else vs[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); arah = B(*m(0, 0, 1000))-B(*m(0, 0, 0))
    if sum((f.normal*f.calc_area() for f in bm.faces), Vector()).dot(arah) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    # haluskan: hanya tepi, lipatan c4-em-e1-e2-sm, dan ceruk yang tetap tajam
    lipat = {frozenset(p): w for w, L in ((.42, ('c3 c2', 'c2 e1', 'e1 e2', 'e2 sm')), (.22, ('c4 em', 'em f1', 'f1 f2', 'f2 fs'))) for p in (x.split() for x in L)}
    for f in sisi:
        for i in range(len(f)): lipat[frozenset((f[i], f[(i+1) % len(f)]))] = .86
    kn = {p: v for p, v in C.items()}; nm = {}
    for k in d: nm.setdefault((round(abs(d[k][0]), 6), round(d[k][1], 6), round(d[k][2], 6)), k)
    nama = {v: nm.get((abs(p[0]), p[1], p[2])) for p, v in kn.items()}; bulat_ = {'sm', 'fs', 'g1', 'g2', 'g3', 'g4', 'g5', 'b1', 'ow', 'sw1', 'sw2'}
    for e in bm.edges:
        n_ = [nama[v] for v in e.verts]
        if e.is_boundary:
            e[ce] = 1.
            for v in e.verts: v[cv] = .45 if nama[v] in bulat_ else 1.
        elif frozenset(n_) in lipat: e[ce] = lipat[frozenset(n_)]
        elif set(n_) & {'a1', 'w1', 'w2'}: e[ce] = .8      # supaya sudut dekat strip putih tidak melintir
    for v in bm.verts:
        if nama[v] in ('p1', 'p2', 'p3', 'p4', 'qp1', 'qp2', 'qp3', 'qp4'): v[cv] = .55
    me = bpy.data.meshes.new('_l'); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new('_l', me); common.STATE['ROOT_COL'].objects.link(ob)
    md = ob.modifiers.new('S', 'SUBSURF'); md.levels = 4; md.use_limit_surface = False; me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(ob)
    bm = bmesh.new(); bm.from_mesh(me2); bpy.data.meshes.remove(me2)
    for lap in (bm.edges.layers.float.get('crease_edge'),):
        if lap: bm.edges.layers.float.remove(lap)
    O_ = B(*m(0, 0, 0)); V_ = (B(*m(0, 1000, 0))-O_).normalized()
    r = bmesh.ops.extrude_edge_only(bm, edges=[e for e in bm.edges if e.is_boundary]); arah.normalize()
    for v in r['geom']:
        if isinstance(v, bmesh.types.BMVert): w = v.co-O_; v.co += (lambda k: Vector((0, .0050, .0016))*k-arah*.0045*(1-k))(max(0., min(1., (-w.dot(V_)-.030)/.028))*max(0., min(1., (abs(v.co.x)-.044)/.012)))      # tepi bawah melipat ke depan, bukan memanjang ke bawah
    bm.normal_update()
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if len(e.link_faces) == 2 and math.degrees(e.calc_face_angle(0.)) > 20], offset=.0011, segments=3, profile=.6, affect='EDGES', clamp_overlap=True)
    stir('Kowl_Setang_Lengan', bm, 'Plastic_MatteBlack', sharp_angle=40)
    return d
