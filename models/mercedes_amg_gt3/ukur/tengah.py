"""Titik garis tengah (x = 0): letak (s, z) yang jatuh di jejak semua foto. python tengah.py"""
import numpy as np
from kurva import baca, proy, K
from scipy.optimize import least_squares
D = baca()
def jr(u, T): a, b = T[:-1], T[1:]; ab = b-a; t = np.clip(((u-a)*ab).sum(1)/np.maximum((ab**2).sum(1), 1e-9), 0, 1); e = u-(a+ab*t[:, None]); i = np.linalg.norm(e, axis=1).argmin(); return e[i]
def tl(T):          # perpanjang ujung
    a, b = T[0]-T[1], T[-1]-T[-2]; return np.vstack([T[0]+a/np.linalg.norm(a)*250, T, T[-1]+b/np.linalg.norm(b)*250])
for n, m, awal, x in (('hfF','',(-.75,.61),0),('gO','a',(-.84,.48),0),('gO','b',(-.86,.11),0),('chB','',(-.9,.09),0),('spO','',(-.95,.08),0),('wsb','',(.71,.82),0),('wst','',(1.38,1.16),0),('rwb','',(3.05,.95),0),('lip','',(3.55,.89),0),('lidB','',(3.61,.70),0),('bb','',(3.67,.42),0),('wst','',(1.4,1.15),.3),('wsb','',(.74,.82),.3),('rwb','',(3.05,.95),.25),('spO','',(-.95,.08),.4),('chB','',(-.89,.08),.4),('gO','a',(-.82,.46),.3),('gO','b',(-.80,.11),.3)):
    J = [(f, sg, T) for f, sg, T in D[n][1] if not (f in ('Y2', 'C2') and n in ('spO', 'chB'))]
    if n == 'gO': J = [(f, sg, T[:len(T)//2] if m == 'a' else T[len(T)//2:]) for f, sg, T in J]
    def r(p, d=0):
        o = [jr(proy(f, [[x*sg, p[0], p[1]]])[0], tl(T))*1500/K[f]['f'] for f, sg, T in J]; return np.array(o) if d else np.r_[np.ravel(o), (np.array(p)-awal)*4]
    q = least_squares(r, awal, loss='soft_l1', f_scale=4).x; print(n+m, x, q.round(3), {f+('' if sg*x >= 0 else ''): round(float(np.linalg.norm(e)), 1) for (f, sg, _), e in zip(J, r(q, 1))})
