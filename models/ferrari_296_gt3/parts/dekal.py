"""Nomor dan tulisan mobil (rancangan sendiri, tanpa sponsor)."""
from .kecil import *
from . import bodi
from .bentuk import wst, G
from .aero import _naca, SA, SB
def dekal():
    for sx, n in ((1, 'Kanan'), (-1, 'Kiri')):
        gambar('Nomor_Pintu_'+n, di(bodi.PIN['M'], (.91, .84, .455), (0, -1, 0), sx), .36, .36, 'T_nomor_putih', 10, 10); gambar('Tulisan_Samping_'+n, di(bodi.QUA['M'], (.95, 1.93, .420), (0, -1, 0), sx), .22, .0327, 'T_f296_terang', 8, 2); gambar('Tulisan_Pod_'+n, di(bodi.POD['M'], (1.0, 3.10, .44), (0, -1, 0), sx), .13, .0193, 'T_f296_terang', 5, 2)
    M = bodi.KACAD['M']; W = np.array(wst); X = lambda u, v, w=0.: (lambda x: (lambda q: (lambda r: B(math.copysign(1, -u)*r[0], r[1], r[2]))(M.X(q[None])[0]+nrm(M, q)*w))(M.ke(np.array([[x, float(np.interp(x, W[:, 0], W[:, 1]))-.012-(.5-v)*(.150-.05*(x/.53)**2), 1.03-.0]]))[0]))(abs(u)); gambar('Spanduk_Kaca', X, 1.06, 1., 'T_spanduk', 24, 5, .0014)
    N = _naca(60); k = N[len(N)//2:]; k = k[k[:, 0].argsort()]; a = np.array(SA); d = np.array(SB)-a; t = np.array([-d[1], d[0]])
    def Xs(u, v, w=0.): c = .62+v*.40; y = float(np.interp(c, k[:, 0], k[:, 1])); p = a+d*c+t*(y-(.0016+w)/np.linalg.norm(d)); return B(u, *p)
    gambar('Tulisan_Sayap', Xs, .90, 1., 'T_f296_terang', 4, 6, 0)
BAGIAN = dict(dekal=dekal)
