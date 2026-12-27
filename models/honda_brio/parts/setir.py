"""Setir tiga palang Brio RS, tombol, kolom, tuas wiper dan lampu, pedal. Kontur dari foto K0 pada bidang setir (lingkar luar 370 mm, miring 24 derajat)."""
import math
import bmesh, bpy, numpy as np
from .ruang import *
from .bantu import teks3d
from . import roda
F_ = 'K0'; W = Bid((.326, .8485, .924), 24., 0., F_); R_, r_ = .1850, .0150
def _cincin(t, k=1., n=22):
    # genggaman sedikit lebih tebal di pukul 10 dan 2
    tb = k*(1+.09*sum(math.exp(-((((t-g+math.pi) % math.tau)-math.pi)/.25)**2) for g in (math.radians(38), math.radians(142)))); Q = np.linspace(0, math.tau, n, endpoint=False); return [W.P(math.cos(t)*(R_-r_+r_*tb*math.cos(q)), math.sin(t)*(R_-r_+r_*tb*math.cos(q)), r_*1.12*tb*math.sin(q)) for q in Q]
def setir():
    loft('Setir_Lingkar', [_cincin(t) for t in np.linspace(0, math.tau, 145)], 'Kulit', tutup=True, uv=30., sudut=60)
    # garis lipatan lingkar di sisi dalam muka (terlihat di foto)
    T = np.linspace(0, math.tau, 145); strip('Setir_Garis_Lingkar', [W.P(math.cos(t)*(R_-r_*1.83), math.sin(t)*(R_-r_*1.83), r_*.62) for t in T[:-1]], .0012, .0004, 'Garis_Gelap', W.n, tutup=True)
    p = lambda s: W.px(uv(s)); H = W
    # palang mendatar: rangka hitam, bilah perak sayap, blok tombol
    kiri = p('1088,424 1040,432 985,446 942,470 922,500 921,520 932,548 960,572 1010,588 1068,610 1076,560 1040,470'); kanan = p('1408,432 1470,442 1530,462 1562,490 1577,520 1570,560 1535,592 1480,602 1424,616 1432,560 1448,480')
    tk = p('1032,474 1030,470 985,473 962,480 950,496 952,522 966,540 1000,548 1042,549'); tn = p('1454,488 1500,488 1524,500 1540,522 1536,540 1518,553 1450,563 1450,520')
    for n, L, B_ in (('Kiri', kiri, tk), ('Kanan', kanan, tn)):
        L = bulat(L, .006, 5); b = bulat(B_, .004, 4); duri(f'Setir_Bilah_{n}', H.X, L, 'Perak_Setir', -.010, .0075, .0050, [b], sudut=60); duri(f'Setir_Palang_{n}', H.X, [tuple(np.mean(L, 0)+(np.array(q)-np.mean(L, 0))*.96) for q in L], 'Plastik_Halus', -.022, -.006, .006); duri(f'Setir_Blok_{n}', H.X, b, 'Gelap', -.004, .0040, .0008)
    # tombol MODE di atas, VOL dan CH di bawahnya
    q = np.array(tk); x0, x1, y0, y1 = q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max(); ym = y1-(y1-y0)*.27; xm = x0+(x1-x0)*.50; e = .0007
    A = [(x0+.0135, ym+e), (x1-.0025, ym+e), (x1-.0035, y1-.0012), (x0+.0200, y1-.0012)]; Bb = [(x0+.0012, ym-e-.0115), (x0+.0012, ym-e-.0035), (x0+.0060, ym-e), (xm-e, ym-e), (xm-e, y0+.0015), (x0+.0090, y0+.0030)]; C = [(xm+e, ym-e), (x1-.0012, ym-e), (x1-.0010, y0+.0010), (xm+e, y0+.0012)]
    for n, L in (('Mode', A), ('Vol', Bb), ('Kanal', C)): duri(f'Setir_Tombol_{n}', H.X, bulat(L, .0014, 3), 'Plastik_Tombol', .002, .0070, .0012)
    w = (x1-x0); kartu('Setir_Ikon', H.geser(.0072).X, x0+w*.03, x1-w*.01, y0-.001, y1+.001, 'Ikon_Setir'); strip('Setir_Tombol_Celah_A', [H.P(x0+.003, (y0+ym)/2, .0071), H.P(x1-.002, (y0+ym)/2, .0071)], .0006, .0002, 'Garis_Gelap', H.n)
    q = np.array(tn); c = q.mean(0); duri('Setir_Blok_Kanan_Isi', H.X, bulat([tuple(c+(np.array(a)-c)*[.90, .84]) for a in tn], .004, 4), 'Plastik_Halus', .002, .0065, .0020)
    # bantalan tengah: badan lebar yang menyempit ke palang bawah, bundaran menonjol, lambang H
    bt = p('1237,392 1290,396 1340,407 1392,424 1428,452 1446,486 1448,520 1444,560 1424,600 1392,634 1364,662 1344,690 1336,730 1336,757 1240,762 1137,755 1136,730 1130,690 1108,660 1078,630 1050,590 1036,552 1034,515 1040,480 1060,448 1096,420 1150,402 1190,395'); bt = bulat(bt, .008, 4); c = np.array([0, 0.]); n = 120; q = contoh2(np.array(bt+[bt[0]]), n+1)[:-1]; a = [tuple(v) for v in q]
    # permukaan bantalan: turun di tepi, sedikit cekung menuju palang bawah
    cb = np.array(p('1237,515')[0]); hh = lambda k: .0275*(1-k**3.4)+.0075; R = [[H.P(*v, -.012) for v in q], [H.P(*v, .004) for v in q]]
    for k in (1., .985, .95, .88, .78, .66, .54, .42, .30, .16, .002): V = cb+(q-cb)*k; bw = np.clip((-.055-V[:, 1])/.055, 0, 1); R.append([H.P(*v, hh(k)*(1-.42*b)+.002*b) for v, b in zip(V, bw)])
    loft('Setir_Bantal', R, 'Kulit', tutup=True, uv=26., sudut=60); z0 = float(np.dot(np.array(R[6][30])-W.c, W.n))
    # bundaran 98 mm: undakan melingkar dengan muka sedikit cembung
    rp = .0475; nn = W.X(0, 0, 1)-W.X(0, 0, 0); bm = bmesh.new(); putar(bm, W.X(cb[0], cb[1]-.004, 0), nn, [(.020, rp*1.03), (.0335, rp*1.00), (.0345, rp*.985), (.0338, rp*.955), (.0335, rp*.93), (.0352, rp*.80), (.0362, rp*.5), (.0365, .0005)], 96, False); new_obj('Setir_Bundar', bm, 'Kulit', sharp_angle=40, box_uv_scale=26.); K = H.geser(.0362); lam = lambda a, b, h: K.X(a*1.40+cb[0], b*1.40+cb[1]+.0045, h); roda_logo('Setir_Lambang', lam)
    for q_, y, w_ in (('SRS', -.0245, .0125), ('AIRBAG', -.0300, .0220)): teks3d(f'Setir_{q_}', q_, lambda a, b, h, y=y: K.X(a+cb[0], b+cb[1]+y, h-.0004), w_, 'Kulit', .0007, font='C:/Windows/Fonts/arialbd.ttf')
    # palang bawah: dua kaki dengan sisipan berpori di tengah
    yb = p('1237,757')[0][1]; ki = p('1137,757 1136,800 1128,840 1112,862'); ka = p('1337,757 1338,800 1344,840 1360,862'); L = ki+[(ki[-1][0], -.172), (ka[-1][0], -.172)]+ka[::-1]; ls = bulat(p('1192,762 1264,762 1264,790 1258,822 1246,836 1212,836 1200,822 1192,790'), .005, 4); duri('Setir_Kaki', H.X, bulat(L, .004, 4), 'Kulit', -.012, .0125, .0050, [ls], sudut=60, box=26.); duri('Setir_Kaki_Sisipan', H.X, ls, 'Kisi_Titik', -.004, .0085, .0015, box=60.); loft('Setir_Kaki_Dinding', [[H.P(*v, h) for v in ls] for h in (.0120, .004)], 'Gelap', tutup=True); strip('Setir_Celah', [H.P(ki[0][0]-.001, yb+.0006, .0120), H.P(0+cb[0], yb-.0006, .0140), H.P(ka[0][0]+.001, yb+.0004, .0120)], .0026, .0012, 'Garis_Gelap', H.n)
    for sx, k in ((-1, 'Kiri'), (1, 'Kanan')): strip(f'Setir_Alur_{k}', halusi([H.P(cb[0]+sx*.0235, -.060, .0215), H.P(cb[0]+sx*.0200, -.085, .0165), H.P(cb[0]+sx*.0190, -.110, .0135)], 14), .0020, .0006, 'Dasbor_Gelap', H.n)
def roda_logo(nama, X):
    """Lambang H 27 mm: bingkai membulat dan huruf H melebar ke atas."""
    lu = bulat([(-.0165, -.0135), (.0165, -.0135), (.0180, .0135), (-.0180, .0135)], .0050, 6); dl = bulat([(-.0146, -.0117), (.0146, -.0117), (.0160, .0117), (-.0160, .0117)], .0040, 6); duri(nama+'_Bingkai', X, lu, 'Krom', -.002, .0030, .0010, [dl]); duri(nama+'_Dasar', X, dl, 'Plastik_Halus', -.002, .0004, .0002)
    h = [(-.0128, .0112), (-.0080, .0112), (-.0056, .0010), (-.0030, -.0006), (.0030, -.0006), (.0056, .0010), (.0080, .0112), (.0128, .0112), (.0100, -.0112), (.0052, -.0112), (.0044, -.0068), (.0024, -.0046), (-.0024, -.0046), (-.0044, -.0068), (-.0052, -.0112), (-.0100, -.0112)]; duri(nama+'_H', X, h, 'Krom', -.001, .0034, .0009)
def _batang(nm, J, rr, mat='Plastik_Halus'):
    J = halusi(np.array(J, float), 26); rr = np.stack([np.interp(np.linspace(0, 1, 26), np.linspace(0, 1, len(rr)), [q[k] for q in rr]) for k in (0, 1)], 1); T = np.gradient(J, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; R = []
    for q, t, (a, b) in zip(J, T, rr): u = np.cross(t, (0, 1, 0)); u /= np.linalg.norm(u); v = np.cross(t, u); R.append([q+u*a*np.sign(math.cos(f))*abs(math.cos(f))**.75+v*b*np.sign(math.sin(f))*abs(math.sin(f))**.75 for f in np.linspace(0, math.tau, 28, endpoint=False)])
    return loft(nm, R, mat, tutup=True, ujung=(True, True), sudut=45)
def kolom():
    d = W.n; c = W.c-d*.045; R = []
    for t, w, h, dz in ((0, .044, .040, -.004), (.015, .056, .050, -.010), (.05, .064, .058, -.016), (.11, .068, .062, -.022), (.20, .070, .062, -.028)): q = Bid(c-d*t, 24.); R.append([q.P(w*np.sign(math.cos(f))*abs(math.cos(f))**.6, dz+h*np.sign(math.sin(f))*abs(math.sin(f))**.6) for f in np.linspace(0, math.tau, 40, endpoint=False)])
    loft('Kolom_Selubung', R, 'Plastik', tutup=True, ujung=(True, True), sudut=50); bm = bmesh.new(); putar(bm, B(*(W.c-d*.050)), B(*(W.c+d))-B(*W.c), [(0, .040), (.026, .040), (.034, .034), (.034, .022), (.062, .022)], 40); new_obj('Setir_Poros', bm, 'Plastik'); bm = bmesh.new(); putar(bm, B(*W.c), B(*(W.c+d))-B(*W.c), [(.004, .0), (.004, .090), (.010, .090), (.010, 0)], 40); new_obj('Setir_Naf', bm, 'Plastik'); strip('Kolom_Celah', [Bid(c-d*t, 24.).P(0, .034-.004, 0) for t in (.0,)]+[Bid(c-d*.2, 24.).P(0, .03, 0)], .001, .0004, 'Garis_Gelap', W.b)
    D = W.geser(-.062); D.foto = 'K1'; e0, e1 = D.px(uv('713,436 1101,428')); print('ujung tuas', np.round([e0, e1], 3).tolist()); e0, e1 = (max(e0[0], -.180), e0[1]), (min(max(e1[0], .165), .180), e1[1]); ki, ka = ([D.P(sx*.050, .004), D.P(sx*.050+(e[0]-sx*.050)*.30, .004+(e[1]-.004)*.30), D.P(sx*.050+(e[0]-sx*.050)*.58, .004+(e[1]-.004)*.62), D.P(sx*.050+(e[0]-sx*.050)*.82, .004+(e[1]-.004)*.86), D.P(*e)] for sx, e in ((-1, e0), (1, e1)))
    for n, J, v in (('Kiri', ki, (.5, 1)), ('Kanan', ka, (0, .5))):
        _batang(f'Tuas_{n}', J, ((.0070, .0070), (.0080, .0085), (.0115, .0105), (.0125, .0112), (.0115, .0100))); a, b = np.array(J[2]), np.array(J[3]); m = a*.35+b*.65; t = (b-a)/np.linalg.norm(b-a); t = t if t[0] > 0 else -t; no = W.n*.94+W.b*.34; no /= np.linalg.norm(no); up = np.cross(no, t); up = up if up[2] > 0 else -up; kartu(f'Tuas_{n}_Ikon', lambda x, y, h: B(*(m+t*x+up*y+no*(.0121+h))), -.022, .022, -.010, .010, 'Ikon_Tuas', (0, v[0], 1, v[1])); e = np.array(J[4]); u = (e-np.array(J[3])); u /= np.linalg.norm(u); s_ = -1 if n == 'Kiri' else 1
        for i, q in enumerate((.18, .24)): f = np.array(J[3])*(1-q)+e*q; strip(f'Tuas_{n}_Cincin_{i+1}', [f+W.b*.0118*math.cos(z)+W.n*.0108*math.sin(z) for z in np.linspace(0, math.tau, 30, endpoint=False)], .0008, .0003, 'Garis_Gelap', [W.b*math.cos(z)+W.n*math.sin(z) for z in np.linspace(0, math.tau, 30, endpoint=False)], tutup=True)
def pedal():
    """Rem lebar berpola silang, gas tegak beralur; letak dari K0."""
    for n, s, st, th in (('Rem', '1218,1034 1368,1048 1360,1122 1218,1106', .443, 38.), ('Gas', '1482,1042 1522,1042 1538,1068 1532,1184 1478,1182', .420, 30.)):
        o = di_s(F_, s, lambda e: st); c = o.mean(0); K = Bid(c, th, 0., F_); L = bulat(K.px(uv(s)), .006, 4); q = np.array(L); print('pedal', n, c.round(3), 'mm', np.round(np.ptp(q, 0)*1e3)); duri(f'Pedal_{n}', K.X, L, 'Karet', -.007, .005, .0025); bm = bmesh.new(); x0, y0 = q.min(0)+.004; x1, y1 = q.max(0)-.004
        if n == 'Rem':
            k = int((x1-x0)/.0095)
            for i in range(k):
                for j in range(int((y1-y0)/.0095)): a, b = x0+(i+.5)*(x1-x0)/k, y0+(j+.5)*.0095; pelat(bm, K.X, [(a-.0040, b), (a, b-.0040), (a+.0040, b), (a, b+.0040)], (), .0045, .0068, .0006)
        else:
            for a in np.linspace(x0+.001, x1-.003, 5): pelat(bm, K.X, [(a-.0014, y0+.004), (a+.0014, y0+.004), (a+.0014, y1-.008), (a-.0014, y1-.008)], (), .0045, .0068, .0006)
        new_obj(f'Pedal_{n}_Alur', bm, 'Karet', sharp_angle=30); x = c[0]; strip(f'Pedal_{n}_Lengan', bulat3([K.P(0, .01, -.006), (x+.01, st-.045, c[2]+.05), (x+.012, st-.065, c[2]+.17), (x+.012, .355, c[2]+.26)], .03), .016, .008, 'Besi_Gelap', (0, 1, .2)); from .kolong import kotak as _kt; _kt(f'Pedal_{n}_Dudukan', (x-.010, x+.034), (.270, .372), (c[2]+.225, c[2]+.268), 'Besi_Gelap', .006)
    # pijakan kaki kiri pengemudi
def semua(): setir(); kolom(); pedal()
