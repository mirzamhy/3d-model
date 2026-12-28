"""LHD Weissach Track Cockpit & Exposed Carbon Rollcage for Porsche 911 GT3 RS (992).

Coordinates in working space (x right, s behind front axle, z up), converted via B(x, s, z).
LHD (Left-Hand Drive) layout per CABIN_SPEC:
  - Driver on LEFT  (x = -0.355)
  - Passenger on RIGHT (x = +0.355)
Strict envelope containment enforced everywhere:
  - |x| <= min(x_sisi_body(s, z) - 0.045, 0.730)
  - z   <= min(z_roof_surface(|x|, s) - 0.035, 1.255)
  - s   in [firewall_s=0.450, rear_bulkhead_s=2.260]
  - z   >= floor_z=0.205
"""
import math

import bmesh
import numpy as np
from mathutils import Vector

from .common import (
    B,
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
    CABIN_SPEC,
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
    """Extract Python float safely from 0-D or 1-D numpy scalar/array."""
    arr = np.asarray(val, float)
    return float(arr.reshape(-1)[0])


def _x_safe(s, z, margin=0.065):
    """Safe inner half-width X strictly inside SISI by at least `margin` and capped <= 0.725."""
    xs = _f(x_sisi_body(s, z))
    return min(xs - margin, 0.725)


def _z_roof_safe(x, s, margin=0.042):
    """Safe interior ceiling height strictly below ATAP by `margin` and <= CABIN_SPEC['roof_inner_z']."""
    zr = _f(z_roof_surface(abs(x), s))
    return min(zr - margin, CABIN_SPEC["roof_inner_z"] - 0.002)


def _finalize_bm(
    name,
    bm,
    mat,
    *,
    mirror=False,
    sharp_angle=44.0,
    box_uv_scale=5.0,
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


def _add_tube_work(
    bm,
    pts_ws,
    prof_2d,
    closed=False,
    cap=True,
    mat_idx=0,
    up_hint=Vector((0, 0, 1)),
    scale_list=None,
):
    pts_b = [B(p[0], p[1], p[2]) for p in pts_ws]
    return add_tube(
        bm,
        pts_b,
        prof_2d,
        closed=closed,
        cap=cap,
        mat_idx=mat_idx,
        up_hint=up_hint,
        scale_list=scale_list,
    )


def _frame_facing_driver(center_ws, tilt_deg=12.0, yaw_deg=0.0):
    """Return rangka3(origin, u, v, n) for a display/panel facing the cockpit (+s / -Y in Blender).
    u = +X (driver's right, rotated by yaw_deg about Z), v = +Z tilted forward (+Y),
    n = -Y tilted upward (+Z). Guarantees upright, un-mirrored (0..1, 0..1) UVs in geometri.papan().
    """
    rad = math.radians(tilt_deg)
    yr = math.radians(yaw_deg)
    u = Vector((math.cos(yr), math.sin(yr), 0.0)).normalized()
    n0 = Vector((math.sin(yr), -math.cos(yr), 0.0)).normalized()
    v = (Vector((0.0, 0.0, 1.0)) * math.cos(rad) - n0 * math.sin(rad)).normalized()
    n = u.cross(v).normalized()
    return rangka3(B(*center_ws), u, v, n)


# ================================================================ 1. WATERTIGHT LIGHT-TIGHT CABIN TUB (Kabin_Bak)
def _build_cabin_tub():
    # 1A. Continuous watertight floor pan + raised central transmission tunnel + sloped footwells + rear shelf
    s_stations = [
        0.462, 0.510, 0.575, 0.660, 0.800, 0.980, 1.180,
        1.380, 1.580, 1.720, 1.840, 1.960, 2.080, 2.248,
    ]
    u_vals = np.linspace(-1.0, 1.0, 29)
    rows = []
    for s in s_stations:
        # Base floor elevation: sloped front footwell toe-board -> flat cockpit floor -> rear flat-6 shelf kick-up
        if s < 0.620:
            t_fw = clamp((0.620 - s) / (0.620 - 0.462), 0.0, 1.0)
            z_base = 0.218 + 0.138 * (t_fw ** 1.45)
        elif s <= 1.720:
            z_base = 0.218
        elif s <= 1.980:
            t_r = float(mulus((s - 1.720) / 0.260))
            z_base = 0.218 + 0.342 * t_r
        else:
            t_sh = float(mulus((s - 1.980) / 0.268))
            z_base = 0.560 + 0.048 * t_sh  # rises cleanly to 0.608 at rear firewall

        xw = _x_safe(s, max(z_base + 0.08, 0.30), margin=0.095)
        if s < 0.58:
            xw = min(xw, 0.675)
        if s > 2.05:
            xw = min(xw, 0.680)

        # Prominent 992 central transmission tunnel (blends smoothly into rear firewall shelf)
        tun_f = float(mulus((s - 0.460) / 0.075))
        tun_r = float(mulus((1.960 - s) / 0.240))
        h_tun = 0.148 * tun_f * tun_r

        ring = []
        for u in u_vals:
            x = float(u * xw)
            ax = abs(x)
            t_tun = float(mulus((0.155 - ax) / 0.068))
            t_sill = float(mulus((abs(u) - 0.85) / 0.15))
            sill_h = 0.092 * float(mulus((1.980 - s) / 0.220))
            z = z_base + h_tun * t_tun + sill_h * t_sill
            ring.append((x, float(s), z))
        rows.append(ring)

    loft("Kabin_Bak_Lantai", rows, "Karpet", uv=3.8, sudut=48.0, tebal=0.006)

    # 1B. Sealed front firewall bulkhead (s = 0.462, z = 0.320..0.775) — zero light leaks through cowl/frunk!
    fw_rows = []
    for z in np.linspace(0.320, 0.775, 9):
        xw = _x_safe(0.464, z, margin=0.095)
        s_cur = 0.464 + 0.010 * math.sin(((z - 0.320) / 0.455) * math.pi)
        fw_rows.append([(float(u * xw), s_cur, float(z)) for u in np.linspace(-1.0, 1.0, 17)])
    loft("Kabin_Bak_Firewall", fw_rows, "Gelap", uv=3.0, sudut=45.0, tebal=0.005)

    # Front left/right footwell side kick panels closing firewall to door cards (s = 0.464..0.600)
    fk_rows = []
    for s in np.linspace(0.464, 0.600, 6):
        row = []
        for z in np.linspace(0.224, 0.765, 8):
            xw = _x_safe(s, z, margin=0.098)
            row.append((xw, float(s), float(z)))
        fk_rows.append(row)
    loft("Kabin_Bak_Kick_Depan", fk_rows, "Karpet", uv=4.0, sudut=45.0, cermin=True, tebal=0.005)

    # 1C. Sealed rear firewall bulkhead (s = 2.248, z = 0.560..0.885) closing engine compartment light path
    rb_rows = []
    for z in np.linspace(0.555, 0.885, 8):
        xw = _x_safe(2.246, z, margin=0.105)
        rb_rows.append([(float(u * xw), 2.246, float(z)) for u in np.linspace(-1.0, 1.0, 17)])
    loft("Kabin_Bak_Sekat_Belakang", rb_rows, "Karpet", uv=3.5, sudut=45.0, tebal=0.005)

    # Race-Tex Alcantara rear parcel shelf trim pad over flat-6 bay (s = 1.88..2.238)
    rs_rows = []
    for s in np.linspace(1.880, 2.238, 8):
        t = (s - 1.880) / (2.238 - 1.880)
        z_sh = 0.545 + 0.068 * float(mulus(t))
        xw = _x_safe(s, z_sh + 0.05, margin=0.115)
        rs_rows.append([(float(u * xw), float(s), z_sh) for u in np.linspace(-1.0, 1.0, 15)])
    loft("Kabin_Bak_Shelf_RaceTex", rs_rows, "Alcantara", uv=16.0, sudut=45.0, tebal=0.005)

    # 1D. Rear inner quarter side trim panels (s = 1.610..2.246, z = 0.270..z_belt-0.032) + rear strut-tower domes
    q_s = [1.610, 1.720, 1.840, 1.960, 2.080, 2.180, 2.246]
    q_rows = []
    for s in q_s:
        z_lo = 0.275 if s < 1.78 else 0.275 + 0.285 * float(mulus((s - 1.78) / 0.36))
        z_hi = min(_f(z_belt(s)) - 0.030, 0.895)
        row = []
        for t in np.linspace(0.0, 1.0, 9):
            z = z_lo + (z_hi - z_lo) * t
            xw = _x_safe(s, z, margin=0.105)
            # Sculpted inward wheelhouse / rear shock-tower blister around (s=2.16, z=0.60)
            tower = 0.115 * math.exp(-((s - 2.16) / 0.20) ** 2 - ((z - 0.60) / 0.15) ** 2)
            top_in = 0.032 * (t ** 2.8)
            row.append((xw - tower - top_in, float(s), float(z)))
        q_rows.append(row)
    loft("Kabin_Bak_Sisi_Belakang", q_rows, "Alcantara", uv=16.0, sudut=44.0, cermin=True, tebal=0.006)

    # Sculpted rear strut-tower plinths at (x = ±0.500, s = 2.180, z = 0.550..0.616) strictly ahead of rear_bulkhead_s=2.26
    bm_st = bmesh.new()
    putar(
        bm_st,
        B(0.500, 2.180, 0.550),
        Vector((0.0, 0.0, 1.0)),
        [(0.0, 0.072), (0.044, 0.068), (0.060, 0.064), (0.066, 0.060)],
        seg=24,
        tutup=True,
    )
    _finalize_bm("Kabin_Bak_Strut_Tower", bm_st, "Dasbor", mirror=True, box_uv_scale=14.0)

    # 1E. Tailored Track Floor Mats (driver + passenger) with red edge piping + Weissach Carbon door sill plates
    bm_mat = bmesh.new()
    bm_pip = bmesh.new()
    for sx in (-1.0, 1.0):
        outline = [
            (sx * 0.190, 0.615),
            (sx * 0.575, 0.615),
            (sx * 0.590, 1.145),
            (sx * 0.180, 1.145),
        ]
        outline_r = bulat(outline, 0.032, 5)
        X_fl = rangka3(B(0.0, 0.0, 0.220), Vector((1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)))
        cor(bm_mat, X_fl, outline_r, t0=0.0, t1=0.006, r0=0.0, r1=0.0022, n=3)
        pip_pts = [(p[0], p[1], 0.2255) for p in outline_r]
        _add_tube_work(bm_pip, pip_pts, ellipse_2d(0.0030, 0.0026, 8), closed=True, cap=False)
    _finalize_bm("Kabin_Karpet_Mat", bm_mat, "Karpet", box_uv_scale=5.0)
    _finalize_bm("Kabin_Karpet_Piping", bm_pip, "Aksen_Merah", box_uv_scale=4.0)

    # Driver rubber heel pad on left floor mat (LHD: x = -0.36)
    bm_hp = bmesh.new()
    add_box(bm_hp, B(-0.360, 0.720, 0.227), (0.210, 0.135, 0.004), bev=0.001)
    _finalize_bm("Kabin_Heel_Pad", bm_hp, "Karet", box_uv_scale=5.0)

    # Weissach exposed Carbon door sill plates + red motorsport accent bar
    bm_sill = bmesh.new()
    add_box(bm_sill, B(0.658, 1.050, 0.305), (0.058, 0.920, 0.008), bev=0.002)
    _finalize_bm("Kabin_Sill_Carbon", bm_sill, "Carbon", mirror=True, box_uv_scale=8.0)

    bm_sill_r = bmesh.new()
    add_box(bm_sill_r, B(0.642, 1.050, 0.310), (0.007, 0.740, 0.003), bev=0.001)
    _finalize_bm("Kabin_Sill_Aksen", bm_sill_r, "Aksen_Merah", mirror=True, box_uv_scale=4.0)


def _build_pillars_headliner_mirror():
    # 1F. Inner A-pillar Race-Tex trim (s = 0.480 .. 1.040) hugging cant rail strictly inside ATAP & SISI
    a_pts = []
    for s in np.linspace(0.480, 1.040, 15):
        xr = _f(x_roof_rail(s))
        zr = _f(z_roof_rail(s))
        t = (s - 0.480) / (1.040 - 0.480)
        x_in = min(xr - 0.066 + 0.008 * t, _x_safe(s, zr - 0.064, margin=0.070))
        z_in = min(zr - 0.064, _z_roof_safe(x_in, s, 0.064))
        if t < 0.14:
            z_in = min(z_in, 0.798 + (z_in - 0.798) * (t / 0.14))
        a_pts.append((x_in, float(s), z_in))
    bm_pa = bmesh.new()
    _add_tube_work(bm_pa, a_pts, ellipse_2d(0.015, 0.020, 14), closed=False, cap=True)
    _finalize_bm("Pilar_A_Dalam", bm_pa, "Alcantara", mirror=True, box_uv_scale=16.0)

    # 1G. Inner B-pillar trim (s = 1.668, directly behind side door / quarter DLO divider!) + seatbelt D-ring
    b_pts = []
    for z in np.linspace(0.350, 1.202, 11):
        xs = _f(x_sisi_body(1.668, z))
        xr = _f(x_roof_rail(1.668))
        x_in = min(xs - 0.115, 0.695)
        if z > 0.86:
            t = clamp((z - 0.86) / (1.202 - 0.86), 0.0, 1.0)
            x_in = min(x_in, (1.0 - t) * 0.670 + t * (xr - 0.055))
        b_pts.append((x_in, 1.668, float(z)))
    bm_pb = bmesh.new()
    _add_tube_work(bm_pb, b_pts, ellipse_2d(0.018, 0.028, 14), closed=False, cap=True, up_hint=Vector((1, 0, 0)))
    _finalize_bm("Pilar_B_Dalam", bm_pb, "Alcantara", mirror=True, box_uv_scale=16.0)

    bm_sb = bmesh.new()
    X_sb = rangka3(B(0.555, 1.656, 1.040), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0)))
    cor(
        bm_sb,
        X_sb,
        bulat([(-0.024, -0.016), (0.024, -0.016), (0.018, 0.016), (-0.018, 0.016)], 0.007, 4),
        lubang=[bulat([(-0.014, -0.006), (0.014, -0.006), (0.012, 0.004), (-0.012, 0.004)], 0.003, 3)],
        t0=0.0,
        t1=0.009,
        r0=0.0015,
        r1=0.0015,
        n=3,
    )
    _finalize_bm("Sabuk_Ring_B", bm_sb, "Krom_Gelap", mirror=True, box_uv_scale=4.0)

    # 1H. Inner C-pillar Race-Tex sail trim sweeping along rear teardrop DLO upper edge (s = 1.960..2.222)
    c_pts = []
    for s in np.linspace(1.960, 2.222, 12):
        t = (s - 1.960) / (2.222 - 1.960)
        xr = _f(x_roof_rail(s))
        zr = _f(z_roof_rail(s))
        x_in = min(xr - 0.060 + 0.030 * (t ** 1.4), _x_safe(s, zr - 0.070, margin=0.085))
        z_lim = min(zr - 0.070, _z_roof_safe(x_in, s, 0.070))
        z_in = min(z_lim, z_lim * (1.0 - 0.22 * (t ** 1.8)))
        c_pts.append((x_in, float(s), z_in))
    bm_pc = bmesh.new()
    _add_tube_work(bm_pc, c_pts, ellipse_2d(0.016, 0.022, 14), closed=False, cap=True)
    _finalize_bm("Pilar_C_Dalam", bm_pc, "Alcantara", mirror=True, box_uv_scale=16.0)

    # 1I. Dark Sculpted Race-Tex Roof Headliner (s = 1.030..1.985) strictly <= min(ATAP - 0.044, 1.250)
    hl_s = np.linspace(1.030, 1.985, 16)
    hl_u = np.linspace(-1.0, 1.0, 21)
    hl_rows = []
    for s in hl_s:
        xr = _f(x_roof_rail(s)) - 0.048
        row = []
        for u in hl_u:
            x = float(u * xr)
            edge_drop = 0.014 * (abs(u) ** 3.6)
            z = min(_z_roof_safe(x, s, margin=0.044), 1.248) - edge_drop
            row.append((x, float(s), z))
        hl_rows.append(row)
    loft("Plafon_RaceTex", hl_rows, "Alcantara", uv=16.0, sudut=45.0, tebal=0.006)

    # Compact Porsche overhead map-light console & folded Race-Tex sun visors
    bm_ov = bmesh.new()
    X_ov = rangka3(B(0.0, 1.095, 1.216), Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, -1)))
    cor(
        bm_ov,
        X_ov,
        bulat([(-0.068, -0.052), (0.068, -0.052), (0.058, 0.052), (-0.058, 0.052)], 0.014, 4),
        t0=0.0,
        t1=0.016,
        r0=0.002,
        r1=0.005,
        n=3,
    )
    _finalize_bm("Konsol_Atap", bm_ov, "Plastik_Halus", box_uv_scale=4.0)

    bm_sv = bmesh.new()
    add_box(bm_sv, B(0.270, 1.095, 1.212), (0.275, 0.105, 0.012), rot_deg=(-8.0, 5.0, 0.0), bev=0.004)
    _finalize_bm("Sun_Visor", bm_sv, "Alcantara", mirror=True, box_uv_scale=16.0)

    # 1J. Frameless interior rear-view mirror suspended from upper windshield center (s=0.86, z=1.11)
    bm_mb = bmesh.new()
    # Windshield center at s=0.85 is z=1.176 -> mount foot cleanly at z=1.136 (40 mm inside glass!)
    add_cyl(bm_mb, B(0.0, 0.855, 1.136), B(0.0, 0.864, 1.122), 0.014, seg=14)
    _add_tube_work(
        bm_mb,
        [(0.0, 0.860, 1.128), (0.0, 0.876, 1.116), (0.0, 0.892, 1.112)],
        ellipse_2d(0.0072, 0.0072, 12),
        closed=False,
        cap=True,
    )
    X_mir = _frame_facing_driver((0.0, 0.900, 1.108), tilt_deg=6.0)
    mir_poly = bulat([(-0.102, -0.024), (0.102, -0.024), (0.092, 0.025), (-0.092, 0.025)], 0.009, 4)
    cor(bm_mb, X_mir, mir_poly, t0=-0.017, t1=0.002, r0=0.004, r1=0.0018, n=3)
    _finalize_bm("Spion_Dalam_Housing", bm_mb, "Plastik_Halus", box_uv_scale=4.0)

    bm_mg = bmesh.new()
    mir_glass = bulat([(-0.096, -0.020), (0.096, -0.020), (0.087, 0.021), (-0.087, 0.021)], 0.007, 4)
    cor(bm_mg, X_mir, mir_glass, t0=0.0015, t1=0.0035, r0=0.0, r1=0.0006, n=2)
    _finalize_bm("Spion_Dalam_Kaca", bm_mg, "Cermin", box_uv_scale=4.0)


# ================================================================ 2. PORSCHE 992 HORIZONTAL WING DASHBOARD & TRACK INSTRUMENTATION
def _build_dashboard_992():
    dx = CABIN_SPEC["driver_x"]  # -0.355 (LHD LEFT!)

    # 2A. Iconic Porsche 992 two-tier horizontal wing-profile dashboard (x = -0.680..+0.680, s = 0.475..0.790)
    base_sec = [
        (0.476, 0.775),  # front cowl tucked cleanly under windshield (windshield ~0.91 at s=0.48)
        (0.545, 0.802),  # upper deck front
        (0.640, 0.816),  # wide flat 992 top wing shelf
        (0.750, 0.814),  # sharp 992 wing brow lip
        (0.778, 0.794),  # brow chamfer
        (0.782, 0.720),  # vertical mid fascia (PCM / carbon inlay plane)
        (0.768, 0.678),  # 992 recessed horizontal toggle-switch shelf
        (0.752, 0.625),  # lower knee fascia
        (0.695, 0.592),  # lower undercut
        (0.590, 0.596),  # underside toward firewall
        (0.478, 0.665),  # front closure
    ]
    xs = np.linspace(-0.676, 0.676, 45)
    dash_rows = []
    for x in xs:
        ax = abs(x)
        # Subtle outward wrap into door cards
        wrap_s = 0.024 * (max(0.0, (ax - 0.36) / 0.32) ** 1.8)
        dz_x = -0.011 * ((ax / 0.68) ** 2.2)
        # Recess driver gauge pocket (x = -0.355) so 5-dial Layar_Meter sits cleanly unoccluded!
        in_gauge = float(mulus((0.168 - abs(x - dx)) / 0.030))
        # Subtle center recess behind flush PCM screen (x = 0.0)
        in_pcm = float(mulus((0.138 - ax) / 0.025))
        ring = []
        for s0, z0 in base_sec:
            s_cur = s0 + wrap_s
            z_cur = z0 + dz_x
            if in_gauge > 0.0 and s0 > 0.70 and 0.70 <= z0 <= 0.82:
                s_cur -= 0.044 * in_gauge
                z_cur -= 0.028 * in_gauge
            elif in_pcm > 0.0 and s0 > 0.70 and 0.68 <= z0 <= 0.82:
                s_cur -= 0.016 * in_pcm
            ring.append((float(x), s_cur, z_cur))
        dash_rows.append(ring)
    loft("Dasbor_992_Utama", dash_rows, "Dasbor", tutup=True, ujung=(True, True), uv=15.0, sudut=42.0)

    # Upper Race-Tex Alcantara glare shield covering top horizontal wing deck + red contrast brow stitch
    glare_rows = []
    for x in np.linspace(-0.648, 0.648, 39):
        ax = abs(x)
        wrap_s = 0.022 * (max(0.0, (ax - 0.36) / 0.32) ** 1.8)
        dz_x = -0.011 * ((ax / 0.68) ** 2.2)
        in_gauge = float(mulus((0.165 - abs(x - dx)) / 0.026))
        row = []
        for s0, z0 in ((0.575, 0.808), (0.655, 0.820), (0.746, 0.818), (0.770, 0.803)):
            s_cur = s0 + wrap_s - (0.040 * in_gauge if s0 > 0.69 else 0.0)
            z_cur = z0 + dz_x - (0.022 * in_gauge if s0 > 0.69 else 0.0)
            row.append((float(x), s_cur, z_cur))
        glare_rows.append(row)
    loft("Dasbor_992_GlareShield", glare_rows, "Alcantara", uv=16.0, sudut=45.0, tebal=0.005)

    # Red motorsport top-stitching along the horizontal wing brow (skipping driver binnacle gap)
    bm_st = bmesh.new()
    seg_pts = []
    for x in np.linspace(-0.642, 0.642, 44):
        ax = abs(x)
        wrap_s = 0.022 * (max(0.0, (ax - 0.36) / 0.32) ** 1.8)
        dz_x = -0.011 * ((ax / 0.68) ** 2.2)
        if abs(x - dx) < 0.185:
            if len(seg_pts) >= 2:
                _add_tube_work(bm_st, seg_pts, ellipse_2d(0.0022, 0.0022, 8), closed=False, cap=True)
            seg_pts = []
            continue
        seg_pts.append((float(x), 0.756 + wrap_s, 0.818 + dz_x))
    if len(seg_pts) >= 2:
        _add_tube_work(bm_st, seg_pts, ellipse_2d(0.0022, 0.0022, 8), closed=False, cap=True)
    _finalize_bm("Dasbor_992_Jahitan_Merah", bm_st, "Aksen_Merah", box_uv_scale=4.0)

    # Windshield cowl defroster slot along front deck
    bm_def = bmesh.new()
    add_box(bm_def, B(0.0, 0.535, 0.800), (0.880, 0.034, 0.005), rot_deg=(-8.0, 0.0, 0.0), bev=0.001)
    _finalize_bm("Dasbor_992_Defroster", bm_def, "Gelap", box_uv_scale=4.0)

    # 2B. Weissach Carbon Horizontal Fascia Trim Inlay + Brushed Aluminum Framing Blade
    bm_carb = bmesh.new()
    bm_alum = bmesh.new()
    # Wide passenger-side 992 horizontal carbon wing inlay (x = +0.165 .. +0.625)
    X_cp = _frame_facing_driver((0.395, 0.785, 0.744), tilt_deg=5.0)
    cor(
        bm_carb,
        X_cp,
        bulat([(-0.228, -0.028), (0.228, -0.028), (0.222, 0.028), (-0.222, 0.028)], 0.007, 4),
        t0=-0.006,
        t1=0.006,
        r0=0.001,
        r1=0.0022,
        n=3,
    )
    add_box(bm_alum, X_cp(0.0, -0.031, 0.004), (0.456, 0.005, 0.006), bev=0.001)
    add_box(bm_alum, X_cp(0.0, 0.031, 0.004), (0.448, 0.004, 0.006), bev=0.001)

    # Outer driver-left carbon accent wing (x = -0.635 .. -0.545, flanking driver left air vent)
    X_cd = _frame_facing_driver((-0.590, 0.796, 0.744), tilt_deg=5.0)
    cor(
        bm_carb,
        X_cd,
        bulat([(-0.044, -0.026), (0.044, -0.026), (0.042, 0.026), (-0.042, 0.026)], 0.006, 4),
        t0=-0.005,
        t1=0.005,
        r0=0.001,
        r1=0.002,
        n=3,
    )
    _finalize_bm("Dasbor_992_Carbon_Inlay", bm_carb, "Carbon", box_uv_scale=8.0)
    _finalize_bm("Dasbor_992_Alu_Trim", bm_alum, "Alumunium", box_uv_scale=4.0)

    # 2C. Twin Outer & Central Porsche 992 Air Vents with Metallic Louvers
    bm_vb = bmesh.new()
    bm_vr = bmesh.new()
    bm_vl = bmesh.new()
    # Twin central horizontal vents tucked neatly beneath the 5 toggle switches (z = 0.646)
    for vx in (-0.064, 0.064):
        X_cv = _frame_facing_driver((vx, 0.774, 0.646), tilt_deg=12.0)
        vo = bulat([(-0.054, -0.017), (0.054, -0.017), (0.052, 0.017), (-0.052, 0.017)], 0.005, 3)
        vi = bulat([(-0.048, -0.012), (0.048, -0.012), (0.046, 0.012), (-0.046, 0.012)], 0.003, 2)
        cor(bm_vr, X_cv, vo, lubang=[vi], t0=-0.008, t1=0.005, r0=0.001, r1=0.0015, n=2)
        cor(bm_vb, X_cv, vo, t0=-0.014, t1=-0.002, r0=0.0, r1=0.001, n=2)
        for dz_l in (-0.006, 0.0, 0.006):
            add_box(bm_vl, X_cv(0.0, dz_l, 0.002), (0.092, 0.010, 0.0024), rot_deg=(12.0, 0.0, 0.0))
        add_box(bm_vr, X_cv(0.0, 0.0, 0.004), (0.014, 0.008, 0.007), rot_deg=(12.0, 0.0, 0.0), bev=0.001)

    # Twin outer sculptural horizontal 992 wing vents (x = ±0.598, s = 0.794, z = 0.742)
    for sx in (-1.0, 1.0):
        X_ov = _frame_facing_driver((sx * 0.598, 0.794, 0.742), tilt_deg=6.0, yaw_deg=-sx * 12.0)
        vo = bulat([(-0.052, -0.025), (0.052, -0.025), (0.048, 0.025), (-0.048, 0.025)], 0.008, 4)
        vi = bulat([(-0.045, -0.019), (0.045, -0.019), (0.041, 0.019), (-0.041, 0.019)], 0.005, 3)
        cor(bm_vr, X_ov, vo, lubang=[vi], t0=-0.010, t1=0.007, r0=0.001, r1=0.002, n=2)
        cor(bm_vb, X_ov, vo, t0=-0.018, t1=-0.002, r0=0.0, r1=0.001, n=2)
        for dz_l in (-0.011, -0.0037, 0.0037, 0.011):
            add_box(bm_vl, X_ov(0.0, dz_l, 0.003), (0.084, 0.011, 0.0024), rot_deg=(6.0, 0.0, -sx * 12.0))
        add_box(bm_vr, X_ov(0.0, 0.0, 0.005), (0.013, 0.009, 0.008), rot_deg=(6.0, 0.0, -sx * 12.0), bev=0.001)

    _finalize_bm("Dasbor_992_Vent_Back", bm_vb, "Gelap", box_uv_scale=4.0)
    _finalize_bm("Dasbor_992_Vent_Bezel", bm_vr, "Krom_Gelap", box_uv_scale=4.0)
    _finalize_bm("Dasbor_992_Vent_Louvers", bm_vl, "Alumunium", box_uv_scale=4.0)

    # 2D. Driver-Side (x = -0.355 LHD!) Hooded Race-Tex 5-Dial Instrument Binnacle + Layar_Meter (gauge_992.png)
    hood_u = np.linspace(-1.0, 1.0, 29)
    hood_stations = [
        (0.640, 0.028, 0.176),
        (0.695, 0.078, 0.184),
        (0.755, 0.094, 0.188),
        (0.808, 0.096, 0.188),
        (0.838, 0.090, 0.186),
    ]
    hood_rows = []
    for s_st, h_arch, hw in hood_stations:
        row = []
        for u in hood_u:
            arch = max(0.0, math.cos(u * math.pi * 0.5)) ** 0.28
            x = dx + float(u * hw)
            z = 0.764 + (0.042 + h_arch) * arch
            row.append((x, s_st, z))
        hood_rows.append(row)
    loft("Dasbor_992_Binnacle", hood_rows, "Alcantara", uv=16.0, sudut=42.0, tebal=0.010)

    # Red contrast stitch tracing front visor lip of driver binnacle
    bm_hp = bmesh.new()
    hp_pts = []
    for u in np.linspace(-0.96, 0.96, 27):
        arch = max(0.0, math.cos(u * math.pi * 0.5)) ** 0.28
        hp_pts.append((dx + float(u * 0.187), 0.839, 0.765 + 0.132 * arch))
    _add_tube_work(bm_hp, hp_pts, ellipse_2d(0.0024, 0.0024, 8), closed=False, cap=True)
    _finalize_bm("Dasbor_992_Binnacle_Stitch", bm_hp, "Aksen_Merah", box_uv_scale=4.0)

    # 5-Dial Cluster Bezel + Dark Backing + Active Glowing 992 Cluster Screen (1024x256 -> exact 4:1 aspect!)
    X_gauge = _frame_facing_driver((dx, 0.782, 0.816), tilt_deg=11.0)
    bm_gb = bmesh.new()
    outer_g = bulat([(-0.158, -0.044), (0.158, -0.044), (0.146, 0.044), (-0.146, 0.044)], 0.014, 4)
    inner_g = bulat([(-0.144, -0.036), (0.144, -0.036), (0.136, 0.036), (-0.136, 0.036)], 0.008, 3)
    cor(bm_gb, X_gauge, outer_g, lubang=[inner_g], t0=-0.014, t1=0.010, r0=0.0015, r1=0.0025, n=3)
    _finalize_bm("Dasbor_992_Meter_Bezel", bm_gb, "Krom_Gelap", box_uv_scale=5.0)

    bm_gback = bmesh.new()
    cor(bm_gback, X_gauge, outer_g, t0=-0.020, t1=-0.002, r0=0.0, r1=0.001, n=2)
    _finalize_bm("Dasbor_992_Meter_Back", bm_gback, "Gelap", box_uv_scale=4.0)

    # Active 5-dial GT3 RS cluster display (exact 4:1 ratio: 0.288 m x 0.072 m matching 1024x256!)
    X_gscreen = _frame_facing_driver((dx, 0.786, 0.816), tilt_deg=11.0)
    papan("Dasbor_992_Layar_Meter", X_gscreen, 0.288, 0.072, "Layar_Meter")

    # Iconic proud brushed-aluminum central 9,000 RPM tachometer bezel ring sitting right over center dial!
    bm_tr = bmesh.new()
    n_g = Vector((0.0, -math.cos(math.radians(11.0)), math.sin(math.radians(11.0)))).normalized()
    putar(
        bm_tr,
        X_gscreen(0.0, 0.0, 0.001),
        n_g,
        [(0.0, 0.0320), (0.006, 0.0320), (0.0075, 0.0305), (0.0075, 0.0285), (0.0, 0.0285)],
        seg=36,
        tutup=False,
    )
    _finalize_bm("Dasbor_992_Tach_Ring", bm_tr, "Alumunium", box_uv_scale=4.0)

    # 2E. Iconic Porsche Sport Chrono Stopwatch Pod perched on top center of dashboard (x=0.0, s=0.620, z=0.875)
    sc_center = (0.0, 0.620, 0.875)
    X_sc = _frame_facing_driver(sc_center, tilt_deg=14.0)
    n_sc = Vector((0.0, -math.cos(math.radians(14.0)), math.sin(math.radians(14.0)))).normalized()

    # Sculpted leather blister base seamlessly merging pod into flat top of dashboard (z=0.810..0.908)
    bm_sc_pod = bmesh.new()
    pod_prof = [
        (-0.056, 0.018),
        (-0.044, 0.034),
        (-0.024, 0.041),
        (0.002, 0.042),
        (0.012, 0.039),
    ]
    putar(bm_sc_pod, B(*sc_center), n_sc, pod_prof, seg=28, tutup=True)
    # Fairing pedestal connecting stopwatch barrel smoothly down into dash top at z=0.810
    add_box(bm_sc_pod, B(0.0, 0.608, 0.834), (0.072, 0.074, 0.050), rot_deg=(-12.0, 0.0, 0.0), bev=0.014)
    _finalize_bm("Sport_Chrono_Cowl", bm_sc_pod, "Dasbor", box_uv_scale=15.0)

    # Machined dark-chrome circular stopwatch bezel ring + crisp dark dial + yellow chrono accent ring + red needle
    bm_sc_bz = bmesh.new()
    putar(
        bm_sc_bz,
        B(*sc_center) + n_sc * 0.008,
        n_sc,
        [(0.0, 0.039), (0.010, 0.039), (0.012, 0.0365), (0.012, 0.0325), (0.002, 0.0320)],
        seg=32,
        tutup=False,
    )
    _finalize_bm("Sport_Chrono_Bezel", bm_sc_bz, "Krom_Gelap", box_uv_scale=4.0)

    bm_sc_face = bmesh.new()
    add_cyl(bm_sc_face, B(*sc_center) + n_sc * 0.002, B(*sc_center) + n_sc * 0.011, 0.0328, seg=28)
    _finalize_bm("Sport_Chrono_Dial", bm_sc_face, "Gelap", box_uv_scale=4.0)

    bm_sc_yel = bmesh.new()
    putar(
        bm_sc_yel,
        B(*sc_center) + n_sc * 0.0115,
        n_sc,
        [(0.0, 0.0308), (0.002, 0.0308), (0.002, 0.0278), (0.0, 0.0278)],
        seg=32,
        tutup=False,
    )
    _finalize_bm("Sport_Chrono_Ring_Kuning", bm_sc_yel, "Aksen_Kuning", box_uv_scale=4.0)

    bm_sc_nd = bmesh.new()
    # Red sweep needle pointing cleanly toward 1 o'clock
    add_cyl(bm_sc_nd, X_sc(0.0, 0.0, 0.0125), X_sc(0.012, 0.022, 0.0125), 0.0014, seg=8)
    add_cyl(bm_sc_nd, X_sc(0.0, 0.0, 0.0115), X_sc(0.0, 0.0, 0.0145), 0.0038, seg=14)
    _finalize_bm("Sport_Chrono_Needle", bm_sc_nd, "Aksen_Merah", box_uv_scale=4.0)

    # 2F. Flush-Mounted Horizontal PCM Track Precision Touchscreen (x=0.0, s=0.786, z=0.742) + 5 Physical Toggle Switches
    X_pcm = _frame_facing_driver((0.0, 0.786, 0.744), tilt_deg=8.0)
    bm_pb = bmesh.new()
    pb_out = bulat([(-0.130, -0.066), (0.130, -0.066), (0.130, 0.066), (-0.130, 0.066)], 0.009, 4)
    pb_in = bulat([(-0.118, -0.059), (0.118, -0.059), (0.118, 0.059), (-0.118, 0.059)], 0.004, 3)
    cor(bm_pb, X_pcm, pb_out, lubang=[pb_in], t0=-0.014, t1=0.006, r0=0.0015, r1=0.0022, n=3)
    cor(bm_pb, X_pcm, pb_out, t0=-0.020, t1=-0.001, r0=0.001, r1=0.001, n=2)
    _finalize_bm("Dasbor_992_PCM_Bezel", bm_pb, "Cat_Hitam", box_uv_scale=4.0)

    # Glowing 10.9" horizontal PCM touchscreen (512x256 -> exact 2:1 aspect: 0.236 m x 0.118 m!)
    X_pscreen = _frame_facing_driver((0.0, 0.790, 0.744), tilt_deg=8.0)
    papan("Dasbor_992_Layar_PCM", X_pscreen, 0.236, 0.118, "Layar_Tengah")

    # 5 iconic Porsche 992 physical aluminum/black toggle switches directly below PCM screen (z = 0.676)
    X_tog = _frame_facing_driver((0.0, 0.788, 0.676), tilt_deg=14.0)
    bm_tbar = bmesh.new()
    bm_talu = bmesh.new()
    bm_tled = bmesh.new()
    cor(
        bm_tbar,
        X_tog,
        bulat([(-0.118, -0.013), (0.118, -0.013), (0.118, 0.013), (-0.118, 0.013)], 0.004, 3),
        t0=-0.010,
        t1=0.004,
        r0=0.001,
        r1=0.0015,
        n=2,
    )
    for idx, tx in enumerate((-0.088, -0.044, 0.0, 0.044, 0.088)):
        # Sculpted black toggle paddle base
        add_box(bm_tbar, X_tog(tx, 0.0, 0.007), (0.032, 0.015, 0.014), rot_deg=(14.0, 0.0, 0.0), bev=0.0018)
        # Signature knurled aluminum top rocker lip
        add_box(bm_talu, X_tog(tx, 0.005, 0.012), (0.030, 0.006, 0.005), rot_deg=(14.0, 0.0, 0.0), bev=0.001)
        # Crisp illuminated indicator dot (center hazard/track red, others subtle amber/white)
        if idx == 2:
            add_box(bm_tled, X_tog(tx, -0.004, 0.0145), (0.008, 0.003, 0.002), rot_deg=(14.0, 0.0, 0.0))
    _finalize_bm("Dasbor_992_Toggle_Bar", bm_tbar, "Cat_Hitam", box_uv_scale=4.0)
    _finalize_bm("Dasbor_992_Toggle_Alu", bm_talu, "Alumunium", box_uv_scale=4.0)
    _finalize_bm("Dasbor_992_Toggle_LED", bm_tled, "LED_Merah", box_uv_scale=4.0)

    # Passenger lower-dash Race-Tex knee pad (+X side: x = +0.16..+0.58)
    bm_kp = bmesh.new()
    X_kp = _frame_facing_driver((0.370, 0.768, 0.635), tilt_deg=18.0)
    cor(
        bm_kp,
        X_kp,
        bulat([(-0.195, -0.034), (0.195, -0.034), (0.188, 0.034), (-0.188, 0.034)], 0.014, 4),
        t0=-0.006,
        t1=0.016,
        r0=0.002,
        r1=0.007,
        n=4,
    )
    _finalize_bm("Dasbor_992_Knee_Pad", bm_kp, "Alcantara", box_uv_scale=16.0)


# ================================================================ 3. HIGH SLOPING GT3 CENTER CONSOLE & PDK SHIFTER
def _build_center_console_and_shifter():
    # 3A. Iconic Porsche 992 High Sloping Center Console (rises steeply into lower center dash at s=0.77!)
    # Kept <= 0.104 half-width along seat hip zone (s=1.05..1.65) so zero interference with bucket seats!
    c_stations = [
        (0.765, 0.122, 0.360, 0.628),
        (0.840, 0.116, 0.360, 0.580),
        (0.930, 0.110, 0.360, 0.532),
        (1.040, 0.106, 0.360, 0.506),
        (1.180, 0.104, 0.360, 0.502),
        (1.340, 0.102, 0.360, 0.508),
        (1.520, 0.102, 0.360, 0.514),
        (1.665, 0.098, 0.360, 0.495),
    ]
    c_rows = []
    for s, hw, zlo, zhi in c_stations:
        c_rows.append([
            (-hw - 0.008, s, zlo),
            (-hw, s, zhi - 0.022),
            (-hw + 0.016, s, zhi),
            (hw - 0.016, s, zhi),
            (hw, s, zhi - 0.022),
            (hw + 0.008, s, zlo),
        ])
    loft("Konsol_992_Body", c_rows, "Dasbor", tutup=True, ujung=(True, True), uv=15.0, sudut=38.0)

    # Exposed Gloss Weissach Carbon Center Console Surround Plate conforming to the sloped upper deck!
    cc_rows = []
    for s, hw, zhi in (
        (0.790, 0.100, 0.614),
        (0.865, 0.096, 0.568),
        (0.950, 0.092, 0.526),
        (1.060, 0.090, 0.508),
        (1.220, 0.088, 0.505),
        (1.320, 0.086, 0.508),
    ):
        cc_rows.append([
            (-hw, s, zhi - 0.004),
            (-hw + 0.010, s, zhi + 0.004),
            (0.0, s, zhi + 0.005),
            (hw - 0.010, s, zhi + 0.004),
            (hw, s, zhi - 0.004),
        ])
    loft("Konsol_992_Carbon", cc_rows, "Carbon", uv=8.0, sudut=38.0, tebal=0.005)

    # Race-Tex lateral knee bolsters + red contrast stitching flanking the sloping console bridge (mirror=True)
    bm_kb = bmesh.new()
    bm_ks = bmesh.new()
    X_kb = rangka3(B(0.108, 0.940, 0.492), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)))
    cor(
        bm_kb,
        X_kb,
        bulat([(-0.145, -0.040), (0.145, -0.028), (0.130, 0.032), (-0.135, 0.056)], 0.016, 4),
        t0=-0.005,
        t1=0.014,
        r0=0.002,
        r1=0.006,
        n=4,
    )
    ks_pts = [(0.120, 0.815 + 0.044 * i, 0.550 - 0.009 * i) for i in range(7)]
    _add_tube_work(bm_ks, ks_pts, ellipse_2d(0.0022, 0.0022, 8), closed=False, cap=True)
    _finalize_bm("Konsol_992_Knee_Bolster", bm_kb, "Alcantara", mirror=True, box_uv_scale=16.0)
    _finalize_bm("Konsol_992_Knee_Stitch", bm_ks, "Aksen_Merah", mirror=True, box_uv_scale=4.0)

    # Sloped HVAC / Track Mode Switch Panel ahead of shifter (s = 0.82 .. 0.93)
    X_sw = _frame_facing_driver((0.0, 0.865, 0.576), tilt_deg=56.0)
    bm_swp = bmesh.new()
    bm_swa = bmesh.new()
    cor(
        bm_swp,
        X_sw,
        bulat([(-0.078, -0.052), (0.078, -0.052), (0.078, 0.052), (-0.078, 0.052)], 0.008, 3),
        t0=-0.004,
        t1=0.005,
        r0=0.001,
        r1=0.002,
        n=2,
    )
    # Twin machined aluminum Porsche 992 climate toggle levers + central track-lift / nose-lift buttons
    for sx_a in (-0.052, 0.052):
        add_box(bm_swa, X_sw(sx_a, 0.016, 0.010), (0.020, 0.014, 0.012), rot_deg=(56.0, 0.0, 0.0), bev=0.0018)
        add_box(bm_swa, X_sw(sx_a, -0.022, 0.010), (0.020, 0.014, 0.012), rot_deg=(56.0, 0.0, 0.0), bev=0.0018)
    for bx in (-0.018, 0.018):
        add_box(bm_swp, X_sw(bx, -0.004, 0.009), (0.026, 0.022, 0.008), rot_deg=(56.0, 0.0, 0.0), bev=0.0015)
    _finalize_bm("Konsol_992_Switch_Panel", bm_swp, "Cat_Hitam", box_uv_scale=4.0)
    _finalize_bm("Konsol_992_Switch_Alu", bm_swa, "Alumunium", box_uv_scale=4.0)

    # 3B. GT3 RS Motorsport Manual-Style PDK Shift Lever (x = -0.006, s = 1.035)
    sh_x, sh_s = -0.006, 1.035
    bm_sbz = bmesh.new()
    X_sbz = rangka3(B(sh_x, sh_s, 0.511), Vector((1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)))
    cor(
        bm_sbz,
        X_sbz,
        bulat([(-0.056, -0.068), (0.056, -0.068), (0.054, 0.068), (-0.054, 0.068)], 0.020, 4),
        lubang=[bulat([(-0.045, -0.056), (0.045, -0.056), (0.043, 0.056), (-0.043, 0.056)], 0.016, 4)],
        t0=0.0,
        t1=0.009,
        r0=0.0,
        r1=0.0025,
        n=3,
    )
    _finalize_bm("Shifter_PDK_Bezel", bm_sbz, "Krom_Gelap", box_uv_scale=4.0)

    # Sculpted pleated leather gaiter boot (z = 0.514..0.588) + 4 red motorsport stitch seams
    boot_rows = []
    for zb, rx, ry, wave in (
        (0.514, 0.046, 0.057, 0.000),
        (0.533, 0.040, 0.048, 0.0042),
        (0.553, 0.031, 0.036, -0.0034),
        (0.571, 0.023, 0.027, 0.0028),
        (0.588, 0.014, 0.016, 0.000),
    ):
        ring = []
        for j in range(24):
            a = j * math.tau / 24.0
            ripple = 1.0 + wave * 12.0 * math.cos(4.0 * a)
            ring.append((sh_x + math.cos(a) * rx * ripple, sh_s + math.sin(a) * ry * ripple, zb))
        boot_rows.append(ring)
    loft("Shifter_PDK_Boot", boot_rows, "Kulit_Jok", tutup=True, uv=16.0, sudut=42.0)

    bm_bst = bmesh.new()
    for ang_d in (45.0, 135.0, 225.0, 315.0):
        a = math.radians(ang_d)
        _add_tube_work(
            bm_bst,
            [
                (sh_x + math.cos(a) * 0.045, sh_s + math.sin(a) * 0.056, 0.516),
                (sh_x + math.cos(a) * 0.032, sh_s + math.sin(a) * 0.037, 0.553),
                (sh_x + math.cos(a) * 0.015, sh_s + math.sin(a) * 0.017, 0.588),
            ],
            ellipse_2d(0.0017, 0.0017, 6),
            closed=False,
            cap=True,
        )
    _finalize_bm("Shifter_PDK_Boot_Stitch", bm_bst, "Aksen_Merah", box_uv_scale=4.0)

    # Sculpted Race-Tex PDK track grip handle + machined aluminum trigger & collar + yellow top stripe!
    bm_grip = bmesh.new()
    grip_dir = Vector((0.0, 0.14, 0.99)).normalized()  # angled slightly forward for ergonomic track grab!
    grip_base = B(sh_x, sh_s, 0.586)
    putar(
        bm_grip,
        grip_base,
        grip_dir,
        [
            (0.000, 0.0140),
            (0.014, 0.0155),
            (0.028, 0.0195),
            (0.055, 0.0225),
            (0.082, 0.0238),
            (0.098, 0.0215),
            (0.106, 0.0155),
        ],
        seg=28,
        tutup=True,
    )
    _finalize_bm("Shifter_PDK_Grip", bm_grip, "Alcantara", box_uv_scale=16.0)

    bm_salu = bmesh.new()
    # Machined aluminum lower collar + front detent release button + side trim inlays
    putar(bm_salu, grip_base, grip_dir, [(0.0, 0.0158), (0.014, 0.0168), (0.017, 0.0150)], seg=24, tutup=True)
    add_box(bm_salu, grip_base + grip_dir * 0.068 + Vector((0.0, 0.021, 0.0)), (0.018, 0.009, 0.036), rot_deg=(-8.0, 0.0, 0.0), bev=0.002)
    for sx_i in (-0.022, 0.022):
        add_box(bm_salu, grip_base + grip_dir * 0.058 + Vector((sx_i, 0.0, 0.0)), (0.004, 0.014, 0.052), rot_deg=(-8.0, 0.0, 0.0), bev=0.001)
    _finalize_bm("Shifter_PDK_Alu", bm_salu, "Alumunium", box_uv_scale=4.0)

    # Top gloss black shift cap with bold yellow GT3 RS center stripe
    bm_scap = bmesh.new()
    add_cyl(bm_scap, grip_base + grip_dir * 0.104, grip_base + grip_dir * 0.109, 0.0155, seg=24)
    _finalize_bm("Shifter_PDK_Cap", bm_scap, "Cat_Hitam", box_uv_scale=4.0)

    bm_syel = bmesh.new()
    add_box(bm_syel, grip_base + grip_dir * 0.110, (0.014, 0.005, 0.0025), rot_deg=(-8.0, 0.0, 0.0), bev=0.0005)
    _finalize_bm("Shifter_PDK_Aksen_Kuning", bm_syel, "Aksen_Kuning", box_uv_scale=4.0)

    # 3C. Cupholder & Electronic Parking / Pit-Speed Switches + Padded Race-Tex Center Armrest
    bm_cup = bmesh.new()
    putar(
        bm_cup,
        B(0.0, 1.220, 0.506),
        Vector((0, 0, 1)),
        [(0.0, 0.037), (0.005, 0.037), (0.005, 0.032), (-0.024, 0.031)],
        seg=26,
        tutup=False,
    )
    _finalize_bm("Konsol_992_Cupholder", bm_cup, "Krom_Gelap", box_uv_scale=4.0)

    bm_cbtn = bmesh.new()
    for bx in (-0.042, 0.0, 0.042):
        add_box(bm_cbtn, B(bx, 1.148, 0.511), (0.026, 0.024, 0.007), bev=0.0015)
    _finalize_bm("Konsol_992_Track_Buttons", bm_cbtn, "Plastik_Halus", box_uv_scale=4.0)

    # Race-Tex padded center armrest (s = 1.32 .. 1.65, z = 0.512 .. 0.554) + twin red stitch lines
    bm_arm = bmesh.new()
    X_arm = rangka3(B(0.0, 1.485, 0.512), Vector((1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)))
    cor(
        bm_arm,
        X_arm,
        bulat([(-0.094, -0.160), (0.094, -0.160), (0.088, 0.160), (-0.088, 0.160)], 0.022, 4),
        t0=0.0,
        t1=0.040,
        r0=0.003,
        r1=0.015,
        n=4,
    )
    _finalize_bm("Konsol_992_Armrest", bm_arm, "Alcantara", box_uv_scale=16.0)

    bm_ast = bmesh.new()
    for sx in (-0.064, 0.064):
        _add_tube_work(
            bm_ast,
            [(sx, 1.340, 0.550), (sx, 1.485, 0.552), (sx, 1.630, 0.549)],
            ellipse_2d(0.0023, 0.0023, 8),
            closed=False,
            cap=True,
        )
    _finalize_bm("Konsol_992_Armrest_Stitch", bm_ast, "Aksen_Merah", box_uv_scale=4.0)


# ================================================================ 4. GT3 RS RACE-TEX STEERING WHEEL (LHD x=-0.355!) & PEDALS
def _build_steering_wheel_and_pedals():
    # LHD Driver Side: x = -0.355!
    cx, cs, cz = CABIN_SPEC["driver_x"], 0.965, 0.742
    tilt = math.radians(20.0)
    origin = B(cx, cs, cz)
    u = Vector((1.0, 0.0, 0.0))                                       # 3 o'clock (+X, driver's right)
    v = Vector((0.0, math.sin(tilt), math.cos(tilt))).normalized()    # 12 o'clock (up)
    n = Vector((0.0, -math.cos(tilt), math.sin(tilt))).normalized()   # face toward driver (+s, +z)

    def W(lu, lv, ln=0.0):
        return origin + u * lu + v * lv + n * ln

    R_rim = 0.168
    dish = 0.032

    def rim_xy(theta):
        rx = math.cos(theta) * R_rim
        ry = math.sin(theta) * R_rim
        # Ergonomic flat-bottom Porsche motorsport contour at 6 o'clock
        flat_y = -0.149
        if ry < -0.128:
            t = clamp((-0.128 - ry) / (R_rim - 0.128), 0.0, 1.0)
            ry = ry * (1.0 - t * 0.58) + flat_y * (t * 0.58)
            rx *= (1.0 + 0.030 * t * (1.0 - t))
        return rx, ry

    # 4A. Thick ergonomic Race-Tex steering rim with 10-and-2 sculpted thumb bolsters
    n_seg = 64
    rim_pts = []
    rim_scales = []
    for i in range(n_seg):
        th = i * math.tau / n_seg
        rx, ry = rim_xy(th)
        rim_pts.append(W(rx, ry, dish))
        deg = math.degrees(th) % 360.0
        g1 = math.exp(-((deg - 32.0) / 14.0) ** 2)
        g2 = math.exp(-((deg - 148.0) / 14.0) ** 2)
        bol = 1.0 + 0.18 * (g1 + g2)
        rim_scales.append((0.0178 * bol, 0.0196 * bol))

    bm_rim = bmesh.new()
    add_tube(bm_rim, rim_pts, ellipse_2d(1.0, 1.0, 16), closed=True, cap=False, up_hint=n, scale_list=rim_scales)
    _finalize_bm("Setir_992_Rim_RaceTex", bm_rim, "Alcantara", box_uv_scale=16.0)

    # 4B. Bold Yellow 12-o'clock top centering ring (Aksen_Kuning)
    bm_yel = bmesh.new()
    top_pts = []
    for deg in np.linspace(83.0, 97.0, 13):
        rx, ry = rim_xy(math.radians(deg))
        top_pts.append(W(rx, ry, dish))
    add_tube(bm_yel, top_pts, ellipse_2d(0.0188, 0.0206, 16), closed=False, cap=True, up_hint=n)
    _finalize_bm("Setir_992_Ring_Kuning_12H", bm_yel, "Aksen_Kuning", box_uv_scale=4.0)

    # 4C. Sculpted 3-Spoke Carbon & Machined Aluminum GT3 RS Hub Spokes
    bm_sp_c = bmesh.new()
    bm_sp_a = bmesh.new()
    # Left & Right horizontal spokes (9 & 3 o'clock)
    for sx in (-1.0, 1.0):
        sp_pts = [
            W(sx * 0.048, -0.002, 0.002),
            W(sx * 0.092, -0.004, dish * 0.48),
            W(sx * 0.132, -0.002, dish * 0.85),
            W(sx * 0.160,  0.000, dish),
        ]
        sp_sc = [(0.020, 0.0075), (0.018, 0.007), (0.015, 0.0065), (0.012, 0.006)]
        add_tube(bm_sp_c, sp_pts, rounded_rect_2d(2.0, 2.0, 0.45, 3), closed=False, cap=True, up_hint=n, scale_list=sp_sc)
        # Machined aluminum outer spoke accent trim blade
        sp_a = [W(sx * 0.056, 0.015, 0.008), W(sx * 0.105, 0.014, dish * 0.62), W(sx * 0.152, 0.011, dish * 0.96)]
        add_tube(bm_sp_a, sp_a, ellipse_2d(0.0036, 0.0028, 10), closed=False, cap=True, up_hint=n)

    # Open split-V 6-o'clock Porsche GT motorsport lower spoke
    for sx in (-1.0, 1.0):
        sp_b = [
            W(sx * 0.024, -0.048, 0.002),
            W(sx * 0.028, -0.092, dish * 0.48),
            W(sx * 0.024, -0.134, dish * 0.90),
            W(sx * 0.019, -0.148, dish),
        ]
        add_tube(bm_sp_c, sp_b, rounded_rect_2d(0.013, 0.010, 0.003, 2), closed=False, cap=True, up_hint=n)
        add_cyl(bm_sp_a, W(sx * 0.020, -0.058, 0.010), W(sx * 0.018, -0.136, dish * 0.94), 0.0028, seg=8)
    # Brushed aluminum 6-o'clock cross-bridge bar
    add_cyl(bm_sp_a, W(-0.026, -0.130, dish * 0.88), W(0.026, -0.130, dish * 0.88), 0.0050, seg=10)

    _finalize_bm("Setir_992_Spokes_Carbon", bm_sp_c, "Carbon", box_uv_scale=8.0)
    _finalize_bm("Setir_992_Spokes_Alu", bm_sp_a, "Alumunium", box_uv_scale=4.0)

    # Compact satin-black multifunction thumb scroll/button pods on 9- and 3-o'clock spokes
    bm_sw = bmesh.new()
    for sx in (-1.0, 1.0):
        X_pod = rangka3(W(sx * 0.106, 0.002, dish * 0.58), u, v, n)
        cor(
            bm_sw,
            X_pod,
            bulat([(-0.020, -0.013), (0.020, -0.013), (0.018, 0.013), (-0.018, 0.013)], 0.005, 3),
            t0=-0.004,
            t1=0.007,
            r0=0.001,
            r1=0.002,
            n=2,
        )
    _finalize_bm("Setir_992_Thumb_Pods", bm_sw, "Plastik_Halus", box_uv_scale=4.0)

    # 4D. Central Round Padded Horn Boss + Machined Silver Trim Ring + Authentic Porsche Crest (Crest_Porsche!)
    bm_boss = bmesh.new()
    putar(
        bm_boss,
        W(0.0, 0.0, -0.016),
        n,
        [
            (0.000, 0.056),
            (0.014, 0.058),
            (0.028, 0.056),
            (0.036, 0.048),
            (0.040, 0.032),
        ],
        seg=36,
        tutup=True,
    )
    _finalize_bm("Setir_992_Horn_Boss", bm_boss, "Kulit_Jok", box_uv_scale=15.0)

    bm_hring = bmesh.new()
    putar(
        bm_hring,
        W(0.0, 0.0, 0.018),
        n,
        [(0.0, 0.055), (0.006, 0.055), (0.007, 0.051), (0.001, 0.050)],
        seg=36,
        tutup=False,
    )
    _finalize_bm("Setir_992_Horn_Ring", bm_hring, "Alumunium", box_uv_scale=4.0)

    # Crisp upright Porsche Stuttgart Crest shield centered on the horn boss!
    X_crest = rangka3(W(0.0, 0.002, 0.0255), u, v, n)
    papan("Setir_992_Crest_Porsche", X_crest, 0.036, 0.036, "Crest_Porsche")

    # 4E. FOUR UNMISTAKABLE 992 GT3 RS MOTORSPORT ROTARY CONTROL DIALS!
    # Mounted cleanly on left & right lower wheel arms: DRS (top-left), PASM (bot-left), Drive Mode (top-right), PTV+/TC (bot-right)
    bm_dial_arm = bmesh.new()
    bm_dial_ring = bmesh.new()
    bm_dial_body = bmesh.new()
    bm_dial_red = bmesh.new()
    bm_dial_yel = bmesh.new()
    bm_dial_blu = bmesh.new()
    bm_dial_alu = bmesh.new()

    dial_specs = [
        # (lu, lv, ln, mat_tag)  — symmetric lower-left and lower-right motorsport rotary satellites
        (-0.088, -0.042, dish * 0.62, "blu"),  # DRS / Aero Mode (upper-left)
        (-0.062, -0.092, dish * 0.68, "yel"),  # PASM Damper Rebound/Compression (lower-left)
        ( 0.088, -0.042, dish * 0.62, "red"),  # Drive Mode (Normal / Sport / Track, upper-right)
        ( 0.062, -0.092, dish * 0.68, "alu"),  # PTV+ / ESC / TC Track Dial (lower-right)
    ]
    for d_lu, d_lv, d_ln, tag in dial_specs:
        p_dial = W(d_lu, d_lv, d_ln)
        # Compact anodized mounting strut extending radially from central steering hub
        p_root = W(d_lu * 0.45, d_lv * 0.45, d_ln * 0.25)
        add_cyl(bm_dial_arm, p_root, p_dial - n * 0.006, 0.0065, seg=12)

        # Knurled machined metallic outer rotary dial ring (r = 0.0175 m)
        putar(
            bm_dial_ring,
            p_dial - n * 0.008,
            n,
            [
                (0.000, 0.0165),
                (0.005, 0.0178),
                (0.014, 0.0178),
                (0.017, 0.0162),
                (0.017, 0.0132),
                (0.011, 0.0128),
            ],
            seg=24,
            tutup=False,
        )
        # 12 tiny radial knurling ridges around perimeter of rotary ring for tactile realism
        for k in range(12):
            ang = k * math.tau / 12.0
            kr = u * math.cos(ang) + v * math.sin(ang)
            add_cyl(bm_dial_ring, p_dial + kr * 0.0176 - n * 0.002, p_dial + kr * 0.0176 + n * 0.007, 0.0012, seg=6)

        # Dark recessed face backing
        add_cyl(bm_dial_body, p_dial - n * 0.009, p_dial + n * 0.006, 0.0132, seg=20)

        # Color-coded motorsport mode center button / accent ring
        target_bm = {"red": bm_dial_red, "yel": bm_dial_yel, "blu": bm_dial_blu, "alu": bm_dial_alu}[tag]
        putar(
            target_bm,
            p_dial + n * 0.005,
            n,
            [(0.0, 0.0115), (0.0045, 0.0115), (0.0060, 0.0095)],
            seg=20,
            tutup=True,
        )

    _finalize_bm("Setir_992_Dial_Arms", bm_dial_arm, "Alumunium_Anodized", box_uv_scale=4.0)
    _finalize_bm("Setir_992_Dial_Rings", bm_dial_ring, "Krom_Gelap", box_uv_scale=4.0)
    _finalize_bm("Setir_992_Dial_Faces", bm_dial_body, "Plastik_Halus", box_uv_scale=4.0)
    _finalize_bm("Setir_992_Dial_Mode_Red", bm_dial_red, "Aksen_Merah", box_uv_scale=4.0)
    _finalize_bm("Setir_992_Dial_PASM_Yel", bm_dial_yel, "Aksen_Kuning", box_uv_scale=4.0)
    _finalize_bm("Setir_992_Dial_DRS_Blue", bm_dial_blu, "Kaliper_Biru", box_uv_scale=4.0)
    _finalize_bm("Setir_992_Dial_PTV_Alu", bm_dial_alu, "Alumunium", box_uv_scale=4.0)

    # 4F. Twin Machined Aluminum PDK Paddle Shifters behind 9- & 3-o'clock spokes
    bm_padl = bmesh.new()
    bm_pmark = bmesh.new()
    for sx in (-1.0, 1.0):
        X_pl = rangka3(W(sx * 0.114, 0.026, -0.022), u * sx, v, n)
        p_shape = bulat([
            (-0.017, -0.040), (0.015, -0.032), (0.027, 0.056),
            (0.005, 0.068), (-0.015, 0.044),
        ], 0.007, 4)
        p_cut = bulat([(-0.007, -0.012), (0.008, -0.008), (0.011, 0.028), (-0.005, 0.024)], 0.003, 3)
        cor(bm_padl, X_pl, p_shape, lubang=[p_cut], t0=-0.0025, t1=0.0025, r0=0.0008, r1=0.0008, n=2)
        add_cyl(bm_padl, W(sx * 0.050, 0.008, -0.028), W(sx * 0.106, 0.010, -0.022), 0.0055, seg=10)
        # Subtle red motorsport shift indicator bar at paddle top tip
        add_box(bm_pmark, X_pl(0.008, 0.052, 0.003), (0.012, 0.004, 0.002))
    _finalize_bm("Setir_992_Paddles_PDK", bm_padl, "Alumunium", box_uv_scale=4.0)
    _finalize_bm("Setir_992_Paddles_Aksen", bm_pmark, "Aksen_Merah", box_uv_scale=4.0)

    # 4G. Steering Column Housing & Twin Stalks extending forward into dashboard binnacle
    bm_col = bmesh.new()
    putar(
        bm_col,
        W(0.0, 0.0, -0.016),
        -n,
        [(0.0, 0.050), (0.038, 0.052), (0.056, 0.062), (0.145, 0.064), (0.200, 0.056)],
        seg=24,
        tutup=True,
    )
    for sx in (-1.0, 1.0):
        st_pts = [
            W(sx * 0.048, 0.008, -0.064),
            W(sx * 0.106, 0.020, -0.058),
            W(sx * 0.154, 0.032, -0.048),
        ]
        add_tube(bm_col, st_pts, ellipse_2d(0.0062, 0.0062, 10), closed=False, cap=True, up_hint=v, scale_list=[0.95, 1.05, 1.25])
    _finalize_bm("Setir_992_Kolom", bm_col, "Plastik", box_uv_scale=4.0)

    # 4H. Brushed Aluminum Track Pedal Set in LHD Left Footwell (x ~ -0.355, s = 0.54..0.58)
    # Dead pedal (far left), wide PDK brake pedal (center), floor-hinged Porsche throttle pedal (right)!
    bm_ped = bmesh.new()
    bm_grip = bmesh.new()
    bm_parm = bmesh.new()

    def _add_track_pedal(px, ps, pz, pw, ph, tilt_d, dot_rc):
        Xp = _frame_facing_driver((px, ps, pz), tilt_deg=tilt_d)
        plate = bulat([
            (-pw * 0.50, -ph * 0.50), (pw * 0.50, -ph * 0.50),
            (pw * 0.46, ph * 0.50), (-pw * 0.46, ph * 0.50),
        ], 0.008, 3)
        cor(bm_ped, Xp, plate, t0=-0.003, t1=0.004, r0=0.0008, r1=0.0012, n=2)
        rows_d, cols_d = dot_rc
        n_p = Vector((0.0, -math.cos(math.radians(tilt_d)), math.sin(math.radians(tilt_d)))).normalized()
        for r_i in range(rows_d):
            vy = -ph * 0.34 + (ph * 0.68) * (r_i / max(1, rows_d - 1))
            for c_i in range(cols_d):
                vx = 0.0 if cols_d == 1 else (-pw * 0.25 + (pw * 0.50) * (c_i / (cols_d - 1)))
                add_cyl(bm_grip, Xp(vx, vy, 0.0035), Xp(vx, vy, 0.0065), 0.0048, seg=10)
        return Xp

    # Left motorsport dead pedal / footrest (against left kick panel)
    _add_track_pedal(-0.520, 0.555, 0.340, 0.064, 0.148, 34.0, (5, 2))
    # Wide PDK track brake pedal (centered ahead of driver)
    _add_track_pedal(-0.375, 0.585, 0.348, 0.092, 0.078, 22.0, (3, 4))
    # Iconic floor-hinged Porsche organ-style accelerator pedal (right of brake, hinged cleanly from floor!)
    _add_track_pedal(-0.252, 0.568, 0.335, 0.050, 0.168, 28.0, (6, 2))

    # Suspended brake pedal arm rising behind lower dash
    _add_tube_work(
        bm_parm,
        [(-0.375, 0.578, 0.360), (-0.375, 0.548, 0.455), (-0.375, 0.525, 0.580)],
        rounded_rect_2d(0.014, 0.018, 0.003, 2),
        closed=False,
        cap=True,
    )
    # Floor-mounted hinge block for Porsche organ-style throttle pedal (cleanly above floor_z=0.205!)
    add_box(bm_parm, B(-0.252, 0.612, 0.236), (0.048, 0.044, 0.028), bev=0.004)
    add_cyl(bm_parm, B(-0.252, 0.608, 0.244), B(-0.252, 0.578, 0.285), 0.009, seg=12)

    _finalize_bm("Pedal_Track_Alu", bm_ped, "Pedal_Alu", box_uv_scale=5.0)
    _finalize_bm("Pedal_Track_Grip_Karet", bm_grip, "Karet", box_uv_scale=5.0)
    _finalize_bm("Pedal_Track_Arms", bm_parm, "Alumunium_Anodized", box_uv_scale=4.0)


# ================================================================ 5. TWIN WEISSACH CARBON-SHELL FULL BUCKET SEATS & 6-POINT HARNESSES
def _build_single_weissach_seat(side_name, cx):
    """Build one complete 918/992 GT3 RS exposed carbon-shell full bucket seat + red 6-point racing harness."""
    hip_s = CABIN_SPEC["seat_hip_s"]  # 1.360
    hip_z = CABIN_SPEC["seat_hip_z"]  # 0.315
    rec = math.radians(18.0)

    def back_pt(lx, h, dn=0.0):
        s0 = hip_s + 0.044 + h * math.sin(rec) - dn * math.cos(rec)
        z0 = hip_z + 0.010 + h * math.cos(rec) + dn * math.sin(rec)
        return (cx + lx, s0, z0)

    u_bk = Vector((1.0, 0.0, 0.0))
    v_bk = Vector((0.0, -math.sin(rec), math.cos(rec))).normalized()
    n_bk = Vector((0.0, math.cos(rec), math.sin(rec))).normalized()

    # 5A. Iconic Porsche 918/GT3 RS Exposed Gloss 2x2 Carbon Fiber Full Bucket Monocoque Shell (uv=5.5!)
    shell_stations = [
        ("pan",  -0.34, 0.222, 0.072, -0.024),
        ("pan",  -0.22, 0.232, 0.096, -0.040),
        ("pan",  -0.08, 0.238, 0.112, -0.054),
        ("pan",   0.04, 0.234, 0.114, -0.056),
        ("back",  0.08, 0.228, 0.112, -0.048),
        ("back",  0.20, 0.222, 0.106, -0.054),
        ("back",  0.34, 0.232, 0.100, -0.056),
        ("back",  0.47, 0.244, 0.092, -0.052),  # muscular GT3 RS carbon shoulder wings!
        ("back",  0.56, 0.194, 0.068, -0.044),  # neck taper
        ("back",  0.64, 0.132, 0.044, -0.036),  # integrated high-back headrest
        ("back",  0.70, 0.102, 0.028, -0.026),
        ("back",  0.73, 0.060, 0.012, -0.012),
    ]
    u_sh = np.linspace(-1.0, 1.0, 21)
    shell_rows = []
    for mode, p, hw, wd, cb in shell_stations:
        row = []
        for u in u_sh:
            lx = float(u * hw)
            wing = wd * (abs(u) ** 2.15)
            dome = cb * math.cos(u * math.pi * 0.5)
            if mode == "pan":
                s = hip_s + p
                z = hip_z - 0.014 + dome + wing + 0.034 * clamp((-0.05 - p) / 0.30, 0.0, 1.0)
                row.append((cx + lx, s, z))
            else:
                row.append(back_pt(lx, p, dn=dome + wing))
        shell_rows.append(row)
    loft(f"{side_name}_Shell_Carbon", shell_rows, "Carbon", uv=5.5, sudut=42.0, tebal=0.014)

    # 5B. Sculpted High-Bolster Leather Side Wings (Kulit_Jok) + Subtle Red Shoulder Trim Accents (Aksen_Merah)
    bm_bol = bmesh.new()
    bm_pip = bmesh.new()
    for sx in (-1.0, 1.0):
        bol_path = [
            (cx + sx * 0.188, hip_s - 0.340, hip_z + 0.055),
            (cx + sx * 0.200, hip_s - 0.198, hip_z + 0.066),
            (cx + sx * 0.204, hip_s - 0.038, hip_z + 0.056),
            back_pt(sx * 0.194, 0.12, dn=0.058),
            back_pt(sx * 0.188, 0.28, dn=0.060),
            back_pt(sx * 0.204, 0.44, dn=0.056),
            back_pt(sx * 0.154, 0.56, dn=0.036),
            back_pt(sx * 0.100, 0.66, dn=0.022),
            back_pt(sx * 0.044, 0.718, dn=0.014),
        ]
        bol_sm = catmull(bol_path, 5)
        n_bp = len(bol_sm)
        bol_sc = []
        for idx in range(n_bp):
            t = idx / max(1, n_bp - 1)
            r_s = 0.045 * (1.0 - 0.52 * (t ** 2.2)) * (1.0 + 0.14 * math.sin(t * math.pi))
            bol_sc.append((r_s * 0.92, r_s * 1.18))
        _add_tube_work(
            bm_bol,
            [tuple(p) for p in bol_sm],
            ellipse_2d(1.0, 1.0, 14),
            closed=False,
            cap=True,
            scale_list=bol_sc,
        )

        # Red Weissach motorsport accent piping & shoulder trim line (visible through windshield!)
        pip_path = [
            (cx + sx * 0.168, hip_s - 0.326, hip_z + 0.086),
            (cx + sx * 0.176, hip_s - 0.192, hip_z + 0.096),
            (cx + sx * 0.178, hip_s - 0.030, hip_z + 0.085),
            back_pt(sx * 0.170, 0.13, dn=0.087),
            back_pt(sx * 0.166, 0.29, dn=0.089),
            back_pt(sx * 0.182, 0.45, dn=0.085),
            back_pt(sx * 0.138, 0.57, dn=0.058),
            back_pt(sx * 0.090, 0.67, dn=0.039),
            back_pt(sx * 0.042, 0.718, dn=0.028),
        ]
        _add_tube_work(bm_pip, [tuple(p) for p in catmull(pip_path, 5)], ellipse_2d(0.0040, 0.0040, 8), closed=False, cap=True)

        # Subtle red Weissach shoulder wing bolster inlay matching reference 04_front_high & 07_front!
        X_sh = rangka3(B(*back_pt(sx * 0.178, 0.445, dn=0.068)), u_bk, v_bk, n_bk)
        cor(
            bm_pip,
            X_sh,
            bulat([(-0.022, -0.075), (0.022, -0.075), (0.016, 0.072), (-0.016, 0.072)], 0.008, 3),
            t0=-0.008,
            t1=0.012,
            r0=0.002,
            r1=0.005,
            n=3,
        )

    # Top headrest leather crown bridge
    crown_pts = [
        back_pt(-0.086, 0.680, dn=0.024),
        back_pt(-0.044, 0.718, dn=0.018),
        back_pt( 0.000, 0.726, dn=0.016),
        back_pt( 0.044, 0.718, dn=0.018),
        back_pt( 0.086, 0.680, dn=0.024),
    ]
    _add_tube_work(bm_bol, crown_pts, ellipse_2d(0.024, 0.032, 12), closed=False, cap=True)

    _finalize_bm(f"{side_name}_Bolster_Kulit", bm_bol, "Kulit_Jok", box_uv_scale=15.0)
    _finalize_bm(f"{side_name}_Aksen_Merah", bm_pip, "Aksen_Merah", box_uv_scale=4.0)

    # 5C. Perforated Race-Tex Center Cushion Pads (Alcantara)
    bm_alc = bmesh.new()
    for ls_c, len_s, dz_c in ((-0.292, 0.116, 0.040), (-0.174, 0.114, 0.028), (-0.056, 0.116, 0.014)):
        X_th = rangka3(B(cx, hip_s + ls_c, hip_z + dz_c), Vector((1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)))
        cor(
            bm_alc,
            X_th,
            bulat([(-0.172, -len_s * 0.48), (0.172, -len_s * 0.48), (0.172, len_s * 0.48), (-0.172, len_s * 0.48)], 0.020, 4),
            t0=-0.028,
            t1=0.025,
            r0=0.006,
            r1=0.014,
            n=4,
        )

    for h_c, hw_c, hh_c, dn_c in (
        (0.115, 0.168, 0.100, 0.018),
        (0.222, 0.164, 0.100, 0.022),
        (0.328, 0.168, 0.100, 0.020),
        (0.432, 0.172, 0.096, 0.016),
    ):
        X_br = rangka3(B(*back_pt(0.0, h_c, dn=dn_c)), u_bk, v_bk, n_bk)
        cor(
            bm_alc,
            X_br,
            bulat([(-hw_c, -hh_c * 0.47), (hw_c, -hh_c * 0.47), (hw_c, hh_c * 0.47), (-hw_c, hh_c * 0.47)], 0.018, 4),
            t0=-0.026,
            t1=0.024,
            r0=0.005,
            r1=0.012,
            n=4,
        )

    # Integrated contoured Race-Tex headrest cushion pad
    X_hr = rangka3(B(*back_pt(0.0, 0.625, dn=0.012)), u_bk, v_bk, n_bk)
    cor(
        bm_alc,
        X_hr,
        bulat([(-0.096, -0.074), (0.096, -0.074), (0.074, 0.076), (-0.074, 0.076)], 0.024, 4),
        t0=-0.024,
        t1=0.024,
        r0=0.006,
        r1=0.014,
        n=4,
    )
    _finalize_bm(f"{side_name}_Cushion_RaceTex", bm_alc, "Alcantara", box_uv_scale=16.0)

    # 5D. Twin Beveled Shoulder Harness Pass-Through Eyelets (visible cleanly from front & rear!)
    bm_eye = bmesh.new()
    bm_eyeb = bmesh.new()
    for sx in (-1.0, 1.0):
        X_ey = rangka3(B(*back_pt(sx * 0.076, 0.522, dn=-0.004)), u_bk, v_bk, n_bk)
        ey_out = bulat([(-0.044, -0.022), (0.044, -0.022), (0.038, 0.022), (-0.038, 0.022)], 0.012, 4)
        ey_in = bulat([(-0.031, -0.011), (0.031, -0.011), (0.026, 0.011), (-0.026, 0.011)], 0.006, 3)
        cor(bm_eye, X_ey, ey_out, lubang=[ey_in], t0=-0.042, t1=0.036, r0=0.003, r1=0.003, n=3)
        cor(bm_eyeb, X_ey, ey_in, t0=-0.036, t1=0.028, r0=0.0, r1=0.0, n=2)
    _finalize_bm(f"{side_name}_Harness_Eyelets", bm_eye, "Alumunium_Anodized", box_uv_scale=4.0)
    _finalize_bm(f"{side_name}_Harness_Slot", bm_eyeb, "Gelap", box_uv_scale=4.0)

    # 5E. Red 6-Point Racing Harness Shoulder Straps looping around rollcage harness bar (s=1.720, z=0.720)
    # and draping cleanly through eyelets over the seat shoulders down to machined camlock buckle!
    bm_har = bmesh.new()
    bm_hwd = bmesh.new()
    belt_prof = rounded_rect_2d(0.048, 0.0055, 0.0018, 2)
    s_bar, z_bar = 1.720, 0.720

    for sx in (-1.0, 1.0):
        bar_x = cx + sx * 0.082
        # Wrap loop around horizontal rollcage harness bar (r_bar = 0.020 -> loop radius ~0.024)
        loop_pts = []
        for ang_d in np.linspace(-135.0, 135.0, 11):
            a = math.radians(ang_d)
            loop_pts.append((bar_x, s_bar + math.cos(a) * 0.025, z_bar + math.sin(a) * 0.025))
        _add_tube_work(bm_har, loop_pts, belt_prof, closed=False, cap=True, up_hint=Vector((1, 0, 0)))

        # Continuous red shoulder harness ribbon: harness bar -> eyelet -> front shoulder -> torso -> lap buckle!
        strap_ctrl = [
            (bar_x, s_bar - 0.020, z_bar + 0.016),
            back_pt(sx * 0.078, 0.522, dn=-0.045),
            back_pt(sx * 0.076, 0.522, dn= 0.015),
            back_pt(sx * 0.088, 0.455, dn= 0.048),  # proud red shoulder drape visible through windshield!
            back_pt(sx * 0.092, 0.350, dn= 0.052),
            back_pt(sx * 0.076, 0.215, dn= 0.052),
            back_pt(sx * 0.045, 0.085, dn= 0.058),
            (cx + sx * 0.024, hip_s - 0.068, hip_z + 0.058),
        ]
        strap_sm = [tuple(p) for p in catmull(strap_ctrl, 4)]
        _add_tube_work(bm_har, strap_sm, belt_prof, closed=False, cap=True, up_hint=Vector((1, 0, 0)))

        # Machined aluminum harness length adjuster buckle sitting cleanly on upper chest strap
        p_adj = back_pt(sx * 0.090, 0.370, dn=0.055)
        X_adj = rangka3(B(*p_adj), u_bk, v_bk, n_bk)
        cor(
            bm_hwd,
            X_adj,
            bulat([(-0.028, -0.016), (0.028, -0.016), (0.028, 0.016), (-0.028, 0.016)], 0.004, 3),
            lubang=[bulat([(-0.021, -0.007), (0.021, -0.007), (0.021, 0.007), (-0.021, 0.007)], 0.002, 2)],
            t0=-0.003,
            t1=0.005,
            r0=0.001,
            r1=0.001,
            n=2,
        )

        # Lap belt straps sweeping cleanly from side hip anchor slots into central rotary camlock buckle
        lap_ctrl = [
            (cx + sx * 0.165, hip_s - 0.085, hip_z + 0.052),
            (cx + sx * 0.110, hip_s - 0.082, hip_z + 0.062),
            (cx + sx * 0.032, hip_s - 0.075, hip_z + 0.060),
        ]
        _add_tube_work(bm_har, [tuple(p) for p in catmull(lap_ctrl, 3)],
                       rounded_rect_2d(0.044, 0.005, 0.0015, 2), closed=False, cap=True, up_hint=Vector((0, 1, 0)))

    # Central 6-point motorsport rotary aluminum camlock buckle resting on seat pan center
    cam_pos = B(cx, hip_s - 0.075, hip_z + 0.056)
    putar(
        bm_hwd,
        cam_pos,
        Vector((0.0, 0.18, 0.98)).normalized(),
        [(0.0, 0.028), (0.010, 0.028), (0.013, 0.024), (0.013, 0.016)],
        seg=24,
        tutup=True,
    )
    add_cyl(bm_har, cam_pos + Vector((0, 0.002, 0.012)), cam_pos + Vector((0, 0.003, 0.016)), 0.014, seg=18)

    _finalize_bm(f"{side_name}_Harness_Merah", bm_har, "Aksen_Merah", box_uv_scale=4.0)
    _finalize_bm(f"{side_name}_Harness_Buckles", bm_hwd, "Alumunium", box_uv_scale=4.0)

    # 5F. Anodized Side-Mount Racing Brackets, Slide Rails & Titanium Bolts anchoring seat to floor (z = 0.222)
    bm_br = bmesh.new()
    bm_bt = bmesh.new()
    for sx in (-1.0, 1.0):
        rx_rail = cx + sx * 0.192
        add_box(bm_br, B(rx_rail, hip_s - 0.135, 0.230), (0.030, 0.430, 0.020), bev=0.002)
        X_mb = rangka3(B(rx_rail + sx * 0.022, hip_s - 0.120, 0.272), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((sx, 0, 0)))
        cor(
            bm_br,
            X_mb,
            bulat([(-0.185, -0.040), (0.170, -0.040), (0.142, 0.050), (-0.165, 0.064)], 0.012, 3),
            lubang=[lingkar(-0.058, 0.005, 0.017, 14), lingkar(0.052, 0.002, 0.015, 14)],
            t0=-0.003,
            t1=0.003,
            r0=0.0008,
            r1=0.0008,
            n=2,
        )
        for bs_off in (-0.130, 0.112):
            baut(bm_bt, B(rx_rail + sx * 0.026, hip_s - 0.120 + bs_off, 0.304), Vector((sx, 0, 0)),
                 r=0.0052, h=0.0038, jenis="L", ring=True)
    _finalize_bm(f"{side_name}_Rails_Brackets", bm_br, "Alumunium_Anodized", box_uv_scale=4.0)
    _finalize_bm(f"{side_name}_Baut", bm_bt, "Baut_Titanium", box_uv_scale=4.0)


def _build_seats():
    # LHD: Driver on LEFT (-0.355), Passenger on RIGHT (+0.355)
    _build_single_weissach_seat("Jok_Driver_Kiri", CABIN_SPEC["driver_x"])
    _build_single_weissach_seat("Jok_Penumpang_Kanan", CABIN_SPEC["passenger_x"])


# ================================================================ 6. EXPOSED WEISSACH CARBON REAR HALF ROLL-CAGE
def _build_weissach_rollcage():
    """Authentic 992 GT3 RS bolted CFRP Weissach rear half-cage (Rollcage, uv=6.0, r=0.022 m)
    with CNC anodized billet clamp collars, gusset plates & titanium bolts.
    Guaranteed >= 50 mm clearance from ATAP & SISI and strictly inside s <= 2.260!
    """
    r_main = 0.0220   # 44 mm OD main hoop & rear diagonal strut-tower braces
    r_har = 0.0200    # 40 mm OD horizontal harness bar at z = 0.720
    r_diag = 0.0175   # 35 mm OD diagonal X-bracing & tie bar
    s_hoop = 1.720

    # Strict 50 mm clearance below ATAP & inside SISI cant rail at s = 1.720
    z_top_center = min(_z_roof_safe(0.0, s_hoop, margin=0.074), 1.214)       # outer top 1.236 -> 56 mm below ATAP (1.292)
    x_corner = min(_f(x_roof_rail(s_hoop)) - 0.110, 0.455)                   # outer X 0.477 -> 88 mm inside cant rail (0.565)
    z_top_corner = min(_z_roof_safe(x_corner, s_hoop, margin=0.088), 1.184)  # outer top 1.206 -> 69 mm below ATAP (1.275)
    x_foot = min(_f(x_sisi_body(s_hoop, 0.30)) - 0.275, 0.585)               # bolted cleanly onto floor sill at ±0.585

    hoop_ctrl = [
        ( x_foot,          s_hoop, 0.228),
        ( x_foot - 0.008,  s_hoop, 0.520),
        ( x_foot - 0.015,  s_hoop, 0.720),
        ( x_corner + 0.090, s_hoop, 0.990),
        ( x_corner + 0.018, s_hoop, z_top_corner - 0.022),
        ( x_corner - 0.068, s_hoop, z_top_corner + 0.014),
        ( 0.0,             s_hoop, z_top_center),
        (-x_corner + 0.068, s_hoop, z_top_corner + 0.014),
        (-x_corner - 0.018, s_hoop, z_top_corner - 0.022),
        (-x_corner - 0.090, s_hoop, 0.990),
        (-x_foot + 0.015,  s_hoop, 0.720),
        (-x_foot + 0.008,  s_hoop, 0.520),
        (-x_foot,          s_hoop, 0.228),
    ]
    hoop_pts = [tuple(p) for p in catmull(hoop_ctrl, 5)]

    bm_cage = bmesh.new()
    # 6A. Main Carbon Roll Hoop (r = 0.022 m)
    _add_tube_work(bm_cage, hoop_pts, ellipse_2d(r_main, r_main, 22), closed=False, cap=True)

    # 6B. Horizontal Carbon Harness Bar at z = 0.720 (anchored cleanly into main hoop legs)
    x_har = x_foot - 0.016
    _add_tube_work(
        bm_cage,
        [(-x_har, s_hoop, 0.720), (x_har, s_hoop, 0.720)],
        ellipse_2d(r_har, r_har, 20),
        closed=False,
        cap=True,
    )

    # 6C. Crisp Diagonal X-Bracing inside the Main Hoop
    p_tr = ( x_corner - 0.012, s_hoop, z_top_corner - 0.010)
    p_tl = (-x_corner + 0.012, s_hoop, z_top_corner - 0.010)
    p_br = ( x_foot - 0.010,   s_hoop, 0.340)
    p_bl = (-x_foot + 0.010,   s_hoop, 0.340)
    _add_tube_work(bm_cage, [p_tr, p_bl], ellipse_2d(r_diag, r_diag, 18), closed=False, cap=True)
    _add_tube_work(bm_cage, [p_tl, p_br], ellipse_2d(r_diag, r_diag, 18), closed=False, cap=True)

    # 6D. Twin Angled Rear Diagonal Strut-Tower Braces sweeping back to (x=±0.500, s=2.180, z=0.620)
    # Clearly silhouetted across the iconic teardrop rear quarter windows (01_side_crop.png) & rear fastback glass!
    for sx in (1.0, -1.0):
        db_ctrl = [
            (sx * (x_corner - 0.010), s_hoop + 0.005, z_top_corner - 0.006),
            (sx * 0.468, 1.875, 1.032),
            (sx * 0.484, 2.035, 0.835),
            (sx * 0.500, 2.180, 0.620),
        ]
        _add_tube_work(
            bm_cage,
            [tuple(p) for p in catmull(db_ctrl, 5)],
            ellipse_2d(r_main, r_main, 20),
            closed=False,
            cap=True,
        )

    # 6E. Rear Fastback X-Bracing + Horizontal Rear Strut-Tower Tie Bar (clearly visible through rear glass!)
    r_tl = (-0.468, 1.875, 1.028)
    r_tr = ( 0.468, 1.875, 1.028)
    r_bl = (-0.496, 2.172, 0.638)
    r_br = ( 0.496, 2.172, 0.638)
    _add_tube_work(bm_cage, [r_tr, r_bl], ellipse_2d(r_diag, r_diag, 18), closed=False, cap=True)
    _add_tube_work(bm_cage, [r_tl, r_br], ellipse_2d(r_diag, r_diag, 18), closed=False, cap=True)
    _add_tube_work(bm_cage, [r_bl, r_br], ellipse_2d(r_diag * 1.05, r_diag * 1.05, 18), closed=False, cap=True)

    _finalize_bm("Rollcage_Weissach", bm_cage, "Rollcage", sharp_angle=48.0, box_uv_scale=6.0)

    # 6F. CNC Anodized Billet Mounting Flanges, Clamp Collars, Corner Gusset Plates & Titanium Bolts
    bm_billet = bmesh.new()
    bm_bolts = bmesh.new()

    # 4 Bolted base mounting flanges (2 main hoop floor sills at s=1.720, 2 rear strut towers at s=2.180)
    flange_locs = [
        ( x_foot, s_hoop, 0.222, 0.054, 0.048),
        (-x_foot, s_hoop, 0.222, 0.054, 0.048),
        ( 0.500,  2.180,  0.614, 0.050, 0.044),
        (-0.500,  2.180,  0.614, 0.050, 0.044),
    ]
    for px, ps, pz, hw, hl in flange_locs:
        Xp = rangka3(B(px, ps, pz), Vector((1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)))
        cor(
            bm_billet,
            Xp,
            bulat([(-hw, -hl), (hw, -hl), (hw, hl), (-hw, hl)], 0.010, 3),
            t0=0.0,
            t1=0.008,
            r0=0.0,
            r1=0.0018,
            n=2,
        )
        # Machined vertical clevis collar cuff clamping carbon tube end
        add_cyl(bm_billet, B(px, ps, pz + 0.008), B(px, ps, pz + 0.042), 0.0275, seg=20)
        for bx_o in (-hw * 0.66, hw * 0.66):
            for by_o in (-hl * 0.66, hl * 0.66):
                baut(bm_bolts, Xp(bx_o, by_o, 0.008), Vector((0, 0, 1)), r=0.0048, h=0.0038, jenis="hex", ring=True)

    # CNC machined billet clamp collars at upper hoop / rear-brace junctions, harness bar junctions & X-center nodes
    for sx in (1.0, -1.0):
        # Upper corner main-hoop / rear-brace billet T-clamp sleeve
        p_node = B(sx * (x_corner - 0.010), s_hoop + 0.012, z_top_corner - 0.008)
        d_rear = (B(sx * 0.468, 1.875, 1.032) - p_node).normalized()
        add_cyl(bm_billet, p_node - d_rear * 0.018, p_node + d_rear * 0.046, 0.0275, seg=20)
        baut(bm_bolts, p_node + d_rear * 0.016 + Vector((sx * 0.026, 0, 0)), Vector((sx, 0, 0)), r=0.0042, h=0.003, jenis="L", ring=False)

        # Harness bar end billet clamp cuffs
        add_cyl(bm_billet, B(sx * (x_har - 0.036), s_hoop, 0.720), B(sx * (x_har + 0.004), s_hoop, 0.720), 0.0255, seg=20)

        # Perforated CNC anodized billet corner gusset plates at upper main-hoop bends
        X_gus = rangka3(
            B(sx * (x_corner - 0.024), s_hoop, z_top_corner - 0.046),
            Vector((sx, 0, 0)),
            Vector((0, 0, 1)),
            Vector((0, -1, 0)),
        )
        gus_tri = bulat([(-0.068, 0.046), (0.040, 0.046), (0.054, -0.066)], 0.010, 3)
        cor(
            bm_billet,
            X_gus,
            gus_tri,
            lubang=[lingkar(0.012, 0.008, 0.014, 14)],
            t0=-0.004,
            t1=0.004,
            r0=0.001,
            r1=0.001,
            n=2,
        )

    # Central billet X-junction clamp block inside main hoop & rear fastback X-brace
    add_box(bm_billet, B(0.0, s_hoop, 0.720), (0.068, 0.056, 0.062), bev=0.008)
    add_box(bm_billet, B(0.0, 2.020, 0.836), (0.062, 0.054, 0.056), rot_deg=(-48.0, 0.0, 0.0), bev=0.007)
    for bx_c in (-0.018, 0.018):
        baut(bm_bolts, B(bx_c, s_hoop - 0.028, 0.736), Vector((0, 1, 0)), r=0.0040, h=0.003, jenis="L", ring=False)
        baut(bm_bolts, B(bx_c, s_hoop - 0.028, 0.704), Vector((0, 1, 0)), r=0.0040, h=0.003, jenis="L", ring=False)

    _finalize_bm("Rollcage_Weissach_Flanges", bm_billet, "Alumunium_Anodized", box_uv_scale=4.0)
    _finalize_bm("Rollcage_Weissach_Bolts", bm_bolts, "Baut_Titanium", box_uv_scale=4.0)


# ================================================================ 7. SCULPTED INNER DOOR CARDS + MOTORSPORT PULL-LOOPS
def _build_door_cards():
    """Contoured Porsche 992 GT3 RS inner door cards (s = 0.485..1.645, z = 0.258..0.800), cermin=True."""
    def _x_door(s, z):
        return min(_x_safe(s, z, margin=0.105), 0.718)

    # 7A. Main Sculpted Leather Door Card Shell (Dasbor, cermin=True)
    s_door = np.linspace(0.488, 1.645, 22)
    z_door = np.linspace(0.258, 0.800, 16)
    d_rows = []
    for s in s_door:
        row = []
        t_s = (s - 0.488) / (1.645 - 0.488)
        end_in = 0.018 * (max(0.0, 0.12 - t_s) / 0.12) ** 2 + 0.016 * (max(0.0, t_s - 0.88) / 0.12) ** 2
        z_top_lim = min(_f(z_belt(s)) - 0.026, 0.802)
        for z_raw in z_door:
            z = min(float(z_raw), z_top_lim)
            xw = _x_door(s, z)
            in_arm = float(mulus((s - 0.70) / 0.12) * mulus((1.55 - s) / 0.14))
            arm_bulge = 0.042 * in_arm * math.exp(-((z - 0.512) / 0.050) ** 2)
            in_pock = float(mulus((s - 0.86) / 0.10) * mulus((1.44 - s) / 0.10))
            pock_out = 0.010 * in_pock * math.exp(-((z - 0.355) / 0.046) ** 2)
            top_in = 0.032 * (clamp((z - 0.720) / 0.080, 0.0, 1.0) ** 1.8)
            row.append((min(xw - arm_bulge + pock_out - top_in - end_in, 0.718), float(s), z))
        d_rows.append(row)
    loft("Pintu_Dalam_Utama", d_rows, "Dasbor", uv=15.0, sudut=42.0, cermin=True, tebal=0.007)

    # 7B. Race-Tex Upper Door Card Insert Panel (Alcantara, cermin=True)
    da_rows = []
    for s in np.linspace(0.575, 1.565, 16):
        row = []
        for z in np.linspace(0.562, 0.735, 8):
            xw = _x_door(s, z)
            in_arm = float(mulus((s - 0.70) / 0.12) * mulus((1.55 - s) / 0.14))
            arm_bulge = 0.042 * in_arm * math.exp(-((z - 0.512) / 0.050) ** 2)
            top_in = 0.032 * (clamp((z - 0.720) / 0.080, 0.0, 1.0) ** 1.8)
            row.append((xw - arm_bulge - top_in - 0.009, float(s), float(z)))
        da_rows.append(row)
    loft("Pintu_Dalam_RaceTex", da_rows, "Alcantara", uv=16.0, sudut=45.0, cermin=True, tebal=0.005)

    # 7C. Exposed Gloss Weissach Carbon Horizontal Door Trim Strip (Carbon, cermin=True)
    bm_dc = bmesh.new()
    carb_pts = []
    for t in np.linspace(0.0, 1.0, 18):
        s = 0.560 + 0.990 * t
        z = 0.724 - 0.022 * float(mulus(t))
        xw = _x_door(s, z) - 0.017
        carb_pts.append((xw, s, z))
    _add_tube_work(bm_dc, carb_pts, rounded_rect_2d(0.010, 0.032, 0.003, 2), closed=False, cap=True)
    _finalize_bm("Pintu_Dalam_Carbon_Trim", bm_dc, "Carbon", mirror=True, box_uv_scale=8.0)

    # 7D. Iconic Porsche GT3 RS Motorsport Fabric Door Pull-Loops (Aksen_Merah!) + Anodized Recess Bezels
    bm_loop = bmesh.new()
    bm_lbez = bmesh.new()
    lp_s, lp_z = 0.785, 0.642
    lp_x = _x_door(lp_s, lp_z) - 0.015

    # Machined anodized pull-loop escutcheon bezel embedded into door card
    X_lb = rangka3(B(lp_x, lp_s, lp_z), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0)))
    cor(
        bm_lbez,
        X_lb,
        bulat([(-0.044, -0.022), (0.044, -0.022), (0.040, 0.022), (-0.040, 0.022)], 0.008, 4),
        lubang=[bulat([(-0.028, -0.010), (0.028, -0.010), (0.026, 0.010), (-0.026, 0.010)], 0.004, 3)],
        t0=-0.004,
        t1=0.010,
        r0=0.001,
        r1=0.0025,
        n=2,
    )
    # Power window switch pod on door armrest
    add_box(bm_lbez, B(_x_door(0.920, 0.535) - 0.036, 0.920, 0.538), (0.034, 0.128, 0.014), rot_deg=(4.0, 0.0, 0.0), bev=0.003)

    # Vivid red Porsche GT3 RS woven motorsport fabric pull-strap looping proudly inward and downward!
    loop_ctrl = [
        (lp_x + 0.004, lp_s - 0.018, lp_z + 0.004),
        (lp_x - 0.024, lp_s - 0.008, lp_z - 0.010),
        (lp_x - 0.044, lp_s + 0.022, lp_z - 0.034),
        (lp_x - 0.040, lp_s + 0.054, lp_z - 0.042),
        (lp_x - 0.020, lp_s + 0.042, lp_z - 0.020),
        (lp_x + 0.004, lp_s + 0.018, lp_z + 0.004),
    ]
    _add_tube_work(
        bm_loop,
        [tuple(p) for p in catmull(loop_ctrl, 4)],
        rounded_rect_2d(0.022, 0.0045, 0.0015, 2),
        closed=False,
        cap=True,
        up_hint=Vector((0, 0, 1)),
    )
    # Matching red contrast stitch along door armrest edge
    arm_st = [(_x_door(0.760 + 0.720 * t, 0.532) - 0.046, 0.760 + 0.720 * t, 0.532) for t in np.linspace(0.0, 1.0, 14)]
    _add_tube_work(bm_loop, arm_st, ellipse_2d(0.0028, 0.0028, 8), closed=False, cap=True)

    _finalize_bm("Pintu_Dalam_PullLoop_Merah", bm_loop, "Aksen_Merah", mirror=True, box_uv_scale=4.0)
    _finalize_bm("Pintu_Dalam_Bezel_Switch", bm_lbez, "Alumunium_Anodized", mirror=True, box_uv_scale=4.0)

    # 7E. Lower Acoustic Door Speaker Bezel & Grille + Upper Sail Tweeter Ring (cermin=True)
    bm_sr = bmesh.new()
    bm_sb = bmesh.new()
    bm_sm = bmesh.new()
    sp_s, sp_z = 0.700, 0.362
    sp_pos = B(_x_door(sp_s, sp_z) - 0.006, sp_s, sp_z)
    sp_n = Vector((-1.0, 0.0, 0.0))

    putar(bm_sr, sp_pos, sp_n, [(-0.004, 0.072), (0.008, 0.072), (0.011, 0.066), (0.011, 0.059), (0.002, 0.058)], seg=32, tutup=False)
    add_cyl(bm_sb, sp_pos - sp_n * 0.004, sp_pos + sp_n * 0.003, 0.059, seg=28)
    for rr in (0.020, 0.034, 0.048):
        putar(bm_sm, sp_pos + sp_n * 0.005, sp_n, [(0.0, rr + 0.0020), (0.004, rr + 0.0020), (0.004, rr - 0.0020), (0.0, rr - 0.0020)], seg=28, tutup=False)
    for k in range(6):
        ang = k * math.tau / 6.0
        p_a = sp_pos + sp_n * 0.006 + Vector((0.0, math.cos(ang) * 0.058, math.sin(ang) * 0.058))
        p_b = sp_pos + sp_n * 0.006 - Vector((0.0, math.cos(ang) * 0.058, math.sin(ang) * 0.058))
        add_cyl(bm_sm, p_a, p_b, 0.0019, seg=8)

    tw_s, tw_z = 0.595, 0.730
    tw_pos = B(_x_door(tw_s, tw_z) - 0.018, tw_s, tw_z)
    putar(bm_sr, tw_pos, sp_n, [(-0.003, 0.022), (0.006, 0.022), (0.008, 0.017), (0.002, 0.016)], seg=20, tutup=False)
    add_cyl(bm_sb, tw_pos - sp_n * 0.002, tw_pos + sp_n * 0.004, 0.016, seg=18)

    _finalize_bm("Pintu_Speaker_Ring", bm_sr, "Krom_Gelap", mirror=True, box_uv_scale=4.0)
    _finalize_bm("Pintu_Speaker_Back", bm_sb, "Gelap", mirror=True, box_uv_scale=4.0)
    _finalize_bm("Pintu_Speaker_Grille", bm_sm, "Plastik", mirror=True, box_uv_scale=4.0)


# ================================================================ ENTRY POINT
def semua():
    _build_cabin_tub()
    _build_pillars_headliner_mirror()
    _build_dashboard_992()
    _build_center_console_and_shifter()
    _build_steering_wheel_and_pedals()
    _build_seats()
    _build_weissach_rollcage()
    _build_door_cards()
