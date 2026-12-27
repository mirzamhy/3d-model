"""Setir, tangkai saklar, selubung kolom; kontur jari-jari setir dari piksel foto Kf dan I7."""
import math
import bmesh, bpy, numpy as np
from .common import B, new_obj, STATE
from .alat import bulat, putar, lingkar
from .bantu import cor, cekung, teks3d
from .tambal import loft
from .lampu import lambang
from .bidang import Bid, duri, strip, kartu, bulat3
R_ = .1810; W = Bid((.3385, .8400, .982), 23.5); f7 = lambda u, v: ((u-961.5)/182*R_, -(v-449)/185*R_)
def setir():
    # lingkar: penampang lonjong berkulit
    N = 96; rk = lambda t: 1+.16*sum(math.exp(-((((t-g+math.pi) % math.tau)-math.pi)/.20)**2) for g in (math.radians(20), math.radians(160)))
    loft('Setir_Lingkar', [[W.P(math.cos(t)*(R_-.0155+.0155*rk(t)*math.cos(q)), math.sin(t)*(R_-.0155+.0155*rk(t)*math.cos(q)), .0170*rk(t)*math.sin(q)) for q in np.linspace(0, math.tau, 20, endpoint=False)] for t in np.linspace(0, math.tau, N+1)], 'Kulit', tutup=True, uv=14.)
    H = W.geser(-.006); p = H.px
    # rangka jari-jari
    duri('Setir_Rangka_Kiri', H.X, p([(800, 748), (826, 722), (872, 706), (905, 705), (905, 812), (822, 812), (806, 806), (800, 790)]), 'Plastik_Halus', -.022, -.002, .004, sr=.006); duri('Setir_Rangka_Kanan', H.X, p([(990, 706), (1050, 717), (1086, 731), (1110, 752), (1128, 782), (1122, 797), (1100, 808), (1030, 810), (1000, 800)]), 'Plastik_Halus', -.022, -.002, .004, sr=.006)
    # lis perak kiri dan kanan
    duri('Setir_Lis_Kiri', H.X, p([(876, 708), (876, 712.5), (842, 727), (826, 741), (821, 756), (819, 780), (823, 790), (830, 791.5), (891, 791), (893, 796), (826, 797.5), (812, 794), (804.5, 784), (807, 757), (815, 737), (832, 723)]), 'Perak', -.004, .0045, .002, sr=.0015)
    duri('Setir_Lis_Kanan', H.X, p([(992, 710), (1040, 718.5), (1074, 727), (1094, 741), (1110, 758), (1127, 779), (1124, 787), (1112, 791.5), (1049, 794.5), (1049, 790), (1108, 786), (1113, 781), (1104, 765), (1088, 746), (1070, 733.5), (1040, 726)]), 'Perak', -.004, .0045, .002, sr=.0015)
    duri('Setir_Isi_Kiri', H.X, p([(874, 713), (846, 727), (829, 742), (823, 758), (821, 779), (826, 789), (890, 789), (880, 750)]), 'Plastik_Halus', -.004, .0012, .0012, sr=.002); duri('Setir_Isi_Kanan', H.X, p([(1000, 713), (1040, 727), (1068, 735), (1086, 748), (1102, 767), (1110, 781), (1105, 785), (1040, 789)]), 'Plastik_Halus', -.004, .0012, .0012, sr=.002)
    # tombol: bantalan bulat MODE, tiga tombol tegak, telepon/suara, TRIP
    T = H.geser(.0012); bz = p([(839, 764)])[0]; X = lambda a, b, n=0.: T.X(bz[0]+a, bz[1]+b, n); r = .0162
    bm = bmesh.new(); cor(bm, X, [(x, y*1.18) for x, y in lingkar(0, 0, r, 40)], [[(x, y*1.18) for x, y in lingkar(0, 0, r*.40, 24)]], -.002, .0034, 0, .0014); new_obj('Tombol_Arah', bm, 'Plastik_Tombol'); bm = bmesh.new(); cor(bm, X, [(x, y*1.18) for x, y in lingkar(0, 0, r*.36, 24)], (), -.002, .0027, 0, .0010); new_obj('Tombol_Mode', bm, 'Plastik_Tombol')
    for i, L in enumerate(([(854, 742), (869, 741), (872, 752), (858, 753.5), (853, 747)], [(859.5, 755), (872.5, 754), (875, 769), (859.5, 769.5)], [(859, 771), (875.5, 770.5), (878.5, 784), (853, 784), (855, 778)])): duri(f'Tombol_Pilih_{i+1}', T.X, p(L), 'Plastik_Tombol', -.002, .0032, .0011, sr=.0015)
    duri('Tombol_Suara_1', H.X, p([(823, 799.5), (846, 799.5), (846, 811), (829, 811)]), 'Plastik_Tombol', -.004, .0030, .0010, sr=.0015); duri('Tombol_Suara_2', H.X, p([(847.5, 799.5), (866, 799.5), (866, 811), (847.5, 811)]), 'Plastik_Tombol', -.004, .0030, .0010, sr=.0015); duri('Tombol_Trip', H.X, p([(1050, 797), (1069, 796.5), (1069, 806.5), (1050, 807)]), 'Plastik_Tombol', -.004, .0030, .0010, sr=.0015)
    k = .00098; kartu('Setir_Ikon', lambda a, b, n: T.X(bz[0]+(a+16*k), bz[1]+(b-6*k), .0036+n), -36*k, 36*k, -29*k*1.12, 29*k*1.12, 'Ikon_Setir'); a, b = p([(1059.5, 801.7)])[0]; kartu('Trip_Huruf', H.geser(.0032).X, a-.008, a+.008, b-.0045, b+.0045, 'Ikon_Trip')
    # bantalan kantung udara: kontur dari foto, cembung
    lu = p([(884, 706), (905, 701), (950, 700), (988, 705), (1022, 726), (1038, 745), (1048, 785), (1051, 812), (1046, 830), (1022, 862), (1012, 872), (955, 875), (938, 868), (905, 838), (898, 815), (884, 765), (879, 735)]); bm = bmesh.new(); cekung(bm, H.X, bulat(lu, .010, 5), .020, .045); new_obj('Setir_Bantal', bm, 'Kulit', sharp_angle=60, box_uv_scale=14.); duri('Setir_Bantal_Dasar', H.X, [(x*1.012, y*1.012) for x, y in lu], 'Plastik_Halus', -.030, .0008, .001, sr=.01)
    e = H.geser(.0195).px([(973, 763.5)])[0]; E = lambda a, b, n: H.X(e[0]+a, e[1]+b, .0195+n); lambang('Setir_Lambang', E, .0345, .0252, 'Krom', .0030)
    e = H.geser(.018).px([(985, 806)])[0]; teks3d('Setir_SRS', 'SRS AIRBAG', lambda a, b, n: H.X(e[0]+a, e[1]+b, .0195+n), .030, 'Kulit', .0009, font='C:/Windows/Fonts/arialbd.ttf')
    # jari-jari bawah (dari I7)
    for sx in (-1, 1): q = [(u-961.5 if sx > 0 else 961.5-u, v) for u, v in ((889, 505), (900, 520), (935, 554), (955, 621), (917, 598), (905, 560))]; duri(f'Setir_Kaki_{"KR"[sx < 0]}', W.X, [(sx*abs(u)/182*R_, -(v-449)/185*R_) for u, v in q], 'Perak', -.012, .010, .004, sr=.002)
    duri('Setir_Kaki_Tengah', W.X, [f7(*q) for q in ((938, 577), (985, 577), (1000, 618), (955, 620))], 'Perak', -.012, .009, .003, sr=.002)
def kolom():
    # selubung kolom di belakang setir
    d = W.n; c = W.c-d*.045; R = []
    for t, w, h, dz in ((0, .052, .046, -.012), (.03, .058, .052, -.014), (.09, .062, .058, -.018), (.16, .064, .060, -.020)): q = Bid(c-d*t, 24.); R.append([q.P(w*np.sign(math.cos(f))*abs(math.cos(f))**.6, dz+h*np.sign(math.sin(f))*abs(math.sin(f))**.6) for f in np.linspace(0, math.tau, 32, endpoint=False)])
    loft('Kolom_Selubung', R, 'Plastik', tutup=True, ujung=(True, True)); bm = bmesh.new(); putar(bm, B(*(W.c-d*.05)), B(*(W.c+d))-B(*W.c), [(0, .040), (.022, .040), (.030, .034)], 40); new_obj('Setir_Poros', bm, 'Plastik')
    # tangkai: kiri sein+wiper, kanan lampu; pangkal dekat kolom
    S = Bid((.3455, .765, 1.0), 10.); kiri = [S.P(*q, 0) for q in S.px([(818, 712), (790, 703), (765, 697), (752, 695), (737, 693.5)])]; kan = [S.P(*q, 0) for q in S.px([(990, 712), (1020, 708), (1040, 704), (1062, 700), (1090, 697)])]
    def batang(n, J, rr, mat='Plastik_Halus'):
        J = np.array([(np.sign(J[0][0]-.3385)*.045+.3385, .770, .985)]+[tuple(p) for p in J]); rr = (rr[0],)+tuple(rr); T = np.gradient(J, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; R = []
        for p, t, (a, b) in zip(J, T, rr): u = np.cross(t, (0, 1, 0)); u /= np.linalg.norm(u); v = np.cross(t, u); R.append([p+u*a*math.cos(f)+v*b*math.sin(f) for f in np.linspace(0, math.tau, 24, endpoint=False)])
        loft(n, R, mat, tutup=True, ujung=(True, True), sudut=35)
    batang('Tangkai_Kiri', kiri, ((.009, .009), (.010, .009), (.0125, .0105), (.0145, .011), (.0155, .0105))); batang('Tangkai_Kanan', kan, ((.009, .009), (.011, .010), (.0125, .011), (.0145, .0115), (.0165, .0115)))
    for n, J, i in (('Kiri', kiri, 3), ('Kanan', kan, 2), ('Kanan2', kan, 3)): p = np.array(J[i]); t = np.array(J[i+1])-p; bm = bmesh.new(); r = .0150 if i == 3 else .0132; putar(bm, B(*p), B(*(p+t))-B(*p), [(0, r), (.0012, r+.0007), (.0024, r)], 28); o = new_obj(f'Tangkai_{n}_Cincin', bm, 'Plastik_Abu')
    a = np.array(kan[2]); b = np.array(kan[4]); t = (b-a)/np.linalg.norm(b-a); up = np.cross((0, 1, 0), t); up = up if up[2] > 0 else -up; m = (a+b)/2+[0, .0128, 0]; kartu('Tangkai_Kanan_Ikon', lambda x, y, n: B(*(m+t*x+up*y+np.array([0, 1, 0])*n)), -.024, .024, -.0085, .0085, 'Ikon_Lampu')
    # saklar kecil di bawah kisi kanan (sisi pengemudi)
    K = Bid((.505, .634, .84), 14., -14.)
    for i, L in enumerate(([(1076, 806), (1102, 806), (1102, 826), (1076, 826)], [(1104, 826), (1126, 826), (1126, 848), (1104, 848)], [(1050, 806), (1074, 806), (1074, 826), (1050, 826)], [(1076, 828), (1102, 828), (1102, 848), (1076, 848)])): duri(f'Saklar_Lutut_{i+1}', K.X, K.px(L), 'Plastik_Tombol', -.036, .0030, .0012, sr=.0015)
def pedal():
    for n, x, w, h, s, z in (('Gas', .455, .025, .080, .30, .50), ('Rem', .345, .042, .030, .335, .52)):
        K = Bid((x, s, z), 35.); duri(f'Pedal_{n}', K.X, [(-w, -h), (w, -h), (w, h), (-w, h)], 'Karet', -.006, .006, .003, sr=.008); bm = bmesh.new()
        for i in range(5): q = -h*.72+i*h*.36; pelat_(bm, K, w*.8, q)
        new_obj(f'Pedal_{n}_Alur', bm, 'Karet'); strip(f'Pedal_{n}_Lengan', bulat3([K.P(0, 0, -.006), (x, s-.05, z+.05), (x, s-.06, z+.20)], .03), .016, .008, 'Besi_Gelap', (1, 0, 0) if n == 'Gas' else (0, 1, .2))
def pelat_(bm, K, w, q):
    from .alat import pelat
    pelat(bm, K.X, [(-w, q-.0022), (w, q-.0022), (w, q+.0022), (-w, q+.0022)], (), .005, .0085, .0008)
