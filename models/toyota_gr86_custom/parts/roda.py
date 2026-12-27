"""Hero 18-inch Deep-Concave Forged Split-5 Y-Spoke Track Wheels, Semi-Slick Tires,
355mm Cross-Drilled/Slotted 2-Piece Floating Rotors, and 6-Piston Red Monoblock Calipers
for Toyota GR86 (ZN8) Custom Widebody.

Pivot & Grounding Contract:
- Knuckle/Hub Empties: Steering_FL, Steering_FR (front), Axle_RL, Axle_RR (rear), placed at
  wheel center with exact negative camber applied so ALL 4 tires rest at world Z_min = 0.0000m.
- Rotating Wheel Empties: Wheel_FL, Wheel_FR, Wheel_RL, Wheel_RR parented to knuckle/hub
  Empties with identity local transform (spin axis = local X).
- Rim, Spokes, Hardware, Center Cap, Valve Stem, Semi-Slick Tire, and Floating Brake Rotor are
  parented to Wheel_*; Stationary 6-Piston Red Brake Caliper, Pads, and Dust Shield are
  parented to Steering_* / Axle_* so wheels spin independently while calipers stay fixed.
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import common, geometri
from .common import (
    B,
    CAMBER_F,
    CAMBER_R,
    JEJAK_B,
    JEJAK_D,
    R_BAN,
    R_VELG,
    S_FRONT_AXLE,
    S_REAR_AXLE,
    W_BAN_F,
    W_BAN_R,
    Z_AS,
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


# ================================================================ 1. WHEEL SPECS & CLEARANCE ENVELOPE
CORNERS = (
    # name, side(+1=R,-1=L), s_axle, jejak, w_ban, camber_deg, is_front
    ("FL", -1, S_FRONT_AXLE, JEJAK_D, W_BAN_F, CAMBER_F, True),
    ("FR", +1, S_FRONT_AXLE, JEJAK_D, W_BAN_F, CAMBER_F, True),
    ("RL", -1, S_REAR_AXLE,  JEJAK_B, W_BAN_R, CAMBER_R, False),
    ("RR", +1, S_REAR_AXLE,  JEJAK_B, W_BAN_R, CAMBER_R, False),
)


def _wheel_dims(w_ban: float, is_front: bool) -> dict:
    """Canonical axial/radial dimensions in wheel-local space (ax_out > 0 = outward toward street)."""
    hw = w_ban * 0.5
    if is_front:
        return dict(
            hw=hw,
            w_ban=w_ban,
            r_crown=0.3158,            # Loaded rolling radius -> z_center ≈ 0.316m, Z_min = 0.0000m
            ax_lip_out=hw - 0.0095,    # +0.1180m (athletic stretched flush lip)
            ax_lip_in=-(hw - 0.0095),  # -0.1180m
            ax_step=0.0880,            # 30mm outer stepped deep dish
            ax_flange=0.0780,          # Multi-piece bolt & spoke-tip flange
            ax_hub_lip=0.0240,         # 54mm concave drop from spoke tip to hub bowl rim
            ax_hub_floor=0.0130,       # 65mm total pocket drop to lug seat
            ax_rotor_c=-0.0290,        # Rotor center axial plane
            rotor_th=0.0300,           # 30mm ventilated twin disc (-0.014 .. -0.044)
            r_rotor_out=0.1775,        # 355mm big brake front rotor
            r_rotor_in=0.1040,
            ax_cal_out=0.0225,         # Outer face of 6-piston red caliper (5mm+ spoke clearance!)
            ax_cal_in=-0.0740,
            r_cal_in=0.1200,
            r_cal_out=0.1920,          # Clears inner barrel (>= 0.202m) by 10mm!
            cal_angle_deg=180.0,       # Rearward-facing (-Y) front caliper
            cal_half_span_deg=35.0,
            tire_size_txt="255/35ZR18",
            spoke_r_k=[0.072, 0.096, 0.125, 0.155, 0.185, 0.207],
            spoke_f_k=[0.024, 0.033, 0.048, 0.062, 0.074, 0.078],
            spoke_b_k=[0.013, 0.021, 0.034, 0.047, 0.058, 0.062],
        )
    else:
        return dict(
            hw=hw,
            w_ban=w_ban,
            r_crown=0.3150,            # Loaded rolling radius for -3.2 deg camber -> z_center ≈ 0.316m
            ax_lip_out=hw - 0.0095,    # +0.1280m
            ax_lip_in=-(hw - 0.0095),  # -0.1280m
            ax_step=0.0880,            # 40mm deeper staggered rear dish!
            ax_flange=0.0820,          # Spoke-tip flange
            ax_hub_lip=0.0160,         # 66mm aggressive rear concave drop!
            ax_hub_floor=0.0060,       # 76mm total pocket drop to lug seat
            ax_rotor_c=-0.0340,
            rotor_th=0.0280,           # 28mm ventilated twin disc (-0.020 .. -0.048)
            r_rotor_out=0.1680,        # 336mm big brake rear rotor
            r_rotor_in=0.1000,
            ax_cal_out=0.0170,         # Outer face of rear caliper (5mm+ spoke clearance!)
            ax_cal_in=-0.0760,
            r_cal_in=0.1180,
            r_cal_out=0.1840,          # Clears inner barrel by 18mm!
            cal_angle_deg=0.0,         # Forward-facing (+Y) rear caliper
            cal_half_span_deg=32.0,
            tire_size_txt="275/35ZR18",
            spoke_r_k=[0.072, 0.096, 0.122, 0.152, 0.182, 0.207],
            spoke_f_k=[0.016, 0.025, 0.042, 0.060, 0.076, 0.082],
            spoke_b_k=[0.006, 0.013, 0.028, 0.045, 0.060, 0.066],
        )


def _add_revolved_shell(bm, prof_rax, side, seg=96, mat_idx=0, closed_profile=False):
    """Revolve profile [(r, ax_out)] around local X axis (x = side * ax_out), proper outward normals."""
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


# ================================================================ 2. SEMI-SLICK TRACK TIRE (3D TREAD + LETTERING)
def _tire_sidewall_ax(r: float, d: dict) -> float:
    """Smooth stretched semi-slick outer sidewall profile ax_out(r) from rim bead (0.232) to tread edge (0.308)."""
    hw = d["hw"]
    r_k = [0.228, 0.235, 0.241, 0.246, 0.262, 0.278, 0.294, 0.304, 0.310]
    a_k = [
        hw - 0.014,
        hw - 0.008,
        hw - 0.0025,  # Molded rim-protector ridge!
        hw - 0.0055,
        hw - 0.0010,  # Athletic sidewall swell
        hw,           # Maximum section width
        hw - 0.0045,
        hw - 0.0125,
        hw - 0.0205,  # Tread shoulder transition
    ]
    return float(pchip(r_k, a_k, r)[0])


def _tread_groove_depth(u: np.ndarray, theta: np.ndarray) -> np.ndarray:
    """Vectorized 3D asymmetric semi-slick tread groove depth (m, <= 0) inspired by Toyo Proxes R888R.

    u in [-1.0, +1.0] across tread width (-1 = inner shoulder, +1 = outer dry-grip shoulder).
    theta in [0, 2*pi): at top (theta = pi/2), +Y forward corresponds to DECREASING theta.
    """
    depth = np.zeros_like(u)

    def _carve(mask_val, d_max):
        nonlocal depth
        depth = np.minimum(depth, -d_max * mask_val)

    # 1. Two main circumferential rain channels + narrow inner drainage channel
    # Inner-center main channel (u = -0.18, half-width 0.044)
    g1 = np.clip(1.0 - (np.abs(u + 0.18) / 0.044) ** 4, 0.0, 1.0)
    _carve(g1, 0.0045)

    # Outer-center secondary channel (u = +0.20, half-width 0.036)
    g2 = np.clip(1.0 - (np.abs(u - 0.20) / 0.036) ** 4, 0.0, 1.0)
    _carve(g2, 0.0042)

    # Inner quarter drainage groove (u = -0.56, half-width 0.024)
    g3 = np.clip(1.0 - (np.abs(u + 0.56) / 0.024) ** 4, 0.0, 1.0)
    _carve(g3, 0.0034)

    # 2. Directional swept semi-slick shoulder flame cuts (32 pitches around circumference)
    n_pitch = 32.0
    # Outer dry-grip semi-slick shoulder (u in [+0.24, +0.96]): bold swept R888R flame sipes
    phase_out = ((theta - 1.15 * np.maximum(u - 0.20, 0.0)) * (n_pitch / math.tau)) % 1.0
    dist_out = np.minimum(phase_out, 1.0 - phase_out)
    u_mask_out = mulus((u - 0.24) / 0.06) * mulus((0.97 - u) / 0.06)
    sipe_out = np.clip(1.0 - (dist_out / 0.085) ** 4, 0.0, 1.0) * u_mask_out
    _carve(sipe_out, 0.0038)

    # Inner wet-evacuation shoulder (u in [-0.96, -0.22]): denser swept angled sipes
    phase_in = ((theta - 1.25 * np.maximum(-u - 0.18, 0.0)) * (n_pitch / math.tau) + 0.5) % 1.0
    dist_in = np.minimum(phase_in, 1.0 - phase_in)
    u_mask_in = mulus((-u - 0.22) / 0.06) * mulus((0.97 + u) / 0.06)
    sipe_in = np.clip(1.0 - (dist_in / 0.095) ** 4, 0.0, 1.0) * u_mask_in
    _carve(sipe_in, 0.0036)

    # 3. Center slick track rib subtle diagonal micro-notches (u in [-0.14, +0.16])
    phase_mid = ((theta - 0.90 * (u + 0.15)) * (n_pitch / math.tau) + 0.25) % 1.0
    dist_mid = np.minimum(phase_mid, 1.0 - phase_mid)
    u_mask_mid = mulus((u + 0.13) / 0.05) * mulus((0.15 - u) / 0.05)
    sipe_mid = np.clip(1.0 - (dist_mid / 0.065) ** 4, 0.0, 1.0) * u_mask_mid
    _carve(sipe_mid, 0.0024)

    return depth


def _build_tire_and_lettering(corner_name: str, side: int, d: dict, rot_y: float):
    """Build watertight 3D semi-slick tire mesh + compute exact cambered grounding Z_center.

    Returns (bm_tire, z_center) before converting to Blender object so pivot Empty gets exact Z.
    """
    hw = d["hw"]
    r_crown = d["r_crown"]
    w_tread = (hw - 0.0205) * 2.0  # Tread contact zone width
    ht = w_tread * 0.5

    seg_t = 192  # Divisible by 4 -> exact vertices at top/bottom/fore/aft!
    thetas = np.linspace(0.0, math.tau, seg_t, endpoint=False)
    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)

    # Build ordered radial-axial rings from inner cavity -> inner sidewall -> grooved tread -> outer sidewall -> inner cavity
    # Sidewall sample radii
    r_sw_in = [0.225, 0.228, 0.233, 0.239, 0.243, 0.252, 0.264, 0.278, 0.292, 0.303, 0.3095]
    sw_in_pts = [(r, -_tire_sidewall_ax(r, d)) for r in r_sw_in]
    sw_out_pts = [(r, +_tire_sidewall_ax(r, d)) for r in reversed(r_sw_in)]

    # Tread axial grid (36 rings across tread for crisp groove walls)
    u_tread = np.linspace(-1.0, 1.0, 37)
    ax_tread = u_tread * ht
    # Smooth athletic semi-slick crown curvature (slight 4.6mm drop at outer shoulder for flush camber contact!)
    r_tread_base = r_crown - 0.0046 * (np.abs(u_tread) ** 2.35)

    bm = bmesh.new()
    rings = []

    # 1. Inner sidewall rings (constant radius around theta)
    for r, ax in sw_in_pts[:-1]:
        xl = side * ax
        ring = [bm.verts.new(Vector((xl, float(cos_t[j] * r), float(sin_t[j] * r)))) for j in range(seg_t)]
        rings.append(ring)

    # 2. High-res 3D grooved tread rings
    U_grid, T_grid = np.meshgrid(u_tread, thetas, indexing="ij")
    D_grid = _tread_groove_depth(U_grid, T_grid)
    for i in range(len(u_tread)):
        xl = side * float(ax_tread[i])
        r_row = r_tread_base[i] + D_grid[i]
        ring = [
            bm.verts.new(Vector((xl, float(cos_t[j] * r_row[j]), float(sin_t[j] * r_row[j]))))
            for j in range(seg_t)
        ]
        rings.append(ring)

    # 3. Outer sidewall rings (with subtle concentric molded sidewall detail bands)
    for r, ax in sw_out_pts[1:]:
        # Molded sidewall micro-ridges at r=0.252 and r=0.292
        bump = 0.0007 if abs(r - 0.252) < 0.003 or abs(r - 0.292) < 0.003 else 0.0
        xl = side * (ax + bump)
        ring = [bm.verts.new(Vector((xl, float(cos_t[j] * r), float(sin_t[j] * r)))) for j in range(seg_t)]
        rings.append(ring)

    # Stitch closed toroidal tube (last ring back to first ring at r=0.225 inside rim barrel)
    m = len(rings)
    for i in range(m):
        r0 = rings[i]
        r1 = rings[(i + 1) % m]
        # Outer sidewall ring index for slight subtle material differentiation? Keep all Ban (mat 0)
        for j in range(seg_t):
            jn = (j + 1) % seg_t
            quad = (r0[j], r0[jn], r1[jn], r1[j]) if side > 0 else (r0[j], r1[j], r1[jn], r0[jn])
            f = bm.faces.new(quad)
            f.material_index = 0

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Add raised embossed sidewall accent rings (mat_idx=1 -> "Ban_Huruf") directly onto outer sidewall
    for r_ring, dr in ((0.256, 0.0018), (0.291, 0.0018)):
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

    # Exact cambered grounding height from ALL tire vertices -> GUARANTEES world Z_min == 0.000000m!
    R_cam = Matrix.Rotation(rot_y, 3, "Y")
    z_min_local = min((R_cam @ v.co).z for v in bm.verts)
    z_center = -z_min_local
    return bm, z_center


def _teks_sidewall(nama: str, s: str, X, lebar: float, mat: str, tebal: float = 0.0010, parent=None):
    """Lightweight curved 3D molded sidewall lettering (clean low-poly curves without micro-bevel bloat)."""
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
    """Add crisp curved 3D molded sidewall lettering ('PROXES R888R' + size) on outer sidewall."""
    r_txt = 0.274

    def _make_arc_xf(phi0: float, invert: bool = False):
        def _xf(tx, ty, tz):
            if not invert:
                phi = phi0 + tx / r_txt
                rr = clamp(r_txt + ty, 0.248, 0.300)
            else:
                phi = phi0 - tx / r_txt
                rr = clamp(r_txt - ty, 0.248, 0.300)
            ax = _tire_sidewall_ax(rr, d) + tz + 0.00015
            return Vector((side * ax, side * rr * math.sin(phi), rr * math.cos(phi)))
        return _xf

    # Top arc: PROXES R888R, Bottom arc: 255/35ZR18 (F) or 275/35ZR18 (R)
    _teks_sidewall(
        f"Tire_TxtTop_{corner_name}",
        "PROXES  R888R",
        _make_arc_xf(0.0, invert=False),
        lebar=0.225,
        mat="Ban_Huruf",
        tebal=0.0010,
        parent=parent,
    )
    _teks_sidewall(
        f"Tire_TxtBot_{corner_name}",
        d["tire_size_txt"],
        _make_arc_xf(math.pi, invert=True),
        lebar=0.175,
        mat="Ban_Huruf",
        tebal=0.0010,
        parent=parent,
    )


# ================================================================ 3. STEPPED DEEP-DISH RIM LIP & INNER BARREL
def _build_rim_lip_and_barrel(corner_name: str, side: int, d: dict, parent):
    """Build polished 2-step deep-dish outer lip (Velg_Lip) + dark satin inner barrel (Velg_Barrel)."""
    ao = d["ax_lip_out"]
    ai = d["ax_lip_in"]
    ast = d["ax_step"]
    afl = d["ax_flange"]

    # A. Stepped Polished Deep-Dish Outer Lip (closed solid cross-section, seg=96)
    prof_lip = [
        (R_VELG - 0.003, ao - 0.0055),  # Back of outer bead curl
        (R_VELG,         ao - 0.0025),  # Outer lip crest
        (R_VELG,         ao),           # Outer front edge
        (R_VELG - 0.003, ao + 0.0006),  # Rolled specular highlight edge
        (R_VELG - 0.007, ao - 0.0015),  # Inner bead face
        (0.2255,         ao - 0.0040),  # Outer dish front corner
        (0.2215,         ast + 0.0055), # Outer polished dish shelf (slight taper)
        (0.2195,         ast + 0.0020), # Step fillet outer
        (0.2145,         ast - 0.0010), # Crisp 45-deg motorsport step!
        (0.2125,         afl + 0.0045), # Secondary inner polished shelf (bolt ring zone)
        (0.2055,         afl + 0.0025), # Vertical bolt flange face
        (0.2025,         afl + 0.0010), # Inner flange corner
        (0.2025,         afl - 0.0035), # Rear of lip flange (meets barrel)
        (0.2095,         afl - 0.0035),
        (0.2170,         ast - 0.0045),
        (0.2285,         ao - 0.0110),  # Tire bead seat underside
    ]
    bm_lip = bmesh.new()
    _add_revolved_shell(bm_lip, prof_lip, side, seg=96, mat_idx=0, closed_profile=True)
    bmesh.ops.recalc_face_normals(bm_lip, faces=bm_lip.faces)
    new_obj(f"Rim_Lip_{corner_name}", bm_lip, "Velg_Lip", parent=parent, sharp_angle=38.0)

    # B. Dark Satin Inner Barrel (clears caliper at r >= 0.202m, watertight closed wall)
    prof_bar = [
        (0.2020, afl - 0.0010),         # Joins behind outer lip flange
        (0.2025, 0.0200),               # Outer brake clearance barrel zone
        (0.2045, -0.0450),              # Smoothly widens past caliper
        (0.2110, -0.0780),              # Drop-well ramp
        (0.2225, ai + 0.0140),          # Inner bead seat
        (0.2335, ai + 0.0035),          # Inner bead flange
        (R_VELG - 0.001, ai),           # Innermost rim edge
        (R_VELG - 0.001, ai - 0.0028),  # Wall thickness
        (0.2300, ai - 0.0028),
        (0.2255, ai + 0.0080),          # Tire bead seat exterior (tucked inside tire)
        (0.2160, -0.0750),
        (0.2090, -0.0420),
        (0.2085, afl - 0.0010),         # Closes neatly behind lip
    ]
    bm_bar = bmesh.new()
    _add_revolved_shell(bm_bar, prof_bar, side, seg=96, mat_idx=0, closed_profile=True)
    bmesh.ops.recalc_face_normals(bm_bar, faces=bm_bar.faces)
    new_obj(f"Rim_Barrel_{corner_name}", bm_bar, "Velg_Barrel", parent=parent, sharp_angle=40.0)


# ================================================================ 4. FORGED DEEP-CONCAVE SPLIT-5 Y-SPOKES
def _spoke_axial_profile(r: float, d: dict):
    """Return (ax_front, ax_back) of the sculpted forged Y-spoke at radius r."""
    ax_f = float(pchip(d["spoke_r_k"], d["spoke_f_k"], r)[0])
    ax_b = float(pchip(d["spoke_r_k"], d["spoke_b_k"], r)[0])
    return ax_f, ax_b


def _add_sculpted_spoke_leg(bm, side: int, theta_hub: float, branch_sign: float, d: dict):
    """Loft one muscular forged I-beam chamfered Y-spoke leg from hub bowl (r=0.070) to rim flange (r=0.207)."""
    rs = np.linspace(0.070, 0.207, 16)
    rings = []

    for r in rs:
        u = (r - 0.070) / (0.207 - 0.070)
        # True Split-5 Y-spoke sweep: paired tight at sculpted Y-stem root, then sweeping wide into athletic Y-forks!
        # At u=0: +-5.2 deg (shared stem) -> opens dynamically into +-16.4 deg at rim lip (32.8 deg pair vs 39.2 deg gap!)
        delta_deg = 5.2 + 11.2 * (u ** 1.12)
        ang = theta_hub + branch_sign * math.radians(delta_deg)

        ax_f, ax_b = _spoke_axial_profile(r, d)
        depth = ax_f - ax_b

        # Bold forged track width: stout root (20.8mm), muscular tapered waist (16.4mm), flared gusseted tip (20.4mm)!
        half_w = 0.0104 - 0.0022 * math.sin(u * math.pi) + 0.0018 * (u ** 2.6)
        # Deep machined side weight-reduction pocket along mid-span (BBS FI-R / Volk G025 DNA!)
        pocket = 0.0026 * math.sin(clamp((u - 0.10) / 0.80, 0.0, 1.0) * math.pi)
        ch = 0.0021  # Crisp 45-deg machined front specular chamfer

        # Local frame at (r, ang): rad = outward radial, tan = circumferential tangent
        ca, sa = math.cos(ang), math.sin(ang)
        rad = Vector((0.0, ca, sa))
        tan = Vector((0.0, -sa, ca))

        # 12-point forged I-beam cross-section in (tan_offset, ax_out)
        hw_f = half_w - ch
        hw_b = half_w * 0.72
        hw_p = max(half_w - pocket, hw_b * 0.62)
        ax_ch = ax_f - ch * 0.85
        ax_p1 = ax_f - depth * 0.30
        ax_p2 = ax_f - depth * 0.68
        ax_mid_f = ax_f + 0.0006  # Subtle sculpted crown on front face

        sec_pts = [
            (0.0,    ax_mid_f),   # 0: Front centerline subtle crown
            (+hw_f,  ax_f),       # 1: Front right chamfer top
            (+half_w, ax_ch),     # 2: Right outer edge
            (+hw_p,  ax_p1),      # 3: Right side pocket top
            (+hw_p,  ax_p2),      # 4: Right side pocket bottom
            (+hw_b,  ax_b + 0.002),  # 5: Right back shoulder
            (0.0,    ax_b),       # 6: Back structural spine
            (-hw_b,  ax_b + 0.002),  # 7: Left back shoulder
            (-hw_p,  ax_p2),      # 8: Left side pocket bottom
            (-hw_p,  ax_p1),      # 9: Left side pocket top
            (-half_w, ax_ch),     # 10: Left outer edge
            (-hw_f,  ax_f),       # 11: Front left chamfer top
        ]

        ring = []
        for t_off, ax_val in sec_pts:
            p = rad * r + tan * t_off + Vector((side * ax_val, 0.0, 0.0))
            ring.append(bm.verts.new(p))
        rings.append(ring)

    # Stitch loft quads
    n_sec = len(rings[0])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_sec):
            jn = (j + 1) % n_sec
            quad = (r0[j], r0[jn], r1[jn], r1[j]) if side > 0 else (r0[j], r1[j], r1[jn], r0[jn])
            bm.faces.new(quad)
    bm.faces.new(rings[0][::-1] if side > 0 else rings[0])
    bm.faces.new(rings[-1] if side > 0 else rings[-1][::-1])


def _add_y_crotch_gusset(bm, side: int, theta_hub: float, d: dict):
    """Add sculpted forged Y-stem V-bridge uniting each spoke pair seamlessly into the hub ribs."""
    rs = np.linspace(0.068, 0.104, 7)
    rings = []
    for k, r in enumerate(rs):
        u = k / (len(rs) - 1)
        ax_f, ax_b = _spoke_axial_profile(r, d)
        # Concave machined scoop inside Y-crotch deepens progressively into the split
        ax_top = ax_f - 0.0012 - 0.0062 * (u ** 1.45)
        ax_bot = ax_b + 0.0010
        half_ang = math.radians(6.2 + 3.0 * u)
        ca0, sa0 = math.cos(theta_hub - half_ang), math.sin(theta_hub - half_ang)
        ca1, sa1 = math.cos(theta_hub), math.sin(theta_hub)
        ca2, sa2 = math.cos(theta_hub + half_ang), math.sin(theta_hub + half_ang)
        pts = [
            Vector((side * ax_top, ca0 * r, sa0 * r)),
            Vector((side * (ax_top - 0.0024 * u), ca1 * r, sa1 * r)),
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


def _build_forged_spokes_and_hub(corner_name: str, side: int, d: dict, parent):
    """Build Split-5 Y-spoke forged face, perimeter tie ring, and real 5-lug recessed concave hub bowl."""
    bm = bmesh.new()
    # Oriented at 36 deg so a wide open Y-gap frames the red 6-piston Brembo caliper & 'GR' emblem cleanly!
    base_ang = math.radians(36.0)

    # 1. 5 Split Y-Spoke Pairs (10 sculpted forged spoke legs!) + Y-stem gussets
    for k in range(5):
        th = base_ang + k * (math.tau / 5.0)
        _add_sculpted_spoke_leg(bm, side, th, -1.0, d)
        _add_sculpted_spoke_leg(bm, side, th, +1.0, d)
        _add_y_crotch_gusset(bm, side, th, d)

    # 2. Continuous outer forged mounting ring tying all 10 spoke feet into the stepped barrel flange
    afl = d["ax_flange"]
    prof_outer_ring = [
        (0.1990, afl - 0.0020),
        (0.2050, afl + 0.0025),
        (0.2095, afl + 0.0018),
        (0.2095, afl - 0.0065),
        (0.2010, afl - 0.0145),
        (0.1975, afl - 0.0110),
    ]
    _add_revolved_shell(bm, prof_outer_ring, side, seg=96, mat_idx=0, closed_profile=True)

    # 3. Sculpted Deep-Concave Hub Bowl with 5 REAL recessed circular lug wells + center cap bore!
    ax_lip = d["ax_hub_lip"]
    ax_flr = d["ax_hub_floor"]
    r_pcd = 0.0500  # Exact Subaru/Toyota GR86 5x100 PCD!

    def _hub_xf(u, v, h):
        r = math.hypot(u, v)
        # Concave bowl transitions smoothly from floor (r <= 0.056) up to sculpted hub rim (r = 0.075)
        t = mulus((r - 0.055) / 0.020)
        ax = ax_flr + (ax_lip - ax_flr) * t + h
        return Vector((side * ax, u, v))

    lug_holes = []
    for k in range(5):
        ang_lug = base_ang + (k + 0.5) * (math.tau / 5.0)
        lug_holes.append(lingkar(math.cos(ang_lug) * r_pcd, math.sin(ang_lug) * r_pcd, 0.0128, 18))

    hub_outer = lingkar(0.0, 0.0, 0.0750, 60)
    center_bore = lingkar(0.0, 0.0, 0.0315, 36)
    cor(
        bm,
        _hub_xf,
        hub_outer,
        [center_bore] + lug_holes,
        t0=-0.0135,
        t1=0.0015,
        r0=0.0012,
        r1=0.0018,
        n=3,
    )

    # Solid inner hub backing plate behind lug wells (seals lug holes cleanly with recessed dark pockets)
    prof_hub_back = [
        (0.0310, ax_flr - 0.0140),
        (0.0735, ax_flr - 0.0140),
        (0.0735, ax_flr - 0.0210),
        (0.0310, ax_flr - 0.0210),
    ]
    _add_revolved_shell(bm, prof_hub_back, side, seg=48, mat_idx=0, closed_profile=True)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    new_obj(f"Rim_Spokes_{corner_name}", bm, "Velg_Gunmetal", parent=parent, sharp_angle=38.0)


# ================================================================ 5. HARDWARE (24 RIM BOLTS, 5 LUGS, CAP, VALVE)
def _build_rim_hardware_and_details(corner_name: str, side: int, d: dict, parent):
    """Build 24 exposed multi-piece titanium rim bolts, 5 extended track lug nuts, center cap, and valve stem."""
    out_dir = Vector((side, 0.0, 0.0))
    base_ang = math.radians(36.0)

    # A. 24 Exposed Perimeter Titanium Rim Bolts + 5 Extended Open-End Racing Lug Nuts (Baut_Titanium)
    bm_hw = bmesh.new()

    # 24 Perimeter bolts on stepped flange
    r_bolt = 0.2098
    ax_bolt = d["ax_flange"] + 0.0022
    for i in range(24):
        ang = i * (math.tau / 24.0) + math.radians(7.5)
        pos = Vector((side * ax_bolt, math.cos(ang) * r_bolt, math.sin(ang) * r_bolt))
        baut(bm_hw, pos, out_dir, r=0.0036, h=0.0038, jenis="hex", ring=True)

    # 5 Extended Titanium Open-End Track Lug Nuts (5x100 PCD)
    r_pcd = 0.0500
    ax_lug_base = d["ax_hub_floor"] - 0.0120
    for k in range(5):
        ang = base_ang + (k + 0.5) * (math.tau / 5.0)
        cy, cz = math.cos(ang) * r_pcd, math.sin(ang) * r_pcd
        # Tapered conical lug seat + extended hex barrel + hollow open-end stud tip
        lug_prof = [
            (0.0000, 0.0075),
            (0.0040, 0.0108),  # 60-deg conical seat
            (0.0120, 0.0102),  # Hex shoulder collar
            (0.0320, 0.0094),  # Extended racing lug body
            (0.0365, 0.0080),  # Chamfered open tip
            (0.0365, 0.0056),  # Hollow inner bore lip
            (0.0250, 0.0056),  # Recessed stud thread cavity
        ]
        putar(bm_hw, Vector((side * ax_lug_base, cy, cz)), out_dir, lug_prof, seg=6, tutup=True)
        # Inner threaded stud end peeking cleanly inside open-end racing lug!
        add_cyl(
            bm_hw,
            Vector((side * (ax_lug_base + 0.012), cy, cz)),
            Vector((side * (ax_lug_base + 0.031), cy, cz)),
            0.0052,
            seg=12,
        )

    bmesh.ops.recalc_face_normals(bm_hw, faces=bm_hw.faces)
    new_obj(f"Rim_Hardware_{corner_name}", bm_hw, "Baut_Titanium", parent=parent, sharp_angle=35.0)

    # B. Multi-Material Recessed Center Cap (Velg_Barrel + Krom + GR_Merah) + 3D "GR" emblem
    ax_cap = d["ax_hub_floor"] + 0.0045
    bm_cap = bmesh.new()

    # Outer dark anodized collar ring (mat 0: Velg_Barrel)
    prof_cap_ring = [
        (0.0320, ax_cap - 0.010),
        (0.0320, ax_cap + 0.001),
        (0.0260, ax_cap + 0.003),
        (0.0252, ax_cap - 0.008),
    ]
    _add_revolved_shell(bm_cap, prof_cap_ring, side, seg=48, mat_idx=0, closed_profile=True)

    # Bright machined chrome accent bezel (mat 1: Krom)
    prof_cap_krom = [
        (0.0262, ax_cap + 0.0015),
        (0.0254, ax_cap + 0.0040),
        (0.0226, ax_cap + 0.0040),
        (0.0220, ax_cap + 0.0015),
    ]
    _add_revolved_shell(bm_cap, prof_cap_krom, side, seg=48, mat_idx=1, closed_profile=True)

    # Domed vivid GR Red center medallion (mat 2: GR_Merah)
    prof_med = [
        (0.0005, ax_cap + 0.0046),
        (0.0110, ax_cap + 0.0044),
        (0.0185, ax_cap + 0.0036),
        (0.0224, ax_cap + 0.0022),
        (0.0224, ax_cap - 0.0020),
        (0.0005, ax_cap - 0.0020),
    ]
    _add_revolved_shell(bm_cap, prof_med, side, seg=48, mat_idx=2, closed_profile=True)

    bmesh.ops.recalc_face_normals(bm_cap, faces=bm_cap.faces)
    new_obj(
        f"Rim_CenterCap_{corner_name}",
        bm_cap,
        ["Velg_Barrel", "Krom", "GR_Merah"],
        parent=parent,
        sharp_angle=38.0,
    )

    # Raised 3D "GR" emblem right on the center cap medallion (readable left-to-right on both sides!)
    def _cap_txt_xf(tx, ty, tz):
        return Vector((side * (ax_cap + 0.0046 + tz), side * tx, ty))

    teks3d(
        f"Rim_CapLogo_{corner_name}",
        "GR",
        _cap_txt_xf,
        lebar=0.026,
        mat="GR_Putih",
        tebal=0.0012,
        parent=parent,
    )

    # C. Angled 90-Degree Track Valve Stem (Krom_Gelap body + GR_Merah anodized cap)
    ang_v = base_ang + math.radians(36.0)  # Cleanly visible between two Y-spoke pairs!
    rad_v = Vector((0.0, math.cos(ang_v), math.sin(ang_v)))
    ax_v = d["ax_step"] + 0.0065
    p_base = rad_v * 0.2225 + Vector((side * ax_v, 0.0, 0.0))
    p_elbow = rad_v * 0.2105 + Vector((side * ax_v, 0.0, 0.0))
    p_tip = rad_v * 0.2075 + Vector((side * (ax_v + 0.016), 0.0, 0.0))
    p_cap = rad_v * 0.2060 + Vector((side * (ax_v + 0.023), 0.0, 0.0))

    bm_v = bmesh.new()
    # Hex locknut grommet at rim barrel
    putar(bm_v, p_base, -rad_v, [(0.0, 0.0068), (0.0042, 0.0068), (0.0052, 0.0050)], seg=6, tutup=True)
    # Bent 90-degree stem tube (mat 0: Krom_Gelap)
    v_pts = common.catmull([p_base, p_elbow, p_tip], n=5)
    add_tube(bm_v, v_pts, ellipse_2d(0.0036, 0.0036, 12), closed=False, cap=True, mat_idx=0)
    # Knurled red anodized valve cap (mat 1: GR_Merah)
    add_cyl(bm_v, p_tip, p_cap, 0.0046, seg=12, r2=0.0042, mat_idx=1, cap=True)
    bmesh.ops.recalc_face_normals(bm_v, faces=bm_v.faces)
    new_obj(f"Valve_Stem_{corner_name}", bm_v, ["Krom_Gelap", "GR_Merah"], parent=parent, sharp_angle=35.0)


# ================================================================ 6. 355mm FLOATING DRILLED & SLOTTED BIG BRAKE ROTOR
def _build_brake_rotor(corner_name: str, side: int, d: dict, parent):
    """Build 2-piece floating ventilated brake rotor with REAL 3D cross-drilled holes, curved slots,
    internal cooling vanes, anodized billet hat, and 10 titanium floating bobbins.
    """
    r_out = d["r_rotor_out"]
    r_in = d["r_rotor_in"]
    ax_c = d["ax_rotor_c"]
    th = d["rotor_th"]
    plate_th = th * 0.34   # ~10mm outer & inner friction plates
    ax_f_out = ax_c + th * 0.5
    ax_f_in = ax_c - th * 0.5

    bm = bmesh.new()

    # 1. Outer Friction Plate (mat 0: Baja_Rotor) WITH REAL 3D CROSS-DRILLED HOLES & CURVED SLOTS!
    # 6 directional curved slots + 6 staggered 4-hole drilled ventilation clusters (24 drilled holes!)
    cutouts = []
    n_groups = 6
    for g in range(n_groups):
        a0 = g * (math.tau / n_groups)

        # Curved directional brake slot (swept rearward along rolling direction for debris clearing!)
        slot_ang_c = a0
        r_s0, r_s1 = r_in + 0.013, r_out - 0.010
        n_sc = 7
        half_w_s = 0.0019
        side_a, side_b = [], []
        for i in range(n_sc):
            t = i / (n_sc - 1)
            rr = r_s0 + (r_s1 - r_s0) * t
            aa = slot_ang_c + math.radians(11.0 * (t ** 1.15))
            ca, sa = math.cos(aa), math.sin(aa)
            nx, ny = -sa, ca
            cx, cy = ca * rr, sa * rr
            side_a.append((cx + nx * half_w_s, cy + ny * half_w_s))
            side_b.append((cx - nx * half_w_s, cy - ny * half_w_s))
        slot_poly = side_a + list(reversed(side_b))
        cutouts.append(slot_poly)

        # 2 staggered rows of 3 cross-drilled ventilation holes between each pair of slots
        for da_row in (19.0, 39.0):
            for h_idx, frac in enumerate((0.23, 0.51, 0.79)):
                rr = r_in + (r_out - r_in) * frac
                aa = a0 + math.radians(da_row + h_idx * 4.8)
                cutouts.append(lingkar(math.cos(aa) * rr, math.sin(aa) * rr, 0.0024, 10))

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

    # 2. Inner Friction Plate (mat 0: Baja_Rotor, revolved solid disc)
    prof_in_disc = [
        (r_in,  ax_f_in + plate_th),
        (r_out, ax_f_in + plate_th),
        (r_out, ax_f_in),
        (r_in,  ax_f_in),
    ]
    _, f_in_disc = _add_revolved_shell(bm, prof_in_disc, side, seg=72, mat_idx=0, closed_profile=True)

    # 3. 32 Internal Radial Cooling Vanes between the twin plates (mat 1: Topi_Rotor)
    vane_ax0 = ax_f_in + plate_th - 0.0005
    vane_ax1 = ax_f_out - plate_th + 0.0005
    for i in range(32):
        ang = i * (math.tau / 32.0)
        ang2 = ang + math.radians(7.0)  # Directional curved vane pitch
        p0 = Vector((side * ax_c, math.cos(ang) * (r_in + 0.003), math.sin(ang) * (r_in + 0.003)))
        p1 = Vector((side * ax_c, math.cos(ang2) * (r_out - 0.003), math.sin(ang2) * (r_out - 0.003)))
        dv = (p1 - p0).normalized()
        n_t = Vector((side, 0.0, 0.0)).cross(dv).normalized()
        hw_v = 0.0022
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

    # 4. Dark Anodized Billet 2-Piece Rotor Hat (mat 1: Topi_Rotor)
    ax_hat_face = d["ax_hub_floor"] - 0.0110
    prof_hat = [
        (0.0320, ax_hat_face),
        (0.0770, ax_hat_face),
        (0.0800, ax_hat_face - 0.0030),
        (0.0850, ax_f_out + 0.0025),
        (0.1115, ax_f_out + 0.0025),  # Floating bobbin flange ring
        (0.1115, ax_f_out - 0.0045),
        (0.0980, ax_f_out - 0.0045),
        (0.0750, ax_hat_face - 0.0100),
        (0.0320, ax_hat_face - 0.0100),
    ]
    _add_revolved_shell(bm, prof_hat, side, seg=64, mat_idx=1, closed_profile=True)

    # 5. 10 Stainless Floating Hardware Bobbins bridging hat to friction disc (mat 2: Baut_Titanium)
    out_dir = Vector((side, 0.0, 0.0))
    r_bob = 0.1055
    for i in range(10):
        ang = i * (math.tau / 10.0) + math.radians(18.0)
        pos = Vector((side * (ax_f_out + 0.0018), math.cos(ang) * r_bob, math.sin(ang) * r_bob))
        n_before = len(bm.faces)
        baut(bm, pos, out_dir, r=0.0052, h=0.0034, jenis="L", ring=True)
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


# ================================================================ 7. VIVID RED 6-PISTON MONOBLOCK CALIPER & DUST SHIELD
def _build_caliper_and_shield(corner_name: str, side: int, d: dict, parent):
    """Build sculpted vivid red 6-piston Brembo/GR monoblock brake caliper, bridge bolts,
    bleed nipples, visible brake pads, curved white 'GR' emblem, and inner dust shield.
    Parented to Steering_* / Axle_* so calipers NEVER spin with the wheel!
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

    bm = bmesh.new()

    def _loft_arc_section(ang_list, profile_fn, mat_idx=0):
        """Loft a closed cross-section profile_fn(u) -> [(r, ax_out)] along angular stations."""
        rings = []
        n_st = len(ang_list)
        for idx, ang in enumerate(ang_list):
            u = (idx / max(n_st - 1, 1)) * 2.0 - 1.0  # -1..+1 along arc
            ca, sa = math.cos(ang), math.sin(ang)
            sec = profile_fn(u)
            ring = [bm.verts.new(Vector((side * ax, ca * r, sa * r))) for r, ax in sec]
            rings.append(ring)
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

    # A. Outer 3-Piston Monoblock Housing (sculpted tapered endcaps + 3 raised piston blisters!)
    n_arc = 23
    angs = np.linspace(ang_c - h_span, ang_c + h_span, n_arc)

    def _outer_housing_prof(u):
        # Taper smoothly at top & bottom ends of caliper arc (rounded motorsport monoblock profile)
        taper = math.sqrt(max(0.08, 1.0 - (u * 0.94) ** 2))
        # Subtle 3-piston blister waves along the outer face (at u = -0.58, 0.0, +0.58)
        blister = 0.0022 * (
            math.exp(-((u + 0.58) / 0.22) ** 2)
            + math.exp(-((u) / 0.24) ** 2)
            + math.exp(-((u - 0.58) / 0.22) ** 2)
        )
        r0 = r_in + 0.012 * (1.0 - taper)
        r1 = r_out - 0.011 * (1.0 - taper)
        ax_back = ax_rc + rot_half + 0.0040  # Clears outer rotor face cleanly (pad sits between!)
        ax_front = ax_back + (ax_co - ax_back) * (0.48 + 0.52 * taper) + blister * taper
        # Chamfered sculptural 8-point cross-section (beveled front shoulders!)
        r_mid0 = r0 + (r1 - r0) * 0.14
        r_mid1 = r0 + (r1 - r0) * 0.86
        ax_sh = ax_front - 0.0055 * taper
        return [
            (r0,     ax_back),
            (r0,     ax_sh - 0.004),
            (r_mid0, ax_front),
            (r_mid1, ax_front),
            (r1,     ax_sh),
            (r1,     ax_back),
        ]

    _loft_arc_section(angs, _outer_housing_prof, mat_idx=0)

    # B. Inner 3-Piston Monoblock Housing (behind rotor)
    def _inner_housing_prof(u):
        taper = math.sqrt(max(0.10, 1.0 - (u * 0.94) ** 2))
        r0 = r_in + 0.012 * (1.0 - taper)
        r1 = r_out - 0.011 * (1.0 - taper)
        ax_front = ax_rc - rot_half - 0.0040
        ax_back = ax_front + (ax_ci - ax_front) * (0.50 + 0.50 * taper)
        r_mid0 = r0 + (r1 - r0) * 0.14
        r_mid1 = r0 + (r1 - r0) * 0.86
        return [
            (r0,     ax_front),
            (r1,     ax_front),
            (r1,     ax_back + 0.004 * taper),
            (r_mid1, ax_back),
            (r_mid0, ax_back),
            (r0,     ax_back + 0.004 * taper),
        ]

    _loft_arc_section(angs, _inner_housing_prof, mat_idx=0)

    # C. Sculpted Twin End Bridges + Center Stiffening Bridge arching OVER the outer rotor edge (r_rot + 4mm..r_out)
    # Leaves two crisp motorsport pad-inspection windows between bridges!
    for u_a, u_b in ((-0.92, -0.58), (-0.13, +0.13), (+0.58, +0.92)):
        sub_angs = np.linspace(ang_c + u_a * h_span, ang_c + u_b * h_span, 7)

        def _bridge_prof(u_sub, ua=u_a, ub=u_b):
            u_g = ua + (ub - ua) * (u_sub * 0.5 + 0.5)
            taper = math.sqrt(max(0.12, 1.0 - (u_g * 0.94) ** 2))
            r_lo = r_rot + 0.0045
            r_hi = r_out - 0.010 * (1.0 - taper)
            ax_hi = ax_co - 0.0065
            ax_lo = ax_ci + 0.0055
            return [
                (r_lo, ax_hi),
                (r_hi - 0.003, ax_hi),
                (r_hi, ax_hi - 0.004),
                (r_hi, ax_lo + 0.004),
                (r_hi - 0.003, ax_lo),
                (r_lo, ax_lo),
            ]

        _loft_arc_section(sub_angs, _bridge_prof, mat_idx=0)

    # D. Brake Pads (mat 1: Topi_Rotor) tucked inside both faces of the rotor + Stainless Retainer Pins (mat 3: Krom_Gelap)
    pad_angs = np.linspace(ang_c - h_span * 0.72, ang_c + h_span * 0.72, 11)
    for ax_p0, ax_p1 in (
        (ax_rc + rot_half + 0.0008, ax_rc + rot_half + 0.0065),
        (ax_rc - rot_half - 0.0065, ax_rc - rot_half - 0.0008),
    ):
        _loft_arc_section(
            pad_angs,
            lambda _u, a0=ax_p0, a1=ax_p1: [
                (r_in + 0.006, a0),
                (r_rot - 0.002, a0),
                (r_rot - 0.002, a1),
                (r_in + 0.006, a1),
            ],
            mat_idx=1,
        )

    # Two pad retainer cross-pins visible across the inspection windows
    for u_pin in (-0.35, +0.35):
        ap = ang_c + u_pin * h_span
        rp = r_rot + 0.006
        p_a = Vector((side * (ax_co - 0.009), math.cos(ap) * rp, math.sin(ap) * rp))
        p_b = Vector((side * (ax_ci + 0.009), math.cos(ap) * rp, math.sin(ap) * rp))
        add_cyl(bm, p_a, p_b, 0.0030, seg=10, mat_idx=3)

    # E. 4 Dark Recessed Caliper Bridge Tie-Bolts (mat 2: Baut_Hitam)
    out_dir = Vector((side, 0.0, 0.0))
    for u_b in (-0.72, -0.32, +0.32, +0.72):
        ab = ang_c + u_b * h_span
        rb = r_out - 0.0175
        pos = Vector((side * (ax_co - 0.0022), math.cos(ab) * rb, math.sin(ab) * rb))
        n_before = len(bm.faces)
        baut(bm, pos, out_dir, r=0.0048, h=0.0038, jenis="L", ring=True)
        for f in list(bm.faces)[n_before:]:
            f.material_index = 2

    # F. Dual Top Bleed Nipples + Outer Crossover Hardline Tube (mat 3: Krom_Gelap)
    ang_top = ang_c + h_span * 0.72 * (1.0 if math.cos(ang_c) >= 0 else -1.0)
    rad_top = Vector((0.0, math.cos(ang_top), math.sin(ang_top)))
    for ax_n in (ax_co - 0.012, ax_ci + 0.012):
        p0 = rad_top * (r_out - 0.011) + Vector((side * ax_n, 0.0, 0.0))
        p1 = p0 + rad_top * 0.011
        add_cyl(bm, p0, p1, 0.0038, seg=10, r2=0.0026, mat_idx=3)

    # Bottom rigid crossover fluid pipe connecting outer & inner piston halves
    ang_bot = ang_c - h_span * 0.85 * (1.0 if math.cos(ang_c) >= 0 else -1.0)
    rad_bot = Vector((0.0, math.cos(ang_bot), math.sin(ang_bot)))
    pipe_pts = common.catmull([
        rad_bot * (r_in + 0.016) + Vector((side * (ax_co - 0.012), 0.0, 0.0)),
        rad_bot * (r_in + 0.002) + Vector((side * (ax_co - 0.014), 0.0, 0.0)),
        rad_bot * (r_in - 0.002) + Vector((side * ax_rc, 0.0, 0.0)),
        rad_bot * (r_in + 0.002) + Vector((side * (ax_ci + 0.014), 0.0, 0.0)),
        rad_bot * (r_in + 0.016) + Vector((side * (ax_ci + 0.012), 0.0, 0.0)),
    ], n=5)
    add_tube(bm, pipe_pts, ellipse_2d(0.0028, 0.0028, 10), closed=False, cap=True, mat_idx=3)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    new_obj(
        f"Brake_Caliper_{corner_name}",
        bm,
        ["Kaliper_Merah", "Topi_Rotor", "Baut_Hitam", "Krom_Gelap"],
        parent=parent,
        sharp_angle=36.0,
    )

    # G. Crisp Raised White "GR" Logo Strip centered cleanly on the smooth outer red caliper face!
    r_logo = (r_in + r_out) * 0.482
    ax_logo = ax_co + 0.0020

    def _cal_txt_xf(tx, ty, tz):
        return Vector((
            side * (ax_logo + tz),
            math.cos(ang_c) * r_logo + side * tx,
            math.sin(ang_c) * r_logo + ty,
        ))

    teks3d(
        f"Brake_Logo_{corner_name}",
        "GR",
        _cal_txt_xf,
        lebar=0.036,
        mat="GR_Putih",
        tebal=0.0012,
        parent=parent,
    )

    # H. Inner Stamped Metal Dust/Heat Shield behind rotor (notched around caliper so zero intersection!)
    bm_sh = bmesh.new()
    ax_sh = ax_rc - rot_half - 0.0085
    r_sh_out = r_rot + 0.006
    r_sh_in = 0.068
    # Sweep full circle EXCEPT caliper notch [ang_c - h_span*1.04, ang_c + h_span*1.04]
    a_start = ang_c + h_span * 1.04
    a_end = ang_c + math.tau - h_span * 1.04
    n_sh = 44
    sh_angs = np.linspace(a_start, a_end, n_sh)
    sh_rings = []
    for ang in sh_angs:
        ca, sa = math.cos(ang), math.sin(ang)
        sec = [
            (r_sh_in,  ax_sh),
            (r_sh_out, ax_sh - 0.003),
            (r_sh_out, ax_sh + 0.004),  # Stamped outer lip flange
            (r_sh_out - 0.003, ax_sh + 0.004),
            (r_sh_out - 0.004, ax_sh - 0.0005),
            (r_sh_in,  ax_sh + 0.0025),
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
        (0.036, ax_sh - 0.001),
        (0.072, ax_sh - 0.001),
        (0.072, ax_sh - 0.030),
        (0.036, ax_sh - 0.030),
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
    """Build all 4 corner assemblies (FL, FR, RL, RR) with isolated Steering/Axle + Wheel pivots."""
    for name, side, s_axle, jejak, w_ban, camber_deg, is_front in CORNERS:
        d = _wheel_dims(w_ban, is_front)

        # Negative camber tilts top of wheel INWARD toward X=0:
        # Right (side=+1): rot_y = camber_deg (<0); Left (side=-1): rot_y = -camber_deg (>0).
        rot_y = side * math.radians(camber_deg)

        # 1. Build tire bmesh FIRST so we solve EXACT z_center for world Z_min == 0.0000m under camber!
        bm_tire, z_center = _build_tire_and_lettering(name, side, d, rot_y)

        # 2. Create stationary knuckle/hub Empty with exact wheel center & camber transform
        knuckle_name = f"Steering_{name}" if is_front else f"Axle_{name}"
        m_knuckle = Matrix.Translation(B(side * jejak, s_axle, z_center)) @ Matrix.Rotation(rot_y, 4, "Y")
        knuckle_empty = kosong(knuckle_name, matriks=m_knuckle, ukuran=0.09)

        # 3. Create rotating wheel Empty parented to knuckle (local identity -> spins cleanly on local X!)
        wheel_empty = kosong(f"Wheel_{name}", matriks=Matrix.Identity(4), parent=knuckle_empty, ukuran=0.07)

        # 4. Finalize Tire + Curved Sidewall Lettering (parented to Wheel_*)
        new_obj(f"Tire_{name}", bm_tire, ["Ban", "Ban_Huruf"], parent=wheel_empty, sharp_angle=44.0)
        _add_tire_sidewall_text(name, side, d, parent=wheel_empty)

        # 5. Build Stepped Deep-Dish Rim Lip + Inner Barrel (parented to Wheel_*)
        _build_rim_lip_and_barrel(name, side, d, parent=wheel_empty)

        # 6. Build Forged Deep-Concave Split-5 Y-Spokes + Recessed 5-Lug Hub Bowl (parented to Wheel_*)
        _build_forged_spokes_and_hub(name, side, d, parent=wheel_empty)

        # 7. Build 24 Rim Bolts, 5 Titanium Lug Nuts, Center Cap, and Valve Stem (parented to Wheel_*)
        _build_rim_hardware_and_details(name, side, d, parent=wheel_empty)

        # 8. Build 355mm/336mm Cross-Drilled & Slotted 2-Piece Floating Brake Rotor (parented to Wheel_*)
        _build_brake_rotor(name, side, d, parent=wheel_empty)

        # 9. Build Stationary Red 6-Piston Caliper, Pads & Dust Shield (parented to Steering_*/Axle_*!)
        _build_caliper_and_shield(name, side, d, parent=knuckle_empty)
