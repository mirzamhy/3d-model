"""Render pemeriksaan masterplan Kampus C dari GLB hasil build.

  blender --factory-startup -b --python unair-kampus-c/models/render_kampus_c.py -- [masukan.glb] [folder_keluaran] [nama1,nama2]
"""
import math
import os
import sys

import bpy
from mathutils import Vector

SINI = os.path.dirname(os.path.abspath(__file__))
arg = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
glb = arg[0] if arg else os.path.join(SINI, "unair_kampus_c_full.glb")
keluar = arg[1] if len(arg) > 1 else os.path.join(SINI, "gedung", "renders", "masterplan_v3")
hanya = set(arg[2].split(",")) if len(arg) > 2 else None

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = -0.35
if hasattr(sc.eevee, "shadow_pool_size"):
    sc.eevee.shadow_pool_size = "1024"

dunia = bpy.data.worlds.new("Langit")
sc.world = dunia
latar = next(n for n in dunia.node_tree.nodes if n.type == "BACKGROUND")
latar.inputs["Color"].default_value = (0.55, 0.70, 0.90, 1.0)
latar.inputs["Strength"].default_value = 0.75
matahari = bpy.data.lights.new("Matahari", "SUN")
matahari.energy, matahari.angle, matahari.color = 3.4, math.radians(1.2), (1.0, 0.95, 0.86)
mo = bpy.data.objects.new("Matahari", matahari)
mo.rotation_euler = (math.radians(38), math.radians(-24), 0.0)
sc.collection.objects.link(mo)
kam = bpy.data.cameras.new("Kamera")
kam.clip_end = 5000
ko = bpy.data.objects.new("Kamera", kam)
sc.collection.objects.link(ko)
sc.camera = ko

SUDUT = {
    "01_udara_barat_daya": ((-640, -760, 330), (-150, -140, 0), 32),
    "02_rektorat_danau_masjid": ((-420, -430, 105), (-245, -235, 8), 30),
    "03_menara_nano_nani_malioboro": ((-330, -150, 95), (-140, 10, 18), 30),
    "04_acc_gor_utara": ((-330, 60, 85), (-215, 190, 8), 28),
    "05_koridor_selatan": ((-250, -620, 120), (20, -400, 5), 30),
    "06_malioboro_mata_orang": ((-206, -128, 3.2), (-172, 95, 14), 28),
}
os.makedirs(keluar, exist_ok=True)
for nama, (p, t, lensa) in SUDUT.items():
    if hanya and nama not in hanya:
        continue
    kam.type, kam.lens = "PERSP", lensa
    ko.location = p
    ko.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(keluar, nama + ".png")
    bpy.ops.render.render(write_still=True)
if not hanya or "07_tampak_atas" in hanya:
    kam.type, kam.ortho_scale = "ORTHO", 880.0
    sc.render.resolution_x, sc.render.resolution_y = 1760, 1720
    ko.location, ko.rotation_euler = (0.0, -100.0, 900.0), (0.0, 0.0, 0.0)
    sc.render.filepath = os.path.join(keluar, "07_tampak_atas.png")
    bpy.ops.render.render(write_still=True)
print("RENDER SELESAI", keluar)
