
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

tex_dir = sys.argv[1]
os.makedirs(tex_dir, exist_ok=True)
rng = np.random.default_rng(42)


def load_font(size, bold=True):
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibrib.ttf" if bold else r"C:\Windows\Fonts\calibri.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def smooth_noise(h, w, scale_y, scale_x, seed=0):
    g = np.random.default_rng(seed)
    gh = max(2, h // scale_y)
    gw = max(2, w // scale_x)
    small = g.random((gh, gw)).astype(np.float32)
    img = Image.fromarray((small * 255).astype(np.uint8), mode="L").resize((w, h), Image.Resampling.BICUBIC)
    return np.asarray(img, dtype=np.float32) / 255.0


def height_to_normal(height_map, strength=2.5):
    # height_map in [0, 1], wrap-tileable gradients
    dx = (np.roll(height_map, -1, axis=1) - np.roll(height_map, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height_map, -1, axis=0) - np.roll(height_map, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL normal (+Y up)
    nz = np.ones_like(height_map)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    rgb = np.stack([(nx / norm) * 0.5 + 0.5, (ny / norm) * 0.5 + 0.5, (nz / norm) * 0.5 + 0.5], axis=-1)
    return np.clip(rgb * 255, 0, 255).astype(np.uint8)


# 1. Terracotta roof tiles (tileable 1024x1024)
def make_terracotta():
    W = H = 1024
    cols = 16
    rows = 12
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = (xx / W) * cols
    v = (yy / H) * rows
    row_idx = np.floor(v).astype(np.int32)
    u_shift = u + (row_idx % 2) * 0.0  # Indonesian S-tiles align vertically
    uf = u_shift - np.floor(u_shift)
    vf = v - np.floor(v)
    col_idx = np.floor(u_shift).astype(np.int32) % cols

    # Wave profile across tile (classic curved clay pantile)
    wave = 0.5 + 0.5 * np.sin((uf - 0.15) * 2.0 * math.pi)
    ridge = np.power(np.clip(wave, 0, 1), 0.72)
    # Step overlap shadow along row bottom
    overlap = np.clip(vf / 0.14, 0.0, 1.0)
    height = 0.25 + 0.55 * ridge * (0.65 + 0.35 * np.clip(vf * 1.15, 0, 1))
    height *= (0.45 + 0.55 * overlap)

    # Subtle per-tile color variation
    tile_var = np.zeros((rows, cols), dtype=np.float32)
    tg = np.random.default_rng(101)
    tile_var = tg.normal(0.0, 1.0, (rows, cols)).astype(np.float32)
    tv = tile_var[row_idx % rows, col_idx]
    macro = smooth_noise(H, W, 64, 64, seed=11) - 0.5
    micro = smooth_noise(H, W, 8, 8, seed=12) - 0.5

    # Base terracotta #9E5233 -> rich warm Indonesian clay roof tiles
    r = 166 + 24 * (ridge - 0.5) + 12 * tv + 18 * macro + 8 * micro
    g = 84 + 14 * (ridge - 0.5) + 8 * tv + 11 * macro + 6 * micro
    b = 51 + 9 * (ridge - 0.5) + 6 * tv + 8 * macro + 5 * micro

    # Dark seam under each overlapping tile row & in valleys
    ao = (0.62 + 0.38 * overlap) * (0.82 + 0.18 * ridge)
    # Subtle side groove between tile columns
    edge_groove = np.exp(-((np.minimum(uf, 1.0 - uf)) / 0.035) ** 2)
    ao *= (1.0 - 0.32 * edge_groove)
    height *= (1.0 - 0.30 * edge_groove)

    # Subtle dark tropical weathering in lower crevices
    rgb = np.stack([r * ao, g * ao, b * ao], axis=-1)
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(os.path.join(tex_dir, "terracotta_tile_color.png"))
    Image.fromarray(height_to_normal(height, strength=7.5)).save(os.path.join(tex_dir, "terracotta_tile_normal.png"))
    rough = 0.72 + 0.16 * (1.0 - ridge) + 0.08 * (1.0 - overlap) + 0.06 * micro
    Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8)).save(os.path.join(tex_dir, "terracotta_tile_rough.png"))


# 2. Precast cream concrete (#ECE6D8) for shaft & crown
def make_precast_concrete():
    W = H = 1024
    macro = smooth_noise(H, W, 128, 128, seed=21)
    med = smooth_noise(H, W, 32, 32, seed=22)
    grain = smooth_noise(H, W, 4, 4, seed=23)
    streak = smooth_noise(H, W, 256, 8, seed=24)  # subtle vertical rain wash

    tone = 0.94 + 0.055 * (macro - 0.5) + 0.03 * (med - 0.5) + 0.022 * (grain - 0.5) - 0.035 * (streak - 0.5)
    # Warm cream #ECE6D8 -> (236, 230, 216)
    r = 236 * tone
    g = 230 * tone
    b = 216 * tone

    # Subtle faint horizontal panel seam bands every 256 px
    height = 0.5 + 0.08 * (med - 0.5) + 0.05 * (grain - 0.5)
    for y in [0, 256, 512, 768]:
        r[y:y+3, :] *= 0.84
        g[y:y+3, :] *= 0.84
        b[y:y+3, :] *= 0.83
        height[y:y+3, :] -= 0.25

    rgb = np.stack([r, g, b], axis=-1)
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(os.path.join(tex_dir, "precast_concrete_color.png"))
    Image.fromarray(height_to_normal(height, strength=3.0)).save(os.path.join(tex_dir, "precast_concrete_normal.png"))
    rough = 0.72 + 0.14 * (1.0 - macro) + 0.08 * (grain - 0.5)
    Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8)).save(os.path.join(tex_dir, "precast_concrete_rough.png"))


# 3. AOB weathered stucco concrete (#DCD6C8, rain streaks matching 03_Tower.jpg)
def make_aob_stucco():
    W = H = 1024
    macro = smooth_noise(H, W, 96, 96, seed=31)
    grain = smooth_noise(H, W, 6, 6, seed=32)
    streak = smooth_noise(H, W, 192, 10, seed=33)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    # slight dark weathering at parapet top & splash near bottom
    top_stain = np.exp(-((yy) / 0.11) ** 2) * (0.4 + 0.6 * streak)
    bot_stain = np.exp(-((1.0 - yy) / 0.10) ** 2) * (0.5 + 0.5 * macro)
    stain = 0.16 * top_stain + 0.11 * bot_stain + 0.045 * (streak - 0.5)

    base = 1.0 - stain + 0.05 * (macro - 0.5) + 0.03 * (grain - 0.5)
    r = 224 * base
    g = 218 * base
    b = 205 * base
    rgb = np.stack([r, g, b], axis=-1)
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(os.path.join(tex_dir, "aob_stucco_color.png"))


# 4. Industrial grey concrete & roof membrane for Gedung Radar
def make_ops_concrete():
    W = H = 1024
    macro = smooth_noise(H, W, 128, 128, seed=41)
    med = smooth_noise(H, W, 32, 32, seed=46)
    grain = smooth_noise(H, W, 4, 4, seed=42)
    streak = smooth_noise(H, W, 256, 32, seed=43)
    val = 0.97 + 0.055 * (macro - 0.5) + 0.03 * (med - 0.5) + 0.025 * (grain - 0.5) - 0.022 * (streak - 0.5)
    rgb = np.stack([154 * val, 160 * val, 166 * val], axis=-1)
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(os.path.join(tex_dir, "ops_concrete_color.png"))

    # Flat bitumen roof membrane
    rmacro = smooth_noise(H, W, 64, 64, seed=44)
    rgrain = smooth_noise(H, W, 4, 4, seed=45)
    rv = 0.92 + 0.14 * (rmacro - 0.5) + 0.05 * (rgrain - 0.5)
    r_rgb = np.stack([96 * rv, 98 * rv, 100 * rv], axis=-1)
    # Tar roll seams
    for x in range(0, W, 128):
        r_rgb[:, x:x+4, :] *= 0.72
    Image.fromarray(np.clip(r_rgb, 0, 255).astype(np.uint8)).save(os.path.join(tex_dir, "ops_roof_color.png"))


# 5. AirNav Indonesia corporate blue fascia sign (2048x384)
def make_airnav_sign():
    W, H = 2048, 384
    img = Image.new("RGBA", (W, H), (19, 94, 164, 255))  # #135EA4
    draw = ImageDraw.Draw(img)

    # Subtle vertical blue gradient + crisp inner frame
    arr = np.asarray(img, dtype=np.float32)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    arr[:, :, 0] *= (1.10 - 0.22 * yy[:, :, 0])
    arr[:, :, 1] *= (1.08 - 0.18 * yy[:, :, 0])
    arr[:, :, 2] *= (1.06 - 0.12 * yy[:, :, 0])
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGBA")
    draw = ImageDraw.Draw(img)

    # Outer brushed silver/white hairline frame
    draw.rectangle([10, 10, W - 11, H - 11], outline=(255, 255, 255, 220), width=6)
    draw.rectangle([22, 22, W - 23, H - 23], outline=(255, 255, 255, 70), width=2)

    # Stylized AirNav aviation wing/radar-ring emblem on left
    cx, cy = 220, H // 2
    draw.ellipse([cx - 102, cy - 102, cx + 102, cy + 102], fill=(255, 255, 255, 255))
    draw.ellipse([cx - 88, cy - 88, cx + 88, cy + 88], fill=(19, 94, 164, 255))
    # Inner radar arc sweeps
    draw.arc([cx - 68, cy - 68, cx + 68, cy + 68], start=210, end=350, fill=(255, 255, 255, 255), width=11)
    draw.arc([cx - 46, cy - 46, cx + 46, cy + 46], start=35, end=195, fill=(96, 196, 255, 255), width=9)
    # Minimal white chevron / stylized aircraft wing swoosh
    wing = [(cx - 58, cy + 18), (cx + 12, cy - 44), (cx + 58, cy - 16), (cx + 6, cy + 4), (cx + 34, cy + 36), (cx - 14, cy + 20)]
    draw.polygon(wing, fill=(255, 255, 255, 255))

    # Crisp main typography
    f_main = load_font(126, bold=True)
    f_sub = load_font(56, bold=True)
    draw.text((370, 56), "AirNav Indonesia", font=f_main, fill=(255, 255, 255, 255))
    # Subtle accent divider line
    draw.rectangle([374, 224, 1930, 232], fill=(255, 255, 255, 225))
    draw.text((374, 254), "CABANG SURABAYA  •  BANDARA JUANDA (WARR)", font=f_sub, fill=(224, 240, 255, 255))

    img.convert("RGB").save(os.path.join(tex_dir, "airnav_sign_basecolor.png"))


# 6. SMR Surface Movement Radar screen (1024x1024, inspired by 05_SMR_Radar.jpg)
def make_smr_screen():
    W = H = 1024
    # Authentic vivid SMR green background (#2B9E47)
    img = Image.new("RGB", (W, H), (36, 138, 60))
    draw = ImageDraw.Draw(img)

    # Subtle scanline grid texture
    for y in range(0, H, 6):
        draw.line([(0, y), (W, y)], fill=(30, 124, 53), width=1)

    # Juanda Runway 10/28 (black asphalt band across center)
    draw.rectangle([40, 540, 984, 592], fill=(10, 14, 12))
    # Parallel North Taxiway (NP1/N1-N7) & South Taxiway
    draw.rectangle([80, 466, 944, 492], fill=(12, 16, 14))
    draw.rectangle([160, 628, 860, 650], fill=(12, 16, 14))
    # Rapid exits & connectors
    for x in [120, 260, 390, 520, 660, 790, 910]:
        draw.polygon([(x, 492), (x + 28, 492), (x + 12, 540), (x - 16, 540)], fill=(12, 16, 14))
    for x in [210, 470, 730]:
        draw.rectangle([x, 592, x + 22, 628], fill=(12, 16, 14))

    # Terminal 1 North Apron + Cargo Apron + Terminal 2 South Apron
    draw.rectangle([180, 340, 650, 456], fill=(14, 18, 16))
    draw.rectangle([685, 360, 880, 456], fill=(14, 18, 16))
    draw.rectangle([380, 660, 740, 755], fill=(14, 18, 16))
    # Terminal clutter footprints (pale gold radar returns, just like 05_SMR_Radar.jpg!)
    draw.rectangle([205, 290, 625, 336], fill=(228, 210, 148))
    draw.rectangle([420, 760, 705, 800], fill=(228, 210, 148))
    draw.rectangle([700, 326, 860, 355], fill=(215, 196, 138))
    # Small radar speckle inside building footprints
    for _ in range(180):
        px = int(rng.integers(205, 625))
        py = int(rng.integers(290, 336))
        draw.rectangle([px, py, px + 5, py + 4], fill=(20, 28, 22))
    # Apron taxi leads
    for x in [240, 360, 480, 600, 770]:
        draw.rectangle([x, 450, x + 16, 472], fill=(12, 16, 14))

    # Compass/range rings faint overlay
    for r in [180, 340, 470]:
        draw.ellipse([512 - r, 540 - r, 512 + r, 540 + r], outline=(86, 196, 108), width=1)

    # Labels & scale bar
    f_lbl = load_font(22, bold=True)
    f_tag = load_font(20, bold=True)
    draw.text((52, 550), "10", font=f_lbl, fill=(245, 248, 150))
    draw.text((940, 550), "28", font=f_lbl, fill=(245, 248, 150))
    for i, lbl in enumerate(["N1", "N2", "N3", "N4", "N5", "N6", "N7"]):
        draw.text((112 + i * 130, 498), lbl, font=f_tag, fill=(235, 245, 110))
    draw.text((185, 360), "T1 APRON", font=f_tag, fill=(140, 248, 165))
    draw.text((405, 722), "T2 APRON", font=f_tag, fill=(140, 248, 165))

    # Scale bar
    draw.line([(130, 860), (490, 860)], fill=(245, 245, 115), width=3)
    for x, t in [(130, "0"), (310, "500"), (490, "1000 M")]:
        draw.line([(x, 850), (x, 870)], fill=(245, 245, 115), width=3)
        draw.text((x - 10, 822), t, font=f_tag, fill=(245, 245, 115))

    # Active aircraft targets & yellow callsign datablocks
    targets = [
        (315, 566, "LNI682\nB739 DEP 28", (-40, -76)),
        (560, 478, "GIA308\nA320 NP1", (-10, -72)),
        (255, 405, "BTK6511\nA320 T1", (-105, -24)),
        (505, 705, "CTV910\nA320 T2", (28, -18)),
        (780, 566, "WNI22\nB738 ARR", (-20, 32)),
    ]
    for tx, ty, txt, (ox, oy) in targets:
        draw.line([(tx, ty), (tx + ox + 12, ty + oy + 12)], fill=(245, 250, 210), width=2)
        draw.polygon([(tx, ty - 10), (tx + 10, ty), (tx, ty + 10), (tx - 10, ty)], fill=(255, 255, 235), outline=(20, 20, 20))
        draw.multiline_text((tx + ox, ty + oy), txt, font=f_tag, fill=(248, 252, 162), spacing=2)

    # Status header
    draw.rectangle([0, 0, W, 52], fill=(12, 24, 16))
    draw.text((24, 12), "WARR SMR — SURABAYA JUANDA  |  RWY 28 ACTIVE  |  118.3 / 118.9 MHz", font=load_font(22, bold=True), fill=(110, 255, 145))

    img.save(os.path.join(tex_dir, "smr_radar_screen.png"))


# 7. Secondary AirNav Radar airspace scope (1024x512)
def make_airnav_scope():
    W, H = 1024, 512
    img = Image.new("RGB", (W, H), (10, 30, 48))
    draw = ImageDraw.Draw(img)
    cx, cy = W // 2, H // 2
    for r in [80, 160, 240, 340, 440]:
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(24, 96, 134), width=2)
    draw.line([(0, cy), (W, cy)], fill=(20, 82, 114), width=1)
    draw.line([(cx, 0), (cx, H)], fill=(20, 82, 114), width=1)
    # Runway centerline extended
    draw.line([(cx - 420, cy), (cx + 420, cy)], fill=(45, 210, 150), width=2)
    f_t = load_font(20, bold=True)
    tracks = [
        (330, 170, 50, 22, "JT624\nFL360"),
        (650, 145, -45, 18, "GA315\nA120"),
        (230, 310, 62, -16, "QZ762\nF080"),
        (760, 325, -52, -14, "ID6512\nA095"),
        (515, 215, 42, 6, "SJ260\nA040"),
    ]
    for x, y, vx, vy, label in tracks:
        draw.line([(x, y), (x + vx, y + vy)], fill=(65, 255, 130), width=3)
        draw.rectangle([x - 6, y - 6, x + 6, y + 6], outline=(255, 226, 70), width=2)
        draw.multiline_text((x + 12, y - 24), label, font=f_t, fill=(130, 232, 255), spacing=1)
    draw.text((20, 14), "SURABAYA APP 125.1 MHz — AIRNAV INDONESIA", font=load_font(22, bold=True), fill=(85, 210, 255))
    img.save(os.path.join(tex_dir, "airnav_scope_screen.png"))


# 8. Chain-link security fence texture (RGBA 512x512)
def make_fence_alpha():
    W = H = 512
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    step = 32
    col = (178, 184, 190, 235)
    for k in range(-H, W + H, step):
        draw.line([(k, 0), (k + H, H)], fill=col, width=4)
        draw.line([(k, H), (k + H, 0)], fill=col, width=4)
    img.save(os.path.join(tex_dir, "fence_wire_alpha.png"))


make_terracotta()
make_precast_concrete()
make_aob_stucco()
make_ops_concrete()
make_airnav_sign()
make_smr_screen()
make_airnav_scope()
make_fence_alpha()
print("TEXTURES_GENERATED_OK")
