"""
Tape measure and callipers for a body mesh (numpy only, no bpy).

Definitions follow the ANSUR II survey, so a model can be compared with real people (measurements.json).
Coordinates: metres, x = the body's left, y = back, z = up; the body faces -Y.
"""

import json
import os

import numpy as np

from field import unit

HERE = os.path.dirname(os.path.abspath(__file__))
REAL = json.load(open(os.path.join(HERE, "measurements.json"), encoding="utf8"))["ukuran"]
X, Y, Z = np.eye(3)


def section(V, T, o, n):
    """Loops where the plane (point o, normal n) cuts the triangles T."""
    n = unit(n)
    d = (V - o) @ n
    d = np.where(np.abs(d) < 1e-9, 1e-9, d)
    s = d[T] > 0
    cut = s.any(1) & ~s.all(1)
    T, s = T[cut], s[cut]
    if not len(T):
        return []
    lone = np.where(s.sum(1) == 1, s.argmax(1), (~s).argmax(1))
    i, m = np.arange(len(T)), len(V)
    a, b, c = T[i, lone], T[i, (lone + 1) % 3], T[i, (lone + 2) % 3]
    key = np.stack([np.minimum(a, b) * m + np.maximum(a, b), np.minimum(a, c) * m + np.maximum(a, c)], 1)
    uniq, inv = np.unique(key, return_inverse=True)
    p, q = uniq // m, uniq % m
    P = V[p] + (V[q] - V[p]) * (d[p] / (d[p] - d[q]))[:, None]
    near = [[] for _ in uniq]
    for u, w in inv.reshape(-1, 2).tolist():
        near[u].append(w)
        near[w].append(u)
    loops, seen = [], [False] * len(uniq)
    for start in range(len(uniq)):
        if seen[start]:
            continue
        loop, cur = [], start
        while cur is not None:
            seen[cur] = True
            loop.append(cur)
            cur = next((k for k in near[cur] if not seen[k]), None)
        loops.append(P[loop])
    return loops


def frame(n):
    n = unit(n)
    e = X if abs(n[0]) < 0.9 else Y
    u = unit(e - n * (e @ n))
    return u, np.cross(n, u)


def around(loops, p, n):
    """The loop that encloses p, otherwise the closest one."""
    u, v = frame(n)
    best, score = None, np.inf
    for L in loops:
        a = np.stack([(L - p) @ u, (L - p) @ v], 1)
        b = np.roll(a, -1, 0)
        turn = np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1)).sum()
        s = np.linalg.norm(a, axis=1).min() + (0 if abs(turn) > 3 else 10)
        if s < score:
            best, score = L, s
    return best


def hull(p):
    """Convex hull of 2D points: a tape does not follow hollows."""
    p = p[np.lexsort((p[:, 1], p[:, 0]))]

    def half(q):
        h = []
        for r in q:
            while len(h) > 1 and ((h[-1][0] - h[-2][0]) * (r[1] - h[-2][1])
                                  - (h[-1][1] - h[-2][1]) * (r[0] - h[-2][0])) <= 0:
                h.pop()
            h.append(r)
        return h[:-1]
    return np.array(half(p) + half(p[::-1]))


def tape(V, T, o, n):
    """Tape length around the limb or trunk that contains o, and the raw loop."""
    o = np.asarray(o, float)
    L = around(section(V, T, o, n), o, n)
    u, v = frame(n)
    h = hull(np.stack([L @ u, L @ v], 1))
    return np.linalg.norm(h - np.roll(h, -1, 0), axis=1).sum(), L


def width(P, d):
    s = np.asarray(P) @ unit(d)
    return s.max() - s.min()


def hollow(profile, z0, z1):
    """Point of a front (y, z) midline curve that lies deepest behind its chord z0..z1."""
    p = profile[np.argsort(profile[:, 1])]
    zs = np.linspace(z0, z1, 400)
    c = np.stack([np.interp(zs, p[:, 1], p[:, 0]), zs], 1)
    d = unit(c[-1] - c[0])
    return c[((c - c[0]) @ np.array((d[1], -d[0]))).argmax()]


class Body:
    """
    Survey readings of one body, in millimetres.

    V, T: surface; J: left-side joints; part: name per vertex; front, back: centre-line vertex indices, crotch to crown.
    P, K: the same body and joints in the survey posture (arms hanging, feet together), used for the trunk and all heights.
    """

    def __init__(self, V, T, J, part, front, back, gender, P=None, K=None):
        self.V, self.T, self.J, self.part, self.gender = V, T, J, part, gender
        self.P, self.K = (V, J) if P is None else (P, K)
        self.front, self.back = self.P[front][:, 1:], self.P[back][:, 1:]
        leg = np.linalg.norm(J["hip"] - J["knee"]) + np.linalg.norm(J["knee"] - J["ankle"])
        self.sole = J["ankle"][2] - V[self.part == "foot"][:, 2].min()
        self.lift = self.sole + leg - self.K["hip"][2]  # height above the floor when the knees are straight
        self.H = self.P[:, 2].max() + self.lift

    def share(self, name):
        return REAL[name][self.gender] / REAL["stature"][self.gender]

    def limb(self, a, b, ts):
        A, B = self.J[a], self.J[b]
        return [tape(self.V, self.T, A + (B - A) * t, B - A)[0] for t in ts]

    def all(self):
        V, T, J, P, K, H, m = self.V, self.T, self.J, self.P, self.K, self.H, {}
        k = H / 1.7755
        only = lambda name, S=V: S[(self.part == name) & (S[:, 0] > -1e-6)] if name in ("foot", "arm") else S[self.part == name]
        lv = lambda f: f * H - self.lift  # floor-based share of stature -> z in the survey posture
        m["stature"] = H

        # Heights
        m["crotchheight"] = min(self.front[:, 1].min(), self.back[:, 1].min()) + self.lift
        m["trochanterionheight"] = K["hip"][2] + self.lift
        m["lateralfemoralepicondyleheight"] = self.sole + np.linalg.norm(J["knee"] - J["ankle"])
        # C7 lies level with the joint between neck and chest; the sternal notch is the hollow of the front midline.
        notch = hollow(self.front, lv(0.77), lv(0.865))
        m["cervicaleheight"], m["suprasternaleheight"] = K["neck"][2] + self.lift, notch[1] + self.lift
        x = 0.5 * self.share("biacromialbreadth") * H
        s = np.concatenate(section(P, T, np.array((x, 0, 0)), X))
        acromion = s[s[:, 2].argmax()]
        m["acromialheight"] = acromion[2] + self.lift
        m["acromionradialelength"] = np.linalg.norm(K["elbow"] - acromion) / 0.957

        # Trunk
        arm = only("arm", P)
        delt = arm[(arm[:, 2] < acromion[2]) & (arm[:, 2] > acromion[2] - 0.16 * k)]
        widest = delt[delt[:, 0].argmax()]
        m["bideltoidbreadth"] = 2 * widest[0]
        h = hull(np.concatenate(section(P, T, widest, Z))[:, :2])
        m["shouldercircumference"] = np.linalg.norm(h - np.roll(h, -1, 0), axis=1).sum()
        for name, height, breadth in (("chest", "chestheight", None), ("waist", "waistheightomphalion", "waistbreadth"),
                                      ("buttock", "buttockheight", "hipbreadth")):
            c, L = tape(P, T, (0, 0, lv(self.share(height))), Z)
            m[name + "circumference"], m[name + "depth"] = c, width(L, Y)
            if breadth:
                m[breadth] = width(L, X)
        axis = J["head"] - J["neck"]
        m["neckcircumference"] = min(tape(V, T, J["neck"] + axis * t, axis)[0] for t in np.linspace(0.30, 0.90, 11))

        # Arm and hand
        m["radialestylionlength"] = np.linalg.norm(J["wrist"] - J["elbow"])
        m["bicepscircumference"] = max(self.limb("shoulder", "elbow", np.linspace(0.45, 0.75, 6)))
        m["forearmcircumference"] = max(self.limb("elbow", "wrist", np.linspace(0.12, 0.40, 7)))
        m["wristcircumference"] = min(self.limb("elbow", "wrist", np.linspace(0.86, 1.02, 7)))
        F = np.array([J["f3%d" % i] for i in (1, 2, 3, 4)])
        m["handlength"] = np.linalg.norm(F[0] - J["wrist"]) + np.linalg.norm(np.diff(F, axis=0), axis=1).sum()
        across = unit(J["f21"] - J["f51"])
        o = 0.5 * (J["f21"] + J["f51"])
        along = unit(np.cross(np.cross(across, o - J["wrist"]), across))
        m["handcircumference"], L = tape(V, T, o - 0.006 * k * along, along)
        m["handbreadth"] = width(L, across)

        # Leg and foot
        thigh = np.linalg.norm(J["hip"] - J["knee"])
        t = (K["hip"][2] + self.lift - m["crotchheight"] + 0.022 * k) / thigh
        m["thighcircumference"] = self.limb("hip", "knee", [t])[0]
        m["lowerthighcircumference"] = self.limb("hip", "knee", [1 - 0.030 * k / thigh])[0]
        m["calfcircumference"] = max(self.limb("knee", "ankle", np.linspace(0.18, 0.45, 9)))
        m["anklecircumference"] = min(self.limb("knee", "ankle", np.linspace(0.72, 0.98, 10)))
        d = unit((J["toe"] - J["ankle"]) * (1, 1, 0))
        m["footlength"], m["footbreadthhorizontal"] = width(only("foot"), d), width(only("foot"), np.cross(Z, d))

        # Head
        skull, top = only("skull"), V[:, 2].max()
        m["headbreadth"], m["headlength"] = width(skull, X), width(skull, Y)
        m["headcircumference"] = max(tape(V, T, (0, J["head"][1], z), Z)[0] for z in np.linspace(top - 0.092 * k, top - 0.065 * k, 5))
        m["headheight"] = top - J["chin"][2]
        m["tragiontopofhead"] = top - J["tragion"][2]
        return {q: 1000 * float(v) for q, v in m.items()}
