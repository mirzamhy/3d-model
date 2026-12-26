"""Generate high-resolution (1024x1024) PBR textures for Masjid Ulul 'Azmi UNAIR Kampus C (V4 Overhaul):
  - krawangan_star_rgba/n.png  (anyaman bintang delapan GRC putih sesuai foto drone_04, alpha cutout)
  - travertine_cream_d/n/r.png (warm cream-beige horizontal ashlar travertine stone)
  - batu_slate_gelap_d/n/r.png (dark charcoal stacked slate/andesite stone strips)
  - beton_atap_d/n/r.png       (weathered mossy/streaked circular flat concrete roof per drone_09 & sat_z20)
  - granit_tangga_abu_d/n.png  (flamed medium-dark gray granite stair treads)
  - plester_masjid_d/n/r.png   (clean architectural warm-white stucco with subtle panel joints)
  - karpet_shaf_d/n.png        (emerald-jade & cream-gold Islamic prayer hall shaf carpet)
  - ac_front_d/n.png           (detailed AC outdoor condenser grille, fan shroud & side vents)
  - louver_vent_d/n/r.png      (architectural horizontal metal ventilation louvers)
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
    """Kerawang GRC anyaman bintang delapan, mengikuti pola asli di `drone_04_closeup_arch_krawangan_fountain.jpg`:
    lubang bulat besar di pusat roset, delapan kelopak di sekelilingnya, dan bintang kecil di antara empat roset.
    Satu tekstur memuat 8 x 8 roset; di model satu tekstur = 4,25 m, jadi jarak antarroset 0,53 m.
    """
    n = 8
    ss = 3
    cell = size * ss / n
    mask_b = Image.new("L", (size * ss, size * ss), 0)
    draw = ImageDraw.Draw(mask_b)
    lw = int(cell * 0.085)
    r = cell * 0.5
    ekor = cell * 0.207107 * math.sin(math.radians(45.0)) / math.sin(math.radians(112.5))

    for iy in range(-1, n + 1):
        for ix in range(-1, n + 1):
            cx, cy = (ix + 0.5) * cell, (iy + 0.5) * cell
            p = [(cx + math.cos(math.radians(45.0 * k)) * r, cy + math.sin(math.radians(45.0 * k)) * r) for k in range(8)]
            for k in range(8):
                (x0, y0), (x1, y1) = p[k], p[(k + 3) % 8]
                d = math.hypot(x1 - x0, y1 - y0)
                ux, uy = (x1 - x0) / d, (y1 - y0) / d
                # Garis diteruskan ke bintang kecil hanya dari ujung diagonal
                e0 = ekor if k % 2 else 0.0
                e1 = ekor if (k + 3) % 2 else 0.0
                draw.line([(x0 - ux * e0, y0 - uy * e0), (x1 + ux * e1, y1 + uy * e1)], fill=255, width=lw)
            r_l = cell * 0.175
            draw.ellipse([cx - r_l, cy - r_l, cx + r_l, cy + r_l], outline=255, width=int(lw * 0.8))
    mask = mask_b.resize((size, size), Image.LANCZOS)

    h_img = mask.filter(ImageFilter.GaussianBlur(radius=2.0))
    h_arr = np.array(h_img, dtype=np.float32) / 255.0
    a_arr = np.where(np.array(mask) > 110, 255, 0).astype(np.uint8)

    grain = (fbm(size, 16, 4, seed=11) - 0.5) * 11.0
    shade = 0.88 + 0.12 * h_arr
    r = np.clip((242.0 + grain) * shade, 200, 252).astype(np.uint8)
    g = np.clip((240.0 + grain) * shade, 198, 250).astype(np.uint8)
    b = np.clip((235.0 + grain) * shade, 192, 246).astype(np.uint8)

    rgba = np.stack([r, g, b, a_arr], axis=-1)
    Image.fromarray(rgba, "RGBA").save(os.path.join(OUT_DIR, "krawangan_star_rgba.png"))
    height_to_normal(h_arr, strength=4.5).save(os.path.join(OUT_DIR, "krawangan_star_n.png"))


def gen_travertine_cream(size: int = 1024):
    """Warm cream-beige horizontal ashlar travertine stone panels for flanking portal pavilions."""
    rows, cols = 8, 3
    y = np.linspace(0, rows, size, endpoint=False)[:, None]
    x = np.linspace(0, cols, size, endpoint=False)[None, :]
    iy = np.floor(y).astype(int) % rows
    x_off = (x + 0.5 * (iy % 2)) % cols
    ix = np.floor(x_off).astype(int) % cols
    fy = y % 1.0
    fx = x_off % 1.0

    grout = (np.minimum(fy, 1.0 - fy) < 0.020) | (np.minimum(fx, 1.0 - fx) < 0.008)
    rng = np.random.default_rng(22)
    pvar = rng.uniform(-9.0, 9.0, (rows, cols)).astype(np.float32)[iy, ix]

    n1 = fbm(size, 8, 4, seed=23)
    n_h = tileable_noise(size, 4, seed=24)
    vein = np.sin((y * 2.6 + n1 * 1.45) * math.pi) * 7.5 + (n_h - 0.5) * 10.0

    r = np.where(grout, 150.0, 222.0 + pvar + vein)
    g = np.where(grout, 141.0, 210.0 + pvar + vein * 0.94)
    b = np.where(grout, 127.0, 189.0 + pvar + vein * 0.84)

    Image.fromarray(np.clip(np.stack([r, g, b], axis=-1), 0, 255).astype(np.uint8), "RGB").save(
        os.path.join(OUT_DIR, "travertine_cream_d.png")
    )
    h = np.where(grout, 0.24, 0.78 + 0.06 * n1)
    height_to_normal(np.clip(h, 0, 1), strength=1.9).save(os.path.join(OUT_DIR, "travertine_cream_n.png"))
    rough = np.clip((np.where(grout, 0.88, 0.48) + 0.14 * (n1 - 0.5)) * 255.0, 85, 236).astype(np.uint8)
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

    seam = (np.minimum(fy, 1.0 - fy) < 0.058) | (np.minimum(fx, 1.0 - fx) < 0.014)
    rng = np.random.default_rng(33)
    svar = rng.uniform(-19.0, 23.0, (rows, cols)).astype(np.float32)[iy, ix]
    depth = rng.uniform(0.54, 1.0, (rows, cols)).astype(np.float32)[iy, ix]
    grain = (fbm(size, 24, 4, seed=34) - 0.5) * 18.0

    base = 70.0 + svar + grain
    r = np.where(seam, 28.0, base)
    g = np.where(seam, 30.0, base + 2.0)
    b = np.where(seam, 32.0, base + 4.0)

    Image.fromarray(np.clip(np.stack([r, g, b], axis=-1), 16, 134).astype(np.uint8), "RGB").save(
        os.path.join(OUT_DIR, "batu_slate_gelap_d.png")
    )
    h = np.where(seam, 0.12, depth * 0.85 + grain / 160.0)
    height_to_normal(np.clip(h, 0, 1), strength=3.9).save(os.path.join(OUT_DIR, "batu_slate_gelap_n.png"))
    rough = np.clip((0.76 + 0.14 * (1.0 - depth)) * 255.0, 150, 242).astype(np.uint8)
    Image.fromarray(rough, "L").save(os.path.join(OUT_DIR, "batu_slate_gelap_r.png"))


def gen_beton_atap(size: int = 1024):
    """Weathered tropical flat concrete roof membrane with natural organic damp/mossy
    water-runoff streaks and warm weathered Surabaya concrete patina (drone_09 & sat_z20_zoom).
    """
    n_macro = fbm(size, 3, 5, seed=44)
    n_med = fbm(size, 10, 4, seed=45)
    n_fine = fbm(size, 28, 3, seed=46)

    # Organic rainwater drainage fans & runoff blotches (NO artificial checkerboard grid!)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size
    warp = (n_macro - 0.5) * 0.55 + (n_med - 0.5) * 0.20
    streak_coord = (xx * 1.8 + yy * 1.2 + warp * 2.8) * math.pi
    streaks = np.clip((np.sin(streak_coord) * 0.5 + 0.5) ** 2.4 * n_med * 1.45, 0.0, 1.0)

    # Broad damp pooling stains + subtle tropical mossy-olive patina near drainage edges
    damp = np.clip((n_macro - 0.40) * 2.25, 0.0, 1.0)
    moss = np.clip((n_macro - 0.52) * 2.8 * n_med, 0.0, 1.0)

    # Warm weathered concrete base matching sat_z20_zoom taupe-grey concrete
    base_v = 172.0 - 48.0 * damp - 32.0 * streaks + (n_fine - 0.5) * 18.0
    r = base_v + 6.0 - 14.0 * moss
    g = base_v + 3.0 - 6.0 * moss
    b = base_v - 7.0 - 18.0 * moss

    rgb = np.clip(np.stack([r, g, b], axis=-1), 66, 204).astype(np.uint8)
    Image.fromarray(rgb, "RGB").save(os.path.join(OUT_DIR, "beton_atap_d.png"))

    h = 0.35 * n_macro + 0.45 * n_med + 0.20 * n_fine
    height_to_normal(np.clip(h, 0, 1), strength=1.5).save(os.path.join(OUT_DIR, "beton_atap_n.png"))

    rough = np.clip((0.78 + 0.14 * damp + 0.08 * moss + 0.05 * (n_fine - 0.5)) * 255.0, 178, 248).astype(np.uint8)
    Image.fromarray(rough, "L").save(os.path.join(OUT_DIR, "beton_atap_r.png"))


def gen_granit_tangga_abu(size: int = 1024):
    """Flamed medium-dark warm gray granite for grand plaza stairs."""
    n1 = fbm(size, 16, 4, seed=55)
    n2 = fbm(size, 64, 3, seed=56)
    v = 108.0 + (n1 - 0.5) * 16.0 + (n2 - 0.5) * 14.0
    r = np.clip(v, 72, 142)
    g = np.clip(v + 1.0, 73, 143)
    b = np.clip(v + 3.0, 75, 146)
    Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8), "RGB").save(
        os.path.join(OUT_DIR, "granit_tangga_abu_d.png")
    )
    height_to_normal(n2, strength=1.7).save(os.path.join(OUT_DIR, "granit_tangga_abu_n.png"))


def gen_plester_masjid(size: int = 1024):
    """Clean bright warm-white architectural stucco/ACP with subtle panel joints for drum & minaret."""
    n1 = fbm(size, 8, 4, seed=66)
    n2 = fbm(size, 32, 3, seed=67)
    y = np.linspace(0, 4, size, endpoint=False)[:, None]
    fy = y % 1.0
    joint = np.minimum(fy, 1.0 - fy) < 0.007
    v = np.where(joint, 214.0, 244.0 + (n1 - 0.5) * 7.0 + (n2 - 0.5) * 4.5)
    Image.fromarray(np.clip(np.stack([v, v - 0.5, v - 3.0], axis=-1), 198, 253).astype(np.uint8), "RGB").save(
        os.path.join(OUT_DIR, "plester_masjid_d.png")
    )
    h = np.where(joint, 0.35, 0.72 + 0.08 * n2)
    height_to_normal(np.clip(h, 0, 1), strength=0.95).save(os.path.join(OUT_DIR, "plester_masjid_n.png"))
    rough = np.clip((0.70 + 0.14 * n1) * 255.0, 155, 228).astype(np.uint8)
    Image.fromarray(rough, "L").save(os.path.join(OUT_DIR, "plester_masjid_r.png"))


def gen_karpet_shaf(size: int = 1024):
    """Emerald-jade & warm cream-gold Indonesian mosque prayer hall carpet with crisp shaf rows."""
    img = Image.new("RGB", (size, size), (28, 96, 68))
    draw = ImageDraw.Draw(img)
    n_rows = 4
    n_cols = 8
    rh = size // n_rows
    cw = size // n_cols

    for r_i in range(n_rows):
        y0 = r_i * rh
        y1 = y0 + rh
        # Alternating subtle emerald pile tone
        bg = (26, 98, 69) if r_i % 2 == 0 else (30, 104, 74)
        draw.rectangle([0, y0, size, y1], fill=bg)
        # Warm cream-gold shaf divider band at bottom of each row
        draw.rectangle([0, y1 - 14, size, y1 - 3], fill=(224, 196, 134))
        draw.rectangle([0, y0 + 2, size, y0 + 8], fill=(184, 156, 96))
        # Subtle woven mihrab arch motif per prayer mat bay
        for c_i in range(n_cols):
            x0 = c_i * cw + 10
            x1 = (c_i + 1) * cw - 10
            xm = (x0 + x1) // 2
            arch_pts = [
                (x0, y1 - 22),
                (x0, y0 + 52),
                (xm, y0 + 18),
                (x1, y0 + 52),
                (x1, y1 - 22),
            ]
            draw.line(arch_pts, fill=(198, 174, 118), width=3)

    arr = np.array(img, dtype=np.float32)
    weave = (fbm(size, 64, 3, seed=77) - 0.5) * 18.0
    arr = np.clip(arr + weave[..., None], 0, 255).astype(np.uint8)
    Image.fromarray(arr, "RGB").save(os.path.join(OUT_DIR, "karpet_shaf_d.png"))
    height_to_normal(fbm(size, 64, 3, seed=78), strength=1.5).save(os.path.join(OUT_DIR, "karpet_shaf_n.png"))


def gen_ac_front(size: int = 512):
    """Detailed outdoor AC condenser front face: beige-white casing, recessed dark circular fan shroud,
    concentric wire fan guard rings, fan blades, and right-side service panel + louvers.
    """
    img = Image.new("RGB", (size, size), (224, 222, 215))
    draw = ImageDraw.Draw(img)
    h_img = Image.new("L", (size, size), 195)
    hdraw = ImageDraw.Draw(h_img)

    # Outer panel frame & right service door seam
    draw.rectangle([8, 8, size - 8, size - 8], outline=(165, 164, 158), width=6)
    draw.line([(int(size * 0.72), 14), (int(size * 0.72), size - 14)], fill=(140, 140, 136), width=4)

    # Dark circular recessed fan cavity (left 70%)
    cx, cy = int(size * 0.38), int(size * 0.50)
    r_fan = int(size * 0.30)
    draw.ellipse([cx - r_fan, cy - r_fan, cx + r_fan, cy + r_fan], fill=(28, 32, 36), outline=(145, 146, 142), width=6)
    hdraw.ellipse([cx - r_fan, cy - r_fan, cx + r_fan, cy + r_fan], fill=40)

    # 3 fan blades inside shroud
    for k in range(3):
        a = math.radians(k * 120 + 25)
        bx = cx + math.cos(a) * r_fan * 0.78
        by = cy + math.sin(a) * r_fan * 0.78
        draw.line([(cx, cy), (bx, by)], fill=(54, 58, 64), width=26)
    draw.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=(42, 46, 52))

    # Concentric wire safety grille & radial spokes
    for frac in (0.28, 0.48, 0.68, 0.86, 0.98):
        rr = int(r_fan * frac)
        draw.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(198, 198, 194), width=3)
        hdraw.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=215, width=3)
    for k in range(8):
        a = math.radians(k * 45)
        draw.line([(cx, cy), (cx + math.cos(a) * r_fan, cy + math.sin(a) * r_fan)], fill=(188, 188, 184), width=2)

    # Right service panel vent louvers & handle
    for y_l in range(int(size * 0.18), int(size * 0.45), 14):
        draw.rectangle([int(size * 0.76), y_l, int(size * 0.93), y_l + 6], fill=(95, 98, 102))
        hdraw.rectangle([int(size * 0.76), y_l, int(size * 0.93), y_l + 6], fill=80)
    draw.rectangle([int(size * 0.78), int(size * 0.62), int(size * 0.90), int(size * 0.70)], fill=(70, 74, 80))

    arr = np.array(img, dtype=np.float32)
    dirt = (fbm(size, 8, 3, seed=88) - 0.5) * 16.0
    Image.fromarray(np.clip(arr + dirt[..., None], 0, 255).astype(np.uint8), "RGB").save(
        os.path.join(OUT_DIR, "ac_front_d.png")
    )
    h_arr = np.array(h_img.filter(ImageFilter.GaussianBlur(radius=1.2)), dtype=np.float32) / 255.0
    height_to_normal(h_arr, strength=3.0).save(os.path.join(OUT_DIR, "ac_front_n.png"))


def gen_louver_vent(size: int = 512):
    """Architectural horizontal metal ventilation louvers (Wudhu & service wings)."""
    n_slats = 24
    y = np.linspace(0, n_slats, size, endpoint=False)[:, None]
    fy = y % 1.0
    # Sloped louver profile: bright upper face, deep dark shadow gap at bottom
    slat = np.where(fy < 0.30, 0.18, 0.45 + 0.52 * ((fy - 0.30) / 0.70))
    n1 = fbm(size, 16, 3, seed=91)
    v = np.broadcast_to((slat * 185.0 + 22.0), (size, size)) + (n1 - 0.5) * 10.0
    rgb = np.clip(np.stack([v, v + 1.0, v + 3.0], axis=-1), 18, 225).astype(np.uint8)
    Image.fromarray(rgb, "RGB").save(os.path.join(OUT_DIR, "louver_vent_d.png"))
    height_to_normal(np.broadcast_to(slat, (size, size)), strength=4.2).save(
        os.path.join(OUT_DIR, "louver_vent_n.png")
    )
    rough = np.clip((0.46 + 0.18 * (1.0 - slat)) * 255.0, 95, 220).astype(np.uint8)
    Image.fromarray(np.broadcast_to(rough, (size, size)), "L").save(
        os.path.join(OUT_DIR, "louver_vent_r.png")
    )


if __name__ == "__main__":
    import sys
    gen_krawangan_star()
    if "--krawangan" in sys.argv:
        sys.exit(0)
    gen_travertine_cream()
    gen_batu_slate_gelap()
    gen_beton_atap()
    gen_granit_tangga_abu()
    gen_plester_masjid()
    gen_karpet_shaf()
    gen_ac_front()
    gen_louver_vent()
    print("Generated all Masjid Ulul 'Azmi V4 PBR textures in:", OUT_DIR)
