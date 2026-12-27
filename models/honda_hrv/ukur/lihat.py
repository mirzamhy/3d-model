"""Potongan foto bergrid: python lihat.py folder keluar.png foto x0 y0 x1 y1 skala [grid]"""
import sys
from PIL import Image,ImageDraw
F,o,k,*a=sys.argv[1:];x0,y0,x1,y1,s=map(float,a[:5]);g=int(a[5]) if len(a)>5 else 50
i=Image.open(f'{F}/{k}.png').crop(tuple(map(int,(x0,y0,x1,y1))));i=i.resize((int(i.width*s),int(i.height*s)),Image.LANCZOS);d=ImageDraw.Draw(i)
import math
for x in range(math.ceil(x0/g)*g,int(x1),g):
    X=(x-x0)*s;d.line((X,0,X,i.height),fill=(0,255,255) if x%(g*2)==0 else (0,130,130),width=1);d.text((X+2,2),str(x),fill=(255,255,0))
for y in range(math.ceil(y0/g)*g,int(y1),g):
    Y=(y-y0)*s;d.line((0,Y,i.width,Y),fill=(0,255,255) if y%(g*2)==0 else (0,130,130),width=1);d.text((2,Y+1),str(y),fill=(255,255,0))
i.save(o)
