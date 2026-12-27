"""Alat bantu bersama: baca garis langsung dari jendela foto, dan pelat cor bertepi bulat."""
import math
import bmesh, numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from . import common
from .common import B, new_obj
from .alat import _geser, _luas, bulat, lingkar
def sisi(x0, sx, lokal=None):
    """Bidang samping: u = s, v = z, n = keluar dari badan motor."""
    if lokal is None: return lambda s, z, n=0.: B(sx*(x0+n), s, z)
    return lambda s, z, n=0.: lokal@B(sx*(x0+n), s, z)
def _tutup(bm, S, V, kisi=0., buat=None):
    """Tutup bidang berlubang dengan Delaunay terbatas (tahan banyak lubang)."""
    from mathutils.geometry import delaunay_2d_cdt
    from .dasar import _dalam
    A = [Vector(p) for q in S for p in q]; E = []; o = 0; F = []
    for q in S: m = len(q); E += [(o+i, o+(i+1) % m) for i in range(m)]; o += m
    if kisi:                                                                                       # titik dalam supaya tutup ikut lengkung bidang
        Q = np.array([tuple(a) for a in A]); lo, hi = Q.min(0), Q.max(0); g = np.meshgrid(np.arange(lo[0]+kisi/2, hi[0], kisi), np.arange(lo[1]+kisi/2, hi[1], kisi), indexing='ij'); g = np.c_[g[0].ravel(), g[1].ravel()]; g = g[_dalam(g, [np.array(q, float) for q in S])] if len(g) else g
        if len(g): g = g[(((g[:, None]-Q)**2).sum(2).min(1)) > (kisi*.45)**2]
        for q in g: A.append(Vector(q)); V = V+[buat(*q)]
    vo, _, fo, ov, *_ = delaunay_2d_cdt(A, E, [], 0, 1e-9); P = np.array([tuple(v) for v in vo]); fo = np.array([f[:3] for f in fo], int); ok = _dalam(P[fo].mean(1), [np.array(q, float) for q in S])
    Q = np.array([tuple(a) for a in A]); ke = [ov[i][0] if ov[i] else int(((Q-P[i])**2).sum(1).argmin()) for i in range(len(P))]          # titik silang baru di sudut tajam -> titik tepi terdekat
    for f in fo[ok]:
        try: F.append(bm.faces.new([V[ke[i]] for i in f]))
        except ValueError: pass
    return F
def cor(bm, X, luar, lubang=(), t0=0., t1=.004, r0=.001, r1=.001, n=4, kisi=0.):
    """Pelat cor: tepi bawah/atas dibulatkan jari-jari r0/r1 (0 = tajam). Dinding lubang ikut dibuat."""
    luar = luar if _luas(luar) > 0 else luar[::-1]; L = [luar]+[h if _luas(h) < 0 else h[::-1] for h in lubang]; lv = []
    if r0 > 0: lv += [(r0*(1-math.sin(t)), t0+r0*(1-math.cos(t))) for t in np.linspace(0, math.pi/2, n)]
    else: lv += [(0, t0)]
    if r1 > 0: lv += [(r1*(1-math.cos(t)), t1-r1*(1-math.sin(t))) for t in np.linspace(0, math.pi/2, n)]
    else: lv += [(0, t1)]
    F = []; tep = []
    for p in L:
        R = [[bm.verts.new(X(a, b, h)) for a, b in (_geser(p, o) if o > 1e-9 else p)] for o, h in lv]; m = len(p); tep.append(R)
        for a, b in zip(R, R[1:]): F += [bm.faces.new((a[i], a[(i+1) % m], b[(i+1) % m], b[i])) for i in range(m)]
    for k, o in ((0, lv[0][0]), (-1, lv[-1][0])):
        S = [_geser(p, o) if o > 1e-9 else p for p in L]; V = [v for R in tep for v in R[k]]
        F += _tutup(bm, S, V, kisi, lambda a, b, h=lv[k][1]: bm.verts.new(X(a, b, h)))
    bmesh.ops.recalc_face_normals(bm, faces=F); return F
def cekung(bm, X, P, naik, r=None, m=8):
    """Bantal cembung di atas kontur P: tinggi = lengkung seperempat lingkaran dari jarak ke tepi (tidak bisa menyilang)."""
    from .dasar import _dalam
    from mathutils.geometry import delaunay_2d_cdt
    r = r or naik; P = P if _luas(P) > 0 else P[::-1]; A = np.array(P, float); e = np.roll(A, -1, 0)-A; L = np.linalg.norm(e, axis=1); h = max(r/7, .0011); T = []
    for a, d, l in zip(A, e, L): k = max(1, int(math.ceil(l/(h*2.2)))); T += [a+d*i/k for i in range(k)]
    A = np.array(T); B_ = np.roll(A, -1, 0); d = B_-A; dd = np.maximum((d*d).sum(1), 1e-14)
    def jarak(q):
        o = []
        for c in np.array_split(q, max(1, len(q)//1500)): t_ = np.clip(((c[:, None]-A)*d).sum(2)/dd, 0, 1); o.append(np.sqrt((((c[:, None]-A-t_[..., None]*d))**2).sum(2).min(1)))
        return np.concatenate(o)
    lo, hi = A.min(0), A.max(0); g = np.meshgrid(np.arange(lo[0], hi[0], h), np.arange(lo[1], hi[1], h), indexing='ij'); q = np.stack([g[0].ravel(), g[1].ravel()], 1); q[:, 1] += np.tile(np.array([0, .5])[np.arange(g[0].shape[0]) % 2][:, None]*h, (1, g[0].shape[1])).ravel(); q = q[_dalam(q, [A])]; D = jarak(q)
    ok = (D > h*.45) & ((D < r*1.25) | ((np.round((q[:, 0]-lo[0])/h).astype(int) % 3 == 0) & (np.round((q[:, 1]-lo[1])/h).astype(int) % 3 == 0))); q, D = q[ok], D[ok]
    # deret titik rapat dekat tepi supaya bahu mulus
    n_ = np.stack([-d[:, 1], d[:, 0]], 1)/np.sqrt(dd)[:, None]; n_ = n_+np.roll(n_, 1, 0); n_ /= np.maximum(np.linalg.norm(n_, axis=1), 1e-9)[:, None]; dk = A+n_*h*.22; Dk = jarak(dk); o2 = _dalam(dk, [A]) & (Dk > h*.15); V = np.vstack([A, dk[o2], q]); H = np.r_[np.zeros(len(A)), Dk[o2], D]; n = len(A)
    vo, _, fo, ov, *_ = delaunay_2d_cdt([Vector(v) for v in V], [(i, (i+1) % n) for i in range(n)], [], 0, 1e-9); VP = np.array([tuple(v) for v in vo]); fo = np.array([f[:3] for f in fo], int); fo = fo[_dalam(VP[fo].mean(1), [A])]; Hh = np.array([H[o[0]] if o else 0. for o in ov]); tz = naik*np.sqrt(np.clip(1-(1-np.clip(Hh/r, 0, 1))**2, 0, 1)); bv = [bm.verts.new(X(a, b, z)) for (a, b), z in zip(VP, tz)]; F = []
    for f in fo:
        try: F.append(bm.faces.new([bv[i] for i in f]))
        except ValueError: pass
    bm.normal_update(); u = X(0, 0, 1)-X(0, 0, 0); s = sum(f.normal.dot(u) for f in F)
    if s < 0: bmesh.ops.reverse_faces(bm, faces=F)
    lepas = [v for v in bv if not v.link_faces]
    for v in lepas: bm.verts.remove(v)
def teks3d(nama, s, X, lebar, mat, tebal=.0008, font='C:/Windows/Fonts/rockb.ttf'):
    """Huruf timbul: X(a, b, n) bidang, a ke kanan pembaca; lebar total meter."""
    import bpy
    c = bpy.data.curves.new(nama, 'FONT'); c.body = s; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = .02; c.bevel_depth = .008; c.bevel_resolution = 1; c.resolution_u = 4
    try: c.font = bpy.data.fonts.load(font, check_existing=True)
    except RuntimeError: pass
    o = bpy.data.objects.new(nama+'_tmp', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); bpy.data.curves.remove(c)
    bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me); xs = [v.co.x for v in bm.verts]; k = lebar/(max(xs)-min(xs)); zs = [v.co.z for v in bm.verts]; z0, z1 = min(zs), max(zs)
    for v in bm.verts: v.co = X(v.co.x*k, v.co.y*k, (v.co.z-z0)/(z1-z0)*tebal*1.6-tebal*.6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return new_obj(nama, bm, mat, sharp_angle=40)
def papan(nama, X, a, b, mat):
    """Kartu bertekstur berukuran a x b di bidang X."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); V = [bm.verts.new(X(x*a/2, y*b/2, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; f = bm.faces.new(V)
    for l, q in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = q
    f.normal_update()
    if f.normal.dot(X(0, 0, 1)-X(0, 0, 0)) < 0: f.normal_flip()
    return new_obj(nama, bm, mat, sharp_angle=60)
