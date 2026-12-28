#!/bin/bash
# k.sh "A3;B0" keluar.jpg [lebar] : render dari kamera foto lalu sandingkan dengan fotonya
cd "$(dirname "$0")"; MB=${MB:-2500} ./c.sh --dari "$(cygpath -m "${KERJA:-$TEMP/huracan_kerja.blend}")" --cocok "$1" --sampel ${N:-8} --awalan k_ | grep "Traceback"; python ukur/tindih.py "$2" k_ "${1//;/,}" ${3:-1000}
