"""Cockpit legshield, steering assembly (forks/cowl/LCD/mirrors/Wheel_F), powertrain & stands module."""
import math

import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector

from . import common
from .common import (
    B,
    B_pt,
    CASTER_DEG,
    CHASSIS_SEAM,
    RIM_R,
    R_F,
    R_R,
    STEER_INV,
    W_F,
    W_R,
    WB,
    add_box,
    add_cyl,
    add_extruded_poly_yz,
    add_grid_surface,
    add_tube,
    bspline_closed,
    build_loft_volume,
    build_panel_cage,
    build_wheel,
    catmull,
    ellipse_2d,
    new_obj,
    pchip,
    rounded_rect_2d,
    s_steer_axis,
    to_steer,
)


def _triple_poly(pts, sharp_idx=(), d=0.0024):
    """Insert tight triple control points (offset ~d) at marked corners for crisp ~3mm press-formed B-spline creases."""
    out = []
    k = len(pts)
    sharp = set(sharp_idx)
    for i, p in enumerate(pts):
        p = np.asarray(p, float)
        if i in sharp:
            p_prev = np.asarray(pts[i - 1], float)
            p_next = np.asarray(pts[(i + 1) % k], float)
            v1 = p_prev - p
            v2 = p_next - p
            l1 = float(np.linalg.norm(v1))
            l2 = float(np.linalg.norm(v2))
            if l1 > 1e-6:
                out.append(tuple(p + v1 * (min(d, l1 * 0.30) / l1)))
            out.append(tuple(p))
            if l2 > 1e-6:
                out.append(tuple(p + v2 * (min(d, l2 * 0.30) / l2)))
        else:
            out.append(tuple(p))
    return out


def _add_local_box(bm, xform, center, size, rot_deg=(0, 0, 0), mat_idx=0, bev=0.0):
    R = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    S = Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    T = Matrix.Translation(Vector(center))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=xform @ T @ R @ S)
    verts = res["verts"]
    for v in verts:
        for f in v.link_faces:
            f.material_index = mat_idx
    if bev > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=2, affect="EDGES", clamp_overlap=True)
    return verts


def _add_local_cyl(bm, xform, a, b, r, seg=16, r2=None, mat_idx=0, cap=True):
    add_cyl(bm, xform @ Vector(a), xform @ Vector(b), r, seg=seg, r2=r2, mat_idx=mat_idx, cap=cap)


def _add_local_tube(bm, xform, pts, prof_2d, closed=False, cap=True, mat_idx=0, up_hint=Vector((0, 0, 1)), scale_list=None):
    xpts = [xform @ Vector(p) for p in pts]
    up_w = (xform.to_3x3() @ Vector(up_hint)).normalized()
    return add_tube(bm, xpts, prof_2d, closed=closed, cap=cap, mat_idx=mat_idx, up_hint=up_w, scale_list=scale_list)


def _legshield_s(x_abs, z):
    """Exact rear surface s(x, z) of Inner_Legshield conforming to slim CHASSIS_SEAM['legshield_*']."""
    sb, zb = CHASSIS_SEAM["legshield_rear_bot"]
    st, zt = CHASSIS_SEAM["legshield_rear_top"]
    t = max(0.0, min(1.0, (z - zb) / (zt - zb)))
    s_base = sb + (st - sb) * t
    # Subtle central spine crest + sculpted knee pocket recesses + compact outer flank collar
    spine = 0.0070 * math.exp(-((x_abs / 0.040) ** 2)) * math.exp(-(((z - 0.56) / 0.24) ** 2))
    knee_z = math.exp(-(((z - 0.440) / 0.140) ** 2))
    knee_x = math.exp(-(((x_abs - 0.104) / 0.048) ** 2))
    pocket = -0.009 * knee_z * knee_x
    cx_t = max(0.0, min(1.0, (x_abs - 0.116) / 0.020))
    cz_t = math.exp(-(((z - 0.742) / 0.082) ** 2))
    cheek_seal = 0.022 * (cx_t * cx_t * (3.0 - 2.0 * cx_t)) * cz_t
    return s_base + spine + pocket + cheek_seal


def _legshield_hw(z):
    """Slim athletic taper of Inner_Legshield strictly inside CHASSIS_SEAM['legshield_half_w'] & winglet x_bot=0.148."""
    hw_max = CHASSIS_SEAM["legshield_half_w"]  # 0.174
    _, zb = CHASSIS_SEAM["legshield_rear_bot"]
    _, zt = CHASSIS_SEAM["legshield_rear_top"]
    zk = [zb - 0.002, 0.340, 0.455, 0.640, 0.740, 0.810, 0.860, zt + 0.002]
    hk = [0.136, 0.156, hw_max - 0.002, hw_max, hw_max - 0.002, hw_max - 0.010, hw_max - 0.026, hw_max - 0.056]
    return float(pchip(zk, hk, z)[0])


def build_cockpit_legshield():
    """Sculpted slim matte-charcoal inner legshield (CHASSIS_SEAM), USB glovebox, bottle pocket, Smart Key & hook."""
    sb, zb_s = CHASSIS_SEAM["legshield_rear_bot"]
    st, zt_s = CHASSIS_SEAM["legshield_rear_top"]
    slope_deg = -math.degrees(math.atan2(sb - st, zt_s - zb_s))

    # 1. Watertight 28-station sculpted slim Inner_Legshield (clean matte charcoal ABS matching f_09.png!)
    rings_ls = []
    zs = np.linspace(zb_s - 0.002, zt_s + 0.001, 28)
    xs_frac = [0.0, 0.18, 0.38, 0.58, 0.78, 0.90, 0.985, 1.0]
    for zv in zs:
        hw = _legshield_hw(float(zv))
        t_z = max(0.0, min(1.0, (float(zv) - zb_s) / (zt_s - zb_s)))
        s_front_base = sb + (st - sb) * t_z - 0.026
        rear_r = [(xf * hw, _legshield_s(xf * hw, float(zv))) for xf in xs_frac]
        # Front face tucked slightly forward to seal cleanly against Front_Chassis_Core
        front_pts = [
            (-hw * 0.985, s_front_base + 0.006),
            (-hw * 0.55, s_front_base),
            (0.0, s_front_base - 0.002),
            (hw * 0.55, s_front_base),
            (hw * 0.985, s_front_base + 0.006),
        ]
        # Walk CCW in (x, s): rear right->left, then front left->right
        rear_rl = [(x, s) for x, s in reversed(rear_r)] + [(-x, s) for x, s in rear_r[1:]]
        ctl = _triple_poly(rear_rl + front_pts, sharp_idx=(0, len(rear_rl) - 1, len(rear_rl), len(rear_rl) + len(front_pts) - 1), d=0.0030)
        pts = bspline_closed(ctl, 2)
        rings_ls.append([(float(p[0]), float(p[1]), float(zv)) for p in pts])
    build_loft_volume("Inner_Legshield", rings_ls, "Plastic_MatteBlack", sharp_angle=36.0, box_uv_scale=6.0)

    # Local helper frame flush against legshield rear face at (x, z)
    def ls_xf(x, z, s_off=0.0):
        return Matrix.Translation(B(x, _legshield_s(abs(x), z) + s_off, z)) @ Euler((math.radians(slope_deg), 0.0, 0.0), "XYZ").to_matrix().to_4x4()

    bm_sk = bmesh.new()   # Piano_Black trim & SmartKey bezel
    bm_sg = bmesh.new()   # SmartKey_Glow cyan ring
    bm_ch = bmesh.new()   # Chrome hook & accents
    bm_dk = bmesh.new()   # Plastic_MatteBlack pocket bezels & switches
    bm_ds = bmesh.new()   # Dark_Steel machined bezel rings
    bm_br = bmesh.new()   # Exhaust_Bore deep recessed cavities/seams

    # 2. Smart Key rotary console (+X right side, slimmed cleanly inside hw=0.174!)
    xf_sk = ls_xf(0.068, 0.740, 0.0)
    # Contoured Piano_Black escutcheon base housing
    _add_local_box(bm_sk, xf_sk, (0.0, -0.006, 0.0), (0.052, 0.022, 0.088), bev=0.007)
    _add_local_box(bm_ds, xf_sk, (0.0, -0.015, 0.012), (0.044, 0.008, 0.046), bev=0.005)
    # Machined recessed dial collar around hollow cyan ring
    ring_pts_ds = [Vector((math.cos(a) * 0.0205, -0.018, 0.013 + math.sin(a) * 0.0205)) for a in np.linspace(0, math.tau, 24, endpoint=False)]
    _add_local_tube(bm_ds, xf_sk, ring_pts_ds, ellipse_2d(0.0032, 0.0028, 8), closed=True, up_hint=Vector((0, -1, 0)))
    # Crisp thin hollow cyan SmartKey_GlowRing nestled cleanly inside collar
    ring_pts_sg = [Vector((math.cos(a) * 0.0168, -0.0195, 0.013 + math.sin(a) * 0.0168)) for a in np.linspace(0, math.tau, 28, endpoint=False)]
    _add_local_tube(bm_sg, xf_sk, ring_pts_sg, ellipse_2d(0.0023, 0.0022, 8), closed=True, up_hint=Vector((0, -1, 0)))
    # Dark recessed rotary well + knob + sculpted T-bar turning blade + chrome stripe
    _add_local_cyl(bm_br, xf_sk, (0.0, -0.012, 0.013), (0.0, -0.019, 0.013), 0.0148, seg=22)
    _add_local_cyl(bm_dk, xf_sk, (0.0, -0.016, 0.013), (0.0, -0.028, 0.013), 0.0122, seg=20, r2=0.0110)
    _add_local_box(bm_dk, xf_sk, (0.0, -0.029, 0.013), (0.0072, 0.008, 0.024), bev=0.0018)
    _add_local_box(bm_ch, xf_sk, (0.0, -0.0332, 0.017), (0.0028, 0.0018, 0.009), bev=0.0005)
    # Recessed split SEAT / FUEL rocker switch + divider seam + emergency key cap
    _add_local_box(bm_br, xf_sk, (-0.006, -0.0165, -0.024), (0.028, 0.006, 0.026), bev=0.002)
    _add_local_box(bm_dk, xf_sk, (-0.006, -0.0195, -0.018), (0.023, 0.006, 0.0105), bev=0.0015)
    _add_local_box(bm_dk, xf_sk, (-0.006, -0.0195, -0.030), (0.023, 0.006, 0.0105), bev=0.0015)
    _add_local_box(bm_ch, xf_sk, (-0.006, -0.0226, -0.018), (0.010, 0.0010, 0.0018), bev=0.0003)
    _add_local_box(bm_ch, xf_sk, (-0.006, -0.0226, -0.030), (0.010, 0.0010, 0.0018), bev=0.0003)
    _add_local_box(bm_dk, xf_sk, (0.017, -0.0175, -0.024), (0.010, 0.006, 0.022), bev=0.002)

    # 3. Flush LEFT closed USB glovebox hatch (-X side, conformed to slim hw=0.174!)
    xf_gl = ls_xf(-0.096, 0.625, 0.0) @ Euler((0.0, 0.0, math.radians(3.0)), "XYZ").to_matrix().to_4x4()
    # Outer molded surround bezel flush to legshield + dark perimeter gap recess + flush hinged door
    _add_local_box(bm_dk, xf_gl, (0.0, -0.003, 0.0), (0.092, 0.014, 0.128), bev=0.005)
    _add_local_box(bm_br, xf_gl, (0.0, -0.0078, 0.0), (0.080, 0.007, 0.116), bev=0.003)
    _add_local_box(bm_dk, xf_gl, (0.0, -0.0110, -0.001), (0.074, 0.009, 0.109), bev=0.004)
    # Recessed finger-pull latch pocket at top center + beveled piano-black pull tab + USB chrome bar
    _add_local_box(bm_br, xf_gl, (0.0, -0.0142, 0.032), (0.044, 0.005, 0.016), bev=0.002)
    _add_local_box(bm_sk, xf_gl, (0.0, -0.0160, 0.037), (0.038, 0.005, 0.0070), bev=0.0018)
    _add_local_box(bm_ch, xf_gl, (0.0, -0.0160, 0.018), (0.013, 0.0018, 0.0022), bev=0.0004)

    # 4. Open RIGHT bottle pocket (+X side, thick beveled U-shaped lip bezel + deep recessed dark cavity!)
    xf_bp = ls_xf(0.106, 0.598, 0.0) @ Euler((0.0, 0.0, math.radians(-3.0)), "XYZ").to_matrix().to_4x4()
    # Deep dark recessed pocket wall backing flush on legshield
    _add_local_box(bm_br, xf_bp, (0.0, -0.0035, -0.002), (0.072, 0.009, 0.102), bev=0.003)
    # Thick molded beveled outer U-lip bezel framing left, right, bottom, and upper rear lip!
    _add_local_box(bm_dk, xf_bp, (-0.039, -0.012, -0.004), (0.015, 0.026, 0.112), bev=0.005)
    _add_local_box(bm_dk, xf_bp, (0.039, -0.012, -0.004), (0.015, 0.026, 0.112), bev=0.005)
    _add_local_box(bm_dk, xf_bp, (0.0, -0.014, -0.054), (0.090, 0.030, 0.018), bev=0.005)
    # Slight contoured outer bottle-retaining collar rail across front of open mouth
    lip_pts = catmull([Vector((-0.039, -0.024, 0.012)), Vector((-0.032, -0.032, -0.034)),
                       Vector((0.0, -0.034, -0.042)), Vector((0.032, -0.032, -0.034)),
                       Vector((0.039, -0.024, 0.012))], 4)
    _add_local_tube(bm_dk, xf_bp, lip_pts, rounded_rect_2d(0.010, 0.014, 0.003, 2), up_hint=Vector((0, -1, 0)))

    # 5. Crisp folding chrome bag hook on central spine (recessed pocket plate + hinge pin + flat chamfered J-hook!)
    xf_hk = ls_xf(0.0, 0.625, 0.0)
    _add_local_box(bm_dk, xf_hk, (0.0, -0.004, -0.004), (0.036, 0.012, 0.068), bev=0.004)
    _add_local_box(bm_br, xf_hk, (0.0, -0.009, -0.004), (0.024, 0.006, 0.054), bev=0.003)
    _add_local_cyl(bm_ch, xf_hk, (-0.013, -0.012, 0.016), (0.013, -0.012, 0.016), 0.0038, seg=12)
    hook_pts = catmull([
        Vector((0.0, -0.012, 0.016)),
        Vector((0.0, -0.032, 0.012)),
        Vector((0.0, -0.038, -0.012)),
        Vector((0.0, -0.028, -0.030)),
        Vector((0.0, -0.015, -0.025)),
    ], 5)
    _add_local_tube(bm_ch, xf_hk, hook_pts, rounded_rect_2d(0.0095, 0.0048, 0.0018, 2), up_hint=Vector((1, 0, 0)))

    # Subtle molded legshield collar trim around steering neck entry (z=0.785)
    xf_col = ls_xf(0.0, 0.788, 0.0)
    _add_local_cyl(bm_dk, xf_col, (0.0, 0.004, 0.0), (0.0, -0.018, 0.006), 0.044, seg=20, r2=0.038)

    new_obj("SmartKey_Console", bm_sk, "Piano_Black", sharp_angle=36.0)
    new_obj("SmartKey_GlowRing", bm_sg, "SmartKey_Glow", sharp_angle=45.0)
    new_obj("Cockpit_ChromeHook", bm_ch, "Chrome", sharp_angle=40.0)
    new_obj("Glove_Pockets", bm_dk, "Plastic_MatteBlack", sharp_angle=36.0)
    new_obj("Cockpit_Hardware", bm_ds, "Dark_Steel", sharp_angle=38.0)
    new_obj("Cockpit_Recesses", bm_br, "Exhaust_Bore", sharp_angle=42.0)


def build_steer_assembly():
    """All steerable components transformed precisely into STEER_EMPTY's +26.5° tilted coordinate frame."""
    def add_mesh_steer(name, bm_world, mat, **kw):
        for v in bm_world.verts:
            v.co = to_steer(v.co)
        return new_obj(name, bm_world, mat, parent=common.STATE["STEER_EMPTY"], **kw)

    # 1. Telescopic Front Fork — STRAIGHT 26.5° axis (0.00 deg bend!)
    bm_ch = bmesh.new()
    bm_sl = bmesh.new()
    bm_rb = bmesh.new()
    s_top = s_steer_axis(0.68)
    z_mid = R_F + 0.22
    t_mid = (z_mid - R_F) / (0.68 - R_F)
    for sx in (1.0, -1.0):
        p_top = B(sx * 0.082, s_top - 0.032, 0.68)
        p_ax = B(sx * 0.082, 0.0, R_F)
        p_mid = p_ax.lerp(p_top, t_mid)
        if sx > 0:
            v1 = (p_top - p_mid).normalized()
            v2 = (p_mid - p_ax).normalized()
            bend_deg = math.degrees(math.acos(max(-1.0, min(1.0, v1.dot(v2)))))
            print(f"[FORK] straightness check: bend = {bend_deg:.2f} deg (p_mid t={t_mid:.3f})")
        add_cyl(bm_ch, p_top, p_mid, 0.0155, seg=18)
        add_cyl(bm_rb, p_mid + Vector((0, 0, 0.016)), p_mid - Vector((0, 0, 0.012)), 0.0235, seg=18)
        add_cyl(bm_sl, p_mid, p_ax - Vector((0, 0, 0.018)), 0.0218, seg=18, r2=0.0205)
        add_box(bm_sl, p_ax, (0.032, 0.048, 0.056), (0, 0, 0), bev=0.006)
        add_cyl(bm_ch, p_ax + Vector((sx * 0.018, 0, 0)), p_ax + Vector((sx * 0.024, 0, 0)), 0.0085, seg=6)
    # Triple clamp & internal steering stem tube
    add_box(bm_sl, B(0.0, s_steer_axis(0.60) - 0.020, 0.60), (0.200, 0.068, 0.032), (-CASTER_DEG, 0, 0), bev=0.006)
    add_cyl(bm_sl, B(0.0, s_steer_axis(0.59), 0.59), B(0.0, s_steer_axis(0.92), 0.92), 0.019, seg=16)
    add_mesh_steer("Fork_Stanchions_Chrome", bm_ch, "Chrome", sharp_angle=45.0)
    add_mesh_steer("Fork_Sliders", bm_sl, "Dark_Steel", sharp_angle=40.0)
    add_mesh_steer("Fork_Dust_Seals", bm_rb, "Rubber_Grip", sharp_angle=45.0)

    # 2. Authentic smooth rounded-nose Front_Mudguard hugging 100/80-14 tire tightly w/ fork-guard side legs
    # (Matches click160_abs_2022.jpg, click160_std_2022.jpg & vario_abs_01.jpg — ZERO diamond beak!)
    bm_fg = bmesh.new()
    angs_deg = np.linspace(14.0, 148.0, 32)
    us = np.array([-1.0, -0.84, -0.68, -0.54, -0.36, -0.18, 0.0, 0.18, 0.36, 0.54, 0.68, 0.84, 1.0])
    ak_w = [14.0, 26.0, 44.0, 66.0, 88.0, 112.0, 134.0, 148.0]
    w_vals = [0.038, 0.060, 0.074, 0.084, 0.088, 0.088, 0.076, 0.060]
    ak_leg = [14.0, 42.0, 68.0, 92.0, 114.0, 130.0, 148.0]
    leg_vals = [0.008, 0.018, 0.056, 0.106, 0.088, 0.030, 0.012]
    grid_fg = []
    for ad in angs_deg:
        a = math.radians(float(ad))
        hw = float(pchip(ak_w, w_vals, ad)[0])
        wing_drop = float(pchip(ak_leg, leg_vals, ad)[0])
        row = []
        for u in us:
            au = abs(float(u))
            if au <= 0.54:
                t_d = au / 0.54
                x_val = (1.0 if u >= 0 else -1.0) * hw * (0.76 * t_d)
                z_drop = 0.018 * (t_d ** 1.75)
                crest = 0.003 * (1.0 - t_d ** 2)
            else:
                t_w = (au - 0.54) / 0.46
                x_val = (1.0 if u >= 0 else -1.0) * hw * (0.76 + 0.24 * (t_w ** 0.85))
                z_drop = 0.018 + (0.012 + wing_drop) * (t_w ** 1.05)
                crest = 0.0
            rad = R_F + 0.022 + crest - z_drop
            row.append(B(x_val, -math.cos(a) * rad, R_F + math.sin(a) * rad))
        grid_fg.append(row)
    add_grid_surface(bm_fg, grid_fg, outward_ref=Vector((0, 0.1, 1)), crease_cols=(3, 9))
    add_mesh_steer("Front_Mudguard", bm_fg, "Paint_MatteWhite", solidify=0.0045, bevel=0.001, bevel_seg=1, subsurf=1, sharp_angle=38.0)

    # 3. Stationary front Nissin gold-bronze brake caliper (LEFT SIDE -X!) + ABS speed sensor + brake hose!
    # Preserves clean outer -X face at (-0.080, s=0.088, z=R_F+0.042) for nissin_white decal!
    bm_cal = bmesh.new()
    bm_bolt = bmesh.new()
    add_box(bm_cal, B(-0.056, 0.088, R_F + 0.042), (0.048, 0.068, 0.095), (-22, 0, 0), bev=0.010)
    for dz in (-0.022, 0.022):
        add_cyl(bm_bolt, B(-0.080, 0.092, R_F + 0.042 + dz), B(-0.087, 0.092, R_F + 0.042 + dz), 0.010, seg=12)
    add_box(bm_bolt, B(-0.068, 0.052, R_F - 0.015), (0.016, 0.028, 0.022), (0, 0, 0), bev=0.003)
    add_mesh_steer("Front_Caliper_Nissin", bm_cal, "Caliper_Gold", sharp_angle=38.0)
    add_mesh_steer("Front_Caliper_Hardware", bm_bolt, "Chrome", sharp_angle=45.0)

    bm_hs = bmesh.new()
    hose = catmull([
        B(-0.064, 0.088, R_F + 0.085),
        B(-0.095, 0.085, R_F + 0.24),
        B(-0.096, s_steer_axis(0.68) - 0.01, 0.68),
        B(-0.075, s_steer_axis(0.92) - 0.01, 0.92),
        B(0.115, s_steer_axis(0.96) + 0.01, 0.96),
    ], 6)
    add_tube(bm_hs, hose, ellipse_2d(0.0042, 0.0042, 8))
    add_mesh_steer("Front_Brake_Hose", bm_hs, "Rubber_Grip", sharp_angle=45.0)

    # 4. Low, Wide Honda Vario 160 Handlebar Head Assembly (L-shaped white panels flanking black diamond visor!)
    s0 = s_steer_axis(0.975)

    # 4A. Short compact Steering_Neck_Shroud tucked snugly between upper cowl & lower batok (z=0.80..0.955)
    zk_nk = [0.800, 0.855, 0.905, 0.955]
    nk_vals = np.array([
        [0.052, s_steer_axis(0.800) - 0.044, s_steer_axis(0.800) + 0.028],
        [0.068, s_steer_axis(0.855) - 0.050, s_steer_axis(0.855) + 0.036],
        [0.084, s_steer_axis(0.905) - 0.054, s_steer_axis(0.905) + 0.042],
        [0.098, s_steer_axis(0.955) - 0.058, s_steer_axis(0.955) + 0.046],
    ])
    rings_nk = []
    for zv in np.linspace(zk_nk[0], zk_nk[-1], 16):
        hw, sf, sr = pchip(zk_nk, nk_vals, zv)[0]
        ctl_raw = [
            (0.0, sf), (hw * 0.72, sf + 0.006), (hw, sf + 0.020),
            (hw * 0.92, sr - 0.014), (hw * 0.54, sr), (0.0, sr + 0.004),
            (-hw * 0.54, sr), (-hw * 0.92, sr - 0.014), (-hw, sf + 0.020), (-hw * 0.72, sf + 0.006),
        ]
        ctl = _triple_poly(ctl_raw, sharp_idx=(2, 3, 7, 8), d=0.0028)
        pts = bspline_closed(ctl, 3)
        rings_nk.append([(float(p[0]), float(p[1]), float(zv)) for p in pts])
    build_loft_volume("Steering_Neck_Shroud", rings_nk, "Plastic_MatteBlack", parent=common.STATE["STEER_EMPTY"], to_local=to_steer, sharp_angle=36.0)

    # 4B. Low wide diamond-V glossy Piano_Black Handlebar_Visor_Piano (z=0.905..1.055!)
    zk_cv = [0.905, 0.935, 0.975, 1.012, 1.036, 1.055]
    cv_vals = np.array([
        [0.024, s0 - 0.112, s0 - 0.090, s0 - 0.072, 0.003],
        [0.056, s0 - 0.128, s0 - 0.096, s0 - 0.068, 0.006],
        [0.084, s0 - 0.132, s0 - 0.094, s0 - 0.062, 0.006],
        [0.094, s0 - 0.110, s0 - 0.078, s0 - 0.052, 0.003],
        [0.086, s0 - 0.088, s0 - 0.064, s0 - 0.042, 0.001],
        [0.068, s0 - 0.072, s0 - 0.052, s0 - 0.032, 0.000],
    ])
    rings_cv = []
    for zv in np.linspace(zk_cv[0], zk_cv[-1], 22):
        hw, sfc, sfe, sr, vrd = pchip(zk_cv, cv_vals, zv)[0]
        ctl_raw = [
            (0.0, sfc - vrd),
            (hw * 0.34, sfc * 0.88 + sfe * 0.12 - vrd * 0.35),
            (hw * 0.66, sfc * 0.64 + sfe * 0.36),
            (hw, sfe),
            (hw * 0.94, sr),
            (0.0, sr - 0.001),
            (-hw * 0.94, sr),
            (-hw, sfe),
            (-hw * 0.66, sfc * 0.64 + sfe * 0.36),
            (-hw * 0.34, sfc * 0.88 + sfe * 0.12 - vrd * 0.35),
        ]
        ctl = _triple_poly(ctl_raw, sharp_idx=(0, 2, 3, 4, 6, 7, 8), d=0.0022)
        pts = bspline_closed(ctl, 3)
        rings_cv.append([(float(p[0]), float(p[1]), float(zv)) for p in pts])
    build_loft_volume("Handlebar_Visor_Piano", rings_cv, "Piano_Black", parent=common.STATE["STEER_EMPTY"], to_local=to_steer, sharp_angle=30.0)

    # 4C. Authentic L-shaped white Handlebar_Cowl_White cheeks flanking black diamond visor (build_panel_cage!)
    # Matches vario_abs_01.jpg & click160_abs_2022.jpg: broad horizontal arm extending outward + lower L-leg!
    bv = [
        (0.072, s0 - 0.068, 1.032),  # 0: top inner against visor brow
        (0.118, s0 - 0.056, 1.028),  # 1: top mid
        (0.174, s0 - 0.022, 1.012),  # 2: top outer arm reaching mirror stem base
        (0.206, s0 + 0.004, 0.996),  # 3: outer tip upper
        (0.204, s0 + 0.004, 0.968),  # 4: outer tip lower
        (0.158, s0 - 0.032, 0.966),  # 5: L-elbow inner notch!
        (0.122, s0 - 0.058, 0.922),  # 6: lower cheek sweeping down beside visor
        (0.058, s0 - 0.078, 0.916),  # 7: bottom inner tucking beside visor chin
        (0.088, s0 - 0.076, 0.978),  # 8: crowned mid crease vertex (+forward bulge!)
        (0.156, s0 - 0.034, 0.992),  # 9: outer arm mid ridge
    ]
    bq = [
        (0, 1, 9, 8),
        (1, 2, 3, 9),
        (9, 3, 4, 5),
        (8, 9, 5, 6),
        (0, 8, 6, 7),
    ]
    bc = {
        (0, 1): 0.85, (1, 2): 0.9, (2, 3): 0.9, (3, 4): 0.95,
        (4, 5): 0.9, (5, 6): 0.9, (6, 7): 0.9, (7, 0): 0.9,
        (8, 9): 0.80, (5, 9): 0.55,
    }
    build_panel_cage(
        "Handlebar_Cowl_White", bv, bq, bc, "Paint_MatteWhite",
        mirror=True, subsurf=2, solidify=0.0038, bevel=0.0012,
        outward_ref=(0.25, 0.94, 0.18), parent=common.STATE["STEER_EMPTY"], to_local=to_steer,
    )

    # 4D. Contoured watertight Handlebar_Cowl_Rear pod tucked lower & wider (zero helmet hump!)
    zk_cr = [0.915, 0.945, 0.978, 1.008, 1.032, 1.048]
    # [half_w, sf_front, sr_rear]
    cr_vals = np.array([
        [0.056, s0 - 0.072, s0 + 0.022],
        [0.104, s0 - 0.064, s0 + 0.036],
        [0.128, s0 - 0.056, s0 + 0.044],
        [0.120, s0 - 0.048, s0 + 0.026],
        [0.098, s0 - 0.038, s0 + 0.012],
        [0.072, s0 - 0.028, s0 + 0.002],
    ])
    rings_cr = []
    for zv in np.linspace(zk_cr[0], zk_cr[-1], 24):
        hw, sf, sr = pchip(zk_cr, cr_vals, zv)[0]
        ctl_raw = [
            (0.0, sf), (hw * 0.68, sf + 0.006), (hw, sf + 0.024),
            (hw * 0.96, sr - 0.012), (hw * 0.68, sr), (0.0, sr + 0.002),
            (-hw * 0.68, sr), (-hw * 0.96, sr - 0.012), (-hw, sf + 0.024), (-hw * 0.68, sf + 0.006),
        ]
        ctl = _triple_poly(ctl_raw, sharp_idx=(2, 3, 7, 8), d=0.0026)
        pts = bspline_closed(ctl, 3)
        rings_cr.append([(float(p[0]), float(p[1]), float(zv)) for p in pts])
    build_loft_volume("Handlebar_Cowl_Rear", rings_cr, "Plastic_MatteBlack",
                      parent=common.STATE["STEER_EMPTY"], to_local=to_steer, sharp_angle=34.0)

    # Anti-glare recessed hood bezel tightly framing Speedometer_LCD (zero screen obstruction!)
    bm_bz = bmesh.new()
    R_lcd = Euler((math.radians(-32), 0.0, 0.0), "XYZ").to_matrix()
    ctr_lcd = B(0.0, s0 + 0.034, 1.015)
    xf_lcd = Matrix.Translation(ctr_lcd) @ R_lcd.to_4x4()
    _add_local_box(bm_bz, xf_lcd, (0.0, 0.004, 0.044), (0.168, 0.038, 0.013), bev=0.003)   # Top hood brow
    _add_local_box(bm_bz, xf_lcd, (0.0, 0.006, -0.043), (0.168, 0.028, 0.012), bev=0.003)  # Bottom lip
    _add_local_box(bm_bz, xf_lcd, (-0.080, 0.005, 0.0), (0.014, 0.032, 0.088), bev=0.003)  # Left cheek
    _add_local_box(bm_bz, xf_lcd, (0.080, 0.005, 0.0), (0.014, 0.032, 0.088), bev=0.003)   # Right cheek
    # Rear bridge fairing bars seamlessly uniting LCD pod to handlebar tube/white cheeks
    for sx in (1.0, -1.0):
        add_box(bm_bz, B(sx * 0.140, s0 - 0.002, 0.986), (0.095, 0.044, 0.052), (-22, 0, sx * -16), bev=0.008)
    add_mesh_steer("Speedometer_Bezel_Pod", bm_bz, "Plastic_MatteBlack", sharp_angle=36.0)

    # Negative-LCD Speedometer screen plane mapped to display.png (crisp & unobstructed!)
    bm_lcd = bmesh.new()
    uv = bm_lcd.loops.layers.uv.verify()
    lw, lh = 0.146 * 0.5, 0.073 * 0.5
    corners = [(-lw, -lh, 0.0, 0.0), (lw, -lh, 1.0, 0.0), (lw, lh, 1.0, 1.0), (-lw, lh, 0.0, 1.0)]
    vs = [bm_lcd.verts.new(ctr_lcd + R_lcd @ Vector((cx, 0.0, cz))) for cx, cz, _, _ in corners]
    f = bm_lcd.faces.new(vs)
    for loop, (_, _, u, v) in zip(f.loops, corners):
        loop[uv].uv = (u, v)
    add_mesh_steer("Speedometer_LCD", bm_lcd, "Display_LCD", sharp_angle=60.0)

    # 5. Handlebars, flanged rubber grips, bar-end weights, switchgear, master cylinder w/ sight glass!
    bm_hb = bmesh.new()
    bm_gr = bmesh.new()
    bm_sw = bmesh.new()
    bm_bt = bmesh.new()
    bm_lv = bmesh.new()
    bm_mc = bmesh.new()   # Master cylinder reservoir + screws
    bm_sgw = bmesh.new()  # Amber sight glass fluid window (Caliper_Gold)
    bm_hw = bmesh.new()   # Chrome screws/pivot bolts/locknuts
    for sx in (1.0, -1.0):
        pts = catmull([B(0.0, s0, 0.968), B(sx * 0.125, s0 + 0.012, 0.978), B(sx * 0.225, s0 + 0.056, 0.992), B(sx * 0.328, s0 + 0.098, 0.978)], 5)
        add_tube(bm_hb, pts, ellipse_2d(0.011, 0.011, 12))
        d = (pts[-1] - pts[-2]).normalized()
        # Stepped inner flange collar + grip + chamfered bar-end weight w/ screw recess
        add_cyl(bm_gr, pts[-1] - d * 0.121, pts[-1] - d * 0.111, 0.0235, seg=20)
        add_cyl(bm_gr, pts[-1] - d * 0.112, pts[-1] + d * 0.004, 0.0175, seg=20)
        add_cyl(bm_hb, pts[-1] + d * 0.004, pts[-1] + d * 0.020, 0.0188, seg=18)
        add_cyl(bm_hb, pts[-1] + d * 0.020, pts[-1] + d * 0.026, 0.0165, seg=18)
        add_cyl(bm_hw, pts[-1] + d * 0.025, pts[-1] + d * 0.0275, 0.0048, seg=10)
        # Switchgear pod
        sw = pts[-1] - d * 0.145
        add_box(bm_sw, sw, (0.048, 0.044, 0.048), (0, 0, sx * -18), bev=0.007)
        if sx > 0:
            # Right: Idling Stop rocker + Starter button + detailed Brake Master Cylinder & fluid sight glass (f_11.png!)
            add_box(bm_bt, sw + Vector((0.0, -0.023, -0.010)), (0.016, 0.008, 0.010), (0, 0, -18), bev=0.002)
            add_box(bm_sw, sw + Vector((0.0, -0.022, 0.012)), (0.018, 0.008, 0.012), (0, 0, -18), bev=0.002)
            mc_c = sw + Vector((-0.036, 0.010, 0.028))
            xf_mc = Matrix.Translation(mc_c) @ Euler((0.0, 0.0, math.radians(-18)), "XYZ").to_matrix().to_4x4()
            _add_local_box(bm_mc, xf_mc, (0.0, 0.0, 0.0), (0.046, 0.034, 0.032), bev=0.004)
            _add_local_box(bm_mc, xf_mc, (0.0, 0.0, 0.018), (0.048, 0.036, 0.007), bev=0.002)
            for dx_s in (-0.017, 0.017):
                _add_local_cyl(bm_hw, xf_mc, (dx_s, 0.0, 0.020), (dx_s, 0.0, 0.023), 0.0028, seg=8)
            # Circular fluid sight glass window facing rider (-Y)!
            _add_local_cyl(bm_mc, xf_mc, (-0.004, -0.016, 0.002), (-0.004, -0.0195, 0.002), 0.0088, seg=16)
            _add_local_cyl(bm_sgw, xf_mc, (-0.004, -0.0182, 0.002), (-0.004, -0.0202, 0.002), 0.0066, seg=16)
        else:
            # Left: Horn / Turn / Hi-Lo buttons
            add_box(bm_bt, sw + Vector((0.0, -0.023, -0.008)), (0.016, 0.008, 0.010), (0, 0, 18), bev=0.002)
            add_box(bm_sw, sw + Vector((0.0, -0.022, 0.012)), (0.016, 0.008, 0.011), (0, 0, 18), bev=0.002)
        # Curved brake lever perch + chrome pivot bolt + ball-end tip (cleanly forward & below white cheeks!)
        perch = sw + Vector((sx * -0.020, 0.030, -0.012))
        add_cyl(bm_hw, perch + Vector((0, 0, 0.010)), perch + Vector((0, 0, 0.016)), 0.0068, seg=6)
        lv_pts = catmull([perch + Vector((0, 0.006, 0.0)), sw + Vector((sx * 0.055, 0.070, -0.018)), sw + Vector((sx * 0.132, 0.064, -0.022))], 5)
        add_tube(bm_lv, lv_pts, rounded_rect_2d(0.010, 0.0055, 0.002, 2))
        add_cyl(bm_lv, lv_pts[-1] - Vector((0, 0, 0.006)), lv_pts[-1] + Vector((0, 0, 0.006)), 0.0085, seg=12)
    add_mesh_steer("Handlebars_And_Weights", bm_hb, "Dark_Steel", sharp_angle=42.0)
    add_mesh_steer("Handlebar_Grips", bm_gr, "Rubber_Grip", sharp_angle=45.0)
    add_mesh_steer("Switchgear_Pods", bm_sw, "Plastic_MatteBlack", sharp_angle=38.0)
    add_mesh_steer("Switch_Buttons", bm_bt, "LED_Amber", sharp_angle=45.0)
    add_mesh_steer("Brake_Levers", bm_lv, "Brushed_Alu", sharp_angle=45.0)
    add_mesh_steer("Brake_Master_Cylinder", bm_mc, "Dark_Steel", sharp_angle=36.0)
    add_mesh_steer("Brake_Sight_Glass", bm_sgw, "Caliper_Gold", sharp_angle=45.0)

    # 6. Pentagonal Vario 160 mirrors w/ ribbed rubber dust boots & chrome hex locknuts (exact f_11.png!)
    bm_ms = bmesh.new()
    bm_mb = bmesh.new()  # Rubber boots
    bm_mg = bmesh.new()
    for sx in (1.0, -1.0):
        base = B(sx * 0.194, s0 + 0.048, 1.008)
        mid = B(sx * 0.240, s0 + 0.036, 1.115)
        head = B(sx * 0.285, s0 + 0.048, 1.215)
        stalk_pts = catmull([base, mid, head], 5)
        add_tube(bm_ms, stalk_pts, ellipse_2d(0.0052, 0.0052, 10))
        # Stacked chrome hex locknuts at stalk mount (f_11.png!)
        add_cyl(bm_hw, base - Vector((0, 0, 0.006)), base + Vector((0, 0, 0.008)), 0.0095, seg=6)
        add_cyl(bm_hw, base + Vector((0, 0, 0.008)), base + Vector((0, 0, 0.020)), 0.0088, seg=6)
        # Flared ribbed rubber dust boot above locknuts + tapered upper stalk sleeve boot (f_11.png!)
        add_cyl(bm_mb, base + Vector((0, 0, 0.019)), base + Vector((sx * 0.005, 0.0, 0.038)), 0.0128, seg=12, r2=0.0098)
        add_cyl(bm_mb, base + Vector((sx * 0.005, 0.0, 0.038)), base + Vector((sx * 0.010, -0.002, 0.056)), 0.0106, seg=12, r2=0.0074)
        sl_pts = [
            mid - Vector((sx * 0.009, 0.002, 0.020)),
            mid - Vector((sx * 0.005, 0.001, 0.012)),
            mid + Vector((sx * 0.005, 0.001, 0.014)),
            mid + Vector((sx * 0.009, 0.002, 0.024)),
        ]
        add_tube(bm_mb, sl_pts, ellipse_2d(1.0, 1.0, 12), scale_list=[0.0066, 0.0088, 0.0086, 0.0062])
        # Sharp pentagonal fairing shell
        mh = [
            Vector((-0.058, 0.0, -0.024)), Vector((-0.018, 0.0, -0.038)), Vector((0.056, 0.0, -0.020)),
            Vector((0.068, 0.0, 0.018)), Vector((0.005, 0.0, 0.042)), Vector((-0.054, 0.0, 0.022)),
        ]
        R_m = Euler((math.radians(6), math.radians(sx * -8), math.radians(sx * -12)), "XYZ").to_matrix()
        v_f = [bm_ms.verts.new(head + R_m @ (Vector((p.x * sx, 0.022, p.z)) * 0.85)) for p in mh]
        v_b = [bm_ms.verts.new(head + R_m @ Vector((p.x * sx, -0.012, p.z))) for p in mh]
        k = len(mh)
        bm_ms.faces.new(v_f if sx > 0 else v_f[::-1])
        bm_ms.faces.new(v_b[::-1] if sx > 0 else v_b)
        for i in range(k):
            inext = (i + 1) % k
            quad = (v_f[i], v_f[inext], v_b[inext], v_b[i])
            bm_ms.faces.new(quad if sx < 0 else quad[::-1])
        vg = [bm_mg.verts.new(head + R_m @ Vector((p.x * sx * 0.88, -0.014, p.z * 0.88))) for p in mh]
        bm_mg.faces.new(vg[::-1] if sx > 0 else vg)
    add_mesh_steer("Handlebar_Hardware", bm_hw, "Chrome", sharp_angle=45.0)
    add_mesh_steer("Mirrors_Housing", bm_ms, "Plastic_MatteBlack", bevel=0.003, bevel_seg=1, sharp_angle=38.0)
    add_mesh_steer("Mirrors_Boots", bm_mb, "Rubber_Grip", sharp_angle=45.0)
    add_mesh_steer("Mirrors_Glass", bm_mg, "Mirror_Glass", sharp_angle=50.0)

    # 7. Front Wheel (100/80-14) parented to STEER_EMPTY, disc on LEFT side (-1) + ABS tone ring!
    local_wf = STEER_INV @ Matrix.Translation(B(0.0, 0.0, R_F))
    build_wheel("Wheel_F", R_F, W_F, RIM_R, "Tyre_F", disc_side=-1, disc_r=0.110, abs_ring=True,
                parent=common.STATE["STEER_EMPTY"], local_mat=local_wf)


def build_powertrain_and_stands():
    # 1. Rear Wheel (120/70-14) at rear axle, disc on RIGHT side (+1) — NO ABS tone ring on rear
    build_wheel("Wheel_R", R_R, W_R, RIM_R, "Tyre_R", disc_side=+1, disc_r=0.095, abs_ring=False,
                parent=None, local_mat=Matrix.Translation(B(0.0, WB, R_R)))

    # 2. Left CVT transmission housing w/ recessed perimeter groove, 10 bolt bosses & sculpted rear kick-boss! (f_03.png!)
    bm_cvt = bmesh.new()
    bm_cov = bmesh.new()
    bm_blt = bmesh.new()

    def capsule_sz(s0, z0, r0, s1, z1, r1, n=14):
        ang = np.linspace(math.radians(90), math.radians(270), n)
        p1 = [(s0 + math.cos(a) * r0, z0 + math.sin(a) * r0) for a in ang]
        ang2 = np.linspace(math.radians(-90), math.radians(90), n)
        p2 = [(s1 + math.cos(a) * r1, z1 + math.sin(a) * r1) for a in ang2]
        return p1 + p2

    # Main cast housing + recessed perimeter step groove collar
    add_extruded_poly_yz(bm_cvt, capsule_sz(0.84, R_R + 0.055, 0.096, WB, R_R, 0.100, 14), -0.172, -0.088)
    add_extruded_poly_yz(bm_cvt, capsule_sz(0.845, R_R + 0.055, 0.084, WB - 0.008, R_R + 0.002, 0.086, 14), -0.177, -0.170)
    # Forward CVT air-cooling intake scoop duct on leading edge
    add_box(bm_cvt, B(-0.158, 0.768, R_R + 0.068), (0.048, 0.058, 0.072), (10, 0, 8), bev=0.008)
    # Stepped Gunmetal_CVT cover leaving ~3mm recessed dark seam groove around perimeter!
    add_extruded_poly_yz(bm_cov, capsule_sz(0.85, R_R + 0.055, 0.075, WB - 0.012, R_R + 0.004, 0.077, 14), -0.186, -0.175)
    # Sculpted raised rear clutch kick-boss contour + front variator dome + crisp horizontal styling rib
    add_cyl(bm_cov, B(-0.184, WB - 0.012, R_R + 0.004), B(-0.194, WB - 0.012, R_R + 0.004), 0.052, seg=22, r2=0.046)
    add_cyl(bm_cvt, B(-0.192, WB - 0.012, R_R + 0.004), B(-0.197, WB - 0.012, R_R + 0.004), 0.024, seg=18)
    add_cyl(bm_cov, B(-0.184, 0.855, R_R + 0.055), B(-0.192, 0.855, R_R + 0.055), 0.048, seg=22, r2=0.042)
    add_box(bm_cov, B(-0.189, 1.06, R_R + 0.030), (0.009, 0.255, 0.018), (-7.2, 0, 0), bev=0.004)
    # 10 raised cast bolt bosses + recessed chrome hex bolts around perimeter flange!
    for k in range(6):
        a = k * math.tau / 6.0
        bs, bz = WB + 0.088 * math.cos(a), R_R + 0.088 * math.sin(a)
        add_cyl(bm_cvt, B(-0.172, bs, bz), B(-0.185, bs, bz), 0.0095, seg=12)
        add_cyl(bm_blt, B(-0.184, bs, bz), B(-0.191, bs, bz), 0.0052, seg=6)
    for k in range(4):
        a = k * math.tau / 4.0 + 0.4
        bs, bz = 0.85 + 0.080 * math.cos(a), R_R + 0.055 + 0.080 * math.sin(a)
        add_cyl(bm_cvt, B(-0.172, bs, bz), B(-0.185, bs, bz), 0.0095, seg=12)
        add_cyl(bm_blt, B(-0.184, bs, bz), B(-0.191, bs, bz), 0.0052, seg=6)
    new_obj("CVT_Housing", bm_cvt, "Dark_Steel", bevel=0.006, bevel_seg=2, sharp_angle=40.0)
    new_obj("CVT_Cover", bm_cov, "Gunmetal_CVT", bevel=0.005, bevel_seg=2, sharp_angle=38.0)
    new_obj("CVT_Bolts", bm_blt, "Chrome", sharp_angle=45.0)

    # 3. Ribbed Airbox above CVT — cleanly preserving outer face near (-0.205, 1.09, R_R+0.168) for esp_plus_badge!
    bm_air = bmesh.new()
    add_box(bm_air, B(-0.145, 1.09, R_R + 0.168), (0.108, 0.305, 0.145), (10, 0, 0), bev=0.022)
    # Place ribs strictly above/below badge strip (z = R_R+0.168 +- 0.036, 0.052) so esp_plus_badge sits razor flat!
    for dz in (-0.044, 0.044):
        add_box(bm_air, B(-0.197, 1.09, R_R + 0.168 + dz), (0.007, 0.220, 0.008), (10, 0, 0), bev=0.002)
    add_tube(bm_air, catmull([B(-0.115, 0.96, R_R + 0.185), B(-0.085, 0.88, R_R + 0.165), B(-0.055, 0.82, R_R + 0.125)], 4), ellipse_2d(0.020, 0.020, 10))
    new_obj("Airbox_eSP", bm_air, "Plastic_MatteBlack", sharp_angle=38.0)

    # 4. Left single tilted rear coilover shock (helical red spring + damper body + chrome shaft!)
    bm_sh = bmesh.new()
    bm_sp = bmesh.new()
    p_a = B(-0.132, WB + 0.032, R_R + 0.062)
    p_b = B(-0.118, 1.135, 0.620)
    d = (p_b - p_a).normalized()
    add_cyl(bm_sh, p_a, p_a + (p_b - p_a) * 0.56, 0.018, seg=14)
    add_cyl(bm_sh, p_a + (p_b - p_a) * 0.54, p_b, 0.010, seg=12)
    ref = Vector((1, 0, 0))
    u_v = ref.cross(d).normalized()
    v_v = d.cross(u_v).normalized()
    f_pts = []
    for f in np.linspace(0.10, 0.90, 9 * 10 + 1):
        ang = f * 9.0 * math.tau
        f_pts.append(p_a + (p_b - p_a) * f + (u_v * math.cos(ang) + v_v * math.sin(ang)) * 0.026)
    add_tube(bm_sp, f_pts, ellipse_2d(0.0052, 0.0052, 8))
    new_obj("Rear_Shock_Damper", bm_sh, "Chrome", sharp_angle=45.0)
    new_obj("Rear_Shock_Spring", bm_sp, "Shock_Black", sharp_angle=45.0)

    # 5. Right Cast-Aluminum Swingarm + Rear Brake Caliper w/ Mounting Bracket Tab + Framed Louvered Radiator!
    bm_arm = bmesh.new()
    bm_rblt = bmesh.new()
    add_box(bm_arm, B(0.112, 1.07, R_R + 0.018), (0.028, 0.44, 0.056), (-6, 0, 0), bev=0.006)
    add_cyl(bm_arm, B(0.104, WB, R_R), B(0.132, WB, R_R), 0.022, seg=14)
    add_box(bm_arm, B(0.0, 0.85, R_R + 0.055), (0.185, 0.28, 0.195), (0, 0, 0), bev=0.025)
    # Mounting bracket tab linking rear brake caliper solidly to swingarm!
    add_box(bm_arm, B(0.104, WB - 0.044, R_R + 0.048), (0.018, 0.052, 0.068), (22, 0, 0), bev=0.004)
    new_obj("Right_Swingarm_Engine", bm_arm, "Cast_Alu", sharp_angle=40.0)

    bm_rcal = bmesh.new()
    add_box(bm_rcal, B(0.092, WB - 0.055, R_R + 0.072), (0.044, 0.068, 0.052), (32, 0, 0), bev=0.009)
    for ds_b in (-0.018, 0.018):
        add_cyl(bm_rblt, B(0.112, WB - 0.055 + ds_b, R_R + 0.070), B(0.119, WB - 0.055 + ds_b, R_R + 0.070), 0.0055, seg=6)
    new_obj("Rear_Caliper_Nissin", bm_rcal, "Caliper_Gold", sharp_angle=38.0)

    # Rear brake hose stub running forward along top of swingarm
    bm_rhose = bmesh.new()
    add_tube(bm_rhose, catmull([B(0.096, WB - 0.072, R_R + 0.092), B(0.104, WB - 0.16, R_R + 0.088),
                                B(0.104, 0.96, R_R + 0.080)], 4), ellipse_2d(0.0038, 0.0038, 8))
    new_obj("Rear_Brake_Hose", bm_rhose, "Rubber_Grip", sharp_angle=45.0)

    # Compact matte-black trapezoidal Radiator Shroud w/ CHEVRON (<) louver blades (vario_abs_02.jpg!)
    # ZERO stray silver top bar!
    xf_rad = Matrix.Translation(B(0.145, 1.00, 0.312)) @ Euler((math.radians(-20), 0.0, 0.0), "XYZ").to_matrix().to_4x4()
    bm_rad_core = bmesh.new()
    bm_rad_dark = bmesh.new()
    _add_local_box(bm_rad_dark, xf_rad, (-0.016, 0.0, 0.0), (0.014, 0.145, 0.155), bev=0.002)
    for fz in np.linspace(-0.062, 0.062, 7):
        _add_local_box(bm_rad_dark, xf_rad, (-0.007, 0.0, float(fz)), (0.007, 0.136, 0.004), bev=0.001)
    for fy in np.linspace(-0.056, 0.056, 9):
        _add_local_box(bm_rad_core, xf_rad, (-0.004, float(fy), 0.0), (0.005, 0.004, 0.136), bev=0.001)
    new_obj("Radiator_Core", bm_rad_core, "Dark_Steel", sharp_angle=42.0)

    bm_rad = bmesh.new()
    # Compact 4-sided matte-black perimeter frame tucked cleanly behind Lower_Deck_Side_Cowl
    _add_local_box(bm_rad, xf_rad, (0.010, 0.0, 0.078), (0.022, 0.158, 0.016), bev=0.004)
    _add_local_box(bm_rad, xf_rad, (0.010, 0.0, -0.078), (0.022, 0.158, 0.016), bev=0.004)
    _add_local_box(bm_rad, xf_rad, (0.010, 0.074, 0.0), (0.022, 0.016, 0.164), bev=0.004)
    _add_local_box(bm_rad, xf_rad, (0.010, -0.074, 0.0), (0.022, 0.016, 0.164), bev=0.004)
    # 5 crisp CHEVRON (<) louver blades tucked strictly inside outer trapezoidal frame!
    for iy in np.linspace(-0.040, 0.040, 5):
        _add_local_box(bm_rad, xf_rad, (0.014, float(iy) - 0.008, 0.033), (0.017, 0.0065, 0.068), (26, 0, 0), bev=0.0014)
        _add_local_box(bm_rad, xf_rad, (0.014, float(iy) - 0.008, -0.033), (0.017, 0.0065, 0.068), (-26, 0, 0), bev=0.0014)
    # 4 corner mounting bolt bosses
    for sy_b in (-0.070, 0.070):
        for sz_b in (-0.074, 0.074):
            _add_local_cyl(bm_rblt, xf_rad, (0.020, sy_b, sz_b), (0.024, sy_b, sz_b), 0.0042, seg=6)
    new_obj("Radiator_Shroud_Louvers", bm_rad, "Plastic_MatteBlack", sharp_angle=34.0)

    # Radiator inlet neck spigot + hose clamp meeting frame_and_engine.py's Engine_Hoses at B(0.128, 0.985, 0.355)!
    add_cyl(bm_rad_dark, B(0.128, 0.982, 0.355), B(0.136, 1.002, 0.348), 0.0135, seg=12)
    add_cyl(bm_rblt, B(0.127, 0.980, 0.356), B(0.130, 0.990, 0.352), 0.0150, seg=14)
    new_obj("Radiator_Core_Backing", bm_rad_dark, "Dark_Steel", sharp_angle=42.0)
    new_obj("Powertrain_Hardware", bm_rblt, "Chrome", sharp_angle=45.0)

    # 6. Shortened Vario 160 Sport Muffler (ends cleanly at s=1.50 per vario_abs_02 / click160_abs!)
    bm_muf = bmesh.new()
    bm_tip = bmesh.new()
    bm_bore = bmesh.new()
    bm_mblt = bmesh.new()
    bm_mwas = bmesh.new()

    c_pts = catmull([B(0.165, 1.125, 0.228), B(0.178, 1.265, 0.305), B(0.184, 1.410, 0.380), B(0.186, 1.495, 0.422)], 5)
    add_cyl(bm_muf, B(0.162, 1.115, 0.222), B(0.172, 1.155, 0.244), 0.020, seg=16, r2=0.029)
    c_sc = [float(pchip([0.0, 0.22, 0.56, 0.86, 1.0], [0.50, 0.92, 1.02, 0.92, 0.72], t)[0]) for t in np.linspace(0.0, 1.0, len(c_pts))]
    add_tube(bm_muf, c_pts, rounded_rect_2d(0.098, 0.118, 0.022, 3), scale_list=c_sc, up_hint=Vector((0, 0, 1)))
    add_box(bm_muf, B(0.145, 1.235, 0.268), (0.040, 0.034, 0.068), (18, 0, 0), bev=0.005)

    p_s0 = B(0.172, 1.17, 0.250)
    p_s1 = B(0.186, 1.46, 0.402)
    ax_y = (p_s1 - p_s0).normalized()
    ax_z = ax_y.cross(Vector((-1, 0, 0))).normalized()
    ax_x = ax_y.cross(ax_z).normalized()
    R_muf = Matrix((
        (ax_x.x, ax_y.x, ax_z.x, 0.0),
        (ax_x.y, ax_y.y, ax_z.y, 0.0),
        (ax_x.z, ax_y.z, ax_z.z, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    ))
    xf_shd = Matrix.Translation((p_s0 + p_s1) * 0.5 + ax_x * 0.052) @ R_muf

    yk_sh = [-0.150, -0.105, -0.040, 0.040, 0.105, 0.150]
    sh_vals = np.array([
        [-0.020, -0.002, 0.026, 0.007],
        [-0.016,  0.013, 0.048, 0.009],
        [-0.014,  0.017, 0.054, 0.010],
        [-0.014,  0.017, 0.052, 0.010],
        [-0.016,  0.013, 0.044, 0.009],
        [-0.020, -0.002, 0.024, 0.007],
    ])
    bm_shd = bmesh.new()
    rings_sh = []
    for yv in np.linspace(yk_sh[0], yk_sh[-1], 20):
        xin, xout, hh, bi = pchip(yk_sh, sh_vals, yv)[0]
        ctl_raw = [
            (xin, -hh + bi), (xout - 0.006, -hh), (xout, -hh + bi * 1.4),
            (xout + 0.003, 0.0),
            (xout, hh - bi * 1.4), (xout - 0.006, hh), (xin, hh - bi),
        ]
        ctl = _triple_poly(ctl_raw, sharp_idx=(1, 2, 4, 5), d=0.0024)
        pts = bspline_closed(ctl, 3)
        rings_sh.append([xf_shd @ Vector((float(p[0]), float(yv), float(p[1]))) for p in pts])
    from .common import add_loft_rings
    add_loft_rings(bm_shd, rings_sh, mat_idx=0, closed_u=True, cap_start=True, cap_end=True)

    for vy, vz, vl, vh in ((0.036, 0.010, 0.058, 0.011), (-0.038, -0.010, 0.048, 0.010)):
        xf_v = xf_shd @ Matrix.Translation(Vector((0.0172, vy, vz))) @ Euler((math.radians(-6), 0.0, 0.0), "XYZ").to_matrix().to_4x4()
        _add_local_box(bm_shd, xf_v, (-0.0005, 0.0, vh * 0.56), (0.0036, vl + 0.006, 0.0026), bev=0.0008)
        _add_local_box(bm_shd, xf_v, (-0.0005, 0.0, -vh * 0.56), (0.0036, vl + 0.006, 0.0026), bev=0.0008)
        _add_local_box(bm_bore, xf_v, (0.0006, 0.0, 0.0), (0.0032, vl, vh), bev=0.0012)

    for by_s, bz_s in ((-0.090, 0.004), (0.092, 0.006)):
        _add_local_cyl(bm_mwas, xf_shd, (0.013, by_s, bz_s), (0.0195, by_s, bz_s), 0.0105, seg=20)
        _add_local_cyl(bm_mblt, xf_shd, (0.0190, by_s, bz_s), (0.0208, by_s, bz_s), 0.0080, seg=18)
        _add_local_cyl(bm_mblt, xf_shd, (0.0202, by_s, bz_s), (0.0248, by_s, bz_s), 0.0065, seg=16, r2=0.0060)
        _add_local_cyl(bm_bore, xf_shd, (0.0236, by_s, bz_s), (0.0254, by_s, bz_s), 0.0030, seg=6)

    p_end = c_pts[-1]
    d_end = (c_pts[-1] - c_pts[-2]).normalized()
    add_tube(bm_tip, [p_end - d_end * 0.024, p_end + d_end * 0.012, p_end + d_end * 0.020],
             rounded_rect_2d(0.084, 0.100, 0.020, 3), scale_list=[0.90, 0.78, 0.66], up_hint=Vector((0, 0, 1)))
    add_cyl(bm_bore, p_end + d_end * 0.006, p_end + d_end * 0.024, 0.019, seg=16)

    new_obj("Muffler_Canister", bm_muf, "Muffler_Black", sharp_angle=38.0)
    new_obj("Muffler_HeatShield", bm_shd, "Plastic_MatteBlack", sharp_angle=34.0)
    new_obj("Muffler_Washers", bm_mwas, "Dark_Steel", sharp_angle=40.0)
    new_obj("Muffler_Bolts", bm_mblt, "Chrome", sharp_angle=45.0)
    new_obj("Muffler_EndCap", bm_tip, "Gunmetal_CVT", sharp_angle=36.0)
    new_obj("Muffler_Bore", bm_bore, "Exhaust_Bore", sharp_angle=45.0)

    # 7. Side Stand (deployed hovering at z~0.005m so tires govern min_z=0.00000m!) + Coiled Tension Return Spring!
    bm_ss = bmesh.new()
    bm_ssp = bmesh.new()
    piv_ss = B(-0.118, 0.625, 0.218)
    ss_pts = [Vector((0, 0, 0)), Vector((-0.042, -0.025, -0.105)), Vector((-0.072, -0.040, -0.206))]
    add_tube(bm_ss, catmull(ss_pts, 4), ellipse_2d(0.010, 0.010, 10))
    add_box(bm_ss, ss_pts[-1] + Vector((0, 0, -0.003)), (0.046, 0.052, 0.008), (0, 0, 0), bev=0.003)
    # Pivot clevis mount & chrome bolt + return spring hook lug
    add_box(bm_ss, Vector((0.0, 0.0, 0.008)), (0.030, 0.034, 0.028), (0, 0, 0), bev=0.004)
    add_cyl(bm_ssp, Vector((0.0, 0.018, 0.0)), Vector((0.0, -0.018, 0.0)), 0.0075, seg=6)
    # Coiled chrome tension return spring running along stand leg (vario_abs_01.jpg!)
    sp_a = Vector((-0.014, 0.012, -0.008))
    sp_b = Vector((-0.044, -0.010, -0.106))
    sp_d = (sp_b - sp_a).normalized()
    sp_u = sp_d.cross(Vector((0, 1, 0))).normalized()
    sp_v = sp_d.cross(sp_u).normalized()
    coil_pts = [sp_a]
    for f in np.linspace(0.14, 0.86, 12 * 8 + 1):
        ang = f * 12.0 * math.tau
        coil_pts.append(sp_a + (sp_b - sp_a) * f + (sp_u * math.cos(ang) + sp_v * math.sin(ang)) * 0.0068)
    coil_pts.append(sp_b)
    add_tube(bm_ssp, coil_pts, ellipse_2d(0.0018, 0.0018, 6))
    new_obj("Standar_Samping", bm_ss, "Dark_Steel", local_mat=Matrix.Translation(piv_ss), sharp_angle=42.0)
    new_obj("Standar_Samping_Spring", bm_ssp, "Chrome", local_mat=Matrix.Translation(piv_ss), sharp_angle=45.0)

    # Folded Center Stand tucked cleanly under undercarriage w/ cross-brace & rubber foot pads
    bm_st = bmesh.new()
    piv_st = B(0.0, 0.855, 0.205)
    for sx in (1.0, -1.0):
        st_pts = [Vector((sx * 0.090, 0.0, 0.0)), Vector((sx * 0.105, -0.075, -0.036)), Vector((sx * 0.114, -0.175, -0.040))]
        add_tube(bm_st, catmull(st_pts, 4), ellipse_2d(0.010, 0.010, 10))
        add_box(bm_st, st_pts[-1] + Vector((0.0, -0.006, 0.0)), (0.028, 0.032, 0.014), (0, 0, 0), bev=0.004)
    add_cyl(bm_st, Vector((-0.090, 0, 0)), Vector((0.090, 0, 0)), 0.010, seg=10)
    add_cyl(bm_st, Vector((-0.108, -0.115, -0.038)), Vector((0.108, -0.115, -0.038)), 0.008, seg=10)
    new_obj("Standar_Tengah", bm_st, "Dark_Steel", local_mat=Matrix.Translation(piv_st), sharp_angle=42.0)
