"""Shared specs, math/loft helpers, PBR materials, seam contract, and wheel builder."""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve().parent.parent
TEX = HERE / "textures"
LANDMARKS_PATH = HERE / "landmarks.json"
_LM_CACHE = None


def load_landmarks():
    """Load and cache verified 3D landmarks and solved cameras from landmarks.json."""
    global _LM_CACHE
    if _LM_CACHE is None:
        _LM_CACHE = json.loads(LANDMARKS_PATH.read_text("utf-8"))
    return _LM_CACHE


def lm_pt(key: str, sx: float = 1.0):
    """Fetch named working-space landmark (x * sx, s, z) as a tuple."""
    x, s, z = load_landmarks()["points"][key]
    return (float(x) * sx, float(s), float(z))

# ================================================================ 1. FACTORY SPECS (METERS)
WB = 1.277
HALF_WB = WB * 0.5          # 0.6385 (front axle +0.6385, rear axle -0.6385)
R_F = 0.2578                # 100/80-14 (rim 14" = 0.1778 + sidewall 0.080)
W_F = 0.100
R_R = 0.2618                # 120/70-14 (rim 14" = 0.1778 + sidewall 0.084)
W_R = 0.120
RIM_R = 0.1778
SEAT_H = 0.778
GC = 0.140
CASTER_DEG = 26.5
CASTER = math.radians(CASTER_DEG)
TRAIL = 0.085

# Steering axis passes through ground at s = -TRAIL (ahead of front contact patch)
def s_steer_axis(z: float) -> float:
    return -TRAIL + z * math.tan(CASTER)

Z_HEAD = 0.820
S_HEAD = s_steer_axis(Z_HEAD)
HEAD_PIVOT_B = Vector((0.0, HALF_WB - S_HEAD, Z_HEAD))
STEER_MAT = Matrix.Translation(HEAD_PIVOT_B) @ Euler((CASTER, 0.0, 0.0), "XYZ").to_matrix().to_4x4()
STEER_INV = STEER_MAT.inverted()

# Convert working coords (x right, s behind front axle, z up) -> Blender (x, y, z)
B = lambda x, s, z: Vector((float(x), HALF_WB - float(s), float(z)))
B_pt = lambda p: Vector((float(p[0]), HALF_WB - float(p[1]), float(p[2])))



# Shared seam contract across all per-part modules (SLIM ATHLETIC, frame-first single source of truth)
CHASSIS_SEAM = {
    "front_fairing_max_x": 0.206,
    "front_cblade_top_x": 0.196,
    "front_cblade_bot_x": 0.148,
    "front_cblade_rear_s": 0.320,
    "front_cblade_bot_z": 0.200,
    "front_cblade_out_x": (0.148, 0.196),
    "belly_skirt_front_s": 0.265,
    "belly_skirt_taper_end_s": 0.365,
    "belly_skirt_taper_x": (0.142, 0.190),
    "belly_skirt_max_x": 0.190,
    "belly_z_range": (0.152, 0.248),
    "legshield_rear_bot": (0.340, 0.258),
    "legshield_rear_top": (0.285, 0.885),
    "legshield_half_w": 0.174,
    "mid_apron_max_s": 0.780,
    "tail_tip_s": 1.500,
    "tail_tip_z": (0.805, 0.895),
}


def cowl_brow_s(x_abs: float) -> float:
    """Exact hawk-eye brow front coordinate s(x) shared across Upper Cowl, V-Crest, Headlamp & Cheek chin."""
    return float(pchip([0.0, 0.062, 0.118, 0.172], [-0.208, -0.178, -0.136, -0.090], x_abs)[0])


def cowl_brow_ztop(x_abs: float) -> float:
    return float(pchip([0.0, 0.062, 0.118, 0.172], [0.630, 0.644, 0.662, 0.678], x_abs)[0])


def cowl_brow_zbot(x_abs: float) -> float:
    return float(pchip([0.0, 0.062, 0.118, 0.172], [0.578, 0.592, 0.610, 0.626], x_abs)[0])


def upper_drl_spine(t: float):
    """Shared spine (x, s, z) along the straight ~44 deg taut outer flank of Front_Upper_Cowl."""
    tk = np.array([0.0, 0.25, 0.55, 0.82, 1.0])
    pts = np.array([
        [0.064, -0.148, 0.668],
        [0.100, -0.088, 0.722],
        [0.136, -0.008, 0.785],
        [0.160,  0.082, 0.838],
        [0.166,  0.148, 0.864],
    ])
    x, s, z = pchip(tk, pts, float(np.clip(t, 0.0, 1.0)))[0]
    return float(x), float(s), float(z)


# ================================================================ 2. MATH & MESH HELPERS
def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def catmull(pts, n=8):
    P = [np.array(p, float) for p in pts]
    if len(P) < 3:
        return [Vector(p) for p in P]
    out = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        for t in np.linspace(0.0, 1.0, n, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[-1])
    return [Vector(p) for p in out]


def pchip(xs, ys, x):
    """Monotone cubic Hermite interpolation (zero overshoot across station tables, w11_hamilton pattern)."""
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


def bspline_closed(P, n=4):
    """Uniform cubic B-spline around a closed 2D control polygon; paired nearby verts yield ~5-6mm filleted creases."""
    P = np.asarray(P, float)
    t = np.linspace(0.0, 1.0, n, endpoint=False)[:, None]
    k = len(P)
    out = []
    for i in range(k):
        a, b, c, d = P[i - 1], P[i], P[(i + 1) % k], P[(i + 2) % k]
        out.append(((1 - t) ** 3 * a + (3 * t ** 3 - 6 * t ** 2 + 4) * b + (-3 * t ** 3 + 3 * t ** 2 + 3 * t + 1) * c + t ** 3 * d) / 6.0)
    return np.concatenate(out)


def add_loft_rings(bm, rings, mat_idx=0, closed_u=True, cap_start=True, cap_end=True):
    """Loft watertight quad mesh from (N_stations, K_ring, 3) Blender-coord array with consistent outward normals."""
    arr = np.asarray(rings, float)
    n, k = arr.shape[:2]
    verts = [[bm.verts.new(Vector(arr[i, j])) for j in range(k)] for i in range(n)]
    faces = []
    jmax = k if closed_u else k - 1
    for i in range(n - 1):
        r0, r1 = verts[i], verts[i + 1]
        for j in range(jmax):
            jn = (j + 1) % k
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.material_index = mat_idx
            faces.append(f)
    if cap_start and closed_u:
        f = bm.faces.new(list(reversed(verts[0])))
        f.material_index = mat_idx
        faces.append(f)
    if cap_end and closed_u:
        f = bm.faces.new(verts[-1])
        f.material_index = mat_idx
        faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return verts, faces


def build_loft_volume(name, rings_work, mat_name, *, mirror=False, parent=None, to_local=None, sharp_angle=38.0, weighted=True, box_uv_scale=0.0):
    """Convert working-space (x,s,z) station rings (N,K,3) into a watertight Blender solid object."""
    bm = bmesh.new()
    rings_b = []
    for r in rings_work:
        rb = []
        for p in r:
            v = B_pt(p)
            if to_local is not None:
                v = to_local(v)
            rb.append((v.x, v.y, v.z))
        rings_b.append(rb)
    add_loft_rings(bm, rings_b, mat_idx=0, closed_u=True, cap_start=True, cap_end=True)
    return new_obj(name, bm, mat_name, parent=parent, mirror=mirror, sharp_angle=sharp_angle, weighted=weighted, box_uv_scale=box_uv_scale)


def build_half_shell_volume(name, s_knots, profile_fn, mat_name, *, n_s=32, n_bs=4, mirror=True, sharp_angle=38.0, box_uv_scale=0.0):
    """Interpolate parametric stations via pchip across n_s slices, evaluate closed 2D B-spline cross-sections, loft watertight solid."""
    sk = np.asarray(s_knots, float)
    ss = np.linspace(sk[0], sk[-1], n_s)
    rings = [profile_fn(float(sv)) for sv in ss]
    return build_loft_volume(name, rings, mat_name, mirror=mirror, sharp_angle=sharp_angle, box_uv_scale=box_uv_scale)


def srgb_lin(col):
    return [((c / 255.0 + 0.055) / 1.055) ** 2.4 if c > 10 else c / 255.0 / 12.92 for c in col]


def rounded_rect_2d(w, h, r, seg=4):
    hw, hh = w * 0.5, h * 0.5
    r = min(r, hw * 0.9, hh * 0.9)
    pts = []
    for cx, cy, a0 in ((hw - r, hh - r, 0), (-hw + r, hh - r, 90), (-hw + r, -hh + r, 180), (hw - r, -hh + r, 270)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90.0 * k / seg)
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def ellipse_2d(rx, ry, n=16):
    return [(math.cos(i * math.tau / n) * rx, math.sin(i * math.tau / n) * ry) for i in range(n)]



# ================================================================ 3. SCENE & MATERIALS
STATE = {
    "MATS": {},
    "ROOT_COL": None,
    "STEER_EMPTY": None,
    "ALL_OBJS": [],
    "CLAY": False,
    "TWO_TONE": False,
}


def reset(clay: bool = False, two_tone: bool = False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    STATE["MATS"] = {}
    STATE["ALL_OBJS"] = []
    STATE["CLAY"] = bool(clay)
    STATE["TWO_TONE"] = bool(two_tone)
    root = bpy.data.collections.new("Honda_Vario_160")
    bpy.context.scene.collection.children.link(root)
    steer = bpy.data.objects.new("Steer_Assembly", None)
    steer.empty_display_type = "ARROWS"
    steer.empty_display_size = 0.08
    steer.matrix_basis = STEER_MAT
    root.objects.link(steer)
    STATE["ROOT_COL"] = root
    STATE["STEER_EMPTY"] = steer


def load_img(name: str, colorspace: str = "sRGB"):
    im = bpy.data.images.load(str(TEX / name), check_existing=True)
    try:
        im.colorspace_settings.name = colorspace
    except Exception:
        pass
    try:
        im.pack()
    except Exception:
        pass
    return im


def make_mat(name, col=(200, 200, 200), rough=0.45, metal=0.0, coat=0.0, coat_rough=0.04,
             alpha=1.0, ior=1.45, spec_ior=0.5, emit=0.0, emit_col=None, img=None, nrm=None, nrm_str=0.85,
             alpha_tex=False, twosided=False):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if STATE["CLAY"] and name not in ("Clear_Lens", "Ruby_Lens", "Smoked_Visor"):
        bsdf.inputs["Base Color"].default_value = (0.64, 0.62, 0.59, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.80
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Coat Weight"].default_value = 0.0
        STATE["MATS"][name] = m
        return m
    if STATE["TWO_TONE"]:
        # Gate 3 matte 3-value clay: painted body white vs black plastic/seat/piano vs mechanical gray
        if name in ("Paint_MatteWhite",):
            c_tt, r_tt = (218, 218, 218), 0.78
        elif name in ("Plastic_MatteBlack", "Plastic_DeckGrip", "Piano_Black", "Seat_Leather",
                      "Smoked_Visor", "Dark_Chrome_Bezel", "Exhaust_Bore", "Rubber_Grip", "Shock_Black"):
            c_tt, r_tt = (38, 40, 44), 0.82
        else:
            c_tt, r_tt = (110, 112, 116), 0.80
        lin_tt = srgb_lin(c_tt)
        bsdf.inputs["Base Color"].default_value = (*lin_tt, 1.0)
        bsdf.inputs["Roughness"].default_value = r_tt
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Coat Weight"].default_value = 0.0
        bsdf.inputs["Emission Strength"].default_value = 0.0
        if twosided:
            m.use_backface_culling = False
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
        if emit > 0.0 and name == "Display_LCD":
            nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(t.outputs["Color"], bsdf.inputs["Emission Color"])
        else:
            nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
        if alpha_tex:
            nt.links.new(t.outputs["Alpha"], bsdf.inputs["Alpha"])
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


def init_materials():
    # Grande Matte White ABS palette (calibrated matte pearl satin — zero porcelain gloss!)
    make_mat("Paint_MatteWhite", (236, 238, 240), rough=0.42, metal=0.0, coat=0.08, coat_rough=0.18)
    make_mat("Plastic_MatteBlack", (24, 26, 30), rough=0.60, metal=0.03)
    make_mat("Plastic_DeckGrip", (22, 24, 28), rough=0.66, metal=0.02, img="deck_grip.png", nrm="deck_grip_n.png", nrm_str=0.95)
    make_mat("Piano_Black", (10, 11, 14), rough=0.04, metal=0.08, coat=1.0, coat_rough=0.02)
    make_mat("Wheel_BurntTitanium", (102, 86, 68), rough=0.28, metal=0.86, coat=0.30, coat_rough=0.08)
    make_mat("Gold_Emblem", (182, 158, 108), rough=0.18, metal=0.92, coat=0.30)
    make_mat("Seat_Leather", (24, 25, 29), rough=0.76, metal=0.0, img="seat_leather.png", nrm="seat_leather_n.png", nrm_str=0.65)
    # Crystal optical automotive headlamp lens (dark neutral tint, zero milky veil!)
    make_mat("Clear_Lens", (18, 22, 28), rough=0.015, metal=0.0, coat=1.0, coat_rough=0.01, alpha=0.18, ior=1.52, spec_ior=0.85, twosided=True)
    make_mat("Chrome_Reflector", (224, 228, 234), rough=0.04, metal=1.0)
    make_mat("Dark_Chrome_Bezel", (32, 36, 42), rough=0.14, metal=0.92, coat=0.65, coat_rough=0.04)
    make_mat("Ruby_Lens", (142, 10, 18), rough=0.02, metal=0.0, coat=1.0, coat_rough=0.01, alpha=0.38, ior=1.50, spec_ior=0.8, twosided=True)
    make_mat("Smoked_Visor", (14, 18, 24), rough=0.03, metal=0.05, coat=1.0, coat_rough=0.02, alpha=0.76, ior=1.50, twosided=True)
    make_mat("Mirror_Glass", (230, 234, 238), rough=0.02, metal=1.0)
    make_mat("LED_White", (244, 249, 255), rough=0.10, emit=2.2, emit_col=(244, 250, 255))
    make_mat("LED_DRL", (238, 244, 252), rough=0.12, emit=1.15, emit_col=(236, 246, 255))
    make_mat("LED_Ruby", (232, 18, 26), rough=0.10, emit=2.6, emit_col=(242, 22, 28))
    make_mat("LED_Amber", (255, 134, 14), rough=0.12, emit=2.2, emit_col=(255, 138, 18))
    make_mat("Turn_Amber_Off", (185, 130, 52), rough=0.16, metal=0.45, coat=0.90, coat_rough=0.03, emit=0.0)
    make_mat("SmartKey_Glow", (34, 186, 255), rough=0.15, emit=2.2, emit_col=(36, 194, 255))
    make_mat("Display_LCD", (12, 18, 26), rough=0.08, coat=1.0, coat_rough=0.02, emit=0.95, img="display.png")
    make_mat("Chrome", (235, 238, 242), rough=0.06, metal=1.0)
    make_mat("Brushed_Alu", (196, 200, 206), rough=0.26, metal=0.92)
    make_mat("Cast_Alu", (134, 138, 144), rough=0.38, metal=0.84)
    make_mat("Gunmetal_CVT", (46, 49, 54), rough=0.40, metal=0.68)
    make_mat("Dark_Steel", (32, 34, 38), rough=0.44, metal=0.65)
    make_mat("Shock_Black", (22, 24, 28), rough=0.36, metal=0.45, coat=0.30, coat_rough=0.08)
    make_mat("Caliper_Gold", (166, 130, 56), rough=0.28, metal=0.72, coat=0.55)
    make_mat("Muffler_Black", (26, 28, 32), rough=0.48, metal=0.42)
    make_mat("Titanium_Tip", (142, 140, 136), rough=0.28, metal=0.88, coat=0.20)
    make_mat("Red_Spring", (196, 24, 34), rough=0.26, metal=0.35, coat=0.85)
    make_mat("Rubber_Grip", (18, 19, 22), rough=0.88, metal=0.0)
    make_mat("Exhaust_Bore", (6, 6, 7), rough=0.95, metal=0.0)
    make_mat("Reflector_Red", (200, 18, 24), rough=0.14, metal=0.25, coat=1.0, emit=0.22)
    make_mat("Tyre_F", (26, 27, 30), rough=0.70, img="tyre_f.png", nrm="tyre_f_n.png", nrm_str=1.0)
    make_mat("Tyre_R", (26, 27, 30), rough=0.70, img="tyre_r.png", nrm="tyre_r_n.png", nrm_str=1.0)
    make_mat("Tyre_Tread", (24, 25, 28), rough=0.78, img="tread.png", nrm="tread_n.png", nrm_str=1.15)
    make_mat("Brake_Rotor", (180, 184, 190), rough=0.26, metal=0.90, img="rotor.png", nrm="rotor_n.png", nrm_str=0.85)
    make_mat("Decals", (255, 255, 255), rough=0.22, metal=0.18, coat=0.55, img="decals.png", alpha_tex=True, twosided=True)


# ================================================================ 4. MESH BUILDER UTILITIES
def new_obj(name, bm, mat_name, *, parent=None, local_mat=None, mirror=False, solidify=0.0, bevel=0.0,
            bevel_seg=2, subsurf=0, sharp_angle=48.0, weighted=True, box_uv_scale=0.0):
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
            e.smooth = (len(e.link_faces) == 2 and e.calc_face_angle(0.0) <= th)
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


def build_panel_cage(
    name,
    verts_work,
    quads,
    creases=None,
    mat_name="Paint_MatteWhite",
    *,
    mirror=True,
    subsurf=2,
    boundary_smooth="PRESERVE_CORNERS",
    solidify=0.0035,
    solidify_offset=-1.0,
    bevel=0.0012,
    bevel_seg=2,
    sharp_angle=42.0,
    weighted=True,
    outward_ref=None,
    parent=None,
    to_local=None,
    box_uv_scale=0.0,
):
    """Build thin-shell Class-A quad cage panel following AGENTS.md §3.1 (NO Loft+Boolean).

    Exact Blender 5.2 modifier stack order:
      bmesh quads -> recalc_face_normals + outward_ref check -> crease_edge
      -> SUBSURF(2, PRESERVE_CORNERS) -> MIRROR -> SOLIDIFY(offset=-1.0) -> BEVEL(ANGLE) -> WEIGHTED_NORMAL
    """
    bm = bmesh.new()
    vs = []
    for p in verts_work:
        v = B_pt(p)
        if to_local is not None:
            v = to_local(v)
        vs.append(bm.verts.new(v))
    faces = []
    for q in quads:
        faces.append(bm.faces.new([vs[i] for i in q]))
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    if outward_ref is not None:
        bm.normal_update()
        avg_n = sum((f.normal for f in faces), Vector((0, 0, 0)))
        if avg_n.dot(Vector(outward_ref)) < 0.0:
            bmesh.ops.reverse_faces(bm, faces=faces)
    if creases:
        cl = bm.edges.layers.float.get("crease_edge") or bm.edges.layers.float.new("crease_edge")
        for (i, j), w in creases.items():
            e = bm.edges.get((vs[i], vs[j]))
            if e is None:
                raise KeyError(f"[{name}] crease edge ({i}, {j}) not found in cage topology!")
            e[cl] = float(w)

    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if len(mesh.polygons):
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    STATE["ROOT_COL"].objects.link(obj)
    obj.data.materials.append(STATE["MATS"][mat_name])
    if parent is not None:
        obj.parent = parent

    bpy.context.view_layer.objects.active = obj
    if subsurf > 0:
        m = obj.modifiers.new("SubSurf", "SUBSURF")
        m.levels = subsurf
        m.render_levels = subsurf
        m.boundary_smooth = boundary_smooth
        bpy.ops.object.modifier_apply(modifier=m.name)
    if mirror:
        m = obj.modifiers.new("Mirror", "MIRROR")
        m.use_axis = (True, False, False)
        m.use_clip = False
        bpy.ops.object.modifier_apply(modifier=m.name)
    if solidify > 0.0:
        m = obj.modifiers.new("Solidify", "SOLIDIFY")
        m.thickness = solidify
        m.offset = solidify_offset
        m.use_even_offset = True
        m.use_rim = True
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
            e.smooth = (len(e.link_faces) == 2 and e.calc_face_angle(0.0) <= th)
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
            xv = (prev_x - t * prev_x.dot(t))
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
    d = b - a
    if d.length < 1e-6:
        return
    p2 = ellipse_2d(1.0, 1.0, seg)
    add_tube(bm, [a, b], p2, closed=False, cap=cap, mat_idx=mat_idx, scale_list=[r, r2])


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
        for v in bm.verts:
            pass
    return verts


def add_grid_surface(bm, grid_pts, mat_idx=0, outward_ref=None, flip=False, crease_rows=(), crease_cols=()):
    """Create all-quad grid mesh from [nu][nv] Vector array."""
    nu, nv = len(grid_pts), len(grid_pts[0])
    V = [[bm.verts.new(Vector(grid_pts[i][j])) for j in range(nv)] for i in range(nu)]
    cr = bm.edges.layers.float.get("crease_edge") or bm.edges.layers.float.new("crease_edge")
    faces = []
    for i in range(nu - 1):
        for j in range(nv - 1):
            quad = (V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1])
            f = bm.faces.new(quad[::-1] if flip else quad)
            f.material_index = mat_idx
            faces.append(f)
    if outward_ref is not None:
        bm.normal_update()
        avg_n = sum((f.normal for f in faces), Vector((0, 0, 0)))
        if avg_n.dot(Vector(outward_ref)) < 0:
            bmesh.ops.reverse_faces(bm, faces=faces)
    for r in crease_rows:
        if 0 <= r < nu:
            for j in range(nv - 1):
                e = bm.edges.get((V[r][j], V[r][j + 1]))
                if e:
                    e[cr] = 0.85
    for c in crease_cols:
        if 0 <= c < nv:
            for i in range(nu - 1):
                e = bm.edges.get((V[i][c], V[i + 1][c]))
                if e:
                    e[cr] = 0.85
    return V, faces


def lathe_uv(bm, prof_rx, seg=48, mat_idx=0, uv_mode="side", repeat_u=6.0, flip_u=False):
    """Revolve profile [(r, x_local)] around local X axis with exact UV mapping."""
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


def to_steer(pt_b: Vector) -> Vector:
    return STEER_INV @ pt_b


def add_extruded_poly_yz(bm, poly_sz, x0, x1, mat_idx=0):
    """Extrude 2D polygon [(s, z)] along X from x0 to x1 in Blender world coords."""
    v0 = [bm.verts.new(B(x0, s, z)) for s, z in poly_sz]
    v1 = [bm.verts.new(B(x1, s, z)) for s, z in poly_sz]
    k = len(poly_sz)
    bm.faces.new(v0[::-1]).material_index = mat_idx
    bm.faces.new(v1).material_index = mat_idx
    for i in range(k):
        inext = (i + 1) % k
        bm.faces.new((v0[i], v0[inext], v1[inext], v1[i])).material_index = mat_idx


# ================================================================ 5. HERO WHEELS & BRAKES
def build_wheel(name, R, W, rim_r, tyre_mat, disc_side=-1, disc_r=0.110, abs_ring=True, parent=None, local_mat=None):
    """True Honda Vario 160 5-split-Y burnt-titanium 14\" cast wheel + directional tire + disc + ABS ring."""
    bm = bmesh.new()
    # Mats: 0=Wheel_BurntTitanium, 1=Tyre_Tread, 2=Tyre_F/R, 3=Brake_Rotor, 4=Dark_Steel, 5=Chrome, 6=Rubber_Grip
    mats = ["Wheel_BurntTitanium", "Tyre_Tread", tyre_mat, "Brake_Rotor", "Dark_Steel", "Chrome", "Rubber_Grip"]
    hw = W * 0.5
    h = R - rim_r

    # 1. Right sidewall (+X outer: text reads forward from +X -> flip_u=False)
    prof_side_r = [
        (rim_r - 0.002, hw * 0.72),
        (rim_r + h * 0.16, hw * 0.88),
        (rim_r + h * 0.42, hw * 1.00),
        (rim_r + h * 0.68, hw * 0.96),
        (R - 0.015, hw * 0.84),
    ]
    lathe_uv(bm, prof_side_r, seg=56, mat_idx=2, uv_mode="side", flip_u=False)
    # 2. Left sidewall (-X outer: viewed from -X camera right = -Y -> flip_u=True so text reads forward!)
    prof_side_l = [(r, -x) for r, x in reversed(prof_side_r)]
    lathe_uv(bm, prof_side_l, seg=56, mat_idx=2, uv_mode="side", flip_u=True)
    # 3. Seamless rounded directional tread
    tread_prof = [
        (R - 0.015, -hw * 0.84),
        (R - 0.006, -hw * 0.64),
        (R - 0.001, -hw * 0.36),
        (R, 0.0),
        (R - 0.001, hw * 0.36),
        (R - 0.006, hw * 0.64),
        (R - 0.015, hw * 0.84),
    ]
    lathe_uv(bm, tread_prof, seg=56, mat_idx=1, uv_mode="tread", repeat_u=5.0)

    # 4. Stepped burnt-titanium rim barrel + machined outer bead lip
    rw = W * 0.36
    rim_prof = [
        (rim_r + 0.008, -rw), (rim_r + 0.008, -rw * 0.84), (rim_r - 0.004, -rw * 0.72),
        (rim_r - 0.016, -rw * 0.42), (rim_r - 0.018, 0.0), (rim_r - 0.016, rw * 0.42),
        (rim_r - 0.004, rw * 0.72), (rim_r + 0.008, rw * 0.84), (rim_r + 0.008, rw),
        (rim_r - 0.006, rw * 1.05), (rim_r - 0.016, rw * 0.78), (rim_r - 0.022, 0.0),
        (rim_r - 0.016, -rw * 0.78), (rim_r - 0.006, -rw * 1.05), (rim_r + 0.008, -rw),
    ]
    lathe_uv(bm, rim_prof, seg=56, mat_idx=0, uv_mode="side")

    # 5. Center hub & bearing flanges
    add_cyl(bm, (-0.044, 0, 0), (0.044, 0, 0), 0.042, seg=28, mat_idx=0)
    add_cyl(bm, (-0.048, 0, 0), (0.048, 0, 0), 0.022, seg=20, mat_idx=4)

    # 6. Authentic Vario 160 asymmetric 5-split-Y (10-spoke) swept cast alloy spokes!
    prof_sp = rounded_rect_2d(0.014, 0.020, 0.004, 2)
    for i in range(5):
        base_a = i * math.tau / 5.0
        for branch_ang, sweep in ((-0.10, -0.26), (0.10, 0.34)):
            pts = []
            scales = []
            for f in np.linspace(0.0, 1.0, 7):
                rr = 0.036 + (rim_r - 0.016 - 0.036) * f
                ang = base_a + branch_ang * (0.5 + 0.5 * f) + sweep * (f ** 1.15)
                xl = 0.012 * (1.0 - f) * (1 if branch_ang > 0 else -1)
                pts.append(Vector((xl, math.cos(ang) * rr, math.sin(ang) * rr)))
                scales.append((0.78 + 0.14 * (1 - f), 1.05 - 0.30 * f))
            add_tube(bm, pts, prof_sp, closed=False, cap=True, mat_idx=0, up_hint=Vector((1, 0, 0)), scale_list=scales)

    # 7. Angled tubeless valve stem
    add_cyl(bm, (0.012, 0.0, rim_r - 0.014), (0.024, 0.010, rim_r - 0.042), 0.0048, seg=10, mat_idx=6)
    add_cyl(bm, (0.024, 0.010, rim_r - 0.042), (0.027, 0.013, rim_r - 0.048), 0.0062, seg=10, mat_idx=5)

    # 8. Brake rotor + carrier + bolts + optional 48-slot ABS pulser tone ring!
    if disc_side != 0:
        sx = float(disc_side)
        xc = sx * (hw * 0.58 + 0.022)
        # Outer flat brushed stainless disc with UV radial mapping
        if sx > 0:
            p_disc = [(disc_r * 0.54, xc - 0.0022), (disc_r, xc - 0.0022), (disc_r, xc + 0.0022), (disc_r * 0.54, xc + 0.0022)]
        else:
            p_disc = [(disc_r * 0.54, xc + 0.0022), (disc_r, xc + 0.0022), (disc_r, xc - 0.0022), (disc_r * 0.54, xc - 0.0022)]
        lathe_uv(bm, p_disc, seg=48, mat_idx=3, uv_mode="side", flip_u=(sx < 0))
        # Dark steel inner hub carrier & 5 mounting bolts
        add_cyl(bm, (sx * 0.036, 0, 0), (xc + sx * 0.0025, 0, 0), disc_r * 0.56, seg=30, mat_idx=4)
        for k in range(5):
            a = k * math.tau / 5.0
            by, bz = math.cos(a) * (disc_r * 0.44), math.sin(a) * (disc_r * 0.44)
            add_cyl(bm, (xc, by, bz), (xc + sx * 0.007, by, bz), 0.0065, seg=6, mat_idx=5)
        # 48-slot ABS pulser tone ring (clearly visible in vario_abs_02.jpg & vario_cbs_2025.jpg!)
        if abs_ring:
            r_in, r_out = disc_r * 0.48, disc_r * 0.58
            x_abs = xc + sx * 0.0042
            for k in range(36):
                a0 = k * math.tau / 36.0
                a1 = a0 + math.tau / 60.0
                pts = [
                    Vector((x_abs, math.cos(a0) * r_in, math.sin(a0) * r_in)),
                    Vector((x_abs, math.cos(a0) * r_out, math.sin(a0) * r_out)),
                    Vector((x_abs, math.cos(a1) * r_out, math.sin(a1) * r_out)),
                    Vector((x_abs, math.cos(a1) * r_in, math.sin(a1) * r_in)),
                ]
                add_box(bm, sum(pts, Vector()) * 0.25, (0.003, 0.006, 0.011), (math.degrees(a0), 0, 0), mat_idx=4)

    # Box UVs only on non-UV faces isn't needed since tire/rotor already have explicit UV layers
    return new_obj(name, bm, mats, parent=parent, local_mat=local_mat, sharp_angle=44.0, weighted=True)

