"""Karet grip Honda (pola titik intan, sama dengan Vario)."""
import math
import bmesh, numpy as np
from .common import B
from .pola_grip import PANJANG, AWAL_TITIK, LENGKUNG, alur
SKALA_T, SKALA_R = 108.5/120, .955       # grip 108,5 mm, diameter 31,5 mm: lebar setang jadi 679 mm (data resmi)
def grip(bm, S, sx, t0, phi0):
    """Karet grip: flens terompet, badan silinder, tiga alur melengkung, flens ujung. Titik intan lewat tekstur normal."""
    pr = [(0, 17.5), (.05, 23.2), (.5, 24.4), (1.3, 24.8), (2.1, 24.4), (2.6, 23.4), (3.0, 23.0), (3.5, 22.8), (4.3, 21.4), (5.6, 19.3), (7.6, 17.6), (9.6, 16.75), (10.1, 16.2), (10.6, 16.2), (11.1, 16.6), (60, 16.5), (108.6, 16.4), (109.6, 16.0), (110.6, 16.6), (112, 18.0), (113.6, 19.2), (115.4, 19.8), (117.4, 19.8), (118.9, 19.0), (119.7, 17.6), (120, 15.)]
    T = sorted(set([t for t, _ in pr]+list(np.arange(12, 108, .9)))); N = 96; F = np.linspace(0, math.tau, N, endpoint=False); uv = bm.loops.layers.uv.verify(); G = []
    for t in T:
        r = np.full(N, np.interp(t, *zip(*pr)))
        if 11 < t < 108.7:
            for k in range(3):
                a = alur(k, F); g = np.gradient(np.r_[a[-1], a, a[0]], math.tau/N)[1:-1]/16.5; d = np.abs(t-a)/np.sqrt(1+g*g); r = r-1.15*np.exp(-(d/.95)**2)+.42*np.exp(-((d-2.3)/.95)**2)
        r = r*(1-(1-SKALA_R)*min(1., t/10))
        G.append([bm.verts.new(B(*S(sx*(t0+t*SKALA_T/1000), math.sin(f+phi0)*q/1000, math.cos(f+phi0)*q/1000))) for f, q in zip(F, r)])
    fs = []
    for i in range(len(T)-1):
        for j in range(N):
            f = bm.faces.new((G[i][j], G[i][(j+1) % N], G[i+1][(j+1) % N], G[i+1][j])); fs.append(f)
            for l, (p, q) in zip(f.loops, ((j, i), (j+1, i), (j+1, i+1), (j, i+1))): l[uv].uv = (p/N, T[q]/PANJANG)
    fs.append(bm.faces.new(G[0])); fs.append(bm.faces.new(G[-1])); bmesh.ops.recalc_face_normals(bm, faces=fs)

