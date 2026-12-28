r"""Porsche 911 GT3 RS (992) Weissach Edition — Master Blender 5.2 CLI Builder.

Usage:
  & 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --factory-startup -b --python bangun.py -- ^
      [--bagian semua|bodi,kaca,aero,muka_buntut,lampu,roda,kolong,kabin] ^
      [--warna shark_blue|putih|hitam|merah|hijau] [--studio putih|gelap] [--clay] [--zebra] ^
      [--pandang hero_kiri,belakang34,...] [--sampel 36] [--res 1280x800] [--awalan prefix_] ^
      [--ekspor] [--out path.glb]
"""
import sys
import time
from pathlib import Path
import bpy

AKAR = Path(__file__).resolve().parent
sys.path.insert(0, str(AKAR))

ARG = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(k, d=None):
    return ARG[ARG.index(k) + 1] if k in ARG and ARG.index(k) + 1 < len(ARG) else d


# Ensure procedural PBR & livery textures exist
if not (AKAR / "textures" / "carbon_d.png").exists() or not (AKAR / "textures" / "gt3rs_side_decal.png").exists():
    import buat_tekstur
    buat_tekstur.build_all()

from parts import common
common.TEX = AKAR / "textures"
common.reset(clay="--clay" in ARG, warna=arg("--warna", "shark_blue"))

from parts import bahan
bahan.siapkan()

from parts import rakit
t0 = time.time()
rakit.rakit(arg("--bagian", "semua").split(","))
print(f"Total waktu bangun: {time.time() - t0:.2f}s")

from parts import studio
studio.laporan()

if arg("--simpan"):
    bpy.ops.wm.save_as_mainfile(filepath=arg("--simpan"), compress=True)
if "--ekspor" in ARG:
    out_glb = Path(arg("--out", str(AKAR / "porsche_911_gt3rs.glb")))
    studio.ekspor(out_glb)
if "--zebra" in ARG:
    studio.zebra()
if arg("--pandang"):
    studio.pandang(
        arg("--pandang").split(","),
        int(arg("--sampel", "36")),
        arg("--res", "1280x800"),
        arg("--awalan", ""),
        studio_mode=arg("--studio", "putih"),
    )
