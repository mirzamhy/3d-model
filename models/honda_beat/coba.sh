#!/bin/bash
# coba.sh "<argumen bangun.py>"  -> ringkas keluaran
cd "$(dirname "$0")"; timeout 170 "/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" --factory-startup -b --python-exit-code 1 --python bangun.py -- "$@" 2>&1 | grep -v "^Fra\|^$\|Saved\|OptiX\|quit\|^Blender\|INFO" | grep -v "\^\^" | cut -c1-330 | grep -v "WARNING" | tail -40
