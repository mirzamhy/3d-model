"""
Reusable headless Blender 5.2 GLB inspection and multi-view rendering script.

Usage:
    blender --background --python inspect_glb.py -- <input.glb> <output_dir>

Outputs in <output_dir>:
    - spec.json          : Hierarchy, mesh counts, bounding boxes, proportions, and PBR material properties
    - front.png          : Orthographic front view
    - side.png           : Orthographic right-side view
    - rear.png           : Orthographic rear view
    - three_quarter.png  : Perspective 3/4 hero view
"""

import json
import math
import os
import sys
import bpy
from mathutils import Vector


def parse_args():
    argv = sys.argv
    if "--" not in argv:
        raise SystemExit(
            "Usage: blender --background --python inspect_glb.py -- <input.glb> <output_dir>"
        )
    idx = argv.index("--") + 1
    args = argv[idx:]
    if len(args) < 2:
        raise SystemExit(
            "Usage: blender --background --python inspect_glb.py -- <input.glb> <output_dir>"
        )
    return os.path.abspath(args[0]), os.path.abspath(args[1])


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


def render_views(output_dir, center, size):
    scene = bpy.context.scene
    max_dim = max(size.x, size.y, size.z, 0.5)
    dist = max_dim * 3.0

    cam_data = bpy.data.cameras.new("_InspectCam")
    cam_obj = bpy.data.objects.new("_InspectCam", cam_data)
    scene.collection.objects.link(cam_obj)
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

        out_path = os.path.join(output_dir, f"{name}.png")
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        rendered_paths[name] = out_path

    return rendered_paths


def main():
    input_glb, output_dir = parse_args()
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

    print(f"Wrote spec: {spec_path}")
    for k, v in rendered.items():
        print(f"Rendered {k}: {v}")


if __name__ == "__main__":
    main()
