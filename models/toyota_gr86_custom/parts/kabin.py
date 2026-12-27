"""Track-Street Sport Coupe Cockpit & Interior for Toyota GR86 (ZN8) Custom Widebody.

Coordinates in working space (x right, s behind front axle, z up), converted via B(x, s, z).
RHD (JDM/Indonesia) layout per CABIN_SPEC: driver on +X (x=+0.355), passenger on -X (x=-0.355).
All assemblies stay strictly inside the exterior shell (ATAP, SISI) and CABIN_SPEC envelope.
"""
import math

import bmesh
import numpy as np
from mathutils import Matrix, Vector

from . import common
from .common import (
    B,
    HALF_WB,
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
from .geometri import (
    ATAP,
    CABIN_SPEC,
    SISI,
    baut,
    bulat,
    cor,
    lingkar,
    loft,
    papan,
    putar,
    rangka3,
    x_roof_rail,
    x_sisi_body,
    z_belt,
    z_roof_rail,
    z_roof_surface,
)


# ================================================================ HELPERS
def _f(val):
    """Extract float safely from 0-D or 1-D numpy scalar/array."""
    arr = np.asarray(val, float)
    return float(arr.reshape(-1)[0])


def _x_door_wall(s, z):
    """Safe inner door wall X envelope strictly inside SISI and capped for L < 1.50 m."""
    xs = _f(x_sisi_body(s, z))
    return min(xs - 0.115, 0.728)


def _z_roof_safe(x, s, margin=0.042):
    """Safe interior ceiling height strictly below ATAP and CABIN_SPEC roof_inner_z."""
    zr = _f(z_roof_surface(abs(x), s))
    return min(zr - margin, CABIN_SPEC["roof_inner_z"] - 0.002)


def _finalize_bm(
    name,
    bm,
    mat,
    *,
    mirror=False,
    sharp_angle=44.0,
    box_uv_scale=4.0,
    bevel=0.0,
    bevel_seg=2,
    solidify=0.0,
    weighted=True,
):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(
        name,
        bm,
        mat,
        mirror=mirror,
        sharp_angle=sharp_angle,
        box_uv_scale=box_uv_scale,
        bevel=bevel,
        bevel_seg=bevel_seg,
        solidify=solidify,
        weighted=weighted,
    )


def _add_tube_work(bm, pts_ws, prof_2d, closed=False, cap=True, mat_idx=0, up_hint=Vector((0, 0, 1)), scale_list=None):
    pts_b = [B(p[0], p[1], p[2]) for p in pts_ws]
    return add_tube(bm, pts_b, prof_2d, closed=closed, cap=cap, mat_idx=mat_idx, up_hint=up_hint, scale_list=scale_list)


def _frame_facing_driver(center_ws, tilt_deg=14.0):
    """Return rangka3(origin, u, v, n) for a screen/panel facing the driver (+s / -Y in Blender).
    u = +X (driver's right), v = +Z tilted forward (+Y), n = -Y tilted slightly up (+Z).
    Guarantees un-mirrored, upright (0..1, 0..1) UVs when passed to geometri.papan().
    """
    rad = math.radians(tilt_deg)
    u = Vector((1.0, 0.0, 0.0))
    v = Vector((0.0, math.sin(rad), math.cos(rad))).normalized()
    n = Vector((0.0, -math.cos(rad), math.sin(rad))).normalized()
    return rangka3(B(*center_ws), u, v, n)


# ================================================================ 1. TUB, FLOOR, PARCEL SHELF, PILLARS, HEADLINER & MIRROR
def _build_tub_and_floor():
    # 1A. Continuous sculpted cabin floor pan + center transmission tunnel + front toe-board + rear shelf
    s_stations = [
        0.565, 0.610, 0.670, 0.780, 0.950, 1.150, 1.380,
        1.620, 1.820, 1.960, 2.080, 2.220, 2.360, 2.540,
    ]
    u_vals = np.linspace(-1.0, 1.0, 29)
    rows = []
    for s in s_stations:
        xw = min(_f(x_sisi_body(s, 0.30)) - 0.115, 0.710)
        # Taper slightly at firewall & rear parcel shelf
        if s < 0.66:
            xw = min(xw, 0.675)
        if s > 2.25:
            xw = min(xw, 0.675 - 0.04 * clamp((s - 2.25) / 0.30, 0.0, 1.0))

        # Base longitudinal elevation: front toe-board -> flat floor -> rear 2+2 kick-up -> parcel shelf
        if s < 0.67:
            t_fw = clamp((0.67 - s) / 0.105, 0.0, 1.0)
            z_base = 0.210 + 0.145 * (t_fw ** 1.45)
        elif s <= 1.85:
            z_base = 0.210
        elif s <= 2.10:
            t_r = float(mulus((s - 1.85) / 0.25))
            z_base = 0.210 + 0.245 * t_r
        else:
            t_sh = float(mulus((s - 2.10) / 0.44))
            z_base = 0.455 + 0.265 * t_sh  # rises cleanly to 0.720 beneath fastback glass (glass ~1.02)

        # Center transmission tunnel height (prominent along cabin, blends cleanly into rear shelf)
        tun_fade_f = float(mulus((s - 0.56) / 0.08))
        tun_fade_r = float(mulus((2.12 - s) / 0.26))
        h_tun = 0.150 * tun_fade_f * tun_fade_r  # reaches z = 0.360

        ring = []
        for u in u_vals:
            x = float(u * xw)
            ax = abs(x)
            # Transmission tunnel hump (|x| <= 0.16)
            t_tun = float(mulus((0.165 - ax) / 0.070))
            # Outer rocker sill step up (|u| > 0.88)
            t_sill = float(mulus((abs(u) - 0.86) / 0.14))
            sill_h = 0.095 * float(mulus((2.15 - s) / 0.25))
            z = z_base + h_tun * t_tun + sill_h * t_sill
            ring.append((x, s, z))
        rows.append(ring)

    loft("Kabin_Lantai_Karpet", rows, "Karpet", uv=3.5, sudut=48.0, tebal=0.008)

    # 1B. Sealed front firewall bulkhead (s = 0.565, z = 0.32..0.785) closing engine-bay light path
    fw_rows = []
    for z in np.linspace(0.320, 0.785, 8):
        xw = min(_f(x_sisi_body(0.565, z)) - 0.118, 0.680)
        s_cur = 0.562 + 0.014 * math.sin(((z - 0.32) / 0.465) * math.pi)
        fw_rows.append([(float(u * xw), s_cur, float(z)) for u in np.linspace(-1.0, 1.0, 15)])
    loft("Kabin_Firewall", fw_rows, "Karpet", uv=3.0, sudut=45.0, tebal=0.006)

    # 1C. Rear trunk-divider bulkhead closing behind parcel shelf at s = 2.54
    rb_rows = []
    for z in np.linspace(0.420, 0.755, 6):
        xw = min(_f(x_sisi_body(2.54, z)) - 0.150, 0.640)
        rb_rows.append([(float(u * xw), 2.542, float(z)) for u in np.linspace(-1.0, 1.0, 13)])
    loft("Kabin_Sekat_Belakang", rb_rows, "Karpet", uv=3.0, sudut=45.0, tebal=0.006)

    # 1D. Rear inner quarter side trim panels (s = 1.67..2.54, z = 0.30..z_belt-0.04) + strut-tower domes
    q_s = [1.67, 1.82, 1.98, 2.14, 2.30, 2.44, 2.54]
    q_rows = []
    for s in q_s:
        z_lo = 0.300 if s < 1.92 else 0.300 + 0.25 * float(mulus((s - 1.92) / 0.45))
        z_hi = min(_f(z_belt(s)) - 0.032, 0.875)
        row = []
        for t in np.linspace(0.0, 1.0, 9):
            z = z_lo + (z_hi - z_lo) * t
            xw = min(_f(x_sisi_body(s, z)) - 0.125, 0.710)
            # Inward wheelhouse / strut tower bulge centered around (s=2.30, z=0.52)
            tower = 0.105 * math.exp(-((s - 2.30) / 0.22) ** 2 - ((z - 0.52) / 0.16) ** 2)
            # Smooth inward lip at beltline top
            top_in = 0.035 * (t ** 3.0)
            row.append((xw - tower - top_in, s, z))
        q_rows.append(row)
    loft("Kabin_Sisi_Belakang", q_rows, "Dasbor", uv=16.0, sudut=44.0, cermin=True, tebal=0.006)

    # Sculpted rear strut tower flat-top mounting domes (at x = ±0.515, s = 2.30, z = 0.54) for rollcage anchors
    bm_st = bmesh.new()
    putar(
        bm_st,
        B(0.515, 2.300, 0.440),
        Vector((0.0, 0.0, 1.0)),
        [(0.0, 0.118), (0.075, 0.102), (0.095, 0.088), (0.102, 0.080)],
        seg=24,
        tutup=True,
    )
    _finalize_bm("Kabin_Strut_Tower", bm_st, "Dasbor", mirror=True, box_uv_scale=16.0)

    # 1E. Sport floor mats with red stitched border (driver + passenger) + anodized door sill kick plates
    bm_mat = bmesh.new()
    bm_pip = bmesh.new()
    for sx in (1.0, -1.0):
        outline = [
            (sx * 0.195, 0.720),
            (sx * 0.575, 0.720),
            (sx * 0.595, 1.240),
            (sx * 0.185, 1.240),
        ]
        outline_r = bulat(outline, 0.035, 5)
        X_fl = rangka3(B(0.0, 0.0, 0.214), Vector((1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)))
        cor(bm_mat, X_fl, outline_r, t0=0.0, t1=0.007, r0=0.0, r1=0.0025, n=3)
        pip_pts = [(p[0], p[1], 0.220) for p in outline_r]
        _add_tube_work(bm_pip, pip_pts, ellipse_2d(0.0032, 0.0028, 8), closed=True, cap=False)
    _finalize_bm("Kabin_Karpet_Mat", bm_mat, "Karpet", box_uv_scale=5.0)
    _finalize_bm("Kabin_Karpet_Jahitan", bm_pip, "Jahitan_Merah", box_uv_scale=4.0)

    # Door sill scuff plates (Anodized + red GR accent strip)
    bm_sill = bmesh.new()
    add_box(bm_sill, B(0.662, 1.100, 0.298), (0.056, 0.940, 0.008), bev=0.002)
    _finalize_bm("Kabin_Sill_Plate", bm_sill, "Alumunium_Anodized", mirror=True, box_uv_scale=4.0)

    bm_sill_r = bmesh.new()
    add_box(bm_sill_r, B(0.648, 1.100, 0.303), (0.008, 0.760, 0.003), bev=0.001)
    _finalize_bm("Kabin_Sill_Aksen", bm_sill_r, "GR_Merah", mirror=True, box_uv_scale=4.0)


def _build_pillars_headliner_mirror():
    # 1F. Inner A-pillar trim (s = 0.575 .. 1.080, sleek contoured molding connecting dash corner to headliner)
    a_pts = []
    for s in np.linspace(0.575, 1.080, 14):
        xr = _f(x_roof_rail(s))
        zr = _f(z_roof_rail(s))
        t = (s - 0.575) / (1.080 - 0.575)
        x_in = xr - 0.056 + 0.010 * t
        z_in = min(zr - 0.048, _z_roof_safe(x_in, s, 0.046))
        # Blend base cleanly into dashboard upper outer corner (z ~ 0.805)
        if t < 0.15:
            z_in = min(z_in, 0.805 + (z_in - 0.805) * (t / 0.15))
        a_pts.append((x_in, float(s), z_in))
    bm_pa = bmesh.new()
    _add_tube_work(bm_pa, a_pts, ellipse_2d(0.015, 0.022, 14), closed=False, cap=True)
    _finalize_bm("Pilar_A_Dalam", bm_pa, "Alcantara", mirror=True, box_uv_scale=18.0)

    # 1G. Inner B-pillar trim (s = 1.732, z = 0.42 .. 1.148 flush to headliner) + seatbelt upper D-ring loop
    b_pts = []
    for z in np.linspace(0.420, 1.148, 10):
        xs = _f(x_sisi_body(1.732, z))
        xr = _f(x_roof_rail(1.732))
        x_in = min(xs - 0.118, 0.702)
        if z > 0.86:
            t = clamp((z - 0.86) / (1.148 - 0.86), 0.0, 1.0)
            x_in = min(x_in, (1.0 - t) * 0.676 + t * (xr - 0.044))
        b_pts.append((x_in, 1.732, float(z)))
    bm_pb = bmesh.new()
    _add_tube_work(bm_pb, b_pts, ellipse_2d(0.020, 0.032, 14), closed=False, cap=True, up_hint=Vector((1, 0, 0)))
    _finalize_bm("Pilar_B_Dalam", bm_pb, "Dasbor", mirror=True, box_uv_scale=16.0)

    # Seatbelt upper guide ring on B-pillar
    bm_sb = bmesh.new()
    X_sb = rangka3(B(0.545, 1.718, 1.025), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0)))
    cor(bm_sb, X_sb, bulat([(-0.026, -0.018), (0.026, -0.018), (0.020, 0.018), (-0.020, 0.018)], 0.008, 4),
        lubang=[bulat([(-0.016, -0.007), (0.016, -0.007), (0.014, 0.005), (-0.014, 0.005)], 0.003, 3)],
        t0=0.0, t1=0.010, r0=0.0015, r1=0.0015, n=3)
    _finalize_bm("Sabuk_Ring_B", bm_sb, "Krom_Gelap", mirror=True, box_uv_scale=4.0)

    # 1H. Inner C-pillar sail trim sweeping smoothly from headliner corner down into rear quarter beltline
    c_pts = []
    for s in np.linspace(2.015, 2.530, 14):
        t = (s - 2.015) / (2.530 - 2.015)
        xr = _f(x_roof_rail(s))
        zr = _f(z_roof_rail(s))
        x_in = xr - 0.048 + 0.045 * (t ** 1.6)
        x_in = min(x_in, _f(x_sisi_body(s, zr - 0.06)) - 0.095, 0.665)
        z_roof_lim = min(zr - 0.056, _z_roof_safe(x_in, s, 0.054))
        # Taper smoothly down into rear quarter top (z ~ 0.855 at s = 2.53) so it never floats!
        z_in = z_roof_lim * (1.0 - t ** 2.2) + 0.855 * (t ** 2.2)
        z_in = min(z_in, z_roof_lim)
        c_pts.append((x_in, float(s), z_in))
    bm_pc = bmesh.new()
    _add_tube_work(bm_pc, c_pts, ellipse_2d(0.018, 0.028, 14), closed=False, cap=True)
    _finalize_bm("Pilar_C_Dalam", bm_pc, "Alcantara", mirror=True, box_uv_scale=18.0)

    # 1I. Dark sculpted Alcantara headliner strictly between windshield header (s=1.08) and rear glass header (s=2.03)
    hl_s = np.linspace(1.080, 2.030, 14)
    hl_u = np.linspace(-1.0, 1.0, 21)
    hl_rows = []
    for s in hl_s:
        xr = _f(x_roof_rail(s)) - 0.040
        row = []
        for u in hl_u:
            x = float(u * xr)
            # Slight downward roll at cant-rail edge to meet A/B/C pillars cleanly
            edge_drop = 0.014 * (abs(u) ** 4.0)
            z = _z_roof_safe(x, s, margin=0.044) - edge_drop
            row.append((x, float(s), z))
        hl_rows.append(row)
    loft("Plafon_Alcantara", hl_rows, "Alcantara", uv=16.0, sudut=45.0, tebal=0.007)

    # Overhead map-light & dome console (tucked cleanly under front of headliner)
    bm_ov = bmesh.new()
    X_ov = rangka3(B(0.0, 1.155, 1.168), Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, -1)))
    cor(bm_ov, X_ov, bulat([(-0.072, -0.055), (0.072, -0.055), (0.062, 0.055), (-0.062, 0.055)], 0.014, 4),
        t0=0.0, t1=0.018, r0=0.002, r1=0.005, n=3)
    _finalize_bm("Konsol_Atap", bm_ov, "Plastik_Halus", box_uv_scale=4.0)

    # Slim folded Alcantara sun visors (left & right)
    bm_sv = bmesh.new()
    add_box(bm_sv, B(0.285, 1.145, 1.168), (0.285, 0.110, 0.013), rot_deg=(-8.0, 4.0, 0.0), bev=0.004)
    _finalize_bm("Sun_Visor", bm_sv, "Alcantara", mirror=True, box_uv_scale=18.0)

    # 1J. Frameless interior rear-view mirror suspended from top center of windshield (x=0, s=0.94, z=1.12)
    bm_mb = bmesh.new()
    # Windshield mounting foot (windshield at s=0.92 is z=1.148 -> mount cleanly inside at z=1.140)
    add_cyl(bm_mb, B(0.0, 0.915, 1.140), B(0.0, 0.922, 1.128), 0.014, seg=14)
    # Articulated dark stalk down to mirror pivot at (0, 0.945, 1.120)
    _add_tube_work(
        bm_mb,
        [(0.0, 0.920, 1.132), (0.0, 0.935, 1.123), (0.0, 0.948, 1.120)],
        ellipse_2d(0.0075, 0.0075, 12),
        closed=False,
        cap=True,
    )
    # Sleek beveled frameless trapezoidal mirror housing centered at (0, 0.955, 1.116)
    X_mir = _frame_facing_driver((0.0, 0.955, 1.116), tilt_deg=6.0)
    mir_poly = bulat([(-0.106, -0.025), (0.106, -0.025), (0.096, 0.026), (-0.096, 0.026)], 0.009, 4)
    cor(bm_mb, X_mir, mir_poly, t0=-0.018, t1=0.002, r0=0.004, r1=0.0018, n=3)
    _finalize_bm("Spion_Dalam_Housing", bm_mb, "Plastik_Halus", box_uv_scale=4.0)

    # Reflective mirror glass face facing driver
    bm_mg = bmesh.new()
    mir_glass = bulat([(-0.100, -0.021), (0.100, -0.021), (0.091, 0.022), (-0.091, 0.022)], 0.007, 4)
    cor(bm_mg, X_mir, mir_glass, t0=0.0015, t1=0.0035, r0=0.0, r1=0.0006, n=2)
    _finalize_bm("Spion_Dalam_Kaca", bm_mg, "Cermin", box_uv_scale=4.0)


# ================================================================ 2. GR86 HORIZONTAL SPORT DASHBOARD
def _build_dashboard():
    # 2A. Main horizontal low flat-topped GR86 dashboard body (x = -0.68..+0.68, s = 0.58..0.88, z = 0.64..0.822)
    dx = CABIN_SPEC["driver_x"]  # +0.355
    base_sec = [
        (0.582, 0.785),  # front cowl base under windshield (windshield is z~0.90 here!)
        (0.640, 0.806),  # upper deck front
        (0.730, 0.818),  # iconic flat top crown
        (0.830, 0.816),  # sharp upper brow lip
        (0.854, 0.798),  # brow chamfer
        (0.856, 0.728),  # mid vertical fascia (screen / carbon trim plane)
        (0.844, 0.688),  # lower step ledge
        (0.830, 0.638),  # lower knee fascia
        (0.775, 0.602),  # lower undercut
        (0.685, 0.605),  # underside toward firewall
        (0.585, 0.675),  # front closure
    ]
    xs = np.linspace(-0.678, 0.678, 41)
    dash_rows = []
    for x in xs:
        ax = abs(x)
        # Gentle wrap-back at outer ends to meet the door cards cleanly
        wrap_s = 0.026 * (max(0.0, (ax - 0.36) / 0.32) ** 1.8)
        # Subtle upward crown toward center and slight dip at outer ends
        dz_x = -0.012 * ((ax / 0.68) ** 2.2)
        # Recess driver gauge pocket forward cleanly so Layar_Meter is 100% unoccluded inside hood!
        in_gauge = float(mulus((0.158 - abs(x - dx)) / 0.030))
        # Slight center recess behind infotainment bezel so 100% of Layar_Tengah shines cleanly!
        in_info = float(mulus((0.125 - ax) / 0.025))
        ring = []
        for s0, z0 in base_sec:
            s_cur = s0 + wrap_s
            z_cur = z0 + dz_x
            if in_gauge > 0.0 and s0 > 0.78 and 0.70 <= z0 <= 0.82:
                s_cur -= 0.048 * in_gauge
                z_cur -= 0.032 * in_gauge
            elif in_info > 0.0 and s0 > 0.78 and 0.68 <= z0 <= 0.82:
                s_cur -= 0.018 * in_info
            ring.append((float(x), s_cur, z_cur))
        dash_rows.append(ring)
    loft("Dasbor_Utama", dash_rows, "Dasbor", tutup=True, ujung=(True, True), uv=16.0, sudut=42.0)

    # Lower center stack bridging dashboard down into the center console (x = -0.135..+0.135, z = 0.48..0.66)
    cs_rows = []
    for t in np.linspace(0.0, 1.0, 8):
        z = 0.655 - 0.175 * t
        s_front = 0.740
        s_back = 0.855 + 0.032 * t
        hw = 0.132 - 0.012 * t
        cs_rows.append([
            (-hw, s_front, z), (-hw, s_back, z),
            (hw, s_back, z), (hw, s_front, z),
        ])
    loft("Dasbor_Center_Stack", cs_rows, "Dasbor", tutup=True, ujung=(True, True), uv=16.0, sudut=38.0)

    # Upper Alcantara dash pad cover + vivid red contrast stitch piping along leading brow
    alc_rows = []
    for x in np.linspace(-0.640, 0.640, 35):
        ax = abs(x)
        wrap_s = 0.024 * (max(0.0, (ax - 0.36) / 0.32) ** 1.8)
        dz_x = -0.012 * ((ax / 0.68) ** 2.2)
        in_gauge = float(mulus((0.155 - abs(x - dx)) / 0.025))
        row = []
        for s0, z0 in ((0.690, 0.816), (0.758, 0.822), (0.826, 0.820), (0.846, 0.806)):
            s_cur = s0 + wrap_s - (0.045 * in_gauge if s0 > 0.76 else 0.0)
            z_cur = z0 + dz_x - (0.025 * in_gauge if s0 > 0.76 else 0.0)
            row.append((float(x), s_cur, z_cur))
        alc_rows.append(row)
    loft("Dasbor_Pad_Alcantara", alc_rows, "Alcantara", uv=18.0, sudut=45.0, tebal=0.005)

    bm_dstitch = bmesh.new()
    stitch_pts = []
    for x in np.linspace(-0.635, 0.635, 38):
        ax = abs(x)
        wrap_s = 0.024 * (max(0.0, (ax - 0.36) / 0.32) ** 1.8)
        dz_x = -0.012 * ((ax / 0.68) ** 2.2)
        if 0.178 < x < 0.532:
            if len(stitch_pts) >= 2:
                _add_tube_work(bm_dstitch, stitch_pts, ellipse_2d(0.0022, 0.0022, 8), closed=False, cap=True)
            stitch_pts = []
            continue
        stitch_pts.append((float(x), 0.833 + wrap_s, 0.819 + dz_x))
    if len(stitch_pts) >= 2:
        _add_tube_work(bm_dstitch, stitch_pts, ellipse_2d(0.0022, 0.0022, 8), closed=False, cap=True)
    _finalize_bm("Dasbor_Jahitan_Merah", bm_dstitch, "Jahitan_Merah", box_uv_scale=4.0)

    # Windshield defroster vent recess strip along cowl top
    bm_def = bmesh.new()
    add_box(bm_def, B(0.0, 0.645, 0.808), (0.840, 0.036, 0.006), rot_deg=(-8.0, 0.0, 0.0), bev=0.001)
    _finalize_bm("Dasbor_Defroster", bm_def, "Gelap", box_uv_scale=4.0)

    # 2B. Driver-side (x = +0.355) sculpted Gauge Cluster Hood (Alcantara) + Glowing Digital Track Tachometer (Layar_Meter)
    hood_arch_u = np.linspace(-1.0, 1.0, 27)
    hood_s_stations = [
        (0.735, 0.030, 0.172),
        (0.785, 0.078, 0.178),
        (0.835, 0.092, 0.182),
        (0.885, 0.094, 0.182),
        (0.916, 0.088, 0.180),
    ]
    hood_rows = []
    for s_st, h_arch, hw in hood_s_stations:
        row = []
        for u in hood_arch_u:
            arch = max(0.0, math.cos(u * math.pi * 0.5)) ** 0.24
            x = dx + float(u * hw)
            z = 0.762 + (0.042 + h_arch) * arch
            row.append((x, s_st, z))
        hood_rows.append(row)
    loft("Dasbor_Hood_Meter", hood_rows, "Alcantara", uv=18.0, sudut=42.0, tebal=0.010)

    # Red stitching piping tracing the front visor lip of the gauge cluster hood
    bm_hpip = bmesh.new()
    hpip_pts = []
    for u in np.linspace(-0.96, 0.96, 27):
        arch = max(0.0, math.cos(u * math.pi * 0.5)) ** 0.24
        hpip_pts.append((dx + float(u * 0.181), 0.917, 0.763 + 0.130 * arch))
    _add_tube_work(bm_hpip, hpip_pts, ellipse_2d(0.0024, 0.0024, 8), closed=False, cap=True)
    _finalize_bm("Dasbor_Hood_Jahitan", bm_hpip, "Jahitan_Merah", box_uv_scale=4.0)

    # Recessed cluster bezel housing + dark metallic surround frame (100% tucked inside hood, 100% clear of dash!)
    X_gauge = _frame_facing_driver((dx, 0.860, 0.816), tilt_deg=10.0)
    bm_gb = bmesh.new()
    outer_g = bulat([(-0.144, -0.050), (0.144, -0.050), (0.132, 0.049), (-0.132, 0.049)], 0.012, 4)
    inner_g = bulat([(-0.129, -0.043), (0.129, -0.043), (0.124, 0.043), (-0.124, 0.043)], 0.006, 3)
    cor(bm_gb, X_gauge, outer_g, lubang=[inner_g], t0=-0.014, t1=0.010, r0=0.0015, r1=0.0025, n=3)
    _finalize_bm("Meter_Bezel", bm_gb, "Krom_Gelap", box_uv_scale=5.0)

    # Dark backing plate right behind gauge display
    bm_gback = bmesh.new()
    cor(bm_gback, X_gauge, outer_g, t0=-0.018, t1=-0.002, r0=0.0, r1=0.001, n=2)
    _finalize_bm("Meter_Backing", bm_gback, "Gelap", box_uv_scale=4.0)

    # Glowing Digital Track Tachometer Screen (Layar_Meter: 768x256 -> 3:1 exact UV quad facing driver!)
    X_gscreen = _frame_facing_driver((dx, 0.863, 0.816), tilt_deg=10.0)
    papan("Layar_Meter_Tachometer", X_gscreen, 0.252, 0.084, "Layar_Meter")

    # 2C. Center 8-inch Infotainment Touchscreen (x = -0.10..+0.10, s = 0.87, z = 0.69..0.80) + gloss-black bezel
    X_info = _frame_facing_driver((0.0, 0.872, 0.746), tilt_deg=8.0)
    bm_ib = bmesh.new()
    ib_out = bulat([(-0.114, -0.062), (0.114, -0.062), (0.114, 0.062), (-0.114, 0.062)], 0.010, 4)
    ib_in = bulat([(-0.099, -0.051), (0.099, -0.051), (0.099, 0.051), (-0.099, 0.051)], 0.004, 3)
    cor(bm_ib, X_info, ib_out, lubang=[ib_in], t0=-0.018, t1=0.008, r0=0.002, r1=0.0025, n=3)
    cor(bm_ib, X_info, ib_out, t0=-0.024, t1=-0.001, r0=0.001, r1=0.001, n=2)
    _finalize_bm("Infotainment_Bezel", bm_ib, "Cat_Hitam", box_uv_scale=4.0)

    # Twin tactile volume / tune knobs at lower bezel flanks
    bm_ik = bmesh.new()
    for kx in (-0.102, 0.102):
        putar(
            bm_ik,
            X_info(kx, -0.044, 0.006),
            Vector((0.0, -math.cos(math.radians(8.0)), math.sin(math.radians(8.0)))),
            [(0.0, 0.0085), (0.009, 0.0085), (0.011, 0.0072)],
            seg=18,
            tutup=True,
        )
    _finalize_bm("Infotainment_Knobs", bm_ik, "Krom_Gelap", box_uv_scale=4.0)

    # Active glowing 8-inch touchscreen quad (Layar_Tengah: 512x256 -> 2:1 exact (0..1, 0..1) UVs!)
    X_iscreen = _frame_facing_driver((0.0, 0.875, 0.746), tilt_deg=8.0)
    papan("Layar_Tengah_Infotainment", X_iscreen, 0.198, 0.101, "Layar_Tengah")

    # Twin center horizontal AC vents below infotainment screen (z = 0.668)
    bm_cv_bg = bmesh.new()
    bm_cv_sl = bmesh.new()
    for vx in (-0.056, 0.056):
        add_box(bm_cv_bg, B(vx, 0.858, 0.668), (0.094, 0.018, 0.032), rot_deg=(10.0, 0.0, 0.0), bev=0.002)
        for dz in (-0.008, 0.0, 0.008):
            add_box(bm_cv_sl, B(vx, 0.865, 0.668 + dz), (0.088, 0.012, 0.0026), rot_deg=(10.0, 0.0, 0.0))
    _finalize_bm("Vent_Tengah_Housing", bm_cv_bg, "Gelap", box_uv_scale=4.0)
    _finalize_bm("Vent_Tengah_Slats", bm_cv_sl, "Plastik_Halus", box_uv_scale=4.0)

    # 2D. Glossy fine 2x2 twill Carbon Fiber dash trim strips (box_uv_scale=18.0 for crisp real-scale weave!)
    bm_carb = bmesh.new()
    X_cp = _frame_facing_driver((-0.340, 0.858, 0.745), tilt_deg=6.0)
    cor(bm_carb, X_cp, bulat([(-0.198, -0.025), (0.198, -0.025), (0.194, 0.025), (-0.194, 0.025)], 0.008, 4),
        t0=-0.006, t1=0.006, r0=0.001, r1=0.0022, n=3)
    X_cd = _frame_facing_driver((0.575, 0.872, 0.745), tilt_deg=6.0)
    cor(bm_carb, X_cd, bulat([(-0.044, -0.022), (0.044, -0.022), (0.042, 0.022), (-0.042, 0.022)], 0.006, 4),
        t0=-0.005, t1=0.005, r0=0.001, r1=0.002, n=3)
    _finalize_bm("Dasbor_Trim_Carbon", bm_carb, "Carbon", box_uv_scale=18.0)

    # 2E. Triple Rotary Climate Control Dials (Krom_Gelap knurled rings + Plastik_Halus centers) + GR86 piano switches
    X_hvac = _frame_facing_driver((0.0, 0.868, 0.614), tilt_deg=22.0)
    n_hvac = Vector((0.0, -math.cos(math.radians(22.0)), math.sin(math.radians(22.0))))
    bm_hring = bmesh.new()
    bm_hcap = bmesh.new()
    bm_hled = bmesh.new()
    # Subtle dark panel surround behind dials
    cor(bm_hcap, X_hvac, bulat([(-0.118, -0.044), (0.118, -0.044), (0.118, 0.030), (-0.118, 0.030)], 0.008, 4),
        t0=-0.012, t1=0.002, r0=0.001, r1=0.002, n=2)
    for dx_d in (-0.072, 0.0, 0.072):
        # Metallic knurled outer bezel ring
        putar(
            bm_hring,
            X_hvac(dx_d, 0.004, 0.002),
            n_hvac,
            [(0.0, 0.0225), (0.014, 0.0225), (0.017, 0.0205), (0.017, 0.0168), (0.012, 0.0168)],
            seg=28,
            tutup=False,
        )
        # Satin black center button face
        add_cyl(bm_hcap, X_hvac(dx_d, 0.004, 0.002), X_hvac(dx_d, 0.004, 0.0165), 0.0168, seg=24)
        # Crisp glowing red temperature/status indicator dot
        add_cyl(bm_hled, X_hvac(dx_d, 0.011, 0.0165), X_hvac(dx_d, 0.011, 0.0180), 0.0026, seg=12)
    # 5 signature GR86 metallic piano-key climate toggle switches below dials
    for sx_t in (-0.076, -0.038, 0.0, 0.038, 0.076):
        add_box(bm_hring, X_hvac(sx_t, -0.030, 0.010), (0.022, 0.016, 0.010), rot_deg=(22.0, 0.0, 0.0), bev=0.0015)
    _finalize_bm("AC_Dial_Ring", bm_hring, "Krom_Gelap", box_uv_scale=4.0)
    _finalize_bm("AC_Dial_Center", bm_hcap, "Plastik_Halus", box_uv_scale=4.0)
    _finalize_bm("AC_Dial_LED", bm_hled, "LED_Merah", box_uv_scale=4.0)

    # 2F. Circular Turbine Outer AC Vents (x = ±0.598, s = 0.868, z = 0.742, mirrored)
    bm_vr = bmesh.new()
    bm_vb = bmesh.new()
    bm_vf = bmesh.new()
    vent_pos = B(0.602, 0.872, 0.742)
    vent_dir = Vector((-0.26, -0.96, 0.10)).normalized()  # aimed gently inward toward cabin
    # Outer metallic turbine bezel ring
    putar(
        bm_vr,
        vent_pos,
        vent_dir,
        [(-0.012, 0.041), (0.008, 0.042), (0.014, 0.039), (0.014, 0.033), (0.004, 0.032), (-0.012, 0.032)],
        seg=28,
        tutup=False,
    )
    # Deep dark inner barrel backing
    add_cyl(bm_vb, vent_pos - vent_dir * 0.016, vent_pos + vent_dir * 0.002, 0.033, seg=24)
    # 8 angled radial turbine blades + center anodized hub
    u_v, v_v, n_v = common.Vector((1, 0, 0)), common.Vector((0, 0, 1)), vent_dir
    u_v = n_v.cross(Vector((0, 0, 1))).normalized()
    v_v = n_v.cross(u_v).normalized()
    for k in range(8):
        ang = k * math.tau / 8.0
        d_rad = u_v * math.cos(ang) + v_v * math.sin(ang)
        d_tan = -u_v * math.sin(ang) + v_v * math.cos(ang)
        c_blade = vent_pos + d_rad * 0.020 + n_v * 0.005
        # Small angled fin quad extruded
        p0 = c_blade - d_rad * 0.012 - d_tan * 0.0025 - n_v * 0.004
        p1 = c_blade + d_rad * 0.012 - d_tan * 0.0025 - n_v * 0.004
        p2 = c_blade + d_rad * 0.012 + d_tan * 0.0035 + n_v * 0.005
        p3 = c_blade - d_rad * 0.012 + d_tan * 0.0035 + n_v * 0.005
        vs_b = [bm_vf.verts.new(p) for p in (p0, p1, p2, p3)]
        bm_vf.faces.new(vs_b)
    add_cyl(bm_vr, vent_pos - n_v * 0.004, vent_pos + n_v * 0.012, 0.010, seg=18)
    _finalize_bm("Vent_Turbin_Ring", bm_vr, "Krom_Gelap", mirror=True, box_uv_scale=4.0)
    _finalize_bm("Vent_Turbin_Back", bm_vb, "Gelap", mirror=True, box_uv_scale=4.0)
    _finalize_bm("Vent_Turbin_Fins", bm_vf, "Plastik_Halus", mirror=True, solidify=0.0022, box_uv_scale=4.0)

    # 2G. Passenger lower-dash knee bolster pad (under glovebox, x = -0.56 .. -0.17, no overlap with console bolster!)
    bm_kp = bmesh.new()
    X_kp = _frame_facing_driver((-0.365, 0.842, 0.642), tilt_deg=18.0)
    cor(bm_kp, X_kp, bulat([(-0.185, -0.036), (0.185, -0.036), (0.178, 0.036), (-0.178, 0.036)], 0.014, 4),
        t0=-0.006, t1=0.018, r0=0.002, r1=0.008, n=4)
    _finalize_bm("Knee_Pad_Penumpang", bm_kp, "Alcantara", box_uv_scale=18.0)


# ================================================================ 3. DEEP-DISH FLAT-BOTTOM TRACK STEERING WHEEL
def _build_steering_wheel():
    # Centered at driver (x=+0.355, s=1.030, z=0.725), tilted 22 deg toward driver
    cx, cs, cz = CABIN_SPEC["driver_x"], 1.030, 0.725
    tilt = math.radians(22.0)
    origin = B(cx, cs, cz)
    u = Vector((1.0, 0.0, 0.0))                                       # right (3 o'clock)
    v = Vector((0.0, math.sin(tilt), math.cos(tilt))).normalized()    # up (12 o'clock)
    n = Vector((0.0, -math.cos(tilt), math.sin(tilt))).normalized()   # face toward driver (+s, +z)

    def W(lu, lv, ln=0.0):
        return origin + u * lu + v * lv + n * ln

    R_rim = 0.168
    dish = 0.036  # deep-dish offset of rim toward driver

    def rim_xy(theta):
        rx = math.cos(theta) * R_rim
        ry = math.sin(theta) * R_rim
        # Smooth sport flat-bottom cutoff at bottom of wheel (ry < -0.136)
        flat_y = -0.146
        if ry < -0.125:
            t = clamp((-0.125 - ry) / (R_rim - 0.125), 0.0, 1.0)
            # Soft blend into flat bottom
            ry = ry * (1.0 - t * 0.62) + flat_y * (t * 0.62)
            rx *= (1.0 + 0.035 * t * (1.0 - t))
        return rx, ry

    # 3A. Thick contoured Alcantara rim with 10-and-2 ergonomic thumb bolsters
    n_seg = 64
    thetas = [i * math.tau / n_seg for i in range(n_seg)]
    rim_pts = []
    rim_scales = []
    for th in thetas:
        rx, ry = rim_xy(th)
        rim_pts.append(W(rx, ry, dish))
        # Subtle thumb grip swelling at 2-o'clock (~35 deg) and 10-o'clock (~145 deg)
        deg = math.degrees(th) % 360.0
        g1 = math.exp(-((deg - 34.0) / 14.0) ** 2)
        g2 = math.exp(-((deg - 146.0) / 14.0) ** 2)
        bolster = 1.0 + 0.17 * (g1 + g2)
        rim_scales.append((0.0172 * bolster, 0.0192 * bolster))

    bm_rim = bmesh.new()
    add_tube(bm_rim, rim_pts, ellipse_2d(1.0, 1.0, 16), closed=True, cap=False, up_hint=n, scale_list=rim_scales)
    _finalize_bm("Setir_Rim_Alcantara", bm_rim, "Alcantara", box_uv_scale=18.0)

    # 3B. Vivid Red 12-o'clock centering stripe wrapping proud around top of rim
    bm_top = bmesh.new()
    top_pts = []
    for deg in np.linspace(83.5, 96.5, 11):
        rx, ry = rim_xy(math.radians(deg))
        top_pts.append(W(rx, ry, dish))
    add_tube(bm_top, top_pts, ellipse_2d(0.0182, 0.0202, 16), closed=False, cap=True, up_hint=n)
    _finalize_bm("Setir_Strip_Merah_12H", bm_top, "Jahitan_Merah", box_uv_scale=4.0)

    # 3C. 3 Sculpted Anodized Aluminum Spokes (9-o'clock, 3-o'clock, split-V 6-o'clock)
    bm_sp = bmesh.new()
    # Left & Right main spokes sweeping smoothly from hub (ln=0.0) out to rim (ln=dish)
    for sx in (-1.0, 1.0):
        sp_pts = [
            W(sx * 0.048, -0.008, 0.002),
            W(sx * 0.095, -0.010, dish * 0.45),
            W(sx * 0.135, -0.008, dish * 0.85),
            W(sx * 0.160, -0.004, dish),
        ]
        sp_scales = [(0.019, 0.007), (0.017, 0.0065), (0.014, 0.006), (0.012, 0.006)]
        add_tube(bm_sp, sp_pts, rounded_rect_2d(2.0, 2.0, 0.45, 3), closed=False, cap=True, up_hint=n, scale_list=sp_scales)
    # Split V bottom sport spoke (twin legs framing center cutout at 6 o'clock)
    for sx in (-1.0, 1.0):
        sp_b = [
            W(sx * 0.022, -0.048, 0.002),
            W(sx * 0.026, -0.092, dish * 0.48),
            W(sx * 0.024, -0.132, dish * 0.90),
            W(sx * 0.020, -0.146, dish),
        ]
        add_tube(bm_sp, sp_b, rounded_rect_2d(0.014, 0.010, 0.003, 2), closed=False, cap=True, up_hint=n)
    # Bottom cross-bridge accent bar on 6-o'clock spoke
    add_cyl(bm_sp, W(-0.026, -0.126, dish * 0.85), W(0.026, -0.126, dish * 0.85), 0.0055, seg=10)
    _finalize_bm("Setir_Spokes", bm_sp, "Alumunium_Anodized", box_uv_scale=4.0)

    # Compact steering-wheel thumb control pods on 9- and 3-o'clock spokes
    bm_sw = bmesh.new()
    for sx in (-1.0, 1.0):
        X_pod = rangka3(W(sx * 0.104, 0.008, dish * 0.56), u, v, n)
        cor(bm_sw, X_pod, bulat([(-0.020, -0.014), (0.020, -0.014), (0.018, 0.014), (-0.018, 0.014)], 0.005, 3),
            t0=-0.004, t1=0.008, r0=0.001, r1=0.002, n=2)
    _finalize_bm("Setir_Tombol", bm_sw, "Plastik_Halus", box_uv_scale=4.0)

    # 3D. Central Leather Horn Pad + Machined Bolt Ring + 6 Titanium Bolts + GR_Merah Accent Badge
    bm_pad = bmesh.new()
    X_hub = rangka3(W(0.0, 0.0, 0.004), u, v, n)
    hub_hex = bulat([
        (-0.052, -0.044), (0.052, -0.044), (0.062, 0.008),
        (0.044, 0.054), (-0.044, 0.054), (-0.062, 0.008),
    ], 0.018, 4)
    cor(bm_pad, X_hub, hub_hex, t0=-0.018, t1=0.020, r0=0.003, r1=0.008, n=4)
    _finalize_bm("Setir_Horn_Pad", bm_pad, "Kulit_Jok", box_uv_scale=16.0)

    bm_hr = bmesh.new()
    putar(
        bm_hr,
        W(0.0, 0.0, 0.018),
        n,
        [(0.0, 0.036), (0.007, 0.036), (0.008, 0.031), (0.002, 0.030)],
        seg=32,
        tutup=False,
    )
    _finalize_bm("Setir_Hub_Ring", bm_hr, "Alumunium_Anodized", box_uv_scale=4.0)

    # 6 Titanium socket bolts around horn ring
    bm_sb = bmesh.new()
    for k in range(6):
        ang = math.radians(30.0 + k * 60.0)
        baut(bm_sb, W(math.cos(ang) * 0.033, math.sin(ang) * 0.033, 0.025), n, r=0.0026, h=0.0022, jenis="L", ring=False)
    _finalize_bm("Setir_Baut", bm_sb, "Baut_Titanium", box_uv_scale=4.0)

    # Vivid GR_Merah sport horn badge + white accent frame
    bm_gr = bmesh.new()
    X_gr = rangka3(W(0.0, 0.0, 0.024), u, v, n)
    cor(bm_gr, X_gr, bulat([(-0.018, -0.009), (0.018, -0.009), (0.018, 0.009), (-0.018, 0.009)], 0.003, 3),
        t0=0.0, t1=0.004, r0=0.0, r1=0.001, n=2)
    _finalize_bm("Setir_Badge_GR", bm_gr, "GR_Merah", box_uv_scale=4.0)

    # 3E. Twin Brushed Aluminum Shift Paddles behind 9- & 3-o'clock spokes
    bm_padl = bmesh.new()
    for sx in (-1.0, 1.0):
        X_pl = rangka3(W(sx * 0.112, 0.032, -0.022), u * sx, v, n)
        p_shape = bulat([
            (-0.018, -0.044), (0.016, -0.036), (0.026, 0.056),
            (0.004, 0.068), (-0.016, 0.042),
        ], 0.007, 4)
        cor(bm_padl, X_pl, p_shape, t0=-0.0025, t1=0.0025, r0=0.0008, r1=0.0008, n=2)
        # Mounting bridge back to column
        add_cyl(bm_padl, W(sx * 0.050, 0.008, -0.028), W(sx * 0.105, 0.012, -0.022), 0.0055, seg=10)
    _finalize_bm("Setir_Shift_Paddles", bm_padl, "Alumunium", box_uv_scale=4.0)

    # 3F. Steering Column Boss, Shroud & Twin Turn-Signal / Wiper Stalks reaching cleanly into dashboard
    bm_col = bmesh.new()
    # Boss adapter + steering column housing extending forward into dashboard (-n direction)
    putar(
        bm_col,
        W(0.0, 0.0, -0.015),
        -n,
        [(0.0, 0.050), (0.038, 0.052), (0.052, 0.062), (0.140, 0.064), (0.205, 0.058)],
        seg=24,
        tutup=True,
    )
    # Turn-signal & wiper stalks
    for sx in (-1.0, 1.0):
        st_pts = [
            W(sx * 0.048, 0.010, -0.064),
            W(sx * 0.105, 0.022, -0.058),
            W(sx * 0.155, 0.034, -0.048),
        ]
        add_tube(bm_col, st_pts, ellipse_2d(0.0065, 0.0065, 10), closed=False, cap=True,
                 up_hint=v, scale_list=[0.95, 1.05, 1.25])
    _finalize_bm("Setir_Kolom_Stalks", bm_col, "Plastik", box_uv_scale=4.0)


# ================================================================ 4. CENTER CONSOLE, SHIFTER, HANDBRAKE & PEDALS
def _build_console_shifter_pedals():
    # 4A. Sculpted Center Console body (x = -0.12..+0.12, s = 0.86..1.72, z = 0.355..0.515)
    c_stations = [
        (0.855, 0.122, 0.355, 0.512),
        (0.960, 0.120, 0.355, 0.498),
        (1.120, 0.118, 0.355, 0.495),
        (1.280, 0.115, 0.355, 0.498),
        (1.460, 0.114, 0.355, 0.512),
        (1.640, 0.112, 0.355, 0.516),
        (1.725, 0.106, 0.355, 0.495),
    ]
    c_rows = []
    for s, hw, zlo, zhi in c_stations:
        ring = [
            (-hw - 0.008, s, zlo),
            (-hw, s, zhi - 0.022),
            (-hw + 0.018, s, zhi),
            (hw - 0.018, s, zhi),
            (hw, s, zhi - 0.022),
            (hw + 0.008, s, zlo),
        ]
        c_rows.append(ring)
    loft("Konsol_Tengah_Body", c_rows, "Dasbor", tutup=True, ujung=(True, True), uv=16.0, sudut=38.0)

    # Top gloss-black shift surround trim plate (s = 0.88 .. 1.30)
    bm_top = bmesh.new()
    X_ct = rangka3(B(0.0, 1.090, 0.497), Vector((1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)))
    cor(bm_top, X_ct, bulat([(-0.096, -0.205), (0.096, -0.205), (0.092, 0.205), (-0.092, 0.205)], 0.016, 4),
        t0=0.0, t1=0.007, r0=0.0, r1=0.0025, n=3)
    _finalize_bm("Konsol_Top_Trim", bm_top, "Cat_Hitam", box_uv_scale=4.0)

    # Red-stitched Alcantara side knee bolsters along center console (x = ±0.118, s = 0.86..1.20)
    bm_kb = bmesh.new()
    bm_kst = bmesh.new()
    X_kb = rangka3(B(0.116, 1.025, 0.470), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)))
    kb_poly = bulat([(-0.165, -0.044), (0.165, -0.036), (0.148, 0.034), (-0.158, 0.044)], 0.018, 4)
    cor(bm_kb, X_kb, kb_poly, t0=-0.006, t1=0.018, r0=0.002, r1=0.008, n=4)
    # Red stitch rail along upper edge of knee bolster
    kst_pts = [(0.130, 0.875 + 0.05 * i, 0.506 - 0.002 * i) for i in range(7)]
    _add_tube_work(bm_kst, kst_pts, ellipse_2d(0.0025, 0.0025, 8), closed=False, cap=True)
    _finalize_bm("Konsol_Knee_Bolster", bm_kb, "Alcantara", mirror=True, box_uv_scale=18.0)
    _finalize_bm("Konsol_Knee_Jahitan", bm_kst, "Jahitan_Merah", mirror=True, box_uv_scale=4.0)

    # Padded Alcantara center armrest lid (s = 1.42..1.72, z = 0.514..0.556) with twin red stitches
    bm_arm = bmesh.new()
    X_arm = rangka3(B(0.0, 1.568, 0.514), Vector((1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)))
    cor(bm_arm, X_arm, bulat([(-0.104, -0.148), (0.104, -0.148), (0.098, 0.148), (-0.098, 0.148)], 0.022, 4),
        t0=0.0, t1=0.040, r0=0.003, r1=0.016, n=4)
    _finalize_bm("Konsol_Armrest", bm_arm, "Alcantara", box_uv_scale=18.0)

    bm_ast = bmesh.new()
    for sx in (-0.072, 0.072):
        _add_tube_work(bm_ast, [(sx, 1.438, 0.553), (sx, 1.568, 0.555), (sx, 1.695, 0.552)],
                       ellipse_2d(0.0024, 0.0024, 8), closed=False, cap=True)
    _finalize_bm("Konsol_Armrest_Jahitan", bm_ast, "Jahitan_Merah", box_uv_scale=4.0)

    # Twin recessed cupholder rings (s = 1.35) + TRACK / VSC toggle buttons (s = 1.19)
    bm_cup = bmesh.new()
    bm_btn = bmesh.new()
    bm_bled = bmesh.new()
    for cy_s in (1.335, 1.410):
        putar(bm_cup, B(-0.028, cy_s, 0.498), Vector((0, 0, 1)),
              [(0.0, 0.036), (0.006, 0.036), (0.006, 0.031), (-0.022, 0.030)], seg=24, tutup=False)
    for bx in (-0.056, -0.024, 0.008):
        add_box(bm_btn, B(bx, 1.195, 0.506), (0.022, 0.032, 0.009), bev=0.0018)
        add_box(bm_bled, B(bx, 1.186, 0.511), (0.012, 0.003, 0.002))
    _finalize_bm("Konsol_Cupholder_Ring", bm_cup, "Krom_Gelap", box_uv_scale=4.0)
    _finalize_bm("Konsol_Track_Buttons", bm_btn, "Plastik_Halus", box_uv_scale=4.0)
    _finalize_bm("Konsol_Track_LED", bm_bled, "LED_Merah", box_uv_scale=4.0)

    # 4B. 6-Speed Short-Throw Manual Shifter (s = 1.040, slight RHD bias x = +0.012)
    sh_x, sh_s = 0.012, 1.040
    # Dark chrome octagonal/rounded shifter boot bezel ring
    bm_sbz = bmesh.new()
    X_sbz = rangka3(B(sh_x, sh_s, 0.503), Vector((1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)))
    cor(bm_sbz, X_sbz, bulat([(-0.062, -0.072), (0.062, -0.072), (0.062, 0.072), (-0.062, 0.072)], 0.024, 4),
        lubang=[bulat([(-0.050, -0.058), (0.050, -0.058), (0.050, 0.058), (-0.050, 0.058)], 0.018, 4)],
        t0=0.0, t1=0.009, r0=0.0, r1=0.0025, n=3)
    _finalize_bm("Shifter_Bezel", bm_sbz, "Krom_Gelap", box_uv_scale=4.0)

    # Sculpted pleated leather shift boot lofted from bezel (z=0.506) up to collar (z=0.585)
    boot_rows = []
    for k, (zb, rx, ry, wave) in enumerate((
        (0.506, 0.052, 0.060, 0.000),
        (0.525, 0.046, 0.051, 0.0045),
        (0.545, 0.035, 0.038, -0.0035),
        (0.564, 0.027, 0.029, 0.0030),
        (0.584, 0.014, 0.014, 0.000),
    )):
        ring = []
        for j in range(24):
            a = j * math.tau / 24.0
            ripple = 1.0 + wave * 12.0 * math.cos(4.0 * a)
            ring.append((sh_x + math.cos(a) * rx * ripple, sh_s + math.sin(a) * ry * ripple, zb))
        boot_rows.append(ring)
    loft("Shifter_Boot_Kulit", boot_rows, "Kulit_Jok", tutup=True, uv=18.0, sudut=42.0)

    # 4 red stitch seams running up the shift boot
    bm_bs = bmesh.new()
    for ang_d in (45.0, 135.0, 225.0, 315.0):
        a = math.radians(ang_d)
        pts = [
            (sh_x + math.cos(a) * 0.051, sh_s + math.sin(a) * 0.059, 0.508),
            (sh_x + math.cos(a) * 0.036, sh_s + math.sin(a) * 0.039, 0.545),
            (sh_x + math.cos(a) * 0.015, sh_s + math.sin(a) * 0.015, 0.584),
        ]
        _add_tube_work(bm_bs, pts, ellipse_2d(0.0018, 0.0018, 6), closed=False, cap=True)
    _finalize_bm("Shifter_Boot_Jahitan", bm_bs, "Jahitan_Merah", box_uv_scale=4.0)

    # Anodized Red Reverse-Lockout Collar + Weighted Metallic Round Track Shift Knob
    bm_scol = bmesh.new()
    putar(bm_scol, B(sh_x, sh_s, 0.583), Vector((0, 0, 1)),
          [(0.0, 0.012), (0.004, 0.0165), (0.018, 0.0165), (0.022, 0.013)], seg=24, tutup=True)
    _finalize_bm("Shifter_Collar_Merah", bm_scol, "GR_Merah", box_uv_scale=4.0)

    bm_knob = bmesh.new()
    # Short steel shaft + heavy sculpted teardrop/round metallic shift knob (z = 0.605..0.660)
    knob_prof = [
        (0.000, 0.0075),
        (0.012, 0.0085),
        (0.018, 0.0160),
        (0.026, 0.0228),
        (0.036, 0.0252),
        (0.046, 0.0235),
        (0.053, 0.0180),
        (0.056, 0.0110),
    ]
    putar(bm_knob, B(sh_x, sh_s, 0.602), Vector((0, 0, 1)), knob_prof, seg=32, tutup=True)
    _finalize_bm("Shifter_Knob_Metal", bm_knob, "Krom_Gelap", box_uv_scale=4.0)

    # Gloss black shift-pattern cap inlaid on top of knob
    bm_kcap = bmesh.new()
    add_cyl(bm_kcap, B(sh_x, sh_s, 0.656), B(sh_x, sh_s, 0.6595), 0.0125, seg=24)
    _finalize_bm("Shifter_Knob_Cap", bm_kcap, "Cat_Hitam", box_uv_scale=4.0)

    # 4C. Mechanical Sport Handbrake Lever (driver side of console: x = +0.072, s = 1.15..1.38)
    hb_base = B(0.070, 1.365, 0.506)
    hb_tip = B(0.070, 1.148, 0.578)
    hb_dir = (hb_tip - hb_base).normalized()
    bm_hb = bmesh.new()
    putar(bm_hb, hb_base, hb_dir,
          [(0.0, 0.015), (0.045, 0.016), (0.055, 0.0185), (0.195, 0.0175), (0.215, 0.0145)], seg=20, tutup=True)
    _finalize_bm("Rem_Tangan_Grip", bm_hb, "Alcantara", box_uv_scale=18.0)

    # Red stitch seam along top of handbrake + aluminum drift release button
    bm_hbs = bmesh.new()
    add_tube(bm_hbs, [hb_base + hb_dir * 0.055 + Vector((0, 0, 0.018)), hb_base + hb_dir * 0.205 + Vector((0, 0, 0.016))],
             ellipse_2d(0.0022, 0.0022, 8), closed=False, cap=True)
    _finalize_bm("Rem_Tangan_Jahitan", bm_hbs, "Jahitan_Merah", box_uv_scale=4.0)

    bm_hbb = bmesh.new()
    add_cyl(bm_hbb, hb_base + hb_dir * 0.212, hb_base + hb_dir * 0.232, 0.0095, seg=18)
    _finalize_bm("Rem_Tangan_Button", bm_hbb, "Alumunium", box_uv_scale=4.0)

    # 4D. 3 Drilled Aluminum Racing Pedals (Clutch, Brake, Accelerator) + Dead Pedal (x = 0.20..0.50, s = 0.66, z = 0.27..0.41)
    bm_ped = bmesh.new()
    bm_arm_p = bmesh.new()

    def _add_drilled_pedal(cx_p, cs_p, cz_p, pw, ph, tilt_d, holes_rc):
        Xp = _frame_facing_driver((cx_p, cs_p, cz_p), tilt_deg=tilt_d)
        plate = bulat([(-pw * 0.5, -ph * 0.5), (pw * 0.5, -ph * 0.5), (pw * 0.46, ph * 0.5), (-pw * 0.46, ph * 0.5)],
                      0.008, 3)
        lubang = []
        rows_h, cols_h = holes_rc
        for r_i in range(rows_h):
            vy = -ph * 0.32 + (ph * 0.64) * (r_i / max(1, rows_h - 1))
            for c_i in range(cols_h):
                vx = 0.0 if cols_h == 1 else (-pw * 0.24 + (pw * 0.48) * (c_i / (cols_h - 1)))
                lubang.append(lingkar(vx, vy, 0.0052, 12))
        cor(bm_ped, Xp, plate, lubang=lubang, t0=-0.003, t1=0.004, r0=0.0008, r1=0.0012, n=2)
        return Xp

    # Dead pedal / footrest (left of clutch, against tunnel wall at x = 0.212)
    _add_drilled_pedal(0.212, 0.648, 0.335, 0.048, 0.118, 34.0, (4, 2))
    # Clutch pedal (x = 0.292)
    _add_drilled_pedal(0.292, 0.672, 0.342, 0.056, 0.078, 22.0, (3, 2))
    # Brake pedal (x = 0.374)
    _add_drilled_pedal(0.374, 0.674, 0.344, 0.064, 0.078, 22.0, (3, 2))
    # Accelerator tall sport pedal (x = 0.456)
    _add_drilled_pedal(0.456, 0.654, 0.338, 0.046, 0.122, 26.0, (4, 2))

    # Pedal support arms reaching up behind lower dash
    for ax_p, as_p, az_p in ((0.292, 0.665, 0.355), (0.374, 0.667, 0.357), (0.456, 0.648, 0.365)):
        _add_tube_work(
            bm_arm_p,
            [(ax_p, as_p, az_p), (ax_p, as_p - 0.032, az_p + 0.095), (ax_p, as_p - 0.048, 0.565)],
            rounded_rect_2d(0.012, 0.016, 0.003, 2),
            closed=False,
            cap=True,
        )
    _finalize_bm("Pedal_Racing_Alu", bm_ped, "Pedal_Alu", box_uv_scale=5.0)
    _finalize_bm("Pedal_Arms", bm_arm_p, "Alumunium_Anodized", box_uv_scale=4.0)


# ================================================================ 5. BOLSTERED CARBON RACING BUCKET SEATS
def _build_single_seat(side_name, cx):
    """Build one complete track bucket seat at x = cx (hip point s=1.480, z=0.320, 18 deg recline)."""
    hip_s = CABIN_SPEC["seat_hip_s"]  # 1.480
    hip_z = CABIN_SPEC["seat_hip_z"]  # 0.320
    rec = math.radians(18.0)          # reclined sport posture

    # Backrest parametric helper: h in [0..0.72] along reclined spine
    def back_pt(lx, h, dn=0.0):
        """Convert backrest local (lx lateral, h height along spine, dn forward normal) -> working (x, s, z)."""
        # Spine origin slightly behind hip point for pelvic pocket
        s0 = hip_s + 0.045 + h * math.sin(rec) - dn * math.cos(rec)
        z0 = hip_z + 0.010 + h * math.cos(rec) + dn * math.sin(rec)
        return (cx + lx, s0, z0)

    # 5A. Curved Monocoque Carbon Fiber Hard-Shell Seatback & Lower Tub (visible through rear fastback glass!)
    # Sweep stations from front of thigh pan -> under hip -> up lumbar -> wide shoulder wings -> tapered headrest
    shell_stations = [
        # (mode, param, half_width, wing_depth, center_bulge_back)
        ("pan", -0.34, 0.228, 0.072, -0.025),
        ("pan", -0.22, 0.236, 0.095, -0.042),
        ("pan", -0.08, 0.242, 0.112, -0.056),
        ("pan",  0.04, 0.238, 0.115, -0.058),
        ("back", 0.08, 0.232, 0.112, -0.048),
        ("back", 0.20, 0.226, 0.108, -0.054),
        ("back", 0.34, 0.236, 0.102, -0.056),
        ("back", 0.47, 0.248, 0.092, -0.052),  # muscular shoulder wings!
        ("back", 0.56, 0.195, 0.068, -0.044),  # neck taper
        ("back", 0.64, 0.132, 0.045, -0.036),  # integrated high-back headrest
        ("back", 0.70, 0.104, 0.028, -0.026),
        ("back", 0.73, 0.062, 0.012, -0.012),  # smooth headrest crown
    ]
    u_sh = np.linspace(-1.0, 1.0, 19)
    shell_rows = []
    for mode, p, hw, wd, cb in shell_stations:
        row = []
        for u in u_sh:
            lx = float(u * hw)
            # U-shaped racing bucket shell cup: deep convex rear dome + forward-curling side wings
            wing = wd * (abs(u) ** 2.15)
            dome = cb * math.cos(u * math.pi * 0.5)
            if mode == "pan":
                # p is ls forward of hip; wings curl upward (+z), pan drops slightly beneath hip
                s = hip_s + p
                z = hip_z - 0.015 + dome + wing + 0.035 * clamp((-0.05 - p) / 0.30, 0.0, 1.0)
                row.append((cx + lx, s, z))
            else:
                # p is height h along reclined backrest; wings curl forward (+dn), dome bulges aft (-dn)
                row.append(back_pt(lx, p, dn=dome + wing))
        shell_rows.append(row)
    loft(f"{side_name}_Shell_Carbon", shell_rows, "Carbon", uv=14.0, sudut=42.0, tebal=0.014)

    # 5B. Sculpted Leather Outer Side Bolsters (Thigh + Torso + Shoulder Wings)
    bm_bol = bmesh.new()
    bm_pip = bmesh.new()
    for sx in (-1.0, 1.0):
        # Continuous racing side bolster running from thigh front -> hip -> ribs -> shoulder wing -> headrest side
        bol_path = [
            (cx + sx * 0.192, hip_s - 0.345, hip_z + 0.056),
            (cx + sx * 0.204, hip_s - 0.200, hip_z + 0.066),
            (cx + sx * 0.208, hip_s - 0.040, hip_z + 0.056),
            back_pt(sx * 0.198, 0.12, dn=0.058),
            back_pt(sx * 0.192, 0.28, dn=0.060),
            back_pt(sx * 0.206, 0.44, dn=0.056),  # shoulder bolster flare
            back_pt(sx * 0.155, 0.56, dn=0.036),
            back_pt(sx * 0.102, 0.66, dn=0.022),
            back_pt(sx * 0.045, 0.718, dn=0.014),
        ]
        bol_smooth = catmull(bol_path, 5)
        n_bp = len(bol_smooth)
        bol_scales = []
        for idx in range(n_bp):
            t = idx / max(1, n_bp - 1)
            rad_s = 0.046 * (1.0 - 0.52 * (t ** 2.2)) * (1.0 + 0.14 * math.sin(t * math.pi))
            bol_scales.append((rad_s * 0.92, rad_s * 1.18))
        _add_tube_work(bm_bol, [tuple(p) for p in bol_smooth], ellipse_2d(1.0, 1.0, 14),
                       closed=False, cap=True, scale_list=bol_scales)

        # Crisp Red Contrast Piping nestled cleanly along the inner crest of each leather bolster!
        pip_path = [
            (cx + sx * 0.172, hip_s - 0.332, hip_z + 0.088),
            (cx + sx * 0.180, hip_s - 0.195, hip_z + 0.098),
            (cx + sx * 0.182, hip_s - 0.032, hip_z + 0.086),
            back_pt(sx * 0.174, 0.13, dn=0.088),
            back_pt(sx * 0.170, 0.29, dn=0.090),
            back_pt(sx * 0.182, 0.45, dn=0.084),
            back_pt(sx * 0.136, 0.57, dn=0.058),
            back_pt(sx * 0.090, 0.67, dn=0.039),
            back_pt(sx * 0.042, 0.718, dn=0.028),
        ]
        pip_smooth = catmull(pip_path, 5)
        _add_tube_work(bm_pip, [tuple(p) for p in pip_smooth], ellipse_2d(0.0034, 0.0034, 8), closed=False, cap=True)

    # Top headrest leather crown bridge connecting left & right bolsters smoothly
    crown_pts = [
        back_pt(-0.088, 0.680, dn=0.024),
        back_pt(-0.045, 0.718, dn=0.018),
        back_pt( 0.000, 0.726, dn=0.016),
        back_pt( 0.045, 0.718, dn=0.018),
        back_pt( 0.088, 0.680, dn=0.024),
    ]
    _add_tube_work(bm_bol, crown_pts, ellipse_2d(0.024, 0.032, 12), closed=False, cap=True)
    _add_tube_work(bm_pip, [back_pt(-0.155, 0.485, dn=0.036), back_pt(0.0, 0.492, dn=0.030), back_pt(0.155, 0.485, dn=0.036)],
                   ellipse_2d(0.0032, 0.0032, 8), closed=False, cap=True)

    _finalize_bm(f"{side_name}_Bolster_Kulit", bm_bol, "Kulit_Jok", box_uv_scale=16.0)
    _finalize_bm(f"{side_name}_Piping_Merah", bm_pip, "Jahitan_Merah", box_uv_scale=4.0)

    # 5C. Ribbed Plush Alcantara Center Cushions (tight seamless fit against bolsters!)
    bm_alc = bmesh.new()
    # 3 sculpted thigh center cushion ribs (widened to tuck seamlessly under bolsters)
    for idx, (ls_c, len_s, dz_c) in enumerate(((-0.295, 0.118, 0.040), (-0.175, 0.116, 0.028), (-0.055, 0.118, 0.014))):
        X_th = rangka3(B(cx, hip_s + ls_c, hip_z + dz_c), Vector((1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)))
        cor(bm_alc, X_th, bulat([(-0.176, -len_s * 0.48), (0.176, -len_s * 0.48),
                                 (0.176, len_s * 0.48), (-0.176, len_s * 0.48)], 0.020, 4),
            t0=-0.030, t1=0.026, r0=0.006, r1=0.014, n=4)

    # 4 sculpted lumbar / torso backrest cushion ribs along reclined spine
    u_bk = Vector((1.0, 0.0, 0.0))
    v_bk = Vector((0.0, -math.sin(rec), math.cos(rec))).normalized()
    n_bk = Vector((0.0, math.cos(rec), math.sin(rec))).normalized()
    for h_c, hw_c, hh_c, dn_c in (
        (0.115, 0.172, 0.102, 0.018),
        (0.222, 0.168, 0.102, 0.022),
        (0.328, 0.172, 0.102, 0.020),
        (0.434, 0.176, 0.098, 0.016),
    ):
        X_br = rangka3(B(*back_pt(0.0, h_c, dn=dn_c)), u_bk, v_bk, n_bk)
        cor(bm_alc, X_br, bulat([(-hw_c, -hh_c * 0.47), (hw_c, -hh_c * 0.47),
                                 (hw_c, hh_c * 0.47), (-hw_c, hh_c * 0.47)], 0.018, 4),
            t0=-0.028, t1=0.024, r0=0.005, r1=0.012, n=4)

    # Integrated contoured Alcantara headrest cushion pad
    X_hr = rangka3(B(*back_pt(0.0, 0.625, dn=0.012)), u_bk, v_bk, n_bk)
    cor(bm_alc, X_hr, bulat([(-0.098, -0.074), (0.098, -0.074), (0.076, 0.076), (-0.076, 0.076)], 0.024, 4),
        t0=-0.024, t1=0.024, r0=0.006, r1=0.014, n=4)
    _finalize_bm(f"{side_name}_Cushion_Alcantara", bm_alc, "Alcantara", box_uv_scale=18.0)

    # 5D. Twin Racing Harness Pass-Through Eyelets (real perforated rings visible from front AND rear!)
    bm_eye = bmesh.new()
    bm_eyeb = bmesh.new()
    for sx in (-1.0, 1.0):
        X_ey = rangka3(B(*back_pt(sx * 0.078, 0.525, dn=-0.005)), u_bk, v_bk, n_bk)
        ey_out = bulat([(-0.044, -0.022), (0.044, -0.022), (0.038, 0.022), (-0.038, 0.022)], 0.012, 4)
        ey_in = bulat([(-0.031, -0.011), (0.031, -0.011), (0.026, 0.011), (-0.026, 0.011)], 0.006, 3)
        cor(bm_eye, X_ey, ey_out, lubang=[ey_in], t0=-0.042, t1=0.036, r0=0.003, r1=0.003, n=3)
        # Inner dark slot sleeve so view through eyelet looks recessed & neat
        cor(bm_eyeb, X_ey, ey_in, t0=-0.036, t1=0.028, r0=0.0, r1=0.0, n=2)
    _finalize_bm(f"{side_name}_Harness_Eyelets", bm_eye, "Alumunium_Anodized", box_uv_scale=4.0)
    _finalize_bm(f"{side_name}_Harness_Slot", bm_eyeb, "Gelap", box_uv_scale=4.0)

    # 5E. Anodized Side-Mount Racing Brackets, Slide Rails & Titanium Bolts anchoring seat to floor (z = 0.212)
    bm_br = bmesh.new()
    bm_bt = bmesh.new()
    for sx in (-1.0, 1.0):
        rx_rail = cx + sx * 0.195
        # Floor slide rail bar
        add_box(bm_br, B(rx_rail, hip_s - 0.140, 0.224), (0.032, 0.440, 0.022), bev=0.002)
        # Perforated side-mount racing L-bracket
        X_mb = rangka3(B(rx_rail + sx * 0.024, hip_s - 0.125, 0.270), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((sx, 0, 0)))
        cor(bm_br, X_mb, bulat([(-0.190, -0.042), (0.175, -0.042), (0.145, 0.052), (-0.170, 0.068)], 0.012, 3),
            lubang=[lingkar(-0.06, 0.005, 0.018, 14), lingkar(0.05, 0.002, 0.016, 14)],
            t0=-0.003, t1=0.003, r0=0.0008, r1=0.0008, n=2)
        # Twin titanium side-mount bolts
        for bs_off in (-0.135, 0.115):
            baut(bm_bt, B(rx_rail + sx * 0.028, hip_s - 0.125 + bs_off, 0.305), Vector((sx, 0, 0)),
                 r=0.0055, h=0.004, jenis="L", ring=True)
    _finalize_bm(f"{side_name}_Rails_Brackets", bm_br, "Alumunium_Anodized", box_uv_scale=4.0)
    _finalize_bm(f"{side_name}_Baut", bm_bt, "Baut_Titanium", box_uv_scale=4.0)


def _build_seats():
    _build_single_seat("Jok_Kanan", CABIN_SPEC["driver_x"])
    _build_single_seat("Jok_Kiri", CABIN_SPEC["passenger_x"])


# ================================================================ 6. TRACK 4-POINT HALF-CAGE / HARNESS ROLL BAR
def _build_rollcage():
    """Vivid red gloss metallic 42 mm tubular 4-point half-cage, guaranteed >= 40 mm inside ATAP & SISI!"""
    r_main = 0.0210   # 42 mm OD main hoop & rear down-bars
    r_har = 0.0195    # 39 mm OD horizontal harness bar
    r_diag = 0.0170   # 34 mm OD diagonal X-braces & rear tower tie bar
    s_hoop = 1.760

    # Compute main hoop points with guaranteed >= 55 mm outer clearance below ATAP & clean gap under Alcantara headliner!
    z_top_center = _z_roof_safe(0.0, s_hoop, margin=0.086)       # ~1.162 (outer top 1.183 -> ~14 mm below headliner!)
    z_top_corner = _z_roof_safe(0.425, s_hoop, margin=0.084)     # ~1.148 (outer top 1.169 -> clean clearance under headliner!)
    x_corner = min(_f(x_roof_rail(s_hoop)) - 0.098, 0.428)       # ~0.428 (outer 0.449, >75 mm inside cant rail!)
    x_foot = min(_f(x_sisi_body(s_hoop, 0.30)) - 0.195, 0.612)   # ~0.612 (bolted cleanly onto floor sill!)

    hoop_ctrl = [
        ( x_foot,        s_hoop, 0.232),
        ( x_foot - 0.008, s_hoop, 0.560),
        ( x_foot - 0.016, s_hoop, 0.785),
        ( x_corner + 0.095, s_hoop, 1.015),
        ( x_corner + 0.020, s_hoop, z_top_corner - 0.025),
        ( x_corner - 0.065, s_hoop, z_top_corner + 0.010),
        ( 0.0,           s_hoop, z_top_center),
        (-x_corner + 0.065, s_hoop, z_top_corner + 0.010),
        (-x_corner - 0.020, s_hoop, z_top_corner - 0.025),
        (-x_corner - 0.095, s_hoop, 1.015),
        (-x_foot + 0.016, s_hoop, 0.785),
        (-x_foot + 0.008, s_hoop, 0.560),
        (-x_foot,        s_hoop, 0.232),
    ]
    hoop_pts = [tuple(p) for p in catmull(hoop_ctrl, 5)]

    bm_cage = bmesh.new()
    # 6A. Main Roll Hoop (42 mm OD)
    _add_tube_work(bm_cage, hoop_pts, ellipse_2d(r_main, r_main, 22), closed=False, cap=True)

    # 6B. Horizontal Harness Cross-Bar at z = 0.780
    x_har = x_foot - 0.018
    _add_tube_work(bm_cage, [(-x_har, s_hoop, 0.780), (x_har, s_hoop, 0.780)],
                   ellipse_2d(r_har, r_har, 20), closed=False, cap=True)

    # 6C. Main-Hoop Diagonal X-Brace meeting cleanly at the center of the harness bar
    p_tr = ( x_corner - 0.010, s_hoop, z_top_corner - 0.012)
    p_tl = (-x_corner + 0.010, s_hoop, z_top_corner - 0.012)
    p_br = ( x_foot - 0.010,   s_hoop, 0.385)
    p_bl = (-x_foot + 0.010,   s_hoop, 0.385)
    _add_tube_work(bm_cage, [p_tr, p_bl], ellipse_2d(r_diag, r_diag, 18), closed=False, cap=True)
    _add_tube_work(bm_cage, [p_tl, p_br], ellipse_2d(r_diag, r_diag, 18), closed=False, cap=True)

    # 6D. Twin Rear Down-Bars anchoring into the rear strut towers at (x = ±0.515, s = 2.300, z = 0.545)
    for sx in (1.0, -1.0):
        db_ctrl = [
            (sx * (x_corner - 0.015), s_hoop + 0.005, z_top_corner - 0.008),
            (sx * (x_corner + 0.022), 1.940, 0.985),
            (sx * 0.482, 2.135, 0.765),
            (sx * 0.515, 2.300, 0.548),
        ]
        db_pts = [tuple(p) for p in catmull(db_ctrl, 5)]
        _add_tube_work(bm_cage, db_pts, ellipse_2d(r_main, r_main, 20), closed=False, cap=True)

    # 6E. Rear Fastback X-Brace (highly visible through rear glass!) + Rear Strut-Tower Horizontal Tie Bar
    r_tl = (-0.456, 1.935, 0.985)
    r_tr = ( 0.456, 1.935, 0.985)
    r_bl = (-0.510, 2.285, 0.575)
    r_br = ( 0.510, 2.285, 0.575)
    _add_tube_work(bm_cage, [r_tr, r_bl], ellipse_2d(r_diag, r_diag, 18), closed=False, cap=True)
    _add_tube_work(bm_cage, [r_tl, r_br], ellipse_2d(r_diag, r_diag, 18), closed=False, cap=True)
    _add_tube_work(bm_cage, [r_bl, r_br], ellipse_2d(r_diag * 1.05, r_diag * 1.05, 18), closed=False, cap=True)

    # 6F. Welded corner dimple-die gusset plates at top main-hoop bends
    for sx in (1.0, -1.0):
        X_gus = rangka3(
            B(sx * (x_corner - 0.025), s_hoop, z_top_corner - 0.045),
            Vector((sx, 0, 0)), Vector((0, 0, 1)), Vector((0, -1, 0)),
        )
        gus_tri = bulat([(-0.068, 0.048), (0.042, 0.048), (0.056, -0.068)], 0.010, 3)
        cor(bm_cage, X_gus, gus_tri, lubang=[lingkar(0.014, 0.008, 0.014, 14)],
            t0=-0.0035, t1=0.0035, r0=0.001, r1=0.001, n=2)

    _finalize_bm("Rollcage_HalfCage", bm_cage, "Rollcage", sharp_angle=48.0, box_uv_scale=4.0)

    # 6G. Bolted Floor & Strut-Tower Base Mounting Plates (4x Titanium hex bolts per plate)
    bm_bp = bmesh.new()
    bm_bpb = bmesh.new()
    plate_locs = [
        ( x_foot, s_hoop, 0.228, 0.058, 0.058),
        (-x_foot, s_hoop, 0.228, 0.058, 0.058),
        ( 0.515,  2.300,  0.542, 0.056, 0.056),
        (-0.515,  2.300,  0.542, 0.056, 0.056),
    ]
    for px, ps, pz, hw, hl in plate_locs:
        Xp = rangka3(B(px, ps, pz), Vector((1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)))
        cor(bm_bp, Xp, bulat([(-hw, -hl), (hw, -hl), (hw, hl), (-hw, hl)], 0.010, 3),
            t0=0.0, t1=0.008, r0=0.0, r1=0.0015, n=2)
        for bx_o in (-hw * 0.65, hw * 0.65):
            for by_o in (-hl * 0.65, hl * 0.65):
                baut(bm_bpb, Xp(bx_o, by_o, 0.008), Vector((0, 0, 1)), r=0.005, h=0.004, jenis="hex", ring=True)
    _finalize_bm("Rollcage_Base_Plates", bm_bp, "Alumunium_Anodized", box_uv_scale=4.0)
    _finalize_bm("Rollcage_Base_Bolts", bm_bpb, "Baut_Titanium", box_uv_scale=4.0)


# ================================================================ 7. SCULPTED INNER DOOR CARDS (cermin=True)
def _build_door_cards():
    """Contoured inner door cards (s=0.52..1.68, z=0.26..0.78), tucked strictly inside SISI and L < 1.50 m."""
    # 7A. Main Contoured Door Card Shell (Dasbor, cermin=True)
    s_door = np.linspace(0.535, 1.675, 22)
    z_door = np.linspace(0.265, 0.788, 16)
    d_rows = []
    for s in s_door:
        row = []
        t_s = (s - 0.535) / (1.675 - 0.535)
        # Subtle end taper inward at front & rear door edges to tuck seamlessly behind dash & B-pillar
        end_in = 0.016 * (max(0.0, 0.12 - t_s) / 0.12) ** 2 + 0.016 * (max(0.0, t_s - 0.88) / 0.12) ** 2
        for z in z_door:
            xw = _x_door_wall(s, z)
            # Sculpted GR86 door armrest ledge protruding inward along s=0.76..1.54, z=0.45..0.55
            in_arm = float(mulus((s - 0.72) / 0.12) * mulus((1.58 - s) / 0.14))
            arm_bulge = 0.044 * in_arm * math.exp(-((z - 0.505) / 0.052) ** 2)
            # Subtle lower map-pocket recess (s=0.90..1.45, z=0.30..0.41)
            in_pock = float(mulus((s - 0.88) / 0.10) * mulus((1.48 - s) / 0.10))
            pock_out = 0.012 * in_pock * math.exp(-((z - 0.355) / 0.048) ** 2)
            # Upper beltline windowsill roll-in at z > 0.72
            top_in = 0.032 * (clamp((z - 0.715) / 0.075, 0.0, 1.0) ** 1.8)
            x_cur = xw - arm_bulge + pock_out - top_in - end_in
            row.append((min(x_cur, 0.728), float(s), float(z)))
        d_rows.append(row)
    loft("Pintu_Dalam_Utama", d_rows, "Dasbor", uv=16.0, sudut=42.0, cermin=True, tebal=0.008)

    # 7B. Plush Alcantara Upper Door Card Insert & Armrest Pad (cermin=True)
    alc_s = np.linspace(0.620, 1.600, 16)
    alc_z = np.linspace(0.555, 0.728, 8)
    da_rows = []
    for s in alc_s:
        row = []
        for z in alc_z:
            xw = _x_door_wall(s, z)
            in_arm = float(mulus((s - 0.72) / 0.12) * mulus((1.58 - s) / 0.14))
            arm_bulge = 0.044 * in_arm * math.exp(-((z - 0.505) / 0.052) ** 2)
            top_in = 0.032 * (clamp((z - 0.715) / 0.075, 0.0, 1.0) ** 1.8)
            # Slightly proud (+7 mm inward) over door card recess
            x_cur = xw - arm_bulge - top_in - 0.009
            row.append((x_cur, float(s), float(z)))
        da_rows.append(row)
    loft("Pintu_Dalam_Alcantara", da_rows, "Alcantara", uv=18.0, sudut=45.0, cermin=True, tebal=0.005)

    # 7C. Vivid Red Contrast Stripe sweeping across upper door card (cermin=True)
    bm_dr = bmesh.new()
    stripe_pts = []
    for t in np.linspace(0.0, 1.0, 18):
        s = 0.610 + 0.990 * t
        z = 0.722 - 0.058 * float(mulus(t))
        xw = _x_door_wall(s, z) - 0.015
        stripe_pts.append((xw, s, z))
    _add_tube_work(bm_dr, stripe_pts, ellipse_2d(0.0045, 0.0055, 10), closed=False, cap=True)
    # Matching red stitch accent along armrest outer edge
    arm_st = []
    for t in np.linspace(0.0, 1.0, 14):
        s = 0.800 + 0.720 * t
        z = 0.526
        xw = _x_door_wall(s, z) - 0.048
        arm_st.append((xw, s, z))
    _add_tube_work(bm_dr, arm_st, ellipse_2d(0.0030, 0.0030, 8), closed=False, cap=True)
    _finalize_bm("Pintu_Dalam_Aksen_Merah", bm_dr, "Jahitan_Merah", mirror=True, box_uv_scale=4.0)

    # 7D. Angled GR86 Sport Door Pull Handle + Inner Door Release Lever + Window Switch Pod (cermin=True)
    bm_hdl = bmesh.new()
    # Sculpted diagonal pull bar bridging from upper door front down to armrest
    h_pts = [
        (_x_door_wall(0.755, 0.650) - 0.014, 0.755, 0.650),
        (_x_door_wall(0.815, 0.625) - 0.052, 0.815, 0.625),
        (_x_door_wall(0.945, 0.568) - 0.056, 0.945, 0.568),
        (_x_door_wall(1.055, 0.528) - 0.042, 1.055, 0.528),
    ]
    _add_tube_work(bm_hdl, [tuple(p) for p in catmull(h_pts, 4)],
                   rounded_rect_2d(0.022, 0.030, 0.008, 3), closed=False, cap=True)
    # Power window switch pod integrated into armrest
    add_box(bm_hdl, B(_x_door_wall(0.960, 0.528) - 0.036, 0.960, 0.530), (0.036, 0.135, 0.014),
            rot_deg=(4.0, 0.0, 0.0), bev=0.003)
    _finalize_bm("Pintu_Dalam_Handle", bm_hdl, "Alumunium_Anodized", mirror=True, box_uv_scale=4.0)

    # Metallic satin inner door release lever inside bezel at s = 0.725, z = 0.675
    bm_lev = bmesh.new()
    x_lv = _x_door_wall(0.725, 0.675) - 0.020
    X_lv = rangka3(B(x_lv, 0.725, 0.675), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0)))
    cor(bm_lev, X_lv, bulat([(-0.045, -0.013), (0.045, -0.013), (0.040, 0.013), (-0.040, 0.013)], 0.005, 3),
        t0=0.0, t1=0.012, r0=0.001, r1=0.003, n=2)
    _finalize_bm("Pintu_Dalam_Lever", bm_lev, "Krom_Gelap", mirror=True, box_uv_scale=4.0)

    # 7E. Circular Lower Woofer Speaker Grille + Upper Sail Tweeter Ring (cermin=True)
    bm_sp_ring = bmesh.new()
    bm_sp_back = bmesh.new()
    bm_sp_mesh = bmesh.new()

    sp_s, sp_z = 0.735, 0.362
    sp_x = _x_door_wall(sp_s, sp_z) - 0.006
    sp_pos = B(sp_x, sp_s, sp_z)
    sp_n = Vector((-1.0, 0.0, 0.0))  # faces inward into cabin

    # Outer speaker metallic trim bezel
    putar(bm_sp_ring, sp_pos, sp_n,
          [(-0.004, 0.074), (0.008, 0.074), (0.012, 0.068), (0.012, 0.061), (0.002, 0.060)], seg=32, tutup=False)
    # Dark woofer cavity backing
    add_cyl(bm_sp_back, sp_pos - sp_n * 0.004, sp_pos + sp_n * 0.003, 0.061, seg=28)
    # Concentric circular acoustic grille ribs + radial spider bars
    for rr in (0.022, 0.036, 0.050):
        putar(bm_sp_mesh, sp_pos + sp_n * 0.005, sp_n,
              [(0.0, rr + 0.0022), (0.004, rr + 0.0022), (0.004, rr - 0.0022), (0.0, rr - 0.0022)], seg=28, tutup=False)
    for k in range(6):
        ang = k * math.tau / 6.0
        p_a = sp_pos + sp_n * 0.006 + Vector((0.0, math.cos(ang) * 0.060, math.sin(ang) * 0.060))
        p_b = sp_pos + sp_n * 0.006 - Vector((0.0, math.cos(ang) * 0.060, math.sin(ang) * 0.060))
        add_cyl(bm_sp_mesh, p_a, p_b, 0.0020, seg=8)

    # Upper tweeter trim ring near front corner of door card
    tw_s, tw_z = 0.635, 0.728
    tw_pos = B(_x_door_wall(tw_s, tw_z) - 0.018, tw_s, tw_z)
    putar(bm_sp_ring, tw_pos, sp_n,
          [(-0.003, 0.022), (0.006, 0.022), (0.008, 0.017), (0.002, 0.016)], seg=20, tutup=False)
    add_cyl(bm_sp_back, tw_pos - sp_n * 0.002, tw_pos + sp_n * 0.004, 0.016, seg=18)

    _finalize_bm("Pintu_Speaker_Ring", bm_sp_ring, "Krom_Gelap", mirror=True, box_uv_scale=4.0)
    _finalize_bm("Pintu_Speaker_Back", bm_sp_back, "Gelap", mirror=True, box_uv_scale=4.0)
    _finalize_bm("Pintu_Speaker_Grille", bm_sp_mesh, "Plastik", mirror=True, box_uv_scale=4.0)


# ================================================================ ENTRY POINT
def semua():
    _build_tub_and_floor()
    _build_pillars_headliner_mirror()
    _build_dashboard()
    _build_steering_wheel()
    _build_console_shifter_pedals()
    _build_seats()
    _build_rollcage()
    _build_door_cards()
