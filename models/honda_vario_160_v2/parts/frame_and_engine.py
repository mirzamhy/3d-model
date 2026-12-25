"""Procedural underbone chassis frame, horizontal 160cc eSP+ engine, exhaust header & underseat tub.

100% original procedural geometry built strictly to AHM Vario 160 factory specs & chassis geometry.
"""
import math

import bmesh
import numpy as np
from mathutils import Vector

from .common import (
    B,
    CASTER_DEG,
    R_R,
    add_box,
    add_cyl,
    add_tube,
    catmull,
    ellipse_2d,
    new_obj,
    rounded_rect_2d,
    s_steer_axis,
)


def build_frame_and_engine():
    """Build real tubular steel underbone frame, horizontal eSP+ engine, exhaust header & slim storage tub."""
    # ================================================================ 1. UNDERBONE STEEL FRAME
    bm_fr = bmesh.new()
    bm_hw = bmesh.new()

    # Steering head pipe aligned cleanly along steering axis (s_steer_axis)
    p_hd_bot = B(0.0, s_steer_axis(0.580), 0.580)
    p_hd_top = B(0.0, s_steer_axis(0.885), 0.885)
    add_cyl(bm_fr, p_hd_bot, p_hd_top, 0.028, seg=20)
    # Upper & lower machined bearing race cups
    add_cyl(bm_hw, p_hd_bot, p_hd_bot + Vector((0, -0.008, 0.014)), 0.032, seg=20)
    add_cyl(bm_hw, p_hd_top - Vector((0, -0.008, 0.014)), p_hd_top, 0.032, seg=20)

    # Welded triangular head-tube gusset plates
    add_box(bm_fr, B(0.0, 0.252, 0.650), (0.042, 0.075, 0.088), (-CASTER_DEG, 0, 0), bev=0.004)
    add_box(bm_fr, B(0.0, 0.278, 0.535), (0.038, 0.068, 0.075), (-14, 0, 0), bev=0.004)

    # Central underbone main backbone tube diving cleanly down behind front wheel
    bb_pts = catmull([
        B(0.0, 0.246, 0.675),
        B(0.0, 0.266, 0.545),
        B(0.0, 0.286, 0.405),
        B(0.0, 0.304, 0.270),
        B(0.0, 0.324, 0.198),
    ], 6)
    add_tube(bm_fr, bb_pts, rounded_rect_2d(0.046, 0.056, 0.010, 2), up_hint=Vector((0, 0, 1)))

    # Lower front splitter cross-tube connecting backbone to twin floorboard cradle rails
    add_cyl(bm_fr, B(-0.072, 0.352, 0.202), B(0.072, 0.352, 0.202), 0.018, seg=14)
    # Mid & rear floorboard cross-tubes
    add_cyl(bm_fr, B(-0.108, 0.535, 0.178), B(0.108, 0.535, 0.178), 0.015, seg=12)
    add_cyl(bm_fr, B(-0.108, 0.725, 0.188), B(0.108, 0.725, 0.188), 0.018, seg=14)

    # Twin horizontal under-floor cradle rails + upswept rear subframe rails
    for sx in (1.0, -1.0):
        cradle_pts = catmull([
            B(sx * 0.066, 0.352, 0.204),
            B(sx * 0.092, 0.460, 0.184),
            B(sx * 0.108, 0.640, 0.178),
            B(sx * 0.105, 0.742, 0.198),
        ], 5)
        add_tube(bm_fr, cradle_pts, ellipse_2d(0.017, 0.017, 12), up_hint=Vector((0, 0, 1)))

        # Diagonal rising lower brace from floor cradle up to seat rail (classic eSAF/tubular underbone truss)
        sub_pts = catmull([
            B(sx * 0.105, 0.742, 0.200),
            B(sx * 0.102, 0.815, 0.345),
            B(sx * 0.095, 0.920, 0.520),
            B(sx * 0.088, 1.140, 0.672),
            B(sx * 0.080, 1.280, 0.748),
            B(sx * 0.072, 1.355, 0.788),
        ], 6)
        add_tube(bm_fr, sub_pts, ellipse_2d(0.015, 0.015, 12), up_hint=Vector((0, 0, 1)))

        # Secondary lower diagonal strut joining mid-backstay to rear shock tower zone
        strut_pts = catmull([
            B(sx * 0.102, 0.785, 0.275),
            B(sx * 0.098, 0.960, 0.455),
            B(sx * 0.092, 1.125, 0.620),
        ], 4)
        add_tube(bm_fr, strut_pts, ellipse_2d(0.012, 0.012, 10), up_hint=Vector((0, 0, 1)))

        # Welded engine hanger pivot lug + chrome pivot bolt
        add_box(bm_fr, B(sx * 0.095, 0.790, 0.260), (0.024, 0.056, 0.044), (18, 0, 0), bev=0.004)
        add_cyl(bm_hw, B(sx * 0.082, 0.790, 0.260), B(sx * 0.114, 0.790, 0.260), 0.009, seg=6)

    # Rear subframe cross-braces + loop tucked cleanly INSIDE taillight/rear spear (s <= 1.355!)
    add_cyl(bm_fr, B(-0.095, 0.940, 0.530), B(0.095, 0.940, 0.530), 0.014, seg=12)
    add_cyl(bm_fr, B(-0.088, 1.140, 0.672), B(0.088, 1.140, 0.672), 0.014, seg=12)
    add_cyl(bm_fr, B(-0.072, 1.355, 0.788), B(0.072, 1.355, 0.788), 0.012, seg=12)
    # Rear monoshock upper clevis bracket precisely aligned to Rear_Shock_Spring top B(-0.118, 1.135, 0.620)
    add_box(bm_fr, B(-0.112, 1.135, 0.635), (0.042, 0.044, 0.048), (12, 0, 0), bev=0.004)
    add_cyl(bm_hw, B(-0.136, 1.135, 0.620), B(-0.092, 1.135, 0.620), 0.008, seg=6)

    new_obj("Frame_Underbone_Chassis", bm_fr, "Dark_Steel", sharp_angle=40.0)
    new_obj("Frame_Hardware", bm_hw, "Chrome", sharp_angle=45.0)

    # ================================================================ 2. HORIZONTAL 160cc eSP+ ENGINE
    bm_eng = bmesh.new()
    bm_ehw = bmesh.new()
    bm_rub = bmesh.new()

    # Main crankcase housing bridging lower engine hanger back toward CVT / swingarm
    add_box(bm_eng, B(0.0, 0.9135, 0.275), (0.168, 0.182, 0.145), (0, 0, 0), bev=0.022)
    # Horizontal forward-pointing cylinder barrel (s = 0.72 -> 0.88, z = 0.215 -> 0.335)
    add_box(bm_eng, B(0.0, 0.805, 0.276), (0.136, 0.140, 0.116), (-6, 0, 0), bev=0.012)
    # Subtle water-cooled cast jacket ribs on top/sides of cylinder barrel
    for ds in (-0.040, -0.014, 0.012, 0.038):
        add_box(bm_eng, B(0.0, 0.805 + ds, 0.276), (0.148, 0.010, 0.124), (-6, 0, 0), bev=0.002)

    # Cylinder head block & beveled valve cover (s = 0.675 -> 0.745)
    add_box(bm_eng, B(0.0, 0.728, 0.284), (0.156, 0.068, 0.134), (-6, 0, 0), bev=0.010)
    add_box(bm_ehw, B(0.0, 0.692, 0.288), (0.132, 0.032, 0.108), (-6, 0, 0), bev=0.008)
    # 4 chrome valve-cover bolts
    for sx in (-0.050, 0.050):
        for dz in (-0.034, 0.034):
            add_cyl(bm_ehw, B(sx, 0.676, 0.288 + dz), B(sx, 0.670, 0.288 + dz), 0.0052, seg=6)
    # Spark plug boot recess on left cylinder side
    add_cyl(bm_ehw, B(-0.078, 0.735, 0.295), B(-0.104, 0.732, 0.298), 0.009, seg=10)

    # Upward-curved intake manifold + throttle body meeting Airbox_eSP
    int_pts = catmull([
        B(0.0, 0.740, 0.348),
        B(-0.015, 0.810, 0.398),
        B(-0.048, 0.895, 0.422),
        B(-0.095, 0.960, 0.432),
    ], 5)
    add_tube(bm_eng, int_pts, ellipse_2d(0.022, 0.022, 12))
    # Throttle body flange & black intake coupler
    add_cyl(bm_eng, B(-0.018, 0.800, 0.392), B(-0.036, 0.855, 0.415), 0.028, seg=14)
    add_cyl(bm_rub, B(-0.046, 0.888, 0.420), B(-0.096, 0.965, 0.434), 0.024, seg=12)

    # Black rubber radiator coolant hose connecting right cylinder head to Radiator_Core
    cool_pts = catmull([
        B(0.068, 0.745, 0.315),
        B(0.112, 0.820, 0.340),
        B(0.130, 0.920, 0.358),
        B(0.128, 0.985, 0.355),
    ], 5)
    add_tube(bm_rub, cool_pts, ellipse_2d(0.011, 0.011, 10))
    add_cyl(bm_ehw, B(0.128, 0.972, 0.356), B(0.128, 0.984, 0.356), 0.014, seg=12)

    new_obj("Engine_Cylinder_Block", bm_eng, "Cast_Alu", sharp_angle=38.0)
    new_obj("Engine_Head_Hardware", bm_ehw, "Chrome", sharp_angle=42.0)
    new_obj("Engine_Hoses", bm_rub, "Rubber_Grip", sharp_angle=45.0)

    # ================================================================ 3. MANDREL-BENT EXHAUST HEADER PIPE
    bm_hdr = bmesh.new()
    # Cast flange bolted to bottom of cylinder head (z=0.215)
    add_cyl(bm_hdr, B(0.010, 0.740, 0.228), B(0.010, 0.740, 0.206), 0.026, seg=12)
    hdr_pts = catmull([
        B(0.010, 0.740, 0.215),
        B(0.028, 0.770, 0.172),
        B(0.070, 0.840, 0.166),   # safely >= GC 0.140m (bottom ~0.150m)!
        B(0.118, 0.945, 0.170),
        B(0.140, 1.030, 0.184),
        B(0.156, 1.090, 0.206),
        B(0.165, 1.125, 0.228),   # exact junction into shortened Muffler_Canister inlet!
    ], 6)
    add_tube(bm_hdr, hdr_pts, ellipse_2d(0.0155, 0.0155, 14), up_hint=Vector((0, 0, 1)))
    new_obj("Exhaust_Header_Pipe", bm_hdr, "Dark_Steel", sharp_angle=42.0)

    # ================================================================ 4. SMOOTH TAPERED UNDERSEAT STORAGE TUB
    # Strictly BETWEEN twin rear subframe rails (half_w <= 0.098m, z >= 0.560m) -> zero boxy steps!
    from .common import build_loft_volume
    sk_tb = [0.680, 0.760, 0.920, 1.120, 1.250]
    tb_vals = np.array([
        [0.078, 0.565, 0.650],
        [0.094, 0.558, 0.675],
        [0.098, 0.568, 0.720],
        [0.094, 0.618, 0.765],
        [0.076, 0.665, 0.778],
    ])
    from .common import pchip, bspline_closed
    rings_tb = []
    for sv in np.linspace(sk_tb[0], sk_tb[-1], 18):
        hw, zb, zt = pchip(sk_tb, tb_vals, sv)[0]
        ctl = [
            (0.0, zb), (hw * 0.78, zb + 0.008), (hw, (zb + zt) * 0.5),
            (hw * 0.88, zt), (0.0, zt + 0.006),
            (-hw * 0.88, zt), (-hw, (zb + zt) * 0.5), (-hw * 0.78, zb + 0.008),
        ]
        pts = bspline_closed(ctl, 2)
        rings_tb.append([(float(p[0]), float(sv), float(p[1])) for p in pts])
    build_loft_volume("Underseat_Storage_Tub", rings_tb, "Plastic_MatteBlack", sharp_angle=44.0)
