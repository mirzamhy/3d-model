#!/bin/bash
# lb.sh <lebar> 'spek' -> render dari pajero.blend tersimpan (tanpa bangun ulang), sandingkan, gabung ke pj/k.jpg
cd "$(dirname "$0")"; F=/c/Users/mirza/AppData/Local/Temp/claude/s/854568510805/scratchpad/pj; w=$1; s="$2"; rm -f $F/k.jpg; IFS=';'; for q in $s; do n=${q%%:*}; rm -f renders/cocok_$n.png renders/cocok_${n}_p.png; done; unset IFS
./b.sh --cocok "$s" --sampel ${S:-8} | grep -v JAUH; IFS=';'; a=(); for q in $s; do n=${q%%:*}; p=-; [[ $q == *:* ]] && p=${q#*:}; python ukur/banding.py "$F/r_$n.jpg" "$F" $n $p ${L:-900} >/dev/null || exit 1; a+=("$(cygpath -w $F)/r_$n.jpg"); done; python kolase.py "$(cygpath -w $F)/k.jpg" $w "${a[@]}"
