import math, os, bpy
from mathutils import Vector

blend_path = r'C:\Mirza Personal\3d-studio-lab\unair-kampus-c\models\unair_kampus_c_full.blend'
out_dir = r'C:\Mirza Personal\3d-studio-lab\unair-kampus-c\models\inspect\v2_views'
os.makedirs(out_dir, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=blend_path)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.view_settings.view_transform = 'AgX'

world = bpy.data.worlds.new("SkyWorld")
scene.world = world
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs["Color"].default_value = (0.45, 0.70, 0.96, 1.0)
    bg.inputs["Strength"].default_value = 0.85

sun_data = bpy.data.lights.new("Sun", type='SUN')
sun_data.energy = 3.8
sun_obj = bpy.data.objects.new("Sun", sun_data)
sun_obj.rotation_euler = (math.radians(46), math.radians(18), math.radians(-38))
scene.collection.objects.link(sun_obj)

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 30
cam_data.clip_end = 2500
cam_obj = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj

def aim(pos, target, fname):
    cam_obj.location = Vector(pos)
    direction = Vector(target) - Vector(pos)
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(out_dir, fname)
    bpy.ops.render.render(write_still=True)
    print("Rendered:", scene.render.filepath)

aim((-415, -415, 68), (-265, -265, 6), "01_danau_aerial_3q.png")
aim((-355, -365, 11), (-275, -280, 6), "02_danau_bridge_closeup.png")
aim((-204, -125, 4.5), (-175, 75, 14), "03_malioboro_eyelevel.png")
aim((-265, -185, 62), (-165, 25, 12), "04_malioboro_aerial_3q.png")
