"""Untuk tiap pulau LEPAS: jarak ke mesh lain terdekat dan arahnya. celah_lepas.py -- file.glb"""
import bpy, sys, bmesh, numpy as np
from mathutils import Vector, kdtree
from mathutils.bvhtree import BVHTree
f = sys.argv[sys.argv.index('--')+1]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f)
T = ['CVT_Rumah','Dek_Rusuk','Footstep_Belakang','Kabel_Klem','Mesin_Cor','Mesin_Gelap','Pelat_Muka','Radiator_Baut','Selang_Rem_Ujung','Spakbor_Belakang','Spakbor_Dalam','Standar_Samping','Bak_Rusuk']
V = []; F = []; W = []; n = 0; me = [o for o in bpy.data.objects if o.type == 'MESH']
for k, o in enumerate(me):
    M = o.matrix_world; vs = [M@v.co for v in o.data.vertices]; V += vs; F += [[i+n for i in p.vertices] for p in o.data.polygons]; W += [k]*len(o.data.polygons); n += len(vs)
bv = BVHTree.FromPolygons(V, F); off = np.cumsum([0]+[len(o.data.vertices) for o in me])
par = list(range(n))
def cari(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
kd = {}
for i, v in enumerate(V):
    pass
pakai = {k for k, o in enumerate(me) if any(o.name.startswith(t) for t in T)}
for p, w in zip(F, W):
    if w in pakai:
        for a in p[1:]: par[cari(a)] = cari(p[0])
for k in pakai:
    d = {}
    for i in range(off[k], off[k+1]):
        q = tuple(round(c, 5) for c in V[i])
        if q in d: par[cari(i)] = cari(d[q])
        else: d[q] = i
    G = {}
    for i in range(off[k], off[k+1]): G.setdefault(cari(i), []).append(i)
    for g in G.values():
        if len(G) > 1 and len(g) > 4000: continue
        akar = cari(g[0]); best = (9, None, None)
        for i in g[::max(1, len(g)//160)]:
            for co, no, ix, dist in bv.find_nearest_range(V[i], .03):
                if dist < best[0] and cari(F[ix][0]) != akar: best = (dist, me[W[ix]].name, co-V[i])
        if best[0] > .0012: c = sum((V[i] for i in g), Vector())/len(g); print('CELAH', me[k].name, len(g), f'x {c.x:.3f} s {.6385-c.y:.3f} z {c.z:.3f}', f'{best[0]*1000:.1f} mm', best[1], best[2] and tuple(round(a*1000, 1) for a in best[2]))
