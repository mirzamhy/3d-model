"""
Body surfaces of the mannequins as distance fields.

polos: the measured body, softened, with an egg head and closed feet (computed by shape.py).
stick: smooth, plump capsule figurine in the Dan Cooper style, with plain fingerless & thumbless hand stubs.
       Every proportion is derived from the measured ANSUR II survey (measurements.json), with distinct male
       and female body structure (height, shoulders, waist taper, hips, chest contour).
No mannequin has eyes.
"""

import os

import numpy as np
from scipy.ndimage import gaussian_filter1d

from field import Chain, Ellipsoid, Field, Grid, Loft, unit
from skeleton import FRONT, UP, X, hand_stub, survey

HERE = os.path.dirname(os.path.abspath(__file__))


def polos_field(gender):
    d = np.load(os.path.join(HERE, f"shape_{gender}.npz"))
    grid = lambda n, fine=(): Grid(d[n] * (0.045 / 32000), d[n + "_box"], fine)
    return Field([grid("body", (grid("hand"), grid("foot")))])


def outline(gender):
    """The measured trunk as tables over height (metres): half width, front and back depth from the y = 0 plane."""
    f, m = polos_field(gender), survey(gender)
    reach = lambda z, d: f.raycast(np.stack([0 * z, 0 * z - 0.005, z], axis=1), np.broadcast_to(np.asarray(d, float), (len(z), 3)))[0]
    low, chest, top = 1.04 * m["crotchheight"], m["chestheight"], m["suprasternaleheight"]
    z = np.linspace(low, 0.98 * chest, 20)  # above this the rays would run into the arms
    side = np.append(z, 0.97 * m["acromialheight"]), np.append(reach(z, X), 0.5 * m["bideltoidbreadth"])
    z = np.linspace(low, 1.01 * top, 25)
    return side, (z, reach(z, FRONT) + 0.005), (z, reach(z, -FRONT) - 0.005)


def blunt(u):
    """1 at u = 0 falling to 0 at u = 1 along a rounded, slightly square end."""
    return (1 - u ** 2.4) ** (1 / 2.4)


def tube(pts, radii, *more, sigma=0.035, **kw):
    """A tube along joints whose bends and changes in width run over smoothly instead of meeting in a ring."""
    pts, radii = np.asarray(pts, float), np.asarray(radii, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    fine = np.linspace(-4 * sigma, s[-1] + 4 * sigma, 400)
    table = np.column_stack([pts, radii])
    line = np.stack([np.interp(fine, s, c) for c in table.T], axis=1)
    for end, side, a, c in ((0, fine < 0, 0, 1), (-1, fine > s[-1], -2, -1)):  # carry on straight past both ends
        line[side] = table[end] + (fine[side] - s[end])[:, None] * (table[c] - table[a]) / (s[c] - s[a])
    line = gaussian_filter1d(line, sigma / (fine[1] - fine[0]), axis=0, mode="nearest")
    at = np.linspace(0, s[-1], max(12, int(s[-1] / 0.022)))
    line = np.stack([np.interp(at, fine, c) for c in line.T], axis=1)
    return Chain(line[:, :3], line[:, 3], *more, **kw)


def stick_field(sk):
    """Dan Cooper-style smooth capsule figurine derived from ANSUR II averages, no eyes, no fingers or thumb."""
    J, m = sk.J, survey(sk.gender)
    k = sk.dim["height"] / 1.78
    male = sk.gender == "pria"

    # Head: smooth oval pill/egg (no eyes, no face), seated on a solid smooth cylindrical neck
    head_rz = 0.5 * (sk.dim["height"] - J["chin"][2])
    head_rx = 0.5 * m["headbreadth"] * (1.18 if male else 1.15)
    head_ry = 0.5 * m["headlength"] * (0.98 if male else 0.96)
    centre = np.array((0, J["head"][1], sk.dim["height"] - head_rz))
    r_neck = 0.94 * m["neckcircumference"] / (2 * np.pi)
    root = np.array((0, J["neck"][1], J["clavicle"][2] + 0.010 * k))

    # Torso: plump rounded capsule Loft with distinct pria vs wanita ANSUR II silhouette
    low = m["crotchheight"]
    hip_z = J["hip"][2] + 0.025 * k
    waist_z = m["waistheightomphalion"]
    chest_z = m["chestheight"]
    shoulder_z = J["shoulder"][2]
    high = J["clavicle"][2] + 0.032 * k
    z_keys = (hip_z, waist_z, chest_z, shoulder_z)
    if male:
        rx_keys = (0.5 * m["hipbreadth"] * 0.96, 0.5 * m["waistbreadth"] * 0.97,
                   0.5 * m["chestbreadth"] * 1.12, 0.5 * m["biacromialbreadth"] * 0.78)
        ry_keys = (0.5 * m["buttockdepth"] * 1.12, 0.5 * m["waistdepth"] * 1.12,
                   0.5 * m["chestdepth"] * 1.14, 0.5 * m["chestdepth"] * 1.02)
        cy_keys = (0.0, 0.0, 0.004 * k, 0.0)
    else:
        rx_keys = (0.5 * m["hipbreadth"] * 0.98, 0.5 * m["waistbreadth"] * 0.87,
                   0.5 * m["chestbreadth"] * 1.03, 0.5 * m["biacromialbreadth"] * 0.74)
        ry_keys = (0.5 * m["buttockdepth"] * 1.12, 0.5 * m["waistdepth"] * 1.04,
                   0.5 * m["chestdepth"] * 1.10, 0.5 * m["chestdepth"] * 0.92)
        cy_keys = (-0.006 * k, 0.0, 0.012 * k, 0.0)  # modest smooth contour forward (+FRONT = -Y)

    rows = []
    for z in np.linspace(low + 0.0005, high - 0.0005, 64):
        rx = np.interp(z, z_keys, rx_keys)
        ry = np.interp(z, z_keys, ry_keys)
        cy_shift = np.interp(z, z_keys, cy_keys)
        y0 = np.interp(z, (J["hip"][2], J["spine1"][2], J["neck"][2]),
                       (J["hip"][1], 0.5 * (J["hip"][1] + J["neck"][1]), J["neck"][1]))
        t = (hip_z - z) / (hip_z - low) if z < hip_z else max(0.0, (z - shoulder_z) / (high - shoulder_z))
        r = np.sqrt(max(1 - t * t, 4e-4))
        # Loft uses u = cross(FRONT, UP) = -X, v = FRONT = -Y, so cv = -y0 + cy_shift
        rows.append((z, 0.0, -y0 + cy_shift, rx * r, rx * r, ry * r, ry * r, 2.15))

    # Limb radii from ANSUR II (smooth tapered capsules like Dan Cooper)
    r_biceps = 0.92 * m["bicepscircumferenceflexed"] / (2 * np.pi)
    r_fore = 0.96 * m["forearmcircumferenceflexed"] / (2 * np.pi)
    r_wrist = max(1.22 * m["wristcircumference"] / (2 * np.pi), 0.76 * r_fore)
    r_sh = 1.16 * r_biceps

    r_thigh_top = min(0.92 * m["thighcircumference"] / (2 * np.pi),
                      (0.8 * J["hip"][0] + 0.2 * J["knee"][0]) - 0.024 * k)
    r_knee = min(1.05 * m["lowerthighcircumference"] / (2 * np.pi), 0.98 * r_thigh_top)
    r_calf = 1.04 * m["calfcircumference"] / (2 * np.pi)
    r_ankle = max(1.24 * m["anklecircumference"] / (2 * np.pi), 0.70 * r_calf)

    parts = [Loft((0, 0, 0), UP, FRONT, rows, "trunk", sigma=0.022 * k),
             Chain([np.array((0, J["neck"][1], J["clavicle"][2] + 0.012 * k)), J["shoulder"] - 0.008 * k * UP],
                   [1.20 * r_sh, 0.98 * r_sh], "trunk", 0.055 * k, both=True),
             Chain([root - 0.025 * k * UP, J["neck"], centre - 0.25 * head_rz * UP],
                   [1.22 * r_neck, 0.96 * r_neck, 0.96 * r_neck], "neck", 0.048 * k),
             Ellipsoid(centre, (head_rx, head_ry, head_rz), "head", 0.024 * k),
             tube([J["shoulder"] - 0.006 * k * UP, 0.55 * J["shoulder"] + 0.45 * J["elbow"], J["elbow"], J["wrist"]],
                   [1.00 * r_sh, 1.02 * r_biceps, 1.00 * r_fore, r_wrist], "arm", 0.042 * k),
             tube([J["hip"], 0.50 * J["hip"] + 0.50 * J["knee"], J["knee"],
                    0.28 * J["knee"] + 0.72 * J["ankle"], J["ankle"]],
                   [r_thigh_top, 0.50 * r_thigh_top + 0.50 * r_knee, r_knee, r_calf, r_ankle],
                   "leg", 0.036 * k, both=True)]

    # Hand: plain fingerless and thumbless rounded capsule stub ("tangan polos tanpa jari")
    a, v, _ = sk.hand_axes
    L_hand = hand_stub(sk.gender)
    t = np.linspace(0, 1, 101)
    flat = np.interp(t, (0, 0.25, 0.65, 1), (0.80 * r_wrist, 0.86 * r_wrist, 0.82 * r_wrist, 0.72 * r_wrist))
    wide = np.interp(t, (0, 0.30, 0.68, 1), (0.80 * r_wrist, 1.02 * r_wrist, 1.02 * r_wrist, 0.88 * r_wrist))
    u = np.clip((t - 0.66) / 0.34, 0, 0.9995)
    tip = np.sqrt(np.maximum(1 - u * u, 4e-4))
    rows = [(L_hand * s, 0, 0, f * e, f * e, g * e, g * e, 2.2) for s, f, g, e in zip(t, flat, wide, tip)]
    parts.append(Loft(J["wrist"], a, v, rows, "hand", 0.024 * k, sigma=0.006))

    # Foot: compact smooth capsule foot with a flat sole at Z = 0
    fwd, ground = sk.foot_fwd, J["ankle"] * (1, 1, 0)
    L_foot, w_foot = sk.dim["heel"] + sk.dim["toe"], 0.5 * m["footbreadthhorizontal"]
    s = np.linspace(0, 1, 141)
    wide = np.interp(s, (0, 0.16, 0.42, 0.74, 1), (0.95 * r_ankle, 0.98 * r_ankle, 0.94 * w_foot, w_foot, 0.86 * w_foot))
    top = np.interp(s, (0, 0.16, 0.36, 0.74, 1), (1.45 * r_ankle, 1.65 * r_ankle, 1.55 * r_ankle, 1.10 * r_ankle, 0.92 * r_ankle))
    ends = blunt(np.clip(1 - s / 0.16, 0, 0.9995)) * blunt(np.clip(1 - (1 - s) / 0.20, 0, 0.9995))
    mid = 0.44 * r_ankle
    rows = [(L_foot * q, 0, mid, wa * e, wa * e, (tb - mid) * e, mid * (0.25 + 0.75 * e), 2.3) for q, wa, tb, e in zip(s, wide, top, ends)]
    parts.append(Loft(ground - sk.dim["heel"] * fwd, fwd, UP, rows, "foot", 0.032 * k, sigma=0.008))
    return Field(parts)
