#!/bin/bash
# lihat.sh 'foto:x0/y0/x1/y1;...' [sampel] [argumen lain] -> render dari kamera foto lalu sandingkan (F = folder foto)
cd "$(dirname "$0")"; F="${F:-/c/Users/mirza/AppData/Local/Temp/claude/s/854568510805/scratchpad/br/l}"; rm -f renders/cocok_*; ./coba.sh --cocok "$1" --sampel ${2:-12} ${@:3} || exit 1
IFS=';'; for w in $1; do n=${w%%:*}; p=-; [[ $w == *:* ]] && p=${w#*:}; python ukur/banding.py "$F/r_$n.jpg" "$F" $n $p ${L:-800} || exit 1; done
