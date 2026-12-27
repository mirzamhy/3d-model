#!/bin/bash
# cobapy.sh berkas.py -> jalankan potongan python di Blender dari folder ini
cd "$(dirname "$0")"; timeout -k 2 ${T:-100} "/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" --factory-startup -b --python-exit-code 1 --python "$1" 2>&1 </dev/null | grep -v "^$\|quit\|^Blender\|INFO" | cut -c1-700
