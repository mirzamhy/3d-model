"""foto | render | campuran. Pakai: tumpuk.py A keluaran [x0 y0 x1 y1 skala]"""
import sys,math; from PIL import Image, ImageOps; import numpy as np
from pathlib import Path
H=Path(__file__).resolve().parent; v,out=sys.argv[1:3]
f={'A':'click160_abs_2022.jpg','B':'click160_std_2022.jpg','C':'vario_abs_01.jpg'}[v]
ft=Image.open(H/'../../honda_vario_160/refs/photos'/f).convert('RGB'); r=Image.open(H/f'../renders/cocok_{v}.png').convert('RGBA')
if v in 'BC': r=ImageOps.mirror(r)
bg=Image.new('RGBA',r.size,(120,150,180,255)); bg.alpha_composite(r)
a=np.asarray(ft).astype(float); b=np.asarray(r).astype(float); al=b[...,3:]/255
m=a*(1-al*.5)+b[...,:3]*al*.5
e=al[...,0]>.5; ed=np.zeros_like(e); ed[1:]|=e[1:]!=e[:-1]; ed[:,1:]|=e[:,1:]!=e[:,:-1]; m[ed]=(255,0,60)
box=tuple(map(int,sys.argv[3:7])) if len(sys.argv)>6 else (0,0,*ft.size); s=float(sys.argv[7]) if len(sys.argv)>7 else .8
ims=[i.crop(box).resize((int((box[2]-box[0])*s),int((box[3]-box[1])*s)),Image.LANCZOS) for i in (ft,bg.convert('RGB'),Image.fromarray(m.astype('uint8')))]
ims=[ims[i] for i in map(int,(sys.argv[8] if len(sys.argv)>8 else '012'))]
o=Image.new('RGB',(sum(i.width for i in ims),ims[0].height)); x=0
for i in ims: o.paste(i,(x,0)); x+=i.width
o.save(out,quality=88)
