"""
Skeleton of the mannequins: joint positions, bone tree and anatomical axes (numpy only, no bpy).

Joints come from the measured reference body (reference_<gender>.npz). Finger bones use the segment lengths of
Buchholz et al. 1992 as shares of hand length, because the reference rig hinges the fingers at the web, 2 cm too far out.

Coordinates: metres, x = the body's left, y = back, z = up; feet on z = 0; the body faces -Y.
Rest pose: arms 41 degrees from the body, elbows bent 8 degrees, palms facing the body, feet slightly apart.
"""

import json
import os

import numpy as np

from field import unit

HERE = os.path.dirname(os.path.abspath(__file__))
GENDERS = ("pria", "wanita")
STYLES = ("stick", "polos", "semi")
SLIM, SLIM_HAND = 0.60, 0.80  # the stick figure keeps every measured length; trunk and neck, hands and feet get this share of their width
FINGERS = ("Index", "Middle", "Ring", "Pinky")
PROXIMAL = {"Index": 0.245, "Middle": 0.266, "Ring": 0.244, "Pinky": 0.204}  # proximal phalanx / hand length
X, FRONT, UP = np.array((1.0, 0, 0)), np.array((0, -1.0, 0)), np.array((0, 0, 1.0))
FLIP = np.array((-1.0, 1.0, 1.0))


def survey(gender):
    """Survey averages in metres (ANSUR II, see measurements.json)."""
    with open(os.path.join(HERE, "measurements.json"), encoding="utf8") as f:
        return {k: v[gender] / 1000 for k, v in json.load(f)["ukuran"].items()}


def tubes(gender):
    """Arm and leg radii of the Dan Cooper-style figurine: ANSUR II forearm and calf equivalents."""
    m = survey(gender)
    return 0.96 * m["forearmcircumferenceflexed"] / (2 * np.pi), m["calfcircumference"] / (2 * np.pi)


def hand_stub(gender):
    """Length of the plain rounded fingerless hand stub (Dan Cooper style), from ANSUR II palm length."""
    return 1.14 * survey(gender)["palmlength"]


def rot(axis, angle):
    """Rotation matrix about a unit axis (right-hand rule)."""
    x, y, z = unit(axis)
    c, s = np.cos(angle), np.sin(angle)
    return np.array(((c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s),
                     (y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s),
                     (z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c))))


def frame(top, along):
    """Limb frame: maps the body axes X, FRONT, DOWN to the limb's outer side, front (thumb) side and direction."""
    a = unit(along)
    u = unit(np.asarray(top) - a * (np.asarray(top) @ a))
    return np.stack([u, -np.cross(a, u), -a], axis=1)


class Skeleton:
    """
    J:     joint name -> rest position (left side and centre line)
    bones: ordered list of (name, parent, head, tail)
    axes:  bone name -> 3x3, columns = (flexion axis, bone direction, third axis) in the rest pose.
           A positive turn about the flexion axis is the natural bend of that joint.
    """

    def __init__(self, gender, style="polos"):
        ref = np.load(os.path.join(HERE, f"reference_{gender}.npz"))
        R = dict(zip(ref["joints"].tolist(), ref["J"]))
        self.gender, self.style, self.fingers = gender, style, style != "stick"
        V, part = ref["V"], ref["part"]
        J = {k: R[k] for k in ("clavicle", "shoulder", "elbow", "wrist", "hip", "knee", "ankle", "neck", "head", "chin")}
        height = V[:, 2].max()

        # Spine: joint heights from the reference, depth 36 % of the trunk in front of the back skin (vertebral bodies)
        front, back = self._midline(V)
        depth = lambda z: 0.64 * np.interp(z, *back) + 0.36 * np.interp(z, *front)
        for name, z in (("hips", R["pelvis"][2]), ("spine", R["spine4"][2]), ("spine1", R["spine2"][2]), ("spine2", R["spine1"][2])):
            J[name] = np.array((0, depth(z), z))
        if style == "stick":  # neck and ball stand straight on the middle of the chest
            z = J["spine2"][2]
            for name in ("neck", "head"):
                J[name] = np.array((0, 0.5 * (np.interp(z, *front) + np.interp(z, *back)), J[name][2]))
        J["top"] = np.array((0, J["head"][1], height))

        # Arm frames: u = outer/top side, v = front (thumb side), a = along the limb
        hinge = unit(R["hinge"] - R["elbow"])
        self.arm_frame = frame(-hinge, J["elbow"] - J["shoulder"])
        self.fore_frame = frame(-hinge, J["wrist"] - J["elbow"])

        # Hand: a = along, v = towards the thumb, n = palm side
        tips = {f: np.array([R[f"f{i}{k}"] for k in (1, 2, 3, 4)]) for i, f in enumerate(("Thumb",) + FINGERS, 1)}
        a = unit(tips["Middle"][0] - J["wrist"])
        n = np.cross(tips["Index"][0] - tips["Pinky"][0], a)
        n = unit(n - a * (n @ a))
        n = n if n @ hinge > 0 else -n
        v = np.cross(n, a)
        self.hand_axes = a, v, n
        size = np.linalg.norm(tips["Middle"][0] - J["wrist"]) + np.linalg.norm(np.diff(tips["Middle"], axis=0), axis=1).sum()
        J["hand_end"] = J["wrist"] + 0.48 * size * a
        self.finger_dirs = {}
        for f in FINGERS:
            P = tips[f].copy()
            P[0] = P[1] - unit(P[1] - P[0]) * PROXIMAL[f] * size
            for k in range(4):
                J[f + str(k + 1)] = P[k]
            dirs = [unit(q) for q in np.diff(P, axis=0)]
            self.finger_dirs[f] = dirs, unit(np.cross(unit(P[3] - P[0]), n))
        P = tips["Thumb"].copy()
        P[0] = J["wrist"] + size * (0.105 * a + 0.100 * v + 0.035 * n)
        for k in range(4):
            J["Thumb" + str(k + 1)] = P[k]
        dirs = [unit(q) for q in np.diff(P, axis=0)]
        self.finger_dirs["Thumb"] = dirs, unit(np.cross(dirs[1], dirs[2]))

        # Foot
        foot = V[(part == "foot") & (V[:, 0] > 0)]
        fwd = unit((R["toe_tip"] - R["ankle"]) * (1, 1, 0))
        s = (foot - J["ankle"]) @ fwd
        self.foot_fwd = fwd
        J["ball"] = R["mtp"]
        J["toe"] = J["ankle"] * (1, 1, 0) + fwd * s.max() + UP * R["toe_tip"][2]
        J["heel"] = J["ankle"] * (1, 1, 0) + fwd * s.min()
        self.dim = dict(height=height, upper_arm=np.linalg.norm(J["elbow"] - J["shoulder"]), forearm=np.linalg.norm(J["wrist"] - J["elbow"]),
                        hand=size, heel=-s.min(), toe=s.max())
        self.J = J
        self._make_bones()

    @staticmethod
    def _midline(V):
        """Front and back outline of the trunk on the centre line as (z, y) tables."""
        m = V[np.abs(V[:, 0]) < 0.004]
        m = m[m[:, 2] < 0.88 * V[:, 2].max()]
        zs = np.linspace(m[:, 2].min() + 0.02, m[:, 2].max(), 60)
        c = [m[np.abs(m[:, 2] - z) < 0.03][:, 1] for z in zs]
        return (zs, np.array([q.min() for q in c])), (zs, np.array([q.max() for q in c]))

    def _make_bones(self):
        J, Z = self.J, UP
        bones, axes = [], {}

        def add(name, parent, head, tail, flex):
            y = unit(tail - head)
            x = unit(np.asarray(flex) - y * (np.asarray(flex) @ y))
            bones.append((name, parent, head, tail))
            axes[name] = np.stack([x, y, np.cross(x, y)], axis=1)

        for name, parent, h, t in (("Hips", None, "hips", "spine"), ("Spine", "Hips", "spine", "spine1"),
                                   ("Spine1", "Spine", "spine1", "spine2"), ("Spine2", "Spine1", "spine2", "neck"),
                                   ("Neck", "Spine2", "neck", "head"), ("Head", "Neck", "head", "top")):
            add(name, parent, J[h], J[t], X)

        def side(sign):
            m = FLIP if sign < 0 else np.ones(3)
            S = "Right" if sign < 0 else "Left"
            pos = lambda k: J[k] * m
            # Mirroring turns a rotation axis w into -(w * flip), so bends keep their meaning on both sides.
            ax = lambda w: np.asarray(w, float) * m * (1 if sign > 0 else -1)
            elbow = -(self.arm_frame @ X)
            add(S + "Shoulder", "Spine2", pos("clavicle"), pos("shoulder"), ax((0, 1, 0)) * -1)
            add(S + "Arm", S + "Shoulder", pos("shoulder"), pos("elbow"), ax(elbow))
            add(S + "ForeArm", S + "Arm", pos("elbow"), pos("wrist"), ax(elbow))
            a, v, n = self.hand_axes
            add(S + "Hand", S + "ForeArm", pos("wrist"), pos("hand_end"), ax(np.cross(a, n)))
            if self.fingers:
                for f in ("Thumb",) + FINGERS:
                    hinge = self.finger_dirs[f][1]
                    for i in (1, 2, 3):
                        parent = S + "Hand" if i == 1 else f"{S}Hand{f}{i - 1}"
                        add(f"{S}Hand{f}{i}", parent, pos(f"{f}{i}"), pos(f"{f}{i + 1}"), ax(hinge))
            add(S + "UpLeg", "Hips", pos("hip"), pos("knee"), -X)
            add(S + "Leg", S + "UpLeg", pos("knee"), pos("ankle"), X)
            add(S + "Foot", S + "Leg", pos("ankle"), pos("ball"), ax(np.cross(self.foot_fwd, Z)))
            add(S + "ToeBase", S + "Foot", pos("ball"), pos("toe"), ax(np.cross(self.foot_fwd, Z)))

        side(1)
        side(-1)
        self.bones, self.axes = bones, axes
        self.head = {b[0]: b[2] for b in bones}
        self.tail = {b[0]: b[3] for b in bones}
        self.parent = {b[0]: b[1] for b in bones}
        self.names = [b[0] for b in bones]
