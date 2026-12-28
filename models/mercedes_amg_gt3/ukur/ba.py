"""Kalibrasi kamera foto asli; mobil simetris, jarak sumbu dicoba 2,63 m (mobil jalan), skala akhir diuji dengan panjang dan pelek. python ba.py info.json   Koordinat: x kanan (+), s ke belakang dari as depan, z atas."""
import numpy as np, json, sys, os
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rt
from titik import A
H = os.path.dirname(os.path.abspath(__file__)); INF = json.load(open(sys.argv[1])); WB = float(os.environ.get("WB", "2.63")); F = sorted(A)
nm = lambda n: (n[:-2], -1 if n[-1] == 'L' else 1) if n[-2:] in ('_L', '_R') else (n, 0)
K = sorted({nm(n)[0] for d in A.values() for n in d}); ix = {k: i for i, k in enumerate(K)}
obs = [(i, ix[nm(n)[0]], nm(n)[1], u, n) for i, k in enumerate(F) for n, u in A[k].items()]
I, J, Sg = (np.array([o[j] for o in obs]) for j in range(3)); U = np.array([o[3] for o in obs])
g = dict(star=(0,-.98,.42), emF=(0,-.92,.66), hlN=(.62,-.85,.60), hlO=(.86,-.40,.82), hpl=(.45,-.6,.80), cdT=(.96,-.62,.50), cdB=(1.0,-.78,.26), cdI=(.72,-.93,.27), grO=(.66,-.90,.32), mirO=(1.0,.85,1.03), wsB=(.70,.75,.94), wsT=(.55,1.15,1.16), hvI=(.35,.55,.93), hvO=(.58,.50,.92), ffl=(.96,-.33,.66), hubF=(1.0,0,.34), hubR=(1.0,WB,.355), flBo=(.95,.25,.84), flBi=(.80,.12,.90), flFo=(.93,-.12,.82), flFi=(.75,-.28,.84), gT=(1.0,.42,.68), gU=(.93,.6,.72), gB=(.95,.8,.3), dFT=(.85,1.05,.90), dFB=(.93,.95,.35), slF=(.98,.75,.24), slR=(.99,1.4,.2), exh=(.99,1.52,.25), scT=(.97,1.8,.32), scB=(.99,2.1,.2), bpB=(.80,2.05,.93), bpT=(.62,2.1,1.17), qwR=(.72,2.55,1.03), hdl=(.90,1.9,.80), rsc=(.86,2.85,.93), rbl=(.98,2.95,.68), tlO=(.90,3.1,.82), epTF=(.92,3.2,1.24), epTR=(.92,3.65,1.24), epBR=(.92,3.65,1.05), epBF=(.92,3.2,1.02), vfT=(.98,3.2,.58), vfB=(1.0,3.35,.25), emR=(0,3.5,.75), tlI=(.42,3.45,.68), blO=(.17,3.45,.86), rl=(.30,3.45,.75), tul=(.42,3.1,.95), f1=(.62,3.6,.1), f2=(.48,3.6,.1), f3=(.33,3.6,.1), f4=(.17,3.6,.1), hpI=(.17,3.5,.38), tc=(0,3.52,.66))
X0 = np.array([g[k] for k in K])
az = dict(Y2=80, C2=90, C3=180, E3=178, D1=-155, D3=-155, E2=0, E1=38, W1=35, G1=-42, Y1=22); D0 = dict(Y2=5, C2=5, C3=4, E3=2.6, D1=3.5, D3=3.5, E2=2.6, E1=2.6, W1=4, G1=4, Y1=3.2); hh = dict(Y1=2.0, E3=1.9, D1=1.7, D3=1.7, G1=1.6, W1=1.6, E1=1.6)
nF = len(F); nK = len(K); PP = np.array([INF[k]['pp'] for k in F]); f0 = np.array([dict(E3=1700., E1=1700., E2=1700., Y1=2200.).get(k, 2400.) for k in F])
def look(k):
    a = np.radians(az[k]); d = D0[k]; C = np.array([-np.sin(a)*(d+.9), -1.35+np.cos(a)*(d+2.3), hh.get(k, 1.4)]); z = np.array([0, -1.35, .6])-C; z /= np.linalg.norm(z); x = np.cross(z, [0, 0, 1.]); x /= np.linalg.norm(x); return np.r_[Rt.from_matrix(np.array([x, np.cross(z, x), z])).as_rotvec(), C]
c0 = np.concatenate([look(k) for k in F])
def un(p): c = p[:6*nF].reshape(nF, 6); X = p[6*nF:6*nF+3*nK].reshape(-1, 3); q = p[6*nF+3*nK:]; return c, X, np.exp(q[:nF]), PP+q[nF:3*nF].reshape(nF, 2)*100, q[3*nF:4*nF]
def rr(p):
    c, X, f, pp, k1 = un(p); R = Rt.from_rotvec(c[:, :3]).as_matrix(); P = np.stack([X[J, 0]*Sg, -X[J, 1], X[J, 2]], 1); q = np.einsum('nij,nj->ni', R[I], P-c[I, 3:]); h = q[:, :2]/np.maximum(q[:, 2:], .2); r2 = (h**2).sum(1); return pp[I]+f[I, None]*h*(1+k1[I]*r2)[:, None]-U
SOFT = dict(tlO=.3, hlN=.4, cdB=.7, mirO=.4, gT=.4, gU=.4, gB=.4, wsT=.4, wsB=.6, flFi=.5, flFo=.5, flBi=.5, rsc=.4, vfB=.4, scT=.5, scB=.5, cdI=.7, grO=.6); SC = np.array([SOFT.get(K[j], 1.) for j in J])*.4
def res(p):
    c, X, f, pp, k1 = un(p); h, b = X[ix['hubF']], X[ix['hubR']]; q = p[6*nF+3*nK:]; a = [F.index(k) for k in ('E1', 'E2', 'E3')]
    return np.concatenate([(rr(p)*SC[:, None]).ravel(), [h[1]*3000, (b[1]-WB)*3000, (h[2]-.340)*300, (b[2]-.3525)*300, (h[0]-b[0])*200, X[ix['emF'], 0]*3000, X[ix['emR'], 0]*3000, X[ix['star'], 0]*3000, (X[ix['cdT'], 0]-1.022)*1500, (X[ix['rbl'], 0]-1.022)*1500, X[ix['tc'], 0]*3000], q[nF:3*nF]*6, k1*40, (q[a]-q[a].mean())*4, (X-X0).ravel()*.5])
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
