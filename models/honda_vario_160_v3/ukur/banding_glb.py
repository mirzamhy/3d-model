"""Render GLB apa pun di studio yang sama, untuk membandingkan tingkat detail.
blender -b --python ukur/banding_glb.py -- file.glb awalan skala geser_y geser_z sudut,sudut warna|abu [objek,dibuang] [folder keluaran]"""
import bpy, sys
from pathlib import Path
from mathutils import Matrix
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from parts import studio
a = sys.argv[sys.argv.index('--')+1:]; fp, aw, sk, gy, gz, vs, gaya = a[:7]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=fp)
for n in (a[7].split(',') if len(a) > 7 else []):
    if n in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n])
M = Matrix.Scale(float(sk), 4)@Matrix.Translation((0, float(gy), float(gz)))
for o in list(bpy.data.objects):
    if o.parent is None: o.matrix_world = M@o.matrix_world
if gaya == 'abu':
    m = bpy.data.materials.new('Abu'); b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (.42, .42, .42, 1); b.inputs['Roughness'].default_value = .42
    for o in bpy.data.objects:
        if o.type == 'MESH':
            kaca = any(k in o.name.lower() for k in ('lensa', 'kaca', 'kristal')) or any(s.material and s.material.name.startswith('mika') for s in o.material_slots)
            if kaca: o.hide_render = True
            for s in o.material_slots: s.material = m
if len(a) > 8: studio.OUT = Path(a[8])
studio.pandang(vs.split(','), 12, '840x580', aw)
