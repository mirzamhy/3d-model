"""Gabungkan badan, telinga, dan kuku menjadi satu mesh ber-UV: blender -b --python uv_bl.py -- data/kulit.npz data/kulit_uv.npz"""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]
d = np.load(a[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
me = bpy.data.meshes.new("Kulit")
me.from_pydata(d["V"].tolist(), [], [f[:3] if f[2] == f[3] else f for f in d["F"].tolist()])
me.shade_smooth()
o = bpy.data.objects.new("Kulit", me)
bpy.context.collection.objects.link(o)
bpy.context.view_layer.objects.active = o
o.select_set(True)
me.uv_layers.new(name="UVMap")
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.0016, area_weight=.3, correct_aspect=True, scale_to_bounds=False)
bpy.ops.uv.select_all(action="SELECT")
bpy.ops.uv.pack_islands(rotate=True, rotate_method="ANY", scale=True, margin_method="FRACTION", margin=.0016, shape_method="CONCAVE")
bpy.ops.object.mode_set(mode="OBJECT")
me.calc_loop_triangles()
me.calc_tangents(uvmap="UVMap")
n = len(me.loops)
g = lambda c, at, k: (lambda b: (c.foreach_get(at, b), b.reshape(-1, k) if k > 1 else b)[1])(np.empty(len(c) * k, np.float32 if at not in ("loops", "vertex_index", "loop_total", "loop_start") else np.int32))
uv = g(me.uv_layers[0].uv, "vector", 2)
u = np.clip(uv, 0, 1)
tri = g(me.loop_triangles, "loops", 3)
w = u[tri]
luas = np.abs(np.cross(np.c_[w[:, 1] - w[:, 0], np.zeros(len(w))], np.c_[w[:, 2] - w[:, 0], np.zeros(len(w))])[:, 2]).sum() / 2
print("loop", n, "segitiga", len(tri), f"UV terisi {luas:.1%}")
np.savez(a[1], uv=uv, tri=tri, lv=g(me.loops, "vertex_index", 1), lt=g(me.polygons, "loop_total", 1), N=g(me.loops, "normal", 3),
         T=g(me.loops, "tangent", 3), S=g(me.loops, "bitangent_sign", 1), V=d["V"], bagian=d["bagian"])
