"""
Chains of bones for hanging hair, and their swing in every clip: gravity, drag, fixed lengths and contact with the skin.
The movement of the head and the body comes from the finished mannequin file, so the hair answers to what is really there.
"""

import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, gaussian_filter1d, maximum_filter1d

from helai import smooth, unit

try:
    from numba import njit
except ImportError:  # works without it, only much slower
    njit = lambda **_: lambda f: f

FPS, SUB, G = 30, 6, 9.81
DRAG = 0.970  # speed kept per small step: air and strands rubbing on each other
RUB = 0.30  # share of its speed a point takes over from its neighbours in the lock, per small step


class Chains:
    """nodes (c, k+1, 3) in the rest pose; across: position -> chain number (float); down: position -> node number (float)."""

    def __init__(self, nodes, across, down, stiff, side=0.0, ring=False, parent="Head", prefix="Rambut"):
        self.ring, self.parent = ring, parent  # ring: the last chain lies next to the first
        self.X, self.across, self.down, self.stiff, self.side = nodes, across, down, np.asarray(stiff, float), side
        self.c, self.k = nodes.shape[0], nodes.shape[1] - 1
        self.names = [[f"{prefix}_{i + 1}_{j + 1}" for j in range(self.k)] for i in range(self.c)]
        self.seg = np.diff(nodes, axis=1)
        self.len = np.linalg.norm(self.seg, axis=2)
        y = self.seg / self.len[..., None]
        x = unit(np.cross(y, (0, 1.0, 0.001)))
        self.axes = np.stack([x, y, np.cross(x, y)], -1)

    def bones(self):
        return [(self.names[i][j], self.names[i][j - 1] if j else self.parent, self.axes[i, j], self.X[i, j]) for i in range(self.c) for j in range(self.k)]

    def weights(self, V):
        """Four influences: two neighbouring chains, two neighbouring bones. Bone number 0 is the head."""
        a, t = self.across(V) % self.c if self.ring else np.clip(self.across(V), 0, self.c - 1), np.clip(self.down(V), -1, self.k - 0.5)
        i = np.minimum(a.astype(int), max(self.c - (1 if self.ring else 2), 0))
        fa = smooth(a - i) if self.c > 1 else np.zeros(len(V))
        j = np.floor(t - 0.5).astype(int)  # half way along a bone it has the point for itself
        ft = smooth(t - 0.5 - j)
        J, W = np.zeros((len(V), 4), int), np.zeros((len(V), 4))
        for n, (di, dj) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
            ci, bj = (i + di) % self.c if self.ring else np.minimum(i + di, self.c - 1), j + dj
            J[:, n] = np.where(bj < 0, 0, 1 + ci * self.k + np.minimum(bj, self.k - 1))
            W[:, n] = (fa if di else 1 - fa) * (ft if dj else 1 - ft)
        for n in range(1, 4):  # the same bone twice on one point is not allowed in glTF: Blender would keep only one of the two
            for m in range(n):
                same = J[:, n] == J[:, m]
                W[same, m] += W[same, n]
                W[same, n] = 0
        J[W == 0] = 0
        return J, W


class Body:
    """Skin points of the mannequin that hair can touch, moved with the clip."""

    def __init__(self, file, low):
        keep = np.nonzero(file.V[:, 2] > low)[0]
        face = file.V[keep, 2] > file.V[:, 2].max() - 0.26
        keep = keep[~face | (np.arange(len(keep)) % 3 == 0)]
        self.V, self.N, self.J, self.W = file.V[keep], file.N[keep], file.J[keep], file.W[keep]

    def at(self, M):
        m = np.einsum("nk,nkab->nab", self.W, M[self.J])
        return np.einsum("nab,nb->na", m[:, :, :3], self.V) + m[:, :, 3], unit(np.einsum("nab,nb->na", m[:, :, :3], self.N))


class Skin:
    """The skin in the frames of a clip, each with a search tree. Only the last ones are kept: all frames of a long clip would take more than a gigabyte."""

    def __init__(self, body, M, tidy, keep=90):
        self.body, self.M, self.tidy, self.keep, self.frames = body, M, tidy, keep, {}

    def __getitem__(self, t):
        if t not in self.frames:
            if len(self.frames) >= self.keep:
                del self.frames[next(iter(self.frames))]
            P, N = self.body.at(self.M[t])
            self.frames[t] = cKDTree(P, balanced_tree=self.tidy, compact_nodes=self.tidy), P, N
        return self.frames[t]


def thickness(file, ch, P):
    """How far the innermost hair lies in front of the middle of the chain, per node: measured in the rest pose on the strands P."""
    body = Body(file, ch.X[..., 2].min() - 0.12)
    tree = cKDTree(body.V)

    def gap(p):
        d, i = tree.query(p)
        return ((p - body.V[i]) * body.N[i]).sum(1)

    P = P.reshape(-1, 3)[::7]
    a, t, g = np.rint(np.clip(ch.across(P), 0, ch.c - 1)), ch.down(P), gap(P)
    own = gap(ch.X.reshape(-1, 3)).reshape(ch.X.shape[:2])
    out = np.empty_like(own)
    for i in range(ch.c):
        for j in range(ch.k + 1):
            near = (a == i) & (np.abs(t - j) < 0.6)
            out[i, j] = own[i, j] - np.percentile(g[near], 3) if near.sum() > 20 else np.nan
    for j in range(ch.k + 1):
        out[:, j] = np.where(np.isnan(out[:, j]), np.nanmedian(out[:, j]) if (~np.isnan(out[:, j])).any() else 0.015, out[:, j])
    return np.clip(out, 0.004, 0.06) + 0.003


def turn(a, b):
    """Smallest rotation that takes the direction a to b."""
    a, b = unit(a), unit(b)
    back = (a * b).sum(-1) < -0.999  # folded right back: a half turn first, the formula has no answer there
    half = None
    if back.any():
        p = b - (a * b).sum(-1, keepdims=True) * a
        other = np.cross(a, np.where(np.abs(a[..., 2:]) < 0.9, (0, 0, 1.0), (1.0, 0, 0)))
        p = unit(np.where(np.linalg.norm(p, axis=-1, keepdims=True) > 1e-5, p, other))
        half = np.where(back[..., None, None], 2 * p[..., None] * p[..., None, :] - np.eye(3), np.eye(3))
        a = np.where(back[..., None], -a, a)
    v, c = np.cross(a, b), (a * b).sum(-1)
    K = np.zeros(v.shape[:-1] + (3, 3))
    K[..., 0, 1], K[..., 0, 2], K[..., 1, 0], K[..., 1, 2], K[..., 2, 0], K[..., 2, 1] = -v[..., 2], v[..., 1], v[..., 2], -v[..., 0], -v[..., 1], v[..., 0]
    R = np.eye(3) + K + K @ K / (1 + c)[..., None, None]
    return R if half is None else R @ half


FOLD_DOWN, FOLD_SIDE = np.cos(np.radians(50)), 0.62  # cloth bends in curves: so far from one bone to the next, and so close may two chains with one between them come


@njit(cache=True)
def firm(x, near, side, long, rounds=1):
    """Changes the nodes x of a cloth: neighbours hold on to each other, and it does not fold sharply along or across the chains. The first nodes stay where they are."""
    c, k = x.shape[0], x.shape[1] - 1
    for r in range(rounds):
        for a in range(c):
            b = (a + 1) % c
            for j in range(1, k + 1):
                e = x[b, j] - x[a, j]
                m = np.sqrt((e * e).sum())
                want = min(max(m, 0.75 * near[a, j]), 1.12 * near[a, j])
                e *= side * 0.5 * (m - want) / max(m, 1e-6)
                x[a, j] += e
                x[b, j] -= e
        for a in range(c):
            b, d = (a + 1) % c, (a + 2) % c
            for j in range(1, k + 1):  # across: pushes the outer two apart and the middle one between them
                e = x[d, j] - x[a, j]
                m = np.sqrt((e * e).sum())
                least = FOLD_SIDE * (near[a, j] + near[b, j])
                if m < least:
                    e *= 0.25 * (least - m) / max(m, 1e-6)
                    x[a, j] -= e
                    x[d, j] += e
                    x[b, j] += 0.25 * (0.5 * (x[a, j] + x[d, j]) - x[b, j])
            for j in range(k - 1):  # along
                p, q = long[a, j], long[a, j + 1]
                least = np.sqrt(p * p + q * q + 2 * p * q * FOLD_DOWN)
                e = x[a, j + 2] - x[a, j]
                m = np.sqrt((e * e).sum())
                if m < least:
                    e *= 0.7 * (least - m) / max(m, 1e-6)
                    if j == 0:
                        x[a, 2] += e
                    else:
                        x[a, j] -= 0.5 * e
                        x[a, j + 2] += 0.5 * e
        for a in range(c):
            for j in range(k):
                e = x[a, j + 1] - x[a, j]
                x[a, j + 1] = x[a, j] + e * long[a, j] / max(np.sqrt((e * e).sum()), 1e-9)


@njit(cache=True)
def touch(x, Pu, Nu, need, near, side, long, rounds=6):
    """Cloth, a closed ring of chains: neighbours hold on to each other, lengths stay, and nodes, middles of bones and the places between two chains stay off the skin.
    Pu, Nu: the nearest skin points of each of these places, in the order nodes, middles, nodes between, middles between."""
    c, k = x.shape[0], x.shape[1] - 1
    x = x.copy()
    hit, out, bent = np.zeros((c, k), np.bool_), np.zeros((c, k, 3)), np.zeros(x.shape)
    y, n, p = np.zeros(3), np.zeros(3), np.zeros(3)
    for r in range(rounds):
        bent -= x
        firm(x, near, side, long)
        bent += x
        for kind in (3, 2, 1, 0):  # the nodes themselves last
            for a in range(c):
                b = (a + 1) % c if kind > 1 else a
                for j in range(1, k + 1):
                    h = j - 1 if kind % 2 else j
                    for v in range(3):
                        y[v] = 0.25 * (x[a, j, v] + x[b, j, v] + x[a, h, v] + x[b, h, v])
                        n[v] = p[v] = 0
                    q = (kind * c + a) * k + j - 1
                    total, least = 0.0, 1e9
                    for s in range(Pu.shape[1]):
                        d = np.sqrt((y[0] - Pu[q, s, 0]) ** 2 + (y[1] - Pu[q, s, 1]) ** 2 + (y[2] - Pu[q, s, 2]) ** 2)
                        least = min(least, d)
                        w = 1 / (d + 0.004) ** 2
                        total += w
                        for v in range(3):  # written out: small arrays would cost more than the sums
                            n[v] += w * Nu[q, s, v]
                            p[v] += w * Pu[q, s, v]
                    n /= max(np.sqrt((n * n).sum()), 1e-12)
                    if kind == 0:
                        out[a, j - 1] = n
                    if least > 0.12:
                        continue
                    push = need[q] - ((y - p / total) * n).sum()
                    if push <= 0:
                        continue
                    if kind == 0:
                        hit[a, j - 1] = True
                    x[a, j] += push * n
                    if b != a:
                        x[b, j] += push * n
                    if h != j and h > 0:
                        x[a, h] += push * n
                        if b != a:
                            x[b, h] += push * n
        for a in range(c):
            for j in range(k):
                x[a, j + 1, 2] = max(x[a, j + 1, 2], 0.025)
                e = x[a, j + 1] - x[a, j]
                x[a, j + 1] = x[a, j] + e * long[a, j] / max(np.sqrt((e * e).sum()), 1e-9)
    return x, hit, out, bent


def swing(file, ch, clip, thick, hair, body=None):
    """World turns of the hair bones (frames, bones, 3, 3) and of the head, and how well the loop closed (metres)."""
    M = file.play(clip, FPS)
    head = file.names.index(ch.parent)
    n = len(M) - 1  # the last frame is the first again
    body = body or Body(file, ch.X[..., 2].min() - (0.35 if ch.ring else 0.12))  # a long cloth can lie on the thighs when the body bends
    warm = 5 * n if n < 40 else 2 * n if n < 90 else min(n, 150)  # long enough to forget how it began
    order = [(t % n) for t in range(-warm, n + 1)]
    H = M[:, head]
    local = ch.X  # rest pose in world, the head matrix carries it along
    carry = lambda A, X: X @ A[:, :3].T + A[:, 3]

    from_rest = cKDTree(body.V)
    d, i = from_rest.query(ch.X.reshape(-1, 3))
    gap = ((ch.X.reshape(-1, 3) - body.V[i]) * body.N[i]).sum(1).reshape(ch.X.shape[:2])
    need = np.clip(gap, 0.006, thick)
    mid_need = 0.5 * (need[:, 1:] + need[:, :-1])
    ring_need = np.concatenate([need[:, 1:].ravel(), mid_need.ravel()] * 2)

    x = carry(H[order[0]], local)
    old = x.copy()
    subs = np.full(n, SUB)
    if ch.ring:  # an arm may not move further than a quarter of its thickness in one small step, or it comes out on the other side of the cloth
        arm = np.nonzero([file.names[j].endswith(("ArmSwing", "ArmTwist", "Arm")) for j in body.J[np.arange(len(body.J)), body.W.argmax(1)]])[0][::15]
        part = Body.__new__(Body)
        part.V, part.N, part.J, part.W = body.V[arm], body.N[arm], body.J[arm], body.W[arm]
        way = np.array([part.at(m)[0] for m in M])
        subs = np.clip(np.ceil(np.linalg.norm(np.diff(way, axis=0), axis=2).max(1) / 0.020), 5, 18).astype(int)  # per frame, for the way from it to the next
    before = subs[0]
    out = []
    near = np.linalg.norm(np.roll(ch.X, -1, 0) - ch.X if ch.ring else np.diff(ch.X, axis=0), axis=2) if ch.c > 1 else None
    trees = Skin(body, M, ch.ring)
    for q, t in enumerate(order):
        if q == 0:
            continue
        a, b = H[order[q - 1]], H[t]
        P0, N0 = trees[order[q - 1]][1:]
        tree, P, N = trees[t]
        sub = subs[(t - 1) % n]
        dt, drag, rub, stiff = 1 / FPS / sub, DRAG ** (SUB / sub), 1 - (1 - RUB) ** (SUB / sub), ch.stiff * SUB / sub
        old, before = x - (x - old) * before / sub, sub  # the speed stays the same when the steps change
        for u in range(1, sub + 1):
            A = a + (b - a) * u / sub
            goal = carry(A, local)
            v = (x - old) * drag
            mean = v.copy()
            mean[:, 1:-1] = 0.5 * (v[:, 2:] + v[:, :-2])
            mean[:, -1] = v[:, -2]
            if ch.c > 1 and np.any(ch.side):  # locks that lie against each other
                side = v.copy()
                side[1:-1] = 0.5 * (v[2:] + v[:-2])
                side[0], side[-1] = (0.5 * (v[1] + v[-1]), 0.5 * (v[0] + v[-2])) if ch.ring else (v[1], v[-2])
                mean = 0.5 * (mean + side)
            v += rub * (mean - v)
            old = x.copy()
            speed = np.linalg.norm(v, axis=2, keepdims=True)
            v *= np.minimum(1, 6.0 * dt / np.maximum(speed, 1e-9))
            x = x + v + np.array((0, 0, -G)) * dt * dt
            x[:, 1:] += stiff[None, :, None] * (goal[:, 1:] - x[:, 1:])
            x[:, 0] = goal[:, 0]
            hit, skin, out_of = np.zeros(x[:, 1:].shape[:2], bool), np.zeros_like(x[:, 1:]), np.zeros_like(x[:, 1:])
            if ch.ring:
                z = 0.5 * (x + np.roll(x, -1, 0))
                flat = np.stack([x[:, 1:], 0.5 * (x[:, 1:] + x[:, :-1]), z[:, 1:], 0.5 * (z[:, 1:] + z[:, :-1])]).reshape(-1, 3)
                i = tree.query(flat, k=5)[1]
                f = u / sub
                x, hit, out_of, bent = touch(x, P0[i] + f * (P[i] - P0[i]), N0[i] + f * (N[i] - N0[i]), ring_need, near, float(ch.side), ch.len)
                old += bent  # straightening a fold changes the shape, it does not throw the cloth
                skin = (P[i[:hit.size, 0]] - P0[i[:hit.size, 0]]).reshape(ch.c, ch.k, 3) / sub
            for it in range(0 if ch.ring else 4):
                if near is not None and np.any(ch.side):
                    e = x[1:] - x[:-1]
                    m = np.linalg.norm(e, axis=2)
                    want = np.clip(m, 0.75 * near, 1.12 * near)
                    s = (ch.side * 0.5 * (m - want) / np.maximum(m, 1e-6))[..., None] * e
                    s[:, 0] = 0
                    x[:-1] += s
                    x[1:] -= s
                for where in (0, 1):  # nodes, then the middle of the bones
                    y = x[:, 1:] if where == 0 else 0.5 * (x[:, 1:] + x[:, :-1])
                    r = need[:, 1:] if where == 0 else mid_need
                    f, flat = u / sub, y.reshape(-1, 3)
                    d, i = tree.query(flat, k=6)  # a small patch of skin, as it is at this moment between two frames
                    w = 1 / (d + 0.004) ** 2
                    w /= w.sum(1, keepdims=True)
                    nn = unit((w[..., None] * (N0[i] + f * (N[i] - N0[i]))).sum(1))
                    s = ((flat - (w[..., None] * (P0[i] + f * (P[i] - P0[i]))).sum(1)) * nn).sum(1)
                    push = np.where(d[:, 0] < 0.12, np.maximum(r.ravel() - s, 0), 0).reshape(y.shape[:2])
                    nn = nn.reshape(y.shape)
                    go = push[..., None] * nn
                    x[:, 1:] += go
                    if where == 0:
                        hit |= push > 0
                        out_of = nn
                        skin = (w[..., None] * (P[i] - P0[i])).sum(1).reshape(y.shape) / sub
                x[:, 1:, 2] = np.maximum(x[:, 1:, 2], 0.025)
                for j in range(ch.k):  # lengths, from the head down
                    e = x[:, j + 1] - x[:, j]
                    x[:, j + 1] = x[:, j] + e * (ch.len[:, j] / np.maximum(np.linalg.norm(e, axis=1), 1e-9))[:, None]
            move = x[:, 1:] - old[:, 1:] - skin  # on skin: no bounce, no drive into it, a little rubbing
            move -= (move * out_of).sum(-1, keepdims=True) * out_of
            old[:, 1:] = np.where(hit[..., None], x[:, 1:] - skin - 0.94 * move, old[:, 1:])
        if q >= warm:
            out.append(x.copy())
    X = np.array(out)
    # the way the hair hangs, seen from the head, has to come back to its start
    R = H[:, :, :3]
    seen = np.einsum("tba,tckb->tcka", R, np.diff(X, axis=2))
    gone = np.linalg.norm((X[-1] - X[0]), axis=2).max()
    ease = min(15, n // 2)
    f = np.zeros(n + 1)
    f[n - ease:] = smooth(np.arange(ease + 1) / ease)
    seen = seen + f[:, None, None, None] * (seen[0] - seen[-1])
    seen[:-1] = gaussian_filter1d(seen[:-1], 1.0, axis=0, mode="wrap")
    seen[-1] = seen[0]
    if ch.ring:  # neighbours of one cloth cannot point in very different directions
        seen = gaussian_filter1d(seen, 1.2, axis=1, mode="wrap")
    X = settle(ch, M[:, head], seen, hair, trees, n, 36 if ch.ring else 5)
    seg = unit(np.diff(X, axis=2))
    return np.einsum("tcjab,cjbd->tcjad", turns(ch, R, seg), ch.axes).reshape(n + 1, ch.c * ch.k, 3, 3), R, gone


def turns(ch, R, seg):
    """World rotation of every bone from the way it points, passed down the chain without twist."""
    n = len(R) - 1
    Q = np.empty(seg.shape[:3] + (3, 3))
    before = np.broadcast_to(R[:, None], (n + 1, ch.c, 3, 3))
    rest = ch.seg / ch.len[..., None]
    for j in range(ch.k):
        q = turn(np.einsum("tcab,cb->tca", before, rest[:, j]), seg[:, :, j]) @ before
        Q[:, :, j] = before = 1.5 * q - 0.5 * q @ np.swapaxes(q, 2, 3) @ q  # small errors would grow from bone to bone
    return Q


LEAN, ROOT = 0.4, 0.5  # least share of a push that goes to the side of a lock; part of the first bone that cannot be helped by turning it
BEND = np.radians(38)  # so much more than at rest may a lock turn from one bone to the next: more looks like a broken straw


def supple(ch, d, rounds=60):
    """Unit directions d (..., c, k, 3) of the bones without sharp folds: where two neighbours differ too much both turn towards each other, and so on along the lock."""
    rest = ch.seg / ch.len[..., None]
    most = np.arccos(np.clip((rest[:, 1:] * rest[:, :-1]).sum(-1), -1, 1)) + BEND
    d = d.copy()
    for r in range(rounds):
        worst = 0
        for s in (0, 1):  # every other joint, so that no bone is turned twice at once
            a, b = d[..., s:-1:2, :], d[..., s + 1::2, :]
            if not a.shape[-2]:
                continue
            angle = np.arccos(np.clip((a * b).sum(-1), -1, 1))
            over = np.maximum(angle - most[:, s::2], 0)
            worst = max(worst, over.max())
            side = b - (a * b).sum(-1, keepdims=True) * a
            flat = np.linalg.norm(side, axis=-1, keepdims=True) < 1e-3
            if flat.any():  # folded right back: any side will do, but always the same one
                side = np.where(flat, np.cross(a, np.where(np.abs(a[..., :1]) < 0.9, (1.0, 0, 0), (0, 1.0, 0))), side)
            side = unit(side)
            f, g = 0.5 * over[..., None], (angle - 0.5 * over)[..., None]
            d[..., s:-1:2, :], d[..., s + 1::2, :] = np.cos(f) * a + np.sin(f) * side, np.cos(g) * a + np.sin(g) * side
        if worst < 0.01:
            break
    return d


def unfold(ch, seen):
    """Frames in which a lock is folded right over tell nothing: it swings from the good frame before to the good one after instead. seen: (frames + 1, c, k, 3) from the head."""
    d = unit(seen)
    n = len(d) - 1
    bad = ((d[:n, :, 1:] * d[:n, :, :-1]).sum(-1) < np.cos(np.radians(80))).any(2)
    bad = maximum_filter1d(bad.astype(np.uint8), 5, axis=0, mode="wrap") > 0
    for c in np.nonzero(bad.any(0) & ~bad.all(0))[0]:
        good = np.nonzero(~bad[:, c])[0]
        marks = np.concatenate([good[-1:] - n, good, good[:1] + n])
        at = np.nonzero(bad[:, c])[0]
        q = np.searchsorted(marks, at)
        a, b = marks[q - 1], marks[q]
        f = smooth((at - a) / (b - a))[:, None, None]
        d[at, c] = (1 - f) * d[a % n, c] + f * d[b % n, c]
    d[n] = d[0]
    return supple(ch, unit(d))


def settle(ch, A, seen, hair, trees, n, rounds=5):
    """Looks at the hair itself, not only at the middle of the locks, and lifts it off the skin wherever it still dips in."""
    V, J, W = hair
    R, k = A[:, :, :3], ch.k
    root = np.einsum("tab,cb->tca", R, ch.X[:, 0]) + A[:, None, :, 3]
    lens = ch.len[None]

    def nodes(d, t=None):
        r = root[:len(d)] if t is None else np.broadcast_to(root[t], (len(d),) + root[t].shape)
        return np.concatenate([r[:, :, None], r[:, :, None] + np.cumsum(unit(d) * lens[..., None], 2)], 2)

    X = nodes(np.einsum("tab,tckb->tcka", R, seen if ch.ring else unfold(ch, seen)))
    c, j = np.divmod(np.maximum(J - 1, 0), k)
    use = (J > 0) & (W > 0.15)
    todo, by, fell = np.ones(n, bool), {}, X.copy()
    reach = np.ones(J.shape)  # the first bone turns about its fixed end: a point close to it needs a wider turn
    if not ch.ring:
        rest = ch.seg / ch.len[..., None]
        along = ((V[:, None] - ch.X[c, j]) * rest[c, j]).sum(-1) / ch.len[c, j]
        reach = np.where(j == 0, 1 / np.clip(along, 0.5, 1), 1.0)
        use &= (j > 0) | (along > ROOT)  # right at the root turning the lock does not help

    few = 5000 if ch.ring else 2500  # so many points for the rounds, all of them for the last look
    limit = 0.0065 if ch.ring else 0.0075

    def dip(t, x, Q, m=None):
        """How deep every hair point lies under the skin when the chains of frame t stand at x, and the way out."""
        tree, P, N = by.get(t) or trees[t]
        B = np.concatenate([R[t][None], Q.reshape(-1, 3, 3)])
        o = np.concatenate([A[t][None, :, 3], (x[:, :-1] - np.einsum("cjab,cjb->cja", Q, ch.X[:, :-1])).reshape(-1, 3)])
        y = (W[:m, :, None] * (np.einsum("nkab,nb->nka", B[J[:m]], V[:m]) + o[J[:m]])).sum(1)
        if t not in by:  # only the skin close to the hair or the cloth is kept for the next rounds
            on = np.isfinite(cKDTree(y[::4]).query(P, distance_upper_bound=0.15 if ch.ring else 0.22)[0])
            P, N = P[on].astype(np.float32), N[on].astype(np.float32)
            tree = cKDTree(P)
            by[t] = tree, P, N
        d, i = tree.query(y, k=3, distance_upper_bound=0.09)
        ok = np.isfinite(d[:, 2])
        i = np.minimum(i, len(P) - 1)
        return np.where(ok, np.maximum(0.0015 - ((y[:, None] - P[i]) * N[i]).sum(-1).max(1), 0), 0), unit(N[i].sum(1))

    for r in range(rounds):
        Q = turns(ch, R, unit(np.diff(X, axis=2)))
        lift = np.zeros_like(X)
        for t in np.nonzero(todo)[0]:
            deep, nn = dip(t, X[t], Q[t], few if ch.ring or r < rounds - 5 else None)
            m = np.nonzero(deep > (0.0015 if ch.ring else 0))[0]
            if not len(m):
                continue
            far, way = np.zeros((ch.c, k + 1)), np.zeros((ch.c, k + 1, 3))
            for q in range(4):
                p = m[use[m, q]]
                for end in (0, 1):
                    at = (c[p, q], j[p, q] + end)
                    np.maximum.at(far, at, deep[p] * reach[p, q])
                    np.add.at(way, at, nn[p] * deep[p, None])
            lift[t] = unit(way + 1e-12) * far[..., None]
        lift[:, :, 0] = 0
        if not lift.any():
            if ch.ring or r >= rounds - 5:
                break
            todo = np.ones(n, bool)  # clean for some of the points: now look at all of them
            continue
        size = np.linalg.norm(lift[:n], axis=-1)
        todo = np.ones(n, bool) if r == rounds - 6 and not ch.ring else maximum_filter1d((size.max((1, 2)) > 0).astype(np.uint8), 13, mode="wrap") > 0  # the other frames stay as they are
        size = gaussian_filter1d(maximum_filter1d(size, 3, axis=0, mode="wrap"), 1.0, axis=0, mode="wrap")
        way = gaussian_filter1d(lift[:n], 1.5, axis=0, mode="wrap")
        if ch.ring:  # the cloth next to it is lifted along with it
            size = np.maximum(size, 0.5 * np.maximum(np.roll(size, 1, 1), np.roll(size, -1, 1)))
            way = gaussian_filter(way, (1.5, 1.3, 0.8, 0), mode=("wrap", "wrap", "nearest", "nearest"))  # one direction for the whole patch, or its halves would leave an arm on opposite sides
        else:  # a lock on a shoulder slides off to its side instead of being pressed up into itself, and takes along what hangs below
            d = np.diff(X[:n], axis=2)
            d = unit(np.concatenate([d[:, :, :1], d[:, :, 1:] + d[:, :, :-1], d[:, :, -1:]], 2))
            way = unit(way + 1e-12)
            way -= (way * d).sum(-1, keepdims=True) * d
            way *= (size / np.maximum((way ** 2).sum(-1), LEAN))[..., None]  # a slanted way out is longer
            for i in range(2, k + 1):
                more = np.linalg.norm(way[:, :, i - 1], axis=-1) * 0.85 > np.linalg.norm(way[:, :, i], axis=-1)
                way[:, :, i] = np.where(more[..., None], 0.85 * way[:, :, i - 1], way[:, :, i])
            size = np.linalg.norm(way, axis=-1)
        way = unit(way + 1e-12)
        X[:n] += way * (1.6 if ch.ring else 1) * size[..., None]
        if ch.ring and r < rounds - 8:  # what it was moved by is evened out over the cloth: the shape itself stays the one that fell by its weight
            X[:n][todo] = fell[:n][todo] + gaussian_filter((X - fell)[:n][todo], (0, 0.8, 0.5, 0), mode=("wrap", "wrap", "nearest", "nearest"))
        if ch.ring:
            X[..., 2] = np.maximum(X[..., 2], 0.02)  # off the floor, with room for the hem
        X[n] = X[0]
        X = nodes(np.diff(X, axis=2) if ch.ring else supple(ch, unit(np.diff(X, axis=2))))

    def depth(x, frames, m=None):
        """Deepest point under the skin, for the chains x (one set per frame number)."""
        Q = turns(ch, R[frames], unit(np.diff(x, axis=2)))
        return np.array([dip(t, x[q], Q[q], m)[0].max() for q, t in enumerate(frames)])

    def passage(X, ease):
        """Where an arm has gone through, frames near it lend their poses. Of all of them that path is taken which stays out of the skin and moves the least.
        ease: how far the cloth may go in one frame before that counts as a fault. Returns also how bad the worst is, against what the test allows."""
        X, now, moved = X.copy(), first.copy(), np.zeros(n, bool)
        for _ in range(2):
            bad = now > limit
            if not bad.any():
                break
            seg = np.einsum("tba,tckb->tcka", R[:n], np.diff(X[:n], axis=2))  # seen from the head or the chest
            still = np.median(seg, axis=0)
            room = maximum_filter1d(bad.astype(np.uint8), 17, mode="wrap") > 0
            start = int(np.nonzero(~room)[0][0]) if (~room).any() else 0
            runs, run = [], []
            for t in [(start + q) % n for q in range(n)] + [None]:
                if t is not None and room[t]:
                    run.append(t)
                elif run:
                    runs.append(run)
                    run = []
            for run in runs:
                m = len(run)
                a, b = seg[(run[0] - 1) % n], seg[(run[-1] + 1) % n]
                sets = []
                for q, t in enumerate(run):
                    f = float(smooth((q + 1) / (m + 1)))
                    even = (1 - f) * a + f * b
                    pool = [seg[t], even, 0.5 * (seg[t] + even), 0.5 * (still + even), 0.5 * (still + seg[t])]
                    pool += [seg[(t + d) % n] for d in (-6, -4, -3, -2, -1, 1, 2, 3, 4, 6)] + [0.5 * (seg[(t - d) % n] + seg[(t + d) % n]) for d in (1, 2, 4)]
                    sets.append(nodes(np.einsum("ab,pckb->pcka", R[t], np.array(pool)).reshape((len(pool),) + seg.shape[1:]), t))
                p = len(sets[0])
                deep = np.array([depth(x, np.full(p, t), few) for x, t in zip(sets, run)])
                own = [np.einsum("ba,pckb->pcka", R[t], x - x[:, :, :1]) for x, t in zip(sets, run)]
                ends = [np.concatenate([np.zeros_like(e[:, :1]), np.cumsum(unit(e) * ch.len[..., None], 1)], 1)[None] for e in (a, b)]
                step = [np.linalg.norm(u[:, None] - v[None], axis=-1).max((2, 3)) for u, v in zip([ends[0]] + own, own + [ends[1]])]
                cost = (np.maximum(deep - 0.005, 0) / 0.004) ** 2
                way = [(d / ease) ** 4 for d in step]
                total, back = cost[0] + way[0][0], []
                for q in range(1, m):
                    all_ = total[:, None] + way[q]
                    back.append(all_.argmin(0))
                    total = all_.min(0) + cost[q]
                path = [int((total + way[m][:, 0]).argmin())]
                for q in range(m - 1, 0, -1):
                    path.insert(0, int(back[q - 1][path[0]]))
                for q, k in enumerate(path):
                    X[run[q]] = sets[q][k]
                    moved[run[q]] |= k > 0
                now[run] = depth(X[run], np.array(run))
        # and does so without a jerk, as far as the skin leaves room
        for _ in range(8 if moved.any() else 0):
            frames = np.nonzero(maximum_filter1d(moved.astype(np.uint8), 9, mode="wrap"))[0]
            seg = np.einsum("tba,tckb->tcka", R[:n], np.diff(X[:n], axis=2))
            seg = 0.5 * seg + 0.25 * (np.roll(seg, 1, 0) + np.roll(seg, -1, 0))
            new = X.copy()
            new[frames, :, 1:] = new[frames, :, :1] + np.cumsum(np.einsum("tab,tckb->tcka", R[frames], seg[frames]), 2)
            new = nodes(np.diff(new, axis=2))
            for t, d in zip(frames, depth(new[frames], frames)):
                if d < max(now[t], limit):
                    X[t], now[t] = new[t], d
        jerk = np.linalg.norm(np.diff(np.concatenate([X[:n], X[:2]]) - root[np.r_[:n, 0, 1]][:, :, None], 2, axis=0), axis=-1).max()
        return max(now.max() / 0.008, jerk / 0.1), X

    def calm(X, most=0.05, rounds=40):
        """Where a tail of cloth comes off an arm it can whip further in one frame than an eye can follow. Spreads that over the frames around it, as far as the skin leaves room."""
        X, now = X.copy(), depth(X[:n], np.arange(n))
        hold = np.ones(n)  # how much of the change a frame takes: less where it would go into the skin
        for r in range(rounds):
            own = np.einsum("tba,tckb->tcka", R[:n], X[:n] - X[:n, :, :1])
            whip = np.linalg.norm(np.roll(own, 1, 0) + np.roll(own, -1, 0) - 2 * own, axis=-1).max(2)  # per frame and chain
            if whip.max() < most:
                break
            part = maximum_filter1d(maximum_filter1d((whip > most).astype(float), 5, axis=0, mode="wrap"), 3, axis=1, mode="wrap")
            part = gaussian_filter(part, (1.0, 1.0), mode="wrap")
            frames = np.nonzero((part.max(1) > 0.02) & (hold > 0.1))[0]
            if not len(frames):
                break
            seg = np.diff(own, axis=2)
            f = (0.5 * part * hold[:, None])[..., None, None]
            seg = (1 - f) * seg + f * 0.5 * (np.roll(seg, 1, 0) + np.roll(seg, -1, 0))
            new = X.copy()
            new[frames, :, 1:] = new[frames, :, :1] + np.cumsum(np.einsum("tab,tckb->tcka", R[frames], seg[frames]), 2)
            new = nodes(np.diff(new, axis=2))
            for t, d in zip(frames, depth(new[frames], frames, few)):
                if d < max(now[t], limit):
                    X[t], now[t], hold[t] = new[t], max(d, now[t]), min(1, 1.5 * hold[t])
                else:
                    hold[t] *= 0.5
        return X

    first = depth(X[:n], np.arange(n))
    if first.max() > limit:
        tries = [passage(X, 0.07)]
        for e in (0.05, 0.10):
            if ch.ring and min(q[0] for q in tries) > 0.95:
                tries.append(passage(X, e))
        if ch.ring or min(q[0] for q in tries) < first.max() / 0.008:
            X = min(tries, key=lambda q: q[0])[1]
    if ch.ring:
        X = calm(X)
    X[n] = X[0]
    return X


def refit(file, ch, clip, local, axes, hair):
    """World turns of a finished swing after other hair on the same bones has been lifted off the skin, and of the head. local: (frames, bones, 3, 3) turns against the bone above; axes: those of the head bone."""
    M = file.play(clip, FPS)
    head, n = file.names.index("Head"), len(M) - 1
    A = M[:, head]
    R = A[:, :, :3]
    body = Body(file, ch.X[..., 2].min() - 0.12)
    trees = Skin(body, M, False)
    V, J, W = hair  # what lies in the skin at rest already, the rim under the cap, has to stay there
    i = cKDTree(body.V).query(V, k=3)[1]
    free = ((V[:, None] - body.V[i]) * body.N[i]).sum(-1).max(1) > 0.0015
    hair = V[free], J[free], W[free]
    up, seen = axes, []
    for j in range(ch.k):  # turns seen from the head; the second axis of a bone points along it
        up = up @ local[:, j::ch.k]
        seen.append(up[..., 1])
    seen = np.stack(seen, 2) * ch.len[None, ..., None]
    X = settle(ch, A, seen, hair, trees, n, 12)
    return np.einsum("tcjab,cjbd->tcjad", turns(ch, R, unit(np.diff(X, axis=2))), ch.axes).reshape(n + 1, ch.c * ch.k, 3, 3), R
