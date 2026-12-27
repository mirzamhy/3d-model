"""Letak titik badan yang jauh dari medan bentuk. python cek_jarak.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts"))
import numpy as np
import tubuh
from bentuk import Paralel
if __name__ == "__main__":
    V = np.load("data/badan.npz")["V"]
    s = np.abs(Paralel(tubuh.medan)(V)) * 1000
    i = np.flatnonzero(s > 1)
    print(len(i), "titik lebih dari 1 mm")
    luar = i[V[i, 2] > .10]
    print("di dalam kuku:", len(i) - len(luar), "| di luar kuku:", len(luar), "maks", s[luar].max().round(1) if len(luar) else 0, "mm")
    for x, a in (("L", V[i, 0] > 0), ("R", V[i, 0] <= 0)):
        for y, b in (("depan", V[i, 1] < 0), ("belakang", V[i, 1] >= 0)):
            j = i[a & b]
            if len(j):
                print(x, y, len(j), "titik, maks", s[j].max().round(1), "mm, kotak", V[j].min(0).round(3), V[j].max(0).round(3))
