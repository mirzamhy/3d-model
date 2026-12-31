"""1990 BMW M3 Sport Evolution (E30 / Evo III) - bodi dibangun dari garis yang diukur di foto.
Pemakaian:
  blender --factory-startup -b --python bangun.py -- [--bagian semua] [--clay] [--zebra] [--buka ...] [--cocok D1;FL2;SL1;RL1;B1] [--pandang hero_kiri,belakang34] [--sampel N] [--ekspor]"""
import sys, time
from pathlib import Path
import bpy

AKAR = Path(__file__).resolve().parent
sys.path.insert(0, str(AKAR))
from parts import common

ARG = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(k, d=None):
    return ARG[ARG.index(k) + 1] if k in ARG and ARG.index(k) + 1 < len(ARG) else d

common.TEX = AKAR / 'textures'
if arg('--dari'):
    bpy.ops.wm.open_mainfile(filepath=arg('--dari'))
    common.STATE['ROOT_COL'] = bpy.data.collections['M3_E30_SE']
else:
    common.reset(clay='--clay' in ARG)
    from parts import bahan
    bahan.siapkan()
    from parts import rakit
    _t = time.time()
    rakit.rakit(arg('--bagian', 'semua').split(','))
    print('waktu bangun', round(time.time() - _t, 1), 's')

from parts import studio
if not arg('--dari'):
    studio.laporan()
if arg('--simpan'):
    bpy.ops.wm.save_as_mainfile(filepath=arg('--simpan'), compress=True)
if arg('--buka'):
    studio.buka(arg('--buka'))
if '--ekspor' in ARG:
    studio.ekspor(AKAR / 'bmw_m3_e30_sport_evo.glb')
if '--zebra' in ARG:
    studio.zebra()
if arg('--cocok'):
    studio.cocokkan(arg('--cocok').split(';'), int(arg('--sampel', '16')), arg('--awalan', ''))
if arg('--pandang'):
    studio.pandang(arg('--pandang').split(','), int(arg('--sampel', '32')), arg('--res', '1280x800'), arg('--awalan', ''))
