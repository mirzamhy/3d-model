"""Rakit beruang di Blender.
blender -b --factory-startup --python bangun.py -- [--pandang hero,kepala] [--keluar folder] [--res 1200x1000] [--sampel 48] [--tanpa-bulu] [--pose Jalan:0.3] [--ekspor]"""
import argparse, os, sys, time
AKAR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AKAR, "parts"))
sys.path.append(os.path.join(AKAR, "..", "kuda_perang", "parts"))
os.chdir(AKAR)
import bpy
import kerangka, rakit, studio, susun

studio.PANDANG = {
    "hero": ((2.5, -4.2, 1.05), (0, -.08, .55), 72), "kanan": ((-3.0, -3.8, 1.1), (0, -.06, .55), 72),
    "samping": ((6.5, -.08, .85), (0, -.08, .57), 92), "depan": ((0, -6.0, .95), (0, 0, .58), 105),
    "belakang": ((2.9, 4.0, 1.3), (0, 0, .55), 72), "atas": ((1.8, -2.0, 3.9), (0, 0, .5), 62),
    "kepala": ((.95, -2.25, 1.10), (0, -.78, .82), 95), "kepala_samping": ((2.1, -.82, .95), (0, -.80, .82), 100),
    "muka": ((.12, -2.4, .85), (0, -.8, .80), 110), "mata": ((.52, -1.55, .92), (.03, -.86, .80), 95),
    "kaki": ((1.05, -1.65, .42), (.10, -.36, .12), 75), "kaki_belakang": ((1.5, -.55, .40), (.12, .42, .12), 70), "rendah": ((1.9, -3.4, .30), (0, -.15, .60), 52),
}
ap = argparse.ArgumentParser()
ap.add_argument("--pandang", default="")
ap.add_argument("--keluar", default="renders")
ap.add_argument("--res", default="1200x1000")
ap.add_argument("--sampel", type=int, default=48)
ap.add_argument("--tanpa-bulu", action="store_true")
ap.add_argument("--ekspor", action="store_true")
ap.add_argument("--pose", default="", help="mis. Jalan:0.3")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
t = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
R = susun.semua(bulu=not a.tanpa_bulu)
print(f"rakit {time.time()-t:.0f}s", flush=True)
if a.ekspor:
    rakit.ekspor("beruang.glb")
if a.pose:
    n, w = a.pose.split(":")
    kerangka.pose(R, kerangka.KLIP[n][0](float(w)))
if a.pandang:
    studio.pasang(a.sampel, tuple(map(int, a.res.split("x"))))
    bpy.context.scene.view_settings.exposure = .55
    bpy.context.scene.cycles.transparent_max_bounces = 24
    for v in a.pandang.split(","):
        studio.jepret(v, os.path.abspath(os.path.join(a.keluar, v + ".png")))
        print(f"JADI {v} {time.time()-t:.0f}s", flush=True)
