"""Multi-photo camera solver, 3D landmark triangulation, Gate 2 curve overlay & Gate 3 overlay verifier.

100% original working-coordinate geometry (x right, s behind front axle, z up; Blender = (x, HALF_WB - s, z)).
Usage:
  python tools_solve.py --solve
  python tools_solve.py --curves
  python tools_solve.py --verify-gate3
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
REFS = HERE / "refs" / "photos"
RENDERS = HERE / "renders"
LANDMARKS_PATH = HERE / "landmarks.json"

# Factory specs (AHM Honda Vario 160 ABS, meters)
WB = 1.277
HALF_WB = WB * 0.5
R_F = 0.2578
W_F = 0.100
R_R = 0.2618
W_R = 0.120
RIM_R = 0.1778
SEAT_H = 0.778
CASTER = math.radians(26.5)
TRAIL = 0.085

# Steering axis vector in working (x, s, z): passes through (0, -TRAIL, 0)
STEER_AXIS = np.array([0.0, math.sin(CASTER), math.cos(CASTER)])
STEER_BASE = np.array([0.0, -TRAIL, 0.0])


def R_cam(yaw, pitch, roll):
    """Build 3x3 rows [right, down, forward] camera basis in working (x, s, z) space.

    Note: yaw=0 looks from +x toward -x (i.e. camera on right side of bike);
          yaw=pi looks from -x toward +x (left side of bike);
          yaw=+pi/2 looks from -s toward +s (front of bike).
    """
    f = np.array([
        -math.cos(pitch) * math.cos(yaw),
        math.cos(pitch) * math.sin(yaw),
        -math.sin(pitch),
    ])
    up = np.array([0.0, 0.0, 1.0])
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    d = np.cross(f, r)
    # Match image handedness: right = screen +X, down = screen +Y (d[2] < 0)
    if d[2] > 0:
        d = -d
        r = -r
    # Verify det([r, d, -f]) signs consistently with working space (left-handed (x,s,z) -> image right)
    # In (x, s, z), forward is -x when yaw=0 -> bike rear (+s) must appear on screen LEFT when viewed from +x!
    # Check: np.cross([ -1, 0, 0 ], [ 0, 0, 1 ]) = [0, 1, 0] (+s). So r = -r puts +s on screen LEFT.
    r = -r
    r2 = r * math.cos(roll) + d * math.sin(roll)
    d2 = -r * math.sin(roll) + d * math.cos(roll)
    return np.array([r2, d2, f])


def proj(P, f, cx, cy, yaw, pitch, roll, cam_pos):
    q = (np.atleast_2d(P) - np.asarray(cam_pos)) @ R_cam(yaw, pitch, roll).T
    return np.c_[cx + f * q[:, 0] / q[:, 2], cy + f * q[:, 1] / q[:, 2]]


def proj_dict(P, cam):
    return proj(P, cam["f"], cam["cx"], cam["cy"], cam["yaw"], cam["pitch"], cam["roll"], cam["cam_pos"])


def back_project(u, v, x_val, cam):
    R = R_cam(cam["yaw"], cam["pitch"], cam["roll"])
    d = np.array([(u - cam["cx"]) / cam["f"], (v - cam["cy"]) / cam["f"], 1.0]) @ R
    t = (x_val - cam["cam_pos"][0]) / d[0]
    p = np.asarray(cam["cam_pos"]) + t * d
    return p  # (x, s, z)


def back_project_s(u, v, s_val, cam):
    R = R_cam(cam["yaw"], cam["pitch"], cam["roll"])
    d = np.array([(u - cam["cx"]) / cam["f"], (v - cam["cy"]) / cam["f"], 1.0]) @ R
    t = (s_val - cam["cam_pos"][1]) / d[1]
    return np.asarray(cam["cam_pos"]) + t * d


def circ_x(x, s0, z0, r, n=120):
    a = np.linspace(0.0, 2.0 * np.pi, n)
    return np.c_[np.full_like(a, x), s0 + r * np.cos(a), z0 + r * np.sin(a)]


def steer_pts(P, theta):
    if abs(theta) < 1e-8:
        return P
    q = np.atleast_2d(P) - STEER_BASE
    k = STEER_AXIS
    return STEER_BASE + q * math.cos(theta) + np.cross(k, q) * math.sin(theta) + np.outer(q @ k, k) * (1.0 - math.cos(theta))


def tyre_cloud(s0, z0, R, W):
    return np.vstack([
        circ_x(x * W * 0.5, s0, z0, R - d)
        for x, d in ((0.0, 0.0), (0.64, 0.006), (-0.64, 0.006), (0.9, 0.02), (-0.9, 0.02), (1.0, 0.045), (-1.0, 0.045))
    ])


def cam_to_blender_pose(cam):
    """Convert solved working-space camera basis to Blender (x, HALF_WB - s, z) location & axes."""
    # Map basis vectors (x, s, z) -> Blender (x, -s, z)
    def w2b_vec(v):
        return np.array([v[0], -v[1], v[2]], float)

    def w2b_pt(p):
        return np.array([p[0], HALF_WB - p[1], p[2]], float)

    R = R_cam(cam["yaw"], cam["pitch"], cam["roll"])
    r_b = w2b_vec(R[0])
    u_b = -w2b_vec(R[1])   # Blender camera +Y is UP (image -v)
    z_b = -w2b_vec(R[2])   # Blender camera +Z is BACKWARD (-forward)
    # Normalize & re-orthogonalize
    r_b /= np.linalg.norm(r_b)
    u_b /= np.linalg.norm(u_b)
    z_b = np.cross(r_b, u_b)
    z_b /= np.linalg.norm(z_b)
    u_b = np.cross(z_b, r_b)
    mat_3 = np.column_stack([r_b, u_b, z_b])
    return w2b_pt(cam["cam_pos"]), mat_3


# ================================================================ PHOTO SOLVER SPECS
def _solve_vario_abs_02():
    w, h = Image.open(REFS / "vario_abs_02.jpg").size
    cx, cy = w * 0.5, h * 0.5
    plate_px = np.array([[925, 390], [1085, 413], [1140, 490], [985, 468]], float)

    def res(p):
        f, yaw, pitch, roll, px, ps, pz, st, p_s0, p_z0, p_s1, p_z1, seat_s = p
        cam = (f, cx, cy, yaw, pitch, roll, [px, ps, pz])
        F = proj(steer_pts(tyre_cloud(0.0, R_F, R_F, W_F), st), *cam)
        Fr = proj(steer_pts(circ_x(0.04, 0.0, R_F, 0.182), st), *cam)
        N = proj(steer_pts([[0.105, 0.0, R_F]], st), *cam)[0]
        B = proj(tyre_cloud(WB, R_R, R_R, W_R), *cam)
        Br = proj(circ_x(0.048, WB, R_R, 0.182), *cam)
        pw = np.array([[0.1375, p_s0, p_z0], [-0.1375, p_s0, p_z0], [-0.1375, p_s1, p_z1], [0.1375, p_s1, p_z1]])
        pq = proj(pw, *cam) - plate_px
        ph = math.hypot(p_s0 - p_s1, p_z0 - p_z1)
        sq = proj([[0.03, seat_s, SEAT_H]], *cam)[0] - np.array([575.0, 502.0])
        wr = np.array([
            F[:, 0].min() - 808, F[:, 0].max() - 1258, F[:, 1].max() - 1229,
            Fr[:, 0].min() - 884, Fr[:, 0].max() - 1200, Fr[:, 1].max() - 1162,
            N[0] - 1044, N[1] - 984,
            B[:, 0].min() - 97, B[:, 1].max() - 1080,
            Br[:, 0].min() - 136, Br[:, 1].max() - 1029,
        ])
        return np.r_[wr / 4.0, pq.ravel() / 5.0, (ph - 0.110) / 0.010, sq / 6.0,
                     (f - 1650.0) / 500.0, math.degrees(roll) / 1.8, (pz - 1.2) / 0.4, st / 0.30]

    best = None
    for yaw in (0.42, 0.58, 0.72):
        for D in (2.2, 3.0):
            for st in (-0.35, -0.15, 0.0):
                p0 = [1750, yaw, 0.12, 0.0, D * math.cos(yaw), 0.5 - D * math.sin(yaw), 1.15, st, 0.0, 0.88, -0.08, 0.80, 0.80]
                lb = [1100, 0.15, -0.15, -0.10, 0.8, -4.5, 0.4, -0.60, -0.15, 0.75, -0.25, 0.65, 0.68]
                ub = [2800, 1.10,  0.55,  0.10, 5.0,  0.5, 2.2,  0.40,  0.20, 0.98,  0.15, 0.90, 0.95]
                r = least_squares(res, p0, bounds=(lb, ub), loss="soft_l1", max_nfev=250)
                if best is None or r.cost < best.cost:
                    best = r
    p = best.x
    wr_px = best.fun[:12] * 4.0
    return {
        "photo": "vario_abs_02.jpg", "w": w, "h": h, "cx": cx, "cy": cy,
        "f": float(p[0]), "yaw": float(p[1]), "pitch": float(p[2]), "roll": float(p[3]),
        "cam_pos": [float(p[4]), float(p[5]), float(p[6])],
        "steer_deg": float(math.degrees(p[7])),
        "residual_px": float(np.sqrt(np.mean(wr_px ** 2))),
        "side": "right",
        "plate_sz": [[float(p[8]), float(p[9])], [float(p[10]), float(p[11])]],
    }


def _solve_click160_abs_2022():
    w, h = Image.open(REFS / "click160_abs_2022.jpg").size
    cx, cy = w * 0.5, h * 0.5

    def res(p):
        f, yaw, pitch, roll, px, ps, pz, st, seat_s = p
        cam = (f, cx, cy, yaw, pitch, roll, [px, ps, pz])
        F = proj(steer_pts(tyre_cloud(0.0, R_F, R_F, W_F), st), *cam)
        Fr = proj(steer_pts(circ_x(0.04, 0.0, R_F, 0.182), st), *cam)
        N = proj(steer_pts([[0.105, 0.0, R_F]], st), *cam)[0]
        B = proj(tyre_cloud(WB, R_R, R_R, W_R), *cam)
        Br = proj(circ_x(0.048, WB, R_R, 0.182), *cam)
        sq = proj([[0.03, seat_s, SEAT_H]], *cam)[0] - np.array([445.0, 422.0])
        wr = np.array([
            F[:, 0].min() - 796, F[:, 0].max() - 1170, F[:, 1].max() - 1018, F[:, 1].min() - 642,
            Fr[:, 0].min() - 828, Fr[:, 0].max() - 1118, Fr[:, 1].max() - 968, Fr[:, 1].min() - 686,
            N[0] - 932, N[1] - 844,
            B[:, 0].min() - 146, B[:, 1].max() - 851, B[:, 1].min() - 548,
            Br[:, 0].min() - 178, Br[:, 1].max() - 814, Br[:, 1].min() - 584,
        ])
        return np.r_[wr / 4.0, sq / 8.0, (f - 1600.0) / 700.0, math.degrees(roll) / 2.5, (pz - 1.2) / 0.4, (st / 0.4)]

    best = None
    for yaw in (0.35, 0.52, 0.68):
        for D in (2.0, 2.8):
            for st in (-0.15, 0.0, 0.15):
                p0 = [1650, yaw, 0.16, 0.0, D * math.cos(yaw), 0.55 - D * math.sin(yaw), 1.05, st, 0.80]
                lb = [1100, 0.15, -0.10, -0.10, 0.8, -4.0, 0.4, -0.40, 0.68]
                ub = [2600, 1.05,  0.55,  0.10, 4.5,  0.8, 2.2,  0.40, 0.95]
                r = least_squares(res, p0, bounds=(lb, ub), loss="soft_l1", max_nfev=250)
                if best is None or r.cost < best.cost:
                    best = r
    p = best.x
    wr_px = best.fun[:16] * 4.0
    return {
        "photo": "click160_abs_2022.jpg", "w": w, "h": h, "cx": cx, "cy": cy,
        "f": float(p[0]), "yaw": float(p[1]), "pitch": float(p[2]), "roll": float(p[3]),
        "cam_pos": [float(p[4]), float(p[5]), float(p[6])],
        "steer_deg": float(math.degrees(p[7])),
        "residual_px": float(np.sqrt(np.mean(wr_px ** 2))),
        "side": "right",
    }


def _solve_click160_std_2022():
    w, h = Image.open(REFS / "click160_std_2022.jpg").size
    cx, cy = w * 0.5, h * 0.5

    def res(p):
        f, yaw, pitch, roll, px, ps, pz, st, seat_s = p
        cam = (f, cx, cy, yaw, pitch, roll, [px, ps, pz])
        F = proj(steer_pts(tyre_cloud(0.0, R_F, R_F, W_F), st), *cam)
        Fr = proj(steer_pts(circ_x(-0.04, 0.0, R_F, 0.182), st), *cam)
        Fd = proj(steer_pts(circ_x(-0.068, 0.0, R_F, 0.110), st), *cam)
        B = proj(tyre_cloud(WB, R_R, R_R, W_R), *cam)
        Br = proj(circ_x(-0.048, WB, R_R, 0.182), *cam)
        sq = proj([[0.0, seat_s, SEAT_H]], *cam)[0] - np.array([660.0, 405.0])
        wr = np.array([
            F[:, 0].min() - 26, F[:, 0].max() - 352, F[:, 1].max() - 998, F[:, 1].min() - 654,
            Fr[:, 0].min() - 78, Fr[:, 0].max() - 304, Fr[:, 1].max() - 936, Fr[:, 1].min() - 692,
            Fd[:, 0].min() - 164, Fd[:, 0].max() - 264, Fd[:, 1].min() - 742, Fd[:, 1].max() - 875,
            B[:, 0].max() - 956, B[:, 1].max() - 845,
            Br[:, 0].max() - 912, Br[:, 1].max() - 806,
        ])
        return np.r_[wr / 4.0, sq / 8.0, (f - 1600.0) / 700.0, math.degrees(roll) / 2.5, (pz - 1.0) / 0.4, (st / 0.4)]

    best = None
    for yaw in (math.pi - 0.35, math.pi - 0.55, math.pi - 0.72):
        for D in (2.0, 2.8):
            for st in (-0.15, 0.0, 0.15):
                p0 = [1550, yaw, 0.08, 0.0, D * math.cos(yaw), 0.55 - D * math.sin(yaw), 0.95, st, 0.80]
                lb = [1000, math.pi - 1.10, -0.15, -0.10, -4.5, -4.0, 0.4, -0.40, 0.68]
                ub = [2400, math.pi - 0.15,  0.50,  0.10, -0.8,  0.8, 2.2,  0.40, 0.95]
                r = least_squares(res, p0, bounds=(lb, ub), loss="soft_l1", max_nfev=250)
                if best is None or r.cost < best.cost:
                    best = r
    p = best.x
    wr_px = best.fun[:16] * 4.0
    return {
        "photo": "click160_std_2022.jpg", "w": w, "h": h, "cx": cx, "cy": cy,
        "f": float(p[0]), "yaw": float(p[1]), "pitch": float(p[2]), "roll": float(p[3]),
        "cam_pos": [float(p[4]), float(p[5]), float(p[6])],
        "steer_deg": float(math.degrees(p[7])),
        "residual_px": float(np.sqrt(np.mean(wr_px ** 2))),
        "side": "left",
    }


def _solve_vario_cbs_2025():
    w, h = Image.open(REFS / "vario_cbs_2025.jpg").size
    cx, cy = w * 0.5, h * 0.5
    # Dealer HONDA plaque (~0.20 x 0.065 m), NOT full steel license plate!
    plate_px = np.array([[190, 370], [390, 392], [370, 452], [170, 430]], float)

    def res(p):
        f, yaw, pitch, roll, px, ps, pz, st, p_s0, p_z0, p_s1, p_z1, seat_s = p
        cam = (f, cx, cy, yaw, pitch, roll, [px, ps, pz])
        F = proj(steer_pts(tyre_cloud(0.0, R_F, R_F, W_F), st), *cam)
        Fr = proj(steer_pts(circ_x(-0.04, 0.0, R_F, 0.182), st), *cam)
        Fd = proj(steer_pts(circ_x(-0.068, 0.0, R_F, 0.110), st), *cam)
        B = proj(tyre_cloud(WB, R_R, R_R, W_R), *cam)
        pw = np.array([[0.100, p_s0, p_z0], [-0.100, p_s0, p_z0], [-0.100, p_s1, p_z1], [0.100, p_s1, p_z1]])
        pq = proj(pw, *cam) - plate_px
        ph = math.hypot(p_s0 - p_s1, p_z0 - p_z1)
        sq = proj([[0.0, seat_s, SEAT_H]], *cam)[0] - np.array([640.0, 495.0])
        wr = np.array([
            F[:, 0].min() - 30, F[:, 0].max() - 396, F[:, 1].max() - 1452, F[:, 1].min() - 936,
            Fr[:, 0].min() - 110, Fr[:, 0].max() - 360, Fr[:, 1].max() - 1364, Fr[:, 1].min() - 1000,
            Fd[:, 0].min() - 218, Fd[:, 0].max() - 316, Fd[:, 1].min() - 1060, Fd[:, 1].max() - 1278,
            B[:, 0].max() - 880, B[:, 1].max() - 1138, B[:, 1].min() - 835,
        ])
        return np.r_[wr / 5.0, pq.ravel() / 8.0, (ph - 0.068) / 0.012, sq / 10.0,
                     (f - 1800.0) / 500.0, math.degrees(roll) / 2.0, (pz - 1.0) / 0.35, st / 0.4]

    best = None
    for yaw in (math.pi - 0.90, math.pi - 1.08, math.pi - 1.24):
        for D in (2.0, 2.8):
            for st in (-0.15, 0.0, 0.15):
                p0 = [1800, yaw, 0.15, 0.0, D * math.cos(yaw), 0.5 - D * math.sin(yaw), 1.05, st, 0.02, 0.89, -0.04, 0.84, 0.80]
                lb = [1200, math.pi - 1.40, -0.05, -0.10, -4.0, -4.0, 0.4, -0.45, -0.12, 0.78, -0.18, 0.72, 0.68]
                ub = [2600, math.pi - 0.65,  0.55,  0.10, -0.4,  0.2, 2.0,  0.45,  0.20, 0.98,  0.12, 0.92, 0.95]
                r = least_squares(res, p0, bounds=(lb, ub), loss="soft_l1", max_nfev=250)
                if best is None or r.cost < best.cost:
                    best = r
    p = best.x
    wr_px = best.fun[:15] * 5.0
    return {
        "photo": "vario_cbs_2025.jpg", "w": w, "h": h, "cx": cx, "cy": cy,
        "f": float(p[0]), "yaw": float(p[1]), "pitch": float(p[2]), "roll": float(p[3]),
        "cam_pos": [float(p[4]), float(p[5]), float(p[6])],
        "steer_deg": float(math.degrees(p[7])),
        "residual_px": float(np.sqrt(np.mean(wr_px ** 2))),
        "side": "left",
    }


def _solve_vario_abs_01():
    """Solve vario_abs_01.jpg using dealer plate, front wheel/axle/mudguard edges, rear wheel bottom & key body landmarks."""
    w, h = Image.open(REFS / "vario_abs_01.jpg").size
    cx, cy = w * 0.5, h * 0.5
    plate_px = np.array([[226, 514], [362, 594], [326, 616], [190, 536]], float)

    def res(p):
        f, yaw, pitch, roll, px, ps, pz, st = p
        cam = (f, cx, cy, yaw, pitch, roll, [px, ps, pz])
        F = proj(steer_pts(tyre_cloud(0.0, R_F, R_F, W_F), st), *cam)
        B = proj(tyre_cloud(WB, R_R, R_R, W_R), *cam)
        pw = np.array([[0.095, 0.02, 0.90], [-0.095, 0.02, 0.90], [-0.095, -0.02, 0.85], [0.095, -0.02, 0.85]])
        pq = proj(pw, *cam) - plate_px
        anchors = np.array([
            [-0.19, 0.63, 0.59],   # left rear spear tip
            [-0.19, 1.00, 0.54],   # left rear spear low notch
            [-0.20, 0.35, 0.80],   # left front side wing rear-top ear
            [-0.17, 0.35, 0.93],   # left front upper wing ear tip
            [-0.12, 1.40, 0.88],   # tail corner rear-top
            [-0.08, 0.82, 0.778],  # left seat rider dip
            [-0.09, 0.00, R_F],    # left front fork bottom axle (visible behind fender tip!)
        ])
        apx = np.array([[804, 826], [1002, 790], [662, 725], [660, 565], [1160, 560], [815, 622], [185, 1185]], float)
        aq = proj(anchors, *cam) - apx
        wr = np.array([
            F[:, 0].min() - 18, F[:, 1].max() - 1465,
            B[:, 1].max() - 1125, B[:, 0].max() - 1035,
        ])
        return np.r_[wr / 8.0, pq.ravel() / 10.0, aq.ravel() / 10.0,
                     (f - 1700.0) / 500.0, math.degrees(roll) / 2.5, (pz - 1.5) / 0.4]

    best = None
    for yaw in (math.pi - 0.75, math.pi - 0.95, math.pi - 1.15):
        for D in (2.0, 2.8):
            for st in (-0.30, -0.10, 0.10):
                p0 = [1700, yaw, 0.35, 0.0, D * math.cos(yaw), 0.5 - D * math.sin(yaw), 1.5, st]
                lb = [1100, math.pi - 1.35, 0.05, -0.10, -4.5, -4.5, 0.6, -0.60]
                ub = [2600, math.pi - 0.45, 0.80,  0.10, -0.3,  0.4, 2.6,  0.60]
                r = least_squares(res, p0, bounds=(lb, ub), loss="soft_l1", max_nfev=250)
                if best is None or r.cost < best.cost:
                    best = r
    p = best.x
    ap_px = best.fun[4:26]
    return {
        "photo": "vario_abs_01.jpg", "w": w, "h": h, "cx": cx, "cy": cy,
        "f": float(p[0]), "yaw": float(p[1]), "pitch": float(p[2]), "roll": float(p[3]),
        "cam_pos": [float(p[4]), float(p[5]), float(p[6])],
        "steer_deg": float(math.degrees(p[7])),
        "residual_px": float(np.sqrt(np.mean((ap_px * 10.0) ** 2))),
        "side": "left",
    }


def draw_wheel_check(cam, out_path):
    im = Image.open(REFS / cam["photo"]).convert("RGB")
    dr = ImageDraw.Draw(im)
    st = math.radians(cam["steer_deg"])
    for c_pts, col in (
        (circ_x(0.05 if cam["side"] == "right" else -0.05, WB, R_R, R_R), (0, 255, 255)),
        (circ_x(0.048 if cam["side"] == "right" else -0.048, WB, R_R, 0.182), (0, 220, 120)),
        (steer_pts(circ_x(0.05 if cam["side"] == "right" else -0.05, 0.0, R_F, R_F), st), (0, 255, 255)),
        (steer_pts(circ_x(0.04 if cam["side"] == "right" else -0.04, 0.0, R_F, 0.182), st), (0, 220, 120)),
        (steer_pts(circ_x(-0.068 if cam["side"] == "left" else 0.068, 0.0, R_F, 0.110), st), (255, 200, 0)),
    ):
        q = [tuple(v) for v in proj_dict(c_pts, cam)]
        dr.line(q + q[:1], fill=col, width=3)
    # Draw straight 26.5° fork axis line
    ax_top = steer_pts([[-0.082 if cam["side"] == "left" else 0.082, -TRAIL + 0.68 * math.tan(CASTER), 0.68]], st)
    ax_bot = steer_pts([[-0.082 if cam["side"] == "left" else 0.082, 0.0, R_F]], st)
    qa = [tuple(v) for v in proj_dict(np.vstack([ax_bot, ax_top]), cam)]
    dr.line(qa, fill=(255, 80, 255), width=3)
    im.save(out_path, quality=90)


def cmd_solve():
    cams = {}
    solvers = [
        _solve_vario_abs_02,
        _solve_click160_abs_2022,
        _solve_click160_std_2022,
        _solve_vario_cbs_2025,
        _solve_vario_abs_01,
    ]
    out_dbg = HERE / "renders" / "solve_dbg"
    out_dbg.mkdir(parents=True, exist_ok=True)
    for fn in solvers:
        c = fn()
        cams[c["photo"]] = c
        print(f"[SOLVE] {c['photo']:22s} f={c['f']:6.0f} yaw={math.degrees(c['yaw']):6.1f}° pitch={math.degrees(c['pitch']):5.1f}° "
              f"roll={math.degrees(c['roll']):+4.1f}° pos={[round(x,2) for x in c['cam_pos']]} steer={c['steer_deg']:+5.1f}° rms={c['residual_px']:4.1f}px")
        draw_wheel_check(c, out_dbg / f"wheels_{c['photo']}")

    data = {}
    if LANDMARKS_PATH.exists():
        data = json.loads(LANDMARKS_PATH.read_text("utf-8"))
    data["cameras"] = cams
    LANDMARKS_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"[SOLVE] Saved cameras to {LANDMARKS_PATH}")


def _draw_panel_curves_on_img(im, cam, lm, draw_labels=False):
    dr = ImageDraw.Draw(im)
    pts = lm["points"]
    side = -1.0 if cam["side"] == "left" else 1.0
    st = math.radians(cam["steer_deg"])

    colors = {
        "rear_spear": (255, 60, 60),
        "lower_deck_cowl": (60, 220, 255),
        "front_side_wing": (255, 160, 40),
        "front_upper_wing": (255, 255, 60),
        "front_knee_guard": (220, 90, 255),
        "front_lower_undercowl": (90, 255, 130),
        "seat_profile": (40, 255, 80),
        "headlamp_opening": (255, 80, 180),
        "drl_pod": (120, 200, 255),
        "batok": (255, 220, 140),
        "muffler": (255, 110, 90),
        "radiator": (180, 255, 120),
    }

    for cname, loop in lm.get("curves", {}).items():
        col = colors.get(cname, (255, 255, 255))
        closed = not cname.endswith("_profile") and cname != "seat_profile"
        coords = []
        for k in loop:
            p = pts[k]
            coords.append([p[0] * side if p[0] != 0.0 else 0.0, p[1], p[2]])
        q = [tuple(v) for v in proj_dict(np.array(coords, float), cam)]
        if closed:
            q.append(q[0])
        dr.line(q, fill=col, width=4)
        for v in q[:-1] if closed else q:
            dr.ellipse((v[0] - 4, v[1] - 4, v[0] + 4, v[1] + 4), fill=col)

    # Wheel calibration circles
    for c_pts in (
        circ_x(0.05 * side, WB, R_R, R_R),
        steer_pts(circ_x(0.05 * side, 0.0, R_F, R_F), st),
    ):
        q = [tuple(v) for v in proj_dict(c_pts, cam)]
        dr.line(q + q[:1], fill=(0, 255, 255), width=2)


def cmd_solve_front_pnp():
    """Secondary PnP solve for vario_cbs_2025.jpg using visible front wheel/rotor + triangulated 3D body landmarks."""
    lm = json.loads(LANDMARKS_PATH.read_text("utf-8"))
    pts = lm["points"]
    w, h = Image.open(REFS / "vario_cbs_2025.jpg").size
    cx, cy = w * 0.5, h * 0.5
    # Picked pixel correspondences on grid_vario_cbs_2025.jpg (left side x < 0 visible!)
    corr = [
        ("fsw_rear_ear",  (568, 492)),  # left front side wing rear-top point
        ("fsw_bot_rear",  (464, 725)),  # bottom-rear corner above knee guard
        ("fsw_waist",     (336, 700)),  # lowest wing edge near headlamp outer
        ("fsw_lamp_end",  (250, 622)),  # wing stopping at outer headlamp
        ("fuw_ear",       (614, 384)),  # upper wing rear-top corner
        ("rs_tip",        (686, 650)),  # rear spear front sharp point
        ("kg_mid_bulge",  (620, 755)),  # black pentagonal knee guard peak
        ("uc_bot_fwd",    (452, 1185)), # white lower undercowl bottom-front
        ("seat_fwd_top",  (640, 480)),  # saddle rider dip
        ("seat_fwd_bot",  (560, 610)),  # front lower corner of saddle skirt
    ]
    P3 = np.array([[-pts[k][0], pts[k][1], pts[k][2]] for k, _ in corr], float)
    P2 = np.array([uv for _, uv in corr], float)

    def res(p):
        f, yaw, pitch, roll, px, ps, pz, st = p
        cam = (f, cx, cy, yaw, pitch, roll, [px, ps, pz])
        F = proj(steer_pts(tyre_cloud(0.0, R_F, R_F, W_F), st), *cam)
        Fd = proj(steer_pts(circ_x(-0.068, 0.0, R_F, 0.110), st), *cam)
        wr = np.array([
            F[:, 0].min() - 30, F[:, 0].max() - 396, F[:, 1].max() - 1452, F[:, 1].min() - 936,
            Fd[:, 0].min() - 218, Fd[:, 0].max() - 316, Fd[:, 1].min() - 1060, Fd[:, 1].max() - 1278,
        ])
        pq = proj(P3, *cam) - P2
        return np.r_[wr / 6.0, pq.ravel() / 10.0, (f - 1800.0) / 500.0, math.degrees(roll) / 2.5, (pz - 1.1) / 0.4]

    best = None
    for yaw in (math.pi - 0.95, math.pi - 1.12, math.pi - 1.28):
        for D in (1.9, 2.7):
            for st in (-0.15, 0.0, 0.15):
                p0 = [1800, yaw, 0.14, 0.0, D * math.cos(yaw), 0.4 - D * math.sin(yaw), 1.05, st]
                lb = [1200, math.pi - 1.45, -0.05, -0.10, -4.0, -4.0, 0.4, -0.40]
                ub = [2600, math.pi - 0.65,  0.50,  0.10, -0.4,  0.2, 2.0,  0.40]
                r = least_squares(res, p0, bounds=(lb, ub), loss="soft_l1", max_nfev=300)
                if best is None or r.cost < best.cost:
                    best = r
    p = best.x
    wr_px = best.fun[:8] * 6.0
    pq_px = best.fun[8:8 + 2 * len(corr)] * 10.0
    rms_all = float(np.sqrt(np.mean(np.r_[wr_px, pq_px] ** 2)))
    cam = {
        "photo": "vario_cbs_2025.jpg", "w": w, "h": h, "cx": cx, "cy": cy,
        "f": float(p[0]), "yaw": float(p[1]), "pitch": float(p[2]), "roll": float(p[3]),
        "cam_pos": [float(p[4]), float(p[5]), float(p[6])],
        "steer_deg": float(math.degrees(p[7])),
        "residual_px": rms_all,
        "side": "left",
        "method": "front_pnp",
    }
    lm["cameras"]["vario_cbs_2025.jpg"] = cam
    LANDMARKS_PATH.write_text(json.dumps(lm, indent=2), encoding="utf-8")
    out_dbg = HERE / "renders" / "solve_dbg"
    out_dbg.mkdir(parents=True, exist_ok=True)
    draw_wheel_check(cam, out_dbg / "wheels_vario_cbs_2025_pnp.jpg")
    print(f"[PNP] vario_cbs_2025.jpg f={cam['f']:.0f} yaw={math.degrees(cam['yaw']):.1f}° pitch={math.degrees(cam['pitch']):.1f}° "
          f"roll={math.degrees(cam['roll']):+.1f}° pos={[round(x,2) for x in cam['cam_pos']]} steer={cam['steer_deg']:+.1f}° rms={rms_all:.1f}px")


def cmd_curves():
    lm = json.loads(LANDMARKS_PATH.read_text("utf-8"))
    cams = lm["cameras"]
    target_photos = ["vario_abs_02.jpg", "click160_abs_2022.jpg", "click160_std_2022.jpg", "vario_cbs_2025.jpg"]
    tiles = []
    font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 18)
    for fn in target_photos:
        cam = cams[fn]
        im = Image.open(REFS / fn).convert("RGB")
        _draw_panel_curves_on_img(im, cam, lm)
        tiles.append((f"{fn} (rms={cam['residual_px']:.1f}px)", im))

    cw, ch = 800, 760
    sheet = Image.new("RGB", (cw * 2, ch * 2), (20, 24, 30))
    dr = ImageDraw.Draw(sheet)
    for idx, (lbl, im) in enumerate(tiles):
        r, c = divmod(idx, 2)
        ox, oy = c * cw, r * ch
        im.thumbnail((cw - 12, ch - 42), Image.LANCZOS)
        sheet.paste(im, (ox + (cw - im.width) // 2, oy + 34 + (ch - 38 - im.height) // 2))
        dr.rectangle((ox, oy, ox + cw, oy + 32), fill=(12, 16, 22))
        dr.text((ox + 12, oy + 7), lbl, fill=(240, 245, 250), font=font)
    RENDERS.mkdir(parents=True, exist_ok=True)
    out = RENDERS / "gate2_curves_overlay.jpg"
    sheet.save(out, quality=92)
    print(f"[CURVES] Saved {out}")


def cmd_verify_gate3():
    lm = json.loads(LANDMARKS_PATH.read_text("utf-8"))
    cams = lm["cameras"]
    font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 18)

    # 1. Matched-camera translucent overlay sheet
    pairs = ["vario_abs_02.jpg", "click160_abs_2022.jpg", "click160_std_2022.jpg", "vario_cbs_2025.jpg"]
    cw, ch = 820, 720
    sheet = Image.new("RGB", (cw * 2, ch * 2), (18, 22, 28))
    dr = ImageDraw.Draw(sheet)
    for idx, fn in enumerate(pairs):
        r, c = divmod(idx, 2)
        ox, oy = c * cw, r * ch
        stem = Path(fn).stem
        mp = RENDERS / f"match_{stem}.png"
        photo = Image.open(REFS / fn).convert("RGBA")
        if mp.exists():
            ren = Image.open(mp).convert("RGBA").resize(photo.size, Image.LANCZOS)
            arr_r = np.array(ren)
            # Extract silhouette mask (alpha > 10 or non-background)
            if arr_r[..., 3].min() < 245:
                mask = arr_r[..., 3] > 20
            else:
                # Fallback luminance diff against dark bg corners
                bg = arr_r[5, 5, :3].astype(float)
                diff = np.linalg.norm(arr_r[..., :3].astype(float) - bg, axis=-1)
                mask = diff > 14.0
            comp = np.array(photo.convert("RGB"), float)
            ren_rgb = arr_r[..., :3].astype(float)
            # Blend rendered two-tone clay at 55% over real photo inside silhouette mask + crisp cyan contour!
            comp[mask] = comp[mask] * 0.42 + ren_rgb[mask] * 0.58
            # Contour edge highlight
            pad = np.pad(mask, 1, constant_values=False)
            edge = mask & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
            comp[edge] = [0, 255, 220]
            vis = Image.fromarray(np.clip(comp, 0, 255).astype(np.uint8))
            cov = float(mask.mean()) * 100.0
            lbl = f"OVERLAY {fn} (sil={cov:.1f}%)"
        else:
            vis = photo.convert("RGB")
            lbl = f"MISSING {mp.name}"
        vis.thumbnail((cw - 12, ch - 40), Image.LANCZOS)
        sheet.paste(vis, (ox + (cw - vis.width) // 2, oy + 34 + (ch - 38 - vis.height) // 2))
        dr.rectangle((ox, oy, ox + cw, oy + 32), fill=(12, 16, 22))
        dr.text((ox + 12, oy + 7), lbl, fill=(240, 245, 250), font=font)
    out_ov = RENDERS / "gate3_overlay_sheet.jpg"
    sheet.save(out_ov, quality=92)
    print(f"[GATE3] Saved {out_ov}")

    # 2. Ortho + hero two-tone clay contact sheet
    pdir = RENDERS / "parts"
    views = [("ORTHO SIDE", "gate3_ortho_side.png"), ("ORTHO FRONT", "gate3_ortho_front.png"),
             ("ORTHO REAR", "gate3_ortho_rear.png"), ("HERO 3/4", "gate3_hero.png")]
    tcw, tch = 960, 540
    osheet = Image.new("RGB", (tcw * 2, tch * 2), (18, 22, 28))
    odr = ImageDraw.Draw(osheet)
    for idx, (lbl, fn) in enumerate(views):
        r, c = divmod(idx, 2)
        ox, oy = c * tcw, r * tch
        vp = pdir / fn
        if vp.exists():
            im = Image.open(vp).convert("RGB").resize((tcw, tch), Image.LANCZOS)
            osheet.paste(im, (ox, oy))
        odr.rectangle((ox + 8, oy + 8, ox + 210, oy + 38), fill=(12, 16, 22))
        odr.text((ox + 16, oy + 14), lbl, fill=(240, 245, 250), font=font)
    out_or = RENDERS / "gate3_twotone_ortho.jpg"
    osheet.save(out_or, quality=92)
    print(f"[GATE3] Saved {out_or}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--solve", action="store_true")
    ap.add_argument("--solve-front-pnp", action="store_true")
    ap.add_argument("--curves", action="store_true")
    ap.add_argument("--verify-gate3", action="store_true")
    args = ap.parse_args()
    if args.solve:
        cmd_solve()
    if args.solve_front_pnp:
        cmd_solve_front_pnp()
    if args.curves:
        cmd_curves()
    if args.verify_gate3:
        cmd_verify_gate3()


if __name__ == "__main__":
    main()
