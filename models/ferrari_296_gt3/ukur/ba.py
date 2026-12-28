"""Kalibrasi kamera foto asli; mobil simetris, jarak sumbu 2,660 m. python ba.py info.json   Koordinat: x kanan (+), s ke belakang dari as depan, z atas."""
import numpy as np, json, sys, os
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rt
from titik import A
H = os.path.dirname(os.path.abspath(__file__)); INF = json.load(open(sys.argv[1])); WB = 2.660; F = sorted(A)
nm = lambda n: (n[:-2], -1 if n[-1] == 'L' else 1) if n[-2:] in ('_L', '_R') else (n, 0)
K = sorted({nm(n)[0] for d in A.values() for n in d}); ix = {k: i for i, k in enumerate(K)}
obs = [(i, ix[nm(n)[0]], nm(n)[1], u, n) for i, k in enumerate(F) for n, u in A[k].items()]
I, J, Sg = (np.array([o[j] for o in obs]) for j in range(3)); U = np.array([o[3] for o in obs])
g = dict(emF=(0,-.95,.62), emR=(0,3.5,.85), hubF=(.98,0,.34), hubR=(.95,WB,.35), hpl=(.45,-.65,.7), hlI=(.5,-.75,.65), hlO=(.88,-.3,.75), hlB=(.68,-.75,.55), hvO=(.4,-.35,.75), mirO=(1.05,.7,1.05), wsB=(.72,.45,.9), wsT=(.55,1.2,1.15), npO=(.33,-1.,.5), npI=(.12,-1.02,.5), fogTI=(.55,-.9,.45), fogBI=(.55,-.9,.28), fogTO=(.78,-.8,.45), latF=(.85,-.15,.8), siTI=(.7,1.75,.95), siTO=(.88,1.9,.92), siBO=(.9,1.8,.7), hdl=(.88,1.45,.7), cU1=(.98,-.4,.5), cU2=(.88,-.75,.42), fuel=(.68,1.8,1.05), dloF=(.78,.6,.9), exh=(.25,3.5,.65), tlO=(.85,3.2,.82), tlI=(.45,3.45,.84), epRT=(.95,3.75,1.2), epFT=(.95,3.4,1.2), epFB=(.95,3.4,1.05), pR=(.36,3.4,.92), pF=(.36,3.2,.93), latR=(.8,2.6,.95), hol=(.65,1.95,1.05), df=(.5,3.6,.32), dfb=(.5,3.6,.1), ecl=(.35,3.,.95))
X0 = np.array([g[k] for k in K])
az = dict(A0=-42, B0=45, B1=-125, A2=-145, O1=28, O2=-145, V0=-22, R0=180, F0=-25, V1=-168, S2=-82, S0=-90, T0=180); D0 = dict(A0=3, B0=4.5, B1=4.5, A2=3, O1=3, O2=2.6, V0=3, R0=2.4, F0=4.5, V1=4.5, S2=20, S0=20, T0=9); hh = dict(T0=9, S2=6, O1=1.9, O2=1.9, R0=1.7)
nF = len(F); nK = len(K); PP = np.array([INF[k]['pp'] for k in F]); f0 = np.array([dict(S0=9000., S2=9000., T0=5000., B0=3200., B1=3200., F0=3200., V1=3200.).get(k, 2300.) for k in F])
def look(k):
    a = np.radians(az[k]); d = D0[k]; C = np.array([-np.sin(a)*(d+.9), -1.35+np.cos(a)*(d+2.3), hh.get(k, 1.4)]); z = np.array([0, -1.35, .7])-C; z /= np.linalg.norm(z); x = np.cross(z, [0, 0, 1.]); x /= np.linalg.norm(x); return np.r_[Rt.from_matrix(np.array([x, np.cross(z, x), z])).as_rotvec(), C]
c0 = np.concatenate([look(k) for k in F])
def un(p): c = p[:6*nF].reshape(nF, 6); X = p[6*nF:6*nF+3*nK].reshape(-1, 3); q = p[6*nF+3*nK:]; return c, X, np.exp(q[:nF]), PP+q[nF:3*nF].reshape(nF, 2)*100, q[3*nF:4*nF]
def rr(p):
    c, X, f, pp, k1 = un(p); R = Rt.from_rotvec(c[:, :3]).as_matrix(); P = np.stack([X[J, 0]*Sg, -X[J, 1], X[J, 2]], 1); q = np.einsum('nij,nj->ni', R[I], P-c[I, 3:]); h = q[:, :2]/np.maximum(q[:, 2:], .2); r2 = (h**2).sum(1); return pp[I]+f[I, None]*h*(1+k1[I]*r2)[:, None]-U
SOFT = dict(mirO=.3, wsB=.4, wsT=.4, siTI=.4, siTO=.4, siBO=.4, epRT=.5, epFT=.5, epFB=.5, cU2=.5, hvO=.5, dloF=.5, fogTO=.6, npO=.7, npI=.7); SC = np.array([SOFT.get(K[j], 1.) for j in J])*.4
def res(p):
    c, X, f, pp, k1 = un(p); h, b = X[ix['hubF']], X[ix['hubR']]; q = p[6*nF+3*nK:]; a = [[F.index(k) for k in g_] for g_ in (('A0','A2'),('O1','O2'),('V0','V1'),('B0','B1'))]
    return np.concatenate([(rr(p)*SC[:, None]).ravel(), [h[1]*3000, (b[1]-WB)*3000, (h[2]-.335)*500, (b[2]-.350)*500, X[ix['emF'], 0]*3000, X[ix['emR'], 0]*3000], q[nF:3*nF]*6, k1*40, (q[:nF]-np.log(f0))*4,  (X-X0).ravel()*.5])
p = np.concatenate([c0, X0.ravel(), np.log(f0), np.zeros(3*nF)]); nP = len(p)
from scipy.sparse import lil_matrix
def pola():
    n = len(res(p)); S = lil_matrix((n, nP), dtype=int); m = len(obs); o6, oq = 6*nF, 6*nF+3*nK
    for r in range(m):
        for d in (0, 1):
            k = 2*r+d; S[k, 6*I[r]:6*I[r]+6] = 1; S[k, o6+3*J[r]:o6+3*J[r]+3] = 1; S[k, [oq+I[r], oq+nF+2*I[r], oq+nF+2*I[r]+1, oq+3*nF+I[r]]] = 1
    b = 2*m
    for a, n_ in (((ix['hubF'], 1), 1), ((ix['hubR'], 1), 1), ((ix['hubF'], 2), 1), ((ix['hubR'], 2), 1), ((ix['emF'], 0), 1), ((ix['emR'], 0), 1)): S[b, o6+3*a[0]+a[1]] = 1; b += 1
    for v in list(range(oq+nF, oq+3*nF))+list(range(oq+3*nF, oq+4*nF))+list(range(oq, oq+nF))+list(range(o6, oq)): S[b, v] = 1; b += 1
    assert b == n, (b, n); return S.tocsr()
SP = pola(); m = np.r_[np.ones(6*nF, bool), np.zeros(3*nK, bool), np.ones(nF, bool), np.zeros(3*nF, bool)]
def part(q): r = p.copy(); r[m] = q; return res(r)
p[m] = least_squares(part, p[m], loss='soft_l1', f_scale=20, x_scale='jac', max_nfev=120, jac_sparsity=SP[:, m]).x
for fs in (15, 5, 2): p = least_squares(res, p, loss='soft_l1', f_scale=fs, x_scale='jac', max_nfev=150, jac_sparsity=SP).x
c, X, f, pp, k1 = un(p); e = rr(p); r = np.linalg.norm(e, axis=1); print('median %.2f rata %.2f' % (np.median(r), r.mean()))
for i, k in enumerate(F): print(k, 'cam', (c[i, 3:]*[1, -1, 1]).round(2), 'f %.0f pp %s k1 %.3f' % (f[i], (pp[i]-PP[i]).round(0), k1[i]), 'sisa med %.1f' % np.median(r[I == i]))
for k in K: print(k, np.round(X[ix[k]], 3).tolist(), '%.1f/%d' % (r[J == ix[k]].mean(), (J == ix[k]).sum()), end=' | ')
print()
for o in np.argsort(-r*SC)[:34]: print(F[I[o]], obs[o][4], e[o].round(0).tolist(), end='; ')
json.dump(dict(kamera={k: dict(f=f[i], pp=pp[i].tolist(), k1=k1[i], pos=c[i, 3:].tolist(), R=Rt.from_rotvec(c[i, :3]).as_matrix().tolist(), ukuran=INF[k]['ukuran']) for i, k in enumerate(F)}, X={k: X[ix[k]].tolist() for k in K}), open(H+'/../data/kamera.json', 'w'))
