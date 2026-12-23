"""
clay2final starter: build a 1:1 meter Previs Proxy vehicle (grounded at Z = 0.000).
All node names and wheel pivots match build_hero.py for zero-rework asset swapping.

Usage:
    blender --background --factory-startup --python build_proxy.py -- [output.glb]
"""

import math
import os
import sys
import bpy

argv = sys.argv
out_path = os.path.abspath(
    argv[argv.index("--") + 1]
    if "--" in argv and len(argv) > argv.index("--") + 1
    else os.path.join(os.path.dirname(os.path.abspath(__file__)), "proxy.glb")
)

bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, rgba, rough=0.72):
    m = bpy.data.materials.new(name)
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    return m


mat_body = make_mat("Proxy_Body", (0.28, 0.78, 0.52, 1.0))
mat_cabin = make_mat("Proxy_Cabin", (0.16, 0.52, 0.42, 1.0))
mat_wheel = make_mat("Proxy_Wheel", (0.18, 0.22, 0.26, 1.0))

# Main hull block (length 3.8m along Y, width 1.72m along X, clearance 0.22m)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.54))
body = bpy.context.active_object
body.name = "Body_Shell"
body.scale = (1.72, 3.80, 0.64)
bpy.ops.object.transform_apply(scale=True)
body.data.materials.append(mat_body)

# Cabin / greenhouse block
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -0.22, 1.06))
cabin = bpy.context.active_object
cabin.name = "Cabin_Glass"
cabin.scale = (1.36, 1.85, 0.48)
bpy.ops.object.transform_apply(scale=True)
cabin.data.materials.append(mat_cabin)

# 4 grounded wheels (radius 0.34m -> axle Z = 0.34m so min Z = 0.000)
wheel_r = 0.34
wheel_w = 0.24
for label, x, y in (
    ("Wheel_FL", -0.82, 1.22),
    ("Wheel_FR", 0.82, 1.22),
    ("Wheel_RL", -0.82, -1.22),
    ("Wheel_RR", 0.82, -1.22),
):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=24,
        radius=wheel_r,
        depth=wheel_w,
        location=(x, y, wheel_r),
        rotation=(0.0, math.pi * 0.5, 0.0),
    )
    w = bpy.context.active_object
    w.name = label
    w.data.materials.append(mat_wheel)

os.makedirs(os.path.dirname(out_path), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=out_path, export_format="GLB", export_yup=True)
print(f"Exported proxy GLB: {out_path}")
