"""
Dresses the detailed male mannequin as a boxer for the game in ../../../../boxing: gloves, singlet, trunks and boots.

    python buat_petinju.py [out.glb] [hair code, P7]

The body and the hair come from ../rambut/semi_pria_<code>.glb. The body gets the muscles of otot.npz (see otot.py); joints, face and
hair stay as they are, and skin that lies hidden under the kit is left out.
The hands sit inside the gloves, so the finger joints go too. There are no clips: the game moves the joints itself.
The colours of the corner (materials Sarung, Kain, Kain_Gelap) are set by the game, the file holds the red corner.
"""

import json
import os
import struct
import sys

import numpy as np
from scipy import ndimage, sparse
from scipy.spatial import ConvexHull, cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "rambut")]
import berkas  # noqa: F401  (teaches glb about VEC2)
import glb
from glb import C, quaternions
from shape import through

OUT = os.path.join(HERE, "..", "..", "..", "..", "boxing", "apps", "web", "public", "models", "petinju.glb")
PREFIX = "mixamorig:"
linear = lambda h: [((c / 255 + 0.055) / 1.055) ** 2.4 if c > 10 else c / 255 / 12.92 for c in bytes.fromhex(h)] + [1]
# Colours of the earlier boxer (survivor/scripts/build_boxer.py)
KIT = dict(Sarung=("C42026", 0.35), Kain=("B3202A", 0.62), Kain_Gelap=("7E1620", 0.66), Putih=("ECEBE6", 0.6), Sepatu=("1C1C1F", 0.5))
unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def normals(V, F):
    f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    n = np.zeros_like(V)
    for k in range(3):
        np.add.at(n, F[:, k], f)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def compact(m):
    used, F = np.unique(m["F"], return_inverse=True)
    return {k: (F.reshape(-1, 3) if k == "F" else v[used]) for k, v in m.items()}


def take(m, keep):
    return compact(dict(m, F=m["F"][keep]))


def split(m):
    """Every triangle into four."""
    F, n = m["F"], len(m["V"])
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    e, k = np.unique(e, axis=0, return_inverse=True)
    a, b, c = (k.reshape(3, -1) + n)
    out = {q: np.concatenate([v, (v[e[:, 0]] + v[e[:, 1]]) / 2]) for q, v in m.items() if q != "F"}
    out["F"] = np.concatenate([np.stack(t, 1) for t in ((F[:, 0], a, c), (F[:, 1], b, a), (F[:, 2], c, b), (a, b, c))])
    return out


def clip(m, s):
    """The part of the mesh where s > 0, with a clean edge along s = 0."""
    F, n = m["F"], len(m["V"])
    s = np.where(np.abs(s) < 1e-7, 1e-7, s)
    count = (s[F] > 0).sum(1)
    new, pairs = [F[count == 3]], []

    def cut(a, b):
        pairs.append(np.stack([a, b], 1))
        return n + sum(len(p) for p in pairs[:-1]) + np.arange(len(a))

    for c in (1, 2):
        T = F[count == c]
        lone = ((s[T] > 0) == (c == 1)).argmax(1)
        a, b, d = (T[np.arange(len(T)), (lone + k) % 3] for k in range(3))
        p, q = cut(a, b), cut(a, d)
        new += [np.stack([a, p, q], 1)] if c == 1 else [np.stack([p, b, d], 1), np.stack([p, d, q], 1)]
    e = np.concatenate(pairs)
    _, one, back = np.unique(np.sort(e, 1), axis=0, return_index=True, return_inverse=True)
    e, back = e[one], back.ravel()
    t = (s[e[:, 0]] / (s[e[:, 0]] - s[e[:, 1]]))[:, None]
    mix = lambda v: v[e[:, 0]] * (1 - t) + v[e[:, 1]] * t if v.ndim > 1 else v[e[:, 0]] * (1 - t[:, 0]) + v[e[:, 1]] * t[:, 0]
    out = {q: np.concatenate([v, mix(v)]) for q, v in m.items() if q != "F"}
    F = np.concatenate(new)
    back = np.append(back, 0)  # there may be nothing to cut
    out["F"] = np.where(F >= n, n + back[np.maximum(F - n, 0)], F)
    return compact(out)


def around(F, n):
    """Averages over the neighbours."""
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    A = sparse.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr()
    A.data[:] = 1
    return sparse.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A


def drape(m, gap, rounds):
    """Lays cloth over the skin: hollows are bridged, and it never comes closer than the gap."""
    V, A = m["V"], around(m["F"], len(m["V"]))
    N = normals(V, m["F"])
    for _ in range(12):
        N = unit(N + A @ N)
    Q = V + gap[:, None] * N
    for _ in range(rounds):
        Q = Q + 0.6 * (A @ Q - Q)
        near = ((Q - V) * N).sum(1)
        Q += np.maximum(gap - near, 0)[:, None] * N
    for _ in range(3):
        Q = Q + 0.5 * (A @ Q - Q)
    return Q


def thick(m, t):
    """Gives cloth a back and closes its edges."""
    F, n = m["F"], len(m["V"])
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    _, first, count = np.unique(np.sort(e, 1), axis=0, return_index=True, return_counts=True)
    a, b = e[first[count == 1]].T
    rim = np.concatenate([np.stack([b, a, a + 2 * n], 1), np.stack([b, a + 2 * n, b + 2 * n], 1)])
    out = {k: np.concatenate([v, v, v]) for k, v in m.items() if k != "F"}
    out["V"][n:] -= t * np.concatenate([m["N"]] * 2)
    out["N"][n:2 * n] *= -1  # the back; the third set closes the edge and keeps the light of the front
    out["F"] = np.concatenate([F, F[:, ::-1] + n, rim])
    return compact(out)


def nets(field, low, high, h):
    """Surface nets: a closed smooth mesh of field = 0 (negative inside), with normals from the field itself."""
    axes = [np.arange(a, b + h, h) for a, b in zip(low, high)]
    grid = np.stack(np.meshgrid(*axes, indexing="ij"), -1)
    D = field(grid.reshape(-1, 3)).reshape(grid.shape[:3])
    size = np.array(D.shape) - 1
    total, hits = np.zeros((*size, 3)), np.zeros(size)
    corner = np.stack(np.meshgrid(*[np.arange(k) for k in size], indexing="ij"), -1)
    at = lambda o: D[tuple(corner[..., k] + o[k] for k in range(3))]
    for ax in range(3):
        for i in (0, 1):
            for j in (0, 1):
                o = np.insert([i, j], ax, 0)
                p = o + np.eye(3, dtype=int)[ax]
                a, b = at(o), at(p)
                on = (a < 0) != (b < 0)
                t = np.where(on, a / np.where(on, a - b, 1), 0)
                total += np.where(on[..., None], o + t[..., None] * np.eye(3)[ax], 0)
                hits += on
    cells = np.argwhere(hits > 0)
    ids = np.full(size, -1)
    ids[tuple(cells.T)] = np.arange(len(cells))
    V = np.array(low) + h * (cells + total[tuple(cells.T)] / hits[tuple(cells.T)][:, None])
    F = []
    for ax in range(3):
        u, w = (ax + 1) % 3, (ax + 2) % 3
        a, b = np.delete(D, -1, ax), np.delete(D, 0, ax)
        for sign in (1, -1):
            p = np.argwhere((a * sign < 0) & (b * sign >= 0))
            p = p[(p[:, u] > 0) & (p[:, w] > 0) & (p[:, u] < size[u]) & (p[:, w] < size[w])]
            q = [ids[tuple((p - i * np.eye(3, dtype=int)[u] - j * np.eye(3, dtype=int)[w]).T)] for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))]
            q = q if sign > 0 else q[::-1]
            F += [np.stack([q[0], q[1], q[2]], 1), np.stack([q[0], q[2], q[3]], 1)]
    F = np.concatenate(F)

    def slope(P, d=5e-4):
        g = np.stack([(field(P + d * e) - field(P - d * e)) / (2 * d) for e in np.eye(3)], 1)
        return g

    for _ in range(4):
        g = slope(V)
        V = V - np.clip(field(V) / np.maximum((g ** 2).sum(1), 0.05), -h, h)[:, None] * g
    return dict(V=V, N=unit(slope(V)), F=F)


def smin(a, b, k):
    t = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - t) + a * t - k * t * (1 - t)


class Tube:
    """Body around a straight axis; radius given per place along the axis (rows) and per angle (columns). Ends are round, as long as caps says."""

    def __init__(self, o, a, u, w, ts, R, caps=(0.02, 0.02)):
        self.o, self.a, self.u, self.w, self.ts, self.R, self.caps = o, a, u, w, ts, R, caps

    def __call__(self, P):
        q = P - self.o
        t, x, y = q @ self.a, q @ self.u, q @ self.w
        r, n = np.hypot(x, y), self.R.shape[1]
        i = np.interp(t, self.ts, np.arange(len(self.ts)))
        R = ndimage.map_coordinates(np.concatenate([self.R] * 3, 1), [i, (np.arctan2(y, x) / (2 * np.pi) % 1 + 1) * n], order=1, mode="nearest")
        beyond = np.maximum(np.maximum((self.ts[0] - t) / self.caps[0], (t - self.ts[-1]) / self.caps[1]), 0)
        return (np.hypot(beyond, r / R) - 1) * R


def outline(P, o, a, u, w, ts, half, gap, n=96):
    """Radii of the convex outline of the points in slices along an axis."""
    q = P - o
    t, xy = q @ a, np.stack([q @ u, q @ w], 1)
    th = np.arange(n) * 2 * np.pi / n
    ray = np.stack([np.cos(th), np.sin(th)], 1)
    R = []
    for s in ts:
        p = xy[np.abs(t - s) < half]
        h = ConvexHull(p)
        k = ray @ h.equations[:, :2].T
        R.append(np.where(k > 1e-9, -h.equations[:, 2] / np.maximum(k, 1e-9), np.inf).min(1) + gap)
    return np.array(R)


class Dresser:
    def __init__(self, path):
        self.file = f = glb.File(path)
        self.names, self.rest = f.names, dict(zip(f.names, f.rest))
        W = np.zeros((len(f.V), len(f.names)))
        np.add.at(W, (np.arange(len(f.V))[:, None], f.J), f.W)
        self.body = dict(V=f.V, N=f.N, W=W, F=f.F)
        self.muscles()
        self.tree = cKDTree(self.body["V"])
        self.parts = {}  # material -> list of meshes

    def muscles(self):
        """Lays the muscles over the skin."""
        ref = np.load(os.path.join(HERE, "..", "reference_pria.npz"))
        D = np.load(os.path.join(HERE, "otot.npz"))["D"].astype(float)
        P, d = (through(q, ref["F"], 2)[0] for q in (ref["V"], D))
        V, F = self.body["V"], self.body["F"]
        far, i = cKDTree(P).query(V, 6)
        w = 1 / np.maximum(far, 5e-4) ** 2
        d = np.einsum("nk,nkj->nj", w / w.sum(1, keepdims=True), d[i])
        # Points that share a place stay together, so the skin does not open and its shading has no seams
        _, one, same = np.unique(np.round(V * 1e6).astype(np.int64), axis=0, return_index=True, return_inverse=True)
        same, old = same.ravel(), V[one]
        T = same[F]
        d = d[one]
        A = around(T, len(one))
        for _ in range(3):
            d += 0.5 * (A @ d - d) * (np.linalg.norm(d, axis=1) > 0)[:, None]
        new = old + d
        self.body["V"] = new[same]
        self.body["N"] = unit(self.body["N"] + (normals(new, T) - normals(old, T))[same])

    def weight(self, *starts):
        return self.body["W"][:, [i for i, n in enumerate(self.names) if n.startswith(starts)]].sum(1)

    def add(self, material, m):
        self.parts.setdefault(material, []).append({k: m[k] for k in ("V", "N", "W", "F")})

    def both(self, material, m):
        """The left part and its mirror image."""
        self.add(material, m)
        flip = np.array([-1, 1, 1])
        swap = [self.names.index(n.replace("Left", "#").replace("Right", "Left").replace("#", "Right")) for n in self.names]
        self.add(material, dict(V=m["V"] * flip, N=m["N"] * flip, W=m["W"][:, swap], F=m["F"][:, ::-1]))

    def follow(self, P):
        """Weights for points beside the skin: those of the skin nearest to them."""
        d, i = self.tree.query(P, 6)
        w = 1 / np.maximum(d, 1e-4) ** 2
        return np.einsum("nk,nkj->nj", w / w.sum(1, keepdims=True), self.body["W"][i])

    def one(self, shares):
        return np.stack([shares.get(n, np.zeros(len(next(iter(shares.values()))))) for n in self.names], 1)

    # --- the kit --------------------------------------------------------------------------------------------
    def singlet(self, V):
        """Positive on the cloth, about in metres: a deep round neck, wide armholes, tucked into the trunks."""
        x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]
        deep = 0.075 + 0.055 * smooth((0.03 - y) / 0.10)  # lower in front
        neck = (np.hypot(x / 0.088, np.minimum(z - 1.515, 0) / deep) - 1) * 0.088
        arm = (np.hypot((x - 0.215) / 0.082, (z - 1.375) / 0.135) - 1) * 0.082
        return np.minimum.reduce([neck, arm, 0.215 - x, z - 0.985, 1.600 - z])

    def trunks(self, V):
        arm = self.weight("LeftArm", "RightArm", "LeftForeArm", "RightForeArm", "LeftHand", "RightHand", "LeftElbow", "RightElbow", "LeftWrist", "RightWrist")
        z = V[:, 2]
        s = np.minimum(z - 0.520, 1.030 - z)
        return np.where(arm[:len(V)] > 0.3, -1, s) if len(V) == len(arm) else s

    def shirt(self):
        b = self.body
        s = self.singlet(b["V"])
        m = take(dict(b, S=b["V"]), (s[b["F"]] > -0.03).any(1))
        s = self.singlet(m["S"])
        m["V"] = drape(m, 0.0030 + 0.0035 * smooth(s / 0.020), 30)  # the hem lies on the skin
        m["N"] = normals(m["V"], m["F"])
        m["s"] = s
        inner = clip(m, m["s"])
        cloth, trim = clip(inner, inner["s"] - 0.009), clip(inner, 0.009 - inner["s"])
        self.add("Kain", thick(cloth, 0.002))
        self.add("Putih", thick(clip(trim, trim["V"][:, 2] - 1.03), 0.002))

    def shorts(self):
        b = self.body
        s = self.trunks(b["V"])
        m = take(dict(b, S=b["V"], s=s), (s[b["F"]] > -0.05).any(1) & (s[b["F"]] > -0.9).all(1))
        x, y, z = m["S"].T
        side = np.sign(x)
        hip, knee = self.rest["LeftUpLeg"], self.rest["LeftLeg"]
        k = np.clip((hip[2] - z) / (hip[2] - knee[2]), 0, 1)
        cx, cy = hip[0] + k * (knee[0] - hip[0]), hip[1] + k * (knee[1] - hip[1]) - 0.02
        turn = np.arctan2(y - cy, np.abs(x) - cx)
        low = smooth((0.90 - z) / 0.36)
        gap = 0.007 + 0.021 * low + 0.0045 * low * np.sin(7 * turn + 9 * (0.9 - z)) * np.where(x > 0, 1, 0.9)
        V = drape(m, gap, 45)
        reach = 0.0015 + 0.004 * low
        V[:, 0] = np.where((z < 0.86) & (np.abs(x) > 1e-4), side * np.maximum(np.abs(V[:, 0]), reach), V[:, 0])  # the legs stay apart
        m["V"], m["N"] = V, normals(V, m["F"])
        m["s"] = np.minimum(z - 0.520, 1.030 - z)
        m["b"] = np.where(np.abs(x) > cx, 0.021 - np.abs(y - cy - 0.004), -0.05)  # stripe down the outside
        m = clip(m, m["s"])
        hem = clip(m, 0.532 - m["S"][:, 2])
        m = clip(m, m["S"][:, 2] - 0.532)
        self.add("Putih", thick(hem, 0.003))
        self.add("Kain", thick(clip(m, -m["b"]), 0.003))
        self.add("Kain_Gelap", thick(clip(m, m["b"]), 0.003))

    def belt(self):
        """Broad elastic waistband."""
        P = self.cloud(self.weight("Left", "Right") < 0.95)
        zs = np.linspace(1.000, 1.056, 9)
        o, X, Y, Z = np.array([0, -0.02, 0]), *np.eye(3)
        R = outline(P, o, Z, X, Y, zs, 0.006, 0, 144)
        R = np.maximum(ndimage.gaussian_filter(R, (2, 1.5), mode=("nearest", "wrap")), R)
        u = np.linspace(0, 1, 9)
        bulge = 0.011 + 0.0035 * np.sqrt(np.clip(1 - (2 * u - 1) ** 4, 0, 1)) + 0.0006 * np.cos(u * np.pi * 8)
        th = np.arange(144) * 2 * np.pi / 144
        r = R + bulge[:, None]
        V = np.stack([o[0] + r * np.cos(th), o[1] + r * np.sin(th), np.repeat(zs[:, None], 144, 1)], -1).reshape(-1, 3)
        i, j = np.meshgrid(np.arange(8), np.arange(144), indexing="ij")
        a, b, c, d = (i * 144 + j), (i * 144 + (j + 1) % 144), ((i + 1) * 144 + (j + 1) % 144), ((i + 1) * 144 + j)
        F = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)])
        self.add("Putih", thick(dict(V=V, N=normals(V, F), W=self.follow(V), F=F), 0.009))

    def cloud(self, keep, n=400000):
        """Points spread evenly over the skin."""
        V, F = self.body["V"], self.body["F"]
        F = F[keep[F].all(1)]
        area = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
        rng = np.random.default_rng(1)
        t = F[rng.choice(len(F), n, p=area / area.sum())]
        a, b = rng.random((2, n))
        a, b = np.where(a + b > 1, 1 - a, a), np.where(a + b > 1, 1 - b, b)
        return V[t[:, 0]] + a[:, None] * (V[t[:, 1]] - V[t[:, 0]]) + b[:, None] * (V[t[:, 2]] - V[t[:, 0]])

    def boots(self):
        P = self.cloud(self.weight("LeftLeg", "LeftFoot", "LeftToeBase") > 0.5)
        X, Y, Z = np.eye(3)
        foot = P[P[:, 2] < 0.10]
        toe, heel = foot[:, 1].min(), foot[:, 1].max()
        ball = foot[np.abs(foot[:, 1] - (toe + 0.07)) < 0.01][:, 0].mean()
        back = foot[np.abs(foot[:, 1] - (heel - 0.03)) < 0.01][:, 0].mean()
        a = unit(np.array([ball - back, (toe + 0.07) - (heel - 0.03), 0]))
        u = np.array([-a[1], a[0], 0])
        o = np.array([back, heel - 0.03, 0.013])
        t = (foot - o) @ a
        lo, hi = t.min(), t.max()
        caps = (0.030, 0.050)  # heel, toe
        ts = np.linspace(lo - 0.006 + caps[0], hi + 0.007 - caps[1], 50)
        R = outline(foot, o, a, u, Z, ts, 0.010, 0.0055)
        sole = Tube(o, a, u, Z, ts, ndimage.gaussian_filter(R, (2.5, 2), mode=("nearest", "wrap")), caps)
        top, ankle = 0.275, 0.05
        c0, c1 = (P[np.abs(P[:, 2] - z) < 0.01][:, :2].mean(0) for z in (0.12, 0.26))
        lean = unit(np.append(c1 - c0, 0.14))
        o2 = np.append(c0, 0.12)
        e1 = unit(X - (X @ lean) * lean)
        e2 = np.cross(lean, e1)
        ts2 = np.linspace(ankle - 0.12, top - 0.12 + 0.02, 40)
        leg = P[(P[:, 1] > c0[1] - 0.075)]
        R2 = outline(leg, o2, lean, e1, e2, np.maximum(ts2, -0.045), 0.008, 0.006)
        shaft = Tube(o2, lean, e1, e2, ts2, ndimage.gaussian_filter(R2, (1.5, 1.5), mode=("nearest", "wrap")))

        def field(p):
            d = smin(sole(p), shaft(p), 0.035) - 0.003 * smooth((0.028 - p[:, 2]) / 0.006)
            return np.maximum(d, -p[:, 2])

        low = np.r_[P[P[:, 2] < top].min(0)[:2] - 0.025, -0.012]
        m = nets(field, low, np.r_[P[P[:, 2] < top].max(0)[:2] + 0.025, top + 0.030], 0.0038)
        m = clip(m, top - m["V"][:, 2])
        m["W"] = self.follow(m["V"])
        z = m["V"][:, 2]
        self.both("Putih", clip(m, 0.0235 - z))
        m = clip(m, z - 0.0235)
        z = m["V"][:, 2]
        self.both("Putih", thick(clip(m, z - 0.258), 0.006))
        self.both("Sepatu", clip(m, 0.258 - z))

    def gloves(self):
        """Size of the earlier boxer's gloves: 0.17 m wide, reaching 0.218 m beyond the wrist and 0.09 m up the forearm."""
        r = self.rest
        o = r["LeftHand"]
        a = unit(o - r["LeftForeArm"])
        v = r["LeftHandIndex1"] - r["LeftHandPinky1"]
        v = unit(v - (v @ a) * a)  # towards the thumb
        n = np.cross(v, a)
        n = n if n[0] > 0 else -n  # out of the back of the hand
        self.hand = (o, a, v)
        rows = np.array([  # along the hand, half width, back, palm
            (-0.090, .0480, .0480, .0480), (-0.060, .0510, .0500, .0500), (-0.030, .0540, .0520, .0515), (0.000, .0590, .0555, .0530), (0.030, .0680, .0630, .0570),
            (0.060, .0770, .0715, .0620), (0.090, .0835, .0775, .0670), (0.115, .0850, .0790, .0700), (0.130, .0850, .0790, .0700)])
        ts = np.linspace(-0.090, 0.130, 90)
        w, back, palm = (ndimage.gaussian_filter1d(np.interp(ts, rows[:, 0], q), 3, mode="nearest") for q in rows[:, 1:].T)
        th = np.arange(96) * 2 * np.pi / 96
        c, s = np.abs(np.cos(th)), np.abs(np.sin(th))
        h = np.where(np.sin(th)[None] > 0, back[:, None], palm[:, None])
        R = ((c / w[:, None]) ** 2.35 + (s / h) ** 2.35) ** (-1 / 2.35)
        main = Tube(o, a, v, n, ts, ndimage.gaussian_filter(R, (0, 1.2), mode="wrap"), (0.006, 0.088))
        spots = [np.array(q) for q in ((0.012, 0.052, -0.012), (0.060, 0.080, -0.022), (0.118, 0.087, -0.026))]
        spots = [o + q[0] * a + q[1] * v + q[2] * n for q in spots]

        def field(p):
            d = np.full(len(p), 9.0)
            for (q0, r0), (q1, r1) in zip(zip(spots, (.020, .027)), zip(spots[1:], (.027, .025))):
                k = np.clip((p - q0) @ (q1 - q0) / ((q1 - q0) @ (q1 - q0)), 0, 1)
                d = np.minimum(d, np.linalg.norm(p - q0 - k[:, None] * (q1 - q0), axis=1) - r0 - k * (r1 - r0))
            t = (p - o) @ a
            band = 0.0022 * smooth((t + 0.081) / 0.008) * smooth((-0.021 - t) / 0.008)
            return smin(main(p), d, 0.007) - band

        box = o + np.array([(t * a + x * v + y * n) for t in (-0.10, 0.23) for x in (-0.10, 0.125) for y in (-0.095, 0.095)])
        m = nets(field, box.min(0), box.max(0), 0.0042)
        t = (m["V"] - o) @ a
        hand, arm = smooth((t + 0.035) / 0.045), smooth((-0.030 - t) / 0.045)
        m["W"] = self.one({"LeftHand": hand, "LeftForeArmTwist": arm, "LeftWrist": 1 - hand - arm})
        m["t"] = t
        self.both("Putih", clip(m, np.minimum(t + 0.077, -0.025 - t)))
        self.both("Sarung", clip(m, -0.077 - t))
        self.both("Sarung", clip(m, t + 0.025))

    def skin(self):
        """The skin that can be seen."""
        b = self.body
        V = b["V"]
        o, a, _ = self.hand
        left = V * np.where(V[:, :1] < 0, (-1, 1, 1), 1)
        arm = self.weight("LeftForeArm", "RightForeArm", "LeftHand", "RightHand", "LeftWrist", "RightWrist") > 0.5
        t = np.where(arm, -0.055 - (left - o) @ a, 1)
        leg = self.weight("LeftLeg", "RightLeg", "LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase", "LeftKnee", "RightKnee") > 0.5
        t = np.minimum(t, np.where(leg, V[:, 2] - 0.250, 1))
        cover = np.maximum(self.singlet(V) - 0.030, np.minimum(self.trunks(V) - 0.03, 0.05))
        F = b["F"]
        keep = ~(cover[F] > 0).all(1)
        m = clip(take(dict(b, t=t), keep), take(dict(b, t=t), keep)["t"])
        self.add("Manekin_Matte", m)

    # --- the file -------------------------------------------------------------------------------------------
    def write(self, path):
        f, src = self.file, self.file.doc
        w = glb.Writer()
        f32 = lambda q: np.asarray(q, np.float32)
        joints = [n for n in self.names if not any(k in n for k in ("Thumb", "Index", "Middle", "Ring", "Pinky"))]
        frame = {n: np.linalg.inv(f.bind[i]) for i, n in enumerate(self.names)}
        o, a, v = self.hand
        for side, flip in (("Left", 1), ("Right", -1)):  # hand joints: y out of the arm, x towards the thumb
            y, x = C @ (a * (flip, 1, 1)), C @ (v * (flip, 1, 1))
            frame[side + "Hand"][:3, :3] = np.stack([x, y, np.cross(x, y)], 1)
        above = {n: (self.names[f.parent[i]] if f.parent[i] >= 0 else None) for i, n in enumerate(self.names)}
        nodes, bind = [], []
        for n in joints:
            T = frame[n] if above[n] is None else np.linalg.inv(frame[above[n]]) @ frame[n]
            nodes.append(dict(name=PREFIX + n, rotation=quaternions(T[None, :3, :3])[0].tolist(), translation=T[:3, 3].tolist()))
            bind.append(np.linalg.inv(frame[n]))
        child = lambda parent, node: (nodes.append(node), nodes[joints.index(parent)].setdefault("children", []).append(len(nodes) - 1))
        for n in joints:
            if above[n]:
                nodes[joints.index(above[n])].setdefault("children", []).append(joints.index(n))
        head = self.body["V"][self.weight("Head") > 0.9]
        nose = np.append(C @ head[head[:, 1].argmin()], 1)
        child("Head", dict(name="Hidung", translation=(np.linalg.inv(frame["Head"]) @ nose)[:3].tolist()))

        doc = dict(asset=dict(version="2.0", generator="3d-studio-lab models/manekin/petinju"), scene=0, extensionsUsed=["KHR_materials_specular", "KHR_mesh_quantization"],
                   extensionsRequired=["KHR_mesh_quantization"], samplers=src["samplers"], textures=src["textures"], images=[], materials=[src["materials"][0]], meshes=[])
        doc["materials"] += [dict(name=k, pbrMetallicRoughness=dict(baseColorFactor=linear(c), metallicFactor=0, roughnessFactor=r)) for k, (c, r) in KIT.items()] + src["materials"][1:]
        which = {m["name"]: i for i, m in enumerate(doc["materials"])}
        for q in src["images"]:
            view = src["bufferViews"][q["bufferView"]]
            w.data += b"\0" * (-len(w.data) % 4)
            w.views.append(dict(buffer=0, byteOffset=len(w.data), byteLength=view["byteLength"]))
            w.data += f.bin[view["byteOffset"]:view["byteOffset"] + view["byteLength"]]
            doc["images"].append(dict(name=q["name"], mimeType=q["mimeType"], bufferView=len(w.views) - 1))

        def packed(q, kind, code):
            """Small whole numbers standing for -1..1 or 0..1, each row padded to four bytes."""
            top = {np.int16: 32767, np.uint8: 255, np.uint16: 65535}[code]
            q = np.round(np.clip(q, -1 if code is np.int16 else 0, 1) * top).astype(code)
            k = q.shape[1]
            pad = -k * q.itemsize % 4 // q.itemsize
            q = np.concatenate([q, np.zeros((len(q), pad), code)], 1)
            w.data += b"\0" * (-len(w.data) % 4)
            w.views.append(dict(buffer=0, byteOffset=len(w.data), byteLength=q.nbytes, byteStride=q.shape[1] * q.itemsize, target=34962))
            w.data += q.tobytes()
            w.accessors.append(dict(bufferView=len(w.views) - 1, componentType={np.int16: 5122, np.uint8: 5121, np.uint16: 5123}[code], normalized=True, count=len(q), type=kind))
            return len(w.accessors) - 1

        def skinned(W):
            """Four joints per point, in shares of 1/255 that add up exactly."""
            top = np.argsort(-W, 1, kind="stable")[:, :4]
            q = np.take_along_axis(W, top, 1)
            q = q / q.sum(1, keepdims=True) * 255
            low = np.floor(q).astype(int)
            order = np.argsort(low - q, 1, kind="stable")
            np.put_along_axis(low, order, np.take_along_axis(low, order, 1) + (np.arange(4) < (255 - low.sum(1))[:, None]), 1)
            return dict(JOINTS_0=w.add(np.where(low > 0, top, 0).astype(np.uint8), "VEC4", 34962), WEIGHTS_0=packed(low / 255, "VEC4", np.uint8))

        faces = lambda F, n: w.add(F.astype(np.uint16 if n < 65535 else np.uint32).ravel(), "SCALAR", 34963)
        prims, report = [], {}
        cols = [self.names.index(n) for n in joints]
        for material, meshes in self.parts.items():
            start = np.cumsum([0] + [len(m["V"]) for m in meshes])
            V, N, W = (np.concatenate([m[k] for m in meshes]) for k in "VNW")
            F = np.concatenate([m["F"] + s for m, s in zip(meshes, start)])
            area = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
            F = F[area > 1e-12]
            assert W[:, cols].sum(1).min() > 0.4, material
            prims.append(dict(attributes=dict(POSITION=w.add(f32(V @ C.T), "VEC3", 34962, True), NORMAL=packed(unit(N) @ C.T, "VEC3", np.int16), **skinned(W[:, cols])),
                              indices=faces(F, len(V)), material=which[material]))
            report[material] = len(F)
        doc["meshes"].append(dict(name="Petinju", primitives=prims))

        hair = src["meshes"][1]["primitives"]
        for q in hair:
            at = {k: f.get(i) for k, i in q["attributes"].items()}
            name = src["materials"][q["material"]]["name"]
            F = f.get(q["indices"]).reshape(-1, 3)
            owner = [src["nodes"][j]["name"] for j in src["skins"][1]["joints"]]
            flat = dict(TEXCOORD_0=w.add(f32(at["TEXCOORD_0"]), "VEC2", 34962), COLOR_0=packed(at["COLOR_0"], "VEC4", np.uint8))
            P, N = at["POSITION"], unit(at["NORMAL"].astype(float))
            if name == "Rambut_Helai":  # stiff on the head: no need to skin it
                T = np.linalg.inv(frame["Head"])
                P, N = P @ T[:3, :3].T + T[:3, 3], N @ T[:3, :3].T
                more = {}
            else:
                W = np.zeros((len(P), len(joints)))
                np.add.at(W, (np.arange(len(P))[:, None], np.array([joints.index(n) if n in joints else 0 for n in owner])[at["JOINTS_0"]]), at["WEIGHTS_0"])
                more = skinned(W)
            p = dict(attributes=dict(POSITION=w.add(f32(P), "VEC3", 34962, True), NORMAL=packed(N, "VEC3", np.int16), **flat, **more), indices=faces(F, len(P)), material=which[name])
            doc["meshes"].append(dict(name=name, primitives=[p]))
            report[name] = len(F)
            if not more:
                child("Head", dict(name="Rambut", mesh=len(doc["meshes"]) - 1))
        n = len(nodes)
        nodes += [dict(name="Petinju_Mesh", mesh=0, skin=0), dict(name="Rambut_Kulit_Mesh", mesh=2, skin=0), dict(name="Petinju", children=[0, n, n + 1])]
        doc.update(nodes=nodes, scenes=[dict(name="Petinju", nodes=[n + 2])])
        doc["skins"] = [dict(name="Petinju", joints=list(range(len(joints))), skeleton=0, inverseBindMatrices=w.add(f32(np.swapaxes(np.array(bind), 1, 2)).reshape(-1, 16), "MAT4"))]
        w.data += b"\0" * (-len(w.data) % 4)
        doc.update(accessors=w.accessors, bufferViews=w.views, buffers=[dict(byteLength=len(w.data))])
        text = json.dumps(doc, separators=(",", ":")).encode()
        text += b" " * (-len(text) % 4)
        with open(path + ".tmp", "wb") as g:
            g.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(w.data)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(w.data), b"BIN\0"))
            g.write(w.data)
        os.replace(path + ".tmp", path)
        print(os.path.abspath(path), f"{os.path.getsize(path) / 1e6:.1f} MB", report, sum(report.values()), "hidung", nose[:3].round(3))


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else OUT
    d = Dresser(os.path.join(HERE, "..", "rambut", f"semi_pria_{sys.argv[2] if len(sys.argv) > 2 else 'P7'}.glb"))
    d.shirt(), d.shorts(), d.belt(), d.boots(), d.gloves(), d.skin()
    d.write(out)
