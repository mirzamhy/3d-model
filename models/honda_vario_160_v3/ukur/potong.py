"""Potongan foto berkisi untuk membaca koordinat piksel. Pakai: potong.py foto x0 y0 x1 y1 skala keluaran"""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps
f,x0,y0,x1,y1,s,out=sys.argv[1],*map(int,sys.argv[2:7]),sys.argv[7]
im=Image.open(f).convert('RGB').crop((x0,y0,x1,y1)).resize(((x1-x0)*s,(y1-y0)*s),Image.LANCZOS)
im=ImageOps.autocontrast(im,cutoff=0.5)
import numpy as np
a=(np.asarray(im)/255.)**0.65; im=Image.fromarray((a*255).astype('uint8'))
d=ImageDraw.Draw(im,'RGBA'); ft=ImageFont.truetype('arial.ttf',13)
st=20
for x in range((x0//st+1)*st,x1,st):
    m=x%100==0; d.line([((x-x0)*s,0),((x-x0)*s,im.height)],fill=(255,0,0,150 if m else 60),width=1)
    if x%40==0:
        for yy in (2,im.height//2): d.text(((x-x0)*s+2,yy),str(x),fill=(255,0,0,255),font=ft)
for y in range((y0//st+1)*st,y1,st):
    m=y%100==0; d.line([(0,(y-y0)*s),(im.width,(y-y0)*s)],fill=(0,90,255,150 if m else 60),width=1)
    if y%40==0:
        for xx in (2,im.width//2): d.text((xx,(y-y0)*s+1),str(y),fill=(0,70,255,255),font=ft)
im.save(out,quality=88)
