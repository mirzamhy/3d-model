"""Daftar objek mesh + kotak batas (s, z, x). blender --factory-startup -b --python ukur/nama.py -- file.glb"""
import bpy, sys
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=sys.argv[-1])
for o in sorted(bpy.data.objects, key=lambda o: o.name):
    if o.type != 'MESH': continue
    P = [o.matrix_world@v.co for v in o.data.vertices]; f = lambda k: (min(p[k] for p in P), max(p[k] for p in P)); y = f(1); print('OBJ', o.name, 'x %.3f..%.3f' % f(0), 's %.3f..%.3f' % (.6385-y[1], .6385-y[0]), 'z %.3f..%.3f' % f(2))
