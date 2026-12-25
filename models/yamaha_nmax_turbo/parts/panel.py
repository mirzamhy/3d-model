"""Pembuat panel bodi: kisi kontrol jarang -> SubD yang MELEWATI titik ukur -> celah -> tebal -> bevel.
Koordinat kerja: (x kanan, s ke belakang dari as roda depan, z atas), meter."""
import json, math
from pathlib import Path
import bmesh, bpy, numpy as np
from mathutils import Matrix, Vector
from . import common
from .common import B_pt, HALF_WB

AKAR = Path(__file__).resolve().parent.parent
UKUR = json.loads((AKAR/'ukur'/'hasil.json').read_text())
T = {k: tuple(v) for k, v in UKUR['titik'].items()}
KAM = UKUR['kamera']
_CAS = UKUR['ban']['caster']; _AXD = np.array([0, math.sin(_CAS), math.cos(_CAS)]); _AXP = np.array([0, -UKUR['ban']['trail'], 0.])

def _rodr(r):
    t = np.linalg.norm(r)
    if t < 1e-12: return np.eye(3)
    k = r/t; K = np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]])
    return np.eye(3)+math.sin(t)*K+(1-math.cos(t))*K@K

def tri(x=None, s=None, z=None, h=False, **foto):
    """Titik 3D dari bacaan piksel di satu/lebih foto + patokan sumbu yang diketahui."""
    A, b = [], []
    for v, (u, w) in foto.items():
        cerm = v.endswith('m'); v = v.rstrip('m')   # 'f25m' = bacaan pada pasangan kiri-kanannya
        c = KAM[v]; W, H = c['ukuran']
        if c['cermin']: u = W-u
        R = np.array(c['R']); p = np.array(c['pos']); f = c['f']
        if h:                                   # bawa sinar ke rangka setang lurus
            Q = _rodr(_AXD*c['setang']).T; p = _AXP+Q@(p-_AXP); R = R@Q.T
        cx, cy = c['pp']; d = R.T@np.array([(u-cx)/f, (w-cy)/f, 1.]); d /= np.linalg.norm(d)
        if cerm: d = d*[-1, 1, 1]; p = p*[-1, 1, 1]
        P = np.eye(3)-np.outer(d, d); A.append(P); b.append(P@p)
    for i, val in enumerate((x, s, z)):
        if val is not None:
            e = np.zeros((1, 3)); e[0, i] = 3.; A.append(e); b.append(np.array([3.*val]))
    X, *_ = np.linalg.lstsq(np.vstack(A), np.concatenate(b), rcond=None)
    if x == 0: X[0] = 0.
    return tuple(X)

def proy(X, v, h=False):
    c = KAM[v]; R = np.array(c['R']); p = np.array(c['pos']); X = np.array(X, float)
    if h: X = _AXP+_rodr(_AXD*c['setang'])@(X-_AXP)
    q = R@(X-p); W, H = c['ukuran']; cx, cy = c['pp']; u = cx+c['f']*q[0]/q[2]
    return (W-u if c['cermin'] else u, cy+c['f']*q[1]/q[2])

def sinar(v, u, w, obs, naik=.0, h=False):
    """Titik kerja (x,s,z) tempat sinar piksel foto v mengenai objek obs."""
    from mathutils.bvhtree import BVHTree
    c = KAM[v]; W, H = c['ukuran']; u = W-u if c['cermin'] else u; R = np.array(c['R']); p = np.array(c['pos'])
    d = R.T@np.array([(u-c['pp'][0])/c['f'], (w-c['pp'][1])/c['f'], 1.]); d /= np.linalg.norm(d)
    o3 = Vector((p[0], HALF_WB-p[1], p[2])); d3 = Vector((d[0], -d[1], d[2])); best = None
    for ob in obs:
        ob = bpy.data.objects[ob] if isinstance(ob, str) else ob; mi = ob.matrix_world.inverted()
        bv = BVHTree.FromPolygons([x.co for x in ob.data.vertices], [q.vertices for q in ob.data.polygons])
        lo, n, i, t = bv.ray_cast(mi@o3, (mi.to_3x3()@d3).normalized())
        if lo is not None and (best is None or t < best[1]): best = (ob.matrix_world@lo, t)
    if best is None: raise ValueError(f'sinar {v}{u, w} luput')
    q = best[0]-d3*naik; return (q.x, HALF_WB-q.y, q.z)

def campur(a, b, t=.5, d=(0, 0, 0)):
    return tuple(a[i]*(1-t)+b[i]*t+d[i] for i in range(3))

def geser(a, dx=0, ds=0, dz=0): return (a[0]+dx, a[1]+ds, a[2]+dz)

LEMBUT = .47   # ketajaman sudut panel: <1 = sudut membulat beberapa mm
SUDUT_TAJAM = 26.   # belokan tepi (derajat) yang dianggap sudut panel, bukan lengkung
def _bikin(verts, quads, crease, lunak=()):
    bm = bmesh.new(); cv = bm.verts.layers.float.new('crease_vert'); cl = bm.edges.layers.float.new('crease_edge')
    vs = [bm.verts.new(v) for v in verts]
    for q in quads: bm.faces.new([vs[i] for i in q])
    for k, v in enumerate(vs):
        bs = [e.other_vert(v).co-v.co for e in v.link_edges if e.is_boundary]
        if len(bs) == 2 and k not in lunak and math.degrees(math.pi-bs[0].angle(bs[1], math.pi)) > SUDUT_TAJAM: v[cv] = LEMBUT
    for (i, j), w in crease.items():
        e = bm.edges.get((vs[i], vs[j]))
        if e is None: raise KeyError(f'tepi {i}-{j} tidak ada')
        e[cl] = w
    me = bpy.data.meshes.new('_cage'); bm.to_mesh(me); bm.free(); return me

def panel(nama, titik, quads, lipat=None, mat='Cat', *, simetris=False, tingkat=3, celah=.0012,
          tebal=.0028, bevel=.0009, sudut=34., keluar=None, parent=None, to_local=None, uv=0., cermin=True, lewati=True, lunak=(), tajam=()):
    """titik: dict nama->(x,s,z). quads: list tuple nama. lipat: {(a,b): bobot}. simetris: titik x=0 digabung lintas tengah."""
    nm = list(titik); idx = {n: i for i, n in enumerate(nm)}; V = [np.array(titik[n], float) for n in nm]
    Q = [tuple(idx[n] for n in q) for q in quads]; C = {(idx[a], idx[b]): w for (a, b), w in (lipat or {}).items()}
    if simetris:
        mir = {}
        for i in range(len(nm)):
            if abs(V[i][0]) < 1e-5: mir[i] = i
            else: mir[i] = len(V); V.append(V[i]*np.array([-1, 1, 1]))
        Q2 = [tuple(mir[i] for i in reversed(q)) for q in Q]
        lihat = {frozenset(q) for q in Q}; Q += [q for q in Q2 if frozenset(q) not in lihat]
        C.update({(mir[a], mir[b]): w for (a, b), w in list(C.items())})
    lk = {idx[a] for a in lunak}; tj = {idx[a] for a in tajam}
    if simetris: lk |= {mir[i] for i in lk}; tj |= {mir[i] for i in tj}
    V = np.array(V); B = np.stack([V[:, 0], HALF_WB-V[:, 1], V[:, 2]], 1); ctl = B.copy(); n = len(B)
    ob = bpy.data.objects.new(nama, _bikin(ctl, Q, C, lk)); common.STATE['ROOT_COL'].objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    def ev(level):
        ob.data = _bikin(ctl, Q, C, lk); a = ob.data.attributes['crease_vert'].data
        for i in tj: a[i].value = .62
        m = ob.modifiers.new('S', 'SUBSURF'); m.levels = m.render_levels = level
        m.boundary_smooth = 'ALL'; m.use_limit_surface = False
        dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); return me
    if lewati:
        for _ in range(7):
            me = ev(tingkat); a = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', a); a = a.reshape(-1, 3)[:n]
            bpy.data.meshes.remove(me); ctl += (B-a)*.9
    me = ev(tingkat); me.name = nama
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update()
    if keluar is None: keluar = (1, 0, 0) if not simetris else (0, 1, .4)
    if sum((f.normal*f.calc_area() for f in bm.faces), Vector()).dot(Vector(keluar)) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.normal_update()
    _susut(bm, celah)
    ob.data = me; bm.to_mesh(me); bm.free()
    if to_local is not None: me.transform(to_local)
    return _akhiri(ob, mat, cermin and not simetris, tebal, bevel, sudut, uv, parent)

def kulit(titik, daerah, lipat=None, *, simetris=True, tingkat=3, celah=.0011, tebal=.0028, bevel=.0008, sudut=34., keluar=(0, .6, 1), parent=None, to_local=None, tajam=()):
    """daerah: {nama: (bahan|None, [quad...])}. Satu permukaan SubD dibagi per daerah; None = jendela kosong."""
    nm = list(titik); idx = {n: i for i, n in enumerate(nm)}; V = [np.array(titik[n], float) for n in nm]; Q = []; Z = []
    for z, (mt, qs) in enumerate(daerah.values()):
        for q in qs: Q.append(tuple(idx[n] for n in q)); Z.append(z)
    C = {(idx[a], idx[b]): w for (a, b), w in (lipat or {}).items()}; tj = {idx[a] for a in tajam}
    if simetris:
        mir = {}
        for i in range(len(nm)):
            if abs(V[i][0]) < 1e-5: mir[i] = i
            else: mir[i] = len(V); V.append(V[i]*np.array([-1, 1, 1]))
        lihat = {frozenset(q) for q in Q}
        for q, z in list(zip(Q, Z)):
            r = tuple(mir[i] for i in reversed(q))
            if frozenset(r) not in lihat: Q.append(r); Z.append(z)
        C.update({(mir[a], mir[b]): w for (a, b), w in list(C.items())}); tj |= {mir[i] for i in tj}
    V = np.array(V); B = np.stack([V[:, 0], HALF_WB-V[:, 1], V[:, 2]], 1); ctl = B.copy(); n = len(B)
    ob = bpy.data.objects.new('_kulit', bpy.data.meshes.new('_k')); common.STATE['ROOT_COL'].objects.link(ob)
    def ev(level):
        me = _bikin(ctl, Q, C); me.polygons.foreach_set('material_index', Z)
        a = me.attributes['crease_vert'].data
        for i in tj: a[i].value = .62
        ob.data = me; m = ob.modifiers.new('S', 'SUBSURF'); m.levels = level; m.boundary_smooth = 'ALL'; m.use_limit_surface = False
        for _ in range(len(daerah)-len(me.materials)): me.materials.append(None)
        dg = bpy.context.evaluated_depsgraph_get(); r = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); return r
    for _ in range(7):
        me = ev(tingkat); a = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', a); ctl += (B-a.reshape(-1, 3)[:n])*.9; bpy.data.meshes.remove(me)
    me = ev(tingkat); bpy.data.objects.remove(ob); hasil = {}
    for z, (nama, (mt, _)) in enumerate(daerah.items()):
        if mt is None: continue
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update()
        if sum((f.normal*f.calc_area() for f in bm.faces), Vector()).dot(Vector(keluar)) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != z], context='FACES'); bm.normal_update()
        for f in bm.faces: f.material_index = 0
        _susut(bm, celah); m2 = bpy.data.meshes.new(nama); bm.to_mesh(m2); bm.free()
        if to_local is not None: m2.transform(to_local)
        o = bpy.data.objects.new(nama, m2); common.STATE['ROOT_COL'].objects.link(o)
        hasil[nama] = _akhiri(o, mt, False, tebal, bevel, sudut, 0., parent)
    return hasil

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

def kamera_blender(v):
    """Matriks kamera foto di dunia nyata (foto yang dibaca tercermin dikembalikan ke sisi kiri sebenarnya)."""
    c = KAM[v]; C = np.diag([-1., 1, 1]) if c['cermin'] else np.eye(3); R = C@np.array(c['R'])@C; M = np.diag([1, -1, 1.]); r, d, f = R@M
    p = C@np.array(c['pos']); m = Matrix.Identity(4); W, H = c['ukuran']; px, py = c['pp']
    for i in range(3): m[i][0], m[i][1], m[i][2] = r[i], -d[i], -f[i]
    m[0][3], m[1][3], m[2][3] = p[0], HALF_WB-p[1], p[2]
    return m, c['f'], c['ukuran'], ((W-px) if c['cermin'] else px, py), False

def setang_blender(v):
    M = np.diag([1, -1, 1.]); Q = M@_rodr(_AXD*KAM[v]['setang']*(-1 if KAM[v]['cermin'] else 1))@M; p = np.array([0, HALF_WB+UKUR['ban']['trail'], 0.]); t = p-Q@p
    m = Matrix.Identity(4)
    for i in range(3):
        for j in range(3): m[i][j] = Q[i, j]
        m[i][3] = t[i]
    return m

def _sinar_foto(v, uv, h=False):
    c = KAM[v[0]]; W, H = c['ukuran']; R = np.array(c['R']); p = np.array(c['pos']); uv = np.array(uv, float); u = W-uv[:, 0] if c['cermin'] else uv[:, 0]
    if h: Q = _rodr(_AXD*c['setang']).T; p = _AXP+Q@(p-_AXP); R = R@Q.T
    d = np.stack([(u-c['pp'][0])/c['f'], (uv[:, 1]-c['pp'][1])/c['f'], np.ones(len(u))], 1)@R; d /= np.linalg.norm(d, axis=1)[:, None]
    if v.endswith('m'): d = d*[-1, 1, 1]; p = p*[-1, 1, 1]
    return p, d
def halusi(P, n):
    """Lengkung catmull lewat titik, n contoh berjarak sama."""
    q = np.array([tuple(a) for a in common.catmull([tuple(p)+(0,)*(3-len(p)) for p in P], 24)])[:, :len(P[0])]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; t = np.linspace(0, L[-1], n)
    return np.stack([np.interp(t, L, q[:, k]) for k in range(q.shape[1])], 1)
def kurva(n=9, h=False, ujung=True, lapor=None, **foto):
    """Lengkung 3D dari garis yang SAMA di dua foto: tiap contoh di foto pertama dicocokkan ke foto kedua lewat sinar terdekat (epipolar), urutan dijaga."""
    (va, A), (vb, Bb) = foto.items(); a = halusi(A, n); b = halusi(Bb, 500); pa, da = _sinar_foto(va, a, h); pb, db = _sinar_foto(vb, b, h); w = pb-pa
    n_ = np.cross(da[:, None], db[None]); L = np.linalg.norm(n_, axis=2); D = np.abs((n_*w).sum(2))/np.maximum(L, 1e-9)*1000       # jarak antar sinar (mm)
    f = np.linspace(0, 1, n)[:, None]-np.linspace(0, 1, 500)[None]; C = D**2+(f*6)**2
    if ujung: C[0, 1:] += 1e6; C[-1, :-1] += 1e6
    S = C.copy(); J = np.zeros(C.shape, int)
    for i in range(1, n):
        m = np.minimum.accumulate(S[i-1]); j = np.where(S[i-1] <= m, np.arange(500), 0); J[i] = np.maximum.accumulate(j); S[i] += m
    k = [int(S[-1].argmin())]
    for i in range(n-1, 0, -1): k.append(J[i][k[-1]])
    k = k[::-1]; out = []
    for i, j in enumerate(k):
        M = [np.eye(3)-np.outer(d, d) for d in (da[i], db[j])]; out.append(np.linalg.solve(M[0]+M[1], M[0]@pa+M[1]@pb))
    if lapor: print('kurva', lapor, 'selisih sinar maks %.1f mm'%max(D[i, j] for i, j in enumerate(k)))
    return np.array(out)
def di(k, t):
    """Titik pada lengkung 3D di pecahan t."""
    k = np.asarray(k); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(k, axis=0), axis=1))]; L /= L[-1]; return tuple(float(np.interp(t, L, k[:, i])) for i in range(3))
