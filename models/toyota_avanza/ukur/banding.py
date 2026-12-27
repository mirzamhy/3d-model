"""banding.py keluar.jpg foto_dir nama [x0/y0/x1/y1] [lebar] -> foto | render | selisih tepi. Render dari studio.cocokkan."""
import sys,numpy as np
from pathlib import Path
from PIL import Image,ImageFilter
o,fd,n=sys.argv[1:4];p=sys.argv[4] if len(sys.argv)>4 and sys.argv[4]!='-' else '';lb=int(sys.argv[5]) if len(sys.argv)>5 else 1000;aw=sys.argv[6] if len(sys.argv)>6 else ''
f=Image.open(Path(fd)/f'{n}.png').convert('RGBA');rd=Path(__file__).resolve().parent.parent/'renders'
W=dict(W5=(2422,1520),W6=(2422,1538),W13=(2422,1665),W3=(2422,1614)).get(n,(1211,908));f=f.crop((0,0,*W))
r=Image.open(rd/f'{aw}cocok_{n}{"_p" if p else ""}.png').convert('RGBA')
if p:f=f.crop(tuple(int(float(v)) for v in p.split('/')))
h=round(lb*f.height/f.width);f=f.resize((lb,h),3);r=r.resize((lb,h),3)
bg=lambda im,c=(245,245,245,255):Image.alpha_composite(Image.new('RGBA',im.size,c),im).convert('RGB')
a,b=bg(f),bg(r);e=np.array(b.convert('L').filter(ImageFilter.FIND_EDGES)).astype(int);m=e>34;c=np.array(a).copy();c[m]=[255,30,30]
tumpuk=h*3/lb<2.2
Z=Image.new('RGB',(lb,h*3) if tumpuk else (lb*3,h))
for i,q in enumerate((a,b,Image.fromarray(c))):Z.paste(q,(0,i*h) if tumpuk else (i*lb,0))
Z.save(o,quality=88)
