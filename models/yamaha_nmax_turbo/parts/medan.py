"""Lembar di atas medan kedalaman: s = f(|x|, z) dicocokkan ke titik terukur (thin plate spline), kontur dibaca dari foto depan f32."""
import math
import bmesh, bpy, numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from . import common
from .common import HALF_WB, new_obj
from .alat import _geser, _luas, bulat
from .garis import bidang
from .permukaan import _dalam
class Medan:
    """Permukaan muka motor. P = titik (|x|, s, z); dicerminkan otomatis; halus = kelonggaran cocokan (meter)."""
    def __init__(m, P, halus=0.):
        P = np.array(P, float); P[:, 0] = np.abs(P[:, 0]); Q = np.vstack([P, P[P[:, 0] > 1e-4]*[-1, 1, 1]]); k = np.round(Q/.0008).astype(int); _, i = np.unique(k[:, [0, 2]], axis=0, return_index=True); Q = Q[i]
        m.c = Q[:, [0, 2]]; n = len(Q); A = np.zeros((n+3, n+3)); A[:n, :n] = m._u(m.c)+np.eye(n)*halus; A[:n, n:] = np.c_[np.ones(n), m.c]; A[n:, :n] = A[:n, n:].T; m.w = np.linalg.solve(A, np.r_[Q[:, 1], 0, 0, 0])
    def _u(m, q): r2 = ((q[:, None]-m.c[None])**2).sum(2); return .5*r2*np.log(np.maximum(r2, 1e-16))
    def s(m, q): q = np.atleast_2d(np.array(q, float)); return m._u(q)@m.w[:-3]+m.w[-3]+q@m.w[-2:]
    def n(m, q):
        q = np.atleast_2d(np.array(q, float)); e = .0006; fx = (m.s(q+[e, 0])-m.s(q-[e, 0]))/2/e; fz = (m.s(q+[0, e])-m.s(q-[0, e]))/2/e; N = np.c_[fx, -np.ones(len(q)), fz]; return N/np.linalg.norm(N, axis=1)[:, None]
    def X(m, q, n=0.): q = np.atleast_2d(np.array(q, float)); return np.c_[q[:, 0], m.s(q), q[:, 1]]+m.n(q)*np.reshape(n, (-1, 1))
    def f32(m, uv, k=32):
        """Piksel foto depan -> (|x|, z) pada permukaan (sinar dipotongkan berulang)."""
        uv = np.atleast_2d(np.array(uv, float)); s = np.full(len(uv), .05)
        for _ in range(25): p = bidang(k, uv, s=s); s = s*.4+m.s(np.c_[np.abs(p[:, 0]), p[:, 2]])*.6
        return np.c_[np.abs(p[:, 0]), p[:, 2]]
def penuh(H):
    """Setengah kontur (dari garis tengah atas ke garis tengah bawah) -> kontur tertutup simetris."""
    H = [list(p) for p in H]; H[0][0] = H[-1][0] = 0.; return [tuple(p) for p in H]+[(-x, z) for x, z in H[1:-1][::-1]]
def rapat(P, h):
    P = np.array(P, float); o = []
    for a, b in zip(P, np.roll(P, -1, 0)): k = max(1, int(math.ceil(np.linalg.norm(b-a)/h))); o += [tuple(a+(b-a)*i/k) for i in range(k)]
    return o
def lembar(nama, M, luar, lubang=(), mat='Plastik', t0=-.002, t1=0., r=.0008, h=.006, cermin=False, uv=None, sudut=34, parent=None, lokal=None, belakang=True, ke=None):
    """Lembar cor mengikuti medan M: kontur (x,z), tebal t0..t1 menurut normal, tepi muka dibulatkan r. ke = fungsi (x,z)->tambahan tinggi."""
    luar = rapat(luar, h); luar = luar if _luas(luar) > 0 else luar[::-1]; L = [luar]
    for q in lubang: q = rapat(q, h); L.append(q if _luas(q) < 0 else q[::-1])
    bm = bmesh.new(); lv = [(0., t0)]+([(r*(1-math.cos(t)), t1-r*(1-math.sin(t))) for t in np.linspace(0, math.pi/2, 4)] if r > 0 else [(0., t1)]); F = []; T = []
    tb = (lambda q: np.array([ke(*p) for p in np.atleast_2d(q)])) if ke else (lambda q: 0.)
    V = lambda q, n: [bm.verts.new((p[0], HALF_WB-p[1], p[2])) for p in M.X(q, n+tb(q) if n > t0+1e-9 else n)]
    for q in L:
        R = [V(_geser(q, o) if o > 1e-9 else q, n) for o, n in lv]; T.append(R); m = len(q)
        for a, b in zip(R, R[1:]): F += [bm.faces.new((a[i], a[(i+1) % m], b[(i+1) % m], b[i])) for i in range(m)]
    A = np.array(luar); lo, hi = A.min(0), A.max(0); gx, gz = np.meshgrid(np.arange(lo[0]+h*.37, hi[0], h), np.arange(lo[1]+h*.41, hi[1], h), indexing='ij'); g = np.c_[gx.ravel(), gz.ravel()]; g = g[_dalam(g, [np.array(q) for q in L])]
    if len(g):
        E = np.vstack([np.array(q) for q in L]); d = np.concatenate([np.sqrt(((c[:, None]-E)**2).sum(2).min(1)) for c in np.array_split(g, max(1, len(g)//1500))]); g = g[d > r+h*.42]
    for k, (o, n) in ((0, lv[0]), (-1, lv[-1])):
        if k == 0 and not belakang: continue
        S = [_geser(q, o) if o > 1e-9 else q for q in L]; ps = [Vector(p) for q in S for p in q]+[Vector(p) for p in g]; E = []; j = 0
        for q in S: m = len(q); E += [(j+i, j+(i+1) % m) for i in range(m)]; j += m
        vs = [v for R in T for v in R[k]]+(V(g, n) if len(g) else []); vo, _, fo, ov, *_ = delaunay_2d_cdt(ps, E, [], 0, 1e-9); P = np.array([tuple(v) for v in vo]); fo = np.array([f[:3] for f in fo], int); ok = _dalam(P[fo].mean(1), [np.array(q) for q in S])
        for f in fo[ok]:
            try: F.append(bm.faces.new([vs[ov[i][0]] for i in f]))
            except (ValueError, IndexError): pass
    for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if uv:
        ul = bm.loops.layers.uv.new('UVMap')
        for f in bm.faces:
            for l in f.loops: l[ul].uv = (l.vert.co.x*uv, l.vert.co.z*uv)
    if cermin:
        gg = bmesh.ops.duplicate(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces)); fb = [x for x in gg['geom'] if isinstance(x, bmesh.types.BMFace)]
        for v in gg['geom']:
            if isinstance(v, bmesh.types.BMVert): v.co.x *= -1
        bmesh.ops.reverse_faces(bm, faces=fb)
    if lokal is not None: bm.transform(lokal)
    return new_obj(nama, bm, mat, parent=parent, sharp_angle=sudut)
class MedanB(Medan):
    """Medan muka belakang: normal menghadap ke belakang, kontur dibaca dari foto belakang f14."""
    def n(m, q): return -super().n(q)
    def f14(m, uv):
        uv = np.atleast_2d(np.array(uv, float)); s = np.full(len(uv), 1.45)
        for _ in range(40): p = bidang(14, uv, s=s); s = s*.5+m.s(np.c_[np.abs(p[:, 0]), p[:, 2]])*.5
        return np.c_[np.abs(p[:, 0]), p[:, 2]]
