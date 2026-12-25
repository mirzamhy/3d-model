"""Honda Vario 160 ABS (2024 Grande Matte White / Burnt Titanium) — Modular Multi-Agent Hero Build Script.

Usage:
  blender --factory-startup -b --python-exit-code 1 --python build_vario160.py -- \
    [--views a,b|none] [--samples 64] [--res 1280x720] [--out-prefix tag] [--no-export] [--clay]
"""
import json
import math
import sys
import time
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from parts import common
from parts.common import B, R_F, R_R, new_obj, s_steer_axis
from parts.frame_and_engine import build_frame_and_engine
from parts.front_body import build_front_fairing
from parts.headlamps import build_headlamp_assembly
from parts.rear_and_mid import build_mid_and_belly, build_rear_body_and_tail
from parts.cockpit_and_chassis import (
    build_cockpit_legshield,
    build_powertrain_and_stands,
    build_steer_assembly,
)

TEX = HERE / "textures"
OUT = HERE / "renders"
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
CLAY = "--clay" in ARGV
TWO_TONE = "--two-tone" in ARGV
NAKED = "--naked" in ARGV
MATCH_CAMS = "--match-cams" in ARGV
ORTHO = "--ortho" in ARGV


def _arg_val(flag, default=None):
    if flag in ARGV and ARGV.index(flag) + 1 < len(ARGV):
        return ARGV[ARGV.index(flag) + 1]
    return default


# ================================================================ BVHTree DECALS
def build_decals():
    if CLAY:
        return
    meta = json.loads((TEX / "decals.json").read_text("utf-8"))
    bpy.context.view_layer.update()

    def build_bvh(obj_names):
        verts, faces, idx = [], [], 0
        for nm in obj_names:
            ob = bpy.data.objects.get(nm)
            if ob is None:
                continue
            mw = ob.matrix_world
            me = ob.data
            me.calc_loop_triangles()
            for v in me.vertices:
                verts.append(mw @ v.co)
            for tri in me.loop_triangles:
                faces.append((idx + tri.vertices[0], idx + tri.vertices[1], idx + tri.vertices[2]))
            idx += len(me.vertices)
        return BVHTree.FromPolygons(verts, faces)

    bm_d = bmesh.new()
    uv_layer = bm_d.loops.layers.uv.verify()

    def put(name, center_b, u_dir, v_dir, width, targets, *, res=18, h_override=None, lift=0.0028):
        u0, v0, u1, v1, asp = meta[name]
        height = h_override if h_override is not None else width / asp
        bvh = build_bvh(targets)
        u_d = Vector(u_dir).normalized()
        v_d = Vector(v_dir).normalized()
        n_d = u_d.cross(v_d).normalized()
        c = Vector(center_b)
        nu, nv = res, max(4, int(round(res * height / max(width, 1e-4))))
        grid = [[None] * (nv + 1) for _ in range(nu + 1)]
        hits = 0
        for i in range(nu + 1):
            a = i / nu - 0.5
            for j in range(nv + 1):
                b = j / nv - 0.5
                origin = c + u_d * (a * width) + v_d * (b * height) + n_d * 0.14
                loc, nrm, _, _ = bvh.ray_cast(origin, -n_d, 0.30)
                if loc is not None:
                    hits += 1
                    grid[i][j] = (loc + nrm * lift, u0 + (u1 - u0) * (i / nu), v0 + (v1 - v0) * (j / nv))
        made = 0
        for i in range(nu):
            for j in range(nv):
                q = [grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]]
                if any(x is None for x in q):
                    continue
                if max((q[k][0] - q[(k + 1) % 4][0]).length for k in range(4)) > 0.04:
                    continue
                vs = [bm_d.verts.new(x[0]) for x in q]
                f = bm_d.faces.new(vs)
                for loop, x in zip(f.loops, q):
                    loop[uv_layer].uv = (x[1], x[2])
                made += 1
        print(f"[DECAL] {name:22s} hits={hits:3d} quads={made:3d}")

    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

    put("plate_front", B(0.0, 0.004, 0.848), -X, Vector((0, -0.743, 0.669)), 0.224, ("Plate_Bracket_F",), res=16, lift=0.0028)
    put("plate_rear", B(0.0, 1.508, 0.578), X, Vector((0, 0.41, 0.91)), 0.236, ("Rear_Fender",), res=16, lift=0.0080)
    put("honda_word_white", B(0.0, s_steer_axis(0.975) - 0.088, 1.035), -X, Vector((0, -0.58, 0.81)), 0.086, ("Handlebar_Visor_Piano",), res=14, lift=0.0030)

    for sx in (1.0, -1.0):
        put("vario160_emblem_gold", B(sx * 0.172, 1.155, 0.725),
            Vector((0, 1.0, -0.46)) if sx > 0 else Vector((0, -1.0, 0.46)),
            Vector((0, 0.46, 1.0)), 0.195, ("Rear_Body_Spear",), res=24, lift=0.0038)
        put("honda_word_dark", B(sx * 0.198, 0.225, 0.728),
            Vector((0, 1.0, -0.22)) if sx > 0 else Vector((0, -1.0, 0.22)),
            Vector((0, 0.22, 1.0)), 0.084, ("Front_Side_Wing",), res=16, lift=0.0038)
        put("abs_badge", B(sx * 0.088, 0.008, 0.445), Y if sx > 0 else -Y, Z, 0.044, ("Front_Mudguard",), res=10, lift=0.0036)
    put("esp_plus_badge", B(-0.205, 1.09, R_R + 0.168), -Y, Z, 0.096, ("Airbox_eSP",), res=12, lift=0.0035)
    put("nissin_white", B(-0.085, 0.088, R_F + 0.042), -Y, Z, 0.042, ("Front_Caliper_Nissin",), res=8, lift=0.0028)

    new_obj("Decals", bm_d, "Decals", sharp_angle=80.0, weighted=False)


# ================================================================ CYCLES HIP STUDIO & SHOTS
SHOTS = {
    "hero":            ((-1.95, 2.25, 0.96), (0.0, 0.05, 0.56), 54),
    "front":           ((0.0, 3.25, 0.62), (0.0, 0.10, 0.56), 54),
    "side":            ((3.55, -0.05, 0.58), (0.0, -0.06, 0.56), 54),
    "rear34":          ((1.85, -2.25, 0.96), (0.0, -0.05, 0.56), 54),
    "top":             ((0.01, 0.0, 4.10), (0.0, 0.0, 0.40), 58),
    "headlamp":        ((-0.92, 1.65, 0.86), (0.0, 0.62, 0.66), 58),
    "cockpit":         ((-0.78, -0.78, 1.38), (0.0, 0.25, 0.82), 48),
    "wheel":           ((-1.42, 1.15, 0.36), (-0.06, 0.64, 0.26), 64),
    "front34_close":   ((-1.15, 1.85, 0.88), (0.0, 0.45, 0.68), 55),
    "rear_tail_close": ((1.05, -1.75, 0.88), (0.0, -0.58, 0.66), 55),
    "handlebar_close": ((-0.55, 1.25, 1.15), (0.0, 0.25, 1.00), 58),
    "muffler_close":   ((1.45, -1.25, 0.42), (0.12, -0.58, 0.36), 58),
    "ortho_side":      ((3.80, -0.05, 0.58), (0.0, -0.05, 0.58), ("ORTHO", 2.35)),
    "ortho_front":     ((0.0,   3.50, 0.58), (0.0,  0.00, 0.58), ("ORTHO", 1.55)),
    "ortho_rear":      ((0.0,  -3.50, 0.58), (0.0,  0.00, 0.58), ("ORTHO", 1.55)),
    "ortho_top":       ((0.0,  -0.05, 4.00), (0.0, -0.05, 0.50), ("ORTHO", 2.40)),
}
MAIN_VIEWS = ["hero", "front", "side", "rear34", "top", "headlamp", "cockpit", "wheel"]


def _cam_to_blender_pose_local(cam):
    """Pure-numpy conversion from solved working-space (x,s,z) camera basis to Blender (x, HALF_WB-s, z)."""
    import numpy as np
    yaw, pitch, roll = cam["yaw"], cam["pitch"], cam["roll"]
    f = np.array([-math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), -math.sin(pitch)])
    up = np.array([0.0, 0.0, 1.0])
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    d = np.cross(f, r)
    if d[2] > 0:
        d = -d
        r = -r
    r = -r
    r2 = r * math.cos(roll) + d * math.sin(roll)
    d2 = -r * math.sin(roll) + d * math.cos(roll)

    def w2b_vec(v):
        return np.array([v[0], -v[1], v[2]], float)

    def w2b_pt(p):
        return np.array([p[0], common.HALF_WB - p[1], p[2]], float)

    r_b = w2b_vec(r2); r_b /= np.linalg.norm(r_b)
    u_b = -w2b_vec(d2); u_b /= np.linalg.norm(u_b)
    z_b = np.cross(r_b, u_b); z_b /= np.linalg.norm(z_b)
    u_b = np.cross(z_b, r_b)
    return w2b_pt(cam["cam_pos"]), np.column_stack([r_b, u_b, z_b])


def render_studio(names, spp, res_wh=(1280, 720), out_prefix=None, match_cams=False):
    sc = bpy.context.scene
    col = bpy.data.collections.new("Studio")
    sc.collection.children.link(col)
    w = bpy.data.worlds.new("StudioWorld")
    sc.world = w
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.022, 0.026, 0.034, 1.0)
    bg.inputs[1].default_value = 1.0

    me = bpy.data.meshes.new("StudioFloor")
    me.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)])
    fm = bpy.data.materials.new("FloorMat")
    b = next(n for n in fm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (0.088, 0.094, 0.106, 1.0)
    b.inputs["Roughness"].default_value = 0.28
    me.materials.append(fm)
    floor_ob = bpy.data.objects.new("StudioFloor", me)
    col.objects.link(floor_ob)

    def area(loc, tgt, p, sx, sy, c=(1, 1, 1)):
        ld = bpy.data.lights.new("Softbox", "AREA")
        ld.shape = "RECTANGLE"
        ld.size, ld.size_y, ld.energy, ld.color = sx, sy, p, c
        lo = bpy.data.objects.new("Softbox", ld)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        col.objects.link(lo)

    area((0.0, 0.0, 3.6), (0.0, 0.0, 0.35), 110, 1.2, 4.4, (1.0, 1.0, 1.0))
    area((-3.2, 0.3, 1.6), (0.0, 0.0, 0.55), 140, 4.2, 1.1, (0.95, 0.98, 1.0))
    area((3.2, 0.3, 1.6), (0.0, 0.0, 0.55), 130, 4.2, 1.1, (1.0, 0.98, 0.95))
    area((-1.8, 3.8, 1.8), (0.0, 0.5, 0.55), 115, 2.8, 1.2, (1.0, 1.0, 1.0))
    area((1.2, -3.6, 1.9), (0.0, -0.4, 0.55), 125, 3.2, 1.1, (0.94, 0.98, 1.0))
    area((-0.6, 2.4, 0.65), (0.0, 0.6, 0.30), 42, 2.2, 0.6, (1.0, 1.0, 1.0))

    sc.render.engine = "CYCLES"
    sc.cycles.samples = spp
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    try:
        pf = bpy.context.preferences.addons["cycles"].preferences
        pf.compute_device_type = "HIP"
        pf.get_devices()
        hip_found = False
        for dev in pf.devices:
            dev.use = (dev.type == "HIP")
            if dev.type == "HIP":
                hip_found = True
        sc.cycles.device = "GPU" if hip_found else "CPU"
    except Exception as exc:
        print("[VARIO] HIP fallback CPU:", exc)
        sc.cycles.device = "CPU"
    print(f"[VARIO] Cycles device={sc.cycles.device} samples={spp} res={res_wh[0]}x{res_wh[1]}")

    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    sc.view_settings.exposure = 0.08

    cd = bpy.data.cameras.new("Cam")
    co = bpy.data.objects.new("Cam", cd)
    col.objects.link(co)
    sc.camera = co

    target_dir = (OUT / "parts") if out_prefix else OUT
    target_dir.mkdir(parents=True, exist_ok=True)
    rendered = []
    for n in names:
        loc, tgt, lens = SHOTS[n]
        if isinstance(lens, tuple) and lens[0] == "ORTHO":
            cd.type = "ORTHO"
            cd.ortho_scale = lens[1]
        else:
            cd.type = "PERSP"
            cd.lens = lens
        co.location = loc
        co.rotation_euler = (0.0, 0.0, math.pi * 0.5) if n in ("top", "ortho_top") else (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.render.resolution_x, sc.render.resolution_y = res_wh
        stem = f"{out_prefix}_{n}" if out_prefix else (("clay_" if CLAY else "") + n)
        fp = target_dir / f"{stem}.png"
        sc.render.filepath = str(fp)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"[VARIO] rendered {n} -> {fp.name} in {time.time() - t0:.1f}s")
        rendered.append((n.upper(), fp))

    if match_cams:
        from mathutils import Euler, Matrix
        cams = common.load_landmarks().get("cameras", {})
        steer_ob = common.STATE["STEER_EMPTY"]
        base_steer = steer_ob.matrix_basis.copy()
        floor_ob.hide_render = True
        sc.render.film_transparent = True
        cd.type = "PERSP"
        cd.sensor_fit = "HORIZONTAL"
        cd.sensor_width = 36.0
        for fn in ("vario_abs_02.jpg", "click160_abs_2022.jpg", "click160_std_2022.jpg", "vario_cbs_2025.jpg"):
            if fn not in cams:
                continue
            cam = cams[fn]
            pos_b, R3 = _cam_to_blender_pose_local(cam)
            M_cam = Matrix((
                (float(R3[0, 0]), float(R3[0, 1]), float(R3[0, 2]), float(pos_b[0])),
                (float(R3[1, 0]), float(R3[1, 1]), float(R3[1, 2]), float(pos_b[1])),
                (float(R3[2, 0]), float(R3[2, 1]), float(R3[2, 2]), float(pos_b[2])),
                (0.0, 0.0, 0.0, 1.0),
            ))
            co.matrix_world = M_cam
            cd.lens = cam["f"] * 36.0 / cam["w"]
            # CRITICAL handedness fix: working (x,s,z) flips Y vs Blender (x,HALF_WB-s,z) -> negate steer_deg!
            steer_ob.matrix_basis = base_steer @ Euler((0.0, 0.0, -math.radians(cam["steer_deg"])), "XYZ").to_matrix().to_4x4()
            sc.render.resolution_x = min(960, cam["w"])
            sc.render.resolution_y = int(round(sc.render.resolution_x * cam["h"] / cam["w"]))
            fp = OUT / f"match_{Path(fn).stem}.png"
            sc.render.filepath = str(fp)
            t0 = time.time()
            bpy.ops.render.render(write_still=True)
            print(f"[MATCH] {fn} steer={-cam['steer_deg']:+.1f}° (negated) -> {fp.name} in {time.time() - t0:.1f}s")
        steer_ob.matrix_basis = base_steer
        floor_ob.hide_render = False
        sc.render.film_transparent = False

    if not out_prefix:
        try:
            from PIL import Image, ImageDraw
            cols, rows = 2, (len(rendered) + 1) // 2
            cw, ch = 800, 450
            sheet = Image.new("RGB", (cols * cw, rows * ch), (18, 22, 28))
            dr = ImageDraw.Draw(sheet)
            for idx, (lbl, p) in enumerate(rendered):
                r, c = divmod(idx, cols)
                im = Image.open(p).convert("RGB").resize((cw, ch), Image.LANCZOS)
                sheet.paste(im, (c * cw, r * ch))
                dr.rectangle((c * cw + 8, r * ch + 8, c * cw + 148, r * ch + 34), fill=(12, 16, 22))
                dr.text((c * cw + 16, r * ch + 15), lbl, fill=(240, 245, 250))
            sp = OUT / ("_clay_sheet.jpg" if CLAY else "_sheet.jpg")
            sheet.save(sp, quality=92)
            print(f"[VARIO] stitched {sp}")
        except Exception as exc:
            print("[VARIO] sheet skip:", exc)


def report():
    bpy.context.view_layer.update()
    lo, hi = Vector((9, 9, 9)), Vector((-9, -9, -9))
    tris = 0
    root_col = common.STATE["ROOT_COL"]
    for ob in root_col.objects:
        if ob.type != "MESH":
            continue
        ob.data.calc_loop_triangles()
        tris += len(ob.data.loop_triangles)
        mw = ob.matrix_world
        for v in ob.data.vertices:
            p = mw @ v.co
            for i in range(3):
                lo[i] = min(lo[i], p[i])
                hi[i] = max(hi[i], p[i])
    print(f"[VARIO] L={hi.y - lo.y:.3f}m W={hi.x - lo.x:.3f}m H={hi.z - lo.z:.3f}m min_z={lo.z:.5f}m tris={tris:,} objects={len(root_col.objects)}")
    for nm in ("Wheel_F", "Wheel_R"):
        ob = bpy.data.objects.get(nm)
        if ob:
            p = ob.matrix_world.translation
            print(f"[VARIO]   {nm}: world=({p.x:.4f}, {p.y:.4f}, {p.z:.4f})")


def main():
    t0 = time.time()
    common.reset(clay=CLAY, two_tone=TWO_TONE)
    common.init_materials()
    build_frame_and_engine()
    build_front_fairing()
    build_headlamp_assembly()
    build_cockpit_legshield()
    build_mid_and_belly()
    build_rear_body_and_tail()
    build_steer_assembly()
    build_powertrain_and_stands()
    if not NAKED and not TWO_TONE:
        build_decals()
    elif NAKED:
        hide_names = {
            "Front_Upper_Wing", "Front_Side_Wing", "Front_Center_Shield", "Front_V_Mask",
            "Front_Knee_Guard", "Front_Lower_UnderCowl", "Front_Inner_Fender", "Front_Fairing_Liner",
            "Lower_Deck_Side_Cowl", "Underseat_Apron", "Mid_Chassis_Liner",
            "Rear_Body_Spear", "Rear_Tail_Accent", "Saddle_Seat", "Saddle_Seam_Bead",
            "Inner_Legshield", "Cockpit_Recesses", "SmartKey_Console", "SmartKey_GlowRing",
            "Cockpit_ChromeHook", "Glove_Pockets", "Floorboard_Deck",
            "Rear_Under_Tail", "Plate_Bracket_F",
        }
        for nm in hide_names:
            ob = bpy.data.objects.get(nm)
            if ob is not None:
                ob.hide_render = True
                ob.hide_viewport = True
    report()
    print(f"[VARIO] built in {time.time() - t0:.1f}s")

    if "--no-export" not in ARGV:
        bpy.ops.object.select_all(action="DESELECT")
        for ob in common.STATE["ROOT_COL"].objects:
            ob.select_set(True)
        glb = HERE / ("honda_vario_160_clay.glb" if CLAY else "honda_vario_160.glb")
        bpy.ops.export_scene.gltf(
            filepath=str(glb),
            export_format="GLB",
            use_selection=True,
            export_yup=True,
            export_apply=False,
        )
        print(f"[VARIO] exported {glb} ({glb.stat().st_size / 1e6:.2f} MB)")

    views_arg = _arg_val("--views")
    names = views_arg.split(",") if views_arg else list(MAIN_VIEWS)
    if ORTHO and views_arg is None:
        names = ["ortho_side", "ortho_front", "ortho_rear", "ortho_top"]
    spp = int(_arg_val("--samples", "48"))
    res_arg = _arg_val("--res", "1280x720")
    rw, rh = (int(x) for x in res_arg.lower().split("x"))
    out_prefix = _arg_val("--out-prefix")
    if names != ["none"] or MATCH_CAMS:
        render_studio([] if names == ["none"] else names, spp, res_wh=(rw, rh), out_prefix=out_prefix, match_cams=MATCH_CAMS)
    print(f"[VARIO] ALL DONE in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
