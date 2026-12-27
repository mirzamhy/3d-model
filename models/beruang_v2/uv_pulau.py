"""UV cepat: muka dikelompokkan menurut 14 arah, dihaluskan, diproyeksikan, lalu disusun di rak. python uv_pulau.py data/kulit.npz data/uv.npy
Pulau di muka dan jari diperbesar karena badan tertutup bulu."""
import sys, time
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
t0 = time.time()
d = np.load(sys.argv[1])
V, F = d["V"], d["F"]
n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
seg = F[:, 2] == F[:, 3]
n[seg] = np.cross(V[F[seg, 1]] - V[F[seg, 0]], V[F[seg, 2]] - V[F[seg, 0]])
n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
A = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if abs(x) + abs(y) + abs(z) in (1, 3)], float)
A /= np.linalg.norm(A, axis=1)[:, None]
# tetangga lewat tepi bersama
e = np.concatenate([np.c_[F[:, [k, (k + 1) % 4]], np.arange(len(F))] for k in range(4)])
e = e[e[:, 0] != e[:, 1]]
e[:, :2].sort(1)
e = e[np.lexsort((e[:, 1], e[:, 0]))]
s = (e[1:, :2] == e[:-1, :2]).all(1)
a, b = e[:-1, 2][s], e[1:, 2][s]
dot = n @ A.T
lab = dot.argmax(1)
for _ in range(60):
    suara = np.zeros(dot.shape)
    np.add.at(suara, (a, lab[b]), 1)
    np.add.at(suara, (b, lab[a]), 1)
    baru = (suara * .55 + dot * 1.2 + (dot < .42) * -9).argmax(1)
    if (baru == lab).all():
        break
    lab = baru


def pulau():
    m = lab[a] == lab[b]
    return connected_components(coo_matrix((np.ones(m.sum()), (a[m], b[m])), (len(F),) * 2), directed=False)


for _ in range(25):                                    # telan pulau kecil ke tetangganya
    k, c = pulau()
    kecil = np.bincount(c)[c] < 40
    if not kecil.any():
        break
    suara = np.zeros(dot.shape)
    for p, q in ((a, b), (b, a)):
        m = c[p] != c[q]
        np.add.at(suara, (p[m], lab[q[m]]), 1)
    x = np.zeros((k, len(A)))
    np.add.at(x, c, suara)
    md = np.full((k, len(A)), 9.0)
    np.minimum.at(md, c, dot)
    x[md < .12] = 0
    pil = x.argmax(1)
    ok = x.max(1) > 0
    m = kecil & ok[c]
    if not m.any():
        break
    lab[m] = pil[c[m]]
k, c = pulau()
uv = np.empty((len(F), 4, 2))
kotak = []
for i in range(k):
    f = np.flatnonzero(c == i)
    ax = A[lab[f[0]]]
    u = np.cross(ax, (0, 0, 1.0) if abs(ax[2]) < .9 else (0, 1.0, 0))
    u /= np.linalg.norm(u)
    w = np.cross(ax, u)
    q = V[F[f]] @ np.stack([u, w], 1)
    p = V[F[f]].reshape(-1, 3).mean(0)
    skala = 2.6 if p[1] < -.84 else 1.6 if p[1] < -.62 and p[2] > .4 else 1.4 if p[2] < .12 else .75
    q = (q - q.reshape(-1, 2).min(0)) * skala
    g = q.reshape(-1, 2).max(0)
    if g[1] > g[0]:                                    # putar 90 derajat: rebah
        q = np.stack([g[1] - q[..., 1], q[..., 0]], -1)
        g = g[::-1]
    uv[f] = q
    kotak.append(g)
kotak = np.array(kotak)


def rak(W, jarak):
    """Taruh kotak tertinggi dulu, di posisi paling bawah yang muat (garis langit)."""
    N = 1024
    langit, pos = np.zeros(N), np.zeros((k, 2))
    for i in np.lexsort((-kotak[:, 0], -kotak[:, 1])):
        w = int(np.ceil((kotak[i, 0] + jarak) / W * N))
        if w > N:
            return None, 9e9
        h = np.lib.stride_tricks.sliding_window_view(langit, w).max(1)
        j = h.argmin()
        pos[i] = j / N * W + jarak / 2, h[j] + jarak / 2
        langit[j:j + w] = h[j] + kotak[i, 1] + jarak
    return pos, langit.max()


W = np.sqrt((kotak + .004).prod(1).sum())
W = max(W, kotak[:, 0].max() * 1.02)
while True:
    pos, H = rak(W, W * .0022)
    if H <= W:
        break
    W *= 1.012
uv = (uv + pos[c][:, None]) / W
print(f"pulau {k}, terkecil {np.bincount(c).min()} muka, {time.time()-t0:.0f}s")
np.save(sys.argv[2], np.concatenate([uv[i][:3 if s else 4] for i, s in enumerate(seg)]))
