"""kabin.py: kamera panorama kabin (satu pusat). arah(foto, uv) -> arah dalam bingkai panorama; sinark(foto, uv) -> (o, d) bingkai mobil (x,s,z)."""
import json,os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from pathlib import Path
A=Path(__file__).parent.parent/'data'
KK=json.load(open(A/'kabin_kam.json'))
def _R(yaw,pit):
    y,p=np.radians([yaw,pit]);f=np.array([np.sin(y)*np.cos(p),-np.cos(y)*np.cos(p),np.sin(p)]);r=np.array([np.cos(y),np.sin(y),0.]);u=np.cross(f,r);u=u if u[2]>=0 or abs(pit)>89 else -u;return r,u,f      # x kanan mobil, s ke belakang, z atas
def arah(k,uv):
    y,p,h=KK[k];r,u,f=_R(y,p);F=605.5/np.tan(np.radians(h)/2);uv=np.atleast_2d(np.array(uv,float));d=f+((uv[:,:1]-605.5)/F)*r-((uv[:,1:]-454)/F)*u;return d/np.linalg.norm(d,axis=1)[:,None]
def rot(w):
    a,b,c=np.radians(w);ca,sa,cb,sb,cc,sc=np.cos(a),np.sin(a),np.cos(b),np.sin(b),np.cos(c),np.sin(c)
    return np.array([[ca,-sa,0],[sa,ca,0],[0,0,1]])@np.array([[1,0,0],[0,cb,-sb],[0,sb,cb]])@np.array([[cc,0,sc],[0,1,0],[-sc,0,cc]])
if (A/'kabin_pos.json').exists():
    _P=json.load(open(A/'kabin_pos.json'));POS=np.array(_P['pos']);ROT=rot(_P['rot'])
def sinark(k,uv):return POS,arah(k,uv)@ROT.T
def proyk(k,P):
    y,p,h=KK[k];r,u,f=_R(y,p);F=605.5/np.tan(np.radians(h)/2);q=(np.atleast_2d(P)-POS)@ROT;w=q@f;return np.c_[605.5+F*(q@r)/w,454-F*(q@u)/w]
def pl(s):return np.array([[float(a) for a in p.split(',')] for p in s.split()])
def bid(k,uv,**b):
    """potong bidang x=/s=/z= tetap, atau n=(normal) & d"""
    o,e=sinark(k,uv if not isinstance(uv,str) else pl(uv))
    if 'n' in b:n=np.array(b['n'],float);t=(b['d']-n@o)/(e@n)
    else:(q,v),=b.items();i='xsz'.index(q);t=(v-o[i])/e[:,i]
    return o+e*t[:,None]
