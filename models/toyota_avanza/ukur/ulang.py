"""Hitung ulang kamera e18, W13, W5 memakai titik wajah depan + pilar A (titik doorA W13 yang salah baca dibuang)."""
import json,numpy as np,sys
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Ro
import kam
from titik import *
from titikw import *
from pasangan import LB
K=json.load(open('../data/kamera.json'));D=kam.D
u=lambda l,x,y:(LB[l][0],(LB[l][1]+x/LB[l][3],LB[l][2]+y/LB[l][3]))
T='''H1 a990,243 b985,155 d1152,222
H2 a1540,105 b1735,15 d275,62
L1 a990,268 b985,178 d1145,250
L2 a990,365 b1000,250 d1132,320
L3 a1225,412 b1250,296 d880,378
L4 a1598,335 b1730,222 d330,305
G1 a870,495 b852,372 d1285,455
G2 a1240,1225 b1212,977 d890,1112
G2r a1300,1240 b1255,1000 d850,1142
G3 a1000,1352 b990,1055 d1115,1197
A1 a1055,597 b995,458 d1135,548
A2 a1650,543 b1600,437 d500,520
F1 a1165,683 b1105,537 d1020,632
F2 a1560,622 b1500,508 d590,605
F3 a1630,690 b1588,555 d512,660
F4 a1640,1090 b1618,890 d467,1030
F5 a1605,1185 b1565,980 d530,1125
F6 a1415,1258 b1380,1018 d715,1165
P2 a1065,1448 c990,435 d1120,1308
P3 a1143,1490 c1075,465 d1025,1352
P4 a1225,1505 c1150,497 d960,1378
WT v978,345 u1838,22 e03:551.5,295 e01:713,295
PS1 u1620,412 e03:450.5,368.5 e05:331,369
PS2 u1725,487 e03:469.5,385 e05:341.5,384
SA u1680,645 e03:445,411 e05:316,410.3
KR v1360,1240 u1478,660 e05:258,404'''
O=[];nm=[]
for l in T.splitlines():
    n,*q=l.split();nm.append(n)
    for t in q:
        if ':' in t: k,p=t.split(':');O.append((n,k,tuple(map(float,p.split(',')))))
        else: k,p=u(t[0],*map(float,t[1:].split(',')));O.append((n,k,p))
def tk(n):
    for a in ('_TL','_BL','_TR','_BR'):
        if n.endswith(a): return n[:-3]+'_'+a[1],(-1 if a[2]=='L' else 1)
    return (n[:-2],(-1 if n[-1]=='L' else 1)) if n[-2:] in('_L','_R') else (n,0)
for S in (A,W):
    for k,d in S.items():
        for n,p in d.items():
            if (k,n)==('W13','doorA_L'): continue
            m,s=tk(n);s=-s if 0 else s;O.append((m if m not in('PS1',) else m,k,p,s))
O=[o if len(o)==4 else (*o,(1 if o[1]=='W5' else -1)) for o in O]
# foto belakang: kiri mobil tetap x negatif
nam=sorted({o[0] for o in O});ip={n:i for i,n in enumerate(nam)};cam=list(D);ic={c:i for i,c in enumerate(cam)}
nc=len(cam);WC=[c for c in cam if c[0]=='W'];spin=np.array([c[0]=='e' for c in cam])
P0=np.array([d['pos'] for d in D.values()]);R0=np.array([d['R'] for d in D.values()]);pp=np.array([d['pp'] for d in D.values()]);f0=np.array([d['f'] for d in D.values()],float)
X0=np.array([K['X'].get(n) or [0,0,0] for n in nam],float)
from tri import tri
for n in nam:
    if n not in K['X']:
        ob={o[1]:o[2] for o in O if o[0]==n};X0[ip[n]]=tri(ob)[0]
oi=np.array([ip[o[0]] for o in O]);oc=np.array([ic[o[1]] for o in O]);uv=np.array([o[2] for o in O],float);sg=np.array([o[3] for o in O],float)
wt=np.where(spin[oc],1.,.45)
def buka(v):
    i=0;fs=np.where(spin,f0[0]*np.exp(v[0]),f0);fs[~spin]=f0[~spin]*np.exp(v[1:1+len(WC)]);i=1+len(WC);h=v[i];i+=1
    pos=P0+v[i:i+3*nc].reshape(-1,3);i+=3*nc;R=Ro.from_rotvec(v[i:i+3*nc].reshape(-1,3)).as_matrix()@R0;i+=3*nc;return fs,h,pos,R,v[i:].reshape(-1,3)
def res(v,mentah=False):
    fs,h,pos,R,X=buka(v);Q=X[oi]*np.c_[sg,np.ones((len(sg),2))];q=np.einsum('nij,nj->ni',R[oc],np.c_[Q[:,0],-Q[:,1],Q[:,2]]-pos[oc]);e=pp[oc]+fs[oc][:,None]*q[:,:2]/q[:,2:]-uv
    if mentah:return e
    r=(e*wt[:,None]).ravel();c=np.array([0,-1.375]);dj=np.linalg.norm(pos[spin][:,:2]-c,axis=1)
    pr=[(pos[spin][:,2]-h)/.03,(dj-dj.mean())/.15,[v[0]/.05],v[1:1+len(WC)]/.1]
    # ukuran resmi: jarak sumbu dan jejak
    i=ip['hubF'];j=ip['hubR'];pr+=[[(X[i,1])/.002,(X[j,1]-2.75)/.002,(X[i,2]-.312)/.002,(X[j,2]-.312)/.002,(X[i,0]-.8205)/.003,(X[j,0]-.818)/.003]]
    return np.concatenate([r]+[np.ravel(p) for p in pr])
v0=np.concatenate([np.zeros(1+len(WC)),[1.45],np.zeros(6*nc),X0.ravel()])
from scipy.sparse import lil_matrix
s=least_squares(res,v0,loss='soft_l1',f_scale=2.,x_scale='jac',max_nfev=40)
fs,h,pos,R,X=buka(s.x);e=np.linalg.norm(res(s.x,True),axis=1)
print('tinggi kamera putar',round(h,3),'f',round(fs[0]),{c:round(fs[ic[c]]) for c in WC})
for c in cam: m=oc==ic[c];print(c,'rata %.1f maks %.1f (%s)'%(e[m].mean(),e[m].max(),O[np.where(m)[0][e[m].argmax()]][0]),np.round(pos[ic[c]],2))
print('buruk',[(O[i][0],O[i][1],round(e[i],1)) for i in np.argsort(-e)[:14]])
for n in nam: print(n,np.round(X[ip[n]],3),end='  ')
json.dump(dict(kamera={c:dict(f=float(fs[ic[c]]),pp=pp[ic[c]].tolist(),pos=pos[ic[c]].tolist(),R=R[ic[c]].tolist()) for c in cam},X={n:[abs(X[ip[n],0]),*X[ip[n],1:].tolist()] for n in nam}),open('../data/kamera2.json','w'))
