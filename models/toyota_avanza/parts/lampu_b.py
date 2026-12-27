"""Muka belakang: lampu belakang (sisi dan pintu), reflektor bumper, pelat, emblem, huruf, wiper, lampu rem atas, sensor."""
import math
import bmesh
from mathutils import Vector
from . import buntut
from .bentuk import *
from .buntut import BAG, KACAB, SG
from .sudut import titik
from .muka import bagi_n
from .tambal import loft
from .alat import bulat, _geser, _luas, putar, lingkar
from .bantu import cor, teks3d, cekung
from .common import new_obj, B, pchip
from .lampu import bilah, bidang, lambang, pelat_nomor, KIRI, _p, _rapat
class Balik:
    def balik(k, foto, uv, n=0.):
        g = getattr(k, '_g', None) or {}; k._g = g
        if (foto, n) not in g: U, V_ = np.meshgrid(np.linspace(*k.ru, 91), np.linspace(*k.rv, 46), indexing='ij'); g[foto, n] = (np.c_[U.ravel(), V_.ravel()], k._pr(foto, U.ravel(), V_.ravel(), n))
        q, p = g[foto, n]; uv = np.atleast_2d(uv); r = q[[((p-w)**2).sum(1).argmin() for w in uv]].astype(float); e = .002
        for _ in range(4):
            p0 = k._pr(foto, r[:, 0], r[:, 1], n); eu = np.where(r[:, 0]+e > k.ru[1], -e, e); ev = np.where(r[:, 1]+e > k.rv[1], -e, e); Ja = np.stack([(k._pr(foto, r[:, 0]+eu, r[:, 1], n)-p0)/eu[:, None], (k._pr(foto, r[:, 0], r[:, 1]+ev, n)-p0)/ev[:, None]], 2); r += np.clip(np.linalg.solve(Ja+np.eye(2)*1e-6, (uv-p0)[..., None])[..., 0], -.03, .03); r = np.clip(r, [k.ru[0], k.rv[0]], [k.ru[1], k.rv[1]])
        return r
    def _pr(k, foto, u, v, n): Q = k.X(u, v, n); return proy(foto, Q*[-1, 1, 1] if foto in KIRI and k.cermin else Q)
class KulitSudut(Balik):
    """Lampu sisi: u sepanjang lampu dari ujung depan melingkari sudut ke celah pintu, v bawah-atas."""
    ru, rv, cermin = (.0, 1.), (-.05, 1.05), True
    def __init__(k):
        at = np.array([(*SISI.X([(s, z)])[0],) for s, z in ((3.2425, 1.0975), (3.262, 1.1085), (3.33, 1.1225), (3.40, 1.1295))]+[(.7013, 3.5073, 1.1325), (.661, 3.513, 1.1335), (.6035, 3.520, 1.1315)]); bw = np.array([(*SISI.X([(s, z)])[0],) for s, z in ((3.2425, 1.0925), (3.262, 1.0815), (3.34, 1.0475))]+[(.779, 3.424, 1.0155), (.760, 3.492, 1.0005), (.690, 3.530, .9995), (.6035, 3.556, .9965)])
        qt, qb = at[:, 1]-at[:, 0], bw[:, 1]-bw[:, 0]; k.q = np.linspace(max(qt[0], qb[0]), 2.9165, 201); k.t = np.linspace(0, 1, 201); k.zt = pchip(qt, at[:, 2], k.q); k.zb = pchip(qb, bw[:, 2], k.q); P_ = titik(k.q, (k.zt+k.zb)/2); k.L = np.linalg.norm(np.diff(P_, axis=0), axis=1).sum(); k.H = .110
    def P(k, u, v): u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float)); q = np.interp(u, k.t, k.q)+(u-np.clip(u, 0, 1))*(k.q[-1]-k.q[0]); zt, zb = np.interp(u, k.t, k.zt), np.interp(u, k.t, k.zb); q = q+.0345*np.clip(1-v, 0, 1.1)*np.clip((u-.45)/.55, 0, 1)**2; return titik(q, zb+(zt-zb)*v).reshape(u.shape+(3,))
    def X(k, u, v, n=0.):
        """Dibaca dari tabel titik dan normal (sekali hitung) supaya pencarian piksel cepat."""
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float)); nu, nv, v0, v1 = 161, 33, -.10, 1.10
        if not hasattr(k, 'tp'): U, V_ = np.meshgrid(np.linspace(0, 1, nu), np.linspace(v0, v1, nv), indexing='ij'); k.tp = k.P(U, V_); N = np.cross(np.gradient(k.tp, axis=0), np.gradient(k.tp, axis=1)); N /= np.linalg.norm(N, axis=2)[..., None]; k.tn = N*np.sign((N*[1, 1, 0]).sum(2))[..., None]
        i = np.clip(u*(nu-1), 0, nu-1.0001); j = np.clip((v-v0)/(v1-v0)*(nv-1), 0, nv-1.0001); a, b = i.astype(int), j.astype(int); p, w = (i-a)[..., None], (j-b)[..., None]; g = lambda T: T[a, b]*(1-p)*(1-w)+T[a+1, b]*p*(1-w)+T[a, b+1]*(1-p)*w+T[a+1, b+1]*p*w; return g(k.tp)+g(k.tn)*np.asarray(n)[..., None]
class KulitBag(Balik):
    """Lampu pintu bagasi: u = x, v = z langsung di permukaan pintu."""
    ru, rv, cermin, L, H = (.22, .66), (.96, 1.16), True, 1., 1.
    def X(k, u, v, n=0.): u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float)); return BAG.X(np.c_[u.ravel(), v.ravel()], np.broadcast_to(np.asarray(n, float), u.shape).ravel()+1e-12).reshape(u.shape+(3,))
class KulitKaca(Balik):
    def __init__(k, M, ru, rv): k.M, k.ru, k.rv, k.cermin, k.L, k.H = M, ru, rv, False, 1., 1.
    def X(k, u, v, n=0.): u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float)); return k.M.X(np.c_[u.ravel(), v.ravel()], np.broadcast_to(np.asarray(n, float), u.shape).ravel()+1e-12).reshape(u.shape+(3,))
def _isi(nama, k, P, t0, t1, mat, r=.001, bul=0., h=.010, cermin=True):
    P = [tuple(p) for p in np.array(P)*[k.L, k.H]]; P = bulat(P, bul, 4) if bul else P; bm = bmesh.new(); cor(bm, bidang(k), _rapat(P, h), (), t0, t1, 0, r); return new_obj(nama, bm, mat, mirror=cermin, sharp_angle=40)
def _bak(nama, k, K, dalam):
    """Rumah lampu: dasar dan dinding hitam."""
    K = [tuple(p) for p in np.array(K)*[k.L, k.H]]; K = K if _luas(K) > 0 else K[::-1]; K = _rapat(K, .012); bm = bmesh.new(); X = bidang(k); cor(bm, X, _geser(K, -.002), [_geser(K, .0012)], -dalam, -.0035, 0, 0); cor(bm, X, _geser(K, -.002), (), -dalam-.003, -dalam, 0, 0); new_obj(nama, bm, 'Gelap', mirror=True, sharp_angle=40)
def _lensa(nama, k, K, mat):
    K = [tuple(p) for p in np.array(K)*[k.L, k.H]]; K = K if _luas(K) > 0 else K[::-1]; bm = bmesh.new(); cor(bm, bidang(k), _rapat(K, .009), (), -.004, 0, 0, .0016); new_obj(nama, bm, mat, mirror=True, sharp_angle=50)
def lampu_sisi():
    k = KulitSudut(); f = lambda s, n: k.balik('W6', _p(s), n); u = np.linspace(0, 1, 60); K = np.vstack([np.c_[u, 0*u], np.c_[u[::-1], 0*u+1]]); K = K+np.where(K[:, :1] < .01, [[.004, 0]], 0)
    _bak('Lampu_Belakang_Rumah', k, K, .040)
    n = np.linspace(0, 1, 9); loft('Lampu_Belakang_Lensa', k.X(*np.meshgrid(np.linspace(0, 1, 70), n, indexing='ij'), 0.)*1, 'Lensa_Asap', cermin=True, sudut=50)
    bilah('Lampu_Belakang_Garis_Merah', k, f('1552,553 1500,551 1440,553 1408,560 1390,580 1378,610 1368,652', -.012), f('1552,575 1500,573 1452,575 1428,585 1412,606 1402,631 1393,660', -.012), -.012, 'LED_Merah', m=50, tebal=.018, r=.002, cb=.003)
    bilah('Lampu_Belakang_Merah_Gelap', k, f('1552,577 1500,575 1453,577 1430,587 1414,607 1404,632 1396,660', -.018), f('1552,609 1500,611 1468,614 1448,626 1432,645 1420,663', -.018), -.018, 'Merah_Gelap', m=40, tebal=.014, r=.002, cb=.002)
    bilah('Lampu_Belakang_Alis', k, f('1552,539 1500,536 1430,534 1380,540 1340,552', -.014), f('1552,551 1500,549 1440,551 1406,558 1384,576', -.014), -.014, 'Merah_Gelap', m=40, tebal=.018, r=.002, cb=.001)
    _corong('Lampu_Belakang_Mundur', k, f('1470,617 1552,614 1552,660 1428,661 1449,631', -.014), -.014, .020); _corong('Lampu_Belakang_Sein', k, f('1262,583 1340,571 1366,590 1356,625 1340,644 1310,625', -.012), -.012, .033, lampu='Sein')
    bilah('Lampu_Belakang_Bibir', k, [(a, .055) for a in np.linspace(.30, 1, 30)], [(a, .001) for a in np.linspace(.30, 1, 30)], .0003, 'Plastik_Halus', m=40, tebal=.004, r=.0008)
def _corong(nama, k, c, n0, dalam, lampu=None):
    c = np.array(bulat([tuple(p) for p in c*[k.L, k.H]], .006, 5)); c = c if _luas([tuple(p) for p in c]) > 0 else c[::-1]; m = c.mean(0); R = []
    for t, d in ((1, 0), (.96, -.001), (.90, -.006), (.76, -.6*dalam), (.5, -.88*dalam), (.2, -dalam)): q = m*(1-t)+c*t; R.append(k.X(q[:, 0]/k.L, q[:, 1]/k.H, n0+d))
    loft(nama, R, 'Reflektor', tutup=True, ujung=(False, True), cermin=True, sudut=35); o = k.X(m[0]/k.L, m[1]/k.H, n0-dalam); w = k.X(m[0]/k.L, m[1]/k.H, n0); a = (w-o)/np.linalg.norm(w-o); bm = bmesh.new(); putar(bm, B(*o), Vector((a[0], -a[1], a[2])), [(0, .0055), (.009, .0055), (.013, .0040), (.015, .0010)], 20); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); new_obj(nama+'_Bohlam', bm, lampu or 'LED', mirror=True, sharp_angle=40)
def lampu_pintu():
    k = KulitBag(); f = lambda s, n: k.balik('W6', _p(s), n); at = [(.599, 1.1325), (.50, 1.1318), (.40, 1.1283), (.32, 1.1223), (.2585, 1.1165)]; bw = [(.290, 1.0815), (.38, 1.0687), (.44, 1.0567), (.50, 1.0377), (.55, 1.0177), (.5925, 1.0)]; K = np.array(at+bw)
    _bak('Lampu_Pintu_Rumah', k, K, .034); _lensa('Lampu_Pintu_Lensa', k, K, 'Lensa_Asap')
    bilah('Lampu_Pintu_Garis_Merah', k, f('1574,552 1650,553 1720,555 1792,558', -.012), f('1574,573 1650,574 1720,574 1786,575', -.012), -.012, 'LED_Merah', m=30, tebal=.016, r=.002, cb=.003)
    bilah('Lampu_Pintu_Merah_Gelap', k, f('1572,576 1650,577 1720,577 1784,578', -.018), f('1570,609 1650,607 1700,597 1770,582', -.018), -.018, 'Merah_Gelap', m=30, tebal=.012, r=.002, cb=.002)
    _corong('Lampu_Pintu_Mundur', k, f('1572,614 1636,612 1590,648 1573,656', -.012), -.012, .0255)
    _isi('Lampu_Pintu_Ujung', k, f('1795,551 1812,548 1800,576 1790,574', -.008), -.024, -.008, 'Reflektor')
    b = np.array(bw); c = b+[.0, .0]; g = c.copy(); g[:, 1] += [.004, .0055, .0065, .008, .0085, .009]; g[:, 0] += [0, 0, 0, 0, 0, 0]; bilah('Lampu_Pintu_Bibir', k, g, c, .0003, 'Plastik_Halus', m=40, tebal=.004, r=.0008)
def reflektor():
    if not SG: raise RuntimeError('bumper belakang harus dibangun dulu')
    T_ = np.vstack([SG['E3-E5'], SG['E5-E4'][1:], SG['E4-E1'][1:], SG['E1-E2'][1:], SG['E2-E3'][1:-1]]); isi = [(.72, 3.522, .515), (.66, 3.536, .512), (.58, 3.556, .515), (.50, 3.576, .527), (.74, 3.512, .510), (.62, 3.545, .490)]
    M = Medan('B', np.vstack([T_-[0, .012, 0], isi]), halus=2e-5); lembar('Reflektor_Rumah', M, [(p[0], p[2]) for p in T_], mat='Plastik', h=.014, r=.0015, sisip=.010, celah=.0012)
    k = KulitKaca(M, (.32, .80), (.45, .56)); k.cermin = True; c = k.balik('W6', _p('1398,1174 1470,1167 1544,1160 1531,1200 1450,1208 1362,1213 1375,1188'), .004); _isi('Reflektor_Merah', k, c, -.004, .005, 'Merah_Kaca', r=.0015, bul=.004); al = lambda dz: [(x, z+dz) for x, z in ((.775, .518), (.742, .539), (.65, .537), (.50, .538), (.385, .541))]; bilah('Reflektor_Alis', k, al(.0035), al(-.0035), .008, 'Plastik_Halus', m=40, tebal=.012, r=.002)
def sensor():
    for nm, x in (('L', -.363), ('R', .363)):
        s = 3.5985; bm = bmesh.new(); a = Vector((.02 if x > 0 else -.02, -1, 0)).normalized(); putar(bm, B(x, s-.006, .577), a, [(0, .0118), (.0075, .0118), (.0088, .0108), (.0088, .0096)], 32); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); new_obj('Sensor_Cincin_'+nm, bm, 'Plastik_Halus', sharp_angle=40); bm = bmesh.new(); putar(bm, B(x, s-.004, .577), a, [(0, .0092), (.0068, .0092), (.0074, .0085)], 32); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); new_obj('Sensor_Parkir_'+nm, bm, 'Cat', sharp_angle=40)
def lencana():
    X = lambda a, b, n=0.: Vector(B(*BAG.X([(a, 1.0745+b)], .001+n)[0])); lambang('Emblem_Belakang', X, .0715, .0495)
    kb = KulitKaca(BAG, (.20, .66), (.64, .90)); kb.cermin = True; p = kb.balik('W6', _p('1617,957 1792,935')); xa, xb = -p[0, 0], -p[1, 0]; cz = p[:, 1].mean()+.0135; w = xb-xa; print('huruf AVANZA', p.round(3).tolist())
    Xh = lambda cx, cz: (lambda a, b, n: Vector(B(*BAG.X([(cx+a+b*.30, cz+b)], .0006+n)[0]))); teks3d('Huruf_AVANZA', 'AVANZA', Xh((xa+xb)/2, cz), abs(w), 'Krom', tebal=.003, font='C:/Windows/Fonts/arialbd.ttf'); teks3d('Huruf_15G', '1.5 G', Xh(.458, cz), .062, 'Krom', tebal=.003, font='C:/Windows/Fonts/arialbd.ttf')
    s0, s1 = 3.602, 3.5672; m = (s1-s0)/.132; u = Vector((0, m, 1)).normalized(); nr = Vector((0, 1, -m)).normalized(); o = Vector((0, (s0+s1)/2, .877))
    def Xp(a, b, n=0.): q = o+u*b+nr*(n+.002); return Vector(B(a, q.y, q.z))
    pelat_nomor('Belakang', Xp); bm = bmesh.new(); Xg = lambda a, b, n=0.: Vector(B(a, 3.600-n, b)); cor(bm, lambda a, b, n=0.: Vector(B(a, 3.556+n, .969+b)), bulat([(-.205, -.013), (.205, -.013), (.205, .013), (-.205, .013)], .005, 4), (), -.004, .018, 0, .002); new_obj('Pembuka_Bagasi', bm, 'Plastik', sharp_angle=40)
    for i, x in enumerate((-.13, .13)): bm = bmesh.new(); cor(bm, lambda a, b, n=0.: Vector(B(x+a, 3.565+b, .956-n)), bulat([(-.022, -.007), (.022, -.007), (.022, .007), (-.022, .007)], .003, 4), (), -.002, .003, 0, .001); new_obj(f'Lampu_Pelat_{i+1}', bm, 'LED', sharp_angle=40)
def _batang(nama, P, w, h, mat, kiri=None):
    """Batang bertampang trapesium bulat menyusuri P; w,h larik setengah lebar dan tinggi; arah atas = normal permukaan N."""
    P, N = P; T_ = np.gradient(P, axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]; S_ = np.cross(T_, N); S_ /= np.linalg.norm(S_, axis=1)[:, None]; w, h = np.broadcast_to(w, len(P)), np.broadcast_to(h, len(P)); R = [[p+s*a*ww+n*b*hh for a, b in ((-1, 0), (-1, .45), (-.72, .85), (-.35, 1), (.35, 1), (.72, .85), (1, .45), (1, 0))] for p, s, n, ww, hh in zip(P, S_, N, w, h)]; loft(nama, R, mat, tutup=True, ujung=(True, True), sudut=40)
def wiper():
    ks = KulitKaca(KACAD, (-.80, .80), (.02, .60))
    def garis(k, foto, px, n, m=24):
        q = k.balik(foto, _p(px), 0.); t = np.linspace(0, 1, len(q)); tt = np.linspace(0, 1, m); a, b = np.interp(tt, t, q[:, 0]), np.interp(tt, t, q[:, 1]); P0 = k.X(a, b, np.broadcast_to(n, m)); return P0, (k.X(a, b, .01)-k.X(a, b, 0.))/.01
    for nm, ar, bl, pv in (('Kiri', '1258,560 1230,548 1195,530', '806,505 900,503 1000,501 1100,515 1186,533', '1258,560'), ('Kanan', '975,543 945,533 905,521', '622,470 690,486 760,506 860,518 905,524', '975,543')):
        q = np.linspace(0, 1, 24); A = garis(ks, 'W13', bl, .004); _batang(f'Wiper_Karet_{nm}', A, .003, .006, 'Karet'); A = garis(ks, 'W13', bl, .010); _batang(f'Wiper_Bilah_{nm}', A, .0055+.0035*np.sin(np.pi*q), .006+.004*np.sin(np.pi*q), 'Plastik')
        c = ks.balik('W13', _p(bl))[2 if nm == 'Kiri' else 3]; p0 = ks.balik('W13', _p(pv))[0]; t = np.linspace(0, 1, 24)[:, None]; g = p0*(1-t)+c*t; n = .006+.022*np.sin(np.pi*np.clip(t[:, 0]*.9+.05, 0, 1))**.7; P0 = ks.X(g[:, 0], g[:, 1], n); N_ = (ks.X(g[:, 0], g[:, 1], .01)-ks.X(g[:, 0], g[:, 1], 0.))/.01; _batang(f'Wiper_Lengan_{nm}', (P0, N_), np.interp(t[:, 0], [0, .25, 1], [.012, .010, .006]), np.interp(t[:, 0], [0, .25, 1], [.012, .010, .006]), 'Plastik_Halus')
        o, n0 = ks.X(*p0, -.030), (ks.X(*p0, .01)-ks.X(*p0, 0.))/.01; bm = bmesh.new(); putar(bm, B(*o), Vector((n0[0], -n0[1], n0[2])), [(0, .015), (.045, .015), (.050, .013), (.052, .006)], 28); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); new_obj(f'Wiper_Poros_{nm}', bm, 'Plastik_Halus', sharp_angle=40)
    kb = KulitKaca(KACAB, (-.62, .62), (1.15, 1.48)); P0 = garis(kb, 'e09', '620,369 660,367 702,368', .001); _batang('Wiper_Belakang_Karet', P0, .003, .006, 'Karet'); P0 = garis(kb, 'e09', '620,369 660,367 702,368', .009); q = np.linspace(0, 1, 24); _batang('Wiper_Belakang_Bilah', P0, .006+.003*np.sin(np.pi*q), .007, 'Plastik')
    P0 = garis(kb, 'e09', '604,374 632,371 660,368', .012+.012*np.sin(np.pi*q)); _batang('Wiper_Belakang_Lengan', P0, np.interp(q, [0, .1, .45, 1], [.017, .020, .014, .008]), np.interp(q, [0, .1, .45, 1], [.018, .022, .013, .007]), 'Plastik_Halus')
    # lampu rem atas di balik kaca dan nosel air
    P2 = kb.balik('e09', _p('588,309 624,309 624,302 588,302')); _isi('Rem_Atas_Rumah', kb, P2+[[-.012, -.004], [.012, -.004], [.012, .004], [-.012, .004]], -.034, -.0045, 'Plastik', cermin=False)
    for i, x in enumerate((593, 602, 611.5, 620)): c = kb.balik('e09', [(x, 305.5)])[0]; _isi(f'Rem_Atas_LED_{i+1}', kb, [(c[0]+dx, c[1]+dz) for dx, dz in ((-.012, -.006), (.012, -.006), (.012, .006), (-.012, .006))], -.009, -.0055, 'LED_Merah', cermin=False, bul=.003)
def semua(): lampu_sisi(); lampu_pintu(); reflektor(); sensor(); lencana(); wiper()
