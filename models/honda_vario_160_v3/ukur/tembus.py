"""Bukti sambungan: pulau grip/saklar benar-benar memotong permukaan bagian lain, dan lebar setang. -- file.glb"""
import bpy, sys, numpy as np
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=sys.argv[-1])
def pulau(o):
    M = o.matrix_world; P = [M@v.co for v in o.data.vertices]; u = {}; idx = [u.setdefault(tuple(round(c, 6) for c in p), i) for i, p in enumerate(P)]; ind = list(range(len(P)))
    def akar(i):
        while ind[i] != i: ind[i] = ind[ind[i]]; i = ind[i]
        return i
    fs = [[idx[k] for k in p.vertices] for p in o.data.polygons]
    for f in fs:
        for k in f[1:]: ind[akar(k)] = akar(f[0])
    g = {}
    for f in fs: g.setdefault(akar(f[0]), []).append(f)
    return [(P, x) for x in g.values()]
N = ('Saklar_Rumah', 'Saklar_Tombol', 'Saklar_Klakson', 'Saklar_Celah', 'Saklar_Sein', 'Kabel_Gas', 'Spion_Karet', 'Gagang_Karet', 'Gagang_Bandul', 'Setang_Pipa', 'Tutup_Leher', 'Leher_Setang', 'Kowl_Setang_Bawah', 'Master_Rem', 'Tuas_Rem', 'Spion_L', 'Spion_R')
L = [(o.name, P, f, BVHTree.FromPolygons(P, f)) for o in bpy.data.objects if o.type == 'MESH' and o.name.split('.')[0].startswith(N) for P, f in pulau(o)]; gagal = 0
for i, (n, P, f, T) in enumerate(L):
    if not n.startswith(('Saklar', 'Gagang', 'Setang', 'Kabel_Gas', 'Spion_Karet')): continue
    q = np.mean([P[k] for x in f for k in x], axis=0); s = sorted({m for j, (m, _, _, U) in enumerate(L) if j != i and T.overlap(U)}); gagal += not s; print(n, 'x %.3f z %.3f' % (q[0], q[2]), 'memotong:', ', '.join(s) or 'TIDAK ADA')
X = [abs((o.matrix_world@v.co).x) for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('Gagang_Bandul') for v in o.data.vertices]
R = {n: T for n, _, _, T in L if n.startswith('Gagang_Karet')}
Y = [abs((o.matrix_world@v.co).x) for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('Tuas_Rem') for v in o.data.vertices]; print('lebar tuas rem %.1f mm' % (2000*max(Y)))
print('lebar ujung setang %.1f mm | tidak menempel: %d' % (2000*max(X), gagal)); [print('tuas rem x grip:', len(T.overlap(U))) for n, _, _, T in L if n.startswith('Tuas_Rem') for m, _, _, U in L if m.startswith('Gagang_Karet')]
