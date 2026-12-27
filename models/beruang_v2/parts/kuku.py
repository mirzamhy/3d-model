"""Cakar: kerucut melengkung berpenampang lonjong, lima per kaki. Cakar depan grizzly jauh lebih panjang daripada yang belakang."""
import numpy as np

import tubuh
from bentuk import P, spline


def balik(F):
    """Balik urutan muka; segitiga tetap ditulis (a, b, c, c)."""
    return np.where((F[:, 2] == F[:, 3])[:, None], F[:, [2, 1, 0, 0]], F[:, ::-1])


def cakar(f, x, r, panjang, lebar, belok):
    """f, x, r = ujung jari. Kembali (V, F) dengan ujung menyentuh hampir ke tanah."""
    n, m = 14, 12
    a, t = P(f - .010, r + .015, x), np.linspace(0, 1, n)
    b, c = P(f + panjang * .52, r + .016, x + belok * .5), P(f + panjang * .97, .0045, x + belok)
    s = spline([a, (a + b) / 2 + P(0, .006, 0), b, (b + c) / 2 + P(.004, .0035, 0), c], n)
    T = np.gradient(s, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    U = np.cross(T, (0, 0, 1.0))
    U /= np.linalg.norm(U, axis=1)[:, None]
    W = np.cross(U, T)
    k = np.interp(t, [0, .25, .6, .85, .96, 1], [1, 1, .74, .38, .16, .03])
    q = np.linspace(0, 2 * np.pi, m, endpoint=False)
    A = s[:, None] + (lebar * k)[:, None, None] * (np.cos(q)[None, :, None] * U[:, None] + 1.45 * np.sin(q)[None, :, None] * W[:, None])
    i = np.arange(n * m).reshape(n, m)
    i = np.hstack([i, i[:, :1]])
    F = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    V = np.vstack([A.reshape(-1, 3), s[-1] + T[-1] * .0008])
    F = np.vstack([F, [(i[-1, j], n * m, i[-1, j + 1], i[-1, j + 1]) for j in range(m)]])
    p = V[F]
    vol = np.einsum("ij,ij->i", p[:, 0], np.cross(p[:, 1], p[:, 2])).sum()
    return V, F if vol > 0 else balik(F)


def semua():
    """Daftar (V, F, kaki) untuk kedua sisi; kaki 0 depan, 1 belakang."""
    L = []
    for kaki, (J, x0, pj, lb) in enumerate(((tubuh.JARI_D, tubuh.SUMBU_D, .076, .0082), (tubuh.JARI_B, tubuh.SUMBU_B, .046, .0072))):
        for dx, f, r in J:
            V, F = cakar(f + r * .55, x0 + dx, r, pj * (.86 + .14 * r / .025), lb * r / .024, dx * .10)
            L += [(V, F, kaki), (V * (-1, 1, 1), balik(F), kaki)]
    return L
