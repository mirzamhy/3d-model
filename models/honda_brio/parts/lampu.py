"""Lampu depan LED: garis tepi dari titik ukur 3D, isi dari foto F3 (lampu kiri mobil)."""
from .bentuk import *
from .tempel import *
from .tambal import loft
from .alat import _luas, _geser
from .kulit import Miring
from .muka import LB
_n = np.array([.62, -.72, .32]); _n /= np.linalg.norm(_n)
_kf = KAPF[KAPF[:, 0].argsort()]; _lk = LPK if LPK[0, 2] < LPK[-1, 2] else LPK[::-1]; _at = _kf[(_kf[:, 0] > _lk[-1, 0]+.012) & (_kf[:, 0] < TIP[0]-.004)]+[0, 0, -.002]
TEPI = np.vstack([LB, LPO[1:-1], [TIP], _at[::-1], _lk[::-1]]); TEPI = TEPI[np.r_[True, np.linalg.norm(np.diff(TEPI, axis=0), axis=1) > .0025]]
_tg = (halusi(_at, 9)+halusi(LB[8:-6], 9))/2+_n*.010
ML = Miring(_n, np.vstack([TEPI[::2], _tg]), halus=6e-5)
def depan():
    T = Tp(ML, 'F3'); L = [tuple(p) for p in ML.ke(TEPI)]; L = L if _luas(L) > 0 else L[::-1]; W_ = lambda d: [tuple(p) for p in _geser(L, d)]; c = lambda n, uv, m, a, b, **k: cetak('Lampu_Depan_'+n, T, uv, m, a, b, h=.02, **k); l = lambda n, uv, w, m, a, b, **k: lis('Lampu_Depan_'+n, T, uv, w, m, a, b, h=.02, **k)
    q = np.array(rapat(L, .012)); z = np.array([T.P(np.c_[q, np.full(len(q), d)]) for d in (-.0015, -.070)]); z = np.concatenate([z, z[:, :1]], 1); loft('Lampu_Depan_Dinding', z, 'Plastik_Halus', cermin=True, sudut=50); c('Rumah', L, 'Gelap', -.078, -.066, rt=0, ab=True)
    c('Lensa', W_(.0010), 'Lensa', -.0030, 0, rt=.0008, ab=True); c('Bibir', W_(.0004), 'Hitam_Kilap', -.012, .0004, rt=.0004, ab=True, lubang=[W_(.0050)]); c('Alas', W_(.003), 'Hitam_Kilap', -.062, -.050, rt=.001, ab=True)
    # bibir hitam lebar di tepi bawah
    c('Dagu', '1026,872 1100,864 1171,850 1248,836 1300,824 1350,803 1385,778 1396,781 1362,806 1322,826 1283,839.5 1248,848.5 1171,862 1094,876 1055,879 1030,881', 'Hitam_Kilap', -.045, -.0035, rt=.003)
    # pemandu cahaya DRL tebal di atas dan pelat krom di belakangnya
    c('DRL', '977,784 1000,773.5 1044,765 1101,753 1155,735.5 1201,723.5 1259,706 1309,691 1382,665 1363,695 1344,705 1298,718 1248,731 1201,745 1155,755 1101,764.5 1044,776.5 1000,785', 'Lampu_DRL', -.034, -.0080, rt=.0045, sr=.002)
    c('Pelat_Atas', '985,766 999,745 1050,737.5 1100,731.5 1150,723.5 1222,706 1300,682 1392,640 1384,661 1309,687 1259,702 1201,719.5 1155,731.5 1101,748.5 1044,760.5', 'Krom_Gelap', -.050, -.018, rt=.002)
    # baris reflektor atas dan bawah: mangkuk bersekat dengan muka berfaset
    A1 = ['1004,798 1054,787 1063,809 1016,820', '1072,783.5 1105,778.5 1113,798.5 1081,806', '1122,778 1172,770 1168,787.5 1130,795.5', '1184,768 1236,762 1230,777 1190,784.5']; A2 = ['1054,829 1096,821.5 1090,850 1066,860.5', '1104,819.5 1150,811 1142,841 1100,850', '1158,809.5 1203,800.5 1193,831 1150,840', '1212,799 1254,794.5 1252,820 1204,829']
    for b, A in enumerate((A1, A2)):
        for i, s in enumerate(A):
            k = r(s); g = k.mean(0); c(f'Reflektor_{b+1}_{i+1}', k, 'Reflektor', -.050, -.026, rt=.004, sr=.003); m = (k-g)*.66+g; c(f'Reflektor_Isi_{b+1}_{i+1}', m, 'Krom_Gelap', -.030, -.0246, rt=.0012, sr=.002)
            f = lambda u, v: (k[0]*(1-u)+k[1]*u)*(1-v)+(k[3]*(1-u)+k[2]*u)*v
            for j in range(5): u = .12+j*.19; l(f'Faset_{b+1}_{i+1}_{j+1}', np.array([f(u, .10), f(u+.03, .5), f(u, .90)]), .0052, 'Reflektor', -.030, -.0215-.0015*(j % 2), rt=.0022)
            c(f'LED_{b+1}_{i+1}', (k-g)*np.array([.30, .22])+g+[0, -4 if b else -2], 'LED', -.026, -.0195, rt=.0012)
        for i in range(3): p, w = r(A[i]), r(A[i+1]); l(f'Sekat_{b+1}_{i+1}', np.array([(p[1]+w[0])/2, (p[2]+w[3])/2]), .006, 'Hitam_Kilap', -.050, -.018, rt=.002)
    # sekat krom patah di antara dua baris
    l('Sekat_Krom', '1000,828.5 1050,819.5 1100,808.5 1150,797.5 1200,787.5 1236,782 1250,783 1264,792 1284,806.5 1300,807.5 1330,800.5 1358,788', np.r_[.005, .007, np.full(4, .0085), .0095, .0105, .0105, .0095, .0080, .0045], 'Krom', -.045, -.0110, rt=.0028); l('Aksen_Dalam', '976,804 1007,824', np.array([.010, .006]), 'Krom', -.045, -.014, rt=.002); l('Aksen_Dalam_2', '1007,836 1029,866', np.array([.009, .0065]), 'Krom', -.045, -.014, rt=.002)
    # ruang sein: kotak kuning tua dengan lampu dan bilah krom
    c('Sein_Ruang', '1290,731 1372,713 1376,772 1352,781 1300,792 1282,787', 'Hitam_Kilap', -.052, -.038, rt=.001); c('Sein', '1294,735 1366,720 1370,768 1348,776 1296,785', 'Sein_Oranye', -.040, -.027, rt=.004, sr=.003); c('Sein_LED', '1322,748 1346,743 1347,755 1323,761', 'Lampu_Susu', -.030, -.0225, rt=.002, sr=.002)
    for i in range(5): u = 1300+i*14; l(f'Sein_Rusuk_{i+1}', f'{u},{736-i*2.6} {u+1.5},{783-i*2.6}', .0036, 'Sein_Oranye', -.032, -.0235, rt=.0015)
    l('Sein_Bilah', '1288,788 1310,775 1352,759', np.array([.004, .008, .004]), 'Krom', -.036, -.0135, rt=.002); l('Sein_Tepi', '1371,716 1377,740 1376,772', .006, 'Krom_Gelap', -.045, -.018, rt=.002)
    # ujung luar: panel gelap berusuk memancar
    c('Ujung', '1388,660 1404,641 1420,650 1426,667 1425,700 1418,730 1404,757 1386,776 1382,740 1378,712 1368,700', 'Plastik_Halus', -.045, -.022, rt=.003, sr=.003)
    for i, s in enumerate(('1372,692 1400,660 1417,655', '1374,698 1405,674 1423,671', '1377,705 1408,690 1424,688', '1380,714 1408,706 1422,706', '1382,725 1406,722 1417,724', '1384,738 1402,738 1409,742')): l(f'Ujung_Rusuk_{i+1}', s, .0030, 'Krom_Gelap', -.030, -.0175, rt=.0012)
def semua(): depan()
