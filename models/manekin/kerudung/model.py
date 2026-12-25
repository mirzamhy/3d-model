"""The headscarves K1 to K5: where each cloth begins and ends, how it folds, its colour and weave. Measures come from the photos and from the real sizes of the cloth."""

import numpy as np
from scipy.ndimage import gaussian_filter, gaussian_filter1d

from helai import smooth, unit
from kain import RAD, Body, Hood, around, grid, lookup, noise, normals, pleats

MM = 0.001


class Scarf:
    name = ""
    colour = (0.45, 0.38, 0.38)  # linear
    rough, weave = 0.85, "rajut"
    RIM = ((0, 0.226), (60, 0.206), (100, 0.196), (180, 0.186), (-100, 0.200), (-60, 0.210))  # upper edge of the wrap round the neck, below the top of the head
    BULK = ((0, 0.020), (60, 0.025), (100, 0.034), (150, 0.048), (180, 0.052), (-150, 0.048), (-100, 0.034), (-60, 0.025))  # how thick the wrap lies round the neck
    BASE = 0.268  # here the neck ends
    HEM = ((0, 0.30), (90, 0.25), (180, 0.30), (-90, 0.25))  # length of the cloth from the upper edge
    POINTS = 5  # bones per chain
    inner = False  # an inner cap that shows on the forehead
    LAYERS = (((0, 0.002), (180, 0.002)),)  # per layer of the hood: how far behind the opening it begins, by place round the opening (0 = forehead, 90 = the body's left)
    HOOD = 0.0045  # distance of the hood from the hull of the head
    hood_folds = (11, 0.0050)  # number and height of the pleats on the hood
    crinkle = 0.0
    THIN = 0.0016

    def __init__(self, head):
        self.head, self.body = head, Body(head)
        self.fine = 1.0

    def folds(self, phi, s, P, L, rng):
        """Height of the folds of the drape, outwards, metres."""
        return np.zeros(s.shape)

    def tint(self, P, piece):
        return np.ones((len(P), 3))

    def rays(self, P, at, count, seed, reach=0.10):
        """Folds that run out from the point `at` (x, height below the top, front = True), `count` per radian."""
        x, h, front = at
        X, Z = P[..., 0] - x, (self.head.top - P[..., 2]) - h
        r = np.hypot(X, Z)
        turn = np.arctan2(Z, X)
        side = smooth((-(P[..., 1] + 0.01) if front else P[..., 1] + 0.01) / 0.06)
        return pleats(turn * count + 40, seed) * smooth(r / reach) * side

    def rings(self, P, s, tilt, wide, seed, end=0.10):
        """Folds of the wrap round the neck: they run round it, a little slanting."""
        z = self.head.top - P[..., 2]
        return pleats((z + tilt * P[..., 0]) / wide + 60, seed, 1.3) * (1 - smooth((s - end + 0.04) / 0.05)) * smooth(s / 0.012)

    def hang(self, phi, s, L, count, seed):
        """Folds that open towards the hem."""
        p = phi[:, None] / 360 * count
        return pleats(p + 80 + 0 * s, seed, 1.8) * smooth(s / L[:, None]) ** 1.3

    def build(self, rng, columns=360, rows=130, hood=(220, 64)):
        """List of pieces: dict(V, N, F, shade, tint, uv, kind, and for the drape phi index and share of the length)."""
        out = []
        step = 0.010
        far = max(v for _, v in self.HEM) + 0.03
        phi0, D = self.body.drape(self.RIM, self.BULK, self.BASE, far, step=step)
        self.sheet = phi0, D, step
        # the drape on its own net, every column as long as the cloth is there
        phi = np.arange(columns) * 360 / columns - 180
        L = around(self.HEM, phi)
        L = gaussian_filter1d(L, columns / 180, mode="wrap")
        t = np.linspace(0, 1, rows) ** 1.1
        s = L[:, None] * t[None]
        i = (phi[:, None] + 180) / 360 * len(phi0) + 0 * s
        P = lookup(D, i, s / step)
        N = self.out(P)
        warp = 0.5 * noise(rng, P.shape[:2], (columns / 22, rows / 12), 0)
        self.warp = warp
        d = gaussian_filter(self.folds(phi, s, P, L, rng), (columns / 260, rows / 110), mode=("wrap", "nearest")) * self.fine
        soft = gaussian_filter(d, (columns / 90, rows / 60), mode=("wrap", "nearest"))
        X = P + N * d[..., None]
        X = self.lips(X, N, s, L)
        k = X.shape[1] - rows
        pad = lambda a, v0, v1: np.concatenate([np.repeat(a[:, :1], 3, 1) * v0, a, np.repeat(a[:, -1:], k - 3, 1) * v1], 1)
        shade = np.clip(0.86 + 0.14 * (d - soft) / 0.003, 0.45, 1) * (0.80 + 0.20 * smooth(s / 0.03))
        V, F = X.reshape(-1, 3), grid(X)
        F = self.outward(V, F, unit(np.concatenate([np.repeat(N[:, :1], 3, 1), N, np.repeat(N[:, -1:], k - 3, 1)], 1)).reshape(-1, 3))
        share = np.concatenate([np.zeros((columns, 3)), np.repeat(t[None], columns, 0), np.ones((columns, k - 3))], 1)
        out.append(dict(kind="kain", V=V, F=F, N=normals(V, F), shade=pad(shade, 0.55, 0.7).ravel(), uv=np.stack([np.repeat(phi[:, None] / 360 * 1.0, X.shape[1], 1), pad(s, 1, 1)], -1).reshape(-1, 2),
                        phi=np.repeat(phi[:, None], X.shape[1], 1).ravel(), along=pad(s, 1, 1).ravel(), share=share.ravel(), length=np.repeat(L[:, None], X.shape[1], 1).ravel(), drape=True))
        H = Hood(self.body, self.BULK)
        if self.inner:
            out.append(self.cap(H, rng, hood, ((0, 0.0),), 0.0, None, "ciput"))
        for q, back in enumerate(self.LAYERS):
            out.append(self.cap(H, rng, hood, back, self.HOOD + 0.0028 * q, 11 + q, "kain"))
        return out

    def cap(self, H, rng, size, back, gap, seed, kind):
        n, m = size
        u = np.arange(n) * 360 / n
        b = np.maximum(around(back, (u + 180) % 360 - 180), 0.0)
        P, s, d = H.net(n, m, b, gap, near=0.002 + 0.45 * gap)
        N = self.out(P, d)
        f = np.zeros(s.shape)
        if seed:
            f = gaussian_filter(self.pleat(u, s, P, seed), (n / 110, m / 45), mode=("wrap", "nearest")) * self.fine
            f[:, -1] = f[:, -1].mean()
            P = P + N * f[..., None]
        lip = P[:, :1] - 0.0016 * N[:, :1] + 0.4 * (P[:, 1:2] - P[:, :1])
        P, N = np.concatenate([lip, P], 1), np.concatenate([N[:, :1], N], 1)
        s, f = np.concatenate([s[:, :1], s], 1), np.concatenate([f[:, :1], f], 1)
        V, F = P.reshape(-1, 3), grid(P)
        F = self.outward(V, F, N.reshape(-1, 3))
        # what disappears in the wrap round the neck is left out
        phi = np.arctan2(V[:, 0], -(V[:, 1] - (-0.012))) / RAD
        rim, z = around(self.RIM, phi), self.head.top - V[:, 2]
        r = np.hypot(V[:, 0], V[:, 1] + 0.012)
        inside = self.body.around_neck(phi, z) + 0.72 * around(self.BULK, phi) - 0.004
        t = smooth((z - rim + 0.085) / 0.088) * smooth((np.abs(phi) - 35) / 45)  # gathered under the jaw and the nape, so that it goes into the wrap and not over it
        less = 1 - t * np.maximum(1 - inside / r, 0)
        V[:, 0], V[:, 1] = V[:, 0] * less, -0.012 + (V[:, 1] + 0.012) * less
        end = np.minimum(rim + 0.024, 0.255)
        deep = (self.head.top - V[:, 2]) > end
        F = F[~deep[F].all(1)]
        V[deep, 2] = (self.head.top - end)[deep]  # and what is left ends in a clean line
        soft = gaussian_filter(f, (n / 80, m / 40), mode=("wrap", "nearest"))
        shade = np.clip(0.93 + 0.12 * (f - soft) / 0.0015, 0.5, 1)
        shade[:, 0] *= 0.75
        ids, F = np.unique(F, return_inverse=True)
        F = F.reshape(-1, 3)
        uv = np.stack([np.repeat(u[:, None] / 360 * 0.6, P.shape[1], 1), s], -1).reshape(-1, 2)
        V = V[ids]
        return dict(kind=kind, V=V, F=F, N=normals(V, F), shade=shade.ravel()[ids], uv=uv[ids], drape=False)

    def pleat(self, u, s, P, seed):
        """Soft pleats of the hood: the cloth is drawn together under the jaw, from there they fan out over the sides of the head."""
        n, high = self.hood_folds
        y, h = P[..., 1] + 0.075, 0.245 - (self.head.top - P[..., 2])
        r = np.hypot(y, h)
        side = np.where(P[..., 0] > 0, 1, 2)
        t = np.arctan2(h, y) * n / 2 + 30 + 2.5 * r
        f = np.where(side == 1, pleats(t, seed), pleats(t + 9.3, seed + 5))
        return high * f * smooth(s / 0.035) * smooth(np.abs(P[..., 0]) / 0.045) * (1 - 0.65 * smooth((r - 0.12) / 0.14))

    @staticmethod
    def out(P, toward=None):
        """Directions away from the body on a net closed in the first direction."""
        a = np.roll(P, -1, 0) - np.roll(P, 1, 0)
        b = np.gradient(P, axis=1)
        n = np.cross(a, b)
        n = gaussian_filter(unit(n), (2, 2, 0), mode=("wrap", "nearest", "nearest"))
        ref = toward if toward is not None else P - (0, -0.012, 0) * np.ones(3) - P * (0, 0, 1) + (0, 0, 0.02)
        return unit(n * np.sign((n * ref).sum(-1).mean()))

    @staticmethod
    def outward(V, F, N):
        g = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        return F if (g * N[F[:, 0]]).sum() > 0 else F[:, ::-1]

    def lips(self, X, N, s, L):
        """The upper edge is folded over, the hem is turned in: that gives the cloth a thickness where one sees it from the side."""
        a, n = X[:, :1], N[:, :1]
        inward = unit(-n * (1, 1, 0))
        top = [a + 0.010 * inward + (0, 0, -0.012), a + 0.0075 * inward + (0, 0, 0.0005), a + 0.003 * inward + (0, 0, 0.0025)]
        e, m = X[:, -1:], N[:, -1:]
        back = X[:, -4:-3] - e
        back = back * np.minimum(1, 0.015 / np.linalg.norm(back, axis=-1, keepdims=True))  # a narrow hem, also on a coarse net: a wide one comes through the cloth
        return np.concatenate(top + [X, e - 0.6 * self.THIN * m, e - self.THIN * m + back * 0.8], 1)


class Pashmina(Scarf):
    """K1: jersey pashmina over an inner cap, crossed over the forehead; one end over the opposite shoulder, the other long in front."""
    name = "Pashmina"
    colour = (0.445, 0.335, 0.350)
    inner = True
    LAYERS = (((0, 0.020), (35, 0.034), (75, 0.020), (120, 0.003), (180, 0.002), (-120, 0.002), (-75, 0.003), (-30, 0.008)),
              ((0, 0.021), (-35, 0.036), (-75, 0.022), (-120, 0.003), (180, 0.002), (120, 0.002), (75, 0.006), (30, 0.012)))
    # long on the body's right, up to the left shoulder; there the other end covers the upper arm
    HEM = ((-180, 0.40), (-142, 0.42), (-118, 0.345), (-103, 0.272), (-88, 0.255), (-73, 0.29), (-56, 0.45), (-42, 0.60), (-28, 0.61), (-12, 0.52), (6, 0.39), (24, 0.27), (45, 0.215), (70, 0.235), (95, 0.27), (125, 0.30), (155, 0.36))

    def folds(self, phi, s, P, L, rng):
        w = self.warp
        a = self.rings(P + 0.004 * w[..., None], s, 0.35, 0.017, 3)
        b = self.rays(P + 0.010 * w[..., None], (0.115, 0.255, True), 4.6, 5)
        c = self.rays(P + 0.010 * w[..., None], (0.10, 0.23, False), 5.0, 9)
        h = self.hang(phi + 2 * w[:, :1].T[0] * 0, s, L, 26, 7)
        return (0.0065 * a + 0.0095 * b + 0.008 * c + 0.006 * h)


class Viscose(Pashmina):
    """K2: thin viscose pashmina without an inner cap; fine crinkles, one end across the chest over the right shoulder."""
    name = "Pashmina viscose"
    colour = (0.075, 0.016, 0.022)
    inner = False
    weave, rough, THIN = "kusut", 0.9, 0.0010
    LAYERS = (((0, 0.0), (180, 0.0)),)
    hood_folds = (17, 0.0042)
    HEM = ((-180, 0.44), (-145, 0.52), (-119, 0.38), (-103, 0.275), (-88, 0.255), (-72, 0.275), (-52, 0.36), (-36, 0.47), (-20, 0.38), (0, 0.29), (22, 0.215), (45, 0.175), (75, 0.165), (105, 0.20), (140, 0.32))

    def folds(self, phi, s, P, L, rng):
        w = self.warp
        a = self.rings(P + 0.005 * w[..., None], s, 0.45, 0.012, 3)
        b = self.rays(P + 0.008 * w[..., None], (0.105, 0.225, True), 11, 5, 0.12)
        c = self.rays(P + 0.008 * w[..., None], (0.10, 0.22, False), 9, 9, 0.12)
        h = self.hang(phi, s, L, 44, 7)
        return 0.0050 * a + 0.0065 * b + 0.0060 * c + 0.0045 * h


class Square(Scarf):
    """K3: square cloth of 115 cm folded to a triangle and pinned under the chin; the ends lie on the chest, the corner on the back."""
    name = "Segi empat"
    colour = (0.36, 0.30, 0.21)
    weave, rough = "voal", 0.8
    RIM = ((0, 0.229), (60, 0.206), (100, 0.194), (180, 0.180), (-100, 0.194), (-60, 0.206))
    BULK = ((0, 0.016), (55, 0.024), (100, 0.034), (150, 0.049), (180, 0.053), (-150, 0.049), (-100, 0.034), (-55, 0.024))
    LAYERS = (((0, 0.0), (180, 0.0)),)
    hood_folds = (9, 0.0055)
    HEM = ((0, 0.40), (12, 0.385), (40, 0.31), (75, 0.245), (100, 0.245), (140, 0.34), (165, 0.42), (180, 0.445), (-165, 0.42), (-140, 0.34), (-100, 0.245), (-75, 0.245), (-40, 0.31), (-12, 0.385))

    def folds(self, phi, s, P, L, rng):
        w = self.warp
        pin = self.rays(P + 0.006 * w[..., None], (0.0, 0.232, True), 3.6, 5, 0.09)
        nape = self.rays(P + 0.008 * w[..., None], (0.0, 0.16, False), 3.8, 9, 0.14)
        h = self.hang(phi, s, L, 18, 7)
        ridge = np.exp(-(P[..., 0] / 0.010) ** 2) * smooth(-(P[..., 1]) / 0.05) * smooth(s / 0.04)  # the two edges meet in the middle
        return 0.0100 * pin + 0.0075 * nape + 0.0060 * h + 0.004 * ridge


class Wrapped(Scarf):
    """K4: wound closely round the neck, both ends tucked in."""
    name = "Lilit leher"
    colour = (0.70, 0.655, 0.575)
    RIM = ((0, 0.224), (55, 0.200), (100, 0.188), (180, 0.178), (-100, 0.194), (-55, 0.206))
    BULK = ((0, 0.027), (50, 0.029), (90, 0.032), (180, 0.038), (-90, 0.032), (-50, 0.029))
    BASE = 0.280
    HEM = ((0, 0.125), (40, 0.120), (90, 0.110), (180, 0.120), (-90, 0.110), (-40, 0.120))
    LAYERS = (((0, 0.0), (180, 0.0)),)
    hood_folds = (10, 0.0052)
    POINTS = 0

    def folds(self, phi, s, P, L, rng):
        w = self.warp
        z = P + 0.004 * w[..., None]
        a = self.rings(z, s, 0.22, 0.020, 3, 0.16)
        b = self.rings(z, s, -0.30, 0.031, 8, 0.16)
        roll = np.sin(np.pi * np.clip(s / L[:, None], 0, 1)) ** 0.7
        return 0.0105 * a * roll + 0.0055 * b * roll + 0.003 * roll


class Shawl(Pashmina):
    """K5: satin shawl that runs from brown to cream; the wide end hangs straight over the chest, the other over the left shoulder on the back."""
    name = "Selendang gradasi"
    colour = (1.0, 1.0, 1.0)
    inner = False
    weave, rough = "satin", 0.42
    LAYERS = (((0, 0.0), (180, 0.0)),)
    hood_folds = (13, 0.0050)
    HEM = ((-180, 0.44), (-140, 0.44), (-118, 0.34), (-103, 0.272), (-88, 0.255), (-72, 0.28), (-52, 0.40), (-37, 0.61), (-20, 0.62), (10, 0.60), (24, 0.52), (34, 0.36), (48, 0.24), (70, 0.235), (100, 0.30), (140, 0.42))

    def folds(self, phi, s, P, L, rng):
        w = self.warp
        a = self.rings(P + 0.004 * w[..., None], s, 0.40, 0.015, 3)
        b = self.rays(P + 0.008 * w[..., None], (0.120, 0.235, True), 5.0, 5, 0.16)
        c = self.rays(P + 0.008 * w[..., None], (0.10, 0.22, False), 5.5, 9)
        h = self.hang(phi, s, L, 24, 7)
        return 0.0060 * a + 0.0075 * b + 0.0070 * c + 0.0055 * h

    def tint(self, P, piece):
        dark, light = np.array((0.105, 0.052, 0.026)), np.array((0.62, 0.52, 0.33))
        z = self.head.top - P[:, 2]
        front = smooth(-(P[:, 1] - 0.02) / 0.06) * smooth((0.10 - P[:, 0]) / 0.09)
        t = smooth((z - 0.27) / 0.13) * front
        return dark + t[:, None] * (light - dark)


SCARVES = {"K1": Pashmina, "K2": Viscose, "K3": Square, "K4": Wrapped, "K5": Shawl}
