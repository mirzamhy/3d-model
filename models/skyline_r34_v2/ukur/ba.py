r"""Kalibrasi kamera foto asli Nissan Skyline GT-R (BNR34 V-Spec); mobil simetris.
Dimensi resmi: P=4,600 m (overhang depan ~0,995 m, WB=2,665 m, overhang belakang ~0,940 m),
L=1,785 m (half=0,8925 m), T=1,360 m, track D/B=1,480/1,490 m, ban 245/40ZR18 (r_unloaded=0,3266 m, z_hub~0,320 m).
python ba.py "C:\Mirza Personal\kerja-ukur\r34\info.json"
Koordinat: x kanan (+), s ke belakang dari as depan, z atas."""
import numpy as np, json, sys, os
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rt
from titik import A

H = os.path.dirname(os.path.abspath(__file__))
INF = json.load(open(sys.argv[1]))
WB = float(os.environ.get("WB", "2.665"))
F = sorted(A)
nm = lambda n: (n[:-2], -1 if n[-1] == 'L' else 1) if n[-2:] in ('_L', '_R') else (n, 0)
K = sorted({nm(n)[0] for d in A.values() for n in d})
ix = {k: i for i, k in enumerate(K)}
obs = [(i, ix[nm(n)[0]], nm(n)[1], u, n) for i, k in enumerate(F) for n, u in A[k].items()]
I, J, Sg = (np.array([o[j] for o in obs]) for j in range(3))
U = np.array([o[3] for o in obs])

# Tebakan awal 3D (|x|, s, z) dalam meter berdasarkan dimensi resmi BNR34 GT-R
g = dict(
    gtrF=(0.0, -0.955, 0.595),
    grTC=(0.0, -0.945, 0.640),
    icTC=(0.0, -0.975, 0.450),
    emR=(0.0, 3.555, 0.805),
    brkC=(0.0, 3.535, 0.945),
    hlIT=(0.405, -0.910, 0.655),
    hlIB=(0.395, -0.925, 0.580),
    hlOT=(0.740, -0.700, 0.695),
    hlOB=(0.775, -0.710, 0.595),
    grU=(0.330, -0.935, 0.635),
    grB=(0.325, -0.945, 0.565),
    tsI=(0.610, -0.915, 0.485),
    tsO=(0.735, -0.840, 0.425),
    icU=(0.355, -0.960, 0.450),
    icB=(0.345, -0.965, 0.250),
    hubF=(0.820, 0.000, 0.320),
    hubR=(0.825, WB, 0.320),
    wsB=(0.690, 0.630, 0.925),
    wsT=(0.560, 1.240, 1.310),
    mirO=(0.985, 0.880, 0.990),
    dFT=(0.790, 0.640, 0.905),
    dFB=(0.845, 0.620, 0.210),
    hdl=(0.840, 1.720, 0.820),
    dRT=(0.795, 1.930, 0.930),
    dRB=(0.855, 1.880, 0.215),
    qwR=(0.720, 2.520, 0.975),
    rfR=(0.565, 2.380, 1.320),
    rwB=(0.665, 2.980, 1.005),
    wgT=(0.760, 3.560, 1.185),
    wgB=(0.520, 3.450, 0.985),
    tlO=(0.700, 3.505, 0.825),
    tlI=(0.505, 3.540, 0.805),
    trC=(0.745, 3.455, 0.945),
    trB=(0.405, 3.555, 0.715),
    revO=(0.415, 3.595, 0.515),
    difO=(0.705, 3.570, 0.335),
)
X0 = np.array([g[k] for k in K])

# Arah kamera kira-kira: 0=depan, +90=kiri (_L), 180=belakang, negatif=kanan (_R)
az = dict(D1=0, D2=0, FL1=35, FL2=22, FR1=-42, S1=-102, RL1=-146, RR1=-132, RR2=-150, B1=180, B2=180)
D0 = dict(D1=4.5, D2=4.2, FL1=3.6, FL2=3.2, FR1=3.2, S1=4.5, RL1=3.4, RR1=3.2, RR2=3.2, B1=3.8, B2=4.2)
hh = dict(D1=0.75, D2=1.25, FL1=1.25, FL2=1.35, FR1=1.55, S1=1.35, RL1=1.25, RR1=1.35, RR2=1.25, B1=0.95, B2=1.30)

nF = len(F); nK = len(K)
PP = np.array([INF[k]['pp'] for k in F])
f0 = np.array([dict(D1=2800., D2=2800., FL1=3200., FL2=2600., FR1=2400., S1=2600., RL1=2800., RR1=2500., RR2=2600., B1=3000., B2=2800.).get(k, 2600.) for k in F])

def look(k):
    a = np.radians(az[k]); d = D0[k]
    C = np.array([-np.sin(a) * (d + 0.8), -1.33 + np.cos(a) * (d + 2.2), hh.get(k, 1.25)])
    z = np.array([0.0, -1.33, 0.70]) - C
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

SOFT = dict(mirO=0.5, dFB=0.6, dRB=0.6, trC=0.6, difO=0.6, wgB=0.7)
SC = np.array([SOFT.get(K[j], 1.0) for j in J]) * 0.4

CENTER = [k for k in ('gtrF', 'grTC', 'icTC', 'emR', 'brkC') if k in ix]
SAME_D = [F.index(k) for k in ('D1', 'D2') if k in F]

def res(p):
    c, X, f, pp, k1 = un(p)
    h, b = X[ix['hubF']], X[ix['hubR']]
    q = p[6*nF+3*nK:]
    constraints = [
        h[1] * 3000,
        (b[1] - WB) * 3000,
        (h[2] - 0.320) * 500,
        (b[2] - 0.320) * 500,
        (b[0] - h[0] - 0.005) * 300,
        # Official BNR34 overhangs (~0.995 front, ~0.940 rear -> icTC~-0.975, revO~3.595)
        (X[ix['icTC'], 1] - (-0.975)) * 300,
        (X[ix['revO'], 1] - 3.595) * 300,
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
    if len(SAME_D) > 1:
        parts.append((q[SAME_D] - q[SAME_D].mean()) * 4)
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
print('=== RINGKASAN BA (SKYLINE R34 V2) ===')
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
