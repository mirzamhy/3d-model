"""kap_susun.py: permukaan kap z=f(x,s) paling licin yang memenuhi tepi terukur, lipatan, dan siluet di P7 + P8. Hasil: data/kap.json (kisi titik)."""
from temu import *
D=json.load(open('data/kap_tepi.json'));E=np.array(D['tepi']);L=np.array(D['lipat']);edge=np.array(D['kontur']) # kontur: x maksimum tiap s, s minimum tiap x
S={'P7':pl('188,543 192,539 200,533 210,526 220,519.5 230,513.5 240,508 260,501.5 280,497 300,493 320,489 340,485.5 360,482.5 380,480 420,475 480,467.5 540,463.5 600,460'),'P8':pl('446,530 452,521 460,515 470,509.5 480,506 490,502.5 500,498 520,490 540,483.5 560,479 600,472 640,466 680,461')}
U=lambda a,b:(lambda r2:.5*r2*np.log(np.maximum(r2,1e-16)))(((a[:,None]-b[None])**2).sum(2))
def tps(P,w):
    P=np.vstack([P,P*[-1,1,1]]);w=np.r_[w,w];_,i=np.unique(np.round(P[:,:2]/.004).astype(int),axis=0,return_index=True);P,w=P[i],w[i];n=len(P);K=np.zeros((n+3,n+3));K[:n,:n]=U(P[:,:2],P[:,:2])+np.diag(w);K[:n,n:]=np.c_[np.ones(n),P[:,:2]];K[n:,:n]=K[:n,n:].T;c=np.linalg.solve(K,np.r_[P[:,2],0,0,0]);return lambda q:U(q,P[:,:2])@c[:-3]+c[-3]+q@c[-2:]
g=np.array([(x,s) for x in np.linspace(-.82,.82,111) for s in np.linspace(-.82,.34,117)]);kf=np.array(D['depan']);ks=np.array(D['samping'])
g=g[(g[:,1]>np.interp(abs(g[:,0]),kf[::-1,0],kf[::-1,1]))&(abs(g[:,0])<np.interp(g[:,1],ks[:,1],ks[:,0]))]
C={};f=tps(np.vstack([E,L]),np.r_[np.full(len(E),2e-6),np.full(len(L),2e-4)])
for it in range(40):
    z=f(g);X=np.c_[g,z];Q=[];R={}
    for k,s in S.items():
        q=proy(k,X);px=np.linalg.norm(proy(k,[[0,0,1.2]])-proy(k,[[0,0,1.201]]))*1000
        for u,v in s:
            m=np.where(abs(q[:,0]-u)<3.5)[0]
            if not len(m):R[k,u]=None;continue
            i=m[q[m,1].argmin()];e=v-q[i,1];R[k,u]=round(float(e),1);Q.append([abs(g[i,0]),g[i,1],z[i]-e/px])
    Q=np.array(Q)
    # simpan titik sentuh lama (sebagai batas atas) supaya puncak tidak pindah-pindah
    C.setdefault('Q',[]).append(Q);Z=np.vstack(C['Q'][-4:]);f=tps(np.vstack([E,L,Z]),np.r_[np.full(len(E),2e-6),np.full(len(L),D.get('wl',3e-3)),np.full(len(Z),4e-3)])
for k in S:print(k,[(int(u),R[k,u]) for u,_ in S[k]])
print('tepi mm',np.abs((f(E[:,:2])-E[:,2])*1000).max().round(1),'lipatan mm',((f(L[:,:2])-L[:,2])*1000).round(1).tolist())
G=np.array([(x,s) for x in np.linspace(0,.84,13) for s in np.linspace(-.90,.42,23)]);json.dump(np.c_[G,f(G)].tolist(),open('data/kap.json','w'))
for s in (-.7,-.5,-.3,0,.3):print(s,f(np.array([(x,s) for x in np.linspace(0,.8,9)])).round(3))
