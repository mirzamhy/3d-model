"""Generate high-resolution (1024x1024) PBR texture maps (diffuse, normal, roughness)
for Gedung Rektorat UNAIR Kampus C (2025-2026) based on audited drone & ground photos.
"""
import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = r"C:\Mirza Personal\3d-studio-lab\unair-kampus-c\textures\rektorat"
LOGO_PATH = r"C:\Mirza Personal\3d-studio-lab\unair-kampus-c\references\logo_unair.png"
os.makedirs(OUT_DIR, exist_ok=True)


def height_to_normal(h: np.ndarray, strength: float = 2.0) -> Image.Image:
    """Convert 2D float heightmap [0..1] to seamless tangent-space RGB normal map."""
    gx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nx = -gx
    ny = gy  # OpenGL +Y up
    nz = np.ones_like(h)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    r = np.clip((nx / norm * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    g = np.clip((ny / norm * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    b = np.clip((nz / norm * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(np.stack([r, g, b], axis=-1), "RGB")


def tileable_noise(size: int, freq: int, seed: int = 0) -> np.ndarray:
    """Fast seamless value noise via bilinear upsampling of periodic grid."""
    rng = np.random.default_rng(seed)
    grid = rng.random((freq, freq)).astype(np.float32)
    # Periodic pad by 1
    y = np.linspace(0, freq, size, endpoint=False)
    x = np.linspace(0, freq, size, endpoint=False)
    xi = np.floor(x).astype(int) % freq
    yi = np.floor(y).astype(int) % freq
    xf = x - np.floor(x)
    yf = y - np.floor(y)
    # Smoothstep
    u = xf * xf * (3.0 - 2.0 * xf)
    v = yf * yf * (3.0 - 2.0 * yf)
    x1 = (xi + 1) % freq
    y1 = (yi + 1) % freq
    c00 = grid[np.ix_(yi, xi)]
    c10 = grid[np.ix_(yi, x1)]
    c01 = grid[np.ix_(y1, xi)]
    c11 = grid[np.ix_(y1, x1)]
    top = c00 * (1.0 - u)[None, :] + c10 * u[None, :]
    bot = c01 * (1.0 - u)[None, :] + c11 * u[None, :]
    return top * (1.0 - v)[:, None] + bot * v[:, None]


def fbm_tileable(size: int, base_freq: int = 8, octaves: int = 4, seed: int = 1) -> np.ndarray:
    out = np.zeros((size, size), dtype=np.float32)
    amp = 0.5
    tot = 0.0
    for i in range(octaves):
        out += amp * tileable_noise(size, base_freq * (2 ** i), seed + i * 17)
        tot += amp
        amp *= 0.5
    return out / tot


def gen_genteng_maroon(size: int = 1024):
    """Warm rich chestnut-terracotta brown corrugated Javanese clay roof tiles (14 cols x 10 rows).
    Calibrated for Blender 5.2 AgX to render in #723d33-#7d463a matching 2025-2026 drone & sat_z20!
    """
    cols, rows = 14, 10
    y = np.linspace(0, 1, size, endpoint=False)[:, None]
    x = np.linspace(0, 1, size, endpoint=False)[None, :]

    # Corrugated vertical flute profile + horizontal overlapping course lip
    u_col = (x * cols) % 1.0
    v_row = (y * rows) % 1.0
    col_idx = np.floor(x * cols).astype(int) % cols
    row_idx = np.floor(y * rows).astype(int) % rows

    # S-wave / barrel tile corrugation
    wave = 0.5 + 0.5 * np.sin(2.0 * math.pi * (u_col - 0.25))
    flute = 0.65 * wave + 0.35 * (wave ** 2)
    # Course overlap step (sharp drop at bottom of each tile)
    overlap = np.where(v_row < 0.08, v_row / 0.08, 1.0 - 0.20 * v_row)
    # Vertical side seam groove
    seam_x = np.exp(-((np.minimum(u_col, 1.0 - u_col) / 0.045) ** 2))
    h = np.clip(0.55 * flute + 0.35 * overlap - 0.16 * seam_x, 0.0, 1.0)

    # Subtle micro noise, macro weathering patches & per-tile variation
    rng = np.random.default_rng(42)
    tile_var = rng.uniform(-0.08, 0.08, (rows, cols)).astype(np.float32)
    tile_warm = rng.uniform(-0.05, 0.06, (rows, cols)).astype(np.float32)
    t_jitter = tile_var[row_idx, col_idx]
    t_warm = tile_warm[row_idx, col_idx]
    micro = fbm_tileable(size, 16, 4, seed=101)
    macro = fbm_tileable(size, 4, 3, seed=109)
    h = np.clip(h + (micro - 0.5) * 0.06, 0.0, 1.0)

    # Authentic warm rich chestnut-terracotta brown (#723d33 - #7d463a under AgX)
    # Slightly warmer terracotta-chestnut base so AgX doesn't pull it purplish-black
    ao_groove = np.clip(0.68 + 0.34 * overlap - 0.24 * seam_x + 0.12 * (flute - 0.5), 0.38, 1.12)
    weather = 1.0 - 0.14 * np.clip((macro - 0.56) / 0.44, 0.0, 1.0) - 0.06 * np.clip((micro - 0.64) / 0.36, 0.0, 1.0)

    r = np.clip((132.0 + t_jitter * 115.0 + t_warm * 55.0) * ao_groove * weather, 46, 185)
    g = np.clip((73.0 + t_jitter * 66.0 + t_warm * 22.0) * ao_groove * weather, 25, 114)
    b = np.clip((58.0 + t_jitter * 50.0 - t_warm * 12.0) * ao_groove * weather, 20, 92)

    diff = Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8), "RGB")
    norm = height_to_normal(h, strength=5.0)
    rough = np.clip((0.62 + 0.20 * (1.0 - flute) + 0.14 * micro) * 255.0, 140, 242).astype(np.uint8)

    diff.save(os.path.join(OUT_DIR, "genteng_maroon_d.png"))
    norm.save(os.path.join(OUT_DIR, "genteng_maroon_n.png"))
    Image.fromarray(rough, "L").save(os.path.join(OUT_DIR, "genteng_maroon_r.png"))


def gen_marmer_grigio(size: int = 1024):
    """Polished Grigio Carnico grey-charcoal veined marble for pedestal & planters."""
    y = np.linspace(0, 1, size, endpoint=False)[:, None]
    x = np.linspace(0, 1, size, endpoint=False)[None, :]
    n1 = fbm_tileable(size, 4, 5, seed=201)
    n2 = fbm_tileable(size, 8, 4, seed=202)
    n3 = fbm_tileable(size, 16, 3, seed=203)

    # Diagonal warped veins
    coord = (x * 2.0 + y * 1.4) + 0.85 * n1 + 0.35 * n2
    vein1 = np.abs(np.sin(coord * math.pi * 3.0))
    vein1 = np.clip(1.0 - vein1 * 12.0, 0.0, 1.0) ** 1.8

    coord2 = (x * 1.2 - y * 2.2) + 0.7 * n2 + 0.25 * n3
    vein2 = np.abs(np.sin(coord2 * math.pi * 2.0))
    vein2 = np.clip(1.0 - vein2 * 18.0, 0.0, 1.0) ** 2.2

    vein = np.clip(vein1 * 0.85 + vein2 * 0.55, 0.0, 1.0)
    # Dark charcoal-grey base with subtle cloudy patches
    base_v = 56.0 + 34.0 * n1 + 12.0 * (n2 - 0.5)
    r = np.clip(base_v * (1.0 - vein) + 220.0 * vein, 28, 238)
    g = np.clip((base_v + 2.0) * (1.0 - vein) + 222.0 * vein, 30, 240)
    b = np.clip((base_v + 6.0) * (1.0 - vein) + 226.0 * vein, 34, 244)

    diff = Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8), "RGB")
    h = np.clip(0.5 + 0.08 * n2 - 0.04 * vein, 0.0, 1.0)
    norm = height_to_normal(h, strength=0.6)
    rough = np.clip((0.16 + 0.10 * n2 + 0.12 * vein) * 255.0, 32, 110).astype(np.uint8)

    diff.save(os.path.join(OUT_DIR, "marmer_grigio_d.png"))
    norm.save(os.path.join(OUT_DIR, "marmer_grigio_n.png"))
    Image.fromarray(rough, "L").save(os.path.join(OUT_DIR, "marmer_grigio_r.png"))


def gen_paving_wajik(size: int = 1024):
    """Exact 45-degree diagonal diamond ('wajik') plaza paving from 2026 drone photo.
    Medium-grey rotated squares separated by pale cream strips & corner diamond nodes.
    """
    n_rep = 4  # 4x4 diamond grid per tile (periodic!)
    y = np.linspace(0, n_rep, size, endpoint=False)[:, None]
    x = np.linspace(0, n_rep, size, endpoint=False)[None, :]

    # Rotate 45 degrees in periodic space: u = x + y, v = x - y
    u = (x + y) % 1.0
    v = (x - y) % 1.0
    du = np.minimum(u, 1.0 - u)
    dv = np.minimum(v, 1.0 - v)

    # Cream mortar bands along u=0 and v=0
    band_w = 0.075
    is_band = (du < band_w) | (dv < band_w)
    # Small charcoal square accent dot at each band intersection (du & dv < 0.045)
    is_dot = (du < 0.042) & (dv < 0.042)
    # Recessed hairline grout around bands
    grout = (np.abs(du - band_w) < 0.008) | (np.abs(dv - band_w) < 0.008)

    # Per-diamond subtle shade variation
    ui = np.floor(x + y).astype(int) % (n_rep * 2)
    vi = np.floor(x - y).astype(int) % (n_rep * 2)
    rng = np.random.default_rng(303)
    var = rng.uniform(-10.0, 10.0, (n_rep * 2, n_rep * 2)).astype(np.float32)
    dv_jit = var[ui, vi]
    grain = (fbm_tileable(size, 24, 3, seed=304) - 0.5) * 14.0

    # Colors matched to 2026_aug_plaza_topdown_drone.jpg
    r = np.full((size, size), 146.0, dtype=np.float32) + dv_jit + grain
    g = np.full((size, size), 150.0, dtype=np.float32) + dv_jit + grain
    b = np.full((size, size), 154.0, dtype=np.float32) + dv_jit + grain

    # Cream bands
    r = np.where(is_band, 224.0 + grain * 0.5, r)
    g = np.where(is_band, 220.0 + grain * 0.5, g)
    b = np.where(is_band, 208.0 + grain * 0.5, b)

    # Subtle cream/slate diamond intersection node
    r = np.where(is_dot, 198.0 + grain * 0.4, r)
    g = np.where(is_dot, 196.0 + grain * 0.4, g)
    b = np.where(is_dot, 188.0 + grain * 0.4, b)

    # Grout line darkening
    r = np.where(grout, r * 0.72, r)
    g = np.where(grout, g * 0.72, g)
    b = np.where(grout, b * 0.72, b)

    diff = Image.fromarray(np.clip(np.stack([r, g, b], axis=-1), 0, 255).astype(np.uint8), "RGB")
    h = np.where(grout, 0.25, np.where(is_band, 0.78, 0.72)) + (grain / 140.0)
    norm = height_to_normal(np.clip(h, 0, 1), strength=2.2)
    rough = np.clip((np.where(is_band, 0.55, 0.64) + grain / 160.0) * 255.0, 110, 220).astype(np.uint8)

    diff.save(os.path.join(OUT_DIR, "paving_wajik_d.png"))
    norm.save(os.path.join(OUT_DIR, "paving_wajik_n.png"))
    Image.fromarray(rough, "L").save(os.path.join(OUT_DIR, "paving_wajik_r.png"))


def gen_plaza_granit_krem(size: int = 1024):
    """Large-format 80x80cm polished warm-ivory granite tiles for central walkway."""
    n = 4
    y = np.linspace(0, n, size, endpoint=False)[:, None]
    x = np.linspace(0, n, size, endpoint=False)[None, :]
    fx, fy = x % 1.0, y % 1.0
    ix = np.floor(x).astype(int) % n
    iy = np.floor(y).astype(int) % n

    grout = (np.minimum(fx, 1.0 - fx) < 0.012) | (np.minimum(fy, 1.0 - fy) < 0.012)
    rng = np.random.default_rng(404)
    tvar = rng.uniform(-7.0, 7.0, (n, n)).astype(np.float32)[iy, ix]
    grain = (fbm_tileable(size, 16, 4, seed=405) - 0.5) * 10.0

    r = np.where(grout, 148.0, 234.0 + tvar + grain)
    g = np.where(grout, 144.0, 229.0 + tvar + grain)
    b = np.where(grout, 136.0, 217.0 + tvar + grain)

    diff = Image.fromarray(np.clip(np.stack([r, g, b], axis=-1), 0, 255).astype(np.uint8), "RGB")
    h = np.where(grout, 0.2, 0.8) + grain / 180.0
    norm = height_to_normal(np.clip(h, 0, 1), strength=1.5)
    rough = np.clip((np.where(grout, 0.85, 0.28) + grain / 150.0) * 255.0, 50, 230).astype(np.uint8)

    diff.save(os.path.join(OUT_DIR, "plaza_granit_krem_d.png"))
    norm.save(os.path.join(OUT_DIR, "plaza_granit_krem_n.png"))
    Image.fromarray(rough, "L").save(os.path.join(OUT_DIR, "plaza_granit_krem_r.png"))


def gen_kompas_inlay(size: int = 1024):
    """Exact 8-pointed pale-cream floral compass star inside dark-charcoal granite frame."""
    img = Image.new("RGB", (size, size), (48, 52, 58))
    draw = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2

    # Outer border trim
    m1 = int(size * 0.05)
    m2 = int(size * 0.09)
    draw.rectangle([m1, m1, size - m1, size - m1], outline=(218, 212, 198), width=int(size * 0.025))
    draw.rectangle([m2, m2, size - m2, size - m2], fill=(56, 60, 66))

    # Inner cream circle + dark ring
    r_out = int(size * 0.39)
    r_in = int(size * 0.355)
    draw.ellipse([cx - r_out, cy - r_out, cx + r_out, cy + r_out], fill=(224, 218, 204))
    draw.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=(60, 64, 70))

    # 4 corner leaf accents
    for ang_deg in (45, 135, 225, 315):
        a = math.radians(ang_deg)
        px = cx + math.cos(a) * size * 0.44
        py = cy + math.sin(a) * size * 0.44
        lr = int(size * 0.042)
        draw.ellipse([px - lr, py - lr, px + lr, py + lr], fill=(214, 208, 194))

    # 8-pointed floral/compass star petals (alternating cream & warm-beige)
    for i in range(8):
        a0 = math.radians(i * 45.0)
        al = math.radians(i * 45.0 - 14.0)
        ar = math.radians(i * 45.0 + 14.0)
        tip_r = r_in * (0.94 if i % 2 == 0 else 0.78)
        mid_r = r_in * 0.28
        pts = [
            (cx, cy),
            (cx + math.cos(al) * mid_r, cy + math.sin(al) * mid_r),
            (cx + math.cos(a0) * tip_r, cy + math.sin(a0) * tip_r),
            (cx + math.cos(ar) * mid_r, cy + math.sin(ar) * mid_r),
        ]
        col = (228, 222, 208) if i % 2 == 0 else (186, 178, 162)
        draw.polygon(pts, fill=col, outline=(46, 50, 56))

    # Center medallion dot
    rc = int(size * 0.065)
    draw.ellipse([cx - rc, cy - rc, cx + rc, cy + rc], fill=(230, 224, 210), outline=(46, 50, 56), width=5)

    # Subtle stone grain
    arr = np.array(img, dtype=np.float32)
    grain = (fbm_tileable(size, 24, 3, seed=505) - 0.5) * 12.0
    arr = np.clip(arr + grain[:, :, None], 0, 255).astype(np.uint8)
    Image.fromarray(arr, "RGB").save(os.path.join(OUT_DIR, "kompas_inlay_d.png"))

    # Normal map from luminance edges
    lum = np.mean(arr, axis=-1) / 255.0
    height_to_normal(lum, strength=1.4).save(os.path.join(OUT_DIR, "kompas_inlay_n.png"))


def gen_rumput_emerald(size: int = 1024):
    """Deep manicured emerald artificial turf (no yellow blotches!)."""
    n1 = fbm_tileable(size, 16, 4, seed=601)
    n2 = fbm_tileable(size, 64, 3, seed=602)
    # Subtle mowing stripes
    x = np.linspace(0, 1, size, endpoint=False)[None, :]
    stripe = 0.04 * np.sin(2.0 * math.pi * x * 4.0)

    r = np.clip(42.0 + 14.0 * (n2 - 0.5) + 8.0 * (n1 - 0.5) + stripe * 80.0, 24, 72)
    g = np.clip(108.0 + 24.0 * (n2 - 0.5) + 12.0 * (n1 - 0.5) + stripe * 140.0, 74, 142)
    b = np.clip(54.0 + 14.0 * (n2 - 0.5) + 8.0 * (n1 - 0.5) + stripe * 70.0, 34, 86)

    Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8), "RGB").save(
        os.path.join(OUT_DIR, "rumput_emerald_d.png")
    )
    height_to_normal(n2, strength=2.2).save(os.path.join(OUT_DIR, "rumput_emerald_n.png"))


def gen_plester_halus(size: int = 1024):
    """Subtle architectural warm-white stucco plaster with fine trowel micro-grain."""
    n1 = fbm_tileable(size, 8, 4, seed=701)
    n2 = fbm_tileable(size, 32, 3, seed=702)
    v = 238.0 + (n1 - 0.5) * 10.0 + (n2 - 0.5) * 6.0
    r = np.clip(v + 2.0, 218, 250)
    g = np.clip(v + 1.0, 217, 249)
    b = np.clip(v - 3.0, 212, 245)

    Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8), "RGB").save(
        os.path.join(OUT_DIR, "plester_halus_d.png")
    )
    height_to_normal(0.5 * n1 + 0.5 * n2, strength=0.8).save(
        os.path.join(OUT_DIR, "plester_halus_n.png")
    )
    rough = np.clip((0.76 + 0.14 * n1 + 0.06 * n2) * 255.0, 175, 242).astype(np.uint8)
    Image.fromarray(rough, "L").save(os.path.join(OUT_DIR, "plester_halus_r.png"))


def gen_transom_frosted_logo():
    """Create etched/frosted glass circular UNAIR logo for the main door transom."""
    if not os.path.exists(LOGO_PATH):
        return
    src = Image.open(LOGO_PATH).convert("RGBA").resize((512, 512), Image.LANCZOS)
    arr = np.array(src, dtype=np.float32)
    lum = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]) / 255.0
    alpha = arr[:, :, 3] / 255.0
    # Frosted pale blue-grey glass tint with crisp etched linework
    etched = 1.0 - lum
    base_r = 165.0 + 72.0 * etched
    base_g = 178.0 + 62.0 * etched
    base_b = 188.0 + 54.0 * etched
    out = np.zeros_like(arr, dtype=np.uint8)
    out[:, :, 0] = np.clip(base_r, 0, 255).astype(np.uint8)
    out[:, :, 1] = np.clip(base_g, 0, 255).astype(np.uint8)
    out[:, :, 2] = np.clip(base_b, 0, 255).astype(np.uint8)
    out[:, :, 3] = np.clip(alpha * (110.0 + 135.0 * etched), 0, 255).astype(np.uint8)
    Image.fromarray(out, "RGBA").save(os.path.join(OUT_DIR, "emblem_transom_frosted.png"))


def gen_dak_beton(size: int = 1024):
    """Bright light-grey weathered concrete terrace & mechanical roof deck (per sat_z20 & nw_3)."""
    n_grid = 4
    y = np.linspace(0, n_grid, size, endpoint=False)[:, None]
    x = np.linspace(0, n_grid, size, endpoint=False)[None, :]
    fx, fy = x % 1.0, y % 1.0
    seam = (np.minimum(fx, 1.0 - fx) < 0.009) | (np.minimum(fy, 1.0 - fy) < 0.009)

    n1 = fbm_tileable(size, 6, 4, seed=801)
    n2 = fbm_tileable(size, 24, 3, seed=802)
    stain = np.clip((n1 - 0.48) * 1.4, 0.0, 1.0)
    v = 204.0 - 24.0 * stain + (n2 - 0.5) * 14.0
    v = np.where(seam, v * 0.72, v)
    r = np.clip(v + 2.0, 110, 236)
    g = np.clip(v + 3.0, 112, 238)
    b = np.clip(v + 1.0, 110, 234)

    Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8), "RGB").save(
        os.path.join(OUT_DIR, "dak_beton_d.png")
    )
    h = np.where(seam, 0.25, 0.72 + (n2 - 0.5) * 0.16)
    height_to_normal(np.clip(h, 0, 1), strength=1.8).save(os.path.join(OUT_DIR, "dak_beton_n.png"))
    rough = np.clip((0.76 + 0.14 * stain + 0.06 * n2) * 255.0, 170, 245).astype(np.uint8)
    Image.fromarray(rough, "L").save(os.path.join(OUT_DIR, "dak_beton_r.png"))


def gen_aspal_jalan(size: int = 1024):
    """Realistic weathered dark-charcoal campus asphalt with fine mineral aggregate."""
    n1 = fbm_tileable(size, 8, 4, seed=811)
    n2 = fbm_tileable(size, 64, 3, seed=812)
    rng = np.random.default_rng(813)
    speck = rng.normal(0.0, 6.0, (size, size)).astype(np.float32)

    base = 60.0 + (n1 - 0.5) * 18.0 + (n2 - 0.5) * 14.0 + speck
    r = np.clip(base, 32, 98)
    g = np.clip(base + 1.5, 34, 100)
    b = np.clip(base + 4.0, 36, 106)
    Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8), "RGB").save(
        os.path.join(OUT_DIR, "aspal_jalan_d.png")
    )
    h = np.clip(0.5 + (n2 - 0.5) * 0.4 + speck * 0.015, 0, 1)
    height_to_normal(h, strength=2.6).save(os.path.join(OUT_DIR, "aspal_jalan_n.png"))
    rough = np.clip((0.82 + 0.12 * (n1 - 0.5)) * 255.0, 185, 246).astype(np.uint8)
    Image.fromarray(rough, "L").save(os.path.join(OUT_DIR, "aspal_jalan_r.png"))


def gen_louver_mep(size: int = 512):
    """Crisp industrial metallic HVAC condenser louver grille."""
    slats = 24
    y = np.linspace(0, slats, size, endpoint=False)[:, None]
    x = np.linspace(0, 1, size, endpoint=False)[None, :]
    fy = y % 1.0
    # Louver slat highlight on top edge, deep dark slot beneath
    slat_h = np.where(fy < 0.35, 0.15 + fy * 0.2, 0.35 + (fy - 0.35) * 0.95)
    # Vertical structural mullions at 0, 0.5, 1.0
    mull = (np.minimum(x, 1.0 - x) < 0.03) | (np.abs(x - 0.5) < 0.02)
    h = np.where(mull, 0.92, slat_h)
    v = np.where(mull, 138.0, 36.0 + 110.0 * slat_h)
    r = np.clip(v, 22, 168)
    g = np.clip(v + 3.0, 24, 172)
    b = np.clip(v + 7.0, 28, 178)
    Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8), "RGB").save(
        os.path.join(OUT_DIR, "louver_mep_d.png")
    )
    height_to_normal(np.clip(h, 0, 1), strength=4.0).save(os.path.join(OUT_DIR, "louver_mep_n.png"))
    rough = np.clip((np.where(mull, 0.40, 0.55 - 0.12 * slat_h)) * 255.0, 80, 190).astype(np.uint8)
    Image.fromarray(rough, "L").save(os.path.join(OUT_DIR, "louver_mep_r.png"))


def gen_medali_plaza(size: int = 1024):
    """Large circular patterned stone medallion for the two lower diamond-paved forecourts
    (exact match to 2026_nov_plaza_high_topdown_drone.jpg & 2025_dec_aerial_rear_side_nw_4.jpg).
    """
    img = Image.new("RGB", (size, size), (222, 217, 206))
    draw = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2

    # Outer square granite frame + recessed dark accent ring
    m0 = int(size * 0.025)
    draw.rectangle([m0, m0, size - m0, size - m0], fill=(216, 211, 199), outline=(92, 96, 102), width=14)
    r1 = int(size * 0.455)
    r2 = int(size * 0.415)
    r3 = int(size * 0.365)
    r4 = int(size * 0.250)
    r5 = int(size * 0.115)

    draw.ellipse([cx - r1, cy - r1, cx + r1, cy + r1], fill=(54, 58, 64))
    draw.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], fill=(212, 207, 196))
    draw.ellipse([cx - r3, cy - r3, cx + r3, cy + r3], fill=(64, 68, 74))

    # 16 radial geometric stone wedges in outer ring
    for i in range(16):
        a0 = math.radians(i * 22.5)
        a1 = math.radians(i * 22.5 + 11.25)
        a2 = math.radians(i * 22.5 - 11.25)
        pts = [
            (cx + math.cos(a2) * r4, cy + math.sin(a2) * r4),
            (cx + math.cos(a0) * r3 * 0.96, cy + math.sin(a0) * r3 * 0.96),
            (cx + math.cos(a1) * r4, cy + math.sin(a1) * r4),
        ]
        col = (224, 218, 206) if i % 2 == 0 else (152, 154, 156)
        draw.polygon(pts, fill=col, outline=(52, 56, 62))

    # Inner dark circle + 8-pointed pale stone floral rosette
    draw.ellipse([cx - r4, cy - r4, cx + r4, cy + r4], fill=(56, 60, 66), outline=(222, 217, 205), width=8)
    for i in range(8):
        a0 = math.radians(i * 45.0)
        al = math.radians(i * 45.0 - 16.0)
        ar = math.radians(i * 45.0 + 16.0)
        tip = r4 * (0.92 if i % 2 == 0 else 0.74)
        mid = r5 * 0.95
        pts = [
            (cx, cy),
            (cx + math.cos(al) * mid, cy + math.sin(al) * mid),
            (cx + math.cos(a0) * tip, cy + math.sin(a0) * tip),
            (cx + math.cos(ar) * mid, cy + math.sin(ar) * mid),
        ]
        col = (228, 223, 212) if i % 2 == 0 else (178, 173, 162)
        draw.polygon(pts, fill=col, outline=(48, 52, 58))
    draw.ellipse([cx - int(r5 * 0.55), cy - int(r5 * 0.55), cx + int(r5 * 0.55), cy + int(r5 * 0.55)],
                 fill=(226, 220, 208), outline=(52, 56, 62), width=6)

    # 4 corner triangular stone inlays
    for dx_s in (-1, 1):
        for dy_s in (-1, 1):
            px = cx + dx_s * int(size * 0.41)
            py = cy + dy_s * int(size * 0.41)
            lr = int(size * 0.036)
            draw.ellipse([px - lr, py - lr, px + lr, py + lr], fill=(64, 68, 74), outline=(218, 212, 200), width=4)

    arr = np.array(img, dtype=np.float32)
    grain = (fbm_tileable(size, 24, 3, seed=821) - 0.5) * 14.0
    arr = np.clip(arr + grain[:, :, None], 0, 255).astype(np.uint8)
    Image.fromarray(arr, "RGB").save(os.path.join(OUT_DIR, "medali_plaza_d.png"))
    lum = np.mean(arr, axis=-1) / 255.0
    height_to_normal(lum, strength=1.5).save(os.path.join(OUT_DIR, "medali_plaza_n.png"))


if __name__ == "__main__":
    gen_genteng_maroon()
    gen_marmer_grigio()
    gen_paving_wajik()
    gen_plaza_granit_krem()
    gen_kompas_inlay()
    gen_rumput_emerald()
    gen_plester_halus()
    gen_transom_frosted_logo()
    gen_dak_beton()
    gen_aspal_jalan()
    gen_louver_mep()
    gen_medali_plaza()
    print("Generated all V2 PBR textures in:", OUT_DIR)
