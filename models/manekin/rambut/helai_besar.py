"""
The low poly hair of the plain mannequin. Every style gets what suits it (LOOKS): a smooth body with fine furrows, as in sederhana.py,
or a cap with locks on it. A lock is a closed tube with a flat back that follows the combing and runs out into a point.
Cap and locks are made from the strands of the detailed style, so outline, length and volume stay the measured ones.
"""

from types import SimpleNamespace

import numpy as np
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates
from scipy.spatial import cKDTree

from helai import resample, smooth, unit
from sederhana import GRID, calm, carve, fill, furrows, nets, triangles, volume

SHORT_HAIR = dict(
    head="locks", tail="locks",  # "locks" or "smooth"
    inset=0.0030, cap=1.0, thick=0.0,  # the cap: how far it lies under the hair, share of the length it has, thickness of hair that hangs free
    lock=0.022, lock_tail=0.024, short=0.032, fat=0.26,  # locks: distance between them on the head and in a tail, the shortest hair that gets one, height against width
    tip=0.0, full=0.45, flick=0.005,  # width of the end (0 = a point), where along the lock it begins to run out, how far the ends swing aside
    above=-1.0, ragged_ends=0.10,  # lowest root of a lock (height on the round of the head, -1 to 1), how unevenly long they are
    step=0.025, wave=0.0, length=0.12,  # distance between the rings of a lock; how far it waves to each side, and the length of one wave
    points_off=False, longer=1.7)  # whether the ends stand off the head; short hair: length of a lock against that of the hair
LONG_HAIR = {**SHORT_HAIR, **dict(lock=0.031, cap=0.84, flick=0.014, full=0.72, above=0.0, ragged_ends=0.16, thick=0.008)}
TIED = {**SHORT_HAIR, **dict(head="smooth", cap=0.89, inset=0.001, full=0.70, flick=0.002, ragged_ends=0.14)}  # combed tight to the tie, only the tail falls into locks
SMOOTH = {**SHORT_HAIR, **dict(head="smooth", tail="smooth")}
LOOKS = {
    "P3": SHORT_HAIR,
    "P7": SMOOTH,  # cropped too short for locks
    "P8": {**SHORT_HAIR, **dict(lock=0.015, short=0.020, fat=0.50, longer=1.25, cap=0.45, points_off=True)},
    "P11": SMOOTH,  # combed flat to the back
    "P12": SMOOTH,  # combed flat to the side
    "P14": SHORT_HAIR,
    "W2": {**LONG_HAIR, **dict(tip=0.72, cap=0.94, ragged_ends=0.05, flick=0.004)},  # cut blunt
    "W6": SMOOTH,  # sleek and cut level
    "W7": {**LONG_HAIR, **dict(step=0.019)},
    "W11": {**TIED, **dict(lock_tail=0.018)},  # close together, or the inside of the tail shows between them
    "W12": TIED,
    "W15": SMOOTH,
    "W18": TIED,
    "W19": {**LONG_HAIR, **dict(step=0.019)},
    "W20": {**LONG_HAIR, **dict(thick=0.010, cap=0.74, lock=0.029)},
    "W21": {**LONG_HAIR, **dict(thick=0.010, cap=0.74, lock=0.032, step=0.018, wave=0.011)},
}


def even(P, k):
    """The strands with k points at even distances."""
    long = np.concatenate([np.zeros((len(P), 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1)
    at = np.array([np.interp(np.linspace(0, l[-1], k), l, np.arange(len(l))) for l in long])
    return resample(P, at), long[:, -1]


def choose(P, apart, path):
    """Numbers of strands that cover the hair evenly: always the one farthest from those already taken, or the one next to it that runs along the head the longest."""
    k = P.shape[1]
    X = P[:, [int(0.15 * k), int(0.5 * k), int(0.8 * k)]] * np.array((0.8, 1, 1))[:, None]
    far = np.sqrt(((X - X[np.argmax(P[:, 0, 2])]) ** 2).sum(-1).mean(1))
    out = [int(far.argmin())]
    far[:] = np.inf
    while True:
        far = np.minimum(far, np.sqrt(((X - X[out[-1]]) ** 2).sum(-1).mean(1)))
        i = int(far.argmax())
        if far[i] < apart:
            return np.array(out)
        close = np.sqrt(((X - X[i]) ** 2).sum(-1).mean(1)) < 0.45 * apart
        out.append(int(np.where(close, path, -1).argmax()))


def locks(style, look, lines, low, field, rng):
    """The broad locks: vertices, normals, triangles, shade, and for every vertex the point of the middle line it belongs to."""
    at = lambda f, X: map_coordinates(f, ((X - low) / GRID).reshape(-1, 3).T, order=1, mode="nearest").reshape(X.shape[:-1])
    slope = [gaussian_filter(g, 2.0) for g in np.gradient(field, GRID)]
    out = lambda X: unit(np.stack([at(g, X) for g in slope], -1) + 1e-9)
    side, high = np.array((-1, -0.6, 0, 0.6, 1.0)), np.array((0, 0.72, 1, 0.72, 0))
    V, N, F, shade, mid, n = [], [], [], [], [], 0
    for q in lines:
        P, long = even(q["P"], 24)
        tail = bool(q.get("tail"))
        apart = look.lock if not tail else look.lock_tail
        ok = (long > look.short) & (style.head.gap(P[:, 12])[0] > 0.0045)
        ok &= look.points_off | (np.quantile(at(field, P[:, 2:22]), 0.8, axis=1) < 0.007)  # not one that strays from the rest
        if not tail:
            ok &= (q["roots"][:, 2] > look.above) & (style.hang | look.points_off | (at(field, P[:, :19]).max(1) < 0.010))
        P, long, g = P[ok], long[ok], style.head.gap(P[ok].reshape(-1, 3))[0].reshape(-1, 24)
        path = (g < 0.045).sum(1) * long / 24
        if not len(P):
            continue
        ids = np.unique(choose(P, apart, path))
        k = int(np.clip(np.ceil(np.median(long[ids]) / look.step), 9, 24))
        P = even(P[ids], 40)[0]
        cut = 1 - look.ragged_ends * rng.uniform(0, 1, len(P)) ** 1.5
        P, long = even(resample(P, cut[:, None] * np.linspace(0, 39, 40)), k)
        t = np.linspace(0, 1, k)
        c = len(P)
        tree, own = cKDTree(P.reshape(-1, 3)), np.repeat(np.arange(c), k)
        d, i = tree.query(P.reshape(-1, 3), k=min(3 * k, c * k))
        near = np.where(own[i] != own[:, None], d, np.inf).min(1).reshape(c, k)
        w = gaussian_filter1d(np.clip(1.75 * near, 0.80 * apart, 1.5 * apart), 1.2, axis=1)
        w *= np.minimum(1, long / 0.05)[:, None] * rng.uniform(0.88, 1.12, c)[:, None]
        w *= (0.15 + 0.85 * smooth(t / 0.36)) * (look.tip + (1 - look.tip) * np.sqrt(np.clip(1 - np.maximum((t - look.full) / (1 - look.full), 0) ** 1.7, 0, 1)))
        if look.points_off:  # straight cones
            w = 2.0 * apart * np.minimum(1, long / 0.05)[:, None] * rng.uniform(0.8, 1.15, c)[:, None] * (1 - t) ** 0.8 * (1 - 0.35 * (1 - smooth(t / 0.25)))
        w[:, -1] = np.where(look.tip > 0.2, w[:, -1], 0.0004)
        thick = np.minimum(look.fat * w, 0.012) * (0.75 + 0.25 * smooth(t / 0.2))
        N0 = gaussian_filter1d(out(P), 1.0, axis=1)
        rank = np.argsort(np.argsort(P[:, 0, 2])) / max(c - 1, 1)  # like tiles: what begins higher up lies on top
        lift = (0.0045 * rank - 0.0015 + rng.uniform(0, 0.0008, c))[:, None] - np.clip(style.head.gap(P[:, k // 8])[0] + 0.001, 0.002, 0.008)[:, None] * (1 - smooth(t / 0.36))
        have = at(field, P)
        P = P + N0 * (lift if look.points_off else np.where(np.abs(have) < 0.02, lift - 0.0015 - have, 0))[..., None]
        T = unit(np.gradient(P, axis=1))
        N0 = unit(N0 - (N0 * T).sum(-1, keepdims=True) * T)
        B = np.cross(T, N0)
        bend = look.flick * rng.uniform(-1, 1, c)[:, None] * np.maximum(t - 0.55, 0) ** 2 / 0.2 * np.minimum(1, long / 0.2)[:, None]
        run = t * long[:, None]
        bend = bend + look.wave * smooth((run - 0.15) / 0.10) * np.sin(2 * np.pi * P[..., 2] / look.length + rng.normal(0, 0.35, c)[:, None])  # neighbours wave together
        P = P + bend[..., None] * B

        def ring(x, h):
            X = P[:, :, None] + (0.5 * w[..., None] * x)[..., None] * B[:, :, None] + (thick[..., None] * h)[..., None] * N0[:, :, None]
            drop = np.clip(at(field, X) - at(field, P)[..., None] - (thick[..., None] * h), 0, 0.35 * w[..., None]) * (np.abs(x) > 0)  # the edges lie down on the round of the head
            return X - drop[..., None] * N0[:, :, None]

        for x, h, tone in ((side, high, 1.0), (side[[4, 2, 0]], np.array((0, -0.3, 0)), 0.55)):
            X, m = ring(x, h), len(x)
            g = np.arange(c * k * m).reshape(c, k, m)
            a, b, e, f = g[:, :-1, :-1], g[:, 1:, :-1], g[:, 1:, 1:], g[:, :-1, 1:]
            Q = np.concatenate([np.stack(z, -1).reshape(-1, 3) for z in ((a, e, b), (a, f, e))])
            v = X.reshape(-1, 3)
            face = np.cross(v[Q[:, 1]] - v[Q[:, 0]], v[Q[:, 2]] - v[Q[:, 0]])
            up = np.repeat(N0[:, :, None] * (1 if m == 5 else -1), m, 2).reshape(-1, 3)
            if (face * up[Q[:, 0]]).sum() < 0:
                Q, face = Q[:, ::-1], -face
            keep = np.linalg.norm(face, axis=1) > 1e-10
            nn = np.zeros_like(v)
            for z in range(3):
                np.add.at(nn, Q[:, z], face)
            V.append(v), N.append(unit(nn + 1e-7 * up)), F.append(Q[keep] + n), mid.append(np.repeat(P[:, :, None], m, 2).reshape(-1, 3))
            light = tone * (0.70 + 0.30 * np.abs(h) ** 0.8 if m == 5 else 1.0) * np.ones(m)
            shade.append((light * (0.72 + 0.28 * smooth(t / 0.3))[None, :, None] * rng.uniform(0.86, 1.0, c)[:, None, None] * np.ones((c, k, m))).ravel())
            n += len(v)
        if look.tip > 0.2:  # a blunt end is closed
            v = np.concatenate([ring(side, high)[:, -1], ring(side[[2]], np.array((-0.3,)))[:, -1]], 1)
            Q = np.concatenate([np.arange(c)[:, None] * 6 + q_ for q_ in ((0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5))])
            f = v.reshape(-1, 3)
            turn = (np.cross(f[Q[:, 1]] - f[Q[:, 0]], f[Q[:, 2]] - f[Q[:, 0]]) * np.tile(T[:, -1], (4, 1))).sum() < 0
            V.append(f), N.append(np.repeat(T[:, -1], 6, 0)), F.append((Q[:, ::-1] if turn else Q) + n), mid.append(np.repeat(P[:, -1], 6, 0)), shade.append(np.full(6 * c, 0.6))
            n += len(f)
    return [np.concatenate(z) for z in (V, N, F, shade, mid)] if V else None


def strands(style, look, rng):
    """The strands to choose the locks from, before sederhana.calm changes the lengths."""
    kept = [q for q in style.layers(rng) if q.get("tail") and not (np.asarray(q["column"]) == 3).all() and q["layer"].mean() > 0.7]
    before = {k: getattr(style, k) for k in ("uneven", "stray", "even", "length")}
    style.uneven, style.stray, style.even = 0.0, 0.0, not look.points_off
    if not style.hang and not style.TIED:  # short hair: a lock takes in the hair that follows on it
        style.length = lambda d, own=style.length: own(d) * look.longer
    out = [style.set(rng, 2600, 0.92, 10, (0,), short=4)] + kept
    for k, v in before.items():
        setattr(style, k, v)
    return out


def body(head, style, code, rng):
    """The hair: vertices, normals, triangles, shade, whether they belong to hair that hangs, the point each one moves with, size of the quads, and the strands."""
    look = SimpleNamespace(**LOOKS[code])
    chosen = strands(style, look, rng)
    layers, lines = calm(style, rng)
    split = lambda list_: [q for q in ([p for p in list_ if not p.get("tail")], [p for p in list_ if p.get("tail")]) if q]
    short = lambda q: {**q, "P": resample(q["P"], np.broadcast_to(np.linspace(0, look.cap * (q["P"].shape[1] - 1), q["P"].shape[1]), q["P"].shape[:2]))}
    make = lambda part: volume(fill(head, part, look.thick), [style.solid()] if style.FILLING else [], style.SOFT, style.CLOSE * 0.001)
    fields = []
    for part in split(layers):  # a tail is a body of its own, so that nothing ties it to the neck
        tail = bool(part[0].get("tail"))
        plain = (look.tail if tail else look.head) == "smooth"
        low, field, dense = make(part)
        low2, inner = low, field
        if not plain:
            if look.cap < 1 and (style.hang or tail or look.points_off):  # the cap ends before the locks do
                low2, inner, _ = make([short(q) for q in part])
            near = np.argwhere(np.abs(inner) < 0.012)
            g = head.gap(low2 + near * GRID)[0]
            inner = inner + look.inset
            inner[tuple(near.T)] -= look.inset * (1 - smooth(g / 0.012))  # thin hair at the hairline stays as it is
        slope = np.linalg.norm(np.stack(np.gradient(inner, GRID), -1), axis=-1)
        fields.append((plain, low, field, dense, low2, inner, (slope * (np.abs(inner) < GRID)).sum() * GRID ** 3 / (2 * GRID)))
    out, n, cells = [], 0, []
    for (plain, low, field, dense, low2, inner, area), part, line, pick in zip(fields, split(layers), split(lines), split(chosen)):
        hangs = bool(part[0].get("tail", style.hang))
        whole = sum(f[-1] for f in fields)
        cell = float(np.clip(np.sqrt(2 * whole / (11000 if plain else 4500)), 0.0035 if plain else 0.0045, 0.0078 if plain else 0.0095))
        cells.append(cell)
        V, N, Q = nets(inner, low2, cell)
        g, away = head.gap(V)
        shut = (g < 0.005) & ((N * away).sum(1) < 0)  # lies on the skin and faces it
        Q = Q[(g[Q] > -0.0025).any(1) & ~shut[Q].all(1)]  # neither that nor what is under the skin is seen
        ids, Q = np.unique(Q, return_inverse=True)
        V, N, Q, g = V[ids], N[ids], Q.reshape(-1, 4), g[ids]
        shade = np.full(len(V), 0.60)
        if plain:
            apart, deep = style.APART * 0.001, style.DEEP * 0.001
            line = furrows(line, apart)
            amount, cut, e = deep * smooth(g / 0.014), carve(V, line, apart), 0.0015
            A = unit(np.cross(N, np.where(np.abs(N[:, 2:]) < 0.9, (0, 0, 1.0), (1.0, 0, 0))))
            lean = sum(((carve(V + e * D, line, apart) - carve(V - e * D, line, apart)) / (2 * e) * amount)[:, None] * D for D in (A, np.cross(N, A)))
            hollow = map_coordinates(dense, ((V - low) / GRID).T, order=1) - 0.5
            shade = np.clip((1 - 1.6 * np.maximum(hollow, 0)) * (1 - 0.45 * cut * amount / deep), 0.35, 1)
            V, N = V - (amount * cut)[:, None] * N, unit(N + lean)
        out.append((V, N, triangles(V, N, Q) + n, shade, np.full(len(V), hangs), V))
        n += len(V)
        made = None if plain else locks(style, look, pick, low, field, rng)
        if made:
            V, N, F, shade, mid = made
            out.append((V, N, F + n, shade, np.full(len(V), hangs), mid))
            n += len(V)
    return *(np.concatenate(q) for q in zip(*out)), max(cells), layers
