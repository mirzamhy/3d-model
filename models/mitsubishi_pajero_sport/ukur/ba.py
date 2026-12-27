import numpy as np,json,sys
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rt
from titik import A
import re
_s=open('simpul.py',encoding='utf8').read()
for l in (re.search("DEPAN='''(.*?)'''",_s,re.S)[1]+'\n'+re.search("BELAKANG='''(.*?)'''",_s,re.S)[1]).splitlines():
    n,*q=l.split()
    if 'x:' in l:continue
    for p in q:
        a,v=p.split(':');A['P'+a[0]]['_'+n+('_R' if a[-1]=='*' else '_L')]=tuple(map(float,v.split(',')))
WB=2.8;LX=float(sys.argv[1]) if len(sys.argv)>1 else .9;KL=float(sys.argv[2]) if len(sys.argv)>2 else 300.;F=sorted(A)
nm=lambda n:(n[:-2],-1 if n[-1]=='L' else 1) if n[-2:] in('_L','_R') else (n,0)
K=sorted({nm(n)[0] for d in A.values() for n in d});ix={k:i for i,k in enumerate(K)}
obs=[(i,ix[nm(n)[0]],nm(n)[1],u,n) for i,k in enumerate(F) for n,u in A[k].items()]
I,J,Sg=(np.array([o[j] for o in obs]) for j in range(3));U=np.array([o[3] for o in obs],float)
# az: 0 depan, 90 kiri mobil, 180 belakang
az=dict(P1=0,P2=-35,P3=-90,P4=-145,P5=180,P6=145,P7=90,P8=35)
g=dict(hubF=(.76,0,.38),hubR=(.76,2.8,.38),emF=(0,-.85,1.),emR=(0,3.9,1.3),hin=(.4,-.8,1.),sen=(.6,-.75,.8),pfT=(.23,-.88,.85),pfB=(.23,-.88,.72),prT=(.23,3.9,1.15),prB=(.23,3.9,1.0),tin=(.62,3.7,1.45),tlo=(.62,3.85,.9),gb=(.62,3.85,.75),sr1=(.65,3.9,.65),sr2=(.2,3.98,.65),spo=(.6,3.9,1.7),ttop=(.7,3.75,1.5))
X0=np.array([g.get(k,((.65,-.7,.8) if k[0]=='_' and k[1] in 'kmTFsfqcgwh' and k not in('_kq1','_kq2','_s1','_sp1','_sp2') else (.7,3.7,1.)) if k[0]=='_' else (.85,1.4,1.0)) for k in K],float)
if __name__=='__main__':
    f0=4200.;Dc=7.;nF=len(F)
    def look(k):
        a=np.radians(az[k]);c=np.array([0,-1.5]);C=np.array([-np.sin(a)*Dc,-1.5+np.cos(a)*Dc,1.3]);z=np.array([0,-1.5,.85])-C;z/=np.linalg.norm(z);x=np.cross(z,[0,0,1.]);x/=np.linalg.norm(x);return Rt.from_matrix(np.array([x,np.cross(z,x),z])).as_rotvec(),C
    c0=np.concatenate([np.concatenate(look(k)) for k in F])
    def un(p):return p[:6*nF].reshape(nF,6),p[6*nF:6*nF+3*len(K)].reshape(-1,3),f0*np.exp(p[-3*nF:-2*nF]),p[-2*nF:-nF]*100+800,p[-nF:]*100+1200
    def rr(p):
        c,X,f,py,px=un(p);R=Rt.from_rotvec(c[:,:3]).as_matrix();P=np.stack([X[J,0]*Sg,-X[J,1],X[J,2]],1);q=np.einsum('nij,nj->ni',R[I],P-c[I,3:]);return np.c_[px[I],py[I]]+f[I,None]*q[:,:2]/q[:,2:]-U
    def res(p):
        c,X,f,py,px=un(p);h,b=X[ix['hubF']],X[ix['hubR']]
        return np.concatenate([rr(p).ravel(),[h[1]*3000,(b[1]-WB)*3000,(h[2]-.378)*300,(b[2]-.378)*300,(h[0]-b[0]-.0025)*500,(X[ix['smRa'],0]-LX)*KL,(X[ix['smFa'],0]-LX)*KL],[X[ix['emF'],0]*1000,X[ix['emR'],0]*1000],(p[-3*nF:-2*nF]-p[-3*nF:-2*nF].mean())*BF,p[-2*nF:-nF]*100/PY,p[-nF:]*100/PX])
    p=np.concatenate([c0,X0.ravel(),np.zeros(3*nF)])
    PXA=float(sys.argv[3]) if len(sys.argv)>3 else 30.
    for BF,PY,PX,fs in((40,5,1,20),(8,40,PXA/3,3),(3,80,PXA,1.5)):
        s=least_squares(res,p,loss='soft_l1',f_scale=fs,x_scale='jac',max_nfev=300);p=s.x
    c,X,f,py,px=un(p);e=rr(p);r=np.linalg.norm(e,axis=1)
    print('median %.2f rata %.2f'%(np.median(r),r.mean()))
    for i,k in enumerate(F):C=c[i,3:];print(k,'cam x %.2f s %.2f z %.2f f %.0f ppy %.0f ppx %.0f'%(C[0],-C[1],C[2],f[i],py[i],px[i]),'az %.1f jarak %.2f'%(np.degrees(np.arctan2(-C[0],C[1]+1.4)),np.hypot(C[0],C[1]+1.4)),'sisa %.2f'%r[I==i].mean())
    for k in K:print(k,np.round(X[ix[k]],3),'%.1f'%r[J==ix[k]].mean(),end=' | ')
    print()
    for o in np.argsort(-r)[:22]:print(F[I[o]],obs[o][4],e[o].round(1),end='; ')
    json.dump(dict(kamera={k:dict(f=f[i],pp=[px[i],py[i]],pos=c[i,3:].tolist(),R=Rt.from_rotvec(c[i,:3]).as_matrix().tolist()) for i,k in enumerate(F)},X={k:X[ix[k]].tolist() for k in K}),open(sys.argv[4] if len(sys.argv)>4 else '../data/kamera.json','w'))
