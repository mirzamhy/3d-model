"""Dasbor Avanza 1.5 G: bantalan atas, tudung meter, kisi angin, layar, panel AC, konsol tuas."""
import math
import bmesh, numpy as np
from mathutils import Vector
from .common import B, new_obj, add_cyl
from .alat import bulat, lingkar, putar, pelat
from .bantu import cor
from .dasar import sinar, halusi
from .tambal import loft
from .bentuk import KACAD
from .bidang import Bid, duri, strip, bulat3, kartu, contoh2, interp
S0 = lambda e: .70-.26*e*e
XB = (.1535, .507)                                                                       # batas tudung meter
_atas = lambda e: interp(e, (0, .42, .52, .60, .66, .76), (1.137, 1.135, 1.124, 1.098, 1.078, 1.062))
def _penampang(x, jenis):
    """Bantalan atas: titik (s,z) dari dasar kaca sampai bibir bawah."""
    e = abs(x); s0 = .083+.105*(e/.648)**2; z0 = float(KACAD.f([(max(min(x, .69), -.69), s0)])[0])-.014; h = _atas(e); zc = interp(e, (.52, .575), (1.0285, 1.060)); S = S0(e); f = lambda q: zc+(h-zc)*q
    A = [(s0, z0), (s0+.05, min(z0+.034, h-.02)), (max(s0+.12, .30), h-.002), (.44, h), (S-.155, f(.93)), (S-.115, f(.78))]; hal = halusi(A, 20)
    if jenis == 'biasa': b = halusi([(S-.115, f(.78)), (S-.075, f(.55)), (S-.017, f(.24)), (S-.002, f(.045))], 16)
    elif jenis == 'layar': b = contoh2([(S-.115, f(.78)), (S-.108, 1.100), (S-.112, 1.052), (S-.102, 1.0415), (S-.030, 1.0405), (S-.006, 1.0400), (S-.002, 1.0330)], 16)
    else: b = contoh2([(S-.115, f(.78)), (S-.118, 1.09), (S-.16, 1.06), (S-.17, .985), (S-.05, .975), (S-.038, .972), (S-.036, .966)], 16)
    if jenis == 'meter': c = [(.628, .962), (.60, .958)]
    else: c = [(S-.006, zc-.0045), (S-.050, zc-.008)]
    return np.vstack([hal, b[1:], c])
def _kolom():
    X = [(x, 'biasa') for x in np.linspace(-.745, -.1470, 34)]+[(x, 'layar') for x in np.linspace(-.1460, .1460, 9)]+[(x, 'biasa') for x in np.linspace(.1470, XB[0]-.0005, 2)]+[(x, 'meter') for x in np.linspace(XB[0], XB[1], 12)]+[(x, 'biasa') for x in np.linspace(XB[1]+.0005, .745, 13)]
    return X
def di_bantal(uv):
    """Piksel Kf -> titik pada muka bantalan (bagian biasa)."""
    o, d = sinar('Kf', uv); O = []
    for q in d:
        s = np.linspace(.40, .70, 301); P = o+q*((s-o[1])/q[1])[:, None]; T = _penampang(P[150, 0], 'biasa')[:-2]; z = np.interp(s, T[:, 0], T[:, 1], right=9); i = int(np.argmin(np.abs(P[:, 2]-z))); O.append(P[i]+[0, .0010, .0013])
    return np.array(O)
def bantal():
    loft('Dasbor_Atas', [[(math.copysign(min(abs(x), interp(s, (.24, .34, .45), (.655, .690, .745))), x), s, z) for s, z in _penampang(x, j)] for x, j in _kolom()], 'Dasbor', uv=14., sudut=38)
    # garis tutup kantung udara penumpang
    P = di_bantal(bulat([(290, 622), (313, 590), (331, 574), (348, 568.5), (437, 565.5), (421, 590), (404, 623), (396, 631), (300, 627)], 8, 4)); strip('Garis_Kantung', P, .0016, .0004, 'Garis_Gelap', (0, .75, .66), tutup=True)
    # sensor cahaya di atas dasbor
    bm = bmesh.new(); putar(bm, B(0, .30, 1.134), (0, 0, 1), [(0, .013), (.003, .012), (.006, .008), (.007, .001)], 24); new_obj('Sensor_Cahaya', bm, 'Plastik_Halus')
    # lis kelabu berbentuk U di sekitar layar
    K = Bid((0, .6655, 1.0405), 47); q = K.px([(491, 578), (491, 606), (496, 632), (508, 645.5), (606, 646.5), (704, 646.5), (718, 634), (724, 608), (725, 578)])
    strip('Lis_Layar', [K.P(a, b, .003) for a, b in bulat(q, .012, 5)][2:-2], .0050, .0022, 'Plastik_Abu', K.n)
def layar():
    H = Bid((0, .6455, 1.104), 6.5); L = H.px([(522, 536.5), (696, 536.5), (696, 641), (522, 641)]); x0, x1, y0, y1 = L[0][0], L[1][0], L[2][1], L[0][1]
    duri('Layar_Rumah', H.X, L, 'Hitam_Kilap', -.020, .0, .0022, sr=.004); k = 226/132; w = (x1-x0)*.985; h = w/k; cx, cy = (x0+x1)/2, (y0+y1)/2; kartu('Layar_Muka', H.geser(.0003).X, cx-w/2, cx+w/2, cy-h/2, cy+h/2, 'Layar')
    strip('Layar_Lis', [H.P(a, b, -.001) for a, b in bulat(L, .004, 4)], .0016, .0016, 'Krom_Satin', H.n, tutup=True); duri('Layar_Dudukan', H.X, H.px([(560, 560), (655, 560), (655, 640), (560, 640)]), 'Plastik', -.075, -.018, .002)
def pita_gelap():
    zb = lambda e: interp(e, (.10, .15, .24, .55), (.954, .958, .978, .984)); X = np.linspace(-.725, .725, 59); R = []
    for x in X:
        e = abs(x); S = S0(e); t = interp(x, (XB[0]-.02, XB[0], XB[1], XB[1]+.02), (0, 1, 1, 0)) if x > 0 else 0; a = 1.0225*(1-t)+.957*t; b = zb(e)*(1-t)+.925*t; S = S*(1-t)+.632*t; a = max(a, b+.02); z = interp(e, (.52, .575), (0, 1)); a = a*(1-z)+1.0*z if x < 0 or e > .52 else a
        R.append([(x, S-.06, a), (x, S-.012, a), (x, S-.004, a-.003), (x, S-.002, a-.010), (x, S-.010, b+.012), (x, S-.018, b+.003), (x, S-.024, b), (x, S-.075, b-.001)])
    loft('Pita_Gelap', R, 'Dasbor_Gelap', uv=14., sudut=35)
def _vana(nama, K, x0, x1, y0, y1, n, mat='Hitam_Kisi', cx=None, knop='Plastik_Halus', miring=0.):
    """Bilah tegak di belakang, satu bilah datar di depan, dan knop geser."""
    bm = bmesh.new()
    for x in np.linspace(x0, x1, n+2)[1:-1]: pelat(bm, lambda a, b, h, x=x: K.X(x+h, b, a), [(-.034, y0), (-.012, y0), (-.012, y1), (-.034, y1)], (), -.0006, .0006, .0002)
    ym = (y0+y1)/2; pelat(bm, lambda a, b, h: K.X(a, ym+h, b), [(x0, -.020), (x1, -.020), (x1, -.004), (x0, -.004)], (), -.0011, .0011, .0005); new_obj(nama, bm, mat, sharp_angle=30)
    cx = (x0+x1)/2 if cx is None else cx; duri(nama+'_Knop', lambda a, b, h: K.X(cx+a, ym+b, h), [(-.013, -.0035), (.013, -.0035), (.014, .003), (-.014, .003)], knop, -.018, .0015, .0012, sr=.001)
def kisi_tengah():
    K = Bid((0, .7165, 1.022), 0); mm = lambda P: [(a, b) for a, b in P]; lu = K.px([(476, 660.5), (749, 660.5), (742, 672), (722, 696), (706, 710), (690, 715), (522, 715), (506, 710), (490, 696), (470, 672)]); dl = K.px([(497, 662.5), (728, 662.5), (707, 686), (697, 695), (684, 699), (528, 699), (515, 695), (505, 686)]); dl2 = bulat(dl, .006, 4)
    duri('Kisi_Tengah_Rumah', K.X, lu, 'Dasbor_Gelap', -.030, 0., .003, [dl2], sr=.008); duri('Kisi_Tengah_Dasar', K.X, K.px([(480, 661), (742, 661), (690, 706), (522, 706)]), 'Gelap', -.052, -.036, .001)
    q = K.px([(484, 661), (501, 682.5), (512, 695), (527, 702.5), (606, 704), (685, 702.5), (700, 695), (716, 682.5), (741, 661.5)]); strip('Kisi_Tengah_Lis', [K.P(a, b, .0005) for a, b in halusi(q, 41)], .0085, .0045, 'Perak', K.n, c=.5)
    y0, y1 = K.px([(600, 698), (600, 663)]); 
    for n, u0, u1 in (('Kiri', 512, 590), ('Kanan', 625, 700)): a, b = K.px([(u0, 680), (u1, 680)]); _vana(f'Kisi_Tengah_{n}', K, a[0], b[0], y0[1], y1[1], 6)
    duri('Hazard_Rumah', K.X, K.px([(590.5, 662.5), (623, 662.5), (623, 699.5), (590.5, 699.5)]), 'Plastik_Halus', -.030, .0012, .0015, sr=.001); h = K.px([(596, 666), (617.5, 666), (617.5, 696.5), (596, 696.5)]); duri('Tombol_Hazard', K.X, h, 'Merah_Tombol', -.028, .0042, .0014, sr=.002); a = (h[0][0]+h[1][0])/2; b = (h[0][1]+h[2][1])/2
    for r in (.0062, .0036): strip(f'Hazard_Segitiga_{int(r*1e4)}', [K.P(a+r*math.sin(t), b-.0012+r*math.cos(t), .0041) for t in np.arange(3)*math.tau/3], .0009, .0003, 'Huruf_Putih', K.n, tutup=True)
def kisi_samping():
    for sx, n in ((-1, 'Kiri'), (1, 'Kanan')):
        K = Bid((-.615, .598, 1.030), 4, 16.5); p = K.px; L = [p([(105, 608), (127, 608.5), (109, 630), (109.5, 637), (121, 647), (199, 653.5), (205.5, 665), (113, 657.5), (99, 650), (91.5, 634)])][0]; dl = p([(131, 611), (178, 611), (190, 636), (196, 651), (131, 646), (117, 632)]); lu = p([(100, 606), (184, 606), (196, 640), (210, 672), (108, 665), (88, 640)])
        if sx > 0: K = K.cermin()
        duri(f'Kisi_{n}_Rumah', K.X, lu, 'Dasbor_Gelap', -.05, -.001, .002, [bulat(dl, .004, 4)], sr=.006); duri(f'Kisi_{n}_Dasar', K.X, lu, 'Gelap', -.058, -.048, .001); duri(f'Kisi_{n}_Lis', K.X, L, 'Perak', -.004, .0055, .0022, sr=.0015); _vana(f'Kisi_{n}', K, dl[5][0]+.006, dl[2][0], dl[3][1], dl[0][1], 6)
_garis = lambda v, e, ds=0.: 1.273-(v-454)/605.5*(1.418-S0(e)-ds)                          # tinggi garis mendatar foto di muka dasbor
def _panel_bawah(e, S, rak):
    zl = _garis(736, e); zb = _garis(776, e); d = zl-zb
    if not rak: return contoh2([(S-.05, .985), (S-.022, .981), (S-.006, .967), (S+.002, .945), (S+.006, zl), (S+.006, zb+d*.45), (S+.001, zb+d*.12), (S-.006, zb), (S-.035, zb-.002)], 26)
    return np.vstack([contoh2([(S-.05, .981), (S-.150, .974), (S-.166, .964), (S-.160, zl+.008), (S-.150, zl+.004)], 10), contoh2([(S-.146, zl+.0035), (S-.034, zl-.001)], 6), contoh2([(S-.026, zl-.0005), (S-.012, zl+.002), (S+.001, zl-.002), (S+.006, zl-.010), (S+.006, zb+d*.45), (S+.001, zb+d*.12), (S-.006, zb), (S-.035, zb-.002)], 10)])
def bawah():
    X = [(x, 0) for x in np.linspace(.725, .478, 8)]+[(x, 1) for x in np.linspace(.452, .116, 15)]; loft('Panel_Coklat', [[(-x, s, z) for s, z in _panel_bawah(x, S0(x), r)] for x, r in X], 'Coklat', sudut=38, cermin=True)
    # limas segitiga di alas rak
    bm = bmesh.new(); nx, ny = 17, 6
    for i in range(nx):
        for j in range(ny):
            x0 = -.128-i*.0182-(j % 2)*.0091; S = S0(abs(x0)); s0 = S-.136+j*.0165; zl = _garis(736, abs(x0)); z = lambda s: zl+.0037-(s-(S-.146))/.112*.0045; q = [(x0, s0+.0145), (x0-.0165, s0+.0145), (x0-.00825, s0)]
            if x0 < -.440: continue
            v = [bm.verts.new(B(a, s, z(s))) for a, s in q]; t = bm.verts.new(B(x0-.00825, s0+.0105, z(s0)+.0030)); [bm.faces.new((v[a], v[b], t)) for a, b in ((0, 1), (1, 2), (2, 0))]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); 
    if sum(f.normal.z for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm2 = bm.copy(); [setattr(v.co, 'x', -v.co.x) for v in bm2.verts]; bmesh.ops.reverse_faces(bm2, faces=bm2.faces); new_obj('Rak_Segitiga_L', bm, 'Coklat', sharp_angle=20); new_obj('Rak_Segitiga_R', bm2, 'Coklat', sharp_angle=20)
    # tempat gelas tarik di bawah kisi samping
    for sx, n in ((-1, 'Kiri'), (1, 'Kanan')):
        K = Bid((-.615, .6165, .955), 12, 17.5); p = K.px; a = p([(120, 668), (183, 673), (193, 699.5), (121, 697)]); c = p([(133, 697), (175, 699), (177, 711), (170, 716), (140, 714), (134, 709)])
        if sx > 0: K = K.cermin()
        duri(f'Tempat_Gelas_{n}', K.X, a, 'Coklat', -.03, .003, .0016, sr=.002); duri(f'Tempat_Gelas_{n}_Cekung', K.X, c, 'Coklat_Gelap', -.004, .0010, .0008, [bulat([(x*.86+np.mean([q[0] for q in c])*.14, y*.80+np.mean([q[1] for q in c])*.20) for x, y in c], .001)], sr=.002)
    # laci penumpang dan panel lutut
    def sec(e): S = S0(e); a = _garis(778, e, -.01); b = _garis(interp(e, (.12, .55, .70), (876, 872, 835)), e, -.06); h = a-b; return contoh2([(S-.040, a+.002), (S-.012, a), (S-.005, a-.007), (S-.006, a-h*.20), (S-.020, a-h*.52), (S-.045, a-h*.82), (S-.062, a-h*.95), (S-.085, b), (S-.14, b-.001)], 20)
    for n, sx in (('Laci', -1), ('Panel_Lutut', 1)): loft(n, [[(sx*x*(1-.06*(i/19)**2*(x > .5)), s, z) for i, (s, z) in enumerate(sec(x))] for x in np.linspace(.120, .715, 20)], 'Dasbor_Gelap', uv=14., sudut=35)
    K = Bid((-.34, .660, .82), 14, 8); a = K.px([(328, 806), (396, 808), (408, 813), (409, 829), (343, 829), (330, 815)]); duri('Laci_Kunci', K.X, a, 'Dasbor_Gelap', -.012, .0052, .0012, [bulat(K.px([(338, 812), (398, 813.5), (402, 824), (345, 823)]), .002)], sr=.003); duri('Laci_Tuas', K.X, K.px([(341, 814), (396, 815), (398, 821), (345, 820.5)]), 'Plastik_Halus', -.014, .0035, .0012, sr=.001)
ACP = Bid((0, .7245, .912), 15.); GP = Bid((0, .7375, .8605), 45.)
def gp(u, v): return ((u-620)/(836+.16*(v-498)), -1.414*interp(v, (440, 498, 520, 709.8, 759, 790), (-.045, 0, .019, .16, .198, .222)))
def konsol():
    X = np.linspace(-.1185, .1185, 9); sec = [(.66, .9565), (.704, .9565), (.7105, .954), (.7125, .950), (.7365, .8635), (.7345, .8625), (.7345, .8610), (.7378, .8600)]
    loft('Konsol_Atas', [[(x, s, z) for s, z in sec] for x in X], 'Plastik_Abu', sudut=25, uv=14.)
    # panel karbon miring dengan dua bukaan: kantong depan dan alas tuas
    P = lambda L: [gp(*q) for q in L]; lu = P([(527, 498), (536, 640), (544, 700), (556, 722), (584, 744), (657, 744), (682, 722), (697, 700), (703, 640), (714, 498)]); kt = P([(552, 527), (642, 527), (662, 547), (697, 551), (695, 612), (555, 612)]); al = P([(583, 630), (588, 624), (658, 624), (663, 630), (663, 690), (660, 703), (649, 714), (598, 714), (587, 703), (583, 690)])
    duri('Konsol_Panel', GP.X, lu, 'Karbon', -.012, 0., .0008, [bulat(kt, .003), al], box=9.); duri('Konsol_Kantong', GP.X, P([(548, 523), (700, 523), (700, 616), (548, 616)]), 'Plastik', -.075, -.045, .001); 
    wal = [[GP.P(a, b, n) for a, b in bulat(kt, .003)] for n in (-.002, -.047)]; loft('Konsol_Kantong_Dinding', wal, 'Plastik', tutup=True, tebal=.0015)
    # colokan 12 V dan USB
    for i, (u, v, r) in enumerate(((572, 540, .0125), (586, 577, .0085))): a, b = gp(u, v); bm = bmesh.new(); putar(bm, GP.X(a, b, -.046), GP.X(0, 0, 1)-GP.X(0, 0, 0), [(0, r*1.2), (.006, r*1.2), (.008, r*1.05), (.008, r*.86), (.001, r*.8)], 28); new_obj(f'Colokan_{i+1}', bm, 'Plastik_Halus')
    # pita perak huruf U
    kiri = [(-.1100, .7125, .9640), (-.1110, .7400, .8620)]+[GP.P(*gp(u, v)) for u, v in ((535, 640), (541, 695), (553, 723), (584, 750.5), (620, 750.5))]; J = bulat3(kiri, .03, 7); J = np.vstack([J, (J*[-1, 1, 1])[::-1][1:]]); m = len(J); N = np.array([ACP.n if p[2] > .87 else GP.n if p[2] < .845 else (ACP.n+GP.n)/1.85 for p in J]); w = np.interp(np.abs(np.linspace(-1, 1, m)), (0, .25, 1), (.0245, .0225, .0170)); strip('Konsol_Pita', J, w, .009, 'Perak', N, c=.16, naik=-.002)
    # dinding samping konsol
    loft('Konsol_Dinding', [[(-.1195, s, z), (-.1185, s-.16, z-.02), (-.112, s-.16, .30), (-.112, max(s, .93)+.02, .30)] for _, s, z in J[:m//2-6]], 'Plastik', cermin=True, sudut=30)
    # panel pengatur udara
    A = ACP; f = A.px([(530, 747), (682.5, 747), (682.5, 794), (675, 801), (538, 801), (530, 794)]); duri('AC_Rumah', A.X, f, 'Hitam_Kilap', -.006, .0032, .0015, sr=.003); x0, x1 = f[0][0]+.0022, f[1][0]-.0022; y1 = f[0][1]-.0018; y0 = y1-(x1-x0)*56/170; w = x1-x0
    for n, a, b, h in (('Suhu', 0, .162, .0052), ('Tengah', .170, .830, .0066), ('Kipas', .838, 1, .0052)):
        q = [(x0+w*a, y0), (x0+w*b, y0), (x0+w*b, y1), (x0+w*a, y1)]; duri(f'AC_{n}', A.X, q, 'Hitam_Kilap', 0, h, .0011, sr=.0015); kartu(f'AC_{n}_Muka', A.geser(h+.00015).X, x0+w*a+.0012, x0+w*b-.0012, y0+.0012, y1-.0012, 'AC_Muka', (a+.0012/w, .0012/(y1-y0), b-.0012/w, 1-.0012/(y1-y0)))
    # lampu isyarat kantung udara dan tombol start
    G = GP; q = P([(546, 504), (616, 504), (616, 523), (546, 523)]); duri('Isyarat_Kantung', G.X, q, 'Plastik_Halus', -.002, .0016, .0008, sr=.001); kartu('Isyarat_Muka', G.geser(.0018).X, q[3][0]+.002, q[1][0]-.002, q[2][1]+.002, q[0][1]-.002, 'Isyarat')
    a, b = gp(674, 520); nrm = G.X(0, 0, 1)-G.X(0, 0, 0); c = lambda h: G.X(a, b, h); bm = bmesh.new(); putar(bm, c(-.004), nrm, [(0, .0212), (.0068, .0208), (.0082, .0196), (.0070, .0180), (.002, .0178)], 48); new_obj('Start_Cincin', bm, 'Krom_Satin'); bm = bmesh.new(); putar(bm, c(-.004), nrm, [(0, .0172), (.0080, .0170), (.0094, .0160), (.0096, .0150)], 48); new_obj('Tombol_Start', bm, 'Plastik_Halus'); kartu('Start_Muka', G.geser(.0058).X, a-.0105, a+.0105, b-.0105, b+.0105, 'Start')
    # alas tuas, lis krom, huruf gigi
    q = P([(596, 623), (588, 624), (583, 631), (583, 690), (587, 703), (598, 714), (649, 714), (660, 703), (663, 690), (663, 631), (658, 624), (650, 623)]); strip('Tuas_Lis', [G.P(*p, .0005) for p in q], .0036, .0032, 'Krom', G.n, c=.5); duri('Tuas_Alas', G.X, [(x*.97, y) for x, y in al], 'Plastik', -.024, -.016, .001); loft('Tuas_Dinding', [[G.P(x, y, n) for x, y in al] for n in (-.001, -.018)], 'Plastik', tutup=True, tebal=.001)
    q = P([(667, 640), (680, 640), (680, 676), (690, 676), (690, 699), (667, 699)]); duri('Gigi_Pelat', G.X, q, 'Hitam_Kilap', -.002, .0012, .0006, sr=.001); kartu('Gigi_Huruf', G.geser(.0014).X, q[0][0], q[0][0]+(q[0][1]-q[5][1])*20/74*1.18, q[5][1]+.002, q[0][1]-.002, 'Gigi')
def tuas():
    """Tuas transmisi pada posisi P, condong ke depan."""
    a, b = np.array([0, .868, .708]), np.array([0, .7985, .846]); d = (b-a)/np.linalg.norm(b-a); L = np.linalg.norm(b-a); v = np.cross((1, 0, 0), d); v = v if v[1] > 0 else -v
    def R(L_): return [[a+d*L*t+np.array([1, 0, 0])*w*np.sign(math.cos(f))*abs(math.cos(f))**.72+v*(h*np.sign(math.sin(f))*abs(math.sin(f))**.72+g) for f in np.linspace(0, math.tau, 28, endpoint=False)] for t, w, h, g in L_]
    loft('Tuas_Batang', R([(-.12, .030, .040, .012), (.05, .026, .034, .010), (.22, .021, .026, .006), (.42, .017, .020, .002), (.55, .0165, .019, 0)]), 'Plastik_Halus', tutup=True, ujung=(True, True)); loft('Tuas_Cincin', R([(.53, .0185, .0215, 0), (.545, .0195, .0225, 0), (.565, .0195, .0225, 0), (.58, .0185, .0215, 0)]), 'Krom_Satin', tutup=True, ujung=(True, True))
    loft('Tuas_Knop', R([(.575, .0190, .0220, 0), (.66, .0230, .0260, 0), (.80, .0245, .0285, .001), (.92, .0246, .0288, .002), (1.03, .0246, .0285, .002), (1.10, .0238, .0270, .002), (1.145, .0205, .0225, .002), (1.165, .0130, .0140, .002)]), 'Kulit', tutup=True, ujung=(True, True)); 
    c = a+d*L*.93+np.array([.0238, 0, 0]); bm = bmesh.new(); X = lambda p, q, n: B(*(c+v*p+d*q+np.array([1, 0, 0])*n)); cor(bm, X, bulat([(-.009, -.016), (.009, -.016), (.009, .014), (-.009, .014)], .005), (), -.004, .0022, 0, .0014); new_obj('Tuas_Tombol', bm, 'Krom_Satin')
def tudung_meter():
    V = Bid((.33, .625, 1.04), 25.); lu = V.px([(728, 592), (734, 622), (742, 657), (754, 694), (768, 702), (985, 702), (1002, 682), (1011, 652), (1003, 622), (985, 598), (952, 567), (930, 558.5), (822, 557.5), (785, 565)]); dl = V.px([(752, 640), (757, 668), (772, 692), (970, 692), (984, 675), (990, 648), (984, 620), (968, 595), (945, 580), (925, 575), (805, 577), (780, 589), (762, 608)]); lu, dl = bulat(lu, .012, 5), bulat(dl, .012, 5)
    duri('Tudung_Meter', V.X, lu, 'Dasbor', -.010, .004, .004, [dl], box=14.); sk = lambda P, n, d, k: [np.array(V.P(a*k, b*k, n))+[0, -d, 0] for a, b in P]
    loft('Tudung_Meter_Kulit', [sk(lu, -.008, 0, 1), sk(lu, -.008, .05, 1.012), sk(lu, -.008, .13, 1.02)], 'Dasbor', tutup=True, uv=14.)
    w = [np.array(V.P(a, b, .001)) for a, b in dl]; de = [np.array([.3285+(p[0]-.3285)*.985, .560, 1.006+(p[2]-1.006)*.94]) for p in w]; loft('Tudung_Meter_Dalam', [w, [p*.5+q*.5 for p, q in zip(w, de)], de], 'Gelap_Halus', tutup=True)
def meter():
    M = Bid((.3275, .600, 1.0115), 9.); k = 1.02e-3; w, h = 330*k, 110*k; kartu('Meter_Muka', M.X, -w/2, w/2, -h/2, h/2, 'Meter')
    for n, cx, sud in (('Rpm', -77*k, 204), ('Kecepatan', 77*k, 204)):
        bm = bmesh.new(); nr = M.X(0, 0, 1)-M.X(0, 0, 0); putar(bm, M.X(cx, 0, .0002), nr, [(0, .0525), (.0075, .0522), (.0090, .0510), (.0080, .0496), (.0005, .0484)], 72, False); new_obj(f'Meter_{n}_Cincin', bm, 'Krom'); bm = bmesh.new(); putar(bm, M.X(cx, 0, .0002), nr, [(0, .0088), (.0045, .0084), (.0058, .0072), (.0060, .0010)], 32); new_obj(f'Meter_{n}_Poros', bm, 'Plastik_Halus')
        t = math.radians(sud); u = (math.cos(t), math.sin(t)); X = lambda a, b, n_, cx=cx, u=u: M.X(cx+u[0]*a-u[1]*b, u[1]*a+u[0]*b, n_); duri(f'Meter_{n}_Jarum', X, [(-.010, -.0011), (.034, -.00065), (.0385, 0), (.034, .00065), (-.010, .0011)], 'Jarum', .0040, .0052, .0003)
    q = [M.px([p])[0] for p in ((748, 588), (988, 588), (992, 640), (975, 692), (772, 692), (748, 650))]; duri('Meter_Kaca', M.X, q, 'Lensa', .019, .0198, .0002, sr=.01)
def dasbor(): bantal(); layar(); pita_gelap(); kisi_tengah(); kisi_samping(); bawah(); konsol(); tuas(); tudung_meter(); meter()
