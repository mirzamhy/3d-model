"""
Meshes of the plain and the semi-detailed mannequin (needs scipy; no bpy).

Both use the edge loops of the reference body, so the skin weights of the reference apply vertex by vertex.
The plain one gets a new head (rings from a neck loop up to the crown) and closed toes.
"""

import os

import numpy as np
from scipy.spatial import cKDTree

from bodies import polos_field
from field import unit
from quads import FLIP, Builder, Topology, cast, orient, rim, settle, subdivide, symmetrise, twins
from shape import TOE_LOOP, through

HERE = os.path.dirname(os.path.abspath(__file__))
LIDS, LIPS = (6784, 8036), (474, 673)  # a vertex on the loop where the lids / lips meet, and one in the pocket behind it
NECK_LOOP = 797  # a vertex on the neck loop where the plain mannequin leaves the reference mesh


def borrow(V, ref):
    """Skin weights of the nearest reference vertices, blended by distance."""
    d, i = cKDTree(ref["V"]).query(V, k=6)
    w = 1 / (d + 1e-4) ** 2
    return (ref["W"][i] * (w / w.sum(1, keepdims=True))[:, :, None]).sum(1)


def near_crotch(P):
    """1 around the top of the gap between the thighs, fading to 0 about 8 cm away."""
    crotch = P[(np.abs(P[:, 0]) < 1e-6) & (P[:, 2] > 0.35 * P[:, 2].max()), 2].min()
    r = np.linalg.norm((P - (0, -0.01, crotch)) / (0.05, 0.09, 0.05), axis=1) / (P[:, 2].max() / 1.78)
    return np.clip(1.6 - r, 0, 1)


def seal(V, F, topo, start, inside, size, gap=0.0004):
    """Close an opening (eyelids, lips): drop the pocket behind an edge loop, press its two sides together and
    fill the hair-thin slit with one row of quads. Returns the faces to drop and the faces to add."""
    L = np.array(next(L for L in (topo.loop(start, b) for b in topo.nb[start]) if L and len(L) == size))
    n = size // 2  # the row is n - 1 quads long; its ends sit in the corners
    sides = lambda i: (L[(i + np.arange(n)) % size], L[(i - 1 - np.arange(n)) % size])
    a, b = sides(min(range(size), key=lambda i: np.linalg.norm(V[sides(i)[0]] - V[sides(i)[1]], axis=1).sum()))
    d = V[b] - V[a]
    r = np.linalg.norm(d, axis=1)[:, None]
    mid, half = 0.5 * (V[a] + V[b]), 0.5 * np.minimum(r, gap) * d / r
    ease = np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / 2)[:, None]  # the corners stay where they are
    V[a], V[b] = V[a] + (mid - half - V[a]) * ease, V[b] + (mid + half - V[b]) * ease
    gone = topo.beyond(L.tolist(), inside)
    fill = np.stack([a[:-1], a[1:], b[1:], b[:-1]], axis=1)
    return gone, fill


def detailed(gender):
    """The measured body with ears, nose, lips and closed eyelids. Lids and lips are sealed: there is nothing behind them."""
    ref = np.load(os.path.join(HERE, f"reference_{gender}.npz"))
    V, F, W, twin = ref["V"].copy(), ref["F"], ref["W"].astype(float), ref["twin"]
    field, topo = polos_field(gender), Topology(F)
    gone, fills = set(), []
    for start, inside, size in ((*LIDS, 28), (*twin[list(LIDS)], 28), (*LIPS, 38)):
        g, fill = seal(V, F, topo, int(start), int(inside), size)
        gone |= g
        fills.append(fill)
    V = 0.5 * (V + V[twin] * FLIP)
    F = np.concatenate([F[[i for i in range(len(F)) if i not in gone]]] + fills)
    used = np.unique(F)
    new = -np.ones(len(V), int)
    new[used] = np.arange(len(used))
    V, W, F = V[used], W[used], new[F]
    F = orient(F, V)  # raises if the skin is not closed
    w = near_crotch(V)
    i = np.nonzero(w > 0)[0]
    V[i] += (field.project(V[i], None, 6, 0.01) - V[i]) * np.minimum(1, 1.5 * w[i, None])
    tw = new[twin[used]]
    V = symmetrise(V, tw)
    return dict(V=V, F=F, W=W, twin=tw, fresh=np.zeros(len(V)), field=field, bones=ref["bones"], J=dict(zip(ref["joints"].tolist(), ref["J"])))


def finish_detailed(m):
    """One subdivision step that keeps passing through the measured points."""
    _, _, P = through(m["V"], m["F"], 1)
    V, F, fresh, W, twin = subdivide(P, m["F"], m["fresh"], m["W"], m["twin"])
    V = symmetrise(V, twin)
    V[twin == np.arange(len(V)), 0] = 0
    V[:, 2] = flat_sole(V[:, 2], 0.0010, 0.0050)
    return dict(m, V=V, F=F, W=W, twin=twin, fresh=fresh)


def plain(gender):
    ref = np.load(os.path.join(HERE, f"reference_{gender}.npz"))
    J = dict(zip(ref["joints"].tolist(), ref["J"]))
    V, F, W, twin = ref["V"], ref["F"], ref["W"].astype(float), ref["twin"]
    field = polos_field(gender)
    k = V[:, 2].max() / 1.78
    topo = Topology(F)

    def loop_at(v, want, first):
        """Loop through v, starting at its frontmost (neck) or lowest inner corner, running towards +x first."""
        for b in topo.nb[v]:
            L = topo.loop(v, b)
            if L and len(L) == want and first(L):
                return L
        raise ValueError(f"no loop of {want} at vertex {v}")

    neck = loop_at(NECK_LOOP, 42, lambda L: V[L[1], 0] > 0)
    toe = loop_at(TOE_LOOP, 32, lambda L: np.ptp(V[L][:, 1]) < 0.05)
    toe_r = [int(twin[i]) for i in toe]
    crown = int(np.argmax(V[:, 2]))
    feet = np.nonzero(ref["part"] == "foot")[0]
    tip = int(feet[np.argmin(V[feet, 1] + 10 * (V[feet, 0] < 0))])
    drop = topo.beyond(neck, crown) | topo.beyond(toe, tip) | topo.beyond(toe_r, int(twin[tip]))
    keep = np.array([i for i in range(len(F)) if i not in drop])
    used = np.unique(F[keep])
    new = -np.ones(len(V), int)
    new[used] = np.arange(len(used))
    b = Builder(V[used], new[F[keep]])

    # Head: rings around an axis that climbs from the middle of the neck to the middle of the egg
    L = V[neck]
    c0, chin, top = L.mean(0) * (0, 1, 1), J["chin"], V[:, 2].max()
    c1 = np.array((0, J["head"][1] + 0.002, chin[2] + 0.53 * (top - chin[2])))
    a = L - c0
    ang = np.arctan2(a[:, 0], -a[:, 1])
    even = np.where(np.arange(42) <= 21, np.arange(42), np.arange(42) - 42) * np.pi / 21
    tilt = (L[21, 2] - L[0, 2]) / (L[21, 1] - L[0, 1])
    ring = [int(new[i]) for i in neck]
    n = 17
    for j in range(1, n + 1):
        t = j / n
        o = c0 + (c1 - c0) * min(1.0, t * 1.6)
        w = ang + (even - ang) * min(1.0, 2 * t)
        rise = np.radians(-4 + 62 * max(0.0, (t - 0.55) / 0.45))
        d = np.stack([np.sin(w), -np.cos(w), -np.cos(w) * tilt * max(0.0, 1 - 2.2 * t) * 1.0], axis=1)
        d = d / np.linalg.norm(d, axis=1)[:, None] * np.cos(rise) + (0, 0, np.sin(rise))
        ring = b.ring(ring, cast(field, o, d / np.linalg.norm(d, axis=1)[:, None]))
    b.cap(ring[-5:] + ring[:-5], 10, 11)

    head = list(b.new)

    # Toes: one closed front shaped like half a capsule along the line of the toe tips, joined to the ball of the foot
    fwd, up = unit((J["toe_tip"] - J["ankle"]) * (1, 1, 0)), np.array((0, 0, 1.0))
    out = np.cross(fwd, up)
    base = J["ankle"] * (1, 1, 0)
    pts = V[feet][V[feet, 0] > 0]
    s, u = (pts - base) @ fwd, (pts - base) @ out
    front = s > (V[toe] @ fwd).max() - base @ fwd
    ends = np.array((u[front].min() + 0.011 * k, u[front].max() - 0.010 * k))
    us = np.linspace(*ends, 9)
    probe = np.arange(s[front].min(), s.max() + 0.01, 0.0005)  # how far forward the closed foot reaches at each column
    tips = np.array([probe[field(base + q * out + probe[:, None] * fwd + 0.0115 * k * up) < 0].max() for q in us])
    tips = np.minimum(np.convolve(np.pad(tips, 1, "edge"), (0.25, 0.5, 0.25), "valid") - 0.013 * k, tips - 0.009 * k)
    P = V[toe]
    u0, z0 = (P - base) @ out, P[:, 2]
    first = min(range(32), key=lambda i: abs(z0[i] - z0[(i + 12) % 32]) + abs(z0[(i + 16) % 32] - z0[(i + 28) % 32]) + 9 * (z0[i] < z0[(i + 16) % 32]))
    order = [(first + i) % 32 for i in range(32)]
    way = 1 if u0[first] < u0[(first + 12) % 32] else -1
    spine = base + us[::way, None] * out + tips[::way, None] * fwd + 0.0115 * k * up
    e = unit(spine[-1] - spine[0])
    ahead = fwd - e * (fwd @ e)
    ahead = unit(ahead)
    grid = np.zeros((13, 5, 3))
    for x in range(13):
        az = np.radians(np.interp(x, (0, 3, 9, 12), (-80, 0, 0, 80)))
        o = spine[int(np.clip(x - 2, 0, 8))]
        el = np.radians((74, 38, 0, -38, -74))[:, None]
        d = np.cos(el) * (np.cos(az) * ahead + np.sin(az) * e) + np.sin(el) * up
        grid[x] = cast(field, o, d)
    last = np.array([grid[q] for q in rim(12, 4)])
    for side in (1, -1):
        ring = [int(new[(toe if side > 0 else toe_r)[i]]) for i in order]
        m = np.array((side, 1, 1))
        for t in np.linspace(0, 1, 6)[1:]:
            q = P[order] + (last - P[order]) * t
            ring = b.ring(ring, (field.project(q, None, 8, 0.004) if t < 1 else q) * m)
        b.cap(ring, 12, 4, grid * m)

    P, Q = np.array(b.v), np.array(b.f)
    Q = orient(Q, P)
    fresh = np.zeros(len(P))
    fresh[head] = 1
    fresh = np.maximum(fresh, near_crotch(P))
    P[np.abs(P[:, 0]) < 1e-7, 0] = 0
    tw = twins(P)
    P = symmetrise(P, tw)
    P = symmetrise(field.project(P, None, 6, 0.01), tw)
    P = settle(P, Q, fresh, tw, field, 100)
    wt = W[used]
    wt = np.concatenate([wt, borrow(P[len(used):], ref)])
    return dict(V=P, F=Q, W=wt, twin=tw, fresh=fresh, field=field, bones=ref["bones"], J=J)


def flat_sole(z, z0=0.0015, z1=0.0080):
    """Press everything below z0 flat onto the floor, easing in below z1."""
    u, c = np.clip((z - z0) / (z1 - z0), 0, 1), z0 / z1
    return np.where(z < z1, z1 * u * u * (2 + c - (1 + c) * u), z)


def finish(m, rounds=3):
    """One subdivision step, projected onto the body surface."""
    V, F, fresh, W, twin = subdivide(m["V"], m["F"], m["fresh"], m["W"], m["twin"])
    f = m["field"]
    V = symmetrise(f.project(V, None, 6, 0.01), twin)
    V = settle(V, F, np.full(len(V), 0.35), twin, f, rounds)
    V[twin == np.arange(len(V)), 0] = 0
    V[:, 2] = flat_sole(V[:, 2])
    return dict(m, V=V, F=F, W=W, twin=twin, fresh=fresh)
