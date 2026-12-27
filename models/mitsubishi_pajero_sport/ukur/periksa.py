"""Uji GLB mobil: ukuran, poros roda, belok roda depan, bukaan pintu/bagasi/setir, simetri, normal, bagian yang menembus bodi.
blender --factory-startup -b --python ukur/periksa.py -- mitsubishi_pajero_sport.glb"""
import bpy, sys, math, time
from collections import Counter
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
t0 = time.time(); fp = sys.argv[sys.argv.index('--')+1]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=fp); bpy.context.view_layer.update()
O = bpy.data.objects; M = [o for o in O if o.type == 'MESH']; C = {}
def anc(o): return [o]+(anc(o.parent) if o.parent else [])
def data(o):
    if o.name not in C: m = o.matrix_world; C[o.name] = ([m@v.co for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])
    return C[o.name]
def pohon(obs, m=None):
    V, F, N = [], [], []
    for o in obs:
        v, f = data(o); k = len(V); V += [m@p for p in v] if m else v; F += [[i+k for i in p] for p in f]; N += [o.name]*len(f)
    return BVHTree.FromPolygons(V, F), N
def tabrak(a, b, k=7): A, NA = a; B, NB = b; return Counter((NA[i], NB[j]) for i, j in A.overlap(B)).most_common(k)
al = [v for o in M for v in data(o)[0]]; r = lambda f: (min(map(f, al)), max(map(f, al))); x, y, z = r(lambda v: v.x), r(lambda v: v.y), r(lambda v: v.z)
print('P %.4f L %.4f T %.4f zmin %.5f | lebar tanpa spion %.4f | mesh %d segitiga %d bahan %d' % (y[1]-y[0], x[1]-x[0], z[1]-z[0], z[0], 2*max(v.x for o in M if not o.name.startswith(('Spion', 'Lampu_Sein_Spion')) for v in data(o)[0]), len(M), sum(len(o.data.polygons) for o in M), len(bpy.data.materials)))
kos = [o for o in O if o.type == 'EMPTY']; print('POROS', ' | '.join('%s (%.3f %.3f %.3f)' % (o.name, *o.matrix_world.translation) for o in kos))
for n in ('FL', 'FR', 'RL', 'RR'):
    e = O['Wheel_'+n]; W = [o for o in M if e in anc(o)]; p = e.matrix_world.translation; ban = max(W, key=lambda o: o.dimensions.z); v = data(ban)[0]; c = sum(v, Vector())/len(v); print('Wheel_'+n, 'jumlah', len(W), 'pusat ban vs poros mm', [round((c-p)[i]*1000, 2) for i in range(3)], 'kaliper ikut roda:', any('Caliper' in o.name for o in W))
    D = pohon([o for o in M if o not in W]); print('   lurus', tabrak(pohon(W), D))
    if n == 'FL':
        W = [o for o in M if O['Kemudi_FL'] in anc(o)]; D = pohon([o for o in M if o not in W])
        for g in (0, -25, 25): print('   belok', g, tabrak(pohon(W, Matrix.Translation(p)@Matrix.Rotation(math.radians(g), 4, 'Z')@Matrix.Translation(-p)), D))
def buka(n, ax, g):
    e = O[n]; S = [o for o in M if e in anc(o)]; D = pohon([o for o in M if o not in S]); p = e.matrix_world.translation; A = e.matrix_world.to_3x3()@Vector(ax) if n == 'Steering_Wheel' else Vector(ax)
    for a in g: print(n, a, tabrak(pohon(S, Matrix.Translation(p)@Matrix.Rotation(math.radians(a), 4, A)@Matrix.Translation(-p)), D, 6))
buka('Steering_Wheel', (0, 0, 1) if '--z' in sys.argv else (0, 0, 1), (0, 90, 200)); buka('Door_FL', (0, 0, 1), (0, -30, -65)); buka('Door_RL', (0, 0, 1), (0, -30, -65)); buka('Tailgate', (1, 0, 0), (0, -30, -80))
print('waktu', round(time.time()-t0, 1))
