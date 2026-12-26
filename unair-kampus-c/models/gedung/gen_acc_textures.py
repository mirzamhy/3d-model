r"""Generate dedicated 1024px-2048px AgX-calibrated PBR texture & decal suite
for Gedung #4: Airlangga Convention Center (ACC) UNAIR (post-2024 renovation).

Outputs into: C:\Mirza Personal\3d-studio-lab\unair-kampus-c\textures\acc\
All surface textures are seamlessly tileable 2D maps (_d/_n/_r).
"""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = r"C:\Mirza Personal\3d-studio-lab\unair-kampus-c\textures\acc"
LOGO_PATH = r"C:\Mirza Personal\3d-studio-lab\unair-kampus-c\references\logo_unair.png"
os.makedirs(OUT_DIR, exist_ok=True)


def save_rgb(arr: np.ndarray, name: str):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").save(os.path.join(OUT_DIR, name))


def save_gray(arr: np.ndarray, name: str):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "L").save(os.path.join(OUT_DIR, name))


def height_to_normal(h: np.ndarray, strength: float = 2.0, name: str = None) -> Image.Image:
    h = np.asarray(h, dtype=np.float32)
    gx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -gx, gy, np.ones_like(h)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    rgb = np.stack([
        (nx / norm * 0.5 + 0.5) * 255.0,
        (ny / norm * 0.5 + 0.5) * 255.0,
        (nz / norm * 0.5 + 0.5) * 255.0,
    ], axis=-1)
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")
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
        out += amp * tileable_noise(size, max(2, freq), seed + i * 31)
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


# ---------------------------------------------------------------- 1. Standing-Seam Roof Helper
def gen_standing_seam(prefix: str, base_rgb, size: int = 1024, cols: int = 16,
                      seam_w: float = 0.055, base_rough: float = 0.34,
                      grime: float = 0.05, seed: int = 10):
    x = np.linspace(0, cols, size, endpoint=False)[None, :]
    y = np.linspace(0, 1, size, endpoint=False)[:, None]
    fx = x % 1.0
    ix = np.floor(x).astype(int) % cols

    # Subtle raised standing seam rib + shadow flanking it
    rib = np.exp(-((fx - 0.0) / (seam_w * 0.55)) ** 2) + np.exp(-((fx - 1.0) / (seam_w * 0.55)) ** 2)
    rib = np.clip(rib, 0.0, 1.0)
    # Faint cross-lap sheet joints every 1/4 height
    fy = (y * 4.0) % 1.0
    lap = (fy < 0.012).astype(np.float32)

    rng = np.random.default_rng(seed)
    pvar = rng.uniform(-5.5, 5.5, cols).astype(np.float32)[ix]
    grain = fbm(size, 16, 4, seed=seed + 5) - 0.5
    streak = tileable_noise(size, 24, seed=seed + 11)
    weather = 1.0 - grime * np.clip(streak * 1.2 - 0.15, 0.0, 1.0) - 0.08 * rib - 0.05 * lap

    br, bg, bb = base_rgb
    r = (br + pvar + grain * 8.0) * weather
    g = (bg + pvar + grain * 8.0) * weather
    b = (bb + pvar + grain * 7.0) * weather
    save_rgb(np.stack([r, g, b], axis=-1), f"{prefix}_d.png")

    h = 0.30 + 0.55 * rib - 0.10 * lap + grain * 0.06
    height_to_normal(np.clip(h, 0, 1), strength=4.2, name=f"{prefix}_n.png")

    rough = base_rough + grain * 0.10 + grime * streak * 0.8 + 0.12 * rib
    save_gray(np.clip(rough, 0.18, 0.88) * 255.0, f"{prefix}_r.png")


# ---------------------------------------------------------------- 2. ACP Panel Helper
def gen_acp(prefix: str, base_rgb, size: int = 1024, rows: int = 4, cols: int = 4,
            seam_frac: float = 0.013, panel_var: float = 5.0, grime: float = 0.045,
            base_rough: float = 0.40, seed: int = 20):
    y = np.linspace(0, rows, size, endpoint=False)[:, None]
    x = np.linspace(0, cols, size, endpoint=False)[None, :]
    iy = np.floor(y).astype(int) % rows
    ix = np.floor(x).astype(int) % cols
    fy = y % 1.0
    fx = x % 1.0

    seam_h = np.minimum(fy, 1.0 - fy) < seam_frac
    seam_v = np.minimum(fx, 1.0 - fx) < (seam_frac * cols / rows)
    seam = seam_h | seam_v

    bevel_h = np.clip((0.028 - np.minimum(fy, 1.0 - fy)) / 0.028, 0.0, 1.0)
    bevel_v = np.clip((0.028 * cols / rows - np.minimum(fx, 1.0 - fx)) / (0.028 * cols / rows), 0.0, 1.0)
    bevel = np.maximum(bevel_h, bevel_v)

    rng = np.random.default_rng(seed)
    pvar = rng.uniform(-panel_var, panel_var, (rows, cols)).astype(np.float32)[iy, ix]
    nf = fbm(size, 16, 4, seed=seed + 3) - 0.5
    ns = tileable_noise(size, cols * 8, seed=seed + 9)
    streak = np.exp(-fy * 4.5) * np.clip(ns * 1.3 - 0.2, 0.0, 1.0) * grime
    shade = 1.0 - streak - 0.05 * bevel

    br, bg, bb = base_rgb
    r = np.where(seam, br * 0.45, (br + pvar + nf * 6.0) * shade)
    g = np.where(seam, bg * 0.45, (bg + pvar + nf * 6.0) * shade)
    b = np.where(seam, bb * 0.46, (bb + pvar + nf * 6.0) * shade)
    save_rgb(np.stack([r, g, b], axis=-1), f"{prefix}_d.png")

    h = np.where(seam, 0.12, 0.86 - 0.12 * bevel + nf * 0.03)
    height_to_normal(np.clip(h, 0, 1), strength=3.0, name=f"{prefix}_n.png")

    rough = np.where(seam, 0.86, base_rough + nf * 0.09 + streak * 1.6)
    save_gray(np.clip(rough, 0.18, 0.94) * 255.0, f"{prefix}_r.png")


# ---------------------------------------------------------------- 3. Roof Diamond Ornament Band
def gen_roof_diamond_band():
    W, H = 2048, 512
    img = Image.new("RGB", (W, H), (152, 183, 201))  # matches matte silver-grey roof
    h_img = Image.new("L", (W, H), 120)
    r_img = Image.new("L", (W, H), 148)
    d = ImageDraw.Draw(img)
    dh = ImageDraw.Draw(h_img)
    dr = ImageDraw.Draw(r_img)

    # Subtle standing-seam background matching acc_roof_metal
    n_seams = 48
    for i in range(n_seams):
        sx = int(i * W / n_seams)
        d.line([(sx, 0), (sx, H)], fill=(126, 160, 182), width=2)
        dh.line([(sx, 0), (sx, H)], fill=165, width=2)

    # Crisp framing border bands top and bottom
    d.rectangle([0, 34, W, 56], fill=(152, 183, 201))
    d.rectangle([0, H - 56, W, H - 34], fill=(152, 183, 201))
    dh.rectangle([0, 34, W, 56], fill=175)
    dh.rectangle([0, H - 56, W, H - 34], fill=175)

    # Bold crisp cream-white & warm-gold repeating geometric lozenge/diamond chain (16 repeats per tile)
    n_rep = 16
    step = W / n_rep
    cy = H * 0.5
    for i in range(n_rep):
        cx = (i + 0.5) * step
        rx = step * 0.44
        ry = H * 0.36
        # Outer warm cream-white diamond bezel
        pts_o = [(cx, cy - ry), (cx + rx, cy), (cx, cy + ry), (cx - rx, cy)]
        d.polygon(pts_o, fill=(240, 228, 186), outline=(126, 156, 176))
        dh.polygon(pts_o, fill=224)
        dr.polygon(pts_o, fill=146)
        # Middle muted warm-gold diamond ring
        rx2, ry2 = rx * 0.72, ry * 0.72
        pts_m = [(cx, cy - ry2), (cx + rx2, cy), (cx, cy + ry2), (cx - rx2, cy)]
        d.polygon(pts_m, fill=(222, 196, 122))
        dh.polygon(pts_m, fill=202)
        dr.polygon(pts_m, fill=148)
        # Inner slate-blue-grey diamond inset
        rx3, ry3 = rx * 0.38, ry * 0.38
        pts_i = [(cx, cy - ry3), (cx + rx3, cy), (cx, cy + ry3), (cx - rx3, cy)]
        d.polygon(pts_i, fill=(152, 183, 201))
        dh.polygon(pts_i, fill=145)
        dr.polygon(pts_i, fill=152)

        # Crisp dot accents between diamonds
        dx_dot = i * step
        for dy_dot in (cy - ry * 0.76, cy + ry * 0.76):
            r0 = 10
            d.ellipse([dx_dot - r0, dy_dot - r0, dx_dot + r0, dy_dot + r0], fill=(236, 230, 208))
            dh.ellipse([dx_dot - r0, dy_dot - r0, dx_dot + r0, dy_dot + r0], fill=190)

    # Fine grain for realism
    arr = np.asarray(img, dtype=np.float32)
    rng = np.random.default_rng(108)
    arr += rng.normal(0, 2.2, arr.shape)
    save_rgb(arr, "acc_roof_diamond_band_d.png")
    height_to_normal(np.asarray(h_img, dtype=np.float32) / 255.0, strength=2.6, name="acc_roof_diamond_band_n.png")
    r_img.save(os.path.join(OUT_DIR, "acc_roof_diamond_band_r.png"))


# ---------------------------------------------------------------- 4. Granite Black & Grey Steps
def gen_granite(prefix: str, base_rgb, size: int = 1024, grid: int = 4, rough_val: float = 0.22,
                speck_amp: float = 16.0, seed: int = 40):
    y = np.linspace(0, grid, size, endpoint=False)[:, None]
    x = np.linspace(0, grid, size, endpoint=False)[None, :]
    fy, fx = y % 1.0, x % 1.0
    iy, ix = np.floor(y).astype(int) % grid, np.floor(x).astype(int) % grid
    seam = (np.minimum(fy, 1.0 - fy) < 0.010) | (np.minimum(fx, 1.0 - fx) < 0.010)

    rng = np.random.default_rng(seed)
    tvar = rng.uniform(-5.0, 5.0, (grid, grid)).astype(np.float32)[iy, ix]
    n_lo = fbm(size, 12, 4, seed=seed + 1) - 0.5
    n_hi = tileable_noise(size, 128, seed=seed + 5) - 0.5
    n_sp = rng.normal(0.0, 1.0, (size, size)).astype(np.float32)

    br, bg, bb = base_rgb
    val = tvar + n_lo * 20.0 + n_hi * speck_amp + n_sp * (speck_amp * 0.45)
    r = np.where(seam, br * 0.42, br + val)
    g = np.where(seam, bg * 0.42, bg + val)
    b = np.where(seam, bb * 0.44, bb + val * 1.02)
    save_rgb(np.stack([r, g, b], axis=-1), f"{prefix}_d.png")

    h = np.where(seam, 0.12, 0.85 + n_hi * 0.14 + n_lo * 0.06)
    height_to_normal(np.clip(h, 0, 1), strength=2.4, name=f"{prefix}_n.png")
    rough = np.where(seam, 0.85, rough_val + n_hi * 0.12 + np.abs(n_lo) * 0.08)
    save_gray(np.clip(rough, 0.10, 0.92) * 255.0, f"{prefix}_r.png")


# ---------------------------------------------------------------- 5. Warm Walnut/Teak Wood Slats
def gen_wood_slat(size: int = 1024, slats: int = 24):
    x = np.linspace(0, slats, size, endpoint=False)[None, :]
    y = np.linspace(0, 1, size, endpoint=False)[:, None]
    fx = x % 1.0
    ix = np.floor(x).astype(int) % slats
    gap = (fx < 0.12) | (fx > 0.88)

    rng = np.random.default_rng(77)
    svar = rng.uniform(-12.0, 12.0, slats).astype(np.float32)[ix]
    # Elongated vertical wood grain noise
    grain_v = tileable_noise(size, 64, seed=79) * 0.4 + tileable_noise(size, 16, seed=83) * 0.6
    rings = np.sin((x * 3.1 + grain_v * 5.0) * math.pi) * 0.5 + 0.5
    fine = fbm(size, 24, 3, seed=91) - 0.5

    r = np.where(gap, 42.0, 138.0 + svar + rings * 22.0 + fine * 14.0)
    g = np.where(gap, 28.0, 88.0 + svar * 0.72 + rings * 14.0 + fine * 9.0)
    b = np.where(gap, 19.0, 54.0 + svar * 0.45 + rings * 8.0 + fine * 6.0)
    save_rgb(np.stack([r, g, b], axis=-1), "acc_wood_slat_d.png")

    h = np.where(gap, 0.10, 0.82 + rings * 0.10)
    height_to_normal(np.clip(h, 0, 1), strength=5.0, name="acc_wood_slat_n.png")
    rough = np.where(gap, 0.90, 0.52 + (1.0 - rings) * 0.14 + fine * 0.08)
    save_gray(np.clip(rough, 0.30, 0.94) * 255.0, "acc_wood_slat_r.png")


# ---------------------------------------------------------------- 6. Cream & Taupe Diamond Stone Paving
def gen_paving_diamond(size: int = 1024):
    # Matches West VIP drop-off apron visible in acc03 00:25!
    y = np.linspace(0, 1, size, endpoint=False)[:, None]
    x = np.linspace(0, 1, size, endpoint=False)[None, :]
    d_man = np.abs(x - 0.5) + np.abs(y - 0.5)
    # 2 nested diamond bands + outer taupe frame
    inner = d_man < 0.23
    ring = (d_man >= 0.23) & (d_man < 0.37)
    outer_sq = (x < 0.06) | (x > 0.94) | (y < 0.06) | (y > 0.94)

    n = fbm(size, 20, 4, seed=131) - 0.5
    # Fine tile joints (12x12)
    gx = (x * 12.0) % 1.0
    gy = (y * 12.0) % 1.0
    seam = (np.minimum(gx, 1.0 - gx) < 0.025) | (np.minimum(gy, 1.0 - gy) < 0.025)

    r = np.full((size, size), 198.0, dtype=np.float32)
    g = np.full((size, size), 192.0, dtype=np.float32)
    b = np.full((size, size), 182.0, dtype=np.float32)

    r = np.where(ring, 142.0, r)
    g = np.where(ring, 134.0, g)
    b = np.where(ring, 124.0, b)

    r = np.where(inner, 168.0, r)
    g = np.where(inner, 158.0, g)
    b = np.where(inner, 146.0, b)

    r = np.where(outer_sq, 122.0, r)
    g = np.where(outer_sq, 118.0, g)
    b = np.where(outer_sq, 112.0, b)

    r = np.where(seam, r * 0.65, r + n * 18.0)
    g = np.where(seam, g * 0.65, g + n * 17.0)
    b = np.where(seam, b * 0.65, b + n * 16.0)
    save_rgb(np.stack([r, g, b], axis=-1), "acc_paving_diamond_d.png")

    h = np.where(seam, 0.25, 0.80 + n * 0.14)
    height_to_normal(np.clip(h, 0, 1), strength=2.6, name="acc_paving_diamond_n.png")
    rough = np.where(seam, 0.92, 0.72 + n * 0.14)
    save_gray(np.clip(rough, 0.45, 0.96) * 255.0, "acc_paving_diamond_r.png")


# ---------------------------------------------------------------- 7. Weathered Asphalt
def gen_asphalt(size: int = 1024):
    n_lo = fbm(size, 6, 4, seed=211) - 0.5
    n_hi = tileable_noise(size, 128, seed=217) - 0.5
    rng = np.random.default_rng(223)
    grit = rng.normal(0.0, 1.0, (size, size)).astype(np.float32)

    base = 64.0 + n_lo * 22.0 + n_hi * 18.0 + grit * 9.0
    rgb = np.stack([base * 0.98, base * 0.99, base * 1.03], axis=-1)
    save_rgb(rgb, "acc_asphalt_d.png")
    h = 0.50 + n_hi * 0.30 + grit * 0.18 + n_lo * 0.10
    height_to_normal(np.clip(h, 0, 1), strength=2.8, name="acc_asphalt_n.png")
    rough = 0.84 + n_lo * 0.12 - n_hi * 0.08
    save_gray(np.clip(rough, 0.62, 0.96) * 255.0, "acc_asphalt_r.png")


# ---------------------------------------------------------------- 8. True 2D Industrial Metal Louver
def gen_louver_metal(size: int = 1024, slats: int = 20):
    y = np.linspace(0, slats, size, endpoint=False)[:, None]
    x = np.linspace(0, 1, size, endpoint=False)[None, :]
    fy = y % 1.0
    # 2D grid: horizontal tilted blades + 3 vertical divider struts so normal map is genuinely 2D!
    slat_face = np.clip(1.0 - fy * 1.25, 0.0, 1.0)
    shadow = (fy > 0.68).astype(np.float32)
    div = (np.abs(x - 0.02) < 0.015) | (np.abs(x - 0.50) < 0.015) | (np.abs(x - 0.98) < 0.015)
    frame_h = (np.linspace(0, 1, size)[:, None] < 0.03) | (np.linspace(0, 1, size)[:, None] > 0.97)
    frame = div | frame_h

    nf = fbm(size, 16, 3, seed=307) - 0.5
    base = np.where(frame, 88.0 + nf * 10.0,
                    np.where(shadow > 0.5, 22.0, 62.0 + slat_face * 48.0 + nf * 8.0))
    save_rgb(np.stack([base * 0.96, base * 0.98, base * 1.03], axis=-1), "acc_louver_metal_d.png")

    h = np.where(frame, 0.92, np.where(shadow > 0.5, 0.08, 0.30 + slat_face * 0.55))
    h = np.clip(h + nf * 0.03, 0.0, 1.0)
    height_to_normal(h, strength=6.0, name="acc_louver_metal_n.png")
    rough = np.where(frame, 0.42, np.where(shadow > 0.5, 0.85, 0.48))
    save_gray(np.clip(rough, 0.25, 0.92) * 255.0, "acc_louver_metal_r.png")


# ---------------------------------------------------------------- 9. Circular UNAIR Emblems & Glass Decals
def _load_logo_circle(px: int) -> Image.Image:
    im = Image.open(LOGO_PATH).convert("RGBA")
    arr = np.asarray(im, dtype=np.float32)
    # Trim pure-white border outside the emblem circle first
    non_white = (arr[..., 0] < 242) | (arr[..., 1] < 242) | (arr[..., 2] < 242)
    ys, xs = np.where(non_white)
    if len(xs) > 0:
        im = im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    im = im.resize((px, px), Image.LANCZOS)
    # Apply crisp circular anti-aliased mask
    yy, xx = np.ogrid[:px, :px]
    rr = np.sqrt((xx - (px - 1) * 0.5) ** 2 + (yy - (px - 1) * 0.5) ** 2)
    rad = px * 0.495
    circ = np.clip((rad - rr) / 2.0, 0.0, 1.0)
    a_arr = np.asarray(im, dtype=np.float32).copy()
    a_arr[..., 3] = np.minimum(a_arr[..., 3], circ * 255.0)
    return Image.fromarray(a_arr.astype(np.uint8), "RGBA")


def gen_emblems():
    S = 1024
    logo = _load_logo_circle(int(S * 0.80))

    # 9A-1. Indoor Lobby Circular UNAIR Medallion (crisp vibrant full-contrast emblem)
    med_lob = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dl = ImageDraw.Draw(med_lob)
    dl.ellipse([16, 16, S - 16, S - 16], fill=(238, 233, 214, 255), outline=(176, 152, 92, 255), width=26)
    dl.ellipse([76, 76, S - 76, S - 76], fill=(224, 232, 240, 255), outline=(36, 74, 130, 255), width=16)
    med_lob.paste(logo, ((S - logo.width) // 2, (S - logo.height) // 2), logo)
    med_lob.save(os.path.join(OUT_DIR, "acc_unair_lobby_medallion_d.png"))

    # 9A-2. Outdoor Roof Circular UNAIR Medallion (softer, slightly weathered roof-paint look)
    med_roof = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    drf = ImageDraw.Draw(med_roof)
    drf.ellipse([16, 16, S - 16, S - 16], fill=(228, 225, 212, 255), outline=(182, 170, 134, 255), width=26)
    drf.ellipse([76, 76, S - 76, S - 76], fill=(216, 219, 215, 255), outline=(104, 122, 142, 255), width=14)
    # Desaturate logo and blend ~72% onto weathered cream disc
    lg_r = np.asarray(logo, dtype=np.float32).copy()
    lum_r = (lg_r[..., 0] * 0.299 + lg_r[..., 1] * 0.587 + lg_r[..., 2] * 0.114)[..., None]
    # Push toward muted slate-blue/gold roof-paint tone
    lg_r[..., :3] = lg_r[..., :3] * 0.42 + lum_r * 0.58
    lg_r[..., 0] = lg_r[..., 0] * 0.96 + 8.0
    lg_r[..., 1] = lg_r[..., 1] * 0.97 + 6.0
    lg_r[..., 2] = lg_r[..., 2] * 0.94 + 2.0
    lg_r[..., 3] = lg_r[..., 3] * 0.72
    lg_roof_im = Image.fromarray(np.clip(lg_r, 0, 255).astype(np.uint8), "RGBA")
    med_roof.paste(lg_roof_im, ((S - lg_roof_im.width) // 2, (S - lg_roof_im.height) // 2), lg_roof_im)
    # Subtle weathering grain across painted disc (preserve alpha)
    mr_arr = np.asarray(med_roof, dtype=np.float32).copy()
    w_noise = (fbm(S, 12, 3, seed=409) - 0.5) * 18.0
    mr_arr[..., 0] = np.clip(mr_arr[..., 0] + w_noise, 0, 255)
    mr_arr[..., 1] = np.clip(mr_arr[..., 1] + w_noise, 0, 255)
    mr_arr[..., 2] = np.clip(mr_arr[..., 2] + w_noise * 0.9, 0, 255)
    Image.fromarray(mr_arr.astype(np.uint8), "RGBA").save(os.path.join(OUT_DIR, "acc_unair_roof_medallion_d.png"))

    # 9B. Dark Bronze Circular UNAIR Emblem (West VIP corner pier — vid1 01:42!)
    brz = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    db = ImageDraw.Draw(brz)
    db.ellipse([18, 18, S - 18, S - 18], fill=(64, 44, 30, 255), outline=(138, 102, 64, 255), width=24)
    db.ellipse([64, 64, S - 64, S - 64], fill=(48, 33, 22, 255), outline=(172, 128, 76, 255), width=12)
    lg_arr = np.asarray(_load_logo_circle(int(S * 0.84)), dtype=np.float32)
    lum = (lg_arr[..., 0] * 0.299 + lg_arr[..., 1] * 0.587 + lg_arr[..., 2] * 0.114) / 255.0
    # Treat bright near-white background inside circle as dark bronze recess, raised dark/color strokes as gleaming bronze!
    bg_white = np.clip((lum - 0.88) / 0.10, 0.0, 1.0)
    relief = (1.0 - lum) * (1.0 - bg_white)
    out_arr = np.zeros_like(lg_arr)
    out_arr[..., 0] = 68.0 + relief * 155.0 + (1.0 - bg_white) * 28.0
    out_arr[..., 1] = 46.0 + relief * 108.0 + (1.0 - bg_white) * 18.0
    out_arr[..., 2] = 28.0 + relief * 62.0 + (1.0 - bg_white) * 10.0
    out_arr[..., 3] = lg_arr[..., 3]
    lg_brz = Image.fromarray(np.clip(out_arr, 0, 255).astype(np.uint8), "RGBA")
    brz.paste(lg_brz, ((S - lg_brz.width) // 2, (S - lg_brz.height) // 2), lg_brz)
    brz.save(os.path.join(OUT_DIR, "acc_unair_bronze_emblem_d.png"))

    # 9C. Frosted Translucent Door Decal (512x512 RGBA — vid3 01:31!)
    Sf = 512
    fr = Image.new("RGBA", (Sf, Sf), (0, 0, 0, 0))
    df = ImageDraw.Draw(fr)
    df.ellipse([16, 16, Sf - 16, Sf - 16], outline=(232, 238, 244, 185), width=12)
    df.ellipse([40, 40, Sf - 40, Sf - 40], outline=(224, 232, 240, 140), width=5)
    lf_arr = np.asarray(_load_logo_circle(int(Sf * 0.80)), dtype=np.float32)
    lumf = (lf_arr[..., 0] * 0.299 + lf_arr[..., 1] * 0.587 + lf_arr[..., 2] * 0.114) / 255.0
    fa = np.zeros_like(lf_arr)
    fa[..., 0] = 236.0
    fa[..., 1] = 242.0
    fa[..., 2] = 246.0
    fa[..., 3] = np.clip((1.0 - lumf) * (lf_arr[..., 3] / 255.0) * 215.0, 0, 215)
    lf_im = Image.fromarray(fa.astype(np.uint8), "RGBA")
    fr.paste(lf_im, ((Sf - lf_im.width) // 2, (Sf - lf_im.height) // 2), lf_im)
    fr.save(os.path.join(OUT_DIR, "acc_unair_frosted_door_d.png"))


# ---------------------------------------------------------------- 10. Storefront Fascia Signage (vid3 01:40)
def gen_storefront_signs():
    W, H = 1024, 256
    # UNAIR STORE
    s1 = Image.new("RGB", (W, H), (242, 245, 248))
    d1 = ImageDraw.Draw(s1)
    d1.rectangle([0, 0, W, 14], fill=(22, 58, 128))
    d1.rectangle([0, H - 14, W, H], fill=(22, 58, 128))
    f_big = load_font(124, bold=True)
    f_sub = load_font(34, bold=False)
    tw1 = d1.textbbox((0, 0), "UNAIR STORE", font=f_big)
    d1.text(((W - (tw1[2] - tw1[0])) // 2, 28), "UNAIR STORE", fill=(22, 52, 124), font=f_big)
    sub = "Official Merchandise Universitas Airlangga"
    tw2 = d1.textbbox((0, 0), sub, font=f_sub)
    d1.text(((W - (tw2[2] - tw2[0])) // 2, 180), sub, fill=(64, 78, 108), font=f_sub)
    s1.save(os.path.join(OUT_DIR, "acc_sign_unair_store.png"))

    # BSI — Bank Syariah Indonesia
    s2 = Image.new("RGB", (W, H), (244, 247, 247))
    d2 = ImageDraw.Draw(s2)
    d2.rectangle([0, 0, W, 14], fill=(0, 163, 157))
    d2.rectangle([0, H - 14, W, H], fill=(246, 173, 33))
    # Stylized amber star dot + teal BSI letters
    d2.ellipse([86, 54, 144, 112], fill=(246, 173, 33))
    f_bsi = load_font(118, bold=True)
    d2.text((156, 36), "BSI", fill=(0, 155, 149), font=f_bsi)
    f_bname = load_font(44, bold=True)
    d2.text((402, 74), "BANK SYARIAH", fill=(32, 68, 72), font=f_bname)
    d2.text((402, 128), "INDONESIA", fill=(0, 155, 149), font=f_bname)
    s2.save(os.path.join(OUT_DIR, "acc_sign_bsi.png"))

    # FamilyMart — Convenience Store · Kampus C
    s3 = Image.new("RGB", (W, H), (244, 247, 249))
    d3 = ImageDraw.Draw(s3)
    d3.rectangle([0, 0, W, 38], fill=(0, 154, 73))
    d3.rectangle([0, H - 38, W, H], fill=(0, 114, 188))
    f_fm = load_font(112, bold=True)
    f_fm_sub = load_font(30, bold=False)
    tb_fm = d3.textbbox((0, 0), "FamilyMart", font=f_fm)
    fm_w = tb_fm[2] - tb_fm[0]
    d3.text(((W - fm_w) // 2 - tb_fm[0], 46), "FamilyMart", fill=(8, 66, 108), font=f_fm)
    sub_fm = "Convenience Store \u00b7 Kampus C"
    tb_fms = d3.textbbox((0, 0), sub_fm, font=f_fm_sub)
    fms_w = tb_fms[2] - tb_fms[0]
    d3.text(((W - fms_w) // 2 - tb_fms[0], 172), sub_fm, fill=(54, 88, 104), font=f_fm_sub)
    s3.save(os.path.join(OUT_DIR, "acc_sign_familymart.png"))


# ---------------------------------------------------------------- 11. Concrete Plaza & Flat Roof Concrete
def gen_plaza_concrete(size: int = 1024, grid: int = 6):
    y = np.linspace(0, grid, size, endpoint=False)[:, None]
    x = np.linspace(0, grid, size, endpoint=False)[None, :]
    fy, fx = y % 1.0, x % 1.0
    iy, ix = np.floor(y).astype(int) % grid, np.floor(x).astype(int) % grid
    seam = (np.minimum(fy, 1.0 - fy) < 0.008) | (np.minimum(fx, 1.0 - fx) < 0.008)

    rng = np.random.default_rng(503)
    tvar = rng.uniform(-4.5, 4.5, (grid, grid)).astype(np.float32)[iy, ix]
    n_lo = fbm(size, 6, 4, seed=509) - 0.5
    n_hi = tileable_noise(size, 64, seed=521) - 0.5
    grit = rng.normal(0.0, 1.0, (size, size)).astype(np.float32)

    br, bg, bb = (146.0, 139.0, 131.0)
    mottle = tvar + n_lo * 26.0 + n_hi * 12.0 + grit * 4.5
    r = np.where(seam, br * 0.72, br + mottle)
    g = np.where(seam, bg * 0.72, bg + mottle * 0.98)
    b = np.where(seam, bb * 0.72, bb + mottle * 0.94)
    save_rgb(np.stack([r, g, b], axis=-1), "acc_plaza_concrete_d.png")

    h = np.where(seam, 0.28, 0.78 + n_hi * 0.14 + n_lo * 0.08 + grit * 0.04)
    height_to_normal(np.clip(h, 0, 1), strength=2.2, name="acc_plaza_concrete_n.png")
    rough = np.where(seam, 0.92, 0.78 + n_lo * 0.14 + n_hi * 0.08)
    save_gray(np.clip(rough, 0.58, 0.96) * 255.0, "acc_plaza_concrete_r.png")


def gen_flat_roof_concrete(size: int = 1024, grid: int = 4):
    y = np.linspace(0, grid, size, endpoint=False)[:, None]
    x = np.linspace(0, grid, size, endpoint=False)[None, :]
    fy, fx = y % 1.0, x % 1.0
    iy, ix = np.floor(y).astype(int) % grid, np.floor(x).astype(int) % grid
    seam = (np.minimum(fy, 1.0 - fy) < 0.010) | (np.minimum(fx, 1.0 - fx) < 0.010)

    rng = np.random.default_rng(601)
    tvar = rng.uniform(-5.5, 5.5, (grid, grid)).astype(np.float32)[iy, ix]
    n_lo = fbm(size, 5, 4, seed=607) - 0.5
    n_stain = np.clip(fbm(size, 8, 4, seed=613) - 0.42, 0.0, 1.0)
    n_hi = tileable_noise(size, 64, seed=619) - 0.5
    grit = rng.normal(0.0, 1.0, (size, size)).astype(np.float32)

    br, bg, bb = (130.0, 135.0, 140.0)
    stain = 1.0 - n_stain * 0.34
    val = tvar + n_lo * 22.0 + n_hi * 13.0 + grit * 5.0
    r = np.where(seam, br * 0.62, (br + val) * stain)
    g = np.where(seam, bg * 0.62, (bg + val) * stain)
    b = np.where(seam, bb * 0.64, (bb + val * 1.01) * stain)
    save_rgb(np.stack([r, g, b], axis=-1), "acc_flat_roof_concrete_d.png")

    h = np.where(seam, 0.22, 0.76 + n_hi * 0.16 + n_lo * 0.08 + grit * 0.05)
    height_to_normal(np.clip(h, 0, 1), strength=2.6, name="acc_flat_roof_concrete_n.png")
    rough = np.where(seam, 0.94, 0.82 + n_stain * 0.12 + n_lo * 0.08)
    save_gray(np.clip(rough, 0.62, 0.97) * 255.0, "acc_flat_roof_concrete_r.png")


def main():
    gen_standing_seam("acc_roof_metal", (152, 183, 201), size=1024, cols=16, seam_w=0.055, base_rough=0.58, grime=0.08, seed=11)
    gen_standing_seam("acc_roof_wing_slate", (148, 170, 194), size=1024, cols=14, seam_w=0.060, base_rough=0.52, grime=0.06, seed=17)
    gen_roof_diamond_band()
    gen_acp("acc_acp_white", (233, 237, 240), size=1024, rows=4, cols=4, seam_frac=0.013, panel_var=4.5, grime=0.04, base_rough=0.38, seed=21)
    gen_acp("acc_acp_grey", (120, 126, 133), size=1024, rows=4, cols=4, seam_frac=0.014, panel_var=5.5, grime=0.05, base_rough=0.44, seed=29)
    gen_granite("acc_granite_black", (42, 46, 50), size=1024, grid=4, rough_val=0.20, speck_amp=16.0, seed=41)
    gen_granite("acc_granite_step", (134, 138, 142), size=1024, grid=4, rough_val=0.58, speck_amp=18.0, seed=47)
    gen_wood_slat(size=1024, slats=24)
    gen_paving_diamond(size=1024)
    gen_asphalt(size=1024)
    gen_louver_metal(size=1024, slats=20)
    gen_emblems()
    gen_storefront_signs()
    gen_plaza_concrete(size=1024, grid=6)
    gen_flat_roof_concrete(size=1024, grid=4)
    files = sorted(os.listdir(OUT_DIR))
    print(f"Generated {len(files)} textures in {OUT_DIR}")
    for fn in files:
        sz = os.path.getsize(os.path.join(OUT_DIR, fn))
        print(f"  {fn:36s} {sz // 1024:5d} KB")


if __name__ == "__main__":
    main()
