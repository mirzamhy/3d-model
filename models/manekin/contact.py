"""
Distances between parts of a posed mannequin (numpy + scipy; no bpy): keeps hanging hands off the body, closes a fist
until the fingers just press into the palm and closes the fingers around a ball. Everything is found from the skin of the
mannequin at hand, so it fits all six figures.
"""

import numpy as np
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from scipy.spatial import cKDTree

from skeleton import FINGERS, unit

TRUNK = ("Hips", "Spine", "Spine1", "Spine2")
LEGS = tuple(s + b for s in ("Left", "Right") for b in ("UpLeg", "UpLegSwing", "UpLegHalf", "Leg", "Knee"))


def gap(p, q, n):
    """Smallest distance from the points p to the surface points q with normals n; negative = inside. Also the point."""
    d, i = cKDTree(q, balanced_tree=False, compact_nodes=False).query(p)
    r = p - q[i]
    s = (r * n[i]).sum(1)
    side = np.sqrt(np.maximum(d * d - s * s, 0))
    value = np.where((s < 0) & (side < 0.006 - 0.35 * s), s, d)
    k = value.argmin()
    return value[k], p[k]


class Pair:
    """Two groups of vertices of one rig whose gap is asked for many times."""

    def __init__(self, rig, movers, others, thin=(1, 1)):
        self.rig, self.a, self.b = rig, movers[::thin[0]], others[::thin[1]]

    def gaps(self, act, frames):
        G, P = act.joints()
        A = self.rig.skin(G, P, frames, self.a)
        B, N = (self.rig.skin(G, P, frames, self.b, normals=q) for q in (False, True))
        found = [gap(a, b, n) for a, b, n in zip(A, B, N)]
        return np.array([f[0] for f in found]), np.array([f[1] for f in found])


# --- arms off the body ------------------------------------------------------------------------------------------

def arm_and_body(rig, side):
    if not hasattr(rig, "_arm_body"):
        rig._arm_body = {}
    if side not in rig._arm_body:
        arm = rig.group(side + "Hand*", side + "Wrist", side + "ForeArm", side + "ForeArmTwist", least=0.6)
        body = rig.group(*TRUNK, *LEGS, least=0.6)
        rig._arm_body[side] = Pair(rig, arm, body, (3, 2))
    return rig._arm_body[side]


def clear_arms(act, free=None, room=0.007, step=3):
    """
    Swing the arms out from the shoulder, smoothly in time, by just as much as hands and forearms need to stay off the body.
    free: per side, 1 where the arm may be moved, 0 where it has a target of its own. Clips begin and end in the same pose.
    """
    n = act.n - 1
    coarse = np.unique(np.append(np.arange(0, n, step), n))
    for side in ("Left", "Right"):
        may = np.ones(act.n) if free is None else np.broadcast_to(free[side], (act.n,))
        if may.max() < 0.01:
            continue
        look = coarse[may[coarse] > 0.02]
        g = arm_and_body(act.rig, side).gaps(act, look)[0]
        close = np.zeros(act.n)
        close[look] = g < 0.08
        look = np.nonzero((maximum_filter1d(close, 2 * step + 1) > 0) & (may > 0.02))[0]  # from here on every frame in which the arm comes near
        for _ in range(6 if len(look) else 0):
            g, where = arm_and_body(act.rig, side).gaps(act, look)
            short = np.maximum(room - g, 0)
            if short.max() < 0.0015:
                break
            C = act.own(side, "Spine2")[0][look]
            r = where * ((1, 1, 1) if side == "Left" else (-1, 1, 1)) - act.own(side, side + "Arm")[1][look]
            axis = C[:, :, 1]
            lever = np.linalg.norm(r - axis * (r * axis).sum(1, keepdims=True), axis=1)
            need = np.zeros(act.n)
            need[look] = 1.1 * short / np.maximum(lever, 0.15)
            need[n] = need[0] = max(need[0], need[n])
            wide = maximum_filter1d(need[:n], 7, mode="wrap")
            wide = gaussian_filter1d(wide, 3.0, mode="wrap")
            act.open_arm(side, np.append(wide, wide[0]) * may)


# --- fist ----------------------------------------------------------------------------------------------------------

def solve(f, lo, hi, steps=9):
    """Largest x between lo and hi with f(x) >= 0, for an f that falls."""
    if f(hi) >= 0:
        return hi
    for _ in range(steps):
        x = 0.5 * (lo + hi)
        lo, hi = (x, hi) if f(x) >= 0 else (lo, x)
    return lo


def fist(act, press=0.0012):
    """
    For the mannequin of a one-frame Act: how far each finger can curl until it presses into the palm by `press` metres, and
    how far the thumb has to stand off to lie on the closed fingers.
    """
    rig = act.rig
    side = "Left"
    palm = rig.group(side + "Hand", least=0.7)
    limit = []
    for k, f in enumerate(FINGERS):
        tip = Pair(rig, rig.group(f"{side}Hand{f}2", f"{side}Hand{f}3", least=0.7), palm)

        def room(c):
            act.fingers(side, np.eye(4)[k] * c, thumb=0, across=0)
            return tip.gaps(act, slice(0, 1))[0][0] + press

        limit.append(0.985 * solve(room, 0.70, 1.12))
    rig.grip = dict(limit=np.array(limit), lift=0.0)
    thumb = Pair(rig, rig.group(f"{side}HandThumb2", f"{side}HandThumb3", least=0.7), rig.group(*(f"{side}Hand{f}*" for f in FINGERS), least=0.7))

    def off(x):  # x counts down from a thumb that stands well clear
        rig.grip["lift"] = -x
        act.fingers(side, 1.0, thumb=0, across=1)
        return thumb.gaps(act, slice(0, 1))[0][0] + 0.3 * press

    rig.grip["lift"] = -solve(off, -0.16, 0.05)
    return rig.grip


def first(f, hi, steps=16):
    """Like solve from 0, but stops at the first touch, also when f rises again behind it (a thumb that has gone through)."""
    lo = 0.0
    for x in np.linspace(0, hi, steps + 1)[1:]:
        if f(x) < 0:
            return solve(f, lo, x)
        lo = x
    return hi


# --- ball ----------------------------------------------------------------------------------------------------------

def hold_ball(act, radius):
    """
    Lay a ball in the left hand of a one-frame Act and close the fingers around it.
    Returns its centre as an offset from the wrist in the axes of the rest pose, the curl of the four fingers and how far the
    thumb lies across.
    """
    rig, sk, side = act.rig, act.sk, "Left"
    a, v, n = sk.hand_axes
    G, P = act.own(side, side + "Hand")
    spot = a * 0.55 * sk.dim["hand"] + v * 0.05 * sk.dim["hand"]

    def room(verts, centre):
        X = act.at(verts, 0)
        return np.linalg.norm(X - (P[0] + G[0] @ centre), axis=1).min() - radius + 0.001

    hand = rig.group(side + "Hand*", side + "Wrist", least=0.6)
    act.fingers(side, 0.05, thumb=0, across=0)
    centre = spot + n * -solve(lambda x: room(hand, spot - n * x), -0.14, -0.2 * radius, 12)
    if not sk.fingers:
        return centre, np.zeros(4), 0.0
    curl = np.zeros(4)
    for k, f in enumerate(FINGERS):
        verts = rig.group(f"{side}Hand{f}*", least=0.6)

        def free(c):
            act.fingers(side, np.eye(4)[k] * c, thumb=0, across=0)
            return room(verts, centre)

        curl[k] = first(free, 0.85)
    verts = rig.group(f"{side}HandThumb*", least=0.6)

    def thumb(x):
        act.fingers(side, curl, thumb=0, across=x)
        return room(verts, centre)

    return centre, curl, first(thumb, 0.8)
