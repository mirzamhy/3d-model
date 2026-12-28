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
    "hero": ((2.9, -5.6, .72), (.05, -.16, .70), 70), "kanan": ((-3.6, -5.0, 1.0), (0, -.10, .68), 68),
    "samping": ((8.4, -.10, .95), (0, -.10, .70), 92), "depan": ((0, -7.4, .80), (0, 0, .72), 105),
    "belakang": ((3.8, 5.2, 1.6), (0, .05, .66), 72), "atas": ((2.3, -2.6, 5.0), (0, 0, .6), 62),
    "kepala": ((1.35, -3.15, .98), (.0, -1.05, .88), 88), "kepala_samping": ((2.9, -1.12, .92), (0, -1.06, .88), 100),
    "muka": ((.16, -3.6, .78), (0, -1.1, .86), 110), "mata": ((.75, -2.25, 1.02), (.06, -1.16, .90), 95),
    "tegak": ((3.0, -8.2, .75), (0, .15, 1.30), 92), "tegak_samping": ((9.5, .25, 1.2), (0, .25, 1.28), 82), "tegak_belakang": ((-4.6, 7.0, 1.5), (0, .3, 1.25), 78),
    "tegak_rendah": ((1.7, -4.6, .30), (0, .0, 1.38), 46),
    "kaki": ((1.45, -2.3, .55), (.13, -.50, .16), 72), "rendah": ((1.7, -3.9, .28), (0, -.45, .74), 50),
}
ap = argparse.ArgumentParser()
ap.add_argument("--pandang", default="")
ap.add_argument("--keluar", default="renders")
ap.add_argument("--res", default="1200x1000")
ap.add_argument("--sampel", type=int, default=48)
ap.add_argument("--tanpa-bulu", action="store_true")
ap.add_argument("--ekspor", action="store_true")
ap.add_argument("--ringan", action="store_true", help="beruang_v2_ringan.glb: sedikit segitiga, tekstur kecil")
ap.add_argument("--pose", default="", help="mis. Jalan:0.3")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
t = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
if a.ringan:
    susun.bahan.TEX = os.path.join(AKAR, "textures", "ringan")
R = susun.semua(bulu=not a.tanpa_bulu, ringan=a.ringan)
print(f"rakit {time.time()-t:.0f}s", flush=True)
if a.ekspor:
    rakit.ekspor("beruang_v2_ringan.glb" if a.ringan else "beruang_v2.glb")
if a.pose:
    n, w = a.pose.split(":")
    kerangka.pose(R, kerangka.KLIP[n][0](float(w)))
if a.pandang:
    studio.pasang(a.sampel, tuple(map(int, a.res.split("x"))))
    if a.pandang.startswith("tegak"):                       # dada tertutup bayangan kepala bila berdiri
        studio.lampu("Studio_Dada", (2.2, -5.0, 1.1), (0, .1, 1.5), 2.4, 260, (1, .93, .85))
    bpy.context.scene.view_settings.exposure = .55
    bpy.context.scene.cycles.transparent_max_bounces = 24
    for v in a.pandang.split(","):
        studio.jepret(v, os.path.abspath(os.path.join(a.keluar, v + ".png")))
        print(f"JADI {v} {time.time()-t:.0f}s", flush=True)
