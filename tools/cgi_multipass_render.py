"""
Headless Blender 5.2 Cycles (HIP GPU) Shadow-Catcher + Multi-Pass AOV Renderer.

Usage:
    blender --background --factory-startup --python tools/cgi_multipass_render.py -- \\
        <input.glb> <output_dir> [options]

Options:
    --bg <path>         Background plate image (PNG/JPG). Auto-generated if omitted.
    --samples <int>     Render samples (default: 24).
    --res <WxH>         Resolution (default: 960x540).
    --engine <name>     CYCLES or EEVEE (default: CYCLES).
    --angle <deg>       Camera azimuth around subject in degrees (default: 38).
    --elev <deg>        Camera elevation angle in degrees (default: 14).
    --dist-mult <float> Camera distance multiplier relative to max bbox dim (default: 2.35).

Outputs in <output_dir>:
    - beauty_rgba.png   Transparent RGBA hero asset + shadow catcher
    - ao.png            Ambient Occlusion pass
    - mist_depth.png    Mist / Z-depth pass
    - comp_over_bg.png  Final composite over background plate with subtle AgX bloom
"""

import glob
import json
import math
import os
import re
import sys
import bpy
import numpy as np
from mathutils import Vector


def parse_args():
    argv = sys.argv
    usage = (
        "Usage: blender --background --factory-startup --python cgi_multipass_render.py -- "
        "<input.glb> <output_dir> [--bg <plate>] [--samples 24] [--res 960x540] "
        "[--engine CYCLES|EEVEE] [--angle 38] [--elev 14] [--dist-mult 2.35]"
    )
    if "--" not in argv:
        raise SystemExit(usage)
    args = argv[argv.index("--") + 1 :]
    if len(args) < 2:
        raise SystemExit(usage)

    opts = {
        "input_glb": os.path.abspath(args[0]),
        "output_dir": os.path.abspath(args[1]),
        "bg": None,
        "samples": 24,
        "res_x": 960,
        "res_y": 540,
        "engine": "CYCLES",
        "angle": 38.0,
        "elev": 14.0,
        "dist_mult": 2.35,
    }
    i = 2
    while i < len(args):
        flag = args[i]
        if flag == "--bg" and i + 1 < len(args):
            opts["bg"] = os.path.abspath(args[i + 1])
            i += 2
        elif flag == "--samples" and i + 1 < len(args):
            opts["samples"] = int(args[i + 1])
            i += 2
        elif flag == "--res" and i + 1 < len(args):
            w, h = args[i + 1].lower().split("x")
            opts["res_x"], opts["res_y"] = int(w), int(h)
            i += 2
        elif flag == "--engine" and i + 1 < len(args):
            eng = args[i + 1].upper()
            if eng not in ("CYCLES", "EEVEE"):
                raise SystemExit(f"Unsupported engine: {eng}\n{usage}")
            opts["engine"] = eng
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
        else:
            raise SystemExit(f"Unknown or incomplete option: {flag}\n{usage}")
    return opts


def get_mesh_bounds(objects):
    bmin = Vector((float("inf"), float("inf"), float("inf")))
    bmax = Vector((float("-inf"), float("-inf"), float("-inf")))
    found = False
    for obj in objects:
        if obj.type != "MESH" or not obj.data or len(obj.data.vertices) == 0:
            continue
        found = True
        for corner in obj.bound_box:
            wc = obj.matrix_world @ Vector(corner)
            bmin.x, bmin.y, bmin.z = min(bmin.x, wc.x), min(bmin.y, wc.y), min(bmin.z, wc.z)
            bmax.x, bmax.y, bmax.z = max(bmax.x, wc.x), max(bmax.y, wc.y), max(bmax.z, wc.z)
    if not found:
        return Vector((-0.5, -0.5, 0.0)), Vector((0.5, 0.5, 1.0))
    return bmin, bmax


def center_and_ground(imported_objects):
    bpy.context.view_layer.update()
    bmin, bmax = get_mesh_bounds(imported_objects)
    center_xy = Vector(((bmin.x + bmax.x) * 0.5, (bmin.y + bmax.y) * 0.5, bmin.z))
    roots = [o for o in imported_objects if o.parent is None]
    for root in roots:
        root.location -= center_xy
    bpy.context.view_layer.update()
    bmin, bmax = get_mesh_bounds(imported_objects)
    return bmin, bmax, bmax - bmin


def configure_engine(scene, opts):
    device_used = "CPU"
    if opts["engine"] == "CYCLES":
        scene.render.engine = "CYCLES"
        cy = scene.cycles
        cy.samples = opts["samples"]
        cy.use_denoising = True
        cy.max_bounces = 6
        cy.diffuse_bounces = 3
        cy.glossy_bounces = 4
        cy.transmission_bounces = 6
        cy.transparent_max_bounces = 6
        cy.sample_clamp_indirect = 6.0
        try:
            pf = bpy.context.preferences.addons["cycles"].preferences
            pf.compute_device_type = "HIP"
            pf.get_devices()
            hip_found = False
            for d in pf.devices:
                use_dev = d.type == "HIP"
                d.use = use_dev
                if use_dev:
                    hip_found = True
                    device_used = f"HIP:{d.name}"
            if hip_found:
                cy.device = "GPU"
            else:
                cy.device = "CPU"
                device_used = "CPU (no HIP device)"
        except Exception as exc:
            cy.device = "CPU"
            device_used = f"CPU (HIP fallback: {exc})"
    else:
        scene.render.engine = "BLENDER_EEVEE"
        device_used = "EEVEE"
        try:
            scene.eevee.taa_render_samples = max(16, opts["samples"])
            scene.eevee.use_raytracing = True
        except Exception:
            pass

    scene.render.resolution_x = opts["res_x"]
    scene.render.resolution_y = opts["res_y"]
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True
    scene.render.use_compositing = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.0
    return device_used


def setup_world_and_lighting(scene, size, dist):
    max_dim = max(size.x, size.y, size.z, 1.0)

    world = bpy.data.worlds.new("CGIWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.9

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elems = ramp.color_ramp.elements
    elems[0].position = 0.0
    elems[0].color = (0.14, 0.13, 0.15, 1.0)
    elems[1].position = 0.55
    elems[1].color = (0.85, 0.62, 0.42, 1.0)
    top = elems.new(1.0)
    top.color = (0.18, 0.30, 0.55, 1.0)

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Configure Mist pass bounds
    scene.world.mist_settings.use_mist = True
    scene.world.mist_settings.start = max(dist * 0.45, 0.1)
    scene.world.mist_settings.depth = max(dist * 1.45, 1.0)
    scene.world.mist_settings.falloff = "QUADRATIC"

    # Key SUN light (crisp sunset-hour shadow onto shadow catcher)
    sun_data = bpy.data.lights.new("KeySun", type="SUN")
    sun_data.energy = 4.2
    sun_data.color = (1.0, 0.88, 0.72)
    sun_data.angle = math.radians(2.2)
    sun = bpy.data.objects.new("KeySun", sun_data)
    scene.collection.objects.link(sun)
    sun.location = Vector((-max_dim * 2.5, -max_dim * 1.8, max_dim * 2.2))
    sun.rotation_euler = (Vector((0.0, 0.0, 0.0)) - sun.location).to_track_quat("-Z", "Y").to_euler()

    def add_area(name, loc, target, energy, color, area_size):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy * (max_dim ** 2)
        ld.color = color
        ld.size = area_size * max_dim
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = Vector(loc) * max_dim
        lo.rotation_euler = (Vector(target) - lo.location).to_track_quat("-Z", "Y").to_euler()
        return lo

    add_area("SkyFill", (2.4, -1.6, 2.2), (0, 0, size.z * 0.4), 55.0, (0.68, 0.82, 1.0), 2.5)
    add_area("WarmRim", (0.6, 2.8, 1.6), (0, 0, size.z * 0.5), 110.0, (1.0, 0.74, 0.48), 1.8)


def create_shadow_catcher(scene, opts, max_dim):
    bpy.ops.mesh.primitive_plane_add(size=max_dim * 14.0, location=(0.0, 0.0, -0.001))
    floor = bpy.context.active_object
    floor.name = "_ShadowCatcher"
    mat = bpy.data.materials.new("_ShadowCatcherMat")
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.18, 0.19, 0.21, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.82
    floor.data.materials.append(mat)
    if opts["engine"] == "CYCLES":
        floor.is_shadow_catcher = True
    return floor


def generate_auto_bg(path, width, height):
    y = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None]  # 0=bottom, 1=top
    x = np.linspace(0.0, 1.0, width, dtype=np.float32)[None, :]
    img_arr = np.ones((height, width, 4), dtype=np.float32)

    horizon = 0.40
    sky_mask = np.clip((y - horizon) / (1.0 - horizon), 0.0, 1.0)
    # Sky gradient: warm amber horizon -> dusk indigo zenith
    sky_r = (0.94 * (1.0 - sky_mask) ** 2.2) + (0.09 * sky_mask)
    sky_g = (0.56 * (1.0 - sky_mask) ** 2.8) + (0.14 * sky_mask)
    sky_b = (0.34 * (1.0 - sky_mask) ** 3.2) + (0.28 * sky_mask)
    # Sun glow core near left-center horizon
    sun_d2 = ((x - 0.28) * 1.6) ** 2 + ((y - (horizon + 0.06)) * 2.4) ** 2
    glow = np.exp(-sun_d2 * 14.0) * 0.85
    sky_r = np.clip(sky_r + glow * 1.0, 0.0, 1.0)
    sky_g = np.clip(sky_g + glow * 0.72, 0.0, 1.0)
    sky_b = np.clip(sky_b + glow * 0.36, 0.0, 1.0)

    # Dark textured asphalt studio floor below horizon
    g_mask = np.clip(y / horizon, 0.0, 1.0)
    rng = np.random.default_rng(42)
    grain = rng.normal(0.0, 0.012, (height, width)).astype(np.float32)
    fl_r = np.clip(0.07 + 0.16 * (g_mask ** 2.2) + glow * 0.18 + grain, 0.0, 1.0)
    fl_g = np.clip(0.075 + 0.12 * (g_mask ** 2.4) + glow * 0.12 + grain, 0.0, 1.0)
    fl_b = np.clip(0.095 + 0.10 * (g_mask ** 2.5) + glow * 0.06 + grain, 0.0, 1.0)

    is_sky = (y >= horizon).astype(np.float32)
    blend = np.clip((y - (horizon - 0.015)) / 0.03, 0.0, 1.0)
    img_arr[:, :, 0] = fl_r * (1.0 - blend) + sky_r * blend
    img_arr[:, :, 1] = fl_g * (1.0 - blend) + sky_g * blend
    img_arr[:, :, 2] = fl_b * (1.0 - blend) + sky_b * blend
    img_arr[:, :, 3] = 1.0
    _ = is_sky

    im = bpy.data.images.new("_AutoBG", width=width, height=height, alpha=True)
    im.pixels.foreach_set(img_arr.ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    return path


def setup_compositor(scene, opts, bg_path):
    vl = bpy.context.view_layer
    vl.use_pass_ambient_occlusion = True
    vl.use_pass_mist = True
    vl.use_pass_diffuse_direct = True
    vl.use_pass_glossy_direct = True
    vl.use_pass_emit = True

    ng = bpy.data.node_groups.new("CGIMultiPass", "CompositorNodeTree")
    scene.compositing_node_group = ng
    ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    rl = ng.nodes.new("CompositorNodeRLayers")
    rl.location = (-500, 0)

    bg_img = bpy.data.images.load(bg_path, check_existing=True)
    if bg_img.size[0] != opts["res_x"] or bg_img.size[1] != opts["res_y"]:
        bg_img.scale(opts["res_x"], opts["res_y"])
    bg_node = ng.nodes.new("CompositorNodeImage")
    bg_node.image = bg_img
    bg_node.location = (-500, -320)

    over = ng.nodes.new("CompositorNodeAlphaOver")
    over.location = (-100, -100)
    over.inputs["Factor"].default_value = 1.0
    over.inputs["Type"].default_value = "Over"

    glare = ng.nodes.new("CompositorNodeGlare")
    glare.location = (180, -100)
    glare.inputs["Type"].default_value = "Bloom"
    glare.inputs["Threshold"].default_value = 1.35
    glare.inputs["Strength"].default_value = 0.14
    glare.inputs["Size"].default_value = 0.55

    gout = ng.nodes.new("NodeGroupOutput")
    gout.location = (460, -100)

    ng.links.new(bg_node.outputs["Image"], over.inputs["Background"])
    ng.links.new(rl.outputs["Image"], over.inputs["Foreground"])
    ng.links.new(over.outputs["Image"], glare.inputs["Image"])
    ng.links.new(glare.outputs["Image"], gout.inputs[0])

    # Blender 5.2 CompositorNodeOutputFile API (file_output_items + directory/file_name)
    of = ng.nodes.new("CompositorNodeOutputFile")
    of.location = (180, 260)
    of.directory = opts["output_dir"]
    of.file_name = ""
    of.format.media_type = "IMAGE"
    of.format.file_format = "PNG"
    of.format.color_mode = "RGBA"

    of.file_output_items.new("RGBA", "beauty_rgba")
    ng.links.new(rl.outputs["Image"], of.inputs["beauty_rgba"])

    available_rl = [o.name for o in rl.outputs]
    ao_sock = next((n for n in ("Ambient Occlusion", "AO") if n in available_rl), None)
    if ao_sock:
        of.file_output_items.new("RGBA", "ao")
        ng.links.new(rl.outputs[ao_sock], of.inputs["ao"])
    if "Mist" in available_rl:
        of.file_output_items.new("RGBA", "mist_depth")
        ng.links.new(rl.outputs["Mist"], of.inputs["mist_depth"])
    return available_rl


def normalize_output_names(output_dir, stems):
    found = {}
    for stem in stems:
        exact = os.path.join(output_dir, f"{stem}.png")
        if os.path.isfile(exact):
            found[stem] = exact
            continue
        candidates = sorted(glob.glob(os.path.join(output_dir, f"{stem}*.png")))
        frame_matches = [
            c for c in candidates if re.match(rf"^{re.escape(stem)}_?\d+\.png$", os.path.basename(c))
        ]
        if frame_matches:
            src = frame_matches[-1]
            if os.path.exists(exact):
                os.remove(exact)
            os.replace(src, exact)
            found[stem] = exact
    return found


def main():
    opts = parse_args()
    if not os.path.isfile(opts["input_glb"]):
        raise FileNotFoundError(f"Input GLB not found: {opts['input_glb']}")
    os.makedirs(opts["output_dir"], exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=opts["input_glb"])
    imported = list(scene.objects)

    bmin, bmax, size = center_and_ground(imported)
    max_dim = max(size.x, size.y, size.z, 1.0)
    dist = max_dim * opts["dist_mult"]

    device_used = configure_engine(scene, opts)
    setup_world_and_lighting(scene, size, dist)
    create_shadow_catcher(scene, opts, max_dim)

    cam_data = bpy.data.cameras.new("CGICam")
    cam_data.lens = 50.0
    cam_data.clip_start = 0.01
    cam_data.clip_end = max_dim * 60.0
    cam = bpy.data.objects.new("CGICam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    az = math.radians(opts["angle"])
    el = math.radians(opts["elev"])
    target = Vector((0.0, 0.0, size.z * 0.40))
    cam.location = target + Vector((
        dist * math.cos(el) * math.sin(az),
        dist * math.cos(el) * math.cos(az),
        dist * math.sin(el),
    ))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()

    bg_path = opts["bg"] if opts["bg"] and os.path.isfile(opts["bg"]) else generate_auto_bg(
        os.path.join(opts["output_dir"], "_auto_bg.png"), opts["res_x"], opts["res_y"]
    )
    rl_outputs = setup_compositor(scene, opts, bg_path)

    comp_path = os.path.join(opts["output_dir"], "comp_over_bg.png")
    scene.render.filepath = comp_path
    scene.frame_set(1)
    bpy.ops.render.render(write_still=True)

    passes = normalize_output_names(opts["output_dir"], ("beauty_rgba", "ao", "mist_depth"))
    report = {
        "engine": scene.render.engine,
        "device": device_used,
        "resolution": [opts["res_x"], opts["res_y"]],
        "samples": opts["samples"],
        "asset_size_m": [round(size.x, 4), round(size.y, 4), round(size.z, 4)],
        "asset_min_z": round(bmin.z, 5),
        "rl_outputs": rl_outputs,
        "files": {**passes, "comp_over_bg": comp_path},
    }
    print("CGI_MULTIPASS_REPORT=" + json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
