"""Isi gelap di balik kulit bodi: lantai, bak dalam, rumah roda, sekat."""
from .kecil import *
from .common import WB
def rumah_roda():
    for n, s0, z0, r, x0, a0, a1 in (('Depan', .0, .340, .376, .56, -8, 190), ('Belakang', WB, .3525, .402, .55, -10, 188)):
        t = np.radians(np.linspace(a0, a1, 34)); G = [[(x, s0-r*math.cos(u), z0+r*math.sin(u)) for u in t] for x in (.955, .80, x0)]; muka_kisi('Rumah_Roda_'+n, G, 'Gelap', .003, True, uv=0); L = [(s0-r*math.cos(u), z0+r*math.sin(u)) for u in t]; pel('Rumah_Roda_Dinding_'+n, sisi_x(x0), L, 'Gelap', -.003, 0, 0, cermin=True, uv=0)
def bak():
    """Badan dalam: menutup pandangan tembus dari lubang udara."""
    kotak('Lantai', [((0, 1.32, .076), (1.36, 3.30, .012)), ((.80, 1.31, .077), (.32, 1.72, .010)), ((-.80, 1.31, .077), (.32, 1.72, .010))], 'Karbon', .002)
    kotak('Bak_Dalam', [((0, .13, .31), (1.08, 1.30, .40)), ((.80, 1.34, .36), (.02, 1.45, .50)), ((-.80, 1.34, .36), (.02, 1.45, .50)), ((0, .62, .43), (1.50, .015, .62)), ((0, 2.07, .42), (1.62, .015, .62)), ((0, 2.74, .42), (1.06, 1.30, .56))], 'Gelap', .0)
def lapis():
    """Lapisan gelap di balik panel cat supaya sisi dalamnya tidak menampilkan corak."""
    import bpy
    for o in [o for o in common.STATE['ALL_OBJS'] if o.type == 'MESH' and o.data.materials and o.data.materials[0].name == 'Cat']:
        bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
        for v in bm.verts: v.co -= v.normal*(.020 if float(__import__('os').environ.get('AMG_H', '.022')) > .03 else .010)
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces)); me = bpy.data.meshes.new('t'); q = new_obj('Dalam_'+o.name, bm, 'Gelap', sharp_angle=None, weighted=False); m = q.modifiers.new('D', 'DECIMATE'); m.ratio = .12; bpy.context.view_layer.objects.active = q; bpy.ops.object.modifier_apply(modifier='D'); bpy.data.meshes.remove(me)
        for u in list(q.data.uv_layers): q.data.uv_layers.remove(u)
BAGIAN = dict(lapis=lapis, rumah_roda=rumah_roda, bak=bak)
