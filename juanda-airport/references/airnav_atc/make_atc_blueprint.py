"""
Generate measured CAD-style architectural elevation & plan blueprint for
AirNav Indonesia Surabaya — Juanda ATC Tower (63 m) at WARR/SUB,
calibrated directly from File:ATC Juanda.jpg (03_Tower.jpg), Juanda1.jpg (04_Tower.jpg),
and Esri z=19 satellite imagery (sat_z19_atc_tower_aob.jpg & sat_z19_gedung_radar.jpg).
"""
import math
import os
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_PNG = os.path.join(OUT_DIR, "atc_tower_juanda_blueprint.png")


def get_font(size):
    for p in [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def reg_oct(cx, cy, r, rot_deg=22.5):
    pts = []
    for i in range(8):
        a = math.radians(rot_deg + i * 45.0)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def main():
    W, H = 1600, 950
    img = Image.new("RGB", (W, H), (11, 18, 28))
    draw = ImageDraw.Draw(img)

    f_title = get_font(25)
    f_sub = get_font(14)
    f_sec = get_font(16)
    f_lbl = get_font(13)
    f_sm = get_font(11)
    f_mono = get_font(12)

    # Background blueprint grid
    for gx in range(0, W, 32):
        draw.line([(gx, 74), (gx, H)], fill=(18, 28, 42) if gx % 160 else (26, 40, 58))
    for gy in range(74, H, 32):
        draw.line([(0, gy), (W, gy)], fill=(18, 28, 42) if (gy - 74) % 160 else (26, 40, 58))

    # Header bar
    draw.rectangle([0, 0, W, 74], fill=(8, 14, 24))
    draw.text((28, 12), "AIRNAV INDONESIA SURABAYA — JUANDA ATC TOWER (63 m) ARCHITECTURAL BLUEPRINT", fill=(242, 247, 252), font=f_title)
    draw.text((28, 44), "Calibrated from File:ATC Juanda.jpg, Juanda1.jpg & Esri z=19 (~0.30 m/px)  |  WARR/SUB  |  Coords: (42.0, 649.6) m aligned (-7.374128, 112.788091)", fill=(142, 178, 208), font=f_sub)

    # ========================================================================
    # LEFT PANEL: FULL 63 m ELEVATION PROFILE
    # ========================================================================
    draw.rectangle([28, 92, 865, 922], outline=(52, 82, 114), width=2)
    draw.rectangle([28, 92, 865, 126], fill=(17, 30, 46))
    draw.text((44, 99), "ELEVATION PROFILE (SOUTH / AIRSIDE FACADE)  —  SCALE 1 m ≈ 10.2 px", fill=(138, 214, 250), font=f_sec)

    base_y = 876  # Z = 0 m
    ppm = 10.2    # pixels per meter (63 m -> 643 px, 70 m -> 714 px)
    tx = 355      # tower centerline X

    def zy(z):
        return base_y - z * ppm

    # Height ruler on left
    rx = 92
    draw.line([(rx, zy(0)), (rx, zy(70))], fill=(120, 152, 184), width=2)
    for zm in range(0, 75, 5):
        y = zy(zm)
        w_tk = 12 if zm % 10 == 0 else 6
        draw.line([(rx - w_tk, y), (rx + 4, y)], fill=(150, 182, 212), width=1)
        if zm % 10 == 0 or zm == 63:
            col = (255, 172, 110) if zm == 63 else (175, 200, 224)
            draw.text((44, y - 8), f"{zm:2d} m", fill=col, font=f_mono)
    # 63m dotted datum
    draw.line([(rx, zy(63)), (845, zy(63))], fill=(255, 128, 72), width=1)

    # Ground line
    draw.line([(105, zy(0)), (845, zy(0))], fill=(190, 208, 226), width=2)

    # AOB Concrete Base + Flanking Terracotta-Roofed Wings (0 -> 9 m)
    # Flanking wings (west & east symmetric from sat_z19_atc_tower_aob.jpg)
    for sgn in (-1, 1):
        wx0 = tx + sgn * 36
        wx1 = tx + sgn * 185
        xa, xb = min(wx0, wx1), max(wx0, wx1)
        draw.rectangle([xa, zy(6.8), xb, zy(0)], fill=(224, 218, 204), outline=(145, 140, 128), width=2)
        # Terracotta hipped roof profile
        draw.polygon([(xa - 8, zy(6.8)), (xa + 22, zy(11.0)), (xb - 22, zy(11.0)), (xb + 8, zy(6.8))],
                     fill=(152, 86, 58), outline=(196, 126, 92))
        # Dark ribbon windows + cream overhang
        draw.rectangle([xa + 12, zy(5.3), xb - 12, zy(4.1)], fill=(28, 42, 52), outline=(80, 96, 110))
        draw.rectangle([xa + 12, zy(2.6), xb - 12, zy(1.4)], fill=(28, 42, 52), outline=(80, 96, 110))
    # Central concrete AOB podium facade
    draw.rectangle([tx - 115, zy(8.5), tx + 115, zy(0)], fill=(214, 209, 196), outline=(130, 126, 118), width=2)
    for vx in (-75, -25, 25, 75):
        draw.rectangle([tx + vx - 13, zy(6.2), tx + vx + 13, zy(4.8)], fill=(26, 36, 44))
    # Yellow utility vents seen in 03_Tower.jpg
    for vx in (-100, 100):
        draw.rectangle([tx + vx - 7, zy(6.2), tx + vx + 7, zy(4.9)], fill=(218, 196, 92), outline=(140, 124, 52))
    # AirNav blue signage band on AOB
    draw.rectangle([tx - 58, zy(3.0), tx + 58, zy(1.6)], fill=(19, 94, 164), outline=(220, 236, 252))
    draw.text((tx - 46, zy(2.85)), "AirNav Surabaya", fill=(255, 255, 255), font=f_sm)

    # Slender Octagonal Cream Concrete Shaft (9 -> 46 m, ~6.0 m across flats)
    sw = 3.2 * ppm  # half-width ~32.6 px
    draw.rectangle([tx - sw, zy(46.0), tx + sw, zy(8.5)], fill=(236, 230, 216), outline=(140, 134, 122), width=2)
    # Octagonal vertical facet edges
    draw.line([(tx - sw * 0.45, zy(46.0)), (tx - sw * 0.45, zy(8.5))], fill=(182, 174, 158), width=1)
    draw.line([(tx + sw * 0.45, zy(46.0)), (tx + sw * 0.45, zy(8.5))], fill=(182, 174, 158), width=1)
    # Side shaded face
    draw.rectangle([tx + sw * 0.45, zy(46.0), tx + sw, zy(8.5)], fill=(208, 200, 184))
    # Horizontal panel joints every ~3.5 m
    for zm in (12.5, 16.0, 19.5, 23.0, 26.5, 30.0, 33.5, 37.0, 40.5, 44.0):
        draw.line([(tx - sw, zy(zm)), (tx + sw, zy(zm))], fill=(168, 160, 146), width=1)
    # Central 4-slot dark vertical fluted louver grooves (exact match to 03_Tower.jpg!)
    for dx in (-4, -1.3, 1.3, 4):
        draw.line([(tx + dx, zy(46.0)), (tx + dx, zy(8.5))], fill=(58, 54, 48), width=2)
    # Stacked stairwell slits along left edge (~11 slits)
    for zm in range(11, 45, 3):
        draw.rectangle([tx - sw + 5, zy(zm + 1.1), tx - sw + 11, zy(zm)], fill=(38, 44, 52))

    # Tier 1: Flared Octagonal Corbel & Recessed Mechanical Band (46.0 -> 50.2 m)
    c1w = 4.6 * ppm
    draw.polygon([(tx - sw, zy(46.0)), (tx - c1w, zy(47.4)), (tx + c1w, zy(47.4)), (tx + sw, zy(46.0))],
                 fill=(196, 188, 172), outline=(120, 114, 102))
    draw.rectangle([tx - c1w, zy(50.2), tx + c1w, zy(47.4)], fill=(232, 226, 212), outline=(132, 126, 116), width=2)
    # Dark louver recess strip
    draw.rectangle([tx - c1w, zy(51.4), tx + c1w, zy(50.2)], fill=(32, 36, 42))

    # Tier 2: Sub-Cab Equipment & Rest Floor (51.4 -> 54.6 m)
    c2w = 5.3 * ppm
    draw.polygon([(tx - c1w, zy(51.4)), (tx - c2w, zy(52.1)), (tx + c2w, zy(52.1)), (tx + c1w, zy(51.4))],
                 fill=(188, 180, 166), outline=(120, 114, 102))
    draw.rectangle([tx - c2w, zy(54.2), tx + c2w, zy(52.1)], fill=(234, 228, 214), outline=(132, 126, 116), width=2)
    # Ribbon window strip
    draw.rectangle([tx - c2w, zy(53.4), tx + c2w, zy(52.5)], fill=(24, 34, 46))

    # Tier 3: Outer Catwalk Parapet + Protruding Red Maintenance Cages (54.2 -> 56.0 m)
    c3w = 5.8 * ppm
    draw.rectangle([tx - c3w, zy(55.8), tx + c3w, zy(54.2)], fill=(216, 210, 196), outline=(126, 120, 108), width=2)
    # Twin protruding red-framed maintenance cages seen in 03_Tower.jpg!
    for sgn in (-1, 1):
        mx0 = tx + sgn * (c3w - 8)
        mx1 = tx + sgn * (c3w + 10)
        draw.rectangle([min(mx0, mx1), zy(57.8), max(mx0, mx1), zy(55.6)], outline=(188, 56, 46), width=2)

    # Tier 4: VCR 360° Slanted Glass Cab (55.8 -> 60.0 m, 15° outward slant!)
    gbw = 4.9 * ppm
    gtw = 5.7 * ppm  # ~1.0 m flare over ~4.2 m height -> ~14-15 deg slant!
    draw.polygon([(tx - gbw, zy(55.8)), (tx - gtw, zy(60.0)), (tx + gtw, zy(60.0)), (tx + gbw, zy(55.8))],
                 fill=(30, 52, 68), outline=(160, 180, 196), width=2)
    # Interior subtle warm console glow
    draw.line([(tx - gbw + 6, zy(56.5)), (tx + gbw - 6, zy(56.5))], fill=(255, 118, 86), width=2)
    # Angled dark mullions (octagonal faces)
    for frac in (-0.65, -0.22, 0.22, 0.65):
        draw.line([(tx + gbw * frac, zy(55.8)), (tx + gtw * frac, zy(60.0))], fill=(20, 26, 32), width=3)

    # Tier 5: Overhanging Roof Fascia (60.0 -> 63.0 m)
    rfw = 6.3 * ppm
    draw.polygon([(tx - gtw - 3, zy(60.0)), (tx - rfw, zy(62.2)), (tx + rfw, zy(62.2)), (tx + gtw + 3, zy(60.0))],
                 fill=(238, 234, 222), outline=(136, 132, 120), width=2)
    # Roof perimeter safety railing
    draw.line([(tx - rfw + 4, zy(63.2)), (tx + rfw - 4, zy(63.2))], fill=(182, 196, 210), width=2)
    # Peripheral VHF whip antennas + central spire + red obstruction beacons
    for ax in (-52, -32, -16, 16, 32, 52):
        draw.line([(tx + ax, zy(62.2)), (tx + ax, zy(65.4 + (abs(ax) % 3)))], fill=(188, 206, 224), width=1)
    draw.line([(tx, zy(62.2)), (tx, zy(70.5))], fill=(224, 234, 244), width=2)
    # Red obstruction lights & green/white aerodrome beacon
    draw.ellipse([tx - 4, zy(70.5) - 4, tx + 4, zy(70.5) + 4], fill=(255, 58, 48))
    draw.ellipse([tx - 16 - 4, zy(63.5) - 4, tx - 16 + 4, zy(63.5) + 4], fill=(64, 238, 128))
    draw.ellipse([tx + 24 - 3, zy(63.4) - 3, tx + 24 + 3, zy(63.4) + 3], fill=(255, 72, 60))

    # Leader callouts on right side of elevation panel
    callouts = [
        (68.0, "68–70 m: Central Lightning & VHF Spire + Red Beacon"),
        (63.0, "63.0 m: Roof Deck + Guardrail + Green/White Aerodrome Beacon"),
        (58.0, "55.8–60.0 m: VCR 360° Cab (15° Outward Slant, 16 Panes)"),
        (54.8, "54.2–55.8 m: Catwalk Parapet + Twin Red Service Cages"),
        (53.0, "51.4–54.6 m: Tier 2 Sub-Cab Equipment & Ribbon Glass"),
        (48.8, "46.0–51.4 m: Tier 1 Flared Corbel + Dark Louver Band"),
        (30.0, "9.0–46.0 m: Octagonal Precast Shaft (~6.0 m across flats)\n                  + 4-Slot Vertical Flutes + Stairwell Slits"),
        (9.2,  "0–9.0 m: AOB Base + Twin Terracotta Hipped Wings\n             + Yellow Utility Vents + AirNav Signage"),
    ]
    for zc, text in callouts:
        yc = zy(zc)
        draw.line([(tx + rfw + 8, yc), (470, yc)], fill=(86, 134, 178), width=1)
        draw.ellipse([468, yc - 2, 472, yc + 2], fill=(120, 210, 255))
        lines = text.split("\n")
        for li, ln in enumerate(lines):
            draw.text((480, yc - 8 + li * 16), ln, fill=(224, 236, 248) if li == 0 else (158, 184, 208), font=f_lbl if li == 0 else f_sm)

    # ========================================================================
    # RIGHT TOP PANEL: OCTAGONAL VCR CAB PLAN VIEW
    # ========================================================================
    draw.rectangle([890, 92, 1572, 535], outline=(52, 82, 114), width=2)
    draw.rectangle([890, 92, 1572, 126], fill=(17, 30, 46))
    draw.text((906, 99), "OCTAGONAL VCR CAB — PLAN VIEW (360° CLEAR SIGHTLINE)", fill=(138, 214, 250), font=f_sec)

    pcx, pcy = 1140, 330
    draw.polygon(reg_oct(pcx, pcy, 158), fill=(26, 38, 52), outline=(140, 168, 196), width=2)   # Catwalk outer deck (~12.4 m)
    draw.polygon(reg_oct(pcx, pcy, 134), fill=(18, 42, 62), outline=(110, 202, 240), width=4)   # 15° slanted 16-pane glass
    # Draw mullion ticks dividing each octagonal face into 2 panes (16 total)
    outer_g = reg_oct(pcx, pcy, 138)
    for i in range(8):
        p0, p1 = outer_g[i], outer_g[(i + 1) % 8]
        pm = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]))
        draw.ellipse([pm[0] - 2, pm[1] - 2, pm[0] + 2, pm[1] + 2], fill=(220, 240, 255))
    # Inner shaft core (stairwell + lift)
    draw.polygon(reg_oct(pcx, pcy, 44), fill=(54, 62, 74), outline=(148, 162, 178), width=2)
    draw.text((pcx - 24, pcy - 8), "CORE", fill=(210, 224, 238), font=f_sm)
    draw.text((pcx - 26, pcy + 7), "Lift/Stair", fill=(160, 178, 196), font=f_sm)

    # Curved ATCO Operational Console stations facing south (Runway 10/28)
    draw.arc([pcx - 98, pcy - 98, pcx + 98, pcy + 98], start=15, end=165, fill=(78, 182, 250), width=18)
    draw.arc([pcx - 98, pcy - 98, pcx + 98, pcy + 98], start=210, end=330, fill=(58, 92, 128), width=12)
    # Station labels
    for ang, lbl, col in [
        (90, "TWR\n118.3", (255, 218, 118)),
        (135, "GND\n118.9", (128, 240, 178)),
        (45, "CLR /\nASST", (150, 212, 255)),
        (270, "SUPV /\nSMR", (180, 194, 212)),
    ]:
        sx = pcx + 76 * math.cos(math.radians(ang))
        sy = pcy + 76 * math.sin(math.radians(ang))
        draw.text((sx - 18, sy - 12), lbl, fill=col, font=f_sm)

    # Twin red service cages on plan
    for sgn in (-1, 1):
        draw.rectangle([pcx + sgn * 144 - 12, pcy - 18, pcx + sgn * 144 + 12, pcy + 18], outline=(232, 74, 62), width=2)

    # Sightline arrow toward Runway 10/28 (South)
    draw.line([(pcx, pcy + 162), (pcx, pcy + 188)], fill=(255, 212, 92), width=3)
    draw.text((pcx - 62, pcy + 188), "▼ TO RUNWAY 10/28 (650 m)", fill=(255, 224, 128), font=f_sm)

    # Right legend inside Plan box
    lx, ly = 1325, 165
    for col, txt in [
        ((140, 168, 196), "Outer Catwalk (~12.4 m)"),
        ((110, 202, 240), "16-Pane Glass (15° slant)"),
        ((78, 182, 250),  "Active ATCO Console"),
        ((232, 74, 62),   "Exterior Service Cages"),
        ((255, 118, 86),  "Night-Vision Red Lamps"),
        ((64, 238, 128),  "Green/White Beacon"),
    ]:
        draw.rectangle([lx, ly + 2, lx + 12, ly + 14], fill=col)
        draw.text((lx + 20, ly), txt, fill=(214, 228, 242), font=f_sm)
        ly += 30

    draw.text((1325, 368), "VCR Dimensions:", fill=(138, 214, 250), font=f_lbl)
    for li, ln in enumerate([
        "• Roof span: ~12.6 m",
        "• Shaft flats: ~6.0 m",
        "• Total height: 63 m",
        "• ~15 interior floors",
        "• Red-light night mode",
    ]):
        draw.text((1325, 392 + li * 21), ln, fill=(190, 208, 226), font=f_sm)

    # ========================================================================
    # RIGHT BOTTOM PANEL: AIRNAV SURABAYA SITE, RADAR & FREQUENCIES
    # ========================================================================
    draw.rectangle([890, 558, 1572, 922], outline=(52, 82, 114), width=2)
    draw.rectangle([890, 558, 1572, 592], fill=(17, 30, 46))
    draw.text((906, 565), "AIRNAV INDONESIA CABANG SURABAYA — SITE, RADAR & FREQUENCIES", fill=(138, 214, 250), font=f_sec)

    # Left subcolumn: Site Facilities
    fx, fy = 910, 610
    draw.text((fx, fy), "SITE FACILITIES (OSM + z=19 VERIFIED)", fill=(255, 206, 120), font=f_lbl)
    fy += 26
    for nm, det in [
        ("ATC Tower (AirNav)", "(42.0, 649.6) m  |  63 m, T-wing AOB terracotta roofs"),
        ("Otoritas Bandara Wil. III", "(129.2, 666.4) m  |  52.6×61.3 m, 6 levels"),
        ("Grha Satu", "(-48.5, 652.6) m  |  29.1×46.7 m, 2 levels"),
        ("Gedung Radar (East T1)", "(1389.6, 849.4) m  |  33.9×28.2 m + lattice radar tower"),
        ("South / Navy Tower", "Near South Apron  |  Secondary cab + spinning SMR bar"),
        ("AirNav Brand Colors", "Primary Blue #135EA4  ·  White #FFFFFF  ·  Grey #7C7D7D"),
    ]:
        draw.text((fx, fy), nm, fill=(235, 244, 252), font=f_lbl)
        draw.text((fx + 8, fy + 17), det, fill=(158, 184, 208), font=f_sm)
        fy += 43

    # Right subcolumn: WARR Radio Frequencies
    qx, qy = 1318, 610
    draw.text((qx, qy), "WARR RADIO FREQUENCIES", fill=(128, 240, 178), font=f_lbl)
    qy += 28
    for svc, freq in [
        ("Juanda ATIS", "128.2 MHz"),
        ("Juanda Ground", "118.9 MHz"),
        ("Ground (Alt)", "119.15 MHz"),
        ("Surabaya Tower", "118.3 MHz"),
        ("Tower (Sec)", "118.1 MHz"),
        ("Surabaya Approach", "125.1 MHz"),
    ]:
        draw.rectangle([qx, qy, qx + 230, qy + 32], fill=(16, 26, 38), outline=(54, 92, 128))
        draw.text((qx + 10, qy + 8), svc, fill=(205, 222, 238), font=f_sm)
        draw.text((qx + 142, qy + 7), freq, fill=(255, 222, 118), font=f_mono)
        qy += 40

    img.save(OUT_PNG)
    print(f"Wrote {OUT_PNG}")


if __name__ == "__main__":
    main()
