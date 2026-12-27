"""Garis 3D muka dan buntut: tiap garis dibaca utuh di beberapa foto, lalu satu lengkung 3D halus dicocokkan ke semuanya (kamera tetap).
Format T: nama ujungA ujungB n | kode x,y x,y ... ; kode huruf = potongan gambar; tanda ~ di depan kode = ujung tidak ikut dikunci. ujung: nama titik di kamera.json X, '0' = x nol, '-' bebas."""
import os
for _k in('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[_k]='1'
import json,sys,numpy as np
from scipy.optimize import least_squares
from kam import *
X_=json.load(open('../data/kamera.json'))['X']
KP=dict(A=('F3',1,180,600,2.1),B=('F3',-1,860,600,2.1),C=('F7',1,55,360,2.9),D=('F6',1,370,360,2.2),E=('F1',1,180,700,1.6),G=('F1',-1,180,700,1.6),F=('F1',-1,1000,680,1.6))
SKALA=dict(F0=.6,F1=.35,F2=.35,F3=.35,F9=.7)
def urai(T):
    H={}
    for b in T.strip().split('\n'):
        k,*f=b.split('|');n,a,z,m=k.split();V={}
        for q in f:
            c,*p=q.split();bebas=c[0]=='~';c=c.lstrip('~');P=[]
            for v in p:
                if v[0].isalpha():c2=v[0];v=v[1:]
                else:c2=c
                f_,sx,x0,y0,s=KP[c2];x,y=map(float,v.split(','));P.append((x0+x/s,y0+y/s))
            V[(KP[c][0],KP[c][1],c)]=(np.array(P),bebas)
        H[n]=(a,z,int(m),V)
    return H
def rapat(L,h):
    c=np.r_[0,np.cumsum(np.linalg.norm(np.diff(L,axis=0),axis=1))];t=np.linspace(0,c[-1],max(4,int(c[-1]/h)+1));return np.stack([np.interp(t,c,L[:,k]) for k in range(L.shape[1])],1)
def cat(P,k=6):
    """catmull-rom seragam"""
    Q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]);t=np.arange(k)/k;o=[]
    for i in range(1,len(Q)-2):
        a,b,c,d=Q[i-1:i+3];tt=t[:,None];o.append(.5*(2*b+(c-a)*tt+(2*a-5*b+4*c-d)*tt**2+(3*b-a-3*c+d)*tt**3))
    return np.vstack(o+[P[-1:]])
def dekat(u,P):
    a,b=P[:-1],P[1:];ab=b-a;t=np.clip(((u[:,None]-a)*ab).sum(2)/np.maximum((ab**2).sum(1),1e-9),0,1);d=u[:,None]-(a+ab*t[...,None]);n=np.linalg.norm(d,axis=2);i=n.argmin(1);k=np.arange(len(u));N=np.c_[-ab[i,1],ab[i,0]];N/=np.maximum(np.linalg.norm(N,axis=1),1e-9)[:,None]
    luar=((i==0)&(t[k,0]<=0))|((i==len(a)-1)&(t[k,-1]>=1));return (d[k,i]*N).sum(1),luar
def cocok(n,a,z,m,V,JK=None,halus=1.):
    JK=JK or {}
    A=JK.get(a);Z=JK.get(z)
    # awal: triangulasi dari dua foto pertama lewat bagian panjang busur
    ks=list(V);L={k:(lambda q:rapat(q,max(np.linalg.norm(np.diff(q,axis=0),axis=1).sum()/45,.5)))(V[k][0]) for k in ks}
    k=next((k for h in('F7','F8','F6','F5','F4') for k in ks if k[0]==h),ks[0]);q=rapat(L[k],1e-3)[:0] if 0 else np.stack([np.interp(np.linspace(0,1,m),np.linspace(0,1,len(L[k])),L[k][:,j]) for j in range(2)],1);bl=k[0] in('F8','F5','F4','F2');o,d=sinar(k[0],q)
    KX,KS=([0,.2,.4,.55,.70,.78,.83,.84],[2.98,2.965,2.93,2.87,2.78,2.68,2.55,2.4]) if bl else ([0,.2,.4,.55,.70,.77,.81,.83],[-.72,-.70,-.66,-.61,-.53,-.45,-.36,-.2]);x=np.full(m,.4)
    for _ in range(25):t=(np.interp(x,KX,KS)-o[1])/d[:,1];Q=o+d*t[:,None];x=.5*x+.5*np.abs(Q[:,0])
    P0=Q*[k[1],1,1]
    if A is not None:P0+=(A-P0[0])*np.linspace(1,0,m)[:,None]
    if Z is not None:P0+=(Z-P0[-1])*np.linspace(0,1,m)[:,None]
    def f(p):
        P=p.reshape(-1,3);C=cat(P,4);r=[]
        for k in ks:
            w=SKALA.get(k[0],1.);q=proy(k[0],C*[k[1],1,1]);e,l=dekat(L[k],q);r.append(np.where(l,0,e)*w*np.sqrt(20/len(e)))
            if not V[k][1]:r+=[(q[0]-L[k][0])*w*.6]+([(q[-1]-L[k][-1])*w*.6] if z!='0' else [])
        d2=np.diff(P,2,axis=0)*1000*(m/10)**1.5;r.append(d2.ravel()*(.35 if n in('grB','bvl','plR','dkB') else .10)*halus);h=np.linalg.norm(np.diff(P,axis=0),axis=1);r.append((h/h.mean()-1)*(20 if n in('grB','bvl','plR','dkB') else 8))
        if a=='0':r.append([P[0,0]*3000,(P[1,1]-P[0,1])*200,(P[1,2]-P[0,2])*200])
        if z=='0':r.append([P[-1,0]*3000,(P[-2,1]-P[-1,1])*200,(P[-2,2]-P[-1,2])*200])
        if A is not None:r.append((P[0]-A)*1500)
        if Z is not None:r.append((P[-1]-Z)*1500)
        return np.concatenate([np.ravel(v) for v in r])
    s=least_squares(f,P0.ravel(),loss='soft_l1',f_scale=2.,max_nfev=40,x_scale='jac');P=s.x.reshape(-1,3);C=cat(P,8);E=[]
    for k in ks:e,l=dekat(L[k],proy(k[0],C*[k[1],1,1]));E.append('%s%s %.1f/%.1f'%(k[0],'' if k[1]>0 else 'L',np.median(np.abs(e[~l])) if (~l).any() else -1,np.abs(e[~l]).max() if (~l).any() else -1))
    return P,C,E
DEPAN='''kpF lpT 0 18 |F 867,65 800,105 720,145 640,183 560,218 480,240 400,255 320,270 240,282 160,295 110,300 E1440,270 1310,292 1200,305 1100,310 1000,308 850,300 700,287 632,282|B 1135,58 1000,115 925,147 820,180 715,205 600,232 505,258 400,278 290,295 190,305 90,318 0,328 A1200,337 1000,333 885,328|C 310,75 305,160 305,250 330,310 400,370 500,420 600,470 700,512 790,550 880,575 1000,588 1145,597 1300,599 1508,600|D 62,38 150,90 286,185 400,218 506,245 616,270 726,288 836,296 946,292 1056,277 1166,258 1230,245
lpB lpI smFt 14 |F 175,592 240,586 320,577 400,563 480,545 560,525 640,498 720,468 800,433 840,408 870,378 890,353 905,338|B 345,608 400,603 505,588 610,572 715,550 820,522 925,478 1000,450 1080,412 1120,385 1157,338|~C 590,793 540,780 480,752 420,722 350,685 275,635 230,590 200,550|D 600,482 550,475 506,468 440,455 396,442 340,422 286,402 230,382 176,358 120,330 90,312 60,290 38,260
lpO smFt lpT 10 |F 905,338 925,300 938,250 942,200 935,150 915,105 890,75 867,65|B 1157,338 1180,290 1200,235 1208,180 1205,130 1190,95 1170,72 1145,62 1135,58|D 38,260 22,220 12,170 10,120 18,80 35,55 62,38
lpK kL lpI 6 |F 20,385 60,450 110,530 160,585 175,592|B 189,385 230,455 280,530 325,592 345,608|C 672,625 650,650 610,720 595,765 590,793|D 722,335 690,385 640,450 600,482
grB lpI 0 14 |F 175,592 G1440,592 1400,622 1350,665 1300,705 1250,745 1210,772 1180,786 1150,792 1100,790 1000,784 900,775 800,767 700,758 632,751|B 345,608 280,650 230,695 189,735 130,785 80,825 45,845 A1400,856 1200,848 1000,840 885,832|C 590,793 610,835 640,900 680,960 712,1000 750,1050 790,1090 830,1112 880,1120 1000,1128 1145,1130 1300,1131 1508,1131|D 600,482 650,522 700,570 750,610 790,640 820,652 850,654 900,648 946,640 1000,625 1100,600 1210,570|E 135,437 127,480 133,520 150,570 170,625 185,660 205,685 240,697 300,708 400,722 500,737 632,751|A 385,520 372,570 380,620 395,680 412,735 430,765 470,785 600,803 835,828 885,832
foA fgB fgT 8 |F 725,1195 728,1140 722,1040 712,950 700,880 690,840 675,822|B 945,1235 942,1180 935,1060 925,980 915,910 900,855 885,842|~C 130,1250 110,1160 95,1060 85,980 82,945 90,935|D 176,930 172,900 176,800 185,730 195,690 215,678
foC fgT 0 18 |F 675,822 655,818 620,822 590,828 560,845 500,890 440,935 400,962 380,970 320,980 240,992 120,1003 0,1013 G1190,985 1100,978 1000,967 925,960|B 885,842 860,838 820,840 780,850 740,880 690,915 640,955 600,985 565,1002 530,1010 400,1022 295,1032 190,1042 100,1050 0,1050 A1400,1047 1240,1040|C 90,935 110,945 150,965 180,1000 230,1060 280,1110 320,1155 370,1180 420,1205 500,1240 565,1275 620,1300 680,1320 740,1334 800,1338 930,1340 1105,1337|D 215,678 240,678 290,688 310,698 360,740 400,770 440,787 506,797 600,806 700,815 780,818 830,815 900,795 940,780 1000,770
foB fgB blT 14 |F 725,1195 705,1203 640,1207 600,1205 540,1185 480,1165 420,1148 380,1138 340,1137 240,1140 120,1145 0,1155 G1277,1125|B 945,1235 930,1250 900,1258 820,1260 770,1255 720,1240 660,1220 600,1195 560,1183 520,1180 400,1185 290,1190 190,1195 120,1205|D 176,930 200,940 265,940 330,928 400,910 440,905 560,906 700,907 750,907
blI blT blB 8 |G 1277,1125 1330,1180 1400,1250 1450,1300 1485,1322 1520,1325|B 120,1205 160,1255 210,1310 260,1360 300,1395 340,1415 380,1423|D 750,907 720,950 680,1000 650,1035 620,1050 590,1057
blW blB bmB 12 |F 160,1353 240,1362 400,1364 560,1360 700,1352 800,1335 880,1318 960,1290|B 380,1423 500,1427 700,1425 900,1420 1040,1413 1150,1390 1220,1372|D 590,1057 500,1057 396,1055 286,1048 220,1042 150,1028 110,1010 70,985
blA - - 12 |F 160,1313 320,1312 480,1303 640,1292 780,1275 900,1235 978,1192|B 300,1365 400,1370 600,1360 800,1345 960,1335 1080,1310 1240,1262
bvl - 0 13 |~E 50,500 55,560 80,640 110,705 140,740 180,765|C 565,905 600,960 660,1040 700,1085 740,1130 780,1165 830,1190 900,1203 1000,1210 1508,1215|~D 700,600 740,650 790,695 830,706 880,708 946,700 1000,690 1100,665 1210,643|~A 330,690 360,770 410,830 450,850 600,880 830,895 1000,900'''
def satu(a):
    n,(p,z,m,V),halus=a;JK={k:np.array(v) for k,v in X_.items()};return n,cocok(n,p,z,m,V,JK,halus)
def jalan(T,keluar,halus=1.):
    from multiprocessing import Pool
    H=json.load(open(keluar)) if os.path.exists(keluar) else {};U=urai(T);M=sys.argv[2:]
    with Pool(6) as p:
        for n,(P,C,E) in p.imap(satu,[(n,v,halus) for n,v in U.items() if not M or n in M]):
            H[n]=C.tolist();print(n,' '.join(E));print('   ',' '.join('(%.3f %.3f %.3f)'%tuple(q) for q in P),flush=True)
    json.dump(H,open(keluar,'w'))
if __name__=='__main__':
    if sys.argv[1]=='depan':jalan(DEPAN,'../data/garisb.json')
    else:
        from garisk import BELAKANG,KB;KP.update(KB);jalan(BELAKANG,'../data/garisb.json')
