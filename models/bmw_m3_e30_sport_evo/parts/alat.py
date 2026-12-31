"""Alat bantu bentuk mekanis: pelat berlubang, baut, per, klem, karet bergelang."""
import math
import numpy as np
try:
    import bmesh
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
except ImportError:
    bmesh = tessellate_polygon = None
    Vector = lambda x: np.asarray(x, float)
from .common import add_tube, add_cyl, ellipse_2d, catmull

def bulat(P, r, n=5):
    """Bulatkan sudut poligon 2D. r satu angka atau daftar per sudut."""
    o = []; N = len(P); R = r if isinstance(r, (list, tuple)) else [r]*N
    for i in range(N):
        p, a, b = (Vector(P[(i+j)%N]) for j in (0, -1, 1)); f = min(R[i], (a-p).length*.48, (b-p).length*.48)
        if f < 1e-5: o.append(tuple(p)); continue
        da, db = (a-p).normalized()*f, (b-p).normalized()*f
        for t in np.linspace(0, 1, n): o.append(tuple((p+da)*(1-t)**2+p*2*t*(1-t)+(p+db)*t*t))
    return o
def lingkar(cx, cy, r, n=16, a0=0.): return [(cx+math.cos(a0+k*math.tau/n)*r, cy+math.sin(a0+k*math.tau/n)*r) for k in range(n)]
def lonjong(cx, cy, p, l, a, n=6):
    """Lubang lonjong panjang p, lebar l, arah a (radian)."""
    c, s = math.cos(a), math.sin(a); h = (p-l)/2; q = [(h+math.cos(t)*l/2, math.sin(t)*l/2) for t in np.linspace(-math.pi/2, math.pi/2, n)]+[(-h+math.cos(t)*l/2, math.sin(t)*l/2) for t in np.linspace(math.pi/2, 3*math.pi/2, n)]
    return [(cx+x*c-y*s, cy+x*s+y*c) for x, y in q]
def _luas(P): return sum(P[i][0]*P[(i+1)%len(P)][1]-P[(i+1)%len(P)][0]*P[i][1] for i in range(len(P)))/2
def _geser(P, d):
    """Geser tepi poligon ke kiri arah jalan sebesar d."""
    o = []; N = len(P)
    for i in range(N):
        p, a, b = (Vector(P[(i+j)%N]) for j in (0, -1, 1)); e, f = (p-a), (b-p)
        e = e.normalized() if e.length > 1e-9 else f.normalized(); f = f.normalized() if f.length > 1e-9 else e; n1, n2 = Vector((-e.y, e.x)), Vector((-f.y, f.x)); m = n1+n2; k = m.dot(n1); o.append(tuple(p+m*(d/max(k, .35))))
    return o
def pelat(bm, xf, luar, lubang=(), t0=0., t1=.004, ch=.0006):
    """Pelat datar berlubang dengan tepi bertalang. xf(u, v, n) -> Vector; permukaan dari n=t0 ke t1."""
    luar = luar if _luas(luar) > 0 else luar[::-1]; lubang = [h if _luas(h) < 0 else h[::-1] for h in lubang]; L = [luar]+list(lubang); S = [_geser(p, ch) for p in L]
    bal = (xf(1, 0, 0)-xf(0, 0, 0)).cross(xf(0, 1, 0)-xf(0, 0, 0)).dot(xf(0, 0, 1)-xf(0, 0, 0)) < 0
    def fc(v):
        try: bm.faces.new(v[::-1] if bal else v)
        except ValueError: pass
    tr = tessellate_polygon([[Vector((x, y, 0)) for x, y in p] for p in S]); r = {}
    for nm, dt, n in (('b', S, t0), ('b1', L, t0+ch), ('a1', L, t1-ch), ('a', S, t1)): r[nm] = [[bm.verts.new(xf(x, y, n)) for x, y in p] for p in dt]
    dat = {k: [v for p in r[k] for v in p] for k in ('a', 'b')}; ds = [q for p in S for q in p]
    for f in tr:
        f = list(f); 
        if _luas([ds[i] for i in f]) < 0: f = f[::-1]
        fc([dat['a'][i] for i in f]); fc([dat['b'][i] for i in f[::-1]])
    for a, b in (('b', 'b1'), ('b1', 'a1'), ('a1', 'a')):
        for p, q in zip(r[a], r[b]):
            for i in range(len(p)): j = (i+1)%len(p); fc([p[i], p[j], q[j], q[i]])
def rangka3(o, u, v, n):
    o, u, v, n = map(Vector, (o, u, v, n)); return lambda a, b, c=0.: o+u*a+v*b+n*c
def dasar(n):
    n = Vector(n).normalized(); u = n.cross(Vector((0, 0, 1)) if abs(n.z) < .9 else Vector((1, 0, 0))).normalized(); return u, n.cross(u), n
def baut(bm, p, arah, r=.005, h=.004, jenis='hex', ring=True):
    """Kepala baut: 'hex' segi enam bertalang, 'L' kunci L dengan lubang segi enam, 'plus' kancing beralur."""
    u, v, n = dasar(arah); X = rangka3(p, u, v, n); z = 0.
    if ring: add_cyl(bm, X(0, 0, -.0006), X(0, 0, h*.22), r*1.42, seg=24); z = h*.22
    if jenis == 'hex': pelat(bm, X, lingkar(0, 0, r, 6), (), z, z+h, r*.10); add_cyl(bm, X(0, 0, z+h*.9), X(0, 0, z+h*1.12), r*.55, seg=16, r2=r*.46)
    elif jenis == 'L': pelat(bm, X, lingkar(0, 0, r, 24), [lingkar(0, 0, r*.52, 6)], z, z+h, r*.12); add_cyl(bm, X(0, 0, z), X(0, 0, z+h*.35), r*.6, seg=12)
    else:
        pelat(bm, X, lingkar(0, 0, r, 24), [bulat([(r*a, r*b) for a, b in ((.12,.12),(.12,.6),(-.12,.6),(-.12,.12),(-.6,.12),(-.6,-.12),(-.12,-.12),(-.12,-.6),(.12,-.6),(.12,-.12),(.6,-.12),(.6,.12))], .0001, 2)], z, z+h*.6, r*.22); add_cyl(bm, X(0, 0, z), X(0, 0, z+h*.2), r*.7, seg=12)
def pegas(bm, a, b, R, r, n, seg=18, rapat=1.1, m=10):
    """Per ulir dengan lilitan rapat di kedua ujung."""
    a, b = Vector(a), Vector(b); d = b-a; L = d.length; u, v, w = dasar(d); T = n+2*rapat; N = int(T*seg); pt = []
    for i in range(N+1):
        t = i/N*T; z = t*2.05*r if t < rapat else (L-(T-t)*2.05*r if t > T-rapat else rapat*2.05*r+(t-rapat)/n*(L-2*rapat*2.05*r)); g = t*math.tau; pt.append(a+w*z+(u*math.cos(g)+v*math.sin(g))*R)
    add_tube(bm, pt, ellipse_2d(r, r, m), up_hint=w)
def putar(bm, a, arah, prof, seg=28, tutup=True):
    """Benda putar: prof [(jarak, jari-jari)] sepanjang arah dari a."""
    u, v, n = dasar(arah); a = Vector(a); R = [[bm.verts.new(a+n*z+(u*math.cos(k*math.tau/seg)+v*math.sin(k*math.tau/seg))*max(r, .00005)) for k in range(seg)] for z, r in prof]
    for p, q in zip(R, R[1:]):
        for i in range(seg): j = (i+1)%seg; bm.faces.new((p[i], p[j], q[j], q[i]))
    if tutup: bm.faces.new(R[0][::-1]); bm.faces.new(R[-1])
def karet(bm, a, b, r, n=5, seg=24):
    """Karet bergelang."""
    a, b = Vector(a), Vector(b); L = (b-a).length; P = [(0, r*.8)]
    for i in range(n): f = (i+.15)/n; P += [(f*L, r*.78), ((i+.35)/n*L, r), ((i+.70)/n*L, r), ((i+.90)/n*L, r*.78)]
    putar(bm, a, b-a, P+[(L, r*.72)], seg)
def klem(bm, p, arah, r, w=.007):
    u, v, n = dasar(arah); p = Vector(p); putar(bm, p-n*w/2, n, [(0, r), (0, r+.0010), (w, r+.0010), (w, r)], 28); q = p+u*(r+.003); X = rangka3(q, v, n, u); pelat(bm, X, [(-.004, -w/2), (.004, -w/2), (.004, w/2), (-.004, w/2)], (), -.003, .0025, .0005); add_cyl(bm, q-v*.007, q+v*.007, .0019, seg=10)
