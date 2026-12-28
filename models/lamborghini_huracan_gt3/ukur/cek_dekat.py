"""cek_dekat.py keluar.jpg foto x0,y0,x1,y1 [lebar] [panel,panel] : potongan foto dengan tepi panel; juga cetak letak selisih alir terbesar."""
import sys, numpy as np, cek_panel as C
from PIL import Image, ImageDraw
import colorsys
if __name__ == '__main__':
    o, f = sys.argv[1:3]; b = [float(v) for v in sys.argv[3].split(',')]; w = int(sys.argv[4]) if len(sys.argv) > 4 else 1300; Q = sys.argv[5].split(',') if len(sys.argv) > 5 else list(C.PN); from potongan import SISI
    I = Image.open(C.S+f'l/{f}.png').convert('RGB'); k = w/(b[2]-b[0]); I = I.crop([int(v) for v in b]).resize((w, int((b[3]-b[1])*k)), 3); d = ImageDraw.Draw(I)
    for i, (n, p) in enumerate(C.PN.items()):
        E = [np.asarray(c) for c in p['k']]; V = np.vstack(E); g = np.linalg.norm(p['M'].X(p['M'].ke(V))-V, axis=1); j = g.argmax(); print(n, 'selisih akhir maks %.1f mm di' % (g[j]*1e3), V[j].round(3).tolist())
        if n not in Q: continue
        c_ = tuple(int(255*c) for c in colorsys.hsv_to_rgb(i*.618 % 1, 1, 1))
        for c in E: d.line([tuple(v) for v in (C.proy(f, c*[SISI[f], 1, 1])-b[:2])*k], fill=c_, width=1)
    I.save(C.S+o, quality=90); print(I.size)
