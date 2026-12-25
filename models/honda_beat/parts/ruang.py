"""Ruang putar roda depan: dinding dalam didorong ke belakang/atas sampai garpu, spakbor dan ban bebas saat setang dibelokkan."""
import bpy, math, numpy as np
from mathutils import Matrix, Vector
from . import common
C0 = (.040, .330)            # pusat kutub di bidang s-z, di dalam sapuan roda
def _titik(o, M=None):
    me = o.data; v = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', v); M = np.array(M@o.matrix_world if M else o.matrix_world); return v.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]
def _padat(o, V, l=.005):
    """Titik tambahan di dalam segitiga besar; muka datar garpu hanya punya titik di sudut."""
    me = o.data; me.calc_loop_triangles(); f = np.empty(len(me.loop_triangles)*3, int); me.loop_triangles.foreach_get('vertices', f); T = V[f.reshape(-1, 3)]; T = T[(T[:, :, 2] < .70).any(1)]; O = [V]
    if not len(T): return V
    e = np.max([np.linalg.norm(T[:, i]-T[:, i-1], axis=1) for i in range(3)], 0)
    for n in (2, 4, 8, 16, 32):
        k = (e > l*n/2)&(e <= l*n) if n < 32 else e > l*16
        if n == 2: k = (e > l)&(e <= l*2)
        i, j = np.divmod(np.arange((n+1)**2), n+1); q = i+j <= n; i, j = i[q]/n, j[q]/n
        if k.any(): O.append((T[k][:, None, 0]*(1-i-j)[None, :, None]+T[k][:, None, 1]*i[None, :, None]+T[k][:, None, 2]*j[None, :, None]).reshape(-1, 3))
    return np.vstack(O)
def _halus(r, n):
    """Rata-rata bergeser pada petak (x, sudut)."""
    for _ in range(n): q = np.pad(r, 1, mode='edge'); r = (q[1:-1, 1:-1]*2+q[:-2, 1:-1]+q[2:, 1:-1]+q[1:-1, :-2]+q[1:-1, 2:])/6
    return r
def lega(nama='Penutup_Roda', sudut=38, jarak=.007):
    bpy.context.view_layer.update(); st = common.STATE['STEER_EMPTY']; P = st.matrix_world.translation; ax = (st.matrix_world.to_3x3()@Vector((0, 0, 1))).normalized(); A = []
    def anak(o): return any(p is st for p in _induk(o))
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and anak(o)]:
        v = _padat(o, _titik(o)); v = v[(v[:, 2] < .66)]
        if not len(v): continue
        w = v-np.array(P); d = np.linalg.norm(w-np.outer(w@np.array(ax), np.array(ax)), axis=1); v = v[(d > .026) | (v[:, 2] < .52)]
        for g in range(-sudut, sudut+1, 4): R = np.array((Matrix.Translation(P)@Matrix.Rotation(math.radians(g), 4, ax)@Matrix.Translation(-P))); A.append(v@R[:3, :3].T+R[:3, 3])
    A = np.vstack(A); sz = lambda V: (common.HALF_WB-V[:, 1]-C0[0], V[:, 2]-C0[1])
    nx, na = 71, 91; ix = lambda x: np.clip(((np.abs(x))/.175*(nx-1)), 0, nx-1); ia = lambda a: np.clip((a+.9)/2.7*(na-1), 0, na-1)
    s, z = sz(A); a = np.arctan2(z, s); r = np.hypot(s, z); k = (a > -.9) & (a < 1.8) & (np.abs(A[:, 0]) < .175); M = np.zeros((nx, na)); np.maximum.at(M, (np.rint(ix(A[k, 0])).astype(int), np.rint(ia(a[k])).astype(int)), r[k])
    q = np.pad(M, 1); M = np.max([q[1+i:nx+1+i, 1+j:na+1+j] for i in (-1, 0, 1) for j in (-1, 0, 1)], 0)      # tutup lubang petak
    o = bpy.data.objects[nama]; V = _titik(o); s, z = sz(V); a = np.arctan2(z, s); r = np.hypot(s, z); I, J = np.rint(ix(V[:, 0])).astype(int), np.rint(ia(a)).astype(int); need = np.where(M[I, J] > 0, M[I, J]+jarak-r, 0)
    D = np.zeros((nx, na)); np.maximum.at(D, (I, J), np.maximum(need, 0)); q = D.copy()
    for _ in range(30): D = np.maximum(_halus(D, 1), q)
    D = _halus(D, 2); g = D[I, J]; g = np.maximum(g, need); u = np.stack([0*s, -np.cos(a), np.sin(a)], 1); W = V+u*np.maximum(g, 0)[:, None]; Mi = np.array(o.matrix_world.inverted()); W = W@Mi[:3, :3].T+Mi[:3, 3]
    o.data.vertices.foreach_set('co', W.ravel()); o.data.update(); n = need > 0; print('RUANG geser maks %.1f mm, titik %d/%d, batas x %.3f..%.3f s %.3f..%.3f z %.3f..%.3f' % ((g.max()*1000, n.sum(), len(n))+tuple(f(c[n]) for c in (np.abs(V[:, 0]), s+C0[0], z+C0[1]) for f in (np.min, np.max))) if n.any() else 'RUANG bebas')
def _induk(o):
    while o.parent: o = o.parent; yield o
