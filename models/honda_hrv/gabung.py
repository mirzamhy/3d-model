"""Gabungkan hasil bangun terpisah (.blend) menjadi satu mobil, lalu pisahkan bagian bergerak.
blender -b a.blend --python gabung.py -- keluar.blend b.blend c.blend [--titik f.npz] [--utuh] [--ekspor]"""
import sys
from pathlib import Path
import bpy
AKAR = Path(__file__).resolve().parent; sys.path.insert(0, str(AKAR)); ARG = sys.argv[sys.argv.index('--')+1:]
from parts import common, studio
kol = common.STATE['ROOT_COL'] = next(c for c in bpy.data.collections if c.get('akar')); punya = {o.name for o in bpy.data.objects}
for f in [a for a in ARG[1:] if a.endswith('.blend')]:
    lama = {m.name: m for m in bpy.data.materials}
    with bpy.data.libraries.load(f) as (a, b): b.collections = [c for c in a.collections]
    for c in b.collections:
        if c and c.get('akar'):
            for o in list(c.all_objects):
                d, _, e = o.name.rpartition('.')
                if e.isdigit() and d in punya: bpy.data.objects.remove(o)
                elif o.name not in kol.objects: kol.objects.link(o)
        if c: bpy.data.collections.remove(c)
    for m in list(bpy.data.materials):
        d, _, e = m.name.rpartition('.')
        if e.isdigit() and d in lama: m.user_remap(lama[d]); bpy.data.materials.remove(m)
bpy.data.orphans_purge(do_recursive=True); bpy.context.view_layer.update()
from parts import jepit; jepit.jepit()
def halus_tengah(lebar=.07):
    """Panel yang dicerminkan: normal di dekat x = 0 dibuat tegak ke bidang tengah supaya garis sambungnya tidak terlihat."""
    from mathutils import Vector
    for n in ('Pintu_Bagasi_Atas', 'Pintu_Bagasi_Bawah', 'Bumper_Belakang', 'Bumper_Depan', 'Spoiler', 'Spoiler_Bibir', 'Hidung', 'Dagu_Bumper', 'Kap_Mesin'):
        if n not in bpy.data.objects: print('GAGAL halus_tengah', n); continue
        me = bpy.data.objects[n].data; N = []
        for l, c in zip(me.loops, me.corner_normals): v = Vector(c.vector); a = abs(me.vertices[l.vertex_index].co.x); v.x *= min(1, a/lebar) if abs(v.x) < .5 else 1; N.append(v.normalized())
        me.normals_split_custom_set(N)
halus_tengah()
if '--titik' in ARG:
    import numpy as np
    np.savez(ARG[ARG.index('--titik')+1], **{o.name: np.array([(v.x, common.HALF_WB-v.y, v.z) for v in (o.matrix_world@w.co for w in o.data.vertices)]) for o in kol.objects if o.type == 'MESH'})
if '--utuh' not in ARG:
    from parts import pisah; pisah.pisah()
studio.laporan(); print('material', len(bpy.data.materials), 'gambar', len(bpy.data.images), 'rangkap', [o.name for o in kol.objects if o.name[-4:-3] == '.'][:9])
bpy.ops.wm.save_as_mainfile(filepath=ARG[0], compress=True)
if '--ekspor' in ARG: studio.ekspor(AKAR/'honda_hrv.glb')
