"""Gigi: taring besar, gigi seri, dan geraham. Ditulis pada koordinat kepala; gigi bawah ikut rahang."""
import numpy as np

import tubuh
from kuku import balik


def kerucut(T, s, v, x, tinggi, r, arah, condong=0.0, luar=0.0, pipih=1.0, n=9, m=10):
    """Gigi dari pangkal (s, v, x) ke arah v; condong = geser s di ujung, luar = geser x di ujung."""
    t = np.linspace(0, 1, n)
    k = np.sqrt(np.clip(1 - t ** 1.7, 0, 1)) * .97 + .03
    q = np.linspace(0, 2 * np.pi, m, endpoint=False)
    V = []
    for a, b in zip(t, k):
        for w in q:
            V.append(tubuh.P(*T(s + condong * a * a + r * b * np.cos(w), v + arah * tinggi * a, x + luar * a + r * pipih * b * np.sin(w))))
    V.append(tubuh.P(*T(s + condong, v + arah * tinggi * 1.004, x + luar)))
    V = np.array(V)
    i = np.arange(n * m).reshape(n, m)
    i = np.hstack([i, i[:, :1]])
    F = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    F = np.vstack([F, [(i[-1, j], n * m, i[-1, j + 1], i[-1, j + 1]) for j in range(m)]])
    p = V[F] - V.mean(0)
    vol = np.einsum("ij,ij->i", p[:, 0], np.cross(p[:, 1], p[:, 2])).sum()
    return V, F if vol > 0 else balik(F)


def semua():
    """Daftar (V, F, rahang) kedua sisi; rahang 0 atas, 1 bawah."""
    K, J, b = tubuh.K, tubuh.J, tubuh.bibir
    L = []
    def taruh(T, *a, **k):
        V, F = kerucut(T, *a, **k)
        r = int(T is J)
        L.extend([(V, F, r), (V * (-1, 1, 1), balik(F), r)])
    # atas: taring menggantung keluar bibir
    taruh(K, .044, b(.044) + .012, .0355, .043, .0076, -1, condong=.009, luar=.003)
    for x, s, h, r in ((.0046, .0150, .0165, .0042), (.0135, .0165, .0170, .0043), (.0225, .0205, .0205, .0048)):
        taruh(K, s, b(s) + .009, x, h, r, -1, condong=.002, pipih=1.0)
    for s, h, r in ((.072, .014, .0050), (.087, .018, .0072), (.103, .017, .0078)):
        taruh(K, s, b(s) + .010, .0385 + (s - .066) * .10, h, r, -1, pipih=.62)
    # bawah: taring di depan taring atas
    taruh(J, .0235, b(.024) - .014, .0275, .036, .0066, 1, condong=.004, luar=.004)
    for x, s, h, r in ((.0038, .0172, .0135, .0035), (.0112, .0182, .0135, .0036), (.0180, .0200, .0125, .0036)):
        taruh(J, s, b(s) - .012, x, h, r, 1, condong=.001)
    for s, h, r in ((.070, .014, .0048), (.088, .017, .0070), (.108, .015, .0076)):
        taruh(J, s, b(s) - .012, .0350 + (s - .070) * .10, h, r, 1, pipih=.60)
    return L
