#!/bin/bash
# ./intip.sh <folder keluar>   bentuk mentah: badan, kepala, kaki
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
python bentuk_dasar.py "$1/h.npz" .0045 kepala && python bentuk_dasar.py "$1/b.npz" .012
for m in "b badan" "b kaki" "h kepala"; do set -- "$1" $m
"$B" --factory-startup -b --python intip_bl.py -- "$1/$2.npz" "$1/$3.png" $3 2>&1 | grep -E "rror|line" & done; wait
true
