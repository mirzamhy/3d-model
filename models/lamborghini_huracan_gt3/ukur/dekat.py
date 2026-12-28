"""dekat.py keluar.jpg kolom ukuran "foto:x,s,z:jari" ... : potongan foto di sekitar titik 3D."""
import json, sys, numpy as np; from PIL import Image
S='C:/Users/mirza/AppData/Local/Temp/claude/s/763344579194/scratchpad/huracan/'; K=json.load(open('data/kamera.json'))['kamera']
def proy(f,P):
    k=K[f];p=np.array([P[0],-P[1],P[2]],float);q=np.array(k['R'])@(p-np.array(k['pos']));q=q/q[2];r=q[0]**2+q[1]**2;d=1+k['k1']*r;return k['f']*q[0]*d+k['pp'][0],k['f']*q[1]*d+k['pp'][1]
o,kol,s=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);L=sys.argv[4:];O=Image.new('RGB',(s*kol,s*((len(L)+kol-1)//kol)))
for i,w in enumerate(L):
    f,p,r=w.split(':');u,v=proy(f,[float(a) for a in p.split(',')]);r=float(r);c=Image.open(S+f'l/{f}.png').convert('RGB').crop((int(u-r),int(v-r),int(u+r),int(v+r))).resize((s,s),3).point(lambda a:int(255*(a/255)**.6));O.paste(c,(s*(i%kol),s*(i//kol)))
O.save(S+o,quality=90)
