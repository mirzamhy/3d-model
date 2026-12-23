"""
Joints and skin weights of the mannequins (numpy + scipy; no bpy).

Main joints use Mixamo names. Helper joints keep the skin full where plain blending would pinch it:
  *Half, *Elbow, *Wrist, *Knee   take half the bend of shoulder, elbow, wrist, hip and knee
  *Swing                         follows the limb but little of its twist, so chest and hip do not wring
  *ArmTwist, *ForeArmTwist       spread the twist of the upper arm and the roll of the hand along the limb
Every vertex has at most four influences, and left and right are exact mirror images.
"""

import numpy as np
from scipy import sparse

from quads import edges_of
from skeleton import FINGERS, X, unit

DIGITS = ("Thumb",) + FINGERS
SOFT = 0.25  # how sharply the half joints take over in the middle of a bend
# Share of the limb's twist followed by the helpers; the hand's roll is shared with *ForeArmTwist
TWIST = {"ArmSwing": 0.08, "ArmTwist": 0.54, "UpLegHalf": 0.15, "UpLegSwing": 0.38}
ROLL = 0.50
TRUNK = ("Hips", "Spine", "Spine1", "Spine2", "Neck", "Head")
# helper -> (main joint it belongs to, bones on the parent side, bones on the child side)
HALVES = {"Elbow": ("ForeArm", ("ArmSwing", "ArmTwist", "Arm"), ("ForeArm", "ForeArmTwist")),
          "Wrist": ("Hand", ("ForeArm", "ForeArmTwist"), ("Hand",)),
          "UpLegHalf": ("UpLeg", TRUNK, ("UpLegSwing", "UpLeg")),
          "Knee": ("Leg", ("UpLegSwing", "UpLeg"), ("Leg",))}
OTHERS = {"ArmSwing": "Arm", "ArmTwist": "Arm", "ForeArmTwist": "ForeArm", "UpLegSwing": "UpLeg"}


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


class Rig:
    """names, parent (index), rest (positions), axes (3x3 per joint, y along the bone), weights (n x 4), joints (n x 4)."""

    def __init__(self, sk, mesh):
        self.sk = sk
        self.names, self.parent, self.rest, self.axes = [], [], [], []
        for name, parent, head, tail in sk.bones:
            self._add(name, parent, head, sk.axes[name])
        for side in ("Left", "Right"):
            for helper, (main, *_) in HALVES.items():
                self._add(side + helper, sk.parent[side + main], sk.head[side + main], sk.axes[side + main])
            for helper, main in OTHERS.items():
                h, t = sk.head[side + main], sk.tail[side + main]
                own = helper == "ForeArmTwist"
                self._add(side + helper, side + main if own else sk.parent[side + main], 0.5 * (h + t) if own else h, sk.axes[side + main])
        self.rest, self.axes = np.array(self.rest), np.array(self.axes)
        self.index = {n: i for i, n in enumerate(self.names)}
        W = self._weights(mesh)
        self.V, self.F, self.twin = np.asarray(mesh["V"]), np.asarray(mesh["F"]), np.asarray(mesh["twin"])
        self.joints, self.weights = self._four(W, self.twin, self.V)

    def _add(self, name, parent, head, axes):
        self.names.append(name)
        self.parent.append(-1 if parent is None else self.names.index(parent))
        self.rest.append(np.asarray(head, float))
        self.axes.append(axes)

    def _weights(self, mesh):
        sk, V, src = self.sk, mesh["V"], [str(b) for b in mesh["bones"]]
        W = np.zeros((len(V), len(self.names)))
        for j, name in enumerate(src):
            W[:, self.index[name if name in self.index else name[:name.index("Hand") + 4]]] += mesh["W"][:, j]
        if sk.fingers:
            self._knuckles(W, V)
        self._upper_arm(W, V)
        self._crotch(W, V, mesh["F"], mesh["twin"])
        W = self._even(W, mesh["F"], 1)
        for side in ("Left", "Right"):
            for helper, (_, parents, children) in HALVES.items():
                ids = lambda g: [self.index[b if b in TRUNK else side + b] for b in g]
                p, c = W[:, ids(parents)].sum(1), W[:, ids(children)].sum(1)
                tot = p + c + 1e-12
                u = (p - c) / tot
                h = tot * (np.sqrt(1 + SOFT ** 2) - np.sqrt(u * u + SOFT ** 2))
                if helper == "UpLegHalf":  # the middle of the crotch belongs to both legs
                    other = W[:, ids(())+[self.index[("Right" if side == "Left" else "Left") + b] for b in children]].sum(1)
                    h *= p / (p + other + 1e-12)
                h *= (np.minimum(p, c) > 1e-4)
                W[:, ids(parents)] *= (1 - 0.5 * h / np.maximum(p, 1e-12))[:, None].clip(0)
                W[:, ids(children)] *= (1 - 0.5 * h / np.maximum(c, 1e-12))[:, None].clip(0)
                W[:, self.index[side + helper]] = h
        return W / W.sum(1, keepdims=True)

    def _even(self, W, F, rounds):
        e, _ = edges_of(F)
        deg = np.bincount(e.ravel(), minlength=len(W))[:, None]
        for _ in range(rounds):
            s = np.zeros_like(W)
            np.add.at(s, e[:, 0], W[e[:, 1]])
            np.add.at(s, e[:, 1], W[e[:, 0]])
            W = 0.5 * W + 0.5 * s / deg
        return W

    def _crotch(self, W, V, F, twin, reach=0.075, rounds=160):
        """Spread the change-over between the legs, so that the skin between them opens evenly when they part."""
        seam = np.nonzero(np.asarray(twin) == np.arange(len(V)))[0]
        centre = V[seam[V[seam, 2].argmin()]]  # lowest point of the middle line
        m = smooth(1.25 * (1 - np.linalg.norm(V - centre, axis=1) / (reach * self.sk.dim["height"] / 1.78)))
        near = np.nonzero(m > 0)[0]
        e, _ = edges_of(F)
        A = sparse.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (len(V), len(V))).tocsr()[near]
        A = sparse.diags(1 / np.asarray(A.sum(1)).ravel()) @ A
        m = m[near, None]
        for _ in range(rounds):
            W[near] = W[near] * (1 - 0.5 * m) + 0.5 * m * (A @ W)

    def _upper_arm(self, W, V):
        """Share the upper arm between its three joints by the distance from the shoulder."""
        sk = self.sk
        for side in ("Left", "Right"):
            h, d = sk.head[side + "Arm"], sk.tail[side + "Arm"] - sk.head[side + "Arm"]
            t = (V - h) @ d / (d @ d)
            up, down = smooth((t - 0.10) / 0.38), smooth((t - 0.48) / 0.40)
            i, j, k = (self.index[side + n] for n in ("ArmSwing", "ArmTwist", "Arm"))
            own = W[:, i] + W[:, k]
            W[:, i], W[:, j], W[:, k] = own * (1 - up), own * up * (1 - down), own * up * down

    def _knuckles(self, W, V):
        """The reference hinges the fingers at the web. Move that change-over back to the real knuckles."""
        sk = self.sk
        a, v, n = sk.hand_axes
        size = sk.dim["hand"]
        for side, flip in (("Left", 1.0), ("Right", -1.0)):
            i = self.index
            hand = i[side + "Hand"]
            near = np.nonzero(W[:, [hand] + [i[f"{side}Hand{f}{k}"] for f in FINGERS for k in (1, 2, 3)]].sum(1) > 0)[0]
            P = V[near] * (flip, 1, 1)
            J = np.array([sk.J[f + "1"] for f in FINGERS])
            D = np.array([sk.finger_dirs[f][0][0] for f in FINGERS])
            # Position across the palm, measured between the finger axes at the depth of the vertex
            s = np.stack([(P - J[k]) @ D[k] for k in range(4)], axis=1)
            across = np.stack([(P - J[k] - s[:, [k]] * D[k]) @ v for k in range(4)], axis=1)  # > 0: towards the thumb
            share = np.zeros((len(P), 4))
            share[:, 0] = 1
            for k in range(3):  # between finger k and k + 1
                t = smooth(np.clip(-across[:, k] / np.maximum(across[:, k + 1] - across[:, k], 1e-6), 0, 1))
                past = across[:, k] < 0
                share[past, k + 1] = (share[:, k] * t)[past]
                share[past, k] = (share[:, k] * (1 - t))[past]
            first = W[np.ix_(near, [i[f"{side}Hand{f}1"] for f in FINGERS])]
            onward = np.stack([W[np.ix_(near, [i[f"{side}Hand{f}{k}"] for k in (1, 2, 3)])].sum(1) for f in FINGERS], axis=1)
            own = onward / np.maximum(onward.sum(1, keepdims=True), 1e-12)
            m = smooth((onward.sum(1, keepdims=True) - 0.15) / 0.6)  # on the fingers themselves, trust the reference
            share = share * (1 - m) + own * m
            depth = (share * s).sum(1)
            # The palm side has to shorten when the fingers curl, so it gets a longer change-over than the back.
            inner = smooth(((P - (share[:, :, None] * J).sum(1)) @ n / size + 0.03) / 0.08)
            g = smooth((depth / size + 0.060 + 0.030 * inner) / (0.125 + 0.070 * inner))
            # The thumb side of the palm and the heel of the hand stay with the hand.
            rest = W[near, hand] + first.sum(1)
            W[near, hand] = rest * (1 - g)
            for k, f in enumerate(FINGERS):
                W[near, i[f"{side}Hand{f}1"]] = rest * g * share[:, k]

    def _four(self, W, twin, V):
        names = self.names
        swap = np.array([self.index[n.replace("Left", "Right") if n.startswith("Left") else n.replace("Right", "Left")] for n in names])
        W = 0.5 * (W + W[twin][:, swap])
        W[W < 1e-4] = 0
        seam = twin == np.arange(len(V))
        order = np.argsort(-W, axis=1, kind="stable")
        top = order[:, :4].copy()
        w = np.take_along_axis(W, top, 1)
        fifth = np.take_along_axis(W, order[:, 4:5], 1)[:, 0]
        for q in np.nonzero(seam & (fifth > 0))[0]:  # never keep only one half of a left/right pair
            lone = [k for k in range(4) if swap[top[q, k]] not in top[q]]
            w[q, lone] = 0
        left = V[:, 0] > 0
        partner = np.nonzero(~left & ~seam)[0]
        top[partner], w[partner] = swap[top[twin[partner]]], w[twin[partner]]
        self.dropped = 1 - w.sum(1)
        w /= w.sum(1, keepdims=True)
        top[w == 0] = 0
        return top, w

    def group(self, *names, least=0.5):
        """Vertices that hang mostly on the named joints; "LeftHand*" also takes everything that starts that way."""
        ids = [i for i, n in enumerate(self.names) if any(n == q or q.endswith("*") and n.startswith(q[:-1]) for q in names)]
        return np.nonzero((self.weights * np.isin(self.joints, ids)).sum(1) > least)[0]

    def normals(self):
        """Vertex normals of the rest pose."""
        if not hasattr(self, "_normals"):
            F = np.concatenate([self.F[:, [0, 1, 2]], self.F[:, [0, 2, 3]]]) if self.F.shape[1] == 4 else self.F
            f = np.cross(self.V[F[:, 1]] - self.V[F[:, 0]], self.V[F[:, 2]] - self.V[F[:, 0]])
            n = np.zeros_like(self.V)
            for k in range(3):
                np.add.at(n, F[:, k], f)
            self._normals = n / np.linalg.norm(n, axis=1, keepdims=True)
        return self._normals

    def skin(self, G, P, frames=slice(None), verts=None, normals=False):
        """Skinned vertices, or their normals. G: (frames, joints, 3, 3) turns, P: (frames, joints, 3) joint positions."""
        G, P = G[frames], P[frames]
        verts = np.arange(len(self.V)) if verts is None else verts
        V, joints, weights = (self.normals() if normals else self.V)[verts], self.joints[verts], self.weights[verts]
        off = 0 * P if normals else P - np.einsum("tjab,jb->tja", G, self.rest)
        out = np.zeros((len(G), len(V), 3))
        for k in range(4):
            j, w = joints[:, k], weights[:, k]
            for q in np.unique(j[w > 0]):
                m = np.nonzero((j == q) & (w > 0))[0]
                out[:, m] += w[m][None, :, None] * (np.einsum("tab,nb->tna", G[:, q], V[m]) + off[:, q][:, None])
        return out
