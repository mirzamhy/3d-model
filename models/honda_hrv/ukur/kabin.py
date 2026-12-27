"""Kamera tiga foto kabin: K0 (setir kanan, dari jok tengah), K1 (setir kiri dicerminkan), K2 (setir kanan, dari pintu pengemudi).
Diselesaikan bersama dari titik yang sama, simetri panel tengah, lingkar setir, dan pilar A bodi. python kabin.py [simpan]"""
import os,sys
os.environ.setdefault('OPENBLAS_NUM_THREADS','2')
import numpy as np,json
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rt
H=os.path.dirname(os.path.abspath(__file__));KS=np.array(json.load(open(H+'/../data/_dalam.json'))['KACAS'])
A=dict(
 K0=dict(lTL=(1027,396),lTR=(1542,398),lBR=(1542,690),lBL=(1019,687),haz=(1273,741),hzL=(1194,737),hzR=(1349,739),k1=(1096,894),k2=(1264,897),k3=(1437,898),vkL=(67,614),mrL=(933,830),emb0=(2174,785),kol=(1300,1256),gRL=(1222,1493),gRR=(1355,1495),gFR=(1375,1328)),
 K1=dict(lTL=(934,434),lTR=(1303,449),lBL=(923,652),haz=(1068,717),hzL=(1014,704),hzR=(1123,713),k1=(941,826),k2=(1050,845),k3=(1172,863),vkL=(407,538),vkR=(2426,739),dfR=(2282,585),dfL=(577,468),mrL=(852,756),mrR=(2404,971),sta=(2138,801),dial=(1466,728),
   pTL=(2102,1016),pTR=(2350,1057),pBR=(2336,1138),pBL=(2093,1094),emb1=(1606,859),kol=(1016,1127),gRL=(868,1308),gRR=(940,1338),gFR=(1085,1198)),
 K2=dict(haz=(1034,526),hzL=(991,516),hzR=(1074,528),k1=(947,609),k2=(1016,633),vkL=(623,320),vkR=(2046,648),dfR=(2045,495),dfL=(761,264),mrL=(887,540),mrR=(1984,874),sta=(1784,686),dial=(1336,558),pTL=(1791,880),pTR=(1985,948),pBR=(1966,1023),pBL=(1774,956),emb2=(1271,681),kol=(950,873),gRL=(797,999),gRR=(848,1026),gFR=(1010,942)))
G=dict(lTL=(-.12,.72,1.04),lTR=(.12,.72,1.04),lBR=(.12,.74,.90),lBL=(-.12,.74,.90),haz=(0,.75,.87),hzL=(-.035,.75,.87),hzR=(.035,.75,.87),k1=(-.08,.78,.80),k2=(0,.78,.80),k3=(.08,.78,.80),vkL=(-.62,.72,.95),vkR=(.62,.72,.95),dfR=(.58,.62,1.0),dfL=(-.58,.62,1.0),mrL=(-.17,.76,.83),mrR=(.60,.78,.80),
 sta=(.50,.74,.87),dial=(.20,.70,.92),pTL=(.50,.80,.76),pTR=(.62,.80,.76),pBR=(.62,.80,.70),pBL=(.50,.80,.70),emb0=(.36,.98,.90),emb1=(.36,.98,.90),emb2=(.36,.98,.90),kol=(0,.98,.68),gRL=(-.03,1.08,.60),gRR=(.04,1.08,.60),gFR=(.04,.93,.62))
KS_=dict(K0=[(-1,[(35,0),(120,210),(147,350-60),(211,401),(246,465)]),(1,[(2560,245),(2518,356),(2477,433),(2432,487)])],K1=[(-1,[(554,350),(603,405),(640,428)])],K2=[(1,[(1976,250),(2063,369)]),(-1,[(570,0),(700,100),(850,215)])])
RIM=dict(K0=[(1702,785),(1760,568),(1843,456),(1920,411),(2106,379),(2278,398),(2426,488),(1837,1070),(2165,1226)],K1=[(1206,890),(1690,404),(2128,798),(2048,561),(2106,670),(2074,990),(1952,1208)],K2=[(1400,313),(1025,690),(1082,492),(1190,372),(1649,630),(1580,414),(1514,354),(1358,1050),(1070,864),(1148,990)])
F=['K0','K1','K2'];N=3;K=sorted(G);ix={k:i for i,k in enumerate(K)};PP=np.array([(1280,853),(1280,853),(1280,720)],float);UK=[(2560,1706),(2560,1706),(2560,1440)]
C0=[(0.0,1.75,1.17),(.42,1.55,1.30),(.95,1.45,1.30)];E0=[(5,12,0),(24,17,0),(42,19,0)];f0=[1900,1700,1700]
def rot(yaw,pit,rol):
    R=np.array([[1,0,0],[0,0,-1],[0,1,0]],float);return Rt.from_euler('yxz',[yaw,pit,rol],degrees=True).as_matrix()@R
nK=len(K);a0=6*N;a1=a0+N;a2=a1+2*N;a3=a2+N;a4=a3+3*nK
def un(p): c=p[:a0].reshape(N,6);return c[:,:3],c[:,3:],np.exp(p[a0:a1]),PP+p[a1:a2].reshape(N,2)*100,p[a2:a3],p[a3:a4].reshape(-1,3),p[a4:]
def pr(i,P,c,e,f,pp,k1):
    P=np.atleast_2d(P);q=(P*[1,-1,1]-c[i]*[1,-1,1])@rot(*e[i]).T;h=q[:,:2]/np.maximum(q[:,2:],.05);return pp[i]+f[i]*h*(1+k1[i]*(h**2).sum(1))[:,None]
def jarak(Q,L):
    Q=np.array(Q,float)[:,None];a,b=L[:-1],L[1:];d=b-a;t=np.clip(((Q-a)*d).sum(2)/np.maximum((d**2).sum(1),1e-9),0,1);return np.min(np.linalg.norm(a+d*t[...,None]-Q,axis=2),1)
T=np.linspace(0,2*np.pi,73)
# w: kemiringan setir tiap foto (3), jarak bidang lingkar ke lambang, jari-jari, geser pilar x, z
def rim(X,w,i):
    c=X[ix['emb%d'%i]];th=np.radians(w[i]);b=np.array([0,-np.sin(th),np.cos(th)]);n=np.array([0,np.cos(th),np.sin(th)]);o=c-n*w[3]+b*w[7];return o+w[4]*(np.cos(T)[:,None]*[1,0,0]+np.sin(T)[:,None]*b)
def res(p,rinci=False):
    c,e,f,pp,k1,X,w=un(p);r=[];nm=[]
    for i,k in enumerate(F):
        n=list(A[k]);u=pr(i,X[[ix[a] for a in n]],c,e,f,pp,k1)-np.array([A[k][a] for a in n]);bb=np.array([.35 if a in('kol',) else 1. for a in n])[:,None];r.append((u*bb*.5).ravel());nm+=[(k,a,round(float(np.linalg.norm(q)),1)) for a,q in zip(n,u)]
        j=jarak(RIM[k],pr(i,rim(X,w,i),c,e,f,pp,k1));r.append(j*.35);nm+=[(k,'rim',round(float(v),1)) for v in j]
        for sx,Q in KS_[k]: j=jarak(Q,pr(i,(KS-[w[5],0,w[6]])*[sx,1,1],c,e,f,pp,k1));r.append(j*.35);nm+=[(k,'pilar',round(float(v),1)) for v in j]
    g=lambda a:X[ix[a]];m=[]
    m+=[g('haz')[0]*1500,g('k2')[0]*1500,(g('k1')[0]+g('k3')[0])*1500,(g('vkL')[0]+g('vkR')[0])*1200,(g('dfL')[0]+g('dfR')[0])*800]
    for a,b in(('lTL','lTR'),('lBL','lBR'),('k1','k3'),('k1','k2'),('hzL','hzR'),('vkL','vkR'),('dfL','dfR'),('gRL','gRR')):m+=[(g(a)[1]-g(b)[1])*1000,(g(a)[2]-g(b)[2])*1500]
    for a,b in(('lTL','lBL'),('lTR','lBR')):m+=[(g(a)[0]-g(b)[0])*1500]
    e0,e1,e2=(g('emb%d'%i) for i in range(3));m+=[(e0[0]-e1[0])*2000,(e0[0]-e2[0])*2000]+list((e0-e1)[1:]*100)+list((e0-e2)[1:]*100)
    m+=[(w[0]-w[1]),(w[0]-w[2]),(w[0]-23)*1.5,(w[3]-.02)*100,(w[4]-.186)*3000,(w[5]-.030)*150,(w[6]-.012)*150,w[7]*200]
    m+=list(e[:2,2]*1.)+list(p[a1:a2]*[4,4,4,4,8,8])+list(k1*20)+list((X-np.array([G[k] for k in K])).ravel()*3)
    r.append(np.array(m));r=np.concatenate(r);return (r,nm) if rinci else r
if __name__=='__main__':
    p=np.concatenate([np.concatenate([np.r_[C0[i],E0[i]] for i in range(N)]),np.log(f0),np.zeros(2*N),np.zeros(N),np.array([G[k] for k in K]).ravel(),[23,23,23,.02,.186,.030,.012,0]]);best=None
    for s in ((1,1),):
        q=p.copy()
        for i in range(N): q[6*i+3]*=s[0];q[6*i+4]*=s[1]
        try:
            for fs in(80,20,6):q=least_squares(res,q,loss='soft_l1',f_scale=fs,x_scale='jac',max_nfev=60).x
        except Exception as x: print(s,'gagal',x);continue
        v=np.abs(res(q)).sum();print(s,round(v))
        if best is None or v<best[0]:best=(v,q)
    p=best[1];r,nm=res(p,True);c,e,f,pp,k1,X,w=un(p)
    for i,k in enumerate(F):print(k,'pos',c[i].round(3),'sudut',e[i].round(1),'f',f[i].round(),'pp',pp[i].round(),'k1',k1[i].round(3))
    print('setir',w.round(3))
    for k in K:print(k,X[ix[k]].round(3).tolist(),end=' | ')
    print();print(sorted(nm,key=lambda t:-t[2])[:30])
    if 'simpan' in sys.argv:
        J=json.load(open(H+'/../data/kamera_akhir.json'))
        for i,k in enumerate(F):J['kamera'][k]=dict(f=f[i],pp=pp[i].tolist(),k1=k1[i],pos=(c[i]*[1,-1,1]).tolist(),R=rot(*e[i]).tolist(),ukuran=UK[i])
        json.dump(J,open(H+'/../data/kamera_akhir.json','w'));json.dump({k:X[ix[k]].tolist() for k in K}|{'setir':w.tolist()},open(H+'/../data/kabin_x.json','w'))
