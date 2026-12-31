"""Generate tekstur PBR & livery prosedural untuk Nissan Skyline GT-R (BNR34 V-Spec) v2."""
import os
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent / "textures"

def _font(size, bold=True):
    cands = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/calibrib.ttf",
        "C:/Windows/Fonts/consolab.ttf",
    ]
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def build_all():
    OUT.mkdir(exist_ok=True)

    # 1. 2x2 Twill Carbon Fiber (albedo + normal)
    N = 256
    y, x = np.mgrid[0:N, 0:N]
    cell = 16
    ix = (x // cell) % 4
    iy = (y // cell) % 4
    warp = ((ix + iy) % 4) < 2
    u = (x % cell) / cell
    v = (y % cell) / cell
    shade = np.where(warp, 0.80 + 0.20 * np.sin(np.pi * u), 0.65 + 0.20 * np.sin(np.pi * v))
    alb = np.stack([shade * 34, shade * 36, shade * 40], axis=-1).clip(0, 255).astype(np.uint8)
    Image.fromarray(alb).save(OUT / "carbon_albedo.png")

    nx = np.where(warp, np.cos(np.pi * u) * 0.35, 0.0)
    ny = np.where(warp, 0.0, np.cos(np.pi * v) * 0.35)
    nz = np.sqrt(np.clip(1.0 - nx**2 - ny**2, 0.1, 1.0))
    nrm = np.stack([(nx*0.5+0.5)*255, (ny*0.5+0.5)*255, (nz*0.5+0.5)*255], axis=-1).clip(0, 255).astype(np.uint8)
    Image.fromarray(nrm).save(OUT / "carbon_normal.png")

    # 2. Plat nomor JDM BNR34 (putih hijau khas Jepang: "横浜 300 / に 34-86" -> pakai angka & huruf bersih)
    im = Image.new("RGB", (640, 320), (242, 244, 240))
    d = ImageDraw.Draw(im)
    d.rectangle([8, 8, 631, 311], outline=(42, 92, 54), width=6)
    # Baut plat atas
    for bx in (155, 485):
        d.ellipse([bx-12, 34, bx+12, 58], fill=(165, 170, 175), outline=(90, 95, 100), width=2)
    f_top = _font(50, True)
    f_big = _font(124, True)
    d.text((220, 28), "BNR 34", fill=(28, 92, 48), font=f_top)
    d.text((64, 128), "GT-R  34", fill=(22, 86, 44), font=f_big)
    im.save(OUT / "plate_r34.png")

    # 3. Emblem GT-R (merah + perak ikonik R34)
    em = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    de = ImageDraw.Draw(em)
    de.rounded_rectangle([12, 12, 244, 244], radius=18, fill=(22, 24, 28, 255), outline=(215, 220, 226, 255), width=8)
    de.text((34, 16), "GT", fill=(232, 236, 242, 255), font=_font(112, True))
    de.text((54, 104), "R", fill=(215, 22, 28, 255), font=_font(132, True))
    em.save(OUT / "badge_gtr.png")

    # 4. Layar MFD (Multi-Function Display) khas dasbor atas Skyline R34 GT-R!
    mfd = Image.new("RGB", (512, 320), (8, 16, 28))
    dm = ImageDraw.Draw(mfd)
    dm.rectangle([10, 10, 501, 309], outline=(48, 180, 255), width=4)
    dm.rectangle([16, 16, 495, 58], fill=(18, 56, 110))
    dm.text((28, 22), "NISSAN GT-R  MFD  TELEMETRY", fill=(220, 242, 255), font=_font(26, True))
    labels = [("BOOST", "1.15", "bar", 0.78, (50, 225, 255)),
              ("OIL TEMP", "92", "C", 0.62, (90, 240, 140)),
              ("WATER", "84", "C", 0.56, (90, 240, 140)),
              ("TORQUE", "42%", "ATTESA", 0.42, (255, 195, 45))]
    for idx, (lbl, val, unit, frac, col) in enumerate(labels):
        y0 = 78 + idx * 56
        dm.text((28, y0), lbl, fill=(155, 195, 230), font=_font(20, True))
        dm.rectangle([155, y0+4, 385, y0+30], fill=(20, 32, 48), outline=(55, 95, 135), width=2)
        dm.rectangle([158, y0+7, int(158 + 224*frac), y0+27], fill=col)
        dm.text((398, y0-2), f"{val} {unit}", fill=(240, 248, 255), font=_font(20, True))
    mfd.save(OUT / "mfd_r34.png")

    # 5. Klaster instrumen R34 (Tachometer 10.000 RPM tengah + Speedometer 300 km/h)
    cl = Image.new("RGB", (768, 256), (14, 16, 20))
    dc = ImageDraw.Draw(cl)
    for cx, r, title, redline in ((165, 95, "300 km/h", False), (384, 110, "x1000 RPM", True), (603, 95, "FUEL/TEMP", False)):
        dc.ellipse([cx-r, 128-r, cx+r, 128+r], fill=(22, 24, 28), outline=(185, 192, 200), width=4)
        for a_deg in range(-210, 35, 15):
            rad = np.radians(a_deg)
            col = (230, 35, 30) if (redline and a_deg > -15) else (235, 240, 245)
            dc.line([cx + np.cos(rad)*(r-18), 128 + np.sin(rad)*(r-18), cx + np.cos(rad)*(r-6), 128 + np.sin(rad)*(r-6)], fill=col, width=3)
        # Jarum oranye khas GT-R
        ang = np.radians(-130 if not redline else -95)
        dc.line([cx, 128, cx + np.cos(ang)*(r-22), 128 + np.sin(ang)*(r-22)], fill=(255, 95, 25), width=5)
        dc.ellipse([cx-10, 118, cx+10, 138], fill=(200, 205, 210))
        dc.text((cx-46, 152), title, fill=(210, 215, 225), font=_font(16, True))
    cl.save(OUT / "cluster_r34.png")

    print(f"Generated 6 procedural PBR textures in {OUT}")

if __name__ == "__main__":
    build_all()
