"""Roda 265/60 R18, velg hitam enam bilah berputar searah (kincir), cakram depan-belakang. Kontur bilah dan lubang dibaca dari foto samping P7 (jari-jari pelek 120,5 piksel)."""
import math
import bpy, bmesh, numpy as np
from mathutils import Vector, Matrix
from . import common
from .common import B, new_obj, pchip, lathe_uv
from .alat import bulat, putar, _geser, _luas
from .bantu import cor, teks3d
from .dasar import r as _r, rapat
RP = .2430; R_, W_, HB = .3795, .265, .3795; BIB = .1040; KP = RP/120.5
JEJAK = dict(F=.7600, R=.7575)
def hd(r): return np.interp(np.asarray(r)/RP, [0, .14, .34, .62, .88, 1.02], [-.0200, -.0215, -.0215, -.0135, -.0035, 0])
def Xv(a, b, n=0.): return Vector((BIB+float(hd(math.hypot(a, b)))+n, a, b))
def px(s, k=0):
    """Piksel P7 -> bidang velg, diputar k x 60 derajat searah jarum jam (dilihat dari luar)."""
    P = (_r(s)-[1832.5, 888.])*[KP, -KP]; t = -math.radians(60*k); c, z = math.cos(t), math.sin(t); return [(x*c-y*z, x*z+y*c) for x, y in P]
BILAH = '1834.5,868.5 1828,865.5 1818.5,864 1815,846 1809,820 1803,795 1810.5,783 1819,769.4 1835,768.3 1852,769.6 1868,773.2 1886,781.5 1899,789.3 1911,798 1905.5,800.5 1893,792.5 1880,787 1868,783 1856,780.5 1847,787.5 1833,804.5 1818,823 1821.5,840 1826,857.5 1835,862.5'
LUBANG = '1857,783 1879,790.5 1899,800.5 1897.5,808 1888,821 1879,832 1867,840.5 1857,843.5 1838,841.5 1835,832 1834.5,819 1839,806 1847,793.5'
SELA = '1909,801 1923,800.5 1932,814.5 1903,813'
def _lk(r, n=120): return [(r*math.sin(t), r*math.cos(t)) for t in np.linspace(0, math.tau, n, endpoint=False)]
def _ccw(P): return P if _luas(P) > 0 else P[::-1]
def _cor(nama, luar, lubang, t0, t1, r0, r1, bahan, n=3, X=Xv, sudut=34):
    bm = bmesh.new(); luar = luar if isinstance(luar[0][0], (list, tuple, np.ndarray)) else [luar]
    for L in luar: cor(bm, X, L, lubang, t0, t1, r0, r1, n)
    return new_obj(nama, bm, bahan, sharp_angle=sudut)
def _belah(s): return [tuple(p) for p in rapat(bulat(_ccw(px(s)), .0025, 3), .012)]
def _semua(s, sr=.003, h=.012): return [[tuple(p) for p in rapat(bulat(_ccw(px(s, k)), sr, 3), h)] for k in range(6)]
def velg():
    o = []; a = Vector((1, 0, 0)); mur = [px('1837.8,854.2', k)[0] for k in range(6)]
    o.append(_cor('Velg_Bilah', _semua(BILAH, .0022), [], -.050, 0, 0, .0026, 'Velg_Arang'))
    rg = _semua(LUBANG, .005); lk = lambda c, r, n=28: [(c[0]+r*math.cos(t), c[1]+r*math.sin(t)) for t in np.linspace(0, math.tau, n, endpoint=False)]
    o.append(_cor('Velg_Badan', _lk(.2330, 150), rg+[lk(c, .0150) for c in mur], -.058, -.0165, .002, .0035, 'Velg_Gelap')); o.append(_cor('Velg_Sela', _semua(SELA, .003), [], -.030, -.0085, 0, .0015, 'Velg_Gelap'))
    bm = bmesh.new(); pr = [(RP, -.001), (RP+.0008, -.004), (RP-.002, -.010), (.2290, -.015), (.2275, -.055), (.2080, -.072), (.2080, -.120), (.2280, -.150), (.2300, -.192), (RP, -.200), (RP, -.204), (.2260, -.202), (.2240, -.150), (.2040, -.122), (.2040, -.072), (.2220, -.050), (.2290, -.034), (.2345, -.0085), (.2370, -.0035), (.2390, -.0010)]; lathe_uv(bm, [(r, BIB+x) for r, x in pr], seg=108); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o.append(new_obj('Velg_Tong', bm, 'Velg_Gelap', sharp_angle=35))
    bm = bmesh.new(); putar(bm, Vector((BIB, 0, 0)), a, [(-.066, .090), (-.040, .094), (-.040, .0)], 48, False); o.append(new_obj('Velg_Dudukan', bm, 'Velg_Gelap', sharp_angle=35))
    bm = bmesh.new(); hm = BIB+float(hd(.0699))
    for y, z in mur:
        q = Vector((hm-.043, y, z)); putar(bm, q, a, [(0, .0118), (.0050, .0135), (.0070, .0135), (.0070, .0116), (.0240, .0114), (.0262, .0100)], 6, False); putar(bm, q, a, [(.0252, .0100), (.0300, .0098), (.0345, .0072), (.0360, .0003)], 20)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o.append(new_obj('Velg_Mur', bm, 'Krom_Satin', sharp_angle=28))
    hb = BIB-.0165; bm = bmesh.new(); putar(bm, Vector((hb, 0, 0)), a, [(-.030, .0350), (-.0035, .0345), (-.0010, .0325), (-.0010, .0312), (-.0022, .0306)], 56, False); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o.append(new_obj('Velg_Tutup_Cincin', bm, 'Velg_Gelap', sharp_angle=30)); bm = bmesh.new(); putar(bm, Vector((hb, 0, 0)), a, [(-.0026, .0308), (.0002, .0296), (.0016, .0200), (.0020, .0003)], 56); o.append(new_obj('Velg_Tutup', bm, 'Velg_Abu', sharp_angle=30))
    s = .0146; E = []
    for k in range(3): f = math.radians(120*k); p = lambda r, d: (r*math.sin(f+math.radians(d)), r*math.cos(f+math.radians(d))); E.append(_ccw([p(.0008, 0), p(s, 30), p(s*math.sqrt(3), 0), p(s, -30)]))
    o.append(_cor('Velg_Lambang', E, [], -.0010, .0030, 0, .0005, 'Krom', 2, lambda x, y, n=0.: Vector((hb+n, x, y))))
    g = math.radians(30); q = Vector((BIB-.030, .2200*math.sin(g), .2200*math.cos(g))); bm = bmesh.new(); putar(bm, q, Vector((1, -.6*math.sin(g), -.6*math.cos(g))), [(0, .0045), (.018, .0042), (.018, .0055), (.031, .0052), (.033, .003)], 14); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o.append(new_obj('Velg_Pentil', bm, 'Karet', sharp_angle=35)); return o
def ban():
    """Ban SUV: empat alur memanjang, blok bahu bersekat miring yang turun ke dinding samping, huruf timbul."""
    bm = bmesh.new(); hw, R = W_/2, R_; pr = [(.2260, hw-.0300), (.2380, hw-.0225), (.2450, hw-.0150), (.2570, hw-.0060), (.2620, hw-.0040), (.2640, hw-.0045), (.2850, hw+.0002), (.3080, hw+.0010), (.3260, hw-.0015), (.3300, hw-.0010), (.3320, hw-.0030), (R-.030, hw-.0070)]
    lathe_uv(bm, pr, seg=132); lathe_uv(bm, [(r, -x) for r, x in pr[::-1]], seg=132); n0 = len(bm.faces); S = 64
    pt = [(R-.030, hw-.0070), (R-.0185, hw-.0110), (R-.0100, hw-.0180), (R-.0050, hw-.0290), (R-.0024, hw-.0440), (R-.0005, hw-.080), (R, 0)]; pt = np.array(pt+[(r, -x) for r, x in pt[::-1][1:]]); xs2 = []
    for c, w in ((.0215, .0042), (.0640, .0058)):
        for s in (1, -1): xs2 += [(s*(c-w), 0), (s*(c-w*.70), 1), (s*(c+w*.70), 1), (s*(c+w), 0)]
    xs2 += [(s*v, 0) for s in (1, -1) for v in (.006, .0300, .0400, .0480, .0550, .0730, .0760, .0860, .0960, .1050, .1120, .1180, .1225, .1255)]; xs2 = sorted(set(xs2), reverse=True); G = []
    for x, d in xs2:
        r0 = np.interp(-x, -pt[:, 1], pt[:, 0]); br = []; ax = abs(x); bahu = np.interp(ax, [.0730, .0760, .1180, .1225, .1255], [0, 1, 1, .8, .25]); rusuk = np.interp(ax, [.0260, .0300, .0480, .0560], [0, .7, .7, 0]); dl = max(bahu, rusuk)
        for i in range(S):
            t0 = (i+(.5 if x < 0 else 0))/S*math.tau+(ax-.09)*(.85 if x > 0 else -.85)*(1 if ax < .1 else .75)
            for u, dd in ((0, 0), (.020, dl), (.115, dl), (.135, 0), (.55, 0), (.565, .55*dl), (.595, .55*dl), (.61, 0)): r = r0-max(d*.0085, dd*.0072*(1 if ax > .07 else .75)); t = t0+u*math.tau/S; br.append(bm.verts.new((x, math.sin(t)*r, math.cos(t)*r)))
        G.append(br)
    N = len(G[0])
    for a, b in zip(G, G[1:]):
        for i in range(N): bm.faces.new((a[i], b[i], b[(i+1) % N], a[(i+1) % N]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)[n0:]); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)[:n0])
    o = [new_obj('Ban', bm, 'Ban', sharp_angle=30)]
    def Xh(rad, sudut, sx=1): return lambda a, b, n: Vector((sx*(np.interp(rad+b, [p[0] for p in pr], [p[1] for p in pr])+n), sx*math.sin(math.radians(sudut)+a/rad)*(rad+b), math.cos(math.radians(sudut)+a/rad)*(rad+b)))
    for nm, s, rad, sd, lb in (('Merek', 'ALL SEASON', .2960, 0, .190), ('Tipe', 'HIGHWAY TERRAIN', .2960, 180, .270), ('Ukuran', '265/60R18  110H', .2720, 90, .125), ('Ukuran2', 'TUBELESS  RADIAL', .2720, 270, .125)): o.append(teks3d('Ban_Huruf_'+nm, s, Xh(rad, sd), lb, 'Ban_Huruf', tebal=.0008, font='C:/Windows/Fonts/ariblk.ttf'))
    return o
def cakram(nm='Cakram', RD=.1600, RT=.0900):
    o = []; bm = bmesh.new(); a = Vector((1, 0, 0)); c = -.004
    for x0, x1 in ((c-.011, c-.004), (c+.004, c+.011)): lathe_uv(bm, [(RT-.004, x0), (RD, x0), (RD, x1), (RT-.004, x1), (RT-.004, x0)], seg=72)
    for k in range(36): t = k/36*math.tau; u = Vector((0, math.sin(t), math.cos(t))); v = Vector((0, math.cos(t), -math.sin(t)))*.002; q = [u*RT-v, u*(RD-.003)-v, u*(RD-.003)+v, u*RT+v]; A = [bm.verts.new(p+a*(c-.0045)) for p in q]; C = [bm.verts.new(p+a*(c+.0045)) for p in q]; [bm.faces.new((A[i], A[(i+1) % 4], C[(i+1) % 4], C[i])) for i in range(4)]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o.append(new_obj(nm, bm, 'Baja', sharp_angle=35)); bm = bmesh.new(); putar(bm, Vector((0, 0, 0)), a, [(c-.004, RT), (c+.012, RT-.002), (.030, .086), (.0360, .082), (.0360, .036), (.052, .034), (.056, .032), (.056, 0)], 48, False); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o.append(new_obj(nm+'_Topi', bm, 'Besi_Gelap', sharp_angle=35)); return o
def kaliper(nm='', k=.0225):
    """Kaliper satu piston mengambang di sisi belakang cakram, diam terhadap roda."""
    P = lambda sx, r, t: Vector((sx, -math.sin(t)*(r+k), math.cos(t)*(r+k))); o = []; c = -.004; bm = bmesh.new(); T = np.linspace(math.radians(58), math.radians(112), 14); L = [(c+.024, .094), (c+.026, .100), (c+.026, .134), (c+.022, .146), (c+.012, .1505), (c-.030, .1505), (c-.052, .146), (c-.060, .136), (c-.060, .100), (c-.054, .092), (c-.0145, .092), (c-.0145, .1425), (c+.0135, .1425), (c+.0135, .094)]; R = [[bm.verts.new(P(x, r-.012*abs(2*i/13-1)**4*(1 if r < .12 else 0), t)) for x, r in L] for i, t in enumerate(T)]; n = len(L)
    for u, v in zip(R, R[1:]): [bm.faces.new((u[i], u[(i+1) % n], v[(i+1) % n], v[i])) for i in range(n)]
    bm.faces.new(R[0]); bm.faces.new(R[-1][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o.append(new_obj('Brake_Caliper'+nm, bm, 'Alumunium', sharp_angle=35)); bm = bmesh.new()
    for t in (54, 116): q = P(c-.030, .124, math.radians(t)); putar(bm, q-Vector((.012, 0, 0)), Vector((1, 0, 0)), [(0, .009), (.004, .009), (.004, .0065), (.045, .0065), (.047, .005)], 12)
    for x in (c-.0125, c+.0125): V = [P(x+d, r, t) for d in (-.005, .005) for r, t in ((.092, 1.12), (.132, 1.08), (.132, 1.88), (.092, 1.84))]; W = [bm.verts.new(p) for p in V]; [bm.faces.new([W[i] for i in q]) for q in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0))]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o.append(new_obj('Brake_Pad'+nm, bm, 'Besi_Gelap', sharp_angle=35)); bm = bmesh.new(); lathe_uv(bm, [(.030, c-.019), (.128+k, c-.017), (.1400+k, c-.017), (.1400+k, c-.015), (.128+k, c-.0155), (.030, c-.0175)], seg=48); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -.02 and abs(v.co.z-.0) < abs(v.co.y)*1.35 and math.hypot(v.co.y, v.co.z) > .1], context='VERTS'); o.append(new_obj('Brake_Tameng'+nm, bm, 'Besi_Gelap', sharp_angle=35)); return o
def _kosong(nama, M, induk=None):
    e = bpy.data.objects.new(nama, None); e.empty_display_size = .08; common.STATE['ROOT_COL'].objects.link(e); e.parent = induk; e.matrix_local = M; return e
def bangun():
    P = velg()+ban(); D, T, K, KB = cakram(), cakram('Cakram_Blk', .1535, .0950), kaliper(), kaliper('_Blk', .0150); asal = {x: x.name for x in P+D+T+K+KB}; pakai = set()
    for sd, sx in (('R', 1), ('L', -1)):
        for p, s in (('F', 0.), ('R', common.WB)):
            M = Matrix.Translation(Vector(B(sx*JEJAK[p], s, HB)))@(Matrix.Identity(4) if sx > 0 else Matrix.Rotation(math.pi, 4, 'Z')); kem = _kosong(f'Kemudi_{p}{sd}' if p == 'F' else f'As_{p}{sd}', M); w = _kosong(f'Wheel_{p}{sd}', Matrix.Identity(4), kem)
            for x, ind in [(x, w) for x in P+(D if p == 'F' else T)]+[(x, kem) for x in (K if p == 'F' else KB)]:
                if x in pakai: y = x.copy(); common.STATE['ROOT_COL'].objects.link(y)
                else: y = x; pakai.add(x)
                y.name = f'{asal[x]}_{p}{sd}'; y.parent = ind; y.matrix_local = Matrix.Identity(4)
                if (sx < 0) == (x in K) and not asal[x].startswith('Ban_Huruf'): y.matrix_local = Matrix.Diagonal((1, -1, 1, 1))      # kaliper depan di belakang poros, kaliper belakang di depan poros
