"""Jejak garis di foto (piksel foto P), ditempelkan otomatis: g = garis gelap, l = garis terang, t+ = gelap di kiri arah jalan, t- = gelap di kanan, x = apa adanya."""
import sys,os,json,numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter,map_coordinates
FD=os.environ.get('HV','C:/Users/mirza/AppData/Local/Temp/claude/s/854568510805/scratchpad/hv');_b={}
def cit(k,s=1.):
    if (k,s) not in _b:_b[k,s]=gaussian_filter(np.asarray(Image.open(f'{FD}/{k}.png').convert('L'),float),s)
    return _b[k,s]
def rapat(L,h=8.):
    L=np.array(L,float);c=np.r_[0,np.cumsum(np.linalg.norm(np.diff(L,axis=0),axis=1))];n=max(3,int(c[-1]/h)+1);t=np.linspace(0,c[-1],n);return np.c_[np.interp(t,c,L[:,0]),np.interp(t,c,L[:,1])]
def lengkung(L,n=12):
    L=np.array(L,float)
    if len(L)<3:return L
    P0=np.vstack([2*L[0]-L[1],L,2*L[-1]-L[-2]]);o=[]
    for i in range(1,len(P0)-2):
        a,b,c,d=P0[i-1:i+3]
        for t in np.linspace(0,1,n,endpoint=False):o.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
    return np.array(o+[L[-1]])
def tempel(k,L,jenis='g',lebar=None,kaku=.6):
    kecil=k in('F8','F9','G1','G2','F0');lebar=lebar or (6. if kecil else 11.);L=rapat(lengkung(L),5. if kecil else 8.)
    if jenis=='x':return L,np.zeros(len(L))
    t=np.gradient(L,axis=0);t/=np.linalg.norm(t,axis=1)[:,None];N=np.c_[t[:,1],-t[:,0]];of=np.arange(-lebar,lebar+.01,.5);Q=L[:,None]+N[:,None]*of[None,:,None];I=cit(k,.7 if kecil else 1.);v=lambda q:map_coordinates(I,[q[...,1],q[...,0]],order=1,mode='nearest');e=2. if kecil else 3.5
    if jenis in 'gl':C=(v(Q)-.5*(v(Q+N[:,None]*e)+v(Q-N[:,None]*e)))*(1 if jenis=='g' else -1)
    else:C=(v(Q+N[:,None]*1.5)-v(Q-N[:,None]*1.5))*(1 if jenis=='t+' else -1)
    C=C/max(1.,np.abs(C).max()*.25)+(of/lebar)**2*.3;n,m=C.shape;T=C.copy();J=np.zeros((n,m),int);pen=kaku*(of[:,None]-of[None])**2
    for i in range(1,n):A=T[i-1][None]+pen;J[i]=A.argmin(1);T[i]+=A.min(1)
    j=[int(T[-1].argmin())]
    for i in range(n-1,0,-1):j.append(int(J[i][j[-1]]))
    d=of[np.array(j[::-1])];d=np.convolve(np.r_[d[0],d,d[-1]],[.25,.5,.25],'valid');return L+N*d[:,None],d
T=open(os.path.dirname(os.path.abspath(__file__))+'/jejak.txt').read()
def baca():
    O={}
    for l in T.splitlines():
        l=l.split('#')[0].strip()
        if not l:continue
        f,n,j,*q=l.split()
        if len(q)<2:continue
        O.setdefault(n,{}).setdefault(f,[]).append((j,np.array([tuple(map(float,p.split(','))) for p in q])))
    return O
if __name__=='__main__':
    H=os.path.dirname(os.path.abspath(__file__))+'/../data/jejak.json';R={}
    for n,V in baca().items():
        for f,L in V.items():
            for i,(j,P) in enumerate(L):Q,d=tempel(f[:2],P,j);R.setdefault(n,{})[f+(f'*{i}' if i else '')]=Q.round(2).tolist();s=np.abs(d);print(f'{n}/{f} {s.mean():.1f}|{s.max():.0f}',end='  ')
    json.dump(R,open(H,'w'));print(len(R),'garis')
