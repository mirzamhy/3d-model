"""Kolong: rumah roda, lantai, mesin bagian bawah, suspensi depan strut dan belakang torsi, knalpot, tangki."""
import math
import bmesh, numpy as np
from mathutils import Vector
from .bentuk import *
from . import muka
from .tambal import loft
from .alat import bulat, putar, pegas
from .bantu import cor
from .common import new_obj, B, add_tube, ellipse_2d
from .roda import HB
WB_ = 2.75
def kotak(nama, x, s, z, mat, r=.012, cermin=False, miring=0.):
    """Balok bertepi bulat; miring = geser z per meter s."""
    bm = bmesh.new(); cx, cs = sum(x)/2, sum(s)/2; a, b = abs(x[1]-x[0])/2, abs(s[1]-s[0])/2; cor(bm, lambda p, q, n=0.: Vector(B(cx+p, cs+q, n+miring*q)), bulat([(-a, -b), (a, -b), (a, b), (-a, b)], min(r*1.6, a*.9, b*.9), 4), (), z[0], z[1], r*.6, r*.6); return new_obj(nama, bm, mat, mirror=cermin, sharp_angle=40)
def pipa(nama, P, r, mat, cermin=False, n=14, halus=24):
    P = halusi(np.array(P, float), halus) if len(P) > 2 else np.array(P, float); bm = bmesh.new(); add_tube(bm, [Vector(B(*p)) for p in P], ellipse_2d(r, r, n)); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return new_obj(nama, bm, mat, mirror=cermin, sharp_angle=50)
def silinder(nama, a, b, prof, mat, cermin=False, seg=28):
    a, b = Vector(B(*a)), Vector(B(*b)); d = b-a; L = d.length; bm = bmesh.new(); putar(bm, a, d.normalized(), [(t*L, r) for t, r in prof], seg); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return new_obj(nama, bm, mat, mirror=cermin, sharp_angle=35)
def rumah_roda():
    for nm, A, s0 in (('Depan', ARD, 0.), ('Belakang', ARB, WB_)):
        A = halusi(np.array(A, float), 40); c = np.array([s0, HB]); d = A[:, 1:]-c; rr = np.linalg.norm(d, axis=1); u = d/rr[:, None]; xs_ = SISI.f(A[:, 1:]); R = []
        for x, dr in ((None, -.004), (None, .006), (.70, .016), (.60, .016), (.505, .010), (.495, -.005)):
            q = c+u*(np.maximum(rr+dr, .352)[:, None]); R.append(np.c_[(xs_-(.010 if dr < 0 else .024)) if x is None else np.full(len(A), x), q])
        q = c+u*.14; R.append(np.c_[np.full(len(A), .495), q]); loft('Rumah_Roda_'+nm, np.array(R), 'Karpet_Roda', cermin=True, sudut=50)
def lantai():
    s = np.array([.42, .60, 1.2, 1.9, 2.30, 2.42, 2.62, 3.05, 3.36, 3.50]); z = np.array([.300, .245, .235, .235, .250, .315, .375, .375, .345, .420]); hw = np.array([.50, .765, .765, .765, .75, .52, .494, .494, .60, .60]); R = []
    for si, zi, w in zip(s, z, hw):
        t = .075 if si < 2.35 else .02; R.append([(x, si, zi+(t*math.exp(-(x/.12)**4))+(.012 if .30 < abs(x) < .42 and si < 2.4 else 0)) for x in (-w, -w*.92, -.44, -.42, -.30, -.28, -.17, -.13, -.09, 0, .09, .13, .17, .28, .30, .42, .44, w*.92, w)])
    loft('Lantai_Bawah', np.array(R), 'Bodi_Bawah', sudut=30, tebal=.002)
    R = [[(x, si, zi) for x in np.linspace(-.72 if zi > .70 else -.50, .72 if zi > .70 else .50, 11)] for si, zi in ((.46, .280), (.42, .300), (.34, .40), (.28, .55), (.24, .72), (.22, .95))]; loft('Dinding_Mesin', R, 'Bodi_Bawah', sudut=35, tebal=.002)
    for i, x in enumerate((-.50, .50)): kotak(f'Rel_Rangka_{i+1}', (x-.035, x+.035), (.45, 2.35), (.222, .262), 'Bodi_Bawah')
    for i, si in enumerate((.95, 1.55, 2.15)): kotak(f'Palang_Lantai_{i+1}', (-.64, .64), (si-.03, si+.03), (.228, .255), 'Bodi_Bawah')
def mesin():
    kotak('Subrangka_Depan', (-.44, .44), (.02, .17), (.222, .275), 'Besi_Gelap'); kotak('Penyangga_Mesin', (-.05, .05), (-.52, .06), (.215, .255), 'Besi_Gelap')
    kotak('Bak_Oli', (.02, .36), (-.36, -.06), (.232, .42), 'Alumunium', .025); kotak('Rumah_CVT', (-.40, .00), (-.36, .04), (.240, .56), 'Alumunium', .04); kotak('Blok_Mesin', (.00, .42), (-.38, -.04), (.40, .74), 'Besi_Gelap', .03)
    kotak('Radiator', (-.34, .34), (-.655, -.625), (.31, .72), 'Besi_Gelap', .006); kotak('Palang_Radiator', (-.46, .46), (-.70, -.60), (.222, .315), 'Besi_Gelap')
    R = [[(x, si, zi) for x in np.linspace(-.42, .42, 9)] for si, zi in ((-.735, .262), (-.60, .218), (-.40, .212), (-.385, .225))]; loft('Pelindung_Mesin', R, 'Plastik', sudut=40, tebal=.003)
    silinder('As_Roda_Depan', (.38, .01, .315), (.700, 0, HB), [(0, .014), (0, .040), (.18, .044), (.24, .020), (.30, .0135), (.62, .0135), (.68, .020), (.78, .042), (1, .046), (1, .010)], 'Besi_Gelap', True)
def suspensi():
    kn = lambda: None; silinder('Strut_Tabung', (.622, .015, .33), (.560, .045, .80), [(0, .024), (.02, .027), (.60, .027), (.62, .022), (.62, .011), (1, .011), (1, .001)], 'Besi_Gelap', True); bm = bmesh.new(); pegas(bm, Vector(B(.580, .036, .665)), Vector(B(.563, .044, .785)), .060, .0065, 3.5); new_obj('Pegas_Depan', bm, 'Besi_Gelap', mirror=True, sharp_angle=60)
    silinder('Knuckle_Depan', (.655, 0, HB), (.785, 0, HB), [(0, .030), (0, .052), (.27, .056), (.47, .044), (.77, .036), (.77, .024), (1, .024), (1, .010)], 'Besi_Gelap', True); pipa('Knuckle_Lengan', [(.690, 0, .345), (.668, .005, .25), (.672, 0, .205)], .020, 'Besi_Gelap', True); pipa('Knuckle_Atas', [(.685, 0, .34), (.655, .012, .42), (.622, .018, .46)], .020, 'Besi_Gelap', True)
    R = [[(.670, -.020, .200), (.670, .020, .200), (.672, .020, .222), (.672, -.020, .222)], [(.60, -.030, .204), (.60, .050, .204), (.60, .050, .232), (.60, -.030, .232)], [(.48, -.035, .222), (.48, .13, .222), (.48, .13, .250), (.48, -.035, .250)], [(.39, -.030, .236), (.39, .23, .236), (.39, .23, .262), (.39, -.030, .262)]]; loft('Lengan_Bawah', R, 'Besi_Gelap', tutup=True, ujung=(True, True), cermin=True, sudut=35)
    pipa('Batang_Kemudi', [(.30, .13, .325), (.50, .125, .315), (.602, .112, .312)], .008, 'Besi_Gelap', True); pipa('Knuckle_Kemudi', [(.602, .112, .322), (.602, .112, .304), (.625, .095, .304), (.668, .045, .304), (.678, .010, .304)], .010, 'Besi_Gelap', True); pipa('Stabiliser', [(0, .20, .262), (.40, .20, .262), (.52, .16, .268), (.58, .05, .285)], .011, 'Besi_Gelap', True, halus=30)
    # belakang: batang puntir, lengan ayun, pegas, peredam
    R = [[(x, 2.60+.012*math.cos(t)*4+.0, .335+.045*math.sin(t)) for t in np.linspace(.2, math.tau-.2, 14)] for x in np.linspace(-.56, .56, 7)]; loft('Batang_Puntir', R, 'Besi_Gelap', sudut=60, tebal=.004)
    R = []
    for p, (w, h) in zip(halusi([(.545, 2.38, .345), (.555, 2.55, .335), (.585, 2.68, .315), (.625, 2.75, HB)], 12), [(.026, .030)]*12): R.append([(p[0]+w*math.cos(t), p[1], p[2]+h*math.sin(t)) for t in np.linspace(0, math.tau, 13)[:-1]])
    loft('Lengan_Ayun', R, 'Besi_Gelap', tutup=True, ujung=(True, True), cermin=True, sudut=50); silinder('Bos_Lengan', (.505, 2.38, .345), (.585, 2.38, .345), [(0, .010), (0, .034), (1, .034), (1, .010)], 'Karet', True); silinder('Poros_Belakang', (.60, WB_, HB), (.785, WB_, HB), [(0, .046), (.45, .046), (.60, .040), (.60, .024), (1, .024), (1, .01)], 'Besi_Gelap', True)
    kotak('Dudukan_Pegas', (.43, .56), (2.64, 2.78), (.300, .322), 'Besi_Gelap', .01, True); bm = bmesh.new(); pegas(bm, Vector(B(.495, 2.71, .322)), Vector(B(.480, 2.71, .52)), .055, .0065, 5); new_obj('Pegas_Belakang', bm, 'Besi_Gelap', mirror=True, sharp_angle=60)
    silinder('Peredam_Belakang', (.600, 2.795, .290), (.545, 2.865, .725), [(0, .012), (.03, .024), (.55, .024), (.57, .029), (.95, .029), (1, .012)], 'Besi_Gelap', True)
def knalpot():
    pipa('Pipa_Knalpot', [(.10, -.02, .30), (.04, .16, .262), (0, .45, .265), (0, 1.3, .268), (.02, 2.05, .268), (.14, 2.35, .275), (.20, 2.62, .262), (.24, 2.95, .285)], .0235, 'Baja_Knalpot', halus=60); silinder('Katalis', (0, .50, .265), (0, .86, .267), [(0, .024), (.14, .052), (.86, .052), (1, .024)], 'Baja_Knalpot'); silinder('Resonator', (0, 1.45, .268), (.005, 1.80, .268), [(0, .024), (.06, .048), (.94, .048), (1, .024)], 'Baja_Knalpot')
    R = [[(.32+.215*math.cos(t)*f*(1.0), 3.08+h, .312+.072*math.sin(t)*f) for t in np.linspace(0, math.tau, 33)[:-1]] for h, f in ((-.135, .80), (-.130, .95), (-.115, 1), (.115, 1), (.130, .95), (.135, .80))]; loft('Peredam_Suara', R, 'Baja_Knalpot', tutup=True, ujung=(True, True), sudut=35)
    pipa('Ujung_Knalpot', [(.44, 3.20, .30), (.46, 3.28, .295), (.47, 3.35, .280), (.472, 3.40, .262)], .021, 'Baja_Knalpot'); kotak('Tangki_Bensin', (-.46, -.10), (1.72, 2.28), (.222, .36), 'Plastik', .04)
    silinder('Ban_Serep', (0, 3.06, .455), (0, 3.06, .335), [(0, .10), (0, .27), (.15, .295), (.85, .295), (1, .27), (1, .19), (.8, .17), (.8, .02)], 'Karet', seg=48) if 0 else None
def bangun(): rumah_roda(); lantai(); mesin(); suspensi(); knalpot()
