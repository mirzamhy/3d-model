"""Kalibrasi 10 kamera foto asli; mobil simetris, jarak sumbu 2,405 m. python ba.py [lebar_hub] [info.json]"""
import numpy as np,json,sys,os
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rt
from titik import A
HERE=os.path.dirname(os.path.abspath(__file__));INF=json.load(open(sys.argv[1]))
WB=2.405;F=sorted(A);nm=lambda n:(n[:-2],-1 if n[-1]=='L' else 1) if n[-2:] in('_L','_R') else (n,0)
K=sorted({nm(n)[0] for d in A.values() for n in d});ix={k:i for i,k in enumerate(K)}
obs=[(i,ix[nm(n)[0]],nm(n)[1],u,n) for i,k in enumerate(F) for n,u in A[k].items()]
I,J,Sg=(np.array([o[j] for o in obs]) for j in range(3));U=np.array([o[3] for o in obs],float)
g=dict(wsT=(.55,.95,1.36),hoC=(.65,.35,1.0),dloF=(.75,.4,.92),dloR=(.7,2.45,1.22),hFf=(.83,1.2,.85),hFr=(.83,1.45,.86),hRf=(.83,2.05,.9),hRr=(.83,2.25,.9),lpT=(.68,-.2,.9),smFt=(.75,-.25,.75),smFa=(.82,-.2,.63),hubF=(.8,0,.29),hubR=(.8,WB,.29),skT=(.82,.4,.33),dFb=(.82,.45,.3),fgT=(.68,-.55,.55),fgB=(.7,-.55,.3),bmB=(.8,-.35,.25),skR=(.82,2.0,.33),emF=(0,-.72,.68),lpI=(.45,-.65,.65),blT=(.4,-.75,.33),blB=(.5,-.7,.25),kL=(.42,-.68,.75),pAt=(.8,.5,.95),emR=(0,2.95,.85),tlI=(.47,2.95,.7),tlU=(.55,2.85,1.),gg=(.55,2.8,1.05),spB=(.6,2.65,1.2),tlF=(.72,2.65,.97),tlS=(.72,2.75,.75),pBt=(.78,1.45,1.),sr=(.38,3.0,.6),dk=(.38,3.,.45),smRa=(.8,2.65,.65),dRb=(.82,1.9,.33),pBb=(.83,1.45,.3))
X0=np.array([g[k] for k in K],float)
# az: 0 depan, 90 kiri, 180 belakang, -90 kanan
az=dict(F1=30,F2=-155,F3=33,F9=62,F0=-92,F4=150,F5=-150,F6=-30,F7=0,F8=180);D0=dict(F1=5,F2=5,F3=5,F9=5,F0=5,F4=3.5,F5=3.5,F6=3.5,F7=2.8,F8=2.8);f0=dict(F1=2600,F2=2600,F3=2600,F9=2000,F0=1900,F4=1000,F5=1000,F6=1000,F7=1100,F8=1100)
nF=len(F);PP=np.array([INF[k]['pp'] for k in F])
def look(k):
    a=np.radians(az[k]);d=D0[k];C=np.array([-np.sin(a)*(d+1),-1.2+np.cos(a)*(d+1.5),1.55]);z=np.array([0,-1.2,.7])-C;z/=np.linalg.norm(z);x=np.cross(z,[0,0,1.]);x/=np.linalg.norm(x);return np.r_[Rt.from_matrix(np.array([x,np.cross(z,x),z])).as_rotvec(),C]
c0=np.concatenate([look(k) for k in F]);lf0=np.log([f0[k] for k in F])
nK=len(K);SP=np.array([200. if k in('F1','F2','F3') else 25. for k in F])
def un(p):
    c=p[:6*nF].reshape(nF,6);X=p[6*nF:6*nF+3*nK].reshape(-1,3);q=p[6*nF+3*nK:];return c,X,np.exp(q[:nF]),PP+q[nF:3*nF].reshape(nF,2)*100,q[3*nF:4*nF]
def rr(p):
    c,X,f,pp,k1=un(p);R=Rt.from_rotvec(c[:,:3]).as_matrix();P=np.stack([X[J,0]*Sg,-X[J,1],X[J,2]],1);q=np.einsum('nij,nj->ni',R[I],P-c[I,3:]);h=q[:,:2]/q[:,2:];r2=(h**2).sum(1)
    return pp[I]+f[I,None]*h*(1+k1[I]*r2)[:,None]-U
SC=np.array([.5 if k in('F1','F2','F3') else .7 if k in('F9','F0') else 1. for k in F])[I]
def res(p,fs=1):
    c,X,f,pp,k1=un(p);h,b=X[ix['hubF']],X[ix['hubR']];q=p[6*nF+3*nK:]
    return np.concatenate([(rr(p)*SC[:,None]).ravel(),[h[1]*3000,(b[1]-WB)*3000,(h[2]-.287)*600,(b[2]-.287)*600,(h[0]-b[0])*300,X[ix['emF'],0]*3000,X[ix['emR'],0]*3000],q[nF:3*nF]*100/np.repeat(SP,2)*2,k1*40,(q[3]-q[4])*0+np.array([q[4]-q[5]])*30])
p=np.concatenate([c0,X0.ravel(),lf0,np.zeros(3*nF)])
# tahap: kamera dulu, lalu semua
m=np.r_[np.ones(6*nF,bool),np.zeros(3*nK,bool),np.ones(nF,bool),np.zeros(3*nF,bool)]
def part(q):r=p.copy();r[m]=q;return res(r)
s=least_squares(part,p[m],loss='soft_l1',f_scale=20,x_scale='jac',max_nfev=200);p[m]=s.x
for fs in (15,4,1.5):p=least_squares(res,p,loss='soft_l1',f_scale=fs,x_scale='jac',max_nfev=150).x
c,X,f,pp,k1=un(p);e=rr(p);r=np.linalg.norm(e,axis=1)
print('median %.2f rata %.2f'%(np.median(r),r.mean()))
for i,k in enumerate(F):print(k,'cam',c[i,3:].round(2)*[1,-1,1],'f %.0f pp %s k1 %.3f'%(f[i],(pp[i]-PP[i]).round(0),k1[i]),'sisa %.2f'%r[I==i].mean())
for k in K:print(k,np.round(X[ix[k]],3).tolist(),'%.1f/%d'%(r[J==ix[k]].mean(),(J==ix[k]).sum()),end=' | ')
print()
for o in np.argsort(-r*SC)[:26]:print(F[I[o]],obs[o][4],e[o].round(1),end='; ')
json.dump(dict(kamera={k:dict(f=f[i],pp=pp[i].tolist(),k1=k1[i],pos=c[i,3:].tolist(),R=Rt.from_rotvec(c[i,:3]).as_matrix().tolist(),ukuran=INF[k]['ukuran']) for i,k in enumerate(F)},X={k:X[ix[k]].tolist() for k in K}),open(HERE+'/../data/kamera.json','w'))
