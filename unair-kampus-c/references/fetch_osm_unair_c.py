"""
Fetch complete OpenStreetMap geometry for Universitas Airlangga (UNAIR) Kampus C (MERR-C, Mulyorejo, Surabaya):
- Campus perimeter (amenity=university / landuse)
- All buildings inside & around Kampus C (Rektorat/Kantor Manajemen, Masjid Ulul 'Azmi, ACC, GKB/Nano/FTMM,
  Nanizar Zaman Joenoes/FF, FST, FKM, FKH, RSHP, FKp, FPK, RSUA, ITD, Perpustakaan, Student Center, GOR, Asrama, etc.)
- Water bodies (Danau Cinta Airlangga, ponds, canals)
- Roads (MERR / Jl. Dr. Ir. H. Soekarno, internal campus ring roads, walkways, parking)
- Green spaces / parks / sports pitches & gates

Outputs:
- osm_unair_c_full.json
- unair_c_metrics.json (local metric XY coordinates in meters, center, bounding box, area_m2, levels, height, category)
- unair_c_blueprint.png (2000x1600 high-resolution labeled CAD-style blueprint map)
"""
import json
import math
import os
import urllib.parse
import urllib.request
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_JSON = os.path.join(OUT_DIR, "osm_unair_c_full.json")
METRICS_JSON = os.path.join(OUT_DIR, "unair_c_metrics.json")
MAP_PNG = os.path.join(OUT_DIR, "unair_c_blueprint.png")

# Generous bounding box covering entire UNAIR Kampus C + MERR frontage + RSUA + Asrama + FPK
BBOX = (-7.2735, 112.7805, -7.2625, 112.7935)  # south, west, north, east
BBOX_STR = f"{BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]}"

QUERY = f"""[out:json][timeout:45];
(
  way["amenity"="university"]({BBOX_STR});
  relation["amenity"="university"]({BBOX_STR});
  way["building"]({BBOX_STR});
  relation["building"]({BBOX_STR});
  way["natural"="water"]({BBOX_STR});
  way["waterway"]({BBOX_STR});
  way["leisure"~"park|pitch|garden|sports_centre|stadium"]({BBOX_STR});
  way["landuse"~"grass|recreation_ground|meadow|forest|basin"]({BBOX_STR});
  way["amenity"~"parking|place_of_worship|hospital|library|university|college"]({BBOX_STR});
  way["highway"~"trunk|primary|secondary|tertiary|unclassified|residential|service|footway|path|pedestrian"]({BBOX_STR});
  node["barrier"="gate"]({BBOX_STR});
  node["entrance"]({BBOX_STR});
  node["name"]({BBOX_STR});
);
out geom;"""

HOSTS = [
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]


def fetch_osm():
    last_err = None
    for host in HOSTS:
        url = host + "?data=" + urllib.parse.quote(QUERY)
        print(f"Fetching OSM for UNAIR Kampus C from {host} ...")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "3DStudioLabResearch/1.0"})
            with urllib.request.urlopen(req, timeout=50) as r:
                d = json.loads(r.read().decode("utf-8"))
                if d.get("elements"):
                    print(f"Success: {len(d['elements'])} elements from {host}")
                    return d, host
        except Exception as e:
            print(f"Failed {host}: {e}")
            last_err = e
    raise RuntimeError(f"All Overpass mirrors failed: {last_err}")


def latlon_to_local(lat, lon, lat0, lon0):
    m_lat = 111320.0
    m_lon = 111320.0 * math.cos(math.radians(lat0))
    return ((lon - lon0) * m_lon, (lat - lat0) * m_lat)


def get_font(size):
    for p in [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]:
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


def point_in_poly(x, y, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def extract_geom_pts(el):
    if el.get("geometry"):
        return [(p["lat"], p["lon"]) for p in el["geometry"]]
    if el.get("type") == "relation" and el.get("members"):
        # Take outer ring(s)
        for m in el["members"]:
            if m.get("role") == "outer" and m.get("geometry"):
                return [(p["lat"], p["lon"]) for p in m["geometry"]]
    if "lat" in el and "lon" in el:
        return [(el["lat"], el["lon"])]
    return []


def bbox_metrics(pts_xy):
    xs = [p[0] for p in pts_xy]
    ys = [p[1] for p in pts_xy]
    return {
        "center_xy": [round(0.5 * (min(xs) + max(xs)), 1), round(0.5 * (min(ys) + max(ys)), 1)],
        "size_xy": [round(max(xs) - min(xs), 1), round(max(ys) - min(ys), 1)],
        "min_xy": [round(min(xs), 1), round(min(ys), 1)],
        "max_xy": [round(max(xs), 1), round(max(ys), 1)],
        "area_m2": round(poly_area(pts_xy), 1),
    }


def main():
    if os.path.exists(RAW_JSON) and os.path.getsize(RAW_JSON) > 10000:
        print(f"Loading cached {RAW_JSON} ...")
        with open(RAW_JSON, "r", encoding="utf-8") as f:
            data = json.load(f)
        host = "cache"
    else:
        data, host = fetch_osm()
        with open(RAW_JSON, "w", encoding="utf-8") as f:
            json.dump(data, f)

    elements = data.get("elements", [])

    # Find campus polygon (amenity=university containing Airlangga / Kampus C)
    campus_poly_ll = None
    campus_el = None
    for el in elements:
        tags = el.get("tags", {})
        nm = (tags.get("name") or "").lower()
        if tags.get("amenity") == "university" and ("airlangga" in nm or "kampus c" in nm or "unair" in nm):
            pts = extract_geom_pts(el)
            if len(pts) >= 4:
                if campus_poly_ll is None or len(pts) > len(campus_poly_ll):
                    campus_poly_ll = pts
                    campus_el = el

    if campus_poly_ll:
        lats = [p[0] for p in campus_poly_ll]
        lons = [p[1] for p in campus_poly_ll]
        lat0 = 0.5 * (min(lats) + max(lats))
        lon0 = 0.5 * (min(lons) + max(lons))
        print(f"Campus polygon found: '{campus_el['tags'].get('name')}' ({len(campus_poly_ll)} pts), center=({lat0:.6f}, {lon0:.6f})")
    else:
        lat0, lon0 = -7.2672, 112.7855
        print(f"Campus polygon not found; using default center=({lat0:.6f}, {lon0:.6f})")

    def to_xy(lat, lon):
        return latlon_to_local(lat, lon, lat0, lon0)

    campus_poly_xy = [to_xy(la, lo) for la, lo in campus_poly_ll] if campus_poly_ll else None
    campus_box = bbox_metrics(campus_poly_xy) if campus_poly_xy else None

    # Tight campus filter box (with 60m margin around campus polygon, or default box)
    if campus_box:
        cx_min = campus_box["min_xy"][0] - 60
        cx_max = campus_box["max_xy"][0] + 60
        cy_min = campus_box["min_xy"][1] - 60
        cy_max = campus_box["max_xy"][1] + 60
    else:
        cx_min, cx_max, cy_min, cy_max = -520, 560, -520, 520

    def in_campus_area(pts_xy):
        cx = sum(p[0] for p in pts_xy) / len(pts_xy)
        cy = sum(p[1] for p in pts_xy) / len(pts_xy)
        if campus_poly_xy and point_in_poly(cx, cy, campus_poly_xy):
            return True
        return (cx_min <= cx <= cx_max) and (cy_min <= cy <= cy_max)

    buildings_campus = []
    named_buildings = []
    water_features = []
    green_features = []
    parking_features = []
    roads = []
    named_pois = []
    gates = []

    for el in elements:
        tags = el.get("tags", {})
        pts_ll = extract_geom_pts(el)
        if not pts_ll:
            continue
        pts_xy = [to_xy(la, lo) for la, lo in pts_ll]
        nm = tags.get("name") or ""
        bldg = tags.get("building") or ""
        hw = tags.get("highway") or ""
        nat = tags.get("natural") or ""
        ww = tags.get("waterway") or ""
        leis = tags.get("leisure") or ""
        lu = tags.get("landuse") or ""
        am = tags.get("amenity") or ""

        if el.get("type") == "node":
            if not in_campus_area(pts_xy):
                continue
            if tags.get("barrier") == "gate" or tags.get("entrance"):
                gates.append({
                    "id": el["id"],
                    "name": nm or tags.get("barrier") or tags.get("entrance"),
                    "xy": [round(pts_xy[0][0], 1), round(pts_xy[0][1], 1)],
                    "latlon": [round(pts_ll[0][0], 6), round(pts_ll[0][1], 6)],
                })
            elif nm:
                named_pois.append({
                    "id": el["id"],
                    "name": nm,
                    "amenity": am or leis or tags.get("office") or tags.get("shop") or "",
                    "xy": [round(pts_xy[0][0], 1), round(pts_xy[0][1], 1)],
                    "latlon": [round(pts_ll[0][0], 6), round(pts_ll[0][1], 6)],
                })
            continue

        # Ways / Relations
        if hw and len(pts_xy) >= 2:
            roads.append({"highway": hw, "name": nm, "pts": pts_xy})
        elif (nat == "water" or ww) and len(pts_xy) >= 2:
            if in_campus_area(pts_xy):
                water_features.append({
                    "id": el["id"],
                    "name": nm or nat or ww,
                    "is_poly": len(pts_xy) >= 3 and nat == "water",
                    "pts": pts_xy,
                    **bbox_metrics(pts_xy),
                })
        elif (leis or lu in ("grass", "recreation_ground", "meadow", "forest", "basin")) and len(pts_xy) >= 3:
            if in_campus_area(pts_xy):
                green_features.append({
                    "id": el["id"],
                    "name": nm or leis or lu,
                    "kind": leis or lu,
                    "pts": pts_xy,
                    **bbox_metrics(pts_xy),
                })
        elif am == "parking" and len(pts_xy) >= 3:
            if in_campus_area(pts_xy):
                parking_features.append({
                    "id": el["id"],
                    "name": nm or "Parking",
                    "pts": pts_xy,
                    **bbox_metrics(pts_xy),
                })
        elif bldg and len(pts_xy) >= 3:
            if in_campus_area(pts_xy):
                m = bbox_metrics(pts_xy)
                cx = sum(p[0] for p in pts_xy) / len(pts_xy)
                cy = sum(p[1] for p in pts_xy) / len(pts_xy)
                inside_strict = bool(campus_poly_xy and point_in_poly(cx, cy, campus_poly_xy))
                rec = {
                    "id": el["id"],
                    "name": nm,
                    "building": bldg,
                    "levels": tags.get("building:levels"),
                    "height": tags.get("height"),
                    "amenity": am,
                    "inside_campus_poly": inside_strict,
                    "latlon": [round(sum(p[0] for p in pts_ll) / len(pts_ll), 6), round(sum(p[1] for p in pts_ll) / len(pts_ll), 6)],
                    **m,
                    "pts": pts_xy,
                }
                buildings_campus.append(rec)
                if nm:
                    named_buildings.append({k: v for k, v in rec.items() if k != "pts"})

    # Deduplicate & sort named buildings by area desc
    named_buildings.sort(key=lambda b: (-b["area_m2"], b["name"]))

    # Save metrics JSON (without raw pts arrays to keep it clean & readable)
    metrics = {
        "source_host": host,
        "origin_latlon": [round(lat0, 6), round(lon0, 6)],
        "campus_polygon_name": campus_el["tags"].get("name") if campus_el else None,
        "campus_bounds_m": campus_box,
        "summary": {
            "total_osm_elements": len(elements),
            "campus_area_buildings": len(buildings_campus),
            "strict_inside_buildings": sum(1 for b in buildings_campus if b["inside_campus_poly"]),
            "named_buildings": len(named_buildings),
            "water_features": len(water_features),
            "green_features": len(green_features),
            "parking_lots": len(parking_features),
            "gates": len(gates),
            "named_pois": len(named_pois),
        },
        "named_buildings": named_buildings,
        "water_features": [{k: v for k, v in w.items() if k != "pts"} for w in water_features],
        "green_features": [{k: v for k, v in g.items() if k != "pts"} for g in green_features],
        "parking_features": [{k: v for k, v in p.items() if k != "pts"} for p in parking_features],
        "gates": gates,
        "named_pois": named_pois,
    }
    with open(METRICS_JSON, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2, ensure_ascii=False)
    print(f"Saved {METRICS_JSON}")
    print(f"Summary: {json.dumps(metrics['summary'])}")

    # Render CAD-style blueprint PNG (2000 x 1600)
    W, H = 2000, 1600
    img = Image.new("RGB", (W, H), (14, 19, 27))
    draw = ImageDraw.Draw(img)

    margin_l, margin_r, margin_t, margin_b = 70, 70, 90, 70
    span_x = (cx_max - cx_min) + 120
    span_y = (cy_max - cy_min) + 120
    scale = min((W - margin_l - margin_r) / span_x, (H - margin_t - margin_b) / span_y)
    mid_x = 0.5 * (cx_min + cx_max)
    mid_y = 0.5 * (cy_min + cy_max)

    def px(x, y):
        return (
            int(W * 0.5 + (x - mid_x) * scale),
            int(H * 0.5 + 10 - (y - mid_y) * scale),
        )

    # 100m grid
    gx0 = int(math.floor((cx_min - 100) / 100.0)) * 100
    gx1 = int(math.ceil((cx_max + 100) / 100.0)) * 100
    gy0 = int(math.floor((cy_min - 100) / 100.0)) * 100
    gy1 = int(math.ceil((cy_max + 100) / 100.0)) * 100
    for gx in range(gx0, gx1 + 1, 100):
        p1, p2 = px(gx, gy0), px(gx, gy1)
        draw.line([p1, p2], fill=(24, 34, 48), width=1)
    for gy in range(gy0, gy1 + 1, 100):
        p1, p2 = px(gx0, gy), px(gx1, gy)
        draw.line([p1, p2], fill=(24, 34, 48), width=1)

    # Campus perimeter
    if campus_poly_xy:
        draw.polygon([px(x, y) for x, y in campus_poly_xy], fill=(20, 30, 42), outline=(80, 175, 255))

    # Green spaces
    for g in green_features:
        pts_p = [px(x, y) for x, y in g["pts"]]
        if len(pts_p) >= 3:
            draw.polygon(pts_p, fill=(24, 58, 42), outline=(46, 110, 74))

    # Water (Danau Cinta, canals)
    for w in water_features:
        pts_p = [px(x, y) for x, y in w["pts"]]
        if w["is_poly"] and len(pts_p) >= 3:
            draw.polygon(pts_p, fill=(22, 92, 148), outline=(72, 178, 240))
        elif len(pts_p) >= 2:
            draw.line(pts_p, fill=(40, 120, 180), width=2)

    # Parking
    for pk in parking_features:
        pts_p = [px(x, y) for x, y in pk["pts"]]
        if len(pts_p) >= 3:
            draw.polygon(pts_p, fill=(36, 40, 50), outline=(75, 82, 96))

    # Roads
    road_styles = {
        "trunk": ((230, 165, 65), 7),
        "primary": ((215, 155, 65), 6),
        "secondary": ((170, 145, 95), 4),
        "tertiary": ((135, 130, 115), 3),
        "unclassified": ((100, 105, 115), 2),
        "residential": ((80, 88, 98), 2),
        "service": ((72, 82, 94), 2),
        "footway": ((55, 70, 82), 1),
        "path": ((55, 70, 82), 1),
        "pedestrian": ((65, 82, 96), 2),
    }
    for r in roads:
        col, wd = road_styles.get(r["highway"], ((80, 88, 98), 1))
        pts_p = [px(x, y) for x, y in r["pts"]]
        if len(pts_p) >= 2:
            draw.line(pts_p, fill=col, width=wd)

    # Buildings
    for b in buildings_campus:
        pts_p = [px(x, y) for x, y in b["pts"]]
        if len(pts_p) < 3:
            continue
        if b["name"]:
            fill = (68, 128, 198) if b["inside_campus_poly"] else (58, 92, 130)
            outl = (165, 218, 255)
        else:
            fill = (42, 62, 86) if b["inside_campus_poly"] else (32, 42, 56)
            outl = (86, 112, 140)
        draw.polygon(pts_p, fill=fill, outline=outl)

    # Labels for named buildings
    f_title = get_font(26)
    f_sub = get_font(15)
    f_lbl = get_font(12)
    placed_boxes = []
    for b in buildings_campus:
        if not b["name"] or b["area_m2"] < 180:
            continue
        cx, cy = px(b["center_xy"][0], b["center_xy"][1])
        txt = b["name"]
        if len(txt) > 30:
            txt = txt[:28] + ".."
        if b.get("levels"):
            txt += f" ({b['levels']}L)"
        tw = len(txt) * 6.5
        th = 15
        box = (cx - tw / 2, cy - th / 2, cx + tw / 2, cy + th / 2)
        overlap = any(not (box[2] < ob[0] or box[0] > ob[2] or box[3] < ob[1] or box[1] > ob[3]) for ob in placed_boxes)
        if not overlap:
            placed_boxes.append(box)
            draw.rectangle([box[0] - 2, box[1] - 1, box[2] + 2, box[3] + 1], fill=(10, 16, 24))
            draw.text((box[0], box[1]), txt, fill=(242, 248, 255), font=f_lbl)

    # Header & scale bar
    draw.rectangle([0, 0, W, 74], fill=(10, 14, 21))
    draw.text((28, 14), "UNAIR KAMPUS C (MERR-C MULYOREJO, SURABAYA) — OSM METRIC BLUEPRINT", fill=(240, 248, 255), font=f_title)
    draw.text((28, 46), f"Origin: ({lat0:.6f}, {lon0:.6f}) | Scale: 1 unit = 1 m | Grid: 100 m | Buildings: {len(buildings_campus)} ({len(named_buildings)} named) | Source: OpenStreetMap", fill=(155, 185, 215), font=f_sub)

    # 200m scale bar bottom-left
    sb_len = int(200 * scale)
    sx0, sy0 = 40, H - 36
    draw.rectangle([sx0, sy0, sx0 + sb_len, sy0 + 8], fill=(235, 242, 250))
    draw.text((sx0, sy0 - 20), "0", fill=(220, 230, 240), font=f_lbl)
    draw.text((sx0 + sb_len - 20, sy0 - 20), "200 m", fill=(220, 230, 240), font=f_lbl)

    img.save(MAP_PNG)
    print(f"Saved {MAP_PNG}")


if __name__ == "__main__":
    main()
