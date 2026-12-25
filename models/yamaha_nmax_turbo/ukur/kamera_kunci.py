src=open('nm_ba.py').read().split("ang=np.radians(10)")[0];exec(src)
z=np.load('nm_ba.npz');X0=z['X'];q0=z['q']
pr=np.zeros(nq)
def run2(q,X,fs,nf,kunci):
    m=len(uv);r=np.arange(2*m);rows=[];cols=[]
    for c in range(8):rows.append(r);cols.append(np.full(2*m,c))
    ai=np.where(fi<4,fi+8,np.where(fi>4,fi+7,8));rows.append(r);cols.append(np.repeat(ai,2))
    for c in range(3):rows.append(r);cols.append(np.repeat(nq+3*pi+c,2))
    rows.append(np.arange(2*m,2*m+3));cols.append(np.array([1,2,7]))
    S=csr_matrix((np.ones(sum(map(len,rows))),(np.concatenate(rows),np.concatenate(cols))),shape=(2*m+3,nq+3*nt))
    fun=lambda v:np.r_[(prj(v[:nq],v[nq:].reshape(-1,3))-uv).ravel(),(v[1]-1.0)*kunci[0],(v[2]-.5625)*kunci[1],v[7]*kunci[2]]
    b=least_squares(fun,np.r_[q,X.ravel()],jac_sparsity=S,loss='soft_l1',f_scale=fs,max_nfev=nf,x_scale='jac',tr_solver='lsmr');return b.x[:nq],b.x[nq:].reshape(-1,3),b
for nm,kun in (('pusat terkunci',(1e4,1e4,1e3)),('pusat+k1 bebas',(1e4,1e4,1.))):
    best=None
    for f0,h0,pt in ((3000,.4,.1),(5000,.5,.1),(8000,.6,.1),(5000,1.0,.2)):
        q=q0.copy();q[0]=math.log(f0);q[1]=1.;q[2]=.5625;q[3]=h0;q[4]=0;q[5]=0;q[6]=0;q[7]=0
        def r1(v):
            qq=q.copy();qq[[0,3,4,5,6]]=v;X=tri(qq);return (prj(qq,X)-uv).ravel()
        b=least_squares(r1,q[[0,3,4,5,6]],loss='soft_l1',f_scale=5,x_scale=[.1,.1,.03,.02,.03],max_nfev=40)
        if best is None or b.cost<best[0]:best=(b.cost,b.x)
    q[[0,3,4,5,6]]=best[1];X=tri(q)
    for fs,nf in ((5,25),(1.5,60)):q,X,b=run2(q,X,fs,nf,kun)
    e=np.linalg.norm(prj(q,X)-uv,axis=1);print(nm,'awal',round(best[0]),'med',np.median(e).round(3),'p90',np.percentile(e,90).round(2),'biaya',round(b.cost),'f %.0f h %.3f pit %.3f rol %.4f yaw %.4f k1 %.3f'%(math.exp(q[0]),*q[3:8]))
    good=np.zeros(nt);np.maximum.at(good,pi,e);np.savez('nm_ba_%d.npz'%int(kun[2]),q=q,X=X,err=good,n=np.bincount(pi,minlength=nt));print(X[good<1.5].min(0).round(3),X[good<1.5].max(0).round(3))
