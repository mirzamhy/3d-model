"""Dasbor Pajero Sport: bantalan, kisi angin, tiang perunggu, layar 12,6 inci, deret tombol, panel AC, tudung dan panel meter digital, laci."""
import math
import bmesh, numpy as np
from .ruang import *
from .bentuk import KACAD
S = lambda e: .800-.072*max(0, (e-.10)/.60)**1.5                                       # tepi belakang muka dasbor
L_, Y_, T_ = 'K_laci', 'K_layar', 'K_setir'
def _kurva(foto, q, ds=0.):
    """Garis mendatar foto -> fungsi tinggi z(|x|) pada s = S+ds."""
    P = di_s(foto, q, lambda e: S(e)+ds); i = np.argsort(np.abs(P[:, 0])); x = np.abs(P[i, 0]); z = P[i, 2]; H = halusi(np.c_[x, z], 60) if len(x) > 2 else np.c_[x, z]; return lambda e: float(np.interp(e, H[:, 0], H[:, 1]))
zc = _kurva(L_, '275,414 370,440 470,472 612,522 720,565 820,618 900,670 962,722', .002)                       # bibir bawah bantalan
zw = _kurva(L_, '268,458 350,470 450,490 598,531', -.012)                                          # tepi bawah bilah perunggu
zl = _kurva(L_, '262,571 420,604 560,632 700,664 830,692 945,716', -.006)                             # batas laci
zb = _kurva(L_, '312,700 370,770 470,800 600,836 1022,868', -.055)
MX = (.196, .566)                                                                              # rentang tudung meter
def _z0(x, s): return float(KACAD.f([(max(min(x, .69), -.69), s)])[0])
def _penampang(x):
    """Titik (s,z): kaki kaca depan -> puncak -> muka miring -> bibir."""
    e = abs(x); s0 = .372+.10*(e/.70)**2; h = 1.262-.018*(e/.7)**2; z1 = zc(e)+.004; s1 = S(e); a = [(s0, _z0(x, s0)-.022), (s0+.04, 1.238), (s0+.10, h-.004), (.60-.03*e, h), (s1-.085, h-.012), (s1-.050, h-(h-z1)*.30), (s1-.018, h-(h-z1)*.68), (s1-.003, z1+.014)]
    return np.vstack([halusi(a, 30), [(s1+.001, z1+.008), (s1+.001, z1+.003), (s1-.004, z1-.002), (s1-.030, z1-.005)]])
def bantal():
    PA = TG.ke(Y_, '200,291')[0][0]; print('puncak tiang', np.round(PA, 3))
    X = np.r_[np.linspace(-.715, -.114, 34)]; loft('Dasbor_Kiri', [[(x, s, z) for s, z in _penampang(x)] for x in X], 'Dasbor', uv=14., sudut=45); X = np.linspace(MX[1]-.006, .715, 10); loft('Dasbor_Kanan', [[(x, s, z) for s, z in _penampang(x)] for x in X], 'Dasbor', uv=14., sudut=45)
    R = []
    for x in np.linspace(-.116, MX[1], 34): e = abs(x); q = _penampang(x)[:24]; k = float(mulus((x-.17)/.04)); m = [(s, z) for s, z in q if s < .66]+[(.70-.03*k, 1.262), (PA[1]-.010-.05*k, PA[2]+.004+.002*k), (PA[1]+.004-.05*k, PA[2]-.004), (PA[1]+.004-.05*k, PA[2]-.012), (PA[1]-.03-.05*k, PA[2]-.016)]; R.append([(x, s, z) for s, z in contoh2(halusi(np.array(m), 40), 28)])
    loft('Dasbor_Atas_Tengah', R, 'Dasbor', uv=14., sudut=45)
    # sekat gelap di dasar kaca
    loft('Dasbor_Pangkal', [[(x, .372+.10*(x/.70)**2+d, _z0(x, .372+.10*(x/.70)**2)-.020+h) for d, h in ((-.03, .004), (0, -.004), (.012, -.004), (.016, -.014))] for x in np.linspace(-.70, .70, 40)], 'Karet', sudut=30)
    g = di_muka(L_, '456,436 540,460 615,489 750,547 880,617 984,688'); strip('Garis_Gulungan', halusi(g, 40), .0022, .0004, 'Garis_Gelap', (0, .85, .5))
    # garis tutup kantung udara dan huruf
    g = di_muka(L_, '612,231 540,300 485,362 458,412 456,436'); strip('Garis_Kantung_A', halusi(g, 30), .0018, .0005, 'Garis_Gelap', (0, .8, .6)); g = di_muka(L_, '612,231 800,236 960,240 995,246 1004,262 1000,300 992,420 985,560 984,672'); strip('Garis_Kantung_B', bulat3(g, .010, 5), .0018, .0005, 'Garis_Gelap', (0, .8, .6))
    from .bantu import teks3d
    c = di_muka(L_, '502,398')[0]; K = Bid(c, 32, 9); teks3d('Huruf_SRS', 'SRS', lambda a, b, n: K.X(a, b+.0052, n+.001), .020, 'Dasbor_Gelap', .0005, font='C:/Windows/Fonts/arialbd.ttf'); teks3d('Huruf_Airbag', 'AIRBAG', lambda a, b, n: K.X(a, b-.0040, n+.001), .026, 'Dasbor_Gelap', .0005, font='C:/Windows/Fonts/arialbd.ttf')
def di_muka(foto, q):
    """Piksel -> titik pada muka bantalan."""
    o, d = sinar(foto, uv(q)); O = []
    for e in d:
        t = np.linspace(.9, 1.45, 500); P = o+e*t[:, None]; g = np.array([p[2]-np.interp(p[1], *np.array(_penampang(p[0])[:-4]).T, right=-9) for p in P[::5]]); i = int(np.argmax(g < 0)); a, b = t[::5][max(i-1, 0)], t[::5][i]; u = g[max(i-1, 0)]/(g[max(i-1, 0)]-g[i]+1e-9) if i else 0; O.append(o+e*(a+(b-a)*np.clip(u, 0, 1)))
    return np.array(O)+[0, .0004, .0003]
def bawah():
    """Bilah perunggu, bagian kulit di bawahnya, laci; dicerminkan ke sisi pengemudi."""
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')):
        X = np.linspace(.715, .13 if sx < 0 else .14, 40); R, W, G = [], [], []
        for x in X:
            s = S(x); a, b, c, d = zc(x)-.002, zw(x), zl(x), zb(x); b = b if x > .448 else a-.004; R.append([(sx*x, s-.030, a), (sx*x, s-.020, a-.002), (sx*x, s-.014, b), (sx*x, s-.008, b-(b-c)*.25), (sx*x, s-.004, c+(b-c)*.35), (sx*x, s-.004, c+.006), (sx*x, s-.008, c+.001), (sx*x, s-.024, c-.001)]); W.append(x)
            h = c-.004-d; G.append([(sx*x, s-.024, c-.003), (sx*x, s-.012, c-.004), (sx*x, s-.007, c-.010), (sx*x, s-.010, c-h*.35), (sx*x, s-.030, c-h*.72), (sx*x, s-.050, c-h*.95), (sx*x, s-.075, d), (sx*x, s-.16, d-.004)])
        loft(f'Dasbor_Lapis_{t}', R, 'Kulit', uv=14., sudut=40); loft(f'Laci_{t}' if sx < 0 else 'Panel_Lutut', G, 'Dasbor_Gelap', uv=14., sudut=40)
        x = np.linspace(.712, .449, 26); A = np.array([(sx*q, S(q)-.010, zc(q)-.0035) for q in x]); C = np.array([(sx*q, S(q)-.010, min(zw(q), zc(q)-.0045)) for q in x]); pita2(f'Bilah_Perunggu_{t}', A, C, 'Perunggu', (0, .94, .30), t=.005, n=26, cembung=.0015, tepi=.0016)
    K = Bid(di_s(L_, '772,747', lambda e: S(e)-.008)[0], 6, 0, L_); q = K.px(uv('706,720 760,722 822,747 842,768 838,776 800,775 745,757 708,742')); duri('Laci_Gagang', K.X, bulat(q, .006), 'Dasbor_Gelap', -.010, .0035, .0012); duri('Laci_Tuas', K.X, bulat(K.px(uv('754,732 815,752 833,769 800,770 756,752')), .003), 'Plastik_Halus', .002, .0055, .0012); c = K.px(uv('727,736'))[0]; knop('Laci_Kunci', K.X, c[0], c[1], .0085, .0055, 'Plastik_Halus', 32); duri('Laci_Kunci_Celah', K.X, [(c[0]-.0045, c[1]-.0008), (c[0]+.0045, c[1]-.0008), (c[0]+.0045, c[1]+.0008), (c[0]-.0045, c[1]+.0008)], 'Gelap', .005, .0060, .0002)
def kisi_samping():
    c = di_s(L_, '395,338', lambda e: S(e)-.012)[0]; K0 = Bid(c, 24, 13, L_)
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')):
        K = K0 if sx < 0 else K0.cermin(); p = K0.px; lu = bulat(p(uv('316,284 482,293 437,398 330,366 303,342 301,310')), .010, 5); dl = bulat(p(uv('326,291 474,299 434,382 340,356 316,336 314,312')), .008, 5)
        duri(f'Kisi_{t}_Bingkai', K.X, lu, 'Perunggu', -.020, .0055, .0018, [dl]); duri(f'Kisi_{t}_Dasar', K.X, dl, 'Gelap', -.045, -.040, .001); w = [[K.P(a, b, n) for a, b in dl] for n in (.003, -.044)]; loft(f'Kisi_{t}_Dinding', w, 'Gelap_Halus', tutup=True)
        d = np.array(dl); y0, y1 = d[:, 1].min(), d[:, 1].max(); tp = lambda y, f: (lambda s: f(s) if len(s) else 0)([a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]) for a, b in zip(d, np.roll(d, -1, 0)) if (a[1]-y)*(b[1]-y) <= 0 and a[1] != b[1]])
        vana(f'Kisi_{t}_Bilah', K.X, lambda y: tp(np.clip(y, y0+.002, y1-.002), min)+.001, lambda y: tp(np.clip(y, y0+.002, y1-.002), max)-.001, y0, y1, 5, 6); a, b = p(uv('385,327'))[0]; duri(f'Kisi_{t}_Knop', K.X, [(a-.011, b-.0035), (a+.011, b-.0035), (a+.011, b+.0035), (a-.011, b+.0035)], 'Perak', -.012, .0015, .0012)
        # kisi kaca samping di atasnya
        g = [di_muka(L_, q) for q in ('430,254 535,251', '410,262 530,259', '392,267 524,269')]
        for i, q in enumerate(g): q = q*[-sx, 1, 1]; strip(f'Kisi_Embun_{t}_{i+1}', contoh2(q, 8), .0065, .0008, 'Gelap', (0, .35, .94))
# ---------- tengah ----------
TG = Prof([(.735, 1.275), (.752, 1.245), (.775, 1.20), (.800, 1.14), (.822, 1.08), (.845, 1.02), (.868, .975), (.900, .951), (.96, .937), (1.05, .919), (1.15, .899), (1.24, .881), (1.32, .866)], 160)
def _tiang(luar, dalam, n=36):
    A = np.vstack([TG.ke(f, q)[0] for f, q in luar]); C = np.vstack([TG.ke(f, q)[0] for f, q in dalam]); return halusi(A, n), halusi(C, n)
def tengah():
    # tiang perunggu: atas (muka dasbor) lalu menyusur konsol
    A, C = _tiang([(Y_, '157,291 160,380 168,480 180,580 195,690 212,760 230,800'), ('K_konsol', '302,30 330,90 358,150 370,220 374,400 378,560 383,655')], [(Y_, '186,291 194,380 208,480 224,580 246,680 272,755 300,812'), ('K_konsol', '352,30 372,80 392,130 408,200 412,300 411,400 409,560 408,650')])
    for sx, t in ((1, 'Kiri'), (-1, 'Kanan')):
        N = np.array([TG._n(int(np.argmin(np.abs(TG.p[:, 0]-a[1])+np.abs(TG.p[:, 1]-a[2])))) for a in A]); pita2(f'Tiang_Tengah_{t}', A*[sx, 1, 1], C*[sx, 1, 1], 'Perunggu', N, t=.008, n=60, cembung=.0018, tepi=.004)
        q = A*[sx, 1, 1]+N*.0080; w = C*[sx, 1, 1]+N*.0085; i = int(np.argmin(np.abs(A[:, 2]-1.018))); strip(f'Tiang_Garis_{t}', contoh2([q[i]+(w[i]-q[i])*.04, (q[i]+w[i])/2+N[i]*.0022, w[i]-(w[i]-q[i])*.04], 8), .0012, .0010, 'Garis_Gelap', N[i])
        # sisi luar tiang ke dasbor/lantai
        loft(f'Tiang_Sisi_{t}', [[a*[sx, 1, 1]+n*.004, a*[sx, 1, 1]-n*.03+[-.004*sx, 0, 0], a*[sx, 1, 1]-n*.10+[-.006*sx, 0, 0]] for a, n in zip(A[:26], N[:26])], 'Dasbor_Gelap', sudut=40)
    # panel hitam kilap
    a, _ = TG.ke(Y_, '192,300 196,340 212,450 232,560 262,680 300,790 340,855'); L = halusi(a, 30); R = [[(x*(1 if 1 else 0), p[1]-.002, p[2]) for x in np.linspace(p[0], -p[0], 9)] for p in L]; loft('Tengah_Panel', R, 'Hitam_Kilap', sudut=50, tebal=.003)
    i = int(np.argmin(abs(TG.p[:, 1]-1.030))); R = [[(x, s-.003, z-.001) for x in np.linspace(-.104, .104, 9)] for s, z in TG.p[i:int(np.argmin(abs(TG.p[:, 0]-.905)))+1]]; loft('Tengah_Panel_Bawah', R, 'Hitam_Kilap', sudut=50, tebal=.003)
    # bingkai atas perunggu tipis di atas kisi
    for sx, t in ((1, 'Kiri'), (-1, 'Kanan')):
        a, n = TG.ke(Y_, '188,296 330,284'); c, _ = TG.ke(Y_, '192,318 330,304'); pita2(f'Kisi_Tengah_Alis_{t}', a*[sx, 1, 1], c*[sx, 1, 1], 'Perunggu', n[0], t=.006, n=8, cembung=.001)
        c0 = TG.ke(Y_, '262,455')[0][0]; K0 = Bid(c0+[0, .006, 0], 18, 0, Y_); K = K0 if sx > 0 else K0.cermin(); p = K0.px; lu = bulat(p(uv('196,322 350,306 350,609 255,609 240,590')), .006); dl = bulat(p(uv('206,336 350,324 350,556 236,556 214,440')), .005); duri(f'Kisi_Tengah_{t}_Bingkai', K.X, lu, 'Plastik_Halus', -.012, .0, .0015, [dl]); duri(f'Kisi_Tengah_{t}_Dasar', K.X, dl, 'Gelap', -.050, -.045, .001); loft(f'Kisi_Tengah_{t}_Dinding', [[K.P(a, b, n) for a, b in dl] for n in (-.001, -.049)], 'Gelap_Halus', tutup=True)
        x1 = p(uv('350,440'))[0][0]; yy = [p(uv(f'230,{v}'))[0][1] for v in (556, 336)]; ex = lambda y: float(np.interp(y, [p(uv('236,556'))[0][1], p(uv('214,440'))[0][1], p(uv('206,336'))[0][1]], [p(uv('236,556'))[0][0], p(uv('214,440'))[0][0], p(uv('206,336'))[0][0]]))+.001; vana(f'Kisi_Tengah_{t}_Bilah', K.X, ex, x1, yy[0], yy[1], 8, 7); a, b = p(uv('262,434'))[0]; duri(f'Kisi_Tengah_{t}_Knop', K.X, [(a-.010, b-.0032), (a+.010, b-.0032), (a+.010, b+.0032), (a-.010, b+.0032)], 'Perak', -.012, .0015, .0012)
def layar():
    """Layar tegak 12,6 inci condong 20 derajat, berdiri lepas di depan panel."""
    c = (-.0075, .828, 1.2715); K = Bid(c, 20.4, 0, Y_); lu = K.px(uv('333,6 812,14 827,605 319,603')); w = max(a for a, b in lu)-min(a for a, b in lu); q = np.array(lu); x0, x1 = q[[0, 3], 0].mean(), q[[1, 2], 0].mean(); y0, y1 = q[[2, 3], 1].mean(), q[[0, 1], 1].mean(); L = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; print('layar rumah mm', round((x1-x0)*1e3), round((y1-y0)*1e3))
    duri('Layar_Rumah', K.X, L, 'Hitam_Kilap', -.018, .0, .0030, sr=.006); m = np.array(K.px(uv('355,22 800,28 795,580 343,570'))); a0, a1 = m[[0, 3], 0].mean(), m[[1, 2], 0].mean(); b0, b1 = m[[2, 3], 1].mean(), m[[0, 1], 1].mean(); print('muka layar mm', round((a1-a0)*1e3), round((b1-b0)*1e3)); kartu('Layar_Muka', K.X, a0, a1, b0, b1, 'Layar')
    for o in ('Layar_Muka',): import bpy; bpy.data.objects[o].location = K.X(0, 0, .0006)-K.X(0, 0, 0)
    duri('Layar_Dudukan', K.X, [(-.07, -.10), (.07, -.10), (.07, .02), (-.07, .02)], 'Plastik', -.075, -.017, .004); duri('Layar_Bibir', K.X, [(x0+.004, y0-.004), (x1-.004, y0-.004), (x1-.004, y0+.004), (x0+.004, y0+.004)], 'Hitam_Kilap', -.016, -.002, .002)
def panel():
    """Deret tombol dan panel AC pada panel hitam."""
    P, N = TG.ke(Y_, '572,650'); K = Bid(P[0]+N[0]*.0005, math.degrees(math.asin(N[0][2])), 0, Y_); p = K.px; L = np.array(p(uv('362,623 780,625 780,679 362,677'))); x0, x1, y0, y1 = L[[0, 3], 0].mean(), L[[1, 2], 0].mean(), L[[2, 3], 1].mean(), L[[0, 1], 1].mean(); R = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; duri('Tombol_Pita_Bingkai', K.X, R, 'Perak', -.004, .0022, .0008, [[(x0+.0016, y0+.0016), (x1-.0016, y0+.0016), (x1-.0016, y1-.0016), (x0+.0016, y1-.0016)]], sr=.001); kartu('Tombol_Pita', K.geser(.0014).X, x0+.0014, x1-.0014, y0+.0014, y1-.0014, 'Pita_Tombol')
    P, N = TG.ke(Y_, '572,757'); K = Bid(P[0]+N[0]*.0005, math.degrees(math.asin(N[0][2])), 0, Y_); p = K.px; L = np.array(p(uv('358,712 782,712 782,814 358,812'))); x0, x1, y0, y1 = L[[0, 3], 0].mean(), L[[1, 2], 0].mean(), L[[2, 3], 1].mean(), L[[0, 1], 1].mean(); duri('AC_Rumah', K.X, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 'Hitam_Kilap', -.004, .0016, .0010, sr=.002); kartu('AC_Layar', K.geser(.0018).X, x0+.001, x1-.001, y0+.001, y1-.001, 'AC_Muka')
    for t, u, mt in (('Kiri', '397,754', 'AC_Kiri'), ('Kanan', '744,756', 'AC_Kanan')):
        a, b = p(uv(u))[0]; r_ = .0148; n = K.X(0, 0, 1)-K.X(0, 0, 0); knop(f'AC_Knop_{t}_Alas', K.X, a, b, r_*1.10, .004, 'Hitam_Kilap'); bm = bmesh.new(); putar(bm, K.X(a, b, .003), n, [(0, r_), (.013, r_*.97), (.0148, r_*.93), (.0150, r_*.86), (.0138, r_*.80)], 72); new_obj(f'AC_Knop_{t}', bm, 'Krom_Satin', sharp_angle=40); bm = bmesh.new()
        for i in range(48): f = i/48*math.tau; Q = lambda x, y, h, f=f: K.X(a+(r_*.985+h)*math.cos(f)-x*math.sin(f), b+(r_*.985+h)*math.sin(f)+x*math.cos(f), .003+y); pelat(bm, Q, [(-.00045, .001), (.00045, .001), (.00045, .012), (-.00045, .012)], (), -.0004, .0006, .0002)
        new_obj(f'AC_Knop_{t}_Gerigi', bm, 'Krom_Satin', sharp_angle=30); kartu(f'AC_Knop_{t}_Muka', K.geser(.0170).X, a-r_*.80, a+r_*.80, b-r_*.80, b+r_*.80, mt); duri(f'AC_Knop_{t}_Kaca', K.X, lingkar(a, b, r_*.81, 40), 'Hitam_Kilap', .010, .0168, .0003)
def meter():
    """Tudung meter dan panel instrumen digital."""
    V = Bid((.3805, .748, 1.185), 22., 0., T_); p = V.px; lu = [tuple(q) for q in p(uv('112,298 125,268 160,228 220,185 300,160 420,146 540,152 640,182 690,222 722,290 740,370 748,440 742,470 700,520 200,520 150,478 118,420 106,350'))]; dl = p(uv('128,320 140,290 175,250 235,210 320,186 430,176 540,180 625,202 668,238 698,300 714,370 720,425 712,452 680,490 210,490 168,458 138,410 124,360')); lu, dl = bulat(lu, .02, 4), bulat(dl, .02, 4); n = 90
    def rap(L): q = np.array(L+[L[0]]); return contoh2(q, n+1)[:-1]
    lu, dl = rap(lu), rap(dl); duri('Tudung_Muka', V.X, [tuple(q) for q in lu], 'Dasbor', -.006, .005, .004, [[tuple(q) for q in dl]], box=14.)
    c = lu.mean(0); sk = lambda k, d, dz: [np.array(V.P(*(c+(q-c)*k), -.004))+[0, -d, dz*(1 if q[1] > c[1]-.03 else -.2)] for q in lu]; loft('Tudung_Kulit', [sk(1, 0, 0), sk(1.012, .02, .003), sk(1.015, .07, .000), sk(1.0, .15, -.010), sk(.95, .22, -.030)], 'Dasbor', tutup=True, uv=14., sudut=60)
    M = Bid((.3770, .608, 1.144), 14., 0., T_); cd = dl.mean(0); de = [M.P(*((np.array(q)-cd)*[1.0, .90]), .001) for q in dl]; w = [np.array(V.P(*q, .001)) for q in dl]; loft('Tudung_Dalam', [w, [a*.5+np.array(b)*.5 for a, b in zip(w, de)], de], 'Gelap_Halus', tutup=True, sudut=60)
    kartu('Meter_Muka', M.X, -.175, .175, -.056, .075, 'Meter', (0, 19/150, 1, 1)); duri('Meter_Kaca', M.X, [tuple((np.array(q)-cd)*[1.01, .92]) for q in dl], 'Lensa', .0025, .0032, .0003); bm = bmesh.new(); a, b = p(uv('703,404'))[0]; knop('Meter_Tombol', V.X, a, b, .0058, .0135, 'Plastik_Tombol', 28)
def semua(): bantal(); bawah(); kisi_samping(); tengah(); layar(); panel(); meter()
