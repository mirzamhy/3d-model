#!/bin/bash
# b.sh <argumen dari_blend.py> -> render/ekspor dari hasil bangun tersimpan (BL = berkas .blend)
cd "$(dirname "$0")"; timeout -k 2 ${T:-100} "/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" --factory-startup -b "${BL:-C:/Users/mirza/AppData/Local/Temp/claude/s/854568510805/scratchpad/av/avanza.blend}" --python-exit-code 1 --python dari_blend.py -- "$@" 2>&1 </dev/null | grep -v "^Fra\|^$\|Saved\|OptiX\|quit\|^Blender\|INFO\|WARNING\|Read blend" | cut -c1-330 | tail -40
