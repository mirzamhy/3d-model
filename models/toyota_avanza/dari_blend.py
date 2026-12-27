"""Render atau ekspor dari hasil bangun yang tersimpan, tanpa membangun ulang.
blender -b hasil.blend --python dari_blend.py -- [--cocok ..] [--pandang ..] [--tembak ..] [--ekspor]"""
import sys
from pathlib import Path
import bpy
AKAR = Path(__file__).resolve().parent; sys.path.insert(0, str(AKAR)); ARG = sys.argv[sys.argv.index('--')+1:]
def arg(k, d=None): return ARG[ARG.index(k)+1] if k in ARG and ARG.index(k)+1 < len(ARG) else d
from parts import common, studio
common.STATE['ROOT_COL'] = next(c for c in bpy.data.collections if c.get('akar'))
if '--ekspor' in ARG: studio.ekspor(AKAR/'toyota_avanza.glb')
if arg('--buka'): studio.buka(arg('--buka'))
if '--zebra' in ARG: studio.zebra()
if arg('--cocok'): studio.cocokkan(arg('--cocok').split(';'), int(arg('--sampel', '16')), arg('--awalan', ''))
if arg('--pandang'): studio.pandang(arg('--pandang').split(','), int(arg('--sampel', '40')), arg('--res', '1280x800'), arg('--awalan', ''))
if arg('--tembak'): studio.tembak(arg('--tembak'), arg('--res', '900x620'))
