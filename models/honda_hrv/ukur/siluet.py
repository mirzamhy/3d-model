"""Bidang cekung bumper depan dikunci ke siluet sisi jauh F1 dan F3: titik singgung tiap sinar dihitung berulang sampai menetap, ditulis ke lipatan.json (SIL)."""
import sys, json, pathlib; A = A_ = pathlib.Path(__file__).parents[1]; sys.path.insert(0, str(A)); B = A/'ukur'/'lipatan.json'; d = json.load(open(B)); d.pop('SIL', None); json.dump(d, open(B, 'w'))
from parts.bentuk import *
from parts.bentuk import _bd, _bh
R = [('F1', (1, 1, 1), '92,820 91,860 91,900 92,940 92,980 90,1000 86,1020 81,1038'), ('F3', (-1, 1, 1), '2460,682 2463,700 2465,730 2467,760 2467,800 2468,820 2470,840 2475,857')]
M = MBD; Q = None; V = lambda M, P: (P@M.R.T)[:, 2]-M.dasar((P@M.R.T)[:, :2])
for it in range(5):
    O, e = [], []
    for f, c, uv in R:
        o, dr = sinar(f, r(uv)); o = o*c; dr = dr*c; J = np.linalg.norm(o-np.array([.75, -.65, .65])); t = np.linspace(J-.5, J+.5, 400)[:, None]
        for v in dr/np.linalg.norm(dr, axis=1)[:, None]: P = o+t*v; g = V(M, P); i = g.argmin(); O.append(P[i]); e.append(g[i]*1000)
    print(it, np.round(e, 1)); O = np.array(O); Q = O if Q is None else .4*Q+.6*O
    if np.abs(e).max() < 1.05: break
    M = Licin((.6, -.78, .06), np.vstack([_bd, Q]), halus=np.r_[_bh, np.full(len(Q), 5e-4)], lam=.3, tahan=.05)
print(Q.round(3)); BRK = A_/'ukur'/'lipatan.json'; D_ = json.load(open(BRK)); D_['SIL'] = Q.round(5).tolist(); json.dump(D_, open(BRK, 'w'))
