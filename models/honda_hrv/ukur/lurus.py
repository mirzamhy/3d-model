"""Foto tanpa distorsi lensa -> hv/l/<foto>.png, dan data/kamera.json memakai kamera halus (k1 tetap disimpan untuk membaca piksel foto asli)."""
import json,numpy as np,os,shutil,sys
from PIL import Image
from scipy.ndimage import map_coordinates
S=sys.argv[1];H=os.path.dirname(os.path.abspath(__file__))+'/../data/';kab='kabin' in sys.argv;D=json.load(open(H+('kamera_akhir.json' if kab else 'kamera2.json')));os.makedirs(S+'/l',exist_ok=True)
for f,v in D['kamera'].items():
    if kab!=(f[0]=='K'): continue
    a=np.asarray(Image.open(f'{S}/{f}t.png' if kab else f'{S}/{f}.png').convert('RGB'));h,w=a.shape[:2];v['ukuran']=[w,h];y,x=np.mgrid[0:h,0:w].astype(np.float32);u=(x-v['pp'][0])/v['f'];q=(y-v['pp'][1])/v['f'];k=1+v['k1']*(u*u+q*q)
    X,Y=v['pp'][0]+v['f']*u*k,v['pp'][1]+v['f']*q*k;Image.fromarray(np.stack([map_coordinates(a[...,c],[Y,X],order=1,mode='nearest') for c in range(3)],2)).save(f'{S}/l/{f}.png')
kab or json.dump(D,open(H+'kamera_akhir.json','w'));print(sorted(D['X']))
