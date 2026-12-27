"""Jodohkan garis e05 dengan jejak foto lain: untuk tiap titik e05 cari x supaya proyeksinya jatuh di jejak."""
import numpy as np,json
from kam import *
from garis import G,r
from dalam_util import pad
a6=lambda s:r(s)/1.1644+[40,60]
a13=lambda s:r(s)/1.1538+[1000,200]
T=dict(
 pintuA=dict(W13=a13('672,408 700,440 722,485 726,520 720,570 722,620 731,700 735,790 734,900 731,1000 733,1045'),W6=a6('190,505 194,550 183,620 180,680 183,760 187,850 190,960')),
 pintuB=dict(W6=a6('552,460 525,490 492,520 488,545 493,580 492,620 482,650 477,700 474,780 476,870 484,960 492,1040 493,1075'),W13=a13('1072,284 1092,310 1105,335 1105,380 1102,450 1105,520 1104,600 1098,700 1095,780')),
 pintuC=dict(W6=a6('1003,478 985,520 972,550 972,595 962,630 935,680 915,735 906,800 898,860 870,885 840,920 815,980 797,1050 795,1120 798,1185')),
 bensin=dict(W6=a6('1031,740 1060,690 1090,670 1113,665 1140,680 1150,715 1147,760 1135,800 1110,840 1087,853 1050,815 1034,775 1031,740')),
 semB=dict(W6=a6('1500,688 1430,745 1350,815 1280,880 1200,965 1150,1035')),
 semD=dict(W13=a13('212,745 260,765 310,795 355,840 390,880 413,908')),
 kap=dict(W13=a13('240,605 300,580 380,535 420,512 445,480 463,440 455,415 435,398')),
 sabuk=dict(W6=a6('150,452 250,455 430,457 550,458 750,468 1000,477 1130,480 1250,470 1330,450 1390,437 1450,440 1600,455 1620,460'),W13=a13('605,430 640,425 730,402 895,338 1030,290 1070,278 1180,240 1290,205 1335,195 1400,145')),
 atas=dict(W13=a13('640,318 680,240 700,190 740,120 790,50 815,5')),
)
def jarak(u,P):
    a,b=P[:-1],P[1:];ab=b-a;t=np.clip(((u[:,None]-a)*ab).sum(2)/np.maximum((ab**2).sum(1),1e-9),0,1);d=u[:,None]-(a+ab*t[...,None]);n=np.linalg.norm(d,axis=2);i=n.argmin(1);k=np.arange(len(u));ujung=((i==0)&(t[k,0]<=0))|((i==len(a)-1)&(t[k,-1]>=1));return n[k,i],ujung
if __name__=='__main__':
    H={};X=np.linspace(.55,.95,401)
    for n,V in T.items():
        j,P,x0=G[n];P,t=pad(P,45);xi=np.interp(P[:,0],[a for a,_ in x0],[b for _,b in x0]);o=[]
        for p,x in zip(P,xi):
            Q=di('e05',np.repeat(p[None],len(X),0),x=-X);b=[]
            for k,L in V.items():
                d,u=jarak(proy(k,Q),L);d=d+u*30;w=d+np.abs(X-x)*25;m=w.argmin()
                if d[m]<4:b.append((X[m],k))
            o.append([[v for v,q in b if q==k][0] if any(q==k for _,q in b) else np.nan for k in V])
        o=np.array(o);print(n,list(V));print('  z',np.round(di('e05',P,x=-xi)[::4,2],2));
        for c in o.T:print('  x',np.round(c[::4],3))
        H[n]=dict(P=P.tolist(),x=np.nanmean(o,1).tolist())
    json.dump(H,open('jodoh.json','w'))
