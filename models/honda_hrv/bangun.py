"""Honda HR-V RS e:HEV (facelift 2025) - dibangun dari titik ukur foto.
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
common.reset(clay='--clay' in ARG)
from parts import bahan; bahan.siapkan()
from parts import rakit
_t = time.time(); rakit.rakit(arg('--bagian', 'semua').split(',')); print('waktu bangun', round(time.time()-_t, 1), 's')
if (AKAR/"parts/kabin.py").exists() and arg("--bagian", "semua") == "semua":
    from parts import pisah; ("--utuh" in ARG) or pisah.pisah()
from parts import studio
studio.laporan()
if arg('--simpan'): common.STATE['ROOT_COL']['akar'] = 1; bpy.ops.wm.save_as_mainfile(filepath=arg('--simpan'), compress=True)
if '--titik' in ARG:
    import numpy as np
    np.savez(arg('--titik'), **{o.name: np.array([(v.x, common.HALF_WB-v.y, v.z) for v in (o.matrix_world@w.co for w in o.data.vertices)]) for o in bpy.data.objects if o.type == 'MESH'})
if '--ekspor' in ARG: studio.ekspor(AKAR/'honda_hrv.glb')
if '--zebra' in ARG: studio.zebra()
if arg('--cocok'): studio.cocokkan(arg('--cocok').split(';'), int(arg('--sampel', '16')), arg('--awalan', ''))
if arg('--pandang'): studio.pandang(arg('--pandang').split(','), int(arg('--sampel', '40')), arg('--res', '1280x800'), arg('--awalan', ''))
if arg('--tembak'): studio.tembak(arg('--tembak'), arg('--res', '900x620'))
