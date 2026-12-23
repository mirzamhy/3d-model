"""Bandingkan siluet dan garis kaca model dengan foto samping.

python banding.py <glb> <foto> <keluar> <x_depan> <y_depan> <x_belakang> <y_belakang> [x0 y0 x1 y1 skala]
Garis merah = siluet model, kuning = tepi kaca, biru = lampu. Skala dan posisi dikunci pada kedua poros roda.
"""
import sys
import cv2
import numpy as np
from glb import Glb

f, foto, out, *a = sys.argv[1:]
a = [float(x) for x in a]
G = Glb(f)
W = {n: (Glb.B @ G.dunia(i))[:3, 3] for n, i in G.nama.items() if n.startswith("Wheel_")}
kf, kr = W.get("Wheel_FR", W.get("Wheel_F")), W.get("Wheel_RR", W.get("Wheel_R"))
im = cv2.imread(foto)
pf, pr = np.array(a[:2]), np.array(a[2:4])
crop = [int(v) for v in a[4:8]] if len(a) > 7 else [0, 0, im.shape[1], im.shape[0]]
k = a[8] if len(a) > 8 else 1.6
d = pf - pr
s = np.hypot(*d) / (kf[1] - kr[1])
ex = d / np.hypot(*d)
ez = np.array([ex[1], -ex[0]])
ez = -ez if ez[1] > 0 else ez
def proj(p):
    return ((pr + ((p[..., 1] - kr[1])[..., None] * ex + (p[..., 2] - kr[2])[..., None] * ez) * s) - crop[:2]) * k
im = cv2.resize(im[crop[1]:crop[3], crop[0]:crop[2]], None, fx=k, fy=k, interpolation=cv2.INTER_LANCZOS4)
masks = {c: np.zeros(im.shape[:2], np.uint8) for c in ("badan", "kaca", "lampu")}
for n, m, t in G.segitiga():
    q = np.round(proj(t) * 8).astype(np.int32)
    kunci = "kaca" if "Kaca" in m else "lampu" if "Lampu" in m or "Lensa" in m else None
    if kunci:
        t0 = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        sel = (t0[:, 0] > 0.35 * np.linalg.norm(t0, axis=1)) & (t[:, :, 0].mean(1) > 0.2)
        for x in q[sel]:
            cv2.fillConvexPoly(masks[kunci], x, 255, shift=3)
    for x in q:
        cv2.fillConvexPoly(masks["badan"], x, 255, shift=3)
for c, w in (("badan", (40, 40, 255)), ("kaca", (0, 230, 255)), ("lampu", (255, 120, 0))):
    m = cv2.morphologyEx(masks[c], cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(im, [c2 for c2 in cs if cv2.contourArea(c2) > 60], -1, w, 2, cv2.LINE_AA)
cv2.imwrite(out, im, [cv2.IMWRITE_JPEG_QUALITY, 88])
