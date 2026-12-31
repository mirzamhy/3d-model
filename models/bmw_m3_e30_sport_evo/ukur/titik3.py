"""Titik 3D dari dua foto atau lebih. python titik3.py -> data/titik3.json"""
import numpy as np, json
from scipy.optimize import least_squares
from kurva import POT, K, proy, H
O = {}
for l in open(H+'/titik2.txt', encoding='utf8'):
    q = l.split('#')[0].split()
    if len(q) < 3: continue
    n, S = q[0], []
    for a, b in zip(q[1::2], q[2::2]):
        if b == '0,0': continue
        bL = a.endswith('L'); bR = a.endswith('R')
        f, x, y, s, sg = POT[a[:2]]; sg = -1 if bL else (1 if bR else sg)
        S.append((f, sg, np.array(list(map(float, b.split(','))))/s+[x, y]))
    B = None
    for s0 in (-.7, .0, .7, 1.8, 2.6, 3.4):
        for z0 in (.25, .65, 1.15):
            r = least_squares(lambda p: np.concatenate([(proy(f, np.array([[0 if n[0] == '0' else p[0]*sg, p[1], p[2]]]))[0]-u)*1500/K[f]['f'] for f, sg, u in S]+[[(p[0]-.7)*.05]]), [.7, s0, z0], loss='soft_l1', f_scale=5)
            if B is None or r.cost < B.cost: B = r
    p = B.x.copy(); p[0] = 0 if n[0] == '0' else p[0]; O[n.lstrip('0')] = p.round(4).tolist(); e = [round(float(np.linalg.norm(proy(f, np.array([p*[sg, 1, 1]]))[0]-u)), 1) for f, sg, u in S]; print(n, p.round(3).tolist(), e, end=' | ')
print()
json.dump(O, open(H+'/../data/titik3.json', 'w'))
