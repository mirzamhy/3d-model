"""Setel ulang kamera dengan titik sudut + semua garis panel sekaligus (jarak titik 3D ke jejak di tiap foto). Tinggi roda bebas per foto (beban suspensi beda)."""
import numpy as np,json,os,sys,time
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
from scipy.spatial.transform import Rotation as Rt
from titik import A
from jejak import SISI
H=os.path.dirname(os.path.abspath(__file__))+'/../data/';D=json.load(open(H+'kamera.json'));KM=D['kamera'];F=sorted(KM);nF=len(F);WB=2.405;INF=json.load(open(sys.argv[1]))
J=json.load(open(H+'jejak.json'));[J[n].pop('F3',None) for n in('kelF','kelT')];J.pop('par');KV=json.load(open(H+'kurva.json'))
nm=lambda n:(n[:-2],-1 if n[-1]=='L' else 1) if n[-2:] in('_L','_R') else (n,0)
K=sorted(D['X']);ix={k:i for i,k in enumerate(K)};nK=len(K)
ob=[(F.index(f),ix[nm(n)[0]],nm(n)[1],u,f+n) for f in F for n,u in A[f].items()];oI,oJ,oS=(np.array([o[i] for o in ob]) for i in range(3));oU=np.array([o[3] for o in ob],float)
berat=lambda f:.4 if f[1] in '123' else .7 if f[1] in '90' else 1.
oW=np.array([berat(o[4]) for o in ob])[:,None]*np.ones((1,2))
for i,o in enumerate(ob):
    if 'hub' in o[4]:oW[i]*=[.35,.25] if o[4][:2] in('F1','F3','F6') else [.7,.3]
# titik garis
def contoh(P,n):L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];t=np.linspace(0,L[-1],n);return np.stack([np.interp(t,L,P[:,k]) for k in range(3)],1)
AW=dict(atapB=lambda P:np.c_[P[:,0],P[:,1]*0+2.48,P[:,2]*0+1.43],par=lambda P:np.c_[P[:,0]*0+.54,P[:,1:]],semD=lambda P:np.c_[np.interp(P[:,2],[.53,.66],[.80,.70]),P[:,1:]]);PAKAI=[n for n in J if n not in('kapF','tlO','bag')]
C={}
for n in PAKAI:P=np.array(KV[n]['P']);P=AW[n](P) if n in AW else P;C[n]=contoh(P,max(8,min(40,int(np.linalg.norm(np.diff(P,axis=0),axis=1).sum()/.045))))
for n in('kapF','tlO8*','bag'):P=np.array(KV[n]['P']);P[:,0]=abs(P[:,0]);C[n[:3] if n!='kapF' else n]=contoh(P,36)
J={('tlO' if n=='tlO' else n):V for n,V in J.items()}
N=list(C);awal=np.cumsum([0]+[len(C[n]) for n in N]);nC=awal[-1];X0=np.array([D['X'][k] for k in K]);PC=np.vstack([C[n] for n in N])
p=np.concatenate([np.concatenate([np.r_[Rt.from_matrix(np.array(KM[f]['R'])).as_rotvec(),KM[f]['pos'],np.log(KM[f]['f']),(np.array(KM[f]['pp'])-INF[f]['pp'])/100,KM[f]['k1']] for f in F]),X0.ravel(),PC.ravel(),[.195]]);nP=10*nF;iF=F.index;p[10*iF('F0'):10*iF('F0')+3]=Rt.from_matrix(np.array([[-0.,1,0],[0,0,-1.],[-1,0,0]])).as_rotvec() if 0 else p[10*iF('F0'):10*iF('F0')+3]
EL=[('hubR',273,688.8,109.4,103.5),('hubF',1614.2,726.4,112.8,104.7)];tt=np.linspace(0,2*np.pi,16,endpoint=False)
PP=np.array([INF[f]['pp'] for f in F])
def un(p):c=p[:nP].reshape(nF,10);return c,p[nP:nP+3*nK].reshape(-1,3),p[nP+3*nK:-1].reshape(-1,3)
def pr(c,I,Q):
    R=Rt.from_rotvec(c[:,:3]).as_matrix();q=np.einsum('nij,nj->ni',R[I],np.c_[Q[:,0],-Q[:,1],Q[:,2]]-c[I,3:6]);h=q[:,:2]/q[:,2:];r2=(h**2).sum(1);return PP[I]+c[I,7:9]*100+np.exp(c[I,6:7])*h*(1+c[I,9:10]*r2[:,None])
LI,LJ,LS,LK=[],[],[],[]
for a,n in enumerate(N):
    V=J[n if n!='tlO' else 'tlO']
    for f,L in V.items():
        m=awal[a+1]-awal[a];LI+=[F.index(f[:2])]*m;LJ+=list(range(awal[a],awal[a+1]));LS+=[SISI[f]]*m;LK.append((a,f,np.array(L,float),len(LI)-m,len(LI)))
LI,LJ,LS=map(np.array,(LI,LJ,LS));LW=np.array([berat(F[i]) for i in LI])
def kaki(p):
    c,X,Q=un(p);u=pr(c,LI,Q[LJ]*np.c_[LS,np.ones(len(LS)),np.ones(len(LS))]);ft=np.zeros_like(u);nn=np.zeros_like(u);w=np.zeros(len(u));e=np.zeros(len(u))
    for a,f,L,i,j in LK:
        A_,B_=L[:-1],L[1:];ab=B_-A_;t_=((u[i:j,None]-A_)*ab).sum(2)/np.maximum((ab**2).sum(1),1e-9);t=np.clip(t_,0,1);d=np.linalg.norm(u[i:j,None]-(A_+ab*t[...,None]),axis=2);k=d.argmin(1);r=np.arange(j-i);tk=t_[r,k];ft[i:j]=A_[k]+ab[k]*t[r,k][:,None];g=ab[k]/np.maximum(np.linalg.norm(ab[k],axis=1),1e-9)[:,None];nn[i:j]=np.c_[-g[:,1],g[:,0]];luar=((k==0)&(tk<-.5))|((k==len(A_)-1)&(tk>1.5));w[i:j]=np.where(luar,0,1);e[i:j]=d[r,k]
    return ft,nn,w,e
def tang(P):t=np.gradient(P,axis=0);return t/np.maximum(np.linalg.norm(t,axis=1),1e-9)[:,None]
PA=PC.copy();TA=np.vstack([tang(PC[a:b]) for a,b in zip(awal,awal[1:])])
trip=np.concatenate([np.arange(awal[a],awal[a+1]-2) for a in range(len(N))])
def buat(ft,nn,w,PC0,X0):
    def res(p):
        c,X,Q=un(p);u=pr(c,LI,Q[LJ]*np.c_[LS,np.ones(len(LS)),np.ones(len(LS))]);rl=((u-ft)*nn).sum(1)*w*LW
        rt=((pr(c,oI,X[oJ]*np.c_[np.where(oS==0,1,oS),np.ones(len(oS)),np.ones(len(oS))])-oU)*oW).ravel()
        h,b=X[ix['hubF']],X[ix['hubR']];sm=((Q[trip]-2*Q[trip+1]+Q[trip+2])*np.array([500,60,60])).ravel()
        return np.concatenate([rob(rt,2.),rob(rl,1.5),sm,(((Q-PA)*TA).sum(1)[:,None]*TA*200+(Q-PC0)*np.array([4,12,12])).ravel(),(c[:,7:9]*np.array([(5,.6) if f=='F3' else (5,5) for f in F])).ravel(),c[:,9]*25,[(h[1])*3000,(b[1]-WB)*3000,(h[0]-b[0])*300,X[ix['emF'],0]*3000,X[ix['emR'],0]*3000,(h[2]-.287)*2000,(b[2]-.287)*2000],((X-X0)*2).ravel(),(Q[iw,0]-.838)*800,((Q[TI[:,0]]-Q[TI[:,1]])*250).ravel(),pelek(p,c,X),fokus(c),[(c[iF('F0'),6]-np.log(1650))*6]])
    return res
def pelek(p,c,X):
    o=[]
    for h,x,y,a,b in EL:
        H=X[ix[h]];Q=np.c_[np.full(16,H[0]),H[1]+p[-1]*np.cos(tt),H[2]+p[-1]*np.sin(tt)];u=(pr(c,np.full(16,iF('F0')),Q)-[x,y])/[a,b];o.append((np.linalg.norm(u,axis=1)-1)*105*.7)
    return np.concatenate(o)
def fokus(c):
    l=c[:,6]-np.log(2*PP[:,0]);g=lambda f:l[iF(f)];return np.array([g('F4')-g('F5'),g('F5')-g('F6'),g('F6')-g('F9'),g('F7')-g('F8')])*40
def rob(r,s):return np.sign(r)*s*np.sqrt(2*(np.sqrt(1+(r/s)**2)-1))
def pola():
    nr=2*len(ob)+len(LI)+3*len(trip)+3*nC+2*nF+nF+7+3*nK+5+3*len(TI)+32+4+1;M=lil_matrix((nr,len(p)),dtype=int);r=0
    for i,o in enumerate(ob):M[2*i:2*i+2,10*oI[i]:10*oI[i]+10]=1;M[2*i:2*i+2,nP+3*oJ[i]:nP+3*oJ[i]+3]=1
    r=2*len(ob);b=nP+3*nK
    for i in range(len(LI)):M[r+i,10*LI[i]:10*LI[i]+10]=1;M[r+i,b+3*LJ[i]:b+3*LJ[i]+3]=1
    r+=len(LI)
    for i,t in enumerate(trip):
        for k in range(3):M[r+3*i+k,[b+3*t+k,b+3*t+3+k,b+3*t+6+k]]=1
    r+=3*len(trip)
    for i in range(3*nC):M[r+i,b+i//3*3:b+i//3*3+3]=1
    r+=3*nC
    for i in range(nF):M[r+2*i,10*i+7]=1;M[r+2*i+1,10*i+8]=1;M[r+2*nF+i,10*i+9]=1
    r+=3*nF;h,g=nP+3*ix['hubF'],nP+3*ix['hubR']
    for i,q in enumerate(([h+1],[g+1],[h,g],[nP+3*ix['emF']],[nP+3*ix['emR']],[h+2],[g+2])):M[r+i,q]=1
    r+=7
    for i in range(3*nK):M[r+i,nP+i]=1
    r+=3*nK
    for i,k in enumerate(iw):M[r+i,b+3*k]=1
    for i,(u,v) in enumerate(TI):
        for k in range(3):M[r+5+3*i+k,[b+3*u+k,b+3*v+k]]=1
    r+=5+3*len(TI)
    for i,(h,*_) in enumerate(EL):o=nP+3*ix[h];M[r+16*i:r+16*i+16,o:o+3]=1;M[r+16*i:r+16*i+16,10*iF('F0'):10*iF('F0')+10]=1;M[r+16*i:r+16*i+16,len(p)-1]=1
    r+=32
    for i,(u,v) in enumerate((('F4','F5'),('F5','F6'),('F6','F9'),('F7','F8'))):M[r+i,[10*iF(u)+6,10*iF(v)+6]]=1
    M[r+4,10*iF('F0')+6]=1
    return M
PJ={n:awal[a] for a,n in enumerate(N)};iw=np.arange((awal[N.index('arB')]+awal[N.index('arB')+1])//2-2,(awal[N.index('arB')]+awal[N.index('arB')+1])//2+3)
TI=np.array([(PJ['atapB'],PJ['spK']),(PJ['atapD'],PJ['kacaS'])])
S=pola();t0=time.time()
def mulaiF0(p):
    i=iF('F0');c,X,Q=un(p);m=oI==i;lm=LI==i;f0=1650.;P3=np.vstack([(X[oJ]*np.c_[oS,oS*0+1,oS*0+1])[m]]);U2=oU[m];q=c[i].copy();d=5.
    q[3:6]=[4.9,-1.0,1.5];z=np.array([0,-1.1,.72])-q[3:6];z/=np.linalg.norm(z);x=np.cross(z,[0,0,1.]);x/=np.linalg.norm(x);q[:3]=Rt.from_matrix(np.array([x,np.cross(z,x),z])).as_rotvec();q[6]=np.log(f0);q[7:]=0
    def g(v):cc=c.copy();cc[i,:7]=v[:7];cc[i,9]=v[7];return np.concatenate([(pr(cc,np.full(len(P3),i),P3)-U2).ravel(),[(v[6]-np.log(f0))*30,v[7]*30]])
    s=least_squares(g,np.r_[q[:7],0],loss='soft_l1',f_scale=6,x_scale='jac',max_nfev=300);print('F0 awal',s.x[3:7].round(2),'rms %.1f'%np.sqrt(np.mean(g(s.x)[:-2]**2)));p=p.copy();p[10*i:10*i+7]=s.x[:7];p[10*i+9]=s.x[7];p[10*i+7:10*i+9]=0;return p
p=mulaiF0(p)
for it in range(int(sys.argv[2]) if len(sys.argv)>2 else 7):
    ft,nn,w,e=kaki(p);c,X,Q=un(p);s=least_squares(buat(ft,nn,w,Q.copy(),X.copy()),p,jac_sparsity=S,x_scale='jac',max_nfev=12,tr_solver='lsmr',tr_options=dict(maxiter=300));p=s.x;print(it,'biaya %.0f'%s.cost,'sisa garis med %.2f'%np.median(e[w>0]),'%.0fs'%(time.time()-t0),flush=True)
ft,nn,w,e=kaki(p);c,X,Q=un(p)
for a,n in enumerate(N):print(n,' '.join('%s:%.1f'%(f,np.mean(e[i:j][w[i:j]>0])) for b,f,L,i,j in LK if b==a and w[i:j].any()),end=' | ')
print();er=np.linalg.norm(pr(c,oI,X[oJ]*np.c_[np.where(oS==0,1,oS),np.ones(len(oS)),np.ones(len(oS))])-oU,axis=1)
for i,f in enumerate(F):print(f,'cam',(c[i,3:6]*[1,-1,1]).round(2),'f %.0f pp %s k1 %.3f'%(np.exp(c[i,6]),(c[i,7:9]*100).round(0),c[i,9]),'titik %.1f garis %.1f'%(er[oI==i].mean(),e[(LI==i)&(w>0)].mean()))
for k in K:print(k,np.round(X[ix[k]],3).tolist(),'%.1f'%er[oJ==ix[k]].mean(),end=' | ')
print()
for o in np.argsort(-er)[:16]:print(ob[o][4],round(er[o],1),end='; ')
KAMO={f:dict(f=float(np.exp(c[i,6])),pp=PP[i]+c[i,7:9]*100,k1=float(c[i,9]),pos=c[i,3:6].copy(),R=Rt.from_rotvec(c[i,:3]).as_matrix()) for i,f in enumerate(F)}
def sinar(f,uv):
    v=KAMO[f];h=(np.array(uv)-v['pp'])/v['f'];g=h.copy()
    for _ in range(12):g=h/(1+v['k1']*(g**2).sum())
    d=np.r_[g,1]@v['R'];o=v['pos'];return np.array([o[0],-o[1],o[2]]),d*[1,-1,1]
HB=dict(F=[],R=[])
for o in ob:
    if 'hub' in o[4]:
        q,d=sinar(o[4][:2],o[3]);t=(o[2]*.81-q[0])/d[0];P_=q+d*t;HB[o[4][5]].append(P_[1:]);print(o[4],P_[1:].round(3),end='; ')
mF,mR=(np.median(np.array(HB[k]),0) for k in 'FR');print('\nporos',mF.round(4),mR.round(4))
# gerak kaku (putar anggukan + geser + skala) supaya poros tepat di (0,.287) dan (2.405,.287)
v=mR-mF;sk=2.405/np.linalg.norm(v);an=np.arctan2(v[1],v[0]);ca,sa=np.cos(-an),np.sin(-an)
def ubah(P):P=np.array(P,float);a=P[...,1]-mF[0];b=P[...,2]-mF[1];return np.stack([P[...,0]*sk,(a*ca-b*sa)*sk,(a*sa+b*ca)*sk+.287],-1)
G=np.array([[1,0,0],[0,ca,sa],[0,-sa,ca]])       # di sumbu (x,-s,z)
print('putar %.3f derajat, skala %.4f'%(np.degrees(an),sk))
for f,v in KAMO.items():
    p0=v['pos']*[1,-1,1];v['pos']=ubah(p0)*[1,-1,1];e=np.eye(3)*[1,-1,1];M=np.stack([ubah(p0+a)-ubah(p0) for a in np.eye(3)],1)/sk;v['R']=v['R']@(e@M.T@e)
X=ubah(X);Q=ubah(Q);print('radius pelek F0',p[-1].round(4),'f/W',{f:round(float(KAMO[f]['f']/2/PP[i,0]),3) for i,f in enumerate(F)})
json.dump(dict(kamera={f:dict(f=KAMO[f]['f'],pp=KAMO[f]['pp'].tolist(),k1=KAMO[f]['k1'],pos=KAMO[f]['pos'].tolist(),R=KAMO[f]['R'].tolist(),ukuran=INF[f]['ukuran']) for i,f in enumerate(F)},X={k:X[ix[k]].tolist() for k in K}),open(H+'kamera2.json','w'))
json.dump({n:dict(P=Q[awal[a]:awal[a+1]].tolist(),ok=[True]*(awal[a+1]-awal[a])) for a,n in enumerate(N)},open(H+'garis.json','w'))
print();[print(n,' '.join('(%.3f %.2f %.3f)'%tuple(q) for q in Q[awal[a]:awal[a+1]][::max(1,(awal[a+1]-awal[a])//9)])) for a,n in enumerate(N)]
