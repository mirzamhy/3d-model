"""Lampu depan (proyektor, DRL, pemandu cahaya) dan gugus sein/kabut tiga tingkat di saku bumper. Kontur dari foto P8 dan P1."""
import math
from .bentuk import *
from .tempel import *
from .tambal import loft
from .alat import _luas, _geser
from .kulit import Miring, bingkai
from .muka import LB, PLS, LDL, N, r
_a = KFR[(KFR[:, 0] > .575) & (KFR[:, 0] < .822)][::5]+[0, .004, -.013]; _b = LB[::4]+[0, .004, .005]
_n = np.array([.70, -.68, .22]); _n /= np.linalg.norm(_n); _q = np.linspace(0, 1, 7); _ia = np.stack([np.interp(_q, np.linspace(0, 1, len(_a)), _a[::-1][:, k]) for k in range(3)], 1); _ib = np.stack([np.interp(_q, np.linspace(0, 1, len(_b)), _b[:, k]) for k in range(3)], 1); _ib = _ib if _ib[0, 0] < _ib[-1, 0] else _ib[::-1]; _ia = _ia if _ia[0, 0] < _ia[-1, 0] else _ia[::-1]
ML = Miring(_n, np.vstack([_a, _b, (_ia+_ib)/2+_n*.006]), halus=3e-6)
LUAR = '889,616 953,555 1010,551 1080,547 1130,543.5 1176,540.5 1159,558 1144,573 1100,580 1040,590 980,600 930,609'
def depan():
    T = Tp(ML, 'P8'); c = lambda n, uv, m, a, b, **k: cetak('Lampu_Depan_'+n, T, uv, m, a, b, h=.02, **k)
    q = np.array(rapat(T.px(LUAR), .012)); z = np.array([T.P(np.c_[q, np.full(len(q), d)]) for d in (-.0015, -.095)]); z = np.concatenate([z, z[:, :1]], 1); loft('Lampu_Depan_Dinding', z, 'Plastik_Halus', cermin=True, sudut=50); c('Rumah', [tuple(k) for k in q], 'Gelap', -.105, -.090, rt=0, ab=True); qq = [tuple(k) for k in q]; qq = qq if _luas(qq) > 0 else qq[::-1]; e1, e2 = np.array(_geser(qq, -.026)), np.array(_geser(qq, -.006)); e1 = np.where((e2[:, 1] > np.array(qq)[:, 1]+.002)[:, None], e2, e1); c('Sekat', [tuple(k) for k in e1], 'Gelap', -.040, -.018, rt=.001, ab=True, lubang=[_geser(qq, .001)])
    c('Lensa', LUAR, 'Lensa', -.0030, 0, rt=.0008); c('Bibir', LUAR, 'Plastik_Halus', -.012, .0004, rt=.0004, lubang=['897,613 955,558 1010,553.5 1080,549.5 1130,546 1171,543.5 1157,557.5 1142.5,570.5 1100,577.5 1040,587.5 980,597.5 930,606.5'])
    # panel gelap halus sisi dalam, garis terang tepi dalam dan atas
    c('Panel', '917,592 954,558 1012,554 1026,557 1016,570 1003,577 990,579 950,584', 'Hitam_Kilap', -.045, -.020, rt=.002, sr=.002); lis('Lampu_Depan_Garis_Dalam', T, '893.5,613.5 954.5,556.5', .0062, 'Krom_Satin', -.014, .0012, rt=.0012); lis('Lampu_Depan_Garis_Atas', T, '954,557 1012,553 1030,552', .0018, 'Krom_Satin', -.014, -.008, rt=.0004)
    # jalur DRL: alas terang dan sel berusuk
    c('DRL_Alas', '900,609 918,592 950,587 1003,581.5 1009,586 1002,589 950,598 915,606', 'Reflektor', -.032, -.022, rt=.001); a = r('917,593 950,588 1002,582.5'); b = r('907,606 950,596.5 1006,587'); f = lambda A, t: np.stack([np.interp(t, np.linspace(0, 1, len(A)), A[:, k]) for k in range(2)], -1)
    for i in range(9):
        t0, t1 = (i+.06)/9, (i+.94)/9; k = np.array([f(a, t0), f(a, t1), f(b, t1), f(b, t0)]); c(f'DRL_Sel_{i+1}', k, 'Lampu_Susu', -.026, -.0125, rt=.0035, sr=.003); m = np.array([k[0]*.55+k[1]*.45, k[0]*.35+k[1]*.65, k[3]*.35+k[2]*.65, k[3]*.55+k[2]*.45]); m = m*.8+m.mean(0)*.2; c(f'DRL_LED_{i+1}', m, 'LED', -.014, -.0112, rt=.0006)
    # pemandu cahaya bawah yang melebar ke ujung luar
    c('Pemandu', '899,611 950,597.5 1010,587.5 1060,579 1108,571.5 1118,566 1128,553 1135,547.5 1166,545 1154,558 1141,570.5 1100,577 1040,586.5 980,597.5 930,607', 'Lampu_Susu', -.030, -.008, rt=.0022); c('Pemandu_Lekuk', '1124,567 1136,552 1158,549.5 1149,560 1139,568', 'Lensa_Bening', -.010, -.0066, rt=.001, sr=.002)
    # proyektor: letak terukur dari P1 dan P8
    p = np.array([.711, -.489, 1.063]); d = np.array([.10, -.985, -.08]); d /= np.linalg.norm(d); P_ = lambda n, prof, m, **k: benda_putar('Lampu_Depan_Proyektor_'+n, p, d, prof, m, 48, **k)
    P_('Lensa', [(-.020, .0335), (-.006, .0332), (.002, .0290), (.0075, .0210), (.0105, .0105), (.0113, .0004)], 'Lensa', tutup=False, sudut=60); P_('Dalam', [(-.044, .0004), (-.043, .012), (-.038, .023), (-.030, .031), (-.021, .0335)], 'Kuning_Proyektor', tutup=False); P_('Cincin', [(-.030, .0385), (-.004, .0385), (.0005, .0375), (.0005, .0350), (-.006, .0338), (-.022, .0338)], 'Krom', tutup=False); P_('Badan', [(-.075, .024), (-.060, .038), (-.026, .040)], 'Plastik_Halus')
    # mangkuk krom di sisi luar proyektor
    u = np.cross(d, [0, 0, 1.]); u /= np.linalg.norm(u); u = u if u[0] > 0 else -u; v = np.cross(u, d); v = v if v[2] > 0 else -v; A = np.radians(np.linspace(-62, 74, 26)); rr = lambda R, h: np.array([p+u*R*math.cos(a)*1.12+v*float(np.clip(R*math.sin(a), -.040, .034))+d*h for a in A]); loft('Lampu_Depan_Mangkuk', [rr(.037, -.024), rr(.038, -.006), rr(.0405, -.004), rr(.045, -.012), rr(.050, -.022), rr(.055, -.034), rr(.060, -.048), rr(.061, -.056)], 'Krom', cermin=True, sudut=50)
    # sel krom kecil di sisi dalam proyektor
    for i, L in enumerate(('1034,558 1040,551 1048,551 1050,556 1042,561', '1016,573 1024,563.5 1038,563 1042,569 1042,579.5 1024,578')):
        c(f'Sel_{i+1}', L, 'Krom', -.034, -.014, rt=.003, sr=.002); k = r(L); g = k.mean(0); c(f'Sel_Isi_{i+1}', (k-g)*.62+g, 'Hitam_Kilap', -.020, -.0125, rt=.001); c(f'Sel_Kaca_{i+1}', (k-g)*.46+g, 'Lampu_Susu', -.018, -.0105, rt=.0016)
    c('Alas_Dalam', '1010,583 1022,557 1034,549 1110,545 1122,552 1108,573 1060,580', 'Plastik_Halus', -.088, -.072, rt=.002)
    # rusuk tegak gelap antara mangkuk dan pemandu (terlihat dari depan)
    for i, L in enumerate(('1106,549 1098,571', '1114,549 1105,572')): lis(f'Lampu_Depan_Rusuk_{i+1}', T, L, .0035, 'Hitam_Kilap', -.06, -.026, rt=.001)
    # tonjolan penyemprot lampu di bumper: garis nat kecil
_t = np.vstack([PLS, LDL[::-1][1:-1]]); _m = np.array([.65, -.76, .02]); _m /= np.linalg.norm(_m); MK = Miring(_m, np.vstack([PLS[::2], LDL[::4], [_t.mean(0)+_m*.004]])-_m*.006, halus=1e-5)
def kabut():
    T = Tp(MK, 'P8'); L = [tuple(p) for p in MK.ke(_t)]; L = L if _luas(L) > 0 else L[::-1]; c = lambda n, uv, m, a, b, **k: cetak('Lampu_Kabut_'+n, T, uv, m, a, b, h=.02, **k); W_ = lambda d: [tuple(p) for p in _geser(L, d)]
    c('Rumah', L, 'Gelap', -.055, -.050, rt=0, ab=True); c('Lensa', W_(.001), 'Lensa', -.003, 0, rt=.001, ab=True); c('Bibir', L, 'Plastik_Halus', -.05, .0012, rt=.001, ab=True, lubang=[W_(.0038)]); c('Alas', W_(.0040), 'Lampu_Susu', -.050, -.036, rt=.001, ab=True)
    # pemandu cahaya tegak yang membelok ke bawah, dan bilah mendatar
    c('Pemandu', '1000,653 1019,653 1021,700 1027,730 1040,745 1094,762 1094,777 1060,765 1022,750 1010,738 1005,720', 'Lampu_Susu', -.040, -.010, rt=.003)
    for i, v in enumerate(np.r_[np.linspace(658, 676, 6), np.linspace(692, 709, 6), np.linspace(725, 737, 4)]): x = np.interp(v, [650, 700, 737], [1003, 1008, 1014]); lis(f'Lampu_Kabut_Gerigi_{i+1}', T, f'{x},{v} {x+11},{v}', .0032, 'Lampu_Susu', -.016, -.0075, rt=.0012)
    for i, (a, b, x) in enumerate(((680.5, 690, 1010), (711.5, 722, 1013), (746.5, 756, 1034))):
        c(f'Bilah_{i+1}', f'{x},{a} 1070,{a} 1093,{a-4} 1093,{b-4} 1070,{b} {x+4},{b}', 'Lampu_Susu', -.040, -.0055, rt=.0025); c(f'Bilah_Alur_{i+1}', f'{x+6},{(a+b)/2-.7} 1069,{(a+b)/2-.7} 1069,{(a+b)/2+.7} {x+6},{(a+b)/2+.7}', 'Krom_Satin', -.012, -.0050, rt=.0004)
    S = [('1021,654.5 1070,653 1091,656 1091,669 1070,671.5 1021,678.5'), ('1022,692.5 1084,691.5 1092,694 1092,703 1070,707.5 1028,709.5'), ('1027,725 1086,724.5 1092,728 1092,739 1070,744 1042,745 1033,736')]
    for i, q in enumerate(S): c(f'Ruang_{i+1}', q, 'Hitam_Kilap', -.040, -.0335, rt=.001)
    # tingkat 1: sein kuning, muka berusuk
    c('Sein', '1023,659 1070,657.5 1089,659 1089,667 1070,669 1023,674', 'Sein_Oranye', -.036, -.018, rt=.003, sr=.002)
    for i in range(9): u = 1027+i*7; lis(f'Lampu_Kabut_Rusuk_{i+1}', T, f'{u},{659.5} {u},{670.5-i*.35}', .0042, 'Krom', -.026, -.0145, rt=.0018)
    # tingkat 2 dan 3: corong krom bersudut di ruang hitam
    for i, (a, b, n) in enumerate(((694, 706.5, 3), (727, 742, 3))):
        for j in range(n):
            u0 = 1026+i*8+j*(21-i*2.4); u1 = u0+17-i*2; w = b-(j == 2)*3; c(f'Corong_{i+1}_{j+1}', f'{u0},{a} {u1-3},{a} {u1},{w} {u0+4},{w}', 'Krom', -.036, -.020-.003*(j % 2), rt=.0045, sr=.003); c(f'Corong_Isi_{i+1}_{j+1}', f'{u0+4},{a+3} {u1-6},{a+3} {u1-5},{w-3.4} {u0+6.5},{w-3.4}', 'Hitam_Kilap', -.030, -.0185-.003*(j % 2), rt=.0010); c(f'LED_{i+1}_{j+1}', f'{u0+6},{a+4.4} {u1-7.5},{a+4.4} {u1-7},{a+7.2} {u0+7},{a+7.2}', 'LED', -.026, -.0170-.003*(j % 2), rt=.0008)
def sensor_dan_semprot():
    from .gril import sensor
    p = N['sen']; sensor('Depan', p, (.52, -.85, .03)); 
    from .muka import MS1
    T = Tp(MS1, 'P8'); L = bulat(T.px('1007,615 1012,609.5 1021,606 1030,606 1027,612 1017,616'), .004); cetak('Penyemprot_Lampu_Celah', T, L, 'Gelap', -.004, .0004, rt=.0002, ab=True, h=.01); cetak('Penyemprot_Lampu', T, _geser(L if _luas(L) > 0 else L[::-1], .0006), 'Cat', -.004, .0022, rt=.0014, ab=True, h=.01)
def semua(): depan(); kabut(); sensor_dan_semprot()
