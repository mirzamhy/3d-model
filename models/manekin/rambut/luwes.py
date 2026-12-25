"""
Swing of hanging hair, 60 poses per second: every lock is a chain with weight that swings freely, holds on to its neighbours and is kept off the
skin by the hair itself (points spread over all of it, not only the middle of the locks) in small steps between the poses.
swing(file, ch, clip, hair) -> world turns of the bones (frames, bones, 3, 3) and of the head. file: glb.File of the mannequin, ch: ayun.Chains,
hair: points in the rest pose, their joints (0 = head, then the bones) and weights; speed: of the floor in clips on the spot, metres per second.
"""

import numpy as np
from numba import njit
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from scipy.spatial import cKDTree

import ayun
from ayun import smooth, turns, unit

FPS, SUB = 60, 8  # poses per second, small steps between them
AIR = 1.6  # per second: how fast air stops a lock
INNER = 5.0  # per second: how fast a point takes over the speed of the hair next to it
SPRING, EASE = 9.0, 0.24  # Hz for a stiffness of 1, and share of critical damping: the roots spring back, the ends hang loose
GUST = 0.40  # how much the wind of walking and running comes and goes, share of its speed
LEE = 0.45  # share of that wind that reaches the hair behind the head
GRIP = 0.22  # friction on skin
BEND = np.radians(32)  # more than at rest, from one bone to the next
STEP = 0.012  # metres: the skin moves no further between two looks at what is nearest
FLING = 150.0  # metres per second squared a push can give at most
JUMP = 0.008  # metres per pose squared: a lock that changes its speed faster than this is eased
FLOOR = 0.022  # metres above the ground, for the middle of a lock
NEAR = 0.16  # metres from the middle of a lock: further skin does not count
AWAY = 0.0025  # metres the hair stays off the skin, or as much as at rest where that is less


@njit(cache=True)
def within(P, x, far):
    """Which points P lie closer than `far` to a node of a chain."""
    x = x.copy().reshape(-1, 3)
    out = np.zeros(len(P), np.bool_)
    for i in range(len(P)):
        for j in range(len(x)):
            if (P[i, 0] - x[j, 0]) ** 2 + (P[i, 1] - x[j, 1]) ** 2 + (P[i, 2] - x[j, 2]) ** 2 < far * far:
                out[i] = True
                break
    return out


@njit(cache=True)
def frames_of(x, R, rest):
    """Turn of every bone from the rest pose, passed down the lock without twist."""
    c, k = rest.shape[0], rest.shape[1]
    Q = np.empty((c, k, 3, 3))
    for a in range(c):
        B = R.copy()
        for j in range(k):
            u0 = B[0, 0] * rest[a, j, 0] + B[0, 1] * rest[a, j, 1] + B[0, 2] * rest[a, j, 2]
            u1 = B[1, 0] * rest[a, j, 0] + B[1, 1] * rest[a, j, 1] + B[1, 2] * rest[a, j, 2]
            u2 = B[2, 0] * rest[a, j, 0] + B[2, 1] * rest[a, j, 1] + B[2, 2] * rest[a, j, 2]
            w0, w1, w2 = x[a, j + 1, 0] - x[a, j, 0], x[a, j + 1, 1] - x[a, j, 1], x[a, j + 1, 2] - x[a, j, 2]
            m = max(np.sqrt(w0 * w0 + w1 * w1 + w2 * w2), 1e-9)
            w0, w1, w2 = w0 / m, w1 / m, w2 / m
            f = 1 / max(1 + u0 * w0 + u1 * w1 + u2 * w2, 0.02)
            v0, v1, v2 = u1 * w2 - u2 * w1, u2 * w0 - u0 * w2, u0 * w1 - u1 * w0
            D = np.empty((3, 3))
            e = 1 - f * (v0 * v0 + v1 * v1 + v2 * v2)
            D[0, 0], D[0, 1], D[0, 2] = e + f * v0 * v0, f * v0 * v1 - v2, f * v0 * v2 + v1
            D[1, 0], D[1, 1], D[1, 2] = f * v0 * v1 + v2, e + f * v1 * v1, f * v1 * v2 - v0
            D[2, 0], D[2, 1], D[2, 2] = f * v0 * v2 - v1, f * v1 * v2 + v0, e + f * v2 * v2
            T = np.empty((3, 3))
            for p in range(3):
                for q in range(3):
                    T[p, q] = D[p, 0] * B[0, q] + D[p, 1] * B[1, q] + D[p, 2] * B[2, q]
            B = T
            Q[a, j] = B
    return Q


@njit(cache=True)
def place(x, Q, R, at, V, J, W, X):
    """Hair points for the chains x; R, at: turn and shift of the head."""
    k = Q.shape[1]
    y = np.zeros(V.shape)
    for i in range(len(V)):
        for q in range(4):
            w = W[i, q]
            if w <= 0:
                continue
            b = J[i, q] - 1
            if b < 0:
                for p in range(3):
                    y[i, p] += w * (R[p, 0] * V[i, 0] + R[p, 1] * V[i, 1] + R[p, 2] * V[i, 2] + at[p])
            else:
                a, j = b // k, b % k
                d0, d1, d2 = V[i, 0] - X[a, j, 0], V[i, 1] - X[a, j, 1], V[i, 2] - X[a, j, 2]
                for p in range(3):
                    y[i, p] += w * (Q[a, j, p, 0] * d0 + Q[a, j, p, 1] * d1 + Q[a, j, p, 2] * d2 + x[a, j, p])
    return y


@njit(cache=True)
def hold(x, long, near, side, least, rounds):
    """Lengths stay, neighbours keep their distance within limits, and no joint folds sharply. The first nodes stay where they are."""
    c, k = long.shape
    for r in range(rounds):
        for a in range(c - 1):
            if side[a] <= 0:
                continue
            for j in range(1, k + 1):
                e0, e1, e2 = x[a + 1, j, 0] - x[a, j, 0], x[a + 1, j, 1] - x[a, j, 1], x[a + 1, j, 2] - x[a, j, 2]
                m = max(np.sqrt(e0 * e0 + e1 * e1 + e2 * e2), 1e-9)
                want = min(max(m, 0.72 * near[a, j]), 1.18 * near[a, j])
                f = 0.5 * side[a] * (m - want) / m
                x[a, j, 0] += f * e0; x[a, j, 1] += f * e1; x[a, j, 2] += f * e2
                x[a + 1, j, 0] -= f * e0; x[a + 1, j, 1] -= f * e1; x[a + 1, j, 2] -= f * e2
        for a in range(c):
            for j in range(k - 1):
                e0, e1, e2 = x[a, j + 2, 0] - x[a, j, 0], x[a, j + 2, 1] - x[a, j, 1], x[a, j + 2, 2] - x[a, j, 2]
                m = np.sqrt(e0 * e0 + e1 * e1 + e2 * e2)
                if m < least[a, j]:
                    f = (least[a, j] - m) / max(m, 1e-6)
                    g = 0.0 if j == 0 else 0.5
                    x[a, j, 0] -= g * f * e0; x[a, j, 1] -= g * f * e1; x[a, j, 2] -= g * f * e2
                    x[a, j + 2, 0] += (1 - g) * f * e0; x[a, j + 2, 1] += (1 - g) * f * e1; x[a, j + 2, 2] += (1 - g) * f * e2
            for j in range(k):
                e0, e1, e2 = x[a, j + 1, 0] - x[a, j, 0], x[a, j + 1, 1] - x[a, j, 1], x[a, j + 1, 2] - x[a, j, 2]
                m = max(np.sqrt(e0 * e0 + e1 * e1 + e2 * e2), 1e-9)
                f = (m - long[a, j]) / m
                g = 0.0 if j == 0 else 0.5
                x[a, j, 0] += g * f * e0; x[a, j, 1] += g * f * e1; x[a, j, 2] += g * f * e2
                x[a, j + 1, 0] -= (1 - g) * f * e0; x[a, j + 1, 1] -= (1 - g) * f * e1; x[a, j + 1, 2] -= (1 - g) * f * e2


@njit(cache=True)
def exact(x, long):
    for a in range(long.shape[0]):
        for j in range(long.shape[1]):
            e = x[a, j + 1] - x[a, j]
            x[a, j + 1] = x[a, j] + e * (long[a, j] / max(np.sqrt((e * e).sum()), 1e-9))


@njit(cache=True)
def off(x, y, y0, J, W, U, P, N, D, room, grip, k, far):
    """Pushes the nodes so that the hair points y come off the skin; y0: where they were, D: how the skin moved since. P, N: nearest skin points. Returns the deepest."""
    c = x.shape[0]
    go, much = np.zeros(x.shape), np.zeros(x.shape[:2])
    worst = 0.0
    for i in range(len(y)):
        total, n0, n1, n2, s, least = 0.0, 0.0, 0.0, 0.0, 0.0, 1e9
        t0, t1, t2 = 0.0, 0.0, 0.0
        for q in range(P.shape[1]):
            d0, d1, d2 = y[i, 0] - P[i, q, 0], y[i, 1] - P[i, q, 1], y[i, 2] - P[i, q, 2]
            d = d0 * d0 + d1 * d1 + d2 * d2
            least = min(least, d)
            w = 1 / (d + 1e-5)
            total += w
            s += w * (d0 * N[i, q, 0] + d1 * N[i, q, 1] + d2 * N[i, q, 2])
            n0 += w * N[i, q, 0]; n1 += w * N[i, q, 1]; n2 += w * N[i, q, 2]
            t0 += w * D[i, q, 0]; t1 += w * D[i, q, 1]; t2 += w * D[i, q, 2]
        if least > far * far:
            continue
        s /= total
        m = max(np.sqrt(n0 * n0 + n1 * n1 + n2 * n2), 1e-9)
        n0, n1, n2 = n0 / m, n1 / m, n2 / m
        push = room[i] - s
        if push <= 0:
            continue
        worst = max(worst, push)
        p0, p1, p2 = push * n0, push * n1, push * n2
        if grip > 0:  # along the skin: held back by rubbing
            r0, r1, r2 = y[i, 0] - y0[i, 0] - t0 / total, y[i, 1] - y0[i, 1] - t1 / total, y[i, 2] - y0[i, 2] - t2 / total
            z = r0 * n0 + r1 * n1 + r2 * n2
            r0, r1, r2 = r0 - z * n0, r1 - z * n1, r2 - z * n2
            f = min(1.0, grip * push / max(np.sqrt(r0 * r0 + r1 * r1 + r2 * r2), 1e-9))
            p0 -= f * r0; p1 -= f * r1; p2 -= f * r2
        square = 0.0
        for q in range(4):
            if J[i, q] > 0 and W[i, q] > 0:
                j, u, w = (J[i, q] - 1) % k, U[i, q], W[i, q]
                square += (w * u) ** 2 + ((w * (1 - u)) ** 2 if j > 0 else 0.0)
        if square < 0.02:  # held by the head
            continue
        for q in range(4):
            if J[i, q] > 0 and W[i, q] > 0:
                a, j, u, w = (J[i, q] - 1) // k, (J[i, q] - 1) % k, U[i, q], W[i, q]
                for e in range(2):
                    h = j + e
                    f = w * (u if e else 1 - u)
                    if h == 0 or f < 1e-3:
                        continue
                    g = f / square
                    # of all points that push a node the deepest counts most: sums would throw it
                    v = f * push
                    go[a, h, 0] += v * g * p0; go[a, h, 1] += v * g * p1; go[a, h, 2] += v * g * p2
                    much[a, h] += v
    for a in range(c):
        for j in range(1, k + 1):
            if much[a, j] > 0:
                for p in range(3):
                    x[a, j, p] += go[a, j, p] / much[a, j]
    return worst


@njit(cache=True)
def step(x, v, goal, slip, R, at, h, K, Z, long, near, side, least, rest, X, V, J, W, U, P, N, D, room, y0, air, inner, grip, wind):
    """One small step of time."""
    c, k = long.shape
    x0 = x.copy()
    mean = np.zeros(x.shape)
    for a in range(c):
        for j in range(1, k + 1):
            m = 0
            for b, i in ((a, j - 1), (a, j + 1), (a - 1, j), (a + 1, j)):
                if b < 0 or b >= c or i < 1 or i > k or (b < a and side[b] <= 0) or (b > a and side[a] <= 0):
                    continue
                m += 1
                for p in range(3):
                    mean[a, j, p] += v[b, i, p]
            for p in range(3):
                mean[a, j, p] = mean[a, j, p] / m if m else v[a, j, p]
    for a in range(c):
        for j in range(1, k + 1):
            for p in range(3):
                q = v[a, j, p]
                q += h * (inner * (mean[a, j, p] - q) - air * (q - wind[a, j, p]) + K[a, j] * (goal[a, j, p] - x[a, j, p]) - Z[a, j] * (q - slip[a, j, p]))
                if p == 2:
                    q -= h * 9.81
                v[a, j, p] = q
            m = np.sqrt((v[a, j] ** 2).sum())
            if m > 7.0:
                v[a, j] *= 7.0 / m
            x[a, j] += h * v[a, j]
    x[:, 0] = goal[:, 0]
    for r in range(4):
        hold(x, long, near, side, least, 2)
        y = place(x, frames_of(x, R, rest), R, at, V, J, W, X)
        off(x, y, y0, J, W, U, P, N, D, room, grip, k, 0.30)
    hold(x, long, near, side, least, 1)
    x[:, 1:, 2] = np.maximum(x[:, 1:, 2], FLOOR)
    for a in range(c):  # what the skin and the neighbours push moves a lock, but does not fling it away
        for j in range(1, k + 1):
            g = (x[a, j] - x0[a, j]) / h - v[a, j]
            v[a, j] += g * min(1.0, FLING * h / max(np.sqrt((g ** 2).sum()), 1e-9))


def spread(ch, V, J, W, gap, want=1300):
    """Points all over the hair: of every small patch the ones closest to the skin, the ones furthest out and some between."""
    own = np.where(J > 0, W, 0)
    i = own.argmax(1)
    b = J[np.arange(len(J)), i] - 1
    a, j = b // ch.k, b % ch.k
    along = ((V - ch.X[a, j]) * ch.axes[a, j][..., 1]).sum(1) / ch.len[a, j]
    out = ((V - ch.X[a, j]) * ch.axes[a, j][..., 0]).sum(1)
    cell = (a * ch.k + j) * 12 + np.clip((along * 3).astype(int), 0, 2) * 4 + np.clip(((out / 0.02) + 2).astype(int), 0, 3)
    order = np.lexsort((gap, cell))
    start = np.r_[0, np.nonzero(np.diff(cell[order]))[0] + 1, len(order)]
    each = max(3, want // max(len(start) - 1, 1))
    pick = [order[p + np.unique(np.linspace(0, 1, each) ** 1.7 * (q - p - 1)).astype(int)] for p, q in zip(start[:-1], start[1:])]
    return np.unique(np.concatenate(pick))


def ready(file, ch, hair):
    """What does not depend on the clip."""
    V, J, W = (np.asarray(q) for q in hair)
    J, W, V = J.astype(np.int64), W.astype(float), V.astype(float)
    low = file.V[:, 2] > ch.X[..., 2].min() - 0.40
    body = [q[low] for q in (file.V, file.N, file.J, file.W)]
    tree = cKDTree(body[0])
    d, i = tree.query(V, k=3)
    gap = ((V[:, None] - body[0][i]) * body[1][i]).sum(-1).max(1)
    c, j = np.divmod(np.maximum(J - 1, 0), ch.k)
    rest = ch.seg / ch.len[..., None]
    U = np.clip(((V[:, None] - ch.X[c, j]) * rest[c, j]).sum(-1) / ch.len[c, j], 0, 1)
    loose = (np.where(J > 0, W * np.where(j == 0, U, 1), 0)).sum(1) > 0.12  # what the head holds cannot be helped by the swing
    keep = np.nonzero(loose & (gap > 0.0005))[0]
    return dict(body=body, V=V[keep], J=J[keep], W=W[keep], U=U[keep], gap=gap[keep], room=np.minimum(AWAY, gap[keep]))


def tidy(R):
    """A mean of two turns made a turn again."""
    u, _, w = np.linalg.svd(R)
    return u @ w


def skin(body, m):
    V, N, J, W = body
    T = np.einsum("nk,nkab->nab", W, m[J])
    return np.einsum("nab,nb->na", T[:, :, :3], V) + T[:, :, 3], unit(np.einsum("nab,nb->na", T[:, :, :3], N))


def headwind(ch, speed, long):
    """Wind for a clip of `long` seconds that walks or runs on the spot, coming from the front in gusts that fit the clip: time -> metres per second for every node."""
    if not speed:
        still = np.zeros(ch.X.shape)
        return lambda t: still
    rng = np.random.default_rng(5)
    times = np.unique(np.clip(np.rint(np.array((1.1, 1.9, 2.9, 4.1)) * long), 1, None))  # so often per clip, or it would jump where the clip begins again
    phase = rng.uniform(0, 2 * np.pi, (len(times), 3))
    behind = smooth((ch.X[..., 1] - ch.X[:, :1, 1].mean()) / 0.06 + 0.5)
    lag = 0.9 * np.arange(ch.c)[:, None] + 2.0 * np.arange(ch.k + 1)[None] / ch.k  # every lock a little later than the one next to it, the ends after the roots

    def at(t):
        a = [sum(np.cos(2 * np.pi * m * t / long + phase[q, p] - lag) for q, m in enumerate(times)) / np.sqrt(len(times)) for p in range(3)]
        w = np.stack([0.7 * GUST * a[0], 1 + GUST * a[1], 0.4 * GUST * a[2]], -1)
        return speed * (1 - (1 - LEE) * behind)[..., None] * w

    return at


def swing(file, ch, clip, hair, speed=0.0, seconds=2.5):
    M = file.play(clip, FPS)
    n, head = len(M) - 1, file.names.index(ch.parent)
    r = ready(file, ch, hair)
    pick = spread(ch, r["V"], r["J"], r["W"], r["gap"])
    V, J, W, U, room = (np.ascontiguousarray(r[q][pick]) for q in ("V", "J", "W", "U", "room"))
    rest = ch.seg / ch.len[..., None]
    near = np.linalg.norm(np.diff(ch.X, axis=0), axis=2) if ch.c > 1 else np.zeros((1, ch.k + 1))
    side = np.broadcast_to(np.asarray(ch.side, float), (max(ch.c - 1, 1), 1))[:, 0].copy() if np.size(ch.side) > 1 else np.full(max(ch.c - 1, 1), float(np.ravel(ch.side)[0]))
    most = np.arccos(np.clip((rest[:, 1:] * rest[:, :-1]).sum(-1), -1, 1)) + BEND
    p, q = ch.len[:, :-1], ch.len[:, 1:]
    least = np.sqrt(p * p + q * q + 2 * p * q * np.cos(most))
    f = SPRING * np.sqrt(np.broadcast_to(ch.stiff, (ch.c, ch.k))) * 2 * np.pi
    K, Z = np.zeros((ch.c, ch.k + 1)), np.zeros((ch.c, ch.k + 1))
    K[:, 1:], Z[:, 1:] = f * f, 2 * EASE * f
    ease = min(24, n // 2)
    warm = max(int(np.ceil(seconds * FPS / n)), 1) * n if n < seconds * FPS else int(seconds * FPS) + ease
    order = [t % n for t in range(-warm, n + 1)]
    # before that the mannequin goes from its rest pose, in which the hair lies right, to where the clip begins: hair that starts inside the body stays there
    rise, still = 45, np.eye(3, 4)[None]
    M = np.concatenate([M, still + smooth(np.minimum(np.arange(rise) / (rise - 5), 1))[:, None, None, None] * (M[order[0]] - still)])
    M[n + 1:, head, :, :3] = tidy(M[n + 1:, head, :, :3])
    start = [n + 1 + q for q in range(rise)]
    A = M[:, head]
    carry = lambda a, X: X @ a[:, :3].T + a[:, 3]
    wind = headwind(ch, speed, n / FPS)
    x, v = carry(A[start[0]], ch.X), np.zeros(ch.X.shape)
    P0, N0 = skin(r["body"], M[start[0]])
    out, h = [x.copy()], 1 / FPS / SUB
    path = start + order
    for s, t in zip(path[:-1], path[1:]):
        P1, N1 = skin(r["body"], M[t])
        a, b = A[s], A[t]
        # only skin the hair can reach in this pose; the bound is wider than the hair and the skin together move in it
        close = within(P0, x, NEAR) | within(P1, x, NEAR)
        if close.sum() < 50:
            close[:] = True
        S0, S1, L0, L1 = P0[close], P1[close], N0[close], N1[close]
        parts = int(np.clip(np.ceil(np.linalg.norm(S1 - S0, axis=1).max(initial=0) / STEP), 1, SUB))
        before = carry(a, ch.X)
        done = -1
        Q = None
        for u in range(1, SUB + 1):
            g, g0 = u / SUB, (u - 1) / SUB
            part = min(int(g0 * parts), parts - 1)
            if part != done:
                e = (part + 0.5) / parts
                tree, done = cKDTree(S0 + e * (S1 - S0) if parts > 1 else S1, balanced_tree=False, compact_nodes=False), part
            c = a + (b - a) * g
            c[:, :3] = tidy(c[:, :3])
            goal = carry(c, ch.X)
            R0 = a[:, :3] + (b - a)[:, :3] * g0
            y0 = place(x, frames_of(x, np.ascontiguousarray(R0), rest), np.ascontiguousarray(R0), a[:, 3] + (b - a)[:, 3] * g0, V, J, W, ch.X)
            if u == 1 or i is None:
                i, seen_at = tree.query(y0, k=5)[1], y0.copy()
            else:  # the nearest skin points stay the nearest while a hair point hardly moves over the skin
                here = y0 - (S1 - S0)[i[:, 0]] * g0
                moved = np.nonzero(((here - seen_at) ** 2).sum(1) > 0.0025 ** 2)[0]
                if len(moved):
                    i[moved] = tree.query(y0[moved], k=5)[1]
                    seen_at[moved] = y0[moved] - (S1 - S0)[i[moved, 0]] * g0
            D = S1[i] - S0[i]
            nn = L0[i] + g * (L1[i] - L0[i])
            step(x, v, goal, (goal - before) / h, np.ascontiguousarray(c[:, :3]), c[:, 3].copy(), h, K, Z, ch.len, near, side, least, rest, ch.X, V, J, W, U, S0[i] + g * D, nn, D / SUB, room, y0, AIR, INNER, GRIP, wind(((t if t <= n else 0) - 1 + g) / FPS))
            before = goal
        P0, N0 = P1, N1
        out.append(x.copy())
    out = np.array(out[rise:])
    M, A = M[:n + 1], A[:n + 1]
    R = A[:, :, :3]
    seen = np.einsum("tba,tckb->tcka", R[order], np.diff(out, axis=2))
    pre, seen = seen[warm - ease:warm + 1], seen[warm:]
    f = smooth(np.arange(ease + 1) / ease)[:, None, None, None]
    seen[n - ease:] = (1 - f) * seen[n - ease:] + f * pre  # the poses before the start and before the end are the same: one goes over into the other
    seen = unit(seen[:n])
    seen = unit(gaussian_filter1d(seen, 0.9, axis=0, mode="wrap"))
    seen = calm(seen, ch)
    X = lift(ch, r, M, A, seen, near, side, least)
    G = np.einsum("tcjab,cjbd->tcjad", turns(ch, R, unit(np.diff(X, axis=2))), ch.axes)
    return G.reshape(n + 1, ch.c * ch.k, 3, 3), R


def calm(seen, ch):
    """Eases single jumps over the poses around them; the rest of the swing stays as it is."""
    for _ in range(12):
        q = np.cumsum(seen * ch.len[..., None], 2)
        jump = np.linalg.norm(np.roll(q, -1, 0) - 2 * q + np.roll(q, 1, 0), axis=-1).max(2)
        if jump.max() < 1.2 * JUMP:
            break
        w = maximum_filter1d(np.clip(jump / JUMP - 1, 0, 1), 7, axis=0, mode="wrap")
        w = gaussian_filter1d(w, 2.0, axis=0, mode="wrap")[..., None, None]
        seen = unit((1 - w) * seen + w * gaussian_filter1d(seen, 2.0, axis=0, mode="wrap"))
    return seen


def lift(ch, r, M, A, seen, near, side, least, rounds=14):
    """Last look at far more of the hair, in every pose: what still dips in is lifted out, evenly over the poses around it."""
    n = len(seen)
    pick = np.union1d(spread(ch, r["V"], r["J"], r["W"], r["gap"], 5000), np.random.default_rng(0).permutation(len(r["V"]))[:8000])
    take = lambda pick: [np.ascontiguousarray(r[q][pick]) for q in ("V", "J", "W", "U")] + [np.minimum(r["room"][pick], 0.0015)]
    V, J, W, U, room = take(pick)
    rest = ch.seg / ch.len[..., None]
    R = [np.ascontiguousarray(a[:, :3]) for a in A]
    X = np.empty((n + 1, ch.c, ch.k + 1, 3))

    def nodes(t, d):
        root = ch.X[:, 0] @ R[t].T + A[t, :, 3]
        return np.concatenate([root[:, None], root[:, None] + np.cumsum(unit(d) * ch.len[..., None], 1)], 1)

    for t in range(n):
        X[t] = nodes(t, seen[t] @ R[t].T)
    todo, near_by, watch, found = np.arange(n), {}, {}, {}

    def stray(t):
        """All of the hair in one pose: what is in the skin although the picked points are not."""
        P, N = near_by[t]
        tree = cKDTree(P, balanced_tree=False, compact_nodes=False)
        y = place(X[t], frames_of(X[t], R[t], rest), R[t], A[t, :, 3], r["V"], r["J"], r["W"], ch.X)
        i = tree.query(y, distance_upper_bound=0.02)[1]
        on = np.nonzero(i < len(P))[0]
        on = on[((y[on] - P[i[on]]) * N[i[on]]).sum(1) < 0.0005]
        return on

    for q in range(2 * rounds):
        if q == rounds:
            more = np.setdiff1d(np.concatenate([stray(t) for t in range(0, n, 4) if len(near_by[t][0]) >= 5] + [np.zeros(0, int)]), pick)
            now = np.array([unit(np.diff(X[t], axis=1) @ R[t]) for t in range(n)])
            eased = calm(now, ch)
            if not len(more) and np.array_equal(eased, now):
                break
            for t in range(n):
                X[t] = nodes(t, eased[t] @ R[t].T)
            pick = np.concatenate([pick, more])
            V, J, W, U, room = take(pick)
            watch, todo = {}, np.arange(n)
        move = np.zeros((n,) + X.shape[1:])
        for t in todo:
            x = X[t].copy()
            Q = frames_of(x, R[t], rest)
            if watch.get(t) is None or q % 5 == 4:
                y = place(x, Q, R[t], A[t, :, 3], V, J, W, ch.X)
            else:
                y = np.empty((len(V), 3))
                y[watch[t]] = place(x, Q, R[t], A[t, :, 3], V[watch[t]], J[watch[t]], W[watch[t]], ch.X)
            if t not in near_by:
                P, N = skin(r["body"], M[t])
                on = within(P, X[t], NEAR)
                near_by[t] = P[on].astype(np.float32), N[on].astype(np.float32)  # no search tree: kept for all poses they fill the memory
                watch[t] = np.arange(len(V)) if len(P) < 5 else None
            P, N = near_by[t]
            if len(P) < 5:
                continue
            if watch.get(t) is None or q % 5 == 4:  # every fifth round all of it again
                tree = cKDTree(P, balanced_tree=False, compact_nodes=False)
                d, i = tree.query(y, distance_upper_bound=0.30 if q == 0 else 0.03)
                on = np.nonzero(i < len(P))[0]
                watch[t] = on[(d[on] < 0.012) | (((y[on] - P[i[on]]) * N[i[on]]).sum(1) < 0.004)]
                found[t] = tree.query(y[watch[t]], k=5)[1]
            w = watch[t]
            if not len(w):
                continue
            y, v, j, g, u, gap = y[w], V[w], J[w], W[w], U[w], room[w]
            i = found[t]  # between two full looks the hair moves so little that the same skin stays the nearest
            for _ in range(2):
                if off(x, y, y, j, g, u, P[i].astype(float), N[i].astype(float), np.zeros((len(y), 5, 3)), gap, 0.0, ch.k, 0.30) <= 0:
                    break
                hold(x, ch.len, near, side, least, 2)
                exact(x, ch.len)
                y = place(x, frames_of(x, R[t], rest), R[t], A[t, :, 3], v, j, g, ch.X)
            move[t] = (x - X[t]) @ R[t]  # seen from the head
        size = np.linalg.norm(move, axis=-1)
        if size.max() < 2e-4:
            todo = todo[:0]
            continue
        wide = 2.5 if q % rounds < rounds - 5 else 1.0
        big = gaussian_filter1d(maximum_filter1d(size, 2 * int(wide) + 1, axis=0, mode="wrap"), wide / 1.5, axis=0, mode="wrap")
        way = unit(gaussian_filter1d(move, wide, axis=0, mode="wrap") + 1e-12)
        todo = np.nonzero(maximum_filter1d((big.max((1, 2)) > 1e-4).astype(np.uint8), 3, mode="wrap"))[0]
        for t in todo:
            x = X[t] + (way[t] * big[t][..., None]) @ R[t].T
            x[:, 1:, 2] = np.maximum(x[:, 1:, 2], FLOOR)
            hold(x, ch.len, near, side, least, 1)
            exact(x, ch.len)
            X[t] = x
    X[n] = X[0] if np.allclose(A[n], A[0], atol=1e-6) else nodes(n, np.diff(X[0], axis=1) @ R[0] @ R[n].T)
    return X
