#!/bin/bash
# Bangun ulang: ./semua.sh [bentuk|bulu|ringan] [ukuran tekstur]   'bentuk' = dari nol, 'bulu' = tekstur dan bulu saja.
# Menimpa data/, textures/, dan beruang_v2.glb. 'ringan' hanya menyentuh beruang_v2_ringan.glb dan berkas *ringan.
set -e
cd "$(dirname "$0")"
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
T="$(cygpath -m "${TEMP:-/tmp}")/beruang2_mesh"; mkdir -p "$T" data textures
bl() { "$B" --factory-startup -b --python "$@" 2>&1 | grep -E "rror|line|muka|UV|^ekspor|^klip" || true; }
if [ "${1:-}" = ringan ]; then
  python tekstur_kulit.py 2048 ringan & python rambut.py ringan
  python ikat_bulu.py ringan; wait
  bl bangun.py -- --ringan --ekspor
  python ../kuda_perang/cek_glb.py beruang_v2_ringan.glb
  "$B" --factory-startup -b --python cek_jalan.py -- beruang_v2_ringan.glb 2>&1 | grep -E "^(Diam|Jalan|Mengaum|Berdiri|  )|rror"
  exit
fi
if [ "${1:-bentuk}" = bentuk ]; then
  python bentuk_dasar.py "$T/rapat.npz" .0075
  bl ../kuda_perang/retopo_bl.py -- "$T/rapat.npz" "$T/quad.npz" 29000
  python rapikan.py "$T/quad.npz" data/badan.npz
  python ../kuda_perang/cek_mesh.py data/badan.npz
  python kulit.py
  python uv_pulau.py data/kulit.npz data/uv.npy
  bl uv_bl.py -- data/kulit.npz data/kulit_uv.npz data/uv.npy
fi
python tekstur_kulit.py "${2:-2048}"
python rambut.py
python ikat_bulu.py
bl bangun.py -- --ekspor | grep -vi warning || true
python ../kuda_perang/cek_glb.py beruang_v2.glb
"$B" --factory-startup -b --python cek_jalan.py -- beruang_v2.glb 2>&1 | grep -E "^(Diam|Jalan|Mengaum|Berdiri|  )|rror"
echo SELESAI
