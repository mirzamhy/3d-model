"""Roda 225/50 R18 velg RS e:HEV: lima pasang jari-jari U dengan sirip miring di luarnya, lima baut PCD 114,3, cakram empat roda. Kontur dari foto resmi yang diluruskan (rata-rata lima putaran)."""
import math
import bpy, bmesh, numpy as np
from mathutils import Vector, Matrix
from . import common
from .common import B, new_obj, pchip, lathe_uv
from .alat import bulat, putar, _geser, _luas
from .bantu import cor, teks3d
from .dasar import r as _r, rapat
RP = .2400; R_, W_, HB = .3345, common.W_BAN, .3345;   # jari-jari saat menapak (nominal 341 mm)
BIB = .0980
JEJAK = dict(F=.7675, R=.7700)   # jejak 1535 / 1540 mm
def hd(r): return np.interp(np.asarray(r)/RP, [0, .20, .36, .62, .88, 1.02], [-.0220, -.0215, -.0195, -.0110, -.0025, 0])
def Xv(a, b, n=0.): return Vector((BIB+float(hd(math.hypot(a, b)))+n, a, b))
def px(s, k=0, naik=0.):
    """Piksel foto velg yang diluruskan (1200 px, pusat 600, jari-jari pelek 571) -> bidang velg, diputar k x 72 derajat."""
    q = (_r(s) if isinstance(s, str) else np.array(s, float)-0.); q = (q-[600., 600.])/571.*[RP, -RP]; t = -math.radians(72*k); c, z = math.cos(t), math.sin(t); return [(x*c-y*z, x*z+y*c) for x, y in q]
RUSUK_KI = '466,30 508,28 505,90 507,190 520,320 545,390 572,440 598,492 578,524 548,512 530,440 502,350 480,210 472,110'
RUSUK_KA = '648,28 692,32 692,110 690,210 685,325 668,400 648,470 640,515 616,520 604,492 622,440 640,370 648,300 652,190 650,90'
SIRIP_KI = '474,40 440,62 402,100 365,150 400,240 440,320 482,402 512,430 520,400 496,335 476,210 470,110'
SIRIP_KA = '688,40 722,60 765,88 800,122 775,200 742,290 705,385 672,425 662,405 682,325 688,210 690,110'
AMBANG_ = '503,36 652,36 650,92 600,97 508,92'
_XK = (np.array([30, 110, 210, 350, 440, 520.]), np.array([466, 472, 480, 502, 530, 548.])); _XA = (np.array([30, 110, 210, 325, 400, 515.]), np.array([692, 692, 690, 685, 668, 640.]))
def _turun(a, b):
    """Sirip miring: makin jauh dari rusuk makin dalam."""
    k = round(math.atan2(a, b)/math.radians(72)); t = math.radians(72*k); c, z = math.cos(t), math.sin(t); x, y = a*c-b*z, a*z+b*c; u, v = 600+x/RP*571, 600-y/RP*571; d = np.interp(v, *_XK)-u if u < 588 else u-np.interp(v, *_XA); return .0030+.0190*min(1, max(0, d)/105)
def Xs(a, b, n=0.): return Xv(a, b, n-_turun(a, b))
def _lk(r, n=120): return [(r*math.sin(t), r*math.cos(t)) for t in np.linspace(0, math.tau, n, endpoint=False)]
def _ccw(P): return P if _luas(P) > 0 else P[::-1]
def _cor(nama, luar, lubang, t0, t1, r0, r1, bahan, n=3, X=Xv, sudut=34):
    bm = bmesh.new(); luar = luar if isinstance(luar[0][0], (list, tuple, np.ndarray)) else [luar]
    for L in luar: cor(bm, X, L, lubang, t0, t1, r0, r1, n)
    return new_obj(nama, bm, bahan, sharp_angle=sudut)
def _jepit(P): return [tuple(np.array(p)*min(1, (RP-.0035)/max(1e-6, math.hypot(*p)))) for p in P]
def _semua(s, sr=.003, h=.010, d=0.): return [[tuple(p) for p in rapat(bulat(_geser(_ccw(_jepit(px(s, k))), d) if d else _ccw(_jepit(px(s, k))), sr, 3), h)] for k in range(5)]
H_O = '530.5,427.5 552,428.5 565,432 571.5,440 572,456 567,477 561,488 552,493 530.5,494'; H_I = '530.5,467.5 538,466 543,460 548.5,433.5 557,434 555,452 550.5,490 541,490 539.5,482 536,478 530.5,477'
def logo(nama, X, tinggi, bahan='Krom', t=.0022):
    """Lambang H bercincin di bidang X(a, b, n), tinggi meter."""
    k = tinggi/66.5; f = lambda s: (lambda q: q+[(-a, b) for a, b in q[::-1] if a > 1e-6])([((u-530.5)*k*.98, (460.8-v)*k) for u, v in _r(s)]); O = _ccw(bulat(f(H_O), tinggi*.08, 4)); H = _ccw(f(H_I)); return [_cor(nama+'_Cincin', O, [_geser(O, tinggi*.062)], -t, t, 0, t*.45, bahan, 2, X), _cor(nama+'_H', H, [], -t, t*1.1, 0, t*.4, bahan, 2, X)]
def velg():
    o = []; a = Vector((1, 0, 0)); mur = [(.05715*math.sin(t), .05715*math.cos(t)) for t in (math.radians(36+72*k) for k in range(5))]
    lk = lambda c, r, n=28: [(c[0]+r*math.cos(t), c[1]+r*math.sin(t)) for t in np.linspace(0, math.tau, n, endpoint=False)]
    for nm, t, X, th in (('Rusuk_Kiri', RUSUK_KI, Xv, -.0060), ('Rusuk_Kanan', RUSUK_KA, Xv, -.0060), ('Sirip_Kiri', SIRIP_KI, Xs, -.0040), ('Sirip_Kanan', SIRIP_KA, Xs, -.0040)):
        r_ = .0028 if nm[0] == 'R' else .0012; o.append(_cor('Velg_'+nm, _semua(t, .0020), [], th, 0, 0, r_, 'Velg_Krom_Gelap', X=X)); o.append(_cor('Velg_Badan_'+nm, _semua(t, .0022, d=-.0005), [], -.046 if nm[0] == 'R' else -.034, th+.0006, 0, 0, 'Velg_Krom_Gelap' if nm[0] == 'R' else 'Velg_Hitam', X=X))
    o.append(_cor('Velg_Ambang', _semua(AMBANG_, .003), [], -.030, -.0140, 0, .003, 'Velg_Krom_Gelap'))
    o.append(_cor('Velg_Naf', _lk(.0790, 110), [lk(c, .0165) for c in mur], -.044, -.0090, .002, .0045, 'Velg_Krom_Gelap'))
    d = RP-.2065; bm = bmesh.new(); pr = [(RP, -.001), (RP+.0008, -.004), (RP-.002, -.010), (.1945+d, -.015), (.1930+d, -.046), (.1740+d, -.064), (.1740+d, -.106), (.1930+d, -.137), (.1945+d, -.180), (RP, -.189), (RP, -.194), (.1910+d, -.191), (.1890+d, -.137), (.1700+d, -.108), (.1700+d, -.064), (.1870+d, -.044), (.1935+d, -.026), (.1985+d, -.0085), (.2005+d, -.0035), (RP, -.001)]
    lathe_uv(bm, [(r, BIB+x) for r, x in pr], seg=120); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o.append(new_obj('Velg_Pelek', bm, 'Velg_Krom_Gelap', sharp_angle=40))
    bm = bmesh.new(); putar(bm, Vector((BIB, 0, 0)), a, [(-.066, .076), (-.040, .078), (-.040, .0)], 48, False); o.append(new_obj('Velg_Dudukan', bm, 'Velg_Hitam', sharp_angle=35)); bm = bmesh.new(); hm = BIB+float(hd(.057))
    for y, z in mur:
        q = Vector((hm-.040, y, z)); putar(bm, q, a, [(0, .0108), (.0040, .0126), (.0060, .0126), (.0060, .0104), (.0250, .0102), (.0270, .0090)], 6, False); putar(bm, q, a, [(.0260, .0090), (.0305, .0088), (.0345, .0064), (.0360, .0003)], 20)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o.append(new_obj('Velg_Mur', bm, 'Krom_Satin', sharp_angle=28)); hb = BIB+float(hd(0)); bm = bmesh.new(); putar(bm, Vector((hb, 0, 0)), a, [(-.030, .0320), (-.0030, .0318), (.0004, .0300), (.0020, .0250), (.0026, .0003)], 56); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o.append(new_obj('Velg_Tutup', bm, 'Velg_Krom_Gelap', sharp_angle=35))
    o += logo('Velg_Lambang', lambda x, y, n=0.: Vector((hb+.0030+n, x, y)), .0440, t=.0016)
    g = math.radians(180); q = Vector((BIB-.036, (RP-.0160)*math.sin(g), (RP-.0160)*math.cos(g))); bm = bmesh.new(); putar(bm, q, Vector((1, -.6*math.sin(g), -.6*math.cos(g))), [(0, .0045), (.022, .0042), (.022, .0055), (.033, .0052), (.035, .003)], 14); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o.append(new_obj('Velg_Pentil', bm, 'Karet', sharp_angle=40)); return o
def ban():
    """Ban 225/50 R18: pola dibentuk di ukuran acuan lalu tiap titik dipetakan ke ukuran ban ini."""
    bm = bmesh.new(); hw, R = .1325, .3795; pr = [(.2260, hw-.0300), (.2380, hw-.0225), (.2450, hw-.0150), (.2570, hw-.0060), (.2620, hw-.0040), (.2640, hw-.0045), (.2850, hw+.0002), (.3080, hw+.0010), (.3260, hw-.0015), (.3300, hw-.0010), (.3320, hw-.0030), (R-.030, hw-.0070)]
    lathe_uv(bm, pr, seg=132); lathe_uv(bm, [(r, -x) for r, x in pr[::-1]], seg=132); n0 = len(bm.faces); S = 64
    pt = [(R-.030, hw-.0070), (R-.0185, hw-.0110), (R-.0100, hw-.0180), (R-.0050, hw-.0290), (R-.0024, hw-.0440), (R-.0005, hw-.080), (R, 0)]; pt = np.array(pt+[(r, -x) for r, x in pt[::-1][1:]]); xs2 = []
    for c, w in ((.0215, .0042), (.0640, .0058)):
        for s in (1, -1): xs2 += [(s*(c-w), 0), (s*(c-w*.70), 1), (s*(c+w*.70), 1), (s*(c+w), 0)]
    xs2 += [(s*v, 0) for s in (1, -1) for v in (.006, .0300, .0400, .0480, .0550, .0730, .0760, .0860, .0960, .1050, .1120, .1180, .1225, .1255)]; xs2 = sorted(set(xs2), reverse=True); G = []
    for x, d in xs2:
        r0 = np.interp(-x, -pt[:, 1], pt[:, 0]); br = []; ax = abs(x); bahu = np.interp(ax, [.0730, .0760, .1180, .1225, .1255], [0, 1, 1, .8, .25]); rusuk = np.interp(ax, [.0260, .0300, .0480, .0560], [0, .7, .7, 0]); dl = max(bahu, rusuk)
        for i in range(S):
            t0 = (i+(.5 if x < 0 else 0))/S*math.tau+(ax-.09)*(.85 if x > 0 else -.85)*(1 if ax < .1 else .75)
            for u, dd in ((0, 0), (.020, dl), (.115, dl), (.135, 0), (.55, 0), (.565, .55*dl), (.595, .55*dl), (.61, 0)): r = r0-max(d*.0078, dd*.0040*(1 if ax > .07 else .75)); t = t0+u*math.tau/S; br.append(bm.verts.new((x, math.sin(t)*r, math.cos(t)*r)))
        G.append(br)
    N = len(G[0])
    for a, b in zip(G, G[1:]):
        for i in range(N): bm.faces.new((a[i], b[i], b[(i+1) % N], a[(i+1) % N]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)[n0:]); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)[:n0])
    fr = lambda r: np.interp(r, [.2260, .2430, .3795], [RP-.0150, RP, R_]); kx = W_/2/.1330
    for v in bm.verts:
        r = math.hypot(v.co.y, v.co.z); f = float(fr(r))/r; v.co = (v.co.x*kx, v.co.y*f, v.co.z*f)
    pr = [(float(fr(r)), x*kx) for r, x in pr]; o = [new_obj('Ban', bm, 'Ban', sharp_angle=30)]
    def Xh(rad, sudut, sx=1): return lambda a, b, n: Vector((sx*(np.interp(rad+b, [p[0] for p in pr], [p[1] for p in pr])+n), sx*math.sin(math.radians(sudut)+a/rad)*(rad+b), math.cos(math.radians(sudut)+a/rad)*(rad+b)))
    for nm, s, rad, sd, lb in (('Merek', 'ECO TOURING', .2440, 0, .155), ('Tipe', 'STEEL RADIAL', .2440, 180, .150), ('Ukuran', '225/50R18  95V', .2300, 90, .095), ('Ukuran2', 'TUBELESS', .2300, 270, .060)): o.append(teks3d('Ban_Huruf_'+nm, s, Xh(rad, sd), lb, 'Ban_Huruf', tebal=.0007, font='C:/Windows/Fonts/ariblk.ttf'))
    return o
def kecil(L, kx, kr):
    for x in L:
        for v in x.data.vertices: v.co = (v.co.x*kx, v.co.y*kr, v.co.z*kr)
    return L
def tromol():
    """Tromol rem belakang bersirip tepi, diam di balik velg."""
    bm = bmesh.new(); lathe_uv(bm, [(.030, .040), (.046, .040), (.048, .0365), (.092, .0345), (.1040, .030), (.1070, .022), (.1070, .010), (.1100, .008), (.1100, -.014), (.1060, -.016), (.1060, -.024), (.030, -.026)], seg=72); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = [new_obj('Tromol', bm, 'Besi_Gelap', sharp_angle=35)]; bm = bmesh.new(); lathe_uv(bm, [(.030, -.028), (.1130, -.026), (.1155, -.018), (.1165, -.018), (.1145, -.029), (.030, -.031)], seg=60); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return o+[new_obj('Tromol_Piring', bm, 'Besi_Gelap', sharp_angle=35)]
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
    for t in (54, 116): q = P(c-.030, .124, math.radians(t)); putar(bm, q-Vector((.012, 0, 0)), Vector((1, 0, 0)), [(0, .009), (.004, .009), (.004, .0065), (.021, .0065), (.023, .005)], 12)
    for x in (c-.0190, c+.0190): V = [P(x+d, r, t) for d in (-.004, .004) for r, t in ((.092, 1.12), (.132, 1.08), (.132, 1.88), (.092, 1.84))]; W = [bm.verts.new(p) for p in V]; [bm.faces.new([W[i] for i in q]) for q in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0))]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o.append(new_obj('Brake_Pad'+nm, bm, 'Besi_Gelap', sharp_angle=35)); bm = bmesh.new(); lathe_uv(bm, [(.030, c-.019), (.128+k, c-.017), (.1400+k, c-.017), (.1400+k, c-.015), (.128+k, c-.0155), (.030, c-.0175)], seg=48); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -.02 and abs(v.co.z-.0) < abs(v.co.y)*1.35 and math.hypot(v.co.y, v.co.z) > .1], context='VERTS'); o.append(new_obj('Brake_Tameng'+nm, bm, 'Besi_Gelap', sharp_angle=35)); return o
def _kosong(nama, M, induk=None):
    e = bpy.data.objects.new(nama, None); e.empty_display_size = .08; common.STATE['ROOT_COL'].objects.link(e); e.parent = induk; e.matrix_local = M; return e
def bangun():
    P = velg()+ban(); D, T, K, KB = kecil(cakram(), 1., .92), kecil(cakram('Cakram_Belakang'), .85, .88), kecil(kaliper(), .95, .92), kecil(kaliper('_Belakang'), .80, .88); asal = {x: x.name for x in P+D+T+K+KB}; pakai = set()
    for sd, sx in (('R', 1), ('L', -1)):
        for p, s in (('F', 0.), ('R', common.WB)):
            M = Matrix.Translation(Vector(B(sx*JEJAK[p], s, HB)))@(Matrix.Identity(4) if sx > 0 else Matrix.Rotation(math.pi, 4, 'Z')); kem = _kosong(f'Kemudi_{p}{sd}' if p == 'F' else f'As_{p}{sd}', M); w = _kosong(f'Wheel_{p}{sd}', Matrix.Identity(4), kem)
            for x, ind in [(x, w) for x in P+(D if p == 'F' else T)]+[(x, kem) for x in (K if p == 'F' else KB)]:
                if x in pakai: y = x.copy(); common.STATE['ROOT_COL'].objects.link(y)
                else: y = x; pakai.add(x)
                y.name = f'{asal[x]}_{p}{sd}'; y.parent = ind; y.matrix_local = Matrix.Identity(4)
                if (sx < 0) == (x in K) and not asal[x].startswith('Ban_Huruf'): y.matrix_local = Matrix.Diagonal((1, -1, 1, 1))      # kaliper depan di belakang poros, kaliper belakang di depan poros
