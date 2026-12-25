"""
Generate timestamped contact sheets (320x180 tiles) for all downloaded ACC videos
plus targeted dense scans of local vid1 & vid3 ACC segments.
"""
import json
import math
import os
import shutil
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont

ACC_DIR = os.path.dirname(os.path.abspath(__file__))
REF_DIR = os.path.dirname(ACC_DIR)
VID_DIR = os.path.join(ACC_DIR, "videos")
SHEET_DIR = os.path.join(ACC_DIR, "sheets")
os.makedirs(SHEET_DIR, exist_ok=True)

FFMPEG_EXE = r"C:\Users\mirza\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.1-full_build\bin\ffmpeg.exe"
FFPROBE_EXE = r"C:\Users\mirza\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.1-full_build\bin\ffprobe.exe"


def get_font(size):
    for p in (r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\arial.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def get_duration(mp4_path):
    cmd = [
        FFPROBE_EXE, "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", mp4_path,
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return float(out)


def fmt_ts(sec):
    s = max(0, int(round(sec)))
    return f"{s // 60:02d}:{s % 60:02d}"


def build_sheet(mp4_path, timestamps, out_jpg, title, cols=6, tw=320, th=180):
    if not timestamps:
        return False
    f_ts = get_font(15)
    f_title = get_font(20)
    rows = math.ceil(len(timestamps) / cols)
    hdr_h = 38
    sheet = Image.new("RGB", (cols * tw, hdr_h + rows * th), (12, 16, 22))
    draw = ImageDraw.Draw(sheet)
    draw.text((12, 7), title, fill=(238, 246, 255), font=f_title)

    tmp = tempfile.mkdtemp(prefix="acc_sheet_")
    try:
        for idx, ts in enumerate(timestamps):
            fr = os.path.join(tmp, f"f_{idx:03d}.jpg")
            cmd = [
                FFMPEG_EXE, "-y", "-ss", f"{ts:.2f}", "-i", mp4_path,
                "-frames:v", "1", "-vf", f"scale={tw}:{th}:force_original_aspect_ratio=decrease,pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2:color=black",
                "-q:v", "4", "-loglevel", "error", fr,
            ]
            subprocess.run(cmd, check=False)
            if not os.path.exists(fr):
                continue
            im = Image.open(fr).convert("RGB")
            px = (idx % cols) * tw
            py = hdr_h + (idx // cols) * th
            sheet.paste(im, (px, py))
            lbl = fmt_ts(ts)
            draw.rectangle([px + 4, py + 4, px + 58, py + 24], fill=(0, 0, 0))
            draw.text((px + 8, py + 5), lbl, fill=(255, 230, 90), font=f_ts)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    sheet.save(out_jpg, quality=88)
    print(f"  SAVED {os.path.basename(out_jpg)} ({len(timestamps)} tiles, {sheet.width}x{sheet.height})")
    return True


def make_timestamps(dur, max_tiles=42):
    if dur <= 10:
        step = 1.0
    elif dur <= 120:
        step = 4.0
    elif dur <= 300:
        step = 5.0
    elif dur <= 600:
        step = 10.0
    else:
        step = max(12.0, dur / max_tiles)
    ts = []
    t = 1.0
    while t < max(2.0, dur - 1.0) and len(ts) < max_tiles:
        ts.append(t)
        t += step
    if len(ts) < 2 and dur > 1:
        ts = [0.5, dur * 0.5]
    # Re-spread evenly if capped and skipped the tail
    if ts and dur - ts[-1] > step * 1.6 and dur > 15:
        n = max_tiles
        ts = [1.0 + i * (dur - 2.0) / (n - 1) for i in range(n)]
    return ts


def main():
    meta_path = os.path.join(VID_DIR, "acc_videos_metadata.json")
    meta_by_file = {}
    if os.path.exists(meta_path):
        with open(meta_path, "r", encoding="utf-8") as f:
            for rec in json.load(f):
                if rec.get("file"):
                    meta_by_file[os.path.basename(rec["file"])] = rec

    # 1) All downloaded videos in references/acc/videos/
    mp4s = sorted(fn for fn in os.listdir(VID_DIR) if fn.lower().endswith((".mp4", ".mkv", ".webm")))
    print(f"Found {len(mp4s)} videos in {VID_DIR}")
    for fn in mp4s:
        p = os.path.join(VID_DIR, fn)
        stem = os.path.splitext(fn)[0]
        out_jpg = os.path.join(SHEET_DIR, f"{stem}_sheet.jpg")
        try:
            dur = get_duration(p)
        except Exception as ex:
            print(f"  ERR probe {fn}: {ex}")
            continue
        max_t = 48 if dur > 480 else 42 if dur > 240 else 36
        ts = make_timestamps(dur, max_tiles=max_t)
        m = meta_by_file.get(fn, {})
        title = f"{stem}  |  {m.get('upload_date','?')}  |  {fmt_ts(dur)}  |  {(m.get('title') or '')[:60]}"
        build_sheet(p, ts, out_jpg, title, cols=6)

    # 2) Existing local videos — dense ACC segments
    v1 = os.path.join(REF_DIR, "videos", "vid1_Zc7G8SoOGIs.mp4")
    if os.path.exists(v1):
        ts1 = list(range(75, 121, 3)) + list(range(185, 301, 3))
        build_sheet(v1, ts1, os.path.join(SHEET_DIR, "local_vid1_acc.jpg"),
                    "local vid1_Zc7G8SoOGIs (2024-12-29) — Dense ACC segments 01:15-02:00 & 03:05-05:00", cols=6)

    v3 = os.path.join(REF_DIR, "videos", "vid3_BECoy7Vs0Ys.mp4")
    if os.path.exists(v3):
        ts3 = list(range(70, 136, 3))
        build_sheet(v3, ts3, os.path.join(SHEET_DIR, "local_vid3_acc.jpg"),
                    "local vid3_BECoy7Vs0Ys (2025-12-16) — Dense ACC segment 01:10-02:15", cols=6)

    print("Contact sheets complete!")


if __name__ == "__main__":
    main()
