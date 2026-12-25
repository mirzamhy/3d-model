"""
Hair as strips of strands ("cards") that follow one combing field over the measured head (numpy + scipy; no bpy).

A strand starts at a root on the scalp, walks along the combing direction at a height that comes from the thickness table
of the style, and, for long hair, lets go of the head where the skull turns under and falls under its own weight.
Directions on the head: azimuth 0 = face, 90 = the body's left, 180 = back; elevation 0 = middle of the skull, 90 = top.
Axes as in ../skeleton.py: metres, x = the body's left, y = back, z = up.
"""

import os
import tempfile
import zlib

import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.spatial import cKDTree

RAD = np.pi / 180


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def heading(az, el):
    az, el = np.asarray(az, float) * RAD, np.asarray(el, float) * RAD
    return np.stack([np.cos(el) * np.sin(az), -np.cos(el) * np.cos(az), np.sin(el)], -1)


def angles(d):
    return np.arctan2(d[..., 0], -d[..., 1]) / RAD, np.arcsin(np.clip(d[..., 2], -1, 1)) / RAD


def fibonacci(n, turn=0.0):
    k = np.arange(n) + 0.5
    z, a = 1 - 2 * k / n, np.pi * (1 + 5 ** 0.5) * k + turn
    r = np.sqrt(1 - z * z)
    return np.stack([r * np.cos(a), r * np.sin(a), z], 1)


class Table:
    """Values given at a few directions on the head, filled in smoothly between them. Rows: (azimuth, elevation, value...)."""

    def __init__(self, rows, mirror=True):
        rows = np.array(rows, float)
        if mirror:
            m = rows[(np.abs(rows[:, 0]) > 0.5) & (np.abs(rows[:, 0]) < 179.5)].copy()
            m[:, 0] *= -1
            if rows.shape[1] == 5:
                m[:, 2] *= -1
            rows = np.concatenate([rows, m])
        self.f = RBFInterpolator(heading(rows[:, 0], rows[:, 1]), rows[:, 2:], kernel="linear", smoothing=1e-4)

    def __call__(self, d):
        v = self.f(d)
        return v[:, 0] if v.shape[1] == 1 else v


class Head:
    """The finished mannequin: skin to keep clear of, and the skull without its ears to grow hair on."""

    def __init__(self, file, gender, ears=True):
        self.file, self.gender, self.ears = file, gender, ears
        V, F, N = file.V, file.F, file.N
        self.top = V[:, 2].max()
        self.c = np.array((0, -0.052, self.top - 0.100)) if gender == "pria" else np.array((0, -0.046, self.top - 0.095))
        near = V[F].min(1)[:, 2] > self.top - 0.75
        P, M = V[F[near]], N[F[near]]
        for _ in range(2):  # points close together on the head, so that the distance to the skin is exact enough
            big = np.linalg.norm(P[:, 0] - P[:, 1], axis=1) > 0.003
            keep, km, Q, m = P[~big], M[~big], P[big], M[big]
            a, b, c = Q[:, 0], Q[:, 1], Q[:, 2]
            u, v, w = m[:, 0], m[:, 1], m[:, 2]
            ab, bc, ca, uv, vw, wu = (a + b) / 2, (b + c) / 2, (c + a) / 2, (u + v) / 2, (v + w) / 2, (w + u) / 2
            P = np.concatenate([keep] + [np.stack(t, 1) for t in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
            M = np.concatenate([km] + [np.stack(t, 1) for t in ((u, uv, wu), (uv, v, vw), (wu, vw, w), (uv, vw, wu))])
        self.S, self.SN = P.mean(1), unit(M.mean(1))
        self.tree = cKDTree(self.S)

        on = V[:, 2] > self.top - 0.26
        r = V[on] - self.c
        d, R = unit(r), np.linalg.norm(r, axis=1)
        az, el = angles(d)
        ear = (np.abs(az) > 72) & (np.abs(az) < 113) & (el < 4) & (el > -52)
        inner = (N[on] * d).sum(1) > 0.25
        d, R = d[~ear & inner], R[~ear & inner]
        self.D = fibonacci(16000)
        self.D = self.D[self.D[:, 2] > -0.93]
        store = os.path.join(tempfile.gettempdir(), "manekin", "tengkorak_%08x.npy" % zlib.crc32(np.concatenate([d.ravel(), R]).tobytes()))
        if os.path.exists(store):
            self.R = np.load(store)
        else:
            self.R = RBFInterpolator(d, R, neighbors=40, smoothing=1e-5, kernel="thin_plate_spline")(self.D)
            os.makedirs(os.path.dirname(store), exist_ok=True)
            np.save(store, self.R)
        self.rays = cKDTree(self.D)
        P = self.D * self.R[:, None]
        Q = P[self.rays.query(self.D, k=14)[1]]
        Q = Q - Q.mean(1, keepdims=True)
        self.DN = np.linalg.eigh(np.einsum("nki,nkj->nij", Q, Q))[1][:, :, 0]
        self.DN *= np.sign((self.DN * self.D).sum(1))[:, None]

    def skull(self, d):
        """Radius and normal of the skull in direction d."""
        q, i = self.rays.query(d, k=6)
        w = 1 / (q + 1e-4) ** 2
        w /= w.sum(1, keepdims=True)
        return (self.R[i] * w).sum(1), unit((self.DN[i] * w[..., None]).sum(1))

    def gap(self, p):
        """Distance to the skin (negative inside) and the direction away from it."""
        d, i = self.tree.query(p, k=4)
        r = p[:, None] - self.S[i]
        s = (r * self.SN[i]).sum(-1)
        w = 1 / (d + 1e-4) ** 2
        w /= w.sum(1, keepdims=True)
        s, n = (s * w).sum(1), unit((self.SN[i] * w[..., None]).sum(1))
        far = d[:, 0] > 0.02
        s = np.where(far, np.sign(s) * d[:, 0], s)
        return s, np.where((far & (s > 0))[:, None], unit(r[:, 0]), n)


class Line:
    """The hairline: elevation of the lowest hair by azimuth. Gives the signed distance to it in metres (positive = hair)."""

    def __init__(self, head, rows):
        a, e = np.array(rows, float).T
        self.a, self.e = np.concatenate([-a[::-1], a]), np.concatenate([e[::-1], e])
        t = np.linspace(-180, 180, 1441)
        self.pts = heading(t, np.interp(t, self.a, self.e))
        self.tree, self.head = cKDTree(self.pts), head

    def __call__(self, d):
        az, el = angles(d)
        q, _ = self.tree.query(d)
        return np.where(el > np.interp(az, self.a, self.e), 1, -1) * q * 0.095


def grow(head, style, roots, layer, rng):
    """
    Paths of the strands: (n, k, 3), outward direction along them, and how far each point has let go of the head (0..1).
    roots: unit directions; layer: 0 = on the scalp, 1 = outermost.
    """
    n, k = len(roots), style.points
    L = style.length(roots) * rng.uniform(1 - style.uneven, 1 + 0.4 * style.uneven, n)
    L = np.maximum(np.minimum(L, style.room(roots)), 0.003)
    step = (L / (k - 1))[:, None]
    d = roots.copy()
    R, N = head.skull(d)
    foot = head.c + d * R[:, None]  # the point below on the scalp
    start = style.side(roots) if style.part else np.zeros(n)
    P, U, free = np.empty((n, k, 3)), np.empty((n, k, 3)), np.zeros((n, k))
    p, loose, v = foot.copy(), np.zeros(n, bool), np.zeros((n, 3))
    letgo = np.zeros(n)
    P[:, 0], U[:, 0] = p - 0.0012 * N, N
    sway = rng.normal(0, 1, (n, 1))
    for j in range(1, k):
        s = j / (k - 1)
        f = style.flow(d, start, foot)
        f = f - (f * N).sum(1, keepdims=True) * N
        f = unit(f)
        f = unit(f + style.stray * sway * np.cross(N, f))
        nxt = unit(foot + f * step - head.c)
        R2, N2 = head.skull(nxt)
        foot2 = head.c + nxt * R2[:, None]
        run = s * L
        h = style.thick(nxt) * (0.12 + 0.88 * layer) * (1 - (1 - style.LIFT * layer) * np.exp(-run / style.rise))
        h = h * (1 - style.tuck * smooth((s - 0.6) / 0.4))
        on = foot2 + N2 * np.maximum(h, 0.0006)[:, None]
        if style.hang:
            go = ~loose & (style.leaves(nxt, N2) | (on[:, 2] > p[:, 2] + 1) )
            v[go] = unit((on - p)[go])
            loose |= go
            q = style.fall(head, p, v, roots, layer, s, run - letgo, L)
            soft = np.exp(-step / style.turn)
            v = np.where(loose[:, None], unit(soft * v + (1 - soft) * q), v)
            letgo = np.where(loose, letgo, run)
            air = p + v * step
            g, away = head.gap(air)
            need = style.clear * (0.25 + layer) + style.extra(roots)
            push = np.maximum(need - g, 0)
            air = air + away * push[:, None]
            new = np.where(loose[:, None], air, on)
            v = np.where((loose & (push > 0))[:, None], unit(new - p), v)
        else:
            new = on
        out = np.where(loose[:, None], unit((new - style.axis(new)) * (1, 1, 0)), N2)
        P[:, j], U[:, j], free[:, j] = new, out, loose
        p, foot, d, N = new, foot2, nxt, N2
    if style.hang:
        P, U, free, L = trim(P, U, free, style.hem(roots, layer, rng))
    return P, U, free, L


def resample(P, t):
    """Points at the places t (n, k) between the old points."""
    i = np.clip(t.astype(int), 0, P.shape[1] - 2)
    f = (t - i)[..., None]
    r = np.arange(len(P))[:, None]
    return P[r, i] * (1 - f) + P[r, i + 1] * f


def trim(P, U, free, z):
    """Cuts every strand at height z, as scissors do, and spreads its points evenly again."""
    n, k = P.shape[:2]
    low = P[:, :, 2] < z[:, None]
    j = np.where(low.any(1), low.argmax(1), k - 1)
    j = np.maximum(j, 1)
    r = np.arange(n)
    a, b = P[r, j - 1, 2], P[r, j, 2]
    end = np.where(low.any(1), j - 1 + np.clip((a - z) / np.maximum(a - b, 1e-6), 0, 1), k - 1)
    t = np.linspace(0, 1, k)[None] * np.maximum(end, 0.5)[:, None]
    P = resample(P, t)
    return P, unit(resample(U, t)), resample(free[..., None], t)[..., 0], np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1)


def clump(P, rng, size, pull, start=0.25):
    """Neighbouring strands draw together towards their tips."""
    n, k = P.shape[:2]
    lead = rng.choice(n, max(n // size, 1), replace=False)
    _, i = cKDTree(P[lead, k // 2]).query(P[:, k // 2])
    s = smooth((np.linspace(0, 1, k) - start) / (1 - start))[None, :, None]
    return P + pull * s * (P[lead][i] - P) * rng.uniform(0.5, 1, (n, 1, 1)), i


def spread(P, U, rng, wave, turns, frizz):
    """Waves shared by a clump are added by the style; this is the small irregularity of single strips."""
    n, k = P.shape[:2]
    s = np.linspace(0, 1, k)[None, :]
    T = unit(np.gradient(P, axis=1))
    B = unit(np.cross(T, U))
    a = wave * smooth(s / 0.35) * np.sin(2 * np.pi * (turns * s + rng.uniform(0, 1, (n, 1)))) + frizz * s ** 1.5 * rng.normal(0, 1, (n, 1))
    b = 0.5 * wave * smooth(s / 0.35) * np.sin(2 * np.pi * (turns * 1.3 * s + rng.uniform(0, 1, (n, 1)))) + 0.4 * frizz * s ** 1.5 * rng.normal(0, 1, (n, 1))
    return P + a[..., None] * B + np.abs(b)[..., None] * U


def strips(P, U, width, column, rng, roll=0.16, bow=0.09, lean=0.86, taper=(0.6, 0.3, 0.3)):
    """
    Turns paths into strips three points wide with a rounded back. width: metres per strand; column: which quarter of the
    strand texture. Returns vertices, normals, uv, triangles, and for each vertex its strand and its place along it.
    """
    n, k = P.shape[:2]
    s = np.linspace(0, 1, k)
    T = unit(np.gradient(P, axis=1))
    B = unit(np.cross(T, U))
    O = np.cross(B, T)
    a = rng.normal(0, roll, (n, 1, 1))
    B, O = np.cos(a) * B + np.sin(a) * O, np.cos(a) * O - np.sin(a) * B
    root, full, tip = taper
    w = np.where(s < full, root + (1 - root) * smooth(s / full), 1 - (1 - tip) * smooth((s - 0.55) / 0.45))[None, :, None] * np.asarray(width)[:, None, None]
    V, N, uv = [], [], []
    flip = rng.integers(0, 2, n)[:, None]
    for e in (-1, 0, 1):
        V.append(P + 0.5 * e * w * B - (bow * w * abs(e)) * O)
        N.append(unit(lean * U + (1 - lean) * O + 0.22 * e * B))
        across = np.where(flip, -e, e) * 0.47 + 0.5
        uv.append(np.stack([np.broadcast_to((np.asarray(column)[:, None] + across) / 4, (n, k)), np.broadcast_to(s, (n, k))], -1))
    V, N, uv = (np.stack(q, 2).reshape(-1, q[0].shape[-1]) for q in (V, N, uv))
    at = lambda j, e: (np.arange(n)[:, None] * k + j) * 3 + e
    j = np.arange(k - 1)[None]
    F = []
    for e in (0, 1):
        a, b, c, d = at(j, e), at(j, e + 1), at(j + 1, e + 1), at(j + 1, e)
        F += [np.stack([a, d, c], -1), np.stack([a, c, b], -1)]
    F = np.stack(F, 2).reshape(-1, 3)
    g = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    if (g * N[F].mean(1)).sum() < 0:
        F = F[:, ::-1]
    return V, N, uv, F, np.repeat(np.arange(n), 3 * k), np.tile(np.repeat(s, 3), n)


def cap(head, cover, lift=0.0005, levels=2):
    """
    Skin under the hair, raised by half a millimetre, with the density of the hair as its opacity: roots and shaved parts.
    cover: function of position -> 0..1. Returns vertices, normals, uv, colours, triangles, joints and weights.
    """
    f = head.file
    F = f.F[(f.V[f.F][:, :, 2] > head.top - 0.27).all(1)]
    ids, F = np.unique(F, return_inverse=True)
    F = F.reshape(-1, 3)
    J, W = f.J[ids], f.W[ids]
    full = np.zeros((len(ids), len(f.names)))
    np.add.at(full, (np.arange(len(ids))[:, None], J), W)
    X = np.concatenate([f.V[ids], f.N[ids], full], 1)
    az, el = angles(unit(X[:, :3] - head.c))
    for _ in range(levels):
        far = cover(X[:, :3], unit(X[:, 3:6]))[F].max(1) > 0
        ring = np.isin(F, np.unique(F[far])).any(1)  # keep one ring more, the finer points decide later
        F = F[ring]
        e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
        e, i = np.unique(e, axis=0, return_inverse=True)
        a, b, c = (i.reshape(3, -1) + len(X))
        X = np.concatenate([X, X[e].mean(1)])
        F = np.concatenate([np.stack(t, 1) for t in ((F[:, 0], a, c), (a, F[:, 1], b), (c, b, F[:, 2]), (a, b, c))])
    X[:, 3:6] = unit(X[:, 3:6])
    dens = cover(X[:, :3], X[:, 3:6])
    F = F[dens[F].max(1) > 0.004]
    ids, F = np.unique(F, return_inverse=True)
    F, X, dens = F.reshape(-1, 3), X[ids], dens[ids]
    az, el = angles(unit(X[:, :3] - head.c))
    u, v = az / 360, (90 - el) / 180
    seam = (u[F].max(1) - u[F].min(1)) > 0.5  # triangles across the back need points of their own
    extra, back = np.unique(F[seam], return_inverse=True)
    back = back.reshape(-1, 3)
    F[seam] = back + len(X)
    X, dens = np.concatenate([X, X[extra]]), np.concatenate([dens, dens[extra]])
    u, v = np.concatenate([u, np.where(u[extra] < 0, u[extra] + 1, u[extra])]), np.concatenate([v, v[extra]])
    top = np.argsort(-X[:, 6:], 1)[:, :4]
    w = np.take_along_axis(X[:, 6:], top, 1)
    w /= w.sum(1, keepdims=True)
    return X[:, :3] + lift * X[:, 3:6], X[:, 3:6], np.stack([u * 9, v * 5], 1), dens, F, top, w
