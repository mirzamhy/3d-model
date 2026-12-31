"""Tindihkan garis 3D (draf data/garis.json atau hasil rapih parts/bentuk.py) ke foto acuan + hitung sisa piksel.
Pemakaian dari folder ukur:
    python tindih_garis.py raw     -> menindihkan data/garis.json
    python tindih_garis.py bentuk  -> menindihkan KURVA_BENTUK & SIMPUL dari parts/bentuk.py
"""
import json, os, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

H = Path(__file__).resolve().parent
MODEL = H.parent
WORK = Path('C:/Mirza Personal/kerja-ukur/m3_sport_evo')
sys.path.insert(0, str(MODEL))
sys.path.insert(0, str(H))

from kurva import K, proy, baca

def warna(nama):
    if nama.startswith(('kap', 'gr', 'kg')): return (0, 255, 255)        # cyan: hood & grille
    if nama.startswith(('bmD', 'spl')): return (255, 255, 0)            # yellow: front bumper & splitter
    if nama.startswith(('ark', 'fl', 'rok')): return (60, 255, 90)      # lime: arches, box-flares, skirts
    if nama.startswith(('ws', 'pilar', 'atap', 'rw', 'kc', 'sabuk', 'bp')): return (255, 90, 255)  # magenta: greenhouse
    if nama.startswith(('pintu', 'lipat', 'bahu')): return (255, 165, 30)  # orange: doors & creases
    return (80, 200, 255)                                               # sky blue: trunk, wing, tail, rear bumper

def muat_garis(mode):
    if mode == 'raw':
        G = json.loads((MODEL/'data'/'garis.json').read_text(encoding='utf8'))
        return {k: np.asarray(v, float) for k, v in G.items()}, {}
    elif mode == 'bentuk':
        import importlib
        bk = importlib.import_module('parts.bentuk')
        return {k: np.asarray(v, float) for k, v in bk.GARIS.items()}, {k: np.asarray(v, float) for k, v in bk.SIMPUL.items()}
    else:
        raise SystemExit('Mode harus "raw" atau "bentuk"')

def gambar_foto(f, G, S, crop_box=None, out_size=(1280, 853), width=2):
    im = Image.open(WORK/'l'/f'{f}.png').convert('RGB')
    W0, H0 = im.size
    if crop_box is None:
        # Auto-fit tightly around projected curves + margin
        all_u = []
        for P in G.values():
            for sg in (-1, 1):
                all_u.append(proy(f, P * [sg, 1, 1]))
        U = np.vstack(all_u)
        x0 = max(0, int(U[:, 0].min()) - 90)
        y0 = max(0, int(U[:, 1].min()) - 80)
        x1 = min(W0, int(U[:, 0].max()) + 90)
        y1 = min(H0, int(U[:, 1].max()) + 80)
        # Preserve aspect ratio of out_size
        ar = out_size[0] / out_size[1]
        cw, ch = x1 - x0, y1 - y0
        if cw / ch > ar:
            nh = int(cw / ar); cy = (y0 + y1) // 2; y0 = max(0, cy - nh // 2); y1 = min(H0, y0 + nh)
        else:
            nw = int(ch * ar); cx = (x0 + x1) // 2; x0 = max(0, cx - nw // 2); x1 = min(W0, x0 + nw)
        crop_box = (x0, y0, x1, y1)
    x0, y0, x1, y1 = crop_box
    sx = out_size[0] / (x1 - x0)
    sy = out_size[1] / (y1 - y0)
    im = im.crop(crop_box).resize(out_size, Image.Resampling.LANCZOS)
    d = ImageDraw.Draw(im)

    def xf(U):
        return [((float(u[0]) - x0) * sx, (float(u[1]) - y0) * sy) for u in U]

    cam = K[f]
    cam_x = cam['pos'][0]
    for nama, P in G.items():
        col = warna(nama)
        is_center = bool(np.all(np.abs(P[:, 0]) < 1e-4))
        sides = [1] if is_center else ([-1, 1] if abs(cam_x) < 1.0 else ([-1] if cam_x < 0 else [1]))
        # On front/rear 3/4 views, draw near side solid bright and far side only for center-crossing curves
        if abs(cam_x) >= 1.0 and not is_center and np.any(np.abs(P[:, 0]) < 0.05):
            sides = [-1, 1]
        for sg in sides:
            U = proy(f, P * [sg, 1, 1])
            pts = xf(U)
            if len(pts) >= 2:
                d.line(pts, fill=(0, 0, 0), width=width + 2)
                d.line(pts, fill=col, width=width)

    if S:
        for sn, p in S.items():
            sides = [1] if abs(p[0]) < 1e-4 else ([-1, 1] if abs(cam_x) < 1.0 else ([-1] if cam_x < 0 else [1]))
            for sg in sides:
                u = proy(f, np.array([p * [sg, 1, 1]]))[0]
                px, py = (float(u[0]) - x0) * sx, (float(u[1]) - y0) * sy
                if 0 <= px <= out_size[0] and 0 <= py <= out_size[1]:
                    r = 3
                    d.ellipse([px - r - 1, py - r - 1, px + r + 1, py + r + 1], fill=(255, 255, 255))
                    d.ellipse([px - r, py - r, px + r, py + r], fill=(220, 20, 20))

    try:
        font = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 22)
    except Exception:
        font = ImageFont.load_default()
    d.text((14, 12), f'{f}', font=font, fill=(255, 255, 0), stroke_width=3, stroke_fill=(0, 0, 0))
    return im

def evaluasi(G):
    D = baca()
    per_kurva = {}
    all_e = []
    for n, (_, J) in D.items():
        if n not in G: continue
        P = G[n]
        ek = {}
        for f, sg, T in J:
            # Upsample P for accurate segment distance
            u = np.linspace(0, len(P) - 1, max(160, len(P) * 4))
            Pu = np.stack([np.interp(u, np.arange(len(P)), P[:, k]) for k in range(3)], 1)
            U = proy(f, Pu * [sg, 1, 1])
            d = np.sqrt(((T[:, None] - U) ** 2).sum(2)).min(1)
            ek.setdefault(f, []).append(float(d.mean()))
            all_e.extend(d.tolist())
        per_kurva[n] = {f: round(float(np.mean(v)), 1) for f, v in ek.items()}
    return per_kurva, np.array(all_e)

def buat_lembar(nama_file, daftar_foto, G, S):
    w, h = 1280, 853
    sheet = Image.new('RGB', (w * 2, h * 2), (20, 20, 20))
    for i, f in enumerate(daftar_foto):
        tile = gambar_foto(f, G, S, out_size=(w, h), width=2)
        sheet.paste(tile, ((i % 2) * w, (i // 2) * h))
    out = WORK / nama_file
    sheet.save(out, quality=92)
    print(f'Saved {out}')

if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'bentuk'
    G, S = muat_garis(mode)
    per_kurva, all_e = evaluasi(G)
    med = float(np.median(all_e)) if len(all_e) else 0.0
    mean = float(np.mean(all_e)) if len(all_e) else 0.0
    p90 = float(np.percentile(all_e, 90)) if len(all_e) else 0.0
    print(f'=== [{mode.upper()}] {len(G)} garis, {len(S)} simpul | median={med:.2f} px, mean={mean:.2f} px, p90={p90:.2f} px ===')
    worst = sorted(((np.mean(list(v.values())), n, v) for n, v in per_kurva.items()), reverse=True)
    for avg, n, v in worst[:15]:
        print(f'  {n:8s} avg={avg:4.1f} px | {v}')
    pfx = f'tindih_{mode}'
    buat_lembar(f'{pfx}_front.jpg', ['D1', 'FL1', 'FL2', 'FR1'], G, S)
    buat_lembar(f'{pfx}_side.jpg',  ['SL1', 'SR1', 'RL2', 'FR2'], G, S)
    buat_lembar(f'{pfx}_rear.jpg',  ['B1', 'RL1', 'RR1', 'RR2'], G, S)
    # Also individual high-res closeups of D1, FL2, SL1, RL1, B1
    for f in ('D1', 'FL2', 'SL1', 'RL1', 'B1'):
        tile = gambar_foto(f, G, S, out_size=(1600, 1066), width=2)
        tile.save(WORK / f'{pfx}_{f}.jpg', quality=92)
    print('Done overlays.')
