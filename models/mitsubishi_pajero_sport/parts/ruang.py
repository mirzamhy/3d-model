"""Alat bangun kabin: titik foto panorama dijatuhkan ke profil samping (s,z), bidang, atau permukaan berkedalaman S(|x|)."""
import math
import bmesh, numpy as np
from mathutils import Vector
from .common import B, new_obj
from .alat import bulat, lingkar, putar, pelat
from .bantu import cor
from .dasar import sinar, halusi, mulus, r
from .tambal import loft
from .bidang import Bid, duri, strip, kartu, interp, contoh2, bulat3
def uv(s): return r(s) if isinstance(s, str) else np.atleast_2d(np.array(s, float))
def di_s(foto, q, S, n=12):
    """Piksel -> titik 3D pada permukaan s = S(|x|) (angka atau fungsi)."""
    o, d = sinar(foto, uv(q)); S = S if callable(S) else (lambda e, c=S: c); s = np.full(len(d), .75)
    for _ in range(n): P = o+d*((s-o[1])/d[:, 1])[:, None]; s = np.array([S(abs(x)) for x in P[:, 0]])
    return o+d*((s-o[1])/d[:, 1])[:, None]
def di_x(foto, q, x): o, d = sinar(foto, uv(q)); return o+d*((x-o[0])/d[:, 0])[:, None]
def di_z(foto, q, z): o, d = sinar(foto, uv(q)); return o+d*((z-o[2])/d[:, 2])[:, None]
class Prof:
    """Permukaan silindris ke arah x dengan profil samping (s,z); normal ke kabin (belakang/atas)."""
    def __init__(m, P, n=80): m.p = halusi(np.array(P, float), n) if n else np.array(P, float); m.L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(m.p, axis=0), axis=1))]
    def _n(m, i): t = m.p[min(i+1, len(m.p)-1)]-m.p[max(i-1, 0)]; t /= np.linalg.norm(t); return np.array([0, -t[1], t[0]]) if -t[1]+t[0] > 0 else np.array([0, t[1], -t[0]])
    def ke(m, foto, q, n=0.):
        o, d = sinar(foto, uv(q)); O, N = [], []
        for e in d:
            a = m.p[:-1]; b = m.p[1:]; g = b-a; w = o[1:]; k = e[1]*g[:, 1]-e[2]*g[:, 0]; f = a-w; t = (f[:, 0]*g[:, 1]-f[:, 1]*g[:, 0])/np.where(abs(k) < 1e-9, 1e-9, k); u = (f[:, 0]*e[2]-f[:, 1]*e[1])/np.where(abs(k) < 1e-9, 1e-9, k); ok = (u >= -.02) & (u <= 1.02) & (t > 0)
            i = int(np.argmin(np.where(ok, t, 9e9))) if ok.any() else int(np.argmin(np.abs(u-.5))); nn = m._n(i); O.append(o+e*t[i]+nn*n); N.append(nn)
        return np.array(O), np.array(N)
def isi(P, n): P = np.array(P, float); return halusi(P, n) if len(P) > 2 else contoh2(P, n)
def pita2(nama, A, C, mat, N, t=.004, naik=0., n=40, k=7, cembung=0., cermin=False, sudut=40, uvs=0., tepi=.0025):
    """Bidang antara dua lengkung 3D A dan C, bertepi bulat dan sedikit cembung; N = arah luar (satu / per titik)."""
    A, C = isi(A, n), isi(C, n); N = np.broadcast_to(np.array(N, float), (len(np.atleast_2d(N)), 3)); N = np.stack([np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(N)), N[:, j]) for j in range(3)], 1) if len(N) > 1 else np.repeat(N, n, 0); R = []
    for a, c, m in zip(A, C, N):
        w = max(np.linalg.norm(c-a), 1e-5); e = min(tepi/w, .3); b = lambda u, h: a+(c-a)*u+m*(naik+h); R.append([b(0, -.004), b(0, t*.35), b(e*.35, t*.8), b(e, t)]+[b(u, t+cembung*4*u*(1-u)) for u in np.linspace(e, 1-e, k+2)[1:-1]]+[b(1-e, t), b(1-e*.35, t*.8), b(1, t*.35), b(1, -.004)])
    return loft(nama, np.array(R), mat, cermin=cermin, sudut=sudut, uv=uvs, tutup=False)
def jahit(nama, P, N, mat='Jahitan', w=.0010, p=.0040, jarak=.0062, t=.0007, cermin=False):
    """Jahitan putus-putus sepanjang jalur 3D."""
    P = np.array(P, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; at = lambda q: np.array([np.interp(q, L, P[:, j]) for j in range(3)]); N = np.broadcast_to(np.array(N, float), (len(P), 3)); an = lambda q: np.array([np.interp(q, L, N[:, j]) for j in range(3)]); bm = bmesh.new()
    for q in np.arange(jarak/2, L[-1]-p, jarak):
        a, b = at(q), at(q+p); m = an(q); m /= np.linalg.norm(m); T = (b-a)/np.linalg.norm(b-a); s = np.cross(T, m)*w/2; v = [bm.verts.new(B(*x)) for x in (a-s, a+s, b+s, b-s, a-s*.7+m*t, a+s*.7+m*t, b+s*.7+m*t, b-s*.7+m*t)]
        for f in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return new_obj(nama, bm, mat, mirror=cermin, sharp_angle=30)
def vana(nama, X, x0, x1, y0, y1, nd, nt, mat='Hitam_Kisi', dalam=.030, tebal=.0011):
    """Kisi angin: nd bilah datar di depan, nt bilah tegak di belakang; X(a,b,n)."""
    bm = bmesh.new()
    for y in np.linspace(y0, y1, nd+2)[1:-1]: pelat(bm, lambda a, b, h, y=y: X(a, y+h-b*.10, b), [(x0(y) if callable(x0) else x0, -.018), (x1(y) if callable(x1) else x1, -.018), (x1(y) if callable(x1) else x1, -.001), (x0(y) if callable(x0) else x0, -.001)], (), -tebal, tebal, .0005)
    a0 = x0((y0+y1)/2) if callable(x0) else x0; a1 = x1((y0+y1)/2) if callable(x1) else x1
    for x in np.linspace(a0, a1, nt+2)[1:-1]: pelat(bm, lambda a, b, h, x=x: X(x+h, b, a), [(-dalam, y0), (-.020, y0), (-.020, y1), (-dalam, y1)], (), -.0006, .0006, .0002)
    return new_obj(nama, bm, mat, sharp_angle=30)
def knop(nama, X, a, b, r, h, mat, seg=48, tepi=.0012, n0=0.):
    n = X(0, 0, 1)-X(0, 0, 0); bm = bmesh.new(); putar(bm, X(a, b, n0), n, [(0, r), (h-tepi, r), (h-tepi*.3, r-tepi*.35), (h, r-tepi), (h, .0005)], seg); return new_obj(nama, bm, mat, sharp_angle=40)
