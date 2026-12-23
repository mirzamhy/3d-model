"""
Headless Blender 5.2 Multi-Pass CGI Breakdown Renderer:
Wireframe | Zebra Curvature | Grey Clay + AO | Pastel/Mint Object-ID Clay | Exploded | Final PBR | 5-Band Wipe.

Usage:
    blender --background --factory-startup --python tools/blender_cgi_breakdown.py -- \\
        <input.glb> <output_dir> [options]

Options:
    --res <WxH>           Resolution (default: 1280x720)
    --angle <deg>         Camera azimuth around subject in degrees (default: 38)
    --elev <deg>          Camera elevation angle in degrees (default: 16)
    --dist-mult <float>   Camera distance multiplier vs max bbox dim (default: 2.35)
    --explode <float>     Explode strength for 04b_pastel_exploded.png (0 disables, default: 0.35)
    --palette <name>      pastel or mint (default: pastel)
"""

import json
import math
import os
import sys
import bpy
import numpy as np
from mathutils import Vector

PASTEL_PALETTE = [
    (0.32, 0.78, 0.56, 1.0),  # mint green
    (0.45, 0.72, 0.44, 1.0),  # sage green
    (0.24, 0.68, 0.62, 1.0),  # seafoam teal
    (0.84, 0.44, 0.58, 1.0),  # soft pink
    (0.52, 0.48, 0.86, 1.0),  # lavender
    (0.36, 0.66, 0.88, 1.0),  # sky blue
    (0.90, 0.58, 0.36, 1.0),  # peach
    (0.86, 0.78, 0.38, 1.0),  # butter yellow
]

MINT_PALETTE = [
    (0.18, 0.66, 0.42, 1.0),  # emerald clay
    (0.34, 0.80, 0.56, 1.0),  # mint green
    (0.52, 0.88, 0.68, 1.0),  # soft mint
    (0.16, 0.54, 0.44, 1.0),  # deep jade
    (0.26, 0.74, 0.64, 1.0),  # aqua mint
    (0.42, 0.70, 0.50, 1.0),  # sage moss
]


def parse_args():
    argv = sys.argv
    usage = (
        "Usage: blender --background --factory-startup --python blender_cgi_breakdown.py -- "
        "<input.glb> <output_dir> [--res 1280x720] [--angle 38] [--elev 16] "
        "[--dist-mult 2.35] [--explode 0.35] [--palette pastel|mint]"
    )
    if "--" not in argv:
        raise SystemExit(usage)
    args = argv[argv.index("--") + 1 :]
    if len(args) < 2:
        raise SystemExit(usage)

    opts = {
        "input_glb": os.path.abspath(args[0]),
        "output_dir": os.path.abspath(args[1]),
        "res_x": 1280,
        "res_y": 720,
        "angle": 38.0,
        "elev": 16.0,
        "dist_mult": 2.35,
        "explode": 0.35,
        "palette": "pastel",
    }
    i = 2
    while i < len(args):
        flag = args[i]
        if flag == "--res" and i + 1 < len(args):
            w, h = args[i + 1].lower().split("x")
            opts["res_x"], opts["res_y"] = int(w), int(h)
            i += 2
        elif flag == "--angle" and i + 1 < len(args):
            opts["angle"] = float(args[i + 1])
            i += 2
        elif flag == "--elev" and i + 1 < len(args):
            opts["elev"] = float(args[i + 1])
            i += 2
        elif flag == "--dist-mult" and i + 1 < len(args):
            opts["dist_mult"] = float(args[i + 1])
            i += 2
        elif flag == "--explode" and i + 1 < len(args):
            opts["explode"] = float(args[i + 1])
            i += 2
        elif flag == "--palette" and i + 1 < len(args):
            pal = args[i + 1].lower()
            if pal not in ("pastel", "mint"):
                raise SystemExit(f"Unsupported palette: {pal}\n{usage}")
            opts["palette"] = pal
            i += 2
        else:
            raise SystemExit(f"Unknown or incomplete option: {flag}\n{usage}")
    return opts


def get_obj_world_bbox(obj):
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    bmin = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
    bmax = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
    return bmin, bmax, (bmin + bmax) * 0.5


def get_scene_bounds(mesh_objs):
    bmin = Vector((float("inf"), float("inf"), float("inf")))
    bmax = Vector((float("-inf"), float("-inf"), float("-inf")))
    for obj in mesh_objs:
        omin, omax, _ = get_obj_world_bbox(obj)
        bmin.x, bmin.y, bmin.z = min(bmin.x, omin.x), min(bmin.y, omin.y), min(bmin.z, omin.z)
        bmax.x, bmax.y, bmax.z = max(bmax.x, omax.x), max(bmax.y, omax.y), max(bmax.z, omax.z)
    if bmin.x == float("inf"):
        return Vector((-0.5, -0.5, 0.0)), Vector((0.5, 0.5, 1.0))
    return bmin, bmax


def center_and_ground(imported, mesh_objs):
    bpy.context.view_layer.update()
    bmin, bmax = get_scene_bounds(mesh_objs)
    shift = Vector(((bmin.x + bmax.x) * 0.5, (bmin.y + bmax.y) * 0.5, bmin.z))
    for obj in imported:
        if obj.parent is None:
            obj.location -= shift
    bpy.context.view_layer.update()
    bmin, bmax = get_scene_bounds(mesh_objs)
    return bmin, bmax, bmax - bmin, (bmin + bmax) * 0.5


def setup_studio(scene, opts, size, center):
    max_dim = max(size.x, size.y, size.z, 1.0)
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = opts["res_x"]
    scene.render.resolution_y = opts["res_y"]
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.05

    world = bpy.data.worlds.new("BreakdownWorld")
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.024, 0.028, 0.038, 1.0)
        bg.inputs["Strength"].default_value = 0.9

    bpy.ops.mesh.primitive_plane_add(size=max_dim * 16.0, location=(0.0, 0.0, -0.002))
    floor = bpy.context.active_object
    floor.name = "_StudioFloor"
    fm = bpy.data.materials.new("_StudioFloorMat")
    bsdf = next(n for n in fm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.045, 0.050, 0.062, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.72
    floor.data.materials.append(fm)

    def area(name, offset, energy, col, area_size):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy * (max_dim ** 2)
        ld.color = col
        ld.size = area_size * max_dim
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = center + Vector(offset) * max_dim
        lo.rotation_euler = (center - lo.location).to_track_quat("-Z", "Y").to_euler()
        return lo

    area("_Key", (2.1, 2.2, 2.5), 145.0, (1.0, 0.97, 0.92), 1.8)
    area("_Fill", (-2.6, 1.4, 1.6), 72.0, (0.80, 0.90, 1.0), 2.6)
    area("_Rim", (-0.6, -2.8, 2.2), 115.0, (0.96, 0.97, 1.0), 1.5)

    cam_data = bpy.data.cameras.new("_BreakdownCam")
    cam_data.lens = 50.0
    cam_data.clip_start = 0.01
    cam_data.clip_end = max_dim * 60.0
    cam = bpy.data.objects.new("_BreakdownCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    dist = max_dim * opts["dist_mult"]
    az = math.radians(opts["angle"])
    el = math.radians(opts["elev"])
    target = Vector((0.0, 0.0, size.z * 0.42))
    cam.location = target + Vector((
        dist * math.cos(el) * math.sin(az),
        dist * math.cos(el) * math.cos(az),
        dist * math.sin(el),
    ))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    return floor, bg


def make_wireframe_mat():
    m = bpy.data.materials.new("_BD_Wire")
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    dark = nt.nodes.new("ShaderNodeEmission")
    dark.inputs["Color"].default_value = (0.010, 0.014, 0.022, 1.0)
    dark.inputs["Strength"].default_value = 1.0
    line = nt.nodes.new("ShaderNodeEmission")
    line.inputs["Color"].default_value = (0.42, 0.88, 1.0, 1.0)
    line.inputs["Strength"].default_value = 1.15
    wire = nt.nodes.new("ShaderNodeWireframe")
    wire.use_pixel_size = True
    wire.inputs["Size"].default_value = 0.72
    nt.links.new(wire.outputs["Fac"], mix.inputs["Fac"])
    nt.links.new(dark.outputs["Emission"], mix.inputs[1])
    nt.links.new(line.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def make_zebra_mat():
    m = bpy.data.materials.new("_BD_Zebra")
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    refl = nt.nodes.new("ShaderNodeVectorMath")
    refl.operation = "REFLECT"
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 22.0
    sine = nt.nodes.new("ShaderNodeMath")
    sine.operation = "SINE"
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = -0.10
    mr.inputs["From Max"].default_value = 0.10
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.015, 0.018, 0.024, 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0.96, 0.96, 0.98, 1.0)
    nt.links.new(geom.outputs["Incoming"], refl.inputs[0])
    nt.links.new(geom.outputs["Normal"], refl.inputs[1])
    nt.links.new(refl.outputs["Vector"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mul.inputs[0])
    nt.links.new(mul.outputs["Value"], sine.inputs[0])
    nt.links.new(sine.outputs["Value"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return m


def make_ao_clay_mat(name, base_rgba, max_dim, roughness=0.64):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.30
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = max(max_dim * 0.25, 0.05)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (base_rgba[0] * 0.28, base_rgba[1] * 0.28, base_rgba[2] * 0.30, 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = base_rgba
    nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def snapshot_materials(mesh_objs):
    saved = []
    for o in mesh_objs:
        saved.append((o, [(s.material, s.link) for s in o.material_slots], len(o.data.materials)))
    return saved


def apply_uniform_material(mesh_objs, mat):
    for o in mesh_objs:
        if len(o.material_slots) == 0:
            o.data.materials.append(mat)
        else:
            for s in o.material_slots:
                s.link = "OBJECT"
                s.material = mat


def apply_part_id_materials(mesh_objs, palette, max_dim):
    mat_cache = [make_ao_clay_mat(f"_BD_PartClay_{i}", col, max_dim, roughness=0.62) for i, col in enumerate(palette)]
    for idx, o in enumerate(sorted(mesh_objs, key=lambda x: x.name)):
        pm = mat_cache[idx % len(mat_cache)]
        if len(o.material_slots) == 0:
            o.data.materials.append(pm)
        else:
            for s in o.material_slots:
                s.link = "OBJECT"
                s.material = pm


def restore_materials(saved):
    for o, slot_data, orig_len in saved:
        if orig_len == 0:
            o.data.materials.clear()
        else:
            for i, s in enumerate(o.material_slots):
                if i < len(slot_data):
                    s.material, s.link = slot_data[i]


def polish_ferrari_preview(mesh_objs):
    # In-memory polish only for reference ferrari.glb placeholder BSDF values
    if not any(m and m.name == "Body_Color" for o in mesh_objs for m in o.data.materials):
        return
    m = bpy.data.materials.get("Body_Color")
    if m and m.node_tree:
        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            bsdf.inputs["Metallic"].default_value = 0.32
            bsdf.inputs["Roughness"].default_value = 0.22
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 1.0
            if "Coat Roughness" in bsdf.inputs:
                bsdf.inputs["Coat Roughness"].default_value = 0.03


def apply_explode(mesh_objs, model_center, max_dim, strength):
    orig_matrices = {o: o.matrix_world.copy() for o in mesh_objs}
    # Compute centers first before any object shifts
    centers = {}
    for o in mesh_objs:
        _, _, oc = get_obj_world_bbox(o)
        centers[o] = oc
    # Move children after parents or use direct matrix_world assignment top-down
    depth_map = {}
    for o in mesh_objs:
        d = 0
        p = o.parent
        while p:
            d += 1
            p = p.parent
        depth_map[o] = d
    for o in sorted(mesh_objs, key=lambda x: depth_map[x]):
        delta = centers[o] - model_center
        if delta.length < 1e-4:
            delta = Vector((0.0, 0.0, 1.0))
        else:
            delta.normalize()
        # Bias upward slightly like exploded CAD car assemblies
        up_bias = max(0.0, (centers[o].z - model_center.z) / max(max_dim * 0.25, 0.1))
        offset = Vector((delta.x, delta.y, delta.z * 0.65 + 0.35 + up_bias * 0.45)).normalized()
        mw = orig_matrices[o].copy()
        mw.translation = orig_matrices[o].translation + offset * (strength * max_dim * 0.38)
        o.matrix_world = mw
    bpy.context.view_layer.update()
    return orig_matrices


def restore_transforms(orig_matrices):
    depth_map = {}
    for o in orig_matrices:
        d = 0
        p = o.parent
        while p:
            d += 1
            p = p.parent
        depth_map[o] = d
    for o in sorted(orig_matrices.keys(), key=lambda x: depth_map[x]):
        o.matrix_world = orig_matrices[o]
    bpy.context.view_layer.update()


def load_noncolor_rgba(path):
    im = bpy.data.images.load(path, check_existing=False)
    im.colorspace_settings.name = "Non-Color"
    w, h = im.size[0], im.size[1]
    arr = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(arr)
    bpy.data.images.remove(im)
    return arr.reshape((h, w, 4))


def build_diagonal_wipe(pass_paths, out_path):
    imgs = [load_noncolor_rgba(p) for p in pass_paths]
    h, w, _ = imgs[0].shape
    n = len(imgs)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = (xx / float(w - 1)) + 0.14 * ((yy / float(h - 1)) - 0.5)
    u = (u - u.min()) / max(u.max() - u.min(), 1e-6)

    # Focus the 4 internal dividers across the subject span [0.30..0.70] so all 5 passes hit the car
    if n == 5:
        bounds = [0.0, 0.34, 0.45, 0.56, 0.67, 1.0]
    else:
        bounds = [i / float(n) for i in range(n + 1)]

    out = np.zeros_like(imgs[0])
    for i in range(n):
        lo, hi = bounds[i], bounds[i + 1]
        mask = (u >= lo) & (u < hi if i < n - 1 else u <= hi)
        out[mask] = imgs[i][mask]

    # Glowing 3px-ish diagonal divider lines
    for b in bounds[1:-1]:
        line = np.abs(u - b) < 0.0022
        out[line, 0] = 0.45
        out[line, 1] = 0.90
        out[line, 2] = 1.00
        out[line, 3] = 1.00

    res = bpy.data.images.new("_BreakdownWipe", width=w, height=h, alpha=True, is_data=True)
    res.pixels.foreach_set(np.clip(out, 0.0, 1.0).ravel())
    res.filepath_raw = out_path
    res.file_format = "PNG"
    res.save()
    return out_path


def render_to(scene, path):
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def main():
    opts = parse_args()
    if not os.path.isfile(opts["input_glb"]):
        raise FileNotFoundError(f"Input GLB not found: {opts['input_glb']}")
    os.makedirs(opts["output_dir"], exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=opts["input_glb"])
    imported = list(scene.objects)
    mesh_objs = [o for o in imported if o.type == "MESH" and o.data and len(o.data.vertices) > 0]

    _, _, size, center = center_and_ground(imported, mesh_objs)
    max_dim = max(size.x, size.y, size.z, 1.0)
    floor, bg = setup_studio(scene, opts, size, center)

    orig_vt = scene.view_settings.view_transform
    orig_exp = scene.view_settings.exposure
    orig_bg = tuple(bg.inputs["Color"].default_value) if bg else None
    saved_mats = snapshot_materials(mesh_objs)
    out = opts["output_dir"]
    files = {}

    try:
        # 1. Wireframe-on-shaded
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.exposure = 0.0
        if bg:
            bg.inputs["Color"].default_value = (0.015, 0.018, 0.025, 1.0)
        floor.hide_render = True
        apply_uniform_material(mesh_objs, make_wireframe_mat())
        files["wireframe"] = render_to(scene, os.path.join(out, "01_wireframe.png"))

        # 2. Zebra curvature reflection
        apply_uniform_material(mesh_objs, make_zebra_mat())
        files["zebra"] = render_to(scene, os.path.join(out, "02_zebra.png"))

        # 3. Grey Clay + AO
        scene.view_settings.view_transform = orig_vt
        scene.view_settings.exposure = orig_exp
        if bg:
            bg.inputs["Color"].default_value = orig_bg
        floor.hide_render = False
        apply_uniform_material(mesh_objs, make_ao_clay_mat("_BD_GreyClay", (0.76, 0.76, 0.78, 1.0), max_dim))
        files["clay_ao"] = render_to(scene, os.path.join(out, "03_clay_ao.png"))

        # 4. Pastel / Mint-Green Object-ID Clay
        palette = MINT_PALETTE if opts["palette"] == "mint" else PASTEL_PALETTE
        apply_part_id_materials(mesh_objs, palette, max_dim)
        files["part_clay"] = render_to(scene, os.path.join(out, "04_pastel_part_clay.png"))

        # 4b. Exploded Object-ID Clay
        if opts["explode"] > 0:
            orig_tf = apply_explode(mesh_objs, center, max_dim, opts["explode"])
            files["part_exploded"] = render_to(scene, os.path.join(out, "04b_pastel_exploded.png"))
            restore_transforms(orig_tf)

        # 5. Final PBR Beauty
        restore_materials(saved_mats)
        polish_ferrari_preview(mesh_objs)
        files["final_pbr"] = render_to(scene, os.path.join(out, "05_final_pbr.png"))
    finally:
        restore_materials(saved_mats)

    # 6. 5-Band Diagonal Breakdown Wipe
    wipe_path = os.path.join(out, "06_breakdown_wipe.png")
    files["breakdown_wipe"] = build_diagonal_wipe(
        [files["wireframe"], files["zebra"], files["clay_ao"], files["part_clay"], files["final_pbr"]],
        wipe_path,
    )

    print("CGI_BREAKDOWN_REPORT=" + json.dumps({
        "palette": opts["palette"],
        "explode": opts["explode"],
        "mesh_count": len(mesh_objs),
        "resolution": [opts["res_x"], opts["res_y"]],
        "files": files,
    }, indent=2))


if __name__ == "__main__":
    main()
