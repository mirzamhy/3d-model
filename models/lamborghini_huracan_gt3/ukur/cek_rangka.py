"""cek_rangka.py : jarak pipa rangka pengaman ke atap (positif = di bawah atap)."""
import io, contextlib, numpy as np, gambar as G
import parts.kecil as Kc, parts.common as C
Kc.jd = G.jd
with contextlib.redirect_stdout(io.StringIO()):
    from parts import bodi, kabin; kabin.jd = G.jd; kabin.BAGIAN['rangka']()
from scipy.interpolate import LinearNDInterpolator
P = np.vstack([V for n, V, F, m in G.FACES if n.startswith('Rangka')]); print(sorted({n for n, *_ in G.FACES}), P.min(0).round(2), P.max(0).round(2)); P[:, 0] = np.abs(P[:, 0])
def tinggi(M, E, h=.02):
    from parts.kulit import bagi; from parts.dasar import _dalam
    x, s = np.meshgrid(np.arange(0, .95, h), np.arange(-.2, 3.4, h)); A = np.c_[x.ravel(), s.ravel(), np.full(x.size, 1.1)]; X = M.X(M.ke(A)); return X
R = [tinggi(bodi.ATP['M'], 0), tinggi(bodi.KMS['M'], 0)]
for nm, X, s0, s1, x1 in (('atap', R[0], .75, 1.78, .52), ('kap mesin', R[1], 1.95, 3.1, .42)):
    f = LinearNDInterpolator(X[:, :2], X[:, 2]); q = P[(P[:, 1] > s0) & (P[:, 1] < s1) & (P[:, 0] < x1)]; d = f(q[:, :2])-q[:, 2]; k = np.nanargmin(d) if len(q) else 0; print(nm, 'jarak terkecil mm', round(float(np.nanmin(d))*1000), 'di', q[k].round(3), 'tembus', int((d < .004).sum()), 'dari', len(q))
    for s in np.arange(s0, s1, .1): w = q[np.abs(q[:, 1]-s) < .05]; print('  s %.2f' % s, 'atas pipa', w[:, 2].max().round(3) if len(w) else '-', 'bodi x0/.3/.5', [round(float(f(x, s)), 3) for x in (0, .3, .5)])
