"""
The simple version of a style: one closed, opaque body of hair with a few broad locks instead of thousands of strips.
It is made from the strands of the detailed style, so outline, length and volume stay the measured ones:
the space between the strands is filled, the surface around it is covered with even quads,
and furrows along the combing direction part it into broad locks.
"""

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

from helai import resample, smooth, unit

GRID = 0.002  # metres between the points of the volume
OPEN = 0.0020  # hairs thinner than twice this vanish
SINK = 0.0010  # the body lies this much lower than the strands, so that it runs out into the skin at the hairline


def calm(style, rng):
    """The same combing and volume as the detailed style without loose hairs and without chance: layers of strands, and long lines for the furrows."""
    kept = [q for q in style.layers(rng) if (q.get("tail") or "bun" in q) and not (np.asarray(q["column"]) == 3).all()]
    style.uneven, style.stray, style.SKIN, style.even = 0.0, 0.0, 0.0, True
    layers = [style.set(rng, n, layer, 10, (0,), short=4) for n, layer in ((1100, 0.05), (1500, 0.35), (1900, 0.65), (2600, 0.92))]
    if not style.hang and not style.TIED:
        style.length = style.room = lambda d: np.full(len(d), 0.15)
    lines = [style.set(rng, 1500, 0.92, 10, (0,), short=4)]
    return layers + kept, lines + [q for q in kept if q["layer"].mean() > 0.7]


def furrows(lines, apart, short=0.025):
    """Evenly spaced lines along the combing direction: points, and to which line each belongs."""
    X, ids, n = [], [], 0
    for q in lines:
        P = q["P"]
        long = np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1)
        k = max(int(long.max() / 0.002), 6)
        P = resample(P, np.broadcast_to(np.linspace(0, P.shape[1] - 1, k), (len(P), k)))
        tree = cKDTree(np.concatenate(X)) if X else None
        for i in np.argsort(-long.round(2), kind="stable"):
            p = P[i]
            m, e = 0, k
            if tree is not None:  # the longest piece that keeps away from the lines already there
                d = tree.query(p)[0]
                stop = np.concatenate([[-1], np.nonzero(d < 0.55 * apart)[0], [k]])
                j = np.diff(stop).argmax()
                m, e = stop[j] + 1, stop[j + 1]
                if e <= m or np.median(d[m:e]) < 0.9 * apart:
                    continue
            if (e - m) * long[i] / k < short:
                continue
            X.append(p[m:e])
            ids.append(np.full(e - m, n))
            n += 1
            tree = cKDTree(np.concatenate(X))
    return np.concatenate(X), np.concatenate(ids)


def carve(V, lines, apart):
    """0 in the middle of a lock, 1 in the furrow between two locks."""
    X, ids = lines
    d, i = cKDTree(X).query(V, k=110)
    other = np.where(ids[i] != ids[i[:, :1]], d, np.inf).min(1)
    return 1 - smooth(1.25 * (np.minimum(other, 1) - d[:, 0]) / apart)


def volume(clouds, solid, soft, close):
    """Signed distance (negative inside) on a grid around the points: gaps closed, loose hairs gone."""
    X = np.concatenate(clouds + [v for v, *_ in solid])
    low = X.min(0) - 0.016
    shape = np.ceil((X.max(0) + 0.016 - low) / GRID).astype(int) + 1
    full = np.zeros(shape, bool)
    full[tuple(((X - low) / GRID).round().astype(int).T)] = True
    grown = distance_transform_edt(~full) * GRID < close
    core = distance_transform_edt(grown) * GRID > close - 0.0012 + OPEN
    body = distance_transform_edt(~core) * GRID
    field = np.where(body < OPEN, 0, body - OPEN) - distance_transform_edt(body < OPEN) * GRID
    return low, gaussian_filter(field, soft), gaussian_filter((field < 0).astype(np.float32), 5.0)


def nets(field, low, cell):
    """Even quads around the surface field = 0 (surface nets), then settled on it."""
    n = np.floor((np.array(field.shape) - 1) * GRID / cell).astype(int)
    at = lambda X: ((X - low) / GRID).T
    look = lambda f, X: map_coordinates(f, at(X), order=1, mode="nearest")
    G = np.stack(np.meshgrid(*[np.arange(m + 1) for m in n], indexing="ij"), -1)
    f = look(field, low + G.reshape(-1, 3) * cell).reshape(G.shape[:3])
    inside = f < 0
    total, hits = np.zeros((*n, 3)), np.zeros(n)
    corner = [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1)]
    part = lambda f, o: f[o[0]:o[0] + n[0], o[1]:o[1] + n[1], o[2]:o[2] + n[2]]
    for o in corner:
        for x in range(3):
            if o[x]:
                continue
            p = tuple(v + (i == x) for i, v in enumerate(o))
            a, b = part(f, o), part(f, p)
            cut = (a < 0) != (b < 0)
            t = np.where(cut, a / np.where(cut, a - b, 1), 0)
            point = np.array(o, float) + t[..., None] * np.eye(3)[x]
            total += point * cut[..., None]
            hits += cut
    on = hits > 0
    ids = np.full(n, -1)
    ids[on] = np.arange(on.sum())
    V = low + (np.argwhere(on) + total[on] / hits[on][:, None]) * cell
    quads = []
    for x in range(3):
        y, z = (x + 1) % 3, (x + 2) % 3
        a = np.take(inside, range(n[x]), x)
        b = np.take(inside, range(1, n[x] + 1), x)
        e = np.argwhere(a != b)
        e = e[(e[:, y] > 0) & (e[:, z] > 0) & (e[:, y] < n[y]) & (e[:, z] < n[z])]
        flip = a[tuple(e.T)]
        step = np.eye(3, dtype=int)
        q = np.stack([ids[tuple((e - i * step[y] - j * step[z]).T)] for i, j in ((1, 1), (0, 1), (0, 0), (1, 0))], 1)
        quads.append(np.where(flip[:, None], q, q[:, ::-1]))
    Q = np.concatenate(quads)
    Q = Q[(Q >= 0).all(1)]
    slope = np.stack(np.gradient(field, GRID), -1)
    normal = lambda X: unit(np.stack([look(slope[..., i], X) for i in range(3)], -1))
    e = np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    deg = np.maximum(np.bincount(e[:, 0], minlength=len(V)), 1)[:, None]
    for _ in range(8):  # points slide along the surface to even distances
        N = normal(V)
        d = np.stack([np.bincount(e[:, 0], V[e[:, 1], i], len(V)) for i in range(3)], -1) / deg - V
        V = V + 0.5 * (d - (d * N).sum(1, keepdims=True) * N)
        V = V - np.clip(look(field, V), -0.001, 0.001)[:, None] * normal(V)
    return V, normal(V), Q


def triangles(V, N, Q):
    """Every quad is split along its shorter diagonal."""
    short = np.linalg.norm(V[Q[:, 0]] - V[Q[:, 2]], axis=1) <= np.linalg.norm(V[Q[:, 1]] - V[Q[:, 3]], axis=1)
    F = np.concatenate([np.where(short[:, None], Q[:, [0, 1, 2]], Q[:, [0, 1, 3]]), np.where(short[:, None], Q[:, [0, 2, 3]], Q[:, [1, 2, 3]])])
    g = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    if (g * N[F].mean(1)).sum() < 0:
        F, g = F[:, ::-1], -g
    return F[np.linalg.norm(g, axis=1) > 1e-10]


def fill(head, layers, thick=0):
    """Points on the strands, and everything between them and the scalp."""
    clouds = []
    for q in layers:
        P, U = q["P"], q["U"]
        k = P.shape[1]
        P = P - SINK * smooth(np.linspace(0, 1, k) / 0.2)[None, :, None] * U
        fine = np.linspace(0, k - 1, max(k, int(np.ceil(np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1).max() / 0.004))))
        fine = np.broadcast_to(fine, (len(P), len(fine)))
        X, loose = resample(P, fine).reshape(-1, 3), resample(q["free"][..., None], fine).ravel() > 0.02
        clouds.append(X)
        if thick:  # hair that leaves the scalp is a sheet of its own: it gets this thickness, towards the body
            far = np.nonzero((head.gap(X)[0] > 0.012) | (X[:, 2] < head.top - 0.17))[0]
            far = far[np.unique((X[far] / 0.0015).round().astype(int), axis=0, return_index=True)[1]]
            out = resample(U, fine).reshape(-1, 3)[far]
            side, out = unit(np.cross(out, (0, 0, 1.0))), unit(out * (1, 1, 0))
            for t in np.arange(0, thick + 1e-6, 0.002):
                clouds += [(X[far] - t * out + w * side).astype(np.float32) for w in (-0.004, -0.002, 0, 0.002, 0.004)]
        X = X[~loose]
        g, away = head.gap(X)
        ok = g < 0.045
        X, D, g = X[ok], away[ok], g[ok]
        for t in np.arange(0.004, 0.055, 0.004):  # everything between the hair and the scalp, and a little below it
            on = t < g + 0.010
            clouds.append(X[on] - t * D[on])
    return clouds


def body(head, style, rng, budget=14000):
    """The simple hair: vertices, normals, triangles, shade, whether they belong to hair that hangs, the point each one moves with, size of the quads, and the strands."""
    layers, lines = calm(style, rng)
    split = lambda list_: [q for q in ([p for p in list_ if not p.get("tail")], [p for p in list_ if p.get("tail")]) if q]
    fields = []
    for part in split(layers):  # a tail is a body of its own, so that nothing ties it to the neck
        low, field, dense = volume(fill(head, part, getattr(style, "THICK", 0)), [style.solid()] if style.FILLING else [], style.SOFT, style.CLOSE * 0.001)
        slope = np.linalg.norm(np.stack(np.gradient(field, GRID), -1), axis=-1)
        fields.append((low, field, dense, (slope * (np.abs(field) < GRID)).sum() * GRID ** 3 / (2 * GRID)))
    cell = float(np.clip(np.sqrt(2 * sum(f[3] for f in fields) / budget), 0.0035, 0.0075))
    apart, deep = style.APART * 0.001, style.DEEP * 0.001
    out, n = [], 0
    for (low, field, dense, _), part, line in zip(fields, split(layers), split(lines)):
        V, N, Q = nets(field, low, cell)
        line = furrows(line, apart)
        g, _ = head.gap(V)
        amount = deep * smooth(g / 0.014)
        cut = carve(V, line, apart)
        e = 0.0015  # the slope of the furrows turns the normals
        A = unit(np.cross(N, np.where(np.abs(N[:, 2:]) < 0.9, (0, 0, 1.0), (1.0, 0, 0))))
        lean = sum(((carve(V + e * D, line, apart) - carve(V - e * D, line, apart)) / (2 * e) * amount)[:, None] * D for D in (A, np.cross(N, A)))
        V, N = V - (amount * cut)[:, None] * N, unit(N + lean)
        Q = Q[(g[Q] > -0.0025).any(1)]  # what lies under the skin is not seen
        ids, Q = np.unique(Q, return_inverse=True)
        V, N, Q, cut = V[ids], N[ids], Q.reshape(-1, 4), cut[ids] * (amount / deep)[ids]
        hollow = map_coordinates(dense, ((V - low) / GRID).T, order=1) - 0.5
        shade = np.clip((1 - 1.6 * np.maximum(hollow, 0)) * (1 - 0.45 * cut), 0.35, 1)
        out.append((V, N, triangles(V, N, Q) + n, shade, np.full(len(V), bool(part[0].get("tail", style.hang))), V))
        n += len(V)
    return *(np.concatenate(q) for q in zip(*out)), cell, layers
