r"""Generate high-resolution (1024px–2048px) PBR texture & decal suite for
Gedung #3: Fraternal Twin Towers — GKB NANO (FTMM) & Gedung NANI (Fakultas Farmasi)
UNAIR Kampus C (MERR-C, Surabaya).

Outputs into: C:\Mirza Personal\3d-studio-lab\unair-kampus-c\textures\gkb_nano_nani\
All maps are seamlessly tileable (except emblem decals).
"""
import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

OUT_DIR = r"C:\Mirza Personal\3d-studio-lab\unair-kampus-c\textures\gkb_nano_nani"
LOGO_PATH = r"C:\Mirza Personal\3d-studio-lab\unair-kampus-c\references\logo_unair.png"
os.makedirs(OUT_DIR, exist_ok=True)


def save_rgb(arr: np.ndarray, name: str):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").save(os.path.join(OUT_DIR, name))


def save_gray(arr: np.ndarray, name: str):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "L").save(os.path.join(OUT_DIR, name))


def height_to_normal(h: np.ndarray, strength: float = 2.0, name: str = None) -> Image.Image:
    gx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -gx, gy, np.ones_like(h)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    r = np.clip((nx / norm * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    g = np.clip((ny / norm * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    b = np.clip((nz / norm * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    img = Image.fromarray(np.stack([r, g, b], axis=-1), "RGB")
    if name:
        img.save(os.path.join(OUT_DIR, name))
    return img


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
        freq = min(size // 2, base_freq * (2 ** i))
        out += amp * tileable_noise(size, max(2, freq), seed + i * 29)
        tot += amp
        amp *= 0.5
    return out / max(tot, 1e-6)


def load_font(size: int, bold: bool = True):
    candidates = [
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\calibrib.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


# ---------------------------------------------------------------- 1. ACP Panel Helper
def gen_acp_panel(prefix: str, base_rgb, size: int = 1024, rows: int = 4, cols: int = 4,
                  seam_frac: float = 0.012, panel_var: float = 5.0, grime: float = 0.04,
                  base_rough: float = 0.42, seam_rough: float = 0.85, seed: int = 10):
    y = np.linspace(0, rows, size, endpoint=False)[:, None]
    x = np.linspace(0, cols, size, endpoint=False)[None, :]
    iy = np.floor(y).astype(int) % rows
    ix = np.floor(x).astype(int) % cols
    fy = y % 1.0
    fx = x % 1.0

    seam_h = np.minimum(fy, 1.0 - fy) < seam_frac
    seam_v = np.minimum(fx, 1.0 - fx) < (seam_frac * cols / rows)
    seam = seam_h | seam_v

    rng = np.random.default_rng(seed)
    pvar = rng.uniform(-panel_var, panel_var, (rows, cols)).astype(np.float32)[iy, ix]
    n_fine = fbm(size, 16, 4, seed=seed + 3) - 0.5
    n_streak = tileable_noise(size, max(8, cols * 8), seed=seed + 7)
    # Subtle rain-streak grime just below each horizontal seam
    streak_mask = np.exp(-fy * 4.5) * np.clip(n_streak * 1.4 - 0.25, 0.0, 1.0) * grime

    # Subtle bevel shadow adjacent to seams
    bevel_h = np.clip((0.028 - np.minimum(fy, 1.0 - fy)) / 0.028, 0.0, 1.0)
    bevel_v = np.clip((0.028 * cols / rows - np.minimum(fx, 1.0 - fx)) / (0.028 * cols / rows), 0.0, 1.0)
    bevel = np.maximum(bevel_h, bevel_v)

    shade = 1.0 - streak_mask - 0.05 * bevel
    br, bg, bb = base_rgb
    r = np.where(seam, br * 0.48, (br + pvar + n_fine * 6.0) * shade)
    g = np.where(seam, bg * 0.48, (bg + pvar + n_fine * 6.0) * shade)
    b = np.where(seam, bb * 0.49, (bb + pvar + n_fine * 6.0) * shade)
    save_rgb(np.stack([r, g, b], axis=-1), f"{prefix}_d.png")

    h = np.where(seam, 0.15, 0.85 - 0.12 * bevel + n_fine * 0.04)
    height_to_normal(np.clip(h, 0, 1), strength=3.0, name=f"{prefix}_n.png")

    rough = np.where(seam, seam_rough, base_rough + n_fine * 0.10 + streak_mask * 1.8)
    save_gray(np.clip(rough, 0.08, 0.96) * 255.0, f"{prefix}_r.png")


# ---------------------------------------------------------------- 2. Curtain-Wall & Ribbon Glass
def gen_kaca_ribbon(size: int = 1024):
    """Dark blue-gray architectural ribbon window glass with subtle vertical cream blinds."""
    x = np.linspace(0, 1, size, endpoint=False)[None, :]
    y = np.linspace(0, 1, size, endpoint=False)[:, None]
    # Vertical blind slats subtle behind glass
    slat = 0.5 + 0.5 * np.sin(x * 2.0 * math.pi * 64.0)
    # Variation per window zone (some blinds lowered more than others)
    n_zone = tileable_noise(size, 6, seed=71)
    blind_on = np.clip((0.88 - y) * 3.0 + (n_zone - 0.45) * 1.4, 0.0, 1.0)
    blind_col = (0.06 + 0.16 * slat) * blind_on * (0.35 + 0.65 * n_zone)
    n_subtle = fbm(size, 8, 3, seed=72) - 0.5
    grad = 0.85 + 0.25 * (1.0 - y)

    r = 18.0 * grad + blind_col * 165.0 + n_subtle * 8.0
    g = 30.0 * grad + blind_col * 162.0 + n_subtle * 8.0
    b = 46.0 * grad + blind_col * 150.0 + n_subtle * 10.0
    save_rgb(np.stack([r, g, b], axis=-1), "kaca_ribbon_d.png")

    h = 0.5 + 0.03 * n_subtle + 0.008 * np.sin(x * 2.0 * math.pi * 4.0)
    height_to_normal(h, strength=0.6, name="kaca_ribbon_n.png")
    rough = np.clip(0.06 + 0.05 * np.abs(n_subtle) + 0.015 * blind_on, 0.04, 0.18)
    save_gray(rough * 255.0, "kaca_ribbon_r.png")


def gen_kaca_spine(prefix: str, tint_rgb, size: int = 1024, seed: int = 81):
    """Reflective low-E curtain wall for central spines with subtle floor-slab shadow bands."""
    x = np.linspace(0, 1, size, endpoint=False)[None, :]
    y = np.linspace(0, 1, size, endpoint=False)[:, None]
    # 2 horizontal glass courses per tile (floor slab dark strip behind spandrel glass)
    fy = (y * 2.0) % 1.0
    fx = (x * 2.0) % 1.0
    slab = (fy < 0.22).astype(np.float32)
    mullion = (np.minimum(fy, 1.0 - fy) < 0.018) | (np.minimum(fx, 1.0 - fx) < 0.016)
    n1 = fbm(size, 6, 3, seed=seed) - 0.5
    grad = 0.78 + 0.30 * (1.0 - fy)

    tr, tg, tb = tint_rgb
    r = np.where(mullion, tr * 0.35, tr * grad * (1.0 - 0.42 * slab) + n1 * 12.0)
    g = np.where(mullion, tg * 0.35, tg * grad * (1.0 - 0.42 * slab) + n1 * 12.0)
    b = np.where(mullion, tb * 0.35, tb * grad * (1.0 - 0.40 * slab) + n1 * 14.0)
    save_rgb(np.stack([r, g, b], axis=-1), f"{prefix}_d.png")

    h = np.where(mullion, 0.35, 0.55 + 0.02 * n1)
    height_to_normal(h, strength=1.2, name=f"{prefix}_n.png")
    rough = np.where(mullion, 0.38, np.clip(0.055 + 0.04 * np.abs(n1), 0.04, 0.14))
    save_gray(rough * 255.0, f"{prefix}_r.png")


# ---------------------------------------------------------------- 3. Solar PV PLTS (2048px)
def gen_panel_surya_plts(size: int = 2048):
    """Hyper-detailed monocrystalline dark navy-indigo solar PV module (6x10 silicon cells,
    white diamond cell corners, fine silver busbars, brushed aluminum outer frame).
    """
    cols, rows = 6, 10
    img = Image.new("RGB", (size, size), (210, 215, 222))
    h_img = Image.new("L", (size, size), 225)
    r_img = Image.new("L", (size, size), 105)  # frame ~0.41 roughness

    d = ImageDraw.Draw(img)
    dh = ImageDraw.Draw(h_img)
    dr = ImageDraw.Draw(r_img)

    pad = int(size * 0.028)
    inner_x0, inner_y0 = pad, pad
    inner_x1, inner_y1 = size - pad, size - pad
    # White EVA backsheet inside aluminum frame
    d.rectangle([inner_x0, inner_y0, inner_x1, inner_y1], fill=(214, 220, 228))
    dh.rectangle([inner_x0, inner_y0, inner_x1, inner_y1], fill=135)
    dr.rectangle([inner_x0, inner_y0, inner_x1, inner_y1], fill=55)

    gap = max(6, int(size * 0.0045))
    cw = (inner_x1 - inner_x0 - gap * (cols + 1)) / cols
    ch = (inner_y1 - inner_y0 - gap * (rows + 1)) / rows
    cham = min(cw, ch) * 0.12

    rng = np.random.default_rng(101)
    for iy in range(rows):
        for ix in range(cols):
            x0 = inner_x0 + gap + ix * (cw + gap)
            y0 = inner_y0 + gap + iy * (ch + gap)
            x1, y1 = x0 + cw, y0 + ch
            # Subtle wafer-to-wafer blue/indigo variation
            dv = int(rng.integers(-8, 9))
            cell_col = (
                max(6, 14 + dv // 2),
                max(14, 28 + dv),
                max(42, 74 + dv * 2),
            )
            pts = [
                (x0 + cham, y0), (x1 - cham, y0),
                (x1, y0 + cham), (x1, y1 - cham),
                (x1 - cham, y1), (x0 + cham, y1),
                (x0, y1 - cham), (x0, y0 + cham),
            ]
            d.polygon(pts, fill=cell_col)
            dh.polygon(pts, fill=145)
            dr.polygon(pts, fill=24)  # glossy glass ~0.095 roughness

            # Very fine horizontal silver fingers
            for fi in range(1, 12):
                fy = y0 + (y1 - y0) * fi / 12.0
                d.line([(x0 + 2, fy), (x1 - 2, fy)], fill=(80, 102, 138), width=1)
            # 3 crisp vertical silver busbars per cell
            for bi in (0.22, 0.50, 0.78):
                bx = x0 + (x1 - x0) * bi
                d.line([(bx, y0), (bx, y1)], fill=(182, 194, 210), width=max(2, int(size * 0.0018)))

    # Outer frame bevel highlight line
    d.rectangle([0, 0, size - 1, size - 1], outline=(165, 172, 182), width=max(3, pad // 6))
    d.rectangle([inner_x0 - 2, inner_y0 - 2, inner_x1 + 2, inner_y1 + 2], outline=(95, 102, 112), width=3)

    img.save(os.path.join(OUT_DIR, "panel_surya_plts_d.png"))
    h_arr = np.array(h_img.filter(ImageFilter.GaussianBlur(radius=1.2)), dtype=np.float32) / 255.0
    height_to_normal(h_arr, strength=2.6, name="panel_surya_plts_n.png")
    r_img.save(os.path.join(OUT_DIR, "panel_surya_plts_r.png"))


# ---------------------------------------------------------------- 4. Standing-Seam White Metal Roof
def gen_atap_metal_putih(size: int = 1024):
    """Bright off-white standing-seam metal roof for NANO East hipped auditorium roof."""
    seams = 16
    x = np.linspace(0, seams, size, endpoint=False)[None, :]
    fx = x % 1.0
    rib = (fx < 0.07) | (fx > 0.93)
    rib_top = (fx < 0.03) | (fx > 0.97)
    n1 = fbm(size, 8, 4, seed=112) - 0.5
    n2 = fbm(size, 24, 3, seed=113) - 0.5

    v = 224.0 + n1 * 12.0 + n2 * 6.0
    v = np.where(rib, v - 22.0, v)
    v = np.where(rib_top, v + 28.0, v)
    save_rgb(np.stack([v, v + 1.5, v + 3.5], axis=-1), "atap_metal_putih_d.png")

    h = np.where(rib_top, 0.95, np.where(rib, 0.65, 0.35 + 0.04 * n1))
    height_to_normal(h, strength=4.2, name="atap_metal_putih_n.png")
    rough = np.clip(0.36 + 0.14 * np.abs(n1) + 0.08 * np.where(rib, -0.5, 0.0), 0.22, 0.65)
    save_gray(rough * 255.0, "atap_metal_putih_r.png")


# ---------------------------------------------------------------- 5. Weathered Concrete Roof Deck
def gen_beton_atap_weathered(size: int = 1024):
    """Weathered pale-gray flat waterproof concrete roof with expansion joints & rain patches."""
    n1 = fbm(size, 4, 5, seed=121)
    n2 = fbm(size, 16, 4, seed=122)
    n3 = fbm(size, 48, 3, seed=123)
    y = np.linspace(0, 4, size, endpoint=False)[:, None]
    x = np.linspace(0, 4, size, endpoint=False)[None, :]
    joint = (np.minimum(y % 1.0, 1.0 - (y % 1.0)) < 0.008) | (np.minimum(x % 1.0, 1.0 - (x % 1.0)) < 0.008)
    stain = np.clip((n1 - 0.42) * 1.9, 0.0, 1.0)
    v = np.where(joint, 108.0, 174.0 - 46.0 * stain + (n2 - 0.5) * 18.0 + (n3 - 0.5) * 10.0)
    save_rgb(np.stack([v, v + 1.5, v + 3.0], axis=-1), "beton_atap_weathered_d.png")
    h = np.where(joint, 0.18, 0.55 + 0.22 * n2 + 0.15 * n3)
    height_to_normal(h, strength=1.8, name="beton_atap_weathered_n.png")
    rough = np.clip(0.76 + 0.15 * stain + 0.07 * n2, 0.62, 0.96)
    save_gray(rough * 255.0, "beton_atap_weathered_r.png")


# ---------------------------------------------------------------- 6. Split-Face Andesite Stone (2048px)
def gen_batu_andesit_gelap(size: int = 2048):
    """Split-face coursed dark-gray natural andesite stone blocks (14x5 running bond)."""
    rows, cols = 14, 5
    y = np.linspace(0, rows, size, endpoint=False)[:, None]
    x = np.linspace(0, cols, size, endpoint=False)[None, :]
    iy = np.floor(y).astype(int) % rows
    x_off = (x + 0.48 * (iy % 2) + 0.17 * ((iy // 2) % 3)) % cols
    ix = np.floor(x_off).astype(int) % cols
    fy = y % 1.0
    fx = x_off % 1.0

    seam = (np.minimum(fy, 1.0 - fy) < 0.042) | (np.minimum(fx, 1.0 - fx) < 0.015)
    rng = np.random.default_rng(131)
    svar = rng.uniform(-16.0, 22.0, (rows, cols)).astype(np.float32)[iy, ix]
    depth = rng.uniform(0.55, 1.0, (rows, cols)).astype(np.float32)[iy, ix]
    n1 = fbm(size, 16, 4, seed=132) - 0.5
    n2 = fbm(size, 64, 3, seed=133) - 0.5

    # Slight horizontal cleft striations
    cleft = np.sin((fy * 7.0 + n1 * 2.2) * math.pi) * 5.0
    base = 76.0 + svar + n1 * 22.0 + n2 * 16.0 + cleft
    r = np.where(seam, 34.0, base)
    g = np.where(seam, 36.0, base + 2.0)
    b = np.where(seam, 39.0, base + 5.0)
    save_rgb(np.stack([r, g, b], axis=-1), "batu_andesit_gelap_d.png")

    h = np.where(seam, 0.10, depth * 0.78 + n1 * 0.22 + n2 * 0.12)
    height_to_normal(np.clip(h, 0, 1), strength=4.2, name="batu_andesit_gelap_n.png")
    rough = np.clip(np.where(seam, 0.92, 0.72 + 0.16 * (1.0 - depth) + n2 * 0.10), 0.55, 0.96)
    save_gray(rough * 255.0, "batu_andesit_gelap_r.png")


# ---------------------------------------------------------------- 7. Monument Cast Concrete
def gen_beton_monumen(size: int = 1024):
    """Smooth cast medium-gray architectural concrete for NANI signage monument wall."""
    n1 = fbm(size, 6, 4, seed=141) - 0.5
    n2 = fbm(size, 24, 4, seed=142) - 0.5
    v = 136.0 + n1 * 22.0 + n2 * 10.0
    save_rgb(np.stack([v, v + 2.0, v + 5.0], axis=-1), "beton_monumen_d.png")
    height_to_normal(0.5 + 0.2 * n1 + 0.18 * n2, strength=1.5, name="beton_monumen_n.png")
    rough = np.clip(0.68 + 0.16 * n1 + 0.08 * n2, 0.52, 0.92)
    save_gray(rough * 255.0, "beton_monumen_r.png")


# ---------------------------------------------------------------- 8. Travertine Pedestal (C60)
def gen_travertine_pedestal(size: int = 1024):
    """Warm sandy-beige textured travertine/stucco plaster (#C8B598) for NANO C60 pedestal."""
    n1 = fbm(size, 8, 4, seed=151) - 0.5
    n2 = fbm(size, 32, 3, seed=152) - 0.5
    y = np.linspace(0, 6, size, endpoint=False)[:, None]
    vein = np.sin((y * 3.0 + n1 * 2.2) * math.pi) * 6.5
    r = 198.0 + n1 * 18.0 + n2 * 10.0 + vein
    g = 179.0 + n1 * 16.0 + n2 * 9.0 + vein * 0.92
    b = 149.0 + n1 * 14.0 + n2 * 8.0 + vein * 0.85
    save_rgb(np.stack([r, g, b], axis=-1), "travertine_pedestal_d.png")
    height_to_normal(0.5 + 0.22 * n1 + 0.20 * n2, strength=2.2, name="travertine_pedestal_n.png")
    rough = np.clip(0.62 + 0.18 * n1 + 0.10 * n2, 0.48, 0.90)
    save_gray(rough * 255.0, "travertine_pedestal_r.png")


# ---------------------------------------------------------------- 9. Boulevard Checkerboard & Herringbone Paving
def gen_paving_boulevard(size: int = 1024):
    """Maliboronair boulevard paving: large dark-gray square pavers framed by cream granite bands."""
    n = 4
    cell = size // n
    img = Image.new("RGB", (size, size), (196, 190, 178))  # cream granite border
    h_img = Image.new("L", (size, size), 185)
    r_img = Image.new("L", (size, size), 178)

    d = ImageDraw.Draw(img)
    dh = ImageDraw.Draw(h_img)
    dr = ImageDraw.Draw(r_img)
    border = int(cell * 0.13)
    rng = np.random.default_rng(161)

    for iy in range(n):
        for ix in range(n):
            x0, y0 = ix * cell + border, iy * cell + border
            x1, y1 = (ix + 1) * cell - border, (iy + 1) * cell - border
            dv = int(rng.integers(-10, 11))
            d.rectangle([x0, y0, x1, y1], fill=(128 + dv, 130 + dv, 133 + dv))
            dh.rectangle([x0, y0, x1, y1], fill=165)
            dr.rectangle([x0, y0, x1, y1], fill=198)
            # Subtle thin inner paver split (2x2 sub-tiles)
            mx, my = (x0 + x1) // 2, (y0 + y1) // 2
            d.line([(mx, y0), (mx, y1)], fill=(96, 98, 102), width=2)
            d.line([(x0, my), (x1, my)], fill=(96, 98, 102), width=2)
            dh.line([(mx, y0), (mx, y1)], fill=90, width=2)
            dh.line([(x0, my), (x1, my)], fill=90, width=2)

    arr = np.array(img, dtype=np.float32) + (fbm(size, 24, 3, seed=162) - 0.5)[..., None] * 14.0
    save_rgb(arr, "paving_boulevard_d.png")
    h_arr = np.array(h_img.filter(ImageFilter.GaussianBlur(radius=1.0)), dtype=np.float32) / 255.0
    height_to_normal(h_arr + (fbm(size, 32, 3, seed=163) - 0.5) * 0.08, strength=2.4, name="paving_boulevard_n.png")
    r_arr = np.array(r_img, dtype=np.float32) + (fbm(size, 16, 3, seed=164) - 0.5) * 20.0
    save_gray(r_arr, "paving_boulevard_r.png")


def gen_paving_herringbone(size: int = 1024):
    """Light-gray interlocking herringbone/zigzag concrete pavers for drop-off forecourts."""
    bricks_u = 16
    cell = size // bricks_u
    img = Image.new("RGB", (size, size), (84, 86, 89))
    h_img = Image.new("L", (size, size), 50)
    d = ImageDraw.Draw(img)
    dh = ImageDraw.Draw(h_img)
    rng = np.random.default_rng(171)

    for iy in range(-1, bricks_u + 2):
        for ix in range(-1, bricks_u + 2):
            bx = ix * cell
            by = iy * cell
            dv = int(rng.integers(-14, 15))
            warm = int(rng.integers(-4, 6))
            col = (156 + dv + warm, 154 + dv, 150 + dv - warm)
            if (ix + iy) % 2 == 0:
                rect = [bx + 2, by + 2, bx + cell * 2 - 2, by + cell - 2]
            else:
                rect = [bx + 2, by + 2, bx + cell - 2, by + cell * 2 - 2]
            d.rectangle(rect, fill=col)
            dh.rectangle(rect, fill=205)

    arr = np.array(img, dtype=np.float32) + (fbm(size, 32, 3, seed=172) - 0.5)[..., None] * 14.0
    save_rgb(arr, "paving_herringbone_d.png")
    h_arr = np.array(h_img.filter(ImageFilter.GaussianBlur(radius=1.0)), dtype=np.float32) / 255.0
    height_to_normal(h_arr + (fbm(size, 48, 2, seed=173) - 0.5) * 0.08, strength=2.8, name="paving_herringbone_n.png")
    save_gray(np.clip(185.0 + (fbm(size, 24, 3, seed=174) - 0.5) * 32.0, 145, 232), "paving_herringbone_r.png")


# ---------------------------------------------------------------- 10. Dark Vertical Louver Blades
def gen_louver_gelap(size: int = 1024):
    """Dark charcoal-gray vertical metal louver blades with deep recessed shadow grooves."""
    blades = 24
    x = np.linspace(0, blades, size, endpoint=False)[None, :]
    fx = np.broadcast_to(x % 1.0, (size, size))
    slot = fx < 0.34
    edge = (fx >= 0.34) & (fx < 0.44)
    n1 = fbm(size, 12, 3, seed=181) - 0.5

    base = np.where(slot, 24.0, np.where(edge, 88.0, 62.0)) + n1 * 8.0
    save_rgb(np.stack([base, base + 2.0, base + 5.0], axis=-1), "louver_gelap_d.png")
    h = np.where(slot, 0.08, np.where(edge, 0.92, 0.72 - (fx - 0.44) * 0.28)) + n1 * 0.04
    height_to_normal(np.clip(h, 0, 1), strength=5.0, name="louver_gelap_n.png")
    rough = np.where(slot, 0.90, 0.44 + 0.08 * n1)
    save_gray(np.clip(rough, 0.28, 0.95) * 255.0, "louver_gelap_r.png")


# ---------------------------------------------------------------- 11. UNAIR Logo Decals
def prepare_circular_unair_logo(out_size: int = 1024) -> Image.Image:
    """Load official logo_unair.png, circular-mask cleanly, boost contrast slightly for AgX."""
    src = Image.open(LOGO_PATH).convert("RGBA")
    # Find tight bounding box of non-transparent (or non-white) pixels
    arr = np.array(src)
    if arr[..., 3].min() < 240:
        mask = arr[..., 3] > 20
    else:
        mask = (arr[..., 0] < 248) | (arr[..., 1] < 248) | (arr[..., 2] < 248)
    ys, xs = np.where(mask)
    if len(xs) > 0:
        x0, x1 = int(xs.min()), int(xs.max()) + 1
        y0, y1 = int(ys.min()), int(ys.max()) + 1
        src = src.crop((x0, y0, x1, y1))

    # Pad to square centered
    w, h = src.size
    side = max(w, h)
    sq = Image.new("RGBA", (side, side), (255, 255, 255, 0))
    sq.paste(src, ((side - w) // 2, (side - h) // 2), src)
    sq = sq.resize((out_size, out_size), Image.Resampling.LANCZOS)

    # Smooth circular alpha mask
    alpha_mask = Image.new("L", (out_size, out_size), 0)
    md = ImageDraw.Draw(alpha_mask)
    pad = int(out_size * 0.015)
    md.ellipse([pad, pad, out_size - pad, out_size - pad], fill=255)

    # White circular backing behind logo so Garuda crest pops crisply on dark glass or stone
    out = Image.new("RGBA", (out_size, out_size), (0, 0, 0, 0))
    bg = Image.new("RGBA", (out_size, out_size), (242, 245, 250, 255))
    out.paste(bg, (0, 0), alpha_mask)
    out.alpha_composite(sq)

    # Apply circular mask to final alpha
    r, g, b, a = out.split()
    a = Image.fromarray(np.minimum(np.array(a), np.array(alpha_mask)))
    out = Image.merge("RGBA", (r, g, b, a))
    out = ImageEnhance.Contrast(out).enhance(1.06)
    return out


def gen_emblems():
    logo_rgba = prepare_circular_unair_logo(1024)
    logo_rgba.save(os.path.join(OUT_DIR, "emblem_unair_circle.png"))

    # GKB NANO West Crown Pylon composite panel (1024x1024 -> stretched slightly on 8.37x3.65m face;
    # better use 1024x480 or 1536x768 to match exact pylon aspect ~8.37 x 3.65 = 2.29:1! Wait: make it 1536x768 = 2.0:1,
    # centered circular logo with UNAIR text underneath so zero distortion!)
    W, H = 1536, 768
    panel = Image.new("RGB", (W, H), (30, 88, 168))  # Vibrant AgX-calibrated cerulean-royal blue
    pd = ImageDraw.Draw(panel)

    # Subtle vertical panel seam lines
    for sx in range(W // 6, W, W // 6):
        pd.line([(sx, 0), (sx, H)], fill=(22, 70, 140), width=3)

    # Crisp thin white inner frame
    m = 34
    pd.rectangle([m, m, W - m, H - m], outline=(235, 240, 248), width=14)

    # Large white circular UNAIR emblem in upper center + bold white UNAIR underneath
    em_sz = 460
    em = logo_rgba.resize((em_sz, em_sz), Image.Resampling.LANCZOS)
    ex = (W - em_sz) // 2
    ey = 72
    panel.paste(em, (ex, ey), em)

    fnt = load_font(128, bold=True)
    text = "UNAIR"
    bbox = pd.textbbox((0, 0), text, font=fnt)
    tw = bbox[2] - bbox[0]
    tx = (W - tw) // 2
    ty = ey + em_sz + 18
    # Subtle drop shadow
    pd.text((tx + 5, ty + 6), text, font=fnt, fill=(14, 42, 92))
    pd.text((tx, ty), text, font=fnt, fill=(244, 246, 250))

    panel.save(os.path.join(OUT_DIR, "emblem_nano_pylon.png"))


# ---------------------------------------------------------------- 12. Worn Aggregate Asphalt (1024px)
def gen_asphalt_worn(size: int = 1024):
    """Fine dark stone-aggregate asphalt with subtle tire-track wear streaks, pebble relief,
    and varied oil/sun-bleached roughness (0.72–0.94)."""
    n_macro = fbm(size, 4, 4, seed=201)
    n_med = fbm(size, 16, 4, seed=202)
    rng = np.random.default_rng(203)
    # High-frequency pebble grit (tileable per-pixel sparkle!)
    grit = rng.normal(0.0, 1.0, (size, size)).astype(np.float32)
    grit_blur = np.array(
        Image.fromarray(np.clip((grit * 0.25 + 0.5) * 255.0, 0, 255).astype(np.uint8), "L")
        .filter(ImageFilter.GaussianBlur(radius=0.6)),
        dtype=np.float32,
    ) / 255.0 - 0.5

    # Subtle directional wear streaks along Y (driveway/road rolling direction)
    x = np.linspace(0, 1, size, endpoint=False)[None, :]
    streak = (
        0.5 + 0.5 * np.sin((x * 4.0 + 0.15) * math.pi)
    ) ** 2 * 0.08 + tileable_noise(size, 8, seed=204) * 0.08
    oil = np.clip((n_macro - 0.56) * 2.4, 0.0, 1.0) * 0.16

    base = 44.0 + (n_macro - 0.5) * 14.0 + (n_med - 0.5) * 10.0 + grit_blur * 28.0
    base = base * (1.0 + streak - oil)
    # Light tiny quartz aggregate speckles (subtle!)
    speckle = (rng.random((size, size)) > 0.965).astype(np.float32) * rng.uniform(14.0, 32.0, (size, size))
    r = base + speckle + 0.5
    g = base + speckle + 1.0
    b = base + speckle + 3.0
    save_rgb(np.stack([r, g, b], axis=-1), "asphalt_worn_d.png")

    h = 0.50 + 0.16 * n_med + 0.34 * grit_blur + (speckle / 90.0)
    height_to_normal(np.clip(h, 0.0, 1.0), strength=3.6, name="asphalt_worn_n.png")

    rough = 0.88 - oil * 0.85 - streak * 0.35 + (n_med - 0.5) * 0.12 - grit_blur * 0.12
    save_gray(np.clip(rough, 0.72, 0.94) * 255.0, "asphalt_worn_r.png")


# ---------------------------------------------------------------- 13. Hexagonal Molecular Marble Lobby Floor (1024px)
def gen_marmer_lobby_hex(size: int = 1024):
    """Polished warm cream marble tiles inlaid with crisp dark-charcoal hexagonal/molecular
    geometric accent borders (matching GKB NANO lobby floor in vid3 02:42–02:44)."""
    n_vein1 = fbm(size, 4, 5, seed=211)
    n_vein2 = fbm(size, 12, 4, seed=212)
    y = np.linspace(0, 1, size, endpoint=False)[:, None]
    x = np.linspace(0, 1, size, endpoint=False)[None, :]

    # Warm cream marble base with flowing mineral veins
    vein = np.abs(np.sin((x * 3.0 + y * 2.0 + n_vein1 * 2.6) * math.pi))
    vein_soft = np.clip(1.0 - vein * 4.5, 0.0, 1.0)
    vein2 = np.clip(1.0 - np.abs(np.sin((x * 6.0 - y * 4.0 + n_vein2 * 1.9) * math.pi)) * 7.0, 0.0, 1.0)
    r = 232.0 - vein_soft * 22.0 - vein2 * 12.0 + (n_vein2 - 0.5) * 8.0
    g = 223.0 - vein_soft * 24.0 - vein2 * 13.0 + (n_vein2 - 0.5) * 8.0
    b = 207.0 - vein_soft * 24.0 - vein2 * 14.0 + (n_vein2 - 0.5) * 8.0

    img = Image.fromarray(np.clip(np.stack([r, g, b], axis=-1), 0, 255).astype(np.uint8), "RGB")
    h_img = Image.new("L", (size, size), 210)
    r_img = Image.new("L", (size, size), 38)  # polished marble ~0.15 roughness

    d = ImageDraw.Draw(img)
    dh = ImageDraw.Draw(h_img)
    dr = ImageDraw.Draw(r_img)

    # Subtle 2x2 slab grout lines
    for gi in (0, size // 2):
        d.line([(gi, 0), (gi, size)], fill=(176, 168, 154), width=3)
        d.line([(0, gi), (size, gi)], fill=(176, 168, 154), width=3)
        dh.line([(gi, 0), (gi, size)], fill=120, width=3)
        dh.line([(0, gi), (size, gi)], fill=120, width=3)

    # Seamless tiling hexagonal/molecular dark-charcoal inlay borders (2x2 repeating lattice!)
    def draw_hex(cx, cy, rad, lw_outer=18, lw_inner=5):
        pts = [(cx + rad * math.cos(math.radians(60 * k + 30)),
                cy + rad * math.sin(math.radians(60 * k + 30))) for k in range(6)]
        d.polygon(pts, outline=(42, 46, 52), width=lw_outer)
        dh.polygon(pts, outline=180, width=lw_outer)
        dr.polygon(pts, outline=58, width=lw_outer)
        # Fine gold-brass inner molecular bond accent ring
        pts_in = [(cx + (rad - 24) * math.cos(math.radians(60 * k + 30)),
                   cy + (rad - 24) * math.sin(math.radians(60 * k + 30))) for k in range(6)]
        d.polygon(pts_in, outline=(168, 144, 96), width=lw_inner)
        # Tiny corner benzene node circles
        for vx, vy in pts:
            d.ellipse([vx - 11, vy - 11, vx + 11, vy + 11], fill=(32, 36, 42))

    # Centered hexes + wrapped edge hexes for seamless tiling
    centers = [
        (size * 0.25, size * 0.25), (size * 0.75, size * 0.25),
        (size * 0.25, size * 0.75), (size * 0.75, size * 0.75),
        (size * 0.50, size * 0.50),
        (0.0, size * 0.50), (size, size * 0.50),
        (size * 0.50, 0.0), (size * 0.50, size),
    ]
    for cx, cy in centers:
        draw_hex(cx, cy, size * 0.145, lw_outer=14, lw_inner=4)

    img.save(os.path.join(OUT_DIR, "marmer_lobby_hex_d.png"))
    h_arr = np.array(h_img.filter(ImageFilter.GaussianBlur(radius=0.8)), dtype=np.float32) / 255.0
    height_to_normal(h_arr + (n_vein2 - 0.5) * 0.04, strength=1.5, name="marmer_lobby_hex_n.png")
    r_arr = np.array(r_img, dtype=np.float32) + (n_vein2 - 0.5) * 18.0
    save_gray(np.clip(r_arr, 24, 92), "marmer_lobby_hex_r.png")


# ---------------------------------------------------------------- 14. Large Checkerboard Terrace Paving (GKB NANO Lower Terrace)
def gen_paving_checker_nano(size: int = 1024):
    """Bold 4x4 alternating dark slate-gray (#4d5258) and pale off-white/light-gray (#dce0e4)
    architectural granite terrace tiles with crisp grout seams (matching v1_16 & v1_06)."""
    n = 4
    cell = size // n
    img = Image.new("RGB", (size, size), (104, 108, 112))  # grout
    h_img = Image.new("L", (size, size), 110)
    r_img = Image.new("L", (size, size), 215)

    d = ImageDraw.Draw(img)
    dh = ImageDraw.Draw(h_img)
    dr = ImageDraw.Draw(r_img)
    gap = max(4, cell // 44)
    rng = np.random.default_rng(221)

    for iy in range(n):
        for ix in range(n):
            x0, y0 = ix * cell + gap, iy * cell + gap
            x1, y1 = (ix + 1) * cell - gap, (iy + 1) * cell - gap
            dv = int(rng.integers(-6, 7))
            if (ix + iy) % 2 == 0:
                col = (77 + dv, 82 + dv, 88 + dv)       # dark slate-gray
                rv = 178 + dv
            else:
                col = (220 + dv, 224 + dv, 228 + dv)    # pale off-white/light-gray
                rv = 166 + dv
            d.rectangle([x0, y0, x1, y1], fill=col)
            dh.rectangle([x0, y0, x1, y1], fill=208)
            dr.rectangle([x0, y0, x1, y1], fill=rv)

    n1 = fbm(size, 24, 4, seed=222) - 0.5
    n2 = fbm(size, 64, 2, seed=223) - 0.5
    arr = np.array(img, dtype=np.float32) + n1[..., None] * 12.0 + n2[..., None] * 7.0
    save_rgb(arr, "paving_checker_nano_d.png")
    h_arr = np.array(h_img.filter(ImageFilter.GaussianBlur(radius=0.8)), dtype=np.float32) / 255.0
    height_to_normal(np.clip(h_arr + n2 * 0.06, 0, 1), strength=2.6, name="paving_checker_nano_n.png")
    r_arr = np.array(r_img, dtype=np.float32) + n1 * 20.0
    save_gray(np.clip(r_arr, 130, 232), "paving_checker_nano_r.png")


# ---------------------------------------------------------------- 15. Warm Striped Pedestrian Sidewalk Paving (GKB NANO Apron)
def gen_paving_stripe_warm(size: int = 1024):
    """Warm banded pedestrian concrete/brick apron alternating warm cream-beige (#ddd0be),
    muted terracotta-tan (#c59678), and cool light-gray (#c8ccd0) longitudinal courses (v1_06, v1_07)."""
    # Horizontal bands along Y (front-to-back strips parallel to building frontage!)
    band_cols = [
        (221, 208, 190),  # warm cream-beige
        (200, 204, 208),  # cool light-gray
        (197, 150, 120),  # muted terracotta-tan
        (221, 208, 190),  # warm cream-beige
        (197, 150, 120),  # muted terracotta-tan
        (200, 204, 208),  # cool light-gray
        (221, 208, 190),  # warm cream-beige
        (197, 150, 120),  # muted terracotta-tan
    ]
    rows = len(band_cols)
    cols = 6
    ch = size / rows
    cw = size / cols

    img = Image.new("RGB", (size, size), (120, 114, 108))
    h_img = Image.new("L", (size, size), 100)
    r_img = Image.new("L", (size, size), 218)

    d = ImageDraw.Draw(img)
    dh = ImageDraw.Draw(h_img)
    dr = ImageDraw.Draw(r_img)
    gap = 4
    rng = np.random.default_rng(231)

    for iy in range(rows):
        base = band_cols[iy]
        offset = (iy % 2) * (cw * 0.5)
        for ix in range(-1, cols + 1):
            x0 = int(ix * cw + offset) + gap
            x1 = int((ix + 1) * cw + offset) - gap
            y0 = int(iy * ch) + gap
            y1 = int((iy + 1) * ch) - gap
            dv = int(rng.integers(-8, 9))
            d.rectangle([x0, y0, x1, y1], fill=(base[0] + dv, base[1] + dv, base[2] + dv))
            dh.rectangle([x0, y0, x1, y1], fill=202)
            dr.rectangle([x0, y0, x1, y1], fill=190 + dv)

    n1 = fbm(size, 24, 4, seed=232) - 0.5
    n2 = fbm(size, 64, 2, seed=233) - 0.5
    arr = np.array(img, dtype=np.float32) + n1[..., None] * 14.0 + n2[..., None] * 9.0
    save_rgb(arr, "paving_stripe_warm_d.png")
    h_arr = np.array(h_img.filter(ImageFilter.GaussianBlur(radius=0.8)), dtype=np.float32) / 255.0
    height_to_normal(np.clip(h_arr + n2 * 0.08, 0, 1), strength=2.8, name="paving_stripe_warm_n.png")
    r_arr = np.array(r_img, dtype=np.float32) + n1 * 24.0
    save_gray(np.clip(r_arr, 150, 238), "paving_stripe_warm_r.png")


def main():
    gen_acp_panel("acp_putih", (228, 232, 237), size=2048, rows=4, cols=4, seam_frac=0.011, panel_var=4.5, grime=0.045, base_rough=0.40, seed=11)
    gen_acp_panel("acp_abu_sedang", (118, 126, 138), size=1024, rows=4, cols=4, seam_frac=0.013, panel_var=5.5, grime=0.055, base_rough=0.44, seed=21)
    gen_acp_panel("acp_abu_gelap", (62, 68, 76), size=1024, rows=4, cols=4, seam_frac=0.013, panel_var=4.0, grime=0.05, base_rough=0.42, seed=31)
    gen_acp_panel("acp_biru_unair", (24, 72, 156), size=1024, rows=4, cols=3, seam_frac=0.012, panel_var=4.5, grime=0.04, base_rough=0.34, seed=41)
    gen_kaca_ribbon(1024)
    gen_kaca_spine("kaca_spine_biru", (46, 98, 148), 1024, seed=81)
    gen_kaca_spine("kaca_spine_hijau", (34, 96, 92), 1024, seed=88)
    gen_panel_surya_plts(2048)
    gen_asphalt_worn(1024)
    gen_marmer_lobby_hex(1024)
    gen_paving_checker_nano(1024)
    gen_paving_stripe_warm(1024)
    gen_atap_metal_putih(1024)
    gen_beton_atap_weathered(1024)
    gen_batu_andesit_gelap(2048)
    gen_beton_monumen(1024)
    gen_travertine_pedestal(1024)
    gen_paving_boulevard(1024)
    gen_paving_herringbone(1024)
    gen_louver_gelap(1024)
    gen_emblems()
    files = sorted(os.listdir(OUT_DIR))
    print(f"Generated {len(files)} files in {OUT_DIR}:")
    for fn in files:
        sz = os.path.getsize(os.path.join(OUT_DIR, fn)) / 1024
        print(f"  {fn:34s}  {sz:8.1f} KB")


if __name__ == "__main__":
    main()
