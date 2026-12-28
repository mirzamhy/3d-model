"""Class-A analytical surface engine (Medan, lembar, cor, loft, teks3d) + locked Porsche 911 GT3 RS (992) master geometry contract.

ALL 5 specialist swarm agents import master surfaces & landmark curves from here so every panel,
open front-fender aero channel, frog-eye oval headlamp barrel, 911 fastback flyline, rear side
intake, full-width lightbar, dual-element swan-neck DRS wing, center-lock staggered wheels, and
LHD Weissach cockpit aligns to sub-millimeter precision.
"""
import math
import bmesh
import bpy
import numpy as np
from mathutils import Vector, Matrix
from mathutils.geometry import delaunay_2d_cdt, tessellate_polygon

from . import common
from .common import (
    B, B_pt, HALF_WB, WB, Z_AS_F, Z_AS_R, R_BAN_F, R_BAN_R, R_VELG_F, R_VELG_R,
    W_BAN_F, W_BAN_R, R_ARCH_F, R_ARCH_R, S_FRONT_AXLE, S_REAR_AXLE,
    JEJAK_D, JEJAK_B, CAMBER_F, CAMBER_R, clamp, pchip,
    new_obj, add_tube, add_cyl, add_box, ellipse_2d, rounded_rect_2d, catmull, mulus,
)


# ================================================================ 1. 2D/3D POLYGON & MECHANICAL TOOLS
def _luas(P):
    return sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P))) * 0.5


def _geser(P, d):
    o = []
    N = len(P)
    for i in range(N):
        p, a, b = (Vector(P[(i + j) % N]) for j in (0, -1, 1))
        e, f = p - a, b - p
        e = e.normalized() if e.length > 1e-9 else f.normalized()
        f = f.normalized() if f.length > 1e-9 else e
        n1, n2 = Vector((-e.y, e.x)), Vector((-f.y, f.x))
        m = n1 + n2
        k = m.dot(n1)
        o.append(tuple(p + m * (d / max(k, 0.35))))
    return o


def bulat(P, r, n=5):
    o = []
    N = len(P)
    R = r if isinstance(r, (list, tuple)) else [r] * N
    for i in range(N):
        p, a, b = (Vector(P[(i + j) % N]) for j in (0, -1, 1))
        f = min(R[i], (a - p).length * 0.48, (b - p).length * 0.48)
        if f < 1e-5:
            o.append(tuple(p))
            continue
        da, db = (a - p).normalized() * f, (b - p).normalized() * f
        for t in np.linspace(0.0, 1.0, n):
            o.append(tuple((p + da) * (1 - t) ** 2 + p * 2 * t * (1 - t) + (p + db) * t * t))
    return o


def lingkar(cx, cy, r, n=16, a0=0.0):
    return [(cx + math.cos(a0 + k * math.tau / n) * r, cy + math.sin(a0 + k * math.tau / n) * r) for k in range(n)]


def dasar_frame(n):
    n = Vector(n).normalized()
    u = n.cross(Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))).normalized()
    return u, n.cross(u), n


def rangka3(o, u, v, n):
    o, u, v, n = map(Vector, (o, u, v, n))
    return lambda a, b, c=0.0: o + u * a + v * b + n * c


def putar(bm, a, arah, prof, seg=28, tutup=True):
    u, v, n = dasar_frame(arah)
    a = Vector(a)
    R = [
        [bm.verts.new(a + n * z + (u * math.cos(k * math.tau / seg) + v * math.sin(k * math.tau / seg)) * max(r, 5e-5))
         for k in range(seg)]
        for z, r in prof
    ]
    for p, q in zip(R, R[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((p[i], p[j], q[j], q[i]))
    if tutup:
        bm.faces.new(R[0][::-1])
        bm.faces.new(R[-1])


def pelat(bm, xf, luar, lubang=(), t0=0.0, t1=0.004, ch=0.0006):
    luar = luar if _luas(luar) > 0 else luar[::-1]
    lubang = [h if _luas(h) < 0 else h[::-1] for h in lubang]
    L = [luar] + list(lubang)
    S = [_geser(p, ch) for p in L]
    bal = (xf(1, 0, 0) - xf(0, 0, 0)).cross(xf(0, 1, 0) - xf(0, 0, 0)).dot(xf(0, 0, 1) - xf(0, 0, 0)) < 0

    def fc(v):
        try:
            bm.faces.new(v[::-1] if bal else v)
        except ValueError:
            pass

    tr = tessellate_polygon([[Vector((x, y, 0)) for x, y in p] for p in S])
    r = {}
    for nm, dt, n in (("b", S, t0), ("b1", L, t0 + ch), ("a1", L, t1 - ch), ("a", S, t1)):
        r[nm] = [[bm.verts.new(xf(x, y, n)) for x, y in p] for p in dt]
    dat = {k: [v for p in r[k] for v in p] for k in ("a", "b")}
    ds = [q for p in S for q in p]
    for f in tr:
        f = list(f)
        if _luas([ds[i] for i in f]) < 0:
            f = f[::-1]
        fc([dat["a"][i] for i in f])
        fc([dat["b"][i] for i in f[::-1]])
    for a, b in (("b", "b1"), ("b1", "a1"), ("a1", "a")):
        for p, q in zip(r[a], r[b]):
            for i in range(len(p)):
                j = (i + 1) % len(p)
                fc([p[i], p[j], q[j], q[i]])


def baut(bm, p, arah, r=0.0045, h=0.0035, jenis="L", ring=True):
    """3D bolt/fastener head (hex or socket-head 'L')."""
    u, v, n = dasar_frame(arah)
    X = rangka3(p, u, v, n)
    z = 0.0
    if ring:
        add_cyl(bm, X(0, 0, -0.0008), X(0, 0, h * 0.25), r * 1.38, seg=18)
        z = h * 0.25
    if jenis == "hex":
        pelat(bm, X, lingkar(0, 0, r, 6), (), z, z + h, r * 0.12)
    else:
        pelat(bm, X, lingkar(0, 0, r, 18), [lingkar(0, 0, r * 0.50, 6)], z, z + h, r * 0.14)
        add_cyl(bm, X(0, 0, z), X(0, 0, z + h * 0.35), r * 0.55, seg=10)


def _dalam(q, L):
    r = np.zeros(len(q), bool)
    for p in L:
        a, b = p, np.roll(p, -1, 0)
        for i in range(0, len(q), 4000):
            x, y = q[i:i + 4000, 0:1], q[i:i + 4000, 1:2]
            with np.errstate(divide="ignore", invalid="ignore"):
                c = ((a[None, :, 1] > y) != (b[None, :, 1] > y)) & (
                    x < (b[None, :, 0] - a[None, :, 0]) * (y - a[None, :, 1]) / (b[None, :, 1] - a[None, :, 1]) + a[None, :, 0]
                )
            r[i:i + 4000] ^= c.sum(1) % 2 == 1
    return r


def halusi(P, n):
    q = np.array([tuple(a) for a in catmull([tuple(p) + (0,) * (3 - len(p)) for p in P], 24)])[:, :len(P[0])]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    t = np.linspace(0, L[-1], n)
    return np.stack([np.interp(t, L, q[:, k]) for k in range(q.shape[1])], 1)


def rapat(P, h, tutup=True):
    P = np.array(P, float)
    o = []
    for a, b in (zip(P, np.roll(P, -1, 0)) if tutup else zip(P[:-1], P[1:])):
        k = max(1, int(math.ceil(np.linalg.norm(b - a) / h)))
        o += [tuple(a + (b - a) * i / k) for i in range(k)]
    return o if tutup else o + [tuple(P[-1])]


def _rapi(P, e=0.0005):
    o = []
    for p in P:
        if not o or math.dist(p, o[-1]) > e:
            o.append(tuple(p))
    if len(o) > 1 and math.dist(o[0], o[-1]) < e:
        o.pop()
    return o


def _tutup_cor(bm, S, V, kisi=0.0, buat=None):
    A = [Vector(p) for q in S for p in q]
    E = []
    o = 0
    F = []
    for q in S:
        m = len(q)
        E += [(o + i, o + (i + 1) % m) for i in range(m)]
        o += m
    if kisi:
        Q = np.array([tuple(a) for a in A])
        lo, hi = Q.min(0), Q.max(0)
        g = np.meshgrid(np.arange(lo[0] + kisi / 2, hi[0], kisi), np.arange(lo[1] + kisi / 2, hi[1], kisi), indexing="ij")
        g = np.c_[g[0].ravel(), g[1].ravel()]
        g = g[_dalam(g, [np.array(q, float) for q in S])] if len(g) else g
        if len(g):
            g = g[(((g[:, None] - Q) ** 2).sum(2).min(1)) > (kisi * 0.45) ** 2]
        for q in g:
            A.append(Vector(q))
            V = V + [buat(*q)]
    vo, _, fo, ov, *_ = delaunay_2d_cdt(A, E, [], 0, 1e-9)
    P = np.array([tuple(v) for v in vo])
    fo = np.array([f[:3] for f in fo], int)
    ok = _dalam(P[fo].mean(1), [np.array(q, float) for q in S])
    Q = np.array([tuple(a) for a in A])
    ke = [ov[i][0] if ov[i] else int(((Q - P[i]) ** 2).sum(1).argmin()) for i in range(len(P))]
    for f in fo[ok]:
        try:
            F.append(bm.faces.new([V[ke[i]] for i in f]))
        except ValueError:
            pass
    return F


def cor(bm, X, luar, lubang=(), t0=0.0, t1=0.004, r0=0.001, r1=0.001, n=4, kisi=0.0):
    """Beveled cast plate with optional holes mapped through X(u, v, n) -> Vector."""
    luar = luar if _luas(luar) > 0 else luar[::-1]
    L = [luar] + [h if _luas(h) < 0 else h[::-1] for h in lubang]
    lv = []
    if r0 > 0:
        lv += [(r0 * (1 - math.sin(t)), t0 + r0 * (1 - math.cos(t))) for t in np.linspace(0, math.pi / 2, n)]
    else:
        lv += [(0, t0)]
    if r1 > 0:
        lv += [(r1 * (1 - math.cos(t)), t1 - r1 * (1 - math.sin(t))) for t in np.linspace(0, math.pi / 2, n)]
    else:
        lv += [(0, t1)]
    F = []
    tep = []
    for p in L:
        R = [[bm.verts.new(X(a, b, h)) for a, b in (_geser(p, o) if o > 1e-9 else p)] for o, h in lv]
        m = len(p)
        tep.append(R)
        for a, b in zip(R, R[1:]):
            F += [bm.faces.new((a[i], a[(i + 1) % m], b[(i + 1) % m], b[i])) for i in range(m)]
    for k, o in ((0, lv[0][0]), (-1, lv[-1][0])):
        S = [_geser(p, o) if o > 1e-9 else p for p in L]
        V = [v for R in tep for v in R[k]]
        F += _tutup_cor(bm, S, V, kisi, lambda a, b, h=lv[k][1]: bm.verts.new(X(a, b, h)))
    bmesh.ops.recalc_face_normals(bm, faces=F)
    return F


def teks3d(nama, s, X, lebar, mat, tebal=0.0012, font="C:/Windows/Fonts/ariblk.ttf", parent=None):
    c = bpy.data.curves.new(nama, "FONT")
    c.body = s
    c.align_x = "CENTER"
    c.align_y = "CENTER"
    c.extrude = 0.02
    c.bevel_depth = 0.005
    c.bevel_resolution = 1
    c.resolution_u = 4
    try:
        c.font = bpy.data.fonts.load(font, check_existing=True)
    except RuntimeError:
        pass
    o = bpy.data.objects.new(nama + "_tmp", c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    bpy.data.curves.remove(c)
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    xs = [v.co.x for v in bm.verts]
    k = lebar / max(max(xs) - min(xs), 1e-5)
    zs = [v.co.z for v in bm.verts]
    z0, z1 = min(zs), max(zs)
    dz = max(z1 - z0, 1e-5)
    for v in bm.verts:
        v.co = X(v.co.x * k, v.co.y * k, (v.co.z - z0) / dz * tebal * 1.5 - tebal * 0.5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(nama, bm, mat, sharp_angle=40.0, parent=parent)


def papan(nama, X, a, b, mat, parent=None):
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    V = [bm.verts.new(X(x * a * 0.5, y * b * 0.5, 0.0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = bm.faces.new(V)
    for l, q in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        l[uv].uv = q
    f.normal_update()
    if f.normal.dot(X(0, 0, 1) - X(0, 0, 0)) < 0:
        f.normal_flip()
    return new_obj(nama, bm, mat, sharp_angle=60.0, parent=parent)


# ================================================================ 2. CLASS-A SURFACE & PANEL ENGINE
class Medan:
    """Smooth analytical surface c = f(a, b) in working coords (x, s, z)."""
    U = dict(S=(1, 2, 0, 1), T=(0, 1, 2, 1), D=(0, 2, 1, -1), B=(0, 2, 1, 1))

    def __init__(m, sumbu, P, halus=1e-6, tambah=()):
        m.j = sumbu
        m.a, m.b, m.c, m.t = m.U[sumbu]
        m.tambah = list(tambah)
        P = np.array(P, float)
        if sumbu != "S":
            P = np.vstack([P, P[P[:, 0] > 1e-3] * [-1, 1, 1]])
        k = np.round(P / 0.002).astype(int)[:, [m.a, m.b]]
        _, i = np.unique(k, axis=0, return_index=True)
        P = P[i]
        m.p = P[:, [m.a, m.b]]
        n = len(P)
        K = np.zeros((n + 3, n + 3))
        K[:n, :n] = m._u(m.p) + np.eye(n) * halus
        K[:n, n:] = np.c_[np.ones(n), m.p]
        K[n:, :n] = K[:n, n:].T
        m.w = np.linalg.lstsq(K, np.r_[P[:, m.c], 0, 0, 0], rcond=1e-13)[0]

    def _u(m, q):
        r2 = ((q[:, None] - m.p[None]) ** 2).sum(2)
        return 0.5 * r2 * np.log(np.maximum(r2, 1e-16))

    def dasar(m, q):
        q = np.atleast_2d(np.array(q, float))
        return np.concatenate([m._u(c) @ m.w[:-3] for c in np.array_split(q, len(q) // 3000 + 1)]) + m.w[-3] + q @ m.w[-2:]

    def f(m, q):
        q = np.atleast_2d(np.array(q, float))
        y = m.dasar(q)
        for g in m.tambah:
            y = g(q, y)
        return y

    def n(m, q):
        q = np.atleast_2d(np.array(q, float))
        e = 0.0012
        fa = (m.f(q + [e, 0]) - m.f(q - [e, 0])) / (2 * e)
        fb = (m.f(q + [0, e]) - m.f(q - [0, e])) / (2 * e)
        N = np.zeros((len(q), 3))
        N[:, m.a] = -fa
        N[:, m.b] = -fb
        N[:, m.c] = 1.0
        return N / np.linalg.norm(N, axis=1)[:, None] * m.t

    def X(m, q, n=0.0):
        q = np.atleast_2d(np.array(q, float))
        P = np.zeros((len(q), 3))
        P[:, m.a], P[:, m.b], P[:, m.c] = q[:, 0], q[:, 1], m.f(q)
        return P if np.isscalar(n) and n == 0 else P + m.n(q) * np.reshape(n, (-1, 1))


class MedanFunc(Medan):
    """Analytical parametric surface c = func(a, b) with exact finite-diff normals."""
    def __init__(m, sumbu, func, tambah=()):
        m.j = sumbu
        m.a, m.b, m.c, m.t = m.U[sumbu]
        m._func = func
        m.tambah = list(tambah)

    def dasar(m, q):
        q = np.atleast_2d(np.array(q, float))
        return np.asarray(m._func(q[:, 0], q[:, 1]), float)


def tutup_kecil(bm, m=7):
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=m)


def jadi(nama, bm, mat, *, cermin=False, uv=None, uvs=(0, 2), parent=None, lokal=None, sudut=42.0):
    if cermin:
        nl = bm.verts.layers.float_vector.get("nf")
        g = bmesh.ops.duplicate(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces))
        fb = [x for x in g["geom"] if isinstance(x, bmesh.types.BMFace)]
        for v in g["geom"]:
            if isinstance(v, bmesh.types.BMVert):
                v.co.x *= -1
                if nl:
                    k = v[nl].copy()
                    k.x *= -1
                    v[nl] = k
        bmesh.ops.reverse_faces(bm, faces=fb)
    if uv:
        ul = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            for l in f.loops:
                c = (l.vert.co.x, l.vert.co.y, l.vert.co.z)
                l[ul].uv = (c[uvs[0]] * uv, c[uvs[1]] * uv)
    if lokal is not None:
        bm.transform(lokal)
    th = math.radians(sudut)
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0.0) <= th
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new(nama)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(common.STATE["MATS"][mat])
    at = me.attributes.get("nf")
    if at is not None:
        nv = np.empty(len(me.vertices) * 3)
        at.data.foreach_get("vector", nv)
        nv = nv.reshape(-1, 3)
        li = np.empty(len(me.loops), int)
        me.loops.foreach_get("vertex_index", li)
        cn = np.empty(len(me.loops) * 3)
        me.corner_normals.foreach_get("vector", cn)
        cn = cn.reshape(-1, 3)
        K = nv[li]
        if lokal is not None:
            K = K @ np.array(lokal.to_3x3().normalized()).T
        kos = np.linalg.norm(K, axis=1) < 0.5
        K[kos] = cn[kos]
        me.normals_split_custom_set([tuple(v) for v in K])
        me.attributes.remove(me.attributes["nf"])
    ob = bpy.data.objects.new(nama, me)
    common.STATE["ROOT_COL"].objects.link(ob)
    if parent is not None:
        ob.parent = parent
    common.STATE["ALL_OBJS"].append(ob)
    return ob


def lembar(
    nama,
    M,
    luar,
    lubang=(),
    mat="Cat",
    *,
    naik=0.0,
    r=0.0020,
    h=0.022,
    celah=0.0018,
    sisip=0.012,
    cermin=True,
    uv=None,
    parent=None,
    lokal=None,
    baris=(),
):
    """Cut a Class-A panel from surface field M along 2D boundary contour (a, b) with rolled fillet & inner return lip."""
    luar = _rapi(luar)
    luar = luar if _luas(luar) > 0 else luar[::-1]
    if celah:
        luar = _rapi(_geser(luar, celah))
    L = [rapat(luar, h * 0.6)]
    for q in lubang:
        q = _rapi(q)
        q = q if _luas(q) < 0 else q[::-1]
        if celah:
            q = _rapi(_geser(q, celah))
        L.append(rapat(q, h * 0.6))
    bm = bmesh.new()
    nl = bm.verts.layers.float_vector.new("nf")
    lv = [(r * (1 - math.cos(t)), naik - r * (1 - math.sin(t)), math.sin(t)) for t in np.linspace(0, math.pi / 2, 4)] if r else [(0.0, naik, 1.0)]
    V = lambda q, n: [bm.verts.new((p[0], HALF_WB - p[1], p[2])) for p in M.X(q, n)]
    F = []
    atas = []

    def beri(vs, q, w=1.0, keluar=None):
        N = M.n(q)
        for i, v in enumerate(vs):
            k = Vector((N[i][0], -N[i][1], N[i][2]))
            if keluar is not None:
                k = (k * w + keluar[i] * math.sqrt(max(0.0, 1.0 - w * w))).normalized()
            v[nl] = k

    for q in L:
        m = len(q)
        K = []
        R = []
        if sisip:
            R.append(V(q, naik - r - sisip))
        for o, n, w in lv:
            qq = _geser(q, o) if o > 1e-9 else q
            vs = V(qq, n)
            R.append(vs)
            K.append((vs, qq, w))
        kel = []
        for i in range(m):
            a_v = R[-1][i].co - R[-2][i].co if len(R) > 1 else Vector((0, 0, 0))
            n_ = Vector(M.n([q[i]])[0] * [1, -1, 1])
            a_v = -(a_v - n_ * a_v.dot(n_))
            kel.append(a_v.normalized() if a_v.length > 1e-9 else a_v)
        for vs, qq, w in K:
            beri(vs, qq, w, kel if w < 0.999 else None)
        atas.append((R[-1], [tuple(p) for p in (_geser(q, lv[-1][0]) if lv[-1][0] > 1e-9 else q)]))
        for a, b in zip(R, R[1:]):
            F += [bm.faces.new((a[i], a[(i + 1) % m], b[(i + 1) % m], b[i])) for i in range(m)]
    S = [a[1] for a in atas]
    A = np.array(S[0])
    lo, hi = A.min(0), A.max(0)
    gx, gz = np.meshgrid(np.arange(lo[0] + h * 0.5, hi[0], h), np.arange(lo[1] + h * 0.5, hi[1], h), indexing="ij")
    g = np.c_[gx.ravel(), gz.ravel()]
    g = g[_dalam(g, [np.array(q) for q in S])]
    if len(g):
        E = np.vstack([np.array(q) for q in S])
        d = np.concatenate([np.sqrt(((c[:, None] - E) ** 2).sum(2).min(1)) for c in np.array_split(g, max(1, len(g) // 1500))])
        g = g[d > h * 0.5]
    if len(baris):
        k = np.vstack([np.array(rapat(b, h * 0.7, False)) for b in baris])
        k = k[_dalam(k, [np.array(q) for q in S])]
        if len(k):
            jr = lambda a, b: np.concatenate([np.sqrt(((c[:, None] - b) ** 2).sum(2).min(1)) for c in np.array_split(a, max(1, len(a) // 1500))])
            k = k[jr(k, np.vstack([np.array(q) for q in S])) > 0.003]
            if len(k) and len(g):
                g = g[jr(g, k) > h * 0.55]
            if len(k):
                g = np.vstack([g, k]) if len(g) else k
    ps = [Vector(p) for q in S for p in q] + [Vector(p) for p in g]
    E = []
    j = 0
    for q in S:
        m = len(q)
        E += [(j + i, j + (i + 1) % m) for i in range(m)]
        j += m
    gv = V(g, naik) if len(g) else []
    if len(g):
        beri(gv, g)
    vs = [v for a in atas for v in a[0]] + gv
    vo, _, fo, ov, *_ = delaunay_2d_cdt(ps, E, [], 0, 1e-9)
    P = np.array([tuple(v) for v in vo])
    fo = np.array([f[:3] for f in fo], int)
    ok = _dalam(P[fo].mean(1), [np.array(q) for q in S])
    T = []
    for f in fo[ok]:
        try:
            T.append(bm.faces.new([vs[ov[i][0]] for i in f]))
        except (ValueError, IndexError):
            pass
    tutup_kecil(bm)
    bmesh.ops.join_triangles(bm, faces=T, angle_face_threshold=0.7, angle_shape_threshold=0.7)
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    u = sum(f.normal.dot(f.verts[0][nl]) for f in bm.faces)
    if u < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return jadi(nama, bm, mat, cermin=cermin, uv=uv, uvs=(M.a, M.b), parent=parent, lokal=lokal)


def loft(nama, R, mat, *, tutup=False, ujung=(False, False), uv=None, sudut=40.0, parent=None, lokal=None, cermin=False, tebal=0.0):
    """Loft rows of working-space rings R[i][j] = (x, s, z) into a smooth Blender object."""
    R = np.array(R, float)
    m, n = R.shape[:2]
    bm = bmesh.new()
    ul = bm.loops.layers.uv.new("UVMap") if uv else None
    V = [[bm.verts.new((p[0], HALF_WB - p[1], p[2])) for p in r] for r in R]
    U = np.zeros((m, n + 1))
    W = np.zeros((m, n + 1))
    du = np.linalg.norm(np.diff(np.concatenate([R, R[:, :1]], 1), axis=1), axis=2)
    U[:, 1:] = np.cumsum(du, 1)
    U -= U[:, -1:] * 0.5
    W[1:] = np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=2).mean(1))[:, None]
    for i in range(m - 1):
        for j in range(n if tutup else n - 1):
            k = (j + 1) % n
            q = [(i, j, j), (i, k, j + 1), (i + 1, k, j + 1), (i + 1, j, j)]
            try:
                f = bm.faces.new([V[a][b] for a, b, _ in q])
            except ValueError:
                continue
            if uv:
                for l, (a, _, c) in zip(f.loops, q):
                    l[ul].uv = (U[a, c] * uv, W[a, 0] * uv)
    if ujung[0]:
        bm.faces.new(V[0])
    if ujung[1]:
        bm.faces.new(V[-1][::-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(
        nama, bm, mat, parent=parent, local_mat=lokal,
        mirror=cermin, solidify=tebal, sharp_angle=sudut,
    )


# ================================================================ 3. LOCKED PORSCHE 911 GT3 RS (992) MASTER SURFACES
# Working space: (x >= 0 right half, s behind front axle, z height above ground).
# Nose at s = -1.015, Front axle at s = 0.000, Rear axle at s = 2.457, Tail at s = 3.535 -> Length ~ 4.55m!

def z_belt(s):
    """Iconic 992 GT3 RS beltline: low nose -> proud frog-eye front fender crown -> level athletic door -> rising wide 911 rear haunches -> crisp tail deck."""
    s = np.asarray(s, float)
    sk = [-1.02, -0.78, -0.45, -0.05,  0.42,  1.05,  1.65,  2.15,  2.55,  3.02,  3.48]
    zk = [ 0.44,  0.65,  0.785, 0.818, 0.822, 0.835, 0.862, 0.918, 0.955, 0.938, 0.885]
    return common.pchip(sk, zk, s)


def z_roof_center(s):
    """Unmistakable Porsche 911 (992) fastback flyline: steep windshield -> arched Weissach carbon roof -> continuous sweeping rear fastback into engine deck."""
    s = np.asarray(s, float)
    sk = [ 0.36,  0.68,  1.02,  1.38,  1.76,  2.12,  2.48,  2.80,  3.06,  3.44]
    zk = [ 0.828, 1.062, 1.258, 1.312, 1.288, 1.215, 1.112, 1.005, 0.946, 0.918]
    return common.pchip(sk, zk, s)


def x_roof_rail(s):
    """Roof cant rail half-width x(s) along the 911 teardrop greenhouse."""
    s = np.asarray(s, float)
    sk = [ 0.36,  0.70,  1.04,  1.42,  1.86,  2.28,  2.66,  3.04]
    xk = [ 0.745, 0.655, 0.580, 0.562, 0.568, 0.592, 0.618, 0.635]
    return common.pchip(sk, xk, s)


def z_roof_rail(s):
    """Roof cant rail height z(s) (gracefully arched just below roof crown)."""
    s = np.asarray(s, float)
    sk = [ 0.36,  0.70,  1.04,  1.42,  1.86,  2.28,  2.66,  3.04]
    zk = [ 0.818, 1.042, 1.224, 1.274, 1.252, 1.178, 1.070, 0.944]
    return common.pchip(sk, zk, s)


def x_sisi_body(s, z):
    """Master Class-A Porsche 992 GT3 RS side body skin x = f(s, z).
    Key 992 GT3 RS architectural signatures:
    1. Wide front wheel fenders (x ~ 0.955 m) flaring tightly over 275/35 ZR20 front tires.
    2. Dramatic concave inward step behind the front wheel (s = 0.40..1.65) into the sculpted
       door undercut (~0.875 m) — creating the signature open aero wake channel behind the front wheel!
    3. Explosive muscular 911 widebody rear hips (x ~ 0.982 m) over 335/30 ZR21 rear steamrollers!
    4. Iconic Porsche 911 curved greenhouse tumblehome sweeping smoothly into the teardrop DLO!
    """
    s = np.asarray(s, float)
    z = np.asarray(z, float)

    # Plan-view maximum body hip width along s (dramatic hourglass/coke-bottle 992 GT3 RS!)
    sk = [-1.02, -0.88, -0.62, -0.25,  0.02,  0.34,  0.54,  1.02,  1.58,  1.92,  2.28,  2.55,  2.95,  3.30,  3.54]
    xw = [ 0.560, 0.765, 0.895, 0.948, 0.958, 0.942, 0.886, 0.876, 0.888, 0.935, 0.976, 0.982, 0.958, 0.895, 0.760]
    x_max = common.pchip(sk, xw, s)

    zb = z_belt(s)
    z_peak = zb - 0.165 + 0.045 * mulus((s - 1.70) / 0.75)

    # Convex sculpted belly & lower rocker undercut
    dz_low = np.clip((z_peak - z) / np.maximum(z_peak - 0.10, 0.15), 0.0, 1.25)
    tuck_low = 0.056 * (dz_low ** 2.15)

    # Sculpted 992 GT3 RS lower door aero channel scoop (behind front wheel back to rear haunch intake!)
    in_door = mulus((s - 0.36) / 0.18) * mulus((1.95 - s) / 0.35)
    door_scoop = 0.026 * in_door * np.exp(-((z - 0.36) / 0.16) ** 2)

    # Smooth upper shoulder roll-in toward beltline
    dz_mid = np.clip((z - z_peak) / np.maximum(zb - z_peak, 0.08), 0.0, 1.0)
    roll_shoulder = 0.052 * (dz_mid ** 1.80)

    # Muscular rear 911 widebody hip swell around (s=2.45, z=0.76)
    haunch = 0.020 * np.exp(-((s - 2.45) / 0.48) ** 2 - ((z - 0.76) / 0.22) ** 2)

    # Rounded front fender barrel swell around (s=-0.05, z=0.64)
    f_barrel = 0.014 * np.exp(-((s + 0.06) / 0.42) ** 2 - ((z - 0.64) / 0.19) ** 2)

    x_lower = x_max - tuck_low - door_scoop - roll_shoulder + haunch + f_barrel

    # Above beltline: smooth convex 911 teardrop greenhouse tumblehome
    z_rail = z_roof_rail(s)
    x_rail = x_roof_rail(s)
    u_top = np.clip((z - zb) / np.maximum(z_rail - zb, 0.08), 0.0, 1.25)
    t_blend = u_top ** 1.15
    x_at_belt = x_max - 0.052 + haunch * 0.65 + f_barrel * 0.40
    x_upper = x_at_belt * (1.0 - t_blend) + x_rail * t_blend + 0.022 * np.sin(np.clip(u_top, 0.0, 1.0) * math.pi)

    above = mulus((z - (zb - 0.025)) / 0.055)
    return x_lower * (1.0 - above) + x_upper * above


def z_hood_surface(x, s):
    """Master Porsche 911 (992) Hood + Proud Rounded 'Frog-Eye' Front Fender Barrels z = f(x, s).
    - Central frunk lid (|x| < 0.52) slopes low and clean down to the nose (s=-0.98, z=0.45)
    - Twin proud rounded 911 front fender tubes peak ~75-85 mm HIGHER than the hood channel around |x|=0.72..0.82!
    """
    ax = np.abs(np.asarray(x, float))
    s = np.asarray(s, float)

    # Centerline frunk hood height from nose chin back to windshield cowl
    sk = [-1.02, -0.88, -0.68, -0.40, -0.05,  0.22,  0.42,  0.56]
    zc = [ 0.425, 0.515, 0.592, 0.662, 0.735, 0.785, 0.822, 0.840]
    z0 = common.pchip(sk, zc, s)

    # Iconic 911 raised rounded front fender barrels (frog-eye tubes housing oval headlights!)
    # Peaking cleanly from s=-0.72 through s=+0.28 around |x|=0.74
    barrel_s = mulus((s + 0.92) / 0.24) * mulus((0.52 - s) / 0.34)
    barrel_x = np.exp(-((ax - 0.74) / 0.165) ** 2)
    fender_barrel = 0.088 * barrel_s * barrel_x

    # Crisp central flat-crowned frunk hood panel
    hood_crown = 0.008 * np.exp(-(ax / 0.40) ** 2) * mulus((s + 0.82) / 0.30)

    # Smooth outer fender roll-down over wheel arch lip
    w_nose = common.pchip([-1.02, -0.80, -0.45, 0.00, 0.45], [0.60, 0.82, 0.92, 0.94, 0.89], s)
    u = np.clip(ax / np.maximum(w_nose, 0.30), 0.0, 1.25)
    outer_drop = 0.052 * (u ** 3.2)

    # Front nose corner roll-down into bumper nose
    nose_drop = 0.036 * mulus((-0.55 - s) / 0.42) * (u ** 2.0)

    return z0 + hood_crown + fender_barrel - outer_drop - nose_drop


def z_roof_surface(x, s):
    """Master 992 Weissach Carbon Roof + Steep Windshield + Sweeping Fastback Rear Glass surface."""
    ax = np.abs(np.asarray(x, float))
    s = np.asarray(s, float)
    zc = z_roof_center(s)
    zr = z_roof_rail(s)
    xr = x_roof_rail(s)

    u = np.clip(ax / np.maximum(xr, 0.30), 0.0, 1.35)
    z_base = zc - (zc - zr) * (u ** 2.02)

    # Subtle 992 Weissach double-contour center roof bead (between s=1.08 and s=1.90)
    in_roof = mulus((s - 1.04) / 0.14) * mulus((1.95 - s) / 0.18)
    contour = 0.0045 * in_roof * (np.exp(-((ax - 0.28) / 0.14) ** 2) - 0.45 * np.exp(-(ax / 0.10) ** 2))
    return z_base + contour


def z_deck_surface(x, s):
    """Master 992 Rear Engine Decklid & Rear Haunch Top surface z = f(x, s) (s = 2.68 .. 3.54)."""
    ax = np.abs(np.asarray(x, float))
    s = np.asarray(s, float)
    sk = [2.65, 2.86, 3.06, 3.26, 3.42, 3.54]
    zc = [1.048, 0.975, 0.942, 0.928, 0.912, 0.885]
    z0 = common.pchip(sk, zc, s)
    w = common.pchip([2.65, 3.00, 3.30, 3.54], [0.92, 0.90, 0.84, 0.74], s)
    u = np.clip(ax / w, 0.0, 1.25)
    # Subtle raised rear haunch shoulders flanking the recessed louvered engine grille!
    haunch_lift = 0.018 * np.exp(-((ax - 0.68) / 0.18) ** 2) * mulus((3.40 - s) / 0.30)
    return z0 + haunch_lift - 0.036 * (u ** 2.3)


def s_front_fascia(x, z):
    """Master 992 GT3 RS Front Nose & Bumper surface s = f(x, z)."""
    ax = np.abs(np.asarray(x, float))
    z = np.asarray(z, float)
    zk = [0.08, 0.16, 0.28, 0.42, 0.52, 0.64, 0.78]
    sc = [-0.975, -0.992, -1.005, -0.998, -0.960, -0.865, -0.710]
    s0 = common.pchip(zk, sc, z)
    # Rounded iconic 911 nose plan-view curvature
    wrap = 0.255 * ((ax / 0.90) ** 2.25)
    return s0 + wrap


def s_rear_fascia(x, z):
    """Master 992 GT3 RS Rear Tail & Bumper surface s = f(x, z)."""
    ax = np.abs(np.asarray(x, float))
    z = np.asarray(z, float)
    zk = [0.12, 0.24, 0.38, 0.54, 0.70, 0.80, 0.88, 0.95]
    sc = [3.435, 3.478, 3.512, 3.525, 3.532, 3.524, 3.492, 3.425]
    s0 = common.pchip(zk, sc, z)
    # Rounded wide 992 rear tail plan-view curvature
    wrap = 0.220 * ((ax / 0.90) ** 2.25)
    # Crisp recessed full-width horizontal lightbar channel (z = 0.755..0.822)
    bar_recess = -0.014 * mulus((z - 0.742) / 0.016) * mulus((0.834 - z) / 0.016)
    # Recessed lower center bumper pocket for license plate
    plate_recess = -0.022 * mulus((0.30 - ax) / 0.06) * mulus((z - 0.34) / 0.04) * mulus((0.58 - z) / 0.04)
    return s0 - wrap + bar_recess + plate_recess


# Locked Master Surface Fields imported directly by all 5 specialist agents!
SISI = MedanFunc("S", x_sisi_body)
KAPM = MedanFunc("T", z_hood_surface)
ATAP = MedanFunc("T", z_roof_surface)
DECK_M = MedanFunc("T", z_deck_surface)
BAGASI_M = DECK_M  # Alias for shared tooling convenience
DEPAN_M = MedanFunc("D", s_front_fascia)
BELAKANG_M = MedanFunc("B", s_rear_fascia)


# ================================================================ 4. LOCKED LANDMARK CURVES & BOUNDING CONTRACTS
def arch_curve_sz(s_center, z_center, radius, z_low=0.115, n=32):
    """Return 2D (s, z) wheel-arch cutout arc from front bottom -> top -> rear bottom."""
    dz = clamp((z_low - z_center) / radius, -0.95, 0.0)
    a0 = math.asin(dz)
    ang = np.linspace(math.pi - a0, a0, n)
    return [(s_center + math.cos(a) * radius, z_center + math.sin(a) * radius) for a in ang]


ARCH_F_SZ = arch_curve_sz(S_FRONT_AXLE, Z_AS_F, R_ARCH_F, z_low=0.110, n=32)
ARCH_R_SZ = arch_curve_sz(S_REAR_AXLE, Z_AS_R, R_ARCH_R, z_low=0.112, n=32)

# Door shut lines in (s, z) — note front door begins cleanly behind open front wheel aero blade!
DOOR_FRONT_SZ = [
    (0.425, 0.822),
    (0.415, 0.650),
    (0.405, 0.450),
    (0.398, 0.250),
    (0.392, 0.122),
]
DOOR_REAR_SZ = [
    (1.665, 0.864),
    (1.652, 0.680),
    (1.630, 0.460),
    (1.608, 0.260),
    (1.592, 0.122),
]

# Front frunk hood perimeter seam in (x, s) (right side, mirrored to left)
# Classic 992 rectangular-tapered hood cutting neatly inside the frog-eye headlight barrels!
HOOD_EDGE_XS = [
    (0.000, -0.918),
    (0.240, -0.912),
    (0.455, -0.888),
    (0.545, -0.780),
    (0.578, -0.520),
    (0.618, -0.180),
    (0.678,  0.140),
    (0.735,  0.375),
]

# Iconic 911 Teardrop Side Window Daylight Opening (DLO) in (s, z)
DLO_DOOR_SZ = [
    (0.515, 0.836),
    (0.790, 1.055),
    (1.065, 1.210),
    (1.415, 1.248),
    (1.655, 1.236),
    (1.655, 0.878),
    (1.080, 0.848),
    (0.515, 0.836),
]

DLO_QUARTER_SZ = [
    (1.688, 0.880),
    (1.688, 1.234),
    (1.940, 1.202),
    (2.165, 1.132),
    (2.345, 1.046),
    (2.425, 0.985),
    (2.385, 0.948),
    (2.055, 0.914),
    (1.688, 0.880),
]

# Iconic 992 GT3 RS Rear Quarter Side Air Intake Scoop cutout in (s, z)
SIDE_INTAKE_SZ = [
    (1.742, 0.560),
    (1.855, 0.555),
    (1.945, 0.725),
    (1.915, 0.808),
    (1.805, 0.802),
    (1.725, 0.655),
]

# Tilted Oval 992 Frog-Eye Headlamp canonical center & axes (right side, mirrored)
HEADLAMP_SPEC = {
    "x_center": 0.728,
    "s_center": -0.578,
    "z_center": 0.668,
    "rx": 0.118,            # Lateral semi-axis (~236 mm wide)
    "ry": 0.168,            # Longitudinal semi-axis along tilted barrel (~336 mm long)
    "tilt_deg": 38.0,       # Rearward tilt from vertical along frog-eye barrel
    "yaw_out_deg": 12.0,    # Slight outward wrap
}

# Full-width 992 Smoked LED Taillight Bar canonical coordinates
TAILLAMP_SPEC = {
    "x_center_end": 0.875,  # Outer wrap edge
    "z_bar_low": 0.768,
    "z_bar_high": 0.822,
    "z_outer_low": 0.742,
    "z_outer_high": 0.824,
    "s_wrap_front": 3.165,
}

# Massive 992 GT3 RS Active-DRS Dual-Element Swan-Neck Rear Wing (HIGHER than roof 1.312m!)
WING_SPEC = {
    "mount_x": 0.345,
    "mount_s_front": 2.860,
    "mount_s_rear": 3.120,
    "blade_span_half": 0.935,     # 1.87m massive GT3 RS span!
    "main_s_le": 3.190,           # Lower main element leading edge
    "main_chord": 0.255,
    "main_z": 1.288,              # Lower main plane height (Shark Blue underside + carbon top)
    "drs_s_le": 3.310,            # Upper DRS flap leading edge
    "drs_chord": 0.245,
    "drs_z": 1.368,               # Upper DRS flap sits ABOVE roofline (1.312m)!
    "endplate_z_bot": 1.215,
    "endplate_z_top": 1.408,
}

# Iconic GT3 Center Twin Exhaust canonical coordinates
EXHAUST_SPEC = {
    "x_positions": (0.066,),      # Mirrored -> x = -0.066 and +0.066 right at dead center!
    "z_center": 0.238,
    "s_start": 3.320,
    "s_tip": 3.510,
    "tip_radius": 0.047,
}

# LHD Weissach Track Cockpit Bounding Contract (driver on LEFT -> x = -0.355 in Blender!)
CABIN_SPEC = {
    "floor_z": 0.205,
    "roof_inner_z": 1.255,
    "firewall_s": 0.450,
    "rear_bulkhead_s": 2.260,
    "half_width_inner": 0.695,
    "driver_x": -0.355,           # LHD Porsche 911 GT3 RS matching ref 04_front_high & 07_front!
    "passenger_x": 0.355,
    "seat_hip_s": 1.360,
    "seat_hip_z": 0.315,
    "dash_s": 0.680,
    "dash_z": 0.800,
}
