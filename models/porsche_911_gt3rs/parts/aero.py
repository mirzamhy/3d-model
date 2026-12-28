"""Porsche 911 GT3 RS (992) Weissach Edition — Motorsport Active-DRS Wing & Carbon Aero Package.

Assemblies built by semua():
  1. GT3RS_Wing          : Massive 1.87m Active-DRS Dual-Element Swan-Neck Rear Wing (shifted tautly forward
                           by 0.11m over the rear tail deck to match 01_side_crop & 03_rear34_low_crop):
                           - Twin tall angled CNC swan-neck uprights (Cat_Hitam) with real through-milled
                             A-frame truss lightening cutouts, recessed CNC side cheek plates, decklid base
                             mounts (DECK_M), and top-mount clevises (Alumunium_Anodized).
                           - Compact hydraulic DRS actuator housings, chrome piston rods (Krom), and pivoting
                             top/bottom DRS linkages bridging the swan-neck crown to the upper DRS flap.
                           - Lower Main Wing Plane (Wing_MainPlane, span ±0.935m, dense smooth airfoil with
                             2.5mm gentle rounded trailing edge, signature Shark Blue 'Cat' finish).
                           - Upper Active-DRS Wing Flap (Wing_DRSFlap, span ±0.935m, dense smooth airfoil with
                             2.5mm gentle rounded trailing edge, deep 2x2 twill 'Carbon' uv=7.5, crisp ~26mm DRS slot).
                           - Sleek elongated rearward-raked Carbon_Matte Endplates (Wing_Endplate, ±0.935m,
                             9mm thick with crisp beveled edges, z=1.242..1.404m) + flush Titanium hardware.
  2. Front_Wake_Blade    : Sleek, sharp, curved matte-dark vertical aero side-blades behind the front tires
                           (z=0.100..0.648), hugging ARCH_F_SZ tightly & curving gracefully inward into the
                           concave door step, plus slim ~35mm Front_Arch_Spat vertical front bumper corner trim.
  3. Splitter_Depan      : Full-width sculpted matte-dark front chin splitter (z>=0.088m, protruding to
                           s=-1.035m at center) wrapping organically around DEPAN_M with sleek low-profile
                           corner dive edge lips & intake dividers.
  4. Side_Skirt          : Slim, dark, razor-sharp matte-aero side-skirt rocker rails & floor-edge blades
                           (s=0.34..2.14, z=0.104..0.146) cleanly framing the GT3 RS side decal.
  5. Rear_Wake_Blade     : Sleek vertical matte-dark rear wheel-arch wake blades tightly hugging ARCH_R_SZ
                           (z=0.135..0.645) & smoothly wrapping around the lower rear bumper corner into
                           Apron_Belakang and the rear diffuser with zero protruding sideways winglets.
"""
import math

import bmesh
import numpy as np
from mathutils import Vector

from . import common
from .common import (
    B,
    R_ARCH_F,
    R_ARCH_R,
    S_FRONT_AXLE,
    S_REAR_AXLE,
    Z_AS_F,
    Z_AS_R,
    add_cyl,
    clamp,
    mulus,
    new_obj,
    pchip,
)
from .geometri import (
    BELAKANG_M,
    DECK_M,
    DEPAN_M,
    SISI,
    WING_SPEC,
    baut,
    bulat,
    cor,
)


# ================================================================ HELPERS
def _sisi_x(s, z):
    """Scalar evaluation of locked master side surface SISI x(s, z)."""
    return float(SISI.f([[float(s), float(z)]])[0])


def _deck_z(x, s):
    """Scalar evaluation of locked rear engine decklid surface DECK_M z(x, s)."""
    return float(DECK_M.f([[abs(float(x)), float(s)]])[0])


def _depan_s(x, z):
    """Scalar evaluation of locked front fascia surface DEPAN_M s(x, z)."""
    return float(DEPAN_M.f([[abs(float(x)), float(z)]])[0])


def _belakang_s(x, z):
    """Scalar evaluation of locked rear fascia surface BELAKANG_M s(x, z)."""
    return float(BELAKANG_M.f([[abs(float(x)), float(z)]])[0])


def _arch_f_rear_s(z):
    """Rear circular cutout s(z) of front wheel arch ARCH_F_SZ."""
    dz = clamp((float(z) - Z_AS_F) / R_ARCH_F, -0.99, 0.99)
    return S_FRONT_AXLE + math.sqrt(max(0.0, 1.0 - dz * dz)) * R_ARCH_F


def _arch_f_front_s(z):
    """Front circular cutout s(z) of front wheel arch ARCH_F_SZ."""
    dz = clamp((float(z) - Z_AS_F) / R_ARCH_F, -0.99, 0.99)
    return S_FRONT_AXLE - math.sqrt(max(0.0, 1.0 - dz * dz)) * R_ARCH_F


def _arch_r_front_s(z):
    """Front circular cutout s(z) of rear wheel arch ARCH_R_SZ."""
    dz = clamp((float(z) - Z_AS_R) / R_ARCH_R, -0.99, 0.99)
    return S_REAR_AXLE - math.sqrt(max(0.0, 1.0 - dz * dz)) * R_ARCH_R


def _arch_r_rear_s(z):
    """Rear circular cutout s(z) of rear wheel arch ARCH_R_SZ."""
    dz = clamp((float(z) - Z_AS_R) / R_ARCH_R, -0.99, 0.99)
    return S_REAR_AXLE + math.sqrt(max(0.0, 1.0 - dz * dz)) * R_ARCH_R


def _apply_planar_uv(bm, scale=6.0, axes=(0, 1)):
    """Apply uniform metric planar UV coordinates in Blender space."""
    ul = bm.loops.layers.uv.verify()
    a0, a1 = axes
    for f in bm.faces:
        for loop in f.loops:
            c = loop.vert.co
            loop[ul].uv = (c[a0] * scale, c[a1] * scale)


def _apply_triplanar_uv(bm, scale=6.0):
    """Apply distortion-free triplanar box UV coordinates in Blender space."""
    ul = bm.loops.layers.uv.verify()
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            c = loop.vert.co
            if az >= ax and az >= ay:
                loop[ul].uv = (c.x * scale, c.y * scale)
            elif ax >= ay:
                loop[ul].uv = (c.y * scale, c.z * scale)
            else:
                loop[ul].uv = (c.x * scale, c.z * scale)


def _loft_grid_obj(
    name,
    grid,
    mat,
    *,
    closed_j=False,
    cap_ends=(False, False),
    uv_scale=0.0,
    mirror=False,
    sharp_angle=42.0,
    weighted=True,
    expected_out_dir=None,
    box_uv_scale=0.0,
    cap_uv_axes=(1, 2),
):
    """Create a smooth Class-A lofted mesh from working-space array grid[i, j] = (x, s, z)."""
    R = np.asarray(grid, float)
    m, n = R.shape[:2]
    bm = bmesh.new()
    ul = bm.loops.layers.uv.new("UVMap") if uv_scale > 0.0 else None

    V = [[bm.verts.new(B(p[0], p[1], p[2])) for p in row] for row in R]

    if uv_scale > 0.0:
        U = np.zeros((m, n + 1))
        W = np.zeros((m, n + 1))
        ring_next = np.concatenate([R, R[:, :1]], axis=1)
        du = np.linalg.norm(np.diff(ring_next, axis=1), axis=2)
        U[:, 1:] = np.cumsum(du, axis=1)
        U -= U[:, -1:] * 0.5
        dw = np.linalg.norm(np.diff(R, axis=0), axis=2).mean(axis=1)
        W[1:] = np.cumsum(dw)[:, None]

    j_count = n if closed_j else n - 1
    for i in range(m - 1):
        for j in range(j_count):
            jn = (j + 1) % n
            verts = (V[i][j], V[i][jn], V[i + 1][jn], V[i + 1][j])
            if len({v for v in verts}) < 3:
                continue
            try:
                f = bm.faces.new(verts)
            except ValueError:
                continue
            if ul is not None:
                uv_coords = (
                    (U[i, j] * uv_scale, W[i, 0] * uv_scale),
                    (U[i, j + 1] * uv_scale, W[i, 0] * uv_scale),
                    (U[i + 1, j + 1] * uv_scale, W[i + 1, 0] * uv_scale),
                    (U[i + 1, j] * uv_scale, W[i + 1, 0] * uv_scale),
                )
                for loop, uv_c in zip(f.loops, uv_coords):
                    loop[ul].uv = uv_c

    def _cap_ring(ring, reverse=False):
        pts = list(reversed(ring)) if reverse else list(ring)
        uniq = []
        for v in pts:
            if not uniq or (v.co - uniq[-1].co).length > 1e-6:
                uniq.append(v)
        if len(uniq) > 2 and (uniq[0].co - uniq[-1].co).length < 1e-6:
            uniq.pop()
        if len(uniq) >= 3:
            try:
                f = bm.faces.new(uniq)
                if ul is not None:
                    a0, a1 = cap_uv_axes
                    for loop in f.loops:
                        co = loop.vert.co
                        loop[ul].uv = (co[a0] * uv_scale, co[a1] * uv_scale)
            except ValueError:
                pass

    if cap_ends[0]:
        _cap_ring(V[0], reverse=False)
    if cap_ends[1]:
        _cap_ring(V[-1], reverse=True)

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()

    if expected_out_dir is not None and len(bm.faces):
        ed = Vector(expected_out_dir).normalized()
        score = sum(f.normal.dot(ed) * f.calc_area() for f in bm.faces)
        if score < 0.0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)

    return new_obj(
        name,
        bm,
        mat,
        mirror=mirror,
        sharp_angle=sharp_angle,
        weighted=weighted,
        box_uv_scale=box_uv_scale if uv_scale <= 0.0 else 0.0,
    )


# ================================================================ 1. MASSIVE 992 GT3 RS ACTIVE-DRS SWAN-NECK WING
# Shift entire wing blade assembly & swan-neck upper arms forward by 0.11 m (-s)
# so the wing sits tautly centered above the rear tail deck matching 01_side_crop.png!
WING_DS = -0.110
WING_EP_Z_BOT = 1.242
WING_EP_Z_TOP = 1.404


def _inverted_airfoil(xi, t_rel=0.104, camber=-0.032, r_te_rel=0.0050):
    """Smooth inverted motorsport downforce airfoil (z_up, z_lo) in chord units with smooth finite TE radius."""
    xi = clamp(float(xi), 0.0, 1.0)
    # Closed-TE NACA thickness polynomial (exact 0 at xi=1) + zero-slope-at-TE blend to finite r_te_rel
    yt = 5.0 * t_rel * (
        0.2969 * math.sqrt(xi)
        - 0.1260 * xi
        - 0.3516 * (xi ** 2)
        + 0.2843 * (xi ** 3)
        - 0.1036 * (xi ** 4)
    ) + r_te_rel * xi * (2.0 - xi)
    yc = camber * (4.0 * xi * (1.0 - xi)) * (1.0 - 0.18 * xi)
    return yc + yt, yc - yt


def _airfoil_ring(x, s_le, chord, z_ref, aoa, t_rel, camber, xi_upper, te_radius=0.00125):
    """Build a dense C1-smooth closed airfoil ring with a genuine 2.5mm semicircular rounded trailing edge."""
    r_te_rel = te_radius / max(chord, 1e-4)
    ca, sa = math.cos(aoa), math.sin(aoa)
    s_piv = s_le + 0.35 * chord

    def _to_world(xi_c, z_rel):
        ds_l = (xi_c - 0.35) * chord
        z_l = z_rel * chord
        return (
            float(x),
            float(s_piv + ds_l * ca - z_l * sa),
            float(z_ref + ds_l * sa + z_l * ca),
        )

    ring = []
    # Upper surface: LE (0) -> TE (1)
    for xi in xi_upper:
        z_u, _ = _inverted_airfoil(xi, t_rel=t_rel, camber=camber, r_te_rel=r_te_rel)
        ring.append(_to_world(xi, z_u))

    # Gentle 2.5mm rounded semicircular trailing-edge arc (5 interior stations -> max dihedral <= 30 deg, ZERO pinching!)
    z_u_te, z_l_te = _inverted_airfoil(1.0, t_rel=t_rel, camber=camber, r_te_rel=r_te_rel)
    z_c_te = 0.5 * (z_u_te + z_l_te)
    for ang_deg in (60.0, 30.0, 0.0, -30.0, -60.0):
        ar = math.radians(ang_deg)
        ring.append(_to_world(1.0 + r_te_rel * math.cos(ar), z_c_te + r_te_rel * math.sin(ar)))

    # Lower surface: TE (1) -> LE (excluding LE duplicate at index 0)
    for xi in xi_upper[-1:0:-1]:
        _, z_l = _inverted_airfoil(xi, t_rel=t_rel, camber=camber, r_te_rel=r_te_rel)
        ring.append(_to_world(xi, z_l))

    return ring


def _main_wing_params(x):
    """Exact 3D station parameters (s_le, chord, z_ref, aoa_rad) for Lower Main Wing Plane (shifted forward 0.11m)."""
    ax = abs(float(x))
    half_span = WING_SPEC["blade_span_half"]  # 0.935
    u = clamp(ax / half_span, 0.0, 1.0)
    s_le = WING_SPEC["main_s_le"] + WING_DS + 0.014 * (u ** 1.65)
    chord = 0.250 * (1.0 - 0.032 * (u ** 1.80))
    # Subtle 10 mm center droop sweeping smoothly upward toward tips
    z_ref = 1.284 + 0.010 * (u ** 1.35)
    aoa = math.radians(4.8 + 0.5 * u)
    return s_le, chord, z_ref, aoa


def _main_wing_pt(x, xi, upper=True):
    """Evaluate 3D working-space point (x, s, z) on Lower Main Wing Plane."""
    s_le, chord, z_ref, aoa = _main_wing_params(x)
    r_te_rel = 0.00125 / max(chord, 1e-4)
    z_u, z_l = _inverted_airfoil(xi, t_rel=0.104, camber=-0.032, r_te_rel=r_te_rel)
    z_p = (z_u if upper else z_l) * chord
    ds_local = (xi - 0.35) * chord
    ca, sa = math.cos(aoa), math.sin(aoa)
    s_w = s_le + 0.35 * chord + ds_local * ca - z_p * sa
    z_w = z_ref + ds_local * sa + z_p * ca
    return float(x), float(s_w), float(z_w)


def _drs_flap_params(x):
    """Exact 3D station parameters (s_le, chord, z_ref, aoa_rad) for Upper Active-DRS Wing Flap (shifted forward 0.11m)."""
    ax = abs(float(x))
    half_span = WING_SPEC["blade_span_half"]  # 0.935
    u = clamp(ax / half_span, 0.0, 1.0)
    # Uniform sweep matching lower main plane so the crisp ~26 mm DRS slot stays razor-consistent across span
    s_le = WING_SPEC["drs_s_le"] + WING_DS + 0.014 * (u ** 1.65)
    chord = 0.240 * (1.0 - 0.032 * (u ** 1.80))
    # Positioned cleanly ABOVE the 1.312m roofline (~1.344..1.384m) with crisp ~26mm open DRS slot!
    z_ref = 1.344 + 0.010 * (u ** 1.35)
    aoa = math.radians(10.8 + 0.5 * u)
    return s_le, chord, z_ref, aoa


def _drs_flap_pt(x, xi, upper=True):
    """Evaluate 3D working-space point (x, s, z) on Upper Active-DRS Wing Flap."""
    s_le, chord, z_ref, aoa = _drs_flap_params(x)
    r_te_rel = 0.00125 / max(chord, 1e-4)
    z_u, z_l = _inverted_airfoil(xi, t_rel=0.090, camber=-0.036, r_te_rel=r_te_rel)
    z_p = (z_u if upper else z_l) * chord
    ds_local = (xi - 0.35) * chord
    ca, sa = math.cos(aoa), math.sin(aoa)
    s_w = s_le + 0.35 * chord + ds_local * ca - z_p * sa
    z_w = z_ref + ds_local * sa + z_p * ca
    return float(x), float(s_w), float(z_w)


def _endplate_center_x(z):
    """Subtle inward-canted 992 GT3 RS endplate plane x(z) centered cleanly on blade_span_half=0.935."""
    t = clamp((float(z) - WING_EP_Z_BOT) / max(WING_EP_Z_TOP - WING_EP_Z_BOT, 1e-4), 0.0, 1.0)
    return WING_SPEC["blade_span_half"] + 0.0025 - 0.0050 * t


def build_gt3rs_wing():
    """Build the centerpiece 992 GT3 RS Active-DRS Dual-Element Swan-Neck Rear Wing."""
    half_span = WING_SPEC["blade_span_half"]  # 0.935
    mount_x = WING_SPEC["mount_x"]            # 0.345
    # Decklid base plates sit cleanly on louvered rear decklid (2.745..3.258) to support forward-shifted swan-neck!
    s_m0 = 2.830
    s_m1 = 3.050

    # Dense cosine-clustered chord sampling (32 stations per side + 5 rounded TE arc stations = 68 smooth ring verts!)
    n_half = 32
    phi = np.linspace(0.0, math.pi, n_half)
    xi_upper = 0.5 * (1.0 - np.cos(phi))      # 0 (LE) -> 1 (TE)

    # ---- 1A. Lower Main Wing Plane (Wing_MainPlane — Signature Shark Blue 'Cat') ----
    n_span = 73
    xs_main = np.linspace(-(half_span - 0.0005), half_span - 0.0005, n_span)
    sample_ring = _airfoil_ring(0.0, *_main_wing_params(0.0), 0.104, -0.032, xi_upper, te_radius=0.00125)
    grid_main = np.zeros((n_span, len(sample_ring), 3), float)
    for i, xv in enumerate(xs_main):
        grid_main[i] = _airfoil_ring(xv, *_main_wing_params(xv), 0.104, -0.032, xi_upper, te_radius=0.00125)

    _loft_grid_obj(
        "Wing_MainPlane",
        grid_main,
        "Cat",
        closed_j=True,
        cap_ends=(True, True),
        uv_scale=0.0,
        mirror=False,
        sharp_angle=56.0,
        weighted=False,
    )

    # ---- 1B. Upper Active-DRS Wing Flap (Wing_DRSFlap — Deep Gloss 2x2 Twill Carbon, uv=7.5) ----
    # Terminate 1.0 mm inside endplate midplane so the canted 9mm endplate seals the tips cleanly
    xs_drs = np.linspace(-(half_span - 0.0010), half_span - 0.0010, n_span)
    grid_drs = np.zeros((n_span, len(sample_ring), 3), float)
    for i, xv in enumerate(xs_drs):
        grid_drs[i] = _airfoil_ring(xv, *_drs_flap_params(xv), 0.090, -0.036, xi_upper, te_radius=0.00125)

    _loft_grid_obj(
        "Wing_DRSFlap",
        grid_drs,
        "Carbon",
        closed_j=True,
        cap_ends=(True, True),
        uv_scale=7.5,
        mirror=False,
        sharp_angle=56.0,
        weighted=False,
    )

    # ---- 1C. Sleek Elongated Swept-Back Matte-Carbon Endplates (Wing_Endplate, ±0.935m, 9mm thick) ----
    # Matches 01_side_crop.png, 03_rear34_low_crop.png & 06_rear34_high_crop.png:
    # Long, narrow, aggressively rearward-raked teardrop/parallelogram blade hugging both wing elements
    # closely (total length ~0.47m, slim depth ~0.11m perpendicular to wing pitch, z=1.242..1.404m).
    z_eb = WING_EP_Z_BOT  # 1.242
    z_et = WING_EP_Z_TOP  # 1.404
    ep_2d = bulat(
        [
            (3.035, 1.268),         # Sleek forward-raked lower-leading nose (ahead of main LE 3.094)
            (3.072, z_eb),          # Smooth front lower keel cleanly beneath main plane
            (3.265, z_eb + 0.006),  # Taut lower keel hugging under lower main plane
            (3.368, 1.288),         # Sleek upward-sweeping rear belly climbing behind main TE
            (3.465, 1.342),         # Aggressive diagonal lower-rear slash behind DRS flap
            (3.508, z_et - 0.010),  # Sharp rearward-swept upper-trailing wingtip peak
            (3.478, z_et),          # Exact top crest z=1.404m!
            (3.255, 1.386),         # Long sleek gently rising upper edge
            (3.082, 1.360),         # Swept-back upper-leading shoulder
        ],
        [0.014, 0.014, 0.020, 0.022, 0.018, 0.010, 0.010, 0.024, 0.016],
        n=5,
    )
    bm_ep = bmesh.new()
    cor(
        bm_ep,
        lambda s_v, z_v, dx: B(_endplate_center_x(z_v) + dx, s_v, z_v),
        ep_2d,
        t0=-0.0045,
        t1=0.0045,
        r0=0.0022,
        r1=0.0022,
        n=4,
    )
    _apply_planar_uv(bm_ep, scale=8.5, axes=(1, 2))
    new_obj("Wing_Endplate", bm_ep, "Carbon_Matte", mirror=True, sharp_angle=44.0)

    # Subtle outer gloss-carbon lower endplate contour rib (adds crisp catchlight along swept lower keel)
    strake_2d = bulat(
        [
            (3.080, z_eb + 0.008),
            (3.262, z_eb + 0.013),
            (3.352, 1.286),
            (3.342, 1.298),
            (3.256, z_eb + 0.026),
            (3.076, z_eb + 0.022),
        ],
        0.005,
        n=3,
    )
    bm_st = bmesh.new()
    cor(
        bm_st,
        lambda s_v, z_v, dx: B(_endplate_center_x(z_v) + 0.0042 + dx, s_v, z_v),
        strake_2d,
        t0=0.0,
        t1=0.0024,
        r0=0.0008,
        r1=0.0010,
        n=2,
    )
    _apply_planar_uv(bm_st, scale=8.5, axes=(1, 2))
    new_obj("Wing_Endplate_Strake", bm_st, "Carbon", mirror=True, sharp_angle=44.0)

    # ---- 1D. Twin Tall Angled CNC Swan-Neck Uprights (x = ±0.345) ----
    z_m0 = _deck_z(mount_x, s_m0)
    z_m1 = _deck_z(mount_x, s_m1)

    # Exact contact coordinates on upper surfaces of both wing elements at x = mount_x
    _, s_mc_f, z_mc_f = _main_wing_pt(mount_x, 0.14, upper=True)
    _, s_mc_m, z_mc_m = _main_wing_pt(mount_x, 0.34, upper=True)
    _, s_mc_r, z_mc_r = _main_wing_pt(mount_x, 0.52, upper=True)
    _, s_dc_f, z_dc_f = _drs_flap_pt(mount_x, 0.12, upper=True)
    _, s_dc_r, z_dc_r = _drs_flap_pt(mount_x, 0.44, upper=True)
    _, s_dl_p, z_dl_p = _drs_flap_pt(mount_x, 0.22, upper=False)

    # 1) Sculpted Decklid CNC Mounting Base Plates conforming cleanly to DECK_M (s=2.825..3.055)
    base_2d = bulat(
        [
            (-0.026, s_m0 - 0.005),
            ( 0.026, s_m0 - 0.005),
            ( 0.024, s_m1 + 0.005),
            (-0.024, s_m1 + 0.005),
        ],
        0.009,
        n=4,
    )
    bm_base = bmesh.new()

    def xf_base(dx, s_v, dz):
        xw = mount_x + dx
        return B(xw, s_v, _deck_z(xw, s_v) + dz)

    cor(bm_base, xf_base, base_2d, t0=-0.010, t1=0.010, r0=0.001, r1=0.0024, n=3)
    new_obj("GT3RS_Wing_Base_Plates", bm_base, "Alumunium_Anodized", mirror=True, sharp_angle=40.0)

    # 2) Tall Angled CNC Swan-Neck Upright Arms (Cat_Hitam) with TWO real A-frame truss cutouts!
    # Sweeps tautly UP & REARWARD from DECK_M, arches gracefully OVER wing LE (s=3.083), and
    # drops cleanly onto the upper surface of Wing_MainPlane (s=3.114..3.200) while supporting the DRS pod!
    upright_outer = bulat(
        [
            (s_m0 + 0.004, z_m0 - 0.006),      # Front root embedded solidly into decklid base
            (2.878, 1.078),                    # Swept-back aggressive leading spar (~21 deg rake)
            (2.922, 1.198),
            (2.968, 1.306),                    # Rising proudly ahead of Wing_MainPlane LE
            (3.012, 1.366),                    # Swan-neck front crown
            (3.082, 1.384),                    # Arch crest OVER airfoil top (cleanly below 1.404!)
            (3.162, 1.380),                    # Rear crown bridging into hydraulic DRS actuator
            (3.190, 1.344),                    # Rear shoulder of swan-neck hook
            (s_mc_r - 0.012, z_mc_r + 0.002),  # Rear top-mount engagement on Wing_MainPlane
            (s_mc_f - 0.004, z_mc_f + 0.002),  # Front top-mount engagement on Wing_MainPlane
            (3.102, 1.322),                    # Inner gooseneck arch clearing MainPlane LE cleanly
            (3.065, 1.314),
            (3.054, 1.258),                    # Rear spar descending cleanly AHEAD of MainPlane LE (3.083)
            (3.050, 1.132),
            (s_m1 - 0.004, z_m1 - 0.008),      # Rear root embedded solidly into decklid base
        ],
        [0.006, 0.020, 0.020, 0.022, 0.020, 0.022, 0.018, 0.012, 0.005, 0.005, 0.014, 0.014, 0.018, 0.018, 0.006],
        n=6,
    )

    # 2 bold CNC-machined A-frame weight-reduction through-cutouts matching 01_side_crop.png!
    cutout_lo = bulat(
        [
            (2.878, 0.996),
            (3.016, 0.986),
            (3.022, 1.132),
            (2.930, 1.136),
        ],
        0.010,
        n=4,
    )
    cutout_hi = bulat(
        [
            (2.944, 1.176),
            (3.024, 1.172),
            (3.030, 1.274),
            (2.986, 1.278),
        ],
        0.009,
        n=4,
    )

    bm_pyl = bmesh.new()
    cor(
        bm_pyl,
        lambda s_v, z_v, dx: B(mount_x + dx, s_v, z_v),
        upright_outer,
        lubang=[cutout_lo, cutout_hi],
        t0=-0.0085,
        t1=0.0085,
        r0=0.0022,
        r1=0.0022,
        n=3,
    )
    new_obj("GT3RS_Wing_Pylons", bm_pyl, "Cat_Hitam", mirror=True, sharp_angle=38.0)

    # 3) Recessed CNC Anodized Side Cheek Plates, Main-Plane Top-Mount Clevises & Lower Gussets
    bm_clev = bmesh.new()

    # Recessed machined CNC reinforcement frame around the upper swan-neck head (both sides of upright)
    neck_cheek_2d = bulat(
        [
            (3.016, 1.326),
            (3.154, 1.326),
            (3.154, 1.372),
            (3.036, 1.372),
        ],
        0.007,
        n=3,
    )
    neck_pocket_2d = bulat(
        [
            (3.042, 1.339),
            (3.132, 1.339),
            (3.132, 1.359),
            (3.054, 1.359),
        ],
        0.004,
        n=3,
    )
    for side_x in (-1.0, 1.0):
        xlo = mount_x + (0.0082 if side_x > 0 else -0.0114)
        cor(
            bm_clev,
            lambda s_v, z_v, dx, x0=xlo: B(x0 + dx, s_v, z_v),
            neck_cheek_2d,
            lubang=[neck_pocket_2d],
            t0=0.0,
            t1=0.0032,
            r0=0.0008,
            r1=0.0008,
            n=2,
        )

    # Twin top-mount clevis cheek plates gripping Wing_MainPlane upper surface
    clev_main_2d = bulat(
        [
            (s_mc_f - 0.008, z_mc_f - 0.002),
            (s_mc_r - 0.004, z_mc_r - 0.002),
            (s_mc_r - 0.010, z_mc_r + 0.028),
            (s_mc_f + 0.004, z_mc_f + 0.026),
        ],
        0.004,
        n=3,
    )
    for side_x in (-1.0, 1.0):
        xlo = mount_x + (0.0082 if side_x > 0 else -0.0142)
        cor(
            bm_clev,
            lambda s_v, z_v, dx, x0=xlo: B(x0 + dx, s_v, z_v),
            clev_main_2d,
            t0=0.0,
            t1=0.0060,
            r0=0.0012,
            r1=0.0012,
            n=2,
        )

    # Conforming bonding shoe seated cleanly on Wing_MainPlane upper surface
    shoe_m_2d = bulat(
        [
            (-0.018, s_mc_f - 0.010),
            ( 0.018, s_mc_f - 0.010),
            ( 0.018, s_mc_r - 0.002),
            (-0.018, s_mc_r - 0.002),
        ],
        0.005,
        n=3,
    )
    s_span_m = max(s_mc_r - s_mc_f, 1e-4)

    def xf_shoe_main(dx, s_v, dz):
        u_s = clamp((s_v - s_mc_f) / s_span_m, 0.0, 1.0)
        xi_v = 0.14 + 0.38 * u_s
        _, _, z_u = _main_wing_pt(mount_x + dx, xi_v, upper=True)
        return B(mount_x + dx, s_v, z_u + dz)

    cor(bm_clev, xf_shoe_main, shoe_m_2d, t0=-0.0015, t1=0.0050, r0=0.0010, r1=0.0012, n=2)

    # Lower upright-to-base CNC gusset cheek plates
    gus_2d = bulat(
        [
            (s_m0 + 0.008, z_m0 + 0.006),
            (s_m1 - 0.008, z_m1 + 0.006),
            (s_m1 - 0.012, z_m1 + 0.032),
            (s_m0 + 0.018, z_m0 + 0.032),
        ],
        0.004,
        n=3,
    )
    for side_x in (-1.0, 1.0):
        xlo = mount_x + (0.0082 if side_x > 0 else -0.0142)
        cor(
            bm_clev,
            lambda s_v, z_v, dx, x0=xlo: B(x0 + dx, s_v, z_v),
            gus_2d,
            t0=0.0,
            t1=0.0060,
            r0=0.0010,
            r1=0.0010,
            n=2,
        )
    new_obj("GT3RS_Wing_Clevises", bm_clev, "Alumunium_Anodized", mirror=True, sharp_angle=38.0)

    # ---- 1E. Compact Hydraulic DRS Actuator Housings & Pivoting Linkages ----
    bm_drs_alu = bmesh.new()
    bm_drs_rod = bmesh.new()

    # Main CNC hydraulic DRS cylinder barrel nestled right on the swan-neck crown (pointing toward DRS flap)
    p_cyl_a = B(mount_x, 3.082, 1.374)
    p_cyl_b = B(mount_x, 3.188, 1.354)
    cyl_dir = (p_cyl_b - p_cyl_a).normalized()
    add_cyl(bm_drs_alu, p_cyl_a, p_cyl_b, 0.0140, seg=20)
    # Rear anodized seal gland nut & front end-cap
    add_cyl(bm_drs_alu, p_cyl_a - cyl_dir * 0.010, p_cyl_a, 0.0115, seg=18)
    add_cyl(bm_drs_alu, p_cyl_b, p_cyl_b + cyl_dir * 0.012, 0.0100, seg=16)

    # Twin sculpted CNC top-bridge pivot arms bridging from swan-neck crown cleanly over to Wing_DRSFlap top!
    drs_arm_2d = bulat(
        [
            (3.132, 1.364),
            (3.228, 1.352),
            (s_dc_r + 0.006, z_dc_r + 0.001),
            (s_dc_r + 0.002, z_dc_r + 0.018),
            (3.218, 1.380),
            (3.132, 1.384),
        ],
        0.004,
        n=3,
    )
    for side_x in (-1.0, 1.0):
        xlo = mount_x + (0.0075 if side_x > 0 else -0.0130)
        cor(
            bm_drs_alu,
            lambda s_v, z_v, dx, x0=xlo: B(x0 + dx, s_v, z_v),
            drs_arm_2d,
            t0=0.0,
            t1=0.0055,
            r0=0.0010,
            r1=0.0010,
            n=2,
        )

    # DRS Flap upper top-mount bonding shoe
    shoe_d_2d = bulat(
        [
            (-0.016, s_dc_f - 0.006),
            ( 0.016, s_dc_f - 0.006),
            ( 0.016, s_dc_r + 0.010),
            (-0.016, s_dc_r + 0.010),
        ],
        0.004,
        n=3,
    )
    s_span_d = max(s_dc_r - s_dc_f, 1e-4)

    def xf_shoe_drs(dx, s_v, dz):
        u_s = clamp((s_v - s_dc_f) / s_span_d, 0.0, 1.0)
        xi_v = 0.12 + 0.32 * u_s
        _, _, z_u = _drs_flap_pt(mount_x + dx, xi_v, upper=True)
        return B(mount_x + dx, s_v, z_u + dz)

    cor(bm_drs_alu, xf_shoe_drs, shoe_d_2d, t0=-0.0012, t1=0.0042, r0=0.0008, r1=0.0010, n=2)

    # Lower DRS flap bellcrank tab & hydraulic actuator pushrod linkage inside the open DRS slot!
    p_rod_end = B(mount_x, s_dl_p, z_dl_p - 0.010)
    # Chrome hydraulic piston rod extending cleanly from cylinder gland to DRS bellcrank clevis
    add_cyl(bm_drs_rod, p_cyl_b + cyl_dir * 0.008, p_rod_end, 0.0045, seg=14)
    # Bellcrank clevis yoke on underside of Wing_DRSFlap
    common.add_box(bm_drs_alu, p_rod_end + Vector((0.0, 0.0, 0.006)), (0.016, 0.024, 0.018), bev=0.0015)

    bmesh.ops.recalc_face_normals(bm_drs_alu, faces=bm_drs_alu.faces)
    bmesh.ops.recalc_face_normals(bm_drs_rod, faces=bm_drs_rod.faces)
    new_obj("GT3RS_Wing_DRS_Actuators", bm_drs_alu, "Alumunium_Anodized", mirror=True, sharp_angle=38.0)
    new_obj("GT3RS_Wing_DRS_Pistons", bm_drs_rod, "Krom", mirror=True, sharp_angle=40.0)

    # ---- 1F. Flush Countersunk Titanium Motorsport Hardware (Endplate, Clevis, DRS Pivot & Base Bolts) ----
    bm_hw = bmesh.new()

    # Subtle flush countersunk Titanium bolts along Lower Main Plane & Upper DRS Flap chords on Endplates
    for xi_b in (0.20, 0.54, 0.82):
        _, s_u, z_u = _main_wing_pt(half_span, xi_b, upper=True)
        _, s_l, z_l = _main_wing_pt(half_span, xi_b, upper=False)
        zm = 0.5 * (z_u + z_l)
        sm = 0.5 * (s_u + s_l)
        baut(bm_hw, B(_endplate_center_x(zm) + 0.0043, sm, zm), Vector((1.0, 0.0, 0.03)).normalized(), r=0.0032, h=0.0014, jenis="L", ring=False)

    for xi_b in (0.26, 0.68):
        _, s_u, z_u = _drs_flap_pt(half_span, xi_b, upper=True)
        _, s_l, z_l = _drs_flap_pt(half_span, xi_b, upper=False)
        zm = 0.5 * (z_u + z_l)
        sm = 0.5 * (s_u + s_l)
        baut(bm_hw, B(_endplate_center_x(zm) + 0.0043, sm, zm), Vector((1.0, 0.0, 0.03)).normalized(), r=0.0030, h=0.0014, jenis="L", ring=False)

    # Titanium cross-bolts on upper swan-neck clevis, DRS pivot hinge, and upright side CNC frames
    side_bolts = [
        (s_mc_f + 0.012, z_mc_f + 0.014, 0.0142, 0.0042),
        (s_mc_r - 0.022, z_mc_r + 0.014, 0.0142, 0.0042),
        (3.154, 1.374, 0.0130, 0.0044),                  # DRS actuator top pivot pin
        (s_dc_r - 0.012, z_dc_r + 0.010, 0.0130, 0.0040),# DRS flap hinge bolt
        (s_dl_p, z_dl_p - 0.010, 0.0090, 0.0036),        # DRS hydraulic pushrod clevis pin
        (3.048, 1.350, 0.0114, 0.0036),                  # Swan-neck CNC cheek bolt front
        (3.124, 1.350, 0.0114, 0.0036),                  # Swan-neck CNC cheek bolt rear
        (s_m0 + 0.038, z_m0 + 0.019, 0.0142, 0.0040),    # Lower base gusset bolt front
        (s_m1 - 0.038, z_m1 + 0.019, 0.0142, 0.0040),    # Lower base gusset bolt rear
    ]
    for s_b, z_b, x_off, r_b in side_bolts:
        baut(bm_hw, B(mount_x + x_off, s_b, z_b), Vector((1.0, 0.0, 0.0)), r=r_b, h=0.0024, jenis="L", ring=True)
        baut(bm_hw, B(mount_x - x_off, s_b, z_b), Vector((-1.0, 0.0, 0.0)), r=r_b, h=0.0024, jenis="L", ring=True)

    # 4 Titanium base mounting bolts securing each decklid mounting plate
    for dx_b in (-0.016, 0.016):
        for s_b in (s_m0 + 0.018, s_m1 - 0.018):
            xw = mount_x + dx_b
            zb = _deck_z(xw, s_b) + 0.0098
            baut(bm_hw, B(xw, s_b, zb), Vector((0.0, 0.0, 1.0)), r=0.0038, h=0.0022, jenis="L", ring=True)

    bmesh.ops.recalc_face_normals(bm_hw, faces=bm_hw.faces)
    new_obj("GT3RS_Wing_Hardware", bm_hw, "Baut_Titanium", mirror=True, sharp_angle=40.0)


# ================================================================ 2. FRONT WHEEL-WELL VERTICAL AERO BLADES & SLIM CORNER SPAT
def build_front_wake_blades():
    """Sleek 992 GT3 RS curved vertical matte-dark front wake blades (z=0.100..0.648) + slim ~35mm front arch edge trim."""
    # ---- 2A. Sleek Curved Vertical Matte-Dark Aero Wake Blade (Front_Wake_Blade, mirrored) ----
    # Tightly hugs ARCH_F_SZ all the way up into the open fender brow (z=0.648) and curves gracefully
    # inward into the concave door step matching 01_side_crop.png & 02_front34_crop.png!
    n_z = 40
    zs = np.linspace(0.100, 0.648, n_z)

    n_prof = 14
    t_air = np.linspace(0.0, 1.0, 7)
    grid_blade = np.zeros((n_z, n_prof, 3), float)

    zk = [0.100, 0.148, 0.230, 0.350, 0.480, 0.580, 0.648]
    # Sleek tapered trailing edge: crisp lower aero foot into Side_Skirt, sharp narrow vertical blade above!
    s_te_k = [0.436, 0.426, 0.415, 0.420, 0.402, 0.362, 0.318]

    for i, zv in enumerate(zs):
        u_z = clamp((zv - 0.100) / (0.648 - 0.100), 0.0, 1.0)
        # Leading edge hugs ARCH_F_SZ circular rear arc + 4mm clearance ALL THE WAY UP (no awkward upper gap!)
        s_le = max(0.228, _arch_f_rear_s(zv) + 0.004)
        s_te = max(s_le + 0.044, float(pchip(zk, s_te_k, zv)[0]))
        chord = s_te - s_le

        # Leading edge aligns tightly with front fender arch outer plane (never sticking out blocky!)
        x_sisi_le = _sisi_x(s_le, zv)
        x_sisi_te = _sisi_x(s_te, zv)
        flare_le = 0.014 * (1.0 - 0.78 * (u_z ** 1.25)) + 0.002
        x_le_out = x_sisi_le + flare_le
        # Trailing edge curves gracefully INWARD toward the concave door step (x_sisi_te + 7..12 mm!)
        x_te_target = x_sisi_te + 0.012 * (1.0 - 0.45 * u_z)
        x_curve_in = min(-0.008, x_te_target - x_le_out)

        # Sleek thin sharp motorsport airfoil section (~11..14 mm thick instead of chunky 24 mm slab!)
        thick_half = 0.0068 - 0.0014 * u_z

        ring = []
        # Outer smooth surface: LE -> TE
        for k, xi in enumerate(t_air):
            sv = s_le + chord * xi
            th = thick_half * (0.28 + 0.72 * math.sin(clamp(xi, 0.0, 1.0) ** 0.75 * math.pi))
            if k == 0:
                th = thick_half * 0.24
            elif k == len(t_air) - 1:
                th = 0.0018
            x_c = (x_le_out - thick_half) + x_curve_in * (xi ** 1.35)
            ring.append((x_c + th, sv, zv))
        # Inner wake-channel surface: TE -> LE
        for k, xi in enumerate(reversed(t_air)):
            sv = s_le + chord * xi
            th = thick_half * (0.28 + 0.72 * math.sin(clamp(xi, 0.0, 1.0) ** 0.75 * math.pi))
            if k == 0:
                th = 0.0018
            elif k == len(t_air) - 1:
                th = thick_half * 0.24
            x_c = (x_le_out - thick_half) + x_curve_in * (xi ** 1.35)
            ring.append((x_c - th, sv, zv))
        grid_blade[i] = ring

    _loft_grid_obj(
        "Front_Wake_Blade",
        grid_blade,
        "Plastik_Aero",
        closed_j=True,
        cap_ends=(True, True),
        uv_scale=0.0,
        mirror=True,
        sharp_angle=46.0,
    )

    # ---- 2B. Lower Horizontal Aero Foot flowing cleanly into Side_Skirt (z=0.102..0.144) ----
    # Bridges solidly from recessed door waist SISI(s, z) outward to Front_Wake_Blade bottom!
    n_f = 20
    s_ft = np.linspace(0.286, 0.440, n_f)
    grid_foot = np.zeros((n_f, 8, 3), float)
    for i, sv in enumerate(s_ft):
        t_f = (sv - 0.286) / (0.440 - 0.286)
        xb_lo = _sisi_x(sv, 0.105) - 0.020
        xb_hi = _sisi_x(sv, 0.142) - 0.016
        # Outer edge steps smoothly from sleek blade bottom (~0.903) cleanly into slim Side_Skirt (~0.886)
        x_base_o = _sisi_x(sv, 0.108)
        x_o = x_base_o + 0.015 * (1.0 - mulus((t_f - 0.50) / 0.50)) + 0.018 * mulus((t_f - 0.50) / 0.50)
        z_top = 0.142 - 0.004 * mulus((t_f - 0.50) / 0.50)
        grid_foot[i] = [
            (xb_hi,        sv, z_top),
            (x_o - 0.008,  sv, z_top),
            (x_o,          sv, z_top - 0.008),
            (x_o + 0.001,  sv, 0.114),
            (x_o - 0.004,  sv, 0.104),
            (x_o - 0.014,  sv, 0.102),
            (xb_lo,        sv, 0.102),
            (xb_lo,        sv, 0.122),
        ]

    _loft_grid_obj(
        "Front_Wake_Blade_Foot",
        grid_foot,
        "Plastik_Aero",
        closed_j=True,
        cap_ends=(True, True),
        uv_scale=0.0,
        mirror=True,
        sharp_angle=44.0,
    )

    # ---- 2C. Upper Fender-to-Blade Bridge & Recessed Inner Wake Guide Strut ----
    # Strictly tucked inside blade inner face so nothing pokes out past the sleek blade!
    for sub_name, z_lo, z_hi, s_a, s_b, x_inset in (
        ("Front_Wake_Blade_TopBridge", 0.626, 0.646, 0.242, 0.312, 0.004),
        ("Front_Wake_Blade_MidVane",   0.376, 0.388, 0.384, 0.408, 0.008),
    ):
        n_b = 10
        s_arr = np.linspace(s_a, s_b, n_b)
        g_br = np.zeros((n_b, 6, 3), float)
        for i, sv in enumerate(s_arr):
            z_m = 0.5 * (z_lo + z_hi)
            x_in = _sisi_x(sv, z_m) - 0.018
            x_outer = _sisi_x(sv, z_m) + 0.006 - x_inset
            g_br[i] = [
                (x_in,            sv, z_hi),
                (x_outer - 0.003, sv, z_hi),
                (x_outer,         sv, z_m),
                (x_outer - 0.003, sv, z_lo),
                (x_in,            sv, z_lo),
                (x_in,            sv, z_m),
            ]
        _loft_grid_obj(
            sub_name,
            g_br,
            "Plastik_Aero",
            closed_j=True,
            cap_ends=(True, True),
            uv_scale=0.0,
            mirror=True,
            sharp_angle=44.0,
        )

    # ---- 2D. Sleek Slim 992 GT3 RS Front Bumper Corner Vertical Wheel-Arch Edge Lip (Front_Arch_Spat, mirrored) ----
    # Replaces clunky triangular fin: leaves front cheek clean painted Shark Blue down to a crisp, slim (~35mm deep)
    # matte-dark vertical wheel-arch edge trim hugging ARCH_F_SZ (z=0.094..0.345), matching 01_side & 02_front34!
    n_sp = 26
    z_sp = np.linspace(0.094, 0.345, n_sp)
    grid_spat = np.zeros((n_sp, 10, 3), float)
    for i, zv in enumerate(z_sp):
        u_z = clamp((zv - 0.094) / (0.345 - 0.094), 0.0, 1.0)
        # Rear edge hugs front wheel arch arc - 4mm clearance (strictly clear of R_BAN_F=0.348!)
        s_rear = _arch_f_front_s(zv) - 0.004
        # Slim ~36mm fore-aft edge trim at bottom tapering smoothly to ~22mm at top (NEVER covers blue bumper cheek!)
        depth_s = 0.038 * (1.0 - 0.42 * (u_z ** 0.90))
        s_front = s_rear - depth_s
        s_mid = 0.5 * (s_front + s_rear)

        x_sisi_f = _sisi_x(s_front, zv)
        x_sisi_r = _sisi_x(s_rear, zv)
        x_in_f = x_sisi_f - 0.015
        x_in_r = x_sisi_r - 0.015

        # Subtle flush-to-crisp vertical lip (+11 mm at splitter corner tapering cleanly to +3 mm flush at top!)
        lip_out = 0.011 * (1.0 - 0.72 * float(mulus(u_z))) + 0.003
        x_o_f = x_sisi_f + lip_out * 0.45
        x_o_r = x_sisi_r + lip_out
        x_o_m = 0.5 * (x_o_f + x_o_r) + 0.002 * (1.0 - u_z)

        grid_spat[i] = [
            (x_in_f,        s_front, zv),
            (x_o_f - 0.004, s_front, zv),
            (x_o_f,         s_front + 0.005, zv),
            (x_o_m,         s_mid,   zv),
            (x_o_r,         s_rear - 0.005, zv),
            (x_o_r - 0.004, s_rear,  zv),
            (x_o_r - 0.012, s_rear,  zv),
            (x_in_r,        s_rear,  zv),
            (0.5 * (x_in_f + x_in_r), s_mid, zv),
            (x_in_f,        s_front + 0.004, zv),
        ]

    _loft_grid_obj(
        "Front_Arch_Spat",
        grid_spat,
        "Plastik_Aero",
        closed_j=True,
        cap_ends=(True, True),
        uv_scale=0.0,
        mirror=True,
        sharp_angle=44.0,
    )


# ================================================================ 3. FULL-WIDTH MATTE-DARK FRONT SPLITTER
def _splitter_front_edge_s(ax):
    """Smooth full-width front chin splitter leading edge s(|x|) protruding cleanly to s=-1.035 at center."""
    ax = abs(float(ax))
    # Follow DEPAN_M curvature + crisp motorsport protruding lip (~52mm center, tapering gracefully to corners)
    xk = [0.00, 0.22, 0.45, 0.66, 0.80, 0.88, 0.910]
    sk = [-1.035, -1.022, -0.980, -0.906, -0.822, -0.735, -0.635]
    return float(pchip(xk, sk, clamp(ax, 0.0, 0.910))[0])


def build_front_splitter():
    """Full-width sculpted matte-dark front splitter hugging DEPAN_M (z>=0.088m) + sleek low corner dive edge."""
    # ---- 3A. Main Full-Width Sculpted Matte-Dark Splitter Blade (z = 0.088 .. 0.114) ----
    xs_r = np.array([0.00, 0.14, 0.28, 0.42, 0.56, 0.68, 0.78, 0.855, 0.896, 0.910, 0.908])
    ss_r = np.array([_splitter_front_edge_s(x) for x in xs_r[:-2]] + [-0.500, -0.305])

    tk = np.linspace(0.0, 1.0, len(xs_r))
    t_eval = np.linspace(0.0, 1.0, 32)
    xr_s = pchip(tk, xs_r, t_eval)
    sr_s = pchip(tk, ss_r, t_eval)

    front_right = [(float(x), float(s)) for x, s in zip(xr_s, sr_s)]
    front_left = [(-x, s) for x, s in reversed(front_right[1:])]
    poly_raw = front_left + front_right + [(0.85, -0.305), (0.64, -0.355), (0.00, -0.355), (-0.64, -0.355), (-0.85, -0.305)]

    poly_clean = []
    for p in poly_raw:
        if not poly_clean or math.hypot(p[0] - poly_clean[-1][0], p[1] - poly_clean[-1][1]) > 0.004:
            poly_clean.append(p)
    if math.hypot(poly_clean[0][0] - poly_clean[-1][0], poly_clean[0][1] - poly_clean[-1][1]) < 0.004:
        poly_clean.pop()

    def xf_splitter(x_v, s_v, z_h):
        # Subtle 992 GT3 RS central smile lift (+4mm in central intake mouth, strictly z >= 0.088m everywhere!)
        center_lift = 0.004 * math.exp(-((x_v / 0.34) ** 2)) * float(mulus((-0.88 - s_v) / 0.16))
        return B(x_v, s_v, z_h + center_lift)

    bm_sp = bmesh.new()
    cor(
        bm_sp,
        xf_splitter,
        poly_clean,
        t0=0.088,
        t1=0.112,
        r0=0.0055,
        r1=0.0065,
        n=4,
        kisi=0.065,
    )
    _apply_planar_uv(bm_sp, scale=8.5, axes=(0, 1))
    new_obj("Splitter_Depan", bm_sp, "Plastik_Aero", mirror=False, sharp_angle=44.0)

    # ---- 3B. Sculpted Chin Collar / Lower Bumper Apron Seal (z = 0.106 .. 0.144) ----
    # Wraps seamlessly along DEPAN_M from -0.895 to +0.895, sealing splitter deck cleanly into lower front bumper!
    n_col = 49
    x_col = np.linspace(-0.895, 0.895, n_col)
    grid_col = np.zeros((n_col, 8, 3), float)
    for i, xv in enumerate(x_col):
        ax = abs(float(xv))
        s_dep_lo = _depan_s(ax, 0.108)
        s_dep_hi = _depan_s(ax, 0.144)
        s_lip = _splitter_front_edge_s(ax) + 0.020
        s_f_lo = min(s_dep_lo - 0.008, s_lip)
        s_f_hi = s_dep_hi - 0.006
        s_bk = min(-0.365, s_dep_hi + 0.130)
        grid_col[i] = [
            (xv, s_f_lo, 0.106),
            (xv, s_f_lo + 0.004, 0.124),
            (xv, s_f_hi, 0.144),
            (xv, s_f_hi + 0.018, 0.146),
            (xv, s_bk, 0.142),
            (xv, s_bk, 0.106),
            (xv, 0.5 * (s_f_lo + s_bk), 0.104),
            (xv, s_f_lo + 0.008, 0.104),
        ]

    _loft_grid_obj(
        "Splitter_Depan_Collar",
        grid_col,
        "Plastik_Aero",
        closed_j=True,
        cap_ends=(True, True),
        uv_scale=0.0,
        mirror=False,
        sharp_angle=44.0,
    )

    # ---- 3C. Sleek Low-Profile Splitter Corner Dive Edge Lip (z = 0.092..0.138, mirrored) ----
    # Crisp subtle lower splitter end-lip (ONLY ~26mm above splitter deck — keeps Shark Blue front cheek clean!)
    fence_2d = bulat(
        [
            (-0.625, 0.092),
            (-0.545, 0.104),
            (-0.420, 0.132),
            (-0.312, 0.138),
            (-0.296, 0.092),
        ],
        [0.008, 0.016, 0.014, 0.008, 0.006],
        n=4,
    )
    bm_fn = bmesh.new()

    def xf_fence(s_v, z_v, dx):
        x_base = _sisi_x(s_v, max(z_v, 0.100)) + 0.013
        x_flare = 0.004 * clamp((z_v - 0.092) / 0.046, 0.0, 1.0)
        return B(x_base + x_flare + dx, s_v, z_v)

    cor(bm_fn, xf_fence, fence_2d, t0=-0.0038, t1=0.0038, r0=0.0014, r1=0.0014, n=3)
    new_obj("Splitter_Depan_Fences", bm_fn, "Plastik_Aero", mirror=True, sharp_angle=42.0)

    # ---- 3D. Lower Chin Intake Vertical Aero Strake Dividers (|x| = 0.455, mirrored) ----
    strake_x = 0.455
    s_str_f = _splitter_front_edge_s(strake_x) + 0.016
    s_str_r = _depan_s(strake_x, 0.160) + 0.065
    div_2d = bulat(
        [
            (s_str_f, 0.104),
            (s_str_r, 0.104),
            (s_str_r, 0.166),
            (s_str_f + 0.028, 0.162),
        ],
        0.006,
        n=3,
    )
    bm_div = bmesh.new()
    cor(
        bm_div,
        lambda s_v, z_v, dx: B(strake_x + dx, s_v, z_v),
        div_2d,
        t0=-0.0060,
        t1=0.0060,
        r0=0.0016,
        r1=0.0016,
        n=2,
    )
    new_obj("Splitter_Depan_Dividers", bm_div, "Plastik_Aero", mirror=True, sharp_angle=42.0)


# ================================================================ 4. SLIM RAZOR-SHARP SIDE-SKIRT AERO BLADES
def build_side_skirts():
    """Slim, dark, razor-sharp matte-aero side-skirt rocker rails & floor-edge blades (s=0.34..2.14, z=0.104..0.146)."""
    # ---- 4A. Continuous Slim Side-Skirt Rail + +18mm Razor Floor-Edge Blade framing GT3 RS decal cleanly ----
    n_s = 46
    s_arr = np.linspace(0.340, 2.142, n_s)

    grid_sk = np.zeros((n_s, 10, 3), float)
    for i, sv in enumerate(s_arr):
        s_arch_hi = _arch_r_front_s(0.146) - 0.006
        s_hi = min(sv, s_arch_hi)

        xb_hi = _sisi_x(s_hi, 0.146)
        xb_mid = _sisi_x(min(sv, _arch_r_front_s(0.126) - 0.004), 0.126)
        xb_lo = _sisi_x(sv, 0.106)

        # Slim crisp +18mm floor-edge aero blade along door (leaving clean Shark Blue ribbon below GT3 RS decal!)
        front_blend = float(mulus((0.45 - sv) / 0.11))
        rear_flare = float(mulus((sv - 1.88) / 0.26))
        blade_ext = 0.018 + 0.005 * front_blend + 0.006 * rear_flare
        x_blade = xb_lo + blade_ext
        x_rail = xb_mid + 0.005 + 0.003 * front_blend
        x_in = 0.700

        grid_sk[i] = [
            (xb_hi - 0.016,   s_hi, 0.146),
            (xb_hi + 0.002,   s_hi, 0.145),   # Flush slim upper rocker bead cleanly below GT3 RS decal (z=0.165)
            (x_rail,          sv,   0.130),   # Sleek lower rocker shoulder
            (x_blade - 0.005, sv,   0.119),   # Crisp horizontal step onto razor aero floor blade
            (x_blade,         sv,   0.116),   # Chamfered outer aero blade top lip
            (x_blade + 0.001, sv,   0.109),   # Thin crisp outer blade vertical edge
            (x_blade - 0.004, sv,   0.104),   # Lower chamfer
            (x_blade - 0.014, sv,   0.104),
            (x_in,            sv,   0.104),   # Flat structural floor-edge undertray return
            (x_in,            sv,   0.128),
        ]

    _loft_grid_obj(
        "Side_Skirt",
        grid_sk,
        "Plastik_Aero",
        closed_j=True,
        cap_ends=(True, True),
        uv_scale=0.0,
        mirror=True,
        sharp_angle=42.0,
    )

    # ---- 4B. Sleek Rear-Arch Leading-Edge Lower Corner Aero Kick (s=2.01..2.138, z=0.104..0.184, mirrored) ----
    kick_2d = bulat(
        [
            (2.010, 0.104),
            (2.065, 0.120),
            (2.104, 0.168),
            (2.114, 0.184),
            (2.122, 0.160),
            (2.138, 0.104),
        ],
        [0.010, 0.016, 0.012, 0.007, 0.007, 0.006],
        n=4,
    )
    bm_kk = bmesh.new()

    def xf_kick(s_v, z_v, dx):
        t_s = clamp((s_v - 2.010) / 0.128, 0.0, 1.0)
        x_base = _sisi_x(s_v, max(z_v, 0.108)) + 0.016 + 0.004 * t_s
        x_lean = 0.004 * clamp((z_v - 0.104) / 0.080, 0.0, 1.0)
        return B(x_base + x_lean + dx, s_v, z_v)

    cor(bm_kk, xf_kick, kick_2d, t0=-0.0038, t1=0.0038, r0=0.0014, r1=0.0014, n=3)
    new_obj("Side_Skirt_RearKick", bm_kk, "Plastik_Aero", mirror=True, sharp_angle=42.0)


# ================================================================ 5. SLEEK VERTICAL REAR WHEEL-ARCH WAKE BLADES & FLUSH CORNER SILL
def build_rear_wake_blades():
    """Sleek 992 GT3 RS vertical matte-dark rear wheel-arch aero blades (z=0.135..0.645) tightly hugging ARCH_R_SZ
    and wrapping smoothly into Apron_Belakang & rear diffuser with ZERO protruding sideways winglets!
    """
    # ---- 5A. Sleek Tight Vertical Rear Wheel-Arch Aero Blade (Rear_Wake_Blade, mirrored) ----
    # Frames the 335 rear tire wake channel cleanly (strictly clear of R_BAN_R=0.365) without protruding sideways!
    n_z = 40
    zs = np.linspace(0.135, 0.645, n_z)
    n_prof = 14
    t_air = np.linspace(0.0, 1.0, 7)
    grid_rb = np.zeros((n_z, n_prof, 3), float)

    zk = [0.135, 0.220, 0.340, 0.460, 0.565, 0.645]
    # Much sleeker, tighter trailing edge stopping cleanly at the rear air-exit channel ahead of blue bumper cheek!
    s_te_k = [3.040, 3.025, 3.005, 2.982, 2.952, 2.912]

    for i, zv in enumerate(zs):
        u_z = clamp((zv - 0.135) / (0.645 - 0.135), 0.0, 1.0)
        # Leading edge hugs rear wheel arch cutout ARCH_R_SZ + 5mm clearance all the way up
        s_le = max(2.738, _arch_r_rear_s(zv) + 0.005)
        s_te = max(s_le + 0.080, float(pchip(zk, s_te_k, zv)[0]))
        chord = s_te - s_le

        # Tightly hugs rear fender haunch width at leading edge & curves smoothly inward into SISI at trailing edge!
        x_sisi_le = _sisi_x(s_le, zv)
        x_sisi_te = _sisi_x(s_te, zv)
        flare_le = 0.012 * (1.0 - 0.85 * (u_z ** 1.3)) + 0.001
        x_le_out = min(0.976, x_sisi_le + flare_le)
        # Trailing edge tucks tightly into SISI (+5..8 mm) -> ZERO sideways winglet protrusion in rear view!
        x_te_target = x_sisi_te + 0.008 * (1.0 - 0.50 * u_z)
        x_inward = min(-0.008, x_te_target - x_le_out)

        # Sleek ~13..15.5 mm cambered motorsport airfoil blade (half-thickness 6.5..7.8 mm)
        thick_half = 0.0078 - 0.0013 * u_z

        ring = []
        for k, xi in enumerate(t_air):
            sv = s_le + chord * xi
            th = thick_half * (0.28 + 0.72 * math.sin(clamp(xi, 0.0, 1.0) ** 0.75 * math.pi))
            if k == 0:
                th = thick_half * 0.24
            elif k == len(t_air) - 1:
                th = 0.0020
            x_c = (x_le_out - thick_half) + x_inward * (xi ** 1.35)
            ring.append((x_c + th, sv, zv))
        for k, xi in enumerate(reversed(t_air)):
            sv = s_le + chord * xi
            th = thick_half * (0.28 + 0.72 * math.sin(clamp(xi, 0.0, 1.0) ** 0.75 * math.pi))
            if k == 0:
                th = 0.0020
            elif k == len(t_air) - 1:
                th = thick_half * 0.24
            x_c = (x_le_out - thick_half) + x_inward * (xi ** 1.35)
            ring.append((x_c - th, sv, zv))
        grid_rb[i] = ring

    _loft_grid_obj(
        "Rear_Wake_Blade",
        grid_rb,
        "Plastik_Aero",
        closed_j=True,
        cap_ends=(True, True),
        uv_scale=0.0,
        mirror=True,
        sharp_angle=46.0,
    )

    # ---- 5B. Recessed Rear Wake-Channel Inner Guide Vanes & Clean Upper Cap ----
    # Strictly tucked INSIDE Rear_Wake_Blade's (s, x) envelope so ZERO stray geometry ever pokes through the fender!
    for sub_name, z_lo, z_hi, s_a, s_b in (
        ("Rear_Wake_Blade_TopCap", 0.628, 0.644, 2.752, 2.896),
        ("Rear_Wake_Blade_VaneHi", 0.465, 0.479, 2.838, 2.956),
        ("Rear_Wake_Blade_VaneLo", 0.305, 0.319, 2.852, 2.988),
    ):
        n_v = 12
        s_arr = np.linspace(s_a, s_b, n_v)
        g_v = np.zeros((n_v, 6, 3), float)
        for i, sv in enumerate(s_arr):
            zm = 0.5 * (z_lo + z_hi)
            x_in = _sisi_x(sv, zm) - 0.022
            # Stay cleanly inside SISI + 0.002 so vane stays recessed inside the wake slot!
            x_o = _sisi_x(sv, zm) + 0.002
            g_v[i] = [
                (x_in,        sv, z_hi),
                (x_o - 0.003, sv, z_hi),
                (x_o,         sv, zm),
                (x_o - 0.003, sv, z_lo),
                (x_in,        sv, z_lo),
                (x_in,        sv, zm),
            ]
        _loft_grid_obj(
            sub_name,
            g_v,
            "Plastik_Aero",
            closed_j=True,
            cap_ends=(True, True),
            uv_scale=0.0,
            mirror=True,
            sharp_angle=44.0,
        )

    # ---- 5C. Flush Swept Lower Rear Bumper Corner Apron Sill integrating smoothly into Rear Diffuser ----
    # Follows SISI tightly behind the rear tire (s=2.785..3.265) and wraps smoothly around the rear corner
    # along BELAKANG_M right into Apron_Belakang (|x|=0.785) & Diffuser_Bingkai_Arch (|x|=0.810)!
    # Matches 01_side_crop.png, 03_rear34_low_crop.png & 06_rear34_high_crop.png — ZERO protruding flat winglet!
    n_side = 24
    n_wrap = 12
    path_pts = []
    # Segment 1: Side wrap along SISI from behind rear tire (s=2.785) to rear bumper corner (s=3.265)
    for k in range(n_side):
        t = k / (n_side - 1)
        sv = 2.785 + (3.265 - 2.785) * t
        zb = 0.135 + 0.022 * (t ** 1.35)
        zt = 0.215 + 0.072 * float(mulus((sv - 2.94) / 0.24))
        xo_sisi = _sisi_x(sv, 0.5 * (zb + zt))
        # Hugs SISI flush (+6 mm crisp matte valance edge, tapering cleanly to +4 mm at rear corner!)
        xo = xo_sisi + 0.007 * (1.0 - 0.45 * t)
        path_pts.append((xo, sv, zb, zt, 0.0))

    # Segment 2: Smooth rear corner wrap along BELAKANG_M inward from x_corner (~0.864) into diffuser arch (x=0.775)
    x_start = path_pts[-1][0]
    for k in range(1, n_wrap):
        t = k / (n_wrap - 1)
        xv = x_start * (1.0 - t) + 0.775 * t
        zb = 0.157 - 0.015 * t
        zt = 0.287 - 0.015 * t
        sv = _belakang_s(xv, 0.5 * (zb + zt)) + 0.003 * (1.0 - t)
        path_pts.append((xv, sv, zb, zt, t))

    grid_sill = np.zeros((len(path_pts), 8, 3), float)
    for i, (xo, sv, zb, zt, w_rear) in enumerate(path_pts):
        zm = 0.5 * (zb + zt)
        # Inner boundary embeds solidly into lower rear body / diffuser arch without crossing center exhaust
        x_in = max(0.710, xo - 0.052)
        s_in = sv - 0.036 * w_rear
        # Crisp subtle 6mm lower valance bevel lip (NO flat sideways shelf!)
        grid_sill[i] = [
            (x_in,        s_in,       zt),
            (xo - 0.003,  sv - 0.002, zt),
            (xo,          sv,         zt - 0.016),
            (xo + 0.002,  sv + 0.002, zb + 0.018),
            (xo,          sv + 0.001, zb + 0.004),
            (xo - 0.008,  sv - 0.003, zb),
            (x_in,        s_in,       zb),
            (x_in,        s_in,       zm),
        ]

    _loft_grid_obj(
        "Rear_Wake_Sill",
        grid_sill,
        "Plastik_Aero",
        closed_j=True,
        cap_ends=(True, True),
        uv_scale=0.0,
        mirror=True,
        sharp_angle=44.0,
    )


# ================================================================ ENTRY POINT
def semua():
    """Build complete Porsche 911 GT3 RS (992) Weissach Active-DRS Wing & Carbon Aero Package."""
    build_gt3rs_wing()
    build_front_wake_blades()
    build_front_splitter()
    build_side_skirts()
    build_rear_wake_blades()
