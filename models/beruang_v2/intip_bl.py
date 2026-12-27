"""Gambar tanah liat cepat untuk memeriksa bentuk: blender -b --python intip_bl.py -- <npz> <keluar.png> [kepala|kaki]"""
import bpy, sys, numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
d = np.load(a[0])
me = bpy.data.meshes.new("b")
me.from_pydata(d["V"].tolist(), [], [tuple(dict.fromkeys(f)) for f in d["F"].tolist()])
me.shade_smooth()
sc.collection.objects.link(bpy.data.objects.new("b", me))
mode = a[2] if len(a) > 2 else "badan"
c, u = {"badan": ((0, -.07, .58), 2.25), "kepala": ((0, -.86, .74), .72), "kaki": ((0, .08, .14), 1.35)}[mode]
arah = [(1, 0, 0), (0, -1, 0), (.75, -1, .25), (.0, 1, .1), (0, -.02, 1), (.8, 1, .3)]
if mode == "kepala":
    arah = [(1, 0, 0), (0, -1, 0), (.75, -1, .25), (.35, -1, -.35), (0, -.3, 1), (1, .4, .3)]
if mode == "kaki":
    arah = [(1, 0, .12), (0, -1, .15), (.6, -1, .5), (.0, 1, .1), (0, -.02, -1), (0, -.02, 1)]
sc.render.engine = "BLENDER_WORKBENCH"
s = sc.display.shading
s.light, s.show_cavity, s.cavity_type = "STUDIO", True, "BOTH"
s.color_type = "SINGLE"; s.single_color = (.62, .52, .44)
sc.render.resolution_x = sc.render.resolution_y = 640
k = bpy.data.cameras.new("k"); k.type = "ORTHO"; k.ortho_scale = u; k.clip_start = .01
o = bpy.data.objects.new("k", k); sc.collection.objects.link(o); sc.camera = o
G = []
for i, v in enumerate(arah):
    v = Vector(v).normalized()
    o.location = Vector(c) + v * 4
    o.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
    f = f"{a[1]}_{i}.png"; sc.render.filepath = f
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f); p = np.empty(640 * 640 * 4, np.float32); im.pixels.foreach_get(p); G.append(p.reshape(640, 640, 4))
x = np.vstack([np.hstack(G[3:]), np.hstack(G[:3])]); x[..., 3] = 1
im = bpy.data.images.new("x", x.shape[1], x.shape[0]); im.pixels.foreach_set(x.ravel()); im.filepath_raw = a[1]; im.file_format = "PNG"; im.save()
import os
for i in range(6): os.remove(f"{a[1]}_{i}.png")
