#!/bin/bash
# penuh.sh [1 2 3] -> bangun bagian yang diminta secara paralel (1 bodi, 2 lampu+roda+kolong, 3 kabin) ke br/p1..p3.blend; gabung dengan satu.sh
cd "$(dirname "$0")"; F=C:/Users/mirza/AppData/Local/Temp/claude/s/854568510805/scratchpad/br
P1=pintu,spatbor,samping,atap,kap,kaca,cowl,bumper,bagasi,kacab,bumperb,pelindung,spoiler,jendela,gagang,bensin,spion,antena,ambang; P2=gril,lampu,lampu_b,roda,kolong; P3=dasbor,setir,konsol,jok,kabin
for i in ${@:-1 2 3}; do v=P$i; (T=${T:-115} ./coba.sh --utuh --bagian ${!v} --simpan $F/p$i.blend </dev/null > $F/p$i.txt; echo "== $i"; grep "Error\|error\|waktu\|LAMA\|UKURAN\|wiper" $F/p$i.txt) & done; wait
