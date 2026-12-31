"""Tandai garis ukur yang tidak masuk akal. python tools/cek_garis.py <nama_model> [setengah_lebar_bodi_m]
Membaca models/<nama_model>/data/garis.json berisi {nama: [[|x|, s, z], ...]}; s = jarak ke belakang dari as roda depan."""
import json, sys
from pathlib import Path
import numpy as np

if len(sys.argv) < 2:
    sys.exit(__doc__)
G = json.loads((Path(__file__).resolve().parent.parent/'models'/sys.argv[1]/'data'/'garis.json').read_text(encoding='utf8'))
lebar = float(sys.argv[2]) if len(sys.argv) > 2 else None
buruk = 0
for n, L in G.items():
    P = np.array(L, float); d = np.diff(P, axis=0); p = np.linalg.norm(d, axis=1); c = []
    if P[:, 0].min() < -.02: c.append(f'menyeberang garis tengah ({P[:, 0].min():.2f} m)')
    if lebar and P[:, 0].max() > lebar+.01: c.append(f'melewati lebar bodi ({P[:, 0].max():.3f} m)')
    if P[:, 2].min() < 0: c.append('di bawah lantai')
    a = d[p > 1e-6]/p[p > 1e-6][:, None]
    if len(a) > 1 and (b := np.degrees(np.arccos(np.clip((a[1:]*a[:-1]).sum(1), -1, 1))).max()) > 60: c.append(f'berbelok tajam ({b:.0f} derajat)')
    if c: buruk += 1; print(f'PERIKSA {n}:', '; '.join(c))
print(f'{len(G)} garis, {buruk} perlu diperiksa. Lolos di sini belum berarti benar: tetap tindihkan ke foto.')
