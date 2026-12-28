#!/bin/bash
# penuh.sh [1 2 3] -> bangun bagian yang diminta secara paralel (1 bodi, 2 lampu+roda+kolong, 3 kabin) ke br/p1..p3.blend; gabung dengan satu.sh
cd "$(dirname "$0")"; F=C:/Users/mirza/AppData/Local/Temp/claude/s/854568510805/scratchpad/hv
P1=pintu,spatbor,samping,kap,hidung,atap,spoiler,bumper,bumperb,bagasi,kaca,jendela,lengkung,ambang,bibir,dinding,mulut,buntut; P2=gril,lampu,lampub,roda,kolong; P3=dasbor,setir,konsol,jok,kabin
for i in ${@:-1 2 3}; do v=P$i; (T=${T:-115} ./coba.sh --utuh --bagian ${!v} --simpan $F/p$i.blend </dev/null > $F/p$i.txt; echo "== $i"; grep "Error\|error\|waktu\|GAGAL\|LAMA\|UKURAN\|wiper" $F/p$i.txt) & done; wait
