"""
Fetch deep AirNav Indonesia Surabaya & Juanda ATC Tower reference pack:
1. Sub-meter Esri World Imagery z=19 (~0.30 m/px) 3x3 mosaics of:
   - ATC Tower (63 m) + AOB + Grha Satu + Otoritas Bandara Wil. III
   - Gedung Radar (east of Terminal 1)
   - South Apron / Navy secondary tower (seen in PK-LEI photo)
2. Additional Wikimedia Commons AirNav / ATC Tower / VCR Console / Radome / SMR photos
"""
import io
import json
import math
import os
import re
import time
import urllib.parse
import urllib.request
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(OUT_DIR, "airnav_atc")
PHOTO_DIR = os.path.join(BASE_DIR, "photos")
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


def get_json(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def download_file(url, dest, timeout=22):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read()
    with open(dest, "wb") as f:
        f.write(data)
    return len(data)


def clean(s):
    return re.sub(r"<[^>]+>", "", str(s or "")).strip()


def get_font(size):
    for p in [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def fetch_z19_mosaics():
    os.makedirs(BASE_DIR, exist_ok=True)
    targets = [
        ("sat_z19_atc_tower_aob.jpg", "ATC Tower (63 m) + AOB + Otoritas + Grha Satu", -7.374128, 112.788091),
        ("sat_z19_gedung_radar.jpg", "Gedung Radar (ASR / MSSR East T1)", -7.374297, 112.800423),
        ("sat_z19_south_navy_tower.jpg", "South Apron / Navy Secondary Tower (SMR)", -7.383600, 112.782500),
    ]
    z = 19
    imgs = []
    for fn, lbl, lat, lon in targets:
        cx, cy = latlon_to_tile(lat, lon, z)
        canvas = Image.new("RGB", (768, 768), (18, 22, 28))
        ok = 0
        for ix, x in enumerate(range(cx - 1, cx + 2)):
            for iy, y in enumerate(range(cy - 1, cy + 2)):
                try:
                    t = fetch_tile(z, x, y)
                    canvas.paste(t, (ix * 256, iy * 256))
                    ok += 1
                    time.sleep(0.08)
                except Exception as e:
                    print(f"  tile err {fn} ({x},{y}): {e}")
        out_p = os.path.join(BASE_DIR, fn)
        canvas.save(out_p, quality=90)
        # Measure simple variance to check if tiles are real imagery (not blank placeholder)
        arr_ext = canvas.convert("L").getextrema()
        print(f"Saved {fn} ({ok}/9 tiles, luma extrema={arr_ext})")
        imgs.append((canvas, lbl))

    # Stitch 3-panel horizontal sheet (1800x640)
    sheet = Image.new("RGB", (1800, 640), (10, 14, 20))
    draw = ImageDraw.Draw(sheet)
    f_lbl = get_font(17)
    for i, (im, lbl) in enumerate(imgs):
        sq = im.resize((592, 592), Image.LANCZOS)
        px = 6 + i * 598
        sheet.paste(sq, (px, 42))
        draw.rectangle([px, 6, px + 592, 40], fill=(18, 26, 36))
        draw.text((px + 10, 11), lbl, fill=(238, 245, 252), font=f_lbl)
    sheet_p = os.path.join(BASE_DIR, "sat_z19_airnav_sheet.jpg")
    sheet.save(sheet_p, quality=90)
    print(f"Saved {sheet_p}")


def fetch_wikimedia_refs():
    os.makedirs(PHOTO_DIR, exist_ok=True)
    candidates = [
        ("AirNav_Radar", "File:Pelacakan pesawat melalui Airnav Radar.jpg"),
        ("Supadio_VCR", "File:Supadio Airport ATC View.jpg"),
        ("Budiarto_ATC", "File:Budiarto Airport ATC tower 260126.jpg"),
        ("Blimbingsari_ATC", "File:ATC tower Blimbingsari.jpg"),
    ]
    for tag, q in [
        ("VCR_Console", "ATC tower interior console"),
        ("Radome", "Airport surveillance radar radome"),
        ("SMR_Radar", "Surface movement radar"),
    ]:
        try:
            u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
                "action": "query", "list": "search", "srsearch": q, "srnamespace": 6, "srlimit": 5, "format": "json"
            })
            hits = get_json(u).get("query", {}).get("search", [])
            for h in hits:
                t = h["title"]
                if t.lower().endswith((".jpg", ".jpeg", ".png")):
                    candidates.append((tag, t))
            time.sleep(0.25)
        except Exception as e:
            print(f"search err {q}: {e}")

    # Batch imageinfo
    titles = list(dict.fromkeys(t for _, t in candidates))
    info_map = {}
    for i in range(0, len(titles), 20):
        try:
            u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
                "action": "query", "titles": "|".join(titles[i:i + 20]),
                "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
                "iiurlwidth": 960, "format": "json"
            })
            for pg in get_json(u).get("query", {}).get("pages", {}).values():
                t = pg.get("title")
                ii = (pg.get("imageinfo") or [None])[0]
                if t and ii and ii.get("mime") in ("image/jpeg", "image/png"):
                    info_map[t] = ii
            time.sleep(0.3)
        except Exception as e:
            print("info err:", e)

    # Select balanced up to 8 photos (max 2 per dynamic tag)
    selected, used_tag, seen = [], {}, set()
    for tag, t in candidates:
        if len(selected) >= 8:
            break
        if t in seen or t not in info_map:
            continue
        lim = 2 if tag in ("VCR_Console", "Radome", "SMR_Radar") else 1
        if used_tag.get(tag, 0) >= lim:
            continue
        seen.add(t)
        used_tag[tag] = used_tag.get(tag, 0) + 1
        selected.append((tag, t))

    credits, downloaded = [], []
    for idx, (tag, t) in enumerate(selected, 1):
        ii = info_map[t]
        url = ii.get("thumburl") or ii.get("url")
        ext = ".png" if ii.get("mime") == "image/png" or url.lower().endswith(".png") else ".jpg"
        fn = f"{idx:02d}_{tag}{ext}"
        dest = os.path.join(PHOTO_DIR, fn)
        try:
            sz = download_file(url, dest)
            meta = ii.get("extmetadata") or {}
            credits.append({
                "file": fn,
                "tag": tag,
                "title": t,
                "url": ii.get("descriptionurl") or url,
                "size_bytes": sz,
                "artist": clean((meta.get("Artist") or {}).get("value")),
                "license": clean((meta.get("LicenseShortName") or {}).get("value")),
            })
            downloaded.append((fn, tag, t))
            print(f"  [{idx:02d}] {fn} ({sz/1024:.0f} KB) <- {t}")
            time.sleep(0.35)
        except Exception as e:
            print(f"  FAIL {t}: {e}")

    with open(os.path.join(PHOTO_DIR, "credits.json"), "w", encoding="utf-8") as f:
        json.dump(credits, f, indent=2, ensure_ascii=False)

    # Contact sheet 4x2 (1600x800)
    W, H = 1600, 800
    tw, th = W // 4, H // 2
    sheet = Image.new("RGB", (W, H), (14, 18, 24))
    draw = ImageDraw.Draw(sheet)
    f_lbl = get_font(12)
    for i, (fn, tag, t) in enumerate(downloaded[:8]):
        try:
            im = Image.open(os.path.join(PHOTO_DIR, fn)).convert("RGB")
            sr, dr = im.width / im.height, tw / th
            if sr > dr:
                nw = int(im.height * dr)
                im = im.crop(((im.width - nw) // 2, 0, (im.width + nw) // 2, im.height))
            else:
                nh = int(im.width / dr)
                im = im.crop((0, (im.height - nh) // 2, im.width, (im.height + nh) // 2))
            im = im.resize((tw - 4, th - 4), Image.LANCZOS)
            gx, gy = (i % 4) * tw + 2, (i // 4) * th + 2
            sheet.paste(im, (gx, gy))
            draw.rectangle([gx, gy + th - 28, gx + tw - 4, gy + th - 4], fill=(0, 0, 0))
            draw.text((gx + 6, gy + th - 23), f"[{tag}] {t.replace('File:','')[:30]}", fill=(242, 247, 252), font=f_lbl)
        except Exception as e:
            print("tile err:", fn, e)
    sp = os.path.join(BASE_DIR, "airnav_ref_photos_sheet.jpg")
    sheet.save(sp, quality=88)
    print(f"Saved {sp} ({len(downloaded)} photos)")


if __name__ == "__main__":
    fetch_z19_mosaics()
    fetch_wikimedia_refs()
