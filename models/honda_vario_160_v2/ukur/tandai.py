"""Gambar titik terukur di atas foto: tandai.py V out x0 y0 x1 y1 skala"""
import sys, geo; from PIL import Image, ImageDraw
F={'A':'click160_abs_2022.jpg','B':'click160_std_2022.jpg','C':'vario_abs_01.jpg'}
v,out=sys.argv[1:3]; b=list(map(int,sys.argv[3:7])); s=float(sys.argv[7])
a=Image.open(geo.AKAR/'../honda_vario_160/refs/photos'/F[v]).convert('RGB').crop(b); a=a.resize((int(a.width*s),int(a.height*s))); d=ImageDraw.Draw(a)
H=('spion_luar','spion_dalam','spion_kaki','gagang_ujung','tuas_ujung','btk_ujung','btk_dalam','sp_ujung','sp_blk','sp_bahu','sp_kaki','sp_takik')
for n,X in geo.T.items():
    u,w=geo.proy(X,v,n in H); x,y=(u-b[0])*s,(w-b[1])*s; d.ellipse((x-3,y-3,x+3,y+3),fill=(255,0,60)); d.text((x+5,y-5),n,fill=(0,120,255))
a.save(out,quality=88)
