"""
Fetch complete OpenStreetMap geometry for Juanda International Airport (WARR / SUB):
- All aeroway features (runway, taxiway + refs N1-N10/NP1-NP2/S1-S6/SP1-SP2, aprons, terminals, towers, hangars, helipads)
- All buildings inside the airport perimeter (incl. T2 actual building footprint, Mosque, Radar, Otoritas, Cargo)
- Surrounding water/tambak ponds and primary access roads
Write osm_juanda_full.json, juanda_detailed_metrics.json, and juanda_detailed_blueprint.png (1800x1000).
"""
import json
import math
import os
import urllib.parse
import urllib.request
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_JSON = os.path.join(OUT_DIR, "osm_juanda_full.json")
METRICS_JSON = os.path.join(OUT_DIR, "juanda_detailed_metrics.json")
MAP_PNG = os.path.join(OUT_DIR, "juanda_detailed_blueprint.png")

QUERY = """[out:json][timeout:35];
(
  way["aeroway"~"runway|taxiway|apron|terminal|tower|hangar|jetway|helipad|stopway"](-7.390,112.766,-7.370,112.808);
  node["aeroway"~"tower|terminal|gate|windsock|helipad"](-7.390,112.766,-7.370,112.808);
  way["man_made"="tower"](-7.390,112.766,-7.370,112.808);
  node["man_made"="tower"](-7.390,112.766,-7.370,112.808);
  way["building"](-7.387,112.767,-7.372,112.803);
  way["highway"~"motorway|trunk|primary|secondary"](-7.390,112.766,-7.370,112.808);
  way["natural"="water"](-7.390,112.766,-7.370,112.808);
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
        print(f"Fetching full OSM from {host} ...")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "3DStudioLabResearch/1.0"})
            with urllib.request.urlopen(req, timeout=40) as r:
                d = json.loads(r.read().decode("utf-8"))
                if d.get("elements"):
                    print(f"Success: {len(d['elements'])} elements")
                    return d, host
        except Exception as e:
            print(f"Failed {host}: {e}")
            last_err = e
    raise RuntimeError(f"All Overpass mirrors failed: {last_err}")


def latlon_to_local(lat, lon, lat0, lon0):
    m_lat = 111320.0
    m_lon = 111320.0 * math.cos(math.radians(lat0))
    return ((lon - lon0) * m_lon, (lat - lat0) * m_lat)


def rotate_pt(x, y, ang_rad):
    ca, sa = math.cos(ang_rad), math.sin(ang_rad)
    return (x * ca - y * sa, x * sa + y * ca)


def get_font(size):
    for p in [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def poly_area(pts):
    if len(pts) < 3:
        return 0.0
    s = 0.0
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5


def main():
    data, host = fetch_osm()
    with open(RAW_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f)

    elements = data.get("elements", [])

    # Align frame to Runway 10/28 centerline
    rwy = next((e for e in elements if e.get("tags", {}).get("aeroway") == "runway" and e.get("geometry")), None)
    if rwy:
        geom = rwy["geometry"]
        pw = min(geom, key=lambda p: p["lon"])
        pe = max(geom, key=lambda p: p["lon"])
        lat0 = 0.5 * (pw["lat"] + pe["lat"])
        lon0 = 0.5 * (pw["lon"] + pe["lon"])
        xw, yw = latlon_to_local(pw["lat"], pw["lon"], lat0, lon0)
        xe, ye = latlon_to_local(pe["lat"], pe["lon"], lat0, lon0)
        rwy_angle = math.atan2(ye - yw, xe - xw)
        rwy_len = math.hypot(xe - xw, ye - yw)
    else:
        lat0, lon0 = -7.379827, 112.786769
        rwy_angle = math.radians(-9.26)
        rwy_len = 3161.6

    align = -rwy_angle
    hdg10 = (90.0 - math.degrees(rwy_angle)) % 360.0

    def to_xy(lat, lon):
        x, y = latlon_to_local(lat, lon, lat0, lon0)
        return rotate_pt(x, y, align)

    def bbox(pts):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return {
            "center_xy": [round(0.5 * (min(xs) + max(xs)), 1), round(0.5 * (min(ys) + max(ys)), 1)],
            "size_xy": [round(max(xs) - min(xs), 1), round(max(ys) - min(ys), 1)],
            "area_m2": round(poly_area(pts), 0),
        }

    aprons, buildings, named_bldgs, towers, taxiways_by_ref = [], [], [], [], {}
    draw_water, draw_roads, draw_aprons, draw_txw, draw_bldgs, draw_towers = [], [], [], [], [], []
    txw_ref_pts = {}

    for el in elements:
        tags = el.get("tags", {})
        aw = tags.get("aeroway", "")
        bldg = tags.get("building", "")
        mm = tags.get("man_made", "")
        hw = tags.get("highway", "")
        nat = tags.get("natural", "")
        nm = tags.get("name") or ""
        ref = tags.get("ref") or ""
        geom = el.get("geometry")
        pts = [to_xy(p["lat"], p["lon"]) for p in geom] if geom else None
        if not pts and "lat" in el and "lon" in el:
            pts = [to_xy(el["lat"], el["lon"])]
        if not pts:
            continue

        if nat == "water" and len(pts) >= 3:
            draw_water.append(pts)
        elif hw and len(pts) >= 2:
            draw_roads.append(pts)
        elif aw == "apron" and len(pts) >= 3:
            info = {"name": nm, **bbox(pts)}
            aprons.append(info)
            draw_aprons.append((pts, nm))
        elif aw == "taxiway" and len(pts) >= 2:
            draw_txw.append((pts, ref))
            if ref:
                mid = pts[len(pts) // 2]
                taxiways_by_ref.setdefault(ref, []).append(mid)
                txw_ref_pts.setdefault(ref, []).append(mid)
        elif aw == "tower" or mm == "tower":
            info = {"name": nm or "Tower", "height": tags.get("height"), "latlon": [round(el.get("lat") or geom[0]["lat"], 6), round(el.get("lon") or geom[0]["lon"], 6)], **bbox(pts)}
            towers.append(info)
            draw_towers.append((pts, nm or "ATC Tower"))
        elif (bldg or aw in ("terminal", "hangar")) and len(pts) >= 3:
            bb = bbox(pts)
            info = {
                "name": nm,
                "building": bldg,
                "aeroway": aw,
                "height": tags.get("height"),
                "levels": tags.get("building:levels"),
                **bb,
            }
            buildings.append(info)
            if nm or bb["area_m2"] > 2200:
                draw_bldgs.append((pts, nm, aw, bldg, bb))
            else:
                draw_bldgs.append((pts, "", aw, bldg, bb))
            if nm:
                named_bldgs.append(info)

    # Sort biggest buildings (useful for catching Terminal 2's building polygon even if unnamed!)
    biggest_bldgs = sorted(buildings, key=lambda b: b["area_m2"], reverse=True)[:18]
    # Also find large buildings near South Apron (T2 area: x in [-1350,-450], y in [-780,-400])
    t2_candidates = [b for b in buildings if -1400 <= b["center_xy"][0] <= -400 and -800 <= b["center_xy"][1] <= -400 and b["area_m2"] > 500]
    t2_candidates.sort(key=lambda b: b["area_m2"], reverse=True)

    # Compute single label anchor per taxiway ref
    txw_labels = {}
    for ref, mlist in txw_ref_pts.items():
        avg_x = sum(p[0] for p in mlist) / len(mlist)
        avg_y = sum(p[1] for p in mlist) / len(mlist)
        txw_labels[ref] = [round(avg_x, 1), round(avg_y, 1)]

    metrics = {
        "source": host,
        "origin_latlon": [round(lat0, 6), round(lon0, 6)],
        "runway_true_heading_10_deg": round(hdg10, 2),
        "runway_osm_length_m": round(rwy_len, 1),
        "total_elements": len(elements),
        "building_count": len(buildings),
        "named_buildings": named_bldgs,
        "biggest_buildings": biggest_bldgs,
        "t2_zone_buildings": t2_candidates[:10],
        "towers": towers,
        "aprons": aprons,
        "taxiway_refs": sorted(txw_labels.keys()),
        "taxiway_label_xy": txw_labels,
    }
    with open(METRICS_JSON, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    print(f"Buildings total: {len(buildings)} | Named: {len(named_bldgs)} | T2-zone large: {len(t2_candidates)}")
    for b in t2_candidates[:5]:
        print("  T2 candidate:", b["name"] or "(unnamed)", b["center_xy"], b["size_xy"], f"{b['area_m2']:.0f} m2")
    print("Taxiway refs:", sorted(txw_labels.keys()))
    print("Named buildings:")
    for b in named_bldgs:
        print(" ", b["name"], "|", b["center_xy"], "|", b["size_xy"], "| lvl:", b["levels"])

    # ------------------------------------------------------------------------
    # RENDER DETAILED LABELED BLUEPRINT (1800x1000)
    # ------------------------------------------------------------------------
    W, H = 1800, 1000
    img = Image.new("RGB", (W, H), (12, 18, 26))
    draw = ImageDraw.Draw(img)
    f_title = get_font(26)
    f_sub = get_font(15)
    f_lbl = get_font(13)
    f_sm = get_font(11)
    f_tx = get_font(11)

    x_min, x_max = -2450.0, 2250.0
    y_min, y_max = -1120.0, 1180.0
    pad_l, pad_r, pad_t, pad_b = 46, 46, 86, 62
    sc = min((W - pad_l - pad_r) / (x_max - x_min), (H - pad_t - pad_b) / (y_max - y_min))
    cx = pad_l + 0.5 * (W - pad_l - pad_r) + (-(x_min + x_max) * 0.5) * sc
    cy = pad_t + 0.5 * (H - pad_t - pad_b) + ((y_min + y_max) * 0.5) * sc

    def w2p(x, y):
        return (cx + x * sc, cy - y * sc)

    # Grid
    for gx in range(-2500, 2500, 250):
        px, _ = w2p(gx, 0)
        if pad_l <= px <= W - pad_r:
            draw.line([(px, pad_t), (px, H - pad_b)], fill=(24, 34, 48) if gx % 500 == 0 else (18, 26, 37))
            if gx % 500 == 0:
                draw.text((px - 16, H - pad_b + 5), f"{gx}m", fill=(100, 120, 140), font=f_sm)
    for gy in range(-1000, 1250, 250):
        _, py = w2p(0, gy)
        if pad_t <= py <= H - pad_b:
            draw.line([(pad_l, py), (W - pad_r, py)], fill=(24, 34, 48) if gy % 500 == 0 else (18, 26, 37))

    # 1. Water / Tambak ponds
    for pts in draw_water:
        draw.polygon([w2p(x, y) for x, y in pts], fill=(18, 42, 58), outline=(28, 62, 84))

    # 2. Access roads
    for pts in draw_roads:
        draw.line([w2p(x, y) for x, y in pts], fill=(64, 72, 84), width=2)

    # 3. Aprons
    for pts, nm in draw_aprons:
        poly = [w2p(x, y) for x, y in pts]
        low = nm.lower()
        if "navy" in low:
            fill, out = (36, 52, 74), (86, 126, 174)
        elif "cargo" in low:
            fill, out = (56, 48, 34), (154, 132, 82)
        else:
            fill, out = (42, 49, 60), (104, 120, 140)
        draw.polygon(poly, fill=fill, outline=out)

    # 4. Taxiways
    for pts, ref in draw_txw:
        draw.line([w2p(x, y) for x, y in pts], fill=(154, 128, 66), width=3)

    # 5. Runway 10/28 (3000 x 45 m + piano key hint bars)
    r0 = w2p(-1500, 22.5)
    r1 = w2p(1500, -22.5)
    draw.rectangle([r0, r1], fill=(48, 52, 58), outline=(230, 236, 242), width=2)
    # Centerline dashes
    for sx in range(-1440, 1440, 60):
        draw.line([w2p(sx, 0), w2p(sx + 30, 0)], fill=(245, 245, 245), width=2)
    # Aiming points at +-1100m (400m from thresholds)
    for ax in (-1100, 1100):
        for sy in (-12, 12):
            draw.line([w2p(ax - 25, sy), w2p(ax + 25, sy)], fill=(245, 245, 245), width=3)
    draw.text(w2p(-1540, 52), "RWY 10 (099.3°)", fill=(110, 225, 255), font=f_lbl)
    draw.text(w2p(1300, 52), "RWY 28 (279.3°)", fill=(110, 225, 255), font=f_lbl)

    # 6. Buildings (color-coded by function!)
    for pts, nm, aw, bldg, bb in draw_bldgs:
        low = nm.lower()
        cx_b, cy_b = bb["center_xy"]
        if aw == "terminal" or "terminal 1" in low:
            fill, out = (36, 138, 168), (138, 236, 255)
        elif -1400 <= cx_b <= -550 and -750 <= cy_b <= -520 and bb["area_m2"] > 1800:
            fill, out = (62, 168, 148), (150, 245, 225) # T2 complex!
        elif "masjid" in low or bldg == "mosque":
            fill, out = (84, 152, 82), (168, 235, 162)
        elif "radar" in low or "bmkg" in low or "otoritas" in low or "grha" in low:
            fill, out = (178, 92, 62), (245, 172, 135)
        elif "empu" in low or "maintenance" in low:
            fill, out = (158, 126, 62), (235, 200, 128)
        elif aw == "hangar" or "merpati" in low:
            fill, out = (108, 96, 148), (186, 172, 232)
        else:
            fill, out = (72, 82, 98), (120, 134, 154)
        draw.polygon([w2p(x, y) for x, y in pts], fill=fill, outline=out)

    # 7. Taxiway designator pills (N1-N10, NP1-NP2, S1-S6, SP1-SP2)
    for ref, (lx, ly) in sorted(txw_labels.items()):
        px, py = w2p(lx, ly)
        tw_w = max(22, len(ref) * 8 + 8)
        draw.rectangle([px - tw_w / 2, py - 8, px + tw_w / 2, py + 8], fill=(24, 20, 12), outline=(228, 186, 72))
        draw.text((px - tw_w / 2 + 4, py - 7), ref, fill=(255, 222, 118), font=f_tx)

    # 8. Named landmarks callouts
    key_labels = [
        (843, 765, "TERMINAL 1 (800×130 m)", (138, 238, 255)),
        (-1020, -685, "TERMINAL 2 COMPLEX (South Apron)", (148, 248, 225)),
        (-437, 465, "CARGO APRON + WAREHOUSES", (235, 200, 120)),
        (555, 815, "MASJID AT-TAQWA", (168, 238, 162)),
        (260, -640, "NAVY APRON (TNI-AL / Puspenerbal)", (140, 190, 245)),
        (-2110, -140, "MERPATI HANGAR", (196, 182, 240)),
    ]
    for lx, ly, txt, col in key_labels:
        px, py = w2p(lx, ly)
        draw.rectangle([px - 6, py - 2, px + len(txt) * 6.8 + 6, py + 17], fill=(10, 16, 24))
        draw.text((px, py), txt, fill=col, font=f_lbl)

    # 9. Towers
    for pts, nm in draw_towers:
        px, py = w2p(pts[0][0], pts[0][1])
        draw.ellipse([px - 8, py - 8, px + 8, py + 8], fill=(255, 86, 56), outline=(255, 255, 255), width=2)
        lbl = "ATC TOWER (63 m)" if "juanda" in nm.lower() else "RADAR / TOWER"
        draw.rectangle([px + 10, py - 10, px + 14 + len(lbl) * 6.9, py + 9], fill=(28, 12, 10))
        draw.text((px + 13, py - 8), lbl, fill=(255, 162, 130), font=f_lbl)

    # Title bar
    draw.rectangle([0, 0, W, 72], fill=(8, 14, 22))
    draw.text((28, 10), "BANDARA INTERNASIONAL JUANDA (WARR / SUB) — DETAILED MASTER BLUEPRINT (OSM)", fill=(242, 247, 252), font=f_title)
    draw.text(
        (28, 44),
        f"RWY 10/28: 3,000×45 m ({hdg10:.1f}°/{(hdg10+180)%360:.1f}°)  |  Buildings: {len(buildings)}  |  "
        f"Taxiways: {', '.join(sorted(txw_labels.keys()))}",
        fill=(148, 178, 204), font=f_sub
    )

    # Scale bar 500m
    sb = 500.0 * sc
    sx0, sy0 = W - 60 - sb, H - 32
    draw.line([(sx0, sy0), (sx0 + sb, sy0)], fill=(235, 242, 248), width=4)
    draw.line([(sx0, sy0 - 7), (sx0, sy0 + 7)], fill=(235, 242, 248), width=2)
    draw.line([(sx0 + sb, sy0 - 7), (sx0 + sb, sy0 + 7)], fill=(235, 242, 248), width=2)
    draw.text((sx0 + sb * 0.5 - 24, sy0 - 22), "500 m", fill=(235, 242, 248), font=f_lbl)

    # Legend
    lx, ly = 48, H - 34
    for col, txt in [
        ((36, 138, 168), "Terminal 1"),
        ((62, 168, 148), "Terminal 2"),
        ((255, 86, 56), "ATC / Radar"),
        ((158, 126, 62), "Cargo"),
        ((84, 152, 82), "Masjid"),
        ((36, 52, 74), "Navy Apron"),
        ((154, 128, 66), "Taxiways"),
        ((18, 42, 58), "Tambak / Water"),
    ]:
        draw.rectangle([lx, ly - 7, lx + 14, ly + 7], fill=col, outline=(200, 210, 220))
        draw.text((lx + 20, ly - 8), txt, fill=(210, 222, 234), font=f_sm)
        lx += 130

    img.save(MAP_PNG)
    print("Wrote", MAP_PNG)


if __name__ == "__main__":
    main()
