#!/bin/bash
# penuh.sh -> bangun mobil lengkap dan simpan ke pj/pajero.blend (lebih dari 100 detik; jalankan di latar)
cd "$(dirname "$0")"; F=C:/Users/mirza/AppData/Local/Temp/claude/s/854568510805/scratchpad/pj; T=420 ./coba.sh --simpan $F/pajero.blend --titik $F/titik.npz "$@" 2>&1 | cut -c1-3000; ls -la --time-sort $F/pajero.blend 2>/dev/null || ls -la $F/pajero.blend
