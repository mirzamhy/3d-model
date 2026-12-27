"""Dudukan tersembunyi: tiap bagian punya sambungan nyata ke rangka, seperti pasak dan braket di motor asli.
Titik sambung dicari dari pasangan permukaan terdekat, bukan ditulis tangan."""
import bpy, bmesh, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from . import common
from .common import B, new_obj, add_box
from .alat import putar
SIMPAN = {}
def _mesh(nama):
    """Titik dunia (numpy) dan segitiga; disimpan supaya objek besar hanya dibaca sekali."""
    if nama not in SIMPAN:
        o = bpy.data.objects[nama]; me = o.data; me.calc_loop_triangles(); v = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', v); f = np.empty(len(me.loop_triangles)*3, int); me.loop_triangles.foreach_get('vertices', f)
        M = np.array(o.matrix_world); SIMPAN[nama] = (o, v.reshape(-1, 3)@M[:3, :3].T+M[:3, 3], f.reshape(-1, 3))
    return SIMPAN[nama]
def pasak(a, bs, n=2, r=.0030, mat='Satin_Hitam', dekat=None, R=.05, jauh=.030, pisah=.02, tembus=.0012):
    """n pasak pendek dari objek a ke objek bs di pasangan titik terdekat; `dekat`=(x,s,z) membatasi wilayah a sejauh R."""
    o, V, F = _mesh(a); c = np.array(B(*dekat)) if dekat else None; di = lambda v: np.linalg.norm(v-c, axis=1) < R
    if c is not None: F = F[di(V)[F].all(1)]
    if not len(F): print('PASAK kosong', a); return
    A = V[np.unique(F)]; lo, hi = A.min(0)-jauh, A.max(0)+jauh; X, G, k = [], [], 0
    for b in bs:
        _, v, f = _mesh(b); f = f[((v[f] > lo) & (v[f] < hi)).all(2).any(1)]
        if b == a: f = f[~di(v)[f].any(1)]
        X.append(v); G.append(f+k); k += len(v)
    X, G = np.vstack(X), np.vstack(G)
    if not len(G): print('PASAK jauh', a); return
    T = BVHTree.FromPolygons(X.tolist(), G.tolist()); q = []
    for p in A[::max(1, len(A)//3000)]:
        h = T.find_nearest(Vector(p), jauh)
        if h[3] is not None: q.append((h[3], Vector(p), h[0]))
    q.sort(key=lambda t: t[0]); pilih = []
    for d, p, w in q:
        if all((p-x[1]).length > pisah for x in pilih): pilih.append((d, p, w))
        if len(pilih) == n: break
    if not pilih: print('PASAK jauh', a); return
    L = o.parent.matrix_world.inverted() if o.parent else None; bm = bmesh.new()
    for d, p, w in pilih:
        u = (w-p).normalized() if d > 1e-5 else Vector((0, 0, 1)); p0, l = p-u*tembus, d+2*tembus; u1 = u
        if L: p0, u1 = L@p0, L.to_3x3()@u
        putar(bm, p0, u1, [(0, r), (l, r)], 14)
    new_obj('Pasak_'+a, bm, mat, parent=o.parent, sharp_angle=40); print('PASAK', a, [round(x[0]*1000, 1) for x in pilih])
def spakbor_depan():
    """Dua lengan dari jembatan garpu ke sisi dalam atap spakbor, berujung tapak baut."""
    from .roda import LG
    o, V, F = _mesh('Spakbor_Depan'); T = BVHTree.FromPolygons(V.tolist(), F.tolist()); par = common.STATE['STEER_EMPTY']; L = par.matrix_world.inverted(); bm = bmesh.new()
    for x in (.045, -.045):
        for s in (.085, .045):
            h = T.ray_cast(B(x, s, .500), Vector((0, 0, 1)))
            if h[0] is None: print('PASAK spakbor meleset', x, s); continue
            n = h[1] if h[1].z < 0 else -h[1]; p, w = B(x, LG(.55)-.012, .545), h[0]+n*.0050; u = w-p; N = L.to_3x3()
            putar(bm, L@p, N@u.normalized(), [(0, .0060), (u.length, .0060)], 16); putar(bm, L@(h[0]-n*.0006), N@n, [(0, .0120), (.0045, .0120), (.0080, .0085), (.0085, .0060)], 20)
    new_obj('Dudukan_Spakbor', bm, 'Satin_Hitam', parent=par, sharp_angle=36)
def kisi_roda():
    """Kisi angin dua kolom enam baris di dinding ruang roda: piksel f29 dijatuhkan ke dinding yang sudah dilonggarkan."""
    from .pernik import Kulit, cerm
    K = Kulit('Penutup_Roda'); g, r = bmesh.new(), bmesh.new(); E = lambda a, b, t: np.array(a, float)*(1-t)+np.array(b, float)*t; gs = (((892,783),(885,866)), ((913.5,779),(903,861)), ((917,778),(906.5,860)), ((929,774),(922,853)))
    for i in (0, 2):
        for k in range(6):
            t0, t1 = k/6+.02, k/6+.125; q = [E(*gs[i], t0), E(*gs[i+1], t0), E(*gs[i+1], t1), E(*gs[i], t1)]; c = np.mean(q, 0); q = [c+(E(q[j], q[(j+1) % 4], u)-c) for j in range(4) for u in (0, .34, .67)]
            for sx in (1, -1):
                f = (lambda p: p) if sx > 0 else cerm
                for bm, R in ((g, ((1, .0009), (.5, .0009), (.05, .0009))), (r, ((1.16, -.0004), (1.12, .0016), (1.02, .0020), (.97, .0006)))):
                    V = [[bm.verts.new(f(K.foto(29, c+(p-c)*m, h)[0])) for p in q] for m, h in R]; fs = [bm.faces.new((u[j], u[(j+1) % 12], v[(j+1) % 12], v[j])) for u, v in zip(V, V[1:]) for j in range(12)]
                    if bm is g: fs.append(bm.faces.new(V[-1]))
                    for w in fs: w.normal_update()
                    if sum(w.normal.y*w.calc_area() for w in fs) < 0: bmesh.ops.reverse_faces(bm, faces=fs)
    new_obj('Kisi_Roda', r, 'Plastik', sharp_angle=50); new_obj('Kisi_Roda_Gelap', g, 'Hitam_Lubang', sharp_angle=50)
def bangun():
    import time; t0 = time.time(); SIMPAN.clear(); bpy.context.view_layer.update(); spakbor_depan(); kisi_roda()
    pasak('Baut_Braket', ['Lidah_Pelat', 'Braket_Pelat'], 1, .0030); pasak('Lidah_Pelat', ['Spakbor_Dalam', 'Sisi_Ekor'], 3, .0035)
    print('waktu dudukan', round(time.time()-t0, 1))
