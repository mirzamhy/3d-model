"""
Fetch real high-resolution Esri World Imagery satellite orthophotos for Juanda International Airport:
1. Full airport overview (z=15) -> sat_juanda_overview.jpg
2. 4 high-resolution zone close-ups (z=17, ~1.2 m/pixel) -> satellite/*.jpg + sat_juanda_zones.jpg (2x2 sheet)
"""
import io
import math
import os
import time
import urllib.request
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
SAT_DIR = os.path.join(OUT_DIR, "satellite")
UA = "3DStudioLabResearch/1.0 (https://github.com; educational 3d reference study)"


def latlon_to_tile(lat, lon, z):
    n = 2 ** z
    x = (lon + 180.0) / 360.0 * n
    y = (1.0 - math.log(math.tan(math.radians(lat)) + 1.0 / math.cos(math.radians(lat))) / math.pi) / 2.0 * n
    return int(x), int(y)


def fetch_tile(z, x, y):
    url = f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=15) as r:
        return Image.open(io.BytesIO(r.read())).convert("RGB")


def get_font(size):
    for p in [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def stitch_range(z, x0, x1, y0, y1):
    w = (x1 - x0 + 1) * 256
    h = (y1 - y0 + 1) * 256
    canvas = Image.new("RGB", (w, h), (20, 26, 32))
    ok = 0
    for ix, x in enumerate(range(x0, x1 + 1)):
        for iy, y in enumerate(range(y0, y1 + 1)):
            try:
                tile = fetch_tile(z, x, y)
                canvas.paste(tile, (ix * 256, iy * 256))
                ok += 1
                time.sleep(0.08)
            except Exception as e:
                print(f"  tile fail z={z} x={x} y={y}: {e}")
    return canvas, ok


def main():
    os.makedirs(SAT_DIR, exist_ok=True)
    f_lbl = get_font(18)

    # 1. Full Airport Overview (z=15)
    # lat [-7.390, -7.370], lon [112.766, 112.808]
    z_ov = 15
    x0, y0 = latlon_to_tile(-7.370, 112.766, z_ov)
    x1, y1 = latlon_to_tile(-7.390, 112.808, z_ov)
    print(f"Fetching overview z={z_ov}: x=[{x0}..{x1}] y=[{y0}..{y1}] ({(x1-x0+1)*(y1-y0+1)} tiles)")
    ov, ok = stitch_range(z_ov, x0, x1, y0, y1)
    # Resize cleanly to max 1800px wide
    if ov.width > 1800:
        ov = ov.resize((1800, int(ov.height * 1800 / ov.width)), Image.LANCZOS)
    ov_path = os.path.join(OUT_DIR, "sat_juanda_overview.jpg")
    ov.save(ov_path, quality=88)
    print(f"Saved {ov_path} ({ok} tiles, {ov.width}x{ov.height})")

    # 2. Four z=17 high-res zone close-ups (~1.2 m/pixel!)
    zones = [
        ("zoneA_T1_NorthApron", "Zone A: Terminal 1 + North Apron + Masjid At-Taqwa", -7.3755, 112.7945, 2, 1),
        ("zoneB_T2_SouthApron", "Zone B: Terminal 2 + South Apron + Garbarata", -7.3832, 112.7775, 2, 1),
        ("zoneC_ATC_Cargo", "Zone C: ATC Tower (63 m) + Otoritas + Cargo Apron", -7.3748, 112.7875, 1, 1),
        ("zoneD_RWY28_Radar", "Zone D: Runway 28 Threshold + Taxiways + Gedung Radar", -7.3795, 112.8000, 1, 1),
    ]

    z_hi = 17
    zone_imgs = []
    for key, label, lat, lon, hx, hy in zones:
        cx, cy = latlon_to_tile(lat, lon, z_hi)
        print(f"Fetching {key} z={z_hi}: x=[{cx-hx}..{cx+hx}] y=[{cy-hy}..{cy+hy}]")
        im, ok_z = stitch_range(z_hi, cx - hx, cx + hx, cy - hy, cy + hy)
        out_p = os.path.join(SAT_DIR, f"{key}.jpg")
        im.save(out_p, quality=88)
        print(f"  Saved {out_p} ({ok_z} tiles, {im.width}x{im.height})")
        zone_imgs.append((im, label))

    # Stitch labeled 2x2 sheet (1600x1200)
    W, H = 1600, 1200
    cw, ch = W // 2, H // 2
    sheet = Image.new("RGB", (W, H), (12, 16, 22))
    draw = ImageDraw.Draw(sheet)
    for i, (im, label) in enumerate(zone_imgs):
        # Cover crop cleanly to cell
        sr = im.width / im.height
        dr = cw / ch
        if sr > dr:
            nw = int(im.height * dr)
            x_c = (im.width - nw) // 2
            im_c = im.crop((x_c, 0, x_c + nw, im.height))
        else:
            nh = int(im.width / dr)
            y_c = (im.height - nh) // 2
            im_c = im.crop((0, y_c, im.width, y_c + nh))
        im_c = im_c.resize((cw - 4, ch - 4), Image.LANCZOS)
        px = (i % 2) * cw + 2
        py = (i // 2) * ch + 2
        sheet.paste(im_c, (px, py))
        draw.rectangle([px, py, px + cw - 4, py + 34], fill=(10, 14, 20))
        draw.text((px + 12, py + 7), label, fill=(238, 245, 252), font=f_lbl)

    sheet_path = os.path.join(OUT_DIR, "sat_juanda_zones.jpg")
    sheet.save(sheet_path, quality=88)
    print(f"Saved {sheet_path}")


if __name__ == "__main__":
    main()
