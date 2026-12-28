"""Isi gelap di balik kulit bodi: lantai, bak dalam, rumah roda, sekat."""
from .kecil import *
from .common import WB
def rumah_roda():
    for n, s0, z0, r, x0, xo, a0, a1 in (('Depan', 0., .340, .364, .54, .965, -4, 176), ('Belakang', WB, .355, .372, .52, .950, -14, 194)):
        t = np.radians(np.linspace(a0, a1, 34)); G = [[(x, s0-r*math.cos(u), z0+r*math.sin(u)) for u in t] for x in (xo, .78, x0)]; muka_kisi('Rumah_Roda_'+n, G, 'Gelap', .003, True, uv=0); L = [(s0-r*math.cos(u), z0+r*math.sin(u)) for u in t]; L = L+[(L[-1][0], .09), (L[0][0], .09)]; pel('Rumah_Roda_Dinding_'+n, sisi_x(x0), L, 'Gelap', -.003, 0, 0, cermin=True, uv=0)
def bak():
    """Badan dalam: menutup pandangan tembus dari lubang udara."""
    kotak('Lantai', [((0, 1.10, .074), (1.40, 3.60, .012)), ((.80, 1.33, .076), (.24, 1.72, .012)), ((-.80, 1.33, .076), (.24, 1.72, .012))], 'Karbon', .002)
    kotak('Bak_Dalam', [((0, -.40, .31), (1.04, .62, .40)), ((.835, 1.05, .40), (.02, 1.12, .44)), ((-.835, 1.05, .40), (.02, 1.12, .44)), ((0, .42, .38), (1.64, .015, .58)), ((0, 1.76, .42), (1.40, .015, .62)), ((0, 2.55, .44), (1.00, 1.36, .62)), ((0, 2.24, .30), (1.80, .015, .40))], 'Gelap', .0)
def lapis():
    """Lapisan gelap di balik panel cat supaya sisi dalamnya tidak menampilkan corak."""
    import bpy
    for o in [o for o in common.STATE['ALL_OBJS'] if o.type == 'MESH' and o.data.materials and o.data.materials[0].name == 'Cat' and not o.name.startswith('Kap_Jembatan')]:
        bm = bmesh.new(); bm.from_mesh(o.data)
        for _ in range(4): bmesh.ops.delete(bm, geom=list({f for e in bm.edges if e.is_boundary for f in e.link_faces}), context='FACES')      # lipatan tepi dibuang, kalau ikut digeser menjadi serpihan
        bm.normal_update()
        from mathutils.bvhtree import BVHTree
        kulit_ = BVHTree.FromBMesh(bm); hapus = [v for v in bm.verts if any(e.is_boundary for e in v.link_edges) and abs(v.co.x) > 1e-5]
        for v in bm.verts: v.co -= v.normal*.012
        for v in bm.verts:
            a, n_, i_, d_ = kulit_.ray_cast(v.co, v.normal, .03)
            if a is None or n_.dot(v.normal) < .5: hapus.append(v)
        bmesh.ops.delete(bm, geom=list(set(hapus)), context='VERTS'); bm.normal_update()
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces)); q = new_obj('Dalam_'+o.name, bm, 'Gelap', sharp_angle=None, weighted=False); m = q.modifiers.new('D', 'DECIMATE'); m.ratio = .12; bpy.context.view_layer.objects.active = q; bpy.ops.object.modifier_apply(modifier='D')
        for u in list(q.data.uv_layers): q.data.uv_layers.remove(u)
BAGIAN = dict(lapis=lapis, rumah_roda=rumah_roda, bak=bak)
