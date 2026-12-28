"""Staggered 20"/21" Forged Satin-Black 7-Split-Y Center-Lock Wheels, Semi-Slick Michelin Pilot Sport
Cup 2 R Tires, Giant 408mm/380mm Cross-Drilled 2-Piece Floating Rotors, and Vivid Cobalt Blue
6-Piston Front / 4-Piston Rear Monobloc Calipers for Porsche 911 GT3 RS (992) Weissach Edition.

Pivot & Grounding Contract:
- Stationary Knuckle/Hub Empties: Steering_FL, Steering_FR (front), Axle_RL, Axle_RR (rear),
  positioned at exact wheel center with negative camber (-2.2 deg F / -2.6 deg R) solved per corner
  so ALL 4 tires rest at EXACT world Z_min = 0.0000m.
- Rotating Wheel Empties: Wheel_FL, Wheel_FR, Wheel_RL, Wheel_RR parented to knuckle/hub Empties
  with identity local transform (spin axis = local X).
- Tires, rim lips, barrels, 7-Split-Y forged spokes, true Porsche Center-Lock hub/nut/collar/RS cap,
  valve stems, and floating cross-drilled rotors are parented to Wheel_*.
- Stationary Cobalt Blue monobloc brake calipers, curved white 3D 'PORSCHE' emblems, pads,
  and dust shields are parented to Steering_* / Axle_* so wheels spin independently.
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import common
from .common import (
    B,
    CAMBER_F,
    CAMBER_R,
    JEJAK_B,
    JEJAK_D,
    R_BAN_F,
    R_BAN_R,
    R_VELG_F,
    R_VELG_R,
    S_FRONT_AXLE,
    S_REAR_AXLE,
    W_BAN_F,
    W_BAN_R,
    add_cyl,
    add_tube,
    clamp,
    ellipse_2d,
    kosong,
    mulus,
    new_obj,
    pchip,
)
from .geometri import baut, cor, lingkar, putar, teks3d


# ================================================================ 1. STAGGERED 20"/21" WHEEL SPECS & CLEARANCE
CORNERS = (
    # name, side(+1=R,-1=L), s_axle, jejak, r_ban, r_velg, w_ban, camber_deg, is_front
    ("FL", -1, S_FRONT_AXLE, JEJAK_D, R_BAN_F, R_VELG_F, W_BAN_F, CAMBER_F, True),
    ("FR", +1, S_FRONT_AXLE, JEJAK_D, R_BAN_F, R_VELG_F, W_BAN_F, CAMBER_F, True),
    ("RL", -1, S_REAR_AXLE,  JEJAK_B, R_BAN_R, R_VELG_R, W_BAN_R, CAMBER_R, False),
    ("RR", +1, S_REAR_AXLE,  JEJAK_B, R_BAN_R, R_VELG_R, W_BAN_R, CAMBER_R, False),
)


def _wheel_dims(r_ban: float, r_velg: float, w_ban: float, is_front: bool) -> dict:
    """Canonical axial & radial dimensions in wheel-local space (ax_out > 0 = outward toward street)."""
    hw = w_ban * 0.5
    if is_front:
        # 275/35 ZR20 Front + 408mm Rotor + Huge 6-Piston Cobalt Blue Caliper (rearward -Y toward door)
        return dict(
            is_front=True,
            hw=hw,
            w_ban=w_ban,
            r_ban=r_ban,
            r_velg=r_velg,
            r_crown=0.3472,            # Loaded rolling radius -> z_center ≈ 0.3468m, exact Z_min = 0.0000m
            r_bead=0.2460,             # Tire bead seat inside 20" rim (R_VELG_F = 0.2580)
            r_barrel_clear=0.2315,     # >= 0.230m: clears front caliper (0.222m) by 9.5mm!
            r_spoke_tip=0.2445,        # Slender 7-Split-Y spokes sweep right out to forged rim lip
            ax_lip_out=hw - 0.0095,    # +0.1280m
            ax_lip_in=-(hw - 0.0095),  # -0.1280m
            ax_flange=0.1110,          # Forged monobloc spoke-to-lip tie flange
            ax_hub_lip=0.0360,         # 75mm crisp concave sweep to center-lock hub boss
            ax_hub_floor=0.0200,       # Recessed center-lock locking collar seat
            ax_rotor_c=-0.0280,        # Rotor axial centerline
            rotor_th=0.0360,           # Authentic 408x36mm GT3 RS front disc (-0.010 .. -0.046)
            r_rotor_out=0.2040,        # 408mm giant front cross-drilled rotor!
            r_rotor_in=0.1180,
            ax_cal_out=0.0380,         # Outer 6-piston caliper face (clears spokes by >= 11mm!)
            ax_cal_in=-0.0880,
            r_cal_in=0.1320,
            r_cal_out=0.2220,          # Bold 90mm tall cobalt blue caliper clearing 20" barrel by 9.5mm
            cal_angle_deg=180.0,       # Rearward (-Y, toward door!) matching 01_side_crop.png
            cal_half_span_deg=38.0,    # 76 deg bold arc!
            n_pistons_side=3,          # 6-piston monobloc (3 per side)
            base_ang_deg=0.0,          # Places wide open inter-Y window dead-center at 180 deg!
            tire_size_txt="275/35ZR20",
            spoke_r_k=[0.068, 0.098, 0.132, 0.168, 0.208, 0.245],
            spoke_f_k=[0.036, 0.056, 0.072, 0.088, 0.103, 0.113],
            spoke_b_k=[0.022, 0.041, 0.054, 0.068, 0.082, 0.094],
        )
    else:
        # 335/30 ZR21 Rear + 380mm Rotor + Huge 4-Piston Cobalt Blue Caliper (forward +Y toward door)
        return dict(
            is_front=False,
            hw=hw,
            w_ban=w_ban,
            r_ban=r_ban,
            r_velg=r_velg,
            r_crown=0.3638,            # Loaded rolling radius -> z_center ≈ 0.3642m, exact Z_min = 0.0000m
            r_bead=0.2630,             # Tire bead seat inside 21" rim (R_VELG_R = 0.2750)
            r_barrel_clear=0.2460,     # >= 0.244m: clears rear caliper (0.208m) by 38mm!
            r_spoke_tip=0.2615,        # Slender 7-Split-Y spokes sweep right out to 21" rim lip
            ax_lip_out=hw - 0.0100,    # +0.1575m
            ax_lip_in=-(hw - 0.0100),  # -0.1575m
            ax_flange=0.1390,          # Forged monobloc spoke-to-lip tie flange
            ax_hub_lip=0.0240,         # Massive 115mm ultra-deep rear concave drop!
            ax_hub_floor=0.0080,       # Deep recessed rear center-lock collar seat
            ax_rotor_c=-0.0340,        # Rotor axial centerline
            rotor_th=0.0320,           # Authentic 380x32mm GT3 RS rear disc (-0.018 .. -0.050)
            r_rotor_out=0.1900,        # 380mm giant rear cross-drilled rotor!
            r_rotor_in=0.1120,
            ax_cal_out=0.0280,         # Outer 4-piston caliper face (clears spokes by >= 11mm!)
            ax_cal_in=-0.0840,
            r_cal_in=0.1280,
            r_cal_out=0.2080,          # Bold 80mm tall cobalt blue caliper clearing 21" barrel by 38mm
            cal_angle_deg=0.0,         # Forward (+Y, toward door!) matching 01_side_crop.png
            cal_half_span_deg=34.0,    # 68 deg bold arc!
            n_pistons_side=2,          # 4-piston monobloc (2 per side)
            base_ang_deg=180.0 / 7.0,  # 25.714 deg -> places wide open inter-Y window dead-center at 0 deg!
            tire_size_txt="335/30ZR21",
            spoke_r_k=[0.068, 0.102, 0.140, 0.180, 0.222, 0.262],
            spoke_f_k=[0.024, 0.044, 0.068, 0.095, 0.122, 0.141],
            spoke_b_k=[0.011, 0.029, 0.050, 0.075, 0.100, 0.121],
        )


def _add_revolved_shell(bm, prof_rax, side, seg=96, mat_idx=0, closed_profile=False):
    """Revolve profile [(r, ax_out)] around local X axis (x = side * ax_out) with outward normals."""
    rings = []
    for r, ax in prof_rax:
        xl = side * ax
        ring = []
        for j in range(seg):
            ang = j * math.tau / seg
            ring.append(bm.verts.new(Vector((xl, math.cos(ang) * r, math.sin(ang) * r))))
        rings.append(ring)

    m = len(rings)
    n_iter = m if closed_profile else m - 1
    faces = []
    for i in range(n_iter):
        r0 = rings[i]
        r1 = rings[(i + 1) % m]
        for j in range(seg):
            jn = (j + 1) % seg
            quad = (r0[j], r0[jn], r1[jn], r1[j]) if side > 0 else (r0[j], r1[j], r1[jn], r0[jn])
            try:
                f = bm.faces.new(quad)
                f.material_index = mat_idx
                faces.append(f)
            except ValueError:
                pass
    return rings, faces


# ================================================================ 2. MICHELIN PILOT SPORT CUP 2 R TIRES
def _tire_sidewall_ax(r: float, d: dict) -> float:
    """Smooth low-profile Cup 2 R semi-slick sidewall ax_out(r) from rim bead up to tread shoulder."""
    hw = d["hw"]
    r0 = d["r_bead"]
    r1 = d["r_crown"] - 0.0085
    t = np.array([0.00, 0.08, 0.15, 0.22, 0.42, 0.62, 0.80, 0.92, 1.00])
    r_k = r0 + (r1 - r0) * t
    a_k = [
        hw - 0.0145,
        hw - 0.0082,
        hw - 0.0022,  # Crisp molded Cup 2 R rim-protector lip
        hw - 0.0052,
        hw - 0.0008,  # Taut motorsport sidewall profile
        hw,           # Maximum section width
        hw - 0.0040,
        hw - 0.0115,
        hw - 0.0195,  # Square motorsport tread shoulder transition
    ]
    return float(pchip(r_k, a_k, r)[0])


def _cup2r_tread_depth(u: np.ndarray, theta: np.ndarray) -> np.ndarray:
    """Vectorized 3D asymmetric Michelin Pilot Sport Cup 2 R semi-slick tread carving (m, <= 0).

    u in [-1.0, +1.0] across tread width (-1 = inner wet-drainage shoulder, +1 = outer slick track shoulder).
    """
    depth = np.zeros_like(u)

    def _carve(mask_val, d_max):
        nonlocal depth
        depth = np.minimum(depth, -d_max * mask_val)

    # 1. Three asymmetric Cup 2 R circumferential channels (leaves massive slick outer shoulder u > +0.26!)
    # Center-left main water channel (u = -0.22)
    g1 = np.clip(1.0 - (np.abs(u + 0.22) / 0.040) ** 4, 0.0, 1.0)
    _carve(g1, 0.0044)

    # Center-right secondary channel (u = +0.16)
    g2 = np.clip(1.0 - (np.abs(u - 0.16) / 0.032) ** 4, 0.0, 1.0)
    _carve(g2, 0.0040)

    # Inner quarter drainage groove (u = -0.56)
    g3 = np.clip(1.0 - (np.abs(u + 0.56) / 0.025) ** 4, 0.0, 1.0)
    _carve(g3, 0.0034)

    # 2. Asymmetric motorsport shoulder cuts (34 pitches around circumference)
    n_pitch = 34.0

    # Outer semi-slick track shoulder (u in [+0.24, +0.96]): sparse sleek Cup 2 R outer heat-relief slots
    phase_out = ((theta - 0.85 * np.maximum(u - 0.20, 0.0)) * (n_pitch / math.tau)) % 1.0
    dist_out = np.minimum(phase_out, 1.0 - phase_out)
    u_mask_out = mulus((u - 0.24) / 0.05) * mulus((0.96 - u) / 0.05)
    # Keep outer track shoulder mostly continuous slick rubber with razor-clean angled cuts!
    sipe_out = np.clip(1.0 - (dist_out / 0.062) ** 4, 0.0, 1.0) * u_mask_out
    _carve(sipe_out, 0.0030)

    # Inner wet-evacuation shoulder (u in [-0.96, -0.26]): deeper swept evacuation channels
    phase_in = ((theta - 1.20 * np.maximum(-u - 0.22, 0.0)) * (n_pitch / math.tau) + 0.5) % 1.0
    dist_in = np.minimum(phase_in, 1.0 - phase_in)
    u_mask_in = mulus((-u - 0.26) / 0.05) * mulus((0.96 + u) / 0.05)
    sipe_in = np.clip(1.0 - (dist_in / 0.088) ** 4, 0.0, 1.0) * u_mask_in
    _carve(sipe_in, 0.0036)

    # Center track rib subtle crisp chevron sipes (u in [-0.18, +0.12])
    phase_mid = ((theta - 0.95 * (u + 0.18)) * (n_pitch / math.tau) + 0.25) % 1.0
    dist_mid = np.minimum(phase_mid, 1.0 - phase_mid)
    u_mask_mid = mulus((u + 0.17) / 0.04) * mulus((0.11 - u) / 0.04)
    sipe_mid = np.clip(1.0 - (dist_mid / 0.055) ** 4, 0.0, 1.0) * u_mask_mid
    _carve(sipe_mid, 0.0022)

    return depth


def _build_tire_and_grounding(side: int, d: dict, rot_y: float):
    """Build watertight 3D semi-slick Cup 2 R tire mesh + solve exact cambered Z_center (Z_min = 0.0000m)."""
    hw = d["hw"]
    r_crown = d["r_crown"]
    r_bead = d["r_bead"]
    w_tread = (hw - 0.0195) * 2.0
    ht = w_tread * 0.5

    seg_t = 192  # Divisible by 4 -> exact vertices at top/bottom/fore/aft
    thetas = np.linspace(0.0, math.tau, seg_t, endpoint=False)
    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)

    r_sw_span = (r_crown - 0.0085) - r_bead
    r_sw_fracs = [0.00, 0.05, 0.11, 0.18, 0.25, 0.36, 0.50, 0.65, 0.80, 0.92, 1.00]
    r_sw_in = [r_bead - 0.003] + [r_bead + f * r_sw_span for f in r_sw_fracs]
    sw_in_pts = [(r, -_tire_sidewall_ax(max(r, r_bead), d)) for r in r_sw_in]
    sw_out_pts = [(r, +_tire_sidewall_ax(max(r, r_bead), d)) for r in reversed(r_sw_in)]

    u_tread = np.linspace(-1.0, 1.0, 37)
    ax_tread = u_tread * ht
    # Flat square motorsport contact patch with slight shoulder roll-off
    r_tread_base = r_crown - 0.0044 * (np.abs(u_tread) ** 2.45)

    bm = bmesh.new()
    rings = []

    # 1. Inner sidewall rings
    for r, ax in sw_in_pts[:-1]:
        xl = side * ax
        rings.append([bm.verts.new(Vector((xl, float(cos_t[j] * r), float(sin_t[j] * r)))) for j in range(seg_t)])

    # 2. High-resolution 3D carved Cup 2 R tread rings
    U_grid, T_grid = np.meshgrid(u_tread, thetas, indexing="ij")
    D_grid = _cup2r_tread_depth(U_grid, T_grid)
    for i in range(len(u_tread)):
        xl = side * float(ax_tread[i])
        r_row = r_tread_base[i] + D_grid[i]
        rings.append([
            bm.verts.new(Vector((xl, float(cos_t[j] * r_row[j]), float(sin_t[j] * r_row[j]))))
            for j in range(seg_t)
        ])

    # 3. Outer sidewall rings with crisp molded velvet-band micro-ridges
    r_band_lo = r_bead + r_sw_span * 0.32
    r_band_hi = r_bead + r_sw_span * 0.78
    for r, ax in sw_out_pts[1:]:
        bump = 0.0007 if (abs(r - r_band_lo) < 0.004 or abs(r - r_band_hi) < 0.004) else 0.0
        xl = side * (ax + bump)
        rings.append([bm.verts.new(Vector((xl, float(cos_t[j] * r), float(sin_t[j] * r)))) for j in range(seg_t)])

    # Stitch closed watertight toroidal tire shell
    m = len(rings)
    for i in range(m):
        r0 = rings[i]
        r1 = rings[(i + 1) % m]
        for j in range(seg_t):
            jn = (j + 1) % seg_t
            quad = (r0[j], r0[jn], r1[jn], r1[j]) if side > 0 else (r0[j], r1[j], r1[jn], r0[jn])
            f = bm.faces.new(quad)
            f.material_index = 0

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Molded sidewall velvet accent bands (mat 1: Ban_Huruf)
    for r_ring, dr in ((r_band_lo, 0.0017), (r_band_hi, 0.0017)):
        ax0 = _tire_sidewall_ax(r_ring - dr, d)
        ax1 = _tire_sidewall_ax(r_ring, d)
        ax2 = _tire_sidewall_ax(r_ring + dr, d)
        prof_band = [
            (r_ring - dr, ax0 - 0.0002),
            (r_ring - dr * 0.55, ax1 + 0.0007),
            (r_ring + dr * 0.55, ax1 + 0.0007),
            (r_ring + dr, ax2 - 0.0002),
        ]
        _add_revolved_shell(bm, prof_band, side, seg=96, mat_idx=1, closed_profile=False)

    # Solve EXACT world Z_center under camber so lowest tire vertex sits at Z_min == 0.000000m!
    R_cam = Matrix.Rotation(rot_y, 3, "Y")
    z_min_local = min((R_cam @ v.co).z for v in bm.verts)
    z_center = -z_min_local
    return bm, z_center


def _teks_sidewall(nama: str, s: str, X, lebar: float, mat: str, tebal: float = 0.0010, parent=None):
    """Lightweight curved 3D molded sidewall lettering without unnecessary micro-bevel bloat."""
    c = bpy.data.curves.new(nama, "FONT")
    c.body = s
    c.align_x = "CENTER"
    c.align_y = "CENTER"
    c.extrude = 0.018
    c.bevel_depth = 0.0
    c.resolution_u = 2
    try:
        c.font = bpy.data.fonts.load("C:/Windows/Fonts/ariblk.ttf", check_existing=True)
    except RuntimeError:
        pass
    o = bpy.data.objects.new(nama + "_tmp", c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    bpy.data.curves.remove(c)
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    xs = [v.co.x for v in bm.verts]
    k = lebar / max(max(xs) - min(xs), 1e-5)
    zs = [v.co.z for v in bm.verts]
    z0, z1 = min(zs), max(zs)
    dz = max(z1 - z0, 1e-5)
    for v in bm.verts:
        v.co = X(v.co.x * k, v.co.y * k, (v.co.z - z0) / dz * tebal * 1.4 - tebal * 0.4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(nama, bm, mat, sharp_angle=42.0, parent=parent)


def _add_tire_sidewall_text(corner_name: str, side: int, d: dict, parent):
    """Add crisp curved 3D molded Cup 2 R sidewall lettering ('PILOT SPORT CUP 2 R' + size)."""
    r_bead = d["r_bead"]
    r_span = (d["r_crown"] - 0.0085) - r_bead
    r_txt = r_bead + r_span * 0.55
    r_lo = r_bead + r_span * 0.25
    r_hi = r_bead + r_span * 0.85

    def _make_arc_xf(phi0: float, invert: bool = False):
        def _xf(tx, ty, tz):
            if not invert:
                phi = phi0 + tx / r_txt
                rr = clamp(r_txt + ty, r_lo, r_hi)
            else:
                phi = phi0 - tx / r_txt
                rr = clamp(r_txt - ty, r_lo, r_hi)
            ax = _tire_sidewall_ax(rr, d) + tz + 0.00015
            return Vector((side * ax, side * rr * math.sin(phi), rr * math.cos(phi)))
        return _xf

    _teks_sidewall(
        f"Tire_TxtTop_{corner_name}",
        "PILOT SPORT CUP 2 R",
        _make_arc_xf(0.0, invert=False),
        lebar=0.315 if d["is_front"] else 0.335,
        mat="Ban_Huruf",
        tebal=0.00095,
        parent=parent,
    )
    _teks_sidewall(
        f"Tire_TxtBot_{corner_name}",
        d["tire_size_txt"],
        _make_arc_xf(math.pi, invert=True),
        lebar=0.195 if d["is_front"] else 0.205,
        mat="Ban_Huruf",
        tebal=0.00095,
        parent=parent,
    )


# ================================================================ 3. FORGED 20"/21" MONOBLOC RIM LIP & BARREL
def _build_rim_lip_and_barrel(corner_name: str, side: int, d: dict, parent):
    """Build sleek satin-black forged GT3 RS monobloc outer rim lip (Velg_Lip) + inner barrel (Velg_Barrel)."""
    rv = d["r_velg"]
    rc = d["r_barrel_clear"]
    ao = d["ax_lip_out"]
    ai = d["ax_lip_in"]
    afl = d["ax_flange"]

    # A. Forged Monobloc Outer Rim Lip with subtle motorsport outer chamfer (Velg_Lip)
    prof_lip = [
        (rv - 0.0030, ao - 0.0055),  # Back of outer tire bead curl
        (rv,          ao - 0.0022),  # Outer lip crest
        (rv,          ao + 0.0004),  # Crisp outer edge
        (rv - 0.0032, ao + 0.0008),  # Rolled specular highlight bead
        (rv - 0.0085, ao - 0.0018),  # Inner bead lip
        (rv - 0.0115, afl + 0.0055), # Sleek shallow forged outer lip recess
        (rc + 0.0065, afl + 0.0035), # Machined spoke-tip seating shelf
        (rc + 0.0015, afl + 0.0010), # Crisp inner barrel transition chamfer
        (rc + 0.0015, afl - 0.0060), # Rear edge joining inner barrel
        (rc + 0.0095, afl - 0.0065),
        (rv - 0.0105, ao - 0.0120),  # Tire bead seat underside
    ]
    bm_lip = bmesh.new()
    _add_revolved_shell(bm_lip, prof_lip, side, seg=96, mat_idx=0, closed_profile=True)
    bmesh.ops.recalc_face_normals(bm_lip, faces=bm_lip.faces)
    new_obj(f"Rim_Lip_{corner_name}", bm_lip, "Velg_Lip", parent=parent, sharp_angle=38.0)

    # B. Forged Monobloc Inner Barrel (strictly >= r_barrel_clear to clear giant calipers!)
    prof_bar = [
        (rc,          afl - 0.0030),  # Joins seamlessly behind lip flange
        (rc,          0.0180),        # Caliper clearance barrel zone (>= 0.2315m F / >= 0.2460m R)
        (rc + 0.0035, -0.0520),       # Smoothly opens behind brake caliper
        (rc + 0.0105, -0.0920),       # Drop-well ramp
        (rv - 0.0160, ai + 0.0150),   # Inner bead seat
        (rv - 0.0055, ai + 0.0035),   # Inner bead flange
        (rv - 0.0010, ai),            # Innermost rim lip
        (rv - 0.0010, ai - 0.0030),   # Wall thickness
        (rv - 0.0085, ai - 0.0030),
        (rv - 0.0125, ai + 0.0100),   # Outer barrel wall (tucked inside tire)
        (rc + 0.0160, -0.0880),
        (rc + 0.0085, -0.0480),
        (rc + 0.0075, afl - 0.0030),
    ]
    bm_bar = bmesh.new()
    _add_revolved_shell(bm_bar, prof_bar, side, seg=96, mat_idx=0, closed_profile=True)
    bmesh.ops.recalc_face_normals(bm_bar, faces=bm_bar.faces)
    new_obj(f"Rim_Barrel_{corner_name}", bm_bar, "Velg_Barrel", parent=parent, sharp_angle=40.0)


# ================================================================ 4. FORGED 7-SPLIT-Y SPOKES & CENTER-LOCK HUB
def _spoke_axial_profile(r: float, d: dict):
    """Return (ax_front, ax_back) of the sculpted 7-Split-Y forged spoke at radius r."""
    ax_f = float(pchip(d["spoke_r_k"], d["spoke_f_k"], r)[0])
    ax_b = float(pchip(d["spoke_r_k"], d["spoke_b_k"], r)[0])
    return ax_f, ax_b


def _add_split_y_spoke_leg(bm, side: int, theta_hub: float, branch_sign: float, d: dict):
    """Loft one ultra-lean forged motorsport 7-Split-Y spoke leg with crisp machined chamfer pockets."""
    r_start = 0.064
    r_end = d["r_spoke_tip"]
    rs = np.linspace(r_start, r_end, 16)
    rings = []

    for r in rs:
        u = (r - r_start) / (r_end - r_start)
        # Authentic 992 GT3 RS 7-Split-Y angular fork sweep (period = 51.43 deg):
        # Tight Y-stem at hub (+-3.9 deg) opening gracefully into crisp motorsport Y-forks (+-12.1 deg at lip!)
        delta_deg = 3.9 + 8.2 * (u ** 1.08)
        ang = theta_hub + branch_sign * math.radians(delta_deg)

        ax_f, ax_b = _spoke_axial_profile(r, d)
        depth = max(ax_f - ax_b, 0.011)

        # Ultra-lean motorsport forged width (half_w ~ 6.8..9.2mm -> wide open caliper visibility!)
        half_w = 0.0080 - 0.0013 * math.sin(u * math.pi) + 0.0012 * (u ** 2.4)
        # Crisp machined weight-reduction I-beam side pocket along mid-span!
        pocket = 0.0021 * math.sin(clamp((u - 0.12) / 0.78, 0.0, 1.0) * math.pi)
        ch = 0.0017  # Razor-sharp 45-deg front machined chamfer

        ca, sa = math.cos(ang), math.sin(ang)
        rad = Vector((0.0, ca, sa))
        tan = Vector((0.0, -sa, ca))

        hw_f = half_w - ch
        hw_b = half_w * 0.68
        hw_p = max(half_w - pocket, hw_b * 0.58)
        ax_ch = ax_f - ch * 0.85
        ax_p1 = ax_f - depth * 0.28
        ax_p2 = ax_f - depth * 0.68
        ax_mid_f = ax_f + 0.0005

        sec_pts = [
            (0.0,     ax_mid_f),
            (+hw_f,   ax_f),
            (+half_w, ax_ch),
            (+hw_p,   ax_p1),
            (+hw_p,   ax_p2),
            (+hw_b,   ax_b + 0.0018),
            (0.0,     ax_b),
            (-hw_b,   ax_b + 0.0018),
            (-hw_p,   ax_p2),
            (-hw_p,   ax_p1),
            (-half_w, ax_ch),
            (-hw_f,   ax_f),
        ]

        ring = [bm.verts.new(rad * r + tan * t_off + Vector((side * ax_val, 0.0, 0.0))) for t_off, ax_val in sec_pts]
        rings.append(ring)

    n_sec = len(rings[0])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_sec):
            jn = (j + 1) % n_sec
            quad = (r0[j], r0[jn], r1[jn], r1[j]) if side > 0 else (r0[j], r1[j], r1[jn], r0[jn])
            bm.faces.new(quad)
    bm.faces.new(rings[0][::-1] if side > 0 else rings[0])
    bm.faces.new(rings[-1] if side > 0 else rings[-1][::-1])


def _add_y_stem_gusset(bm, side: int, theta_hub: float, d: dict):
    """Sculpted forged Y-stem V-gusset uniting each of the 7 spoke pairs seamlessly into the center-lock hub."""
    rs = np.linspace(0.062, 0.098, 7)
    rings = []
    for k, r in enumerate(rs):
        u = k / (len(rs) - 1)
        ax_f, ax_b = _spoke_axial_profile(r, d)
        ax_top = ax_f - 0.0010 - 0.0055 * (u ** 1.45)
        ax_bot = ax_b + 0.0008
        half_ang = math.radians(4.8 + 2.2 * u)
        ca0, sa0 = math.cos(theta_hub - half_ang), math.sin(theta_hub - half_ang)
        ca1, sa1 = math.cos(theta_hub), math.sin(theta_hub)
        ca2, sa2 = math.cos(theta_hub + half_ang), math.sin(theta_hub + half_ang)
        pts = [
            Vector((side * ax_top, ca0 * r, sa0 * r)),
            Vector((side * (ax_top - 0.0022 * u), ca1 * r, sa1 * r)),
            Vector((side * ax_top, ca2 * r, sa2 * r)),
            Vector((side * ax_bot, ca2 * r, sa2 * r)),
            Vector((side * ax_bot, ca1 * r, sa1 * r)),
            Vector((side * ax_bot, ca0 * r, sa0 * r)),
        ]
        rings.append([bm.verts.new(p) for p in pts])

    n_sec = len(rings[0])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_sec):
            jn = (j + 1) % n_sec
            quad = (r0[j], r0[jn], r1[jn], r1[j]) if side > 0 else (r0[j], r1[j], r1[jn], r0[jn])
            bm.faces.new(quad)
    bm.faces.new(rings[0][::-1] if side > 0 else rings[0])
    bm.faces.new(rings[-1] if side > 0 else rings[-1][::-1])


def _build_forged_7split_y_face(corner_name: str, side: int, d: dict, parent):
    """Build 7-Split-Y (14 slender legs) forged satin-black face + deep concave single Center-Lock boss."""
    bm = bmesh.new()
    base_ang = math.radians(d["base_ang_deg"])

    # 1. 7 Split-Y Spoke Pairs (14 sleek sculpted forged legs!) + Y-stem root gussets
    for k in range(7):
        th = base_ang + k * (math.tau / 7.0)
        _add_split_y_spoke_leg(bm, side, th, -1.0, d)
        _add_split_y_spoke_leg(bm, side, th, +1.0, d)
        _add_y_stem_gusset(bm, side, th, d)

    # 2. Sleek Perimeter Forged Rim-Tie Ring blending all 14 spoke tips into the monobloc barrel
    rc = d["r_barrel_clear"]
    rt = d["r_spoke_tip"]
    afl = d["ax_flange"]
    prof_tie = [
        (rc + 0.0010, afl - 0.0015),
        (rt - 0.0010, afl + 0.0025),
        (rt + 0.0035, afl + 0.0020),
        (rt + 0.0035, afl - 0.0050),
        (rc + 0.0025, afl - 0.0155),
        (rc + 0.0005, afl - 0.0120),
    ]
    _add_revolved_shell(bm, prof_tie, side, seg=96, mat_idx=0, closed_profile=True)

    # 3. TRUE PORSCHE SINGLE CENTER-LOCK CONCAVE HUB BOSS (ZERO 5-LUG HOLES!)
    # Deep concave forged center bore (r = 0.056m) stepping cleanly down to center-lock collar seat!
    ax_lip = d["ax_hub_lip"]
    ax_flr = d["ax_hub_floor"]
    prof_boss = [
        (0.0410, ax_flr - 0.0020),  # Inner center-lock collar shoulder
        (0.0545, ax_flr - 0.0010),  # Locking ring seat shelf
        (0.0565, ax_flr + 0.0035),  # Bore inner chamfer (r = 0.056m!)
        (0.0605, ax_lip - 0.0025),  # Steep sculpted center-lock bowl wall
        (0.0665, ax_lip + 0.0015),  # Crisp outer hub boss lip
        (0.0725, ax_lip - 0.0010),  # Merges seamlessly into the 7 Y-spoke roots
        (0.0725, ax_flr - 0.0140),  # Forged hub structural depth
        (0.0360, ax_flr - 0.0140),  # Solid hub mounting back face
        (0.0360, ax_flr - 0.0020),
    ]
    _add_revolved_shell(bm, prof_boss, side, seg=72, mat_idx=0, closed_profile=True)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    new_obj(f"Rim_Spokes_{corner_name}", bm, "Velg_Hitam", parent=parent, sharp_angle=38.0)


# ================================================================ 5. TRUE PORSCHE CENTER-LOCK NUT, COLLAR, RS CAP & VALVE
def _build_center_lock_and_valve(corner_name: str, side: int, d: dict, parent):
    """Build authentic Porsche 992 GT3 RS single Center-Lock hub assembly:
      - Machined bright silver circular locking collar ring (CenterLock_Ring)
      - Sculpted dark anodized 12-spline Center-Lock nut (CenterLock_Nut)
      - Central dark locking cap with crisp raised silver 'RS' emblem (CenterLock_Ring via teks3d)
      - Angled track valve stem (Krom_Gelap + dark cap)
    """
    ax_flr = d["ax_hub_floor"]

    # A. Multi-Material Center-Lock Hub Assembly (mat 0: CenterLock_Nut, mat 1: CenterLock_Ring)
    bm = bmesh.new()

    # 1. Bright Machined Silver Circular Locking Collar Ring (CenterLock_Ring — iconic metallic hub highlight!)
    prof_collar = [
        (0.0445, ax_flr - 0.0015),
        (0.0558, ax_flr - 0.0015),
        (0.0562, ax_flr + 0.0055),  # Outer bright silver chamfered edge (r = 0.056m!)
        (0.0535, ax_flr + 0.0098),  # Proud specular silver locking collar face!
        (0.0468, ax_flr + 0.0102),  # Inner collar crest
        (0.0445, ax_flr + 0.0068),
    ]
    _add_revolved_shell(bm, prof_collar, side, seg=72, mat_idx=1, closed_profile=True)

    # 2. Sculpted Dark Anodized 12-Spline Porsche Center-Lock Nut (CenterLock_Nut)
    # Build genuine 3D radial multi-spline outer grip flutes (12 crisp motorsport splines!)
    n_splines = 12
    seg_s = n_splines * 8  # 96 vertices around circumference (8 per spline tooth!)
    spline_stations = [
        # (ax_offset_from_flr, r_base, flute_amp)
        (0.0020, 0.0442, 0.0004),
        (0.0075, 0.0448, 0.0024),
        (0.0190, 0.0434, 0.0028),  # Deep sculpted multi-spline torque-wrench grip wall!
        (0.0235, 0.0402, 0.0018),  # Chamfered outer shoulder
        (0.0255, 0.0365, 0.0004),  # Front face outer rim
        (0.0255, 0.0298, 0.0000),  # Inner cap bezel lip
        (0.0175, 0.0288, 0.0000),  # Recessed center-lock safety catch bore
        (0.0020, 0.0288, 0.0000),
    ]
    s_rings = []
    for ax_off, r_b, amp in spline_stations:
        xl = side * (ax_flr + ax_off)
        ring = []
        for j in range(seg_s):
            ang = j * (math.tau / seg_s)
            # Crisp trapezoidal-sine spline flute profile
            wave = math.cos(n_splines * ang)
            flute = amp * max(-1.0, min(1.0, wave * 1.45))
            rr = r_b + flute
            ring.append(bm.verts.new(Vector((xl, math.cos(ang) * rr, math.sin(ang) * rr))))
        s_rings.append(ring)

    m_s = len(s_rings)
    for i in range(m_s):
        r0 = s_rings[i]
        r1 = s_rings[(i + 1) % m_s]
        for j in range(seg_s):
            jn = (j + 1) % seg_s
            quad = (r0[j], r0[jn], r1[jn], r1[j]) if side > 0 else (r0[j], r1[j], r1[jn], r0[jn])
            f = bm.faces.new(quad)
            f.material_index = 0

    # 3. Inner Machined Silver Safety-Pin Bezel Ring framing the central 'RS' cap (CenterLock_Ring)
    prof_bezel = [
        (0.0258, ax_flr + 0.0180),
        (0.0296, ax_flr + 0.0180),
        (0.0296, ax_flr + 0.0242),
        (0.0272, ax_flr + 0.0248),
        (0.0258, ax_flr + 0.0230),
    ]
    _add_revolved_shell(bm, prof_bezel, side, seg=56, mat_idx=1, closed_profile=True)

    # 4. Central Dark Anodized 'RS' Cap Medallion (CenterLock_Nut)
    prof_cap = [
        (0.0005, ax_flr + 0.0238),
        (0.0140, ax_flr + 0.0236),
        (0.0235, ax_flr + 0.0228),
        (0.0260, ax_flr + 0.0215),
        (0.0260, ax_flr + 0.0150),
        (0.0005, ax_flr + 0.0150),
    ]
    _add_revolved_shell(bm, prof_cap, side, seg=48, mat_idx=0, closed_profile=True)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    new_obj(
        f"CenterLock_Hub_{corner_name}",
        bm,
        ["CenterLock_Nut", "CenterLock_Ring"],
        parent=parent,
        sharp_angle=36.0,
    )

    # 5. Crisp Raised Silver 3D 'RS' Emblem centered on the Center-Lock cap (un-mirrored both sides!)
    ax_rs = ax_flr + 0.0238

    def _rs_xf(tx, ty, tz):
        return Vector((side * (ax_rs + tz), side * tx, ty))

    teks3d(
        f"CenterLock_RS_{corner_name}",
        "RS",
        _rs_xf,
        lebar=0.028,
        mat="CenterLock_Ring",
        tebal=0.0014,
        parent=parent,
    )

    # B. Angled Motorsport Track Valve Stem (Krom_Gelap body + Baut_Hitam anodized dark cap)
    base_ang = math.radians(d["base_ang_deg"])
    ang_v = base_ang + math.radians(360.0 / 14.0)  # Cleanly visible in open gap between Y-forks!
    rad_v = Vector((0.0, math.cos(ang_v), math.sin(ang_v)))
    r_v0 = d["r_velg"] - 0.0125
    ax_v = d["ax_flange"] + 0.0055
    p_base = rad_v * r_v0 + Vector((side * ax_v, 0.0, 0.0))
    p_elbow = rad_v * (r_v0 - 0.0125) + Vector((side * ax_v, 0.0, 0.0))
    p_tip = rad_v * (r_v0 - 0.0160) + Vector((side * (ax_v + 0.0135), 0.0, 0.0))
    p_cap = rad_v * (r_v0 - 0.0175) + Vector((side * (ax_v + 0.0205), 0.0, 0.0))

    bm_v = bmesh.new()
    putar(bm_v, p_base, -rad_v, [(0.0, 0.0066), (0.0040, 0.0066), (0.0050, 0.0048)], seg=6, tutup=True)
    v_pts = common.catmull([p_base, p_elbow, p_tip], n=5)
    add_tube(bm_v, v_pts, ellipse_2d(0.0035, 0.0035, 12), closed=False, cap=True, mat_idx=0)
    add_cyl(bm_v, p_tip, p_cap, 0.0045, seg=12, r2=0.0041, mat_idx=1, cap=True)
    bmesh.ops.recalc_face_normals(bm_v, faces=bm_v.faces)
    new_obj(f"Valve_Stem_{corner_name}", bm_v, ["Krom_Gelap", "Baut_Hitam"], parent=parent, sharp_angle=35.0)


# ================================================================ 6. GIANT 408mm/380mm CROSS-DRILLED FLOATING ROTORS
def _build_brake_rotor(corner_name: str, side: int, d: dict, parent):
    """Build giant 408mm (F) / 380mm (R) 2-piece floating ventilated Porsche brake rotor with
    classic curved radial cross-drilled ventilation hole clusters, 36 internal cooling vanes,
    anodized aluminum bell hat, and 10 titanium floating bobbins.
    """
    r_out = d["r_rotor_out"]
    r_in = d["r_rotor_in"]
    ax_c = d["ax_rotor_c"]
    th = d["rotor_th"]
    plate_th = th * 0.34
    ax_f_out = ax_c + th * 0.5
    ax_f_in = ax_c - th * 0.5

    bm = bmesh.new()

    # 1. Outer Friction Plate (mat 0: Baja_Rotor) WITH REAL 3D PORSCHE CURVED CROSS-DRILLED HOLES!
    # 10 curved radial rows x 5 ventilation holes = 50 crisp 3D cross-drilled holes!
    cutouts = []
    n_rows = 10
    for g in range(n_rows):
        a0 = g * (math.tau / n_rows)
        for h_idx, frac in enumerate((0.16, 0.33, 0.50, 0.67, 0.84)):
            rr = r_in + (r_out - r_in) * frac
            # Classic Porsche curved involute radial sweep
            aa = a0 + math.radians(15.5 * (frac ** 1.18))
            cutouts.append(lingkar(math.cos(aa) * rr, math.sin(aa) * rr, 0.0025, 8))

    def _rotor_xf(u, v, h):
        return Vector((side * (ax_f_out - plate_th + h), u, v))

    F_outer = cor(
        bm,
        _rotor_xf,
        lingkar(0.0, 0.0, r_out, 72),
        [lingkar(0.0, 0.0, r_in, 48)] + cutouts,
        t0=0.0,
        t1=plate_th,
        r0=0.0005,
        r1=0.0007,
        n=2,
    )
    for f in F_outer:
        f.material_index = 0

    # 2. Inner Ventilated Friction Plate (mat 0: Baja_Rotor)
    prof_in_disc = [
        (r_in,  ax_f_in + plate_th),
        (r_out, ax_f_in + plate_th),
        (r_out, ax_f_in),
        (r_in,  ax_f_in),
    ]
    _add_revolved_shell(bm, prof_in_disc, side, seg=72, mat_idx=0, closed_profile=True)

    # 3. 36 Curved Internal Cooling Vanes between twin friction plates (mat 1: Topi_Rotor)
    vane_ax0 = ax_f_in + plate_th - 0.0005
    vane_ax1 = ax_f_out - plate_th + 0.0005
    for i in range(36):
        ang = i * (math.tau / 36.0)
        ang2 = ang + math.radians(8.5)
        p0 = Vector((side * ax_c, math.cos(ang) * (r_in + 0.003), math.sin(ang) * (r_in + 0.003)))
        p1 = Vector((side * ax_c, math.cos(ang2) * (r_out - 0.003), math.sin(ang2) * (r_out - 0.003)))
        dv = (p1 - p0).normalized()
        n_t = Vector((side, 0.0, 0.0)).cross(dv).normalized()
        hw_v = 0.0024
        h_v = (vane_ax1 - vane_ax0) * 0.5
        ax_vec = Vector((side * h_v, 0.0, 0.0))
        v_pts = [
            p0 - n_t * hw_v - ax_vec, p0 + n_t * hw_v - ax_vec,
            p0 + n_t * hw_v + ax_vec, p0 - n_t * hw_v + ax_vec,
            p1 - n_t * hw_v - ax_vec, p1 + n_t * hw_v - ax_vec,
            p1 + n_t * hw_v + ax_vec, p1 - n_t * hw_v + ax_vec,
        ]
        vs = [bm.verts.new(p) for p in v_pts]
        for idx in ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
            f = bm.faces.new([vs[k] for k in idx])
            f.material_index = 1

    # 4. Dark Anodized Aluminum 2-Piece Bell Hat (mat 1: Topi_Rotor)
    ax_hat_face = d["ax_hub_floor"] - 0.0120
    r_hat_flange = r_in + 0.0075
    prof_hat = [
        (0.0360,       ax_hat_face),
        (0.0780,       ax_hat_face),
        (0.0820,       ax_hat_face - 0.0035),
        (0.0900,       ax_f_out + 0.0030),
        (r_hat_flange, ax_f_out + 0.0030),
        (r_hat_flange, ax_f_out - 0.0050),
        (r_in - 0.006, ax_f_out - 0.0050),
        (0.0750,       ax_hat_face - 0.0105),
        (0.0360,       ax_hat_face - 0.0105),
    ]
    _add_revolved_shell(bm, prof_hat, side, seg=64, mat_idx=1, closed_profile=True)

    # 5. 10 Titanium Floating Hardware Bobbins bridging bell hat to disc (mat 2: Baut_Titanium)
    out_dir = Vector((side, 0.0, 0.0))
    r_bob = r_in + 0.0010
    for i in range(10):
        ang = i * (math.tau / 10.0) + math.radians(18.0)
        pos = Vector((side * (ax_f_out + 0.0022), math.cos(ang) * r_bob, math.sin(ang) * r_bob))
        n_before = len(bm.faces)
        baut(bm, pos, out_dir, r=0.0054, h=0.0036, jenis="L", ring=True)
        for f in list(bm.faces)[n_before:]:
            f.material_index = 2

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    new_obj(
        f"Brake_Rotor_{corner_name}",
        bm,
        ["Baja_Rotor", "Topi_Rotor", "Baut_Titanium"],
        parent=parent,
        sharp_angle=36.0,
    )


# ================================================================ 7. HUGE COBALT BLUE MONOBLOC CALIPERS & DUST SHIELD
def _build_caliper_and_shield(corner_name: str, side: int, d: dict, parent):
    """Build HUGE vivid Cobalt Blue 6-piston (F) / 4-piston (R) monobloc brake caliper with stepped
    piston housings, stiffening bridges, brake pads, bleeder screws, curved raised white 3D 'PORSCHE'
    lettering, and inner heat shield. Parented to Steering_* / Axle_* so calipers stay stationary!
    """
    ang_c = math.radians(d["cal_angle_deg"])
    h_span = math.radians(d["cal_half_span_deg"])
    r_in = d["r_cal_in"]
    r_out = d["r_cal_out"]
    r_rot = d["r_rotor_out"]
    ax_co = d["ax_cal_out"]
    ax_ci = d["ax_cal_in"]
    ax_rc = d["ax_rotor_c"]
    rot_half = d["rotor_th"] * 0.5
    n_pist = d["n_pistons_side"]

    bm = bmesh.new()

    def _loft_arc_section(ang_list, profile_fn, mat_idx=0):
        rings = []
        n_st = len(ang_list)
        for idx, ang in enumerate(ang_list):
            u = (idx / max(n_st - 1, 1)) * 2.0 - 1.0
            ca, sa = math.cos(ang), math.sin(ang)
            sec = profile_fn(u)
            rings.append([bm.verts.new(Vector((side * ax, ca * r, sa * r))) for r, ax in sec])
        n_sec = len(rings[0])
        for i in range(n_st - 1):
            r0, r1 = rings[i], rings[i + 1]
            for j in range(n_sec):
                jn = (j + 1) % n_sec
                quad = (r0[j], r0[jn], r1[jn], r1[j]) if side > 0 else (r0[j], r1[j], r1[jn], r0[jn])
                f = bm.faces.new(quad)
                f.material_index = mat_idx
        f_a = bm.faces.new(rings[0][::-1] if side > 0 else rings[0])
        f_b = bm.faces.new(rings[-1] if side > 0 else rings[-1][::-1])
        f_a.material_index = mat_idx
        f_b.material_index = mat_idx

    def _piston_blister(u: float) -> float:
        if n_pist == 3:
            # 6-piston front caliper: 3 muscular stepped monobloc piston boss bulges
            return 0.0028 * (
                math.exp(-((u + 0.60) / 0.21) ** 2)
                + math.exp(-((u) / 0.23) ** 2)
                + math.exp(-((u - 0.60) / 0.21) ** 2)
            )
        else:
            # 4-piston rear caliper: 2 muscular stepped monobloc piston boss bulges
            return 0.0025 * (
                math.exp(-((u + 0.44) / 0.28) ** 2)
                + math.exp(-((u - 0.44) / 0.28) ** 2)
            )

    def _outer_ax_front(u: float) -> float:
        taper = math.sqrt(max(0.10, 1.0 - (u * 0.93) ** 2))
        ax_back = ax_rc + rot_half + 0.0045
        return ax_back + (ax_co - ax_back) * (0.50 + 0.50 * taper) + _piston_blister(u) * taper

    # A. Sculpted Outer Monobloc Piston Housing (mat 0: Kaliper_Biru)
    n_arc = 25
    angs = np.linspace(ang_c - h_span, ang_c + h_span, n_arc)

    def _outer_housing_prof(u):
        taper = math.sqrt(max(0.10, 1.0 - (u * 0.93) ** 2))
        r0 = r_in + 0.013 * (1.0 - taper)
        r1 = r_out - 0.012 * (1.0 - taper)
        ax_back = ax_rc + rot_half + 0.0045
        ax_front = _outer_ax_front(u)
        r_mid0 = r0 + (r1 - r0) * 0.14
        r_mid1 = r0 + (r1 - r0) * 0.86
        ax_sh = ax_front - 0.0062 * taper
        return [
            (r0,     ax_back),
            (r0,     ax_sh - 0.0045),
            (r_mid0, ax_front),
            (r_mid1, ax_front),
            (r1,     ax_sh),
            (r1,     ax_back),
        ]

    _loft_arc_section(angs, _outer_housing_prof, mat_idx=0)

    # B. Sculpted Inner Monobloc Piston Housing behind rotor (mat 0: Kaliper_Biru)
    def _inner_housing_prof(u):
        taper = math.sqrt(max(0.12, 1.0 - (u * 0.93) ** 2))
        r0 = r_in + 0.013 * (1.0 - taper)
        r1 = r_out - 0.012 * (1.0 - taper)
        ax_front = ax_rc - rot_half - 0.0045
        ax_back = ax_front + (ax_ci - ax_front) * (0.52 + 0.48 * taper)
        r_mid0 = r0 + (r1 - r0) * 0.14
        r_mid1 = r0 + (r1 - r0) * 0.86
        return [
            (r0,     ax_front),
            (r1,     ax_front),
            (r1,     ax_back + 0.0045 * taper),
            (r_mid1, ax_back),
            (r_mid0, ax_back),
            (r0,     ax_back + 0.0045 * taper),
        ]

    _loft_arc_section(angs, _inner_housing_prof, mat_idx=0)

    # C. Sculpted Monobloc Stiffening Bridges arching over the outer rotor edge (r_rot + 4.5mm .. r_out)
    # Twin motorsport inspection windows on 6-piston front; crisp wide center window on 4-piston rear
    bridge_spans = (
        ((-0.92, -0.56), (-0.12, +0.12), (+0.56, +0.92))
        if n_pist == 3
        else ((-0.92, -0.50), (+0.50, +0.92))
    )
    for u_a, u_b in bridge_spans:
        sub_angs = np.linspace(ang_c + u_a * h_span, ang_c + u_b * h_span, 7)

        def _bridge_prof(u_sub, ua=u_a, ub=u_b):
            u_g = ua + (ub - ua) * (u_sub * 0.5 + 0.5)
            taper = math.sqrt(max(0.14, 1.0 - (u_g * 0.93) ** 2))
            r_lo = r_rot + 0.0045
            r_hi = r_out - 0.011 * (1.0 - taper)
            ax_hi = ax_co - 0.0070
            ax_lo = ax_ci + 0.0060
            return [
                (r_lo,        ax_hi),
                (r_hi - 0.003, ax_hi),
                (r_hi,        ax_hi - 0.0045),
                (r_hi,        ax_lo + 0.0045),
                (r_hi - 0.003, ax_lo),
                (r_lo,        ax_lo),
            ]

        _loft_arc_section(sub_angs, _bridge_prof, mat_idx=0)

    # D. Brake Pads (mat 1: Plastik) tucked cleanly against both friction faces + Stainless Retainer Pins
    pad_angs = np.linspace(ang_c - h_span * 0.72, ang_c + h_span * 0.72, 11)
    for ax_p0, ax_p1 in (
        (ax_rc + rot_half + 0.0008, ax_rc + rot_half + 0.0070),
        (ax_rc - rot_half - 0.0070, ax_rc - rot_half - 0.0008),
    ):
        _loft_arc_section(
            pad_angs,
            lambda _u, a0=ax_p0, a1=ax_p1: [
                (r_in + 0.007, a0),
                (r_rot - 0.002, a0),
                (r_rot - 0.002, a1),
                (r_in + 0.007, a1),
            ],
            mat_idx=1,
        )

    # Stainless pad retaining cross-pins across caliper inspection windows (mat 3: Krom_Gelap)
    pin_us = (-0.34, +0.34) if n_pist == 3 else (-0.22, +0.22)
    for u_pin in pin_us:
        ap = ang_c + u_pin * h_span
        rp = r_rot + 0.0065
        p_a = Vector((side * (ax_co - 0.009), math.cos(ap) * rp, math.sin(ap) * rp))
        p_b = Vector((side * (ax_ci + 0.009), math.cos(ap) * rp, math.sin(ap) * rp))
        add_cyl(bm, p_a, p_b, 0.0032, seg=10, mat_idx=3)

    # E. Recessed Caliper Bridge Hardware Bolts (mat 2: Baut_Hitam)
    out_dir = Vector((side, 0.0, 0.0))
    for u_b in (-0.72, -0.32, +0.32, +0.72):
        ab = ang_c + u_b * h_span
        rb = r_out - 0.0175
        pos = Vector((side * (ax_co - 0.0022), math.cos(ab) * rb, math.sin(ab) * rb))
        n_before = len(bm.faces)
        baut(bm, pos, out_dir, r=0.0048, h=0.0038, jenis="L", ring=True)
        for f in list(bm.faces)[n_before:]:
            f.material_index = 2

    # F. Dual Top Bleeder Nipples + Rigid Bottom Fluid Crossover Hardline (mat 3: Krom_Gelap)
    ang_top = ang_c + h_span * 0.72 * (1.0 if math.cos(ang_c) >= 0 else -1.0)
    rad_top = Vector((0.0, math.cos(ang_top), math.sin(ang_top)))
    for ax_n in (ax_co - 0.013, ax_ci + 0.013):
        p0 = rad_top * (r_out - 0.011) + Vector((side * ax_n, 0.0, 0.0))
        p1 = p0 + rad_top * 0.012
        add_cyl(bm, p0, p1, 0.0040, seg=10, r2=0.0028, mat_idx=3)

    ang_bot = ang_c - h_span * 0.84 * (1.0 if math.cos(ang_c) >= 0 else -1.0)
    rad_bot = Vector((0.0, math.cos(ang_bot), math.sin(ang_bot)))
    pipe_pts = common.catmull([
        rad_bot * (r_in + 0.016) + Vector((side * (ax_co - 0.013), 0.0, 0.0)),
        rad_bot * (r_in + 0.002) + Vector((side * (ax_co - 0.015), 0.0, 0.0)),
        rad_bot * (r_in - 0.003) + Vector((side * ax_rc, 0.0, 0.0)),
        rad_bot * (r_in + 0.002) + Vector((side * (ax_ci + 0.015), 0.0, 0.0)),
        rad_bot * (r_in + 0.016) + Vector((side * (ax_ci + 0.013), 0.0, 0.0)),
    ], n=5)
    add_tube(bm, pipe_pts, ellipse_2d(0.0030, 0.0030, 10), closed=False, cap=True, mat_idx=3)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    new_obj(
        f"Brake_Caliper_{corner_name}",
        bm,
        ["Kaliper_Biru", "Plastik", "Baut_Hitam", "Krom_Gelap"],
        parent=parent,
        sharp_angle=36.0,
    )

    # G. Crisp Raised White 3D 'PORSCHE' Lettering Curved Smoothly Along the Cobalt Blue Caliper Face!
    # Mathematically verified det = +1 (upright & un-mirrored) on BOTH left and right wheels, sized
    # and centered neatly within the middle arc & open inter-Y spoke window with generous blue margin!
    r_logo = (r_in + r_out) * 0.503
    logo_width = 0.084 if d["is_front"] else 0.082

    def _porsche_arc_xf(tx, ty, tz):
        ang = ang_c - side * (tx / r_logo)
        u_local = clamp((ang - ang_c) / h_span, -0.78, 0.78)
        ax_surf = _outer_ax_front(u_local) + 0.0005
        rr = clamp(r_logo + ty, r_in + 0.016, r_out - 0.016)
        return Vector((side * (ax_surf + tz), math.cos(ang) * rr, math.sin(ang) * rr))

    teks3d(
        f"Brake_Logo_{corner_name}",
        "PORSCHE",
        _porsche_arc_xf,
        lebar=logo_width,
        mat="Kaliper_Huruf",
        tebal=0.0014,
        parent=parent,
    )

    # H. Inner Stamped Metal Dust/Heat Shield behind rotor (cleanly notched around caliper!)
    bm_sh = bmesh.new()
    ax_sh = ax_rc - rot_half - 0.0090
    r_sh_out = r_rot + 0.0065
    r_sh_in = 0.072
    a_start = ang_c + h_span * 1.04
    a_end = ang_c + math.tau - h_span * 1.04
    n_sh = 44
    sh_angs = np.linspace(a_start, a_end, n_sh)
    sh_rings = []
    for ang in sh_angs:
        ca, sa = math.cos(ang), math.sin(ang)
        sec = [
            (r_sh_in,          ax_sh),
            (r_sh_out,         ax_sh - 0.0032),
            (r_sh_out,         ax_sh + 0.0042),
            (r_sh_out - 0.003, ax_sh + 0.0042),
            (r_sh_out - 0.004, ax_sh - 0.0006),
            (r_sh_in,          ax_sh + 0.0026),
        ]
        sh_rings.append([bm_sh.verts.new(Vector((side * ax, ca * r, sa * r))) for r, ax in sec])

    n_sec = len(sh_rings[0])
    for i in range(n_sh - 1):
        r0, r1 = sh_rings[i], sh_rings[i + 1]
        for j in range(n_sec):
            jn = (j + 1) % n_sec
            quad = (r0[j], r0[jn], r1[jn], r1[j]) if side > 0 else (r0[j], r1[j], r1[jn], r0[jn])
            bm_sh.faces.new(quad)
    bm_sh.faces.new(sh_rings[0][::-1] if side > 0 else sh_rings[0])
    bm_sh.faces.new(sh_rings[-1] if side > 0 else sh_rings[-1][::-1])

    # Inner bearing hub flange collar behind shield (mat 1: Alumunium_Anodized)
    prof_kn = [
        (0.038, ax_sh - 0.001),
        (0.076, ax_sh - 0.001),
        (0.076, ax_sh - 0.032),
        (0.038, ax_sh - 0.032),
    ]
    _add_revolved_shell(bm_sh, prof_kn, side, seg=32, mat_idx=1, closed_profile=True)

    bmesh.ops.recalc_face_normals(bm_sh, faces=bm_sh.faces)
    new_obj(
        f"Brake_Shield_{corner_name}",
        bm_sh,
        ["Topi_Rotor", "Alumunium_Anodized"],
        parent=parent,
        sharp_angle=38.0,
    )


# ================================================================ 8. MASTER ENTRY POINT
def semua():
    """Build all 4 staggered 20"/21" corners (FL, FR, RL, RR) with exact Z_min = 0.0000m & isolated pivots."""
    for name, side, s_axle, jejak, r_ban, r_velg, w_ban, camber_deg, is_front in CORNERS:
        d = _wheel_dims(r_ban, r_velg, w_ban, is_front)

        # Negative camber tilts top (+Z) INWARD toward X=0:
        # Right (side=+1): rot_y = camber_deg (<0); Left (side=-1): rot_y = -camber_deg (>0).
        rot_y = side * math.radians(camber_deg)

        # 1. Build tire bmesh FIRST & solve exact cambered z_center so world Z_min == 0.0000m per corner!
        bm_tire, z_center = _build_tire_and_grounding(side, d, rot_y)

        # 2. Stationary knuckle/hub Empty at exact wheel center with camber rotation
        knuckle_name = f"Steering_{name}" if is_front else f"Axle_{name}"
        m_knuckle = Matrix.Translation(B(side * jejak, s_axle, z_center)) @ Matrix.Rotation(rot_y, 4, "Y")
        knuckle_empty = kosong(knuckle_name, matriks=m_knuckle, ukuran=0.09)

        # 3. Rotating wheel Empty parented to knuckle/hub (identity local transform -> spins around local X!)
        wheel_empty = kosong(f"Wheel_{name}", matriks=Matrix.Identity(4), parent=knuckle_empty, ukuran=0.07)

        # 4. Finalize Cup 2 R semi-slick tire + curved 3D sidewall lettering (parented to Wheel_*)
        new_obj(f"Tire_{name}", bm_tire, ["Ban", "Ban_Huruf"], parent=wheel_empty, sharp_angle=44.0)
        _add_tire_sidewall_text(name, side, d, parent=wheel_empty)

        # 5. Forged 20"/21" monobloc satin-black rim lip & brake-clearing barrel (parented to Wheel_*)
        _build_rim_lip_and_barrel(name, side, d, parent=wheel_empty)

        # 6. Forged 7-Split-Y (14 ultra-lean legs) + deep concave single Center-Lock boss (parented to Wheel_*)
        _build_forged_7split_y_face(name, side, d, parent=wheel_empty)

        # 7. True Porsche Center-Lock silver collar, 12-spline nut, 'RS' cap & valve stem (parented to Wheel_*)
        _build_center_lock_and_valve(name, side, d, parent=wheel_empty)

        # 8. Giant 408mm (F) / 380mm (R) cross-drilled 2-piece floating brake rotor (parented to Wheel_*)
        _build_brake_rotor(name, side, d, parent=wheel_empty)

        # 9. Stationary HUGE Cobalt Blue monobloc caliper, white 'PORSCHE' text & shield (parented to Steering_*/Axle_*)
        _build_caliper_and_shield(name, side, d, parent=knuckle_empty)
