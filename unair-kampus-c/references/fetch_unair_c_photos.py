"""
Collect real-world Wikimedia Commons architectural reference photos of Universitas Airlangga (UNAIR) Kampus C:
- Kantor Manajemen / Rektorat (Gedung Kahuripan)
- Masjid Ulul 'Azmi & Danau Cinta
- Airlangga Convention Center (ACC)
- Gedung Kuliah Bersama (GKB) / Nano Building (FTMM) & Gedung Nanizar Zaman Joenoes (FF)
- Rumah Sakit Universitas Airlangga (RSUA) & ITD
- Fakultas-fakultas Kampus C (FST, FKM, FKH, FPK, FKp) & Perpustakaan

Outputs:
- photos/*.jpg + photos/credits.json
- unair_c_photos_sheet.png (labeled contact sheet)
"""
import json
import os
import re
import time
import urllib.parse
import urllib.request
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
PHOTO_DIR = os.path.join(OUT_DIR, "photos")
SHEET_PNG = os.path.join(OUT_DIR, "unair_c_photos_sheet.png")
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


def list_category(cat, limit=40):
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


def search_files(q, limit=10):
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
    return re.sub(r"<[^>]+>", "", str(s)).strip()


def get_font(size):
    for p in [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def main():
    os.makedirs(PHOTO_DIR, exist_ok=True)
    candidates = []

    categories = [
        ("UNAIR_Cat", "Category:Airlangga_University"),
        ("KampusC_Cat", "Category:Campus_C_of_Airlangga_University"),
        ("RSUA_Cat", "Category:Airlangga_University_Hospital"),
    ]
    for tag, cat in categories:
        try:
            for t in list_category(cat, 30):
                candidates.append((tag, t))
            time.sleep(0.2)
        except Exception as e:
            print(f"Cat {cat} err: {e}")

    queries = [
        ("Rektorat", "Rektorat Universitas Airlangga"),
        ("Rektorat", "Kantor Manajemen Universitas Airlangga"),
        ("Masjid_UlulAzmi", "Masjid Ulul Azmi Airlangga"),
        ("Danau_Cinta", "Danau Universitas Airlangga"),
        ("ACC", "Airlangga Convention Center"),
        ("RSUA", "Rumah Sakit Universitas Airlangga"),
        ("GKB_Nano", "Gedung Kuliah Bersama Universitas Airlangga"),
        ("GKB_Nano", "FTMM Universitas Airlangga"),
        ("KampusC", "Kampus C Universitas Airlangga"),
        ("Fakultas", "Fakultas Sains dan Teknologi Universitas Airlangga"),
        ("Fakultas", "Fakultas Kesehatan Masyarakat Universitas Airlangga"),
        ("Fakultas", "Fakultas Kedokteran Hewan Universitas Airlangga"),
        ("Fakultas", "Fakultas Farmasi Universitas Airlangga"),
        ("Fakultas", "Perpustakaan Universitas Airlangga"),
    ]
    for tag, q in queries:
        try:
            for t in search_files(q, 6):
                candidates.append((tag, t))
            time.sleep(0.2)
        except Exception as e:
            print(f"Search '{q}' err: {e}")

    # Filter out logos/seals/maps/docs, keep real photos
    skip_words = ("logo", "lambang", "coat", "seal", "emblem", "icon", "flag", "banner", "poster", "certificate", "diagram", "svg", "pdf", "signature")
    seen = set()
    uniq = []
    for tag, title in candidates:
        tl = title.lower()
        if title in seen:
            continue
        if not tl.endswith((".jpg", ".jpeg", ".png")):
            continue
        if any(w in tl for w in skip_words):
            continue
        seen.add(title)
        uniq.append((tag, title))

    print(f"Found {len(uniq)} candidate photo files on Wikimedia Commons")

    info_map = {}
    for i in range(0, len(uniq), 25):
        batch = [t for _, t in uniq[i:i + 25]]
        try:
            pages = get_image_info(batch)
            for pg in pages.values():
                t = pg.get("title")
                ii = (pg.get("imageinfo") or [None])[0]
                if t and ii and ii.get("mime") in ("image/jpeg", "image/png"):
                    w, h = ii.get("width", 0), ii.get("height", 0)
                    if w >= 500 and h >= 350:
                        info_map[t] = ii
            time.sleep(0.25)
        except Exception as e:
            print("imageinfo batch err:", e)

    # Pick up to 16 diverse photos
    selected = []
    tag_count = {}
    max_per_tag = 3
    for tag, title in uniq:
        if title not in info_map:
            continue
        if tag_count.get(tag, 0) >= max_per_tag:
            continue
        selected.append((tag, title, info_map[title]))
        tag_count[tag] = tag_count.get(tag, 0) + 1
        if len(selected) >= 16:
            break

    # Backfill if < 16
    if len(selected) < 16:
        chosen_titles = {t for _, t, _ in selected}
        for tag, title in uniq:
            if title in info_map and title not in chosen_titles:
                selected.append((tag, title, info_map[title]))
                chosen_titles.add(title)
                if len(selected) >= 16:
                    break

    credits = []
    saved_imgs = []
    for idx, (tag, title, ii) in enumerate(selected, 1):
        url = ii.get("thumburl") or ii.get("url")
        ext = ".png" if ii.get("mime") == "image/png" else ".jpg"
        safe_name = re.sub(r"[^A-Za-z0-9_-]+", "_", title.replace("File:", ""))[:55]
        fname = f"{idx:02d}_{tag}_{safe_name}{ext}"
        dest = os.path.join(PHOTO_DIR, fname)
        try:
            if not os.path.exists(dest) or os.path.getsize(dest) < 5000:
                sz = download_file(url, dest)
                time.sleep(0.2)
            else:
                sz = os.path.getsize(dest)
            meta = ii.get("extmetadata", {})
            credits.append({
                "file": fname,
                "tag": tag,
                "title": title,
                "url": ii.get("descriptionurl") or ii.get("url"),
                "artist": clean_html((meta.get("Artist") or {}).get("value", "")),
                "license": clean_html((meta.get("LicenseShortName") or {}).get("value", "")),
                "bytes": sz,
            })
            saved_imgs.append((dest, tag, title.replace("File:", "")))
            print(f"  [{idx:02d}] {fname} ({sz//1024} KB)")
        except Exception as e:
            print(f"  Download fail {title}: {e}")

    with open(os.path.join(PHOTO_DIR, "credits.json"), "w", encoding="utf-8") as f:
        json.dump(credits, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(credits)} photos + credits.json")

    if not saved_imgs:
        print("No images downloaded; skipping contact sheet.")
        return

    cols = 4
    rows = (len(saved_imgs) + cols - 1) // cols
    cw, ch = 440, 300
    sheet = Image.new("RGB", (cols * cw, rows * ch + 52), (14, 18, 25))
    draw = ImageDraw.Draw(sheet)
    f_hdr = get_font(22)
    f_lbl = get_font(12)

    draw.rectangle([0, 0, cols * cw, 52], fill=(10, 14, 20))
    draw.text((18, 12), f"UNAIR KAMPUS C — WIKIMEDIA COMMONS REFERENCE PHOTOS ({len(saved_imgs)} images)", fill=(240, 246, 255), font=f_hdr)

    for i, (path, tag, short_t) in enumerate(saved_imgs):
        try:
            im = Image.open(path).convert("RGB")
        except Exception:
            continue
        sr = im.width / im.height
        dr = cw / (ch - 26)
        if sr > dr:
            nw = int(im.height * dr)
            x_c = (im.width - nw) // 2
            im = im.crop((x_c, 0, x_c + nw, im.height))
        else:
            nh = int(im.width / dr)
            y_c = (im.height - nh) // 2
            im = im.crop((0, y_c, im.width, y_c + nh))
        im = im.resize((cw - 6, ch - 30), Image.LANCZOS)
        px = (i % cols) * cw + 3
        py = 52 + (i // cols) * ch + 3
        sheet.paste(im, (px, py))
        draw.rectangle([px, py + ch - 30, px + cw - 6, py + ch - 4], fill=(18, 24, 34))
        lbl = f"[{i+1:02d} {tag}] {short_t[:44]}"
        draw.text((px + 6, py + ch - 26), lbl, fill=(225, 236, 248), font=f_lbl)

    sheet.save(SHEET_PNG)
    print(f"Saved {SHEET_PNG}")


if __name__ == "__main__":
    main()
