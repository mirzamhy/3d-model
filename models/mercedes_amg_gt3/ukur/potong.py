"""potong.py: potongan foto (lihat POT di kurva.py) diperbesar dengan kisi angka 100 px untuk membaca jejak."""
import sys; from PIL import Image, ImageDraw, ImageFont
from kurva import POT
S='C:/Users/mirza/AppData/Local/Temp/claude/s/854568510805/scratchpad/amg/'; f=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',15)
for n in sys.argv[1:]:
    k,x,y,s,_=POT[n]; p=Image.open(S+f'l/{k}.png').convert('RGB'); w,h=1600,1000; p=p.crop((int(x),int(y),int(x+w/s),int(y+h/s))).resize((w,h),3).point(lambda v:int(255*(v/255)**.65)); d=ImageDraw.Draw(p)
    for a in range(0,w,100): d.line([(a,0),(a,h)],fill=(0,255,255) if a%500==0 else (0,120,140)); d.text((a+2,1),str(a),font=f,fill=(255,255,0),stroke_width=2,stroke_fill=(0,0,0))
    for a in range(0,h,100): d.line([(0,a),(w,a)],fill=(0,255,255) if a%500==0 else (0,120,140)); d.text((1,a+1),str(a),font=f,fill=(255,255,0),stroke_width=2,stroke_fill=(0,0,0))
    p.save(S+f'p_{n}.jpg',quality=90)
