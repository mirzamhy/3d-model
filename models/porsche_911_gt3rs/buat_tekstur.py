"""Procedural PBR & Livery Texture Generator for Porsche 911 GT3 RS (992) Weissach Edition.

Generates high-resolution PNG textures in models/porsche_911_gt3rs/textures/:
  - carbon_d.png, carbon_n.png, carbon_r.png : Seamless 2x2 twill Weissach carbon fiber
  - porsche_crest.png                        : Crisp Porsche Stuttgart gold/red/black shield crest
  - gt3rs_side_decal.png                     : Transparent RGBA lower-door black rocker band + bold outlined "GT3 RS" graphic
  - plate_gt3rs.png                          : Custom black/gold Motorfest-style rear plate ("GT3 RS")
  - gauge_992.png                            : Iconic Porsche 992 5-dial cluster with yellow 9,000 RPM central tachometer
  - pcm_screen.png                           : Porsche Track Precision PCM telemetry UI
  - leather_n.png                            : Fine Race-Tex Alcantara & leather pebble normal map
"""
import math
import struct
import zlib
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parent / "textures"


def save_png(path: Path, arr: np.ndarray):
    """Write uint8 RGB or RGBA numpy array to PNG using stdlib zlib + struct."""
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = np.ascontiguousarray(arr, dtype=np.uint8)
    h, w, c = arr.shape
    color_type = 6 if c == 4 else 2

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, color_type, 0, 0, 0)
    raw = b"".join(b"\x00" + arr[y].tobytes() for y in range(h))
    idat = zlib.compress(raw, level=6)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
    path.write_bytes(png)


def make_carbon_2x2_twill(size=1024):
    """Fine motorsport 2x2 twill exposed Weissach carbon fiber albedo, normal, and roughness maps (deep charcoal)."""
    cells = 48  # 3x finer motorsport weave scale (divisible by 4 -> exact seamless 2x2 twill)
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    u = x / size * cells
    v = y / size * cells
    iu = np.floor(u).astype(np.int32)
    iv = np.floor(v).astype(np.int32)
    fu = u - iu
    fv = v - iv

    warp = ((iu + iv) % 4) < 2
    h_warp = np.sin(fu * math.pi) * (0.85 + 0.15 * np.sin(fv * math.pi)) + 0.03 * np.sin(fu * math.tau * 4.0)
    h_weft = np.sin(fv * math.pi) * (0.85 + 0.15 * np.sin(fu * math.pi)) + 0.03 * np.sin(fv * math.tau * 4.0)
    height = np.where(warp, h_warp, h_weft)

    # Rich deep motorsport charcoal-black carbon (never washed-out silver!)
    albedo_val = np.where(warp, 7.0 + 7.5 * h_warp, 12.5 + 11.5 * h_weft)
    albedo_val = np.clip(albedo_val, 5, 28)
    albedo = np.stack([albedo_val * 0.96, albedo_val * 0.98, albedo_val * 1.03], axis=-1)

    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 1.8
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 1.8
    nz = np.ones_like(gx)
    inv = 1.0 / np.sqrt(gx * gx + gy * gy + nz * nz)
    normal = np.stack([(-gx * inv * 0.5 + 0.5) * 255.0, (-gy * inv * 0.5 + 0.5) * 255.0, (nz * inv * 0.5 + 0.5) * 255.0], axis=-1)

    rough_val = np.where(warp, 0.24 - 0.05 * h_warp, 0.30 - 0.06 * h_weft) * 255.0
    rough = np.repeat(np.clip(rough_val, 38, 88)[..., None], 3, axis=-1)

    save_png(OUT / "carbon_d.png", albedo)
    save_png(OUT / "carbon_n.png", normal)
    save_png(OUT / "carbon_r.png", rough)


def _point_in_poly(xx, yy, poly):
    """Vectorized point-in-polygon mask."""
    mask = np.zeros_like(xx, dtype=bool)
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        cond = ((y1 > yy) != (y2 > yy)) & (xx < (x2 - x1) * (yy - y1) / ((y2 - y1) + 1e-12) + x1)
        mask ^= cond
    return mask


def _dist_seg(xx, yy, ax, ay, bx, by):
    """Vectorized Euclidean distance from grid (xx, yy) to line segment (a, b)."""
    vx, vy = bx - ax, by - ay
    l2 = vx * vx + vy * vy + 1e-12
    t = np.clip(((xx - ax) * vx + (yy - ay) * vy) / l2, 0.0, 1.0)
    px, py = ax + t * vx, ay + t * vy
    return np.hypot(xx - px, yy - py)


def _draw_polyline_sdf(xx, yy, pts, closed=False):
    d = np.full_like(xx, 1e9, dtype=np.float32)
    n = len(pts) if closed else len(pts) - 1
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        d = np.minimum(d, _dist_seg(xx, yy, x1, y1, x2, y2))
    return d


def make_porsche_crest(size=256):
    """High-res Porsche Stuttgart coat-of-arms crest (gold shield, red/black stripes, antlers, horse)."""
    img = np.zeros((size, size, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    # Normalize x in [-1, 1], y in [-1, 1] (top = -1, bottom = +1)
    nx = (xx - size * 0.5) / (size * 0.44)
    ny = (yy - size * 0.48) / (size * 0.46)

    # Shield silhouette: flat arched top, gently tapering sides, pointed bottom heraldic tip
    w_at_y = np.where(
        ny < 0.15,
        0.82 - 0.06 * ((ny + 0.92) / 1.07),
        0.76 * np.clip(1.0 - (np.maximum(ny - 0.15, 0.0) / 0.88) ** 1.55, 0.0, 1.0),
    )
    in_shield = (ny >= -0.92) & (ny <= 1.02) & (np.abs(nx) <= w_at_y)
    in_inner = (ny >= -0.84) & (ny <= 0.93) & (np.abs(nx) <= np.maximum(w_at_y - 0.075, 0.0))

    # Gold metallic base
    gold = np.array([218, 178, 72], dtype=np.float32)
    gold_hi = np.array([242, 212, 118], dtype=np.float32)
    grad = np.clip(0.5 - 0.35 * nx - 0.25 * ny, 0.0, 1.0)
    col_gold = (gold * (1 - grad[..., None]) + gold_hi * grad[..., None]).astype(np.uint8)

    img[in_shield, :3] = col_gold[in_shield]
    img[in_shield, 3] = 255

    # Dark gold/black inner border groove
    border = in_shield & (~in_inner)
    img[border & (np.abs(nx) > w_at_y - 0.032), :3] = (46, 36, 16)

    # Top header banner ("PORSCHE" dark recessed gold bar)
    top_bar = in_inner & (ny < -0.58)
    img[top_bar, :3] = (196, 156, 56)
    img[in_inner & (ny >= -0.58) & (ny < -0.53), :3] = (24, 20, 14)

    # Four heraldic quadrants below header (y > -0.53)
    quad_area = in_inner & (ny >= -0.53)
    q_tr = quad_area & (nx >= 0) & (ny < 0.14)   # Top-right: Red & Black horizontal stripes
    q_bl = quad_area & (nx < 0) & (ny >= 0.14)   # Bottom-left: Red & Black horizontal stripes
    q_tl = quad_area & (nx < 0) & (ny < 0.14)    # Top-left: Gold with black stag antlers
    q_br = quad_area & (nx >= 0) & (ny >= 0.14)  # Bottom-right: Gold with black stag antlers

    stripe_idx = np.floor((ny + 0.53) / 0.134).astype(np.int32)
    is_red = (stripe_idx % 2) == 0
    for q in (q_tr, q_bl):
        img[q & is_red, :3] = (182, 22, 26)
        img[q & (~is_red), :3] = (18, 18, 22)

    # Stylized black antlers in TL and BR gold quadrants
    for q, cx_a, cy_a in ((q_tl, -0.36, -0.20), (q_br, 0.34, 0.44)):
        for dy_bar in (-0.16, 0.0, 0.16):
            bar = q & (np.abs(ny - (cy_a + dy_bar)) < 0.036) & (np.abs(nx - cx_a) < 0.28)
            img[bar, :3] = (22, 20, 18)

    # Center gold cross divider lines
    img[quad_area & ((np.abs(nx) < 0.035) | (np.abs(ny - 0.14) < 0.035)), :3] = (210, 170, 68)

    # Center Stuttgart inner gold escutcheon + prancing black stallion silhouette
    w_ctr = np.where(ny < 0.25, 0.25, 0.25 * np.clip(1.0 - (np.maximum(ny - 0.25, 0.0) / 0.25) ** 1.4, 0.0, 1.0))
    in_ctr = (ny >= -0.18) & (ny <= 0.48) & (np.abs(nx) <= w_ctr)
    in_ctr_b = (ny >= -0.21) & (ny <= 0.51) & (np.abs(nx) <= w_ctr + 0.032)
    img[in_ctr_b, :3] = (28, 22, 12)
    img[in_ctr, :3] = col_gold[in_ctr]

    # Stylized prancing black stallion silhouette inside center escutcheon
    horse_poly = [
        (-0.08, -0.06), (-0.02, -0.11), (0.04, -0.07), (0.01, 0.02),
        (0.11, 0.05), (0.14, 0.18), (0.09, 0.33), (0.03, 0.34),
        (0.05, 0.20), (-0.03, 0.18), (-0.08, 0.30), (-0.13, 0.26),
        (-0.07, 0.10), (-0.14, 0.02),
    ]
    horse_mask = in_ctr & _point_in_poly(nx, ny, horse_poly)
    img[horse_mask, :3] = (14, 14, 16)

    save_png(OUT / "porsche_crest.png", img)


def make_gt3rs_side_decal(w=2048, h=384):
    """Crisp transparent RGBA Porsche 992 GT3 RS lower-door decal:
    Black horizontal rocker band + iconic bold slanted outlined 'GT3 RS' lettering
    (hollow/transparent interior so the car's Shark Blue or custom paint shines right through!).
    Matches 01_side_crop.png & 02_front34_crop.png!
    """
    img = np.zeros((h, w, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    # Normalized decal coordinates: u in [0, 1] left-to-right, v in [0, 1] bottom-to-top
    # Note: image row y=0 is TOP (v=1), row y=h-1 is BOTTOM (v=0)
    u = xx / float(w)
    v = 1.0 - yy / float(h)

    # 1. Solid matte-black rocker horizontal stripe along lower 42% of decal (v in [0.06, 0.44])
    band = (v >= 0.06) & (v <= 0.44) & (u >= 0.015) & (u <= 0.985)
    img[band, :3] = (10, 11, 13)
    img[band, 3] = 255

    # Italic shear transform for crisp motorsport typography (slant right by ~22 deg)
    # Work in letter coordinate space (lx, ly) where ly in [0, 1] spans v in [0.14, 0.86]
    ly = (v - 0.14) / 0.72
    shear = 0.058 * (ly - 0.5)
    lx = u - shear

    # Define crisp geometric vector strokes for "G", "T", "3", "R", "S"
    # Each letter lives in its own local box (x0, x1), mapped to normalized [0, 1] x [0, 1]
    # Note: In 01_side_crop.png, "GT3" is bold wide & slightly taller, "RS" is sleek italic outlined right beside it!
    glyph_strokes = {
        "G": [
            # Rounded wide racing G outer C-arc + horizontal crossbar
            [(0.92, 0.82), (0.82, 0.94), (0.30, 0.94), (0.10, 0.76), (0.08, 0.26), (0.24, 0.06), (0.84, 0.06), (0.94, 0.24), (0.94, 0.48), (0.50, 0.48)],
        ],
        "T": [
            [(0.04, 0.90), (0.96, 0.90)],
            [(0.50, 0.90), (0.50, 0.06)],
        ],
        "3": [
            [(0.12, 0.86), (0.26, 0.94), (0.80, 0.94), (0.92, 0.80), (0.90, 0.58), (0.76, 0.50), (0.34, 0.50)],
            [(0.76, 0.50), (0.94, 0.38), (0.94, 0.18), (0.80, 0.06), (0.24, 0.06), (0.10, 0.18)],
        ],
        "R": [
            [(0.12, 0.06), (0.12, 0.92), (0.74, 0.92), (0.92, 0.78), (0.92, 0.58), (0.74, 0.46), (0.12, 0.46)],
            [(0.58, 0.46), (0.92, 0.06)],
        ],
        "S": [
            [(0.90, 0.82), (0.76, 0.94), (0.24, 0.94), (0.10, 0.80), (0.12, 0.58), (0.28, 0.50), (0.74, 0.46), (0.92, 0.34), (0.92, 0.16), (0.76, 0.06), (0.22, 0.06), (0.08, 0.18)],
        ],
    }

    # Horizontal slots for "G  T  3  R  S" across u in [0.09, 0.91]
    layout = [
        ("G", 0.095, 0.255, 0.115, 0.062),  # (char, x0, x1, outer_rad, inner_hollow_rad)
        ("T", 0.275, 0.415, 0.115, 0.060),
        ("3", 0.432, 0.575, 0.112, 0.058),
        ("R", 0.602, 0.748, 0.100, 0.054),
        ("S", 0.768, 0.908, 0.100, 0.054),
    ]

    # Compute combined SDF in aspect-corrected glyph space so stroke thickness is uniform in X and Y!
    aspect = float(w) / float(h)  # ~5.33
    letter_outer = np.zeros((h, w), dtype=bool)
    letter_hollow = np.zeros((h, w), dtype=bool)

    for ch, x0, x1, r_out, r_in in layout:
        gw = x1 - x0
        # Map into pixel-isotropic units relative to glyph height
        gx = (lx - x0) / gw
        gy = ly
        # Scale x by (gw * aspect / 0.72) so distance is truly isotropic in pixels!
        sx = gw * aspect / 0.72
        d_min = np.full((h, w), 1e9, dtype=np.float32)
        for stroke in glyph_strokes[ch]:
            pts_iso = [(px * sx, py) for px, py in stroke]
            d_min = np.minimum(d_min, _draw_polyline_sdf(gx * sx, gy, pts_iso, closed=False))
        letter_outer |= (d_min <= r_out)
        letter_hollow |= (d_min <= r_in)

    # Clear the black rocker stripe inside the hollow letter core so paint shows through!
    # Outer thick black outline around letters
    img[letter_outer, :3] = (10, 11, 13)
    img[letter_outer, 3] = 255
    # Hollow interior becomes transparent -> exact Shark Blue body paint shows through cleanly!
    img[letter_hollow, 3] = 0

    save_png(OUT / "gt3rs_side_decal.png", img)


# Minimal crisp 5x7 bitmap font for plate & cluster text
FONT5X7 = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10001", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "W": ["10001", "10001", "10001", "10101", "11011", "10001", "10001"],
    " ": ["00000"] * 7,
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
}


def draw_text(img, text, cx, cy, scale_x, scale_y, col):
    h, w = img.shape[:2]
    char_w = 6 * scale_x
    total_w = len(text) * char_w - scale_x
    x0 = int(cx - total_w // 2)
    y0 = int(cy - 7 * scale_y // 2)
    for idx, ch in enumerate(text):
        glyph = FONT5X7.get(ch.upper(), FONT5X7[" "])
        gx0 = x0 + idx * char_w
        for r, row in enumerate(glyph):
            for c, val in enumerate(row):
                if val == "1":
                    yy0 = max(0, y0 + r * scale_y)
                    yy1 = min(h, y0 + (r + 1) * scale_y)
                    xx0 = max(0, gx0 + c * scale_x)
                    xx1 = min(w, gx0 + (c + 1) * scale_x)
                    img[yy0:yy1, xx0:xx1, :3] = col


def make_license_plate(w=640, h=320):
    """Motorfest-inspired black & yellow racing plate matching reference 05_rear_crop.png."""
    img = np.full((h, w, 3), (18, 19, 22), dtype=np.uint8)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    # Diagonal racing yellow side slashes (kept cleanly on outer flanks so top/bottom text never overlaps)
    left_slash = (xx < 92 + 0.28 * (h - yy)) & (xx > 18) & (yy > 18) & (yy < h - 18)
    right_slash = (xx > w - 92 - 0.28 * yy) & (xx < w - 18) & (yy > 18) & (yy < h - 18)
    stripes = ((xx + yy * 0.7) % 36) < 22
    img[(left_slash | right_slash) & stripes] = (242, 196, 22)
    img[(left_slash | right_slash) & (~stripes)] = (196, 152, 16)

    # Central crisp dark plaque for lettering
    img[66:252, 92:548] = (14, 15, 18)
    img[62:66, 92:548] = img[252:256, 92:548] = (242, 196, 22)

    # Outer border
    img[:10, :] = img[-10:, :] = img[:, :10] = img[:, -10:] = (28, 30, 34)

    draw_text(img, "WEISSACH 992", 320, 40, 3, 3, (238, 240, 244))
    draw_text(img, "GT3 RS", 320, 158, 12, 14, (246, 248, 250))
    draw_text(img, "MOTORFEST", 320, 286, 3, 3, (242, 196, 22))

    # Mounting bolts
    for bx, by in ((112, 42), (528, 42)):
        d = np.hypot(xx - bx, yy - by)
        img[d < 10] = (155, 160, 168)
        img[d < 5] = (34, 38, 44)
    save_png(OUT / "plate_gt3rs.png", img)


def make_gauge_992(w=1024, h=256):
    """Porsche 992 GT3 RS iconic 5-dial cluster: central analog 9,000 RPM tach + flanking track TFTs."""
    img = np.full((h, w, 3), (8, 9, 12), dtype=np.uint8)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    # Central large tachometer (cx=512, cy=130, r=104)
    cx, cy = 512.0, 130.0
    d = np.hypot(xx - cx, yy - cy)
    ang = np.degrees(np.arctan2(yy - cy, xx - cx))  # -180..180
    img[(d > 98) & (d < 105)] = (175, 182, 192)  # brushed silver bezel
    img[d <= 98] = (16, 17, 21)
    # Redline arc (9,000-10,000 RPM on right side: ang in [-15..+42])
    red_arc = (d > 76) & (d < 93) & (ang > -18) & (ang < 38)
    img[red_arc] = (232, 26, 32)
    # Tick marks around dial
    for k in range(11):
        a_rad = math.radians(145.0 + k * 25.0)
        p0 = (cx + math.cos(a_rad) * 74, cy + math.sin(a_rad) * 74)
        p1 = (cx + math.cos(a_rad) * 92, cy + math.sin(a_rad) * 92)
        dt = _dist_seg(xx, yy, p0[0], p0[1], p1[0], p1[1])
        img[dt < 2.2] = (236, 240, 245) if k < 9 else (240, 32, 36)
    # Yellow tach needle pointing to ~7,600 RPM
    na = math.radians(-35.0)
    dn = _dist_seg(xx, yy, cx, cy, cx + math.cos(na) * 84, cy + math.sin(na) * 84)
    img[dn < 3.0] = (248, 205, 28)
    img[d < 12] = (42, 46, 54)
    draw_text(img, "GT3 RS", 512, 188, 2, 2, (238, 242, 248))
    draw_text(img, "4", 512, 152, 4, 4, (248, 205, 28))

    # Flanking digital displays (left: speed & tire temp, right: DRS & aero downforce)
    for scx in (270, 754):
        ds = np.hypot(xx - scx, yy - 130.0)
        img[(ds > 76) & (ds < 81)] = (92, 98, 110)
        img[ds <= 76] = (12, 14, 20)
    draw_text(img, "218", 270, 122, 5, 6, (238, 244, 250))
    draw_text(img, "KMH", 270, 166, 2, 2, (112, 128, 148))
    draw_text(img, "DRS", 754, 108, 4, 4, (36, 178, 250))
    draw_text(img, "TRACK", 754, 154, 3, 3, (242, 192, 34))

    # Outer dials (oil temp / lap timer)
    for ocx in (106, 918):
        do = np.hypot(xx - ocx, yy - 134.0)
        img[(do > 58) & (do < 62)] = (80, 86, 96)
        img[do <= 58] = (12, 14, 18)
    draw_text(img, "94C", 106, 134, 3, 3, (230, 236, 242))
    draw_text(img, "6.49", 918, 134, 3, 3, (248, 205, 28))

    save_png(OUT / "gauge_992.png", img)


def make_pcm_screen(w=512, h=256):
    """Porsche 992 PCM Track Precision telemetry touchscreen."""
    img = np.full((h, w, 3), (10, 12, 16), dtype=np.uint8)
    img[:34, :] = (20, 24, 32)
    img[34:38, :] = (26, 148, 236)  # Shark Blue accent header!
    draw_text(img, "GT3 RS TRACK", 172, 17, 3, 3, (238, 244, 250))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.hypot(xx - 132, yy - 148)
    img[(d > 68) & (d < 72)] = (72, 82, 98)
    img[(d > 34) & (d < 37)] = (44, 52, 64)
    img[np.hypot(xx - 154, yy - 132) < 8] = (26, 158, 246)
    for idx, (val, col) in enumerate(((165, (26, 158, 246)), (142, (248, 202, 28)), (178, (235, 38, 44)))):
        y0 = 76 + idx * 52
        img[y0:y0 + 18, 256:468] = (28, 32, 40)
        img[y0:y0 + 18, 256:256 + val] = col
    save_png(OUT / "pcm_screen.png", img)


def make_leather_normal(size=256):
    """Fine Race-Tex Alcantara & Porsche leather grain normal map."""
    rng = np.random.default_rng(992)
    hmap = rng.uniform(0.0, 1.0, (size, size)).astype(np.float32)
    for _ in range(2):
        hmap = (
            hmap
            + np.roll(hmap, 1, 0) + np.roll(hmap, -1, 0)
            + np.roll(hmap, 1, 1) + np.roll(hmap, -1, 1)
        ) / 5.0
    gx = (np.roll(hmap, -1, 1) - np.roll(hmap, 1, 1)) * 3.5
    gy = (np.roll(hmap, -1, 0) - np.roll(hmap, 1, 0)) * 3.5
    inv = 1.0 / np.sqrt(gx * gx + gy * gy + 1.0)
    nrm = np.stack([(-gx * inv * 0.5 + 0.5) * 255.0, (-gy * inv * 0.5 + 0.5) * 255.0, (inv * 0.5 + 0.5) * 255.0], axis=-1)
    save_png(OUT / "leather_n.png", nrm)


def build_all():
    make_carbon_2x2_twill()
    make_porsche_crest()
    make_gt3rs_side_decal()
    make_license_plate()
    make_gauge_992()
    make_pcm_screen()
    make_leather_normal()
    print(f"Generated 9 procedural PBR & livery textures in {OUT}")


if __name__ == "__main__":
    build_all()
