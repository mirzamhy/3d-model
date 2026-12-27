#!/bin/bash
# ./b.sh hero,kepala [opsi bangun.py]   render uji ke folder $K (bawaan: TEMP/beruang)
K=${K:-$TEMP/beruang}; mkdir -p "$K"
"/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" --factory-startup -b --python bangun.py -- --pandang "$1" --keluar "$K" "${@:2}" 2>&1 | grep -E "JADI|rakit|rror|Trace|File|line|GPU|segitiga|ekspor|bobot|klip|Heat|heat"
