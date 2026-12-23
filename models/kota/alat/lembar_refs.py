"""Lembar kontak foto acuan: python models/kota/alat/lembar_refs.py <keluaran.jpg> <id> [id ...] [--lebar 330] [--kolom 5]"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

R = Path(__file__).resolve().parent.parent / "refs"


def lembar(ids, w=330, kolom=5):
    f, baris = ImageFont.truetype("arial.ttf", 15), []
    for oid in ids:
        files = sorted((R / oid).glob("*.jpg"))
        h = int(w * 0.72)
        S = Image.new("RGB", (w * kolom, 24 + h * -(-len(files) // kolom)), "#15181d")
        d = ImageDraw.Draw(S)
        d.text((6, 3), f"{oid}  ({len(files)} foto)", font=f, fill="#ffd166")
        for i, p in enumerate(files):
            im = Image.open(p)
            im.thumbnail((w - 4, h - 4))
            x, y = i % kolom * w, 24 + i // kolom * h
            S.paste(im, (x + (w - im.width) // 2, y + (h - im.height) // 2))
            d.rectangle((x + 2, y + 2, x + 26, y + 20), fill="#000000")
            d.text((x + 5, y + 3), p.stem, font=f, fill="#ffffff")
        baris.append(S)
    H = Image.new("RGB", (w * kolom, sum(s.height for s in baris)))
    y = 0
    for s in baris:
        H.paste(s, (0, y))
        y += s.height
    return H


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = {k: int(a.pop(a.index(k) + 1)) for k in ("--lebar", "--kolom") if k in a}
    a = [x for x in a if x not in opt]
    lembar(a[1:], opt.get("--lebar", 330), opt.get("--kolom", 5)).save(a[0], quality=80)
