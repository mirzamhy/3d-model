r"""Kalibrasi kamera foto asli 1990 BMW M3 Sport Evolution (E30, Brilliant Red 308); mobil simetris.
Dimensi resmi (BMW Group Classic / Auto-Data / technical sheet):
  P = 4,345 m (overhang depan ~0,80 m, WB = 2,565 m, overhang belakang ~0,98 m)
  L = 1,680 m (half = 0,840 m) | T = 1,360-1,370 m (Sport Evo suspensi lebih rendah ~10 mm)
  Track D/B = 1,424 / 1,445 m | Ban = 225/45 R16 93W (terbaca langsung di foto close-up Toyo Proxes TR1:
  D_unloaded = 0,6089 m -> r_unloaded = 0,3045 m -> z_hub terbebani ~0,297 m).
Catatan: roda depan pada foto walkaround sedikit belok ke kiri (~8 deg), sehingga hubFL dan hubFR
dipecah menjadi titik sendiri dengan titik tengah s = 0 dan z = 0,297 m; roda belakang (hubR) simetris murni.
python ba.py "C:\Mirza Personal\kerja-ukur\m3_sport_evo\info.json"
Koordinat: x kanan (+), s ke belakang dari as roda depan, z atas."""
import numpy as np, json, sys, os
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rt
from titik import A

H = os.path.dirname(os.path.abspath(__file__))
INF = json.load(open(sys.argv[1]))
WB = float(os.environ.get("WB", "2.565"))
F = sorted(A)

def nm(n):
    if n == 'hubFL': return ('hubFL', -1)
    if n == 'hubFR': return ('hubFR', 1)
    if n[-2:] in ('_L', '_R'): return (n[:-2], -1 if n[-1] == 'L' else 1)
    return (n, 0)

K = sorted({nm(n)[0] for d in A.values() for n in d})
ix = {k: i for i, k in enumerate(K)}
obs = [(i, ix[nm(n)[0]], nm(n)[1], u, n) for i, k in enumerate(F) for n, u in A[k].items()]
I, J, Sg = (np.array([o[j] for o in obs]) for j in range(3))
U = np.array([o[3] for o in obs])

# Tebakan awal 3D (|x|, s, z) dalam meter
g = dict(
    emF=(0.0, -0.680, 0.760),
    kgC=(0.0, -0.750, 0.700),
    spC=(0.0, -0.845, 0.145),
    emR=(0.0, 3.470, 0.865),
    lpTC=(0.0, 3.465, 0.760),
    kgOT=(0.145, -0.750, 0.700),
    kgOB=(0.130, -0.745, 0.540),
    hlIC=(0.420, -0.690, 0.620),
    hlOC=(0.605, -0.645, 0.618),
    grOT=(0.680, -0.630, 0.695),
    grOB=(0.710, -0.610, 0.530),
    tsI=(0.515, -0.730, 0.440),
    tsO=(0.655, -0.710, 0.438),
    bdI=(0.545, -0.630, 0.280),
    bdO=(0.650, -0.615, 0.280),
    spO=(0.760, -0.645, 0.160),
    hdF=(0.685, -0.625, 0.715),
    hdR=(0.710, 0.555, 0.875),
    hubFL=(0.770, 0.005, 0.297),
    hubFR=(0.760, -0.005, 0.297),
    hubR=(0.780, WB, 0.297),
    faT=(0.825, 0.000, 0.615),
    raT=(0.835, WB, 0.615),
    dFT=(0.755, 0.630, 0.865),
    dFB=(0.750, 0.570, 0.270),
    hdl=(0.775, 1.650, 0.790),
    dRT=(0.770, 1.770, 0.885),
    dRB=(0.775, 1.765, 0.305),
    mirO=(0.925, 0.885, 1.005),
    wsB=(0.680, 0.590, 0.920),
    wsT=(0.525, 1.080, 1.312),
    bpT=(0.600, 1.800, 1.315),
    qwR=(0.740, 2.570, 0.925),
    rfR=(0.590, 2.270, 1.318),
    rwT=(0.495, 2.460, 1.300),
    rwB=(0.695, 2.965, 0.960),
    wgF=(0.735, 3.165, 0.960),
    wgT=(0.600, 3.520, 1.100),
    tlOT=(0.755, 3.410, 0.778),
    tlOB=(0.765, 3.400, 0.625),
    tlIT=(0.315, 3.455, 0.778),
    tlIB=(0.315, 3.455, 0.628),
    bmRO=(0.760, 3.495, 0.500),
    bmLB=(0.745, 3.460, 0.285),
)
X0 = np.array([g[k] for k in K])

az = dict(D1=0, D2=0, FL1=42, FL2=46, SL1=94, FR1=-36, FR2=-44, SR1=-86, RL1=145, RL2=116, RR1=-128, RR2=-156, B1=180)
D0 = dict(D1=4.4, D2=5.4, FL1=7.5, FL2=5.5, SL1=6.8, FR1=6.5, FR2=7.5, SR1=6.8, RL1=7.5, RL2=7.0, RR1=7.0, RR2=9.0, B1=8.5)
hh = dict(D1=1.10, D2=1.20, FL1=1.20, FL2=2.35, SL1=0.95, FR1=1.65, FR2=1.85, SR1=1.15, RL1=1.35, RL2=1.35, RR1=1.50, RR2=1.45, B1=1.35)

nF = len(F); nK = len(K)
PP = np.array([INF[k]['pp'] for k in F])
f0 = np.array([dict(D1=4000., D2=5700., FL1=5800., FL2=3300., SL1=3300., FR1=4700., FR2=4700., SR1=3400., RL1=4000., RL2=3800., RR1=3700., RR2=6200., B1=5600.).get(k, 4000.) for k in F])

def look(k):
    a = np.radians(az[k]); d = D0[k]
    C = np.array([-np.sin(a) * (d + 0.8), -1.28 + np.cos(a) * (d + 2.1), hh.get(k, 1.30)])
    z = np.array([0.0, -1.28, 0.68]) - C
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

SOFT = dict(mirO=0.5, faT=0.6, raT=0.6, bmRO=0.6, bmLB=0.6, spO=0.6, wgF=0.7, hdR=0.7)
SC = np.array([SOFT.get(K[j], 1.0) for j in J]) * 0.4

CENTER = [k for k in ('emF', 'kgC', 'spC', 'emR', 'lpTC') if k in ix]
SIDE_IDX = [F.index(k) for k in ('SL1', 'SR1') if k in F]

def res(p):
    c, X, f, pp, k1 = un(p)
    hL, hR, b = X[ix['hubFL']], X[ix['hubFR']], X[ix['hubR']]
    q = p[6*nF+3*nK:]
    h_mid_s = 0.5 * (hL[1] + hR[1])
    h_mid_x = 0.5 * (hL[0] + hR[0])
    constraints = [
        h_mid_s * 3000,                  # rata-rata as roda depan s = 0
        (hL[1] - hR[1]) * 40,            # beda s kiri-kanan kecil (efek belok ~8 deg)
        (hL[0] - hR[0]) * 40,            # beda x kiri-kanan kecil (efek belok ~8 deg)
        (b[1] - WB) * 3000,              # as roda belakang s = WB = 2.565 m
        (hL[2] - 0.297) * 500,           # tinggi pusat hub roda depan (225/45 R16 loaded)
        (hR[2] - 0.297) * 500,
        (b[2] - 0.297) * 500,            # tinggi pusat hub roda belakang
        (b[0] - h_mid_x - 0.0105) * 300, # track belakang lebih lebar 21 mm (half +10.5 mm)
        (X[ix['raT'], 0] - 0.838) * 300, # lebar bodi resmi 1.680 m (arch lip belakang ~0.838 m)
    ]
    for ck in CENTER:
        constraints.append(X[ix[ck], 0] * 3000)
    parts = [
        (rr(p) * SC[:, None]).ravel(),
        np.array(constraints),
        q[nF:3*nF] * 8,
        k1 * 60,
        (X - X0).ravel() * 0.3,
    ]
    # Jaga panjang fokus foto samping murni (SL1, SR1) agar sejajar dengan seri walkaround (DSC00284/DSC00305)
    # sehingga tidak kolaps ke lensa super-lebar akibat titik samping yang hampir sebidang
    if len(SIDE_IDX) == 2:
        parts.append(np.array([(q[SIDE_IDX[0]] - q[SIDE_IDX[1]]) * 20.0, (q[SIDE_IDX[1]] - np.log(3500.)) * 12.0]))
    return np.concatenate(parts)

p = np.concatenate([c0, X0.ravel(), np.log(f0), np.zeros(3*nF)])
m = np.r_[np.ones(6*nF, bool), np.zeros(3*nK, bool), np.ones(nF, bool), np.zeros(3*nF, bool)]
def part(q):
    r = p.copy(); r[m] = q; return res(r)

p[m] = least_squares(part, p[m], loss='soft_l1', f_scale=20, x_scale='jac', max_nfev=250).x
for fs in (15, 5, 2):
    p = least_squares(res, p, loss='soft_l1', f_scale=fs, x_scale='jac', max_nfev=120).x

c, X, f, pp, k1 = un(p)
e = rr(p)
r = np.linalg.norm(e, axis=1)
print('=== RINGKASAN BA (1990 BMW M3 SPORT EVOLUTION E30) ===')
print(f'Jumlah foto: {nF}, titik unik: {nK}, observasi: {len(obs)}')
print(f'median {np.median(r):.2f} px | rata {r.mean():.2f} px | p90 {np.percentile(r,90):.2f} px')
print('--- PER FOTO ---')
for i, k in enumerate(F):
    print(f'{k:4s} cam {(c[i, 3:]*[1, -1, 1]).round(2)} f {f[i]:6.0f} pp {(pp[i]-PP[i]).round(0)} k1 {k1[i]:+.3f} | med {np.median(r[I == i]):5.2f} px (n={(I==i).sum()})')
print('--- TITIK 3D (|x|, s, z) ---')
for k in K:
    print(f'{k:5s} {np.round(X[ix[k]], 3).tolist()} err={r[J == ix[k]].mean():.1f}/{int((J == ix[k]).sum())}')
print('--- 20 OBSERVASI TERBURUK ---')
for o in np.argsort(-r)[:20]:
    print(f'  {F[I[o]]:4s} {obs[o][4]:7s} err={r[o]:6.1f} px  dxy={e[o].round(1).tolist()}')

s_min = X[:, 1].min()
s_max = X[:, 1].max()
x_max_body = max(X[ix[k], 0] for k in K if k != 'mirO')
z_max_glass = max(X[ix[k], 2] for k in ('wsT', 'bpT', 'rfR', 'rwT'))
print('--- CEK SILANG DIMENSI ---')
print(f'Rentang s (titik terjauh): {s_min:.3f} .. {s_max:.3f} -> panjang titik = {s_max - s_min:.3f} m (resmi 4.345 m)')
print(f'Setengah lebar bodi maks (tanpa spion): {x_max_body:.3f} m -> lebar = {2*x_max_body:.3f} m (resmi 1.680 m)')
print(f'Tinggi titik kaca/atap atas: {z_max_glass:.3f} m (atap resmi ~1.360-1.370 m)')

out_path = os.path.join(H, '..', 'data', 'kamera.json')
json.dump(dict(
    kamera={k: dict(f=float(f[i]), pp=pp[i].tolist(), k1=float(k1[i]), pos=c[i, 3:].tolist(), R=Rt.from_rotvec(c[i, :3]).as_matrix().tolist(), ukuran=INF[k]['ukuran']) for i, k in enumerate(F)},
    X={k: X[ix[k]].tolist() for k in K}
), open(out_path, 'w'), indent=1)
print('Saved:', out_path)
