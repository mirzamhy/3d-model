"""Class-A automotive glazing, ceramic frits, cowl & LHD aero wipers, interior rear-view mirror,
911 teardrop DLO side windows & gloss-black window surround trim, and SportDesign twin-stalk
aero side mirrors for Porsche 911 GT3 RS (992) Weissach Edition.

All glazing panels sit strictly on the locked master fields (ATAP, SISI) with controlled normal
offsets so tinted glass, ceramic frit masks, gloss-black DLO trims, and B-pillars have zero gaps
and zero Z-fighting.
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
    SISI, KAPM, ATAP, DECK_M,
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


# ================================================================ 1. KACA DEPAN (FLUSH WINDSHIELD + FRIT + INTERIOR MIRROR)
def kaca_depan():
    s0, s1 = 0.380, 1.050
    s_side = np.linspace(s0, s1, 18)
    r_edge = [(_scalar(x_roof_rail(s)), float(s)) for s in s_side]
    l_edge = [(-_scalar(x_roof_rail(s)), float(s)) for s in reversed(s_side)]
    ws_contour = r_edge + l_edge

    # Flush curved laminated windshield on ATAP
    lembar(
        "Kaca_Depan", ATAP, ws_contour,
        mat="Kaca_Depan",
        naik=-0.0010, r=0.0012, celah=0.0015, sisip=0.005, h=0.022,
        cermin=False,
    )

    # Black ceramic Frit perimeter border (naik=-0.0036 beneath Kaca_Depan for zero Z-fighting!)
    # Includes authentic Porsche 992 upper-center rain-sensor / mirror mount frit tab!
    frit_outer = (
        [(_scalar(x_roof_rail(s)) + 0.004, float(s)) for s in s_side]
        + [(-_scalar(x_roof_rail(s)) - 0.004, float(s)) for s in reversed(s_side)]
    )

    s_in_lo = 0.432
    s_in_hi = 1.008
    s_in_side = np.linspace(s_in_lo, s_in_hi, 12)
    in_r = [(_scalar(x_roof_rail(s)) - 0.042, float(s)) for s in s_in_side]
    in_top = [
        ( 0.088, s_in_hi),
        ( 0.068, 0.942),
        (-0.068, 0.942),
        (-0.088, s_in_hi),
    ]
    in_l = [(-_scalar(x_roof_rail(s)) + 0.042, float(s)) for s in reversed(s_in_side)]
    ws_inner_clear = bulat(in_r + in_top + in_l, r=0.018, n=4)

    lembar(
        "Frit_Depan", ATAP, frit_outer,
        lubang=[ws_inner_clear],
        mat="Frit",
        naik=-0.0036, r=0.0, celah=0.0, sisip=0.004, h=0.022,
        cermin=False,
    )

    # Slim perimeter rubber weatherstrips along windshield A-pillars & carbon-roof header
    bm_w = bmesh.new()
    pts_side = [B(*ATAP.X([[_scalar(x_roof_rail(s)) + 0.001, s]], 0.0005)[0]) for s in np.linspace(s0, s1, 20)]
    add_tube(bm_w, pts_side, rounded_rect_2d(0.011, 0.006, 0.002, seg=3), closed=False, cap=True)
    new_obj("Karet_Kaca_Depan_Sisi", bm_w, "Karet", mirror=True, sharp_angle=45.0)

    bm_top = bmesh.new()
    xr_top = _scalar(x_roof_rail(s1))
    pts_top = [B(*ATAP.X([[x, s1]], 0.0004)[0]) for x in np.linspace(-xr_top, xr_top, 20)]
    add_tube(bm_top, pts_top, rounded_rect_2d(0.010, 0.005, 0.0018, seg=3), closed=False, cap=True)
    new_obj("Karet_Kaca_Depan_Atas", bm_top, "Karet", sharp_angle=45.0)

    # Interior Rear-View Mirror (glass-mounted rain-sensor base + downward stalk + sleek frameless Porsche housing + Cermin)
    s_mir = 0.962
    p_mount = ATAP.X([[0.0, s_mir]], -0.005)[0]
    p_base = B(p_mount[0], p_mount[1], p_mount[2])
    p_joint = p_base + Vector((0.0, -0.018, -0.042))
    p_head = p_joint + Vector((0.0, -0.036, -0.022))

    bm_stalk = bmesh.new()
    # Rain-sensor mounting pod pressed cleanly inside upper windshield frit tab
    add_cyl(bm_stalk, p_base + Vector((0.0, 0.008, 0.004)), p_base + Vector((0.0, -0.014, -0.018)), 0.022, seg=14, r2=0.014)
    # Curved downward mirror stalk + swivel ball
    add_tube(bm_stalk, [p_base + Vector((0.0, -0.008, -0.012)), p_joint, p_head + Vector((0.0, 0.010, 0.004))],
             ellipse_2d(0.0075, 0.0075, 10), closed=False, cap=True)
    new_obj("Spion_Dalam_Tangkai", bm_stalk, "Plastik", sharp_angle=45.0)

    # Frameless auto-dimming trapezoidal mirror housing angled gently toward LHD driver (-X)
    n_rear = Vector((-0.10, -0.992, -0.05)).normalized()
    up_m = (Vector((0.0, 0.0, 1.0)) - n_rear * n_rear.z).normalized()
    rt_m = up_m.cross(n_rear).normalized()
    X_im = rangka3(p_head, rt_m, up_m, n_rear)

    # Sleek tapered trapezoid mirror profile (width ~215 mm, height ~54 mm)
    im_poly = bulat(
        [(-0.106, -0.025), (0.106, -0.025), (0.094, 0.027), (-0.094, 0.027)],
        r=0.009, n=4,
    )
    bm_body = bmesh.new()
    cor(bm_body, X_im, im_poly, (), t0=-0.022, t1=0.001, r0=0.006, r1=0.002, n=3)
    new_obj("Spion_Dalam_Body", bm_body, "Plastik_Halus", sharp_angle=45.0)

    bm_gl = bmesh.new()
    im_glass = bulat(
        [(-0.100, -0.021), (0.100, -0.021), (0.089, 0.023), (-0.089, 0.023)],
        r=0.007, n=4,
    )
    cor(bm_gl, X_im, im_glass, (), t0=0.000, t1=0.0025, r0=0.0004, r1=0.0005, n=2)
    new_obj("Spion_Dalam_Cermin", bm_gl, "Cermin", sharp_angle=45.0)


# ================================================================ 2. KISI COWL + TWIN LHD AERO WINDSHIELD WIPERS
def kisi_cowl():
    """Recessed black cowl wiper tray bridging hood rear (s=0.368..0.375) cleanly under windshield (s=0.380..0.415)
    plus twin sculpted LHD Porsche aero windshield wipers parked neatly at the windshield base.
    """
    xs = np.linspace(-0.745, 0.745, 34)
    cowl_rings = []
    for xv in xs:
        ax = abs(xv)
        s_hood = 0.368 + 0.007 * ((ax / 0.735) ** 2)
        z_hood = _scalar(KAPM.f([[xv, s_hood]]))
        z_ws0 = _scalar(ATAP.f([[xv, 0.382]]))
        z_ws1 = _scalar(ATAP.f([[xv, 0.418]]))

        ring = [
            (float(xv), s_hood - 0.020, z_hood - 0.020),  # tucked cleanly under hood rear lip
            (float(xv), s_hood - 0.002, z_hood - 0.013),  # dark shadow step
            (float(xv), s_hood + 0.008, z_hood - 0.010),  # recessed plenum floor
            (float(xv), 0.380,          z_ws0  - 0.006),  # rising wiper deck lip
            (float(xv), 0.388,          z_ws0  - 0.002),  # weatherstrip lip touching windshield base
            (float(xv), 0.418,          z_ws1  - 0.008),  # tucked neatly beneath bottom ceramic frit
        ]
        cowl_rings.append(ring)
    loft("Kisi_Cowl", cowl_rings, "Plastik", cermin=False, sudut=38.0)

    # Molded cowl intake vent ribs in recessed plenum tray
    bm_v = bmesh.new()
    for sign in (-1.0, 1.0):
        for k in range(11):
            xv = sign * (0.075 + k * 0.038)
            s_h = 0.368 + 0.007 * ((abs(xv) / 0.735) ** 2)
            z_h = _scalar(KAPM.f([[xv, s_h]]))
            p0 = B(xv, s_h + 0.002, z_h - 0.0115)
            p1 = B(xv, 0.382, _scalar(ATAP.f([[xv, 0.382]])) - 0.0068)
            add_tube(bm_v, [p0, p1], rounded_rect_2d(0.0038, 0.0026, 0.0008, seg=2), closed=False, cap=True)
    new_obj("Kisi_Cowl_Rusuk", bm_v, "Plastik", sharp_angle=45.0)

    # Twin Sculpted Aerodynamic Wipers — LHD Porsche 992 layout (driver on -X, wipers sweep toward +X!)
    wiper_specs = [
        # (name, x_piv, s_piv, x_arm_mid, s_arm_mid, x_arm_end, s_arm_end, x_bl_a, s_bl_a, x_bl_b, s_bl_b)
        ("Wiper_Kiri",  -0.500, 0.386, -0.340, 0.422, -0.215, 0.448, -0.475, 0.420,  0.030, 0.464),
        ("Wiper_Kanan",  0.045, 0.386,  0.205, 0.416,  0.335, 0.440,  0.075, 0.452,  0.585, 0.418),
    ]

    for nama, xp, sp, xam, sam, xae, sae, xba, sba, xbb, sbb in wiper_specs:
        bm_arm = bmesh.new()
        p_piv_bot = B(*ATAP.X([[xp, sp]], -0.012)[0])
        p_piv_top = B(*ATAP.X([[xp, sp]],  0.010)[0])
        add_cyl(bm_arm, p_piv_bot, p_piv_top, 0.0135, seg=14, r2=0.0105)

        arm_xs = np.linspace(xp, xae, 10)
        arm_ss = [sp * (1 - t) ** 2 + sam * 2 * t * (1 - t) + sae * t ** 2 for t in np.linspace(0, 1, 10)]
        arm_pts = []
        arm_scales = []
        for k, (xa, sa) in enumerate(zip(arm_xs, arm_ss)):
            t = k / 9.0
            dn = 0.009 + 0.0075 * math.sin(t * math.pi * 0.75)
            arm_pts.append(B(*ATAP.X([[xa, sa]], dn)[0]))
            arm_scales.append((1.12 - 0.38 * t, 1.0 - 0.28 * t))
        add_tube(bm_arm, arm_pts, rounded_rect_2d(0.013, 0.0075, 0.0022, seg=2), closed=False, cap=True, scale_list=arm_scales)

        # Aero clip hub
        add_cyl(bm_arm, B(*ATAP.X([[xae, sae]], 0.013)[0]), B(*ATAP.X([[xae, sae]], 0.0045)[0]), 0.0085, seg=12)

        # Frameless curved aero beam blade spine
        bl_t = np.linspace(0.0, 1.0, 16)
        bl_xs = xba + (xbb - xba) * bl_t
        bl_ss = sba + (sbb - sba) * bl_t + 0.007 * np.sin(bl_t * math.pi)
        spine_pts = [B(*ATAP.X([[xa, sa]], 0.0070)[0]) for xa, sa in zip(bl_xs, bl_ss)]
        spoiler_prof = [(-0.0058, -0.0028), (0.0058, -0.0028), (0.0028, 0.0048), (-0.0038, 0.0028)]
        add_tube(bm_arm, spine_pts, spoiler_prof, closed=False, cap=True)
        new_obj(f"{nama}_Lengan", bm_arm, "Plastik_Halus", sharp_angle=45.0)

        # Soft rubber squeegee blade resting directly on windshield glass
        bm_rub = bmesh.new()
        rub_pts = [B(*ATAP.X([[xa, sa]], 0.0018)[0]) for xa, sa in zip(bl_xs, bl_ss)]
        add_tube(bm_rub, rub_pts, rounded_rect_2d(0.0030, 0.0052, 0.0008, seg=2), closed=False, cap=True)
        new_obj(f"{nama}_Karet", bm_rub, "Karet", sharp_angle=45.0)


# ================================================================ 3. KACA BELAKANG (SWEEPING 911 FASTBACK GLASS + FRIT + DEFROSTER)
def kaca_belakang():
    s0, s1 = 1.945, 2.775
    s_side = np.linspace(s0, s1, 18)
    r_edge = [(_scalar(x_roof_rail(s)), float(s)) for s in s_side]
    l_edge = [(-_scalar(x_roof_rail(s)), float(s)) for s in reversed(s_side)]
    rear_contour = r_edge + l_edge

    # Sweeping Porsche 911 fastback rear glass on ATAP
    lembar(
        "Kaca_Belakang", ATAP, rear_contour,
        mat="Kaca",
        naik=-0.0010, r=0.0012, celah=0.0015, sisip=0.005, h=0.022,
        cermin=False,
    )

    # Dark ceramic Frit perimeter border (naik=-0.0036 beneath Kaca_Belakang)
    frit_outer = (
        [(_scalar(x_roof_rail(s)) + 0.004, float(s)) for s in s_side]
        + [(-_scalar(x_roof_rail(s)) - 0.004, float(s)) for s in reversed(s_side)]
    )
    s_in = np.linspace(1.995, 2.720, 14)
    in_r = [(_scalar(x_roof_rail(s)) - 0.044, float(s)) for s in s_in]
    in_l = [(-_scalar(x_roof_rail(s)) + 0.044, float(s)) for s in reversed(s_in)]
    rear_inner_clear = bulat(in_r + in_l, r=0.024, n=4)

    lembar(
        "Frit_Belakang", ATAP, frit_outer,
        lubang=[rear_inner_clear],
        mat="Frit",
        naik=-0.0036, r=0.0, celah=0.0, sisip=0.004, h=0.022,
        cermin=False,
    )

    # Subtle horizontal rear-glass defroster filaments + twin vertical side busbars
    bm_def = bmesh.new()
    prof_line = ellipse_2d(0.0007, 0.0004, 6)
    s_lines = np.linspace(2.045, 2.685, 13)
    for sl in s_lines:
        xm = _scalar(x_roof_rail(sl)) - 0.052
        pts = [B(*ATAP.X([[x, sl]], -0.0024)[0]) for x in np.linspace(-xm, xm, 16)]
        add_tube(bm_def, pts, prof_line, closed=False, cap=True)
    for sign in (-1.0, 1.0):
        pts_b = [B(*ATAP.X([[sign * (_scalar(x_roof_rail(sl)) - 0.052), sl]], -0.0024)[0]) for sl in s_lines]
        add_tube(bm_def, pts_b, ellipse_2d(0.0012, 0.0005, 6), closed=False, cap=True)
    new_obj("Defroster_Belakang", bm_def, "Krom_Gelap", sharp_angle=50.0)

    # Rubber lower rear-window seal bridging ATAP (s=2.775) cleanly down onto DECK_M
    xr_bot = _scalar(x_roof_rail(s1))
    xs_bot = np.linspace(-xr_bot, xr_bot, 26)
    seal_rings = []
    for xv in xs_bot:
        z_gl = _scalar(ATAP.f([[xv, s1]]))
        z_dk = _scalar(DECK_M.f([[xv, s1]]))
        seal_rings.append([
            (float(xv), s1 - 0.008, z_gl - 0.003),
            (float(xv), s1 + 0.003, z_gl - 0.001),
            (float(xv), s1 + 0.005, z_dk - 0.003),
            (float(xv), s1 - 0.008, z_dk - 0.005),
        ])
    loft("Karet_Kaca_Belakang_Bawah", seal_rings, "Karet", tutup=True, ujung=(True, True), cermin=False, sudut=40.0)

    # Rubber upper rear-window header molding & side trims
    bm_rt = bmesh.new()
    xr_top = _scalar(x_roof_rail(s0))
    pts_rt = [B(*ATAP.X([[x, s0]], 0.0004)[0]) for x in np.linspace(-xr_top, xr_top, 20)]
    add_tube(bm_rt, pts_rt, rounded_rect_2d(0.010, 0.005, 0.0018, seg=3), closed=False, cap=True)
    new_obj("Karet_Kaca_Belakang_Atas", bm_rt, "Karet", sharp_angle=45.0)

    bm_rs = bmesh.new()
    pts_rs = [B(*ATAP.X([[_scalar(x_roof_rail(s)) + 0.001, s]], 0.0005)[0]) for s in np.linspace(s0, s1, 20)]
    add_tube(bm_rs, pts_rs, rounded_rect_2d(0.010, 0.0055, 0.0018, seg=3), closed=False, cap=True)
    new_obj("Karet_Kaca_Belakang_Sisi", bm_rs, "Karet", mirror=True, sharp_angle=45.0)


# ================================================================ 4. KACA SAMPING, KACA KUARTER, DLO TRIM & GLOSS-BLACK B-PILLAR
def kaca_samping():
    """Frameless door glass (DLO_DOOR_SZ) & iconic 911 teardrop rear quarter glass (DLO_QUARTER_SZ)
    inset -0.004 m on SISI, framed by crisp Cat_Hitam window surround trim & B-pillar strip (s=1.655..1.688).
    """
    door_glass_poly = _expand_poly(DLO_DOOR_SZ, (1.010, 1.022))
    qtr_glass_poly = _expand_poly(DLO_QUARTER_SZ, (1.016, 1.030))

    # Frameless 911 Door Glass on SISI (inset -0.004 m)
    lembar(
        "Kaca_Samping", SISI, door_glass_poly,
        mat="Kaca",
        naik=-0.0040, r=0.0008, celah=0.0, sisip=0.003, h=0.022,
        cermin=True,
    )

    # Iconic 911 Teardrop Rear Quarter Glass on SISI (inset -0.004 m)
    lembar(
        "Kaca_Kuarter", SISI, qtr_glass_poly,
        mat="Kaca",
        naik=-0.0040, r=0.0008, celah=0.0, sisip=0.003, h=0.020,
        cermin=True,
    )

    # Ceramic black Frit border behind rear quarter glass
    qtr_inner = bulat(_expand_poly(DLO_QUARTER_SZ, (0.86, 0.80)), r=0.014, n=4)
    lembar(
        "Frit_Kuarter", SISI, qtr_glass_poly,
        lubang=[qtr_inner],
        mat="Frit",
        naik=-0.0058, r=0.0, celah=0.0, sisip=0.003, h=0.018,
        cermin=True,
    )

    # Gloss-Black B-Pillar Vertical Trim Strip (s = 1.655..1.688) separating door & quarter glass
    bp_poly = [
        (1.653, 0.870),
        (1.690, 0.874),
        (1.690, 1.242),
        (1.653, 1.244),
    ]
    lembar(
        "Pilar_B_Hitam", SISI, bp_poly,
        mat="Cat_Hitam",
        naik=-0.0018, r=0.0012, celah=0.0, sisip=0.008, h=0.018,
        cermin=True,
    )

    # Crisp Gloss-Black 911 Teardrop DLO Window Surround Trim (upper arch sweeping all the way around teardrop tip!)
    bm_top = bmesh.new()
    upper_arc_sz = [
        (0.512, 0.834),
        (0.650, 0.946),
        (0.790, 1.055),
        (0.928, 1.142),
        (1.065, 1.210),
        (1.240, 1.238),
        (1.415, 1.248),
        (1.540, 1.244),
        (1.672, 1.236),
        (1.810, 1.222),
        (1.940, 1.202),
        (2.055, 1.170),
        (2.165, 1.132),
        (2.260, 1.090),
        (2.345, 1.046),
        (2.405, 1.008),
        (2.426, 0.985),
        (2.412, 0.962),
        (2.385, 0.948),
    ]
    pts_top = [B(*SISI.X([[s, z]], -0.0008)[0]) for s, z in upper_arc_sz]
    add_tube(bm_top, pts_top, rounded_rect_2d(0.012, 0.011, 0.003, seg=3), closed=False, cap=True)
    new_obj("Bingkai_Jendela_Atas", bm_top, "Cat_Hitam", mirror=True, sharp_angle=45.0)

    # Crisp Gloss-Black Beltline Window Surround Trim along door top & quarter window base
    bm_belt = bmesh.new()
    s_b = np.linspace(0.430, 2.388, 30)
    pts_belt = []
    for sv in s_b:
        if sv <= 1.672:
            zb = _scalar(z_belt(sv)) + 0.008
        else:
            zb = float(np.interp(sv, [1.672, 1.688, 2.055, 2.388], [0.874, 0.880, 0.914, 0.948]))
        pts_belt.append(B(*SISI.X([[sv, zb]], -0.0004)[0]))
    add_tube(bm_belt, pts_belt, rounded_rect_2d(0.013, 0.012, 0.003, seg=3), closed=False, cap=True)
    new_obj("Bingkai_Jendela_Beltline", bm_belt, "Cat_Hitam", mirror=True, sharp_angle=45.0)


# ================================================================ 5. SPION (SPORTDESIGN TWIN-STALK AERO SIDE MIRRORS)
def spion():
    """Porsche 992 SportDesign door-mounted aero side mirrors (cermin=True):
    - Door-mounted at s=0.65, z=0.815..0.845 with iconic V-shaped black twin-stalk aero pedestal (Cat_Hitam)
    - Aerodynamic Shark Blue painted upper mirror cap (Cat) matching 01_side, 02_front34, 04_front_high & 07_front!
    - Gloss-black sculpted lower shell (Cat_Hitam)
    - Slim glowing LED_Amber turn-signal strip along front-outer parting line
    - Recessed reflective Cermin mirror glass facing rearward
    """
    s_base = 0.650
    z_base = 0.808  # Seated right on upper door shoulder below beltline (z_belt(0.65)~0.826)
    x_door = _scalar(SISI.f([[s_base, z_base]]))

    # 1) Flush Gloss-Black Door Mounting Base Foot (embedded -5 mm into SISI so it NEVER floats!)
    foot_rings = []
    for k, dn in enumerate((-0.005, 0.003, 0.011)):
        sc_s = 0.064 * (1.0 - 0.14 * k)
        sc_z = 0.017 * (1.0 - 0.12 * k)
        ring = []
        for a in np.linspace(0.0, math.tau, 16, endpoint=False):
            sv = s_base + math.cos(a) * sc_s
            zv = z_base + math.sin(a) * sc_z
            ring.append(tuple(SISI.X([[sv, zv]], dn)[0]))
        foot_rings.append(ring)
    loft("Spion_Kaki", foot_rings, "Cat_Hitam", tutup=True, ujung=(True, True), cermin=True, sudut=42.0)

    # 2) Iconic Porsche SportDesign Twin-Stalk V-Bridge Aero Pedestal (front & rear sculpted aero struts with open air gap!)
    for idx, (s_off_b, s_off_t, z_off_t) in enumerate(((-0.025, -0.016, 0.046), (0.027, 0.021, 0.050))):
        stations = [
            (x_door + 0.004, s_base + s_off_b,               z_base + 0.004, 0.017, 0.0105),
            (x_door + 0.038, s_base + s_off_b * 0.8 + 0.006, z_base + 0.019, 0.015, 0.0095),
            (x_door + 0.074, s_base + s_off_t * 0.9 + 0.014, z_base + 0.036, 0.015, 0.0100),
            (x_door + 0.110, s_base + s_off_t + 0.020,       z_base + z_off_t, 0.018, 0.0125),
        ]
        st_rings = []
        for xc, sc, zc, rs, rz in stations:
            ring = []
            for a in np.linspace(0.0, math.tau, 12, endpoint=False):
                ca, sa = math.cos(a), math.sin(a)
                ring.append((xc - 0.004 * sa, sc + ca * rs, zc + sa * rz))
            st_rings.append(ring)
        loft(f"Spion_Tangkai_{idx + 1}", st_rings, "Cat_Hitam", tutup=True, ujung=(True, True), cermin=True, sudut=42.0)

    # 3) Sleek Sculpted Porsche 992 SportDesign Mirror Head (fuller 3D volume, centered at s=0.688, z=0.876)
    xc_m = x_door + 0.130
    sc_m = 0.688
    zc_m = 0.876
    ts = np.linspace(0.0, 1.0, 14)

    def _mirror_ring(t, angs, scale=1.0):
        env = math.sin(min(t / 0.80, 1.0) * math.pi * 0.5) ** 0.52
        if t > 0.80:
            env *= (1.0 - 0.05 * ((t - 0.80) / 0.20) ** 2)
        env = max(env, 0.08)

        rx = 0.098 * env * scale
        rz = 0.054 * env * scale
        sv_base = (sc_m - 0.076) + t * 0.128
        zc_local = zc_m - 0.003 * (1.0 - t)
        xc_local = xc_m - 0.008 * (1.0 - t)

        ring = []
        for a in angs:
            ca, sa = math.cos(a), math.sin(a)
            sq_x = math.copysign(abs(ca) ** 0.84, ca)
            sq_z = math.copysign(abs(sa) ** 0.84, sa)
            # Sleek SportDesign outer aero winglet taper
            outer_taper = 1.0 - 0.20 * max(ca, 0.0)
            xv = xc_local + sq_x * rx
            zv = zc_local + sq_z * rz * outer_taper + 0.004 * max(ca, 0.0)
            sv = sv_base + 0.028 * max(ca, 0.0) * (1.0 - 0.35 * t) + 0.015 * (ca ** 2) * (1.0 - t)
            ring.append((xv, sv, zv))
        return ring

    # Upper Aerodynamic Painted Shark Blue Mirror Cap ("Cat")
    angs_up = np.linspace(-0.08, math.pi + 0.08, 16)
    cap_rings = []
    for t in ts:
        outer_arc = _mirror_ring(t, angs_up, scale=1.00)
        inner_arc = _mirror_ring(t, list(reversed(angs_up)), scale=0.86)
        cap_rings.append(outer_arc + inner_arc)
    loft("Spion_Cap_Biru", cap_rings, "Cat", tutup=True, ujung=(True, True), cermin=True, sudut=42.0)

    # Lower Sculpted Gloss-Black Mirror Housing ("Cat_Hitam")
    angs_lo = np.linspace(math.pi - 0.06, math.tau + 0.06, 16)
    lo_rings = []
    for t in ts:
        outer_arc = _mirror_ring(t, angs_lo, scale=0.992)
        inner_arc = _mirror_ring(t, list(reversed(angs_lo)), scale=0.855)
        lo_rings.append(outer_arc + inner_arc)
    loft("Spion_Bawah", lo_rings, "Cat_Hitam", tutup=True, ujung=(True, True), cermin=True, sudut=42.0)

    # Rear Mirror Cavity Backing Plate ("Gelap") closing interior cleanly behind glass
    angs_full = np.linspace(0.0, math.tau, 24, endpoint=False)
    loft(
        "Spion_Ruang_Dalam",
        [_mirror_ring(0.76, angs_full, scale=0.84), _mirror_ring(0.86, angs_full, scale=0.87)],
        "Gelap", tutup=True, ujung=(True, True), cermin=True, sudut=45.0,
    )

    # Slim Glowing LED_Amber Indicator Strip along front-outer horizontal parting line
    bm_led = bmesh.new()
    led_pts = []
    for k, u in enumerate(np.linspace(0.10, 0.78, 12)):
        env = math.sin(min(u / 0.80, 1.0) * math.pi * 0.5) ** 0.56
        rx = 0.092 * env * 1.015
        xc_local = xc_m - 0.008 * (1.0 - u)
        zc_local = zc_m - 0.003 * (1.0 - u)
        ca = clamp(-0.25 + 1.25 * (k / 11.0), -1.0, 1.0)
        sq_x = math.copysign(abs(ca) ** 0.88, ca)
        xv = xc_local + sq_x * rx
        sv = (sc_m - 0.070) + u * 0.118 - 0.006 * (1.0 - ca ** 2) + 0.028 * max(ca, 0.0) * (1.0 - 0.35 * u)
        zv = zc_local - 0.002 + 0.004 * max(ca, 0.0)
        led_pts.append(B(xv, sv, zv))
    add_tube(bm_led, led_pts, rounded_rect_2d(0.0050, 0.0032, 0.0012, seg=2), closed=False, cap=True)
    new_obj("Spion_Sein", bm_led, "LED_Amber", mirror=True, sharp_angle=45.0)

    # Recessed Reflective Mirror Glass ("Cermin") facing rearward
    n_mir = Vector((-0.17, -0.985, 0.02)).normalized()
    up_mir = (Vector((0.0, 0.0, 1.0)) - n_mir * n_mir.z).normalized()
    rt_mir = up_mir.cross(n_mir).normalized()
    p_mir = B(xc_m + 0.002, sc_m + 0.048, zc_m)
    X_mir = rangka3(p_mir, rt_mir, up_mir, n_mir)

    mir_poly = []
    for a in np.linspace(0.0, math.tau, 28, endpoint=False):
        ca, sa = math.cos(a), math.sin(a)
        sq_x = math.copysign(abs(ca) ** 0.84, ca)
        sq_z = math.copysign(abs(sa) ** 0.84, sa)
        outer_tap = 1.0 - 0.18 * max(ca, 0.0)
        mir_poly.append((sq_x * 0.082, sq_z * 0.043 * outer_tap + 0.003 * max(ca, 0.0)))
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
