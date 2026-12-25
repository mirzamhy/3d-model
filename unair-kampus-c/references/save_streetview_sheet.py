"""
Download clean UI-free Google Street View reference frames from verified panoids
discovered via live browser session across UNAIR Kampus C (MERR-C, Surabaya),
and stitch a labeled 4x3 architectural reference contact sheet: unair_c_streetview_sheet.png.
"""
import os
import time
import urllib.request
from PIL import Image, ImageDraw, ImageFont

REF_DIR = os.path.dirname(os.path.abspath(__file__))
SV_DIR = os.path.join(REF_DIR, "streetview")
SHEET_PNG = os.path.join(REF_DIR, "unair_c_streetview_sheet.png")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

# (filename, label, panoid, yaw, pitch)
SHOTS = [
    ("sv01_rektorat_plaza.jpg", "01. Gedung Rektorat (6L) & Plaza Upacara", "ZZ8M16ervoWl36rmYOET9A", 65, -10),
    ("sv02_danau_cinta.jpg", "02. Danau Cinta & Jembatan Pedestrian", "ZZ8M16ervoWl36rmYOET9A", 215, 2),
    ("sv03_masjid_ulul_azmi.jpg", "03. Masjid Ulul 'Azmi (3L) Kisi Putih", "VqrmTX0zQq-10tlSRSwjdA", 25, -8),
    ("sv04_gerbang_utama.jpg", "04. Gerbang Utama Kampus C (Pilar Biru)", "Sj91ALj3keb16kolQiG4iQ", 17, -12),
    ("sv05_acc_facade.jpg", "05. Airlangga Convention Center (ACC)", "SJlJjjc1o5hWEBVKIEow6g", 330, -10),
    ("sv06_gkb_nano_ftmm.jpg", "06. GKB NANO / FTMM (10L)", "SJlJjjc1o5hWEBVKIEow6g", 118, -18),
    ("sv07_gor_kampus_c.jpg", "07. GOR Kampus C (Timur ACC)", "SJlJjjc1o5hWEBVKIEow6g", 72, -8),
    ("sv08_farmasi_nani.jpg", "08. Gedung Nanizar Zaman Joenoes / FF (10L)", "phaNXUlfmpSx2SaGD0TixQ", 78, -18),
    ("sv09_fst_facade.jpg", "09. Fakultas Sains & Teknologi (FST 3L)", "phaNXUlfmpSx2SaGD0TixQ", 285, -8),
    ("sv10_rsua_facade.jpg", "10. RS Universitas Airlangga (RSUA 7-8L)", "ntmdjW0J5koiKndE5pBvUA", 12, -12),
    ("sv11_fkh_itd_south.jpg", "11. Koridor Selatan (FKH / ITD / RSKI)", "sTT_pQ-Fsg5m5tQh_O2OfA", 12, -10),
    ("sv12_merr_frontage_2026.jpg", "12. Fasad MERR & Median (Jan 2026)", "af5YvNxfiDCVPTWkDyx_Dg", 85, -8),
]


def get_font(size):
    for p in [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def main():
    os.makedirs(SV_DIR, exist_ok=True)
    saved = []
    for fname, label, panoid, yaw, pitch in SHOTS:
        url = (
            f"https://streetviewpixels-pa.clients6.google.com/v1/thumbnail"
            f"?cb_client=maps_sv.tactile&w=1200&h=800&pitch={pitch}&panoid={panoid}&yaw={yaw}"
        )
        dest = os.path.join(SV_DIR, fname)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=20) as r:
                data = r.read()
            with open(dest, "wb") as f:
                f.write(data)
            print(f"Saved {fname} ({len(data)//1024} KB)")
            saved.append((dest, label))
            time.sleep(0.15)
        except Exception as e:
            print(f"Failed {fname}: {e}")

    if not saved:
        return

    cols, rows = 4, 3
    cw, ch = 460, 320
    sheet = Image.new("RGB", (cols * cw, rows * ch + 54), (12, 16, 22))
    draw = ImageDraw.Draw(sheet)
    f_hdr = get_font(22)
    f_lbl = get_font(13)

    draw.rectangle([0, 0, cols * cw, 54], fill=(10, 14, 20))
    draw.text((20, 13), "UNAIR KAMPUS C (MERR-C) — GOOGLE STREET VIEW ARCHITECTURAL REFERENCE SHEET (2024–2026)", fill=(242, 248, 255), font=f_hdr)

    for i, (path, label) in enumerate(saved[:12]):
        im = Image.open(path).convert("RGB")
        im = im.resize((cw - 6, ch - 30), Image.LANCZOS)
        px = (i % cols) * cw + 3
        py = 54 + (i // cols) * ch + 3
        sheet.paste(im, (px, py))
        draw.rectangle([px, py + ch - 30, px + cw - 6, py + ch - 4], fill=(16, 22, 32))
        draw.text((px + 8, py + ch - 26), label, fill=(235, 244, 255), font=f_lbl)

    sheet.save(SHEET_PNG)
    print(f"Saved contact sheet: {SHEET_PNG}")


if __name__ == "__main__":
    main()
