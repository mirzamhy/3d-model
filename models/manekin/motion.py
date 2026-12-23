"""
Movement clips of the mannequins (numpy + scipy; no bpy).

A clip is a function that poses an Act over time. Steps, heights and contacts come from the size of the mannequin at hand,
so the same clip fits all six figures: feet stay where they stand, hands meet their target and jumps follow gravity.
"""

import numpy as np
from scipy.ndimage import gaussian_filter1d, minimum_filter1d

from contact import arm_and_body, clear_arms, hold_ball
from pose import FLIP, FPS, Act, X, Y, Z, curve, exp, norm, rotvec, turn
from rig import smooth
from skeleton import unit

SIDES = ("Left", "Right")
GRAVITY = 9.81
BALL = 0.036  # radius (metres)
STAND = 0.0012  # the pelvis stands this much below its rest height, so that the knees never lock (metres at 1.78 m)
CLIPS = {}


def clip(name, label, length, **info):
    def keep(make):
        CLIPS[name] = dict(make=make, label=label, length=length, **info)
        return make
    return keep


def perform(rig, name):
    """Pose one clip. If the clip names a goal for the centre of mass, the pelvis moves until the body is in balance."""
    c = CLIPS[name]
    n = int(round(c["length"] * FPS)) + 1
    shift = np.zeros((n, 2))
    for _ in range(6):
        a = Act(rig, np.arange(n) / FPS)
        goal = c["make"](a, shift)
        if goal is None:
            break
        miss = np.nan_to_num(goal - a.centre()[:, :2])
        if np.abs(miss).max() < 1e-3:
            break
        shift = shift + 1.08 * miss
        for free, s in zip(np.isnan(goal).T, shift.T):  # frames without a goal lead over from one side to the other
            if free.any() and not free.all():
                s[free] = np.interp(np.nonzero(free)[0], np.nonzero(~free)[0], s[~free])
                s[:] = gaussian_filter1d(s, 1.5, mode="nearest")
    if c.get("arms", True):
        clear_arms(a, getattr(a, "arms_free", None))
    return a


def meta(a):
    """What a viewer or a check needs to know about a posed clip besides the joints, in metres and frames."""
    out = {}
    if hasattr(a, "speed"):
        out["speed"] = a.speed
    if hasattr(a, "seat"):
        out["seat"] = a.seat
    if hasattr(a, "box"):
        out.update(box=a.box, held=a.held)
    if hasattr(a, "ball"):
        out.update(ball=a.ball, radius=BALL, free=a.free, gone=a.gone)
    if hasattr(a, "air"):
        out["air"] = a.air
    return out


class Size:
    """Lengths of one mannequin that the clips share (metres)."""

    def __init__(self, rig):
        J, self.k = rig.sk.J, rig.sk.dim["height"] / 1.78
        self.leg = np.linalg.norm(J["knee"] - J["hip"]) + np.linalg.norm(J["ankle"] - J["knee"])
        self.arm = rig.sk.dim["upper_arm"] + rig.sk.dim["forearm"]
        self.stand = 0.5 * (J["hip"][0] + J["ankle"][0])  # ankles under the hips, a little apart
        self.mid = J["ankle"][1] - 0.045 * self.k  # middle of the foot
        z = rig.V[:, 2] / rig.V[:, 2].max()
        low = np.intersect1d(rig.group("Hips", "Spine", "LeftUpLeg*"), np.nonzero((z > 0.40) & (z < 0.58))[0])
        self.hang = max(0.05, (rig.V[low, 0].max() + 0.045 * self.k - J["shoulder"][0]) / (0.97 * self.arm))  # arms clear the hips


def size(a):
    if not hasattr(a.rig, "_size"):
        s = a.rig._size = Size(a.rig)
        for _ in range(4):  # let the arms hang so that the hands just clear the thighs
            b = Act(a.rig, [0.0])
            b.root((0, 0, -STAND * s.k))
            stand_feet(b)
            relax(b, "Left")
            g = arm_and_body(a.rig, "Left").gaps(b, slice(0, 1))[0][0]
            s.hang += (0.010 - g) / (0.97 * s.arm)
    return a.rig._size


def vec(a, x, y, z):
    return np.stack([np.broadcast_to(np.asarray(v, float), (a.n,)) for v in (x, y, z)], axis=1)


def keys(a, *pairs, loop=None, soft=0.05):
    return curve(a.t, pairs, loop, soft)


def mix(p, q, w):
    return p + (q - p) * w


def relax(a, side, swing=0, bend=12, out=0, curl=0.22, roll=8, up=0, frame="down", flex=4):
    """Arm hanging beside the body; swing: + = forward, bend: elbow, in degrees."""
    s, b, h = np.radians(swing), np.radians(np.asarray(swing, float) + bend), size(a).hang + np.asarray(out, float)
    a.arm(side, vec(a, 1.25 * h, -np.sin(s), -np.cos(s)), vec(a, 0.7 * h, -np.sin(b), -np.cos(b)), roll=roll, flex=flex, frame=frame, up=up)
    a.fingers(side, curl, thumb=0.10, across=0.12)


def stand_feet(a, yaw=5, wide=1.0, **kw):
    s = size(a)
    for side in SIDES:
        a.foot(side, (s.stand * wide, a.sk.J["ankle"][1]), yaw=yaw, **kw)


# --- standing and walking -----------------------------------------------------------------------------------

@clip("Diam", "Diam bernapas", 4.0)
def idle(a, shift):
    s, w = size(a), 2 * np.pi * a.t / 4
    air = 0.5 - 0.5 * np.cos(w)
    a.root(vec(a, 0.008 * s.k * np.sin(w), shift[:, 1], -STAND * s.k), side=0.5 * np.sin(w))
    a.trunk(bend=1.0 - 1.6 * air, side=-0.7 * np.sin(w))
    a.look(vec(a, 0.10 * np.sin(w), -1, -0.04 + 0.03 * air))
    stand_feet(a)
    for side in SIDES:
        relax(a, side, swing=-1 + 1.2 * air, bend=12 + 2 * air, up=2.0 * air, curl=0.22 + 0.03 * air)
    return vec(a, np.nan, s.mid, 0)[:, :2]


def gait(a, stride, stance, under, pitch, toes, lift, wide, yaw):
    """
    Feet of a walk or run in place: the floor moves back under the body at stride / cycle.
    Phase 0 = this foot touches down; under: phase at which it passes below the hip.
    """
    T = a.t[-1]
    y0 = a.sk.J["hip"][1]
    for side, off in zip(SIDES, (0.0, 0.5)):
        p = np.mod(a.t / T + off, 1.0)
        first, last = -stride * under, stride * (stance - under)
        u = np.clip((p - stance) / (1 - stance), 0, 1)
        m = (1 - stance) * stride  # leave and meet the floor at its own speed
        back = (2 * u ** 3 - 3 * u ** 2 + 1) * last + (u ** 3 - 2 * u ** 2 + u) * m + (3 * u ** 2 - 2 * u ** 3) * first + (u ** 3 - u ** 2) * m
        y = np.where(p <= stance, stride * (p - under), back)
        c = lambda k: curve(p, k, 1.0, 0.012)
        up = np.where(p <= stance, 0, np.maximum(c(lift), 0)) * size(a).k
        a.foot(side, vec(a, wide, y0 + y, 0)[:, :2], pitch=c(pitch), toes=c(toes), lift=up, yaw=yaw)


def soft_max(e, width):
    """max(e, 0) with a rounded corner."""
    return 0.5 * (e + np.sqrt(e * e + width * width))


def lower(a, ratio=0.997):
    """How far the pelvis has to come down in every frame so that both legs reach their feet; < 0: room to spare (metres)."""
    down = np.full(a.n, -np.inf)
    for q in SIDES:
        r = a.wide(a.goal[q + "Foot"]) - a.own(q, q + "UpLeg")[1]
        flat = (r[:, :2] ** 2).sum(1)
        down = np.maximum(down, -r[:, 2] - np.sqrt(np.maximum((ratio * size(a).leg) ** 2 - flat, 0)))
    return down


def highest(a, pose, ratio=0.9985):
    """Raise the pelvis as far as the legs allow. pose(z) sets the body with the pelvis z metres above rest."""
    lo, hi = -0.25, 0.10
    for _ in range(12):
        z = 0.5 * (lo + hi)
        pose(z)
        far = max(np.linalg.norm(a.own(q, q + "Foot")[1] - a.own(q, q + "UpLeg")[1], axis=1).max() for q in SIDES)
        lo, hi = (z, hi) if far < ratio * size(a).leg else (lo, z)
    pose(lo)


@clip("Jalan", "Jalan di tempat", 32 / 30, floor=True)
def walk(a, shift):
    s = size(a)
    stride, w = 1.65 * s.leg, 2 * np.pi * a.t / a.t[-1]
    a.speed = stride / a.t[-1]

    def body(z):
        a.root(vec(a, 0.020 * s.k * np.sin(w - 0.3), 0, z - 0.020 * s.k * np.cos(2 * w - 0.6)), bend=2, side=-3.0 * np.sin(w - 0.1), twist=-5 * np.cos(w))
        gait(a, stride, 0.62, 0.225,
             pitch=((0, -21), (0.05, -9), (0.10, 0), (0.32, 0), (0.42, 9), (0.50, 24), (0.57, 45), (0.62, 58), (0.68, 62), (0.76, 42), (0.84, 10), (0.92, -15), (0.97, -21)),
             toes=((0, -8), (0.06, 0), (0.32, 0), (0.42, 9), (0.50, 24), (0.57, 38), (0.62, 36), (0.70, 10), (0.80, -4), (0.92, -8)),
             lift=((0.60, 0), (0.62, 0), (0.70, 0.030), (0.80, 0.020), (0.90, 0.022), (0.96, 0.008), (1.0, 0)), wide=0.72 * s.hip_wide, yaw=5)

    s.hip_wide = a.sk.J["hip"][0]
    highest(a, body)
    a.trunk(bend=1.5, side=2.6 * np.sin(w - 0.1), twist=9 * np.cos(w))
    a.look((0, -1, -0.05))
    for side, sign in zip(SIDES, (1, -1)):
        c = sign * np.cos(w - 0.15)  # + = this leg in front, so this arm is behind
        relax(a, side, swing=-3 - 19 * c, bend=24 - 10 * c, out=0.01, curl=0.28, roll=14)


@clip("Lari", "Lari di tempat", 22 / 30, floor=True)
def run(a, shift):
    s, T, stance = size(a), a.t[-1], 0.34
    stride, w = 2.55 * s.leg, 2 * np.pi * a.t / T
    a.speed = stride / T
    s.hip_wide = a.sk.J["hip"][0]
    # Pelvis height: gravity while both feet are off the floor, a spring while one is on it
    contact, air = stance * T, (0.5 - stance) * T
    q = np.mod(a.t, T / 2)
    v = GRAVITY * air / 2
    bounce = np.where(q < contact, -v * contact / np.pi * np.sin(np.pi * q / contact), v * (q - contact) - GRAVITY * (q - contact) ** 2 / 2)

    def body(z):
        a.root(vec(a, 0.012 * s.k * np.sin(w), 0, z + bounce), bend=7, side=-3 * np.sin(w), twist=-7 * np.cos(w + 0.5))
        gait(a, stride, stance, 0.135,
             pitch=((0, -7), (0.05, 0), (0.15, 0), (0.22, 16), (0.29, 42), (0.34, 60), (0.42, 82), (0.52, 95), (0.64, 78), (0.76, 40), (0.87, 4), (0.95, -10)),
             toes=((0, -4), (0.05, 0), (0.15, 0), (0.22, 16), (0.29, 38), (0.34, 36), (0.42, 12), (0.55, 0), (0.87, -4)),
             lift=((0.33, 0), (0.34, 0), (0.42, 0.12), (0.54, 0.211), (0.66, 0.190), (0.78, 0.13), (0.90, 0.055), (0.97, 0.012), (1.0, 0)), wide=0.62 * s.hip_wide, yaw=4)

    highest(a, body, 0.985)
    a.trunk(bend=4, side=2.6 * np.sin(w), twist=14 * np.cos(w + 0.4))
    a.look((0, -1, -0.05))
    for side, sign in zip(SIDES, (1, -1)):
        c = sign * np.cos(w + 0.35)
        up, fore = np.radians(-14 - 36 * c), np.radians(78 - 24 * c)
        a.arm(side, vec(a, 0.16 + 0.05 * c, -np.sin(up), -np.cos(up)), vec(a, 0.02 - 0.16 * (c < 0) * -c, -np.sin(fore), -np.cos(fore)), roll=10)
        a.fingers(side, 0.58, thumb=0.0, across=0.32)


# --- whole-body actions ---------------------------------------------------------------------------------------

@clip("Lompat", "Lompat ke atas", 2.6)
def jump(a, shift):
    s, J, t = size(a), a.sk.J, a.t
    k, fall = s.k, 0.30 * s.k
    yaw, spot, tiptoe = 6, (s.stand, J["ankle"][1]), 50
    b = Act(a.rig, [0.0])
    for side in SIDES:
        b.foot(side, spot, pitch=tiptoe, toes=45, yaw=yaw)
    off, top = 1.0, -lower(b, 0.9985)[0]
    v = np.sqrt(2 * GRAVITY * 0.31 * k)
    push = 2 * (top + fall) / v  # even push from the lowest point to take-off
    land_z = 0.035 * k
    down = off + (v + np.sqrt(v * v + 2 * GRAVITY * (top - land_z))) / GRAVITY
    i0, i1 = int(np.ceil(off * FPS - 1e-9)), int(np.floor(down * FPS))
    hit = GRAVITY * (down - off) - v
    soak = 0.27 * k
    brake = 2 * soak / hit
    low = off - push
    z = np.select([t < low, t < off, t < down, t < down + brake],
                  [-fall * smooth((t - 0.12) / (low - 0.12)), -fall + 0.5 * v / push * (t - low) ** 2, top + v * (t - off) - 0.5 * GRAVITY * (t - off) ** 2,
                   land_z - hit * (t - down) + 0.5 * hit / brake * (t - down) ** 2], land_z - soak + (soak - land_z) * smooth((t - down - brake) / 0.72))
    crouch = keys(a, (0.10, 0), (low, 1), (off - 0.02, 0), (down, 0.10), (down + brake, 0.92), (down + brake + 0.72, 0), soft=0.03)
    pitch = keys(a, (low + 0.4 * push, 0), (off - 0.10, 20), (off, tiptoe), (off + 0.12, 40), (down - 0.08, 27), (down, 24), (down + 0.09, 0), soft=0.012)
    toes = np.where((t > off) & (t < down), 38 * (1 - smooth((t - off) / 0.10)) + np.clip(pitch, 0, 38) * smooth((t - down + 0.10) / 0.10), np.clip(pitch, 0, 45))

    def body(lift):
        a.root(vec(a, 0, shift[:, 1], z + lift), bend=30 * crouch)
        a.trunk(bend=16 * crouch - 4 * smooth((t - off) / 0.1) * smooth((down - t) / 0.1))
        a.look((0, -1, 0.05))
        for side, w in zip(SIDES, (1, 1)):
            a.foot(side, spot, pitch=pitch, toes=toes, yaw=yaw)
            (F, A), H = a.own(side, side + "Foot"), a.own(side, side + "UpLeg")[1]
            rel = A - H
            u = smooth((t - t[i0]) / (t[i1 + 1] - t[i0]))[:, None]
            tuck = np.sin(np.pi * np.clip((t - t[i0]) / (t[i1 + 1] - t[i0]), 0, 1))[:, None]
            air = mix(rel[i0], rel[i1 + 1], u) * (1 - 0.075 * tuck) + tuck * (0, 0.05 * k, 0)
            flying = (t > t[i0]) & (t < t[i1 + 1])
            a.leg(side, np.where(flying[:, None], H + air, A), F, norm(np.stack([0.15 + 0 * t, -1 + 0 * t, 0 * t], 1)), toes)
            back = keys(a, (0.10, 0), (low, -48), (off - 0.12, 40), (off, 118), (off + 0.22, 128), (down, 66), (down + brake, 30), (down + brake + 0.7, 0), soft=0.035)
            bend = keys(a, (0.10, 12), (low, 18), (off - 0.14, 45), (off, 26), (off + 0.2, 20), (down, 34), (down + brake, 40), (down + brake + 0.7, 12), soft=0.035)
            relax(a, side, swing=back, bend=bend, out=0.10 * smooth(np.abs(back) / 60), roll=8, frame="down")

    lift = np.zeros(a.n)
    for _ in range(3):  # in the air it is the centre of mass that follows gravity, not the pelvis
        body(lift)
        c = a.centre()[:, 2]
        T = t[i1 + 1] - t[i0]
        q = np.clip(t - t[i0], 0, T)
        path = c[i0] + ((c[i1 + 1] - c[i0]) / T + GRAVITY * T / 2) * q - GRAVITY * q * q / 2
        lift = lift + np.where((t > t[i0]) & (t < t[i1 + 1]), path - c, 0)
    a.air = i0, i1 + 1
    still = smooth((0.30 - t) / 0.2) + smooth((t - 1.9) / 0.4)
    goal = np.where(t < off - 0.05, s.mid - 0.03 * k * smooth((t - low) / push), np.where(t > down + 0.04, s.mid, np.nan))
    # hold the forward position through the flight
    keep = np.isnan(goal)
    goal[keep] = np.interp(t[keep], t[~keep], goal[~keep])
    return vec(a, np.nan, goal, 0)[:, :2]


@clip("Jongkok", "Jongkok lalu berdiri", 3.6)
def squat(a, shift):
    s, J = size(a), a.sk.J
    d = keys(a, (0.20, 0), (1.45, 1), (1.95, 1), (3.25, 0), soft=0.07)
    deep = J["hip"][2] - J["knee"][2] - 0.01 * s.k  # until the thighs are level
    a.root(vec(a, 0, shift[:, 1], -STAND * s.k - deep * d), bend=30 * d)
    a.trunk(bend=1 + 8 * d)
    a.look(vec(a, 0, -1, -0.05 - 0.1 * d))
    for side in SIDES:
        a.foot(side, (s.stand * 1.18, J["ankle"][1]), yaw=16)
        f = np.radians(88 * d)
        h = size(a).hang
        a.arm(side, vec(a, mix(1.25 * h, 0.10, d), -np.sin(f), -np.cos(f)), vec(a, mix(0.7 * h, -0.02, d), -np.sin(f + 0.21), -np.cos(f + 0.21)),
              roll=8 + 30 * d, flex=4, frame="down", elbow=vec(a, 0.15 + 0.3 * d, np.cos(f), -np.sin(f)))
        a.fingers(side, 0.22 - 0.1 * d, across=0.12)
    return vec(a, np.nan, s.mid, 0)[:, :2]


def seat_height(a):
    return a.sk.J["knee"][2] - 0.075 * size(a).k


@clip("Duduk", "Duduk di kursi lalu berdiri", 5.2, prop="kursi")
def sit(a, shift):
    s, J, k, t = size(a), a.sk.J, size(a).k, a.t
    H = seat_height(a)
    d = keys(a, (0.25, 0), (1.55, 1), (3.25, 1), (4.70, 0), soft=0.07)
    lean = keys(a, (0.25, 0), (0.95, 36), (1.50, 27), (2.05, 0), (2.75, 0), (3.20, 40), (3.75, 34), (4.70, 0), soft=0.07)
    rest = keys(a, (1.55, 0), (2.20, 1), (2.70, 1), (3.15, 0), soft=0.06)
    ankle, i = J["ankle"][1], int(2.4 * FPS)
    back = ankle + 0.33 * k - J["hip"][1]  # the hip joints end up this far behind the ankles
    z1 = H + 0.10 * k - J["hip"][2]
    seat, z0 = a.rig.group("Hips", "LeftUpLeg*", "RightUpLeg*", least=0.6), -STAND * k

    def body():
        path = d + 0.10 * np.sin(np.pi * d)  # back first, then down
        sunk = smooth((d - 0.8) / 0.2)
        a.root(vec(a, 0, shift[:, 1] * (1 - d) + back * path, z0 + (z1 + STAND * k) * d), bend=lean * 0.75 - 8 * sunk * (1 - lean / 40).clip(0))
        a.trunk(bend=1 + lean * 0.35 + 5 * sunk)
        a.look(vec(a, 0, -1, -0.1))
        for side in SIDES:
            a.foot(side, (s.stand * 1.08, ankle), yaw=7)

    for _ in range(3):  # lower the pelvis until it touches the seat
        body()
        P = a.P["Hips"][i]
        z1 += H - 0.012 * k - (P[2] - a.extent(seat, P, (0, 0, -1), i))
    for _ in range(3):  # and let the seat push back in every frame, also while the body leans
        body()
        over = a.rig.skin(*a.joints(), verts=seat)
        z0 = z0 + soft_max(H - 0.003 * k - np.where(over[..., 1] > ankle + 0.10 * k, over[..., 2], 9.0).min(1), 0.002 * k)
    body()
    a.seat = H, ankle + 0.10 * k, 0.46 * k, 0.42 * k  # height, front edge, width, depth
    swing = keys(a, (0.2, -1), (1.0, 34), (1.55, 30), (2.2, 20), (2.7, 20), (3.3, 40), (3.9, 30), (4.8, -1), soft=0.08)
    bend = keys(a, (0.2, 12), (1.0, 22), (1.55, 40), (2.2, 55), (2.7, 55), (3.3, 34), (3.9, 18), (4.8, 12), soft=0.08)
    H3 = np.stack(a.sk.hand_axes, axis=1)
    thigh = a.at(a.rig.group("LeftUpLeg*", "LeftKnee"), i)
    spot = np.array((0.15 * k, ankle + 0.10 * k))  # wrist
    under = thigh[(np.abs(thigh[:, 0] - spot[0]) < 0.05 * k) & (np.abs(thigh[:, 1] - spot[1] + 0.09 * k) < 0.07 * k), 2].max()
    along, palm = unit((-0.10, -1, -0.10)), unit((0, 0.10, -1))
    R = np.stack([along, np.cross(palm, along), palm], axis=1) @ H3.T
    for side in SIDES:
        z = under + 0.06 * k
        for _ in range(2):
            relax(a, side, swing=swing, bend=bend, roll=8 + 50 * rest)
            a.hold(side, rest, np.array((*spot, z)), R, elbow=(0.7, 0.8, -0.4))
            a.fingers(side, 0.22 - 0.12 * rest, across=0.12)
            P = a.P[side + "Hand"][i]
            z += under + (0.001 if a.sk.fingers else 0.004) * k - (P[2] - a.extent(palm_side(a, side), P, (0, 0, -1), i))
    a.arms_free = dict.fromkeys(SIDES, 1 - smooth(rest / 0.6))
    goal = np.where(d < 0.45, s.mid, np.nan)
    return vec(a, np.nan, goal, 0)[:, :2]


def palm_side(a, side):
    """All vertices of one hand, wrist crease included."""
    return a.rig.group(side + "Hand", side + "Wrist", *(f"{side}Hand{f}*" for f in ("Thumb", "Index", "Middle", "Ring", "Pinky")), least=0.6)


def crate(a):
    """Box to lift: width, depth, height (metres) and how far in front its middle stands."""
    k = size(a).k
    return np.array((0.34, 0.26, 0.30)) * k, a.sk.J["toe"][1] - 0.18 * k


def ahead_of(a, box, margin):
    """For every frame: y of the foremost point of trunk and legs at the width and height of a box (centre and size)."""
    rig = a.rig
    if not hasattr(rig, "_front"):
        rig._front = rig.group("Hips", "Spine*", *(s + b for s in SIDES for b in ("UpLeg*", "Knee", "Leg")))[::2]
    X = rig.skin(*a.joints(), verts=rig._front)
    level = (np.abs(X[..., 0] - box[:, None, 0]) < 0.5 * box[:, None, 3] + margin) & (np.abs(X[..., 2] - box[:, None, 2]) < 0.5 * box[:, None, 5] + margin)
    return np.where(level, X[..., 1], 1.0).min(1)


@clip("Ambil_Barang", "Angkat kotak dari lantai", 6.4, prop="kotak")
def pick(a, shift):
    s, J, k, i, low = size(a), a.sk.J, size(a).k, int(3.2 * FPS), int(1.6 * FPS)
    (bw, bd, bh), by = crate(a)
    d = keys(a, (0.2, 0), (1.35, 1), (1.75, 1), (2.95, 0), (3.45, 0), (4.65, 1), (5.05, 1), (6.2, 0), soft=0.07)
    held = keys(a, (1.72, 0), (2.95, 1), (3.45, 1), (4.68, 0), soft=0.07)
    near = keys(a, (0.80, 0), (1.48, 1), (4.92, 1), (5.60, 0), soft=0.05)
    grip = keys(a, (1.25, 1), (1.58, 0), (4.82, 0), (5.15, 1), soft=0.04)  # hands open around the box before they close on it
    top = J["elbow"][2] - 0.06 * k
    # up past the knees first, then in towards the belly
    box = vec(a, 0, by - 0.04 * k * np.sin(np.pi * held) + 0.13 * k * smooth((held - 0.45) / 0.55), 0.5 * bh + (top - 0.5 * bh) * held)
    a.box = np.concatenate([box, np.broadcast_to(np.array((bw, bd, bh)), (a.n, 3))], axis=1)
    H = np.stack(a.sk.hand_axes, axis=1)
    tip = np.radians(mix(48, 10, held))  # fingers point forward and down
    along, palm = vec(a, 0, -np.cos(tip), -np.sin(tip)), np.broadcast_to(np.array((-1.0, 0, 0)), (a.n, 3))
    R = np.einsum("tik,jk->tij", np.stack([along, np.cross(palm, along), palm], axis=-1), H)
    grasp = lambda out: box + vec(a, out + 0.05 * k * grip, 0.07 * k * np.cos(tip), 0.07 * k * np.sin(tip) + 0.02 * k + 0.20 * bh * (1 - held))

    def body(deep):
        a.root(vec(a, 0, shift[:, 1], -STAND * k - deep * d), bend=44 * d)
        a.trunk(bend=1 + 32 * d - 4 * held)

    lo, hi = 0.10 * k, 0.50 * k  # bend the knees until almost straight arms reach the box
    w = grasp(0.5 * bw + 0.02 * k)
    for _ in range(9):
        deep = 0.5 * (lo + hi)
        body(deep)
        a.follow("Left", w - a.socket("Left"))
        lo, hi = (deep, hi) if np.linalg.norm(w - a.socket("Left"), axis=1)[low] > 0.96 * s.arm else (lo, deep)
    r, moving = w - a.socket("Left"), smooth(held / 0.03)
    box[:, 2] += soft_max(-np.sqrt(np.maximum((0.978 * s.arm) ** 2 - (r[:, :2] ** 2).sum(1), 0)) - r[:, 2], 0.012 * k) * moving * smooth((1 - held) / 0.03)
    a.box[:, 2] = box[:, 2]
    for side in SIDES:
        a.foot(side, (s.stand * 1.22, J["ankle"][1]), yaw=14)
    limit = minimum_filter1d(ahead_of(a, a.box, 0.02 * k), 7) - 0.5 * bd - 0.006 * k
    box[:, 1] -= soft_max(box[:, 1] - gaussian_filter1d(limit, 1.5), 0.006 * k) * moving
    a.box[:, 1] = box[:, 1]
    a.look(vec(a, 0, -1, -0.12 - 0.60 * near + 0.30 * held))
    for side, sign in zip(SIDES, (1, -1)):
        out = 0.5 * bw + 0.02 * k
        for _ in range(3):
            relax(a, side, swing=34 * smooth(d / 0.7), bend=12 + 10 * d)
            a.hold(side, near, grasp(out), R, elbow=vec(a, mix(0.95, 0.30, held), mix(0.42, 0.72, held), mix(-0.18, -0.88, held)))
            a.fingers(side, mix(0.22, -0.05, near), thumb=0.05, across=mix(0.12, 0.0, near))
            P = a.P[side + "Hand"][i]
            out += 0.5 * bw - 0.001 * k - (sign * P[0] - a.extent(palm_side(a, side), P, (-sign, 0, 0), i))
    a.arms_free = dict.fromkeys(SIDES, 1 - smooth(near / 0.9))
    a.held = int(np.ceil(1.75 * FPS)), int(4.65 * FPS)
    return vec(a, np.nan, s.mid, 0)[:, :2]


@clip("Push_Up", "Push-up", 2.4, arms=False)
def push_up(a, shift):
    s, J, k, i = size(a), a.sk.J, size(a).k, 0
    down = 0.5 - 0.5 * np.cos(2 * np.pi * a.t / a.t[-1])
    ankles, hips = J["ankle"] * (0, 1, 1), J["hips"]
    axis = J["neck"] * (0, 1, 1) - ankles
    long = np.linalg.norm(J["shoulder"] * (0, 1, 1) - ankles)
    H = np.stack(a.sk.hand_axes, axis=1)
    palm, lifted = 0.03 * k, None
    ball = np.array((0.10 * k, 0.86 * k))
    along = unit((-0.12, -1, 0))
    R = np.stack([along, np.cross((0, 0, -1.0), along), (0, 0, -1.0)], axis=1) @ H.T
    for _ in range(3):
        high = palm + 0.975 * s.arm
        shoulder = mix(high, 0.323 * k, down)
        for q in SIDES:
            a.foot(q, ball, pitch=70, toes=62, ball=True)
        ankle = a.goal["LeftFoot"]
        for _ in range(3):  # a straight line from the ankles to the shoulders; the feet roll with it
            theta = np.arcsin(np.clip((shoulder - ankle[:, 2]) / long, -1, 1))
            beta = 90 - np.degrees(theta)
            for q in SIDES:
                a.foot(q, ball, pitch=beta - 12, toes=np.clip(beta - 12, 0, 62), ball=True)
            ankle = a.goal["LeftFoot"]
        hip = ankle * (0, 1, 1) + 0.9975 * np.einsum("tij,j->ti", turn(X, beta), hips - ankles)
        a.root(hip - hips, bend=beta)
        a.trunk(bend=2)
        a.gaze(bend=-14)
        for q in SIDES:
            a.foot(q, ball, pitch=beta - 12, toes=np.clip(beta - 12, 0, 62), ball=True, knee=np.einsum("tij,j->ti", turn(X, beta), (0.05, -1.0, 0)))
        S = a.own("Left", "LeftArm")[1]
        y = S[0, 1] - 0.035 * k
        for q in SIDES:
            a.arm(q, vec(a, 0.2, -0.95, -0.2), vec(a, 0.05, -1, -0.1))
            a.fingers(q, -0.16, spread=6, thumb=-0.2, across=0)
            a.grab(q, np.array((J["shoulder"][0] + 0.065 * k, y, palm)), R, elbow=(0.75, 0.75, 0.15))
        P = a.P["LeftHand"][i]
        palm = a.extent(palm_side(a, "Left"), P, (0, 0, -1), i)


@clip("Melambai", "Melambaikan tangan", 2.4)
def wave(a, shift):
    s, w = size(a), 2 * np.pi * a.t / a.t[-1]
    beat = np.sin(3 * w)
    a.root(vec(a, -0.012 * s.k, shift[:, 1], -STAND * s.k), side=-1.0)
    a.trunk(bend=1, side=2.5 + 0.8 * np.sin(w), twist=-4)
    a.look(vec(a, -0.05, -1, 0.03), 0.9)
    a.gaze(bend=1, side=-5 + 1.5 * np.sin(w), twist=3)
    stand_feet(a)
    relax(a, "Left", swing=-1, bend=13)
    swing = np.radians(8 + 21 * beat)
    a.arm("Right", vec(a, 0.72, -0.42, -0.52 + 0.06 * beat), vec(a, np.sin(swing), -0.28, np.cos(swing)), roll=18, flex=-6, tilt=-9 * np.sin(3 * w - 0.7))
    a.fingers("Right", -0.06, spread=9, thumb=0, across=0)
    return vec(a, np.nan, s.mid, 0)[:, :2]


@clip("Tepuk_Tangan", "Tepuk tangan", 0.8, arms=False)
def clap(a, shift):
    s, J, k = size(a), a.sk.J, size(a).k
    n = a.n - 1
    p = a.t / a.t[-1]
    gap = curve(p, ((0, 0), (0.06, 0.004), (0.48, 1), (0.93, 0.05)), 1.0, 0.015).clip(0)
    gap[[0, -1]] = 0
    a.root(vec(a, 0, shift[:, 1], -STAND * k - 0.004 * k * np.cos(2 * np.pi * p)))
    a.trunk(bend=2 + 0.8 * np.cos(2 * np.pi * p))
    a.look(vec(a, 0, -1, -0.02))
    stand_feet(a)
    H = np.stack(a.sk.hand_axes, axis=1)
    along, palm = unit((0, -0.62, 0.78)), np.array((-1.0, 0, 0))
    R = np.stack([along, np.cross(palm, along), palm], axis=1) @ H.T
    z, y = J["shoulder"][2] - 0.20 * k, J["shoulder"][1] - 0.27 * k
    for side, sign in zip(SIDES, (1, -1)):
        out = 0.03 * k
        for _ in range(3):
            open_ = turn(along, 14 * gap)
            a.arm(side, vec(a, 0.3, -0.4, -1), vec(a, -0.2, -1, 0.4))
            a.fingers(side, -0.12 + 0.10 * gap, thumb=0.0, across=0.10)
            a.grab(side, vec(a, out + 0.13 * k * gap, y, z - (0.012 * k if sign < 0 else 0)), open_ @ R, elbow=(1.0, 0.6, -0.8))
            P = a.P[side + "Hand"][0]
            out += 0.0005 * k - (sign * P[0] - a.extent(palm_side(a, side), P, (-sign, 0, 0), 0))
    return vec(a, np.nan, s.mid, 0)[:, :2]


@clip("Genggam", "Genggam, tunjuk, jempol", 6.0, arms=False)
def hands(a, shift):
    s, k = size(a), size(a).k
    a.root(vec(a, 0, shift[:, 1], -STAND * k))
    a.trunk(bend=2)
    a.look(vec(a, 0, -1, -0.32))
    stand_feet(a)
    step = lambda *pairs: keys(a, *pairs, loop=6.0, soft=0.045)
    # index, middle, ring, little finger
    curl = np.stack([step((0, 0), (0.4, 0), (0.75, 1), (1.05, 1), (1.4, 0), (t0, 0), (t0 + 0.3, 0.95), (3.0, 0.95), (3.35, 0), (3.95, 0), (4.3, point), (5.55, point2), (5.9, 0))
                     for t0, point, point2 in ((1.6, 0.0, 1.0), (1.9, 1.0, 1.0), (2.2, 1.0, 1.0), (2.5, 1.0, 1.0))], axis=1)
    curl[:, 0] = step((0, 0), (0.4, 0), (0.75, 1), (1.05, 1), (1.4, 0), (1.6, 0), (1.9, 0.95), (3.0, 0.95), (3.35, 0), (4.80, 0), (5.05, 1), (5.55, 1), (5.9, 0))
    across = step((0, 0.05), (0.5, 0.05), (0.85, 1), (1.05, 1), (1.3, 0.05), (2.65, 0.05), (2.95, 0.9), (3.05, 0.9), (3.3, 0.05), (4.0, 0.05), (4.35, 0.95), (4.75, 0.95), (4.95, 0), (5.6, 0), (5.9, 0.05))
    thumb = step((0, 0), (4.8, 0), (5.05, -0.45), (5.5, -0.45), (5.85, 0))
    spread = step((0, 0), (3.35, 0), (3.6, 13), (3.75, 13), (3.95, 0))
    roll = step((0, -62), (3.3, -62), (3.7, 30), (4.0, 25), (4.75, 25), (5.05, -4), (5.55, -4), (5.95, -60))
    flex = step((0, 0), (0.75, 14), (1.4, -8), (1.9, 0), (3.0, 12), (3.4, -10), (4.3, 0), (5.0, 0))
    for side in SIDES:
        a.arm(side, vec(a, 0.16, -0.32, -1), vec(a, 0.03, -1, 0.34), roll=roll, flex=flex)
        a.fingers(side, curl, spread=spread, thumb=thumb, across=across)
    return vec(a, np.nan, s.mid, 0)[:, :2]


# --- sport ------------------------------------------------------------------------------------------------------

def guard(a, shift=(0, 0, 0), twist=0, trunk=0, bend=0, rear_yaw=38, rear_heel=14, front_yaw=8, side=0, tilt=0):
    """Fighting stance: left foot in front, knees soft, fists by the chin. Returns where the fists rest; they move with the chest."""
    s, J, k = size(a), a.sk.J, size(a).k
    a.root((0, 0.01 * k, -0.050 * k), bend=3, twist=-24)
    a.trunk(bend=7, twist=-8)
    G0, P0 = a.G["Spine2"][0].copy(), a.P["Spine2"][0].copy()
    a.root(np.asarray(shift, float) + (0, 0.01 * k, -0.050 * k), bend=3 + tilt, twist=-24 + twist, side=side)
    a.trunk(bend=7 + bend, twist=-8 + trunk)
    a.look((0, -1, -0.06))
    a.front, a.rear = np.array((s.stand * 0.95, -0.33 * k)), np.array((s.stand * 1.05, 0.10 * k))  # balls of the feet
    a.foot("Left", a.front, yaw=front_yaw, ball=True)
    a.foot("Right", a.rear, pitch=rear_heel, yaw=rear_yaw, ball=True)
    chin, rest = J["chin"][2], {}
    for q, flip, p in (("Left", (1, 1, 1), (0.11, -0.41, -0.125)), ("Right", FLIP, (0.125, -0.27, -0.13))):
        w = np.array((p[0] * k, p[1] * k, chin + p[2] * k)) * flip
        rest[q] = (a.P["Spine2"] + np.einsum("tij,j->ti", a.G["Spine2"], G0.T @ (w - P0))) * flip
    return rest


def fists(a):
    for side in SIDES:
        a.fingers(side, 1.0, thumb=0, across=1)


@clip("Pukulan", "Pukulan kiri dan kanan", 2.0, arms=False)
def punch(a, shift):
    s, J, k = size(a), a.sk.J, size(a).k
    jab = keys(a, (0.22, 0), (0.40, 1), (0.46, 1), (0.74, 0), soft=0.022)
    cross = keys(a, (0.72, 0), (0.94, 1), (1.02, 1), (1.42, 0), soft=0.024)
    turnin = keys(a, (0.66, 0), (0.93, 1), (1.04, 1), (1.50, 0), soft=0.035)
    lead = keys(a, (0.16, 0), (0.40, 1), (0.50, 1), (0.74, 0), soft=0.035)
    rest = guard(a, vec(a, 0, -0.045 * k * lead - 0.075 * k * turnin, -0.012 * k * turnin), twist=-7 * lead + 44 * turnin, trunk=-9 * lead + 28 * turnin, bend=2 * turnin,
                 rear_yaw=38 - 34 * turnin, rear_heel=14 + 24 * turnin)
    aim = J["chin"][2] - 0.07 * k
    jaw_l = a.P["Head"] + vec(a, 0.12 * k, -0.285 * k, -0.10 * k)
    guard_l = rest["Left"] * (1 - 0.75 * turnin[:, None]) + jaw_l * (0.75 * turnin[:, None])
    for side, m, y in (("Left", jab, guard_l), ("Right", cross, rest["Right"])):
        for _ in range(3):  # the shoulder follows the fist, so aim again from where it ends up
            S = a.socket(side)
            ahead = S[:, 1] - np.sqrt(np.maximum((0.982 * s.arm) ** 2 - (0.015 * k - S[:, 0]) ** 2 - (aim - S[:, 2]) ** 2, 0))
            w = y + m[:, None] * (vec(a, 0.015 * k, ahead, aim) - y)
            a.grab(side, w, elbow=vec(a, 0.72 + 0.16 * m, 0.30, -0.95 + 0.40 * m), roll=8 + 66 * m, flex=0, forward=12 * m, up=5 * m)
    fists(a)


@clip("Tendangan", "Tendangan depan", 2.6)
def kick(a, shift):
    s, J, k = size(a), a.sk.J, size(a).k
    peel = keys(a, (0.27, 0), (0.51, 1), (1.51, 1), (1.87, 0), soft=0.03)  # the heel comes up first and goes down last
    lift = keys(a, (0.49, 0), (0.79, 1), (1.27, 1), (1.65, 0), soft=0.03)  # off the floor
    out = keys(a, (0.77, 0), (0.97, 1), (1.04, 1), (1.25, 0), soft=0.022)  # leg stretched
    lean = keys(a, (0.45, 0), (0.93, 1), (1.09, 1), (1.67, 0), soft=0.05)
    raised = keys(a, (0.45, 0), (0.79, 1), (1.23, 1), (1.67, 0), soft=0.03)
    rest = guard(a, vec(a, shift[:, 0], shift[:, 1], 0.020 * k * lean), twist=30 * lean, trunk=-12 * lean, tilt=-13 * lean, bend=-9 * lean, front_yaw=8 + 16 * lean,
                 rear_heel=14 + 34 * peel, rear_yaw=38 - 24 * peel)
    F1, P1 = (q.copy() for q in a.own("Right", "RightFoot"))
    bent = a.toe_bend["Right"].copy()
    thigh = np.radians(mix(30, 86, raised) + 6 * out)
    knee = mix(mix(70, 112, raised), 7, out)
    a.leg_free("Right", vec(a, 0.00 - 0.04 * out, -np.sin(thigh), -np.cos(thigh)), knee, foot=mix(12, -8, out), knee=(-0.05, -1, 0.2))
    a.toes("Right", 18 * out)
    a.swing("Right", 1 - lift, P1, F1, knee=(0.0, -1, 0.2), toes=bent, arc=0.055 * k)
    for side in SIDES:
        a.grab(side, rest[side] + vec(a, 0.02 * k * lean, 0, -0.04 * k * lean - (0.08 * k * out if side == "Right" else 0)), elbow=(0.8, 0.25, -1.0), roll=8)
    fists(a)
    ready = guard_centre(a)
    w = keys(a, (0.17, 0), (0.49, 1), (1.43, 1), (1.95, 0), soft=0.05)
    return np.stack([mix(ready[0], a.front[0], w), mix(ready[1], a.front[1] + 0.07 * k, w)], axis=1)


def guard_centre(a):
    """Where the centre of mass is in the resting guard: a little in front of the middle between the feet."""
    k = size(a).k
    return np.array((0.0, 0.5 * (a.front[1] + a.rear[1]) + 0.035 * k))


@clip("Lempar", "Melempar bola", 2.8, prop="bola")
def throw(a, shift):
    s, J, k, t = size(a), a.sk.J, size(a).k, a.t
    wind = keys(a, (0.20, 0), (0.95, 1), (1.12, 1), (1.32, 0), soft=0.05)
    go = keys(a, (1.02, 0), (1.36, 1), (1.62, 1), (2.60, 0), soft=0.045)
    drop = keys(a, (1.30, 0), (1.62, 1), (1.80, 1), (2.65, 0), soft=0.05)
    a.root(vec(a, shift[:, 0], shift[:, 1], -0.040 * k - 0.02 * k * go), bend=2 - 3 * wind + 9 * drop, twist=-12 - 30 * wind + 34 * go, side=0)
    a.trunk(bend=3 - 9 * wind + 22 * drop, twist=-24 * wind + 22 * go + 6 * drop, side=-7 * go)
    a.look((0, -1, 0.02))
    a.front, a.rear = np.array((s.stand * 0.95, -0.40 * k)), np.array((s.stand * 1.05, 0.08 * k))
    a.foot("Left", a.front, yaw=6, ball=True)
    a.foot("Right", a.rear, pitch=6 + 40 * go, yaw=40 - 32 * go, ball=True)
    rows = [(0.15, (0.30, -0.12, -1.0), (-0.12, -1.0, 0.30)), (0.55, (0.80, 0.30, -0.80), (0.35, -0.55, 0.10)), (0.95, (1.0, 0.38, -0.02), (0.22, 0.12, 1.0)),
            (1.10, (1.0, 0.18, 0.08), (0.12, 0.62, 0.72)), (1.22, (0.86, -0.42, 0.30), (0.10, 0.05, 1.0)), (1.33, (0.55, -0.85, 0.34), (0.08, -0.85, 0.62)),
            (1.46, (0.20, -1.0, -0.12), (-0.12, -1.0, -0.42)), (1.66, (0.02, -0.92, -0.62), (-0.34, -0.90, -0.62)), (1.95, (0.12, -0.55, -1.0), (-0.20, -0.95, -0.35)),
            (2.60, (0.30, -0.12, -1.0), (-0.12, -1.0, 0.30))]
    up, fore = (norm(curve(t, [(r[0], np.asarray(r[j]) / np.linalg.norm(r[j])) for r in rows], None, 0.022)) for j in (1, 2))
    roll = keys(a, (0.15, 20), (0.95, 45), (1.22, 40), (1.36, 62), (1.70, 40), (2.60, 20), soft=0.04)
    flex = keys(a, (0.6, 0), (1.10, -34), (1.24, -14), (1.38, 2), (1.58, 24), (1.75, 18), (2.4, 0), soft=0.025)
    a.arm("Right", up, fore, roll=roll, flex=flex)
    if not hasattr(a.rig, "_ball"):
        a.rig._ball = hold_ball(Act(a.rig, [0.0]), BALL)
    centre, curl, across = a.rig._ball
    G, P = a.own("Right", "RightHand")
    a.ball = (P + G @ centre) * FLIP
    f = int(1.15 * FPS) + 1 + np.linalg.norm(np.diff(a.ball, axis=0), axis=1)[int(1.15 * FPS):int(1.50 * FPS)].argmax()
    v, u = (a.ball[f] - a.ball[f - 1]) * FPS, (a.t - a.t[f])[:, None]  # it leaves the hand at top speed and flies on by itself
    fly = a.ball[f] + v * u - 0.5 * GRAVITY * u ** 2 * Z
    gone, back = int(np.nonzero((u[:, 0] > 0) & (fly[:, 2] < BALL))[0][0]), int(2.65 * FPS)  # down on the floor, far away; a new ball for the next throw
    held = np.arange(a.n)[:, None]
    a.ball = np.where((held > f) & (held < back), fly, a.ball)
    a.gone = gone, back
    hold = keys(a, (t[f] - 0.055, 1), (t[f] + 0.025, 0), (2.10, 0), (2.60, 1), soft=0.012)[:, None]
    a.fingers("Right", mix(np.full(4, 0.05), curl, hold), thumb=0, across=mix(0.05, across, hold[:, 0]), spread=5 * (1 - hold[:, 0]))
    a.free = f
    rows = [(0.15, (0.30, -0.15, -1.0), (-0.20, -1.0, 0.22)), (0.95, (0.45, -1.0, 0.02), (0.10, -1.0, 0.10)), (1.12, (0.48, -1.0, 0.0), (0.05, -1.0, 0.12)),
            (1.38, (0.52, 0.10, -1.0), (0.0, -1.0, 0.30)), (1.70, (0.55, 0.35, -1.0), (0.10, -1.0, 0.05)), (2.60, (0.30, -0.15, -1.0), (-0.20, -1.0, 0.22))]
    up, fore = (norm(curve(t, [(r[0], np.asarray(r[j]) / np.linalg.norm(r[j])) for r in rows], None, 0.04)) for j in (1, 2))
    a.arm("Left", up, fore, roll=25)
    a.fingers("Left", 0.25, across=0.12)
    y = 0.5 * (a.front[1] + a.rear[1]) + 0.035 * k
    return np.stack([keys(a, (0.2, 0), (0.95, -0.030 * k), (1.36, 0.030 * k), (1.7, 0.030 * k), (2.6, 0), soft=0.06),
                     y + keys(a, (0.2, 0), (0.95, 0.11 * k), (1.10, 0.09 * k), (1.38, -0.12 * k), (1.70, -0.13 * k), (2.6, 0), soft=0.06)], axis=1)


# --- one joint after the other --------------------------------------------------------------------------------------

def sway(theta, turnout):
    """Straight arm lifted sideways by theta degrees: upper arm, forearm and where the elbow points (own side)."""
    q, f = np.radians(theta), np.radians(turnout)
    o = 0 * q
    d = np.stack([np.sin(q), o, -np.cos(q)], 1)
    e = np.stack([-np.sin(f) * np.cos(q), np.cos(f), -np.sin(f) * np.sin(q)], 1)
    return d, d - 0.14 * e, e


def reachup(theta, out=0.10):
    """Straight arm lifted forward (+) or back (-) by theta degrees; smoothly unwinds overhead so humerus never corkscrews."""
    th = np.asarray(theta, float)
    q = np.radians(th)
    o = 0 * q
    d = norm(np.stack([out + o, -np.sin(q), -np.cos(q)], 1))
    e0 = norm(np.stack([0.35 * smooth(q / 1.5), np.cos(q), -np.sin(q)], 1))
    e1 = norm(np.stack([0.85 + o, 0.45 + o, -0.10 + o], 1))
    u = smooth((th - 70.0) / 95.0)[:, None]
    e = norm(e0 * (1 - u) + e1 * u)
    return d, d - 0.14 * e, e


@clip("Uji_Kepala", "Uji kepala dan bahu", 9.6)
def test_head(a, shift):
    s = size(a)
    a.root(vec(a, 0, shift[:, 1], -STAND * s.k))
    a.trunk(bend=1)
    stand_feet(a)
    a.gaze(bend=keys(a, (0.3, 0), (1.0, 45), (1.15, 45), (2.0, -40), (2.15, -40), (2.7, 0), soft=0.05),
           side=keys(a, (2.8, 0), (3.4, 35), (3.55, 35), (4.4, -35), (4.55, -35), (5.1, 0), soft=0.05),
           twist=keys(a, (5.2, 0), (5.85, 70), (6.0, 70), (7.0, -70), (7.15, -70), (7.75, 0), soft=0.05))
    up = keys(a, (7.75, 0), (8.15, 20), (8.3, 20), (8.6, 0), soft=0.04)
    fwd = keys(a, (8.55, 0), (8.85, 18), (8.95, 18), (9.25, -14), (9.33, -14), (9.55, 0), soft=0.03)
    for side in SIDES:
        relax(a, side)
        a.shoulder(side, up, fwd)
        d, e = np.array((1.25 * s.hang, 0, -1)), np.array((0.7 * s.hang, -0.2, -1))
        a.arm(side, d, e, roll=8, flex=4, frame="down", up=up, forward=fwd)
    return vec(a, np.nan, s.mid, 0)[:, :2]


@clip("Uji_Lengan", "Uji lengan dan siku", 12.8)
def test_arms(a, shift):
    s = size(a)
    a.root(vec(a, 0, shift[:, 1], -STAND * s.k))
    out = keys(a, (0.3, 0), (1.6, 1), (1.85, 1), (3.1, 0), soft=0.06)
    fwd = keys(a, (3.2, 0), (4.5, 172), (4.7, 172), (5.9, 0), (6.45, -45), (6.6, -45), (7.15, 0), soft=0.06)
    curl = keys(a, (7.2, 0), (7.95, 1), (8.1, 1), (8.8, 0), soft=0.05)
    post = keys(a, (8.85, 0), (9.6, 1), (11.85, 1), (12.6, 0), soft=0.06)
    turned = keys(a, (9.6, 0), (10.2, 90), (10.35, 90), (11.15, -62), (11.3, -62), (11.85, 0), soft=0.05)
    a.trunk(bend=1 - 5 * smooth(fwd / 170) - 3 * out)
    a.look((0, -1, -0.02))
    stand_feet(a)
    hang = np.degrees(np.arctan(1.25 * s.hang))
    for side in SIDES:
        d1, e1, q1 = sway(hang + (172 - hang) * out, 45 * out)
        d2, e2, q2 = reachup(fwd, out=max(1.25 * s.hang, 0.14))
        w = smooth(np.abs(fwd) / 25)[:, None]
        d, q = norm(d1 + (d2 - d1) * w), norm(q1 + (q2 - q1) * w)
        b = np.radians(8 + 122 * curl)[:, None]
        e = np.cos(b) * d - np.sin(b) * norm(q - d * (q * d).sum(1, keepdims=True))
        # goal post: upper arm level, forearm forward, then up and down
        lift = np.radians(hang + (90 - hang) * post)
        r = np.radians(turned)
        up = np.stack([np.sin(lift), 0 * lift, -np.cos(lift)], 1)
        ahead = np.stack([0 * r, -np.cos(r), np.sin(r)], 1)
        p = np.radians(8 + 82 * post + 122 * curl)[:, None]
        m = (post > 1e-6)[:, None]
        d, e = np.where(m, up, d), np.where(m, np.cos(p) * up + np.sin(p) * ahead, e)
        a.arm(side, d, e, roll=8 - 78 * curl - 8 * post, flex=4 * (1 - post), frame="chest", elbow=q)
        a.fingers(side, 0.18 - 0.10 * np.maximum(out, smooth(fwd / 90)) + 0.55 * curl, across=0.12 + 0.12 * curl)
    return vec(a, np.nan, s.mid, 0)[:, :2]


@clip("Uji_Tangan", "Uji pergelangan dan jari", 10.4, arms=False)
def test_hands(a, shift):
    s, k = size(a), size(a).k
    a.root(vec(a, 0, shift[:, 1], -STAND * k))
    a.trunk(bend=2)
    a.look(vec(a, 0, -1, -0.32))
    stand_feet(a)
    step = lambda *pairs: keys(a, *pairs, loop=10.4, soft=0.045)
    roll = step((0, 0), (0.3, 0), (0.95, 80), (1.1, 80), (2.0, -80), (2.15, -80), (2.7, 0), (10.3, 0))
    flex = step((0, 0), (2.7, 0), (3.2, 62), (3.35, 62), (4.05, -58), (4.2, -58), (4.65, 0), (10.3, 0))
    tilt = step((0, 0), (4.65, 0), (5.1, 20), (5.25, 20), (5.8, -28), (5.95, -28), (6.4, 0), (10.3, 0))
    spread = step((0, 0), (6.4, 0), (6.8, 14), (6.95, 14), (7.25, 0), (10.3, 0))
    each = np.stack([step((0, 0.05), (7.25, 0.05), (7.35 + 0.22 * i, 0.05), (7.75 + 0.22 * i, 1), (8.75 + 0.14 * i, 1), (9.15 + 0.14 * i, 0.05), (10.3, 0.05)) for i in (3, 2, 1, 0)], axis=1)
    across = step((0, 0.10), (8.2, 0.10), (8.6, 1), (8.75, 1), (9.05, 0.10), (10.3, 0.10))
    for side in SIDES:
        a.arm(side, vec(a, 0.16, -0.32, -1), vec(a, 0.05, -1, 0.05), roll=roll, flex=flex, tilt=tilt)
        a.fingers(side, each, spread=spread, thumb=0.05 * (1 - across), across=across)
    return vec(a, np.nan, s.mid, 0)[:, :2]


@clip("Uji_Badan", "Uji badan", 10.4)
def test_trunk(a, shift):
    s, k = size(a), size(a).k
    fold = keys(a, (0.3, 0), (1.5, 1), (1.75, 1), (2.8, 0), soft=0.06)
    arch = keys(a, (2.85, 0), (3.6, 1), (3.8, 1), (4.5, 0), soft=0.06)
    side = keys(a, (4.55, 0), (5.3, 1), (5.45, 1), (6.55, -1), (6.7, -1), (7.4, 0), soft=0.06)
    twist = keys(a, (7.45, 0), (8.2, 1), (8.35, 1), (9.4, -1), (9.55, -1), (10.2, 0), soft=0.06)
    z = -STAND * k
    for _ in range(2):
        a.root(vec(a, 0, shift[:, 1], z), bend=42 * fold - 6 * arch, side=3 * side, twist=8 * twist)
        a.trunk(bend=1 + 40 * fold - 22 * arch, side=20 * side, twist=36 * twist)
        a.gaze(bend=16 * fold - 14 * arch, side=4 * side, twist=16 * twist)
        stand_feet(a, wide=1.15, yaw=7)
        z = z - soft_max(lower(a), 0.004 * k)
    for q, sign in zip(SIDES, (1, -1)):
        lean = sign * side  # + = the trunk leans to this side
        relax(a, q, swing=4 * fold - 4 * arch, bend=12, out=0.06 * twist ** 2 + 0.30 * smooth(-lean) + 0.04 * smooth(lean), frame="down")
    return vec(a, np.nan, s.mid, 0)[:, :2]


@clip("Uji_Kaki", "Uji pinggul, lutut, dan pergelangan kaki", 17.0)
def test_legs(a, shift):
    s, J, k = size(a), a.sk.J, size(a).k
    rows = ((0.75, "front"), (2.15, "side"), (3.55, "back"), (4.95, "heel"))
    span = 7.0  # the left leg first, then the same with the right one
    lifted, peel, angle, over = {}, {}, {}, 0
    for side, t0 in zip(SIDES, (0.1, 0.1 + span)):
        angle[side] = {n: keys(a, (t0 + b, 0), (t0 + b + 0.55, 1), (t0 + b + 0.80, 1), (t0 + b + 1.38, 0), soft=0.045) for b, n in rows}
        peel[side] = keys(a, (t0 + 0.22, 0), (t0 + 0.56, 1), (t0 + 6.36, 1), (t0 + 6.80, 0), soft=0.04)  # heel up first, down last
        lifted[side] = keys(a, (t0 + 0.50, 0), (t0 + 0.86, 1), (t0 + 6.14, 1), (t0 + 6.46, 0), soft=0.03)
        over = over + (1 if side == "Right" else -1) * keys(a, (t0 + 0.05, 0), (t0 + 0.50, 1), (t0 + 6.46, 1), (t0 + 6.95, 0), soft=0.05)  # weight on the other foot
    tip = keys(a, (14.30, 0), (14.72, 1), (14.88, 1), (15.28, 0), soft=0.035)
    rock = keys(a, (15.70, 0), (16.02, 1), (16.14, 1), (16.46, 0), soft=0.035)
    fore = keys(a, (14.06, 0), (14.42, 1), (15.14, 1), (15.48, 0), soft=0.05)
    aft = keys(a, (15.42, 0), (15.80, 1), (16.36, 1), (16.72, 0), soft=0.05)
    q = lambda n: angle["Left"][n] + angle["Right"][n]
    tilt = angle["Left"]["side"] - angle["Right"]["side"]
    rise = np.zeros(a.n)
    mask = smooth((a.t - 13.95) / 0.25) * smooth((15.65 - a.t) / 0.25)
    for _ in range(4):
        a.root(vec(a, shift[:, 0], shift[:, 1], -0.006 * k - 0.008 * k * np.abs(over) + rise), bend=-10 * q("front") + 9 * q("back") + 2 * q("heel") + 5 * rock, side=-7 * tilt)
        a.trunk(bend=1 + 8 * q("front") + 3 * q("back") + 12 * rock, side=4 * tilt)
        a.look((0, -1, -0.04))
        for side in SIDES:
            a.foot(side, (s.stand, J["ankle"][1]), pitch=42 * tip - 17 * rock + 30 * peel[side], yaw=4)
            F0, A0 = (v.copy() for v in a.own(side, side + "Foot"))
            bent, up, p = a.toe_bend[side].copy(), lifted[side], angle[side]
            some = 1 - p["front"] - p["side"] - p["back"] - p["heel"]  # between two moves
            fwd, out = np.radians(18 * some + 108 * p["front"] - 24 * p["back"] + 3 * p["heel"]), np.radians(2 + 1.5 * some + 40 * p["side"])
            thigh = np.stack([np.sin(out), -np.sin(fwd) * np.cos(out), -np.cos(fwd) * np.cos(out)], 1)
            bend = 48 * some + 110 * p["front"] + 8 * p["side"] + 24 * p["back"] + 108 * p["heel"]
            a.leg_free(side, thigh, bend, foot=-18 * some - 4 * p["side"] - 12 * p["back"] + 16 * p["heel"], knee=np.stack([0.06 + 0 * out, -np.cos(fwd), np.sin(fwd)], 1))
            a.swing(side, 1 - up, A0, F0, knee=(0.10, -1, 0), toes=bent, arc=0.02 * k)
        # on tiptoe the legs stay as straight as they are while standing
        leg = np.linalg.norm(a.own("Left", "LeftFoot")[1] - a.own("Left", "LeftUpLeg")[1], axis=1)
        rise = rise - lower(a, leg[0] / s.leg) * mask
        for side, sign in zip(SIDES, (1, -1)):
            relax(a, side, bend=14, out=0.08 * np.abs(over) + 0.50 * (sign * tilt).clip(0) + 0.10 * np.abs(tilt) + 0.05 * tip, swing=20 * aft + 4 * tip)
    y = mix(mix(s.mid, J["ball"][1] + 0.002 * k, fore), J["heel"][1] - 0.022 * k, aft)
    return np.stack([s.stand * over, y], axis=1)
