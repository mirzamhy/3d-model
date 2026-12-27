"""Kamera foto kabin K0 (dasbor, 1860x1240) dan K1 (kabin utuh, 1280x853) dari titik bersama, layar 7 inci, lingkar setir, dan garis pilar A bodi. python kabin.py"""
import os,sys
os.environ.setdefault('OPENBLAS_NUM_THREADS','2')
import numpy as np,json
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rt
H=os.path.dirname(os.path.abspath(__file__));KS=np.array(json.load(open(H+'/../data/_dalam.json'))['KACAS'])
A=dict(
 K0=dict(mKi=(427,293),mSi=(903,296),mUj=(974,206),lTL=(460,335),lTR=(775,343),lBR=(757,526),lBL=(438,509),sTL=(471,351),sTR=(730,361),sBR=(716,504),sBL=(457,488),haz=(836,380),sek=(692,291),bnL=(545,857),bnR=(822,884),
   tx1=(300,412),tx2=(374,523),gb1=(152,692),gb0=(10,606),spd=(1279,371),tac=(1058,402),mid=(1504,412),rk=(1614,221),rks=(1690,341),vnL=(478,226),glR=(728,1140),pKi=(432,537),h2=(1237,511),pdA=(1216,1033),pdB=(1218,1105)),
 K1=dict(mKi=(424,373),mSi=(683,358),mUj=(713,304),lTL=(449,392),lTR=(622,388),lBR=(625,487),lBL=(449,491),sTL=(458,401),sTR=(602,398),sBR=(603,474),sBL=(459,480),haz=(653,404),sek=(569,365),bnL=(508,614),bnR=(640,616),
   tx1=(368,434),tx2=(415,497),gb1=(283,572),gb0=(191,543),spd=(840,372),tac=(737,392),mid=(938,387),rk=(1030,328),rks=(1068,371),vnL=(447,325),glR=(615,756),glL=(522,756),pKi=(433,497),h1=(954,485),pdA=(753,613),pdB=(757,637)))
G=dict(mKi=(-.17,.62,1.0),mSi=(.14,.62,1.0),mUj=(.17,.6,1.06),lTL=(-.13,.62,.98),lTR=(.07,.62,.98),lBR=(.07,.64,.88),lBL=(-.13,.64,.88),sTL=(-.12,.62,.97),sTR=(.04,.62,.97),sBR=(.04,.64,.89),sBL=(-.12,.64,.89),haz=(.1,.62,.96),sek=(0,.62,1.),bnL=(-.08,.7,.7),bnR=(.08,.7,.7),tx1=(-.25,.6,.93),tx2=(-.18,.62,.85),gb1=(-.35,.62,.8),gb0=(-.45,.62,.82),spd=(.33,.6,1.),tac=(.22,.6,.98),mid=(.45,.6,.98),rk=(.55,.6,1.05),rks=(.58,.6,1.),vnL=(-.15,.6,1.05),glR=(.05,.85,.55),glL=(-.05,.85,.55),pKi=(-.17,.65,.87),h2=(.36,.85,.93),h1=(.36,.85,.93),pdA=(.30,.45,.45),pdB=(.30,.45,.40))
KS_=dict(K0=[],K1=[(5,138),(50,176),(100,216),(145,250),(1000,256),(1050,217),(1100,179),(1130,157)])
RIM=dict(K0=[(848,500),(1665,517),(1255,127),(1255,905),(960,245),(1560,250),(955,765),(1560,775)],K1=[(735,490),(945,270),(955,694),(790,330),(785,650)])
F=['K0','K1'];K=sorted(G);ix={k:i for i,k in enumerate(K)};PP=np.array([(930,620),(567,425)],float)
C0=[(.15,1.55,1.12),(0,1.75,1.18)];f0=[1500,800]
def rot(yaw,pit,rol):
    # dasar: x kanan, y bawah gambar, z ke depan (Blender +y)
    R=np.array([[1,0,0],[0,0,-1],[0,1,0]],float);return Rt.from_euler('yxz',[yaw,pit,rol],degrees=True).as_matrix()@R
nK=len(K)
ZK=float(os.environ.get('ZK','1.12'))
def un(p):
    c=p[:12].reshape(2,6);return c[:,:3],c[:,3:],np.exp(p[12:14]),PP+p[14:18].reshape(2,2)*100,p[18:20],p[20:20+3*nK].reshape(-1,3),p[20+3*nK:]
def pr(i,P,c,e,f,pp,k1):
    P=np.atleast_2d(P);q=(P*[1,-1,1]-c[i]*[1,-1,1])@rot(*e[i]).T;h=q[:,:2]/q[:,2:];return pp[i]+f[i]*h*(1+k1[i]*(h**2).sum(1))[:,None]
def jarak(Q,L):
    Q=np.array(Q,float)[:,None];a,b=L[:-1],L[1:];d=b-a;t=np.clip(((Q-a)*d).sum(2)/(d**2).sum(1),0,1);return np.min(np.linalg.norm(a+d*t[...,None]-Q,axis=2),1)
T=np.linspace(0,2*np.pi,73)
def rim(X,w,i):
    c=X[ix['h2' if i==0 else 'h1']];th=np.radians(w[i]);b=np.array([0,-np.sin(th)*1.,np.cos(th)]);n=np.array([0,np.cos(th),np.sin(th)]);o=c-n*w[2];return o+w[3]*(np.cos(T)[:,None]*[1,0,0]+np.sin(T)[:,None]*b)
def res(p,rinci=False):
    c,e,f,pp,k1,X,w=un(p);r=[];nm=[]
    for i,k in enumerate(F):
        n=list(A[k]);u=pr(i,X[[ix[a] for a in n]],c,e,f,pp,k1)-np.array([A[k][a] for a in n]);r.append((u*(.5 if i==0 else 1)).ravel());nm+=[(k,a,round(float(np.linalg.norm(q)),1)) for a,q in zip(n,u)]
        L=pr(i,rim(X,w,i),c,e,f,pp,k1);j=jarak(RIM[k],L);r.append(j*(.4 if i==0 else .8));nm+=[(k,'rim',round(float(v),1)) for v in j]
        if KS_[k]:
            for sx,Q in((-1,KS_[k][:4]),(1,KS_[k][4:])):
                L=pr(i,(KS-[.028,0,.012])*[sx,1,1],c,e,f,pp,k1);j=jarak(Q,L);r.append(j*.5);nm+=[(k,'pilar',round(float(v),1)) for v in j]
    g=lambda a:X[ix[a]];m=[]
    m+=[(np.linalg.norm(g('sTR')-g('sTL'))-.154)*3000,(np.linalg.norm(g('sBR')-g('sBL'))-.154)*3000,(np.linalg.norm(g('sTL')-g('sBL'))-.087)*2000]
    m+=[g('sek')[0]*2000,(g('glR')[0]+g('glL')[0])*1500,(g('glR')[2]-g('glL')[2])*2000,(g('glR')[1]-g('glL')[1])*2000]
    for a,b in(('lTL','lTR'),('lBL','lBR'),('sTL','sTR'),('sBL','sBR')):m+=[(g(a)[1]-g(b)[1])*1500,(g(a)[2]-g(b)[2])*1500]
    for a,b in(('lTL','lBL'),('lTR','lBR'),('sTL','sBL'),('sTR','sBR')):m+=[(g(a)[0]-g(b)[0])*1500]
    m+=[(g('mSi')[1]-g('sek')[1])*300,(g('spd')[1]-g('tac')[1])*600,(g('spd')[1]-g('mid')[1])*600,(g('bnL')[1]-g('bnR')[1])*800,(g('bnL')[2]-g('bnR')[2])*800,(g('haz')[1]-g('lTR')[1]+.0)*300]
    m+=[(g('h1')[0]-g('h2')[0])*2000,(g('h1')[1]-g('h2')[1])*150,(g('h1')[2]-g('h2')[2])*150,(w[0]-w[1])*.5,(w[0]-24)*2,(w[2]-.0)*60,(w[3]-.185)*3000]
    m+=[(c[0,2]-ZK)*400];m+=list(e[:,2]*1.)+list(p[14:16]*5)+list(p[16:18]*8)+list(k1*[60,20])+list((X-np.array([G[k] for k in K])).ravel()*4)
    r.append(np.array(m));r=np.concatenate(r);return (r,nm) if rinci else r
if __name__=='__main__':
    p=np.concatenate([np.concatenate([np.r_[C0[i],0,-12,0] for i in range(2)]),np.log(f0),np.zeros(4),np.zeros(2),np.array([G[k] for k in K]).ravel(),[25,25,0,.185]])
    best=None
    for s in [float(sys.argv[1])] if len(sys.argv)>1 else [12]:
        q=p.copy();q[4]=q[10]=s
        for fs in(30,8,3):q=least_squares(res,q,loss='soft_l1',f_scale=fs,x_scale='jac',max_nfev=40).x
        v=np.abs(res(q)).sum();print(s,round(v))
        if best is None or v<best[0]:best=(v,q)
    p=best[1];r,nm=res(p,True);c,e,f,pp,k1,X,w=un(p)
    for i,k in enumerate(F):print(k,'pos',c[i].round(3),'sudut',e[i].round(1),'f',f[i].round(),'pp',pp[i].round(),'k1',k1[i].round(3))
    print('setir',w.round(3))
    for k in K:print(k,X[ix[k]].round(3).tolist(),end=' | ')
    print();print(sorted(nm,key=lambda t:-t[2])[:24])
    if len(sys.argv)<3:sys.exit()
    J=json.load(open(H+'/../data/kamera.json'))
    for i,k in enumerate(F):J['kamera'][k]=dict(f=f[i],pp=pp[i].tolist(),k1=k1[i],pos=(c[i]*[1,-1,1]).tolist(),R=rot(*e[i]).tolist(),ukuran=[(1860,1240),(1280,853)][i])
    json.dump(J,open(H+'/../data/kamera.json','w'));json.dump({k:X[ix[k]].tolist() for k in K}|{'setir':w.tolist()},open(H+'/../data/kabin_x.json','w'))
