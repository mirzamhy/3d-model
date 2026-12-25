import json,math,numpy as np
from scipy.optimize import least_squares
from titik import P,RODA,UKURAN
WB,RF,RR=1.277,.2578,.2618; CAS=math.radians(26.5); TR=.085
V=list('FSAB'); names=list(P)
sig=dict(F=1.5,S=1.0,A=2.5,B=2.5)       # ketelitian baca piksel
def rodr(r):
    t=np.linalg.norm(r)
    if t<1e-12:return np.eye(3)
    k=r/t;K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]])
    return np.eye(3)+math.sin(t)*K+(1-math.cos(t))*K@K
def look(pos,tgt):                      # dunia (x kanan motor, s ke belakang, z atas)
    f=(tgt-pos);f/=np.linalg.norm(f);up=np.array([0,0,1.])
    # (x,s,z): x kanan, s belakang, z atas -> tangan kanan? x × s = z  ya
    r=-np.cross(f,up);r/=np.linalg.norm(r);u=up-(up@f)*f;u/=np.linalg.norm(u)   # sumbu (x,s,z) kidal
    return np.stack([r,-u,f])
init={'F':([0,-4.2,1.0],3800.),'S':([4.8,-0.9,.75],2050.),'A':([2.157,-.849,.923],1761.),'B':([3.395,-1.52,.79],2400.)}
T0=np.array([0,.55,.55])
R0={v:look(np.array(init[v][0],float),T0 if v!='F' else np.array([0,0,.75])) for v in V}
axd=np.array([0,math.sin(CAS),math.cos(CAS)]); axp=np.array([0,-TR,0.])
def steer(X,a): return axp+(rodr(axd*a)@(X-axp).T).T if X.ndim>1 else axp+rodr(axd*a)@(X-axp)
def unpack(q):
    cam={}
    for i,v in enumerate(V):
        c=q[i*8:(i+1)*8]; cam[v]=(c[:3],rodr(c[3:6])@R0[v],math.exp(c[6]),c[7] if v!='F' else 0.)
    return cam,q[32:].reshape(-1,3)
def proj(v,cam,X,h):
    pos,R,f,a=cam[v]
    if h: X=steer(X,a if v!='B' else a)
    Y=R@(X-pos); W,H=UKURAN[v]
    return np.array([W/2+f*Y[0]/Y[2],H/2+f*Y[1]/Y[2]])
def pix(v,p):
    u,w=p
    if v=='B': u=UKURAN['B'][0]-u
    # F: sisi kanan motor = kiri gambar, sudah sesuai
    return np.array([u,w],float)
OBS=[(i,v) for i,n in enumerate(names) for v in V if v in P[n]]
IDX={v:np.array([i for i,w in OBS if w==v]) for v in V}
PIX={v:np.array([pix(v,P[names[i]][v]) for i in IDX[v]]) for v in V}
HH=np.array([P[n].get('h',0) for n in names],bool); CC=np.array([P[n].get('c',0) for n in names],bool)
def projm(v,cam,X,h):
    pos,R,f,a=cam[v]
    X=np.where(h[:,None],steer(X,a),X); Y=(X-pos)@R.T; W,H=UKURAN[v]
    return np.stack([W/2+f*Y[:,0]/Y[:,2],H/2+f*Y[:,1]/Y[:,2]],1)
RX={'dpn':np.array([[0,0,RF]]),'blk':np.array([[0,WB,RR]])}
def res(q,det=False):
    cam,X=unpack(q);r=[];D={}
    for v in V:
        e=projm(v,cam,X[IDX[v]],HH[IDX[v]])-PIX[v]; r.append((e/sig[v]).ravel())
        if det:
            for i,x in zip(IDX[v],e): D[names[i],v]=x
    r.append(X[:,0]/np.where(CC,.0005,.5))
    for k in RODA:
        for v,p in RODA[k].items():
            e=(projm(v,cam,RX[k],np.array([False]))-pix(v,p))[0]; D['roda_'+k,v]=e; r.append(e/(1.5 if v=='S' else 4))
    for i,v in enumerate(V):
        c=q[i*8:(i+1)*8]
        r.append(np.r_[c[3:6]/.6,(c[6]-math.log(init[v][1]))/.6,c[7]/.4,(c[0]/.02 if v=='F' else 0)])
    r=np.concatenate(r); return (r,D,cam,X) if det else r
def pola():
    from scipy.sparse import lil_matrix
    n=len(q);rows=len(res(np.array(q)));M=lil_matrix((rows,n),dtype=int);k=0
    for j,v in enumerate(V):
        for i in IDX[v]:
            for t in (0,1): M[k,j*8:j*8+8]=1; M[k,32+3*i:35+3*i]=1; k+=1
    for i in range(len(names)): M[k,32+3*i]=1;k+=1
    for kk in RODA:
        for v in RODA[kk]:
            j=V.index(v)
            for t in (0,1): M[k,j*8:j*8+8]=1;k+=1
    for j in range(4): M[k:k+6,j*8:j*8+8]=1;k+=6
    assert k==rows,(k,rows); return M
# awal: titik di bidang x=0.15
q=[]
for v in V: q+=[*init[v][0],0,0,0,math.log(init[v][1]),0.]
import itertools
for n in names:
    d=P[n];u=d.get('S') or None
    s=(747-u[0])/416. if u else .25; z=RF+(402-u[1])/435. if u else 1.05
    q+=[0. if d.get('c') else .18,s,z]
best=least_squares(res,np.array(q),loss='soft_l1',f_scale=2.,max_nfev=300,jac_sparsity=pola(),x_scale='jac',tr_solver='lsmr')
r,D,cam,X=res(best.x,True)
print('cost',best.cost)
for v in V:
    e=np.array([np.hypot(*D[k]) for k in D if k[1]==v]); print(v,'rms %.1f maks %.1f px'%(math.sqrt((e**2).mean()),e.max()),'pos',cam[v][0].round(2),'f %.0f'%cam[v][2],'setang %.1f'%math.degrees(cam[v][3]))
J=best.jac.toarray();C=np.linalg.pinv(J.T@J);sd=np.sqrt(np.diag(C))[32:].reshape(-1,3)*1000
for i,n in enumerate(names):
    print(f'{n:16s} x{X[i][0]:7.3f} s{X[i][1]:7.3f} z{X[i][2]:7.3f}  ±{sd[i][0]:3.0f},{sd[i][1]:3.0f},{sd[i][2]:3.0f} mm  ',' '.join(f'{v}:{np.hypot(*D[n,v]):.0f}' for v in V if (n,v) in D))
json.dump(dict(titik={n:X[i].round(4).tolist() for i,n in enumerate(names)},
  kamera={v:dict(pos=cam[v][0].tolist(),R=cam[v][1].tolist(),f=cam[v][2],setang=cam[v][3],ukuran=UKURAN[v],cermin=v=='B') for v in V}),open('hasil.json','w'),indent=1)
