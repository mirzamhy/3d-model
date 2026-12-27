"""Permukaan sudut belakang: pertemuan licin sisi bodi dan pintu bagasi, dipakai panel belakang dan lampu belakang."""
from .bentuk import *
from .buntut import BAG
def _k(z): return np.interp(z, [.99, 1.02, 1.09, 1.135, 1.20], [.112, .100, .070, .050, .030])
def _G(a, b, z): k = _k(z); h = np.maximum(k-np.abs(a-b), 0)/k; return np.minimum(a, b)-h*h*k/4
_T = {}
def _sisi(s, z):
    """SISI dari tabel 2 mm (dwilinear) untuk pencarian awal; hasil akhir dihaluskan dengan nilai tepat."""
    if not _T: _T['s'], _T['z'] = np.arange(3.18, 3.70, .004), np.arange(.96, 1.24, .004); S_, Z_ = np.meshgrid(_T['s'], _T['z'], indexing='ij'); _T['f'] = SISI.f(np.c_[S_.ravel(), Z_.ravel()]).reshape(S_.shape)
    i = np.clip((s-3.18)/.004, 0, len(_T['s'])-1.001); j = np.clip((z-.96)/.004, 0, len(_T['z'])-1.001); a, b = i.astype(int), j.astype(int); u, v = i-a, j-b; f = _T['f']; return f[a, b]*(1-u)*(1-v)+f[a+1, b]*u*(1-v)+f[a, b+1]*(1-u)*v+f[a+1, b+1]*u*v
def _bagi(f, lo, hi, n=24):
    lo, hi = lo.copy(), hi.copy()
    for _ in range(n): m = (lo+hi)/2; p = f(m) > 0; lo = np.where(p, m, lo); hi = np.where(p, hi, m)
    return (lo+hi)/2
def titik(q, z):
    """Titik permukaan pada s-x = q dan tinggi z."""
    q, z = np.ravel(q).astype(float), np.ravel(z).astype(float); g = lambda x, S_: _G(S_-x, BAG.f(np.c_[x, z])-x-q, z); x = _bagi(lambda x: g(x, _sisi(x+q, z)), np.full(len(q), .30), np.full(len(q), .95), 18)
    for _ in range(2): d = SISI.f(np.c_[x+q, z])-_sisi(x+q, z); x = _bagi(lambda x: g(x, _sisi(x+q, z)+d), x-.012, x+.012, 16)
    return np.c_[x, x+q, z]
class Sudut(Medan):
    """x = f(s,z) dengan sudut dibulatkan; dipakai kontur panel belakang."""
    def __init__(m): m.j = 'S'; m.a, m.b, m.c, m.t = m.U['S']; m.tambah = []
    def dasar(m, q):
        q = np.atleast_2d(np.array(q, float)); y = SISI.f(q); i = q[:, 0] > 3.30
        if i.any(): s, z = q[:, 0], q[:, 1]; i[i] = BAG.f(np.c_[y[i], z[i]])-s[i] < _k(z[i])+.004
        if i.any(): s, z, S_ = q[i, 0], q[i, 1], y[i]; y[i] = _bagi(lambda x: _G(S_-x, BAG.f(np.c_[x, z])-s, z), np.full(i.sum(), .40), np.full(i.sum(), .95))
        return y
SDT = Sudut()
def tepi(x, z):
    """s permukaan pada x dan z tertentu."""
    x, z = np.ravel(x).astype(float), np.ravel(z).astype(float); b = BAG.f(np.c_[x, z]); return _bagi(lambda s: _G(_sisi(s, z)-x, b-s, z), np.full(len(x), 3.25), np.full(len(x), 3.68))
