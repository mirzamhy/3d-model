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


def build_powertrain_and_stands():
    # 1. Rear Wheel (120/70-14) at rear axle, disc on RIGHT side (+1) — NO ABS tone ring on rear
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
    new_obj("Rear_Caliper_Nissin", bm_rcal, "Gunmetal_CVT", sharp_angle=38.0)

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
