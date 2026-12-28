"""Garis 3D dari jejak beberapa foto dengan kamera tetap. python kurva.py  -> data/garis.json (|x|, s, z)"""
import numpy as np, json, os, sys
from scipy.optimize import least_squares
from scipy.interpolate import BSpline
H = os.path.dirname(os.path.abspath(__file__)); K = json.load(open(H+'/../data/kamera.json'))['kamera']
POT = dict(a1=('Y1',420,170,1.55,-1), a2=('Y1',1150,300,1.6,-1), a3=('Y1',280,900,1.35,-1), a4=('Y1',1080,900,1.6,-1), b1=('E1',140,700,1.45,-1), b2=('E1',900,280,1.35,-1), b3=('E1',980,700,1.6,-1),
 c1=('E2',1240,540,1.4,-1), c2=('E2',1240,1000,1.4,-1), d1=('Y2',200,680,1.45,-1), d2=('Y2',850,540,1.35,-1), d3=('Y2',1500,520,1.5,-1), e1=('C2',40,640,1.5,-1), e2=('C2',850,480,1.4,-1), e3=('C2',1560,470,1.5,-1),
 g1=('G1',480,560,1.4,1), g2=('G1',1080,880,1.5,1), g3=('G1',60,600,1.5,1), w1=('W1',860,330,1.6,-1), w2=('W1',1380,180,1.6,-1), h1=('D1',560,550,1.4,1), h2=('D1',1300,380,1.35,1), h3=('D1',400,900,1.2,1), h4=('D1',1400,800,1.4,1), i1=('E3',1100,720,1.5,1), i2=('E3',1100,1080,1.5,1), i3=('C3',1240,460,1.9,1), i4=('C3',1240,850,1.9,1), j1=('D3',1300,430,1.35,1))
def proy(f, P):
    k = K[f]; q = (np.atleast_2d(P)*[1,-1,1]-np.array(k['pos']))@np.array(k['R']).T; h = q[:, :2]/q[:, 2:]; return np.array(k['pp'])+k['f']*h*(1+k['k1']*(h**2).sum(1))[:, None]
def bs(m, n, d=3):
    k = min(d, m-1); t = np.r_[np.zeros(k), np.linspace(0, 1, m-k+1), np.ones(k)]; u = np.linspace(0, 1, n); return np.nan_to_num(np.stack([BSpline(t, np.eye(m)[i], k)(np.minimum(u, 1-1e-9)) for i in range(m)], 1))
def baca():
    D = {}; n = None
    for l in open(H+'/jejak.txt', encoding='utf8'):
        l = l.split('#')[0].rstrip()
        if not l: continue
        q = l.split(); T = np.array([list(map(float, p.split(','))) for p in q[1:]])
        if l[0] != ' ': n = q[0]; D[n] = (T, [])
        else:
            c = q[0]; b = c.endswith('L'); f, x, y, s, sg = POT[c[:2]]; D[n][1].append((f, -1 if b else sg, T/s+[x, y]))
    return D
def cocok(P0, J, m=None, lam=1.):
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P0, axis=0), axis=1))]; u = np.linspace(0, L[-1], 60); Q = np.stack([np.interp(u, L, P0[:, i]) for i in range(3)], 1); m = m or max(4, min(12, len(P0)+3)); C0 = np.linalg.lstsq(bs(m, 60), Q, rcond=None)[0]; B = bs(m, 160); nol = P0[:, 0] < 1e-9; C = C0.copy()
    R = []
    for f, sg, T in J:
        c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]; n = max(4, int(c[-1]/12)); u = np.linspace(0, c[-1], n)
        from scipy.interpolate import PchipInterpolator as Pc; R.append((f, sg, Pc(c, T)(u) if len(T) > 2 else np.stack([np.interp(u, c, T[:, i]) for i in (0, 1)], 1)))
    def res(q, W=None, fs=4.):
        C = q.reshape(-1, 3); P = B@C; o = []
        for f, sg, T in R:
            U = proy(f, P*[sg, 1, 1]); a, b = U[:-1], U[1:]; ab = b-a; t = np.clip(((T[:, None]-a)*ab).sum(2)/np.maximum((ab**2).sum(1), 1e-9), 0, 1); e = T[:, None]-(a+ab*t[..., None]); d = (e**2).sum(2); k = d.argmin(1); e = e[np.arange(len(T)), k]; w = 1500/K[f]['f']; r = np.linalg.norm(e, axis=1); g = np.sqrt(2*fs*fs*(np.sqrt(1+(r/fs)**2)-1))/np.maximum(r, 1e-6); o.append((e*(g*w*np.sqrt(20/len(T)))[:, None]).ravel())
            for i, j in ((0, 0), (-1, -1)):
                z = min(np.linalg.norm(U[0]-T[i]), np.linalg.norm(U[-1]-T[i])); 
            o.append(.15*np.r_[np.minimum(np.linalg.norm(U[0]-T, axis=1).min(), 30), np.minimum(np.linalg.norm(U[-1]-T, axis=1).min(), 30)])
        o.append((np.diff(C, 3, axis=0)*60*lam).ravel()); l = np.linalg.norm(np.diff(C, axis=0), axis=1); o.append((l-l.mean())*20); o.append((C-C0).ravel()*3)
        if nol[0]: o.append([C[0, 0]*3000, (C[1, 1]-C[0, 1])*300, (C[1, 2]-C[0, 2])*300])
        if nol[-1]: o.append([C[-1, 0]*3000, (C[-2, 1]-C[-1, 1])*300, (C[-2, 2]-C[-1, 2])*300])
        return np.concatenate(o)
    for fs in (20., 6., 3.): C = least_squares(res, C.ravel(), kwargs=dict(fs=fs), max_nfev=25, x_scale='jac').x.reshape(-1, 3)
    P = B@C; s = {}
    for f, sg, T in R:
        U = proy(f, P*[sg, 1, 1]); s.setdefault(f, []).append(np.sqrt(((T[:, None]-U)**2).sum(2)).min(1).mean())
    return P, {f: round(float(np.mean(v)), 1) for f, v in s.items()}
def _k(a): n, (P0, J) = a; return n, cocok(P0, J)
if __name__ == '__main__':
    from multiprocessing import Pool
    D = baca(); D = {n: D[n] for n in D if len(sys.argv) < 2 or n in sys.argv[1].split(',')}; O = json.load(open(H+'/../data/garis.json')) if len(sys.argv) > 1 else {}
    with Pool(6) as p: R = p.map(_k, D.items(), 1)
    for n, (P, s) in R:
        O[n] = P[::2].round(4).tolist()+[P[-1].round(4).tolist()]; print(n, s, ' '.join('%.3f,%.2f,%.3f' % tuple(P[i]) for i in np.linspace(0, 159, 7).astype(int)))
    json.dump(O, open(H+'/../data/garis.json', 'w'))
