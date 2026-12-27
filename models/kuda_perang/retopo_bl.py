"""Retopologi segi empat: blender -b --python retopo_bl.py -- <masuk.npz> <keluar.npz> <jumlah muka>"""
import bpy, sys, time, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]
d = np.load(a[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
me = bpy.data.meshes.new("k")
me.from_pydata((d["V"] * 100.0).tolist(), [], d["F"].tolist())
# QuadriFlow menolak tepi di bawah 0,1 mm, jadi mesh diperbesar 100x dulu
me.validate(); me.update()
o = bpy.data.objects.new("k", me)
bpy.context.collection.objects.link(o)
bpy.context.view_layer.objects.active = o
o.select_set(True)
t = time.time()
print(bpy.ops.object.quadriflow_remesh(mode="FACES", target_faces=int(a[2]), use_mesh_symmetry=False, use_preserve_boundary=False, smooth_normals=True, seed=0))
me = o.data
F = [tuple(p.vertices) for p in me.polygons]
print("muka", len(F), "segi empat", sum(len(f) == 4 for f in F), f"{time.time()-t:.0f}s")
V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V)
np.savez(a[1], V=V.reshape(-1, 3) / 100.0, F=np.array([f if len(f) == 4 else (*f, f[2]) for f in F]))
