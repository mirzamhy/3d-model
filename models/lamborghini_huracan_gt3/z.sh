#!/bin/bash
# z.sh "tampilan,tampilan" keluar.jpg [argumen lain] : lembar render cepat
cd "$(dirname "$0")"; n=$1; o=$2; shift 2; MB=${MB:-2500} ./c.sh --dari "$(cygpath -m "${KERJA:-$TEMP/huracan_kerja.blend}")" --pandang $n --sampel ${N:-8} --awalan z_ --res ${RES:-1000x560} "$@" > /tmp/huracan_z_$$.txt; grep -v "Not freed\|Read blend\|[0-9] *s$\|JAUH\|alir\|DURI" /tmp/huracan_z_$$.txt; grep "GALAT\|^waktu\|^render" /tmp/huracan_z_$$.txt | tr '\n' ' '; grep -q "Error: script\|Traceback" /tmp/huracan_z_$$.txt && exit 1
python - "$n" "$o" ${KOL:-1} <<'P'
import sys; from PIL import Image
n, o, k = sys.argv[1].split(','), sys.argv[2], int(sys.argv[3]); a = [Image.open(f'renders/z_{x}.png').convert('RGB') for x in n]; w, h = a[0].size; O = Image.new('RGB', (w*k, h*((len(a)+k-1)//k)))
for i, x in enumerate(a): O.paste(x, (w*(i % k), h*(i//k)))
O.save('C:/Users/mirza/AppData/Local/Temp/claude/s/763344579194/scratchpad/huracan/'+o, quality=88)
P
