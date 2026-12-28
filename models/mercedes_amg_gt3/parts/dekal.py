"""Nomor dan tulisan mobil (rancangan sendiri, tanpa sponsor)."""
from .kecil import *
from . import bodi
from .bentuk import wst
from .aero import _naca, SYA, SYB
def dekal():
    for sx, n in ((1, 'Kanan'), (-1, 'Kiri')):
        gambar('Nomor_Pintu_'+n, di(bodi.PIN['M'], (.978, 1.30, .625), (0, -1, 0), sx), .34, .34, 'T_nomor', 10, 10); gambar('Tulisan_Pintu_'+n, di(bodi.PIN['M'], (.98, 1.745, .575), (0, -1, 0), sx), .40, .0523, 'T_nama_gelap', 10, 2); gambar('Tulisan_Bumper_Samping_'+n, di(bodi.SPL['M'], (1.0, 3.13, .40), (0, -1, 0), sx), .10, .0131, 'T_nama_terang', 4, 1)
    gambar('Tulisan_Kap', di(bodi.KAP['M'], (0, -.52, .690), (-1, 0, 0)), .46, .0601, 'T_nama_terang', 24, 4); gambar('Nomor_Kap', di(bodi.KAP['M'], (0, .28, .800), (-1, 0, 0)), .28, .28, 'T_nomor', 10, 10); gambar('Tulisan_Bumper_Belakang', di(bodi.BBL['M'], (0, 3.69, .560), (1, 0, 0)), .72, .0941, 'T_nama_terang', 24, 4)
    M = bodi.KACAD['M']; W = np.array(wst); zz = lambda s: .82+.55*(s-.71); X = lambda u, v, w=0.: (lambda x: (lambda s: (lambda q: (lambda r: B(math.copysign(1, -u)*r[0], r[1], r[2]))(M.X(q[None])[0]+nrm(M, q)*w))(M.ke(np.array([[x, s, zz(s)]]))[0]))(float(np.interp(x, W[:, 0], W[:, 1]))-.012-(.5-v)*.120))(abs(u)); gambar('Spanduk_Kaca', X, 1.03, 1., 'T_spanduk', 24, 5, .0014)
    N = _naca(60); k = N[len(N)//2:]; k = k[k[:, 0].argsort()]; a = np.array(SYA); d = np.array(SYB)-a; t = np.array([-d[1], d[0]])
    def Xs(u, v, w=0.): c = .72+v*.40; y = float(np.interp(c, k[:, 0], k[:, 1])); p = a+d*c+t*(y-(.0016+w)/np.linalg.norm(d)); return B(u, *p)
    gambar('Tulisan_Sayap', Xs, 1.22, 1., 'T_nama_terang', 4, 6, 0)
BAGIAN = dict(dekal=dekal)
