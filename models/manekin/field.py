"""
Signed distance field toolkit used to describe the mannequin bodies (numpy only, no bpy).

A Field is an ordered list of parts. Solid parts are joined with a smooth union; "bump" parts then push the
surface out (or in) by a few millimetres, which is how muscles, lips, eyelids and creases are drawn.

Coordinates: metres, x = the body's left, y = back, z = up (the body faces -Y).
Only the left half is described. Queries are folded to x >= 0, so the result is always symmetric; parts that
touch the centre line set both=True and are evaluated for both sides, which keeps the seam smooth.
"""

import numpy as np

MARGIN = 0.08  # beyond this distance a part has no influence


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def pchip(ts, vals, t):
    """Monotone cubic interpolation: passes through the table without overshooting."""
    ts, vals = np.asarray(ts, float), np.asarray(vals, float)
    if len(ts) == 2:
        return np.interp(t, ts, vals)
    h, m = np.diff(ts), np.zeros_like(vals)
    d = np.diff(vals) / h
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(ts) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    t = np.clip(t, ts[0], ts[-1])
    i = np.clip(np.searchsorted(ts, t) - 1, 0, len(ts) - 2)
    s = (t - ts[i]) / h[i]
    s2, s3 = s * s, s * s * s
    return ((2 * s3 - 3 * s2 + 1) * vals[i] + (s3 - 2 * s2 + s) * h[i] * m[i]
            + (-2 * s3 + 3 * s2) * vals[i + 1] + (s3 - s2) * h[i] * m[i + 1])


def smooth_profile(ts, vals, grid, sigma):
    """PCHIP, then a small Gaussian blur so highlights have no curvature breaks."""
    y = pchip(ts, vals, grid)
    n = int(np.ceil(3 * sigma / (grid[1] - grid[0])))
    if n < 1:
        return y
    w = np.exp(-0.5 * (np.arange(-n, n + 1) * (grid[1] - grid[0]) / sigma) ** 2)
    left = 2 * y[0] - y[1:n + 1][::-1]
    right = 2 * y[-1] - y[-n - 1:-1][::-1]
    return np.convolve(np.concatenate([left, y, right]), w / w.sum(), "valid")


class Part:
    op = "add"

    def __init__(self, group, k=0.0, both=False):
        self.group, self.k, self.both = group, k, both


class Loft(Part):
    """Tube along a straight axis. rows: (s, centre_u, centre_v, r_u+, r_u-, r_v+, r_v-, exponent)."""

    def __init__(self, a, axis, v, rows, group, k=0.0, both=False, sigma=0.008):
        super().__init__(group, k, both)
        self.a, self.ax = np.asarray(a, float), unit(axis)
        v = np.asarray(v, float)
        self.v = unit(v - self.ax * (v @ self.ax))
        self.u = np.cross(self.v, self.ax)
        rows = np.asarray(rows, float)
        self.s0, self.s1 = rows[0, 0], rows[-1, 0]
        self.grid = np.linspace(self.s0, self.s1, 400)
        self.cols = [smooth_profile(rows[:, 0], rows[:, c], self.grid, sigma) for c in range(1, 8)]
        r = rows[:, 3:7].max() + np.abs(rows[:, 1:3]).max()
        ends = np.stack([self.a + self.ax * self.s0, self.a + self.ax * self.s1])
        self.lo, self.hi = ends.min(0) - r, ends.max(0) + r

    def dist(self, p):
        q = p - self.a
        s = q @ self.ax
        cu, cv, up, um, vp, vm, n = (np.interp(s, self.grid, c) for c in self.cols)
        du, dv = q @ self.u - cu, q @ self.v - cv
        ru, rv = np.where(du > 0, up, um), np.where(dv > 0, vp, vm)
        rho = np.sqrt(du * du + dv * dv) + 1e-7
        k0 = ((np.abs(du) / ru) ** n + (np.abs(dv) / rv) ** n) ** (1 / n) + 1e-9
        d = rho - rho / k0
        ds = np.maximum(self.s0 - s, s - self.s1)
        return np.minimum(np.maximum(d, ds), 0) + np.hypot(np.maximum(d, 0), np.maximum(ds, 0))


class Chain(Part):
    """Round cones along a polyline. pts: (n, 3), radii: n values."""

    def __init__(self, pts, radii, group, k=0.0, both=False):
        super().__init__(group, k, both)
        self.p, self.r = np.asarray(pts, float), np.asarray(radii, float)
        self.lo = (self.p - self.r[:, None]).min(0)
        self.hi = (self.p + self.r[:, None]).max(0)

    def dist(self, p):
        best = np.full(len(p), np.inf)
        for a, b, ra, rb in zip(self.p[:-1], self.p[1:], self.r[:-1], self.r[1:]):
            ab = b - a
            h = np.clip((p - a) @ ab / (ab @ ab), 0, 1)
            best = np.minimum(best, np.linalg.norm(p - a - h[:, None] * ab, axis=1) - (ra + (rb - ra) * h))
        return best


class Ellipsoid(Part):
    def __init__(self, c, r, group, k=0.0, both=False, rot=None):
        super().__init__(group, k, both)
        self.c, self.r = np.asarray(c, float), np.asarray(r, float)
        self.rot = np.eye(3) if rot is None else np.asarray(rot, float)  # columns = local axes
        e = np.sqrt(((self.rot * self.r) ** 2).sum(1))
        self.lo, self.hi = self.c - e, self.c + e

    def dist(self, p):
        q = (p - self.c) @ self.rot
        k0 = np.linalg.norm(q / self.r, axis=1)
        k1 = np.linalg.norm(q / (self.r * self.r), axis=1) + 1e-9
        return k0 * (k0 - 1) / k1


class Grid(Part):
    """Sampled distance field with cubic B-spline interpolation (smooth curvature). `fine` grids take over inside their box."""

    def __init__(self, data, box, fine=()):
        super().__init__(None)
        self.data, self.origin, self.step = np.asarray(data, np.float32), np.asarray(box[:3], float), float(box[3])
        self.fine = fine
        self.lo = self.origin + MARGIN
        self.hi = self.origin + self.step * (np.array(self.data.shape) - 1) - MARGIN

    def sample(self, p):
        n = np.array(self.data.shape)
        u = np.clip((p - self.origin) / self.step, 1, n - 2.001)
        i = u.astype(int)
        t = u - i
        w = np.stack([(1 - t) ** 3, 3 * t ** 3 - 6 * t ** 2 + 4, -3 * t ** 3 + 3 * t ** 2 + 3 * t + 1, t ** 3]) / 6
        flat, base = self.data.ravel(), ((i[:, 0] - 1) * n[1] + i[:, 1] - 1) * n[2] + i[:, 2] - 1
        out = np.zeros(len(p))
        for a in range(4):
            for b in range(4):
                wab, k = w[a, :, 0] * w[b, :, 1], base + (a * n[1] + b) * n[2]
                out += wab * sum(w[c, :, 2] * flat[k + c] for c in range(4))
        return out

    def dist(self, p):
        d = self.sample(p)
        for g in self.fine:
            hi = g.origin + g.step * (np.array(g.data.shape) - 1)
            m = np.clip(np.minimum(p - g.origin, hi - p).min(1) / 0.012, 0, 1)
            idx = np.nonzero(m > 0)[0]
            if len(idx):
                w = m[idx] ** 2 * (3 - 2 * m[idx])
                d[idx] += (g.sample(p[idx]) - d[idx]) * w
        return d


class Bump(Part):
    """Gaussian push of height h along the normal around an ellipsoidal centre (negative h = dent)."""
    op = "bump"

    def __init__(self, c, r, h, group, both=False, rot=None):
        super().__init__(group, 0, both)
        self.c, self.h = np.asarray(c, float), h
        self.r = np.broadcast_to(np.asarray(r, float), 3)
        self.rot = np.eye(3) if rot is None else np.asarray(rot, float)
        e = 2.6 * np.sqrt(((self.rot * self.r) ** 2).sum(1)) - MARGIN
        self.lo, self.hi = self.c - e, self.c + e

    def dist(self, p):
        q = (p - self.c) @ self.rot / self.r
        return self.h * np.exp(-(q * q).sum(1))


class Ridge(Part):
    """Gaussian push along a polyline; r and h are per point, so a line can fade out at its ends."""
    op = "bump"

    def __init__(self, pts, r, h, group, both=False):
        super().__init__(group, 0, both)
        self.p = np.asarray(pts, float)
        n = len(self.p)
        self.r, self.h = np.broadcast_to(np.asarray(r, float), n), np.broadcast_to(np.asarray(h, float), n)
        e = 2.6 * self.r.max() - MARGIN
        self.lo, self.hi = self.p.min(0) - e, self.p.max(0) + e

    def dist(self, p):
        best, val = np.full(len(p), np.inf), np.zeros(len(p))
        for i in range(len(self.p) - 1):
            a, ab = self.p[i], self.p[i + 1] - self.p[i]
            t = np.clip((p - a) @ ab / (ab @ ab), 0, 1)
            d2 = ((p - a - t[:, None] * ab) ** 2).sum(1)
            r = self.r[i] + (self.r[i + 1] - self.r[i]) * t
            h = self.h[i] + (self.h[i + 1] - self.h[i]) * t
            m = d2 < best
            best[m] = d2[m]
            val[m] = (h * np.exp(-d2 / (r * r)))[m]
        return val


MIRROR = np.array((-1.0, 1.0, 1.0))
TETRA = np.array(((1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)), float)


class Field:
    def __init__(self, parts):
        self.parts = parts

    def __call__(self, p, groups=None):
        p = np.asarray(p, float).reshape(-1, 3) * 1.0
        p[:, 0] = np.abs(p[:, 0])
        d = np.full(len(p), MARGIN)
        for part in self.parts:
            if groups is not None and part.group is not None and part.group not in groups:
                continue
            for q in ((p, p * MIRROR) if part.both else (p,)):
                idx = np.nonzero(((q > part.lo - MARGIN) & (q < part.hi + MARGIN)).all(1))[0]
                if not len(idx):
                    continue
                v = part.dist(q[idx])
                if part.op == "bump":
                    d[idx] -= v
                elif part.op == "cut":
                    d[idx] = -smin(-d[idx], -v, part.k)
                else:
                    # Fade the blend out before MARGIN, otherwise the edge of the part's box shows as a line.
                    cur, w = d[idx], np.clip((MARGIN - v) / (0.4 * MARGIN), 0, 1)
                    d[idx] = cur + (smin(cur, np.minimum(v, MARGIN), part.k) - cur) * w * w * (3 - 2 * w)
        return d

    def gradient(self, p, groups=None, h=4e-4):
        p = np.asarray(p, float)
        g = np.zeros_like(p)
        for e in TETRA:
            g += self(p + h * e, groups)[:, None] * e
        return g / (4 * h)

    def project(self, p, groups=None, steps=6, limit=0.02):
        """Newton steps onto the surface; each step is limited so points cannot jump to another limb."""
        p = np.array(p, float)
        for _ in range(steps):
            f = self(p, groups)
            g = self.gradient(p, groups)
            step = f[:, None] * g / np.maximum((g * g).sum(1), 0.05)[:, None]
            n = np.linalg.norm(step, axis=1)
            step *= np.minimum(1, limit / np.maximum(n, 1e-12))[:, None]
            p -= step
        return p

    def raycast(self, o, d, groups=None, reach=0.30):
        """Distance along each ray from an inside point to where it first leaves the body."""
        o, d = np.asarray(o, float), np.asarray(d, float)
        n = len(o)
        start = self(o, groups)
        lo, hi, hit = np.zeros(n), np.zeros(n), start > 0
        t, f, act = np.zeros(n), start.copy(), np.nonzero(start <= 0)[0]
        while len(act):
            lo[act] = t[act]
            t[act] += np.clip(-0.8 * f[act], 0.0008, 0.02)
            f[act] = self(o[act] + t[act][:, None] * d[act], groups)
            out = f[act] > 0
            hi[act[out]], hit[act[out]] = t[act[out]], True
            act = act[~out & (t[act] < reach)]
        hit[start > 0] = False
        for _ in range(10):
            mid = 0.5 * (lo + hi)
            inside = self(o + mid[:, None] * d, groups) <= 0
            lo, hi = np.where(inside, mid, lo), np.where(inside, hi, mid)
        return np.where(hit, lo, 0.0), hit, start
