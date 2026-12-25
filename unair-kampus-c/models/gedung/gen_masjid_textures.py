"""Generate high-resolution (1024x1024) PBR textures for Masjid Ulul 'Azmi UNAIR Kampus C:
  - krawangan_star_d/n/a.png  (white GRC 8-pointed Islamic star mashrabiya with real alpha cutout!)
  - travertine_cream_d/n/r.png (warm cream-beige horizontal ashlar travertine stone)
  - batu_slate_gelap_d/n/r.png (dark charcoal stacked slate/andesite stone strips)
  - beton_atap_d/n/r.png       (weathered light-gray circular flat concrete roof)
  - granit_tangga_abu_d/n.png  (flamed dark-gray granite stair treads)
  - plester_masjid_d/n/r.png   (clean architectural white plaster with subtle panel joints)
"""
import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = r"C:\Mirza Personal\3d-studio-lab\unair-kampus-c\textures\masjid"
os.makedirs(OUT_DIR, exist_ok=True)


def height_to_normal(h: np.ndarray, strength: float = 2.0) -> Image.Image:
    gx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -gx, gy, np.ones_like(h)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    r = np.clip((nx / norm * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    g = np.clip((ny / norm * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    b = np.clip((nz / norm * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(np.stack([r, g, b], axis=-1), "RGB")


def tileable_noise(size: int, freq: int, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    grid = rng.random((freq, freq)).astype(np.float32)
    y = np.linspace(0, freq, size, endpoint=False)
    x = np.linspace(0, freq, size, endpoint=False)
    xi = np.floor(x).astype(int) % freq
    yi = np.floor(y).astype(int) % freq
    xf = x - np.floor(x)
    yf = y - np.floor(y)
    u = xf * xf * (3.0 - 2.0 * xf)
    v = yf * yf * (3.0 - 2.0 * yf)
    x1 = (xi + 1) % freq
    y1 = (yi + 1) % freq
    c00 = grid[np.ix_(yi, xi)]
    c10 = grid[np.ix_(yi, x1)]
    c01 = grid[np.ix_(y1, xi)]
    c11 = grid[np.ix_(y1, x1)]
    return (c00 * (1 - u)[None, :] + c10 * u[None, :]) * (1 - v)[:, None] + (c01 * (1 - u)[None, :] + c11 * u[None, :]) * v[:, None]


def fbm(size: int, base_freq: int = 8, octaves: int = 4, seed: int = 1) -> np.ndarray:
    out = np.zeros((size, size), dtype=np.float32)
    amp, tot = 0.5, 0.0
    for i in range(octaves):
        out += amp * tileable_noise(size, base_freq * (2 ** i), seed + i * 19)
        tot += amp
        amp *= 0.5
    return out / tot


def gen_krawangan_star(size: int = 1024):
    """Ultra-fine, delicate lacy white GRC 8-pointed Islamic star & rosette filigree (8x8 dense tiles,
    ZERO chunky outer square boxes — matches real drone_04 & sv_01 lacy Arabian stonework!).
    """
    n = 8
    cell = size // n
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    lw = max(4, int(cell * 0.055))
    lw_thin = max(3, int(cell * 0.038))

    for iy in range(n):
        for ix in range(n):
            cx = ix * cell + cell * 0.5
            cy = iy * cell + cell * 0.5
            r_outer = cell * 0.49
            r_mid = cell * 0.34
            r_inner = cell * 0.16

            # Delicate 8-pointed star (Rub el Hizb) without heavy square box frame
            for rot in (0.0, 45.0):
                pts = []
                for k in range(4):
                    a = math.radians(rot + k * 90.0 + 45.0)
                    pts.append((cx + math.cos(a) * r_mid, cy + math.sin(a) * r_mid))
                draw.polygon(pts, outline=255, width=lw)

            # Interlocking octagonal star web connecting smoothly to neighboring cells
            oct_pts = []
            for k in range(8):
                a = math.radians(k * 45.0 + 22.5)
                oct_pts.append((cx + math.cos(a) * r_outer, cy + math.sin(a) * r_outer))
            draw.polygon(oct_pts, outline=255, width=lw_thin)

            # 8 delicate radial spokes + corner diamond bridges
            for k in range(8):
                a = math.radians(k * 45.0)
                p1 = (cx + math.cos(a) * r_inner, cy + math.sin(a) * r_inner)
                p2 = (cx + math.cos(a) * r_outer * 1.05, cy + math.sin(a) * r_outer * 1.05)
                draw.line([p1, p2], fill=255, width=lw_thin)

            # Fine inner circular rosette
            draw.ellipse([cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner], outline=255, width=lw_thin)

    h_img = mask.filter(ImageFilter.GaussianBlur(radius=1.8))
    h_arr = np.array(h_img, dtype=np.float32) / 255.0
    a_arr = np.where(np.array(mask) > 90, 255, 0).astype(np.uint8)

    grain = (fbm(size, 16, 4, seed=11) - 0.5) * 12.0
    shade = 0.90 + 0.10 * h_arr
    r = np.clip((240.0 + grain) * shade, 198, 250).astype(np.uint8)
    g = np.clip((239.0 + grain) * shade, 196, 249).astype(np.uint8)
    b = np.clip((235.0 + grain) * shade, 192, 246).astype(np.uint8)

    rgba = np.stack([r, g, b, a_arr], axis=-1)
    Image.fromarray(rgba, "RGBA").save(os.path.join(OUT_DIR, "krawangan_star_rgba.png"))
    height_to_normal(h_arr, strength=4.0).save(os.path.join(OUT_DIR, "krawangan_star_n.png"))


def gen_travertine_cream(size: int = 1024):
    """Warm cream-beige horizontal ashlar travertine stone panels for flanking portal pavilions."""
    rows, cols = 8, 3
    y = np.linspace(0, rows, size, endpoint=False)[:, None]
    x = np.linspace(0, cols, size, endpoint=False)[None, :]
    iy = np.floor(y).astype(int) % rows
    # Running bond horizontal offset
    x_off = (x + 0.5 * (iy % 2)) % cols
    ix = np.floor(x_off).astype(int) % cols
    fy = y % 1.0
    fx = x_off % 1.0

    grout = (np.minimum(fy, 1.0 - fy) < 0.022) | (np.minimum(fx, 1.0 - fx) < 0.008)
    rng = np.random.default_rng(22)
    pvar = rng.uniform(-9.0, 9.0, (rows, cols)).astype(np.float32)[iy, ix]

    # Sedimentary horizontal travertine striations
    n1 = fbm(size, 8, 4, seed=23)
    n_h = tileable_noise(size, 4, seed=24)
    vein = np.sin((y * 2.5 + n1 * 1.4) * math.pi) * 7.0 + (n_h - 0.5) * 10.0

    r = np.where(grout, 152.0, 218.0 + pvar + vein)
    g = np.where(grout, 144.0, 207.0 + pvar + vein * 0.95)
    b = np.where(grout, 132.0, 189.0 + pvar + vein * 0.85)

    Image.fromarray(np.clip(np.stack([r, g, b], axis=-1), 0, 255).astype(np.uint8), "RGB").save(
        os.path.join(OUT_DIR, "travertine_cream_d.png")
    )
    h = np.where(grout, 0.25, 0.78 + 0.06 * n1)
    height_to_normal(np.clip(h, 0, 1), strength=1.8).save(os.path.join(OUT_DIR, "travertine_cream_n.png"))
    rough = np.clip((np.where(grout, 0.88, 0.46) + 0.14 * (n1 - 0.5)) * 255.0, 80, 235).astype(np.uint8)
    Image.fromarray(rough, "L").save(os.path.join(OUT_DIR, "travertine_cream_r.png"))


def gen_batu_slate_gelap(size: int = 1024):
    """Dark charcoal stacked slate/andesite stone strips (signage wall, planters, ground piers)."""
    rows, cols = 20, 4
    y = np.linspace(0, rows, size, endpoint=False)[:, None]
    x = np.linspace(0, cols, size, endpoint=False)[None, :]
    iy = np.floor(y).astype(int) % rows
    x_off = (x + 0.37 * iy) % cols
    ix = np.floor(x_off).astype(int) % cols
    fy = y % 1.0
    fx = x_off % 1.0

    seam = (np.minimum(fy, 1.0 - fy) < 0.06) | (np.minimum(fx, 1.0 - fx) < 0.014)
    rng = np.random.default_rng(33)
    svar = rng.uniform(-18.0, 22.0, (rows, cols)).astype(np.float32)[iy, ix]
    depth = rng.uniform(0.55, 1.0, (rows, cols)).astype(np.float32)[iy, ix]
    grain = (fbm(size, 24, 4, seed=34) - 0.5) * 18.0

    base = 68.0 + svar + grain
    r = np.where(seam, 28.0, base)
    g = np.where(seam, 30.0, base + 2.0)
    b = np.where(seam, 33.0, base + 5.0)

    Image.fromarray(np.clip(np.stack([r, g, b], axis=-1), 16, 130).astype(np.uint8), "RGB").save(
        os.path.join(OUT_DIR, "batu_slate_gelap_d.png")
    )
    h = np.where(seam, 0.12, depth * 0.85 + grain / 160.0)
    height_to_normal(np.clip(h, 0, 1), strength=3.8).save(os.path.join(OUT_DIR, "batu_slate_gelap_n.png"))
    rough = np.clip((0.76 + 0.14 * (1.0 - depth)) * 255.0, 150, 242).astype(np.uint8)
    Image.fromarray(rough, "L").save(os.path.join(OUT_DIR, "batu_slate_gelap_r.png"))


def gen_beton_atap(size: int = 1024):
    """Weathered light-gray waterproof flat concrete roof membrane."""
    n1 = fbm(size, 4, 5, seed=44)
    n2 = fbm(size, 16, 4, seed=45)
    # Subtle water staining patches
    stain = np.clip((n1 - 0.45) * 1.8, 0.0, 1.0)
    v = 186.0 - 44.0 * stain + (n2 - 0.5) * 16.0
    r = np.clip(v, 110, 212)
    g = np.clip(v + 2.0, 112, 214)
    b = np.clip(v + 4.0, 114, 216)

    Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8), "RGB").save(
        os.path.join(OUT_DIR, "beton_atap_d.png")
    )
    height_to_normal(0.4 * n1 + 0.6 * n2, strength=1.2).save(os.path.join(OUT_DIR, "beton_atap_n.png"))
    rough = np.clip((0.80 + 0.14 * stain + 0.06 * n2) * 255.0, 180, 248).astype(np.uint8)
    Image.fromarray(rough, "L").save(os.path.join(OUT_DIR, "beton_atap_r.png"))


def gen_granit_tangga_abu(size: int = 1024):
    """Flamed medium-dark gray granite for grand plaza stairs."""
    n1 = fbm(size, 16, 4, seed=55)
    n2 = fbm(size, 64, 3, seed=56)
    v = 104.0 + (n1 - 0.5) * 16.0 + (n2 - 0.5) * 14.0
    r = np.clip(v, 70, 138)
    g = np.clip(v + 2.0, 72, 140)
    b = np.clip(v + 5.0, 74, 144)
    Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8), "RGB").save(
        os.path.join(OUT_DIR, "granit_tangga_abu_d.png")
    )
    height_to_normal(n2, strength=1.6).save(os.path.join(OUT_DIR, "granit_tangga_abu_n.png"))


def gen_plester_masjid(size: int = 1024):
    """Clean bright white architectural stucco/ACP with subtle panel joints for drum & minaret."""
    n1 = fbm(size, 8, 4, seed=66)
    n2 = fbm(size, 32, 3, seed=67)
    y = np.linspace(0, 4, size, endpoint=False)[:, None]
    fy = y % 1.0
    joint = np.minimum(fy, 1.0 - fy) < 0.008
    v = np.where(joint, 212.0, 242.0 + (n1 - 0.5) * 8.0 + (n2 - 0.5) * 5.0)
    Image.fromarray(np.clip(np.stack([v, v, v - 2.0], axis=-1), 195, 252).astype(np.uint8), "RGB").save(
        os.path.join(OUT_DIR, "plester_masjid_d.png")
    )
    h = np.where(joint, 0.35, 0.72 + 0.08 * n2)
    height_to_normal(np.clip(h, 0, 1), strength=1.0).save(os.path.join(OUT_DIR, "plester_masjid_n.png"))
    rough = np.clip((0.70 + 0.14 * n1) * 255.0, 155, 228).astype(np.uint8)
    Image.fromarray(rough, "L").save(os.path.join(OUT_DIR, "plester_masjid_r.png"))


if __name__ == "__main__":
    gen_krawangan_star()
    gen_travertine_cream()
    gen_batu_slate_gelap()
    gen_beton_atap()
    gen_granit_tangga_abu()
    gen_plester_masjid()
    print("Generated all Masjid Ulul 'Azmi PBR textures in:", OUT_DIR)
