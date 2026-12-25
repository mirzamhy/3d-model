"""
Headscarves as cloth over the measured mannequin (numpy + scipy; no bpy).

Two pieces, as they are seen: the hood, stretched over the convex hull of the head with an opening for the face, and the drape,
one sheet from the wrap round the neck over the shoulders down to the hem. The drape is found per direction round the neck: cloth
that lies on a body spans every hollow, so its section is the upper hull of the body's section, and past the widest point it hangs straight down.
Folds are added on top, always outwards, so that the cloth never dips into the skin.
Axes: metres, x = the body's left, y = back, z = up. Direction phi: 0 = front, 90 = the body's left, 180 = back. Heights are given below the top of the head.
"""

import os
import sys
import tempfile
import zlib

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from scipy.spatial import ConvexHull, cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "rambut"), os.path.join(HERE, "..")]
from helai import smooth, unit

RAD = np.pi / 180
AXIS = -0.012  # y of the axis through the bottom of the neck


def around(table, phi):
    """Values given at a few directions (degrees), filled in smoothly all the way round."""
    a, v = np.array(sorted(table), float).T
    f = PchipInterpolator(np.concatenate([a - 360, a, a + 360]), np.tile(v, 3))
    return f((np.asarray(phi) + 180) % 360 - 180)


def noise(rng, shape, size, wrap=0):
    """Smooth irregularity with spread 1; size = correlation in grid steps per axis; wrap = the axis that closes on itself."""
    n = gaussian_filter(rng.normal(0, 1, shape), size, mode=["wrap" if i == wrap else "nearest" for i in range(2)])
    return n / n.std()


def pleats(t, seed, sharp=1.5):
    """Height 0..1 of folds along t, about one per unit, each with its own width and strength: round on top, narrow in the valley."""
    own = np.random.default_rng(seed).uniform(0.12, 1.0, 512)
    t = t + 0.33 * np.sin(1.73 * t + seed) + 0.45 * np.sin(0.61 * t + 2.1 * seed)
    i = np.floor(t).astype(int)
    f = t - i
    k = lambda j: own[j % 512]
    return (k(i) * (1 - smooth(f)) + k(i + 1) * smooth(f)) * (1 - np.abs(2 * f - 1) ** sharp)


def grid(P, close=True, flip=False):
    """Triangles and smooth normals of a net of points (n, m, 3), closed in the first direction."""
    n, m = P.shape[:2]
    k = np.arange(n * m).reshape(n, m)
    a = k if close else k[:-1]
    b = np.roll(k, -1, 0) if close else k[1:]
    q = np.stack([a[:, :-1], b[:, :-1], b[:, 1:], a[:, 1:]], -1).reshape(-1, 4)
    F = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    return F[:, ::-1] if flip else F


def normals(V, F):
    n = np.zeros_like(V)
    g = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for i in range(3):
        np.add.at(n, F[:, i], g)
    return unit(n)


class Body:
    def __init__(self, head):
        self.head, self.top = head, head.top
        self.S = head.S
        self.neck = self.ring()

    def lift(self, P, need):
        """Moves points outwards until they are `need` away from the skin."""
        X = P.reshape(-1, 3)
        need = np.broadcast_to(need, P.shape[:-1]).ravel()
        for _ in range(3):
            g, away = self.head.gap(X)
            X = X + away * np.maximum(need - g, 0)[:, None]
        return X.reshape(P.shape)

    def ring(self):
        """Outline of the neck by direction, every 2 mm from 0.16 to 0.29 m below the top: radius from the axis. In front the neck, not the chin."""
        z = np.arange(0.16, 0.291, 0.002)
        phi = np.arange(-180, 180, 2.0)
        R = np.zeros((len(phi), len(z)))
        r, a, h = np.hypot(self.S[:, 0], self.S[:, 1] - AXIS), np.arctan2(self.S[:, 0], -(self.S[:, 1] - AXIS)) / RAD, self.top - self.S[:, 2]
        for j, q in enumerate(z):
            m = np.abs(h - q) < 0.003
            X = np.stack([a[m], r[m]], 1)
            for i, p in enumerate(phi):
                near = np.abs((X[:, 0] - p + 180) % 360 - 180) < 5
                R[i, j] = X[near, 1].max() if near.any() else np.nan
        front = np.abs(phi) < 70
        low = np.argmin(np.abs(z - 0.246))
        R[front] = np.where(z[None] < 0.246, R[front][:, low:low + 1], R[front])
        for j in range(len(z)):
            bad = np.isnan(R[:, j])
            R[bad, j] = np.interp(phi[bad], phi[~bad], R[~bad, j], period=360)
        R = gaussian_filter(R, (3, 3), mode=("wrap", "nearest"))
        return phi, z, R

    def around_neck(self, phi, z):
        a, h, R = self.neck
        i = (np.asarray(phi) + 180) / 2 % len(a)
        i0, f = i.astype(int) % len(a), i - np.floor(i)
        j = np.clip((z - h[0]) / 0.002, 0, len(h) - 1.001)
        j0, g = j.astype(int), j - np.floor(j)
        i1 = (i0 + 1) % len(a)
        return (R[i0, j0] * (1 - f) + R[i1, j0] * f) * (1 - g) + (R[i0, j0 + 1] * (1 - f) + R[i1, j0 + 1] * f) * g

    def sections(self, phi, rim, bulk, base, long, step):
        """Curves of cloth from the upper rim round the neck outwards: (directions, places along the cloth, 3)."""
        S = self.S[self.top - self.S[:, 2] > 0.235]
        out = []
        for p, z0, b in zip(phi, rim, bulk):
            way = np.array((np.sin(p * RAD), -np.cos(p * RAD)))
            Q = S[:, :2] - (0, AXIS)
            r, off = Q @ way, np.abs(Q @ (way[1], -way[0]))
            m = (off < 0.007) & (r > 0.03)
            r, z = r[m], S[m, 2]
            h = np.linspace(z0, base, 14)
            t = (h - z0) / (base - z0)
            neck = np.stack([self.around_neck(np.full(14, p), h) + b * (0.72 + 0.28 * np.sin(np.pi * t)), self.top - h], 1)
            a = neck[-1]
            far = (r > a[0] + 0.004) & (z < a[1] + 0.05)
            X = np.stack([r[far], z[far] + 0.006], 1)
            keep, at = [a], a
            while len(X):  # the upper hull from the neck outwards: always the steepest line upwards of all that is still ahead
                slope = (X[:, 1] - at[1]) / (X[:, 0] - at[0])
                i = slope.argmax()
                if slope[i] < -2.2:  # steeper than this it does not lie on anything any more, it hangs
                    break
                at = X[i]
                keep.append(at)
                X = X[X[:, 0] > at[0] + 0.004]
            keep.append(at + (0.004, -1.0))
            line = np.concatenate([neck[:-1], np.array(keep)])
            s = np.append(0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1)))
            q = np.arange(0, long + step / 2, step)
            out.append(np.stack([np.interp(q, s, line[:, k]) for k in (0, 1)], 1))
        R = gaussian_filter1d(np.array(out), 1.5, axis=1, mode="nearest")
        return R

    def drape(self, rim, bulk, base, long, count=180, step=0.010, gap=0.006):
        """The cloth without folds: positions (count, places, 3) on a net of directions and lengths along the cloth."""
        phi = np.arange(count) * 360 / count - 180
        key = zlib.crc32(repr((rim, bulk, base, long, count, step, gap, 1)).encode() + self.head.file.V.tobytes())
        store = os.path.join(tempfile.gettempdir(), "manekin", "kain_%08x.npy" % key)
        if os.path.exists(store):
            return phi, np.load(store)
        R = self.sections(phi, around(rim, phi), around(bulk, phi), base, long, step)
        way = np.stack([np.sin(phi * RAD), -np.cos(phi * RAD)], 1)
        place = lambda R: np.concatenate([way[:, None] * R[..., :1] + (0, AXIS), R[..., 1:]], -1)
        free = smooth((np.arange(R.shape[1]) * step - 0.05) / 0.10)[None, :, None]
        for width in (7, 5, 3):
            R = R + free * (gaussian_filter1d(R, width, axis=0, mode="wrap") - R) + (1 - free) * (gaussian_filter1d(R, 1.5, axis=0, mode="wrap") - R)
            P = self.lift(place(R), gap)
            R = np.stack([((P[..., :2] - (0, AXIS)) * way[:, None]).sum(-1), P[..., 2]], -1)
        P = place(R)
        for _ in range(4):  # evens out what the skin has pushed up
            Q = gaussian_filter(P, (1.2, 1.2, 0), mode=("wrap", "nearest", "nearest"))
            P = self.lift(np.where(free > 0.02, Q, P), gap)
        os.makedirs(os.path.dirname(store), exist_ok=True)
        np.save(store, P)
        return phi, P


def lookup(P, i, j):
    """Values of the closed net P at places (i, j) between its points."""
    n, m = P.shape[:2]
    i, j = np.asarray(i) % n, np.clip(j, 0, m - 1.001)
    a, b = i.astype(int) % n, j.astype(int)
    f, g = (i - np.floor(i))[..., None], (j - b)[..., None]
    c = (a + 1) % n
    return (P[a, b] * (1 - f) + P[c, b] * f) * (1 - g) + (P[a, b + 1] * (1 - f) + P[c, b + 1] * f) * g


class Hood:
    """Cloth stretched over the head: rays from the middle of the head to the convex hull of everything it has to go round."""

    # edge of the opening seen from the front: half width and height below the top. Width against height as in the first photo (71 mm half width for 170 mm of face)
    EDGE = ((0, 0.040), (0.026, 0.043), (0.048, 0.056), (0.063, 0.082), (0.068, 0.112), (0.065, 0.145), (0.055, 0.176), (0.039, 0.206), (0.020, 0.225), (0, 0.230))

    def __init__(self, body, bulk, back=0.020, wide=0.004):
        self.body, head = body, body.head
        self.c = head.c + (0, 0.010, -0.010)
        V = body.S
        z = body.top - V[:, 2]
        face = (np.arctan2(np.abs(V[:, 0]), -(V[:, 1] - head.c[1])) / RAD < 52) & (z > 0.050) & (z < 0.250)
        X = V[(z < 0.215) & ~face]
        X = X + unit((X - self.c) * (1, 1, 0.6)) * wide
        bun = [np.array((x, V[z < 0.15, 1].max() + back - 0.006 * abs(k), body.top - h)) for h in (0.095, 0.125) for k, x in ((-1, -0.030), (0, 0), (1, 0.030))]  # room of the hair under the cloth
        phi = np.arange(-180, 180, 10.0)
        low = np.minimum(body.around_neck(phi, np.full(36, 0.240)), 0.075) + around(bulk, phi) - 0.009  # there it disappears in the wrap round the neck
        ring = np.stack([low * np.sin(phi * RAD), AXIS - 0.008 - low * np.cos(phi * RAD), np.full(36, body.top - 0.262)], 1)
        X = X[np.unique((X / 0.004).round().astype(int), axis=0, return_index=True)[1]]  # 4 mm is close enough: the cloth is smoothed afterwards
        h = ConvexHull(np.concatenate([X, bun, ring]))
        self.eq = np.unique(h.equations.round(9), axis=0)

    def ray(self, d):
        far, out = -(self.eq[:, 3] + self.eq[:, :3] @ self.c), []
        for q in np.array_split(d.reshape(-1, 3).astype(np.float32), max(d.size // 6000, 1)):
            up = q @ self.eq[:, :3].T.astype(np.float32)
            out.append((up / far).max(1))
        return 1 / np.concatenate(out).reshape(d.shape[:-1]).astype(float)

    def edge(self, n):
        """Directions from the middle of the head to the edge of the opening, u = 0 at the forehead, then over the body's left."""
        x, z = np.array(self.EDGE).T
        t = np.append(0, np.cumsum(np.hypot(np.diff(x), np.diff(z))))
        q = np.linspace(0, 1, n, endpoint=False)
        half = np.where(q < 0.5, q, 1 - q) * 2 * t[-1]
        fx, fz = CubicSpline(t, x, bc_type=((1, 1.0), (1, -1.0))), CubicSpline(t, z, bc_type=((1, 0.0), (1, 0.0)))
        X, Z = fx(half) * np.where(q < 0.5, 1, -1), self.body.top - fz(half)
        S = self.body.S[self.body.S[:, 1] < self.c[1]]
        _, i = cKDTree(S[:, [0, 2]]).query(np.stack([X, Z], 1), k=30)
        Y = np.sort(S[i, 1], 1)[:, :6].mean(1)
        Y = np.maximum(gaussian_filter1d(Y, n / 28, mode="wrap"), -1)
        return np.stack([X, Y, Z], 1)

    def net(self, n, m, back, gap, near=0.0025):
        """Points (n, m, 3) from the edge to the back of the head. back: how far behind the edge of the opening this layer begins (metres, per u); gap: distance outside the hull."""
        E = self.edge(n)
        d0, pole = unit(E - self.c), unit(np.array((0, 1.0, -0.18)))
        w = np.arccos(np.clip(d0 @ pole, -1, 1))
        v0 = back / (0.105 * w)
        v = v0[:, None] + (1 - v0[:, None]) * np.linspace(0, 1, m)[None] ** 1.15 * 0.995
        d = (np.sin((1 - v) * w[:, None])[..., None] * d0[:, None] + np.sin(v * w[:, None])[..., None] * pole) / np.sin(w)[:, None, None]
        r = self.ray(d) + gap
        r = gaussian_filter(r, (n / 26, m / 13), mode=("wrap", "nearest"))
        s = v * 0.105 * w[:, None]  # metres from the edge of the opening
        skin = np.linalg.norm(E - self.c, axis=1)[:, None] + near + 0.4 * gap
        lay = smooth(s / 0.030)
        r = skin * (1 - lay) + np.maximum(r, skin * (1 - smooth(s / 0.05))) * lay
        P = self.body.lift(self.c + d * r[..., None], near + 0.6 * gap)
        P[:, -1] = P[:, -1].mean(0)  # closed at the back of the head
        return P, s, d
