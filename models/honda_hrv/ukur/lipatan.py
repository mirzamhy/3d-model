"""Dua garis lipatan bumper depan (LC1 bawah lampu, LC2 atas lampu kabut): satu kurva 3D dicocokkan ke empat pandangan (F1 dan F3, sisi dekat dan sisi jauh). Hasil: ukur/lipatan.json"""
import sys, json, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
from parts.dasar import *
np.set_printoptions(precision=3, suppress=True, linewidth=180)
AMAT = dict(LC1=(  # (foto, cermin, piksel)
    ('F3', 1, '1840,739 1800,739 1760,737 1700,734 1640,731 1580,728.5 1540,726 1500,720 1470,710 1450,700 1437,690'), ('F1', -1, '1000,902 1030,902.5 1070,902 1120,899 1160,894 1200,890 1260,884 1320,878 1370,871 1410,864 1440,856 1465,843'),
    ('F1', 1, '97,778 99,785 105,795 113,805 122,812 130,818 140,823 152,827'), ('F3', -1, '2457,665 2454,672 2448,678 2442,682 2436,686')),
  LC2=(('F3', 1, '1540,979 1560,973 1600,966 1660,959 1720,952 1780,944 1820,937'), ('F1', -1, '1030,1160 1060,1163.5 1100,1167 1200,1178 1300,1187 1360,1193 1390,1201'),
    ('F1', 1, '78,1047 84,1048 100,1051 118,1054 130,1054'), ('F3', -1, '2479,870 2474,869 2462,867')),
  LPB=(('F3', 1, '1455,690 1480,698 1520,702.5 1600,706.5 1700,710 1750,709 1770,705 1785,697.5 1796,694.5'), ('F1', -1, '1040,843 1055,852 1080,859 1120,860 1180,859 1250,857 1320,851 1380,843 1430,836'),
    ('F1', 1, '134,742 140,750 152,762 170,774 185,782 200,788'), ('F3', -1, '2422,626 2420,636 2410,646 2400,655')))
AWAL = dict(LC1=np.array([(.494, -.837, .764), (.565, -.802, .7665), (.64, -.738, .771), (.70, -.655, .774), (.77, -.565, .785), (.80, -.49, .805)]), LC2=np.array([(.50, -.87, .54), (.59, -.83, .529), (.67, -.78, .521), (.74, -.71, .512), (.79, -.62, .492)]), LPB=np.array([(.483, -.748, .807), (.53, -.715, .794), (.62, -.655, .794), (.70, -.585, .797), (.77, -.51, .806), (.80, -.45, .82)]))
from parts.dasar import halusi
def kurva(k, n=60): return halusi(k, n)
def jarak(q, L):
    a, b = L[:-1], L[1:]; ab = b-a; t = np.clip(((q[:, None]-a)*ab).sum(2)/np.maximum((ab**2).sum(1), 1e-9), 0, 1); d = q[:, None]-(a+ab*t[..., None]); i = np.linalg.norm(d, axis=2).argmin(1); j = np.arange(len(q)); return np.linalg.norm(d[j, i], axis=1)
def sisa(k, am):
    C = kurva(k); o = [jarak(r(uv), proy(f, C*[sx, 1, 1])) for f, sx, uv in am]; return o
def siluet(k, am):  # tepi terluar kurva harus menyinggung siluet
    C = kurva(k); a, b = am[2], am[3]; ua, ub = r(a[2])[:, 0].min(), r(b[2])[:, 0].max()
    if am is AMAT['LPB']: return np.r_[(C[0]-[.483, -.748, .807])*600]
    return np.array([proy(a[0], C)[:, 0].min()-ua, proy(b[0], C*[-1, 1, 1])[:, 0].max()-ub])
H = {}
for n, am in AMAT.items():
    k = AWAL[n].copy(); lam = 1e-3
    def F(v):
        k = v.reshape(-1, 3); d2 = np.diff(k, 2, axis=0); dl = np.diff(np.linalg.norm(np.diff(k, axis=0), axis=1)); return np.concatenate([np.concatenate(sisa(k, am)), siluet(k, am)*2, (np.diff(d2, axis=0)*60).ravel(), dl*20])
    v = k.ravel(); f = F(v); lm = 1.
    for it in range(60):
        J = np.array([(F(v+e*1e-4)-f)/1e-4 for e in np.eye(len(v))]).T; A = J.T@J; g = J.T@f
        for _ in range(8):
            w = v-np.linalg.solve(A+lm*np.diag(np.diag(A)+1), g); fw = F(w)
            if (fw**2).sum() < (f**2).sum(): v, f, lm = w, fw, lm*.3; break
            lm *= 4
        else: break
    k = v.reshape(-1, 3); print(n, 'sisa px', [(a[0], 'dekat' if i < 2 else 'jauh', o.round(1).tolist()) for i, (a, o) in enumerate(zip(am, sisa(k, am)))], 'siluet', siluet(k, am).round(1)); print(k); H[n] = kurva(k, 40).round(5).tolist()
json.dump(H, open(pathlib.Path(__file__).parent/'lipatan.json', 'w'))
