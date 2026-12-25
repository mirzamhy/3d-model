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
    o, V, F = _mesh('Spakbor_Dpn'); T = BVHTree.FromPolygons(V.tolist(), F.tolist()); par = common.STATE['STEER_EMPTY']; L = par.matrix_world.inverted(); bm = bmesh.new()
    for x in (.040, -.040):
        for s in (.078, .040):
            h = T.ray_cast(B(x, s, .500), Vector((0, 0, 1)))
            if h[0] is None: print('PASAK spakbor meleset', x, s); continue
            n = h[1] if h[1].z < 0 else -h[1]; p, w = B(x, LG(.55)-.012, .556), h[0]+n*.0050; u = w-p; N = L.to_3x3()
            putar(bm, L@p, N@u.normalized(), [(0, .0060), (u.length, .0060)], 16); putar(bm, L@(h[0]-n*.0006), N@n, [(0, .0120), (.0045, .0120), (.0080, .0085), (.0085, .0060)], 20)
    new_obj('Dudukan_Spakbor', bm, 'Satin_Hitam', parent=par, sharp_angle=36)
def gantungan():
    """Pipa gantungan mesin: melintang dari engsel pijakan kiri ke kanan, dua pelat turun ke bak engkol."""
    _, V, F = _mesh('Pijakan'); c = {}
    for sx in (1, -1): P = V[V[:, 0]*sx > 0]; c[sx] = Vector(P[P[:, 2] < P[:, 2].min()+.030].mean(0))
    bm = bmesh.new(); u = c[1]-c[-1]; putar(bm, c[-1], u.normalized(), [(0, .0075), (u.length, .0075)], 24); e = Vector((1, 0, 0))
    for x in (-.045, .045):
        p = c[-1]+u*((x-c[-1].x)/u.x); add_box(bm, p+Vector((0, 0, -.022)), (.007, .034, .056), (0, 0, 0), bev=.002); putar(bm, p-e*.006, e, [(0, .0125), (.012, .0125)], 24)
    new_obj('Gantungan_Mesin', bm, 'Satin_Hitam', sharp_angle=40)
def bangun():
    import time; t0 = time.time(); SIMPAN.clear(); bpy.context.view_layer.update(); spakbor_depan()
    pasak('Setang_Lubang', ['Setang_Depan'], 4, .0014, pisah=.010); pasak('Reflektor_Belakang', ['Rumah_Lampu_Pelat', 'Spakbor_Belakang'], 2, .0030); pasak('Saklar_Sein_Alas', ['Saklar_Sein', 'Setang_Belakang'] if 'Setang_Belakang' in bpy.data.objects else ['Saklar_Sein'], 2, .0014, pisah=.008)
    for n in ('Klakson_Lubang_1', 'Klakson_Lubang_2'): pasak(n, ['Alas_Sekat'], 2, .0016)
    pasak('Lampu_Blk_Dasar_Sabit', ['Inti_Gelap_Bodi'], 3); pasak('Lampu_Blk_Sabit', ['Ekor_Atas', 'Lampu_Blk_Dasar_Sabit'], 2, .0012, 'Kaca_Merah'); pasak('Lampu_Blk_Bulat', ['Ekor_Bawah'], 2, .0012, 'Kaca_Merah')
    pasak('Mesin_Hitam', ['Mesin_Cor'], 2, .0050, dekat=(.080, .770, .300), R=.055)
    gantungan()
    pasak('Setang_Rongga', ['Setang_Atas'], 6, .0022, pisah=.03); pasak('Setang_Batang', ['Setang_Rongga', 'Setang_Atas'], 4, .0030, pisah=.02)
    pasak('Standar_Samping', ['Penutup_Bawah'], 2, .0080); pasak('Lampu_Bak', ['Lampu_Kaca'], 6, .0020, 'Dasar_Lampu', pisah=.05); print('waktu dudukan', round(time.time()-t0, 1))
