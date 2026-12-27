"""Lampu depan LED: pemandu cahaya DRL berkait di ujung, pelat bening di atasnya, dua ruang reflektor dan modul tengah. Kontur F3, dicek F1 dan F6."""
from .bentuk import *
from .alat import _luas, _geser, bulat
from .dasar import rapat, halusi
from .tambal import loft
from .tempel import *
_kap = KAP[:dekat(KAP, U_['lpT'])+1] if KAP[0, 2] < KAP[-1, 2] else KAP[::-1][:dekat(KAP[::-1], U_['lpT'])+1]
_lpn = LPN if LPN[0, 0] > LPN[-1, 0] else LPN[::-1]; _ld = LPD[LPD[:, 0] > .520]
_q, _h = gab((LPF, 6e-4), (_ld[::3], 8e-4), (_kap[::3]-[0, .003, .009], 1e-3), (_lpn[::2]-[0, .003, .008], 1e-3), (P((.483, -.752, .809), (.470, -.795, .812)), 2e-3)); ML = Licin((.62, -.72, .32), _q, halus=_h, lam=.5)
LUAR = '1349.5,578 1357,571.5 1367,569.5 1400,578.5 1440,587 1478,593 1530,603.5 1600,615.5 1680,627 1750,637 1820,647.5 1882,656 1879,663.5 1850,667 1822,671.5 1803,682 1787,694 1770,703 1750,707 1700,708.3 1600,704.5 1520,700.5 1480,696 1455,687 1430,667 1400,635.5 1370,602.5'
def depan():
    T = Tp(ML, 'F3'); L = [tuple(p) for p in T.px(LUAR)]; L = L if _luas(L) > 0 else L[::-1]; W_ = lambda d: _geser(L, d); c = lambda n, uv, m, a, b, **k: cetak('Lampu_Depan_'+n, T, uv, m, a, b, h=.02, **k); l = lambda n, uv, w, m, a, b, **k: lis('Lampu_Depan_'+n, T, uv, w, m, a, b, h=.02, **k); HK, HP = 'Hitam_Kilap', 'Plastik_Halus'
    q = np.array(rapat(L, .012)); z = np.array([T.P(np.c_[q, np.full(len(q), d)]) for d in (-.0015, -.075)]); z = np.concatenate([z, z[:, :1]], 1); loft('Lampu_Depan_Dinding', z, HP, cermin=True, sudut=50); c('Rumah', L, 'Gelap', -.082, -.070, rt=0, ab=True)
    c('Lensa', W_(.0008), 'Lensa', -.0030, 0, rt=.0008, ab=True); c('Bibir', W_(.0002), HK, -.012, .0004, rt=.0004, ab=True, lubang=[W_(.0038)])
    # bingkai hitam: ujung luar lebar, tepi bawah
    c('Sudut_Luar', '1351,579 1366,571.5 1392,579 1399,603 1412,624 1428,640 1446,664 1464,681 1486,690 1480,695 1456,686 1431,666 1401,634.5 1371,601.5', HK, -.045, -.0060, rt=.004, sr=.002)
    c('Dagu', '1462,680 1486,689.5 1520,693 1600,698 1700,701.5 1748,700.5 1770,695 1795,679 1816,668 1822,671 1803,682 1787,693 1769,702.5 1750,706.5 1700,707.8 1600,704 1520,700 1480,695.5 1455,686.5', HK, -.050, -.0060, rt=.003)
    # DRL: batang panjang menebal ke luar lalu berkait naik di ujung
    drl = '1397,582 1440,590.5 1470,595 1474,611 1500,622.5 1600,631 1700,641 1800,651.5 1874,658.5 1876,662.5 1800,660 1760,657.5 1640,648 1530,638.5 1470,633.5 1430,632.5 1414,621 1404,603'; c('DRL', drl, 'Lampu_DRL', -.034, -.0070, rt=.0045, sr=.0025); l('DRL_Tepi', '1405,604 1415,622.5 1431,634.5 1470,635.5 1530,640.5 1640,650 1760,659.5 1872,664', .0022, 'Krom_Satin', -.030, -.0060, rt=.0008)
    c('Pelat_Atas', '1479,596 1530,605.5 1600,617.5 1680,629 1750,639 1820,649 1868,655.5 1800,648 1700,637.8 1600,628 1504,619 1481,609', 'Reflektor_Putih', -.036, -.0120, rt=.002, sr=.001); l('Pelat_Atas_Garis', '1484,602 1530,611 1600,621.5 1700,633 1800,645.5', .0016, 'Krom', -.030, -.0112, rt=.0006)
    # alas ruang bawah
    c('Alas', '1428,636 1530,642 1640,652 1760,661 1825,666 1800,682 1770,697 1700,702 1600,699 1490,691 1455,676', HP, -.066, -.056, rt=.001)
    ruang = (('A1', '1449,651 1492,650 1500,686 1478,684', 2), ('A2', '1498,650.5 1546,651.5 1551,690 1508,687', 2), ('C1', '1642,658 1676,661 1677,693 1645,692', 1), ('C2', '1682,661.5 1712,664 1711,694 1683,693.5', 1), ('D', '1730,661 1782,664 1768,692 1729,694', 1))
    for n, s, nf in ruang:
        k = r(s); g = k.mean(0); f = lambda u, v: (k[0]*(1-u)+k[1]*u)*(1-v)+(k[3]*(1-u)+k[2]*u)*v; c('Reflektor_'+n, k, 'Reflektor', -.058, -.034, rt=.005, sr=.003); c('Reflektor_Dalam_'+n, (k-g)*.70+g, 'Krom_Gelap', -.036, -.0325, rt=.0015, sr=.002)
        for j in range(5): u = .10+j*.20; l(f'Faset_{n}_{j}', np.array([f(u, .08), f(u+.02, .5), f(u, .92)]), .0042, 'Reflektor', -.036, -.0290-.0018*(j % 2), rt=.0018)
        c('LED_'+n, (k-g)*np.array([.34, .20])+g+[0, -5], 'LED', -.032, -.0262, rt=.0014, sr=.001)
    # modul tengah: braket putih J, sirip pendingin, lensa proyektor pendek
    c('Braket', '1551,650 1565,651 1566.5,677 1577,686 1596,692 1650,695 1650,699 1598,697.5 1570,691 1555,682', 'Reflektor_Putih', -.050, -.0160, rt=.0025, sr=.0015); c('Modul', '1571,653 1634,657 1635,689 1600,688.5 1580,683 1571,674', HK, -.060, -.034, rt=.002, sr=.002)
    for i in range(7): u = 1578+i*7.6; l(f'Modul_Sirip_{i}', f'{u},{657+i*.5} {u+.5},{680+i*.7}', .0022, 'Krom_Gelap', -.036, -.0270-.002*(i % 2), rt=.0008)
    c('Modul_Lensa', '1586,662 1626,664.5 1627,676 1587,673.5', 'Lensa_Bening', -.032, -.0220, rt=.003, sr=.003); l('Sekat_1', '1637.5,653.5 1638.5,694', .0050, 'Krom_Satin', -.055, -.0180, rt=.0015); l('Sekat_2', '1720,661 1719,697', .0040, HK, -.055, -.0200, rt=.0015); l('Rel', '1572,690 1600,693.5 1700,698 1745,697', .0018, 'Krom', -.045, -.0125, rt=.0006)
def penutup():
    """Penutup hitam kilap antara lampu dan bingkai gril."""
    A = P((.483, -.746, .808), (.476, -.775, .8095), (.468, -.800, .8095), (.4600, -.825, .8075), (.4555, -.838, .8045)); B = P((.560, -.728, .8700), (.520, -.752, .8640), (.480, -.783, .8570), (.448, -.808, .8510), (.412, -.832, .8440)); A, B = halusi(A, 14), halusi(B, 14)
    loft('Penutup_Lampu_Gril', [A+[-.004, .030, -.003], A+[0, .0010, -.0012], A*.97+B*.03+[0, -.0004, 0], (A+B)/2+[.002, -.003, 0], B, B+[-.002, .020, .004]], 'Hitam_Kilap', cermin=True, sudut=45)
def celah():
    """Bibir hitam di balik celah lampu dan bumper, supaya tidak tembus."""
    L = halusi(np.vstack([LPD, [(.483, -.748, .807)]]), 40); d = np.array([-.35, .80, .10]); loft('Lampu_Depan_Celah', [L+d*t+[0, 0, z] for t, z in ((.004, -.004), (.012, .004), (.050, .012), (.090, .012))], 'Gelap', cermin=True, sudut=40)
def semua(): depan(); penutup(); celah()
