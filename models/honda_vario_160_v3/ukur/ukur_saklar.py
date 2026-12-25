"""Ukur grip dan rumah saklar Vario 160 dari foto pabrik AHM (kamera hasil kedalaman_meter.py).
Titik foto dibaca manual; tiap titik dipotongkan ke bidang tegak lurus pandangan di kedalaman poros setang, lalu ditulis dalam sumbu setang:
t = sepanjang setang ke luar, v = ke atas, n = ke pengendara (mm). Foto tidak disimpan."""
import numpy as np
f = 2747.; C = np.array([-.011, -.6334, 1.4038]); T = np.array([0, .2486, 1.0374]); P0 = np.array([799.3, 577.])
z = (T-C)/np.linalg.norm(T-C); x = np.cross(z, [0, 0, 1]); x /= np.linalg.norm(x); y = np.cross(z, x)      # y ke bawah
def proy(p): d = np.asarray(p)-C; return P0+f*np.array([d@x, d@y])/(d@z)
def sinar(q): d = (q[0]-P0[0])/f*x+(q[1]-P0[1])/f*y+z; return d/np.linalg.norm(d)
B = lambda a, s, h: np.array([a, .6385-s, h])
KR = lambda a, b: np.array([a/2.3652, b/2.3652+480]); KN = lambda a, b: np.array([a/2.3652+1088, b/2.3652+480])
def sumbu(sx, g0=(.150, .345, 1.012), g1=(.335, .398, .977)):
    a, b = B(sx*g0[0], *g0[1:]), B(sx*g1[0], *g1[1:]); D = (b-a)/np.linalg.norm(b-a); N = B(0, .8, .6)-B(0, 0, 0); U = D; N = N-D*(N@D); N /= np.linalg.norm(N); V = np.cross(N, U)*(1 if sx > 0 else -1); return a, D, V, N
def lokal(q, sx, n=0.):
    a, D, V, N = sumbu(sx); r = sinar(q); k = ((a+N*n-C)@N)/(r@N); p = C+r*k-a; return np.array([p@D, p@V, p@N])*1000
if __name__ == '__main__':
    for sx, nm in ((-1, 'kiri'), (1, 'kanan')):
        a, D, V, N = sumbu(sx); print(nm, 'poros model di foto: t=64', proy(a+D*.064).round(), 't=188', proy(a+D*.188).round(), 'arah V', V.round(2), 'N', N.round(2))
    K = {'grip_akar_atas': (290, 395), 'grip_akar_bawah': (355, 603), 'grip_tepi_atas': (0, 482), 'grip_tepi_bawah': (0, 727), 'flens_atas': (318, 322), 'flens_bawah': (425, 640), 'pucuk_titik': (18, 520), 'ruas2_bawah': (250, 632), 'ruas3_bawah': (100, 690),
         'rumah_luar_atas': (350, 330), 'rumah_atas_dlm': (640, 162), 'rumah_sudut_dlm': (703, 190), 'rumah_dlm_lekuk': (760, 345), 'rumah_dlm_bawah': (800, 545), 'rumah_bawah_dlm': (690, 665), 'rumah_bawah_luar': (485, 712), 'rumah_luar_bawah': (440, 640),
         'dim_la': (403, 218), 'dim_da': (530, 185), 'dim_db': (585, 345), 'dim_lb': (470, 428), 'dekat': (580, 215), 'jauh': (612, 300), 'klak_kiri': (495, 510), 'klak_atas': (658, 402), 'klak_kanan': (700, 535), 'klak_kb': (690, 552), 'klak_bwh': (530, 543), 'panah_l': (533, 599), 'panah_r': (616, 585),
         'sein_la': (520, 635), 'sein_ra': (615, 635), 'sein_lb': (530, 725), 'sein_rb': (625, 690), 'lipat_l': (580, 400), 'lipat_r': (745, 350)}
    R = {'grip_akar_atas': (930, 385), 'grip_akar_bawah': (862, 605), 'grip_tepi_atas': (1211, 447), 'grip_tepi_bawah': (1211, 712), 'flens_atas': (890, 315), 'flens_bawah': (793, 630), 'pucuk_titik': (1175, 640), 'ruas2_atas': (1030, 420), 'ruas3_atas': (1190, 480),
         'rumah_luar_atas': (870, 295), 'rumah_atas_dlm': (570, 152), 'rumah_sudut_dlm': (505, 175), 'rumah_kiri': (440, 350), 'rumah_kiri_bwh': (372, 580), 'rumah_dlm_bawah': (342, 700), 'rumah_bwh_luar': (715, 775), 'rumah_luar_bawah': (765, 640), 'langkah_l': (375, 578), 'langkah_r': (655, 650),
         'idl_la': (610, 180), 'idl_ra': (733, 232), 'idl_rb': (672, 425), 'idl_lb': (548, 355), 'A_off': (657, 241), 'off': (642, 271), 'A': (623, 319), 'st_la': (440, 675), 'st_ra': (637, 692), 'st_rb': (600, 775), 'st_lb': (430, 740), 'st_ikon': (558, 722)}
    for nm, d, g, sx in (('KIRI', K, KR, -1), ('KANAN', R, KN, 1)):
        print(nm)
        for k, q in d.items(): print(f'  {k:18s}', *(f'n={n*1000:.0f}: t {p[0]:6.1f} v {p[1]:6.1f} |' for n in (0., .02) for p in [lokal(g(*q), sx, n)]))
