"""Dasar: kamera foto, medan permukaan (thin plate spline), lembar panel yang dipotong dari medan, penyelesaian mesh."""
import math, json
from pathlib import Path
import bmesh, bpy, numpy as np
from mathutils import Vector, Matrix
from mathutils.geometry import delaunay_2d_cdt
from . import common
from .common import HALF_WB
from .alat import _geser, _luas, bulat
DATA = Path(__file__).resolve().parent.parent/'data'
KAM = json.load(open(DATA/'kamera.json'))['kamera']
for _v in KAM.values():
    for _k in ('pp', 'pos', 'R'): _v[_k] = np.array(_v[_k])
_J = lambda n: json.load(open(DATA/n)) if (DATA/n).exists() else {}
UKUR = {k: np.array(v) for k, v in {**_J('kamera.json')['X'], **_J('simpul.json')}.items()}                              # titik sudut (|x|, s, z)
KURVA = {**{k: np.array(v['P']) for k, v in _J('garis.json').items()}, **{k: np.array(v) for k, v in _J('garisb.json').items()}}   # garis 3D terukur
JEJAK = _J('jejak.json')                                                                                              # garis piksel tiap foto
UKURAN = dict(F0=(2148, 853), F1=(2560, 1706), F2=(2560, 1706), F3=(2560, 1535), F4=(1280, 853), F5=(1280, 853), F6=(1280, 853), F7=(1280, 853), F8=(1280, 853), F9=(2030, 853))
def _lurus(h, k):
    g = h.copy()
    for _ in range(12): g = h/(1+k*(g**2).sum(1))[:, None]
    return g
def proy(k, P):
    v = KAM[k]; P = np.atleast_2d(P); q = (np.c_[P[:, 0], -P[:, 1], P[:, 2]]-v['pos'])@v['R'].T; h = q[:, :2]/q[:, 2:]; return v['pp']+v['f']*h*(1+v.get('k1', 0)*(h**2).sum(1))[:, None]
def sinar(k, uv):
    v = KAM[k]; uv = np.atleast_2d(np.array(uv, float)); d = np.c_[_lurus((uv-v['pp'])/v['f'], v.get('k1', 0)), np.ones(len(uv))]@v['R']; o = v['pos']; return np.array([o[0], -o[1], o[2]]), d*[1, -1, 1]
def di(k, uv, kiri=True, **a):
    """Sinar foto k dipotong bidang x= (setengah lebar), s= atau z=. Hasil (|x|, s, z)."""
    o, d = sinar(k, uv); (n, c), = a.items(); i = 'xsz'.index(n); c = np.asarray(c, float)*(-1 if n == 'x' and kiri else 1); t = (c-o[i])/d[:, i]; P = o+d*np.reshape(t, (-1, 1)); return np.c_[np.abs(P[:, 0]), P[:, 1:]]
def r(s): return np.array([[float(v) for v in p.split(',')] for p in s.split()])
def K(nama, semua=True): return KURVA[nama].copy()
def _dalam(q, L):
    r = np.zeros(len(q), bool)
    for p in L:
        a, b = p, np.roll(p, -1, 0)
        for i in range(0, len(q), 4000):
            x, y = q[i:i+4000, 0:1], q[i:i+4000, 1:2]
            with np.errstate(divide='ignore', invalid='ignore'): c = ((a[None, :, 1] > y) != (b[None, :, 1] > y)) & (x < (b[None, :, 0]-a[None, :, 0])*(y-a[None, :, 1])/(b[None, :, 1]-a[None, :, 1])+a[None, :, 0])
            r[i:i+4000] ^= c.sum(1) % 2 == 1
    return r
def halusi(P, n):
    """Lengkung catmull lewat titik, n contoh berjarak sama."""
    q = np.array([tuple(a) for a in common.catmull([tuple(p)+(0,)*(3-len(p)) for p in P], 24)])[:, :len(P[0])]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; t = np.linspace(0, L[-1], n)
    return np.stack([np.interp(t, L, q[:, k]) for k in range(q.shape[1])], 1)
def _susut(bm, celah):
    if celah == 0: return
    ger = {}
    for v in bm.verts:
        bs = [e for e in v.link_edges if e.is_boundary]
        if len(bs) != 2: continue
        t = Vector()
        for e in bs:
            f = e.link_faces[0]; d = (e.other_vert(v).co-v.co)
            m_ = (f.calc_center_median()-(e.verts[0].co+e.verts[1].co)*.5); d.normalize(); m_ = m_-d*m_.dot(d)
            if m_.length > 1e-9: t += m_.normalized()
        if t.length > 1e-6: ger[v] = t.normalized()*min(celah*2/max(t.length, .8), celah*2)
    for v, d in ger.items(): v.co += d
def _akhiri(ob, mat, cermin, tebal, bevel, sudut, uv=0., parent=None):
    bpy.context.view_layer.objects.active = ob; me = ob.data
    for p in me.polygons: p.use_smooth = True
    for m_ in ([mat] if isinstance(mat, str) else mat): me.materials.append(common.STATE['MATS'][m_])
    def pasang(tipe, **kw):
        m = ob.modifiers.new(tipe, tipe)
        for k, v in kw.items(): setattr(m, k, v)
        bpy.ops.object.modifier_apply(modifier=m.name)
    if tebal > 0: pasang('SOLIDIFY', thickness=tebal, offset=-1., use_even_offset=False, use_quality_normals=True)
    if bevel > 0: pasang('BEVEL', width=bevel, segments=2, limit_method='ANGLE', angle_limit=math.radians(55), use_clamp_overlap=True)
    if cermin: pasang('MIRROR', use_axis=(True, False, False), use_clip=False, use_mirror_merge=False)
    if sudut:
        bm = bmesh.new(); bm.from_mesh(ob.data); th = math.radians(sudut)
        for e in bm.edges: e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0.) <= th
        bm.to_mesh(ob.data); bm.free()
    pasang('WEIGHTED_NORMAL', keep_sharp=True, weight=75)
    if uv: common.apply_box_uv_mesh(ob.data, uv)
    if parent is not None: ob.parent = parent
    common.STATE['ALL_OBJS'].append(ob); return ob
class Medan:
    """Permukaan licin c = f(a,b) lewat titik (x,s,z). sumbu 'S' x=f(s,z), 'T' z=f(x,s), 'D' s=f(x,z) muka depan, 'B' s=f(x,z) muka belakang. T/D/B dicerminkan otomatis."""
    U = dict(S=(1, 2, 0, 1), T=(0, 1, 2, 1), D=(0, 2, 1, -1), B=(0, 2, 1, 1))
    def __init__(m, sumbu, P, halus=0., tambah=()):
        m.j = sumbu; m.a, m.b, m.c, m.t = m.U[sumbu]; m.tambah = list(tambah); P = np.array(P, float)
        if sumbu != 'S': P = np.vstack([P, P[P[:, 0] > 1e-3]*[-1, 1, 1]])
        k = np.round(P/.002).astype(int)[:, [m.a, m.b]]; _, i = np.unique(k, axis=0, return_index=True); P = P[i]; m.p = P[:, [m.a, m.b]]; n = len(P); K = np.zeros((n+3, n+3)); K[:n, :n] = m._u(m.p)+np.eye(n)*halus; K[:n, n:] = np.c_[np.ones(n), m.p]; K[n:, :n] = K[:n, n:].T; m.w = np.linalg.solve(K, np.r_[P[:, m.c], 0, 0, 0])
    def _u(m, q): r2 = ((q[:, None]-m.p[None])**2).sum(2); return .5*r2*np.log(np.maximum(r2, 1e-16))
    def dasar(m, q): q = np.atleast_2d(np.array(q, float)); return np.concatenate([m._u(c)@m.w[:-3] for c in np.array_split(q, len(q)//3000+1)])+m.w[-3]+q@m.w[-2:]
    def f(m, q):
        q = np.atleast_2d(np.array(q, float)); y = m.dasar(q)
        for g in m.tambah: y = g(q, y)
        return y
    def n(m, q):
        q = np.atleast_2d(np.array(q, float)); e = .0012; fa = (m.f(q+[e, 0])-m.f(q-[e, 0]))/2/e; fb = (m.f(q+[0, e])-m.f(q-[0, e]))/2/e; N = np.zeros((len(q), 3)); N[:, m.a] = -fa; N[:, m.b] = -fb; N[:, m.c] = 1; return N/np.linalg.norm(N, axis=1)[:, None]*m.t
    def X(m, q, n=0.):
        q = np.atleast_2d(np.array(q, float)); P = np.zeros((len(q), 3)); P[:, m.a], P[:, m.b], P[:, m.c] = q[:, 0], q[:, 1], m.f(q); return P if np.isscalar(n) and n == 0 else P+m.n(q)*np.reshape(n, (-1, 1))
class Gabung(Medan):
    """Dua medan bertemu di lipatan cembung (minimum halus, k = jari-jari kira-kira) atau cekung (maksimum)."""
    def __init__(m, A, B, k=.008, cekung=False, tambah=()): m.A, m.B, m.k, m.ck, m.tambah = A, B, k, cekung, list(tambah); m.j, m.a, m.b, m.c, m.t = A.j, A.a, A.b, A.c, A.t
    def dasar(m, q): a, b = m.A.f(q), m.B.f(q); g = np.sqrt((a-b)**2+m.k**2); return (a+b+(g if m.ck else -g))/2
def jarak_garis(q, P):
    """Jarak titik 2D ke garis patah P dan letaknya 0..1 sepanjang garis; tanda + di kiri arah jalan."""
    P = np.array(P, float); a, b = P[:-1], P[1:]; ab = b-a; o = []
    for c in np.array_split(np.atleast_2d(q), len(q)//4000+1):
        t = np.clip(((c[:, None]-a)*ab).sum(2)/np.maximum((ab**2).sum(1), 1e-12), 0, 1); d = c[:, None]-(a+ab*t[..., None]); L = np.linalg.norm(d, axis=2); i = L.argmin(1); k = np.arange(len(c)); s = np.sign(ab[i, 0]*d[k, i, 1]-ab[i, 1]*d[k, i, 0]); o.append(np.c_[L[k, i], (i+t[k, i])/len(a), s])
    return np.vstack(o).T
def mulus(t): t = np.clip(t, 0, 1); return t*t*(3-2*t)
def rapat(P, h, tutup=True):
    P = np.array(P, float); o = []
    for a, b in (zip(P, np.roll(P, -1, 0)) if tutup else zip(P[:-1], P[1:])): k = max(1, int(math.ceil(np.linalg.norm(b-a)/h))); o += [tuple(a+(b-a)*i/k) for i in range(k)]
    return o if tutup else o+[tuple(P[-1])]
def _rapi(P, e=.0006):
    o = []
    for p in P:
        if not o or math.dist(p, o[-1]) > e: o.append(tuple(p))
    if math.dist(o[0], o[-1]) < e: o.pop()
    return o
def lembar(nama, M, luar, lubang=(), mat='Cat', *, tebal=.0012, naik=0., r=.0018, h=.02, celah=0., sisip=.010, belakang=False, cermin=True, uv=None, parent=None, lokal=None, baris=()):
    """Panel dipotong dari medan M menurut kontur (a,b): tepi luar dibulatkan r lalu dilipat masuk sedalam sisip; normal diambil tepat dari medan (pantulan mulus)."""
    luar = _rapi(luar); luar = luar if _luas(luar) > 0 else luar[::-1]
    if celah: luar = _rapi(_geser(luar, celah))
    L = [rapat(luar, h*.6)]
    for q in lubang:
        q = _rapi(q); q = q if _luas(q) < 0 else q[::-1]
        if celah: q = _rapi(_geser(q, celah))
        L.append(rapat(q, h*.6))
    bm = bmesh.new(); nl = bm.verts.layers.float_vector.new('nf'); lv = [(r*(1-math.cos(t)), naik-r*(1-math.sin(t)), math.sin(t)) for t in np.linspace(0, math.pi/2, 4)] if r else [(0., naik, 1.)]
    V = lambda q, n: [bm.verts.new((p[0], HALF_WB-p[1], p[2])) for p in M.X(q, n)]; F = []; atas = []
    def beri(vs, q, w=1., keluar=None):
        N = M.n(q)
        for i, v in enumerate(vs):
            k = Vector((N[i][0], -N[i][1], N[i][2]))
            if keluar is not None: k = (k*w+keluar[i]*math.sqrt(max(0, 1-w*w))).normalized()
            v[nl] = k
    for q in L:
        m = len(q); K = []; R = []
        if sisip: R.append(V(q, naik-r-sisip))
        for o, n, w in lv: qq = _geser(q, o) if o > 1e-9 else q; vs = V(qq, n); R.append(vs); K.append((vs, qq, w))
        # arah keluar tepi, untuk normal pembulatan
        kel = []
        for i in range(m): a = R[-1][i].co-R[-2][i].co if len(R) > 1 else Vector((0, 0, 0)); n_ = Vector(M.n([q[i]])[0]*[1, -1, 1]); a = -(a-n_*a.dot(n_)); kel.append(a.normalized() if a.length > 1e-9 else a)
        for vs, qq, w in K: beri(vs, qq, w, kel if w < .999 else None)
        atas.append((R[-1], [tuple(p) for p in (_geser(q, lv[-1][0]) if lv[-1][0] > 1e-9 else q)]))
        for a, b in zip(R, R[1:]): F += [bm.faces.new((a[i], a[(i+1) % m], b[(i+1) % m], b[i])) for i in range(m)]
        if belakang: pass
    S = [a[1] for a in atas]; A = np.array(S[0]); lo, hi = A.min(0), A.max(0); gx, gz = np.meshgrid(np.arange(lo[0]+h*.5, hi[0], h), np.arange(lo[1]+h*.5, hi[1], h), indexing='ij'); g = np.c_[gx.ravel(), gz.ravel()]; g = g[_dalam(g, [np.array(q) for q in S])]
    if len(g):
        E = np.vstack([np.array(q) for q in S]); d = np.concatenate([np.sqrt(((c[:, None]-E)**2).sum(2).min(1)) for c in np.array_split(g, max(1, len(g)//1500))]); g = g[d > h*.5]
    if len(baris):                                                                    # deret titik di sepanjang lipatan supaya bentuknya tajam rata
        k = np.vstack([np.array(rapat(b, h*.7, False)) for b in baris]); k = k[_dalam(k, [np.array(q) for q in S])]
        if len(k):
            jr = lambda a, b: np.concatenate([np.sqrt(((c[:, None]-b)**2).sum(2).min(1)) for c in np.array_split(a, max(1, len(a)//1500))]); k = k[jr(k, np.vstack([np.array(q) for q in S])) > .003]; g = g[jr(g, k) > h*.55] if len(k) and len(g) else g; g = np.vstack([g, k])
    ps = [Vector(p) for q in S for p in q]+[Vector(p) for p in g]; E = []; j = 0
    for q in S: m = len(q); E += [(j+i, j+(i+1) % m) for i in range(m)]; j += m
    gv = V(g, naik) if len(g) else []
    if len(g): beri(gv, g)
    vs = [v for a in atas for v in a[0]]+gv; vo, _, fo, ov, *_ = delaunay_2d_cdt(ps, E, [], 0, 1e-9); P = np.array([tuple(v) for v in vo]); fo = np.array([f[:3] for f in fo], int); ok = _dalam(P[fo].mean(1), [np.array(q) for q in S]); T = []
    for f in fo[ok]:
        try: T.append(bm.faces.new([vs[ov[i][0]] for i in f]))
        except (ValueError, IndexError): pass
    tutup_kecil(bm)
    bmesh.ops.join_triangles(bm, faces=T, angle_face_threshold=.7, angle_shape_threshold=.7)
    for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update(); u = sum((f.normal.dot(f.verts[0][nl]) for f in bm.faces))
    if u < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return jadi(nama, bm, mat, cermin=cermin, uv=uv, uvs=(M.a, M.b), parent=parent, lokal=lokal)
def tutup_kecil(bm, m=7):
    """Tutup lubang bersisi sedikit yang tersisa dari triangulasi."""
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=m)
def satu_sisi(o, sx):
    """Sisakan satu sisi saja dari objek bercermin (sx = -1 kiri, 1 kanan)."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x*sx < 0], context='VERTS'); bm.to_mesh(o.data); bm.free(); return o
def jadi(nama, bm, mat, *, cermin=False, uv=None, uvs=(0, 2), parent=None, lokal=None, sudut=40.):
    """bmesh dengan lapisan normal 'nf' -> objek dengan normal kustom (nol = ikut bentuk)."""
    if cermin:
        nl = bm.verts.layers.float_vector.get('nf'); g = bmesh.ops.duplicate(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces)); fb = [x for x in g['geom'] if isinstance(x, bmesh.types.BMFace)]
        for v in g['geom']:
            if isinstance(v, bmesh.types.BMVert):
                v.co.x *= -1
                if nl: k = v[nl].copy(); k.x *= -1; v[nl] = k
        bmesh.ops.reverse_faces(bm, faces=fb)
    if uv:
        ul = bm.loops.layers.uv.new('UVMap')
        for f in bm.faces:
            for l in f.loops: c = (l.vert.co.x, l.vert.co.y, l.vert.co.z); l[ul].uv = (c[uvs[0]]*uv, c[uvs[1]]*uv)
    if lokal is not None: bm.transform(lokal)
    th = math.radians(sudut)
    for e in bm.edges: e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0.) <= th
    for f in bm.faces: f.smooth = True
    me = bpy.data.meshes.new(nama); bm.to_mesh(me); bm.free(); me.materials.append(common.STATE['MATS'][mat]); at = me.attributes.get('nf')
    if at is not None:
        nv = np.empty(len(me.vertices)*3); at.data.foreach_get('vector', nv); nv = nv.reshape(-1, 3); li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li); cn = np.empty(len(me.loops)*3); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3); K = nv[li]
        if lokal is not None: K = K@np.array(lokal.to_3x3().normalized()).T
        kos = np.linalg.norm(K, axis=1) < .5; K[kos] = cn[kos]; me.normals_split_custom_set([tuple(v) for v in K]); me.attributes.remove(me.attributes['nf'])
    ob = bpy.data.objects.new(nama, me); common.STATE['ROOT_COL'].objects.link(ob)
    if parent is not None: ob.parent = parent
    common.STATE['ALL_OBJS'].append(ob); return ob
