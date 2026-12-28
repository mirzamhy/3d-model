"""Kalibrasi kamera foto asli; mobil simetris, jarak sumbu 2,917 m. python ba.py info.json   Koordinat: x kanan (+), s ke belakang dari as depan, z atas."""
import numpy as np, json, sys, os
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rt
from titik import A
H = os.path.dirname(os.path.abspath(__file__)); INF = json.load(open(sys.argv[1])); WB = 2.917; F = sorted(A)
nm = lambda n: (n[:-2], -1 if n[-1] == 'L' else 1) if n[-2:] in ('_L', '_R') else (n, 0)
K = sorted({nm(n)[0] for d in A.values() for n in d}); ix = {k: i for i, k in enumerate(K)}
obs = [(i, ix[nm(n)[0]], nm(n)[1], u, n) for i, k in enumerate(F) for n, u in A[k].items()]
I, J, Sg = (np.array([o[j] for o in obs]) for j in range(3)); U = np.array([o[3] for o in obs])
g = dict(emF=(0,-1.0,.75), emR=(0,3.75,.95), hubF=(1.0,0,.35), hubR=(1.0,WB,.35), hlI=(.45,-.9,.7), hlO=(.88,-.45,.8), fI=(.62,-.93,.5), fTO=(.9,-.75,.52), fB=(.88,-.8,.32), k1=(.32,-1.0,.68), k2=(.36,-1.05,.35), k3=(.25,-1.05,.22), k4=(.06,-1.08,.22), k5=(.08,-1.05,.68), mirO=(1.0,.75,1.05), dloF=(.8,.55,.9), dloR=(.7,2.5,1.05), dloB=(.8,1.8,.95), dT=(.62,1.85,1.25), tlO=(.88,3.45,.85), tlI=(.4,3.75,.82), epTF=(.92,3.65,1.3), epTR=(.92,4.,1.3), epBF=(.92,3.65,1.1), snB=(.5,3.5,.98), snF=(.5,3.3,1.), siT=(.9,2.15,.75), siB=(.88,2.1,.45), skL=(.9,2.4,.25), rbl=(1.,3.5,.6), ffl=(.95,-.45,.65), hdl=(.88,1.7,.8), fl1=(.72,-.45,.8), fl2=(.75,.3,.9), hpl=(.45,-.6,.8), tow=(.42,-1.,.45), spL=(.95,-.7,.12), wsB=(.7,.45,.95), wsT=(.55,1.2,1.25), lat1=(.35,3.8,.6), lat2=(.55,3.75,.5), rv1=(.85,3.75,.6), rv2=(.85,3.8,.35), df=(.65,3.85,.2))
X0 = np.array([g[k] for k in K])
az = dict(A0=20, A1=-22, A2=0, A3=88, A4=180, A5=-160, A10=-130, B0=-42, B7=32, B11=-122); D0 = dict(A0=2.6, A1=2.6, A2=2.6, A3=5, A4=2.8, A5=3, A10=6, B0=5, B7=4, B11=7); hh = dict(A3=1.2, B0=1.7, B7=2.2)
nF = len(F); nK = len(K); PP = np.array([INF[k]['pp'] for k in F]); f0 = np.array([2200. if k[0] == 'A' and k != 'A10' else 2600. for k in F])
def look(k):
    a = np.radians(az[k]); d = D0[k]; C = np.array([-np.sin(a)*(d+.9), -1.35+np.cos(a)*(d+2.3), hh.get(k, 1.4)]); z = np.array([0, -1.35, .7])-C; z /= np.linalg.norm(z); x = np.cross(z, [0, 0, 1.]); x /= np.linalg.norm(x); return np.r_[Rt.from_matrix(np.array([x, np.cross(z, x), z])).as_rotvec(), C]
c0 = np.concatenate([look(k) for k in F])
def un(p): c = p[:6*nF].reshape(nF, 6); X = p[6*nF:6*nF+3*nK].reshape(-1, 3); q = p[6*nF+3*nK:]; return c, X, np.exp(q[:nF]), PP+q[nF:3*nF].reshape(nF, 2)*100, q[3*nF:4*nF]
def rr(p):
    c, X, f, pp, k1 = un(p); R = Rt.from_rotvec(c[:, :3]).as_matrix(); P = np.stack([X[J, 0]*Sg, -X[J, 1], X[J, 2]], 1); q = np.einsum('nij,nj->ni', R[I], P-c[I, 3:]); h = q[:, :2]/np.maximum(q[:, 2:], .2); r2 = (h**2).sum(1); return pp[I]+f[I, None]*h*(1+k1[I]*r2)[:, None]-U
SOFT = {'k2': .3, 'k1': .6, 'k5': .6, 'mirO': .4, 'dloF': .4, 'spL': .5, 'siT': .5, 'siB': .5, 'dloR': .6, 'epTF': .7, 'wsB': .5, 'wsT': .5, 'fl2': .4, 'k3': .7}; SC = np.array([SOFT.get(K[j], 1.) for j in J])*.4
def res(p):
    c, X, f, pp, k1 = un(p); h, b = X[ix['hubF']], X[ix['hubR']]; q = p[6*nF+3*nK:]; a = [F.index(k) for k in F if k[0] == 'A' and k != 'A10']
    return np.concatenate([(rr(p)*SC[:, None]).ravel(), [h[1]*3000, (b[1]-WB)*3000, (h[2]-.345)*500, (b[2]-.350)*500, (h[0]-b[0])*200, X[ix['emF'], 0]*3000, X[ix['emR'], 0]*3000], q[nF:3*nF]*6, k1*40, (q[a]-q[a].mean())*4, (X-X0).ravel()*.5])
p = np.concatenate([c0, X0.ravel(), np.log(f0), np.zeros(3*nF)])
m = np.r_[np.ones(6*nF, bool), np.zeros(3*nK, bool), np.ones(nF, bool), np.zeros(3*nF, bool)]
def part(q): r = p.copy(); r[m] = q; return res(r)
p[m] = least_squares(part, p[m], loss='soft_l1', f_scale=20, x_scale='jac', max_nfev=150).x
for fs in (15, 5, 2): p = least_squares(res, p, loss='soft_l1', f_scale=fs, x_scale='jac', max_nfev=80).x
c, X, f, pp, k1 = un(p); e = rr(p); r = np.linalg.norm(e, axis=1); print('median %.2f rata %.2f' % (np.median(r), r.mean()))
for i, k in enumerate(F): print(k, 'cam', (c[i, 3:]*[1, -1, 1]).round(2), 'f %.0f pp %s k1 %.3f' % (f[i], (pp[i]-PP[i]).round(0), k1[i]), 'sisa med %.1f' % np.median(r[I == i]))
for k in K: print(k, np.round(X[ix[k]], 3).tolist(), '%.1f/%d' % (r[J == ix[k]].mean(), (J == ix[k]).sum()), end=' | ')
print()
for o in np.argsort(-r*SC)[:34]: print(F[I[o]], obs[o][4], e[o].round(0).tolist(), end='; ')
json.dump(dict(kamera={k: dict(f=f[i], pp=pp[i].tolist(), k1=k1[i], pos=c[i, 3:].tolist(), R=Rt.from_rotvec(c[i, :3]).as_matrix().tolist(), ukuran=INF[k]['ukuran']) for i, k in enumerate(F)}, X={k: X[ix[k]].tolist() for k in K}), open(H+'/../data/kamera.json', 'w'))
