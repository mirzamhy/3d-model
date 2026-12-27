"""Satukan badan, telinga, dan kuku -> data/kulit.npz (bagian: 0 badan, 1 telinga, 2 kuku), tapal -> data/tapal.npz"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts"))
import numpy as np
from kuku_telinga import cermin, gabung, kuku, tapal, telinga
b = np.load("data/badan.npz")
L, tag = [(b["V"], b["F"])], [np.zeros(len(b["V"]), int)]
for m, t in ((telinga(), 1), (kuku(), 2), (kuku(False), 2)):
    for q in (m, cermin(*m)):
        L.append(q)
        tag.append(np.full(len(q[0]), t))
V, F = gabung(L)
np.savez("data/kulit.npz", V=V, F=F, bagian=np.concatenate(tag))
V, F = gabung([q for m in (tapal(), tapal(False)) for q in (m, cermin(*m))])
np.savez("data/tapal.npz", V=V, F=F)
