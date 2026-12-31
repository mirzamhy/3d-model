"""Garis 3D dari jejak beberapa foto dengan kamera tetap. python kurva.py  -> data/garis.json (|x|, s, z)"""
import numpy as np, json, os, sys
from scipy.optimize import least_squares
from scipy.interpolate import BSpline
H = os.path.dirname(os.path.abspath(__file__)); K = json.load(open(H+'/../data/kamera_akhir.json'))['kamera']
# POT: kode -> (foto, x0, y0, scale, side_sign: -1=_L, +1=_R)
POT = dict(
    d1=('D1', 420, 460, 0.95, 1),     # D1 full front fascia, hood, bumper, splitter, flares (_R=+1, d1L=_L)
    d2=('D1', 550, 140, 1.10, 1),     # D1 windshield, roof crown, A-pillars, cowl (_R=+1, d2L=_L)
    d3=('D2', 420, 390, 0.85, 1),     # D2 elevated full front fascia & hood (_R=+1, d3L=_L)
    f1=('FL1', 160, 740, 1.35, -1),   # FL1 front-left nose, splitter, grille, hood, front arch (_L=-1, f1R=_R)
    f2=('FL1', 640, 560, 1.10, -1),   # FL1 front-left cabin, door, skirt, rear box-flare (_L=-1, f2R=_R)
    f3=('FL2', 320, 680, 1.30, -1),   # FL2 elevated front-left nose, hood, front box-flare shelf (_L=-1, f3R=_R)
    f4=('FL2', 780, 480, 1.10, -1),   # FL2 elevated cabin, windshield, roof, side, rear haunch & wing (_L=-1, f4R=_R)
    r1=('FR1', 960, 690, 1.25, 1),    # FR1 front-right nose, grille, bumper, splitter, front arch (_R=+1, r1L=_L)
    r2=('FR1', 420, 480, 1.05, 1),    # FR1 front-right cabin, roof, door, rear box-flare & wing (_R=+1, r2L=_L)
    r3=('FR2', 520, 550, 0.95, 1),    # FR2 elevated full front-right 3/4 (_R=+1, r3L=_L)
    s1=('SL1', 180, 620, 1.50, -1),   # SL1 left side front nose, hood, front arch, box-flare, front door (_L=-1)
    s2=('SL1', 640, 510, 1.25, -1),   # SL1 left side greenhouse, A/B/C pillars, door, swage, skirt (_L=-1)
    s3=('SL1', 1360, 520, 1.45, -1),  # SL1 left side C-pillar, rear quarter, arch, trunk, wing, rear bumper (_L=-1)
    t1=('SR1', 1180, 540, 1.35, 1),   # SR1 right side front nose, hood, front arch, box-flare, front door (_R=+1)
    t2=('SR1', 240, 510, 1.20, 1),    # SR1 right side rear bumper, wing, trunk, C-pillar, rear arch, roof, door (_R=+1)
    l1=('RL1', 940, 460, 1.15, -1),   # RL1 rear-left 3/4 tail, wing, trunk, C-pillar, rear glass, taillights, bumper (_L=-1, l1R=_R)
    l2=('RL1', 240, 480, 1.10, -1),   # RL1 rear-left 3/4 side, rear & front box-flares, door, greenhouse (_L=-1)
    l3=('RL2', 1160, 520, 1.25, -1),  # RL2 wide rear-left 3/4 rear haunch, C-pillar, trunk, wing, bumper (_L=-1, l3R=_R)
    q1=('RR1', 200, 520, 1.25, 1),    # RR1 rear-right 3/4 tail, wing, trunk, rear glass, taillights, bumper (_R=+1, q1L=_L)
    q2=('RR1', 800, 520, 1.05, 1),    # RR1 rear-right 3/4 side, cabin, door, rear & front box-flares (_R=+1)
    q3=('RR2', 240, 440, 1.05, 1),    # RR2 telephoto rear-right 3/4 tail, wing, trunk, C-pillar, rear glass, bumper (_R=+1, q3L=_L)
    b1=('B1', 620, 260, 1.05, 1),     # B1 straight rear full — roof, rear glass, C-pillars, wing, trunk, taillights (_R=+1, b1L=_L)
    b2=('B1', 620, 540, 1.10, 1),     # B1 straight rear lower — trunk, taillights, bumper, valance, rear flares (_R=+1, b2L=_L)
)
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
            c = q[0]; bL = c.endswith('L'); bR = c.endswith('R'); f, x, y, s, sg = POT[c[:2]]; D[n][1].append((f, -1 if bL else (1 if bR else sg), T/s+[x, y]))
    return D
def cocok(P0, J, m=None, lam=1.):
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P0, axis=0), axis=1))]; u = np.linspace(0, L[-1], 60); Q = np.stack([np.interp(u, L, P0[:, i]) for i in range(3)], 1); m = m or max(4, min(12, len(P0)+3)); C0 = np.linalg.lstsq(bs(m, 60), Q, rcond=None)[0]; B = bs(m, 160); nol = P0[:, 0] < 1e-9; semua_nol = bool(nol.all()); C = C0.copy()
    R = []
    for f, sg, T in J:
        c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]; n = max(4, int(c[-1]/12)); u = np.linspace(0, c[-1], n)
        from scipy.interpolate import PchipInterpolator as Pc; R.append((f, sg, Pc(c, T)(u) if len(T) > 2 else np.stack([np.interp(u, c, T[:, i]) for i in (0, 1)], 1)))
    def res(q, W=None, fs=4.):
        C = q.reshape(-1, 3); P = B@C; o = []
        for f, sg, T in R:
            U = proy(f, P*[sg, 1, 1]); a, b = U[:-1], U[1:]; ab = b-a; t = np.clip(((T[:, None]-a)*ab).sum(2)/np.maximum((ab**2).sum(1), 1e-9), 0, 1); e = T[:, None]-(a+ab*t[..., None]); d = (e**2).sum(2); k = d.argmin(1); e = e[np.arange(len(T)), k]; w = 1500/K[f]['f']; r = np.linalg.norm(e, axis=1); g = np.sqrt(2*fs*fs*(np.sqrt(1+(r/fs)**2)-1))/np.maximum(r, 1e-6); o.append((e*(g*w*np.sqrt(20/len(T)))[:, None]).ravel())
            o.append(.15*np.r_[np.minimum(np.linalg.norm(U[0]-T, axis=1).min(), 30), np.minimum(np.linalg.norm(U[-1]-T, axis=1).min(), 30)])
        o.append((np.diff(C, 3, axis=0)*60*lam).ravel()); l = np.linalg.norm(np.diff(C, axis=0), axis=1); o.append((l-l.mean())*20); o.append((C-C0).ravel()*3)
        if semua_nol:
            o.append(C[:, 0]*3000)
        else:
            if nol[0]: o.append([C[0, 0]*3000, (C[1, 1]-C[0, 1])*300, (C[1, 2]-C[0, 2])*300])
            if nol[-1]: o.append([C[-1, 0]*3000, (C[-2, 1]-C[-1, 1])*300, (C[-2, 2]-C[-1, 2])*300])
        return np.concatenate(o)
    for fs in (20., 6., 3.): C = least_squares(res, C.ravel(), kwargs=dict(fs=fs), max_nfev=25, x_scale='jac').x.reshape(-1, 3)
    if semua_nol: C[:, 0] = 0.0
    P = B@C; s = {}
    for f, sg, T in R:
        U = proy(f, P*[sg, 1, 1]); s.setdefault(f, []).append(np.sqrt(((T[:, None]-U)**2).sum(2)).min(1).mean())
    return P, {f: round(float(np.mean(v)), 1) for f, v in s.items()}
def _k(a): n, (P0, J) = a; return n, cocok(P0, J)
if __name__ == '__main__':
    from multiprocessing import Pool
    D = baca(); D = {n: D[n] for n in D if len(sys.argv) < 2 or n in sys.argv[1].split(',')}; O = json.load(open(H+'/../data/garis.json')) if len(sys.argv) > 1 and os.path.exists(H+'/../data/garis.json') else {}
    with Pool(6) as p: R = p.map(_k, D.items(), 1)
    for n, (P, s) in R:
        O[n] = P[::2].round(4).tolist()+[P[-1].round(4).tolist()]; print(n, s, ' '.join('%.3f,%.2f,%.3f' % tuple(P[i]) for i in np.linspace(0, 159, 7).astype(int)))
    json.dump(O, open(H+'/../data/garis.json', 'w'))
