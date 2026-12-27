"""Jok tiga baris: bagian tengah kain cokelat bergaris, sayap gelap, jahitan putus-putus putih."""
import math
import bmesh, numpy as np
from .common import B, new_obj
from .alat import bulat, putar
from .dasar import halusi, mulus
from .tambal import loft
from .bidang import strip, duri, contoh2
from .kolong import kotak
def _penampang(w, t, h, f, g=0.):
    """Penampang (x,n): muka depan dengan sayap setinggi h mulai pecahan f, tepi bulat, punggung datar."""
    P = []
    for u in np.r_[np.linspace(-1, -f, 13), np.linspace(-f, f, 25)[1:-1], np.linspace(f, 1, 13)]: a = abs(u); y = h*float(mulus((a-f)/(.86-f))) if a > f else -g*(1-(a/f)**2); y -= (h+t*.45)*max(0, (a-.88)/.12)**2.2; P.append((u*w, y))
    r = P[-1][1]; bl = [(w*1.0, r-(t+r)*.55), (w*.985, -t*.90), (w*.93, -t), (w*.5, -t*1.02), (0, -t*1.03)]; return np.array(P), np.array(bl+[(-a, b) for a, b in bl[-2::-1]])
def bantal(nama, cx, st, f=.60, kain='Kain', jahit=True, g=.004, gelap='Kain_Gelap', tutup=True, fs=None, alur=True):
    """st = [(s, z, sudut normal derajat, w, t, h)] sepanjang bantal; sudut 90 = ke atas, 180 = ke depan."""
    st = np.array(st, float); n = max(14, len(st)*5); S = halusi(st[:, :3]*[1, 1, .001], n); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(st[:, :2], axis=0), axis=1))]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S[:, :2], axis=0), axis=1))]; l *= L[-1]/l[-1]; Q = np.stack([np.interp(l, L, st[:, k]) for k in range(6)], 1); Q[:, :2] = S[:, :2]; k5 = np.array([1, 2, 3, 2, 1.])/9
    for k in (2, 3, 4, 5): Q[:, k] = np.convolve(np.r_[[Q[0, k]]*2, Q[:, k], [Q[-1, k]]*2], k5, 'valid')
    fv = np.interp(l, L, fs) if fs is not None else np.full(n, f); D_, P_ = [], []
    for (s, z, a, w, t, h), f in zip(Q, fv):
        a = math.radians(a); N = np.array([0, math.cos(a), math.sin(a)]); d, b = _penampang(w, t, h, f, g); D_.append([np.array([cx+x, s, z])+N*y for x, y in d]); P_.append([np.array([cx+x, s, z])+N*y for x, y in b])
    D_, P_ = np.array(D_), np.array(P_); i0, i1 = 12, 36; loft(nama+'_Tengah', D_[:, i0:i1+1], kain, uv=6.5, sudut=70); R = np.concatenate([D_[:, i1:], P_, D_[:, :i0+1]], 1); loft(nama+'_Sayap', R, gelap, uv=20., sudut=70)
    if tutup:
        for e, m in ((0, 'A'), (-1, 'B')): bm = bmesh.new(); q = np.concatenate([D_[e], P_[e]]); c = q.mean(0); V = [bm.verts.new(B(*p)) for p in q]; o = bm.verts.new(B(*c)); [bm.faces.new((V[i], V[(i+1) % len(V)], o)) for i in range(len(V))]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); (e == 0) and None; new_obj(f'{nama}_Ujung_{m}', bm, gelap)
    for j in (i0, i1) if alur else (): strip(f'{nama}_Alur_{j}', D_[1:-1, j], .0040, .0012, 'Garis_Gelap', _nor(Q)[1:-1], c=.3)
    if jahit:
        bm = bmesh.new(); NN = _nor(Q)
        for j in (i0-8, i1+8):
            q = D_[2:-2, j]; nn = NN[2:-2]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; at = lambda t: (np.array([np.interp(t, l, q[:, k]) for k in range(3)]), np.array([np.interp(t, l, nn[:, k]) for k in range(3)]))
            for t in np.arange(.01, l[-1]-.01, .0105): (a, na), (b, nb) = at(t), at(t+.0062); x = np.array([.0007, 0, 0]); bm.faces.new([bm.verts.new(B(*v)) for v in (a-x+na*.0011, a+x+na*.0011, b+x+nb*.0011, b-x+nb*.0011)])
        bm.normal_update(); nm = sum((f_.normal for f_ in bm.faces), bm.faces[0].normal*0 if 0 else __import__('mathutils').Vector()); v = B(*NN[len(NN)//2])-B(0, 0, 0)
        if nm.dot(v) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        new_obj(nama+'_Jahitan', bm, 'Jahitan')
    return D_, Q
def _nor(Q): a = np.radians(Q[:, 2]); return np.c_[np.zeros(len(a)), np.cos(a), np.sin(a)]
def melintang(nama, D_, i, j0, j1, N): strip(nama, D_[i, j0:j1+1], .0045, .0012, 'Garis_Gelap', N, c=.3)
def kepala(nama, cx, st, gelap='Kain_Gelap'): bantal(nama, cx, st, f=.50, kain=gelap, jahit=False, g=-.006, gelap=gelap, alur=False)
def depan():
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')):
        cx = sx*.345; D_, Q = bantal(f'Jok_Depan_{t}_Dudukan', cx, [(.812, .600, 200, .215, .05, .000), (.806, .648, 178, .235, .10, .004), (.830, .690, 128, .245, .14, .010), (.885, .706, 98, .250, .15, .018), (1.02, .696, 87, .252, .15, .030), (1.18, .680, 86, .252, .15, .036), (1.32, .672, 90, .245, .15, .034), (1.42, .676, 92, .225, .14, .020)], fs=(.80, .80, .80, .80, .78, .74, .68, .66)); melintang(f'Jok_Depan_{t}_Lipit_1', D_, int(len(D_)*.56), 5, 43, (0, 0, 1))
        D_, Q = bantal(f'Jok_Depan_{t}_Sandaran', cx, [(1.375, .680, 154, .225, .09, .018), (1.424, .780, 155, .250, .11, .034), (1.472, .880, 156, .262, .115, .040), (1.517, .985, 157, .262, .11, .038), (1.556, 1.085, 158, .254, .10, .026), (1.576, 1.140, 156, .244, .09, .012), (1.592, 1.174, 138, .224, .07, .004), (1.620, 1.194, 105, .188, .05, 0)], fs=(.56, .56, .57, .60, .68, .80, .84, .84))
        kepala(f'Jok_Depan_{t}_Kepala', cx, [(1.605, 1.135, 190, .110, .05, 0), (1.584, 1.156, 172, .134, .10, .000), (1.570, 1.198, 165, .140, .112, .004), (1.567, 1.245, 160, .137, .112, .005), (1.578, 1.290, 148, .126, .104, .004), (1.603, 1.328, 128, .109, .085, .002), (1.638, 1.350, 104, .088, .055, 0), (1.668, 1.355, 80, .062, .03, 0)])
        for x in (cx-.19, cx+.19): kotak(f'Rel_Jok_{t}_{"AB"[x > cx]}', (x-.022, x+.022), (.82, 1.40), (.234, .330), 'Besi_Gelap', .004); kotak(f'Rangka_Jok_{t}_{"AB"[x > cx]}', (x-.012, x+.012), (.90, 1.38), (.325, .56), 'Plastik', .006)
        xo = cx+sx*.262; kotak(f'Penutup_Jok_{t}', tuple(sorted((xo-.010, xo+.012))), (.90, 1.44), (.47, .60), 'Plastik', .008); duri(f'Tuas_Jok_{t}', lambda a, b, h: B(xo+sx*(.012+h), 1.20+a, .535+b), bulat([(-.07, -.010), (.05, -.014), (.06, .010), (-.06, .012)], .008), 'Plastik_Halus', -.003, .012, .004)
        # saku belakang
        duri(f'Saku_Jok_{t}', lambda a, b, h: B(cx+a, 1.612+.045*(b/.10)+h*.95, .86+b), bulat([(-.17, -.12), (.17, -.12), (.18, .10), (-.18, .10)], .03), 'Kain_Gelap', -.026, .008, .004)
def tengah():
    dud = lambda n, cx, w, k, f: bantal(n, cx, [(1.800, .575, 205, w*.94, .05, 0), (1.790, .620, 180, w*.97, .09, .003), (1.812, .668, 130, w, .13, .006), (1.870, .686, 98, w, .14, .010), (2.02, .676, 87, w, .14, .016), (2.18, .664, 88, w, .13, .016), (2.28, .664, 92, w*.96, .12, .008)], f=f, kain=k, jahit=k == 'Kain')
    san = lambda n, cx, w, k, f, h=.018: bantal(n, cx, [(2.215, .672, 160, w*.96, .09, .008), (2.248, .765, 160, w, .10, h), (2.292, .885, 160, w, .10, h), (2.335, 1.000, 160, w, .095, h), (2.372, 1.090, 156, w*.985, .085, h*.6), (2.395, 1.126, 125, w*.96, .06, .002), (2.425, 1.136, 92, w*.92, .035, 0)], f=f, kain=k, jahit=k == 'Kain')
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')):
        dud(f'Jok_Tengah_{t}_Dudukan', sx*.372, .258, 'Kain', .62); D_, Q = san(f'Jok_Tengah_{t}_Sandaran', sx*.372, .258, 'Kain', .62); melintang(f'Jok_Tengah_{t}_Lipit', D_, int(len(D_)*.70), 10, 38, (0, -.94, .34)); _kpl(f'Jok_Tengah_{t}', sx*.318, 2.390, 1.078, .100, .142)
    dud('Jok_Tengah_Mid_Dudukan', 0, .110, 'Kain_Gelap', .55); san('Jok_Tengah_Mid_Sandaran', 0, .110, 'Kain_Gelap', .55, .004); _kpl('Jok_Tengah_Mid', 0, 2.390, 1.078, .102, .142); kotak('Rangka_Jok_Tengah', (-.60, .60), (1.90, 2.26), (.31, .53), 'Plastik', .02)
def _kpl(n, cx, s, z, w, h):
    """Sandaran kepala lepas dengan dua tiang krom."""
    kepala(n+'_Kepala', cx, [(s+.006, z-.020, 200, w*.88, .04, 0), (s-.012, z-.006, 175, w*.97, .075, 0), (s-.012, z+h*.30, 164, w, .088, .002), (s-.004, z+h*.65, 160, w*.98, .085, .002), (s+.012, z+h*.90, 138, w*.93, .065, 0), (s+.040, z+h, 100, w*.86, .035, 0), (s+.060, z+h*.97, 75, w*.80, .02, 0)])
    for d in (-.045, .045): bm = bmesh.new(); putar(bm, B(cx+d, s+.026, z-.10), (0, 0, 1), [(0, .005), (.15, .005)], 16); new_obj(f'{n}_Tiang_{"AB"[d > 0]}', bm, 'Krom')
def belakang():
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')):
        cx = sx*.245; bantal(f'Jok_Belakang_{t}_Dudukan', cx, [(2.665, .575, 205, .205, .05, 0), (2.655, .615, 180, .218, .08, .003), (2.676, .652, 130, .226, .10, .006), (2.73, .668, 98, .228, .11, .010), (2.87, .656, 87, .228, .11, .012), (3.02, .650, 90, .220, .10, .008)], f=.62)
        bantal(f'Jok_Belakang_{t}_Sandaran', cx, [(2.965, .662, 162, .218, .08, .006), (2.995, .760, 162, .228, .09, .014), (3.035, .885, 162, .230, .09, .014), (3.072, 1.000, 162, .226, .08, .010), (3.095, 1.062, 150, .220, .07, .004), (3.115, 1.088, 118, .212, .05, 0), (3.140, 1.094, 92, .200, .03, 0)], f=.62); _kpl(f'Jok_Belakang_{t}', cx, 3.118, 1.088, .098, .098); kotak(f'Rangka_Jok_Belakang_{t}', tuple(sorted((cx-.20, cx+.20))), (2.72, 3.06), (.43, .56), 'Plastik', .015)
def jok(): depan(); tengah(); belakang()
