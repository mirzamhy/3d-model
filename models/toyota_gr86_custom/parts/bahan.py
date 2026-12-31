"""Calibrated AgX PBR material library for Toyota GR86 (ZN8) Custom Widebody.

Supports body color presets via common.STATE['WARNA']:
  - 'gunmetal' (default) : Pavement / Stealth Gunmetal Metallic (Video 1 & 2 fusion)
  - 'merah'              : Track bRed / Ignition Red Metallic (Video 3)
  - 'hitam'              : Obsidian Stealth Black Metallic (Video 1)
  - 'putih'              : Halo Pearl White (Video 4)
"""
from . import common
from .common import make_mat as mm

BODY_PRESETS = {
    "gunmetal": dict(col=(58, 63, 72), rough=0.17, metal=0.72, coat=1.0, coat_rough=0.025),
    "merah":    dict(col=(192, 18, 24), rough=0.16, metal=0.22, coat=1.0, coat_rough=0.022),
    "hitam":    dict(col=(18, 20, 24), rough=0.15, metal=0.62, coat=1.0, coat_rough=0.024),
    "putih":    dict(col=(230, 232, 236), rough=0.18, metal=0.08, coat=1.0, coat_rough=0.025),
}


def siapkan():
    preset = BODY_PRESETS.get(common.STATE.get("WARNA", "gunmetal"), BODY_PRESETS["gunmetal"])

    # Exterior painted body & trims
    mm("Cat", **preset)
    mm("Cat_Hitam", (12, 13, 16), rough=0.10, metal=0.15, coat=1.0, coat_rough=0.025)
    mm("Carbon", (38, 40, 44), rough=0.22, metal=0.08, coat=1.0, coat_rough=0.038, ior=1.50,
       img="carbon_d.png", rough_img="carbon_r.png", nrm="carbon_n.png", nrm_str=0.85)
    mm("Plastik", (22, 24, 27), rough=0.58)
    mm("Plastik_Halus", (18, 20, 23), rough=0.32, coat=0.35, coat_rough=0.14)
    mm("Karet", (15, 16, 18), rough=0.74)
    mm("Gelap", (7, 8, 9), rough=0.88)
    mm("Kisi_Gril", (16, 17, 20), rough=0.40, metal=0.18)

    # Glass & multi-layer optics (single-layer Fresnel: low coat avoids milky white softbox glare!)
    mm("Kaca_Depan", (14, 18, 22), rough=0.018, coat=0.14, coat_rough=0.012, alpha=0.22, ior=1.48, twosided=True)
    mm("Kaca", (10, 12, 16), rough=0.018, coat=0.14, coat_rough=0.012, alpha=0.40, ior=1.48, twosided=True)
    mm("Frit", (7, 8, 9), rough=0.12, coat=0.85, coat_rough=0.02)
    mm("Cermin", (215, 220, 226), rough=0.015, metal=1.0)
    mm("Lensa_Bening", (24, 28, 34), rough=0.014, coat=0.10, coat_rough=0.010, alpha=0.11, ior=1.48, twosided=True)
    mm("Lensa_Asap", (18, 12, 14), rough=0.018, coat=0.12, coat_rough=0.012, alpha=0.30, ior=1.48, twosided=True)
    mm("Lensa_Merah", (150, 10, 16), rough=0.022, coat=0.15, coat_rough=0.014, alpha=0.28, ior=1.48, twosided=True)
    mm("Reflektor", (228, 232, 238), rough=0.14, metal=1.0)
    mm("Housing_Gelap", (14, 15, 18), rough=0.28, metal=0.25, coat=0.4, coat_rough=0.15)
    mm("DRL_Amber", (255, 162, 28), rough=0.14, coat=1.0, coat_rough=0.02, emit=6.5, emit_col=(255, 152, 18))
    mm("LED_Putih", (245, 248, 255), rough=0.12, coat=1.0, coat_rough=0.02, emit=5.5, emit_col=(235, 244, 255))
    mm("LED_Merah", (230, 14, 22), rough=0.14, coat=1.0, coat_rough=0.02, emit=5.0, emit_col=(255, 18, 24))
    mm("LED_F1", (240, 18, 22), rough=0.16, coat=1.0, coat_rough=0.02, emit=4.2, emit_col=(255, 22, 24))

    # Metals, hardware, brakes, wheels & exhaust
    mm("Krom", (230, 234, 240), rough=0.07, metal=1.0)
    mm("Krom_Gelap", (82, 86, 94), rough=0.16, metal=0.95)
    mm("Alumunium", (196, 200, 206), rough=0.24, metal=0.95)
    mm("Alumunium_Anodized", (34, 36, 40), rough=0.26, metal=0.88)
    mm("Baut_Hitam", (24, 26, 30), rough=0.28, metal=0.85)
    mm("Baut_Titanium", (182, 188, 198), rough=0.20, metal=0.95)
    mm("Baja_Rotor", (158, 162, 168), rough=0.34, metal=0.92)
    mm("Topi_Rotor", (42, 44, 50), rough=0.38, metal=0.82)
    mm("Kaliper_Merah", (216, 18, 24), rough=0.18, metal=0.18, coat=1.0, coat_rough=0.03)
    mm("Velg_Gunmetal", (64, 68, 76), rough=0.20, metal=0.88, coat=0.85, coat_rough=0.05)
    mm("Velg_Lip", (186, 192, 200), rough=0.10, metal=0.96, coat=0.9, coat_rough=0.03)
    mm("Velg_Barrel", (26, 28, 32), rough=0.32, metal=0.75)
    mm("Ban", (18, 19, 21), rough=0.66)
    mm("Ban_Huruf", (34, 36, 40), rough=0.58)
    mm("Knalpot_Baja", (160, 154, 146), rough=0.30, metal=0.95)
    mm("Knalpot_Titanium", (180, 185, 200), rough=0.14, metal=0.96, coat=0.45, coat_rough=0.06, img="burnt_ti_d.png")
    mm("Per_Coilover", (228, 32, 34), rough=0.28, metal=0.2, coat=0.7, coat_rough=0.06)
    mm("Tow_Strap", (215, 24, 28), rough=0.72)

    # Badges & license plate
    mm("GR_Merah", (212, 20, 28), rough=0.20, coat=1.0, coat_rough=0.03)
    mm("GR_Putih", (236, 238, 242), rough=0.22, coat=1.0, coat_rough=0.03)
    mm("Plat_Nomor", (238, 240, 242), rough=0.26, metal=0.12, coat=0.4, coat_rough=0.12, img="plate_gr86.png")

    # Interior cockpit materials
    mm("Dasbor", (28, 30, 34), rough=0.62, nrm="leather_n.png", nrm_str=0.45)
    mm("Alcantara", (24, 25, 28), rough=0.88, nrm="leather_n.png", nrm_str=0.65)
    mm("Kulit_Jok", (22, 23, 26), rough=0.46, nrm="leather_n.png", nrm_str=0.40)
    mm("Jahitan_Merah", (214, 24, 30), rough=0.65)
    mm("Rollcage", (196, 22, 28), rough=0.22, metal=0.45, coat=0.9, coat_rough=0.04)
    mm("Karpet", (15, 16, 18), rough=0.94)
    mm("Layar_Meter", (255, 255, 255), rough=0.14, coat=0.6, img="gauge_cluster.png", emit=1.6)
    mm("Layar_Tengah", (255, 255, 255), rough=0.14, coat=0.6, img="infotainment.png", emit=1.2)
    mm("Pedal_Alu", (192, 196, 202), rough=0.26, metal=0.95)
