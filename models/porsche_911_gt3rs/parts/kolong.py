"""Watertight Wheel-Arch Liners (Notched for Open 992 GT3 RS Trailing Wake-Blade Channels),
Full Flat Motorsport Carbon Underbody Tray, Front Twin Venturi Strakes, Visible Motorsport
Double-Wishbone Front Suspension + Multi-Link Rear Suspension + Yellow Track Coilovers,
Rear Flat-6 Aluminum Engine/PDK Gearbox Sump Skidpan, and Twin Center Muffler Box feeding
EXHAUST_SPEC for Porsche 911 GT3 RS (992) Weissach Edition.

Strict Z-clearance contract: EVERY underbody/suspension vertex stays strictly above Z >= 0.095m
(well above the 0.090m floor limit) so world Z_min = 0.0000m belongs EXCLUSIVELY to the 4 tires.
"""
import math

import bmesh
import numpy as np
from mathutils import Vector

from .common import (
    B,
    R_ARCH_F,
    R_ARCH_R,
    S_FRONT_AXLE,
    S_REAR_AXLE,
    Z_AS_F,
    Z_AS_R,
    add_box,
    add_cyl,
    add_tube,
    catmull,
    clamp,
    ellipse_2d,
    mulus,
    new_obj,
    rounded_rect_2d,
)
from .geometri import EXHAUST_SPEC, cor, dasar_frame, loft, putar, x_sisi_body, z_hood_surface


# ================================================================ 1. HELICAL YELLOW COILOVER HELPERS
def _add_helical_spring(bm, p_bot: Vector, p_top: Vector, r_coil: float, r_wire: float,
                        turns: float = 7.5, mat_idx: int = 1):
    """Build true 3D helical coilover spring between p_bot and p_top."""
    axis = p_top - p_bot
    length = axis.length
    if length < 1e-4:
        return
    n_ax = axis.normalized()
    u_ax, v_ax, _ = dasar_frame(n_ax)

    n_pts = int(turns * 20) + 1
    pts = []
    for i in range(n_pts):
        t = i / (n_pts - 1)
        z_frac = 0.05 * t + 0.90 * mulus((t - 0.04) / 0.92) + 0.05 * t
        ang = t * turns * math.tau
        p = p_bot + n_ax * (length * z_frac) + (u_ax * math.cos(ang) + v_ax * math.sin(ang)) * r_coil
        pts.append(p)
    add_tube(bm, pts, ellipse_2d(r_wire, r_wire, 10), closed=False, cap=True, mat_idx=mat_idx)


def _add_coilover_assembly(bm, p_bot: Vector, p_top: Vector, r_coil: float, r_wire: float):
    """Build Porsche Motorsport yellow track coilover damper:
      mat 0: Alumunium (threaded damper body & clevis)
      mat 1: Per_Coilover (vivid Porsche motorsport yellow helical spring + top hat)
      mat 2: Krom (polished damper piston rod)
      mat 3: Baut_Titanium (CNC locking spring perches)
    """
    axis = p_top - p_bot
    L = axis.length
    n = axis.normalized()
    p = lambda f: p_bot + n * (L * f)

    # Threaded aluminum shock body + chrome piston rod + bump stop
    add_cyl(bm, p(0.00), p(0.56), 0.023, seg=20, mat_idx=0)
    add_cyl(bm, p(0.54), p(0.94), 0.0115, seg=16, mat_idx=2)
    add_cyl(bm, p(0.76), p(0.84), 0.018, seg=16, mat_idx=0)

    # Dual CNC locking perches (mat 3: Baut_Titanium)
    for f0, f1, r_p in ((0.22, 0.258, r_coil + 0.006), (0.268, 0.308, r_coil + 0.009)):
        add_cyl(bm, p(f0), p(f1), r_p, seg=20, mat_idx=3)

    # Upper spring seat + anodized yellow top mount (mat 3 + mat 1)
    add_cyl(bm, p(0.855), p(0.895), r_coil + 0.008, seg=20, mat_idx=3)
    add_cyl(bm, p(0.915), p(0.995), r_coil + 0.014, seg=24, mat_idx=1)

    # 7.5-turn vivid yellow helical motorsport spring (mat 1: Per_Coilover)
    _add_helical_spring(bm, p(0.308), p(0.855), r_coil=r_coil, r_wire=r_wire, turns=7.5, mat_idx=1)


# ================================================================ 2. WATERTIGHT WHEEL-ARCH LINERS (WAKE-BLADE NOTCHED!)
def _build_wheel_well(
    nama: str,
    s_c: float,
    z_c: float,
    r_arch: float,
    x_in: float,
    x_wake_wall: float,
    x_out: float,
    r_deep: float,
    is_front: bool,
    z_low: float = 0.120,
):
    """Build watertight wheel-arch liner clearing staggered 20"/21" tires by >= 28mm, cleanly NOTCHED
    & RECESSED along the outer trailing edge so it frames (NEVER blocks!) the open 992 GT3 RS front &
    rear wake-blade aero venting channels! Mirrored cleanly across X=0.
    """
    # Strict body-skin clearance margin (>= 24mm inside SISI everywhere, and outer radius <= R_ARCH - 8mm
    # wherever the liner approaches the exterior skin so ZERO liner vertex ever pokes through!)
    sisi_margin = 0.024
    th_wall = 0.0042
    r_outer_skin = r_arch - 0.0128  # outer shell r_outer_skin + th_wall = r_arch - 0.0086 < r_arch - 0.008!

    if is_front:
        # Staggered 20" front wheelhouse (R_BAN_F = 0.348, R_ARCH_F = 0.376, x_in=0.505..x_out<=SISI-24mm)
        xr_inner = [
            (x_in,        r_deep),
            (0.610,       r_deep),
            (0.715,       r_deep - 0.001),
            (x_wake_wall, r_deep - 0.002),  # Recess transition at x = 0.785m
        ]
        # Trailing-edge open wake-channel notch starts below ang_notch (~56 deg -> s > +0.21, z < 0.65)
        ang_notch_deg = 56.0
    else:
        # Staggered 21" rear wheelhouse (R_BAN_R = 0.365, R_ARCH_R = 0.394, x_in=0.460..x_out<=SISI-24mm)
        xr_inner = [
            (x_in,        r_deep),
            (0.595,       r_deep),
            (0.715,       r_deep - 0.001),
            (x_wake_wall, r_deep - 0.002),  # Recess transition at x = 0.818m
        ]
        # Trailing-edge open rear wake-channel notch starts below ang_notch (~52 deg -> s > 2.70, z < 0.67)
        ang_notch_deg = 52.0

    # Outer 3 stations smoothly span x_wake_wall -> x_outer_eff(ang) <= min(x_out, SISI(s, z) - 24mm)
    outer_fracs = [
        (0.35, r_outer_skin),
        (0.70, r_outer_skin - 0.0002),
        (1.00, r_outer_skin - 0.0004),
    ]

    dz0 = clamp((z_low - z_c) / r_arch, -0.92, 0.0)
    a_end = math.asin(dz0)         # Negative angle (rear bottom)
    a_start = math.pi - a_end      # > pi/2 (front bottom)
    a_notch = math.radians(ang_notch_deg)

    # Split angular sweep into two clean contiguous zones:
    # Zone 1 (Leading + Crown: a_start -> a_notch): FULL width x_in .. x_outer_eff(ang) (seals front bumper & top fender)
    # Zone 2 (Trailing Wake Zone: a_notch -> a_end): RECESSED width x_in .. x_wake_wall (keeps outer wake channel OPEN!)
    n_z1 = 24
    n_z2 = 16
    angs_z1 = np.linspace(a_start, a_notch, n_z1)
    angs_z2 = np.linspace(a_notch, a_end, n_z2)

    bm = bmesh.new()

    def _safe_sz(x_st, r_st, ang, extra_r=0.0):
        ca, sa = math.cos(ang), math.sin(ang)
        rr = r_st + extra_r
        s_val = s_c + ca * rr
        z_val = max(z_low, z_c + sa * rr)
        # Guarantee front arch liner NEVER pokes through the sloping frunk hood (KAPM, |x| <= 0.74)!
        # Outboard of x=0.74 the proud frog-eye fender (FENDER_TOP_M) sits >90mm higher than the liner.
        if is_front and x_st <= 0.74 and z_val > 0.50:
            z_cap = float(z_hood_surface(x_st, s_val)) - 0.016
            z_val = min(z_val, z_cap)
        return s_val, z_val

    def _x_outer_at(ang):
        """Per-angle outer lip X strictly >= 24mm inboard of SISI on both inner & outer liner walls."""
        r_lip = outer_fracs[-1][1]
        si, zi = _safe_sz(x_out, r_lip, ang, 0.0)
        so, zo = _safe_sz(x_out, r_lip, ang, th_wall)
        x_sisi_safe = min(float(x_sisi_body(si, zi)), float(x_sisi_body(so, zo))) - sisi_margin
        return max(x_wake_wall + 0.012, min(x_out, x_sisi_safe))

    def _add_vault_zone(include_outer, ang_list, mat_idx=0):
        in_g, out_g = [], []
        n_st = len(xr_inner) + (len(outer_fracs) if include_outer else 0)
        for idx in range(n_st):
            ri, ro = [], []
            for ang in ang_list:
                if idx < len(xr_inner):
                    x_st, r_st = xr_inner[idx]
                else:
                    frac, r_st = outer_fracs[idx - len(xr_inner)]
                    x_lim = _x_outer_at(ang)
                    x_st = x_wake_wall + (x_lim - x_wake_wall) * frac
                si, zi = _safe_sz(x_st, r_st, ang, 0.0)
                so, zo = _safe_sz(x_st, r_st, ang, th_wall)
                # Final per-vertex SISI clamp so ZERO vertex can ever exceed SISI - sisi_margin!
                x_max_i = float(x_sisi_body(si, zi)) - sisi_margin
                x_max_o = float(x_sisi_body(so, zo)) - sisi_margin
                ri.append(bm.verts.new(B(min(x_st, x_max_i), si, zi)))
                ro.append(bm.verts.new(B(min(x_st, x_max_o), so, zo)))
            in_g.append(ri)
            out_g.append(ro)
        nx = n_st
        na = len(ang_list)
        for i in range(nx - 1):
            for j in range(na - 1):
                f1 = bm.faces.new((in_g[i][j], in_g[i + 1][j], in_g[i + 1][j + 1], in_g[i][j + 1]))
                f2 = bm.faces.new((out_g[i][j], out_g[i][j + 1], out_g[i + 1][j + 1], out_g[i + 1][j]))
                f1.material_index = mat_idx
                f2.material_index = mat_idx
        # Cap edges
        for i in range(nx - 1):
            bm.faces.new((in_g[i][0], out_g[i][0], out_g[i + 1][0], in_g[i + 1][0])).material_index = mat_idx
            bm.faces.new((in_g[i][-1], in_g[i + 1][-1], out_g[i + 1][-1], out_g[i][-1])).material_index = mat_idx
        for j in range(na - 1):
            bm.faces.new((in_g[-1][j], out_g[-1][j], out_g[-1][j + 1], in_g[-1][j + 1])).material_index = mat_idx
            bm.faces.new((in_g[0][j], in_g[0][j + 1], out_g[0][j + 1], out_g[0][j])).material_index = mat_idx
        return in_g, out_g

    # 1. Leading + Crown full-width arch vault (mat 0: Plastik)
    _add_vault_zone(True, angs_z1, mat_idx=0)

    # 2. Recessed Trailing-Edge Inner Vault (mat 0: Plastik) — leaves x = x_wake_wall .. x_out completely OPEN!
    _add_vault_zone(False, angs_z2, mat_idx=0)

    # 3. Sculpted Dark Recessed Wake-Channel Backing Baffle at x = x_wake_wall (mat 1: Gelap)
    # Frames the open trailing wake channel cleanly from inside so no cabin/engine void peeks out!
    baffle_pts = []
    for ang in angs_z2:
        sb, zb = _safe_sz(x_wake_wall, r_deep - 0.002, ang, 0.003)
        baffle_pts.append((sb, zb))
    s_b_lo = baffle_pts[-1][0]
    s_b_hi = baffle_pts[0][0]
    # Vertical dark aero duct cheek extending ~55mm aft behind the notch inside the door/bumper recess
    baffle_poly = list(baffle_pts) + [
        (s_b_lo + 0.052, z_low),
        (s_b_hi + 0.052, baffle_pts[0][1] - 0.015),
    ]
    F_baf = cor(bm, lambda su, zv, h: B(x_wake_wall - h, su, zv), baffle_poly, (), t0=-0.001, t1=0.005, r0=0.0008, r1=0.0008, n=2)
    for f in F_baf:
        f.material_index = 1

    # 4. Completely SEALED Inner Chassis Bulkhead Wall at x = x_in (mat 1: Gelap -> ZERO cross-car light leaks!)
    angs_all = np.concatenate([angs_z1[:-1], angs_z2])
    wall_poly = [_safe_sz(x_in, r_deep + 0.003, a, 0.0) for a in angs_all]
    wall_poly.append((wall_poly[0][0], z_low))
    F_wall = cor(bm, lambda su, zv, h: B(x_in - h, su, zv), wall_poly, (), t0=-0.001, t1=0.006, r0=0.0008, r1=0.0008, n=2)
    for f in F_wall:
        f.material_index = 1

    # 5. Leading Lower Splash Flange tying front corner of arch seamlessly into flat underbody floor
    # (Trailing corner intentionally stays tucked inboard of x_wake_wall to preserve open wake blade!)
    s_lead = s_c - (r_deep - 0.006)
    s_ext = s_lead - 0.055
    x_sisi_lo = min(
        float(x_sisi_body(s_lead, z_low)),
        float(x_sisi_body(s_lead, z_low + 0.044)),
        float(x_sisi_body(s_ext, z_low)),
        float(x_sisi_body(s_ext, z_low + 0.014)),
    ) - 0.032
    x_cap_out = min(x_sisi_lo, x_wake_wall)
    p_grid = [
        (B(x_in, s_lead, z_low),         B(x_cap_out,        s_lead, z_low)),
        (B(x_in, s_lead, z_low + 0.044), B(x_cap_out - 0.025, s_lead, z_low + 0.044)),
        (B(x_in, s_ext,  z_low + 0.014), B(x_cap_out - 0.045, s_ext,  z_low + 0.014)),
        (B(x_in, s_ext,  z_low),         B(x_cap_out - 0.045, s_ext,  z_low)),
    ]
    vs = [[bm.verts.new(a), bm.verts.new(b)] for a, b in p_grid]
    for k in range(4):
        kn = (k + 1) % 4
        bm.faces.new((vs[k][0], vs[k][1], vs[kn][1], vs[kn][0])).material_index = 0
    bm.faces.new((vs[0][0], vs[1][0], vs[2][0], vs[3][0])).material_index = 0
    bm.faces.new((vs[0][1], vs[3][1], vs[2][1], vs[1][1])).material_index = 0

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(nama, bm, ["Plastik", "Gelap"], mirror=True, sharp_angle=44.0)


# ================================================================ 3. FULL FLAT CARBON UNDERBODY TRAY & VENTURI STRAKES
def _build_underbody_carbon_tray():
    """Build continuous flat motorsport carbon underbody tray (z = 0.115m), front underbody twin
    venturi strakes (z_min = 0.098m > 0.090m), longitudinal floor rails, and jacking pinch-welds.
    """
    # Longitudinal stations: (s, x_half_outer, z_base, spine_height)
    # Verified strictly inboard of DEPAN_M, SISI, BELAKANG_M and recessed cleanly inside front & rear arches!
    stations = [
        (-0.880, 0.210, 0.116, 0.000),  # Front splitter carbon undertray nose tie-in
        (-0.805, 0.480, 0.115, 0.000),
        (-0.660, 0.670, 0.115, 0.000),
        (-0.475, 0.745, 0.115, 0.000),
        (-0.395, 0.495, 0.116, 0.000),  # Front 20" wheelhouse recess (clears x_in=0.505!)
        (-0.180, 0.495, 0.116, 0.008),
        (+0.180, 0.495, 0.116, 0.016),
        (+0.395, 0.495, 0.116, 0.022),
        (+0.465, 0.745, 0.115, 0.026),  # Full flat 992 GT3 RS motorsport cabin undertray (70mm inboard of SISI!)
        (+0.980, 0.745, 0.115, 0.026),
        (+1.550, 0.745, 0.115, 0.026),
        (+1.980, 0.755, 0.116, 0.024),
        (+2.065, 0.455, 0.118, 0.020),  # Rear 21" wheelhouse recess (clears x_in=0.460!)
        (+2.457, 0.455, 0.120, 0.018),
        (+2.845, 0.455, 0.124, 0.014),
        (+2.935, 0.680, 0.132, 0.008),  # Rear underbody diffuser ramp transition
        (+3.260, 0.560, 0.168, 0.000),  # Sweeps cleanly up into rear diffuser cavity inside BELAKANG_M!
    ]

    th = 0.013
    u_prof = [-1.0, -0.78, -0.52, -0.34, -0.20, -0.11, 0.0, 0.11, 0.20, 0.34, 0.52, 0.78, 1.0]

    def _ring_pts(s, xh, zb, sp_h):
        bot, top = [], []
        for u in u_prof:
            x = u * xh
            # Subtle central coolant-line aero spine (rear-engine 911 has flat floor, no driveshaft tunnel!)
            t_sp = mulus((0.125 - abs(x)) / 0.045)
            z = zb + sp_h * t_sp
            z_edge = 0.008 * mulus((abs(u) - 0.88) / 0.12)
            bot.append((x, s, z + z_edge))
            top.append((x, s, z + z_edge + th))
        return bot + list(reversed(top))

    rings = [_ring_pts(*st) for st in stations]
    loft("Underbody_Carbon_Tray", rings, "Carbon_Matte", tutup=True, ujung=(True, True), uv=4.2, sudut=38.0)

    # B. Front Underbody Twin Venturi Strakes + Flat-Floor Aero Ribs + Chassis Box Frame Rails
    bm_aero = bmesh.new()

    # 1. Twin Front Underbody Venturi Strakes (x = +-0.245, +-0.475, s = -0.82..-0.36, Z_min = 0.098m > 0.090m!)
    # Sculpted curved front-splitter diffuser vortex-generator strakes!
    for x_v, s0, s1 in ((0.245, -0.820, -0.350), (0.475, -0.760, -0.415)):
        v_prof = [
            (-0.0065, 0.000),
            (+0.0065, 0.000),
            (+0.0032, -0.017),
            (-0.0032, -0.017),
        ]
        v_pts = catmull([
            B(x_v,        s0,        0.118),
            B(x_v + 0.008, s0 + 0.14, 0.115),
            B(x_v + 0.018, s1 - 0.08, 0.115),
            B(x_v + 0.022, s1,        0.119),
        ], n=4)
        add_tube(bm_aero, v_pts, v_prof, closed=False, cap=True, mat_idx=0)

    # 2. Flat-Floor Longitudinal Aero Floor Strakes (x = +-0.255, +-0.545, s = 0.48..1.94, Z_min = 0.101m!)
    for x_strake in (0.255, 0.545):
        strake_prof = [
            (-0.0065, 0.000),
            (+0.0065, 0.000),
            (+0.0035, -0.014),
            (-0.0035, -0.014),
        ]
        s_pts = [
            B(x_strake, 0.48, 0.117),
            B(x_strake, 0.56, 0.115),
            B(x_strake, 1.88, 0.115),
            B(x_strake, 1.96, 0.118),
        ]
        add_tube(bm_aero, s_pts, strake_prof, closed=False, cap=True, mat_idx=0)

    # 3. Rocker Jacking Pinch-Weld Ribs (x = +-0.732, s = 0.48..1.96, Z_min = 0.104m)
    pinch_prof = [(-0.005, 0.000), (+0.005, 0.000), (+0.003, -0.013), (-0.003, -0.013)]
    add_tube(
        bm_aero,
        [B(0.732, 0.48, 0.117), B(0.732, 1.96, 0.117)],
        pinch_prof,
        closed=False,
        cap=True,
        mat_idx=1,
    )

    # 4. Longitudinal Aluminum/Carbon Chassis Box Frame Rails (x = +-0.425, s = -0.45..2.85, z = 0.132..0.190)
    rail_prof = rounded_rect_2d(0.056, 0.056, 0.008, seg=3)
    rail_pts = [
        B(0.425, -0.45, 0.160),
        B(0.425, +0.35, 0.158),
        B(0.425, +2.10, 0.158),
        B(0.425, +2.85, 0.168),
    ]
    add_tube(bm_aero, rail_pts, rail_prof, closed=False, cap=True, mat_idx=1)

    bmesh.ops.recalc_face_normals(bm_aero, faces=bm_aero.faces)
    new_obj("Underbody_Venturi_Strakes", bm_aero, ["Plastik", "Gelap"], mirror=True, sharp_angle=38.0)


# ================================================================ 4. FRONT DOUBLE-WISHBONE & REAR MULTI-LINK SUSPENSION
def _build_front_double_wishbone_suspension():
    """Build authentic 992 GT3 RS motorsport double-wishbone front suspension, CNC upright knuckles,
    steering rack/tie-rods, front subframe crossmember, yellow track coilovers, and anti-roll bar.
    """
    # A. Front Aluminum Subframe Crossmember & Steering Rack (full span, Alumunium_Anodized)
    bm_sf = bmesh.new()
    add_box(bm_sf, B(0.0, -0.145, 0.194), (0.86, 0.078, 0.050), bev=0.006)
    add_box(bm_sf, B(0.0, +0.145, 0.198), (0.86, 0.074, 0.048), bev=0.006)
    for sx in (-0.415, +0.415):
        add_box(bm_sf, B(sx, 0.000, 0.196), (0.066, 0.36, 0.054), bev=0.006)
    # Steering rack housing (centered at s = +0.115, z = 0.236)
    add_cyl(bm_sf, B(-0.38, 0.115, 0.236), B(+0.38, 0.115, 0.236), 0.024, seg=18)
    bmesh.ops.recalc_face_normals(bm_sf, faces=bm_sf.faces)
    new_obj("Subframe_Front", bm_sf, "Alumunium_Anodized", sharp_angle=38.0)

    # B. Mirrored Double-Wishbone Arms, CNC Uprights, Yellow Track Coilovers & Tie-Rods
    # Material slots: 0=Alumunium, 1=Per_Coilover, 2=Krom, 3=Baut_Titanium, 4=Alumunium_Anodized, 5=Karet, 6=Baut_Hitam
    bm_f = bmesh.new()

    # Hub & ball-joint landmarks (strictly inboard of front brake dust shield at x ≈ 0.720 -> ZERO clipping!)
    p_hub = B(0.692, 0.000, Z_AS_F)
    p_lbj = B(0.678, 0.006, 0.208)
    p_ubj = B(0.648, 0.012, 0.492)

    # 1. Aero-Profiled Teardrop Lower Double-Wishbone A-Arm (mat 4: Alumunium_Anodized)
    lo_arm_prof = rounded_rect_2d(0.036, 0.022, 0.006, seg=2)
    add_tube(bm_f, [B(0.415, -0.145, 0.196), p_lbj], lo_arm_prof, closed=False, cap=True, mat_idx=4)
    add_tube(bm_f, [B(0.415, +0.145, 0.200), p_lbj], lo_arm_prof, closed=False, cap=True, mat_idx=4)
    # Structural cross-web + uniball pivot bushings
    add_tube(bm_f, [B(0.535, -0.068, 0.202), B(0.535, +0.078, 0.204)],
             rounded_rect_2d(0.024, 0.016, 0.004, seg=2), closed=False, cap=True, mat_idx=4)
    add_cyl(bm_f, B(0.415, -0.175, 0.196), B(0.415, -0.115, 0.196), 0.021, seg=14, mat_idx=5)
    add_cyl(bm_f, B(0.415, +0.115, 0.200), B(0.415, +0.175, 0.200), 0.021, seg=14, mat_idx=5)

    # 2. Iconic 992 GT3 RS Motorsport Upper Wishbone A-Arm (mat 0: Alumunium + titanium ball joint)
    up_arm_prof = rounded_rect_2d(0.026, 0.018, 0.005, seg=2)
    add_tube(bm_f, [B(0.485, -0.125, 0.505), p_ubj], up_arm_prof, closed=False, cap=True, mat_idx=0)
    add_tube(bm_f, [B(0.485, +0.135, 0.505), p_ubj], up_arm_prof, closed=False, cap=True, mat_idx=0)
    add_cyl(bm_f, p_ubj - Vector((0, 0, 0.014)), p_ubj + Vector((0, 0, 0.014)), 0.015, seg=14, mat_idx=3)

    # 3. CNC Billet Aluminum Front Upright Knuckle (mat 0: Alumunium)
    add_cyl(bm_f, B(0.665, 0.000, Z_AS_F), B(0.708, 0.000, Z_AS_F), 0.048, seg=22, mat_idx=0)
    add_tube(bm_f, [p_lbj, p_hub, p_ubj], rounded_rect_2d(0.036, 0.032, 0.007, seg=2),
             closed=False, cap=True, mat_idx=0)
    # Steering knuckle arm ear + tie-rod + ribbed rack boot
    p_tierod_out = B(0.670, 0.102, 0.248)
    add_tube(bm_f, [p_hub, p_tierod_out], rounded_rect_2d(0.022, 0.018, 0.004, seg=2),
             closed=False, cap=True, mat_idx=0)
    add_cyl(bm_f, B(0.370, 0.115, 0.236), B(0.495, 0.110, 0.240), 0.024, seg=14, r2=0.014, mat_idx=5)
    add_cyl(bm_f, B(0.485, 0.110, 0.240), p_tierod_out, 0.0085, seg=12, mat_idx=6)

    # 4. Yellow Track Coilover Strut passing cleanly through Upper Wishbone (top at z=0.630 -> 110mm below hood!)
    p_c_bot = B(0.585, -0.005, 0.222)
    p_c_top = B(0.518, +0.016, 0.632)
    _add_coilover_assembly(bm_f, p_c_bot, p_c_top, r_coil=0.037, r_wire=0.0065)

    # 5. Front Yellow Motorsport Anti-Roll Bar + Drop Link (mat 1: Per_Coilover + mat 0: Alumunium)
    sway_pts = catmull([
        B(0.000, -0.185, 0.210),
        B(0.350, -0.185, 0.210),
        B(0.480, -0.172, 0.225),
        B(0.565, -0.075, 0.258),
    ], n=5)
    add_tube(bm_f, sway_pts, ellipse_2d(0.0115, 0.0115, 12), closed=False, cap=True, mat_idx=1)
    add_cyl(bm_f, B(0.565, -0.075, 0.258), B(0.618, -0.028, 0.435), 0.0065, seg=10, mat_idx=0)

    bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
    new_obj(
        "Suspension_Front",
        bm_f,
        ["Alumunium", "Per_Coilover", "Krom", "Baut_Titanium", "Alumunium_Anodized", "Karet", "Baut_Hitam"],
        mirror=True,
        sharp_angle=38.0,
    )


def _build_rear_multilink_drivetrain_and_exhaust():
    """Build 992 GT3 RS rear multi-link suspension + half-shafts + yellow coilovers, rear flat-6
    aluminum engine & PDK gearbox sump skidpan, and twin center muffler box feeding EXHAUST_SPEC!
    """
    # A. Rear Aluminum Subframe Cradle + 7-Speed PDK Transaxle + 4.0L Flat-6 Finned Sump Skidpan
    # Material slots: 0=Alumunium_Anodized (subframe), 1=Alumunium (PDK + flat-6 sump skidpan)
    bm_dt = bmesh.new()

    # Rear Motorsport Subframe Cradle (s = 2.24..2.74)
    add_box(bm_dt, B(0.0, 2.245, 0.215), (0.86, 0.068, 0.050), bev=0.006, mat_idx=0)
    add_box(bm_dt, B(0.0, 2.745, 0.222), (0.84, 0.068, 0.050), bev=0.006, mat_idx=0)
    for sx in (-0.420, +0.420):
        add_box(bm_dt, B(sx, 2.495, 0.218), (0.064, 0.54, 0.054), bev=0.006, mat_idx=0)

    # 7-Speed PDK Gearbox / Transaxle Housing ahead of & spanning rear axle (s = 2.02..2.52)
    add_box(bm_dt, B(0.0, 2.280, 0.285), (0.295, 0.480, 0.215), bev=0.036, mat_idx=1)
    # PDK side output axle flanges at exact rear axle centerline (s = S_REAR_AXLE = 2.457)
    add_cyl(bm_dt, B(-0.185, S_REAR_AXLE, 0.302), B(+0.185, S_REAR_AXLE, 0.302), 0.052, seg=20, mat_idx=1)
    # PDK bottom aluminum finned sump pan (z >= 0.162m)
    add_box(bm_dt, B(0.0, 2.280, 0.174), (0.255, 0.410, 0.024), bev=0.005, mat_idx=1)
    for fx in np.linspace(-0.095, 0.095, 7):
        add_box(bm_dt, B(float(fx), 2.280, 0.160), (0.007, 0.360, 0.014), bev=0.0015, mat_idx=1)

    # 4.0L Naturally Aspirated Flat-6 Boxer Engine Crankcase + Twin Cylinder Banks (s = 2.52..3.02)
    add_box(bm_dt, B(0.0, 2.770, 0.295), (0.360, 0.470, 0.220), bev=0.032, mat_idx=1)
    # Horizontally opposed left & right boxer cylinder banks + valve covers
    for sx in (-0.255, +0.255):
        add_box(bm_dt, B(sx, 2.770, 0.295), (0.185, 0.420, 0.168), bev=0.022, mat_idx=1)
    # Machined Aluminum Dry-Sump Engine Skidpan with cooling ribs (z >= 0.158m -> well above 0.090m!)
    add_box(bm_dt, B(0.0, 2.760, 0.172), (0.440, 0.445, 0.022), bev=0.006, mat_idx=1)
    for fx in np.linspace(-0.180, 0.180, 9):
        add_box(bm_dt, B(float(fx), 2.760, 0.158), (0.008, 0.395, 0.013), bev=0.0015, mat_idx=1)

    bmesh.ops.recalc_face_normals(bm_dt, faces=bm_dt.faces)
    new_obj("Drivetrain_Flat6_PDK", bm_dt, ["Alumunium_Anodized", "Alumunium"], sharp_angle=38.0)

    # B. Mirrored Rear Multi-Link Suspension, Half-Shafts & Yellow Rear Track Coilovers
    # Material slots: 0=Alumunium, 1=Per_Coilover, 2=Krom, 3=Baut_Titanium, 4=Alumunium_Anodized, 5=Karet, 6=Baut_Hitam
    bm_r = bmesh.new()

    p_hub = B(0.665, S_REAR_AXLE, Z_AS_R)
    p_lo_kn = B(0.652, S_REAR_AXLE, 0.235)
    p_up_kn = B(0.635, S_REAR_AXLE - 0.022, 0.475)

    # 1. Multi-Link Lower Track Control Arms (mat 4: Alumunium_Anodized)
    arm_p = rounded_rect_2d(0.034, 0.025, 0.005, seg=2)
    add_tube(bm_r, [B(0.415, S_REAR_AXLE - 0.145, 0.218), p_lo_kn], arm_p, closed=False, cap=True, mat_idx=4)
    add_tube(bm_r, [B(0.415, S_REAR_AXLE + 0.135, 0.222), p_lo_kn], arm_p, closed=False, cap=True, mat_idx=4)
    # Forward diagonal thrust arm
    add_tube(bm_r, [B(0.415, S_REAR_AXLE - 0.215, 0.226), B(0.565, S_REAR_AXLE - 0.065, 0.228)],
             rounded_rect_2d(0.024, 0.018, 0.004, seg=2), closed=False, cap=True, mat_idx=4)
    # Rear-Axle Steering Adjustable Toe Link (mat 1: vivid yellow anodized motorsport turnbuckle!)
    add_cyl(bm_r, B(0.415, S_REAR_AXLE + 0.175, 0.242), B(0.648, S_REAR_AXLE + 0.095, 0.262), 0.0115, seg=12, mat_idx=1)

    # 2. Dual Upper Multi-Link Camber Arms (mat 0: Alumunium)
    up_p = rounded_rect_2d(0.023, 0.018, 0.004, seg=2)
    add_tube(bm_r, [B(0.445, S_REAR_AXLE - 0.120, 0.478), p_up_kn], up_p, closed=False, cap=True, mat_idx=0)
    add_tube(bm_r, [B(0.445, S_REAR_AXLE + 0.095, 0.478), p_up_kn], up_p, closed=False, cap=True, mat_idx=0)

    # 3. CNC Rear Aluminum Hub Upright Knuckle (strictly inboard of rear brake shield at x ≈ 0.695!)
    add_cyl(bm_r, B(0.640, S_REAR_AXLE, Z_AS_R), B(0.680, S_REAR_AXLE, Z_AS_R), 0.048, seg=22, mat_idx=0)
    add_tube(bm_r, [p_lo_kn, p_hub, p_up_kn], rounded_rect_2d(0.036, 0.030, 0.006, seg=2),
             closed=False, cap=True, mat_idx=0)

    # 4. Rear Half-Shaft Axle + Inner/Outer Ribbed CV Boots (mat 6: Baut_Hitam, mat 5: Karet)
    p_ax0 = B(0.175, S_REAR_AXLE, 0.302)
    p_ax1 = B(0.652, S_REAR_AXLE, Z_AS_R)
    add_cyl(bm_r, p_ax0, p_ax1, 0.018, seg=16, mat_idx=6)
    add_cyl(bm_r, B(0.175, S_REAR_AXLE, 0.302), B(0.275, S_REAR_AXLE, 0.314), 0.046, seg=16, r2=0.023, mat_idx=5)
    add_cyl(bm_r, B(0.562, S_REAR_AXLE, 0.352), B(0.648, S_REAR_AXLE, Z_AS_R), 0.023, seg=16, r2=0.044, mat_idx=5)
    # Wheelhouse bulkhead pass-through grommet at x = 0.460
    add_cyl(bm_r, B(0.442, S_REAR_AXLE, 0.336), B(0.476, S_REAR_AXLE, 0.340), 0.038, seg=16, mat_idx=5)

    # 5. Yellow Rear Track Coilover Assembly (clearly visible peeking behind rear wheel!)
    p_rc_bot = B(0.578, S_REAR_AXLE - 0.032, 0.248)
    p_rc_top = B(0.502, S_REAR_AXLE - 0.010, 0.655)
    _add_coilover_assembly(bm_r, p_rc_bot, p_rc_top, r_coil=0.037, r_wire=0.0065)

    # 6. Rear Yellow Motorsport Anti-Roll Bar (mat 1: Per_Coilover)
    r_sway = catmull([
        B(0.000, S_REAR_AXLE + 0.250, 0.238),
        B(0.350, S_REAR_AXLE + 0.250, 0.238),
        B(0.495, S_REAR_AXLE + 0.205, 0.245),
        B(0.575, S_REAR_AXLE + 0.115, 0.262),
    ], n=5)
    add_tube(bm_r, r_sway, ellipse_2d(0.010, 0.010, 12), closed=False, cap=True, mat_idx=1)

    bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
    new_obj(
        "Suspension_Rear",
        bm_r,
        ["Alumunium", "Per_Coilover", "Krom", "Baut_Titanium", "Alumunium_Anodized", "Karet", "Baut_Hitam"],
        mirror=True,
        sharp_angle=38.0,
    )

    # C. Titanium/Stainless Flat-6 Headers + Twin Center Muffler Box Feeding EXHAUST_SPEC (x = +-0.066m!)
    x_tip = EXHAUST_SPEC["x_positions"][0]  # 0.066m -> mirrored to -0.066 and +0.066!
    z_tip = EXHAUST_SPEC["z_center"]        # 0.238m
    s_tip_in = EXHAUST_SPEC["s_start"]      # 3.320m

    bm_ex = bmesh.new()

    # 1. Transverse Titanium/Stainless Central Rear Muffler Box (s = 3.065..3.285, x = -0.275..+0.275)
    muf_prof = rounded_rect_2d(0.195, 0.132, 0.036, seg=4)
    muf_pts = [
        B(-0.275, 3.175, 0.248),
        B(-0.248, 3.175, 0.248),
        B(+0.248, 3.175, 0.248),
        B(+0.275, 3.175, 0.248),
    ]
    add_tube(
        bm_ex,
        muf_pts,
        muf_prof,
        closed=False,
        cap=True,
        mat_idx=0,
        up_hint=Vector((0, 0, 1)),
        scale_list=[(0.84, 0.84), (1.0, 1.0), (1.0, 1.0), (0.84, 0.84)],
    )

    # 2. Twin Equal-Length Flat-6 Exhaust Headers, Side Catalytic Canisters, Crossover Pipes & Center Outlets
    for side in (-1.0, +1.0):
        # 3-into-1 tubular flat-6 header runners from boxer cylinder bank -> side catalyst
        for s_port in (2.63, 2.77, 2.91):
            hdr_pts = catmull([
                B(side * 0.290, s_port, 0.232),
                B(side * 0.355, s_port + 0.03, 0.212),
                B(side * 0.365, 2.965, 0.228),
            ], n=4)
            add_tube(bm_ex, hdr_pts, ellipse_2d(0.021, 0.021, 12), closed=False, cap=True, mat_idx=0)

        # Side Motorsport Valved Catalytic Canister (s = 2.95..3.16, x = +-0.375)
        putar(
            bm_ex,
            B(side * 0.375, 2.950, 0.236),
            Vector((0.0, -1.0, 0.0)),
            [(0.00, 0.028), (0.03, 0.048), (0.18, 0.048), (0.21, 0.028)],
            seg=20,
            tutup=True,
        )

        # Swept Inlet Pipe from side canister -> central titanium muffler box
        inlet_pts = catmull([
            B(side * 0.375, 3.155, 0.236),
            B(side * 0.345, 3.210, 0.242),
            B(side * 0.255, 3.185, 0.248),
        ], n=5)
        add_tube(bm_ex, inlet_pts, ellipse_2d(0.028, 0.028, 16), closed=False, cap=True, mat_idx=0)

        # Twin Center Outlet Stub Pipes feeding EXACTLY into EXHAUST_SPEC (x = +-0.066m, z = 0.238m, s = 3.320m!)
        add_cyl(
            bm_ex,
            B(side * x_tip, 3.255, z_tip + 0.004),
            B(side * x_tip, s_tip_in + 0.008, z_tip),
            0.039,
            seg=18,
            r2=0.041,
            mat_idx=1,
        )

    bmesh.ops.recalc_face_normals(bm_ex, faces=bm_ex.faces)
    new_obj("Exhaust_Center_Muffler", bm_ex, ["Knalpot_Baja", "Knalpot_Hitam"], sharp_angle=38.0)


# ================================================================ 5. MASTER ENTRY POINT
def semua():
    """Build watertight wake-notched wheel-arch liners, flat carbon underbody tray, front venturi
    strakes, motorsport double-wishbone front & multi-link rear suspension with yellow coilovers,
    flat-6/PDK aluminum skidpan, and twin center muffler feeding EXHAUST_SPEC.
    """
    # 1. Watertight 20" Front & 21" Rear wheel-arch liners (cleanly notched for open wake-blade channels!)
    _build_wheel_well(
        "WheelWell_Front",
        s_c=S_FRONT_AXLE,
        z_c=Z_AS_F,
        r_arch=R_ARCH_F,
        x_in=0.505,
        x_wake_wall=0.785,
        x_out=0.935,
        r_deep=0.378,
        is_front=True,
    )
    _build_wheel_well(
        "WheelWell_Rear",
        s_c=S_REAR_AXLE,
        z_c=Z_AS_R,
        r_arch=R_ARCH_R,
        x_in=0.460,
        x_wake_wall=0.818,
        x_out=0.955,
        r_deep=0.396,
        is_front=False,
    )

    # 2. Full flat motorsport carbon underbody tray + twin front venturi strakes + frame rails
    _build_underbody_carbon_tray()

    # 3. Visible motorsport double-wishbone front suspension + yellow track coilovers
    _build_front_double_wishbone_suspension()

    # 4. Rear multi-link suspension + half-shafts + yellow coilovers + flat-6/PDK sump + center muffler box
    _build_rear_multilink_drivetrain_and_exhaust()
