"""Tahan semua bagian kabin di balik kulit luar. Peta sisi luar X(s, z) dan atap Z(x, s) dibaca dari panel yang sudah jadi, bukan dari rumus kabin."""
import re
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from .common import HALF_WB, STATE
SISI_LUAR = r'(Bodi_Samping|Pintu_(Depan|Belakang)_Kulit|Kaca_Pintu|Kaca_Seperempat|Bingkai_(Jendela|Pintu|Seperempat)|Pilar_B_(Depan|Belakang)$|Karet_Kaca|Segitiga_(C|Spion)$|Lis_Sabuk|Pembatas|Spatbor)'
ATAS_LUAR = r'(Bodi_Samping|Atap|Spoiler$|Kaca_(Depan|Belakang)$|Pintu_Bagasi)'
KABIN = r'(Pilar_[AC]|Pilar_B_(Atas|Bawah)|Plafon|Trim_|Rak_|Bagasi_Dalam|Dasbor|Panel_|Aksen|Kantong|Bingkai_Dalam|Pintu_(Depan|Belakang)_(?!Kulit)|Segitiga_Spion_Dalam|Tweeter|Pegangan|Pelindung_(Matahari|Batang)|Speaker|Saklar_Pintu|Gagang_Dalam|Sabuk|Jok_|Lampu_Plafon|Kisi_K)'
def _bvh(pola):
    V, F = [], []
    for o in STATE['ROOT_COL'].objects:
        if o.type == 'MESH' and re.match(pola, o.name): k = len(V); V += [o.matrix_world@v.co for v in o.data.vertices]; F += [[i+k for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(V, F)
def _isi(A):
    """Petak kosong diisi tetangga terdekat, lalu nilai terkecil sekitar dipakai supaya aman di tepi."""
    from collections import deque
    B = A.copy(); D = deque(zip(*np.nonzero(~np.isnan(A))))
    while D:
        i, j = D.popleft()
        for a, b in ((i+1, j), (i-1, j), (i, j+1), (i, j-1)):
            if 0 <= a < B.shape[0] and 0 <= b < B.shape[1] and np.isnan(B[a, b]): B[a, b] = B[i, j]; D.append((a, b))
    return B
def _peta(A, u, v, p, q):
    i = np.clip((p-u[0])/(u[1]-u[0]), 0, len(u)-1.001); j = np.clip((q-v[0])/(v[1]-v[0]), 0, len(v)-1.001); a, b = i.astype(int), j.astype(int); f, g = i-a, j-b
    return A[a, b]*(1-f)*(1-g)+A[a+1, b]*f*(1-g)+A[a, b+1]*(1-f)*g+A[a+1, b+1]*f*g
def jepit(mx=.020, mz=.010):
    S, Z = np.arange(.28, 3.24, .010), np.arange(.70, 1.50, .010); T = _bvh(SISI_LUAR); X_ = np.full((len(S), len(Z)), np.nan)
    for i, s in enumerate(S):
        for j, z in enumerate(Z):
            h = T.ray_cast(Vector((1.2, HALF_WB-s, z)), Vector((-1, 0, 0)))[0]
            if h and h.x > .40: X_[i, j] = h.x
    X_ = _isi(X_); U = np.arange(-.02, .70, .010); T = _bvh(ATAS_LUAR); Z_ = np.full((len(U), len(S)), np.nan)
    for i, x in enumerate(U):
        for j, s in enumerate(S):
            h = T.ray_cast(Vector((x, HALF_WB-s, 1.9)), Vector((0, 0, -1)))[0]
            if h and h.z > .9: Z_[i, j] = h.z
    Z_ = _isi(Z_); n = 0; L = []
    for o in STATE['ROOT_COL'].objects:
        if o.type != 'MESH' or not re.match(KABIN, o.name): continue
        k = len(o.data.vertices); c = np.zeros(k*3); o.data.vertices.foreach_get('co', c); c = c.reshape(-1, 3); a = np.array([v.co for v in o.data.vertices])
        x, s, z = np.abs(c[:, 0]), HALF_WB-c[:, 1], c[:, 2]; sg = np.sign(c[:, 0]); ut = z > .70; lx = _peta(X_, S, Z, s, z)-mx; dx = np.where(ut, np.maximum(x-lx, 0), 0)
        kecil = np.ptp(x) < .07 and np.ptp(s) < .09 and np.ptp(z) < .12
        if dx.max() > 0: x = x-dx.max() if kecil else np.where(dx > 0, lx-.0015+.05*dx, x)
        lz = _peta(Z_, U, S, x, s)-mz; dz = np.where(z > 1.0, np.maximum(z-lz, 0), 0)
        if dz.max() > 0: z = z-dz.max() if kecil else np.where(dz > 0, lz-.0010+.05*dz, z)
        if max(dx.max(), dz.max()) > 1e-5: c = np.c_[sg*x, c[:, 1], z]; o.data.vertices.foreach_set('co', c.ravel()); o.data.update(); n += 1; L.append((round(max(dx.max(), dz.max())*1e3), o.name))
    L.sort(reverse=True); print('dijepit', n, 'objek; terbesar mm:', L[:14])
