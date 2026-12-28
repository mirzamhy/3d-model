"""Isi gelap di balik kulit bodi: lantai, bak dalam, rumah roda, sekat."""
from .kecil import *
from .common import WB
def rumah_roda():
    for n, s0, z0, r, x0, xo, a0, a1 in (('Depan', .0, .335, .385, .52, .955, -12, 198), ('Belakang', WB, .345, .385, .50, .925, -14, 192)):
        t = np.radians(np.linspace(a0, a1, 34)); k = lambda u: 1-.055*max(0, math.sin(u))**4 if n == 'Depan' else 1; G = [[(x, s0-r*k(u)*math.cos(u), z0+r*k(u)*math.sin(u)) for u in t] for x in (xo, .78, x0)]; muka_kisi('Rumah_Roda_'+n, G, 'Gelap', .003, True, uv=0); L = [(s0-r*math.cos(u), z0+r*math.sin(u)) for u in t]; pel('Rumah_Roda_Dinding_'+n, sisi_x(x0), L, 'Gelap', -.003, 0, 0, cermin=True, uv=0)
    # saluran keluar udara di belakang roda depan: dinding pintu, jaring, sirip tegak
    G = [[(x, s, z) for s, x in ((.44, .845-d), (.50, .815-d), (.62, .800-d))] for z, d in ((.17, 0), (.35, 0), (.55, 0), (.635, .012))]; muka_kisi('Saluran_Pintu', G, 'Karbon_Doff', .002, True); X = lambda u, v, w=0.: B(.845+u, .452-w-u*.30, .175+v); sarang('Saluran_Sarang', X, [(0, 0), (.125, 0), (.125, .470), (.040, .462), (0, .400)], .013, alas=.012)
def bak():
    """Badan dalam: menutup pandangan tembus dari lubang udara."""
    kotak('Lantai', [((0, 1.10, .072), (1.32, 3.10, .010))], 'Karbon', .002); kotak('Bak_Dalam', [((0, -.40, .26), (.80, .80, .28)), ((.755, 1.10, .40), (.02, 1.30, .52)), ((-.755, 1.10, .40), (.02, 1.30, .52)), ((0, .30, .40), (1.40, .015, .60)), ((0, 1.70, .45), (1.42, .015, .64)), ((.60, 1.95, .40), (.30, .50, .44)), ((-.60, 1.95, .40), (.30, .50, .44))], 'Gelap', .0)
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
