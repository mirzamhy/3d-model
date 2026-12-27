"""Setir tiga palang, tombol, dayung pemindah gigi, kolom, tangkai saklar, pedal; kontur dari K_setir, bidang setir hasil pencocokan lingkaran 380 mm."""
import math
import bmesh, numpy as np
from .ruang import *
from .bantu import cekung, teks3d


F_ = 'K_setir'; R_ = .190; W = Bid((.3838, .9238, 1.1754), 26.9, 0., F_); r_ = .0165
def lambang3(nama, X, t, mat, tb=.0025):
    """Tiga belah ketupat; t = tinggi total."""
    u = t/1.7320508                                                              # sisi belah ketupat
    for i, a in enumerate((90, 210, 330)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); q = [(0, 0), (.5*u, .288675*u*1.0), (u, 0), (.5*u, -.288675*u)]; L = [((x*.985+.012*u)*c-y*s, (x*.985+.012*u)*s+y*c) for x, y in q]; duri(f'{nama}_{i+1}', X, L, mat, -.001, tb, tb*.35)
def setir():
    N = 144; tb = lambda t: 1+.10*sum(math.exp(-((((t-g+math.pi) % math.tau)-math.pi)/.22)**2) for g in (math.radians(12), math.radians(168))); Q = np.linspace(0, math.tau, 22, endpoint=False); cin = lambda t, k=1.: [W.P(math.cos(t)*(R_-r_+r_*k*tb(t)*math.cos(q)), math.sin(t)*(R_-r_+r_*k*tb(t)*math.cos(q)), r_*1.08*k*tb(t)*math.sin(q)) for q in Q]
    # empat ruas: kulit polos atas dan bawah, kulit berpori kiri dan kanan
    a1, a2 = math.radians(48), math.radians(132); b1, b2 = math.radians(213), math.radians(327)
    for n, p, q, m in (('Atas', a1, a2, 'Kulit'), ('Kiri', a2, b1, 'Kulit_Pori'), ('Bawah', b1, b2, 'Kulit'), ('Kanan', b2-math.tau, a1, 'Kulit_Pori')): loft(f'Setir_Lingkar_{n}', [cin(t) for t in np.linspace(p, q, int(abs(q-p)/math.tau*N)+2)], m, tutup=True, uv=28. if 'Pori' in m else 34., sudut=60)
    for i, t in enumerate((a1, a2, b1, b2)): loft(f'Setir_Sambungan_{i+1}', [cin(t+d, k) for d, k in ((-.004, 1.0), (-.0015, 1.006), (.0015, 1.006), (.004, 1.0))], 'Garis_Gelap', tutup=True)
    # jahitan di sisi dalam lingkar
    T = np.linspace(a1+.02, a2-.02, 120); T2 = [np.linspace(a2+.02, math.radians(163), 50), np.linspace(math.radians(17), a1-.02, 50), np.linspace(math.radians(198), b1-.01, 26), np.linspace(b2+.01, math.radians(342), 26)]
    for i, t in enumerate([T]+T2):
        for j, k in enumerate((-.0014, .0014)): J = [W.P(math.cos(x)*(R_-r_*2.02*1.0-.0+r_*(1-tb(x))), math.sin(x)*(R_-r_*2.02+r_*(1-tb(x))), k+.004) for x in t]; jahit(f'Setir_Jahitan_{i+1}{"ab"[j]}', J, [W.a*-math.cos(x)+W.b*-math.sin(x) for x in t], 'Jahitan', w=.0009, p=.0034, jarak=.0052)
    p = W.px; H = W.geser(.0)
    # palang mendatar: badan plastik + blok tombol hitam kilap + lis perak
    duri('Setir_Palang_Kiri', H.X, bulat(p(uv('285,470 380,462 470,452 500,470 505,620 470,618 300,622 262,600 240,520')), .010), 'Plastik_Halus', -.020, -.001, .004); duri('Setir_Palang_Kanan', H.X, bulat(p(uv('735,432 800,430 890,440 935,450 962,470 965,520 930,560 780,592 745,600 720,560')), .010), 'Plastik_Halus', -.020, -.001, .004)
    kl = p(uv('307,505 440,494 452,498 466,612 330,610 312,585')); kn = p(uv('752,466 880,453 912,455 934,518 928,540 795,562 775,560')); duri('Setir_Blok_Kiri', H.X, bulat(kl, .003), 'Hitam_Kilap', -.004, .0045, .0014); duri('Setir_Blok_Kanan', H.X, bulat(kn, .003), 'Hitam_Kilap', -.004, .0045, .0014)
    for n, L in (('Bulat_K', '317,512 340,510 344,572 320,570'), ('Arah', '347,510 446,501 452,566 351,571'), ('Med_1', '320,582 351,582 354,603 326,603'), ('Med_2', '355,582 389,582 391,603 358,603'), ('Med_3', '393,582 424,581 427,603 395,603'), ('Med_4', '428,581 452,580 457,603 431,603'), ('Res', '768,472 872,462 884,512 782,524'), ('Jarak', '876,461 906,459 926,508 890,512'), ('Tel_1', '786,540 818,537 822,556 794,560'), ('Tel_2', '821,537 856,533 860,552 825,556'), ('Tel_3', '859,533 890,529 896,547 863,552'), ('Tel_4', '893,528 928,523 928,538 898,547')): duri(f'Setir_Tombol_{n}', H.X, bulat(p(uv(L)), .0016), 'Plastik_Tombol', .003, .0062, .0010)
    duri('Setir_Tombol_Enter', H.X, bulat(p(uv('377,530 416,527 418,551 379,553')), .0014), 'Plastik_Tombol', .005, .0082, .0012); duri('Setir_Tombol_Cancel', H.X, bulat(p(uv('806,489 850,484 852,503 808,508')), .0014), 'Plastik_Tombol', .005, .0082, .0012)
    # ikon: tekstur 66x88 mm; atas = kiri, bawah = kanan
    def ikon(n, P0, P1, P2, v0, v1):
        a, b, c = [np.array(q) for q in p(uv(f'{P0} {P1} {P2}'))]; ex, ey = b-a, c-a; kartu(n, lambda x, y, h: H.X(*(a+ex*x+ey*y), .0086+h), 0, 1, 0, 1, 'Ikon_Setir', (0, v0, 1, v1))
    ikon('Setir_Ikon_Kiri', '313,611', '462,608', '309,503', .5, 1); ikon('Setir_Ikon_Kanan', '782,564', '938,543', '752,459', 0, .5)
    for n, L in (('Kiri', '308,614 330,613 474,614 477,626 330,625 309,622'), ('Kanan', '776,572 860,560 935,541 935,552 862,572 778,585')): duri(f'Setir_Lis_{n}', H.X, p(uv(L)), 'Perak', -.004, .0035, .0012)
    # palang bawah: satu rangka perunggu berongga, rongga berkisi di tengah
    lu = bulat([(-.064, -.050), (.064, -.050), (.0535, -.080), (.0475, -.179), (-.0475, -.179), (-.0535, -.080)], .003); dl = bulat([(-.0215, -.080), (.0215, -.080), (.0205, -.168), (-.0205, -.168)], .002); duri('Setir_Kaki', H.X, lu, 'Perunggu', -.014, .0085, .0032, [dl]); loft('Setir_Rongga_Dinding', [[H.P(a*k, -.124+(b+.124)*k, n) for a, b in dl] for n, k in ((.0070, 1), (-.016, .86))], 'Perunggu_Gelap', tutup=True); duri('Setir_Rongga', H.X, [(-.022, -.080), (.022, -.080), (.021, -.170), (-.021, -.170)], 'Plastik', -.020, -.015, .001); ki = [(-.0130, -.112), (.0130, -.112), (.0125, -.147), (-.0125, -.147)]; duri('Setir_Rongga_Kisi', H.X, bulat(ki, .003), 'Kisi_Titik', -.0152, -.0135, .0004, box=30.); duri('Setir_Rongga_Bibir', H.X, bulat([(a*1.09, -.1295+(b+.1295)*1.07) for a, b in ki], .003), 'Hitam_Kilap', -.0152, -.0126, .0006, [bulat(ki, .003)])
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')): strip(f'Setir_Kaki_Alur_{t}', [H.P(sx*.0255, -.084, .0086), H.P(sx*.0250, -.176, .0086)], .0011, .0004, 'Garis_Gelap', H.n)
    # bantalan bundar
    rp = .0705; yb = -.022; bm = bmesh.new(); n = W.X(0, 0, 1)-W.X(0, 0, 0); o = lambda h: W.X(0, yb, h); putar(bm, o(-.030), n, [(0, .050), (.004, .058), (.020, rp*.99), (.036, rp), (.046, rp*.985), (.0525, rp*.955), (.0555, rp*.90), (.0565, rp*.80), (.0560, rp*.665), (.0545, rp*.655), (.0545, rp*.640), (.0565, rp*.630), (.0590, rp*.55), (.0600, rp*.3), (.0602, .0005)], 96, False); new_obj('Setir_Bantal', bm, 'Kulit', sharp_angle=50, box_uv_scale=14.)
    lambang3('Setir_Lambang', lambda a, b, h: W.X(a, b+yb+.003, .0296+h), .046, 'Krom_Satin', .0032)
    for i, (q, y, w) in enumerate((('SRS', -.0245, .017), ('AIRBAG', -.0300, .021))): teks3d(f'Setir_{q}', q, lambda a, b, h, y=y: W.X(a, b+y+yb-.001, .0292+h), w, 'Kulit', .0008, font='C:/Windows/Fonts/arialbd.ttf')
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')): D = W.geser(-.030); duri(f'Dayung_{t}', D.X, bulat([(sx*a, b) for a, b in ((.075, -.004), (.108, -.010), (.128, .004), (.137, .030), (.128, .046), (.112, .040), (.085, .018))], .006), 'Perak', -.0025, .0025, .0016)
def kolom():
    d = W.n; c = W.c-d*.050; R = []
    for t, w, h, dz in ((0, .046, .040, -.004), (.02, .054, .048, -.010), (.08, .060, .056, -.018), (.18, .064, .060, -.026)): q = Bid(c-d*t, 26.9); R.append([q.P(w*np.sign(math.cos(f))*abs(math.cos(f))**.6, dz+h*np.sign(math.sin(f))*abs(math.sin(f))**.6) for f in np.linspace(0, math.tau, 32, endpoint=False)])
    loft('Kolom_Selubung', R, 'Plastik', tutup=True, ujung=(True, True)); bm = bmesh.new(); putar(bm, B(*(W.c-d*.056)), B(*(W.c+d))-B(*W.c), [(0, .040), (.022, .040), (.028, .036)], 40); new_obj('Setir_Poros', bm, 'Plastik')
    D = W.geser(-.062); p = D.px; J0 = p(uv('103,500 125,508 165,512 192,516'))
    def batang(nm, J, rr):
        J = np.array(J); T = np.gradient(J, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; R = []
        for q, t, (a, b) in zip(J, T, rr): u = np.cross(t, (0, 1, 0)); u /= np.linalg.norm(u); v = np.cross(t, u); R.append([q+u*a*math.cos(f)+v*b*math.sin(f) for f in np.linspace(0, math.tau, 24, endpoint=False)])
        loft(nm, R, 'Plastik_Halus', tutup=True, ujung=(True, True), sudut=35)
    ki = [D.P(-.046, -.004), D.P(-.10, .010), D.P(*J0[3]), D.P(*J0[2]), D.P(*J0[1]), D.P(*J0[0])]; batang('Tangkai_Kiri', ki, ((.008, .008), (.009, .009), (.0125, .012), (.0140, .0125), (.0150, .013), (.0135, .012))); ka = [D.P(.046, -.004), D.P(.10, .012), D.P(.135, .024), D.P(.158, .030), D.P(.176, .034)]; batang('Tangkai_Kanan', ka, ((.008, .008), (.009, .009), (.0125, .012), (.0135, .0125), (.0125, .0115)))
    a, b = np.array(ki[3]), np.array(ki[2]); t = (b-a)/np.linalg.norm(b-a); m = (a+b)/2; e = np.array([0, 1, .25]); up = np.cross(e, t); up = up if up[2] > 0 else -up; up /= np.linalg.norm(up); nn = np.cross(t, up); nn = nn if nn[1] > 0 else -nn; kartu('Tangkai_Ikon', lambda x, y, h: B(*(m+t*x+up*y+nn*(.0148+h))), -.022, .022, -.010, .010, 'Ikon_Tuas')
    # saklar lutut kanan: dua tombol + rana perak di bawah kisi
    K = Bid(di_s(F_, '850,618', .752)[0], 12, 0, F_); q = K.px; duri('Saklar_Lutut_Alas', K.X, bulat(q(uv('745,600 915,582 918,636 750,662')), .003), 'Dasbor_Gelap', -.03, .001, .001); duri('Saklar_Lutut_Lis', K.X, q(uv('750,658 918,633 918,638 750,664')), 'Perak', -.004, .003, .0008)
    for n, L in (('1', '780,600 818,596 822,648 784,653'), ('2', '862,587 896,583 899,636 865,641')): duri(f'Saklar_Lutut_{n}', K.X, bulat(q(uv(L)), .001), 'Plastik_Tombol', -.004, .0045, .0010)
    a0, b0 = q(uv('780,650'))[0]; a1, b1 = q(uv('900,590'))[0]; kartu('Ikon_Lutut', K.geser(.0048).X, a0, a1+.002, b0+.002, b1-.004, 'Ikon_Lutut')
    # tuas kunci setir dan panel di bawah kolom
def pedal():
    from .bidang import bulat3
    for n, x, w, h, s, z, m in (('Rem', .335, .056, .034, .50, .640, 'Karet'), ('Gas', .470, .026, .085, .45, .625, 'Karet')):
        K = Bid((x, s, z), 38.); duri(f'Pedal_{n}', K.X, bulat([(-w, -h), (w, -h), (w, h), (-w, h)], .008), m, -.006, .006, .003); bm = bmesh.new()
        for i in range(8 if n == 'Rem' else 1): a = -w*.82+i*w*1.64/7; pelat(bm, K.X, [(a-.0022, -h*.8), (a+.0022, -h*.8), (a+.0022, h*.8), (a-.0022, h*.8)], (), .005, .0088, .0008)
        if n == 'Gas': [pelat(bm, K.X, [(-w*.75, -h*.85+i*h*.21), (w*.75, -h*.85+i*h*.21), (w*.75, -h*.85+i*h*.21+.004), (-w*.75, -h*.85+i*h*.21+.004)], (), .005, .0085, .0008) for i in range(9)]
        new_obj(f'Pedal_{n}_Alur', bm, 'Karet'); strip(f'Pedal_{n}_Lengan', bulat3([K.P(0, 0, -.006), (x, s-.05, z+.06), (x, s-.058, z+.20), (x, .397, z+.275)], .03), .018, .009, 'Besi_Gelap', (0, 1, .2) if n == 'Rem' else (1, 0, 0))
def semua(): setir(); kolom(); pedal()
