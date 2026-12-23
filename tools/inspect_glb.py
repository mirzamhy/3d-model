"""
Reusable headless Blender 5.2 GLB inspection and multi-view rendering script.

Usage:
    blender --background --python inspect_glb.py -- <input.glb> <output_dir> [flags]

Optional flags:
    --zebra              : Render procedural reflection zebra-stripe pass (*_zebra.png)
    --clay               : Render matte clay + ambient occlusion pass (*_clay.png)
    --wireframe          : Render crisp wireframe-on-shaded topology pass (*_wireframe.png)
    --all-passes         : Render default PBR plus zebra, clay, and wireframe passes

Outputs in <output_dir>:
    - spec.json          : Hierarchy, mesh counts, bounding boxes, proportions, and PBR material properties
    - front.png          : Orthographic front view
    - side.png           : Orthographic right-side view
    - rear.png           : Orthographic rear view
    - three_quarter.png  : Perspective 3/4 hero view
    - *_zebra.png        : (optional) Class-A curvature reflection zebra check
    - *_clay.png         : (optional) Untextured clay + AO cavity pass
    - *_wireframe.png    : (optional) Wireframe-on-dark topology pass
"""

import json
import math
import os
import sys
import bpy
from mathutils import Vector


VALID_FLAGS = {"--zebra", "--clay", "--wireframe", "--all-passes"}


def parse_args():
    argv = sys.argv
    usage = (
        "Usage: blender --background --python inspect_glb.py -- "
        "<input.glb> <output_dir> [--zebra] [--clay] [--wireframe] [--all-passes]"
    )
    if "--" not in argv:
        raise SystemExit(usage)
    idx = argv.index("--") + 1
    args = argv[idx:]
    if len(args) < 2:
        raise SystemExit(usage)

    input_glb = os.path.abspath(args[0])
    output_dir = os.path.abspath(args[1])
    flags = args[2:]
    unknown = [f for f in flags if f not in VALID_FLAGS]
    if unknown:
        raise SystemExit(f"Unknown flag(s): {' '.join(unknown)}\n{usage}")

    flag_set = set(flags)
    if "--all-passes" in flag_set:
        passes = ["zebra", "clay", "wireframe"]
    else:
        passes = [p for p in ("zebra", "clay", "wireframe") if f"--{p}" in flag_set]
    return input_glb, output_dir, passes


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_world_bbox(obj):
    if obj.type != "MESH" or not obj.data or len(obj.data.vertices) == 0:
        return None
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    bmin = Vector((min(xs), min(ys), min(zs)))
    bmax = Vector((max(xs), max(ys), max(zs)))
    size = bmax - bmin
    center = (bmin + bmax) * 0.5
    return {
        "min": [round(bmin.x, 5), round(bmin.y, 5), round(bmin.z, 5)],
        "max": [round(bmax.x, 5), round(bmax.y, 5), round(bmax.z, 5)],
        "size": [round(size.x, 5), round(size.y, 5), round(size.z, 5)],
        "center": [round(center.x, 5), round(center.y, 5), round(center.z, 5)],
    }


def extract_socket_value(socket):
    val = socket.default_value
    if hasattr(val, "__len__"):
        value_repr = [round(float(v), 5) for v in val]
    else:
        value_repr = round(float(val), 5)
    info = {"default": value_repr, "is_linked": socket.is_linked}
    if socket.is_linked:
        links = []
        for link in socket.links:
            src = link.from_node
            link_entry = {"node_type": src.type, "node_name": src.name}
            if src.type == "TEX_IMAGE" and src.image:
                link_entry["image"] = src.image.name
            links.append(link_entry)
        info["links"] = links
    return info


def extract_materials():
    materials_info = []
    pbr_sockets = [
        "Base Color",
        "Metallic",
        "Roughness",
        "IOR",
        "Alpha",
        "Specular IOR Level",
        "Coat Weight",
        "Coat Roughness",
        "Emission Color",
        "Emission Strength",
        "Normal",
    ]
    for mat in bpy.data.materials:
        entry = {
            "name": mat.name,
            "use_nodes": mat.use_nodes,
            "pbr": {},
        }
        if mat.use_nodes and mat.node_tree:
            principled = next(
                (n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None
            )
            if principled:
                for sname in pbr_sockets:
                    if sname in principled.inputs:
                        entry["pbr"][sname] = extract_socket_value(
                            principled.inputs[sname]
                        )
            entry["node_count"] = len(mat.node_tree.nodes)
        materials_info.append(entry)
    return materials_info


def extract_scene_spec(input_glb, imported_objects):
    bpy.context.view_layer.update()

    global_min = Vector((float("inf"), float("inf"), float("inf")))
    global_max = Vector((float("-inf"), float("-inf"), float("-inf")))
    has_mesh_bounds = False

    total_verts = 0
    total_edges = 0
    total_faces = 0
    total_tris = 0
    mesh_count = 0
    mesh_details = []
    hierarchy = []

    depsgraph = bpy.context.evaluated_depsgraph_get()

    for obj in imported_objects:
        bbox = get_world_bbox(obj)
        node = {
            "name": obj.name,
            "type": obj.type,
            "parent": obj.parent.name if obj.parent else None,
            "children": [c.name for c in obj.children],
            "location": [round(v, 5) for v in obj.location],
            "rotation_euler": [round(v, 5) for v in obj.rotation_euler],
            "scale": [round(v, 5) for v in obj.scale],
            "bbox": bbox,
        }
        hierarchy.append(node)

        if obj.type == "MESH" and obj.data:
            mesh_count += 1
            eval_obj = obj.evaluated_get(depsgraph)
            eval_mesh = eval_obj.to_mesh()
            eval_mesh.calc_loop_triangles()

            v_count = len(eval_mesh.vertices)
            e_count = len(eval_mesh.edges)
            f_count = len(eval_mesh.polygons)
            t_count = len(eval_mesh.loop_triangles)

            total_verts += v_count
            total_edges += e_count
            total_faces += f_count
            total_tris += t_count

            mesh_details.append(
                {
                    "name": obj.name,
                    "vertices": v_count,
                    "edges": e_count,
                    "faces": f_count,
                    "triangles": t_count,
                    "materials": [m.name for m in obj.data.materials if m],
                    "bbox": bbox,
                }
            )
            eval_obj.to_mesh_clear()

            if bbox:
                has_mesh_bounds = True
                for i in range(3):
                    global_min[i] = min(global_min[i], bbox["min"][i])
                    global_max[i] = max(global_max[i], bbox["max"][i])

    if not has_mesh_bounds:
        global_min = Vector((-0.5, -0.5, -0.5))
        global_max = Vector((0.5, 0.5, 0.5))

    size = global_max - global_min
    center = (global_min + global_max) * 0.5
    max_dim = max(size.x, size.y, size.z, 1e-6)
    safe_z = size.z if size.z > 1e-6 else 1e-6
    safe_y = size.y if size.y > 1e-6 else 1e-6

    spec = {
        "source_file": input_glb,
        "summary": {
            "object_count": len(imported_objects),
            "mesh_count": mesh_count,
            "total_vertices": total_verts,
            "total_edges": total_edges,
            "total_faces": total_faces,
            "total_triangles": total_tris,
            "material_count": len(bpy.data.materials),
        },
        "bounding_box": {
            "min": [round(global_min.x, 5), round(global_min.y, 5), round(global_min.z, 5)],
            "max": [round(global_max.x, 5), round(global_max.y, 5), round(global_max.z, 5)],
            "size": [round(size.x, 5), round(size.y, 5), round(size.z, 5)],
            "center": [round(center.x, 5), round(center.y, 5), round(center.z, 5)],
        },
        "proportions": {
            "width_to_height": round(size.x / safe_z, 4),
            "depth_to_height": round(size.y / safe_z, 4),
            "width_to_depth": round(size.x / safe_y, 4),
            "normalized_xyz": [
                round(size.x / max_dim, 4),
                round(size.y / max_dim, 4),
                round(size.z / max_dim, 4),
            ],
        },
        "materials": extract_materials(),
        "meshes": mesh_details,
        "hierarchy": hierarchy,
    }
    return spec, global_min, global_max, center, size


def configure_render_engine(scene):
    engines = [
        e.identifier
        for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items
    ]
    if "BLENDER_EEVEE" in engines:
        scene.render.engine = "BLENDER_EEVEE"
    elif "BLENDER_EEVEE_NEXT" in engines:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    elif "CYCLES" in engines:
        scene.render.engine = "CYCLES"

    scene.render.resolution_x = 1024
    scene.render.resolution_y = 1024
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False

    scene.view_settings.view_transform = "AgX" if "AgX" in [
        i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items
    ] else "Standard"
    scene.view_settings.exposure = 0.15


def setup_studio(center, size, global_min):
    scene = bpy.context.scene
    max_dim = max(size.x, size.y, size.z, 1.0)

    # Neutral studio world
    world = bpy.data.worlds.new("InspectWorld")
    scene.world = world
    if not world.use_nodes:
        world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.14, 0.16, 0.20, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    # Ground shadow catcher / matte floor
    bpy.ops.mesh.primitive_plane_add(
        size=max_dim * 12.0, location=(center.x, center.y, global_min.z - 0.002)
    )
    floor = bpy.context.active_object
    floor.name = "_InspectFloor"
    floor_mat = bpy.data.materials.new("_InspectFloorMat")
    if not floor_mat.use_nodes:
        floor_mat.use_nodes = True
    bsdf = floor_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.18, 0.20, 0.23, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.85
    floor.data.materials.append(floor_mat)

    def add_area_light(name, offset, energy, color, light_size):
        light_data = bpy.data.lights.new(name=name, type="AREA")
        light_data.energy = energy * (max_dim ** 2)
        light_data.color = color
        light_data.size = light_size * max_dim
        light_obj = bpy.data.objects.new(name=name, object_data=light_data)
        scene.collection.objects.link(light_obj)
        light_obj.location = center + Vector(offset) * max_dim
        direction = center - light_obj.location
        light_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return light_obj

    add_area_light("_KeyLight", (2.2, -2.5, 2.6), 140.0, (1.0, 0.96, 0.90), 1.8)
    add_area_light("_FillLight", (-2.6, -1.8, 1.4), 55.0, (0.82, 0.90, 1.0), 2.4)
    add_area_light("_RimLight", (-0.8, 2.8, 2.2), 95.0, (0.95, 0.97, 1.0), 1.6)


def render_views(output_dir, center, size, suffix=""):
    scene = bpy.context.scene
    max_dim = max(size.x, size.y, size.z, 0.5)
    dist = max_dim * 3.0

    cam_obj = bpy.data.objects.get("_InspectCam")
    if cam_obj is None:
        cam_data = bpy.data.cameras.new("_InspectCam")
        cam_obj = bpy.data.objects.new("_InspectCam", cam_data)
        scene.collection.objects.link(cam_obj)
    else:
        cam_data = cam_obj.data
    scene.camera = cam_obj

    views = [
        ("front", Vector((0.0, -dist, 0.0)), "ORTHO", max(size.x, size.z) * 1.45),
        ("side", Vector((dist, 0.0, 0.0)), "ORTHO", max(size.y, size.z) * 1.45),
        ("rear", Vector((0.0, dist, 0.0)), "ORTHO", max(size.x, size.z) * 1.45),
        (
            "three_quarter",
            Vector((dist * 0.72, -dist * 0.78, dist * 0.42)),
            "PERSP",
            None,
        ),
    ]

    file_suffix = f"_{suffix}" if suffix else ""
    rendered_paths = {}
    for name, offset, cam_type, ortho_scale in views:
        cam_data.type = cam_type
        if cam_type == "ORTHO":
            cam_data.ortho_scale = max(ortho_scale, 0.2)
        else:
            cam_data.lens = 50.0
        cam_data.clip_start = 0.01
        cam_data.clip_end = max_dim * 50.0

        cam_obj.location = center + offset
        direction = center - cam_obj.location
        cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

        out_path = os.path.join(output_dir, f"{name}{file_suffix}.png")
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        rendered_paths[f"{name}{file_suffix}"] = out_path

    return rendered_paths


def make_zebra_material():
    mat = bpy.data.materials.new("_InspectZebraMat")
    nt = mat.node_tree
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

    mrange = nt.nodes.new("ShaderNodeMapRange")
    mrange.clamp = True
    mrange.inputs["From Min"].default_value = -0.10
    mrange.inputs["From Max"].default_value = 0.10
    mrange.inputs["To Min"].default_value = 0.0
    mrange.inputs["To Max"].default_value = 1.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.015, 0.015, 0.02, 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0.96, 0.96, 0.98, 1.0)

    nt.links.new(geom.outputs["Incoming"], refl.inputs[0])
    nt.links.new(geom.outputs["Normal"], refl.inputs[1])
    nt.links.new(refl.outputs["Vector"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mul.inputs[0])
    nt.links.new(mul.outputs["Value"], sine.inputs[0])
    nt.links.new(sine.outputs["Value"], mrange.inputs["Value"])
    nt.links.new(mrange.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_clay_material(max_dim):
    mat = bpy.data.materials.new("_InspectClayMat")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.68
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = max(max_dim * 0.25, 0.05)
    ao.inputs["Color"].default_value = (0.72, 0.72, 0.74, 1.0)

    # Darken crevices softly by ramping AO factor into clay brightness
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.20, 0.20, 0.22, 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0.74, 0.74, 0.76, 1.0)

    nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_wireframe_material():
    mat = bpy.data.materials.new("_InspectWireframeMat")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")

    dark = nt.nodes.new("ShaderNodeEmission")
    dark.inputs["Color"].default_value = (0.008, 0.010, 0.015, 1.0)
    dark.inputs["Strength"].default_value = 1.0

    wire_col = nt.nodes.new("ShaderNodeEmission")
    wire_col.inputs["Color"].default_value = (0.45, 0.85, 1.0, 1.0)
    wire_col.inputs["Strength"].default_value = 1.05

    wire = nt.nodes.new("ShaderNodeWireframe")
    wire.use_pixel_size = True
    wire.inputs["Size"].default_value = 0.65

    nt.links.new(wire.outputs["Fac"], mix.inputs["Fac"])
    nt.links.new(dark.outputs["Emission"], mix.inputs[1])
    nt.links.new(wire_col.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def snapshot_materials(mesh_objs):
    saved = []
    for obj in mesh_objs:
        slots = [slot.material for slot in obj.material_slots]
        saved.append((obj, slots, len(obj.data.materials)))
    return saved


def apply_override_material(mesh_objs, override_mat):
    for obj in mesh_objs:
        if len(obj.material_slots) == 0:
            obj.data.materials.append(override_mat)
        else:
            for slot in obj.material_slots:
                slot.link = "OBJECT"
                slot.material = override_mat


def restore_materials(saved):
    for obj, slots, orig_len in saved:
        if orig_len == 0:
            obj.data.materials.clear()
        else:
            for i, slot in enumerate(obj.material_slots):
                if i < len(slots):
                    slot.material = slots[i]
                    slot.link = "DATA"


def render_diagnostic_passes(output_dir, center, size, imported_objects, passes):
    if not passes:
        return {}
    scene = bpy.context.scene
    max_dim = max(size.x, size.y, size.z, 0.5)
    mesh_objs = [
        o for o in imported_objects
        if o.type == "MESH" and o.data and not o.name.startswith("_Inspect")
    ]
    floor = bpy.data.objects.get("_InspectFloor")
    orig_view_transform = scene.view_settings.view_transform
    orig_exposure = scene.view_settings.exposure
    orig_floor_hide = floor.hide_render if floor else False
    bg = scene.world.node_tree.nodes.get("Background") if scene.world and scene.world.node_tree else None
    orig_bg_col = tuple(bg.inputs["Color"].default_value) if bg else None
    orig_bg_str = bg.inputs["Strength"].default_value if bg else None
    saved = snapshot_materials(mesh_objs)
    rendered_all = {}

    try:
        for pass_name in passes:
            if pass_name == "zebra":
                mat = make_zebra_material()
                scene.view_settings.view_transform = "Standard"
                scene.view_settings.exposure = 0.0
                if bg:
                    bg.inputs["Color"].default_value = (0.02, 0.025, 0.035, 1.0)
                    bg.inputs["Strength"].default_value = 1.0
                if floor:
                    floor.hide_render = True
            elif pass_name == "clay":
                mat = make_clay_material(max_dim)
                scene.view_settings.view_transform = orig_view_transform
                scene.view_settings.exposure = orig_exposure
                if bg:
                    bg.inputs["Color"].default_value = orig_bg_col
                    bg.inputs["Strength"].default_value = orig_bg_str
                if floor:
                    floor.hide_render = orig_floor_hide
            elif pass_name == "wireframe":
                mat = make_wireframe_material()
                scene.view_settings.view_transform = "Standard"
                scene.view_settings.exposure = 0.0
                if bg:
                    bg.inputs["Color"].default_value = (0.015, 0.018, 0.025, 1.0)
                    bg.inputs["Strength"].default_value = 1.0
                if floor:
                    floor.hide_render = True
            else:
                continue

            apply_override_material(mesh_objs, mat)
            rendered_all.update(render_views(output_dir, center, size, suffix=pass_name))
            restore_materials(saved)
    finally:
        restore_materials(saved)
        scene.view_settings.view_transform = orig_view_transform
        scene.view_settings.exposure = orig_exposure
        if bg:
            bg.inputs["Color"].default_value = orig_bg_col
            bg.inputs["Strength"].default_value = orig_bg_str
        if floor:
            floor.hide_render = orig_floor_hide

    return rendered_all


def main():
    input_glb, output_dir, passes = parse_args()
    if not os.path.isfile(input_glb):
        raise FileNotFoundError(f"Input GLB not found: {input_glb}")
    os.makedirs(output_dir, exist_ok=True)

    clear_scene()
    bpy.ops.import_scene.gltf(filepath=input_glb)
    imported_objects = list(bpy.context.scene.objects)

    spec, global_min, global_max, center, size = extract_scene_spec(
        input_glb, imported_objects
    )

    spec_path = os.path.join(output_dir, "spec.json")
    with open(spec_path, "w", encoding="utf-8") as f:
        json.dump(spec, f, indent=2)

    configure_render_engine(bpy.context.scene)
    setup_studio(center, size, global_min)
    rendered = render_views(output_dir, center, size)
    rendered.update(
        render_diagnostic_passes(output_dir, center, size, imported_objects, passes)
    )

    print(f"Wrote spec: {spec_path}")
    for k, v in rendered.items():
        print(f"Rendered {k}: {v}")


if __name__ == "__main__":
    main()
