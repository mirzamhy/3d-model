"""sinar.py : potong sinar foto dengan bidang. import: q('B0L',[(x,y)..], x=.9) -> (|x|,s,z)"""
import numpy as np; from kurva import K
def q(fs, uv, **a):
    k = K[fs[:2]]; R = np.array(k['R']); uv = np.atleast_2d(np.array(uv, float)); h = (uv-np.array(k['pp']))/k['f']; g = h.copy()
    for _ in range(12): g = h/(1+k['k1']*(g**2).sum(1))[:, None]
    d = np.c_[g, np.ones(len(g))]@R; o = np.array(k['pos']); d, o = d*[1, -1, 1], o*[1, -1, 1]; (n, c), = a.items(); i = 'xsz'.index(n); c = c*(-1 if n == 'x' and fs[2] == 'L' else 1); t = (c-o[i])/d[:, i]; P = o+d*t[:, None]; P[:, 0] *= (1 if fs[2] == 'R' else -1); return P.round(3)
