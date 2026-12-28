"""kisi.py keluar.jpg foto x y lebar tinggi skala [gamma] : potongan foto dengan kisi 100 piksel foto (skala 2560), label di tepi."""
import sys; from PIL import Image, ImageDraw
S='C:/Users/mirza/AppData/Local/Temp/claude/s/800474722500/scratchpad/f296/'; o,f=sys.argv[1:3]; x,y,w,h=map(int,sys.argv[3:7]); s=float(sys.argv[7]); g=float(sys.argv[8]) if len(sys.argv)>8 else .7
c=Image.open(S+f'l/{f}.png').convert('RGB').crop((x,y,x+w,y+h)).resize((int(w*s),int(h*s)),3).point(lambda v:int(255*(v/255)**g)); d=ImageDraw.Draw(c,'RGBA')
for u in range((x+99)//100*100,x+w,100): d.line([((u-x)*s,0),((u-x)*s,h*s)],fill=(0,255,255,95)); d.text(((u-x)*s+2,2),str(u),fill=(255,255,0,255)); d.text(((u-x)*s+2,h*s-13),str(u),fill=(255,255,0,255))
for v in range((y+99)//100*100,y+h,100): d.line([(0,(v-y)*s),(w*s,(v-y)*s)],fill=(0,255,255,95)); d.text((2,(v-y)*s+1),str(v),fill=(255,255,0,255)); d.text((w*s-30,(v-y)*s+1),str(v),fill=(255,255,0,255))
c.save(S+o,quality=90); print(c.size)
