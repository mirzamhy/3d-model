#!/bin/bash
# cocok.sh LEBAR "F7:x0/y0/x1/y1;F2" [arg bangun] -> bangun, render dari kamera foto, lalu tumpuk ke foto: $S/b_<foto>.jpg. Berhenti kalau bangun gagal.
cd "$(dirname "$0")"; W=$1; L=$2; shift 2; S=${S:-C:/Users/mirza/AppData/Local/Temp/claude/s/854568510805/scratchpad/hv}
rm -f $(for f in ${L//;/ }; do n=${f%%:*}; echo renders/cocok_$n.png renders/cocok_${n}_p.png; done)
rm -f "$S"/b_F*.jpg "$S"/b_G*.jpg "$S"/b_K*.jpg
./coba.sh --bagian ${B:-semua} --utuh --simpan $S/p1.blend --cocok "$L" --sampel ${N:-8} "$@" | grep -v "DURI\|sebaran\|divide\|zz = "
for f in ${L//;/ }; do n=${f%%:*}; p=${f#*:}; [ "$p" = "$f" ] && p=-; python ukur/banding.py $S/b_$n.jpg $S/l $n $p $W || exit 1; done
