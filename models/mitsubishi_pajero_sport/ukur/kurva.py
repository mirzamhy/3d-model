"""Garis 3D: tiap titik jejak di foto induk dicari |x|-nya supaya jatuh di jejak foto lain (pemrograman dinamis, mulus di sepanjang garis)."""
import json,sys,numpy as np
from kam import *
SISI={'P7':-1,'P8':-1,'P6':-1,'P3':1,'P2':1,'P4':1,'P8*':1,'P2*':-1,'P6*':1,'P4*':-1,'P1*':1,'P5*':1,'P1':-1,'P5':-1}
def jarak(u,P):
    a,b=P[:-1],P[1:];ab=b-a;o=[];e=[]
    for c in np.array_split(u,len(u)//3000+1):
        t=np.clip(((c[:,None]-a)*ab).sum(2)/np.maximum((ab**2).sum(1),1e-9),0,1);d=np.linalg.norm(c[:,None]-(a+ab*t[...,None]),axis=2);i=d.argmin(1);k=np.arange(len(c));o.append(d[k,i]);e.append(((i==0)&(t[k,0]<=0))|((i==len(a)-1)&(t[k,-1]>=1)))
    return np.concatenate(o),np.concatenate(e)
def cocok(V,X=np.arange(.45,.96,.001),lam=3e5,lam2=0,induk=None):
    ks=list(V);m=induk or ks[0];M=np.array(V[m],float);n=len(M);C=np.zeros((n,len(X)));o,d=sinar(m[:2],M);sg=SISI.get(m,-1)
    W=np.zeros((n,len(ks)-1))
    for j,k in enumerate(q for q in ks if q!=m):
        L=np.array(V[k],float);t=(sg*X[None]-o[0])/d[:,:1];Q=o+d[:,None]*t[...,None];Q=Q.reshape(-1,3)
        if SISI.get(k,-1)!=sg:Q=Q*[-1,1,1]
        J,u=jarak(proy(k[:2],Q),L);J=J.reshape(n,-1);u=u.reshape(n,-1);c=np.minimum(J,6.)**2;C+=c+u*4.;W[:,j]=np.ptp(J,axis=1)
    pen=lam*(X[:,None]-X[None])**2;T=C.copy();I=np.zeros(C.shape,int)
    for i in range(1,n):A=T[i-1][None]+pen;I[i]=A.argmin(1);T[i]+=A.min(1)
    j=[int(T[-1].argmin())]
    for i in range(n-1,0,-1):j.append(int(I[i][j[-1]]))
    j=np.array(j[::-1]);x=X[j]
    ker=np.ones(5)/5;x=np.convolve(np.r_[[x[0]]*2,x,[x[-1]]*2],ker,'valid') if n>8 else x
    P=o+d*((sg*x-o[0])/d[:,0])[:,None];P[:,0]=np.abs(P[:,0]);return P,C[np.arange(n),j],W
BUANG={('arD','P6'),('garF','P6'),('relB','P6'),('kelim','P6')}
if __name__=='__main__':
    J=json.load(open('../data/jejak.json'));H={}
    for n,V in J.items():
        if len(V)<2:continue
        V={k:v for k,v in V.items() if (n,k) not in BUANG};P,c,W=cocok(V);ok=c<12;H[n]=dict(P=P.tolist(),ok=ok.tolist());print(n,len(P),'sisa px med %.1f, cocok %d%%'%(np.sqrt(np.median(c)),100*ok.mean()));print('   ',' '.join('(%.3f %.2f %.2f)%s'%(*p,'' if q else '?') for p,q in zip(P[::max(1,len(P)//12)],ok[::max(1,len(P)//12)])))
    json.dump(H,open('../data/kurva.json','w'))
