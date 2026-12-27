"""Gril atas dan bawah, lambang, pelat, kamera, pelindung bawah depan. Semua kontur dari foto P1 (setengah kanan mobil) yang dicerahkan."""
from .bentuk import *
from .tempel import *
from .muka import N, KL_
from .tambal import loft
from .bantu import teks3d
GU = Medan('D', P((0, -.815, 1.072), (.2, -.805, 1.070), (.35, -.785, 1.070), (.46, -.745, 1.069), (.582, -.672, 1.072), (0, -.857, 1.0), (.084, -.855, 1.0), (.2, -.848, 1.0), (.304, -.836, 1.0), (.447, -.800, 1.0), (.545, -.748, 1.0), (0, -.880, .95), (.2, -.872, .95), (.35, -.853, .95), (.507, -.815, .95), (.52, -.782, .965), (0, -.905, .89), (.2, -.897, .89), (.39, -.875, .89), (.60, -.64, 1.06)), halus=1e-5)
GL = Medan('D', P((0, -.918, .893), (.2, -.910, .893), (.39, -.888, .893), (.438, -.876, .893), (0, -.897, .80), (.39, -.868, .80), (.46, -.846, .80), (0, -.884, .70), (.29, -.862, .70), (.46, -.832, .70), (0, -.885, .605), (.36, -.866, .605), (.48, -.838, .63)), halus=1e-5)
def _s(L): return [(2396-u, v) for u, v in r(L)]                                                                      # cermin piksel P1 terhadap garis tengah (u=1198)
def _utuh(T, L, n=0., tol=.006):
    """Kontur setengah (dua titik di garis tengah) -> kontur penuh simetris."""
    q = [(0., b) if abs(a) < tol else (abs(a), b) for a, b in T.px(L, n)]; m = len(q); i = next((k for k in range(m) if q[k][0] == 0 and q[(k+1) % m][0] == 0), None); q = q[i+1:]+q[:i+1] if i is not None else q; return q+[(-a, b) for a, b in q[::-1] if a > 0]
def atas():
    T = Tp(GU); A = 'Gril_Abu'; K = dict(rt=.0025, sr=.004)
    cetak('Gril_Latar_Atas', T, _utuh(T, '884,559 1000,560 1198,560 1198,668 1000,668 975,650 912,622'), 'Gelap', -.060, -.045, ab=True, cermin=False, h=.05)
    cetak('Gril_Bibir_Atas', T, _utuh(T, '884,555 920,558 1000,560 1198,561 1198,569 1000,568.5 920,565 886,561.5'), 'Plastik_Gril', -.05, -.004, ab=True, cermin=False, rt=.002)
    cetak('Gril_Sayap_Atas', T, '886,562 927,566 942.5,595 904,592.5', A, -.03, 0, **K); cetak('Gril_Sayap_Faset', T, '928.5,566.5 941,567 953.5,585 943.5,594', 'Gril_Terang', -.03, .004, rt=.0025, sr=.002)
    cetak('Gril_Sayap_Bawah', T, '904.5,595 945,601 957,618 1018,618.5 1030,600.5 1081,600.5 1092,619 1150,619.5 1147,628 1142,635.5 966,634.5 955,636 913,622', A, -.03, 0, **K)
    cetak('Gril_Panel_1', T, '950,567 1030,569.5 1011,585 960,585', A, -.03, 0, **K); cetak('Gril_Panel_2', T, '1085,570.5 1173,571 1157,586.5 1102,586.5', A, -.03, 0, **K); cetak('Gril_Segi_Enam', T, '1021.5,586 1031,579.5 1080,580 1092,586.5 1082,594.5 1033,594.5', 'Gril_Terang', -.03, .003, **K)
    for i, L in enumerate(('951,602 1030,603.5 1026,609 956,609.5', '1082,604.5 1155,604.5 1151,610 1088,610')): cetak(f'Gril_Krom_{i+1}', T, L, 'Krom_Satin', -.02, .001, rt=.002, sr=.001)
    # bilah gelap di celah bawah
    for i, v in enumerate((641, 646, 651, 656)): cetak(f'Gril_Celah_{i+1}', T, f'{985+i*4},{v} 1140,{v} 1140,{v+1.6} {985+i*4},{v+1.6}', 'Plastik_Gril', -.045, -.030, rt=.0008)
def lambang():
    T = Tp(GU, n=.0); c = dict(ab=True, cermin=False); out = _utuh(T, '1130,664 1176,571 1198,571 1198,664', .012)
    # rumah lambang menjorok: dinding miring dari gril ke muka
    q = _utuh(T, '1138,660 1181,575 1198,575 1198,660', .024); cetak('Lambang_Rumah', T, out, 'Plastik_Gril', -.03, .010, rt=.006, **c); cetak('Lambang_Alas', T, q, 'Plastik_Halus', .0, .020, rt=.004, **c)
    cetak('Lambang_Bingkai', T, '1187,579.5 1191,581.5 1149,654 1144.5,653', 'Krom_Satin', .005, .0245, rt=.0015); cetak('Lambang_Bingkai_Atas', T, _utuh(T, '1186,579 1198,579 1198,582 1189,582', .02), 'Krom_Satin', .005, .0238, rt=.001, **c)
    cetak('Lambang_Berlian_1', T, _utuh(T, '1198,588 1186,607 1198,626.5', .0275), 'Krom', .012, .0275, rt=.0030, **c); cetak('Lambang_Berlian_2', T, '1196.6,628.5 1172,628.5 1160.5,651 1184.5,651', 'Krom', .012, .0275, rt=.0030)
def bawah():
    T = Tp(GL); A = 'Plastik_Gril'
    cetak('Gril_Latar_Bawah', T, _utuh(T, '921,632 1000,650 1198,650 1198,838 985,836 925,812 905,808'), 'Gelap', -.080, -.065, ab=True, cermin=False, h=.05)
    cetak('Gril_Palang', T, _utuh(T, '955,664 981,669 1090,669.5 1198,669.5 1198,703.5 1090,703 976,703 963,724 951,727 943,755 935,784 931,803 917,797 926.5,768 943.5,711'), A, -.05, -.002, ab=True, cermin=False, rt=.004)
    cetak('Gril_Palang_Bibir', T, _utuh(T, '946.5,640 972,648 991,648.5 1001,664 1100,664.5 1198,664.5 1198,670 981,669.5 970,654'), 'Gril_Terang', -.05, .003, ab=True, cermin=False, rt=.0025)
    for i, L in enumerate(('950,728 965,728 984,742.5 984,747.5 960,753.5 943,753', '943,758.5 961,758.5 981,773.5 981,778.5 959,784 935,783', '934,789.5 958,788.5 980,804 979.5,809.5 965,816 931,804.5')): cetak(f'Gril_Sirip_{i+1}', T, L, 'Gril_Abu', -.045, 0, rt=.003, sr=.003)
    w = .0062; J = ['1040,711 1066,727.5 1090,727.5', '982,745 1040,745.5 1066,730.5', '980,776 1042,776 1067,761', '978,807 1042,807 1068,791.5', '1049,745 1068,758.5 1150,759 1166,775.5', '1050,776 1068,789.5 1133,790 1166,765', '1147,785 1166,806.5 1185,807', '1051,804 1068,820.5 1133,821 1160,803']
    for i, L in enumerate(J): lis(f'Gril_Rusuk_{i+1}', T, L, w, A, -.035, -.004, rt=.0016)
    lis('Gril_Tiang_1', T, '1037,743 1037,822', .009, A, -.035, -.006, rt=.0015); lis('Gril_Tiang_2', T, '1041.5,709 1042.5,744', .005, A, -.035, -.006, rt=.001)
    for i, (a, b, v) in enumerate([(1060, 1090, 745), (1040, 1062, 755.5), (1040, 1058, 764), (1056, 1152, 772.5), (1060, 1140, 781.5), (1040, 1056, 788.5), (1040, 1050, 797), (1062, 1150, 797.5), (1057, 1156, 805.5), (1064, 1142, 813.5)]): lis(f'Gril_Bilah_{i+1}', T, f'{a},{v} {b},{v}', .0046, A, -.035, -.012, rt=.001)
    for i, v in enumerate((775.5, 783, 791, 799)): cetak(f'Gril_Bilah_Tengah_{i+1}', T, _utuh(T, f'{1166 if i in (0,) else 1156},{v-1.3} 1198,{v-1.3} 1198,{v+1.3} {1166 if i in (0,) else 1156},{v+1.3}'), A, -.035, -.008, ab=True, cermin=False, rt=.001)
    # kamera depan
    cetak('Kamera_Depan', T, _utuh(T, '1189,809 1198,809 1198,828 1190.5,827'), 'Plastik_Halus', -.03, .006, ab=True, cermin=False, rt=.003); cetak('Kamera_Depan_Sisi', T, '1180,809 1187,809 1187,822', A, -.03, .002); c = T.P([(0, T.px('1198,816.5')[0][1], .006)])[0]; benda_putar('Kamera_Depan_Lensa', c, (0, -1, -.15), [(-.002, .0085), (.003, .0082), (.0038, .0070), (.0030, .0064), (.0042, .004), (.0046, .0004)], 'Hitam_Kilap', cermin=False)
    # dudukan sensor dan kait derek
    cetak('Sensor_Dudukan', T, '962,723.5 975,711 985,705.5 995,706.5 1000.5,713 998,721 990,724.5', 'Gril_Abu', -.05, -.006, rt=.003, sr=.004); c = T.P([(*T.px('989.5,713', -.006)[0], -.006)])[0]; sensor('Depan_Dalam', c, (0, -1, 0), 'Plastik')
    cetak('Gril_Penyangga', T, '1021,704 1040,704 1040,710 1021,710', A, -.04, -.012)
    pelat_nomor('Depan', lambda a, b, n: Vector((-a, HALF_WB+.931+n+.014*0, .7905+b)), .2045, .0725); cetak('Pelat_Dudukan_Depan', T, _utuh(T, '1092,688 1198,688 1198,757 1092,757'), 'Plastik', -.03, .024, ab=True, cermin=False, rt=.002)
def sensor(nama, c, n, mat='Cat'):
    """Sensor parkir: cakram dengan cincin celah."""
    benda_putar('Sensor_'+nama+'_Celah', c, n, [(.0004, .0118), (.0004, .0100)], 'Gelap', 32, False); benda_putar('Sensor_'+nama+'_Cincin', c, n, [(-.004, .0145), (.0006, .0142), (.0011, .0132), (.0011, .0118), (-.002, .0116)], 'Plastik_Halus' if mat != 'Cat' else 'Cat', 32, False); benda_putar('Sensor_'+nama, c, n, [(-.003, .0100), (.0012, .0099), (.0021, .0090), (.0024, .0004)], mat, 28)
def pelat_nomor(nm, X, a, b, teks='PAJERO SPORT', lebar=None):
    from .bidang import duri
    duri('Pelat_'+nm, X, [(-a, -b), (a, -b), (a, b), (-a, b)], 'Pelat_Putih', -.004, .0004, .0004, sr=.009); L = lambda k: bulat([(-a+k, -b+k), (a-k, -b+k), (a-k, b-k), (-a+k, b-k)], .008-k); duri('Pelat_Bingkai_'+nm, X, L(.0005), 'Pelat_Putih', .0002, .0016, .0005, [L(.0035)])
    teks3d('Pelat_Huruf_'+nm, teks, lambda u, v, n: X(u+v*.36, v, .0004+n), lebar or a*2*.855, 'Huruf', tebal=.0008, font='C:/Windows/Fonts/ariblk.ttf')
SK = Medan('D', P((0, -.930, .505), (.28, -.930, .505), (.456, -.918, .505), (.50, -.900, .505), (.55, -.868, .500), (0, -.925, .46), (.23, -.922, .46), (.44, -.902, .455), (.531, -.862, .45), (.60, -.812, .435), (0, -.905, .42), (.3, -.898, .42), (.45, -.875, .42), (.55, -.830, .42), (.621, -.800, .407), (0, -.875, .365), (.3, -.868, .365), (.45, -.832, .365), (.526, -.765, .355), (0, -.915, .53), (.3, -.91, .53), (.47, -.89, .525)), halus=1e-5)
def pelindung():
    T = Tp(SK); A = 'Plastik_Gril'; c = dict(ab=True, cermin=False)
    cetak('Pelindung_Alas', T, _utuh(T, '861,929 915,879 940,871 1058,871 1198,871 1198,960 1060,960 910,959'), 'Plastik', -.050, -.026, rt=.002, **c)
    cetak('Pelindung_Bingkai', T, '859.5,929 915,877.5 939,869.5 1058,869.5 1076,905 1078,960 1059,960 1057,924 1049.5,893 1041,885.5 955,885 944,887.5 929,902 903,926 910.5,958', 'Gril_Abu', -.045, .0, rt=.005, h=.02)
    cetak('Pelindung_Blok', T, '918,925 933,912.5 1048,912 1055.5,958 913.5,958 909,935', 'Plastik_Gril', -.045, -.006, rt=.006, sr=.006); cetak('Pelindung_Rak', T, '931,902.5 1050,902.5 1051,911 930,911', 'Gril_Abu', -.045, -.012, rt=.002)
    cetak('Pelindung_Palang_Atas', T, _utuh(T, '1064,870 1198,870 1198,888.5 1073,888.5'), 'Gril_Abu', -.045, -.004, rt=.004, **c)
    cetak('Pelindung_Tengah', T, _utuh(T, '1077,899 1198,899 1198,959 1077,959'), 'Gril_Abu', -.045, 0, rt=.006, lubang=(), **c)
    for s in (1,): cetak('Pelindung_Ceruk', T, '1086,926 1152,926 1169,952 1081,952', 'Gelap', -.01, .0006, rt=.0004, sr=.003); cetak('Pelindung_Ceruk_Tepi', T, '1084,924 1154,924 1172,954 1079,954', A, -.01, .0022, rt=.0012, sr=.003, lubang=['1087,927.5 1151.5,927.5 1166,949 1083,949'])
    # sirip bawah
    for i, L in enumerate(('1084,960 1130,960 1134,966 1090,966', '1100,976 1128,976 1131,982 1104,982')): cetak(f'Pelindung_Sirip_{i+1}', T, L, A, -.05, -.012, rt=.002)
    # rak penutup antara bibir putih dan pelindung
    q = KL_[KL_[:, 0].argsort()]; k = q.copy(); k[:, 2] -= .003; f = np.c_[q[:, 0], SK.f(np.c_[q[:, 0], q[:, 2]-.006])+.004, q[:, 2]-.0045]; d = q.copy(); d[:, 1] += .03; d[:, 2] -= .002; loft('Pelindung_Atap', [d, k, f, f+[0, .004, -.02]], 'Plastik_Gril', cermin=True, sudut=50)
def semua(): atas(); lambang(); bawah(); pelindung()
