#!/bin/bash
# dampingan.sh 'foto;foto:x0/y0/x1/y1' <bagian|-> -> foto dan render berdampingan (tanpa tumpukan garis), hasil pj/k.jpg; '-' = pakai pajero.blend
cd "$(dirname "$0")"; F=C:/Users/mirza/AppData/Local/Temp/claude/s/854568510805/scratchpad/pj; rm -f $F/k.jpg renders/cocok_K*; if [ "$2" = - ]; then ./b.sh --cocok "$1" --sampel ${S:-24}; else ./coba.sh --cocok "$1" --sampel ${S:-24} --bagian $2 </dev/null; fi | grep -v "JAUH\|DURI\|PIL"
python - "$1" $F ${L:-760} <<'P'
import sys
from PIL import Image
W=int(sys.argv[3]);o=[]
for q in sys.argv[1].split(';'):
    n,_,p=q.partition(':');a=Image.open(f'{sys.argv[2]}/{n}.png').convert('RGB');a=a.crop(tuple(map(int,p.split('/')))) if p else a;b=Image.open(f'renders/cocok_{n}{"_p" if p else ""}.png').convert('RGBA');w=Image.new('RGBA',b.size,'white');w.alpha_composite(b);h=int(a.height*W/a.width);o.append((a.resize((W,h)),w.convert('RGB').resize((W,h)),h))
c=Image.new('RGB',(W*2,sum(x[2] for x in o)));y=0
for a,b,h in o:c.paste(a,(0,y));c.paste(b,(W,y));y+=h
c.save(sys.argv[2]+'/k.jpg',quality=90);print(c.size)
P
