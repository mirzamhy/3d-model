"""Harness bangun Nissan Skyline GT-R (BNR34 V-Spec) v2 — Photogrammetry-First Class-A."""
import argparse, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from parts import common, studio

def _run_mod(mod_name):
    try:
        mod = __import__(f"parts.{mod_name}", fromlist=["bangun"])
        mod.bangun()
    except ModuleNotFoundError:
        print(f"[SKIP] parts.{mod_name} belum dibuat")

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--bagian", default="semua")
    ap.add_argument("--cocok", default="")
    ap.add_argument("--pandang", default="")
    ap.add_argument("--sampel", type=int, default=20)
    ap.add_argument("--res", default="1280x800")
    ap.add_argument("--awalan", default="")
    ap.add_argument("--zebra", action="store_true")
    ap.add_argument("--clay", action="store_true")
    ap.add_argument("--ekspor", action="store_true")
    args = ap.parse_args(argv)

    common.reset(clay=args.clay)
    common.siapkan_bahan()

    bagian = [b.strip() for b in args.bagian.split(",") if b.strip()]
    semua = "semua" in bagian
    if "kap" in bagian and not semua:
        _run_mod("kap_pilot")
    else:
        for nm in ("bodi", "kaca", "muka_buntut", "lampu", "aero", "roda", "kolong", "kabin"):
            if semua or nm in bagian:
                _run_mod(nm)

    studio.laporan()
    if args.ekspor:
        studio.ekspor(HERE / "skyline_r34_v2.glb")
    if args.zebra:
        studio.zebra()
    if args.cocok:
        studio.cocokkan([x.strip() for x in args.cocok.split(",") if x.strip()], sampel=args.sampel, awalan=args.awalan)
    if args.pandang:
        studio.pandang([x.strip() for x in args.pandang.split(",") if x.strip()], sampel=args.sampel, res=args.res, awalan=args.awalan)

if __name__ == "__main__":
    main()
