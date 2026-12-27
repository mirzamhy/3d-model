"""Kalibrasi 12 kamera foto asli; mobil simetris, jarak sumbu 2,610 m. python ba.py [lebar_hub] [info.json]"""
import numpy as np,json,sys,os
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rt
from titik import A
HERE=os.path.dirname(os.path.abspath(__file__));INF=json.load(open(sys.argv[1]))
WB=2.610;F=sorted(A);nm=lambda n:(n[:-2],-1 if n[-1]=='L' else 1) if n[-2:] in('_L','_R') else (n,0)
K=sorted({nm(n)[0] for d in A.values() for n in d});ix={k:i for i,k in enumerate(K)}
obs=[(i,ix[nm(n)[0]],nm(n)[1],u,n) for i,k in enumerate(F) for n,u in A[k].items()]
I,J,Sg=(np.array([o[j] for o in obs]) for j in range(3));U=np.array([o[3] for o in obs],float)
g=dict(hubF=(.84,0,.33),hubR=(.84,WB,.33),pBt=(.80,1.586,1.098),pBb=(.86,1.52,.384),pAt=(.79,.518,1.087),dloR=(.72,2.71,1.17),pCt=(.76,2.575,1.13),tlF=(.78,3.01,1.02),wsT=(.58,.97,1.45),hoC=(.76,.218,1.0),hoK=(.72,.346,1.087),lpT=(.78,-.27,.96),lpS=(.8,-.3,.8),spA=(.85,-.35,.72),kM=(.58,-.82,.68),kpC=(.6,-.73,.84),emF=(0,-.93,.72),tow=(.5,-.9,.5),rsF=(.42,-.86,.7),pul=(.32,-.92,.42),chF=(.72,-.8,.35),emR=(0,3.42,.95),tlB=(.56,3.33,.85),rgC=(.58,3.1,1.1),spC=(.52,2.6,1.5),spB=(.6,3.,1.27),hrv=(.5,3.4,.65),rsR=(.5,3.4,.65),chR=(.66,3.35,.35),smT=(.76,3.2,.85),smB=(.85,2.9,.74),bcF=(.85,2.99,.437),hdR=(.84,1.53,1.),hdF=(.84,1.275,1.),antT=(0,2.43,1.53),fdB=(.76,2.95,1.1),fdD=(.83,2.65,.93))
X0=np.array([g[k] for k in K],float)
# az: 0 depan, 90 kiri, 180 belakang, -90 kanan
az=dict(F1=33,F2=145,F3=-45,F4=130,F5=48,F6=0,F7=-158,F8=-158,F9=155,G1=142,G2=30,F0=-90);BS=('F1','F2','F3','F4','F5');D0=dict(F1=5,F2=5,F3=7,F4=7,F5=7,F6=2.5,F7=2.8,F8=2.8,F9=2.8,G1=2.8,G2=2.8,F0=12);f0=dict(F1=3000,F2=3000,F3=4000,F4=4000,F5=4000,F6=2000,F7=2000,F8=1000,F9=1000,G1=1000,G2=1000,F0=4000)
nF=len(F);PP=np.array([INF[k]['pp'] for k in F])
def look(k):
    a=np.radians(az[k]);d=D0[k];C=np.array([-np.sin(a)*(d+1),-1.2+np.cos(a)*(d+1.5),1.55]);z=np.array([0,-1.2,.7])-C;z/=np.linalg.norm(z);x=np.cross(z,[0,0,1.]);x/=np.linalg.norm(x);return np.r_[Rt.from_matrix(np.array([x,np.cross(z,x),z])).as_rotvec(),C]
c0=np.concatenate([look(k) for k in F]);lf0=np.log([f0[k] for k in F])
nK=len(K);SP=np.array([200. if k in BS else 60. if k=='F0' else 15. for k in F])
def un(p):
    c=p[:6*nF].reshape(nF,6);X=p[6*nF:6*nF+3*nK].reshape(-1,3);q=p[6*nF+3*nK:];return c,X,np.exp(q[:nF]),PP+q[nF:3*nF].reshape(nF,2)*100,q[3*nF:4*nF]
def rr(p):
    c,X,f,pp,k1=un(p);R=Rt.from_rotvec(c[:,:3]).as_matrix();P=np.stack([X[J,0]*Sg,-X[J,1],X[J,2]],1);q=np.einsum('nij,nj->ni',R[I],P-c[I,3:]);h=q[:,:2]/q[:,2:];r2=(h**2).sum(1)
    return pp[I]+f[I,None]*h*(1+k1[I]*r2)[:,None]-U
SC=np.array([.45 if k in BS+('F6','F7') else .8 for k in F])[I]
def res(p,fs=1):
    c,X,f,pp,k1=un(p);h,b=X[ix['hubF']],X[ix['hubR']];q=p[6*nF+3*nK:]
    return np.concatenate([(rr(p)*SC[:,None]).ravel(),[h[1]*3000,(b[1]-WB)*3000,(h[2]-.330)*600,(b[2]-.330)*600,(h[0]-b[0])*300,X[ix['emF'],0]*3000,X[ix['emR'],0]*3000],q[nF:3*nF]*100/np.repeat(SP,2)*2,k1*40,np.array([q[F.index(a)]-q[F.index(b)]-c_ for a,b,c_ in (('F8','F9',0),('F9','G1',0),('G1','G2',0),('F6','F7',0),('F6','G2',np.log(2)))])*40])
p=np.concatenate([c0,X0.ravel(),lf0,np.zeros(3*nF)])
# tahap: kamera dulu, lalu semua
m=np.r_[np.ones(6*nF,bool),np.zeros(3*nK,bool),np.ones(nF,bool),np.zeros(3*nF,bool)]
def part(q):r=p.copy();r[m]=q;return res(r)
s=least_squares(part,p[m],loss='soft_l1',f_scale=20,x_scale='jac',max_nfev=200);p[m]=s.x
for fs in (15,4,1.5):p=least_squares(res,p,loss='soft_l1',f_scale=fs,x_scale='jac',max_nfev=150).x
c,X,f,pp,k1=un(p);e=rr(p);r=np.linalg.norm(e,axis=1)
np.save(sys.argv[1]+'.p.npy',p)
print('median %.2f rata %.2f'%(np.median(r),r.mean()))
for i,k in enumerate(F):print(k,'cam',c[i,3:].round(2)*[1,-1,1],'f %.0f pp %s k1 %.3f'%(f[i],(pp[i]-PP[i]).round(0),k1[i]),'sisa %.2f'%r[I==i].mean())
for k in K:print(k,np.round(X[ix[k]],3).tolist(),'%.1f/%d'%(r[J==ix[k]].mean(),(J==ix[k]).sum()),end=' | ')
print()
for o in np.argsort(-r*SC)[:26]:print(F[I[o]],obs[o][4],e[o].round(1),end='; ')
json.dump(dict(kamera={k:dict(f=f[i],pp=pp[i].tolist(),k1=k1[i],pos=c[i,3:].tolist(),R=Rt.from_rotvec(c[i,:3]).as_matrix().tolist(),ukuran=INF[k]['ukuran']) for i,k in enumerate(F)},X={k:X[ix[k]].tolist() for k in K}),open(HERE+'/../data/kamera.json','w'))
