import numpy as np,json
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rt
from titik import A
from titikw import W,UK
import re
B0=json.load(open('ba_satu.json'));K=list(B0['X']);ix={k:i for i,k in enumerate(K)};F=B0['F']+list(W);nF=len(F);nE=len(B0['F'])
def norm(n):
    if n[:3] in('plF','plR'):return (n[:5],(-1 if n[5]=='R' else 1)*(1 if n[2]=='F' else -1))
    if n in('emF','emR'):return(n,0)
    return (n[:-2],-1 if n.endswith('_L') else 1)
AA={**A,**W}
obs=[(i,ix[norm(n)[0]],norm(n)[1],u) for i,k in enumerate(F) for n,u in AA[k].items()]
I=np.array([o[0] for o in obs]);J=np.array([o[1] for o in obs]);S=np.array([o[2] for o in obs]);U=np.array([o[3] for o in obs],float)
wt=np.where(I<nE,1,.5)
X0=np.array([B0['X'][k] for k in K]);X0[[ix['emF'],ix['emR']],0]=0
az=dict(W5=-40,W13=33,W6=145,W3=150)
def look(a,D,h):
    a=np.radians(a);C=np.array([-np.sin(a)*D,-1.3+np.cos(a)*D,h]);t=np.array([0,-1.3,.85]);z=t-C;z/=np.linalg.norm(z);x=np.cross(z,[0,0,1.]);x/=np.linalg.norm(x);return np.concatenate([Rt.from_matrix(np.array([x,np.cross(z,x),z])).as_rotvec(),C])
def proj(ci,f,pp,P):
    q=(P-ci[3:])@Rt.from_rotvec(ci[:3]).as_matrix().T;return pp+f*q[:,:2]/q[:,2:]
cW=[]
for k in W:
    m=I==F.index(k);P=np.stack([X0[J[m],0]*S[m],-X0[J[m],1],X0[J[m],2]],1);best=None;pc=np.array(UK[k])/2
    for D in(5,8):
        for h in(1.4,1.9):
            p=np.concatenate([look(az[k],D,h),[2400*D/6],pc])
            s=least_squares(lambda p:np.concatenate([(proj(p[:6],p[6],p[7:],P)-U[m]).ravel(),(p[7:]-pc)/20]),p,loss='soft_l1',f_scale=6,x_scale='jac',max_nfev=300)
            if best is None or s.cost<best.cost:best=s
    r=np.linalg.norm(proj(best.x[:6],best.x[6],best.x[7:],P)-U[m],axis=1);print(k,'pnp',r.mean().round(1),'f',best.x[6].round(),'pp',best.x[7:].round());cW.append(best.x)
cW=np.array(cW)
c0=np.vstack([np.array(B0['c']),cW[:,:6]])
p0=np.concatenate([c0.ravel(),X0.ravel(),[B0['f'][0]],cW[:,6],cW[:,7:].ravel()]);n1=6*nF;n2=n1+3*len(K);ppE=np.array(B0['pp']);PC=np.array([UK[k] for k in W])/2
def un(p):
    f=p[n2:];return p[:n1].reshape(nF,6),p[n1:n2].reshape(-1,3),np.concatenate([np.full(nE,f[0]),f[1:1+len(W)]]),np.vstack([np.tile(ppE,(nE,1)),f[1+len(W):].reshape(-1,2)])
def rr(p):
    c,X,f,pp=un(p);R=Rt.from_rotvec(c[:,:3]).as_matrix();P=np.stack([X[J,0]*S,-X[J,1],X[J,2]],1);q=np.einsum('nij,nj->ni',R[I],P-c[I,3:]);return pp[I]+f[I,None]*q[:,:2]/q[:,2:]-U
def res(p):
    c,X,f,pp=un(p);h,b=X[ix['hubF']],X[ix['hubR']]
    return np.concatenate([(rr(p)*wt[:,None]).ravel(),[h[1]*2000,(b[1]-2.75)*2000,(h[2]-.312)*500,(b[2]-.312)*500,(h[0]-b[0]-.0025)*500],X[[ix['emF'],ix['emR']],0],((pp[nE:]-PC)/40).ravel()])
s=least_squares(res,p0,loss='soft_l1',f_scale=1.5,x_scale='jac',max_nfev=300)
c,X,f,pp=un(s.x);r=np.linalg.norm(rr(s.x),axis=1)
for i,k in enumerate(F):C=c[i,3:];print(k,'cam x %.2f s %.2f z %.2f f %.0f'%(C[0],-C[1],C[2],f[i]),'sisa %.2f'%r[I==i].mean())
for k in K:print(k,np.round(X[ix[k]],3),'%.1f'%r[J==ix[k]].mean(),end=' | ')
print()
for o in np.argsort(-r*wt)[:10]:print('besar',F[I[o]],K[J[o]],S[o],rr(s.x)[o].round(1))
json.dump(dict(kamera={k:dict(f=f[i],pp=pp[i].tolist(),pos=c[i,3:].tolist(),R=Rt.from_rotvec(c[i,:3]).as_matrix().tolist()) for i,k in enumerate(F)},X={k:X[ix[k]].tolist() for k in K}),open('av_kamera.json','w'))
