"""Garis 3D dari jejak beberapa foto dengan kamera tetap. python kurva.py [nama,..] -> data/garis.json (|x|, s, z)
Tiap garis adalah fungsi dari satu sumbu utama (x, s, z, atau sudut roda), jadi tidak bisa melingkar balik."""
import numpy as np, json, os, sys
from scipy.optimize import least_squares
from scipy.interpolate import BSpline, PchipInterpolator as Pc
H = os.path.dirname(os.path.abspath(__file__)); K = json.load(open(H+'/../data/kamera.json'))['kamera']
from titik import D as _D
HR = dict(a='A1', b='B1', c='C1', e='E1', d='D1', s='S1', t='S2', y='Y1', p='A2', q='C2', r='R1'); POT = {h+str(i+1): (f, x, y, _D[f][0], 1) for h, f in HR.items() for i, (_, x, y) in enumerate(_D[f][1])}
from potongan import WL; POT.update({t: (*v, 1) for t, v in WL.items()})
RODA = dict(arF=(0., .336), arR=(2.648, .348)); TTK = json.load(open(H+'/../data/titik.json')); BOB = dict(S1=.8, S2=.8, Y1=.7, R1=.5, E1=.9)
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
        else: c = q[0]; f, x, y, s, _ = POT[c[:2]]; D[n][1].append((f, dict(L=-1, R=1)[c[2]], T/s+[x, y]))
    return D
def cocok(nama, P0, J, N=90):
    rd = RODA.get(nama[:3])
    if rd: ke = lambda P: np.c_[np.unwrap(np.arctan2(P[:, 2]-rd[1], P[:, 1]-rd[0])), P[:, 0], np.hypot(P[:, 1]-rd[0], P[:, 2]-rd[1])]; dari = lambda a, C: np.c_[C[:, 0], rd[0]+C[:, 1]*np.cos(a), rd[1]+C[:, 1]*np.sin(a)]; Q0 = ke(P0)
    else: ax = int(np.abs(P0[-1]-P0[0]).argmax()); ot = [i for i in range(3) if i != ax]; Q0 = P0[:, [ax]+ot]; dari = lambda a, C: np.stack([{ax: a, ot[0]: C[:, 0], ot[1]: C[:, 1]}[i] for i in range(3)], 1)
    a = np.linspace(Q0[0, 0], Q0[-1, 0], N); g = 1 if Q0[-1, 0] > Q0[0, 0] else -1; Q = np.stack([np.interp(a*g, Q0[:, 0]*g, Q0[:, i]) for i in (1, 2)], 1); m = 9 if rd else max(4, min(8, len(P0)+3)); B = bs(m, N); C0 = np.linalg.lstsq(B, Q, rcond=None)[0]; kunci = [i for i, k in ((0, 0), (-1, -1)) if any(np.abs(np.array(q)-P0[k]).max() < .0015 for q in TTK)]; sim = not rd and ax == 0 and P0[0, 0] < 1e-9; x0 = not rd and np.abs(P0[:, 0]).max() < 1e-9
    R = []
    for f, sg, T in J: c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]; n = max(4, min(50, int(c[-1]/16))); u = np.linspace(0, c[-1], n); R.append((f, sg, Pc(c, T)(u) if len(T) > 2 else np.stack([np.interp(u, c, T[:, i]) for i in (0, 1)], 1)))
    def res(q, fs=4.):
        C = q.reshape(-1, 2); P = dari(a, B@C); o = []
        for f, sg, T in R:
            U = proy(f, P*[sg, 1, 1]); p, ab = U[:-1], U[1:]-U[:-1]; t = np.clip(((T[:, None]-p)*ab).sum(2)/np.maximum((ab**2).sum(1), 1e-9), 0, 1); e = T[:, None]-(p+ab*t[..., None]); d = (e**2).sum(2); k = d.argmin(1); e = e[np.arange(len(T)), k]; r = np.linalg.norm(e, axis=1); g = np.sqrt(2*fs*fs*(np.sqrt(1+(r/fs)**2)-1))/np.maximum(r, 1e-6); o.append((e*(g*BOB.get(f, 1.)*np.sqrt(20/len(T)))[:, None]).ravel())
        o += [(np.diff(C, 3, axis=0)*40).ravel(), ((np.diff(C, 2, axis=0)-np.diff(C0, 2, axis=0))*15).ravel(), (C-C0).ravel()*6]+[(C[i]-C0[i])*3000 for i in kunci]
        if sim: o.append((C[1]-C[0])*300)
        if x0: o.append(C[:, 0]*3000)
        return np.concatenate(o)
    C = C0
    for fs in (20., 5., 3.): C = least_squares(res, C.ravel(), kwargs=dict(fs=fs), max_nfev=15, x_scale='jac').x.reshape(-1, 2)
    P = dari(a, B@C); s = {}
    for f, sg, T in R: U = proy(f, P*[sg, 1, 1]); s.setdefault(f, []).append(np.sqrt(((T[:, None]-U)**2).sum(2)).min(1).mean())
    return P, {f: round(float(np.mean(v)), 1) for f, v in s.items()}
def _k(a): n, (P0, J) = a; return n, cocok(n, P0, J)
if __name__ == '__main__':
    from multiprocessing import Pool
    D = baca(); D = {n: D[n] for n in D if len(sys.argv) < 2 or n in sys.argv[1].split(',')}; O = json.load(open(H+'/../data/garis.json')) if len(sys.argv) > 1 else {}
    with Pool(5) as p: R = p.map(_k, D.items(), 1)
    for n, (P, s) in R:
        O[n] = P[::2].round(4).tolist()+[P[-1].round(4).tolist()]; print(n, ' '.join(f'{k}:{v}' for k, v in s.items()), '|', ' '.join('%.3f,%.2f,%.3f' % tuple(P[i]) for i in np.linspace(0, len(P)-1, 6).astype(int)))
    json.dump(O, open(H+'/../data/garis.json', 'w'))
