"""
Mesh of the simple mannequin: a smooth Dan Cooper-style capsule figurine in one closed all-quad skin (needs scipy; no bpy).

The left half is laid out as rings: 24 around the trunk, 16 around arms and legs, and a 4 x 4 opening where the arm leaves
the trunk. Hands are plain rounded stubs (no fingers or thumb). Rays from the limb axes put the rings on stick_field.
"""

import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve

from bodies import stick_field
from field import unit
from mesh import flat_sole
from quads import FLIP, edges_of, orient, rim, settle, subdivide, symmetrise
from skeleton import FRONT, UP, X, Skeleton, hand_stub, tubes

N = 12  # edges in half a trunk ring
LOWER, HOLE = 16, 4  # trunk rows below the arm opening, and rows (and columns) the opening spans
J0, J1 = 4, 8  # columns of the arm opening
BODY = ("trunk", "neck", "head", "leg")
THETA = np.radians(135 + 22.5 * np.arange(16))  # around the arm: 0 = outer side, 90 = front (thumb side)
PHI = np.radians(135 - 22.5 * np.arange(16))  # around the leg: 0 = outer side, 90 = front
# Rings as shares of upper arm (0-1) and forearm (1-2), and how far each leans towards the armpit
ARM = [(0.14, -0.095), (0.20, -0.075), (0.26, -0.056), (0.32, -0.040), (0.38, -0.024), (0.44, -0.010), (0.50, 0),
       (0.60, 0), (0.70, 0), (0.78, 0), (0.85, 0), (0.90, 0), (0.94, 0), (0.97, 0), (1.00, 0), (1.03, 0), (1.06, 0), (1.10, 0), (1.15, 0),
       (1.22, 0), (1.32, 0), (1.46, 0), (1.62, 0), (1.78, 0), (1.90, 0)]
# Rings as shares of thigh (0-1) and shin (1-2), and how far each still follows the groin line
LEG = [(0.220, 0.72), (0.255, 0.54), (0.295, 0.38), (0.340, 0.24), (0.385, 0.14), (0.430, 0.07), (0.480, 0.02), (0.54, 0), (0.63, 0),
       (0.71, 0), (0.79, 0), (0.85, 0), (0.90, 0), (0.94, 0), (0.97, 0), (1.00, 0), (1.03, 0), (1.06, 0), (1.10, 0), (1.16, 0),
       (1.24, 0), (1.35, 0), (1.47, 0), (1.60, 0), (1.73, 0)]
HAND = (0.08, 0.18, 0.29, 0.41, 0.53, 0.65, 0.76, 0.85, 0.92, 0.965)
BEND = 1.65  # half the length over which elbow and knee bend, in tube radii


def lerp(a, b, t):
    return a + (b - a) * t


def spread(pts, n):
    """n + 1 points at equal arc length along a dense polyline (ends included)."""
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    return np.stack([np.interp(np.linspace(0, s[-1], n + 1), s, pts[:, c]) for c in range(3)], axis=1)


class Half:
    def __init__(self, sk, field):
        self.sk, self.field, self.k = sk, field, sk.dim["height"] / 1.78
        self.v, self.f, self.free, self.part = [], [], [], []  # part: 0 = trunk and head, 1 = arm, 2 = leg
        for self.now, lay in enumerate((self.trunk, self.arm, self.leg)):
            lay()

    def ring(self, pts, free=0.0):
        """free: 0 = stays on its ring, 1 = may slide along the surface to even out the grid."""
        self.v += [np.asarray(p, float) for p in pts]
        self.free += [free] * len(pts)
        self.part += [self.now] * len(pts)
        return list(range(len(self.v) - len(pts), len(self.v)))

    def strip(self, a, b):
        self.f += [(a[i], a[(i + 1) % len(a)], b[(i + 1) % len(a)], b[i]) for i in range(len(a))]

    def cast(self, o, d, groups=None):
        d = np.asarray(d, float)
        d = d / np.linalg.norm(d, axis=1)[:, None]
        o = np.broadcast_to(np.asarray(o, float), d.shape)
        t, hit, start = self.field.raycast(o, d, groups)
        if not hit.all():
            i = np.nonzero(~hit)[0][0]
            raise ValueError(f"{(~hit).sum()} rays missed, first from {o[i].round(3)} towards {d[i].round(2)} (start {start[i]:.4f}, {groups})")
        return o + t[:, None] * d

    def section(self, o, e1, e2, groups):
        """16 points around a cross section, starting at 135 degrees, evenly spaced within each quarter."""
        a = np.linspace(0, 2 * np.pi, 121)
        P = self.cast(o, np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2, groups)
        P[-1] = P[0]
        out = np.concatenate([spread(P[30 * q:30 * q + 31], 4)[:-1] for q in range(4)])
        return np.roll(out, -6, axis=0)

    def cap(self, ring, nx, ny, lift):
        g = -np.ones((nx + 1, ny + 1), int)
        for q, i in zip(rim(nx, ny), ring):
            g[q] = i
        P = lambda x, y: self.v[g[x, y]]
        cells = [(x, y) for x in range(1, nx) for y in range(1, ny)]
        pts = np.array([lerp(P(0, y), P(nx, y), x / nx) + lerp(P(x, 0), P(x, ny), y / ny)
                        - lerp(lerp(P(0, 0), P(nx, 0), x / nx), lerp(P(0, ny), P(nx, ny), x / nx), y / ny) for x, y in cells])
        for q, i in zip(cells, self.ring(lift(pts))):
            g[q] = i
        self.f += [(g[x, y], g[x + 1, y], g[x + 1, y + 1], g[x, y + 1]) for x in range(nx) for y in range(ny)]

    # --- trunk, neck, head -----------------------------------------------------------------------------
    def trunk(self):
        J, k = self.sk.J, self.k
        S = J["shoulder"]
        a, u, v = self.sk.arm_frame @ -UP, self.sk.arm_frame @ X, self.sk.arm_frame @ FRONT
        L = self.sk.dim["upper_arm"]
        s = L * (0.045 - 0.145 * np.cos(THETA))
        aim = a * s[:, None] + (np.cos(THETA)[:, None] * u + np.sin(THETA)[:, None] * v) * 0.064 * k
        o = S - 0.015 * k * a
        self.loop = self.ring(self.cast(o, S + aim - o), 0.6)

        head, R = np.array((0, J["head"][1], self.sk.dim["height"])), 0.5 * (self.sk.dim["height"] - J["chin"][2])
        head = head - R * UP
        floor = self.cast([(0, J["hip"][1], J["hip"][2])], [-UP])[0]
        low, high = floor[2] + 0.015 * k, S[2] - 0.140 * k
        phi = np.linspace(0, np.pi, 129)

        def full(o, zf, side, zb, free):
            """Row from the front centre over the side to the back centre; heights steer the rays."""
            F, B = np.array((0, o[1] - 0.1, zf)), np.array((0, o[1] + 0.1, zb))
            C, cs, sn = 0.5 * (F + B), np.cos(phi)[:, None], np.sin(phi)[:, None]
            T = C + np.where(cs > 0, cs * (F - C), -cs * (B - C)) + sn * (side - C)
            row = spread(self.cast(o, T - o, BODY), N)
            row[[0, -1], 0] = 0
            return self.ring(row, free)

        rows = []
        y = lambda z: np.interp(z, (J["hip"][2], J["spine1"][2], J["spine2"][2]), (J["hip"][1], *(0.5 * (J["neck"][1] + J["spine1"][1]),), J["neck"][1]))
        for t in np.linspace(0, 1, LOWER):
            z, zs = lerp(low, high, t), lerp(J["hip"][2] + 0.005 * k, high + 0.025 * k, t)
            o = np.array((0, y(z), lerp(z, zs, 0.5)))
            rows.append(full(o, z, np.array((0.24 * k, y(z), zs)), z, 1.0 if t < 0.1 or t > 0.85 else 0.3))
        front, back = S[2] + np.array((-0.105, -0.072, -0.040, -0.008, 0.022)) * k, S[2] + np.array((-0.100, -0.066, -0.032, 0.000, 0.030)) * k
        o = np.array((0, J["neck"][1], S[2] - 0.02 * k))
        for r in range(HOLE + 1):
            row = [None] * (N + 1)
            for zc, stop, end, toward in ((front[r], self.loop[(16 - r) % 16], J0, -1), (back[r], self.loop[4 + r], J1, 1)):
                P = self.v[stop]
                t = np.linspace(0, 1, 49)
                az = lerp(0, np.arctan2(P[0], toward * (P[1] - o[1])), t)
                O = np.stack([0 * t, 0 * t + o[1], lerp(zc, P[2], t * t * (3 - 2 * t))], axis=1)
                p = self.cast(O[:-4], np.stack([np.sin(az), toward * np.cos(az), 0 * t], axis=1)[:-4], BODY)
                p = spread(np.concatenate([p, [P]]), 4)
                p[0, 0] = 0
                ids = self.ring(p[:-1], 1.0)
                for i in range(4):
                    row[i if toward < 0 else N - i] = ids[i]
                row[end] = stop
            rows.append(row)
        for i in range(17):  # the arm loop is the edge of the opening
            r, j = ((0, J0 + i) if i <= 4 else (i - 4, J1) if i <= 8 else (4, J1 - (i - 8)) if i <= 12 else (16 - i, J0))
            rows[LOWER + r][j] = self.loop[i % 16]

        # Over the shoulders, up the neck, around the oval head
        neck = J["neck"][1]
        for x, zs, zf, zb in ((0.155, 0.064, 0.038, 0.048), (0.112, 0.070, 0.056, 0.066), (0.072, 0.082, 0.076, 0.084)):
            o = np.array((0, neck, S[2] + (zf - 0.02) * k))
            rows.append(full(o, S[2] + zf * k, np.array((x * k * S[0] / (0.1834 * k), neck, S[2] + zs * k)), S[2] + zb * k, 1.0))
        z0, z1 = S[2] + 0.095 * k, head[2] - 0.93 * R
        for t in (0.15, 0.6, 1.0):
            z = lerp(z0, z1, t)
            rows.append(full(np.array((0, neck, z)), z, np.array((0.1, neck, z)), z, 0.3))
        for e in np.radians((-56, -40, -25, -10, 5, 20, 35, 48)):
            c = head[2] + R * np.sin(e)
            rows.append(full(np.array((0, head[1], c)), c, np.array((0.1, head[1], c)), c, 0.0))
        for r in range(len(rows) - 1):
            for j in range(N):
                if not (LOWER <= r < LOWER + HOLE and J0 <= j < J1):
                    self.f.append((rows[r][j], rows[r][j + 1], rows[r + 1][j + 1], rows[r + 1][j]))
        self.rows = rows
        self.crown(rows[-1], head)

    def crown(self, ring, c):
        """Half of the grid that closes the ball: 3 columns from the centre line, 6 rows from front to back."""
        q = N // 4
        g = -np.ones((q + 1, 2 * q + 1), int)
        for j, i in enumerate(ring):
            g[(j, 0) if j <= q else (q, j - q) if j <= 3 * q else (4 * q - j, 2 * q)] = i
        D = lambda x, y: unit(self.v[g[x, y]] - c)
        arc = lambda a, b, t: unit(np.sin((1 - t) * np.arccos(np.clip(a @ b, -1, 1))) * a + np.sin(t * np.arccos(np.clip(a @ b, -1, 1))) * b)
        for y in range(1, 2 * q):
            t = y / (2 * q)
            m = arc(D(0, 0), UP, 2 * t) if t <= 0.5 else arc(UP, D(0, 2 * q), 2 * t - 1)
            for x in range(q):
                d = arc(m, D(q, y), x / q)
                g[x, y] = self.ring(self.cast(c, [d], BODY) * ((0, 1, 1) if x == 0 else (1, 1, 1)), 1.0)[0]
        self.f += [(g[x, y], g[x + 1, y], g[x + 1, y + 1], g[x, y + 1]) for x in range(q) for y in range(2 * q)]

    # --- arm, hand, thumb ------------------------------------------------------------------------------
    def arm(self):
        sk = self.sk
        S, E, W = (sk.J[q] for q in ("shoulder", "elbow", "wrist"))
        ring = self.loop
        for q, lean in ARM:
            t = (q + lean * np.cos(THETA))[:, None]
            o = np.where(t <= 1, S + (E - S) * t, E + (W - E) * (t - 1))
            m = np.clip((q - 0.90) / 0.20, 0, 1)
            e1, e2 = (unit(lerp(sk.arm_frame @ e, sk.fore_frame @ e, m)) for e in (X, FRONT))
            new = self.ring(self.cast(o, np.cos(THETA)[:, None] * e1 + np.sin(THETA)[:, None] * e2, ("arm", "hand") if q > 0.38 else None),
                            0.5 if q < 0.35 else 0.0)
            self.strip(ring, new)
            ring = new

        a, v, n = sk.hand_axes
        L = hand_stub(sk.gender)
        rows = [ring]
        for s in HAND:
            groups = ("hand", "arm") if s < 0.25 else ("hand",)
            rows.append(self.ring(self.section(W + s * L * a, -n, v, groups)))
        for r in range(len(rows) - 1):
            self.strip(rows[r], rows[r + 1])
        o = W + 0.82 * L * a
        self.cap(rows[-1][-1:] + rows[-1][:-1], 6, 2, lambda p: self.cast(o, p + 0.020 * L * a - o, ("hand",)))

    # --- leg, foot -------------------------------------------------------------------------------------
    def leg(self):
        J, k = self.sk.J, self.k
        H, K, A = J["hip"], J["knee"], J["ankle"]
        top = self.rows[0]
        ys = np.linspace(self.v[top[-1]][1], self.v[top[0]][1], 5)[1:-1]
        under = self.cast(np.stack([0 * ys, ys * 0.8 + 0.2 * H[1], 0 * ys + H[2]], axis=1),
                          np.stack([0 * ys, 0.2 * (ys - H[1]), 0 * ys - (H[2] - self.v[top[0]][2])], axis=1), BODY)
        under[:, 0] = 0
        ring = top + self.ring(under, 0.5)
        z0 = np.array([self.v[i][2] for i in ring])
        axis = lambda z: lerp(H, K, (H[2] - z) / (H[2] - K[2])) if z > K[2] else lerp(K, A, (K[2] - z) / (K[2] - A[2]))
        d = np.cos(PHI)[:, None] * X + np.sin(PHI)[:, None] * FRONT
        for t, follow in LEG:
            z = lerp(H[2], K[2], t) if t <= 1 else lerp(K[2], A[2], t - 1)
            o = np.array([axis(q) for q in z + follow * (z0 - z0.min())])
            p = self.cast(o, d, ("leg", "foot") if follow == 0 else BODY)
            new = self.ring(p, 0.6 if follow else 0.0)
            self.strip(ring, new)
            ring = new
        self.foot(ring)

    def foot(self, ring):
        """Rings that turn from the shin into the foot: down the instep in front, around the heel and along the sole behind."""
        sk, k = self.sk, self.k
        fwd, G = sk.foot_fwd, sk.J["ankle"] * (1, 1, 0)
        side = np.cross(UP, fwd)
        side = side if side @ X > 0 else -side
        C = G + 0.015 * k * fwd + 0.032 * k * UP
        polar = lambda el: self.cast(C, np.cos(el)[:, None] * fwd + np.sin(el)[:, None] * UP, ("leg", "foot"))
        aim = lambda i: np.arctan2((self.v[i] - C) @ UP, (self.v[i] - C) @ fwd)
        el = np.radians(np.linspace(-30, 30, 200))
        toe = el[np.argmax((polar(el) - G) @ fwd)]
        front, back = polar(np.linspace(aim(ring[2]), toe, 400)), polar(np.linspace(aim(ring[10]), toe + 2 * np.pi, 600))
        n = 20
        front, back = spread(front, n), spread(back, n)
        for r in range(1, n):
            T, B = front[r], back[r]
            if r == n - 1:
                T, B = lerp(front[r], front[r + 1], 0.35), lerp(back[r], back[r + 1], 0.35)
            new = self.ring(self.section(0.5 * (T + B), side, unit(T - B), ("leg", "foot"))[-np.arange(16) % 16])
            self.strip(ring, new)
            ring = new
        o = front[-1] - 0.030 * k * fwd
        self.cap(ring[-1:] + ring[:-1], 6, 2, lambda p: self.cast(o, p + 0.006 * k * fwd - o, ("foot",)))


def mirror(half):
    used = np.unique(np.array(half.f))  # the middle of the thumb opening is laid out but never used
    new = -np.ones(len(half.v), int)
    new[used] = np.arange(len(used))
    v, free, part = np.array(half.v)[used], np.array(half.free)[used], np.array(half.part)[used]
    f = [tuple(int(new[i]) for i in q) for q in half.f]
    seam = np.abs(v[:, 0]) < 1e-9
    n = len(v)
    other = np.arange(n)
    other[~seam] = n + np.arange((~seam).sum())
    V = np.concatenate([v, v[~seam] * FLIP])
    F = f + [tuple(int(other[i]) for i in q[::-1]) for q in f]
    part = np.concatenate([part, part[~seam]])
    return V, orient(F, V), np.concatenate([free, free[~seam]]), np.stack([part == 1, part == 2], 1).astype(float), np.concatenate([other, np.nonzero(~seam)[0]])


def fair(V, F, rounds, grow=0.53, shrink=0.50):
    """Rounds off the small creases where two tubes meet without making the figure thinner (Taubin smoothing)."""
    e, _ = edges_of(F)
    deg = np.bincount(e.ravel(), minlength=len(V))[:, None]
    for rate in (shrink, -grow) * rounds:
        avg = np.zeros_like(V)
        np.add.at(avg, e[:, 0], V[e[:, 1]])
        np.add.at(avg, e[:, 1], V[e[:, 0]])
        V = V + rate * (avg / deg - V)
    return V


def ease(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def between(V, F, zero, one):
    """Smooth field over the skin: 0 on one set of vertices, 1 on another, harmonic in between, eased at both ends."""
    e, _ = edges_of(F)
    w = 1 / np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1)
    n = len(V)
    A = coo_matrix((np.r_[w, w], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
    L = diags(np.asarray(A.sum(1)).ravel()) - A
    c = one.astype(float)
    free = ~(zero | one)
    c[free] = spsolve(L[free][:, free].tocsc(), -L[free] @ c)
    return ease(c)


def weights(V, F, part, twin, sk):
    """
    Skin weights laid out for round tubes. Every joint hands over from one bone to the next within about a tube's width;
    where a limb leaves the trunk, and at the ankle, the change-over follows the skin itself.
    """
    J, k = sk.J, sk.dim["height"] / 1.78
    ra, rl = tubes(sk.gender)
    z, left = V[:, 2], V[:, 0] >= 0
    arm, leg = (part[:, 0] > 0.5) & left, (part[:, 1] > 0.5) & left
    trunk = ~(part > 0.5).any(1)

    def past(joint, before, after, half):
        """0 before the joint, 1 after it, seen along the middle direction of the two bones that meet there."""
        t = unit(unit(J[joint] - J[before]) + unit(J[after] - J[joint]))
        return ease(0.5 + (V - J[joint]) @ t / (2 * half))

    S, H = J["shoulder"], J["hip"]
    along = (V - S) @ unit(J["elbow"] - S)
    far = np.linalg.norm(V - S, axis=1)
    c_arm = between(V, F, ~arm & (~trunk | (far > 0.115 * k) | (V[:, 0] < S[0] - 0.055 * k)), arm & (along > 0.075 * k))
    down = (V - H) @ unit(J["knee"] - H)
    full = 0.145 - 0.045 * np.clip(V[:, 0] / H[0], 0, 1)  # the inner thigh starts lower than the outer side
    c_leg = between(V, F, ~leg & (~trunk | (z > H[2] + 0.090 * k) | (V[:, 0] <= 1e-6)), leg & (down > full * k) & (V[:, 0] > 1e-6))
    c_foot = between(V, F, ~leg | (z > J["ankle"][2] + 1.3 * rl), leg & (z < 0.55 * J["ankle"][2]))
    out = {}
    e, w = past("elbow", "shoulder", "wrist", BEND * ra), past("wrist", "elbow", "hand_end", 1.30 * ra)
    L, M = sk.dim["upper_arm"], sk.dim["forearm"]
    turned = ease((along / L - 0.12) / 0.70)  # the arm's twist spreads over the upper arm, the hand's over the forearm
    rolled = ease(((V - J["elbow"]) @ unit(J["wrist"] - J["elbow"]) / M - 0.15) / 0.75)
    out["ArmSwing"], out["Arm"] = c_arm * (1 - e) * (1 - turned), c_arm * (1 - e) * turned
    out["ForeArm"], out["ForeArmTwist"] = c_arm * e * (1 - w) * (1 - rolled), c_arm * e * (1 - w) * rolled
    out["Hand"] = c_arm * e * w
    n = past("knee", "hip", "ankle", BEND * rl)
    T = np.linalg.norm(J["knee"] - H)
    turned = ease((down / T - 0.15) / 0.70)
    toes = ease(0.5 + (V - J["ball"]) @ sk.foot_fwd / (0.050 * k))
    out["UpLegSwing"], out["UpLeg"] = c_leg * (1 - n) * (1 - turned), c_leg * (1 - n) * turned
    out["Leg"] = c_leg * n * (1 - c_foot)
    out["Foot"], out["ToeBase"] = c_leg * n * c_foot * (1 - toes), c_leg * n * c_foot * toes

    # Trunk: one bone after the other up the spine; neck and ball hand over below the ball, so the ball stays round
    ball = J["chin"][2] + 0.010 * k
    steps = [(J[q][2], 0.70 * (J[q][2] - J[p][2])) for p, q in (("hips", "spine"), ("spine", "spine1"), ("spine1", "spine2"))]
    steps += [(J["neck"][2] + 0.004 * k, 0.062 * k), (ball - 0.022 * k, 0.034 * k)]
    share = [ease(0.5 + (z - at) / (2 * half)) for at, half in steps]
    clavicle = ease((V[:, 0] / S[0] - 0.22) / 0.62) * ease((z - S[2] + 0.150 * k) / (0.130 * k)) * (z < J["chin"][2] - 0.02 * k) * left
    chain = np.ones(len(V))
    body = {}
    for name, c in zip(("Hips", "Spine", "Spine1", "Spine2", "Neck"), share):
        body[name] = chain * (1 - c)
        chain = chain * c
    body["Head"] = chain
    names = list(body) + [side + n for side in ("Left", "Right") for n in ("Shoulder", *out)]
    rest = 1 - c_arm - c_leg - (c_arm + c_leg)[twin]
    W = np.zeros((len(V), len(names)))
    lift = clavicle * (1 - c_arm - c_leg)
    for name, w in body.items():
        W[:, names.index(name)] = w * (rest - lift - lift[twin]).clip(0)
    for name, w in (("Shoulder", lift), *out.items()):
        W[:, names.index("Left" + name)] = w
        W[:, names.index("Right" + name)] = w[twin]
    return W / W.sum(1, keepdims=True), names


def build(gender):
    sk = Skeleton(gender, "stick")
    field = stick_field(sk)
    V, F, free, part, twin = mirror(Half(sk, field))
    V = symmetrise(field.project(V, None, 6, 0.01), twin)
    V = settle(V, F, free, twin, field, 40)
    cage = V, F
    V, F, free, part, twin = subdivide(V, F, free, part, twin)
    V = symmetrise(field.project(V, None, 6, 0.01), twin)
    V = settle(V, F, np.full(len(V), 0.3), twin, field, 4)
    V = symmetrise(fair(V, F, 10), twin)
    V[twin == np.arange(len(V)), 0] = 0
    V[:, 2] = flat_sole(V[:, 2] - V[:, 2].min())
    W, names = weights(V, F, part, twin, sk)
    return dict(V=V, F=F, W=W, twin=twin, field=field, bones=names, skeleton=sk, cage=cage)
