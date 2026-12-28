"""Huruf buatan sendiri untuk Makasih Tuhan. Tidak memakai file font.
BESAR  : garis luar digambar tangan (perintah M/L/Q), dipahat jadi clay lewat medan jarak + openvdb.
TULIS  : goresan kuas, tebal saat turun dan tipis saat naik, bisa ditulis bertahap.
Semua huruf berdiri menghadap -Y, alas di z=0, asal di tengah alas."""
import bpy, math
import numpy as np
import openvdb as vdb
from mathutils import Vector

G = {
 'T': (.74, "M -.07 .66 Q -.02 .9 .02 1.04 Q .4 .94 .80 1.05 Q .82 .86 .77 .64 Q .66 .74 .53 .73 Q .50 .35 .62 -.01 Q .37 .06 .12 -.02 Q .24 .38 .21 .73 Q .06 .74 -.07 .66 Z", None),
 'A': (.82, "M -.06 -.01 Q .12 .45 .17 1.0 Q .40 1.06 .62 .99 Q .68 .5 .90 .01 Q .71 -.05 .56 .0 Q .56 .10 .52 .19 Q .40 .16 .29 .19 Q .27 .08 .26 -.02 Q .10 .03 -.06 -.01 Z", (.405, .50, .125)),
 'R': (.84, "M -.02 .0 Q .07 .5 -.03 1.0 Q .3 1.04 .50 1.02 Q .84 .97 .82 .69 Q .80 .50 .64 .42 Q .74 .22 .94 .0 Q .74 -.06 .57 .0 Q .47 .2 .35 .31 Q .32 .15 .36 .0 Q .17 -.05 -.02 0 Z", (.47, .69, .115)),
 'U': (.80, "M -.03 1.0 Q .06 .6 .01 .35 Q .0 -.05 .40 -.04 Q .80 -.03 .78 .36 Q .73 .6 .83 1.0 Q .66 1.05 .50 1.0 Q .55 .6 .51 .36 Q .48 .23 .39 .23 Q .29 .23 .29 .38 Q .28 .7 .33 1.0 Q .15 1.05 -.03 1 Z", None),
 'H': (.82, "M -.03 0 Q .07 .5 -.04 1.0 Q .15 1.05 .33 1.0 Q .28 .8 .28 .65 Q .40 .60 .52 .66 Q .52 .8 .47 1.0 Q .66 1.05 .85 .99 Q .75 .5 .84 .0 Q .64 -.06 .47 .0 Q .53 .2 .52 .37 Q .4 .33 .28 .36 Q .28 .2 .33 .0 Q .15 -.05 -.03 0 Z", None),
 'N': (.84, "M -.03 0 Q .07 .5 -.03 1.0 Q .13 1.04 .28 1.0 Q .42 .78 .55 .58 Q .56 .8 .51 1.0 Q .69 1.05 .87 1.0 Q .77 .5 .84 .0 Q .70 -.05 .55 0 Q .42 .2 .29 .42 Q .27 .2 .33 0 Q .15 -.05 -.03 0 Z", None),
 'G': (.82, "M .78 .92 Q .62 1.05 .42 1.04 Q -.03 1.0 -.03 .5 Q -.03 -.03 .42 -.04 Q .68 -.04 .84 .09 Q .78 .3 .84 .55 Q .62 .60 .40 .54 Q .43 .44 .40 .33 Q .48 .35 .55 .34 Q .55 .28 .53 .24 Q .48 .20 .42 .21 Q .27 .23 .27 .5 Q .27 .78 .44 .79 Q .56 .79 .64 .66 Q .75 .78 .78 .92 Z", None),
 'M': (1.0, "M -.03 0 Q .06 .5 -.03 1.0 Q .14 1.05 .30 1.0 Q .40 .75 .50 .56 Q .60 .75 .70 1.0 Q .86 1.05 1.03 1.0 Q .94 .5 1.03 0 Q .86 -.05 .70 0 Q .75 .25 .72 .48 Q .62 .28 .52 .12 Q .40 .26 .28 .48 Q .25 .25 .31 0 Q .15 -.05 -.03 0 Z", None),
 'E': (.72, "M -.03 0 Q .07 .5 -.04 1.0 Q .35 1.0 .70 1.05 Q .74 .9 .70 .74 Q .5 .79 .30 .76 L .29 .63 Q .45 .64 .58 .67 Q .60 .52 .57 .38 Q .42 .40 .29 .39 L .30 .25 Q .5 .22 .74 .28 Q .78 .12 .75 -.05 Q .35 .01 -.03 0 Z", None),
 'L': (.70, "M -.04 1.0 Q .07 .5 -.03 0 Q .35 .01 .72 -.05 Q .76 .12 .71 .30 Q .5 .23 .30 .26 Q .27 .6 .34 1.0 Q .15 1.05 -.04 1.0 Z", None),
 'P': (.78, "M -.03 0 Q .07 .5 -.04 1.0 Q .3 1.04 .50 1.02 Q .84 .97 .82 .66 Q .80 .33 .50 .33 Q .40 .32 .31 .35 Q .29 .15 .35 0 Q .15 -.05 -.03 0 Z", (.47, .68, .11)),
 'S': (.74, "M .74 .95 Q .56 1.05 .38 1.04 Q .00 1.0 .01 .70 Q .03 .49 .30 .41 Q .47 .36 .46 .29 Q .45 .21 .34 .21 Q .18 .22 .07 .36 Q .0 .18 -.04 .04 Q .16 -.05 .36 -.04 Q .77 -.01 .76 .32 Q .75 .53 .46 .62 Q .30 .67 .31 .73 Q .32 .80 .42 .79 Q .54 .78 .62 .66 Q .72 .80 .74 .95 Z", None)}

def jalur(d, n=9):
    t = d.split(); i = 0; P = []
    while i < len(t):
        c = t[i]
        if c in 'ML': P.append((float(t[i+1]), float(t[i+2]))); i += 3
        elif c == 'Q':
            a = P[-1]; b = (float(t[i+1]), float(t[i+2])); e = (float(t[i+3]), float(t[i+4])); i += 5
            for k in range(1, n+1):
                u = k/n; P.append(tuple((1-u)**2*a[j]+2*u*(1-u)*b[j]+u*u*e[j] for j in (0, 1)))
        else: i += 1
    return P[:-1] if math.dist(P[0], P[-1]) < 1e-6 else P

def kartu(jenis, cx, cy, r):
    """Lubang huruf berbentuk lambang kartu."""
    if jenis == 'wajik': p = jalur("M 0 1.35 Q .3 .5 1.0 0 Q .3 -.5 0 -1.35 Q -.3 -.5 -1.0 0 Q -.3 .5 0 1.35 Z")
    elif jenis == 'hati': p = jalur("M 0 -1.15 Q -.4 -.5 -.95 0 Q -1.35 .5 -.95 .85 Q -.4 1.2 0 .55 Q .4 1.2 .95 .85 Q 1.35 .5 .95 0 Q .4 -.5 0 -1.15 Z")
    elif jenis == 'sekop': p = jalur("M 0 1.4 Q .35 .75 .95 .2 Q 1.3 -.25 .95 -.6 Q .55 -.85 .2 -.5 Q .25 -.9 .5 -1.2 Q 0 -1.1 -.5 -1.2 Q -.25 -.9 -.2 -.5 Q -.55 -.85 -.95 -.6 Q -1.3 -.25 -.95 .2 Q -.35 .75 0 1.4 Z")
    else: p = jalur("M -.15 .9 Q -.55 0 -.7 -.75 Q 0 -.9 .75 -.7 Q .5 0 .2 .9 Q 0 1.0 -.15 .9 Z")
    return [(cx+a*r, cy+b*r) for a, b in p]

def susun(kata, lebar, tinggi, amplop=None, lubang=(), rapat=.015, goyang=None):
    """Susun kata. amplop(u) -> (alas, puncak) dalam satuan tinggi. Kembalikan [(huruf, kontur2d, x_tengah, lebar)]."""
    x = 0; L = []; ih = 0
    for i, c in enumerate(kata):
        w, d, lb = G[c]; ko = [jalur(d)]
        if lb: ko.append(kartu(lubang[ih] if ih < len(lubang) else '-', *lb)); ih += 1
        s = goyang[i][0] if goyang else 1
        L.append((c, [[(x+a*s, b) for a, b in k] for k in ko], x+w*s/2, w*s)); x += w*s+rapat
    tot = x-rapat; k = lebar/tot; out = []
    for i, (c, ko, cx, w) in enumerate(L):
        rot = math.radians(goyang[i][1]) if goyang else 0; R = []
        for q in ko:
            z = []
            for a, b in q:
                lo, hi = amplop(max(0, min(1, a/tot))) if amplop else (0, 1)
                X, Y = (a-cx)*k, (lo+b*(hi-lo))*tinggi
                z.append((X*math.cos(rot)-(Y-tinggi/2)*math.sin(rot), X*math.sin(rot)+(Y-tinggi/2)*math.cos(rot)+tinggi/2))
            R.append(z)
        out.append((c, R, cx*k, w*k))
    return out

def jarak2d(X, Y, ko):
    d = np.full(X.shape, 1e9); wn = np.zeros(X.shape, bool)
    for q in ko:
        for (ax, ay), (bx, by) in zip(q, q[1:]+q[:1]):
            ex, ey = bx-ax, by-ay; px, py = X-ax, Y-ay; t = np.clip((px*ex+py*ey)/(ex*ex+ey*ey+1e-12), 0, 1)
            d = np.minimum(d, (px-t*ex)**2+(py-t*ey)**2)
            c = (ay > Y) != (by > Y); xi = ax+(Y-ay)*ex/(ey if abs(ey) > 1e-12 else 1e-12); wn ^= c & (X < xi)
    d = np.sqrt(d); return np.where(wn, -d, d)

def noise(X, Y, Z, s):
    return (np.sin(X*3.1+s)*np.sin(Y*2.7+s*2.1)*np.sin(Z*3.7+s*.7)+.5*np.sin(X*6.3+Y*4.1+s*3)*np.sin(Y*5.9-Z*5+s))/1.5

def pahat(nama, ko, tebal, mat, bulat=.12, lebih=0., y=0., vox=.026, empuk=.0, penyok=.012, alur=0., retak=(), seed=0, tetes=()):
    """Satu huruf clay: garis luar -> badan bulat -> sedikit penyok seperti dipencet jari."""
    P = [p for q in ko for p in q]+[(a, c-d) for a, b, c, d in tetes]; m = lebih+.12
    x0, x1 = min(p[0] for p in P)-m, max(p[0] for p in P)+m; z0, z1 = min(p[1] for p in P)-m, max(p[1] for p in P)+m; h = tebal/2; y1 = h+empuk+.12
    ax, ay, az = (np.arange(a, b+vox, vox) for a, b in ((x0, x1), (-y1, y1), (z0, z1)))
    X2, Z2 = np.meshgrid(ax, az, indexing='ij'); D = jarak2d(X2, Z2, ko)-lebih
    tepi = np.clip(-D/.30, 0, 1); gembung = empuk*np.sqrt(1-(1-tepi)**2)       # muka menggembung ke tengah
    D3 = D[:, None, :]; Y = ay[None, :, None]; H = (h+gembung)[:, None, :]
    a = D3+bulat; b = np.abs(Y)-H+bulat
    s = np.minimum(np.maximum(a, b), 0)+np.sqrt(np.maximum(a, 0)**2+np.maximum(b, 0)**2)-bulat
    X = ax[:, None, None]; Z = az[None, None, :]
    for tx, za, zb, tr in tetes:                                                # tetesan kental menyatu halus dengan huruf
        u = np.clip((za-Z)/(za-zb), 0, 1); rr = tr*(.72+.28*np.cos(u*5.2)+.18*u); d = np.sqrt((X-tx)**2+Y**2+(Z-np.clip(Z, zb, za))**2)-rr; kk = .16
        q3 = np.clip(.5+.5*(s-d)/kk, 0, 1); s = s*(1-q3)+d*q3-kk*q3*(1-q3)
    if penyok: s = s+penyok*noise(X*1.0, Y*1.0, Z*1.0, seed*1.7+1)
    if alur:                                                                    # garis ukir mengikuti bentuk huruf
        g = np.sqrt((D3+alur)**2+(np.abs(Y)-H)**2)-.034; s = np.maximum(s, -g)
    for r in retak:                                                             # retakan: garis patah di muka
        for (p, q2) in zip(r, r[1:]):
            ex, ez = q2[0]-p[0], q2[1]-p[1]; px, pz = X-p[0], Z-p[1]; t = np.clip((px*ex+pz*ez)/(ex*ex+ez*ez), 0, 1)
            g = np.sqrt((px-t*ex)**2+(pz-t*ez)**2+(np.maximum(Y+h+empuk*.6, 0)*.35)**2)-.03; s = np.maximum(s, -g)
    gr = vdb.FloatGrid(background=.2); gr.copyFromArray(np.clip(s, -.2, .2).astype(np.float32)); gr.transform = vdb.createLinearTransform(vox)
    v, t, qd = gr.convertToPolygons(isovalue=0., adaptivity=.0)
    v = v+np.array([x0, -y1+y, z0]); me = bpy.data.meshes.new(nama)
    me.from_pydata(v.tolist(), [], [tuple(int(k) for k in f[::-1]) for f in qd]+[tuple(int(k) for k in f[::-1]) for f in t]); me.update()
    me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.materials.append(mat)
    o = bpy.data.objects.new(nama, me); bpy.context.scene.collection.objects.link(o); return o

def kontur(ko, lebih, vox=.022):
    """Garis luar yang digeser, diambil dari medan jarak (marching squares): tidak pernah menyilang diri."""
    P = [p for q in ko for p in q]; m = max(lebih, 0)+.1
    ax = np.arange(min(p[0] for p in P)-m, max(p[0] for p in P)+m, vox); az = np.arange(min(p[1] for p in P)-m, max(p[1] for p in P)+m, vox)
    X, Z = np.meshgrid(ax, az, indexing='ij'); D = jarak2d(X, Z, ko)-lebih; D[np.abs(D) < 1e-7] = 1e-7; I = D < 0; nx = {}
    def ttk(e):
        (i, j), (k, l) = e; u = D[i, j]/(D[i, j]-D[k, l]); return (ax[i]+(ax[k]-ax[i])*u, az[j]+(az[l]-az[j])*u)
    C = I[:-1, :-1].astype(int)+I[1:, :-1]*2+I[1:, 1:]*4+I[:-1, 1:]*8
    TB = {1: [(3, 0)], 2: [(0, 1)], 3: [(3, 1)], 4: [(1, 2)], 5: [(3, 0), (1, 2)], 6: [(0, 2)], 7: [(3, 2)], 8: [(2, 3)], 9: [(2, 0)], 10: [(0, 1), (2, 3)], 11: [(2, 1)], 12: [(1, 3)], 13: [(1, 0)], 14: [(0, 3)]}
    for i, j in zip(*np.nonzero((C > 0) & (C < 15))):
        E = (((i, j), (i+1, j)), ((i+1, j), (i+1, j+1)), ((i, j+1), (i+1, j+1)), ((i, j), (i, j+1)))
        for p, q in TB[int(C[i, j])]: nx[E[p]] = E[q]
    out = []
    while nx:
        e0 = next(iter(nx)); e = e0; L = []
        while e in nx: L.append(ttk(e)); e = nx.pop(e)
        if len(L) > 14: out.append(L[::2])
    return out

def lembar(nama, ko, tebal, mat, lebih=0., y=0.):
    """Lembar tipis berbentuk huruf (uang kertas)."""
    if lebih: ko = kontur(ko, lebih)
    cu = bpy.data.curves.new(nama, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = tebal/2
    for q in ko:
        s = cu.splines.new('POLY'); s.points.add(len(q)-1); s.use_cyclic_u = True
        for p, (a, b) in zip(s.points, q): p.co = (a, b, 0, 1)
    o = bpy.data.objects.new(nama, cu); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o); bpy.data.objects.remove(o); n = bpy.data.objects.new(nama, me); bpy.context.scene.collection.objects.link(n)
    for v in me.vertices: v.co = (v.co.x, -v.co.z+y, v.co.y)
    me.materials.clear(); me.materials.append(mat); return n

# ---------- goresan kuas ----------
K = None   # pemisah sudut
T = {
 'a': (.98, [[(.74, .84), (.46, 1.02), (.08, .64), (.12, .12), (.42, .02), (.70, .42), (.80, 1.0), K, (.72, .35), (.82, .04), (1.06, .22)]]),
 'k': (.98, [[(.30, 2.0), (.17, 1.0), (.08, -.04)], [(.80, 1.02), (.45, .66), (.15, .50), K, (.46, .42), (.76, .02), (1.06, .14)]]),
 'u': (1.0, [[(.08, 1.0), (.05, .35), (.27, .02), (.56, .28), (.74, 1.0), K, (.70, .35), (.82, .04), (1.08, .24)]]),
 't': (.72, [[(.42, 1.7), (.28, .7), (.30, .12), (.50, .02), (.78, .24)], [(-.08, 1.04), (.32, 1.08), (.80, 1.22)]]),
 'p': (.95, [[(.16, 1.08), (.12, .2), (.02, -.95)], [(.12, .30), (.22, .78), (.50, 1.02), (.82, .72), (.68, .15), (.38, .0), (.14, .16)]]),
 'i': (.46, [[(.12, 1.0), (.07, .35), (.2, .03), (.46, .24)], [(.20, 1.48), (.25, 1.54)]]),
 'g': (.98, [[(.74, .84), (.46, 1.02), (.08, .64), (.14, .14), (.42, .05), (.68, .42), (.80, 1.0), K, (.76, .2), (.64, -.65), (.28, -.92), (-.04, -.62), (.3, -.22), (1.02, .14)]]),
 'e': (.82, [[(.08, .46), (.45, .54), (.68, .80), (.44, 1.02), (.10, .66), (.12, .20), (.42, .0), (.86, .28)]]),
 'd': (1.0, [[(.74, .84), (.46, 1.02), (.08, .64), (.12, .12), (.42, .02), (.70, .42), (.94, 2.0), K, (.78, .9), (.72, .3), (.84, .04), (1.08, .22)]]),
 'b': (.94, [[(.30, 2.0), (.15, 1.0), (.10, .10), K, (.15, .5), (.46, 1.0), (.82, .64), (.64, .08), (.32, .0), (.10, .18)]]),
 'l': (.46, [[(.32, 2.0), (.14, 1.0), (.09, .3), (.25, .02), (.52, .22)]]),
 's': (.74, [[(.62, .86), (.40, 1.02), (.14, .80), (.36, .54), (.58, .28), (.34, .0), (.02, .14)]]),
 'r': (.68, [[(.10, 1.04), (.10, .5), (.06, -.02), K, (.13, .5), (.34, .92), (.64, .94)]]),
 'n': (.95, [[(.10, 1.04), (.10, .5), (.06, -.02), K, (.13, .45), (.36, .92), (.60, .92), (.65, .5), (.68, .08), (.98, .22)]]),
 'm': (1.32, [[(.10, 1.04), (.10, .5), (.06, -.02), K, (.13, .5), (.32, .94), (.51, .86), (.53, .4), (.50, -.02), K, (.57, .5), (.77, .94), (.97, .86), (1.0, .4), (1.06, .04), (1.34, .22)]]),
 'j': (.50, [[(.30, 1.0), (.28, .2), (.16, -.65), (-.14, -.85), (-.32, -.52)], [(.36, 1.48), (.41, 1.54)]]),
 'h': (1.0, [[(.30, 2.0), (.15, .9), (.06, -.04)], [(.10, .38), (.34, .88), (.60, .98), (.68, .65), (.62, .2), (.76, .02), (1.04, .22)]])}

def mulus(P, n=14):
    out = []
    for i in range(len(P)-1):
        a, b, c, d = P[max(0, i-1)], P[i], P[i+1], P[min(len(P)-1, i+2)]
        for k in range(n):
            u = k/n; out.append(tuple(.5*(2*b[j]+(c[j]-a[j])*u+(2*a[j]-5*b[j]+4*c[j]-d[j])*u*u+(-a[j]+3*b[j]-3*c[j]+d[j])*u**3) for j in (0, 1)))
    return out+[tuple(P[-1])]

def goresan(kata, lebar, miring=.16, naik=0., goyang=.07):
    """Kembalikan [[(x, y, tebal), ...] per goresan], x mulai 0, lebar pas."""
    x = 0; R = []
    for i, c in enumerate(kata):
        if c == ' ': x += .42; continue
        w, S = T[c]; dy = goyang*math.sin(i*2.3+1); sk = 1+goyang*math.cos(i*1.9)
        for s in S:
            bag = [[]]
            for p in s:
                if p is K: bag.append([bag[-1][-1]])
                else: bag[-1].append(p)
            q = []
            for b in bag: q += mulus(b)[(1 if q else 0):]
            R.append([(x+a*sk+b*miring, b*sk+dy+naik*x) for a, b in q])
        x += w*sk+.10
    k = lebar/(x-.10); out = []
    for s in R:
        z = []; r = None; n = len(s)
        for i, p in enumerate(s):
            a, b = s[max(0, i-1)], s[min(n-1, i+1)]; l = math.dist(a, b) or 1; dn = (a[1]-b[1])/l
            t = .62+.55*max(0, dn)+.10*max(0, -dn); r = t if r is None else r*.72+t*.28
            u = i/(n-1); uj = min(1, .75+u*3, .5+(1-u)*3) if n > 20 else 1.5; z.append((p[0]*k, p[1]*k, r*uj*k))
        out.append(z)
    return out

def kuas(nama, s, tebal, mat, pipih=1., rebah=False):
    """Satu goresan jadi tabung clay. bevel_factor_end dianimasikan untuk menulis."""
    cu = bpy.data.curves.new(nama, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = tebal; cu.bevel_resolution = 5; cu.use_fill_caps = True
    cu.bevel_factor_mapping_end = 'SPLINE'; sp = cu.splines.new('POLY'); sp.points.add(len(s)-1)
    L = [0]
    for p, q in zip(s, s[1:]): L.append(L[-1]+math.dist(p[:2], q[:2]))
    R = tebal*.62*max(q[2] for q in s)                 # ujung goresan membulat
    s = [(a, b, r*math.sqrt(max(.03, 1-(1-min(1, l/R, (L[-1]-l)/R))**2)) if L[-1] > 2.5*R else r) for (a, b, r), l in zip(s, L)]
    for p, (a, b, r) in zip(sp.points, s): p.co = (a, 0, b, 1) if not rebah else (a, b, 0, 1); p.radius = r
    for p in cu.splines: p.use_smooth = True
    cu.materials.append(mat); o = bpy.data.objects.new(nama, cu); bpy.context.scene.collection.objects.link(o)
    o.scale = (1, pipih, 1) if not rebah else (1, 1, pipih); return o
