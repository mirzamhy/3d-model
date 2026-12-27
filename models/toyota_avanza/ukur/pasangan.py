"""Pasangan garis yang sama di dua foto -> lengkung 3D. Tiap titik garis pertama dicari di garis kedua (dipadatkan) yang sinarnya paling dekat, urutan dijaga."""
import numpy as np, sys, json
from pathlib import Path
import kam
from kam import proy, sinar
LB=dict(a=('e18',598,425,6.923),b=('W13',180,720,1.6949),c=('W13',180,1150,1.6949),d=('W5',1160,540,1.6129),e=('e09',360,225,6.923),f=('e09',360,410,6.923),g=('W6',1180,60,1.6667),h=('W6',1180,820,1.6667),k=('e05',0,0,1.),u=('W13',500,180,1.6393),v=('e18',598,240,6.1538))
def pad(P,n):
    P=np.array(P,float);L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];t=np.linspace(0,L[-1],n);return np.c_[np.interp(t,L,P[:,0]),np.interp(t,L,P[:,1])]
def G(l,s):
    k,x,y,z=LB[l];P=np.array([[float(v) for v in p.split(',')] for p in s.split()]);return k,P/z+[x,y]
def arah(k,uv):
    o,d=sinar(k,uv);d=d/np.linalg.norm(d,axis=1)[:,None]
    if k=='W5': o=o*[-1,1,1];d=d*[-1,1,1]
    return o,d
def pasang(la,sa,lb,sb,n=13,rapat=600):
    ka,A=G(la,sa);kb,Bb=G(lb,sb);A=pad(A,n);Bq=pad(Bb,rapat);oa,da=arah(ka,A);ob,db=arah(kb,Bq);w=ob-oa
    N=np.cross(da[:,None],db[None]);ln=np.linalg.norm(N,axis=2);D=np.abs((N*w).sum(2))/ln*1000
    f=np.linspace(0,1,n)[:,None]-np.linspace(0,1,rapat)[None];C=D**2+(f*8)**2
    T=np.full((n,rapat),np.inf);J=np.zeros((n,rapat),int);T[0]=C[0]
    for i in range(1,n):
        m=np.minimum.accumulate(T[i-1]);ar=np.where(T[i-1]<=m,np.arange(rapat),0);J[i]=np.maximum.accumulate(ar);T[i]=C[i]+m
    j=[int(T[-1].argmin())]
    for i in range(n-1,0,-1): j.append(int(J[i][j[-1]]))
    j=j[::-1];out=[]
    for i in range(n):
        a,b=da[i],db[j[i]];M=np.array([[a@a,-a@b],[a@b,-b@b]]);t=np.linalg.solve(M,[a@w,b@w]);p=(oa+a*t[0]+ob+b*t[1])/2;out.append([-p[0],p[1],p[2]])
    return np.array(out),D[np.arange(n),j]
if __name__=='__main__':
    for l in open(sys.argv[1]).read().strip().splitlines():
        nm,la,sa,lb,sb=[x.strip() for x in l.split('|')];P,d=pasang(la,sa,lb,sb);print(nm,'sisa mm %.1f'%d.max());print('   ',' '.join('(%.3f,%.3f,%.3f)'%tuple(p) for p in P))
