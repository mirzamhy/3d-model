"""
The styles. Every table row is (azimuth, elevation, value): azimuth 0 = face, 90 = side, 180 = back; elevation 90 = top.
Thickness and length in millimetres, read off the photos in referensi.json with the ear as the ruler (see README.md).
"""

import numpy as np

from scipy.interpolate import make_interp_spline
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree

from ayun import Chains
from helai import Line, Table, angles, clump, fibonacci, grow, heading, resample, smooth, spread, strips, unit

MM = 0.001
# Lowest hair by azimuth: forehead, corner of the forehead, temple, sideburn, around the ear, nape
LINE = {"pria": [(0, 31), (20, 32), (38, 34), (52, 31), (60, 22), (65, 8), (68, -10), (71, -21), (77, -22), (80, -8), (84, 3), (97, 4), (108, -1), (115, -16), (122, -33), (135, -44), (155, -49), (180, -51)],
        "wanita": [(0, 34), (14, 33), (28, 30.5), (40, 27), (50, 21.5), (58, 14), (64, 4), (69, -8), (74, -13), (79, -9), (84, 3), (97, 4), (108, -1), (115, -16), (122, -31), (135, -42), (155, -47), (180, -48)]}


class Style:
    part = hang = False
    SKIN = 0.9  # how clearly the skin shows along a part
    lopsided = ()  # tables that name both sides themselves
    points, uneven, stray, rise, tuck, clear = 12, 0.25, 0.10, 0.016, 0.0, 0.0
    colour = (0.050, 0.035, 0.027)  # linear: black-brown
    fade = [(0, 40, 5), (60, 10, 5), (72, -15, 6), (100, 5, 6), (180, -40, 10)]  # width of the soft edge, mm
    over_ = [(0, 90, 90), (0, 40, 60), (40, 40, 45), (62, 20, 14), (75, 0, 4), (95, 5, 5), (115, -10, 3), (135, -30, 2), (180, -40, 2), (180, 20, 10)]  # how far hair may hang past the hairline, mm
    begin = 0.5  # share of the soft edge that has only stubble
    turn, roll = 0.020, 0.16
    FILLING = False  # solid() is the inside of the hair, not something worn in it
    nape = False  # hair that reaches down onto the neck
    LIFT = 0.0  # share of the height a strand has at its root already, where hair parts in thick hair
    TIED = False  # all strands run to a tie
    even = False  # simple version: all locks wave side by side in step, so that no holes open between them
    APART, DEEP, SOFT, CLOSE = 20, 3.5, 2.0, 6.5  # simple version: width of a lock and depth of the furrow beside it, how far edges are rounded and half the gaps that are filled, mm
    face_free = 1.5  # strips keep at least this far from the skin, mm

    def __init__(self, head):
        self.head = head
        rows = LINE[head.gender]
        self.line = Line(head, rows if head.ears else [q for q in rows if not 61 < q[0] < 120])  # without ears the hairline runs straight from the temple to the nape
        self.tables = {k: Table(getattr(self, k + "_"), k not in self.lopsided) for k in ("thick", "length", "flow", "over")}
        self.edge = Table(self.fade)

    def thick(self, d):
        return self.tables["thick"](d) * MM

    def over(self, d):
        return self.tables["over"](d)

    def room(self, d):
        """Longest strand that still ends where the cut allows it."""
        return self.line(d) + (self.over(d) - self.begin * self.edge(d)) * MM

    def extra(self, d):
        return 0.0

    def keep(self, P):
        return np.ones(len(P), bool)

    def length(self, d):
        return np.maximum(self.tables["length"](d), 3) * MM

    def flow(self, d, side, p):
        return self.tables["flow"](d)

    def cover(self, p, n):
        d = unit(p - self.head.c)
        inside = self.line(d)
        dens = np.clip(inside / (self.edge(d) * MM), 0, 1) ** 0.75 * (np.abs(p[:, 2] - self.head.c[2]) < 0.2)
        if self.part:  # the skin shows along the part
            dens = dens * (1 - self.SKIN * np.exp(-((p[:, 0] - self.PART) / 0.0016) ** 2) * smooth((self.PART_END - p[:, 1]) / 0.02))
        return dens

    def set(self, rng, count, layer, width, columns, clumps=None, wave=0.0, turns=1.0, frizz=0.0, where=None, short=9, **k):
        """One layer of strips: count = strips for a whole sphere, width in mm."""
        d = fibonacci(count, rng.uniform(0, 6))
        d = unit(d + rng.normal(0, 0.9 / np.sqrt(count), d.shape))
        ok = (self.line(d) > self.edge(d) * MM * self.begin * rng.uniform(0.75, 1.3, len(d))) & (np.minimum(self.length(d), self.room(d)) > short * MM)
        if where is not None:
            ok &= where(d)
        d = d[ok]
        layers = np.clip(layer + rng.uniform(-0.12, 0.12, len(d)), 0, 1)
        P, U, free, L = grow(self.head, self, d, layers, rng)
        if clumps:
            P, _ = clump(P, rng, *clumps)
        ok = self.keep(P)
        P, U, free, L, d, layers = P[ok], U[ok], free[ok], L[ok], d[ok], layers[ok]
        P = spread(P, U, rng, wave * MM, turns, frizz * MM)
        P = self.shape(P, U, d, layers, rng)
        g, away = self.head.gap(P.reshape(-1, 3))
        need = np.minimum(np.linspace(0, 6, P.shape[1]), 1)[None] * (self.face_free + 1.5 * layers[:, None]) * MM
        P = P + (away * np.maximum(need.ravel() - g, 0)[:, None]).reshape(P.shape)
        w = np.full(len(d), width * MM) * rng.uniform(0.75, 1.25, len(d))
        w = np.minimum(w, 0.26 * L + 0.0012)
        col = rng.choice(columns, len(d))
        if not self.hang and "taper" not in k:  # the shortest hair at the edges is thin and loose, not a tuft
            edge = self.room(d) < 0.020
            w, col = np.where(edge, w * 0.7, w), np.where(edge, 2 + (rng.uniform(0, 1, len(d)) < 0.55), col)
        return dict(P=P, U=U, width=w, column=col, free=free, roots=d, layer=layers, tone=rng.uniform(0.72, 1.12, len(d)), roll=self.roll, **k)

    def whorl(self, d, f, at, size=0.42, twist=1.1):
        """Hair turns around its whorl instead of leaving a bare star there."""
        m = heading(*at)
        r = np.linalg.norm(d - m, axis=1)
        away = unit(d - m)
        turn = np.cross(d, away)
        near = smooth(1 - r / size)[:, None]
        return unit(f) * (1 - near) + near * unit(away + twist * turn)

    def axis(self, p):
        """Middle of the hanging hair at the height of p; strips face away from it."""
        return p * (0, 0, 1) + self.head.c * (1, 1, 0)

    def shape(self, P, U, d, layers, rng):
        return P


class LowTaper(Style):
    """P3: long textured top that falls over the forehead; only sideburns and nape are faded."""
    thick_ = [(0, 90, 25), (0, 62, 29), (0, 40, 26), (0, 20, 23), (0, 0, 17), (45, 55, 28), (45, 25, 23), (45, 0, 14), (90, 60, 26), (90, 32, 21), (90, 14, 14), (90, 0, 7), (68, -5, 5),
              (135, 50, 26), (135, 22, 23), (135, 0, 17), (135, -28, 7), (180, 62, 25), (180, 32, 25), (180, 5, 20), (180, -20, 12), (180, -45, 2)]
    length_ = [(0, 90, 85), (0, 60, 98), (0, 34, 74), (45, 55, 84), (45, 34, 54), (90, 60, 62), (90, 30, 38), (90, 12, 16), (68, 5, 9), (70, -15, 3), (66, 15, 7), (135, 50, 52), (135, 15, 34), (135, -20, 14),
               (180, 60, 55), (180, 25, 42), (180, -5, 28), (180, -28, 12), (180, -45, 4)]
    flow_ = [(0, 90, 0, -1, 0), (0, 60, 0, -1, -.35), (0, 32, 0, -.5, -1), (0, 0, 0, 0, -1), (45, 60, .45, -1, -.45), (45, 32, .15, -.5, -1), (45, 0, 0, 0, -1), (90, 65, .6, -.6, -1),
             (90, 32, 0, -.25, -1), (90, 0, 0, .15, -1), (135, 60, .5, -.1, -1), (135, 25, .1, 0, -1), (135, -20, 0, .1, -1), (180, 76, 0, -1, .1), (180, 48, 0, .3, -1), (180, 10, 0, 0, -1), (180, -30, 0, 0, -1)]
    fade = [(0, 40, 5), (55, 25, 7), (66, 8, 14), (72, -12, 12), (90, 6, 12), (110, 0, 12), (125, -30, 26), (180, -40, 36), (180, 0, 30)]
    over_ = [(0, 90, 90), (0, 40, 72), (30, 40, 62), (45, 38, 42), (62, 20, 14), (75, 0, 4), (95, 5, 5), (115, -10, 3), (135, -30, 2), (180, -40, 2), (180, 20, 10)]
    rise, uneven, begin = 0.020, 0.32, 0.6

    def flow(self, d, side, p):
        front = np.clip(-d[:, 1], 0, 1) * np.clip(d[:, 2] + 0.2, 0, 1)
        return self.whorl(d, self.tables["flow"](d) + front[:, None] * np.array((0.55, 0, 0)), (170, 57))

    def layers(self, rng):
        return [self.set(rng, 1300, 0.22, 10, (0, 1), short=5), self.set(rng, 1700, 0.58, 8.5, (1, 1, 2), clumps=(5, 0.4), wave=1.2, short=5),
                self.set(rng, 1700, 0.92, 7.5, (1, 2, 2), clumps=(7, 0.55), wave=2.0, frizz=1.5, short=5), self.set(rng, 420, 1.0, 7, (3,), clumps=(5, 0.4), wave=3, frizz=4)]


class FrenchCrop(Style):
    """P7: short rough top combed forward to a straight fringe above the brow; sides faded up to the temple."""
    thick_ = [(0, 90, 21), (0, 62, 23), (0, 42, 20), (0, 25, 15), (0, 10, 12), (45, 58, 21), (45, 36, 16), (45, 15, 9), (90, 66, 20), (90, 46, 15), (90, 30, 7), (90, 12, 4), (90, 0, 3),
              (135, 55, 20), (135, 28, 14), (135, 0, 7), (135, -30, 3), (180, 62, 20), (180, 32, 18), (180, 5, 13), (180, -20, 7), (180, -45, 2)]
    length_ = [(0, 90, 46), (0, 60, 48), (0, 34, 36), (45, 58, 42), (45, 36, 28), (90, 66, 38), (90, 45, 22), (90, 28, 11), (90, 12, 6), (68, 5, 4), (135, 50, 32), (135, 20, 18), (135, -10, 8),
               (180, 60, 34), (180, 25, 24), (180, -5, 15), (180, -28, 7), (180, -45, 3)]
    flow_ = [(0, 90, 0, -1, 0), (0, 60, 0, -1, -.4), (0, 32, 0, -.45, -1), (0, 0, 0, 0, -1), (45, 60, .15, -1, -.3), (45, 36, .05, -.6, -1), (45, 0, 0, 0, -1), (90, 65, .3, -1, -.6),
             (90, 40, 0, -.5, -1), (90, 0, 0, .1, -1), (135, 60, .5, -.4, -1), (135, 25, .1, -.1, -1), (135, -20, 0, .1, -1), (180, 76, 0, -1, .1), (180, 48, 0, .3, -1), (180, 10, 0, 0, -1), (180, -30, 0, 0, -1)]
    over_ = [(0, 90, 60), (0, 36, 29), (25, 36, 27), (45, 36, 20), (62, 22, 6), (75, 0, 2), (95, 5, 2), (115, -10, 2), (135, -30, 2), (180, -40, 2), (180, 20, 8)]
    fade = [(0, 40, 4), (50, 34, 6), (62, 20, 20), (72, -8, 26), (75, 20, 34), (90, 8, 46), (112, 0, 48), (128, -30, 42), (180, -40, 46), (180, 0, 34)]
    rise, uneven, begin = 0.013, 0.12, 0.72

    def flow(self, d, side, p):
        return self.whorl(d, self.tables["flow"](d), (172, 56), 0.36)

    def layers(self, rng):
        fringe = lambda d: (d[:, 1] < -0.45) & (d[:, 2] > 0.3)
        return [self.set(rng, 1700, 0.22, 8, (0, 1), short=4), self.set(rng, 2200, 0.58, 7, (1, 1, 2), clumps=(6, 0.5), wave=1.2, frizz=1.0, short=5),
                self.set(rng, 2200, 0.92, 6, (1, 2), clumps=(7, 0.65), wave=1.8, frizz=2.5, short=5), self.set(rng, 1500, 0.55, 7, (0, 0, 1), where=fringe),
                self.set(rng, 500, 1.0, 6, (2, 3), clumps=(5, 0.5), wave=2, frizz=4)]

    def shape(self, P, U, d, layers, rng):
        """Tips on top stand off a little, which gives the rough look."""
        s = np.linspace(0, 1, P.shape[1])[None, :, None]
        top = smooth((d[:, 2] - 0.45) / 0.3) * rng.uniform(0, 1, len(d)) ** 2
        return P + 0.007 * top[:, None, None] * s ** 2 * U


class SidePart(Style):
    """P12: parted on the body's left, the long side combed over and lifted at the forehead, sides combed back."""
    part = True
    lopsided = ("thick", "length")
    PART, PART_END = 0.036, -0.045  # metres left of the middle, and how far back it runs
    thick_ = [(0, 90, 25), (0, 62, 31), (0, 42, 33), (0, 28, 22), (-35, 60, 29), (-35, 36, 26), (-60, 30, 17), (-90, 65, 26), (-90, 38, 19), (-90, 14, 11), (-90, 0, 5), (-70, 0, 5),
              (24, 48, 15), (24, 66, 17), (60, 76, 22), (120, 72, 24), (35, 34, 7), (50, 45, 12), (60, 28, 9), (90, 66, 18), (90, 40, 14), (90, 14, 9), (90, 0, 5), (70, 0, 4),
              (135, 55, 19), (135, 22, 16), (135, 0, 11), (135, -30, 5), (-135, 55, 23), (-135, 22, 18), (-135, 0, 11), (-135, -30, 5), (180, 62, 21), (180, 32, 20), (180, 5, 16), (180, -20, 9), (180, -45, 3)]
    length_ = [(0, 90, 88), (0, 60, 100), (0, 34, 92), (-40, 50, 70), (-40, 36, 62), (-90, 60, 55), (-90, 30, 32), (-90, 10, 18), (-70, 0, 9), (30, 60, 80), (24, 40, 60), (45, 40, 42), (90, 60, 48), (90, 30, 30),
               (90, 10, 18), (70, 0, 9), (135, 50, 48), (135, 15, 30), (135, -20, 14), (-135, 50, 48), (-135, 15, 30), (-135, -20, 14), (180, 60, 52), (180, 25, 38), (180, -5, 25), (180, -28, 13), (180, -45, 6)]
    # right of the part: over the head to the body's right and back; flow_ itself is for the left side and the back
    flow_ = [(20, 45, .8, .9, -.7), (45, 38, .3, 1, -.7), (65, 15, 0, 1, -.7), (90, 65, .7, .5, -.9), (90, 35, 0, .8, -1), (90, 0, 0, .7, -1), (70, -10, 0, .1, -1), (135, 50, .4, .4, -1), (135, 15, 0, .4, -1),
             (135, -25, -.1, .1, -1), (180, 85, 0, 1, 0), (180, 60, 0, 1, -.5), (180, 20, 0, 0, -1), (180, -30, 0, 0, -1), (0, 60, .8, 1, 0)]
    over_ = [(0, 90, 90), (0, 36, 40), (-40, 40, 40), (-62, 20, 12), (30, 40, 12), (62, 20, 8), (75, 0, 3), (95, 5, 5), (115, -10, 4), (135, -30, 3), (180, -40, 3), (180, 20, 12)]
    fade = [(0, 40, 5), (55, 25, 5), (66, 8, 8), (72, -12, 9), (90, 6, 9), (110, 0, 10), (125, -30, 16), (180, -40, 20), (180, 0, 20)]
    rise, uneven, stray = 0.018, 0.15, 0.05

    def __init__(self, head):
        super().__init__(head)
        self.over_top = Table([(0, 34, -.55, -.25, 1), (0, 48, -.75, .35, .5), (0, 70, -1, .55, 0), (0, 90, -1, .8, 0), (-30, 38, -.8, .5, -.1), (-45, 55, -1, .7, -.5), (-62, 28, -.3, 1, -.7), (-90, 60, -.6, .7, -1),
                               (-90, 30, 0, .8, -1), (-90, 0, 0, .7, -1), (-70, -10, 0, .1, -1), (-135, 50, -.4, .4, -1), (-135, 15, 0, .4, -1), (-135, -25, .1, .1, -1), (180, 85, -.3, 1, 0),
                               (180, 60, 0, 1, -.5), (180, 20, 0, 0, -1), (180, -30, 0, 0, -1), (30, 50, -1, .4, .2)], mirror=False)

    def side(self, d):
        x = self.head.skull(d)[0] * d[:, 0]
        return np.where(x > self.PART, 1.0, -1.0)

    def flow(self, d, side, p):
        back = smooth((d[:, 1] + 0.05) / 0.35)[:, None]
        a, b = self.tables["flow"](d), self.over_top(d)
        f = np.where((side > 0)[:, None], a, b)
        return f * (1 - back) + back * np.where(d[:, :1] > 0, a, b)

    def layers(self, rng):
        return [self.set(rng, 1300, 0.22, 10, (0, 1), short=5), self.set(rng, 1700, 0.58, 9, (0, 1), clumps=(4, 0.25), wave=0.8, short=5),
                self.set(rng, 1700, 0.94, 8, (0, 1, 1), clumps=(7, 0.4), wave=1.4, frizz=0.8, short=5), self.set(rng, 260, 1.0, 7, (3,), clumps=(4, 0.3), wave=2, frizz=2.5)]


class Hanging(Style):
    """Hair that leaves the head at its widest place and hangs."""
    hang = True
    points = 22
    clear = 0.010
    over_ = [(0, 90, 900), (180, 0, 900)]
    fade = [(0, 40, 4), (60, 10, 5), (72, -10, 6), (100, 5, 6), (180, -40, 8)]
    rise, uneven, stray = 0.022, 0.0, 0.03
    roll = 0.07
    level = 0.12  # vertical part of the skull normal where the hair lets go

    def leaves(self, d, n):
        return (n[:, 2] < self.level) & (self.line(d) < 0.075)

    def length(self, d):
        return np.full(len(d), self.long)


class Bob(Hanging):
    """W2: blunt bob to the chin, parted a little off the middle, ends turned in."""
    part = True
    PART, PART_END = -0.012, -0.03
    long = 0.40
    thick_ = [(0, 90, 15), (0, 60, 13), (0, 36, 8), (45, 60, 17), (45, 30, 15), (45, 0, 13), (90, 60, 18), (90, 30, 21), (90, 0, 24), (135, 60, 20), (135, 20, 26), (135, -20, 24), (180, 65, 21), (180, 30, 26), (180, 0, 27), (180, -30, 20)]
    length_ = [(0, 90, 400), (180, 0, 400)]
    flow_ = [(0, 90, 1, .15, 0), (8, 60, 1, .1, -.2), (8, 34, 1, .25, -.45), (30, 45, 1, .25, -.8), (30, 32, 1, .35, -.9), (55, 40, .7, .2, -1), (60, 15, .2, .2, -1), (90, 60, 1, .1, -1), (90, 20, 0, .05, -1), (90, -10, 0, 0, -1),
             (135, 60, .8, .7, -.9), (135, 10, 0, 0, -1), (180, 80, 0, 1, -.1), (180, 50, 0, .7, -1), (180, 0, 0, 0, -1), (180, -30, 0, 0, -1)]

    def side(self, d):
        x = self.head.skull(d)[0] * d[:, 0]
        return np.where(x > self.PART, 1.0, -1.0)

    def flow(self, d, side, p):
        e = d * np.stack([side, np.ones(len(d)), np.ones(len(d))], 1)
        e = np.stack([np.maximum(e[:, 0], 0.02), e[:, 1], e[:, 2]], 1)
        f = self.tables["flow"](unit(e)) * np.stack([side, np.ones(len(d)), np.ones(len(d))], 1)
        back = smooth((d[:, 1] - 0.05) / 0.5)[:, None]  # behind the crown there is no part any more
        return f * (1 - back) + back * self.tables["flow"](d)

    def chains(self, P):
        """Eleven short chains round the back and the sides, from the ear to the ends."""
        top, z = self.head.top, self.head.top - np.array((0.125, 0.180, 0.232))
        turn = lambda p: np.arctan2(p[..., 0] - self.head.c[0], p[..., 1] - self.head.c[1])  # 0 = back
        lim, c = np.radians(138), 11
        A = np.linspace(-lim, lim, c)
        Q = P.reshape(-1, 3)
        q = turn(Q)
        X = np.array([[np.append(Q[(np.abs(q - a) < 0.17) & (np.abs(Q[:, 2] - h) < 0.012)].mean(0)[:2], h) for h in z] for a in A])
        return Chains(X, lambda p: (turn(p) + lim) / (2 * lim) * (c - 1), lambda p: np.interp(top - p[:, 2], top - z, (0, 1, 2), left=-1), (0.10, 0.05), side=0.5)

    def hem(self, d, layer, rng):
        az = np.abs(angles(d)[0])
        return self.head.top - np.interp(az, (0, 60, 120, 180), (0.243, 0.240, 0.226, 0.218)) + 0.010 * (1 - layer) + rng.normal(0, 0.0022, len(d))

    def keep(self, P):
        face = (np.abs(P[:, :, 0]) < 0.050) & (P[:, :, 1] < -0.105) & (P[:, :, 2] < self.head.top - 0.075)
        return ~face.any(1)

    def fall(self, head, p, v, d, layer, s, past, L):
        r = unit((p - self.axis(p)) * (1, 1, 0))
        z = head.top - p[:, 2]
        turn = 0.62 * smooth((z - 0.135) / 0.075)
        out = 0.05 * (1 - smooth((z - 0.10) / 0.04))
        face = smooth((-p[:, 1] - 0.10) / 0.05)[:, None] * np.array((0, 0.25, 0))  # nothing swings in front of the face
        return unit(-r * (turn - out)[:, None] + face + np.array((0, 0, -1.0)))

    def layers(self, rng):
        return [self.set(rng, 420, 0.15, 17, (0,), wave=0.6), self.set(rng, 560, 0.45, 15, (0,), wave=0.8), self.set(rng, 700, 0.75, 13, (0, 1), clumps=(4, 0.15), wave=0.9),
                self.set(rng, 800, 0.97, 11, (0, 1), clumps=(5, 0.25), wave=1.1, frizz=0.6), self.set(rng, 150, 1.0, 9, (3,), wave=2, frizz=2)]


class LongStraight(Bob):
    """W6: straight to the waist, cut level, everything behind the shoulders."""
    PART, PART_END = 0.0, -0.03
    long = 0.86
    points = 36
    APART, DEEP = 24, 3.0
    clear = 0.020
    thick_ = [(0, 90, 11), (0, 60, 10), (0, 36, 6), (45, 60, 13), (45, 30, 11), (45, 0, 9), (90, 60, 13), (90, 30, 12), (90, 0, 11), (135, 60, 16), (135, 20, 20), (135, -20, 18), (180, 65, 17), (180, 30, 20), (180, 0, 21), (180, -30, 18)]
    length_ = [(0, 90, 860), (180, 0, 860)]
    flow_ = [(0, 90, 1, .25, 0), (8, 60, 1, .35, -.2), (8, 34, 1, .55, -.35), (30, 45, 1, .6, -.6), (30, 32, 1, .8, -.6), (55, 40, .5, .9, -.8), (60, 15, 0, 1, -.8), (90, 60, .8, .5, -1), (90, 25, 0, .7, -1), (90, 0, 0, .9, -1), (110, -10, 0, .8, -1),
             (135, 60, .7, .8, -.9), (135, 10, -.1, .3, -1), (180, 80, 0, 1, -.1), (180, 50, 0, .7, -1), (180, 0, 0, 0, -1), (180, -30, 0, 0, -1)]
    HEM = 0.560
    SPAN = (0.090, 0.110, 0.134)  # half width 0.10 and 0.28 m below the top, and at the ends

    def chains(self, P):
        """Seven chains side by side from the nape to the waist."""
        top, c, k = self.head.top, 7, 7
        down = np.linspace(0.175, self.HEM - 0.004, k + 1)
        half = lambda y: np.interp(y, (0.10, 0.28, self.HEM), self.SPAN) * 0.92
        Q = P.reshape(-1, 3)
        y = top - Q[:, 2]
        X = np.empty((c, k + 1, 3))
        for j, h in enumerate(down):
            for i, q in enumerate(np.linspace(-1, 1, c)):
                near = Q[(np.abs(y - h) < 0.012) & (np.abs(Q[:, 0] - q * half(h)) < 0.018)]
                X[i, j] = q * half(h), near[:, 1].mean(), top - h
        X = 0.5 * (X + X[::-1] * (-1, 1, 1))
        return Chains(X, lambda p: (p[:, 0] / half(top - p[:, 2]) + 1) / 2 * (c - 1), lambda p: np.interp(top - p[:, 2], down, np.arange(k + 1), left=-1),
                      (0.030, 0.012, 0.006, 0.003, 0.002, 0.002, 0.002), side=0.6)

    def hem(self, d, layer, rng):
        return self.head.top - self.HEM + rng.normal(0, 0.0025, len(d))

    def fall(self, head, p, v, d, layer, s, past, L):
        az, el = angles(d)
        a = np.abs(az)
        q = np.sign(az) * np.where(a > 100, np.sin(a * np.pi / 180), 0.985 - 0.55 * np.clip(el, 0, 90) / 90 * smooth((100 - a) / 20))
        z = head.top - p[:, 2]
        x = q * np.interp(z, (0.10, 0.28, self.HEM), self.SPAN)
        y = np.interp(z, (0.10, 0.20, 0.30, 0.45), (0.0, 0.056, 0.080, 0.084)) + 0.012 * layer
        left = np.maximum(np.interp(z, (0, 0.24, 0.36, 1), (0.11, 0.06, 0.10, 0.12)), 0.03)
        to = np.stack([(x - p[:, 0]) / left, np.where(p[:, 1] < y, (y - p[:, 1]) / left, -0.05), np.full(len(p), -1.0)], 1)
        to[:, :2] = np.clip(to[:, :2], -1.1, 1.1)
        return unit(to)

    def extra(self, d):
        return 0.007 * smooth((110 - np.abs(angles(d)[0])) / 40)  # hair from the front lies over the hair from the back

    def axis(self, p):
        return np.stack([p[:, 0] * 0.75, np.full(len(p), -0.12), p[:, 2]], 1)

    def layers(self, rng):
        return [self.set(rng, 420, 0.12, 20, (0,), wave=0.6), self.set(rng, 520, 0.42, 18, (0,), wave=0.8), self.set(rng, 640, 0.72, 16, (0,), clumps=(4, 0.12), wave=1.0),
                self.set(rng, 760, 0.97, 14, (0,), clumps=(5, 0.2), wave=1.2, frizz=0.5), self.set(rng, 120, 1.0, 10, (3,), wave=2, frizz=2)]


class PonyTail(Style):
    """W11: everything drawn tight to a tie high on the back of the head; the tail hangs to between the shoulder blades."""
    TIE = (180, 36)
    TIED = True
    TAIL, WIDE = 0.44, 0.052  # length and largest half width, metres
    thick_ = [(0, 90, 8), (0, 45, 8), (0, 32, 5), (45, 60, 8), (45, 30, 6), (90, 60, 8), (90, 20, 6), (90, 2, 4), (70, -5, 3), (135, 50, 9), (135, 10, 7), (135, -30, 5), (180, 65, 10), (180, 36, 12), (180, 5, 9), (180, -45, 5)]
    length_ = [(0, 90, 100), (180, 0, 100)]
    flow_ = [(0, 90, 0, 1, 0), (180, 0, 0, 0, 1)]
    fade = [(0, 40, 7), (50, 24, 7), (62, 10, 6), (72, -10, 6), (100, 5, 5), (180, -40, 7)]
    begin = 0.35
    rise, uneven, stray, points = 0.03, 0.0, 0.03, 16
    over_ = [(0, 90, 900), (180, 0, 900)]
    face_free = 0.8

    def length(self, d):
        a = np.arccos(np.clip(d @ heading(*self.TIE), -1, 1))
        return np.maximum(a * 0.098 - 0.004, 0.012)

    def flow(self, d, side, p):
        return heading(*self.TIE) - d

    def tail(self, rng, count, layer, width, columns, wave, frizz):
        """Strips of the tail around its middle line, which rises from the tie and turns down."""
        h, k = self.head, 26
        t = heading(*self.TIE)
        R, n = h.skull(t[None])
        base, n = h.c + t * R[0], n[0]
        n = unit(n * (0, 1, 1))
        s = np.linspace(0, 1, k)
        go = np.stack([np.zeros(k), n[1] * np.exp(-s * 9), (n[2] + 0.25) * np.exp(-s * 11) - (1 - np.exp(-s * 11))], 1)
        mid = base + 0.004 * n + np.concatenate([np.zeros((1, 3)), np.cumsum(unit(go)[:-1] * self.TAIL / (k - 1), 0)])
        self.mid = mid
        T = unit(np.gradient(mid, axis=0))
        X = np.tile((1.0, 0, 0), (k, 1))
        Y = np.cross(T, X)
        a = rng.uniform(0, 2 * np.pi, count)
        r = np.sqrt(np.clip(layer + rng.uniform(-0.15, 0.1, count), 0.02, 1))
        big = np.interp(s, (0, 0.05, 0.16, 0.38, 0.7, 1), np.array((0.26, 0.27, 0.62, 1, 0.92, 0.45)) * self.WIDE)
        big = np.convolve(np.pad(big, 2, "edge"), (0.1, 0.2, 0.4, 0.2, 0.1), "valid")
        L = rng.uniform(0.86, 1.0, count) * (1 - 0.12 * r)
        P = mid + big[None, :, None] * r[:, None, None] * (np.cos(a)[:, None, None] * X + 0.62 * np.sin(a)[:, None, None] * Y)
        curl = wave * smooth((s - 0.35) / 0.5) * np.sin(2 * np.pi * 1.6 * s + 0.6)
        P = P + curl[None, :, None] * X
        P = resample(P, L[:, None] * np.linspace(0, k - 1, k)[None])
        U = np.broadcast_to(unit(np.cos(a)[:, None, None] * X + np.sin(a)[:, None, None] * Y), P.shape).copy()
        P, _ = clump(P, rng, 5, 0.35, 0.5)
        P = spread(P, U, rng, 0.0016, 1.2, frizz * MM)
        g, away = h.gap(P.reshape(-1, 3))
        P = P + (away * np.maximum(0.004 + 0.006 * np.repeat(r, k) - g, 0)[:, None]).reshape(P.shape)
        return dict(P=P, U=U, width=np.full(count, width * MM), column=rng.choice(columns, count), free=np.ones((count, k)), roots=np.tile(t, (count, 1)), layer=r, tone=rng.uniform(0.72, 1.12, count),
                    taper=(0.45, 0.2, 0.35), tail=True)

    def chains(self, P):
        """One chain along the middle of the tail."""
        mid, k = self.mid, 8
        s = np.linspace(0.03, 0.985, k + 1) * (len(mid) - 1)
        X = resample(mid[None], s[None])
        fine = resample(mid[None], np.linspace(0, len(mid) - 1, 400)[None])[0]
        tree, n = cKDTree(fine), np.interp(np.linspace(0, len(mid) - 1, 400), s, np.arange(k + 1), left=-1)
        return Chains(X, lambda p: np.zeros(len(p)), lambda p: n[tree.query(p)[1]], (0.20, 0.06, 0.02, 0.008, 0.004, 0.003, 0.002, 0.002))

    def solid(self):
        """The elastic around the root of the tail."""
        t = heading(*self.TIE)
        R, n = self.head.skull(t[None])
        n = unit(n[0] * (0, 1, 1))
        c, x = self.head.c + t * R[0] + 0.0125 * n, np.array((1.0, 0, 0))
        y = np.cross(n, x)
        i, j = 40, 12
        a, b = np.meshgrid(np.arange(i) * 2 * np.pi / i, np.arange(j) * 2 * np.pi / j, indexing="ij")
        ring = np.cos(a)[..., None] * x + 0.8 * np.sin(a)[..., None] * y
        N = np.cos(b)[..., None] * unit(ring) + np.sin(b)[..., None] * n
        V = c + 0.0155 * ring + 0.0042 * N * (1, 1, 1)
        k = np.arange(i * j).reshape(i, j)
        q = [k, np.roll(k, -1, 0), np.roll(np.roll(k, -1, 0), -1, 1), np.roll(k, -1, 1)]
        F = np.concatenate([np.stack([q[0], q[1], q[2]], -1).reshape(-1, 3), np.stack([q[0], q[2], q[3]], -1).reshape(-1, 3)])
        V, N = V.reshape(-1, 3), N.reshape(-1, 3)
        g = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        return V, N, F if (g * N[F[:, 0]]).sum() > 0 else F[:, ::-1]

    def layers(self, rng):
        near = lambda d: self.line(d) < 0.030
        tail = [self.tail(rng, 150, 0.25, 17, (0, 1), 0.012, 0), self.tail(rng, 230, 0.8, 15, (0, 1, 1), 0.012, 1.5), self.tail(rng, 210, 1.0, 12, (1, 2), 0.013, 3), self.tail(rng, 40, 1.0, 10, (3,), 0.014, 7)]
        return [self.set(rng, 1100, 0.30, 13, (0,), taper=(0.35, 0.3, 0.7)), self.set(rng, 1000, 0.95, 12, (0,), taper=(0.25, 0.3, 0.6), wave=0.5), self.set(rng, 3000, 0.7, 7, (0, 1), where=near, taper=(0.12, 0.4, 0.6), wave=0.8)] + tail


class Spiky(Style):
    """P8: short rough hair drawn into points that stand off in several directions; sides and nape faded."""
    thick_ = [(0, 90, 25), (0, 60, 26), (0, 40, 22), (0, 25, 15), (0, 5, 11), (45, 55, 24), (45, 30, 16), (45, 5, 9), (90, 65, 23), (90, 40, 18), (90, 22, 11), (90, 8, 5), (90, 0, 4), (68, -5, 4),
              (135, 50, 25), (135, 20, 21), (135, -5, 12), (135, -30, 4), (180, 62, 25), (180, 30, 26), (180, 5, 20), (180, -20, 11), (180, -45, 2)]
    length_ = [(0, 90, 40), (0, 60, 47), (0, 34, 42), (45, 55, 48), (45, 34, 34), (90, 62, 42), (90, 38, 28), (90, 20, 15), (90, 8, 8), (68, 5, 5), (135, 50, 42), (135, 15, 30), (135, -15, 14),
               (180, 60, 44), (180, 25, 38), (180, -5, 26), (180, -28, 11), (180, -45, 3)]
    flow_ = [(0, 90, 0, -1, 0), (0, 60, 0, -1, -.1), (0, 32, 0, -1, -.6), (0, 0, 0, 0, -1), (45, 60, .7, -1, -.1), (45, 34, .5, -.8, -.7), (45, 0, 0, 0, -1), (90, 65, 1, -.4, -.4), (90, 32, .2, .1, -1), (90, 0, 0, .2, -1),
             (135, 60, .7, .5, -.6), (135, 25, .2, .3, -1), (135, -20, 0, .1, -1), (180, 76, 0, 1, .1), (180, 48, 0, .8, -.8), (180, 10, 0, .1, -1), (180, -30, 0, 0, -1)]
    stand_ = [(0, 90, .46), (0, 60, .74), (0, 40, .54), (0, 30, .30), (45, 55, .70), (45, 36, .40), (90, 65, .64), (90, 42, .36), (90, 24, .14), (90, 8, 0), (68, 0, 0), (135, 50, .54), (135, 20, .40), (135, -10, .16), (180, 60, .55), (180, 25, .46), (180, 0, .32), (180, -22, .10), (180, -45, 0)]
    over_ = [(0, 90, 60), (0, 36, 27), (25, 36, 25), (45, 36, 18), (62, 22, 6), (75, 0, 2), (95, 5, 3), (115, -10, 2), (135, -30, 2), (180, -40, 2), (180, 20, 12)]
    fade = [(0, 40, 4), (50, 34, 6), (62, 20, 15), (72, -8, 20), (75, 20, 24), (90, 8, 28), (112, 0, 30), (128, -30, 34), (180, -40, 40), (180, 0, 30)]
    rise, uneven, stray, begin = 0.013, 0.22, 0.25, 0.68
    DEEP, SOFT, CLOSE = 0.8, 1.0, 4.0

    def __init__(self, head):
        super().__init__(head)
        self.stand = Table(self.stand_)  # share of the length that goes away from the head

    def flow(self, d, side, p):
        return self.whorl(d, self.tables["flow"](d), (172, 60), 0.40)

    def layers(self, rng):
        fine = dict(taper=(0.8, 0.2, 0.12), short=5)
        return [self.set(rng, 1700, 0.20, 8, (0, 1), short=4), self.set(rng, 1500, 0.50, 7, (0, 1), wave=1.0, short=5), self.set(rng, 3000, 0.70, 5, (1, 1, 2), wave=0.8, **fine), self.set(rng, 4000, 0.95, 4, (1, 2, 2), wave=0.8, **fine),
                self.set(rng, 420, 1.0, 4, (3,), wave=2, frizz=3)]

    def shape(self, P, U, d, layers, rng):
        """Locks of about seven strips stand away from the head, each in its own direction, and run together into one point."""
        n, k = P.shape[:2]
        if layers.mean() < 0.6:
            return P
        lead = rng.choice(n, n // (16 if self.even else 7), replace=False)
        i = cKDTree(P[lead, 0]).query(P[:, 0])[1]
        s = np.linspace(0, 1, k)[None, :, None]
        reach, loose = (0.011, 0.0) if self.even else (0.007, 0.0012)
        up = np.clip(self.stand(d[lead]) * rng.uniform(0.70, 1.20, len(lead)), 0, 0.97)[:, None]
        along = unit(P[lead, k // 2] - P[lead, 0])
        along = unit(along - (along * U[lead, 0]).sum(1, keepdims=True) * U[lead, 0])
        way = unit(up * U[lead, 0] + np.sqrt(1 - up ** 2) * along + 0.26 * up * rng.normal(0, 1, (len(lead), 3)))
        far = np.linalg.norm(np.diff(P[lead], axis=1), axis=2).sum(1) * rng.uniform(0.60, 1.10, len(lead))
        bend = np.array((0, 0, -1.0)) * 0.10 + 0.25 * along  # the tips tire a little
        goal = P[lead, 0][:, None] + (s * way[:, None] + 0.5 * s ** 2 * bend[:, None]) * far[:, None, None]
        foot = (P[:, 0] - P[lead[i], 0])[:, None]
        near = np.minimum(1, reach / np.maximum(np.linalg.norm(foot, axis=2, keepdims=True), 1e-6))  # no lock gathers from further than 7 mm
        free = goal[i] + foot * (1 - smooth(s) * near) + rng.normal(0, loose, (n, 1, 3)) * s
        much = smooth(self.stand(d) / 0.30)[:, None, None]
        return P + much * (free - P)


class SlickBack(Style):
    """P11: everything combed back; the front stands up off the forehead before it turns, low fade."""
    thick_ = [(0, 90, 27), (0, 62, 31), (0, 44, 31), (0, 33, 24), (45, 58, 27), (45, 40, 22), (60, 24, 13), (90, 65, 24), (90, 40, 17), (90, 18, 12), (90, 3, 6), (72, -5, 4),
              (135, 50, 22), (135, 20, 19), (135, -5, 12), (135, -30, 4), (180, 62, 24), (180, 35, 22), (180, 5, 17), (180, -20, 9), (180, -45, 2)]
    length_ = [(0, 90, 105), (0, 60, 118), (0, 34, 122), (45, 55, 105), (45, 34, 98), (60, 22, 66), (90, 60, 82), (90, 30, 58), (90, 10, 34), (72, -2, 11), (72, -18, 4), (135, 50, 60), (135, 15, 40), (135, -20, 15),
               (180, 60, 60), (180, 25, 44), (180, -5, 27), (180, -28, 12), (180, -45, 3)]
    flow_ = [(0, 32, 0, 1, .9), (0, 60, 0, 1, .3), (0, 90, 0, 1, 0), (45, 50, .05, 1, .15), (45, 32, .05, 1, .35), (60, 20, 0, 1, .05), (72, 2, 0, 1, -.5), (72, -14, 0, .3, -1), (90, 60, 0, 1, -.25), (90, 30, 0, 1, -.35), (90, 8, 0, 1, -.45),
             (135, 60, -.3, 1, -.6), (135, 20, -.3, .5, -1), (135, -15, -.1, .2, -1), (180, 72, 0, 1, -.3), (180, 40, 0, .3, -1), (180, 0, 0, 0, -1), (180, -35, 0, 0, -1)]
    over_ = [(0, 90, 130), (0, 33, 130), (45, 36, 110), (60, 22, 80), (72, 2, 24), (74, -14, 3), (95, 5, 40), (110, -4, 16), (120, -25, 4), (135, -38, 3), (180, -45, 3), (180, 20, 14)]
    fade = [(0, 40, 4), (50, 32, 5), (62, 18, 7), (70, -4, 14), (74, -14, 18), (90, 6, 9), (108, 0, 12), (122, -28, 28), (180, -40, 34), (180, 0, 30)]
    rise, uneven, stray, begin, points = 0.012, 0.12, 0.05, 0.6, 14

    def layers(self, rng):
        return [self.set(rng, 1300, 0.22, 10, (0, 1), short=5), self.set(rng, 1700, 0.58, 9, (0, 1), clumps=(4, 0.25), wave=0.9, short=5),
                self.set(rng, 900, 0.78, 10, (0, 1), short=9), self.set(rng, 1900, 0.95, 8, (0, 1, 1), clumps=(8, 0.5), wave=1.5, turns=0.8, frizz=0.8, short=5), self.set(rng, 200, 1.0, 6, (3,), clumps=(4, 0.3), wave=2, frizz=2)]


class Curtain(Style):
    """P14: parted in the middle, the fringe swings open to both temples; sides reach the ears, nape left a little long."""
    part = True
    PART, PART_END, SKIN = 0.0, -0.075, 0.12
    nape = True
    thick_ = [(0, 90, 19), (0, 62, 19), (0, 44, 20), (0, 30, 18), (22, 48, 30), (22, 28, 31), (45, 55, 30), (45, 28, 31), (45, 5, 23), (60, 12, 21), (60, -10, 14), (90, 62, 24), (90, 35, 19), (90, 15, 17), (90, 0, 9), (72, -12, 7),
              (135, 50, 24), (135, 20, 22), (135, -10, 15), (135, -35, 8), (180, 62, 24), (180, 30, 24), (180, 5, 19), (180, -20, 13), (180, -50, 7)]
    length_ = [(0, 90, 120), (0, 60, 135), (0, 34, 136), (25, 40, 126), (45, 55, 116), (45, 34, 94), (60, 20, 56), (90, 60, 76), (90, 30, 50), (90, 12, 26), (72, 0, 13), (72, -16, 6), (135, 50, 70), (135, 15, 50), (135, -20, 34),
               (180, 60, 70), (180, 25, 56), (180, -5, 45), (180, -28, 36), (180, -50, 26)]
    flow_ = [(0, 90, 1, -.7, 0), (8, 62, 1, -.8, -.1), (8, 36, 1, -.5, -.1), (25, 45, 1, -.35, -.35), (25, 28, 1, -.1, -.75), (45, 45, .8, 0, -.8), (45, 20, .45, .25, -1), (60, 8, .1, .55, -1), (60, -12, 0, .7, -.8), (90, 60, 1, .1, -.7), (90, 25, .1, .35, -1),
             (90, -5, 0, .4, -1), (135, 60, .6, .7, -.8), (135, 10, 0, .2, -1), (180, 80, 0, 1, -.1), (180, 50, 0, .7, -1), (180, 0, 0, 0, -1), (180, -40, 0, 0, -1)]
    over_ = [(0, 90, 150), (0, 34, 88), (25, 34, 90), (45, 32, 78), (58, 18, 44), (72, -6, 9), (76, -18, 4), (84, 5, 11), (97, 6, 12), (110, -4, 10), (122, -30, 16), (135, -42, 25), (180, -48, 30), (180, 20, 60), (90, 40, 40)]
    fade = [(0, 40, 4), (60, 10, 6), (72, -12, 9), (90, 6, 7), (110, 0, 8), (125, -30, 12), (180, -40, 14)]
    rise, uneven, stray, points = 0.008, 0.26, 0.14, 16
    LIFT = 0.35

    def side(self, d):
        return np.where(d[:, 0] > 0, 1.0, -1.0)

    def flow(self, d, side, p):
        flip = np.stack([side, np.ones(len(d)), np.ones(len(d))], 1)
        e = d * flip
        f = self.tables["flow"](unit(np.stack([np.maximum(e[:, 0], 0.02), e[:, 1], e[:, 2]], 1))) * flip
        back = smooth((d[:, 1] + 0.45) / 0.55)[:, None]  # the part ends before the crown
        behind = self.whorl(d, self.tables["flow"](d) * (1 - np.exp(-(d[:, :1] / 0.25) ** 2) * (1, 0, 0)), (176, 62), 0.85, 0.8)
        return unit(f) * (1 - back) + back * unit(behind)

    def keep(self, P):
        """The opening in the middle stays open below the hairline."""
        z = self.head.top - P[:, :, 2]
        shut = (np.abs(P[:, :, 0]) < np.interp(z, (0.062, 0.110), (0.004, 0.046))) & (P[:, :, 1] < -0.10) & (z > 0.062)
        return ~shut.any(1)

    def layers(self, rng):
        return [self.set(rng, 1300, 0.22, 10, (0, 1), short=5), self.set(rng, 1700, 0.58, 9, (0, 1, 2), clumps=(7, 0.55), wave=2.4, short=5),
                self.set(rng, 900, 0.76, 10, (0, 1), short=9), self.set(rng, 2100, 0.94, 7, (1, 2, 2), clumps=(11, 0.70), wave=3.6, turns=0.8, frizz=1.6, short=5, taper=(0.6, 0.3, 0.18)), self.set(rng, 420, 1.0, 5, (3,), clumps=(5, 0.4), wave=4, frizz=5)]

    def shape(self, P, U, d, layers, rng):
        """Bigger bends that whole locks share."""
        n, k = P.shape[:2]
        lead = rng.choice(n, max(n // 24, 1), replace=False)
        i = cKDTree(P[lead, k // 2]).query(P[:, k // 2])[1]
        s = np.linspace(0, 1, k)[None]
        B = unit(np.cross(unit(np.gradient(P, axis=1)), U))
        high = np.minimum(np.linalg.norm(P[:, -1] - P[:, 0], axis=1) / 0.09, 1)[:, None] * layers[:, None]
        a = 2 * np.pi * (rng.uniform(0.7, 1.0, len(lead))[i][:, None] * s + rng.uniform(0, 1, len(lead))[i][:, None])
        return P + (high * 0.0045 * smooth(s / 0.4) * np.sin(a))[..., None] * B + (high * 0.0040 * smooth(s / 0.4) * (rng.uniform(-0.6, 1, len(lead))[i][:, None] + np.cos(a) * 0.5))[..., None] * U


class Wavy(LongStraight):
    """W7: long, straight over the head, loose waves from two fifths of the length down, ends cut round."""
    points = 46
    APART, DEEP = 25, 4.0
    long = 0.90
    clear = 0.008  # less than for the straight hair: more would push it out over the ears
    HEM = 0.545
    SPAN = (0.086, 0.113, 0.148)
    WAVE, FROM, HIGH = 0.115, 0.205, 0.0175  # length of one wave, where it starts below the top, how far it swings to each side, metres

    def hem(self, d, layer, rng):
        a = np.abs(angles(d)[0])
        out = np.where(a > 100, np.sin(a * np.pi / 180), 1)
        return self.head.top - self.HEM + 0.070 * out ** 2.2 + 0.012 * (1 - layer) + rng.normal(0, 0.007, len(d))

    def fall(self, head, p, v, d, layer, s, past, L):
        to = super().fall(head, p, v, d, layer, s, past, L)
        z = head.top - p[:, 2]
        to[:, 0] -= 2.2 * p[:, 0] * smooth((z - 0.40) / 0.10)  # the ends draw together again
        return unit(to)

    def extra(self, d):
        return 0.5 * super().extra(d)

    def half(self, z):
        return np.interp(z, (0.10, 0.28, 0.42, self.HEM), (*self.SPAN, 0.105))

    def shape(self, P, U, d, layers, rng):
        """The hair falls apart into broad locks, the same for all strips of the outer or the inner hair; every lock waves as one."""
        n, k = P.shape[:2]
        inner = layers.mean() < 0.55
        fix = np.random.default_rng(71 if inner else 72)
        m = 11 if inner else 14
        place = np.linspace(-1, 1, m) * 0.93 + fix.uniform(-0.3, 0.3, m) / m
        z = self.head.top - P[:, :, 2]
        q = P[:, :, 0] / self.half(z)
        j = np.argmin(np.abs(np.clip(q[np.arange(n), np.argmin(np.abs(z - 0.36), 1)], -1, 1)[:, None] - place[None]), 1)
        grown = smooth((z - self.FROM) / 0.15)
        to = place[j][:, None] * self.half(z)
        pull = grown * (0.40 + 0.22 * smooth((z - self.HEM + 0.12) / 0.10)) * (0.45 if inner else 1)
        P = P.copy()
        P[:, :, 0] += pull * (to - P[:, :, 0])
        beat = np.cumsum(fix.normal(0.40, 0.32, m))[j][:, None]
        pace = fix.uniform(0.90, 1.12, m)[j][:, None]
        turn = np.where(place > 0, 1.0, -1.0)[j][:, None]
        size = fix.uniform(0.85, 1.25, m)
        if self.even:
            pull, beat, pace, turn, size = 0.4 * pull, 1.1 * place[j][:, None], 1.0, 1.0, np.ones(m)
        a = 2 * np.pi * (z - self.FROM) / self.WAVE * pace + beat + rng.normal(0, 0.10, (n, 1)) * (not self.even)
        high = self.HIGH * size[j][:, None] * grown * (0.6 if inner else 1)
        out = unit(U * (1, 1, 0))
        return P + (high * turn * np.sin(a))[..., None] * np.array((1.0, 0, 0)) + (0.80 * high * (1 + np.cos(a)) * (0.5 + 0.5 * layers[:, None]))[..., None] * out

    def chains(self, P):
        """As for the straight hair; where the round ends leave a corner empty, the nearest hair gives the depth."""
        top, c, k = self.head.top, 7, 7
        down = np.linspace(0.175, self.HEM - 0.010, k + 1)
        half = lambda y: self.half(y) * 0.92
        Q = P.reshape(-1, 3)
        tree = cKDTree(Q[:, [0, 2]])
        X = np.empty((c, k + 1, 3))
        for j, h in enumerate(down):
            x = np.linspace(-1, 1, c) * half(h)
            near = tree.query(np.stack([x, np.full(c, top - h)], 1), k=60)[1]
            X[:, j] = np.stack([x, Q[near, 1].mean(1), np.full(c, top - h)], 1)
        X = 0.5 * (X + X[::-1] * (-1, 1, 1))
        return Chains(X, lambda p: (p[:, 0] / half(top - p[:, 2]) + 1) / 2 * (c - 1), lambda p: np.interp(top - p[:, 2], down, np.arange(k + 1), left=-1),
                      (0.030, 0.012, 0.006, 0.003, 0.002, 0.002, 0.002), side=0.6)

    def layers(self, rng):
        return [self.set(rng, 460, 0.12, 20, (0, 1), wave=0.6, taper=(0.6, 0.3, 0.45)), self.set(rng, 560, 0.42, 17, (0, 1), wave=0.8, taper=(0.6, 0.3, 0.4)), self.set(rng, 620, 0.72, 13, (0, 1), wave=1.0, taper=(0.6, 0.3, 0.35)),
                self.set(rng, 900, 0.97, 11, (0, 1, 1), wave=1.2, frizz=0.6, taper=(0.6, 0.3, 0.25)), self.set(rng, 60, 1.0, 8, (3,), wave=2, frizz=2)]


class TwinTails(PonyTail):
    """W12: parted in the middle down to the nape, tied low behind each ear."""
    part = True
    PART, PART_END = 0.0, 1.0
    TIE = (137, -31)
    OVER_EAR = (97, 17)  # hair from the temple passes above the ear first
    TAIL, WIDE = 0.34, 0.039
    SWELL = ((0, 0.05, 0.18, 0.45, 0.75, 1), (0.26, 0.28, 0.66, 1, 0.92, 0.50))  # share of WIDE along the tail
    DROP = 0.022  # metres in which the tail gives up the direction the tie gives it
    STIFF = (0.16, 0.05, 0.02, 0.008, 0.004, 0.003, 0.003)  # one value per bone
    thick_ = [(0, 90, 8), (0, 45, 7), (0, 32, 5), (45, 60, 8), (45, 30, 6), (90, 60, 9), (90, 20, 9), (90, 2, 6), (70, -5, 3), (135, 50, 9), (135, 10, 11), (137, -31, 11), (180, 65, 8), (180, 36, 8), (180, 5, 7), (180, -45, 4)]
    fade = [(0, 40, 6), (50, 24, 6), (62, 10, 6), (72, -10, 6), (100, 5, 5), (180, -40, 6)]

    def side(self, d):
        return np.where(d[:, 0] > 0, 1.0, -1.0)

    def detour(self, d):
        """1 for hair in front of the ear and low enough to run into it."""
        az, el = angles(d)
        return smooth((100 - np.abs(az)) / 22) * smooth((26 - el) / 16)

    def goals(self, side):
        flip = np.stack([side, np.ones(len(side)), np.ones(len(side))], 1)
        return heading(*self.TIE) * flip, heading(*self.OVER_EAR) * flip

    def length(self, d):
        t, w = self.goals(self.side(d))
        arc = lambda a, b: np.arccos(np.clip((a * b).sum(1), -1, 1))
        far = self.detour(d)
        return np.maximum(((1 - far) * arc(d, t) + far * (arc(d, w) + arc(w, t))) * 0.097 - 0.004, 0.012)

    def flow(self, d, side, p):
        t, w = self.goals(side)
        far = self.detour(d)[:, None]
        return unit(t - d) * (1 - far) + unit(w - d) * far

    def middle(self, side):
        """Middle line of one tail: leaves the tie outwards, then falls, and rests on whatever is below it."""
        h, k = self.head, 30
        t = heading(side * self.TIE[0], self.TIE[1])
        R, n = h.skull(t[None])
        s = np.linspace(0, 1, k)
        big = np.interp(s, self.SWELL[0], np.array(self.SWELL[1]) * self.WIDE)
        big = np.convolve(np.pad(big, 2, "edge"), (0.1, 0.2, 0.4, 0.2, 0.1), "valid")
        p, v = h.c + t * R[0] + 0.006 * n[0], unit(n[0] * (0.6, 1, 0) + (0, 0, -0.55))
        mid, step = [p], self.TAIL / (k - 1)
        for j in range(1, k):
            soft = np.exp(-step / self.DROP)
            v = unit(soft * v + (1 - soft) * np.array((0, 0, -1.0)))
            q = p + v * step
            for _ in range(3):
                g, away = h.gap(q[None])
                slip = unit(np.array((0.30 * away[0, 0], max(away[0, 1], 0) + 0.6, 0.0)))  # it slides behind the shoulder
                q = q + slip * max(0.72 * big[j] + 0.004 - g[0], 0) / max(slip @ away[0], 0.45) * smooth(j / 5)
            v = unit(0.5 * v + 0.5 * unit(q - p))
            p = p + unit(q - p) * step
            mid.append(p)
        mid = np.array(mid)
        for _ in range(4):
            mid[1:-1] = 0.5 * mid[1:-1] + 0.25 * (mid[2:] + mid[:-2])
        return mid, big, t

    def tail(self, rng, count, layer, width, columns, wave, frizz, side):
        h = self.head
        mid, big, t = self.middle(side)
        k = len(mid)
        s = np.linspace(0, 1, k)
        T = unit(np.gradient(mid, axis=0))
        X = unit(np.array((1.0, 0, 0)) - T * T[:, :1])
        Y = np.cross(T, X)
        a = rng.uniform(0, 2 * np.pi, count)
        r = np.sqrt(np.clip(layer + rng.uniform(-0.15, 0.1, count), 0.02, 1))
        P = mid + big[None, :, None] * r[:, None, None] * (np.cos(a)[:, None, None] * X + 0.66 * np.sin(a)[:, None, None] * Y)
        P = P + (side * wave * smooth((s - 0.4) / 0.5) * np.sin(2 * np.pi * 1.1 * s))[None, :, None] * X
        P = resample(P, (rng.uniform(0.86, 1.0, count) * (1 - 0.10 * r))[:, None] * np.linspace(0, k - 1, k)[None])
        U = np.broadcast_to(unit(np.cos(a)[:, None, None] * X + np.sin(a)[:, None, None] * Y), P.shape).copy()
        P, _ = clump(P, rng, 5, 0.30, 0.5)
        P = spread(P, U, rng, 0.0015, 1.2, frizz * MM)
        g, away = h.gap(P.reshape(-1, 3))
        P = P + (away * np.maximum(0.004 + 0.006 * np.repeat(r, k) - g, 0)[:, None]).reshape(P.shape)
        return dict(P=P, U=U, width=np.full(count, width * MM), column=rng.choice(columns, count), free=np.ones((count, k)), roots=np.tile(t, (count, 1)), layer=r, tone=rng.uniform(0.72, 1.12, count),
                    taper=(0.45, 0.2, 0.4), tail=True)

    def chains(self, P):
        """One chain in each tail: number 0 on the body's right, 1 on the left."""
        k, nodes, trees, place = len(self.STIFF), [], [], []
        for side in (-1, 1):
            mid = self.middle(side)[0]
            s = np.linspace(0.04, 0.985, k + 1) * (len(mid) - 1)
            nodes.append(resample(mid[None], s[None])[0])
            fine = np.linspace(0, len(mid) - 1, 400)
            trees.append(cKDTree(resample(mid[None], fine[None])[0]))
            place.append(np.interp(fine, s, np.arange(k + 1), left=-1))
        left = lambda p: p[:, 0] > 0
        down = lambda p: np.where(left(p), place[1][trees[1].query(p)[1]], place[0][trees[0].query(p)[1]])
        return Chains(np.array(nodes), lambda p: left(p).astype(float), down, self.STIFF)

    def solid(self):
        """The two elastics."""
        parts, n = [], 0
        for side in (-1, 1):
            mid = self.middle(side)[0]
            j = max(1, round(0.0117 * (len(mid) - 1) / self.TAIL))  # 12 mm from the scalp
            n_ = unit(mid[2 * j] - mid[0])
            c, x = mid[j], unit(np.cross(n_, (0, 0, 1.0)))
            y = np.cross(n_, x)
            i, j = 40, 12
            a, b = np.meshgrid(np.arange(i) * 2 * np.pi / i, np.arange(j) * 2 * np.pi / j, indexing="ij")
            ring = np.cos(a)[..., None] * x + 0.9 * np.sin(a)[..., None] * y
            N = np.cos(b)[..., None] * unit(ring) + np.sin(b)[..., None] * n_
            V = c + 0.0125 * ring + 0.0040 * N
            q = np.arange(i * j).reshape(i, j)
            q = [q, np.roll(q, -1, 0), np.roll(np.roll(q, -1, 0), -1, 1), np.roll(q, -1, 1)]
            F = np.concatenate([np.stack([q[0], q[1], q[2]], -1).reshape(-1, 3), np.stack([q[0], q[2], q[3]], -1).reshape(-1, 3)])
            V, N = V.reshape(-1, 3), N.reshape(-1, 3)
            g = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
            parts.append((V, N, (F if (g * N[F[:, 0]]).sum() > 0 else F[:, ::-1]) + n))
            n += len(V)
        return tuple(np.concatenate(q) for q in zip(*parts))

    def layers(self, rng):
        near = lambda d: self.line(d) < 0.030
        by = lambda d: np.abs(d[:, 0]) < 0.10  # finer hair along the part
        tails = [q for side in (-1, 1) for q in (self.tail(rng, 100, 0.25, 15, (0, 1), 0.008, 0, side), self.tail(rng, 160, 0.8, 13, (0, 1, 1), 0.008, 1.2, side),
                                                 self.tail(rng, 150, 1.0, 11, (1, 2), 0.009, 2.5, side), self.tail(rng, 26, 1.0, 9, (3,), 0.010, 6, side))]
        return [self.set(rng, 1100, 0.30, 12, (0,), taper=(0.35, 0.3, 0.7)), self.set(rng, 1000, 0.95, 11, (0,), taper=(0.25, 0.3, 0.6), wave=0.5),
                self.set(rng, 3000, 0.7, 7, (0, 1), where=near, taper=(0.12, 0.4, 0.6), wave=0.8), self.set(rng, 2600, 0.6, 6, (0, 1), where=by, taper=(0.15, 0.3, 0.6), wave=0.5)] + tails


class ShortTwinTails(TwinTails):
    """W18: the same parting and ties, the tails cut off just above the shoulders, so that they stand off and spread like brushes."""
    TAIL, WIDE = 0.093, 0.036  # both read off pin 795096509243554716, with the width of the head as the ruler
    SWELL = ((0, 0.16, 0.45, 0.85, 1), (0.26, 0.29, 0.70, 1, 0.97))
    DROP = 0.060
    STIFF = (0.20, 0.12, 0.08)

    def layers(self, rng):
        head = super().layers(rng)[:4]
        tails = [q for side in (-1, 1) for q in (self.tail(rng, 100, 0.25, 13, (0, 1), 0, 0, side), self.tail(rng, 170, 0.8, 11, (0, 1, 1), 0, 1.0, side),
                                                 self.tail(rng, 170, 1.0, 9, (1, 1, 2), 0, 1.8, side), self.tail(rng, 24, 1.0, 7, (3,), 0, 4, side))]
        return head + tails


class WavyShoulder(Bob):
    """W19: loose waves all round the head, the ends just on the shoulders."""
    points = 40
    PART = 0.0
    long = 0.46
    clear = 0.008
    HEM = 0.268  # the skin of the shoulder is 267 to 283 mm below the top of the head there
    HALF = ((0.10, 0.20, 0.24, 0.28), (0.096, 0.117, 0.112, 0.096))  # half width by the height below the top: in the photos the hair is 0.83 to 0.94 as wide as it is long
    MID, BACK, FRONT = -0.035, 0.112, 0.080  # middle of the hanging hair, and how far it reaches back and forward
    WAVE, FROM, HIGH = 0.078, 0.105, 0.0115

    def hem(self, d, layer, rng):
        return self.head.top - np.interp(np.abs(angles(d)[0]), (0, 60, 120, 180), (0.247, 0.247, 0.255, self.HEM)) + 0.014 * (1 - layer) + 0.005 * np.clip(rng.normal(0, 1, len(d)), -1.2, 1.2)

    def axis(self, p):
        return np.stack([np.zeros(len(p)), np.full(len(p), self.MID), p[:, 2]], 1)

    def fall(self, head, p, v, d, layer, s, past, L):
        a = angles(d)[0]
        to = np.interp(np.abs(a), (0, 60, 180), (60, 78, 180)) * np.pi / 180
        z = head.top - p[:, 2]
        size = np.interp(z, *self.HALF) * (0.62 + 0.38 * layer)
        long = np.where(to > np.pi / 2, self.BACK, self.FRONT) / 0.12 * size
        at = np.stack([np.sign(a) * size * np.sin(to), self.MID - long * np.cos(to)], 1)
        begin = smooth((z - 0.06) / 0.07)[:, None]  # beside the forehead it still lies against the head
        return unit(np.concatenate([begin * np.clip((at - p[:, :2]) / 0.055, -0.9, 0.9), np.full((len(p), 1), -1.0)], 1))

    def shape(self, P, U, d, layers, rng):
        """Broad locks as in the long waves, but side by side all the way round."""
        n, k = P.shape[:2]
        inner = layers.mean() < 0.55
        fix = np.random.default_rng(73 if inner else 74)
        m = 13 if inner else 17
        lim = np.radians(142)
        place = np.linspace(-1, 1, m) * lim * 0.95 + fix.uniform(-0.3, 0.3, m) * lim / m
        z = self.head.top - P[:, :, 2]
        r = P[:, :, :2] - (0, self.MID)
        turn, size = np.arctan2(r[..., 0], r[..., 1]), np.linalg.norm(r, axis=-1)  # 0 = back
        j = np.argmin(np.abs(turn[np.arange(n), np.argmin(np.abs(z - 0.20), 1)][:, None] - place[None]), 1)
        grown = smooth((z - self.FROM) / 0.09)
        beat, pace = np.cumsum(fix.normal(0.55, 0.45, m))[j][:, None], fix.uniform(0.88, 1.14, m)[j][:, None]
        tall = fix.uniform(0.8, 1.25, m)
        if self.even:
            beat, pace, tall = 0.55 * place[j][:, None], 1.0, np.ones(m)
        a = 2 * np.pi * (z - self.FROM) / self.WAVE * pace + beat + rng.normal(0, 0.12, (n, 1)) * (not self.even)
        high = self.HIGH * tall[j][:, None] * grown * (0.6 if inner else 1)
        way = 1.0 if self.even else np.where(place > 0, 1.0, -1.0)[j][:, None]
        high = high * (1 - 0.5 * smooth((z - 0.225) / 0.04))  # the ends draw together and rest on the shoulders
        grown = grown * (1 - 0.7 * smooth((np.abs(turn) - 1.9) / 0.4))  # no gap opens next to the face
        turn = turn + (0.4 if self.even else 1) * grown * (0.42 + 0.15 * smooth((z - 0.22) / 0.05)) * (0.45 if inner else 1) * (place[j][:, None] - turn) + way * high * np.sin(a) / np.maximum(size, 0.05)
        size = size + 0.75 * high * (1 + np.cos(a)) * (0.5 + 0.5 * layers[:, None])
        return np.stack([size * np.sin(turn), self.MID + size * np.cos(turn), P[:, :, 2]], -1)

    def chains(self, P):
        """As for the bob, one bone longer."""
        top, z = self.head.top, self.head.top - np.array((0.125, 0.175, 0.225, 0.268))
        turn = lambda p: np.arctan2(p[..., 0], p[..., 1] - self.MID)
        lim, c = np.radians(135), 11
        A = np.linspace(-lim, lim, c)
        Q = P.reshape(-1, 3)
        q = turn(Q)
        X = np.empty((c, 4, 3))
        for i, a in enumerate(A):
            for j, h in enumerate(z):
                near = np.argsort(((q - a) / 0.17) ** 2 + ((Q[:, 2] - h) / 0.012) ** 2)[:80]
                X[i, j] = np.append(Q[near].mean(0)[:2], h)
        X = 0.5 * (X + X[::-1] * (-1, 1, 1))
        return Chains(X, lambda p: (turn(p) + lim) / (2 * lim) * (c - 1), lambda p: np.interp(top - p[:, 2], top - z, np.arange(4), left=-1), (0.10, 0.045, 0.020), side=0.5)

    def layers(self, rng):
        soft = lambda tip: dict(taper=(0.6, 0.3, tip))
        return [self.set(rng, 420, 0.12, 17, (0, 1), wave=0.6, **soft(0.45)), self.set(rng, 560, 0.42, 14, (0, 1), wave=0.8, **soft(0.4)), self.set(rng, 700, 0.72, 11, (1, 1, 2), wave=1.0, **soft(0.3)),
                self.set(rng, 1200, 0.97, 9.5, (0, 1, 1, 2), wave=1.2, frizz=0.6, **soft(0.2)), self.set(rng, 90, 1.0, 7, (3,), wave=2, frizz=2)]


class LongFront(Bob):
    """W20: long and straight; the hair from the sides falls over the front of the shoulders onto the chest, the rest lies on the back, loose locks frame the face."""
    points = 44
    PART = -0.026
    long = 0.80
    clear = 0.007
    SPLIT = 100  # degrees from the face: hair rooted nearer to it falls forward
    HEM, FRAME = 0.470, 0.400  # ends below the top of the head: at the back, and next to the face
    # where the forward hair hangs, by height below the top: (x, y) next to the face and at the outer edge. The skin there was measured on the mannequin.
    DOWN = (0.05, 0.10, 0.16, 0.21, 0.26, 0.31, 0.36, 0.41, 0.48)
    INNER = ((0.060, 0.071, 0.073, 0.066, 0.058, 0.052, 0.048, 0.046, 0.045), (-0.095, -0.090, -0.096, -0.092, -0.088, -0.112, -0.143, -0.164, -0.182))
    OUTER = ((0.080, 0.096, 0.104, 0.108, 0.114, 0.124, 0.130, 0.132, 0.132), (-0.015, 0.006, 0.010, 0.002, -0.036, -0.082, -0.126, -0.150, -0.164))
    EDGE = ((0.14, 0.20, 0.27), (0.024, 0.014, 0.004))  # the hair parts at this y, by height: over the top of the shoulder
    SPAN = (0.088, 0.104, 0.118)  # half width of the hair on the back 0.10 and 0.28 m below the top, and at the ends
    NODES = (0.160, 0.210, 0.260, 0.310, 0.360, 0.410, 0.462)
    FRONT, BACK = 3, 5  # chains on each side of the chest, and on the back
    OUT = 0.012  # how far the loose locks next to the face swing outwards below the jaw
    LOCKS = ((1, 0.057, 0.013, 0.310), (1, 0.061, 0.004, 0.370), (1, 0.062, 0.000, 0.255), (-1, 0.058, 0.005, 0.330), (-1, 0.062, 0.000, 0.275))  # side, distance from the middle at the cheek, how far it reaches inwards there, end below the top
    BEND, WIDE = 0.010, 0.24  # how far the locks bend to each side, and the length of one bend
    RAGGED = 0.016  # how unevenly the ends are cut
    THICK = 0.010  # the simple version: thickness of the hair that hangs free

    def share(self, d):
        """0 next to the face, 1 at the edge towards the back."""
        a = np.abs(angles(d)[0])
        return np.clip((a - 12) / (self.SPLIT - 12), 0, 1)

    def spot(self, z, u):
        """Where the forward hair of the left side hangs at height z."""
        at = lambda t: np.interp(z, self.DOWN, t)
        return np.stack([at(self.INNER[0]) * (1 - u) + at(self.OUTER[0]) * u, at(self.INNER[1]) * (1 - u) + at(self.OUTER[1]) * u], -1)

    def half(self, z):
        return np.interp(z, (0.10, 0.28, self.HEM), self.SPAN)

    def hem(self, d, layer, rng):
        a = np.abs(angles(d)[0])
        cut = np.where(a < self.SPLIT, self.FRAME + (self.HEM - 0.010 - self.FRAME) * self.share(d) ** 0.7, self.HEM - 0.030 * smooth((130 - a) / 30))
        return self.head.top - cut + 0.030 * (1 - layer) + self.RAGGED * np.clip(rng.normal(0, 1, len(d)), -1, 2)

    def keep(self, P):
        z = self.head.top - P[:, :, 2]
        return ~((np.abs(P[:, :, 0]) < 0.046) & (P[:, :, 1] < -0.105) & (z > 0.072) & (z < 0.20)).any(1)

    def axis(self, p):
        z = self.head.top - p[:, 2]
        return np.stack([p[:, 0] * 0.6 * smooth((z - 0.18) / 0.10), np.full(len(p), -0.035), p[:, 2]], 1)

    def fall(self, head, p, v, d, layer, s, past, L):
        az = angles(d)[0]
        z = head.top - p[:, 2]
        side, back = self.side(d), np.where(az > 0, 1.0, -1.0)
        ahead = self.spot(z, self.share(d)) * np.stack([side, np.ones(len(d))], 1) + np.stack([0 * z, -0.012 * layer], 1)
        q = np.sin(np.abs(az) * np.pi / 180) / np.sin(self.SPLIT * np.pi / 180) * back
        behind = np.stack([q * self.half(z), np.interp(z, (0.0, 0.10, 0.20, 0.30, 0.45), (0.0, 0.045, 0.060, 0.082, 0.088)) + 0.014 * layer - 0.036 * np.abs(q) ** 3 * (1 - smooth((z - 0.17) / 0.10))], 1)
        at = np.where((np.abs(az) < self.SPLIT)[:, None], ahead, behind)
        begin = smooth((z - 0.05) / 0.06)[:, None]
        return unit(np.concatenate([begin * np.clip((at - p[:, :2]) / 0.045, -1.0, 1.0), np.full((len(p), 1), -1.0)], 1))

    def shape(self, P, U, d, layers, rng):
        """Broad soft locks: neighbours lie together towards the ends and bend a little as one."""
        if self.even:
            return P
        n, k = P.shape[:2]
        lead = rng.choice(n, max(n // 16, 1), replace=False)
        mid = P[:, int(k * 0.6)]
        i = cKDTree(mid[lead]).query(mid)[1]
        z = self.head.top - P[:, :, 2]
        low = smooth((z - 0.12) / 0.22)
        gather = (P[lead][i] - P) * (1, 1, 0)
        near = np.linalg.norm(gather, axis=2, keepdims=True)
        a = angles(d)[0]
        same = (np.abs(a) < self.SPLIT) == (np.abs(a[lead][i]) < self.SPLIT)  # hair for the chest and hair for the back stay apart
        gather *= np.minimum(1, 0.020 / np.maximum(near, 1e-6)) * (near < 0.06) * same[:, None, None]
        beat, size = rng.uniform(0, 2 * np.pi, len(lead))[i][:, None], rng.uniform(0.3, 1, len(lead))[i][:, None]
        T = unit(np.cross(unit(U * (1, 1, 0)), (0, 0, 1.0)))
        bend = self.BEND * size * low * np.sin(2 * np.pi * z / self.WIDE + beat)
        return P + 0.34 * low[..., None] * gather + bend[..., None] * T

    def lock(self, rng, side, x, reach, end, count, width, columns):
        """One loose lock next to the face: from the part over the corner of the forehead and past the cheekbone, then down in front of the shoulder.
        x: how far from the middle it passes the cheek; reach: how much further inwards it swings at the height of the eyes; end: where it stops, below the top."""
        h, k = self.head, self.points
        el = np.array((62, 52, 42, 32, 20, 6, -10.0))
        share = np.array((0, 0.20, 0.46, 0.72, 0.93, 1, 1))
        lift = np.array((7, 12, 14, 14, 14, 14, 11)) * MM
        at = self.PART + side * 0.004 + share * (side * (x - reach * np.exp(-((el - 6) / 20) ** 2)) - self.PART)
        r = np.full(len(el), 0.11)
        for _ in range(4):
            c = np.cos(el * np.pi / 180)
            u = np.clip(at / (r * c), -0.98, 0.98)
            d = np.stack([c * u, -c * np.sqrt(1 - u * u), np.sin(el * np.pi / 180)], 1)
            r, n = h.skull(d)
        mid = h.c + d * r[:, None] + n * lift[:, None]
        z = np.array((0.150, 0.190, 0.230, 0.270, 0.310, 0.360, 0.410))
        low = np.stack([x + self.OUT * np.array((0, 0.35, 1, 0.9, 0.5, 0.1, 0)), (-0.128, -0.118, -0.110, -0.109, -0.127, -0.159, -0.183)], 1)
        mid = np.concatenate([mid, np.stack([side * low[:, 0], low[:, 1], h.top - z], 1)])
        t = np.append(0, np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1)))
        fine = make_interp_spline(t, mid, 3)(np.linspace(0, t[-1], 400))
        wide = np.concatenate([2 * fine[:1] - fine[80:0:-1], fine, 2 * fine[-1:] - fine[-2:-82:-1]])
        fine[:, :2] = gaussian_filter1d(wide, 26, axis=0)[80:-80, :2]  # hair does not follow the hollow of the temple
        fine = fine[: np.nonzero(h.top - fine[:, 2] < end)[0].max() + 1]
        mid = resample(fine[None], np.linspace(0, len(fine) - 1, k)[None])[0]
        s = np.linspace(0, 1, k)
        T = unit(np.gradient(mid, axis=0))
        O = unit(mid - np.stack([mid[:, 0] * 0.3, np.full(k, -0.03), np.minimum(mid[:, 2], h.top - 0.07)], 1))
        O = unit(O - (O * T).sum(1, keepdims=True) * T)
        B = np.cross(T, O)
        big = np.interp(s, (0, 0.2, 0.5, 0.8, 1), (0.55, 1.0, 0.75, 0.55, 0.25)) * 0.0095
        p, q = rng.uniform(-1, 1, (count, 1)), rng.uniform(-1, 1, (count, 1))
        P = mid[None] + (big * p)[..., None] * B + (0.45 * big * q * np.sqrt(1 - p * p))[..., None] * O
        P = resample(P, rng.uniform(0.80, 1.0, (count, 1)) * np.linspace(0, k - 1, k)[None])
        U = np.broadcast_to(O, P.shape).copy()
        P = spread(P, U, rng, 0.0010, 1.2, 0.0010)
        g, away = h.gap(P.reshape(-1, 3))
        P = P + (away * np.maximum(0.004 - g, 0)[:, None]).reshape(P.shape)
        f = smooth((h.top - P[:, :, 2] - 0.12) / 0.05)
        return dict(P=P, U=U, width=np.full(count, width * MM), column=rng.choice(columns, count), free=f, roots=np.tile(unit(d[1:2]), (count, 1)), layer=np.full(count, 1.0), tone=rng.uniform(0.8, 1.15, count), roll=self.roll, taper=(0.12, 0.2, 0.12))

    def frame(self, rng):
        """The loose locks of both sides; the side with more hair has the one that sweeps furthest over the face."""
        big = -1.0 if self.PART > 0 else 1.0
        return [self.lock(rng, big * m, x, r, e, 70, 4.5, (0, 1, 1, 2)) for m, x, r, e in self.LOCKS]

    def place(self, p):
        """Number of the chain at a point: left chest from the face outwards, the back from left to right, right chest from outside inwards."""
        z = self.head.top - p[:, 2]
        a, b = self.spot(z, np.zeros(len(p))), self.spot(z, np.ones(len(p)))
        q = np.stack([np.abs(p[:, 0]), p[:, 1]], 1)
        u = np.clip(((q - a) * (b - a)).sum(1) / ((b - a) ** 2).sum(1), 0, 1) * (self.FRONT - 1)
        front = np.where(p[:, 0] > 0, u, 2 * self.FRONT + self.BACK - 1 - u)
        back = self.FRONT + (1 - np.clip(p[:, 0] / (0.92 * self.half(z)), -1, 1)) / 2 * (self.BACK - 1)
        return np.where(p[:, 1] < np.interp(z, *self.EDGE), front, back)

    def chains(self, P):
        """Three chains on each side of the chest and five on the back; those of the chest and of the back do not hold on to each other."""
        top, c, f = self.head.top, 2 * self.FRONT + self.BACK, self.FRONT
        Q = P.reshape(-1, 3)
        Q = Q[Q[:, 2] < top - 0.12]
        at, X = self.place(Q), np.empty((c, len(self.NODES), 3))
        for i in range(c):
            for j, h in enumerate(self.NODES):
                near = np.argsort(((at - i) / 0.5) ** 2 + ((top - Q[:, 2] - h) / 0.012) ** 2)[:80]
                X[i, j] = np.append(Q[near].mean(0)[:2], top - h)
        X = 0.5 * (X + X[::-1] * (-1, 1, 1))
        hold = np.full((c - 1, 1), 0.6)
        hold[[f - 1, f + self.BACK - 1]] = 0
        return Chains(X, self.place, lambda p: np.interp(top - p[:, 2], self.NODES, np.arange(len(self.NODES)), left=-1), (0.040, 0.016, 0.008, 0.004, 0.003, 0.002), side=hold)

    def layers(self, rng):
        soft = lambda tip: dict(taper=(0.6, 0.3, tip))
        return [self.set(rng, 460, 0.12, 19, (0, 1), wave=0.6, **soft(0.45)), self.set(rng, 600, 0.42, 16, (0, 1), wave=0.8, **soft(0.4)), self.set(rng, 760, 0.72, 13, (0, 1), wave=1.0, **soft(0.3)),
                self.set(rng, 1200, 0.97, 10, (0, 1, 1, 2), clumps=(5, 0.2), wave=1.2, frizz=0.8, **soft(0.10)), self.set(rng, 110, 1.0, 8, (3,), wave=2, frizz=2)] + self.frame(rng)


class WavyFront(LongFront):
    """W21: the same cut with more volume and soft waves from the jaw down; the ends turn outwards."""
    PART = 0.012
    long = 0.84
    BEND, WIDE, OUT = 0.017, 0.170, 0.020
    LOCKS = ((1, 0.060, 0.008, 0.345), (1, 0.062, 0.001, 0.270), (-1, 0.058, 0.010, 0.315), (-1, 0.062, 0.001, 0.375))
    clear = 0.009
    LIFT = 0.15
    thick_ = [(az, el, 1.25 * h) for az, el, h in Bob.thick_]


class HighBun(PonyTail):
    """W15: drawn up loosely to the back of the crown and wound into a bun."""
    TIE = (180, 66)
    thick_ = [(0, 90, 13), (0, 60, 13), (0, 42, 10), (0, 32, 5), (45, 60, 14), (45, 30, 9), (90, 60, 14), (90, 20, 11), (90, 2, 6), (70, -5, 4), (135, 50, 15), (135, 10, 13), (135, -30, 6), (180, 66, 14), (180, 30, 16), (180, 0, 14), (180, -30, 8), (180, -46, 4)]
    fade = [(0, 40, 7), (50, 24, 7), (62, 10, 6), (72, -10, 6), (100, 5, 5), (180, -40, 7)]
    rise, uneven, stray, points = 0.028, 0.0, 0.05, 18
    FILLING = True
    TURNS, ROPE, PLY = 2.7, 0.0175, 0.105  # times round the tie, half thickness of the twisted tail, metres for one twist

    def ball(self):
        t = heading(*self.TIE)
        R, n = self.head.skull(t[None])
        n = unit(n[0] * (0, 1, 1))
        x = np.array((1.0, 0, 0))
        return self.head.c + t * R[0] + 0.010 * n, n, x, np.cross(n, x)

    def rope(self):
        """The tail, twisted and wound round its own root: middle line, half thickness, tangent, side facing out."""
        c, n, x, y = self.ball()
        a = np.linspace(-0.35, self.TURNS, 260)
        r = np.interp(a, (-0.35, 0, 0.9, 1.5, 2.1, 2.7), (0.012, 0.0265, 0.0285, 0.0235, 0.0150, 0.0040))
        z = np.interp(a, (-0.35, 0, 0.9, 1.5, 2.1, 2.7), (0.000, 0.007, 0.013, 0.033, 0.047, 0.050))
        big = self.ROPE * np.interp(a, (-0.35, 0, 1.0, 2.0, 2.7), (0.7, 1, 1, 0.90, 0.60))
        ease = lambda v: np.convolve(np.pad(v, 12, "edge"), np.hanning(27)[1:-1] / np.hanning(27).sum(), "valid")
        r, z, big = ease(r), ease(z), ease(big)
        r = r + 0.0022 * np.sin(2 * np.pi * a * 1.3 + 0.7)  # nobody winds it perfectly round
        z = z + 0.0030 * np.sin(2 * np.pi * a + 0.4) * smooth((a - 0.2) / 0.5)
        A = 2 * np.pi * a + 0.9
        C = c + (r * np.cos(A))[:, None] * x + (r * np.sin(A))[:, None] * y + z[:, None] * n
        T = unit(np.gradient(C, axis=0))
        O = C - (c + 0.018 * n)
        O = unit(O - (O * T).sum(1, keepdims=True) * T)
        return C, big, T, O

    def bun(self, rng, count, layer, width, columns, frizz):
        C, big, T, O = self.rope()
        B = np.cross(T, O)
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
        k = 16
        L = rng.uniform(0.060, 0.115, count)
        at = rng.uniform(-0.02, run[-1] - 0.02, count)[:, None] + L[:, None] * np.linspace(0, 1, k)[None]
        at = np.clip(at, 0, run[-1])
        t = np.interp(at, run, np.arange(len(run)))
        mid, tan, out, side = (resample(np.broadcast_to(q, (count, *q.shape)), t) for q in (C, T, O, B))
        ply = rng.uniform(0, 2 * np.pi, count)
        bulge = np.abs(np.cos(ply))  # two locks twisted round each other
        a = ply[:, None] + 2 * np.pi * at / self.PLY
        s = np.linspace(0, 1, k)[None]
        size = (0.80 + 0.24 * bulge ** 0.7)[:, None] * (0.86 + 0.14 * layer) - 0.10 * (1 - smooth(np.minimum(s, 1 - s) / 0.25)) + frizz * MM / self.ROPE * s ** 2 * np.abs(rng.normal(0, 1, (count, 1)))
        D = np.cos(a)[..., None] * out + np.sin(a)[..., None] * side
        P = mid + (np.interp(at, run, big) * size)[..., None] * D
        P = spread(P, unit(D), rng, 0.0007, 1.0, 0)
        g, away = self.head.gap(P.reshape(-1, 3))
        P = P + (away * np.maximum(0.005 - g, 0)[:, None]).reshape(P.shape)
        lean = np.sign(np.sin(2 * ply))[:, None, None] * (1 - bulge[:, None, None]) * 0.8
        U = unit(D - lean * (np.cos(a + np.pi / 2)[..., None] * out + np.sin(a + np.pi / 2)[..., None] * side))
        return dict(P=P, U=U, width=np.full(count, width * MM), column=rng.choice(columns, count), free=np.zeros((count, k)), roots=np.tile(heading(*self.TIE), (count, 1)), layer=layer * (0.25 + 0.75 * bulge),
                    tone=rng.uniform(0.72, 1.12, count), taper=(0.25, 0.25, 0.2), roll=0.08, bun=True)

    def solid(self):
        """The dark inside of the twisted tail and of the bun, so that no gap shows through it."""
        C, big, T, O = self.rope()
        C, big, T, O = C[::4], big[::4], T[::4], O[::4]
        B = np.cross(T, O)
        c, n, x, y = self.ball()
        i, j = len(C), 14
        b = np.arange(j) * 2 * np.pi / j
        D = np.cos(b)[None, :, None] * O[:, None] + np.sin(b)[None, :, None] * B[:, None]
        tube = C[:, None] + 0.74 * big[:, None, None] * D
        a, e = np.meshgrid(np.linspace(0.05, np.pi - 0.05, i), b, indexing="ij")
        D2 = np.sin(a)[..., None] * (np.cos(e)[..., None] * x + np.sin(e)[..., None] * y) + np.cos(a)[..., None] * n
        core = c + 0.020 * n + D2 * 0.021
        q = np.arange(i * j).reshape(i, j)
        r = np.roll(q, -1, 1)
        F = np.concatenate([np.stack([q[:-1], q[1:], r[1:]], -1).reshape(-1, 3), np.stack([q[:-1], r[1:], r[:-1]], -1).reshape(-1, 3)])
        V, N, G = [], [], []
        for m, (v, w) in enumerate(((tube, D), (core, D2))):
            v, w = v.reshape(-1, 3), unit(w.reshape(-1, 3))
            g, away = self.head.gap(v)
            v = v + away * np.maximum(0.003 - g, 0)[:, None]
            f = np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]])
            V, N, G = V + [v], N + [w], G + [(F if (f * w[F[:, 0]]).sum() > 0 else F[:, ::-1]) + m * i * j]
        return np.concatenate(V), np.concatenate(N), np.concatenate(G)

    chains = None

    def layers(self, rng):
        near = lambda d: self.line(d) < 0.030
        return [self.set(rng, 1100, 0.30, 13, (0,), taper=(0.35, 0.3, 0.7)), self.set(rng, 1100, 0.95, 11, (0, 1), taper=(0.25, 0.3, 0.6), clumps=(7, 0.35), wave=1.4),
                self.set(rng, 3000, 0.7, 7, (0, 1), where=near, taper=(0.12, 0.4, 0.6), wave=1.0), self.set(rng, 130, 1.0, 7, (3,), wave=3, frizz=3),
                self.bun(rng, 500, 0.5, 9, (0, 1), 0), self.bun(rng, 1500, 1.0, 6, (1, 1, 2), 0.5), self.bun(rng, 130, 1.0, 5, (3,), 6)]


STYLES = {"P3": ("semi_pria", LowTaper), "P7": ("semi_pria", FrenchCrop), "P8": ("semi_pria", Spiky), "P11": ("semi_pria", SlickBack), "P12": ("semi_pria", SidePart), "P14": ("semi_pria", Curtain),
          "W2": ("semi_wanita", Bob), "W6": ("semi_wanita", LongStraight), "W7": ("semi_wanita", Wavy), "W11": ("semi_wanita", PonyTail), "W12": ("semi_wanita", TwinTails), "W15": ("semi_wanita", HighBun),
          "W18": ("semi_wanita", ShortTwinTails), "W19": ("semi_wanita", WavyShoulder), "W20": ("semi_wanita", LongFront), "W21": ("semi_wanita", WavyFront)}
