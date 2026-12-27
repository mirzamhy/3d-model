"""Sealed Widebody Wheel-Well Arch Liners, Flat Aero Underbody Tray, Chassis Rails,
Visible Track Coilover Suspension (MacPherson Front + Double-Wishbone Rear), Torsen Diff,
Half-Shafts, and Stainless Cat-Back Exhaust System for Toyota GR86 (ZN8) Custom Widebody.

All coordinates stay strictly above Z >= 0.105m (only tires touch Z = 0.0000m) and strictly
inboard of master body surfaces (SISI, DEPAN_M, BELAKANG_M) and wheel clearance envelopes.
"""
import math

import bmesh
import numpy as np
from mathutils import Vector

from . import common, geometri
from .common import (
    B,
    HALF_WB,
    R_ARCH_F,
    R_ARCH_R,
    S_FRONT_AXLE,
    S_REAR_AXLE,
    WB,
    Z_AS,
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
from .geometri import EXHAUST_SPEC, cor, dasar_frame, lingkar, loft, putar, x_sisi_body


# ================================================================ 1. HELICAL COILOVER & SUSPENSION HELPERS
def _add_helical_spring(bm, p_bot: Vector, p_top: Vector, r_coil: float, r_wire: float,
                        turns: float = 7.5, mat_idx: int = 0):
    """Build a true 3D helical coilover spring between p_bot and p_top using add_tube."""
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
        # Flatten first & last half-turn pitch slightly like real closed-end ground coilover springs
        z_frac = 0.05 * t + 0.90 * mulus((t - 0.04) / 0.92) + 0.05 * t
        ang = t * turns * math.tau
        p = p_bot + n_ax * (length * z_frac) + (u_ax * math.cos(ang) + v_ax * math.sin(ang)) * r_coil
        pts.append(p)
    add_tube(bm, pts, ellipse_2d(r_wire, r_wire, 10), closed=False, cap=True, mat_idx=mat_idx)


def _add_coilover_assembly(bm, p_bot: Vector, p_top: Vector, r_coil: float, r_wire: float):
    """Add full motorsport coilover strut:
    mat 0: Alumunium (shock body & top mount)
    mat 1: Per_Coilover (vivid red helical spring + anodized top plate)
    mat 2: Krom (polished damper piston rod)
    mat 3: Baut_Titanium (threaded spring perches & locking collars)
    """
    axis = p_top - p_bot
    L = axis.length
    n = axis.normalized()

    p = lambda f: p_bot + n * (L * f)

    # Lower clevis / threaded aluminum damper tube (0.00 -> 0.56)
    add_cyl(bm, p(0.00), p(0.56), 0.023, seg=20, mat_idx=0)
    # Polished chrome damper piston rod (0.54 -> 0.94)
    add_cyl(bm, p(0.54), p(0.94), 0.0115, seg=16, mat_idx=2)
    # Bump stop collar
    add_cyl(bm, p(0.76), p(0.84), 0.018, seg=16, mat_idx=0)

    # Lower dual threaded locking spring perches (mat 3: Baut_Titanium)
    for f0, f1, r_p in ((0.24, 0.275, r_coil + 0.006), (0.285, 0.325, r_coil + 0.009)):
        add_cyl(bm, p(f0), p(f1), r_p, seg=20, mat_idx=3)

    # Upper spring seat & red anodized camber top hat (mat 3 + mat 1)
    add_cyl(bm, p(0.855), p(0.895), r_coil + 0.008, seg=20, mat_idx=3)
    add_cyl(bm, p(0.915), p(0.995), r_coil + 0.014, seg=24, mat_idx=1)

    # Vivid red 7.5-turn helical track spring spanning lower perch -> upper seat (mat 1: Per_Coilover)
    _add_helical_spring(bm, p(0.325), p(0.855), r_coil=r_coil, r_wire=r_wire, turns=7.5, mat_idx=1)


# ================================================================ 2. SEALED WIDEBODY WHEEL-WELL ARCH LINERS
def _build_wheel_well(nama: str, s_c: float, r_arch: float, x_in: float, x_out: float,
                      r_deep: float, z_low: float = 0.125):
    """Build a fully sealed widebody wheelhouse tub (curved arch vault + inner bulkhead wall +
    strut tower recess + fore/aft lower splash guards). Mirrored cleanly across X=0.

    Profile tapers smoothly in radius from r_deep (inboard inside body) down to r_arch + 0.001
    at x_out (widebody overfender inner return lip) so it NEVER pokes through the curved overfender
    skin while sealing 100% of the widebody wheel arch with zero see-through holes!
    """
    # Lateral (x, r) stations from inner chassis wall to widebody overfender return lip
    if s_c < 1.0:
        # Front widebody arch (R_ARCH_F = 0.344, x_in = 0.410 -> x_out = 0.938)
        xr_stations = [
            (x_in,  r_deep),
            (0.560, r_deep),
            (0.710, r_deep - 0.002),
            (0.785, r_deep - 0.006),
            (0.850, r_arch + 0.010),
            (0.900, r_arch + 0.004),
            (x_out, r_arch + 0.001),
        ]
    else:
        # Rear widebody arch (R_ARCH_R = 0.346, x_in = 0.420 -> x_out = 0.942)
        xr_stations = [
            (x_in,  r_deep),
            (0.580, r_deep),
            (0.730, r_deep - 0.002),
            (0.805, r_deep - 0.006),
            (0.865, r_arch + 0.010),
            (0.910, r_arch + 0.004),
            (x_out, r_arch + 0.001),
        ]

    # Angular sweep from front bottom to rear bottom (over top of wheel)
    n_arc = 36
    # Use a common base angle envelope based on r_arch so all rows terminate cleanly at z = z_low!
    dz0 = clamp((z_low - Z_AS) / (r_arch + 0.001), -0.92, 0.0)
    a_end = math.asin(dz0)         # Negative angle (rear bottom)
    a_start = math.pi - a_end      # > pi/2 (front bottom)
    angs = np.linspace(a_start, a_end, n_arc)

    # Build thick double-sided vaulted arch liner directly in bmesh (inner face toward wheel + outer back wall)
    # so solidify never thickens toward the tire!
    bm = bmesh.new()
    th_wall = 0.0045

    inner_grid = []
    outer_grid = []
    for x_st, r_st in xr_stations:
        row_in = []
        row_out = []
        for ang in angs:
            ca, sa = math.cos(ang), math.sin(ang)
            s_i = s_c + ca * r_st
            z_i = max(z_low, Z_AS + sa * r_st)
            s_o = s_c + ca * (r_st + th_wall)
            z_o = max(z_low, Z_AS + sa * (r_st + th_wall))
            row_in.append(bm.verts.new(B(x_st, s_i, z_i)))
            row_out.append(bm.verts.new(B(x_st, s_o, z_o)))
        inner_grid.append(row_in)
        outer_grid.append(row_out)

    nx = len(xr_stations)
    # Inner face (visible from inside wheel well) + Outer face (back of liner)
    for i in range(nx - 1):
        for j in range(n_arc - 1):
            # Inner surface
            bm.faces.new((inner_grid[i][j], inner_grid[i + 1][j], inner_grid[i + 1][j + 1], inner_grid[i][j + 1]))
            # Outer back surface
            bm.faces.new((outer_grid[i][j], outer_grid[i][j + 1], outer_grid[i + 1][j + 1], outer_grid[i + 1][j]))

    # Cap front bottom edge (j=0), rear bottom edge (j=-1), and outer lip rim (i=-1)
    for i in range(nx - 1):
        bm.faces.new((inner_grid[i][0], outer_grid[i][0], outer_grid[i + 1][0], inner_grid[i + 1][0]))
        bm.faces.new((inner_grid[i][-1], inner_grid[i + 1][-1], outer_grid[i + 1][-1], outer_grid[i][-1]))
    for j in range(n_arc - 1):
        bm.faces.new((inner_grid[-1][j], outer_grid[-1][j], outer_grid[-1][j + 1], inner_grid[-1][j + 1]))
        bm.faces.new((inner_grid[0][j], inner_grid[0][j + 1], outer_grid[0][j + 1], outer_grid[0][j]))

    # 2. Completely SEALED Inner Chassis Bulkhead Wall at x = x_in (blocks ALL see-through across the car!)
    # Fan/plate spanning the entire arch interior at x = x_in (thickness 6mm inward toward x_in - 0.006)
    wall_poly = [(s_c + math.cos(a) * (r_deep + 0.004), max(z_low, Z_AS + math.sin(a) * (r_deep + 0.004))) for a in angs]
    # Close straight along bottom z = z_low
    wall_poly.append((s_c + math.cos(angs[0]) * (r_deep + 0.004), z_low))

    def _wall_xf(su, zv, h):
        return B(x_in - h, su, zv)

    cor(bm, _wall_xf, wall_poly, (), t0=-0.001, t1=0.006, r0=0.0008, r1=0.0008, n=2)

    # 3. Sleek Tapered Lower Splash Flanges sealing bottom arch corners seamlessly into underbody tray
    # Strictly inboard of SISI(s, z) - 0.025 and low-profile (z = 0.125..0.165) -> zero fender/vent clash!
    for end_sign in (-1.0, +1.0):
        s_end = s_c + end_sign * (r_deep - 0.008)
        s_ext = s_end + end_sign * 0.055
        x_sisi_lo = float(x_sisi_body(s_end, z_low + 0.02)) - 0.028
        x_cap_out = min(x_sisi_lo, 0.745)
        p_grid = [
            (B(x_in,      s_end, z_low),        B(x_cap_out,        s_end, z_low)),
            (B(x_in,      s_end, z_low + 0.045), B(x_cap_out - 0.03, s_end, z_low + 0.045)),
            (B(x_in,      s_ext, z_low + 0.014), B(x_cap_out - 0.05, s_ext, z_low + 0.014)),
            (B(x_in,      s_ext, z_low),        B(x_cap_out - 0.05, s_ext, z_low)),
        ]
        vs = [[bm.verts.new(a), bm.verts.new(b)] for a, b in p_grid]
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new((vs[k][0], vs[k][1], vs[kn][1], vs[kn][0]))
        bm.faces.new((vs[0][0], vs[1][0], vs[2][0], vs[3][0]))
        bm.faces.new((vs[0][1], vs[3][1], vs[2][1], vs[1][1]))

    # 4. Low-Profile Strut Tower Dome recessed neatly inside upper inner wheelhouse (60mm+ below hood!)
    tower_s = s_c + (0.024 if s_c < 1.0 else -0.020)
    tower_x = 0.542 if s_c < 1.0 else 0.518
    tower_z0 = Z_AS + r_deep - 0.035
    tower_z1 = tower_z0 + (0.052 if s_c < 1.0 else 0.028)
    add_cyl(bm, B(tower_x, tower_s, tower_z0), B(tower_x, tower_s, tower_z1), 0.082, seg=24, r2=0.066, cap=True)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(nama, bm, "Karpet", mirror=True, sharp_angle=45.0)


# ================================================================ 3. FLAT AERO UNDERBODY TRAY, RAILS & STRAKES
def _build_underbody_floor_and_rails():
    """Build continuous flat aero underbody floorpan with raised central exhaust/driveshaft tunnel,
    longitudinal frame rails, jacking pinch-welds, aero floor strakes, and front skid tray.
    """
    # Longitudinal stations: (s, x_half_outer, z_base, tunnel_height)
    # Carefully verified inboard of DEPAN_M, SISI, BELAKANG_M, and recessed around both wheel arches!
    stations = [
        (-0.805, 0.190, 0.120, 0.000),  # Front splitter tie-in inside nose tip
        (-0.740, 0.430, 0.120, 0.000),
        (-0.630, 0.620, 0.120, 0.000),
        (-0.460, 0.715, 0.120, 0.000),
        (-0.375, 0.415, 0.122, 0.000),  # Front wheelhouse recess
        (-0.180, 0.415, 0.122, 0.000),
        (+0.180, 0.415, 0.122, 0.020),
        (+0.375, 0.415, 0.122, 0.055),
        (+0.445, 0.735, 0.120, 0.072),  # Full flat cabin floor (39mm inboard of SISI!)
        (+0.900, 0.735, 0.120, 0.074),
        (+1.500, 0.735, 0.120, 0.074),
        (+2.120, 0.748, 0.122, 0.072),
        (+2.200, 0.425, 0.124, 0.068),  # Rear wheelhouse recess
        (+2.575, 0.425, 0.126, 0.064),
        (+2.940, 0.425, 0.128, 0.032),
        (+3.005, 0.670, 0.132, 0.015),  # Rear diffuser floor transition
        (+3.155, 0.545, 0.148, 0.000),  # Upswept into rear diffuser inside BELAKANG_M!
    ]

    # Sample transverse profile from -x_half -> +x_half (with raised central tunnel |x| < 0.135)
    # Build closed thick tray (bottom skin + top skin + side walls) so it's 100% solid & opaque!
    th = 0.012
    u_prof = [-1.0, -0.78, -0.52, -0.34, -0.22, -0.14, -0.07, 0.0, 0.07, 0.14, 0.22, 0.34, 0.52, 0.78, 1.0]

    def _ring_pts(s, xh, zb, tun_h):
        bot = []
        top = []
        for u in u_prof:
            x = u * xh
            # Smooth raised central exhaust/driveshaft tunnel (|x| < 0.145m)
            t_tun = mulus((0.155 - abs(x)) / 0.055)
            z = zb + tun_h * t_tun
            # Subtle rocker lip rise at very outer edge
            z_edge = 0.008 * mulus((abs(u) - 0.88) / 0.12)
            bot.append((x, s, z + z_edge))
            top.append((x, s, z + z_edge + th))
        # Closed cross-section loop: bottom L->R then top R->L
        return bot + list(reversed(top))

    rings = [_ring_pts(*st) for st in stations]
    loft("Underbody_Floor", rings, "Gelap", tutup=True, ujung=(True, True), sudut=38.0)

    # B. Longitudinal Aero Floor Strakes, Chassis Frame Rails, Jacking Pinch-Welds & Front Skid Tray
    bm_aero = bmesh.new()

    # 4 Flat-Floor Longitudinal Aero Strakes (x = +-0.22, +-0.52, s = 0.48..2.08, Z_min = 0.106m)
    for x_strake in (0.225, 0.525):
        strake_prof = [
            (-0.007, 0.000),
            (+0.007, 0.000),
            (+0.004, -0.016),
            (-0.004, -0.016),
        ]
        s_pts = [
            B(x_strake, 0.48, 0.122),
            B(x_strake, 0.55, 0.120),
            B(x_strake, 2.02, 0.120),
            B(x_strake, 2.10, 0.123),
        ]
        add_tube(bm_aero, s_pts, strake_prof, closed=False, cap=True, mat_idx=0)

    # Rocker Jacking Pinch-Weld Ribs along both sills (x = 0.722, s = 0.46..2.10, Z_min = 0.108m)
    pinch_prof = [(-0.005, 0.000), (+0.005, 0.000), (+0.003, -0.014), (-0.003, -0.014)]
    add_tube(
        bm_aero,
        [B(0.722, 0.46, 0.122), B(0.722, 2.10, 0.122)],
        pinch_prof,
        closed=False,
        cap=True,
        mat_idx=1,
    )

    # Twin Longitudinal Chassis Box Frame Rails (x = 0.375, s = -0.46..2.85, z = 0.130..0.188)
    rail_prof = rounded_rect_2d(0.056, 0.058, 0.008, seg=3)
    rail_pts = [
        B(0.370, -0.46, 0.158),
        B(0.370, +0.35, 0.156),
        B(0.370, +2.20, 0.156),
        B(0.375, +2.86, 0.165),
    ]
    add_tube(bm_aero, rail_pts, rail_prof, closed=False, cap=True, mat_idx=1)

    bmesh.ops.recalc_face_normals(bm_aero, faces=bm_aero.faces)
    new_obj("Underbody_Rails_Strakes", bm_aero, ["Plastik", "Gelap"], mirror=True, sharp_angle=38.0)

    # Front Anodized Aluminum Engine Sump Skid Plate (s = -0.52..+0.30, x = +-0.33, z = 0.118m)
    bm_skid = bmesh.new()
    skid_poly = [
        (-0.31, -0.52), (+0.31, -0.52),
        (+0.34, -0.25), (+0.34, +0.30),
        (-0.34, +0.30), (-0.34, -0.25),
    ]
    # 2 realistic NACA cooling slots cut right into the front skid tray!
    slot_l = [(-0.18, -0.34), (-0.11, -0.34), (-0.13, -0.18), (-0.16, -0.18)]
    slot_r = [(+0.11, -0.34), (+0.18, -0.34), (+0.16, -0.18), (+0.13, -0.18)]
    cor(bm_skid, lambda x, s, h: B(x, s, 0.117 + h), skid_poly, [slot_l, slot_r],
        t0=0.0, t1=0.006, r0=0.001, r1=0.001, n=2)
    bmesh.ops.recalc_face_normals(bm_skid, faces=bm_skid.faces)
    new_obj("Front_SkidPlate", bm_skid, "Alumunium_Anodized", sharp_angle=38.0)


# ================================================================ 4. FRONT & REAR TRACK SUSPENSION + COILOVERS
def _build_front_suspension():
    """Build GR86 front MacPherson strut coilovers, forged A-arms, aluminum knuckles,
    steering tie-rods, front subframe crossmember, and vivid red tubular sway bar.
    """
    # A. Front Subframe Crossmember (non-mirrored full span, Alumunium_Anodized)
    bm_sf = bmesh.new()
    # Main front crossbeam & rear rack crossbeam
    add_box(bm_sf, B(0.0, -0.12, 0.188), (0.76, 0.085, 0.052), bev=0.006)
    add_box(bm_sf, B(0.0, +0.15, 0.194), (0.76, 0.075, 0.048), bev=0.006)
    for sx in (-0.355, +0.355):
        add_box(bm_sf, B(sx, 0.015, 0.190), (0.068, 0.34, 0.054), bev=0.006)
    # Steering rack housing (centered at s = +0.125, z = 0.228)
    add_cyl(bm_sf, B(-0.34, 0.125, 0.228), B(+0.34, 0.125, 0.228), 0.024, seg=18)
    bmesh.ops.recalc_face_normals(bm_sf, faces=bm_sf.faces)
    new_obj("Subframe_Front", bm_sf, "Alumunium_Anodized", sharp_angle=38.0)

    # B. Mirrored Front Control Arms, Cast Knuckle Uprights, Tie-Rods & Coilovers
    # Material slots: 0=Alumunium, 1=Per_Coilover, 2=Krom, 3=Baut_Titanium, 4=Alumunium_Anodized, 5=Karet, 6=Baut_Hitam
    bm_f = bmesh.new()

    # Forged Lower A-Arm (mat 4: Alumunium_Anodized)
    p_piv_f = B(0.355, -0.125, 0.190)
    p_piv_r = B(0.355, +0.155, 0.196)
    p_bj = B(0.708, 0.005, 0.196)
    arm_prof = rounded_rect_2d(0.032, 0.022, 0.005, seg=2)
    add_tube(bm_f, [p_piv_f, p_bj], arm_prof, closed=False, cap=True, mat_idx=4)
    add_tube(bm_f, [p_piv_r, p_bj], arm_prof, closed=False, cap=True, mat_idx=4)
    # Central stiffening web connecting A-arm legs
    add_tube(bm_f, [B(0.49, -0.055, 0.193), B(0.49, +0.085, 0.195)],
             rounded_rect_2d(0.024, 0.016, 0.004, seg=2), closed=False, cap=True, mat_idx=4)
    # Pivot bushings
    add_cyl(bm_f, B(0.355, -0.155, 0.190), B(0.355, -0.095, 0.190), 0.021, seg=14, mat_idx=5)
    add_cyl(bm_f, B(0.355, +0.125, 0.196), B(0.355, +0.185, 0.196), 0.021, seg=14, mat_idx=5)

    # Steering Tie-Rod + Ribbed Rubber Rack Boot (mat 6: Baut_Hitam, mat 5: Karet)
    add_cyl(bm_f, B(0.33, 0.125, 0.228), B(0.46, 0.118, 0.230), 0.024, seg=14, r2=0.014, mat_idx=5)
    add_cyl(bm_f, B(0.45, 0.118, 0.230), B(0.695, 0.098, 0.236), 0.0085, seg=12, mat_idx=6)

    # Cast Aluminum Front Upright / Hub Knuckle (mat 0: Alumunium)
    # Stops cleanly at x = 0.725 (inboard of brake shield at x ≈ 0.750 -> ZERO wheel/brake clipping!)
    p_hub = B(0.722, 0.000, 0.315)
    p_clevis = B(0.662, 0.012, 0.405)
    add_cyl(bm_f, B(0.695, 0.000, 0.315), B(0.735, 0.000, 0.315), 0.044, seg=20, mat_idx=0)
    add_tube(bm_f, [p_bj, p_hub, p_clevis], rounded_rect_2d(0.036, 0.032, 0.007, seg=2),
             closed=False, cap=True, mat_idx=0)
    # Steering arm ear on knuckle
    add_tube(bm_f, [p_hub, B(0.695, 0.098, 0.236)], rounded_rect_2d(0.022, 0.018, 0.004, seg=2),
             closed=False, cap=True, mat_idx=0)

    # Track MacPherson Coilover Strut (shifted 15mm inboard for guaranteed 25mm+ inner-tire clearance!)
    p_top = B(0.542, 0.026, 0.685)
    _add_coilover_assembly(bm_f, p_clevis, p_top, r_coil=0.038, r_wire=0.0066)

    # Front Vivid Red Sway Bar Drop End-Link (mat 0: Alumunium) + Sway Bar half (mat 1: Per_Coilover)
    sway_pts = catmull([
        B(0.000, -0.165, 0.205),
        B(0.320, -0.165, 0.205),
        B(0.460, -0.155, 0.220),
        B(0.575, -0.060, 0.255),
    ], n=6)
    add_tube(bm_f, sway_pts, ellipse_2d(0.0115, 0.0115, 12), closed=False, cap=True, mat_idx=1)
    add_cyl(bm_f, B(0.575, -0.060, 0.255), B(0.635, -0.015, 0.435), 0.0065, seg=10, mat_idx=0)

    bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
    new_obj(
        "Suspension_Front",
        bm_f,
        ["Alumunium", "Per_Coilover", "Krom", "Baut_Titanium", "Alumunium_Anodized", "Karet", "Baut_Hitam"],
        mirror=True,
        sharp_angle=38.0,
    )


def _build_rear_suspension_and_diff():
    """Build GR86 rear double-wishbone track suspension, adjustable camber arms, helical red coilovers,
    rear subframe cradle, finned cast-aluminum Torsen differential, driveshaft, and half-shaft axles.
    """
    # A. Rear Subframe Cradle + Finned Torsen Differential + Driveshaft (full symmetric centerline)
    # Material slots: 0=Alumunium_Anodized (subframe), 1=Alumunium (finned diff), 2=Baut_Hitam (driveshaft)
    bm_c = bmesh.new()

    # Rear Subframe Cradle
    add_box(bm_c, B(0.0, 2.385, 0.205), (0.76, 0.065, 0.048), bev=0.006, mat_idx=0)
    add_box(bm_c, B(0.0, 2.755, 0.215), (0.74, 0.065, 0.048), bev=0.006, mat_idx=0)
    for sx in (-0.365, +0.365):
        add_box(bm_c, B(sx, 2.570, 0.210), (0.062, 0.41, 0.052), bev=0.006, mat_idx=0)

    # Finned Cast-Aluminum Rear Torsen Differential (s = 2.575, z = 0.262)
    add_box(bm_c, B(0.0, 2.575, 0.262), (0.235, 0.245, 0.185), bev=0.032, mat_idx=1)
    # Front pinion snout housing
    add_cyl(bm_c, B(0.0, 2.465, 0.258), B(0.0, 2.345, 0.258), 0.058, seg=18, r2=0.040, mat_idx=1)
    # Output axle side flanges
    add_cyl(bm_c, B(-0.155, 2.575, 0.268), B(+0.155, 2.575, 0.268), 0.048, seg=18, mat_idx=1)
    # 7 Vertical Cooling Fins on Rear Diff Cover (iconic GR86/BRZ finned diff cover!)
    for fx in np.linspace(-0.084, 0.084, 7):
        add_box(bm_c, B(float(fx), 2.705, 0.262), (0.008, 0.026, 0.135), bev=0.0015, mat_idx=1)

    # Center Steel/Carbon Driveshaft inside tunnel (s = 0.85 -> 2.35)
    add_cyl(bm_c, B(0.0, 0.850, 0.256), B(0.0, 2.350, 0.256), 0.034, seg=20, mat_idx=2)
    add_cyl(bm_c, B(0.0, 2.330, 0.256), B(0.0, 2.365, 0.256), 0.046, seg=16, mat_idx=2)

    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    new_obj("Drivetrain_RearDiff", bm_c, ["Alumunium_Anodized", "Alumunium", "Baut_Hitam"], sharp_angle=38.0)

    # B. Mirrored Rear Double-Wishbone Suspension, Coilovers & Half-Shaft Axles
    # Material slots: 0=Alumunium, 1=Per_Coilover, 2=Krom, 3=Baut_Titanium, 4=Alumunium_Anodized, 5=Karet, 6=Baut_Hitam
    bm_r = bmesh.new()

    p_hub = B(0.715, 2.575, 0.315)
    p_lo_kn = B(0.700, 2.575, 0.212)
    p_up_kn = B(0.682, 2.548, 0.415)

    # Lower Forged Track Control Arm (mat 4: Alumunium_Anodized)
    arm_p = rounded_rect_2d(0.034, 0.026, 0.005, seg=2)
    add_tube(bm_r, [B(0.355, 2.480, 0.208), p_lo_kn], arm_p, closed=False, cap=True, mat_idx=4)
    add_tube(bm_r, [B(0.355, 2.665, 0.212), p_lo_kn], arm_p, closed=False, cap=True, mat_idx=4)
    # Adjustable Rear Toe Link (mat 1: vivid red anodized turnbuckle!)
    add_cyl(bm_r, B(0.360, 2.715, 0.228), B(0.695, 2.665, 0.242), 0.011, seg=12, mat_idx=1)

    # Upper Adjustable Track Camber Arm (mat 4 + red adjuster collar)
    add_tube(bm_r, [B(0.390, 2.490, 0.418), p_up_kn],
             rounded_rect_2d(0.022, 0.018, 0.004, seg=2), closed=False, cap=True, mat_idx=4)
    add_tube(bm_r, [B(0.390, 2.620, 0.418), p_up_kn],
             rounded_rect_2d(0.022, 0.018, 0.004, seg=2), closed=False, cap=True, mat_idx=4)

    # Rear Cast Aluminum Hub Upright (mat 0: Alumunium)
    add_cyl(bm_r, B(0.688, 2.575, 0.315), B(0.730, 2.575, 0.315), 0.044, seg=20, mat_idx=0)
    add_tube(bm_r, [p_lo_kn, p_hub, p_up_kn],
             rounded_rect_2d(0.034, 0.030, 0.006, seg=2), closed=False, cap=True, mat_idx=0)

    # Rear Half-Shaft Axle + Inner/Outer Ribbed Rubber CV Boots (mat 6: Baut_Hitam, mat 5: Karet)
    p_ax0 = B(0.145, 2.575, 0.268)
    p_ax1 = B(0.700, 2.575, 0.315)
    add_cyl(bm_r, p_ax0, p_ax1, 0.017, seg=16, mat_idx=6)
    # Inner & outer CV joint boots (tapered bellows)
    add_cyl(bm_r, B(0.145, 2.575, 0.268), B(0.245, 2.575, 0.276), 0.044, seg=16, r2=0.022, mat_idx=5)
    add_cyl(bm_r, B(0.610, 2.575, 0.307), B(0.695, 2.575, 0.315), 0.022, seg=16, r2=0.042, mat_idx=5)
    # Bulkhead pass-through grommet collar at x = 0.42
    add_cyl(bm_r, B(0.405, 2.575, 0.290), B(0.435, 2.575, 0.292), 0.036, seg=16, mat_idx=5)

    # Rear Track Coilover Assembly (clearly visible peeking behind rear wheel!)
    p_rc_bot = B(0.608, 2.532, 0.228)
    p_rc_top = B(0.518, 2.552, 0.628)
    _add_coilover_assembly(bm_r, p_rc_bot, p_rc_top, r_coil=0.036, r_wire=0.0064)

    # Rear Vivid Red Sway Bar (mat 1: Per_Coilover)
    r_sway = catmull([
        B(0.000, 2.775, 0.225),
        B(0.320, 2.775, 0.225),
        B(0.480, 2.735, 0.232),
        B(0.575, 2.640, 0.245),
    ], n=5)
    add_tube(bm_r, r_sway, ellipse_2d(0.0095, 0.0095, 12), closed=False, cap=True, mat_idx=1)

    bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
    new_obj(
        "Suspension_Rear",
        bm_r,
        ["Alumunium", "Per_Coilover", "Krom", "Baut_Titanium", "Alumunium_Anodized", "Karet", "Baut_Hitam"],
        mirror=True,
        sharp_angle=38.0,
    )


# ================================================================ 5. STAINLESS CAT-BACK EXHAUST MIDPIPE & MUFFLERS
def _build_exhaust_midpipe_and_mufflers():
    """Build stainless steel center exhaust midpipe, brushed resonator, Y-split, and twin rear
    muffler canisters terminating cleanly right at EXHAUST_SPEC['s_start'] = 3.240m.
    """
    bm = bmesh.new()
    r_pipe = 0.031

    # 1. Center Cat-Back Exhaust Midpipe from front header collector -> around rear diff -> Y-junction
    mid_ctrl = [
        B(0.060, 0.320, 0.168),
        B(0.045, 0.650, 0.166),
        B(0.035, 1.150, 0.166),
        B(0.035, 1.780, 0.166),
        B(0.075, 2.180, 0.168),
        B(0.185, 2.460, 0.172),  # Sweeps cleanly beside rear differential!
        B(0.185, 2.720, 0.174),
        B(0.040, 2.860, 0.182),  # Central Y-collector
    ]
    mid_pts = catmull(mid_ctrl, n=6)
    add_tube(bm, mid_pts, ellipse_2d(r_pipe, r_pipe, 18), closed=False, cap=True, mat_idx=0)

    # 2. Midpipe Stainless Resonator Canister + Flanged Welds (s = 1.24 .. 1.66)
    res_prof = [
        (0.00, 0.032),
        (0.03, 0.052),
        (0.39, 0.052),
        (0.42, 0.032),
    ]
    putar(bm, B(0.035, 1.240, 0.166), Vector((0.0, -1.0, 0.0)), res_prof, seg=24, tutup=True)
    # Catalytic / front collector bullet canister (s = 0.54 .. 0.84)
    putar(bm, B(0.048, 0.540, 0.166), Vector((0.0, -1.0, 0.0)),
          [(0.00, 0.032), (0.03, 0.048), (0.27, 0.048), (0.30, 0.032)], seg=22, tutup=True)

    # 3. Sculpted Dual Y-Split Pipes + Twin Rear Stainless Muffler Canisters (Left & Right)
    # Mates cleanly to EXHAUST_SPEC quad tips (x = +-0.485, +-0.600, z = 0.198, s_start = 3.240)!
    x_pos_a, x_pos_b = EXHAUST_SPEC["x_positions"]  # (0.485, 0.600)
    z_tip = EXHAUST_SPEC["z_center"]                 # 0.198
    s_tip_in = EXHAUST_SPEC["s_start"]               # 3.240
    x_muf = 0.5 * (x_pos_a + x_pos_b)                # 0.5425

    for side in (-1.0, +1.0):
        # Y-branch pipe from central collector -> rear muffler inlet
        branch_pts = catmull([
            B(0.040,        2.860, 0.182),
            B(side * 0.220, 2.910, 0.192),
            B(side * 0.420, 2.965, 0.205),
            B(side * x_muf, 3.015, 0.212),
        ], n=6)
        add_tube(bm, branch_pts, ellipse_2d(0.028, 0.028, 16), closed=False, cap=True, mat_idx=0)

        # Brushed Stainless Oval Rear Muffler Canister (s = 2.98 .. 3.21, stops cleanly ahead of s_start=3.240!)
        muf_prof = rounded_rect_2d(0.205, 0.118, 0.032, seg=4)
        muf_pts = [
            B(side * x_muf, 2.985, 0.214),
            B(side * x_muf, 3.005, 0.214),
            B(side * x_muf, 3.195, 0.212),
            B(side * x_muf, 3.215, 0.212),
        ]
        add_tube(
            bm,
            muf_pts,
            muf_prof,
            closed=False,
            cap=True,
            mat_idx=0,
            scale_list=[(0.86, 0.86), (1.0, 1.0), (1.0, 1.0), (0.88, 0.88)],
        )

        # Twin Outlet Stub Pipes connecting muffler rear face (s=3.20) to exact EXHAUST_SPEC tips (s=3.245)!
        for x_out in (x_pos_a, x_pos_b):
            add_cyl(
                bm,
                B(side * x_out, 3.195, z_tip + 0.008),
                B(side * x_out, s_tip_in + 0.006, z_tip),
                0.034,
                seg=16,
                r2=0.036,
                mat_idx=0,
            )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    new_obj("Exhaust_Midpipe_Mufflers", bm, "Knalpot_Baja", sharp_angle=38.0)


# ================================================================ 6. MASTER ENTRY POINT
def semua():
    """Build sealed widebody wheel-wells, flat aero underbody tray, suspension, diff, and exhaust."""
    # 1. Sealed widebody front & rear wheel-well arch liners (mirrored)
    _build_wheel_well("WheelWell_Front", S_FRONT_AXLE, R_ARCH_F, x_in=0.410, x_out=0.938, r_deep=0.366)
    _build_wheel_well("WheelWell_Rear",  S_REAR_AXLE,  R_ARCH_R, x_in=0.420, x_out=0.942, r_deep=0.368)

    # 2. Continuous flat aero underbody tray, frame rails, pinch-welds, strakes & front skid plate
    _build_underbody_floor_and_rails()

    # 3. Visible track suspension (MacPherson front + Double-Wishbone rear), red coilovers & Torsen diff
    _build_front_suspension()
    _build_rear_suspension_and_diff()

    # 4. Stainless center exhaust midpipe, resonator, Y-split & twin rear muffler canisters
    _build_exhaust_midpipe_and_mufflers()
