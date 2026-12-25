"""Bangun aset kota jadi GLB.

    blender -b --factory-startup --python models/kota/bangun.py -- <objek|semua> [...] [--tingkat 0,1,2] [--out glb_v2]
"""
import importlib, json, sys, time, traceback
from pathlib import Path

A = Path(__file__).resolve().parent
sys.path[:0] = [str(A / "lib"), str(A / "objek")]
import kit  # noqa: E402

DAFTAR = {}  # nama -> (kategori, modul)
for kategori, modul, nama in (
    ("kendaraan", "mobil", "mobil_city mobil_mpv mobil_sedan mobil_taksi mobil_polisi mobil_suv"),
    ("kendaraan", "van", "angkot ambulans mobil_pikap truk_boks"),
    ("kendaraan", "truk", "truk_kontainer"),
    ("kendaraan", "bus", "bus_kota bus_gandeng krl mrt"),
    ("kendaraan", "motor", "motor_matik motor_bebek motor_sport"),
    ("kendaraan", "sepeda", "sepeda becak"),
    ("kendaraan", "bajaj", "bajaj"),
    ("pelabuhan", "truk", "kontainer kontainer_20"),
    ("gedung", "gedung", "menara_kaca menara_setback gedung_kantor apartemen rusun hotel"),
    ("gedung", "niaga", "mal ruko gedung_parkir minimarket spbu pasar gudang"),
    ("gedung", "umum", "masjid gereja sekolah rumah_sakit gedung_kolonial stasiun balai_desa pos_ronda"),
    ("rumah", "rumah", "rumah_minimalis rumah_tipe36 rumah_kampung rumah_joglo rumah_panggung"),
    ("jalan", "jalanan", "jalan_kota persimpangan bundaran trotoar jalan_desa jembatan jpo rel_perlintasan jalan_lurus pertigaan tikungan rel_lurus jalur_layang"),
    ("perabot", "perabot", "lampu_lalin lampu_jalan halte rambu bangku tempat_sampah tiang_listrik papan_iklan hidran gerobak warung gapura"),
    ("alam", "alam", "pohon_peneduh kelapa palem_raja pisang bambu sawah gubuk lumbung jembatan_bambu sumur orang_sawah"),
    ("pelabuhan", "armada", "kapal_kontainer kapal_feri kapal_tunda perahu_nelayan pinisi"),
    ("pelabuhan", "alat_berat", "derek_sts derek_rtg reach_stacker forklift mercusuar dermaga"),
    ("alam", "alat_berat", "traktor_tangan"),
    ("orang", "warga", "pejalan pengendara pengemudi"),
    ("alam", "warga", "kerbau"),
):
    for n in nama.split():
        DAFTAR[n] = (kategori, modul)


def utama(argv):
    tingkat = [0, 1, 2]
    out_dir = "glb_v2"  # glb/ adalah versi lama yang dibekukan
    if "--tingkat" in argv:
        i = argv.index("--tingkat")
        tingkat = [int(x) for x in argv[i + 1].split(",")]
        del argv[i:i + 2]
    if "--out" in argv:
        i = argv.index("--out")
        out_dir = argv[i + 1]
        del argv[i:i + 2]
    kit.AKTIF["out"] = out_dir
    pilihan = list(DAFTAR) if argv == ["semua"] else argv
    gagal = 0
    for n in pilihan:
        kategori, modul = DAFTAR[n]
        for t in tingkat:
            t0 = time.time()
            try:
                kit.bersih()
                kit.AKTIF["t"] = t
                kit.AKTIF["out"] = out_dir
                f = getattr(importlib.import_module(modul), n)
                f(t)
                r = kit.simpan(kategori, n, t)
                (A / out_dir / "info").mkdir(parents=True, exist_ok=True)
                (A / out_dir / "info" / f"{n}_{r['tingkat']}.json").write_text(json.dumps(r, ensure_ascii=False), "utf-8")
                print(f"[KOTA] {n:18s} {r['tingkat']:9s} {r['segitiga']:7d} tri {r['mesh']:3d} mesh {r['kb']:6d} KB  ukuran {r['ukuran']}  min_z {r['min'][2]}  {time.time() - t0:.1f}s", flush=True)
            except Exception:
                gagal += 1
                print(f"[KOTA] GAGAL {n} {t}\n{traceback.format_exc()}", flush=True)
    sys.exit(1 if gagal else 0)


if __name__ == "__main__":
    utama(sys.argv[sys.argv.index("--") + 1:])
