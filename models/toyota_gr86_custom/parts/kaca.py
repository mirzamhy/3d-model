"""Class-A automotive glazing, ceramic frits, cowl & aero wipers, weatherstrips, and aerodynamic side mirrors
for Toyota GR86 (ZN8) Custom Widebody.

All glazing panels sit strictly on locked master fields (ATAP, SISI) with controlled normal offsets so
tinted glass, ceramic frit masks, weatherstrips, and B-pillar trims have zero gaps and zero Z-fighting.
"""
import math
import bmesh
import numpy as np
from mathutils import Vector

from . import common
from .common import (
    B, HALF_WB,
    new_obj, add_tube, add_cyl, ellipse_2d, rounded_rect_2d, clamp, mulus,
)
from .geometri import (
    SISI, KAPM, ATAP, BAGASI_M,
    DLO_DOOR_SZ, DLO_QUARTER_SZ,
    z_belt, z_roof_rail, x_roof_rail,
    lembar, loft, cor, bulat, rangka3,
)


def _scalar(val):
    arr = np.asarray(val, float).ravel()
    return float(arr[0])


def _expand_poly(pts, scale_xy):
    """Expand or inset a 2D polygon around its centroid by (sx, sy)."""
    arr = np.array(pts, float)
    if len(arr) > 1 and np.allclose(arr[0], arr[-1]):
        arr = arr[:-1]
    cen = arr.mean(0)
    sx, sy = (scale_xy, scale_xy) if np.isscalar(scale_xy) else scale_xy
    out = np.c_[cen[0] + (arr[:, 0] - cen[0]) * sx, cen[1] + (arr[:, 1] - cen[1]) * sy]
    return [tuple(p) for p in out]


# ================================================================ 1. KACA DEPAN (CURVED WINDSHIELD + FRIT)
def kaca_depan():
    s0, s1 = 0.505, 1.070
    s_side = np.linspace(s0, s1, 16)
    r_edge = [(_scalar(x_roof_rail(s)), float(s)) for s in s_side]
    l_edge = [(-_scalar(x_roof_rail(s)), float(s)) for s in reversed(s_side)]
    ws_contour = r_edge + l_edge

    # Main curved laminated windshield glass on ATAP
    lembar(
        "Kaca_Depan", ATAP, ws_contour,
        mat="Kaca_Depan",
        naik=-0.0010, r=0.0012, celah=0.0015, sisip=0.005, h=0.024,
        cermin=False,
    )

    # Ceramic black Frit perimeter mask (naik=-0.0034 so zero Z-fighting beneath Kaca_Depan!)
    # Includes authentic GR86 central upper EyeSight / rearview mirror sensor frit tab!
    frit_outer = (
        [(_scalar(x_roof_rail(s)) + 0.004, float(s)) for s in s_side]
        + [(-_scalar(x_roof_rail(s)) - 0.004, float(s)) for s in reversed(s_side)]
    )

    s_in_lo = 0.558
    s_in_hi = 1.028
    s_in_side = np.linspace(s_in_lo, s_in_hi, 12)
    # Right inner viewing boundary
    in_r = [(_scalar(x_roof_rail(s)) - 0.042, float(s)) for s in s_in_side]
    # Top inner edge dipping down around central EyeSight / mirror camera housing (x = ±0.095, s = 0.960)
    in_top = [
        ( 0.115, s_in_hi),
        ( 0.092, 0.962),
        (-0.092, 0.962),
        (-0.115, s_in_hi),
    ]
    # Left inner viewing boundary
    in_l = [(-_scalar(x_roof_rail(s)) + 0.042, float(s)) for s in reversed(s_in_side)]
    ws_inner_clear = bulat(in_r + in_top + in_l, r=0.020, n=4)

    lembar(
        "Frit_Depan", ATAP, frit_outer,
        lubang=[ws_inner_clear],
        mat="Frit",
        naik=-0.0034, r=0.0, celah=0.0, sisip=0.004, h=0.022,
        cermin=False,
    )

    # Slim rubber perimeter weatherstrips along windshield A-pillars & roof header
    bm_w = bmesh.new()
    prof_side = rounded_rect_2d(0.011, 0.006, 0.002, seg=3)
    pts_side = [B(*ATAP.X([[_scalar(x_roof_rail(s)) + 0.001, s]], 0.0005)[0]) for s in np.linspace(s0, s1, 20)]
    add_tube(bm_w, pts_side, prof_side, closed=False, cap=True)
    new_obj("Karet_Kaca_Depan_Sisi", bm_w, "Karet", mirror=True, sharp_angle=45.0)

    bm_top = bmesh.new()
    xr_top = _scalar(x_roof_rail(s1))
    pts_top = [B(*ATAP.X([[x, s1]], 0.0004)[0]) for x in np.linspace(-xr_top, xr_top, 20)]
    add_tube(bm_top, pts_top, rounded_rect_2d(0.010, 0.005, 0.0018, seg=3), closed=False, cap=True)
    new_obj("Karet_Kaca_Depan_Atas", bm_top, "Karet", sharp_angle=45.0)


# ================================================================ 2. KISI COWL + DUAL SCULPTED AERO WIPERS
def kisi_cowl():
    # Sculpted dark Plastik vented cowl deck bridging hood rear (s=0.472) smoothly under windshield base (s=0.545)
    xs = np.linspace(-0.735, 0.735, 32)
    # Cross-section stations along s (from tucked under hood lip -> depressed plenum tray -> raised windshield seal lip)
    cowl_rings = []
    for xv in xs:
        ax = abs(xv)
        # Rear edge of hood follows slight bow s = 0.496 at center -> 0.475 at x = ±0.72
        s_hood = 0.496 - 0.021 * ((ax / 0.720) ** 2)
        z_hood = _scalar(KAPM.f([[xv, s_hood]]))
        z_ws0 = _scalar(ATAP.f([[xv, 0.508]]))
        z_ws1 = _scalar(ATAP.f([[xv, 0.542]]))

        # 6 longitudinal stations forming a realistic stepped OEM cowl plenum
        ring = [
            (float(xv), s_hood - 0.018, z_hood - 0.022),  # tucked under hood trailing edge
            (float(xv), s_hood - 0.002, z_hood - 0.014),  # dark shadow step
            (float(xv), s_hood + 0.014, z_hood - 0.012),  # recessed plenum floor
            (float(xv), 0.506,          z_ws0  - 0.006),  # cowl rising lip
            (float(xv), 0.514,          z_ws0  - 0.002),  # weatherstrip lip touching windshield base
            (float(xv), 0.544,          z_ws1  - 0.008),  # tucked neatly beneath bottom frit
        ]
        cowl_rings.append(ring)
    loft("Kisi_Cowl", cowl_rings, "Plastik", cermin=False, sudut=38.0)

    # Recessed dark cowl intake vent ribs molded subtly into the plenum tray
    bm_v = bmesh.new()
    for sign in (-1.0, 1.0):
        for k in range(12):
            xv = sign * (0.075 + k * 0.036)
            s_h = 0.496 - 0.021 * ((abs(xv) / 0.720) ** 2)
            z_h = _scalar(KAPM.f([[xv, s_h]]))
            p0 = B(xv, s_h + 0.004, z_h - 0.0135)
            p1 = B(xv, 0.504, _scalar(ATAP.f([[xv, 0.504]])) - 0.0078)
            add_tube(bm_v, [p0, p1], rounded_rect_2d(0.004, 0.0028, 0.0008, seg=2), closed=False, cap=True)
    new_obj("Kisi_Cowl_Rusuk", bm_v, "Plastik", sharp_angle=45.0)

    # Dual Sculpted Aerodynamic Wiper Arms & Frameless Beam Blades resting on lower windshield
    # RHD/JDM GR86 layout (driver on +X):
    # - Wiper 1 (Right/Driver): pivot at (x=+0.50, s=0.510), sweeps inward across x=+0.48..-0.02
    # - Wiper 2 (Left/Pass):    pivot at (x=-0.04, s=0.510), sweeps outward across x=-0.07..-0.59
    wiper_specs = [
        # (name, x_piv, s_piv, x_arm_mid, s_arm_mid, x_arm_end, s_arm_end, x_bl_a, s_bl_a, x_bl_b, s_bl_b)
        ("Wiper_Kanan",  0.505, 0.512,  0.345, 0.548,  0.220, 0.576,  0.475, 0.548, -0.025, 0.596),
        ("Wiper_Kiri",  -0.045, 0.512, -0.205, 0.542, -0.335, 0.566, -0.075, 0.578, -0.585, 0.544),
    ]

    for nama, xp, sp, xam, sam, xae, sae, xba, sba, xbb, sbb in wiper_specs:
        # 1) Wiper pivot cap & arm ("Plastik_Halus")
        bm_arm = bmesh.new()
        p_piv_bot = B(*ATAP.X([[xp, sp]], -0.012)[0])
        p_piv_top = B(*ATAP.X([[xp, sp]],  0.011)[0])
        add_cyl(bm_arm, p_piv_bot, p_piv_top, 0.014, seg=14, r2=0.011)

        # Curved aero arm hugging ATAP at +0.013..+0.016m above glass
        arm_xs = np.linspace(xp, xae, 10)
        arm_ss = [sp * (1 - t) ** 2 + sam * 2 * t * (1 - t) + sae * t ** 2 for t in np.linspace(0, 1, 10)]
        arm_pts = []
        arm_scales = []
        for k, (xa, sa) in enumerate(zip(arm_xs, arm_ss)):
            t = k / (len(arm_xs) - 1)
            dn = 0.010 + 0.008 * math.sin(t * math.pi * 0.75)
            p = ATAP.X([[xa, sa]], dn)[0]
            arm_pts.append(B(p[0], p[1], p[2]))
            arm_scales.append((1.15 - 0.40 * t, 1.0 - 0.30 * t))
        add_tube(bm_arm, arm_pts, rounded_rect_2d(0.014, 0.008, 0.0025, seg=2), closed=False, cap=True, scale_list=arm_scales)

        # Aero clip hub joining arm to beam blade
        p_clip0 = B(*ATAP.X([[xae, sae]], 0.014)[0])
        p_clip1 = B(*ATAP.X([[xae, sae]], 0.005)[0])
        add_cyl(bm_arm, p_clip0, p_clip1, 0.009, seg=12)

        # Frameless aerodynamic spoiler spine along wiper blade
        bl_t = np.linspace(0.0, 1.0, 16)
        bl_xs = xba + (xbb - xba) * bl_t
        bl_ss = sba + (sbb - sba) * bl_t + 0.008 * np.sin(bl_t * math.pi)
        spine_pts = [B(*ATAP.X([[xa, sa]], 0.0075)[0]) for xa, sa in zip(bl_xs, bl_ss)]
        # Triangular-ish aero spoiler cross section
        spoiler_prof = [(-0.006, -0.003), (0.006, -0.003), (0.003, 0.005), (-0.004, 0.003)]
        add_tube(bm_arm, spine_pts, spoiler_prof, closed=False, cap=True)
        new_obj(f"{nama}_Lengan", bm_arm, "Plastik_Halus", sharp_angle=45.0)

        # 2) Soft rubber squeegee blade touching windshield glass directly ("Karet")
        bm_rub = bmesh.new()
        rub_pts = [B(*ATAP.X([[xa, sa]], 0.0020)[0]) for xa, sa in zip(bl_xs, bl_ss)]
        add_tube(bm_rub, rub_pts, rounded_rect_2d(0.0032, 0.0055, 0.0008, seg=2), closed=False, cap=True)
        new_obj(f"{nama}_Karet", bm_rub, "Karet", sharp_angle=45.0)


# ================================================================ 3. KACA BELAKANG (FASTBACK GLASS + FRIT + DEFROSTER)
def kaca_belakang():
    s0, s1 = 2.080, 2.790
    s_side = np.linspace(s0, s1, 16)
    r_edge = [(_scalar(x_roof_rail(s)), float(s)) for s in s_side]
    l_edge = [(-_scalar(x_roof_rail(s)), float(s)) for s in reversed(s_side)]
    rear_contour = r_edge + l_edge

    # Sweeping fastback rear glass on ATAP
    lembar(
        "Kaca_Belakang", ATAP, rear_contour,
        mat="Kaca",
        naik=-0.0010, r=0.0012, celah=0.0015, sisip=0.005, h=0.024,
        cermin=False,
    )

    # Dark ceramic Frit perimeter border (naik=-0.0034 beneath Kaca_Belakang)
    frit_outer = (
        [(_scalar(x_roof_rail(s)) + 0.004, float(s)) for s in s_side]
        + [(-_scalar(x_roof_rail(s)) - 0.004, float(s)) for s in reversed(s_side)]
    )
    s_in = np.linspace(2.126, 2.738, 12)
    in_r = [(_scalar(x_roof_rail(s)) - 0.040, float(s)) for s in s_in]
    in_l = [(-_scalar(x_roof_rail(s)) + 0.040, float(s)) for s in reversed(s_in)]
    rear_inner_clear = bulat(in_r + in_l, r=0.024, n=4)

    lembar(
        "Frit_Belakang", ATAP, frit_outer,
        lubang=[rear_inner_clear],
        mat="Frit",
        naik=-0.0034, r=0.0, celah=0.0, sisip=0.004, h=0.022,
        cermin=False,
    )

    # Subtle horizontal rear-glass defroster grid lines + side busbars
    bm_def = bmesh.new()
    prof_line = ellipse_2d(0.0007, 0.0004, 6)
    s_lines = np.linspace(2.175, 2.705, 11)
    for sl in s_lines:
        xm = _scalar(x_roof_rail(sl)) - 0.048
        pts = [B(*ATAP.X([[x, sl]], -0.0023)[0]) for x in np.linspace(-xm, xm, 16)]
        add_tube(bm_def, pts, prof_line, closed=False, cap=True)
    # Left & right vertical defroster busbars
    for sign in (-1.0, 1.0):
        pts_b = [B(*ATAP.X([[sign * (_scalar(x_roof_rail(sl)) - 0.048), sl]], -0.0023)[0]) for sl in s_lines]
        add_tube(bm_def, pts_b, ellipse_2d(0.0012, 0.0005, 6), closed=False, cap=True)
    new_obj("Defroster_Belakang", bm_def, "Krom_Gelap", sharp_angle=50.0)

    # Rubber lower rear-window seal bridging ATAP (s=2.79) cleanly down onto BAGASI_M (s=2.79)
    xr_bot = _scalar(x_roof_rail(s1))
    xs_bot = np.linspace(-xr_bot, xr_bot, 24)
    seal_rings = []
    for xv in xs_bot:
        z_gl = _scalar(ATAP.f([[xv, s1]]))
        z_tr = _scalar(BAGASI_M.f([[xv, s1]]))
        seal_rings.append([
            (float(xv), s1 - 0.008, z_gl - 0.003),
            (float(xv), s1 + 0.003, z_gl - 0.001),
            (float(xv), s1 + 0.005, z_tr - 0.003),
            (float(xv), s1 - 0.008, z_tr - 0.005),
        ])
    loft("Karet_Kaca_Belakang_Bawah", seal_rings, "Karet", tutup=True, ujung=(True, True), cermin=False, sudut=40.0)

    # Rubber upper rear-window header molding along s = 2.080
    bm_rt = bmesh.new()
    xr_top = _scalar(x_roof_rail(s0))
    pts_rt = [B(*ATAP.X([[x, s0]], 0.0004)[0]) for x in np.linspace(-xr_top, xr_top, 20)]
    add_tube(bm_rt, pts_rt, rounded_rect_2d(0.010, 0.005, 0.0018, seg=3), closed=False, cap=True)
    new_obj("Karet_Kaca_Belakang_Atas", bm_rt, "Karet", sharp_angle=45.0)


# ================================================================ 4. KACA SAMPING, KACA KUARTER, WEATHERSTRIPS & B-PILLAR
def kaca_samping():
    # Slight expansion around DLO_DOOR_SZ & DLO_QUARTER_SZ so glass edges tuck cleanly under seals (zero light leak!)
    door_glass_poly = _expand_poly(DLO_DOOR_SZ, (1.010, 1.022))
    qtr_glass_poly = _expand_poly(DLO_QUARTER_SZ, (1.018, 1.032))

    # Frameless Coupe Door Glass on SISI
    lembar(
        "Kaca_Samping", SISI, door_glass_poly,
        mat="Kaca",
        naik=-0.0055, r=0.0008, celah=0.0, sisip=0.003, h=0.022,
        cermin=True,
    )

    # Triangular Rear Quarter Glass on SISI
    lembar(
        "Kaca_Kuarter", SISI, qtr_glass_poly,
        mat="Kaca",
        naik=-0.0055, r=0.0008, celah=0.0, sisip=0.003, h=0.020,
        cermin=True,
    )

    # Dark ceramic Frit perimeter mask behind rear quarter glass
    qtr_inner = bulat(_expand_poly(DLO_QUARTER_SZ, (0.86, 0.80)), r=0.014, n=4)
    lembar(
        "Frit_Kuarter", SISI, qtr_glass_poly,
        lubang=[qtr_inner],
        mat="Frit",
        naik=-0.0072, r=0.0, celah=0.0, sisip=0.003, h=0.018,
        cermin=True,
    )

    # Gloss-black B-pillar divider bar cleanly between Kaca_Samping (s=1.715) and Kaca_Kuarter (s=1.748)
    bp_poly = [
        (1.710, 0.862),
        (1.752, 0.866),
        (1.752, 1.190),
        (1.710, 1.192),
    ]
    lembar(
        "Pilar_B_Hitam", SISI, bp_poly,
        mat="Cat_Hitam",
        naik=-0.0028, r=0.0014, celah=0.0, sisip=0.008, h=0.018,
        cermin=True,
    )

    # Slim Rubber Window Weatherstrips along upper DLO greenhouse arc + door/quarter beltline
    bm_top = bmesh.new()
    upper_arc_sz = [
        (0.548, 0.818),
        (0.680, 0.908),
        (0.840, 1.015),
        (0.970, 1.095),
        (1.095, 1.158),
        (1.280, 1.186),
        (1.460, 1.196),
        (1.620, 1.190),
        (1.732, 1.182),
        (1.860, 1.170),
        (1.980, 1.152),
        (2.090, 1.118),
        (2.190, 1.078),
        (2.285, 1.035),
        (2.355, 0.992),
        (2.368, 0.946),
    ]
    pts_top = [B(*SISI.X([[s, z]], -0.0018)[0]) for s, z in upper_arc_sz]
    add_tube(bm_top, pts_top, rounded_rect_2d(0.010, 0.010, 0.003, seg=3), closed=False, cap=True)
    new_obj("Karet_Jendela_Atas", bm_top, "Karet", mirror=True, sharp_angle=45.0)

    # Beltline window wipe seal molding running smoothly along top of Pintu & bottom of Kaca_Kuarter
    bm_belt = bmesh.new()
    s_b = np.linspace(0.476, 2.368, 28)
    pts_belt = []
    for sv in s_b:
        if sv <= 1.735:
            zb = _scalar(z_belt(sv)) + 0.006
        else:
            # Smooth interpolation along bottom of DLO_QUARTER_SZ: (1.748, 0.878) -> (2.080, 0.910) -> (2.365, 0.945)
            zb = float(np.interp(sv, [1.735, 1.748, 2.080, 2.368], [0.866, 0.876, 0.909, 0.945]))
        pts_belt.append(B(*SISI.X([[sv, zb]], -0.0005)[0]))
    add_tube(bm_belt, pts_belt, rounded_rect_2d(0.013, 0.012, 0.003, seg=3), closed=False, cap=True)
    new_obj("Karet_Beltline", bm_belt, "Karet", mirror=True, sharp_angle=45.0)


# ================================================================ 5. SPION (AERODYNAMIC COUPE SIDE MIRRORS)
def spion():
    """Door-mounted aerodynamic coupe side mirrors (cermin=True):
    - Flush gloss-black door foot & swept aero stalk at front upper door corner (s = 0.68, z = 0.795..0.84)
    - Sculpted teardrop housing: Carbon upper cap (uv=7.0) + Cat_Hitam lower shell
    - Thin glowing DRL_Amber LED turn-signal blade along front-outer nose
    - Recessed reflective Cermin mirror glass facing rearward
    """
    # Anchor point on upper front door skin just below beltline (s = 0.68, z = 0.798)
    s_base = 0.680
    z_base = 0.798
    x_door = _scalar(SISI.f([[s_base, z_base]]))

    # 1) Gloss-black door mounting foot & swept aerodynamic stalk ("Cat_Hitam")
    # Foot sits flush & embedded 4 mm into SISI so it NEVER floats
    foot_rings = []
    for k, dn in enumerate((-0.005, 0.004, 0.012)):
        sc_s = 0.056 * (1.0 - 0.14 * k)
        sc_z = 0.018 * (1.0 - 0.12 * k)
        ring = []
        for a in np.linspace(0.0, math.tau, 16, endpoint=False):
            sv = s_base + math.cos(a) * sc_s
            zv = z_base + math.sin(a) * sc_z
            pt = SISI.X([[sv, zv]], dn)[0]
            ring.append(tuple(pt))
        foot_rings.append(ring)
    loft("Spion_Kaki", foot_rings, "Cat_Hitam", tutup=True, ujung=(True, True), cermin=True, sudut=42.0)

    # Swept aerodynamic stalk angling outward (+X), slightly rearward (+s), and upward (+z) into lower mirror shell
    stalk_stations = [
        (x_door + 0.004, s_base + 0.002, z_base + 0.004, 0.035, 0.012),
        (x_door + 0.034, s_base + 0.014, z_base + 0.020, 0.031, 0.010),
        (x_door + 0.068, s_base + 0.024, z_base + 0.038, 0.030, 0.011),
        (x_door + 0.104, s_base + 0.034, z_base + 0.055, 0.033, 0.013),
    ]
    stalk_rings = []
    for xc, sc, zc, rs, rz in stalk_stations:
        ring = []
        for a in np.linspace(0.0, math.tau, 14, endpoint=False):
            ca, sa = math.cos(a), math.sin(a)
            sv = sc + ca * rs
            zv = zc + sa * rz * (0.85 + 0.15 * ca)
            xv = xc - 0.005 * sa
            ring.append((xv, sv, zv))
        stalk_rings.append(ring)
    loft("Spion_Tangkai", stalk_rings, "Cat_Hitam", tutup=True, ujung=(True, True), cermin=True, sudut=42.0)

    # 2) Sleeker Horizontal Aero-Wedge Mirror Head (~24% slimmer vertically, sharper outer blade taper!)
    xc_m = x_door + 0.122
    sc_m = 0.720
    zc_m = 0.868

    ts = np.linspace(0.0, 1.0, 14)

    def _mirror_ring(t, angs, scale=1.0, s_shift=0.0):
        # Sleeker aerodynamic wedge expansion from sharp leading blade -> widest belly -> crisp rear rim
        env = math.sin(min(t / 0.80, 1.0) * math.pi * 0.5) ** 0.58
        if t > 0.80:
            env *= (1.0 - 0.05 * ((t - 0.80) / 0.20) ** 2)
        env = max(env, 0.07)

        # Horizontal sports-car blade aspect ratio (rx=0.088, rz=0.040 -> 24% slimmer than 0.053!)
        rx = 0.088 * env * scale
        rz = 0.040 * env * scale
        sv_base = (sc_m - 0.070) + t * 0.118 + s_shift
        zc_local = zc_m - 0.003 * (1.0 - t)
        xc_local = xc_m - 0.008 * (1.0 - t)

        ring = []
        for a in angs:
            ca, sa = math.cos(a), math.sin(a)
            # Sharper horizontal superellipse squaring (super-sleek motorsport blade vs tall round egg!)
            sq_x = math.copysign(abs(ca) ** 0.86, ca)
            sq_z = math.copysign(abs(sa) ** 0.92, sa)
            # Aggressive outer winglet taper sweeping rearward & slightly upward
            outer_taper = 1.0 - 0.24 * max(ca, 0.0)
            # Crisp M/GR aero inner-upper fin crease (subtle horizontal aero accent, not bulky bump)
            horn = 0.0038 * math.exp(-((ca + 0.52) / 0.30) ** 2) * max(sa, 0.0) * env
            xv = xc_local + sq_x * rx
            zv = zc_local + sq_z * rz * outer_taper + horn + 0.004 * max(ca, 0.0)
            sv = sv_base + 0.026 * max(ca, 0.0) * (1.0 - 0.35 * t) + 0.014 * (ca ** 2) * (1.0 - t)
            ring.append((xv, sv, zv))
        return ring

    # Upper Half-Shell: Dry Carbon Mirror Cap (sleek aero blade profile, uv=7.0)
    angs_up = np.linspace(-0.08, math.pi + 0.08, 16)
    cap_rings = []
    for t in ts:
        outer_arc = _mirror_ring(t, angs_up, scale=1.00)
        inner_arc = _mirror_ring(t, list(reversed(angs_up)), scale=0.86)
        cap_rings.append(outer_arc + inner_arc)
    loft("Spion_Cap_Carbon", cap_rings, "Carbon", tutup=True, ujung=(True, True), uv=7.0, cermin=True, sudut=40.0)

    # Lower Half-Shell: Gloss-Black Mirror Body
    angs_lo = np.linspace(math.pi - 0.06, math.tau + 0.06, 16)
    lo_rings = []
    for t in ts:
        outer_arc = _mirror_ring(t, angs_lo, scale=0.992)
        inner_arc = _mirror_ring(t, list(reversed(angs_lo)), scale=0.855)
        lo_rings.append(outer_arc + inner_arc)
    loft("Spion_Bawah", lo_rings, "Cat_Hitam", tutup=True, ujung=(True, True), cermin=True, sudut=40.0)

    # Rear Mirror Housing Inner Backing Plate ("Gelap") closing cavity right behind reflective glass
    angs_full = np.linspace(0.0, math.tau, 24, endpoint=False)
    back_ring_f = _mirror_ring(0.76, angs_full, scale=0.84)
    back_ring_r = _mirror_ring(0.86, angs_full, scale=0.87)
    loft("Spion_Ruang_Dalam", [back_ring_f, back_ring_r], "Gelap", tutup=True, ujung=(True, True), cermin=True, sudut=45.0)

    # Thin Razor-Sharp Glowing Amber LED Turn-Signal Blade ("DRL_Amber") along horizontal front-outer parting line
    bm_led = bmesh.new()
    led_pts = []
    for k, u in enumerate(np.linspace(0.08, 0.78, 12)):
        env = math.sin(min(u / 0.80, 1.0) * math.pi * 0.5) ** 0.58
        rx = 0.088 * env * 1.015
        xc_local = xc_m - 0.008 * (1.0 - u)
        zc_local = zc_m - 0.003 * (1.0 - u)
        ca = clamp(-0.35 + 1.35 * (k / 11.0), -1.0, 1.0)
        sq_x = math.copysign(abs(ca) ** 0.86, ca)
        xv = xc_local + sq_x * rx
        sv = (sc_m - 0.070) + u * 0.118 - 0.006 * (1.0 - ca ** 2) + 0.026 * max(ca, 0.0) * (1.0 - 0.35 * u)
        zv = zc_local - 0.001 + 0.004 * max(ca, 0.0)
        led_pts.append(B(xv, sv, zv))
    add_tube(bm_led, led_pts, rounded_rect_2d(0.0052, 0.0034, 0.0012, seg=2), closed=False, cap=True)
    new_obj("Spion_Sein", bm_led, "DRL_Amber", mirror=True, sharp_angle=45.0)

    # Reflective Mirror Glass ("Cermin") recessed cleanly inside the sleeker rear cavity facing rearward
    n_mir = Vector((-0.17, -0.985, 0.02)).normalized()
    up_mir = (Vector((0.0, 0.0, 1.0)) - n_mir * n_mir.z).normalized()
    rt_mir = up_mir.cross(n_mir).normalized()
    p_mir = B(xc_m + 0.002, sc_m + 0.044, zc_m)
    X_mir = rangka3(p_mir, rt_mir, up_mir, n_mir)

    mir_poly = []
    for a in np.linspace(0.0, math.tau, 28, endpoint=False):
        ca, sa = math.cos(a), math.sin(a)
        sq_x = math.copysign(abs(ca) ** 0.86, ca)
        sq_z = math.copysign(abs(sa) ** 0.92, sa)
        outer_tap = 1.0 - 0.22 * max(ca, 0.0)
        mir_poly.append((sq_x * 0.073, sq_z * 0.032 * outer_tap + 0.003 * max(ca, 0.0)))
    bm_mir = bmesh.new()
    cor(bm_mir, X_mir, mir_poly, (), t0=-0.0020, t1=0.0015, r0=0.0004, r1=0.0006, n=2)
    new_obj("Spion_Cermin", bm_mir, "Cermin", mirror=True, sharp_angle=45.0)


# ================================================================ ENTRY POINT
def semua():
    kaca_depan()
    kisi_cowl()
    kaca_belakang()
    kaca_samping()
    spion()
