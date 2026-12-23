"""
Headless Blender 5.2 Green-Screen ("Ijo-Ijo") VFX Compositor:
Keying + Despill + Light-Wrap + AlphaOver + Bloom.

Usage:
    blender --background --factory-startup --python tools/vfx_compositor.py -- \\
        --fg <greenscreen.png> --bg <bg.png> --out <output_dir> [options]

    blender --background --factory-startup --python tools/vfx_compositor.py -- \\
        --demo --out <output_dir>

Options:
    --key-color r,g,b   Key screen linear/sRGB color (default: 0.08,0.78,0.12)
    --black <float>     Matte clip black level (default: 0.08)
    --white <float>     Matte clip white level (default: 0.88)
    --despill <float>   Despill strength 0..1 (default: 0.90)
    --lightwrap <float> Edge light-wrap mix 0..1 (default: 0.35)
    --bloom <float>     Subtle bloom strength (default: 0.14)
"""

import glob
import json
import os
import re
import sys
import bpy
import numpy as np


def parse_args():
    argv = sys.argv
    usage = (
        "Usage: blender --background --factory-startup --python vfx_compositor.py -- "
        "[--demo | --fg <img.png> --bg <img.png>] --out <output_dir>"
    )
    if "--" not in argv:
        raise SystemExit(usage)
    args = argv[argv.index("--") + 1 :]
    opts = {
        "demo": False,
        "fg": None,
        "bg": None,
        "out": None,
        "key_color": (0.08, 0.78, 0.12),
        "black": 0.25,
        "white": 0.78,
        "despill": 0.90,
        "lightwrap": 0.35,
        "bloom": 0.14,
    }
    i = 0
    while i < len(args):
        flag = args[i]
        if flag == "--demo":
            opts["demo"] = True
            i += 1
        elif flag == "--fg" and i + 1 < len(args):
            opts["fg"] = os.path.abspath(args[i + 1])
            i += 2
        elif flag == "--bg" and i + 1 < len(args):
            opts["bg"] = os.path.abspath(args[i + 1])
            i += 2
        elif flag == "--out" and i + 1 < len(args):
            opts["out"] = os.path.abspath(args[i + 1])
            i += 2
        elif flag == "--key-color" and i + 1 < len(args):
            opts["key_color"] = tuple(float(v) for v in args[i + 1].split(","))
            i += 2
        elif flag == "--black" and i + 1 < len(args):
            opts["black"] = float(args[i + 1])
            i += 2
        elif flag == "--white" and i + 1 < len(args):
            opts["white"] = float(args[i + 1])
            i += 2
        elif flag == "--despill" and i + 1 < len(args):
            opts["despill"] = float(args[i + 1])
            i += 2
        elif flag == "--lightwrap" and i + 1 < len(args):
            opts["lightwrap"] = float(args[i + 1])
            i += 2
        elif flag == "--bloom" and i + 1 < len(args):
            opts["bloom"] = float(args[i + 1])
            i += 2
        else:
            raise SystemExit(f"Unknown or incomplete option: {flag}\n{usage}")

    if not opts["out"]:
        raise SystemExit(usage)
    if not opts["demo"] and (not opts["fg"] or not opts["bg"]):
        raise SystemExit(usage)
    return opts


def save_rgba_png(name, arr, path):
    h, w, _ = arr.shape
    im = bpy.data.images.new(name, width=w, height=h, alpha=True)
    im.pixels.foreach_set(np.clip(arr, 0.0, 1.0).astype(np.float32).ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    return path


def draw_x_marker(arr, cx, cy, arm=12, thick=3):
    h, w, _ = arr.shape
    yy, xx = np.ogrid[:h, :w]
    d1 = np.abs((xx - cx) - (yy - cy))
    d2 = np.abs((xx - cx) + (yy - cy))
    box = (np.abs(xx - cx) <= arm) & (np.abs(yy - cy) <= arm)
    outer = box & ((d1 <= thick + 1.5) | (d2 <= thick + 1.5))
    inner = box & ((d1 <= thick - 0.5) | (d2 <= thick - 0.5))
    arr[outer, :3] = (0.04, 0.08, 0.04)
    arr[inner, :3] = (0.94, 0.96, 0.94)


def generate_demo_plates(out_dir, w=960, h=540):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)  # y=0 bottom, y=h-1 top
    u = xx / float(w - 1)
    v = yy / float(h - 1)

    # 1. Moody twilight sci-fi horizon background plate
    bg = np.ones((h, w, 4), dtype=np.float32)
    horizon = 0.36
    sky_t = np.clip((v - horizon) / (1.0 - horizon), 0.0, 1.0)
    sun_d2 = ((u - 0.62) * 1.55) ** 2 + ((v - (horizon + 0.09)) * 2.35) ** 2
    sun_core = np.exp(-sun_d2 * 55.0)
    sun_halo = np.exp(-sun_d2 * 8.5)

    bg_r = 0.08 * sky_t + 0.88 * (1.0 - sky_t) ** 2.6 + sun_halo * 0.62 + sun_core * 0.85
    bg_g = 0.10 * sky_t + 0.44 * (1.0 - sky_t) ** 3.0 + sun_halo * 0.36 + sun_core * 0.72
    bg_b = 0.24 * sky_t + 0.28 * (1.0 - sky_t) ** 2.8 + sun_halo * 0.18 + sun_core * 0.42

    # Distant city silhouette band at horizon
    skyline = np.zeros((h, w), dtype=np.float32)
    rng = np.random.default_rng(7)
    x_pos = 0
    while x_pos < w:
        bw = int(rng.integers(14, 42))
        bh = int(rng.integers(14, 98))
        top_y = int(horizon * h) + bh
        mask_x = (xx >= x_pos) & (xx < x_pos + bw) & (yy >= horizon * h - 4) & (yy < top_y)
        skyline[mask_x] = 1.0
        # Warm distant lit windows
        if bh > 32:
            for wy in range(int(horizon * h) + 8, top_y - 6, 9):
                for wx in range(x_pos + 4, min(w, x_pos + bw - 4), 7):
                    if rng.random() > 0.62:
                        skyline[wy : wy + 3, wx : wx + 3] = 2.0
        x_pos += bw + int(rng.integers(2, 10))

    ground_blend = np.clip((v - horizon) / 0.02, 0.0, 1.0)
    fl_t = np.clip(v / horizon, 0.0, 1.0)
    fl_r = 0.05 + 0.24 * fl_t ** 2.4 + sun_halo * 0.20
    fl_g = 0.055 + 0.14 * fl_t ** 2.6 + sun_halo * 0.12
    fl_b = 0.085 + 0.14 * fl_t ** 2.6 + sun_halo * 0.08

    bg[:, :, 0] = fl_r * (1.0 - ground_blend) + bg_r * ground_blend
    bg[:, :, 1] = fl_g * (1.0 - ground_blend) + bg_g * ground_blend
    bg[:, :, 2] = fl_b * (1.0 - ground_blend) + bg_b * ground_blend
    bldg = skyline == 1.0
    bg[bldg, 0] = bg[bldg, 0] * 0.22 + 0.05
    bg[bldg, 1] = bg[bldg, 1] * 0.22 + 0.05
    bg[bldg, 2] = bg[bldg, 2] * 0.26 + 0.09
    win = skyline == 2.0
    bg[win, 0], bg[win, 1], bg[win, 2] = 1.0, 0.78, 0.45

    bg_path = save_rgba_png("DemoBG", bg, os.path.join(out_dir, "00_bg_plate.png"))

    # 2. Unevenly lit green-screen studio plate with tracking markers + hero visor actor
    fg = np.ones((h, w, 4), dtype=np.float32)
    vig = 1.0 - 0.18 * (((u - 0.5) * 1.8) ** 2 + ((v - 0.52) * 1.8) ** 2)
    vig = np.clip(vig, 0.65, 1.05)
    # Studio green screen (#14c71f area)
    fg[:, :, 0] = 0.08 * vig
    fg[:, :, 1] = 0.78 * vig
    fg[:, :, 2] = 0.12 * vig
    # 4 corner tracking X markers
    for mx, my in ((130, 420), (830, 420), (130, 110), (830, 110)):
        draw_x_marker(fg, mx, my, arm=14, thick=3)

    # Hero silhouette: shoulders/coat + neck + round helmet + glowing cyan visor
    cx = 0.50 * w
    # Torso / futuristic jacket
    t_norm_x = (xx - cx) / 145.0
    t_norm_y = (yy - 105.0) / 170.0
    torso_mask = (np.abs(t_norm_x) < (1.0 - 0.22 * np.clip(t_norm_y, 0.0, 1.0))) & (yy >= 0) & (yy < 268)
    # Rounded shoulder slope
    shoulder_cap = ((xx - cx) / 150.0) ** 2 + ((yy - 195.0) / 90.0) ** 2 <= 1.0
    jacket = torso_mask | (shoulder_cap & (yy >= 195.0))
    # Neck
    neck = (np.abs(xx - cx) < 30.0) & (yy >= 260) & (yy < 312)
    # Helmet
    hx, hy = cx, 358.0
    helmet_r = np.sqrt(((xx - hx) / 68.0) ** 2 + ((yy - hy) / 76.0) ** 2)
    helmet = helmet_r <= 1.0
    # Visor band
    visor = (np.sqrt(((xx - (hx + 8.0)) / 52.0) ** 2 + ((yy - (hy + 4.0)) / 24.0) ** 2) <= 1.0) & helmet

    subject = jacket | neck | helmet
    # Base shading (key from right-warm, cool fill from left)
    nx = np.clip((xx - cx) / 110.0, -1.0, 1.0)
    ny = np.clip((yy - 250.0) / 180.0, -1.0, 1.0)
    shade = np.clip(0.32 + 0.45 * nx + 0.20 * ny, 0.14, 1.0)

    # Dark graphite tactical coat with subtle edge spill from green screen
    edge_band = subject & (
        ((np.abs(xx - cx) > 102) & jacket)
        | ((helmet_r > 0.78) & helmet)
    )
    spill = np.where(edge_band, 0.36, 0.08).astype(np.float32)

    sub_r = np.zeros((h, w), dtype=np.float32)
    sub_g = np.zeros((h, w), dtype=np.float32)
    sub_b = np.zeros((h, w), dtype=np.float32)

    sub_r[jacket] = 0.16 * shade[jacket] + 0.06
    sub_g[jacket] = 0.17 * shade[jacket] + 0.06
    sub_b[jacket] = 0.21 * shade[jacket] + 0.07

    sub_r[neck] = 0.11 * shade[neck]
    sub_g[neck] = 0.11 * shade[neck]
    sub_b[neck] = 0.13 * shade[neck]

    h_shade = np.clip(0.45 + 0.55 * ((xx - hx) / 68.0) + 0.25 * ((yy - hy) / 76.0), 0.15, 1.0)
    sub_r[helmet] = 0.58 * h_shade[helmet]
    sub_g[helmet] = 0.59 * h_shade[helmet]
    sub_b[helmet] = 0.62 * h_shade[helmet]

    # Glowing reflective visor with horizon glint
    v_grad = np.clip((yy - (hy - 18.0)) / 42.0, 0.0, 1.0)
    sub_r[visor] = 0.06 + 0.38 * v_grad[visor]
    sub_g[visor] = 0.28 + 0.48 * v_grad[visor]
    sub_b[visor] = 0.48 + 0.46 * v_grad[visor]

    # Add realistic green studio spill onto subject silhouette edges
    sub_r[subject] = sub_r[subject] * (1.0 - spill[subject] * 0.4) + 0.05 * spill[subject]
    sub_g[subject] = np.clip(sub_g[subject] + 0.62 * spill[subject], 0.0, 1.0)
    sub_b[subject] = sub_b[subject] * (1.0 - spill[subject] * 0.35) + 0.08 * spill[subject]

    fg[subject, 0] = sub_r[subject]
    fg[subject, 1] = sub_g[subject]
    fg[subject, 2] = sub_b[subject]

    # Soften subject edge slightly by 1px for realistic anti-aliased keying test
    fg_path = save_rgba_png("DemoFG", fg, os.path.join(out_dir, "01_input_greenscreen.png"))
    return fg_path, bg_path


def find_rgba_sockets(mix_node):
    rgba_in = [s for s in mix_node.inputs if s.type == "RGBA"]
    rgba_out = [s for s in mix_node.outputs if s.type == "RGBA"]
    fac_in = next(s for s in mix_node.inputs if s.type == "VALUE")
    return fac_in, rgba_in[0], rgba_in[1], rgba_out[0]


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


def build_keying_graph(scene, fg_path, bg_path, opts):
    fg_img = bpy.data.images.load(fg_path, check_existing=True)
    bg_img = bpy.data.images.load(bg_path, check_existing=True)
    w, h = fg_img.size[0], fg_img.size[1]
    if bg_img.size[0] != w or bg_img.size[1] != h:
        bg_img.scale(w, h)

    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.engine = "BLENDER_EEVEE"
    try:
        scene.eevee.taa_render_samples = 1
    except Exception:
        pass
    scene.render.use_compositing = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.0

    # Dummy camera required by bpy.ops.render.render
    cam_data = bpy.data.cameras.new("CompCam")
    cam = bpy.data.objects.new("CompCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    ng = bpy.data.node_groups.new("VFXGreenScreenComp", "CompositorNodeTree")
    scene.compositing_node_group = ng
    ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    fg_node = ng.nodes.new("CompositorNodeImage")
    fg_node.image = fg_img
    fg_node.location = (-800, 180)

    bg_node = ng.nodes.new("CompositorNodeImage")
    bg_node.image = bg_img
    bg_node.location = (-800, -200)

    key = ng.nodes.new("CompositorNodeKeying")
    key.location = (-480, 180)
    key.inputs["Key Color"].default_value = (*opts["key_color"], 1.0)
    key.inputs["Black Level"].default_value = opts["black"]
    key.inputs["White Level"].default_value = opts["white"]
    key.inputs["Dilate Size"].default_value = -1
    key.inputs["Feather Size"].default_value = 2
    key.inputs["Strength"].default_value = opts["despill"]

    spill = ng.nodes.new("CompositorNodeColorSpill")
    spill.location = (-200, 220)
    spill.inputs["Factor"].default_value = opts["despill"]
    spill.inputs["Spill Channel"].default_value = "G"
    spill.inputs["Limit Method"].default_value = "Average"
    spill.inputs["Limit Strength"].default_value = 1.0

    # Light-Wrap subgraph: wrap blurred background glow onto subject silhouette edge
    bg_blur = ng.nodes.new("CompositorNodeBlur")
    bg_blur.location = (-480, -200)
    bg_blur.inputs["Type"].default_value = "Gaussian"
    bg_blur.inputs["Size"].default_value = (28.0, 28.0)

    matte_blur = ng.nodes.new("CompositorNodeBlur")
    matte_blur.location = (-200, -40)
    matte_blur.inputs["Type"].default_value = "Gaussian"
    matte_blur.inputs["Size"].default_value = (18.0, 18.0)

    inv_blur = ng.nodes.new("ShaderNodeMath")
    inv_blur.operation = "SUBTRACT"
    inv_blur.inputs[0].default_value = 1.0
    inv_blur.location = (20, -40)

    edge_mul = ng.nodes.new("ShaderNodeMath")
    edge_mul.operation = "MULTIPLY"
    edge_mul.use_clamp = True
    edge_mul.location = (200, -40)

    lw_gain = ng.nodes.new("ShaderNodeMath")
    lw_gain.operation = "MULTIPLY"
    lw_gain.use_clamp = True
    lw_gain.inputs[1].default_value = opts["lightwrap"]
    lw_gain.location = (370, -40)

    wrap_mix = ng.nodes.new("ShaderNodeMix")
    wrap_mix.data_type = "RGBA"
    wrap_mix.blend_type = "ADD"
    wrap_mix.location = (560, 140)
    fac_in, a_in, b_in, res_out = find_rgba_sockets(wrap_mix)

    set_alpha = ng.nodes.new("CompositorNodeSetAlpha")
    set_alpha.location = (760, 140)
    set_alpha.inputs["Type"].default_value = "Replace Alpha"

    over = ng.nodes.new("CompositorNodeAlphaOver")
    over.location = (960, 20)
    over.inputs["Factor"].default_value = 1.0
    over.inputs["Type"].default_value = "Over"

    glare = ng.nodes.new("CompositorNodeGlare")
    glare.location = (1160, 20)
    glare.inputs["Type"].default_value = "Bloom"
    glare.inputs["Threshold"].default_value = 1.15
    glare.inputs["Strength"].default_value = opts["bloom"]
    glare.inputs["Size"].default_value = 0.50

    gout = ng.nodes.new("NodeGroupOutput")
    gout.location = (1380, 20)

    # Links
    ng.links.new(fg_node.outputs["Image"], key.inputs["Image"])
    ng.links.new(key.outputs["Image"], spill.inputs["Image"])
    ng.links.new(bg_node.outputs["Image"], bg_blur.inputs["Image"])
    ng.links.new(key.outputs["Matte"], matte_blur.inputs["Image"])
    ng.links.new(matte_blur.outputs["Image"], inv_blur.inputs[1])
    ng.links.new(key.outputs["Matte"], edge_mul.inputs[0])
    ng.links.new(inv_blur.outputs["Value"], edge_mul.inputs[1])
    ng.links.new(edge_mul.outputs["Value"], lw_gain.inputs[0])

    ng.links.new(lw_gain.outputs["Value"], fac_in)
    ng.links.new(spill.outputs["Image"], a_in)
    ng.links.new(bg_blur.outputs["Image"], b_in)
    ng.links.new(res_out, set_alpha.inputs["Image"])
    ng.links.new(key.outputs["Matte"], set_alpha.inputs["Alpha"])

    ng.links.new(bg_node.outputs["Image"], over.inputs["Background"])
    ng.links.new(set_alpha.outputs["Image"], over.inputs["Foreground"])
    ng.links.new(over.outputs["Image"], glare.inputs["Image"])
    ng.links.new(glare.outputs["Image"], gout.inputs[0])

    # Intermediate diagnostic outputs via Blender 5.2 file_output_items API
    of = ng.nodes.new("CompositorNodeOutputFile")
    of.location = (220, 420)
    of.directory = opts["out"]
    of.file_name = ""
    of.format.media_type = "IMAGE"
    of.format.file_format = "PNG"
    of.format.color_mode = "RGBA"
    of.file_output_items.new("RGBA", "02_matte")
    of.file_output_items.new("RGBA", "03_keyed_despill")
    ng.links.new(key.outputs["Matte"], of.inputs["02_matte"])
    ng.links.new(spill.outputs["Image"], of.inputs["03_keyed_despill"])


def main():
    opts = parse_args()
    os.makedirs(opts["out"], exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    if opts["demo"]:
        fg_path, bg_path = generate_demo_plates(opts["out"])
    else:
        fg_path, bg_path = opts["fg"], opts["bg"]

    build_keying_graph(scene, fg_path, bg_path, opts)
    final_path = os.path.join(opts["out"], "04_final_composite.png")
    scene.render.filepath = final_path
    scene.frame_set(1)
    bpy.ops.render.render(write_still=True)

    outputs = normalize_output_names(opts["out"], ("02_matte", "03_keyed_despill"))
    report = {
        "mode": "demo" if opts["demo"] else "custom",
        "key_color": list(opts["key_color"]),
        "despill": opts["despill"],
        "lightwrap": opts["lightwrap"],
        "files": {
            "fg": fg_path,
            "bg": bg_path,
            **outputs,
            "final": final_path,
        },
    }
    print("VFX_COMPOSITOR_REPORT=" + json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
