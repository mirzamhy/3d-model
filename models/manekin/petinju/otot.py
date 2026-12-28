"""
Muscles of the boxer: how far every point of the reference man moves outwards. Writes otot.npz, which buat_petinju.py lays over the body.

Shape: the muscle morph targets of MakeHuman (CC0, shipped with the MPFB add-on for Blender), the same source as ../reference.py.
Size:  the tale of the tape of three boxers, scaled to the height of the mannequin (see BOXERS). Joints, face, hands and feet stay.

    python otot.py        (needs the MPFB add-on; the .npz is kept, so building the boxer does not)
"""

import os
import sys

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from measure import Body
from reference import HEIGHT, MACRO, NBODY, Fit

# Inches: height, neck, chest, biceps, forearm, waist, thigh, calf
BOXERS = {
    "Floyd Mayweather Jr": (69, 16.5, 38.5, 12.5, 11, 31, 22, 15),     # skysports.com, 8 December 2007
    "Ricky Hatton": (67, 15, 37, 13, 9.5, 30, 20.5, 14.5),             # the same page
    "James J. Braddock": (74.5, 17, 41, 13, 12.5, 34.5, 22.75, 16),    # jamesjbraddock.com
}
GIRTHS = ["neck", "chest", "biceps", "forearm", "waist", "thigh", "calf"]
MUSCLE = 0.9  # MakeHuman's build slider: 0.62 on the mannequin, 1 is the strongest
# One group of sliders per girth
SLIDERS = [("neck/measure-neck-circ",), ("torso/torso-scale-horiz",),
           ("arms/*-upperarm-muscle", "arms/*-upperarm-shoulder-muscle"), ("arms/*-lowerarm-muscle",), ("torso/measure-waist-circ",),
           ("legs/measure-thigh-circ",), ("legs/*-lowerleg-muscle",)]
BONES = {"Neck": ("neck", "head"), "*Arm": ("shoulder", "elbow"), "*ArmSwing": ("shoulder", "elbow"), "*ForeArm": ("elbow", "wrist"),
         "*ForeArmTwist": ("elbow", "wrist"), "*UpLeg": ("hip", "knee"), "*UpLegSwing": ("hip", "knee"), "*Leg": ("knee", "ankle"),
         "*Shoulder": ("clavicle", "shoulder"), "Hips": ("pelvis", "spine4"), "Spine": ("spine4", "spine3"), "Spine1": ("spine3", "spine2"), "Spine2": ("spine2", "neck")}


# Set by eye from the side and the back: more chest looks like a bosom, more back stands out under the arms like a shelf
STEADY = {"torso/torso-muscle-pectoral": 0.25, "torso/torso-muscle-dorsi": 0.35, "legs/*-upperleg-muscle": 0.4}


def goals(extra):
    """Millimetres at the height of the mannequin: the average of the three, `extra` of the way to the largest."""
    a = np.array([[25.4 * v / (h * 0.0254) * HEIGHT["pria"] for v in rest] for h, *rest in BOXERS.values()])
    return a.mean(0) + np.array([extra.get(g, 0) for g in GIRTHS]) * (a.max(0) - a.mean(0))


class Muscles:
    def __init__(self):
        self.fit = Fit("pria")
        self.mh = self.fit.mh
        ref = np.load(os.path.join(HERE, "..", "reference_pria.npz"))
        self.sliders, self.V, self.J = ref["sliders"], ref["V"], dict(zip(ref["joints"].tolist(), ref["J"]))
        self.W, self.bones = ref["W"].astype(float), ref["bones"].tolist()
        self.base = self.fit.shape(self.sliders)
        self.fit.M = self.mh.macro("pria", dict(MACRO["pria"], muscle=MUSCLE))
        self.strong = self.fit.shape(self.sliders) + sum(self.mh.slider(n, v) for n, v in STEADY.items())

    def shape(self, x):
        return self.strong + sum(self.mh.slider(n, v) for names, v in zip(SLIDERS, x) for n in names)

    def read(self, S):
        mh, J = self.mh, self.mh.joints(S, "pria")
        m = Body(S[:NBODY], mh.T, J, mh.part, mh.front, mh.back, "pria", *mh.stand(S, J)).all()
        k = 1000 * HEIGHT["pria"] / m["stature"]
        names = [g + "circumference" for g in GIRTHS]
        names[4], names[2] = "waistcircumference", "bicepscircumference"
        return np.array([m[n] * k for n in names]), m["bideltoidbreadth"] * k

    def solve(self, goal, rounds=4):
        x, h = np.zeros(len(SLIDERS)), 0.25
        for r in range(rounds):
            now = self.read(self.shape(x))[0]
            if r < 2:
                A = np.stack([(self.read(self.shape(x + h * e))[0] - now) / h for e in np.eye(len(x))], 1)
            x = np.clip(x + np.linalg.solve(A.T @ A + 4 * np.eye(len(x)), A.T @ (goal - now)), -1, 1)
        return x

    def moved(self, x):
        """Displacement in the rest pose, without what the build slider does to the length and the place of the bones."""
        P, K = self.mh.rest(self.shape(x), "pria")
        D, flip = P - self.V, np.array([-1.0, 1, 1])
        for name, (a, b) in BONES.items():
            for side in (("Left", 1), ("Right", -1)) if name.startswith("*") else (("", 0),):
                m = flip if side[1] < 0 else np.ones(3)
                A, B, dA, dB = self.J[a] * m, self.J[b] * m, (K[a] - self.J[a]) * m, (K[b] - self.J[b]) * m
                if not side[1]:
                    dA, dB = dA * (0, 1, 1), dB * (0, 1, 1)
                t = np.clip((self.V - A) @ (B - A) / ((B - A) @ (B - A)), 0, 1)[:, None]
                D -= self.W[:, [self.bones.index(name.replace("*", side[0]))]] * (dA * (1 - t) + dB * t)
        still = [i for i, b in enumerate(self.bones) if "Hand" in b or "Foot" in b or "Toe" in b]
        w = np.clip(1 - 1.25 * self.W[:, still].sum(1), 0, 1)
        w *= np.clip((self.V[:, 2] - self.J["ankle"][2]) / 0.06, 0, 1)  # nothing below the ankle
        head = np.isin(self.mh.part, ("head", "skull", "ear"))          # jaw, nape and hairline stay, the neck swells below them
        w *= np.clip((cKDTree(self.V[head]).query(self.V)[0] - 0.003) / 0.024, 0, 1)
        # The insides of the legs do not grow towards each other
        x, z, hip, knee, ankle = np.abs(self.V[:, 0]), self.V[:, 2], self.J["hip"], self.J["knee"], self.J["ankle"]
        axis = np.interp(z, [ankle[2], knee[2], hip[2]], [ankle[0], knee[0], hip[0]])
        inner = np.clip((axis - x) / 0.03 + 0.7, 0, 1) * np.clip((hip[2] + 0.04 - z) / 0.06, 0, 1)
        side = np.sign(self.V[:, 0])
        D[:, 0] += side * inner * np.maximum(-D[:, 0] * side, 0)
        D *= (w * w * (3 - 2 * w))[:, None]
        return 0.5 * (D + D[self.mh.twin] * flip)


if __name__ == "__main__":
    m = Muscles()
    # Arms towards the strongest of the three: the tape was read on hanging arms, a boxer in his guard has them tense
    goal = goals({"biceps": 0.6, "forearm": 0.6})
    x = m.solve(goal)
    (old, wide), (new, wider) = m.read(m.base), m.read(m.shape(x))
    for g, a, b, c in zip(GIRTHS, old, goal, new):
        print(f"{g:8s} {a:7.0f} -> {c:5.0f}   goal {b:5.0f}")
    print(f"shoulders {wide:6.0f} -> {wider:5.0f}   sliders", x.round(2))
    D = m.moved(x)
    s = np.linalg.norm(D, axis=1)
    for p in np.unique(m.mh.part):
        print(f"  {p:6s} moves at most {1000 * s[m.mh.part == p].max():5.1f} mm")
    np.savez_compressed(os.path.join(HERE, "otot.npz"), D=D.astype(np.float32), goal=goal, girths=new, names=GIRTHS)
