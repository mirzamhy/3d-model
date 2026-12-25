"""Tumpuk garis 3D hasil hitung di foto: python lihat_garis.py keluar.jpg "k:x,y,l,t;..." lebar awalan,.. (kuning = sisi asli, hijau = cermin)"""
import sys, json, cv2, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lacak import proy, DF, rapikan
D = json.loads((Path(__file__).resolve().parent/'garis.json').read_text()); o, d, w = sys.argv[1], sys.argv[2].split(';'), int(sys.argv[3]); aw = sys.argv[4].split(',') if len(sys.argv) > 4 else ['']; im = []
for q in d:
    n, b = q.split(':'); x, y, a, h = map(int, b.split(',')); s = w/a; c = cv2.resize(cv2.imread(str(DF/f'k{int(n):02d}.png'))[y:y+h, x:x+a], (w, int(h*s)), interpolation=cv2.INTER_CUBIC); c = (255*(c/255.)**.6).astype(np.uint8)
    for g, v in D.items():
        if not any(g.startswith(z) for z in aw): continue
        for m, w_ in ((1, (0, 255, 255)), (-1, (0, 255, 0))):
            if m == -1 and '-c' not in sys.argv: continue
            Y = rapikan(np.array(v['Y']), np.array(v['c']), 7)*[m, 1, 1]; p = ((proy(Y, int(n))-[x, y])*s).round().astype(int); cv2.polylines(c, [p.reshape(-1, 1, 2)], False, w_, 1, cv2.LINE_AA)
            if m == 1: t = p[len(p)//2]; cv2.putText(c, g, (int(t[0])+3, int(t[1])-3), 0, .4, (255, 0, 255), 1, cv2.LINE_AA)
    cv2.putText(c, 'f'+n, (5, 18), 0, .6, (0, 0, 255), 2); im.append(c)
h = max(i.shape[0] for i in im); cv2.imwrite(o, np.hstack([np.pad(i, ((0, h-i.shape[0]), (0, 0), (0, 0))) for i in im]))
