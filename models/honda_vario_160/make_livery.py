"""Honda Vario 160 ABS (2024 Grande Matte White) — High-resolution PBR & Decal Atlas Generator.

Uses the official rasterized Honda SVG logos from refs/png/ plus 2x-supersampled vector artwork.
Outputs in textures/:
  decals.png          4096x4096 RGBA atlas with 10px edge color bleed
  decals.json         name -> [u0, v0, u1, v1, aspect] (v up, Blender convention)
  display.png         1024x512 authentic Vario 160 full-digital negative-LCD speedometer
  tyre_f.png / _n.png 2048x2048 IRC SCT-006 100/80-14 sidewall albedo & bump normal
  tyre_r.png / _n.png 2048x2048 IRC SCT-007 120/70-14 sidewall albedo & bump normal
  tread.png / _n.png  1024x1024 sport-scooter directional lightning-groove tread
  rotor.png / _n.png  1024x1024 brushed stainless brake rotor with cooling holes & dark inner hat
  seat_leather.png/_n 512x512 matte charcoal grain automotive leather
  deck_grip.png / _n  512x512 geometric diamond anti-slip polypropylene deck pattern
  _preview_decals.png contact preview on dark slate background
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
REFS = HERE / "refs" / "png"
OUT = HERE / "textures"
OUT.mkdir(parents=True, exist_ok=True)
FD = "C:/Windows/Fonts/"

# Palette
WHITE = (244, 246, 248)
BLACK = (18, 20, 24)
GOLD_HI = (232, 206, 146)
GOLD_MID = (192, 158, 92)
GOLD_SHAD = (118, 92, 46)
SILVER_HI = (228, 232, 236)
SILVER_MID = (158, 165, 174)
CYAN = (96, 224, 255)
AMBER = (255, 172, 24)
GREEN = (64, 232, 128)
RED = (226, 38, 44)
BLUE_HI = (68, 164, 255)


def font(name: str, px: int) -> ImageFont.FreeTypeFont:
    for cand in (name, "arialbd.ttf", "segoeuib.ttf", "arial.ttf"):
        p = Path(FD) / cand
        if p.exists():
            return ImageFont.truetype(str(p), px)
    return ImageFont.load_default()


def crop_alpha(im: Image.Image, pad: int = 4) -> Image.Image:
    im = im.convert("RGBA")
    bbox = im.getbbox()
    if not bbox:
        return im
    x0, y0, x1, y1 = bbox
    return im.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad)))


def recolor(im: Image.Image, rgb: tuple[int, int, int]) -> Image.Image:
    arr = np.array(im.convert("RGBA"))
    out = np.zeros_like(arr)
    out[..., :3] = rgb
    out[..., 3] = arr[..., 3]
    return Image.fromarray(out)


def gradient_recolor(im: Image.Image, top_rgb, bot_rgb) -> Image.Image:
    arr = np.array(im.convert("RGBA"))
    h = arr.shape[0]
    t = np.linspace(0.0, 1.0, h)[:, None, None]
    grad = np.array(top_rgb)[None, None, :] * (1.0 - t) + np.array(bot_rgb)[None, None, :] * t
    out = np.zeros_like(arr)
    out[..., :3] = np.clip(grad, 0, 255).astype(np.uint8)
    out[..., 3] = arr[..., 3]
    return Image.fromarray(out)


def metallic_bevel(im: Image.Image, hi_rgb, mid_rgb, shad_rgb, offset=5) -> Image.Image:
    """Create crisp 3D-shaded metallic emblem look from an RGBA silhouette."""
    base = gradient_recolor(im, hi_rgb, mid_rgb)
    alpha = base.split()[3]
    shadow = recolor(im, shad_rgb)
    canvas = Image.new("RGBA", (base.width + offset * 2, base.height + offset * 2), (0, 0, 0, 0))
    canvas.alpha_composite(shadow, (offset + 3, offset + 4))
    # subtle highlight rim on upper-left
    rim = recolor(im, (250, 246, 232))
    rim_a = rim.split()[3].point(lambda p: int(p * 0.45))
    rim.putalpha(rim_a)
    canvas.alpha_composite(rim, (offset - 1, offset - 1))
    canvas.alpha_composite(base, (offset, offset))
    return crop_alpha(canvas, pad=6)


def draw_text(txt: str, fname: str, color, h: int = 240, spacing: float = 0.0, shear: float = 0.0, stretch: float = 1.0, stroke: int = 0) -> Image.Image:
    f = font(fname, h)
    pad_w = max(400, int(h * (len(txt) + 3) * max(1.0, 1.0 + spacing)))
    im = Image.new("RGBA", (pad_w, int(h * 2.2)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = h * 0.5
    y = h * 0.4
    for ch in txt:
        d.text((x, y), ch, font=f, fill=color + (255,), stroke_width=stroke, stroke_fill=color + (255,))
        x += f.getlength(ch) + spacing * h
    if shear:
        im = im.transform(im.size, Image.AFFINE, (1, shear, -shear * h * 0.85, 0, 1, 0), Image.BICUBIC)
    im = crop_alpha(im, pad=6)
    if stretch != 1.0:
        im = im.resize((max(1, int(im.width * stretch)), im.height), Image.LANCZOS)
    return im


def load_honda_word() -> Image.Image:
    """Extract clean HONDA wordmark from official honda_alt.png (remove tagline below)."""
    im = Image.open(REFS / "honda_alt.png").convert("RGBA")
    arr = np.array(im)
    row_has = (arr[..., 3] > 20).any(axis=1)
    # Find gap separating HONDA wordmark (top) from "The Power of Dreams"
    split_y = im.height // 2
    for y in range(im.height // 3, int(im.height * 0.85)):
        if not row_has[y]:
            split_y = y
            break
    return crop_alpha(im.crop((0, 0, im.width, split_y)), pad=6)


def make_decals():
    honda_wing_raw = crop_alpha(Image.open(REFS / "honda_logo.png"), pad=8)
    honda_word_raw = load_honda_word()

    # 1. Official Honda wing logos
    honda_wing_gold = metallic_bevel(honda_wing_raw, GOLD_HI, GOLD_MID, GOLD_SHAD, offset=6)
    honda_wing_white = recolor(honda_wing_raw, WHITE)
    honda_word_white = recolor(honda_word_raw, WHITE)
    honda_word_silver = metallic_bevel(honda_word_raw, SILVER_HI, SILVER_MID, (70, 74, 82), offset=5)
    honda_word_dark = recolor(honda_word_raw, (28, 32, 38))

    # 2. Prestige 3D VARIO 160 gold side emblem (wide italic sporty serif-free sans)
    t_vario = draw_text("VARIO", "arialbi.ttf", WHITE, h=220, spacing=0.06, shear=0.14, stretch=1.18, stroke=3)
    t_160 = draw_text("160", "arialbi.ttf", WHITE, h=190, spacing=0.04, shear=0.14, stretch=1.12, stroke=2)
    gap = 42
    em_w = t_vario.width + gap + t_160.width
    em_h = max(t_vario.height, t_160.height) + 20
    vario_mask = Image.new("RGBA", (em_w, em_h), (0, 0, 0, 0))
    vario_mask.alpha_composite(t_vario, (0, (em_h - t_vario.height) // 2))
    vario_mask.alpha_composite(t_160, (t_vario.width + gap, (em_h - t_160.height) // 2 + 4))
    vario160_emblem_gold = metallic_bevel(vario_mask, GOLD_HI, GOLD_MID, GOLD_SHAD, offset=7)

    # 3. Clean "160" cheek accent badge
    badge_160_silver = metallic_bevel(draw_text("160", "arialbi.ttf", WHITE, h=200, spacing=0.08, shear=0.16, stretch=1.35, stroke=3),
                                      (220, 224, 230), (145, 150, 158), (58, 62, 70), offset=6)

    # 4. ABS badge (crisp front fender emblem)
    abs_im = Image.new("RGBA", (540, 180), (0, 0, 0, 0))
    da = ImageDraw.Draw(abs_im)
    da.rounded_rectangle((12, 16, 528, 164), radius=24, fill=(22, 24, 28, 235), outline=SILVER_HI + (255,), width=8)
    abs_txt = draw_text("ABS", "arialbi.ttf", WHITE, h=104, spacing=0.10, shear=0.12, stretch=1.12, stroke=1)
    abs_im.alpha_composite(abs_txt, ((abs_im.width - abs_txt.width) // 2, (abs_im.height - abs_txt.height) // 2))
    abs_badge = crop_alpha(abs_im, pad=4)

    # 5. eSP+ 4V airbox badge
    esp_im = Image.new("RGBA", (620, 170), (0, 0, 0, 0))
    de = ImageDraw.Draw(esp_im)
    de.rounded_rectangle((10, 16, 610, 154), radius=20, fill=(24, 28, 34, 235), outline=(146, 122, 86, 255), width=6)
    esp_t = draw_text("eSP+", "arialbi.ttf", SILVER_HI, h=88, spacing=0.02, shear=0.10)
    v4_t = draw_text("4V", "arialbi.ttf", GOLD_HI, h=76, spacing=0.02, shear=0.10)
    tot_w = esp_t.width + 26 + v4_t.width
    sx = (esp_im.width - tot_w) // 2
    esp_im.alpha_composite(esp_t, (sx, (esp_im.height - esp_t.height) // 2))
    esp_im.alpha_composite(v4_t, (sx + esp_t.width + 26, (esp_im.height - v4_t.height) // 2 + 4))
    esp_plus_badge = crop_alpha(esp_im, pad=4)

    # 6. PGM-FI & IDLING STOP & NISSIN
    pgm_fi_badge = metallic_bevel(draw_text("PGM-FI", "arialbi.ttf", WHITE, h=120, spacing=0.06, shear=0.10), SILVER_HI, SILVER_MID, (55, 60, 68), offset=4)
    idling_stop_badge = recolor(draw_text("IDLING STOP", "arialbi.ttf", WHITE, h=92, spacing=0.08, shear=0.08), SILVER_HI)
    nissin_white = recolor(draw_text("NISSIN", "arialbi.ttf", WHITE, h=110, spacing=0.08, shear=0.12, stroke=2), (238, 240, 242))

    # 7. Authentic Indonesian white motorcycle license plates (1024x400)
    def make_plate(top_text: str, exp_text: str) -> Image.Image:
        pw, ph = 1024, 400
        pl = Image.new("RGBA", (pw, ph), (242, 244, 246, 255))
        d = ImageDraw.Draw(pl)
        # Subtle vertical brushed sheen
        arr = np.array(pl, dtype=np.float32)
        yy = np.linspace(0.0, 1.0, ph)[:, None, None]
        arr[..., :3] *= (0.985 + 0.025 * np.sin(yy * math.pi))
        pl = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(pl)
        # Embossed outer rim & black frame border
        d.rounded_rectangle((10, 10, pw - 10, ph - 10), radius=34, outline=(28, 30, 34, 255), width=18)
        d.rounded_rectangle((32, 32, pw - 32, ph - 32), radius=22, outline=(200, 204, 210, 255), width=4)
        # Main number (centered with generous horizontal breathing room)
        f_main = font("bahnschrift.ttf", 174)
        bbox = d.textbbox((0, 0), top_text, font=f_main)
        tw = bbox[2] - bbox[0]
        d.text(((pw - tw) // 2, 86), top_text, font=f_main, fill=(14, 15, 18, 255), stroke_width=3, stroke_fill=(14, 15, 18, 255))
        # Expiry date bottom right
        f_exp = font("bahnschrift.ttf", 70)
        eb = d.textbbox((0, 0), exp_text, font=f_exp)
        d.text((pw - (eb[2] - eb[0]) - 90, 282), exp_text, font=f_exp, fill=(18, 20, 24, 255), stroke_width=1, stroke_fill=(18, 20, 24, 255))
        # Micro KORLANTAS POLRI watermark bottom left
        f_w = font("arialbd.ttf", 22)
        d.text((66, 322), "KORLANTAS POLRI", font=f_w, fill=(176, 182, 190, 255))
        # Subtle mounting bolt washers clear of letters (top bracket slots)
        for bx in (pw // 2 - 220, pw // 2 + 220):
            d.ellipse((bx - 13, 52 - 13, bx + 13, 52 + 13), fill=(195, 200, 206, 255), outline=(90, 96, 104, 255), width=3)
            d.ellipse((bx - 6, 52 - 6, bx + 6, 52 + 6), fill=(125, 132, 140, 255))
        return pl

    plate_front = make_plate("B 4160 VRS", "08 · 29")
    plate_rear = make_plate("B 4160 VRS", "08 · 29")

    # Pack into 4096x4096 RGBA atlas (row shelf packer with 32px gutters + 10px edge color bleed)
    items = [
        ("honda_wing_gold", honda_wing_gold, 900),
        ("honda_wing_white", honda_wing_white, 900),
        ("honda_word_white", honda_word_white, 900),
        ("honda_word_silver", honda_word_silver, 960),
        ("honda_word_dark", honda_word_dark, 900),
        ("vario160_emblem_gold", vario160_emblem_gold, 1600),
        ("badge_160_silver", badge_160_silver, 900),
        ("abs_badge", abs_badge, 760),
        ("esp_plus_badge", esp_plus_badge, 840),
        ("pgm_fi_badge", pgm_fi_badge, 700),
        ("idling_stop_badge", idling_stop_badge, 700),
        ("nissin_white", nissin_white, 680),
        ("plate_front", plate_front, 1100),
        ("plate_rear", plate_rear, 1100),
    ]

    AW, AH = 4096, 4096
    atlas = Image.new("RGBA", (AW, AH), (0, 0, 0, 0))
    meta = {}
    pad = 48
    cx, cy, rh = pad, pad, 0
    for name, im, target_w in items:
        sc = target_w / im.width
        tw, th = max(1, int(round(im.width * sc))), max(1, int(round(im.height * sc)))
        if th > 1050:
            sc = 1050 / im.height
            tw, th = max(1, int(round(im.width * sc))), 1050
        rim = im.resize((tw, th), Image.LANCZOS)
        if cx + tw + pad > AW:
            cx = pad
            cy += rh + pad
            rh = 0
        assert cy + th + pad <= AH, f"Atlas overflow at {name}"
        atlas.alpha_composite(rim, (cx, cy))
        # Blender UV v=0 is bottom
        u0, u1 = cx / AW, (cx + tw) / AW
        v0, v1 = 1.0 - (cy + th) / AH, 1.0 - cy / AH
        meta[name] = [round(u0, 6), round(v0, 6), round(u1, 6), round(v1, 6), round(tw / th, 5)]
        cx += tw + pad
        rh = max(rh, th)

    # 10px RGB bleed into transparent gutter to avoid bilinear dark halos
    arr = np.array(atlas)
    rgb = arr[..., :3].copy()
    alpha = arr[..., 3] > 8
    for _ in range(10):
        empty = ~alpha
        if not empty.any():
            break
        acc_r = np.zeros_like(rgb[..., 0], dtype=np.float32)
        acc_g = np.zeros_like(rgb[..., 1], dtype=np.float32)
        acc_b = np.zeros_like(rgb[..., 2], dtype=np.float32)
        cnt = np.zeros_like(alpha, dtype=np.float32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            s_a = np.roll(np.roll(alpha, dy, axis=0), dx, axis=1)
            s_r = np.roll(np.roll(rgb[..., 0], dy, axis=0), dx, axis=1)
            s_g = np.roll(np.roll(rgb[..., 1], dy, axis=0), dx, axis=1)
            s_b = np.roll(np.roll(rgb[..., 2], dy, axis=0), dx, axis=1)
            m = empty & s_a
            acc_r += np.where(m, s_r, 0)
            acc_g += np.where(m, s_g, 0)
            acc_b += np.where(m, s_b, 0)
            cnt += m
        upd = cnt > 0
        rgb[upd, 0] = (acc_r[upd] / cnt[upd]).astype(np.uint8)
        rgb[upd, 1] = (acc_g[upd] / cnt[upd]).astype(np.uint8)
        rgb[upd, 2] = (acc_b[upd] / cnt[upd]).astype(np.uint8)
        alpha |= upd
    arr[..., :3] = rgb
    out_atlas = Image.fromarray(arr)
    out_atlas.save(OUT / "decals.png")
    (OUT / "decals.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    # Preview on dark slate
    prev = Image.new("RGB", (1024, 1024), (34, 38, 46))
    thumb = out_atlas.resize((1024, 1024), Image.LANCZOS)
    prev.paste(thumb, (0, 0), thumb)
    prev.save(OUT / "_preview_decals.png")
    print(f"[TEX] decals.png (4096x4096, {len(meta)} items)")


def make_display():
    """1024x512 authentic Honda Vario 160 full-digital negative-LCD speedometer."""
    W, H = 1024, 512
    im = Image.new("RGB", (W, H), (8, 12, 18))
    d = ImageDraw.Draw(im)
    # Outer bezel vignette
    d.rounded_rectangle((12, 12, W - 12, H - 12), radius=48, fill=(10, 15, 24), outline=(42, 52, 68), width=10)
    d.rounded_rectangle((36, 36, W - 36, H - 36), radius=34, fill=(6, 11, 20), outline=(22, 34, 50), width=4)

    # Top telltale LED icons row
    ty = 76
    # Left turn arrow
    d.polygon([(128, ty), (168, ty - 22), (168, ty - 9), (194, ty - 9), (194, ty + 9), (168, ty + 9), (168, ty + 22)], fill=(20, 74, 42))
    # High beam (blue dim)
    d.pieslice((270, ty - 18, 308, ty + 18), -90, 90, fill=(28, 72, 128))
    for iy in (-12, -4, 4, 12):
        d.line((254, ty + iy, 270, ty + iy), fill=(28, 72, 128), width=3)
    # Idling Stop green A icon
    d.ellipse((392, ty - 22, 436, ty + 22), outline=GREEN, width=4)
    d.text((405, ty - 16), "A", font=font("arialbd.ttf", 28), fill=GREEN)
    # Smart Key icon (dim amber)
    d.rounded_rectangle((530, ty - 14, 566, ty + 14), radius=6, outline=(140, 102, 36), width=3)
    # ABS amber indicator
    d.rounded_rectangle((644, ty - 20, 728, ty + 20), radius=8, outline=AMBER, width=4)
    d.text((658, ty - 15), "ABS", font=font("arialbd.ttf", 28), fill=AMBER)
    # Right turn arrow
    d.polygon([(896, ty), (856, ty - 22), (856, ty - 9), (830, ty - 9), (830, ty + 9), (856, ty + 9), (856, ty + 22)], fill=(20, 74, 42))

    # Divider line
    d.line((70, 126, W - 70, 126), fill=(36, 62, 86), width=3)

    # Big center digital speed "0" (cyan-white backlit LCD)
    f_spd = font("bahnschrift.ttf", 230)
    d.text((385, 134), "0", font=f_spd, fill=(215, 245, 255), stroke_width=4, stroke_fill=(215, 245, 255))
    d.text((545, 294), "km/h", font=font("bahnschrift.ttf", 46), fill=CYAN)

    # Subtle HONDA micro wordmark
    d.text((435, 420), "HONDA", font=font("arialbd.ttf", 26), fill=(118, 134, 152))

    # Left column: digital clock + battery voltage
    d.text((88, 166), "18:30", font=font("bahnschrift.ttf", 62), fill=(215, 245, 255))
    d.text((88, 258), "VOLT", font=font("arialbd.ttf", 24), fill=(96, 148, 178))
    d.text((88, 290), "12.4 V", font=font("bahnschrift.ttf", 44), fill=(180, 232, 255))
    d.text((88, 366), "TOTAL", font=font("arialbd.ttf", 22), fill=(96, 148, 178))
    d.text((88, 396), "01256 km", font=font("bahnschrift.ttf", 38), fill=(195, 238, 255))

    # Right column: segmented Fuel gauge + AVG consumption
    d.text((712, 166), "AVG", font=font("arialbd.ttf", 24), fill=(96, 148, 178))
    d.text((712, 196), "46.9", font=font("bahnschrift.ttf", 58), fill=(215, 245, 255))
    d.text((840, 224), "km/L", font=font("bahnschrift.ttf", 28), fill=CYAN)
    # Fuel bars E -> F
    d.text((712, 304), "E", font=font("arialbd.ttf", 28), fill=RED)
    for i in range(6):
        bx = 744 + i * 28
        col = (215, 245, 255) if i < 5 else (32, 46, 62)
        d.rectangle((bx, 304, bx + 22, 336), fill=col)
    d.text((918, 304), "F", font=font("arialbd.ttf", 28), fill=CYAN)
    d.text((712, 366), "OIL CHANGE", font=font("arialbd.ttf", 20), fill=(72, 92, 114))
    d.text((712, 396), "TRIP A  42.8", font=font("bahnschrift.ttf", 34), fill=(180, 232, 255))

    # Soft LCD bloom glow
    glow = im.filter(ImageFilter.GaussianBlur(radius=3))
    out = Image.fromarray(np.clip(np.array(im, float) * 0.85 + np.array(glow, float) * 0.28, 0, 255).astype(np.uint8))
    out.save(OUT / "display.png")
    print("[TEX] display.png (1024x512)")


def height_to_normal(h: np.ndarray, strength: float = 2.0) -> Image.Image:
    dy, dx = np.gradient(h.astype(np.float32))
    nx = -dx * strength
    ny = dy * strength
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    rgb = np.stack([(nx / ln) * 0.5 + 0.5, (ny / ln) * 0.5 + 0.5, (nz / ln) * 0.5 + 0.5], axis=-1)
    return Image.fromarray(np.clip(rgb * 255.0, 0, 255).astype(np.uint8))


def draw_arc_text(draw_img: Image.Image, text: str, cx: int, cy: int, radius: float, start_deg: float, step_deg: float, fnt, fill, invert: bool = False):
    """Place rotated characters along a circular arc around (cx, cy)."""
    for i, ch in enumerate(text):
        ang = math.radians(start_deg + i * step_deg)
        x = cx + math.cos(ang) * radius
        y = cy + math.sin(ang) * radius
        tmp = Image.new("L", (140, 140), 0)
        td = ImageDraw.Draw(tmp)
        bbox = td.textbbox((0, 0), ch, font=fnt)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        td.text((70 - tw // 2 - bbox[0], 70 - th // 2 - bbox[1]), ch, font=fnt, fill=fill)
        rot_deg = -math.degrees(ang) - (90 if not invert else -90)
        rot = tmp.rotate(rot_deg, resample=Image.BICUBIC, expand=False)
        draw_img.paste(rot, (int(x - 70), int(y - 70)), rot)


def make_tyre_sidewall(fname: str, top_label: str, bot_label: str):
    """2048x2048 satin rubber tire sidewall with concentric molding rings & subtle embossed markings."""
    S = 2048
    cx = cy = S // 2
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    rr = np.hypot(xx - cx, yy - cy) / (S * 0.5)
    # Height map: concentric bead rings + shoulder ribs
    h = np.zeros((S, S), dtype=np.float32)
    h += 0.16 * np.exp(-((rr - 0.72) / 0.010) ** 2)
    h += 0.14 * np.exp(-((rr - 0.90) / 0.008) ** 2)
    h += 0.08 * np.exp(-((rr - 0.96) / 0.018) ** 2)
    # Shoulder radial sipes
    ang = np.arctan2(yy - cy, xx - cx)
    sipe = np.sin(ang * 44.0) > 0.72
    h += np.where((rr > 0.91) & (rr < 0.99) & sipe, 0.22, 0.0)
    # Subtle grain
    rng = np.random.default_rng(160)
    h += rng.normal(0.0, 0.02, (S, S)).astype(np.float32)

    # Embossed lettering mask (4 non-overlapping quadrants)
    mask = Image.new("L", (S, S), 0)
    f_big = font("arialbd.ttf", 62)
    f_sm = font("arialbd.ttf", 44)
    draw_arc_text(mask, top_label, cx, cy, S * 0.405, -134, 4.2, f_big, 240, invert=False)
    draw_arc_text(mask, bot_label, cx, cy, S * 0.405, 132, -4.2, f_big, 240, invert=True)
    draw_arc_text(mask, "TUBELESS  ·  MAX 290 kPa", cx, cy, S * 0.405, -24, 2.75, f_sm, 215, invert=False)
    draw_arc_text(mask, "DOT  IDN  2024", cx, cy, S * 0.405, 158, 3.2, f_sm, 215, invert=False)
    m_arr = np.array(mask.filter(ImageFilter.GaussianBlur(radius=0.8)), dtype=np.float32) / 255.0
    h += m_arr * 0.72

    # Satin dark rubber albedo (subtle lighter tint on raised lettering so readable in studio!)
    base = 20.0 + 28.0 * m_arr + 6.0 * np.exp(-((rr - 0.81) / 0.14) ** 2)
    base += rng.normal(0.0, 1.2, (S, S))
    alb = np.clip(np.stack([base, base * 1.01, base * 1.03], axis=-1), 10, 62).astype(np.uint8)
    Image.fromarray(alb).save(OUT / f"{fname}.png")
    height_to_normal(h, strength=5.5).save(OUT / f"{fname}_n.png")
    print(f"[TEX] {fname}.png + {fname}_n.png (2048x2048)")


def make_tread():
    """1024x1024 seamless sport-scooter directional lightning-chevron tread."""
    S = 1024
    v = np.linspace(0.0, 1.0, S)[None, :]  # across tire width
    u = np.linspace(0.0, 1.0, S)[:, None]  # around circumference (seamless periodic!)
    h = np.ones((S, S), dtype=np.float32)
    # Center drainage zigzag groove
    vc = np.abs(v - 0.5)
    # Subtle wavy center rib groove + 4 staggered lightning chevron cuts per tile
    center_w = 0.016 * np.sin(u * math.tau * 4.0)
    h = np.where(np.abs(v - 0.5 - center_w) < 0.012, 0.14, h)
    for k in range(4):
        phase = (u * 4.0 - k * 1.0) % 1.0
        for side in (1.0, -1.0):
            dv = (v - 0.5) * side
            in_band = (dv > 0.04) & (dv < 0.45)
            groove_u = phase - (dv - 0.04) * 1.35 - (0.5 if side < 0 else 0.0)
            groove_u = (groove_u + 0.5) % 1.0 - 0.5
            g_cut = in_band & (np.abs(groove_u) < 0.056)
            h = np.where(g_cut, 0.10, h)
            # Secondary short shoulder sipe
            in_s = (dv > 0.22) & (dv < 0.46)
            su = phase - 0.48 - (dv - 0.22) * 0.92 - (0.5 if side < 0 else 0.0)
            su = (su + 0.5) % 1.0 - 0.5
            h = np.where(in_s & (np.abs(su) < 0.032), 0.20, h)
    # Soften edges for nice normal bevel
    h_im = Image.fromarray(np.clip(h * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=2.2))
    hf = np.array(h_im, dtype=np.float32) / 255.0
    rng = np.random.default_rng(77)
    hf += rng.normal(0.0, 0.015, (S, S)).astype(np.float32)
    base = 16.0 + 18.0 * hf + rng.normal(0.0, 1.0, (S, S))
    alb = np.clip(np.stack([base, base * 1.01, base * 1.02], axis=-1), 8, 48).astype(np.uint8)
    Image.fromarray(alb).save(OUT / "tread.png")
    height_to_normal(hf, strength=8.5).save(OUT / "tread_n.png")
    print("[TEX] tread.png + tread_n.png (1024x1024)")


def make_rotor():
    """1024x1024 brushed stainless brake disc with dark inner hat & cooling hole clusters."""
    S = 1024
    cx = cy = S // 2
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    rr = np.hypot(xx - cx, yy - cy) / (S * 0.5)
    ang = np.arctan2(yy - cy, xx - cx)
    # Swept radial lathe grooves
    brushed = 0.5 + 0.04 * np.sin(rr * 240.0) + 0.025 * np.sin(rr * 580.0 + 1.2)
    hat = rr < 0.56
    base = np.where(hat, 46.0, 168.0 + (brushed - 0.5) * 44.0)
    h = np.where(hat, 0.35, 0.88 + (brushed - 0.5) * 0.20)
    # 12 swept 3-hole cooling clusters
    for i in range(12):
        a0 = i * math.tau / 12.0
        for j, r_h in enumerate((0.68, 0.78, 0.88)):
            a = a0 + j * 0.11
            hx = cx + math.cos(a) * (S * 0.5 * r_h)
            hy = cy + math.sin(a) * (S * 0.5 * r_h)
            d = np.hypot(xx - hx, yy - hy)
            hole = d < 12.0
            base = np.where(hole, 16.0, base)
            h = np.where(hole, 0.02, h)
    # Inner decorative weight-saving cutouts
    for i in range(5):
        a0 = i * math.tau / 5.0
        for d_a in (-0.22, 0.0, 0.22):
            a = a0 + d_a
            hx = cx + math.cos(a) * (S * 0.5 * 0.42)
            hy = cy + math.sin(a) * (S * 0.5 * 0.42)
            d = np.hypot(xx - hx, yy - hy)
            base = np.where(d < 20.0, 14.0, base)
            h = np.where(d < 20.0, 0.0, h)
    alb = np.clip(np.stack([base, base * 1.01, base * 1.03], axis=-1), 10, 225).astype(np.uint8)
    Image.fromarray(alb).save(OUT / "rotor.png")
    height_to_normal(h, strength=5.0).save(OUT / "rotor_n.png")
    print("[TEX] rotor.png + rotor_n.png (1024x1024)")


def make_seat_leather():
    S = 512
    rng = np.random.default_rng(42)
    noise = rng.random((S, S)).astype(np.float32)
    im = Image.fromarray((noise * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=1.1))
    g1 = np.array(im, dtype=np.float32) / 255.0
    # Pebble leather cellular grain
    cell = np.sin(np.linspace(0, 88 * math.pi, S)[:, None]) * np.sin(np.linspace(0, 88 * math.pi, S)[None, :])
    hf = g1 * 0.65 + (cell * 0.5 + 0.5) * 0.35
    base = 24.0 + hf * 14.0
    alb = np.clip(np.stack([base, base * 1.01, base * 1.04], axis=-1), 14, 52).astype(np.uint8)
    Image.fromarray(alb).save(OUT / "seat_leather.png")
    height_to_normal(hf, strength=3.0).save(OUT / "seat_leather_n.png")
    print("[TEX] seat_leather.png + seat_leather_n.png (512x512)")


def make_deck_grip():
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    # Interlocking diamond knurl anti-slip polypropylene pattern
    freq = 28.0
    d1 = np.abs(((xx + yy) * freq) % 1.0 - 0.5)
    d2 = np.abs(((xx - yy) * freq) % 1.0 - 0.5)
    hf = np.clip(1.0 - np.maximum(d1, d2) * 2.4, 0.0, 1.0)
    base = 19.0 + hf * 12.0
    alb = np.clip(np.stack([base, base * 1.02, base * 1.06], axis=-1), 12, 42).astype(np.uint8)
    Image.fromarray(alb).save(OUT / "deck_grip.png")
    height_to_normal(hf, strength=4.5).save(OUT / "deck_grip_n.png")
    print("[TEX] deck_grip.png + deck_grip_n.png (512x512)")


def main():
    make_decals()
    make_display()
    make_tyre_sidewall("tyre_f", "IRC SCT-006  100/80-14", "M/C 48P  HONDA VARIO")
    make_tyre_sidewall("tyre_r", "IRC SCT-007  120/70-14", "M/C 55P  HONDA VARIO")
    make_tread()
    make_rotor()
    make_seat_leather()
    make_deck_grip()
    print("[TEX] ALL VARIO 160 TEXTURES COMPLETE")


if __name__ == "__main__":
    main()
