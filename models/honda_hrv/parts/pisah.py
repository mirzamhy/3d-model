"""Pisahkan bagian bergerak ke poros sendiri: empat pintu, spion, pintu bagasi, setir. Dipanggil setelah semua bagian jadi."""
import math, re
import bpy, bmesh
from mathutils import Matrix, Vector
from . import common
from .common import B, HALF_WB
from .setir import W
PINTU = {'F': r'(Pintu_Depan_|Kaca_Pintu_Depan|Bingkai_Dalam_Depan|Bingkai_Pintu_Depan|Karet_Kaca_Depan|Pilar_B_Depan|Lis_Sabuk_Depan|Segitiga_Spion|Gagang_Pintu_Depan|Tutup_Kunci_Depan|Lubang_Kunci|Saklar_Pintu_(Pengemudi|Penumpang)|Speaker_Depan|Gagang_Dalam_Depan|Ambang_Depan|Lis_Ambang_Depan)', 'R': r'(Pintu_Belakang_|Kaca_Pintu_Belakang|Bingkai_Dalam_Belakang|Bingkai_Pintu_Belakang|Karet_Kaca_Belakang|Pilar_B_Belakang|Lis_Sabuk_Belakang|Gagang_Pintu_Belakang|Saklar_Pintu_Belakang|Speaker_Belakang|Gagang_Dalam_Belakang|Ambang_Belakang|Lis_Ambang_Belakang|Pelapis_Roda_Belakang_Pintu)'}
SPION = r'(Spion_(?!Tengah)|Lampu_Sein_Spion)'
BAGASI = r'(Pintu_Bagasi|Kaca_Belakang|Spoiler|Lampu_Rem_Tiga|Wiper_Belakang|Emblem_Belakang|Emblem_RS_Belakang|Emblem_eHEV|Huruf_HRV|Bagasi_(Dalam|Selubung)|Kamera_Belakang|Tombol_Bagasi|Pelat_\w*Belakang|Lampu_Pelat|Lampu_Belakang_Bagasi|Lampu_Mundur|Lampu_Panel|Sein_Belakang_Dalam|Lampu_(Atas_Alas|Ruang_Alas|Pemandu|Rem_Bawah|Rem_Bilah|Rem_Tepi)$)'
SETIR = r'(Setir_(?!Poros))'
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
        d = poros(f'Door_F{t}', B(sx*.868, .400, .72)); poros(f'Door_R{t}', B(sx*.870, 1.550, .72)); poros(f'Mirror_{t}', B(sx*.850, .715, 1.060), None, d)
    poros('Tailgate', B(0, 2.583, 1.512)); n = Vector((W.n[0], -W.n[1], W.n[2])).normalized(); poros('Steering_Wheel', B(*W.c), n.to_track_quat('Z', 'X').to_matrix().to_4x4()); n_ = 0
    for o in [o for o in K if o.type == 'MESH' and o.parent is None]:
        for g, r in PINTU.items():
            if re.match(r, o.name): [_induk(a, E[f'Door_{g}{"L" if s < 0 else "R"}']) for a, s in _belah(o)]; n_ += 1; break
        else:
            if re.match(SPION, o.name): [_induk(a, E[f'Mirror_{"L" if s < 0 else "R"}']) for a, s in _belah(o)]; n_ += 1
            elif o.name.startswith('Knuckle'): [_induk(a, bpy.data.objects[f'Kemudi_F{"L" if s < 0 else "R"}']) for a, s in _belah(o)]; n_ += 1
            elif re.match(BAGASI, o.name) and 'Depan' not in o.name: _induk(o, E['Tailgate']); n_ += 1
            elif re.match(SETIR, o.name): _induk(o, E['Steering_Wheel']); n_ += 1
    bpy.context.view_layer.update(); print('dipisah', n_, 'objek; tetap:', ' '.join(sorted(o.name for o in K if o.type == 'MESH' and o.parent is None and not re.match(r'(Jok|Sabuk|Lampu_Depan|Lampu_Belakang|Pegangan)', o.name))))
