#!/bin/bash
# tunggu.sh [detik] [MB] : tunggu sampai RAM bebas cukup (laptop dipakai beberapa sesi). Kode 3 = belum cukup.
b=${2:-1500}; for i in $(seq 1 $(( ${1:-90}/3 ))); do m=$(awk '/MemFree/{print int($2/1024)}' /proc/meminfo); [ "$m" -ge "$b" ] && exit 0; sleep 3; done; echo "RAM bebas $m MB, butuh $b MB: ditunda"; exit 3
