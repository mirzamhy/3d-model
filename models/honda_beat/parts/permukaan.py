"""Kulit induk halus (spline C2 lewat titik ukur) + panel yang dipotong menurut garis sambungan nyata.
Normal panel diambil dari kulit induk, jadi pantulan tetap menerus melewati celah."""
import math
import bpy, numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
from mathutils.geometry import delaunay_2d_cdt
from . import common
from .common import HALF_WB, add_tube
from .panel import KAM, _rodr, _AXD, _AXP
import bmesh

def _kardinal(t, q, patah=()):
    """Matriks bobot spline kubik natural: nilai(q) = M @ nilai(t). patah = indeks simpul bersudut."""
    t = np.asarray(t, float); q = np.asarray(q, float); n = len(t); M = np.zeros((len(q), n)); ruas = [0, *sorted(patah), n-1]
    for a, b in zip(ruas, ruas[1:]):
        tt = t[a:b+1]; m = len(tt); I = np.eye(m)
        lo = -np.inf if a == 0 else tt[0]; hi = np.inf if b == n-1 else tt[-1]; s = (q >= lo) & (q <= hi) if hi == np.inf else (q >= lo) & (q < hi)
        if not s.any(): continue
        x = q[s]
        if m == 2: w = (x-tt[0])/(tt[1]-tt[0]); M[s, a] = 1-w; M[s, b] = w; continue
        h = np.diff(tt); A = np.zeros((m, m)); R = np.zeros((m, m)); A[0, 0] = A[-1, -1] = 1.
        for i in range(1, m-1):
            A[i, i-1], A[i, i], A[i, i+1] = h[i-1], 2*(h[i-1]+h[i]), h[i]; R[i] = 6*((I[i+1]-I[i])/h[i]-(I[i]-I[i-1])/h[i-1])
        D = np.linalg.solve(A, R); k = np.clip(np.searchsorted(tt, x, 'right')-1, 0, m-2); hk = h[k]; u = (x-tt[k]); v = tt[k+1]-x
        W = (D[k]*(v**3)[:, None]+D[k+1]*(u**3)[:, None])/(6*hk)[:, None]+(I[k]-D[k]*(hk**2)[:, None]/6)*(v/hk)[:, None]+(I[k+1]-D[k+1]*(hk**2)[:, None]/6)*(u/hk)[:, None]
        M[s, a:b+1] = W
    return M

class Kulit:
    """ctl[i][j] titik kerja (x,s,z). simetris: baris 0 di x=0, dicerminkan; u berjalan -1..1."""
    def __init__(self, ctl, *, simetris=False, patah_u=(), patah_v=(), ke=None, h=False):
        C = np.array([[tuple(p) for p in r] for r in ctl], float); self.h = h; n = len(C)
        du = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=2).mean(1))]; dv = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=1), axis=2).mean(0))]
        self.Lu, self.Lv = du[-1], dv[-1]; self.tu, self.tv = du/du[-1], dv/dv[-1]
        if simetris: C = np.concatenate([C[:0:-1]*[-1, 1, 1], C]); self.tu = np.r_[-self.tu[:0:-1], self.tu]; patah_u = [n-1+i for i in patah_u]+[n-1-i for i in patah_u if i]
        self.C, self.pu, self.pv, self.sim = C, tuple(patah_u), tuple(patah_v), simetris; self.tanda = 1.; self.u0 = -1. if simetris else 0.
        if ke is not None:
            _, nn = self.pn(self.kisi(9, 9)); self.tanda = 1. if (nn@np.array(ke, float)).sum() >= 0 else -1.
        self._g = None
    def kisi(self, a, b): g = np.meshgrid(np.linspace(self.u0, 1, a), np.linspace(0, 1, b), indexing='ij'); return np.stack([g[0].ravel(), g[1].ravel()], 1)
    def p(self, uv):
        uv = np.atleast_2d(np.asarray(uv, float)); return np.einsum('ni,nj,ijk->nk', _kardinal(self.tu, uv[:, 0], self.pu), _kardinal(self.tv, uv[:, 1], self.pv), self.C, optimize=True)
    def turun(self, uv, e=1e-4):
        uv = np.atleast_2d(np.asarray(uv, float)); a = np.array([e, 0]); b = np.array([0, e])
        return (self.p(uv+a)-self.p(uv-a))/(2*e), (self.p(uv+b)-self.p(uv-b))/(2*e)
    def pn(self, uv):
        du, dv = self.turun(uv, 1e-3); n = np.cross(du, dv); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]; return self.p(uv), n*self.tanda
    def _bantu(self):
        if self._g is None: self._g = self.kisi(121 if self.sim else 81, 121); self._gp, self._gn = self.pn(self._g)
        return self._g, self._gp, self._gn
    def titik(self, X, it=12):
        """uv titik terdekat di kulit ke titik 3D X."""
        X = np.atleast_2d(np.asarray(X, float)); g, gp, _ = self._bantu(); uv = g[np.argmin(((X[:, None]-gp[None])**2).sum(2), 1)].copy()
        for _ in range(it):
            du, dv = self.turun(uv); r = X-self.p(uv); a, b, c = (du*du).sum(1)+1e-9, (du*dv).sum(1), (dv*dv).sum(1)+1e-9; e, f = (du*r).sum(1), (dv*r).sum(1); d = a*c-b*b+1e-12
            uv += np.clip(np.stack([(c*e-b*f)/d, (a*f-b*e)/d], 1), -.05, .05); uv[:, 0] = np.clip(uv[:, 0], self.u0-.12, 1.12); uv[:, 1] = np.clip(uv[:, 1], -.12, 1.12)
        return uv
    def _proy(self, X, v):
        c = KAM[v[0]]; R = np.array(c['R']); p = np.array(c['pos']); X = X*[-1, 1, 1] if v.endswith('m') else X
        if self.h: X = _AXP+(X-_AXP)@_rodr(_AXD*c['setang']).T
        Y = (X-p)@R.T; u = c['pp'][0]+c['f']*Y[:, 0]/Y[:, 2]; return np.stack([c['ukuran'][0]-u if c['cermin'] else u, c['pp'][1]+c['f']*Y[:, 1]/Y[:, 2]], 1), p
    def foto(self, v, px, it=14):
        """uv kulit yang tampak di piksel-piksel foto v (akhiran m = sisi seberang)."""
        px = np.atleast_2d(np.asarray(px, float)); g, gp, gn = self._bantu(); q, p = self._proy(gp, v)
        if v.endswith('m'): p = p*[-1, 1, 1]
        hadap = (gn*(p-gp)).sum(1) > 0; D = ((px[:, None]-q[None])**2).sum(2)+np.where(hadap, 0, 1e9)[None]; uv = g[D.argmin(1)].copy()
        for _ in range(it):
            e = 1e-4; q0 = self._proy(self.p(uv), v)[0]; a = (self._proy(self.p(uv+[e, 0]), v)[0]-q0)/e; b = (self._proy(self.p(uv+[0, e]), v)[0]-q0)/e; r = px-q0; d = a[:, 0]*b[:, 1]-a[:, 1]*b[:, 0]; d = np.where(np.abs(d) < 1e-6, 1e-6, d)
            uv += np.clip(np.stack([(r[:, 0]*b[:, 1]-r[:, 1]*b[:, 0])/d, (a[:, 0]*r[:, 1]-a[:, 1]*r[:, 0])/d], 1), -.04, .04); uv = np.clip(uv, [self.u0-.1, -.1], [1.1, 1.1])
        return uv

def rapat(uv, K, jarak=.004, tutup=True):
    """Rapatkan poligon uv sehingga jarak titik di kulit <= jarak."""
    uv = np.asarray(uv, float); q = np.vstack([uv, uv[:1]]) if tutup else uv; P = K.p(q); o = []
    for i in range(len(q)-1):
        m = max(1, int(np.ceil(np.linalg.norm(P[i+1]-P[i])/jarak)))
        for k in range(m): o.append(q[i]+(q[i+1]-q[i])*k/m)
    if not tutup: o.append(q[-1])
    return np.array(o)
def lengkung(uv, n=6, tutup=True):
    """Catmull halus lewat titik uv."""
    P = np.asarray(uv, float); N = len(P); o = []; t = np.arange(n)/n
    for i in range(N if tutup else N-1):
        a, b, c, d = (P[(i+k)%N] for k in (-1, 0, 1, 2)) if tutup else (P[max(i-1, 0)], P[i], P[i+1], P[min(i+2, N-1)])
        for x in t: o.append(.5*(2*b+(c-a)*x+(2*a-5*b+4*c-d)*x*x+(3*b-a-3*c+d)*x**3))
    if not tutup: o.append(P[-1])
    return np.array(o)
def _luas(p): return .5*float((p[:, 0]*np.roll(p[:, 1], -1)-np.roll(p[:, 0], -1)*p[:, 1]).sum())
def geser_uv(K, uv, d):
    """Geser poligon tertutup di permukaan sejauh d meter ke dalam (+) atau ke luar (-). Kembali uv dan arah 'ke luar' 3D."""
    P, n = K.pn(uv); du, dv = K.turun(uv); a = P-np.roll(P, 1, 0); b = np.roll(P, -1, 0)-P
    a /= np.maximum(np.linalg.norm(a, axis=1), 1e-9)[:, None]; b /= np.maximum(np.linalg.norm(b, axis=1), 1e-9)[:, None]; t = a+b; t /= np.maximum(np.linalg.norm(t, axis=1), 1e-6)[:, None]
    s = np.sign(_luas(uv))*K.tanda; m = np.cross(n, t)*s; k = 1/np.maximum((np.cross(n, a)*m).sum(1)*s, .5); g = m*(np.asarray(d)*k)[:, None]
    A, B_, C = (du*du).sum(1)+1e-9, (du*dv).sum(1), (dv*dv).sum(1)+1e-9; e, f = (du*g).sum(1), (dv*g).sum(1); D = A*C-B_*B_+1e-14
    o = np.stack([(C*e-B_*f)/D, (A*f-B_*e)/D], 1); pj = np.hypot(o[:, 0]*K.Lu, o[:, 1]*K.Lv); mx = 4*np.abs(np.asarray(d)*np.ones(len(o)))+1e-12   # cegah duri di titik kulit yang hampir lipat
    return uv+o*np.minimum(1, mx/np.maximum(pj, 1e-12))[:, None], -m
def _dalam(q, L):
    r = np.zeros(len(q), bool)
    for p in L:
        a, b = p, np.roll(p, -1, 0)
        for i in range(0, len(q), 4000):
            x, y = q[i:i+4000, 0:1], q[i:i+4000, 1:2]
            with np.errstate(divide='ignore', invalid='ignore'): c = ((a[None, :, 1] > y) != (b[None, :, 1] > y)) & (x < (b[None, :, 0]-a[None, :, 0])*(y-a[None, :, 1])/(b[None, :, 1]-a[None, :, 1])+a[None, :, 0])
            r[i:i+4000] ^= c.sum(1) % 2 == 1
    return r

def objek(nama, V, F, N, mat, parent=None, lokal=None, uvs=None):
    """Mesh dari titik kerja + normal titik kerja."""
    V = np.asarray(V, float); N = np.asarray(N, float); W = np.stack([V[:, 0], HALF_WB-V[:, 1], V[:, 2]], 1); M = np.stack([N[:, 0], -N[:, 1], N[:, 2]], 1)
    if lokal is not None: L = np.array(lokal); W = W@L[:3, :3].T+L[:3, 3]; M = M@L[:3, :3].T
    me = bpy.data.meshes.new(nama); me.from_pydata(W.tolist(), [], [tuple(f) for f in F]); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); M /= np.maximum(np.linalg.norm(M, axis=1), 1e-9)[:, None]
    if uvs is not None:
        l = me.uv_layers.new(name='UVMap'); ix = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', ix); l.data.foreach_set('uv', np.asarray(uvs, float)[ix].ravel())
    me.normals_split_custom_set_from_vertices(M.tolist()); ob = bpy.data.objects.new(nama, me); common.STATE['ROOT_COL'].objects.link(ob); me.materials.append(common.STATE['MATS'][mat])
    if parent is not None: ob.parent = parent
    common.STATE['ALL_OBJS'].append(ob); return ob

def panel(nama, K, kontur, mat='Cat', *, lubang=(), celah=.0010, tebal=.0024, r=.0011, jarak=.0075, naik=0., cermin=False, parent=None, lokal=None, uvs=None, belakang=True, tepi=.004):
    """Potong kulit K menurut kontur uv (tertutup) dan lubang; tepi dibulatkan jari-jari r, tebal ke dalam."""
    L = [rapat(kontur, K, tepi)]+[rapat(h, K, tepi) for h in lubang]; TH = [0, math.pi/4, math.pi/2] if r > 0 else [0]; cincin = []
    for i, c in enumerate(L):
        s = 1. if i == 0 else -1.; rg = []
        for th in TH: q, ke = geser_uv(K, c, s*(celah+r*(1-math.sin(th)))); rg.append((q, ke*s, r*(1-math.cos(th)), th))
        cincin.append(rg)
    B1 = [rg[0][0] for rg in cincin]; sk = np.array([K.Lu, K.Lv]); lo, hi = B1[0].min(0), B1[0].max(0); nu, nv = (max(3, int(math.ceil((hi[k]-lo[k])*sk[k]/jarak))) for k in (0, 1))
    g = np.meshgrid(np.linspace(lo[0], hi[0], nu), np.linspace(lo[1], hi[1], nv), indexing='ij'); q = np.stack([g[0].ravel(), g[1].ravel()], 1); q = q[_dalam(q, B1)]; bt = np.vstack(B1)
    if len(q):
        kt = KDTree(len(bt)); [kt.insert((*(b*sk), 0), i) for i, b in enumerate(bt)]; kt.balance(); dk = np.array([kt.find((*(a*sk), 0))[2] for a in q]); q = q[dk > jarak*.42]
    A = np.vstack([bt, q]); E = []; o = 0
    for b in B1: m = len(b); E += [(o+i, o+(i+1)%m) for i in range(m)]; o += m
    vo, _, fo, *_ = delaunay_2d_cdt([Vector(a*sk) for a in A], E, [], 0, 1e-7); vo = np.array([tuple(v) for v in vo])/sk; fo = np.array([f[:3] for f in fo], int); fo = fo[_dalam(vo[fo].mean(1), B1)]
    P, n = K.pn(vo); P = P+n*naik; V = [P]; N = [n]; U = [vo]; F = []; a, b, c = P[fo[:, 0]], P[fo[:, 1]], P[fo[:, 2]]; bal = (np.cross(b-a, c-a)*n[fo[:, 0]]).sum(1) < 0; fo[bal] = fo[bal][:, ::-1]
    # sumbu kerja kidal: urutan muka dibalik saat jadi koordinat Blender
    F += [tuple(f[::-1]) for f in fo.tolist()]; off = len(P)
    def tambah(p, nn, u): nonlocal off; V.append(p); N.append(nn); U.append(u); off += len(p); return off-len(p)
    for rg in cincin:
        idx = None
        for q_, ke, dp, th in rg:
            pp, nn = K.pn(q_); i0 = tambah(pp+nn*(naik-dp), nn*math.cos(th)+ke*math.sin(th), q_); m = len(q_)
            if idx is not None: _sabuk(F, V, N, idx, i0, m)
            idx = i0
        pp, nn = K.pn(rg[-1][0]); i1 = tambah(pp+nn*(naik-rg[-1][2]), rg[-1][1], rg[-1][0]); i2 = tambah(pp+nn*(naik-tebal), rg[-1][1], rg[-1][0]); _sabuk(F, V, N, i1, i2, len(pp)); rg.append(i2)
    if belakang:
        i0 = tambah(P-n*tebal, -n, vo); F += [tuple(i0+k for k in f) for f in fo.tolist()]
        for rg in cincin:       # sambung bibir belakang
            c0 = rg[0][0]; pp, nn = K.pn(c0); a0 = tambah(pp+nn*(naik-tebal), -nn, c0); pe, ne = K.pn(rg[-2][0]); b0 = tambah(pe+ne*(naik-tebal), -ne, rg[-2][0]); _sabuk(F, V, N, a0, b0, len(c0))
    V, N, U = np.vstack(V), np.vstack(N), np.vstack(U)
    if cermin == 'saja': V = V*[-1, 1, 1]; N = N*[-1, 1, 1]; F = [f[::-1] for f in F]
    elif cermin: m = len(V); V = np.vstack([V, V*[-1, 1, 1]]); N = np.vstack([N, N*[-1, 1, 1]]); U = np.vstack([U, U]); F += [tuple(m+k for k in f[::-1]) for f in F]
    return objek(nama, V, F, N, mat, parent, lokal, uvs(U) if callable(uvs) else None)
def _sabuk(F, V, N, i, j, m):
    A = np.vstack(V) if len(V) > 1 else V[0]; M = np.vstack(N) if len(N) > 1 else N[0]
    a, b, c = A[i:i+m], np.roll(A[i:i+m], -1, 0), A[j:j+m]; nn = np.cross(b-a, c-a); s = float((nn*(M[i:i+m]+M[j:j+m])).sum())
    for k in range(m):
        q = (i+k, i+(k+1)%m, j+(k+1)%m, j+k); F.append(q[::-1] if s > 0 else q)

def pita(nama, K, uv, prof, mat, *, tutup=False, naik=0., cermin=False, parent=None, lokal=None, sharp=40):
    """Batang/lis mengikuti jalur uv di kulit; prof poligon 2D (samping, keluar)."""
    P, n = K.pn(uv); P = P+n*naik; bm = bmesh.new(); T = np.roll(P, -1, 0)-np.roll(P, 1, 0) if tutup else np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; S = np.cross(n, T); R = []
    for sx in ((1, -1) if cermin else (1,)):
        R = [[bm.verts.new((Vector(((p+s*a+m*b)[0]*sx, HALF_WB-(p+s*a+m*b)[1], (p+s*a+m*b)[2])) if lokal is None else lokal@Vector(((p+s*a+m*b)[0]*sx, HALF_WB-(p+s*a+m*b)[1], (p+s*a+m*b)[2])))) for a, b in prof] for p, s, m in zip(P, S, n)]
        k = len(prof); N_ = len(R)
        for i in range(N_ if tutup else N_-1):
            for j in range(k): bm.faces.new((R[i][j], R[i][(j+1)%k], R[(i+1)%N_][(j+1)%k], R[(i+1)%N_][j]))
        if not tutup: bm.faces.new(R[0][::-1]); bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return common.new_obj(nama, bm, mat, parent=parent, sharp_angle=sharp)

def geser_kulit(K, dalam, nu=25, nv=25, ke=None):
    """Kulit baru = K + normal * dalam(uv) (meter, negatif = masuk). uv tetap sama artinya."""
    us, vs = np.linspace(K.u0, 1, nu), np.linspace(0, 1, nv); g = np.stack([a.ravel() for a in np.meshgrid(us, vs, indexing='ij')], 1); P, n = K.pn(g); C = (P+n*np.asarray(dalam(g))[:, None]).reshape(nu, nv, 3)
    B = Kulit.__new__(Kulit); B.C, B.tu, B.tv, B.Lu, B.Lv, B.pu, B.pv, B.sim, B.tanda, B.u0, B.h, B._g = C, us, vs, K.Lu, K.Lv, (), (), K.sim, 1., K.u0, K.h, None
    a, b = B.pn(g)[1], n; B.tanda = 1. if (a*b).sum() > 0 else -1.; return B
def jembatan(nama, cincin, mat, *, tutup=True, balik=False, cermin=False, parent=None, lokal=None, sharp=40, lantai=False):
    """Sambung cincin titik kerja menjadi permukaan (dinding ceruk, bibir)."""
    bm = bmesh.new()
    for sx in ((1, -1) if cermin else (1,)):
        R = []
        for c in cincin:
            r = []
            for p in c:
                q = Vector((p[0]*sx, HALF_WB-p[1], p[2])); r.append(bm.verts.new(lokal@q if lokal is not None else q))
            R.append(r)
        n = len(R[0])
        for a, b in zip(R, R[1:]):
            for i in range(n if tutup else n-1): f = (a[i], a[(i+1) % n], b[(i+1) % n], b[i]); bm.faces.new(f if (sx > 0) != balik else f[::-1])
        if lantai: bm.faces.new(R[-1])
    return common.new_obj(nama, bm, mat, parent=parent, sharp_angle=sharp)
def tempel(nama, K, sudut, mat, *, naik=.0004, n=10, cermin=False, parent=None, lokal=None):
    """Stiker di kulit: sudut uv kiri-atas, kanan-atas, kanan-bawah, kiri-bawah (dilihat dari luar)."""
    a, b, c, d = (np.array(q, float) for q in sudut); V, U, F = [], [], []; m = n+1
    for i in range(m):
        for j in range(m): x, y = i/n, j/n; V.append((a*(1-x)+b*x)*(1-y)+(d*(1-x)+c*x)*y); U.append((x, 1-y))
    F = [(i*m+j, (i+1)*m+j, (i+1)*m+j+1, i*m+j+1) for i in range(n) for j in range(n)]; P, nn = K.pn(np.array(V)); P = P+nn*naik; f = F[0]; w = np.cross(P[f[1]]-P[f[0]], P[f[2]]-P[f[0]])
    if (w*nn[f[0]]).sum() > 0: F = [f[::-1] for f in F]            # koordinat kerja kidal
    U = np.array(U)
    if cermin: q = P*[-1, 1, 1]; k = len(P); P = np.vstack([P, q]); nn = np.vstack([nn, nn*[-1, 1, 1]]); F += [tuple(k+i for i in f[::-1]) for f in F]; U = np.vstack([U, U*[-1, 1]+[1, 0]])
    return objek(nama, P, F, nn, mat, parent, lokal, U)

def tempel_foto(nama, K, v, sudut, mat, *, naik=.0004, n=20, m=6, sisi='kedua', balik=False):
    """Stiker lurus menurut foto: kisi dibuat di piksel foto lalu dijatuhkan ke kulit. balik=True untuk tulisan (terbaca di kedua sisi)."""
    a, b, c, d = (np.array(q, float) for q in sudut); G = [((a*(1-i/n)+b*i/n)*(1-j/m)+(d*(1-i/n)+c*i/n)*j/m, (i/n, 1-j/m)) for i in range(n+1) for j in range(m+1)]
    uv = np.array(K.foto(v, [g[0] for g in G])); U = np.array([g[1] for g in G]); P, nn = K.pn(uv); P = P+nn*naik; w = m+1; F = [(i*w+j, (i+1)*w+j, (i+1)*w+j+1, i*w+j+1) for i in range(n) for j in range(m)]; f = F[0]
    if (np.cross(P[f[1]]-P[f[0]], P[f[2]]-P[f[0]])*nn[f[0]]).sum() > 0: F = [f[::-1] for f in F]
    s0 = 1 if P[0][0] > 0 else -1; V, N, UU, FF = [], [], [], []
    for s in {'kedua': (1, -1), 'kiri': (-1,), 'kanan': (1,)}[sisi]:
        k = s*s0; o = sum(map(len, V)); V.append(P*[k, 1, 1]); N.append(nn*[k, 1, 1]); FF += [tuple(o+i for i in (f if k > 0 else f[::-1])) for f in F]; UU.append(U*[-1, 1]+[1, 0] if balik and s > 0 else U)
    return objek(nama, np.vstack(V), FF, np.vstack(N), mat, None, None, np.vstack(UU))
def alas(nama, K, uv, mat='Cat', w=.007, naik=-.0026, **k):
    """Pita penutup di balik celah sambungan supaya celah tampak gelap, bukan tembus."""
    return pita(nama, K, rapat(uv, K, .008, False), [(-w, 0), (w, 0), (w, -.0012), (-w, -.0012)], mat, naik=naik, **k)

def faset(nama, K, uv, mat, dalam=.014, sel=.0065, tonjol=.0014, tepi=.012, naik=0., **k):
    """Reflektor cekung berfaset piramida kecil di balik kaca sein."""
    q = rapat(uv, K, .002); sk = np.array([K.Lu, K.Lv]); lo, hi = q.min(0), q.max(0); bm = bmesh.new(); e = sel/sk; lokal = k.pop('lokal', None); cer = k.pop('cermin', False)
    D = lambda a: naik-dalam*np.clip(np.sqrt((((q[None]-a[:, None])*sk)**2).sum(2).min(1))/tepi, .15, 1)**.8
    us = np.arange(lo[0], hi[0], e[0]); vs = np.arange(lo[1], hi[1], e[1]); g = np.array([(a, b) for a in us for b in vs]); c = g+e/2; ok = _dalam(c, [q]); g, c = g[ok], c[ok]
    pj = [g, g+[e[0], 0], g+e, g+[0, e[1]], c]; X = []
    for i, a in enumerate(pj): P, n = K.pn(a); X.append(P+n*(D(a)+(tonjol if i == 4 else 0))[:, None])
    for sx in ((1, -1) if cer else (1,)):
        for i in range(len(g)):
            v = []
            for a in X: w = Vector((a[i][0]*sx, HALF_WB-a[i][1], a[i][2])); v.append(bm.verts.new(lokal@w if lokal is not None else w))
            for j in range(4): f = (v[j], v[(j+1) % 4], v[4]); bm.faces.new(f if sx*K.tanda < 0 else f[::-1])
    return common.new_obj(nama, bm, mat, sharp_angle=1, weighted=False, **k)
