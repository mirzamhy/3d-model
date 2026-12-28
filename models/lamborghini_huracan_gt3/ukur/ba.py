"""Kalibrasi kamera foto asli; mobil simetris, jarak sumbu dari WB. python ba.py info.json [WB]   Koordinat: x kanan (+), s ke belakang dari as depan, z atas."""
import numpy as np, json, sys, os
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rt
from titik import A
H = os.path.dirname(os.path.abspath(__file__)); INF = json.load(open(sys.argv[1])); WB = float(sys.argv[2]) if len(sys.argv) > 2 else 2.648; F = sorted(A)
nm = lambda n: (n[:-2], -1 if n[-1] == 'L' else 1) if n[-2:] in ('_L', '_R') else (n, 0)
K = sorted({nm(n)[0] for d in A.values() for n in d}); ix = {k: i for i, k in enumerate(K)}
obs = [(i, ix[nm(n)[0]], nm(n)[1], u, n) for i, k in enumerate(F) for n, u in A[k].items()]
I, J, Sg = (np.array([o[j] for o in obs]) for j in range(3)); U = np.array([o[3] for o in obs])
g = dict(em=(0,-.85,.6), hubF=(1.,0,.34), hubR=(1.,WB,.35), hlA=(.45,-.72,.62), hlB=(.5,-.75,.57), hlT=(.85,-.25,.75), hdC=(.43,-.72,.64), fs=(.4,-.78,.6), lt=(.4,-.6,.66), svO=(.5,-.45,.72), svI=(.38,-.45,.73), nC=(.38,-.95,.42), gO=(.65,-.9,.33), gI=(.42,-1,.27), cnF=(.7,-.85,.28), cnT=(.95,-.55,.4), lvI=(.62,.1,.85), lvO=(.75,.05,.83), lvR=(.68,.45,.9), wsB=(.66,.5,.93), wsT=(.52,1.3,1.13), mirO=(1.1,.7,.95), hvI=(.15,-.2,.78), hvO=(.35,-.25,.77), hvRI=(.15,.15,.85), hvRO=(.42,.1,.84), qwF=(.75,.5,.88), qwB=(.85,.9,.85), dwR=(.85,1.9,.95), rwR=(.8,2.25,1.), dhd=(.95,1.75,.8), scp=(0,1.8,1.2), epTF=(.92,3.3,1.15), epTR=(.92,3.6,1.15), epBF=(.92,3.35,1.), epBR=(.92,3.6,1.), emR=(0,3.5,.78), rh=(.6,3.5,.62), rl=(0,3.6,.4), ex=(.25,3.45,.52), rfT=(.38,3.5,.68), rfB=(.75,3.6,.3), tlO=(.8,3.4,.72), fO=(.5,3.7,.12), fI=(.3,3.7,.1), lrE=(.28,3.2,.88), luE=(.5,2.1,1.1))
X0 = np.array([g[k] for k in K])
az = dict(A1=22, B1=18, C1=35, E1=-8, D1=-50, S1=-88, S2=78, Y1=48, A2=-152, C2=-145, R1=-168); D0 = dict(A1=2.6, B1=2.2, C1=3, E1=3.2, D1=4, S1=13, S2=14, Y1=12, A2=2.8, C2=3.2, R1=12); hh = dict(A1=1.7, B1=1.8, C1=1.7, E1=1.5, D1=1.5, Y1=3, S2=2, R1=3, A2=1.7, S1=1.5)
fr = dict(S1=7000, S2=6500, Y1=6500, R1=13000, D1=2800); TELE = set('S1 S2 Y1 R1'.split())
PPW = np.array([6. if k in ('E1', 'S1', 'S2', 'Y1', 'R1') else 40. for k in F]); nF = len(F); nK = len(K); PP = np.array([INF[k]['pp'] for k in F]); f0 = np.array([float(fr.get(k, 1950)) for k in F])
def look(k):
    a = np.radians(az[k]); d = D0[k]; C = np.array([-np.sin(a)*(d+.9), -1.32+np.cos(a)*(d+2.2), hh.get(k, 1.5)]); z = np.array([0, -1.32, .6])-C; z /= np.linalg.norm(z); x = np.cross(z, [0, 0, 1.]); x /= np.linalg.norm(x); return np.r_[Rt.from_matrix(np.array([x, np.cross(z, x), z])).as_rotvec(), C]
c0 = np.concatenate([look(k) for k in F])
def un(p): c = p[:6*nF].reshape(nF, 6); X = p[6*nF:6*nF+3*nK].reshape(-1, 3); q = p[6*nF+3*nK:]; return c, X, np.exp(q[:nF]), PP+q[nF:3*nF].reshape(nF, 2)*100, q[3*nF:4*nF]
def rr(p):
    c, X, f, pp, k1 = un(p); R = Rt.from_rotvec(c[:, :3]).as_matrix(); P = np.stack([X[J, 0]*Sg, -X[J, 1], X[J, 2]], 1); q = np.einsum('nij,nj->ni', R[I], P-c[I, 3:]); h = q[:, :2]/np.maximum(q[:, 2:], .2); r2 = (h**2).sum(1); return pp[I]+f[I, None]*h*(1+k1[I]*r2)[:, None]-U
SOFT = dict(mirO=.4, scp=.35, qwF=.5, lvO=.7, svI=.5, svO=.7, hvRO=.4, hvRI=.6, cnF=.6, rwR=.5, luE=.7, epBR=.5, epBF=.6, nC=.7, gO=.6, tlO=.6, wsT=.4, hubF=.6, hubR=.6); SC = np.array([SOFT.get(K[j], 1.) for j in J])*.4
def res(p):
    c, X, f, pp, k1 = un(p); h, b = X[ix['hubF']], X[ix['hubR']]; q = p[6*nF+3*nK:]; a = [F.index(k) for k in ('A1', 'A2', 'C1', 'C2', 'E1')]; T = [F.index(k) for k in TELE]
    return np.concatenate([(rr(p)*SC[:, None]).ravel(), [h[1]*3000, (b[1]-WB)*3000, (h[2]-.336)*500, (b[2]-.348)*500, (h[0]-b[0])*100] + [X[ix[k], 0]*3000 for k in ('em', 'emR', 'scp', 'rl')], q[nF:3*nF]*np.repeat(PPW, 2), k1*200, (q[a]-q[a].mean())*4, (q[:nF]-np.log(f0))[T]*25, (X-X0).ravel()*.5])
p = np.concatenate([c0, X0.ravel(), np.log(f0), np.zeros(3*nF)]); nP = len(p); nD = 2*len(obs); IDX = np.arange(nP)
G = [IDX[j:6*nF:6] for j in range(6)]+[IDX[6*nF+j:6*nF+3*nK:3] for j in range(3)]+[IDX[6*nF+3*nK:6*nF+3*nK+nF], IDX[6*nF+3*nK+nF:6*nF+3*nK+3*nF:2], IDX[6*nF+3*nK+nF+1:6*nF+3*nK+3*nF:2], IDX[-nF:]]
JR = None
def jac(p):
    """Turunan data dihitung 13 kelompok sekaligus (tiap baris hanya kena satu foto dan satu titik); bagian aturan linear, sekali saja."""
    global JR; r0 = res(p); Jc = np.zeros((len(r0), nP)); r2 = np.arange(nD)
    for n, g_ in enumerate(G):
        q = p.copy(); q[g_] += 1e-6; d = (res(q)[:nD]-r0[:nD])/1e-6; w = np.repeat(J if 6 <= n < 9 else I, 2); Jc[r2, g_[w]] = d
    if JR is None: JR = np.array([(res(p+1e-3*(IDX == j))[nD:]-r0[nD:])/1e-3 for j in range(nP)]).T
    Jc[nD:] = JR; return Jc
m = np.r_[np.ones(6*nF, bool), np.zeros(3*nK, bool), np.ones(nF, bool), np.zeros(3*nF, bool)]
def full(q): r = p.copy(); r[m] = q; return r
p[m] = least_squares(lambda q: res(full(q)), p[m], jac=lambda q: jac(full(q))[:, m], loss='soft_l1', f_scale=20, x_scale='jac', max_nfev=150).x
for fs in (15, 5, 2): p = least_squares(res, p, jac=jac, loss='soft_l1', f_scale=fs, x_scale='jac', max_nfev=150).x
c, X, f, pp, k1 = un(p); e = rr(p); r = np.linalg.norm(e, axis=1); print('WB %.3f median %.2f rata %.2f' % (WB, np.median(r), r.mean()))
for i, k in enumerate(F): print(k, 'cam', (c[i, 3:]*[1, -1, 1]).round(2), 'f %.0f pp %s k1 %.3f' % (f[i], (pp[i]-PP[i]).round(0), k1[i]), 'sisa med %.1f' % np.median(r[I == i]))
for k in K: print(k, np.round(X[ix[k]], 3).tolist(), '%.1f/%d' % (r[J == ix[k]].mean(), (J == ix[k]).sum()), end=' | ')
print()
for o in np.argsort(-r*SC)[:40]: print(F[I[o]], obs[o][4], e[o].round(0).tolist(), end='; ')
json.dump(dict(kamera={k: dict(f=f[i], pp=pp[i].tolist(), k1=k1[i], pos=c[i, 3:].tolist(), R=Rt.from_rotvec(c[i, :3]).as_matrix().tolist(), ukuran=INF[k]['ukuran']) for i, k in enumerate(F)}, X={k: X[ix[k]].tolist() for k in K}), open(H+'/../data/kamera.json', 'w'))
