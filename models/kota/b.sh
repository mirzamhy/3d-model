#!/bin/bash
# b.sh <objek...> [--tingkat 0,1,2] [-j 3] [--out glb_v2]: bangun paralel, tiap objek dibagi ke beberapa proses Blender
cd "$(dirname "$0")/../.."
J=3; T=0,1,2; O=glb_v2; N=()
while [ $# -gt 0 ]; do case "$1" in -j) J=$2; shift 2;; --tingkat) T=$2; shift 2;; --out) O=$2; shift 2;; *) N+=("$1"); shift;; esac; done
[ ${#N[@]} -lt $J ] && J=${#N[@]}
[ "${N[0]}" = semua ] && J=1
for ((k=0; k<J; k++)); do
  P=(); for ((i=k; i<${#N[@]}; i+=J)); do P+=("${N[$i]}"); done
  "/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup --python models/kota/bangun.py -- "${P[@]}" --tingkat $T --out $O 2>&1 | grep -aE "^\[KOTA\]|Error|error:|File \"|^    |Traceback" | grep -avE "INFO|Draco" &
done
wait
