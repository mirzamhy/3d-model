"""Class-A analytical surface engine (Medan, lembar, kulit, cor, loft, teks3d) + locked GR86 (ZN8) master geometry contract.

ALL specialist builders import master surfaces & landmark curves from here so every panel,
widebody overfender, bumper, lamp, glass, wing, wheel, and cabin aligns to sub-millimeter precision.
"""
import math
import bmesh
import bpy
import numpy as np
from mathutils import Vector, Matrix
from mathutils.geometry import delaunay_2d_cdt, tessellate_polygon

from . import common
from .common import (
    B, B_pt, HALF_WB, WB, Z_AS, R_BAN, R_VELG, W_BAN_F, W_BAN_R,
    R_ARCH_F, R_ARCH_R, S_FRONT_AXLE, S_REAR_AXLE, JEJAK_D, JEJAK_B,
    CAMBER_F, CAMBER_R, clamp, pchip,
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
    """3D bolt/rivet head (hex, socket-head 'L', or countersunk)."""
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


def jarak_garis(q, P):
    P = np.array(P, float)
    a, b = P[:-1], P[1:]
    ab = b - a
    o = []
    for c in np.array_split(np.atleast_2d(q), len(q) // 4000 + 1):
        t = np.clip(((c[:, None] - a) * ab).sum(2) / np.maximum((ab ** 2).sum(1), 1e-12), 0, 1)
        d = c[:, None] - (a + ab * t[..., None])
        L = np.linalg.norm(d, axis=2)
        i = L.argmin(1)
        k = np.arange(len(c))
        s = np.sign(ab[i, 0] * d[k, i, 1] - ab[i, 1] * d[k, i, 0])
        o.append(np.c_[L[k, i], (i + t[k, i]) / len(a), s])
    return np.vstack(o).T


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
    c.bevel_depth = 0.006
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


# ================================================================ 2. CLASS-A THIN-PLATE SURFACE & PANEL ENGINE
class Medan:
    """Smooth analytical thin-plate spline surface c = f(a, b) through 3D landmarks (x, s, z).
    sumbu: 'S' -> x=f(s,z), 'T' -> z=f(x,s), 'D' -> s=f(x,z) front-facing (-s), 'B' -> s=f(x,z) rear-facing (+s).
    """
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
    """Analytical parametric surface c = func(a, b) with exact finite-diff normals & optional sculptural modifiers."""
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
    """Convert bmesh with vertex layer 'nf' (analytical normals) into a Blender mesh with split custom normals."""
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
        nama,
        bm,
        mat,
        parent=parent,
        local_mat=lokal,
        mirror=cermin,
        solidify=tebal,
        sharp_angle=sudut,
        box_uv_scale=0.0 if uv else 0.0,
    )


# ================================================================ 3. LOCKED GR86 (ZN8) MASTER SURFACES & LANDMARKS
# All coordinates in working space: (x >= 0 right half, s behind front axle, z height above ground).

# -- Key longitudinal profile functions (meters) --
def z_belt(s):
    """GR86 coupe beltline height z(s): low athletic hood -> sweeping door -> muscular rear haunch kick-up."""
    s = np.asarray(s, float)
    sk = [-0.85, -0.55, -0.10, 0.48, 1.10, 1.72, 2.25, 2.65, 3.05, 3.34]
    zk = [0.47,  0.65,  0.76,  0.805, 0.825, 0.858, 0.922, 0.955, 0.942, 0.915]
    return common.pchip(sk, zk, s)


def z_roof_center(s):
    """Centerline profile z(s) from windshield header -> double-bubble roof -> sweeping fastback -> trunk."""
    s = np.asarray(s, float)
    sk = [0.48, 1.07, 1.32, 1.54, 1.82, 2.08, 2.42, 2.79, 3.05, 3.29]
    zk = [0.835, 1.212, 1.256, 1.262, 1.248, 1.210, 1.092, 0.945, 0.940, 0.935]
    return common.pchip(sk, zk, s)


def x_roof_rail(s):
    """Roof cant rail half-width x(s) from A-pillar base to C-pillar rear haunch transition."""
    s = np.asarray(s, float)
    sk = [0.48, 0.78, 1.07, 1.48, 1.90, 2.22, 2.58, 2.82]
    xk = [0.725, 0.635, 0.555, 0.535, 0.525, 0.545, 0.585, 0.625]
    return common.pchip(sk, xk, s)


def z_roof_rail(s):
    """Roof cant rail height z(s) (slightly lower than roof center crown)."""
    s = np.asarray(s, float)
    sk = [0.48, 0.78, 1.07, 1.48, 1.90, 2.22, 2.58, 2.82]
    zk = [0.825, 1.028, 1.182, 1.224, 1.210, 1.148, 1.028, 0.935]
    return common.pchip(sk, zk, s)


def x_sisi_body(s, z):
    """Master Class-A GR86 side body skin x = f(s, z).
    Captures:
    - Taut front fender crown tapering smoothly into low nose
    - Athletic waist tuck along the coupe doors (coke-bottle profile)
    - Dramatic muscular rear haunch swell over the rear axle (signature GR86/FR-S hips!)
    - Smooth inward tumblehome above the beltline into the fastback greenhouse
    - Crisp lower rocker sill undercut
    """
    s = np.asarray(s, float)
    z = np.asarray(z, float)

    # Plan-view max shoulder half-width along length (coke-bottle FR coupe!)
    sk = [-0.88, -0.76, -0.52, -0.20, 0.05, 0.42, 0.95, 1.55, 1.98, 2.38, 2.65, 3.00, 3.24, 3.40]
    xw = [0.520, 0.715, 0.835, 0.872, 0.882, 0.862, 0.842, 0.854, 0.882, 0.902, 0.904, 0.875, 0.810, 0.680]
    x_max = common.pchip(sk, xw, s)

    zb = z_belt(s)
    # Height of widest body hip/shoulder along length
    z_peak = zb - 0.145 + 0.035 * mulus((s - 1.6) / 0.8)

    # Below shoulder: gentle convex belly + crisp lower rocker tuck
    dz_low = np.clip((z_peak - z) / np.maximum(z_peak - 0.11, 0.15), 0.0, 1.2)
    tuck_low = 0.068 * (dz_low ** 2.2)

    # Sculpted GR86 lower door side blade undercut (between axles, z ~ 0.18..0.44)
    in_door = mulus((s - 0.25) / 0.28) * mulus((2.20 - s) / 0.35)
    door_scoop = 0.022 * in_door * np.exp(-((z - 0.32) / 0.13) ** 2)

    # Above shoulder up to beltline: subtle athletic roll-in
    dz_mid = np.clip((z - z_peak) / np.maximum(zb - z_peak, 0.08), 0.0, 1.0)
    roll_shoulder = 0.055 * (dz_mid ** 1.85)

    # Muscular rear haunch bulge around (s=2.48, z=0.78)
    haunch = 0.018 * np.exp(-((s - 2.48) / 0.46) ** 2 - ((z - 0.76) / 0.20) ** 2)

    # Front fender flare ridge around (s=0.0, z=0.62)
    f_ridge = 0.014 * np.exp(-((s - 0.00) / 0.40) ** 2 - ((z - 0.60) / 0.18) ** 2)

    x_lower = x_max - tuck_low - door_scoop - roll_shoulder + haunch + f_ridge

    # Above beltline: tumblehome inward to roof cant rail (A/C pillars & side glass)
    z_rail = z_roof_rail(s)
    x_rail = x_roof_rail(s)
    u_top = np.clip((z - zb) / np.maximum(z_rail - zb, 0.08), 0.0, 1.0)
    # Smooth convex coupe greenhouse tumblehome converging cleanly onto x_roof_rail at u_top=1!
    t_blend = u_top ** 1.08
    x_at_belt = x_max - 0.055 + haunch * 0.7 + f_ridge * 0.4
    x_upper = x_at_belt * (1.0 - t_blend) + x_rail * t_blend + 0.010 * np.sin(u_top * math.pi)

    above = mulus((z - (zb - 0.025)) / 0.055)
    return x_lower * (1.0 - above) + x_upper * above


def z_hood_surface(x, s):
    """Master GR86 Hood & Front Fender Top surface z = f(x, s).
    Iconic GR86 features:
    - Ultra-low sweeping central hood plunging down to the low nose
    - Raised muscular front fender crowns peaking over the front wheels (x ~ 0.62..0.76)
    - Subtle twin character creases running from nose corners back to A-pillars
    """
    ax = np.abs(np.asarray(x, float))
    s = np.asarray(s, float)

    # Centerline hood height from nose tip to cowl
    sk = [-0.88, -0.78, -0.60, -0.35, -0.05, 0.25, 0.52, 0.65]
    zc = [0.430, 0.555, 0.642, 0.708, 0.752, 0.790, 0.832, 0.845]
    z0 = common.pchip(sk, zc, s)

    # Transverse dome: slight crown in center, gentle dip, then iconic raised GR86 front fender humps!
    # Centerline subtly domed, fender peaks around |x|=0.64..0.74 near front axle s=0
    fender_hump_s = np.exp(-((s - 0.02) / 0.52) ** 2)
    fender_hump = 0.044 * fender_hump_s * np.exp(-((ax - 0.66) / 0.19) ** 2)

    # Subtle power-dome center crown along hood
    center_crown = 0.012 * np.exp(-((ax / 0.34) ** 2)) * mulus((s + 0.75) / 0.35) * mulus((0.55 - s) / 0.25)

    # Outer roll-down toward fender edge & nose taper
    w_nose = common.pchip([-0.88, -0.70, -0.35, 0.05, 0.55], [0.54, 0.75, 0.84, 0.86, 0.84], s)
    u = np.clip(ax / np.maximum(w_nose, 0.30), 0.0, 1.25)
    outer_drop = 0.058 * (u ** 2.6)

    # Subtle nose plunge at outer corners
    nose_corner_drop = 0.042 * mulus((-0.45 - s) / 0.38) * (u ** 1.8)

    return z0 + center_crown + fender_hump - outer_drop - nose_corner_drop


def z_roof_surface(x, s):
    """Master GR86 Double-Bubble Roof + Windshield + Fastback Glass surface z = f(x, s)."""
    ax = np.abs(np.asarray(x, float))
    s = np.asarray(s, float)
    zc = z_roof_center(s)
    zr = z_roof_rail(s)
    xr = x_roof_rail(s)

    u = np.clip(ax / np.maximum(xr, 0.30), 0.0, 1.35)
    # Base lateral arch from center to cant rail
    z_base = zc - (zc - zr) * (u ** 2.05)

    # Iconic GR86 double-bubble roof contour (between s=1.12 and s=2.02)
    in_roof = mulus((s - 1.06) / 0.16) * mulus((2.08 - s) / 0.20)
    double_bubble = 0.0085 * in_roof * (np.exp(-((ax - 0.27) / 0.14) ** 2) - 0.55 * np.exp(-(ax / 0.11) ** 2))

    return z_base + double_bubble


def z_trunk_surface(x, s):
    """Master GR86 Rear Decklid / Trunk surface z = f(x, s) (s = 2.75 .. 3.36)."""
    ax = np.abs(np.asarray(x, float))
    s = np.asarray(s, float)
    sk = [2.65, 2.79, 2.98, 3.16, 3.28, 3.36]
    zc = [0.995, 0.946, 0.940, 0.938, 0.932, 0.918]
    z0 = common.pchip(sk, zc, s)
    # Lateral crown down toward quarter panels
    w = common.pchip([2.65, 2.95, 3.25, 3.38], [0.85, 0.84, 0.78, 0.70], s)
    u = np.clip(ax / w, 0.0, 1.2)
    return z0 - 0.032 * (u ** 2.2)


def s_front_fascia(x, z):
    """Master Front Nose / Bumper surface s = f(x, z) (negative s = forward of front axle)."""
    ax = np.abs(np.asarray(x, float))
    z = np.asarray(z, float)
    # Vertical nose profile: aggressive pointed chin/nose peak around z=0.38..0.46, sweeping back toward hood & splitter
    zk = [0.09, 0.16, 0.28, 0.42, 0.52, 0.62, 0.72]
    sc = [-0.845, -0.858, -0.862, -0.860, -0.835, -0.770, -0.660]
    s0 = common.pchip(zk, sc, z)
    # Plan-view wrap back along sides (sharper sports-car wedge!)
    wrap = 0.265 * ((ax / 0.84) ** 2.25)
    # Subtle side air-curtain cheek crease around |x|=0.58, z=0.30
    cheek = -0.016 * np.exp(-((ax - 0.60) / 0.14) ** 2 - ((z - 0.30) / 0.14) ** 2)
    return s0 + wrap + cheek


def s_rear_fascia(x, z):
    """Master Deeply-Sculpted GR86 (ZN8) Rear Tail & Bumper surface s = f(x, z) (positive s > WB).
    Captures the 5 signature GR86 ZN8 rear creases ('lekukan belakang'):
      1. Protruding upper trunk lip overhang (z ~ 0.89..0.92)
      2. Deep concave trunk recess (-65 mm inward at z ~ 0.72..0.84) for garnish & emblem
      3. Bold horizontal bumper deck shelf kicking sharply rearward at z ~ 0.64..0.70
      4. Deep 56 mm trapezoidal license plate cavity (z = 0.34..0.63) framed by angled cheeks
      5. Muscular sculpted outer bumper cheeks + horizontal character crease under taillights
    """
    ax = np.abs(np.asarray(x, float))
    z = np.asarray(z, float)

    # Centerline S-curve profile: diffuser undercut -> muscular bumper belly -> bumper deck shelf ->
    # deep concave trunk recess -> overhanging upper trunk ducktail lip -> roll into decklid!
    zk = [0.11, 0.22, 0.34, 0.48, 0.62, 0.675, 0.715, 0.78, 0.845, 0.895, 0.935, 0.98]
    sc = [3.318, 3.356, 3.394, 3.428, 3.430, 3.412, 3.346, 3.332, 3.342, 3.368, 3.344, 3.272]
    s0 = common.pchip(zk, sc, z)

    # Organic sports-car plan-view wrap sweeping roundly into SISI rear quarters
    wrap = 0.248 * ((ax / 0.84) ** 2.15)

    # 1) Deep 56 mm Trapezoidal License Plate Cavity (wider at top w=0.295, tapering cleanly to w=0.232 at bottom!)
    t_z = np.clip((z - 0.34) / (0.63 - 0.34), 0.0, 1.0)
    w_cav = 0.232 + 0.063 * t_z
    in_x = mulus((w_cav - ax) / 0.056)
    in_z = mulus((z - 0.325) / 0.044) * mulus((0.645 - z) / 0.040)
    plate_recess = -0.054 * in_x * in_z

    # 2) Muscular sculpted outer bumper cheeks below taillights (|x|=0.44..0.76, z=0.40..0.68)
    cheek_full = 0.022 * np.exp(-((ax - 0.58) / 0.19) ** 2 - ((z - 0.56) / 0.14) ** 2)

    # 3) Crisp horizontal bumper deck shoulder ridge at z ~ 0.655 wrapping cleanly under taillights
    shelf_ridge = 0.014 * np.exp(-((z - 0.652) / 0.032) ** 2) * mulus((0.80 - ax) / 0.10)

    # 4) Subtle concave trunk center scallop (deepens trunk recess between taillights |x| < 0.44)
    trunk_cup = -0.014 * mulus((0.46 - ax) / 0.06) * np.exp(-((z - 0.785) / 0.065) ** 2)

    return s0 - wrap + plate_recess + cheek_full + shelf_ridge + trunk_cup


# Instantiate locked Master Fields (imported directly by all 5 specialist agents!)
SISI = MedanFunc("S", x_sisi_body)
KAPM = MedanFunc("T", z_hood_surface)
ATAP = MedanFunc("T", z_roof_surface)
BAGASI_M = MedanFunc("T", z_trunk_surface)
DEPAN_M = MedanFunc("D", s_front_fascia)
BELAKANG_M = MedanFunc("B", s_rear_fascia)


# ================================================================ 4. LOCKED LANDMARK CURVES & BOUNDING CONTRACTS
def arch_curve_sz(s_center, z_center, radius, z_low=0.115, n=28):
    """Return 2D (s, z) wheel-arch cutout arc from front bottom to rear bottom (counter-clockwise in s-z)."""
    dz = clamp((z_low - z_center) / radius, -0.95, 0.0)
    a0 = math.asin(dz)
    ang = np.linspace(math.pi - a0, a0, n)  # front -> top -> rear
    return [(s_center + math.cos(a) * radius, z_center + math.sin(a) * radius) for a in ang]


ARCH_F_SZ = arch_curve_sz(S_FRONT_AXLE, Z_AS, R_ARCH_F, z_low=0.112, n=28)
ARCH_R_SZ = arch_curve_sz(S_REAR_AXLE, Z_AS, R_ARCH_R, z_low=0.115, n=28)

# Door shut lines in (s, z)
DOOR_FRONT_SZ = [
    (0.470, 0.806),
    (0.458, 0.650),
    (0.445, 0.450),
    (0.432, 0.250),
    (0.425, 0.118),
]
DOOR_REAR_SZ = [
    (1.735, 0.862),
    (1.720, 0.680),
    (1.695, 0.460),
    (1.668, 0.260),
    (1.650, 0.118),
]

# Hood side seam in (x, s) (right side, mirrored to left)
HOOD_EDGE_XS = [
    (0.000, -0.785),
    (0.240, -0.770),
    (0.455, -0.730),
    (0.575, -0.650),
    (0.640, -0.420),
    (0.685, -0.100),
    (0.715, 0.220),
    (0.720, 0.475),
]

# Side window daylight opening (DLO) in (s, z)
DLO_DOOR_SZ = [
    (0.555, 0.822),
    (0.840, 1.015),
    (1.095, 1.158),
    (1.460, 1.196),
    (1.715, 1.182),
    (1.715, 0.876),
    (1.120, 0.842),
    (0.555, 0.822),
]

DLO_QUARTER_SZ = [
    (1.748, 0.878),
    (1.748, 1.180),
    (1.980, 1.152),
    (2.190, 1.078),
    (2.355, 0.992),
    (2.365, 0.945),
    (2.080, 0.910),
    (1.748, 0.878),
]

# Headlamp & Taillamp canonical opening coordinates (right half, mirrored)
# Anchored to real GR86 (ZN8) photogrammetric proportions (hlI ~ 0.452,-0.705,0.573 -> hlO ~ 0.765,-0.285,0.706)
HEADLAMP_SPEC = {
    "x_in": 0.455,
    "x_out": 0.805,
    "s_front": -0.732,
    "s_back": -0.282,
    "z_low": 0.502,
    "z_high": 0.706,
}

TAILLAMP_SPEC = {
    "x_in": 0.412,
    "x_out": 0.840,
    "s_front": 2.985,
    "s_back": 3.365,
    "z_low": 0.700,
    "z_high": 0.860,
}


def headlamp_boundary_curves():
    """SINGLE SOURCE OF TRUTH for sleek GR86 (ZN8) wedge headlamp pocket boundary (c_low, c_high) in (x, s, z).
    Consumed identically by BOTH bodi.py (Spatbor_Depan, Spatbor_Atas, Alis_Lampu_Depan) and lampu.py
    (Lampu_Depan_Lensa, Frit, Housing) so there is ZERO gap and ZERO poke-through spike!
    """
    _sc = lambda v: float(np.asarray(v, float).ravel()[0])
    s_tip = -0.282
    z_tip = _sc(z_belt(s_tip)) - 0.024  # sleek tapered fender tip (~0.706 m, matching real GR86 ZN8!)
    x_tip = _sc(SISI.f([[s_tip, z_tip]]))

    # Lower front bumper brow -> swept outer fender notch up to sharp rear-outer tip (x_tip, s_tip, z_tip)
    low_ctrl = [
        (0.456, _sc(DEPAN_M.f([[0.456, 0.530]])), 0.530),
        (0.540, _sc(DEPAN_M.f([[0.540, 0.506]])), 0.506),
        (0.675, _sc(DEPAN_M.f([[0.675, 0.506]])), 0.506),
        (_sc(SISI.f([[-0.585, 0.514]])), -0.585, 0.514),
        (_sc(SISI.f([[-0.485, 0.545]])), -0.485, 0.545),
        (_sc(SISI.f([[-0.388, 0.592]])), -0.388, 0.592),
        (_sc(SISI.f([[-0.318, 0.648]])), -0.318, 0.648),
        (x_tip, s_tip, z_tip),
    ]
    # Upper/inner hood seam along KAPM -> tight diagonal rear brow on fender crown to exact SAME (x_tip, s_tip, z_tip)
    high_ctrl = [
        (0.456, -0.730, _sc(KAPM.f([[0.456, -0.730]]))),
        (0.525, -0.686, _sc(KAPM.f([[0.525, -0.686]]))),
        (0.578, -0.644, _sc(KAPM.f([[0.578, -0.644]]))),
        (0.612, -0.530, _sc(KAPM.f([[0.612, -0.530]]))),
        (0.640, -0.420, _sc(KAPM.f([[0.640, -0.420]]))),
        (0.692, -0.352, _sc(KAPM.f([[0.640, -0.352]])) + 0.008),
        (0.752, -0.308, z_tip + 0.002),
        (x_tip, s_tip, z_tip),
    ]
    c_low = np.array([tuple(p) for p in catmull(low_ctrl, n=10)], float)
    c_high = np.array([tuple(p) for p in catmull(high_ctrl, n=10)], float)
    return c_low, c_high

# Wing mount & exhaust canonical positions
WING_SPEC = {
    "mount_x": 0.340,
    "mount_s_front": 2.980,
    "mount_s_rear": 3.190,
    "blade_span_half": 0.835,
    "blade_s_le": 3.210,
    "blade_chord": 0.265,
    "blade_z": 1.220,
}

EXHAUST_SPEC = {
    "x_positions": (0.485, 0.600),
    "z_center": 0.198,
    "s_start": 3.240,
    "s_tip": 3.438,
    "tip_radius": 0.046,
}

# Interior cabin bounding contract (keeps every interior part cleanly inside the shell)
CABIN_SPEC = {
    "floor_z": 0.205,
    "roof_inner_z": 1.215,
    "firewall_s": 0.540,
    "rear_bulkhead_s": 2.280,
    "half_width_inner": 0.695,
    "driver_x": 0.355,     # RHD (JDM/Indonesia GR86!) or switchable; driver on +X right side!
    "passenger_x": -0.355,
    "seat_hip_s": 1.480,
    "seat_hip_z": 0.320,
    "dash_s": 0.760,
    "dash_z": 0.790,
}
