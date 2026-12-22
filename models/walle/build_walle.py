r"""
Procedural Robot WALL-E builder, studio renderer, and GLB exporter for Blender 5.2.

Usage:
    blender --factory-startup --background --python build_walle.py

Outputs:
    - models/walle/walle.glb
    - models/walle/renders/front.png
    - models/walle/renders/side.png
    - models/walle/renders/three_quarter.png
    - models/walle/renders/rear.png
"""

import hashlib
import math
import os
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler


SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RENDERS_DIR = os.path.join(SCRIPT_DIR, "renders")
EXPORT_GLB_PATH = os.path.join(SCRIPT_DIR, "walle.glb")


def srgb_to_linear(c):
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_to_rgba(hex_str, alpha=1.0):
    hex_str = hex_str.lstrip("#")
    r = srgb_to_linear(int(hex_str[0:2], 16) / 255.0)
    g = srgb_to_linear(int(hex_str[2:4], 16) / 255.0)
    b = srgb_to_linear(int(hex_str[4:6], 16) / 255.0)
    return (r, g, b, alpha)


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


def set_smooth(obj, angle_deg=35.0):
    if obj.type != "MESH" or not obj.data:
        return
    mesh = obj.data
    for poly in mesh.polygons:
        poly.use_smooth = True
    # Blender 5.x: use bevel/sharp edges or weighted normal; keep clean shading
    # Mark sharp edges above threshold via bmesh
    bm = bmesh.new()
    bm.from_mesh(mesh)
    threshold = math.radians(angle_deg)
    for edge in bm.edges:
        if len(edge.link_faces) == 2:
            if edge.calc_face_angle(0.0) > threshold:
                edge.smooth = False
            else:
                edge.smooth = True
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def add_bevel_modifier(obj, width=0.008, segments=2):
    mod = obj.modifiers.new(name="Bevel", type="BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(32.0)
    mod.harden_normals = False
    return mod


def apply_box_uv(bm, uv_scale=1.0, uv_offset=(0.0, 0.0)):
    """Assign world-scaled box-projected UVs to all loops in a bmesh."""
    uv_layer = bm.loops.layers.uv.verify()
    ox, oy = uv_offset
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if ax >= ay and ax >= az:
                # +/-X wall: horizontal along Y, vertical along Z
                u, v = co.y, co.z
            elif ay >= ax and ay >= az:
                # +/-Y wall: horizontal along X, vertical along Z
                u, v = co.x, co.z
            else:
                # +/-Z face: planar X, Y
                u, v = co.x, co.y
            loop[uv_layer].uv = (u * uv_scale + ox, v * uv_scale + oy)


def name_uv_offset(name):
    """Deterministic per-object UV offset so panels don't repeat identical rust patches."""
    h = hashlib.md5(name.encode("utf-8")).digest()
    return (h[0] / 255.0, h[1] / 255.0)


def create_box(name, size, location, col, mat, rotation=(0, 0, 0), bevel=0.008, bevel_segs=2, uv_scale=0.95):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_to_collection(obj, col)

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bm.normal_update()
    apply_box_uv(bm, uv_scale=uv_scale, uv_offset=name_uv_offset(name))
    bm.to_mesh(mesh)
    bm.free()

    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    if mat:
        obj.data.materials.append(mat)
    if bevel > 0.0:
        add_bevel_modifier(obj, width=bevel, segments=bevel_segs)
    set_smooth(obj)
    return obj


def create_cylinder(
    name,
    radius,
    depth,
    location,
    col,
    mat,
    rotation=(0, 0, 0),
    vertices=32,
    bevel=0.003,
):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_to_collection(obj, col)

    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=vertices,
        radius1=radius,
        radius2=radius,
        depth=depth,
    )
    bm.normal_update()
    apply_box_uv(bm, uv_scale=1.5, uv_offset=name_uv_offset(name))
    bm.to_mesh(mesh)
    bm.free()

    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    if mat:
        obj.data.materials.append(mat)
    if bevel > 0.0:
        add_bevel_modifier(obj, width=bevel, segments=2)
    set_smooth(obj)
    return obj


def create_extruded_2d(name, points_2d, depth, location, col, mat, rotation=(0, 0, 0), bevel=0.006, uv_scale=1.2):
    """Create a solid mesh by extruding a closed 2D polygon centered along Z."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_to_collection(obj, col)

    bm = bmesh.new()
    half_d = depth * 0.5
    verts_bot = [bm.verts.new((p[0], p[1], -half_d)) for p in points_2d]
    verts_top = [bm.verts.new((p[0], p[1], half_d)) for p in points_2d]

    bm.faces.new(list(reversed(verts_bot)))
    bm.faces.new(verts_top)
    n = len(points_2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((verts_bot[i], verts_bot[j], verts_top[j], verts_top[i]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    apply_box_uv(bm, uv_scale=uv_scale, uv_offset=name_uv_offset(name))
    bm.to_mesh(mesh)
    bm.free()

    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    if mat:
        obj.data.materials.append(mat)
    if bevel > 0.0:
        add_bevel_modifier(obj, width=bevel, segments=2)
    set_smooth(obj)
    return obj


def _hex_to_srgb_rgb(hex_str):
    hex_str = hex_str.lstrip("#")
    return np.array(
        [
            int(hex_str[0:2], 16) / 255.0,
            int(hex_str[2:4], 16) / 255.0,
            int(hex_str[4:6], 16) / 255.0,
        ],
        dtype=np.float32,
    )


def _tileable_fft_fbm(size, seed, beta=1.55, k_min=1.0, k_max=64.0, kx_scale=1.0, ky_scale=1.0):
    """Generate a periodic tileable [0, 1] noise field using 2D FFT spectral shaping."""
    rng = np.random.default_rng(seed)
    ky = np.fft.fftfreq(size)[:, None] * size * ky_scale
    kx = np.fft.fftfreq(size)[None, :] * size * kx_scale
    k = np.hypot(kx, ky)
    envelope = np.where((k >= k_min) & (k <= k_max), 1.0 / np.maximum(k, 1.0) ** beta, 0.0)
    spec = (rng.standard_normal((size, size)) + 1j * rng.standard_normal((size, size))) * envelope
    spec[0, 0] = 0.0
    field = np.fft.ifft2(spec).real.astype(np.float32)
    lo, hi = np.percentile(field, [1.5, 98.5])
    if hi - lo < 1e-6:
        return np.zeros((size, size), dtype=np.float32)
    return np.clip((field - lo) / (hi - lo), 0.0, 1.0)


def _smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / max(edge1 - edge0, 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _pack_image(name, size, rgba_array, colorspace):
    """Create a Blender image from an (H, W, 4) float32 array in [0, 1] and pack it for GLB export."""
    img = bpy.data.images.new(name=name, width=size, height=size, alpha=False, float_buffer=False)
    img.colorspace_settings.name = colorspace
    img.pixels.foreach_set(np.ascontiguousarray(rgba_array, dtype=np.float32).ravel())
    img.update()
    try:
        img.pack()
    except RuntimeError:
        tmp_path = os.path.join(SCRIPT_DIR, f"_tmp_{name}.png")
        img.filepath_raw = tmp_path
        img.file_format = "PNG"
        img.save()
        img.pack()
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
    assert img.packed_file is not None, f"Failed to pack image {name}"
    return img


def create_weathered_yellow_textures(size=1024):
    """
    Generate packed tileable weathered industrial yellow textures using numpy FFT fBm:
      - BaseColor (sRGB): #D49B1A paint, #6E3212 rust patches, #3D3124 grime streaks, #8D9399 chipped specs
      - Roughness (Non-Color): 0.42 base paint, 0.85 rust, 0.72 grime, 0.26 chipped specs
    """
    macro_rust = _tileable_fft_fbm(size, seed=101, beta=1.70, k_min=1.5, k_max=18.0)
    mid_rust = _tileable_fft_fbm(size, seed=202, beta=1.25, k_min=8.0, k_max=56.0)
    fine_grain = _tileable_fft_fbm(size, seed=303, beta=0.95, k_min=20.0, k_max=180.0)
    # Vertical streaks: vary faster horizontally (kx_scale small -> higher effective frequency along X)
    streak_raw = _tileable_fft_fbm(size, seed=404, beta=1.40, k_min=2.0, k_max=28.0, kx_scale=0.32, ky_scale=1.65)
    streak_mod = _tileable_fft_fbm(size, seed=505, beta=1.55, k_min=1.0, k_max=10.0)
    speck_noise = _tileable_fft_fbm(size, seed=606, beta=0.75, k_min=42.0, k_max=260.0)

    # Organic rust patch mask (~20% coverage with painterly weathered borders)
    rust_field = 0.58 * macro_rust + 0.30 * mid_rust + 0.12 * fine_grain
    rust_mask = _smoothstep(0.575, 0.745, rust_field)
    rust_deep = _smoothstep(0.71, 0.88, rust_field)

    # Subtle vertical dust/grime drip streaks
    grime_mask = _smoothstep(0.56, 0.86, streak_raw) * (0.35 + 0.65 * streak_mod) * 0.48

    # Fine chipped bare-metal speckles clustered slightly along rust rims + scattered pits
    rust_rim = _smoothstep(0.49, 0.58, rust_field) * (1.0 - _smoothstep(0.60, 0.70, rust_field))
    chip_field = speck_noise + 0.22 * rust_rim
    chip_mask = _smoothstep(0.85, 0.93, chip_field)

    # Slight warm tonal variation across base yellow paint
    paint_var = 0.94 + 0.12 * (0.65 * mid_rust + 0.35 * fine_grain)
    col_yellow = _hex_to_srgb_rgb("#D49B1A")[None, None, :] * paint_var[:, :, None]
    col_rust = _hex_to_srgb_rgb("#783A16")[None, None, :]
    col_rust_dark = _hex_to_srgb_rgb("#4E2410")[None, None, :]
    col_grime = _hex_to_srgb_rgb("#3D3124")[None, None, :]
    col_chip = _hex_to_srgb_rgb("#8D9399")[None, None, :]

    rgb = col_yellow.copy()
    # Blend vertical grime streaks
    rgb = rgb * (1.0 - grime_mask[:, :, None]) + col_grime * grime_mask[:, :, None]
    # Blend rust patches and deeper oxidized cores
    rust_col = col_rust * (1.0 - rust_deep[:, :, None] * 0.55) + col_rust_dark * (rust_deep[:, :, None] * 0.55)
    rgb = rgb * (1.0 - rust_mask[:, :, None]) + rust_col * rust_mask[:, :, None]
    # Blend metallic paint-chip speckles
    rgb = rgb * (1.0 - chip_mask[:, :, None]) + col_chip * chip_mask[:, :, None]
    rgb = np.clip(rgb, 0.0, 1.0)

    rgba_color = np.ones((size, size, 4), dtype=np.float32)
    rgba_color[:, :, :3] = rgb

    # Roughness: 0.42 base paint, 0.72 grime streaks, 0.85 rust patches, 0.26 chipped metal specs
    rough = np.full((size, size), 0.42, dtype=np.float32)
    rough += (fine_grain - 0.5) * 0.08
    rough = rough * (1.0 - grime_mask) + 0.72 * grime_mask
    rough = rough * (1.0 - rust_mask) + 0.85 * rust_mask
    rough = rough * (1.0 - chip_mask) + 0.26 * chip_mask
    rough = np.clip(rough, 0.18, 0.96)

    rgba_rough = np.ones((size, size, 4), dtype=np.float32)
    rgba_rough[:, :, 0] = rough
    rgba_rough[:, :, 1] = rough
    rgba_rough[:, :, 2] = rough

    # Tangent-space normal map from subtle paint/rust/chip relief (periodic via np.roll)
    height = (0.08 * fine_grain - 0.35 * rust_mask - 0.18 * rust_deep + 0.15 * chip_mask).astype(np.float32)
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 1.4
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 1.4
    nx = -dx
    ny = -dy
    nz = np.ones_like(height)
    norm_len = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    rgba_norm = np.ones((size, size, 4), dtype=np.float32)
    rgba_norm[:, :, 0] = np.clip(nx / norm_len * 0.5 + 0.5, 0.0, 1.0)
    rgba_norm[:, :, 1] = np.clip(ny / norm_len * 0.5 + 0.5, 0.0, 1.0)
    rgba_norm[:, :, 2] = np.clip(nz / norm_len * 0.5 + 0.5, 0.0, 1.0)

    img_color = _pack_image("WALLE_Yellow_BaseColor", size, rgba_color, "sRGB")
    img_rough = _pack_image("WALLE_Yellow_Roughness", size, rgba_rough, "Non-Color")
    img_norm = _pack_image("WALLE_Yellow_Normal", size, rgba_norm, "Non-Color")
    return img_color, img_rough, img_norm


# ==============================================================================
# MATERIALS (Procedural PBR using Blender 5.2 Principled BSDF socket names)
# ==============================================================================


def build_materials():
    mats = {}

    # 1. Weathered Industrial Yellow Paint (#D49B1A) with packed numpy FFT fBm textures (GLB-exportable)
    img_y_color, img_y_rough, img_y_norm = create_weathered_yellow_textures(size=1024)

    mat_yellow = bpy.data.materials.new("WALLE_YellowPaint")
    if mat_yellow.node_tree is None:
        mat_yellow.use_nodes = True
    nt = mat_yellow.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")

    tex_color = nt.nodes.new("ShaderNodeTexImage")
    tex_color.image = img_y_color
    nt.links.new(tex_coord.outputs["UV"], tex_color.inputs["Vector"])
    nt.links.new(tex_color.outputs["Color"], bsdf.inputs["Base Color"])

    tex_rough = nt.nodes.new("ShaderNodeTexImage")
    tex_rough.image = img_y_rough
    nt.links.new(tex_coord.outputs["UV"], tex_rough.inputs["Vector"])
    nt.links.new(tex_rough.outputs["Color"], bsdf.inputs["Roughness"])

    tex_norm = nt.nodes.new("ShaderNodeTexImage")
    tex_norm.image = img_y_norm
    nt.links.new(tex_coord.outputs["UV"], tex_norm.inputs["Vector"])
    norm_map = nt.nodes.new("ShaderNodeNormalMap")
    norm_map.inputs["Strength"].default_value = 0.45
    nt.links.new(tex_norm.outputs["Color"], norm_map.inputs["Color"])
    nt.links.new(norm_map.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = 0.16

    mats["yellow"] = mat_yellow

    # Helper for weathered metallic / industrial materials (packed 256x256 FFT textures for GLB fidelity)
    def make_weathered_mat(
        name,
        base_hex,
        grime_hex,
        metallic=0.8,
        rough_min=0.32,
        rough_max=0.62,
        noise_scale=12.0,
        bump_str=0.05,
        tex_size=256,
    ):
        seed = int.from_bytes(hashlib.md5(name.encode("utf-8")).digest()[:4], "little") % 100000
        k_hi = max(16.0, min(96.0, noise_scale * 2.5))
        macro = _tileable_fft_fbm(tex_size, seed=seed, beta=1.45, k_min=1.5, k_max=k_hi * 0.5)
        fine = _tileable_fft_fbm(tex_size, seed=seed + 7, beta=1.05, k_min=8.0, k_max=min(120.0, k_hi * 1.6))
        fac = np.clip(0.62 * macro + 0.38 * fine, 0.0, 1.0)
        # Keep grime organically mottled rather than muddy everywhere
        blend = _smoothstep(0.28, 0.78, fac)

        c_base = _hex_to_srgb_rgb(base_hex)[None, None, :]
        c_grime = _hex_to_srgb_rgb(grime_hex)[None, None, :]
        rgb = np.clip(c_base * (1.0 - blend[:, :, None]) + c_grime * blend[:, :, None], 0.0, 1.0)
        rgba_col = np.ones((tex_size, tex_size, 4), dtype=np.float32)
        rgba_col[:, :, :3] = rgb

        rough = np.clip(rough_min + (rough_max - rough_min) * blend, 0.05, 0.98).astype(np.float32)
        rgba_rgh = np.ones((tex_size, tex_size, 4), dtype=np.float32)
        rgba_rgh[:, :, 0] = rough
        rgba_rgh[:, :, 1] = rough
        rgba_rgh[:, :, 2] = rough

        img_c = _pack_image(f"{name}_BaseColor", tex_size, rgba_col, "sRGB")
        img_r = _pack_image(f"{name}_Roughness", tex_size, rgba_rgh, "Non-Color")

        m = bpy.data.materials.new(name)
        if m.node_tree is None:
            m.use_nodes = True
        nt_m = m.node_tree
        nt_m.nodes.clear()
        out_m = nt_m.nodes.new("ShaderNodeOutputMaterial")
        bsdf_m = nt_m.nodes.new("ShaderNodeBsdfPrincipled")
        nt_m.links.new(bsdf_m.outputs["BSDF"], out_m.inputs["Surface"])

        tc = nt_m.nodes.new("ShaderNodeTexCoord")
        tex_c = nt_m.nodes.new("ShaderNodeTexImage")
        tex_c.image = img_c
        nt_m.links.new(tc.outputs["UV"], tex_c.inputs["Vector"])
        nt_m.links.new(tex_c.outputs["Color"], bsdf_m.inputs["Base Color"])

        bsdf_m.inputs["Metallic"].default_value = metallic

        tex_r = nt_m.nodes.new("ShaderNodeTexImage")
        tex_r.image = img_r
        nt_m.links.new(tc.outputs["UV"], tex_r.inputs["Vector"])
        nt_m.links.new(tex_r.outputs["Color"], bsdf_m.inputs["Roughness"])

        # Subtle tangent-space normal map from roughness heightfield (avoids Blender 5.2 glTF
        # auto-converting ShaderNodeBump -> harsh scale=1.0 normalTexture)
        if bump_str > 0:
            h_f = (rough * 0.25).astype(np.float32)
            dx = (np.roll(h_f, -1, axis=1) - np.roll(h_f, 1, axis=1)) * 0.8
            dy = (np.roll(h_f, -1, axis=0) - np.roll(h_f, 1, axis=0)) * 0.8
            nx, ny, nz = -dx, -dy, np.ones_like(h_f)
            nl = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
            rgba_n = np.ones((tex_size, tex_size, 4), dtype=np.float32)
            rgba_n[:, :, 0] = np.clip(nx / nl * 0.5 + 0.5, 0.0, 1.0)
            rgba_n[:, :, 1] = np.clip(ny / nl * 0.5 + 0.5, 0.0, 1.0)
            rgba_n[:, :, 2] = np.clip(nz / nl * 0.5 + 0.5, 0.0, 1.0)
            img_n = _pack_image(f"{name}_Normal", tex_size, rgba_n, "Non-Color")
            tex_n = nt_m.nodes.new("ShaderNodeTexImage")
            tex_n.image = img_n
            nt_m.links.new(tc.outputs["UV"], tex_n.inputs["Vector"])
            nm = nt_m.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = min(0.35, bump_str * 4.0)
            nt_m.links.new(tex_n.outputs["Color"], nm.inputs["Color"])
            nt_m.links.new(nm.outputs["Normal"], bsdf_m.inputs["Normal"])

        return m

    mats["steel_light"] = make_weathered_mat(
        "WALLE_BrushedAluminum", "#8D959E", "#5A5853", metallic=0.86, rough_min=0.30, rough_max=0.50, noise_scale=16.0
    )
    mats["gunmetal"] = make_weathered_mat(
        "WALLE_DarkGunmetal", "#363B40", "#221E1A", metallic=0.78, rough_min=0.36, rough_max=0.66, noise_scale=10.0
    )
    mats["tread_rubber"] = make_weathered_mat(
        "WALLE_TreadRubber", "#26282A", "#4A3C2D", metallic=0.12, rough_min=0.72, rough_max=0.92, noise_scale=14.0, bump_str=0.10
    )
    mats["chrome"] = make_weathered_mat(
        "WALLE_Chrome", "#DCE2E8", "#B8C0C8", metallic=0.98, rough_min=0.08, rough_max=0.18, noise_scale=24.0, bump_str=0.01
    )
    mats["copper_rust"] = make_weathered_mat(
        "WALLE_RustAccent", "#7A4224", "#452312", metallic=0.45, rough_min=0.58, rough_max=0.86, noise_scale=14.0, bump_str=0.08
    )
    mats["panel_dark"] = make_weathered_mat(
        "WALLE_PanelBlack", "#15171A", "#232528", metallic=0.20, rough_min=0.28, rough_max=0.45, noise_scale=18.0, bump_str=0.02
    )

    # Emissive Solar Gauge Amber/Yellow
    mat_amber = bpy.data.materials.new("WALLE_SolarGaugeGlow")
    if mat_amber.node_tree is None:
        mat_amber.use_nodes = True
    bsdf_a = mat_amber.node_tree.nodes.get("Principled BSDF")
    bsdf_a.inputs["Base Color"].default_value = hex_to_rgba("#FFB81C")
    bsdf_a.inputs["Roughness"].default_value = 0.2
    bsdf_a.inputs["Emission Color"].default_value = hex_to_rgba("#FFAE14")
    bsdf_a.inputs["Emission Strength"].default_value = 6.0
    mats["amber_glow"] = mat_amber

    # Dim solar bar (uncharged top bars)
    mat_amber_dim = bpy.data.materials.new("WALLE_SolarGaugeDim")
    if mat_amber_dim.node_tree is None:
        mat_amber_dim.use_nodes = True
    bsdf_ad = mat_amber_dim.node_tree.nodes.get("Principled BSDF")
    bsdf_ad.inputs["Base Color"].default_value = hex_to_rgba("#3D3014")
    bsdf_ad.inputs["Roughness"].default_value = 0.35
    bsdf_ad.inputs["Emission Color"].default_value = hex_to_rgba("#7A5510")
    bsdf_ad.inputs["Emission Strength"].default_value = 0.35
    mats["amber_dim"] = mat_amber_dim

    # Red Accent (power button & WALL·E dot)
    mat_red = bpy.data.materials.new("WALLE_RedAccent")
    if mat_red.node_tree is None:
        mat_red.use_nodes = True
    bsdf_r = mat_red.node_tree.nodes.get("Principled BSDF")
    bsdf_r.inputs["Base Color"].default_value = hex_to_rgba("#C8281E")
    bsdf_r.inputs["Metallic"].default_value = 0.15
    bsdf_r.inputs["Roughness"].default_value = 0.32
    bsdf_r.inputs["Emission Color"].default_value = hex_to_rgba("#C8281E")
    bsdf_r.inputs["Emission Strength"].default_value = 0.25
    mats["red_accent"] = mat_red

    # White lettering
    mat_white = bpy.data.materials.new("WALLE_PlateWhite")
    if mat_white.node_tree is None:
        mat_white.use_nodes = True
    bsdf_w = mat_white.node_tree.nodes.get("Principled BSDF")
    bsdf_w.inputs["Base Color"].default_value = hex_to_rgba("#E4E2DC")
    bsdf_w.inputs["Metallic"].default_value = 0.1
    bsdf_w.inputs["Roughness"].default_value = 0.42
    mats["white_letter"] = mat_white

    # Dark Glossy Semi-Transparent Convex Camera Lens Glass (reveals iris + glint coating)
    mat_lens = bpy.data.materials.new("WALLE_LensGlass")
    if mat_lens.node_tree is None:
        mat_lens.use_nodes = True
    if hasattr(mat_lens, "surface_render_method"):
        mat_lens.surface_render_method = "BLENDED"
    bsdf_l = mat_lens.node_tree.nodes.get("Principled BSDF")
    bsdf_l.inputs["Base Color"].default_value = hex_to_rgba("#060D1A", alpha=0.28)
    bsdf_l.inputs["Metallic"].default_value = 0.05
    bsdf_l.inputs["Roughness"].default_value = 0.02
    bsdf_l.inputs["IOR"].default_value = 1.54
    bsdf_l.inputs["Alpha"].default_value = 0.28
    if "Specular IOR Level" in bsdf_l.inputs:
        bsdf_l.inputs["Specular IOR Level"].default_value = 0.92
    if "Coat Weight" in bsdf_l.inputs:
        bsdf_l.inputs["Coat Weight"].default_value = 1.0
    if "Coat Roughness" in bsdf_l.inputs:
        bsdf_l.inputs["Coat Roughness"].default_value = 0.02
    mats["lens_glass"] = mat_lens

    # Subtle Cyan-Blue Optical Reflection Coating Ring inside Lens
    mat_glint_blue = bpy.data.materials.new("WALLE_LensGlintBlue")
    if mat_glint_blue.node_tree is None:
        mat_glint_blue.use_nodes = True
    bsdf_gb = mat_glint_blue.node_tree.nodes.get("Principled BSDF")
    bsdf_gb.inputs["Base Color"].default_value = hex_to_rgba("#1E88C8")
    bsdf_gb.inputs["Metallic"].default_value = 0.85
    bsdf_gb.inputs["Roughness"].default_value = 0.14
    bsdf_gb.inputs["Emission Color"].default_value = hex_to_rgba("#38BDF8")
    bsdf_gb.inputs["Emission Strength"].default_value = 1.45
    mats["lens_glint_blue"] = mat_glint_blue

    mat_glint_amber = bpy.data.materials.new("WALLE_LensGlintAmber")
    if mat_glint_amber.node_tree is None:
        mat_glint_amber.use_nodes = True
    bsdf_ga = mat_glint_amber.node_tree.nodes.get("Principled BSDF")
    bsdf_ga.inputs["Base Color"].default_value = hex_to_rgba("#B87324")
    bsdf_ga.inputs["Metallic"].default_value = 0.80
    bsdf_ga.inputs["Roughness"].default_value = 0.18
    bsdf_ga.inputs["Emission Color"].default_value = hex_to_rgba("#E89B3C")
    bsdf_ga.inputs["Emission Strength"].default_value = 0.85
    mats["lens_glint_amber"] = mat_glint_amber

    # Bright tiny specular catchlight discs inside lens so eyes look alive
    mat_catchlight = bpy.data.materials.new("WALLE_LensCatchlight")
    if mat_catchlight.node_tree is None:
        mat_catchlight.use_nodes = True
    bsdf_cl = mat_catchlight.node_tree.nodes.get("Principled BSDF")
    bsdf_cl.inputs["Base Color"].default_value = hex_to_rgba("#EAF6FF")
    bsdf_cl.inputs["Roughness"].default_value = 0.05
    bsdf_cl.inputs["Emission Color"].default_value = hex_to_rgba("#E2F3FF")
    bsdf_cl.inputs["Emission Strength"].default_value = 3.8
    mats["lens_catchlight"] = mat_catchlight

    # Dark brushed steel for telescoping arm inner shaft (avoids vanishing against grey backdrop)
    mats["dark_steel"] = make_weathered_mat(
        "WALLE_DarkBrushedSteel", "#50565D", "#33312E", metallic=0.84, rough_min=0.30, rough_max=0.46, noise_scale=18.0, bump_str=0.03
    )

    return mats


# ==============================================================================
# PART 1: COMPACTOR CUBE BODY
# ==============================================================================


def build_body(col, mats):
    # Body center Z = 0.62, size = (0.80, 0.78, 0.76) -> Z from 0.24 to 1.00
    body_w, body_d, body_h = 0.80, 0.78, 0.76
    body_z = 0.62

    # Main compactor cube
    create_box(
        "Body_MainCube",
        (body_w, body_d, body_h),
        (0.0, 0.0, body_z),
        col,
        mats["yellow"],
        bevel=0.018,
        bevel_segs=3,
    )

    # Bottom heavy chassis plate
    create_box(
        "Body_BottomChassis",
        (body_w - 0.06, body_d - 0.06, 0.05),
        (0.0, 0.0, 0.23),
        col,
        mats["gunmetal"],
        bevel=0.008,
    )

    # Corner vertical trim rails (4 corners)
    for sx in (-1, 1):
        for sy in (-1, 1):
            create_box(
                f"Body_CornerTrim_{sx}_{sy}",
                (0.042, 0.042, body_h - 0.02),
                (sx * (body_w * 0.5 - 0.006), sy * (body_d * 0.5 - 0.006), body_z),
                col,
                mats["gunmetal"],
                bevel=0.006,
            )

    # Top lid seam frame & recessed collar
    create_box(
        "Body_TopPlate",
        (body_w - 0.08, body_d - 0.08, 0.022),
        (0.0, 0.0, 1.005),
        col,
        mats["yellow"],
        bevel=0.006,
    )
    # Top side carry/tie-down brackets
    for sx in (-1, 1):
        create_box(
            f"Body_TopRail_{sx}",
            (0.035, 0.56, 0.028),
            (sx * 0.34, 0.02, 1.015),
            col,
            mats["gunmetal"],
            bevel=0.004,
        )

    # --- FRONT UPPER CONTROL BEZEL (Z = 0.845 to 0.965, Y = -0.39) ---
    bezel_y = -body_d * 0.5 - 0.008
    create_box(
        "Front_ControlBezel",
        (0.70, 0.026, 0.125),
        (0.0, bezel_y, 0.905),
        col,
        mats["gunmetal"],
        bevel=0.005,
    )

    # Left side of control bezel: red power button & indicator
    create_box(
        "Front_LeftPanelInset",
        (0.20, 0.016, 0.085),
        (-0.21, bezel_y - 0.012, 0.905),
        col,
        mats["panel_dark"],
        bevel=0.003,
    )
    create_box(
        "Front_RedButton",
        (0.068, 0.018, 0.044),
        (-0.24, bezel_y - 0.020, 0.905),
        col,
        mats["red_accent"],
        bevel=0.004,
    )
    create_cylinder(
        "Front_StatusKnob",
        radius=0.018,
        depth=0.018,
        location=(-0.15, bezel_y - 0.020, 0.905),
        col=col,
        mat=mats["steel_light"],
        rotation=(math.radians(90), 0, 0),
        vertices=20,
        bevel=0.002,
    )

    # Right side of control bezel: Solar Battery Charge Gauge Panel
    create_box(
        "Front_SolarGaugeFrame",
        (0.26, 0.018, 0.092),
        (0.18, bezel_y - 0.012, 0.905),
        col,
        mats["panel_dark"],
        bevel=0.003,
    )
    # 8 emissive solar charge bars (7 lit amber/yellow, 1 dim top bar)
    num_bars = 8
    bar_start_x = 0.085
    bar_step_x = 0.026
    for i in range(num_bars):
        bar_h = 0.024 + i * 0.0052
        bx = bar_start_x + i * bar_step_x
        bz = 0.878 + bar_h * 0.5
        mat_bar = mats["amber_glow"] if i < 7 else mats["amber_dim"]
        create_box(
            f"Front_SolarBar_{i}",
            (0.016, 0.010, bar_h),
            (bx, bezel_y - 0.021, bz),
            col,
            mat_bar,
            bevel=0.001,
        )

    # Subtle solar-cell divider grid lines on the top control bezel + gauge frame
    for i in range(1, num_bars):
        dx = bar_start_x + (i - 0.5) * bar_step_x
        create_box(
            f"Front_SolarDivider_{i}",
            (0.0028, 0.012, 0.072),
            (dx, bezel_y - 0.019, 0.905),
            col,
            mats["gunmetal"],
            bevel=0.0,
        )
    # Fine horizontal solar-cell strip divider across top bezel face
    create_box(
        "Front_BezelTopSeam",
        (0.68, 0.004, 0.004),
        (0.0, bezel_y - 0.002, 0.967),
        col,
        mats["panel_dark"],
        bevel=0.0,
    )
    for k in range(5):
        create_box(
            f"Front_BezelTopCellDiv_{k}",
            (0.004, 0.028, 0.003),
            (-0.26 + k * 0.13, bezel_y, 0.968),
            col,
            mats["panel_dark"],
            bevel=0.0,
        )

    # --- RECESSED FRONT CHEST COMPACTOR DOOR (Z = 0.28 to 0.81) ---
    # Outer dark recessed frame
    create_box(
        "Front_DoorRecessFrame",
        (0.70, 0.024, 0.54),
        (0.0, -body_d * 0.5 - 0.002, 0.545),
        col,
        mats["gunmetal"],
        bevel=0.005,
    )
    # Inner yellow compactor door panel
    create_box(
        "Front_DoorPanel",
        (0.64, 0.024, 0.48),
        (0.0, -body_d * 0.5 - 0.010, 0.545),
        col,
        mats["yellow"],
        bevel=0.008,
    )
    # Small corner panel bolts/rivets on front frame, bezel corners, and side panels
    for sx in (-1, 1):
        for sz in (-1, 1):
            # Front control bezel corner rivets
            create_cylinder(
                f"Front_BezelRivet_{sx}_{sz}",
                radius=0.0065,
                depth=0.008,
                location=(sx * 0.332, bezel_y - 0.014, 0.905 + sz * 0.044),
                col=col,
                mat=mats["steel_light"],
                rotation=(math.radians(90), 0, 0),
                vertices=8,
                bevel=0.001,
            )
            # Front door frame corner bolts
            create_cylinder(
                f"Front_FrameBolt_{sx}_{sz}",
                radius=0.008,
                depth=0.010,
                location=(sx * 0.332, -body_d * 0.5 - 0.014, 0.545 + sz * 0.245),
                col=col,
                mat=mats["steel_light"],
                rotation=(math.radians(90), 0, 0),
                vertices=8,
                bevel=0.001,
            )
            # Side panel rivets (2x2 per side near upper/lower corners)
            for sy in (-1, 1):
                create_cylinder(
                    f"Side_PanelRivet_{sx}_{sy}_{sz}",
                    radius=0.008,
                    depth=0.010,
                    location=(sx * (body_w * 0.5 + 0.003), sy * 0.315, 0.62 + sz * 0.31),
                    col=col,
                    mat=mats["gunmetal"],
                    rotation=(0, math.radians(90), 0),
                    vertices=8,
                    bevel=0.001,
                )
    # Horizontal louvers across upper-mid chest door (6 angled slats)
    for i in range(6):
        lz = 0.725 - i * 0.036
        create_box(
            f"Front_Louver_{i}",
            (0.56, 0.020, 0.018),
            (0.0, -body_d * 0.5 - 0.024, lz),
            col,
            mats["gunmetal"],
            rotation=(math.radians(22), 0, 0),
            bevel=0.002,
        )

    # Bottom heavy door hinge bar
    create_cylinder(
        "Front_DoorHinge",
        radius=0.018,
        depth=0.60,
        location=(0.0, -body_d * 0.5 - 0.018, 0.29),
        col=col,
        mat=mats["gunmetal"],
        rotation=(0, math.radians(90), 0),
        vertices=18,
        bevel=0.002,
    )

    # Embossed WALL·E nameplate on lower-right of front chest door
    plate_x, plate_y, plate_z = 0.125, -body_d * 0.5 - 0.024, 0.395
    create_box(
        "Front_WALLE_Plate",
        (0.355, 0.012, 0.104),
        (plate_x, plate_y, plate_z),
        col,
        mats["panel_dark"],
        bevel=0.003,
    )
    red_dot_x = plate_x + 0.098
    red_dot_y = plate_y - 0.007
    # Enlarged red circle enclosing the "E" cleanly
    create_cylinder(
        "Front_WALLE_RedDot",
        radius=0.035,
        depth=0.012,
        location=(red_dot_x, red_dot_y, plate_z),
        col=col,
        mat=mats["red_accent"],
        rotation=(math.radians(90), 0, 0),
        vertices=36,
        bevel=0.001,
    )
    # Small white separator dot between "WALL" and red "E" circle
    create_cylinder(
        "Front_WALLE_SepDot",
        radius=0.0065,
        depth=0.010,
        location=(plate_x + 0.043, plate_y - 0.008, plate_z),
        col=col,
        mat=mats["white_letter"],
        rotation=(math.radians(90), 0, 0),
        vertices=20,
        bevel=0.001,
    )

    # 3D extruded text "WALL" and "E" converted to mesh and bbox-centered accurately
    def add_3d_text(name, text_str, loc, size, mat):
        font_curve = bpy.data.curves.new(name=name + "_Curve", type="FONT")
        font_curve.body = text_str
        font_curve.size = size
        font_curve.extrude = 0.004
        font_curve.bevel_depth = 0.0008
        font_curve.align_x = "CENTER"
        font_curve.align_y = "CENTER"
        txt_obj = bpy.data.objects.new(name, font_curve)
        link_to_collection(txt_obj, col)
        txt_obj.location = Vector(loc)
        txt_obj.rotation_euler = Euler((math.radians(90), 0, 0), "XYZ")
        txt_obj.data.materials.append(mat)
        # Convert to mesh so GLB exports it reliably
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        eval_obj = txt_obj.evaluated_get(depsgraph)
        mesh_data = bpy.data.meshes.new_from_object(eval_obj)
        mesh_obj = bpy.data.objects.new(name + "_MeshObj", mesh_data)
        link_to_collection(mesh_obj, col)
        mesh_obj.matrix_world = txt_obj.matrix_world.copy()
        bpy.data.objects.remove(txt_obj, do_unlink=True)
        bpy.data.curves.remove(font_curve, do_unlink=True)
        # Re-center actual glyph geometry in X and Z on exact target loc (eliminates font metric drift)
        bpy.context.view_layer.update()
        corners = [mesh_obj.matrix_world @ Vector(c) for c in mesh_obj.bound_box]
        cx = 0.5 * (min(c.x for c in corners) + max(c.x for c in corners))
        cz = 0.5 * (min(c.z for c in corners) + max(c.z for c in corners))
        mesh_obj.location.x += (loc[0] - cx)
        mesh_obj.location.z += (loc[2] - cz)
        return mesh_obj

    add_3d_text("Text_WALL", "WALL", (plate_x - 0.062, plate_y - 0.009, plate_z), 0.064, mats["white_letter"])
    add_3d_text("Text_E", "E", (red_dot_x, red_dot_y - 0.007, plate_z), 0.048, mats["white_letter"])

    # --- REAR SERVICE HATCH & VENT DETAIL (Y = +0.39) ---
    rear_y = body_d * 0.5 + 0.008
    create_box(
        "Rear_ServiceHatch",
        (0.64, 0.022, 0.56),
        (0.0, rear_y, 0.60),
        col,
        mats["gunmetal"],
        bevel=0.006,
    )
    create_box(
        "Rear_InnerPlate",
        (0.56, 0.020, 0.48),
        (0.0, rear_y + 0.008, 0.60),
        col,
        mats["yellow"],
        bevel=0.006,
    )
    for i in range(5):
        vz = 0.74 - i * 0.055
        create_box(
            f"Rear_VentRib_{i}",
            (0.44, 0.018, 0.022),
            (0.0, rear_y + 0.018, vz),
            col,
            mats["gunmetal"],
            bevel=0.003,
        )
    # Rear lower bumper bar
    create_box(
        "Rear_BumperBar",
        (0.68, 0.045, 0.065),
        (0.0, rear_y + 0.014, 0.28),
        col,
        mats["gunmetal"],
        bevel=0.006,
    )
    # 4 corner hex bolts on rear service hatch frame
    for sx in (-1, 1):
        for sz in (-1, 1):
            create_cylinder(
                f"Rear_HatchBolt_{sx}_{sz}",
                radius=0.0085,
                depth=0.010,
                location=(sx * 0.298, rear_y + 0.012, 0.60 + sz * 0.258),
                col=col,
                mat=mats["steel_light"],
                rotation=(math.radians(90), 0, 0),
                vertices=8,
                bevel=0.001,
            )


# ==============================================================================
# PART 2: TRIANGULAR CATERPILLAR TREADS (LEFT & RIGHT)
# ==============================================================================


def compute_three_circle_track_contour(circles, samples_per_unit=48):
    """
    Compute the exact outer convex tangent loop around 3 circles in 2D (Y, Z).
    circles: list of (cy, cz, r) in CCW order.
    Returns list of (y, z, ty, tz, ny, nz) evenly spaced along arc length.
    """
    n = len(circles)
    # For each adjacent pair (i -> j), compute outer tangent segment
    tangents = []
    for i in range(n):
        j = (i + 1) % n
        y1, z1, r1 = circles[i]
        y2, z2, r2 = circles[j]
        dy, dz = y2 - y1, z2 - z1
        dist = math.hypot(dy, dz)
        base_ang = math.atan2(dz, dy)
        # Angle offset for outer tangent (right-hand normal for CCW loop)
        cos_val = max(-1.0, min(1.0, (r1 - r2) / dist))
        alpha = math.acos(cos_val)
        # Outward normal angle for CCW order is base_ang - alpha
        n_ang = base_ang - alpha
        ny, nz = math.cos(n_ang), math.sin(n_ang)
        p1 = (y1 + r1 * ny, z1 + r1 * nz)
        p2 = (y2 + r2 * ny, z2 + r2 * nz)
        tangents.append((n_ang, p1, p2))

    # Build polyline of arcs + straight segments
    dense_pts = []
    for i in range(n):
        prev_idx = (i - 1) % n
        ang_start = tangents[prev_idx][0]
        ang_end = tangents[i][0]
        cy, cz, r = circles[i]
        # Ensure CCW angular sweep
        while ang_end <= ang_start:
            ang_end += 2.0 * math.pi
        arc_len = (ang_end - ang_start) * r
        steps = max(8, int(arc_len * samples_per_unit))
        for s in range(steps):
            a = ang_start + (ang_end - ang_start) * (s / steps)
            dense_pts.append((cy + r * math.cos(a), cz + r * math.sin(a)))

        # Straight segment from tangents[i][1] to tangents[i][2]
        p1, p2 = tangents[i][1], tangents[i][2]
        seg_len = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        s_steps = max(4, int(seg_len * samples_per_unit))
        for s in range(s_steps):
            t = s / s_steps
            dense_pts.append((p1[0] + (p2[0] - p1[0]) * t, p1[1] + (p2[1] - p1[1]) * t))

    return dense_pts


def sample_closed_loop(pts, num_shoes):
    """Resample a closed 2D polyline into num_shoes equidistant points with outward normals."""
    m = len(pts)
    cum = [0.0]
    for i in range(m):
        p0 = pts[i]
        p1 = pts[(i + 1) % m]
        cum.append(cum[-1] + math.hypot(p1[0] - p0[0], p1[1] - p0[1]))
    total_len = cum[-1]

    samples = []
    for k in range(num_shoes):
        target = (k / num_shoes) * total_len
        # Find segment
        idx = 0
        while idx < m - 1 and cum[idx + 1] < target:
            idx += 1
        seg_len = max(cum[idx + 1] - cum[idx], 1e-8)
        t = (target - cum[idx]) / seg_len
        p0 = pts[idx]
        p1 = pts[(idx + 1) % m]
        y = p0[0] + (p1[0] - p0[0]) * t
        z = p0[1] + (p1[1] - p0[1]) * t
        ty = (p1[0] - p0[0]) / seg_len
        tz = (p1[1] - p0[1]) / seg_len
        # Outward normal for CCW loop: (tz, -ty)
        ny, nz = tz, -ty
        samples.append((y, z, ty, tz, ny, nz))
    return samples


def create_solid_track_belt(name, dense_loop, x_center, width, inner_offset, outer_offset, col, mat):
    """Build a watertight closed rubber track belt loop hugging the 3 wheels with zero gaps."""
    n = len(dense_loop)
    # Compute smooth outward vertex normals for CCW 2D loop in (Y, Z)
    normals = []
    for i in range(n):
        p_prev = dense_loop[(i - 1) % n]
        p_next = dense_loop[(i + 1) % n]
        ty = p_next[0] - p_prev[0]
        tz = p_next[1] - p_prev[1]
        tlen = max(math.hypot(ty, tz), 1e-8)
        ty /= tlen
        tz /= tlen
        normals.append((tz, -ty))

    half_w = width * 0.5
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_to_collection(obj, col)

    bm = bmesh.new()
    rings = []  # 4 vertices per cross-section: inner_L, inner_R, outer_R, outer_L
    for i in range(n):
        y, z = dense_loop[i]
        ny, nz = normals[i]
        yi, zi = y + ny * inner_offset, z + nz * inner_offset
        yo, zo = y + ny * outer_offset, z + nz * outer_offset
        v0 = bm.verts.new((x_center - half_w, yi, zi))
        v1 = bm.verts.new((x_center + half_w, yi, zi))
        v2 = bm.verts.new((x_center + half_w, yo, zo))
        v3 = bm.verts.new((x_center - half_w, yo, zo))
        rings.append((v0, v1, v2, v3))

    for i in range(n):
        j = (i + 1) % n
        a0, a1, a2, a3 = rings[i]
        b0, b1, b2, b3 = rings[j]
        bm.faces.new((a0, a1, b1, b0))
        bm.faces.new((a1, a2, b2, b1))
        bm.faces.new((a2, a3, b3, b2))
        bm.faces.new((a3, a0, b0, b3))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    apply_box_uv(bm, uv_scale=1.6, uv_offset=name_uv_offset(name))
    bm.to_mesh(mesh)
    bm.free()

    if mat:
        obj.data.materials.append(mat)
    set_smooth(obj, angle_deg=35.0)
    return obj


def build_treads(col, mats):
    # Track circles in YZ plane (CCW order: Front -> Rear -> Top)
    # Outer belt sits at r + 0.014; grouser outer face reaches r + 0.040.
    # Place wheel bottoms at Z = 0.040 so grouser outer bottom rests cleanly at Z = 0.000!
    wheel_bottom_z = 0.040
    r_front = 0.105
    r_rear = 0.185
    r_top = 0.115
    c_front = (-0.36, wheel_bottom_z + r_front, r_front)   # (-0.36, 0.145, 0.105)
    c_rear = (0.28, wheel_bottom_z + r_rear, r_rear)       # (0.28, 0.225, 0.185)
    c_top = (0.09, 0.503, r_top)                           # (0.09, 0.503, 0.115)

    circles = [c_front, c_rear, c_top]
    # Offset circles outward by 0.014 for outer track belt surface
    belt_circles = [(cy, cz, r + 0.014) for (cy, cz, r) in circles]
    dense_loop = compute_three_circle_track_contour(belt_circles, samples_per_unit=64)
    num_shoes = 44
    shoe_samples = sample_closed_loop(dense_loop, num_shoes)

    # Central transverse drive axle connecting left & right treads under body
    create_cylinder(
        "Tread_MainAxle",
        radius=0.042,
        depth=1.18,
        location=(0.0, c_rear[0], c_rear[1]),
        col=col,
        mat=mats["gunmetal"],
        rotation=(0, math.radians(90), 0),
        vertices=24,
        bevel=0.003,
    )
    create_cylinder(
        "Tread_FrontSupportAxle",
        radius=0.028,
        depth=1.08,
        location=(0.0, -0.18, 0.188),
        col=col,
        mat=mats["gunmetal"],
        rotation=(0, math.radians(90), 0),
        vertices=20,
        bevel=0.002,
    )

    for side_idx, sx in enumerate((-1, 1)):
        side_name = "L" if sx < 0 else "R"
        tx = sx * 0.555
        tread_w = 0.24

        # 3 sprockets / rollers per side
        for r_name, (cy, cz, rad) in (
            ("FrontRoller", c_front),
            ("RearSprocket", c_rear),
            ("TopRoller", c_top),
        ):
            # Main roller drum
            create_cylinder(
                f"Tread_{side_name}_{r_name}",
                radius=rad,
                depth=tread_w - 0.025,
                location=(tx, cy, cz),
                col=col,
                mat=mats["gunmetal"],
                rotation=(0, math.radians(90), 0),
                vertices=32,
                bevel=0.005,
            )
            # Outer recessed hub cap
            create_cylinder(
                f"Tread_{side_name}_{r_name}_Hub",
                radius=rad * 0.52,
                depth=tread_w + 0.015,
                location=(tx, cy, cz),
                col=col,
                mat=mats["steel_light"],
                rotation=(0, math.radians(90), 0),
                vertices=24,
                bevel=0.003,
            )
            # Central axle bolt
            create_cylinder(
                f"Tread_{side_name}_{r_name}_Bolt",
                radius=rad * 0.22,
                depth=tread_w + 0.032,
                location=(tx, cy, cz),
                col=col,
                mat=mats["gunmetal"],
                rotation=(0, math.radians(90), 0),
                vertices=8,
                bevel=0.002,
            )

        # Bottom mid-support roller hugging inner belt surface
        mid_r = 0.068
        mid_y = -0.06
        mid_z = wheel_bottom_z + mid_r
        create_cylinder(
            f"Tread_{side_name}_MidRoller",
            radius=mid_r,
            depth=tread_w - 0.04,
            location=(tx, mid_y, mid_z),
            col=col,
            mat=mats["gunmetal"],
            rotation=(0, math.radians(90), 0),
            vertices=24,
            bevel=0.003,
        )
        # MidRoller hub axle + sturdy mounting bracket up to Lower bogie arm
        t_low = (mid_y - c_front[0]) / (c_rear[0] - c_front[0])
        arm_z_at_mid = c_front[1] + t_low * (c_rear[1] - c_front[1])
        br_h = (arm_z_at_mid - mid_z) + 0.025
        br_cz = 0.5 * (mid_z + arm_z_at_mid)
        create_cylinder(
            f"Tread_{side_name}_MidRollerAxle",
            radius=0.018,
            depth=tread_w + 0.012,
            location=(tx, mid_y, mid_z),
            col=col,
            mat=mats["steel_light"],
            rotation=(0, math.radians(90), 0),
            vertices=16,
            bevel=0.002,
        )
        for bx_off, lbl, bw in ((-sx * 0.055, "In", 0.038), (sx * 0.095, "Out", 0.024)):
            create_box(
                f"Tread_{side_name}_MidBracket_{lbl}",
                (bw, 0.056, br_h),
                (tx + bx_off, mid_y, br_cz),
                col,
                mats["gunmetal"],
                bevel=0.004,
            )

        # Angled triangular suspension arms / bogie frame (inner & outer struts)
        arm_pairs = [
            ((c_front[0], c_front[1]), (c_rear[0], c_rear[1]), "Lower"),
            ((c_front[0], c_front[1]), (c_top[0], c_top[1]), "FrontDiag"),
            ((c_rear[0], c_rear[1]), (c_top[0], c_top[1]), "RearDiag"),
        ]
        for (y1, z1), (y2, z2), arm_label in arm_pairs:
            mid_y_a = (y1 + y2) * 0.5
            mid_z_a = (z1 + z2) * 0.5
            length = math.hypot(y2 - y1, z2 - z1)
            ang = math.atan2(z2 - z1, y2 - y1)
            # Inner heavy bogie frame + outer strut
            create_box(
                f"Tread_{side_name}_Arm_{arm_label}",
                (0.048, length, 0.056),
                (tx - sx * 0.055, mid_y_a, mid_z_a),
                col,
                mats["copper_rust"],
                rotation=(ang, 0, 0),
                bevel=0.005,
            )
            create_box(
                f"Tread_{side_name}_OuterArm_{arm_label}",
                (0.022, length * 0.88, 0.036),
                (tx + sx * 0.095, mid_y_a, mid_z_a),
                col,
                mats["gunmetal"],
                rotation=(ang, 0, 0),
                bevel=0.004,
            )

        # Angled suspension strut from top roller into side of lower body
        create_box(
            f"Tread_{side_name}_BodyStrut",
            (0.18, 0.07, 0.07),
            (sx * 0.44, 0.09, 0.448),
            col,
            mats["gunmetal"],
            rotation=(0, sx * math.radians(-18), 0),
            bevel=0.005,
        )

        # 2 angled underbody hydraulic shock struts connecting Body_BottomChassis to tread axle frame
        create_piston(
            f"Tread_{side_name}_ShockFront",
            (sx * 0.30, -0.18, 0.235),
            (sx * 0.46, -0.18, 0.175),
            barrel_r=0.018,
            rod_r=0.010,
            col=col,
            mats=mats,
        )
        create_piston(
            f"Tread_{side_name}_ShockRear",
            (sx * 0.30, 0.22, 0.235),
            (sx * 0.45, 0.28, 0.225),
            barrel_r=0.020,
            rod_r=0.011,
            col=col,
            mats=mats,
        )

        # Continuous solid closed inner track belt loop hugging all 3 wheels (r-0.002 to r+0.014)
        create_solid_track_belt(
            f"Tread_{side_name}_InnerBelt",
            dense_loop,
            x_center=tx,
            width=tread_w - 0.02,
            inner_offset=-0.016,
            outer_offset=0.0,
            col=col,
            mat=mats["tread_rubber"],
        )

        # 44 interlocking caterpillar track shoes seated flush onto solid belt + grousers + side hinge pins
        for k, (sy, sz, ty, tz, ny, nz) in enumerate(shoe_samples):
            rot_x = math.atan2(tz, ty)
            # Base shoe plate (inner face at belt - 0.004, outer face at belt + 0.016)
            create_box(
                f"Tread_{side_name}_Shoe_{k:02d}",
                (tread_w, 0.050, 0.020),
                (tx, sy + ny * 0.006, sz + nz * 0.006),
                col,
                mats["tread_rubber"],
                rotation=(rot_x, 0, 0),
                bevel=0.0025,
                bevel_segs=1,
            )
            # Raised grouser traction rib (outer face at belt + 0.026 -> r + 0.040 -> Z = 0.000)
            create_box(
                f"Tread_{side_name}_Grouser_{k:02d}",
                (tread_w - 0.016, 0.016, 0.012),
                (tx, sy + ny * 0.020, sz + nz * 0.020),
                col,
                mats["gunmetal"],
                rotation=(rot_x, 0, 0),
                bevel=0.0018,
                bevel_segs=1,
            )
            # Side hinge pin linking adjacent shoes
            create_cylinder(
                f"Tread_{side_name}_HingePin_{k:02d}",
                radius=0.006,
                depth=tread_w + 0.016,
                location=(tx, sy + ty * 0.025 + ny * 0.006, sz + tz * 0.025 + nz * 0.006),
                col=col,
                mat=mats["steel_light"],
                rotation=(0, math.radians(90), 0),
                vertices=10,
                bevel=0.001,
            )


# ==============================================================================
# PART 3: SIDE HORIZONTAL RAILS, TELESCOPING ARMS & 3-FINGERED PINCER HANDS
# ==============================================================================


def build_arms(col, mats):
    for sx in (-1, 1):
        side = "L" if sx < 0 else "R"

        # Horizontal side rail mounted on body side (X = ±0.415)
        rail_x = sx * 0.415
        rail_z = 0.79
        create_box(
            f"Arm_{side}_SideRailBar",
            (0.032, 0.62, 0.068),
            (rail_x, -0.02, rail_z),
            col,
            mats["gunmetal"],
            bevel=0.005,
        )
        # Inner steel guide track rod
        create_cylinder(
            f"Arm_{side}_RailRod",
            radius=0.014,
            depth=0.58,
            location=(rail_x + sx * 0.016, -0.02, rail_z),
            col=col,
            mat=mats["chrome"],
            rotation=(math.radians(90), 0, 0),
            vertices=16,
            bevel=0.001,
        )
        # Rail end stops
        for ey, lbl in ((-0.33, "Front"), (0.29, "Rear")):
            create_box(
                f"Arm_{side}_RailStop_{lbl}",
                (0.052, 0.032, 0.092),
                (rail_x + sx * 0.008, ey, rail_z),
                col,
                mats["gunmetal"],
                bevel=0.004,
            )

        # Sliding shoulder carriage block at Y = -0.18
        sh_x = sx * 0.465
        sh_y = -0.18
        sh_z = rail_z
        create_box(
            f"Arm_{side}_ShoulderCarriage",
            (0.082, 0.11, 0.11),
            (sh_x, sh_y, sh_z),
            col,
            mats["steel_light"],
            bevel=0.006,
        )
        create_cylinder(
            f"Arm_{side}_ShoulderPivot",
            radius=0.044,
            depth=0.065,
            location=(sh_x + sx * 0.048, sh_y, sh_z),
            col=col,
            mat=mats["gunmetal"],
            rotation=(0, math.radians(90), 0),
            vertices=24,
            bevel=0.003,
        )

        # Telescoping arm angled forward and slightly downward in a friendly resting pose
        # Because WALL-E faces -Y: +pitch rotates (0,-1,0) downward; sx * -8 yaw angles hands inward toward X=0
        arm_pitch = math.radians(+10.0)
        arm_yaw = sx * math.radians(-8.0)
        arm_rot = Euler((arm_pitch, 0.0, arm_yaw), "XYZ")
        arm_mat = arm_rot.to_matrix()
        arm_dir = arm_mat @ Vector((0.0, -1.0, 0.0))
        right_vec = arm_mat @ Vector((1.0, 0.0, 0.0))
        up_vec = arm_mat @ Vector((0.0, 0.0, 1.0))

        arm_origin = Vector((sh_x + sx * 0.058, sh_y - 0.02, sh_z - 0.01))
        rod_rot = (arm_mat @ Euler((math.radians(90), 0, 0), "XYZ").to_matrix()).to_euler()

        # Outer telescoping sleeve (yellow weathered housing)
        p_outer = arm_origin + arm_dir * 0.14
        create_box(
            f"Arm_{side}_OuterSleeve",
            (0.088, 0.28, 0.092),
            p_outer,
            col,
            mats["yellow"],
            rotation=arm_rot,
            bevel=0.008,
        )
        # Stepped locking collar bridging OuterSleeve -> MidSleeve
        create_box(
            f"Arm_{side}_OuterCollar",
            (0.078, 0.036, 0.082),
            arm_origin + arm_dir * 0.275,
            col,
            mats["gunmetal"],
            rotation=arm_rot,
            bevel=0.005,
        )
        # Mid telescoping sleeve (dark brushed aluminum/steel)
        p_mid = arm_origin + arm_dir * 0.315
        create_box(
            f"Arm_{side}_MidSleeve",
            (0.066, 0.14, 0.070),
            p_mid,
            col,
            mats["steel_light"],
            rotation=arm_rot,
            bevel=0.006,
        )
        # Gunmetal ribbed bellows bridging MidSleeve -> WristCollar
        for b_idx in range(4):
            b_dist = 0.378 + b_idx * 0.019
            b_rad = 0.035 if b_idx % 2 == 0 else 0.029
            create_cylinder(
                f"Arm_{side}_Bellows_{b_idx}",
                radius=b_rad,
                depth=0.016,
                location=arm_origin + arm_dir * b_dist,
                col=col,
                mat=mats["gunmetal"],
                rotation=rod_rot,
                vertices=20,
                bevel=0.002,
            )
        # Thick inner brushed-steel shaft running continuously inside bellows to wrist
        p_rod = arm_origin + arm_dir * 0.405
        create_cylinder(
            f"Arm_{side}_InnerRod",
            radius=0.028,
            depth=0.125,
            location=p_rod,
            col=col,
            mat=mats["dark_steel"],
            rotation=rod_rot,
            vertices=20,
            bevel=0.002,
        )

        # Wrist collar
        wrist_pos = arm_origin + arm_dir * 0.465
        create_cylinder(
            f"Arm_{side}_WristCollar",
            radius=0.040,
            depth=0.056,
            location=wrist_pos,
            col=col,
            mat=mats["gunmetal"],
            rotation=rod_rot,
            vertices=22,
            bevel=0.003,
        )

        # Hand palm block (wider shovel-like base)
        palm_pos = arm_origin + arm_dir * 0.515
        create_box(
            f"Hand_{side}_Palm",
            (0.112, 0.072, 0.074),
            palm_pos,
            col,
            mats["steel_light"],
            rotation=arm_rot,
            bevel=0.006,
        )

        # 3-Fingered Pincer Hand: 2 wide flat upper scoop fingers with knuckle pins + 1 opposing thumb
        for f_idx, fx_off in enumerate((-0.030, 0.030)):
            knuckle_1 = palm_pos + arm_dir * 0.032 + right_vec * fx_off + up_vec * 0.024
            create_cylinder(
                f"Hand_{side}_UpperKnuckle_{f_idx}",
                radius=0.011,
                depth=0.052,
                location=knuckle_1,
                col=col,
                mat=mats["gunmetal"],
                rotation=(arm_mat @ Euler((0, math.radians(90), 0), "XYZ").to_matrix()).to_euler(),
                vertices=14,
                bevel=0.001,
            )
            f_rot_1_mat = arm_mat @ Euler((math.radians(8), 0, 0), "XYZ").to_matrix()
            f_dir_1 = f_rot_1_mat @ Vector((0, -1, 0))
            f_base = knuckle_1 + f_dir_1 * 0.044
            create_box(
                f"Hand_{side}_UpperFinger_{f_idx}_Prox",
                (0.048, 0.095, 0.016),
                f_base,
                col,
                mats["steel_light"],
                rotation=f_rot_1_mat.to_euler(),
                bevel=0.003,
            )
            knuckle_2 = knuckle_1 + f_dir_1 * 0.088
            create_cylinder(
                f"Hand_{side}_MidKnuckle_{f_idx}",
                radius=0.009,
                depth=0.050,
                location=knuckle_2,
                col=col,
                mat=mats["gunmetal"],
                rotation=(arm_mat @ Euler((0, math.radians(90), 0), "XYZ").to_matrix()).to_euler(),
                vertices=14,
                bevel=0.001,
            )
            f_rot_2_mat = arm_mat @ Euler((math.radians(28), 0, 0), "XYZ").to_matrix()
            f_dir_2 = f_rot_2_mat @ Vector((0, -1, 0))
            f_tip = knuckle_2 + f_dir_2 * 0.036
            create_box(
                f"Hand_{side}_UpperFinger_{f_idx}_Dist",
                (0.046, 0.076, 0.014),
                f_tip,
                col,
                mats["gunmetal"],
                rotation=f_rot_2_mat.to_euler(),
                bevel=0.0025,
            )

        # Lower opposable wide flat thumb scoop gently curled upward to oppose fingers
        th_knuckle_1 = palm_pos + arm_dir * 0.030 - up_vec * 0.028
        create_cylinder(
            f"Hand_{side}_ThumbKnuckle_0",
            radius=0.011,
            depth=0.058,
            location=th_knuckle_1,
            col=col,
            mat=mats["gunmetal"],
            rotation=(arm_mat @ Euler((0, math.radians(90), 0), "XYZ").to_matrix()).to_euler(),
            vertices=14,
            bevel=0.001,
        )
        th_rot_1_mat = arm_mat @ Euler((math.radians(-16), 0, 0), "XYZ").to_matrix()
        th_dir_1 = th_rot_1_mat @ Vector((0, -1, 0))
        th_base = th_knuckle_1 + th_dir_1 * 0.042
        create_box(
            f"Hand_{side}_Thumb_Prox",
            (0.056, 0.088, 0.016),
            th_base,
            col,
            mats["steel_light"],
            rotation=th_rot_1_mat.to_euler(),
            bevel=0.003,
        )
        th_knuckle_2 = th_knuckle_1 + th_dir_1 * 0.080
        create_cylinder(
            f"Hand_{side}_ThumbKnuckle_1",
            radius=0.009,
            depth=0.054,
            location=th_knuckle_2,
            col=col,
            mat=mats["gunmetal"],
            rotation=(arm_mat @ Euler((0, math.radians(90), 0), "XYZ").to_matrix()).to_euler(),
            vertices=14,
            bevel=0.001,
        )
        th_rot_2_mat = arm_mat @ Euler((math.radians(8), 0, 0), "XYZ").to_matrix()
        th_dir_2 = th_rot_2_mat @ Vector((0, -1, 0))
        th_tip = th_knuckle_2 + th_dir_2 * 0.032
        create_box(
            f"Hand_{side}_Thumb_Dist",
            (0.052, 0.068, 0.014),
            th_tip,
            col,
            mats["gunmetal"],
            rotation=th_rot_2_mat.to_euler(),
            bevel=0.0025,
        )


# ==============================================================================
# PART 4: ARTICULATED NECK, DUAL HYDRAULIC PISTONS & BINOCULAR EYES
# ==============================================================================


def create_piston(name, p_start, p_end, barrel_r, rod_r, col, mats):
    """Build a 2-part hydraulic piston (outer barrel + inner chrome rod) between two 3D points."""
    p0 = Vector(p_start)
    p1 = Vector(p_end)
    vec = p1 - p0
    length = vec.length
    if length < 1e-5:
        return
    quat = vec.to_track_quat("Z", "Y")
    rot = quat.to_euler()

    # Barrel covers bottom 55%
    barrel_len = length * 0.56
    barrel_center = p0 + vec * (0.56 * 0.5)
    create_cylinder(
        name + "_Barrel",
        radius=barrel_r,
        depth=barrel_len,
        location=barrel_center,
        col=col,
        mat=mats["gunmetal"],
        rotation=rot,
        vertices=18,
        bevel=0.002,
    )
    # Chrome rod covers upper 65%
    rod_len = length * 0.65
    rod_center = p1 - vec * (0.65 * 0.5)
    create_cylinder(
        name + "_Rod",
        radius=rod_r,
        depth=rod_len,
        location=rod_center,
        col=col,
        mat=mats["chrome"],
        rotation=rot,
        vertices=18,
        bevel=0.001,
    )
    # End clevis joints
    for idx, pt in enumerate((p0, p1)):
        create_cylinder(
            f"{name}_Mount_{idx}",
            radius=barrel_r * 1.15,
            depth=barrel_r * 2.2,
            location=pt,
            col=col,
            mat=mats["steel_light"],
            rotation=(0, math.radians(90), 0),
            vertices=14,
            bevel=0.002,
        )


def create_ring_tube(name, r_outer, r_inner, depth, location, col, mat, rotation=(0, 0, 0), vertices=36):
    """Create a hollow concentric ring/bezel tube centered along Z."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_to_collection(obj, col)

    bm = bmesh.new()
    half_d = depth * 0.5
    rings = []
    for i in range(vertices):
        a = (i / vertices) * 2.0 * math.pi
        ca, sa = math.cos(a), math.sin(a)
        v_in_b = bm.verts.new((r_inner * ca, r_inner * sa, -half_d))
        v_out_b = bm.verts.new((r_outer * ca, r_outer * sa, -half_d))
        v_out_t = bm.verts.new((r_outer * ca, r_outer * sa, half_d))
        v_in_t = bm.verts.new((r_inner * ca, r_inner * sa, half_d))
        rings.append((v_in_b, v_out_b, v_out_t, v_in_t))

    for i in range(vertices):
        j = (i + 1) % vertices
        a0, a1, a2, a3 = rings[i]
        b0, b1, b2, b3 = rings[j]
        bm.faces.new((a0, a1, b1, b0))
        bm.faces.new((a1, a2, b2, b1))
        bm.faces.new((a2, a3, b3, b2))
        bm.faces.new((a3, a0, b0, b3))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    apply_box_uv(bm, uv_scale=1.8, uv_offset=name_uv_offset(name))
    bm.to_mesh(mesh)
    bm.free()

    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    if mat:
        obj.data.materials.append(mat)
    set_smooth(obj, angle_deg=35.0)
    return obj


def create_ribbed_cable(name, ctrl_pts, base_r, rib_amp, num_ribs, col, mat, segments=44, sides=16):
    """Build a smooth curved black ribbed flex conduit along a 3D Catmull-Rom curve."""
    pts = [Vector(p) for p in ctrl_pts]
    n_c = len(pts)

    def eval_catmull(u):
        seg_f = u * (n_c - 1)
        i = min(int(seg_f), n_c - 2)
        t = seg_f - i
        p0 = pts[max(i - 1, 0)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(i + 2, n_c - 1)]
        t2 = t * t
        t3 = t2 * t
        return 0.5 * (
            (2.0 * p1)
            + (-p0 + p2) * t
            + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
            + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
        )

    samples = [eval_catmull(i / segments) for i in range(segments + 1)]
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_to_collection(obj, col)

    bm = bmesh.new()
    rings = []
    for i, pos in enumerate(samples):
        u = i / segments
        p_prev = samples[max(i - 1, 0)]
        p_next = samples[min(i + 1, segments)]
        tangent = (p_next - p_prev).normalized()
        ref = Vector((1.0, 0.0, 0.0)) if abs(tangent.x) < 0.9 else Vector((0.0, 1.0, 0.0))
        binorm = tangent.cross(ref).normalized()
        norm = binorm.cross(tangent).normalized()
        r = base_r + rib_amp * (0.5 + 0.5 * math.sin(u * num_ribs * 2.0 * math.pi))
        ring = []
        for s in range(sides):
            ang = (s / sides) * 2.0 * math.pi
            co = pos + (binorm * math.cos(ang) + norm * math.sin(ang)) * r
            ring.append(bm.verts.new(co))
        rings.append(ring)

    for i in range(segments):
        for s in range(sides):
            sn = (s + 1) % sides
            bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    apply_box_uv(bm, uv_scale=2.0, uv_offset=name_uv_offset(name))
    bm.to_mesh(mesh)
    bm.free()

    if mat:
        obj.data.materials.append(mat)
    set_smooth(obj, angle_deg=50.0)
    return obj


def _catmull_rom_closed_2d(ctrl_pts, total_samples=24):
    """Smoothly resample a closed 2D polygon using closed Catmull-Rom spline."""
    n = len(ctrl_pts)
    dense = []
    sub = 8
    for i in range(n):
        p0 = ctrl_pts[(i - 1) % n]
        p1 = ctrl_pts[i]
        p2 = ctrl_pts[(i + 1) % n]
        p3 = ctrl_pts[(i + 2) % n]
        for s in range(sub):
            t = s / sub
            t2 = t * t
            t3 = t2 * t
            x = 0.5 * (
                (2.0 * p1[0])
                + (-p0[0] + p2[0]) * t
                + (2.0 * p0[0] - 5.0 * p1[0] + 4.0 * p2[0] - p3[0]) * t2
                + (-p0[0] + 3.0 * p1[0] - 3.0 * p2[0] + p3[0]) * t3
            )
            z = 0.5 * (
                (2.0 * p1[1])
                + (-p0[1] + p2[1]) * t
                + (2.0 * p0[1] - 5.0 * p1[1] + 4.0 * p2[1] - p3[1]) * t2
                + (-p0[1] + 3.0 * p1[1] - 3.0 * p2[1] + p3[1]) * t3
            )
            dense.append((x, z))
    # Resample to exact total_samples equidistant points
    m = len(dense)
    cum = [0.0]
    for i in range(m):
        a, b = dense[i], dense[(i + 1) % m]
        cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    total_len = cum[-1]
    out = []
    for k in range(total_samples):
        target = (k / total_samples) * total_len
        idx = 0
        while idx < m - 1 and cum[idx + 1] < target:
            idx += 1
        seg_len = max(cum[idx + 1] - cum[idx], 1e-8)
        t = (target - cum[idx]) / seg_len
        a, b = dense[idx], dense[(idx + 1) % m]
        out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def make_teardrop_eye_profile(sx):
    """
    Create WALL-E's iconic smooth 24-point rounded binocular teardrop 2D cross-section in (X, Z)
    for the left (sx=-1) or right (sx=+1) eye housing.
    Fuller rounded outer lobe, gently sloped flat upper brow edge, smooth tapered inner-lower corner.
    """
    ctrl_pts = [
        (-0.105,  0.072),  # inner top curve
        (-0.045,  0.098),  # upper brow inner (slightly fuller)
        ( 0.032,  0.096),  # upper brow flat slope
        ( 0.098,  0.076),  # upper brow outer corner
        ( 0.140,  0.022),  # full rounded outer lobe upper
        ( 0.142, -0.040),  # full rounded outer lobe lower
        ( 0.102, -0.092),  # lower outer curve
        ( 0.026, -0.106),  # lower belly
        (-0.056, -0.088),  # tapered inner-lower curve
        (-0.106, -0.040),  # inner lower corner
        (-0.118,  0.018),  # inner side flat curve
    ]
    smooth_pts = _catmull_rom_closed_2d(ctrl_pts, total_samples=24)
    if sx < 0:
        return [(-x, z) for (x, z) in reversed(smooth_pts)]
    return smooth_pts


def create_contoured_brow_hood(name, profile_2d, sx, depth, thickness, location, col, mat, rotation):
    """Build a slim contoured brow hood strip sitting flush along the upper front rim of the eye housing."""
    # Select upper-facing arc vertices (z >= 0.056) ordered from left to right
    upper = [(x, z) for (x, z) in profile_2d if z >= 0.056]
    upper.sort(key=lambda p: p[0])
    if len(upper) < 3:
        return None
    # Expand outer contour outward along radial normal by thickness; inner hugs housing at -0.002
    inner_pts = []
    outer_pts = []
    for x, z in upper:
        r = max(math.hypot(x, z), 1e-6)
        nx, nz = x / r, z / r
        inner_pts.append((x - nx * 0.002, z - nz * 0.002))
        outer_pts.append((x + nx * thickness, z + nz * thickness))
    band_2d = inner_pts + list(reversed(outer_pts))
    return create_extruded_2d(
        name,
        band_2d,
        depth=depth,
        location=location,
        col=col,
        mat=mat,
        rotation=rotation,
        bevel=0.0025,
    )


def build_neck_and_head(col, mats):
    # Neck base rotating turret on top of body (Z = 1.00)
    create_cylinder(
        "Neck_BaseTurret",
        radius=0.125,
        depth=0.055,
        location=(0.0, 0.04, 1.035),
        col=col,
        mat=mats["gunmetal"],
        vertices=32,
        bevel=0.005,
    )
    create_cylinder(
        "Neck_BaseFlange",
        radius=0.095,
        depth=0.045,
        location=(0.0, 0.04, 1.075),
        col=col,
        mat=mats["steel_light"],
        vertices=24,
        bevel=0.004,
    )

    # Articulated 2-segment neck spine
    # Lower stalk: from (0, 0.04, 1.08) to (0, 0.11, 1.24)
    p_base = Vector((0.0, 0.04, 1.08))
    p_mid = Vector((0.0, 0.11, 1.24))
    p_head = Vector((0.0, -0.01, 1.37))

    def build_neck_link(name, p0, p1, w, d):
        vec = p1 - p0
        mid = (p0 + p1) * 0.5
        rot = vec.to_track_quat("Z", "Y").to_euler()
        create_box(
            name,
            (w, d, vec.length),
            mid,
            col,
            mats["gunmetal"],
            rotation=rot,
            bevel=0.006,
        )

    build_neck_link("Neck_LowerSpine", p_base, p_mid, 0.095, 0.072)
    build_neck_link("Neck_UpperSpine", p_mid, p_head, 0.082, 0.064)

    # Mid-neck articulated hinge drum
    create_cylinder(
        "Neck_MidHinge",
        radius=0.048,
        depth=0.14,
        location=p_mid,
        col=col,
        mat=mats["steel_light"],
        rotation=(0, math.radians(90), 0),
        vertices=24,
        bevel=0.004,
    )

    # Dual hydraulic pistons flanking the neck
    for sx in (-1, 1):
        side = "L" if sx < 0 else "R"
        create_piston(
            f"Neck_Piston_{side}",
            (sx * 0.082, -0.01, 1.06),
            (sx * 0.068, 0.02, 1.33),
            barrel_r=0.019,
            rod_r=0.011,
            col=col,
            mats=mats,
        )

    # Central binocular bridge / yoke at p_head
    head_y = -0.04
    head_z = 1.385
    create_cylinder(
        "Head_CenterBridge",
        radius=0.042,
        depth=0.16,
        location=(0.0, head_y + 0.02, head_z - 0.01),
        col=col,
        mat=mats["gunmetal"],
        rotation=(0, math.radians(90), 0),
        vertices=24,
        bevel=0.004,
    )

    # Binocular Eye Housings (Left & Right)
    for sx in (-1, 1):
        side = "L" if sx < 0 else "R"
        eye_x = sx * 0.165
        eye_y = head_y
        eye_z = head_z
        # Iconic WALL-E curious/droopy expression: outer corners droop DOWN (+11 deg for sx=+1)
        eye_roll = sx * math.radians(+11.0)
        eye_yaw = sx * math.radians(-2.5)
        eye_rot = Euler((0.0, eye_roll, eye_yaw), "XYZ")
        eye_mat = eye_rot.to_matrix()

        # Extruded smooth 24-point teardrop housing (depth along Y)
        profile_2d = make_teardrop_eye_profile(sx)
        housing_rot = (eye_mat @ Euler((math.radians(90), 0, 0), "XYZ").to_matrix()).to_euler()
        create_extruded_2d(
            f"Eye_{side}_Housing",
            profile_2d,
            depth=0.29,
            location=(eye_x, eye_y, eye_z),
            col=col,
            mat=mats["steel_light"],
            rotation=housing_rot,
            bevel=0.012,
        )

        # Rear housing end-cap dark accent + detailed circular focus motor cap with bolts
        back_offset = eye_mat @ Vector((0.0, 0.145, 0.0))
        back_pos = Vector((eye_x, eye_y, eye_z)) + back_offset
        back_dir = eye_mat @ Vector((0.0, 1.0, 0.0))
        create_extruded_2d(
            f"Eye_{side}_RearCap",
            [(x * 0.87, z * 0.87) for (x, z) in profile_2d],
            depth=0.024,
            location=back_pos,
            col=col,
            mat=mats["gunmetal"],
            rotation=housing_rot,
            bevel=0.005,
        )
        # Circular rear focus motor drum
        create_cylinder(
            f"Eye_{side}_RearMotorCap",
            radius=0.068,
            depth=0.032,
            location=back_pos + back_dir * 0.018 + (eye_mat @ Vector((sx * 0.012, 0.0, -0.003))),
            col=col,
            mat=mats["gunmetal"],
            rotation=housing_rot,
            vertices=28,
            bevel=0.004,
        )
        create_cylinder(
            f"Eye_{side}_RearMotorHub",
            radius=0.040,
            depth=0.022,
            location=back_pos + back_dir * 0.032 + (eye_mat @ Vector((sx * 0.012, 0.0, -0.003))),
            col=col,
            mat=mats["steel_light"],
            rotation=housing_rot,
            vertices=24,
            bevel=0.003,
        )
        create_cylinder(
            f"Eye_{side}_RearMotorScrew",
            radius=0.013,
            depth=0.012,
            location=back_pos + back_dir * 0.042 + (eye_mat @ Vector((sx * 0.012, 0.0, -0.003))),
            col=col,
            mat=mats["gunmetal"],
            rotation=housing_rot,
            vertices=6,
            bevel=0.001,
        )
        for b_idx in range(6):
            ang = (b_idx / 6.0) * 2.0 * math.pi
            bolt_local = Vector((sx * 0.012 + 0.054 * math.cos(ang), 0.145 + 0.033, -0.003 + 0.054 * math.sin(ang)))
            create_cylinder(
                f"Eye_{side}_RearBolt_{b_idx}",
                radius=0.006,
                depth=0.010,
                location=Vector((eye_x, eye_y, eye_z)) + (eye_mat @ bolt_local),
                col=col,
                mat=mats["steel_light"],
                rotation=housing_rot,
                vertices=8,
                bevel=0.001,
            )

        # Slim contoured brow hood strip flush along the upper front rim of the housing
        brow_offset = eye_mat @ Vector((0.0, -0.146, 0.0))
        create_contoured_brow_hood(
            f"Eye_{side}_VisorBrow",
            profile_2d,
            sx=sx,
            depth=0.052,
            thickness=0.013,
            location=Vector((eye_x, eye_y, eye_z)) + brow_offset,
            col=col,
            mat=mats["gunmetal"],
            rotation=housing_rot,
        )

        # Concentric hollow stepped camera lens rings protruding forward (-Y)
        lens_center_base = Vector((eye_x, eye_y, eye_z)) + (eye_mat @ Vector((sx * 0.012, -0.145, -0.004)))
        lens_fwd = eye_mat @ Vector((0.0, -1.0, 0.0))
        lens_rot = (eye_mat @ Euler((math.radians(90), 0, 0), "XYZ").to_matrix()).to_euler()

        # Deep dark lens backing cavity disc (pupil dark background)
        create_cylinder(
            f"Eye_{side}_LensBackPlate",
            radius=0.068,
            depth=0.016,
            location=lens_center_base + lens_fwd * 0.048,
            col=col,
            mat=mats["panel_dark"],
            rotation=lens_rot,
            vertices=36,
            bevel=0.0,
        )
        # Outer dark barrel ring (hollow tube)
        create_ring_tube(
            f"Eye_{side}_LensBarrelOuter",
            r_outer=0.088,
            r_inner=0.072,
            depth=0.056,
            location=lens_center_base + lens_fwd * 0.018,
            col=col,
            mat=mats["gunmetal"],
            rotation=lens_rot,
            vertices=36,
        )
        # Middle brushed steel stepped focus ring (hollow tube)
        create_ring_tube(
            f"Eye_{side}_LensRingMid",
            r_outer=0.078,
            r_inner=0.066,
            depth=0.040,
            location=lens_center_base + lens_fwd * 0.046,
            col=col,
            mat=mats["steel_light"],
            rotation=lens_rot,
            vertices=36,
        )
        # Inner dark stepped aperture bezel (hollow tube)
        create_ring_tube(
            f"Eye_{side}_LensBezelInner",
            r_outer=0.068,
            r_inner=0.059,
            depth=0.028,
            location=lens_center_base + lens_fwd * 0.062,
            col=col,
            mat=mats["panel_dark"],
            rotation=lens_rot,
            vertices=36,
        )
        # Stepped metallic aperture iris ring inside cavity
        create_ring_tube(
            f"Eye_{side}_ApertureIris",
            r_outer=0.049,
            r_inner=0.028,
            depth=0.008,
            location=lens_center_base + lens_fwd * 0.059,
            col=col,
            mat=mats["gunmetal"],
            rotation=lens_rot,
            vertices=32,
        )

        # Subtle cyan-blue optical coating ring (r=0.056) clearly visible behind semi-transparent GlassLens
        create_ring_tube(
            f"Eye_{side}_GlintRingBlue",
            r_outer=0.058,
            r_inner=0.050,
            depth=0.006,
            location=lens_center_base + lens_fwd * 0.064,
            col=col,
            mat=mats["lens_glint_blue"],
            rotation=lens_rot,
            vertices=36,
        )
        create_ring_tube(
            f"Eye_{side}_GlintRingAmber",
            r_outer=0.036,
            r_inner=0.031,
            depth=0.006,
            location=lens_center_base + lens_fwd * 0.063,
            col=col,
            mat=mats["lens_glint_amber"],
            rotation=lens_rot,
            vertices=32,
        )

        # Tiny bright catchlight discs sitting just inside the curved glass face (upper-left key glint)
        create_cylinder(
            f"Eye_{side}_CatchlightMain",
            radius=0.0085,
            depth=0.004,
            location=lens_center_base + lens_fwd * 0.080 + (eye_mat @ Vector((-0.019, 0.0, 0.019))),
            col=col,
            mat=mats["lens_catchlight"],
            rotation=lens_rot,
            vertices=18,
            bevel=0.0,
        )
        create_cylinder(
            f"Eye_{side}_CatchlightSub",
            radius=0.0040,
            depth=0.004,
            location=lens_center_base + lens_fwd * 0.083 + (eye_mat @ Vector((-0.007, 0.0, 0.012))),
            col=col,
            mat=mats["lens_catchlight"],
            rotation=lens_rot,
            vertices=14,
            bevel=0.0,
        )

        # Glossy semi-transparent convex glass lens dome (flattened UV sphere)
        lens_mesh = bpy.data.meshes.new(f"Eye_{side}_GlassLens_Mesh")
        lens_obj = bpy.data.objects.new(f"Eye_{side}_GlassLens", lens_mesh)
        link_to_collection(lens_obj, col)
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=0.060)
        bmesh.ops.scale(bm, vec=Vector((1.0, 0.42, 1.0)), verts=bm.verts)
        bm.to_mesh(lens_mesh)
        bm.free()
        lens_obj.location = lens_center_base + lens_fwd * 0.068
        lens_obj.rotation_euler = eye_rot
        lens_obj.data.materials.append(mats["lens_glass"])
        set_smooth(lens_obj, angle_deg=60.0)

    # Curved black ribbed flex cable running from back of head bridge down neck spine into body top plate
    create_cylinder(
        "Neck_CableGrommetTop",
        radius=0.026,
        depth=0.028,
        location=(0.0, head_y + 0.065, head_z - 0.012),
        col=col,
        mat=mats["gunmetal"],
        rotation=(math.radians(90), 0, 0),
        vertices=18,
        bevel=0.003,
    )
    create_cylinder(
        "Neck_CableGrommetBase",
        radius=0.028,
        depth=0.026,
        location=(0.0, 0.165, 1.018),
        col=col,
        mat=mats["gunmetal"],
        vertices=18,
        bevel=0.003,
    )
    create_ribbed_cable(
        "Neck_FlexCable",
        ctrl_pts=[
            (0.0, head_y + 0.065, head_z - 0.012),
            (0.0, 0.145, 1.32),
            (0.0, 0.200, 1.19),
            (0.0, 0.165, 1.018),
        ],
        base_r=0.016,
        rib_amp=0.0045,
        num_ribs=15,
        col=col,
        mat=mats["panel_dark"],
        segments=56,
        sides=16,
    )


# ==============================================================================
# APPLY MODIFIERS & SCALES, EXPORT GLB, STUDIO RENDER
# ==============================================================================


def finalize_walle_objects(walle_col):
    """Apply all scales cleanly and convert modifiers on WALL-E meshes before export."""
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    for obj in list(walle_col.objects):
        if obj.type == "MESH":
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            obj.select_set(False)


def build_rig(walle_col):
    """Parent every loose part under named joint empties without moving anything.

    Tree: WALLE_Root > Tread_L/R > *_Spin_* rollers
                     > Body_Pivot > Neck_Yaw > Head_Pivot > Eye_L/R_Pivot
                                  > Arm_L/R_Slide > Arm_L/R_Shoulder > Hand_L/R_Wrist
                                                  > Hand_L/R_Fingers + Hand_L/R_Thumb
    Joints are driven from Three.js by walle_rig.js.
    """
    bpy.context.view_layer.update()
    parts = {o.name: o for o in walle_col.objects}
    world = {n: o.matrix_world.copy() for n, o in parts.items()}

    def joint(name, loc, parent=None, rot_from=None, **props):
        e = bpy.data.objects.new(name, None)
        e.empty_display_size = 0.05
        walle_col.objects.link(e)
        rot = world[rot_from].to_quaternion() if rot_from else Matrix.Identity(3).to_quaternion()
        world[name] = Matrix.Translation(Vector(loc)) @ rot.to_matrix().to_4x4()
        e.parent = parent
        e.matrix_basis = (world[parent.name].inverted() if parent else Matrix()) @ world[name]
        for k, v in props.items():
            e[k] = v
        return e

    def at(part):
        return world[part].to_translation()

    root = joint("WALLE_Root", (0, 0, 0))
    body = joint("Body_Pivot", (0, 0, 0.30), root)
    neck = joint("Neck_Yaw", (0.0, 0.04, 1.01), body)
    head = joint("Head_Pivot", (0.0, -0.01, 1.37), neck)

    # First matching prefix wins, so specific prefixes come before general ones.
    rules = []
    for s, sx in (("L", -1), ("R", 1)):
        eye = joint(f"Eye_{s}_Pivot", (sx * 0.08, -0.04, 1.385), head)
        slide = joint(f"Arm_{s}_Slide", at(f"Arm_{s}_ShoulderCarriage"), body)
        shoulder = joint(f"Arm_{s}_Shoulder", at(f"Arm_{s}_ShoulderPivot"), slide)
        wrist = joint(f"Hand_{s}_Wrist", at(f"Arm_{s}_WristCollar"), shoulder, f"Arm_{s}_WristCollar")
        knuckles = (at(f"Hand_{s}_UpperKnuckle_0") + at(f"Hand_{s}_UpperKnuckle_1")) * 0.5
        fingers = joint(f"Hand_{s}_Fingers", knuckles, wrist, f"Hand_{s}_UpperKnuckle_0")
        thumb = joint(f"Hand_{s}_Thumb", at(f"Hand_{s}_ThumbKnuckle_0"), wrist, f"Hand_{s}_ThumbKnuckle_0")
        tread = joint(f"Tread_{s}", (0, 0, 0), root)
        for roller in ("FrontRoller", "RearSprocket", "TopRoller", "MidRoller"):
            part = f"Tread_{s}_{roller}"
            radius = max(max(abs(c[0]), abs(c[1])) for c in parts[part].bound_box)
            spin = joint(f"Tread_{s}_Spin_{roller}", at(part), tread, radius=radius)
            rules.append((part, spin))
        rules += [
            (f"Eye_{s}_", eye),
            (f"Arm_{s}_Rail", body),
            (f"Arm_{s}_SideRail", body),
            (f"Arm_{s}_ShoulderCarriage", slide),
            (f"Arm_{s}_WristCollar", wrist),
            (f"Arm_{s}_", shoulder),
            (f"Hand_{s}_Thumb", thumb),
            (f"Hand_{s}_Palm", wrist),
            (f"Hand_{s}_", fingers),
            (f"Tread_{s}_", tread),
        ]
    rules += [
        ("Tread_", root),
        ("Head_", head),
        ("Neck_CableGrommetTop", head),
        ("Neck_", neck),
        ("Body_", body),
        ("Front_", body),
        ("Rear_", body),
        ("Side_", body),
        ("Text_", body),
    ]
    for name, obj in parts.items():
        parent = next((p for prefix, p in rules if name.startswith(prefix)), None)
        if parent is None:
            raise RuntimeError(f"No rig joint for part: {name}")
        obj.parent = parent
        obj.matrix_parent_inverse = Matrix()
        obj.matrix_basis = world[parent.name].inverted() @ world[name]

    bpy.context.view_layer.update()
    drift = max((o.matrix_world.to_translation() - world[n].to_translation()).length for n, o in parts.items())
    if drift > 1e-4:
        raise RuntimeError(f"Rig moved parts by {drift:.6f} m")
    print(f"Rig: {len(parts)} parts, {len(walle_col.objects) - len(parts)} joints, drift={drift:.2e} m")


def export_walle_glb(walle_col, filepath):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in walle_col.objects:
        obj.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_materials="EXPORT",
        export_extras=True,
    )


def setup_studio_and_render(walle_col, renders_dir):
    os.makedirs(renders_dir, exist_ok=True)
    scene = bpy.context.scene
    studio_col = get_or_create_collection("_Studio")

    # Configure EEVEE
    engines = [
        e.identifier
        for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items
    ]
    if "BLENDER_EEVEE" in engines:
        scene.render.engine = "BLENDER_EEVEE"
    elif "BLENDER_EEVEE_NEXT" in engines:
        scene.render.engine = "BLENDER_EEVEE_NEXT"

    scene.render.resolution_x = 1024
    scene.render.resolution_y = 1024
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX" if "AgX" in [
        i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items
    ] else "Standard"
    scene.view_settings.exposure = 0.25

    # Studio world
    world = bpy.data.worlds.new("WALLE_StudioWorld")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.12, 0.14, 0.18, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    # Matte studio floor at Z = 0
    bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0.0, 0.0, -0.002))
    floor = bpy.context.active_object
    floor.name = "_StudioFloor"
    link_to_collection(floor, studio_col)
    floor_mat = bpy.data.materials.new("_StudioFloorMat")
    if floor_mat.node_tree is None:
        floor_mat.use_nodes = True
    bsdf = floor_mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.16, 0.17, 0.20, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.82
    floor.data.materials.append(floor_mat)

    # 3-Point Studio Lighting + Overhead Softbox
    target = Vector((0.0, -0.05, 0.76))

    def add_area(name, loc, energy, color, size):
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        ldata.color = color
        ldata.size = size
        lobj = bpy.data.objects.new(name, ldata)
        link_to_collection(lobj, studio_col)
        lobj.location = Vector(loc)
        lobj.rotation_euler = (target - lobj.location).to_track_quat("-Z", "Y").to_euler()

    add_area("_KeyLight", (2.6, -2.8, 2.8), 320.0, (1.0, 0.95, 0.88), 2.2)
    add_area("_FillLight", (-2.8, -2.0, 1.6), 130.0, (0.78, 0.88, 1.0), 2.6)
    add_area("_RimLight", (-1.0, 3.0, 2.5), 220.0, (0.95, 0.97, 1.0), 2.0)
    add_area("_FrontGlint", (0.5, -2.6, 1.9), 65.0, (1.0, 0.98, 0.95), 0.7)

    # Camera
    cam_data = bpy.data.cameras.new("_StudioCam")
    cam_obj = bpy.data.objects.new("_StudioCam", cam_data)
    link_to_collection(cam_obj, studio_col)
    scene.camera = cam_obj

    views = [
        ("front", Vector((0.0, -4.0, 0.78)), "ORTHO", 2.05, Vector((0.0, 0.0, 0.76))),
        ("side", Vector((4.0, 0.0, 0.78)), "ORTHO", 2.05, Vector((0.0, -0.05, 0.76))),
        ("rear", Vector((0.0, 4.0, 0.78)), "ORTHO", 2.05, Vector((0.0, 0.0, 0.76))),
        ("three_quarter", Vector((2.05, -2.85, 1.24)), "PERSP", None, Vector((0.0, -0.06, 0.72))),
    ]

    for name, loc, ctype, oscale, aim in views:
        cam_data.type = ctype
        if ctype == "ORTHO":
            cam_data.ortho_scale = oscale
        else:
            cam_data.lens = 52.0
        cam_obj.location = loc
        cam_obj.rotation_euler = (aim - loc).to_track_quat("-Z", "Y").to_euler()
        out_path = os.path.join(renders_dir, f"{name}.png")
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print(f"Rendered {out_path}")


def main():
    clear_scene()
    walle_col = get_or_create_collection("WALLE")
    mats = build_materials()

    build_body(walle_col, mats)
    build_treads(walle_col, mats)
    build_arms(walle_col, mats)
    build_neck_and_head(walle_col, mats)

    finalize_walle_objects(walle_col)
    build_rig(walle_col)
    # Print world bounding box dimensions before export
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    xs, ys, zs = [], [], []
    for o in walle_col.objects:
        if o.type == "MESH" and len(o.data.vertices) > 0:
            eo = o.evaluated_get(deps)
            for c in eo.bound_box:
                wc = eo.matrix_world @ Vector(c)
                xs.append(wc.x)
                ys.append(wc.y)
                zs.append(wc.z)
    print(
        f"WALLE World BBox: W={max(xs)-min(xs):.4f}m, L={max(ys)-min(ys):.4f}m, "
        f"H={max(zs)-min(zs):.4f}m, Z_min={min(zs):.4f}m, Z_max={max(zs):.4f}m"
    )
    export_walle_glb(walle_col, EXPORT_GLB_PATH)
    print(f"Exported GLB: {EXPORT_GLB_PATH}")

    setup_studio_and_render(walle_col, RENDERS_DIR)


if __name__ == "__main__":
    main()
