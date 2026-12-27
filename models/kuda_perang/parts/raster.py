"""Raster UV: untuk tiap teksel, segitiga dan koordinat barisentriknya. Dipakai semua pemanggang tekstur."""
import numpy as np
from scipy import ndimage


def raster(uv, tri, res):
    """uv per loop, tri = indeks loop. Mengembalikan (baris, kolom, segitiga, bary)."""
    p = uv[tri] * res - .5
    lo = np.clip(np.floor(p.min(1)).astype(int), 0, res - 1)
    hi = np.clip(np.ceil(p.max(1)).astype(int), 0, res - 1)
    ukuran = hi - lo + 1
    R, C, T, B = [], [], [], []
    # segitiga dikelompokkan menurut besar kotaknya supaya bisa dihitung sekaligus
    besar = ukuran.max(1)
    for a, b in ((1, 4), (5, 8), (9, 16), (17, 32), (33, 64), (65, 128), (129, 256), (257, 4096)):
        idx = np.nonzero((besar >= a) & (besar <= b))[0]
        if not len(idx):
            continue
        b = min(b, besar[idx].max())
        g = np.stack(np.meshgrid(np.arange(b), np.arange(b), indexing="ij"), -1).reshape(-1, 2)
        for s in range(0, len(idx), max(1, 4000000 // len(g))):
            i = idx[s:s + max(1, 4000000 // len(g))]
            q = lo[i][:, None] + g[None]
            P = p[i]
            d = (P[:, 1, 0] - P[:, 0, 0]) * (P[:, 2, 1] - P[:, 0, 1]) - (P[:, 2, 0] - P[:, 0, 0]) * (P[:, 1, 1] - P[:, 0, 1])
            d = np.where(np.abs(d) < 1e-12, 1e-12, d)[:, None]
            x, y = q[..., 0] - P[:, None, 0, 0], q[..., 1] - P[:, None, 0, 1]
            v = (x * (P[:, 2, 1] - P[:, 0, 1])[:, None] - y * (P[:, 2, 0] - P[:, 0, 0])[:, None]) / d
            w = (y * (P[:, 1, 0] - P[:, 0, 0])[:, None] - x * (P[:, 1, 1] - P[:, 0, 1])[:, None]) / d
            m = (v >= -.02) & (w >= -.02) & (v + w <= 1.02) & (q <= hi[i][:, None]).all(-1)
            t, k = np.nonzero(m)
            C.append(q[t, k, 0]); R.append(q[t, k, 1]); T.append(i[t]); B.append(np.stack([1 - v[t, k] - w[t, k], v[t, k], w[t, k]], 1).astype(np.float32))
    R, C, T, B = map(np.concatenate, (R, C, T, B))
    _, u = np.unique(R.astype(np.int64) * res + C, return_index=True)
    return R[u], C[u], T[u], B[u]


def ambil(A, tri, T, B):
    return (A[tri[T]] * B[..., None]).sum(1)


def isi(img, ada):
    """Rembeskan warna tepi pulau ke luar supaya mipmap tidak bocor."""
    i = ndimage.distance_transform_edt(~ada, return_distances=False, return_indices=True)
    return img[tuple(i)]


def _acak(i, seed):
    h = (i[..., 0].astype(np.uint32) * np.uint32(374761393) + i[..., 1].astype(np.uint32) * np.uint32(668265263)
         + i[..., 2].astype(np.uint32) * np.uint32(2147483647 // 3) + np.uint32(seed * 1274126177 % 4294967291))
    h = (h ^ (h >> np.uint32(13))) * np.uint32(1274126177)
    return ((h ^ (h >> np.uint32(16))) & np.uint32(0xffffff)).astype(np.float32) / 16777215.0


def derau(p, seed=0):
    """Value noise halus 3D, hasil 0..1."""
    p = p.astype(np.float32)
    f = np.floor(p)
    i, t = f.astype(np.int32), p - f
    t = t * t * (3 - 2 * t)
    out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (t[..., 0] if a else 1 - t[..., 0]) * (t[..., 1] if b else 1 - t[..., 1]) * (t[..., 2] if c else 1 - t[..., 2])
                out = out + w * _acak(i + np.array((a, b, c), np.int32), seed)
    return out


def fbm(p, okt=4, seed=0):
    s, a, n = 0, .5, 0
    for k in range(okt):
        s = s + a * derau(p * 2 ** k, seed + k)
        n += a
        a *= .5
    return s / n
