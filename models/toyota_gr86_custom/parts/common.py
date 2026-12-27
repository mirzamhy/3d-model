"""Shared specs, coordinate contract, math/mesh utilities, and PBR material factory for Toyota GR86 Custom Widebody."""
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve().parent.parent
TEX = HERE / "textures"

# ================================================================ 1. GR86 (ZN8) CUSTOM WIDEBODY SPECS (METERS)
WB = 2.5750                 # Exact Toyota GR86 ZN8 wheelbase
HALF_WB = WB * 0.5          # 1.2875 m -> front axle y=+1.2875, rear axle y=-1.2875

# Track-stance wheels & tires (255/35 R18 F, 275/35 R18 R)
R_BAN = 0.3180              # Outer tire radius (636 mm OD)
R_VELG = 0.2360             # 18-inch forged rim lip radius
W_BAN_F = 0.2550            # Front semi-slick tire width
W_BAN_R = 0.2750            # Rear semi-slick tire width
Z_AS = 0.3150               # Loaded axle center height (tire bottom contact at exact Z = 0.0000)

# Widebody flush track half-widths & negative track camber (degrees)
JEJAK_D = 0.8220            # Front half-track (1.644 m)
JEJAK_B = 0.8260            # Rear half-track (1.652 m)
CAMBER_F = -2.4             # Degrees (top tilts inward)
CAMBER_R = -3.2             # Degrees

# Arch centers & cutout radii
S_FRONT_AXLE = 0.0000
S_REAR_AXLE = WB
R_ARCH_F = 0.3440           # Tight track wheel-arch clearance
R_ARCH_R = 0.3460

# Working coords (x right, s behind front axle, z up) <-> Blender (x right, y forward, z up)
B = lambda x, s, z: Vector((float(x), HALF_WB - float(s), float(z)))
B_pt = lambda p: Vector((float(p[0]), HALF_WB - float(p[1]), float(p[2])))


# ================================================================ 2. MATH & SPLINE HELPERS
def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def mulus(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def catmull(pts, n=8):
    P = [np.array(p, float) for p in pts]
    if len(P) < 3:
        return [Vector(p) for p in P]
    out = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        for t in np.linspace(0.0, 1.0, n, endpoint=False):
            out.append(
                0.5 * (
                    2 * b
                    + (c - a) * t
                    + (2 * a - 5 * b + 4 * c - d) * t * t
                    + (3 * b - a - 3 * c + d) * t ** 3
                )
            )
    out.append(P[-1])
    return [Vector(p) for p in out]


def pchip(xs, ys, x):
    """Monotone cubic Hermite interpolation (zero overshoot)."""
    xs = np.asarray(xs, float)
    ys = np.asarray(ys, float)
    x = np.atleast_1d(np.asarray(x, float))
    if ys.ndim == 1:
        ys = ys[:, None]
    h = np.diff(xs)[:, None]
    d = np.diff(ys, axis=0) / h
    m = np.zeros_like(ys)
    m[0], m[-1] = d[0], d[-1]
    if len(xs) > 2:
        w1, w2 = 2.0 * h[1:] + h[:-1], h[1:] + 2.0 * h[:-1]
        same = d[1:] * d[:-1] > 0.0
        with np.errstate(divide="ignore", invalid="ignore"):
            hm = (w1 + w2) / (w1 / d[:-1] + w2 / d[1:])
        m[1:-1] = np.where(same, hm, 0.0)
    i = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2)
    t = np.clip((x - xs[i]) / (xs[i + 1] - xs[i]), 0.0, 1.0)[:, None]
    hh = h[i]
    res = (
        (2 * t ** 3 - 3 * t ** 2 + 1) * ys[i]
        + (t ** 3 - 2 * t ** 2 + t) * hh * m[i]
        + (-2 * t ** 3 + 3 * t ** 2) * ys[i + 1]
        + (t ** 3 - t ** 2) * hh * m[i + 1]
    )
    return res[:, 0] if res.shape[1] == 1 else res


def srgb_lin(col):
    return [((c / 255.0 + 0.055) / 1.055) ** 2.4 if c > 10 else c / 255.0 / 12.92 for c in col]


def rounded_rect_2d(w, h, r, seg=4):
    hw, hh = w * 0.5, h * 0.5
    r = min(r, hw * 0.9, hh * 0.9)
    pts = []
    for cx, cy, a0 in (
        (hw - r, hh - r, 0),
        (-hw + r, hh - r, 90),
        (-hw + r, -hh + r, 180),
        (hw - r, -hh + r, 270),
    ):
        for k in range(seg + 1):
            a = math.radians(a0 + 90.0 * k / seg)
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def ellipse_2d(rx, ry, n=16):
    return [(math.cos(i * math.tau / n) * rx, math.sin(i * math.tau / n) * ry) for i in range(n)]


# ================================================================ 3. SCENE STATE & MATERIALS
STATE = {
    "MATS": {},
    "ROOT_COL": None,
    "ALL_OBJS": [],
    "CLAY": False,
    "WARNA": "gunmetal",
}


def reset(clay: bool = False, warna: str = "gunmetal"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    STATE["MATS"] = {}
    STATE["ALL_OBJS"] = []
    STATE["CLAY"] = bool(clay)
    STATE["WARNA"] = str(warna).lower()
    root = bpy.data.collections.new("Toyota_GR86_Custom")
    bpy.context.scene.collection.children.link(root)
    STATE["ROOT_COL"] = root


def kosong(nama, lokasi=None, matriks=None, parent=None, ukuran=0.08):
    """Create a named Empty pivot node inside ROOT_COL."""
    o = bpy.data.objects.new(nama, None)
    o.empty_display_size = ukuran
    if matriks is not None:
        o.matrix_basis = matriks
    elif lokasi is not None:
        o.location = lokasi
    if parent is not None:
        o.parent = parent
    STATE["ROOT_COL"].objects.link(o)
    return o


def load_img(name: str, colorspace: str = "sRGB"):
    fp = TEX / name
    im = bpy.data.images.load(str(fp), check_existing=True)
    try:
        im.colorspace_settings.name = colorspace
    except Exception:
        pass
    try:
        im.pack()
    except Exception:
        pass
    return im


def make_mat(
    name,
    col=(200, 200, 200),
    rough=0.45,
    metal=0.0,
    coat=0.0,
    coat_rough=0.04,
    alpha=1.0,
    ior=1.45,
    spec_ior=0.5,
    emit=0.0,
    emit_col=None,
    img=None,
    rough_img=None,
    nrm=None,
    nrm_str=0.85,
    alpha_tex=False,
    twosided=False,
):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if STATE["CLAY"] and name not in ("Lensa_Bening", "Lensa_Asap", "Kaca", "Kaca_Depan"):
        bsdf.inputs["Base Color"].default_value = (0.64, 0.62, 0.59, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.78
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Coat Weight"].default_value = 0.0
        STATE["MATS"][name] = m
        return m

    lin = srgb_lin(col)
    bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = coat_rough
    bsdf.inputs["IOR"].default_value = ior
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec_ior
    if alpha < 1.0 or alpha_tex:
        bsdf.inputs["Alpha"].default_value = alpha
        m.surface_render_method = "BLENDED"
    if emit > 0.0:
        ec = srgb_lin(emit_col) if emit_col else lin
        bsdf.inputs["Emission Color"].default_value = (*ec, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit
    if img:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = load_img(img, "sRGB")
        if emit > 0.0 and not emit_col:
            nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(t.outputs["Color"], bsdf.inputs["Emission Color"])
        else:
            nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
        if alpha_tex:
            nt.links.new(t.outputs["Alpha"], bsdf.inputs["Alpha"])
    if rough_img:
        tr = nt.nodes.new("ShaderNodeTexImage")
        tr.image = load_img(rough_img, "Non-Color")
        nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
    if nrm:
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = load_img(nrm, "Non-Color")
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = nrm_str
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    if twosided:
        m.use_backface_culling = False
    STATE["MATS"][name] = m
    return m


# ================================================================ 4. MESH BUILDERS
def apply_box_uv_mesh(mesh, scale=6.0):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv = bm.loops.layers.uv.verify()
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                loop[uv].uv = (co.x * scale, co.y * scale)
            elif ax >= ay:
                loop[uv].uv = (co.y * scale, co.z * scale)
            else:
                loop[uv].uv = (co.x * scale, co.z * scale)
    bm.to_mesh(mesh)
    bm.free()


def new_obj(
    name,
    bm,
    mat_name,
    *,
    parent=None,
    local_mat=None,
    mirror=False,
    solidify=0.0,
    bevel=0.0,
    bevel_seg=2,
    subsurf=0,
    sharp_angle=44.0,
    weighted=True,
    box_uv_scale=0.0,
):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if len(mesh.polygons):
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    STATE["ROOT_COL"].objects.link(obj)
    if isinstance(mat_name, (list, tuple)):
        for mn in mat_name:
            obj.data.materials.append(STATE["MATS"][mn])
    else:
        obj.data.materials.append(STATE["MATS"][mat_name])
    if parent is not None:
        obj.parent = parent
    if local_mat is not None:
        obj.matrix_basis = local_mat

    bpy.context.view_layer.objects.active = obj
    if mirror:
        m = obj.modifiers.new("Mirror", "MIRROR")
        m.use_axis = (True, False, False)
        m.use_clip = False
        bpy.ops.object.modifier_apply(modifier=m.name)
    if subsurf > 0:
        m = obj.modifiers.new("SubSurf", "SUBSURF")
        m.levels = subsurf
        m.render_levels = subsurf
        bpy.ops.object.modifier_apply(modifier=m.name)
    if solidify > 0.0:
        m = obj.modifiers.new("Solidify", "SOLIDIFY")
        m.thickness = solidify
        m.offset = -1.0
        m.use_even_offset = False
        bpy.ops.object.modifier_apply(modifier=m.name)
    if bevel > 0.0:
        m = obj.modifiers.new("Bevel", "BEVEL")
        m.width = bevel
        m.segments = bevel_seg
        m.limit_method = "ANGLE"
        m.angle_limit = math.radians(38.0)
        m.use_clamp_overlap = True
        bpy.ops.object.modifier_apply(modifier=m.name)
    if sharp_angle is not None:
        bm2 = bmesh.new()
        bm2.from_mesh(obj.data)
        th = math.radians(sharp_angle)
        for e in bm2.edges:
            e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0.0) <= th
        bm2.to_mesh(obj.data)
        bm2.free()
    if weighted:
        wn = obj.modifiers.new("WN", "WEIGHTED_NORMAL")
        wn.keep_sharp = True
        wn.weight = 75
        bpy.ops.object.modifier_apply(modifier=wn.name)
    if box_uv_scale > 0.0 and not obj.data.uv_layers:
        apply_box_uv_mesh(obj.data, box_uv_scale)
    obj.data.update()
    STATE["ALL_OBJS"].append(obj)
    return obj


def add_tube(bm, pts, prof_2d, closed=False, cap=True, mat_idx=0, up_hint=Vector((0, 0, 1)), scale_list=None):
    P = [Vector(p) for p in pts]
    n = len(P)
    m = len(prof_2d)
    rings = []
    prev_x = None
    for i in range(n):
        if closed:
            t = (P[(i + 1) % n] - P[(i - 1) % n]).normalized()
        elif i == 0:
            t = (P[1] - P[0]).normalized()
        elif i == n - 1:
            t = (P[-1] - P[-2]).normalized()
        else:
            t = (P[i + 1] - P[i - 1]).normalized()
        if prev_x is None:
            ref = up_hint if abs(t.dot(up_hint)) < 0.92 else Vector((1, 0, 0))
            xv = ref.cross(t).normalized()
        else:
            xv = prev_x - t * prev_x.dot(t)
            xv = xv.normalized() if xv.length > 1e-6 else Vector((1, 0, 0))
        yv = t.cross(xv).normalized()
        prev_x = xv
        sc = scale_list[i] if scale_list is not None else 1.0
        sx, sy = (sc, sc) if np.isscalar(sc) else (sc[0], sc[1])
        ring = [bm.verts.new(P[i] + xv * (px * sx) + yv * (py * sy)) for px, py in prof_2d]
        rings.append(ring)
    imax = n if closed else n - 1
    for i in range(imax):
        r0, r1 = rings[i], rings[(i + 1) % n]
        for j in range(m):
            jn = (j + 1) % m
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.material_index = mat_idx
    if cap and not closed:
        bm.faces.new(list(reversed(rings[0]))).material_index = mat_idx
        bm.faces.new(rings[-1]).material_index = mat_idx
    return rings


def add_cyl(bm, a, b, r, seg=16, r2=None, mat_idx=0, cap=True):
    r2 = r if r2 is None else r2
    a, b = Vector(a), Vector(b)
    if (b - a).length < 1e-6:
        return
    add_tube(bm, [a, b], ellipse_2d(1.0, 1.0, seg), closed=False, cap=cap, mat_idx=mat_idx, scale_list=[r, r2])


def add_box(bm, center, size, rot_deg=(0, 0, 0), mat_idx=0, bev=0.0):
    R = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    S = Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    T = Matrix.Translation(Vector(center))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=T @ R @ S)
    verts = res["verts"]
    for v in verts:
        for f in v.link_faces:
            f.material_index = mat_idx
    if bev > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=2, affect="EDGES", clamp_overlap=True)
    return verts


def lathe_uv(bm, prof_rx, seg=48, mat_idx=0, uv_mode="side", repeat_u=6.0, flip_u=False):
    """Revolve profile [(r, x_local)] around local X axis with UV mapping."""
    uv = bm.loops.layers.uv.verify()
    m = len(prof_rx)
    rings = []
    for r, xl in prof_rx:
        ring = []
        for j in range(seg):
            ang = j * math.tau / seg
            ring.append(bm.verts.new(Vector((xl, math.cos(ang) * r, math.sin(ang) * r))))
        rings.append(ring)
    ds = [0.0]
    for i in range(m - 1):
        ds.append(ds[-1] + math.hypot(prof_rx[i + 1][0] - prof_rx[i][0], prof_rx[i + 1][1] - prof_rx[i][1]))
    tot = max(ds[-1], 1e-6)
    vp = [d / tot for d in ds]
    rmax = max(r for r, _ in prof_rx) or 1.0

    def side_uv(r, j):
        ang = j * math.tau / seg
        u = 0.5 + 0.5 * math.cos(ang) * (r / rmax)
        v = 0.5 + 0.5 * math.sin(ang) * (r / rmax)
        return (1.0 - u if flip_u else u, v)

    for i in range(m - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(seg):
            jn = (j + 1) % seg
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.material_index = mat_idx
            if uv_mode == "tread":
                u0 = (j / seg) * repeat_u
                u1 = ((j + 1) / seg) * repeat_u
                coords = [(u0, vp[i]), (u1, vp[i]), (u1, vp[i + 1]), (u0, vp[i + 1])]
            else:
                coords = [
                    side_uv(prof_rx[i][0], j),
                    side_uv(prof_rx[i][0], jn),
                    side_uv(prof_rx[i + 1][0], jn),
                    side_uv(prof_rx[i + 1][0], j),
                ]
            for loop, c_uv in zip(f.loops, coords):
                loop[uv].uv = c_uv
