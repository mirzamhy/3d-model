"""
clay2final starter: build a beveled multi-part Hero coupe matching build_proxy.py's exact
1:1 meter footprint, node names, and wheel pivots (grounded at Z = 0.000).

Usage:
    blender --background --factory-startup --python build_hero.py -- [output.glb]
"""

import math
import os
import sys
import bpy

argv = sys.argv
out_path = os.path.abspath(
    argv[argv.index("--") + 1]
    if "--" in argv and len(argv) > argv.index("--") + 1
    else os.path.join(os.path.dirname(os.path.abspath(__file__)), "hero.glb")
)

bpy.ops.wm.read_factory_settings(use_empty=True)


def make_pbr(name, rgba, rough=0.28, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.04
    return m


mat_paint = make_pbr("Hero_Paint", (0.82, 0.14, 0.12, 1.0), rough=0.22, metal=0.35, coat=1.0)
mat_glass = make_pbr("Hero_Glass", (0.06, 0.09, 0.13, 1.0), rough=0.06, metal=0.1, coat=1.0)
mat_tire = make_pbr("Hero_Tire", (0.04, 0.042, 0.046, 1.0), rough=0.68)
mat_rim = make_pbr("Hero_Rim", (0.76, 0.78, 0.82, 1.0), rough=0.22, metal=0.92)
mat_accent = make_pbr("Hero_Carbon", (0.07, 0.08, 0.095, 1.0), rough=0.26, metal=0.2, coat=0.9)


def add_bevel(obj, width=0.06, segs=3):
    b = obj.modifiers.new("Bevel", "BEVEL")
    b.width = width
    b.segments = segs
    obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))


# Sculpted main body shell (same bbox as proxy)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.54))
body = bpy.context.active_object
body.name = "Body_Shell"
body.scale = (1.72, 3.80, 0.62)
bpy.ops.object.transform_apply(scale=True)
add_bevel(body, width=0.12, segs=4)
body.data.materials.append(mat_paint)

# Cabin glass canopy
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -0.22, 1.03))
cabin = bpy.context.active_object
cabin.name = "Cabin_Glass"
cabin.scale = (1.36, 1.88, 0.46)
bpy.ops.object.transform_apply(scale=True)
add_bevel(cabin, width=0.14, segs=4)
cabin.data.materials.append(mat_glass)

# Front splitter + rear wing
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 1.88, 0.24))
splitter = bpy.context.active_object
splitter.name = "Aero_Splitter"
splitter.scale = (1.68, 0.28, 0.05)
bpy.ops.object.transform_apply(scale=True)
add_bevel(splitter, width=0.015, segs=2)
splitter.data.materials.append(mat_accent)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -1.78, 1.06))
wing = bpy.context.active_object
wing.name = "Aero_Wing"
wing.scale = (1.62, 0.26, 0.04)
bpy.ops.object.transform_apply(scale=True)
add_bevel(wing, width=0.012, segs=2)
wing.data.materials.append(mat_accent)

# 4 wheels matching proxy pivots (min Z = 0.000)
wheel_r, wheel_w = 0.34, 0.24
for label, x, y in (
    ("Wheel_FL", -0.82, 1.22),
    ("Wheel_FR", 0.82, 1.22),
    ("Wheel_RL", -0.82, -1.22),
    ("Wheel_RR", 0.82, -1.22),
):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=36, radius=wheel_r, depth=wheel_w,
        location=(x, y, wheel_r), rotation=(0.0, math.pi * 0.5, 0.0),
    )
    tire = bpy.context.active_object
    tire.name = label
    tire.data.polygons.foreach_set("use_smooth", [True] * len(tire.data.polygons))
    tire.data.materials.append(mat_tire)

    bpy.ops.mesh.primitive_cylinder_add(
        vertices=24, radius=wheel_r * 0.68, depth=wheel_w * 1.04,
        location=(x, y, wheel_r), rotation=(0.0, math.pi * 0.5, 0.0),
    )
    rim = bpy.context.active_object
    rim.name = f"{label}_Rim"
    rim.parent = tire
    rim.matrix_parent_inverse = tire.matrix_world.inverted()
    rim.data.materials.append(mat_rim)

os.makedirs(os.path.dirname(out_path), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=out_path, export_format="GLB", export_yup=True)
print(f"Exported hero GLB: {out_path}")
