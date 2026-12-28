#!/bin/bash
# c.sh <argumen bangun.py> : jalankan Blender dan saring keluarannya
cd "$(dirname "$0")"; ./tunggu.sh ${TG:-90} ${MB:-1500} || exit 3; timeout -k 2 ${T:-110} "/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" --factory-startup -b --python-exit-code 1 --python bangun.py -- "$@" 2>&1 </dev/null | grep -v "^Fra\|^$\|Saved\|OptiX\|quit\|^Blender\|INFO\|WARNING" | cut -c1-330 | tail -400
