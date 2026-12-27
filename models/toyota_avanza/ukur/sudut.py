"""sudut.py <folder foto>: penampang sudut bumper belakang per ketinggian dari garis singgung siluet foto putar (fungsi penyangga h(teta))."""
import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));os.chdir(sys.argv[1])
from kam import *
from scipy.interpolate import CubicSpline,UnivariateSpline
def topeng(k):
    a=np.asarray(Image.open(k+'.png').convert('RGBA')).astype(int);al=a[...,3];return (al>127) if al.min()<100 else (a[...,:3].min(2)<238)
ZZ=np.arange(.42,1.001,.04);H={}
for k,sg,p0 in(('e09',-1,(.85,3.1)),('e09',1,(.85,3.1)),('e08',1,(.84,3.33)),('e07',1,(.80,3.45)),('e06',1,(.77,3.51)),('e05',-1,(.68,3.55))):
    m=topeng(k);o=D[k]['pos'];o=np.array([o[0],-o[1]])
    for z in ZZ:
        p=np.array([p0[0]*sg,p0[1]])
        for _ in range(6):
            u,v=proy(k,[[*p,z]])[0];row=np.where(m[int(round(v))])[0];kn=u>proy(k,[[0,1.375,z]])[0,0];uf=row.max()+1 if kn else row.min()
            O,dd=sinar(k,[(uf,v)]);dd=dd[0,:2]/np.linalg.norm(dd[0,:2]);n=np.array([dd[1],-dd[0]]);n=n if n@np.array([sg,1.])>0 else -n;h=n@o
            p=p+n*(h-n@p)
        H.setdefault((k,sg),[]).append((np.degrees(np.arctan2(n[1],n[0]*sg)),h))
R={k:np.array(v) for k,v in H.items()};A=np.stack([(R['e09',-1]+R['e09',1])/2,R['e08',1],R['e07',1],R['e06',1],R['e05',-1]],1)
hs=np.stack([UnivariateSpline(ZZ,A[:,j,1],s=len(ZZ)*.004**2)(ZZ) for j in range(5)],1)
for i,z in enumerate(ZZ):
    t=np.radians(np.r_[A[i,:,0],90]);h=np.r_[hs[i],np.interp(z,[.42,.6,.7,.8,.9,1.0],[3.603,3.612,3.604,3.606,3.611,3.600])]
    def titik(a,b):
        M=np.array([[np.cos(t[a]),np.sin(t[a])],[np.cos(t[b]),np.sin(t[b])]]);return np.linalg.solve(M,[h[a],h[b]])
    print(f'{z:.2f} h',np.round(h,3).tolist(),'potong',[tuple(float(c) for c in np.round(titik(a,a+1),3)) for a in range(5)])
