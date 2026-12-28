"""lapis.py keluar.jpg foto [x0,y0,x1,y1] [lebar] : jejak (hijau) dan garis 3D (merah) di atas foto."""
import sys, json, numpy as np; from PIL import Image, ImageDraw
from kurva import baca, proy, H
S = 'C:/Users/mirza/AppData/Local/Temp/claude/s/763344579194/scratchpad/huracan/'
o, f = sys.argv[1:3]; I = Image.open(S+f'l/{f}.png').convert('RGB').point(lambda v: int(255*(v/255)**.75)); bb = list(map(float, sys.argv[3].split(','))) if len(sys.argv) > 3 and sys.argv[3] != '-' else [0, 0, *I.size]; w = int(sys.argv[4]) if len(sys.argv) > 4 else 1300; k = w/(bb[2]-bb[0]); I = I.crop([int(v) for v in bb]).resize((w, int((bb[3]-bb[1])*k)), 3); d = ImageDraw.Draw(I); G = json.load(open(H+'/../data/garis.json')); D = baca()
if '-polos' not in sys.argv:
    for n, P in G.items():
        for sg in (1, -1):
            U = (proy(f, np.array(P)*[sg, 1, 1])-bb[:2])*k; d.line([tuple(u) for u in U], fill=(255, 60, 60), width=1)
    for n, (_, J) in D.items():
        for ff, sg, T in J:
            if ff == f: q = (T-bb[:2])*k; d.line([tuple(u) for u in q], fill=(60, 255, 90), width=1); d.text(tuple(q[len(q)//2]), n, fill=(255, 255, 0))
I.save(S+o, quality=88); print(I.size)
