#!/bin/bash
# lk.sh <lebar> 'spek foto' [argumen] -> lihat.sh lalu gabung jadi br/k.jpg
cd "$(dirname "$0")"; F=/c/Users/mirza/AppData/Local/Temp/claude/s/854568510805/scratchpad/br/l; w=$1; s="$2"; shift 2; rm -f $F/k.jpg; ./lihat.sh "$s" ${S:-8} "$@" > .log 2>&1; r=$?; grep -v JAUH .log | tail -${N:-3}; grep -B6 "Error" .log | grep -v PIL | cut -c1-240; [ $r = 0 ] || exit 1; IFS=';'; a=(); for q in $s; do a+=("$(cygpath -w $F)/r_${q%%:*}.jpg"); done; python kolase.py "$(cygpath -w $F)/k.jpg" $w "${a[@]}"
