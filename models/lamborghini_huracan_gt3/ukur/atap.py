"""atap.py : cari ketinggian atap (kisi x, s) yang siluetnya jatuh di tepi atap pada tujuh foto."""
import numpy as np, tiruan, io, contextlib, json; tiruan.pasang()
with contextlib.redirect_stdout(io.StringIO()): from parts import bodi; from parts.bentuk import *
from kurva import proy
from scipy.optimize import least_squares
from scipy.interpolate import RBFInterpolator
T = 1.134/1.9; pk = dict(C1=((1000, 150), 0, [(250, 232), (350, 190), (450, 165), (550, 148), (650, 139), (780, 137), (900, 141), (1000, 148)]), D1=((1000, 330), 352, [(100, 507), (200, 494), (300, 488), (400, 487), (500, 491), (600, 504), (700, 528)]), B1=((1100, 130), 704, [(200, 862), (300, 828), (400, 808), (500, 800), (600, 801), (700, 806), (800, 813), (900, 820), (1350, 855), (1430, 875)]),
 S1=((1000, 540), 1056, [(200, 1160), (300, 1148), (400, 1142), (500, 1143), (600, 1147), (700, 1158), (1000, 1190), (1100, 1215)]), S2=((700, 600), 1407, [(430, 1613), (500, 1604), (600, 1597), (700, 1597), (800, 1602), (900, 1610), (1000, 1622)]), E1=(None, 1759, [(250, 1996), (370, 1992), (920, 1987), (1000, 1985), (1100, 1985), (1200, 1988), (1300, 1995), (1400, 2012)]), A1=(None, 2111, [(150, 2385), (250, 2368), (350, 2352), (450, 2344), (550, 2341), (650, 2340), (750, 2338), (1150, 2345), (1250, 2350)]))
D = {}
for f, (o, y0, L) in pk.items():
    if o is None: q = proy(f, np.array([[0, 1.3, 1.16]]))[0]; o = (int(q[0]-450), int(q[1]-100))
    D[f] = (np.array(L, float)-[0, y0])*T+o
kp = np.array([(x, s) for s in (.84, 1.08, 1.32, 1.56, 1.76) for x in (0, .18, .36, .50)]); E = np.vstack([bagi(c, .05) for c in (wst, kTo[titik(kTo, (.70, .55, .87)):titik(kTo, TT)+1], rcA)]); xs, ss = np.linspace(0, .62, 26), np.linspace(.58, 1.80, 32); GX, GS = np.meshgrid(xs, ss, indexing='ij'); g = np.c_[GX.ravel(), GS.ravel()]
def dasar(zk): A = np.vstack([E[:, :2], E[:, :2]*[-1, 1], kp, kp[kp[:, 0] > 0]*[-1, 1]]); z = np.r_[E[:, 2], E[:, 2], zk, zk[kp[:, 0] > 0]]; _, i = np.unique(A.round(4), axis=0, return_index=True); return A[i], z[i]
A, z0 = dasar(np.zeros(len(kp))); W0 = RBFInterpolator(A, z0, kernel='thin_plate_spline', smoothing=1e-5)(g)
W = np.stack([RBFInterpolator(A, dasar(np.eye(len(kp))[i])[1]-z0, kernel='thin_plate_spline', smoothing=1e-5)(g) for i in range(len(kp))], 1); tep = np.interp(ss, *[bagi(kTo, .02)[np.argsort(bagi(kTo, .02)[:, 1])][:, i] for i in (1, 0)]); ok = GX.ravel() <= np.tile(tep, len(xs))
def sil(p):
    Z = np.where(ok, W0+W@p, .8).reshape(GX.shape); P = np.stack([np.concatenate([-GX[:0:-1], GX]), np.concatenate([GS[:0:-1], GS]), np.concatenate([Z[:0:-1], Z])], -1); R = {}
    for f, U in D.items():
        q = proy(f, P.reshape(-1, 3)).reshape(P.shape[:2]+(2,)); L = q if f[0] == 'S' else q.transpose(1, 0, 2); y = np.full((len(L), len(U)), 1e5)
        for i, l in enumerate(L): l = l if l[-1, 0] > l[0, 0] else l[::-1]; y[i] = np.interp(U[:, 0], l[:, 0], l[:, 1], left=1e5, right=1e5)
        R[f] = y.min(0)-U[:, 1]
    return R
K2 = []
for i in range(5):
    for t in ((0, 1, 2), (1, 2, 3)): r = np.zeros(len(kp)); r[[i*4+k for k in t]] = 1, -2, 1; K2.append(r)
for j in range(4):
    for i in range(3): r = np.zeros(len(kp)); r[[(i+k)*4+j for k in range(3)]] = 1, -2, 1; K2.append(r)
K2 = np.array(K2); p0 = 1.13-.12*kp[:, 0]**2/.25*.5-.25*(kp[:, 1]-1.3)**2
r = least_squares(lambda p: np.r_[np.clip(np.concatenate(list(sil(p).values())), -40, 40)*np.concatenate([np.full(len(v[2]), .25 if f == 'S1' else 1.) for f, v in pk.items()]), K2@p*np.r_[np.full(10, 500.), np.full(12, 500.)]], p0, loss='soft_l1', f_scale=3, max_nfev=25); p = r.x; print(np.c_[kp, p].reshape(5, 4, 3)[..., 2].round(3)); [print(f, v.round(1).tolist()) for f, v in sil(p).items()]
json.dump(np.c_[kp, p].round(4).tolist(), open('../data/atap.json', 'w'))
