"""Pernik yang ditempel ke bodi: konsol kunci pintar, kait barang, stiker peringatan, sekrup kantong, logo. Letaknya dari sinar kamera foto."""
import bpy, bmesh, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from . import common, garis as grs
from .common import B, new_obj, add_tube, add_cyl, rounded_rect_2d, catmull, HALF_WB
from .panel import KAM, sinar
from .alat import pelat, bulat, putar, baut, rangka3, lingkar
def ada(*n): return [q for q in n if q in bpy.data.objects]
def kena(j, p, obs): u, w = grs.px((j, [p]))[0]; return sinar(j[0], u, w, ada(*obs))
def normal(P, obs):
    """Normal permukaan terdekat, koordinat dunia."""
    b = None
    for n in ada(*obs):
        o = bpy.data.objects[n]; bv = BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices], [f.vertices for f in o.data.polygons]); q = bv.find_nearest(P)
        if q[0] is not None and (b is None or q[3] < b[1]): b = (q[1], q[3])
    return b[0].normalized()
def bidang(P, ke, obs, putarv=0.):
    """Rangka di permukaan: u kanan pengendara, v atas, n menjauhi permukaan ke arah 'ke'."""
    P = Vector(P); n = normal(P, obs); n = n if n.dot(Vector(ke)) > 0 else -n; v = Vector((0, 0, 1)); v = (v-n*v.dot(n)).normalized(); u = v.cross(n)
    if putarv: from mathutils import Matrix; R = Matrix.Rotation(putarv, 3, n); u, v = R@u, R@v
    return rangka3(P, u, v, n), n
def kotak_uv(bm, V):
    uv = bm.loops.layers.uv.verify(); f = bm.faces.new([bm.verts.new(v) for v in V])
    for l, q in zip(f.loops, ((0,0),(1,0),(1,1),(0,1))): l[uv].uv = q
def tempel(nm, j, q, obs, mat, naik=.0005, n=(24, 7), cermin=True):
    """Stiker mengikuti permukaan: petak foto q = kiri-atas, kanan-atas, kanan-bawah, kiri-bawah."""
    a, b, c, d = map(np.array, q); bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); G = {}
    for i in range(n[0]):
        for k in range(n[1]):
            s, t = i/(n[0]-1), k/(n[1]-1); p = kena(j, (a*(1-s)+b*s)*(1-t)+(d*(1-s)+c*s)*t, obs)
            if p is not None: G[i, k] = Vector(p) if not isinstance(p, Vector) else p
    cam = np.array(KAM[j[0]]['pos']); ke = Vector((cam[0], HALF_WB-cam[1], cam[2])); P0 = B(*G[n[0]//2, n[1]//2]); nn = normal(P0, obs); nn = nn if nn.dot(ke-P0) > 0 else -nn
    if len(G) < n[0]*n[1]: print('  stiker', nm, 'meleset', n[0]*n[1]-len(G))
    for sx in ((1, -1) if cermin else (1,)):
        m = Vector((sx, 1, 1)); V = {k: bm.verts.new((B(*p)+nn*naik)*m) for k, p in G.items()}
        for i in range(n[0]-1):
            for k in range(n[1]-1):
                L = [(i, k+1), (i+1, k+1), (i+1, k), (i, k)]
                if all(q in V for q in L):
                    L = L if sx > 0 else L[::-1]; f = bm.faces.new([V[q] for q in L])
                    for l, (x, y) in zip(f.loops, L): l[uv].uv = (x/(n[0]-1) if sx > 0 else 1-x/(n[0]-1), 1-y/(n[1]-1))
    new_obj(nm, bm, mat, sharp_angle=180, weighted=False)
def bangun():
    if ada('Konsol_Pelat'): konsol(); kait()
    if ada('Tameng_Sisi'):
        tempel('Logo_Honda_Sisi', 'D1', [(384,722),(508,771),(504,796),(378,746)], ['Tameng_Sisi'], 'Teks_Honda_Putih'); papan_nama()
    if ada('Bodi_Samping'): tempel('Logo_BeAT', 'D2', [(295,213),(412,331),(397,352),(282,228)], ['Bodi_Samping'], 'Emblem_BeAT')
def papan_nama():
    o = bpy.data.objects['Pelat_Nama']; P = [o.matrix_world@v.co for v in o.data.vertices]; c = sum(P, Vector())/len(P); F, n = bidang(c, (0, .6, 1), ['Pelat_Nama']); w = max(abs(p.x) for p in P)*.92; h = w*550/1880; F = rangka3(c+n*(max((p-c).dot(n) for p in P)+.0004), Vector((-1, 0, 0)), n.cross(Vector((-1, 0, 0))), n)
    bm = bmesh.new(); kotak_uv(bm, [F(-w, -h), F(w, -h), F(w, h), F(-w, h)]); new_obj('Pelat_Nama_Honda', bm, 'Pelat_Honda', sharp_angle=180, weighted=False)
def konsol():
    """Konsol kunci pintar. Bentuk dari foto resmi AHM (lurus dari depan), 0,188 mm per piksel (tinggi panel 57 mm, dari foto samping), pusat kenop = (0,0)."""
    k = .000188; m = lambda x, y: ((x-240)*k, (213-y)*k); q = lambda L: [m(*p) for p in L]; kp = ['Konsol_Pelat']
    p = kena('S8', (711,294), kp); F0, n = bidang(B(*p), (.4, -1, .3), kp, 0.); c = m(313, 246); F = lambda a, b, h=0.: F0(a-c[0], b-c[1], h+.0004)
    def ob(nm, mat, L, lb=(), a=0., b=.001, ch=.0003, sh=36): bm = bmesh.new(); pelat(bm, F, L, lb, a, b, ch); return new_obj(nm, bm, mat, sharp_angle=sh)
    lu = lambda d, r=.0055: bulat(q([(131-d,337),(205-d*.4,398+d),(494+d,398+d),(494+d,94-d),(205-d*.4,94-d),(131-d,131)]), [.004, .006, r, r, .006, .004], 7)
    ob('Kunci_Celah', 'Gelap', lu(4), (), -.004, .0006); rc = bulat(q([(384,388),(486,388),(486,106),(384,106)]), .0022, 6); ob('Kunci_Badan', 'Plastik', lu(0), [rc], -.003, .0022, .0006)
    kc = bulat(q([(137,334),(207,386),(340,386),(340,104),(207,104),(137,136)]), [.003, .005, .0012, .0012, .005, .003], 6); lb = lingkar(0, 0, 82*k, 56); ob('Kunci_Kaca', 'Hitam_Kilap', kc, [lb], .0018, .0027, .0002)
    bm = bmesh.new(); W, H0, H1 = .024*.8174, -.030*.8174, .024*.8174; kotak_uv(bm, [F(-W, H0, .0029), F(W, H0, .0029), F(W, H1, .0029), F(-W, H1, .0029)]); new_obj('Kunci_Tanda', bm, 'Kunci_Muka', sharp_angle=180, weighted=False)
    # kenop bulat dengan sayap pegangan
    bm = bmesh.new(); N = F(0, 0, 1)-F(0, 0, 0); r = 78*k; putar(bm, F(0, 0, -.002), N, [(0, r), (.0055, r), (.0066, r-.0008), (.0070, r-.0024), (.0048, r-.0042), (.0040, .002)], 64); pelat(bm, F, bulat(q([(202,142),(278,142),(271,213),(276,286),(204,286),(209,213)]), .0024, 6), (), .002, .0135, .0020); new_obj('Kunci_Kenop', bm, 'Satin_Hitam', sharp_angle=40)
    ob('Kunci_Kenop_Celah', 'Gelap', bulat(q([(235,275),(246,275),(246,226),(235,226)]), .0010, 4), (), .0125, .0138, .0001)
    # bilah tegak, ceruk, tombol jungkit SEAT
    ob('Kunci_Bilah', 'Plastik', bulat(q([(352,350),(378,350),(378,322),(371,312),(371,176),(378,166),(378,141),(352,141)]), .0012, 4), (), .001, .0058, .0010); ob('Kunci_Ceruk', 'Gelap', rc, (), -.0045, -.0030)
    bm = bmesh.new(); L = [m(430, y)[1] for y in np.linspace(372, 122, 26)]; a, b = m(388, 0)[0], m(473, 0)[0]; R = []
    for i, y in enumerate(L): t = i/25*2-1; h = .0046+.0020*t*t-.0065*max(0, abs(t)-.88)/.12; R.append([bm.verts.new(F(x, y, z)) for x, z in ((a, -.004), (a, h-.0010), (a+.0010, h), (b-.0010, h), (b, h-.0010), (b, -.004))])
    for u, w in zip(R, R[1:]):
        for i in range(5): bm.faces.new((u[i], u[i+1], w[i+1], w[i]))
    bm.faces.new(R[0]); bm.faces.new(R[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); new_obj('Kunci_Jungkit', bm, 'Satin_Hitam', sharp_angle=36)
    ob('Kunci_Jungkit_Muka', 'Plastik', bulat(q([(400,322),(462,322),(462,172),(400,172)]), .0018, 5), (), .002, .0056, .0005); bm = bmesh.new(); a, b = m(403, 310), m(459, 286); kotak_uv(bm, [F(a[0], a[1], .0058), F(b[0], a[1], .0058), F(b[0], b[1], .0058), F(a[0], b[1], .0058)]); new_obj('Kunci_Seat', bm, 'Teks_Seat', sharp_angle=180, weighted=False)
    bt = bmesh.new()
    p = kena('I1', (376,128), ['Konsol_Kanan'])      # foto dicerminkan: letak kiri = cermin letak kanan
    for sx, nm in ((1, 'Konsol_Kanan'), (-1, 'Kantong_Kiri')):
        if p is not None and ada(nm): F2, n2 = bidang(B(p[0]*sx, p[1], p[2]), (-sx*.3, -1, .4), [nm]); baut(bt, F2(0, 0, .0004), n2, .0052, .0024, 'plus')
    new_obj('Baut_Kantong', bt, 'Baut_Seng', sharp_angle=30)
def kait():
    """Kait barang lipat di atas pelat bertekstur; siluet dari foto S8, lebar dari foto I1."""
    obs = ['Dek_Tengah', 'Laci_Muka', 'Bibir_Kantong', 'Dek_Tulang']; S = lambda x, y: grs_S(x, y)
    a, b = S(626, 474), S(592, 600); c = S(603, 492); d = S(590, 520); bl = S(590, 585); bm = bmesh.new(); W = .021
    pf = [a, c, d, bl, b, S(640, 610), S(655, 560)]; V = [[bm.verts.new(B(x*(1.0 if i not in (0, 4) else .86), p[1], p[2])) for i, p in enumerate(pf)] for x in (-W, W)]; n = len(pf)
    for i in range(n): bm.faces.new((V[0][i], V[0][(i+1) % n], V[1][(i+1) % n], V[1][i]))
    bm.faces.new(V[0]); bm.faces.new(V[1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); new_obj('Kait_Alas', bm, 'Plastik_Tekstur', bevel=.0012, sharp_angle=30)
    P = [S(604, 560), S(585, 556), S(566, 535), S(553, 510), S(546, 480), S(541, 455), S(538, 445)]; bm = bmesh.new(); C = catmull([B(0, p[1], p[2]) for p in P], 7); m = len(C); add_tube(bm, C, rounded_rect_2d(.0056, .026, .0024, 4), scale_list=[1.0 if t < .3 else 1-.38*(t-.3)/.7 for t in np.linspace(0, 1, m)], up_hint=Vector((1, 0, 0)))
    p1, p2 = S(598, 520), S(600, 578)
    for sx in (1, -1): pelat(bm, rangka3(B(sx*.0118, *S(585, 548)[1:]), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((sx, 0, 0))), bulat([(-.012,-.013),(.004,-.011),(.006,.007),(-.010,.013)], .003, 5), (), -.0006, .0030, .0008)
    add_cyl(bm, B(-.0165, *S(592, 555)[1:]), B(.0165, *S(592, 555)[1:]), .0030, seg=18); new_obj('Kait_Lipat', bm, 'Satin_Hitam', sharp_angle=40)
    tempel('Stiker_Peringatan', 'I1', [(752,862),(872,820),(905,905),(785,955)], ['Dek_Ceruk'], 'Stiker_Peringatan', n=(9, 9), cermin=False)
def grs_S(x, y):
    from .panel import tri
    return np.array(tri(x=0, S=grs.px(('S8', [(x, y)]))[0]))
