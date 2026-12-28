"""Nomor dan tulisan mobil (rancangan sendiri, tanpa sponsor)."""
from .kecil import *
from . import bodi
from .bentuk import wst, wsS, WTC
from .aero import _naca
def dekal():
    for sx, n in ((1, 'Kanan'), (-1, 'Kiri')):
        gambar('Nomor_Pintu_'+n, di(bodi.PIN['M'], (.91, 1.26, .545), (0, -1, 0), sx), .40, .40, 'T_nomor_hitam', 10, 10); gambar('Tulisan_Dek_'+n, lambda u, v, w=0., sx=sx: B(sx*(np.interp(1.36-sx*u*0-u*1, (.70, .95, 1.8, 2.05), (.965, .945, .945, .972))+.003+w+(.140-(.137+v))*.13), 1.36-(u if sx > 0 else -u), .137+v), .26, .0387, 'T_m4_terang', 8, 1)
        gambar('Tulisan_Paha_'+n, di(bodi.SMP['M'], (.97, 3.50, .505), (0, -1, 0), sx), .17, .0253, 'T_m4_terang', 6, 2)
    M = bodi.KACAD['M']; nu = 24; W = np.array(wst); X = lambda u, v, w=0.: (lambda x: (lambda q: (lambda r: B(math.copysign(1, -u)*r[0], r[1], r[2]))(M.X(q[None])[0]+nrm(M, q)*w))(M.ke(np.array([[x, float(np.interp(x, W[:, 0], W[:, 1]))-.012-(.5-v)*.150, 1.22]]))[0]))(abs(u)); gambar('Spanduk_Kaca', X, 1.09, 1., 'T_spanduk', nu, 5, .0014)
    N = _naca(60); k = N[len(N)//2:]; k = k[k[:, 0].argsort()]; a = np.array((3.662, 1.292)); d = np.array((4.066, 1.330))-a; t = np.array([-d[1], d[0]])
    def Xs(u, v, w=0.): c = .775+v*.34; y = float(np.interp(c, k[:, 0], k[:, 1])); p = a+d*c+t*(y-(.0016+w)/np.linalg.norm(d)); return B(u, *p)
    gambar('Tulisan_Sayap', Xs, .92, 1., 'T_m4_terang', 4, 6, 0)
    from .muka import _di_z, kI, _kO
    p, q = _di_z(kI, .388), _di_z(_kO, .388)
    def Xg(u, v, w=0.): x = .185+u; f = (x-p[0])/(q[0]-p[0]); s = p[1]+(q[1]-p[1])*f+.012-.012*math.sin(math.pi*min(1, max(0, f))); return B(-(.185+u), s+-.0095+.0195*(v/.03)**2-w, .392+v)
    gambar('Tulisan_Gril', Xg, .215, .032, 'T_m4_terang', 6, 4, .001)
BAGIAN = dict(dekal=dekal)
