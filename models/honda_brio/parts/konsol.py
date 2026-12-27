"""Konsol tengah Brio: dudukan bawah dasbor dengan soket 12 V, dua tempat gelas, panel tuas CVT bundar, tuas berkenop, rem tangan, baki belakang. Letak dari K0 dan K1."""
import math
import bmesh, numpy as np
from .ruang import *
from .kolong import kotak
from .dasar import di
G_ = 'K1'; sq = lambda f, k: (np.sign(math.cos(f))*abs(math.cos(f))**k, np.sign(math.sin(f))*abs(math.sin(f))**k); FF = np.linspace(0, math.tau, 72, endpoint=False)
ZT = lambda s: float(np.interp(s, (.60, .70, .80, .95, 1.05, 1.45, 1.52), (.512, .508, .502, .488, .455, .435, .425)))         # muka atas konsol
LB = lambda s: float(np.interp(s, (.56, .66, .72, .80, .86, .95, 1.05, 1.25, 1.52), (.094, .092, .100, .103, .094, .092, .086, .080, .078)))
CG = [(-.0575, .752), (.0575, .752)]; TU = (0., .885); RG = .0395
def rumah():
    R = []
    for s in np.r_[np.linspace(.56, 1.03, 24)]:
        w, z = LB(s), ZT(s); R.append([(-w-.022, s, .238), (-w-.008, s, .36), (-w, s, z-.030), (-w+.003, s, z-.010), (-w+.012, s, z-.001)]+[None]*0+[(-w+.016, s, z)])
    for sx, t in ((1, 'Kiri'), (-1, 'Kanan')): loft(f'Konsol_Sisi_{t}', [[(sx*x, s, z) for x, s, z in r] for r in R], 'Plastik', sudut=50, uv=12.)
    # muka atas: pelat berlubang dua gelas dan satu bundaran tuas
    K = lambda a, b, h: B(a, b, ZT(b)+h); lu = [(-(LB(s)-.014), s) for s in np.linspace(.645, 1.03, 14)]+[(LB(s)-.014, s) for s in np.linspace(1.03, .645, 14)]; H = [lingkar(*c, RG+.0015, 48) for c in CG]+[lingkar(*TU, .074, 64)]; from .bantu import cor; bm = bmesh.new(); cor(bm, K, lu, H, -.006, .0002, 0., .0008, kisi=.02); new_obj('Konsol_Muka', bm, 'Plastik', sharp_angle=40, box_uv_scale=12.)
    # dinding depan berisi soket 12 V: bidang hampir tegak di bawah wadah
    V = Bid((0, .650, .552), 12., 0., 'K0'); D = V; duri('Konsol_Depan', D.X, bulat([(-.084, -.055), (.084, -.055), (.080, .060), (-.080, .060)], .006), 'Dasbor_Gelap', -.008, .0, .002, box=14.); q = np.array(D.px(uv('685,578+0'.replace('+0', '')+' 742,580 738,692 681,690').repeat(1, 0) if 0 else uv('685,965 742,967 738,1079 681,1077'))); x0, x1, y0, y1 = q[[0, 3], 0].mean(), q[[1, 2], 0].mean(), q[[2, 3], 1].mean(), q[[0, 1], 1].mean(); print('soket mm', round((x1-x0)*1e3), round((y1-y0)*1e3), round(x0*1e3), round(y0*1e3)); h = y1-y0; xm = (x0+x1)/2
    duri('Soket_Alur', D.X, bulat([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], .002), 'Gelap', -.004, .0006, .0004); duri('Soket_Tutup', D.X, bulat([(x0+.0025, y0+h*.24), (x1-.0025, y0+h*.24), (x1-.0025, y0+h*.80), (x0+.0025, y0+h*.80)], .002), 'Plastik_Halus', -.002, .0062, .0018); duri('Soket_Lidah', D.X, bulat([(x0+.004, y0+h*.05), (x1-.004, y0+h*.05), (x1-.004, y0+h*.21), (x0+.004, y0+h*.21)], .002), 'Plastik_Tombol', -.002, .0050, .0014); kartu('Soket_Ikon', D.geser(.0064).X, xm-.0115, xm+.0115, y0+h*.52-.0133, y0+h*.52+.0133, 'Ikon_Soket')
    # tepi atas dudukan bertemu kerangka dasbor
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')): loft(f'Konsol_Pipi_{t}', [[(sx*.080, .640+d, z), (sx*.086, .655+d, z), (sx*.092, .652+d, z), (sx*.096, .60, z), (sx*.100, .52, z)] for d, z in ((.0, .625), (.004, .58), (.012, .54), (.022, .510), (.028, .47))], 'Plastik', sudut=50, uv=12.)
def gelas():
    """Dua mangkuk menyatu dengan bibir menonjol yang melingkar."""
    for (x, s), t in zip(CG, ('Kiri', 'Kanan')):
        z = ZT(s); f = lambda r, h: [(x+r*math.cos(q), s+r*math.sin(q), ZT(s+r*math.sin(q))+h) for q in FF]; loft(f'Gelas_{t}_Bibir', [f(RG+.0050, -.002), f(RG+.0046, .0018), f(RG+.0030, .0034), f(RG+.0012, .0034), f(RG-.0005, .0018), f(RG-.0012, -.002)], 'Plastik_Halus', tutup=True, sudut=50); g = lambda r, h: [(x+r*math.cos(q), s+r*math.sin(q), z+h) for q in FF]; loft(f'Gelas_{t}', [f(RG-.0010, .001), g(RG-.0025, -.02), g(RG-.0055, -.064), g(RG-.0090, -.068), g(.0005, -.068)], 'Gelap_Halus', tutup=True, sudut=40)
        q0 = g(RG-.012, -.0672); strip(f'Gelas_{t}_Alas', q0[:-1], .0022, .0008, 'Plastik', (0, 0, 1), tutup=True)
    strip('Gelas_Jembatan', [(-.024, .7225, ZT(.72)+.0045), (0, .7345, ZT(.73)+.0045), (.024, .7225, ZT(.72)+.0045)], .006, .003, 'Plastik_Halus', (0, 0, 1))
def panel():
    """Bundaran CVT: cincin krom satin, muka abu gelap, alur tuas, huruf P R N D S L di kanan."""
    x, s = TU; z = ZT(s); th = -math.degrees(math.atan2(ZT(s+.02)-ZT(s-.02), .04)); K = Bid((x, s, z), 90.-th*1.0-0.001, 0., G_); P = lambda r, h, kx=1.: [K.P(r*math.cos(q)*kx, r*math.sin(q), h) for q in FF]
    loft('Tuas_Kaki', [P(.0785, -.010), P(.0770, .004), P(.0735, .0105), P(.0700, .0120)], 'Plastik', tutup=True, sudut=50, uv=12.); loft('Tuas_Cincin', [P(.0705, .010), P(.0700, .0145), P(.0685, .0155), P(.0665, .0150), P(.0655, .0130)], 'Krom_Satin', tutup=True, sudut=40)
    al = [(-.0125, -.048), (.0085, -.048), (.0085, .044), (-.0125, .044)]; duri('Tuas_Muka', K.X, lingkar(0, 0, .0660, 72), 'Abu_Gigi', .004, .0135, .0008, [bulat(al, .003, 4), bulat([(.0125, -.050), (.0325, -.050), (.0325, .046), (.0125, .046)], .003, 4)]); duri('Tuas_Alur', K.X, al, 'Gelap', .004, .0100, .0004); loft('Tuas_Alur_Dinding', [[K.P(a, b, h) for a, b in bulat(al, .003, 4)] for h in (.0132, .004)], 'Gelap_Halus', tutup=True); duri('Tuas_Huruf_Alas', K.X, bulat([(.0125, -.050), (.0325, -.050), (.0325, .046), (.0125, .046)], .003, 4), 'Hitam_Kilap', .004, .0138, .0006); kartu('Tuas_Huruf', K.geser(.0141).X, .0130, .0320, -.0430, .0400, 'Gigi')
    # pembuka kunci tuas di kiri dan lis tepi alur
    duri('Tuas_Kunci', K.X, bulat([(-.050, -.006), (-.040, -.006), (-.040, .010), (-.050, .010)], .002), 'Plastik_Halus', .012, .0145, .0006); duri('Tuas_Kunci_Lubang', K.X, [(-.0475, -.001), (-.0425, -.001), (-.0425, .0055), (-.0475, .0055)], 'Gelap', .012, .0148, .0002)
    for t, a in (('A', -.0140), ('B', .0105)): strip(f'Tuas_Alur_Lis_{t}', [K.P(a, -.050, .0136), K.P(a, .046, .0136)], .0016, .0008, 'Krom_Satin', K.n)
    return K
def tuas(K):
    """Tuas di posisi P (paling depan): batang krom, selubung hitam, kenop besar membulat."""
    n = K.n; v = K.b; u = np.array([1., 0, 0]); A = K.P(-.002, .034, .006); ax = n*.985+v*.17; ax /= np.linalg.norm(ax); ay = np.cross(ax, u); ay = ay if ay@v > 0 else -ay; C = lambda t, w, l, k=1., m=0.: [A+ax*t+ay*m+u*w*sq(f, k)[0]+ay*l*sq(f, k)[1] for f in FF[::2]]
    loft('Tuas_Batang', [C(-.006, .0068, .0068), C(.030, .0068, .0068)], 'Krom', tutup=True, sudut=40); from .tambal import loft as lf
    H = lambda P, m: np.stack([halusi(np.array([C(*p) for p in P])[:, j], m) for j in range(36)], 1)
    loft('Tuas_Leher', H([(.026, .0105, .0115), (.028, .0125, .0140, .9), (.050, .0140, .0158, .85), (.080, .0158, .0178, .85), (.098, .0175, .0195, .85)], 24), 'Plastik_Halus', tutup=True, sudut=60, ujung=(True, False)); loft('Tuas_Kenop', H([(.098, .0178, .0200, .85), (.104, .0195, .0220, .85), (.120, .0232, .0262, .85, .001), (.140, .0262, .0290, .85, .002), (.156, .0262, .0285, .85, .002), (.170, .0232, .0245, .88, .001), (.179, .0165, .0170, .95), (.1825, .0085, .0085), (.1832, .0004, .0004)], 44), 'Kulit', tutup=True, sudut=60, uv=22.); strip('Tuas_Kenop_Garis', C(.0985, .0181, .0203, .85), .0014, .0006, 'Garis_Gelap', [np.array(p)-A-ax*.0985 for p in C(.0985, 1, 1)], tutup=True)
    # tombol pelepas di sisi pengemudi (kanan)
    b = A+ax*.146+u*.0262; duri('Tuas_Tombol', lambda a, c, h: B(*(b+ay*a+ax*c+u*h)), bulat([(-.008, -.013), (.008, -.013), (.008, .013), (-.008, .013)], .004), 'Plastik_Tombol', -.004, .0028, .0014)
def rem_tangan():
    """Rem tangan di kiri tuas, genggaman bertekstur bintik, tombol di ujung depan."""
    a, b = np.array([-.058, .975, .515]), np.array([-.058, 1.205, .470]); d = (a-b)/np.linalg.norm(a-b); up = np.cross((1, 0, 0), d); up = up if up[2] > 0 else -up; C = lambda t, w, h, m=0.: [b+d*t+np.array([1., 0, 0])*w*sq(f, .9)[0]+up*(h*sq(f, .9)[1]+m) for f in FF[::2]]; L = np.linalg.norm(a-b); H = lambda P, m: np.stack([halusi(np.array([C(*p) for p in P])[:, j], m) for j in range(36)], 1)
    loft('Rem_Tangan_Lengan', H([(-.02, .010, .012), (.03, .0115, .0135), (.085, .0120, .0140)], 12), 'Plastik_Halus', tutup=True, sudut=60, ujung=(True, True)); loft('Rem_Tangan_Genggam', H([(.080, .0125, .0145), (.086, .0150, .0170), (.12, .0158, .0182, .001), (.16, .0162, .0190, .001), (.20, .0156, .0180, .001), (L-.012, .0148, .0170), (L-.003, .0128, .0150), (L, .0100, .0115)], 40), 'Kisi_Titik', tutup=True, sudut=60, ujung=(True, True), uv=40.)
    loft('Rem_Tangan_Tombol', [C(L-.004, .0078, .0085), C(L+.012, .0076, .0083), C(L+.0145, .0062, .0068), C(L+.0150, .0004, .0004)], 'Plastik_Tombol', tutup=True, sudut=40); R = []
    for s, z, w in ((1.05, .452, .030), (1.10, .462, .032), (1.18, .470, .033), (1.24, .462, .030), (1.29, .440, .026)): R.append([(-.058+w*q[0], s, z*.0+(z-.02 if q[1] < 0 else z)+.004*q[1]) for q in (sq(f, .5) for f in FF[::3])])
    loft('Rem_Tangan_Karet', R, 'Karet', tutup=True, ujung=(True, True), sudut=60)
def belakang():
    """Bagian belakang konsol: baki dangkal dan satu tempat gelas untuk baris kedua."""
    R = []
    for s in np.r_[np.linspace(1.03, 1.50, 22), 1.515, 1.522]: e = float(mulus((s-1.49)/.035)); w = LB(s)*(1-.12*e); z = ZT(s)-.05*e; R.append([(-w-.016, s, .238), (-w-.006, s, .34), (-w, s, z-.026), (-w+.004, s, z-.008), (-w+.014, s, z), (0, s, z+.001), (w-.014, s, z), (w-.004, s, z-.008), (w, s, z-.026), (w+.006, s, .34), (w+.016, s, .238)])
    R = np.array(R); loft('Konsol_Belakang', R, 'Plastik', sudut=50, uv=12., ujung=(False, True)); X = lambda a, b, h: B(a, b, ZT(b)+h); lu = bulat([(-.012, 1.07), (.066, 1.07), (.062, 1.29), (-.012, 1.29)], .012, 5); duri('Konsol_Baki_Bibir', X, [(a+(a-.027)*.08, b+(b-1.18)*.035) for a, b in lu], 'Plastik_Halus', -.004, .0045, .0020, [lu]); duri('Konsol_Baki', X, lu, 'Gelap', -.004, .0014, .0004)
    c = (0., 1.395); f = lambda r, h: [(c[0]+r*math.cos(q), c[1]+r*math.sin(q), ZT(c[1])+h) for q in FF]; loft('Gelas_Belakang_Bibir', [f(.0455, -.003), f(.0450, .0035), f(.0425, .0058), f(.0400, .0050), f(.0392, -.001)], 'Plastik_Halus', tutup=True, sudut=50); loft('Gelas_Belakang', [f(.0395, .003), f(.0385, .0018), f(.0005, .0016)], 'Gelap', tutup=True)
def semua(): rumah(); gelas(); tuas(panel()); rem_tangan(); belakang()
