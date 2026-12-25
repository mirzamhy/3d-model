"""Rear body, matte-black mid apron & diagonal deck cowl, thick saddle, split-V taillight & fender.

Rebuilt 100% as layered thin-shell quad cages (SUBSURF 2 + crease_edge + MIRROR + SOLIDIFY + BEVEL)
driven directly by camera-solved landmarks.json (AGENTS.md §3.1 — NO Loft+Boolean on hero shells).
"""
import math

import bmesh
import numpy as np
from mathutils import Vector

from .common import (
    B,
    B_pt,
    R_R,
    add_box,
    add_cyl,
    add_grid_surface,
    add_tube,
    bspline_closed,
    build_loft_volume,
    build_panel_cage,
    catmull,
    ellipse_2d,
    lm_pt,
    new_obj,
    pchip,
    rounded_rect_2d,
)


def _sharp_bspline_2d(pts_and_d, n=3):
    m = len(pts_and_d)
    ctl = []
    for i in range(m):
        p, d = pts_and_d[i]
        pc = np.asarray(p, float)
        if d > 0.0:
            pp = np.asarray(pts_and_d[i - 1][0], float)
            pn = np.asarray(pts_and_d[(i + 1) % m][0], float)
            v1, v2 = pp - pc, pn - pc
            l1, l2 = float(np.linalg.norm(v1)), float(np.linalg.norm(v2))
            t1 = min(d, l1 * 0.30) / max(l1, 1e-6)
            t2 = min(d, l2 * 0.30) / max(l2, 1e-6)
            ctl.append((float(pc[0] + v1[0] * t1), float(pc[1] + v1[1] * t1)))
            ctl.append((float(pc[0]), float(pc[1])))
            ctl.append((float(pc[0] + v2[0] * t2), float(pc[1] + v2[1] * t2)))
        else:
            ctl.append((float(pc[0]), float(pc[1])))
    return bspline_closed(ctl, n)


def build_mid_and_belly():
    """Matte-black flat floorboard, Underseat_Apron w/ V-seam, rising Lower_Deck_Side_Cowl w/ recessed scoop."""
    # ---------------------------------------------------------------- 1. Slim Floorboard_Deck (matte black plastic)
    bm_f = bmesh.new()
    add_box(bm_f, B(0.0, 0.515, 0.240), (0.336, 0.365, 0.026), (0, 0, 0), bev=0.007)
    add_box(bm_f, B(0.0, 0.510, 0.218), (0.285, 0.340, 0.024), (0, 0, 0), bev=0.006)
    for ix in np.linspace(-0.126, 0.126, 7):
        add_box(bm_f, B(ix, 0.515, 0.255), (0.012, 0.275, 0.004), (0, 0, 0), bev=0.0015)
    for sx in (1.0, -1.0):
        add_box(bm_f, B(sx * 0.142, 0.590, 0.255), (0.030, 0.105, 0.004), (0, 0, sx * 6), bev=0.0015)
    new_obj("Floorboard_Deck", bm_f, "Plastic_DeckGrip", sharp_angle=36.0, box_uv_scale=6.0)

    # ---------------------------------------------------------------- 2. Underseat_Apron (curved matte-black cage w/ V-seam!)
    # Runs continuously from floorboard (z=0.255) up to thick saddle underside (z=0.625) and back beneath Rear_Body_Spear!
    ua_v = [
        # Row 0: floorboard seam (center -> outer right)
        (0.000, 0.530, 0.254),  # 0
        (0.115, 0.530, 0.256),  # 1
        (0.160, 0.545, 0.262),  # 2
        (0.168, 0.655, 0.264),  # 3
        # Row 1: mid-shin knee-tuck curve (slightly concave forward for real footroom!)
        (0.000, 0.495, 0.435),  # 4
        (0.114, 0.506, 0.440),  # 5
        (0.164, 0.548, 0.445),  # 6
        (0.180, 0.720, 0.455),  # 7
        # Row 2: V-seam ridge beneath Rear_Body_Spear tip (z ~ 0.53..0.60)
        (0.000, 0.525, 0.595),  # 8
        (0.125, 0.535, 0.605),  # 9
        (0.168, 0.595, 0.602),  # 10
        (0.180, 0.790, 0.580),  # 11
        # Row 3: top tucked tightly behind saddle skirt & Rear_Body_Spear!
        (0.000, 0.555, 0.648),  # 12
        (0.118, 0.558, 0.645),  # 13
        (0.162, 0.620, 0.635),  # 14
        (0.172, 0.945, 0.565),  # 15: under rs_notch!
        # Extra rear lower flange sealing behind Lower_Deck_Side_Cowl peak (z=0.50, s=0.96)
        (0.178, 0.955, 0.485),  # 16
        (0.172, 0.875, 0.340),  # 17
    ]
    ua_q = [
        (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6),
        (4, 5, 9, 8), (5, 6, 10, 9), (6, 7, 11, 10),
        (8, 9, 13, 12), (9, 10, 14, 13), (10, 11, 15, 14),
        (3, 17, 16, 7), (7, 16, 15, 11),
    ]
    ua_c = {
        (0, 1): 0.85, (1, 2): 0.85, (2, 3): 0.85,
        (6, 7): 0.35, (10, 11): 0.90,  # crisp V-seam shelf right under spear!
        (11, 15): 0.85, (14, 15): 0.90,
        (3, 17): 0.85, (17, 16): 0.80, (16, 15): 0.80,
    }
    build_panel_cage(
        "Underseat_Apron", ua_v, ua_q, ua_c, "Plastic_MatteBlack",
        mirror=True, subsurf=2, solidify=0.0040, bevel=0.0012,
        outward_ref=(0.75, 0.55, 0.10),
    )

    # ---------------------------------------------------------------- 3. Lower_Deck_Side_Cowl (matte black rising diagonal!)
    # Sweeps cleanly from floorboard corner (s=0.38, z=0.22..0.27) up to peak (s=0.968, z=0.502)
    # covering front engine completely & meeting chevron radiator shroud! (NO white Lower_Side_Skirt!)
    ld_ft = lm_pt("ld_fwd_top")      # (0.166, 0.382, 0.270)
    ld_fb = lm_pt("ld_fwd_bot")      # (0.172, 0.380, 0.222)
    ld_mb = lm_pt("ld_mid_bot")      # (0.184, 0.635, 0.204)
    ld_rl = lm_pt("ld_rear_lo")      # (0.184, 0.855, 0.285)
    ld_rh = lm_pt("ld_rear_hi")      # (0.192, 0.968, 0.502)
    ld_tm = lm_pt("ld_top_mid")      # (0.186, 0.818, 0.435)
    ld_tf = lm_pt("ld_top_fwd")      # (0.174, 0.625, 0.305)
    # Outer raised rim vs recessed scoop pocket (matte black per IDN vario_abs_01.jpg!)
    sc_f = lm_pt("ld_scoop_fwd")     # (0.186, 0.680, 0.325)
    sc_t = lm_pt("ld_scoop_top")     # (0.196, 0.870, 0.460)
    sc_r = lm_pt("ld_scoop_rear")    # (0.194, 0.935, 0.405)
    sc_b = lm_pt("ld_scoop_bot")     # (0.186, 0.745, 0.296)

    ld_v = [
        # Bottom outer edge (front -> rear)
        ld_fb,                                     # 0
        (0.180, 0.510, 0.212),                     # 1
        ld_mb,                                     # 2: (0.184, 0.635, 0.204)
        (0.186, 0.755, 0.240),                     # 3 (unused in concentric ring, kept for readability)
        ld_rl,                                     # 4: (0.184, 0.855, 0.285)
        # Upper edge (front -> rear)
        ld_ft,                                     # 5
        (0.172, 0.505, 0.286),                     # 6
        ld_tf,                                     # 7: (0.174, 0.625, 0.305)
        ld_tm,                                     # 8 (unused in concentric ring)
        ld_rh,                                     # 9: (0.192, 0.968, 0.502)
        # Raised outer lip of concentric convex scoop pocket (strictly inside quad 2-4-9-7!)
        (0.190, 0.695, 0.315),                     # 10: scoop front
        (0.196, 0.865, 0.418),                     # 11: scoop top-rear
        (0.195, 0.868, 0.342),                     # 12: scoop rear-bot
        (0.190, 0.750, 0.278),                     # 13: scoop bottom-front
        # Recessed inner scoop floor (stepped -14mm inward & inset inside 10..13 for clean shadow pocket!)
        (0.176, 0.718, 0.314),                     # 14
        (0.182, 0.852, 0.398),                     # 15
        (0.182, 0.854, 0.348),                     # 16
        (0.178, 0.754, 0.296),                     # 17
        # Rear return lip tucking slightly behind radiator shroud front edge
        (0.158, 0.960, 0.490),                     # 18
        (0.156, 0.870, 0.288),                     # 19
    ]
    ld_q = [
        (0, 1, 6, 5),
        (1, 2, 7, 6),
        # Strictly convex 4-quad concentric scoop frame (zero bow-tie crossing!)
        (2, 13, 10, 7),
        (2, 4, 12, 13),
        (4, 9, 11, 12),
        (9, 7, 10, 11),
        # 4 stepped wall quads diving inward to scoop floor
        (10, 13, 17, 14),
        (13, 12, 16, 17),
        (12, 11, 15, 16),
        (11, 10, 14, 15),
        # Inner flat scoop floor
        (14, 17, 16, 15),
        # Rear return flange meeting radiator shroud
        (4, 19, 18, 9),
    ]
    ld_c = {
        (0, 1): 0.85, (1, 2): 0.85, (2, 4): 0.85,
        (5, 6): 0.85, (6, 7): 0.85, (7, 9): 0.88,
        (4, 9): 0.90, (0, 5): 0.90,
        (10, 11): 0.72, (11, 12): 0.75, (12, 13): 0.72, (13, 10): 0.72,
        (14, 15): 0.78, (15, 16): 0.78, (16, 17): 0.78, (17, 14): 0.78,
        (9, 18): 0.85, (4, 19): 0.85,
    }
    build_panel_cage(
        "Lower_Deck_Side_Cowl", ld_v, ld_q, ld_c, "Plastic_MatteBlack",
        mirror=True, subsurf=2, solidify=0.0040, bevel=0.0012,
        outward_ref=(0.95, 0.15, 0.10),
    )

    # Dark internal floor/engine backing liner sealing gap behind lower deck & floorboard
    ln_v = [
        (0.118, 0.365, 0.195), (0.125, 0.640, 0.190),
        (0.130, 0.865, 0.275), (0.132, 0.955, 0.495),
        (0.128, 0.640, 0.305), (0.122, 0.365, 0.260),
    ]
    build_panel_cage(
        "Mid_Chassis_Liner", ln_v, [(0, 1, 4, 5), (1, 2, 3, 4)],
        {(0, 1): 0.9, (1, 2): 0.9, (2, 3): 0.9, (3, 4): 0.9, (4, 5): 0.9, (5, 0): 0.9},
        "Exhaust_Bore", mirror=True, subsurf=1, solidify=0.003, bevel=0.0,
        outward_ref=(1.0, 0.0, 0.0),
    )

    # Folding aluminum pillion footrests tucked tightly against rear shoulder (no wide sideways spikes!)
    bm_peg = bmesh.new()
    for sx in (1.0, -1.0):
        add_box(bm_peg, B(sx * 0.184, 0.958, 0.422), (0.024, 0.072, 0.018), (-22, 0, sx * -4), bev=0.005)
        add_cyl(bm_peg, B(sx * 0.164, 0.928, 0.415), B(sx * 0.188, 0.928, 0.415), 0.0085, seg=10)
    new_obj("Pillion_Footrests", bm_peg, "Brushed_Alu", sharp_angle=38.0)


def build_rear_body_and_tail():
    """High pointed white Rear_Body_Spear cage, thick saddle (z_bot=0.625), split-V taillight & swept fender."""
    # ---------------------------------------------------------------- 1. Rear_Body_Spear (HIGH pointed arrow cage!)
    # Directly driven by verified Gate 2 landmarks.json (ZERO vertical front wall, high cutaway arch!)
    rs_tip = lm_pt("rs_tip")          # (0.184, 0.618, 0.612)
    rs_lm  = lm_pt("rs_low_mid")      # (0.190, 0.800, 0.592)
    rs_nt  = lm_pt("rs_notch")        # (0.188, 0.962, 0.562)
    rs_am  = lm_pt("rs_arch_mid")     # (0.166, 1.160, 0.675)
    rs_tb  = lm_pt("rs_tail_bot")     # (0.128, 1.355, 0.790)
    rs_tt  = lm_pt("rs_tail_top")     # (0.104, 1.438, 0.885)
    rs_sr  = lm_pt("rs_seat_rear")    # (0.132, 1.295, 0.858)
    rs_sm  = lm_pt("rs_seat_mid")     # (0.168, 0.985, 0.735)
    rs_sf  = lm_pt("rs_seat_fwd")     # (0.172, 0.712, 0.666)
    rg_f   = lm_pt("rs_ridge_fwd")    # (0.192, 0.728, 0.642)
    rg_m   = lm_pt("rs_ridge_mid")    # (0.196, 0.975, 0.662)
    rg_r   = lm_pt("rs_ridge_rear")   # (0.148, 1.325, 0.826)

    # Extra smooth ridge point for slight 2-4mm automotive surface crown along lower/upper flanks
    rg_am = (0.178, 1.165, 0.752)
    rb_v = [
        # Upper row (seat rim: front tip -> tail top)
        rs_tip,                                         # 0: sharp front arrow point
        rs_sf,                                          # 1
        (0.171, 0.855, 0.704),                          # 2
        rs_sm,                                          # 3
        (0.153, 1.155, 0.808),                          # 4
        rs_sr,                                          # 5
        rs_tt,                                          # 6: sharp tail tip beside grab rail
        # Center crisp origami ridge spine (separates bright upward shoulder vs lower tucked flank!)
        (rs_tip[0] + 0.004, rs_tip[1] + 0.004, rs_tip[2] - 0.002),  # 7 (wait near tip merge into tip-adjacent)
        rg_f,                                           # 8
        (0.198, 0.850, 0.654),                          # 9
        rg_m,                                           # 10
        rg_am,                                          # 11
        rg_r,                                           # 12
        (rs_tt[0] + 0.006, rs_tt[1] - 0.005, rs_tt[2] - 0.024),     # 13: tail bevel center
        # Lower row (flat run -> notch -> steep 36° climb over open rear arch!)
        (rs_tip[0] - 0.002, rs_tip[1] + 0.045, rs_tip[2] - 0.010),  # 14
        rs_lm,                                          # 15
        rs_nt,                                          # 16
        rs_am,                                          # 17
        rs_tb,                                          # 18: stops cleanly at taillight bottom corner!
        # Inner tucked return lips (~14mm inward so spear looks thick & automotive at edges!)
        (rs_sr[0] - 0.020, rs_sr[1], rs_sr[2] - 0.006), # 19
        (rs_sm[0] - 0.024, rs_sm[1], rs_sm[2] - 0.004), # 20
        (rs_sf[0] - 0.022, rs_sf[1], rs_sf[2] - 0.004), # 21
    ]
    # Clean all-quad strip topology (zero degenerate tris at spear tip: tip -> row of 2 quads fanning out smoothly)
    rb_v_clean = [
        # Upper seat edge (0..5)
        rs_tip,                                         # 0
        rs_sf,                                          # 1
        (0.171, 0.855, 0.704),                          # 2
        rs_sm,                                          # 3
        (0.153, 1.155, 0.808),                          # 4
        rs_sr,                                          # 5
        rs_tt,                                          # 6
        # Origami ridge spine (7..12)
        rg_f,                                           # 7
        (0.198, 0.850, 0.654),                          # 8
        rg_m,                                           # 9
        rg_am,                                          # 10
        rg_r,                                           # 11
        (rs_tt[0] + 0.004, rs_tt[1] - 0.006, rs_tt[2] - 0.028), # 12
        # Lower edge (13..17)
        rs_lm,                                          # 13
        rs_nt,                                          # 14
        rs_am,                                          # 15
        rs_tb,                                          # 16
        # Extra sharp upper-front nose vertex below seat rim so front spear is an exact 4-sided quad nose!
        (0.186, 0.655, 0.608),                          # 17
    ]
    rb_q = [
        # Front tip quad + upper bright chamfer strip
        (0, 1, 7, 17),
        (1, 2, 8, 7),
        (2, 3, 9, 8),
        (3, 4, 10, 9),
        (4, 5, 11, 10),
        (5, 6, 12, 11),
        # Lower tucked flank strip (holds VARIO 160 emblem flat!)
        (17, 7, 13, 14),  # Wait: avoid crossing! Use (7,8,14,13)
    ]
    # Exact monotonic all-quad grid indexing:
    # Top row (0..6): rs_tip(0), rs_sf(1), mid1(2), rs_sm(3), mid2(4), rs_sr(5), rs_tt(6)
    # Mid row (7..13): tip_m(7), rg_f(8), rg_m1(9), rg_m(10), rg_am(11), rg_r(12), tail_m(13)
    # Bot row (14..20): tip_b(14), bot_f(15), rs_lm(16), rs_nt(17), rs_am(18), bot_t(19), rs_tb(20)
    rb_v2 = [
        rs_tip,                                         # 0
        (rs_sf[0], rs_sf[1], rs_sf[2] + 0.014),         # 1: straight taut rising seat edge!
        (0.171, 0.855, 0.722),                          # 2
        (rs_sm[0], rs_sm[1], rs_sm[2] + 0.014),         # 3
        (0.153, 1.155, 0.818),                          # 4
        rs_sr,                                          # 5
        rs_tt,                                          # 6
        (0.185, 0.625, 0.610),                          # 7
        rg_f,                                           # 8
        (0.198, 0.850, 0.662),                          # 9
        rg_m,                                           # 10
        rg_am,                                          # 11
        rg_r,                                           # 12
        (0.112, 1.404, 0.840),                          # 13
        (0.183, 0.635, 0.606),                          # 14
        (0.187, 0.715, 0.600),                          # 15
        rs_lm,                                          # 16
        rs_nt,                                          # 17
        rs_am,                                          # 18
        (0.146, 1.265, 0.736),                          # 19
        (0.116, 1.358, 0.790),                          # 20: hugs taillight side bezel cleanly!
    ]
    rb_q2 = []
    for k in range(6):
        rb_q2.append((k, k + 1, 7 + k + 1, 7 + k))
        rb_q2.append((7 + k, 7 + k + 1, 14 + k + 1, 14 + k))
    rb_c2 = {}
    for k in range(6):
        rb_c2[(k, k + 1)] = 0.88       # crisp seat edge
        rb_c2[(7 + k, 7 + k + 1)] = 0.95  # RAZOR longitudinal origami ridge!
        rb_c2[(14 + k, 14 + k + 1)] = 0.92 # crisp lower wheel-arch edge
    rb_c2[(0, 7)] = 0.95
    rb_c2[(7, 14)] = 0.95
    rb_c2[(6, 13)] = 0.92
    rb_c2[(13, 20)] = 0.92
    build_panel_cage(
        "Rear_Body_Spear", rb_v2, rb_q2, rb_c2, "Paint_MatteWhite",
        mirror=True, subsurf=2, solidify=0.0038, bevel=0.0012,
        outward_ref=(0.94, 0.0, 0.34),
    )

    # ---------------------------------------------------------------- 2. Rear_Tail_Accent (gloss Piano_Black blade beside grab rail)
    ta_v = [
        (0.122, 1.125, 0.808), (0.118, 1.275, 0.858), (0.095, 1.415, 0.888), (0.055, 1.438, 0.886),
        (0.145, 1.125, 0.798), (0.140, 1.275, 0.848), (0.114, 1.415, 0.876), (0.068, 1.436, 0.874),
    ]
    ta_q = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)]
    ta_c = {
        (0, 1): 0.85, (1, 2): 0.85, (2, 3): 0.85,
        (4, 5): 0.85, (5, 6): 0.85, (6, 7): 0.85,
        (0, 4): 0.9, (3, 7): 0.9,
    }
    build_panel_cage(
        "Rear_Tail_Accent", ta_v, ta_q, ta_c, "Piano_Black",
        mirror=True, subsurf=2, solidify=0.0032, bevel=0.0010,
        outward_ref=(0.45, -0.25, 0.86),
    )

    # ---------------------------------------------------------------- 3. Rear_Under_Tail (matte black panel sealing wheel arch underside)
    rows_ut = [
        [(0.0, 1.060, 0.618), (0.088, 1.070, 0.625), (0.132, 1.095, 0.642)],
        [(0.0, 1.215, 0.688), (0.084, 1.225, 0.696), (0.118, 1.245, 0.715)],
        [(0.0, 1.355, 0.742), (0.064, 1.345, 0.752), (0.098, 1.335, 0.770)],
        [(0.0, 1.428, 0.774), (0.052, 1.404, 0.786), (0.098, 1.380, 0.798)],
    ]
    bm_ut = bmesh.new()
    add_grid_surface(bm_ut, [[B_pt(p) for p in r] for r in rows_ut], outward_ref=Vector((0, -0.45, -0.88)))
    new_obj("Rear_Under_Tail", bm_ut, "Plastic_MatteBlack", mirror=True, solidify=0.008, bevel=0.0, sharp_angle=36.0)

    # ---------------------------------------------------------------- 4. Thick Plush Saddle_Seat (~14-15cm front thickness down to z=0.625!)
    # Matches vario_abs_01.jpg, click160_abs_2022.jpg & landmarks.json["seat_profile"]!
    sk_st = [0.548, 0.615, 0.685, 0.790, 0.895, 0.990, 1.080, 1.225, 1.335, 1.392]
    # [z_mid, half_w, h_top, h_bot] — thick front nose z_bot=0.622, rider bucket EXACT SEAT_H=0.778!
    st_vals = np.array([
        [0.668, 0.105, 0.046, 0.046],   # z_top=0.714, z_bot=0.622 (sits flush over Underseat_Apron!)
        [0.692, 0.144, 0.056, 0.068],   # z_top=0.748, z_bot=0.624 (thick ~12.4cm!)
        [0.706, 0.158, 0.062, 0.072],   # z_top=0.768, z_bot=0.634 (13.4cm!)
        [0.718, 0.164, 0.060, 0.064],   # rider bucket EXACT SEAT_H=0.778m, z_bot=0.654!
        [0.728, 0.164, 0.060, 0.058],   # z_top=0.788, hugs rs_seat_fwd/mid!
        [0.758, 0.160, 0.062, 0.052],   # crisp lumbar rise (z_top=0.820)
        [0.796, 0.152, 0.058, 0.048],   # bolster crest (z_top=0.854)
        [0.832, 0.124, 0.052, 0.042],   # smooth taut pillion (narrowed to prevent Rear_Body_Spear poke)
        [0.850, 0.100, 0.044, 0.036],   # z_top=0.894
        [0.858, 0.068, 0.032, 0.028],   # sleek rear tip inside grab rail (z_top=0.890)
    ])
    rings_seat = []
    n_ring = 32
    for sv in np.linspace(sk_st[0], sk_st[-1], 36):
        zm, hw, ht, hb = pchip(sk_st, st_vals, sv)[0]
        ring = []
        for j in range(n_ring):
            a = j * math.tau / n_ring
            ca, sa = math.cos(a), math.sin(a)
            sx = math.copysign(abs(ca) ** 0.62, ca) * hw
            sz = math.copysign(abs(sa) ** (0.64 if sa >= 0 else 0.72), sa) * (ht if sa >= 0 else hb)
            ring.append((float(sx), float(sv), float(zm + sz)))
        rings_seat.append(ring)
    build_loft_volume("Saddle_Seat", rings_seat, "Seat_Leather", sharp_angle=48.0, box_uv_scale=5.0)

    # Raised stitched bolster step seam bead
    bm_pip = bmesh.new()
    for sx in (1.0, -1.0):
        pts_p = []
        for sv in np.linspace(0.575, 1.372, 26):
            zm, hw, ht, _ = pchip(sk_st, st_vals, sv)[0]
            a = math.radians(38.0)
            ca, sa = math.cos(a), math.sin(a)
            pts_p.append(B(sx * (abs(ca) ** 0.62) * hw, sv, zm + (abs(sa) ** 0.64) * ht + 0.0020))
        add_tube(bm_pip, pts_p, ellipse_2d(0.0026, 0.0020, 8), cap=True)
    pts_tr = []
    for u in np.linspace(-1.0, 1.0, 21):
        sv_t = 0.992 - 0.032 * (u * u)
        zm, hw, ht, _ = pchip(sk_st, st_vals, sv_t)[0]
        ang = math.pi * 0.5 - u * math.radians(52.0)
        ca, sa = math.cos(ang), math.sin(ang)
        pts_tr.append(B(math.copysign(abs(ca) ** 0.62, ca) * hw, sv_t, zm + (abs(sa) ** 0.64) * ht + 0.0022))
    add_tube(bm_pip, pts_tr, ellipse_2d(0.0024, 0.0018, 8), cap=True)
    new_obj("Saddle_Seam_Bead", bm_pip, "Plastic_MatteBlack", sharp_angle=45.0)

    # ---------------------------------------------------------------- 5. Low Tight Split-Wing Rear_Grab_Rail (s <= 1.448!)
    tk_gr = [0.0, 0.28, 0.55, 0.80, 0.92, 1.0]
    gr_vals = np.array([
        [0.118, 1.135, 0.822, 0.015, 0.0085],
        [0.132, 1.245, 0.866, 0.016, 0.0090],
        [0.124, 1.355, 0.892, 0.015, 0.0090],
        [0.098, 1.425, 0.902, 0.014, 0.0088],
        [0.048, 1.446, 0.904, 0.012, 0.0082],
        [0.000, 1.450, 0.904, 0.011, 0.0080],
    ])
    rings_gr = []
    ts_gr = np.linspace(0.0, 1.0, 24)
    centers = [pchip(tk_gr, gr_vals, t)[0] for t in ts_gr]
    for i, c in enumerate(centers):
        cx, cs, cz, hw, hh = float(c[0]), float(c[1]), float(c[2]), float(c[3]), float(c[4])
        c_prev = centers[max(0, i - 1)]
        c_next = centers[min(len(centers) - 1, i + 1)]
        tang = Vector((float(c_next[0] - c_prev[0]), float(c_next[1] - c_prev[1]), float(c_next[2] - c_prev[2])))
        tang = tang.normalized() if tang.length > 1e-6 else Vector((0, 1, 0))
        side = tang.cross(Vector((0, 0, 1)))
        side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
        up_o = side.cross(tang).normalized()
        prof = [((-hw * 0.82, -hh), 0.0020), ((hw * 0.82, -hh), 0.0020), ((hw, 0.0), 0.0022),
                ((hw * 0.72, hh), 0.0022), ((-hw * 0.72, hh), 0.0022), ((-hw, 0.0), 0.0022)]
        pts = _sharp_bspline_2d(prof, 2)
        ctr = Vector((cx, cs, cz))
        rings_gr.append([(float((ctr + side * float(p[0]) + up_o * float(p[1])).x),
                          float((ctr + side * float(p[0]) + up_o * float(p[1])).y),
                          float((ctr + side * float(p[0]) + up_o * float(p[1])).z)) for p in pts])
    build_loft_volume("Rear_Grab_Rail", rings_gr, "Dark_Steel", mirror=True, sharp_angle=34.0)

    # ---------------------------------------------------------------- 6. Taillight_* (pulled forward cleanly to s=1.34..1.438!)
    bm_tl_h = bmesh.new()
    bm_tl_led = bmesh.new()
    bm_tl_lens = bmesh.new()

    rows_tl_h = [
        [(0.0, 1.418, 0.778), (0.044, 1.398, 0.790), (0.088, 1.374, 0.806), (0.114, 1.358, 0.816)],
        [(0.0, 1.428, 0.822), (0.048, 1.406, 0.832), (0.092, 1.380, 0.844), (0.114, 1.364, 0.852)],
        [(0.0, 1.432, 0.864), (0.050, 1.410, 0.868), (0.094, 1.384, 0.874), (0.110, 1.368, 0.876)],
    ]
    add_grid_surface(bm_tl_h, [[B_pt(p) for p in r] for r in rows_tl_h], outward_ref=Vector((0, -0.9, 0.2)))
    for sx in (1.0, -1.0):
        bar_u = catmull([B(sx * 0.014, 1.436, 0.846), B(sx * 0.058, 1.412, 0.852), B(sx * 0.102, 1.384, 0.860)], 5)
        add_tube(bm_tl_led, bar_u, rounded_rect_2d(0.008, 0.006, 0.002, 2))
        bar_l = catmull([B(sx * 0.012, 1.432, 0.814), B(sx * 0.056, 1.408, 0.826), B(sx * 0.098, 1.382, 0.838)], 5)
        add_tube(bm_tl_led, bar_l, rounded_rect_2d(0.008, 0.006, 0.002, 2))

    rows_tll = [
        [(0.0, 1.436, 0.782), (0.046, 1.414, 0.794), (0.090, 1.388, 0.810), (0.112, 1.372, 0.818)],
        [(0.0, 1.444, 0.824), (0.050, 1.420, 0.834), (0.092, 1.394, 0.846), (0.112, 1.378, 0.854)],
        [(0.0, 1.446, 0.864), (0.052, 1.422, 0.869), (0.094, 1.396, 0.874), (0.110, 1.380, 0.876)],
    ]
    add_grid_surface(bm_tl_lens, [[B_pt(p) for p in r] for r in rows_tll], outward_ref=Vector((0, -0.9, 0.2)), crease_cols=(0,))
    new_obj("Taillight_Housing", bm_tl_h, "Piano_Black", mirror=True, solidify=0.016, bevel=0.0, sharp_angle=36.0)
    new_obj("Taillight_LEDs", bm_tl_led, "LED_Ruby", sharp_angle=45.0)
    new_obj("Taillight_Lens", bm_tl_lens, "Ruby_Lens", mirror=True, solidify=0.004, bevel=0.0, sharp_angle=46.0)

    # ---------------------------------------------------------------- 7. Swept ~40° Rear_Fender
    zk_rf = [0.435, 0.490, 0.545, 0.610, 0.668, 0.715, 0.752]
    fnd_vals = np.array([
        [1.568, 0.022, 0.010, 0.010],
        [1.546, 0.048, 0.015, 0.012],
        [1.522, 0.070, 0.017, 0.014],
        [1.490, 0.080, 0.014, 0.014],
        [1.462, 0.082, 0.012, 0.016],
        [1.440, 0.074, 0.012, 0.018],
        [1.420, 0.064, 0.010, 0.018],
    ])
    rings_fnd = []
    for zv in np.linspace(zk_rf[0], zk_rf[-1], 22):
        sc, xo, sb, th = pchip(zk_rf, fnd_vals, zv)[0]
        prof = [
            ((0.0, sc + 0.008), 0.0020), ((xo * 0.62, sc - sb * 0.35), 0.0022),
            ((xo, sc - sb), 0.0020), ((xo - 0.008, sc - sb - th), 0.0020),
            ((0.0, sc - th * 0.90), 0.0), ((-xo + 0.008, sc - sb - th), 0.0020),
            ((-xo, sc - sb), 0.0020), ((-xo * 0.62, sc - sb * 0.35), 0.0022),
        ]
        pts = _sharp_bspline_2d(prof, 2)
        rings_fnd.append([(float(p[0]), float(p[1]), float(zv)) for p in pts])
    build_loft_volume("Rear_Fender", rings_fnd, "Plastic_MatteBlack", sharp_angle=34.0)

    bm_rfp = bmesh.new()
    add_box(bm_rfp, B(0.0, 1.508, 0.578), (0.246, 0.012, 0.102), (-24, 0, 0), bev=0.003)
    add_box(bm_rfp, B(0.0, 1.478, 0.682), (0.068, 0.032, 0.015), (-24, 0, 0), bev=0.004)
    add_box(bm_rfp, B(0.0, 1.474, 0.708), (0.090, 0.018, 0.026), (-24, 0, 0), bev=0.004)
    for sx in (1.0, -1.0):
        add_box(bm_rfp, B(sx * 0.044, 1.442, 0.728), (0.016, 0.048, 0.036), (-18, 0, 0), bev=0.003)
    new_obj("Rear_Fender_PlateMount", bm_rfp, "Plastic_MatteBlack", sharp_angle=34.0)
    import bpy
    ob_fnd = bpy.data.objects["Rear_Fender"]
    ob_pm = bpy.data.objects["Rear_Fender_PlateMount"]
    bpy.ops.object.select_all(action="DESELECT")
    ob_fnd.select_set(True)
    ob_pm.select_set(True)
    bpy.context.view_layer.objects.active = ob_fnd
    bpy.ops.object.join()

    bm_rr = bmesh.new()
    add_box(bm_rr, B(0.0, 1.484, 0.708), (0.078, 0.011, 0.020), (-24, 0, 0), bev=0.0025)
    new_obj("Rear_Reflector", bm_rr, "Reflector_Red", sharp_angle=40.0)

    bm_rs_h = bmesh.new()
    bm_rs_l = bmesh.new()
    for sx in (1.0, -1.0):
        add_tube(bm_rs_h, [B(sx * 0.062, 1.438, 0.724), B(sx * 0.104, 1.434, 0.723)],
                 rounded_rect_2d(0.016, 0.013, 0.004, 2), scale_list=[1.05, 0.78])
        add_tube(bm_rs_h, [B(sx * 0.100, 1.434, 0.723), B(sx * 0.126, 1.430, 0.723), B(sx * 0.152, 1.424, 0.723)],
                 rounded_rect_2d(0.022, 0.020, 0.005, 2), scale_list=[0.68, 1.05, 0.56])
        add_tube(bm_rs_l, [B(sx * 0.110, 1.441, 0.723), B(sx * 0.130, 1.438, 0.723), B(sx * 0.146, 1.433, 0.723)],
                 rounded_rect_2d(0.008, 0.012, 0.0025, 2), scale_list=[0.78, 1.0, 0.62])
    new_obj("Rear_Turn_Housing", bm_rs_h, "Plastic_MatteBlack", sharp_angle=34.0)
    new_obj("Rear_Turn_Amber", bm_rs_l, "Turn_Amber_Off", sharp_angle=45.0)

    # ---------------------------------------------------------------- 8. Rear_Tire_Hugger
    bm_hg = bmesh.new()
    angs = np.linspace(math.radians(58), math.radians(146), 16)
    grid_h = []
    for a in angs:
        row = []
        for u in np.linspace(-1.0, 1.0, 9):
            crown = 0.004 * math.exp(-abs(u) * 7.0)
            rad = R_R + 0.021 + crown - 0.026 * (u * u)
            row.append(B(u * 0.072, 1.277 - math.cos(a) * rad, R_R + math.sin(a) * rad))
        grid_h.append(row)
    add_grid_surface(bm_hg, grid_h, outward_ref=Vector((0, 0, 1)), crease_cols=(4,))
    new_obj("Rear_Tire_Hugger", bm_hg, "Plastic_MatteBlack", solidify=0.005, bevel=0.0015, bevel_seg=1, sharp_angle=40.0)
