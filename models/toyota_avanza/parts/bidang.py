"""Bidang kerja kabin: kontur dibaca dari piksel foto Kf lalu dijatuhkan ke bidang 3D, jadi bentuk ikut foto."""
import math
import bmesh, bpy, numpy as np
from mathutils import Vector
from .common import B, HALF_WB, new_obj
from .alat import bulat, lingkar, pelat, putar
from .bantu import cor
from .dasar import sinar
from .tambal import loft
class Bid:
    """Bidang berpusat c=(x,s,z), condong th derajat (atas menjauh dari pengemudi), belok yaw derajat. n mengarah ke belakang (penumpang)."""
    def __init__(m, c, th=0., yaw=0., foto='Kf'):
        t, y = math.radians(th), math.radians(yaw); m.c = np.array(c, float); m.a = np.array([math.cos(y), math.sin(y), 0.]); m.n = np.array([-math.sin(y)*math.cos(t), math.cos(y)*math.cos(t), math.sin(t)]); m.b = np.cross(m.a, m.n)*1.; m.b = m.b if m.b[2] > 0 else -m.b; m.foto = foto
    def P(m, a, b, n=0.): return m.c+m.a*a+m.b*b+m.n*n
    def X(m, a, b, n=0.): return B(*m.P(a, b, n))
    def cermin(m): q = Bid(m.c); q.c = m.c*[-1, 1, 1]; q.a = m.a*[-1, 1, 1]; q.b = m.b.copy(); q.n = m.n*[-1, 1, 1]; q.foto = m.foto; return q
    def px(m, uv):
        """Piksel foto -> (a,b) pada bidang."""
        o, d = sinar(m.foto, uv); t = ((m.c-o)@m.n)/(d@m.n); p = o+d*t[:, None]-m.c; return [tuple(q) for q in np.c_[p@m.a, p@m.b]]
    def geser(m, n): q = Bid(m.c); q.a, q.b, q.n, q.c, q.foto = m.a, m.b, m.n, m.c+m.n*n, m.foto; return q
def duri(nama, X, luar, mat, t0=0., t1=.004, r=.001, lubang=(), sr=0., sudut=40, parent=None, box=0.):
    """Pelat kontur bertepi bulat; sr = jari-jari sudut kontur."""
    bm = bmesh.new(); L = bulat(list(luar), sr) if sr else list(luar); cor(bm, X, L, lubang, t0, t1, 0., r); return new_obj(nama, bm, mat, sharp_angle=sudut, parent=parent, box_uv_scale=box)
def strip(nama, P, w, t, mat, N, *, tutup=False, c=.25, parent=None, sudut=40, naik=0.):
    """Lis sepanjang jalur 3D P (x,s,z): lebar w (angka/daftar), tebal t ke arah N (satu atau per titik)."""
    P = np.array(P, float); n = len(P); N = np.broadcast_to(np.array(N, float), (n, 3)); w = np.broadcast_to(np.array(w, float), (n,)); T = np.roll(P, -1, 0)-np.roll(P, 1, 0)
    if not tutup: T[0] = P[1]-P[0]; T[-1] = P[-1]-P[-2]
    T /= np.linalg.norm(T, axis=1)[:, None]; S = np.cross(T, N); S /= np.linalg.norm(S, axis=1)[:, None]; R = [[P[i]+S[i]*w[i]/2*a+N[i]*(naik+t*b) for a, b in ((-1, 0), (-1, .62), (-1+c, 1), (1-c, 1), (1, .62), (1, 0))] for i in range(n)]
    if tutup: R.append(R[0])
    return loft(nama, R, mat, tutup=True, ujung=(not tutup, not tutup), sudut=sudut, parent=parent)
def jalur(P, r=0., n=6): return bulat3(P, r, n) if r else np.array(P, float)
def bulat3(P, r, n=6):
    """Bulatkan belokan jalur 3D terbuka."""
    P = [np.array(p, float) for p in P]; o = [P[0]]
    for a, p, b in zip(P, P[1:], P[2:]):
        f = min(r, np.linalg.norm(a-p)*.48, np.linalg.norm(b-p)*.48); u = p+(a-p)/np.linalg.norm(a-p)*f; v = p+(b-p)/np.linalg.norm(b-p)*f
        for t in np.linspace(0, 1, n): o.append(u*(1-t)**2+p*2*t*(1-t)+v*t*t)
    return np.array(o+[P[-1]])
def kartu(nama, X, x0, x1, y0, y1, mat, uv=(0, 0, 1, 1), parent=None):
    """Kartu bertekstur pada kotak (a,b); uv = potongan tekstur (u0,v0,u1,v1)."""
    bm = bmesh.new(); ul = bm.loops.layers.uv.new('UVMap'); f = bm.faces.new([bm.verts.new(X(a, b, 0)) for a, b in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])
    for l, q in zip(f.loops, ((uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3]))): l[ul].uv = q
    f.normal_update()
    if f.normal.dot(X(0, 0, 1)-X(0, 0, 0)) < 0: f.normal_flip()
    return new_obj(nama, bm, mat, sharp_angle=60, parent=parent)
def contoh2(P, n):
    P = np.array(P, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, L[-1], n); return np.stack([np.interp(t, L, P[:, k]) for k in range(P.shape[1])], 1)
def interp(x, X, Y): return float(np.interp(x, X, Y))
