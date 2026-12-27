"""Pisahkan bagian bergerak ke poros sendiri: empat pintu, spion, pintu bagasi, setir. Dipanggil setelah semua bagian jadi."""
import math, re
import bpy, bmesh
from mathutils import Matrix, Vector
from . import common
from .common import B, HALF_WB
from .setir import W
PINTU = {'F': r'(Pintu_Depan_|Kaca_Pintu_Depan|Bingkai_Dalam_Depan_D|Bingkai_Pintu_Depan|Bingkai_Jendela_D|Karet_Kaca_Depan|Pilar_B_Depan|Lis_Sabuk_Depan|Segitiga_Spion|Gagang_Pintu_Depan|Tutup_Kunci_Depan|Lubang_Kunci|Saklar_Pintu_(Pengemudi|Penumpang)|Speaker_Depan|Gagang_Dalam_Depan)', 'R': r'(Pintu_Belakang_|Kaca_Pintu_Belakang|Kaca_Seperempat|Pembatas_Kaca|Bingkai_Seperempat|Bingkai_Dalam_Belakang|Bingkai_Pintu_Belakang|Bingkai_Jendela_B|Karet_Kaca_Belakang|Pilar_B_Belakang|Lis_Sabuk_Belakang|Gagang_Pintu_Belakang|Tutup_Kunci_Belakang|Saklar_Pintu_Belakang|Speaker_Belakang|Gagang_Dalam_Belakang)'}
SPION = r'(Spion_(?!Tengah)|Lampu_Sein_Spion)'
BAGASI = r'(Pintu_Bagasi|Kaca_Belakang|Spoiler|Lampu_Rem_Tiga|Wiper_Belakang|Emblem_Belakang|Emblem_RS_Belakang|Huruf_(Brio|iVTEC)|Ceruk_(Tombol|Tutup)|Bagasi_Dalam|Rak_Tali)'
SETIR = r'(Setir_(?!Poros))'
# batas (z, s) antara segitiga tetap dan pintu depan, lalu antara pintu depan dan belakang; dibaca dari celah segitiga spion dan pilar B
BATAS_D = [(.80, .440), (.890, .443), (.958, .4556), (1.006, .478), (1.054, .4925), (1.102, .5215), (1.115, .50), (1.6, .50)]
BATAS_B = [(.80, 1.462), (.96, 1.4855), (1.010, 1.4802), (1.158, 1.4648), (1.232, 1.4807), (1.306, 1.4983), (1.380, 1.5320), (1.6, 1.63)]
def _potong(nama, batas):
    """Bagi satu objek panjang menurut garis patah [(z, s), ...]: potong di tiap ruas, lalu tiap muka masuk ke sisi pusatnya; akhiran A, D, B."""
    import numpy as np
    o = bpy.data.objects.get(nama)
    if o is None: return
    bm = bmesh.new(); bm.from_mesh(o.data)
    for L in batas:
        for (z0, s0), (z1, s1) in zip(L, L[1:]):
            f = [f for f in bm.faces if any(z0-.03 < v.co.z < z1+.03 for v in f.verts) and min(HALF_WB-v.co.y for v in f.verts) < max(s0, s1)+.03 and max(HALF_WB-v.co.y for v in f.verts) > min(s0, s1)-.03]
            g = list({e for q in f for e in q.edges})+list({v for q in f for v in q.verts})+f
            if f: bmesh.ops.bisect_plane(bm, geom=g, plane_co=B(0, s0, z0), plane_no=Vector((0, -(z1-z0), -(s1-s0))).normalized())
    for t in range(len(batas)+1):
        c = bm.copy(); k = lambda q: sum(HALF_WB-q.y > np.interp(q.z, *zip(*L)) for L in batas); bmesh.ops.delete(c, geom=[f for f in c.faces if k(f.calc_center_median()) != t], context='FACES')
        if c.faces: me = o.data.copy(); c.to_mesh(me); q = bpy.data.objects.new(f'{nama}_{"ADB"[t]}', me); common.STATE['ROOT_COL'].objects.link(q); q.matrix_world = o.matrix_world.copy()
        c.free()
    bm.free(); bpy.data.objects.remove(o)
def _belah(o):
    """Objek bercermin -> _L (x<0) dan _R (x>0)."""
    x = [v.co.x for v in o.data.vertices]
    if min(x) > -.02 or max(x) < .02: return [(o, 1 if max(x) >= .02 else -1)]
    H = []
    for sx, t in ((-1, 'L'), (1, 'R')):
        me = o.data.copy(); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x*sx < 0], context='VERTS'); bm.to_mesh(me); bm.free(); n = bpy.data.objects.new(f'{o.name}_{t}', me); common.STATE['ROOT_COL'].objects.link(n); n.matrix_world = o.matrix_world.copy(); H.append((n, sx))
    bpy.data.objects.remove(o); return H
def _induk(o, p): o.parent = p; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = p.matrix_world.inverted()@o.matrix_world
def pisah():
    _potong('Bingkai_Jendela', [BATAS_D, BATAS_B]); _potong('Bingkai_Dalam_Depan', [BATAS_D]); bpy.context.view_layer.update(); K = common.STATE['ROOT_COL'].objects; E = {}
    def poros(n, p, M=None, induk=None): e = bpy.data.objects.new(n, None); e.empty_display_size = .08; K.link(e); e.matrix_world = Matrix.Translation(p)@(M or Matrix.Identity(4)); bpy.context.view_layer.update(); (induk is not None) and _induk(e, induk); bpy.context.view_layer.update(); E[n] = e; return e
    for sx, t in ((-1, 'L'), (1, 'R')):
        d = poros(f'Door_F{t}', B(sx*.836, .412, .62)); poros(f'Door_R{t}', B(sx*.842, 1.466, .62)); poros(f'Mirror_{t}', B(sx*.800, .560, .930), None, d)
    poros('Tailgate', B(0, 2.546, 1.430)); n = Vector((W.n[0], -W.n[1], W.n[2])).normalized(); poros('Steering_Wheel', B(*W.c), n.to_track_quat('Z', 'X').to_matrix().to_4x4()); n_ = 0
    for o in [o for o in K if o.type == 'MESH' and o.parent is None]:
        for g, r in PINTU.items():
            if re.match(r, o.name): [_induk(a, E[f'Door_{g}{"L" if s < 0 else "R"}']) for a, s in _belah(o)]; n_ += 1; break
        else:
            if re.match(SPION, o.name): [_induk(a, E[f'Mirror_{"L" if s < 0 else "R"}']) for a, s in _belah(o)]; n_ += 1
            elif o.name.startswith('Knuckle'): [_induk(a, bpy.data.objects[f'Kemudi_F{"L" if s < 0 else "R"}']) for a, s in _belah(o)]; n_ += 1
            elif re.match(BAGASI, o.name) and 'Depan' not in o.name: _induk(o, E['Tailgate']); n_ += 1
            elif re.match(SETIR, o.name): _induk(o, E['Steering_Wheel']); n_ += 1
    bpy.context.view_layer.update(); print('dipisah', n_, 'objek; tetap:', ' '.join(sorted(o.name for o in K if o.type == 'MESH' and o.parent is None and not re.match(r'(Jok|Sabuk|Lampu_Depan|Lampu_Belakang|Pegangan)', o.name))))
