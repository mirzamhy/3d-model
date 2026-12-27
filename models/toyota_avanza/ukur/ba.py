import numpy as np,json,sys
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rt
from titik import A
# rangka: x kanan(+), s ke belakang, z atas.  titik plat depan difoto: kiri foto = kanan mobil
PP0=np.array([605.5,99.3+354.8])     # pusat bingkai 1024x600 di tangkapan layar
base=lambda n:n.rsplit('_',1)[0]
def norm(n):
    if n.startswith('plF'):return ('plF_'+n[4],-1 if n[5]=='R' else 1)
    if n.startswith('plR'):return ('plR_'+n[4],-1 if n[5]=='L' else 1)
    if n in('emF','emR'):return(n,0)
    return (base(n),-1 if n.endswith('_L') else 1)
K=sorted({norm(n)[0] for d in A.values() for n in d});ix={k:i for i,k in enumerate(K)}
F=list(A);az=dict(e05=90,e04=80,e03=65,e02=35,e01=15,e18=0,e09=180,e08=160,e07=125,e06=107)
g=dict(hubF=(.74,0,.32),hubR=(.74,2.75,.32),emF=(0,-.8,.85),emR=(0,3.5,1.05),fog=(.65,-.7,.6),hlIN=(.45,-.75,.88),hlLO=(.55,-.7,.85),mir=(.95,.7,1.15),tail2=(.35,3.45,1.05),tail1=(.8,3.1,1.05),sen=(.4,3.5,.55),spoil=(.55,3.4,1.6),strip=(.7,3.4,1.2),qtip=(.72,3.1,1.3))
g.update({'plF_T':(.23,-.85,.55),'plF_B':(.23,-.85,.42),'plR_T':(.23,3.45,.9),'plR_B':(.23,3.45,.75)})
X0=np.array([g.get(k,(.8,1.3,1.0)) for k in K],float)
D=8.;f0=2300.
cams=[]
for k in F:
    a=np.radians(az[k]);C=np.array([-np.sin(a)*D,1.3-np.cos(a)*D,1.35]);t=np.array([0,1.3,.9]);z=t-C;z/=np.linalg.norm(z);x=np.cross(np.array([0,0,1.]),z);x=np.cross(z,[0,0,1.])
    # rangka (x,s,z) kidal: x kanan, s belakang -> pakai (x,y=-s,z)
    cams.append(None)
def look(k):
    a=np.radians(az[k]);C=np.array([-np.sin(a)*D,-1.3+np.cos(a)*D,1.35]);t=np.array([0,-1.3,.9]);z=t-C;z/=np.linalg.norm(z);x=np.cross(z,[0,0,1.]);x/=np.linalg.norm(x);y=np.cross(z,x);return Rt.from_matrix(np.array([x,y,z])).as_rotvec(),C
c0=np.concatenate([np.concatenate(look(k)) for k in F])
obs=[(i,ix[norm(n)[0]],norm(n)[1],u) for i,k in enumerate(F) for n,u in A[k].items()]
I=np.array([o[0] for o in obs]);J=np.array([o[1] for o in obs]);S=np.array([o[2] for o in obs]);U=np.array([o[3] for o in obs])
mode=sys.argv[1] if len(sys.argv)>1 else 'satu'
nF=len(F)
def unpack(p):
    c=p[:6*nF].reshape(nF,6);X=p[6*nF:6*nF+3*len(K)].reshape(-1,3);f=p[6*nF+3*len(K):];return c,X,f
def res(p,raw=False):
    c,X,f=unpack(p);R=Rt.from_rotvec(c[:,:3]).as_matrix();P=np.stack([X[J,0]*S,-X[J,1],X[J,2]],1)
    q=np.einsum('nij,nj->ni',R[I],P-c[I,3:]);ff=f[I] if len(f)>1 else f[0]
    uv=PP0+(ff*(q[:,:2]/q[:,2:]).T).T;r=uv-U
    if raw:return r
    h,b=X[ix['hubF']],X[ix['hubR']]
    G=np.array([h[1]*2000,(b[1]-2.75)*2000,(h[2]-.312)*500,(b[2]-.312)*500,(h[0]-b[0]-.0025)*500])
    if len(f)>1:G=np.append(G,(f-f.mean())/300)
    return np.concatenate([r.ravel(),G])
p0=np.concatenate([c0,X0.ravel(),np.full(nF if mode!='satu' else 1,f0)])
s=least_squares(res,p0,loss='soft_l1',f_scale=1.5,x_scale='jac',max_nfev=400)
c,X,f=unpack(s.x);r=np.linalg.norm(res(s.x,True),axis=1)
print('f',np.round(f,0),'median',np.median(r).round(2),'rata',r.mean().round(2),'nfev',s.nfev)
for i,k in enumerate(F):
    C=c[i,3:];print(k,'cam x %.2f s %.2f z %.2f'%(C[0],-C[1],C[2]),'az %.1f'%np.degrees(np.arctan2(-C[0],C[1]+1.375)),'sisa %.2f'%r[I==i].mean())
for k in K:print(k,np.round(X[ix[k]],3),'n',(J==ix[k]).sum(),'sisa %.1f'%r[J==ix[k]].mean())
for o in np.argsort(-r)[:14]:print('besar',F[I[o]],K[J[o]],S[o],r[o].round(1),res(s.x,True)[o].round(1))
json.dump(dict(f=f.tolist(),pp=PP0.tolist(),F=F,c=c.tolist(),X={k:X[ix[k]].tolist() for k in K}),open(f'ba_{mode}.json','w'))
