"""Front bodywork module — 3-layer folded thin-shell quad-cage fairing (Gate 3 Focus Pass 1).

Fixes from Gate 3 visual review:
- Front_Upper_Wing lower bevel pulls cleanly down to meet Front_V_Mask & headlamp brow (zero triangular gap!).
- Front_Side_Wing folds sharply INWARD at its front edge to wrap tightly around the outer headlamp bezel (no floating card in front view!).
- Front_Knee_Guard & Front_Lower_UnderCowl include beveled inward-folded front return cheeks wrapping around the fork cavity toward Front_Inner_Fender.
- Front_V_Mask widens into an unbroken swept Piano_Black chevron seamlessly framing both headlamp chambers & upper wing seam.
"""
import bmesh

from .common import (
    B,
    add_box,
    build_panel_cage,
    lm_pt,
    new_obj,
)


def build_front_fairing():
    # ================================================================ 1. LAYER 1: Front_Upper_Wing (Paint_MatteWhite)
    fuw_bm = lm_pt("fuw_brow_mid")    # (0.105, -0.032, 0.738)
    fuw_bo = lm_pt("fuw_brow_out")    # (0.170,  0.085, 0.780)
    fuw_ear = lm_pt("fuw_ear")        # (0.178,  0.348, 0.902)
    fuw_nk = lm_pt("fuw_neck")        # (0.088,  0.320, 0.892)

    uw_v = [
        # Row 0: inner edge kissing glossy Piano_Black center shield seamlessly
        (0.022, -0.095, 0.706),    # 0: meets V-mask beak shoulder
        (0.056,  0.015, 0.768),    # 1
        (0.072,  0.165, 0.854),    # 2
        fuw_nk,                    # 3: rear neck shoulder
        # Row 1: main forward-sloped cheek facet (framing DRL pod)
        (0.068, -0.068, 0.720),    # 4
        (0.114,  0.052, 0.785),    # 5
        (0.130,  0.198, 0.862),    # 6
        (0.138,  0.334, 0.898),    # 7
        # Row 2: crisp outer shoulder crease
        fuw_bm,                    # 8
        (0.158,  0.068, 0.780),    # 9
        (0.174,  0.215, 0.852),    # 10
        fuw_ear,                   # 11: sharp rear-top ear tip
        # Row 3: lower bevel edge wrapping down tightly to headlamp V-brow & layered shadow gap over side wing
        (0.122, -0.012, 0.704),    # 12: seals tightly onto Front_V_Mask outer brow!
        (0.168,  0.068, 0.732),    # 13
        (0.180,  0.212, 0.808),    # 14
        (0.176,  0.332, 0.848),    # 15
    ]
    uw_q = [
        (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6),
        (4, 5, 9, 8), (5, 6, 10, 9), (6, 7, 11, 10),
        (8, 9, 13, 12), (9, 10, 14, 13), (10, 11, 15, 14),
    ]
    uw_c = {
        (0, 1): 0.88, (1, 2): 0.88, (2, 3): 0.88,
        (8, 9): 0.92, (9, 10): 0.92, (10, 11): 0.95,
        (12, 13): 0.88, (13, 14): 0.90, (14, 15): 0.90,
        (3, 7): 0.95, (7, 11): 0.95, (11, 15): 0.95,
        (0, 4): 0.92, (4, 8): 0.92, (8, 12): 0.92,
    }
    build_panel_cage(
        "Front_Upper_Wing", uw_v, uw_q, uw_c, "Paint_MatteWhite",
        mirror=True, subsurf=2, solidify=0.0040, bevel=0.0012,
        outward_ref=(0.55, 0.55, 0.62),
    )

    # ================================================================ 2. LAYER 2: Front_Side_Wing (3D wrapped stealth blade!)
    # Front column folds sharply INWARD toward x=0.140..0.150 so front view looks solid & muscular (zero floating card!).
    fsw_rt = lm_pt("fsw_rear_top")   # (0.194, 0.368, 0.808)
    fsw_re = lm_pt("fsw_rear_ear")   # (0.200, 0.400, 0.770)
    fsw_br = lm_pt("fsw_bot_rear")   # (0.198, 0.305, 0.632)
    fsw_ws = lm_pt("fsw_waist")      # (0.192, 0.095, 0.576)
    fsw_le = lm_pt("fsw_lamp_end")   # (0.165, 0.002, 0.648)
    fsw_bm = lm_pt("fsw_brow_mid")   # (0.184, 0.115, 0.712)
    fsw_rf = lm_pt("fsw_ridge_f")    # (0.188, 0.055, 0.665)

    sw_v = [
        # Top edge (inward wrap kisses lamp outer bezel -> rear top ear)
        (0.154, 0.010, 0.706),     # 0: sealed tightly onto outer headlamp housing top wall!
        fsw_le,                    # 1: front-outer shoulder bevel
        fsw_bm,                    # 2
        (0.190, 0.245, 0.768),     # 3
        fsw_rt,                    # 4: sharp top-rear blade tip!
        # Mid sword ridge (+5mm outward crown, front wraps neatly around headlamp side!)
        (0.156, 0.010, 0.664),     # 5: sealed tightly onto outer headlamp housing mid wall!
        (0.174, 0.028, 0.644),     # 6
        fsw_rf,                    # 7
        (0.202, 0.215, 0.695),     # 8
        fsw_re,                    # 9: crisp rear bevel corner!
        # Lower edge (wraps inward above black knee guard & headlamp chin corner!)
        (0.154, 0.018, 0.638),     # 10: seals cleanly to Headlamp_Chin_Lip outer corner!
        (0.176, 0.048, 0.614),     # 11
        fsw_ws,                    # 12: sharp waist corner
        (0.198, 0.205, 0.604),     # 13
        fsw_br,                    # 14: bottom rear corner above black knee guard!
    ]
    sw_q = []
    for k in range(4):
        sw_q.append((k, k + 1, 5 + k + 1, 5 + k))
        sw_q.append((5 + k, 5 + k + 1, 10 + k + 1, 10 + k))
    sw_c = {}
    for k in range(4):
        sw_c[(k, k + 1)] = 0.90
        sw_c[(5 + k, 5 + k + 1)] = 0.94 if k >= 1 else 0.85
        sw_c[(10 + k, 10 + k + 1)] = 0.92
    sw_c[(0, 5)] = 0.90; sw_c[(5, 10)] = 0.90
    sw_c[(1, 6)] = 0.88; sw_c[(6, 11)] = 0.88   # crisp front corner fold!
    sw_c[(4, 9)] = 0.95; sw_c[(9, 14)] = 0.95   # razor floating rear edge!
    build_panel_cage(
        "Front_Side_Wing", sw_v, sw_q, sw_c, "Paint_MatteWhite",
        mirror=True, subsurf=2, solidify=0.0040, bevel=0.0012,
        outward_ref=(0.88, 0.45, 0.12),
    )

    # ================================================================ 3. LAYER 3A: Front_Knee_Guard (pentagonal matte black, wrapped inward!)
    kg_tf = lm_pt("kg_top_fwd")      # (0.186, 0.168, 0.575)
    kg_tr = lm_pt("kg_top_rear")     # (0.196, 0.368, 0.580)
    kg_mb = lm_pt("kg_mid_bulge")    # (0.202, 0.392, 0.515)
    kg_br = lm_pt("kg_bot_rear")     # (0.178, 0.355, 0.372)
    kg_bf = lm_pt("kg_bot_fwd")      # (0.166, 0.232, 0.378)

    kg_v = [
        (0.118, 0.188, 0.568),     # 0: seals tightly onto Front_Inner_Fender!
        kg_tf,                     # 1
        kg_tr,                     # 2
        (0.120, 0.228, 0.488),     # 3
        (0.190, 0.258, 0.495),     # 4
        kg_mb,                     # 5: bold knee deflector ridge!
        (0.118, 0.242, 0.382),     # 6
        kg_bf,                     # 7
        kg_br,                     # 8
        (0.148, 0.368, 0.515),     # 9: rear return edge toward legshield
        (0.146, 0.362, 0.378),     # 10
        (0.148, 0.355, 0.576),     # 11
    ]
    kg_q = [
        (0, 1, 4, 3), (1, 2, 5, 4),
        (3, 4, 7, 6), (4, 5, 8, 7),
        (2, 11, 9, 5), (5, 9, 10, 8),
    ]
    kg_c = {
        (0, 1): 0.88, (1, 2): 0.92, (2, 5): 0.95, (5, 8): 0.95,
        (7, 8): 0.90, (6, 7): 0.88, (0, 3): 0.88, (3, 6): 0.88,
        (4, 5): 0.85, (1, 4): 0.80, (4, 7): 0.80,
        (2, 11): 0.90, (11, 9): 0.90, (9, 10): 0.90, (10, 8): 0.90,
    }
    build_panel_cage(
        "Front_Knee_Guard", kg_v, kg_q, kg_c, "Plastic_MatteBlack",
        mirror=True, subsurf=2, solidify=0.0040, bevel=0.0012,
        outward_ref=(0.86, 0.45, 0.0),
    )

    # ================================================================ 4. LAYER 3B: Front_Lower_UnderCowl (L-shaped WHITE wrap w/ front cheek!)
    uc_tf = lm_pt("uc_leg_top_f")    # (0.160, 0.232, 0.378)
    uc_tr = lm_pt("uc_leg_top_r")    # (0.174, 0.352, 0.370)
    uc_el = lm_pt("uc_elbow")        # (0.168, 0.348, 0.228)
    uc_rt = lm_pt("uc_rear_top")     # (0.174, 0.562, 0.226)
    uc_rp = lm_pt("uc_rear_tip")     # (0.176, 0.548, 0.196)
    uc_bm = lm_pt("uc_bot_mid")      # (0.166, 0.405, 0.196)

    uc_v2 = [
        uc_tf,                                        # 0: leg top-front
        uc_tr,                                        # 1: leg top-rear
        (0.162, 0.238, 0.295),                        # 2: leg mid-front
        (0.174, 0.350, 0.296),                        # 3: leg mid-rear
        (0.158, 0.242, 0.226),                        # 4: leg bot-front
        uc_el,                                        # 5: inner elbow
        (0.160, 0.258, 0.198),                        # 6: bot-front chin tip
        (0.168, 0.350, 0.196),                        # 7: bot elbow
        (0.170, 0.445, 0.228),                        # 8: floor edge mid
        uc_rt,                                        # 9: floor edge rear top
        uc_bm,                                        # 10: bot sill mid
        uc_rp,                                        # 11: sharp slanted rear wedge tip!
        # Beveled inward front cheek wrapping toward Front_Inner_Fender!
        (0.116, 0.246, 0.376),                        # 12
        (0.118, 0.252, 0.295),                        # 13
        (0.118, 0.264, 0.226),                        # 14
    ]
    uc_q2 = [
        (0, 1, 3, 2), (2, 3, 5, 4),
        (4, 5, 7, 6), (5, 8, 10, 7), (8, 9, 11, 10),
        (12, 0, 2, 13), (13, 2, 4, 14),
    ]
    uc_c2 = {
        (0, 1): 0.90, (1, 3): 0.92, (3, 5): 0.92, (5, 8): 0.92, (8, 9): 0.92,
        (9, 11): 0.95, (11, 10): 0.92, (10, 7): 0.92, (7, 6): 0.92,
        (6, 4): 0.90, (4, 2): 0.85, (2, 0): 0.85,
        (12, 0): 0.90, (12, 13): 0.88, (13, 14): 0.88, (14, 4): 0.90,
    }
    build_panel_cage(
        "Front_Lower_UnderCowl", uc_v2, uc_q2, uc_c2, "Paint_MatteWhite",
        mirror=True, subsurf=2, solidify=0.0038, bevel=0.0012,
        outward_ref=(0.90, 0.35, 0.0),
    )

    # ================================================================ 5. CONTINUOUS Piano_Black Center Shield + V-Mask
    vm_v2 = [
        (0.000, -0.102, 0.700), (0.024, -0.095, 0.706),
        (0.000, -0.032, 0.738), (0.056, -0.022, 0.744),
        (0.000,  0.068, 0.806), (0.072,  0.068, 0.798),
        (0.000,  0.182, 0.866), (0.078,  0.182, 0.860),
        (0.000,  0.296, 0.896), (0.068,  0.292, 0.892),
    ]
    vm_q2 = [(2 * r, 2 * r + 1, 2 * r + 3, 2 * r + 2) for r in range(4)]
    vm_c2 = {(0, 1): 0.90, (8, 9): 0.90, (1, 3): 0.85, (3, 5): 0.85, (5, 7): 0.85, (7, 9): 0.85}
    build_panel_cage(
        "Front_Center_Shield", vm_v2, vm_q2, vm_c2, "Piano_Black",
        mirror=True, subsurf=2, solidify=0.0042, bevel=0.0010,
        outward_ref=(0.15, 0.78, 0.60),
    )

    vb_v = [
        (0.000, -0.100, 0.710), (0.048, -0.066, 0.722), (0.112, -0.014, 0.732), (0.166, 0.036, 0.726),
        (0.000, -0.110, 0.688), (0.048, -0.076, 0.696), (0.108, -0.024, 0.704), (0.160, 0.022, 0.706),
        (0.000, -0.116, 0.646), (0.016, -0.110, 0.648),
        (0.016, -0.096, 0.689),
    ]
    vb_q = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (4, 10, 9, 8)]
    vb_c = {
        (0, 1): 0.85, (1, 2): 0.85, (2, 3): 0.85,
        (4, 5): 0.90, (5, 6): 0.90, (6, 7): 0.90,
        (3, 7): 0.95, (8, 9): 0.92, (9, 10): 0.90,
    }
    build_panel_cage(
        "Front_V_Mask", vb_v, vb_q, vb_c, "Piano_Black",
        mirror=True, subsurf=2, solidify=0.0045, bevel=0.0010,
        outward_ref=(0.25, 0.92, 0.25),
    )

    # ================================================================ 6. Full Inner Splash Fender & Fairing Liner
    fif_v = [
        (0.000, 0.195, 0.610), (0.145, 0.185, 0.610),
        (0.000, 0.238, 0.460), (0.145, 0.226, 0.460),
        (0.000, 0.285, 0.310), (0.142, 0.275, 0.310),
        (0.000, 0.335, 0.210), (0.132, 0.325, 0.215),
    ]
    fif_q = [(2 * r, 2 * r + 1, 2 * r + 3, 2 * r + 2) for r in range(3)]
    build_panel_cage(
        "Front_Inner_Fender", fif_v, fif_q, {(0, 1): 0.8, (6, 7): 0.8}, "Plastic_MatteBlack",
        mirror=True, subsurf=1, solidify=0.0045, bevel=0.0,
        outward_ref=(0.15, 0.95, -0.25),
    )

    fl_v = [
        (0.000, 0.025, 0.635), (0.156, 0.045, 0.635),
        (0.000, 0.135, 0.775), (0.160, 0.175, 0.775),
        (0.000, 0.275, 0.855), (0.155, 0.315, 0.855),
        (0.158, 0.285, 0.595), (0.155, 0.330, 0.780),
    ]
    fl_q = [(0, 1, 3, 2), (2, 3, 5, 4), (1, 6, 7, 3)]
    build_panel_cage(
        "Front_Fairing_Liner", fl_v, fl_q, {(0, 1): 0.8, (4, 5): 0.8}, "Exhaust_Bore",
        mirror=True, subsurf=1, solidify=0.0035, bevel=0.0,
        outward_ref=(0.45, 0.75, 0.45),
    )

    bm_pl = bmesh.new()
    add_box(bm_pl, B(0.0, 0.036, 0.822), (0.044, 0.058, 0.030), (34, 0, 0), bev=0.004)
    add_box(bm_pl, B(0.0, 0.004, 0.848), (0.236, 0.010, 0.096), (48, 0, 0), bev=0.003)
    new_obj("Plate_Bracket_F", bm_pl, "Plastic_MatteBlack", sharp_angle=32.0)
