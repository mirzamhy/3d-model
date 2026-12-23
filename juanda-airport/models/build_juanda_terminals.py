"""
Build modular, high-detail Blender 5.2 (EEVEE) procedural 3D assets for
Bandara Internasional Juanda (WARR / SUB):
  - terminal1_juanda.glb   (airside faces -Y Blender -> +Z glTF, ~320 m wide)
  - terminal2_juanda.glb   (airside faces +Y Blender -> -Z glTF, ~240 m wide)
  - juanda_landmarks.glb   (Masjid_AtTaqwa, Otoritas_Bandara, Grha_Satu, Cargo_Warehouse_A/B)
  - gse_props.glb          (Apron_Floodlight_Mast, Pushback_Tug, Boarding_Stairs, Fuel_Truck, Windsock_Pole)
Plus 4 studio verification renders in models/renders_terminals/.

Self-contained dual-mode script:
  - When launched inside Blender, invokes system Python with `--gen-textures <dir>`
    to generate crisp PIL/numpy PBR textures (including TrueType signage), then
    loads & packs all images into every GLB.
"""

import os
import sys
import math
import shutil
import subprocess
import tempfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RENDER_DIR = os.path.join(BASE_DIR, "renders_terminals")


# =============================================================================
# PART 1: SYSTEM-PYTHON PIL/NUMPY PBR TEXTURE GENERATOR
# =============================================================================

def generate_all_textures(tex_dir: str) -> None:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont, ImageFilter

    os.makedirs(tex_dir, exist_ok=True)
    rng = np.random.default_rng(42)

    def load_font(candidates, size):
        font_dirs = [r"C:\Windows\Fonts", "/usr/share/fonts/truetype/dejavu"]
        for name in candidates:
            for d in font_dirs:
                p = os.path.join(d, name)
                if os.path.exists(p):
                    return ImageFont.truetype(p, size)
        return ImageFont.load_default()

    def height_to_normal(h: np.ndarray, strength: float = 3.0) -> Image.Image:
        # Seamless wrapped central differences for tangent-space normal map
        gx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
        gy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
        # OpenGL tangent-space (+Y up -> negate row gradient)
        nx = -gx
        ny = gy
        nz = np.ones_like(h)
        length = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
        rgb = np.stack([
            (nx / length * 0.5 + 0.5) * 255.0,
            (ny / length * 0.5 + 0.5) * 255.0,
            (nz / length * 0.5 + 0.5) * 255.0,
        ], axis=-1).clip(0, 255).astype(np.uint8)
        return Image.fromarray(rgb, mode="RGB")

    def save_rgb(arr, name):
        Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").save(
            os.path.join(tex_dir, name)
        )

    def save_gray(arr, name):
        Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="L").save(
            os.path.join(tex_dir, name)
        )

    def make_clay_tiles(prefix, base_rgb, dark_rgb, warm_rgb, cols=24, rows=14, size=1024):
        yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
        u = xx / size
        v = yy / size
        row_f = v * rows
        row_idx = np.floor(row_f).astype(np.int32)
        row_t = row_f - row_idx  # 0 top -> 1 bottom of tile course
        # Stagger alternate rows by half tile
        col_f = u * cols + (row_idx % 2) * 0.5
        col_idx = np.floor(col_f).astype(np.int32) % cols
        col_t = col_f - np.floor(col_f)

        # Barrel-tile arch profile across X + lip overlap shadow across Y
        arch = np.sin(col_t * math.pi) ** 0.72
        overlap_lip = np.clip((1.0 - row_t) * 6.5, 0.0, 1.0)
        lip_shadow = np.clip(row_t * 10.0, 0.30, 1.0)
        height = arch * (0.55 + 0.45 * row_t) * overlap_lip
        # Per-tile deterministic color variation
        tile_seed = rng.uniform(0.0, 1.0, (rows, cols))
        var = tile_seed[row_idx % rows, col_idx]
        # Subtle tile-level weathering & speckle noise
        grain = rng.normal(0.0, 0.035, (size, size)).astype(np.float32)
        # Moss/soot streaks near overlap edges
        soot = np.clip((0.28 - row_t) * 3.5, 0.0, 1.0) * 0.25

        base = np.array(base_rgb, dtype=np.float32)
        dark = np.array(dark_rgb, dtype=np.float32)
        warm = np.array(warm_rgb, dtype=np.float32)

        rgb = np.zeros((size, size, 3), dtype=np.float32)
        for c in range(3):
            col_mix = base[c] + (warm[c] - base[c]) * (var - 0.5) * 1.4
            col_mix = col_mix * (0.76 + 0.28 * arch) * (0.58 + 0.42 * lip_shadow)
            col_mix = col_mix * (1.0 - soot) + dark[c] * soot
            rgb[..., c] = col_mix + grain * 255.0

        # Subtle crisp groove line between adjacent tiles
        groove = np.exp(-((np.minimum(col_t, 1.0 - col_t)) / 0.045) ** 2)
        rgb *= (1.0 - 0.28 * groove[..., None])

        rough = (0.78 - 0.14 * arch + 0.08 * soot + grain * 0.6) * 255.0
        save_rgb(rgb, f"{prefix}_bc.png")
        save_gray(rough, f"{prefix}_rough.png")
        height_to_normal(height - 0.18 * groove, strength=4.5).save(
            os.path.join(tex_dir, f"{prefix}_norm.png")
        )

    # 1 & 2. Terracotta & dark aged Javanese clay tiles
    make_clay_tiles("terracotta_tile", (162, 92, 62), (76, 40, 26), (192, 112, 74), cols=26, rows=16)
    make_clay_tiles("terracotta_dark", (94, 58, 43), (42, 24, 17), (122, 76, 54), cols=26, rows=16)

    # 3. Pale-cream modernist concrete panels
    size = 1024
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    base_c = np.full((size, size, 3), [223, 218, 206], dtype=np.float32)
    # Multi-scale subtle noise
    coarse = np.array(
        Image.fromarray(rng.integers(0, 255, (64, 64), dtype=np.uint8)).resize((size, size), Image.BICUBIC),
        dtype=np.float32
    ) / 255.0 - 0.5
    fine = rng.normal(0.0, 1.0, (size, size)).astype(np.float32)
    # 4x4 architectural expansion joint grid
    px = (xx % 256)
    py = (yy % 256)
    seam_x = np.exp(-((np.minimum(px, 256 - px)) / 1.8) ** 2)
    seam_y = np.exp(-((np.minimum(py, 256 - py)) / 1.8) ** 2)
    seam = np.maximum(seam_x, seam_y)
    # Subtle per-panel tone shift
    pi = ((xx // 256).astype(np.int32) * 4 + (yy // 256).astype(np.int32))
    panel_shift = rng.uniform(-5.5, 5.5, 16)[pi % 16]
    # Light rain streak fade below horizontal joints
    streak = np.exp(-py / 36.0) * (0.4 + 0.6 * np.clip(coarse + 0.5, 0, 1)) * 7.0
    for c in range(3):
        base_c[..., c] += coarse * 10.0 + fine * 2.5 + panel_shift - streak
    base_c *= (1.0 - 0.22 * seam[..., None])
    rough_c = np.clip(200.0 + coarse * 28.0 + fine * 8.0 + seam * 35.0, 150, 248)
    save_rgb(base_c, "concrete_cream_bc.png")
    save_gray(rough_c, "concrete_cream_rough.png")
    height_to_normal(1.0 - 0.65 * seam + coarse * 0.08, strength=3.2).save(
        os.path.join(tex_dir, "concrete_cream_norm.png")
    )

    # 4. Terminal 1 Airside Red Fascia Signage: BANDAR UDARA INTERNASIONAL JUANDA
    W, H = 2048, 256
    img = Image.new("RGB", (W, H), (226, 221, 209))
    draw = ImageDraw.Draw(img)
    # Subtle top/bottom trim border & expansion lines
    draw.rectangle([0, 0, W, 12], fill=(198, 192, 180))
    draw.rectangle([0, H - 14, W, H], fill=(184, 178, 166))
    for sx in range(256, W, 256):
        draw.line([(sx, 0), (sx, H)], fill=(208, 203, 191), width=2)
    text = "BANDAR UDARA INTERNASIONAL JUANDA"
    font = load_font(["ARIALNB.TTF", "arialbd.ttf", "segoeuib.ttf", "calibrib.ttf"], 114)
    # Fit width comfortably with horizontal breathing room
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    if tw > W - 80:
        scale = (W - 80) / tw
        font = load_font(["ARIALNB.TTF", "arialbd.ttf", "segoeuib.ttf"], int(114 * scale))
        bbox = draw.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = (W - tw) // 2 - bbox[0]
    ty = (H - th) // 2 - bbox[1]
    # Crisp slight shadow + bold raised dark-red lettering on cream fascia
    draw.text((tx + 5, ty + 6), text, font=font, fill=(96, 86, 76))
    draw.text((tx, ty), text, font=font, fill=(178, 22, 22))
    draw.text((tx + 1, ty), text, font=font, fill=(178, 22, 22))
    img.save(os.path.join(tex_dir, "t1_signage_bc.png"))

    # 5. Terminal 1 Landside Departure Gate Gantry Sign
    W, H = 1024, 256
    img = Image.new("RGB", (W, H), (32, 36, 40))
    draw = ImageDraw.Draw(img)
    draw.rectangle([W - 170, 0, W, H], fill=(234, 179, 8))
    draw.rectangle([0, 0, W, 10], fill=(234, 179, 8))
    draw.rectangle([0, H - 10, W, H], fill=(234, 179, 8))
    # Left arrow
    ax, ay = 78, H // 2
    draw.polygon([(ax - 42, ay), (ax + 2, ay - 36), (ax + 2, ay - 14),
                  (ax + 48, ay - 14), (ax + 48, ay + 14), (ax + 2, ay + 14),
                  (ax + 2, ay + 36)], fill=(234, 179, 8))
    # Simple takeoff plane icon on yellow tile
    px0, py0 = W - 85, H // 2 + 8
    draw.polygon([(px0 - 46, py0 + 8), (px0 + 44, py0 - 20), (px0 + 50, py0 - 12),
                  (px0 + 6, py0 + 10), (px0 - 2, py0 + 30), (px0 - 16, py0 + 28),
                  (px0 - 14, py0 + 12), (px0 - 42, py0 + 20)], fill=(28, 32, 36))
    draw.rectangle([px0 - 38, py0 + 36, px0 + 38, py0 + 44], fill=(28, 32, 36))
    f_main = load_font(["segoeuib.ttf", "arialbd.ttf"], 54)
    f_sub = load_font(["segoeui.ttf", "arial.ttf"], 34)
    draw.text((155, 62), "Gerbang Keberangkatan", font=f_main, fill=(246, 246, 246))
    draw.text((155, 134), "Departure Gates", font=f_sub, fill=(224, 198, 118))
    img.save(os.path.join(tex_dir, "t1_dropoff_sign_bc.png"))

    # 6. Terminal 1 Dark-tinted ribbon observation glass + interior amber glow
    W, H = 1024, 512
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = xx / W, yy / H
    # Vertical sky/ground tint inside dark observation glass
    bc = np.zeros((H, W, 3), dtype=np.float32)
    bc[..., 0] = 24 + 18 * (1 - v)
    bc[..., 1] = 35 + 24 * (1 - v)
    bc[..., 2] = 44 + 32 * (1 - v)
    # Soft warm interior reflections/glow bands inside lounge
    mull_cols = 8
    mx = (u * mull_cols) % 1.0
    mull_v = ((mx < 0.045) | (mx > 0.955))
    mull_h = (v < 0.06) | (v > 0.94) | ((v > 0.66) & (v < 0.70))
    mull = mull_v | mull_h
    pane_idx = np.floor(u * mull_cols).astype(np.int32)
    pane_glow = np.array([0.85, 0.35, 0.95, 0.60, 0.40, 0.90, 0.70, 0.45])[pane_idx % 8]
    warm_band = np.exp(-((v - 0.36) / 0.22) ** 2) * pane_glow
    emit = np.zeros((H, W, 3), dtype=np.float32)
    emit[..., 0] = warm_band * 245.0
    emit[..., 1] = warm_band * 172.0
    emit[..., 2] = warm_band * 92.0
    emit[mull] = 0.0
    bc += emit * 0.22
    bc[mull] = [28, 32, 36]
    rough_g = np.where(mull, 108.0, 16.0)
    save_rgb(bc, "t1_glass_bc.png")
    save_gray(rough_g, "t1_glass_rough.png")
    save_rgb(emit, "t1_glass_emit.png")

    # 7. Subtle Garbarata Side Banner Panel
    W, H = 512, 192
    img = Image.new("RGB", (W, H), (22, 46, 86))
    draw = ImageDraw.Draw(img)
    draw.polygon([(0, 0), (140, 0), (88, H), (0, H)], fill=(172, 28, 32))
    draw.polygon([(140, 0), (168, 0), (116, H), (88, H)], fill=(234, 179, 8))
    f_ad = load_font(["segoeuib.ttf", "arialbd.ttf"], 54)
    f_ad2 = load_font(["segoeui.ttf", "arial.ttf"], 26)
    draw.text((190, 44), "JUANDA", font=f_ad, fill=(248, 250, 252))
    draw.text((192, 114), "SURABAYA · SUB", font=f_ad2, fill=(198, 214, 232))
    img.save(os.path.join(tex_dir, "t1_garbarata_ad_bc.png"))

    # 8. Terminal 2 Pale-Silver Standing-Seam Roof
    size = 1024
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u, v = xx / size, yy / size
    ribs = 24
    rf = (u * ribs) % 1.0
    seam_ridge = np.exp(-((np.minimum(rf, 1.0 - rf)) / 0.055) ** 2)
    lap_y = np.exp(-(((v * 4) % 1.0) / 0.025) ** 2)
    col_var = rng.uniform(-7, 7, ribs)[np.floor(u * ribs).astype(np.int32) % ribs]
    grain = rng.normal(0.0, 2.2, (size, size))
    bc = np.zeros((size, size, 3), dtype=np.float32)
    bc[..., 0] = 200 + col_var + grain - seam_ridge * 82 - lap_y * 22
    bc[..., 1] = 208 + col_var + grain - seam_ridge * 80 - lap_y * 22
    bc[..., 2] = 213 + col_var + grain - seam_ridge * 76 - lap_y * 20
    rough = np.clip(90.0 + seam_ridge * 38.0 + grain * 2.0 - col_var, 60, 155)
    save_rgb(bc, "t2_roof_silver_bc.png")
    save_gray(rough, "t2_roof_silver_rough.png")
    height_to_normal(seam_ridge * 0.9 - lap_y * 0.25, strength=4.2).save(
        os.path.join(tex_dir, "t2_roof_silver_norm.png")
    )

    # 9. Terminal 2 Blue-Grey Reflective Curtain Wall Glass
    size = 1024
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u, v = xx / size, yy / size
    bc = np.zeros((size, size, 3), dtype=np.float32)
    bc[..., 0] = 44 + 26 * (1 - v)
    bc[..., 1] = 72 + 34 * (1 - v)
    bc[..., 2] = 90 + 38 * (1 - v)
    mull_v = (((u * 8) % 1.0) < 0.04) | (((u * 8) % 1.0) > 0.96)
    mull_h = (((v * 6) % 1.0) < 0.045) | (((v * 6) % 1.0) > 0.955)
    mull = mull_v | mull_h
    # Interior slab & warm architectural glow visible inside upper hall
    slab = (v > 0.48) & (v < 0.56)
    glow_mask = np.exp(-((v - 0.72) / 0.16) ** 2) * 0.65 + np.exp(-((v - 0.26) / 0.14) ** 2) * 0.5
    emit = np.zeros((size, size, 3), dtype=np.float32)
    emit[..., 0] = glow_mask * 238.0
    emit[..., 1] = glow_mask * 196.0
    emit[..., 2] = glow_mask * 138.0
    emit[mull | slab] = 0.0
    bc[slab] = [120, 126, 130]
    bc[mull] = [44, 52, 58]
    rough = np.where(mull, 96.0, 14.0)
    save_rgb(bc, "t2_glass_bc.png")
    save_gray(rough, "t2_glass_rough.png")
    save_rgb(emit, "t2_glass_emit.png")

    # 10. Terminal 2 Signage Plaque
    W, H = 1024, 192
    img = Image.new("RGB", (W, H), (44, 56, 68))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, W, 10], fill=(198, 210, 218))
    draw.rectangle([0, H - 10, W, H], fill=(14, 165, 233))
    f_t2 = load_font(["segoeuib.ttf", "arialbd.ttf"], 72)
    txt = "TERMINAL 2 · INTERNASIONAL"
    bb = draw.textbbox((0, 0), txt, font=f_t2)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    if tw > W - 80:
        f_t2 = load_font(["segoeuib.ttf", "arialbd.ttf"], int(72 * (W - 80) / tw))
        bb = draw.textbbox((0, 0), txt, font=f_t2)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
    draw.text(((W - tw) // 2 - bb[0], (H - th) // 2 - bb[1]), txt, font=f_t2, fill=(240, 245, 248))
    img.save(os.path.join(tex_dir, "t2_signage_bc.png"))

    # 11. Masjid At-Taqwa Gold Fascia Sign
    W, H = 1024, 192
    img = Image.new("RGB", (W, H), (124, 70, 46))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, W, 8], fill=(168, 128, 62))
    draw.rectangle([0, H - 8, W, H], fill=(168, 128, 62))
    f_m = load_font(["arialbd.ttf", "segoeuib.ttf"], 86)
    txt = "MASJID AT-TAQWA"
    bb = draw.textbbox((0, 0), txt, font=f_m)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx, ty = (W - tw) // 2 - bb[0], (H - th) // 2 - bb[1]
    draw.text((tx + 4, ty + 5), txt, font=f_m, fill=(52, 26, 14))
    draw.text((tx, ty), txt, font=f_m, fill=(238, 198, 92))
    img.save(os.path.join(tex_dir, "masjid_sign_bc.png"))

    # 12. Cargo Warehouse Corrugated Metal
    size = 1024
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u, v = xx / size, yy / size
    corr = np.sin(u * 48.0 * 2.0 * math.pi) * 0.5 + 0.5
    lap = np.exp(-(((v * 4) % 1.0) / 0.03) ** 2)
    grime = (1.0 - v) ** 3 * 22.0 + rng.normal(0, 2.5, (size, size))
    bc = np.zeros((size, size, 3), dtype=np.float32)
    bc[..., 0] = 204 + corr * 20 - lap * 24 - grime
    bc[..., 1] = 209 + corr * 20 - lap * 24 - grime
    bc[..., 2] = 214 + corr * 18 - lap * 22 - grime * 0.85
    rough = np.clip(112 + (1 - corr) * 28 + lap * 40, 82, 190)
    save_rgb(bc, "cargo_metal_bc.png")
    save_gray(rough, "cargo_metal_rough.png")
    height_to_normal(corr * 0.85 - lap * 0.3, strength=3.6).save(
        os.path.join(tex_dir, "cargo_metal_norm.png")
    )

    # 13. Cargo Blue Rolling Shutter Door
    size = 512
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u, v = xx / size, yy / size
    slat = np.sin(v * 34.0 * 2.0 * math.pi) * 0.5 + 0.5
    bc = np.zeros((size, size, 3), dtype=np.float32)
    bc[..., 0] = 26 + slat * 16
    bc[..., 1] = 74 + slat * 26
    bc[..., 2] = 132 + slat * 34
    # Bottom yellow/black warning stripe
    bottom = v > 0.92
    stripe = (((u * 14.0 + v * 3.0) % 1.0) > 0.5)
    bc[bottom & stripe] = [234, 179, 8]
    bc[bottom & (~stripe)] = [32, 34, 38]
    # Dark vertical side tracks
    side = (u < 0.04) | (u > 0.96)
    bc[side] = [44, 52, 62]
    save_rgb(bc, "cargo_shutter_bc.png")
    height_to_normal(slat, strength=3.8).save(os.path.join(tex_dir, "cargo_shutter_norm.png"))

    # 14. Fuel Tanker Wrap (White + Red Stripe + JET-A1)
    W, H = 1024, 512
    img = Image.new("RGB", (W, H), (242, 244, 246))
    draw = ImageDraw.Draw(img)
    # Bold red equatorial band
    draw.rectangle([0, 198, W, 314], fill=(198, 36, 36))
    draw.rectangle([0, 184, W, 196], fill=(32, 36, 42))
    draw.rectangle([0, 316, W, 326], fill=(32, 36, 42))
    f_jet = load_font(["arialbd.ttf", "segoeuib.ttf"], 84)
    f_fl = load_font(["arialbd.ttf", "segoeuib.ttf"], 34)
    for cx in [256, 768]:
        txt = "JET-A1"
        bb = draw.textbbox((0, 0), txt, font=f_jet)
        draw.text((cx - (bb[2] - bb[0]) // 2, 212), txt, font=f_jet, fill=(252, 252, 252))
        t2 = "AVIATION FUEL"
        bb2 = draw.textbbox((0, 0), t2, font=f_fl)
        draw.text((cx - (bb2[2] - bb2[0]) // 2, 342), t2, font=f_fl, fill=(180, 32, 32))
    img.save(os.path.join(tex_dir, "fuel_tank_bc.png"))

    # 15. Windsock 5-Band High-Vis Orange/White
    W, H = 512, 512
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = xx / W
    band = np.floor(u * 5.0).astype(np.int32)
    is_orange = (band % 2) == 0
    weave = (np.sin(xx * 0.9) * np.sin(yy * 0.9)) * 6.0
    bc = np.zeros((H, W, 3), dtype=np.float32)
    bc[is_orange] = [242, 88, 26]
    bc[~is_orange] = [244, 244, 240]
    bc += weave[..., None]
    save_rgb(bc, "windsock_bc.png")

    # 16. Office Ribbon Windows (Otoritas Bandara & Grha Satu)
    W, H = 1024, 512
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = xx / W, yy / H
    bc = np.zeros((H, W, 3), dtype=np.float32)
    bc[..., 0] = 48 + 26 * (1 - v)
    bc[..., 1] = 74 + 34 * (1 - v)
    bc[..., 2] = 96 + 38 * (1 - v)
    mull_v = (((u * 10) % 1.0) < 0.05) | (((u * 10) % 1.0) > 0.95)
    mull_h = (v < 0.06) | (v > 0.94) | ((v > 0.56) & (v < 0.62))
    mull = mull_v | mull_h
    p_idx = np.floor(u * 10).astype(np.int32) % 10
    lit = np.array([0.8, 0.2, 0.9, 0.6, 0.1, 0.85, 0.5, 0.95, 0.3, 0.7])[p_idx]
    emit = np.zeros((H, W, 3), dtype=np.float32)
    emit[..., 0] = lit * 220 * (1 - 0.3 * v)
    emit[..., 1] = lit * 198 * (1 - 0.3 * v)
    emit[..., 2] = lit * 145 * (1 - 0.3 * v)
    emit[mull] = 0
    bc[mull] = [56, 60, 64]
    save_rgb(bc, "office_glass_bc.png")
    save_rgb(emit, "office_glass_emit.png")

    # 17. Warm Teak Wood Grain (T2 interior columns & T1 wood eaves)
    size = 512
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u, v = xx / size, yy / size
    ring = np.sin(u * 38.0 + np.sin(v * 6.0 * math.pi) * 1.4) * 0.5 + 0.5
    grain = rng.normal(0, 3.0, (size, size))
    bc = np.zeros((size, size, 3), dtype=np.float32)
    bc[..., 0] = 152 + ring * 28 + grain
    bc[..., 1] = 96 + ring * 20 + grain * 0.7
    bc[..., 2] = 54 + ring * 14 + grain * 0.5
    save_rgb(bc, "teak_wood_bc.png")

    # 18. T1 Interior Chevron Baffle Accent Hint
    W, H = 1024, 256
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    tri = np.abs(((xx / 128.0) % 2.0) - 1.0)
    stripe = ((yy / 18.0 + tri * 4.5) % 1.0) > 0.45
    bc = np.where(stripe[..., None], np.array([232, 230, 224]), np.array([34, 34, 38])).astype(np.float32)
    save_rgb(bc, "chevron_ceiling_bc.png")

    print(f"[TEX] Generated 18 PBR texture families in {tex_dir}")


if "--gen-textures" in sys.argv:
    idx = sys.argv.index("--gen-textures")
    generate_all_textures(sys.argv[idx + 1])
    sys.exit(0)


# =============================================================================
# PART 2: BLENDER 5.2 PROCEDURAL MODELING, SHADING, RENDERING & EXPORT
# =============================================================================

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


def find_system_python() -> str:
    for cand in ["python", "python3", "py"]:
        p = shutil.which(cand)
        if p and "Blender" not in p:
            return p
    return "python"


def ensure_textures(tex_dir: str) -> None:
    py = find_system_python()
    script_path = os.path.abspath(__file__)
    cmd = [py, script_path, "--gen-textures", tex_dir]
    subprocess.check_call(cmd)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0


def load_packed_image(tex_dir: str, filename: str, colorspace: str = "sRGB"):
    key = filename
    if key in bpy.data.images:
        img = bpy.data.images[key]
        img.colorspace_settings.name = colorspace
        if not img.packed_file:
            img.pack()
        return img
    path = os.path.join(tex_dir, filename)
    img = bpy.data.images.load(path)
    img.name = key
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


def make_pbr_mat(
    name: str,
    tex_dir: str = None,
    base_color=(0.8, 0.8, 0.8, 1.0),
    bc_img: str = None,
    rough_img: str = None,
    norm_img: str = None,
    emit_img: str = None,
    metallic: float = 0.0,
    roughness: float = 0.72,
    normal_strength: float = 1.0,
    emission_color=None,
    emission_strength: float = 0.0,
):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (500, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness

    if bc_img and tex_dir:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.location = (-260, 260)
        tex.image = load_packed_image(tex_dir, bc_img, "sRGB")
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    if rough_img and tex_dir:
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.location = (-260, 0)
        tex_r.image = load_packed_image(tex_dir, rough_img, "Non-Color")
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

    if norm_img and tex_dir:
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.location = (-460, -280)
        tex_n.image = load_packed_image(tex_dir, norm_img, "Non-Color")
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (-160, -280)
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if emit_img and tex_dir and emission_strength > 0.0:
        tex_e = nt.nodes.new("ShaderNodeTexImage")
        tex_e.location = (-260, -520)
        tex_e.image = load_packed_image(tex_dir, emit_img, "sRGB")
        nt.links.new(tex_e.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    elif emission_color and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = emission_color
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    return mat


def build_materials(tex_dir: str) -> dict:
    return {
        "terracotta": make_pbr_mat(
            "Mat_Terracotta_Tile", tex_dir, bc_img="terracotta_tile_bc.png",
            rough_img="terracotta_tile_rough.png", norm_img="terracotta_tile_norm.png",
            normal_strength=1.2,
        ),
        "terracotta_dark": make_pbr_mat(
            "Mat_Terracotta_Dark", tex_dir, bc_img="terracotta_dark_bc.png",
            rough_img="terracotta_dark_rough.png", norm_img="terracotta_dark_norm.png",
            normal_strength=1.15,
        ),
        "ridge_dark": make_pbr_mat(
            "Mat_Ridge_Dark", base_color=(0.19, 0.11, 0.08, 1.0), roughness=0.68
        ),
        "concrete_cream": make_pbr_mat(
            "Mat_Concrete_Cream", tex_dir, bc_img="concrete_cream_bc.png",
            rough_img="concrete_cream_rough.png", norm_img="concrete_cream_norm.png",
            normal_strength=0.7,
        ),
        "concrete_trim": make_pbr_mat(
            "Mat_Concrete_Trim", base_color=(0.66, 0.63, 0.57, 1.0), roughness=0.78
        ),
        "concrete_dark": make_pbr_mat(
            "Mat_Concrete_Dark", base_color=(0.24, 0.25, 0.26, 1.0), roughness=0.84
        ),
        "plinth_marble": make_pbr_mat(
            "Mat_Marble_Cream", base_color=(0.90, 0.88, 0.83, 1.0), roughness=0.22
        ),
        "t1_glass": make_pbr_mat(
            "Mat_T1_Glass", tex_dir, bc_img="t1_glass_bc.png",
            rough_img="t1_glass_rough.png", emit_img="t1_glass_emit.png",
            metallic=0.35, emission_strength=0.45,
        ),
        "t1_signage": make_pbr_mat(
            "Mat_T1_Signage", tex_dir, bc_img="t1_signage_bc.png", roughness=0.48
        ),
        "t1_dropoff_sign": make_pbr_mat(
            "Mat_T1_DropOff_Sign", tex_dir, bc_img="t1_dropoff_sign_bc.png",
            roughness=0.42, emission_color=(0.95, 0.80, 0.35, 1.0), emission_strength=0.0,
        ),
        "t1_garbarata_ad": make_pbr_mat(
            "Mat_T1_Garbarata_Ad", tex_dir, bc_img="t1_garbarata_ad_bc.png", roughness=0.45
        ),
        "t2_roof_silver": make_pbr_mat(
            "Mat_T2_Roof_Silver", tex_dir, bc_img="t2_roof_silver_bc.png",
            rough_img="t2_roof_silver_rough.png", norm_img="t2_roof_silver_norm.png",
            metallic=0.68, normal_strength=1.1,
        ),
        "t2_rib_dark": make_pbr_mat(
            "Mat_T2_Rib_Dark", base_color=(0.24, 0.27, 0.30, 1.0), metallic=0.62, roughness=0.42
        ),
        "t2_glass": make_pbr_mat(
            "Mat_T2_Glass", tex_dir, bc_img="t2_glass_bc.png",
            rough_img="t2_glass_rough.png", emit_img="t2_glass_emit.png",
            metallic=0.42, emission_strength=0.42,
        ),
        "t2_signage": make_pbr_mat(
            "Mat_T2_Signage", tex_dir, bc_img="t2_signage_bc.png", roughness=0.35, metallic=0.25
        ),
        "steel_white": make_pbr_mat(
            "Mat_Steel_White", base_color=(0.86, 0.87, 0.88, 1.0), metallic=0.28, roughness=0.36
        ),
        "steel_galv": make_pbr_mat(
            "Mat_Steel_Galv", base_color=(0.64, 0.67, 0.70, 1.0), metallic=0.78, roughness=0.38
        ),
        "steel_dark": make_pbr_mat(
            "Mat_Steel_Dark", base_color=(0.14, 0.16, 0.18, 1.0), metallic=0.58, roughness=0.46
        ),
        "rubber_black": make_pbr_mat(
            "Mat_Rubber_Black", base_color=(0.06, 0.06, 0.07, 1.0), roughness=0.90
        ),
        "amber_louver": make_pbr_mat(
            "Mat_Amber_Louver", base_color=(0.82, 0.50, 0.20, 1.0), roughness=0.45,
            emission_color=(0.95, 0.58, 0.22, 1.0), emission_strength=1.1,
        ),
        "amber_glow": make_pbr_mat(
            "Mat_Amber_Glow", base_color=(1.0, 0.74, 0.32, 1.0), roughness=0.2,
            emission_color=(1.0, 0.70, 0.26, 1.0), emission_strength=6.5,
        ),
        "cool_led": make_pbr_mat(
            "Mat_Cool_LED", base_color=(0.92, 0.96, 1.0, 1.0), roughness=0.15,
            emission_color=(0.90, 0.95, 1.0, 1.0), emission_strength=8.5,
        ),
        "red_beacon": make_pbr_mat(
            "Mat_Red_Beacon", base_color=(0.95, 0.12, 0.08, 1.0), roughness=0.2,
            emission_color=(1.0, 0.12, 0.06, 1.0), emission_strength=6.0,
        ),
        "yellow_safety": make_pbr_mat(
            "Mat_Yellow_Safety", base_color=(0.92, 0.69, 0.04, 1.0), roughness=0.40
        ),
        "red_paint": make_pbr_mat(
            "Mat_Red_Paint", base_color=(0.74, 0.12, 0.12, 1.0), roughness=0.38
        ),
        "white_paint": make_pbr_mat(
            "Mat_White_Paint", base_color=(0.91, 0.92, 0.93, 1.0), roughness=0.32
        ),
        "foliage_dark": make_pbr_mat(
            "Mat_Foliage_Dark", base_color=(0.18, 0.30, 0.12, 1.0), roughness=0.88
        ),
        "foliage_light": make_pbr_mat(
            "Mat_Foliage_Light", base_color=(0.27, 0.42, 0.17, 1.0), roughness=0.84
        ),
        "teak_wood": make_pbr_mat(
            "Mat_Teak_Wood", tex_dir, bc_img="teak_wood_bc.png", roughness=0.46
        ),
        "chevron": make_pbr_mat(
            "Mat_Chevron", tex_dir, bc_img="chevron_ceiling_bc.png", roughness=0.7
        ),
        "masjid_terracotta": make_pbr_mat(
            "Mat_Masjid_Terracotta", base_color=(0.44, 0.21, 0.13, 1.0), roughness=0.76
        ),
        "masjid_arch_cream": make_pbr_mat(
            "Mat_Masjid_Arch_Cream", base_color=(0.91, 0.87, 0.77, 1.0), roughness=0.58,
            emission_color=(0.96, 0.89, 0.72, 1.0), emission_strength=0.14,
        ),
        "masjid_sign": make_pbr_mat(
            "Mat_Masjid_Sign", tex_dir, bc_img="masjid_sign_bc.png", roughness=0.45
        ),
        "gold_brass": make_pbr_mat(
            "Mat_Gold_Brass", base_color=(0.88, 0.68, 0.24, 1.0), metallic=0.92, roughness=0.26
        ),
        "office_glass": make_pbr_mat(
            "Mat_Office_Glass", tex_dir, bc_img="office_glass_bc.png",
            emit_img="office_glass_emit.png", metallic=0.35, roughness=0.09,
            emission_strength=0.35,
        ),
        "cargo_metal": make_pbr_mat(
            "Mat_Cargo_Metal", tex_dir, bc_img="cargo_metal_bc.png",
            rough_img="cargo_metal_rough.png", norm_img="cargo_metal_norm.png",
            metallic=0.42, normal_strength=0.95,
        ),
        "cargo_shutter": make_pbr_mat(
            "Mat_Cargo_Shutter", tex_dir, bc_img="cargo_shutter_bc.png",
            norm_img="cargo_shutter_norm.png", metallic=0.35, roughness=0.44,
            normal_strength=1.0,
        ),
        "fuel_tank": make_pbr_mat(
            "Mat_Fuel_Tank", tex_dir, bc_img="fuel_tank_bc.png", roughness=0.26, metallic=0.15
        ),
        "windsock": make_pbr_mat(
            "Mat_Windsock", tex_dir, bc_img="windsock_bc.png", roughness=0.84
        ),
        "headlight": make_pbr_mat(
            "Mat_Headlight", base_color=(1.0, 0.96, 0.86, 1.0), roughness=0.1,
            emission_color=(1.0, 0.95, 0.82, 1.0), emission_strength=4.5,
        ),
        "taillight": make_pbr_mat(
            "Mat_Taillight", base_color=(0.9, 0.08, 0.06, 1.0), roughness=0.15,
            emission_color=(1.0, 0.08, 0.06, 1.0), emission_strength=3.5,
        ),
    }


# =============================================================================
# BMESH MULTI-MATERIAL BUILDER HELPERS
# =============================================================================

class MeshBuilder:
    """Builds clean, watertight, UV-mapped multi-material meshes in one pass."""

    def __init__(self, name: str):
        self.name = name
        self.bm = bmesh.new()
        self.uv_layer = self.bm.loops.layers.uv.new("UVMap")
        self.mats = []
        self.mat_idx = {}

    def mid(self, mat) -> int:
        if mat.name not in self.mat_idx:
            self.mat_idx[mat.name] = len(self.mats)
            self.mats.append(mat)
        return self.mat_idx[mat.name]

    def _box_uv_face(self, face, scale: float):
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                loop[self.uv_layer].uv = (co.x / scale, co.y / scale)
            elif ax >= ay:
                loop[self.uv_layer].uv = (co.y / scale, co.z / scale)
            else:
                loop[self.uv_layer].uv = (co.x / scale, co.z / scale)

    def add_box(self, cx, cy, cz, sx, sy, sz, mat, uv_scale=6.0, rot_z=0.0):
        m = self.mid(mat)
        mat_xform = (
            Matrix.Translation((cx, cy, cz))
            @ Matrix.Rotation(rot_z, 4, 'Z')
            @ Matrix.Diagonal((sx, sy, sz, 1.0))
        )
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=mat_xform)
        verts = set(res["verts"])
        faces = [f for f in self.bm.faces if all(v in verts for v in f.verts)]
        for f in faces:
            f.material_index = m
            self._box_uv_face(f, uv_scale)
        return faces

    def add_box_bounds(self, x0, x1, y0, y1, z0, z1, mat, uv_scale=6.0):
        return self.add_box(
            (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5,
            abs(x1 - x0), abs(y1 - y0), abs(z1 - z0),
            mat, uv_scale=uv_scale,
        )

    def add_oriented_beam(self, p0, p1, w, h, mat, uv_scale=4.0):
        p0 = Vector(p0)
        p1 = Vector(p1)
        d = p1 - p0
        length = d.length
        if length < 1e-4:
            return
        mid = (p0 + p1) * 0.5
        z_axis = d.normalized()
        up = Vector((0, 0, 1)) if abs(z_axis.z) < 0.95 else Vector((1, 0, 0))
        x_axis = up.cross(z_axis).normalized()
        y_axis = z_axis.cross(x_axis).normalized()
        rot = Matrix((x_axis, y_axis, z_axis)).transposed().to_4x4()
        xf = Matrix.Translation(mid) @ rot @ Matrix.Diagonal((w, h, length, 1.0))
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=xf)
        verts = set(res["verts"])
        m = self.mid(mat)
        for f in self.bm.faces:
            if all(v in verts for v in f.verts):
                f.material_index = m
                self._box_uv_face(f, uv_scale)

    def add_cylinder(self, p0, p1, r0, r1, segs, mat, uv_scale=4.0, cap=True):
        p0 = Vector(p0)
        p1 = Vector(p1)
        d = p1 - p0
        length = d.length
        if length < 1e-4:
            return
        mid = (p0 + p1) * 0.5
        z_axis = d.normalized()
        up = Vector((0, 0, 1)) if abs(z_axis.z) < 0.95 else Vector((1, 0, 0))
        x_axis = up.cross(z_axis).normalized()
        y_axis = z_axis.cross(x_axis).normalized()
        rot = Matrix((x_axis, y_axis, z_axis)).transposed().to_4x4()
        xf = Matrix.Translation(mid) @ rot
        res = bmesh.ops.create_cone(
            self.bm, cap_ends=cap, cap_tris=False, segments=segs,
            radius1=r0, radius2=r1, depth=length, matrix=xf,
        )
        verts = set(res["verts"])
        m = self.mid(mat)
        for f in self.bm.faces:
            if all(v in verts for v in f.verts):
                f.material_index = m
                self._box_uv_face(f, uv_scale)

    def add_sign_panel(self, cx, cy, cz, width, height, depth, face_dir, mat_front, mat_back):
        """
        Creates a solid signage box where ONLY the outward face (`-Y`, `+Y`, `-X`, `+X`)
        gets exact upright [0,1]x[0,1] UVs reading left-to-right to a viewer looking at it.
        """
        hw, hh, hd = width * 0.5, height * 0.5, depth * 0.5
        mf = self.mid(mat_front)
        mb = self.mid(mat_back)
        if face_dir == "-Y":
            # Viewer at -Y looking +Y: screen-left is -X, screen-right is +X
            front = [(cx - hw, cy - hd, cz - hh), (cx + hw, cy - hd, cz - hh),
                     (cx + hw, cy - hd, cz + hh), (cx - hw, cy - hd, cz + hh)]
            back = [(cx - hw, cy + hd, cz - hh), (cx + hw, cy + hd, cz - hh),
                    (cx + hw, cy + hd, cz + hh), (cx - hw, cy + hd, cz + hh)]
        elif face_dir == "+Y":
            # Viewer at +Y looking -Y: screen-left is +X, screen-right is -X
            front = [(cx + hw, cy + hd, cz - hh), (cx - hw, cy + hd, cz - hh),
                     (cx - hw, cy + hd, cz + hh), (cx + hw, cy + hd, cz + hh)]
            back = [(cx + hw, cy - hd, cz - hh), (cx - hw, cy - hd, cz - hh),
                    (cx - hw, cy - hd, cz + hh), (cx + hw, cy - hd, cz + hh)]
        elif face_dir == "-X":
            front = [(cx - hd, cy + hw, cz - hh), (cx - hd, cy - hw, cz - hh),
                     (cx - hd, cy - hw, cz + hh), (cx - hd, cy + hw, cz + hh)]
            back = [(cx + hd, cy + hw, cz - hh), (cx + hd, cy - hw, cz - hh),
                    (cx + hd, cy - hw, cz + hh), (cx + hd, cy + hw, cz + hh)]
        else:  # "+X"
            front = [(cx + hd, cy - hw, cz - hh), (cx + hd, cy + hw, cz - hh),
                     (cx + hd, cy + hw, cz + hh), (cx + hd, cy - hw, cz + hh)]
            back = [(cx - hd, cy - hw, cz - hh), (cx - hd, cy + hw, cz - hh),
                    (cx - hd, cy + hw, cz + hh), (cx - hd, cy - hw, cz + hh)]

        fv = [self.bm.verts.new(p) for p in front]
        bv = [self.bm.verts.new(p) for p in back]
        f_front = self.bm.faces.new(fv)
        f_front.material_index = mf
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        for loop, uv in zip(f_front.loops, uvs):
            loop[self.uv_layer].uv = uv
        f_back = self.bm.faces.new([bv[3], bv[2], bv[1], bv[0]])
        f_back.material_index = mb
        self._box_uv_face(f_back, 4.0)
        for i in range(4):
            j = (i + 1) % 4
            fs = self.bm.faces.new([fv[j], fv[i], bv[i], bv[j]])
            fs.material_index = mb
            self._box_uv_face(fs, 4.0)

    def add_quad_uv(self, pts, mat, uvs=((0, 0), (1, 0), (1, 1), (0, 1))):
        vs = [self.bm.verts.new(p) for p in pts]
        f = self.bm.faces.new(vs)
        f.material_index = self.mid(mat)
        for loop, uv in zip(f.loops, uvs):
            loop[self.uv_layer].uv = uv
        return f

    def add_hipped_tier(self, cx, cy, tiers, mat_tile, mat_trim, uv_scale=4.5, add_ridges=True, finials=True):
        """
        Builds a thick watertight multi-tier Javanese Joglo/Limasan roof from
        a bottom-to-top list of (half_x, half_y, z).
        Every tile slope gets horizontal-row-aligned UVs running down the slope!
        """
        mt = self.mid(mat_tile)
        mr = self.mid(mat_trim)
        rings = []
        for hx, hy, z in tiers:
            ring = [
                self.bm.verts.new((cx - hx, cy - hy, z)),
                self.bm.verts.new((cx + hx, cy - hy, z)),
                self.bm.verts.new((cx + hx, cy + hy, z)),
                self.bm.verts.new((cx - hx, cy + hy, z)),
            ]
            rings.append(ring)

        # Soffit bottom cap slightly thicker skirt so underside never disappears
        hx0, hy0, z0 = tiers[0]
        skirt_h = 0.42
        bot = [
            self.bm.verts.new((cx - hx0, cy - hy0, z0 - skirt_h)),
            self.bm.verts.new((cx + hx0, cy - hy0, z0 - skirt_h)),
            self.bm.verts.new((cx + hx0, cy + hy0, z0 - skirt_h)),
            self.bm.verts.new((cx - hx0, cy + hy0, z0 - skirt_h)),
        ]
        f_bot = self.bm.faces.new([bot[3], bot[2], bot[1], bot[0]])
        f_bot.material_index = mr
        self._box_uv_face(f_bot, 4.0)
        for i in range(4):
            j = (i + 1) % 4
            fs = self.bm.faces.new([bot[i], bot[j], rings[0][j], rings[0][i]])
            fs.material_index = mr
            self._box_uv_face(fs, 4.0)

        # Sloped roof tile bands with exact slope-aligned UVs
        slope_v = 0.0
        for t in range(len(tiers) - 1):
            r0, r1 = rings[t], rings[t + 1]
            # Approximate slope distance along front face for UV V continuity
            dy = abs(tiers[t][1] - tiers[t + 1][1])
            dz = abs(tiers[t + 1][2] - tiers[t][2])
            step_len = math.hypot(dy, dz)
            v0 = slope_v / uv_scale
            v1 = (slope_v + step_len) / uv_scale
            slope_v += step_len

            for i in range(4):
                j = (i + 1) % 4
                f = self.bm.faces.new([r0[i], r0[j], r1[j], r1[i]])
                f.material_index = mt
                # Align U along horizontal eave edge in meters
                p0, p1 = r0[i].co, r0[j].co
                p2, p3 = r1[j].co, r1[i].co
                if i in (0, 2):  # X-aligned slopes
                    u0, u1 = (p0.x - cx) / uv_scale, (p1.x - cx) / uv_scale
                    u2, u3 = (p2.x - cx) / uv_scale, (p3.x - cx) / uv_scale
                else:  # Y-aligned slopes
                    u0, u1 = (p0.y - cy) / uv_scale, (p1.y - cy) / uv_scale
                    u2, u3 = (p2.y - cy) / uv_scale, (p3.y - cy) / uv_scale
                for loop, uv in zip(f.loops, [(u0, v0), (u1, v0), (u2, v1), (u3, v1)]):
                    loop[self.uv_layer].uv = uv

        # Top flat cap
        f_top = self.bm.faces.new(rings[-1])
        f_top.material_index = mr
        self._box_uv_face(f_top, 3.0)

        # Diagonal hip ridge caps & main horizontal ridge crest
        if add_ridges:
            for t in range(len(tiers) - 1):
                r0, r1 = rings[t], rings[t + 1]
                for i in range(4):
                    self.add_oriented_beam(r0[i].co, r1[i].co, 0.36, 0.34, mat_trim, uv_scale=3.0)
            # Main ridge crest along X
            hxt, hyt, zt = tiers[-1]
            self.add_box(cx, cy, zt + 0.24, max(0.7, hxt * 2.0 + 0.45), max(0.46, hyt * 2.0 + 0.3), 0.56, mat_trim, uv_scale=3.0)

            if finials and hxt > 0.6:
                for sx in (-1.0, 1.0):
                    fx = cx + sx * (hxt + 0.15)
                    # Curled Javanese ridge horn: sweeps outward, then hooks back over the ridge
                    pts = [(0.0, 0.35), (0.42, 0.62), (0.66, 1.05), (0.62, 1.52), (0.30, 1.80), (0.02, 1.70)]
                    rad = [0.27, 0.25, 0.21, 0.16, 0.11, 0.05]
                    for k in range(len(pts) - 1):
                        (ax, az), (bx, bz) = pts[k], pts[k + 1]
                        self.add_cylinder((fx + sx * ax, cy, zt + az), (fx + sx * bx, cy, zt + bz), rad[k], rad[k + 1], 8, mat_trim)
                # Small crest in the middle of the ridge
                self.add_cylinder((cx, cy, zt + 0.45), (cx, cy, zt + 1.45), 0.42, 0.06, 8, mat_trim)

    def add_garbarata(self, gx, gy_wall, airside_sign, mats, rot_ang=0.0, length=23.5):
        """
        Adds a rich multi-part Juanda garbarata jet bridge rooted at (gx, gy_wall).
        `airside_sign`: -1 for T1 (projects toward -Y), +1 for T2 (projects toward +Y).
        """
        s = airside_sign
        # 1. Fixed concrete rotunda pier grounded at Z=0
        rot_y = gy_wall + s * 3.8
        self.add_cylinder((gx, rot_y, 0.0), (gx, rot_y, 4.7), 1.45, 1.45, 14, mats["concrete_cream"], uv_scale=4.0)
        self.add_cylinder((gx, rot_y, 4.7), (gx, rot_y, 8.75), 2.35, 2.35, 16, mats["steel_white"], uv_scale=4.0)
        self.add_cylinder((gx, rot_y, 8.75), (gx, rot_y, 9.15), 2.52, 2.52, 16, mats["concrete_trim"], uv_scale=4.0)
        # Fixed connector box from wall into rotunda
        self.add_box(gx, gy_wall + s * 2.1, 6.6, 3.1, 4.8, 3.4, mats["steel_white"], uv_scale=4.0)
        # Dark glass ring band on rotunda
        self.add_cylinder((gx, rot_y, 5.7), (gx, rot_y, 7.6), 2.40, 2.40, 16, mats["t1_glass"], uv_scale=5.0)

        # 2. Angled exterior steel access staircase beside rotunda reaching Z=0 via grounded pad
        sx = gx + 3.05
        st_y0 = rot_y + s * 0.2
        st_y1 = rot_y + s * 7.8
        self.add_box(sx, st_y1, 0.08, 1.45, 0.90, 0.16, mats["concrete_trim"])
        self.add_oriented_beam((sx - 0.55, st_y0, 5.1), (sx - 0.55, st_y1, 0.16), 0.16, 0.22, mats["steel_white"])
        self.add_oriented_beam((sx + 0.55, st_y0, 5.1), (sx + 0.55, st_y1, 0.16), 0.16, 0.22, mats["steel_white"])
        self.add_oriented_beam((sx - 0.55, st_y0, 6.0), (sx - 0.55, st_y1, 1.05), 0.08, 0.08, mats["steel_dark"])
        self.add_oriented_beam((sx + 0.55, st_y0, 6.0), (sx + 0.55, st_y1, 1.05), 0.08, 0.08, mats["steel_dark"])
        # Stair treads + landing at rotunda
        self.add_box(sx - 0.5, st_y0, 5.1, 2.1, 1.8, 0.22, mats["steel_white"])
        steps = 11
        for k in range(steps):
            t = (k + 0.5) / steps
            ty = st_y0 + (st_y1 - st_y0) * t
            tz = 5.0 * (1.0 - t) + 0.12
            self.add_box(sx, ty, tz, 1.05, 0.42, 0.10, mats["steel_dark"])
        # Vertical grounding strut
        self.add_box(sx, st_y0, 2.5, 0.35, 0.35, 5.0, mats["steel_dark"])

        # 3. 3 stepped telescoping bridge tunnel sections along rotated vector
        dir_vec = Vector((math.sin(rot_ang), s * math.cos(rot_ang), 0.0))
        right_vec = Vector((dir_vec.y, -dir_vec.x, 0.0))
        start = Vector((gx, rot_y, 6.35)) + dir_vec * 2.0
        sec_lens = [length * 0.36, length * 0.35, length * 0.29]
        sec_w = [2.45, 2.75, 3.05]
        sec_h = [2.95, 3.15, 3.35]
        cur_d = 0.0
        for idx, (sl, sw, sh) in enumerate(zip(sec_lens, sec_w, sec_h)):
            p0 = start + dir_vec * cur_d + Vector((0, 0, -0.35 * idx))
            p1 = start + dir_vec * (cur_d + sl + 0.4) + Vector((0, 0, -0.35 * idx))
            self.add_oriented_beam(p0, p1, sw, sh, mats["steel_white"], uv_scale=4.0)
            # Subtle dark seam collar ring at overlap
            pc = p0 + dir_vec * 0.2
            self.add_oriented_beam(pc, pc + dir_vec * 0.28, sw + 0.16, sh + 0.16, mats["steel_dark"])
            # Ad banner on middle section outward sides (exact nod to 02_Airport_ext.jpg!)
            if idx == 1:
                ad_mid = (p0 + p1) * 0.5
                for side in (-1.0, 1.0):
                    # Build quad strictly parallel to tunnel side facing outward
                    off = right_vec * (side * (sw * 0.5 + 0.05))
                    hp0 = ad_mid - dir_vec * (sl * 0.36) + off + Vector((0, 0, -0.78))
                    hp1 = ad_mid + dir_vec * (sl * 0.36) + off + Vector((0, 0, -0.78))
                    hp2 = hp1 + Vector((0, 0, 1.56))
                    hp3 = hp0 + Vector((0, 0, 1.56))
                    if side > 0:
                        self.add_quad_uv([hp0, hp1, hp2, hp3], mats["t1_garbarata_ad"])
                    else:
                        self.add_quad_uv([hp1, hp0, hp3, hp2], mats["t1_garbarata_ad"])
            cur_d += sl

        # 4. Wheel bogie support legs grounded strictly at Z=0
        bogie_p = start + dir_vec * (length * 0.72)
        bogie_top_z = 6.35 - 0.70 - 1.55
        self.add_box(bogie_p.x, bogie_p.y, bogie_top_z, 2.3, 0.9, 0.45, mats["steel_dark"])
        for side in (-1.0, 1.0):
            lp = bogie_p + right_vec * (side * 0.78)
            self.add_cylinder((lp.x, lp.y, 0.52), (lp.x, lp.y, bogie_top_z), 0.16, 0.18, 10, mats["steel_white"])
            # Horizontal axle + dual rubber tires resting at Z=0.000
            wp_in = bogie_p + right_vec * (side * 1.15)
            wp_out = bogie_p + right_vec * (side * 1.55)
            self.add_cylinder((wp_in.x, wp_in.y, 0.52), (wp_out.x, wp_out.y, 0.52), 0.52, 0.52, 16, mats["rubber_black"])
            self.add_cylinder((wp_in.x - right_vec.x * 0.02, wp_in.y - right_vec.y * 0.02, 0.52),
                              (wp_out.x + right_vec.x * 0.02, wp_out.y + right_vec.y * 0.02, 0.52),
                              0.26, 0.26, 12, mats["yellow_safety"])

        # 5. Aircraft docking cab + black rubber accordion hood + rooftop AC
        tip = start + dir_vec * (length + 0.6) + Vector((0, 0, -0.70))
        cab_end = tip + dir_vec * 2.35
        self.add_oriented_beam(tip - dir_vec * 0.3, cab_end, 3.25, 3.45, mats["steel_white"])
        # Rubber accordion docking hood
        hood_end = cab_end + dir_vec * 1.15
        self.add_oriented_beam(cab_end, hood_end, 3.35, 3.55, mats["rubber_black"])
        # Rooftop AC unit
        ac = tip + dir_vec * 1.0 + Vector((0, 0, 2.05))
        self.add_oriented_beam(ac - dir_vec * 0.55, ac + dir_vec * 0.55, 1.35, 0.72, mats["concrete_trim"])

    def finalize(self, origin=(0.0, 0.0, 0.0), smooth_angle_deg: float = 0.0):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        mesh = bpy.data.meshes.new(self.name)
        for m in self.mats:
            mesh.materials.append(m)
        self.bm.to_mesh(mesh)
        self.bm.free()

        if smooth_angle_deg > 0.0:
            cos_thresh = math.cos(math.radians(smooth_angle_deg))
            mesh.polygons.foreach_set("use_smooth", [False] * len(mesh.polygons))
            for poly in mesh.polygons:
                # Smooth cylindrical/curved surfaces by material or general angle
                if poly.area < 40.0:
                    poly.use_smooth = True

        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.location = Vector(origin)
        return obj


def enforce_grounding(objs, target_z: float = 0.0):
    min_z = min(
        min((obj.matrix_world @ Vector(corner)).z for corner in obj.bound_box)
        for obj in objs
    )
    if abs(min_z - target_z) > 1e-4:
        shift = target_z - min_z
        for obj in objs:
            obj.location.z += shift


# =============================================================================
# ASSET 1: TERMINAL 1 (terminal1_juanda.glb)
# Airside faces -Y in Blender -> +Z in glTF Y-up, Width ~320 m
# =============================================================================

def build_terminal1(mats: dict):
    created = []

    # 1. T1_Concourse_Body
    b = MeshBuilder("T1_Concourse_Body")
    # Recessed ground-level core (leaves sheltered apron colonnade bays under Y=-18..-13.5)
    b.add_box_bounds(-159.5, 159.5, -13.2, 21.8, 0.0, 5.4, mats["concrete_cream"], uv_scale=8.0)
    # Apron service bay dark doorway recesses
    for dx in range(-146, 150, 20):
        b.add_box_bounds(dx - 2.6, dx + 2.6, -13.55, -13.1, 0.0, 3.6, mats["steel_dark"], uv_scale=4.0)
    # Structural cream colonnade columns along airside front overhang
    for cx in range(-158, 160, 10):
        b.add_box_bounds(cx - 0.58, cx + 0.58, -17.65, -16.45, 0.0, 5.3, mats["concrete_cream"], uv_scale=5.0)
    # Continuous concrete base curb
    b.add_box_bounds(-160.2, 160.2, -18.2, 22.0, 0.0, 0.35, mats["concrete_trim"], uv_scale=6.0)
    # Lower horizontal airside fascia spandrel (Z=5.0..6.25)
    b.add_box_bounds(-160.0, 160.0, -18.2, 22.0, 5.05, 6.25, mats["concrete_cream"], uv_scale=8.0)
    b.add_box_bounds(-160.3, 160.3, -18.55, -17.8, 5.95, 6.28, mats["concrete_trim"], uv_scale=6.0)
    # Recessed backing core behind ribbon observation windows (airside chevron interior hint ONLY — cream on landside!)
    b.add_box_bounds(-158.8, 158.8, -14.8, 18.2, 6.25, 9.85, mats["chevron"], uv_scale=12.0)
    b.add_box_bounds(-159.5, 159.5, 18.2, 21.85, 5.05, 9.85, mats["concrete_cream"], uv_scale=8.0)
    # Solid overhanging upper roof slab & prominent modernist cream parapet (Z=9.85..12.6)
    b.add_box_bounds(-160.4, 160.4, -19.25, 22.2, 9.85, 12.55, mats["concrete_cream"], uv_scale=8.0)
    # Crisp shadow drip ledge & dark roof coping
    b.add_box_bounds(-160.6, 160.6, -19.55, -18.85, 12.25, 12.78, mats["concrete_trim"], uv_scale=6.0)
    b.add_box_bounds(-160.6, 160.6, -19.45, 22.3, 12.55, 12.82, mats["concrete_dark"], uv_scale=8.0)
    # Vertical structural pilasters dividing concourse facade every 20 m
    for px in range(-158, 162, 20):
        b.add_box_bounds(px - 0.55, px + 0.55, -19.35, -16.9, 5.05, 12.6, mats["concrete_trim"], uv_scale=5.0)
    # Raised central clerestory penthouse wall beneath the giant Joglo roof (sign mounts clearly at Z=13.5..16.1!)
    b.add_box_bounds(-54.0, 54.0, -12.6, 19.5, 12.6, 16.9, mats["concrete_cream"], uv_scale=8.0)
    b.add_box_bounds(-54.4, 54.4, -12.85, 19.75, 16.55, 17.05, mats["concrete_trim"], uv_scale=6.0)
    # Flanking pavilion roof plinth bases beneath the 4 Limasan roofs
    for lx in (-124.0, -72.0, 72.0, 124.0):
        b.add_box_bounds(lx - 15.0, lx + 15.0, -9.2, 17.2, 12.6, 14.55, mats["concrete_cream"], uv_scale=6.0)
    # Sculpted landside concrete portal frames facing +Y (matching 04_DropOff.jpg!)
    for px in range(-112, 120, 16):
        b.add_box_bounds(px - 1.15, px + 1.15, 21.8, 24.4, 0.0, 9.6, mats["concrete_cream"], uv_scale=5.0)
        b.add_box_bounds(px - 1.15, px + 1.15, 22.8, 24.6, 8.2, 9.6, mats["concrete_trim"], uv_scale=5.0)
        # Angled bevel portal haunch braces
        b.add_oriented_beam((px + 1.1, 23.4, 6.2), (px + 3.2, 23.4, 8.5), 1.4, 1.5, mats["concrete_cream"])
        b.add_oriented_beam((px - 1.1, 23.4, 6.2), (px - 3.2, 23.4, 8.5), 1.4, 1.5, mats["concrete_cream"])
    # Rooftop tropical planter greenery strip right behind airside parapet (exact match to 02_Airport_ext.jpg!)
    b.add_box_bounds(-56.0, 56.0, -17.9, -15.6, 12.75, 13.08, mats["concrete_trim"], uv_scale=5.0)
    for gx in range(-54, 55, 4):
        mat_f = mats["foliage_dark"] if (gx // 4) % 2 == 0 else mats["foliage_light"]
        b.add_box(gx, -16.8 + ((gx * 7) % 3) * 0.18, 13.18, 3.6, 1.55, 0.58 + (abs(gx * 3) % 3) * 0.12, mat_f, uv_scale=3.0)
    # Subtle rooftop AC penthouses & antenna masts
    for ax in (-146, -98, -56, 56, 98, 146):
        b.add_box(ax, 12.0, 13.5, 4.2, 3.2, 1.8, mats["concrete_trim"], uv_scale=4.0)
        b.add_cylinder((ax + 1.6, 12.0, 14.4), (ax + 1.6, 12.0, 19.0), 0.08, 0.03, 6, mats["steel_galv"])
    created.append(b.finalize())

    # 2. T1_Joglo_Roof (Hero central Javanese Joglo terracotta pyramid roof!)
    joglo = MeshBuilder("T1_Joglo_Roof")
    # Tiers bottom->top: flared wide skirt -> gentle concave sweep -> steep iconic brunjung crown -> ridge
    joglo_tiers = [
        # Proportions measured on references/photos_v2/02_Airport_ext.jpg: ridge ~12% of the eave
        # width, sharp break at ~30% width, total height ~27-31% of the eave width.
        (38.5, 20.2, 16.95),
        (35.0, 18.4, 17.75),
        (23.0, 12.7, 21.35),
        (11.8, 7.2, 25.10),
        (9.3, 4.9, 28.60),
        (7.3, 3.0, 32.00),
        (5.8, 1.5, 35.20),
        (4.9, 0.5, 37.60),
    ]
    joglo.add_hipped_tier(0.0, 3.5, joglo_tiers, mats["terracotta"], mats["ridge_dark"], uv_scale=4.2, add_ridges=True, finials=True)
    created.append(joglo.finalize())

    # 3. T1_Limasan_Roofs (4 symmetrical flanking mini-Joglo/Limasan pavilions + rear wing bands)
    lim = MeshBuilder("T1_Limasan_Roofs")
    for lx in (-124.0, -72.0, 72.0, 124.0):
        ltiers = [
            (17.2, 14.8, 14.55),
            (15.2, 13.0, 15.15),
            (8.3, 7.2, 18.10),
            (6.7, 4.4, 20.50),
            (5.5, 2.1, 22.70),
            (4.8, 0.45, 24.30),
        ]
        lim.add_hipped_tier(lx, 4.0, ltiers, mats["terracotta"], mats["ridge_dark"], uv_scale=4.0, add_ridges=True, finials=True)
    # Smaller stepped roofs between and beyond the pavilions, set back so the roofline overlaps in layers
    for lx, cy, k in ((-148.0, 7.0, 1.0), (-98.0, 9.0, 1.12), (98.0, 9.0, 1.12), (148.0, 7.0, 1.0)):
        lim.add_box_bounds(lx - 9.0, lx + 9.0, cy - 7.5, cy + 7.5, 12.6, 14.4, mats["concrete_cream"], uv_scale=6.0)
        stiers = [(11.0 * k, 9.2, 14.3), (5.6 * k, 4.8, 16.7), (4.2 * k, 2.4, 18.8), (3.3 * k, 0.45, 20.6 * (1.0 + (k - 1.0) * 0.4))]
        lim.add_hipped_tier(lx, cy, stiers, mats["terracotta"], mats["ridge_dark"], uv_scale=4.0, add_ridges=True, finials=True)
    # Continuous low terracotta connecting wing roofs peeking behind the concourse fascia (02_Airport_ext.jpg)
    for wx in (-98.0, 98.0):
        wt = [(58.0, 8.8, 12.82), (55.5, 5.2, 14.65), (53.0, 0.45, 15.85)]
        lim.add_hipped_tier(wx, -1.8, wt, mats["terracotta"], mats["ridge_dark"], uv_scale=4.4, add_ridges=False, finials=False)
    created.append(lim.finalize())

    # 4. T1_Windows (Continuous recessed dark ribbon observation glass + 3D mullions + landside glass)
    win = MeshBuilder("T1_Windows")
    # Airside continuous ribbon glass (-Y)
    for sx0 in range(-158, 158, 32):
        sx1 = min(158, sx0 + 32)
        win.add_quad_uv(
            [(sx0, -16.85, 6.25), (sx1, -16.85, 6.25), (sx1, -16.85, 9.85), (sx0, -16.85, 9.85)],
            mats["t1_glass"], uvs=((0, 0), ((sx1 - sx0) / 14.0, 0), ((sx1 - sx0) / 14.0, 1), (0, 1))
        )
    # 3D dark mullions & horizontal transom bar along airside ribbon glass
    for mx in range(-158, 160, 4):
        win.add_box_bounds(mx - 0.08, mx + 0.08, -17.05, -16.80, 6.25, 9.85, mats["steel_dark"], uv_scale=4.0)
    win.add_box_bounds(-158.0, 158.0, -17.08, -16.80, 8.45, 8.62, mats["steel_dark"], uv_scale=4.0)
    # Side-end glazed wraps
    for ex, norm_s in ((-159.55, -1), (159.55, 1)):
        if norm_s < 0:
            pts = [(ex, 18.0, 6.25), (ex, -14.8, 6.25), (ex, -14.8, 9.85), (ex, 18.0, 9.85)]
        else:
            pts = [(ex, -14.8, 6.25), (ex, 18.0, 6.25), (ex, 18.0, 9.85), (ex, -14.8, 9.85)]
        win.add_quad_uv(pts, mats["t1_glass"], uvs=((0, 0), (2.4, 0), (2.4, 1), (0, 1)))
    # Flanking clerestory dark window strips left/right of central signage + landside & sides
    for cx0, cx1 in ((-52.5, -37.2), (37.2, 52.5)):
        win.add_quad_uv(
            [(cx0, -12.68, 13.7), (cx1, -12.68, 13.7), (cx1, -12.68, 15.9), (cx0, -12.68, 15.9)],
            mats["t1_glass"], uvs=((0, 0), (1.4, 0), (1.4, 1), (0, 1))
        )
    # Landside (+Y) and side (+/-X) clerestory glass wrapping the Joglo penthouse cleanly
    win.add_quad_uv([(52.0, 19.58, 13.7), (-52.0, 19.58, 13.7), (-52.0, 19.58, 15.9), (52.0, 19.58, 15.9)],
                    mats["t1_glass"], uvs=((0, 0), (7.5, 0), (7.5, 1), (0, 1)))
    win.add_quad_uv([(-54.08, 18.0, 13.7), (-54.08, -11.0, 13.7), (-54.08, -11.0, 15.9), (-54.08, 18.0, 15.9)],
                    mats["t1_glass"], uvs=((0, 0), (2.4, 0), (2.4, 1), (0, 1)))
    win.add_quad_uv([(54.08, -11.0, 13.7), (54.08, 18.0, 13.7), (54.08, 18.0, 15.9), (54.08, -11.0, 15.9)],
                    mats["t1_glass"], uvs=((0, 0), (2.4, 0), (2.4, 1), (0, 1)))
    # Landside departure facade glazing (+Y)
    for lx0 in range(-152, 152, 16):
        win.add_quad_uv(
            [(lx0 + 14.4, 21.88, 0.2), (lx0 + 1.6, 21.88, 0.2), (lx0 + 1.6, 21.88, 8.6), (lx0 + 14.4, 21.88, 8.6)],
            mats["t1_glass"], uvs=((0, 0), (1.0, 0), (1.0, 1.5), (0, 1.5))
        )
    created.append(win.finalize())

    # 5. T1_Signage (Exact readable "BANDAR UDARA INTERNASIONAL JUANDA" red fascia sign facing -Y)
    sig = MeshBuilder("T1_Signage")
    sig.add_sign_panel(
        cx=0.0, cy=-12.82, cz=14.85,
        width=74.0, height=3.15, depth=0.38,
        face_dir="-Y", mat_front=mats["t1_signage"], mat_back=mats["concrete_trim"]
    )
    created.append(sig.finalize())

    # 6. T1_DropOff_Canopy (Modern curved amber-louvered steel-rib drop-off canopy on +Y landside, 04_DropOff.jpg!)
    can = MeshBuilder("T1_DropOff_Canopy")
    nx_segs = 29
    x_min, x_max = -116.0, 116.0
    xs = [x_min + (x_max - x_min) * i / (nx_segs - 1) for i in range(nx_segs)]
    prof_pts = [
        (22.2, 8.35),
        (26.5, 9.25),
        (31.2, 10.15),
        (36.0, 10.90),
        (39.8, 11.45),
    ]
    thick = 0.56
    # Build solid ribbed curved gull-wing shell (subtle longitudinal wave along X!)
    top_grid = []
    bot_grid = []
    for x in xs:
        wave = 0.35 * math.sin(x * 0.045)
        t_row, b_row = [], []
        for y, z in prof_pts:
            t_row.append(can.bm.verts.new((x, y, z + wave + thick)))
            b_row.append(can.bm.verts.new((x, y, z + wave)))
        top_grid.append(t_row)
        bot_grid.append(b_row)
    m_silv = can.mid(mats["steel_white"])
    m_dark = can.mid(mats["steel_dark"])
    for ix in range(nx_segs - 1):
        for iy in range(len(prof_pts) - 1):
            ft = can.bm.faces.new([top_grid[ix][iy], top_grid[ix + 1][iy], top_grid[ix + 1][iy + 1], top_grid[ix][iy + 1]])
            ft.material_index = m_silv
            can._box_uv_face(ft, 6.0)
            fb = can.bm.faces.new([bot_grid[ix][iy + 1], bot_grid[ix + 1][iy + 1], bot_grid[ix + 1][iy], bot_grid[ix][iy]])
            fb.material_index = m_silv
            can._box_uv_face(fb, 6.0)
        # Front & back fascia thickness edges
        ff = can.bm.faces.new([bot_grid[ix][-1], bot_grid[ix + 1][-1], top_grid[ix + 1][-1], top_grid[ix][-1]])
        ff.material_index = m_dark
        can._box_uv_face(ff, 4.0)
        fr = can.bm.faces.new([top_grid[ix][0], top_grid[ix + 1][0], bot_grid[ix + 1][0], bot_grid[ix][0]])
        fr.material_index = m_dark
        can._box_uv_face(fr, 4.0)
    # Left & right end caps
    for ix, flip in ((0, False), (nx_segs - 1, True)):
        for iy in range(len(prof_pts) - 1):
            vs = [bot_grid[ix][iy], top_grid[ix][iy], top_grid[ix][iy + 1], bot_grid[ix][iy + 1]]
            fe = can.bm.faces.new(vs if not flip else list(reversed(vs)))
            fe.material_index = m_dark
            can._box_uv_face(fe, 4.0)

    # Repeating glowing amber backlit louver ribs underneath + Y-branching steel piers!
    for rx in range(-112, 116, 8):
        wave = 0.35 * math.sin(rx * 0.045)
        for iy in range(len(prof_pts) - 1):
            y0, z0 = prof_pts[iy]
            y1, z1 = prof_pts[iy + 1]
            # Steel structural rib beam
            can.add_oriented_beam((rx, y0, z0 + wave - 0.16), (rx, y1, z1 + wave - 0.16), 0.28, 0.34, mats["steel_galv"])
        # Warm glowing amber curved skylight louver slot (signature look from 04_DropOff.jpg!)
        can.add_oriented_beam((rx, 28.0, 9.5 + wave - 0.22), (rx, 35.4, 10.75 + wave - 0.22), 0.92, 0.14, mats["amber_louver"])

    # Grounded concrete curb island + Y-branching sculpted tubular steel support columns
    can.add_box_bounds(-115.0, 115.0, 35.0, 37.2, 0.0, 0.28, mats["concrete_trim"], uv_scale=6.0)
    for cx in range(-112, 116, 16):
        wave = 0.35 * math.sin(cx * 0.045)
        can.add_cylinder((cx, 36.0, 0.25), (cx, 36.0, 1.05), 0.52, 0.44, 12, mats["concrete_cream"])
        can.add_cylinder((cx, 36.0, 1.0), (cx, 36.0, 6.2), 0.30, 0.26, 12, mats["steel_galv"])
        # Y-branch forks reaching up to canopy ribs
        can.add_oriented_beam((cx, 36.0, 6.0), (cx, 32.0, 10.25 + wave), 0.24, 0.24, mats["steel_galv"])
        can.add_oriented_beam((cx, 36.0, 6.0), (cx, 38.8, 11.25 + wave), 0.24, 0.24, mats["steel_galv"])
        can.add_oriented_beam((cx, 36.0, 6.0), (cx - 2.6, 36.0, 10.8 + wave), 0.20, 0.20, mats["steel_galv"])
        can.add_oriented_beam((cx, 36.0, 6.0), (cx + 2.6, 36.0, 10.8 + wave), 0.20, 0.20, mats["steel_galv"])

    # Suspended charcoal/yellow Departure Gate overhead gantries (04_DropOff.jpg!)
    for gx in (-36.0, 0.0, 36.0):
        wave = 0.35 * math.sin(gx * 0.045)
        can.add_sign_panel(gx, 30.8, 6.95, 7.6, 1.75, 0.24, "+Y", mats["t1_dropoff_sign"], mats["t1_dropoff_sign"])
        # Drop rods up to canopy
        can.add_cylinder((gx - 2.6, 30.8, 7.82), (gx - 2.6, 30.8, 10.1 + wave), 0.07, 0.07, 6, mats["steel_dark"])
        can.add_cylinder((gx + 2.6, 30.8, 7.82), (gx + 2.6, 30.8, 10.1 + wave), 0.07, 0.07, 6, mats["steel_dark"])
    created.append(can.finalize())

    # 7. T1_Garbarata (9 detailed jet bridges along -Y airside, clear central sightline to sign!)
    garb = MeshBuilder("T1_Garbarata")
    gate_specs = [
        (-136.0, -0.18, 22.5),
        (-106.0, -0.14, 24.0),
        (-76.0,  -0.12, 23.0),
        (-46.0,  -0.18, 24.5),
        (-18.0,  -0.26, 22.0),
        (44.0,    0.16, 24.0),
        (74.0,    0.14, 23.0),
        (104.0,   0.18, 24.5),
        (134.0,   0.15, 22.5),
    ]
    for gx, ang, ln in gate_specs:
        garb.add_garbarata(gx, -17.6, airside_sign=-1.0, mats=mats, rot_ang=ang, length=ln)
    created.append(garb.finalize())

    enforce_grounding(created, 0.0)
    return created


# =============================================================================
# ASSET 2: TERMINAL 2 (terminal2_juanda.glb)
# Airside faces +Y in Blender -> -Z in glTF Y-up, Width ~240 m
# =============================================================================

def build_vault_hall(b: MeshBuilder, cx, width, y0, y1, z_eave, z_crown, n_arc, n_ribs, mats, skylight_spine=False):
    hw = width * 0.5
    thick = 0.62
    top_rings = []
    bot_rings = []
    for iy, y in enumerate((y0, y1)):
        t_row, b_row = [], []
        for ia in range(n_arc + 1):
            t = ia / n_arc
            ang = math.pi * (1.0 - t)
            x = cx - hw * math.cos(ang)
            z = z_eave + (z_crown - z_eave) * (math.sin(ang) ** 0.85)
            t_row.append(b.bm.verts.new((x, y, z + thick)))
            b_row.append(b.bm.verts.new((x, y, z)))
        top_rings.append(t_row)
        bot_rings.append(b_row)

    m_roof = b.mid(mats["t2_roof_silver"])
    m_rib = b.mid(mats["t2_rib_dark"])
    m_under = b.mid(mats["steel_white"])
    arc_len = 0.0
    for ia in range(n_arc):
        p0, p1 = top_rings[0][ia].co, top_rings[0][ia + 1].co
        seg_l = (p1 - p0).length
        u0, u1 = arc_len / 5.5, (arc_len + seg_l) / 5.5
        arc_len += seg_l
        v_len = abs(y1 - y0) / 8.0
        # Top silver standing-seam surface
        ft = b.bm.faces.new([top_rings[0][ia], top_rings[0][ia + 1], top_rings[1][ia + 1], top_rings[1][ia]])
        ft.material_index = m_roof
        for loop, uv in zip(ft.loops, [(u0, 0.0), (u1, 0.0), (u1, v_len), (u0, v_len)]):
            loop[b.uv_layer].uv = uv
        # Solid white soffit underside
        fb = b.bm.faces.new([bot_rings[1][ia], bot_rings[1][ia + 1], bot_rings[0][ia + 1], bot_rings[0][ia]])
        fb.material_index = m_under
        b._box_uv_face(fb, 6.0)
        # Front/back dark fascia edge thickness
        f0 = b.bm.faces.new([bot_rings[0][ia], bot_rings[0][ia + 1], top_rings[0][ia + 1], top_rings[0][ia]])
        f0.material_index = m_rib
        b._box_uv_face(f0, 4.0)
        f1 = b.bm.faces.new([top_rings[1][ia], top_rings[1][ia + 1], bot_rings[1][ia + 1], bot_rings[1][ia]])
        f1.material_index = m_rib
        b._box_uv_face(f1, 4.0)
    # Left & right eave edge closures
    for ia, flip in ((0, True), (n_arc, False)):
        vs = [bot_rings[0][ia], top_rings[0][ia], top_rings[1][ia], bot_rings[1][ia]]
        fe = b.bm.faces.new(vs if not flip else list(reversed(vs)))
        fe.material_index = m_rib
        b._box_uv_face(fe, 4.0)

    # Raised dark standing-seam structural arch ribs along Y
    for ir in range(n_ribs):
        ry = y0 + (y1 - y0) * ir / max(1, n_ribs - 1)
        for ia in range(n_arc):
            t0, t1 = ia / n_arc, (ia + 1) / n_arc
            a0, a1 = math.pi * (1.0 - t0), math.pi * (1.0 - t1)
            p0 = (cx - hw * math.cos(a0), ry, z_eave + (z_crown - z_eave) * (math.sin(a0) ** 0.85) + thick + 0.14)
            p1 = (cx - hw * math.cos(a1), ry, z_eave + (z_crown - z_eave) * (math.sin(a1) ** 0.85) + thick + 0.14)
            b.add_oriented_beam(p0, p1, 0.42, 0.36, mats["t2_rib_dark"])

    # Raised skylight clerestory spine on hero center hall (matching Zone B satellite!)
    if skylight_spine:
        b.add_box_bounds(cx - 2.6, cx + 2.6, y0 + 2.0, y1 - 2.0, z_crown + 0.15, z_crown + 1.35, mats["t2_rib_dark"], uv_scale=4.0)
        b.add_box_bounds(cx - 2.1, cx + 2.1, y0 + 2.6, y1 - 2.6, z_crown + 1.25, z_crown + 1.55, mats["t2_glass"], uv_scale=6.0)


def build_terminal2(mats: dict):
    created = []

    # 1. T2_Vaulted_Roofs (3 large parallel pale-silver ribbed curved steel halls + eastern curved wing pods)
    roof = MeshBuilder("T2_Vaulted_Roofs")
    # Hall 1 (West), Hall 2 (Center Hero), Hall 3 (East Main)
    build_vault_hall(roof, cx=-97.0, width=42.0, y0=-34.0, y1=26.0, z_eave=12.4, z_crown=18.8, n_arc=16, n_ribs=10, mats=mats)
    build_vault_hall(roof, cx=-47.0, width=50.0, y0=-36.0, y1=30.0, z_eave=12.8, z_crown=21.9, n_arc=18, n_ribs=12, mats=mats, skylight_spine=True)
    build_vault_hall(roof, cx=4.0,    width=42.0, y0=-34.0, y1=26.0, z_eave=12.4, z_crown=18.8, n_arc=16, n_ribs=10, mats=mats)
    # Connecting sleek horizontal gutter fascia between halls
    roof.add_box_bounds(-76.5, -71.5, -32.0, 24.0, 11.9, 13.0, mats["t2_rib_dark"], uv_scale=5.0)
    roof.add_box_bounds(-22.5, -16.5, -32.0, 24.0, 11.9, 13.0, mats["t2_rib_dark"], uv_scale=5.0)
    # Eastern concourse wing connecting deck (X: +24..+120)
    build_vault_hall(roof, cx=72.0, width=96.0, y0=-8.0, y1=22.0, z_eave=10.8, z_crown=12.6, n_arc=12, n_ribs=14, mats=mats)
    # 3 raised square/vaulted pale-silver pavilion pods on eastern wing (exact match to Zone B!)
    for px in (46.0, 76.0, 106.0):
        build_vault_hall(roof, cx=px, width=20.0, y0=-2.0, y1=24.0, z_eave=12.2, z_crown=15.6, n_arc=10, n_ribs=6, mats=mats)
    created.append(roof.finalize())

    # 2. T2_Concourse_Body (Structural slabs, V-columns, teak interior columns, sleek fascia sign)
    body = MeshBuilder("T2_Concourse_Body")
    # Ground base slab plinth
    body.add_box_bounds(-118.0, 25.0, -33.0, 25.0, 0.0, 0.35, mats["concrete_trim"], uv_scale=6.0)
    body.add_box_bounds(24.0, 120.0, -7.0, 22.0, 0.0, 0.35, mats["concrete_trim"], uv_scale=6.0)
    # Upper departure floor slab visible inside curtain wall
    body.add_box_bounds(-116.0, 24.0, -30.5, 21.5, 5.2, 6.0, mats["concrete_cream"], uv_scale=8.0)
    body.add_box_bounds(24.0, 118.0, -5.0, 19.5, 5.2, 6.0, mats["concrete_cream"], uv_scale=8.0)
    # Recessed interior core wall (warm-toned cream + shadow depth)
    body.add_box_bounds(-112.0, 20.0, -25.0, 16.0, 0.35, 12.1, mats["concrete_cream"], uv_scale=8.0)
    body.add_box_bounds(20.0, 114.0, -3.5, 14.0, 0.35, 10.6, mats["concrete_cream"], uv_scale=8.0)
    # Bold warm teak cylindrical interior columns visible through curtain wall (exact homage to 02_T2_ext.png!)
    for tx in range(-106, 22, 12):
        # Skip exterior gap bays between the 3 halls so columns stay purely behind glazing
        if (-76.8 < tx < -71.2) or (-22.8 < tx < -16.2):
            continue
        body.add_cylinder((tx, 19.6, 0.35), (tx, 19.6, 12.3), 0.72, 0.72, 14, mats["teak_wood"], uv_scale=3.0)
        body.add_cylinder((tx, -27.5, 0.35), (tx, -27.5, 12.3), 0.72, 0.72, 14, mats["teak_wood"], uv_scale=3.0)
    for tx in range(34, 116, 16):
        body.add_cylinder((tx, 17.5, 0.35), (tx, 17.5, 10.8), 0.60, 0.60, 12, mats["teak_wood"], uv_scale=3.0)

    # Signature angled white steel V-columns along airside (+Y) and landside (-Y) overhangs!
    def add_v_col(vx, vy_base, z_top, y_spread=2.2, x_spread=2.6):
        body.add_cylinder((vx, vy_base, 0.0), (vx, vy_base, 0.85), 0.52, 0.44, 10, mats["concrete_trim"])
        body.add_oriented_beam((vx, vy_base, 0.75), (vx - x_spread, vy_base + y_spread, z_top), 0.42, 0.42, mats["steel_white"])
        body.add_oriented_beam((vx, vy_base, 0.75), (vx + x_spread, vy_base + y_spread, z_top), 0.42, 0.42, mats["steel_white"])

    for vx in (-110, -97, -84, -64, -47, -30, -9, 4, 17):
        top_z = 13.0 if -72 <= vx <= -22 else 12.5
        vy_a = 27.2 if -72 <= vx <= -22 else 23.8
        vy_l = -33.2 if -72 <= vx <= -22 else -31.2
        add_v_col(vx, vy_a, top_z, y_spread=1.6, x_spread=2.4)
        add_v_col(vx, vy_l, top_z, y_spread=-1.6, x_spread=2.4)
    for vx in (34, 52, 70, 88, 106):
        add_v_col(vx, 20.6, 11.0, y_spread=1.0, x_spread=2.1)

    # Overhanging structural airside steel fascia beam under hall eaves
    body.add_box_bounds(-118.0, 25.0, 23.0, 25.5, 11.6, 12.6, mats["steel_white"], uv_scale=6.0)
    body.add_box_bounds(-72.0, -22.0, 25.5, 29.5, 12.0, 13.0, mats["steel_white"], uv_scale=6.0)
    body.add_box_bounds(24.0, 120.0, 19.8, 22.0, 10.2, 11.0, mats["steel_white"], uv_scale=6.0)
    # Crisp fascia sign plaque facing +Y airside on Hall 2!
    body.add_sign_panel(
        cx=-47.0, cy=29.75, cz=12.45,
        width=28.0, height=2.25, depth=0.32,
        face_dir="+Y", mat_front=mats["t2_signage"], mat_back=mats["t2_rib_dark"]
    )
    created.append(body.finalize())

    # 3. T2_Glass_Curtain (Expansive blue-grey reflective curtain wall + curved gable lunettes!)
    gl = MeshBuilder("T2_Glass_Curtain")
    # Main halls curtain walls (+Y airside, -Y landside)
    hall_defs = [
        (-97.0, 41.0, -31.8, 23.6, 12.4, 18.8),
        (-47.0, 49.0, -33.8, 27.6, 12.8, 21.9),
        (4.0,   41.0, -31.8, 23.6, 12.4, 18.8),
    ]
    for cx, w, y_l, y_a, ze, zc in hall_defs:
        hw = w * 0.5
        # Flat airside (+Y) curtain wall
        gl.add_quad_uv(
            [(cx + hw, y_a, 0.35), (cx - hw, y_a, 0.35), (cx - hw, y_a, ze), (cx + hw, y_a, ze)],
            mats["t2_glass"], uvs=((0, 0), (w / 10.0, 0), (w / 10.0, 1.0), (0, 1.0))
        )
        # Flat landside (-Y) curtain wall
        gl.add_quad_uv(
            [(cx - hw, y_l, 0.35), (cx + hw, y_l, 0.35), (cx + hw, y_l, ze), (cx - hw, y_l, ze)],
            mats["t2_glass"], uvs=((0, 0), (w / 10.0, 0), (w / 10.0, 1.0), (0, 1.0))
        )
        # Vertical 3D mullions
        mx = cx - hw
        while mx <= cx + hw + 0.01:
            gl.add_box_bounds(mx - 0.1, mx + 0.1, y_a - 0.1, y_a + 0.22, 0.35, ze, mats["t2_rib_dark"])
            gl.add_box_bounds(mx - 0.1, mx + 0.1, y_l - 0.22, y_l + 0.1, 0.35, ze, mats["t2_rib_dark"])
            mx += 4.2
        # Arched glazed gable lunette filling the curved barrel vault ends!
        n_seg = 12
        for y_end, flip in ((y_a, False), (y_l, True)):
            pts = [(cx - hw, y_end, ze)]
            for ia in range(n_seg + 1):
                t = ia / n_seg
                ang = math.pi * (1.0 - t)
                px = cx - hw * math.cos(ang)
                pz = ze + (zc - ze) * (math.sin(ang) ** 0.85)
                pts.append((px, y_end, pz))
            pts.append((cx + hw, y_end, ze))
            vs = [gl.bm.verts.new(p) for p in pts]
            f = gl.bm.faces.new(vs if flip else list(reversed(vs)))
            f.material_index = gl.mid(mats["t2_glass"])
            gl._box_uv_face(f, 10.0)
    # Glazed connector bays between Hall 1-2 and Hall 2-3 (+Y & -Y) so zero bare concrete gap peeks out
    for gx0, gx1 in ((-76.6, -71.4), (-22.6, -16.4)):
        gl.add_quad_uv([(gx1, 23.6, 0.35), (gx0, 23.6, 0.35), (gx0, 23.6, 12.0), (gx1, 23.6, 12.0)],
                       mats["t2_glass"], uvs=((0, 0), (0.6, 0), (0.6, 1.0), (0, 1.0)))
        gl.add_quad_uv([(gx0, -31.8, 0.35), (gx1, -31.8, 0.35), (gx1, -31.8, 12.0), (gx0, -31.8, 12.0)],
                       mats["t2_glass"], uvs=((0, 0), (0.6, 0), (0.6, 1.0), (0, 1.0)))
    # West & East side end wraps
    gl.add_quad_uv([(-117.5, -31.8, 0.35), (-117.5, 23.6, 0.35), (-117.5, 23.6, 12.4), (-117.5, -31.8, 12.4)],
                   mats["t2_glass"], uvs=((0, 0), (4.0, 0), (4.0, 1.0), (0, 1.0)))
    gl.add_quad_uv([(118.2, 19.6, 0.35), (118.2, -5.0, 0.35), (118.2, -5.0, 10.8), (118.2, 19.6, 10.8)],
                   mats["t2_glass"], uvs=((0, 0), (2.2, 0), (2.2, 1.0), (0, 1.0)))
    # Eastern concourse wing glazed curtain wall (+Y & -Y)
    gl.add_quad_uv([(118.2, 19.9, 0.35), (24.5, 19.9, 0.35), (24.5, 19.9, 10.8), (118.2, 19.9, 10.8)],
                   mats["t2_glass"], uvs=((0, 0), (7.5, 0), (7.5, 1.0), (0, 1.0)))
    gl.add_quad_uv([(24.5, -5.2, 0.35), (118.2, -5.2, 0.35), (118.2, -5.2, 10.8), (24.5, -5.2, 10.8)],
                   mats["t2_glass"], uvs=((0, 0), (7.5, 0), (7.5, 1.0), (0, 1.0)))
    for mx in range(28, 120, 5):
        gl.add_box_bounds(mx - 0.1, mx + 0.1, 19.8, 20.12, 0.35, 10.8, mats["t2_rib_dark"])
    created.append(gl.finalize())

    # 4. T2_Garbarata (6 detailed jet bridges projecting toward +Y airside!)
    garb = MeshBuilder("T2_Garbarata")
    t2_gates = [
        (-98.0, -0.22, 24.0),
        (-62.0, -0.14, 24.5),
        (-24.0,  0.14, 24.0),
        (10.0,   0.18, 23.5),
        (46.0,   0.14, 23.0),
        (82.0,   0.16, 23.0),
    ]
    for gx, ang, ln in t2_gates:
        wy = 27.6 if -72 <= gx <= -22 else (23.6 if gx < 24 else 19.9)
        garb.add_garbarata(gx, wy, airside_sign=1.0, mats=mats, rot_ang=ang, length=ln)
    created.append(garb.finalize())

    enforce_grounding(created, 0.0)
    return created


# =============================================================================
# ASSET 3: JUANDA LANDMARKS (juanda_landmarks.glb)
# Each object's origin is at its own ground center (x_slot, 0, 0), Z_min=0.000
# =============================================================================

def add_arched_arcade_wall(b: MeshBuilder, x0, y0, x1, y1, z_base, z_top, n_bays, mats):
    """Builds a real thick terracotta-brown pointed/rounded arched arcade wall matching 08_Masjid.jpg."""
    p0 = Vector((x0, y0, 0.0))
    p1 = Vector((x1, y1, 0.0))
    span_vec = p1 - p0
    length = span_vec.length
    tangent = span_vec.normalized()
    # Outward normal assuming CCW perimeter loop (x0,y0 -> x1,y1)
    outward = Vector((tangent.y, -tangent.x, 0.0))
    bay_w = length / n_bays
    col_w = 1.05
    arch_w = bay_w - col_w
    z_spring = z_base + 3.65
    z_arch_top = z_base + 5.75
    wall_thick = 0.95

    for ib in range(n_bays):
        bc = p0 + tangent * ((ib + 0.5) * bay_w)
        # Cream inner column shaft at start of bay (pairs nicely around perimeter)
        cp = p0 + tangent * (ib * bay_w)
        rot_z = math.atan2(tangent.y, tangent.x)
        b.add_box(cp.x, cp.y, (z_base + z_top) * 0.5, col_w * 0.92, wall_thick * 0.98, z_top - z_base, mats["masjid_arch_cream"], uv_scale=4.0, rot_z=rot_z)
        # Terracotta outer column pilaster strip framing each arch bay
        pp = cp + outward * (wall_thick * 0.42)
        b.add_box(pp.x, pp.y, (z_base + z_top) * 0.5, 0.56, 0.28, z_top - z_base, mats["masjid_terracotta"], uv_scale=4.0, rot_z=rot_z)

        # Curved semicircular/slightly-pointed arch spandrel segments (thick solid masonry!)
        n_seg = 10
        for s in range(n_seg):
            t0, t1 = s / n_seg, (s + 1) / n_seg
            a0, a1 = math.pi * (1.0 - t0), math.pi * (1.0 - t1)
            lx0, lx1 = -arch_w * 0.5 * math.cos(a0), -arch_w * 0.5 * math.cos(a1)
            lz0 = z_spring + (z_arch_top - z_spring) * (math.sin(a0) ** 0.92)
            lz1 = z_spring + (z_arch_top - z_spring) * (math.sin(a1) ** 0.92)
            # Outer terracotta spandrel block filling from arch curve up to z_top
            c_off_out = outward * (wall_thick * 0.42)
            q0 = bc + tangent * lx0 + Vector((0, 0, lz0))
            q1 = bc + tangent * lx1 + Vector((0, 0, lz1))
            q2 = bc + tangent * lx1 + Vector((0, 0, z_top))
            q3 = bc + tangent * lx0 + Vector((0, 0, z_top))
            # Front outer face (terracotta)
            b.add_quad_uv([q0 + c_off_out, q1 + c_off_out, q2 + c_off_out, q3 + c_off_out], mats["masjid_terracotta"])
            # Back inner face (cream lit)
            c_off_in = -outward * (wall_thick * 0.52)
            b.add_quad_uv([q1 + c_off_in, q0 + c_off_in, q3 + c_off_in, q2 + c_off_in], mats["masjid_arch_cream"])
            # Bright illuminated curved arch soffit underside (iconic 08_Masjid.jpg glow!)
            b.add_quad_uv([q0 + c_off_in, q1 + c_off_in, q1 + c_off_out, q0 + c_off_out], mats["masjid_arch_cream"])
    # Continuous terracotta upper cornice band
    mid = (p0 + p1) * 0.5 + outward * (wall_thick * 0.12)
    rot_z = math.atan2(tangent.y, tangent.x)
    b.add_box(mid.x, mid.y, z_top + 0.55, length + 1.0, wall_thick + 0.42, 1.15, mats["masjid_terracotta"], uv_scale=4.0, rot_z=rot_z)


def build_landmarks(mats: dict):
    created = []

    # 1. Masjid_AtTaqwa (50 x 51 m, origin at (-215, 0, 0))
    m_obj = MeshBuilder("Masjid_AtTaqwa")
    # 3-step white marble plinth (Z: 0 -> 0.78 m)
    m_obj.add_box_bounds(-25.0, 25.0, -25.5, 25.5, 0.0, 0.26, mats["plinth_marble"], uv_scale=6.0)
    m_obj.add_box_bounds(-24.2, 24.2, -24.7, 24.7, 0.26, 0.52, mats["plinth_marble"], uv_scale=6.0)
    m_obj.add_box_bounds(-23.4, 23.4, -23.9, 23.9, 0.52, 0.78, mats["plinth_marble"], uv_scale=6.0)
    # Perimeter arched arcade galleries (6 bays per side, exact match to 08_Masjid.jpg!)
    add_arched_arcade_wall(m_obj, -22.5, -22.8,  22.5, -22.8, 0.78, 6.75, 6, mats)
    add_arched_arcade_wall(m_obj,  22.5, -22.8,  22.5,  22.8, 0.78, 6.75, 6, mats)
    add_arched_arcade_wall(m_obj,  22.5,  22.8, -22.5,  22.8, 0.78, 6.75, 6, mats)
    add_arched_arcade_wall(m_obj, -22.5,  22.8, -22.5, -22.8, 0.78, 6.75, 6, mats)
    # Warm-lit arcade ceiling ring slab
    m_obj.add_box_bounds(-23.0, 23.0, -23.2, 23.2, 6.75, 7.65, mats["masjid_arch_cream"], uv_scale=6.0)
    # Gold fascia sign "MASJID AT-TAQWA" on -Y front entrance
    m_obj.add_sign_panel(0.0, -23.58, 7.28, 13.5, 1.85, 0.26, "-Y", mats["masjid_sign"], mats["masjid_terracotta"])
    # Recessed inner prayer hall glass cube (dark mullions + soft warm interior glow)
    m_obj.add_box_bounds(-16.2, 16.2, -16.5, 16.5, 0.78, 6.75, mats["office_glass"], uv_scale=7.0)
    for ix in (-16.2, -8.1, 0.0, 8.1, 16.2):
        for iy in (-16.5, 16.5):
            m_obj.add_box(ix, iy, 3.76, 0.65, 0.65, 5.95, mats["masjid_arch_cream"])
    # Stepped dark Javanese Joglo pyramidal roof + gold mustaka finial!
    joglo_low = [(20.5, 20.8, 7.65), (15.0, 15.2, 10.1), (10.5, 10.6, 11.45)]
    m_obj.add_hipped_tier(0.0, 0.0, joglo_low, mats["terracotta_dark"], mats["ridge_dark"], uv_scale=4.0, add_ridges=True, finials=False)
    # Recessed dark clerestory neck band
    m_obj.add_box_bounds(-10.2, 10.2, -10.3, 10.3, 11.45, 12.65, mats["masjid_terracotta"], uv_scale=4.0)
    m_obj.add_box_bounds(-10.35, 10.35, -10.45, 10.45, 11.8, 12.35, mats["t1_glass"], uv_scale=4.0)
    joglo_top = [(11.8, 12.0, 12.65), (6.8, 6.9, 15.8), (2.4, 2.4, 18.7), (0.35, 0.35, 19.65)]
    m_obj.add_hipped_tier(0.0, 0.0, joglo_top, mats["terracotta_dark"], mats["ridge_dark"], uv_scale=3.8, add_ridges=True, finials=False)
    # Gleaming gold/brass mustaka finial spire
    m_obj.add_cylinder((0, 0, 19.6), (0, 0, 20.8), 0.72, 0.42, 14, mats["gold_brass"])
    m_obj.add_cylinder((0, 0, 20.8), (0, 0, 21.8), 0.46, 0.06, 12, mats["gold_brass"])
    obj = m_obj.finalize(origin=(-215.0, 0.0, 0.0))
    enforce_grounding([obj], 0.0)
    created.append(obj)

    # 2. Otoritas_Bandara (52 x 61 m, 6 stories ~24 m tall, origin at (-135, 0, 0))
    ot = MeshBuilder("Otoritas_Bandara")
    ot.add_box_bounds(-26.0, 26.0, -30.5, 30.5, 0.0, 0.5, mats["concrete_trim"], uv_scale=6.0)
    # Core building mass (recessed windows sit on crisp spandrel bands)
    ot.add_box_bounds(-24.8, 24.8, -29.3, 29.3, 0.5, 23.2, mats["concrete_cream"], uv_scale=8.0)
    # 6 stories of blue-grey ribbon windows (explicit per-floor UVs so zero black mullion band artifacts!)
    for fl in range(6):
        z0 = 0.8 + fl * 3.7
        z1 = z0 + 2.35
        ot.add_quad_uv([(-25.18, -29.68, z0), (25.18, -29.68, z0), (25.18, -29.68, z1), (-25.18, -29.68, z1)],
                       mats["office_glass"], uvs=((0, 0.08), (4.0, 0.08), (4.0, 0.92), (0, 0.92)))
        ot.add_quad_uv([(25.18, 29.68, z0), (-25.18, 29.68, z0), (-25.18, 29.68, z1), (25.18, 29.68, z1)],
                       mats["office_glass"], uvs=((0, 0.08), (4.0, 0.08), (4.0, 0.92), (0, 0.92)))
        ot.add_quad_uv([(-25.18, 29.68, z0), (-25.18, -29.68, z0), (-25.18, -29.68, z1), (-25.18, 29.68, z1)],
                       mats["office_glass"], uvs=((0, 0.08), (4.8, 0.08), (4.8, 0.92), (0, 0.92)))
        ot.add_quad_uv([(25.18, -29.68, z0), (25.18, 29.68, z0), (25.18, 29.68, z1), (25.18, -29.68, z1)],
                       mats["office_glass"], uvs=((0, 0.08), (4.8, 0.08), (4.8, 0.92), (0, 0.92)))
        # Projecting horizontal floor slab/louver frame
        ot.add_box_bounds(-26.0, 26.0, -30.5, 30.5, z1, z1 + 1.35, mats["concrete_cream"], uv_scale=8.0)
        ot.add_box_bounds(-26.2, 26.2, -30.7, 30.7, z1 - 0.1, z1 + 0.18, mats["concrete_trim"], uv_scale=6.0)
    # Vertical modernist corner & bay fins
    for fx in (-25.9, -13.0, 0.0, 13.0, 25.9):
        ot.add_box_bounds(fx - 0.55, fx + 0.55, -30.65, -29.4, 0.5, 23.8, mats["concrete_trim"], uv_scale=6.0)
        ot.add_box_bounds(fx - 0.55, fx + 0.55, 29.4, 30.65, 0.5, 23.8, mats["concrete_trim"], uv_scale=6.0)
    # Entrance portico canopy facing -Y
    ot.add_box_bounds(-9.5, 9.5, -36.0, -30.2, 4.4, 5.15, mats["concrete_trim"], uv_scale=5.0)
    for px in (-8.2, -3.2, 3.2, 8.2):
        ot.add_cylinder((px, -35.0, 0.0), (px, -35.0, 4.5), 0.42, 0.42, 10, mats["concrete_cream"])
    # Rooftop parapet + mechanical penthouse + HVAC units
    ot.add_box_bounds(-26.1, 26.1, -30.6, 30.6, 23.4, 24.4, mats["concrete_cream"], uv_scale=8.0)
    ot.add_box_bounds(-9.5, 9.5, -8.0, 12.0, 24.4, 28.0, mats["concrete_trim"], uv_scale=6.0)
    ot.add_box_bounds(-18.5, -13.0, -2.0, 6.0, 24.4, 26.2, mats["steel_galv"], uv_scale=4.0)
    ot.add_box_bounds(13.0, 18.5, 6.0, 14.0, 24.4, 26.2, mats["steel_galv"], uv_scale=4.0)
    obj = ot.finalize(origin=(-135.0, 0.0, 0.0))
    enforce_grounding([obj], 0.0)
    created.append(obj)

    # 3. Grha_Satu (29 x 47 m, 2 stories ~9 m wall + terracotta hipped roof, origin at (-65, 0, 0))
    gs = MeshBuilder("Grha_Satu")
    gs.add_box_bounds(-14.5, 14.5, -23.5, 23.5, 0.0, 0.35, mats["concrete_trim"], uv_scale=6.0)
    gs.add_box_bounds(-13.8, 13.8, -22.8, 22.8, 0.35, 8.85, mats["concrete_cream"], uv_scale=7.0)
    # 2 stories of window ribbons & concrete sunshades (explicit per-floor UVs!)
    for fl in range(2):
        z0 = 1.3 + fl * 3.85
        z1 = z0 + 2.05
        gs.add_quad_uv([(-14.02, -23.02, z0), (14.02, -23.02, z0), (14.02, -23.02, z1), (-14.02, -23.02, z1)],
                       mats["office_glass"], uvs=((0, 0.08), (2.5, 0.08), (2.5, 0.92), (0, 0.92)))
        gs.add_quad_uv([(14.02, 23.02, z0), (-14.02, 23.02, z0), (-14.02, 23.02, z1), (14.02, 23.02, z1)],
                       mats["office_glass"], uvs=((0, 0.08), (2.5, 0.08), (2.5, 0.92), (0, 0.92)))
        gs.add_quad_uv([(-14.02, 23.02, z0), (-14.02, -23.02, z0), (-14.02, -23.02, z1), (-14.02, 23.02, z1)],
                       mats["office_glass"], uvs=((0, 0.08), (3.8, 0.08), (3.8, 0.92), (0, 0.92)))
        gs.add_quad_uv([(14.02, -23.02, z0), (14.02, 23.02, z0), (14.02, 23.02, z1), (14.02, -23.02, z1)],
                       mats["office_glass"], uvs=((0, 0.08), (3.8, 0.08), (3.8, 0.92), (0, 0.92)))
        gs.add_box_bounds(-14.35, 14.35, -23.35, 23.35, z1, z1 + 0.37, mats["concrete_trim"], uv_scale=5.0)
    # Vertical side pilasters (left/right edges ONLY so -Y/+Y front/back window bays stay open!)
    for py in (-22.6, -11.3, 0.0, 11.3, 22.6):
        gs.add_box_bounds(-14.22, -13.15, py - 0.55, py + 0.55, 0.35, 8.85, mats["concrete_trim"], uv_scale=5.0)
        gs.add_box_bounds(13.15, 14.22, py - 0.55, py + 0.55, 0.35, 8.85, mats["concrete_trim"], uv_scale=5.0)
    for px in (-13.6, -6.8, 0.0, 6.8, 13.6):
        gs.add_box_bounds(px - 0.55, px + 0.55, -23.18, -22.2, 0.35, 8.85, mats["concrete_trim"], uv_scale=5.0)
        gs.add_box_bounds(px - 0.55, px + 0.55, 22.2, 23.18, 0.35, 8.85, mats["concrete_trim"], uv_scale=5.0)
    # Entrance canopy on -Y
    gs.add_box_bounds(-5.5, 5.5, -27.0, -22.6, 3.8, 4.35, mats["concrete_trim"], uv_scale=4.0)
    gs.add_cylinder((-4.5, -26.2, 0.0), (-4.5, -26.2, 3.85), 0.28, 0.28, 10, mats["concrete_cream"])
    gs.add_cylinder((4.5, -26.2, 0.0), (4.5, -26.2, 3.85), 0.28, 0.28, 10, mats["concrete_cream"])
    # Terracotta hipped roof
    gs_tiers = [(16.0, 25.0, 8.85), (10.5, 17.5, 11.4), (0.6, 10.2, 14.1)]
    gs.add_hipped_tier(0.0, 0.0, gs_tiers, mats["terracotta"], mats["ridge_dark"], uv_scale=4.0, add_ridges=True, finials=False)
    obj = gs.finalize(origin=(-65.0, 0.0, 0.0))
    enforce_grounding([obj], 0.0)
    created.append(obj)

    # Helper for corrugated Cargo Warehouses A & B
    def make_cargo(name, origin_x, length, depth, eave_h, ridge_h, n_doors):
        cw = MeshBuilder(name)
        hl, hd = length * 0.5, depth * 0.5
        # Concrete dado foundation plinth
        cw.add_box_bounds(-hl, hl, -hd, hd, 0.0, 1.35, mats["concrete_trim"], uv_scale=8.0)
        # Corrugated metal shed walls
        cw.add_box_bounds(-hl + 0.05, hl - 0.05, -hd + 0.05, hd - 0.05, 1.35, eave_h, mats["cargo_metal"], uv_scale=6.0)
        # Shallow gable roof solid slabs (thick overhanging eaves!)
        thick = 0.35
        oh_x, oh_y = hl + 0.9, hd + 1.1
        for side in (-1.0, 1.0):
            # Slope from ridge (y=0, z=ridge_h) down to eave (y=side*oh_y, z=eave_h-0.25)
            p_r0 = Vector((-oh_x, 0.0, ridge_h))
            p_r1 = Vector((oh_x, 0.0, ridge_h))
            p_e1 = Vector((oh_x, side * oh_y, eave_h - 0.2))
            p_e0 = Vector((-oh_x, side * oh_y, eave_h - 0.2))
            dv = Vector((0, 0, thick))
            if side < 0:
                cw.add_quad_uv([p_e0 + dv, p_e1 + dv, p_r1 + dv, p_r0 + dv], mats["cargo_metal"],
                               uvs=((0, 0), (oh_x / 4.0, 0), (oh_x / 4.0, oh_y / 4.0), (0, oh_y / 4.0)))
                cw.add_quad_uv([p_r0, p_r1, p_e1, p_e0], mats["steel_dark"])
                cw.add_quad_uv([p_e0, p_e1, p_e1 + dv, p_e0 + dv], mats["steel_dark"])
            else:
                cw.add_quad_uv([p_r0 + dv, p_r1 + dv, p_e1 + dv, p_e0 + dv], mats["cargo_metal"],
                               uvs=((0, 0), (oh_x / 4.0, 0), (oh_x / 4.0, oh_y / 4.0), (0, oh_y / 4.0)))
                cw.add_quad_uv([p_e0, p_e1, p_r1, p_r0], mats["steel_dark"])
                cw.add_quad_uv([p_e1, p_e0, p_e0 + dv, p_e1 + dv], mats["steel_dark"])
            # Skylight translucent strips along roof slope
            for sx in range(-int(hl - 10), int(hl - 8), 22):
                cw.add_oriented_beam((sx - 2.2, side * hd * 0.48, (eave_h + ridge_h) * 0.5 + 0.28),
                                     (sx + 2.2, side * hd * 0.48, (eave_h + ridge_h) * 0.5 + 0.28), 3.6, 0.16, mats["t2_glass"])
        # Gable triangular end caps
        for ex, flip in ((-hl + 0.05, False), (hl - 0.05, True)):
            vs = [cw.bm.verts.new((ex, -hd, eave_h)), cw.bm.verts.new((ex, hd, eave_h)), cw.bm.verts.new((ex, 0.0, ridge_h + 0.1))]
            fg = cw.bm.faces.new(vs if not flip else list(reversed(vs)))
            fg.material_index = cw.mid(mats["cargo_metal"])
            cw._box_uv_face(fg, 6.0)
        # Ridge cap & rooftop ventilator louvers
        cw.add_box_bounds(-oh_x, oh_x, -0.5, 0.5, ridge_h + 0.2, ridge_h + 0.55, mats["steel_dark"], uv_scale=4.0)
        for vx in range(-int(hl - 8), int(hl - 6), 16):
            cw.add_cylinder((vx, 0.0, ridge_h + 0.4), (vx, 0.0, ridge_h + 1.15), 0.55, 0.45, 10, mats["steel_galv"])

        # Deep-blue rolling shutter cargo bay doors along -Y (+ canopies & safety bollards)
        door_span = length - 14.0
        for idoor in range(n_doors):
            dx = -door_span * 0.5 + (idoor + 0.5) * (door_span / n_doors)
            cw.add_sign_panel(dx, -hd - 0.08, 2.35, 5.2, 4.7, 0.18, "-Y", mats["cargo_shutter"], mats["steel_dark"])
            # Loading canopy overhang
            cw.add_box_bounds(dx - 3.3, dx + 3.3, -hd - 2.6, -hd, 4.85, 5.15, mats["steel_dark"], uv_scale=4.0)
            # Twin yellow safety bollards flanking shutter
            cw.add_cylinder((dx - 3.0, -hd - 0.65, 0.0), (dx - 3.0, -hd - 0.65, 1.15), 0.12, 0.12, 8, mats["yellow_safety"])
            cw.add_cylinder((dx + 3.0, -hd - 0.65, 0.0), (dx + 3.0, -hd - 0.65, 1.15), 0.12, 0.12, 8, mats["yellow_safety"])
        # Secondary rear shutters along +Y
        for idoor in range(max(2, n_doors // 2)):
            dx = -door_span * 0.45 + (idoor + 0.5) * (door_span * 0.9 / max(2, n_doors // 2))
            cw.add_sign_panel(dx, hd + 0.08, 2.35, 4.8, 4.7, 0.18, "+Y", mats["cargo_shutter"], mats["steel_dark"])

        obj_c = cw.finalize(origin=(origin_x, 0.0, 0.0))
        enforce_grounding([obj_c], 0.0)
        return obj_c

    # 4. Cargo_Warehouse_A (126 x 22 m, 11 m tall, origin at (+45, 0, 0))
    created.append(make_cargo("Cargo_Warehouse_A", origin_x=45.0, length=126.0, depth=22.0, eave_h=8.5, ridge_h=10.8, n_doors=10))
    # 5. Cargo_Warehouse_B (95 x 19 m, 10 m tall, origin at (+190, 0, 0))
    created.append(make_cargo("Cargo_Warehouse_B", origin_x=190.0, length=95.0, depth=19.0, eave_h=7.7, ridge_h=9.8, n_doors=7))

    return created


# =============================================================================
# ASSET 4: GSE PROPS (gse_props.glb)
# Each prop's origin is at its own ground center (x_slot, 0, 0), Z_min=0.000
# =============================================================================

def build_gse_props(mats: dict):
    created = []

    # 1. Apron_Floodlight_Mast (28 m tapered mast + crossarm + LED clusters + lightning rod, at x=-20)
    fm = MeshBuilder("Apron_Floodlight_Mast")
    fm.add_cylinder((0, 0, 0.0), (0, 0, 0.9), 1.25, 1.15, 8, mats["concrete_trim"])
    fm.add_cylinder((0, 0, 0.9), (0, 0, 1.12), 0.92, 0.92, 12, mats["steel_dark"])
    fm.add_cylinder((0, 0, 1.1), (0, 0, 28.0), 0.62, 0.23, 10, mats["steel_galv"], uv_scale=4.0)
    # Maintenance ladder rail & intermediate safety hoop
    fm.add_cylinder((0.55, 0.0, 1.1), (0.28, 0.0, 26.2), 0.05, 0.05, 6, mats["steel_dark"])
    fm.add_cylinder((0.88, 0.0, 1.1), (0.60, 0.0, 26.2), 0.05, 0.05, 6, mats["steel_dark"])
    fm.add_cylinder((0, 0, 14.0), (0, 0, 14.12), 0.95, 0.95, 12, mats["steel_dark"], cap=False)
    # Service platform ring at Z=26.3
    fm.add_cylinder((0, 0, 26.2), (0, 0, 26.42), 1.65, 1.65, 12, mats["steel_dark"])
    fm.add_box(0.0, -0.45, 27.6, 7.2, 0.42, 0.36, mats["steel_dark"])
    fm.add_box(0.0, -0.65, 26.8, 6.2, 0.36, 0.32, mats["steel_dark"])
    # 12 clustered angled floodlight LED heads (cool-white + warm amber-sodium!)
    for row, (rz, ry, lx_list) in enumerate([
        (27.85, -0.82, (-3.0, -1.8, -0.6, 0.6, 1.8, 3.0)),
        (27.05, -1.00, (-2.6, -1.55, -0.5, 0.5, 1.55, 2.6)),
    ]):
        for i, lx in enumerate(lx_list):
            fm.add_box(lx, ry + 0.15, rz, 0.82, 0.46, 0.58, mats["steel_dark"])
            lmat = mats["cool_led"] if (i + row) % 3 != 1 else mats["amber_glow"]
            fm.add_box(lx, ry - 0.12, rz - 0.04, 0.72, 0.12, 0.48, lmat)
    # Top lightning rod spire + red obstruction beacon
    fm.add_cylinder((0, 0, 28.0), (0, 0, 30.8), 0.10, 0.02, 8, mats["steel_galv"])
    fm.add_cylinder((0, 0, 28.2), (0, 0, 28.55), 0.16, 0.14, 10, mats["red_beacon"])
    obj = fm.finalize(origin=(-20.0, 0.0, 0.0))
    enforce_grounding([obj], 0.0)
    created.append(obj)

    # 2. Pushback_Tug (low-profile white/yellow-stripe tractor, at x=-10)
    tug = MeshBuilder("Pushback_Tug")
    # Heavy chassis body
    tug.add_box_bounds(-1.28, 1.28, -2.4, 2.4, 0.42, 1.22, mats["white_paint"], uv_scale=4.0)
    # Bold yellow safety stripe band around body
    tug.add_box_bounds(-1.31, 1.31, -2.43, 2.43, 0.68, 0.90, mats["yellow_safety"], uv_scale=4.0)
    # Sloped/low operator cab facing -Y
    tug.add_box_bounds(-1.14, 1.14, -1.75, 0.35, 1.22, 1.88, mats["white_paint"], uv_scale=4.0)
    # Recessed dark cab windshield & side glass
    tug.add_box_bounds(-1.02, 1.02, -1.78, 0.25, 1.32, 1.78, mats["t1_glass"], uv_scale=4.0)
    tug.add_box_bounds(-1.17, 1.17, -1.42, 0.12, 1.34, 1.76, mats["t1_glass"], uv_scale=4.0)
    # Roof amber strobe beacon + headlights/taillights + tow hitches
    tug.add_cylinder((0.0, -0.4, 1.88), (0.0, -0.4, 2.08), 0.10, 0.08, 10, mats["amber_glow"])
    for hx in (-0.82, 0.82):
        tug.add_box(hx, -2.44, 0.96, 0.28, 0.08, 0.16, mats["headlight"])
        tug.add_box(hx, 2.44, 0.96, 0.28, 0.08, 0.16, mats["taillight"])
    tug.add_box(0.0, -2.62, 0.52, 0.65, 0.45, 0.24, mats["steel_dark"])
    tug.add_box(0.0, 2.62, 0.52, 0.65, 0.45, 0.24, mats["steel_dark"])
    # 4 thick wide rubber wheels touching Z=0.000
    for wx_s in (-1.0, 1.0):
        for wy in (-1.52, 1.52):
            x0, x1 = wx_s * 1.02, wx_s * 1.40
            tug.add_cylinder((x0, wy, 0.48), (x1, wy, 0.48), 0.48, 0.48, 18, mats["rubber_black"])
            tug.add_cylinder((x0 - wx_s * 0.02, wy, 0.48), (x1 + wx_s * 0.02, wy, 0.48), 0.24, 0.24, 12, mats["yellow_safety"])
    obj = tug.finalize(origin=(-10.0, 0.0, 0.0))
    enforce_grounding([obj], 0.0)
    created.append(obj)

    # 3. Boarding_Stairs (mobile passenger boarding ramp w/ white rails & wheels, at x=0)
    bs = MeshBuilder("Boarding_Stairs")
    # Dark steel wheeled chassis frame
    bs.add_box_bounds(-1.12, 1.12, -3.55, 3.35, 0.42, 0.88, mats["steel_dark"], uv_scale=4.0)
    # Stabilizer corner outrigger pads strictly grounded at Z=0
    for sx in (-1.18, 1.18):
        for sy in (-3.25, 3.05):
            bs.add_box(sx, sy, 0.24, 0.24, 0.24, 0.48, mats["yellow_safety"])
            bs.add_box(sx, sy, 0.04, 0.36, 0.36, 0.08, mats["steel_dark"])
    # 4 chassis rubber wheels strictly at Z=0
    for sx in (-1.0, 1.0):
        for sy in (-2.25, 2.05):
            bs.add_cylinder((sx * 0.96, sy, 0.38), (sx * 1.24, sy, 0.38), 0.38, 0.38, 16, mats["rubber_black"])
            bs.add_cylinder((sx * 0.94, sy, 0.38), (sx * 1.26, sy, 0.38), 0.18, 0.18, 10, mats["white_paint"])
    # Rear lift hydraulic braces under upper platform
    bs.add_oriented_beam((-0.78, 1.4, 0.82), (-0.78, 2.3, 3.35), 0.20, 0.20, mats["steel_galv"])
    bs.add_oriented_beam((0.78, 1.4, 0.82), (0.78, 2.3, 3.35), 0.20, 0.20, mats["steel_galv"])
    # 16 crisp stair treads climbing from -Y (Z=0.42) up to +Y platform (Z=3.45)
    n_steps = 16
    for k in range(n_steps):
        t = (k + 0.5) / n_steps
        sy = -3.35 + t * 4.95
        sz = 0.46 + t * 2.95
        bs.add_box(0.0, sy, sz, 1.72, 0.34, 0.10, mats["steel_dark"])
        bs.add_box(0.0, sy - 0.14, sz + 0.055, 1.72, 0.06, 0.03, mats["yellow_safety"])
    # Upper aircraft boarding landing platform + black rubber bumper
    bs.add_box_bounds(-0.98, 0.98, 1.60, 3.55, 3.32, 3.50, mats["steel_dark"])
    bs.add_box_bounds(-1.02, 1.02, 3.52, 3.68, 3.28, 3.56, mats["rubber_black"])
    # Clean angled white side modesty panels & safety handrails
    for side in (-0.96, 0.96):
        bs.add_oriented_beam((side, -3.45, 0.88), (side, 1.65, 3.85), 0.10, 0.72, mats["white_paint"])
        bs.add_oriented_beam((side, -3.45, 1.42), (side, 1.65, 4.38), 0.07, 0.07, mats["white_paint"])
        bs.add_oriented_beam((side, 1.65, 3.85), (side, 3.50, 3.85), 0.10, 0.72, mats["white_paint"])
        bs.add_oriented_beam((side, 1.65, 4.38), (side, 3.50, 4.38), 0.07, 0.07, mats["white_paint"])
        for py in (-3.35, -1.7, 0.0, 1.65, 3.45):
            pz0 = 0.48 + max(0.0, min(1.0, (py + 3.35) / 4.95)) * 2.95
            bs.add_cylinder((side, py, pz0), (side, py, pz0 + 1.0), 0.04, 0.04, 6, mats["steel_white"])
    obj = bs.finalize(origin=(0.0, 0.0, 0.0))
    enforce_grounding([obj], 0.0)
    created.append(obj)

    # 4. Fuel_Truck (aviation tanker w/ white cab, JET-A1 red-stripe tank, 6 wheels, at x=+10)
    ft = MeshBuilder("Fuel_Truck")
    # Chassis rail bed
    ft.add_box_bounds(-1.12, 1.12, -4.65, 4.65, 0.56, 1.02, mats["steel_dark"], uv_scale=4.0)
    # Forward sculpted white truck cab (facing -Y)
    ft.add_box_bounds(-1.24, 1.24, -4.72, -2.52, 0.92, 2.75, mats["white_paint"], uv_scale=4.0)
    ft.add_box_bounds(-1.26, 1.26, -4.74, -2.52, 1.05, 1.26, mats["red_paint"])
    # Windshield & side cab windows
    ft.add_box_bounds(-1.12, 1.12, -4.75, -4.55, 1.72, 2.52, mats["t1_glass"])
    ft.add_box_bounds(-1.27, 1.27, -4.18, -2.85, 1.72, 2.48, mats["t1_glass"])
    # Bumper, grille, headlights & amber cab beacon
    ft.add_box_bounds(-1.30, 1.30, -4.85, -4.68, 0.62, 0.98, mats["steel_dark"])
    ft.add_box(0.0, -4.76, 1.38, 1.28, 0.08, 0.36, mats["steel_dark"])
    for hx in (-0.92, 0.92):
        ft.add_box(hx, -4.86, 0.82, 0.28, 0.06, 0.16, mats["headlight"])
        ft.add_box(hx, 4.68, 0.82, 0.28, 0.06, 0.16, mats["taillight"])
    ft.add_cylinder((0.0, -3.55, 2.75), (0.0, -3.55, 2.95), 0.11, 0.09, 10, mats["amber_glow"])

    # Horizontal cylindrical aviation fuel tank mapped cleanly with fuel_tank_bc.png (red stripe + JET-A1!)
    tank_y0, tank_y1 = -1.95, 4.35
    tank_z, tank_r, segs = 2.02, 1.08, 24
    ring0, ring1 = [], []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        x = math.cos(ang) * tank_r
        z = tank_z + math.sin(ang) * tank_r
        ring0.append(ft.bm.verts.new((x, tank_y0, z)))
        ring1.append(ft.bm.verts.new((x, tank_y1, z)))
    m_tk = ft.mid(mats["fuel_tank"])
    m_wh = ft.mid(mats["white_paint"])
    for i in range(segs):
        j = (i + 1) % segs
        # Map angle smoothly so equator aligns horizontally with red stripe + JET-A1 readable on BOTH +/-X sides!
        u0, u1 = i / segs, (i + 1) / segs
        # Use cylindrical mapping oriented so sides (-X, +X) sit right on V=0.5!
        v0 = 0.5 + (ring0[i].co.z - tank_z) / (tank_r * 2.0) * 0.95
        v1 = 0.5 + (ring0[j].co.z - tank_z) / (tank_r * 2.0) * 0.95
        f = ft.bm.faces.new([ring0[i], ring0[j], ring1[j], ring1[i]])
        f.material_index = m_tk
        # Map length along Y to U in [0..0.5] on one side and [0.5..1.0] on other
        x_mid = (ring0[i].co.x + ring0[j].co.x) * 0.5
        if x_mid >= 0:
            uvs = [(0.0, v0), (0.0, v1), (0.5, v1), (0.5, v0)]
        else:
            uvs = [(1.0, v0), (1.0, v1), (0.5, v1), (0.5, v0)]
        for loop, uv in zip(f.loops, uvs):
            loop[ft.uv_layer].uv = uv
    # White domed endcaps
    f_c0 = ft.bm.faces.new(list(reversed(ring0)))
    f_c0.material_index = m_wh
    ft._box_uv_face(f_c0, 3.0)
    f_c1 = ft.bm.faces.new(ring1)
    f_c1.material_index = m_wh
    ft._box_uv_face(f_c1, 3.0)
    # Top catwalk, filler hatches, side hose cabinet & rear ladder
    ft.add_box_bounds(-0.55, 0.55, -1.6, 3.9, 3.08, 3.18, mats["steel_dark"])
    for hy in (-0.8, 1.2, 3.1):
        ft.add_cylinder((0.0, hy, 3.12), (0.0, hy, 3.30), 0.28, 0.26, 12, mats["steel_galv"])
    ft.add_box_bounds(-1.32, 1.32, -1.65, -0.35, 0.65, 1.35, mats["steel_galv"])
    ft.add_cylinder((-0.24, 4.46, 0.9), (-0.24, 4.46, 3.12), 0.035, 0.035, 6, mats["steel_dark"])
    ft.add_cylinder((0.24, 4.46, 0.9), (0.24, 4.46, 3.12), 0.035, 0.035, 6, mats["steel_dark"])
    # 6 rubber wheels strictly touching Z=0.000
    for wx_s in (-1.0, 1.0):
        for wy in (-3.45, 1.75, 3.15):
            ft.add_cylinder((wx_s * 0.96, wy, 0.52), (wx_s * 1.28, wy, 0.52), 0.52, 0.52, 18, mats["rubber_black"])
            ft.add_cylinder((wx_s * 0.94, wy, 0.52), (wx_s * 1.30, wy, 0.52), 0.26, 0.26, 12, mats["white_paint"])
    obj = ft.finalize(origin=(10.0, 0.0, 0.0))
    enforce_grounding([obj], 0.0)
    created.append(obj)

    # 5. Windsock_Pole (9 m white pole + orange-white striped tapered fabric windsock cone, at x=+20)
    ws = MeshBuilder("Windsock_Pole")
    ws.add_cylinder((0, 0, 0.0), (0, 0, 0.36), 0.45, 0.38, 10, mats["concrete_trim"])
    ws.add_cylinder((0, 0, 0.35), (0, 0, 9.0), 0.14, 0.07, 12, mats["white_paint"])
    # Top red obstruction cap
    ws.add_cylinder((0, 0, 9.0), (0, 0, 9.28), 0.09, 0.06, 10, mats["red_beacon"])
    # Horizontal swivel yoke arm & steel cage hoop
    ws.add_oriented_beam((0.0, 0.0, 8.65), (0.68, 0.0, 8.65), 0.06, 0.06, mats["steel_galv"])
    # Solid thin-walled billowing tapered windsock cone (5 alternating orange/white bands!)
    n_len, n_rad = 10, 16
    outer_rings, inner_rings = [], []
    wall_t = 0.025
    for il in range(n_len + 1):
        t = il / n_len
        x = 0.72 + t * 3.55
        # Gentle breeze droop + organic cloth ripple
        cz = 8.45 - (t ** 1.55) * 0.72 + 0.06 * math.sin(t * math.pi * 2.5)
        r_out = 0.44 * (1.0 - 0.56 * t)
        r_in = max(0.05, r_out - wall_t)
        o_r, i_r = [], []
        for ir in range(n_rad):
            ang = 2.0 * math.pi * ir / n_rad
            o_r.append(ws.bm.verts.new((x, math.cos(ang) * r_out, cz + math.sin(ang) * r_out)))
            i_r.append(ws.bm.verts.new((x, math.cos(ang) * r_in, cz + math.sin(ang) * r_in)))
        outer_rings.append(o_r)
        inner_rings.append(i_r)
    m_ws = ws.mid(mats["windsock"])
    for il in range(n_len):
        u0, u1 = il / n_len, (il + 1) / n_len
        for ir in range(n_rad):
            jr = (ir + 1) % n_rad
            v0, v1 = ir / n_rad, (ir + 1) / n_rad
            fo = ws.bm.faces.new([outer_rings[il][ir], outer_rings[il + 1][ir], outer_rings[il + 1][jr], outer_rings[il][jr]])
            fo.material_index = m_ws
            for loop, uv in zip(fo.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                loop[ws.uv_layer].uv = uv
            fi = ws.bm.faces.new([inner_rings[il][jr], inner_rings[il + 1][jr], inner_rings[il + 1][ir], inner_rings[il][ir]])
            fi.material_index = m_ws
            for loop, uv in zip(fi.loops, [(u0, v1), (u1, v1), (u1, v0), (u0, v0)]):
                loop[ws.uv_layer].uv = uv
    # Close mouth & tail rim thickness edges
    for il, flip in ((0, False), (n_len, True)):
        for ir in range(n_rad):
            jr = (ir + 1) % n_rad
            vs = [outer_rings[il][ir], outer_rings[il][jr], inner_rings[il][jr], inner_rings[il][ir]]
            fr = ws.bm.faces.new(vs if not flip else list(reversed(vs)))
            fr.material_index = m_ws
            ws._box_uv_face(fr, 1.0)
    # Front steel mounting hoop ring
    ws.add_cylinder((0.68, 0.0, 8.45), (0.76, 0.0, 8.45), 0.45, 0.45, 16, mats["steel_galv"], cap=False)
    obj = ws.finalize(origin=(20.0, 0.0, 0.0))
    enforce_grounding([obj], 0.0)
    created.append(obj)

    return created


# =============================================================================
# STUDIO RENDERING, VERIFICATION STATS & GLB EXPORT
# =============================================================================

def setup_studio_eevee(res_x=1440, res_y=810):
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 48
    if hasattr(scene.eevee, "use_shadows"):
        scene.eevee.use_shadows = True

    # Bright crisp tropical daylight sky world
    world = bpy.data.worlds.new("StudioSky")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.85
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.74, 0.82, 0.90, 1.0)
    ramp.color_ramp.elements[1].position = 0.42
    ramp.color_ramp.elements[1].color = (0.28, 0.50, 0.78, 1.0)
    nt.links.new(tex_coord.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Color management AgX / balanced exposure
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = -0.35


def add_studio_ground_and_lights(ground_size=1400.0, sun_rot=(0.95, 0.15, -0.65)):
    # Temporary render-only apron ground plane (deleted before GLB export!)
    mesh = bpy.data.meshes.new("_TEMP_Ground")
    bm = bmesh.new()
    s = ground_size * 0.5
    v = [bm.verts.new((-s, -s, -0.02)), bm.verts.new((s, -s, -0.02)),
         bm.verts.new((s, s, -0.02)), bm.verts.new((-s, s, -0.02))]
    bm.faces.new(v)
    bm.to_mesh(mesh)
    bm.free()
    gmat = bpy.data.materials.new("_TEMP_Apron")
    bsdf = gmat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.38, 0.39, 0.40, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.86
    mesh.materials.append(gmat)
    gobj = bpy.data.objects.new("_TEMP_Ground", mesh)
    bpy.context.collection.objects.link(gobj)

    sun_data = bpy.data.lights.new("_TEMP_Sun", type='SUN')
    sun_data.energy = 4.2
    sun_data.color = (1.0, 0.96, 0.90)
    sun_data.angle = math.radians(1.6)
    sun = bpy.data.objects.new("_TEMP_Sun", sun_data)
    sun.rotation_euler = Euler(sun_rot, 'XYZ')
    bpy.context.collection.objects.link(sun)

    fill_data = bpy.data.lights.new("_TEMP_Fill", type='SUN')
    fill_data.energy = 1.05
    fill_data.color = (0.76, 0.86, 1.0)
    fill = bpy.data.objects.new("_TEMP_Fill", fill_data)
    fill.rotation_euler = Euler((1.15, 0.0, sun_rot[2] + math.pi * 0.85), 'XYZ')
    bpy.context.collection.objects.link(fill)
    return [gobj, sun, fill]


def render_cam(path: str, loc, target, lens=35.0):
    cam_data = bpy.data.cameras.new("_TEMP_Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.5
    cam_data.clip_end = 4000.0
    cam = bpy.data.objects.new("_TEMP_Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = cam
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cam_data, do_unlink=True)


def report_and_export(glb_path: str, objs):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    g_min = Vector((1e9, 1e9, 1e9))
    g_max = Vector((-1e9, -1e9, -1e9))
    print(f"\n=== EXPORT REPORT: {os.path.basename(glb_path)} ===")
    for obj in objs:
        me = obj.data
        me.calc_loop_triangles()
        tris = len(me.loop_triangles)
        total_tris += tris
        corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        bmin = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
        bmax = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
        g_min = Vector((min(g_min.x, bmin.x), min(g_min.y, bmin.y), min(g_min.z, bmin.z)))
        g_max = Vector((max(g_max.x, bmax.x), max(g_max.y, bmax.y), max(g_max.z, bmax.z)))
        sz = bmax - bmin
        print(
            f"  Node: {obj.name:24s} | origin=({obj.location.x:7.2f},{obj.location.y:6.2f},{obj.location.z:5.2f}) "
            f"| tris={tris:6d} | size=({sz.x:6.2f}x{sz.y:6.2f}x{sz.z:5.2f} m) "
            f"| z_min={bmin.z:.3f} z_max={bmax.z:.3f}"
        )
    gsz = g_max - g_min
    # Export ONLY the asset objects cleanly
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        use_selection=True,
        export_format='GLB',
        export_yup=True,
        export_apply=True,
        export_materials='EXPORT',
        export_texcoords=True,
        export_normals=True,
        export_image_format='AUTO',
    )
    mb = os.path.getsize(glb_path) / (1024 * 1024)
    packed_imgs = sum(1 for im in bpy.data.images if im.packed_file)
    print(f"  TOTAL tris={total_tris:,} | BBox=({gsz.x:.2f}x{gsz.y:.2f}x{gsz.z:.2f} m) | Z_min={g_min.z:.3f} m | Size={mb:.2f} MB | PackedImgs={packed_imgs}")


def main():
    os.makedirs(RENDER_DIR, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="juanda_tex_") as tex_dir:
        ensure_textures(tex_dir)

        # ---- 1. TERMINAL 1 ----
        clear_scene()
        mats = build_materials(tex_dir)
        t1_objs = build_terminal1(mats)
        report_and_export(os.path.join(BASE_DIR, "terminal1_juanda.glb"), t1_objs)
        print("  AXIS: Airside faces -Y in Blender -> +Z in glTF Y-up | Landside canopy faces +Y -> -Z")
        setup_studio_eevee()
        tmp = add_studio_ground_and_lights(sun_rot=(0.88, 0.12, -0.45))
        render_cam(os.path.join(RENDER_DIR, "t1_airside.png"), loc=(22.0, -225.0, 19.0), target=(0.0, -8.0, 13.5), lens=26.0)
        # Flip sun for landside 3/4 canopy verification!
        tmp[1].rotation_euler = Euler((0.92, -0.15, 2.55), 'XYZ')
        tmp[2].rotation_euler = Euler((1.12, 0.0, -0.55), 'XYZ')
        render_cam(os.path.join(RENDER_DIR, "t1_3q.png"), loc=(182.0, 162.0, 44.0), target=(4.0, 10.0, 11.0), lens=32.0)

        if "--only-t1" in sys.argv:
            return

        # ---- 2. TERMINAL 2 ----
        clear_scene()
        mats = build_materials(tex_dir)
        t2_objs = build_terminal2(mats)
        report_and_export(os.path.join(BASE_DIR, "terminal2_juanda.glb"), t2_objs)
        print("  AXIS: Airside faces +Y in Blender -> -Z in glTF Y-up | Landside faces -Y -> +Z")
        setup_studio_eevee()
        add_studio_ground_and_lights(sun_rot=(0.86, -0.15, 2.45))
        render_cam(os.path.join(RENDER_DIR, "t2_3q.png"), loc=(-168.0, 178.0, 52.0), target=(-12.0, 6.0, 8.5), lens=32.0)

        # ---- 3. LANDMARKS ----
        clear_scene()
        mats = build_materials(tex_dir)
        lm_objs = build_landmarks(mats)
        report_and_export(os.path.join(BASE_DIR, "juanda_landmarks.glb"), lm_objs)

        # ---- 4. GSE PROPS ----
        clear_scene()
        mats = build_materials(tex_dir)
        gse_objs = build_gse_props(mats)
        report_and_export(os.path.join(BASE_DIR, "gse_props.glb"), gse_objs)

        # ---- 5. COMBINED LANDMARKS + GSE VERIFICATION RENDER (render-only staging!) ----
        clear_scene()
        mats = build_materials(tex_dir)
        lm_preview = build_landmarks(mats)
        gse_preview = build_gse_props(mats)
        # Reposition GSE neatly in front of Masjid/Otoritas for crisp 1:1 visual check (NOT exported!)
        for obj in gse_preview:
            obj.location.x = obj.location.x * 1.15 - 125.0
            obj.location.y = -76.0
        setup_studio_eevee()
        add_studio_ground_and_lights(ground_size=1800.0, sun_rot=(0.88, 0.14, -0.52))
        render_cam(os.path.join(RENDER_DIR, "landmarks_3q.png"), loc=(-18.0, -355.0, 82.0), target=(-4.0, -12.0, 8.0), lens=23.0)
        # Tight showcase of Masjid At-Taqwa + Otoritas + ALL 5 GSE props (incl. floodlight head & windsock!)
        render_cam(os.path.join(RENDER_DIR, "landmarks_closeup.png"), loc=(-140.0, -158.0, 16.5), target=(-150.0, -40.0, 9.5), lens=22.0)

        print("\n[DONE] All 4 GLBs and studio renders generated successfully!")


if __name__ == "__main__":
    main()
