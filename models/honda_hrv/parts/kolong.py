"""Kolong: rumah roda, lantai monokok, mesin melintang, suspensi MacPherson depan, balok puntir belakang, tangki, knalpot, ban cadangan dalam bak."""
import math
import bmesh, numpy as np
from mathutils import Vector
from . import common
from .bentuk import *
from .tambal import loft
from .alat import bulat, putar, pegas
from .bantu import cor
from .common import new_obj, B, add_tube, ellipse_2d
from .roda import HB
WB_ = common.WB
def _peta(p):
    """Letak acuan (jarak sumbu 2,405 m) -> HR-V: 2,610 m, jejak lebih lebar, lantai sedikit lebih tinggi."""
    p = np.array(p, float); s, z = p[..., 1], p[..., 2]; q = p.copy(); q[..., 0] = p[..., 0]*1.036; q[..., 1] = np.where(s < 0, s*1.10, np.where(s < .4, s, .4+(s-.4)*(WB_-.4)/2.005)); q[..., 2] = z+np.interp(z, [.15, .24, .33], [.015, .012, 0]); return q
_B0, _loft0 = B, loft
_DATAR = [False]
def B(x, s, z): return _B0(x, s, z) if _DATAR[0] else _B0(*_peta((x, s, z)))
def datar(f):
    """Alat yang sama, tetapi koordinat sudah koordinat HR-V sebenarnya."""
    def g(*a, **k):
        _DATAR[0] = True
        try: return f(*a, **k)
        finally: _DATAR[0] = False
    return g
def loft(nama, R, mat, **k): return (_loft0 if nama.startswith('Rumah_Roda') else lambda n, r, m, **q: _loft0(n, _peta(np.array(r, float)), m, **q))(nama, R, mat, **k)
def kotak(nama, x, s, z, mat, r=.012, cermin=False, miring=0.):
    """Balok bertepi bulat; miring = geser z per meter s."""
    bm = bmesh.new(); cx, cs = sum(x)/2, sum(s)/2; a, b = abs(x[1]-x[0])/2, abs(s[1]-s[0])/2; cor(bm, lambda p, q, n=0.: Vector(B(cx+p, cs+q, n+miring*q)), bulat([(-a, -b), (a, -b), (a, b), (-a, b)], min(r*1.6, a*.9, b*.9), 4), (), z[0], z[1], r*.6, r*.6); return new_obj(nama, bm, mat, mirror=cermin, sharp_angle=40)
def pipa(nama, P, r, mat, cermin=False, n=14, halus=24):
    P = halusi(np.array(P, float), halus) if len(P) > 2 else np.array(P, float); bm = bmesh.new(); add_tube(bm, [Vector(B(*p)) for p in P], ellipse_2d(r, r, n)); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return new_obj(nama, bm, mat, mirror=cermin, sharp_angle=50)
def silinder(nama, a, b, prof, mat, cermin=False, seg=28):
    a, b = Vector(B(*a)), Vector(B(*b)); d = b-a; L = d.length; bm = bmesh.new(); putar(bm, a, d.normalized(), [(t*L, r) for t, r in prof], seg); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return new_obj(nama, bm, mat, mirror=cermin, sharp_angle=35)
def rumah_roda():
    for nm, A, s0, tb in (('Depan', ARD, 0., P((.805, -.430, .255))), ('Belakang', ARB, WB_, P((.815, 2.170, .250)))):
        A = halusi(np.vstack([tb, np.array(A, float)]), 44); c = np.array([s0, HB]); d = A[:, 1:]-c; rr = np.linalg.norm(d, axis=1); u = d/rr[:, None]; xs_ = np.minimum(SISI.f(np.c_[A[:, 1], np.maximum(A[:, 2], .28)]), .838); R = []; xi = .555 if nm == 'Depan' else .600
        for x, dr in ((None, -.003), (None, .008), (.755, .022), ((xi+.755)/2, .024), (xi+.012, .014), (xi, -.004)):
            q = c+u*(np.maximum(rr+dr, .328)[:, None]); R.append(np.c_[(xs_-(.012 if dr < 0 else .028)) if x is None else np.full(len(A), x), q])
        q = c+u*.135; R.append(np.c_[np.full(len(A), xi), q]); loft('Rumah_Roda_'+nm, np.array(R), 'Karpet_Roda', cermin=True, sudut=50)
def dudukan():
    kotak('Penopang_Lantai', (-.70, .70), (1.00, 1.05), (.222, .264), 'Bodi_Bawah', .004); kotak('Dudukan_Lengan', (.550, .606), (2.000, 2.060), (.300, .350), 'Bodi_Bawah', .005, True)
def lantai():
    s = np.array([.275, .55, 1.0, 1.55, 1.86, 2.02, 2.20, 2.55, 2.70, 2.90]); z = np.array([.262, .232, .225, .225, .235, .330, .400, .395, .375, .400]); hw = np.array([.53, .735, .735, .735, .735, .585, .585, .585, .60, .60]); R = []
    for si, zi, w in zip(s, z, hw):
        t = np.interp(si, [.4, 1.6, 2.0], [.13, .09, .02]); R.append([(x, si, zi+t*math.exp(-(x/.13)**4)) for x in (-w, -w*.94, -.50, -.42, -.34, -.22, -.17, -.12, 0, .12, .17, .22, .34, .42, .50, w*.94, w)])
    loft('Lantai_Bawah', np.array(R), 'Bodi_Bawah', sudut=30, tebal=.002)
    R = [[(x, si, zi) for x in np.linspace(-w, w, 11)] for si, zi, w in ((.275, .262, .53), (.215, .33, .53), (.145, .42, .53), (.105, .56, .53), (.080, .68, .56), (.070, .90, .69), (.065, .955, .69))]; loft('Dinding_Mesin', R, 'Bodi_Bawah', sudut=35, tebal=.002)
    # rel lantai memanjang dan ambang dalam
    L = halusi(np.array([(.40, -.52, .400), (.40, -.20, .395), (.40, .00, .330), (.40, .16, .238), (.40, .42, .215), (.41, .70, .205), (.42, 1.30, .205), (.43, 1.80, .215)]), 30); loft('Rel_Lantai', [[(x-.028, a, zz), (x+.028, a, zz), (x+.028, a, zz+.045), (x-.028, a, zz+.045)] for x, a, zz in L], 'Bodi_Bawah', tutup=True, ujung=(True, True), cermin=True, sudut=35)
    L = halusi(np.array([(.540, 1.90, .240), (.520, 2.10, .330), (.510, 2.35, .400), (.510, 2.60, .390), (.500, 2.90, .425)]), 24); loft('Rel_Belakang', [[(x-.030, a, zz-.030), (x+.030, a, zz-.030), (x+.030, a, zz+.030), (x-.030, a, zz+.030)] for x, a, zz in L], 'Bodi_Bawah', tutup=True, ujung=(True, True), cermin=True, sudut=35)
    kotak('Ambang_Sasis', (.690, .770), (.46, 1.98), (.232, .300), 'Bodi_Bawah', .01, True); silinder('Bak_Ban_Cadangan', (0, 2.62, .235), (0, 2.62, .400), [(0, .001), (0, .230), (.12, .262), (.9, .285), (1, .300)], 'Bodi_Bawah', seg=56); silinder('Bak_Rusuk', (0, 2.62, .2315), (0, 2.62, .236), [(0, .155), (0, .175), (1, .180), (1, .150)], 'Bodi_Bawah', seg=48)
    kotak('Palang_Bumper_Belakang', (-.56, .56), (2.872, 2.905), (.440, .530), 'Besi_Gelap')
def mesin():
    kotak('Blok_Mesin', (-.10, .34), (-.34, -.02), (.36, .74), 'Alumunium', .03); kotak('Tutup_Mesin', (-.06, .30), (-.35, -.06), (.74, .790), 'Plastik', .03); kotak('Bak_Oli', (-.06, .30), (-.31, -.06), (.205, .36), 'Alumunium', .03); kotak('Transmisi_CVT', (-.42, -.10), (-.30, .08), (.230, .56), 'Alumunium', .06); silinder('Kopling', (-.10, -.16, .42), (-.20, -.16, .42), [(0, .150), (.8, .150), (1, .130), (1, .01)], 'Alumunium')
    kotak('Aki', (-.50, -.385), (-.36, -.12), (.60, .80), 'Plastik', .008); kotak('Kotak_Udara', (-.38, -.14), (-.40, -.10), (.545, .79), 'Plastik', .02); kotak('Kotak_Sekering', (.44, .58), (-.34, -.12), (.66, .80), 'Plastik', .01); kotak('Radiator', (-.33, .33), (-.560, -.530), (.27, .66), 'Besi_Gelap', .006); kotak('Kipas_Rumah', (-.31, .31), (-.530, -.480), (.29, .64), 'Plastik', .02); kotak('Palang_Radiator_Bawah', (-.55, .55), (-.575, -.505), (.215, .268), 'Besi_Gelap'); kotak('Palang_Radiator_Atas', (-.56, .56), (-.575, -.515), (.665, .705), 'Besi_Gelap'); kotak('Palang_Bumper_Depan', (-.50, .50), (-.612, -.580), (.425, .520), 'Besi_Gelap'); kotak('Palang_Radiator_Tiang', (.355, .405), (-.590, -.525), (.225, .690), 'Besi_Gelap', .004, True)
    pipa('Selang_Radiator', [(.24, -.50, .62), (.27, -.42, .66), (.22, -.30, .62)], .018, 'Karet')
    R = [[(x, a, z+.02*(abs(x)/.50)**4) for x in np.linspace(-.50, .50, 15)] for a, z in ((-.600, .205), (-.50, .188), (-.36, .185), (-.26, .195))]; loft('Pelindung_Mesin', R, 'Plastik', sudut=30, tebal=.003)
    silinder('As_Roda_Depan', (.14, .0, .335), (.655, 0, HB), [(0, .012), (0, .042), (.14, .044), (.20, .018), (.26, .0125), (.66, .0125), (.72, .018), (.84, .040), (1, .044), (1, .010)], 'Besi_Gelap', True)
def suspensi():
    silinder('Knuckle_Depan', (.625, 0, HB), (.755, 0, HB), [(0, .032), (0, .054), (.35, .058), (.55, .046), (.75, .040), (.75, .024), (1, .024), (1, .010)], 'Besi_Gelap', True); pipa('Knuckle_Lengan', [(.650, 0, .33), (.640, .005, .23), (.640, .004, .205)], .021, 'Besi_Gelap', True); pipa('Knuckle_Atas', [(.650, 0, .33), (.612, .010, .41), (.596, .014, .46)], .020, 'Besi_Gelap', True)
    L = [((.640, -.020, .034), .192, .024), ((.56, -.045, .080), .198, .030), ((.46, -.070, .170), .212, .030), ((.365, -.075, .215), .228, .030)]; loft('Lengan_Bawah', [[(p[0], p[1], z), (p[0], p[2], z), (p[0], p[2], z+t), (p[0], p[1], z+t)] for p, z, t in L], 'Besi_Gelap', tutup=True, ujung=(True, True), cermin=True, sudut=35); kotak('Subframe_Depan', (-.40, .40), (.02, .20), (.215, .268), 'Besi_Gelap')
    a, b = (.568, .012, .43), (.515, .045, .86); silinder('Peredam_Depan', a, b, [(0, .014), (.02, .026), (.40, .026), (.42, .012), (1, .012)], 'Besi_Gelap', True); f = lambda t: Vector(B(*(np.array(a)*(1-t)+np.array(b)*t))); silinder('Pegas_Depan_Piring', tuple(np.array(a)*.62+np.array(b)*.38), tuple(np.array(a)*.60+np.array(b)*.40), [(0, .03), (0, .066), (1, .072), (1, .03)], 'Besi_Gelap', True); bm = bmesh.new(); pegas(bm, f(.41), f(.94), .056, .0062, 5); new_obj('Pegas_Depan', bm, 'Besi_Gelap', mirror=True, sharp_angle=60)
    pipa('Batang_Kemudi', [(0, .165, .300), (.30, .165, .300), (.46, .150, .285), (.612, .112, .270)], .010, 'Besi_Gelap', True); pipa('Knuckle_Kemudi', [(.612, .112, .270), (.630, .070, .272), (.650, .01, .280)], .011, 'Besi_Gelap', True); pipa('Stabiliser', [(0, .215, .235), (.36, .215, .235), (.45, .15, .235), (.53, .02, .225)], .011, 'Besi_Gelap', True, halus=30)
    # balok puntir belakang (tipe H): dua lengan memanjang dan balok melintang berprofil V
    pipa('Lengan_Belakang', [(.545, 2.06, .300), (.555, 2.18, .285), (.575, 2.32, .275), (.592, 2.43, .280)], .026, 'Besi_Gelap', True); silinder('Bos_Lengan', (.505, 2.05, .302), (.585, 2.05, .302), [(0, .012), (0, .034), (1, .034), (1, .012)], 'Karet', True)
    R = [[(x, 2.205, .262), (x, 2.235, .322), (x, 2.265, .262), (x, 2.257, .259), (x, 2.235, .306), (x, 2.213, .259)] for x in np.linspace(-.56, .56, 9)]; loft('Balok_Puntir', R, 'Besi_Gelap', tutup=True, ujung=(True, True), sudut=35); silinder('Poros_Belakang', (.590, WB_, HB), (.735, WB_, HB), [(0, .040), (.4, .044), (.5, .034), (.5, .034), (1, .031), (1, .01)], 'Besi_Gelap', True)
    kotak('Dudukan_Pegas', (.455, .575), (2.33, 2.45), (.268, .284), 'Besi_Gelap', .01, True); bm = bmesh.new(); pegas(bm, Vector(B(.515, 2.39, .284)), Vector(B(.515, 2.39, .415)), .046, .0060, 4); new_obj('Pegas_Belakang', bm, 'Besi_Gelap', mirror=True, sharp_angle=60); silinder('Peredam_Belakang', (.566, 2.49, .262), (.560, 2.46, .60), [(0, .010), (.03, .022), (.55, .022), (.57, .010), (1, .010)], 'Besi_Gelap', True)
def knalpot():
    pipa('Pipa_Knalpot', [(.10, .02, .30), (.09, .22, .238), (.04, .42, .226), (.02, .80, .226), (.02, 1.60, .226), (.06, 1.95, .262), (.14, 2.16, .350), (.24, 2.34, .352), (.33, 2.47, .300), (.36, 2.55, .272)], .0225, 'Baja_Knalpot', halus=70); silinder('Katalis', (.055, .36, .228), (.028, .62, .226), [(0, .024), (.18, .046), (.82, .046), (1, .024)], 'Baja_Knalpot')
    silinder('Peredam_Suara', (.415, 2.50, .290), (.415, 2.82, .290), [(0, .02), (.03, .070), (.10, .080), (.90, .080), (.97, .070), (1, .02)], 'Baja_Knalpot'); pipa('Ujung_Knalpot', [(.455, 2.81, .268), (.460, 2.85, .258), (.465, 2.885, .238)], .018, 'Besi_Gelap'); kotak('Tangki_Bensin', (-.46, .10), (1.42, 1.86), (.195, .235), 'Plastik', .02); kotak('Pelindung_Panas', (-.09, .13), (.66, 1.36), (.262, .266), 'Alumunium', .001)
def bangun(): rumah_roda(); lantai(); dudukan(); mesin(); suspensi(); knalpot()
