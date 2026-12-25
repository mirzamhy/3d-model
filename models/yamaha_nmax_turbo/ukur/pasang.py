import numpy as np,math,json
from scipy.optimize import least_squares
z=np.load('nm_ba_1000.npz');q=z['q'];D0=4.;f=math.exp(q[0]);cx,cy=q[1]*1000,q[2]*1000;h=q[3];A=np.r_[q[8:12],0,q[12:43]]
def rodr(r):
    t=np.linalg.norm(r)
    if t<1e-12:return np.eye(3)
    k=r/t;M=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]);return np.eye(3)+math.sin(t)*M+(1-math.cos(t))*M@M
R0=rodr(np.array([q[4],q[6],q[5]]))@np.array([[0,-1,0],[0,0,-1],[-1,0,0.]])
CAM={}
for k in range(36):
    c,s=math.cos(A[k]),math.sin(A[k]);Rz=np.array([[c,s,0],[-s,c,0],[0,0,1]]);CAM[k+1]=(np.array([D0*c,D0*s,h]),R0@Rz)
def tri(P):
    H=np.zeros((3,3));b=np.zeros(3)
    for k,u in P.items():
        p,R=CAM[k];d=np.array([(u[0]-cx)/f,(u[1]-cy)/f,1])@R;d/=np.linalg.norm(d);M=np.eye(3)-np.outer(d,d);H+=M;b+=M@p
    X=np.linalg.solve(H,b);e=[np.linalg.norm(prj(X[None],k)[0]-u) for k,u in P.items()];return X,max(e)
def prj(X,k): p,R=CAM[k];Y=(X-p)@R.T;return np.array([cx,cy])+f*Y[:,:2]/Y[:,2:]
o=lambda k:np.array([395,110 if k<=12 else 180])
def B(**d): return {int(k[1:]):np.array(v,float)+o(int(k[1:])) for k,v in d.items()}
S={'lencana':(B(f1=(743,369),f2=(796,369),f3=(844,369),f4=(882,368),f5=(913,367),f36=(684,300),f35=(622,301)),B(f22=(277,296),f23=(298,297),f24=(327,299),f25=(367,299),f26=(413,301),f27=(467,301),f28=(526,301))),
'reflektor':(B(f3=(159,473),f4=(139,477),f5=(131,481),f6=(139,484),f7=(164,487),f8=(201,491),f9=(253,493)),B(f19=(956,425),f20=(1008,421),f21=(1043,417),f22=(1069,413),f23=(1078,411),f24=(1071,407),f25=(1052,404))),
'dek_ats':(B(f3=(847,551),f4=(873,548),f5=(891,547),f6=(900,545),f7=(899,541),f8=(891,538),f9=(872,536)),B(f19=(338,467),f20=(320,469),f21=(310,472),f22=(310,475),f23=(317,477),f24=(335,480),f25=(362,482))),
'grp_ats':(B(f1=(901,618),f2=(956,614),f3=(998,609),f4=(1027,605),f5=(1041,601),f6=(1043,597),f7=(1031,592)),B(f21=(178,522),f22=(166,527),f23=(168,531),f24=(183,536),f25=(211,541),f26=(254,545),f27=(310,549))),
'grp_bwh':(B(f1=(923,672),f2=(980,668),f3=(1023,663),f4=(1053,657),f5=(1067,652),f6=(1068,647),f7=(1054,641)),B(f21=(155,571),f22=(141,577),f23=(143,582),f24=(157,588),f25=(186,594),f26=(231,599),f27=(287,603))),
'spion_uj':(B(f12=(855,90),f13=(851,21),f14=(838,21),f15=(819,23),f11=(853,88),f16=(796,24)),B(f12=(418,93),f13=(393,22),f14=(374,21),f15=(363,21),f16=(358,19),f11=(447,94))),
}
PR={}
for n,(r,l) in S.items():
    a,ea=tri(r);b,eb=tri(l);PR[n]=(a,b);print(n,a.round(4),b.round(4),'galat px %.1f %.1f'%(ea,eb))
# ban/pelek: ekstrem siluet di f5 (jendela x450 y180) dan f23 (x370 y180)
E=[(5,'F',{'L':851+450,'R':1156+450,'B':806+180}),(5,'R',{'L':2+450,'B':806+180}),(23,'F',{'L':23+370,'R':327+370,'B':805+180}),(23,'R',{'R':1176+370,'B':805+180})]
E14=[(14,'R',{'L':562+395,'R':648+395,'B':854+180}),(32,'F',{'L':568+395,'R':643+395,'B':864+180})]
th=np.linspace(0,2*math.pi,180,endpoint=False);ph=np.linspace(-math.pi/2,math.pi/2,13)
def ban(sm,R,lb,tg):  # torus elips: lebar lb, tinggi mahkota tg
    c,s=np.cos(th)[:,None],np.sin(th)[:,None];rr=(R-tg)+tg*np.cos(ph);x=lb/2*np.sin(ph);return np.stack([np.broadcast_to(x,(180,13)),sm+rr*c,R+rr*s],2).reshape(-1,3)
WB=1.340
def un(v): return math.exp(v[0]),v[1],v[2],v[3:6]
def keM(X,v):  # rangka motor -> meja
    S_,psi,phi,t=un(v);c,s=math.cos(psi),math.sin(psi);Y=X@rodr(np.array([0,phi,0])).T;return np.stack([Y[:,0]*c-Y[:,1]*s,Y[:,0]*s+Y[:,1]*c,Y[:,2]],1)/S_+t
def res(v,det=False):
    r=[];nm=[]
    RF,RR,lf,lr=v[6:10]
    for k,w,d in E+E14:
        P=prj(keM(ban(0 if w=='F' else WB,RF if w=='F' else RR,lf if w=='F' else lr,.045),v),k)
        for a,val in d.items():
            g={'L':P[:,0].min(),'R':P[:,0].max(),'B':P[:,1].max()}[a];r.append(g-val);nm.append(f'{k}{w}{a}')
    n1=len(r);S_,psi,phi,t=un(v);c,s=math.cos(psi),math.sin(psi)
    for n,(a,b) in PR.items():
        def ke(X):Y=(X-t)*S_;Y=np.array([Y[0]*c+Y[1]*s,-Y[0]*s+Y[1]*c,Y[2]]);return rodr(np.array([0,phi,0])).T@Y
        a,b=ke(a),ke(b);r+=list(np.array([a[0]+b[0],a[1]-b[1],a[2]-b[2]])/.0015);nm+=[n+'x',n+'s',n+'z']
    r+=[(RF-.2415)/.002,(RR-.2555)/.002,(lf-.110)/.006,(lr-.130)/.006]
    return (np.array(r),nm) if det else np.array(r)
v=np.r_[math.log(2.),0,0,0,-.33,h-.55,.2415,.2555,.11,.13]
best=None
for s0 in (1.5,2,2.5):
  for zz in (.3,.5):
    v[0]=math.log(s0);v[5]=h-zz;b=least_squares(res,v,loss='soft_l1',f_scale=2.,x_scale=[.1,.05,.02,.02,.05,.05,.002,.002,.005,.005]);
    if best is None or b.cost<best.cost:best=b
v=best.x;r,nm=res(v,True);print('biaya',best.cost,'skala %.4f psi %.2f phi %.2f'%(math.exp(v[0]),*np.degrees(v[1:3])),'RF RR lf lr',v[6:10].round(4))
print({n:round(float(a),1) for n,a in zip(nm,r)})
S_,psi,phi,t=un(v);c,s=math.cos(psi),math.sin(psi);Rm=rodr(np.array([0,phi,0])).T@np.array([[c,s,0],[-s,c,0],[0,0,1]])
ke=lambda X:((X-t)*S_)@Rm.T
KAM={f'f{k}':dict(pos=ke(p[None])[0].tolist(),R=(R@Rm.T).tolist(),f=f,setang=0.,pp=[cx,cy],ukuran=[2000,1125],cermin=False) for k,(p,R) in CAM.items()}
print('kamera f5',np.round(KAM['f5']['pos'],3),'f14',np.round(KAM['f14']['pos'],3))
T={n:[(ke(a[None])[0]).tolist(),(ke(b[None])[0]).tolist()] for n,(a,b) in PR.items()}
for n in T:print(n,np.round(T[n],4))
X=ke(z['X']);ok=(z['err']<1.5);np.save('nm_awan.npy',X[ok]);print('awan',ok.sum(),X[ok].min(0).round(3),X[ok].max(0).round(3))
json.dump(dict(kamera=KAM,ban=dict(RF=v[6],RR=v[7],lf=v[8],lr=v[9]),titik={}),open('nm_hasil.json','w'),indent=1)
