import json,numpy as np
from PIL import Image
D=json.load(open(__import__('pathlib').Path(__file__).parent.parent/'data/kamera.json'))['kamera']
for v in D.values():
    for k in('pp','pos','R'):v[k]=np.array(v[k])
def proy(k,P):
    """P (x,s,z) sisi sebenarnya (kiri = x negatif) -> piksel"""
    v=D[k];P=np.atleast_2d(P);q=(np.c_[P[:,0],-P[:,1],P[:,2]]-v['pos'])@v['R'].T;return v['pp']+v['f']*q[:,:2]/q[:,2:]
def sinar(k,uv):
    v=D[k];uv=np.atleast_2d(np.array(uv,float));d=np.c_[(uv-v['pp'])/v['f'],np.ones(len(uv))]@v['R'];o=v['pos'];return np.array([o[0],-o[1],o[2]]),d*[1,-1,1]
def di(k,uv,**a):
    """potong sinar dengan bidang x=,s=,z= (angka/daftar)"""
    o,d=sinar(k,uv);(n,c),=a.items();i='xsz'.index(n);t=(np.asarray(c,float)-o[i])/d[:,i];return o+d*np.reshape(t,(-1,1))
_g={}
def abu(k):
    if k not in _g:_g[k]=np.asarray(Image.open(__import__('os').environ.get('FOTO','.')+'/'+k+'.png').convert('L'),float)
    return _g[k]
