"""Kedalaman dek dalam dari foto user (galeri OTO, belakang-kanan, potongan 3x) memakai titik tepi bodi yang sudah terukur.
Tinggi dan lebar tiap titik juga dibaca dari foto lurus komponen 81142-K2S (0,655 mm per piksel, pusat 598)."""
import numpy as np
from scipy.optimize import least_squares
# titik tepi: (x, s, z) meter -> piksel foto user (potongan 3x)
A = {'uw_t': ((.228,.3222,.9088),(958,138)), 'telinga': ((.249,.3474,.7606),(1010,474)), 'blk_bwh': ((.2247,.2343,.6165),(1165,788)), 'pl_blk': ((.2247,.3228,.5654),(1088,945)), 'uw_t_kiri': ((-.228,.3222,.9088),(195,318)), 'uw_bwh': ((.2367,.3127,.7882),(1062,408)), 'uc_blk': ((.2048,.2433,.3905),(1180,1235)), 'uw_dalam': ((.1417,.1852,.9092),(1000,140))}
A.pop('uw_dalam')
W = np.array([v[0] for v in A.values()]); U = np.array([v[1] for v in A.values()], float)
def R(r):
    t = np.linalg.norm(r); k = r/max(t, 1e-9); K = np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]); return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def dasar(az, el, ro):      # kamera di belakang-kanan melihat ke depan; sumbu: x kanan motor, s ke belakang, z atas
    f = np.array([-np.sin(az)*np.cos(el), -np.cos(az)*np.cos(el), np.sin(el)]); r = np.cross(f, [0,0,1.]); r = -r if False else r/np.linalg.norm(r)
    # (x, s, z) tangan-kiri -> balik tanda silang
    r = -r; u = np.cross(f, r); u = u if u[2] > 0 else -u; c, s = np.cos(ro), np.sin(ro); return c*r+s*u, -s*r+c*u, f
def proy(p, X):
    az, el, ro, d, fl, cx, cy = p; r, u, f = dasar(az, el, ro); c0 = np.array([.05, .33, .72]); q = X-(c0-f*d); z = q@f; return np.stack([cx+fl*(q@r)/z, cy-fl*(q@u)/z], -1)
best = None
for az in np.radians([15, 30, 45, 60]):
    for d in (3., 5., 8.):
        r = least_squares(lambda p: np.r_[(proy(p, W)-U).ravel(), (p[2])*40, (np.log(p[3]/5))*60], [az, -.05, 0, d, 2100*d, 700, 600], x_scale=[.1,.1,.1,1,3000,100,100], loss='soft_l1', f_scale=12)
        if best is None or r.cost < best.cost: best = r
p = best.x
if __name__ == '__main__':
    print('azimut %.1f elevasi %.1f guling %.1f jarak %.2f f %.0f' % (*np.degrees(p[:3]), p[3], p[4])); e = np.linalg.norm(proy(p, W)-U, axis=1)
    for n, v, q in zip(A, e, proy(p, W)): print('%-10s selisih %.1f px (%.1f mm)' % (n, v, v/p[4]*p[3]*1000), q.round())
def ukur(uv, x=None, z=None):
    """x (dan atau z) diketahui -> (x, s, z) yang jatuh di piksel uv."""
    if x is not None and z is not None:
        s = least_squares(lambda q: proy(p, np.array([[x, q[0], z]]))[0]-uv, [.35]); return x, s.x[0], z, np.linalg.norm(s.fun)
    s = least_squares(lambda q: proy(p, np.array([[x, q[0], q[1]]]))[0]-uv, [.35, .7]); return x, s.x[0], s.x[1], 0.
