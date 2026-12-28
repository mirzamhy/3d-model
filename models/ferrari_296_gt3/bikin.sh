#!/bin/bash
# bikin.sh : bangun sekali dan simpan .blend kerja di folder sementara; render memakai file itu lewat z.sh / k.sh
cd "$(dirname "$0")"; W=${KERJA:-$TEMP/f296_kerja.blend}; ./c.sh --simpan "$(cygpath -m "$W")" "$@" | grep "GALAT\|LEWATI\|Error\|UKURAN\|^waktu\|corak d\|lampu bawah"
