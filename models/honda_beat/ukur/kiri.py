"""Kamera L (foto dekat mesin kiri). Titik cocokan ditriangulasi dari foto K dan B, lalu L diselesaikan bersama titik + lingkar pelek dan ban belakang.
Sisi kiri memakai koordinat cermin: +x = kiri. Jalankan setelah hitung.py dan tambah.py."""
import json, math, numpy as np
from scipy.optimize import least_squares
import titik as tt
H = json.load(open('hasil.json')); KAM = H['kamera']; bn = H['ban']; W, Hh = 1211, 908
P = {   # K4, B3, L1 (piksel layar)
 'baut_atas':((787,48),(521,168),(443,176)), 'baut_kecil':((644,99),(396,218),(295,233)), 'cvt_a':((488,319),(234,453),(134,473)), 'cvt_b':((446,425),None,(121,568)),
 'cvt_c':((618,378),(348,521),(250,553)), 'lubang_k':((687,381),(398,528),(312,561)), 'lubang_b':((892,385),(618,543),(544,588)), 'esp':((778,201),(461,330),(376,365)),
 'sok_bwh':(None,(666,389),(577,419)), 'gir_b':(None,(720,418),(640,449)), 'cvt_d':(None,(652,461),(572,498)), 'mur_rem':((940,478),(855,634),(760,652))}
def cam(v): c = KAM[v]; return np.array(c['pos']), np.array(c['R']), c['f'], np.array(c['pp'])
def scr(v, n, q): a = tt.w(n, *q); return np.array([KAM[v]['ukuran'][0]-a[0], a[1]])
def pr(c, X): Y = (X-c[0])@c[1].T; return c[3]+c[2]*Y[:, :2]/Y[:, 2:]
def rodr(r):
    t = np.linalg.norm(r)
    if t < 1e-12: return np.eye(3)
    k = r/t; M = np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]); return np.eye(3)+math.sin(t)*M+(1-math.cos(t))*M@M
def look(p, t): f = t-p; f /= np.linalg.norm(f); r = -np.cross(f, [0,0,1.]); r /= np.linalg.norm(r); u = np.cross(r, f)*-1; u = u if u[2] > 0 else -u; return np.stack([r, -u, f])
N = list(P); CK, CB = cam('K'), cam('B'); ob = [(i, c, scr(v, n, P[k][j]), s) for i, k in enumerate(N) for j, (v, n, c, s) in enumerate((('K','K4',CK,1.2), ('B','B3',CB,1.5))) if P[k][j]]
UL = np.array([[W-P[k][2][0], P[k][2][1]] for k in N], float); th = np.linspace(0, 2*math.pi, 240)
def ling(r, x): return np.stack([th*0+x, 1.255+r*np.cos(th), bn['RR']+r*np.sin(th)], 1)
def un(q, R0): return (q[:3], rodr(q[3:6])@R0, math.exp(q[6]), np.array([W/2+q[7]*W, Hh/2+q[8]*W])), q[9:].reshape(-1, 3)
def res(q, R0, det=False):
    c, X = un(q, R0); e = [(pr(c, X)-UL)/2.5]
    for i, cc, u, s in ob: e.append((pr(cc, X[i:i+1])-u)/s)
    a = pr(c, ling(bn['rim'], bn['bibir'])); b = pr(c, ling(bn['RR'], 0.)); g = np.array([a[:, 0].min()-(W-942), a[:, 1].min()-236, a[:, 1].max()-762, b[:, 0].min()-(W-1062), b[:, 1].max()-828])/2.5
    r = np.concatenate([np.ravel(x) for x in e]+[g*1.5, q[7:9]/.08, (X[:, 0]-np.array(X0)[:, 0])/.03]); return (r, c, X, g*2.5) if det else r
X0 = [(.17,1.13,.52),(.17,1.03,.47),(.19,.92,.33),(.19,.89,.26),(.19,.99,.29),(.19,1.04,.29),(.19,1.17,.28),(.21,1.11,.40),(.11,1.25,.35),(.08,1.27,.32),(.15,1.21,.31),(.08,1.31,.20)]
best = None
for az in (0, 15, 30, 45):
    for d in (1., 1.6, 2.4):
        t = np.array([.1, 1.18, .32]); p = t+d*np.array([math.cos(math.radians(az)), math.sin(math.radians(az)), .25]); R0 = look(p, t); f0 = 260/.1924*d
        b = least_squares(res, np.r_[p, 0,0,0, math.log(f0), 0,0, np.ravel(X0)], args=(R0,), loss='soft_l1', f_scale=2., x_scale='jac', max_nfev=80)
        if best is None or b.cost < best[0]: best = (b.cost, b.x, R0)
r, c, X, g = res(best[1], best[2], True); print('biaya %.1f'%best[0], 'pos', c[0].round(2), 'f %.0f'%c[2], 'pp', c[3].round(), 'pelek/ban', g.round(1))
e = pr(c, X)-UL
for i, k in enumerate(N): print(f'{k:11s}', X[i].round(3), 'L', e[i].round(1), ' '.join(str((pr(cc, X[i:i+1])[0]-u).round(1)) for j, cc, u, s in ob if j == i))
H['kamera']['L'] = dict(pos=c[0].tolist(), R=c[1].tolist(), f=c[2], setang=0., pp=c[3].tolist(), ukuran=[W, Hh], cermin=True); H['titik'].update({k: X[i].round(4).tolist() for i, k in enumerate(N)}); json.dump(H, open('hasil.json', 'w'), indent=1)
