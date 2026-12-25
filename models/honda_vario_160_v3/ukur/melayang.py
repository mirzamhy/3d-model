"""Cari pulau mesh yang tidak menempel (> 2 mm) ke pulau lain. -- file.glb"""
import bpy, sys, time, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from mathutils.kdtree import KDTree
t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=sys.argv[-1])
V, F, K, N = [], [], [], []      # pulau dihitung per posisi titik (GLB memecah titik di tepi tajam)
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    M = o.matrix_world; P = [M@v.co for v in o.data.vertices]; u = {}; idx = [u.setdefault((round(p.x, 6), round(p.y, 6), round(p.z, 6)), i) for i, p in enumerate(P)]; ind = list(range(len(P)))
    def akar(i):
        while ind[i] != i: ind[i] = ind[ind[i]]; i = ind[i]
        return i
    fs = [[idx[k] for k in p.vertices] for p in o.data.polygons]
    for f in fs:
        a = akar(f[0])
        for k in f[1:]: ind[akar(k)] = a
    b = len(V); V += P; nm = {}
    for f in fs:
        a = akar(f[0])
        if a not in nm: nm[a] = len(N); N.append([o.name, set()])
        K.append(nm[a]); F.append([k+b for k in f]); N[nm[a]][1].update(k+b for k in f)
T = BVHTree.FromPolygons(V, F); lepas = []
for i, (n, vs) in enumerate(N):
    L = list(vs); L = L[::max(1, len(L)//60)]; ok = False
    for v in L:
        if any(K[h[2]] != i for h in T.find_nearest_range(V[v], .002)): ok = True; break
    if not ok:
        P = np.array([V[v] for v in vs]); c = P.mean(0); lepas.append((n, len(vs), 'x %.3f s %.3f z %.3f' % (c[0], .6385-c[1], c[2])))
print('PULAU', len(N), 'lepas', len(lepas))
for q in lepas: print('LEPAS', *q)
print('waktu', round(time.time()-t0, 1))
