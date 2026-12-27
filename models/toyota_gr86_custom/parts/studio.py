"""Softbox cyclorama studio renderer, Zebra pass, close-up QA cameras, geometry audit, and GLB export."""
import math
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

from . import common

AKAR = Path(__file__).resolve().parent.parent
OUT = AKAR / "renders"
KOL = None

# Camera presets: (location, target, lens_mm)
P_ = {
    "hero_kiri":                ((-5.35,  4.85, 1.24), (0.00,  0.04, 0.56), 52),
    "hero_kanan":               (( 5.35,  4.85, 1.24), (0.00,  0.04, 0.56), 52),
    "belakang34":               ((-5.20, -5.20, 1.32), (0.00, -0.14, 0.60), 50),
    "depan":                    (( 0.00,  6.80, 0.88), (0.00,  0.45, 0.54), 68),
    "belakang":                 (( 0.00, -7.00, 0.94), (0.00, -0.45, 0.58), 66),
    "samping_kiri":             ((-8.35, -0.05, 0.84), (0.00, -0.05, 0.58), 64),
    "atas":                     (( 0.001,-0.08, 8.20), (0.00, -0.08, 0.50), 56),
    # Playbook C 6 independent sub-assembly close-ups
    "headlamp_closeup":         ((-1.95,  2.95, 0.78), (-0.54, 1.68, 0.56), 64),
    "wheel_brake_closeup":      ((-2.45,  1.45, 0.42), (-0.82, 1.28, 0.34), 80),
    "louver_intake_closeup":    ((-2.45,  1.25, 0.96), (-0.72, 0.98, 0.54), 58),
    "rear_mesh_exhaust_closeup":((-1.55, -3.75, 0.52), (-0.18, -2.02, 0.34), 64),
    "wing_closeup":             ((-2.75, -3.40, 1.54), (-0.18, -1.88, 1.04), 52),
    "cabin_closeup":            ((-1.65, -0.42, 1.30), ( 0.14,  0.30, 0.72), 40),
}


def _siap(sampel):
    global KOL
    sc = bpy.context.scene
    if KOL is None:
        KOL = bpy.data.collections.new("Studio")
        sc.collection.children.link(KOL)

        # Studio neutral dark-mid world ambient
        w = bpy.data.worlds.new("StudioWorld")
        sc.world = w
        bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
        bg.inputs[0].default_value = (0.18, 0.19, 0.22, 1.0)
        bg.inputs[1].default_value = 0.48

        # Smooth cyclorama floor + curved backdrop
        me = bpy.data.meshes.new("Cyclorama")
        pr = [(10.5, 0.0)] + [
            (10.5 + 2.4 * math.sin(a * math.pi / 20), 2.4 - 2.4 * math.cos(a * math.pi / 20))
            for a in range(1, 11)
        ] + [(12.9, 12.0)]
        n_ = 96
        vv = [(math.cos(k * math.tau / n_) * r, math.sin(k * math.tau / n_) * r, z) for r, z in pr for k in range(n_)]
        ff = [tuple(range(n_))] + [
            (i * n_ + k, (i + 1) * n_ + k, (i + 1) * n_ + (k + 1) % n_, i * n_ + (k + 1) % n_)
            for i in range(len(pr) - 1) for k in range(n_)
        ]
        me.from_pydata(vv, [], ff)
        me.polygons.foreach_set("use_smooth", [True] * len(ff))
        fm = bpy.data.materials.new("Cyclorama_Mat")
        b = next(n for n in fm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value = (0.15, 0.16, 0.18, 1.0)
        b.inputs["Roughness"].default_value = 0.42
        me.materials.append(fm)
        lo = bpy.data.objects.new("Cyclorama", me)
        KOL.objects.link(lo)

        # Automotive softbox lighting rig (continuous ribbon highlights across hood, fenders & roofline!)
        def area(name, loc, tgt, energy, sx, sy, col=(1.0, 1.0, 1.0)):
            l = bpy.data.lights.new(name, "AREA")
            l.shape = "RECTANGLE"
            l.size, l.size_y, l.energy = sx, sy, energy
            l.color = col
            o = bpy.data.objects.new(name, l)
            o.location = loc
            o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
            KOL.objects.link(o)
            return o

        area("Softbox_Overhead", (0.0, 0.0, 4.4), (0.0, 0.0, 0.5), 520, 2.2, 6.8, (0.98, 0.99, 1.0))
        area("Softbox_Left",    (-5.4, 0.4, 2.2), (0.0, 0.0, 0.55), 380, 6.8, 1.6, (0.96, 0.98, 1.0))
        area("Softbox_Right",   ( 5.4, 0.4, 2.2), (0.0, 0.0, 0.55), 340, 6.8, 1.6, (1.0, 0.97, 0.94))
        area("Softbox_Front",   ( 0.8, 6.2, 2.0), (0.0, 1.2, 0.48), 260, 4.5, 1.4, (1.0, 0.99, 0.97))
        area("Softbox_Rear",    (-0.8,-6.2, 2.2), (0.0,-1.2, 0.52), 280, 4.5, 1.5, (0.94, 0.97, 1.0))

        cd = bpy.data.cameras.new("Kam")
        co = bpy.data.objects.new("Kam", cd)
        KOL.objects.link(co)
        sc.camera = co

    sc.render.engine = "CYCLES"
    sc.cycles.samples = sampel
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.render.use_persistent_data = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03

    # Enable ONLY AMD HIP GPU per AGENTS.md §2
    pf = bpy.context.preferences.addons["cycles"].preferences
    pf.compute_device_type = "HIP"
    pf.get_devices()
    ada = False
    for d in pf.devices:
        d.use = d.type == "HIP"
        ada |= d.type == "HIP"
    sc.cycles.device = "GPU" if ada else "CPU"

    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    sc.view_settings.exposure = 0.15
    return sc, sc.camera


def zebra():
    """Replace painted body materials with reflection zebra stripes to audit Class-A surface continuity."""
    for m in bpy.data.materials:
        if m.name.startswith("Cat"):
            t = m.node_tree
            o = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
            c = t.nodes.new("ShaderNodeTexCoord")
            s = t.nodes.new("ShaderNodeSeparateXYZ")
            k = t.nodes.new("ShaderNodeMath")
            k.operation = "MULTIPLY"
            k.inputs[1].default_value = 28.0
            q = t.nodes.new("ShaderNodeMath")
            q.operation = "SINE"
            g = t.nodes.new("ShaderNodeMath")
            g.operation = "GREATER_THAN"
            g.inputs[1].default_value = 0.0
            e = t.nodes.new("ShaderNodeEmission")
            t.links.new(c.outputs["Reflection"], s.inputs[0])
            t.links.new(s.outputs["Z"], k.inputs[0])
            t.links.new(k.outputs[0], q.inputs[0])
            t.links.new(q.outputs[0], g.inputs[0])
            t.links.new(g.outputs[0], e.inputs[0])
            t.links.new(e.outputs[0], o.inputs[0])


def pandang(ns, sampel=36, res="1280x800", awalan=""):
    sc, co = _siap(sampel)
    rw, rh = map(int, res.split("x"))
    sc.render.resolution_x, sc.render.resolution_y = rw, rh
    OUT.mkdir(exist_ok=True)
    co.data.sensor_fit = "AUTO"
    for n in ns:
        if n not in P_:
            print(f"WARN: unknown camera preset '{n}', skipping")
            continue
        loc, tgt, lens = P_[n]
        co.data.lens = lens
        co.data.clip_start = 0.02
        co.location = loc
        co.rotation_euler = (0, 0, math.pi / 2) if n == "atas" else (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = str(OUT / f"{awalan}{n}.png")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"render {n}: {time.time() - t:.1f}s -> {sc.render.filepath}")


def laporan():
    bpy.context.view_layer.update()
    lo = [99.0] * 3
    hi = [-99.0] * 3
    tr = 0
    n_mesh = 0
    for o in common.STATE["ROOT_COL"].objects:
        if o.type != "MESH" or not len(o.data.vertices):
            continue
        n_mesh += 1
        o.data.calc_loop_triangles()
        tr += len(o.data.loop_triangles)
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            for i in range(3):
                lo[i] = min(lo[i], p[i])
                hi[i] = max(hi[i], p[i])
    print(
        f"UKURAN P={hi[1]-lo[1]:.3f}m L={hi[0]-lo[0]:.3f}m T={hi[2]-lo[2]:.3f}m "
        f"zmin={lo[2]:.4f}m segitiga={tr:,} mesh={n_mesh} objek={len(common.STATE['ROOT_COL'].objects)}"
    )


def ekspor(fp):
    bpy.ops.object.select_all(action="DESELECT")
    for o in common.STATE["ROOT_COL"].objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(fp),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=False,
    )
    print(f"ekspor {fp} ({Path(fp).stat().st_size / 1e6:.2f} MB)")
