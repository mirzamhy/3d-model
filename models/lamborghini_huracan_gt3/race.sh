#!/bin/bash
# race.sh : bangun kulit renggang lalu buat versi balap
cd "$(dirname "$0")"; export KERJA=$TEMP/huracan_renggang.blend; HURACAN_H=.055 TG=1500 T=300 ./bikin.sh || exit 1
./tunggu.sh 900 1500 && timeout -k 2 280 "/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" --factory-startup -b --python-exit-code 1 --python ringan.py -- "$(cygpath -m "$KERJA")" "$(cygpath -m "$PWD")/lamborghini_huracan_gt3_balap.glb" </dev/null 2>&1 | grep "RINGAN\|LAPIS\|Error\|File" | cut -c1-200
