"""Setir tiga palang HR-V RS, tombol, tuas pindah gigi, kolom, tuas wiper dan lampu, pedal.
Bidang lingkar dicocokkan ke tiga foto (miring 22,7 derajat, lingkar luar 372 mm). Kontur dibaca dari K1; mobil di foto itu setir kiri dan fotonya dicermin, jadi sumbu a dibalik."""
import math
import bmesh, bpy, numpy as np
from .ruang import *
from .bantu import teks3d
W = Bid((.372, .780, .937), 22.7, 0., 'K0'); W1 = Bid((.3707, .788, .9361), 20.87, 0., 'K1'); R_, r_ = .1860, .0157
def p1(s, h=0., balik=True):
    """Piksel potongan K1 -> (a,b) pada bidang lingkar, ketinggian h."""
    q = np.array(W1.geser(h).px(uv(s)*.6929+[1190., 380.]))@_PUTAR; q[:, 0] *= -1 if balik else 1; return [tuple(v) for v in q]
_PUTAR = np.eye(2)
def _lurus_setir():
    """Setir di K1 sedikit berputar: ratakan memakai pusat bilah kiri dan kanan."""
    global _PUTAR; a, b = np.mean(p1('190,634 326,627 320,678 200,671', 0, False), 0), np.mean(p1('1108,666 946,663 943,722 1106,722', 0, False), 0); t = math.atan2(b[1]-a[1], b[0]-a[0]); _PUTAR = np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]]); print('putar setir K1', round(math.degrees(t), 2))
_lurus_setir()
def _belah(P, n, d):
    """Potong poligon: sisakan bagian P.n >= d."""
    o = []
    for a, b in zip(P, P[1:]+P[:1]):
        u, v = np.dot(a, n)-d, np.dot(b, n)-d
        if u >= 0: o.append(tuple(a))
        if u*v < 0: t = u/(u-v); o.append((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t))
    return o
def _tebal(t): return 1+.07*sum(math.exp(-((((t-g+math.pi) % math.tau)-math.pi)/.28)**2) for g in (math.radians(28), math.radians(152)))
def _kulit(t, q, e=0.):
    tb = _tebal(t); f = R_-r_+(r_*tb+e)*math.cos(q)-r_*(tb-1); c, s = math.cos(t), math.sin(t); return W.P(c*f, s*f, (r_*1.10*tb+e)*math.sin(q)), W.a*c*math.cos(q)+W.b*s*math.cos(q)+W.n*math.sin(q)
def setir():
    H = W; Q = np.linspace(0, math.tau, 24, endpoint=False); loft('Setir_Lingkar', [[_kulit(t, q)[0] for q in Q] for t in np.linspace(0, math.tau, 161)], 'Kulit', tutup=True, uv=30., sudut=60)
    # jahitan merah ganda di sisi dalam lingkar, berhenti di palang; sambungan kulit di empat tempat
    for n, a, b in (('Atas', 6, 174), ('Kiri', 196, 247), ('Kanan', 293, 344)):
        T = np.radians(np.linspace(a, b, 120 if n == 'Atas' else 46))
        for i, q in enumerate((2.58, 2.78)): D = [_kulit(t, q, .0002) for t in T]; jahit(f'Setir_Jahitan_{n}_{i+1}', [d[0] for d in D], [d[1] for d in D], 'Jahitan_Merah', w=.0011, p=.0046, jarak=.0062, t=.0008)
        D = [_kulit(t, 2.68, 0) for t in T]; strip(f'Setir_Lipatan_{n}', [d[0] for d in D], .0011, .0003, 'Garis_Gelap', [d[1] for d in D])
    for i, x in enumerate(p1('228,225 1145,205 143,1085 1090,1205')): t = math.atan2(x[1], x[0]); D = [_kulit(t, q, .0001) for q in np.linspace(-1.2, 3.6, 40)]; strip(f'Setir_Sambungan_{i+1}', [d[0] for d in D], .0013, .0004, 'Garis_Gelap', [d[1] for d in D])
    # rumah tengah: bilah sayap dan cincin di sekeliling bantalan airbag
    L = p1('300,552 400,537 470,523 560,512 640,508 740,512 860,529 980,559 1105,592 1175,640 1180,720 1168,790 1100,800 935,800 922,850 885,910 820,972 720,1006 620,1010 520,985 440,938 380,868 345,790 335,752 170,732 140,700 135,640 160,582'); duri('Setir_Rumah', H.X, bulat(L, .008, 5), 'Plastik_Halus', -.020, .0020, .0060, sudut=60)
    # sayap kulit: mengalir dari lingkar ke rumah tengah
    for n, at, bw in (('Kiri', '1212,610 1160,597 1105,588 1040,572 980,557 895,533', '1212,720 1160,640 1100,604 1040,593 980,585 905,577'), ('Kanan', '85,610 150,580 215,564 300,550 350,541 405,532', '85,720 145,622 200,584 260,574 320,567 392,558')):
        A, C = halusi(np.array(p1(at)), 34), halusi(np.array(p1(bw)), 34); R = []
        for i, (a, c) in enumerate(zip(A, C)): u = i/33; e = (1-u)**2; t = float(mulus((1-u)/.30)); f = lambda k: a*(1-k)+c*k; R.append([H.P(*f(.06), -.016), H.P(*f(-.03), -.004+.004*e), H.P(*f(.06), -.002+.0065*t+.0050*e), H.P(*f(.28), .0002+.0076*t+.0045*e), H.P(*f(.62), .0005+.0080*t+.0040*e), H.P(*f(.92), .0004+.0070*t+.0030*e), H.P(*f(1.), .0030*t-.001)])
        k = 14; loft(f'Setir_Sayap_{n}', R[:k], 'Kulit', uv=26., sudut=60); loft(f'Setir_Sayap_Dalam_{n}', R[k-1:], 'Plastik_Halus', sudut=60); strip(f'Setir_Sayap_Celah_{n}', [np.array(p)+H.n*.0001 for p in R[k-1][1:]], .0012, .0004, 'Garis_Gelap', H.n)
    blok(H); bantal(H); kaki(H)
def blok(H):
    """Dua blok tombol hitam mengilap: baris atas, bilah abu di tengah, baris bawah; roda gulir dan deret telepon di kiri."""
    for n, s, sb in (('Kiri', '917,580 1040,593 1130,613 1153,650 1167,720 1167,772 1140,794 1040,800 932,797 944,690 936,620', '946,663 1108,666 1116,690 1106,722 943,722'), ('Kanan', '384,560 230,579 176,592 152,640 145,700 151,718 170,729 332,749 327,690 338,620', '190,634 326,627 320,678 200,671 188,655')):
        L = bulat(p1(s, .005), .005, 4); q = np.array(L); c = q.mean(0); x0, y0 = q.min(0); x1, y1 = q.max(0); w, h = x1-x0, y1-y0; duri(f'Setir_Blok_{n}', H.X, L, 'Hitam_Kilap', -.012, .0068, .0014)
        bar = bulat(p1(sb, .009), .0025, 4); by0, by1 = min(v[1] for v in bar), max(v[1] for v in bar); duri(f'Setir_Bilah_{n}', H.X, bar, 'Trim_Gelap', .004, .0098, .0012); xm = x0+w*.52; T = [tuple(v) for v in c+(q-c)*[.90, .87]]
        for nm, ya, yb in (('Atas', by1+.0010, 9.), ('Bawah', -9., by0-.0010)):
            for i, (xa, xb) in enumerate(((-9., xm-.0005), (xm+.0005, 9.))):
                P = _belah(_belah(_belah(_belah(T, (1, 0), xa), (-1, 0), -xb), (0, 1), ya), (0, -1), -yb)
                if len(P) > 2: duri(f'Setir_Tombol_{n}_{nm}_{i+1}', H.X, bulat(P, .0009, 3), 'Hitam_Kilap', .004, .0082, .0008)
        kartu(f'Setir_Ikon_{n}', H.geser(.0101).X, x0, x1, y0, y1, f'Ikon_Setir_{n}')
        if n == 'Kanan': continue
        g = np.array(p1('1010,668 1064,712', .010)); m = g.mean(0); wr, hr = np.abs(np.ptp(g, 0)); R = []
        for a in np.linspace(-wr/2, wr/2, 9): kx = 1-.10*(abs(a)/(wr/2))**4; R.append([H.P(m[0]+a, m[1]+kx*hr/2*math.sin(t)*(1 if i % 2 else .97), .0062+kx*.0066*math.cos(t)*(1 if i % 2 else .94)) for i, t in enumerate(np.linspace(-1.6, 1.6, 41))])
        loft('Setir_Gulir', R, 'Perak_Gelap', sudut=20); duri('Setir_Gulir_Rumah', H.X, bulat([(m[0]+a*wr*.60, m[1]+b*hr*.56) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .0014, 4), 'Gelap', .004, .0100, .0004)
        t3 = bulat(p1('934,804 1118,793 1092,834 1060,853 886,879 910,850'), .0022, 4); duri('Setir_Telepon', H.X, t3, 'Trim_Gelap', -.010, .0040, .0014); q = np.array(t3)
        for i, s in enumerate(('980,802 984,866', '1035,797 1042,857')): u, v = p1(s); strip(f'Setir_Telepon_Celah_{i+1}', [H.P(*u, .0040), H.P(*v, .0040)], .0011, .0003, 'Garis_Gelap', H.n)
        kartu('Setir_Telepon_Ikon', H.geser(.0044).X, q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max(), 'Ikon_Telepon')
    D = Bid(W.c-W.n*.034, 22.7)      # tuas pindah gigi (deselerasi) di balik palang
    for sx, n in ((-1, 'Kiri'), (1, 'Kanan')): duri(f'Setir_Pindah_{n}', D.X, bulat([(sx*x, y) for x, y in ((.078, .000), (.112, .012), (.142, .004), (.143, -.018), (.134, -.040), (.120, -.043), (.112, -.026), (.080, -.020))], .006, 5), 'Perak_Gelap', -.0025, .0025, .0014); duri(f'Setir_Pindah_Tangkai_{n}', D.X, [(sx*x, y) for x, y in ((.072, -.017), (.094, -.017), (.094, -.003), (.072, -.003))], 'Perak_Gelap', -.0015, .0200, .001)
def bantal(H):
    """Bantalan airbag: kubah berkontur tameng, garis lingkar, lambang H, tulisan SRS AIRBAG."""
    bt = bulat(p1('470,540 422,600 396,680 395,760 420,850 470,915 540,953 640,964 740,949 820,905 864,840 881,740 871,660 830,585 770,540 700,514 620,507 530,513', .006), .012, 5); q = contoh2(np.array(bt+[bt[0]]), 145)[:-1]; em = np.mean(p1('512,615 690,615 690,768 512,768', .022), 0); cb = em+[0, -.004]; hh = lambda k: -.004+.0245*(1-k**5.0)**.62
    print('lambang setir', em.round(4)); R = [[H.P(*v, -.010) for v in q]]+[[H.P(*(cb+(v-cb)*k), hh(k)) for v in q] for k in (1., .996, .985, .965, .935, .89, .82, .72, .60, .46, .32, .16, .002)]; loft('Setir_Bantal', R, 'Kulit', tutup=True, uv=26., sudut=60)
    D = q-cb; A = np.arctan2(D[:, 1], D[:, 0]); O = np.argsort(A); rad = np.linalg.norm(D, axis=1)
    def at(x, y, e=0.): d = np.array([x, y])-cb; k = np.linalg.norm(d)/np.interp(math.atan2(d[1], d[0]), A[O], rad[O], period=math.tau); return H.P(x, y, hh(min(k, 1))+e)
    cl = np.mean(p1('605,530 605,882 428,705 780,705', .019), 0); rl = .0495; T = np.linspace(0, math.tau, 97)[:-1]; strip('Setir_Bantal_Lingkar', [at(cl[0]+rl*math.cos(t), cl[1]+rl*math.sin(t), -.0002) for t in T], .0015, .0007, 'Kulit', H.n, tutup=True); strip('Setir_Bantal_Alur', [at(cl[0]+(rl+.0014)*math.cos(t), cl[1]+(rl+.0014)*math.sin(t)) for t in T], .0011, .0002, 'Garis_Gelap', H.n, tutup=True)
    K = H.geser(hh(0)-.0004); lambang('Setir_Lambang', lambda a, b, h: K.X(a+em[0], b+em[1], h))
    for s, y, w_ in (('SRS', -.0350, .0185), ('AIRBAG', -.0425, .0235)): teks3d(f'Setir_{s}', s, lambda a, b, h, y=y: B(*at(a+em[0], b+em[1]+y, h-.0002)), w_, 'Kulit', .0008, font='C:/Windows/Fonts/arialbd.ttf')
def kaki(H):
    """Palang bawah berbentuk U hitam mengilap dengan lubang tembus dan alur dalam."""
    L = p1('462,930 440,1000 433,1060 440,1190 460,1246 492,1271 560,1283 650,1281 682,1256 730,1180 800,1062 862,985 800,960 640,985'); lb = p1('566,1000 545,1100 552,1178 572,1195 638,1195 664,1165 692,1080 702,1000'); lb = bulat(lb, .004, 4); na = lambda b: .0135*float(mulus((-.128-b)/.026)); XK = lambda a, b, h: H.X(a, b, h+(na(b) if h > 0 else 0)); duri('Setir_Kaki', XK, [tuple(v) for v in contoh2(np.array(bulat(L, .008, 5)+[bulat(L, .008, 5)[0]]), 90)[:-1]], 'Hitam_Kilap', -.016, .0060, .0050, [lb], sudut=60)
    al = halusi(np.array(p1('520,1060 502,1120 506,1188 542,1217 638,1217 680,1186 712,1110 735,1040', .006)), 40); strip('Setir_Kaki_Alur', [H.P(*v, .0052+na(v[1])) for v in al], .0030, .0013, 'Hitam_Kilap', H.n)
    loft('Setir_Kaki_Dinding', [[H.P(*v, h) for v in lb] for h in (.0020, -.015)], 'Gelap', tutup=True)
def lambang(nama, X):
    """Lambang H 56 x 45 mm: bingkai krom membulat dan huruf H melebar ke atas."""
    f = lambda a, b, r, k=1.: bulat([(-a*.95, -b), (a*.95, -b), (a*1.04, b), (-a*1.04, b)], r, 8); lu, dl = f(.0272, .0225, .0085), f(.0243, .0196, .0066); duri(nama+'_Bingkai', X, lu, 'Krom', -.002, .0034, .0011, [dl]); duri(nama+'_Dasar', X, dl, 'Plastik_Halus', -.002, .0002, .0001)
    h = [(-.0205, .0190), (-.0128, .0190), (-.0088, .0022), (-.0048, -.0004), (.0048, -.0004), (.0088, .0022), (.0128, .0190), (.0205, .0190), (.0166, -.0190), (.0082, -.0190), (.0070, -.0118), (.0038, -.0080), (-.0038, -.0080), (-.0070, -.0118), (-.0082, -.0190), (-.0166, -.0190)]; duri(nama+'_H', X, h, 'Krom', -.001, .0040, .0013)
def _batang(nm, J, rr, mat='Plastik_Halus'):
    J = halusi(np.array(J, float), 26); rr = np.stack([np.interp(np.linspace(0, 1, 26), np.linspace(0, 1, len(rr)), [q[k] for q in rr]) for k in (0, 1)], 1); T = np.gradient(J, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; R = []
    for q, t, (a, b) in zip(J, T, rr): u = np.cross(t, (0, 1, 0)); u /= np.linalg.norm(u); v = np.cross(t, u); R.append([q+u*a*np.sign(math.cos(f))*abs(math.cos(f))**.75+v*b*np.sign(math.sin(f))*abs(math.sin(f))**.75 for f in np.linspace(0, math.tau, 28, endpoint=False)])
    return loft(nm, R, mat, tutup=True, ujung=(True, True), sudut=45)
def kolom():
    d = W.n; c = W.c-d*.045; R = []
    for t, w, h, dz in ((0, .044, .040, -.004), (.015, .056, .050, -.010), (.05, .064, .058, -.016), (.11, .068, .062, -.022), (.20, .070, .062, -.028)): q = Bid(c-d*t, 22.7); R.append([q.P(w*np.sign(math.cos(f))*abs(math.cos(f))**.6, dz+h*np.sign(math.sin(f))*abs(math.sin(f))**.6) for f in np.linspace(0, math.tau, 40, endpoint=False)])
    loft('Kolom_Selubung', R, 'Plastik', tutup=True, ujung=(True, True), sudut=50); bm = bmesh.new(); putar(bm, B(*(W.c-d*.050)), B(*(W.c+d))-B(*W.c), [(0, .040), (.026, .040), (.034, .034), (.034, .022), (.062, .022)], 40); new_obj('Setir_Poros', bm, 'Plastik'); bm = bmesh.new(); putar(bm, B(*W.c), B(*(W.c+d))-B(*W.c), [(-.022, .0), (-.022, .052), (-.012, .052), (-.012, 0)], 40); new_obj('Setir_Naf', bm, 'Plastik'); strip('Kolom_Celah', [Bid(c-d*t, 22.7).P(0, .034-.004, 0) for t in (.0,)]+[Bid(c-d*.2, 22.7).P(0, .03, 0)], .001, .0004, 'Garis_Gelap', W.b)
    D = Bid((.372, .776, .940), 20.9, 0, 'K2').geser(-.060); print('ujung tuas K2', np.round(D.px(uv('1768,655 1650,700')), 3).tolist()); D = W.geser(-.060); e0, e1 = (-.204, .045), (.209, .066); ki, ka = ([D.P(sx*.050, .004), D.P(sx*.050+(e[0]-sx*.050)*.30, .004+(e[1]-.004)*.30), D.P(sx*.050+(e[0]-sx*.050)*.58, .004+(e[1]-.004)*.62), D.P(sx*.050+(e[0]-sx*.050)*.82, .004+(e[1]-.004)*.86), D.P(*e)] for sx, e in ((-1, e0), (1, e1)))
    for n, J, v in (('Kiri', ki, (.5, 1)), ('Kanan', ka, (0, .5))):
        _batang(f'Tuas_{n}', J, ((.0070, .0070), (.0080, .0085), (.0115, .0105), (.0125, .0112), (.0115, .0100))); a, b = np.array(J[2]), np.array(J[3]); m = a*.35+b*.65; t = (b-a)/np.linalg.norm(b-a); t = t if t[0] > 0 else -t; no = W.n*.94+W.b*.34; no /= np.linalg.norm(no); up = np.cross(no, t); up = up if up[2] > 0 else -up; kartu(f'Tuas_{n}_Ikon', lambda x, y, h: B(*(m+t*x+up*y+no*(.0121+h))), -.022, .022, -.010, .010, 'Ikon_Tuas', (0, v[0], 1, v[1])); e = np.array(J[4]); u = (e-np.array(J[3])); u /= np.linalg.norm(u); s_ = -1 if n == 'Kiri' else 1
        for i, q in enumerate((.18, .24)): f = np.array(J[3])*(1-q)+e*q; strip(f'Tuas_{n}_Cincin_{i+1}', [f+W.b*.0118*math.cos(z)+W.n*.0108*math.sin(z) for z in np.linspace(0, math.tau, 30, endpoint=False)], .0008, .0003, 'Garis_Gelap', [W.b*math.cos(z)+W.n*math.sin(z) for z in np.linspace(0, math.tau, 30, endpoint=False)], tutup=True)
def pedal():
    """Rem lebar berpola silang, gas tegak beralur, pijakan kaki kiri; kontur dari K0 dan K2."""
    from .kolong import kotak as _kt
    for n, s, st, th in (('Rem', '1812,1372 1964,1374 1960,1472 1838,1476 1820,1440', .300, 34.), ('Gas', '2043,1377 2098,1375 2106,1497 2052,1496', .285, 28.)):
        o = di_s('K0', s, lambda e: st); c = o.mean(0); K = Bid(c, th, 0., 'K0'); L = bulat(K.px(uv(s)), .006, 4); q = np.array(L); print('pedal', n, c.round(3), 'mm', np.round(np.ptp(q, 0)*1e3)); duri(f'Pedal_{n}', K.X, L, 'Karet', -.007, .005, .0025); bm = bmesh.new(); x0, y0 = q.min(0)+.004; x1, y1 = q.max(0)-.004
        if n == 'Rem':
            k = int((x1-x0)/.0095)
            for i in range(1, k-1):
                for j in range(int((y1-y0)/.0095)): a, b = x0+(i+.5)*(x1-x0)/k, y0+(j+.5)*.0095; pelat(bm, K.X, [(a-.0040, b), (a, b-.0040), (a+.0040, b), (a, b+.0040)], (), .0045, .0068, .0006)
        else:
            for a in np.linspace(x0+.003, x1-.003, 5): pelat(bm, K.X, [(a-.0014, y0+.006), (a+.0014, y0+.006), (a+.0014, y1-.006), (a-.0014, y1-.006)], (), .0045, .0068, .0006)
        new_obj(f'Pedal_{n}_Alur', bm, 'Karet', sharp_angle=30); x = c[0]; strip(f'Pedal_{n}_Lengan', bulat3([K.P(0, .01, -.006), (x+.01, st-.040, c[2]+.05), (x+.012, st-.055, c[2]+.15), (x+.012, st-.030, c[2]+.24)], .03), .016, .008, 'Besi_Gelap', (0, 1, .2)); _kt(f'Pedal_{n}_Dudukan', (x-.010, x+.034), (.060, st+.010), (c[2]+.215, c[2]+.255), 'Besi_Gelap', .006)
def semua(): setir(); kolom(); pedal()
