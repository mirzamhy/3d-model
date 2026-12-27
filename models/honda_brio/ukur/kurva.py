"""Garis 3D: tiap titik jejak di foto induk dicari kedalamannya (|x| atau s) supaya jatuh di jejak foto lain (pemrograman dinamis, mulus)."""
import json,sys,numpy as np
from kam import *
from jejak import SISI
def jarak(u,P):
    a,b=P[:-1],P[1:];ab=b-a;o=[];e=[]
    for c in np.array_split(u,len(u)//3000+1):
        t=np.clip(((c[:,None]-a)*ab).sum(2)/np.maximum((ab**2).sum(1),1e-9),0,1);d=np.linalg.norm(c[:,None]-(a+ab*t[...,None]),axis=2);i=d.argmin(1);k=np.arange(len(c));o.append(d[k,i]);e.append(((i==0)&(t[k,0]<=0))|((i==len(a)-1)&(t[k,-1]>=1)))
    return np.concatenate(o),np.concatenate(e)
def cocok(V,m,ax='x',X=None,lam=3e5):
    X=np.arange(.40,.90,.001) if X is None else X;ks=list(V);M=np.array(V[m],float);M=M[::max(1,len(M)//110)];n=len(M);C=np.zeros((n,len(X)));o,d=sinar(m[:2],M);sg=SISI[m];ada=np.zeros((n,len(X)));ia='xs'.index(ax);sx=sg if ax=='x' else 1
    for k in ks:
        if k==m:continue
        L=np.array(V[k],float);t=(sx*X[None]-o[ia])/d[:,ia:ia+1];Q=(o+d[:,None]*t[...,None]).reshape(-1,3)
        if SISI[k]!=sg:Q=Q*[-1,1,1]
        J,u=jarak(proy(k[:2],Q),L);J=J.reshape(n,-1);u=u.reshape(n,-1);w=.35 if k[1] in '123' else 1.;C+=np.where(u,8.,np.minimum(J*w,5.)**2);ada+=~u
    pen=lam*(X[:,None]-X[None])**2;T=C.copy();I=np.zeros(C.shape,int)
    for i in range(1,n):A=T[i-1][None]+pen;I[i]=A.argmin(1);T[i]+=A.min(1)
    j=[int(T[-1].argmin())]
    for i in range(n-1,0,-1):j.append(int(I[i][j[-1]]))
    j=np.array(j[::-1]);x=X[j];ker=np.ones(5)/5;x=np.convolve(np.r_[[x[0]]*2,x,[x[-1]]*2],ker,'valid') if n>8 else x
    P=o+d*((sx*x-o[ia])/d[:,ia])[:,None];P[:,0]=P[:,0]*sg;return P,C[np.arange(n),j]/(len(ks)-1),ada[np.arange(n),j]
INDUK=dict(spK=('F0','x',(.40,.75)),par=('F2','x',(.35,.68)),atapD=('F7','s',(.65,1.15)),atapB=('F8','s',(2.2,2.8)),kacaS=('F0','x',(.45,.85)),kapB=('F7','s',(-.1,.5)),kcT=('F8*','s',(2.4,3.0)),kap=('F9','x',(.45,.80)),kapF=('F7','s',(-.75,.0)),tlO=('F8','s',(2.55,3.05)),bag=('F8','s',(2.70,3.10)),pbawah=('F0','x',(.70,.88)),skB=('F9','x',(.70,.90)))
if __name__=='__main__':
    J=json.load(open('../data/jejak.json'));H=json.load(open('../data/kurva.json')) if sys.argv[1:] else {};J={n:v for n,v in J.items() if n in sys.argv[1:]} if sys.argv[1:] else J
    if not sys.argv[1:]:
     J['kapF7*']={('F6' if k=='F6*' else k):v for k,v in J['kapF'].items() if k in('F7*','F6*','F9','F3')};J['kapF']={k:v for k,v in J['kapF'].items() if k in('F7','F6','F9','F3')};J['tlO8*']={k:v for k,v in J['tlO'].items() if k!='F8'};J['tlO'].pop('F8*');J['bag8*']={k:v for k,v in J['bag'].items() if k not in('F8',)};J['bag'].pop('F8*')
    if not sys.argv[1:]:
     INDUK['kapF7*']=('F7*','s',(-.75,0));INDUK['tlO8*']=('F8*','s',(2.55,3.05));INDUK['bag8*']=('F8*','s',(2.7,3.1))
     if 'F6' in J['kapF7*']:J['kapF7*']['F6*']=J['kapF7*'].pop('F6')
    for n,V in J.items():
        m,ax,(a,b)=INDUK.get(n,('F0','x',(.40,.90)));P,c,ad=cocok(V,m,ax,np.arange(a,b,.001));ok=(c<4)&(ad>0);H[n]=dict(P=P.tolist(),ok=ok.tolist());print(n,m,list(V),len(P),'med %.1f ok %d%%'%(np.sqrt(np.median(c)),100*ok.mean()));print('   ',' '.join('(%.3f %.2f %.3f)%s'%(*p,'' if q else '?') for p,q in zip(P[::max(1,len(P)//13)],ok[::max(1,len(P)//13)])))
    json.dump(H,open('../data/kurva.json','w'))
