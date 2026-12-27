"""Tempel: kontur dari piksel foto dijatuhkan ke medan permukaan lalu dicetak jadi bagian bertepi bulat."""
import copy
import bmesh, numpy as np
from mathutils import Vector
from .common import new_obj, HALF_WB
from .dasar import r, rapat
from .alat import bulat, lingkar, _geser, _luas, putar
from .bantu import cor
from .bentuk import tembus
def geser(M, n):
    """Medan sejajar sejauh n ke luar (searah sumbu medan)."""
    if not n: return M
    G = copy.copy(M); G.tambah = list(M.tambah)+[lambda q, y: y+n*M.t]; return G
class Tp:
    def __init__(t, M, foto='P1', n=0., m=(-2.75, -.4)): t.M, t.foto, t.n, t.m = M, foto, n, m
    def px(t, uv, n=0., foto=None):
        """Piksel -> (a,b) medan; n = kedalaman bidang tempat garis itu berada."""
        uv = r(uv) if isinstance(uv, str) else np.atleast_2d(np.array(uv, float)); Q = tembus(geser(t.M, t.n+n), uv, foto or t.foto, m=t.m)
        if np.isnan(Q).any(): raise ValueError(f'sinar {foto or t.foto} tidak kena di {uv[np.isnan(Q[:, 0])][:3].tolist()}')
        return [tuple(p) for p in t.M.ke(Q)] if hasattr(t.M, 'R') else [(p[t.M.a], p[t.M.b]) for p in Q]
    def P(t, V): V = np.atleast_2d(np.array(V, float)); return t.M.X(V[:, :2], V[:, 2]+t.n)
    def W(t, V): P = t.P(V); return np.c_[P[:, 0], HALF_WB-P[:, 1], P[:, 2]]
    def dunia(t, bm):
        """bmesh di ruang (a,b,n) -> dunia, sekaligus."""
        vs = list(bm.verts); W = t.W([tuple(v.co) for v in vs])
        for v, w in zip(vs, W): v.co = w
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
def cetak(nama, T, uv, mat, t0=-.01, t1=0., *, rt=.001, sr=0., lubang=(), cermin=True, h=.03, sudut=40, parent=None, foto=None, ab=False, r0=0.):
    """uv = kontur piksel (atau (a,b) kalau ab). sr = pembulatan sudut kontur; h = jarak titik supaya ikut lengkung."""
    f = (lambda q: [tuple(p) for p in q]) if ab else (lambda q: T.px(q, t1, foto)); L = f(uv); L = bulat(L, sr) if np.any(sr) else L; H = [bulat(f(q), sr) if np.any(sr) else f(q) for q in lubang]; bm = bmesh.new()
    cor(bm, lambda a, b, n=0.: Vector((a, b, n)), rapat(L, h), [rapat(q, h) for q in H], t0, t1, r0, rt, kisi=h); T.dunia(bm); return new_obj(nama, bm, mat, mirror=cermin, sharp_angle=sudut, parent=parent)
def pita(P, w, tutup=False):
    """Garis patah terbuka -> kontur selebar w (angka atau per titik)."""
    P = np.array(P, float); n = len(P); w = np.broadcast_to(np.array(w, float), (n,))/2; d = np.diff(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; N = np.c_[-d[:, 1], d[:, 0]]; A = np.vstack([N[:1], N]); B = np.vstack([N, N[-1:]]); m = A+B; m /= np.maximum((m*A).sum(1), .5)[:, None]; return [tuple(p) for p in P+m*w[:, None]]+[tuple(p) for p in (P-m*w[:, None])[::-1]]
def lis(nama, T, uv, w, mat, t0=-.01, t1=0., **k): return cetak(nama, T, pita(T.px(uv, t1, k.pop('foto', None)), w), mat, t0, t1, ab=True, **k)
def benda_putar(nama, a, arah, prof, mat, seg=28, tutup=True, cermin=True, parent=None, sudut=40):
    """prof [(jarak, jari-jari)] dari titik a=(x,s,z) ke arah (x,s,z)."""
    bm = bmesh.new(); putar(bm, Vector((a[0], HALF_WB-a[1], a[2])), Vector((arah[0], -arah[1], arah[2])), prof, seg, tutup); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return new_obj(nama, bm, mat, mirror=cermin, sharp_angle=sudut, parent=parent)
