#!/bin/bash
# sb.sh foto|foto:x0/y0/x1/y1 bagian [arah] -> foto dan render disusun (atas-bawah bila arah=v)
cd "$(dirname "$0")"; rm -f renders/cocok_K*; ./coba.sh --cocok "$1" --sampel ${S:-12} --bagian $2 </dev/null | grep -v "JAUH\|DURI\|PIL"
python - "$1" "${3:-v}" ${L:-1200} <<'P'
import sys
from PIL import Image
n,_,p=sys.argv[1].partition(':');W=int(sys.argv[3]);B='C:/Users/mirza/AppData/Local/Temp/claude/s/854568510805/scratchpad/br/l/'
a=Image.open(B+n+'.png').convert('RGB');a=a.crop(tuple(map(int,p.split('/')))) if p else a;b=Image.open(f'renders/cocok_{n}{"_p" if p else ""}.png').convert('RGBA');w=Image.new('RGBA',b.size,'white');w.alpha_composite(b);h=a.height*W//a.width;v=sys.argv[2]=='v'
c=Image.new('RGB',(W,2*h) if v else (2*W,h));c.paste(a.resize((W,h)),(0,0));c.paste(w.convert('RGB').resize((W,h)),(0,h) if v else (W,0));c.save(B+'k.jpg',quality=90);print(c.size)
P
