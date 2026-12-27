"""Pasang UV dari uv_pulau.py dan hitung tangen: blender -b --python uv_bl.py -- data/kulit.npz data/kulit_uv.npz data/uv.npy"""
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
me.uv_layers[0].uv.foreach_set("vector", np.load(a[2]).astype(np.float32).ravel())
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
