"""Fetch real Honda Vario 160 reference photos & official Honda logo SVGs from Wikimedia Commons.
Rasterizes SVGs to transparent PNGs via headless Chrome and builds _refs_sheet.jpg + _logos_check.png.
"""
import base64
import json
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
PHOTOS_DIR = HERE / "refs" / "photos"
SVG_DIR = HERE / "refs" / "svg"
PNG_DIR = HERE / "refs" / "png"
for d in (PHOTOS_DIR, SVG_DIR, PNG_DIR):
    d.mkdir(parents=True, exist_ok=True)

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
UA = "3d-studio-lab/1.0 (https://localhost/3d-studio-lab; contact: local-dev)"

PHOTOS = {
    "vario_abs_01.jpg": "File:2022 Honda Vario 160 ABS (20221105).jpg",
    "vario_abs_02.jpg": "File:2022 Honda Vario 160 ABS (20221229).jpg",
    "vario_2023_01.png": "File:The Vario 160 2023.png",
    "vario_2023_02.png": "File:Vario 160 2023.png",
    "vario_cbs_2025.jpg": "File:2025 Honda Vario 160 CBS (20251019).jpg",
    "click160_abs_2022.jpg": "File:2022 Honda Click 160 ABS.jpg",
    "click160_std_2022.jpg": "File:2022 Honda Click 160 Standard.jpg",
}

LOGOS = {
    "honda_logo": "File:Honda Logo.svg",
    "honda_alt": "File:Honda-logo.svg",
}


def api_get(params: dict) -> dict:
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({**params, "format": "json"})
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=25) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            wait = 4.0 * (attempt + 1)
            ra = exc.headers.get("Retry-After") if exc.headers else None
            if ra and ra.isdigit():
                wait = max(wait, min(25, int(ra)))
            print(f"[API ERR] HTTP {exc.code}, waiting {wait:.1f}s...")
            time.sleep(wait)
        except Exception as exc:
            print(f"[API ERR] {exc}, waiting 3s...")
            time.sleep(3.0)
    return {}


def download_url(url: str, out: Path, expect_svg: bool = False) -> bool:
    if out.exists() and out.stat().st_size > 500:
        print(f"[SKIP] {out.name} exists ({out.stat().st_size} B)")
        return True
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "image/svg+xml,image/*,*/*"})
            with urllib.request.urlopen(req, timeout=35) as resp:
                data = resp.read()
            if expect_svg and b"<svg" not in data[:3000].lower():
                raise ValueError("Payload is not SVG")
            if len(data) < 500:
                raise ValueError(f"Too small ({len(data)} B)")
            out.write_bytes(data)
            print(f"[DL OK] {out.name} ({len(data) // 1024} KB)")
            return True
        except urllib.error.HTTPError as exc:
            wait = 4.0 * (attempt + 1)
            ra = exc.headers.get("Retry-After") if exc.headers else None
            if ra and ra.isdigit():
                wait = max(wait, min(25, int(ra)))
            print(f"[DL ERR] {out.name} attempt {attempt + 1}: HTTP {exc.code}, wait {wait:.1f}s")
            time.sleep(wait)
        except Exception as exc:
            print(f"[DL ERR] {out.name} attempt {attempt + 1}: {exc}")
            time.sleep(3.0)
    return False


def rasterize_svg(name: str, svg_path: Path) -> Path | None:
    out_png = PNG_DIR / f"{name}.png"
    b64 = base64.b64encode(svg_path.read_bytes()).decode("ascii")
    html = f"""<!doctype html>
<html>
<head><meta charset="utf-8"><style>
html,body{{margin:0;padding:0;width:1600px;height:1200px;overflow:hidden;background:transparent!important;display:flex;align-items:center;justify-content:center;}}
img{{width:1420px;height:1020px;object-fit:contain;display:block;}}
</style></head>
<body><img src="data:image/svg+xml;base64,{b64}" alt="{name}"></body></html>"""
    with tempfile.TemporaryDirectory() as td:
        hp = Path(td) / f"{name}.html"
        rp = Path(td) / f"{name}_raw.png"
        hp.write_text(html, encoding="utf-8")
        cmd = [
            CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
            "--hide-scrollbars", "--default-background-color=00000000",
            "--window-size=1600,1200", "--virtual-time-budget=3000",
            f"--screenshot={rp}", hp.as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
        if res.returncode != 0 or not rp.exists():
            print(f"[CHROME ERR] {name}: rc={res.returncode}")
            return None
        im = Image.open(rp).convert("RGBA")
        arr = np.array(im)
        ys, xs = np.where(arr[..., 3] > 8)
        if not len(xs):
            print(f"[EMPTY] {name}")
            return None
        pad = 14
        crop = im.crop((max(0, int(xs.min()) - pad), max(0, int(ys.min()) - pad), min(im.width, int(xs.max()) + 1 + pad), min(im.height, int(ys.max()) + 1 + pad)))
        crop.save(out_png)
        print(f"[RASTER OK] {name}.png ({crop.width}x{crop.height})")
        return out_png


def make_sheet(items: list[tuple[str, Path]], out: Path, cols: int = 3, cw: int = 640, ch: int = 520, checker: bool = False):
    if not items:
        return
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cw, rows * ch), (32, 36, 42))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 18)
    except Exception:
        font = ImageFont.load_default()
    for idx, (label, p) in enumerate(items):
        r, c = divmod(idx, cols)
        ox, oy = c * cw, r * ch
        if checker:
            for yy in range(0, ch - 34, 24):
                for xx in range(0, cw, 24):
                    col = (96, 104, 114) if ((xx // 24) + (yy // 24)) % 2 == 0 else (64, 72, 82)
                    draw.rectangle((ox + xx, oy + yy, min(ox + cw, ox + xx + 24), min(oy + ch - 34, oy + yy + 24)), fill=col)
        im = Image.open(p).convert("RGBA")
        im.thumbnail((cw - 24, ch - 50), Image.LANCZOS)
        px = ox + (cw - im.width) // 2
        py = oy + (ch - 34 - im.height) // 2
        sheet.paste(im, (px, py), im)
        draw.rectangle((ox, oy + ch - 34, ox + cw, oy + ch), fill=(18, 22, 28))
        draw.text((ox + 12, oy + ch - 26), label, fill=(235, 240, 245), font=font)
        draw.rectangle((ox, oy, ox + cw - 1, oy + ch - 1), outline=(90, 100, 112), width=1)
    sheet.save(out, quality=92) if out.suffix.lower() in (".jpg", ".jpeg") else sheet.save(out)
    print(f"[SHEET] {out}")


def main():
    # Fetch photo URLs in one API call
    all_titles = list(PHOTOS.values()) + list(LOGOS.values())
    res = api_get({
        "action": "query",
        "titles": "|".join(all_titles),
        "prop": "imageinfo",
        "iiprop": "url|size",
        "iiurlwidth": 1200,
    })
    pages = res.get("query", {}).get("pages", {}).values()
    url_map = {}
    for p in pages:
        t = p.get("title")
        ii = (p.get("imageinfo") or [{}])[0]
        url_map[t] = (ii.get("thumburl") or ii.get("url"), ii.get("url"))

    photo_items = []
    for fname, title in PHOTOS.items():
        pair = url_map.get(title)
        if not pair or not pair[0]:
            print(f"[MISSING URL] {title}")
            continue
        out = PHOTOS_DIR / fname
        if download_url(pair[0], out, expect_svg=False):
            im = Image.open(out)
            photo_items.append((f"{fname} ({im.width}x{im.height})", out))
        time.sleep(2.5)

    logo_items = []
    for name, title in LOGOS.items():
        pair = url_map.get(title)
        if not pair or not pair[1]:
            print(f"[MISSING SVG] {title}")
            continue
        svg_out = SVG_DIR / f"{name}.svg"
        if download_url(pair[1], svg_out, expect_svg=True):
            png = rasterize_svg(name, svg_out)
            if png:
                im = Image.open(png)
                logo_items.append((f"{name}.png ({im.width}x{im.height})", png))
        time.sleep(2.5)

    make_sheet(photo_items, HERE / "refs" / "_refs_sheet.jpg", cols=3, cw=640, ch=520, checker=False)
    make_sheet(logo_items, HERE / "refs" / "_logos_check.png", cols=2, cw=600, ch=320, checker=True)


if __name__ == "__main__":
    main()
