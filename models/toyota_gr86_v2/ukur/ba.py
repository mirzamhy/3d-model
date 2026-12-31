r"""Kalibrasi kamera foto asli Toyota GR86 (ZN8); mobil simetris, WB resmi = 2,575 m, ban 215/40R18 (r_unloaded=0,3146 m, z_hub~0,308 m).
python ba.py "C:\Mirza Personal\kerja-ukur\gr86_v2\info.json"
Koordinat: x kanan (+), s ke belakang dari as depan, z atas."""
import numpy as np, json, sys, os
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rt
from titik import A

H = os.path.dirname(os.path.abspath(__file__))
INF = json.load(open(sys.argv[1]))
WB = float(os.environ.get("WB", "2.575"))
F = sorted(A)
nm = lambda n: (n[:-2], -1 if n[-1] == 'L' else 1) if n[-2:] in ('_L', '_R') else (n, 0)
K = sorted({nm(n)[0] for d in A.values() for n in d})
ix = {k: i for i, k in enumerate(K)}
obs = [(i, ix[nm(n)[0]], nm(n)[1], u, n) for i, k in enumerate(F) for n, u in A[k].items()]
I, J, Sg = (np.array([o[j] for o in obs]) for j in range(3))
U = np.array([o[3] for o in obs])

# Tebakan awal 3D (|x|, s, z) dalam meter berdasarkan dimensi resmi GR86 ZN8:
# P=4.265 m (overhang depan ~0.855, WB=2.575, overhang belakang ~0.835), L=1.775 m (half=0.8875), T_atap=1.280 m (antena 1.310)
g = dict(
    emF=(0.0, -0.840, 0.560),
    grTC=(0.0, -0.850, 0.480),
    grBC=(0.0, -0.855, 0.210),
    antT=(0.0, 2.130, 1.310),
    brkC=(0.0, 3.220, 0.905),
    camR=(0.0, 3.280, 0.870),
    emR=(0.0, 3.355, 0.770),
    fogC=(0.0, 3.395, 0.300),
    hlI=(0.480, -0.730, 0.575),
    hlO=(0.760, -0.350, 0.730),
    grU=(0.470, -0.760, 0.470),
    grL=(0.540, -0.740, 0.220),
    duT=(0.785, -0.580, 0.460),
    duB=(0.810, -0.530, 0.195),
    duI=(0.570, -0.710, 0.435),
    hubF=(0.825, 0.000, 0.308),
    hubR=(0.840, WB, 0.308),
    wsB=(0.680, 0.650, 0.870),
    wsT=(0.540, 1.150, 1.210),
    mirO=(0.980, 0.920, 0.960),
    fvT=(0.870, 0.450, 0.620),
    fvB=(0.855, 0.560, 0.310),
    dFT=(0.790, 0.720, 0.870),
    dFB=(0.835, 0.650, 0.250),
    hdl=(0.835, 1.650, 0.770),
    dRT=(0.790, 1.880, 0.900),
    dRB=(0.855, 1.820, 0.250),
    qwR=(0.730, 2.250, 0.970),
    rfR=(0.570, 2.150, 1.210),
    rwB=(0.620, 2.860, 0.955),
    tlO=(0.820, 3.010, 0.820),
    tlI=(0.490, 3.320, 0.800),
    tlB=(0.450, 3.340, 0.685),
    exh=(0.515, 3.380, 0.255),
)
X0 = np.array([g[k] for k in K])

# Arah kamera kira-kira: 0=depan, +90=kiri (_L), 180=belakang, negatif=kanan (_R)
az = dict(D1=0, D2=-12, FL1=36, FL2=55, FR1=-46, S1=105, RL2=142, RL1=-142, RR1=-136, B1=180)
D0 = dict(D1=4.2, D2=3.0, FL1=3.2, FL2=5.5, FR1=3.5, S1=4.2, RL2=3.5, RL1=3.2, RR1=3.4, B1=3.6)
hh = dict(D1=0.85, D2=1.55, FL1=1.25, FL2=1.35, FR1=1.30, S1=1.25, RL2=1.30, RL1=1.25, RR1=1.35, B1=1.10)

nF = len(F); nK = len(K)
PP = np.array([INF[k]['pp'] for k in F])
f0 = np.array([dict(D1=2600., D2=2100., FL1=2500., FL2=3600., FR1=2500., S1=2000., RL2=2800., RL1=2500., RR1=2000., B1=2000.).get(k, 2400.) for k in F])

def look(k):
    a = np.radians(az[k]); d = D0[k]
    C = np.array([-np.sin(a) * (d + 0.8), -1.28 + np.cos(a) * (d + 2.0), hh.get(k, 1.25)])
    z = np.array([0.0, -1.28, 0.65]) - C
    z /= np.linalg.norm(z)
    x = np.cross(z, [0.0, 0.0, 1.0])
    x /= np.linalg.norm(x)
    return np.r_[Rt.from_matrix(np.array([x, np.cross(z, x), z])).as_rotvec(), C]

c0 = np.concatenate([look(k) for k in F])

def un(p):
    c = p[:6*nF].reshape(nF, 6)
    X = p[6*nF:6*nF+3*nK].reshape(-1, 3)
    q = p[6*nF+3*nK:]
    return c, X, np.exp(q[:nF]), PP + q[nF:3*nF].reshape(nF, 2) * 100, q[3*nF:4*nF]

def rr(p):
    c, X, f, pp, k1 = un(p)
    R = Rt.from_rotvec(c[:, :3]).as_matrix()
    P = np.stack([X[J, 0] * Sg, -X[J, 1], X[J, 2]], 1)
    q = np.einsum('nij,nj->ni', R[I], P - c[I, 3:])
    h = q[:, :2] / np.maximum(q[:, 2:], 0.2)
    r2 = (h**2).sum(1)
    return pp[I] + f[I, None] * h * (1 + k1[I] * r2)[:, None] - U

SOFT = dict(mirO=0.5, fvT=0.7, fvB=0.7, dFB=0.7, dRB=0.7, duB=0.7)
SC = np.array([SOFT.get(K[j], 1.0) for j in J]) * 0.4

CENTER = [k for k in ('emF', 'grTC', 'grBC', 'antT', 'brkC', 'camR', 'emR', 'fogC') if k in ix]
SAME_A = []
SAME_B = []

def res(p):
    c, X, f, pp, k1 = un(p)
    h, b = X[ix['hubF']], X[ix['hubR']]
    q = p[6*nF+3*nK:]
    constraints = [
        h[1] * 3000,
        (b[1] - WB) * 3000,
        (h[2] - 0.308) * 500,
        (b[2] - 0.308) * 500,
        (b[0] - h[0] - 0.015) * 400,
        (X[ix['antT'], 2] - 1.305) * 400,
        (X[ix['fvT'], 0] - 0.870) * 400,
        (X[ix['grTC'], 1] - (-0.860)) * 400,
    ]
    for ck in CENTER:
        constraints.append(X[ix[ck], 0] * 3000)
    parts = [
        (rr(p) * SC[:, None]).ravel(),
        np.array(constraints),
        q[nF:3*nF] * 6,
        k1 * 40,
        (X - X0).ravel() * 0.5,
    ]
    if len(SAME_A) > 1:
        parts.append((q[SAME_A] - q[SAME_A].mean()) * 4)
    if len(SAME_B) > 1:
        parts.append((q[SAME_B] - q[SAME_B].mean()) * 4)
    return np.concatenate(parts)

p = np.concatenate([c0, X0.ravel(), np.log(f0), np.zeros(3*nF)])
m = np.r_[np.ones(6*nF, bool), np.zeros(3*nK, bool), np.ones(nF, bool), np.zeros(3*nF, bool)]
def part(q):
    r = p.copy(); r[m] = q; return res(r)

p[m] = least_squares(part, p[m], loss='soft_l1', f_scale=20, x_scale='jac', max_nfev=200).x
for fs in (15, 5, 2):
    p = least_squares(res, p, loss='soft_l1', f_scale=fs, x_scale='jac', max_nfev=100).x

c, X, f, pp, k1 = un(p)
e = rr(p)
r = np.linalg.norm(e, axis=1)
print('=== RINGKASAN BA ===')
print(f'Jumlah foto: {nF}, titik unik: {nK}, observasi: {len(obs)}')
print(f'median {np.median(r):.2f} px | rata {r.mean():.2f} px | p90 {np.percentile(r,90):.2f} px')
print('--- PER FOTO ---')
for i, k in enumerate(F):
    print(f'{k:4s} cam {(c[i, 3:]*[1, -1, 1]).round(2)} f {f[i]:6.0f} pp {(pp[i]-PP[i]).round(0)} k1 {k1[i]:+.3f} | med {np.median(r[I == i]):5.2f} px (n={(I==i).sum()})')
print('--- TITIK 3D ---')
for k in K:
    print(f'{k:5s} {np.round(X[ix[k]], 3).tolist()} err={r[J == ix[k]].mean():.1f}/{int((J == ix[k]).sum())}')
print('--- 15 OBSERVASI TERBURUK ---')
for o in np.argsort(-r)[:15]:
    print(f'  {F[I[o]]:4s} {obs[o][4]:7s} err={r[o]:6.1f} px  dxy={e[o].round(1).tolist()}')

out_path = os.path.join(H, '..', 'data', 'kamera.json')
json.dump(dict(
    kamera={k: dict(f=float(f[i]), pp=pp[i].tolist(), k1=float(k1[i]), pos=c[i, 3:].tolist(), R=Rt.from_rotvec(c[i, :3]).as_matrix().tolist(), ukuran=INF[k]['ukuran']) for i, k in enumerate(F)},
    X={k: X[ix[k]].tolist() for k in K}
), open(out_path, 'w'), indent=1)
print('Saved:', out_path)
