import pickle,numpy as np,math
from scipy.optimize import least_squares
from scipy.sparse import coo_matrix,csr_matrix
from scipy.sparse.csgraph import connected_components
d=pickle.load(open('nm_m.pkl','rb'));p=d['p'];ofs={};n=0
for k in p: ofs[k]=n;n+=len(p[k])
I=np.concatenate([g[:,0]+ofs[k] for k,j,g in d['M']]);J=np.concatenate([g[:,1]+ofs[j] for k,j,g in d['M']])
nc,lab=connected_components(coo_matrix((np.ones(len(I)),(I,J)),shape=(n,n)),directed=False)
U=np.concatenate([p[k] for k in p]);Fr=np.concatenate([np.full(len(p[k]),k-1) for k in p])
cnt=np.bincount(lab);T=[];O=[]
order=np.argsort(lab,kind='stable');st=np.r_[0,np.cumsum(cnt)]
obs=[]
nt=0
for c in np.where(cnt>=3)[0]:
    ix=order[st[c]:st[c+1]];f=Fr[ix]
    if len(set(f))!=len(f) or len(f)<3: continue
    for i in ix: obs.append((nt,Fr[i],*U[i]))
    nt+=1
obs=np.array(obs);pi=obs[:,0].astype(int);fi=obs[:,1].astype(int);uv=obs[:,2:];print('jejak',nt,'amatan',len(obs))
def rodr(r):
    t=np.linalg.norm(r)
    if t<1e-12:return np.eye(3)
    k=r/t;M=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]);return np.eye(3)+math.sin(t)*M+(1-math.cos(t))*M@M
D0=4.
# kerangka meja putar kiri (x kanan, s belakang, z atas); kamera di (D,0,h)
def cams(q):
    f,cx,cy,h,pit,rol,yaw,k1=math.exp(q[0]),q[1]*1000,q[2]*1000,q[3],q[4],q[5],q[6],q[7];a=np.r_[q[8:12],0,q[12:43]]
    R0=np.array([[0,-1,0],[0,0,-1],[-1,0,0.]])   # kanan gambar = -s (depan motor), bawah=-z, maju=-x
    R0=rodr(np.array([pit,yaw,rol]))@R0
    return f,cx,cy,h,k1,a,R0
def prj(q,X):
    f,cx,cy,h,k1,a,R0=cams(q);A=a[fi];P=X[pi];c,s=np.cos(A),np.sin(A)
    # putar titik ke rangka kamera tetap
    x=P[:,0]*c+P[:,1]*s;y=-P[:,0]*s+P[:,1]*c;Q=np.stack([x-D0,y,P[:,2]-h],1)@R0.T
    u=Q[:,:2]/Q[:,2:];r2=(u**2).sum(1)[:,None];u=u*(1+k1*r2);return np.array([cx,cy])+f*u
def tri(q):
    f,cx,cy,h,k1,a,R0=cams(q);A=a[fi];d=np.c_[(uv-[cx,cy])/f,np.ones(len(uv))]@R0;d/=np.linalg.norm(d,axis=1)[:,None]
    c,s=np.cos(A),np.sin(A);dw=np.stack([d[:,0]*c-d[:,1]*s,d[:,0]*s+d[:,1]*c,d[:,2]],1);pw=np.stack([D0*c,D0*s,np.full(len(A),h)],1)
    M=np.eye(3)[None]-dw[:,:,None]*dw[:,None,:];H=np.zeros((nt,3,3));b=np.zeros((nt,3));np.add.at(H,pi,M);np.add.at(b,pi,(M@pw[:,:,None])[:,:,0]);return np.linalg.solve(H+np.eye(3)*1e-9,b[:,:,None])[:,:,0]
nq=43
def run(q,X,fs,nf):
    m=len(uv);r=np.arange(2*m);rows=[];cols=[]
    for c in range(8):rows.append(r);cols.append(np.full(2*m,c))
    ai=np.where(fi<4,fi+8,np.where(fi>4,fi+7,8));rows.append(r);cols.append(np.repeat(ai,2))
    for c in range(3):rows.append(r);cols.append(np.repeat(nq+3*pi+c,2))
    S=csr_matrix((np.ones(sum(map(len,rows))),(np.concatenate(rows),np.concatenate(cols))),shape=(2*m,nq+3*nt))
    fun=lambda v:(prj(v[:nq],v[nq:].reshape(-1,3))-uv).ravel()
    b=least_squares(fun,np.r_[q,X.ravel()],jac_sparsity=S,loss='soft_l1',f_scale=fs,max_nfev=nf,x_scale='jac',tr_solver='lsmr');return b.x[:nq],b.x[nq:].reshape(-1,3),b
ang=np.radians(10)*(np.arange(36)-4);best=None
for fm in (2600,3600,5000):
    f=fm;h=.55
    q=np.r_[math.log(f),1.0,.56,h,0,0,0,0,np.delete(ang,4)]
    # aim ke pusat: pitch
    q[4]=0.
    # tahap 1: hanya kamera (triangulasi di dalam)
    def r1(v):
        qq=q.copy();qq[:7]=v;X=tri(qq);return (prj(qq,X)-uv).ravel()
    b=least_squares(r1,q[:7],loss='soft_l1',f_scale=5,x_scale=[.1,.05,.05,.1,.03,.02,.03],max_nfev=40);print(fm,'biaya',round(b.cost),b.x.round(3))
    if best is None or b.cost<best[0]:best=(b.cost,b.x)
q[:7]=best[1];X=tri(q)
for fs,nf in ((5,25),(1.5,40)):
    q,X,b=run(q,X,fs,nf);e=np.linalg.norm(prj(q,X)-uv,axis=1);print('rms med',np.median(e).round(3),'p90',np.percentile(e,90).round(2),'biaya',round(b.cost))
print('f %.0f cx %.0f cy %.0f h %.3f pit %.3f rol %.4f yaw %.4f k1 %.3f'%(math.exp(q[0]),q[1]*1000,q[2]*1000,*q[3:8]))
a=np.degrees(np.r_[q[8:12],0,q[12:43]]);print('langkah',np.diff(a).round(2))
good=np.zeros(nt);np.maximum.at(good,pi,e);np.savez('nm_ba.npz',q=q,X=X,err=good,n=np.bincount(pi,minlength=nt))
print(X[good<1.5].min(0),X[good<1.5].max(0),(good<1.5).sum())
