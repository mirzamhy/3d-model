"""Lambang dan baut yang menempel di bodi: letaknya piksel foto, dijatuhkan ke kulit lewat sinar kamera; semuanya dicerminkan ke sisi kanan."""
import bpy, bmesh, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from . import common
from .common import B, new_obj
from .alat import bulat, putar, baut, rangka3
from .garis import _sinar
from .lambang import garpu
class Kulit:
    def __init__(s, *nama):
        V, F = [], []
        for n in nama: o = bpy.data.objects[n]; M = o.matrix_world; b = len(V); V += [M@v.co for v in o.data.vertices]; F += [[i+b for i in f.vertices] for f in o.data.polygons]
        s.t = BVHTree.FromPolygons(V, F)
    def foto(s, k, uv, h=0.):
        p, d = _sinar(k, np.array([uv], float)); e = (B(*(p+d[0]))-B(*p)).normalized(); q, n, _, _ = s.t.ray_cast(B(*p), e)
        if q is None: raise RuntimeError(f'pernik meleset f{k} {uv}')
        n = n if n.dot(e) < 0 else -n; return q+n*h, n
    def dekat(s, P): q, n, _, _ = s.t.find_nearest(P); n = n if n.dot(Vector((q.x, 0, .1))) > 0 else -n; return q, n
def cerm(v): return Vector((-v.x, v.y, v.z))
def stiker(nama, K, k, q, mat, h=.0006, n=(26, 7)):
    """q = kiri-atas, kanan-atas, kanan-bawah, kiri-bawah di foto sisi kiri; tulisan tetap terbaca di kedua sisi."""
    a, b, c, d = (np.array(p, float) for p in q); bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    for sx in (1, -1):
        G = {}
        for i in range(n[0]):
            for j in range(n[1]): s, t = i/(n[0]-1), j/(n[1]-1); p = K.foto(k, (a*(1-s)+b*s)*(1-t)+(d*(1-s)+c*s)*t, h)[0]; G[i, j] = bm.verts.new(p if sx > 0 else cerm(p))
        for i in range(n[0]-1):
            for j in range(n[1]-1):
                L = [(i, j+1), (i+1, j+1), (i+1, j), (i, j)]; L = L if sx > 0 else L[::-1]; f = bm.faces.new([G[x] for x in L])
                for l, (x, y) in zip(f.loops, L): u = x/(n[0]-1); l[uv].uv = (u if sx > 0 else 1-u, 1-y/(n[1]-1))
    new_obj(nama, bm, mat, sharp_angle=180, weighted=False)
def lencana_turbo():
    K = Kulit('Kowl_Sisi'); P = np.array(bulat([(745,402.5),(751,391),(782,373.5),(785.5,374),(778,386),(752,402.5)], [.6, 2, .6, .6, 2, .6], 4)); c = P.mean(0); rim, isi = bmesh.new(), bmesh.new()
    for bm, R in ((rim, ((1.10, -.0006), (1.08, .0012), (1.02, .0016), (.96, .0012))), (isi, ((.98, .0011), (.6, .0013), (.2, .0013)))):
        for sx in (1, -1):
            V = [[(lambda p: bm.verts.new(p if sx > 0 else cerm(p)))(K.foto(25, c+(q-c)*k, h)[0]) for q in P] for k, h in R]; m = len(P); fs = [bm.faces.new((u[i], u[(i+1) % m], v[(i+1) % m], v[i])) for u, v in zip(V, V[1:]) for i in range(m)]
            if bm is isi: fs.append(bm.faces.new(V[-1]))
            for f in fs: f.normal_update()
            if sum(f.normal.x*f.calc_area() for f in fs)*(-sx) < 0: bmesh.ops.reverse_faces(bm, faces=fs)
    new_obj('Lencana_Turbo_Bingkai', rim, 'Krom_Gelap', sharp_angle=50); new_obj('Lencana_Turbo', isi, 'Hitam_Kilap', sharp_angle=50)
    stiker('Teks_Turbo', K, 25, [(752.5,393), (780,377.5), (777,384.5), (751.5,399.5)], 'Emblem_Turbo', .0018, (16, 5))
def lambang_kowl(r=.0205):
    K = Kulit('Kowl_Sisi')
    for sx in (-1, 1):
        q, n = K.dekat(B(sx*.245, .248, .817)); v = Vector((0, 0, 1)); v = (v-n*v.dot(n)).normalized(); u = v.cross(n); garpu(rangka3(q+n*.0012, u, v, n), r, 'Emblem_Kowl_'+('Kiri' if sx < 0 else 'Kanan'), 'Hitam_Kilap', 'Krom')
def lambang_ekor():
    from . import ekor
    p, a, r = ekor._C['emblem']; v = Vector((0, 0, 1)); v = (v-a*v.dot(a)).normalized(); garpu(rangka3(p, v.cross(a), v, a), r, 'Emblem_Ekor', 'Hitam_Kilap', 'Krom')
def baut_dek():
    """Dua baut di faset depan panel samping, masing-masing di dasar cekungan bulat."""
    K = Kulit('Panel_Samping'); c, b = bmesh.new(), bmesh.new()
    for uv in ((713.4, 658.7), (756.7, 689.5)):
        q, n = K.foto(23, uv)
        for f in (lambda x: x, cerm): p, m = f(q), f(n); putar(c, p-m*.0030, m, [(0, .0120), (.0036, .0116), (.0043, .0106), (.0040, .0094), (.0034, .0080), (.0034, .0002)], 36); baut(b, p+m*.0004, m, .0066, .0034, 'L')
    new_obj('Baut_Dek_Cekung', c, 'Cat_Samping', sharp_angle=50); new_obj('Baut_Dek', b, 'Baut_Hitam', sharp_angle=30)
def baut_garpu():
    K = Kulit('Tutup_Garpu'); L = common.STATE['STEER_EMPTY'].matrix_world.inverted(); N = L.to_3x3(); c, b = bmesh.new(), bmesh.new()
    for sx in (1, -1):
        for s, z in ((.038, .447), (-.003, .367)): q, n = K.dekat(B(sx*.127, s, z)); q, n = L@q, N@n; putar(c, q-n*.0250, n, [(0, .0070), (.0225, .0070), (.0240, .0088), (.0262, .0092), (.0268, .0084), (.0262, .0072)], 32); baut(b, q+n*.0004, n, .0066, .0034, 'L')
    e = common.STATE['STEER_EMPTY']; new_obj('Baut_Garpu_Cincin', c, 'Satin_Hitam', parent=e, sharp_angle=40); new_obj('Baut_Garpu', b, 'Baut_Hitam', parent=e, sharp_angle=30)
def bangun():
    bpy.context.view_layer.update(); ada = lambda *n: all(q in bpy.data.objects for q in n)
    if ada('Kowl_Sisi'): lencana_turbo(); lambang_kowl()
    if ada('Buntut_Sisi'): stiker('Emblem_NMAX', Kulit('Buntut_Sisi'), 23, [(1312, 526), (1399, 499), (1395, 516), (1311, 543)], 'Emblem_NMAX', .0010)
    if ada('Emblem_Ekor_Dudukan'): lambang_ekor()
    if ada('Panel_Samping'): baut_dek()
    if ada('Tutup_Garpu'): baut_garpu()
    if ada('Saringan_Muka'): yecvt()
def yecvt():
    """Lencana YECVT hanya di sisi kiri, di muka tutup saringan udara."""
    K = Kulit('Saringan_Muka'); a, b, c, d = (np.array(p, float) for p in ((1322,735), (1378,734), (1378,745), (1322,746))); bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); n = (14, 4); G = {(i, j): bm.verts.new(K.foto(23, (a*(1-i/13)+b*i/13)*(1-j/3)+(d*(1-i/13)+c*i/13)*j/3, .0007)[0]) for i in range(14) for j in range(4)}
    for i in range(13):
        for j in range(3):
            L = [(i, j+1), (i+1, j+1), (i+1, j), (i, j)]; f = bm.faces.new([G[x] for x in L])
            for l, (x, y) in zip(f.loops, L): l[uv].uv = (x/13, 1-y/3)
    new_obj('Emblem_YECVT', bm, 'Emblem_YECVT', sharp_angle=180, weighted=False)
