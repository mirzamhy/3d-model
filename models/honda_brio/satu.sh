#!/bin/bash
# satu.sh [--utuh] [--ekspor] -> gabungkan p1..p3.blend ke br/brio.blend
cd "$(dirname "$0")"; F=C:/Users/mirza/AppData/Local/Temp/claude/s/854568510805/scratchpad/br
timeout -k 2 110 "/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" --factory-startup -b $F/p1.blend --python-exit-code 1 --python gabung.py -- $F/brio.blend $F/p2.blend $F/p3.blend --titik $F/t.npz "$@" 2>&1 </dev/null | grep -v "DURI\|^Fra\|^$\|Saved\|quit\|^Blender\|INFO\|Read blend" | cut -c1-2500 | tail -25
