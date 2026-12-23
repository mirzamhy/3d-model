"""
Posing the mannequins (numpy + scipy; no bpy): turns of all joints over all frames at once.

Every turn is written in the axes of the rest pose, x = the body's left, y = back, z = up, so a joint at rest has the
identity as its turn. Directions and targets for a limb use the limb's own side: x points outwards for both sides.
Signs: Rx(+) bends the trunk forward and the knee; Rx(-) bends hip and elbow; Rz(+) turns to the left.
"""

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import PchipInterpolator

from contact import fist
from rig import HALVES, OTHERS, ROLL, TWIST, smooth
from skeleton import FINGERS, unit

FLIP = np.array((-1.0, 1.0, 1.0))
MIRROR = np.outer(FLIP, FLIP)
X, Y, Z = np.eye(3)
FPS = 30
# Segment masses (% of body mass) and centres (share of the way from the first to the second landmark), men and women; de Leva 1996
SEGMENTS = (("Head", (6.94, 6.68), (0.50, 0.50), "chin", "top"), ("Spine1", (43.46, 42.57), (0.45, 0.42), "neck", "hips"),
            ("Arm", (2.71, 2.55), (0.577, 0.575), "shoulder", "elbow"), ("ForeArm", (1.62, 1.38), (0.457, 0.456), "elbow", "wrist"),
            ("Hand", (0.61, 0.56), (0.79, 0.75), "wrist", "hand_end"), ("UpLeg", (14.16, 14.78), (0.41, 0.361), "hip", "knee"),
            ("Leg", (4.33, 4.81), (0.446, 0.442), "knee", "ankle"), ("Foot", (1.37, 1.29), (0.442, 0.401), "heel", "toe"))


def norm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def turn(axis, degrees):
    """Rotation matrices (n, 3, 3) about one axis; the angle may be a number or one value per frame."""
    a = np.radians(np.atleast_1d(np.asarray(degrees, float)))
    k = unit(axis)
    K = np.array(((0, -k[2], k[1]), (k[2], 0, -k[0]), (-k[1], k[0], 0)))
    return np.eye(3) + np.sin(a)[:, None, None] * K + (1 - np.cos(a))[:, None, None] * (K @ K)


def rotvec(R):
    """Axis times angle (radians) of rotation matrices."""
    w = np.stack([R[..., 2, 1] - R[..., 1, 2], R[..., 0, 2] - R[..., 2, 0], R[..., 1, 0] - R[..., 0, 1]], axis=-1) / 2
    s = np.linalg.norm(w, axis=-1)
    a = np.arctan2(s, (np.trace(R, axis1=-2, axis2=-1) - 1) / 2)
    return w * np.where(s > 1e-9, a / np.maximum(s, 1e-12), 1)[..., None]


def exp(w):
    a = np.linalg.norm(w, axis=-1)[..., None, None]
    k = w / np.maximum(a[..., 0], 1e-12)
    K = np.zeros(w.shape[:-1] + (3, 3))
    K[..., 0, 1], K[..., 0, 2], K[..., 1, 0], K[..., 1, 2], K[..., 2, 0], K[..., 2, 1] = -k[..., 2], k[..., 1], k[..., 2], -k[..., 0], -k[..., 1], k[..., 0]
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * (K @ K)


def swing_twist(Q, axis):
    """Q = swing @ twist, twist about the axis. Returns the swing as a rotation vector and the twist angle (radians)."""
    a = unit(axis)
    b = np.einsum("...ij,j->...i", Q, a)
    c = np.cross(np.broadcast_to(a, b.shape), b)
    s = np.linalg.norm(c, axis=-1, keepdims=True)
    swing = c * np.where(s > 1e-9, np.arctan2(s, (b @ a)[..., None]) / np.maximum(s, 1e-12), 1)
    T = np.swapaxes(exp(swing), -1, -2) @ Q
    return swing, (rotvec(T) * a).sum(-1)


def curve(t, keys, loop=None, soft=0.05):
    """
    Smooth curve through (time, value) keys. Values may be numbers or vectors.
    loop: length of the cycle (the last key joins the first); otherwise the ends hold still.
    """
    kt = np.array([k[0] for k in keys], float)
    kv = np.array([k[1] for k in keys], float)
    flat = kv.reshape(len(kv), -1)
    dt = 1 / 240
    if loop:
        kt3 = np.concatenate([kt - loop, kt, kt + loop])
        n = int(round(loop / dt))
        fine = np.arange(n) * (loop / n)
        y = PchipInterpolator(kt3, np.concatenate([flat] * 3), axis=0)(fine)
        y = gaussian_filter1d(y, soft * n / loop, axis=0, mode="wrap") if soft else y
        fine, y = np.append(fine, loop), np.concatenate([y, y[:1]])
        x = np.mod(t, loop)
    else:
        rest = 4 * soft  # the ends hold still while the curve is smoothed
        fine = np.arange(kt[0] - rest, kt[-1] + rest + dt, dt)
        y = PchipInterpolator(kt, flat, axis=0)(np.clip(fine, kt[0], kt[-1])) if len(kt) > 1 else np.repeat(flat, len(fine), 0)
        y = gaussian_filter1d(y, soft / dt, axis=0, mode="nearest") if soft else y
        x = np.clip(t, fine[0], fine[-1])
    out = np.stack([np.interp(x, fine, y[:, c]) for c in range(y.shape[1])], axis=-1)
    return out.reshape((len(t),) + kv.shape[1:])


def reach(a, b, hinge, length):
    """Bend (radians, 0 = rest) of the hinge between the bones a and b so that their ends are `length` apart, and the reach vector."""
    h = unit(hinge)
    along = h * (b @ h)
    c, s = b - along, np.cross(h, b - along)
    A, B = a @ c, a @ s
    C = 0.5 * (length ** 2 - a @ a - b @ b) - a @ along
    straight = np.arctan2(B, A)
    bend = straight + np.arccos(np.clip(C / np.hypot(A, B), -1, 1))
    r = a + along + np.cos(bend)[:, None] * c + np.sin(bend)[:, None] * s
    return bend, r


def thumb_over(sk, lift=0.0):
    """
    Turns (rotation vectors, left hand) of the three thumb joints that lay the thumb across the middle phalanges of a fist.
    lift: how far it stands off the fingers (share of the hand).
    """
    if not hasattr(sk, "_thumb"):
        sk._thumb = {}
    if lift not in sk._thumb:
        A = np.stack(sk.hand_axes, axis=1)
        rest = [unit(A.T @ d) for d in sk.finger_dirs["Thumb"][0]]
        goal = [unit(d) for d in ((0.17, 0.07, 0.14 + lift), (0.07, -0.095, 0.137 + 0.6 * lift), (0.012, -0.127, -0.03 - 0.3 * lift))]  # along the hand, to the thumb side, to the palm side
        h0, h1 = A.T @ sk.finger_dirs["Thumb"][1], unit(np.cross(goal[1], goal[2]))

        def frame(y, h):
            h = unit(h - y * (h @ y))
            return np.stack([y, h, np.cross(y, h)], axis=1)

        R = [A @ frame(g, h1) @ frame(r, h0).T @ A.T for g, r in zip(goal, rest)]
        sk._thumb[lift] = [rotvec(q) for q in (R[0], R[0].T @ R[1], R[1].T @ R[2])]
    return sk._thumb[lift]


class Act:
    """Turns G and positions P of every joint of one mannequin over the frames t."""

    def __init__(self, rig, t):
        self.rig, self.sk = rig, rig.sk
        sk, self.t, self.n = rig.sk, np.asarray(t, float), len(t)
        self.G, self.P, self.Q, self.short = {}, {}, {}, {}  # global turns, positions, turns relative to the parent, reach missed
        self.toe_bend, self.goal = {}, {}
        upper = unit(sk.J["elbow"] - sk.J["shoulder"])
        self.hinge = unit(sk.axes["LeftForeArm"][:, 0] - upper * (sk.axes["LeftForeArm"][:, 0] @ upper))  # elbow axis
        self.J = sk.head
        self.children = {n: [c for c in sk.names if sk.parent[c] == n] for n in sk.names}
        self.root()
        self.trunk()
        self.gaze()
        for side in ("Left", "Right"):
            self.shoulder(side)
            self.arm(side, (0.16, 0.02, -1), (0.10, -0.12, -1))
            self.fingers(side)
            self.foot(side, sk.J["ankle"][:2])

    # --- plumbing ----------------------------------------------------------------------------------------
    def wide(self, v):
        """Vector or vectors -> (frames, 3)."""
        v = np.asarray(v, float)
        return np.broadcast_to(v, (self.n, 3)) if v.ndim == 1 else v

    def set(self, bone, Q):
        """Turn a joint relative to its parent. Joints posed this way follow whenever their parent moves later."""
        p = self.sk.parent[bone]
        self.Q[bone] = Q
        self.G[bone] = self.G[p] @ Q
        self.P[bone] = self.P[p] + np.einsum("tij,j->ti", self.G[p], self.J[bone] - self.J[p])
        self._carry(bone)

    def _carry(self, bone):
        for child in self.children[bone]:
            if child in self.Q:
                self.set(child, self.Q[child])

    def own(self, side, bone):
        """Turn and position of a joint seen in the limb's own side (mirrored for the right)."""
        G, P = self.G[bone], self.P[bone]
        return (G, P) if side == "Left" else (G * MIRROR, P * FLIP)

    def put(self, side, bone, G, P):
        self.G[side + bone], self.P[side + bone] = (G, P) if side == "Left" else (G * MIRROR, P * FLIP)
        self._carry(side + bone)

    # --- trunk and head -----------------------------------------------------------------------------------
    def root(self, move=(0, 0, 0), bend=0, side=0, twist=0):
        """Pelvis: shift from its rest position (metres) and turns in degrees."""
        self.G["Hips"] = np.broadcast_to(turn(Z, twist) @ turn(X, bend) @ turn(Y, side), (self.n, 3, 3)).copy()
        self.P["Hips"] = self.J["Hips"] + self.wide(move)
        self._carry("Hips")

    def trunk(self, bend=0, side=0, twist=0, share=(0.30, 0.35, 0.35)):
        for name, f in zip(("Spine", "Spine1", "Spine2"), share):
            q = lambda v: np.asarray(v, float) * f
            self.set(name, np.broadcast_to(turn(Z, q(twist)) @ turn(X, q(bend)) @ turn(Y, q(side)), (self.n, 3, 3)))

    def gaze(self, bend=0, side=0, twist=0):
        for name, f in (("Neck", 0.45), ("Head", 0.55)):
            q = lambda v: np.asarray(v, float) * f
            self.set(name, np.broadcast_to(turn(Z, q(twist)) @ turn(X, q(bend)) @ turn(Y, q(side)), (self.n, 3, 3)))

    def look(self, direction, much=1.0):
        """Turn neck and head so that the face points along a world direction."""
        d = norm(np.einsum("tji,tj->ti", self.G["Spine2"], self.wide(direction)))
        twist = np.degrees(np.arctan2(d[:, 0], -d[:, 1])) * much
        bend = np.degrees(np.arctan2(-d[:, 2], np.hypot(d[:, 0], d[:, 1]))) * much
        self.gaze(np.clip(bend, -55, 50), 0, np.clip(twist, -75, 75))

    # --- arm ----------------------------------------------------------------------------------------------
    def shoulder(self, side, up=0, forward=0):
        """Collar bone: lifts and moves forward, in degrees."""
        s = 1 if side == "Left" else -1
        q = turn(Z, -s * np.asarray(forward, float)) @ turn(Y, -s * np.asarray(up, float))
        self.set(side + "Shoulder", np.broadcast_to(q, (self.n, 3, 3)))

    def socket(self, side):
        """Where the shoulder joint is now (own side)."""
        G, P = self.own(side, side + "Shoulder")
        return P + np.einsum("tij,j->ti", G, self.sk.J["shoulder"] - self.sk.J["clavicle"])

    def follow(self, side, direction, more_up=0, more_forward=0):
        """The collar bone joins in when the arm lifts above 40 degrees or reaches forward (about 1 : 3 of the lift)."""
        G = self.own(side, "Spine2")[0]
        d = norm(np.einsum("tji,tj->ti", G, self.wide(direction)))
        lift = np.degrees(np.arccos(np.clip(-d[:, 2], -1, 1)))
        up = 20 * smooth((lift - 35) / 145) + more_up
        fwd = 12 * smooth(-d[:, 1]) - 8 * smooth(d[:, 1]) + more_forward
        self.shoulder(side, up, fwd)

    def arm(self, side, upper, fore, roll=0, flex=0, tilt=0, frame="chest", elbow=(0.15, 1, -0.2), up=0, forward=0):
        """
        Upper arm and forearm by direction. frame: "chest" = the chest's axes; "down" = upright axes that only turn with
        the chest, for arms that hang; "world".
        elbow: where the elbow points when the arm is almost straight. up, forward: extra collar bone movement.
        roll: palm turns (+ = pronation), flex: wrist towards the palm, tilt: towards the thumb.
        """
        C = self.own(side, "Spine2")[0]
        if frame != "chest":
            yaw = np.degrees(np.arctan2(C[:, 1, 0], C[:, 0, 0])) if frame == "down" else np.zeros(self.n)
            C = turn(Z, yaw)
        d, e, q = (np.einsum("tij,tj->ti", C, norm(self.wide(v))) for v in (upper, fore, elbow))
        self.follow(side, d, up, forward)
        J = self.sk.J
        S, E, W = J["shoulder"], J["elbow"], J["wrist"]
        a, f = unit(E - S), unit(W - E)
        h = self.hinge
        # hinge that swings the upper arm's line into the forearm's; near straight the elbow hint takes over
        c = np.cross(d, e)
        hinge = c + 0.12 * np.exp(-16 * (c * c).sum(1, keepdims=True)) * norm(np.cross(q, d))
        hinge = norm(hinge - d * (hinge * d).sum(1, keepdims=True))
        G = np.einsum("tik,jk->tij", np.stack([d, hinge, np.cross(d, hinge)], axis=-1), np.stack([a, h, np.cross(a, h)], axis=-1))
        rest = np.arctan2(np.cross(a, f) @ h, a @ f)
        bend = np.arccos(np.clip((d * e).sum(1), -1, 1)) - rest
        self._lower_arm(side, G, self.socket(side), bend, h, roll, flex, tilt)

    def _lower_arm(self, side, G, P, bend, h, roll=None, flex=None, tilt=None, hand=None):
        J = self.sk.J
        self.put(side, "Arm", G, P)
        Pe = P + np.einsum("tij,j->ti", G, J["elbow"] - J["shoulder"])
        Ge = G @ turn(h, np.degrees(bend))
        self.put(side, "ForeArm", Ge, Pe)
        Pw = Pe + np.einsum("tij,j->ti", Ge, J["wrist"] - J["elbow"])
        if hand is None:
            a, v, n = self.sk.hand_axes
            f = unit(J["wrist"] - J["elbow"])
            hand = Ge @ turn(f, roll) @ turn(np.cross(a, n), flex) @ turn(np.cross(a, v), tilt)
        self.put(side, "Hand", np.broadcast_to(hand, (self.n, 3, 3)), Pw)

    def grab(self, side, wrist, hand=None, elbow=(0.6, 1, -0.6), up=0, forward=0, roll=0, flex=0, tilt=0):
        """Put the wrist on a world target. hand: turn of the hand (own side), or leave it on the forearm with roll/flex/tilt."""
        J, w = self.sk.J, self.wide(wrist)
        S, E, W = J["shoulder"], J["elbow"], J["wrist"]
        h = self.hinge
        q = self.wide(elbow)
        for _ in range(2):  # the collar bone moves the shoulder, so aim twice
            self.follow(side, w - self.socket(side), up, forward)
        P = self.socket(side)
        G, bend = self._two_bones(E - S, W - E, h, w - P, q, side + "Arm")
        self._lower_arm(side, G, P, bend, h, roll, flex, tilt, hand)

    def hold(self, side, much, wrist, hand=None, elbow=(0.6, 1, -0.6), up=0, forward=0):
        """Carry the hand from where the arm has it now to a world target (own side). much: 0 = leave it, 1 = on the target."""
        m = np.broadcast_to(np.asarray(much, float), (self.n,))[:, None]
        (Ga, S), (G, W) = (self.own(side, side + b) for b in ("Arm", "Hand"))
        pole = self._pole(Ga, W - S, self.hinge) * (1 - m) + norm(self.wide(elbow)) * m
        goal = G if hand is None else np.broadcast_to(hand, (self.n, 3, 3))
        way = W + m * (self.wide(wrist) - W)
        r = way - S
        far, most = np.linalg.norm(r, axis=1, keepdims=True), 0.985 * (self.sk.dim["upper_arm"] + self.sk.dim["forearm"])
        way = S + r * np.minimum(1, np.maximum(most, np.linalg.norm(W - S, axis=1, keepdims=True)) / far)  # never ask for more than the arm can reach
        self.grab(side, way, G @ exp(m * rotvec(np.swapaxes(G, 1, 2) @ goal)), pole, up, forward)

    @staticmethod
    def _pole(G, v, h):
        """Where the elbow or knee points now, taken from its hinge, so it is also known while the limb is straight."""
        return norm(np.cross(norm(v), np.einsum("tij,j->ti", G, h)))

    def _two_bones(self, a, b, h, v, pole, tag):
        """Turn of the upper bone and bend of the hinge that take the end of b to v; the middle joint points along the pole."""
        L = np.linalg.norm(v, axis=1)
        bend, r = reach(a, b, h, L)
        self.short[tag] = L - np.linalg.norm(r, axis=1)  # > 0: the target was out of reach by this much
        u, p = norm(v), norm(r)
        m = norm(np.cross(p, h))
        want = norm(pole - u * (pole * u).sum(1, keepdims=True))
        return np.einsum("tik,tjk->tij", np.stack([u, want, np.cross(u, want)], -1), np.stack([p, m, np.cross(p, m)], -1)), bend

    def open_arm(self, side, angle):
        """Swing the whole arm out from the shoulder by an angle (radians, one per frame), about the front-to-back axis of the chest."""
        C = self.own(side, "Spine2")[0]
        R = exp(-np.asarray(angle)[:, None] * C[:, :, 1])
        S = self.own(side, side + "Arm")[1].copy()
        for bone in ("Arm", "ForeArm", "Hand"):
            G, P = self.own(side, side + bone)
            self.put(side, bone, R @ G, S + np.einsum("tij,tj->ti", R, P - S))

    def fingers(self, side, curl=0.12, spread=0, thumb=0.10, across=0.05):
        """
        curl: 0 = as modelled, 1 = fist; one value, or one per finger (index first). spread: fan in degrees.
        thumb: bends the thumb, across: 1 = lies over the curled fingers.
        """
        if not self.sk.fingers:
            return
        if not hasattr(self.rig, "grip"):
            self.rig.grip = dict(limit=np.ones(4), lift=0.0)
            fist(Act(self.rig, [0.0]))
        curl = np.asarray(curl, float)
        each = curl.ndim and curl.shape[-1] == 4 and (curl.ndim == 2 or self.n != 4)
        curl = [curl[..., k] for k in range(4)] if each else [curl] * 4
        a, v, n = self.sk.hand_axes
        fix = (lambda w: w) if side == "Left" else (lambda w: -w * FLIP)
        fill = lambda q: np.broadcast_to(q, (self.n, 3, 3))
        for k, f in enumerate(FINGERS):
            hinge = self.sk.finger_dirs[f][1]
            for i, full in enumerate((72, 98, 62), 1):
                q = turn(fix(hinge), full * curl[k] * self.rig.grip["limit"][k])
                if i == 1:
                    q = turn(fix(np.cross(a, v)), np.asarray(spread, float) * (1.0, 0.25, -0.5, -1.2)[k] * (1 - np.clip(curl[k], 0, 1))) @ q
                self.set(f"{side}Hand{f}{i}", fill(q))
        hinge = self.sk.finger_dirs["Thumb"][1]
        for i, (full, w) in enumerate(zip((12, 34, 48), thumb_over(self.sk, self.rig.grip["lift"])), 1):
            q = exp(np.atleast_1d(np.asarray(across, float))[:, None] * fix(w)) @ turn(fix(hinge), full * np.asarray(thumb, float))
            self.set(f"{side}HandThumb{i}", fill(q))

    # --- leg ----------------------------------------------------------------------------------------------
    def leg(self, side, ankle, foot=None, knee=(0.12, -1, 0), toes=None):
        """
        Put the ankle on a world target (own side). foot: turn of the foot (own side, identity = flat as modelled).
        knee: where the knee points. toes: bend of the toes in degrees (+ = up), or None to leave them straight.
        """
        J, w = self.sk.J, self.wide(ankle)
        self.goal[side + "Foot"] = w
        G0, P0 = self.own(side, "Hips")
        P = P0 + np.einsum("tij,j->ti", G0, J["hip"] - J["hips"])
        G, bend = self._two_bones(J["knee"] - J["hip"], J["ankle"] - J["knee"], X, w - P, self.wide(knee), side + "Leg")
        self.put(side, "UpLeg", G, P)
        self.put(side, "Leg", G @ turn(X, np.degrees(bend)), P + np.einsum("tij,j->ti", G, J["knee"] - J["hip"]))
        F = np.broadcast_to(np.eye(3) if foot is None else foot, (self.n, 3, 3))
        self.put(side, "Foot", F, P + np.einsum("tij,tj->ti", G, self._leg_reach(bend)))
        self.toes(side, 0 if toes is None else toes)

    def _leg_reach(self, bend):
        J = self.sk.J
        return J["knee"] - J["hip"] + np.einsum("tij,j->ti", turn(X, np.degrees(bend)), J["ankle"] - J["knee"])

    def swing(self, side, much, ankle, foot, knee=(0.05, -1, 0), toes=0, arc=0.0):
        """
        Carry the foot from where the leg has it now to a world target (own side). much: 0 = leave it, 1 = on the target.
        arc: extra height on the way (metres).
        """
        m = np.broadcast_to(np.asarray(much, float), (self.n,))[:, None]
        (Gu, H), (G, A) = (self.own(side, side + b) for b in ("UpLeg", "Foot"))
        pole = self._pole(Gu, A - H, X) * (1 - m) + norm(self.wide(knee)) * m
        goal = np.broadcast_to(foot, (self.n, 3, 3))
        bend = self.toe_bend[side] * (1 - m[:, 0]) + np.asarray(toes, float) * m[:, 0]
        self.leg(side, A + m * (self.wide(ankle) - A) + 4 * arc * m * (1 - m) * Z, G @ exp(m * rotvec(np.swapaxes(G, 1, 2) @ goal)), pole, bend)

    def foot(self, side, at, pitch=0, lift=0, yaw=0, toes=None, knee=None, ball=False):
        """
        Stand the foot on the floor.
        at:    (x, y) on the floor, own side, where the ankle is when the foot is flat (ball=True: where the ball of the foot is).
        pitch: + = heel up, rolling over the ball while the toes stay flat; - = toes up, rolling on the heel. Neither slides.
        lift:  height of the lowest point of the foot above the floor (metres). yaw: + = toes outwards.
        toes:  bend of the toes; None keeps them flat on the floor while the heel is up.
        """
        J, fwd = self.sk.J, self.sk.foot_fwd
        lateral = np.cross(Z, fwd)
        fill = lambda v: np.broadcast_to(np.asarray(v, float), (self.n,))
        pitch, lift, yaw = fill(pitch), fill(lift), fill(yaw)
        toes = np.clip(pitch, 0, 45) if toes is None else fill(toes)
        turned, tilt = turn(Z, yaw), turn(lateral, pitch)
        at = np.broadcast_to(np.asarray(at, float), (self.n, 2))
        spot = np.concatenate([at, np.zeros((self.n, 1))], axis=1)
        if ball:
            spot = spot - np.einsum("tij,j->ti", turned, (J["ball"] - J["ankle"]) * (1, 1, 0))
        arm = J["ankle"] - J["ball"]
        over = np.einsum("tij,j->ti", tilt, arm) - arm  # turning about the ball of the foot
        over = over + np.interp(pitch - toes, *self._tiptoe())[:, None] * fwd  # then over the tips of the toes
        back = -np.interp(-pitch, *self._heel())[:, None] * fwd  # rolling on the heel
        shift = np.where(pitch[:, None] > 0, over, back) * (1, 1, 0)
        F = turned @ tilt
        ankle = spot + np.einsum("tij,tj->ti", turned, shift)
        ankle[:, 2] = lift - self._lowest(tilt, turn(lateral, -toes))
        self.leg(side, ankle, F, np.einsum("tij,j->ti", turned, fwd) if knee is None else knee, toes)

    def _sole(self):
        rig = self.rig
        if not hasattr(rig, "_sole"):
            J, v = self.sk.J, rig.group("LeftFoot", "LeftToeBase", least=0.8)
            w = (rig.weights[v] * (rig.joints[v] == rig.index["LeftToeBase"])).sum(1)
            low = rig.V[v, 2] < 0.6 * J["ankle"][2]
            rig._sole = rig.V[v[low]] - J["ankle"], w[low, None], J["ball"] - J["ankle"]
        return rig._sole

    def _lowest(self, tilt, bend):
        """Height of the lowest point of the foot relative to the ankle."""
        p, w, b = self._sole()
        a = np.einsum("tj,nj->tn", tilt[:, 2], p)
        q = np.einsum("tj,nj->tn", (tilt @ bend)[:, 2], p - b) + (tilt[:, 2] @ b)[:, None]
        return (a * (1 - w[:, 0]) + q * w[:, 0]).min(1)

    def _heel(self):
        """How far the ankle travels back when the foot rolls on its heel: angle (degrees) -> distance (metres)."""
        rig = self.rig
        if not hasattr(rig, "_roll"):
            a = np.linspace(0, 60, 121)
            h = -self._lowest(turn(np.cross(Z, self.sk.foot_fwd), -a), np.eye(3)[None])
            rig._roll = a, np.concatenate([[0], np.cumsum(0.5 * (h[1:] + h[:-1]) * np.radians(a[1] - a[0]))])
        return rig._roll

    def _tiptoe(self):
        """How far the ball of the foot travels forward when the foot rolls over the toes: angle (degrees) -> distance (metres)."""
        rig = self.rig
        if not hasattr(rig, "_tip"):
            v, w, b = self._sole()
            a = np.linspace(0, 90, 181)
            h = -np.einsum("tj,nj->tn", turn(np.cross(Z, self.sk.foot_fwd), a)[:, 2], (v - b)[w[:, 0] > 0.6]).min(1)
            rig._tip = a, np.concatenate([[0], np.cumsum(0.5 * (h[1:] + h[:-1]) * np.radians(a[1] - a[0]))])
        return rig._tip

    def leg_free(self, side, thigh, bend, foot=0, knee=(0.05, -1, 0)):
        """Thigh by world direction, knee bend and foot pitch (+ = toes down) in degrees."""
        J = self.sk.J
        G0, P0 = self.own(side, "Hips")
        P = P0 + np.einsum("tij,j->ti", G0, J["hip"] - J["hips"])
        d, a, q = norm(self.wide(thigh)), unit(J["knee"] - J["hip"]), self.wide(knee)
        m, want = unit(np.cross(a, X)), norm(q - d * (q * d).sum(1, keepdims=True))
        G = np.einsum("tik,jk->tij", np.stack([d, want, np.cross(d, want)], -1), np.stack([a, m, np.cross(a, m)], -1))
        self.put(side, "UpLeg", G, P)
        Gk, Pk = G @ turn(X, bend), P + np.einsum("tij,j->ti", G, J["knee"] - J["hip"])
        self.put(side, "Leg", Gk, Pk)
        self.put(side, "Foot", Gk @ turn(X, foot), Pk + np.einsum("tij,j->ti", Gk, J["ankle"] - J["knee"]))
        self.toes(side, 0)

    def toes(self, side, up):
        self.toe_bend[side] = np.broadcast_to(np.asarray(up, float), (self.n,))
        s = 1 if side == "Left" else -1
        hinge = self.sk.axes["LeftToeBase"][:, 0]
        q = turn(hinge if s > 0 else -hinge * FLIP, -np.asarray(up, float) * np.sign(hinge @ X))
        self.set(side + "ToeBase", np.broadcast_to(q, (self.n, 3, 3)))

    # --- measuring ------------------------------------------------------------------------------------------
    def extent(self, verts, origin, direction, frame):
        """In one frame: how far the given vertices reach from a point along a direction."""
        d = unit(direction)
        return (self.at(verts, frame) @ d).max() - origin @ d

    def at(self, verts, frame):
        """Skinned positions of some vertices in one frame."""
        G, P = self.joints(frame)
        return self.rig.skin(G, P, verts=verts)[0]

    def centre(self):
        """Centre of mass from the segment masses of de Leva 1996."""
        k = 0 if self.sk.gender == "pria" else 1
        at = lambda bone, p: self.P[bone] + np.einsum("tij,j->ti", self.G[bone], p - self.J[bone])
        total, sums = 0, 0
        for bone, mass, share, top, end in SEGMENTS:
            for side in ("",) if top in ("neck", "chin") else ("Left", "Right"):
                flip = FLIP if side == "Right" else 1
                p = (self.sk.J[top] + (self.sk.J[end] - self.sk.J[top]) * share[k]) * flip
                total = total + mass[k]
                sums = sums + mass[k] * at(side + bone, p)
        return sums / total

    # --- result -------------------------------------------------------------------------------------------
    def joints(self, frame=None):
        """Global turns (frames, joints, 3, 3) and positions of all joints of the rig, helpers included."""
        rig = self.rig
        cut = slice(None) if frame is None else slice(frame, frame + 1)
        turns, places = {n: q[cut] for n, q in self.G.items()}, {n: q[cut] for n, q in self.P.items()}
        n = len(turns["Hips"])
        G = np.zeros((n, len(rig.names), 3, 3))
        P = np.zeros((n, len(rig.names), 3))
        for name in self.sk.names:
            G[:, rig.index[name]], P[:, rig.index[name]] = turns[name], places[name]
        for side in ("Left", "Right"):
            local = lambda b: np.swapaxes(turns[self.sk.parent[side + b]], 1, 2) @ turns[side + b]
            helper = lambda name, b, Q: G.__setitem__((slice(None), rig.index[side + name]), turns[self.sk.parent[side + b]] @ Q)
            for b in ("Arm", "UpLeg"):
                axis = self.sk.axes[side + b][:, 1]
                swing, twist = swing_twist(local(b), axis)
                for name in ("Swing", "Twist", "Half"):
                    if b + name in TWIST:
                        helper(b + name, b, exp((0.5 if name == "Half" else 1) * swing) @ exp(TWIST[b + name] * twist[:, None] * axis))
            for name, b in (("Elbow", "ForeArm"), ("Knee", "Leg")):
                helper(name, b, exp(0.5 * rotvec(local(b))))
            axis = self.sk.axes[side + "ForeArm"][:, 1]
            swing, twist = swing_twist(np.swapaxes(local("Hand"), 1, 2), axis)  # hand = roll of the forearm, then the wrist's bend
            helper("ForeArmTwist", "Hand", exp(-ROLL * twist[:, None] * axis))
            helper("Wrist", "Hand", exp(-0.5 * (1 + ROLL) * twist[:, None] * axis) @ exp(-0.5 * swing))
            for name in (*HALVES, *OTHERS):
                i, p = rig.index[side + name], rig.parent[rig.index[side + name]]
                P[:, i] = P[:, p] + np.einsum("tij,j->ti", G[:, p], rig.rest[i] - rig.rest[p])
        return G, P
