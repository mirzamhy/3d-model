#!/bin/bash
# Bangun ulang dari nol: ./semua.sh   (menimpa data/, textures/, dan kuda_perang.glb)
set -e
cd "$(dirname "$0")"
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
T=$(mktemp -d)
bl() { "$B" --factory-startup -b --python "$@" 2>&1 | grep -E "rror|muka|ekspor|bobot" || true; }
mkdir -p data textures
python bentuk_dasar.py "$T/rapat.npz" .008
bl retopo_bl.py -- "$(cygpath -m "$T")/rapat.npz" "$(cygpath -m "$T")/quad.npz" 46000
python rapikan.py "$T/quad.npz" data/badan.npz
python cek_mesh.py data/badan.npz
python kulit.py
bl uv_bl.py -- data/kulit.npz data/kulit_uv.npz
python tekstur_kulit.py 4096
python rambut.py
python tekstur_zirah.py
python zirah.py
bl bangun.py -- --ekspor
python cek_glb.py
