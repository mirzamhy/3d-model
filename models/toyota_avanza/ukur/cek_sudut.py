"""Bandingkan garis bumper belakang dengan permukaan sudut 'titik' (selisih menurut arah keluar, mm)."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
from parts import common; common.TEX = Path('textures'); common.TEX = Path(__file__).resolve().parent.parent/'textures'; common.reset()
from parts import bahan; bahan.siapkan()
from parts import buntut
from parts.sudut import titik
buntut.panel = lambda *a, **k: None
buntut.bumper(); SG = buntut.SG
for k in ('a-c', 'm-c2', 'n-d2', 'Q-e4', 'a-m', 'm-n', 'n-s', 's-q4', 'c-c2', 'c2-d2', 'd2-d', 'd-e'):
    P = SG[k]; q = P[:, 1]-P[:, 0]; T = titik(q, P[:, 2]); d = (P[:, 0]-T[:, 0])*1000; print(k, 'q', np.round(q[[0, -1]], 3), 'z', np.round(P[[0, -1], 2], 3), 'dx mm', np.round(d, 1))
