"""Bespoke zero-font 3D sculptural typography engine for 'Makasih Tuhan — The Dealer's Snap'.

Three procedural fabrication modes (zero external font files):
1. sculpt_clay(...)    : Hand-authored M/L/Q Bezier glyphs + casino suit counters -> exact 2D SDF
                         -> 3D OpenVDB rounded-pillow clay mesh with optional dent, groove & cracks.
2. build_plaque(...)   : Marching-squares zero-self-intersection offset contours -> crisp beveled
                         architectural casino-plaque monoliths & recessed inlay trim.
3. build_brush_word(...) : Catmull-Rom variable-width calligraphic strokes compiled into a STATIC
                         fixed-topology tube mesh with a 'RevealUV' attribute (uv.x in [0, 1]) so
                         Cycles shader reveal preserves 100% true motion blur with zero BVH rebuilds.
"""
import math
import bpy
import bmesh
import numpy as np
import openvdb as vdb
from mathutils import Vector

# Hand-authored display uppercase glyphs: (advance_width, SVG-like M/L/Q path, optional counter (cx, cy, r))
GLYPHS = {
    'T': (0.76,
          "M -0.04 0.70 Q -0.01 0.88 0.01 1.02 Q 0.38 0.96 0.75 1.03 "
          "Q 0.78 0.88 0.79 0.69 Q 0.65 0.74 0.53 0.74 Q 0.51 0.36 0.57 0.00 "
          "Q 0.38 0.04 0.19 0.00 Q 0.25 0.36 0.23 0.74 Q 0.10 0.74 -0.04 0.70 Z",
          None),
    'A': (0.86,
          "M -0.04 0.00 Q 0.12 0.50 0.21 1.00 Q 0.43 1.04 0.65 1.00 "
          "Q 0.74 0.50 0.90 0.00 Q 0.72 -0.03 0.57 0.00 Q 0.55 0.11 0.52 0.21 "
          "Q 0.43 0.18 0.34 0.21 Q 0.31 0.11 0.29 0.00 Q 0.14 -0.03 -0.04 0.00 Z",
          (0.43, 0.54, 0.135)),
    'R': (0.86,
          "M 0.00 0.00 Q 0.05 0.50 0.00 1.00 Q 0.28 1.03 0.52 1.01 "
          "Q 0.85 0.97 0.84 0.69 Q 0.83 0.49 0.66 0.42 Q 0.76 0.22 0.91 0.00 "
          "Q 0.73 -0.03 0.57 0.00 Q 0.48 0.19 0.37 0.32 Q 0.33 0.16 0.35 0.00 "
          "Q 0.17 -0.03 0.00 0.00 Z",
          (0.47, 0.71, 0.118)),
    'U': (0.82,
          "M -0.02 1.00 Q 0.04 0.60 0.00 0.34 Q 0.00 -0.04 0.41 -0.03 "
          "Q 0.82 -0.04 0.82 0.34 Q 0.78 0.60 0.84 1.00 Q 0.68 1.03 0.52 1.00 "
          "Q 0.56 0.62 0.53 0.36 Q 0.51 0.22 0.41 0.22 Q 0.31 0.22 0.29 0.36 "
          "Q 0.26 0.62 0.30 1.00 Q 0.14 1.03 -0.02 1.00 Z",
          None),
    'H': (0.84,
          "M -0.02 0.00 Q 0.04 0.50 -0.02 1.00 Q 0.15 1.03 0.32 1.00 "
          "Q 0.28 0.80 0.29 0.64 Q 0.42 0.61 0.55 0.64 Q 0.56 0.80 0.52 1.00 "
          "Q 0.69 1.03 0.86 1.00 Q 0.80 0.50 0.86 0.00 Q 0.69 -0.03 0.52 0.00 "
          "Q 0.56 0.20 0.55 0.36 Q 0.42 0.33 0.29 0.36 Q 0.28 0.20 0.32 0.00 "
          "Q 0.15 -0.03 -0.02 0.00 Z",
          None),
    'N': (0.86,
          "M -0.02 0.00 Q 0.04 0.50 -0.02 1.00 Q 0.14 1.03 0.30 1.00 "
          "Q 0.43 0.77 0.56 0.55 Q 0.57 0.78 0.54 1.00 Q 0.70 1.03 0.88 1.00 "
          "Q 0.82 0.50 0.88 0.00 Q 0.72 -0.03 0.56 0.00 Q 0.43 0.23 0.30 0.45 "
          "Q 0.29 0.22 0.32 0.00 Q 0.15 -0.03 -0.02 0.00 Z",
          None),
    'G': (0.86,
          "M 0.81 0.90 Q 0.64 1.04 0.43 1.03 Q -0.02 1.00 -0.02 0.50 "
          "Q -0.02 -0.03 0.43 -0.03 Q 0.70 -0.03 0.86 0.10 Q 0.81 0.32 0.86 0.56 "
          "Q 0.64 0.60 0.42 0.55 Q 0.44 0.44 0.42 0.33 Q 0.50 0.35 0.58 0.34 "
          "Q 0.58 0.27 0.56 0.23 Q 0.50 0.19 0.43 0.20 Q 0.27 0.22 0.27 0.50 "
          "Q 0.27 0.79 0.45 0.80 Q 0.58 0.80 0.67 0.66 Q 0.76 0.78 0.81 0.90 Z",
          None),
    'S': (0.76,
          "M 0.75 0.94 Q 0.57 1.04 0.39 1.03 Q 0.00 1.00 0.01 0.70 "
          "Q 0.03 0.49 0.31 0.41 Q 0.48 0.36 0.47 0.29 Q 0.46 0.21 0.35 0.21 "
          "Q 0.18 0.22 0.07 0.36 Q 0.00 0.18 -0.03 0.05 Q 0.17 -0.04 0.37 -0.03 "
          "Q 0.78 0.00 0.77 0.33 Q 0.76 0.54 0.47 0.62 Q 0.31 0.67 0.32 0.73 "
          "Q 0.33 0.80 0.43 0.79 Q 0.55 0.78 0.63 0.66 Q 0.73 0.79 0.75 0.94 Z",
          None),
    'P': (0.80,
          "M 0.00 0.00 Q 0.05 0.50 0.00 1.00 Q 0.28 1.03 0.50 1.01 "
          "Q 0.82 0.98 0.81 0.68 Q 0.80 0.40 0.48 0.37 Q 0.36 0.36 0.32 0.38 "
          "Q 0.30 0.19 0.34 0.00 Q 0.17 -0.03 0.00 0.00 Z",
          (0.45, 0.70, 0.115)),
    'E': (0.76,
          "M -0.02 0.00 Q 0.04 0.50 -0.02 1.00 Q 0.38 1.04 0.76 0.99 "
          "Q 0.79 0.86 0.75 0.73 Q 0.54 0.76 0.31 0.75 Q 0.30 0.68 0.31 0.62 "
          "Q 0.50 0.64 0.67 0.61 Q 0.70 0.51 0.67 0.40 Q 0.50 0.42 0.31 0.40 "
          "Q 0.30 0.33 0.31 0.26 Q 0.54 0.25 0.76 0.28 Q 0.80 0.14 0.77 0.00 "
          "Q 0.38 -0.04 -0.02 0.00 Z",
          None),
    'L': (0.72,
          "M -0.02 0.00 Q 0.04 0.50 -0.02 1.00 Q 0.15 1.03 0.32 1.00 "
          "Q 0.28 0.62 0.31 0.27 Q 0.52 0.25 0.73 0.30 Q 0.76 0.15 0.73 0.00 "
          "Q 0.36 -0.04 -0.02 0.00 Z",
          None),
    'M': (1.02,
          "M -0.02 0.00 Q 0.04 0.50 -0.02 1.00 Q 0.14 1.03 0.29 1.00 "
          "Q 0.40 0.78 0.51 0.56 Q 0.62 0.78 0.73 1.00 Q 0.88 1.03 1.04 1.00 "
          "Q 0.98 0.50 1.04 0.00 Q 0.88 -0.03 0.72 0.00 Q 0.76 0.28 0.74 0.56 "
          "Q 0.63 0.36 0.51 0.18 Q 0.39 0.36 0.28 0.56 Q 0.26 0.28 0.30 0.00 "
          "Q 0.14 -0.03 -0.02 0.00 Z",
          None),
    'K': (0.84,
          "M -0.02 0.00 Q 0.04 0.50 -0.02 1.00 Q 0.14 1.03 0.30 1.00 "
          "Q 0.28 0.78 0.30 0.58 Q 0.45 0.78 0.58 1.00 Q 0.74 1.03 0.88 1.00 "
          "Q 0.70 0.74 0.54 0.50 Q 0.72 0.25 0.90 0.00 Q 0.74 -0.03 0.58 0.00 "
          "Q 0.44 0.20 0.30 0.40 Q 0.28 0.20 0.30 0.00 Q 0.14 -0.03 -0.02 0.00 Z",
          None),
    'J': (0.72,
          "M 0.39 1.00 Q 0.56 1.03 0.74 1.00 Q 0.69 0.62 0.72 0.32 "
          "Q 0.72 -0.04 0.35 -0.03 Q 0.02 -0.02 -0.02 0.28 Q 0.14 0.26 0.28 0.32 "
          "Q 0.27 0.20 0.35 0.20 Q 0.43 0.20 0.43 0.34 Q 0.42 0.66 0.39 1.00 Z",
          None),
    'C': (0.84,
          "M 0.82 0.88 Q 0.66 1.04 0.42 1.03 Q -0.02 1.00 -0.02 0.50 "
          "Q -0.02 -0.03 0.42 -0.03 Q 0.67 -0.03 0.83 0.12 Q 0.74 0.24 0.65 0.34 "
          "Q 0.56 0.21 0.43 0.21 Q 0.27 0.22 0.27 0.50 Q 0.27 0.79 0.43 0.79 "
          "Q 0.56 0.79 0.65 0.66 Q 0.74 0.77 0.82 0.88 Z",
          None),
    'O': (0.86,
          "M 0.43 1.03 Q 0.00 1.02 -0.02 0.50 Q 0.00 -0.02 0.43 -0.03 "
          "Q 0.86 -0.02 0.88 0.50 Q 0.86 1.02 0.43 1.03 Z",
          (0.43, 0.50, 0.185)),
    'I': (0.36,
          "M -0.02 0.00 Q 0.04 0.50 -0.02 1.00 Q 0.18 1.03 0.38 1.00 "
          "Q 0.32 0.50 0.38 0.00 Q 0.18 -0.03 -0.02 0.00 Z",
          None),
    'F': (0.72,
          "M -0.02 0.00 Q 0.04 0.50 -0.02 1.00 Q 0.36 1.04 0.74 0.99 "
          "Q 0.77 0.86 0.73 0.73 Q 0.52 0.76 0.31 0.75 Q 0.30 0.67 0.31 0.60 "
          "Q 0.48 0.62 0.65 0.59 Q 0.68 0.49 0.65 0.38 Q 0.48 0.40 0.31 0.38 "
          "Q 0.29 0.19 0.32 0.00 Q 0.15 -0.03 -0.02 0.00 Z",
          None),
    'D': (0.86,
          "M -0.02 0.00 Q 0.04 0.50 -0.02 1.00 Q 0.24 1.03 0.44 1.02 "
          "Q 0.87 1.00 0.87 0.50 Q 0.87 0.00 0.44 -0.02 "
          "Q 0.24 -0.03 -0.02 0.00 Z",
          (0.42, 0.50, 0.180)),
}


def sample_path(path_str, steps=10):
    """Parse M/L/Q contour commands into a closed 2D polygon point list."""
    toks = path_str.split()
    i = 0
    pts = []
    while i < len(toks):
        cmd = toks[i]
        if cmd in ('M', 'L'):
            pts.append((float(toks[i + 1]), float(toks[i + 2])))
            i += 3
        elif cmd == 'Q':
            p0 = pts[-1]
            p1 = (float(toks[i + 1]), float(toks[i + 2]))
            p2 = (float(toks[i + 3]), float(toks[i + 4]))
            i += 5
            for k in range(1, steps + 1):
                u = k / steps
                iu = 1.0 - u
                pts.append((
                    iu * iu * p0[0] + 2.0 * u * iu * p1[0] + u * u * p2[0],
                    iu * iu * p0[1] + 2.0 * u * iu * p1[1] + u * u * p2[1],
                ))
        else:
            i += 1
    if len(pts) > 1 and math.dist(pts[0], pts[-1]) < 1e-6:
        pts.pop()
    return pts


def suit_contour(kind, cx, cy, r):
    """Casino suit symbol polygon for sculptural letter counters or card emblems."""
    if kind == 'diamond':
        p = sample_path("M 0 1.40 Q 0.28 0.52 1.02 0 Q 0.28 -0.52 0 -1.40 Q -0.28 -0.52 -1.02 0 Q -0.28 0.52 0 1.40 Z")
    elif kind == 'heart':
        p = sample_path("M 0 -1.18 Q -0.42 -0.52 -0.96 0 Q -1.36 0.52 -0.94 0.88 Q -0.40 1.22 0 0.56 "
                        "Q 0.40 1.22 0.94 0.88 Q 1.36 0.52 0.96 0 Q 0.42 -0.52 0 -1.18 Z")
    elif kind == 'spade':
        p = sample_path("M 0 1.42 Q 0.35 0.76 0.96 0.20 Q 1.30 -0.25 0.94 -0.60 Q 0.55 -0.84 0.20 -0.50 "
                        "Q 0.26 -0.90 0.52 -1.20 Q 0 -1.08 -0.52 -1.20 Q -0.26 -0.90 -0.20 -0.50 "
                        "Q -0.55 -0.84 -0.94 -0.60 Q -1.30 -0.25 -0.96 0.20 Q -0.35 0.76 0 1.42 Z")
    elif kind == 'pill':
        p = sample_path("M 0 1.38 Q 0.74 1.36 0.76 0 Q 0.74 -1.36 0 -1.38 Q -0.74 -1.36 -0.76 0 Q -0.74 1.36 0 1.38 Z")
    else:
        p = sample_path("M -0.18 0.92 Q -0.58 0.0 -0.72 -0.74 Q 0 -0.90 0.74 -0.72 Q 0.54 0.0 0.20 0.92 Q 0 1.02 -0.18 0.92 Z")
    return [(cx + a * r, cy + b * r) for a, b in p]


def layout_word(word, width, height, envelope=None, suits=(), tracking=0.03, jitter=None):
    """Compose a display word into per-letter centered 2D contours.

    Returns [(char, contours_2d, cx_world, w_world), ...] with local origin at (0, 0) = bottom center.
    """
    x = 0.0
    items = []
    suit_idx = 0
    for i, ch in enumerate(word):
        if ch == ' ':
            x += 0.36 + tracking
            continue
        w, path_str, hole = GLYPHS[ch]
        contours = [sample_path(path_str)]
        if hole is not None:
            kind = suits[suit_idx] if suit_idx < len(suits) else 'oval'
            contours.append(suit_contour(kind, *hole))
            suit_idx += 1
        sc = jitter[i][0] if (jitter and i < len(jitter)) else 1.0
        shifted = [[(x + a * sc, b) for a, b in poly] for poly in contours]
        items.append((ch, shifted, x + w * sc * 0.5, w * sc, i))
        x += w * sc + tracking

    total_w = x - tracking
    kx = width / total_w
    out = []
    for ch, contours, cx, w, idx_j in items:
        rot = math.radians(jitter[idx_j][1]) if (jitter and idx_j < len(jitter)) else 0.0
        cr, sr = math.cos(rot), math.sin(rot)
        built = []
        for poly in contours:
            pts = []
            for a, b in poly:
                u = max(0.0, min(1.0, a / total_w))
                lo, hi = envelope(u) if envelope else (0.0, 1.0)
                lx = (a - cx) * kx
                ly = (lo + b * (hi - lo)) * height
                if rot != 0.0:
                    rx = lx * cr - (ly - height * 0.5) * sr
                    ry = lx * sr + (ly - height * 0.5) * cr + height * 0.5
                    pts.append((rx, ry))
                else:
                    pts.append((lx, ly))
            built.append(pts)
        out.append((ch, built, cx * kx, w * kx))
    return out


def sdf_2d(X, Y, contours):
    """Exact 2D signed distance field (negative inside) with even-odd hole support."""
    d2 = np.full(X.shape, 1e9, dtype=np.float64)
    inside = np.zeros(X.shape, dtype=bool)
    for poly in contours:
        for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
            ex, ey = bx - ax, by - ay
            px, py = X - ax, Y - ay
            denom = ex * ex + ey * ey + 1e-12
            t = np.clip((px * ex + py * ey) / denom, 0.0, 1.0)
            dx = px - t * ex
            dy = py - t * ey
            d2 = np.minimum(d2, dx * dx + dy * dy)
            cond = (ay > Y) != (by > Y)
            xi = ax + (Y - ay) * ex / (ey if abs(ey) > 1e-12 else 1e-12)
            inside ^= cond & (X < xi)
    dist = np.sqrt(d2)
    return np.where(inside, -dist, dist)


def clay_noise(X, Y, Z, seed):
    return (
        np.sin(X * 3.1 + seed) * np.sin(Y * 2.7 + seed * 2.1) * np.sin(Z * 3.7 + seed * 0.7)
        + 0.5 * np.sin(X * 6.3 + Y * 4.1 + seed * 3.0) * np.sin(Y * 5.9 - Z * 5.0 + seed)
    ) / 1.5


def sculpt_clay(name, contours, depth, mat, bevel=0.10, offset=0.0, y_shift=0.0,
                vox=0.026, puff=0.0, dent=0.012, groove=0.0, cracks=(), seed=0):
    """OpenVDB SDF sculptural clay mesh. Faces -Y, base rests near z=0."""
    all_pts = [p for poly in contours for p in poly]
    pad = max(offset, 0.0) + bevel + 0.10
    x0 = min(p[0] for p in all_pts) - pad
    x1 = max(p[0] for p in all_pts) + pad
    z0 = min(p[1] for p in all_pts) - pad
    z1 = max(p[1] for p in all_pts) + pad
    half_d = depth * 0.5
    y_ext = half_d + puff + 0.12

    ax = np.arange(x0, x1 + vox, vox)
    ay = np.arange(-y_ext, y_ext + vox, vox)
    az = np.arange(z0, z1 + vox, vox)

    X2, Z2 = np.meshgrid(ax, az, indexing='ij')
    D2 = sdf_2d(X2, Z2, contours) - offset
    edge_t = np.clip(-D2 / 0.30, 0.0, 1.0)
    bulge = puff * np.sqrt(np.maximum(0.0, 1.0 - (1.0 - edge_t) ** 2))

    D3 = D2[:, None, :]
    Y3 = ay[None, :, None]
    H3 = (half_d + bulge)[:, None, :]

    a = D3 + bevel
    b = np.abs(Y3) - H3 + bevel
    sdf = np.minimum(np.maximum(a, b), 0.0) + np.sqrt(np.maximum(a, 0.0) ** 2 + np.maximum(b, 0.0) ** 2) - bevel

    X3 = ax[:, None, None]
    Z3 = az[None, None, :]
    if dent > 0.0:
        sdf = sdf + dent * clay_noise(X3, Y3, Z3, seed * 1.7 + 1.0)
    if groove > 0.0:
        g = np.sqrt((D3 + groove) ** 2 + (np.abs(Y3) - H3) ** 2) - 0.032
        sdf = np.maximum(sdf, -g)
    for crack in cracks:
        for p, q in zip(crack, crack[1:]):
            ex, ez = q[0] - p[0], q[1] - p[1]
            px, pz = X3 - p[0], Z3 - p[1]
            t = np.clip((px * ex + pz * ez) / (ex * ex + ez * ez + 1e-12), 0.0, 1.0)
            # Deep crisp clay fracture across the front (-Y) face
            g = np.sqrt((px - t * ex) ** 2 + (pz - t * ez) ** 2 + (np.maximum(Y3 + half_d + puff * 0.55, 0.0) * 0.32) ** 2) - 0.036
            sdf = np.maximum(sdf, -g)

    grid = vdb.FloatGrid(background=0.22)
    grid.copyFromArray(np.clip(sdf, -0.22, 0.22).astype(np.float32))
    grid.transform = vdb.createLinearTransform(vox)
    verts, tris, quads = grid.convertToPolygons(isovalue=0.0, adaptivity=0.0)
    verts = verts + np.array([x0, -y_ext + y_shift, z0])

    me = bpy.data.meshes.new(name)
    faces = [tuple(int(k) for k in f[::-1]) for f in quads] + [tuple(int(k) for k in f[::-1]) for f in tris]
    me.from_pydata(verts.tolist(), [], faces)
    me.update()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def marching_offset(contours, offset, vox=0.022):
    """Exact zero-self-intersection 2D polygon offset via marching squares."""
    all_pts = [p for poly in contours for p in poly]
    pad = max(offset, 0.0) + 0.10
    ax = np.arange(min(p[0] for p in all_pts) - pad, max(p[0] for p in all_pts) + pad, vox)
    az = np.arange(min(p[1] for p in all_pts) - pad, max(p[1] for p in all_pts) + pad, vox)
    X, Z = np.meshgrid(ax, az, indexing='ij')
    D = sdf_2d(X, Z, contours) - offset
    D[np.abs(D) < 1e-7] = 1e-7
    inside = D < 0.0

    def interp_edge(e):
        (i, j), (k, l) = e
        u = D[i, j] / (D[i, j] - D[k, l])
        return (ax[i] + (ax[k] - ax[i]) * u, az[j] + (az[l] - az[j]) * u)

    code = (
        inside[:-1, :-1].astype(int)
        + inside[1:, :-1].astype(int) * 2
        + inside[1:, 1:].astype(int) * 4
        + inside[:-1, 1:].astype(int) * 8
    )
    table = {
        1: [(3, 0)], 2: [(0, 1)], 3: [(3, 1)], 4: [(1, 2)],
        5: [(3, 0), (1, 2)], 6: [(0, 2)], 7: [(3, 2)], 8: [(2, 3)],
        9: [(2, 0)], 10: [(0, 1), (2, 3)], 11: [(2, 1)], 12: [(1, 3)],
        13: [(1, 0)], 14: [(0, 3)],
    }
    nxt = {}
    for i, j in zip(*np.nonzero((code > 0) & (code < 15))):
        edges = (
            ((i, j), (i + 1, j)),
            ((i + 1, j), (i + 1, j + 1)),
            ((i, j + 1), (i + 1, j + 1)),
            ((i, j), (i, j + 1)),
        )
        for p, q in table[int(code[i, j])]:
            nxt[edges[p]] = edges[q]

    out = []
    while nxt:
        e = next(iter(nxt))
        loop = []
        while e in nxt:
            loop.append(interp_edge(e))
            e = nxt.pop(e)
        if len(loop) > 12:
            out.append(loop[::2])
    return out


def build_plaque(name, contours, depth, mat, offset=0.0, y_shift=0.0, bevel_depth=0.014, bevel_res=2):
    """Crisp beveled architectural plaque mesh from 2D contours (supports exact SDF offsets)."""
    if abs(offset) > 1e-6:
        contours = marching_offset(contours, offset)
    cu = bpy.data.curves.new(name + '_cu', 'CURVE')
    cu.dimensions = '2D'
    cu.fill_mode = 'BOTH'
    cu.extrude = depth * 0.5
    if bevel_depth > 0.0:
        cu.bevel_depth = bevel_depth
        cu.bevel_resolution = bevel_res
    for poly in contours:
        sp = cu.splines.new('POLY')
        sp.points.add(len(poly) - 1)
        sp.use_cyclic_u = True
        for pt, (a, b) in zip(sp.points, poly):
            pt.co = (a, b, 0.0, 1.0)
    tmp = bpy.data.objects.new(name + '_tmp', cu)
    bpy.context.scene.collection.objects.link(tmp)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp)
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)

    for v in me.vertices:
        v.co = (v.co.x, -v.co.z + y_shift, v.co.y)
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=0.65)
    me.materials.clear()
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ---------- Calligraphic Brush & Felt-Inlaid Script (Fixed-Topology UV Reveal) ----------
BRK = None  # Sharp stroke corner break
SCRIPT = {
    'a': (0.98, [[(0.74, 0.84), (0.46, 1.02), (0.08, 0.64), (0.12, 0.12), (0.42, 0.02), (0.70, 0.42), (0.80, 1.00), BRK, (0.72, 0.35), (0.82, 0.04), (1.06, 0.22)]]),
    'k': (0.98, [[(0.30, 1.95), (0.17, 1.00), (0.08, -0.04)], [(0.80, 1.02), (0.45, 0.66), (0.15, 0.50), BRK, (0.46, 0.42), (0.76, 0.02), (1.06, 0.14)]]),
    'u': (1.00, [[(0.08, 1.00), (0.05, 0.35), (0.27, 0.02), (0.56, 0.28), (0.74, 1.00), BRK, (0.70, 0.35), (0.82, 0.04), (1.08, 0.24)]]),
    't': (0.72, [[(0.42, 1.68), (0.28, 0.70), (0.30, 0.12), (0.50, 0.02), (0.78, 0.24)], [(-0.08, 1.04), (0.32, 1.08), (0.80, 1.22)]]),
    'p': (0.95, [[(0.16, 1.08), (0.12, 0.20), (0.02, -0.92)], [(0.12, 0.30), (0.22, 0.78), (0.50, 1.02), (0.82, 0.72), (0.68, 0.15), (0.38, 0.00), (0.14, 0.16)]]),
    'i': (0.46, [[(0.12, 1.00), (0.07, 0.35), (0.20, 0.03), (0.46, 0.24)], [(0.20, 1.46), (0.26, 1.54)]]),
    'g': (0.98, [[(0.74, 0.84), (0.46, 1.02), (0.08, 0.64), (0.14, 0.14), (0.42, 0.05), (0.68, 0.42), (0.80, 1.00), BRK, (0.76, 0.20), (0.64, -0.62), (0.28, -0.88), (-0.04, -0.60), (0.30, -0.22), (1.02, 0.14)]]),
    'e': (0.82, [[(0.08, 0.46), (0.45, 0.54), (0.68, 0.80), (0.44, 1.02), (0.10, 0.66), (0.12, 0.20), (0.42, 0.00), (0.86, 0.28)]]),
    'd': (1.00, [[(0.74, 0.84), (0.46, 1.02), (0.08, 0.64), (0.12, 0.12), (0.42, 0.02), (0.70, 0.42), (0.94, 1.95), BRK, (0.78, 0.90), (0.72, 0.30), (0.84, 0.04), (1.08, 0.22)]]),
    'l': (0.46, [[(0.32, 1.95), (0.14, 1.00), (0.09, 0.30), (0.25, 0.02), (0.52, 0.22)]]),
    'h': (1.00, [[(0.30, 1.95), (0.15, 0.90), (0.06, -0.04)], [(0.10, 0.38), (0.34, 0.88), (0.60, 0.98), (0.68, 0.65), (0.62, 0.20), (0.76, 0.02), (1.04, 0.22)]]),
    'j': (0.52, [[(0.32, 1.00), (0.25, 0.25), (0.12, -0.60), (-0.12, -0.86), (-0.28, -0.56), (0.02, -0.22), (0.50, 0.16)], [(0.34, 1.46), (0.40, 1.54)]]),
    'r': (0.72, [[(0.16, 1.02), (0.12, 0.45), (0.08, -0.02)], [(0.13, 0.52), (0.32, 0.94), (0.56, 1.02), (0.74, 0.84)]]),
    's': (0.78, [[(0.68, 0.88), (0.48, 1.02), (0.18, 0.90), (0.14, 0.64), (0.42, 0.48), (0.72, 0.34), (0.64, 0.06), (0.32, -0.02), (0.04, 0.14)]]),
    'm': (1.42, [[(0.14, 1.00), (0.09, 0.45), (0.06, -0.02)], [(0.11, 0.46), (0.32, 0.96), (0.54, 1.00), (0.60, 0.58), (0.56, 0.02), BRK, (0.58, 0.46), (0.80, 0.96), (1.02, 1.00), (1.10, 0.58), (1.08, 0.10), (1.24, 0.02), (1.46, 0.20)]]),
    'n': (0.98, [[(0.16, 1.00), (0.10, 0.45), (0.06, -0.02)], [(0.12, 0.46), (0.36, 0.96), (0.60, 1.00), (0.68, 0.58), (0.64, 0.12), (0.80, 0.02), (1.02, 0.20)]]),
    'b': (0.98, [[(0.28, 1.95), (0.16, 0.95), (0.08, 0.02)], [(0.12, 0.34), (0.28, 0.86), (0.56, 1.02), (0.84, 0.72), (0.76, 0.18), (0.44, 0.00), (0.12, 0.16)]]),
    'f': (0.64, [[(0.62, 1.88), (0.44, 1.98), (0.28, 1.72), (0.22, 0.85), (0.14, -0.35)], [(-0.02, 1.02), (0.30, 1.06), (0.64, 1.14)]]),
    'o': (0.90, [[(0.66, 0.86), (0.42, 1.02), (0.08, 0.64), (0.12, 0.14), (0.44, 0.00), (0.76, 0.34), (0.74, 0.82), (0.50, 0.98)]]),
    'c': (0.78, [[(0.72, 0.84), (0.48, 1.02), (0.14, 0.72), (0.10, 0.24), (0.38, 0.00), (0.78, 0.22)]]),
    'w': (1.38, [[(0.10, 1.00), (0.06, 0.34), (0.24, 0.02), (0.50, 0.34), (0.64, 0.94), BRK, (0.60, 0.36), (0.78, 0.02), (1.06, 0.34), (1.22, 1.00), (1.36, 0.86)]]),
    'y': (0.96, [[(0.10, 1.00), (0.08, 0.36), (0.30, 0.04), (0.62, 0.36), (0.78, 1.00), BRK, (0.72, 0.20), (0.58, -0.64), (0.24, -0.88), (-0.04, -0.58), (0.28, -0.20), (0.98, 0.16)]]),
    'I': (0.56, [[(0.12, 1.88), (0.36, 1.94), (0.56, 1.88)], [(0.36, 1.90), (0.24, 0.95), (0.14, 0.02)], [(0.02, 0.04), (0.26, 0.00), (0.52, 0.08)]]),
    'P': (1.06, [[(0.28, 1.92), (0.18, 0.98), (0.08, -0.02)], [(0.24, 1.86), (0.62, 1.94), (0.98, 1.70), (0.94, 1.24), (0.60, 0.98), (0.20, 1.00)]]),
    "'": (0.30, [[(0.18, 1.86), (0.12, 1.56), (0.06, 1.36)]]),
    'v': (0.86, [[(0.06, 1.00), (0.18, 0.52), (0.36, 0.02), BRK, (0.56, 0.48), (0.76, 1.00), (0.88, 0.90)]]),
    ',': (0.34, [[(0.22, 0.24), (0.16, -0.06), (0.04, -0.32)]]),
}


def catmull_rom(pts, subdiv=10):
    out = []
    n = len(pts)
    for i in range(n - 1):
        a = pts[max(0, i - 1)]
        b = pts[i]
        c = pts[i + 1]
        d = pts[min(n - 1, i + 2)]
        for k in range(subdiv):
            u = k / subdiv
            u2 = u * u
            u3 = u2 * u
            out.append((
                0.5 * (2 * b[0] + (c[0] - a[0]) * u + (2 * a[0] - 5 * b[0] + 4 * c[0] - d[0]) * u2 + (-a[0] + 3 * b[0] - 3 * c[0] + d[0]) * u3),
                0.5 * (2 * b[1] + (c[1] - a[1]) * u + (2 * a[1] - 5 * b[1] + 4 * c[1] - d[1]) * u2 + (-a[1] + 3 * b[1] - 3 * c[1] + d[1]) * u3),
            ))
    out.append(tuple(pts[-1]))
    return out


def brush_strokes(text, width, slant=0.14, wobble=0.05):
    """Generate variable-width calligraphic strokes [(x, y, radius), ...] scaled to `width`."""
    x = 0.0
    raw_strokes = []
    for i, ch in enumerate(text):
        if ch == ' ':
            x += 0.44
            continue
        w, strokes = SCRIPT[ch]
        dy = wobble * math.sin(i * 2.3 + 1.0)
        sc = 1.0 + wobble * math.cos(i * 1.9)
        for st in strokes:
            segs = [[]]
            for p in st:
                if p is BRK:
                    segs.append([segs[-1][-1]])
                else:
                    segs[-1].append(p)
            poly = []
            for seg in segs:
                sm = catmull_rom(seg, subdiv=9)
                poly.extend(sm[1:] if poly else sm)
            raw_strokes.append([(x + a * sc + b * slant, b * sc + dy) for a, b in poly])
        x += w * sc + 0.11

    scale = width / (x - 0.11)
    out = []
    for poly in raw_strokes:
        styled = []
        r_prev = None
        n = len(poly)
        for i, p in enumerate(poly):
            a = poly[max(0, i - 1)]
            b = poly[min(n - 1, i + 1)]
            ln = math.dist(a, b) or 1.0
            down = (a[1] - b[1]) / ln
            t = 0.66 + 0.48 * max(0.0, down) + 0.08 * max(0.0, -down)
            r_prev = t if r_prev is None else r_prev * 0.72 + t * 0.28
            u = i / max(1, n - 1)
            cap = min(1.0, 0.78 + u * 3.0, 0.55 + (1.0 - u) * 3.0) if n > 14 else 1.35
            styled.append((p[0] * scale, p[1] * scale, r_prev * cap * scale))
        out.append(styled)
    return out


def make_reveal_material(name, base_val=0.88, rough=0.58, tint=(1.0, 0.99, 0.97), edge_soft=0.015):
    """Create a Cycles clay material with a keyframable UV.x shader reveal (zero topology changes!).

    Returns (material, reveal_value_socket) where reveal_value_socket.default_value in [0..1.05].
    """
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    out_node = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    bsdf.inputs['Base Color'].default_value = (base_val * tint[0], base_val * tint[1], base_val * tint[2], 1.0)
    bsdf.inputs['Roughness'].default_value = rough

    # Subtle clay bump
    tc = nt.nodes.new('ShaderNodeTexCoord')
    ns = nt.nodes.new('ShaderNodeTexNoise')
    ns.inputs['Scale'].default_value = 6.0
    ns.inputs['Detail'].default_value = 4.0
    bmp = nt.nodes.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.08
    bmp.inputs['Distance'].default_value = 0.04
    nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
    nt.links.new(ns.outputs['Fac'], bmp.inputs['Height'])
    nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])

    # UV.x reveal mask -> MixShader(Transparent, Principled)
    uv = nt.nodes.new('ShaderNodeUVMap')
    uv.uv_map = 'RevealUV'
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    val = nt.nodes.new('ShaderNodeValue')
    val.outputs[0].default_value = 1.05
    sub = nt.nodes.new('ShaderNodeMath')
    sub.operation = 'SUBTRACT'
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.clamp = True
    mr.inputs['From Min'].default_value = -edge_soft
    mr.inputs['From Max'].default_value = edge_soft
    mr.inputs['To Min'].default_value = 0.0
    mr.inputs['To Max'].default_value = 1.0

    trans = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')

    nt.links.new(uv.outputs['UV'], sep.inputs['Vector'])
    nt.links.new(val.outputs[0], sub.inputs[0])
    nt.links.new(sep.outputs['X'], sub.inputs[1])
    nt.links.new(sub.outputs['Value'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], mix.inputs['Fac'])
    nt.links.new(trans.outputs['BSDF'], mix.inputs[1])
    nt.links.new(bsdf.outputs['BSDF'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out_node.inputs['Surface'])
    return m, val.outputs[0]


def build_brush_word(name, text, width, thickness, mat, flat=False, flatten=0.35,
                     reveal_mode='stroke', arc_cfg=None, slant=0.14, wobble=0.05, rings=10):
    """Build a single static fixed-topology 3D tube mesh for calligraphic text with 'RevealUV'.

    - flat=False : stands vertically facing -Y (x=along word, z=up, y=depth*flatten).
    - flat=True  : lies flat on XY plane (x=along word, y=up-stroke, z=height*flatten).
    - reveal_mode='stroke' : uv.x increases sequentially along strokes (handwriting write-on).
    - reveal_mode='x'      : uv.x equals normalized x/width (syncs millimeter-exact to a sweeping chip/edge!).
    - arc_cfg=(center_xy, radius, phi_start, phi_end) : bends flat word smoothly along circular betting arc!
    """
    strokes = brush_strokes(text, width, slant=slant, wobble=wobble)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new('RevealUV')

    # Compute total stroke length for sequential reveal
    stroke_lens = []
    for st in strokes:
        acc = [0.0]
        for a, b in zip(st, st[1:]):
            acc.append(acc[-1] + math.dist(a[:2], b[:2]))
        stroke_lens.append(acc)
    total_len = sum(acc[-1] + 0.08 for acc in stroke_lens) or 1.0

    # Bounding X for x-reveal
    all_x = [p[0] for st in strokes for p in st]
    min_x, max_x = min(all_x), max(all_x)
    span_x = max(1e-6, max_x - min_x)

    def map_point(x2, y2, z_off):
        if arc_cfg is not None:
            (cx, cy), r_mid, phi0, phi1 = arc_cfg
            u_arc = (x2 - min_x) / span_x
            phi = phi0 + (phi1 - phi0) * u_arc
            # Center stroke vertically around y2 ~ 0.35 * avg height
            r_cur = r_mid + (y2 - 0.22 * (width / max(len(text), 4)))
            return Vector((cx + r_cur * math.sin(phi), cy + r_cur * math.cos(phi), z_off))
        if flat:
            return Vector((x2, y2, z_off))
        return Vector((x2, z_off, y2))

    # Pre-center flat y so arc-bent words sit dead-center inside the betting lane
    if arc_cfg is not None:
        all_y = [p[1] for st in strokes for p in st]
        mid_y = 0.5 * (min(all_y) + max(all_y))
    else:
        mid_y = 0.0

    def map_pt_centered(x2, y2, z_off):
        if arc_cfg is not None:
            (cx, cy), r_mid, phi0, phi1 = arc_cfg
            u_arc = (x2 - min_x) / span_x
            phi = phi0 + (phi1 - phi0) * u_arc
            r_cur = r_mid + (y2 - mid_y)
            return Vector((cx + r_cur * math.sin(phi), cy + r_cur * math.cos(phi), z_off))
        if flat:
            return Vector((x2, y2, z_off))
        return Vector((x2, z_off, y2))

    len_offset = 0.0
    for st, acc in zip(strokes, stroke_lens):
        n = len(st)
        if n < 2:
            continue
        # Centerline 3D points + radii
        pts3 = [map_pt_centered(p[0], p[1], 0.0) for p in st]
        rads = []
        L_end = acc[-1]
        for idx, (x2, y2, r_raw) in enumerate(st):
            rad = thickness * r_raw
            cap_r = rad * 0.65
            if L_end > 2.4 * cap_r and cap_r > 1e-6:
                l_cur = acc[idx]
                t_cap = min(1.0, l_cur / cap_r, (L_end - l_cur) / cap_r)
                rad *= math.sqrt(max(0.08, 1.0 - (1.0 - t_cap) ** 2))
            rads.append(max(0.004, rad))

        ring_verts = []
        ring_u = []
        up_ref = Vector((0.0, 0.0, 1.0)) if (flat or arc_cfg is not None) else Vector((0.0, -1.0, 0.0))

        for idx in range(n):
            p_prev = pts3[max(0, idx - 1)]
            p_next = pts3[min(n - 1, idx + 1)]
            tang = p_next - p_prev
            if tang.length < 1e-7:
                tang = Vector((1.0, 0.0, 0.0))
            else:
                tang.normalize()
            side = tang.cross(up_ref)
            if side.length < 1e-6:
                side = Vector((0.0, 1.0, 0.0))
            else:
                side.normalize()
            norm = side.cross(tang).normalized()

            rad = rads[idx]
            u_val = (st[idx][0] - min_x) / span_x if reveal_mode == 'x' else (len_offset + acc[idx]) / total_len
            ring = []
            for k in range(rings):
                ang = 2.0 * math.pi * k / rings
                ca, sa = math.cos(ang), math.sin(ang)
                pos = pts3[idx] + side * (rad * ca) + norm * (rad * flatten * sa)
                ring.append(bm.verts.new(pos))
            ring_verts.append(ring)
            ring_u.append(u_val)

        # Stitch quad strips + end caps
        for i in range(len(ring_verts) - 1):
            r0, r1 = ring_verts[i], ring_verts[i + 1]
            u0, u1 = ring_u[i], ring_u[i + 1]
            for k in range(rings):
                kn = (k + 1) % rings
                try:
                    f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
                    f.smooth = True
                    uvs = (u0, u0, u1, u1)
                    for lp, uvx in zip(f.loops, uvs):
                        lp[uv_layer].uv = (uvx, 0.5)
                except ValueError:
                    pass

        # Start & end caps
        for end_ring, uvx, rev in ((ring_verts[0], ring_u[0], True), (ring_verts[-1], ring_u[-1], False)):
            try:
                f = bm.faces.new(end_ring[::-1] if rev else end_ring)
                f.smooth = True
                for lp in f.loops:
                    lp[uv_layer].uv = (uvx, 0.5)
            except ValueError:
                pass

        len_offset += L_end + 0.08

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj
