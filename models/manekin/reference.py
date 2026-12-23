"""
Reference bodies: an anatomical man and woman whose measurements equal those of real people.

Shape: MakeHuman base mesh, morph targets, joints and skin weights. All CC0, shipped with the MPFB add-on for Blender.
Size:  measurements.json, averages of 327 men and 233 women from the ANSUR II survey.
The morph sliders are solved so that tape-measure readings on the mesh, standing like the people in the survey,
match the averages. The result is then put in the rest pose of the mannequins (arms 41 degrees from the body, elbows
almost straight, palms facing the body, feet slightly apart).

    python reference.py [pria|wanita]      writes reference_<gender>.npz (needs the MPFB add-on)
The .npz files are kept in the repository, so building the mannequins does not need MPFB.
"""

import glob
import gzip
import json
import multiprocessing
import os
import sys

import numpy as np

from field import unit
from measure import REAL, Body

HERE = os.path.dirname(os.path.abspath(__file__))
NBODY = 13380  # the first vertices of the base mesh are the body, the rest are helpers and joint cubes
HEIGHT = {"pria": 1.78, "wanita": 1.66}
MACRO = {"pria": dict(muscle=0.62, weight=0.50, proportions=0.75, height=0.5),
         "wanita": dict(muscle=0.52, weight=0.50, proportions=0.75, height=0.5, cup=0.20, firm=0.60)}
FIXED = {"breast/breast-point-decr|breast/breast-point-incr": -1.0}
SLIDERS = ("neck/measure-neck-circ", "neck/measure-neck-height", "neck/neck-trans-backward|forward",
           "torso/measure-bust-circ", "torso/torso-scale-depth", "torso/torso-scale-horiz", "torso/torso-vshape",
           "torso/measure-shoulder-dist", "torso/measure-waist-circ", "torso/measure-hips-circ", "torso/measure-napetowaist-dist",
           "torso/measure-waisttohip-dist", "torso/torso-scale-vert", "torso/torso-trans-down|up", "hip/hip-scale-depth",
           "hip/hip-scale-horiz", "buttocks/buttocks-volume", "legs/measure-thigh-circ", "legs/measure-knee-circ", "legs/measure-calf-circ",
           "legs/*-upperleg-scale-horiz", "legs/*-upperleg-scale-depth", "hip/hip-waist-down|up",
           "legs/measure-upperleg-height", "legs/measure-lowerleg-height", "feet/measure-ankle-circ", "feet/*-foot-scale",
           "feet/*-foot-scale-horiz", "arms/measure-upperarm-circ", "arms/measure-upperarm-length", "arms/measure-lowerarm-length",
           "arms/*-upperarm-shoulder-muscle", "arms/*-lowerarm-scale-horiz", "arms/*-lowerarm-scale-depth", "hands/measure-wrist-circ",
           "hands/*-hand-scale", "hands/*-hand-fingers-length", "head/head-scale-depth", "head/head-scale-horiz", "head/head-scale-vert")
LIMIT = {"torso/torso-vshape": 0.3, "torso/torso-scale-depth": 0.4, "torso/measure-bust-circ": 0.4, "hip/hip-waist-down|up": 0.3,
         "torso/torso-trans-down|up": 0.4, "torso/measure-napetowaist-dist": 0.5, "torso/measure-waisttohip-dist": 0.5,
         "buttocks/buttocks-volume": 0.5, "torso/measure-hips-circ": 0.7}  # further out these sliders look unnatural
CUBES = {"hip": "upper-leg", "knee": "knee", "ankle": "ankle", "shoulder": "shoulder", "elbow": "elbow", "wrist": "hand",
         "clavicle": "clavicle", "scapula": "scapula", "ball": "foot-1", "toe": "toe-2-3"}
Y = np.array((0, 1.0, 0))
FLIP = np.array((-1.0, 1.0, 1.0))
# Landmark vertices on the base mesh: the same index is the same place on every body
MENTON, NOSE, SELLION, GLABELLA, TRAGION = 732, 5054, 133, 234, 12333
NIPPLE = 1762, 1809
EARS = (5412, 5543), (5566, 5746), (12011, 12142), (12163, 12343)


def mpfb_data():
    base = os.path.join(os.environ.get("APPDATA", ""), "Blender Foundation", "Blender")
    found = sorted(glob.glob(os.path.join(base, "*", "extensions", "*", "mpfb", "data")))
    if not found:
        raise SystemExit("MPFB add-on not found; it is only needed to rebuild the reference bodies")
    return found[-1]


def turn(P, w, o, axis, angle):
    """Bend: every point turns about the line (o, axis) by its own share w of the angle, so limbs keep their thickness."""
    a = np.asarray(w, float) * angle
    k, q = unit(axis), P - o
    c, s = np.cos(a)[:, None], np.sin(a)[:, None]
    return o + q * c + np.cross(k, q) * s + (q @ k)[:, None] * k * (1 - c)


class MakeHuman:
    def __init__(self):
        self.dir = mpfb_data()
        v, faces, group, name = [], [], {}, None
        for line in open(os.path.join(self.dir, "3dobjs", "base.obj"), encoding="utf8"):
            if line.startswith("v "):
                v.append([float(c) for c in line.split()[1:4]])
            elif line.startswith("g "):
                name = line.split()[1]
            elif line.startswith("f "):
                f = [int(c.split("/")[0]) - 1 for c in line.split()[1:]]
                group.setdefault(name, set()).update(f)
                if max(f) < NBODY:
                    faces.append(f)
        self.base, self.F = self.axes(np.array(v)), np.array(faces)
        self.T = np.concatenate([self.F[:, [0, 1, 2]], self.F[:, [0, 2, 3]]])
        self.group = {k: np.array(sorted(s)) for k, s in group.items()}
        self.cache = {}
        rig = os.path.join(self.dir, "rigs", "standard")
        bones = json.load(open(os.path.join(rig, "rig.default.json"), encoding="utf8"))
        self.parent = {k: b["parent"] for k, b in bones.get("bones", bones).items()}
        rows = json.load(open(os.path.join(rig, "weights.default.json"), encoding="utf8"))["weights"]
        self.bone = {k: i for i, k in enumerate(rows)}
        self.W = np.zeros((NBODY, len(rows)))
        for k, r in rows.items():
            for i, w in r:
                if i < NBODY:
                    self.W[i, self.bone[k]] += w
        self.W /= self.W.sum(1)[:, None]
        self.part = self._parts()
        self.twin = self._twin()
        self.front, self.back = self._midline()

    @staticmethod
    def axes(p):  # decimetres, y up -> metres, z up, facing -y
        return np.stack([p[:, 0], -p[:, 2], p[:, 1]], axis=1) * 0.1

    # --- shape --------------------------------------------------------------------------------
    def target(self, name):
        if name not in self.cache:
            d = np.zeros_like(self.base)
            with gzip.open(os.path.join(self.dir, "targets", name + ".target.gz"), "rt", encoding="utf8", errors="replace") as f:
                rows = np.array([[float(c) for c in line.split()] for line in f if line.strip() and not line.startswith("#")])
            if len(rows):
                d[rows[:, 0].astype(int)] = self.axes(rows[:, 1:4])
            self.cache[name] = d
        return self.cache[name]

    def macro(self, gender, o):
        """Same rules as MPFB: every property is a blend of its two neighbouring extremes."""
        g = {"pria": "male", "wanita": "female"}[gender]

        def mix(x, lo, mid, hi):
            return [(mid, 1 - (0.5 - x) * 2), (lo, (0.5 - x) * 2)] if x < 0.5 else [(mid, 1 - (x - 0.5) * 2), (hi, (x - 0.5) * 2)]
        V = self.base.copy()
        for race in ("asian", "caucasian", "african"):
            V += self.target(f"macrodetails/{race}-{g}-young") / 3
        for m, a in mix(o["muscle"], "minmuscle", "averagemuscle", "maxmuscle"):
            for w, b in mix(o["weight"], "minweight", "averageweight", "maxweight"):
                if a * b < 1e-6:
                    continue
                V += a * b * self.target(f"macrodetails/universal-{g}-young-{m}-{w}")
                for kind, x, lo, hi in (("height", o["height"], "minheight", "maxheight"),
                                        ("proportions", o["proportions"], "uncommonproportions", "idealproportions")):
                    if abs(x - 0.5) > 1e-6:
                        V += a * b * abs(x - 0.5) * 2 * self.target(f"macrodetails/{kind}/{g}-young-{m}-{w}-{lo if x < 0.5 else hi}")
                if g == "female":
                    for c, e in mix(o["cup"], "mincup", "averagecup", "maxcup"):
                        for h, f in mix(o["firm"], "minfirmness", "averagefirmness", "maxfirmness"):
                            if e * f > 1e-6 and (c, h) != ("averagecup", "averagefirmness"):
                                V += a * b * e * f * self.target(f"breast/female-young-{m}-{w}-{c}-{h}")
        return V

    def slider(self, name, x):
        """x in -1..1. "a-down|up" names both ends, otherwise they are -decr and -incr; * stands for both body sides."""
        if name.count("/") == 2:
            lo, hi = name.split("|")
        elif "|" in name:
            stem, hi = name.split("|")
            cut = stem.rindex("-") + 1
            lo, hi = stem, stem[:cut] + hi
        else:
            lo, hi = name + "-decr", name + "-incr"
        pick = hi if x > 0 else lo
        return abs(x) * sum(self.target(pick.replace("*", side)) for side in (("l", "r") if "*" in pick else ("",)))

    # --- joints, parts, weights ---------------------------------------------------------------
    def joints(self, V, gender):
        """Left side and centre line. The shoulder centre follows from the survey: the elbow joint lies at 95.7 % and
        the shoulder joint at 10.4 % of the acromion-radiale length (de Leva 1996)."""
        at = lambda cube: V[self.group["joint-" + cube]].mean(0)
        J = {k: at("l-" + c) for k, c in CUBES.items()}
        J.update(neck=at("neck"), head=at("head"), pelvis=at("pelvis"), **{f"spine{i}": at(f"spine-{i}") for i in (1, 2, 3, 4)})
        for i in range(1, 6):
            for k in range(1, 5):
                J[f"f{i}{k}"] = at(f"l-finger-{i}-{k}")
        B = V[:NBODY]
        link = 0.853 * REAL["acromionradialelength"][gender] / REAL["stature"][gender] * np.ptp(B[:, 2])
        J["shoulder"] = J["elbow"] + link * unit(J["shoulder"] - J["elbow"])
        J["chin"], J["tragion"] = V[MENTON].copy(), V[TRAGION].copy()
        return J

    def subtree(self, *roots):
        """Weight of every body vertex on the given bones and everything below them."""
        def under(b):
            while b:
                if b in roots:
                    return True
                b = self.parent.get(b)
            return False
        return self.W[:, [i for b, i in self.bone.items() if under(b)]].sum(1)

    def _twin(self):
        """Index of the mirrored vertex on the other side of the body."""
        q = np.round(self.base[:NBODY] * 1e5).astype(np.int64)
        q[np.abs(q[:, 0]) < 3, 0] = 0
        a = np.lexsort((q[:, 0], q[:, 1], q[:, 2]))
        m = q * (-1, 1, 1)
        b = np.lexsort((m[:, 0], m[:, 1], m[:, 2]))
        twin = np.empty(NBODY, int)
        twin[b] = a
        if np.abs(self.base[twin] * FLIP - self.base[:NBODY]).max() > 1e-4 or (twin[twin] != np.arange(NBODY)).any():
            twin = self._twin_slow()
        return twin

    def _twin_slow(self):
        from scipy.spatial import cKDTree
        d, twin = cKDTree(self.base[:NBODY]).query(self.base[:NBODY] * FLIP)
        if d.max() > 1e-3 or (twin[twin] != np.arange(NBODY)).any():
            raise ValueError(f"base mesh is not symmetric: {d.max():.5f} m")
        return twin

    def _parts(self):
        def part(b):
            s = b.split(".")[0]
            for p, keys in (("neck", ("neck",)), ("arm", ("upperarm", "lowerarm")), ("hand", ("wrist", "finger", "metacarpal")),
                            ("leg", ("upperleg", "lowerleg")), ("foot", ("foot", "toe")),
                            ("trunk", ("spine", "pelvis", "root", "breast", "clavicle", "shoulder"))):
                if s.startswith(keys):
                    return p
            return "head"
        names = np.array([part(b) for b in self.bone])
        name = names[self.W.argmax(1)].astype(object)
        for a, b in EARS:
            name[a:b + 1] = "ear"
        name[(name == "head") & (self.base[:NBODY, 2] > self.base[GLABELLA, 2] - 1e-4)] = "skull"
        return name.astype(str)

    def _midline(self):
        """Centre-line vertices of the front and the back, from the crotch to the crown."""
        V = self.base[:NBODY]
        mid = np.nonzero(np.abs(V[:, 0]) < 1e-5)[0]
        e = np.unique(np.sort(np.concatenate([self.F[:, [k, (k + 1) % 4]] for k in range(4)]), 1), axis=0)
        on = np.zeros(NBODY, bool)
        on[mid] = True
        near = {int(i): [] for i in mid}
        for a, b in e[on[e].all(1)].tolist():
            near[a].append(b)
            near[b].append(a)
        top, cur = int(mid[V[mid, 2].argmax()]), int(mid[V[mid, 2].argmin()])
        path, seen = [cur], {cur}
        while True:
            nxt = [i for i in near[cur] if i not in seen]
            if not nxt:
                break
            cur = nxt[0]
            seen.add(cur)
            path.append(cur)
        path = np.array(path)
        i = int(np.nonzero(path == top)[0][0])
        a, b = path[:i + 1], np.concatenate([path[:1], path[i:][::-1]])
        return (a, b) if V[a, 1].mean() < V[b, 1].mean() else (b, a)

    # --- pose ---------------------------------------------------------------------------------
    def bend(self, P, J, joint, roots, axis, angle, moved):
        """Turn a limb on both sides of the body; J holds the left joints, `moved` lists those that follow."""
        o = J[joint].copy()
        P = turn(P, self.subtree(*(r + ".L" for r in roots)), o, axis, angle)
        P = turn(P, self.subtree(*(r + ".R" for r in roots)), o * FLIP, np.asarray(axis) * FLIP, -angle)
        for k in moved:
            J[k] = turn(J[k][None], np.ones(1), o, axis, angle)[0]
        return P

    def stand(self, V, J):
        """Survey posture: arms hanging, feet together."""
        P, J = V[:NBODY], dict(J)
        d = J["elbow"] - J["shoulder"]
        P = self.bend(P, J, "shoulder", ("upperarm01",), Y, np.arctan2(d[0], -d[2]) - np.radians(11), ARM_J)
        P = self.bend(P, J, "clavicle", ("clavicle",), Y, np.radians(4), ("shoulder", "scapula") + ARM_J)
        d = J["ankle"] - J["hip"]
        P = self.bend(P, J, "hip", ("upperleg01",), Y, np.arctan2(d[0], -d[2]) - np.arctan2(0.055 - J["hip"][0], -d[2]), LEG_J)
        return P, J


    def rest(self, V, gender):
        """Rest pose of the mannequins, scaled to height with the soles on z = 0. Returns vertices and joints."""
        V = V + sum(self.target(f"expression/units/{r}/eye-{s}-closure") for r in ("asian", "caucasian", "african") for s in ("left", "right")) / 3
        J = self.joints(V, gender)
        J["mtp"] = np.mean([V[self.group[f"joint-l-toe-{i}-1"]].mean(0) for i in (1, 2, 3)], axis=0)
        J["toe_tip"] = V[self.group["joint-l-toe-2-4"]].mean(0)
        P = V[:NBODY]
        a, b = unit(J["elbow"] - J["shoulder"]), unit(J["wrist"] - J["elbow"])
        hinge = unit(np.cross(a, b))
        P = self.bend(P, J, "elbow", ("lowerarm01",), hinge, ELBOW_REST - np.arccos(a @ b), ARM_J[1:])
        d = J["ankle"] - J["hip"]
        t = np.arctan2(d[0], -d[2]) - LEG_REST
        feet = LEG_J[2:] + ("mtp", "toe_tip")
        P = self.bend(P, J, "hip", ("upperleg01",), Y, t, LEG_J + feet[2:])
        P = self.bend(P, J, "ankle", ("foot",), Y, -t, feet)
        P = self.bend(P, J, "hip", ("upperleg01",), (0, 0, 1.0), TOE_OUT, LEG_J + feet[2:])
        J["hinge"] = J["elbow"] + hinge
        P = self.modest(0.5 * (P + P[self.twin] * FLIP), J, gender)
        k, z = HEIGHT[gender] / np.ptp(P[:, 2]), P[:, 2].min()
        place = lambda q: (q - (0, 0, z)) * k
        return place(P), {n: place(q) for n, q in J.items()}

    def modest(self, P, J, gender):
        """Shop-window mannequin torso: nipples, navel, cleft and pubic detail give way to one smooth surface."""
        k = np.ptp(P[:, 2]) / 1.7755
        r = np.hypot
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        trunk = np.isin(self.part, ("trunk", "leg"))
        nipple = P[NIPPLE[0]:NIPPLE[1] + 1].mean(0)
        navel = P[:, 2].min() + REAL["waistheightomphalion"][gender] / REAL["stature"][gender] * np.ptp(P[:, 2])
        crotch = P[self.front[0], 2]
        wide = 0.030 if gender == "pria" else 0.046
        chest = np.sqrt((x - abs(nipple[0])) ** 2 + (y - nipple[1]) ** 2 + (z - nipple[2]) ** 2) < wide * k
        belly = (y < 0) & (r(x / 0.030, (z - navel) / 0.040) < k)
        seat = (y > 0.012 * k) & (x < 0.036 * k) & (z > crotch) & (z < crotch + 0.20 * k)
        pubis = (y < 0.012 * k) & (x < 0.036 * k) & (z < crotch + 0.085 * k)
        for region in (chest, belly, seat | pubis):
            P = self.fair(P, region & trunk)
        return 0.5 * (P + P[self.twin] * FLIP)

    def fair(self, P, region, rounds=3):
        """Replace a region by the smoothest surface that leaves its border without a kink (thin plate, cotangent weights)."""
        from scipy.sparse import coo_matrix, diags
        from scipy.sparse.linalg import spsolve
        near = region[self.F].any(1)
        ring = np.isin(np.arange(NBODY), self.F[near])
        F = self.F[ring[self.F].any(1)]
        T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]], F[:, [0, 1, 3]], F[:, [1, 2, 3]]])
        i, o = np.nonzero(region)[0], np.nonzero(~region)[0]
        P = P.copy()
        for _ in range(rounds):  # the weights follow the surface as it settles
            rows, cols, vals, mass = [], [], [], np.full(NBODY, 1e-12)
            for k in range(3):
                a, b, c = T[:, k], T[:, (k + 1) % 3], T[:, (k + 2) % 3]
                u, v = P[a] - P[c], P[b] - P[c]
                n = np.linalg.norm(np.cross(u, v), axis=1) + 1e-12
                w = 0.25 * np.maximum((u * v).sum(1) / n, 0.02)
                rows += [a, b]
                cols += [b, a]
                vals += [w, w]
                np.add.at(mass, c, n / 12)
            A = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(NBODY, NBODY)).tocsr()
            L = A - diags(np.asarray(A.sum(1)).ravel())
            B = (L.T @ diags(1 / mass) @ L).tocsr()
            P[i] = spsolve(B[i][:, i].tocsc(), -(B[i][:, o] @ P[o]))
        return P

    def merged(self):
        """Weights on the mannequin bones: (vertices, bones) and the bone names."""
        names, cols = [], []
        for name, sources in MERGE.items():
            for side, tag in (("Left", ".L"), ("Right", ".R")) if name.startswith("*") else (("", ""),):
                src = [self.bone[b + tag] if name.startswith("*") else self.bone[b] for b in sources if (b + tag if name.startswith("*") else b) in self.bone]
                names.append(name.replace("*", side))
                cols.append(self.W[:, src].sum(1))
        rest = 1 - np.sum(cols, axis=0)  # everything that is left belongs to the face
        cols[names.index("Head")] = cols[names.index("Head")] + rest
        return np.stack(cols, axis=1), names


ELBOW_REST, LEG_REST, TOE_OUT = np.radians((8.0, 3.0, 5.0))
MERGE = {
    "Hips": ("root", "pelvis.L", "pelvis.R", "spine05"), "Spine": ("spine04", "spine03"), "Spine1": ("spine02",),
    "Spine2": ("spine01", "breast.L", "breast.R"), "Neck": ("neck01", "neck02", "neck03"), "Head": ("head",),
    "*Shoulder": ("clavicle", "shoulder01"), "*ArmSwing": ("upperarm01",), "*Arm": ("upperarm02",),
    "*ForeArm": ("lowerarm01",), "*ForeArmTwist": ("lowerarm02",),
    "*Hand": ("wrist", "metacarpal1", "metacarpal2", "metacarpal3", "metacarpal4"),
    **{f"*Hand{f}{k}": (f"finger{i}-{k}",) for i, f in enumerate(("Thumb", "Index", "Middle", "Ring", "Pinky"), 1) for k in (1, 2, 3)},
    "*UpLegSwing": ("upperleg01",), "*UpLeg": ("upperleg02",), "*Leg": ("lowerleg01", "lowerleg02"), "*Foot": ("foot",),
    "*ToeBase": tuple(f"toe{i}-{k}" for i in range(1, 6) for k in (1, 2, 3)),
}
ARM_J = ("elbow", "wrist") + tuple(f"f{i}{k}" for i in range(1, 6) for k in range(1, 5))
LEG_J = ("knee", "ankle", "ball", "toe")
WEIGHT = {"neckcircumference": 3, "cervicaleheight": 2, "suprasternaleheight": 2, "acromialheight": 2, "bideltoidbreadth": 2,
          "chestcircumference": 2, "waistcircumference": 2, "buttockcircumference": 2, "hipbreadth": 2, "headbreadth": 2,
          "headlength": 2, "bicepscircumference": 0.7, "forearmcircumference": 0.7}


def goals(gender):
    """Survey averages as shares of stature."""
    r = {k: v[gender] for k, v in REAL.items()}
    # The survey flexes the arm; a hanging arm is slimmer. ANSUR I medians: relaxed near the armpit / flexed biceps are
    # 335/335 mm for men and 290/280 mm for women, and the muscle belly further down is about 8 percent slimmer than flexed.
    r["bicepscircumference"] = r["bicepscircumferenceflexed"] * 0.92
    r["forearmcircumference"] = r["forearmcircumferenceflexed"] * 0.96
    r["headheight"] = {"pria": 231.0, "wanita": 217.0}[gender]
    return {k: v / r["stature"] for k, v in r.items()}


class Fit:
    """Shape as a function of the slider values, and its survey readings."""

    def __init__(self, gender):
        self.mh, self.gender = MakeHuman(), gender
        self.M = self.mh.macro(gender, MACRO[gender])
        if gender == "wanita":
            for n, q in FIXED.items():
                self.M += self.mh.slider(n, q)

    def shape(self, x):
        V = self.M.copy()
        for n, q in zip(SLIDERS, x):
            if abs(q) > 1e-9:
                V += self.mh.slider(n, q)
        return V

    def read(self, x):
        V, mh = self.shape(x), self.mh
        J = mh.joints(V, self.gender)
        return Body(V[:NBODY], mh.T, J, mh.part, mh.front, mh.back, self.gender, *mh.stand(V, J)).all()


def _start(gender):
    global FIT
    FIT = Fit(gender)


def _read(x):
    return FIT.read(x)


def solve(gender, rounds=10, workers=5):
    """Regularised least squares on the relative errors of all readings."""
    goal, x = goals(gender), np.zeros(len(SLIDERS))
    with multiprocessing.Pool(workers, _start, (gender,)) as pool:
        first = m = pool.apply(_read, (x,))
        names = [n for n in first if n in goal and n != "stature"]
        w = np.array([WEIGHT.get(n, 1.0) for n in names])
        res = lambda m: w * np.array([(m[n] / m["stature"]) / goal[n] - 1 for n in names])
        lam = 0.035  # prefer small slider moves
        lim = np.array([LIMIT.get(n, 1.0) for n in SLIDERS])
        cost = lambda m, x: (res(m) ** 2).sum() + lam ** 2 * (x ** 2).sum()
        for it in range(rounds):
            r0 = res(m)
            # Stay on one side of zero: the sliders bend there.
            h = np.where((x > 0) | ((x == 0) & (it % 2 == 1)), -0.1, 0.1)
            A = np.stack([(res(q) - r0) / d for q, d in zip(pool.map(_read, x + np.diag(h)), h)], axis=1)
            step = np.linalg.solve(A.T @ A + lam ** 2 * np.eye(len(x)), -A.T @ r0 - lam ** 2 * x)
            tries = [np.clip(x + t * step, -lim, lim) for t in (1.0, 0.7, 0.45, 0.25, 0.1)]
            read = pool.map(_read, tries)
            c = [cost(q, y) for q, y in zip(read, tries)]
            i = int(np.argmin(c))
            if c[i] < cost(m, x):
                x, m = tries[i], read[i]
            print(gender, "round", it, "rms error %.2f%%" % (100 * np.sqrt(np.mean((res(m) / w) ** 2))), flush=True)
    return x, first, m, goal


if __name__ == "__main__":
    for gender in [a for a in sys.argv[1:] if a in HEIGHT] or HEIGHT:
        out = os.path.join(HERE, f"reference_{gender}.npz")
        if "--keep" in sys.argv:  # keep the solved sliders, only redo the pose
            old = np.load(out)
            x, before, after = old["sliders"], json.loads(str(old["before"])), json.loads(str(old["after"]))
            old.close()
        else:
            x, before, after, goal = solve(gender)
            for n in after:
                g = goal.get(n)
                if g:
                    a, b = before[n] / before["stature"], after[n] / after["stature"]
                    print(f"  {n:32s} real {g * 1000 * HEIGHT[gender]:7.1f}   before {100 * (a / g - 1):+6.1f}%   after {100 * (b / g - 1):+6.1f}%")
            print("  sliders", {k: round(float(v), 3) for k, v in zip(SLIDERS, x) if abs(v) > 0.02})
        fit = Fit(gender)
        V, J = fit.mh.rest(fit.shape(x), gender)
        W, bones = fit.mh.merged()
        np.savez_compressed(out, V=V, F=fit.mh.F, W=W.astype(np.float32), bones=bones,
                            twin=fit.mh.twin, part=fit.mh.part, joints=list(J), J=np.array(list(J.values())), sliders=x,
                            before=json.dumps(before), after=json.dumps(after))
