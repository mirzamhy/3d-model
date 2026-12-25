"""Pembuat panel bodi: kisi kontrol jarang -> SubD yang MELEWATI titik ukur -> celah -> tebal -> bevel.
Koordinat kerja: (x kanan, s ke belakang dari as roda depan, z atas), meter."""
import json, math
from pathlib import Path
import numpy as np

AKAR = Path(__file__).resolve().parent.parent
UKUR = json.loads((AKAR/'ukur'/'hasil.json').read_text())
T = {k: tuple(v) for k, v in UKUR['titik'].items()}
KAM = UKUR['kamera']
_CAS = math.radians(26.5); _AXD = np.array([0, math.sin(_CAS), math.cos(_CAS)]); _AXP = np.array([0, -.085, 0.])

def _rodr(r):
    t = np.linalg.norm(r)
    if t < 1e-12: return np.eye(3)
    k = r/t; K = np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]])
    return np.eye(3)+math.sin(t)*K+(1-math.cos(t))*K@K

def tri(x=None, s=None, z=None, h=False, **foto):
    """Titik 3D dari bacaan piksel di satu/lebih foto + patokan sumbu yang diketahui."""
    A, b = [], []
    for v, (u, w) in foto.items():
        cerm = v.endswith('m'); v = v[0]             # 'Cm' = bacaan pada pasangan kiri-kanannya
        c = KAM[v]; W, H = c['ukuran']
        if c['cermin']: u = W-u
        R = np.array(c['R']); p = np.array(c['pos']); f = c['f']
        if h:                                   # bawa sinar ke rangka setang lurus
            Q = _rodr(_AXD*c['setang']).T; p = _AXP+Q@(p-_AXP); R = R@Q.T
        d = R.T@np.array([(u-W/2)/f, (w-H/2)/f, 1.]); d /= np.linalg.norm(d)
        if cerm: d = d*[-1, 1, 1]; p = p*[-1, 1, 1]
        P = np.eye(3)-np.outer(d, d); A.append(P); b.append(P@p)
    for i, val in enumerate((x, s, z)):
        if val is not None:
            e = np.zeros((1, 3)); e[0, i] = 3.; A.append(e); b.append(np.array([3.*val]))
    X, *_ = np.linalg.lstsq(np.vstack(A), np.concatenate(b), rcond=None)
    if x == 0: X[0] = 0.
    return tuple(X)

def proy(X, v, h=False):
    c = KAM[v]; R = np.array(c['R']); p = np.array(c['pos']); X = np.array(X, float)
    if h: X = _AXP+_rodr(_AXD*c['setang'])@(X-_AXP)
    q = R@(X-p); W, H = c['ukuran']; u = W/2+c['f']*q[0]/q[2]
    return (W-u if c['cermin'] else u, H/2+c['f']*q[1]/q[2])

def campur(a, b, t=.5, d=(0, 0, 0)):
    return tuple(a[i]*(1-t)+b[i]*t+d[i] for i in range(3))

def geser(a, dx=0, ds=0, dz=0): return (a[0]+dx, a[1]+ds, a[2]+dz)

