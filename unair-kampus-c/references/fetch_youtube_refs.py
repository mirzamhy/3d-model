"""
Download metadata + 480p/720p MP4 reference videos (<= 90 MB each) for UNAIR Kampus C
from user-supplied YouTube URLs into unair-kampus-c/references/videos/.
"""
import json
import os
import subprocess
import sys

try:
    import yt_dlp
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "yt-dlp"])
    import yt_dlp

REF_DIR = os.path.dirname(os.path.abspath(__file__))
VID_DIR = os.path.join(REF_DIR, "videos")
os.makedirs(VID_DIR, exist_ok=True)

URLS = [
    ("vid1_Zc7G8SoOGIs", "https://www.youtube.com/watch?v=Zc7G8SoOGIs"),
    ("vid2_cblHfS3iz00", "https://www.youtube.com/watch?v=cblHfS3iz00"),
    ("vid3_BECoy7Vs0Ys", "https://www.youtube.com/watch?v=BECoy7Vs0Ys"),
]

meta_all = []
for slug, url in URLS:
    out_mp4 = os.path.join(VID_DIR, f"{slug}.mp4")
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "format": "bestvideo[height<=480][filesize<85M][ext=mp4]+bestaudio[ext=m4a]/best[height<=480][ext=mp4]/bestvideo[height<=360][ext=mp4]+bestaudio[ext=m4a]/best[height<=360][ext=mp4]/worst[ext=mp4]",
        "merge_output_format": "mp4",
        "outtmpl": out_mp4,
        "overwrites": False,
    }
    print(f"=== Processing {slug} ({url}) ===")
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            rec = {
                "slug": slug,
                "id": info.get("id"),
                "url": url,
                "title": info.get("title"),
                "duration": info.get("duration"),
                "duration_string": info.get("duration_string"),
                "upload_date": info.get("upload_date"),
                "channel": info.get("channel"),
                "chapters": info.get("chapters") or [],
                "description": (info.get("description") or "")[:1500],
                "file": out_mp4,
                "size_mb": round(os.path.getsize(out_mp4) / (1024 * 1024), 2) if os.path.exists(out_mp4) else 0,
            }
            meta_all.append(rec)
            print(f"  Title: {rec['title']}")
            print(f"  Duration: {rec['duration_string']} ({rec['duration']}s) | Upload: {rec['upload_date']} | Size: {rec['size_mb']} MB")
            if rec["chapters"]:
                print(f"  Chapters: {[(c.get('start_time'), c.get('title')) for c in rec['chapters']]}")
    except Exception as e:
        print(f"  ERROR {slug}: {e}")

with open(os.path.join(VID_DIR, "metadata.json"), "w", encoding="utf-8") as f:
    json.dump(meta_all, f, indent=2, ensure_ascii=False)
print("Done! Saved metadata.json")
