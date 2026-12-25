"""Letak tabrakan dua objek dalam x,s,z. -- file.glb A:B [A:B ...]"""
import bpy, sys, numpy as np
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); bpy.context.view_layer.update()
def m(n): o = bpy.data.objects[n]; M = o.matrix_world; return [M@v.co for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons]
for q in a[1:]:
    x, y = q.split(':'); (V, F), (W, G) = m(x), m(y); h = BVHTree.FromPolygons(V, F).overlap(BVHTree.FromPolygons(W, G))
    if not h: print('BEBAS', q); continue
    P = np.array([np.mean([W[k] for k in G[j]], 0) for _, j in h]); P[:, 1] = .6255-P[:, 1]; print('TABRAK', q, len(h), 'min', P.min(0).round(4), 'maks', P.max(0).round(4))
    # berapa titik B yang berada di dalam jari ban (hanya untuk roda)
    if x.startswith('Wheel'):
        c, R = ((0, .2396), .2396) if x[6] == 'F' else ((1.251, .2430), .2430); w = np.array(W); w[:, 1] = .6255-w[:, 1]; r = np.hypot(w[:, 1]-c[0], w[:, 2]-c[1]); k = (r < R+.004) & (np.abs(w[:, 0]) < .065); print('   titik B dalam ban', int(k.sum()), 'jari min %.4f' % (r[k].min() if k.any() else 9), 'x', w[k, 0].min().round(4) if k.any() else '', w[k, 0].max().round(4) if k.any() else '')
