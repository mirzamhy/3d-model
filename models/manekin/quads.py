"""Tools for all-quad meshes: edge loops, rings and caps, relaxing on a surface, Catmull-Clark, mirror twins."""

import numpy as np

FLIP = np.array((-1.0, 1.0, 1.0))


class Topology:
    def __init__(self, F):
        self.faces, self.nb = {}, {}
        for i, f in enumerate(F.tolist()):
            for k in range(4):
                a, b = f[k], f[(k + 1) % 4]
                self.faces.setdefault((min(a, b), max(a, b)), []).append(i)
                self.nb.setdefault(a, set()).add(b)
                self.nb.setdefault(b, set()).add(a)
        self.F = F

    def loop(self, a, b, longest=80):
        """Follow an edge loop straight through four-way crossings until it closes."""
        path = [a, b]
        while len(path) <= longest:
            a, b = path[-2:]
            beside = {v for i in self.faces[(min(a, b), max(a, b))] for v in self.F[i].tolist()}
            ahead = [v for v in self.nb[b] if v not in beside]
            if len(self.nb[b]) != 4 or len(ahead) != 1:
                return None
            if ahead[0] == path[0]:
                return path
            path.append(ahead[0])
        return None

    def beyond(self, loop, seed):
        """Faces on the seed vertex's side of a closed loop."""
        wall = {(min(a, b), max(a, b)) for a, b in zip(loop, loop[1:] + loop[:1])}
        todo = [i for i, f in enumerate(self.F.tolist()) if seed in f]
        seen = set(todo)
        while todo:
            f = self.F[todo.pop()].tolist()
            for k in range(4):
                e = (min(f[k], f[(k + 1) % 4]), max(f[k], f[(k + 1) % 4]))
                if e not in wall:
                    for j in self.faces[e]:
                        if j not in seen:
                            seen.add(j)
                            todo.append(j)
        return seen


class Builder:
    """Adds rings and caps to an existing set of vertices."""

    def __init__(self, V, F):
        self.v, self.f, self.new = [tuple(p) for p in V], [tuple(f) for f in F], []

    def add(self, pts):
        ids = list(range(len(self.v), len(self.v) + len(pts)))
        self.v += [tuple(p) for p in pts]
        self.new += ids
        return ids

    def ring(self, last, pts):
        ids = self.add(pts)
        n = len(ids)
        self.f += [(last[i], last[(i + 1) % n], ids[(i + 1) % n], ids[i]) for i in range(n)]
        return ids

    def cap(self, ring, nx, ny, inside=None):
        """Close a ring of 2 (nx + ny) vertices with a grid; ring[0] is the first corner. inside[x, y] places the grid."""
        g = -np.ones((nx + 1, ny + 1), int)
        for (x, y), i in zip(rim(nx, ny), ring):
            g[x, y] = i
        P = np.array(self.v)
        at = lambda x, y: P[g[x, y]]
        lerp = lambda a, b, t: a + (b - a) * t
        for x in range(1, nx):
            for y in range(1, ny):
                s, t = x / nx, y / ny
                p = inside[x, y] if inside is not None else (
                    lerp(at(0, y), at(nx, y), s) + lerp(at(x, 0), at(x, ny), t)
                    - lerp(lerp(at(0, 0), at(nx, 0), s), lerp(at(0, ny), at(nx, ny), s), t))
                g[x, y] = self.add([p])[0]
        self.f += [(g[x, y], g[x + 1, y], g[x + 1, y + 1], g[x, y + 1]) for x in range(nx) for y in range(ny)]


def rim(nx, ny):
    """Grid positions of the boundary, starting at (0, 0) along x."""
    return ([(x, 0) for x in range(nx)] + [(nx, y) for y in range(ny)]
            + [(x, ny) for x in range(nx, 0, -1)] + [(0, y) for y in range(ny, 0, -1)])


def cast(field, o, d):
    o = np.broadcast_to(o, d.shape)
    t, hit, start = field.raycast(o, d)
    if not hit.all():
        raise ValueError(f"{(~hit).sum()} rays missed, first from {o[~hit][0].round(3)} towards {d[~hit][0].round(2)}, start {start[~hit][0]:.4f}")
    return o + t[:, None] * d


def edges_of(F):
    e = np.sort(np.concatenate([F[:, [k, (k + 1) % 4]] for k in range(4)]), axis=1)
    return np.unique(e, axis=0, return_inverse=True)


def symmetrise(V, twin):
    return 0.5 * (V + V[twin] * (-1, 1, 1))


def settle(V, F, free, twin, field, rounds, rate=0.5):
    """Even out the free vertices along the surface."""
    e, _ = edges_of(F)
    e = e[(free[e] > 0).any(1)]
    m = np.nonzero(free > 0)[0]
    deg = np.bincount(e.ravel(), minlength=len(V))[m, None]
    V = V.copy()
    for _ in range(rounds):
        avg = np.zeros_like(V)
        np.add.at(avg, e[:, 0], V[e[:, 1]])
        np.add.at(avg, e[:, 1], V[e[:, 0]])
        n = field.gradient(V[m])
        n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
        step = rate * free[m, None] * (avg[m] / deg - V[m])
        step -= (step * n).sum(1)[:, None] * n  # slide along the skin only, or thin tips would shrink away
        V[m] = field.project(V[m] + step, None, 1, 0.01)
        V[m] = 0.5 * (V[m] + V[twin[m]] * FLIP)
    return V


def twins(V):
    """Left/right partner of every vertex of an exactly symmetric mesh."""
    from scipy.spatial import cKDTree
    d, i = cKDTree(V).query(V * FLIP)
    if d.max() > 1e-5 or (i[i] != np.arange(len(V))).any():
        raise ValueError(f"mesh is not symmetric ({1e3 * d.max():.3f} mm)")
    return i


def orient(faces, points):
    """Give all faces the same winding (outward)."""
    faces = [tuple(f) for f in faces]
    owner = {}
    for i, f in enumerate(faces):
        for k in range(4):
            e = f[k], f[(k + 1) % 4]
            owner.setdefault((min(e), max(e)), []).append((i, e[0] < e[1]))
    bad = [e for e, o in owner.items() if len(o) != 2]
    if bad:
        raise ValueError(f"{len(bad)} edges are not shared by exactly two faces, e.g. near {points[list(bad[0])].round(3).tolist()}")
    flip, stack, seen = {0: False}, [0], {0}
    while stack:
        i = stack.pop()
        f = faces[i]
        for k in range(4):
            e = f[k], f[(k + 1) % 4]
            for (j, fwd) in owner[(min(e), max(e))]:
                if j != i and j not in seen:
                    same = (e[0] < e[1]) == fwd
                    flip[j] = flip[i] ^ same
                    seen.add(j)
                    stack.append(j)
    if len(seen) != len(faces):
        raise ValueError(f"mesh is in several pieces: reached {len(seen)} of {len(faces)} faces")
    F = np.array([f[::-1] if flip[i] else f for i, f in enumerate(faces)])
    p = points[F]
    vol = np.einsum("ij,ij->i", p[:, 0], np.cross(p[:, 1], p[:, 2]) + np.cross(p[:, 2], p[:, 3])).sum() / 6
    return F if vol > 0 else F[:, ::-1]


def subdivide(V, F, free, lab, twin):
    """Catmull-Clark; also carries the labels and the left/right twin map."""
    n, m = len(V), len(F)
    e, inv = edges_of(F)
    inv = inv.reshape(4, m).T  # edge k of each face
    k = len(e)

    def refine(A):
        fp = A[F].mean(1)
        fsum = np.zeros((k,) + A.shape[1:])
        np.add.at(fsum, inv.ravel(), np.repeat(fp, 4, axis=0))
        ep = (A[e[:, 0]] + A[e[:, 1]] + fsum) / 4
        val = np.bincount(F.ravel(), minlength=n)[:, None].astype(float)
        Q, R = np.zeros_like(A), np.zeros_like(A)
        np.add.at(Q, F.ravel(), np.repeat(fp, 4, axis=0))
        mid = 0.5 * (A[e[:, 0]] + A[e[:, 1]])
        np.add.at(R, e[:, 0], mid)
        np.add.at(R, e[:, 1], mid)
        vp = (Q / val + 2 * R / val + (val - 3) * A) / val
        return np.concatenate([vp, ep, fp])

    E, C = n + inv, n + k + np.arange(m)
    quads = np.concatenate([np.stack([F[:, i], E[:, i], C, E[:, i - 1]], axis=1) for i in range(4)])
    te = np.sort(twin[e], axis=1)
    key = e[:, 0].astype(np.int64) * n + e[:, 1]
    et = np.searchsorted(key, te[:, 0].astype(np.int64) * n + te[:, 1])
    fk = np.sort(F, axis=1)
    order = np.lexsort(fk.T[::-1])
    tf = np.sort(twin[F], axis=1)
    rank = {tuple(f): i for f, i in zip(fk[order].tolist(), order)}
    ft = np.array([rank[tuple(f)] for f in tf.tolist()])
    return refine(V), quads, refine(free[:, None])[:, 0], refine(lab), np.concatenate([twin, n + et, n + k + ft])
