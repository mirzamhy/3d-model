
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

tex_dir = sys.argv[1]
os.makedirs(tex_dir, exist_ok=True)

def load_font(size, bold=True):
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibrib.ttf" if bold else r"C:\Windows\Fonts\calibri.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def smooth_noise(h, w, sy, sx, seed=0):
    g = np.random.default_rng(seed)
    small = g.random((max(2, h // sy), max(2, w // sx))).astype(np.float32)
    img = Image.fromarray((small * 255).astype(np.uint8), mode="L").resize((w, h), Image.Resampling.BICUBIC)
    return np.asarray(img, dtype=np.float32) / 255.0

# 1. ICAO Airfield Guidance Sign: N5 (yellow-on-black) + 28-10 (white-on-red)
def make_taxiway_sign():
    W, H = 1024, 320
    img = Image.new("RGB", (W, H), (22, 24, 28))
    d = ImageDraw.Draw(img)
    # Left half: Location sign N5 (black bg, yellow border & text)
    d.rectangle([10, 10, 440, H - 10], fill=(16, 18, 22), outline=(242, 198, 28), width=14)
    f_big = load_font(185, True)
    d.text((225, H // 2 - 4), "N5", font=f_big, fill=(248, 206, 36), anchor="mm")
    # Right half: Mandatory RWY holding sign 28-10 (red bg, white border & text)
    d.rectangle([456, 10, W - 10, H - 10], fill=(204, 28, 28), outline=(248, 248, 248), width=10)
    f_rwy = load_font(148, True)
    d.text((734, H // 2 - 4), "28-10", font=f_rwy, fill=(252, 252, 252), anchor="mm")
    img.save(os.path.join(tex_dir, "taxiway_sign_n5.png"))

# 2. Highway Gantry Sign: TERMINAL 1 • KEBERANGKATAN / KEDATANGAN
def make_highway_gantry_sign():
    W, H = 2048, 512
    img = Image.new("RGB", (W, H), (14, 92, 58))  # Indonesian airport/toll highway green
    d = ImageDraw.Draw(img)
    # Top blue airport band
    d.rectangle([0, 0, W, 170], fill=(16, 78, 152))
    d.rectangle([18, 18, W - 18, H - 18], outline=(245, 248, 252), width=10)
    d.line([18, 172, W - 18, 172], fill=(245, 248, 252), width=6)

    # Airplane takeoff icon on left
    cx, cy = 148, 96
    plane = [(cx - 58, cy + 20), (cx + 12, cy - 10), (cx + 46, cy - 36), (cx + 62, cy - 26),
             (cx + 26, cy + 8), (cx + 48, cy + 28), (cx + 28, cy + 32), (cx - 10, cy + 16),
             (cx - 42, cy + 36), (cx - 56, cy + 28)]
    d.polygon(plane, fill=(255, 255, 255))

    f_top = load_font(86, True)
    f_mid = load_font(76, True)
    f_sub = load_font(48, True)
    d.text((255, 96), "TERMINAL 1   •   JUANDA (SUB)", font=f_top, fill=(255, 255, 255), anchor="lm")

    # Arrows + Indonesian directions
    d.text((130, 278), "←", font=load_font(120, True), fill=(255, 224, 68), anchor="mm")
    d.text((230, 276), "KEBERANGKATAN", font=f_mid, fill=(255, 255, 255), anchor="lm")
    d.text((230, 366), "DEPARTURES  •  DROP-OFF", font=f_sub, fill=(214, 242, 228), anchor="lm")

    d.line([W // 2 + 24, 204, W // 2 + 24, H - 48], fill=(215, 236, 224), width=5)

    d.text((W // 2 + 122, 276), "KEDATANGAN", font=f_mid, fill=(255, 255, 255), anchor="lm")
    d.text((W // 2 + 122, 366), "ARRIVALS  •  PARKIR / TAKSI", font=f_sub, fill=(214, 242, 228), anchor="lm")
    d.text((W - 120, 278), "→", font=load_font(120, True), fill=(255, 224, 68), anchor="mm")

    img.save(os.path.join(tex_dir, "highway_gantry_sign.png"))

# 3. Follow-Me Car checkered band & LED rear board
def make_followme_textures():
    W, H = 512, 128
    img = Image.new("RGB", (W, H), (246, 198, 18))
    d = ImageDraw.Draw(img)
    sq = 32
    for y in range(0, H, sq):
        for x in range(0, W, sq):
            if ((x // sq) + (y // sq)) % 2 == 0:
                d.rectangle([x, y, x + sq - 1, y + sq - 1], fill=(22, 24, 28))
    img.save(os.path.join(tex_dir, "followme_checker.png"))

    img2 = Image.new("RGB", (512, 128), (18, 20, 22))
    d2 = ImageDraw.Draw(img2)
    d2.rectangle([6, 6, 506, 122], outline=(255, 190, 28), width=5)
    d2.text((256, 64), "FOLLOW ME", font=load_font(74, True), fill=(255, 205, 42), anchor="mm")
    img2.save(os.path.join(tex_dir, "followme_board.png"))

# 4. Apron Bus white/blue Angkasa Pura stripe livery
def make_apron_bus_livery():
    W, H = 1024, 384
    img = Image.new("RGB", (W, H), (236, 240, 244))
    d = ImageDraw.Draw(img)
    # Bottom skirt grey
    d.rectangle([0, 316, W, H], fill=(58, 66, 76))
    # Signature blue & cyan sweeping diagonal aviation stripes
    d.polygon([(0, 250), (W, 250), (W, 316), (0, 316)], fill=(18, 86, 158))
    d.polygon([(0, 228), (W, 228), (W, 250), (0, 250)], fill=(48, 168, 214))
    d.polygon([(620, 228), (740, 228), (690, 316), (570, 316)], fill=(120, 202, 68))
    d.polygon([(755, 228), (820, 228), (770, 316), (705, 316)], fill=(238, 192, 34))
    d.text((80, 272), "JUANDA AIRPORT SHUTTLE  •  APRON BUS", font=load_font(30, True), fill=(246, 250, 255), anchor="lm")
    img.save(os.path.join(tex_dir, "apron_bus_livery.png"))

# 5. Kampung House terracotta roof tile & tropical plaster wall
def make_kampung_textures():
    W = H = 512
    cols, rows = 12, 10
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = (xx / W) * cols
    v = (yy / H) * rows
    uf = u - np.floor(u)
    vf = v - np.floor(v)
    ri = np.floor(v).astype(np.int32) % rows
    ci = np.floor(u).astype(np.int32) % cols
    wave = 0.5 + 0.5 * np.sin(uf * 2.0 * math.pi)
    overlap = np.clip(vf / 0.18, 0.0, 1.0)
    tg = np.random.default_rng(77)
    var = tg.normal(0.0, 0.08, (rows, cols)).astype(np.float32)[ri, ci]
    n = smooth_noise(H, W, 32, 32, seed=91)
    shade = (0.64 + 0.34 * wave) * (0.58 + 0.42 * overlap) * (1.0 + var) * (0.90 + 0.18 * n)
    r = np.clip(174 * shade, 0, 255)
    g = np.clip(82 * shade, 0, 255)
    b = np.clip(54 * shade, 0, 255)
    Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8)).save(os.path.join(tex_dir, "kampung_roof.png"))

    wm = smooth_noise(H, W, 64, 64, seed=112)
    wg = smooth_noise(H, W, 8, 8, seed=113)
    yv = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    stain = 0.14 * np.exp(-((1.0 - yv) / 0.18) ** 2)
    val = 0.96 - stain + 0.08 * (wm - 0.5) + 0.04 * (wg - 0.5)
    w_rgb = np.stack([224 * val, 214 * val, 194 * val], axis=-1)
    Image.fromarray(np.clip(w_rgb, 0, 255).astype(np.uint8)).save(os.path.join(tex_dir, "kampung_wall.png"))

make_taxiway_sign()
make_highway_gantry_sign()
make_followme_textures()
make_apron_bus_livery()
make_kampung_textures()
print("TEXTURES_OK:", sorted(os.listdir(tex_dir)))
