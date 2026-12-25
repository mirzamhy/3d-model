import json
from pathlib import Path

HERE = Path(r"C:\Mirza Personal\3d-studio-lab\models\honda_vario_160")
p = HERE / "landmarks.json"
data = json.loads(p.read_text("utf-8"))

# Working coordinates: (x_abs right, s behind front axle, z up) in meters.
# Anchored primarily to click160_abs_2022 (rms=7.9px), click160_std_2022 (rms=10.5px), vario_abs_02 (rms=6.1px).
# Shared boundary keys are referenced directly across adjacent panel loops so seams stay watertight!
data["points"] = {
    # --- REAR BODY SPEAR (painted white arrow/boomerang) ---
    "rs_tip":       [0.184, 0.618, 0.612],  # sharp front arrow point
    "rs_low_mid":   [0.190, 0.800, 0.592],  # nearly flat lower edge center
    "rs_notch":     [0.188, 0.962, 0.562],  # bottom rear corner before steep climb
    "rs_arch_mid":  [0.166, 1.160, 0.675],  # rising lower edge above wheel arch (~36°)
    "rs_tail_bot":  [0.128, 1.355, 0.790],  # stops cleanly at taillight bottom corner
    "rs_tail_top":  [0.104, 1.438, 0.885],  # sharp upper tail tip beside grab rail
    "rs_seat_rear": [0.132, 1.295, 0.858],  # upper rim along pillion tail
    "rs_seat_mid":  [0.168, 0.985, 0.735],  # upper rim beside rider/pillion bolster
    "rs_seat_fwd":  [0.172, 0.712, 0.666],  # upper rim rising from front arrow tip
    # Origami ridge spine dividing bright upward chamfer vs lower flank
    "rs_ridge_fwd": [0.192, 0.728, 0.642],
    "rs_ridge_mid": [0.196, 0.975, 0.662],
    "rs_ridge_rear":[0.148, 1.325, 0.826],

    # --- LOWER DECK SIDE COWL (matte black rising diagonal cover) ---
    "ld_fwd_top":   [0.166, 0.382, 0.270],  # meets rear leg of white undercowl / floorboard corner
    "ld_fwd_bot":   [0.172, 0.380, 0.222],
    "ld_mid_bot":   [0.184, 0.635, 0.204],  # bottom sill behind white undercowl tip
    "ld_rear_lo":   [0.184, 0.855, 0.285],  # sweeps up toward chevron radiator lower corner
    "ld_rear_hi":   [0.192, 0.968, 0.502],  # peak diagonal shoulder below rear white spear!
    "ld_top_mid":   [0.186, 0.818, 0.435],  # upper edge bordering underseat apron
    "ld_top_fwd":   [0.174, 0.625, 0.305],  # dips cleanly along floorboard edge
    # Recessed scoop pocket (kept matte black per IDN vario_abs_01.jpg!)
    "ld_scoop_fwd": [0.186, 0.680, 0.325],
    "ld_scoop_top": [0.196, 0.870, 0.460],
    "ld_scoop_rear":[0.194, 0.935, 0.405],
    "ld_scoop_bot": [0.186, 0.745, 0.296],

    # --- UNDERSEAT APRON (matte black panel between floorboard & saddle) ---
    "ua_bot_fwd":   [0.158, 0.385, 0.258],
    "ua_bot_rear":  [0.166, 0.640, 0.262],
    "ua_top_fwd":   [0.152, 0.555, 0.625],  # under thick saddle front edge
    "ua_top_mid":   [0.168, 0.655, 0.632],
    "ua_v_center":  [0.172, 0.665, 0.525],  # sharp V-seam apex beneath rs_tip
    "ua_rear_hi":   [0.182, 0.935, 0.542],  # tucks under rs_low_mid/rs_notch!

    # --- FRONT UPPER WING (Layer 1 white cowl with upper DRL window) ---
    "fuw_nose":     [0.000, -0.095, 0.708], # sharp upper beak above continuous black V-mask
    "fuw_brow_mid": [0.105, -0.032, 0.738],
    "fuw_brow_out": [0.170,  0.085, 0.780],
    "fuw_ear":      [0.178,  0.348, 0.902], # sharp rear-top ear point across all 3 photos!
    "fuw_neck":     [0.088,  0.320, 0.892],
    "fuw_top_ctr":  [0.000,  0.205, 0.880],

    # --- FRONT SIDE WING (Layer 2 stealth blade — NO vent, NO chin wrap!) ---
    "fsw_rear_top": [0.194, 0.368, 0.808],  # sharp forward-tilted top-rear blade tip
    "fsw_rear_ear": [0.200, 0.400, 0.770],  # crisp rear bevel corner
    "fsw_bot_rear": [0.198, 0.305, 0.632],  # bottom rear corner above black knee guard
    "fsw_waist":    [0.192, 0.095, 0.576],  # lowest sharp waist angle
    "fsw_lamp_end": [0.165, 0.002, 0.648],  # stops cleanly at outer headlamp corner!
    "fsw_brow_mid": [0.184, 0.115, 0.712],  # upper front shoulder tucked under upper wing
    "fsw_ridge_f":  [0.188, 0.055, 0.665],
    "fsw_ridge_r":  [0.204, 0.330, 0.745],

    # --- FRONT KNEE GUARD (Layer 3 matte black pentagonal cover) ---
    "kg_top_fwd":   [0.186, 0.168, 0.575],
    "kg_top_rear":  [0.196, 0.368, 0.580],
    "kg_mid_bulge": [0.202, 0.392, 0.515],  # bold aggressive outward knee fold
    "kg_bot_rear":  [0.178, 0.355, 0.372],
    "kg_bot_fwd":   [0.166, 0.232, 0.378],

    # --- FRONT LOWER UNDERCOWL (L-shaped white wrap under knee guard -> floor edge) ---
    "uc_leg_top_f": [0.160, 0.232, 0.378],  # meets kg_bot_fwd
    "uc_leg_top_r": [0.174, 0.352, 0.370],  # meets kg_bot_rear
    "uc_bot_fwd":   [0.158, 0.232, 0.215],  # front lower chin corner behind wheel
    "uc_elbow":     [0.168, 0.348, 0.228],  # inner elbow joining horizontal floor edge
    "uc_rear_top":  [0.174, 0.562, 0.226],  # tapers back horizontally along floorboard!
    "uc_rear_tip":  [0.176, 0.548, 0.196],  # sharp slanted rear wedge tip!
    "uc_bot_mid":   [0.166, 0.405, 0.196],

    # --- CONTINUOUS PIANO BLACK V-MASK + HEADLAMP + UPPER DRL POD ---
    "vm_beak_bot":  [0.000, -0.112, 0.648],
    "vm_beak_top":  [0.000, -0.088, 0.700],
    "hl_in_bot":    [0.015, -0.105, 0.652],
    "hl_in_top":    [0.018, -0.088, 0.696],
    "hl_out_bot":   [0.156,  0.010, 0.656],
    "hl_out_top":   [0.158,  0.022, 0.704],
    "drl_in_bot":   [0.095,  0.045, 0.735],
    "drl_out_bot":  [0.158,  0.155, 0.780],
    "drl_out_top":  [0.168,  0.295, 0.872],
    "drl_in_top":   [0.118,  0.275, 0.865],

    # --- SADDLE SEAT PROFILE (thicker ~15cm front dipping to z=0.625) ---
    "seat_fwd_bot": [0.145, 0.555, 0.625],
    "seat_fwd_top": [0.000, 0.645, 0.745],
    "seat_rider":   [0.000, 0.790, 0.778],  # exact AHM SEAT_H=0.778m
    "seat_step":    [0.000, 0.900, 0.792],
    "seat_bolster": [0.000, 1.045, 0.848],
    "seat_pillion": [0.000, 1.240, 0.888],
    "seat_rear":    [0.000, 1.375, 0.896],
    "grab_tip":     [0.000, 1.445, 0.918],

    # --- HANDLEBAR BATOK (low & wide L-shaped white cheeks + black visor) ---
    "batok_ctr_bot":[0.000, 0.165, 0.905],
    "batok_ctr_top":[0.000, 0.235, 1.035],
    "batok_l_out":  [0.185, 0.280, 0.965],
    "batok_l_top":  [0.135, 0.255, 1.015],

    # --- MECHANICAL (shortened muffler s<=1.50, chevron radiator shroud) ---
    "muf_in":       [0.165, 1.120, 0.228],
    "muf_rear_bot": [0.190, 1.500, 0.365],
    "muf_rear_top": [0.190, 1.505, 0.440],
    "muf_mid_top":  [0.182, 1.275, 0.375],
    "rad_ft":       [0.155, 0.925, 0.382],
    "rad_rt":       [0.155, 1.045, 0.422],
    "rad_rb":       [0.155, 1.080, 0.245],
    "rad_fb":       [0.155, 0.965, 0.212],

    # --- FRONT LICENSE PLATE (approx center & corners) ---
    "plate_f_tl":   [0.112, -0.025, 0.875],
    "plate_f_tr":   [0.112,  0.032, 0.822],
}

data["curves"] = {
    "rear_spear": [
        "rs_tip", "rs_seat_fwd", "rs_seat_mid", "rs_seat_rear",
        "rs_tail_top", "rs_tail_bot", "rs_arch_mid", "rs_notch", "rs_low_mid",
    ],
    "lower_deck_cowl": [
        "ld_fwd_top", "ld_top_fwd", "ld_top_mid", "ld_rear_hi", "ld_rear_lo", "ld_mid_bot", "ld_fwd_bot",
    ],
    "front_side_wing": [
        "fsw_rear_top", "fsw_rear_ear", "fsw_bot_rear", "fsw_waist", "fsw_lamp_end", "fsw_brow_mid",
    ],
    "front_upper_wing": [
        "fuw_nose", "fuw_brow_mid", "fuw_brow_out", "fuw_ear", "fuw_neck", "fuw_top_ctr",
    ],
    "front_knee_guard": [
        "kg_top_fwd", "kg_top_rear", "kg_mid_bulge", "kg_bot_rear", "kg_bot_fwd",
    ],
    "front_lower_undercowl": [
        "uc_leg_top_f", "uc_leg_top_r", "uc_elbow", "uc_rear_top", "uc_rear_tip", "uc_bot_mid", "uc_bot_fwd",
    ],
    "headlamp_opening": [
        "hl_in_bot", "hl_out_bot", "hl_out_top", "hl_in_top",
    ],
    "drl_pod": [
        "drl_in_bot", "drl_out_bot", "drl_out_top", "drl_in_top",
    ],
    "seat_profile": [
        "seat_fwd_bot", "seat_fwd_top", "seat_rider", "seat_step", "seat_bolster", "seat_pillion", "seat_rear",
    ],
    "muffler": [
        "muf_in", "muf_mid_top", "muf_rear_top", "muf_rear_bot",
    ],
    "radiator": [
        "rad_ft", "rad_rt", "rad_rb", "rad_fb",
    ],
}

p.write_text(json.dumps(data, indent=2), encoding="utf-8")
print(f"Wrote {len(data['points'])} landmarks & {len(data['curves'])} curve loops to {p}")
