"""Kamera tambahan dari foto dekat (N, F, E, I), dipasang ke titik yang sudah diketahui, lalu dihaluskan bersama titik baru.
Titik lama boleh bergeser sedikit (prior 4 mm). Hasil digabung ke hasil.json. Jalankan setelah hitung.py."""
import json, math, sys, numpy as np
from scipy.optimize import least_squares
import titik as tt
tt.J.update(N1=(250,0,560), F1=(0,0,400), E1=(0,0,810), I1=(100,0,810), Q1=(0,0,810))
UK = dict(N=(1024,608), F=(400,300), E=(1024,608), I=(1024,608), ); CM = dict(N=0, F=0, E=1, I=1, Q=0)
w = tt.w
# n -> {foto: piksel layar jendela}; 'm' = sisi seberang. SEM = titik baru, c = garis tengah
O = {
'cowl_ats':dict(N=(140,125)), 'lamp_ats':dict(N=(250,340),F=(183,108)), 'lamp_sdt':dict(N=(605,905),F=(516,665)), 'bahu':dict(N=(42,575),I=(330,605)),
'vent_bwh':dict(N=(195,583)), 'vent_dpn':dict(N=(262,573)), 'cowl_dpn':dict(N=(885,850),F=(835,582)),
'visor_uj':dict(N=(785,503),F=(738,238),S=('S10',713,260),c=1), 'jari':dict(N=(445,578),F=(350,305),S=('S10',633,430),A=('A1',612,640),D=('D1',598,655)),
'sein_uj':dict(N=(675,675),F=(598,403),S=('S10',838,503),A=('A1',735,683),D=('D1',732,680)), 'lamp_btm':dict(F=(440,780),S=('S2',592,593),A=('A1',662,850),D=('D1',680,868)),
'lipat':dict(F=(680,462),S=('S10',978,600)),
'lb_dpn':dict(E=(497,385)), 'bhl_dpn':dict(E=(405,278)), 'ekor_uj':dict(E=(992,176)), 'mrh_ats':dict(E=(848,198),S=('S3',303,218),B=('B2',903,148)),
'mrh_bwh':dict(E=(763,338),S=('S3',392,345),B=('B2',825,250)), 'mrh_uj':dict(E=(950,312),S=('S3',352,347),B=('B2',920,250)),
'kait':dict(I=(828,392),S=('S8',538,445),c=1), 'leher':dict(I=(790,212),Im=(893,200),S=('S8',467,178),K=('K1',925,572),Bm=('B1',640,527)),
'stk':dict(Im=(862,825),I=(712,885),B=('B4',530,297),Bm=('B4',608,290),S=('S12',485,315)),
'tul':dict(Im=(828,565),I=(655,628),B=('B4',480,165),Bm=('B4',565,157)),
}
H = json.load(open('hasil.json')); KAM = H['kamera']; T0 = {k: np.array(v) for k, v in H['titik'].items() if k in tt.P}; EX = list('NFEI')
def rodr(r):
    t = np.linalg.norm(r)
    if t < 1e-12: return np.eye(3)
    k = r/t; M = np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]); return np.eye(3)+math.sin(t)*M+(1-math.cos(t))*M@M
def look(pos, tgt):
    f = np.array(tgt, float)-pos; f /= np.linalg.norm(f); up = np.array([0,0,1.]); r = -np.cross(f, up); r /= np.linalg.norm(r); u = up-(up@f)*f; u /= np.linalg.norm(u); return np.stack([r, -u, f])
def px(v, q): return np.array([(UK[v][0]-q[0]) if CM[v] else q[0], q[1]], float)
OB = []                                        # (nama, foto, seberang, piksel cermin)
for n, d in O.items():
    for k, q in d.items():
        if k == 'c': continue
        v = k[0]; m = k.endswith('m')
        if v in EX: OB.append((n, v, m, px(v, w(v+'1', *q))))
        else: a = w(*q); W = KAM[v]['ukuran'][0]; OB.append((n, v, m, np.array([W-a[0] if KAM[v]['cermin'] else a[0], a[1]])))
def pr(p, R, f, c, X): Y = (X-p)@R.T; return np.stack([c[0]+f*Y[:, 0]/Y[:, 2], c[1]+f*Y[:, 1]/Y[:, 2]], 1), Y[:, 2]
def pnp(v, X, U, sg, ulang=1):
    W, Hh = UK[v]; best = None; pus = X.mean(0)
    arah = {'N':(.45,-.8,.3),'F':(.35,-.9,.2),'E':(.5,.8,.35),'I':(.35,.75,.8),'Q':(.3,.6,.8)}[v]
    for jar in (.7, 1.3, 3.):
        for geser in ((0,0,0),(.3,0,0),(-.3,0,0),(0,0,.25),(0,0,-.25)):
            d = np.array(arah)+geser; d /= np.linalg.norm(d); p0 = pus+d*jar; R0 = look(p0, pus); sp = np.linalg.norm(X-pus, axis=1).mean(); su = np.linalg.norm(U-U.mean(0), axis=1).mean(); f0 = su/sp*jar*1.2
            def r(q):
                R = rodr(q[3:6])@R0; e, z = pr(q[:3], R, math.exp(q[6]), (W/2+q[7]*W, Hh/2+q[8]*W), X); return np.r_[((e-U)/sg).ravel(), q[7:9]/.03, (z < .05)*50.]
            b = least_squares(r, np.r_[p0, 0,0,0, math.log(f0), 0,0], loss='soft_l1', f_scale=3., max_nfev=60, x_scale='jac')
            if best is None or b.cost < best[0]: best = (b.cost, b.x, R0)
    _, q, R0 = best; return dict(pos=q[:3], R=rodr(q[3:6])@R0, f=math.exp(q[6]), pp=np.array([W/2+q[7]*W, Hh/2+q[8]*W]))
def ray(v, u):
    c = CAM[v]; d = np.array([(u[0]-c['pp'][0])/c['f'], (u[1]-c['pp'][1])/c['f'], 1.])@np.array(c['R']); return np.array(c['pos']), d/np.linalg.norm(d)
CAM = {v: dict(pos=np.array(c['pos']), R=np.array(c['R']), f=c['f'], pp=np.array(c['pp'])) for v, c in KAM.items() if v not in EX}
X = dict(T0); SG = dict(N=2., F=1., E=2., I=2., Q=2., S=4., A=1.3, B=1.3, D=1., K=1.)
def tri(n):
    A = []; b = []
    for m, v, s, u in OB:
        if m != n or v not in CAM: continue
        p, d = ray(v, u)
        if s: p = p*[-1,1,1]; d = d*[-1,1,1]
        M = np.eye(3)-np.outer(d, d); A.append(M); b.append(M@p)
    if O[n].get('c'): A.append(np.array([[1.,0,0]])*3); b.append(np.zeros(1))
    return np.linalg.lstsq(np.vstack(A), np.concatenate(b), rcond=None)[0] if len(A) > 1 else None
for v in EX:
    for n in O:
        if n not in T0: t = tri(n); X.update({n: t} if t is not None else {})
    L = [(X[n]*([-1,1,1] if s else [1,1,1]), u) for n, f, s, u in OB if f == v and n in X]
    if len(L) < 5: print(v, 'titik kurang', len(L)); continue
    CAM[v] = pnp(v, np.array([a for a, _ in L]), np.array([b for _, b in L]), SG[v]); print('pnp', v, len(L), CAM[v]['pos'].round(2), round(CAM[v]['f']))
for n in O:
    if n not in T0: X[n] = tri(n)
NM = [n for n in O if X.get(n) is not None]; EV = [v for v in EX if v in CAM]
def buka(q):
    C = {}
    for j, v in enumerate(EV): c = CAM[v]; a = q[j*9:j*9+9]; C[v] = (a[:3], rodr(a[3:6])@c['R'], c['f']*math.exp(a[6]), c['pp']+a[7:9]*UK[v][0])
    return C, q[9*len(EV):].reshape(-1, 3)
def res(q, det=False):
    C, Y = buka(q); r = []; D = {}
    for n, v, s, u in OB:
        if n not in NM or (v in EX and v not in C): continue
        p, R, f, c = C[v] if v in C else tuple(CAM[v][k] for k in ('pos','R','f','pp')); e = pr(p, R, f, c, (Y[NM.index(n)]*([-1,1,1] if s else [1,1,1]))[None])[0][0]-u; r.append(e/SG[v]); D[n, v+('m' if s else '')] = e
    for i, n in enumerate(NM):
        if n in T0: r.append((Y[i]-T0[n])/.004)
        if O[n].get('c'): r.append([Y[i][0]/.0005])
    for j in range(len(EV)): r.append(np.array([*(q[j*9+7:j*9+9]/.04), q[j*9+6]/.5]))
    r = np.concatenate([np.ravel(a) for a in r]); return (r, D) if det else r
q = np.r_[np.concatenate([np.r_[CAM[v]['pos'], np.zeros(6)] for v in EV]), np.concatenate([X[n] for n in NM])]
b = least_squares(res, q, loss='soft_l1', f_scale=2.5, max_nfev=80, x_scale='jac'); C, Y = buka(b.x); _, D = res(b.x, True); J = b.jac; sd = np.sqrt(np.diag(np.linalg.pinv(J.T@J)))[9*len(EV):].reshape(-1, 3)*1000
for v in EV: e = [np.hypot(*D[k]) for k in D if k[1][0] == v]; print(v, 'rms %.1f maks %.1f' % (np.sqrt(np.mean(np.square(e))), max(e)), C[v][0].round(2), 'f %.0f' % C[v][2])
for i, n in enumerate(NM): print(f'{n:9s} x{Y[i][0]:7.3f} s{Y[i][1]:7.3f} z{Y[i][2]:7.3f} ±{sd[i][0]:3.0f},{sd[i][1]:3.0f},{sd[i][2]:3.0f}', ('geser %.0f mm ' % (np.linalg.norm(Y[i]-T0[n])*1000)) if n in T0 else '', ' '.join(f'{k[1]}:{np.hypot(*D[k]):.0f}' for k in D if k[0] == n))
for i, n in enumerate(NM): H['titik'][n] = Y[i].round(4).tolist()
for v in EV: H['kamera'][v] = dict(pos=C[v][0].tolist(), R=C[v][1].tolist(), f=C[v][2], setang=0., pp=C[v][3].tolist(), ukuran=UK[v], cermin=bool(CM[v]))
json.dump(H, open('hasil.json', 'w'), indent=1)
