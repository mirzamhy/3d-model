"""Titik kulit terdekat untuk tiap ruas lembar bulu -> data/bulu_ikat.npz (atau *_ringan). Dipakai susun.py supaya bulu ikut meregang bersama kulit."""
import sys

import numpy as np
from scipy.spatial import cKDTree

V = np.load("data/badan.npz")["V"]
r = "_ringan" if "ringan" in sys.argv else ""
b = np.load(f"data/bulu{r}.npz")
n = len(b["V"]) // len(b["akar"]) // 2
X = b["V"].reshape(-1, n, 2, 3).mean(2)                # tengah tiap ruas
X[:, 0] = b["akar"]
_, i = cKDTree(V).query(X.reshape(-1, 3), k=3)
np.savez(f"data/bulu_ikat{r}.npz", i=i.reshape(-1, n, 3).astype(np.int32))
print(f"ikatan bulu: {len(X)} lembar")
