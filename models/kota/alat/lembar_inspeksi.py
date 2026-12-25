"""Lembar tinjauan dari hasil inspeksi_semua.py: python lembar_inspeksi.py <folder inspeksi> <folder keluaran>
aset_<kategori>.jpg = tiga tingkat tiap objek; lapis_<n>.jpg = clay, wireframe, zebra tingkat detail."""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
I, O = Path(sys.argv[1]), Path(sys.argv[2]); K = Path(__file__).resolve().parent.parent / "glb_v2"; O.mkdir(parents=True, exist_ok=True)
f = ImageFont.truetype("arial.ttf", 13); kat = {}
for p in sorted(K.glob("*/*_detail.glb")): kat.setdefault(p.parent.name, []).append(p.stem[:-7])
def potong(g):
    """Potong ke tepi objek; batasnya dibaca dari gambar wireframe yang latarnya polos."""
    import numpy as np
    im = Image.open(g).convert("RGB"); a = np.asarray(Image.open(g.parent / "three_quarter_wireframe.png").convert("RGB")).astype(int); y, x = np.nonzero(a[..., 2] - a[..., 0] > 40)
    if not len(x): return im
    k = im.width / a.shape[1]; cx, cy = (x.min() + x.max()) / 2 * k, (y.min() + y.max()) / 2 * k; r = min(max(x.max() - x.min(), y.max() - y.min()) * 0.56 * k, im.height / 2)
    cx, cy = min(max(cx, r), im.width - r), min(max(cy, r), im.height - r)
    return im.crop((int(cx - r), int(cy - r), int(cx + r), int(cy + r)))
def lembar(nama, daftar, gambar, kolom, w=150):
    n = len(gambar(daftar[0])); W, H = (w * n + 8) * kolom, (w + 18) * -(-len(daftar) // kolom); S = Image.new("RGB", (W, H), "#15181d"); d = ImageDraw.Draw(S)
    for i, o in enumerate(daftar):
        x, y = i % kolom * (w * n + 8), i // kolom * (w + 18); d.text((x + 3, y + 1), o, font=f, fill="#ffd166")
        for k, g in enumerate(gambar(o)):
            im = potong(g).resize((w - 2, w - 2), Image.LANCZOS); S.paste(im, (x + k * w, y + 17))
    S.save(O / nama, quality=86); print(nama, S.size)
for k, L in kat.items(): lembar(f"aset_{k}.jpg", L, lambda o: [I / f"{o}_{t}" / "three_quarter.png" for t in ("sederhana", "semi", "detail")], 4)
A = [o for L in kat.values() for o in L]
for i in range(0, len(A), 51): lembar(f"lapis_{i // 51 + 1}.jpg", A[i:i + 51], lambda o: [I / f"{o}_detail" / f"three_quarter_{t}.png" for t in ("clay", "wireframe", "zebra")], 4)
