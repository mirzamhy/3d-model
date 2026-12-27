"""Titik sudut dibaca di beberapa potongan foto -> titik 3D (|x|,s,z) dengan kamera tetap."""
import json,numpy as np
from kam import *
from garisb import KP,SKALA
from garisk import KB
KP.update(KB)
def tri(B,x=None):
    L=[]
    for c,p in B.items():f,sx,x0,y0,s=KP[c];L.append((f,np.array([sx,1,1.]),np.array([x0+p[0]/s,y0+p[1]/s]),SKALA.get(f,1.)))
    A=np.eye(3)*1e-6;b=np.zeros(3)
    for f,c,u,w in L:o,d=sinar(f,u);d=d[0]/np.linalg.norm(d[0])*c;o=o*c;M=np.eye(3)-np.outer(d,d);A+=M;b+=M@o
    X=np.linalg.solve(A,b);X=np.where(np.isfinite(X),X,0)
    if x is not None:X[0]=x
    g=lambda X:np.concatenate([(proy(f,X*c)[0]-u)*w for f,c,u,w in L]+([[1e4*(X[0]-x)]] if x is not None else []))
    for _ in range(12):r=g(X);J=np.stack([(g(X+np.eye(3)[i]*1e-4)-r)/1e-4 for i in range(3)],1);X=X-np.linalg.lstsq(J,r,rcond=None)[0]
    return X,{c:round(float(np.linalg.norm(proy(f,X*k)[0]-u)),1) for (f,k,u,w),c in zip(L,B)}
T='''fa F:675,822 B:885,842 C:90,935 D:215,678
fb F:590,828 B:780,850 C:150,965 D:310,698
fc F:380,970 B:565,1002 C:320,1155 D:440,787
fd F:120,1003 B:295,1032 C:565,1275 D:700,815
dO H:197,1045 I:835,1207 J:1215,1222 K:240,1140 M:70,898
d1 H:310,935 I:700,1065 K:420,972 M:140,764 N:1350,880
d2 H:555,955 I:360,1043 J:790,965 K:660,908 M:315,770 N:1175,858
d3 H:597,935 I:340,1020 J:782,950 K:668,900 M:345,763 N:1172,855
p1 H:690,790 I:215,855 J:665,765 K:775,735 N:1050,675 M:395,607
n1 H:995,683 J:308,565 K:960,595 M:615,970 x:.085
n2 H:1035,740 J:340,600 K:990,615 M:650,1010 x:.07
se H:672,743 I:217,802 J:673,737 K:775,700 M:390,1000 N:1052,1061
ta I:727,225 H:283,163 J:1105,337 K:405,305
tb I:943,207 H:123,142 J:1290,352 K:227,305
tc I:920,312 H:145,250 J:1257,445 K:253,397
td I:745,372 H:262,297 J:1130,465 K:395,418
te I:700,340 H:298,272 J:1060,430 K:430,390
u1 F:1,1 B:1,1'''
if __name__=='__main__':
    H={}
    for l in T.split('\n')[:-1]:
        n,*q=l.split();B={};x=None
        for p in q:
            a,v=p.split(':')
            if a=='x':x=float(v)
            else:B[a]=tuple(map(float,v.split(',')))
        X,r=tri(B,x);H[n]=X.tolist();print(n,X.round(3),r)
    json.dump(H,open('../data/simpul.json','w'))
