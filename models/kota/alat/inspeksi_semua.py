"""Gerbang wajib tools/inspect_glb.py --all-passes untuk semua GLB glb_v2, banyak berkas dalam satu proses Blender.

blender --background --factory-startup --python alat/inspeksi_semua.py -- <folder_keluar> <bagian> <jumlah_bagian> [--ulang]
Memakai fungsi asli inspect_glb.py; resolusi 512. spec.json + 16 gambar per GLB di <folder_keluar>/<nama>/.
"""
import importlib.util, json, sys, time, traceback
from pathlib import Path
import bpy

A = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("inspect_glb", A.parent.parent / "tools" / "inspect_glb.py")
I = importlib.util.module_from_spec(spec); spec.loader.exec_module(I)
out, k, n = sys.argv[sys.argv.index("--") + 1:][:3]
out, k, n = Path(out), int(k), int(n)
fs = sorted((A / "glb_v2").glob("*/*.glb"), key=lambda f: (f.stat().st_size, f.name))[k::n]
for i, f in enumerate(fs):
    d = out / f.stem
    if (d / "spec.json").exists() and (d / "spec.json").stat().st_mtime > f.stat().st_mtime and "--ulang" not in sys.argv:
        continue
    d.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    try:
        I.clear_scene()
        bpy.ops.outliner.orphans_purge(do_recursive=True)
        bpy.ops.import_scene.gltf(filepath=str(f))
        obj = list(bpy.context.scene.objects)
        s, gmin, gmax, c, size = I.extract_scene_spec(str(f), obj)
        I.configure_render_engine(bpy.context.scene)
        bpy.context.scene.render.resolution_percentage = 50
        I.setup_studio(c, size, gmin)
        I.render_views(str(d), c, size)
        I.render_diagnostic_passes(str(d), c, size, obj, ["zebra", "clay", "wireframe"])
        (d / "spec.json").write_text(json.dumps(s, indent=1))
        print(f"[INSPEKSI] {i + 1}/{len(fs)} {f.stem} {time.time() - t0:.1f}s", flush=True)
    except Exception:
        print(f"[INSPEKSI] GALAT {f.stem}\n{traceback.format_exc()}", flush=True)
