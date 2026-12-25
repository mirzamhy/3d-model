"""Kedalaman rumah meter dari tiga foto Vario 160 sekaligus (bundle adjustment + simetri kiri-kanan).
AHM = foto pabrik tegak lurus, atas = foto pengendara, miring = foto dari kiri. Titik dibaca manual dari layar (foto tidak disimpan)."""
import numpy as np
from scipy.optimize import least_squares
A = lambda x, y: (x, y)
T = lambda t, x, y: ((x/1.18262+{1: 540, 2: 1040, 3: 740}[t])/2, (y/1.18262+{1: 180, 2: 180, 3: 670}[t])/2)
M = lambda t, x, y: ((x/1.18262+{1: 150, 2: 600, 3: 500}[t])/2, (y/1.18262+{1: 80, 2: 80, 3: 472}[t])/2)
# nama: [(AHM kiri, AHM kanan), (atas kiri, kanan), (miring kiri, kanan)], None = tidak terlihat
D = {'lcd_atas': [(A(313, 343), A(890, 343)), (T(1, 362, 457), T(2, 684, 457)), (M(1, 500, 795), M(2, 492, 328))],
     'lcd_bawah': [(A(313, 478), A(890, 478)), (T(1, 348, 680), T(2, 682, 688)), (M(3, 235, 480), M(2, 640, 448))],
     'putih': [(A(335, 316), A(868, 316)), (T(1, 385, 408), T(2, 655, 408)), (M(1, 478, 765), M(2, 470, 302))],
     'putih_ujung': [(A(240, 252), A(962, 252)), (T(1, 268, 318), T(2, 800, 318)), (M(1, 345, 778), M(2, 478, 205))],
     'panah': [(A(385, 254), A(815, 254)), (None, T(2, 566, 303)), (None, None)],
     'abs': [(A(307, 270), A(896, 265)), (T(1, 360, 333), T(2, 696, 325)), (None, None)],
     'buka_sudut': [(A(245, 240), A(955, 238)), (T(1, 213, 308), T(2, 838, 300)), (M(1, 322, 785), None)],
     'buka_lebar': [(A(207, 302), A(1003, 302)), (T(1, 183, 400), T(2, 880, 392)), (M(1, 318, 828), M(2, 597, 205))],
     'buka_bawah': [(A(290, 497), A(925, 497)), (T(1, 310, 728), T(2, 712, 735)), (M(3, 240, 498), M(2, 705, 455))],
     'puncak': [(A(393, 175), A(812, 172)), (T(1, 475, 180), T(2, 548, 165)), (M(1, 410, 548), None)],
     'takik': [(A(430, 190), A(775, 190)), (T(1, 548, 212), T(2, 480, 205)), (None, None)],
     'bibir_atas': [(A(322, 86), A(903, 85)), (T(1, 350, 50), T(2, 700, 33)), (M(1, 265, 490), M(1, 800, 48))],
     'bibir_lebar': [(A(107, 247), A(1107, 247)), (T(1, 47, 290), T(2, 1042, 295)), (M(1, 187, 895), M(2, 655, 82))],
     'bibir_bawah': [(A(213, 605), A(1003, 605)), (None, T(3, 1165, 355)), (M(3, 325, 700), M(2, 905, 505))],
     'tombol_atas_luar': [(A(316, 528), A(886, 528)), (T(3, 88, 200), T(3, 1026, 222)), (M(3, 325, 520), M(3, 850, 28))],
     'tombol_atas_dlm': [(A(457, 528), A(748, 528)), (T(3, 310, 210), T(3, 785, 222)), (M(3, 465, 395), M(3, 733, 142))],
     'tiang_atas': [(A(510, 520), A(703, 520)), (T(3, 380, 208), T(3, 700, 210)), (M(3, 500, 335), M(3, 672, 172))],
     'tiang_muka': [(A(517, 543), A(697, 543)), (T(3, 378, 262), T(3, 690, 262)), (M(3, 550, 345), M(3, 708, 195))],
     'tiang_bahu': [(A(387, 765), A(830, 765)), (T(3, 205, 610), T(3, 885, 655)), (M(3, 640, 690), None)],
     'lambang_atas': [(A(543, 580), A(665, 580)), (T(3, 428, 338), T(3, 632, 338)), (M(3, 628, 365), M(3, 735, 268))],
     'lambang_bawah': [(A(543, 684), A(665, 684)), (T(3, 428, 505), T(3, 632, 505)), (M(3, 715, 455), M(3, 825, 350))],
     'sambung': [(A(405, 710), A(808, 710)), (T(3, 225, 520), T(3, 830, 500)), (M(3, 605, 645), M(3, 975, 268))]}
N = list(D); P0 = [(605, 454), (640, 360), (465, 310)]; K = .0935/507
def R(w):
    a = np.linalg.norm(w)+1e-12; k = w/a; S = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3)+np.sin(a)*S+(1-np.cos(a))*S@S
RX = np.diag([1., -1, -1])
def proy(c, X, i): Y = (R(c[1:4])@RX@X.T).T+c[4:7]; f = np.exp(c[0]); return np.c_[P0[i][0]+f*Y[:, 0]/Y[:, 2], P0[i][1]+f*Y[:, 1]/Y[:, 2]]
def titik(q):
    x = q.reshape(-1, 3).copy(); x[0] = [.0532, .0126, 0]; x[1] = [.0532, -.0126, 0]; return x
def sisa(p, F, bobot=True, mentah=False):
    X = titik(p[21:]); o = []; W = [1/2.2, 1/1.6, 1/1.3]
    for i in range(3):
        for s, sx in ((0, -1), (1, 1)):
            idx = [j for j, n in enumerate(N) if D[n][i][s] is not None]; Y = X[idx].copy(); Y[:, 0] *= sx
            o.append(((proy(p[7*i:7*i+7], Y, i)-np.array([D[N[j]][i][s] for j in idx]))*(1 if mentah else W[i])).ravel())
    r = np.concatenate(o)
    return r if mentah else np.r_[r, [(p[7*i]-np.log(F[i]))*4 for i in range(3)], X[:, 2]*4]
def hitung(F, balik):
    c = []
    for i, (rz, ry) in enumerate(((0, 0), (0, 0), (-.74, .4))):
        w = np.array([balik*(.3 if i == 1 else 0), 0, rz]); s = {0: 577, 1: 386, 2: 312}[i]/.1064; c.append(np.r_[np.log(F[i]), w, 0, 0, F[i]/s])
    q = np.array([[(np.array(D[n][0][1])[0]-606)*K, (411-D[n][0][1][1])*K, .005] for n in N]); 
    return least_squares(sisa, np.r_[np.concatenate(c), q.ravel()], args=(F,), loss='soft_l1', max_nfev=300, x_scale='jac')
if __name__ == '__main__':
    for F in ((9000, 1000, 2000), (9000, 1000, 3500), (9000, 1800, 2000)):
        r = min((hitung(F, b) for b in (1, -1)), key=lambda r: r.cost); e = sisa(r.x, F, mentah=True).reshape(-1, 2)
        print('F awal', F, 'jadi', np.exp(r.x[[0, 7, 14]]).round(), 'biaya %.1f' % r.cost, 'galat median %.1f px' % np.median(np.linalg.norm(e, axis=1)))
        for i, nm in enumerate(('AHM', 'atas', 'miring')): c = r.x[7*i:7*i+7]; C = (R(c[1:4])@RX).T@-c[4:7]; print('  ', nm, 'kamera', C.round(3), 'v %.0f u %.0f derajat' % (np.degrees(np.arctan2(C[1], C[2])), np.degrees(np.arctan2(C[0], C[2]))))
        print('  ', ' '.join(f'{n}=({x[0]*1000:.0f},{x[1]*1000:.0f},{x[2]*1000:+.0f})' for n, x in zip(N, titik(r.x[21:]))))
