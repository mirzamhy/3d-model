"""Medan bentuk menjadi mesh rapat: python bentuk_dasar.py <keluar.npz> [ukuran_sel]"""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts"))
import numpy as np
import tubuh
from bentuk import Paralel, jaring
def main():
    t = time.time()
    F = Paralel(tubuh.medan)
    lo, hi = tubuh.BATAS
    if len(sys.argv) > 3:
        lo, hi = (-.2, -1.36, 1.3), (.2, -.72, 2.22)
    h = float(sys.argv[2]) if len(sys.argv) > 2 else .01
    V, Q = jaring(F, lo, hi, h)
    print(len(V), len(Q), V.min(0).round(3), V.max(0).round(3), f"{time.time()-t:.0f}s")
    V = F.project(V, None, 2, .01)
    print(f"proyeksi {time.time()-t:.0f}s")
    np.savez(sys.argv[1], V=V.astype(np.float32), F=Q.astype(np.int32))


if __name__ == "__main__":
    main()
