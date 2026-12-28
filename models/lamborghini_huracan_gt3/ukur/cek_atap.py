"""cek_atap.py : siluet atap model (titik merah muda) di atas potongan foto."""
from PIL import Image, ImageDraw
import numpy as np, tiruan, io, contextlib; tiruan.pasang()
with contextlib.redirect_stdout(io.StringIO()): from parts import bodi
from kurva import proy
S = 'C:/Users/mirza/AppData/Local/Temp/claude/s/763344579194/scratchpad/huracan/'; M = bodi.ATP['M']; O = []
x, s = np.meshgrid(np.linspace(-.6, .6, 61), np.linspace(.6, 1.8, 61)); P = M.X(M.ke(np.c_[np.abs(x).ravel(), s.ravel(), np.full(x.size, 1.1)])); P[:, 0] = np.abs(P[:, 0])*np.sign(x.ravel()+1e-9)
for f, b in (('C1', (1000, 150, 1900, 360)), ('D1', (1000, 330, 1900, 540)), ('B1', (1100, 130, 2000, 340)), ('S1', (1000, 540, 1900, 750)), ('S2', (700, 600, 1600, 810)), ('E1', None), ('A1', None)):
    I = Image.open(S+f'l/{f}.png').convert('RGB'); q0 = proy(f, np.array([[0, 1.3, 1.16]]))[0]; b = b or (int(q0[0]-450), int(q0[1]-100), int(q0[0]+450), int(q0[1]+110)); k = 1.9; c = I.crop(b).resize((1710, 399), 3); d = ImageDraw.Draw(c); q = (proy(f, P)-b[:2])*k
    for u in range(0, 1710, 12):
        m = np.abs(q[:, 0]-u) < 14
        if m.any(): y = q[m, 1].min(); d.rectangle([u-1, y-1, u+1, y+1], fill=(255, 0, 255))
    for g in range(0, 1710, 100): d.line([(g, 0), (g, 8)], fill=(255, 255, 0)); d.text((g+2, 8), str(g), fill=(255, 255, 0))
    d.text((5, 380), f+str(b), fill=(255, 255, 0)); O.append(c)
Z = Image.new('RGB', (1710, 399*len(O)))
for i, o in enumerate(O): Z.paste(o, (0, 399*i))
Z.save(S+'zz.jpg', quality=88); print(Z.size)
