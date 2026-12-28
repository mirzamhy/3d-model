"""Master assembly dispatcher for Porsche 911 GT3 RS (992) Weissach Edition."""
import importlib
import time

PART_MODULES = [
    ("bodi",        "parts.bodi",        "semua"),
    ("kaca",        "parts.kaca",        "semua"),
    ("aero",        "parts.aero",        "semua"),
    ("muka_buntut", "parts.muka_buntut", "semua"),
    ("lampu",       "parts.lampu",       "semua"),
    ("roda",        "parts.roda",        "semua"),
    ("kolong",      "parts.kolong",      "semua"),
    ("kabin",       "parts.kabin",       "semua"),
]


def rakit(bag):
    want_all = "semua" in bag
    for key, mod_path, fn_name in PART_MODULES:
        if not want_all and key not in bag:
            continue
        try:
            mod = importlib.import_module(mod_path)
        except ModuleNotFoundError:
            print(f"[SKIP] {key}: {mod_path} not yet implemented")
            continue
        fn = getattr(mod, fn_name, None)
        if fn is None:
            print(f"[SKIP] {key}: missing {fn_name}()")
            continue
        t0 = time.time()
        fn()
        dt = time.time() - t0
        print(f"[OK] {key:<12s} ({dt:.2f}s)")
