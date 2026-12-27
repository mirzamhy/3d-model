"""Muka belakang: lampu, emblem, huruf, wiper, ceruk gagang, sensor, pelat. Kontur dari F2 dan F8."""
import math
from . import buntut as bt
from .bentuk import *
from .bentuk import U_
from .kulit import Miring
from .tempel import *
from .alat import _luas, _geser
from .tambal import loft
from .bantu import teks3d
from .bidang import duri
from .gril import emblem_rs, pelat_nomor
u = U_; NL = np.array([.62, .77, .10]); NL /= np.linalg.norm(NL)
_lt = halusi(P(u['tlF'], (.690, 2.715, 1.000), (.615, 2.80, .994), u['tlU']), 16); _lo = halusi(P(u['tlF'], (.763, 2.68, .905), u['tlS']), 12)
_bg = BAG[(BAG[:, 2] < u['tlU'][2]-.004) & (BAG[:, 2] > u['tlI'][2]+.004)]; _tl = bt.TLB if bt.TLB[0, 0] < bt.TLB[-1, 0] else bt.TLB[::-1]
TEPI = np.vstack([_lt, _bg[_bg[:, 2].argsort()[::-1]], _tl, _lo[::-1][1:-1]]); TEPI = TEPI[np.r_[True, np.linalg.norm(np.diff(TEPI, axis=0), axis=1) > .0025]]
MLB = Miring(NL, np.vstack([TEPI[::2], P(u['ta'], u['tb'], u['tc'], u['td'], u['te'])+NL*.004, P((.725, 2.735, .93), (.722, 2.752, .87), (.62, 2.853, .82))]), halus=1.5e-4)
def lampu():
    T = Tp(MLB, 'F2'); L = [tuple(p) for p in MLB.ke(TEPI)]; L = L if _luas(L) > 0 else L[::-1]; W_ = lambda d: [tuple(p) for p in _geser(L, d)]; c = lambda n, uv, m, a, b, **k: cetak('Lampu_Belakang_'+n, T, uv, m, a, b, h=.02, **k); l = lambda n, uv, w, m, a, b, **k: lis('Lampu_Belakang_'+n, T, uv, w, m, a, b, h=.02, **k)
    q = np.array(rapat(L, .012)); z = np.array([T.P(np.c_[q, np.full(len(q), d)]) for d in (-.0012, -.055)]); z = np.concatenate([z, z[:, :1]], 1); loft('Lampu_Belakang_Dinding', z, 'Merah_Gelap', cermin=True, sudut=50)
    c('Rumah', L, 'Gelap', -.060, -.050, rt=0, ab=True); c('Bibir', W_(.0008), 'Hitam_Kilap', -.012, .0002, rt=.0004, ab=True, lubang=[W_(.0030)]); c('Lensa', W_(.0012), 'Lensa', -.0028, .0004, rt=.001, ab=True); gb = T.px('1255,686.5 1398,682.5 1389,722 1377,751 1364,758 1253,780.5 1225,757.5 1238,718', -.006); gb = gb if _luas(gb) > 0 else gb[::-1]; c('Alas', W_(.002), 'Merah_Gelap', -.030, -.0125, rt=.001, ab=True, lubang=[_geser(gb, .0010)])
    # bidang asap di atas dan sisi luar
    c('Asap_Atas', '1256,628 1330,614 1405,604 1505,605 1556,612 1590,628 1580,633 1470,638 1452,630 1400,626 1330,628 1258,633', 'Asap_Merah', -.036, -.0060, rt=.002, sr=.0015)
    c('Asap_Sisi', '1470,643 1530,636 1583,637 1590,644 1566,690 1530,762 1496,812 1462,842 1424,853 1442,815 1456,770 1466,712', 'Asap_Merah', -.036, -.0075, rt=.003, sr=.003)
    l('Busur_Sisi', '1571,640 1562,672 1546,708 1522,756 1496,800 1470,830', .0040, 'LED_Merah', -.020, -.0055, rt=.0015); l('Tepi_Sisi', '1588,648 1562,704 1528,768 1494,816 1460,846 1420,859', .0052, 'Merah_Kaca', -.020, -.0050, rt=.0018)
    # bagian merah berbentuk C mengelilingi kotak bening
    bn = '1255,686.5 1398,682.5 1389,722 1377,751 1364,758 1253,780.5 1225,757.5 1238,718'
    c('Merah', '1252,637 1330,632 1400,629.5 1444,632 1461,644 1464,662 1457,716 1445,780 1431,816 1408,848 1350,865 1250,883.5 1180,894 1144,898 1190,812 1219,762 1253,784.5 1366,762 1380,754.5 1393,725 1402.5,678.5 1254,682.5', 'Merah_Kaca', -.036, -.0065, rt=.0028, sr=.002)
    l('Merah_Garis_Atas', '1262,676 1330,674.5 1400,673 1452,674', .0030, 'LED_Merah', -.012, -.0050, rt=.0012)
    for j, (s, w) in enumerate((('1420,690 1411,744 1396,778 1364,797 1290,814 1200,830', .0100), ('1442,690 1433,752 1416,797 1385,826 1300,848 1180,869', .0085))):
        l(f'Pemandu_{j+1}', s, w, 'LED_Merah', -.014, -.0050, rt=.0024); g = r(s); d = np.r_[0, np.cumsum(np.hypot(*np.diff(g, axis=0).T))]
        for k, t in enumerate(np.linspace(d[0]+6, d[-1]-6, 26)): a = np.array([np.interp(t, d, g[:, 0]), np.interp(t, d, g[:, 1])]); b = np.array([np.interp(t+2, d, g[:, 0]), np.interp(t+2, d, g[:, 1])]); v = (b-a)/np.hypot(*(b-a)); m = np.array([-v[1], v[0]])*4.2; l(f'Prisma_{j+1}_{k+1}', np.array([a-m-v*2.4, a+m+v*2.4]), .0026, 'Merah_Samping', -.010, -.0046, rt=.0003)
    # kotak bening: bingkai putih tipis, reflektor, rusuk tegak dan datar, bohlam sein kuning
    G = T.px(bn, -.006); G = G if _luas(G) > 0 else G[::-1]; c('Bening_Bingkai', G, 'Lampu_Susu', -.034, -.0050, rt=.001, ab=True, lubang=[_geser(G, .0022)]); c('Bening_Alas', _geser(G, .0020), 'Reflektor_Putih', -.034, -.022, rt=.001, ab=True)
    for k, v in enumerate(range(694, 772, 8)):
        a0 = np.interp(v, [686, 718, 757, 780], [1258, 1242, 1229, 1256]); a1 = np.interp(v, [686, 722, 751, 780], [1392, 1384, 1373, 1262]); l(f'Bening_Rusuk_{k+1}', f'{a0+3},{v+1} {a1-3},{v-2}', .0034, 'Krom_Satin' if k % 3 == 1 else 'Reflektor_Putih', -.026, -.0175+.0015*(k % 2), rt=.0013) if a1-a0 > 25 else None
    for k, x in enumerate((1288, 1330, 1352)): l(f'Bening_Sekat_{k+1}', f'{x+3},690 {x-3},{np.interp(x, [1253, 1364], [777, 755])}', .0030, 'Reflektor_Putih', -.030, -.0135, rt=.0012)
    p = np.array(T.px('1300,722 1368,722', -.018)); [benda_putar(f'Lampu_Belakang_Bohlam_{i+1}', T.P([(*p[i], -.022)])[0], NL, [(-.004, .0085), (.004, .0080), (.0085, .0050), (.010, .0004)], m, 18) for i, m in enumerate(('Lampu_Susu', 'Sein_Oranye'))]
def bidang(M, c, miring=0.):
    """Bidang tempel dunia di medan M: a = +x (kanan pembaca dari belakang), b = ke atas."""
    c = np.array(c, float); return lambda a, b, n=0.: Vector((lambda q: (q[0], HALF_WB-q[1], q[2]))(M.X(M.ke([c+[a+b*miring, 0, b]]), n)[0]))
def lencana():
    T = Tp(bt.MBG, 'F8'); k = dict(cermin=False, h=.012, ab=True); X = bidang(bt.MBG, (0, 2.95, .8895))
    def U(uv): return [tuple(p) for p in np.array([(q[0], q[2]-.8895) for q in tembus(bt.MBG, r(uv), 'F8', m=(-2.2, 1.4))])]
    pn = lambda q: (lambda h: h+[(-a, b) for a, b in h[::-1] if a > 1e-4])([(0. if i in (0, len(q)-1) else a, b) for i, (a, b) in enumerate(q)])
    O = bulat(pn(U('530.5,427.5 552,428.5 565,432 571.5,440 572,456 567,477 561,488 552,493 530.5,494')), .008, 4); O = O if _luas(O) > 0 else O[::-1]; H = pn(U('530.5,467.5 538,466 543,460 548.5,433.5 557,434 555,452 550.5,490 541,490 539.5,482 536,478 530.5,477')); H = H if _luas(H) > 0 else H[::-1]
    duri('Emblem_Belakang_Cincin', X, O, 'Krom', -.004, .0060, .0018, [_geser(O, .0058)]); duri('Emblem_Belakang_H', X, H, 'Krom', -.004, .0068, .0016)
    for nm, s, c, w, kb, mr, f, mt in (('Brio', 'BRIO', (-.4125, 2.9, .8815), .152, .66, .16, 'ariblk', 'Krom'), ('iVTEC', 'i-VTEC', (.362, 2.93, .7635), .122, .60, .22, 'arialbi', 'Krom')): Y = bidang(bt.MBG, c, mr); teks3d('Huruf_'+nm, s, lambda a, b, n, Y=Y, kb=kb: Y(a, b*kb, n), w, mt, tebal=.0030, font=f'C:/Windows/Fonts/{f}.ttf')
    Y = bidang(bt.MBG, (.4435, 2.9, .879)); emblem_rs('Emblem_RS_Belakang', lambda a, b, n: Y(a, b*1.08, n+.0008), .124)
def _batang(nama, P, N, w, t, mat, naik=0.):
    """Batang pipih di sepanjang garis P (x,s,z) dengan normal N: lebar w, tebal t."""
    P = np.array(P, float); n = len(P); N = np.broadcast_to(np.array(N, float), P.shape); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; S = np.cross(d, N); S /= np.linalg.norm(S, axis=1)[:, None]; w, t, naik = (np.broadcast_to(np.array(v, float), (n,)) for v in (w, t, naik)); i = np.r_[0, range(n), n-1]; e = np.r_[.35, np.ones(n), .35]; ds = np.r_[-1, np.zeros(n), 1][:, None]*.0015*d[i]
    return loft(nama, [P[i]+ds+S[i]*(w[i]*e*a)[:, None]+N[i]*(naik[i]+t[i]*(b*e+(1-e)*.5))[:, None] for a, b in ((-.5, 0), (-.5, .55), (-.30, 1), (.30, 1), (.5, .55), (.5, 0), (-.5, 0))], mat, sudut=40, tutup=False, ujung=(False, False))
def _n(M, Q): q = M.ke(Q); return M.X(q, 1.)-M.X(q, 0.)
def wiper():
    """Wiper belakang: poros di pintu bagasi, lengan melengkung ke kiri, bilah di kaca (F8)."""
    F = lambda uv, M: tembus(M, r(uv), 'F8', m=(-2.2, 1.4))*np.c_[np.where(r(uv)[:, 0] < 530.5, -1, 1), np.ones((len(r(uv)), 2))]; a = F('495,303.5 470,296 430,291 365,287 312,287', bt.MKB); pv = F('569,376', bt.MBG)[0]; t = np.linspace(0, 1, 26)
    bl = halusi(a, 26); N = _n(bt.MKB, bl); _batang('Wiper_Belakang_Karet', bl, N, .004, .0075, 'Karet', .0010); _batang('Wiper_Belakang_Bilah', bl, N, .009+.006*np.sin(np.pi*t), .008, 'Plastik', .0080)
    nv = _n(bt.MBG, [pv])[0]; m = F('547,349 525,322 508,308 492,300 455,293 420,290', bt.MKB); A = halusi(np.vstack([[pv+nv*.018], m+_n(bt.MKB, m)*np.array([.018, .020, .020, .019, .018, .0165])[:, None]]), 34); u_ = np.linspace(0, 1, 34); NA = _n(bt.MKB, A); _batang('Wiper_Belakang_Lengan', A, NA, np.interp(u_, [0, .12, .4, 1], [.030, .029, .021, .013]), np.interp(u_, [0, .3, 1], [.016, .011, .007]), 'Plastik_Halus', -.002)
    benda_putar('Wiper_Belakang_Poros', pv, nv, [(-.008, .0175), (.024, .0165), (.032, .0135), (.0345, .007), (.035, .0004)], 'Plastik_Halus', 28, cermin=False)
def wiper_depan():
    """Dua wiper depan sejajar (setir kanan), terparkir di kaki kaca; jalur dibaca dari F3."""
    from .dasar import sinar
    M = bt.KACAD
    def ke(q, naik=0.):
        o, d = sinar('F3', r(q)); O = []
        for e in d: s = np.linspace(.02, .75, 700); p = o+e*((s-o[1])/e[1])[:, None]; g = p[:, 2]-M.f(np.c_[np.clip(p[:, 0], -.68, .68), s])-naik; i = np.where(np.diff(np.sign(g)) != 0)[0]; O.append(p[i[0]] if len(i) else p[np.argmin(np.abs(g))])
        return np.array(O)
    def nr(P): e = 2e-3; q = np.c_[np.clip(P[:, 0], -.66, .66), P[:, 1]]; n = np.c_[-(M.f(q+[e, 0])-M.f(q-[e, 0]))/2/e, -(M.f(q+[0, e])-M.f(q-[0, e]))/2/e, np.ones(len(P))]; return n/np.linalg.norm(n, axis=1)[:, None]
    def tempel(P, naik): z = M.f(np.c_[np.clip(P[:, 0], -.68, .68), P[:, 1]]); Q = np.c_[P[:, :2], z]; return Q+nr(Q)*np.reshape(naik, (-1, 1))
    for i, (bl, ar, pv) in enumerate((('822,480 880,475 940,470 1010,470 1100,480 1190,496', '700,482 800,473 880,466 940,461 985,461', '676,489'), ('1232,503 1300,495 1390,488 1460,491 1540,503', '905,487 1000,490 1100,493 1185,494 1260,486 1330,478 1385,477', '884,492'))):
        t = np.linspace(0, 1, 30); B_ = tempel(halusi(ke(bl), 30), .0); N = nr(B_); w = np.sin(np.pi*t); _batang(f'Wiper_Depan_{i+1}_Karet', B_, N, .004, .0075, 'Karet', .0010); _batang(f'Wiper_Depan_{i+1}_Bilah', B_, N, .010+.007*w, .008, 'Plastik', .0080)
        P0 = ke(pv, .015)[0]; A = ke(ar, .02); n_ = len(A); A = tempel(halusi(np.vstack([P0, A]), 36), np.interp(np.linspace(0, 1, 36), [0, .12, .5, 1], [.024, .027, .026, .0185])); NA = nr(A); u = np.linspace(0, 1, 36); _batang(f'Wiper_Depan_{i+1}_Lengan', A, NA, np.interp(u, [0, .15, .45, 1], [.034, .030, .020, .012]), np.interp(u, [0, .3, 1], [.016, .012, .007]), 'Plastik_Halus', -.002)
        m_ = A[-1]; j_ = np.linalg.norm(B_-m_, axis=1).argmin(); e_ = (B_[min(j_+2, 29)]-B_[j_-2]); e_ /= np.linalg.norm(e_); _batang(f'Wiper_Depan_{i+1}_Pengait', np.array([B_[j_]+e_*v for v in np.linspace(-.024, .024, 6)]), np.repeat(N[j_:j_+1], 6, 0), .017, .014, 'Plastik', .0085); benda_putar(f'Wiper_Depan_{i+1}_Poros', A[0], NA[0], [(-.045, .012), (-.012, .017), (.008, .017), (.014, .013), (.016, .0005)], 'Plastik_Halus', 28, cermin=False); print('wiper', i+1, 'bilah mm', round(np.linalg.norm(np.diff(B_, axis=0), axis=1).sum()*1e3), B_[0].round(3), B_[-1].round(3), 'poros', A[0].round(3))
def ceruk():
    """Ceruk gagang pintu bagasi di bibir atas bumper: miring masuk lalu naik ke balik pintu."""
    b = jatuh(bt.MBG, BAG[BAG[:, 2] < .75]); ta = P((.100, 2.966, b[np.abs(b[:, 0]-.10).argmin(), 2]), (.080, 2.972, .634), (.066, 2.974, .627), (0, 2.975, .626)); ta = halusi(ta, 24); ta[-1, 0] = 0; g = np.linspace(0, 1, 24)[:, None]; r_ = lambda s, z, f: np.c_[ta[:, 0]*f, np.full(24, s), np.maximum(ta[:, 2], z)]
    loft('Ceruk_Gagang', [ta-[0, .0012, .0012], ta-[0, .010, -.001], r_(2.945, .640, .97), r_(2.934, .653, .96), r_(2.930, .672, .96)], 'Cat', cermin=True, sudut=50); duri('Ceruk_Tombol', lambda a, b_, n=0.: Vector((a, HALF_WB-2.944+n*0-b_*.3, .668+b_*.0-n)), [(-.045, -.012), (.045, -.012), (.045, .012), (-.045, .012)], 'Karet', -.004, .004, .002, sr=.006)
    duri('Ceruk_Tutup', lambda a, b_, n=0.: Vector((a, HALF_WB-2.922-n, .688+b_)), [(-.10, -.030), (.10, -.030), (.10, .035), (-.10, .035)], 'Gelap', .000, .030, .0005)
def tutup_derek():
    q = r('842,786 884,786.5 889,790 889,809 884,813 848,812 842,806'); from .bentuk import tembus as tb; M = bt.MPL; P0 = tb(M, q, 'F8', m=(-2.2, 1.4)); L = [tuple(p) for p in M.ke(P0)]; L = bulat(L, .005, 3); L = L if _luas(L) > 0 else L[::-1]; T = Tp(M, 'F8'); k = dict(ab=True, cermin=False, h=.01); cetak('Tutup_Derek_Belakang_Celah', T, L, 'Gelap', -.004, .0002, rt=.0001, **k); cetak('Tutup_Derek_Belakang', T, _geser(L, .0012), 'Plastik', -.004, .0009, rt=.0006, **k)
def sensor(nama, M, c, mat='Cat'):
    c = M.X(M.ke([c]))[0]; n = _n(M, [c])[0]; benda_putar(nama+'_Cincin', c, n, [(-.004, .0135), (.0012, .0130), (.0018, .0118), (.0010, .0095), (-.002, .0093)], mat, 28, tutup=False); benda_putar(nama+'_Muka', c, n, [(-.004, .0086), (.0008, .0084), (.0015, .0074), (.0017, .0004)], mat, 28)
def bumper():
    if bt.MPL is None: bt.pelindung()
    tutup_derek()
    if bt.MBB is None: bt.bumper_belakang()
    sensor('Sensor_Belakang', bt.MBB, (.306, 2.95, .612)); a, b = bt.IN[-1], bt.DB[-1]; sz = lambda z: a[1]+(b[1]-a[1])*(z-a[2])/(b[2]-a[2]); X = lambda p, q, n=0.: Vector((p, HALF_WB-sz(.492+q)-n, .492+q)); pelat_nomor('Belakang', lambda p, q, n=0.: X(p, q, n+.012), .215, .0675); duri('Pelat_Dudukan_Belakang', X, [(-.17, -.045), (.17, -.045), (.17, .045), (-.17, .045)], 'Plastik', -.004, .0085, .002, sr=.01)
    for t, x in (('R', .14), ('L', -.14)): benda_putar('Pelat_Baut_Belakang_'+t, (x, sz(.538)+.0122, .538), (0, 1, .1), [(0, .0062), (.0018, .0060), (.0030, .0045), (.0034, .0003)], 'Krom_Satin', 14, cermin=False)
    for t, k in (('R', 1), ('L', -1)): duri('Lampu_Pelat_'+t, lambda p, q, n=0., k=k: Vector((p+.09*k, HALF_WB-2.966-q, .5715-n)), [(-.022, -.008), (.022, -.008), (.022, .008), (-.022, .008)], 'Lampu_Susu', -.004, .003, .0015, sr=.003)
def semua(): lampu(); lencana(); wiper(); wiper_depan(); ceruk(); bumper()
