"""
Collect 12 diverse real-world Wikimedia Commons reference photos of Juanda International Airport
(T1, T2, apron, night, aircraft, Garuda 737-800, Citilink/Lion liveries, ATC tower if available),
save photos + credits.json, and stitch a 4x3 contact sheet juanda_photos_sheet.png.
"""
import json
import os
import time
import urllib.parse
import urllib.request
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
PHOTO_DIR = os.path.join(OUT_DIR, "photos")
SHEET_PNG = os.path.join(OUT_DIR, "juanda_photos_sheet.png")
UA = "3DStudioLabResearch/1.0 (https://github.com; educational 3d reference study)"


def get_json(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def download_file(url, dest, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read()
    with open(dest, "wb") as f:
        f.write(data)
    return len(data)


def list_category(cat, limit=30):
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query",
        "list": "categorymembers",
        "cmtitle": cat,
        "cmtype": "file",
        "cmlimit": limit,
        "format": "json",
    })
    d = get_json(u)
    return [m["title"] for m in d.get("query", {}).get("categorymembers", [])]


def search_files(q, limit=8):
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query",
        "list": "search",
        "srsearch": q,
        "srnamespace": 6,
        "srlimit": limit,
        "format": "json",
    })
    d = get_json(u)
    return [h["title"] for h in d.get("query", {}).get("search", [])]


def get_image_info(titles):
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query",
        "titles": "|".join(titles[:40]),
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 960,
        "format": "json",
    })
    d = get_json(u)
    return d.get("query", {}).get("pages", {})


def clean_html(s):
    if not s:
        return ""
    import re
    return re.sub(r"<[^>]+>", "", str(s)).strip()


def get_font(size):
    for p in [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def main():
    os.makedirs(PHOTO_DIR, exist_ok=True)

    # Curated priority candidate titles
    candidates = [
        ("T1_ext", "File:JuandaAirportTerminal1-2.png"),
        ("T2_ext", "File:JuandaAirprotTerminal2-1.png"),
        ("Juanda4", "File:Juanda4.jpg"),
        ("Juanda_main", "File:Bandar Udara Internasional Juanda.jpg"),
        ("Juanda_01", "File:Bandar Udara Internasional Juanda (01).jpg"),
        ("Juanda_02", "File:Bandar Udara Internasional Juanda (02).jpg"),
        ("Juanda_03", "File:Bandar Udara Internasional Juanda (03).jpg"),
        ("Juanda23_1", "File:Bandara Juanda (25-03-2023)-1.jpg"),
        ("Juanda23_3", "File:Bandara Juanda (25-03-2023)-3.jpg"),
        ("Juanda23_6", "File:Bandara Juanda (25-03-2023)-6.jpg"),
        ("Juanda24_1", "File:Bandara Juanda 08-06-24~1.jpg"),
    ]

    # Add dynamic category / search hits
    try:
        for t in list_category("Category:Juanda_International_Airport_at_night", 10):
            candidates.append(("Night", t))
    except Exception as e:
        print("Night cat err:", e)
    try:
        for t in list_category("Category:Aircraft_at_Juanda_International_Airport", 12):
            candidates.append(("Aircraft_SUB", t))
    except Exception as e:
        print("Aircraft cat err:", e)
    for tag, q in [
        ("Tower", "Juanda Airport control tower"),
        ("Garuda_B738", "Garuda Indonesia Boeing 737-800 PK-"),
        ("Citilink_A320", "Citilink Airbus A320 PK-"),
        ("Lion_B738", "Lion Air Boeing 737-800 PK-"),
    ]:
        try:
            for t in search_files(q, 4):
                candidates.append((tag, t))
            time.sleep(0.25)
        except Exception as e:
            print(f"Search {q} err:", e)

    # Deduplicate preserving order
    seen = set()
    uniq = []
    for tag, title in candidates:
        if title not in seen and title.lower().endswith((".jpg", ".jpeg", ".png")):
            seen.add(title)
            uniq.append((tag, title))

    print(f"Found {len(uniq)} candidate files on Wikimedia Commons")

    # Query metadata in batches
    info_map = {}
    for i in range(0, len(uniq), 25):
        batch = [t for _, t in uniq[i:i + 25]]
        try:
            pages = get_image_info(batch)
            for pg in pages.values():
                t = pg.get("title")
                ii = (pg.get("imageinfo") or [None])[0]
                if t and ii and ii.get("mime") in ("image/jpeg", "image/png"):
                    info_map[t] = ii
            time.sleep(0.3)
        except Exception as e:
            print("imageinfo batch err:", e)

    # Select balanced 12 photos across tags
    selected = []
    tag_limit = {"T1_ext": 1, "T2_ext": 1, "Juanda4": 1, "Juanda_main": 1, "Juanda_01": 1, "Juanda_02": 1, "Juanda_03": 1, "Juanda23_1": 1, "Juanda23_3": 1, "Juanda23_6": 1, "Juanda24_1": 1, "Night": 2, "Aircraft_SUB": 1, "Tower": 2, "Garuda_B738": 1, "Citilink_A320": 1, "Lion_B738": 1}
    tag_used = {}
    # First pick high-priority special tags
    priority_order = ["T1_ext", "T2_ext", "Tower", "Night", "Garuda_B738", "Citilink_A320", "Lion_B738", "Juanda4", "Juanda_main", "Juanda_01", "Juanda23_1", "Juanda24_1", "Aircraft_SUB", "Juanda_02", "Juanda23_3", "Juanda_03", "Juanda23_6"]
    by_tag = {}
    for tag, title in uniq:
        if title in info_map:
            by_tag.setdefault(tag, []).append(title)

    for tag in priority_order:
        if len(selected) >= 12:
            break
        for title in by_tag.get(tag, []):
            if tag_used.get(tag, 0) >= tag_limit.get(tag, 1):
                break
            if any(t == title for _, t in selected):
                continue
            selected.append((tag, title))
            tag_used[tag] = tag_used.get(tag, 0) + 1
            if len(selected) >= 12:
                break

    credits = []
    downloaded = []
    for idx, (tag, title) in enumerate(selected, 1):
        ii = info_map[title]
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
                "title": title,
                "url": ii.get("descriptionurl") or url,
                "size_bytes": sz,
                "width": ii.get("thumbwidth") or ii.get("width"),
                "height": ii.get("thumbheight") or ii.get("height"),
                "artist": clean_html((meta.get("Artist") or {}).get("value")),
                "license": clean_html((meta.get("LicenseShortName") or {}).get("value")),
                "description": clean_html((meta.get("ImageDescription") or {}).get("value"))[:220],
            })
            downloaded.append((fn, tag, title))
            print(f"  [{idx:02d}] {fn} ({sz/1024:.0f} KB) <- {title}")
            time.sleep(0.35)
        except Exception as e:
            print(f"  FAIL {title}: {e}")

    with open(os.path.join(PHOTO_DIR, "credits.json"), "w", encoding="utf-8") as f:
        json.dump(credits, f, indent=2, ensure_ascii=False)

    # Stitch 4x3 contact sheet (1600x900)
    W, H = 1600, 900
    tw, th = W // 4, H // 3
    sheet = Image.new("RGB", (W, H), (14, 18, 24))
    draw = ImageDraw.Draw(sheet)
    f_lbl = get_font(13)
    for i, (fn, tag, title) in enumerate(downloaded[:12]):
        try:
            im = Image.open(os.path.join(PHOTO_DIR, fn)).convert("RGB")
            # Cover-crop neatly to cell aspect
            src_ratio = im.width / im.height
            dst_ratio = tw / th
            if src_ratio > dst_ratio:
                nw = int(im.height * dst_ratio)
                x0 = (im.width - nw) // 2
                im = im.crop((x0, 0, x0 + nw, im.height))
            else:
                nh = int(im.width / dst_ratio)
                y0 = (im.height - nh) // 2
                im = im.crop((0, y0, im.width, y0 + nh))
            im = im.resize((tw - 4, th - 4), Image.LANCZOS)
            gx = (i % 4) * tw + 2
            gy = (i // 4) * th + 2
            sheet.paste(im, (gx, gy))
            short = title.replace("File:", "")[:34]
            draw.rectangle([gx, gy + th - 32, gx + tw - 4, gy + th - 4], fill=(0, 0, 0))
            draw.text((gx + 8, gy + th - 27), f"[{tag}] {short}", fill=(240, 246, 252), font=f_lbl)
        except Exception as e:
            print("Sheet tile err:", fn, e)

    sheet.save(SHEET_PNG)
    print(f"Wrote {SHEET_PNG} ({len(downloaded)} photos)")


if __name__ == "__main__":
    main()
