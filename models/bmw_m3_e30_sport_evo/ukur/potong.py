"""potong.py: potongan foto (lihat POT di kurva.py) diperbesar dengan kisi angka 100 px di 4 tepi + penanda titik BA."""
import json, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from kurva import POT, K, proy, H

S = 'C:/Mirza Personal/kerja-ukur/m3_sport_evo/'
X = json.load(open(H + '/../data/kamera_akhir.json'))['X']
f = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 15)
fs = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 12)
codes = list(POT.keys()) if len(sys.argv) == 2 and sys.argv[1] == 'all' else sys.argv[1:]

for n in codes:
    k, x, y, s, sg0 = POT[n]
    p = Image.open(S + f'l/{k}.png').convert('RGB')
    w, h = 1600, 1000
    p = p.crop((int(x), int(y), int(x + w / s), int(y + h / s))).resize((w, h), 3).point(lambda v: int(255 * (v / 255) ** .72))
    d = ImageDraw.Draw(p)
    # 50 px faint subgrid
    for a in range(50, w, 100): d.line([(a, 0), (a, h)], fill=(0, 65, 75))
    for a in range(50, h, 100): d.line([(0, a), (w, a)], fill=(0, 65, 75))
    # 100 px labeled grid on all 4 edges
    for a in range(0, w, 100):
        col = (0, 255, 255) if a % 500 == 0 else (0, 155, 175)
        d.line([(a, 0), (a, h)], fill=col)
        d.text((a + 2, 2), str(a), font=f, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
        d.text((a + 2, h - 18), str(a), font=f, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    for a in range(0, h, 100):
        col = (0, 255, 255) if a % 500 == 0 else (0, 155, 175)
        d.line([(0, a), (w, a)], fill=col)
        d.text((2, a + 2), str(a), font=f, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
        d.text((w - 38, a + 2), str(a), font=f, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    # Subtle (x,y) coordinate tags at 200 px intersections
    for ax in range(200, w, 200):
        for ay in range(200, h, 200):
            d.text((ax + 2, ay + 1), f'{ax},{ay}', font=fs, fill=(140, 235, 240), stroke_width=1, stroke_fill=(0, 0, 0))
    # Project verified BA landmarks on primary side (+ centerline) as crisp lime crosshairs
    cam_x = K[k]['pos'][0]
    for lm, pt in X.items():
        pt = np.array(pt, float)
        sides = [1] if abs(pt[0]) < 1e-4 else ([-1, 1] if abs(cam_x) < 1.0 else [sg0])
        for sg in sides:
            u = proy(k, np.array([pt * [sg, 1, 1]]))[0]
            px, py = (u[0] - x) * s, (u[1] - y) * s
            if 10 <= px <= w - 10 and 10 <= py <= h - 10:
                d.line([(px - 6, py), (px + 6, py)], fill=(0, 0, 0), width=3)
                d.line([(px, py - 6), (px, py + 6)], fill=(0, 0, 0), width=3)
                d.line([(px - 5, py), (px + 5, py)], fill=(80, 255, 80), width=1)
                d.line([(px, py - 5), (px, py + 5)], fill=(80, 255, 80), width=1)
                lbl = lm if (abs(pt[0]) < 1e-4 or sg == sg0) else lm + ('L' if sg < 0 else 'R')
                d.text((px + 5, py - 13), lbl, font=fs, fill=(120, 255, 120), stroke_width=2, stroke_fill=(0, 0, 0))
    d.text((1460, 955), f'{n} ({k})', font=f, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    p.save(S + f'p_{n}.jpg', quality=90)
print(f'Generated {len(codes)} annotated crops.')
