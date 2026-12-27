"""Garis 3D dari jejak beberapa foto + setel halus kamera. python garis.py info.json [putaran]  -> data/garis.json, data/kamera2.json
Tiap garis = titik kontrol spline; sisa = jarak jejak foto ke proyeksi garis (tegak lurus)."""
import numpy as np,json,os,sys,time
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
from scipy.interpolate import BSpline
from scipy.spatial.transform import Rotation as Rt
from titik import A
HD=os.path.dirname(os.path.abspath(__file__))+'/../data/';D=json.load(open(HD+'kamera.json'));KM=D['kamera'];F=sorted(KM);INF=json.load(open(sys.argv[1]));PP={f:np.array(INF[f]['pp'],float) for f in F};J=json.load(open(HD+'jejak.json'));XP={k:np.array(v) for k,v in D['X'].items()}
XP['antT'][0]=0
DEPAN=set();BLK=set();LINTANG={'atapD','kapF','bagB','bbA'}
KIRI={'F1':-1,'F2':-1,'F4':-1,'F5':-1,'F9':-1,'G1':-1,'G2':-1,'F0':1,'F3':1,'F7':1,'F8':1,'F6':-1}
BR=lambda f:.45 if f in('F1','F2','F3','F4','F5','F6','F7') else .8
cam={f:np.r_[Rt.from_matrix(np.array(KM[f]['R'])).as_rotvec(),KM[f]['pos'],np.log(KM[f]['f']),(np.array(KM[f]['pp'])-PP[f])/100,KM[f]['k1']] for f in F}
def pr(c,f,Q):
    q=(np.c_[Q[:,0],-Q[:,1],Q[:,2]]-c[3:6])@Rt.from_rotvec(c[:3]).as_matrix().T;h=q[:,:2]/q[:,2:];r2=(h**2).sum(1);return PP[f]+c[7:9]*100+np.exp(c[6])*h*(1+c[9]*r2)[:,None]
def sinar(c,f,uv):
    h=(np.atleast_2d(uv)-PP[f]-c[7:9]*100)/np.exp(c[6]);g=h.copy()
    for _ in range(12):g=h/(1+c[9]*(g**2).sum(1))[:,None]
    d=np.c_[g,np.ones(len(g))]@Rt.from_rotvec(c[:3]).as_matrix();o=c[3:6];return np.array([o[0],-o[1],o[2]]),d*[1,-1,1]
# n = titik kontrol; ujung = titik sudut di awal/akhir; bid = bidang awal; tengah = garis lintang simetris (ujung bebas)
def bs(m,n):
    k=min(3,m-1);t=np.r_[np.zeros(k),np.linspace(0,1,m-k+1),np.ones(k)];u=np.linspace(0,1,n);return np.nan_to_num(np.stack([BSpline(t,np.eye(m)[i],k)(np.minimum(u,1-1e-9)) for i in range(m)],1))
SISIX=lambda s,z:np.where(z<1.08,.80+.05*np.clip((1.0-z)/.6,0,1),.80-.56*(z-1.08))
def awal(n,f,L,m):
    """Perkiraan pertama: potong sinar satu foto dengan bidang samping, atau bidang lewat titik sudut."""
    o,d=sinar(cam[f[:2]],f[:2],L);sg=KIRI[f[:2]]
    if n in('kapF','atapD') or n in DEPAN or n in BLK:
        P=[];T=np.linspace(.2,30,6000)
        for dd in d:
            Q=o+dd/np.linalg.norm(dd)*T[:,None];x,s,z=np.abs(Q[:,0]),Q[:,1],Q[:,2]
            if n=='atapD':g=s-(.80+.25*(x/.58)**2)
            elif n in('kapF',) or n in DEPAN:g=s-(-.90+.40*(x/.8)**2.2+.35*np.maximum(z-.75,0)/.2*.5)
            elif n=='bbA':g=s-(3.40-.35*(x/.8)**3)
            else:g=s-(3.40-.30*(x/.75)**3-np.maximum(z-1.02,0)*1.75)
            i=np.where(np.sign(g[1:])!=np.sign(g[:-1]))[0];P.append(Q[i[0]] if len(i) else [np.nan]*3)
        P=np.array(P);P=P[~np.isnan(P[:,0])]
    else:
        x=np.full(len(L),.82)
        for _ in range(30):t=(sg*x-o[0])/d[:,0];P=o+d*t[:,None];x=.5*x+.5*SISIX(P[:,1],P[:,2])
    P=P.copy()
    if n not in LINTANG:P[:,0]=np.abs(P[:,0])
    c=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];u=np.linspace(0,c[-1],60);Q=np.stack([np.interp(u,c,P[:,i]) for i in range(3)],1);
    if n in LINTANG and n in SIM and abs(Q[0,0]+Q[-1,0])>.12:      # jejak hanya sebagian: lengkapi dengan cermin
        i=0 if abs(Q[0,0])>abs(Q[-1,0]) else -1;Q=Q if i==0 else Q[::-1];sg=np.sign(Q[0,0]);H=Q[Q[:,0]*sg>.01];Q=np.vstack([H,(H*[-1,1,1])[::-1]]);c=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))];u=np.linspace(0,c[-1],60);Q=np.stack([np.interp(u,c,Q[:,i]) for i in range(3)],1)
    a,b=UJ.get(n,(None,None))
    if a and np.linalg.norm(Q[-1]-XP[a])<np.linalg.norm(Q[0]-XP[a]):Q=Q[::-1]
    return np.linalg.lstsq(bs(m,60),Q,rcond=None)[0]
LAM={};S0={};LEWAT={};SIM={'atapD'}
NK=dict(pintuA=6,pintuB=5,pintuC=6,pbawah=5,kelW=6,kelT=12,arD=10,arB=11,kap=7,kapF=7,kacaS=4,atapD=6,smF=4,smt=4,spS=6,bagA=6,bagB=14,bbA=9)
UJ=dict(pintuB=('pBt','pBb'),pintuA=('pAt',None),kap=('hoC','kpC'),kacaS=('wsT','hoK'),smF=('lpS','spA'),smt=('smT','smB'),bagA=('spB',None),bagB=('tlB',None),spS=('spC','spB'),kelT=('dloR','pAt'),pintuC=('pCt',None))
exec(open(os.path.dirname(os.path.abspath(__file__))+'/garis_x.py',encoding='utf8').read()) if os.path.exists(os.path.dirname(os.path.abspath(__file__))+'/garis_x.py') else None
def kaki(U,L,tepi=1.):
    a,b=L[:-1],L[1:];ab=b-a;t_=((U[:,None]-a)*ab).sum(2)/np.maximum((ab**2).sum(1),1e-9);t=np.clip(t_,0,1);d=np.linalg.norm(U[:,None]-(a+ab*t[...,None]),axis=2);k=d.argmin(1);r=np.arange(len(U));g=ab[k]/np.maximum(np.linalg.norm(ab[k],axis=1),1e-9)[:,None];return k,t[r,k],np.c_[-g[:,1],g[:,0]],d[r,k]
def rob(r,s):return np.sign(r)*s*np.sqrt(2*(np.sqrt(1+(r/s)**2)-1))
C={}
def cocok(n,cm,C0,put=8):
    """Satu garis, kamera tetap."""
    m=len(C0);B=bs(m,80);V=J[n];Q=C0.copy()
    for it in range(put):
        P=B@Q;W=[]
        for f,L in V.items():
            k0=f[:2];sg=(KIRI[k0] if n not in LINTANG else 1);u=pr(cm[k0],k0,P*[sg,1,1]);L=np.array(L);k,t,nn,d=kaki(L,u);W.append((k0,sg,L,k,t,nn))
        def res(q):
            Q_=q.reshape(-1,3);P=B@Q_;o=[]
            for k0,sg,L,k,t,nn in W:
                X=(P[k]*(1-t[:,None])+P[k+1]*t[:,None])*[sg,1,1];w=BR(k0)*np.sqrt(12/len(L));e=pr(cm[k0],k0,X)-L;o.append(rob((e*nn).sum(1),2.)*w)
                g=np.c_[nn[:,1],-nn[:,0]];uj=np.array([0,len(L)-1]);et=(e*g).sum(1)[uj];o.append(rob(et,4.)*.12)
            d2=np.diff(Q_,2,axis=0);d3=np.diff(Q_,3,axis=0) if m>4 else d2*0;o.append((d2*LAM.get(n,1.)).ravel()*3);o.append((d3*30*LAM.get(n,1.)).ravel());l=np.linalg.norm(np.diff(Q_,axis=0),axis=1);o.append((l-l.mean())*4)
            for i,p in zip((0,-1),UJ.get(n,(None,None))):
                if p:o.append((Q_[i]-XP[p])*60)
            for p in LEWAT.get(n,()):
                q_=XP[p];o.append((P[np.linalg.norm(P-q_,axis=1).argsort()[:2]].mean(0)-q_)*50)
            if n in LINTANG:
                x=P[:,0]
                if n in S0:o.append((P[np.abs(P[:,0]).argsort()[:4],1]-S0[n])*60)
                if n in SIM:P2=P[::-1]*[-1,1,1];o.append(((P-P2)[::6]*60).ravel())
            o.append(((Q_-C0)*.5).ravel());return np.concatenate(o)
        Q=least_squares(res,Q.ravel(),max_nfev=12,x_scale='jac').x.reshape(-1,3)
    return Q
def sisa(n,cm,Q):
    P=bs(len(Q),120)@Q;o={}
    for f,L in J[n].items():k0=f[:2];sg=(KIRI[k0] if n not in LINTANG else 1);k,t,nn,d=kaki(np.array(L),pr(cm[k0],k0,P*[sg,1,1]));o[f]=d
    return o
def setel(cm):
    """Kamera disetel ulang per foto dengan titik sudut dan semua garis (garis 3D tetap)."""
    o={}
    for f in F:
        T=[(XP[n[:-2] if n[-2:] in('_L','_R') else n]*[(-1 if n[-2:]=='_L' else 1),1,1],u) for n,u in A[f].items()];X=np.array([t[0] for t in T]);U=np.array([t[1] for t in T]);S=[]
        for n,Q in C.items():
            for g,L in J[n].items():
                if g[:2]==f:sg=KIRI[f] if n not in LINTANG else 1;S.append((bs(len(Q),100)@Q*[sg,1,1],np.array(L)))
        c=cm[f].copy();c0=c.copy()
        for _ in range(6):
            W=[(P,L,*kaki(L,pr(c,f,P))[:3]) for P,L in S]
            def res(q):
                e=[rob((pr(q,f,X)-U).ravel(),2.5)*BR(f)*.6]
                for P,L,k,t,nn in W:e.append(rob(((pr(q,f,P[k]*(1-t[:,None])+P[k+1]*t[:,None])-L)*nn).sum(1),2.)*BR(f)*np.sqrt(10/len(L)))
                return np.concatenate(e+[(q[7:9]-c0[7:9])*4,(q[9:]-c0[9:])*30,(q[6:7]-c0[6:7])*30])
            c=least_squares(res,c,x_scale='jac',max_nfev=15).x
        o[f]=c
    return o
def titik3(cm):
    """Titik sudut disetel ulang dari semua foto."""
    for n in XP:
        O=[(f,(-1 if k[-2:]=='_L' else 1 if k[-2:]=='_R' else 0),np.array(u)) for f in F for k,u in A[f].items() if (k[:-2] if k[-2:] in('_L','_R') else k)==n]
        if len(O)<2:continue
        def res(x):return np.concatenate([rob((pr(cm[f],f,np.array([[x[0]*(sg or 0),x[1],x[2]]]))[0]-u),2.)*BR(f) for f,sg,u in O]+[(x-XP[n])*2])
        XP[n]=least_squares(res,XP[n],x_scale=[.1,.1,.1]).x
        if n in('emF','emR','antT'):XP[n][0]=0
    h,b=XP['hubF'],XP['hubR'];return h,b
def _kerja(a):
    global XP,J;n,cm,C0,put,xp=a;XP=xp;return n,cocok(n,cm,C0,put)
if __name__=='__main__':
    from multiprocessing import Pool;pool=Pool(6)
    t0=time.time();cm=cam;PU=int(sys.argv[2]) if len(sys.argv)>2 else 3
    HANYA=sys.argv[3].split(',') if len(sys.argv)>3 else None
    if HANYA:J=dict((n,J[n]) for n in HANYA)
    for n,V in J.items():
        f=max(V,key=lambda f:np.linalg.norm(np.diff(np.array(V[f]),axis=0),axis=1).sum()*BR(f[:2]));C[n]=awal(n,f,np.array(V[f]),NK.get(n,7))
    for it in range(PU):
        C.update(pool.map(_kerja,[(n,cm,C[n],8 if it==0 else 3,XP) for n in sorted(C,key=lambda n:-NK.get(n,7))],1))
        e={n:sisa(n,cm,C[n]) for n in C};print(it,'median garis %.2f'%np.median(np.concatenate([np.concatenate(list(v.values())) for v in e.values()])),'%.0fs'%(time.time()-t0),flush=True)
        if it<PU-1:cm=setel(cm);h,b=titik3(cm)
    # samakan poros: gerak kaku + skala supaya (0,.330) dan (2.610,.330)
    h,b=XP['hubF'],XP['hubR'];v=(b-h)[1:];sk=2.61/np.linalg.norm(v);an=np.arctan2(v[1],v[0]);ca,sa=np.cos(-an),np.sin(-an)
    def U(P):P=np.array(P,float);a=P[...,1]-h[1];c=P[...,2]-h[2];return np.stack([P[...,0]*sk,(a*ca-c*sa)*sk,(a*sa+c*ca)*sk+.330],-1)
    KO={}
    for f in F:
        c=cm[f];p0=c[3:6]*[1,-1,1];M=np.stack([U(p0+a)-U(p0) for a in np.eye(3)],1)/sk;E=np.diag([1,-1,1.]);R=Rt.from_rotvec(c[:3]).as_matrix()@(E@M.T@E);KO[f]=dict(f=float(np.exp(c[6])),pp=(PP[f]+c[7:9]*100).tolist(),k1=float(c[9]),pos=(U(p0)*[1,-1,1]).tolist(),R=R.tolist(),ukuran=INF[f]['ukuran'])
    print('putar %.3f derajat skala %.4f'%(np.degrees(an),sk))
    for n in C:print(n,' '.join('%s:%.1f'%(f,d.mean()) for f,d in e[n].items()),end=' | ')
    print();[print(n,' '.join('(%.3f %.2f %.3f)'%tuple(q) for q in U(bs(len(C[n]),9)@C[n]))) for n in C]
    json.dump(dict(kamera=KO,X={k:U(v).tolist() for k,v in XP.items()}),open(HD+'kamera2.json','w'));json.dump({n:dict(P=U(bs(len(Q),90)@Q).tolist()) for n,Q in C.items()},open(HD+'garis.json','w'));print('%.0fs'%(time.time()-t0));print({k:U(v).round(3).tolist() for k,v in XP.items()})
