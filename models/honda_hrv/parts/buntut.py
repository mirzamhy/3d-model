"""Bumper belakang hitam: rak atas, muka tengah dengan lis krom, reflektor, sensor, sirip sudut ke lengkung roda. Titik kunci ditriangulasi F7 x F4 (sisa 0.2-1.8 px)."""
from .muka import *
from .muka import _k, _ccw
from .tambal import contoh
_kb, _ba = _k(K('krB')), _k(BBA)
kb = lambda x: np.c_[x, np.interp(x, [0, .15, .30, .45, .58, .64, .70, .735], [3.4460, 3.4400, 3.4300, 3.4110, 3.3860, 3.3670, 3.3400, 3.3140]), np.interp(x, [0, .3, .5, .6, .7, .735], [.4855, .4800, .4785, .4760, .4710, .4680])]
x_ = np.linspace(0, .70, 24)
RAK = licin(P((0, 3.468, .6040), (.15, 3.4660, .6040), (.30, 3.4600, .6045), (.45, 3.4490, .6045), (.58, 3.4270, .6040), (.65, 3.3980, .6030), (.700, 3.3600, .5990), (.732, 3.3200, .5860), (.748, 3.2900, .5740)), .02, 40)
BWP = licin(P((0, 3.4380, .4050), (.20, 3.4380, .4080), (.40, 3.4160, .4060), (.50, 3.3880, .3860), (.56, 3.3560, .3560), (.62, 3.3220, .3420), (.68, 3.2920, .3380), (.722, 3.2620, .3460)), .02, 40)
SIR_ = halusi(P((.748, 3.2900, .5740), (.771, 3.2600, .5400), (.795, 3.2150, .5080), (.822, 3.1100, .4830), (.853, 2.9960, .4660)), 30)
SIB = halusi(P((.722, 3.2550, .3460), (.745, 3.2000, .3500), (.788, 3.1250, .3760), (.820, 3.0650, .3960), (.8435, 2.9980, .4080)), 30)
_m, _z = gab((RAK[::2], 1e-3), (kb(np.linspace(0, .735, 20)), 1e-3), (BWP[::2]+[0, 0, 0], 2e-3)); MPD = Licin((.30, .95, 0), _m, halus=_z, genap=True, lam=.3)
def semua():
    n = 56; C_ = lambda q: contoh(q, n); xk = np.r_[np.linspace(0, .70, 40), .720, .735]
    g = _ba[_ba[:, 0] < .752]; g = np.vstack([g, [.752, 3.268, .562]]); g = C_(licin(g, .3, 60)); k = kb(xk); rk = C_(RAK); b = C_(BWP); k = C_(np.vstack([k, [.745, 3.296, .4600]])); f = lambda q, ds, dz, dx=0.: q+[dx, ds, dz]
    # lipatan: tepi luar muka tengah melipat ke dalam di x ~.747
    pz = lambda wp, wz, ds=0.: np.c_[k[:, :2]*(1-wp)+b[:, :2]*wp+[0, ds], k[:, 2]*(1-wz)+b[:, 2]*wz]
    baris = [f(g, -.030, -.012), f(g, .002, -.0105), rk*.82+g*.18+[0, 0, .0010], f(rk, -.003, .0010), f(rk, .0006, -.0018), f(rk, -.0010, -.0065), rk*.72+k*.28+[0, -.0075, 0], rk*.35+k*.65+[0, -.0055, 0], f(k, -.001, .0110), f(k, -.0015, -.0110), pz(.04, .38), pz(.05, .44, -.007), pz(.22, .72, -.004), pz(.55, .91), b, f(b, -.008, -.004), f(b, -.06, -.002)]
    loft('Bumper_Belakang_Hitam', baris, HK, cermin=True, sudut=38)
    # pipi lipatan menutup sisi muka tengah
    loft('Bumper_Belakang_Pipi', [np.array([q[-1] for q in baris[1:15]])+o for o in ([0, 0, 0], [-.004, -.018, -.001], [-.030, -.055, -.002])], HK, cermin=True, sudut=60)
    # sirip sudut
    e, h = SIR_, SIB; t = np.linspace(0, 1, 30)[:, None]; it = BBA[BBA[:, 0] > .745]; i_ = contoh(np.vstack([[.752, 3.262, .560], it[(it[:, 0] > .76) & (it[:, 1] > 3.02)], [.838, 2.992, .476]]), 30)-[0, 0, .008]; c = np.sin(np.pi*t)
    loft('Sirip_Belakang', [i_-[.03, 0, .002], i_, e*.7+i_*.3+[0, 0, .001], e+[-.0015, 0, .0012], e+[.0002, 0, -.0008], e*.93+h*.07-[.006, .002, 0]*(1-t*.6), e*.62+h*.38-[.012, .010, 0]*(1-t*.75), e*.30+h*.70-[.006, .006, 0]*(1-t*.6), h, h-[.006, .003, .003], h-[.05, .02, 0]], HK, cermin=True, sudut=40)
    a, z = [np.array([q[-1] for q in ([i_-[.03, 0, .002]], [e], [e*.62+h*.38-[.003, .0025, 0]], [h])]).reshape(-1, 3), None]
    ta = np.array([i_[-1]-[0, 0, .001], e[-1], (e*.93+h*.07)[-1]-[.0024, .0008, 0], (e*.62+h*.38)[-1]-[.003, .0025, 0], (e*.30+h*.70)[-1]-[.0024, .0024, 0], h[-1]]); loft('Sirip_Belakang_Ujung', [ta, ta-[.006, .006, 0], ta-[.05, .006, 0]], HK, cermin=True, sudut=40)
    # lis krom: ujung meruncing serong
    x = np.r_[np.linspace(0, .64, 40), np.linspace(.655, .713, 10)]; q = kb(x); lb = np.full(50, .0088); hi = np.interp(x, [0, .690, .713], [.0088, .0088, -.0085]); N = np.gradient(q, axis=0); N = np.c_[-N[:, 1], N[:, 0], 0*x]; N /= np.linalg.norm(N, axis=1)[:, None]; V = lambda d, z: q+N*d+np.c_[0*x, 0*x, np.broadcast_to(z, x.shape)]
    loft('Lis_Krom_Bumper_Belakang', [V(-.010, hi), V(.0010, hi), V(.0052, hi-.0022), V(.0060, (hi-lb)*.5-.001), V(.0050, -lb+.0022), V(.0010, -lb), V(-.010, -lb)], 'Krom', cermin=True, sudut=50)
    T = Tp(MPD, 'F7'); c = lambda n, uv, m, a, b, **k: cetak(n, T, uv, m, a, b, h=.03, **k)
    ref = '1136,1339 1150,1337 1300,1351.5 1370,1364 1404,1382 1300,1378.5 1200,1366 1133,1356'; c('Reflektor_Alur', '1096,1347 1133,1333 1150,1332 1300,1346.5 1375,1360 1412,1386 1300,1383 1200,1372 1120,1360', HP, -.012, -.0045, rt=.002, sr=.003); c('Reflektor_Belakang', ref, 'Merah_Samping', -.010, -.0012, rt=.0012, sr=.003)
    T2 = Tp(MPD, 'F2')
    for i, uv in enumerate(('1640,1280', '1925,1228')): a_, b_ = T2.px(uv, -.006)[0]; cetak(f'Sensor_Belakang_{i}', T, lingkar(a_, b_, .0095, 20), HP, -.012, -.0044, ab=True, rt=.0008); cetak(f'Sensor_Belakang_Ring_{i}', T, lingkar(a_, b_, .0112, 20), 'Gelap', -.012, -.0054, ab=True, rt=.0004)
    x = np.linspace(0, .80, 30); s = np.interp(x, [0, .4, .6, .7, .8], [3.40, 3.37, 3.31, 3.22, 3.06]); loft('Bumper_Belakang_Dinding', [np.c_[x, s-d, np.full(30, z)] for d, z in ((0, .62), (0, .42), (.16, .40))], 'Gelap', cermin=True)
