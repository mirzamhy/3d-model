"""temu.py: sinar foto A dipertemukan dengan garis di foto B (dua sisi mobil dianggap simetris)."""
import sys,os;sys.path.insert(0,os.path.dirname(__file__))
import numpy as np,json
from pathlib import Path
KAM=json.load(open(Path(__file__).parent.parent/'data'/'kamera.json'))['kamera']
for v in KAM.values():
    for k in ('pp','pos','R'):v[k]=np.array(v[k])
def proy(k,P):
    v=KAM[k];P=np.atleast_2d(P);q=(np.c_[P[:,0],-P[:,1],P[:,2]]-v['pos'])@v['R'].T;return v['pp']+v['f']*q[:,:2]/q[:,2:]
def sinar(k,uv):
    v=KAM[k];uv=np.atleast_2d(np.array(uv,float));d=np.c_[(uv-v['pp'])/v['f'],np.ones(len(uv))]@v['R'];o=v['pos'];return np.array([o[0],-o[1],o[2]]),d*[1,-1,1]
def pl(s):return np.array([[float(a) for a in p.split(',')] for p in s.split()])
def jarak(q,P):
    a,b=P[:-1],P[1:];ab=b-a;t=np.clip(((q[:,None]-a)*ab).sum(2)/(ab**2).sum(1),0,1);return np.linalg.norm(q[:,None]-(a+ab*t[...,None]),axis=2).min(1)
def temu(A,uv,B,L,s0,s1,cermin=True,n=1500):
    """cermin: titik di A ada di sisi lain dari yang tampak di B."""
    o,d=sinar(A,uv);H=[]
    for e in d:
        s=np.linspace(s0,s1,n);t=(s-o[1])/e[1];P=o+e*t[:,None];Q=P*[-1,1,1] if cermin else P;j=jarak(proy(B,Q),L);m=[i for i in range(1,n-1) if j[i]<=j[i-1] and j[i]<=j[i+1] and j[i]<4];H.append([(np.round(np.r_[abs(P[i,0]),P[i,1:]],3).tolist(),round(float(j[i]),1)) for i in m])
    return H
