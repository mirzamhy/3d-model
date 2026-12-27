"""tumpuk.py folder keluar.jpg foto x0 y0 x1 y1 skala garis1,garis2 : jejak (kuning) dan proyeksi garis 3D (cyan) di atas foto."""
import sys,json,numpy as np,os
from PIL import Image,ImageDraw
H=os.path.dirname(os.path.abspath(__file__))+'/../data/';S,o,f=sys.argv[1:4];x0,y0,x1,y1=map(int,sys.argv[4:8]);k=float(sys.argv[8]);G=sys.argv[9].split(',') if len(sys.argv)>9 and sys.argv[9]!='-' else None
K=json.load(open(H+'kamera2.json'))['kamera'][f];C=json.load(open(H+'garis.json'));J=json.load(open(H+'jejak.json'))
def pr(P):
    q=(np.array(P)*[1,-1,1]-np.array(K['pos']))@np.array(K['R']).T;h=q[:,:2]/q[:,2:];return np.array(K['pp'])+K['f']*h*(1+K['k1']*(h**2).sum(1))[:,None],q[:,2]
im=Image.open(f'{S}/{f}.png').convert('RGB').crop((x0,y0,x1,y1)).resize((round((x1-x0)*k),round((y1-y0)*k)),3);d=ImageDraw.Draw(im);t=lambda P:[tuple((np.array(p)-[x0,y0])*k) for p in P]
for n in (G or C):
    if n in C:
        for sg in(1,-1):u,z=pr(np.array(C[n]['P'])*[sg,1,1]);d.line(t(u),fill=(0,230,255) if sg>0 else (0,255,90),width=1)
    for g,L in J.get(n,{}).items():
        if g[:2]==f:d.line(t(L),fill=(255,230,0),width=1);d.text(t(L)[len(L)//2],n,fill=(255,80,255))
im.save(o,quality=90);print(im.size)
