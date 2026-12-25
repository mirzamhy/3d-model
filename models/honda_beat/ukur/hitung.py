"""Bundle adjustment 5 foto. Koordinat (x kanan, s ke belakang dari as depan, z atas), meter."""
import json,math,sys,numpy as np
from scipy.optimize import least_squares
from titik import P,PELEK,UKURAN,CERMIN
WB=1.255
XS=7.5   # jarak kamera S: rasio tinggi spion jauh/dekat (.914-.922) -> 6.6-7.4 m, tepi lantai sisi jauh -> 8-10 m; titik saja tidak bisa menguncinya
V=list('SABDK'); N=list(P); K=10
sig=dict(S=4.,A=1.3,B=1.3,D=1.,K=1.)
def rodr(r):
    t=np.linalg.norm(r)
    if t<1e-12:return np.eye(3)
    k=r/t;M=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]); return np.eye(3)+math.sin(t)*M+(1-math.cos(t))*M@M
def look(pos,tgt):
    f=np.array(tgt)-pos;f/=np.linalg.norm(f);up=np.array([0,0,1.]);r=-np.cross(f,up);r/=np.linalg.norm(r);u=up-(up@f)*f;u/=np.linalg.norm(u);return np.stack([r,-u,f])
T=np.array([0,.62,.5])
I={'S':([8,.66,.64],16100,(0,.66,.64)),'A':(T+4*np.array([.88,-.47,.1]),2300,T),'B':(T+4*np.array([.8,.6,.12]),2060,T),'D':(T+4*np.array([.88,-.47,.1]),1600,T),'K':(T+5*np.array([.97,-.2,.05]),1950,T)}
R0={v:look(np.array(I[v][0],float),I[v][2]) for v in V}
def pixm(v,p): return np.array([UKURAN[v][0]-p[0] if CERMIN[v] else p[0],p[1]],float)
OBS=[(i,k[0],k[1:]=='m',pixm(k[0],P[n][k])) for i,n in enumerate(N) for k in P[n] if k not in 'ch']
H=np.array([P[n].get('h',0) for n in N],bool);C=np.array([P[n].get('c',0) for n in N],bool)
G={v:(np.array([o[0] for o in OBS if o[1]==v]),np.array([-1. if o[2] else 1. for o in OBS if o[1]==v]),np.array([o[3] for o in OBS if o[1]==v])) for v in V}
def unp(q):
    cam={}
    for j,v in enumerate(V):
        c=q[j*K:j*K+K]; W,Hh=UKURAN[v]; cam[v]=(c[:3],rodr(c[3:6])@R0[v],math.exp(c[6]),c[7],W/2+c[8]*W,Hh/2+c[9]*W)
    g=q[len(V)*K:len(V)*K+6]   # RF, RR, r pelek, setengah lebar bibir, caster, trail
    return cam,g,q[len(V)*K+6:].reshape(-1,3)
def putar(X,a,g):
    ax=np.array([0,math.sin(g[4]),math.cos(g[4])]);p=np.array([0,-g[5],0.]); return p+(X-p)@rodr(ax*a).T
def pr(cam,v,X):
    p,R,f,a,cx,cy=cam[v];Y=(X-p)@R.T;return np.stack([cx+f*Y[:,0]/Y[:,2],cy+f*Y[:,1]/Y[:,2]],1)
TH=np.linspace(0,2*math.pi,240,endpoint=False)
def ekstrem(p):
    o=[]
    for k,s in ((0,-1),(0,1),(1,-1),(1,1)):
        y=p[:,k]*s;i=int(np.argmax(y));a,b,c=y[i-1],y[i],y[(i+1)%len(y)];o.append(s*(b+(a-c)**2/(8*(2*b-a-c))))
    return o
def res(q,det=False):
    cam,g,X=unp(q);r=[];D={}
    for v in V:
        i,sx,px=G[v];Y=X[i]*np.stack([sx,np.ones_like(sx),np.ones_like(sx)],1);h=H[i];Y=np.where(h[:,None],putar(Y,cam[v][3],g),Y);e=pr(cam,v,Y)-px;r.append((e/sig[v]).ravel())
        if det:
            for a,b,x in zip(i,sx,e):D[N[a],v+('m' if b<0 else '')]=x
    for (v,w),L in PELEK.items():
        Y=np.stack([np.full(240,g[3]),(0 if w=='dpn' else WB)+g[2]*np.cos(TH),(g[0] if w=='dpn' else g[1])+g[2]*np.sin(TH)],1)
        if w=='dpn':Y=putar(Y,cam[v][3],g)
        e=ekstrem(pr(cam,v,Y));W=UKURAN[v][0]
        if CERMIN[v]:e=[W-e[1],W-e[0],e[2],e[3]]
        for k in range(4):
            if L[k] is not None:r.append([(e[k]-L[k])/sig[v]*2]);D['pelek_'+w+'LRTB'[k],v]=np.array([e[k]-L[k],0])
    r.append([(q[0]-XS)/.03])
    r.append(np.where(C,X[:,0]/.0005,X[:,0]*.5))
    r.append((g-[.2490,.2515,.1895,.037,math.radians(26.5),.080])/[.002,.002,.0015,.003,math.radians(.6),.004])
    for j,v in enumerate(V):
        c=q[j*K:j*K+K];r.append(np.r_[c[3:6]/.6,(c[6]-math.log(I[v][1]))/(5. if v=='S' else .5),c[7]/(.15 if v=='S' else .5),c[8:]/.05])
    r=np.concatenate(r);return (r,D,cam,g,X) if det else r
q=[]
for v in V:q+=[*I[v][0],0,0,0,math.log(I[v][1]),0,0,0]
q+=[.2490,.2515,.1895,.037,math.radians(26.5),.080]
for n in N:
    d=P[n];u=d.get('S');q+=[0. if d.get('c') else .15,(3329-u[0])/2014 if u else .1,.249+(2795-u[1])/2014 if u else .7]
q=np.array(q,float)
import os
if os.path.exists('awal.npz') and '--ulang' not in sys.argv:
    z=np.load('awal.npz',allow_pickle=False);nn=list(z['nama']);q[:len(V)*K+6]=z['q'][:len(V)*K+6]
    for i,n in enumerate(N):
        if n in nn:j=nn.index(n);q[len(V)*K+6+3*i:len(V)*K+9+3*i]=z['q'][len(V)*K+6+3*j:len(V)*K+9+3*j]
if abs(q[0]-XS)>.2:k=XS/q[0];q[1]=.62+(q[1]-.62)*k;q[2]=.5+(q[2]-.5)*k;q[0]=XS;q[6]+=math.log(k)
for f in ((3.,) if os.path.exists('awal.npz') else (50.,8.,2.5)):
    b=least_squares(res,q,loss='soft_l1',f_scale=f,max_nfev=60,x_scale='jac');q=b.x;print('biaya',f,round(b.cost,1),b.nfev)
np.savez('awal.npz',q=q,nama=np.array(N));r,D,cam,g,X=res(q,True)
print('RF %.4f RR %.4f pelek %.4f bibir %.4f caster %.2f trail %.3f'%(*g[:4],math.degrees(g[4]),g[5]))
for v in V:
    e=np.array([np.hypot(*D[k]) for k in D if k[1][0]==v]);c=cam[v];print(v,'rms %.1f maks %.1f'%(math.sqrt((e**2).mean()),e.max()),'pos',c[0].round(2),'f %.0f setang %.1f pp %.0f %.0f'%(c[2],math.degrees(c[3]),c[4]-UKURAN[v][0]/2,c[5]-UKURAN[v][1]/2))
J=b.jac;sd=np.sqrt(np.diag(np.linalg.pinv(J.T@J)))[len(V)*K+6:].reshape(-1,3)*1000
for i,n in enumerate(N):print(f'{n:10s} x{X[i][0]:7.3f} s{X[i][1]:7.3f} z{X[i][2]:7.3f} ±{sd[i][0]:3.0f},{sd[i][1]:3.0f},{sd[i][2]:3.0f} ',' '.join(f'{k[1]}:{np.hypot(*D[k]):.0f}' for k in D if k[0]==n))
print({k:round(float(D[k][0]),1) for k in D if k[0].startswith('pelek')})
json.dump(dict(titik={n:X[i].round(4).tolist() for i,n in enumerate(N)},ban=dict(zip(('RF','RR','rim','bibir','caster','trail'),map(float,g))),
 kamera={v:dict(pos=cam[v][0].tolist(),R=cam[v][1].tolist(),f=cam[v][2],setang=cam[v][3],pp=[cam[v][4],cam[v][5]],ukuran=UKURAN[v],cermin=bool(CERMIN[v])) for v in V}),open('hasil.json','w'),indent=1)
