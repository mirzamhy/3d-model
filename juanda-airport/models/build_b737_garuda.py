import math
import os
import json
import struct
import subprocess
import tempfile
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

OUT_DIR = r"C:\Mirza Personal\3d-studio-lab\juanda-airport\models"
RENDER_DIR = os.path.join(OUT_DIR, "renders_b737")
LIVERIES_DIR = os.path.join(OUT_DIR, "liveries")
REF_LOGOS_DIR = r"C:\Mirza Personal\3d-studio-lab\juanda-airport\references\liveries"
GLB_PATH = os.path.join(OUT_DIR, "b737_garuda.glb")
os.makedirs(RENDER_DIR, exist_ok=True)
os.makedirs(LIVERIES_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# 1. Texture generation via system Python (Pillow + numpy) for razor-sharp
#    4K (4096x4096) Garuda "Nature's Wing" livery + 4K panel/rivet normal map
#    + 1K CFM56 nacelle stencil texture + 2K Lion Air & Citilink fleet sets
# ---------------------------------------------------------------------------
TEX_GEN_SCRIPT = r'''
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

tex_dir = sys.argv[1]
liveries_dir = sys.argv[2]
logos_dir = sys.argv[3]
os.makedirs(tex_dir, exist_ok=True)
os.makedirs(liveries_dir, exist_ok=True)

FONT_CANDIDATES_BOLD = [
    r"C:\Windows\Fonts\segoeuib.ttf",
    r"C:\Windows\Fonts\calibrib.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
]
FONT_CANDIDATES_BOLD_ITALIC = [
    r"C:\Windows\Fonts\segoeuiz.ttf",
    r"C:\Windows\Fonts\calibriz.ttf",
    r"C:\Windows\Fonts\Candaraz.ttf",
    r"C:\Windows\Fonts\georgiaz.ttf",
    r"C:\Windows\Fonts\arialbi.ttf",
]
FONT_CANDIDATES_REGULAR = [
    r"C:\Windows\Fonts\segoeui.ttf",
    r"C:\Windows\Fonts\calibri.ttf",
    r"C:\Windows\Fonts\arial.ttf",
]

def load_font(candidates, size):
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def load_logo_cropped(filename):
    path = os.path.join(logos_dir, filename)
    im = Image.open(path).convert("RGBA")
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    return im

def load_all_logos():
    return {
        "garuda_emb": load_logo_cropped("garuda_emblem_colored.png"),
        "garuda_wm": load_logo_cropped("garuda_wordmark_navy_italic.png"),
        "skyteam": load_logo_cropped("skyteam_roundel.png"),
        "lion_full": load_logo_cropped("lion_air_full.png"),
        "lion_emb_w": load_logo_cropped("lion_emblem_white.png"),
        "lion_emb_r": load_logo_cropped("lion_emblem_red.png"),
        "lion_txt_r": load_logo_cropped("lion_text_red.png"),
        "citilink": load_logo_cropped("citilink_logo.png"),
    }

LOGOS = load_all_logos()

# Shared exact UV world-space bounds (MUST match build_fuselage & build_tail!)
Y_MIN, Y_MAX = -20.60, 19.05  # 39.65 m
Z_MIN, Z_MAX = 1.25, 5.95     # 4.70 m
TY_MIN, TY_MAX = -20.60, -9.40  # 11.20 m
TZ_MIN, TZ_MAX = 4.25, 12.65    # 8.40 m


# ---------------------------------------------------------------------------
# Shared World-Space Garuda "Nature's Wing" 5-Feather Field
# Evaluated identically on BOTH tail fin & aft fuselage so feather curves
# match to the sub-pixel right across the dorsal fin fillet!
# ---------------------------------------------------------------------------
def eval_garuda_natures_wing(y_w, z_w, mask_mode="tail"):
    """
    Returns (rgb_float32, alpha_float32) in [0..255] / [0..1].
    Colors match authentic Garuda Indonesia "Nature's Wing" palette:
      Deep Abyss Navy #002561, Royal Marine #004E9A, Vivid Cerulean #0082C8,
      Ocean Turquoise #009DA8, Bright Aqua #2BC0CE
    """
    c_navy   = np.array([  0,  37,  97], dtype=np.float32)  # #002561
    c_royal  = np.array([  0,  78, 154], dtype=np.float32)  # #004E9A
    c_cerul  = np.array([  0, 130, 200], dtype=np.float32)  # #0082C8
    c_turq   = np.array([  0, 157, 168], dtype=np.float32)  # #009DA8
    c_aqua   = np.array([ 43, 192, 206], dtype=np.float32)  # #2BC0CE
    c_hl_lt  = np.array([150, 232, 244], dtype=np.float32)  # silky highlight sheen
    c_hl_bl  = np.array([ 72, 168, 228], dtype=np.float32)  # cerulean sheen

    # Distance aft from Y = -6.8 (0 forward, ~13.8 at APU tip)
    s = np.clip(-y_w - 6.8, -4.0, 16.0)
    zn = z_w - 1.50  # 0 at fuselage belly keel, 4.16 at crown, 11.05 at fin tip

    # Base vertical gradient from bright aqua/turq (low-fwd) up to deep navy (high-aft)
    grad_t = np.clip((zn - 1.8) / 8.8 + 0.024 * (s - 6.0), 0.0, 1.0)
    base = c_turq * (1.0 - grad_t[..., None]) + c_navy * grad_t[..., None]
    out = base.copy()

    # 5 iconic overlapping sweeping curved "Nature's Wing" feather blades!
    # Sweeping gracefully concave-up from horizontal-ish lower aft fuselage fanning
    # diagonally up & aft across the dorsal fin and rudder trailing edge (matching 06_Garuda_B738.jpg!).
    # (z_anchor, lin_y, quad_y, bow_amp, half_w, col_inner, col_outer, hl_col, hl_amp)
    feathers = [
        # Feather 5 (bottom-most: luminous bright aqua sweeping lower belly -> lower rudder)
        (0.10, 0.16, 0.024, 0.42, 0.92, c_aqua,  c_turq,  c_hl_lt, 0.44),
        # Feather 4 (ocean turquoise sweeping across dorsal root -> lower-mid rudder)
        (1.05, 0.24, 0.032, 0.48, 0.98, c_turq,  c_aqua,  c_hl_lt, 0.48),
        # Feather 3 (vivid cerulean arching boldly across mid-fin!)
        (2.20, 0.34, 0.041, 0.54, 1.12, c_cerul, c_turq,  c_hl_bl, 0.52),
        # Feather 2 (royal marine soaring gracefully toward upper trailing edge!)
        (3.60, 0.46, 0.048, 0.50, 1.32, c_royal, c_cerul, c_hl_bl, 0.48),
        # Feather 1 (deep abyss navy crowning upper fin & tip!)
        (5.30, 0.60, 0.055, 0.38, 1.75, c_navy,  c_royal, c_hl_bl, 0.36),
    ]

    s_pos = np.maximum(s, 0.0)
    for idx, (za, sl1, sl2, bamp, hw, ci, co, hc, hamp) in enumerate(feathers):
        # Sweeping concave-up feather spine in world (y, z)
        zc = za + sl1 * s_pos + sl2 * (s_pos ** 1.76) + bamp * np.sin(np.clip((s_pos - 1.5 - idx * 0.6) * 0.34, -1.2, 2.2))
        d = zn - zc
        edge_w = 0.068 if mask_mode == "tail" else 0.056
        top_edge = np.clip((hw - d) / edge_w, 0.0, 1.0)
        bot_edge = np.clip((d + hw * 1.18) / (edge_w * 1.45), 0.0, 1.0)
        f_mask = top_edge * bot_edge

        t_blade = np.clip((d + hw) / (2.0 * hw), 0.0, 1.0)
        f_col = ci * (1.0 - t_blade[..., None] * 0.58) + co * (t_blade[..., None] * 0.58)

        # Silky luminous translucent-feel glass-wing feather highlight arc
        hl = np.exp(-((d - hw * 0.88) / 0.14) ** 2) * hamp
        hl += np.exp(-((d - hw * 0.42) / 0.32) ** 2) * (hamp * 0.30)
        f_col = np.clip(f_col + (hc - f_col) * hl[..., None], 0.0, 255.0)
        out = out * (1.0 - f_mask[..., None] * 0.94) + f_col * (f_mask[..., None] * 0.94)

    # Silky narrow iridescent vein highlights curving along feather boundaries
    for va, vsl1, vsl2, vbamp, vw, vamp in [
        (0.88, 0.22, 0.030, 0.46, 0.10, 0.54),
        (2.02, 0.33, 0.039, 0.52, 0.11, 0.58),
        (3.40, 0.45, 0.046, 0.48, 0.13, 0.52),
        (5.05, 0.58, 0.053, 0.36, 0.13, 0.40),
    ]:
        z_v = va + vsl1 * s_pos + vsl2 * (s_pos ** 1.75) + vbamp * np.sin(np.clip((s_pos - 2.0) * 0.34, -1.2, 2.2))
        v_hl = np.exp(-((zn - z_v) / vw) ** 2) * vamp
        v_hl *= np.clip(1.0 - (zn - 9.4) / 2.6, 0.20, 1.0)
        out = np.clip(out + (c_hl_lt - out) * v_hl[..., None], 0.0, 255.0)

    if mask_mode == "tail":
        top_dark = np.clip((z_w - 9.0) / 3.2, 0.0, 1.0) * 0.42
        out = out * (1.0 - top_dark[..., None]) + c_navy * top_dark[..., None]
        alpha = np.ones_like(y_w, dtype=np.float32)
        return out, alpha

    else:
        # Seamless curved aft-fuselage wrap (NO rectangular dorsal box smudge!)
        # Curves cleanly under rear cabin windows (Y=-10.5, Z=3.86) & L2/R2 door (Y=-11.88, Z=3.02),
        # then sweeps gracefully UP behind L2/R2 door to kiss the dorsal fin root smoothly!
        z_wrap_top = 1.58 + 0.24 * np.maximum(-y_w - 7.0, 0.0) + 0.062 * (np.maximum(-y_w - 10.6, 0.0) ** 2)
        m_top = np.clip((z_wrap_top - z_w) / 0.052, 0.0, 1.0) * np.clip((-7.0 - y_w) / 0.45, 0.0, 1.0)

        # Crisp curved lower/aft contour termination returning cleanly to pearlescent white APU cone!
        y_aft_cut = -15.4 - 3.35 * np.power(np.clip((z_w - 2.65) / 2.35, 0.0, 1.0), 0.72)
        m_aft = np.clip((y_w - y_aft_cut) / 0.14, 0.0, 1.0)

        alpha = m_top * m_aft

        # Extra crisp thin bright-aqua leading highlight tracing the curved forward edge
        edge_band = np.exp(-((z_w - (z_wrap_top - 0.055)) / 0.085) ** 2) * m_aft * np.clip((-7.6 - y_w) / 1.2, 0.0, 1.0)
        out = np.clip(out + (c_aqua - out) * (edge_band[..., None] * 0.55), 0.0, 255.0)
        return out, alpha


# ---------------------------------------------------------------------------
# Shared Fuselage Details Helper (Doors, Exits, 32 Windows, Flag, Reg)
# Works identically for 4K Garuda and 2K Lion Air / Citilink clones!
# ---------------------------------------------------------------------------
def draw_cabin_details(img, orm_img, fw, half_h, right_side, reg_text, reg_color=(0, 37, 97, 255),
                       reg_y_range=(-11.35, -9.95), reg_z_range=(4.24, 4.52),
                       include_skyteam=False, include_boeing=True, boeing_color=(45, 62, 88, 225)):
    def y_to_x(y):
        u = (y - Y_MIN) / (Y_MAX - Y_MIN)
        if not right_side:
            u = 1.0 - u
        return u * fw

    def z_to_py(z):
        vh = (z - Z_MIN) / (Z_MAX - Z_MIN)
        return (1.0 - vh) * half_h

    def paste_world_scaled(overlay_img, y_start, y_end, z_bot, z_top):
        x0 = y_to_x(y_start)
        x1 = y_to_x(y_end)
        xl, xr = int(round(min(x0, x1))), int(round(max(x0, x1)))
        yt, yb = int(round(z_to_py(z_top))), int(round(z_to_py(z_bot)))
        tw, th = max(xr - xl, 1), max(yb - yt, 1)
        resized = overlay_img.resize((tw, th), Image.Resampling.LANCZOS)
        img.paste(resized, (xl, yt), resized)

    draw = ImageDraw.Draw(img, "RGBA")
    sx_px = fw / (Y_MAX - Y_MIN)        # 4K: 103.30 px/m, 2K: 51.65 px/m
    sy_px = half_h / (Z_MAX - Z_MIN)    # 4K: 435.74 px/m, 2K: 217.87 px/m
    scale_f = fw / 2048.0               # 2.0 for 4K, 1.0 for 2K

    orm_draw = ImageDraw.Draw(orm_img, "RGB") if orm_img is not None else None
    os_f = (orm_img.size[0] / float(fw)) if orm_img is not None else 1.0

    # Subtle fuselage crown longitudinal seam
    seam_y = z_to_py(4.82)
    draw.line([(0, seam_y), (fw, seam_y)], fill=(182, 190, 200, 48), width=max(1, int(scale_f)))

    # ---- Passenger Doors L1/R1 & L2/R2 ----
    def draw_door(y_center, dw=0.84, dh=1.80, z_bot=2.92):
        x0, x1 = y_to_x(y_center - dw * 0.5), y_to_x(y_center + dw * 0.5)
        xl, xr = min(x0, x1), max(x0, x1)
        yt, yb = z_to_py(z_bot + dh), z_to_py(z_bot)
        r = int(min(xr - xl, yb - yt) * 0.22)
        w_line = max(2, int(round(2.5 * scale_f)))
        draw.rounded_rectangle([xl, yt, xr, yb], radius=r, outline=(66, 76, 88, 220), width=w_line)
        draw.rounded_rectangle([xl + w_line, yt + w_line, xr - w_line, yb - w_line],
                               radius=max(r - w_line, 2), outline=(230, 236, 242, 125), width=max(1, int(scale_f)))
        if orm_draw:
            orm_draw.rounded_rectangle([xl*os_f, yt*os_f, xr*os_f, yb*os_f],
                                       radius=max(2, int(r*os_f)), outline=(196, 108, 10), width=max(2, int(2*scale_f*os_f)))
        # Door viewing window
        wx0, wx1 = xl + (xr - xl) * 0.34, xl + (xr - xl) * 0.66
        wy0, wy1 = yt + (yb - yt) * 0.23, yt + (yb - yt) * 0.42
        draw.rounded_rectangle([wx0, wy0, wx1, wy1], radius=max(4, int(5 * scale_f)),
                               fill=(12, 24, 38, 255), outline=(126, 138, 152, 255), width=max(2, int(2 * scale_f)))
        if orm_draw:
            orm_draw.rounded_rectangle([wx0*os_f, wy0*os_f, wx1*os_f, wy1*os_f],
                                       radius=max(3, int(4*scale_f*os_f)), fill=(242, 12, 12))
        # Door handle recess + crisp red arrow
        hx = xl + (xr - xl) * (0.76 if right_side else 0.24)
        hy = yt + (yb - yt) * 0.54
        draw.rounded_rectangle([hx - 6*scale_f, hy - 4*scale_f, hx + 6*scale_f, hy + 4*scale_f],
                               radius=max(2, int(2*scale_f)), fill=(92, 102, 114, 225))
        draw.rectangle([xl + (xr-xl)*0.22, yt + (yb-yt)*0.11, xl + (xr-xl)*0.78, yt + (yb-yt)*0.128],
                       fill=(192, 30, 36, 200))
        # Door corner latch dot marks
        for fx in (0.14, 0.86):
            draw.ellipse([xl+(xr-xl)*fx-2*scale_f, yb-(yb-yt)*0.08-2*scale_f,
                          xl+(xr-xl)*fx+2*scale_f, yb-(yb-yt)*0.08+2*scale_f], fill=(100, 110, 120, 165))

    draw_door(12.60, dw=0.84, dh=1.80, z_bot=2.92)   # L1 / R1
    draw_door(-11.88, dw=0.82, dh=1.76, z_bot=3.02)  # L2 / R2

    # ---- Overwing Emergency Exits + Crisp Red Arrows & EXIT markers ----
    for y_ex in [1.85, 0.72]:
        x0, x1 = y_to_x(y_ex - 0.30), y_to_x(y_ex + 0.30)
        xl, xr = min(x0, x1), max(x0, x1)
        yt, yb = z_to_py(4.32), z_to_py(3.38)
        draw.rounded_rectangle([xl, yt, xr, yb], radius=max(4, int(6*scale_f)),
                               outline=(76, 86, 100, 225), width=max(2, int(2*scale_f)))
        # Red frame stripe & top arrow
        draw.line([(xl + 4*scale_f, yt + 3*scale_f), (xr - 4*scale_f, yt + 3*scale_f)],
                  fill=(206, 28, 34, 220), width=max(2, int(2.5*scale_f)))
        cx_e = 0.5 * (xl + xr)
        ay0 = yt - 10 * scale_f
        draw.polygon([(cx_e, yt - 2*scale_f), (cx_e - 6*scale_f, ay0), (cx_e + 6*scale_f, ay0)],
                     fill=(206, 28, 34, 230))
        # Tiny bottom exit arrow mark
        draw.line([(xl + 5*scale_f, yb - 4*scale_f), (xr - 5*scale_f, yb - 4*scale_f)],
                  fill=(206, 28, 34, 175), width=max(1, int(1.6*scale_f)))

    # ---- Cargo Doors on Starboard (+X) Lower Belly ----
    if right_side:
        for yc, cw, zb, zt in [(8.0, 1.32, 1.85, 2.75), (-5.2, 1.16, 1.98, 2.82)]:
            xl, xr = y_to_x(yc - cw * 0.5), y_to_x(yc + cw * 0.5)
            yt, yb = z_to_py(zt), z_to_py(zb)
            draw.rounded_rectangle([xl, yt, xr, yb], radius=max(6, int(9*scale_f)),
                                   outline=(98, 108, 120, 185), width=max(2, int(2*scale_f)))
            # Tiny cargo latch handle
            hx = 0.5 * (xl + xr)
            hy = yb - 0.14 * (yb - yt)
            draw.rectangle([hx - 5*scale_f, hy - 3*scale_f, hx + 5*scale_f, hy + 3*scale_f],
                           fill=(110, 118, 128, 180))

    # ---- Pitot / Static Port Warning Stencils below Cockpit ----
    for py_s, pz_s in [(14.35, 3.05), (13.65, 2.80)]:
        px_c = y_to_x(py_s)
        py_c = z_to_py(pz_s)
        rx_s = 0.11 * sx_px
        ry_s = 0.045 * sy_px
        draw.rectangle([px_c - rx_s, py_c - ry_s, px_c + rx_s, py_c + ry_s],
                       outline=(198, 32, 38, 195), width=max(1, int(1.5*scale_f)))
        draw.ellipse([px_c - 2*scale_f, py_c - 3*scale_f, px_c + 2*scale_f, py_c + 3*scale_f],
                     fill=(88, 96, 108, 210))

    # ---- 32 Crisp Double-Bezel Oval Passenger Cabin Windows ----
    win_ys = []
    for k in range(13):
        win_ys.append(11.35 - k * 0.65)
    win_ys.append(2.85)
    win_ys.append(1.85)
    win_ys.append(0.72)
    for k in range(16):
        win_ys.append(-0.32 - k * 0.68)

    rx_p = 0.136 * sx_px
    ry_p = 0.192 * sy_px
    for idx, wy in enumerate(win_ys):
        cx = y_to_x(wy)
        cy = z_to_py(3.86)
        # Outer machined aluminum bezel ring + thin dark gasket recess
        draw.ellipse([cx - rx_p - 2.0*scale_f, cy - ry_p - 3.6*scale_f,
                      cx + rx_p + 2.0*scale_f, cy + ry_p + 3.6*scale_f],
                     fill=(172, 180, 190, 235), outline=(102, 112, 124, 215), width=max(1, int(scale_f)))
        draw.ellipse([cx - rx_p - 0.8*scale_f, cy - ry_p - 1.5*scale_f,
                      cx + rx_p + 0.8*scale_f, cy + ry_p + 1.5*scale_f],
                     fill=(68, 76, 88, 245))
        # Dark tinted glass interior + natural cabin shade variation
        if idx in (4, 10, 19, 24, 29):
            # Drawn off-white window shade (full/half)
            draw.ellipse([cx - rx_p, cy - ry_p, cx + rx_p, cy + ry_p], fill=(14, 28, 44, 255))
            frac = 0.72 if (idx % 2 == 0) else 0.45
            shade_canvas = Image.new("RGBA", (int(rx_p*2)+6, int(ry_p*2)+6), (0, 0, 0, 0))
            sd = ImageDraw.Draw(shade_canvas, "RGBA")
            sw_c, sh_c = shade_canvas.size
            sd.ellipse([3, 3, sw_c-3, sh_c-3], fill=(182, 188, 196, 255))
            sd.rectangle([0, int(3 + (sh_c-6)*frac), sw_c, sh_c], fill=(0, 0, 0, 0))
            # Re-clip cleanly to oval
            mask_ov = Image.new("L", (sw_c, sh_c), 0)
            ImageDraw.Draw(mask_ov).ellipse([3, 3, sw_c-3, sh_c-3], fill=255)
            shade_alpha = shade_canvas.split()[3]
            import PIL.ImageChops as ImageChops
            shade_canvas.putalpha(ImageChops.multiply(shade_alpha, mask_ov))
            img.paste(shade_canvas, (int(round(cx - sw_c*0.5)), int(round(cy - sh_c*0.5))), shade_canvas)
        elif idx % 5 == 1:
            draw.ellipse([cx - rx_p, cy - ry_p, cx + rx_p, cy + ry_p], fill=(22, 32, 46, 255))
            draw.ellipse([cx - rx_p*0.60, cy - ry_p*0.18, cx + rx_p*0.60, cy + ry_p*0.82],
                         fill=(78, 62, 44, 120))
        else:
            draw.ellipse([cx - rx_p, cy - ry_p, cx + rx_p, cy + ry_p], fill=(10, 22, 36, 255))
        # Crisp sky specular glint along upper pane
        draw.ellipse([cx - rx_p*0.56, cy - ry_p*0.72, cx + rx_p*0.42, cy - ry_p*0.26],
                     fill=(182, 214, 238, 86))
        if orm_draw:
            orm_draw.ellipse([(cx - rx_p)*os_f, (cy - ry_p)*os_f, (cx + rx_p)*os_f, (cy + ry_p)*os_f],
                             fill=(246, 10, 14))

    # ---- Indonesian Merah-Putih Flag (3:2 exact ratio!) behind L1/R1 ----
    fy_center = 11.78
    f_hw = 0.21  # width 0.42 m, height 0.28 m => 3:2 exact!
    fx0, fx1 = y_to_x(fy_center - f_hw), y_to_x(fy_center + f_hw)
    fxl, fxr = min(fx0, fx1), max(fx0, fx1)
    fyt, fyb = z_to_py(4.42), z_to_py(4.14)
    fym = 0.5 * (fyt + fyb)
    draw.rectangle([fxl, fyt, fxr, fym], fill=(206, 17, 38, 255))
    draw.rectangle([fxl, fym, fxr, fyb], fill=(252, 252, 252, 255))
    draw.rectangle([fxl, fyt, fxr, fyb], outline=(76, 84, 96, 215), width=max(1, int(1.8*scale_f)))

    # ---- SkyTeam Roundel Badge near L1/R1 Door (world circular 0.30m dia!) ----
    if include_skyteam:
        badge = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
        bd = ImageDraw.Draw(badge, "RGBA")
        # Glossy silver/white medallion with crisp SkyTeam navy ring
        bd.ellipse([10, 10, 502, 502], fill=(246, 249, 253, 255), outline=(26, 52, 118, 255), width=26)
        bd.ellipse([38, 38, 474, 474], outline=(168, 184, 208, 220), width=6)
        st = LOGOS["skyteam"]
        st_w = 356
        st_h = int(round(st_w * st.height / st.width))
        st_r = st.resize((st_w, st_h), Image.Resampling.LANCZOS)
        badge.paste(st_r, ((512 - st_w) // 2, (512 - st_h) // 2), st_r)
        paste_world_scaled(badge, 11.60, 11.90, 3.22, 3.52)

    # ---- Crisp Aircraft Registration (e.g. PK-GNI, PK-LKP, PK-GQL) ----
    if reg_text:
        ry0, ry1 = reg_y_range
        rz0, rz1 = reg_z_range
        cw_px = int(round(abs(ry1 - ry0) * 420))
        ch_px = int(round(abs(rz1 - rz0) * 420))
        rc = Image.new("RGBA", (max(cw_px, 400), max(ch_px, 100)), (0, 0, 0, 0))
        rd = ImageDraw.Draw(rc, "RGBA")
        f_reg = load_font(FONT_CANDIDATES_BOLD, int(rc.height * 0.78))
        rb = rd.textbbox((0, 0), reg_text, font=f_reg)
        rw_p, rh_p = rb[2] - rb[0], rb[3] - rb[1]
        rd.text(((rc.width - rw_p) // 2, (rc.height - rh_p) // 2 - rb[1]), reg_text, font=f_reg, fill=reg_color)
        if right_side:
            paste_world_scaled(rc, ry0, ry1, rz0, rz1)
        else:
            paste_world_scaled(rc, ry1, ry0, rz0, rz1)

    # ---- Subtle "BOEING 737-800" type stencil forward of L1/R1 door ----
    if include_boeing:
        bc = Image.new("RGBA", (620, 96), (0, 0, 0, 0))
        bdr = ImageDraw.Draw(bc, "RGBA")
        f_b = load_font(FONT_CANDIDATES_BOLD, 56)
        txt = "BOEING 737-800"
        bb = bdr.textbbox((0, 0), txt, font=f_b)
        bdr.text(((620 - (bb[2]-bb[0])) // 2, (96 - (bb[3]-bb[1])) // 2 - bb[1]), txt, font=f_b, fill=boeing_color)
        if right_side:
            paste_world_scaled(bc, 13.18, 14.08, 3.30, 3.44)
        else:
            paste_world_scaled(bc, 14.08, 13.18, 3.30, 3.44)

    return y_to_x, z_to_py, paste_world_scaled


# ---------------------------------------------------------------------------
# A. GARUDA 4K (4096x4096) FUSELAGE BC + 4K NORMAL MAP + 2K ORM
# ---------------------------------------------------------------------------
FW, FH = 4096, 4096
HALF_H = FH // 2
ORM_FW, ORM_FH = 2048, 2048
ORM_HALF_H = ORM_FH // 2

def make_garuda_fuselage_half(right_side=True):
    yy, xx = np.mgrid[0:HALF_H, 0:FW].astype(np.float32)
    u = xx / float(FW)
    y_world = (Y_MIN + u * (Y_MAX - Y_MIN)) if right_side else (Y_MAX - u * (Y_MAX - Y_MIN))
    z_world = Z_MAX - (yy / float(HALF_H)) * (Z_MAX - Z_MIN)

    # Pure glossy pearlescent white body (#F8FAFC) — NO heavy dark grey belly stripe!
    pearly = np.array([248, 250, 252], dtype=np.float32)
    rgb = np.broadcast_to(pearly, (HALF_H, FW, 3)).copy()

    # Subtle curved belly keel soft shading so fuselage volume reads silky-clean
    belly_soft = np.clip((2.05 - z_world) / 0.85, 0.0, 1.0) * 0.045
    rgb *= (1.0 - belly_soft[..., None])

    # Seamless Nature's Wing aft-fuselage feather wrap!
    nw_rgb, nw_alpha = eval_garuda_natures_wing(y_world, z_world, mask_mode="fuselage")
    rgb = rgb * (1.0 - nw_alpha[..., None] * 0.98) + nw_rgb * (nw_alpha[..., None] * 0.98)

    # Ultra-delicate circumferential barrel skin panel lines
    for py_m in [-17.5, -15.0, -12.5, -10.0, -7.5, -5.0, -2.5, 0.0, 2.5, 5.0, 7.5, 10.0, 12.5, 15.0, 17.0]:
        lm = np.clip((0.011 - np.abs(y_world - py_m)) * 120.0, 0.0, 1.0) * 0.026
        rgb *= (1.0 - lm[..., None])

    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode="RGB")
    del rgb, nw_rgb

    # 2K half ORM (for compact GLB!)
    oy, ox = np.mgrid[0:ORM_HALF_H, 0:ORM_FW].astype(np.float32)
    ou = ox / float(ORM_FW)
    oy_w = (Y_MIN + ou * (Y_MAX - Y_MIN)) if right_side else (Y_MAX - ou * (Y_MAX - Y_MIN))
    oz_w = Z_MAX - (oy / float(ORM_HALF_H)) * (Z_MAX - Z_MIN)
    _, onw_a = eval_garuda_natures_wing(oy_w, oz_w, mask_mode="fuselage")
    orm = np.zeros((ORM_HALF_H, ORM_FW, 3), dtype=np.float32)
    orm[:, :, 0] = 0.98 - np.clip((2.15 - oz_w) / 0.85, 0.0, 1.0) * 0.11  # AO
    orm[:, :, 1] = 0.16 * (1.0 - onw_a) + 0.14 * onw_a                    # Glossy enamel clearcoat
    orm[:, :, 2] = 0.03 * (1.0 - onw_a) + 0.09 * onw_a                    # Slight metallic pearl on wing wrap
    orm_img = Image.fromarray(np.clip(orm * 255.0, 0, 255).astype(np.uint8), mode="RGB")
    del orm, onw_a

    # Doors, cargo doors, overwing exits, 32 oval windows, flag, SkyTeam badge, PK-GNI, BOEING 737-800
    y_to_x, z_to_py, paste_world_scaled = draw_cabin_details(
        img, orm_img, FW, HALF_H, right_side,
        reg_text="PK-GNI", reg_color=(0, 37, 97, 255),
        reg_y_range=(-11.35, -9.95), reg_z_range=(4.24, 4.52),
        include_skyteam=True, include_boeing=True, boeing_color=(28, 52, 92, 215),
    )

    # Official razor-sharp "Garuda Indonesia" + 5-feather Landor emblem above forward windows!
    # Starboard (+X): [Garuda Indonesia] [Emblem→]  |  Port (-X): [←Emblem] [Garuda Indonesia]
    wm = LOGOS["garuda_wm"]     # aspect 9.512
    emb = LOGOS["garuda_emb"]   # aspect 2.130
    wm_z0, wm_z1 = 4.30, 5.04   # height 0.74m -> width 7.04m
    emb_z0, emb_z1 = 4.24, 5.22 # height 0.98m -> width 2.09m
    if right_side:
        paste_world_scaled(wm, 1.40, 8.44, wm_z0, wm_z1)
        paste_world_scaled(emb, 8.70, 10.79, emb_z0, emb_z1)
    else:
        # On Port side: larger Y is LEFT (noseward!), smaller Y is RIGHT (aft!)
        emb_f = emb.transpose(Image.FLIP_LEFT_RIGHT)
        paste_world_scaled(emb_f, 10.79, 8.70, emb_z0, emb_z1)
        paste_world_scaled(wm, 8.44, 1.40, wm_z0, wm_z1)

    return img, orm_img


def make_garuda_fuselage_normal_half(right_side=True):
    """Generates razor-sharp 4096x2048 OpenGL tangent-space normal map with
    circumferential skin seams, longitudinal stringers, rivets, door bevels & window relief."""
    h = np.zeros((HALF_H, FW), dtype=np.float32)
    yy, xx = np.mgrid[0:HALF_H, 0:FW].astype(np.float32)
    u = xx / float(FW)
    y_world = (Y_MIN + u * (Y_MAX - Y_MIN)) if right_side else (Y_MAX - u * (Y_MAX - Y_MIN))
    z_world = Z_MAX - (yy / float(HALF_H)) * (Z_MAX - Z_MIN)

    # 1. Circumferential fuselage barrel panel seams
    for py_m in [-17.5, -15.0, -12.5, -10.0, -7.5, -5.0, -2.5, 0.0, 2.5, 5.0, 7.5, 10.0, 12.5, 15.0, 17.0]:
        dist = np.abs(y_world - py_m)
        h -= 0.58 * np.exp(-(dist / 0.014) ** 2)
        # Twin micro-rivet rows flanking every circumferential lap joint!
        rv_y_phase = np.abs(((z_world * 11.5) % 1.0) - 0.5)
        for off in (-0.042, 0.042):
            rd2 = ((y_world - (py_m + off)) / 0.011) ** 2 + (rv_y_phase / 0.14) ** 2
            h -= 0.22 * np.exp(-rd2)

    # 2. Longitudinal fuselage skin stringer seams
    for pz_m in [2.15, 2.86, 3.44, 4.30, 4.86, 5.30]:
        dist_z = np.abs(z_world - pz_m)
        h -= 0.36 * np.exp(-(dist_z / 0.0042) ** 2)
        # Subtle longitudinal micro-rivet line above seam
        rv_x_phase = np.abs(((y_world * 9.0) % 1.0) - 0.5)
        rd2 = ((z_world - (pz_m + 0.014)) / 0.0036) ** 2 + (rv_x_phase / 0.14) ** 2
        h -= 0.16 * np.exp(-rd2)

    # 3. Recessed bevels for doors, overwing exits, cargo doors & 32 window frames
    h_img = Image.fromarray(np.clip((h + 1.0) * 127.5, 0, 255).astype(np.uint8), mode="L")
    hd = ImageDraw.Draw(h_img, "L")
    sx_px = FW / (Y_MAX - Y_MIN)
    sy_px = HALF_H / (Z_MAX - Z_MIN)
    def yx(y):
        uu = (y - Y_MIN) / (Y_MAX - Y_MIN)
        return (uu if right_side else (1.0 - uu)) * FW
    def zy(z):
        return (1.0 - (z - Z_MIN) / (Z_MAX - Z_MIN)) * HALF_H

    # Doors
    for yc, dw, zb, dh in [(12.60, 0.84, 2.92, 1.80), (-11.88, 0.82, 3.02, 1.76)]:
        xl, xr = min(yx(yc-dw*0.5), yx(yc+dw*0.5)), max(yx(yc-dw*0.5), yx(yc+dw*0.5))
        yt, yb = zy(zb+dh), zy(zb)
        hd.rounded_rectangle([xl, yt, xr, yb], radius=int(min(xr-xl, yb-yt)*0.22), outline=24, width=6)
    # Overwing exits
    for yc in [1.85, 0.72]:
        xl, xr = min(yx(yc-0.30), yx(yc+0.30)), max(yx(yc-0.30), yx(yc+0.30))
        hd.rounded_rectangle([xl, zy(4.32), xr, zy(3.38)], radius=12, outline=34, width=4)
    # Cargo doors (starboard)
    if right_side:
        for yc, cw, zb, zt in [(8.0, 1.32, 1.85, 2.75), (-5.2, 1.16, 1.98, 2.82)]:
            hd.rounded_rectangle([yx(yc-cw*0.5), zy(zt), yx(yc+cw*0.5), zy(zb)], radius=16, outline=32, width=5)
    # Subtle window recessed dish & raised outer bezel rim
    win_ys = [11.35 - k*0.65 for k in range(13)] + [2.85, 1.85, 0.72] + [-0.32 - k*0.68 for k in range(16)]
    rx_p, ry_p = 0.136 * sx_px, 0.192 * sy_px
    for wy in win_ys:
        cx, cy = yx(wy), zy(3.86)
        hd.ellipse([cx - rx_p - 4, cy - ry_p - 7, cx + rx_p + 4, cy + ry_p + 7], fill=152)
        hd.ellipse([cx - rx_p, cy - ry_p, cx + rx_p, cy + ry_p], fill=82)

    h_img = h_img.filter(ImageFilter.GaussianBlur(radius=0.85))
    hf = (np.asarray(h_img, dtype=np.float32) - 127.5) / 127.5

    # OpenGL tangent-space normal map (+X right, +Y up, +Z out)
    # Account for slight pixel aspect scaling so bevels feel isotropic & smooth!
    gx = np.zeros_like(hf)
    gy = np.zeros_like(hf)
    gx[:, 1:-1] = (hf[:, 2:] - hf[:, :-2]) * 0.5
    gy[1:-1, :] = (hf[2:, :] - hf[:-2, :]) * 0.5
    nx = -gx * 3.4
    ny =  gy * 2.1   # PIL y increases downward, OpenGL +Y points upward!
    nz = np.ones_like(hf)
    inv_len = 1.0 / np.sqrt(nx*nx + ny*ny + nz*nz + 1e-8)
    rgb_n = np.stack([(nx*inv_len*0.5 + 0.5), (ny*inv_len*0.5 + 0.5), (nz*inv_len*0.5 + 0.5)], axis=-1)
    return Image.fromarray(np.clip(rgb_n * 255.0, 0, 255).astype(np.uint8), mode="RGB")


print("Generating 4K Garuda fuselage BC + 4K Normal + 2K ORM...")
fus_bc = Image.new("RGB", (FW, FH))
fus_orm = Image.new("RGB", (ORM_FW, ORM_FH))
r_bc, r_orm = make_garuda_fuselage_half(True)
l_bc, l_orm = make_garuda_fuselage_half(False)
fus_bc.paste(r_bc, (0, 0)); fus_bc.paste(l_bc, (0, HALF_H))
fus_orm.paste(r_orm, (0, 0)); fus_orm.paste(l_orm, (0, ORM_HALF_H))
fus_bc.save(os.path.join(tex_dir, "garuda_fuselage_bc.png"), optimize=False)
fus_orm.save(os.path.join(tex_dir, "garuda_fuselage_orm.png"))
del fus_bc, fus_orm, r_bc, l_bc, r_orm, l_orm

fus_norm = Image.new("RGB", (FW, FH))
rn = make_garuda_fuselage_normal_half(True)
ln = make_garuda_fuselage_normal_half(False)
fus_norm.paste(rn, (0, 0)); fus_norm.paste(ln, (0, HALF_H))
fus_norm.save(os.path.join(tex_dir, "garuda_fuselage_norm.png"), optimize=False)
del fus_norm, rn, ln


# ---------------------------------------------------------------------------
# B. GARUDA 4K (4096x4096) TAIL STABILIZER (NO small white bird!)
# ---------------------------------------------------------------------------
TW, TH = 4096, 4096
TH_HALF = TH // 2
ORM_TW, ORM_TH = 1024, 1024

def make_garuda_tail_half(right_side=True):
    yy, xx = np.mgrid[0:TH_HALF, 0:TW].astype(np.float32)
    u = xx / float(TW)
    y_w = (TY_MIN + u * (TY_MAX - TY_MIN)) if right_side else (TY_MAX - u * (TY_MAX - TY_MIN))
    z_w = TZ_MAX - (yy / float(TH_HALF)) * (TZ_MAX - TZ_MIN)

    nw_rgb, _ = eval_garuda_natures_wing(y_w, z_w, mask_mode="tail")
    img = Image.fromarray(np.clip(nw_rgb, 0, 255).astype(np.uint8), mode="RGB")
    del nw_rgb
    draw = ImageDraw.Draw(img, "RGBA")

    def ty_to_x(y):
        uu = (y - TY_MIN) / (TY_MAX - TY_MIN)
        return (uu if right_side else (1.0 - uu)) * TW
    def tz_to_py(z):
        return (1.0 - (z - TZ_MIN) / (TZ_MAX - TZ_MIN)) * TH_HALF

    # Subtle vertical rudder hinge seam (real B737 rudder ~27% aft chord)
    draw.line([(ty_to_x(-16.55), tz_to_py(5.15)), (ty_to_x(-19.22), tz_to_py(12.50))],
              fill=(6, 22, 52, 138), width=6)
    # Subtle horizontal stabilizer root structural plate lines on tail
    for zh in (6.48, 8.40, 10.40):
        draw.line([(ty_to_x(-12.30), tz_to_py(zh)), (ty_to_x(-19.50), tz_to_py(zh))],
                  fill=(255, 255, 255, 16), width=2)
    # NOTE: NO white bird emblem on tail fin — pure Landor 5-feather "Nature's Wing" matching 06_Garuda_B738.jpg!
    return img

print("Generating 4K Garuda tail BC + 1K ORM...")
tail_bc = Image.new("RGB", (TW, TH))
tail_bc.paste(make_garuda_tail_half(True), (0, 0))
tail_bc.paste(make_garuda_tail_half(False), (0, TH_HALF))
tail_bc.save(os.path.join(tex_dir, "garuda_tail_bc.png"), optimize=False)
del tail_bc

t_orm = np.zeros((ORM_TH, ORM_TW, 3), dtype=np.uint8)
t_orm[:, :, 0] = 248
t_orm[:, :, 1] = 38   # Glossy clearcoat paint
t_orm[:, :, 2] = 22   # Slight luminous metallic depth
Image.fromarray(t_orm, mode="RGB").save(os.path.join(tex_dir, "garuda_tail_orm.png"))


# ---------------------------------------------------------------------------
# C. GARUDA 2K (2048x2048) BLENDED WINGLET
# ---------------------------------------------------------------------------
WW, WH = 2048, 2048
yy, xx = np.mgrid[0:WH, 0:WW].astype(np.float32)
u_w = xx / float(WW)
v_w = 1.0 - yy / float(WH)  # 0=root elbow, 1=tip
c_navy   = np.array([  0,  37,  97], dtype=np.float32)
c_royal  = np.array([  0,  78, 154], dtype=np.float32)
c_cerul  = np.array([  0, 130, 200], dtype=np.float32)
c_turq   = np.array([  0, 157, 168], dtype=np.float32)
c_aqua   = np.array([ 43, 192, 206], dtype=np.float32)
c_white  = np.array([248, 250, 252], dtype=np.float32)

t_g = np.clip(v_w * 0.85 + u_w * 0.25, 0.0, 1.0)[..., None]
wout = c_royal * (1.0 - t_g) + c_navy * t_g
for off, rw, col, hl in [
    (0.06, 0.14, c_turq,  0.22),
    (0.22, 0.09, c_aqua,  0.32),
    (0.38, 0.13, c_cerul, 0.26),
    (0.56, 0.12, c_royal, 0.20),
    (0.74, 0.09, c_turq,  0.24),
]:
    ctr = off + 0.56 * u_w - 0.14 * u_w * u_w + 0.03 * np.sin(u_w * 4.2)
    m = np.clip((rw - np.abs(v_w - ctr)) * 75.0, 0.0, 1.0)[..., None]
    edge = np.exp(-((v_w - (ctr + rw * 0.82)) / 0.018) ** 2)[..., None] * hl
    rc = np.clip(col + (255.0 - col) * edge, 0, 255)
    wout = wout * (1.0 - m * 0.94) + rc * (m * 0.94)
# Crisp pearlescent white swoosh blending smoothly from wing root elbow
wh_m = np.clip((0.18 - (v_w + 0.58 * u_w)) * 65.0, 0.0, 1.0)[..., None]
wout = wout * (1.0 - wh_m) + c_white * wh_m
Image.fromarray(np.clip(wout, 0, 255).astype(np.uint8), mode="RGB").save(os.path.join(tex_dir, "garuda_winglet_bc.png"))

worm = np.zeros((512, 512, 3), dtype=np.uint8)
worm[:, :, 0] = 248; worm[:, :, 1] = 40; worm[:, :, 2] = 18
Image.fromarray(worm, mode="RGB").save(os.path.join(tex_dir, "garuda_winglet_orm.png"))


# ---------------------------------------------------------------------------
# D. CFM56-7B ENGINE NACELLE STENCIL TEXTURE 1024x1024
#    Top half (V=0.5..1.0): +X face (u=0 aft Y=2.80 -> u=1 front Y=5.95)
#    Bot half (V=0.0..0.5): -X face (u=0 front Y=5.95 -> u=1 aft Y=2.80)
#    => DANGER text reads UPRIGHT & LEFT-TO-RIGHT on ALL 4 engine flanks!
# ---------------------------------------------------------------------------
NW, NH = 1024, 1024
NHH = NH // 2
def make_nacelle_half(plus_x=True):
    im = Image.new("RGB", (NW, NHH), (246, 248, 251))
    dr = ImageDraw.Draw(im, "RGBA")
    # Subtle lower underside dirt/shadow shading
    arr = np.asarray(im, dtype=np.float32)
    yy = np.arange(NHH, dtype=np.float32)[:, None] / float(NHH)
    shade = 1.0 - 0.045 * np.clip((yy - 0.65) / 0.35, 0.0, 1.0)
    arr *= shade[..., None]
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
    dr = ImageDraw.Draw(im, "RGBA")

    def ny_to_x(y):
        u = (y - 2.80) / (5.95 - 2.80)
        if not plus_x:
            u = 1.0 - u
        return u * NW
    def nz_to_y(dz):
        vh = (dz + 1.00) / 2.08
        return (1.0 - vh) * NHH

    # Thrust reverser circumferential split seam (Y=4.55) & cowl seams
    for sy in (5.68, 4.55, 3.65, 3.05):
        xp = ny_to_x(sy)
        dr.line([(xp, 0), (xp, NHH)], fill=(150, 158, 170, 160), width=2 if sy == 4.55 else 1)
    # Bottom cowl latch panels
    for ly in (5.20, 4.18, 3.32):
        xp = ny_to_x(ly)
        yp = nz_to_y(-0.76)
        dr.rounded_rectangle([xp - 16, yp - 5, xp + 16, yp + 5], radius=2, outline=(120, 128, 140, 180), width=1)
    # Tiny red oil service hatch accent
    ox_p, oy_p = ny_to_x(4.12), nz_to_y(0.32)
    dr.rectangle([ox_p - 14, oy_p - 10, ox_p + 14, oy_p + 10], outline=(185, 34, 38, 170), width=2)

    # Crisp red CFM56 "DANGER" / intake warning triangle stencil!
    # Placed on upper-mid barrel right behind intake lip (Y = 4.65 .. 5.55, dz = -0.05 .. +0.34)
    st_w, st_h = 340, 130
    sc = Image.new("RGBA", (st_w, st_h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sc, "RGBA")
    red = (204, 24, 32, 245)
    # Bold red intake warning triangle pointing toward intake!
    tri_pts = [(26, 20), (88, 65), (26, 110)] if not plus_x else [(st_w - 26, 20), (st_w - 88, 65), (st_w - 26, 110)]
    sd.polygon(tri_pts, fill=red)
    f_d1 = load_font(FONT_CANDIDATES_BOLD, 44)
    f_d2 = load_font(FONT_CANDIDATES_BOLD, 24)
    tx_off = 104 if not plus_x else 18
    sd.text((tx_off, 18), "DANGER", font=f_d1, fill=red)
    sd.rectangle([tx_off, 70, tx_off + 206, 74], fill=red)
    sd.text((tx_off + 6, 80), "JET INTAKE", font=f_d2, fill=(55, 62, 72, 235))
    x0, x1 = ny_to_x(4.62), ny_to_x(5.60)
    xl, xr = int(round(min(x0, x1))), int(round(max(x0, x1)))
    yt, yb = int(round(nz_to_y(0.32))), int(round(nz_to_y(-0.08)))
    sc_r = sc.resize((max(xr - xl, 1), max(yb - yt, 1)), Image.Resampling.LANCZOS)
    im.paste(sc_r, (xl, yt), sc_r)

    # Small red danger stripe along intake rear lip band (Y=5.71..5.755, strictly on smooth cheek!)
    sx0, sx1 = min(ny_to_x(5.71), ny_to_x(5.755)), max(ny_to_x(5.71), ny_to_x(5.755))
    dr.rectangle([sx0, nz_to_y(0.46), sx1, nz_to_y(-0.42)], fill=(204, 24, 32, 195))
    return im

nac_img = Image.new("RGB", (NW, NH))
nac_img.paste(make_nacelle_half(True), (0, 0))
nac_img.paste(make_nacelle_half(False), (0, NHH))
nac_img.save(os.path.join(tex_dir, "garuda_nacelle_bc.png"))


# ---------------------------------------------------------------------------
# E. ENGINE SPINNER WHITE SPIRAL 512x512
# ---------------------------------------------------------------------------
SW = 512
yy, xx = np.mgrid[0:SW, 0:SW].astype(np.float32)
sp = np.full((SW, SW, 3), [10, 12, 16], dtype=np.float32)
u_s = xx / float(SW)
v_s = 1.0 - yy / float(SW)
phase = np.mod(u_s + v_s * 1.95 + 0.15, 1.0)
band_half_w = 0.098 + 0.032 * (1.0 - v_s)
m_sp = np.clip((band_half_w - np.abs(phase - 0.5)) * 45.0, 0.0, 1.0)
m_sp *= np.clip((v_s - 0.05) * 20.0, 0.0, 1.0) * np.clip((0.94 - v_s) * 20.0, 0.0, 1.0)
sp = sp * (1.0 - m_sp[..., None]) + np.array([248, 250, 254], dtype=np.float32) * m_sp[..., None]
Image.fromarray(np.clip(sp, 0, 255).astype(np.uint8), mode="RGB").save(os.path.join(tex_dir, "garuda_spinner_bc.png"))


# ---------------------------------------------------------------------------
# F. PARKED-FLEET 2K LIVERY SETS -> models\liveries\
#    EXACT same UV bounds as b737_garuda.glb!
# ---------------------------------------------------------------------------
FW2, FH2 = 2048, 2048
HALF2 = FH2 // 2
TW2, TH2 = 2048, 2048
TH2_HALF = TH2 // 2

# --- F1. LION AIR (PK-LKP) ---
print("Generating 2K Lion Air (PK-LKP) livery set...")
def make_lion_fuselage_half(right_side=True):
    yy, xx = np.mgrid[0:HALF2, 0:FW2].astype(np.float32)
    u = xx / float(FW2)
    y_w = (Y_MIN + u * (Y_MAX - Y_MIN)) if right_side else (Y_MAX - u * (Y_MAX - Y_MIN))
    z_w = Z_MAX - (yy / float(HALF2)) * (Z_MAX - Z_MIN)

    c_white = np.array([248, 249, 251], dtype=np.float32)
    c_red   = np.array([200,  16,  46], dtype=np.float32)  # #C8102E Lion crimson
    c_gold  = np.array([218, 168,  48], dtype=np.float32)  # subtle gold pinstripe
    rgb = np.broadcast_to(c_white, (HALF2, FW2, 3)).copy()

    # Sweeping crimson red belly-to-tail wave rising smoothly into the red tail!
    wave_z = 1.68 + 0.16 * np.sin((y_w + 4.0) * 0.22) * np.clip((-y_w + 6.0) / 14.0, 0.0, 1.0)
    tail_rise = 0.036 * np.power(np.clip(-y_w - 5.5, 0.0, 16.0), 1.88)
    # Cap slightly below L2/R2 top? No, Lion Air sweeps boldly right up behind rear door into red fin!
    wave_line = wave_z + tail_rise
    m_red = np.clip((wave_line - z_w) / 0.045, 0.0, 1.0)
    # Gold accent pinstripe along upper contour of red wave
    m_gold = np.exp(-((z_w - (wave_line + 0.045)) / 0.032) ** 2) * np.clip((-y_w + 15.0) / 2.0, 0.0, 1.0)

    rgb = rgb * (1.0 - m_red[..., None]) + c_red * m_red[..., None]
    rgb = rgb * (1.0 - m_gold[..., None] * 0.90) + c_gold * (m_gold[..., None] * 0.90)

    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode="RGB")
    _, _, paste_world_scaled = draw_cabin_details(
        img, None, FW2, HALF2, right_side,
        reg_text="PK-LKP", reg_color=(200, 16, 46, 255),
        reg_y_range=(-11.35, -9.95), reg_z_range=(4.24, 4.52),
        include_skyteam=False, include_boeing=True, boeing_color=(160, 24, 42, 210),
    )

    # Bold "Lion [Winged Lion] air" official SVG logo!
    # Keep text upright left-to-right on BOTH sides; flip lion emblem on Port so it charges forward!
    l_txt = LOGOS["lion_txt_r"]  # contains "Lion" left + gap + "air" right
    l_emb = LOGOS["lion_emb_r"]
    if right_side:
        lf = LOGOS["lion_full"]  # aspect 3.810 -> height 1.24m => width 4.72m
        paste_world_scaled(lf, 3.30, 8.02, 4.14, 5.38)
    else:
        # Compose "Lion" + flipped lion + "air" onto RGBA canvas so lion charges LEFT (noseward)!
        tw_c, th_c = l_txt.width, l_txt.height
        canvas = Image.new("RGBA", (tw_c, int(th_c * 1.92)), (0, 0, 0, 0))
        ty_off = (canvas.height - th_c) // 2
        canvas.paste(l_txt, (0, ty_off), l_txt)
        ew = int(round(canvas.height * 0.92 * l_emb.width / l_emb.height))
        eh = int(round(canvas.height * 0.92))
        emb_f = l_emb.transpose(Image.FLIP_LEFT_RIGHT).resize((ew, eh), Image.Resampling.LANCZOS)
        # Drop cleanly centered in the gap between "Lion" and "air"
        ex_c = int(tw_c * 0.585) - ew // 2
        canvas.paste(emb_f, (ex_c, (canvas.height - eh) // 2), emb_f)
        bb = canvas.getbbox()
        if bb: canvas = canvas.crop(bb)
        paste_world_scaled(canvas, 8.02, 3.30, 4.14, 5.38)
    return img

def make_lion_tail_half(right_side=True):
    yy, xx = np.mgrid[0:TH2_HALF, 0:TW2].astype(np.float32)
    u = xx / float(TW2)
    y_w = (TY_MIN + u * (TY_MAX - TY_MIN)) if right_side else (TY_MAX - u * (TY_MAX - TY_MIN))
    z_w = TZ_MAX - (yy / float(TH2_HALF)) * (TZ_MAX - TZ_MIN)

    # Rich Lion Air crimson gradient (deeper ruby toward trailing top tip!)
    c_red_br = np.array([214, 18, 48], dtype=np.float32)
    c_red_dk = np.array([164, 10, 32], dtype=np.float32)
    t_g = np.clip((z_w - 5.2) / 7.5 + (-y_w - 13.0) * 0.03, 0.0, 1.0)[..., None]
    rgb = c_red_br * (1.0 - t_g) + c_red_dk * t_g
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode="RGB")
    dr = ImageDraw.Draw(img, "RGBA")

    def ty_x(y):
        uu = (y - TY_MIN) / (TY_MAX - TY_MIN)
        return (uu if right_side else (1.0 - uu)) * TW2
    def tz_y(z):
        return (1.0 - (z - TZ_MIN) / (TZ_MAX - TZ_MIN)) * TH2_HALF

    # Rudder hinge line
    dr.line([(ty_x(-16.55), tz_y(5.15)), (ty_x(-19.22), tz_y(12.50))], fill=(90, 6, 18, 145), width=4)

    # Bold white/gold winged lion silhouette spanning the vertical stabilizer!
    # World aspect corrected placement centered around Y=-16.4, Z=8.95
    lion_w = LOGOS["lion_emb_w"]
    # Subtle warm gold shadow/halo behind white winged lion!
    la = lion_w.split()[3]
    gold_emb = Image.new("RGBA", lion_w.size, (242, 198, 72, 255))
    gold_emb.putalpha(la)
    if not right_side:
        lion_w = lion_w.transpose(Image.FLIP_LEFT_RIGHT)
        gold_emb = gold_emb.transpose(Image.FLIP_LEFT_RIGHT)

    h_m = 4.55
    w_m = h_m * lion_w.width / lion_w.height  # ~4.00 m
    yc = -16.65
    zc = 8.95
    for off_y, off_z, src in [(-0.10, -0.08, gold_emb), (0.0, 0.0, lion_w)]:
        x0, x1 = ty_x(yc - w_m*0.5 + off_y), ty_x(yc + w_m*0.5 + off_y)
        xl, xr = int(round(min(x0, x1))), int(round(max(x0, x1)))
        yt, yb = int(round(tz_y(zc + h_m*0.5 + off_z))), int(round(tz_y(zc - h_m*0.5 + off_z)))
        sr = src.resize((max(xr - xl, 1), max(yb - yt, 1)), Image.Resampling.LANCZOS)
        img.paste(sr, (xl, yt), sr)
    return img

lion_fus = Image.new("RGB", (FW2, FH2))
lion_fus.paste(make_lion_fuselage_half(True), (0, 0))
lion_fus.paste(make_lion_fuselage_half(False), (0, HALF2))
lion_fus.save(os.path.join(liveries_dir, "lion_fuselage_bc.png"))

lion_tail = Image.new("RGB", (TW2, TH2))
lion_tail.paste(make_lion_tail_half(True), (0, 0))
lion_tail.paste(make_lion_tail_half(False), (0, TH2_HALF))
lion_tail.save(os.path.join(liveries_dir, "lion_tail_bc.png"))

# Lion winglet 1024x1024
WW2 = 1024
yy, xx = np.mgrid[0:WW2, 0:WW2].astype(np.float32)
uw, vw = xx / float(WW2), 1.0 - yy / float(WW2)
wl_l = np.broadcast_to(np.array([200, 16, 46], dtype=np.float32), (WW2, WW2, 3)).copy()
gold_sw = np.exp(-((vw - (0.18 + 0.45*uw)) / 0.025) ** 2)
wl_l = wl_l * (1.0 - gold_sw[..., None]*0.85) + np.array([242, 198, 72], dtype=np.float32) * (gold_sw[..., None]*0.85)
wh_m = np.clip((0.16 - (vw + 0.55*uw)) * 45.0, 0.0, 1.0)[..., None]
wl_l = wl_l * (1.0 - wh_m) + np.array([248, 250, 252], dtype=np.float32) * wh_m
wl_lim = Image.fromarray(np.clip(wl_l, 0, 255).astype(np.uint8), mode="RGB")
le_w = LOGOS["lion_emb_w"]
lw_s = le_w.resize((360, int(360 * le_w.height / le_w.width)), Image.Resampling.LANCZOS)
wl_lim.paste(lw_s, (330, 170), lw_s)
wl_lim.save(os.path.join(liveries_dir, "lion_winglet_bc.png"))


# --- F2. CITILINK (PK-GQL) ---
print("Generating 2K Citilink (PK-GQL) livery set...")
c_em = np.array([  0, 122,  51], dtype=np.float32)   # #007A33 emerald
c_kl = np.array([ 12, 146,  62], dtype=np.float32)   # kelly green
c_lm = np.array([120, 190,  32], dtype=np.float32)   # #78BE20 bright lime
c_ch = np.array([205, 218,  52], dtype=np.float32)   # chartreuse accent

def eval_citilink_swoosh(y_w, z_w):
    """Dynamic two-tone emerald & lime diagonal geometric swoosh shared across tail & aft fuselage!"""
    d = (z_w - 4.0) + 0.85 * (-y_w - 13.0)
    rgb = np.broadcast_to(c_em, (*y_w.shape, 3)).copy()
    # Mid emerald-kelly band
    m_kl = np.clip((np.sin(d * 0.42) + 0.3) * 4.0, 0.0, 1.0)
    # Crisp bright lime diagonal slash cutting boldly across fin & dorsal root!
    m_lm = np.clip((1.15 - np.abs(d - 0.8)) * 18.0, 0.0, 1.0)
    m_lm2 = np.clip((0.55 - np.abs(d - 3.6)) * 22.0, 0.0, 1.0)
    m_ch = np.clip((0.38 - np.abs(d + 1.15)) * 24.0, 0.0, 1.0)
    rgb = rgb * (1.0 - m_kl[..., None] * 0.45) + c_kl * (m_kl[..., None] * 0.45)
    rgb = rgb * (1.0 - m_lm[..., None]) + c_lm * m_lm[..., None]
    rgb = rgb * (1.0 - m_lm2[..., None] * 0.90) + c_lm * (m_lm2[..., None] * 0.90)
    rgb = rgb * (1.0 - m_ch[..., None] * 0.85) + c_ch * (m_ch[..., None] * 0.85)
    return rgb

def make_citilink_fuselage_half(right_side=True):
    yy, xx = np.mgrid[0:HALF2, 0:FW2].astype(np.float32)
    u = xx / float(FW2)
    y_w = (Y_MIN + u * (Y_MAX - Y_MIN)) if right_side else (Y_MAX - u * (Y_MAX - Y_MIN))
    z_w = Z_MAX - (yy / float(HALF2)) * (Z_MAX - Z_MIN)

    rgb = np.broadcast_to(np.array([248, 250, 251], dtype=np.float32), (HALF2, FW2, 3)).copy()
    sw_rgb = eval_citilink_swoosh(y_w, z_w)
    # Dynamic diagonal Citilink aft fuselage slash curving cleanly up from belly behind wing into tail!
    z_fwd = 1.62 + 0.56 * np.maximum(-y_w - 8.4, 0.0)
    # Wait: make sure at -11.35 (PK-GQL) & -11.88 (L2 door), green rises neatly BEHIND rear door!
    z_fwd = 1.60 + 0.36 * np.maximum(-y_w - 9.0, 0.0) + 0.048 * (np.maximum(-y_w - 11.4, 0.0) ** 2)
    m_sw = np.clip((z_fwd - z_w) / 0.045, 0.0, 1.0) * np.clip((-8.8 - y_w) / 0.45, 0.0, 1.0)
    # Subtle chartreuse forward edge ribbon accent
    m_edge = np.exp(-((z_w - (z_fwd + 0.06)) / 0.045) ** 2) * np.clip((-9.2 - y_w) / 0.6, 0.0, 1.0)
    rgb = rgb * (1.0 - m_sw[..., None]) + sw_rgb * m_sw[..., None]
    rgb = rgb * (1.0 - m_edge[..., None] * 0.90) + c_lm * (m_edge[..., None] * 0.90)

    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode="RGB")
    _, _, paste_world_scaled = draw_cabin_details(
        img, None, FW2, HALF2, right_side,
        reg_text="PK-GQL", reg_color=(0, 122, 51, 255),
        reg_y_range=(-11.35, -9.95), reg_z_range=(4.24, 4.52),
        include_skyteam=False, include_boeing=False,
    )

    # Bold official Citilink logo above forward windows (aspect 4.404 -> height 1.12m => width 4.93m)
    cl = LOGOS["citilink"]
    if right_side:
        paste_world_scaled(cl, 3.40, 8.33, 4.20, 5.32)
    else:
        paste_world_scaled(cl, 8.33, 3.40, 4.20, 5.32)
    return img

def make_citilink_tail_half(right_side=True):
    yy, xx = np.mgrid[0:TH2_HALF, 0:TW2].astype(np.float32)
    u = xx / float(TW2)
    y_w = (TY_MIN + u * (TY_MAX - TY_MIN)) if right_side else (TY_MAX - u * (TY_MAX - TY_MIN))
    z_w = TZ_MAX - (yy / float(TH2_HALF)) * (TZ_MAX - TZ_MIN)

    rgb = eval_citilink_swoosh(y_w, z_w)
    # Bold white geometric Citilink chevron ribbon across upper-mid fin
    diag_w = (z_w - 8.2) - 0.58 * (-y_w - 15.6)
    m_wh = np.clip((0.46 - np.abs(diag_w)) * 18.0, 0.0, 1.0) * 0.96
    m_lm_tip = np.clip((diag_w - 0.62) * 18.0, 0.0, 1.0) * np.clip((1.85 - diag_w) * 18.0, 0.0, 1.0)
    rgb = rgb * (1.0 - m_wh[..., None]) + np.array([248, 250, 252], dtype=np.float32) * m_wh[..., None]
    rgb = rgb * (1.0 - m_lm_tip[..., None]) + c_lm * m_lm_tip[..., None]

    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode="RGB")
    dr = ImageDraw.Draw(img, "RGBA")
    def ty_x(y):
        uu = (y - TY_MIN) / (TY_MAX - TY_MIN)
        return (uu if right_side else (1.0 - uu)) * TW2
    def tz_y(z):
        return (1.0 - (z - TZ_MIN) / (TZ_MAX - TZ_MIN)) * TH2_HALF
    dr.line([(ty_x(-16.55), tz_y(5.15)), (ty_x(-19.22), tz_y(12.50))], fill=(0, 56, 22, 130), width=4)
    return img

citi_fus = Image.new("RGB", (FW2, FH2))
citi_fus.paste(make_citilink_fuselage_half(True), (0, 0))
citi_fus.paste(make_citilink_fuselage_half(False), (0, HALF2))
citi_fus.save(os.path.join(liveries_dir, "citilink_fuselage_bc.png"))

citi_tail = Image.new("RGB", (TW2, TH2))
citi_tail.paste(make_citilink_tail_half(True), (0, 0))
citi_tail.paste(make_citilink_tail_half(False), (0, TH2_HALF))
citi_tail.save(os.path.join(liveries_dir, "citilink_tail_bc.png"))

# Citilink winglet 1024x1024
yy, xx = np.mgrid[0:WW2, 0:WW2].astype(np.float32)
uw, vw = xx / float(WW2), 1.0 - yy / float(WW2)
wl_c = np.broadcast_to(c_em, (WW2, WW2, 3)).copy()
m_l1 = np.clip((0.18 - np.abs(vw - (0.35 + 0.55*uw))) * 45.0, 0.0, 1.0)[..., None]
m_ch1 = np.clip((0.06 - np.abs(vw - (0.58 + 0.50*uw))) * 45.0, 0.0, 1.0)[..., None]
m_wh1 = np.clip((0.18 - (vw + 0.58*uw)) * 45.0, 0.0, 1.0)[..., None]
wl_c = wl_c * (1.0 - m_l1) + c_lm * m_l1
wl_c = wl_c * (1.0 - m_ch1) + c_ch * m_ch1
wl_c = wl_c * (1.0 - m_wh1) + np.array([248, 250, 252], dtype=np.float32) * m_wh1
Image.fromarray(np.clip(wl_c, 0, 255).astype(np.uint8), mode="RGB").save(os.path.join(liveries_dir, "citilink_winglet_bc.png"))

print("TEXTURES_OK", tex_dir, liveries_dir)
'''


def generate_textures(tex_dir):
    script_path = os.path.join(tex_dir, "_gen_garuda_tex.py")
    os.makedirs(tex_dir, exist_ok=True)
    with open(script_path, "w", encoding="utf-8") as f:
        f.write(TEX_GEN_SCRIPT)
    res = subprocess.run(["python", script_path, tex_dir, LIVERIES_DIR, REF_LOGOS_DIR], capture_output=True, text=True)
    print(res.stdout.strip())
    if res.returncode != 0:
        print("TEX GEN ERROR:", res.stderr)
        raise RuntimeError("Texture generation failed")


# ---------------------------------------------------------------------------
# 2. Scene Helpers & Material Library
# ---------------------------------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_input(bsdf, name, val):
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = val


def make_simple_mat(name, base_color, metallic=0.0, roughness=0.35, coat=0.0, coat_rough=0.06,
                    emit_color=None, emit_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    if bpy.app.version < (5, 0, 0):
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (400, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)
    set_input(bsdf, "Base Color", (*base_color, 1.0))
    set_input(bsdf, "Metallic", metallic)
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "Coat Weight", coat)
    set_input(bsdf, "Coat Roughness", coat_rough)
    if emit_color is not None and emit_strength > 0:
        set_input(bsdf, "Emission Color", (*emit_color, 1.0))
        set_input(bsdf, "Emission Strength", emit_strength)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_gltf_ao_group():
    if "glTF Material Output" in bpy.data.node_groups:
        return bpy.data.node_groups["glTF Material Output"]
    ng = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
    ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    ng.nodes.new("NodeGroupInput")
    return ng


def make_textured_pbr_mat(name, bc_path, orm_path=None, normal_path=None, normal_strength=0.25,
                          roughness=0.18, metallic=0.05, coat=0.85, coat_rough=0.06):
    mat = bpy.data.materials.new(name=name)
    if bpy.app.version < (5, 0, 0):
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (550, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    set_input(bsdf, "Coat Weight", coat)
    set_input(bsdf, "Coat Roughness", coat_rough)

    tex_bc = nt.nodes.new("ShaderNodeTexImage")
    tex_bc.location = (-360, 220)
    img_bc = bpy.data.images.load(bc_path)
    img_bc.colorspace_settings.name = "sRGB"
    img_bc.pack()
    tex_bc.image = img_bc
    tex_bc.extension = "EXTEND"
    nt.links.new(tex_bc.outputs["Color"], bsdf.inputs["Base Color"])

    if orm_path and os.path.exists(orm_path):
        tex_orm = nt.nodes.new("ShaderNodeTexImage")
        tex_orm.location = (-360, -140)
        img_orm = bpy.data.images.load(orm_path)
        img_orm.colorspace_settings.name = "Non-Color"
        img_orm.pack()
        tex_orm.image = img_orm
        tex_orm.extension = "EXTEND"
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.location = (-60, -140)
        nt.links.new(tex_orm.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

        ao_group = nt.nodes.new("ShaderNodeGroup")
        ao_group.node_tree = make_gltf_ao_group()
        ao_group.location = (180, -260)
        nt.links.new(sep.outputs["Red"], ao_group.inputs["Occlusion"])
    else:
        set_input(bsdf, "Roughness", roughness)
        set_input(bsdf, "Metallic", metallic)

    if normal_path and os.path.exists(normal_path):
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.location = (-360, -480)
        img_n = bpy.data.images.load(normal_path)
        img_n.colorspace_settings.name = "Non-Color"
        img_n.pack()
        tex_n.image = img_n
        tex_n.extension = "EXTEND"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (-60, -480)
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def new_mesh_obj(name, bm, location=(0.0, 0.0, 0.0), parent=None, mat=None, smooth=True):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = Vector(location)
    if mat is not None:
        obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def ensure_mat_slot(obj, mat):
    for i, m in enumerate(obj.data.materials):
        if m == mat:
            return i
    obj.data.materials.append(mat)
    return len(obj.data.materials) - 1


def naca_coords(t_max=0.12, camber=0.015, p_camber=0.40, n_half=14):
    """Returns closed airfoil loop [(chord_frac, z_frac), ...] from TE -> top -> LE -> bot -> TE."""
    # Cosine spacing for crisp smooth LE & sharp TE
    angles = [math.pi * i / n_half for i in range(n_half + 1)]
    xs = [0.5 * (1.0 + math.cos(a)) for a in angles]  # 1 -> 0
    upper = []
    lower = []
    for x in xs:
        yt = 5.0 * t_max * (
            0.2969 * math.sqrt(max(x, 0.0))
            - 0.1260 * x
            - 0.3516 * x**2
            + 0.2843 * x**3
            - 0.1015 * x**4
        )
        if camber > 0:
            if x < p_camber:
                yc = (camber / (p_camber**2)) * (2 * p_camber * x - x**2)
            else:
                yc = (camber / ((1 - p_camber)**2)) * ((1 - 2 * p_camber) + 2 * p_camber * x - x**2)
        else:
            yc = 0.0
        upper.append((x, yc + yt))
        lower.append((x, yc - yt))
    # Avoid duplicate LE/TE vertices
    loop = upper + list(reversed(lower[1:-1]))
    return loop


# ---------------------------------------------------------------------------
# 3. Fuselage_Main (Exact B737-800 Double-Bubble + Crisp Recessed 6-Pane Cockpit
#    + Smooth Belly Fairing + APU Exhaust + Antennas)
# ---------------------------------------------------------------------------
def build_fuselage(mats):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # (Y, rx, z_bot, z_top, flatness_super_ellipse)
    # Length = 39.47 m: Y = +18.96 (nose tip) to -20.51 (APU aft tip)!
    # Cylinder width = 3.76 m (rx=1.88), height = 4.01 m (1.65 .. 5.66)!
    # Sleek pointed Boeing 737-800 "shark" nose profile:
    # Lowered pointed radome tip (z_mid = 2.66 m), crisp extended ogive rising
    # to lower windshield sill (Y=16.58, Z=4.34) & tight sleek Boeing brow (Z=5.32)!
    stations = [
        (18.96, 0.008, 2.64, 2.68, 2.0),   # Sleek lowered pointed B737 radome tip
        (18.88, 0.20,  2.48, 2.86, 2.0),   # Sharper pointed nose cone
        (18.62, 0.47,  2.28, 3.14, 2.0),
        (18.18, 0.77,  2.06, 3.47, 2.0),
        (17.56, 1.09,  1.88, 3.84, 2.0),
        (16.95, 1.36,  1.76, 4.16, 2.02),
        (16.58, 1.52,  1.72, 4.34, 2.05),  # Crisp windshield sill entry
        (16.02, 1.68,  1.68, 4.68, 2.10),  # Sleek flatter ~32-deg B737 windshield ramp
        (15.42, 1.78,  1.66, 5.04, 2.12),  # Upper windshield meeting tight Boeing brow!
        (14.82, 1.84,  1.66, 5.34, 2.10),  # Classic Boeing 737 brow / forehead (NO tall bulge!)
        (14.00, 1.87,  1.65, 5.58, 2.08),
        (13.00, 1.88,  1.65, 5.66, 2.08),
        (10.00, 1.88,  1.65, 5.66, 2.08),
        (6.80,  1.88,  1.65, 5.66, 2.08),
        (3.50,  1.88,  1.65, 5.66, 2.08),
        (0.00,  1.88,  1.65, 5.66, 2.08),
        (-3.50, 1.88,  1.65, 5.66, 2.08),
        (-7.60, 1.88,  1.65, 5.66, 2.08),   # Aft taper start
        (-9.60, 1.83,  1.84, 5.64, 2.05),
        (-11.80,1.66,  2.22, 5.59, 2.02),
        (-14.00,1.38,  2.76, 5.49, 2.0),
        (-16.20,1.00,  3.34, 5.34, 2.0),
        (-18.20,0.60,  3.84, 5.10, 2.0),
        (-19.65,0.34,  4.16, 4.84, 2.0),
        (-20.22,0.22,  4.29, 4.68, 2.0),
        (-20.43,0.14,  4.35, 4.60, 2.0),    # APU tip (strobe brings exact total length to 39.47m!)
    ]

    n_circ = 48  # divisible by 2 -> exact vertices at X=0 (top idx=0, bot idx=24)!
    rings = []
    for y, rx, zb, zt, p_se in stations:
        zc = 0.5 * (zb + zt)
        rz = 0.5 * (zt - zb)
        ring = []
        for i in range(n_circ):
            theta = 2.0 * math.pi * i / n_circ  # 0 = top (+Z), pi/2 = right (+X), pi = bot (-Z)
            sx = math.sin(theta)
            cz = math.cos(theta)
            # Subtle double-bubble widening slightly above center & slight cheek fullness
            # Keep exact x=0 on seam vertices
            if i == 0:
                x, z = 0.0, zt
            elif i == n_circ // 2:
                x, z = 0.0, zb
            else:
                sgn_x = 1.0 if sx >= 0 else -1.0
                sgn_z = 1.0 if cz >= 0 else -1.0
                x = sgn_x * (abs(sx) ** (2.0 / p_se)) * rx
                z_raw = sgn_z * (abs(cz) ** (2.0 / p_se)) * rz
                # Slight B737 flattened chin on bottom half of forward/mid fuselage
                z = zc + z_raw
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    Y_MIN_UV, Y_MAX_UV = -20.60, 19.05
    Z_MIN_UV, Z_MAX_UV = 1.25, 5.95

    def assign_fus_uv(face):
        # Strictly split by face centroid X >= 0 (starboard) vs X < 0 (port)
        cx = sum(v.co.x for v in face.verts) / len(face.verts)
        right_side = cx >= 0.0
        for loop in face.loops:
            co = loop.vert.co
            u = (co.y - Y_MIN_UV) / (Y_MAX_UV - Y_MIN_UV)
            if not right_side:
                u = 1.0 - u
            vh = (co.z - Z_MIN_UV) / (Z_MAX_UV - Z_MIN_UV)
            vh = max(0.004, min(0.996, vh))
            u = max(0.002, min(0.998, u))
            v = (0.5 + 0.5 * vh) if right_side else (0.5 * vh)
            loop[uv_layer].uv = (u, v)

    # Loft rings
    for s_i in range(len(rings) - 1):
        r0, r1 = rings[s_i], rings[s_i + 1]
        for i in range(n_circ):
            ni = (i + 1) % n_circ
            f = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            f.material_index = 0
            assign_fus_uv(f)

    # Cap nose cleanly (tiny pole merged or ngon fan)
    f_nose = bm.faces.new(list(reversed(rings[0])))
    f_nose.material_index = 0
    assign_fus_uv(f_nose)

    # APU exhaust recessed nozzle ring at Y=-20.51
    inner_apu = []
    for v in rings[-1]:
        inner_apu.append(bm.verts.new((v.co.x * 0.70, v.co.y + 0.22, 4.475 + (v.co.z - 4.475) * 0.70)))
    for i in range(n_circ):
        ni = (i + 1) % n_circ
        f = bm.faces.new((rings[-1][i], rings[-1][ni], inner_apu[ni], inner_apu[i]))
        f.material_index = 2  # DarkCore metal
    f_apu_end = bm.faces.new(inner_apu)
    f_apu_end.material_index = 3  # Dark cavity

    # ---- Smooth Wing-to-Body Belly Fairing Canoe ----
    fair_stations = [
        (7.50,  0.30, 1.66, 2.02),
        (6.40,  1.25, 1.54, 2.48),
        (5.10,  1.92, 1.48, 2.74),
        (3.20,  2.14, 1.46, 2.86),
        (0.50,  2.16, 1.47, 2.86),
        (-1.80, 2.08, 1.50, 2.76),
        (-3.60, 1.62, 1.55, 2.48),
        (-5.20, 0.85, 1.60, 2.15),
        (-6.10, 0.22, 1.66, 1.92),
    ]
    n_f = 28
    frings = []
    for y, hw, zb, zt in fair_stations:
        zc = 0.5 * (zb + zt)
        rz = 0.5 * (zt - zb)
        ring = []
        for i in range(n_f):
            th = 2.0 * math.pi * i / n_f
            sx = math.sin(th)
            cz = math.cos(th)
            x = (1.0 if sx >= 0 else -1.0) * (abs(sx) ** 0.78) * hw
            z = zc + (1.0 if cz >= 0 else -1.0) * (abs(cz) ** 0.85) * rz
            # Gently flatten bottom keel slightly for authentic 737 pack/wheel-bay fairing!
            if cz < 0:
                z = max(z, zb)
            ring.append(bm.verts.new((x, y, z)))
        frings.append(ring)
    for s_i in range(len(frings) - 1):
        r0, r1 = frings[s_i], frings[s_i + 1]
        for i in range(n_f):
            ni = (i + 1) % n_f
            f = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            f.material_index = 4  # Belly Wing_SilverGrey / Light-grey fairing
    bm.faces.new(list(reversed(frings[0]))).material_index = 4
    bm.faces.new(frings[-1]).material_index = 4

    # Dark wheel-well cavity recesses tucked strictly inside belly so landing gears emerge naturally!
    def add_dark_box(cx, cy, cz, sx, sy, sz):
        b = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=b["verts"])
        bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=b["verts"])
        for f in set(f for v in b["verts"] for f in v.link_faces):
            f.material_index = 3  # Wheel_Well_Dark

    # Main gear belly bay cavities & nose gear cavity plates flush just under skin
    add_dark_box(0.0, 13.75, 1.66, 0.82, 1.85, 0.06)   # Nose gear well opening illusion
    add_dark_box(1.55, 0.0, 1.49, 1.35, 1.42, 0.06)    # Right MLG well recess
    add_dark_box(-1.55, 0.0, 1.49, 1.35, 1.42, 0.06)   # Left MLG well recess

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    fus_obj = new_mesh_obj("Fuselage_Main", bm, location=(0.0, 0.0, 0.0), smooth=True)
    # Material slots: 0=Fuselage_Livery, 1=Cockpit_Glass, 2=Engine_DarkCore, 3=Wheel_Well_Dark, 4=Wing_SilverGrey
    fus_obj.data.materials.append(mats["Fuselage_Livery"])
    fus_obj.data.materials.append(mats["Cockpit_Glass"])
    fus_obj.data.materials.append(mats["Engine_DarkCore"])
    fus_obj.data.materials.append(mats["Wheel_Well_Dark"])
    fus_obj.data.materials.append(mats["Wing_SilverGrey"])

    # Add smooth SUBSURF(2) right on the fuselage body before attaching crisp angular cockpit glass!
    sub = fus_obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    bpy.context.view_layer.objects.active = fus_obj
    bpy.ops.object.modifier_apply(modifier=sub.name)

    # Now project razor-sharp 6-pane Boeing 737 angular cockpit windshield directly onto the
    # smoothed fuselage surface! Doing this AFTER SUBSURF ensures crisp angular frames & ZERO mush!
    bm_cp = bmesh.new()
    deps = bpy.context.evaluated_depsgraph_get()
    eval_fus = fus_obj.evaluated_get(deps)

    def proj_to_fus(y_approx, x_off, z_off, offset_n=0.014):
        """Raycast horizontally-radially onto nose sidewall so ALL 6 cockpit panes wrap boldly down the side!"""
        # Front panes look mostly +Y, side/DV panes look mostly ±X!
        target = Vector((0.0, y_approx - 0.65, z_off - 0.14))
        rad_out = Vector((x_off, 1.15 if abs(x_off) < 1.05 else 0.35, 0.28)).normalized()
        origin = Vector((x_off, y_approx, z_off)) + rad_out * 2.5
        direction = (target - origin).normalized()
        hit, loc, norm, idx = eval_fus.ray_cast(origin, direction)
        if hit:
            return loc + norm * offset_n, norm
        return Vector((x_off, y_approx, z_off)), rad_out

    # Classic iconic angular Boeing 737-800 6-pane "V" cockpit windshield!
    # Taller, hugging closer to the sleek Boeing brow so forehead NEVER looks bulbous!
    pane_defs_right = [
        # Front main pane (1) — sharp narrow center post, angled V hugging sill & brow
        [(16.52, 0.055, 4.14), (16.22, 0.79, 4.16), (15.50, 0.85, 4.88), (15.76, 0.06, 4.90)],
        # Side forward cheek pane (2) — sweeps cleanly around nose cheek
        [(16.16, 0.86, 4.16), (15.50, 1.45, 4.10), (14.94, 1.45, 4.82), (15.44, 0.91, 4.88)],
        # Aft sliding DV window (3) — unmistakable Boeing 737 angular rear slash!
        [(15.42, 1.51, 4.10), (14.54, 1.78, 4.16), (14.28, 1.76, 4.72), (14.86, 1.50, 4.82)],
    ]

    # Painted white structural frame backing + crisp recessed dark glossy glass panes!
    # Also draw 2 subtle wiper arms right on the front panes!
    def add_quad_projected(pts_yxz, mat_idx, offset_n=0.024, extrude_rim=0.0):
        # Dense 8x8 grid hugs convex nose curvature cleanly with ZERO white skin poke-through!
        n = 8
        # Bilinear sample across quad corners p00, p10, p11, p01
        p00, p10, p11, p01 = [Vector(p) for p in pts_yxz]
        grid = []
        norms = []
        for j in range(n + 1):
            v = j / n
            row = []
            nrow = []
            for i in range(n + 1):
                u = i / n
                pt = (p00 * (1 - u) * (1 - v) + p10 * u * (1 - v)
                      + p11 * u * v + p01 * (1 - u) * v)
                loc, nm = proj_to_fus(pt.x, pt.y, pt.z, offset_n)
                row.append(bm_cp.verts.new(loc))
                nrow.append(nm)
            grid.append(row)
            norms.append(nrow)
        for j in range(n):
            for i in range(n):
                f = bm_cp.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
                f.material_index = mat_idx

    # Dark rubber gasket bezel slightly larger/proud around each pane, glossy dark glass inside!
    def expand_quad(quad, factor=1.07):
        ctr = sum((Vector(p) for p in quad), Vector()) / len(quad)
        return [tuple(ctr + (Vector(p) - ctr) * factor) for p in quad]

    for pane in pane_defs_right:
        for side_s in (1.0, -1.0):
            qp = [(p[0], p[1] * side_s, p[2]) for p in pane]
            if side_s < 0:
                qp = [qp[1], qp[0], qp[3], qp[2]]
            # Subtle dark rubber surround bezel
            add_quad_projected(expand_quad(qp, 1.08), mat_idx=3, offset_n=0.022)
            # Glossy dark tinted cockpit glass pane
            add_quad_projected(qp, mat_idx=1, offset_n=0.030)

    # Subtle matte-black windshield wipers resting along lower edge of front 2 panes!
    for side_s in (1.0, -1.0):
        w0, _ = proj_to_fus(16.44, 0.14 * side_s, 4.29, 0.042)
        w1, _ = proj_to_fus(16.16, 0.64 * side_s, 4.44, 0.042)
        dv = (w1 - w0)
        perp = Vector((0, 0, 1)).cross(dv).normalized() * 0.016
        vw = [bm_cp.verts.new(w0 - perp), bm_cp.verts.new(w1 - perp),
              bm_cp.verts.new(w1 + perp), bm_cp.verts.new(w0 + perp)]
        bm_cp.faces.new(vw).material_index = 3

    # Subtle white painted VHF blade antennas (2 dorsal, 1 ventral) + SatCom dome fairing
    def add_blade_antenna(y_c, z_base, height, chord, sweep=0.14, up=True):
        s_dir = 1.0 if up else -1.0
        pts = [
            (-0.025, y_c + chord * 0.5, z_base),
            (-0.025, y_c - chord * 0.5, z_base),
            (-0.010, y_c - chord * 0.5 - sweep, z_base + height * s_dir),
            (-0.010, y_c + chord * 0.12 - sweep, z_base + height * s_dir),
        ]
        vl = [bm_cp.verts.new(p) for p in pts]
        vr = [bm_cp.verts.new((-p[0], p[1], p[2])) for p in pts]
        for f in [bm_cp.faces.new(vl), bm_cp.faces.new(list(reversed(vr)))]:
            f.material_index = 4
        for i in range(4):
            ni = (i + 1) % 4
            bm_cp.faces.new((vl[i], vr[i], vr[ni], vl[ni])).material_index = 4

    add_blade_antenna(9.20, 5.62, 0.42, 0.36, 0.16, up=True)
    add_blade_antenna(-3.80, 5.62, 0.34, 0.30, 0.12, up=True)
    add_blade_antenna(8.20, 1.66, 0.30, 0.28, 0.14, up=False)
    add_blade_antenna(-6.40, 1.72, 0.28, 0.26, 0.12, up=False)

    # Low-profile streamlined WiFi / SatCom hump on mid-aft upper crown!
    b_sat = bmesh.ops.create_uvsphere(bm_cp, u_segments=20, v_segments=10, radius=1.0)
    for v in b_sat["verts"]:
        v.co.x *= 0.66
        v.co.y *= 1.55
        v.co.z = max(v.co.z, 0.0) * 0.19 + 5.63
        v.co.y -= 1.80
    for f in set(f for v in b_sat["verts"] for f in v.link_faces):
        f.material_index = 4

    bmesh.ops.recalc_face_normals(bm_cp, faces=bm_cp.faces)
    tmp_cp_mesh = bpy.data.meshes.new("_tmp_cp")
    bm_cp.to_mesh(tmp_cp_mesh)
    bm_cp.free()
    # Keep flat crisp glass facets / smooth antenna blend cleanly
    tmp_cp_mesh.polygons.foreach_set("use_smooth", [True] * len(tmp_cp_mesh.polygons))
    cp_obj = bpy.data.objects.new("_tmp_cp", tmp_cp_mesh)
    bpy.context.collection.objects.link(cp_obj)
    for m in fus_obj.data.materials:
        cp_obj.data.materials.append(m)

    # Join crisp cockpit assembly into Fuselage_Main!
    bpy.ops.object.select_all(action="DESELECT")
    fus_obj.select_set(True)
    cp_obj.select_set(True)
    bpy.context.view_layer.objects.active = fus_obj
    bpy.ops.object.join()
    return fus_obj


# ---------------------------------------------------------------------------
# 4. Wings_Main (35.79m span, 25° sweep, 6° dihedral, blended winglets,
#    flap-track fairing canoes, leading-edge chrome slats) + Flaps_L / Flaps_R
# ---------------------------------------------------------------------------
def wing_section_data(x_abs):
    """Interpolated Boeing 737-800 wing geometry along span X = 1.60 .. 16.90 m."""
    # (x_abs, y_le, y_te, z_c, t_max, camber, twist_deg)
    pts = [
        (1.60,  5.76, -0.84, 2.07, 0.145, 0.020,  1.2),
        (4.75,  4.12, -1.08, 2.40, 0.128, 0.018,  0.4),
        (6.35,  3.28, -1.25, 2.57, 0.118, 0.016,  0.0),  # Trailing-edge kink!
        (10.50, 1.12, -2.02, 3.01, 0.105, 0.014, -0.9),
        (14.50,-0.96, -2.86, 3.43, 0.095, 0.012, -1.8),
        (16.90,-2.20, -3.48, 3.68, 0.090, 0.010, -2.4),
    ]
    if x_abs <= pts[0][0]:
        return pts[0][1:]
    if x_abs >= pts[-1][0]:
        return pts[-1][1:]
    for i in range(len(pts) - 1):
        if pts[i][0] <= x_abs <= pts[i + 1][0]:
            t = (x_abs - pts[i][0]) / (pts[i + 1][0] - pts[i][0])
            return tuple(pts[i][k] * (1 - t) + pts[i + 1][k] * t for k in range(1, 7))
    return pts[-1][1:]


def build_wings_and_flaps(mats):
    bm_w = bmesh.new()
    uv_w = bm_w.loops.layers.uv.new("UVMap")

    # Loft one wing side cleanly (wing main + blended winglet!)
    # mat_idx: 0 = Wing_SilverGrey, 1 = Winglet_Livery, 2 = Metal_Chrome (LE cuff)
    # Dense smooth span stations (especially across kink!) so wing skin reflects silky-smooth!
    span_xs = [1.45, 2.30, 3.20, 4.10, 4.75, 5.45, 5.95, 6.35, 6.95, 8.10, 9.40, 10.70, 12.00, 13.40, 14.80, 15.95, 16.82]
    airfoil_loop = naca_coords(t_max=0.11, camber=0.016, n_half=20)
    n_af = len(airfoil_loop)

    def make_wing_ring(x_val, y_le, chord, z_c, t_max, camber, twist_deg, cant_rad=0.0, sgn=1.0):
        ring = []
        tw = math.radians(twist_deg)
        ct, st = math.cos(tw), math.sin(tw)
        af = naca_coords(t_max=t_max, camber=camber, n_half=20)
        for cf, zf in af:
            dy = -cf * chord
            dz = zf * chord
            # Apply slight washout twist
            dy_r = dy * ct - dz * st
            dz_r = dy * st + dz * ct
            # Rotate section outward around local chord axis for curved blended winglet!
            dx_c = -dz_r * math.sin(cant_rad) * sgn
            dz_c = dz_r * math.cos(cant_rad)
            ring.append(bm_w.verts.new((x_val * sgn + dx_c, y_le + dy_r, z_c + dz_c)))
        return ring

    for sgn in (1.0, -1.0):
        rings = []
        for xa in span_xs:
            y_le, y_te, z_c, tmax, cmb, tw = wing_section_data(xa)
            rings.append(make_wing_ring(xa, y_le, y_le - y_te, z_c, tmax, cmb, tw, 0.0, sgn))

        for s_i in range(len(rings) - 1):
            r0, r1 = rings[s_i], rings[s_i + 1]
            for i in range(n_af):
                ni = (i + 1) % n_af
                verts = (r0[i], r0[ni], r1[ni], r1[i]) if sgn > 0 else (r0[i], r1[i], r1[ni], r0[ni])
                f = bm_w.faces.new(verts)
                # Leading-edge anti-ice chrome slat cuff (front 8.5% chord!)
                cf_avg = 0.5 * (airfoil_loop[i][0] + airfoil_loop[ni][0])
                f.material_index = 2 if (cf_avg < 0.085 and s_i >= 1) else 0

        # Smooth curved BLENDED WINGLET (~2.45m tall, tucked to ±17.83m so nav lights hit exact 35.79m span!)
        wl_steps = [
            (17.10, 3.74, -2.35, 1.24, 16.0),
            (17.31, 3.92, -2.50, 1.15, 38.0),
            (17.46, 4.20, -2.68, 1.05, 62.0),
            (17.58, 4.58, -2.90, 0.90, 72.0),
            (17.68, 5.10, -3.22, 0.72, 74.0),
            (17.77, 5.65, -3.55, 0.56, 74.0),
            (17.825,6.13, -3.86, 0.42, 74.0),
        ]
        wl_rings = [rings[-1]]
        wl_meta = [(16.82, 3.68, -2.20, 1.28)]
        for xw, zw, ylw, cw, cdeg in wl_steps:
            wl_rings.append(make_wing_ring(xw, ylw, cw, zw, 0.082, 0.0, 0.0, math.radians(cdeg), sgn))
            wl_meta.append((xw, zw, ylw, cw))

        for s_i in range(len(wl_rings) - 1):
            r0, r1 = wl_rings[s_i], wl_rings[s_i + 1]
            _, z0, y0, c0 = wl_meta[s_i]
            _, z1, y1, c1 = wl_meta[s_i + 1]
            for i in range(n_af):
                ni = (i + 1) % n_af
                verts = (r0[i], r0[ni], r1[ni], r1[i]) if sgn > 0 else (r0[i], r1[i], r1[ni], r0[ni])
                f = bm_w.faces.new(verts)
                f.material_index = 1  # Winglet_Livery (BOTH inside & outside!)
                for loop in f.loops:
                    co = loop.vert.co
                    # Approximate vertical progress v and chord progress u cleanly
                    vv = max(0.01, min(0.99, (co.z - 3.68) / (6.13 - 3.68)))
                    yle_est = -2.20 + vv * (-3.86 - (-2.20))
                    c_est = 1.28 + vv * (0.42 - 1.28)
                    uu = max(0.01, min(0.99, (yle_est - co.y) / max(c_est, 0.2)))
                    loop[uv_w].uv = (uu, vv)

        # Winglet top tip cap
        cap_v = wl_rings[-1] if sgn > 0 else list(reversed(wl_rings[-1]))
        bm_w.faces.new(cap_v).material_index = 1

        # ---- 3 Sleek Aerodynamic Flap-Track Fairing Canoes underneath each wing ----
        for fx_abs, f_len, f_rad in [(4.15, 2.35, 0.14), (7.10, 2.20, 0.13), (10.55, 1.85, 0.11)]:
            _, y_te, z_c, _, _, _ = wing_section_data(fx_abs)
            fc_y = y_te - 0.18
            fc_z = z_c - 0.18
            bm_c = bmesh.ops.create_uvsphere(bm_w, u_segments=14, v_segments=10, radius=1.0)
            for v in bm_c["verts"]:
                t_y = v.co.y  # -1 aft tip, +1 forward
                scale_r = f_rad * (1.0 - 0.35 * max(-t_y, 0.0))
                v.co.x = v.co.x * scale_r * 0.85 + fx_abs * sgn
                v.co.y = fc_y + t_y * f_len * 0.5
                v.co.z = fc_z + v.co.z * scale_r * 1.15
            for f in set(f for v in bm_c["verts"] for f in v.link_faces):
                f.material_index = 0

    bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces)
    wings_obj = new_mesh_obj("Wings_Main", bm_w, location=(0.0, 0.0, 0.0), smooth=True)
    wings_obj.data.materials.append(mats["Wing_SilverGrey"])
    wings_obj.data.materials.append(mats["Winglet_Livery"])
    wings_obj.data.materials.append(mats["Metal_Chrome"])

    # ---- Separate Articulated Deployed Takeoff Flaps: Flaps_L, Flaps_R (~12° downward!) ----
    def make_flap_obj(name, sgn):
        bm_f = bmesh.new()
        deflect = math.radians(12.0)  # Trailing edge droops DOWN!
        cd, sd = math.cos(deflect), math.sin(deflect)
        af_flap = naca_coords(t_max=0.11, camber=0.018, n_half=10)
        nf = len(af_flap)

        # Two crisp slotted Fowler flap panels tucked cleanly under the wing shroud!
        panels = [
            (2.10, 6.10, 1.12, 0.95),
            (6.48, 12.15, 0.88, 0.56),
        ]
        for x0, x1, c0, c1 in panels:
            rings = []
            for xa, ch in [(x0, c0), (x1, c1)]:
                _, y_te, z_c, _, _, _ = wing_section_data(xa)
                hinge_y = y_te + 0.52  # Cleanly nested under trailing-edge shroud!
                hinge_z = z_c - 0.055
                ring = []
                for cf, zf in af_flap:
                    dy = -cf * ch
                    dz = zf * ch
                    dz_r = dy * sd + dz * cd
                    dy_r = dy * cd - dz * sd
                    ring.append(bm_f.verts.new((xa * sgn, hinge_y + dy_r, hinge_z + dz_r)))
                rings.append(ring)
            r0, r1 = rings[0], rings[1]
            for i in range(nf):
                ni = (i + 1) % nf
                verts = (r0[i], r0[ni], r1[ni], r1[i]) if sgn > 0 else (r0[i], r1[i], r1[ni], r0[ni])
                bm_f.faces.new(verts)
            bm_f.faces.new(list(reversed(r0)) if sgn > 0 else r0)
            bm_f.faces.new(r1 if sgn > 0 else list(reversed(r1)))

        bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
        return new_mesh_obj(name, bm_f, location=(0.0, 0.0, 0.0), mat=mats["Wing_SilverGrey"], smooth=True)

    flaps_r = make_flap_obj("Flaps_R", 1.0)
    flaps_l = make_flap_obj("Flaps_L", -1.0)
    return wings_obj, flaps_l, flaps_r


# ---------------------------------------------------------------------------
# 5. Tail_Assembly (14.35m H-Stab + Tall Vertical Stabilizer w/ Signature
#    737-800 Dorsal Fin Fillet reaching exact Z = 12.55m!)
# ---------------------------------------------------------------------------
def build_tail(mats):
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    # mat_idx: 0 = Tail_Livery, 1 = Wing_SilverGrey (H-Stab), 2 = Metal_Chrome (LE cuff)

    # ---- Horizontal Stabilizers (Span = 14.35m -> X = ±7.175m!) ----
    af_h = naca_coords(t_max=0.105, camber=0.0, n_half=12)
    nh = len(af_h)
    h_stations = [
        (0.45, -13.25, -17.30, 4.38, 0.112),
        (2.80, -14.85, -17.95, 4.68, 0.104),
        (5.20, -16.45, -18.60, 4.98, 0.098),
        (7.175,-17.78, -19.18, 5.24, 0.092),  # Exact 14.35m H-Stab span!
    ]
    for sgn in (1.0, -1.0):
        hrings = []
        for xa, yle, yte, zc, tmax in h_stations:
            ch = yle - yte
            af_s = naca_coords(t_max=tmax, camber=0.0, n_half=12)
            ring = [bm.verts.new((xa * sgn, yle - cf * ch, zc + zf * ch)) for cf, zf in af_s]
            hrings.append(ring)
        for s_i in range(len(hrings) - 1):
            r0, r1 = hrings[s_i], hrings[s_i + 1]
            for i in range(nh):
                ni = (i + 1) % nh
                verts = (r0[i], r0[ni], r1[ni], r1[i]) if sgn > 0 else (r0[i], r1[i], r1[ni], r0[ni])
                f = bm.faces.new(verts)
                cf_avg = 0.5 * (af_h[i][0] + af_h[ni][0])
                f.material_index = 2 if (cf_avg < 0.085 and s_i >= 0) else 1
        bm.faces.new(hrings[-1] if sgn > 0 else list(reversed(hrings[-1]))).material_index = 1

    # ---- Vertical Stabilizer + Signature 737-800 Dorsal Fin Fillet ----
    # Exact fin height Z = 12.55m!
    # Stations: (z, y_le, y_te, thickness_ratio)
    v_stations = [
        (4.70,  -9.65, -18.00, 0.068),  # Embedded neatly inside upper fuselage spine!
        (5.52, -10.05, -18.12, 0.085),  # Long shallow forward dorsal fillet entry
        (5.98, -11.20, -18.25, 0.098),  # Dorsal fillet sweeps smoothly back
        (6.48, -12.38, -18.42, 0.112),  # Classic B737 kink into steep main fin!
        (7.10, -13.12, -18.60, 0.112),
        (8.40, -14.28, -18.92, 0.106),
        (9.80, -15.52, -19.28, 0.100),
        (11.15,-16.70, -19.62, 0.095),
        (12.22,-17.64, -19.90, 0.088),
        (12.55,-17.94, -19.96, 0.065),  # Exact tail height Z = 12.550m!
    ]
    af_v = naca_coords(t_max=0.10, camber=0.0, n_half=14)
    nv = len(af_v)
    vrings = []
    for z, yle, yte, tmax in v_stations:
        ch = yle - yte
        af_s = naca_coords(t_max=tmax, camber=0.0, n_half=14)
        # Note: airfoil thickness lies along X (horizontal symmetry!)
        ring = [bm.verts.new((zf * ch, yle - cf * ch, z)) for cf, zf in af_s]
        vrings.append(ring)

    TY_MIN, TY_MAX = -20.60, -9.40
    TZ_MIN, TZ_MAX = 4.25, 12.65

    def assign_tail_uv(face):
        cx = sum(v.co.x for v in face.verts) / len(face.verts)
        right_side = cx >= 0.0
        for loop in face.loops:
            co = loop.vert.co
            u = (co.y - TY_MIN) / (TY_MAX - TY_MIN)
            if not right_side:
                u = 1.0 - u
            vh = (co.z - TZ_MIN) / (TZ_MAX - TZ_MIN)
            u = max(0.004, min(0.996, u))
            vh = max(0.004, min(0.996, vh))
            v = (0.5 + 0.5 * vh) if right_side else (0.5 * vh)
            loop[uv].uv = (u, v)

    for s_i in range(len(vrings) - 1):
        r0, r1 = vrings[s_i], vrings[s_i + 1]
        for i in range(nv):
            ni = (i + 1) % nv
            f = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            cf_avg = 0.5 * (af_v[i][0] + af_v[ni][0])
            # Chrome leading-edge cuff on main fin above dorsal kink
            if cf_avg < 0.055 and s_i >= 3:
                f.material_index = 2
            else:
                f.material_index = 0
                assign_tail_uv(f)

    # Cap top tip flat at Z = 12.550m cleanly
    f_top = bm.faces.new(vrings[-1])
    f_top.material_index = 0
    assign_tail_uv(f_top)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    tail_obj = new_mesh_obj("Tail_Assembly", bm, location=(0.0, 0.0, 0.0), smooth=True)
    tail_obj.data.materials.append(mats["Tail_Livery"])
    tail_obj.data.materials.append(mats["Wing_SilverGrey"])
    tail_obj.data.materials.append(mats["Metal_Chrome"])
    return tail_obj


# ---------------------------------------------------------------------------
# 6. CFM56-7B Engines: Engine_Nacelles (flat-bottom "hamster-pouch" intake,
#    chrome inlet lip, swept pylons, dark exhaust nozzles & core plugs)
#    + Fan_L, Fan_R (24 twisted blades + glossy black spiral spinner!)
# ---------------------------------------------------------------------------
ENG_X = 4.75
ENG_Y_FAN = 5.15
ENG_Z = 1.46


def cfm_cross_section(theta, r_x, r_z_top, r_z_bot, flatten=0.0):
    """Smooth true circular turbofan nacelle contour (zero flat-bottom dent)."""
    return math.sin(theta) * r_x, math.cos(theta) * r_z_top


def build_engines(mats):
    bm_n = bmesh.new()
    uv_n = bm_n.loops.layers.uv.new("UVMap")
    # mat_idx: 0 = Nacelle_White, 1 = Metal_Chrome, 2 = Engine_IntakeLiner, 3 = Engine_DarkCore

    n_seg = 64
    for sgn in (1.0, -1.0):
        ex = ENG_X * sgn

        def assign_nacelle_uv(face):
            # Split cleanly into +X flank (top half V=0.5..1.0) vs -X flank (bot half V=0.0..0.5)
            # so DANGER / JET INTAKE reads upright & un-mirrored on ALL 4 engine sides!
            cx_local = sum(v.co.x - ex for v in face.verts) / len(face.verts)
            plus_x = cx_local >= 0.0
            for loop in face.loops:
                co = loop.vert.co
                u = (co.y - 2.80) / (5.95 - 2.80)
                if not plus_x:
                    u = 1.0 - u
                vh = (co.z - ENG_Z + 1.00) / 2.08
                u = max(0.004, min(0.996, u))
                vh = max(0.008, min(0.992, vh))
                v = (0.5 + 0.5 * vh) if plus_x else (0.5 * vh)
                loop[uv_n].uv = (u, v)

        # Ultra-smooth circular spun-aluminum chrome inlet lip + cylindrical white cowl barrel!
        prof = [
            # Inside dark acoustic barrel (from fan plane forward to throat)
            (5.04, 0.775, 0.775, 0.775, 0.00, 2),
            (5.38, 0.785, 0.785, 0.785, 0.00, 2),
            (5.68, 0.802, 0.802, 0.802, 0.00, 2),
            # Smooth rounded spun-aluminum chrome inlet lip (perfectly circular!)
            (5.86, 0.824, 0.824, 0.824, 0.00, 1),
            (5.97, 0.856, 0.856, 0.856, 0.00, 1),
            (6.04, 0.892, 0.892, 0.892, 0.00, 1),
            (6.05, 0.924, 0.924, 0.924, 0.00, 1),
            (6.00, 0.956, 0.956, 0.956, 0.00, 1),
            (5.90, 0.984, 0.984, 0.984, 0.00, 0),
            (5.76, 1.004, 1.004, 1.004, 0.00, 0),
            # Glossy white main cowl barrel (smooth circular taper aft)
            (5.32, 1.028, 1.028, 1.028, 0.00, 0),
            (4.50, 1.030, 1.030, 1.030, 0.00, 0),
            (3.62, 0.985, 0.985, 0.985, 0.00, 0),
            (2.85, 0.895, 0.895, 0.895, 0.00, 0),
            (2.48, 0.815, 0.815, 0.815, 0.00, 3),
            (2.50, 0.750, 0.750, 0.750, 0.00, 3),
            (2.70, 0.700, 0.700, 0.700, 0.00, 3),
        ]
        rings = []
        for y, rx, rzt, rzb, flt, _ in prof:
            ring = []
            for i in range(n_seg):
                th = 2.0 * math.pi * i / n_seg
                dx, dz = cfm_cross_section(th, rx, rzt, rzb, flt)
                ring.append(bm_n.verts.new((ex + dx, y, ENG_Z + dz)))
            rings.append(ring)

        for s_i in range(len(rings) - 1):
            r0, r1 = rings[s_i], rings[s_i + 1]
            m_idx = prof[s_i][5]
            for i in range(n_seg):
                ni = (i + 1) % n_seg
                f = bm_n.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
                f.material_index = m_idx
                if m_idx == 0:
                    assign_nacelle_uv(f)

        # Pitch-dark solid fan backplate facing +Y cleanly right behind fan blades!
        bp_verts = [bm_n.verts.new((ex + 0.785 * math.sin(2 * math.pi * i / n_seg),
                                    5.02,
                                    ENG_Z + 0.785 * math.cos(2 * math.pi * i / n_seg)))
                    for i in range(n_seg)]
        # Double-sided backplate (front & back face) so NEVER culled regardless of normal recalc!
        bm_n.faces.new(bp_verts).material_index = 2
        bp_back = [bm_n.verts.new((ex + 0.785 * math.sin(2 * math.pi * i / n_seg),
                                   4.98,
                                   ENG_Z + 0.785 * math.cos(2 * math.pi * i / n_seg)))
                   for i in range(n_seg)]
        bm_n.faces.new(list(reversed(bp_back))).material_index = 2
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            bm_n.faces.new((bp_verts[i], bp_verts[ni], bp_back[ni], bp_back[i])).material_index = 2

        # Inner core exhaust nozzle shroud + tapered titanium exhaust plug cone!
        core_prof = [
            (2.85, 0.62),
            (2.38, 0.56),
            (2.02, 0.49),
            (2.05, 0.43),
            (2.22, 0.36),
            (1.92, 0.31),
            (1.48, 0.16),
            (1.26, 0.025),  # Sleek center exhaust plug tip!
        ]
        crings = []
        for y, r in core_prof:
            crings.append([bm_n.verts.new((ex + r * math.sin(2 * math.pi * i / n_seg),
                                           y,
                                           ENG_Z + r * math.cos(2 * math.pi * i / n_seg)))
                           for i in range(n_seg)])
        for s_i in range(len(crings) - 1):
            r0, r1 = crings[s_i], crings[s_i + 1]
            for i in range(n_seg):
                ni = (i + 1) % n_seg
                f = bm_n.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
                f.material_index = 3  # Engine_DarkCore
        bm_n.faces.new(crings[-1]).material_index = 3

        # Aerodynamic swept close-coupled pylon connecting nacelle top to wing underside!
        # Wing at X=4.75 has Y_LE = 4.12, Y_TE = -1.08, Z_c = 2.40!
        pyl_sections = [
            # (z, y_front, y_back, half_w)
            (2.15, 5.25, 1.80, 0.24),
            (2.40, 4.95, 0.65, 0.22),
            (2.68, 4.40, 0.20, 0.18),
        ]
        af_py = naca_coords(t_max=0.14, camber=0.0, n_half=10)
        npy = len(af_py)
        prings = []
        for z, yf, yb, hw in pyl_sections:
            ch = yf - yb
            prings.append([bm_n.verts.new((ex + zf * (hw / 0.07), yf - cf * ch, z)) for cf, zf in af_py])
        for s_i in range(len(prings) - 1):
            r0, r1 = prings[s_i], prings[s_i + 1]
            for i in range(npy):
                ni = (i + 1) % npy
                f = bm_n.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
                f.material_index = 0
                for loop in f.loops:
                    loop[uv_n].uv = (0.50, 0.96)
        f_p0 = bm_n.faces.new(list(reversed(prings[0]))); f_p0.material_index = 0
        f_p1 = bm_n.faces.new(prings[-1]); f_p1.material_index = 0
        for f_p in (f_p0, f_p1):
            for loop in f_p.loops:
                loop[uv_n].uv = (0.50, 0.96)

    bmesh.ops.recalc_face_normals(bm_n, faces=bm_n.faces)
    nac_obj = new_mesh_obj("Engine_Nacelles", bm_n, location=(0.0, 0.0, 0.0), smooth=True)
    nac_obj.data.materials.append(mats["Nacelle_White"])
    nac_obj.data.materials.append(mats["Metal_Chrome"])
    nac_obj.data.materials.append(mats["Engine_IntakeLiner"])
    nac_obj.data.materials.append(mats["Engine_DarkCore"])

    # ---- Fan_L and Fan_R (24 twisted wide-chord titanium blades + white spiral spinner!) ----
    def build_fan(name, x_center):
        bm_f = bmesh.new()
        uv_f = bm_f.loops.layers.uv.new("UVMap")
        # mat_idx: 0 = Fan_Blade_Ti, 1 = Spinner_Spiral, 2 = Metal_Chrome (blade LE glint!)

        # Conical glossy black spinner with UV mapped radially for crisp white spiral!
        sp_prof = [
            (0.00, 0.275),
            (0.14, 0.245),
            (0.30, 0.185),
            (0.45, 0.105),
            (0.56, 0.032),
            (0.60, 0.004),
        ]
        n_sp = 32
        srings = []
        for dy, r in sp_prof:
            srings.append([bm_f.verts.new((r * math.sin(2 * math.pi * i / n_sp),
                                           dy,
                                           r * math.cos(2 * math.pi * i / n_sp)))
                           for i in range(n_sp)])
        for s_i in range(len(srings) - 1):
            r0, r1 = srings[s_i], srings[s_i + 1]
            v0 = 1.0 - (s_i / (len(srings) - 1))        # 1=base, 0=tip
            v1 = 1.0 - ((s_i + 1) / (len(srings) - 1))
            for i in range(n_sp):
                ni = (i + 1) % n_sp
                u0 = i / n_sp
                u1 = (i + 1) / n_sp
                f = bm_f.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
                f.material_index = 1
                f.loops[0][uv_f].uv = (u0, v0)
                f.loops[1][uv_f].uv = (u1, v0)
                f.loops[2][uv_f].uv = (u1, v1)
                f.loops[3][uv_f].uv = (u0, v1)
        f_tip = bm_f.faces.new(srings[-1])
        f_tip.material_index = 1
        for loop in f_tip.loops:
            loop[uv_f].uv = (0.5, 0.02)

        # 24 wide-chord overlapping dark titanium fan blades (authentic solid-petal CFM56 disk!)
        n_blades = 24
        for bi in range(n_blades):
            ang = 2.0 * math.pi * bi / n_blades
            ca, sa = math.cos(ang), math.sin(ang)

            def local_to_rot(rad, chord_y, thick_t):
                tx, tz = ca, -sa
                x = rad * sa + thick_t * tx
                z = rad * ca + thick_t * tz
                return Vector((x, chord_y, z))

            b_stations = [
                (0.245, 0.115, 0.011, math.radians(28.0)),
                (0.510, 0.145, 0.008, math.radians(40.0)),
                (0.772, 0.158, 0.006, math.radians(52.0)),
            ]
            brings = []
            for rad, half_ch, half_th, tw in b_stations:
                ct, st = math.cos(tw), math.sin(tw)
                pts = [
                    (half_ch, 0.0),
                    (half_ch * 0.35, half_th),
                    (-half_ch * 0.78, half_th * 0.6),
                    (-half_ch, 0.0),
                    (-half_ch * 0.78, -half_th * 0.6),
                    (half_ch * 0.35, -half_th),
                ]
                ring = []
                for py, pt in pts:
                    ry = py * ct - pt * st
                    rt = py * st + pt * ct
                    ring.append(bm_f.verts.new(local_to_rot(rad, ry + 0.02, rt)))
                brings.append(ring)
            for s_i in range(len(brings) - 1):
                r0, r1 = brings[s_i], brings[s_i + 1]
                for i in range(6):
                    ni = (i + 1) % 6
                    f = bm_f.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
                    # Only thin leading-edge tip gleam gets titanium-silver edge!
                    f.material_index = 2 if (i == 0 and s_i == 1) else 0
            bm_f.faces.new(brings[-1]).material_index = 0

        bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
        obj = new_mesh_obj(name, bm_f, location=(x_center, ENG_Y_FAN, ENG_Z), smooth=True)
        obj.data.materials.append(mats["Fan_Blade_Ti"])
        obj.data.materials.append(mats["Spinner_Spiral"])
        obj.data.materials.append(mats["Metal_Chrome"])
        return obj

    fan_r = build_fan("Fan_R", ENG_X)
    fan_l = build_fan("Fan_L", -ENG_X)
    return nac_obj, fan_l, fan_r


# ---------------------------------------------------------------------------
# 7. Landing Gear & Articulated Doors (Strict Z = 0.000m ground contact!)
#    - Gear_Nose pivot (0.0, +13.06, 1.85) -> child Wheels_Nose (0, 0, -1.51)
#    - Gear_Main_L/R pivot (±2.855, 0.0, 2.05) -> child Wheels_MLG_L/R (0, 0, -1.49)
#    - GearDoors_Nose
# ---------------------------------------------------------------------------
def add_cylinder_between(bm, p0, p1, r0, r1=None, segs=16, mat_idx=0):
    if r1 is None:
        r1 = r0
    p0, p1 = Vector(p0), Vector(p1)
    vec = p1 - p0
    length = vec.length
    if length < 1e-5:
        return
    z_axis = vec.normalized()
    up_ref = Vector((1, 0, 0)) if abs(z_axis.z) > 0.9 else Vector((0, 0, 1))
    x_axis = z_axis.cross(up_ref).normalized()
    y_axis = z_axis.cross(x_axis).normalized()
    ring0 = []
    ring1 = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        dir_v = x_axis * ca + y_axis * sa
        ring0.append(bm.verts.new(p0 + dir_v * r0))
        ring1.append(bm.verts.new(p1 + dir_v * r1))
    for i in range(segs):
        ni = (i + 1) % segs
        f = bm.faces.new((ring0[i], ring0[ni], ring1[ni], ring1[i]))
        f.material_index = mat_idx
    bm.faces.new(list(reversed(ring0))).material_index = mat_idx
    bm.faces.new(ring1).material_index = mat_idx


def build_grooved_tire_pair(bm, half_spacing, outer_r, tire_w, rim_r, n_circ=40):
    """Creates a realistic dual grooved rubber tire + machined aluminum rim wheel pair along X axis."""
    # mat_idx: 0 = Tire_Rubber, 1 = Wheel_Rim, 2 = Engine_DarkCore (brake rotor!)
    for sgn in (-1.0, 1.0):
        cx = half_spacing * sgn
        # Tire profile in (x_local, radius) — rounded sidewalls + 3 subtle circumferential grooves!
        prof = [
            (-tire_w * 0.50, rim_r),
            (-tire_w * 0.52, rim_r + (outer_r - rim_r) * 0.45),
            (-tire_w * 0.46, outer_r - 0.015),
            (-tire_w * 0.34, outer_r),
            (-tire_w * 0.20, outer_r),
            (-tire_w * 0.17, outer_r - 0.014),  # groove 1
            (-tire_w * 0.13, outer_r),
            (-tire_w * 0.03, outer_r),
            ( 0.00,          outer_r - 0.014),  # center groove
            ( tire_w * 0.03, outer_r),
            ( tire_w * 0.13, outer_r),
            ( tire_w * 0.17, outer_r - 0.014),  # groove 3
            ( tire_w * 0.20, outer_r),
            ( tire_w * 0.34, outer_r),
            ( tire_w * 0.46, outer_r - 0.015),
            ( tire_w * 0.52, rim_r + (outer_r - rim_r) * 0.45),
            ( tire_w * 0.50, rim_r),
        ]
        rings = []
        for lx, rr in prof:
            rings.append([bm.verts.new((cx + lx, rr * math.sin(2 * math.pi * i / n_circ),
                                        rr * math.cos(2 * math.pi * i / n_circ)))
                          for i in range(n_circ)])
        for s_i in range(len(rings) - 1):
            r0, r1 = rings[s_i], rings[s_i + 1]
            for i in range(n_circ):
                ni = (i + 1) % n_circ
                f = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
                f.material_index = 0

        # Recessed aluminum rims + brake hub cap on both outer & inner faces!
        for face_s in (-1.0, 1.0):
            r_out = bm.verts.new((cx + face_s * tire_w * 0.30, 0.0, 0.0))
            rim_outer = [bm.verts.new((cx + face_s * tire_w * 0.44,
                                       rim_r * math.sin(2 * math.pi * i / n_circ),
                                       rim_r * math.cos(2 * math.pi * i / n_circ)))
                         for i in range(n_circ)]
            rim_inner = [bm.verts.new((cx + face_s * tire_w * 0.24,
                                       rim_r * 0.68 * math.sin(2 * math.pi * i / n_circ),
                                       rim_r * 0.68 * math.cos(2 * math.pi * i / n_circ)))
                         for i in range(n_circ)]
            rim_hub = [bm.verts.new((cx + face_s * tire_w * 0.36,
                                     rim_r * 0.32 * math.sin(2 * math.pi * i / n_circ),
                                     rim_r * 0.32 * math.cos(2 * math.pi * i / n_circ)))
                       for i in range(n_circ)]
            for i in range(n_circ):
                ni = (i + 1) % n_circ
                bm.faces.new((rim_outer[i], rim_outer[ni], rim_inner[ni], rim_inner[i])).material_index = 1
                bm.faces.new((rim_inner[i], rim_inner[ni], rim_hub[ni], rim_hub[i])).material_index = 1
                bm.faces.new((rim_hub[i], rim_hub[ni], r_out)).material_index = 2
            # Close rim outer lip to tire bead cleanly
            bead = rings[-1] if face_s > 0 else rings[0]
            for i in range(n_circ):
                ni = (i + 1) % n_circ
                bm.faces.new((bead[i], bead[ni], rim_outer[ni], rim_outer[i])).material_index = 1

    # Horizontal axle spindle connecting both wheels
    add_cylinder_between(bm, (-half_spacing, 0, 0), (half_spacing, 0, 0), rim_r * 0.24, segs=16, mat_idx=2)


def build_landing_gear(mats):
    # ---- 1. NOSE LANDING GEAR (NLG wheelbase Y = +13.06m!) ----
    nlg_pivot = Vector((0.0, 13.06, 1.85))
    nlg_axle_z = 0.34
    bm_ng = bmesh.new()
    # mat_idx: 0 = Gear_White, 1 = Metal_Chrome, 2 = Engine_DarkCore, 3 = Light_Landing
    # Local coordinates relative to nlg_pivot (0, 13.06, 1.85)!
    add_cylinder_between(bm_ng, (0, 0, 0.05), (0, 0, -0.92), 0.11, 0.105, segs=18, mat_idx=0)  # Upper oleo barrel
    add_cylinder_between(bm_ng, (0, 0, -0.90), (0, 0, -1.51), 0.072, 0.072, segs=18, mat_idx=1) # Chrome piston!
    add_cylinder_between(bm_ng, (0, 0, -0.82), (0, 0, -0.96), 0.135, 0.135, segs=16, mat_idx=0) # Steering collar
    # Aft torque links (scissors)
    add_cylinder_between(bm_ng, (0, -0.10, -0.92), (0, -0.26, -1.19), 0.028, 0.028, segs=10, mat_idx=0)
    add_cylinder_between(bm_ng, (0, -0.26, -1.19), (0, -0.08, -1.44), 0.028, 0.028, segs=10, mat_idx=0)
    # Forward drag brace rod going up into nose bay
    add_cylinder_between(bm_ng, (0, 0.06, -0.58), (0, 0.72, 0.02), 0.042, 0.042, segs=12, mat_idx=0)
    # Twin steering hydraulic cylinders
    for sgn in (-1.0, 1.0):
        add_cylinder_between(bm_ng, (0.14 * sgn, -0.06, -0.60), (0.11 * sgn, 0.06, -0.92), 0.024, 0.024, segs=10, mat_idx=2)
    # Twin taxi/landing light housing + glowing emissive lenses mounted on forward strut!
    add_cylinder_between(bm_ng, (-0.11, 0.12, -0.82), (0.11, 0.12, -0.82), 0.055, 0.055, segs=12, mat_idx=0)
    for lx in (-0.065, 0.065):
        add_cylinder_between(bm_ng, (lx, 0.14, -0.82), (lx, 0.19, -0.82), 0.048, 0.048, segs=16, mat_idx=2)
        add_cylinder_between(bm_ng, (lx, 0.185, -0.82), (lx, 0.205, -0.82), 0.040, 0.036, segs=16, mat_idx=3)

    bmesh.ops.recalc_face_normals(bm_ng, faces=bm_ng.faces)
    gear_nose = new_mesh_obj("Gear_Nose", bm_ng, location=nlg_pivot, smooth=True)
    gear_nose.data.materials.append(mats["Gear_White"])
    gear_nose.data.materials.append(mats["Metal_Chrome"])
    gear_nose.data.materials.append(mats["Engine_DarkCore"])
    gear_nose.data.materials.append(mats["Light_Landing"])

    # Child Wheels_Nose pivoted strictly at axle (0, 13.06, 0.34) -> lowest point Z = 0.000m!
    bm_wn = bmesh.new()
    build_grooved_tire_pair(bm_wn, half_spacing=0.19, outer_r=0.34, tire_w=0.19, rim_r=0.165, n_circ=36)
    bmesh.ops.recalc_face_normals(bm_wn, faces=bm_wn.faces)
    wheels_nose = new_mesh_obj("Wheels_Nose", bm_wn,
                               location=(0.0, 0.0, nlg_axle_z - nlg_pivot.z),
                               parent=gear_nose, smooth=True)
    wheels_nose.data.materials.append(mats["Tire_Rubber"])
    wheels_nose.data.materials.append(mats["Wheel_Rim"])
    wheels_nose.data.materials.append(mats["Engine_DarkCore"])

    # ---- Nose Gear Doors (GearDoors_Nose) — sleek compact tapered bay panels! ----
    bm_gd = bmesh.new()
    for sgn in (-1.0, 1.0):
        pts = [
            (0.42 * sgn, 12.92, 1.66),
            (0.42 * sgn, 14.32, 1.66),
            (0.49 * sgn, 14.22, 1.24),
            (0.49 * sgn, 13.02, 1.26),
        ]
        b = [bm_gd.verts.new(p) for p in pts]
        b_in = [bm_gd.verts.new((p[0] - 0.028 * sgn, p[1], p[2])) for p in pts]
        bm_gd.faces.new(b if sgn > 0 else list(reversed(b))).material_index = 0
        bm_gd.faces.new(list(reversed(b_in)) if sgn > 0 else b_in).material_index = 1
        for i in range(4):
            ni = (i + 1) % 4
            bm_gd.faces.new((b[i], b[ni], b_in[ni], b_in[i])).material_index = 1
    bmesh.ops.recalc_face_normals(bm_gd, faces=bm_gd.faces)
    gear_doors = new_mesh_obj("GearDoors_Nose", bm_gd, location=(0.0, 0.0, 0.0), smooth=False)
    gear_doors.data.materials.append(mats["Wing_SilverGrey"])
    gear_doors.data.materials.append(mats["Gear_White"])

    # ---- 2. MAIN LANDING GEAR (MLG track = 5.71m -> X = ±2.855m, Y = 0.0m!) ----
    mlg_objs = []
    for side_name, sgn in (("R", 1.0), ("L", -1.0)):
        pivot = Vector((2.855 * sgn, 0.0, 2.05))
        axle_z = 0.56
        bm_m = bmesh.new()
        # Local coords relative to (±2.855, 0.0, 2.05)!
        add_cylinder_between(bm_m, (0, 0, 0.08), (0, 0, -0.88), 0.145, 0.135, segs=20, mat_idx=0)  # Upper oleo barrel
        add_cylinder_between(bm_m, (0, 0, -0.85), (0, 0, -1.49), 0.095, 0.095, segs=20, mat_idx=1) # Chrome piston!
        # Heavy lower fork / axle sleeve
        add_cylinder_between(bm_m, (-0.12, 0, -1.49), (0.12, 0, -1.49), 0.125, 0.125, segs=16, mat_idx=0)
        # Diagonal side brace reaching inward & upward into wing-root trunnion!
        add_cylinder_between(bm_m, (0, 0, -0.92), (-0.82 * sgn, 0.0, -0.05), 0.058, 0.058, segs=12, mat_idx=0)
        add_cylinder_between(bm_m, (-0.82 * sgn, 0.0, -0.05), (-1.28 * sgn, 0.0, 0.05), 0.052, 0.052, segs=12, mat_idx=0)
        # Secondary aft drag strut
        add_cylinder_between(bm_m, (0, -0.08, -0.68), (-0.60 * sgn, 0.58, 0.02), 0.044, 0.044, segs=12, mat_idx=0)
        # Aft torque links (scissors)
        add_cylinder_between(bm_m, (0, -0.14, -0.88), (0, -0.34, -1.16), 0.036, 0.036, segs=10, mat_idx=0)
        add_cylinder_between(bm_m, (0, -0.34, -1.16), (0, -0.14, -1.44), 0.036, 0.036, segs=10, mat_idx=0)
        # Outer gear fairing door shield mounted outboard of upper strut!
        d_pts = [
            (0.18 * sgn,  0.26,  0.04),
            (0.18 * sgn, -0.28,  0.04),
            (0.22 * sgn, -0.24, -0.98),
            (0.22 * sgn,  0.22, -0.98),
        ]
        dv_out = [bm_m.verts.new(p) for p in d_pts]
        dv_in = [bm_m.verts.new((p[0] - 0.035 * sgn, p[1], p[2])) for p in d_pts]
        bm_m.faces.new(dv_out if sgn > 0 else list(reversed(dv_out))).material_index = 0
        bm_m.faces.new(list(reversed(dv_in)) if sgn > 0 else dv_in).material_index = 0
        for i in range(4):
            ni = (i + 1) % 4
            bm_m.faces.new((dv_out[i], dv_out[ni], dv_in[ni], dv_in[i])).material_index = 0

        bmesh.ops.recalc_face_normals(bm_m, faces=bm_m.faces)
        g_obj = new_mesh_obj(f"Gear_Main_{side_name}", bm_m, location=pivot, smooth=True)
        g_obj.data.materials.append(mats["Gear_White"])
        g_obj.data.materials.append(mats["Metal_Chrome"])

        # Child Wheels_MLG_L / Wheels_MLG_R pivoted at (±2.855, 0.0, 0.56) -> tire bottom strictly Z = 0.000m!
        bm_wm = bmesh.new()
        build_grooved_tire_pair(bm_wm, half_spacing=0.31, outer_r=0.56, tire_w=0.36, rim_r=0.275, n_circ=44)
        bmesh.ops.recalc_face_normals(bm_wm, faces=bm_wm.faces)
        w_obj = new_mesh_obj(f"Wheels_MLG_{side_name}", bm_wm,
                             location=(0.0, 0.0, axle_z - pivot.z),
                             parent=g_obj, smooth=True)
        w_obj.data.materials.append(mats["Tire_Rubber"])
        w_obj.data.materials.append(mats["Wheel_Rim"])
        w_obj.data.materials.append(mats["Engine_DarkCore"])
        mlg_objs.append((g_obj, w_obj))

    return gear_nose, wheels_nose, gear_doors, mlg_objs


# ---------------------------------------------------------------------------
# 8. Lights_Aviation (Distinct Emissive Materials!)
# ---------------------------------------------------------------------------
def build_lights(mats):
    bm = bmesh.new()
    # mat_idx: 0=Light_Landing, 1=Light_Strobe, 2=Light_Beacon, 3=Light_Nav_Red, 4=Light_Nav_Green

    def add_lamp(pos, rx, ry, rz, mat_idx):
        b = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=1.0)
        for v in b["verts"]:
            v.co.x = v.co.x * rx + pos[0]
            v.co.y = v.co.y * ry + pos[1]
            v.co.z = v.co.z * rz + pos[2]
        for f in set(f for v in b["verts"] for f in v.link_faces):
            f.material_index = mat_idx

    # Wing-root bright white landing lights (inboard LE fairings)
    add_lamp(( 2.40,  5.36, 2.16), 0.13, 0.09, 0.08, 0)
    add_lamp((-2.40,  5.36, 2.16), 0.13, 0.09, 0.08, 0)
    # Subtle flush wingtip nav & strobe lenses at outer wingtip elbow (exact 35.790m span!)
    add_lamp((-17.855, -3.96, 6.08), 0.038, 0.062, 0.038, 3)  # Red tip tiny nav accent
    add_lamp(( 17.855, -3.96, 6.08), 0.038, 0.062, 0.038, 4)  # Green tip tiny nav accent
    add_lamp((-16.90, -2.26, 3.68), 0.068, 0.095, 0.058, 3)   # Left wingtip elbow Nav Red
    add_lamp(( 16.90, -2.26, 3.68), 0.068, 0.095, 0.058, 4)   # Right wingtip elbow Nav Green
    # White strobe lights (outboard wingtip trailing lens + tailcone APU tip exact Y=-20.51m!)
    add_lamp((-16.94, -3.48, 3.68), 0.055, 0.075, 0.052, 1)
    add_lamp(( 16.94, -3.48, 3.68), 0.055, 0.075, 0.052, 1)
    add_lamp((  0.00, -20.445, 4.50), 0.065, 0.065, 0.065, 1)  # Exact tail length 39.47m!
    # Red anti-collision beacons (top fuselage crown + belly!)
    add_lamp((  0.00,   4.80, 5.71), 0.088, 0.11, 0.085, 2)
    add_lamp((  0.00,   1.60, 1.44), 0.082, 0.10, 0.075, 2)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = new_mesh_obj("Lights_Aviation", bm, location=(0.0, 0.0, 0.0), smooth=True)
    obj.data.materials.append(mats["Light_Landing"])
    obj.data.materials.append(mats["Light_Strobe"])
    obj.data.materials.append(mats["Light_Beacon"])
    obj.data.materials.append(mats["Light_Nav_Red"])
    obj.data.materials.append(mats["Light_Nav_Green"])
    return obj


# ---------------------------------------------------------------------------
# 9. Studio Render Rig (BLENDER_EEVEE) & 5 Verification Views
# ---------------------------------------------------------------------------
def setup_studio_and_render():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    # Bright crisp aviation studio sky gradient with richer blue upper dome so chrome & clearcoat POP!
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    if bpy.app.version < (5, 0, 0):
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.78
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.14, 0.18, 0.24, 1.0)
    ramp.color_ramp.elements[1].position = 0.58
    ramp.color_ramp.elements[1].color = (0.50, 0.62, 0.78, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Clean matte studio apron plane strictly at Z = 0.000m (NOT exported!)
    bm_fl = bmesh.new()
    bmesh.ops.create_grid(bm_fl, x_segments=1, y_segments=1, size=140.0)
    floor_mat = make_simple_mat("_StudioFloor", (0.18, 0.20, 0.24), metallic=0.0, roughness=0.86)
    floor = new_mesh_obj("_StudioFloor", bm_fl, location=(0.0, 0.0, 0.0), mat=floor_mat, smooth=False)

    # Crisp 3-point sunlight + fill + rim lighting (balanced so white paint never blows out!)
    studio_objs = [floor]
    def add_sun(name, rot_deg, energy, color, angle_deg=2.2):
        ld = bpy.data.lights.new(name, type="SUN")
        ld.energy = energy
        ld.color = color
        ld.angle = math.radians(angle_deg)
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
        studio_objs.append(lo)

    add_sun("_KeySun", (50, 0, -42), 2.75, (1.0, 0.97, 0.92), angle_deg=1.6)
    add_sun("_FillSun", (68, 0, 132), 0.95, (0.76, 0.88, 1.0), angle_deg=8.0)
    add_sun("_RimSun", (32, 0, 175), 0.95, (0.94, 0.97, 1.0), angle_deg=4.0)

    # Gentle lower bounce area light so gear & fan spiral stay crisp without washing out intake!
    ld_b = bpy.data.lights.new("_GearBounce", type="AREA")
    ld_b.energy = 1100.0
    ld_b.size = 16.0
    ld_b.color = (0.92, 0.96, 1.0)
    lo_b = bpy.data.objects.new("_GearBounce", ld_b)
    bpy.context.collection.objects.link(lo_b)
    lo_b.location = (9.5, 16.0, 0.85)
    lo_b.rotation_euler = (Vector((3.5, 4.0, 1.2)) - lo_b.location).to_track_quat("-Z", "Y").to_euler()
    studio_objs.append(lo_b)

    cam_d = bpy.data.cameras.new("_StudioCam")
    cam_d.clip_start = 0.1
    cam_d.clip_end = 500.0
    cam = bpy.data.objects.new("_StudioCam", cam_d)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    studio_objs.append(cam)

    # Color management: crisp AgX neutral punch
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.05

    shots = [
        ("front_3q.png",            (28.0, 31.0,  9.2), (0.0,  0.5, 4.2), 38.0),
        ("side.png",                (60.0, -0.8,  5.6), (0.0, -0.8, 5.0), 44.0),
        ("rear_3q.png",             (-29.0, -31.0, 10.5), (0.0, -1.5, 4.6), 38.0),
        ("front.png",               (0.0,  46.0,  4.8), (0.0,  0.0, 4.8), 45.0),
        ("engine_gear_closeup.png", (10.2, 12.6,  1.65), (3.6,  4.2, 1.15), 42.0),
    ]
    for fname, loc, tgt, lens in shots:
        cam.location = Vector(loc)
        cam_d.lens = lens
        direction = Vector(tgt) - cam.location
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(RENDER_DIR, fname)
        bpy.ops.render.render(write_still=True)
        print("RENDERED", fname)

    # Remove studio rig cleanly before GLB export!
    for o in studio_objs:
        bpy.data.objects.remove(o, do_unlink=True)


# ---------------------------------------------------------------------------
# 10. Verification Statistics & GLB Export + Binary JSON Chunk Check
# ---------------------------------------------------------------------------
def compute_stats_and_export(aircraft_objs):
    deps = bpy.context.evaluated_depsgraph_get()
    xs, ys, zs = [], [], []
    print("\n=== AIRCRAFT NODE SUMMARY (Blender Z-up, Nose +Y) ===")
    total_tris = 0
    for obj in aircraft_objs:
        ev = obj.evaluated_get(deps)
        mesh = ev.to_mesh()
        mesh.calc_loop_triangles()
        tris = len(mesh.loop_triangles)
        total_tris += tris
        m_w = obj.matrix_world
        oxs, oys, ozs = [], [], []
        for v in mesh.vertices:
            w = m_w @ v.co
            xs.append(w.x); ys.append(w.y); zs.append(w.z)
            oxs.append(w.x); oys.append(w.y); ozs.append(w.z)
        ev.to_mesh_clear()
        p_name = obj.parent.name if obj.parent else "ROOT"
        print(f"  {obj.name:<16} parent={p_name:<12} loc={tuple(round(c,3) for c in obj.location)} "
              f"tris={tris:<6} z=[{min(ozs):.4f}, {max(ozs):.4f}]")

    print(f"TOTAL TRIS: {total_tris}")
    print(f"BBOX X: [{min(xs):.4f}, {max(xs):.4f}]  span={max(xs)-min(xs):.4f} m (target 35.79)")
    print(f"BBOX Y: [{min(ys):.4f}, {max(ys):.4f}]  len ={max(ys)-min(ys):.4f} m (target 39.47)")
    print(f"BBOX Z: [{min(zs):.4f}, {max(zs):.4f}]  hgt ={max(zs)-min(zs):.4f} m (target 12.55)")

    # Key attachment coordinates in BOTH Blender Z-up AND Three.js Y-up (X, Z, -Y)
    def to_three(p):
        return (round(p[0], 3), round(p[2], 3), round(-p[1], 3))
    print("\n=== KEY COORDINATES (Blender Z-up -> Three.js Y-up X,Z,-Y) ===")
    for label, pt in [
        ("Engine_R_Exhaust_Lip",  ( ENG_X, 2.02, ENG_Z)),
        ("Engine_R_Exhaust_Plug", ( ENG_X, 1.26, ENG_Z)),
        ("Engine_L_Exhaust_Lip",  (-ENG_X, 2.02, ENG_Z)),
        ("Engine_L_Exhaust_Plug", (-ENG_X, 1.26, ENG_Z)),
        ("Gear_Nose_Pivot",       (0.0, 13.06, 1.85)),
        ("Gear_Nose_Axle",        (0.0, 13.06, 0.34)),
        ("Gear_Nose_Contact",     (0.0, 13.06, 0.00)),
        ("Light_Landing_Nose_L",  (-0.065, 13.265, 1.03)),
        ("Light_Landing_Nose_R",  ( 0.065, 13.265, 1.03)),
        ("Light_Landing_Wing_L",  (-2.40,  5.36, 2.16)),
        ("Light_Landing_Wing_R",  ( 2.40,  5.36, 2.16)),
    ]:
        print(f"  {label:<24} Blender={pt}  ThreeJS={to_three(pt)}")

    bpy.ops.object.select_all(action="DESELECT")
    for obj in aircraft_objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = aircraft_objs[0]

    bpy.ops.export_scene.gltf(
        filepath=GLB_PATH,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
    )
    print(f"EXPORTED GLB: {GLB_PATH} ({os.path.getsize(GLB_PATH) / (1024*1024):.2f} MB)")

    # Verify GLB header JSON nodes & embedded images!
    with open(GLB_PATH, "rb") as f:
        magic, ver, length = struct.unpack("<III", f.read(12))
        clen, ctype = struct.unpack("<II", f.read(8))
        j = json.loads(f.read(clen).decode("utf-8"))
    print("\n=== GLB VERIFICATION ===")
    print("Nodes:", [(n.get("name"), [round(x, 3) for x in n.get("translation", [0,0,0])], n.get("children"))
                     for n in j.get("nodes", [])])
    print("Materials:", [m.get("name") for m in j.get("materials", [])])
    print("Images packed:", len(j.get("images", [])), "bufferViews:",
          [img.get("name") or img.get("mimeType") for img in j.get("images", [])])


def main():
    clear_scene()
    tex_dir = os.path.join(tempfile.gettempdir(), "garuda_b738_tex")
    generate_textures(tex_dir)

    mats = {
        "Fuselage_Livery": make_textured_pbr_mat(
            "Fuselage_Livery",
            os.path.join(tex_dir, "garuda_fuselage_bc.png"),
            os.path.join(tex_dir, "garuda_fuselage_orm.png"),
            normal_path=os.path.join(tex_dir, "garuda_fuselage_norm.png"),
            normal_strength=0.25,
            coat=0.88, coat_rough=0.05,
        ),
        "Tail_Livery": make_textured_pbr_mat(
            "Tail_Livery",
            os.path.join(tex_dir, "garuda_tail_bc.png"),
            os.path.join(tex_dir, "garuda_tail_orm.png"),
            coat=0.88, coat_rough=0.05,
        ),
        "Winglet_Livery": make_textured_pbr_mat(
            "Winglet_Livery",
            os.path.join(tex_dir, "garuda_winglet_bc.png"),
            os.path.join(tex_dir, "garuda_winglet_orm.png"),
            coat=0.88, coat_rough=0.05,
        ),
        "Spinner_Spiral": make_textured_pbr_mat(
            "Spinner_Spiral",
            os.path.join(tex_dir, "garuda_spinner_bc.png"),
            None, roughness=0.14, metallic=0.05, coat=0.90, coat_rough=0.04,
        ),
        "Wing_SilverGrey": make_simple_mat("Wing_SilverGrey", (0.76, 0.80, 0.85), metallic=0.22, roughness=0.25, coat=0.35),
        "Nacelle_White": make_textured_pbr_mat(
            "Nacelle_White",
            os.path.join(tex_dir, "garuda_nacelle_bc.png"),
            None, roughness=0.17, metallic=0.04, coat=0.85, coat_rough=0.055,
        ),
        "Metal_Chrome": make_simple_mat("Metal_Chrome", (0.90, 0.92, 0.95), metallic=1.0, roughness=0.075),
        "Engine_DarkCore": make_simple_mat("Engine_DarkCore", (0.20, 0.23, 0.28), metallic=0.90, roughness=0.25),
        "Engine_IntakeLiner": make_simple_mat("Engine_IntakeLiner", (0.032, 0.036, 0.044), metallic=0.05, roughness=0.92),
        "Fan_Blade_Ti": make_simple_mat("Fan_Blade_Ti", (0.065, 0.075, 0.095), metallic=0.82, roughness=0.30),
        "Gear_White": make_simple_mat("Gear_White", (0.86, 0.88, 0.90), metallic=0.05, roughness=0.30),
        "Tire_Rubber": make_simple_mat("Tire_Rubber", (0.055, 0.06, 0.07), metallic=0.0, roughness=0.84),
        "Wheel_Rim": make_simple_mat("Wheel_Rim", (0.68, 0.72, 0.76), metallic=0.88, roughness=0.26),
        "Wheel_Well_Dark": make_simple_mat("Wheel_Well_Dark", (0.045, 0.05, 0.06), metallic=0.1, roughness=0.90),
        "Cockpit_Glass": make_simple_mat("Cockpit_Glass", (0.015, 0.03, 0.05), metallic=0.12, roughness=0.04, coat=1.0, coat_rough=0.02),
        "Light_Landing": make_simple_mat("Light_Landing", (1.0, 0.97, 0.88), emit_color=(1.0, 0.97, 0.88), emit_strength=18.0),
        "Light_Strobe": make_simple_mat("Light_Strobe", (0.94, 0.97, 1.0), emit_color=(0.94, 0.97, 1.0), emit_strength=22.0),
        "Light_Beacon": make_simple_mat("Light_Beacon", (1.0, 0.06, 0.04), emit_color=(1.0, 0.06, 0.04), emit_strength=16.0),
        "Light_Nav_Red": make_simple_mat("Light_Nav_Red", (1.0, 0.05, 0.05), emit_color=(1.0, 0.05, 0.05), emit_strength=12.0),
        "Light_Nav_Green": make_simple_mat("Light_Nav_Green", (0.05, 1.0, 0.25), emit_color=(0.05, 1.0, 0.25), emit_strength=12.0),
    }

    fus = build_fuselage(mats)
    wings, flaps_l, flaps_r = build_wings_and_flaps(mats)
    tail = build_tail(mats)
    nac, fan_l, fan_r = build_engines(mats)
    gear_nose, wheels_nose, gear_doors, mlg_objs = build_landing_gear(mats)
    lights = build_lights(mats)

    aircraft_objs = [
        fus, wings, flaps_l, flaps_r, tail, nac, fan_l, fan_r,
        gear_nose, wheels_nose, gear_doors,
        mlg_objs[0][0], mlg_objs[0][1], mlg_objs[1][0], mlg_objs[1][1],
        lights,
    ]

    setup_studio_and_render()
    compute_stats_and_export(aircraft_objs)


if __name__ == "__main__":
    main()
