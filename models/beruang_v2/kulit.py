"""Satukan badan, cakar, dan gigi -> data/kulit.npz (bagian: 0 badan, 2 cakar, 3 gigi atas, 4 gigi bawah). Telapak diratakan tepat di Z = 0."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts"))
import numpy as np
import gigi, kuku
b = np.load("data/badan.npz")
V0 = b["V"].copy()
z = V0[:, 2]
V0[:, 2] = np.where(z < .004, np.maximum(0, .004 * (z + .004) / .008), z)  # lengkung kecil lalu datar
V, F, tag, n = [V0], [b["F"]], [np.zeros(len(V0), int)], len(V0)
for v, f, kaki in kuku.semua():
    V.append(v); F.append(f + n); tag.append(np.full(len(v), 2)); n += len(v)
for v, f, rahang in gigi.semua():
    V.append(v); F.append(f + n); tag.append(np.full(len(v), 3 + rahang)); n += len(v)
V = np.vstack(V)
print("titik", n, "Z terendah", V[:, 2].min(), "menyentuh tanah", int((V[:, 2] < 1e-6).sum()))
np.savez("data/kulit.npz", V=V, F=np.vstack(F), bagian=np.concatenate(tag))
