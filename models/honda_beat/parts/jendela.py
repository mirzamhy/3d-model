"""Jendela baca foto: nama -> (foto, x0, y0, lebar) dalam piksel foto asli; layar baca selebar 1211."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent/'ukur'))
from titik import J as _J
J = {k: (k[0], *v) for k, v in _J.items()}
J.update(N1=('N', 250, 0, 560), F1=('F', 0, 0, 400), E1=('E', 0, 0, 810), I1=('I', 100, 0, 810), L1=('L', 0, 0, 1211))
