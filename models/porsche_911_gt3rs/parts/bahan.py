"""Calibrated AgX PBR material library for Porsche 911 GT3 RS (992) Weissach Edition.

Default preset matches the reference video:
  - 'shark_blue' (default): Vivid Porsche Shark Blue solid-gloss clearcoat + Weissach carbon + Cobalt Blue brake calipers
  - 'putih'               : Ice Grey / Carrera White Metallic
  - 'hitam'               : Jet Black Metallic
  - 'merah'               : Guards Red
  - 'hijau'               : Lizard / Python Green
"""
from . import common
from .common import make_mat as mm

BODY_PRESETS = {
    "shark_blue": dict(col=(4, 92, 214), rough=0.14, metal=0.04, coat=1.0, coat_rough=0.018),
    "putih":      dict(col=(228, 232, 236), rough=0.16, metal=0.08, coat=1.0, coat_rough=0.022),
    "hitam":      dict(col=(14, 16, 20), rough=0.14, metal=0.58, coat=1.0, coat_rough=0.022),
    "merah":      dict(col=(196, 14, 20), rough=0.15, metal=0.08, coat=1.0, coat_rough=0.022),
    "hijau":      dict(col=(36, 168, 46), rough=0.15, metal=0.06, coat=1.0, coat_rough=0.022),
}


def siapkan():
    preset = BODY_PRESETS.get(common.STATE.get("WARNA", "shark_blue"), BODY_PRESETS["shark_blue"])

    # Exterior painted body & Weissach exposed carbon trims
    mm("Cat", **preset)
    mm("Cat_Hitam", (8, 9, 11), rough=0.12, metal=0.10, coat=0.95, coat_rough=0.026)
    mm("Carbon", (14, 15, 18), rough=0.22, metal=0.04, coat=0.95, coat_rough=0.036, ior=1.48,
       img="carbon_d.png", rough_img="carbon_r.png", nrm="carbon_n.png", nrm_str=0.48)
    mm("Carbon_Matte", (14, 15, 18), rough=0.50, metal=0.04, coat=0.14, coat_rough=0.30, ior=1.46,
       img="carbon_d.png", nrm="carbon_n.png", nrm_str=0.38)
    mm("Plastik", (22, 24, 28), rough=0.58)
    mm("Plastik_Aero", (24, 26, 30), rough=0.48, coat=0.12, coat_rough=0.32)
    mm("Plastik_Halus", (18, 20, 24), rough=0.28, coat=0.45, coat_rough=0.12)
    mm("Karet", (14, 15, 17), rough=0.76)
    mm("Gelap", (6, 7, 8), rough=0.90)
    mm("Kisi_Gril", (16, 17, 20), rough=0.42, metal=0.22)

    # Decals & Emblems
    mm("Decal_GT3RS", (14, 15, 18), rough=0.30, coat=0.45, coat_rough=0.12,
       img="gt3rs_side_decal.png", alpha_tex=True)
    mm("Crest_Porsche", (240, 240, 240), rough=0.18, metal=0.45, coat=1.0, coat_rough=0.025,
       img="porsche_crest.png", alpha_tex=True)
    mm("Plat_Nomor", (240, 240, 240), rough=0.26, metal=0.12, coat=0.40, coat_rough=0.12,
       img="plate_gt3rs.png")

    # Glass & multi-layer optics (single-layer automotive dielectric Fresnel — no milky double-coat softbox glare!)
    mm("Kaca_Depan", (10, 13, 16), rough=0.018, coat=0.14, coat_rough=0.015, alpha=0.36, ior=1.48, twosided=True)
    mm("Kaca", (8, 10, 13), rough=0.018, coat=0.14, coat_rough=0.015, alpha=0.72, ior=1.48, twosided=True)
    mm("Frit", (8, 9, 10), rough=0.14, coat=0.8, coat_rough=0.03)
    mm("Cermin", (215, 220, 226), rough=0.015, metal=1.0)
    mm("Lensa_Bening", (220, 226, 232), rough=0.020, coat=0.90, coat_rough=0.015, alpha=0.14, ior=1.48, twosided=True)
    mm("Lensa_Asap", (16, 16, 20), rough=0.024, coat=0.90, coat_rough=0.015, alpha=0.36, ior=1.48, twosided=True)
    mm("Lensa_Merah", (152, 12, 16), rough=0.03, coat=0.90, coat_rough=0.02, alpha=0.36, ior=1.48, twosided=True)
    mm("Reflektor_Merah", (168, 22, 18), rough=0.16, metal=0.15, coat=0.95, coat_rough=0.03)
    mm("Reflektor", (195, 200, 208), rough=0.18, metal=1.0)
    mm("Housing_Gelap", (9, 10, 12), rough=0.32, metal=0.18, coat=0.25, coat_rough=0.18)
    mm("LED_Putih", (245, 248, 255), rough=0.12, coat=1.0, coat_rough=0.02, emit=4.8, emit_col=(235, 244, 255))
    mm("LED_Lightbar", (236, 238, 242), rough=0.14, coat=1.0, coat_rough=0.02, emit=1.6, emit_col=(242, 242, 246))
    mm("LED_Merah", (232, 18, 22), rough=0.14, coat=1.0, coat_rough=0.02, emit=3.6, emit_col=(255, 24, 24))
    mm("LED_Amber", (245, 110, 18), rough=0.16, coat=1.0, coat_rough=0.03, emit=1.8, emit_col=(255, 108, 16))

    # Metals, hardware, brakes, center-lock wheels & center twin exhaust
    mm("Krom", (228, 232, 238), rough=0.08, metal=1.0)
    mm("Krom_Gelap", (74, 78, 86), rough=0.18, metal=0.95)
    mm("Silver_Strake", (212, 216, 222), rough=0.18, metal=0.92, coat=0.5, coat_rough=0.06)
    mm("Alumunium", (192, 196, 202), rough=0.24, metal=0.95)
    mm("Alumunium_Anodized", (32, 34, 38), rough=0.26, metal=0.88)
    mm("Baut_Hitam", (20, 22, 26), rough=0.28, metal=0.85)
    mm("Baut_Titanium", (176, 182, 192), rough=0.20, metal=0.95)
    mm("Baja_Rotor", (108, 112, 120), rough=0.36, metal=0.88)
    mm("Topi_Rotor", (28, 30, 34), rough=0.38, metal=0.80)
    # Iconic Cobalt Blue massive brake calipers matching 01_side_crop.png & 02_front34_crop.png!
    mm("Kaliper_Biru", (8, 34, 220), rough=0.16, metal=0.20, coat=1.0, coat_rough=0.024)
    mm("Kaliper_Huruf", (242, 245, 250), rough=0.22, coat=0.8, coat_rough=0.04)
    # Satin-Gloss Black forged 992 GT3 RS center-lock wheels!
    mm("Velg_Hitam", (16, 17, 20), rough=0.20, metal=0.72, coat=0.85, coat_rough=0.05)
    mm("Velg_Lip", (22, 24, 28), rough=0.16, metal=0.82, coat=0.95, coat_rough=0.03)
    mm("Velg_Barrel", (18, 19, 22), rough=0.34, metal=0.68)
    mm("CenterLock_Nut", (24, 26, 30), rough=0.24, metal=0.88, coat=0.5, coat_rough=0.08)
    mm("CenterLock_Ring", (178, 184, 194), rough=0.18, metal=0.95)
    mm("Ban", (18, 19, 21), rough=0.66)
    mm("Ban_Huruf", (34, 36, 40), rough=0.58)
    mm("Knalpot_Hitam", (24, 25, 28), rough=0.30, metal=0.86, coat=0.25, coat_rough=0.12)
    mm("Knalpot_Baja", (152, 146, 140), rough=0.32, metal=0.94)
    mm("Per_Coilover", (236, 192, 22), rough=0.26, metal=0.20, coat=0.75, coat_rough=0.06)

    # Interior LHD Weissach cockpit materials
    mm("Dasbor", (24, 26, 30), rough=0.64, nrm="leather_n.png", nrm_str=0.45)
    mm("Alcantara", (20, 21, 24), rough=0.88, nrm="leather_n.png", nrm_str=0.65)
    mm("Kulit_Jok", (22, 23, 26), rough=0.46, nrm="leather_n.png", nrm_str=0.40)
    mm("Aksen_Merah", (196, 26, 28), rough=0.58)
    mm("Aksen_Kuning", (242, 196, 22), rough=0.36, coat=0.5, coat_rough=0.08)
    mm("Rollcage", (26, 28, 32), rough=0.22, metal=0.18, coat=0.95, coat_rough=0.035,
       img="carbon_d.png", nrm="carbon_n.png", nrm_str=0.72)
    mm("Karpet", (14, 15, 17), rough=0.94)
    mm("Layar_Meter", (255, 255, 255), rough=0.14, coat=0.6, img="gauge_992.png", emit=1.4)
    mm("Layar_Tengah", (255, 255, 255), rough=0.14, coat=0.6, img="pcm_screen.png", emit=1.1)
    mm("Pedal_Alu", (196, 200, 206), rough=0.24, metal=0.95)
