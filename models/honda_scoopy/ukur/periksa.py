"""Uji GLB: poros roda, setang berputar tanpa menabrak bodi, roda bebas, simetri, bagian melayang.
blender --factory-startup -b --python ukur/periksa.py -- honda_scoopy.glb"""
import bpy, sys, math, re, time
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
t0 = time.time(); fp = sys.argv[sys.argv.index('--')+1]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=fp); bpy.context.view_layer.update()
M = [o for o in bpy.data.objects if o.type == 'MESH']; anc = lambda o: [o]+(anc(o.parent) if o.parent else [])
st = next(o for o in bpy.data.objects if o.type == 'EMPTY' and 'steer' in o.name.lower()); S = [o for o in M if st in anc(o)]; D = [o for o in M if st not in anc(o)]
def data(o, m=None): m = m or o.matrix_world; return [m@v.co for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons]
def pohon(obs, m=None):
    V, F, N = [], [], []
    for o in obs:
        v, f = data(o, (m@o.matrix_world) if m else None); k = len(V); V += v; F += [[i+k for i in p] for p in f]; N += [o.name]*len(f)
    return BVHTree.FromPolygons(V, F), N, V
allv = [v for o in M for v in data(o)[0]]; print('zmin %.4f | P %.3f L %.3f T %.3f' % (min(v.z for v in allv), max(v.y for v in allv)-min(v.y for v in allv), max(v.x for v in allv)-min(v.x for v in allv), max(v.z for v in allv)), '| objek', len(M))
bodi = [v for o in M for v in data(o)[0] if not o.name.startswith(('Spion',))]; print('tinggi tanpa spion %.3f' % max(v.z for v in bodi))
for n in ('Wheel_F', 'Wheel_R'):
    o = bpy.data.objects[n]; v = data(o)[0]; c = sum(v, Vector())/len(v); p = o.matrix_world.translation; r = [((q-p).cross((o.matrix_world.to_3x3()@Vector((1,0,0))).normalized())).length for q in v]
    print(n, 'poros', tuple(round(x, 4) for x in p), 'jari maks %.4f' % max(r), 'selisih pusat mm %.2f' % ((c-p).length*1000))
W = {n: [o for o in M if bpy.data.objects[n] in anc(o)] for n in ('Wheel_F', 'Wheel_R')}
from collections import Counter
def tabrak(a, b, k=6):
    A, NA, _ = a; C, NB, _ = b; c = Counter((NA[i], NB[j]) for i, j in A.overlap(C)); return c.most_common(k)
for n, lain in (('Wheel_F', [o for o in S if o not in W['Wheel_F']]), ('Wheel_R', [o for o in D if o not in W['Wheel_R']])): print(n, 'sentuh bagian diam:', tabrak(pohon(W[n]), pohon(lain)))
diam = pohon(D); ax = (st.matrix_world.to_3x3()@Vector((0, 0, 1))).normalized(); ax = ax if ax.z > 0 else -ax; print('sumbu setang dari tegak %.1f' % math.degrees(ax.angle(Vector((0, 0, 1)))))
P = st.matrix_world.translation
for g in (0, 20, -20, 38, -38): print('setang', g, tabrak(pohon(S, Matrix.Translation(P)@Matrix.Rotation(math.radians(g), 4, ax)@Matrix.Translation(-P)), diam, 8))
# simetri panel
for o in M:
    if re.match(r'(Bodi|Kolom|Jok|Perisai|Muka|Kowl|Sayap|Dalam|Spakbor_D|Lantai|Bibir|Sill|Dek|Karet_Kaki)', o.name):
        v = [x.co for x in o.data.vertices]; b = pohon([o])[0]; e = max((lambda h: 9 if h[3] is None else h[3])(b.find_nearest(Vector((-(o.matrix_world@x).x, (o.matrix_world@x).y, (o.matrix_world@x).z)))) for x in v[::7]); print('simetri %-24s %.2f mm' % (o.name, e*1000), end=' | ')
print()
print('waktu', round(time.time()-t0, 1))
