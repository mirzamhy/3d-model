"""Muka belakang: lampu selebar mobil (dua bagian + bagian bodi), emblem H, RS, e:HEV, HR-V, pelat, wiper. Kontur F7, urutan nyala dari gambar resmi."""
import math
from .bentuk import *
from .alat import _luas, _geser, bulat
from .dasar import rapat, halusi
from .tambal import loft
from .tempel import *
from .bantu import teks3d
from .bidang import duri, bulat3
from .lambang import lambang_h, emblem_rs, _pt, _cc
_a, _b = TLA[TLA[:, 0] < .600], TLLT[TLLT[:, 0] < .604]
_s = halusi(P(TLA[dekat(TLA, (.607, 3.24, 1.078))], (.611, 3.272, 1.020), U_['tlB']), 14)     # celah pintu bagasi di lampu
_q, _h = gab((_a[::4], 1e-3), (_b[::4], 1e-3), (_s, 1e-3)); MLT = Licin((0, 1, .18), _q, halus=_h, genap=True, lam=1.)
_ta = TLA[TLA[:, 0] > .612]; _q, _h = gab((_s, 1e-3), (_ta[::2], 1e-3), (TLLS[::2], 1e-3), (P(U_['tlF'], U_['smT']), 1e-3)); MLS = Licin((.55, .82, .15), _q, halus=_h, lam=1.)
def _n(M, Q): q = M.ke(Q); return M.X(q, 1.)-M.X(q, 0.)
def lokal(M, x0, z0, w=.12, h=.08, s0=3.35, naik=0.):
    """Bidang setempat M sekitar (x0, z0) sebagai polinom -> X(a, b, n) cepat. a ke kanan, b ke atas."""
    g = np.array([(x0+u*w, s0, z0+v*h) for u in np.linspace(-1, 1, 11) for v in np.linspace(-1, 1, 9)])
    for _ in range(14): g[:, 1] = M.X(M.ke(g))[:, 1]
    f = lambda a, b: np.stack([a**i*b**j for i in range(4) for j in range(4-i)], -1); c = np.linalg.lstsq(f((g[:, 0]-x0)/w, (g[:, 2]-z0)/h), g[:, 1], rcond=None)[0]; S = lambda a, b: float(f(np.float64(a/w), np.float64(b/h))@c)
    e = 1e-3; N = np.array([-(S(e, 0)-S(-e, 0))/2/e, 1, -(S(0, e)-S(0, -e))/2/e]); N /= np.linalg.norm(N)
    return lambda a, b, n=0.: Vector((x0+a+N[0]*(n+naik), HALF_WB-(S(a, b)+N[1]*(n+naik)), z0+b+N[2]*(n+naik)))
def _wadah(nama, T, L, lensa, dalam=.050):
    L = L if _luas(L) > 0 else L[::-1]; q = np.array(rapat(L, .015)); z = np.array([T.P(np.c_[q, np.full(len(q), d)]) for d in (-.0015, -dalam)]); z = np.concatenate([z, z[:, :1]], 1); loft(nama+'_Dinding', z, 'Hitam_Kilap', cermin=nama.endswith('Sisi'), sudut=50)
    k = dict(ab=True, h=.03, cermin=nama.endswith('Sisi')); cetak(nama+'_Rumah', T, L, 'Hitam_Kilap', -dalam-.006, -dalam, rt=0, **k); cetak(nama+'_Lensa', T, _geser(L, .0010), lensa, -.0028, 0, rt=.0010, **k); cetak(nama+'_Bibir', T, _geser(L, .0004), 'Hitam_Kilap', -.012, .0004, rt=.0004, lubang=[_geser(L, .0036)], **k)
def lampu():
    # ---- bagian pintu bagasi, menerus dari kiri ke kanan
    T = Tp(MLT, 'F7', m=(-2.7, -1.0))
    ts = lambda q: [tuple(p) for p in MLT.ke(_jx2(MLT, q))]; R_ = np.vstack([_b-[0, 0, -.0028], _s[::-1][1:-1]-[.0035, 0, 0], _a[::-1]-[0, 0, .0030]]); R_ = R_[R_[:, 0] > .004]; Q = np.array(ts(R_)); Q = np.vstack([Q, (Q*[-1, 1])[::-1]]); L = [tuple(p) for p in Q]; N1 = 'Lampu_Belakang_Bagasi'; _wadah(N1, T, L, 'Lensa_Asap')
    # bilah atas: penuh selebar pintu, terputus emblem
    px = lambda s, n=0.: np.array(T.px(s, n)); at, bw = px('770,684 900,689 1080,695 1200,697 1316,699', -.010), px('770,697 900,705 1080,713 1200,716 1316,717', -.010); at[0, 0] = bw[0, 0] = 0; tl = [tuple(p) for p in np.vstack([bw, at[::-1]])]; tl2 = tl[1:5]+tl[5:9]
    P1 = np.vstack([bw, at[::-1][:-1], [at[0]]]); P1 = np.vstack([P1[:len(bw)], at[::-1], (at*[-1, 1])[1:], (bw*[-1, 1])[::-1][:-1]]); k = dict(cermin=False, h=.03)
    cetak('Lampu_Rem_Bilah', T, [tuple(p) for p in P1], 'LED_Merah', -.022, -.0085, rt=.0025, ab=True, **k)
    c0 = (at+bw)/2; lis('Lampu_Rem_Tepi', T, '760,699.5 900,708 1080,716 1200,719 1318,720', .0022, 'Krom_Satin', -.018, -.0065, rt=.0007)
    cetak('Lampu_Atas_Alas', T, '765,658 900,663 1080,669 1200,672 1322,674 1318,690 1200,689 1080,686 900,681 765,676', 'Reflektor_Merah_Gelap' if 0 else 'Gelap_Halus', -.040, -.018, rt=.002)
    # panel hitam tengah sampai garis miring
    cetak('Lampu_Panel_Tengah', T, '765,703 900,711 1042,718 1062,727 1130,790 1118,783 1098,775 1064,772 900,764 765,757', 'Hitam_Kilap', -.030, -.0050, rt=.002, sr=.001)
    lis('Lampu_Panel_Garis', T, '1046,719 1066,729 1150,806 1170,817 1200,820 1322,814', .0022, 'Krom_Gelap', -.026, -.0040, rt=.0007)
    # ruang dalam: pemandu cahaya bawah, sein, mundur
    cetak('Lampu_Ruang_Alas', T, '1078,722 1324,722 1324,811 1200,815 1172,811 1152,800', 'Gelap_Halus', -.046, -.038, rt=.001)
    cetak('Lampu_Rem_Bawah', T, '1186,752 1240,751 1318,747 1318,762 1240,766 1196,768', 'LED_Merah', -.030, -.0100, rt=.0025, sr=.002)
    cetak('Lampu_Pemandu', T, '1088,731 1110,734 1186,781 1200,784 1318,776 1318,800 1200,807 1178,803 1158,792', 'Lampu_Susu_Gelap' if 0 else 'Asap', -.034, -.0125, rt=.003, sr=.002)
    cetak('Lampu_Mundur', T, '1172,722 1238,722 1238,746 1190,747 1176,739', 'Reflektor', -.036, -.022, rt=.003, sr=.002); cetak('Sein_Belakang_Dalam', T, '1244,722 1318,722 1318,743 1244,746', 'Merah_Gelap', -.036, -.020, rt=.003, sr=.002)
    for i in range(6): u = 1180+i*10.5; lis(f'Lampu_Mundur_Rusuk_{i}', T, f'{u},724 {u},745', .0040, 'Reflektor_Putih', -.026, -.0195, rt=.0015)
    # ---- bagian bodi (dibungkus sampai samping)
    T = Tp(MLS, 'F7', m=(-2.7, -1.0)); N2 = 'Lampu_Belakang_Sisi'; R_ = np.vstack([_s[1:-1]+[.0040, 0, 0], (TLLS[::-1]+[0, 0, .0032])[1:-1], (_ta[::-1]-[.0010, 0, .0030])]); L = [tuple(p) for p in MLS.ke(_jx2(MLS, R_))]; _wadah(N2, T, L, 'Lensa_Asap')
    cetak('Lampu_Rem_Bilah_Sisi', T, '1364,700 1440,699 1500,695 1542,689 1553,690 1542,700 1500,710 1440,715 1364,717', 'LED_Merah', -.022, -.0085, rt=.0025, sr=.0015); lis('Lampu_Rem_Tepi_Sisi', T, '1350,720 1440,718 1500,713 1550,702 1590,686 1618,674', .0022, 'Krom_Satin', -.018, -.0065, rt=.0007)
    cetak('Lampu_Atas_Alas_Sisi', T, '1358,679 1460,676 1540,668 1590,661 1600,664 1570,680 1500,690 1440,693 1358,694', 'Gelap_Halus', -.040, -.018, rt=.002)
    cetak('Lampu_Rem_Bawah_Sisi', T, '1364,752 1430,749 1486,740 1500,740 1490,750 1430,763 1364,767', 'LED_Merah', -.030, -.0100, rt=.0025, sr=.002)
    cetak('Lampu_Ruang_Alas_Sisi', T, '1350,723 1440,721 1540,711 1590,700 1614,692 1600,728 1575,752 1535,773 1490,786 1440,795 1350,806', 'Gelap_Halus', -.046, -.038, rt=.001)
    cetak('Lampu_Pemandu_Sisi', T, '1362,776 1440,770 1510,755 1552,738 1556,744 1520,768 1440,787 1362,795', 'Asap', -.034, -.0125, rt=.003, sr=.002); cetak('Sein_Belakang_Sisi', T, '1364,724 1440,722 1498,717 1488,735 1430,744 1364,747', 'Merah_Gelap', -.036, -.020, rt=.003, sr=.002)
    cetak('Reflektor_Sudut', T, '1562,706 1610,690 1598,724 1572,746 1556,752', 'Reflektor', -.040, -.018, rt=.003, sr=.002)
    for i in range(4): lis(f'Reflektor_Sudut_Rusuk_{i}', T, f'{1570+i*10},{708-i*3.6} {1566+i*9.5},{742-i*8}', .0045, 'Reflektor_Putih', -.026, -.0150, rt=.0015)
def _jx2(M, L):
    L = np.array(L, float); n = M.R[2]
    for _ in range(12): X = M.X(M.ke(L)); L = L+((X-L)@n/n[1])[:, None]*[0, 1, 0]
    return L
def lencana():
    X = lokal(MLT, 0, 1.0310, .09, .06, naik=.0125); K = [(a*.0505, b*.0555) for a, b in ((-.62, -1), (.62, -1), (.90, -.86), (1, -.55), (1, .62), (.88, .90), (.60, 1), (-.60, 1), (-.88, .90), (-1, .62), (-1, -.55), (-.90, -.86))]; duri('Emblem_Belakang_Dudukan', X, bulat(K, .010, 4), 'Hitam_Kilap', -.050, .0205, .0045); lambang_h('Emblem_Belakang', lambda a, b, n=0.: X(a, b, .0205+n), .0900)
    emblem_rs('Emblem_RS_Belakang', lokal(MBG, .5105, .7595, .06, .03), .0880)
    ehev('Emblem_eHEV', lokal(MBG, .5075, .7320, .06, .03), .0820)
    X = lokal(MBG, -.489, .7505, .11, .03); teks3d('Huruf_HRV', 'HR-V', X, .1200, 'Krom', tebal=.0030, font='C:/Windows/Fonts/ariali.ttf')
def ehev(nama, X, lebar):
    """Lencana e:HEV: kotak krom berhuruf biru, lalu HEV krom."""
    k = lebar/76.; duri(nama+'_Kotak', X, [(a*k, b*k) for a, b in ((-38, -8), (-14, -8), (-11, 8), (-35, 8))], 'Krom', -.0006, .0018, .0004, sr=.0006); teks3d(nama+'_e', 'e:', lambda a, b, n=0.: X(a-24.5*k, b+.5*k, .0016+n), 15*k, 'Biru_Emblem', tebal=.0008, font='C:/Windows/Fonts/ariblk.ttf'); teks3d(nama+'_HEV', 'HEV', lambda a, b, n=0.: X(a+13*k, b, n), 46*k, 'Krom', tebal=.0022, font='C:/Windows/Fonts/ariali.ttf')
def pelat_nomor(nm, X, a, b, teks='HR-V RS'):
    duri('Pelat_'+nm, X, [(-a, -b), (a, -b), (a, b), (-a, b)], 'Pelat_Putih', -.004, .0004, .0004, sr=.009); L = lambda k: bulat([(-a+k, -b+k), (a-k, -b+k), (a-k, b-k), (-a+k, b-k)], .008-k); duri('Pelat_Bingkai_'+nm, X, L(.0005), 'Pelat_Putih', .0002, .0016, .0005, [L(.0035)]); teks3d('Pelat_Huruf_'+nm, teks, lambda u, v, n: X(u, v, .0004+n), a*2*.80, 'Huruf', tebal=.0008, font='C:/Windows/Fonts/ariblk.ttf')
def pelat():
    s = 3.3710; pelat_nomor('Belakang', lambda a, b, n=0.: Vector((a, HALF_WB-s+b*.285-n, .7335+b)), .215, .0675); duri('Pelat_Dudukan_Belakang', lambda a, b, n=0.: Vector((a, HALF_WB-s+b*.285-n, .7335+b)), [(-.15, -.05), (.15, -.05), (.15, .075), (-.15, .075)], 'Plastik', -.016, -.0045, .002, sr=.01)
    for i, x in enumerate((-.135, .135)): duri(f'Lampu_Pelat_{i}', lambda a, b, n=0.: Vector((x+a, HALF_WB-3.378-b, .8395-n)), [(-.022, -.007), (.022, -.007), (.022, .007), (-.022, .007)], 'Lampu_Susu', -.004, .0030, .001, sr=.003)
    duri('Tombol_Bagasi', lambda a, b, n=0.: Vector((a, HALF_WB-3.378-b, .8395-n)), [(-.042, -.009), (.042, -.009), (.042, .009), (-.042, .009)], 'Karet', -.004, .0050, .0015, sr=.004); benda_putar('Kamera_Belakang', (.078, 3.380, .8400), (0, .25, -1), [(-.002, .0095), (.0060, .0095), (.0080, .0078), (.0082, .0045), (.0070, .0001)], 'Hitam_Kilap', 24, cermin=False)
    sF = -.9225; pelat_nomor('Depan', lambda a, b, n=0.: Vector((-a, HALF_WB-sF+n, .4950+b)), .215, .0675); duri('Pelat_Dudukan_Depan', lambda a, b, n=0.: Vector((-a, HALF_WB-sF+n, .4950+b)), [(-.19, -.056), (.19, -.056), (.19, .080), (-.19, .080)], 'Plastik', -.030, -.0045, .002, sr=.01)
def _batang(nama, P, N, w, t, mat, naik=0.):
    """Batang pipih di sepanjang garis P (x,s,z) dengan normal N: lebar w, tebal t."""
    P = np.array(P, float); n = len(P); N = np.broadcast_to(np.array(N, float), P.shape); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; S = np.cross(d, N); S /= np.linalg.norm(S, axis=1)[:, None]; w, t, naik = (np.broadcast_to(np.array(v, float), (n,)) for v in (w, t, naik)); i = np.r_[0, range(n), n-1]; e = np.r_[.35, np.ones(n), .35]; ds = np.r_[-1, np.zeros(n), 1][:, None]*.0015*d[i]
    return loft(nama, [P[i]+ds+S[i]*(w[i]*e*a)[:, None]+N[i]*(naik[i]+t[i]*(b*e+(1-e)*.5))[:, None] for a, b in ((-.5, 0), (-.5, .55), (-.30, 1), (.30, 1), (.5, .55), (.5, 0), (-.5, 0))], mat, sudut=40, tutup=False, ujung=(False, False))
def wiper():
    """Wiper belakang: poros di kiri tengah kaki kaca, lengan lebar menipis, bilah menyender di kaca (F7)."""
    # letak lengan dan bilah: potongan F2 (kiri) dan F7 (kanan), selisih 1-3 mm
    F = lambda uv: tembus(MKB, r(uv), 'F7', m=(-.9, .9), c=(0, 3.15, 1.2)); bl = halusi(F('893,534 950,533 1050,529 1150,527 1268,528'), 28); N = _n(MKB, bl); t = np.linspace(0, 1, 28)
    _batang('Wiper_Belakang_Karet', bl, N, .005, .0090, 'Karet', .0010); _batang('Wiper_Belakang_Bilah', bl, N, .020+.010*np.sin(np.pi*t)**.6, .0165, 'Plastik', .0085)
    ar = jatuh(MKB, halusi(bulat3([(-.010, 3.2, 1.158), (-.010, 3.2, 1.203), (.020, 3.2, 1.2115), (.169, 3.18, 1.2105), (.345, 3.16, 1.2010)], .026, 7), 46)); NA = _n(MKB, ar); c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ar, axis=0), axis=1))]; u = c/c[-1]
    for q in ((-.012, 3.217, 1.216), (.024, 3.218, 1.225), (.169, 3.187, 1.227), (.328, 3.184, 1.218), (.470, 3.150, 1.187)): g = jatuh(MKB, np.array([q])); print('WIP tinggi dari kaca mm', q[0], ((np.array(q)-g[0])@_n(MKB, g)[0]*1e3).round(1))
    _batang('Wiper_Belakang_Lengan', ar, NA, np.interp(u, [0, .10, .35, .85, 1], [.034, .037, .033, .027, .015]), np.interp(u, [0, .12, .5, 1], [.024, .028, .021, .009]), 'Plastik_Halus', np.interp(u, [0, .10, .25, .8, 1], [.001, .010, .014, .021, .023]))
    benda_putar('Wiper_Belakang_Poros', ar[0], NA[0], [(-.010, .0180), (.012, .0180), (.0205, .0160), (.0240, .0080), (.0245, .0004)], 'Plastik_Halus', 28, cermin=False); print('wiper belakang mm', round(np.linalg.norm(np.diff(bl, axis=0), axis=1).sum()*1e3), ar[0].round(3), bl[-1].round(3))
def wiper_depan():
    """Dua wiper depan, setir kanan: bilah 650 mm sisi pengemudi, 400 mm sisi penumpang, terparkir di kaki kaca."""
    def di_(x, s): q = np.c_[np.atleast_1d(x), np.atleast_1d(s), np.full(np.size(x), 1.12)]; return _jz(q)
    def _jz(q):
        q = np.array(q, float); n = KACAD.R[2]
        for _ in range(20): X = KACAD.X(KACAD.ke(q)); q[:, 2] += (X-q)@n/n[2]
        return q
    ks = lambda x: .205+.20*np.abs(x)**2.2
    for i, (x0, x1, pv, ps) in enumerate(((.690, .045, -.040, .185), (-.110, -.505, -.560, .215))):
        x = np.linspace(x1, x0, 30); t = np.linspace(0, 1, 30); B_ = di_(x, ks(x)+.030); N = _n(KACAD, B_); _batang(f'Wiper_Depan_{i+1}_Karet', B_, N, .004, .0085, 'Karet', .0010); _batang(f'Wiper_Depan_{i+1}_Bilah', B_, N, .012+.008*np.sin(np.pi*t), .009, 'Plastik', .0088)
        xm = (x0+x1)/2; xa = np.linspace(pv, xm, 34); w = np.linspace(0, 1, 34); A = di_(xa, np.interp(w, [0, .25, .6, 1], [ps, ks(pv+(xm-pv)*.25)-.004, ks(pv+(xm-pv)*.6)+.012, ks(xm)+.028])); A = halusi(A[::3], 34); NA = _n(KACAD, A); A = A+NA*np.interp(w, [0, .12, .5, 1], [.024, .027, .026, .0185])[:, None]; _batang(f'Wiper_Depan_{i+1}_Lengan', A, NA, np.interp(w, [0, .15, .45, 1], [.034, .030, .020, .012]), np.interp(w, [0, .3, 1], [.016, .012, .007]), 'Plastik_Halus', -.002)
        benda_putar(f'Wiper_Depan_{i+1}_Poros', A[0], NA[0], [(-.045, .012), (-.012, .017), (.008, .017), (.014, .013), (.016, .0005)], 'Plastik_Halus', 28, cermin=False)
def celah():
    """Selubung gelap di balik celah pintu bagasi dan lampu."""
    L = np.vstack([BAGB, _s[1:-1][::-1] if _s[0, 2] > _s[-1, 2] else _s[1:-1]]); L = halusi(L[::4], 90); loft('Bagasi_Selubung_Celah', [L+np.array(d) for d in ((-.014, -.032, .012), (.0, -.034, .0), (.018, -.028, -.014))], 'Gelap', cermin=True, sudut=60)
def semua(): celah(); lampu(); lencana(); pelat(); wiper(); wiper_depan()
