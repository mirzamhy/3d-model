"""
Nissan Skyline GT-R R34 (BNR34) - Class-A SubSurf 2F2F C-West Widebody Show-Car v5
Built for Blender 5.2 LTS (BLENDER_EEVEE only, zero use_nodes deprecation warnings).

Key v5 Anti-Boxiness & True BNR34 Canopy Architecture:
- Unified watertight all-quad Catmull-Clark SUBSURF(2) unibody deformed by analytical 3D R34 surface field
  (proud gently sloping hood, authentic rear bumper step, full-coverage 3D spherical widebody fender blisters,
  swept C-West front chin, curved side tumblehome & CabinWellCut dark interior tub).
- Unified watertight hollow Catmull-Clark SUBSURF(2) coupe canopy blended by cubic C2 smooth-min (ZERO roof
  corner kinks, ZERO overhanging visor beak), broad muscular C-pillar sail panel, forward-raked B-pillar (~67%
  back), and flush recessed curved glass tucked inside the 4.0cm hollow pillar walls.
- Smooth rounded-corner closed manifold BOOLEAN cutouts (EXACT solver) for 4 tight wheel arches,
  trapezoidal C-West intercooler mouth, brake ducts, taller R34 headlight pockets, upper grille,
  3-slat fender gill vents, rear license pocket, diffuser bay & 4 deep circular taillight pockets.
- True forked Y-spoke split-5 forged mesh wheels (SUBSURF 1) + 24 rivets + grooved tires + slotted rotors.
- Stationary curved monoblock 6-piston yellow-gold Brembo calipers (SUBSURF 1).
- Packed numpy 2048x2048 2F2F silver + cobalt blue slash livery & 256x256 2x2 twill carbon weave.
- Detailed RHD interior (blue Bride bucket seats, blue roll cage, glowing MFD, 3-spoke wheel).
"""

import os
import sys
import math
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler

# ==============================================================================
# 1. EXACT BNR34 2F2F WIDEBODY SPECIFICATIONS (METERS)
# ==============================================================================
LENGTH = 4.600
HALF_LEN = LENGTH / 2.0        # 2.300 (+Y front, -Y rear)
WIDTH = 1.830                  # C-West widebody flare (~1.94m w/ teardrop aero mirrors)
HALF_WID = WIDTH / 2.0         # 0.915
WHEELBASE = 2.665
FRONT_TRACK = 1.480            # Flush widebody front fitment (X = ±0.740, full upper fender coverage)
REAR_TRACK = 1.500             # Flush widebody rear fitment  (X = ±0.750)
GROUND_CLEARANCE = 0.095       # Slammed C-West stance

FRONT_OVERHANG = 0.925
REAR_OVERHANG = 1.010
Y_FRONT_AXLE = HALF_LEN - FRONT_OVERHANG   # +1.375
Y_REAR_AXLE = Y_FRONT_AXLE - WHEELBASE     # -1.290

TIRE_RADIUS = 0.326
TIRE_WIDTH = 0.256
RIM_RADIUS = 0.236
Z_AXLE = TIRE_RADIUS           # 0.326 -> bottom of tire strictly at Z = 0.000
ARCH_RADIUS = 0.344            # Tight slammed clearance around 0.326m tire

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RENDERS_DIR = os.path.join(SCRIPT_DIR, "renders")
GLB_PATH = os.path.join(SCRIPT_DIR, "skyline_r34.glb")
GLB_CLAY_PATH = os.path.join(SCRIPT_DIR, "skyline_r34_clay.glb")


# ==============================================================================
# 2. CLI & GENERAL HELPERS
# ==============================================================================
def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return {
        "clay": "--clay" in argv,
        "no_export": "--no-export" in argv,
    }


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_to_collection(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def ensure_nodes(datablock):
    if getattr(datablock, "node_tree", None) is None:
        datablock.use_nodes = True
    return datablock.node_tree


def set_smooth_shading(mesh, smooth=True):
    if len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))
    mesh.update()


def apply_subsurf(obj, levels=2):
    mod = obj.modifiers.new(name="SubSurf", type='SUBSURF')
    mod.levels = levels
    mod.render_levels = levels
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


def mark_sharp_by_angle(mesh, angle_deg=52.0):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    thresh = math.radians(angle_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = (e.calc_face_angle(0.0) <= thresh)
        else:
            e.smooth = False
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def add_weighted_normal(obj):
    mod = obj.modifiers.new(name="WeightedNormal", type='WEIGHTED_NORMAL')
    mod.keep_sharp = True
    mod.weight = 75
    return mod


def add_edge_split(obj, angle_deg=42.0):
    mod = obj.modifiers.new(name="EdgeSplit", type='EDGE_SPLIT')
    mod.split_angle = math.radians(angle_deg)
    mod.use_edge_angle = True
    mod.use_edge_sharp = True
    return mod


def add_bevel(obj, width=0.004, segments=2, angle_deg=35.0):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL')
    mod.width = width
    mod.segments = segments
    mod.limit_method = 'ANGLE'
    mod.angle_limit = math.radians(angle_deg)
    return mod


def create_mesh_object(name, bm, col, materials=None, smooth=True):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_to_collection(obj, col)
    if materials:
        for m in materials:
            obj.data.materials.append(m)
    set_smooth_shading(mesh, smooth)
    return obj


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_to_rgba(hex_str, alpha=1.0):
    h = hex_str.lstrip("#")
    return (
        srgb_to_linear(int(h[0:2], 16) / 255.0),
        srgb_to_linear(int(h[2:4], 16) / 255.0),
        srgb_to_linear(int(h[4:6], 16) / 255.0),
        alpha,
    )


def hex_to_rgb_srgb(hex_str):
    h = hex_str.lstrip("#")
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def smoothstep(edge0, edge1, x):
    d = edge1 - edge0
    if abs(d) < 1e-8:
        return 0.0
    t = clamp((x - edge0) / d, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def smin(a, b, k):
    h = max(k - abs(a - b), 0.0) / max(k, 1e-8)
    return min(a, b) - h * h * h * k * (1.0 / 6.0)


def bump(y, center, half_width, power=2.0):
    d = abs(y - center) / half_width
    return 0.0 if d >= 1.0 else (1.0 - d * d) ** power


def assign_faces_mat(res, mat_idx):
    seen = set()
    for v in res["verts"]:
        for f in v.link_faces:
            if f not in seen:
                seen.add(f)
                f.material_index = mat_idx


def add_lofted_tube(bm, sections, mat_idx=0, cap_start=True, cap_end=True):
    rings = [[bm.verts.new(p) for p in sec] for sec in sections]
    n = len(rings[0])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n):
            jn = (j + 1) % n
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j])).material_index = mat_idx
    if cap_start:
        bm.faces.new(list(reversed(rings[0]))).material_index = mat_idx
    if cap_end:
        bm.faces.new(rings[-1]).material_index = mat_idx
    return rings


def apply_box_uv(bm, scale=6.0, mat_indices=None):
    uv_layer = bm.loops.layers.uv.verify()
    bm.normal_update()
    for f in bm.faces:
        if mat_indices is not None and f.material_index not in mat_indices:
            continue
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ax >= ay:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            loop[uv_layer].uv = (u, v)


def apply_livery_uv(bm, mat_indices=(0,)):
    """
    Seamless tri-planar world-space 2F2F livery atlas mapping across Body_Shell, Greenhouse & Rear details.
    - Bottom half v in [0.02, 0.48]: Side profile (rear Y=-2.35 -> front Y=+2.35, Z=0..1.45)
    - Top half    v in [0.52, 0.98]: Top/Nose/Tail (X=-0.95..+0.95, y_u wraps seamlessly down front chin!)
    """
    uv_layer = bm.loops.layers.uv.verify()
    bm.normal_update()
    for f in bm.faces:
        if f.material_index not in mat_indices:
            continue
        n = f.normal
        c = f.calc_center_median()
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)

        is_front_face = (c.y > 1.80 and n.y > 0.25)
        is_rear_face = (c.y < -1.80 and n.y < -0.25)
        if is_front_face and abs(c.x) < 0.48 and az < 0.85:
            use_side = False
        elif is_front_face and abs(c.x) >= 0.48 and ax > 0.40:
            use_side = True
        elif is_rear_face and ax < 0.62:
            use_side = False
        elif ax > 0.44 and az < 0.72 and ay < 0.84:
            use_side = True
        else:
            use_side = False

        for loop in f.loops:
            co = loop.vert.co
            if use_side:
                u = clamp((co.y + 2.35) / 4.70, 0.01, 0.99)
                v = 0.02 + clamp(co.z / 1.45, 0.0, 1.0) * 0.46
            else:
                u = clamp((co.x + 0.95) / 1.90, 0.01, 0.99)
                if co.y > 1.94 and n.y > 0.25:
                    y_u = 1.94 + (co.y - 1.94) + max(0.0, 0.75 - co.z)
                elif co.y < -1.90 and n.y < -0.25:
                    y_u = -1.90 + (co.y + 1.90) - max(0.0, 0.94 - co.z)
                else:
                    y_u = co.y
                v = 0.52 + clamp((y_u + 3.30) / 6.40, 0.0, 1.0) * 0.46
            loop[uv_layer].uv = (u, v)


def add_3d_text_to_bm(bm, text_str, transform, size=0.04, extrude=0.004, bevel=0.0005, mat_idx=0):
    fc = bpy.data.curves.new(name="_TmpTxtCurve", type='FONT')
    fc.body = text_str
    fc.size = size
    fc.extrude = extrude
    fc.bevel_depth = bevel
    fc.bevel_resolution = 1
    fc.align_x = 'CENTER'
    fc.align_y = 'CENTER'
    fc.resolution_u = 4

    tobj = bpy.data.objects.new("_TmpTxtObj", fc)
    bpy.context.scene.collection.objects.link(tobj)
    bpy.context.view_layer.update()
    ev = tobj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = bpy.data.meshes.new_from_object(ev)
    bpy.data.objects.remove(tobj, do_unlink=True)
    bpy.data.curves.remove(fc, do_unlink=True)

    if len(mesh.vertices) > 0:
        xs = [v.co.x for v in mesh.vertices]
        ys = [v.co.y for v in mesh.vertices]
        zs = [v.co.z for v in mesh.vertices]
        c_off = Vector(((min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, (min(zs) + max(zs)) * 0.5))
        tbm = bmesh.new()
        tbm.from_mesh(mesh)
        bmesh.ops.translate(tbm, vec=-c_off, verts=tbm.verts)
        bmesh.ops.transform(tbm, matrix=transform, verts=tbm.verts)
        for f in tbm.faces:
            f.material_index = mat_idx
        tbm.to_mesh(mesh)
        tbm.free()
        bm.from_mesh(mesh)
    bpy.data.meshes.remove(mesh, do_unlink=True)


# ==============================================================================
# 3. PACKED NUMPY PROCEDURAL TEXTURES (2F2F LIVERY + 2x2 TWILL CARBON WEAVE)
# ==============================================================================
def pack_numpy_image(name, rgba_array, colorspace='sRGB'):
    h, w, _ = rgba_array.shape
    img = bpy.data.images.new(name=name, width=w, height=h, alpha=True, float_buffer=False)
    img.colorspace_settings.name = colorspace
    img.pixels.foreach_set(np.clip(rgba_array, 0.0, 1.0).astype(np.float32).ravel())
    img.pack()
    return img


def create_2f2f_livery_textures(size=2048):
    lin = np.linspace(0.0, 1.0, size, dtype=np.float32)
    uu, vv = np.meshgrid(lin, lin)

    silver_rgb = np.array(hex_to_rgb_srgb("#DDE4EE"), dtype=np.float32)
    blue_rgb = np.array(hex_to_rgb_srgb("#125CEB"), dtype=np.float32)
    blue_hi_rgb = np.array(hex_to_rgb_srgb("#2276FF"), dtype=np.float32)
    dark_edge_rgb = np.array(hex_to_rgb_srgb("#0B3596"), dtype=np.float32)

    def mask_box(val, lo, hi, aa=0.0025):
        return np.clip((val - lo) / aa, 0.0, 1.0) * np.clip((hi - val) / aa, 0.0, 1.0)

    rng = np.random.default_rng(34)
    flake = (rng.random((size // 4, size // 4), dtype=np.float32) - 0.5) * 0.016
    flake = np.repeat(np.repeat(flake, 4, axis=0), 4, axis=1)

    blue_mask = np.zeros((size, size), dtype=np.float32)

    # Bottom half: Side profile
    is_side = vv < 0.50
    y_s = uu * 4.70 - 2.35
    z_s = np.clip((vv - 0.02) / 0.46, 0.0, 1.0) * 1.45

    # Single clean sweeping diagonal slash stripe from upper rear quarter down-forward behind front wheel
    t_diag = np.clip((-y_s + 0.74) / 2.94, 0.0, 1.0)
    z_center = 0.165 + 0.680 * (t_diag ** 0.96)
    half_h = 0.064 + 0.022 * t_diag
    m_diag = (
        mask_box(y_s, -2.27, 0.78, aa=0.02)
        * mask_box(z_s, z_center - half_h, z_center + half_h, aa=0.008)
        * mask_box(np.mod(y_s * 5.8 + z_s * 4.2, 1.0), 0.08, 0.64, aa=0.028)
        * is_side
    )

    # Lower rear-bumper corner & C-West spat diagonal slashes matching 2F2F rear photo
    m_rb_corner = (
        mask_box(y_s, -2.27, -1.62, aa=0.015)
        * mask_box(z_s, 0.12, 0.54, aa=0.010)
        * mask_box(np.mod(y_s * 5.8 + z_s * 4.2, 1.0), 0.08, 0.64, aa=0.028)
        * is_side
    )

    # Lower C-West side-skirt slashes
    m_skirt = (
        mask_box(y_s, -0.95, 0.96, aa=0.015)
        * np.maximum(
            mask_box(z_s, 0.085, 0.132, aa=0.007),
            mask_box(z_s, 0.120, 0.238, aa=0.008) * mask_box(np.mod(y_s * 7.4 + z_s * 5.6, 1.0), 0.06, 0.60, aa=0.03),
        )
        * is_side
    )

    # Front bumper corner vertical/angled blue slashes ahead of front wheel
    m_fb = (
        mask_box(y_s, 1.94, 2.22, aa=0.012)
        * np.maximum(
            mask_box(z_s, 0.095, 0.128, aa=0.007),
            mask_box(z_s, 0.095, 0.268, aa=0.008) * mask_box(np.mod(y_s * 17.0 + z_s * 4.4, 1.0), 0.12, 0.62, aa=0.035),
        )
        * is_side
    )
    blue_mask = np.maximum(blue_mask, np.maximum.reduce([m_diag, m_skirt, m_fb, m_rb_corner]))

    # Top/Front/Rear half: twin stripes wrapping smoothly over hood, nose, chin & trunk
    is_top = vv >= 0.50
    x_t = uu * 1.90 - 0.95
    ax_t = np.abs(x_t)
    yu_t = np.clip((vv - 0.52) / 0.46, 0.0, 1.0) * 6.40 - 3.30

    m_main = mask_box(ax_t, 0.032, 0.188, aa=0.006) * mask_box(yu_t, -3.20, 3.05, aa=0.02) * is_top
    m_dash_1 = (
        mask_box(ax_t, 0.212, 0.278, aa=0.006)
        * mask_box(yu_t, 0.86, 2.98, aa=0.02)
        * mask_box(np.mod(yu_t * 4.8, 1.0), 0.06, 0.60, aa=0.03)
        * is_top
    )
    m_dash_2 = (
        mask_box(ax_t, 0.296, 0.332, aa=0.005)
        * mask_box(yu_t, 1.05, 2.15, aa=0.02)
        * mask_box(np.mod(yu_t * 4.8 + 0.35, 1.0), 0.10, 0.52, aa=0.035)
        * is_top
    )
    m_dash_rear = (
        mask_box(ax_t, 0.212, 0.268, aa=0.006)
        * mask_box(yu_t, -2.26, -1.32, aa=0.02)
        * mask_box(np.mod(yu_t * 5.2, 1.0), 0.10, 0.62, aa=0.035)
        * is_top
    )
    blue_mask = np.maximum(blue_mask, np.maximum.reduce([m_main, m_dash_1, m_dash_2, m_dash_rear]))

    grad = np.clip(0.5 + 0.5 * np.sin(uu * math.pi * 2.0 + vv * math.pi), 0.0, 1.0)[..., None]
    stripe_col = blue_rgb[None, None, :] * (1.0 - 0.18 * grad) + blue_hi_rgb[None, None, :] * (0.18 * grad)

    bm_pad = np.pad(blue_mask, 2, mode='edge')
    dilated = np.maximum.reduce([
        bm_pad[0:size, 2:size + 2], bm_pad[4:size + 4, 2:size + 2],
        bm_pad[2:size + 2, 0:size], bm_pad[2:size + 2, 4:size + 4],
    ])
    edge_mask = np.clip(dilated - blue_mask, 0.0, 1.0) * 0.42

    rgb = silver_rgb[None, None, :] + flake[..., None]
    rgb = rgb * (1.0 - edge_mask[..., None]) + dark_edge_rgb[None, None, :] * edge_mask[..., None]
    rgb = rgb * (1.0 - blue_mask[..., None]) + stripe_col * blue_mask[..., None]

    base_rgba = np.concatenate([np.clip(rgb, 0.0, 1.0), np.ones((size, size, 1), dtype=np.float32)], axis=2)
    rough = 0.16 * (1.0 - blue_mask) + 0.12 * blue_mask
    metal = 0.88 * (1.0 - blue_mask) + 0.38 * blue_mask
    orm_rgba = np.stack([np.ones_like(rough), rough, metal, np.ones_like(rough)], axis=2)
    return (
        pack_numpy_image("R34_Livery_BaseColor", base_rgba, colorspace='sRGB'),
        pack_numpy_image("R34_Livery_ORM", orm_rgba, colorspace='Non-Color'),
    )


def create_carbon_weave_textures(size=256):
    y_idx, x_idx = np.meshgrid(np.arange(size), np.arange(size), indexing='ij')
    cell = 16.0
    u, v = (x_idx / cell) % 4.0, (y_idx / cell) % 4.0
    is_warp = (((np.floor(u) + np.floor(v)) % 4.0) < 2.0).astype(np.float32)
    strand_h = np.where(is_warp > 0.5, np.sin(np.mod(u, 1.0) * math.pi), np.sin(np.mod(v, 1.0) * math.pi))
    shade = (0.65 + 0.35 * strand_h) * (0.78 + 0.22 * is_warp)
    dark = np.array(hex_to_rgb_srgb("#0E1014"), dtype=np.float32)
    light = np.array(hex_to_rgb_srgb("#323844"), dtype=np.float32)
    rgb = dark[None, None, :] * (1.0 - shade[..., None]) + light[None, None, :] * shade[..., None]
    base_rgba = np.concatenate([np.clip(rgb, 0.0, 1.0), np.ones((size, size, 1), dtype=np.float32)], axis=2)
    rough = 0.22 * is_warp + 0.42 * (1.0 - is_warp)
    metal = 0.16 * is_warp + 0.06 * (1.0 - is_warp)
    orm_rgba = np.stack([np.ones_like(rough), rough, metal, np.ones_like(rough)], axis=2)
    return (
        pack_numpy_image("R34_Carbon_BaseColor", base_rgba, colorspace='sRGB'),
        pack_numpy_image("R34_Carbon_ORM", orm_rgba, colorspace='Non-Color'),
    )


# ==============================================================================
# 4. MATERIALS (BLENDER 5.2 PRINCIPLED BSDF)
# ==============================================================================
def make_principled_mat(name, base_color, metallic=0.0, roughness=0.5,
                        coat=0.0, coat_roughness=0.05,
                        emission_color=None, emission_strength=0.0,
                        ior=1.45, alpha=1.0, specular=0.5):
    mat = bpy.data.materials.new(name=name)
    nt = ensure_nodes(mat)
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def set_in(k, v):
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v

    set_in("Base Color", base_color)
    set_in("Metallic", metallic)
    set_in("Roughness", roughness)
    set_in("Coat Weight", coat)
    set_in("Coat Roughness", coat_roughness)
    set_in("IOR", ior)
    set_in("Alpha", alpha)
    set_in("Specular IOR Level", specular)
    if emission_color is not None and emission_strength > 0.0:
        set_in("Emission Color", emission_color)
        set_in("Emission Strength", emission_strength)
    if alpha < 1.0 and hasattr(mat, "surface_render_method"):
        try:
            mat.surface_render_method = 'BLENDED'
        except Exception:
            pass
    return mat


def make_textured_pbr_mat(name, img_col, img_orm, coat=0.95, coat_roughness=0.03):
    mat = bpy.data.materials.new(name=name)
    nt = ensure_nodes(mat)
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_col = nt.nodes.new("ShaderNodeTexImage")
    tex_col.image = img_col
    nt.links.new(tex_col.outputs["Color"], bsdf.inputs["Base Color"])

    tex_orm = nt.nodes.new("ShaderNodeTexImage")
    tex_orm.image = img_orm
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tex_orm.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = coat_roughness
    return mat


def build_materials(clay_mode=False):
    mats = {}
    if not clay_mode:
        liv_col, liv_orm = create_2f2f_livery_textures(size=2048)
        mats["body_livery"] = make_textured_pbr_mat("R34_2F2F_Livery", liv_col, liv_orm, coat=0.96, coat_roughness=0.025)
        mats["body_silver"] = make_principled_mat("R34_Silver_Metallic", hex_to_rgba("#DDE4EE"), 0.88, 0.16, coat=0.96, coat_roughness=0.025)
        mats["stripe_blue"] = make_principled_mat("R34_2F2F_Blue", hex_to_rgba("#125CEB"), 0.45, 0.13, coat=0.95, coat_roughness=0.03)
        carb_col, carb_orm = create_carbon_weave_textures(size=256)
        mats["carbon_black"] = make_textured_pbr_mat("R34_Carbon_Trim", carb_col, carb_orm, coat=0.55, coat_roughness=0.08)
        mats["matte_black"] = make_principled_mat("R34_Matte_Black", hex_to_rgba("#0E1014"), 0.05, 0.78)
        mats["rubber_trim"] = make_principled_mat("R34_Rubber_Trim", hex_to_rgba("#121418"), 0.02, 0.68)
        mats["glass"] = make_principled_mat(
            "R34_Tinted_Glass", hex_to_rgba("#0E1824"), 0.04, 0.04,
            coat=0.45, coat_roughness=0.03, ior=1.50, alpha=0.36, specular=0.45,
        )
        mats["headlight_housing"] = make_principled_mat("R34_Headlight_ChromeHousing", hex_to_rgba("#D4DCE6"), 0.96, 0.12)
        mats["headlight_led"] = make_principled_mat("R34_Headlight_LED", hex_to_rgba("#F2F8FF"), 0.0, 0.06, emission_color=hex_to_rgba("#D8ECFF"), emission_strength=12.0)
        mats["headlight_lens"] = make_principled_mat("R34_Headlight_Lens", hex_to_rgba("#E4EEF8"), 0.05, 0.03, coat=1.0, coat_roughness=0.015, alpha=0.18)
        mats["turn_signal"] = make_principled_mat("R34_Turn_Signal", hex_to_rgba("#E05400"), 0.04, 0.10, coat=1.0, coat_roughness=0.02, emission_color=hex_to_rgba("#FF6200"), emission_strength=4.2)
        mats["clear_signal"] = make_principled_mat("R34_Clear_Signal", hex_to_rgba("#D9E0E8"), 0.55, 0.16, coat=0.92)
        mats["reverse_light"] = make_principled_mat("R34_Reverse_Light", hex_to_rgba("#EDF2F7"), 0.12, 0.14, coat=0.85, emission_color=hex_to_rgba("#F5F8FC"), emission_strength=1.4)
        mats["taillight_red"] = make_principled_mat("R34_Taillight_Red", hex_to_rgba("#6E0206"), 0.05, 0.08, coat=1.0, coat_roughness=0.015, emission_color=hex_to_rgba("#A80208"), emission_strength=2.0)
        mats["taillight_core"] = make_principled_mat("R34_Taillight_Core", hex_to_rgba("#B0050A"), 0.02, 0.07, coat=1.0, coat_roughness=0.015, emission_color=hex_to_rgba("#DC080E"), emission_strength=3.0)
        mats["taillight_bezel"] = make_principled_mat("R34_Taillight_Bezel", hex_to_rgba("#16181E"), 0.35, 0.26)
        mats["intercooler"] = make_principled_mat("R34_Intercooler_Alum", hex_to_rgba("#CBD2DA"), 0.94, 0.24)
        mats["chrome"] = make_principled_mat("R34_Chrome", hex_to_rgba("#F2F6FA"), 1.0, 0.06)
        mats["rim_face"] = make_principled_mat("R34_Rim_HyperChrome", hex_to_rgba("#E8EDF4"), 0.94, 0.16, coat=0.58, coat_roughness=0.05)
        mats["exhaust_tip"] = make_principled_mat("R34_Exhaust_Titanium", hex_to_rgba("#DAE2EC"), 0.98, 0.10)
        mats["exhaust_burnt_blue"] = make_principled_mat("R34_Exhaust_BurntBlue", hex_to_rgba("#2B6CE6"), 0.96, 0.14)
        mats["badge_red"] = make_principled_mat("R34_GTR_Red", hex_to_rgba("#DC1422"), 0.45, 0.18, emission_color=hex_to_rgba("#DC1422"), emission_strength=0.5)
        mats["tire_rubber"] = make_principled_mat("R34_Tire_Rubber", hex_to_rgba("#121417"), 0.0, 0.76)
        mats["brake_rotor"] = make_principled_mat("R34_Brake_Rotor", hex_to_rgba("#9097A0"), 0.92, 0.26)
        mats["brake_caliper"] = make_principled_mat("R34_Brembo_YellowGold", hex_to_rgba("#F0B418"), 0.68, 0.18, coat=0.85, coat_roughness=0.04)
        mats["interior_dark"] = make_principled_mat("R34_Interior_Alcantara", hex_to_rgba("#181B22"), 0.02, 0.82)
        mats["seat_blue"] = make_principled_mat("R34_Bride_Blue", hex_to_rgba("#1749C8"), 0.05, 0.72)
        mats["cage_blue"] = make_principled_mat("R34_RollCage_Blue", hex_to_rgba("#1258E0"), 0.72, 0.20, coat=0.85, coat_roughness=0.05)
        mats["mfd_screen"] = make_principled_mat("R34_MFD_Screen", hex_to_rgba("#0E2B5C"), 0.1, 0.12, emission_color=hex_to_rgba("#2B8CFF"), emission_strength=2.2)
        mats["plate_white"] = make_principled_mat("R34_Plate_White", hex_to_rgba("#ECEEEB"), 0.12, 0.32, coat=0.45)
        mats["plate_green"] = make_principled_mat("R34_Plate_JDMGreen", hex_to_rgba("#0F4A2E"), 0.18, 0.34)
    else:
        fixed_clay = {
            "body_livery": "#E99F84", "body_silver": "#E99F84", "stripe_blue": "#6CA8E8",
            "carbon_black": "#7FA996", "matte_black": "#96908A", "rubber_trim": "#85808F",
            "glass": "#78B2D4", "headlight_housing": "#C8BDD8", "headlight_led": "#FFF2C2",
            "headlight_lens": "#DCEBF7", "turn_signal": "#F2B05E", "clear_signal": "#DCE4EC",
            "reverse_light": "#EBF0F4", "taillight_red": "#E37486", "taillight_core": "#EE98A0",
            "taillight_bezel": "#9E94AD", "intercooler": "#C2CED8", "chrome": "#DDE3EA",
            "rim_face": "#ECCB82", "exhaust_tip": "#CBB096", "exhaust_burnt_blue": "#7FAEE8",
            "badge_red": "#E87A7A", "tire_rubber": "#747B86", "brake_rotor": "#B8C2CC",
            "brake_caliper": "#E8BA6A", "interior_dark": "#8D8B94", "seat_blue": "#6CA8E8",
            "cage_blue": "#7FB5EE", "mfd_screen": "#9CCCF2", "plate_white": "#EFECE6",
            "plate_green": "#7FA996",
        }
        for k, col_hex in fixed_clay.items():
            mats[k] = make_principled_mat(
                f"Clay_{k}", hex_to_rgba(col_hex), 0.0, 0.70, coat=0.0,
                alpha=0.22 if k == "headlight_lens" else 1.0,
            )
    return mats


# ==============================================================================
# 5. ANALYTICAL 3D CLASS-A R34 SURFACE FIELD (DEFORMS WATER-TIGHT ALL-QUAD CAGE)
# ==============================================================================
def r34_body_heights(y):
    """Exact real BNR34 lower rockers, proud gently sloping hood, rising beltline & horizontal trunk deck."""
    z_bot = GROUND_CLEARANCE + 0.004
    if y < -1.78:
        z_bot = GROUND_CLEARANCE + 0.022 * smoothstep(-1.78, -2.255, y)

    if y >= 0.82:
        # Proud gently sloping BNR34 hood from cowl (0.885) -> nose edge (0.745)
        t = clamp((y - 0.82) / (2.255 - 0.82), 0.0, 1.0)
        z_belt = 0.885 - 0.140 * (t ** 1.45)
        z_crown = z_belt + 0.030 + 0.020 * bump(y, 1.52, 0.60, power=1.4)
    elif y >= -1.29:
        t = (0.82 - y) / (0.82 - (-1.29))
        z_belt = 0.885 + 0.070 * t
        z_crown = z_belt + 0.025
    else:
        t = clamp((-1.29 - y) / (2.255 - 1.29), 0.0, 1.0)
        z_belt = 0.955 - 0.015 * (t ** 1.25)
        z_crown = z_belt + 0.020 * (1.0 - 0.30 * t)
    return z_bot, z_belt, z_crown


def r34_planform_front_y(ax, hw_ref=0.750, y_center=2.245):
    s = clamp(ax / max(hw_ref, 0.001), 0.0, 1.0)
    return y_center - 0.135 * (s ** 2.35)


def r34_planform_rear_y(ax, hw_ref=0.780, y_center=-2.255):
    s = clamp(ax / max(hw_ref, 0.001), 0.0, 1.0)
    return y_center + 0.095 * (s ** 2.20)


def r34_body_point(sx, sy, sz):
    """
    Maps normalized cube boundary coordinates (sx, sy, sz) in [-1, 1]^3
    to a sleek Class-A C-West widebody BNR34 unibody shell!
    Tuned so front/rear widebody fenders fully cover 1.48/1.50m track tires
    and rear face carries the authentic BNR34 bumper shelf step.
    """
    ax = abs(sx)
    sign_x = 1.0 if sx >= 0 else -1.0
    zf = (sz + 1.0) * 0.5

    y_lin = lerp(-2.255, 2.255, (sy + 1.0) * 0.5)
    z_bot, z_belt, z_crown = r34_body_heights(y_lin)
    z_approx = lerp(z_bot, z_belt, zf)

    # Rounded planform ONLY past the wheel arches so tires sit flush inside fenders!
    t_f = smoothstep(1.58, 2.255, y_lin)
    t_r = smoothstep(-1.72, -2.255, y_lin)

    y_sweep_f = -0.135 * (ax ** 2.35) * t_f
    y_sweep_r = 0.095 * (ax ** 2.20) * t_r

    # Swept C-West front chin + authentic sculpted BNR34 rear bumper shelf & twin contour ribs
    rear_w = smoothstep(-0.74, -0.96, sy)
    chin_fwd = 0.028 * smoothstep(0.74, 1.0, sy) * ((1.0 - zf) ** 1.45) * (1.0 - 0.30 * ax * ax)
    rear_tuck = 0.032 * rear_w * ((1.0 - zf) ** 1.85)
    upper_belly = -0.012 * math.sin(clamp((zf - 0.57) / 0.43, 0.0, 1.0) * math.pi) * rear_w
    rear_upper_fwd = (0.072 * smoothstep(0.525, 0.585, zf) + 0.022 * smoothstep(0.58, 1.0, zf)) * rear_w + upper_belly
    rear_rib1 = -0.020 * rear_w * smoothstep(0.45, 0.51, zf) * (1.0 - smoothstep(0.525, 0.555, zf))
    rear_rib2 = -0.014 * rear_w * smoothstep(0.20, 0.40, zf) * (1.0 - smoothstep(0.45, 0.52, zf))
    nose_bulge = 0.008 * smoothstep(0.80, 1.0, sy) * math.sin(zf * math.pi)
    y = y_lin + y_sweep_f + y_sweep_r + chin_fwd + rear_tuck + rear_upper_fwd + rear_rib1 + rear_rib2 + nose_bulge

    # Athletic coke-bottle waist + FULL-COVERAGE 3D spherical widebody fender blisters!
    waist = 0.032 * bump(y_lin, 0.02, 0.90, power=1.5)
    base_hw = 0.858 - waist - 0.105 * (t_f ** 1.75) - 0.072 * (t_r ** 2.0)

    d_f = math.hypot((y_lin - Y_FRONT_AXLE) / 0.60, (z_approx - (Z_AXLE + 0.07)) / 0.50)
    d_r = math.hypot((y_lin - Y_REAR_AXLE) / 0.62, (z_approx - (Z_AXLE + 0.06)) / 0.48)
    blister_f = 0.086 * (max(0.0, 1.0 - d_f * d_f) ** 1.45)
    blister_r = 0.080 * (max(0.0, 1.0 - d_r * d_r) ** 1.45)

    hw = min(HALF_WID + 0.012, base_hw + max(blister_f, blister_r))

    # Convex side tumblehome + subtle rear bumper corner wrap & C-West corner spats
    tumble_in = 0.086 * (smoothstep(0.68, 1.0, zf) ** 1.45)
    tumble_in *= (1.0 - 0.42 * clamp(max(blister_f, blister_r) / 0.080, 0.0, 1.0))
    mid_swell = 0.022 * math.sin(zf * math.pi)
    rocker_in = 0.026 * ((1.0 - smoothstep(0.0, 0.24, zf)) ** 1.6)
    in_skirt = 1.0 if (-0.98 < y_lin < 1.02) else 0.0
    skirt_flare = 0.022 * bump(y_lin, 0.02, 1.02, power=0.6) * ((1.0 - smoothstep(0.0, 0.24, zf)) ** 1.3) * in_skirt
    rear_bumper_x = 0.012 * smoothstep(-1.62, -2.08, y_lin) * (1.0 - smoothstep(0.525, 0.585, zf))
    rear_spat_x = 0.018 * smoothstep(-1.60, -2.10, y_lin) * (1.0 - smoothstep(0.06, 0.24, zf))
    hw_z = hw - tumble_in + mid_swell - rocker_in + skirt_flare + rear_bumper_x + rear_spat_x

    x = sign_x * hw_z * (ax ** 0.96 if ax > 0 else 0.0)

    z_top_at_x = lerp(z_belt, z_crown, max(0.0, 1.0 - (ax ** 2.20)))
    if 0.88 < y_lin < 2.10:
        ridge = 0.009 * math.exp(-((ax - 0.36) / 0.11) ** 2) * bump(y_lin, 1.50, 0.58, power=1.4)
        z_top_at_x += ridge

    shoulder_roll = 0.032 * (ax ** 4.0) * smoothstep(0.76, 1.0, zf)
    bottom_roll = 0.012 * (ax ** 3.5) * (1.0 - smoothstep(0.0, 0.16, zf))
    z = lerp(z_bot, z_top_at_x, zf) - shoulder_roll + bottom_roll

    z -= 0.020 * (smoothstep(0.92, 1.0, sy) ** 1.6) * smoothstep(0.72, 1.0, zf)
    z -= 0.012 * (smoothstep(-0.92, -1.0, sy) ** 1.6) * smoothstep(0.76, 1.0, zf)
    return Vector((x, y, z))


def hood_surface_z(x, y):
    """Approximates exact subdivided top surface Z on hood/trunk for flush mounting."""
    z_bot, z_belt, z_crown = r34_body_heights(y)
    t_f = smoothstep(1.68, 2.255, y)
    t_r = smoothstep(-1.72, -2.255, y)
    hw_approx = max(0.55, 0.858 - 0.112 * (t_f ** 2.0) - 0.072 * (t_r ** 2.0) - 0.068)
    ax = clamp(abs(x) / hw_approx, 0.0, 1.0)
    z = lerp(z_belt, z_crown, max(0.0, 1.0 - (ax ** 2.20))) - 0.032 * (ax ** 4.0)
    if 0.88 < y < 2.10:
        z += 0.009 * math.exp(-((ax - 0.36) / 0.11) ** 2) * bump(y, 1.50, 0.58, power=1.4)
    return z


# ==============================================================================
# 6. ROUNDED-CORNER MANIFOLD BOOLEAN CUTTERS
# ==============================================================================
def make_rounded_profile_2d(w, h, r_corner=0.03, taper_top=1.0, segs=6):
    """Creates a smooth closed 2D rounded rectangle or trapezoid centered at (0,0)."""
    r = min(r_corner, w * 0.42, h * 0.42)
    hw_b, hw_t, hh = w * 0.5, w * 0.5 * taper_top, h * 0.5
    corners = [
        ( hw_b - r, -hh + r, -math.pi * 0.5, 0.0),
        ( hw_t - r,  hh - r,  0.0, math.pi * 0.5),
        (-hw_t + r,  hh - r,  math.pi * 0.5, math.pi),
        (-hw_b + r, -hh + r,  math.pi, math.pi * 1.5),
    ]
    pts = []
    for cx, cy, a0, a1 in corners:
        for k in range(segs + 1):
            ang = lerp(a0, a1, k / segs)
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return pts


def make_rounded_cutter(name, pts_2d, depth, xform, mat):
    bm = bmesh.new()
    hd = depth * 0.5
    vb = [bm.verts.new((x, y, -hd)) for (x, y) in pts_2d]
    vt = [bm.verts.new((x, y,  hd)) for (x, y) in pts_2d]
    bm.faces.new(list(reversed(vb))).material_index = 0
    bm.faces.new(vt).material_index = 0
    n = len(pts_2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vb[i], vb[j], vt[j], vt[i])).material_index = 0
    bmesh.ops.transform(bm, matrix=xform, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def make_cyl_cutter(name, center, radius, depth, rot_mat, mat, segs=48):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=radius, radius2=radius, depth=depth,
        matrix=Matrix.Translation(center) @ rot_mat,
    )
    for f in bm.faces:
        f.material_index = 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def apply_bool_diff(target_obj, cutter_obj):
    mod = target_obj.modifiers.new(name="BoolCut", type='BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.solver = 'EXACT'
    mod.object = cutter_obj
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter_obj, do_unlink=True)


# ==============================================================================
# 7. UNIFIED CLASS-A SUBSURF UNIBODY SHELL + BOOLEAN CUTOUTS + LIPS + VENTS
# ==============================================================================
def build_body_shell(col, mats):
    """Creates ONE watertight all-quad subdivided cube cage -> r34_body_point -> SUBSURF(2) -> exact rounded booleans."""
    bm = bmesh.new()
    z_fracs = [0.00, 0.08, 0.17, 0.28, 0.40, 0.48, 0.53, 0.57, 0.63, 0.72, 0.82, 0.92, 1.00]
    nx, ny, nz = 12, 32, len(z_fracs) - 1

    def v_grid(i, j, k):
        return r34_body_point(-1.0 + 2.0 * i / nx, -1.0 + 2.0 * j / ny, -1.0 + 2.0 * z_fracs[k])

    # Create only boundary vertices uniquely keyed by (i, j, k)
    vmap = {}

    def get_v(i, j, k):
        key = (i, j, k)
        if key not in vmap:
            vmap[key] = bm.verts.new(v_grid(i, j, k))
        return vmap[key]

    # Top (k=nz) & Bottom (k=0)
    for i in range(nx):
        for j in range(ny):
            bm.faces.new((get_v(i, j, nz), get_v(i + 1, j, nz), get_v(i + 1, j + 1, nz), get_v(i, j + 1, nz)))
            bm.faces.new((get_v(i + 1, j, 0), get_v(i, j, 0), get_v(i, j + 1, 0), get_v(i + 1, j + 1, 0)))
    # Front (j=ny) & Rear (j=0)
    for i in range(nx):
        for k in range(nz):
            bm.faces.new((get_v(i, ny, k), get_v(i + 1, ny, k), get_v(i + 1, ny, k + 1), get_v(i, ny, k + 1)))
            bm.faces.new((get_v(i + 1, 0, k), get_v(i, 0, k), get_v(i, 0, k + 1), get_v(i + 1, 0, k + 1)))
    # Right (i=nx) & Left (i=0)
    for j in range(ny):
        for k in range(nz):
            bm.faces.new((get_v(nx, j, k), get_v(nx, j + 1, k), get_v(nx, j + 1, k + 1), get_v(nx, j, k + 1)))
            bm.faces.new((get_v(0, j + 1, k), get_v(0, j, k), get_v(0, j, k + 1), get_v(0, j + 1, k + 1)))

    # Controlled automotive creases: crisp beltline, taut rear trunk trailing edge & clean lower sill!
    crease_layer = bm.edges.layers.float.new("crease_edge")
    for e in bm.edges:
        vs = e.verts
        if all(abs(v.co.z - r34_body_heights(v.co.y)[1]) < 0.085 and abs(v.co.x) > 0.64 for v in vs):
            e[crease_layer] = 0.50
        elif all(v.co.y < r34_planform_rear_y(abs(v.co.x), y_center=-2.14) and v.co.z > 0.88 for v in vs):
            e[crease_layer] = 0.72  # taut curved BNR34 trunk deck trailing lip!
        elif all(v.co.y < -1.68 and 0.53 <= v.co.z <= 0.585 for v in vs):
            e[crease_layer] = 0.68  # crisp horizontal BNR34 rear bumper shelf lip!
        elif all(v.co.y < -1.72 and v.co.z < 0.19 for v in vs):
            e[crease_layer] = 0.65  # crisp lower rear bumper/spat edge!
        else:
            e[crease_layer] = 0.0

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.material_index = 0

    body_obj = create_mesh_object(
        "Body_Shell", bm, col,
        materials=[mats["body_livery"], mats["matte_black"], mats["carbon_black"]],
        smooth=True,
    )

    # Apply Class-A Catmull-Clark SUBSURF(2) FIRST so body shell is liquid smooth!
    apply_subsurf(body_obj, levels=2)

    # Pre-assign dark matte_black material to ALL boolean cutters so carved interiors are cleanly dark!
    dark_mat = mats["matte_black"]
    rot_x_axis = Matrix.Rotation(math.pi / 2.0, 4, 'Y')
    rot_y_axis = Matrix.Rotation(math.pi / 2.0, 4, 'X')

    # 1. Four tight slammed circular wheel arches (72-segment smooth!)
    for y_axle, track in ((Y_FRONT_AXLE, FRONT_TRACK), (Y_REAR_AXLE, REAR_TRACK)):
        for side in (-1.0, 1.0):
            cutter = make_cyl_cutter(
                "ArchCut", Vector((side * (track * 0.5 + 0.14), y_axle, Z_AXLE)),
                ARCH_RADIUS, 0.56, rot_x_axis, dark_mat, segs=64,
            )
            apply_bool_diff(body_obj, cutter)

    # 2. Rounded-corner trapezoidal C-West central intercooler mouth
    ic_pts = make_rounded_profile_2d(0.86, 0.245, r_corner=0.042, taper_top=0.88, segs=5)
    apply_bool_diff(body_obj, make_rounded_cutter(
        "ICCut", ic_pts, 0.28, Matrix.Translation((0.0, 2.23, 0.275)) @ rot_y_axis, dark_mat,
    ))

    # 3. Flanking rounded brake-cooling ducts (clean C-West opening!)
    bd_pts = make_rounded_profile_2d(0.21, 0.20, r_corner=0.035, taper_top=0.86, segs=4)
    for side in (-1.0, 1.0):
        rot_bd = Matrix.Rotation(side * math.radians(-16.0), 4, 'Z')
        apply_bool_diff(body_obj, make_rounded_cutter(
            "BrakeCut", bd_pts, 0.28, Matrix.Translation((side * 0.58, 2.20, 0.275)) @ rot_bd @ rot_y_axis, dark_mat,
        ))

    # 4. Recessed wrap-around taller R34 headlight pockets & trapezoidal upper GT-R grille pocket
    gr_pts = make_rounded_profile_2d(0.58, 0.098, r_corner=0.018, taper_top=0.90, segs=4)
    apply_bool_diff(body_obj, make_rounded_cutter(
        "GrilleCut", gr_pts, 0.28, Matrix.Translation((0.0, 2.23, 0.625)) @ rot_y_axis, dark_mat,
    ))
    hl_pts = make_rounded_profile_2d(0.37, 0.125, r_corner=0.022, taper_top=0.95, segs=4)
    for side in (-1.0, 1.0):
        rot_hl = Matrix.Rotation(side * math.radians(-14.0), 4, 'Z')
        apply_bool_diff(body_obj, make_rounded_cutter(
            "HeadlightCut", hl_pts, 0.36, Matrix.Translation((side * 0.495, 2.20, 0.630)) @ rot_hl @ rot_y_axis, dark_mat,
        ))

    # 5. Front fender 3-slat gill vent recessed bays (cleanly above side skirt)
    fv_pts = make_rounded_profile_2d(0.165, 0.215, r_corner=0.022, taper_top=0.96, segs=4)
    for side in (-1.0, 1.0):
        apply_bool_diff(body_obj, make_rounded_cutter(
            "FenderVentCut", fv_pts, 0.14, Matrix.Translation((side * 0.92, 0.90, 0.390)) @ rot_x_axis, dark_mat,
        ))

    # 6. Rear recessed license plate pocket, curved reverse/fog pockets, diffuser bay & wrapped taillight pockets
    pl_pts = make_rounded_profile_2d(0.40, 0.195, r_corner=0.020, taper_top=0.96, segs=4)
    apply_bool_diff(body_obj, make_rounded_cutter(
        "PlateCut", pl_pts, 0.18, Matrix.Translation((0.0, -2.265, 0.375)) @ rot_y_axis, dark_mat,
    ))
    rv_pts = make_rounded_profile_2d(0.108, 0.056, r_corner=0.010, taper_top=0.98, segs=3)
    for side in (-1.0, 1.0):
        rot_rv = Matrix.Rotation(side * math.radians(6.0), 4, 'Z') @ rot_y_axis
        ry_rv = r34_planform_rear_y(0.275, y_center=-2.255)
        apply_bool_diff(body_obj, make_rounded_cutter(
            "RevCut", rv_pts, 0.14, Matrix.Translation((side * 0.275, ry_rv, 0.380)) @ rot_rv, dark_mat,
        ))
    df_pts = make_rounded_profile_2d(1.14, 0.185, r_corner=0.032, taper_top=0.94, segs=4)
    apply_bool_diff(body_obj, make_rounded_cutter(
        "DiffCut", df_pts, 0.26, Matrix.Translation((0.0, -2.240, 0.175)) @ rot_y_axis, dark_mat,
    ))
    for side in (-1.0, 1.0):
        for xp, rad, ang_deg in ((side * 0.540, 0.090, 10.0), (side * 0.345, 0.066, 6.0)):
            yp = r34_planform_rear_y(abs(xp), y_center=-2.178)
            rot_tl = Matrix.Rotation(side * math.radians(ang_deg), 4, 'Z') @ rot_y_axis
            apply_bool_diff(body_obj, make_cyl_cutter(
                "TailCut", Vector((xp, yp - 0.015, 0.765)), rad, 0.10, rot_tl, dark_mat, segs=36,
            ))

    # 7. Dark interior cabin tub cutout so RHD interior seats & roll cage sit inside a real well
    cab_pts = make_rounded_profile_2d(1.30, 1.81, r_corner=0.08, taper_top=1.0, segs=4)
    apply_bool_diff(body_obj, make_rounded_cutter(
        "CabinWellCut", cab_pts, 0.80, Matrix.Translation((0.0, -0.245, 0.75)), dark_mat,
    ))

    # Re-apply tri-planar 2F2F livery UV cleanly AFTER booleans, mark ONLY crisp boolean lips sharp!
    bm_post = bmesh.new()
    bm_post.from_mesh(body_obj.data)
    apply_livery_uv(bm_post, mat_indices=(0,))
    bm_post.to_mesh(body_obj.data)
    bm_post.free()

    set_smooth_shading(body_obj.data, True)
    mark_sharp_by_angle(body_obj.data, angle_deg=50.0)
    add_weighted_normal(body_obj)
    return body_obj


# ==============================================================================
# 8. UNIFIED HOLLOW C2 SUBSURF(2) CANOPY + FLUSH RECESSED GLASS & B-PILLARS
# ==============================================================================
CANOPY_Y_MIN = -1.65
CANOPY_Y_MAX = 0.91


def r34_canopy_z(y_base):
    """Exact real BNR34 coupe canopy centerline blended by cubic C2 smooth-min (ZERO kinks!)."""
    z_a = 1.352 - 0.605 * (y_base - 0.11)                     # straight 31.2 deg A-pillar rake
    z_r = 1.344 - 0.016 * ((y_base + 0.34) / 0.48) ** 2       # long taut subtly crowned roof
    z_c = 1.352 + 0.465 * (y_base + 0.78)                     # straight 24.9 deg muscular C-pillar
    return smin(smin(z_a, z_r, 0.17), z_c, 0.19)


def r34_canopy_hw_belt(y_base):
    """Matches Body_Shell upper shoulder width cleanly and tucks flush at cowl & deck ends."""
    tuck_r = 0.030 * smoothstep(-1.25, -1.65, y_base)
    tuck_f = 0.025 * smoothstep(0.65, 0.91, y_base)
    return 0.738 - 0.024 * bump(y_base, 0.02, 0.90, power=1.5) - tuck_r - tuck_f


def r34_canopy_point(sx, sy, sz, shrink=0.0):
    """
    Maps normalized cube boundary (sx, sy, sz) in [-1, 1]^3 to ONE watertight
    Class-A BNR34 coupe canopy (roof + A-pillars + broad C-pillars + cowl/deck fade).
    When shrink > 0.0, offsets strictly inward along perpendicular slope normal so
    CanopyHollow produces uniform ~4.0cm hollow pillar wall thickness!
    """
    ax = abs(sx)
    sign_x = 1.0 if sx >= 0 else -1.0
    zf = (sz + 1.0) * 0.5

    y_base = lerp(CANOPY_Y_MIN, CANOPY_Y_MAX, (sy + 1.0) * 0.5)
    z_belt = r34_body_heights(y_base)[1]
    z_raw = r34_canopy_z(y_base)
    z_center = max(z_raw, z_belt - 0.030)

    h_above = max(0.0, z_center - z_belt)
    roof_frac = clamp(h_above / 0.44, 0.0, 1.0)

    hw_belt = r34_canopy_hw_belt(y_base)
    hw_top = lerp(hw_belt - 0.008, 0.565, roof_frac ** 0.85)
    hw_z = lerp(hw_belt, hw_top, zf ** 0.92) + 0.015 * math.sin(zf * math.pi)

    # Gentle continuous longitudinal planform curve shared across roof & glass (ZERO visor beak!)
    cy = lerp(-0.026, 0.032, (sy + 1.0) * 0.5)
    y = y_base + cy * (1.0 - ax * ax)

    z_bot = z_belt - 0.045
    z_roof_x = z_center - 0.024 * (ax ** 2.2) * roof_frac
    shoulder = 0.016 * (ax ** 4.0) * smoothstep(0.70, 1.0, zf) * roof_frac
    end_dive = 0.012 * smoothstep(0.86, 1.0, sy)
    z_top = z_roof_x - shoulder - end_dive

    if shrink > 0.0:
        dz_dy = (r34_canopy_z(y_base + 0.01) - r34_canopy_z(y_base - 0.01)) / 0.02
        norm_z = shrink * math.sqrt(1.0 + dz_dy * dz_dy)
        hw_z = max(0.05, hw_z - shrink)
        z_bot = 0.30
        z_top = max(z_bot + 0.02, z_top - norm_z)

    x = sign_x * hw_z * (ax ** 0.96 if ax > 0 else 0.0)
    z = lerp(z_bot, z_top, zf)
    return Vector((x, y, z))


def canopy_outer_surface(y_val, sx):
    """Samples exact outer canopy roof/windshield/backlight surface at world Y & normalized sx."""
    sy = clamp(2.0 * (y_val - CANOPY_Y_MIN) / (CANOPY_Y_MAX - CANOPY_Y_MIN) - 1.0, -1.0, 1.0)
    return r34_canopy_point(sx, sy, 1.0, shrink=0.0)


def canopy_side_hw(y_val, z_val):
    """Exact horizontal outer half-width X of canopy side wall at (y_val, z_val)."""
    z_belt = r34_body_heights(y_val)[1]
    z_bot = z_belt - 0.045
    z_center = max(r34_canopy_z(y_val), z_belt - 0.030)
    roof_frac = clamp(max(0.0, z_center - z_belt) / 0.44, 0.0, 1.0)
    z_top = z_center - 0.040 * roof_frac
    zf = clamp((z_val - z_bot) / max(z_top - z_bot, 0.01), 0.0, 1.0)
    hw_belt = r34_canopy_hw_belt(y_val)
    hw_top = lerp(hw_belt - 0.008, 0.565, roof_frac ** 0.85)
    return lerp(hw_belt, hw_top, zf ** 0.92) + 0.015 * math.sin(zf * math.pi)


def make_all_quad_cage_obj(name, nx, ny, nz, pt_fn, mat_list, crease_bottom=0.0):
    bm = bmesh.new()
    vmap = {}

    def get_v(i, j, k):
        key = (i, j, k)
        if key not in vmap:
            vmap[key] = bm.verts.new(pt_fn(-1.0 + 2.0 * i / nx, -1.0 + 2.0 * j / ny, -1.0 + 2.0 * k / nz))
        return vmap[key]

    for i in range(nx):
        for j in range(ny):
            bm.faces.new((get_v(i, j, nz), get_v(i + 1, j, nz), get_v(i + 1, j + 1, nz), get_v(i, j + 1, nz)))
            bm.faces.new((get_v(i + 1, j, 0), get_v(i, j, 0), get_v(i, j + 1, 0), get_v(i + 1, j + 1, 0)))
    for i in range(nx):
        for k in range(nz):
            bm.faces.new((get_v(i, ny, k), get_v(i + 1, ny, k), get_v(i + 1, ny, k + 1), get_v(i, ny, k + 1)))
            bm.faces.new((get_v(i + 1, 0, k), get_v(i, 0, k), get_v(i, 0, k + 1), get_v(i + 1, 0, k + 1)))
    for j in range(ny):
        for k in range(nz):
            bm.faces.new((get_v(nx, j, k), get_v(nx, j + 1, k), get_v(nx, j + 1, k + 1), get_v(nx, j, k + 1)))
            bm.faces.new((get_v(0, j + 1, k), get_v(0, j, k), get_v(0, j, k + 1), get_v(0, j + 1, k + 1)))

    if crease_bottom > 0.0:
        cl = bm.edges.layers.float.new("crease_edge")
        for e in bm.edges:
            if all(v.co.z <= r34_body_heights(v.co.y)[1] - 0.032 for v in e.verts):
                e[cl] = crease_bottom
            else:
                e[cl] = 0.0

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.material_index = 0
    return create_mesh_object(name, bm, bpy.context.scene.collection, materials=mat_list, smooth=True)


def chaikin_closed_2d(pts, iterations=2):
    cur = list(pts)
    for _ in range(iterations):
        nxt = []
        n = len(cur)
        for i in range(n):
            a = cur[i]
            b = cur[(i + 1) % n]
            nxt.append((a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25))
            nxt.append((a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75))
        cur = nxt
    return cur


def make_yz_prism_cutter(name, pts_yz, x_half, mat):
    bm = bmesh.new()
    v_l = [bm.verts.new((-x_half, y, z)) for (y, z) in pts_yz]
    v_r = [bm.verts.new(( x_half, y, z)) for (y, z) in pts_yz]
    bm.faces.new(list(reversed(v_l))).material_index = 0
    bm.faces.new(v_r).material_index = 0
    n = len(pts_yz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v_l[i], v_l[j], v_r[j], v_r[i])).material_index = 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def build_greenhouse_and_glass(col, mats):
    """ONE watertight hollow SUBSURF(2) C2 canopy + rounded glass cutouts + forward-raked B-pillars + flush glass."""
    dark_mat = mats["matte_black"]
    gh_mats = [mats["body_livery"], mats["matte_black"], mats["carbon_black"]]

    # 1. Outer watertight all-quad canopy cage -> SUBSURF(2) (ZERO creases on roof corners!)
    gh_obj = make_all_quad_cage_obj(
        "Greenhouse_Tmp", 12, 28, 6,
        lambda sx, sy, sz: r34_canopy_point(sx, sy, sz, shrink=0.0),
        gh_mats, crease_bottom=0.25,
    )
    link_to_collection(gh_obj, col)
    apply_subsurf(gh_obj, levels=2)

    # 2. Hollow interior cutter (uniform 4.0cm wall thickness across roof, A-pillars & C-pillars!)
    hol_obj = make_all_quad_cage_obj(
        "CanopyHollow", 10, 22, 5,
        lambda sx, sy, sz: r34_canopy_point(sx, sy, sz, shrink=0.040),
        [dark_mat], crease_bottom=0.0,
    )
    apply_subsurf(hol_obj, levels=1)
    apply_bool_diff(gh_obj, hol_obj)

    # 3. Sloped rounded-corner Windshield cutout (Rz(pi) puts WIDE base at bottom cowl & NARROW top at roof header!)
    ws_pts = make_rounded_profile_2d(1.24, 0.56, r_corner=0.045, taper_top=0.80, segs=5)
    ws_rot = Matrix.Rotation(-math.atan(0.605), 4, 'X') @ Matrix.Rotation(math.pi, 4, 'Z')
    apply_bool_diff(gh_obj, make_rounded_cutter(
        "WindshieldCut", ws_pts, 0.30, Matrix.Translation((0.0, 0.515, 1.107)) @ ws_rot, dark_mat,
    ))

    # 4. Sloped rounded-corner Rear Backlight cutout (matches 24.9 deg muscular C-pillar rake)
    rg_pts = make_rounded_profile_2d(1.14, 0.60, r_corner=0.050, taper_top=0.80, segs=5)
    rg_rot = Matrix.Rotation(math.atan(0.465), 4, 'X')
    apply_bool_diff(gh_obj, make_rounded_cutter(
        "RearGlassCut", rg_pts, 0.30, Matrix.Translation((0.0, -1.20, 1.157)) @ rg_rot, dark_mat,
    ))

    # 5. X-spanning smooth Chaikin-rounded Side DLO cutout (long door glass + compact quarter + broad C-pillar!)
    dlo_ctrl = [
        ( 0.66, 0.908),
        ( 0.00, 0.928),
        (-0.60, 0.948),
        (-1.04, 0.964),
        (-0.92, 1.095),
        (-0.79, 1.210),
        (-0.66, r34_canopy_z(-0.66) - 0.058),
        (-0.50, r34_canopy_z(-0.50) - 0.058),
        (-0.34, r34_canopy_z(-0.34) - 0.058),
        (-0.12, r34_canopy_z(-0.12) - 0.058),
        ( 0.08, r34_canopy_z( 0.08) - 0.058),
        ( 0.24, 1.200),
        ( 0.42, 1.090),
        ( 0.58, 0.990),
    ]
    dlo_smooth = chaikin_closed_2d(dlo_ctrl, iterations=2)
    apply_bool_diff(gh_obj, make_yz_prism_cutter("SideDLOCut", dlo_smooth, 1.25, dark_mat))

    # Re-apply tri-planar 2F2F livery UV & sharp ONLY boolean cutout lips!
    bm_u = bmesh.new()
    bm_u.from_mesh(gh_obj.data)
    apply_livery_uv(bm_u, mat_indices=(0,))
    bm_u.to_mesh(gh_obj.data)
    bm_u.free()

    set_smooth_shading(gh_obj.data, True)
    mark_sharp_by_angle(gh_obj.data, angle_deg=50.0)

    # 6. Slim forward-raked gloss-carbon B-pillars (~67% back!) flush with outer side window frame
    bm_b = bmesh.new()
    for side in (-1.0, 1.0):
        b_secs = []
        for t in (0.0, 0.33, 0.67, 1.0):
            yc = lerp(-0.62, -0.54, t)
            zc = lerp(0.922, r34_canopy_z(-0.54) - 0.056, t)
            xo = canopy_side_hw(yc, zc) - lerp(0.008, 0.024, t ** 1.8)
            xi = xo - 0.022
            hy = lerp(0.036, 0.029, t)
            pts = [
                Vector((side * xo, yc + hy, zc)),
                Vector((side * xi, yc + hy, zc)),
                Vector((side * xi, yc - hy, zc)),
                Vector((side * xo, yc - hy, zc)),
            ]
            b_secs.append(pts if side > 0 else list(reversed(pts)))
        add_lofted_tube(bm_b, b_secs, mat_idx=2, cap_start=True, cap_end=True)

    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    apply_box_uv(bm_b, scale=6.0, mat_indices=(2,))
    b_obj = create_mesh_object("B_Pillars_Tmp", bm_b, col, materials=gh_mats, smooth=True)
    mark_sharp_by_angle(b_obj.data, angle_deg=45.0)

    # Join canopy + B-pillars into Body_Shell (preserving WeightedNormal cleanly!)
    body_obj = bpy.data.objects.get("Body_Shell")
    if body_obj:
        for mod in list(body_obj.modifiers):
            if mod.type == 'WEIGHTED_NORMAL':
                body_obj.modifiers.remove(mod)
        bpy.ops.object.select_all(action='DESELECT')
        body_obj.select_set(True)
        gh_obj.select_set(True)
        b_obj.select_set(True)
        bpy.context.view_layer.objects.active = body_obj
        bpy.ops.object.join()
        set_smooth_shading(body_obj.data, True)
        add_weighted_normal(body_obj)

    # 7. Flush Recessed Curved Glass (tucked strictly inside the 4.0cm hollow pillar walls!)
    bm_gl = bmesh.new()
    bm_tr = bmesh.new()

    def build_slope_glass(y_vals, sx_vals, inset=0.020):
        pts = [[canopy_outer_surface(float(yv), float(sx)) for sx in sx_vals] for yv in y_vals]
        grid = []
        for i in range(len(y_vals)):
            row = []
            for j in range(len(sx_vals)):
                p = pts[i][j]
                dy_v = pts[min(i + 1, len(y_vals) - 1)][j] - pts[max(i - 1, 0)][j]
                dx_v = pts[i][min(j + 1, len(sx_vals) - 1)] - pts[i][max(j - 1, 0)]
                nv = dy_v.cross(dx_v)
                if nv.length < 1e-6:
                    nv = Vector((0, 0, 1))
                nv.normalize()
                if nv.z < 0:
                    nv = -nv
                row.append(bm_gl.verts.new(p - nv * inset))
            grid.append(row)
        for i in range(len(y_vals) - 1):
            for j in range(len(sx_vals) - 1):
                bm_gl.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j])).material_index = 0

    build_slope_glass(np.linspace(0.27, 0.77, 7), np.linspace(-0.88, 0.88, 11), inset=0.020)     # Windshield
    build_slope_glass(np.linspace(-1.49, -0.92, 7), np.linspace(-0.85, 0.85, 11), inset=0.020)   # Rear Backlight

    # Flush curved side glass clamped strictly between inner A-pillar/roof-rail/C-pillar walls!
    def dlo_y_front(z):
        if z <= 0.99:
            return lerp(0.665, 0.580, clamp((z - 0.908) / 0.082, 0.0, 1.0))
        elif z <= 1.09:
            return lerp(0.580, 0.420, clamp((z - 0.99) / 0.10, 0.0, 1.0))
        elif z <= 1.20:
            return lerp(0.420, 0.240, clamp((z - 1.09) / 0.11, 0.0, 1.0))
        return lerp(0.240, 0.080, clamp((z - 1.20) / 0.07, 0.0, 1.0))

    def dlo_y_rear(z):
        if z <= 1.095:
            return lerp(-1.055, -0.935, clamp((z - 0.964) / 0.131, 0.0, 1.0))
        elif z <= 1.210:
            return lerp(-0.935, -0.805, clamp((z - 1.095) / 0.115, 0.0, 1.0))
        return lerp(-0.805, -0.675, clamp((z - 1.210) / 0.065, 0.0, 1.0))

    for side in (-1.0, 1.0):
        z_fracs = [0.0, 0.25, 0.50, 0.75, 1.0]
        t_us = np.linspace(0.0, 1.0, 14)
        grid = []
        for zf in z_fracs:
            row = []
            for tu in t_us:
                # Approximate y range from bottom (0.90..0.96) to top rail (~1.26..1.29)
                z_approx = lerp(0.93, 1.275, zf)
                ya = dlo_y_rear(z_approx)
                yb = dlo_y_front(z_approx)
                yv = lerp(ya, yb, float(tu))
                z_bot_y = lerp(0.955, 0.900, clamp((yv + 1.05) / 1.72, 0.0, 1.0))
                z_top_y = r34_canopy_z(yv) - 0.052
                zv = lerp(z_bot_y, max(z_bot_y + 0.015, z_top_y), zf)
                xv = side * (canopy_side_hw(yv, zv) - 0.022 - 0.024 * (zf ** 2.2))
                row.append(bm_gl.verts.new(Vector((xv, yv, zv))))
            grid.append(row)
        for i in range(len(z_fracs) - 1):
            for j in range(len(t_us) - 1):
                bm_gl.faces.new(
                    (grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]) if side > 0
                    else (grid[i][j + 1], grid[i][j], grid[i + 1][j], grid[i + 1][j + 1])
                ).material_index = 0

        # Slim rubber beltline weatherstrip
        ys_tr = np.linspace(-1.06, 0.68, 12)
        for k in range(len(ys_tr) - 1):
            ya, yb = float(ys_tr[k]), float(ys_tr[k + 1])
            za = lerp(0.964, 0.908, (ya + 1.06) / 1.74)
            zb = lerp(0.964, 0.908, (yb + 1.06) / 1.74)
            xa = side * (canopy_side_hw(ya, za) - 0.004)
            xb = side * (canopy_side_hw(yb, zb) - 0.004)
            p0, p1 = Vector((xa, ya, za)), Vector((xb, yb, zb))
            bm_tr.faces.new((
                bm_tr.verts.new(p0 + Vector((0, 0, -0.004))),
                bm_tr.verts.new(p1 + Vector((0, 0, -0.004))),
                bm_tr.verts.new(p1 + Vector((-side * 0.012, 0, 0.012))),
                bm_tr.verts.new(p0 + Vector((-side * 0.012, 0, 0.012))),
            )).material_index = 0

        # Thin black roof drip-rail moldings running cleanly across roof top
        dr_secs = []
        for yv in np.linspace(-0.82, 0.16, 11):
            p = canopy_outer_surface(float(yv), side * 0.88)
            dr_secs.append([
                p + Vector((-side * 0.007, 0, -0.001)),
                p + Vector(( side * 0.007, 0, -0.001)),
                p + Vector(( side * 0.007, 0,  0.005)),
                p + Vector((-side * 0.007, 0,  0.005)),
            ])
        add_lofted_tube(bm_tr, dr_secs, mat_idx=0, cap_start=True, cap_end=True)

    bmesh.ops.recalc_face_normals(bm_gl, faces=bm_gl.faces)
    glass_obj = create_mesh_object("Glass", bm_gl, col, materials=[mats["glass"]], smooth=True)
    sol = glass_obj.modifiers.new(name="Solidify", type='SOLIDIFY')
    sol.thickness = 0.006
    sol.offset = -1.0

    bmesh.ops.recalc_face_normals(bm_tr, faces=bm_tr.faces)
    trim_obj = create_mesh_object("Window_Trim", bm_tr, col, materials=[mats["rubber_trim"]], smooth=True)
    return glass_obj, trim_obj


# ==============================================================================
# 9. HARDWARE INSERTS: FRONT AERO, HEADLIGHTS, TAILLIGHTS, REAR AERO & EXHAUST
# ==============================================================================
def snap_to_body(pt):
    """Projects a 3D anchor point directly onto the actual evaluated Body_Shell surface."""
    body_obj = bpy.data.objects.get("Body_Shell")
    if body_obj is None:
        return pt
    ok, loc, _, _ = body_obj.closest_point_on_mesh(pt)
    return loc if ok else pt


def build_front_aero_and_details(col, mats):
    """Builds FMIC, body-hugging splitter + rods, honeycomb grille + 3D GT-R emblem, fender gill louvers & raycast-snapped details."""
    bm = bmesh.new()
    # Materials: 0=carbon_black, 1=matte_black, 2=intercooler, 3=badge_red, 4=clear_signal, 5=chrome

    # 1. Dense 18-bar Front-Mount Intercooler + end tanks + charge pipes + red tow hook
    ic_y, ic_z = 2.215, 0.275
    assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, ic_y, ic_z)) @ Matrix.Diagonal((0.78, 0.048, 0.200, 1.0))), 2)
    for k in range(18):
        zf = ic_z - 0.088 + k * (0.176 / 17.0)
        assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, ic_y + 0.025, zf)) @ Matrix.Diagonal((0.76, 0.008, 0.0038, 1.0))), 1)
    for xr in np.linspace(-0.34, 0.34, 15):
        assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((float(xr), ic_y + 0.023, ic_z)) @ Matrix.Diagonal((0.0025, 0.006, 0.190, 1.0))), 2)
    for side in (-1.0, 1.0):
        assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((side * 0.415, ic_y, ic_z)) @ Matrix.Diagonal((0.052, 0.060, 0.205, 1.0))), 2)
        assign_faces_mat(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.032, radius2=0.032, depth=0.10,
                                               matrix=Matrix.Translation((side * 0.44, ic_y - 0.05, ic_z)) @ Matrix.Rotation(math.pi / 2.0, 4, 'X')), 2)

    m_tow = Matrix.Translation((-0.33, 2.255, 0.205)) @ Matrix.Rotation(math.pi / 2.0, 4, 'X')
    assign_faces_mat(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=0.024, radius2=0.024, depth=0.008, matrix=m_tow), 3)
    assign_faces_mat(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.014, radius2=0.014, depth=0.010, matrix=m_tow), 1)

    # 2. Clear bumper signal lamps + brake-duct carbon vanes + 3-slat widebody fender louvers
    for side in (-1.0, 1.0):
        rot_bd = Matrix.Rotation(side * math.radians(-16.0), 4, 'Z')
        p_sig = snap_to_body(Vector((side * 0.56, 2.28, 0.455)))
        assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(p_sig + Vector((0, 0.010, 0))) @ rot_bd @ Matrix.Diagonal((0.115, 0.018, 0.044, 1.0))), 1)
        assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(p_sig + Vector((0, 0.017, 0))) @ rot_bd @ Matrix.Diagonal((0.104, 0.010, 0.036, 1.0))), 4)
        assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((side * 0.57, 2.18, 0.275)) @ rot_bd @ Matrix.Diagonal((0.18, 0.024, 0.010, 1.0))), 0)

        x_back = raycast_body(Vector((side * 1.15, 0.76, 0.390)), Vector((-side, 0.0, 0.0)), fallback=Vector((side * 0.876, 0.76, 0.390))).x
        x_fwd = raycast_body(Vector((side * 1.15, 1.01, 0.390)), Vector((-side, 0.0, 0.0)), fallback=Vector((side * 0.920, 1.01, 0.390))).x
        for gy in (0.855, 0.900, 0.945):
            xg = lerp(x_back, x_fwd, (gy - 0.76) / (1.01 - 0.76))
            assign_faces_mat(
                bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((xg - side * 0.008, gy, 0.390))
                                      @ Matrix.Rotation(side * math.radians(-20.0), 4, 'Z')
                                      @ Matrix.Diagonal((0.032, 0.015, 0.210, 1.0))),
                0,
            )

    # 3. Body-hugging carbon-fiber front splitter lip sampled directly from r34_body_point!
    sp_secs = []
    for sx in np.linspace(-0.96, 0.96, 19):
        p = r34_body_point(float(sx), 1.0, -1.0)
        fwd = 0.018 * max(0.0, 1.0 - abs(float(sx)) ** 1.8)
        sp_secs.append([
            Vector((p.x * 0.96, p.y - 0.16, GROUND_CLEARANCE)),
            Vector((p.x * 1.005, p.y + fwd, GROUND_CLEARANCE)),
            Vector((p.x * 1.005, p.y + fwd, GROUND_CLEARANCE + 0.012)),
            Vector((p.x * 0.96, p.y - 0.16, GROUND_CLEARANCE + 0.015)),
        ])
    add_lofted_tube(bm, sp_secs, mat_idx=0, cap_start=True, cap_end=True)

    for side in (-1.0, 1.0):
        pb = Vector((side * 0.34, 2.292, GROUND_CLEARANCE + 0.012))
        pt = Vector((side * 0.32, 2.270, 0.178))
        vec = pt - pb
        assign_faces_mat(bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.0055, radius2=0.0055, depth=vec.length,
            matrix=Matrix.Translation((pb + pt) * 0.5) @ vec.to_track_quat('Z', 'Y').to_matrix().to_4x4(),
        ), 5)
        for p_end in (pb, pt):
            assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(p_end) @ Matrix.Diagonal((0.014, 0.014, 0.012, 1.0))), 1)

    # 4. Honeycomb Upper GT-R Grille + Center Slat + 3D "GT-R" Emblem
    for xm in np.linspace(-0.25, 0.25, 15):
        ym = r34_planform_front_y(abs(float(xm)), y_center=2.245)
        for ang in (-35.0, 35.0):
            assign_faces_mat(bmesh.ops.create_cube(
                bm, size=1.0,
                matrix=Matrix.Translation((float(xm), ym, 0.625)) @ Matrix.Rotation(math.radians(ang), 4, 'Y') @ Matrix.Diagonal((0.0035, 0.008, 0.092, 1.0)),
            ), 0)
    slat_s = []
    for x in (-0.27, -0.14, 0.0, 0.14, 0.27):
        ys = r34_planform_front_y(abs(x), y_center=2.260)
        slat_s.append([Vector((x, ys - 0.012, 0.620)), Vector((x, ys + 0.006, 0.620)), Vector((x, ys + 0.006, 0.632)), Vector((x, ys - 0.012, 0.632))])
    add_lofted_tube(bm, slat_s, mat_idx=0, cap_start=True, cap_end=True)

    bx = 0.175
    by = r34_planform_front_y(abs(bx), y_center=2.268)
    assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((bx, by, 0.626)) @ Matrix.Diagonal((0.086, 0.010, 0.036, 1.0))), 1)
    add_3d_text_to_bm(bm, "GT", Matrix.Translation((bx + 0.019, by + 0.007, 0.626)) @ Euler((math.radians(90), 0, math.radians(180)), 'XYZ').to_matrix().to_4x4(), size=0.024, extrude=0.0035, mat_idx=5)
    add_3d_text_to_bm(bm, "R", Matrix.Translation((bx - 0.024, by + 0.007, 0.626)) @ Euler((math.radians(90), 0, math.radians(180)), 'XYZ').to_matrix().to_4x4(), size=0.026, extrude=0.004, mat_idx=3)

    # 5. Surface-snapped Hood Pins, Hugging Side-Skirt Carbon Blades, Door Handles & Subtle Fuel Door Border
    for side in (-1.0, 1.0):
        hp = snap_to_body(Vector((side * 0.48, 1.96, 1.20)))
        assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(hp + Vector((0, 0, 0.002))) @ Matrix.Rotation(math.radians(-6), 4, 'X') @ Matrix.Diagonal((0.032, 0.064, 0.006, 1.0))), 0)

        sk_s = []
        for yy in np.linspace(-0.88, 0.94, 11):
            ps = snap_to_body(Vector((side * 1.15, float(yy), GROUND_CLEARANCE + 0.018)))
            sk_s.append([
                Vector((ps.x - side * 0.04, float(yy), GROUND_CLEARANCE + 0.002)),
                Vector((ps.x + side * 0.014, float(yy), GROUND_CLEARANCE + 0.002)),
                Vector((ps.x + side * 0.014, float(yy), GROUND_CLEARANCE + 0.013)),
                Vector((ps.x - side * 0.04, float(yy), GROUND_CLEARANCE + 0.016)),
            ])
        add_lofted_tube(bm, sk_s if side > 0 else [list(reversed(s)) for s in sk_s], mat_idx=0, cap_start=True, cap_end=True)

        ph = snap_to_body(Vector((side * 1.10, -0.32, 0.815)))
        assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(ph) @ Matrix.Diagonal((0.012, 0.135, 0.034, 1.0))), 1)
        assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(ph + Vector((side * 0.006, 0, 0.003))) @ Matrix.Diagonal((0.012, 0.118, 0.016, 1.0))), 5)

    # Subtle 4-edge thin dark fuel door seam (NOT a solid black square!)
    yf_d, zf_d = -1.52, 0.815
    pf = snap_to_body(Vector((1.15, yf_d, zf_d)))
    for dy, dz, sy, sz in ((0, 0.056, 0.140, 0.005), (0, -0.056, 0.140, 0.005), (0.070, 0, 0.005, 0.116), (-0.070, 0, 0.005, 0.116)):
        assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(pf + Vector((0.002, dy, dz))) @ Matrix.Diagonal((0.005, sy, sz, 1.0))), 1)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    apply_box_uv(bm, scale=6.0, mat_indices=(0,))
    obj = create_mesh_object(
        "Front_Bumper", bm, col,
        materials=[mats["carbon_black"], mats["matte_black"], mats["intercooler"], mats["badge_red"], mats["clear_signal"], mats["chrome"]],
        smooth=True,
    )
    add_edge_split(obj, angle_deg=42.0)
    return obj


def build_headlights(col, mats):
    """Curved wrap-around crystal multi-reflector chrome R34 headlights matching nose pockets."""
    bm = bmesh.new()
    # Materials: 0=headlight_housing, 1=headlight_led, 2=headlight_lens, 3=chrome, 4=clear_signal, 5=matte_black
    for side in (-1.0, 1.0):
        # Smooth multi-segment curved clear polycarbonate lens hugging nose curve
        s_steps = np.linspace(0.0, 1.0, 7)
        def hl_p(st, zf, depth=0.0):
            ax = lerp(0.315, 0.665, st)
            yf = r34_planform_front_y(ax, hw_ref=0.750, y_center=2.255)
            zb, zt = lerp(0.572, 0.578, st), lerp(0.688, 0.680, st)
            return Vector((side * ax, yf - depth, lerp(zb, zt, zf)))

        # Dual crisp circular projector / reflector bowls inside pocket
        for st_p, rad, is_xenon in ((0.24, 0.032, False), (0.58, 0.038, True)):
            p_c = hl_p(st_p, 0.50, depth=0.048)
            out_n = Vector((side * 0.25, 1.0, 0.0)).normalized()
            rq = out_n.to_track_quat('Z', 'Y').to_matrix().to_4x4()
            assign_faces_mat(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=32, radius1=rad + 0.008, radius2=rad + 0.006, depth=0.024, matrix=Matrix.Translation(p_c) @ rq), 3)
            if is_xenon:
                assign_faces_mat(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=32, radius1=rad * 0.78, radius2=rad * 0.76, depth=0.016, matrix=Matrix.Translation(p_c + out_n * 0.012) @ rq), 5)
                assign_faces_mat(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=32, radius1=rad * 0.50, radius2=rad * 0.46, depth=0.014, matrix=Matrix.Translation(p_c + out_n * 0.018) @ rq), 1)
            else:
                assign_faces_mat(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=32, radius1=rad * 0.74, radius2=rad * 0.72, depth=0.016, matrix=Matrix.Translation(p_c + out_n * 0.010) @ rq), 0)
                assign_faces_mat(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=28, radius1=rad * 0.42, radius2=rad * 0.40, depth=0.014, matrix=Matrix.Translation(p_c + out_n * 0.016) @ rq), 1)

        # Clear outer corner lens
        for rf in range(4):
            sa, sb = lerp(0.78, 0.96, rf / 4.0), lerp(0.78, 0.96, (rf + 0.8) / 4.0)
            vs = [bm.verts.new(hl_p(sa, 0.14, 0.028)), bm.verts.new(hl_p(sb, 0.14, 0.024)), bm.verts.new(hl_p(sb, 0.86, 0.024)), bm.verts.new(hl_p(sa, 0.86, 0.028))]
            bm.faces.new(vs if side > 0 else list(reversed(vs))).material_index = 4

        # Flush curved clear polycarbonate outer cover
        lo = [bm.verts.new(hl_p(float(st), 0.04, 0.002)) for st in s_steps]
        hi = [bm.verts.new(hl_p(float(st), 0.96, 0.002)) for st in s_steps]
        for k in range(len(s_steps) - 1):
            bm.faces.new((lo[k], lo[k + 1], hi[k + 1], hi[k]) if side > 0 else (lo[k + 1], lo[k], hi[k], hi[k + 1])).material_index = 2

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = create_mesh_object(
        "Headlights", bm, col,
        materials=[mats["headlight_housing"], mats["headlight_led"], mats["headlight_lens"], mats["chrome"], mats["clear_signal"], mats["matte_black"]],
        smooth=True,
    )
    add_edge_split(obj, angle_deg=38.0)
    return obj


def raycast_body(origin, direction, fallback=None):
    """Exact raycast onto Body_Shell so recessed upper-fascia parts never snap to the lower bumper shelf."""
    body_obj = bpy.data.objects.get("Body_Shell")
    if body_obj is None:
        return fallback if fallback is not None else origin
    ok, loc, _, _ = body_obj.ray_cast(origin, direction.normalized())
    if ok:
        return loc
    return fallback if fallback is not None else snap_to_body(origin)


def build_taillights_and_rear(col, mats):
    """Authentic BNR34 flush quad ruby/amber taillights, bumper reverse/fog lamps, CHMSL, panel seams, diffuser & Ø115mm cannon."""
    bm_tl = bmesh.new()
    # Materials: 0=taillight_bezel, 1=taillight_red, 2=taillight_core, 3=chrome, 4=badge_red, 5=reverse_light, 6=turn_signal

    # 1. Flush Quad Round Taillights angled smoothly around curved rear planform
    for side in (-1.0, 1.0):
        for x_pos, rad, is_outer in ((side * 0.540, 0.088, True), (side * 0.345, 0.064, False)):
            out_n = Vector((side * (0.22 if is_outer else 0.12), -1.0, 0.0)).normalized()
            rq = out_n.to_track_quat('Z', 'Y').to_matrix().to_4x4()
            fb = Vector((x_pos, r34_planform_rear_y(abs(x_pos), y_center=-2.178), 0.765))
            y_bot = raycast_body(Vector((x_pos, -2.50, 0.630)), Vector((0.0, 1.0, 0.0)), fallback=fb).y
            y_top = raycast_body(Vector((x_pos, -2.50, 0.880)), Vector((0.0, 1.0, 0.0)), fallback=fb).y
            c_y = lerp(y_bot, y_top, (0.765 - 0.630) / (0.880 - 0.630)) - 0.007
            c = Vector((x_pos, c_y, 0.765))

            # Paper-thin 3mm dark gasket ring (flush against curved outer fascia!)
            assign_faces_mat(bmesh.ops.create_cone(bm_tl, cap_ends=True, cap_tris=False, segments=40, radius1=rad + 0.003, radius2=rad + 0.0025, depth=0.018, matrix=Matrix.Translation(c - out_n * 0.002) @ rq), 0)
            # Glossy deep crimson outer lens dome
            assign_faces_mat(bmesh.ops.create_cone(bm_tl, cap_ends=True, cap_tris=False, segments=40, radius1=rad, radius2=rad * 0.96, depth=0.014, matrix=Matrix.Translation(c + out_n * 0.003) @ rq), 1)
            # Narrow chrome inner reflector ring
            assign_faces_mat(bmesh.ops.create_cone(bm_tl, cap_ends=True, cap_tris=False, segments=36, radius1=rad * 0.62, radius2=rad * 0.59, depth=0.010, matrix=Matrix.Translation(c + out_n * 0.007) @ rq), 3)
            # Glowing ruby bullseye (outer) / rich JDM amber-orange domed center (inner)
            core_mat = 2 if is_outer else 6
            assign_faces_mat(bmesh.ops.create_cone(bm_tl, cap_ends=True, cap_tris=False, segments=36, radius1=rad * 0.56, radius2=rad * 0.46, depth=0.010, matrix=Matrix.Translation(c + out_n * 0.009) @ rq), core_mat)

        # 2. Flush rectangular bumper Reverse (left) & Clear/Fog (right) angled along curved bumper
        rx = side * 0.275
        ry_fb = r34_planform_rear_y(abs(rx), y_center=-2.255)
        ry_b = raycast_body(Vector((rx, -2.55, 0.310)), Vector((0.0, 1.0, 0.0)), fallback=Vector((rx, ry_fb, 0.310))).y
        ry_t = raycast_body(Vector((rx, -2.55, 0.450)), Vector((0.0, 1.0, 0.0)), fallback=Vector((rx, ry_fb, 0.450))).y
        pr = Vector((rx, lerp(ry_b, ry_t, 0.5), 0.380))
        rv_rot = Matrix.Rotation(side * math.radians(6.0), 4, 'Z')
        assign_faces_mat(bmesh.ops.create_cube(bm_tl, size=1.0, matrix=Matrix.Translation(pr) @ rv_rot @ Matrix.Translation((0, 0.002, 0)) @ Matrix.Diagonal((0.104, 0.012, 0.052, 1.0))), 0)
        assign_faces_mat(bmesh.ops.create_cube(bm_tl, size=1.0, matrix=Matrix.Translation(pr) @ rv_rot @ Matrix.Translation((0, -0.004, 0)) @ Matrix.Diagonal((0.094, 0.008, 0.042, 1.0))), 5)
        if side > 0:
            # Thin crimson rear-fog inner accent bar inside right clear lens
            assign_faces_mat(bmesh.ops.create_cube(bm_tl, size=1.0, matrix=Matrix.Translation(pr) @ rv_rot @ Matrix.Translation((0, -0.006, 0)) @ Matrix.Diagonal((0.028, 0.006, 0.026, 1.0))), 1)

        # 3. Crisp dark panel gap seams: trunk lid cutline + horizontal rear quarter-to-bumper seam
        z_seam = np.linspace(0.585, 0.935, 9)
        for k in range(len(z_seam) - 1):
            za, zb = float(z_seam[k]), float(z_seam[k + 1])
            pa = raycast_body(Vector((side * 0.245, -2.50, za)), Vector((0.0, 1.0, 0.0)), fallback=Vector((side * 0.245, -2.175, za)))
            pb = raycast_body(Vector((side * 0.245, -2.50, zb)), Vector((0.0, 1.0, 0.0)), fallback=Vector((side * 0.245, -2.175, zb)))
            mid = (pa + pb) * 0.5 + Vector((0.0, -0.0025, 0.0))
            vec = pb - pa
            assign_faces_mat(bmesh.ops.create_cube(bm_tl, size=1.0, matrix=Matrix.Translation(mid) @ Matrix.Diagonal((0.004, 0.005, max(vec.length, 0.01) + 0.003, 1.0))), 0)

        y_qseam = np.linspace(-1.62, -2.10, 9)
        for k in range(len(y_qseam) - 1):
            ya, yb = float(y_qseam[k]), float(y_qseam[k + 1])
            pa = raycast_body(Vector((side * 1.15, ya, 0.568)), Vector((-side, 0.0, 0.0)), fallback=Vector((side * 0.85, ya, 0.568)))
            pb = raycast_body(Vector((side * 1.15, yb, 0.568)), Vector((-side, 0.0, 0.0)), fallback=Vector((side * 0.85, yb, 0.568)))
            mid = (pa + pb) * 0.5 + Vector((side * 0.002, 0.0, 0.0))
            vec = pb - pa
            assign_faces_mat(bmesh.ops.create_cube(bm_tl, size=1.0, matrix=Matrix.Translation(mid) @ vec.to_track_quat('Y', 'Z').to_matrix().to_4x4() @ Matrix.Diagonal((0.005, max(vec.length, 0.01) + 0.004, 0.004, 1.0))), 0)

    # 4. High-mount slim crimson LED 3rd brake light (CHMSL) at upper-center trunk lid
    p_ch = raycast_body(Vector((0.0, -2.50, 0.895)), Vector((0.0, 1.0, 0.0)), fallback=Vector((0.0, -2.172, 0.895)))
    assign_faces_mat(bmesh.ops.create_cube(bm_tl, size=1.0, matrix=Matrix.Translation(p_ch + Vector((0, -0.002, 0))) @ Matrix.Diagonal((0.175, 0.010, 0.026, 1.0))), 0)
    assign_faces_mat(bmesh.ops.create_cube(bm_tl, size=1.0, matrix=Matrix.Translation(p_ch + Vector((0, -0.006, 0))) @ Matrix.Diagonal((0.162, 0.008, 0.018, 1.0))), 2)

    # 5. Re-synced trunk keyhole, SKYLINE chrome lettering & GT-R emblem (clear of ±0.245 trunk seam)
    pc_h = raycast_body(Vector((0.0, -2.50, 0.725)), Vector((0.0, 1.0, 0.0)), fallback=Vector((0.0, -2.180, 0.725)))
    assign_faces_mat(bmesh.ops.create_cone(bm_tl, cap_ends=True, cap_tris=False, segments=16, radius1=0.012, radius2=0.012, depth=0.010, matrix=Matrix.Translation(pc_h + Vector((0, -0.004, 0))) @ Matrix.Rotation(math.pi / 2.0, 4, 'X')), 3)
    ps_h = raycast_body(Vector((0.0, -2.50, 0.825)), Vector((0.0, 1.0, 0.0)), fallback=Vector((0.0, -2.175, 0.825)))
    add_3d_text_to_bm(bm_tl, "SKYLINE", Matrix.Translation(ps_h + Vector((0, -0.008, 0))) @ Euler((math.radians(90), 0, 0), 'XYZ').to_matrix().to_4x4(), size=0.032, extrude=0.0035, mat_idx=3)
    pg_h = raycast_body(Vector((0.185, -2.50, 0.680)), Vector((0.0, 1.0, 0.0)), fallback=Vector((0.185, -2.182, 0.680)))
    assign_faces_mat(bmesh.ops.create_cube(bm_tl, size=1.0, matrix=Matrix.Translation(pg_h + Vector((0, -0.003, 0))) @ Matrix.Diagonal((0.084, 0.009, 0.038, 1.0))), 0)
    add_3d_text_to_bm(bm_tl, "GT", Matrix.Translation(pg_h + Vector((-0.017, -0.008, 0))) @ Euler((math.radians(90), 0, 0), 'XYZ').to_matrix().to_4x4(), size=0.026, extrude=0.003, mat_idx=3)
    add_3d_text_to_bm(bm_tl, "R", Matrix.Translation(pg_h + Vector((0.022, -0.008, 0))) @ Euler((math.radians(90), 0, 0), 'XYZ').to_matrix().to_4x4(), size=0.028, extrude=0.0035, mat_idx=4)

    bmesh.ops.recalc_face_normals(bm_tl, faces=bm_tl.faces)
    tl_obj = create_mesh_object(
        "Taillights", bm_tl, col,
        materials=[mats["taillight_bezel"], mats["taillight_red"], mats["taillight_core"], mats["chrome"], mats["badge_red"], mats["reverse_light"], mats["turn_signal"]],
        smooth=True,
    )
    add_edge_split(tl_obj, angle_deg=35.0)

    # Rear Bumper insert: recessed JDM "BNR 34" license plate + 4-strake carbon diffuser framing cannon exhaust
    bm_rb = bmesh.new()
    # Materials: 0=carbon_black, 1=matte_black, 2=plate_white, 3=plate_green, 4=chrome
    py_pl, pz_pl = -2.248, 0.375
    assign_faces_mat(bmesh.ops.create_cube(bm_rb, size=1.0, matrix=Matrix.Translation((0.0, py_pl + 0.004, pz_pl)) @ Matrix.Diagonal((0.336, 0.010, 0.168, 1.0))), 1)
    assign_faces_mat(bmesh.ops.create_cube(bm_rb, size=1.0, matrix=Matrix.Translation((0.0, py_pl - 0.001, pz_pl)) @ Matrix.Diagonal((0.322, 0.006, 0.154, 1.0))), 2)
    for sx in (-0.11, 0.11):
        assign_faces_mat(bmesh.ops.create_cone(bm_rb, cap_ends=True, cap_tris=False, segments=12, radius1=0.006, radius2=0.006, depth=0.006,
                                               matrix=Matrix.Translation((sx, py_pl - 0.005, pz_pl + 0.056)) @ Matrix.Rotation(math.pi / 2.0, 4, 'X')), 4)
    for sx in (-0.075, 0.075):
        assign_faces_mat(bmesh.ops.create_cube(bm_rb, size=1.0, matrix=Matrix.Translation((sx, py_pl - 0.012, pz_pl + 0.095)) @ Matrix.Diagonal((0.044, 0.022, 0.016, 1.0))), 1)
    add_3d_text_to_bm(bm_rb, "GT-R  34", Matrix.Translation((0.0, py_pl - 0.006, pz_pl + 0.036)) @ Euler((math.radians(90), 0, 0), 'XYZ').to_matrix().to_4x4(), size=0.032, extrude=0.0025, mat_idx=3)
    add_3d_text_to_bm(bm_rb, "BNR 34", Matrix.Translation((0.0, py_pl - 0.006, pz_pl - 0.022)) @ Euler((math.radians(90), 0, 0), 'XYZ').to_matrix().to_4x4(), size=0.068, extrude=0.003, mat_idx=3)

    diff_xs = [-0.56, -0.54, -0.34, -0.26, 0.0, 0.28, 0.56]
    diff_secs = []
    for x in diff_xs:
        yr = r34_planform_rear_y(abs(x), y_center=-2.238)
        zb = 0.238 if (-0.54 <= x <= -0.34) else 0.130
        diff_secs.append([Vector((x, yr + 0.28, zb - 0.010)), Vector((x, yr - 0.016, zb)), Vector((x, yr - 0.020, 0.258)), Vector((x, yr + 0.28, 0.258))])
    add_lofted_tube(bm_rb, diff_secs, mat_idx=0, cap_start=True, cap_end=True)
    for xf in (-0.24, -0.04, 0.16, 0.36):
        yr = r34_planform_rear_y(abs(xf), y_center=-2.240)
        add_lofted_tube(bm_rb, [
            [Vector((xf - 0.008, yr + 0.26, 0.120)), Vector((xf - 0.008, yr - 0.026, 0.130)), Vector((xf - 0.008, yr - 0.026, 0.240)), Vector((xf - 0.008, yr + 0.26, 0.246))],
            [Vector((xf + 0.008, yr + 0.26, 0.120)), Vector((xf + 0.008, yr - 0.026, 0.130)), Vector((xf + 0.008, yr - 0.026, 0.240)), Vector((xf + 0.008, yr + 0.26, 0.246))],
        ], mat_idx=0, cap_start=True, cap_end=True)

    bmesh.ops.recalc_face_normals(bm_rb, faces=bm_rb.faces)
    apply_box_uv(bm_rb, scale=6.0, mat_indices=(0,))
    rb_obj = create_mesh_object("Rear_Bumper", bm_rb, col, materials=[mats["carbon_black"], mats["matte_black"], mats["plate_white"], mats["plate_green"], mats["chrome"]], smooth=True)
    add_edge_split(rb_obj, angle_deg=44.0)

    # Separate Exhaust: single big angled Ø115mm JDM burnt-blue titanium cannon muffler
    bm_ex = bmesh.new()
    can_xf = Matrix.Translation((-0.44, -1.985, 0.190)) @ Euler((math.radians(94.0), 0.0, math.radians(-8.0)), 'XYZ').to_matrix().to_4x4()
    assign_faces_mat(bmesh.ops.create_cone(bm_ex, cap_ends=True, cap_tris=False, segments=32, radius1=0.082, radius2=0.082, depth=0.34, matrix=can_xf), 0)
    r_out, r_in, segs = 0.058, 0.050, 36
    xf = Matrix.Translation((-0.44, -2.190, 0.185)) @ Euler((math.radians(4.0), 0.0, math.radians(-8.0)), 'XYZ').to_matrix().to_4x4()
    prof = [(r_out, 0.12), (r_out, -0.068), (r_out, -0.095), (r_in, -0.095), (r_in, 0.04)]
    rings = [[bm_ex.verts.new(xf @ Vector((r * math.cos(2 * math.pi * k / segs), py, r * math.sin(2 * math.pi * k / segs)))) for (r, py) in prof] for k in range(segs)]
    for k in range(segs):
        kn = (k + 1) % segs
        for p in range(len(prof) - 1):
            f = bm_ex.faces.new((rings[k][p], rings[k][p + 1], rings[kn][p + 1], rings[kn][p]))
            f.material_index = 2 if p in (1, 2) else (1 if p == 3 else 0)
    bm_ex.faces.new([rings[k][-1] for k in range(segs - 1, -1, -1)]).material_index = 1
    bmesh.ops.recalc_face_normals(bm_ex, faces=bm_ex.faces)
    ex_obj = create_mesh_object("Exhaust", bm_ex, col, materials=[mats["exhaust_tip"], mats["matte_black"], mats["exhaust_burnt_blue"]], smooth=True)
    add_edge_split(ex_obj, angle_deg=40.0)
    return tl_obj, rb_obj, ex_obj


# ==============================================================================
# 10. GT WING, RHD INTERIOR, SUBSURF AERO MIRRORS & WIPERS
# ==============================================================================
def build_gt_wing(col, mats):
    bm = bmesh.new()
    blade_xs = np.linspace(-0.79, 0.79, 13)
    foil = [(0.118, 0.006), (0.062, 0.022), (-0.020, 0.026), (-0.118, 0.036), (-0.120, 0.022), (-0.025, 0.004), (0.055, -0.005)]
    rings = []
    for x in blade_xs:
        sx = abs(float(x)) / 0.79
        dip_z = 0.018 * (sx ** 1.8)
        sw_y = -0.028 * (sx ** 2.0)
        ch = lerp(0.95, 1.05, sx)
        rings.append([bm.verts.new((float(x), -1.93 + dy * ch + sw_y, 1.245 + dz + dip_z)) for (dy, dz) in foil])
    for i in range(len(rings) - 1):
        for j in range(len(foil)):
            jn = (j + 1) % len(foil)
            bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j])).material_index = 0
    bm.faces.new(list(reversed(rings[0]))).material_index = 0
    bm.faces.new(rings[-1]).material_index = 0

    gf_s = []
    for x in blade_xs:
        sx = abs(float(x)) / 0.79
        ye = -1.93 - 0.119 * lerp(0.95, 1.05, sx) - 0.028 * (sx ** 2.0)
        ze = 1.245 + 0.036 + 0.018 * (sx ** 1.8)
        gf_s.append([Vector((float(x), ye + 0.014, ze - 0.004)), Vector((float(x), ye - 0.004, ze - 0.004)), Vector((float(x), ye - 0.006, ze + 0.016)), Vector((float(x), ye + 0.006, ze + 0.016))])
    add_lofted_tube(bm, gf_s, mat_idx=1, cap_start=True, cap_end=True)

    for side in (-1.0, 1.0):
        xc = side * 0.48
        z_base = snap_to_body(Vector((xc, -1.85, 1.25))).z - 0.008
        sx = abs(xc) / 0.79
        z_top = 1.245 + 0.018 * (sx ** 1.8) + 0.008
        sw_top = -0.028 * (sx ** 2.0)
        u_s = []
        for t in (0.0, 0.35, 0.72, 1.0):
            yc, zc = lerp(-1.85, -1.94 + sw_top, t), lerp(z_base, z_top, t)
            hl, ht = lerp(0.088, 0.068, t), lerp(0.012, 0.009, t)
            u_s.append([Vector((xc - ht, yc + hl, zc)), Vector((xc + ht, yc + hl, zc)), Vector((xc + ht, yc - hl, zc)), Vector((xc - ht, yc - hl, zc))])
        add_lofted_tube(bm, u_s, mat_idx=1, cap_start=True, cap_end=True)
        assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((xc, -1.85, z_base + 0.010)) @ Matrix.Diagonal((0.060, 0.22, 0.016, 1.0))), 1)
        assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((xc, -1.94 + sw_top, z_top - 0.012)) @ Matrix.Diagonal((0.032, 0.145, 0.034, 1.0))), 2)
        for by_off in (-0.042, 0.042):
            assign_faces_mat(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=0.006, radius2=0.006, depth=0.038,
                                                   matrix=Matrix.Translation((xc, -1.94 + sw_top + by_off, z_top - 0.012)) @ Matrix.Rotation(math.pi / 2.0, 4, 'Y')), 1)
        ep_pts = [(-1.815, 1.232), (-1.848, 1.318), (-2.040, 1.335), (-2.095, 1.312), (-2.072, 1.205), (-1.862, 1.205)]
        add_lofted_tube(
            bm,
            [[Vector((side * 0.782, y, z)) for (y, z) in ep_pts], [Vector((side * 0.798, y, z)) for (y, z) in ep_pts]] if side > 0
            else [[Vector((side * 0.798, y, z)) for (y, z) in ep_pts], [Vector((side * 0.782, y, z)) for (y, z) in ep_pts]],
            mat_idx=1, cap_start=True, cap_end=True,
        )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    apply_box_uv(bm, scale=8.0, mat_indices=(1,))
    obj = create_mesh_object("GT_Wing", bm, col, materials=[mats["body_silver"], mats["carbon_black"], mats["chrome"]], smooth=True)
    add_bevel(obj, width=0.003, segments=2)
    add_edge_split(obj, angle_deg=35.0)
    return obj


def build_interior(col, mats):
    bm = bmesh.new()
    # Materials: 0=interior_dark, 1=seat_blue, 2=cage_blue, 3=chrome, 4=mfd_screen, 5=stripe_blue
    def add_pipe(pts, radius=0.021, segs=12, mat_idx=2):
        for i in range(len(pts) - 1):
            p0, p1 = Vector(pts[i]), Vector(pts[i + 1])
            vec = p1 - p0
            if vec.length < 1e-5:
                continue
            assign_faces_mat(bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius,
                depth=vec.length + radius * 0.6, matrix=Matrix.Translation((p0 + p1) * 0.5) @ vec.to_track_quat('Z', 'Y').to_matrix().to_4x4(),
            ), mat_idx)

    # Dashboard, RHD binnacle (+X), glowing R34 MFD & console
    assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.55, 0.71)) @ Matrix.Diagonal((1.30, 0.42, 0.24, 1.0))), 0)
    assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.34, 0.50, 0.855)) @ Matrix.Diagonal((0.34, 0.28, 0.11, 1.0))), 0)
    assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.52, 0.865)) @ Matrix.Rotation(math.radians(-16), 4, 'X') @ Matrix.Diagonal((0.20, 0.08, 0.095, 1.0))), 0)
    assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.478, 0.868)) @ Matrix.Rotation(math.radians(-16), 4, 'X') @ Matrix.Diagonal((0.165, 0.012, 0.070, 1.0))), 4)
    assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.05, 0.46)) @ Matrix.Diagonal((0.22, 0.88, 0.24, 1.0))), 0)
    assign_faces_mat(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.009, radius2=0.009, depth=0.18, matrix=Matrix.Translation((0.02, 0.24, 0.65))), 3)
    assign_faces_mat(bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=0.024, matrix=Matrix.Translation((0.02, 0.24, 0.75))), 3)

    # RHD 3-spoke sport steering wheel (+X)
    sw_pos = Vector((0.34, 0.28, 0.78))
    sw_rot = Euler((math.radians(68), 0, 0), 'XYZ').to_matrix().to_4x4()
    add_pipe([(0.34, 0.50, 0.73), sw_pos], radius=0.025, mat_idx=0)
    r_pts = [sw_pos + (sw_rot @ Vector((0.158 * math.cos(2 * math.pi * k / 24), 0.158 * math.sin(2 * math.pi * k / 24), 0.0))) for k in range(25)]
    for k in range(24):
        add_pipe([r_pts[k], r_pts[k + 1]], radius=0.016, segs=8, mat_idx=5 if k in (5, 6) else 0)
    for ang_deg in (180.0, 270.0, 0.0):
        pe = sw_pos + (sw_rot @ Vector((0.145 * math.cos(math.radians(ang_deg)), 0.145 * math.sin(math.radians(ang_deg)), 0.0)))
        add_pipe([sw_pos, pe], radius=0.012, segs=8, mat_idx=3)

    # 2 Blue BRIDE Racing Bucket Seats
    for sx in (-0.34, 0.34):
        br_rot = Matrix.Rotation(math.radians(-18), 4, 'X')
        assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx, -0.06, 0.40)) @ Matrix.Diagonal((0.34, 0.48, 0.10, 1.0))), 1)
        for bx in (-0.20, 0.20):
            assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx + bx, -0.06, 0.46)) @ Matrix.Diagonal((0.08, 0.50, 0.14, 1.0))), 0)
        br_c = Vector((sx, -0.34, 0.76))
        assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(br_c) @ br_rot @ Matrix.Diagonal((0.33, 0.09, 0.60, 1.0))), 1)
        for bx in (-0.19, 0.19):
            assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(br_c + Vector((bx, 0.024, -0.04))) @ br_rot @ Matrix.Diagonal((0.09, 0.13, 0.54, 1.0))), 0)
        assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx, -0.46, 1.08)) @ br_rot @ Matrix.Diagonal((0.26, 0.10, 0.17, 1.0))), 0)
        assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx, -0.42, 1.05)) @ br_rot @ Matrix.Diagonal((0.18, 0.03, 0.11, 1.0))), 1)

    # Cobalt Blue Tubular Roll Cage matching taut C2 canopy
    add_pipe([(-0.56, -0.58, 0.34), (-0.48, -0.58, 1.23), (0.48, -0.58, 1.23), (0.56, -0.58, 0.34)], radius=0.023)
    add_pipe([(-0.54, -0.58, 0.78), (0.54, -0.58, 0.78)], radius=0.019)
    add_pipe([(-0.48, -0.58, 1.22), (0.54, -0.58, 0.42)], radius=0.018)
    add_pipe([(0.48, -0.58, 1.22), (-0.54, -0.58, 0.42)], radius=0.018)
    for sx in (-1.0, 1.0):
        add_pipe([(sx * 0.47, -0.58, 1.21), (sx * 0.56, -1.24, 0.82)], radius=0.020)
        add_pipe([(sx * 0.48, -0.58, 1.23), (sx * 0.48, 0.10, 1.23), (sx * 0.62, 0.68, 0.84)], radius=0.019)

    assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.16, 1.21)) @ Matrix.Diagonal((0.016, 0.018, 0.055, 1.0))), 0)
    assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.16, 1.175)) @ Matrix.Diagonal((0.18, 0.026, 0.050, 1.0))), 0)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = create_mesh_object("Interior", bm, col, materials=[mats["interior_dark"], mats["seat_blue"], mats["cage_blue"], mats["chrome"], mats["mfd_screen"], mats["stripe_blue"]], smooth=True)
    add_edge_split(obj, angle_deg=42.0)
    return obj


def build_mirrors(col, mats):
    """Smooth Catmull-Clark SUBSURF(2) aerodynamic teardrop side mirrors aligned to v5 A-pillar base."""
    bm = bmesh.new()
    for side in (-1.0, 1.0):
        gus = [
            [Vector((side * 0.725, 0.74, 0.895)), Vector((side * 0.725, 0.61, 0.895)), Vector((side * 0.70, 0.68, 0.980))],
            [Vector((side * 0.795, 0.70, 0.922)), Vector((side * 0.795, 0.62, 0.922)), Vector((side * 0.77, 0.66, 0.962))],
        ]
        add_lofted_tube(bm, gus if side > 0 else [list(reversed(s)) for s in gus], mat_idx=1, cap_start=True, cap_end=True)

        sh_xs = [0.785, 0.835, 0.895, 0.945, 0.968]
        sh_secs = []
        for idx, xa in enumerate(sh_xs):
            t = idx / (len(sh_xs) - 1)
            ry, rz = lerp(0.050, 0.022, t ** 1.3), lerp(0.044, 0.022, t ** 1.3)
            yc, zc = lerp(0.66, 0.61, t), lerp(0.948, 0.975, t)
            sec = []
            for k in range(12):
                ang = 2.0 * math.pi * k / 12.0
                dy = math.cos(ang) * ry * (0.50 if math.cos(ang) < 0 else 1.0)
                sec.append(Vector((side * xa, yc + dy, zc + math.sin(ang) * rz)))
            sh_secs.append(sec if side > 0 else list(reversed(sec)))
        add_lofted_tube(bm, sh_secs, mat_idx=0, cap_start=True, cap_end=True)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    apply_box_uv(bm, scale=8.0, mat_indices=(1,))
    obj = create_mesh_object("Mirrors", bm, col, materials=[mats["body_silver"], mats["carbon_black"], mats["chrome"]], smooth=True)
    apply_subsurf(obj, levels=2)
    return obj


def build_exterior_details(col, mats):
    """Dark slotted windshield cowl vent panel + articulated wipers hugging curved 31 deg windshield."""
    bm = bmesh.new()
    c_secs = []
    for s in np.linspace(-0.84, 0.84, 11):
        p = canopy_outer_surface(0.81, float(s))
        c_secs.append([p + Vector((0, 0.048, -0.012)), p + Vector((0, -0.022, -0.008)), p + Vector((0, -0.022, 0.004)), p + Vector((0, 0.048, 0.0))])
    add_lofted_tube(bm, c_secs, mat_idx=0, cap_start=True, cap_end=True)

    for s_piv, s_tip, y_tip in ((-0.58, 0.14, 0.69), (0.05, 0.68, 0.69)):
        p0 = canopy_outer_surface(0.79, s_piv) + Vector((0, 0.008, 0.008))
        pm = canopy_outer_surface(0.74, lerp(s_piv, s_tip, 0.45)) + Vector((0, 0.008, 0.008))
        pe = canopy_outer_surface(y_tip, s_tip) + Vector((0, 0.008, 0.008))
        for a, b, rad in ((p0, pm, 0.007), (pm, pe, 0.0055)):
            vec = b - a
            assign_faces_mat(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=rad, radius2=rad, depth=vec.length,
                                                   matrix=Matrix.Translation((a + b) * 0.5) @ vec.to_track_quat('Z', 'Y').to_matrix().to_4x4()), 0)
        ba = canopy_outer_surface(y_tip + 0.045, lerp(s_piv, s_tip, 0.35)) + Vector((0, 0.008, 0.003))
        bb = canopy_outer_surface(y_tip - 0.025, s_tip + 0.06) + Vector((0, 0.008, 0.003))
        vb = bb - ba
        assign_faces_mat(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=0.006, radius2=0.005, depth=vb.length,
                                               matrix=Matrix.Translation((ba + bb) * 0.5) @ vb.to_track_quat('Z', 'Y').to_matrix().to_4x4()), 0)

    # Iconic BNR34 rear windshield wiper hugging lower-right rear backlight (glass sits 20mm inside canopy)
    rn = Vector((0.0, -0.465, 1.0)).normalized()
    rw_piv = canopy_outer_surface(-1.46, -0.06) - rn * 0.008
    rw_mid = canopy_outer_surface(-1.40,  0.18) - rn * 0.008
    rw_tip = canopy_outer_surface(-1.32,  0.46) - rn * 0.008
    assign_faces_mat(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.016, radius2=0.012, depth=0.024,
                                           matrix=Matrix.Translation(rw_piv) @ rn.to_track_quat('Z', 'Y').to_matrix().to_4x4()), 0)
    for a, b, rad in ((rw_piv, rw_mid, 0.009), (rw_mid, rw_tip, 0.007)):
        vec = b - a
        assign_faces_mat(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=rad, radius2=rad, depth=vec.length,
                                               matrix=Matrix.Translation((a + b) * 0.5) @ vec.to_track_quat('Z', 'Y').to_matrix().to_4x4()), 0)
    rb_a = canopy_outer_surface(-1.42, 0.10) - rn * 0.010
    rb_b = canopy_outer_surface(-1.31, 0.50) - rn * 0.010
    vrb = rb_b - rb_a
    assign_faces_mat(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=0.0075, radius2=0.006, depth=vrb.length,
                                           matrix=Matrix.Translation((rb_a + rb_b) * 0.5) @ vrb.to_track_quat('Z', 'Y').to_matrix().to_4x4()), 0)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_object("Exterior_Details", bm, col, materials=[mats["matte_black"]], smooth=True)


# ==============================================================================
# 11. TRUE FORKED Y-SPOKE DEEP-DISH CHROME WHEELS (SUBSURF 1) + BREMBO CALIPERS
# ==============================================================================
def build_single_wheel(name, center, is_right, col, mats):
    sign = 1.0 if is_right else -1.0
    hw = TIRE_WIDTH * 0.5
    segs = 64

    # A. Grooved Tire + Chrome Stepped Lip Barrel + 24 Rivets + Slotted Rotor (crisp un-subdivided)
    bm = bmesh.new()
    tire_profile = [
        (-hw * 0.84, RIM_RADIUS), (-hw * 0.99, RIM_RADIUS + 0.024), (-hw * 1.01, RIM_RADIUS + 0.056),
        (-hw * 0.95, TIRE_RADIUS - 0.012), (-hw * 0.78, TIRE_RADIUS),
        (-0.068, TIRE_RADIUS), (-0.064, TIRE_RADIUS - 0.008), (-0.056, TIRE_RADIUS - 0.008), (-0.052, TIRE_RADIUS),
        (-0.028, TIRE_RADIUS), (-0.024, TIRE_RADIUS - 0.008), (-0.016, TIRE_RADIUS - 0.008), (-0.012, TIRE_RADIUS),
        ( 0.012, TIRE_RADIUS), ( 0.016, TIRE_RADIUS - 0.008), ( 0.024, TIRE_RADIUS - 0.008), ( 0.028, TIRE_RADIUS),
        ( 0.052, TIRE_RADIUS), ( 0.056, TIRE_RADIUS - 0.008), ( 0.064, TIRE_RADIUS - 0.008), ( 0.068, TIRE_RADIUS),
        ( hw * 0.78, TIRE_RADIUS), ( hw * 0.95, TIRE_RADIUS - 0.012),
        ( hw * 1.01, RIM_RADIUS + 0.056), ( hw * 0.99, RIM_RADIUS + 0.024), ( hw * 0.84, RIM_RADIUS),
    ]
    rings = [[bm.verts.new((px * sign, r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs))) for (px, r) in tire_profile] for k in range(segs)]
    for k in range(segs):
        kn = (k + 1) % segs
        for p in range(len(tire_profile) - 1):
            bm.faces.new((rings[k][p], rings[k][p + 1], rings[kn][p + 1], rings[kn][p]) if sign > 0 else (rings[kn][p], rings[kn][p + 1], rings[k][p + 1], rings[k][p])).material_index = 0

    rim_profile = [
        (-hw * 0.80, RIM_RADIUS - 0.014), (-hw * 0.80, RIM_RADIUS - 0.002), (hw * 0.80, RIM_RADIUS - 0.002),
        (hw * 0.89, RIM_RADIUS + 0.004), (hw * 0.89, RIM_RADIUS - 0.012), (hw * 0.56, RIM_RADIUS - 0.015),
        (hw * 0.44, RIM_RADIUS - 0.027), (-hw * 0.76, RIM_RADIUS - 0.027),
    ]
    rr = [[bm.verts.new((px * sign, r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs))) for (px, r) in rim_profile] for k in range(segs)]
    for k in range(segs):
        kn = (k + 1) % segs
        for p in range(len(rim_profile)):
            pn = (p + 1) % len(rim_profile)
            bm.faces.new((rr[k][p], rr[k][pn], rr[kn][pn], rr[kn][p]) if sign > 0 else (rr[kn][p], rr[kn][pn], rr[k][pn], rr[k][p])).material_index = 1

    for i in range(24):
        ang = 2.0 * math.pi * i / 24.0
        assign_faces_mat(bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=8, radius1=0.0045, radius2=0.004, depth=0.009,
            matrix=Matrix.Translation((sign * (hw * 0.49), (RIM_RADIUS - 0.021) * math.cos(ang), (RIM_RADIUS - 0.021) * math.sin(ang))) @ Matrix.Rotation(math.pi / 2.0, 4, 'Y'),
        ), 1)

    m_hub = Matrix.Translation((sign * 0.032, 0.0, 0.0)) @ Matrix.Rotation(math.pi / 2.0, 4, 'Y')
    assign_faces_mat(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=28, radius1=0.068, radius2=0.058, depth=0.044, matrix=m_hub), 2)
    assign_faces_mat(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=0.026, radius2=0.025, depth=0.050, matrix=m_hub), 1)
    for i in range(5):
        ang = 2.0 * math.pi * i / 5.0
        assign_faces_mat(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.0085, radius2=0.0075, depth=0.018,
                                               matrix=Matrix.Translation((sign * 0.056, 0.042 * math.cos(ang), 0.042 * math.sin(ang))) @ Matrix.Rotation(math.pi / 2.0, 4, 'Y')), 1)

    m_rot = Matrix.Translation((-sign * 0.014, 0.0, 0.0)) @ Matrix.Rotation(math.pi / 2.0, 4, 'Y')
    assign_faces_mat(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=40, radius1=0.172, radius2=0.172, depth=0.024, matrix=m_rot), 3)
    for i in range(8):
        ang = 2.0 * math.pi * i / 8.0
        assign_faces_mat(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Rotation(ang, 4, 'X') @ Matrix.Translation((-sign * 0.001, 0.130, 0.0)) @ Matrix.Rotation(math.radians(24), 4, 'X') @ Matrix.Diagonal((0.004, 0.068, 0.0055, 1.0))), 4)
    m_hat = Matrix.Translation((-sign * 0.001, 0.0, 0.0)) @ Matrix.Rotation(math.pi / 2.0, 4, 'Y')
    assign_faces_mat(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=28, radius1=0.094, radius2=0.090, depth=0.024, matrix=m_hat), 4)
    for i in range(8):
        ang = 2.0 * math.pi * i / 8.0
        assign_faces_mat(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.0045, radius2=0.0045, depth=0.006,
                                               matrix=Matrix.Translation((sign * 0.010, 0.082 * math.cos(ang), 0.082 * math.sin(ang))) @ Matrix.Rotation(math.pi / 2.0, 4, 'Y')), 1)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    wheel_obj = create_mesh_object(name, bm, col, materials=[mats["tire_rubber"], mats["chrome"], mats["rim_face"], mats["brake_rotor"], mats["matte_black"]], smooth=True)

    # B. TRUE Sculpted Forked Y-Spoke Face (SUBSURF 1 with crisp machined face creases — ZERO peanut necks!)
    bm_sp = bmesh.new()
    for i in range(5):
        ba = 2.0 * math.pi * i / 5.0
        # Wider solid base stem smoothly overlapping the hub & Y-junction
        stem_s = []
        for x_off, r_s, wt, dx in ((0.032, 0.044, 0.030, 0.026), (0.044, 0.104, 0.026, 0.026)):
            p = Vector((sign * x_off, r_s * math.cos(ba), r_s * math.sin(ba)))
            tv = Vector((0, -math.sin(ba), math.cos(ba))) * wt
            xv = Vector((dx * 0.5, 0, 0))
            stem_s.append([p - tv - xv, p + tv - xv, p + tv + xv, p - tv + xv])
        add_lofted_tube(bm_sp, stem_s, mat_idx=2, cap_start=True, cap_end=True)

        # Bold forked twin curved Y-arms deeply welded into stem & rim flange
        for sd in (-1.0, 1.0):
            arm_s = []
            for x_off, r_s, a_off, wt, dx in (
                (0.044, 0.088, sd * 0.08, 0.019, 0.024),
                (0.052, 0.145, sd * 0.24, 0.017, 0.024),
                (0.044, RIM_RADIUS - 0.016, sd * 0.35, 0.020, 0.026),
            ):
                ang = ba + a_off
                p = Vector((sign * x_off, r_s * math.cos(ang), r_s * math.sin(ang)))
                tv = Vector((0, -math.sin(ang), math.cos(ang))) * wt
                xv = Vector((dx * 0.5, 0, 0))
                arm_s.append([p - tv - xv, p + tv - xv, p + tv + xv, p - tv + xv])
            add_lofted_tube(bm_sp, arm_s, mat_idx=2, cap_start=True, cap_end=True)

    cl_sp = bm_sp.edges.layers.float.new("crease_edge")
    for e in bm_sp.edges:
        e[cl_sp] = 0.52

    bmesh.ops.recalc_face_normals(bm_sp, faces=bm_sp.faces)
    sp_obj = create_mesh_object(name + "_Spokes", bm_sp, col, materials=[mats["tire_rubber"], mats["chrome"], mats["rim_face"], mats["brake_rotor"], mats["matte_black"]], smooth=True)
    apply_subsurf(sp_obj, levels=1)

    bpy.ops.object.select_all(action='DESELECT')
    wheel_obj.select_set(True)
    sp_obj.select_set(True)
    bpy.context.view_layer.objects.active = wheel_obj
    bpy.ops.object.join()

    wheel_obj.location = Vector(center)
    add_edge_split(wheel_obj, angle_deg=44.0)
    return wheel_obj


def build_all_wheels(col, mats):
    specs = [
        ("Wheel_FL", (-FRONT_TRACK * 0.5, Y_FRONT_AXLE, Z_AXLE), False),
        ("Wheel_FR", ( FRONT_TRACK * 0.5, Y_FRONT_AXLE, Z_AXLE), True),
        ("Wheel_RL", (-REAR_TRACK * 0.5,  Y_REAR_AXLE,  Z_AXLE), False),
        ("Wheel_RR", ( REAR_TRACK * 0.5,  Y_REAR_AXLE,  Z_AXLE), True),
    ]
    wheels = [build_single_wheel(n, p, r, col, mats) for n, p, r in specs]

    # Separate stationary curved monoblock 6-piston yellow-gold Brembo calipers (SUBSURF 1!)
    bm_cal = bmesh.new()
    for _, pos, is_right in specs:
        sign = 1.0 if is_right else -1.0
        wx, wy, wz = pos
        angs = np.linspace(math.radians(122.0), math.radians(202.0), 8)
        cal_s = []
        for idx, ang in enumerate(angs):
            t = idx / (len(angs) - 1)
            r_in, r_out = 0.118, 0.184 + 0.012 * math.sin(t * math.pi)
            cy, cz = math.cos(float(ang)), math.sin(float(ang))
            xi, xo = wx - sign * 0.032, wx + sign * 0.024
            cal_s.append([Vector((xi, wy + r_in * cy, wz + r_in * cz)), Vector((xo, wy + r_in * cy, wz + r_in * cz)),
                          Vector((xo, wy + r_out * cy, wz + r_out * cz)), Vector((xi, wy + r_out * cy, wz + r_out * cz))])
        add_lofted_tube(bm_cal, cal_s if sign > 0 else [list(reversed(s)) for s in cal_s], mat_idx=0, cap_start=True, cap_end=True)

        st_s = []
        for a in np.linspace(math.radians(146.0), math.radians(178.0), 5):
            cy, cz = math.cos(float(a)), math.sin(float(a))
            xo = wx + sign * 0.025
            st_s.append([Vector((xo, wy + 0.146 * cy, wz + 0.146 * cz)), Vector((xo + sign * 0.005, wy + 0.146 * cy, wz + 0.146 * cz)),
                         Vector((xo + sign * 0.005, wy + 0.160 * cy, wz + 0.160 * cz)), Vector((xo, wy + 0.160 * cy, wz + 0.160 * cz))])
        add_lofted_tube(bm_cal, st_s if sign > 0 else [list(reversed(s)) for s in st_s], mat_idx=1, cap_start=True, cap_end=True)

    bmesh.ops.recalc_face_normals(bm_cal, faces=bm_cal.faces)
    cal_obj = create_mesh_object("Brake_Calipers", bm_cal, col, materials=[mats["brake_caliper"], mats["badge_red"], mats["chrome"]], smooth=True)
    apply_subsurf(cal_obj, levels=1)
    return wheels, cal_obj


# ==============================================================================
# 12. SHOWROOM STUDIO LIGHTING, CAMERAS, GLB EXPORT & MAIN
# ==============================================================================
def setup_studio(clay_mode=False):
    studio_col = get_or_create_collection("Studio")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=32.0)
    floor_mat = make_principled_mat("Studio_Floor", hex_to_rgba("#E4E0D8" if clay_mode else "#323844"), 0.0, 0.88 if clay_mode else 0.45)
    create_mesh_object("Studio_Floor", bm, studio_col, materials=[floor_mat], smooth=False)

    world = bpy.data.worlds.new("StudioWorld")
    bpy.context.scene.world = world
    bg = ensure_nodes(world).nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = hex_to_rgba("#ECE9E2" if clay_mode else "#525B6B")
        bg.inputs["Strength"].default_value = 0.45 if clay_mode else 0.92

    def add_area(name, loc, tgt, energy, sx, sy, col_rgb=(1, 1, 1)):
        ld = bpy.data.lights.new(name=name, type='AREA')
        ld.energy, ld.shape, ld.size, ld.size_y, ld.color = energy, 'RECTANGLE', sx, sy, col_rgb
        lo = bpy.data.objects.new(name=name, object_data=ld)
        link_to_collection(lo, studio_col)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat('-Z', 'Y').to_euler()

    t = (0.0, 0.0, 0.65)
    if clay_mode:
        add_area("Key", (5.2, 4.6, 4.8), t, 540, 4.4, 3.0, (1.0, 0.99, 0.96))
        add_area("Fill", (-5.8, 3.2, 2.4), t, 160, 4.6, 2.8, (0.94, 0.97, 1.0))
        add_area("Rim", (-3.2, -5.8, 3.5), t, 260, 4.0, 1.8, (1.0, 0.99, 0.98))
        add_area("Top", (0.0, 0.0, 5.6), (0.0, 0.0, 0.8), 190, 2.6, 6.2, (1.0, 1.0, 1.0))
    else:
        add_area("Key", (5.5, 4.8, 4.6), t, 480, 5.8, 3.4, (1.0, 0.99, 0.97))
        add_area("Fill", (-6.0, 3.2, 2.4), t, 330, 6.2, 3.2, (0.93, 0.97, 1.0))
        add_area("Rim", (-3.5, -6.0, 3.8), t, 430, 5.5, 2.4, (0.96, 0.98, 1.0))
        add_area("RearFill", (3.8, -5.8, 2.1), (0.0, -1.2, 0.60), 260, 4.8, 2.0, (1.0, 0.99, 0.98))
        add_area("SideR", (9.5, 0.0, 2.1), (0.0, 0.0, 0.62), 190, 7.5, 3.2, (0.96, 0.98, 1.0))
        add_area("SideL", (-9.5, 0.0, 2.1), (0.0, 0.0, 0.62), 190, 7.5, 3.2, (0.96, 0.98, 1.0))
        add_area("TopR", (2.2, 0.0, 5.6), (0.4, 0.0, 0.8), 170, 1.2, 6.8, (1.0, 1.0, 1.0))
        add_area("TopL", (-2.2, 0.0, 5.6), (-0.4, 0.0, 0.8), 150, 1.2, 6.8, (0.96, 0.98, 1.0))

    scene = bpy.context.scene
    avail = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in avail else avail[0]
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1280, 720, 100
    scene.render.image_settings.file_format = 'PNG'
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 64
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = -0.10 if clay_mode else -0.04
    try:
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    return studio_col


def render_views(studio_col, clay_mode=False):
    os.makedirs(RENDERS_DIR, exist_ok=True)
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("RenderCam")
    cam_obj = bpy.data.objects.new("RenderCam", cam_data)
    link_to_collection(cam_obj, studio_col)
    scene.camera = cam_obj
    prefix = "clay_" if clay_mode else ""
    if clay_mode:
        views = [
            ("front_3q", (5.4, 6.1, 1.65), (0.0, 0.05, 0.62), 'PERSP', 48.0, None),
            ("side", (8.0, 0.0, 0.68), (0.0, 0.0, 0.68), 'ORTHO', None, 5.6),
            ("rear_3q", (-5.4, -6.1, 1.65), (0.0, -0.05, 0.62), 'PERSP', 48.0, None),
            ("front", (0.0, 7.2, 0.68), (0.0, 0.0, 0.68), 'ORTHO', None, 2.65),
        ]
    else:
        views = [
            ("front_3q", (5.2, 5.8, 1.50), (0.0, 0.05, 0.60), 'PERSP', 48.0, None),
            ("side", (8.0, 0.0, 0.68), (0.0, 0.0, 0.68), 'ORTHO', None, 5.6),
            ("rear_3q", (-5.2, -5.8, 1.55), (0.0, -0.05, 0.60), 'PERSP', 48.0, None),
            ("front", (0.0, 7.2, 0.68), (0.0, 0.0, 0.68), 'ORTHO', None, 2.65),
            ("rear", (0.0, -7.2, 0.68), (0.0, 0.0, 0.68), 'ORTHO', None, 2.65),
            ("wheel_closeup", (2.10, 2.02, 0.56), (0.72, 1.35, 0.34), 'PERSP', 62.0, None),
        ]
    out = []
    for name, loc, tgt, ctype, lens, osz in views:
        cam_data.type = ctype
        if ctype == 'ORTHO':
            cam_data.ortho_scale = osz
        else:
            cam_data.lens = lens
        cam_obj.location = Vector(loc)
        cam_obj.rotation_euler = (Vector(tgt) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
        p = os.path.join(RENDERS_DIR, f"{prefix}{name}.png")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        out.append(p)
    return out


def export_car_glb(car_col, filepath):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in car_col.objects:
        obj.select_set(True)
    for obj in car_col.objects:
        if obj.type == 'MESH':
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.export_scene.gltf(
        filepath=filepath, export_format='GLB', use_selection=True,
        export_apply=True, export_yup=True, export_materials='EXPORT',
    )
    print(f"[R34] Exported GLB -> {filepath}")


def main():
    args = parse_args()
    clay_mode = args["clay"]
    clear_scene()
    car_col = get_or_create_collection("Skyline_R34")
    mats = build_materials(clay_mode=clay_mode)

    build_body_shell(car_col, mats)
    build_greenhouse_and_glass(car_col, mats)
    build_front_aero_and_details(car_col, mats)
    build_headlights(car_col, mats)
    build_taillights_and_rear(car_col, mats)
    build_gt_wing(car_col, mats)
    build_interior(car_col, mats)
    build_mirrors(car_col, mats)
    build_exterior_details(car_col, mats)
    build_all_wheels(car_col, mats)

    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    total_tris = 0
    deps = bpy.context.evaluated_depsgraph_get()
    for obj in car_col.objects:
        if obj.type == 'MESH':
            ev = obj.evaluated_get(deps)
            em = ev.to_mesh()
            em.calc_loop_triangles()
            total_tris += len(em.loop_triangles)
            ev.to_mesh_clear()
            for c in ev.bound_box:
                w = obj.matrix_world @ Vector(c)
                min_v.x = min(min_v.x, w.x); min_v.y = min(min_v.y, w.y); min_v.z = min(min_v.z, w.z)
                max_v.x = max(max_v.x, w.x); max_v.y = max(max_v.y, w.y); max_v.z = max(max_v.z, w.z)
    print(f"[R34] Dimensions: L={max_v.y - min_v.y:.3f}m, W={max_v.x - min_v.x:.3f}m, H={max_v.z - min_v.z:.3f}m, Z_min={min_v.z:.4f}m, Tris={total_tris:,}")

    if not args["no_export"]:
        export_car_glb(car_col, GLB_CLAY_PATH if clay_mode else GLB_PATH)

    studio_col = setup_studio(clay_mode=clay_mode)
    rendered = render_views(studio_col, clay_mode=clay_mode)
    print(f"[R34] Rendered {len(rendered)} views (clay={clay_mode})")


if __name__ == "__main__":
    main()
