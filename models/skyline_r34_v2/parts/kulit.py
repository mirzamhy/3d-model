"""Kulit bodi Class-A: medan spline kubik tensor (Halus) + panel terlipat rapi (kulit)."""
import math
import bmesh, bpy, numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from . import common
from .common import HALF_WB
from .dasar import Medan, _dalam, jadi, jarak_garis, tutup_kecil

def bingkai(n, atas=(0, 0, 1)):
    n = np.array(n, float); n /= np.linalg.norm(n)
    b = np.array(atas, float); b -= n*(b@n); b /= np.linalg.norm(b)
    return np.array([np.cross(b, n), b, n])

class Miring(Medan):
    def __init__(m, n, P, halus=0., atas=(0, 0, 1), tambah=(), bobot=None):
        m.R = bingkai(n, atas); m.a, m.b, m.c, m.t, m.j = 0, 1, 2, 1, 'M'; m.tambah = list(tambah)
        Q = np.array(P, float)@m.R.T
        w = np.full(len(Q), halus) if bobot is None else np.asarray(bobot, float)
        k = np.round(Q[:, :2]/.0015).astype(int); _, i = np.unique(k, axis=0, return_index=True)
        Q, w = Q[i], w[i]; m.p = Q[:, :2]; n_ = len(Q)
        K = np.zeros((n_+3, n_+3)); K[:n_, :n_] = m._u(m.p)+np.diag(w)
        K[:n_, n:] = np.c_[np.ones(n_), m.p]; K[n:, :n_] = K[:n_, n:].T
        m.w = np.linalg.lstsq(K, np.r_[Q[:, 2], 0, 0, 0], rcond=1e-13)[0]
    def ke(m, P):
        return (np.atleast_2d(np.array(P, float))@m.R.T)[:, :2]
    def n(m, q):
        return Medan.n(m, q)@m.R
    def X(m, q, n=0.):
        q = np.atleast_2d(np.array(q, float))
        P = np.c_[q, m.f(q)]@m.R
        return P if np.isscalar(n) and n == 0 else P + m.n(q)*np.reshape(n, (-1, 1))

class Halus(Miring):
    """Permukaan spline kubik tensor yang diperhalus terhadap perubahan kelengkungan (pantulan mengalir tanpa riak)."""
    def __init__(m, n, P, halus=4e-4, atas=(0, 0, 1), genap=False, h=.075, lam=1., tambah=(), tahan=.0015):
        m.R = bingkai(n, atas); m.a, m.b, m.c, m.t, m.j = 0, 1, 2, 1, 'M'; m.tambah = list(tambah)
        P = np.array(P, float); w = 4e-4/np.broadcast_to(np.asarray(halus, float), (len(P),))
        if genap:
            P = np.vstack([P, P*[-1, 1, 1]]); w = np.r_[w, w]
        Q = P@m.R.T; lo, hi = Q[:, :2].min(0)-.10, Q[:, :2].max(0)+.10
        if genap:
            hi[0] = max(hi[0], -lo[0]); lo[0] = -hi[0]
        k = np.maximum(np.ceil((hi-lo)/h).astype(int), 4)
        m.h = (hi-lo)/k; m.o = lo; m.k = k+3
        A = m._basis(Q[:, :2]); na, nb = m.k
        D = lambda q, d: np.diff(np.eye(q), d, axis=0); I = np.eye; ra, rb = m.h/.05
        G = lambda q, d: D(q, d).T@D(q, d) if d else np.eye(q)
        R_ = (np.kron(G(na, 3), I(nb))/ra**6 + np.kron(I(na), G(nb, 3))/rb**6
              + 2.9*np.kron(G(na, 2), G(nb, 1))/ra**4/rb**2
              + 2.9*np.kron(G(na, 1), G(nb, 2))/ra**2/rb**4)*lam*.02 + 1e-9*np.eye(na*nb)
        v = w.copy()
        for th in (10, 5, 2.5, 1, 1):
            c = np.linalg.solve(A.T@(A*v[:, None])+R_, A.T@(Q[:, 2]*v))
            e = np.abs(A@c - Q[:, 2])
            v = w * np.minimum(1, tahan*th/np.maximum(e, 1e-6))
        m.C = c.reshape(na, nb)
    def _ik(m, q):
        u = (np.atleast_2d(np.asarray(q, float))-m.o)/m.h
        u = np.clip(u, 0, np.array(m.k)-3.0001)
        i = np.floor(u).astype(int); t = u-i
        W = lambda t: np.stack([(1-t)**3/6, (3*t**3-6*t*t+4)/6, (-3*t**3+3*t*t+3*t+1)/6, t**3/6], 1)
        return i, W(t[:, 0]), W(t[:, 1])
    def _basis(m, q):
        i, a, b = m._ik(q); A = np.zeros((len(a), m.k[0]*m.k[1])); r = np.arange(len(a))
        for k in range(4):
            for l in range(4):
                A[r, (i[:, 0]+k)*m.k[1]+i[:, 1]+l] += a[:, k]*b[:, l]
        return A
    def dasar(m, q):
        i, a, b = m._ik(q); y = 0.
        for k in range(4):
            for l in range(4):
                y = y + a[:, k]*b[:, l]*m.C[i[:, 0]+k, i[:, 1]+l]
        return y

def bagi(P, h):
    P = np.atleast_2d(np.array(P, float))
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(1, int(round(L[-1]/h))); t = np.linspace(0, L[-1], n+1)
    return np.stack([np.interp(t, L, P[:, k]) for k in range(3)], 1)

def jatuh(M, L):
    L = np.atleast_2d(L); return M.X(M.ke(L))

def gab(*A):
    return np.vstack([np.atleast_2d(a) for a, _ in A]), np.concatenate([np.full(len(np.atleast_2d(a)), h) for a, h in A])

def jarak3(q, P):
    a, b = P[:-1], P[1:]; ab = b-a
    t = np.clip(((q[:, None]-a)*ab).sum(2)/np.maximum((ab**2).sum(1), 1e-14), 0, 1)
    return np.linalg.norm(q[:, None]-(a+ab*t[..., None]), axis=2).min(1)

def kulit(nama, F, mat, *, h=.014, r=.0022, celah=.0018, sisip=.012, cermin=True, bebas=(), uv=None, tepi=True):
    bm = bmesh.new(); nl = bm.verts.layers.float_vector.new('nf'); pl = bm.faces.layers.int.new('pan'); key = {}
    def titik(p, n):
        k = tuple(np.round(p/4e-4).astype(int))
        for d in ((0,0,0),(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
            v = key.get((k[0]+d[0], k[1]+d[1], k[2]+d[2]))
            if v is not None:
                v[nl] = v[nl]+Vector(n); return v
        v = bm.verts.new((p[0], p[1], p[2])); v[nl] = Vector(n); key[k] = v; return v
    for i_f, f in enumerate(F):
        L3 = [np.vstack([bagi(c, h*.7)[:-1] for c in f['k']])] + [np.vstack([bagi(c, min(h*.7, .016))[:-1] for c in g]) for g in f.get('lubang', ())]
        M = f.get('M') or Miring(f['n'], np.vstack(L3+[np.atleast_2d(f['isi'])] if 'isi' in f else L3), halus=f.get('halus', 1e-7))
        S = [M.ke(p) for p in L3]
        A = S[0]; lo, hi = A.min(0), A.max(0)
        gx, gz = np.meshgrid(np.arange(lo[0]+h*.5, hi[0], h), np.arange(lo[1]+h*.5, hi[1], h), indexing='ij')
        g = np.c_[gx.ravel(), gz.ravel()]; g = g[_dalam(g, S)]; E = np.vstack(S)
        jr = lambda a, b: np.concatenate([np.sqrt(((c[:, None]-b)**2).sum(2).min(1)) for c in np.array_split(a, max(1, len(a)//1500))])
        if len(g): g = g[jr(g, E) > h*.52]
        pg = f.get('pagar', .005)
        if pg:
            K_ = []
            for q in S:
                t = np.roll(q, -1, 0)-np.roll(q, 1, 0); t = t/np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]
                m_ = np.c_[-t[:, 1], t[:, 0]]; K_ += [q+m_*pg, q-m_*pg]
            K_ = np.vstack(K_); K_ = K_[_dalam(K_, S)]
            K_ = K_[jarak_garis(K_, np.vstack([S[0], S[0][:1]]))[0] > pg*.85] if len(K_) else K_
            if len(K_):
                j_ = []
                for i_ in range(len(K_)):
                    if all(abs(K_[i_, 0]-K_[l][0])+abs(K_[i_, 1]-K_[l][1]) > pg*.7 for l in j_[-3:]):
                        j_.append(i_)
                K_ = K_[j_]; g = np.vstack([g[jr(g, K_) > h*.45], K_]) if len(g) else K_
        V = []
        for p, q in zip(L3, S): V += [titik(a, b) for a, b in zip(p, M.n(q))]
        if len(g): V += [titik(a, b) for a, b in zip(M.X(g), M.n(g))]
        ps = [Vector(p) for p in np.vstack(S+[g] if len(g) else S)]; Ed = []; j = 0
        for q in S: m = len(q); Ed += [(j+i, j+(i+1) % m) for i in range(m)]; j += m
        vo, _, fo, ov, *_ = delaunay_2d_cdt(ps, Ed, [], 0, 1e-9)
        P = np.array([tuple(v) for v in vo]); fo = np.array([t[:3] for t in fo], int); fo = fo[_dalam(P[fo].mean(1), S)]
        T = []
        for t in fo:
            try: q = [V[ov[i][0]] for i in t]
            except IndexError: continue
            if len(set(q)) < 3: continue
            a, b, c = (v.co for v in q); nn = (b-a).cross(c-a)
            if nn.length < .012*max((b-a).length_squared, (c-a).length_squared, (c-b).length_squared): continue
            q = q if nn.dot(sum((v[nl] for v in q), Vector())) > 0 else q[::-1]
            try: T.append(bm.faces.new(q)); T[-1][pl] = i_f
            except ValueError: pass
        bmesh.ops.join_triangles(bm, faces=T, angle_face_threshold=.7, angle_shape_threshold=.7)
    for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
    tutup_kecil(bm, 14 if h < .03 else 5)
    for v in bm.verts:
        if abs(v.co.x) < 2e-4: v.co.x = 0; k = v[nl].copy(); k.x = 0; v[nl] = k
        v[nl] = v[nl].normalized()
    if tepi:
        _lipat(bm, nl, r, celah, sisip, [np.array(b, float) for b in bebas])
    for v in bm.verts:
        v.co = (v.co.x, HALF_WB-v.co.y, v.co.z)
        k = v[nl]; v[nl] = Vector((k.x, -k.y, k.z))
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    ob = jadi(nama, bm, mat, cermin=cermin, uv=uv)
    if cermin and any(abs(v.co.x) < 1e-6 for v in ob.data.vertices):
        _las(ob)
    return ob

def _lipat(bm, nl, r, celah, sisip, bebas):
    pl = bm.faces.layers.int['pan']; bm.edges.ensure_lookup_table()
    tp = [e for e in bm.edges if e.is_boundary and not (abs(e.verts[0].co.x) < 1e-6 and abs(e.verts[1].co.x) < 1e-6)]
    if bebas:
        def dekat(p): return any(jarak3(np.array([tuple(p)]), b)[0] < 6e-4 for b in bebas)
        tp = [e for e in tp if not (dekat(e.verts[0].co) and dekat(e.verts[1].co) and dekat((e.verts[0].co+e.verts[1].co)/2))]
    ar = {}
    for e in tp:
        f = e.link_faces[0]; m = f.calc_center_median()-(e.verts[0].co+e.verts[1].co)/2
        for v in e.verts:
            n = v[nl]; d = (e.verts[1].co-e.verts[0].co).normalized()
            o = -(m-d*m.dot(d)); o = o-n*o.dot(n); ar.setdefault(v, []).append((o.normalized(), d))
    D = {}
    for v, L in ar.items():
        o = sum((a for a, _ in L), Vector())
        if abs(v.co.x) < 1e-6: o.x = 0
        o = o.normalized() if o.length > 1e-6 else L[0][0]; c = max(.5, min(1., o.dot(L[0][0]))); D[v] = o/c
    lv = [(math.sin(t), 1-math.cos(t)) for t in np.linspace(0, math.pi/2, 4)] if r else [(0, 0)]; RV = {}
    for v, o in D.items():
        n = v[nl].copy(); p = v.co-o*(celah+r); R = []
        for s, c in lv[1:] if r else []:
            w = bm.verts.new(p+o*r*s-n*r*c); w[nl] = (n*(1-c)+o.normalized()*s).normalized(); R.append(w)
        if sisip:
            w = bm.verts.new(p+o*r-n*(r+sisip)); w[nl] = o.normalized(); R.append(w)
        RV[v] = (p, R)
    for e in tp:
        a, b = e.verts; f = e.link_faces[0]; i = [l.vert for l in f.loops]; k = i.index(a)
        a, b = (a, b) if i[(k+1) % len(i)] is b else (b, a)
        A, B = [a]+RV[a][1], [b]+RV[b][1]
        for j in range(len(A)-1):
            bm.faces.new((B[j], A[j], A[j+1], B[j+1]))[pl] = f[pl]
    for v, (p, _) in RV.items(): v.co = p

def _las(ob):
    me = ob.data; cn = np.empty(len(me.loops)*3); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3)
    bm = bmesh.new(); bm.from_mesh(me); li = bm.loops.layers.float_vector.new('ln'); i = 0
    for f in bm.faces:
        for l in f.loops: l[li] = Vector(cn[i]); i += 1
    bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if abs(v.co.x) < 1e-6], dist=1e-5)
    bm.to_mesh(me); bm.free(); at = me.attributes['ln']; k = np.empty(len(me.loops)*3); at.data.foreach_get('vector', k)
    me.normals_split_custom_set([tuple(v) for v in k.reshape(-1, 3)]); me.attributes.remove(me.attributes['ln'])
