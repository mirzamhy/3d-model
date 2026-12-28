#!/bin/bash
# ./intip.sh <folder keluar>   bentuk mentah: badan, kepala, kaki
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
python bentuk_dasar.py "$1/b.npz" .010 && python bentuk_dasar.py "$1/h.npz" .004 kepala
"$B" --factory-startup -b --python intip_bl.py -- "$1/b.npz" "$1/badan.png" badan 2>&1 | grep -E "rror|line"
"$B" --factory-startup -b --python intip_bl.py -- "$1/b.npz" "$1/kaki.png" kaki 2>&1 | grep -E "rror|line"
"$B" --factory-startup -b --python intip_bl.py -- "$1/h.npz" "$1/kepala.png" kepala 2>&1 | grep -E "rror|line"
true
