"""Nama bagian di piksel tertentu dari sebuah sudut render: blender -b brio.blend --python ukur/apa.py -- <pandang> <lebar>x<tinggi> x,y x,y ..."""
import bpy, sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from parts import studio
from mathutils import Vector
A = sys.argv[sys.argv.index('--')+1:]; loc, tgt, lens = studio.P_[A[0]]; W, H = map(int, A[1].split('x')); loc = Vector(loc); q = (Vector(tgt)-loc).to_track_quat('-Z', 'Y'); dg = bpy.context.evaluated_depsgraph_get()
for a in A[2:]:
    x, y = map(float, a.split(',')); k = 36/lens/max(W, H); d = q@Vector(((x-W/2)*k, -(y-H/2)*k, -1)); d.normalize(); p = loc.copy(); o = []
    for _ in range(4):
        ok, h, n, i, ob, m = bpy.context.scene.ray_cast(dg, p, d)
        if not ok: break
        o.append('%s(%.3f %.3f %.3f)' % (ob.name, h.x, 1.2025-h.y, h.z)); p = h+d*.0006
    print('PIKSEL', a, ' > '.join(o))
