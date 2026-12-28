"""Pembentuk umum: permukaan kisi, loft, pelat bidang. Semua titik memakai (x, s, z) mobil."""
import math, bmesh, numpy as np
from mathutils import Vector
from . import common
from .common import B, new_obj, add_cyl, add_tube, add_box, ellipse_2d, lathe_uv
from .alat import bulat, putar, baut, _luas, lingkar, lonjong
luas = _luas
from .bantu import cor, cekung, teks3d, papan
from .dasar import halusi, rapat
UV = 18.
def jd(nama, bm, mat, cermin=False, sudut=38, uv=UV, parent=None, pas=True, **k):
    if pas: bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(nama, bm, mat, mirror=cermin, sharp_angle=sudut, box_uv_scale=uv, parent=parent, **k)
def kisi(bm, G, tutup=False, ujung=False):
    """G[i][j] = (x, s, z). tutup: arah j melingkar; ujung: tutup kedua ujung i."""
    V = [[bm.verts.new(B(*p)) for p in r] for r in G]; m = len(V[0])
    for a, b in zip(V, V[1:]):
        for j in range(m if tutup else m-1):
            try: bm.faces.new((a[j], a[(j+1) % m], b[(j+1) % m], b[j]))
            except ValueError: pass
    if ujung: bm.faces.new(V[0][::-1]); bm.faces.new(V[-1])
    return V
def muka_kisi(nama, G, mat, tebal=.004, cermin=False, **k):
    bm = bmesh.new(); kisi(bm, G); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); return jd(nama, bm, mat, cermin, solidify=tebal, **k)
def lof(nama, R, mat, cermin=False, tutup=True, **k):
    bm = bmesh.new(); kisi(bm, R, True, tutup); return jd(nama, bm, mat, cermin, **k)
def bidang(o, a, n):
    """Kerangka (a ke kanan, b ke atas, n keluar) di titik o; semua dalam (x, s, z)."""
    A, N = np.array(a, float), np.array(n, float); N /= np.linalg.norm(N); A -= N*(A@N); A /= np.linalg.norm(A); b = np.cross(N, A); b = -b if b[2] < -1e-6 else b; o = np.array(o, float); return lambda u, v, w=0.: B(*(o+A*u+b*v+N*w))
def sisi_x(x): return lambda u, v, w=0.: B(x+w, u, v)
def pel(nama, X, P, mat, t0=0., t1=.004, r=.001, lubang=(), cermin=False, sr=0., n=3, kisi_=0., **k):
    P = bulat(P, sr, 5) if sr else P; P = P if _luas(P) > 0 else P[::-1]; bm = bmesh.new(); cor(bm, X, [tuple(p) for p in P], [[tuple(p) for p in h] for h in lubang], t0, t1, 0, r, n, kisi=kisi_); return jd(nama, bm, mat, cermin, pas=False, **k)
def pipa(nama, L, r, mat, cermin=False, n=12, tutup=False, halus=True, k=10, **kw):
    bm = bmesh.new()
    for P in (L if isinstance(L[0][0], (list, tuple, np.ndarray)) else [L]): add_tube(bm, [B(*p) for p in (halusi(np.array(P, float), max(len(P)*k, 2)) if halus and len(P) > 2 else P)], ellipse_2d(r, r, n), closed=tutup)
    return jd(nama, bm, mat, cermin, **kw)
def kotak(nama, L, mat, bev=.002, cermin=False, **k):
    bm = bmesh.new()
    for c, u, *rot in L: add_box(bm, B(*c), (u[0], u[1], u[2]), rot[0] if rot else (0, 0, 0), bev=bev)
    return jd(nama, bm, mat, cermin, pas=False, **k)
def bauts(nama, L, mat='Baja', r=.004, h=.0025, jenis='L', cermin=True):
    bm = bmesh.new()
    for p, n in L: baut(bm, B(*p), Vector((n[0], -n[1], n[2])), r, h, jenis)
    return jd(nama, bm, mat, cermin, pas=False, uv=0)
def nrm(M, q, e=.004):
    """Normal keluar medan di koordinat (a, b)."""
    q = np.asarray(q, float); P = M.X(np.array([q+[e, 0], q-[e, 0], q+[0, e], q-[0, e]])); n = np.cross(P[0]-P[1], P[2]-P[3]); n /= np.linalg.norm(n); c = M.R[2] if hasattr(M, 'R') else n; return n if n@c > 0 else -n
def di(M, p, a, sx=1):
    """Bidang lengkung di atas medan M berpusat di p, sumbu u searah a (semua di sisi +x; sx=-1 dicerminkan dan u dibalik supaya tulisan tetap terbaca)."""
    p, a = np.array(p, float), np.array(a, float); q0 = M.ke(p[None])[0]; P0 = M.X(q0[None])[0]; N = nrm(M, q0); A = a-N*(a@N); A /= np.linalg.norm(A); Bv = np.cross(N, A); Bv = -Bv if Bv[2] < 0 else Bv
    def X(u, v, w=0.):
        q = M.ke((P0+A*(u if sx > 0 else -u)+Bv*v)[None])[0]; r = M.X(q[None])[0]+nrm(M, q)*w; return B(sx*r[0], r[1], r[2])
    return X
def ab(M): return lambda u, v, w=0.: (lambda r: B(*r))(M.X(np.array([[u, v]], float))[0]+nrm(M, (u, v))*w)
def gambar(nama, X, w, h, mat, nu=10, nv=4, t=.0012, cermin=False, bulat_=False):
    """Kartu bergambar mengikuti lengkung bidang X."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    if bulat_:
        R = [[(0, 0)]]+[[(w/2*k/3*math.cos(t_), w/2*k/3*math.sin(t_)) for t_ in np.linspace(0, math.tau, 40, endpoint=False)] for k in (1, 2, 3)]; T = {}
        V = [[bm.verts.new(X(u, v, t)) for u, v in r] for r in R]
        for r, vs in zip(R, V):
            for q, v_ in zip(r, vs): T[v_] = (.5+q[0]/w, .5+q[1]/w)
        F = [bm.faces.new((V[0][0], V[1][i], V[1][(i+1) % 40])) for i in range(40)]+[bm.faces.new((V[k][i], V[k+1][i], V[k+1][(i+1) % 40], V[k][(i+1) % 40])) for k in (1, 2) for i in range(40)]
    else:
        T = {}; V = [[bm.verts.new(X((i/nu-.5)*w, (j/nv-.5)*h, t)) for j in range(nv+1)] for i in range(nu+1)]
        for i in range(nu+1):
            for j in range(nv+1): T[V[i][j]] = (i/nu, j/nv)
        F = [bm.faces.new((V[i][j], V[i+1][j], V[i+1][j+1], V[i][j+1])) for i in range(nu) for j in range(nv)]
    for f in F:
        for l in f.loops: l[uv].uv = T[l.vert]
    bm.normal_update(); d = X(0, 0, 1)-X(0, 0, 0)
    if sum(f.normal.dot(d) for f in F) < 0: bmesh.ops.reverse_faces(bm, faces=F)
    return jd(nama, bm, mat, cermin, pas=False, uv=0)
def sarang(nama, X, P, sel=.010, cermin=True, alas=.022):
    """Lembar sarang lebah di poligon P bidang X, dengan alas gelap di belakangnya. sel = jarak antar sel."""
    P = [tuple(p) for p in P]; P = P if _luas(P) > 0 else P[::-1]; o = []
    for nm, w, m in (('', 0., 'Sarang'), ('_Alas', -alas, 'Gelap')):
        bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); V = [bm.verts.new(X(u, v, w)) for u, v in P]; f = bm.faces.new(V)
        for l, (u, v) in zip(f.loops, P): l[uv].uv = (u/(sel*12), v/(sel*12*197/512))
        f.normal_update()
        if f.normal.dot(X(0, 0, 1)-X(0, 0, 0)) < 0: f.normal_flip()
        bmesh.ops.triangulate(bm, faces=[f]); o.append(jd(nama+nm, bm, m, cermin, pas=False, uv=0))
    return o
def gelung(*k): return np.vstack([np.asarray(c)[:-1] for c in k])
def rapat3(P, h):
    """Isi gelung tertutup (n, d) dengan titik berjarak paling jauh h, sudut asli tetap."""
    P = np.asarray(P, float); o = []
    for a, b in zip(P, np.roll(P, -1, 0)):
        l = np.linalg.norm(b-a)
        if l < 1e-6: continue
        k = max(1, int(np.ceil(l/h))); o += [a+(b-a)*i/k for i in range(k)]
    return np.array(o)
def corong(nama, C, d, mat, susut=.92, isi='Gelap', cermin=True, h=.014):
    """Dinding dari gelung C masuk sejauh vektor d (menyempit), ditutup di ujungnya."""
    C = rapat3(C, h) if h else np.asarray(C, float); c0 = C.mean(0); d = np.array(d, float); G = [C, C+d*.10+(c0-C)*.01, C+d*.55+(c0-C)*(1-susut)*.6, C+d+(c0-C)*(1-susut)]; bm = bmesh.new(); kisi(bm, G, True); bm.normal_update(); t = B(*c0)
    s = sum(f.normal.dot(t-f.calc_center_median())*f.calc_area() for f in bm.faces)
    if s < 0: bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    jd(nama, bm, mat, cermin, pas=False); E = G[-1]; bm = bmesh.new(); m = bm.verts.new(B(*E.mean(0))); V = [bm.verts.new(B(*p)) for p in E]; F = [bm.faces.new((m, V[i], V[(i+1) % len(V)])) for i in range(len(V))]; bm.normal_update(); D = B(*d)-B(0, 0, 0)
    if sum(f.normal.dot(D) for f in F) > 0: bmesh.ops.reverse_faces(bm, faces=F)
    return jd(nama+'_Dasar', bm, isi, cermin, pas=False, uv=0)
def kancing(nama, X, p=.105, l=.050, cermin=True, baut_=6):
    """Pengunci lonjong: pelat, tombol, panah merah, baut keliling."""
    lj = lambda a, b, n=10: [((a-b)/2*(1 if math.cos(t) > 1e-9 else -1)+b/2*math.cos(t), b/2*math.sin(t)) for t in np.linspace(-math.pi/2, math.pi*1.5, 2*n, endpoint=False)]
    pel(nama, X, lj(p, l), 'Hitam', -.002, .0022, .0012, cermin=cermin, uv=0); pel(nama+'_Tombol', X, lj(p*.68, l*.56), 'Karbon_Doff', .0018, .0042, .0012, cermin=cermin); pel(nama+'_Panah', X, [(-p*.10, -.0022), (p*.05, -.0022), (p*.05, -.0062), (p*.15, 0), (p*.05, .0062), (p*.05, .0022), (-p*.10, .0022)], 'Merah', .0038, .0048, 0, cermin=cermin, uv=0)
    bm = bmesh.new()
    for t in np.linspace(0, math.tau, baut_, endpoint=False)+.5:
        u, v = (p/2-.006)*math.cos(t), (l/2-.005)*math.copysign(min(1, abs(math.sin(t))*1.25), math.sin(t)); a = X(u, v, .0018); n = X(u, v, .01)-a; putar(bm, a, n, [(0, .0022), (.0010, .0021), (.0013, .0012)], 8)
    jd(nama+'_Baut', bm, 'Baja', cermin, uv=0)
def pindah(n0, ds=0., dz=0., dx=0.):
    """Geser semua objek yang dibuat sejak indeks n0 (yang berinduk ikut induknya)."""
    from mathutils import Matrix
    T = Matrix.Translation((dx, -ds, dz)); I = set()
    for o in common.STATE['ALL_OBJS'][n0:]:
        if o.parent is not None: I.add(o.parent); continue
        if o.type == 'EMPTY': I.add(o)
        elif o.data.name not in I: o.data.transform(T)
    for o in I: o.location = o.location+Vector((dx, -ds, dz))
