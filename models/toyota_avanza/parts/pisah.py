"""Pisahkan bagian bergerak ke poros sendiri: empat pintu, spion, pintu bagasi, setir. Dipanggil setelah semua bagian jadi."""
import math, re
import bpy, bmesh
from mathutils import Matrix, Vector
from . import common
from .common import B
from .setir import W
PINTU = {'F': r'(Pintu_Depan_|Kaca_Pintu_Depan|Bingkai_Pintu_Depan|Bingkai_Dalam_Depan|List_Sabuk_Depan|Gagang_Pintu_Depan|Kunci_Pintu_Depan|Talang_Air_Depan|Saklar_Pintu_(Pengemudi|Kiri)|Speaker_Depan|Gagang_Dalam_Depan|Kunci_Dalam_Depan)', 'R': r'(Pintu_Belakang_|Kaca_Pintu_Belakang|Bingkai_Pintu_Belakang|Bingkai_Dalam_Belakang|List_Sabuk_Belakang|Gagang_Pintu_Belakang|Tutup_Kunci_Belakang|Talang_Air_Belakang|Saklar_Pintu_Belakang|Speaker_Belakang|Gagang_Dalam_Belakang|Kunci_Dalam_Belakang)'}
SPION = r'(Spion_(?!Tengah)|Lampu_Sein_Spion)'
BAGASI = r'(Pintu_Bagasi|Kaca_Belakang|Bingkai_Kaca_Belakang|Penutup_Lampu_Rem|Rem_Atas|Spoiler|Emblem_Belakang|Huruf_|Lampu_Pintu_|Lampu_Pelat|Pelat_.*Belakang|Pembuka_Bagasi|Wiper_Belakang|Bagasi_Dalam|Garnis|Pilar_Hitam)'
SETIR = r'(Setir_(?!Kolom)|Tombol_(Arah|Mode|Pilih|Suara|Trip)|Trip_Huruf)'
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
    bpy.context.view_layer.update(); K = common.STATE['ROOT_COL'].objects; E = {}
    def poros(n, p, M=None, induk=None): e = bpy.data.objects.new(n, None); e.empty_display_size = .08; K.link(e); e.matrix_world = Matrix.Translation(p)@(M or Matrix.Identity(4)); bpy.context.view_layer.update(); (induk is not None) and _induk(e, induk); bpy.context.view_layer.update(); E[n] = e; return e
    for sx, t in ((-1, 'L'), (1, 'R')):
        d = poros(f'Door_F{t}', B(sx*.846, .434, .70)); poros(f'Door_R{t}', B(sx*.838, 1.532, .70)); poros(f'Mirror_{t}', B(sx*.885, .60, 1.09), None, d)
    poros('Tailgate', B(0, 3.045, 1.600)); n = Vector((W.n[0], -W.n[1], W.n[2])).normalized(); poros('Steering_Wheel', B(*W.c), n.to_track_quat('Z', 'X').to_matrix().to_4x4()); n_ = 0
    for o in [o for o in K if o.type == 'MESH' and o.parent is None]:
        for g, r in PINTU.items():
            if re.match(r, o.name): [_induk(a, E[f'Door_{g}{"L" if s < 0 else "R"}']) for a, s in _belah(o)]; n_ += 1; break
        else:
            if re.match(SPION, o.name): [_induk(a, E[f'Mirror_{"L" if s < 0 else "R"}']) for a, s in _belah(o)]; n_ += 1
            elif o.name.startswith('Knuckle'): [_induk(a, bpy.data.objects[f'Kemudi_F{"L" if s < 0 else "R"}']) for a, s in _belah(o)]; n_ += 1
            elif re.match(BAGASI, o.name) and 'Depan' not in o.name: _induk(o, E['Tailgate']); n_ += 1
            elif re.match(SETIR, o.name): _induk(o, E['Steering_Wheel']); n_ += 1
    bpy.context.view_layer.update(); print('dipisah', n_, 'objek; tetap:', ' '.join(sorted(o.name for o in K if o.type == 'MESH' and o.parent is None and not re.match(r'(Jok|Sabuk|Lampu_Depan|Lampu_Belakang|Pegangan)', o.name))))
