"""
Manusia polos: a smooth, featureless adult mannequin (no face, clothes or anatomical detail).

The body is described as a signed distance field (lofted torso/limbs + round cones, smooth-blended),
polygonised with surface nets, then retopologised to an all-quad mesh with QuadriFlow.

Usage:
    blender --background --factory-startup --python build_manusia_polos.py -- [out_dir] [--voxel 0.003] [--faces 14000]

Contract: 1 unit = 1 m, feet at Z = 0, origin between the feet, faces -Y in Blender (+Z in glTF/Three.js).
Internally the tables below use +Y as front; the mesh is turned 180 degrees at the end.
"""

import argparse
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
HEIGHT = 1.75
MARGIN = 0.07  # how far around a primitive its distance is evaluated


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir", nargs="?", default=HERE)
    ap.add_argument("--voxel", type=float, default=0.003)
    ap.add_argument("--faces", type=int, default=14000)
    ap.add_argument("--no-retopo", action="store_true", help="skip QuadriFlow for quick shape checks")
    return ap.parse_args(argv)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def smooth_table(ts, vals, t):
    """Monotone cubic (PCHIP) interpolation of table columns, so profiles never overshoot."""
    ts, vals = np.asarray(ts, float), np.asarray(vals, float)
    h = np.diff(ts)
    d = np.diff(vals) / h
    m = np.zeros_like(vals)
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(ts) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    t = np.clip(t, ts[0], ts[-1])
    i = np.clip(np.searchsorted(ts, t) - 1, 0, len(ts) - 2)
    s = (t - ts[i]) / h[i]
    s2, s3 = s * s, s * s * s
    return ((2 * s3 - 3 * s2 + 1) * vals[i] + (s3 - 2 * s2 + s) * h[i] * m[i]
            + (-2 * s3 + 3 * s2) * vals[i + 1] + (s3 - s2) * h[i] * m[i + 1])


# --- primitives: each returns (fn(P) -> distance, bbox_min, bbox_max) ---------------------------

def loft(a, b, front, rows, n=2.0):
    """Tube from a to b. rows: (t 0..1, side offset, front offset, r_side, r_front, r_back)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    length = np.linalg.norm(b - a)
    ax = (b - a) / length
    v = np.asarray(front, float)
    v = unit(v - ax * (v @ ax))
    u = np.cross(v, ax)
    rows = np.asarray(rows, float)
    ts = rows[:, 0] * length
    grid = np.linspace(ts[0], ts[-1], 256)
    cols = [smooth_table(ts, rows[:, c], grid) for c in range(1, 6)]

    def fn(p):
        q = p - a
        t = q @ ax
        cu, cv, ru, rf, rb = (np.interp(t, grid, c) for c in cols)
        du, dv = q @ u - cu, q @ v - cv
        rv = np.where(dv > 0, rf, rb)
        rho = np.sqrt(du * du + dv * dv) + 1e-6
        k0 = ((np.abs(du) / ru) ** n + (np.abs(dv) / rv) ** n) ** (1 / n) + 1e-9
        d = rho - rho / k0
        dt = np.maximum(ts[0] - t, t - ts[-1])
        return np.minimum(np.maximum(d, dt), 0) + np.hypot(np.maximum(d, 0), np.maximum(dt, 0))

    r = rows[:, 3:].max() + np.abs(rows[:, 1:3]).max()
    return fn, np.minimum(a, b) - r, np.maximum(a, b) + r


def cone(a, b, ra, rb):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ab = b - a

    def fn(p):
        q = p - a
        h = np.clip(q @ ab / (ab @ ab), 0, 1)
        return np.linalg.norm(q - h[..., None] * ab, axis=-1) - (ra + (rb - ra) * h)

    r = max(ra, rb)
    return fn, np.minimum(a, b) - r, np.maximum(a, b) + r


def ellipsoid(c, r):
    c, r = np.asarray(c, float), np.asarray(r, float)

    def fn(p):
        q = p - c
        k0 = np.linalg.norm(q / r, axis=-1)
        k1 = np.linalg.norm(q / (r * r), axis=-1) + 1e-9
        return k0 * (k0 - 1) / k1

    return fn, c - r, c + r


# --- body description (metres, x >= 0 side, +Y front) -------------------------------------------

def body_parts():
    """List of (primitive, blend radius). Applied in order with a smooth union."""
    parts = []

    # Torso: z, front offset, half width, front depth, back depth
    torso = [
        (0.800, 0.000, 0.030, 0.022, 0.030),
        (0.835, 0.000, 0.095, 0.060, 0.075),
        (0.870, 0.000, 0.150, 0.088, 0.105),
        (0.920, 0.000, 0.164, 0.098, 0.112),
        (0.980, 0.002, 0.158, 0.100, 0.106),
        (1.040, 0.006, 0.145, 0.097, 0.092),
        (1.100, 0.008, 0.135, 0.095, 0.086),
        (1.170, 0.005, 0.140, 0.101, 0.092),
        (1.240, 0.000, 0.152, 0.110, 0.103),
        (1.310, -0.005, 0.160, 0.110, 0.108),
        (1.370, -0.012, 0.153, 0.090, 0.100),
        (1.410, -0.018, 0.125, 0.068, 0.084),
        (1.450, -0.022, 0.066, 0.048, 0.060),
        (1.475, -0.022, 0.035, 0.030, 0.038),
    ]
    z0, z1 = torso[0][0], torso[-1][0]
    rows = [((z - z0) / (z1 - z0), 0, cy, w, f, b) for z, cy, w, f, b in torso]
    parts.append((loft((0, 0, z0), (0, 0, z1), (0, 1, 0), rows, n=2.3), 0.0))
    parts.append((ellipsoid((0, 0.036, 1.315), (0.148, 0.068, 0.078)), 0.050))   # chest plane
    for x in (-0.074, 0.074):  # both sides, so the blend is smooth across the centre line
        parts.append((ellipsoid((x, -0.060, 0.900), (0.082, 0.064, 0.085)), 0.050))  # glute mass

    # Neck, trapezius, head
    parts.append((loft((0, -0.028, 1.410), (0, 0.004, 1.590), (0, 1, 0), [
        (0.0, 0, 0, 0.062, 0.056, 0.060), (0.35, 0, 0, 0.053, 0.053, 0.056),
        (0.7, 0, 0, 0.050, 0.051, 0.054), (1.0, 0, 0, 0.046, 0.046, 0.050)]), 0.055))
    parts.append((cone((0.026, -0.032, 1.472), (0.168, -0.018, 1.396), 0.028, 0.038), 0.055))
    parts.append((ellipsoid((0, -0.004, 1.655), (0.076, 0.096, 0.095)), 0.018))      # cranium
    parts.append((ellipsoid((0, 0.034, 1.605), (0.060, 0.060, 0.087)), 0.030))       # face / jaw

    # Arm (relaxed A-pose, about 40 degrees)
    shoulder = np.array((0.180, -0.016, 1.388))
    elbow = shoulder + 0.285 * unit((0.640, 0.00, -0.768))
    fore = unit((0.590, 0.15, -0.793))
    wrist = elbow + 0.250 * fore
    parts.append((ellipsoid(shoulder + (0.004, 0, -0.012), (0.052, 0.056, 0.060)), 0.050))
    # One continuous tube shoulder -> wrist; the elbow bend is a centreline offset, so no seam ring.
    ax = unit(wrist - shoulder)
    span = np.linalg.norm(wrist - shoulder)
    fv = unit(np.array((0, 1, 0)) - ax * ax[1])
    fu = np.cross(fv, ax)
    te = (elbow - shoulder) @ ax / span
    bend = (elbow - shoulder) - te * span * ax
    rows = []
    for t, ru, rf, rb in ((0.00, 0.044, 0.048, 0.048), (0.14, 0.046, 0.050, 0.049), (0.30, 0.042, 0.046, 0.045),
                          (0.45, 0.037, 0.039, 0.039), (0.54, 0.036, 0.037, 0.037), (0.64, 0.037, 0.040, 0.039),
                          (0.77, 0.032, 0.035, 0.035), (0.90, 0.024, 0.029, 0.029), (1.00, 0.020, 0.027, 0.026),
                          (1.05, 0.012, 0.018, 0.018)):
        w = max(0.0, min(t / te, (1 - t) / (1 - te)))
        rows.append((t, w * (bend @ fu), w * (bend @ fv), ru, rf, rb))
    parts.append((loft(shoulder, wrist, fv, rows), 0.030))

    # Hand: v = across the knuckles (index side is front), palm_n = towards the thigh
    v = unit(np.array((0, 1, 0)) - fore * fore[1])
    palm_n = np.cross(v, fore)
    if palm_n[0] > 0:
        palm_n = -palm_n
    palm_end = wrist + 0.095 * fore
    parts.append((loft(wrist - 0.005 * fore, palm_end, v, [
        (0.00, 0, 0, 0.013, 0.018, 0.018), (0.12, 0, 0, 0.018, 0.026, 0.025), (0.35, 0, 0, 0.017, 0.034, 0.033),
        (0.75, 0, 0, 0.015, 0.041, 0.038), (1.00, 0, 0, 0.011, 0.038, 0.036)], n=2.4), 0.014))
    for off, length, spread, r in ((0.031, 0.072, 0.10, 0.0092), (0.0105, 0.081, 0.03, 0.0095),
                                   (-0.0105, 0.075, -0.04, 0.0092), (-0.030, 0.058, -0.12, 0.0082)):
        base = palm_end + off * v - 0.012 * fore
        d1 = unit(fore + spread * v + 0.10 * palm_n)
        d2 = unit(fore + spread * v + 0.32 * palm_n)
        d3 = unit(fore + spread * v + 0.50 * palm_n)
        p1 = base + (0.012 + 0.45 * length) * d1
        p2 = p1 + 0.30 * length * d2
        p3 = p2 + 0.25 * length * d3
        parts.append((cone(base, p1, r * 1.05, r * 0.95), 0.005))
        parts.append((cone(p1, p2, r * 0.95, r * 0.88), 0.0))
        parts.append((cone(p2, p3, r * 0.88, r * 0.76), 0.0))
    t0 = wrist + 0.022 * fore + 0.020 * v + 0.004 * palm_n
    t1 = t0 + 0.040 * unit(0.75 * fore + 0.75 * v + 0.30 * palm_n)
    t2 = t1 + 0.030 * unit(0.95 * fore + 0.50 * v + 0.25 * palm_n)
    t3 = t2 + 0.022 * unit(1.00 * fore + 0.25 * v + 0.25 * palm_n)
    parts.append((cone(t0, t1, 0.0155, 0.0115), 0.012))
    parts.append((cone(t1, t2, 0.0115, 0.0105), 0.0))
    parts.append((cone(t2, t3, 0.0105, 0.0085), 0.0))

    # Leg
    # One continuous tube hip -> ankle: z, centre x, centre y, half width, front, back
    leg = [
        (1.000, 0.080, 0.000, 0.030, 0.040, 0.045),
        (0.950, 0.086, 0.000, 0.062, 0.070, 0.080),
        (0.890, 0.090, 0.000, 0.078, 0.086, 0.096),
        (0.810, 0.090, 0.000, 0.077, 0.087, 0.091),
        (0.700, 0.093, 0.002, 0.071, 0.081, 0.079),
        (0.600, 0.098, 0.004, 0.061, 0.069, 0.066),
        (0.530, 0.099, 0.004, 0.053, 0.060, 0.056),
        (0.480, 0.100, 0.004, 0.050, 0.056, 0.052),
        (0.430, 0.101, 0.002, 0.049, 0.049, 0.057),
        (0.355, 0.103, -0.002, 0.052, 0.045, 0.067),
        (0.270, 0.105, -0.007, 0.045, 0.041, 0.057),
        (0.175, 0.107, -0.013, 0.035, 0.036, 0.042),
        (0.110, 0.108, -0.016, 0.032, 0.035, 0.038),
        (0.060, 0.108, -0.018, 0.029, 0.034, 0.034),
        (0.035, 0.108, -0.018, 0.018, 0.022, 0.022),
    ]
    z0, z1 = leg[0][0], leg[-1][0]
    # going down with +Y as front, the side axis is cross(+Y, -Z) = -X
    rows = [((z0 - z) / (z0 - z1), -cx, cy, w, f, b) for z, cx, cy, w, f, b in leg]
    parts.append((loft((0, 0, z0), (0, 0, z1), (0, 1, 0), rows), 0.035))
    # Foot, heel to toe. "front" is up here; the sole is cut flat at z = 0 afterwards.
    toe_dir = unit((0.13, 1, 0))
    heel = np.array((0.108, -0.018, 0.022)) - 0.062 * toe_dir
    parts.append((loft(heel, heel + 0.250 * toe_dir, (0, 0, 1), [
        (0.00, 0, 0, 0.010, 0.008, 0.012), (0.04, 0, 0, 0.024, 0.026, 0.028), (0.12, 0, 0, 0.032, 0.040, 0.034),
        (0.28, 0, 0, 0.034, 0.056, 0.036), (0.50, 0, 0, 0.037, 0.038, 0.036), (0.70, 0.002, 0, 0.044, 0.022, 0.036),
        (0.84, 0.002, 0, 0.043, 0.016, 0.035), (0.91, 0.001, 0, 0.038, 0.014, 0.034), (0.96, 0, 0, 0.029, 0.011, 0.030),
        (0.985, 0, 0, 0.019, 0.008, 0.024), (1.00, 0, 0, 0.007, 0.003, 0.012)],
        n=2.2), 0.025))
    return parts


def evaluate(voxel):
    """Distance field on the x >= 0 half, mirrored to a full symmetric volume."""
    lo = np.array((voxel * 0.5, -0.20, -4 * voxel))
    hi = np.array((0.66, 0.26, HEIGHT + 0.02))
    axes = [np.arange(l, h, voxel) for l, h in zip(lo, hi)]
    field = np.full([len(a) for a in axes], MARGIN, dtype=np.float32)
    for (fn, bmin, bmax), k in body_parts():
        sl = tuple(slice(np.searchsorted(a, bmin[i] - MARGIN), np.searchsorted(a, bmax[i] + MARGIN))
                   for i, a in enumerate(axes))
        g = np.stack(np.meshgrid(*(a[s] for a, s in zip(axes, sl)), indexing="ij"), axis=-1)
        d = np.minimum(fn(g), MARGIN).astype(np.float32)
        cur = field[sl]
        if k > 0:
            h = np.maximum(k - np.abs(cur - d), 0) / k
            field[sl] = np.minimum(cur, d) - h * h * k * 0.25
        else:
            field[sl] = np.minimum(cur, d)
    z = axes[2][None, None, :]
    field = np.maximum(field, -z).astype(np.float32)  # flat sole
    full = np.concatenate([field[::-1], field], axis=0)
    return full, np.array((-axes[0][-1], axes[1][0], axes[2][0]))


def remove_checkerboards(f):
    """Fill grid faces whose inside corners touch only diagonally; they would give 4-sided edges."""
    total = 0
    while True:
        s, fill = f < 0, np.zeros(f.shape, bool)
        for a, b in ((0, 1), (0, 2), (1, 2)):
            lo = lambda ax: tuple(slice(None, -1) if i == ax else slice(None) for i in range(3))
            hi = lambda ax: tuple(slice(1, None) if i == ax else slice(None) for i in range(3))
            c00, c10 = s[lo(a)][lo(b)], s[hi(a)][lo(b)]
            c01, c11 = s[lo(a)][hi(b)], s[hi(a)][hi(b)]
            bad = (c00 == c11) & (c10 == c01) & (c00 != c10)
            for side_a, side_b in ((lo, lo), (hi, lo), (lo, hi), (hi, hi)):
                fill[side_a(a)][side_b(b)] |= bad
        fill &= ~s
        if not fill.any():
            return total
        total += int(fill.sum())
        f[fill] = -1e-4


def surface_nets(f, origin, voxel):
    """Naive surface nets: one vertex per sign-changing cell, one quad per crossing edge."""
    s = f < 0
    corner = lambda a, i, j, k: a[i:a.shape[0] - 1 + i, j:a.shape[1] - 1 + j, k:a.shape[2] - 1 + k]
    count = sum(corner(s, i, j, k).astype(np.int8) for i in (0, 1) for j in (0, 1) for k in (0, 1))
    cells = np.argwhere((count > 0) & (count < 8))
    index = np.full(count.shape, -1, dtype=np.int32)
    index[tuple(cells.T)] = np.arange(len(cells))
    acc, n = np.zeros((len(cells), 3)), np.zeros(len(cells))
    for ax in range(3):
        o1, o2 = [a for a in range(3) if a != ax]
        for i in (0, 1):
            for j in (0, 1):
                off = np.zeros(3, int)
                off[o1], off[o2] = i, j
                c0 = cells + off
                c1 = c0.copy()
                c1[:, ax] += 1
                a, b = f[tuple(c0.T)], f[tuple(c1.T)]
                hit = (a < 0) != (b < 0)
                pos = off + np.zeros((len(cells), 3))
                pos[:, ax] = np.where(hit, a / np.where(hit, a - b, 1), 0)
                acc[hit] += pos[hit]
                n += hit
    verts = origin + voxel * (cells + acc / n[:, None])

    quads = []
    for ax in range(3):
        o1, o2 = (ax + 1) % 3, (ax + 2) % 3
        lo = np.take(s, range(s.shape[ax] - 1), axis=ax)
        hi = np.take(s, range(1, s.shape[ax]), axis=ax)
        for inside_first in (True, False):
            e = np.argwhere((lo & ~hi) if inside_first else (~lo & hi))
            ring = []
            for d1, d2 in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
                c = e.copy()
                c[:, o1] += d1
                c[:, o2] += d2
                ring.append(index[tuple(c.T)])
            q = np.stack(ring, axis=1)
            quads.append(q if inside_first else q[:, ::-1])
    return verts, np.concatenate(quads)


def new_object(name, verts, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts.tolist(), [], faces.tolist())
    me.validate()
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def activate(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def apply_modifier(ob, kind, **props):
    m = ob.modifiers.new(kind, kind)
    for key, val in props.items():
        setattr(m, key, val)
    activate(ob)
    bpy.ops.object.modifier_apply(modifier=m.name)


def coords(ob):
    a = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def keep_half(ob):
    """Drop x < 0. The surface-nets mesh is symmetric, so this leaves a clean quad border on x = 0."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().x < 0], context="FACES")
    bm.to_mesh(ob.data)
    bm.free()


def mirror(ob):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for v in bm.verts:
        if v.is_boundary:
            v.co.x = 0
    bm.to_mesh(ob.data)
    bm.free()
    apply_modifier(ob, "MIRROR", use_clip=True, merge_threshold=1e-5)


def check(ob):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bad = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    seen, islands = set(), 0
    for v in bm.verts:
        if v.index in seen:
            continue
        islands += 1
        stack = [v]
        seen.add(v.index)
        while stack:
            for e in stack.pop().link_edges:
                for w in e.verts:
                    if w.index not in seen:
                        seen.add(w.index)
                        stack.append(w)
    sides = {}
    for f in bm.faces:
        sides[len(f.verts)] = sides.get(len(f.verts), 0) + 1
    volume = bm.calc_volume(signed=True)
    bm.free()
    co = coords(ob)
    key = lambda a: set(map(tuple, np.round(a, 4) + 0.0))
    unmatched = len(key(co) - key(co * (-1, 1, 1)))
    print(f"CHECK verts={len(co)} faces_by_sides={sides} non_manifold_edges={bad} islands={islands} "
          f"asymmetric_verts={unmatched} volume_l={volume * 1000:.1f}")
    print("CHECK min", co.min(0).round(4), "max", co.max(0).round(4))


def main():
    args = parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    field, origin = evaluate(args.voxel)
    print("checkerboard cells filled:", remove_checkerboards(field))
    verts, quads = surface_nets(field, origin, args.voxel)
    print(f"surface nets: {len(verts)} verts, {len(quads)} quads")
    hi = new_object("hi", verts, quads)
    apply_modifier(hi, "SMOOTH", factor=0.5, iterations=6)

    body = hi.copy()
    body.data = hi.data.copy()
    body.name = body.data.name = "Manusia_Polos"
    bpy.context.collection.objects.link(body)
    if not args.no_retopo:
        # Remesh one half and mirror it: exactly symmetric and all quads.
        keep_half(body)
        activate(body)
        res = bpy.ops.object.quadriflow_remesh(mode="FACES", target_faces=args.faces // 2, use_mesh_symmetry=False,
                                               use_preserve_sharp=False, use_preserve_boundary=True, seed=1)
        if res != {"FINISHED"}:
            raise SystemExit(f"QuadriFlow failed: {res}")
        print("quadriflow faces:", len(body.data.polygons))
        apply_modifier(body, "SHRINKWRAP", target=hi, wrap_method="NEAREST_SURFACEPOINT")
        mirror(body)
    bpy.data.objects.remove(hi)

    # Exact height and ground contact, then turn to face -Y.
    co = coords(body)
    co[:, 2] = (co[:, 2] - co[:, 2].min()) * HEIGHT / np.ptp(co[:, 2])
    co[:, :2] *= -1
    body.data.vertices.foreach_set("co", co.ravel())
    body.data.update()
    for p in body.data.polygons:
        p.use_smooth = True

    mat = bpy.data.materials.new("Polos_Abu")
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.60, 0.58, 0.55, 1)
    bsdf.inputs["Roughness"].default_value = 0.6
    body.data.materials.clear()
    body.data.materials.append(mat)

    check(body)
    activate(body)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(args.out_dir, "manusia_polos.blend"))
    bpy.ops.export_scene.gltf(filepath=os.path.join(args.out_dir, "manusia_polos.glb"),
                              export_format="GLB", export_yup=True, use_selection=True)


main()
