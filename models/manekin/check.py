"""
Checks every frame of every clip of a mannequin (numpy + scipy; no bpy).

The checks only look at the skinned surface and the joint matrices, so they work the same on the poses while they are
being made and on a finished .glb file (see glb.py), which is read back without any of the code that wrote it.
"""

import numpy as np
from scipy import sparse
from scipy.spatial import ConvexHull, cKDTree

FPS = 30
FINGERS = ("Thumb", "Index", "Middle", "Ring", "Pinky")
OF = {"Arm": "Arm", "ArmSwing": "Arm", "ArmTwist": "Arm", "ArmHalf": "Arm", "ForeArm": "ForeArm", "ForeArmTwist": "ForeArm", "Elbow": "ForeArm", "Hand": "Hand", "Wrist": "Hand",
      "UpLeg": "UpLeg", "UpLegSwing": "UpLeg", "UpLegHalf": "UpLeg", "Leg": "Leg", "Knee": "Leg", "Foot": "Foot", "ToeBase": "Foot"}
# The start of each limb bone is a part of its own ("Arm0"), so that only the flesh right at a joint counts as joined
SPLIT = {"Arm": ("ForeArm", 0.38), "ForeArm": ("Hand", 0.25), "UpLeg": ("Leg", 0.35), "Leg": ("Foot", 0.25)}


def part_name(joint):
    side = "Left" if joint.startswith("Left") else "Right" if joint.startswith("Right") else ""
    bone = joint[len(side):]
    if not side:
        return {"Head": "Head", "Neck": "Neck", "Hips": "Pelvis", "Spine": "Pelvis"}.get(bone, "Chest")
    if bone == "Shoulder":
        return "Chest"
    for f in FINGERS:
        if bone.startswith("Hand" + f):
            return f"{side}{f}{'A' if bone.endswith('1') else 'B'}"
    return side + OF[bone]


def neighbours():
    """Pairs of parts that are joined."""
    pairs = [("Head", "Neck"), ("Neck", "Chest"), ("Chest", "Pelvis"), ("LeftUpLeg0", "RightUpLeg0")]
    for s in ("Left", "Right"):
        chain = ("Chest", s + "Arm0", s + "Arm", s + "ForeArm0", s + "ForeArm", s + "Hand")
        leg = ("Pelvis", s + "UpLeg0", s + "UpLeg", s + "Leg0", s + "Leg", s + "Foot")
        pairs += [*zip(chain, chain[1:]), *zip(leg, leg[1:]), ("Neck", s + "Arm0"), ("Chest", s + "UpLeg0")]
        for i, f in enumerate(FINGERS):
            pairs += [(s + "Hand", f"{s}{f}A"), (f"{s}{f}A", f"{s}{f}B"), (s + "ForeArm", f"{s}{f}A")]
            if i < 4:
                pairs.append((f"{s}{f}A", f"{s}{FINGERS[i + 1]}A"))
    return {frozenset(p) for p in pairs}


def soft(pair):
    """Flesh on both sides of one joint presses together when the joint bends all the way."""
    a, b = (q.replace("Left", "").replace("Right", "").rstrip("0") for q in pair)
    same = pair[0][:4] == pair[1][:4] or "Pelvis" in pair or "Chest" in pair
    return same and {a, b} in ({"Arm", "ForeArm"}, {"UpLeg", "Leg"}, {"UpLeg", "Pelvis"}, {"UpLeg", "Chest"}, {"Chest", "Arm"}) or {a, b} == {"UpLeg"}


class Body:
    """Rest mesh, weights and joints of one mannequin, prepared for the checks."""

    def __init__(self, names, parent, rest, V, F, joints, weights):
        self.names, self.parent, self.rest = list(names), np.asarray(parent), np.asarray(rest, float)
        label = [part_name(n) for n in self.names]
        self.parts = sorted(set(label))
        of = np.array([self.parts.index(q) for q in label])
        share = np.zeros((len(V), len(self.parts)))
        np.add.at(share, (np.arange(len(V))[:, None], of[joints]), weights)
        own = share.argmax(1)
        for side in ("Left", "Right"):
            for bone, (end, part) in SPLIT.items():
                p, q = (self.rest[self.names.index(side + n)] for n in (bone, end))
                t = (np.asarray(V) - p) @ (q - p) / ((q - p) @ (q - p))
                self.parts.append(side + bone + "0")
                own[(own == self.parts.index(side + bone)) & (t < part)] = len(self.parts) - 1
        order = np.argsort(own, kind="stable")  # vertices of one part lie together
        back = np.empty(len(V), int)
        back[order] = np.arange(len(V))
        F = np.asarray(F)
        self.F = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]) if F.shape[1] == 4 else F
        self.F = back[self.F]
        self.V, self.own = np.asarray(V, float)[order], own[order]
        self.start = np.searchsorted(self.own, np.arange(len(self.parts) + 1))
        n = len(V)
        self.W = sparse.csr_matrix((weights[order].ravel(), (np.repeat(np.arange(n), joints.shape[1]), joints[order].ravel())), (n, len(self.names)))
        self.C = sparse.csr_matrix((np.ones(3 * len(self.F)), (self.F.ravel(), np.repeat(np.arange(len(self.F)), 3))), (n, len(self.F)))
        self.N, f, self.volume, _ = self.surface(self.V)
        self.area = 0.5 * np.linalg.norm(f, axis=1)
        e = np.sort(np.concatenate([self.F[:, [0, 1]], self.F[:, [1, 2]], self.F[:, [2, 0]]]), axis=1)
        self.E = np.unique(e, axis=0)
        self.L = np.linalg.norm(self.V[self.E[:, 0]] - self.V[self.E[:, 1]], axis=1)
        near = neighbours()
        k = len(self.parts)
        self.pairs = np.array([(i, j) for i in range(k) for j in range(i + 1, k) if frozenset((self.parts[i], self.parts[j])) not in near])
        self.index = {n: i for i, n in enumerate(self.names)}
        # where a part was cut from its neighbour its surface is open, so nearest points there say nothing about in or out
        mixed = self.own[self.F]
        cut = (mixed != mixed[:, :1]).any(1)
        self.rim = np.zeros(n, bool)
        self.rim[self.F[cut].ravel()] = True
        for _ in range(2):
            self.rim[self.F[self.rim[self.F].any(1)].ravel()] = True

    def slice(self, part):
        i = self.parts.index(part)
        return slice(self.start[i], self.start[i + 1])

    def surface(self, X):
        """Vertex normals, face normals (twice the area long), and the volume and centre of the enclosed space."""
        T = X[self.F]
        a, u, v = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
        f = np.empty_like(a)
        f[:, 0] = u[:, 1] * v[:, 2] - u[:, 2] * v[:, 1]
        f[:, 1] = u[:, 2] * v[:, 0] - u[:, 0] * v[:, 2]
        f[:, 2] = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
        n = self.C @ f
        w = np.einsum("ij,ij->i", a, f) / 6
        volume = w.sum()
        return n / np.maximum(np.sqrt((n * n).sum(1, keepdims=True)), 1e-15), f, volume, (w @ T.sum(1)) / 4 / volume


def matrices(rig, G, P):
    """Joint turns and positions -> skin matrices (frames, joints, 3, 4)."""
    return np.concatenate([G, (P - np.einsum("tjab,jb->tja", G, rig.rest))[..., None]], axis=-1)


def inside(body, X, N, A, B, trees):
    """Deepest vertex of part A inside part B (metres) and where."""
    a, b = X[body.start[A]:body.start[A + 1]], X[body.start[B]:body.start[B + 1]]
    lo, hi = trees["box"][0][B], trees["box"][1][B]
    m = np.nonzero((a[:, 0] > lo[0]) & (a[:, 0] < hi[0]) & (a[:, 1] > lo[1]) & (a[:, 1] < hi[1]) & (a[:, 2] > lo[2]) & (a[:, 2] < hi[2]))[0]
    if not len(m):
        return 0.0, None
    if B not in trees:
        trees[B] = cKDTree(b, balanced_tree=False, compact_nodes=False)
    d, i = trees[B].query(a[m])
    r = a[m] - b[i]
    s = (r * N[body.start[B] + i]).sum(1)
    side = np.sqrt(np.maximum(d * d - s * s, 0))
    bad = (s < 0) & (side < 0.006 - 0.35 * s) & (d < 0.09) & ~body.rim[body.start[B] + i]
    if not bad.any():
        return 0.0, None
    k = np.nonzero(bad)[0][np.argmin(s[bad])]
    return -s[k], a[m[k]]


BENDS = {"siku": ("ForeArm", "Arm"), "lutut": ("Leg", "UpLeg"), "bahu": ("Arm", "Spine2"), "pinggul": ("UpLeg", "Hips"), "pergelangan tangan": ("Hand", "ForeArm"),
         "pergelangan kaki": ("Foot", "Leg"), "kepala": ("Head", "Spine2"), "badan": ("Spine2", "Hips")}


def bends(body, M):
    """Largest turn of each joint against the bone it hangs on, in degrees from the rest pose."""
    out = {}
    for label, (child, base) in BENDS.items():
        for side in ("Left", "Right"):
            c, b = (n if n in body.index else side + n for n in (child, base))
            R = np.einsum("tji,tjk->tik", M[:, body.index[b], :, :3], M[:, body.index[c], :, :3])
            angle = np.degrees(np.arccos(np.clip((np.trace(R, axis1=1, axis2=2) - 1) / 2, -1, 1)))
            out[label] = max(out.get(label, 0), angle.max())
    return out


def in_box(X, lo, hi):
    """Depth of points inside a box (negative = outside, by the largest axis gap)."""
    return np.minimum(X - lo, hi - X).min(1)


def play(body, M, meta, every=1):
    """
    Run the checks over one clip. M: skin matrices of all frames. meta: speed of the floor (m/s) and what the clip handles:
    seat (height, front edge, width, depth), box (per frame centre and size, first and last frame held), ball (per frame centre, radius, last frame held), gone (frames in which the ball is away),
    air (last frame on the floor before a jump, first one after it).
    Returns a dict of measurements.
    """
    n = len(M)
    props = dict(kursi=-1.0, kotak=-1.0, tangan_kotak=[], bola=-1.0, bola_lepas=[], bokong=np.inf)
    hands = [np.arange(body.start[i], body.start[i + 1]) for i, q in enumerate(body.parts) if "Hand" in q or q.lstrip("LeftRigh").rstrip("AB") in FINGERS or any(f in q for f in FINGERS)]
    hand = np.isin(np.arange(len(body.V)), np.concatenate(hands))
    left = np.array([q.startswith("Left") for q in body.parts])[body.own]
    out = dict(frames=n)
    floor = np.array((0, meta.get("speed", 0.0) / FPS, 0))  # the floor of a walk in place moves back under the body
    feet = [np.concatenate([np.arange(body.slice(s + "Foot").start, body.slice(s + "Foot").stop)]) for s in ("Left", "Right")]
    on_leg = np.array(["Foot" in q or "Leg" in q for q in body.parts])[body.own]
    land = 0.0
    hits, low, high, slip = {}, [], [], []
    accel, last, before, first = [], None, None, None
    volume, flipped, stretch, lean, squeeze = [], [], [], [], []
    for t in range(n):
        B = (body.W @ M[t].reshape(len(body.names), 12)).reshape(-1, 3, 4)
        X = np.einsum("nij,nj->ni", B[:, :, :3], body.V) + B[:, :, 3]
        low.append(X[:, 2].min())
        high.append(min(X[f, 2].min() for f in feet))
        N, f, v, centre = body.surface(X)
        volume.append(v / body.volume)
        # faces turned inside out: against the normal that the joints carry along
        carried = np.einsum("nij,nj->ni", B[:, :, :3], body.N)
        flat = np.einsum("ij,ij->i", f, carried[body.F].sum(1)) < 0
        flipped.append(body.area[flat].sum() / body.area.sum())
        q = X[body.E[:, 0]] - X[body.E[:, 1]]
        q = np.sqrt((q * q).sum(1)) / body.L
        stretch.append((q.max(), q.min()))
        if last is not None:
            for foot in feet:
                on = foot[(X[foot, 2] < 0.002) & (last[foot, 2] < 0.002)]
                if len(on) > 5:
                    step = np.linalg.norm((X[on] - last[on] - floor)[:, :2], axis=1)
                    slip.append((np.percentile(step, 80), t))
        if before is not None:
            jerk = np.linalg.norm(X - 2 * last + before, axis=1)
            if "air" in meta and 0 <= t - meta["air"][1] <= 4:  # the hard floor stops the legs after a jump: measured apart
                land = max(land, jerk[on_leg].max())
                jerk = jerk[~on_leg]
            accel.append(jerk.max())
        # balance: the middle of the enclosed volume above the area between the points that touch the floor
        touch = X[X[:, 2] < 0.006][:, :2]
        if len(touch) > 8:
            hull = ConvexHull(touch)
            lean.append((hull.equations[:, :2] @ centre[:2] + hull.equations[:, 2]).max())
        else:
            lean.append(np.nan)
        if t % every == 0:
            lo, hi = np.minimum.reduceat(X, body.start[:-1]), np.maximum.reduceat(X, body.start[:-1])
            I, J = body.pairs.T
            near = ((lo[I] < hi[J]) & (lo[J] < hi[I])).all(1)
            trees = {"box": (lo, hi)}
            for i, j in body.pairs[near]:
                for A, C in ((i, j), (j, i)):
                    d, where = inside(body, X, N, A, C, trees)
                    key = (body.parts[i], body.parts[j])
                    if d > hits.get(key, (0,))[0]:
                        hits[key] = d, t, where
        if "seat" in meta:
            H, front, width, depth = meta["seat"]
            props["kursi"] = max(props["kursi"], in_box(X, np.array((-width / 2, front, -1)), np.array((width / 2, front + depth, H))).max())
            under = (np.abs(X[:, 0]) < width / 2) & (X[:, 1] > front) & (X[:, 1] < front + depth) & (X[:, 2] > 0.6 * H)
            props["bokong"] = min(props["bokong"], X[under, 2].min() - H if under.any() else np.inf)
        if "box" in meta:
            b, (t0, t1) = meta["box"][t], meta["held"]
            e = in_box(X, b[:3] - b[3:] / 2, b[:3] + b[3:] / 2)
            props["kotak"] = max(props["kotak"], e[~hand].max())
            if t0 <= t <= t1:  # each palm against its own side of the box
                near = (np.abs(X[:, 1] - b[1]) < b[4] / 2) & (np.abs(X[:, 2] - b[2]) < b[5] / 2) & hand
                props["tangan_kotak"] += [X[near & left, 0].min() - b[0] - b[3] / 2, b[0] - b[3] / 2 - X[near & ~left, 0].max()]
            else:
                props["kotak"] = max(props["kotak"], e[hand].max())
        if "ball" in meta and not meta["gone"][0] <= t < meta["gone"][1]:
            d = np.linalg.norm(X - meta["ball"][t], axis=1).min() - meta["radius"]
            if t <= meta["free"] or t >= meta["gone"][1]:
                props["bola_lepas"].append(d)
            props["bola"] = max(props["bola"], -d)
        first = X if first is None else first
        before, last = last, X
    accel = np.array(accel)
    out["props"] = {}
    for k, v in props.items():
        if isinstance(v, list):
            if len(v):
                out["props"][k] = (1e3 * np.min(v), 1e3 * np.max(v))
        elif np.isfinite(v) and v != -1.0:
            out["props"][k] = 1e3 * float(v)
    jump = 0.0, 0
    for i in range(3, len(accel) - 3):  # a single frame that sticks out from its neighbours
        around = np.concatenate([accel[i - 3:i - 1], accel[i + 2:i + 4]]).max()
        if accel[i] - 2.5 * around > jump[0]:
            jump = accel[i] - 2.5 * around, i + 1
    stretch = np.array(stretch)
    drift = np.mean([q[0] for q in slip]) if slip else 0
    slip = max(slip) if slip else (0, 0)
    out.update(low=(1e3 * np.min(low), int(np.argmin(low))), feet_up=(1e3 * np.max(high), int(np.argmax(high))), slip=(1e3 * slip[0], slip[1], 1e3 * drift), bends=bends(body, M),
               loop=1e3 * np.linalg.norm(first - last, axis=1).max(), pop=(1e3 * jump[0], jump[1]), land=1e3 * land, volume=(min(volume), max(volume)),
               flipped=(1e2 * max(flipped), int(np.argmax(flipped))), stretch=(stretch[:, 0].max(), int(stretch[:, 0].argmax()), stretch[:, 1].min(), int(stretch[:, 1].argmin())),
               lean=1e3 * np.array(lean), hits={k: (1e3 * v[0], v[1], v[2]) for k, v in hits.items()})
    return out
