"""Pengikat bodi: sekrup, klip dorong, baut behel, dan kabel bodi. Titik diproyeksikan ke permukaan panel."""
import bmesh, bpy, numpy as np
from mathutils import Vector
from . import common
from .common import B, new_obj, add_tube, add_box, ellipse_2d, catmull
from .stiker import _pohon
from .alat import *
def detail_bodi():
    bpy.context.view_layer.update(); hi = bmesh.new(); lk = bmesh.new(); C = {}
    def di(o, asal, arah):
        if o not in C: C[o] = _pohon(o)
        h = C[o].ray_cast(Vector(asal), Vector(arah), 1.2)
        if h[0] is None: print('sekrup luput', o, tuple(round(v, 2) for v in asal)); return None
        n = h[1] if h[1].dot(Vector(arah)) < 0 else -h[1]; return h[0], n
    def sekrup(o, asal, arah, r=.0046, jenis='plus', bm=None):
        q = di(o, asal, arah)
        if q: putar(lk, q[0]-q[1]*.0015, q[1], [(0, r*1.75), (.0017, r*1.75), (.0021, r*1.60), (.0021, r*1.35), (.0010, r*1.30)], 28); baut(hi if bm is None else bm, q[0]-q[1]*.0004, q[1], r, r*.55, jenis, ring=False)
    def klip(o, asal, arah, r=.0062):
        q = di(o, asal, arah)
        if q: putar(lk, q[0]-q[1]*.001, q[1], [(0, r), (.0016, r), (.0024, r*.86), (.0024, r*.60), (.0014, r*.56), (.0014, r*.42), (.0020, r*.36)], 28)
    for sx in (1, -1):
        for o, s, z in (('Dek_Samping', .46, .255), ('Dek_Samping', .66, .250), ('Dek_Samping', .86, .30)): klip(o, B(sx*.6, s, z), (-sx, 0, 0))
        for o, s, z in (('Kaki_Bawah', .285, .215), ('Pelindung_Lutut', .250, .47)): sekrup(o, B(sx*.6, s, z), (-sx, 0, 0))
        sekrup('Dek_Dalam_Hitam', B(sx*.155, .75, .300), (0, 1, 0)); sekrup('Dek_Dalam_Putih', B(sx*.088, .75, .8795), (0, 1, 0), .0042)
        for s in (.50, .62): sekrup('Dek_Lantai', B(sx*.085, s, .60), (0, 0, -1), .0050)
    new_obj('Pengikat_Hitam', hi, 'Dark_Steel', sharp_angle=30); new_obj('Pengikat_Cekungan', lk, 'Plastic_MatteBlack', sharp_angle=34)
    # kabel bodi dan selang di ruang sokbreker
    k = bmesh.new(); t = bmesh.new()
    for P, r in (([(-.100, .800, .330), (-.090, .930, .520), (-.082, 1.130, .660), (-.074, 1.250, .720)], .0052), ([(.098, .830, .350), (.088, .950, .535), (.080, 1.150, .668), (.070, 1.270, .728)], .0045), ([(-.060, .900, .440), (-.076, .990, .560), (-.070, 1.120, .640)], .0036), ([(.020, .860, .400), (.060, .960, .540), (.072, 1.100, .640)], .0032)):
        c = [Vector(q) for q in catmull([B(*q) for q in P], 9)]; add_tube(k, c, ellipse_2d(r, r, 12))
        for i in range(4, len(c)-3, 6): klem(t, c[i], c[i+1]-c[i-1], r+.0002, .006)
    add_box(t, B(-.094, 1.02, .585), (.018, .040, .024), (-38, 0, 0), bev=.002); add_box(t, B(.084, 1.04, .600), (.018, .036, .022), (-38, 0, 0), bev=.002)
    new_obj('Kabel_Bodi', k, 'Rubber_Grip', sharp_angle=60); new_obj('Kabel_Klem', t, 'Satin_Hitam', sharp_angle=32)
