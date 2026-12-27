"""Titik kulit terdekat untuk tiap ruas lembar bulu -> data/bulu_ikat.npz. Dipakai susun.py supaya bulu ikut meregang bersama kulit."""
import numpy as np
from scipy.spatial import cKDTree

V = np.load("data/badan.npz")["V"]
b = np.load("data/bulu.npz")
X = b["V"].reshape(-1, 4, 2, 3).mean(2)                # tengah tiap ruas
X[:, 0] = b["akar"]
_, i = cKDTree(V).query(X.reshape(-1, 3), k=3)
np.savez("data/bulu_ikat.npz", i=i.reshape(-1, 4, 3).astype(np.int32))
print(f"ikatan bulu: {len(X)} lembar")
