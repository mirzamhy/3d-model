"""Lambang garpu tala bundar dan ikon tempel."""
import math
import bmesh, numpy as np
from .common import new_obj
from .alat import pelat, bulat, putar
def garpu(X, r, nama, m1='Hitam_Kilap', m2='Krom', **kw):
    """X(a, b, n): bidang lencana, n keluar. r jari-jari luar."""
    N = (X(0, 0, 1)-X(0, 0, 0)).normalized(); b = bmesh.new(); putar(b, X(0, 0, -.003), N, [(0, r), (.0035, r), (.0046, r*.97), (.0048, r*.94), (.0040, r*.92), (.0040, .0002)], 64); b2 = bmesh.new(); putar(b2, X(0, 0, .0012), N, [(0, r*.90), (.0014, r*.89), (.0014, r*.79), (0, r*.78)], 64, False)
    P = [(-.05,-.78),(.05,-.78),(.05,.16),(.225,.29),(.225,.80),(.11,.80),(.11,.37),(0,.29),(-.11,.37),(-.11,.80),(-.225,.80),(-.225,.29),(-.05,.16)]
    for k in range(3): a = k*math.tau/3; c, s = math.cos(a), math.sin(a); pelat(b2, X, [((x*c-y*s)*r, (x*s+y*c)*r) for x, y in P], (), .0008, .0024+.00004*k, .0002)
    new_obj(nama+'_Dasar', b, m1, sharp_angle=36, **kw); new_obj(nama, b2, m2, sharp_angle=36, **kw)
def ikon(bm, X, i, x, y, w, h=None, n=.0002):
    """Kartu ikon ke-i dari ikon.png (4 x 4)."""
    h = h or w; uv = bm.loops.layers.uv.verify(); V = [bm.verts.new(X(x+a*w/2, y+b*h/2, n)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; f = bm.faces.new(V); u, v = (i % 4)/4, 1-(i//4+1)/4
    for l, q in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = (u+q[0]/4, v+q[1]/4)
    f.normal_update()
    if f.normal.dot(X(0, 0, 1)-X(0, 0, 0)) < 0: f.normal_flip()
