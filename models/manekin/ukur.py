"""
Tape measure on the finished files:  python ukur.py
Girths of the skin in polos_*.glb and semi_*.glb next to the ANSUR II averages for people of that height (millimetres).
Levels are shares of stature or of the limb, the same places at which the survey measures. Writes hasil_ukur.json.
"""

import json
import os

import numpy as np

from glb import File
from measure import REAL, tape, width

HERE = os.path.dirname(os.path.abspath(__file__))
X, Z = np.eye(3)[[0, 2]]


def girths(name, gender):
    f = File(os.path.join(HERE, name + ".glb"))
    J = dict(zip(f.names, f.rest))
    V, T, H = f.V, f.F, f.V[:, 2].max()
    level = lambda q: REAL[q][gender] / REAL["stature"][gender] * H
    round_ = lambda q: tape(V, T, (0, 0, level(q)), Z)

    def limb(a, b, lo, hi):
        A, B = J["Left" + a], J["Left" + b]
        return [tape(V, T, A + (B - A) * t, B - A)[0] for t in np.linspace(lo, hi, 9)]

    neck = J["Head"] - J["Neck"]
    top = V[:, 2].max()
    out = dict(chestcircumference=round_("chestheight")[0], waistcircumference=round_("waistheightomphalion")[0], buttockcircumference=round_("buttockheight")[0],
               waistbreadth=width(round_("waistheightomphalion")[1], X), hipbreadth=width(round_("buttockheight")[1], X),
               neckcircumference=min(tape(V, T, J["Neck"] + neck * t, neck)[0] for t in np.linspace(0.3, 0.9, 9)),
               wristcircumference=min(limb("ForeArm", "Hand", 0.86, 1.0)), calfcircumference=max(limb("Leg", "Foot", 0.18, 0.45)), anklecircumference=min(limb("Leg", "Foot", 0.72, 0.98)),
               headcircumference=max(tape(V, T, (0, J["Head"][1], z), Z)[0] for z in np.linspace(top - 0.092, top - 0.065, 5)))
    scale = REAL["stature"][gender] / (1000 * H)  # the figures are a few millimetres taller than the average
    return {q: (round(1000 * v * scale, 1), REAL[q][gender]) for q, v in out.items()}


if __name__ == "__main__":
    found = {f"{s}_{g}": girths(f"{s}_{g}", g) for s in ("polos", "semi") for g in ("pria", "wanita")}
    print("%-22s" % "" + "".join("%26s" % n for n in found))
    for q in found["polos_pria"]:
        print("%-22s" % q + "".join("%10.1f /%7.1f %+5.1f%%" % (a, b, 100 * (a / b - 1)) for a, b in (found[n][q] for n in found)))
    json.dump(found, open(os.path.join(HERE, "hasil_ukur.json"), "w", encoding="utf8"), indent=1)
