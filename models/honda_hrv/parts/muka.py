"""Bagian hitam bawah: pelapis lengkung roda, ambang pintu berlis krom, bibir bumper depan (lubang kabut, bilah, lis krom, sirip sudut, dagu). Ukuran dari F0, F1, F3."""
from .bentuk import *
from .bodi import ARD1, ARB1, SB, _ar
from .alat import _luas, _geser, bulat
from .tambal import loft
from .tempel import *
from .dasar import lembar, satu_sisi, rapat, mulus, halusi
HK, HP = 'Hitam_Kilap', 'Plastik_Halus'
_ccw = lambda P: (lambda Q: Q if _luas(Q) > 0 else Q[::-1])([tuple(p) for p in P])
# ---------- lengkung roda: bukaan diukur dari F0, dicek ke F3 dan F2 (selisih < 8 px)
BUKA = dict(D=(0., ARD, '902.5,423.5 907,385 920,357 944,332.5 976,318.5 1014,315 1053,320 1081,336 1105,360.5 1119,385 1126,420'), B=(2.61, ARB, '395,420 388,392 374,364 353,343 318,327.6 283,323 248,327.6 220,339.5 195.5,360.5 181.5,381.5 174.5,406'))
def _buka(k):
    c, L, uv = BUKA[k]; Q = di('F0', r(uv), False, x=.888); a = np.degrees(np.arctan2(Q[:, 2]-.33, Q[:, 1]-c)); R = np.hypot(Q[:, 1]-c, Q[:, 2]-.33); i = a.argsort(); p = np.polyfit(a[i], R[i], 4); al = np.degrees(np.arctan2(L[:, 2]-.33, L[:, 1]-c)); return c, L, al, np.polyval(p, np.clip(al, a.min(), a.max()))
def lengkung():
    for k, nm in (('D', 'Depan'), ('B', 'Belakang')):
        c, L, al, R = _buka(k); q = np.radians(al); d = np.c_[np.cos(q), np.sin(q)]; re = np.hypot(L[:, 1]-c, L[:, 2]-.33); X = jatuh(SISI, L)[:, 0]; ti = lambda rr, dx: np.c_[np.minimum(X+dx, .8945), c+d[:, 0]*rr, .33+d[:, 1]*rr]; w = re-R
        baris = [ti(re+.010, -.014), ti(re-.0012, -.004), ti(re-.0014, .0018), ti(re-.0040, .0050), ti(re-w*.30, .0085), ti(re-w*.65, .0092), ti(R+.007, .0070), ti(R+.002, .0040), ti(R, -.0010), ti(R+.002, -.018), ti(R+.010, -.045)]
        if k == 'D': loft('Pelapis_Roda_Depan', baris, HP, cermin=True, sudut=45); continue
        # pelapis belakang terbelah: jalur luar depan ikut pintu belakang (garis belah di F2: 890,798 868,833 ... 745,1035)
        ip = int(np.abs(al-np.degrees(np.arctan2(PINC[-1, 2]-.33, PINC[-1, 1]-c))).argmin()); lo = al > al[ip]; lo = np.arange(len(al)) if 0 else np.where(al >= al[ip])[0]; hi = np.where(al <= al[ip])[0]; b = [np.array(x) for x in baris]; mid = .42
        t = np.clip((al-al[ip])/12., 0, 1); m = mid*mulus(t); g = .0016; ti2 = lambda f, dx, o=0.: ti(re-w*f+o, dx); f5 = np.maximum(m, .06)
        loft('Pelapis_Roda_Belakang', [x[hi] for x in b], HP, cermin=True, sudut=45)
        loft('Pelapis_Roda_Belakang_Pintu', [x[lo] for x in (b[0], b[1], b[2], ti2(np.minimum(.07, m), .0050), ti2(np.minimum(.28, m*.6), .0084), ti2(m, .0090, g), ti2(m, .0076, g*.4), ti2(m, -.008, g*.2))], HP, cermin=True, sudut=45)
        loft('Pelapis_Roda_Belakang_Dalam', [x[lo] for x in (ti2(m, -.012, .004), ti2(m, .0074, -g*.2), ti2(m, .0090, -g), ti2(np.maximum(m, .65), .0092), b[6], b[7], b[8], b[9], b[10])], HP, cermin=True, sudut=45)
# ---------- ambang di bawah pintu: jadi bagian pintu, dengan lis menonjol berinlay krom
AMB = [(-.022, .006), (-.0060, .0045), (-.0050, -.0050), (-.0020, -.0075), (.0105, -.0205), (.0125, -.0235), (.0110, -.0245), (.0110, -.0345), (.0128, -.0355), (.0120, -.0420), (.0085, -.0480), (.0010, -.0520), (-.0010, -.0640), (-.0060, -.0900), (-.0170, -.1130), (-.0330, -.1260), (-.0600, -.1330), (-.1050, -.1360)]
def ambang():
    zb = lambda s: np.interp(s, BAWAH[:, 1], BAWAH[:, 2]); xb = lambda s: np.interp(s, [.40, .9, 1.6, 2.22], [.8765, .8785, .8790, .8765])
    c0, c1 = .412, 2.206; A, B, C = PINA[-1, 1], PINB[-1, 1], ARB1[0, 1]; g = .0017
    P_ = lambda s, prof: [np.c_[np.minimum(xb(s)+x, .8945), s, zb(s)+z] for x, z in prof]
    for n, a, b in (('Spatbor', c0, A-g), ('Depan', A+g, B-g), ('Belakang', B+g, C-g), ('Ujung_Belakang', C+g, c1)):
        s = np.linspace(a, b, max(4, int((b-a)/.03))); loft('Ambang_'+n, P_(s, AMB), HP, cermin=True, sudut=38)
    for n, a, b in (('Depan', .585, B-g), ('Belakang', B+g, 2.02)):
        s = np.linspace(a, b, 40); u = np.minimum((s-.585)/.05, (2.02-s)/.05); f = np.sqrt(np.clip(u, .04, 1)); zc = -.0295; loft('Lis_Ambang_'+n, [np.c_[xb(s)+x, s, zb(s)+zc+z*f] for x, z in ((.0100, .0052), (.0121, .0048), (.0134, .0030), (.0138, 0), (.0134, -.0030), (.0121, -.0048), (.0100, -.0052))], 'Krom', cermin=True, sudut=60)
    s = np.linspace(.46, 2.17, 40); loft('Ambang_Dalam', [np.c_[x*np.ones(40), s, z*np.ones(40)] for x, z in ((.800, .470), (.842, .440), (.846, .330), (.800, .292), (.70, .285))], 'Gelap', cermin=True, sudut=40)
# ---------- bumper depan bawah
_k = lambda L: (lambda q: q[q[:, 0].argsort()])(L[L[:, 0] >= -.02])
_kr, _bb, _bw = _k(KRM), _k(K('bib')), _k(BWH)
kr = lambda x: np.c_[x, np.interp(x, _kr[:, 0], _kr[:, 1]), np.interp(x, _kr[:, 0], _kr[:, 2])]
_bp = np.polyfit(np.abs(K('bib')[:, 0]), K('bib')[:, 1], 2), np.polyfit(np.abs(K('bib')[:, 0]), K('bib')[:, 2], 2)
bib = lambda x: np.c_[x, np.polyval(_bp[0], x), np.polyval(_bp[1], x)]
UL = licin(K('krC'), 1., 60)
FIN = halusi(P((.8790, -.414, .343), (.862, -.520, .339), (.842, -.592, .337), UL[0]), 24)
_xs = np.linspace(0, .80, 30); DAG = np.vstack([UL+[.004, .006, -.022]])
_p, _h = gab((kr(_xs), 1e-3), (UL, 1e-3), (FIN, 1e-3), (bib(np.linspace(0, .50, 12)), 2e-3), (DAG, 2e-3), (FIN+[-.004, 0, -.055], 3e-3), (BWH[(BWH[:, 0] > .55)][::3], 2e-3)); MLB = Licin((.6, -.78, 0), _p, halus=_h, lam=.3)
def bibir():
    T = Tp(MLB, 'F3'); c = lambda n, uv, m, a, b, **k: cetak(n, T, uv, m, a, b, h=.03, **k)
    # lis krom memanjang: tipis di tengah, melebar di ujung
    x = np.r_[np.linspace(0, .70, 40), np.linspace(.715, .802, 14)]; K_ = kr(x); K_[-1] = UL[0]+[-.002, -.004, .008]; t = np.gradient(K_, axis=0); n = np.c_[t[:, 1], -t[:, 0]]; n = -n*np.sign(n[:, 1:2]); n /= np.linalg.norm(n, axis=1)[:, None]; n = np.where(n[:, 1:2] > 0, -n, n); lb = np.interp(x, [0, .62, .76, .802], [.0062, .0062, .0095, .0050])
    O = lambda d, z: K_+np.c_[n*np.reshape(np.broadcast_to(d, x.shape), (-1, 1)), np.broadcast_to(z, x.shape)]
    loft('Lis_Krom_Bumper', [O(-.010, lb+.001), O(-.0008, lb), O(.0016, lb*.55), O(.0020, -lb*.2), O(.0006, -lb*.8), O(-.0012, -lb), O(-.010, -lb-.001)], 'Krom', cermin=True, sudut=60)
    # bilah hitam: rak antara lis krom dan mulut bumper
    dl = np.interp(x, [0, .42, .52, .66, .802], [.078, .070, .040, .030, .012]); nk = np.interp(x, [0, .42, .52, .66, .802], [.026, .026, .030, .030, .018]); loft('Bilah_Bumper', [O(-.006, lb-.001), O(-.0035, lb+.0012), O(-dl*.5, lb+nk*.40), O(-dl, lb+nk*.86), O(-dl-.004, lb+nk+.004), O(-dl-.004, lb+nk+.02)], HK, cermin=True, sudut=40)
    # panel cekung di bawah lis + bibir bawah + dagu (tengah)
    x = np.linspace(0, .515, 26); k_, b = kr(x), bib(x); z_ = lambda q, ds, dz: q+[0, ds, dz]
    loft('Dagu_Bumper', [z_(k_, .010, -.005), z_(k_, .055, -.010), z_(k_, .062, -.045), np.c_[x, b[:, 1]+.055, b[:, 2]+.014], z_(b, .012, .0085), z_(b, .003, .0070), z_(b, .0004, .0035), z_(b, .0006, -.002), z_(b, .006, -.018), z_(b, .018, -.034), z_(b, .040, -.042), z_(b, .16, -.044)], HK, cermin=True, sudut=40)
    for i, f in enumerate((.36, .68)): q = k_*(1-f)+b*f; loft(f'Dagu_Bilah_{i}', [z_(q, .058, .004), z_(q, .036, .0035), z_(q, .034, .001), z_(q, .036, -.0015), z_(q, .058, -.002)], HP, cermin=True, sudut=40)
    c('Penyangga_Bibir', '1800,1090 1880,1089 1905,1122 1938,1144 1975,1150 1965,1168 1850,1180 1836,1166 1856,1153 1846,1144 1812,1122', HK, -.040, -.0075, rt=.005, sr=.004)
    # sirip sudut: garis U krom satin, badan luar, rak atas, kantong gelap
    u = UL; tu = np.gradient(u, axis=0); tu /= np.linalg.norm(tu, axis=1)[:, None]; N = np.array([.62, -.78, 0]); sm = np.cross(tu, N); sm /= np.linalg.norm(sm, axis=1)[:, None]; ct = u.mean(0)+[0, 0, .05]; sm = sm*np.sign(((ct-u)*sm).sum(1))[:, None]; w = np.interp(np.linspace(0, 1, 60), [0, .1, .5, .9, 1], [.0025, .0042, .0050, .0050, .0025])[:, None]; V = lambda a, d: u+sm*a+N*d
    loft('Sirip_Sudut_Lis', [V(-.0004, -.006), V(-.0004, .0008), V(w*.3, .0018), V(w, .0002), V(w+.0015, -.0040), V(w+.0045, -.020), V(w+.010, -.050)], HK, cermin=True, sudut=40)
    loft('Sirip_Sudut_Garis', [V(-.0002, .0006), V(.0004, .0019), V(w*.55, .0022), V(w*.8, .0008)], 'Krom_Satin', cermin=True, sudut=60)
    bw = np.vstack([halusi(P(u[-1]+[-.004, .002, -.024], u[40]+[0, .004, -.026], u[24]+[.004, .006, -.024], (.812, -.660, .262), (.846, -.560, .272), (.8745, -.414, .302)), 30)])
    kulit('Sirip_Sudut_Badan', [dict(k=[u, P(u[-1], bw[0]), bw, P(bw[-1], FIN[0]), FIN], M=MLB)], HK, h=.014, r=.003, celah=.0004, sisip=.02, cermin=True)
    e = halusi(P((.862, -.414, .366), (.838, -.500, .366), (.812, -.590, .367), (.792, -.628, .368)), 24); loft('Sirip_Sudut_Rak', [e-[.03, 0, -.004], e, FIN*.5+e*.5+[0, 0, .001], FIN+[-.0015, .0005, .0012], FIN+[.0002, 0, -.0006]], HK, cermin=True, sudut=40)
    c('Kantong_Sudut', '1536,1086 1700,1094 1850,1096 1870,1110 1838,1140 1820,1150 1640,1150 1590,1143 1560,1124', 'Gelap', -.062, -.052); c('Kantong_Bilah', '1758,1136.5 1800,1138 1843,1144 1838,1152 1800,1148 1764,1146', HK, -.020, -.002, rt=.002)
    # lubang kabut
    c('Kabut_Bingkai', '1477,1076 1487,1057 1501,1033 1515,1019 1530,1013.5 1560,1012.5 1700,1020.5 1816,1029 1800,1046 1778,1069 1740,1072 1640,1069 1570,1066 1545,1074 1522,1083 1500,1084', HK, -.030, -.006, rt=.004, lubang=['1543,1050 1551,1033 1567,1022 1700,1027.5 1799,1032.5 1772,1064 1700,1062 1600,1057 1560,1053'])
    c('Kabut_Dasar', '1530,1056 1546,1024 1566,1016 1700,1022 1810,1027 1776,1069 1700,1067 1600,1062', 'Gelap', -.048, -.040); c('Kabut_Rumah', '1549,1041 1557,1030 1570,1024 1690,1030.5 1726,1033 1702,1050 1660,1049.5 1600,1045', HP, -.044, -.030, rt=.0015)
    for i, (a, b_, y0, y1) in enumerate(((1559, 1580, 1026, 1038), (1586, 1609, 1027, 1040), (1616, 1637, 1029, 1041.5), (1647, 1666, 1031, 1043), (1677, 1697, 1033, 1044.5))): q = f'{a},{y0} {b_},{y0+1} {b_},{y1} {a},{y1-1}'; c(f'Kabut_Reflektor_{i}', q, 'Krom', -.031, -.0225, rt=.001, sr=.002); c(f'Kabut_LED_{i}', f'{a+7},{y0+4} {b_-7},{y0+4.6} {b_-7},{y1-4} {a+7},{y1-4.6}', 'LED', -.024, -.0205, rt=.0005)
    c('Kabut_Lensa', '1551,1040 1558,1031 1570,1025 1690,1031.5 1722,1034 1701,1049 1660,1048.5 1600,1044', 'Lensa', -.0165, -.0140, rt=.001); c('Kabut_Bilah', '1549,1049 1600,1053 1700,1059 1758,1061.5 1752,1065 1700,1063.5 1600,1058 1546,1053', HK, -.036, -.008, rt=.002)
def dasar_():
    x = np.linspace(0, .80, 40); k = kr(x); dd = np.interp(x, [0, .5, .8], [.115, .10, .075]); loft('Bumper_Dinding_Dalam', [np.c_[x*np.interp(x, [0, .8], [1, .985]), k[:, 1]+dd, np.full(40, z)] for z in (.555, .36, .235)], 'Gelap', cermin=True)
def mulut():
    """Mulut tengah bumper: kasa gelap, bilah mendatar, garis merah berdenyut di sisi kiri mobil."""
    x = np.linspace(0, .54, 30); b = kr(x); s_ = lambda d: b[:, 1]+d
    loft('Mulut_Bumper_Dasar', [np.c_[x, s_(.085), np.full(30, z)] for z in (.520, .360)], 'Gelap', cermin=True)
    for i, z in enumerate((.4705, .4445, .3955)): lb = min(.54, float(np.interp(z, [.36, .44, .49], [.54, .50, .40]))); q = x*lb/.54; e = kr(q); loft(f'Mulut_Bilah_{i}', [np.c_[q, e[:, 1]+d, np.full(30, z+h)] for d, h in ((.120, .0035), (.030, .0038), (.0265, .0020), (.0265, -.0020), (.030, -.0038), (.120, -.0035))], HP, cermin=True, sudut=40)
    zr = .4185; xp = -.288; q = np.linspace(-.497, .497, 60); e = kr(np.abs(q)); loft('Mulut_Bilah_Merah', [np.c_[q, e[:, 1]+d, np.full(60, zr+h)] for d, h in ((.120, .004), (.030, .0045), (.0265, .0025), (.0265, -.0025), (.030, -.0045), (.120, -.004))], HP, sudut=40)
    a = [(-.495, 0), (xp-.030, 0), (xp-.018, .001), (xp-.010, -.011), (xp+.002, .014), (xp+.011, -.004), (xp+.018, 0), (.495, 0)]; Q = []
    for (x0, z0_), (x1, z1) in zip(a, a[1:]): m = max(2, int((x1-x0)/.03)); Q += [(x0+(x1-x0)*i/m, z0_+(z1-z0_)*i/m) for i in range(m)]
    Q.append(a[-1]); Q = np.array(Q); e = kr(np.abs(Q[:, 0])); N = np.zeros_like(Q); d = np.gradient(Q, axis=0); N = np.c_[-d[:, 1], d[:, 0]]/np.linalg.norm(d, axis=1)[:, None]*.0016
    loft('Mulut_Garis_Merah', [np.c_[Q[:, 0]+N[:, 0]*k, e[:, 1]+dd, zr+Q[:, 1]+N[:, 1]*k] for k, dd in ((1.2, .0270), (1, .0245), (0, .0238), (-1, .0245), (-1.2, .0270))], 'Merah_Samping', sudut=50)
def semua(): lengkung(); ambang(); bibir(); dasar_(); mulut()
