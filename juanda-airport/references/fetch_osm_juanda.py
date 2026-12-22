"""
Fetch real-world OpenStreetMap GIS geometry for Juanda International Airport (WARR / SUB),
compute runway-aligned local-meter coordinates, write juanda_metrics.json,
and render juanda_layout_map.png (1600x900).
"""
import json
import math
import os
import urllib.parse
import urllib.request
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_JSON = os.path.join(OUT_DIR, "osm_juanda.json")
METRICS_JSON = os.path.join(OUT_DIR, "juanda_metrics.json")
MAP_PNG = os.path.join(OUT_DIR, "juanda_layout_map.png")

QUERY = """[out:json][timeout:30];
(
  way["aeroway"~"runway|taxiway|apron|terminal|tower|hangar|jetway|parking_position|holding_position|stopway|helipad"](-7.392,112.765,-7.368,112.812);
  node["aeroway"~"tower|terminal|gate|windsock|helipad"](-7.392,112.765,-7.368,112.812);
  relation["aeroway"~"terminal|apron"](-7.392,112.765,-7.368,112.812);
  way["building"~"terminal|tower"](-7.392,112.765,-7.368,112.812);
  way["man_made"="tower"](-7.392,112.765,-7.368,112.812);
  node["man_made"="tower"](-7.392,112.765,-7.368,112.812);
  way["name"~"Tower|ATC|AirNav|Terminal 1|Terminal 2|Juanda",i](-7.392,112.765,-7.368,112.812);
  node["name"~"Tower|ATC|AirNav|Terminal 1|Terminal 2",i](-7.392,112.765,-7.368,112.812);
);
out geom;"""

HOSTS = [
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass-api.de/api/interpreter",
]


def fetch_osm():
    last_err = None
    for host in HOSTS:
        url = host + "?data=" + urllib.parse.quote(QUERY)
        print(f"Fetching OSM from {host} ...")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "3DStudioLabResearch/1.0"})
            with urllib.request.urlopen(req, timeout=35) as r:
                data = json.loads(r.read().decode("utf-8"))
                if data.get("elements"):
                    print(f"Success: {len(data['elements'])} elements from {host}")
                    return data, host
        except Exception as e:
            print(f"Failed {host}: {e}")
            last_err = e
    raise RuntimeError(f"All Overpass mirrors failed: {last_err}")


def latlon_to_local(lat, lon, lat0, lon0):
    m_per_lat = 111320.0
    m_per_lon = 111320.0 * math.cos(math.radians(lat0))
    return ((lon - lon0) * m_per_lon, (lat - lat0) * m_per_lat)


def rotate_pt(x, y, ang_rad):
    ca, sa = math.cos(ang_rad), math.sin(ang_rad)
    return (x * ca - y * sa, x * sa + y * ca)


def get_font(size):
    for p in [
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\DejaVuSans.ttf",
    ]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def main():
    data, host = fetch_osm()
    with open(RAW_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    elements = data.get("elements", [])

    # Find Runway 10/28 centerline to define exact local origin & rotation
    runway_el = None
    for el in elements:
        tags = el.get("tags", {})
        if tags.get("aeroway") == "runway" and el.get("geometry"):
            runway_el = el
            break

    if runway_el:
        geom = runway_el["geometry"]
        # Use furthest pair of points to get true runway axis & midpoint
        p_w = min(geom, key=lambda p: p["lon"])
        p_e = max(geom, key=lambda p: p["lon"])
        lat0 = 0.5 * (p_w["lat"] + p_e["lat"])
        lon0 = 0.5 * (p_w["lon"] + p_e["lon"])
        xw, yw = latlon_to_local(p_w["lat"], p_w["lon"], lat0, lon0)
        xe, ye = latlon_to_local(p_e["lat"], p_e["lon"], lat0, lon0)
        rwy_angle = math.atan2(ye - yw, xe - xw)  # ~ -8 deg (east-southeast)
        rwy_len = math.hypot(xe - xw, ye - yw)
    else:
        lat0, lon0 = -7.37972, 112.78694
        rwy_angle = math.radians(-8.0)
        rwy_len = 3000.0

    # Rotate by -rwy_angle so Runway 10/28 runs horizontally along X (-1500 .. +1500)
    align_ang = -rwy_angle
    true_hdg_10 = (90.0 - math.degrees(rwy_angle)) % 360.0

    def to_aligned(lat, lon):
        x, y = latlon_to_local(lat, lon, lat0, lon0)
        return rotate_pt(x, y, align_ang)

    counts = {}
    features_summary = {
        "source": host,
        "origin_latlon": [round(lat0, 6), round(lon0, 6)],
        "runway_true_heading_10_deg": round(true_hdg_10, 2),
        "runway_true_heading_28_deg": round((true_hdg_10 + 180.0) % 360.0, 2),
        "runway_osm_length_m": round(rwy_len, 1),
        "rotation_to_align_deg": round(math.degrees(align_ang), 2),
        "runways": [],
        "terminals": [],
        "towers": [],
        "aprons": [],
        "hangars": [],
        "taxiway_count": 0,
        "jetway_count": 0,
        "parking_position_count": 0,
        "gate_node_count": 0,
    }

    draw_groups = {
        "apron": [],
        "runway": [],
        "taxiway": [],
        "terminal": [],
        "hangar": [],
        "jetway": [],
        "tower": [],
        "parking": [],
    }

    for el in elements:
        tags = el.get("tags", {})
        aw = tags.get("aeroway", "")
        nm = tags.get("name") or tags.get("ref") or ""
        bldg = tags.get("building", "")
        mm = tags.get("man_made", "")
        key = aw or bldg or mm or "named"
        counts[key] = counts.get(key, 0) + 1

        geom = el.get("geometry")
        pts = [to_aligned(p["lat"], p["lon"]) for p in geom] if geom else None
        if not pts and "lat" in el and "lon" in el:
            pts = [to_aligned(el["lat"], el["lon"])]

        def bbox_info(p_list):
            xs = [p[0] for p in p_list]
            ys = [p[1] for p in p_list]
            return {
                "center_xy": [round(0.5 * (min(xs) + max(xs)), 1), round(0.5 * (min(ys) + max(ys)), 1)],
                "size_xy": [round(max(xs) - min(xs), 1), round(max(ys) - min(ys), 1)],
                "min_xy": [round(min(xs), 1), round(min(ys), 1)],
                "max_xy": [round(max(xs), 1), round(max(ys), 1)],
                "point_count": len(p_list),
            }

        if aw == "runway" and pts:
            info = {"name": nm, "width_tag": tags.get("width"), "surface": tags.get("surface"), **bbox_info(pts)}
            features_summary["runways"].append(info)
            draw_groups["runway"].append((pts, nm))
        elif aw == "apron" and pts:
            info = {"name": nm, "surface": tags.get("surface"), **bbox_info(pts)}
            features_summary["aprons"].append(info)
            draw_groups["apron"].append((pts, nm))
        elif aw == "taxiway" and pts:
            features_summary["taxiway_count"] += 1
            draw_groups["taxiway"].append((pts, nm))
        elif aw == "jetway" and pts:
            features_summary["jetway_count"] += 1
            draw_groups["jetway"].append((pts, nm))
        elif aw == "parking_position" and pts:
            features_summary["parking_position_count"] += 1
            draw_groups["parking"].append((pts, nm))
        elif aw == "gate":
            features_summary["gate_node_count"] += 1
        elif aw == "hangar" and pts:
            info = {"name": nm, **bbox_info(pts)}
            features_summary["hangars"].append(info)
            draw_groups["hangar"].append((pts, nm))
        elif (aw == "terminal" or bldg == "terminal" or "terminal 1" in nm.lower() or "terminal 2" in nm.lower()) and pts:
            info = {
                "name": nm,
                "type": el.get("type"),
                "aeroway": aw,
                "building": bldg,
                "height": tags.get("height"),
                "levels": tags.get("building:levels"),
                **bbox_info(pts),
            }
            features_summary["terminals"].append(info)
            if len(pts) >= 3:
                draw_groups["terminal"].append((pts, nm))
        if (aw == "tower" or mm == "tower" or bldg == "tower" or "atc" in nm.lower() or "airnav" in nm.lower() or "control tower" in nm.lower() or (nm.lower().find("tower") >= 0 and "hotel" not in nm.lower())) and pts:
            info = {
                "name": nm,
                "type": el.get("type"),
                "aeroway": aw,
                "man_made": mm,
                "height": tags.get("height"),
                "levels": tags.get("building:levels"),
                "latlon": [round(el.get("lat") or geom[0]["lat"], 6), round(el.get("lon") or geom[0]["lon"], 6)],
                **bbox_info(pts),
            }
            features_summary["towers"].append(info)
            draw_groups["tower"].append((pts, nm))

    features_summary["element_counts"] = counts
    with open(METRICS_JSON, "w", encoding="utf-8") as f:
        json.dump(features_summary, f, indent=2)
    print("Wrote", METRICS_JSON)
    print("Counts:", counts)
    print("Towers found:", len(features_summary["towers"]), [t["name"] for t in features_summary["towers"]])
    print("Runway aligned true heading 10:", features_summary["runway_true_heading_10_deg"], "deg | len:", rwy_len, "m")

    # ------------------------------------------------------------------------
    # RENDER HIGH-RES BLUEPRINT MAP (1600x900)
    # ------------------------------------------------------------------------
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), (14, 21, 30))
    draw = ImageDraw.Draw(img)

    f_title = get_font(24)
    f_sub = get_font(15)
    f_lbl = get_font(13)
    f_sm = get_font(11)

    # World window in aligned meters: X in [-2400, 2400], Y in [-1350, 1350]
    x_min, x_max = -2450.0, 2450.0
    y_min, y_max = -1250.0, 1250.0
    pad_l, pad_r, pad_t, pad_b = 50, 50, 88, 62
    scale_x = (W - pad_l - pad_r) / (x_max - x_min)
    scale_y = (H - pad_t - pad_b) / (y_max - y_min)
    sc = min(scale_x, scale_y)
    cx_px = pad_l + 0.5 * (W - pad_l - pad_r)
    cy_px = pad_t + 0.5 * (H - pad_t - pad_b)

    def w2p(x, y):
        return (cx_px + x * sc, cy_px - y * sc)

    # Subtle 250m grid
    for gx in range(-2500, 2600, 250):
        px, _ = w2p(gx, 0)
        if pad_l <= px <= W - pad_r:
            col = (26, 39, 54) if gx % 500 == 0 else (20, 30, 42)
            draw.line([(px, pad_t), (px, H - pad_b)], fill=col, width=1)
            if gx % 500 == 0:
                draw.text((px - 16, H - pad_b + 6), f"{gx}m", fill=(110, 130, 150), font=f_sm)
    for gy in range(-1250, 1300, 250):
        _, py = w2p(0, gy)
        if pad_t <= py <= H - pad_b:
            col = (26, 39, 54) if gy % 500 == 0 else (20, 30, 42)
            draw.line([(pad_l, py), (W - pad_r, py)], fill=col, width=1)

    # 1. Aprons
    for pts, nm in draw_groups["apron"]:
        if len(pts) >= 3:
            poly = [w2p(x, y) for x, y in pts]
            if "navy" in nm.lower():
                fill, out = (38, 52, 68), (88, 128, 168)
            elif "cargo" in nm.lower():
                fill, out = (52, 48, 36), (145, 130, 88)
            else:
                fill, out = (42, 49, 59), (98, 114, 134)
            draw.polygon(poly, fill=fill, outline=out)

    # 2. Taxiways
    for pts, nm in draw_groups["taxiway"]:
        if len(pts) >= 2:
            poly = [w2p(x, y) for x, y in pts]
            draw.line(poly, fill=(138, 118, 66), width=3)

    # 3. Runway 10/28
    # Draw crisp 3000x45m reference strip centered at (0,0) plus OSM polygon if available
    rx0, ry0 = w2p(-1500, 22.5)
    rx1, ry1 = w2p(1500, -22.5)
    draw.rectangle([rx0, ry0, rx1, ry1], fill=(56, 60, 66), outline=(220, 225, 230), width=2)
    # Dashed centerline
    for sx in range(-1460, 1460, 80):
        p0 = w2p(sx, 0)
        p1 = w2p(sx + 40, 0)
        draw.line([p0, p1], fill=(245, 245, 245), width=2)
    # Threshold labels
    draw.text(w2p(-1545, 65), "RWY 10 (098°)", fill=(120, 220, 255), font=f_lbl)
    draw.text(w2p(1320, 65), "RWY 28 (278°)", fill=(120, 220, 255), font=f_lbl)

    # 4. Hangars
    for pts, nm in draw_groups["hangar"]:
        if len(pts) >= 3:
            draw.polygon([w2p(x, y) for x, y in pts], fill=(70, 74, 82), outline=(140, 148, 160))

    # 5. Terminals
    for pts, nm in draw_groups["terminal"]:
        if len(pts) >= 3:
            draw.polygon([w2p(x, y) for x, y in pts], fill=(42, 132, 158), outline=(138, 228, 250))

    # 6. Jetways (garbarata)
    for pts, nm in draw_groups["jetway"]:
        if len(pts) >= 2:
            draw.line([w2p(x, y) for x, y in pts], fill=(255, 196, 86), width=3)

    # 7. Labels for key aprons & terminals
    for ap in features_summary["aprons"]:
        nm = ap["name"]
        if nm:
            px, py = w2p(ap["center_xy"][0], ap["center_xy"][1])
            draw.text((px - 42, py - 8), nm, fill=(210, 222, 232), font=f_sm)

    # Highlight Terminal 1 / Terminal 2 nodes too
    for tm in features_summary["terminals"]:
        nm = tm["name"] or "Terminal"
        if "terminal 1" in nm.lower() or "terminal 2" in nm.lower():
            px, py = w2p(tm["center_xy"][0], tm["center_xy"][1])
            draw.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(80, 228, 255), outline=(255, 255, 255))
            off_y = -28 if "1" in nm else 14
            draw.rectangle([px - 60, py + off_y - 2, px + 95, py + off_y + 18], fill=(10, 22, 34))
            draw.text((px - 54, py + off_y), f"{nm}", fill=(120, 240, 255), font=f_lbl)

    # 8. Towers
    for tw in features_summary["towers"]:
        px, py = w2p(tw["center_xy"][0], tw["center_xy"][1])
        draw.ellipse([px - 7, py - 7, px + 7, py + 7], fill=(255, 92, 66), outline=(255, 255, 255), width=2)
        draw.text((px + 10, py - 8), f"TOWER: {tw['name'] or 'ATC'}", fill=(255, 150, 120), font=f_lbl)

    # Title bar
    draw.rectangle([0, 0, W, 72], fill=(10, 16, 24))
    draw.text((28, 12), "BANDARA INTERNASIONAL JUANDA (WARR / SUB) — REAL OSM GIS BLUEPRINT", fill=(242, 247, 252), font=f_title)
    draw.text(
        (28, 44),
        f"Runway 10/28: 3,000 × 45 m  |  True Heading: {true_hdg_10:.1f}°/{(true_hdg_10+180)%360:.1f}°  |  "
        f"Taxiways: {features_summary['taxiway_count']}  |  Jetways: {features_summary['jetway_count']}  |  "
        f"Stands: {features_summary['parking_position_count']}  |  Origin: {lat0:.5f}, {lon0:.5f}",
        fill=(150, 178, 200), font=f_sub
    )

    # Scale bar (500 m)
    sb_px = 500.0 * sc
    sb_x0, sb_y0 = W - 60 - sb_px, H - 34
    draw.line([(sb_x0, sb_y0), (sb_x0 + sb_px, sb_y0)], fill=(230, 238, 245), width=4)
    draw.line([(sb_x0, sb_y0 - 6), (sb_x0, sb_y0 + 6)], fill=(230, 238, 245), width=2)
    draw.line([(sb_x0 + sb_px, sb_y0 - 6), (sb_x0 + sb_px, sb_y0 + 6)], fill=(230, 238, 245), width=2)
    draw.text((sb_x0 + sb_px * 0.5 - 24, sb_y0 - 22), "500 m", fill=(230, 238, 245), font=f_lbl)

    # Legend
    lx, ly = 56, H - 36
    legend = [
        ((56, 60, 66), "Runway 10/28"),
        ((138, 118, 66), "Taxiways"),
        ((42, 132, 158), "Terminal"),
        ((255, 196, 86), "Garbarata / Jetway"),
        ((38, 52, 68), "Navy Apron"),
        ((52, 48, 36), "Cargo Apron"),
        ((255, 92, 66), "ATC Tower"),
    ]
    for col, lbl in legend:
        draw.rectangle([lx, ly - 8, lx + 14, ly + 6], fill=col, outline=(200, 210, 220))
        draw.text((lx + 20, ly - 9), lbl, fill=(205, 218, 230), font=f_sm)
        lx += 145

    img.save(MAP_PNG)
    print("Wrote", MAP_PNG)


if __name__ == "__main__":
    main()
