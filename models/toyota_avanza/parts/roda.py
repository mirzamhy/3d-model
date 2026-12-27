"""Roda 195/60 R16, velg dua warna sepuluh palang, cakram depan, tromol belakang. Bentuk palang diukur dari foto lurus (jari-jari pelek = 333 piksel)."""
import math
import bpy, bmesh, numpy as np
from mathutils import Vector, Matrix
from . import common
from .common import B, new_obj, pchip, lathe_uv
from .alat import bulat, putar, _geser, _luas
from .bantu import cor, teks3d
from .lampu import lambang, _rapat
RP = .2205; R_, W_, HB = .3165, .195, .3165; BIB = .089
JEJAK = dict(F=.7525, R=.7500)
def hd(r): return np.interp(np.asarray(r)/RP, [0, .14, .30, .60, .86, .93, 1.1], [-.0205, -.0205, -.0185, -.0115, -.0045, 0, 0])
def Xv(a, b, n=0.): r = math.hypot(a, b); return Vector((BIB+float(hd(r))+n, a, b))
def _pol(L, k=0): return [(r*RP*math.sin(math.radians(f+72*k)), r*RP*math.cos(math.radians(f+72*k))) for r, f in L]
def _cermin(L, s): return L+[(r, 2*s-f) for r, f in L[::-1] if abs(f-s) > 1e-6]
BINTANG = _cermin([(.142, 0), (.155, 9), (.190, 16.5), (.245, 20.6), (.30, 22.5), (.37, 23.8), (.60, 25.6), (.86, 26.6), (.90, 28.0), (.885, 29.5), (.60, 30.6), (.37, 31.2), (.30, 32.0), (.275, 33.4), (.268, 36)], 36)
LUAR = _cermin([(.972, 0), (.972, 6), (.972, 11.9), (.80, 11.8), (.60, 11.7), (.42, 11.7), (.355, 12.4), (.322, 14.4), (.314, 17.0), (.325, 19.4), (.37, 20.6), (.60, 21.6), (.88, 21.9), (.935, 23.2), (.977, 26.3), (.977, 31)], 36)
JA = [(.953, -10.6), (.955, -5), (.956, 0), (.955, 5), (.953, 10.6), (.80, 10.3), (.60, 9.8), (.40, 8.8), (.365, 7), (.36, 0), (.365, -7), (.40, -8.8), (.60, -9.8), (.80, -10.3)]
JB = [(.957, 28.0), (.960, 32), (.960, 40), (.957, 44.0), (.90, 40.8), (.60, 40.0), (.37, 39.4), (.300, 38.0), (.288, 36), (.300, 34.0), (.37, 32.6), (.60, 32.0), (.90, 31.2)]
def _lk(r, n=120): return [(r*math.sin(t), r*math.cos(t)) for t in np.linspace(0, math.tau, n, endpoint=False)]
def _rp(P, h=.012): return _rapat(P, h)
def _muka(nama, luar, lubang, t0, t1, r1, bahan):
    """Pelat dengan sisi hitam dan muka bubut mengilap."""
    bm = bmesh.new(); cor(bm, Xv, luar, lubang, t0, t1, 0, r1, 3); bm.normal_update()
    for f in bm.faces: f.material_index = 1 if f.normal.x > .80 and min((Xv(v.co.y, v.co.z).x-v.co.x) for v in f.verts) < -t1+1e-5+0*r1 and max((Xv(v.co.y, v.co.z, t1).x-v.co.x) for v in f.verts) < r1*.35 else 0
    return new_obj(nama, bm, bahan, sharp_angle=35)
def velg():
    o = []; bin_ = [p for k in range(5) for p in _pol(BINTANG, k)[:-1]]; lu = [p for k in range(5) for p in _pol(LUAR, k)[:-1]]; ja, jb = [[bulat(_pol(J, k), .0035, 3) for k in range(5)] for J in (JA, JB)]
    halus_ = lambda P: _rp(bulat(P, .0030, 3), .014)
    o.append(_muka('Velg_Bintang', halus_(bin_), [_lk(.0262, 48)], -.006, 0, .0008, ['Velg_Hitam', 'Velg_Bubut'])); o.append(_muka('Velg_Bilah', _lk(RP-.0008, 150), [halus_(lu)], -.006, 0, .0008, ['Velg_Hitam', 'Velg_Bubut']))
    mur = [(.228*RP*math.sin(math.radians(72*k)), .228*RP*math.cos(math.radians(72*k))) for k in range(5)]
    bm = bmesh.new(); cor(bm, Xv, _lk(.2145, 150), [_rp(q) for q in ja+jb]+[[(a+.0158*math.cos(t), b+.0158*math.sin(t)) for t in np.linspace(0, math.tau, 28, endpoint=False)] for a, b in mur], -.036, -.0045, .002, .0022, 3); o.append(new_obj('Velg_Badan', bm, 'Velg_Hitam', sharp_angle=35))
    bm = bmesh.new(); pr = [(RP, 0), (RP+.0006, -.003), (RP-.002, -.009), (.2030, -.013), (.2022, -.050), (.186, -.066), (.186, -.110), (.2025, -.140), (.2040, -.168), (RP, -.175), (RP, -.178), (.2005, -.176), (.1985, -.140), (.1820, -.112), (.1820, -.066), (.1965, -.046), (.2060, -.034), (.2130, -.0045), (.2150, -.0008)]; lathe_uv(bm, [(r, BIB+x) for r, x in pr], seg=96); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o.append(new_obj('Velg_Tong', bm, 'Velg_Hitam', sharp_angle=35))
    bm = bmesh.new(); a = Vector((1, 0, 0)); putar(bm, Vector((BIB, 0, 0)), a, [(-.060, .070), (-.034, .072), (-.034, .0)], 48, False); o.append(new_obj('Velg_Dudukan', bm, 'Velg_Hitam', sharp_angle=35))
    bm = bmesh.new()
    for y, z in mur:
        q = Vector((BIB-.040, y, z)); six = 6; putar(bm, q, a, [(0, .0112), (.0045, .0125), (.0065, .0125), (.0065, .0108), (.0195, .0106), (.0215, .0094)], six, False); putar(bm, q, a, [(.0205, .0094), (.0260, .0092), (.0300, .0068), (.0315, .0003)], 20)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o.append(new_obj('Velg_Mur', bm, 'Krom_Satin', sharp_angle=28))
    hb = BIB-.0205; bm = bmesh.new(); putar(bm, Vector((hb, 0, 0)), a, [(-.012, .0258), (-.0005, .0258), (.0008, .0250), (.0008, .0236), (-.0002, .0230)], 48, False); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o.append(new_obj('Velg_Tutup_Cincin', bm, 'Krom_Satin', sharp_angle=30)); bm = bmesh.new(); putar(bm, Vector((hb, 0, 0)), a, [(-.0004, .0232), (.0002, .0150), (.0005, .0003)], 48); o.append(new_obj('Velg_Tutup', bm, 'Velg_Abu', sharp_angle=30))
    o.append(lambang('Velg_Lambang', lambda x, y, n=0.: Vector((hb+.0002+n, x, y)), .0205, .0140, 'Krom', .0012))
    bm = bmesh.new(); t = math.radians(177-0); q = Vector((BIB-.020, .1985*math.sin(math.radians(-83)), .1985*math.cos(math.radians(-83)))); putar(bm, q, Vector((1, 0, 0))-q.normalized()*.0-Vector((0, q.y, q.z)).normalized()*.7, [(0, .0045), (.018, .0042), (.018, .0055), (.031, .0052), (.033, .003)], 14); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o.append(new_obj('Velg_Pentil', bm, 'Karet', sharp_angle=35)); return o
def ban():
    """Ban radial: empat alur memanjang, blok bahu bersekat, dinding samping berhuruf timbul."""
    bm = bmesh.new(); hw, R = W_/2, R_; pr = [(.2020, hw-.0225), (.2175, hw-.0150), (.2235, hw-.0075), (.236, hw-.0012), (.250, hw+.0012), (.264, hw), (.280, hw-.0035), (R-.022, hw-.0085)]
    lathe_uv(bm, pr, seg=128); lathe_uv(bm, [(r, -x) for r, x in pr[::-1]], seg=128); n0 = len(bm.faces); S, M = 68, 4
    pt = [(R-.022, hw-.0085), (R-.0125, hw-.0135), (R-.0068, hw-.0205), (R-.0032, hw-.031), (R-.0014, hw-.044), (R-.0003, hw-.068), (R, 0)]; pt = np.array(pt+[(r, -x) for r, x in pt[::-1][1:]]); xs = np.array(sorted({0., *[s*v for s in (1, -1) for v in (.0065, .010, .0165, .0205, .0285, .036, .0390, .0475, .058, .068, .077, .0840, .0890)]}))[::-1]
    alur = lambda x: 1. if any(abs(abs(x)-c) < w for c, w in ((.0135, .0034), (.0440, .0052))) else 0.; rr = np.interp(-xs, -pt[:, 1], pt[:, 0]); G = []
    xs2 = [];
    for c in (.0135, .0440):
        w = .0031 if c < .02 else .0046
        for s in (1, -1): xs2 += [(s*(c-w), 0), (s*(c-w*.72), 1), (s*(c+w*.72), 1), (s*(c+w), 0)]
    xs2 += [(s*v, 0) for s in (1, -1) for v in (0.004, .0225, .0300, .0525, .0590, .0660, .0720, .0772, .0825, .0890)]; xs2 = sorted(set(xs2), reverse=True)
    for x, d in xs2:
        r0 = np.interp(-x, -pt[:, 1], pt[:, 0]); br = []; ax = abs(x); bahu = np.interp(ax, [.052, .0525, .056, .084, .0890], [0, 0, 1, 1, .25]); rusuk = np.interp(ax, [.019, .0225, .028, .034], [0, .55, .55, 0]); dl = max(bahu, rusuk)
        for i in range(S):
            t0 = (i+(.5 if x < 0 else 0))/S*math.tau+(ax-.06)*(.9 if x > 0 else -.9)
            for u, dd in ((0, 0), (.028, dl), (.072, dl), (.100, 0)): r = r0-max(d*.0070, dd*.0058*(1 if ax > .05 else .7)); t = t0+u*math.tau/S*1.0*1.6; br.append(bm.verts.new((x, math.sin(t)*r, math.cos(t)*r)))
        G.append(br)
    N = len(G[0])
    for a, b in zip(G, G[1:]):
        for i in range(N): bm.faces.new((a[i], b[i], b[(i+1) % N], a[(i+1) % N]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)[n0:]); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)[:n0])
    o = [new_obj('Ban', bm, 'Ban', sharp_angle=30)]
    # pastikan dinding samping menghadap keluar; huruf timbul melingkar
    def Xh(rad, sudut, sx=1): return lambda a, b, n: Vector((sx*(np.interp(rad+b, [p[0] for p in pr], [p[1] for p in pr])+n), sx*math.sin(math.radians(sudut)+a/rad)*(rad+b), math.cos(math.radians(sudut)+a/rad)*(rad+b)))
    for nm, s, rad, sd, lb in (('Merek', 'GT RADIAL', .2640, 0, .150), ('Tipe', 'CHAMPIRO ECOTEC', .2640, 180, .235), ('Ukuran', '195/60R16  89H', .2430, 90, .105), ('Ukuran2', 'TUBELESS  RADIAL', .2430, 270, .105)): o.append(teks3d('Ban_Huruf_'+nm, s, Xh(rad, sd), lb, 'Ban_Huruf', tebal=.0007, font='C:/Windows/Fonts/ariblk.ttf'))
    return o
def cakram():
    o = []; bm = bmesh.new(); a = Vector((1, 0, 0)); c = -.004
    for x0, x1 in ((c-.011, c-.004), (c+.004, c+.011)): lathe_uv(bm, [(.080, x0), (.1375, x0), (.1375, x1), (.080, x1), (.080, x0)], seg=72)
    for k in range(36): t = k/36*math.tau; u = Vector((0, math.sin(t), math.cos(t))); v = Vector((0, math.cos(t), -math.sin(t)))*.002; q = [u*.084-v, u*.135-v, u*.135+v, u*.084+v]; A = [bm.verts.new(p+a*(c-.0045)) for p in q]; C = [bm.verts.new(p+a*(c+.0045)) for p in q]; [bm.faces.new((A[i], A[(i+1) % 4], C[(i+1) % 4], C[i])) for i in range(4)]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o.append(new_obj('Cakram', bm, 'Baja', sharp_angle=35)); bm = bmesh.new(); putar(bm, Vector((0, 0, 0)), a, [(c-.004, .084), (c+.012, .082), (.040, .072), (.0445, .068), (.0445, .030), (.052, .028), (.052, 0)], 48, False); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o.append(new_obj('Cakram_Topi', bm, 'Besi_Gelap', sharp_angle=35)); return o
def tromol():
    bm = bmesh.new(); a = Vector((1, 0, 0)); putar(bm, Vector((0, 0, 0)), a, [(-.042, .1240), (-.034, .1260), (-.028, .1240), (-.026, .1180), (.018, .1165), (.020, .1200), (.026, .1200), (.030, .1150), (.040, .1080), (.0445, .070), (.0445, .030), (.052, .028), (.052, 0)], 60, False); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return [new_obj('Tromol', bm, 'Besi_Gelap', sharp_angle=35)]
def kaliper():
    """Kaliper satu piston mengambang di sisi belakang cakram, diam terhadap roda."""
    P = lambda sx, r, t: Vector((sx, -math.sin(t)*r, math.cos(t)*r)); o = []; c = -.004; bm = bmesh.new(); T = np.linspace(math.radians(58), math.radians(112), 14); L = [(c+.024, .094), (c+.026, .100), (c+.026, .134), (c+.022, .146), (c+.012, .1505), (c-.030, .1505), (c-.052, .146), (c-.060, .136), (c-.060, .100), (c-.054, .092), (c-.0145, .092), (c-.0145, .1425), (c+.0135, .1425), (c+.0135, .094)]; R = [[bm.verts.new(P(x, r-.012*abs(2*i/13-1)**4*(1 if r < .12 else 0), t)) for x, r in L] for i, t in enumerate(T)]; n = len(L)
    for u, v in zip(R, R[1:]): [bm.faces.new((u[i], u[(i+1) % n], v[(i+1) % n], v[i])) for i in range(n)]
    bm.faces.new(R[0]); bm.faces.new(R[-1][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o.append(new_obj('Brake_Caliper', bm, 'Alumunium', sharp_angle=35)); bm = bmesh.new()
    for t in (54, 116): q = P(c-.030, .124, math.radians(t)); putar(bm, q-Vector((.012, 0, 0)), Vector((1, 0, 0)), [(0, .009), (.004, .009), (.004, .0065), (.045, .0065), (.047, .005)], 12)
    for x in (c-.0125, c+.0125): V = [P(x+d, r, t) for d in (-.005, .005) for r, t in ((.092, 1.12), (.132, 1.08), (.132, 1.88), (.092, 1.84))]; W = [bm.verts.new(p) for p in V]; [bm.faces.new([W[i] for i in q]) for q in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0))]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o.append(new_obj('Brake_Pad', bm, 'Besi_Gelap', sharp_angle=35)); bm = bmesh.new(); lathe_uv(bm, [(.030, c-.019), (.128, c-.017), (.1400, c-.017), (.1400, c-.015), (.128, c-.0155), (.030, c-.0175)], seg=48); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -.02 and abs(v.co.z-.0) < abs(v.co.y)*1.35 and math.hypot(v.co.y, v.co.z) > .1], context='VERTS'); o.append(new_obj('Brake_Tameng', bm, 'Besi_Gelap', sharp_angle=35)); return o
def _kosong(nama, M, induk=None):
    e = bpy.data.objects.new(nama, None); e.empty_display_size = .08; common.STATE['ROOT_COL'].objects.link(e); e.parent = induk; e.matrix_local = M; return e
def bangun():
    P = velg()+ban(); D, T, K = cakram(), tromol(), kaliper(); asal = {x: x.name for x in P+D+T+K}; pakai = set()
    for sd, sx in (('R', 1), ('L', -1)):
        for p, s in (('F', 0.), ('R', common.WB)):
            M = Matrix.Translation(Vector(B(sx*JEJAK[p], s, HB)))@(Matrix.Identity(4) if sx > 0 else Matrix.Rotation(math.pi, 4, 'Z')); kem = _kosong(f'Kemudi_{p}{sd}' if p == 'F' else f'As_{p}{sd}', M); w = _kosong(f'Wheel_{p}{sd}', Matrix.Identity(4), kem)
            for x, ind in [(x, w) for x in P+(D if p == 'F' else T)]+[(x, kem) for x in (K if p == 'F' else [])]:
                if x in pakai: y = x.copy(); common.STATE['ROOT_COL'].objects.link(y)
                else: y = x; pakai.add(x)
                y.name = f'{asal[x]}_{p}{sd}'; y.parent = ind; y.matrix_local = Matrix.Identity(4)
                if sx < 0 and x in K: y.matrix_local = Matrix.Diagonal((1, -1, 1, 1))      # kaliper tetap di belakang poros
