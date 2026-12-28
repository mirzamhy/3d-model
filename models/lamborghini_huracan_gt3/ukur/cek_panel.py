"""cek_panel.py foto,foto [lebar] : hitung bidang bodi tanpa Blender, tumpuk tepi panel dan garis medan ke foto (cek_<foto>.jpg)."""
import sys, numpy as np, tiruan; tiruan.pasang()
from parts import bodi
from kurva import proy
from PIL import Image, ImageDraw
import colorsys
S = 'C:/Users/mirza/AppData/Local/Temp/claude/s/763344579194/scratchpad/huracan/'
PN = {n: f for n, f in vars(bodi).items() if isinstance(f, dict) and 'M' in f and 'k' in f}
if __name__ == '__main__':
    w = int(sys.argv[2]) if len(sys.argv) > 2 else 1300; from potongan import SISI
    for f in sys.argv[1].split(','):
        I = Image.open(S+f'l/{f}.png').convert('RGB').point(lambda v: int(200*(v/255)**.8)); k = w/I.width; I = I.resize((w, int(I.height*k)), 3); d = ImageDraw.Draw(I); sg = SISI[f]
        for i, (n, p) in enumerate(PN.items()):
            c_ = tuple(int(255*c) for c in colorsys.hsv_to_rgb(i*.618 % 1, .75, 1)); E = [np.asarray(c) for c in p['k']]+[np.asarray(c) for h in p.get('lubang', []) for c in h]
            for c in E: d.line([tuple(v) for v in proy(f, c*[sg, 1, 1])*k], fill=c_, width=2)
            m = np.vstack(E).mean(0); d.text(tuple(proy(f, m[None]*[sg, 1, 1])[0]*k), n, fill=(255, 255, 0))
        I.save(S+f'cek_{f}.jpg', quality=88); print(f, I.size)
