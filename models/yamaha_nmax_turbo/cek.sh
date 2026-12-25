#!/bin/bash
# cek.sh -> pemeriksaan GLB berjalan bersamaan (melayang + putaran setang)
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"; S='INFO\|^Blender\|quit\|^$'
"$B" --factory-startup -b --python ukur/melayang.py -- yamaha_nmax_turbo.glb 2>&1 | grep -v "$S" | cut -c1-260 > renders/c_mel.txt &
"$B" --factory-startup -b --python ukur/periksa.py -- yamaha_nmax_turbo.glb 2>&1 | grep -v "$S" | cut -c1-1000 > renders/c_per.txt & wait; cat renders/c_mel.txt renders/c_per.txt
