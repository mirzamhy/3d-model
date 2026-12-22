"""
Download 16 exterior, airside, apron, signage, drop-off canopy, mosque, dusk, and airline photos
of Juanda International Airport from Wikimedia Commons -> photos_v2/ + credits.json + juanda_exterior_sheet.png (4x4).
"""
import json
import os
import re
import time
import urllib.parse
import urllib.request
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
PHOTO_DIR = os.path.join(OUT_DIR, "photos_v2")
SHEET_PNG = os.path.join(OUT_DIR, "juanda_exterior_sheet.png")
UA = "3DStudioLabResearch/1.0 (https://github.com; educational 3d reference study)"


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


def list_category(cat, limit=12):
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "list": "categorymembers", "cmtitle": cat, "cmtype": "file", "cmlimit": limit, "format": "json",
    })
    return [m["title"] for m in get_json(u).get("query", {}).get("categorymembers", [])]


def get_info(titles):
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query",
        "titles": "|".join(titles[:30]),
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 960,
        "format": "json",
    })
    return get_json(u).get("query", {}).get("pages", {})


def clean(s):
    return re.sub(r"<[^>]+>", "", str(s or "")).strip()


def get_font(size):
    for p in [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def main():
    os.makedirs(PHOTO_DIR, exist_ok=True)
    candidates = [
        ("Apron_wide", "File:Juanda Airport Apron.jpg"),
        ("Airport_ext", "File:Juanda Airport.jpg"),
        ("T1_facade", "File:JuandaAirportTerminal1-1.jpg"),
        ("DropOff", "File:Departure Drop off zone (54034156970).jpg"),
        ("Sign_name", "File:Papan nama Bandara Juanda.jpg"),
        ("Entrance", "File:Pintu Masuk Juanda - panoramio.jpg"),
        ("Merpati_Ramp", "File:Overview of Merpati Ramp (7352621976).jpg"),
        ("Masjid", "File:Masjid At-Takwa Bandara Juanda-1.jpg"),
        ("Juanda2", "File:Juanda2.jpg"),
        ("Juanda3", "File:Juanda3.jpg"),
        ("Dusk_1828", "File:Bandara Juanda Surabaya 182813.jpg"),
        ("Dusk_1835", "File:Bandara Juanda Surabaya 183525.jpg"),
        ("Dusk_1847", "File:Bandara Juanda Surabaya 184750.jpg"),
        ("Citilink_SUB", "File:Citilink at juanda airport.jpg"),
        ("PK_LEI_SUB", "File:PK-LEI @ SUB, 2024-09-15.jpg"),
        ("Dawn_0457", "File:Bandara Juanda Surabaya 045745.jpg"),
    ]

    for tag, cat in [
        ("Garuda_SUB", "Category:Garuda Indonesia aircraft at Juanda International Airport"),
        ("Batik_SUB", "Category:Batik Air aircraft at Juanda International Airport"),
    ]:
        try:
            for t in list_category(cat, 4):
                if t.lower().endswith((".jpg", ".jpeg", ".png")):
                    candidates.append((tag, t))
            time.sleep(0.25)
        except Exception as e:
            print("cat err", cat, e)

    info_map = {}
    titles = [t for _, t in candidates]
    for i in range(0, len(titles), 20):
        try:
            pages = get_info(titles[i:i + 20])
            for pg in pages.values():
                t = pg.get("title")
                ii = (pg.get("imageinfo") or [None])[0]
                if t and ii and ii.get("mime") in ("image/jpeg", "image/png"):
                    info_map[t] = ii
            time.sleep(0.3)
        except Exception as e:
            print("info err:", e)

    credits, downloaded = [], []
    seen = set()
    for tag, title in candidates:
        if len(downloaded) >= 16:
            break
        if title in seen or title not in info_map:
            continue
        seen.add(title)
        ii = info_map[title]
        url = ii.get("thumburl") or ii.get("url")
        ext = ".png" if ii.get("mime") == "image/png" or url.lower().endswith(".png") else ".jpg"
        idx = len(downloaded) + 1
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
                "artist": clean((meta.get("Artist") or {}).get("value")),
                "license": clean((meta.get("LicenseShortName") or {}).get("value")),
                "description": clean((meta.get("ImageDescription") or {}).get("value"))[:220],
            })
            downloaded.append((fn, tag, title))
            print(f"  [{idx:02d}] {fn} ({sz/1024:.0f} KB) <- {title}")
            time.sleep(0.35)
        except Exception as e:
            print(f"  FAIL {title}: {e}")

    with open(os.path.join(PHOTO_DIR, "credits.json"), "w", encoding="utf-8") as f:
        json.dump(credits, f, indent=2, ensure_ascii=False)

    # 4x4 contact sheet (1600x1200)
    W, H = 1600, 1200
    tw, th = W // 4, H // 4
    sheet = Image.new("RGB", (W, H), (14, 18, 24))
    draw = ImageDraw.Draw(sheet)
    f_lbl = get_font(12)
    for i, (fn, tag, title) in enumerate(downloaded[:16]):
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
            gx = (i % 4) * tw + 2
            gy = (i // 4) * th + 2
            sheet.paste(im, (gx, gy))
            short = title.replace("File:", "")[:32]
            draw.rectangle([gx, gy + th - 28, gx + tw - 4, gy + th - 4], fill=(0, 0, 0))
            draw.text((gx + 6, gy + th - 23), f"[{tag}] {short}", fill=(242, 247, 252), font=f_lbl)
        except Exception as e:
            print("tile err:", fn, e)
    sheet.save(SHEET_PNG)
    print(f"Wrote {SHEET_PNG} ({len(downloaded)} photos)")


if __name__ == "__main__":
    main()
