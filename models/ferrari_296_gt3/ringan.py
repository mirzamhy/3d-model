"""Versi balap: dari .blend hasil bangun -> segitiga jauh lebih sedikit, digabung per bahan, tekstur dikecilkan.
blender --factory-startup -b --python ringan.py -- <kerja.blend> <keluar.glb>"""
import sys, bpy, bmesh, math, re
A = sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=A[0]); KOL = bpy.data.collections['FERRARI_296_GT3']
BUANG = re.compile(r'Baut|_Alur|Kampas|Pandu|Tombol|Panah|Kawat|Splitter_Batang|Wiper_Poros|Antena$|Pentil|Kancing_.*_Tombol|Konektor_Kawat|Kisi_Kaca_Alas|Tutup_Derek|Palka|Sabuk|Setir_Layar|Kunci_.*_(Jepit|Panah)|Rangka_Pintu|Lampu_.*_Cermin')
for o in list(KOL.objects):
    if o.type == 'MESH' and BUANG.search(o.name): bpy.data.objects.remove(o)
def tri(me): me.calc_loop_triangles(); return len(me.loop_triangles)
def rasio(n):
    if n.startswith(('Kap_', 'Spatbor', 'Bumper', 'Pintu', 'Bodi', 'Ekor')) and not n.startswith('Ekor_Bawah') and 'Emblem' not in n: return 1
    if n in ('Splitter', 'Rok_Samping', 'Jendela_Segitiga') or n.startswith(('Spanduk', 'Lampu_Lensa', 'Papan_Roda')): return 1
    if n.startswith(('Sirip_Spatbor', 'Panel_Belakang', 'Dek_Mesin', 'Sirip_Bumper', 'Sayap_Tiang')): return .6
    if n in ('Bingkai_Kaca',): return .6
    if n in ('Spion', 'Spion_Kaca'): return 1
    if n.startswith(('Kaca_Samping', 'Spion_Tangkai', 'Spion_Kaki')): return .4
    if n.startswith('Kaca'): return .10
    if n.startswith(('Knalpot', 'Rok_Tepi', 'Difuser_Tepi')) and n != 'Knalpot_Dalam': return .6
    if n.startswith('Dalam'): return .8
    if '_Ban' in n: return .42
    if '_Jari' in n: return .28
    if n.startswith(('Roda', 'Rem')): return .30
    if n.startswith(('T_', 'Nomor', 'Tulisan', 'Emblem', 'Spanduk', 'Layar', 'Sayap', 'Splitter')): return .45
    return .24
done = {}
for o in [o for o in KOL.objects if o.type == 'MESH']:
    if o.data.name in done: continue
    n0 = tri(o.data); done[o.data.name] = 1; print("BODI", o.name, n0) if rasio(o.name) == 1 else None
    if n0 < 60 or rasio(o.name) == 1: continue
    if o.data.users > 1: 
        lain = [q for q in KOL.objects if q.type == 'MESH' and q is not o and q.data == o.data]
        for q in lain: q.data = bpy.data.meshes[0]
    else: lain = []
    bpy.context.view_layer.objects.active = o; cat = o.data.materials[0].name == 'Cat' and not o.name.startswith('Dalam')
    if cat: src = bpy.data.objects.new('src', o.data.copy()); bpy.context.scene.collection.objects.link(src)
    m = o.modifiers.new('D', 'DECIMATE'); m.ratio = max(rasio(o.name), 24/n0); m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='D')
    if cat: m = o.modifiers.new('N', 'DATA_TRANSFER'); m.object = src; m.use_loop_data = True; m.data_types_loops = {'CUSTOM_NORMAL'}; m.loop_mapping = 'POLYINTERP_NEAREST'; bpy.ops.object.modifier_apply(modifier='N'); bpy.data.objects.remove(src)
    else: m = o.modifiers.new('W', 'WEIGHTED_NORMAL'); m.keep_sharp = True; m.weight = 75; bpy.ops.object.modifier_apply(modifier='W')
    for q in lain: q.data = o.data
    done[o.data.name] = 1
# lapisan dalam: dorong 22 mm lagi ke dalam, lalu buang bidang yang masih menembus kulit luar yang kini lebih kasar
from mathutils.bvhtree import BVHTree
for o in [o for o in KOL.objects if o.type == 'MESH' and o.name.startswith('Dalam_')]:
    k = bpy.data.objects[o.name[6:]]; b0 = bmesh.new(); b0.from_mesh(k.data); b0.transform(k.matrix_world); K_ = BVHTree.FromBMesh(b0); bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
    for v in bm.verts: v.co += v.normal*.022
    def tembus():
        bm.normal_update(); return [f for f in bm.faces if any(K_.ray_cast(p_, -f.normal, .14)[0] is None for p_ in [f.calc_center_median()]+[v.co for v in f.verts]+[(e.verts[0].co+e.verts[1].co)/2 for e in f.edges])]
    for _ in range(4):                                                   # titik bidang yang menembus digeser ke pusat panel dan ke dalam
        jl = tembus(); V = {v for f in jl for v in f.verts}; d = {v: v.normal*.012+(sum((e.other_vert(v).co for e in v.link_edges), v.co*0)/max(1, len(v.link_edges))-v.co)*.15 for v in V}
        for v in V: v.co += d[v]
    jl = tembus()
    print('LAPIS', o.name, len(bm.faces), 'buang', len(jl)); bmesh.ops.delete(bm, geom=jl, context='FACES'); bm.to_mesh(o.data); bm.free(); b0.free()
# gabung per induk dan bahan
G = {}
for o in KOL.objects:
    if o.type != 'MESH': continue
    G.setdefault((o.parent.name if o.parent else '', ), []).append(o)
for (p,), L in G.items():
    if p[-1:] == 'R' and p[:-1]+'L' in bpy.data.objects: continue
    bpy.ops.object.select_all(action='DESELECT')
    for o in L:
        if o.data.users > 1: o.data = o.data.copy()
        u = o.data.uv_layers
        if not len(u): u.new(name='UVMap')
        for k in list(u)[1:]: u.remove(k)
        u[0].name = 'UVMap'; o.select_set(True)
    bpy.context.view_layer.objects.active = L[0]; bpy.ops.object.join(); q = bpy.context.view_layer.objects.active; q.name = q.data.name = (p+'_Mesh') if p else 'Bodi'
for p in ('Wheel_F', 'Wheel_R', 'Brake_F', 'Brake_R'):
    a = bpy.data.objects[p+'L_Mesh']; [bpy.data.objects.remove(o) for o in list(bpy.data.objects[p+'R'].children)]; b = bpy.data.objects.new(p+'R_Mesh', a.data); b.parent = bpy.data.objects[p+'R']; KOL.objects.link(b)
    if p[0] == 'B':                                                    # rangka kiri memuat putaran 180 derajat pada X; kanan tidak
        import mathutils; b.matrix_basis = mathutils.Matrix.Rotation(math.pi, 4, 'X')@a.matrix_basis
    else: b.matrix_basis = a.matrix_basis
for i in bpy.data.images:
    if i.size[0] > 1024 or i.name.startswith('corak'): i.scale(2048, 2048*i.size[1]//i.size[0]) if i.name.startswith('corak') else i.scale(1024, 1024*i.size[1]//i.size[0]); i.pack()
    elif i.size[0] > 256 and i.name.startswith(('sarang', 'karbon', 'layar')): i.scale(256, 256*i.size[1]//i.size[0]); i.pack()
T = sum(tri(o.data) for o in KOL.objects if o.type == 'MESH'); print('RINGAN segitiga', T, 'mesh', sum(o.type == 'MESH' for o in KOL.objects), 'primitif', sum(len({p.material_index for p in o.data.polygons}) for o in KOL.objects if o.type == 'MESH'))
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in KOL.objects]; bpy.ops.export_scene.gltf(filepath=A[1], export_format='GLB', use_selection=True, export_yup=True); import os; print('RINGAN MB', round(os.path.getsize(A[1])/1e6, 2))
