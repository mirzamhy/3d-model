"""Garis fitur 3D NMAX (hasil pelacak ukur/lacak.py) -> dihaluskan, dibalik ke sisi +x, ujung yang bertemu diikat jadi satu titik."""
import json
from pathlib import Path
import numpy as np
D = json.loads((Path(__file__).resolve().parent.parent/'ukur'/'garis.json').read_text()); _S = {}
KAM = json.loads((Path(__file__).resolve().parent.parent/'ukur'/'nm_kamera.json').read_text())['kamera']
def _rata(X, w, lam, tol):
    n = len(X); E = np.diff(np.eye(n), 2, axis=0); w0 = w.copy()
    for _ in range(8): Z = np.linalg.solve(np.diag(w)+lam*E.T@E, w[:, None]*X); e = np.linalg.norm(Z-X, axis=1); w = w0/(1+(e/tol)**2)
    return Z
def mulus(Y, c, f, lam=400.):
    """Haluskan kedalaman (sepanjang sinar foto) kuat-kuat, sedangkan letak di foto dibiarkan tajam."""
    if len(Y) < 5: return Y
    p = np.array(KAM[f'f{f}']['pos']); d = Y-p; t = np.linalg.norm(d, axis=1, keepdims=True); w = np.clip(c, .05, 1)**2; t = _rata(t, w, lam, .003); d = _rata(d/np.linalg.norm(d, axis=1, keepdims=True), np.ones(len(Y)), 1., 1.); return p+d/np.linalg.norm(d, axis=1, keepdims=True)*t
def padat(P, n=61):
    P = np.array(P, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, L[-1], n); return np.stack([np.interp(t, L, P[:, i]) for i in range(3)], 1)
import sys; sys.path.insert(0, str(Path(__file__).resolve().parent.parent/'ukur'))
from garis_foto import G as _BACA
# nama: (indeks titik baca yang merupakan SUDUT, derajat kurva tiap ruas)
PATAH = dict(kA=((), 4), kB=((), 4), kC=((8, 9), 3), kD=((), 2), kE=((), 2), kF=((2,), 2), kG=((), 2), r1=((), 3), r2=((), 4), r2b=((), 4), r3=((), 4), r4=((1,), 2),
 sA=((), 6), sB=((2,), 3), sC=((2, 3), 2), sD=((), 2), sE=((2, 3), 3), sF=((), 4), sG=((3, 4, 5, 6, 7), 2), sr=((), 3), sr2=((2,), 3),
 wA=((1, 3, 5), 3), wA2=((1,), 2), wB=((1,), 4), wC=((3, 4), 3), wC2=((4,), 3), gA=((1,), 2), gB=((), 3), gC=((1,), 2), bT1=((), 3), bT2=((), 4), bR=((1,), 2), bB=((), 3), bB2=((1,), 3), bK=((2,), 3), bL=((3,), 3),
 jB=((1,), 4), j1=((), 3), j2=((), 3), hA=((3, 4), 3), hB=((1,), 4), dA=((3, 4, 5), 3), dB=((1, 2), 3), iA=((2,), 3), iS=((1, 2), 2), iT=((), 3), iK=((1, 2, 3, 4, 5, 6), 1), iP=((1, 2, 3), 2), iC=((1, 2), 2), fK=((), 3), fB=((), 3), tA=((1, 3), 2), tB=((1, 2, 3, 4), 1), tS=((1, 2, 3, 4), 1))
# garis di tepi siluet (latar putih menipu pelacak): titiknya dibaca di dua foto sekaligus
PASTI = dict(kB=[dict(f28=(880,358),f32=(1121,359)), dict(f28=(900,360),f32=(1130,360.5)), dict(f28=(938,367),f32=(1143,367)), dict(f28=(950,374),f32=(1150,375)), dict(f28=(960,386),f32=(1152.5,386)), dict(f28=(974.5,405),f32=(1154,404))])
def G(n, balik=False):
    """Garis n: tiap ruas antarsudut dicocokkan kurva derajat rendah yang kebal derau (kedalaman dan letak foto terpisah)."""
    if n not in _S and n in PASTI:
        from .panel import halusi
        _S[n] = padat(halusi(np.array([t3(**q) for q in PASTI[n]]), 61))
    if n not in _S:
        v = D[n]; Y, c = np.array(v['Y']), np.clip(v['c'], .05, 1); p = np.array(KAM[f"f{v['f']}"]['pos']); sd, dr = PATAH.get(n, ((), 4)); Q = np.array(_BACA[n][1], float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; u = np.linspace(0, 1, len(Y)); br = [0.]+[L[i]/L[-1] for i in sd]+[1.]; d = Y-p; t = np.linalg.norm(d, axis=1, keepdims=True); d /= t; t = _rata(t, c**2, 60., .003) if len(Y) > 4 else t; O = []
        for a, b in zip(br, br[1:]):
            m = (u >= a-1e-6) & (u <= b+1e-6)
            if m.sum() < 2: m = np.abs(u-(a+b)/2) <= np.sort(np.abs(u-(a+b)/2))[1]+1e-9
            x = (u[m]-a)/(b-a)*2-1; q = np.linspace(-1, 1, max(6, int(61*(b-a)))); k = min(dr, max(1, m.sum()//3)); f = np.polynomial.chebyshev.chebvander
            def cocok(X, k, w):
                w0 = w.copy()
                for _ in range(6): K = np.linalg.lstsq(f(x, k)*w[:, None], X*w[:, None], rcond=None)[0]; e = np.linalg.norm(f(x, k)@K-X, axis=1); w = w0/(1+(e/(1.5*np.median(e)+1e-9))**2)
                return f(q, k)@K
            dd = cocok(d[m], k, np.ones(m.sum())); tt = cocok(t[m], min(k, 3), c[m]); O.append(p+dd/np.linalg.norm(dd, axis=1, keepdims=True)*tt)
        for A, B in zip(O, O[1:]): r = (A[-1]+B[0])/2; i = np.linspace(0, 1, len(A))[:, None]; A += i**3*(r-A[-1]); i = np.linspace(1, 0, len(B))[:, None]; B += i**3*(r-B[0])
        P = np.vstack([O[0]]+[o[1:] for o in O[1:]]); _S[n] = P*[-1 if P[:, 0].mean() < 0 else 1, 1, 1]
    P = _S[n].copy(); return P[::-1] if balik else P
def geser(P, a=None, b=None, k=.35):
    """Pindahkan ujung awal ke a dan ujung akhir ke b; pengaruhnya pudar sepanjang pecahan k."""
    P = np.array(P, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = L/L[-1]; f = lambda t: np.clip(1-t/k, 0, 1)**2*(3-2*np.clip(1-t/k, 0, 1))
    d = np.zeros_like(P)
    if a is not None: d += (np.array(a)-P[0])*f(t)[:, None]
    if b is not None: d += (np.array(b)-P[-1])*f(1-t)[:, None]
    return P+d
def dekat(P, q):
    """Pecahan panjang (0..1) dan titik di garis P yang terdekat ke q."""
    P = np.array(P, float); q = np.array(q, float); a, b = P[:-1], P[1:]; ab = b-a; t = np.clip(((q-a)*ab).sum(1)/np.maximum((ab**2).sum(1), 1e-12), 0, 1); c = a+ab*t[:, None]; i = np.linalg.norm(c-q, axis=1).argmin(); L = np.r_[0, np.cumsum(np.linalg.norm(ab, axis=1))]; return (L[i]+t[i]*(L[i+1]-L[i]))/L[-1], c[i]
def rata(*p): return np.mean(p, 0)
def t3(**fo):
    """Titik 3D dari bacaan foto putar, dibalik ke sisi +x."""
    from .panel import tri
    X = np.array(tri(**fo)); X[0] = abs(X[0]); return X
def bidang(k, uv, x=None, s=None, z=None):
    """Titik di sinar foto k yang memotong bidang x= / s= / z= tertentu (koordinat motor asli)."""
    from .panel import KAM
    c = KAM[f'f{k}']; R = np.array(c['R']); p = np.array(c['pos']); uv = np.atleast_2d(np.array(uv, float)); d = np.c_[(uv-c['pp'])/c['f'], np.ones(len(uv))]@R; a, v = next((i, v) for i, v in enumerate((x, s, z)) if v is not None); return p+d*((np.asarray(v)-p[a])/d[:, a])[:, None]
