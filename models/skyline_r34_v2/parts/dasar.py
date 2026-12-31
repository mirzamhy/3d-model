"""Dasar: kamera foto, medan permukaan (thin plate spline), dan penyelesaian mesh."""
import math, json
from pathlib import Path
import bmesh, bpy, numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from . import common
from .common import HALF_WB
from .alat import _geser, _luas

DATA = Path(__file__).resolve().parent.parent / 'data'
_J = lambda n: json.load(open(DATA / n)) if (DATA / n).exists() else {}
_KAM_RAW = _J('kamera_akhir.json')
KAM = _KAM_RAW.get('kamera', {})
for _v in KAM.values():
    for _k in ('pp', 'pos', 'R'):
        _v[_k] = np.array(_v[_k])
UKUR = {k: np.array(v) for k, v in _KAM_RAW.get('X', {}).items()}
KURVA = {k: np.array(v) for k, v in _J('garis.json').items()}
UKURAN = {k: tuple(v['ukuran']) for k, v in KAM.items()}

def _dalam(q, L):
    r = np.zeros(len(q), bool)
    for p in L:
        a, b = p, np.roll(p, -1, 0)
        for i in range(0, len(q), 4000):
            x, y = q[i:i+4000, 0:1], q[i:i+4000, 1:2]
            with np.errstate(divide='ignore', invalid='ignore'):
                c = ((a[None, :, 1] > y) != (b[None, :, 1] > y)) & (x < (b[None, :, 0]-a[None, :, 0])*(y-a[None, :, 1])/(b[None, :, 1]-a[None, :, 1])+a[None, :, 0])
            r[i:i+4000] ^= c.sum(1) % 2 == 1
    return r

def halusi(P, n):
    q = np.array([tuple(a) for a in common.catmull([tuple(p)+(0,)*(3-len(p)) for p in P], 24)])[:, :len(P[0])]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    t = np.linspace(0, L[-1], n)
    return np.stack([np.interp(t, L, q[:, k]) for k in range(q.shape[1])], 1)

class Medan:
    U = dict(S=(1, 2, 0, 1), T=(0, 1, 2, 1), D=(0, 2, 1, -1), B=(0, 2, 1, 1))
    def __init__(m, sumbu, P, halus=0., tambah=()):
        m.j = sumbu; m.a, m.b, m.c, m.t = m.U[sumbu]; m.tambah = list(tambah); P = np.array(P, float)
        if sumbu != 'S':
            P = np.vstack([P, P[P[:, 0] > 1e-3]*[-1, 1, 1]])
        k = np.round(P/.002).astype(int)[:, [m.a, m.b]]
        _, i = np.unique(k, axis=0, return_index=True); P = P[i]; m.p = P[:, [m.a, m.b]]; n = len(P)
        K = np.zeros((n+3, n+3)); K[:n, :n] = m._u(m.p)+np.eye(n)*halus
        K[:n, n:] = np.c_[np.ones(n), m.p]; K[n:, :n] = K[:n, n:].T
        m.w = np.linalg.solve(K, np.r_[P[:, m.c], 0, 0, 0])
    def _u(m, q):
        r2 = ((q[:, None]-m.p[None])**2).sum(2)
        return .5*r2*np.log(np.maximum(r2, 1e-16))
    def dasar(m, q):
        q = np.atleast_2d(np.array(q, float))
        return np.concatenate([m._u(c)@m.w[:-3] for c in np.array_split(q, len(q)//3000+1)])+m.w[-3]+q@m.w[-2:]
    def f(m, q):
        q = np.atleast_2d(np.array(q, float)); y = m.dasar(q)
        for g in m.tambah: y = g(q, y)
        return y
    def n(m, q):
        q = np.atleast_2d(np.array(q, float)); e = .0012
        fa = (m.f(q+[e, 0])-m.f(q-[e, 0]))/2/e; fb = (m.f(q+[0, e])-m.f(q-[0, e]))/2/e
        N = np.zeros((len(q), 3)); N[:, m.a] = -fa; N[:, m.b] = -fb; N[:, m.c] = 1
        return N/np.linalg.norm(N, axis=1)[:, None]*m.t
    def X(m, q, n=0.):
        q = np.atleast_2d(np.array(q, float)); P = np.zeros((len(q), 3))
        P[:, m.a], P[:, m.b], P[:, m.c] = q[:, 0], q[:, 1], m.f(q)
        return P if np.isscalar(n) and n == 0 else P+m.n(q)*np.reshape(n, (-1, 1))

def jarak_garis(q, P):
    P = np.array(P, float); a, b = P[:-1], P[1:]; ab = b-a; o = []
    for c in np.array_split(np.atleast_2d(q), len(q)//4000+1):
        t = np.clip(((c[:, None]-a)*ab).sum(2)/np.maximum((ab**2).sum(1), 1e-12), 0, 1)
        d = c[:, None]-(a+ab*t[..., None]); L = np.linalg.norm(d, axis=2)
        i = L.argmin(1); k = np.arange(len(c))
        s = np.sign(ab[i, 0]*d[k, i, 1]-ab[i, 1]*d[k, i, 0])
        o.append(np.c_[L[k, i], (i+t[k, i])/len(a), s])
    return np.vstack(o).T

def mulus(t):
    t = np.clip(t, 0, 1); return t*t*(3-2*t)

def rapat(P, h, tutup=True):
    P = np.array(P, float); o = []
    for a, b in (zip(P, np.roll(P, -1, 0)) if tutup else zip(P[:-1], P[1:])):
        k = max(1, int(math.ceil(np.linalg.norm(b-a)/h)))
        o += [tuple(a+(b-a)*i/k) for i in range(k)]
    return o if tutup else o+[tuple(P[-1])]

def tutup_kecil(bm, m=7):
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=m)

def jadi(nama, bm, mat, *, cermin=False, uv=None, uvs=(0, 2), parent=None, lokal=None, sudut=40.):
    if cermin:
        nl = bm.verts.layers.float_vector.get('nf')
        g = bmesh.ops.duplicate(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces))
        fb = [x for x in g['geom'] if isinstance(x, bmesh.types.BMFace)]
        for v in g['geom']:
            if isinstance(v, bmesh.types.BMVert):
                v.co.x *= -1
                if nl:
                    k = v[nl].copy(); k.x *= -1; v[nl] = k
        bmesh.ops.reverse_faces(bm, faces=fb)
    if uv:
        ul = bm.loops.layers.uv.new('UVMap')
        for f in bm.faces:
            for l in f.loops:
                c = (l.vert.co.x, l.vert.co.y, l.vert.co.z)
                l[ul].uv = (c[uvs[0]]*uv, c[uvs[1]]*uv)
    if lokal is not None:
        bm.transform(lokal)
    th = math.radians(sudut)
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0.) <= th
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new(nama); bm.to_mesh(me); bm.free()
    me.materials.append(common.STATE['MATS'][mat])
    at = me.attributes.get('nf')
    if at is not None:
        nv = np.empty(len(me.vertices)*3); at.data.foreach_get('vector', nv); nv = nv.reshape(-1, 3)
        li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
        cn = np.empty(len(me.loops)*3); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3)
        K = nv[li]
        if lokal is not None:
            K = K@np.array(lokal.to_3x3().normalized()).T
        kos = np.linalg.norm(K, axis=1) < .5; K[kos] = cn[kos]
        me.normals_split_custom_set([tuple(v) for v in K])
        me.attributes.remove(me.attributes['nf'])
    ob = bpy.data.objects.new(nama, me); common.STATE['ROOT_COL'].objects.link(ob)
    if parent is not None:
        ob.parent = parent
    common.STATE['ALL_OBJS'].append(ob)
    return ob
