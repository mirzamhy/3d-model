#!/bin/bash
# kb.sh -> bangun kabin saja dan simpan ke br/kabin.blend
cd "$(dirname "$0")"; ./coba.sh --bagian ${1:-jok,konsol,dasbor,setir,kabin} --simpan C:/Users/mirza/AppData/Local/Temp/claude/s/854568510805/scratchpad/br/kabin.blend </dev/null | grep "LAMA\|waktu\|UKURAN\|rror\|line"
