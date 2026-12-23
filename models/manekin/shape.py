"""
Surface of the plain mannequin, derived from the reference body (needs scipy; run after reference.py).

The reference mesh becomes a signed distance grid. Muscles are softened, the toes grow together, and the head is
replaced by an egg: the best smooth fit through the measured skull, without nose, ears or eye sockets.

    python shape.py [pria|wanita]      writes shape_<gender>.npz, which bodies.py reads
"""

import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter, label
from scipy.sparse import coo_matrix, identity, vstack
from scipy.spatial import ConvexHull, cKDTree

from field import smin, unit
from quads import Topology

HERE = os.path.dirname(os.path.abspath(__file__))
BAND = 0.045       # distances are only needed this close to the skin
EGG_DEGREE = 3
CLOSE_TOES = 0.013
TOE_LOOP = 13312    # a vertex on the edge loop around the ball of the left foot


# --- a smooth surface through the reference vertices --------------------------------------------------

def catmull_clark(F, n):
    """One subdivision step as a sparse matrix (new points = M @ points) plus the new quads."""
    m = len(F)
    e = np.sort(np.concatenate([F[:, [k, (k + 1) % 4]] for k in range(4)]), axis=1)
    e, inv = np.unique(e, axis=0, return_inverse=True)
    inv = inv.reshape(4, m).T
    k = len(e)
    mat = lambda r, c, v, shape: coo_matrix((np.broadcast_to(v, len(r)).astype(float), (r, c)), shape=shape).tocsr()
    face = mat(np.repeat(np.arange(m), 4), F.ravel(), 0.25, (m, n))
    mid = mat(np.tile(np.arange(k), 2), e.T.ravel(), 0.5, (k, n))
    edge = 0.5 * mid + 0.25 * mat(inv.ravel(), np.repeat(np.arange(m), 4), 1.0, (k, m)) @ face
    val = np.bincount(F.ravel(), minlength=n).astype(float)
    D = mat(np.arange(n), np.arange(n), 1 / val, (n, n))
    Q = D @ mat(F.ravel(), np.repeat(np.arange(m), 4), 1.0, (n, m)) @ face
    R = D @ mat(e.T.ravel(), np.tile(np.arange(k), 2), 1.0, (n, k)) @ mid
    vert = D @ (Q + 2 * R + mat(np.arange(n), np.arange(n), val - 3, (n, n)))
    E, C = n + inv, n + k + np.arange(m)
    quads = np.concatenate([np.stack([F[:, i], E[:, i], C, E[:, i - 1]], axis=1) for i in range(4)])
    return vstack([vert, edge, face]).tocsr(), quads


def through(V, F, levels):
    """Subdivide so that the smooth result passes through the given points instead of shrinking away from them."""
    M, Q = identity(len(V), format="csr"), F
    for _ in range(levels):
        S, Q = catmull_clark(Q, M.shape[0])
        M = S @ M
    P = V.copy()
    for _ in range(12):
        P += V - M[:len(V)] @ P
    return M @ P, Q, P


def normals(V, F):
    n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
    N = np.zeros_like(V)
    for k in range(4):
        np.add.at(N, F[:, k], n)
    return N / np.linalg.norm(N, axis=1)[:, None]


# --- signed distances ---------------------------------------------------------------------------------

class Box:
    def __init__(self, lo, hi, step):
        self.lo, self.step = np.asarray(lo, float), step
        self.shape = tuple(int(np.ceil((b - a) / step)) + 1 for a, b in zip(lo, hi))

    def points(self):
        g = np.meshgrid(*(a + self.step * np.arange(n) for a, n in zip(self.lo, self.shape)), indexing="ij")
        return np.stack([q.ravel() for q in g], axis=1)


def distance(box, V, N):
    """Signed distance on the grid from a dense cloud of surface points with normals."""
    p = box.points()
    d, i = cKDTree(V).query(p, distance_upper_bound=BAND, workers=8)
    near = np.isfinite(d)
    out = np.full(len(p), BAND)
    q = p[near] - V[i[near]]
    h = (q * N[i[near]]).sum(1)
    # Close to the skin the tangent plane is more exact than the distance to the nearest sample.
    w = np.clip((d[near] - 0.002) / 0.002, 0, 1)
    out[near] = np.where(h < 0, -1, 1) * (d[near] * w + np.abs(h) * (1 - w))
    # Whatever is out of reach and not connected to the outside is the inside
    far, _ = label(~near.reshape(box.shape))
    # (the low x side is left out: there the box cuts through the trunk).
    rim = np.unique(np.concatenate([far[-1].ravel(), far[:, 0].ravel(), far[:, -1].ravel(), far[:, :, -1].ravel()]))
    out[(far.ravel() > 0) & ~np.isin(far.ravel(), rim[rim > 0])] = -BAND
    return out.reshape(box.shape)


def winding(p, A, B, C):
    """How often the closed triangle surface wraps around each point (0 = outside)."""
    w = np.zeros(len(p))
    for i in range(0, len(p), 2000):
        a, b, c = (t[None] - p[i:i + 2000, None] for t in (A, B, C))
        la, lb, lc = (np.sqrt((v * v).sum(2)) for v in (a, b, c))
        num = (a * np.cross(b, c)).sum(2)
        den = la * lb * lc + (a * b).sum(2) * lc + (b * c).sum(2) * la + (c * a).sum(2) * lb
        w[i:i + 2000] = np.arctan2(num, den).sum(1) / (2 * np.pi)
    return w


def fix_toes(d, box, V, F, feet):
    """Neighbouring toes overlap a little, so there the nearest normal can call the inside outside. Decide by winding number."""
    topo = Topology(F)
    loop = next(L for L in (topo.loop(TOE_LOOP, b) for b in topo.nb[TOE_LOOP]) if L and len(L) == 32 and np.ptp(V[L][:, 1]) < 0.05)
    tip = feet[np.argmin(V[feet, 1])]
    Q = F[sorted(topo.beyond(loop, int(tip)))]
    T = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    A, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    a, b = V[loop], V[loop[1:] + loop[:1]]
    m = np.broadcast_to(V[loop].mean(0), a.shape)
    directed = {(int(q[k]), int(q[(k + 1) % 4])) for q in Q for k in range(4)}
    if (loop[0], loop[1]) in directed:
        a, b = b, a
    A, B, C = np.concatenate([A, a]), np.concatenate([B, b]), np.concatenate([C, m])
    p = box.points()
    i = np.nonzero((d.ravel() > 0) & (p > V[Q].min((0, 1))).all(1) & (p < V[Q].max((0, 1))).all(1))[0]
    i = i[winding(p[i], A, B, C) > 0.5]
    out = d.ravel().copy()
    out[i] *= -1
    return out.reshape(d.shape)


def soften(d, box, sigma):
    """Gaussian blur that keeps limb thickness (second pass gives back what the first one shaved off)."""
    s = sigma / box.step
    a = gaussian_filter(d, s, mode="nearest")
    return 2 * a - gaussian_filter(a, s, mode="nearest")


def close_gaps(d, box, r):
    """Fill gaps narrower than 2 r: grow the shape by r, then shrink it again."""
    p = box.points()
    g = np.stack(np.gradient(d, box.step), axis=-1).reshape(-1, 3)
    f = d.ravel() - r
    m = (np.abs(f) < 1.2 * box.step) & (np.linalg.norm(g, axis=1) > 0.5)
    skin = p[m] - f[m][:, None] * g[m] / (g[m] ** 2).sum(1)[:, None]
    t, _ = cKDTree(skin).query(p, distance_upper_bound=BAND, workers=8)
    t = np.where(np.isfinite(t), t, BAND)
    return np.where(f < 0, r - t, np.maximum(d.ravel(), r)).reshape(box.shape)


# --- egg head -----------------------------------------------------------------------------------------

EXPONENTS = [(a, b, c) for a in range(0, 9, 2) for b in range(9) for c in range(9)]


def basis(d, degree):
    return np.stack([d[:, 0] ** a * d[:, 1] ** b * d[:, 2] ** c for a, b, c in EXPONENTS if a + b + c in (degree, degree - 1)], axis=1)


def egg(V, N, area, part, J):
    """Radius as a smooth function of direction, fitted to the skull and the face without nose, ears and sockets."""
    top = V[:, 2].max()
    H = top - J["chin"][2]
    c = np.array((0, 0.5 * (V[part == "skull"][:, 1].min() + V[part == "skull"][:, 1].max()), J["chin"][2] + 0.53 * H))
    q = V - c
    r = np.linalg.norm(q, axis=1)
    d = q / r[:, None]
    t = (V[:, 2] - J["chin"][2]) / H
    face = np.isin(part, ("skull", "head")) & ((d * N).sum(1) > 0.55) & (t > -0.02)
    face &= ~((np.abs(V[:, 0]) < 0.026) & (V[:, 1] < c[1]) & (t > 0.14) & (t < 0.50))  # nose and lips
    face &= ~((np.abs(V[:, 0]) > 0.012) & (np.abs(V[:, 0]) < 0.052) & (V[:, 1] < c[1]) & (t > 0.38) & (t < 0.53))  # eye sockets
    near = cKDTree(d).query_ball_point(d[face], 0.07)  # leave out the pockets behind the lips and eyelids
    face[np.nonzero(face)[0][[r[i] < r[n].max() - 0.010 for i, n in zip(np.nonzero(face)[0], near)]]] = False
    # The convex hull bridges what was left out, so the egg has no dents; sample it evenly and fit.
    hull = ConvexHull(V[face])
    tri = V[face][hull.simplices]
    size = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2
    rng = np.random.default_rng(1)
    pick = rng.choice(len(tri), 6000, p=size / size.sum())
    s, t = np.sqrt(rng.random(6000)), rng.random(6000)
    h = (1 - s)[:, None] * tri[pick, 0] + (s * (1 - t))[:, None] * tri[pick, 1] + (s * t)[:, None] * tri[pick, 2]
    h = np.concatenate([h, h * (-1, 1, 1)]) - c
    rh = np.linalg.norm(h, axis=1)
    A = np.concatenate([basis(h / rh[:, None], EGG_DEGREE), 80 * basis(np.array([(0, 0, 1.0)]), EGG_DEGREE)])  # the crown keeps the measured stature
    b = np.append(rh, 80 * (top - c[2]))
    coef = np.linalg.lstsq(np.concatenate([A, 1e-3 * np.eye(A.shape[1])]), np.concatenate([b, np.zeros(A.shape[1])]), rcond=None)[0]
    miss = basis(d[face], EGG_DEGREE) @ coef - r[face]
    print("  egg: centre %s, off the skull by %.1f mm rms, %.1f mm worst" % (c.round(4), 1e3 * np.sqrt(np.average(miss ** 2, weights=area[face])), 1e3 * np.abs(miss).max()))

    def dist(p):
        q = p - c
        s = np.linalg.norm(q, axis=1) + 1e-9
        u = q / s[:, None]
        rad = basis(u, EGG_DEGREE) @ coef
        e, g = 1e-3, np.zeros(len(p))
        for w in np.eye(3):
            v = u + e * w
            g += ((basis(v / np.linalg.norm(v, axis=1)[:, None], EGG_DEGREE) @ coef - rad) / e) ** 2
        return (s - rad) / np.sqrt(1 + g / rad ** 2)
    return dist


def build(gender):
    ref = np.load(os.path.join(HERE, f"reference_{gender}.npz"))
    V, F, part = ref["V"], ref["F"], ref["part"]
    J = dict(zip(ref["joints"].tolist(), ref["J"]))
    k = V[:, 2].max() / 1.78
    D, Q, _ = through(V, F, 2)
    N = normals(D, Q)
    left = D[:, 0] > -0.06
    D, N = D[left], N[left]
    out = {}

    def store(name, box, d):
        out[name] = np.round(np.clip(d, -BAND, BAND) / BAND * 32000).astype(np.int16)
        out[name + "_box"] = np.append(box.lo, box.step)

    # Trunk and limbs
    box = Box((-0.03, V[:, 1].min() - 0.03, -0.03), (V[:, 0].max() + 0.03, V[:, 1].max() + 0.03, V[:, 2].max() + 0.03), 0.005)
    d = soften(distance(box, D, N), box, 0.0075 * k)
    n0 = np.linalg.norm(np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]), axis=1) / 2
    area = np.zeros(len(V))
    for i in range(4):
        np.add.at(area, F[:, i], n0 / 4)
    head = egg(V, normals(V, F), area, part, J)
    p = box.points()
    m = p[:, 2] > J["neck"][2] - 0.10
    # The neck keeps its measured nape right up to the skull; jaw and ears make way for the egg.
    a, b = np.array((J["chin"][1], J["chin"][2] - 0.030 * k)), np.array((0.030 * k, J["chin"][2] + 0.098 * k))
    up = unit(np.array((0, -(b - a)[1], (b - a)[0])))
    body = d.ravel()
    cut = -smin(-body[m], -((p[m] - (0, a[0], a[1])) @ up), 0.012 * k)
    body[m] = smin(cut, np.clip(head(p[m]), -BAND, BAND), 0.036 * k)
    body = body.reshape(box.shape)
    z = box.lo[2] + box.step * np.arange(box.shape[2])
    w = np.clip((z - J["neck"][2] + 0.08 * k) / (0.06 * k), 0, 1)  # one more pass where the egg meets the neck
    body += (soften(body, box, 0.011 * k) - body) * (w * w * (3 - 2 * w))
    crotch = V[(np.abs(V[:, 0]) < 1e-6) & (V[:, 2] > 0.35 * V[:, 2].max()), 2].min()
    low = np.abs(z - crotch) < 0.075  # fill the pocket between the thighs
    small = Box((box.lo[0], box.lo[1], z[low][0]), (0.10, box.lo[1] + box.step * (box.shape[1] - 1), z[low][-1]), box.step)
    part_ = body[:small.shape[0], :, low]
    small.shape = part_.shape
    filled = soften(close_gaps(part_, small, 0.016 * k), small, 0.007 * k)
    g = [np.clip(m / 0.015, 0, 1) for m in ((0.085 - (box.lo[0] + box.step * np.arange(small.shape[0]))), 0.070 - np.abs(z[low] - crotch))]
    body[:small.shape[0], :, low] += (filled - part_) * g[0][:, None, None] * g[1][None, None, :]
    store("body", box, body)

    # Hands need a finer grid, feet get their toes joined
    hand = V[(part == "hand") & (V[:, 0] > 0)]
    box = Box(hand.min(0) - 0.016, hand.max(0) + 0.016, 0.0016)
    store("hand", box, soften(distance(box, D, N), box, 0.0016))
    foot = V[(part == "foot") & (V[:, 0] > 0)]
    box = Box(foot.min(0) - 0.016, foot.max(0) + 0.016, 0.0025)
    d = fix_toes(distance(box, D, N), box, V, F, np.nonzero((part == "foot") & (V[:, 0] > 0))[0])
    store("foot", box, soften(close_gaps(d, box, CLOSE_TOES * k), box, 0.0055 * k))
    np.savez_compressed(os.path.join(HERE, f"shape_{gender}.npz"), **out)
    print(" ", gender, {n: a.shape for n, a in out.items() if a.ndim == 3}, "%.1f MB" % (os.path.getsize(os.path.join(HERE, f"shape_{gender}.npz")) / 1e6))


if __name__ == "__main__":
    for g in sys.argv[1:] or ("pria", "wanita"):
        build(g)
