import numpy as np
from scipy.optimize import least_squares
from kam import *
LB=dict(a=('e18',598,425,6.923),b=('W13',180,720,1.6949),c=('W13',180,1150,1.6949),d=('W5',1160,540,1.6129),e=('e09',360,225,6.923),f=('e09',360,410,6.923),g=('W6',1180,60,1.6667),h=('W6',1180,820,1.6667),m=('W6+',1180,60,1.6667),n=('W6+',1180,820,1.6667),k=('e05',0,0,1.),u=('W13',500,180,1.6393),v=('e18',598,240,6.1538))
def u(l,X,Y):k,x,y,z=LB[l];return k,(x+X/z,y+Y/z)
def tri(ob,tengah=False):
    """ob: {foto:(px,py)}; hasil (|x|,s,z), sisa piksel"""
    sg={k:(1 if k=='W5' or k[-1]=='+' else -1) for k in ob};w={k:(.5 if k[0]=='W' else 1.) for k in ob}
    A=[];b=[]
    for k,q in ob.items():
        o,d=sinar(k.rstrip('+'),[q]);d=d[0]/np.linalg.norm(d);o=o*[sg[k],1,1];d=d*[sg[k],1,1];M=np.eye(3)-np.outer(d,d);A.append(M*w[k]);b.append(M@o*w[k])
    X=np.linalg.lstsq(np.vstack(A),np.hstack(b),rcond=None)[0]
    def f(X):
        r=[]
        for k,q in ob.items():r+=list((proy(k.rstrip('+'),[X*[sg[k],1,1]])[0]-q)*w[k])
        return np.array(r+([X[0]*3000] if tengah else []))
    s=least_squares(f,X);return s.x,np.abs(s.fun[:2*len(ob)]).max()
if __name__=='__main__':
    import sys,json
    T=open(sys.argv[1]).read()
    H={}
    for l in T.splitlines():
        n,*q=l.split();ob={}
        for a in q:
            if ':' in a: k_,p=a.split(':');ob[k_]=tuple(map(float,p.split(',')))
            else: k_,p=u(a[0],*map(float,a[1:].split(',')));ob[k_]=p
        X,r=tri(ob);H[n]=X.tolist();print(n,np.round(X,3),'%.1f'%r)
    json.dump(H,open(sys.argv[2],'w'))
