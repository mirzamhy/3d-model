"""siluet.py <titik.npz> <folder foto> <depan|belakang> [nama objek,..]: selisih siluet sudut foto vs model per ketinggian (mm, + = foto lebih keluar).
Garis singgung kamera di bidang datar z: arah normal (derajat dari samping ke ujung) dan jarak penyangga."""
import sys,os
from pathlib import Path
here=Path(__file__).resolve().parent;sys.path.insert(0,str(here));npz=str(Path(sys.argv[1]).resolve());os.chdir(sys.argv[2])
from kam import *
bg=sys.argv[3];M=np.load(npz);nm=sys.argv[4].split(',') if len(sys.argv)>4 else [k for k in M if k.startswith(('Bumper_Belakang','Pintu_Bagasi_K') if bg=='belakang' else ('Bumper_Depan',))]
V=np.vstack([M[k] for k in nm]);KM=['e05','e06','e07','e08','e09'] if bg=='belakang' else ['e01','e02','e03','e04','e05','e18']
ZZ=np.arange(.32,1.0,.04);ped=(.80,3.42) if bg=='belakang' else (.78,-.52)
def topeng(k):
    a=np.asarray(Image.open(k+'.png').convert('RGBA')).astype(int);al=a[...,3];return (al>127) if al.min()<100 else (a[...,:3].min(2)<238)
print('z   '+' '.join(f'{k+s:>13}' for k in KM for s in '-+'))
T={k:topeng(k) for k in KM};out=[]
for z in ZZ:
    b=[]
    for k in KM:
        m=T[k]
        for sg in(-1,1):
            P0=np.array([sg*ped[0],ped[1],z]);u,v=proy(k,P0)[0];iv=int(round(v));t='-'
            if 0<=iv<m.shape[0]:
                o=D[k]['pos'];o=np.array([o[0],-o[1]]);w=V[np.abs(V[:,2]-z)<.02]
                if len(w):
                    q=w[:,:2];kn=proy(k,np.c_[q,np.full(len(q),z)])[:,0];ki=proy(k,np.array([[0,1.375,z]]))[0,0];kanan=u>ki;im=kn.argmax() if kanan else kn.argmin();p=q[im]
                    row=np.where(m[iv])[0]
                    if len(row) and np.sign(p[0])==sg:
                        uf=row.max()+1 if kanan else row.min();Pp=np.array([p[0],p[1],z]);d1=proy(k,Pp)[0,0];r=p-o;n=np.array([r[1],-r[0]])/np.linalg.norm(r);e=proy(k,np.array([[*(p+n*.01),z]]))[0,0]-d1;dl=(uf-d1)/e*10;ang=np.degrees(np.arctan2(abs(n[1]),abs(n[0])));sgn=1 if (n*np.array([sg,1 if bg=='belakang' else -1])).sum()>0 else -1;t=f'{ang:3.0f}d{dl*sgn:+6.0f}'
            b.append(f'{t:>13}')
    print(f'{z:.2f}'+' '.join(b))
