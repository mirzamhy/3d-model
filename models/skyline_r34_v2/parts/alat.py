"""Alat bantu geometri 2D untuk kontur panel."""
import math
import numpy as np
from mathutils import Vector

def bulat(P, r, n=5):
    o = []; N = len(P); R = r if isinstance(r, (list, tuple)) else [r]*N
    for i in range(N):
        p, a, b = (Vector(P[(i+j)%N]) for j in (0, -1, 1))
        f = min(R[i], (a-p).length*.48, (b-p).length*.48)
        if f < 1e-5:
            o.append(tuple(p)); continue
        da, db = (a-p).normalized()*f, (b-p).normalized()*f
        for t in np.linspace(0, 1, n):
            o.append(tuple((p+da)*(1-t)**2 + p*2*t*(1-t) + (p+db)*t*t))
    return o

def _luas(P):
    return sum(P[i][0]*P[(i+1)%len(P)][1] - P[(i+1)%len(P)][0]*P[i][1] for i in range(len(P))) / 2

def _geser(P, d):
    o = []; N = len(P)
    for i in range(N):
        p, a, b = (Vector(P[(i+j)%N]) for j in (0, -1, 1))
        e, f = (p-a), (b-p)
        e = e.normalized() if e.length > 1e-9 else f.normalized()
        f = f.normalized() if f.length > 1e-9 else e
        n1, n2 = Vector((-e.y, e.x)), Vector((-f.y, f.x))
        m = n1+n2; k = m.dot(n1)
        o.append(tuple(p + m*(d/max(k, .35))))
    return o
