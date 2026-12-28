"""Lamborghini Huracán GT3 EVO2 - bodi dibangun dari garis yang diukur di foto.
blender --factory-startup -b --python bangun.py -- [--bagian depan,...] [--cocok A,B,F,S] [--pandang nama,..] [--sampel N] [--ekspor]"""
import sys, math, time, importlib
from pathlib import Path
import bpy
from mathutils import Matrix, Vector
AKAR = Path(__file__).resolve().parent; sys.path.insert(0, str(AKAR))
from parts import common
ARG = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def arg(k, d=None): return ARG[ARG.index(k)+1] if k in ARG and ARG.index(k)+1 < len(ARG) else d
common.TEX = AKAR/'textures'
if arg('--dari'):                                                                    # pakai hasil bangun yang disimpan, tanpa membangun ulang
    bpy.ops.wm.open_mainfile(filepath=arg('--dari')); common.STATE['ROOT_COL'] = bpy.data.collections['Lamborghini_Huracan_GT3']
elif arg('--glb'):                                                                   # lihat berkas GLB jadi
    common.reset(); bpy.ops.import_scene.gltf(filepath=arg('--glb'))
    for o in list(bpy.context.scene.collection.all_objects): common.STATE['ROOT_COL'].objects.link(o) if o.name not in common.STATE['ROOT_COL'].objects else None
else:
    common.reset(clay='--clay' in ARG)
    from parts import bahan; bahan.siapkan()
    from parts import rakit
    _t = time.time(); rakit.rakit(arg('--bagian', 'semua').split(',')); print('waktu bangun', round(time.time()-_t, 1), 's')
from parts import studio
if not arg('--dari'): studio.laporan()
if arg('--simpan'): common.STATE['ROOT_COL']['akar'] = 1; bpy.ops.wm.save_as_mainfile(filepath=arg('--simpan'), compress=True)
if '--titik' in ARG:
    import numpy as np
    np.savez(arg('--titik'), **{o.name: np.array([(v.x, common.HALF_WB-v.y, v.z) for v in (o.matrix_world@w.co for w in o.data.vertices)]) for o in bpy.data.objects if o.type == 'MESH'})
if '--ekspor' in ARG: studio.ekspor(AKAR/'lamborghini_huracan_gt3.glb')
if '--zebra' in ARG: studio.zebra()
if arg('--cocok'): studio.cocokkan(arg('--cocok').split(';'), int(arg('--sampel', '16')), arg('--awalan', ''))
if arg('--pandang'): studio.pandang(arg('--pandang').split(','), int(arg('--sampel', '40')), arg('--res', '1280x800'), arg('--awalan', ''))
if arg('--tembak'): studio.tembak(arg('--tembak'), arg('--res', '900x620'))
