"""Kamera R (foto resmi sisi kanan 2917 px) dari titik yang posisi 3D-nya sudah dihitung di foto lain."""
import json, math, numpy as np
from pathlib import Path
F = Path(__file__).with_name('hasil.json'); d = json.loads(F.read_text()); T = d['titik']; S = d['kamera']['S']; RIM = .0372
P = [(T['kaca_bwh'],(2421,1172)),(T['kaca_blk'],(2094,903)),((0,.267,.959),(2108,845)),(T['sb_tip'],(424,1352)),(T['sb_ats'],(368,1298)),(T['sb_blk'],(261,1401)),((.220,1.073,.573),(836,1462)),((.212,1.135,.578),(742,1455)),
     ((RIM,0,d['ban']['RF']),(2521.5,1960)),((RIM,1.251,d['ban']['RR']),(591,1954))]
X = np.array([p[0] for p in P], float); U = np.array([p[1] for p in P], float); W, H = 2917, 2917
def rod(r):
    t = np.linalg.norm(r)+1e-15; k = r/t; K = np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]); return np.eye(3)+math.sin(t)*K+(1-math.cos(t))*K@K
R0 = np.array(S['R'])
def pr(w):
    R = rod(w[:3])@R0; q = (X-w[3:6]*[1,1,1])@R.T; return np.stack([W/2+w[6]*1000*q[:, 0]/q[:, 2], H/2+w[6]*1000*q[:, 1]/q[:, 2]], 1)
def sisa(w): return np.r_[(pr(w)-U).ravel(), (w[3]-S['pos'][0])*3]           # jarak kamera ditahan dekat kamera S
w = np.r_[0, 0, 0, S['pos'], S['f']*1.44/1000]; lam = 1.
for it in range(400):
    r = sisa(w); J = np.stack([(sisa(w+e)-r)/1e-5 for e in np.eye(7)*1e-5], 1); A = J.T@J; dw = np.linalg.solve(A+lam*np.diag(np.diag(A)+1e-9), -J.T@r)
    if (sisa(w+dw)**2).sum() < (r**2).sum(): w = w+dw; lam = max(lam/3, 1e-9)
    else: lam *= 4
e = np.linalg.norm(pr(w)-U, axis=1); print('sisa px', e.round(1), 'rms', round(float((e**2).mean()**.5), 2), '= mm', round(float((e**2).mean()**.5)/1.543, 2)); print('pos', w[3:6].round(3), 'f', round(w[6]*1000))
d['kamera']['R'] = dict(pos=w[3:6].tolist(), R=(rod(w[:3])@R0).tolist(), f=float(w[6]*1000), setang=0., pp=[W/2, H/2], ukuran=[W, H], cermin=False); F.write_text(json.dumps(d))
