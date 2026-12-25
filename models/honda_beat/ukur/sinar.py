"""Tembak sinar dari belakang (arah maju) pada kisi x,z; cetak objek yang kena berurutan. sinar.py -- file.glb x,z x,z ..."""
import bpy, sys
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); dg = bpy.context.evaluated_depsgraph_get()
for t in a[1:]:
    x, z = map(float, t.split(',')); s = .47; o = []
    for _ in range(5):
        k, p, n, i, ob, m = bpy.context.scene.ray_cast(dg, Vector((x, .6385-s, z)), Vector((0, 1, 0)))
        if not k: break
        s = .6385-p.y; o.append(f'{ob.name}@{s:.3f}'); s -= .0005
    print('SINAR', t, o)
