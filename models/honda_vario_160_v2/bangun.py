"""Honda Vario 160 ABS putih doff v2 - dibangun dari titik ukur foto.
blender --factory-startup -b --python bangun.py -- [--bagian depan,...] [--cocok A,B,F,S] [--pandang nama,..] [--sampel N] [--ekspor]"""
import sys, math, time, importlib
from pathlib import Path
import bpy
from mathutils import Matrix, Vector
AKAR = Path(__file__).resolve().parent; sys.path.insert(0, str(AKAR))
from parts import common, panel as pn
ARG = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def arg(k, d=None): return ARG[ARG.index(k)+1] if k in ARG and ARG.index(k)+1 < len(ARG) else d
common.TEX = AKAR/'textures'
common.reset(clay='--clay' in ARG); common.init_materials()
from parts import bahan; bahan.siapkan()
from parts import rakit
_t = time.time(); rakit.rakit(arg('--bagian', 'semua').split(',')); print('waktu bangun', round(time.time()-_t, 1), 's')
from parts import studio
studio.laporan()
if '--ekspor' in ARG: studio.ekspor(AKAR/'honda_vario_160_v2.glb')
if arg('--cocok'): studio.cocokkan(arg('--cocok').split(','), int(arg('--sampel', '24')), arg('--awalan', ''))
if arg('--pandang'): studio.pandang(arg('--pandang').split(','), int(arg('--sampel', '40')), arg('--res', '1280x800'), arg('--awalan', ''))
if arg('--tembak'): studio.tembak(arg('--tembak'), arg('--res', '900x620'))
