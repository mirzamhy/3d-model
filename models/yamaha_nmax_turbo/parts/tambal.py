"""Bidang bodi bersudut: tiap bidang dibentangkan di antara garis fitur terukur (Coons), dijahit, lalu ditegangkan.
Titik di garis fitur (tajam atau tepi) terkunci; sambungan yang bukan fitur dihaluskan jadi satu permukaan.
Satu bidang = dict(sisi=[A,B,C,D] berurutan keliling, n=(nu,nv), gembung=meter). Sisi = daftar titik padat, boleh satu titik (bidang segitiga)."""
import math
import bmesh, bpy, numpy as np
from . import common
from .common import HALF_WB
from .panel import _akhiri, _susut
def tS(w, P, x):
    """Titik dari foto samping S dengan letak samping x diketahui (angka atau daftar)."""
    from .garis import px
    from .panel import tri
    xs = [x]*len(P) if np.isscalar(x) else x; return np.array([tri(x=float(a), S=q) for a, q in zip(xs, px([(w, P)]))])
def halus(P, n=40):
    from .panel import halusi
    return halusi(np.asarray(P), n)
def ubah(bid, f): return [dict(b, sisi=[np.array([f(np.array(p, float)) for p in np.atleast_2d(c)]) for c in b['sisi']]) for b in bid]
class Tetap(np.ndarray):
    """Sisi bidang yang titiknya sudah dibagi sendiri; tidak dibagi ulang rata."""
def tetap(P): return np.array(P, float).view(Tetap)
def contoh(P, n):
    if isinstance(P, Tetap):
        if len(P) != n: raise ValueError(f'sisi tetap {len(P)} titik, diminta {n}')
        return np.array(P)
    P = np.atleast_2d(np.array(P, float))
    if len(P) == 1: return np.repeat(P, n, 0)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, L[-1], n); return np.stack([np.interp(t, L, P[:, k]) for k in range(3)], 1)
def pot(P, a, b, n=30):
    """Potongan lengkung dari pecahan a ke b (boleh terbalik)."""
    P = np.array(P, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; L /= L[-1]; t = np.linspace(a, b, n); return np.stack([np.interp(t, L, P[:, k]) for k in range(3)], 1)
def garis(a, b, lengkung=(0, 0, 0), n=16):
    a, b = np.array(a, float), np.array(b, float); t = np.linspace(0, 1, n)[:, None]; return a+(b-a)*t+np.array(lengkung)*4*t*(1-t)
def sambung(*P): 
    o = [np.atleast_2d(P[0])]
    for q in P[1:]: q = np.atleast_2d(q); o.append(q[1:] if np.linalg.norm(q[0]-o[-1][-1]) < 1e-6 else q)
    return np.vstack(o)
def coons(A, B, C, D, nu, nv):
    a = contoh(A, nu); b = contoh(B, nv); c = contoh(C, nu)[::-1]; d = contoh(D, nv)[::-1]; u = np.linspace(0, 1, nu)[:, None, None]; v = np.linspace(0, 1, nv)[None, :, None]
    return (1-v)*a[:, None]+v*c[:, None]+(1-u)*d[None]+u*b[None]-((1-u)*(1-v)*a[0]+u*(1-v)*a[-1]+(1-u)*v*c[0]+u*v*c[-1])
def jahit(bidang, tajam=(), kunci=(), *, simetris=False, lapis=160):
    """-> V, F, daerah tiap muka, himpunan sisi tajam. tajam/kunci: daftar lengkung (titik padat)."""
    V = []; F = []; Z = []; GB = []; key = {}
    def tambah(p):
        k = tuple(np.round(p/3e-4).astype(int))
        for dk in ((0,0,0),(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
            j = key.get((k[0]+dk[0], k[1]+dk[1], k[2]+dk[2]))
            if j is not None: return j
        key[k] = len(V); V.append(np.array(p, float)); return len(V)-1
    for z, b in enumerate(bidang):
        G = coons(*b['sisi'], *b['n']); I = np.array([[tambah(p) for p in r] for r in G])
        for i in range(I.shape[0]-1):
            for j in range(I.shape[1]-1):
                q = []
                for k in (I[i, j], I[i+1, j], I[i+1, j+1], I[i, j+1]):
                    if k not in q: q.append(int(k))
                if len(q) > 2: F.append(q); Z.append(z)
    V = np.array(V); n = len(V); GB = np.zeros(n); hit = np.zeros(n)
    for q, z in zip(F, Z): GB[q] += bidang[z].get('gembung', 0.); hit[q] += 1
    GB /= np.maximum(hit, 1); jm = {}
    for q in F:
        for a, b in zip(q, q[1:]+q[:1]): jm[frozenset((a, b))] = jm.get(frozenset((a, b)), 0)+1
    kun = np.zeros(n, bool)
    for e, c in jm.items():
        if c == 1: kun[list(e)] = True
    tj = np.zeros((n, max(1, len(tajam))), bool)
    for i, P in enumerate(list(tajam)+list(kunci)):
        P = np.array(P, float); a, b = P[:-1], P[1:]; ab = b-a; t = np.clip(((V[:, None]-a)*ab).sum(2)/np.maximum((ab**2).sum(1), 1e-12), 0, 1); d = np.linalg.norm(V[:, None]-(a+ab*t[..., None]), axis=2).min(1) < 4e-4; kun |= d
        if i < len(tajam): tj[:, i] = d
    if simetris: tengah = np.abs(V[:, 0]) < 1e-5; kun &= ~(tengah & np.array([False]*n))
    # tegangkan: rata-rata tetangga + tekanan ke arah normal
    A = np.zeros((n, n))
    for e in jm: a, b = tuple(e); A[a, b] = A[b, a] = 1
    if simetris:                                                                     # titik garis tengah punya tetangga cermin
        pass
    W = A/A.sum(1)[:, None]; bebas = ~kun; idx = np.where(bebas)[0]; Vb = V.copy()
    if len(idx):
        M = np.eye(len(idx))-W[np.ix_(idx, idx)]; R = W[np.ix_(idx, np.where(kun)[0])]@V[kun]; N = np.zeros_like(V)
        for q in F:
            p = V[q]; nn = np.cross(p[1]-p[0], p[-1]-p[0]); N[q] += nn
        N /= np.linalg.norm(N, axis=1)[:, None]+1e-12
        u = np.linalg.solve(M, np.c_[R, np.ones(len(idx))]); s = u[:, 3]; s = s/max(s.max(), 1e-9)
        # setengah tegang, setengah Coons: jarak titik tetap merata
        V[idx] = u[:, :3]*.6+Vb[idx]*.4+N[idx]*(GB[idx]*s)[:, None]
    for z, b in enumerate(bidang):                                                   # bidang bermedan: titik dalam ikut satu permukaan |x| = f(s,z)
        if b.get('medan'): m_ = np.zeros(n, bool); m_[[i for q, y in zip(F, Z) if y == z for i in q]] = True; tep = np.zeros(n, bool); tep[[i for e, c in jm.items() if c == 1 for i in e]] = True; m_ &= ~tep; V[m_] = b['medan'](V[m_])
    ts = [tuple(e) for e, c in jm.items() if c == 2 and any(tj[list(e), i].all() for i in range(tj.shape[1]))]
    return V, F, Z, ts
def panel(nama, bidang, mat='Cat', *, tajam=(), kunci=(), simetris=False, celah=.0010, tebal=.0024, bevel=.0009, r=.0022, sudut=30., keluar=(1, 0, 0), parent=None, lokal=None, cermin=True, uv=0.):
    V, F, Z, ts = jahit(bidang, tajam, kunci, simetris=simetris); bm = bmesh.new(); vs = [bm.verts.new((p[0], HALF_WB-p[1], p[2])) for p in V]; 
    for q in F:
        try: bm.faces.new([vs[i] for i in q])
        except ValueError: pass
    bm.edges.ensure_lookup_table(); cl = bm.edges.layers.float.new('crease_edge'); es = []
    for a, b in ts:
        e = bm.edges.get((vs[a], vs[b]))
        if e and sum(f.calc_area() for f in e.link_faces) > 1.2e-5: es.append(e)
    if simetris:
        g = bmesh.ops.duplicate(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces)); mp = g['edge_map']; es += [mp[e] for e in es]
        for v in g['geom']:
            if isinstance(v, bmesh.types.BMVert): v.co.x *= -1
        bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if abs(v.co.x) < 1e-5], dist=1e-5); es = [e for e in es if e.is_valid]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update()
    from mathutils import Vector
    if sum((f.normal*f.calc_area() for f in bm.faces), Vector()).dot(Vector(keluar)) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    if es and r: bmesh.ops.bevel(bm, geom=es, offset=r, segments=3, profile=.5, affect='EDGES', clamp_overlap=True)
    _susut(bm, celah); me = bpy.data.meshes.new(nama); bm.to_mesh(me); bm.free()
    if lokal is not None: me.transform(lokal)
    ob = bpy.data.objects.new(nama, me); common.STATE['ROOT_COL'].objects.link(ob); return _akhiri(ob, mat, cermin and not simetris, tebal, bevel, sudut, uv, parent)

def medan(f, tepi, punggung=()):
    """Medan panel: x = f(s,z) + punggungan lembut di garis lipat. punggung = [(garis, tinggi, lebar, naik, turun)]; hilang di tepi panel."""
    E = np.vstack([np.atleast_2d(np.array(t, float)) for t in tepi])[:, 1:]
    def jarak(q, P): a, b = P[:-1], P[1:]; ab = b-a; t = np.clip(((q[:, None]-a)*ab).sum(2)/np.maximum((ab**2).sum(1), 1e-12), 0, 1); d = np.linalg.norm(q[:, None]-(a+ab*t[..., None]), axis=2); i = d.argmin(1); r = np.arange(len(q)); return d[r, i], (i+t[r, i])/len(a)
    def g(V):
        q = V[:, 1:]; x = f(q); w = np.clip(np.linalg.norm(q[:, None]-E[None], axis=2).min(1)/.014, 0, 1); w = w*w*(3-2*w)
        for P, h, l, a, b in punggung: d, t = jarak(q, np.array(P, float)[:, 1:]); x = x+h*np.exp((.005-np.hypot(d, .005))/l)*w*np.clip(t/a, 0, 1)*np.clip((1-t)/b, 0, 1)
        return np.c_[x, q]
    return g
def sub(b, u0, u1, v0, v1, naik=(0, 0, 0)):
    """Bidang baru: potongan (u,v) dari bidang b."""
    G = coons(*b['sisi'], 61, 61)+np.array(naik); f = lambda i: int(round(i*60)); a, c, d, e = f(u0), f(u1), f(v0), f(v1)
    return dict(sisi=[G[a:c+1, d], G[c, d:e+1], G[a:c+1, e][::-1], G[a, d:e+1][::-1]], n=b['n'])
def kotakan(P, n): 
    """Bidang dari empat sudut."""
    return dict(sisi=[garis(P[i], P[(i+1) % 4]) for i in range(4)], n=n)
def L(*p): return np.array(p, float)

def loft(nama, R, mat, *, tutup=False, ujung=(False, False), uv=None, sudut=40., parent=None, lokal=None, cermin=False, tebal=0.):
    """Jalin barisan penampang R[i][j] = (x,s,z). tutup = penampang melingkar; ujung = tutup kedua ujung; uv = ulangan per meter."""
    from .panel import _akhiri
    R = np.array(R, float); m, n = R.shape[:2]; bm = bmesh.new(); ul = bm.loops.layers.uv.new('UVMap') if uv else None; V = [[bm.verts.new((p[0], HALF_WB-p[1], p[2])) for p in r] for r in R]
    U = np.zeros((m, n+1)); W = np.zeros((m, n+1)); du = np.linalg.norm(np.diff(np.concatenate([R, R[:, :1]], 1), axis=1), axis=2); U[:, 1:] = np.cumsum(du, 1); U -= U[:, -1:]/2; W[1:] = np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=2).mean(1))[:, None]
    for i in range(m-1):
        for j in range(n if tutup else n-1):
            k = (j+1) % n; q = [(i, j, j), (i, k, j+1), (i+1, k, j+1), (i+1, j, j)]
            try: f = bm.faces.new([V[a][b] for a, b, _ in q])
            except ValueError: continue
            if uv:
                for l, (a, _, c) in zip(f.loops, q): l[ul].uv = (U[a, c]*uv, W[a, 0]*uv)
    if ujung[0]: bm.faces.new(V[0])
    if ujung[1]: bm.faces.new(V[-1][::-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(nama); bm.to_mesh(me); bm.free()
    if lokal is not None: me.transform(lokal)
    ob = bpy.data.objects.new(nama, me); common.STATE['ROOT_COL'].objects.link(ob); return _akhiri(ob, mat, cermin, tebal, 0, sudut, 0., parent)
