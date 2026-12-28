#!/bin/bash
# cek_siluet.sh <bagian bangun> <depan|belakang> : bangun bagian itu saja lalu ukur selisih siluet
cd "$(dirname "$0")/.."; F="${F:-/c/Users/mirza/AppData/Local/Temp/claude/s/854568510805/scratchpad/av}"; ./coba.sh --bagian $1 --titik "$(cygpath -m "$F")/titik.npz" && python ukur/siluet.py "$F/titik.npz" "$F" $2
