"""Letak tabrakan dua objek dalam x,s,z. -- file.glb A:B [A:B ...]"""
import bpy, sys, math, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); bpy.context.view_layer.update()
SUD = 0      # argumen '@20' memutar semua bagian setang 20 derajat untuk pasangan sesudahnya
def m(n):
    o = bpy.data.objects[n]; M = o.matrix_world; st = next(x for x in bpy.data.objects if x.type == 'EMPTY' and 'steer' in x.name.lower()); q = o
    while q and q is not st: q = q.parent
    if q and SUD: P = st.matrix_world.translation; ax = (st.matrix_world.to_3x3()@Vector((0, 0, 1))).normalized(); M = Matrix.Translation(P)@Matrix.Rotation(math.radians(SUD), 4, ax)@Matrix.Translation(-P)@M
    return [M@v.co for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons]
for q in a[1:]:
    if q[0] == '@': SUD = float(q[1:]); print('sudut', SUD); continue
    x, y = q.split(':'); (V, F), (W, G) = m(x), m(y); h = BVHTree.FromPolygons(V, F).overlap(BVHTree.FromPolygons(W, G))
    if not h: print('BEBAS', q); continue
    P = np.array([np.mean([W[k] for k in G[j]], 0) for _, j in h]); P[:, 1] = .6275-P[:, 1]; print('TABRAK', q, len(h), 'min', P.min(0).round(4), 'maks', P.max(0).round(4))
    # berapa titik B yang berada di dalam jari ban (hanya untuk roda)
    if x.startswith('Wheel'):
        c, R = ((0, .2485), .2485) if x[6] == 'F' else ((1.255, .2519), .2519); w = np.array(W); w[:, 1] = .6275-w[:, 1]; r = np.hypot(w[:, 1]-c[0], w[:, 2]-c[1]); k = (r < R+.004) & (np.abs(w[:, 0]) < .065); print('   titik B dalam ban', int(k.sum()), 'jari min %.4f' % (r[k].min() if k.any() else 9), 'x', w[k, 0].min().round(4) if k.any() else '', w[k, 0].max().round(4) if k.any() else '')
