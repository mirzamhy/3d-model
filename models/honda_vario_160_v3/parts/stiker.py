"""Emblem yang mengikuti lengkung panel (proyeksi sinar ke mesh)."""
import json
import bmesh, bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from . import common
from .panel import AKAR, sinar
from .common import B, R_R, new_obj
def _pohon(n):
    o = bpy.data.objects[n]; m = o.matrix_world; return BVHTree.FromPolygons([m@v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons])
def pasang(bm, target, pusat, kanan, atas, lebar, tinggi, kotak, naik=.0006, nu=20):
    """pusat, kanan, atas dalam sumbu Blender; kanan = arah baca."""
    uv = bm.loops.layers.uv.verify(); bv = _pohon(target); u = Vector(kanan).normalized(); n = u.cross(Vector(atas)).normalized(); v = n.cross(u); c = Vector(pusat); nv = max(3, int(nu*tinggi/lebar)); G = {}; kena = 0
    for i in range(nu+1):
        for j in range(nv+1):
            h = bv.ray_cast(c+u*lebar*(i/nu-.5)+v*tinggi*(j/nv-.5)+n*.06, -n, .12)
            if h[0] is not None: G[i, j] = (bm.verts.new(h[0]+h[1]*naik), i/nu, j/nv); kena += 1
    a, b, e, d = kotak
    for i in range(nu):
        for j in range(nv):
            q = [G.get(k) for k in ((i, j), (i+1, j), (i+1, j+1), (i, j+1))]
            if None in q: continue
            f = bm.faces.new([x[0] for x in q])
            for l, x in zip(f.loops, q): l[uv].uv = (a+(e-a)*x[1], b+(d-b)*x[2])
    print(f'emblem di {target}: {kena}/{(nu+1)*(nv+1)} titik kena')
def tempel_semua():
    bpy.context.view_layer.update(); D = json.loads((AKAR/'textures'/'decals.json').read_text()); bm = bmesh.new(); lm = bmesh.new(); st = bmesh.new()
    w = sinar('C', 508, 812, ['Sayap_Samping']); r = sinar('A', 172, 434, ['Panel_Belakang'])
    for sx in (1, -1):
        pasang(bm, 'Sayap_Samping', B(sx*w[0], w[1], w[2]), (0, sx, 0) if sx > 0 else (0, -1, 0), (0, 0, 1), .088, .011, D['honda_word_dark'][:4])
        k = Vector((0, 1, -.62)) if sx > 0 else Vector((0, -1, .62)); pasang(lm, 'Panel_Belakang', B(sx*r[0], r[1], r[2]), k, (0, .62, 1), .165, .165*160/1024, (0, 0, 1, 1))
    pasang(st, 'Kowl_Setang_Visor', B(0, .290, 1.050), (-1, 0, 0), (0, -.6, .8), .062, .0077, D['honda_word_white'][:4])
    for sx in (1, -1): pasang(st, 'Spakbor_Depan', B(sx*.09, .030, .455), (0, sx, 0), (0, 0, 1), .034, .034/3.348, D['abs_badge'][:4])
    from .sisi_kiri import f as _f
    e = _f(880, 408, .172); e2 = _f(935, 392, .172); pasang(bm, 'Filter_Udara', B(*e), B(*e2)-B(*_f(835, 425, .172)), (0, 0, 1), .056, .0135, D['esp_plus_badge'][:4])
    new_obj('Emblem_Bodi', bm, 'Decals', sharp_angle=180, weighted=False); new_obj('Emblem_Vario160', lm, 'Lencana', sharp_angle=180, weighted=False)
    for v in st.verts: v.co = common.STEER_INV@v.co
    new_obj('Emblem_Setang', st, 'Decals', parent=common.STATE['STEER_EMPTY'], sharp_angle=180, weighted=False)
    # pelat belakang 275 x 110 mm dengan dudukan
    from .kokpit import Rangka, balok, tempel
    from .common import add_cyl
    R = Rangka((0, 1.590, .634), (0, .944, .33)); pb = bmesh.new(); balok(pb, R, 0, 0, .275, .110, .006, 0, .0014, ch=.0004); new_obj('Pelat_Dasar', pb, 'Brushed_Alu', sharp_angle=30)
    pb = bmesh.new(); tempel(pb, R, 0, 0, .275, .110, .0017, D['plate_rear'][:4]); new_obj('Pelat_Muka', pb, 'Decals', sharp_angle=180, weighted=False)
    pb = bmesh.new(); balok(pb, R, 0, 0, .170, .070, .008, -.024, -.0004, ch=.002)
    new_obj('Pelat_Dudukan', pb, 'Plastic_MatteBlack', sharp_angle=34); pb = bmesh.new()
    for x in (-.056, .056): add_cyl(pb, B(*R(x, .0385, .0010)), B(*R(x, .0385, .0050)), .0050, seg=6)
    new_obj('Pelat_Baut', pb, 'Chrome', sharp_angle=30)
