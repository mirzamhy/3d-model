"""Titik 3D dari dua foto atau lebih. python titik3.py [berkas] -> data/titik3.json ; '-' setelah tag = sisi seberang"""
import numpy as np, json, sys
from scipy.optimize import least_squares
from kurva import K, proy, H
from potongan import WL, SISI
O = {}; BOB = dict(S1=.7, S2=.7, Y1=.8, R1=.4)
for l in open(H+'/titik2.txt', encoding='utf8'):
    q = l.split('#')[0].split()
    if len(q) < 3: continue
    n, S = q[0], []
    for a, b in zip(q[1::2], q[2::2]): f, x, y, s = WL[a[:2]]; S.append((f, SISI[f]*(-1 if a.endswith('-') else 1), np.array(list(map(float, b.split(','))))/s+[x, y]))
    B = None
    for s0 in (-.6, .6, 2, 3.2):
        for z0 in (.3, .9):
            r = least_squares(lambda p: np.concatenate([(proy(f, np.array([[0 if n[0] == '0' else p[0]*sg, p[1], p[2]]]))[0]-u)*BOB.get(f, 1.) for f, sg, u in S]+[[(p[0]-.7)*3]]), [.7, s0, z0], loss='soft_l1', f_scale=5)
            if B is None or r.cost < B.cost: B = r
    p = B.x.copy(); p[0] = 0 if n[0] == '0' else p[0]; O[n.lstrip('0')] = p.round(4).tolist(); print(n, *p.round(3).tolist(), [f'{f}:{np.linalg.norm(proy(f, np.array([p*[sg, 1, 1]]))[0]-u):.0f}' for f, sg, u in S])
json.dump(O, open(H+'/../data/titik3.json', 'w'))
