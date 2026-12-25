"""Cari pulau mesh yang tidak menempel (> 2 mm) ke pulau lain. -- file.glb"""
import bpy, sys, time, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from mathutils.kdtree import KDTree
t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=sys.argv[sys.argv.index("--")+1])
for a in sys.argv[sys.argv.index('--')+2:]:      # kontrol: geser objek sengaja, mis. Reflektor_Belakang:0.05
    n, g = a.split(':'); bpy.data.objects[n].matrix_world.translation.y += float(g); bpy.context.view_layer.update()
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
T = BVHTree.FromPolygons(V, F); G = list(range(len(N)))
def g(i):
    while G[i] != i: G[i] = G[G[i]]; i = G[i]
    return i
for a, b in {(K[a], K[b]) for a, b in T.overlap(T) if K[a] < K[b]}: G[g(a)] = g(b)
print('setelah irisan: kelompok', len({g(i) for i in range(len(N))}), round(time.time()-t0, 1))
VA = np.array(V); KV = np.full(len(V), -1)
for i, (n, vs) in enumerate(N): KV[list(vs)] = i
# sisanya: cari jarak <= 2 mm antar kelompok, dari semua titik kelompok kecil ke luar
from collections import defaultdict
lepas = []
for r in sorted({g(i) for i in range(len(N))}, key=lambda r: sum(len(N[i][1]) for i in range(len(N)) if g(i) == r)):
    A = [i for i in range(len(N)) if g(i) == g(r)]; vs = [v for i in A for v in N[i][1]]
    if len(vs) > .5*len(V): continue
    best = (9, '-', None)
    for v in vs[::max(1, len(vs)//4000)]:
        for h in T.find_nearest_range(V[v], .0021):
            if g(K[h[2]]) != g(r) and h[3] < best[0]: best = (h[3], N[K[h[2]]][0], K[h[2]])
        if best[0] <= .002: break
    P = VA[vs]; c = P.mean(0)
    if best[0] <= .002: G[g(r)] = g(best[2]); continue
    s = set(A); mp = {}; fs = [[mp.setdefault(v, len(mp)) for v in f] for f, k in zip(F, K) if k in s]; S_ = BVHTree.FromPolygons([V[v] for v in mp], fs); lo, hi = P.min(0)-.012, P.max(0)+.012; W = np.nonzero(((VA > lo) & (VA < hi)).all(1) & (KV >= 0) & ~np.isin(KV, A))[0]
    for q in W[::max(1, len(W)//4000)]:
        h = S_.find_nearest(V[q], .012)
        if h[3] is not None and h[3] < best[0]: best = (h[3], N[KV[q]][0], KV[q])
        if best[0] <= .002: break
    if best[0] <= .002: G[g(r)] = g(best[2]); continue
    lepas.append((sorted({N[i][0] for i in A})[:6], len(vs), 'x %.3f s %.3f z %.3f' % (c[0], .6255-c[1], c[2]), 'jarak mm', round(best[0]*1000, 1) if best[0] < 9 else '>12', best[1]))
print('PULAU', len(N), 'kelompok lepas', len(lepas))
for q in lepas: print('LEPAS', *q)
print('waktu', round(time.time()-t0, 1))
