"""Ruang di sekitar poros sokbreker: objek lain yang masuk radius per. -- file.glb x_bawah x_atas"""
import bpy, sys, math
from mathutils import Vector
A = sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0])
B = lambda x, s, z: Vector((x, .6385-s, z)); W = [(n, [o.matrix_world@v.co for v in o.data.vertices]) for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('Sok_') for n in [o.name]]
from mathutils.bvhtree import BVHTree
T = {o.name: BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons]) for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('Sok_')}
for xa, xb in [tuple(map(float, q.split(','))) for q in A[1:]]:
    a, b = B(xa, 1.277+.032, .2618+.062), B(xb, 1.135, .620); L = {}
    for i in range(41):
        f = i/40; p = a.lerp(b, f)
        for n, t in T.items():
            h = t.find_nearest(p, .034)
            if h[0] is not None: L.setdefault(n, []).append((round(h[3]*1000, 1), round(f, 2)))
    print('SOK', xa, xb, {n: (min(v), v[0][1], v[-1][1]) for n, v in L.items()})
for n, P in W:
    if any(k in n for k in ('Filter', 'Wheel_R', 'CVT', 'Spakbor_Dalam')): print('KTK', n, 'x %.3f..%.3f' % (min(p.x for p in P), max(p.x for p in P)), 's %.3f..%.3f' % (.6385-max(p.y for p in P), .6385-min(p.y for p in P)), 'z %.3f..%.3f' % (min(p.z for p in P), max(p.z for p in P)))
