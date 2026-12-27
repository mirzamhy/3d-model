"""Pure-NumPy procedural PBR texture generator for Toyota GR86 Custom Widebody (zero external image deps).

Generates calibrated PNGs in models/toyota_gr86_custom/textures/:
  - carbon_d.png, carbon_n.png, carbon_r.png  : 2x2 twill carbon fiber (albedo, tangent normal, anisotropic roughness)
  - burnt_ti_d.png                            : Heat-blued iridescent titanium exhaust gradient
  - plate_gr86.png                            : Crisp custom plate ("DD 86 GR" / "GR 86 CUSTOM")
  - gauge_cluster.png                         : Glowing GR86 Track Mode digital tachometer & shift lights
  - infotainment.png                          : GR86 center touchscreen telemetry UI
  - leather_n.png                             : Subtle automotive leather / Alcantara grain normal map
"""
import math
import struct
import zlib
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parent / "textures"


def save_png(path: Path, arr: np.ndarray):
    """Write uint8 RGB or RGBA numpy array to PNG using only stdlib zlib + struct."""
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


def make_carbon_2x2_twill(size=512):
    """Generate crisp tileable 2x2 twill carbon fiber albedo, normal, and roughness maps."""
    cells = 16  # 16 weave cells across tile (divisible by 4 -> exact seamless 2x2 twill)
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    u = x / size * cells
    v = y / size * cells
    iu = np.floor(u).astype(np.int32)
    iv = np.floor(v).astype(np.int32)
    fu = u - iu
    fv = v - iv

    # 2x2 twill pattern: warp on top when (iu + iv) % 4 in {0, 1}
    warp = ((iu + iv) % 4) < 2

    # Height profile of curved carbon tows + subtle filament micro-grooves
    h_warp = np.sin(fu * math.pi) * (0.85 + 0.15 * np.sin(fv * math.pi)) + 0.04 * np.sin(fu * math.tau * 6.0)
    h_weft = np.sin(fv * math.pi) * (0.85 + 0.15 * np.sin(fu * math.pi)) + 0.04 * np.sin(fv * math.tau * 6.0)
    height = np.where(warp, h_warp, h_weft)

    # Subtle fiber sheen contrast between warp (dark gunmetal) and weft (lighter charcoal silver)
    albedo_val = np.where(warp, 22.0 + 18.0 * h_warp, 34.0 + 26.0 * h_weft)
    albedo_val = np.clip(albedo_val, 14, 72)
    albedo = np.stack([albedo_val * 0.96, albedo_val * 0.98, albedo_val * 1.02], axis=-1)

    # Tangent-space normal from finite differences
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 2.4
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 2.4
    nz = np.ones_like(gx)
    inv = 1.0 / np.sqrt(gx * gx + gy * gy + nz * nz)
    nx, ny, nz = -gx * inv, -gy * inv, nz * inv
    normal = np.stack([(nx * 0.5 + 0.5) * 255.0, (ny * 0.5 + 0.5) * 255.0, (nz * 0.5 + 0.5) * 255.0], axis=-1)

    # Roughness: glossy clearcoat over directional weave contrast (0.16..0.30)
    rough_val = np.where(warp, 0.24 - 0.06 * h_warp, 0.28 - 0.08 * h_weft) * 255.0
    rough = np.repeat(np.clip(rough_val, 35, 85)[..., None], 3, axis=-1)

    save_png(OUT / "carbon_d.png", albedo)
    save_png(OUT / "carbon_n.png", normal)
    save_png(OUT / "carbon_r.png", rough)


def make_burnt_titanium(w=512, h=128):
    """Iridescent heat-blued titanium gradient along V (0=inner pipe stainless -> 1=tip deep cobalt blue)."""
    t = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    stops_t = np.array([0.00, 0.45, 0.62, 0.74, 0.86, 0.96, 1.00])
    stops_rgb = np.array([
        [188, 192, 198],  # brushed titanium silver
        [182, 178, 170],  # warm raw titanium
        [208, 165, 102],  # straw gold heat zone
        [152, 82,  168],  # violet-magenta transition
        [44,  92,  228],  # electric cobalt blue
        [26,  148, 240],  # bright cyan-blue lip
        [36,  68,  180],  # outer rolled edge blue
    ], dtype=np.float32)

    img = np.zeros((h, w, 3), dtype=np.float32)
    for ch in range(3):
        col = np.interp(t[:, 0], stops_t, stops_rgb[:, ch])
        img[:, :, ch] = col[:, None]

    # Subtle brushed circumferential metallic streaks
    rng = np.random.default_rng(86)
    noise = rng.normal(0.0, 4.0, (h, w, 1))
    streak = np.sin(np.linspace(0, math.tau * 24, h))[:, None, None] * 3.5
    img = np.clip(img + noise + streak, 0, 255)
    save_png(OUT / "burnt_ti_d.png", img)


# Minimal 5x7 crisp bitmap font for license plate & gauge digits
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
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "M": ["10001", "11011", "10101", "10001", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    " ": ["00000"] * 7,
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
}


def draw_text(img, text, cx, cy, scale_x, scale_y, col):
    h, w, _ = img.shape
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
                    img[yy0:yy1, xx0:xx1] = col


def make_license_plate(w=640, h=320):
    """Crisp Japanese/Custom style white metal plate: GR 86 / CUSTOM."""
    img = np.full((h, w, 3), 240, dtype=np.uint8)
    # Dark outer border & subtle inner embossed frame
    img[:10, :] = img[-10:, :] = img[:, :10] = img[:, -10:] = (24, 26, 30)
    img[16:22, 16:-16] = img[-22:-16, 16:-16] = img[16:-16, 16:22] = img[16:-16, -22:-16] = (46, 50, 56)
    # Red GR accent stripe at top-left
    img[28:46, 36:115] = (210, 26, 34)
    draw_text(img, "GR", 76, 37, 2, 2, (245, 245, 245))
    draw_text(img, "86 TRACK SPEC", 355, 58, 4, 4, (50, 54, 62))
    # Main big plate characters
    draw_text(img, "GR 86", 320, 185, 16, 18, (18, 20, 24))
    draw_text(img, "12.26", 320, 282, 4, 4, (65, 70, 78))
    # Mounting bolt holes
    yy, xx = np.mgrid[0:h, 0:w]
    for bx, by in ((110, 58), (530, 58)):
        d = np.hypot(xx - bx, yy - by)
        img[d < 11] = (145, 150, 158)
        img[d < 6] = (40, 44, 50)
    save_png(OUT / "plate_gr86.png", img)


def make_gauge_cluster(w=768, h=256):
    """Glowing GR86 Track Mode digital tachometer + digital speedo + redline shift bar."""
    img = np.full((h, w, 3), (8, 10, 14), dtype=np.uint8)
    # Horizontal track-mode RPM bar across top
    for i in range(44):
        x0 = 96 + i * 13
        x1 = x0 + 9
        if i < 28:
            col = (225, 232, 242)
        elif i < 36:
            col = (245, 155, 22)
        else:
            col = (235, 28, 36)
        bh = 22 + int(24 * (i / 44.0) ** 1.3)
        img[90 - bh:90, x0:x1] = col
    # Center big speed & gear readout
    draw_text(img, "3", 384, 152, 8, 9, (242, 38, 44))
    draw_text(img, "128", 215, 168, 6, 7, (238, 244, 250))
    draw_text(img, "KMH", 215, 212, 3, 3, (120, 130, 145))
    draw_text(img, "TRACK", 565, 152, 4, 4, (242, 42, 46))
    draw_text(img, "7400", 565, 198, 4, 4, (235, 180, 38))
    save_png(OUT / "gauge_cluster.png", img)


def make_infotainment(w=512, h=256):
    """GR86 center touchscreen telemetry / G-force & boost monitor."""
    img = np.full((h, w, 3), (12, 14, 19), dtype=np.uint8)
    # Header bar
    img[:34, :] = (24, 26, 34)
    img[34:38, :] = (210, 26, 36)
    draw_text(img, "GR TELEMETRY", 165, 17, 3, 3, (238, 242, 248))
    # G-force circle left
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot(xx - 135, yy - 148)
    img[(d > 68) & (d < 72)] = (75, 84, 98)
    img[(d > 34) & (d < 37)] = (48, 54, 65)
    img[np.hypot(xx - 152, yy - 135) < 8] = (240, 38, 42)
    # Telemetry bars right
    for idx, (val, col) in enumerate(((150, (238, 42, 44)), (120, (245, 160, 25)), (175, (48, 175, 245)))):
        y0 = 76 + idx * 52
        img[y0:y0 + 18, 260:460] = (30, 34, 42)
        img[y0:y0 + 18, 260:260 + val] = col
    save_png(OUT / "infotainment.png", img)


def make_leather_normal(size=256):
    """Subtle fine leather/Alcantara pebble grain normal map."""
    rng = np.random.default_rng(2026)
    hmap = rng.uniform(0.0, 1.0, (size, size)).astype(np.float32)
    # Two-pass box blur for soft leather pebble grain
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
    make_burnt_titanium()
    make_license_plate()
    make_gauge_cluster()
    make_infotainment()
    make_leather_normal()
    print(f"Generated 8 procedural PBR textures in {OUT}")


if __name__ == "__main__":
    build_all()
