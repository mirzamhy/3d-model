#!/bin/bash
# z.sh "<argumen>" -> zebra dua sudut, digabung renders/k.jpg
cd "$(dirname "$0")"; rm -f renders/k.jpg renders/z_*.png; ./coba.sh --pandang ${V:-hero_kiri,belakang34} --zebra --sampel 6 --res 900x560 --awalan z_ "$@" | tail -${N:-3}; IFS=,; set -- ${V:-hero_kiri,belakang34}; python kolase.py renders/k.jpg ${W:-1100} "renders/z_$1.png" ${2:+"renders/z_$2.png"}
