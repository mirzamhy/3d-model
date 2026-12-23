"""Kisi meter di atas foto samping, untuk membaca titik ukur.

python ukur_foto.py <foto> <keluaran> <x_depan> <y_depan> <x_belakang> <y_belakang> <jarak_sumbu> [tinggi_poros] [x0 y0 x1 y1 skala]
Poros roda (piksel) + jarak sumbu (m) -> kisi 10 cm, label tiap 50 cm. Sumbu mendatar = posisi terhadap tengah sumbu roda (+ = depan).
"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

f, o, *a = sys.argv[1:]
a = [float(x) for x in a]
xf, yf, xr, yr, wb = a[:5]
h = a[5] if len(a) > 5 else 0.29
im = Image.open(f).convert("RGB")
crop = [int(v) for v in a[6:10]] if len(a) > 9 else [0, 0, *im.size]
k = a[10] if len(a) > 10 else 1.6
d = np.array([xf - xr, yf - yr])
s = np.hypot(*d) / wb
ex = d / np.hypot(*d)
ez = np.array([ex[1], -ex[0]])
ez = -ez if ez[1] > 0 else ez
c = np.array([(xf + xr) / 2, (yf + yr) / 2])
W = lambda y, z: (c + ex * y * s + ez * (z - h) * s - crop[:2]) * k
im = im.crop(crop).resize((int((crop[2] - crop[0]) * k), int((crop[3] - crop[1]) * k)), Image.LANCZOS)
g, ft = ImageDraw.Draw(im, "RGBA"), ImageFont.truetype("arial.ttf", 15)
for i in range(-30, 31):
    y = i / 10
    g.line([tuple(W(y, 0)), tuple(W(y, 2.2))], fill=(255, 60, 60, 210) if i % 5 == 0 else (255, 255, 0, 90), width=1)
    if i % 5 == 0:
        g.text(tuple(W(y, 0) + [2, 2]), f"{y:.1f}", font=ft, fill=(255, 0, 0, 255), stroke_width=2, stroke_fill="white")
for i in range(0, 23):
    z = i / 10
    g.line([tuple(W(-3, z)), tuple(W(3, z))], fill=(0, 120, 255, 210) if i % 5 == 0 else (0, 255, 255, 90), width=1)
    if i % 5 == 0:
        for y in (-2.3, 2.2):
            g.text(tuple(W(y, z) + [2, -18]), f"{z:.1f}", font=ft, fill=(0, 60, 255, 255), stroke_width=2, stroke_fill="white")
im.save(o, quality=88)
print("skala", round(s, 1), "px/m", im.size)
