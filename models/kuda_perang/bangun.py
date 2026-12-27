"""Rakit kuda perang di Blender.
blender -b --factory-startup --python bangun.py -- [--pandang hero,kepala] [--keluar folder] [--res 1200x1000] [--sampel 48] [--polos] [--ekspor]"""
import argparse, os, sys, time
AKAR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AKAR, "parts"))
os.chdir(AKAR)
import bpy
import rakit, studio

ap = argparse.ArgumentParser()
ap.add_argument("--pandang", default="")
ap.add_argument("--keluar", default="renders")
ap.add_argument("--res", default="1200x1000")
ap.add_argument("--sampel", type=int, default=48)
ap.add_argument("--polos", action="store_true", help="kuda tanpa zirah")
ap.add_argument("--ekspor", action="store_true")
ap.add_argument("--pose", default="", help="mis. Hentak:0.45")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
t = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
R = rakit.semua(polos=a.polos)
print(f"rakit {time.time()-t:.0f}s")
if a.ekspor:
    rakit.ekspor()
if a.pose:
    n, w = a.pose.split(":")
    rakit.rangka.pose(R, rakit.rangka.KLIP[n][0](float(w)))
if a.pandang:
    studio.pasang(a.sampel, tuple(map(int, a.res.split("x"))))
    for v in a.pandang.split(","):
        studio.jepret(v, os.path.abspath(os.path.join(a.keluar, v + ".png")))
        print(f"JADI {v} {time.time()-t:.0f}s")
