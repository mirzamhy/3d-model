"""
Gate 1 acquisition script for Gedung #4: Airlangga Convention Center (ACC) UNAIR.
1A. Download 12 curated Tier-1 YouTube reference videos via yt_dlp (with explicit ffmpeg_location).
1B. Extract official post-renovation photos from Ditsarpras UNAIR news 141 & 147.
1C. Fetch Google Satellite Zoom 20 (7x7 tiles = 1792x1792) + OSM 49-vertex overlay.
"""
import base64
import io
import json
import math
import os
import re
import time
import urllib.parse
import urllib.request
from PIL import Image, ImageDraw, ImageFont
import yt_dlp

ACC_DIR = os.path.dirname(os.path.abspath(__file__))
REF_DIR = os.path.dirname(ACC_DIR)
VID_DIR = os.path.join(ACC_DIR, "videos")
SHEET_DIR = os.path.join(ACC_DIR, "sheets")
BEST_DIR = os.path.join(ACC_DIR, "best_frames")
SARPRAS_DIR = os.path.join(ACC_DIR, "sarpras_photos")

for d in (VID_DIR, SHEET_DIR, BEST_DIR, SARPRAS_DIR):
    os.makedirs(d, exist_ok=True)

FFMPEG_BIN = r"C:\Users\mirza\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.1-full_build\bin"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"

ACC_LAT = -7.264583
ACC_LON = 112.783829

TIER1_VIDEOS = [
    ("acc01_mgXCScgijRM", "https://www.youtube.com/watch?v=mgXCScgijRM", "Safety Induction ACC UNAIR (FTMM, 2025)"),
    ("acc02_iTLEvUeKVQA", "https://www.youtube.com/watch?v=iTLEvUeKVQA", "Alur Kendaraan & Parkir PIMNAS 37 (UNAIRTV, 2024)"),
    ("acc03_x4AGuZXXnoY", "https://www.youtube.com/watch?v=x4AGuZXXnoY", "Alur Lalu Lintas Wisuda UNAIR (UNAIRTV, 2024)"),
    ("acc04_8P97TsAsG_o", "https://www.youtube.com/watch?v=8P97TsAsG_o", "job drone kampus unair c DJI Mini 2 (D4RU, 2025)"),
    ("acc05_c5F4y7ZO7w4", "https://www.youtube.com/watch?v=c5F4y7ZO7w4", "Flying a drone morning Airlangga C (Angkasa Rahardjo, 2026)"),
    ("acc06_MGB0BJyUoio", "https://www.youtube.com/watch?v=MGB0BJyUoio", "UNAIR KAMPUS C drone DJI NEO (Terbang Lagi, 2025)"),
    ("acc07_TSxcqkfC_eY", "https://www.youtube.com/watch?v=TSxcqkfC_eY", "AERIAL KAMPUS C UNAIR (Razerr Photograph)"),
    ("acc08_edLXo0FOIJc", "https://www.youtube.com/watch?v=edLXo0FOIJc", "Peresmian Tujuh Gedung Baru (UNAIRTV, 2025)"),
    ("acc09_FSsivx_4E6g", "https://www.youtube.com/watch?v=FSsivx_4E6g", "Tutup AEE 2025 (UNAIRTV, 2025)"),
    ("acc10_BNg7fz4XylU", "https://www.youtube.com/watch?v=BNg7fz4XylU", "Opening Ceremony PIMNAS 37 (UNAIRTV, 2024)"),
    ("acc11_OXSVEXPdElw", "https://www.youtube.com/watch?v=OXSVEXPdElw", "UNAIR KAMPUS C (Dani Dolan22, 2025)"),
    ("acc12_MYmZxUChCH4", "https://www.youtube.com/watch?v=MYmZxUChCH4", "Unair Surabaya 2021 Drone View (abbad skycity)"),
]


def download_videos():
    print("\n=== 1A. DOWNLOADING TIER-1 YOUTUBE VIDEOS ===")
    meta_path = os.path.join(VID_DIR, "acc_videos_metadata.json")
    existing = {}
    if os.path.exists(meta_path):
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                for rec in json.load(f):
                    existing[rec.get("slug")] = rec
        except Exception:
            pass

    meta_all = []
    for slug, url, label in TIER1_VIDEOS:
        out_mp4 = os.path.join(VID_DIR, f"{slug}.mp4")
        if os.path.exists(out_mp4) and os.path.getsize(out_mp4) > 50_000 and slug in existing:
            print(f"  [SKIP cached] {slug} ({existing[slug].get('size_mb')} MB)")
            meta_all.append(existing[slug])
            continue

        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "ffmpeg_location": FFMPEG_BIN,
            "format": "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/best[height<=720]/best",
            "merge_output_format": "mp4",
            "outtmpl": os.path.join(VID_DIR, f"{slug}.%(ext)s"),
            "overwrites": False,
            "socket_timeout": 20,
            "retries": 3,
        }
        print(f"  [GET] {slug} — {label}")
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                actual_file = out_mp4
                if not os.path.exists(actual_file):
                    for fn in os.listdir(VID_DIR):
                        if fn.startswith(slug + "."):
                            actual_file = os.path.join(VID_DIR, fn)
                            break
                sz_mb = round(os.path.getsize(actual_file) / (1024 * 1024), 2) if os.path.exists(actual_file) else 0
                rec = {
                    "slug": slug,
                    "id": info.get("id"),
                    "url": url,
                    "title": info.get("title"),
                    "channel": info.get("channel") or info.get("uploader"),
                    "upload_date": info.get("upload_date"),
                    "duration": info.get("duration"),
                    "duration_string": info.get("duration_string"),
                    "width": info.get("width"),
                    "height": info.get("height"),
                    "chapters": info.get("chapters") or [],
                    "size_mb": sz_mb,
                    "file": actual_file,
                    "status": "ok" if sz_mb > 0 else "missing_file",
                }
                meta_all.append(rec)
                print(f"    OK: {rec['title']} | {rec['upload_date']} | {rec['duration_string']} | {rec['width']}x{rec['height']} | {sz_mb} MB")
        except Exception as ex:
            err_s = str(ex).replace("\n", " ")[:240]
            print(f"    ERR {slug}: {err_s}")
            meta_all.append({
                "slug": slug,
                "url": url,
                "label": label,
                "status": "error",
                "error": err_s,
            })

    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta_all, f, indent=2, ensure_ascii=False)
    ok_n = sum(1 for r in meta_all if r.get("status") == "ok")
    print(f"Saved {meta_path} ({ok_n}/{len(TIER1_VIDEOS)} downloaded successfully)")


def fetch_sarpras_photos():
    print("\n=== 1B. EXTRACTING DITSARPRAS UNAIR PHOTOS (NEWS 141 & 147) ===")
    pages = [
        ("news141", "https://sarpras.unair.ac.id/news/141/show"),
        ("news147", "https://sarpras.unair.ac.id/news/147/show"),
    ]
    saved = []
    for tag, page_url in pages:
        try:
            req = urllib.request.Request(page_url, headers={"User-Agent": UA})
            html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
        except Exception as ex:
            print(f"  ERR fetching {page_url}: {ex}")
            continue

        # Collect <img src="..."> matches in order
        srcs = re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', html, re.I)
        idx = 0
        seen_urls = set()
        for src in srcs:
            src = src.strip()
            if src.startswith("data:image/"):
                m = re.match(r"data:image/(jpeg|jpg|png|webp);base64,(.*)", src, re.S | re.I)
                if not m:
                    continue
                ext = m.group(1).lower()
                if ext == "jpeg":
                    ext = "jpg"
                try:
                    raw = base64.b64decode(m.group(2))
                except Exception:
                    continue
                if len(raw) < 10_000:
                    continue
                idx += 1
                out_p = os.path.join(SARPRAS_DIR, f"{tag}_{idx:02d}.{ext}")
                with open(out_p, "wb") as f:
                    f.write(raw)
                saved.append((out_p, len(raw), "inline_base64"))
                print(f"  SAVED {os.path.basename(out_p)} ({len(raw)//1024} KB, base64)")
            else:
                abs_url = urllib.parse.urljoin(page_url, src)
                if abs_url in seen_urls:
                    continue
                seen_urls.add(abs_url)
                low = abs_url.lower()
                if not any(k in low for k in ("news_", "/news/", "storage", "upload", "acc", "plaza")):
                    continue
                try:
                    r2 = urllib.request.Request(abs_url, headers={"User-Agent": UA, "Referer": page_url})
                    raw = urllib.request.urlopen(r2, timeout=20).read()
                except Exception as ex:
                    print(f"  ERR img {abs_url}: {ex}")
                    continue
                if len(raw) < 10_000:
                    continue
                ext = "jpg"
                for cand in (".png", ".webp", ".jpeg", ".jpg"):
                    if cand in low:
                        ext = "jpg" if cand == ".jpeg" else cand[1:]
                        break
                idx += 1
                out_p = os.path.join(SARPRAS_DIR, f"{tag}_{idx:02d}.{ext}")
                with open(out_p, "wb") as f:
                    f.write(raw)
                saved.append((out_p, len(raw), abs_url))
                print(f"  SAVED {os.path.basename(out_p)} ({len(raw)//1024} KB, {abs_url})")
    print(f"Total Sarpras photos saved: {len(saved)}")


def latlon_to_frac_tile(lat, lon, z):
    n = 2 ** z
    x = (lon + 180.0) / 360.0 * n
    y = (1.0 - math.log(math.tan(math.radians(lat)) + 1.0 / math.cos(math.radians(lat))) / math.pi) / 2.0 * n
    return x, y


def fetch_google_tile(z, x, y):
    for host in ("mt1", "mt0", "mt2", "mt3"):
        url = f"https://{host}.google.com/vt/lyrs=s&x={x}&y={y}&z={z}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=15) as r:
                raw = r.read()
                im = Image.open(io.BytesIO(raw)).convert("RGB")
                if im.size == (256, 256):
                    return im, f"google_{host}_z{z}"
        except Exception:
            time.sleep(0.15)
    return None, "fail"


def fetch_esri_tile(z, x, y):
    url = f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=15) as r:
            return Image.open(io.BytesIO(r.read())).convert("RGB"), f"esri_z{z}"
    except Exception:
        return None, "fail"


def get_font(size):
    for p in (r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\arial.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def latlon_to_meters_local(lat, lon, lat0, lon0):
    m_per_lat = 111320.0
    m_per_lon = 111320.0 * math.cos(math.radians(lat0))
    return (lon - lon0) * m_per_lon, (lat - lat0) * m_per_lat


def fetch_satellite_and_overlay():
    print("\n=== 1C. FETCHING GOOGLE SATELLITE Z=20 + OSM 49-VERTEX OVERLAY ===")
    z = 20
    cx_f, cy_f = latlon_to_frac_tile(ACC_LAT, ACC_LON, z)
    cx, cy = int(cx_f), int(cy_f)
    half = 3  # 7x7 grid = 1792x1792 px
    x0, x1 = cx - half, cx + half
    y0, y1 = cy - half, cy + half
    W = (x1 - x0 + 1) * 256
    H = (y1 - y0 + 1) * 256

    canvas = Image.new("RGB", (W, H), (20, 24, 30))
    g_ok = 0
    g_fail = 0
    for ix, tx in enumerate(range(x0, x1 + 1)):
        for iy, ty in enumerate(range(y0, y1 + 1)):
            im, src = fetch_google_tile(z, tx, ty)
            if im is not None:
                canvas.paste(im, (ix * 256, iy * 256))
                g_ok += 1
            else:
                g_fail += 1
            time.sleep(0.05)

    source_tag = f"Google Satellite z=20 ({g_ok}/49 tiles)"
    if g_ok < 25:
        print(f"  Google z=20 mostly failed ({g_ok}/49); trying Esri z=19 fallback...")
        z = 19
        cx_f, cy_f = latlon_to_frac_tile(ACC_LAT, ACC_LON, z)
        cx, cy = int(cx_f), int(cy_f)
        half = 3
        x0, x1 = cx - half, cx + half
        y0, y1 = cy - half, cy + half
        W = (x1 - x0 + 1) * 256
        H = (y1 - y0 + 1) * 256
        canvas = Image.new("RGB", (W, H), (20, 24, 30))
        e_ok = 0
        for ix, tx in enumerate(range(x0, x1 + 1)):
            for iy, ty in enumerate(range(y0, y1 + 1)):
                im, src = fetch_esri_tile(z, tx, ty)
                if im is not None:
                    canvas.paste(im, (ix * 256, iy * 256))
                    e_ok += 1
                time.sleep(0.05)
        source_tag = f"Esri World Imagery z=19 ({e_ok}/49 tiles)"

    sat_raw_path = os.path.join(ACC_DIR, "sat_z20_acc.jpg")
    canvas.save(sat_raw_path, quality=95)
    print(f"  Saved {sat_raw_path} [{W}x{H}] — {source_tag}")

    # Meters per pixel at this latitude and zoom
    mpp = 156543.03392 * math.cos(math.radians(ACC_LAT)) / (2 ** z)
    print(f"  Ground sampling: {mpp:.4f} m/px (~{W * mpp:.1f} x {H * mpp:.1f} m coverage)")

    # Draw OSM overlay
    osm_path = os.path.join(REF_DIR, "osm_unair_c_full.json")
    with open(osm_path, "r", encoding="utf-8") as f:
        osm = json.load(f)

    def to_px(lat, lon):
        fx, fy = latlon_to_frac_tile(lat, lon, z)
        return (fx - x0) * 256.0, (fy - y0) * 256.0

    overlay = canvas.copy().convert("RGBA")
    draw = ImageDraw.Draw(overlay, "RGBA")
    f_lbl = get_font(18)
    f_sm = get_font(13)
    f_title = get_font(22)

    acc_geom = None
    plaza_geom = None
    nearby_ways = []
    for e in osm.get("elements", []):
        if e.get("type") != "way":
            continue
        eid = e.get("id")
        geom = e.get("geometry") or []
        if not geom:
            continue
        tags = e.get("tags") or {}
        if eid == 119517918:
            acc_geom = geom
        elif eid == 684891922:
            plaza_geom = geom
        elif "building" in tags or "highway" in tags:
            pts = [to_px(p["lat"], p["lon"]) for p in geom]
            if any(0 <= px <= W and 0 <= py <= H for px, py in pts):
                nearby_ways.append((eid, tags, geom, pts))

    # Draw faint neighboring buildings
    for eid, tags, geom, pts in nearby_ways:
        if "building" in tags and len(pts) >= 3:
            draw.polygon(pts, outline=(255, 255, 255, 95))
            name = tags.get("name", "")
            if name:
                mx = sum(p[0] for p in pts) / len(pts)
                my = sum(p[1] for p in pts) / len(pts)
                if 20 < mx < W - 20 and 20 < my < H - 20:
                    draw.text((mx - 40, my - 8), name[:24], fill=(255, 255, 255, 190), font=f_sm)

    # Plaza Airlangga
    if plaza_geom:
        ppts = [to_px(p["lat"], p["lon"]) for p in plaza_geom]
        draw.polygon(ppts, fill=(255, 215, 0, 32), outline=(255, 215, 0, 235))
        for i in range(len(ppts)):
            a = ppts[i]
            b = ppts[(i + 1) % len(ppts)]
            draw.line([a, b], fill=(255, 215, 0, 240), width=3)
        mx = sum(p[0] for p in ppts) / len(ppts)
        my = sum(p[1] for p in ppts) / len(ppts)
        draw.text((mx - 75, my - 10), "Plaza Airlangga (684891922)", fill=(255, 230, 80, 255), font=f_lbl)

    # ACC 49-vertex polygon
    if acc_geom:
        # Remove duplicated closing vertex if present
        g = acc_geom[:-1] if len(acc_geom) > 2 and acc_geom[0] == acc_geom[-1] else acc_geom
        apts = [to_px(p["lat"], p["lon"]) for p in g]
        draw.polygon(apts, fill=(0, 235, 255, 32), outline=(0, 240, 255, 255))
        for i in range(len(apts)):
            a = apts[i]
            b = apts[(i + 1) % len(apts)]
            draw.line([a, b], fill=(0, 245, 255, 255), width=4)
            # Segment length in meters
            x1m, y1m = latlon_to_meters_local(g[i]["lat"], g[i]["lon"], ACC_LAT, ACC_LON)
            x2m, y2m = latlon_to_meters_local(g[(i + 1) % len(g)]["lat"], g[(i + 1) % len(g)]["lon"], ACC_LAT, ACC_LON)
            seg_len = math.hypot(x2m - x1m, y2m - y1m)
            if seg_len >= 6.5:
                midx = (a[0] + b[0]) * 0.5
                midy = (a[1] + b[1]) * 0.5
                draw.rectangle([midx - 22, midy - 9, midx + 22, midy + 9], fill=(0, 20, 32, 200))
                draw.text((midx - 19, midy - 8), f"{seg_len:.1f}m", fill=(160, 255, 255, 255), font=f_sm)

        # Label key vertices every 3rd vertex or corner angles
        for i, (px, py) in enumerate(apts):
            draw.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(255, 90, 90, 255), outline=(255, 255, 255, 255))
            if i % 3 == 0:
                draw.text((px + 5, py - 7), f"{i}", fill=(255, 230, 120, 255), font=f_sm)

        # Center crosshair + bbox
        xs = [p[0] for p in apts]
        ys = [p[1] for p in apts]
        draw.rectangle([min(xs), min(ys), max(xs), max(ys)], outline=(255, 80, 180, 150), width=2)
        cx_px, cy_px = to_px(ACC_LAT, ACC_LON)
        draw.line([(cx_px - 18, cy_px), (cx_px + 18, cy_px)], fill=(255, 255, 255, 240), width=2)
        draw.line([(cx_px, cy_px - 18), (cx_px, cy_px + 18)], fill=(255, 255, 255, 240), width=2)
        print(f"  ACC OSM polygon: {len(g)} unique vertices (raw={len(acc_geom)})")
        print(f"  ACC pixel bbox: x=[{min(xs):.1f},{max(xs):.1f}] y=[{min(ys):.1f},{max(ys):.1f}] => {(max(xs)-min(xs))*mpp:.2f}m x {(max(ys)-min(ys))*mpp:.2f}m")
        # Save exact vertex table in local meters relative to ACC center
        verts_m = []
        for i, p in enumerate(g):
            xm, ym = latlon_to_meters_local(p["lat"], p["lon"], ACC_LAT, ACC_LON)
            verts_m.append({"idx": i, "lat": p["lat"], "lon": p["lon"], "dx_m": round(xm, 3), "dy_m": round(ym, 3)})
        with open(os.path.join(ACC_DIR, "acc_osm_vertices_local_m.json"), "w", encoding="utf-8") as vf:
            json.dump({
                "way_id": 119517918,
                "center_lat": ACC_LAT,
                "center_lon": ACC_LON,
                "zoom": z,
                "mpp": mpp,
                "tile_x0": x0, "tile_y0": y0,
                "canvas_w": W, "canvas_h": H,
                "vertices": verts_m,
            }, vf, indent=2)

    # Top title banner
    draw.rectangle([0, 0, W, 48], fill=(8, 14, 22, 215))
    draw.text((16, 11), f"ACC UNAIR (way 119517918) + Plaza Airlangga  |  {source_tag}  |  {mpp:.3f} m/px", fill=(235, 248, 255, 255), font=f_title)

    # North arrow (top right)
    nx, ny = W - 64, 120
    draw.ellipse([nx - 34, ny - 34, nx + 34, ny + 34], fill=(8, 14, 22, 200), outline=(255, 255, 255, 200), width=2)
    draw.polygon([(nx, ny - 26), (nx - 10, ny + 12), (nx, ny + 4), (nx + 10, ny + 12)], fill=(255, 90, 90, 255))
    draw.text((nx - 6, ny + 14), "N", fill=(255, 255, 255, 255), font=f_lbl)

    # 20 m scale bar (bottom left)
    bar_px = 20.0 / mpp
    bx, by = 36, H - 56
    draw.rectangle([bx - 12, by - 26, bx + bar_px + 20, by + 18], fill=(8, 14, 22, 210))
    draw.rectangle([bx, by, bx + bar_px, by + 8], fill=(255, 255, 255, 255))
    draw.rectangle([bx, by, bx + bar_px / 2, by + 8], fill=(0, 235, 255, 255))
    draw.text((bx, by - 22), "0", fill=(255, 255, 255, 255), font=f_sm)
    draw.text((bx + bar_px / 2 - 12, by - 22), "10 m", fill=(255, 255, 255, 255), font=f_sm)
    draw.text((bx + bar_px - 16, by - 22), "20 m", fill=(255, 255, 255, 255), font=f_sm)

    # Cardinal labels
    draw.text((W // 2 - 20, 56), "UTARA (N)", fill=(255, 255, 255, 220), font=f_lbl)
    draw.text((W // 2 - 35, H - 34), "SELATAN (S)", fill=(255, 255, 255, 220), font=f_lbl)
    draw.text((14, H // 2), "BARAT (W / MERR)", fill=(255, 255, 255, 220), font=f_lbl)
    draw.text((W - 150, H // 2), "TIMUR (E / GOR)", fill=(255, 255, 255, 220), font=f_lbl)

    ov_path = os.path.join(ACC_DIR, "sat_z20_acc_osm_overlay.jpg")
    overlay.convert("RGB").save(ov_path, quality=94)
    print(f"  Saved {ov_path}")


if __name__ == "__main__":
    download_videos()
    fetch_sarpras_photos()
    fetch_satellite_and_overlay()
    print("\nALL DONE!")
