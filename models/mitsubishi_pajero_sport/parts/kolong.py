"""Kolong: rumah roda, sasis tangga, lengan ganda depan, gardan belakang, peredam, gardan kopel, tangki, knalpot, ban serep gantung, pelumpur, sekat lumpur depan. Letak dari foto P1, P5, P6, P7."""
import math
import bmesh, numpy as np
from mathutils import Vector
from .bentuk import *
from .tambal import loft
from .alat import bulat, putar, pegas
from .bantu import cor
from .common import new_obj, B, add_tube, ellipse_2d
from .roda import HB
WB_ = 2.80
from .buntut import BWB
def kotak(nama, x, s, z, mat, r=.012, cermin=False, miring=0.):
    """Balok bertepi bulat; miring = geser z per meter s."""
    bm = bmesh.new(); cx, cs = sum(x)/2, sum(s)/2; a, b = abs(x[1]-x[0])/2, abs(s[1]-s[0])/2; cor(bm, lambda p, q, n=0.: Vector(B(cx+p, cs+q, n+miring*q)), bulat([(-a, -b), (a, -b), (a, b), (-a, b)], min(r*1.6, a*.9, b*.9), 4), (), z[0], z[1], r*.6, r*.6); return new_obj(nama, bm, mat, mirror=cermin, sharp_angle=40)
def pipa(nama, P, r, mat, cermin=False, n=14, halus=24):
    P = halusi(np.array(P, float), halus) if len(P) > 2 else np.array(P, float); bm = bmesh.new(); add_tube(bm, [Vector(B(*p)) for p in P], ellipse_2d(r, r, n)); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return new_obj(nama, bm, mat, mirror=cermin, sharp_angle=50)
def silinder(nama, a, b, prof, mat, cermin=False, seg=28):
    a, b = Vector(B(*a)), Vector(B(*b)); d = b-a; L = d.length; bm = bmesh.new(); putar(bm, a, d.normalized(), [(t*L, r) for t, r in prof], seg); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return new_obj(nama, bm, mat, mirror=cermin, sharp_angle=35)
def rumah_roda():
    for nm, A, s0 in (('Depan', ARD, 0.), ('Belakang', ARB, WB_)):
        A = halusi(np.vstack([np.array(A, float), P((.872, 3.262, .52), (.835, 3.285, .42))]) if nm == 'Belakang' else np.array(A, float), 44); c = np.array([s0, HB]); d = A[:, 1:]-c; rr = np.linalg.norm(d, axis=1); u = d/rr[:, None]; xs_ = SISI.f(A[:, 1:]); R = []
        for x, dr in ((None, -.003), (None, .010), (.76, .030), (.62, .030), (.500, .015), (.490, -.005)):
            q = c+u*(np.maximum(rr+dr, .415)[:, None]); R.append(np.c_[(xs_-(.012 if dr < 0 else .030)) if x is None else np.full(len(A), x), q])
        q = c+u*.16; R.append(np.c_[np.full(len(A), .490), q]); loft('Rumah_Roda_'+nm, np.array(R), 'Karpet_Roda', cermin=True, sudut=50)
def lantai():
    s = np.array([.47, .62, 1.2, 1.9, 2.24, 2.38, 2.60, 3.10, 3.40, 3.72]); z = np.array([.50, .455, .445, .445, .455, .58, .66, .66, .60, .60]); hw = np.array([.50, .80, .80, .80, .79, .52, .49, .49, .66, .66]); R = []
    for si, zi, w in zip(s, z, hw):
        t = .10 if si < 2.35 else .02; R.append([(x, si, zi+t*math.exp(-(x/.15)**4)) for x in (-w, -w*.92, -.44, -.30, -.22, -.17, -.12, 0, .12, .17, .22, .30, .44, w*.92, w)])
    loft('Lantai_Bawah', np.array(R), 'Bodi_Bawah', sudut=30, tebal=.002)
    R = [[(x, si, zi) for x in np.linspace(-.74 if zi > .82 else -.50, .74 if zi > .82 else .50, 11)] for si, zi in ((.48, .47), (.44, .52), (.38, .62), (.34, .78), (.33, .84), (.32, 1.02))]; loft('Dinding_Mesin', R, 'Bodi_Bawah', sudut=35, tebal=.002)
    # sasis tangga: dua rel kotak yang naik di atas gardan
    L = halusi(np.array([(.395, -.66, .47), (.405, -.40, .46), (.415, .10, .42), (.425, .36, .385), (.468, .70, .365), (.47, 1.4, .355), (.47, 2.05, .365), (.465, 2.45, .47), (.46, 2.80, .545), (.46, 3.15, .515), (.47, 3.70, .50)]), 46); R = [[(x-.032, a, z), (x+.032, a, z), (x+.032, a, z+.092), (x-.032, a, z+.092)] for x, a, z in L]; loft('Rel_Sasis', R, 'Besi_Gelap', tutup=True, ujung=(True, True), cermin=True, sudut=35)
    for i, (a, z) in enumerate(((.62, .375), (1.35, .365), (2.02, .38), (3.62, .50))): kotak(f'Palang_Sasis_{i+1}', (-.46, .46), (a-.045, a+.045), (z, z+.070), 'Besi_Gelap')
    for i, a in enumerate((.72, 1.38, 2.02)): kotak(f'Braket_Pijakan_{i+1}', (.49, .80), (a-.030, a+.030), (.345, .372), 'Besi_Gelap', .006, True)
def mesin():
    kotak('Bak_Oli', (-.14, .16), (-.40, .05), (.335, .52), 'Alumunium', .03); kotak('Blok_Mesin', (-.20, .22), (-.50, .20), (.50, .92), 'Besi_Gelap', .04); kotak('Transmisi', (-.13, .13), (.20, .86), (.350, .60), 'Alumunium', .06); kotak('Transfer_Case', (-.10, .24), (.86, 1.16), (.340, .56), 'Alumunium', .05)
    kotak('Radiator', (-.36, .36), (-.70, -.665), (.40, .92), 'Besi_Gelap', .006); kotak('Palang_Radiator', (-.46, .46), (-.74, -.63), (.34, .50), 'Besi_Gelap'); kotak('Gardan_Depan', (-.16, .10), (-.12, .12), (.315, .47), 'Alumunium', .05)
    # pelat pelindung bawah dengan celah udara, menyambung ke pelindung bumper
    R = [[(x, a, z+.035*(abs(x)/.33)**4) for x in np.linspace(-.33, .33, 15)] for a, z in ((-.80, .345), (-.775, .300), (-.72, .268), (-.55, .262), (-.30, .275), (-.18, .300))]; loft('Pelindung_Mesin', R, 'Plastik', sudut=30, tebal=.003)
    for i, (x0, x1, z) in enumerate(((.10, .205, .333), (.135, .205, .305))): silinder(f'Pelindung_Celah_{i+1}', (x0, (-.788, -.755)[i], z-.008), (x1, (-.785, -.752)[i], z-.008), [(0, .0045), (1, .0045)], 'Gelap', True, 10)
    for i, z in enumerate((.333, .305)): silinder(f'Pelindung_Celah_Tengah_{i+1}', (-.062, (-.790, -.757)[i], z-.008), (.062, (-.790, -.757)[i], z-.008), [(0, .0045), (1, .0045)], 'Gelap', False, 10)
    silinder('As_Roda_Depan', (.12, .0, .39), (.700, 0, HB), [(0, .014), (0, .046), (.14, .048), (.20, .022), (.26, .015), (.62, .015), (.68, .022), (.78, .046), (1, .050), (1, .010)], 'Besi_Gelap', True)
    # sekat lumpur di depan ban
    R = [[(x, a, z) for x, a, z in q] for q in ([(.455, -.415, .420), (.60, -.452, .425), (.74, -.455, .430), (.795, -.415, .420)], [(.455, -.405, .345), (.60, -.435, .345), (.74, -.440, .350), (.795, -.405, .350)], [(.462, -.405, .300), (.60, -.437, .300), (.745, -.440, .310), (.79, -.405, .325)], [(.472, -.400, .246), (.59, -.432, .243), (.735, -.436, .262), (.775, -.402, .285)])]; loft('Sekat_Lumpur_Depan', R, 'Plastik', cermin=True, sudut=40, tebal=.004)
def suspensi():
    silinder('Knuckle_Depan', (.665, 0, HB), (.790, 0, HB), [(0, .036), (0, .062), (.27, .068), (.47, .054), (.77, .044), (.77, .030), (1, .030), (1, .010)], 'Besi_Gelap', True); pipa('Knuckle_Lengan', [(.700, 0, .42), (.690, .010, .31), (.690, .005, .262)], .024, 'Besi_Gelap', True); pipa('Knuckle_Atas', [(.700, 0, .42), (.655, .020, .525), (.600, .030, .590), (.596, .030, .665)], .020, 'Besi_Gelap', True)
    for nm, L in (('Bawah', [((.690, -.03, .045), .255, .030), ((.60, -.05, .075), .262, .036), ((.47, -.11, .20), .300, .036), ((.38, -.12, .24), .320, .036)]), ('Atas', [((.590, .012, .048), .655, .022), ((.54, -.04, .09), .672, .024), ((.47, -.10, .15), .690, .026)])): loft('Lengan_'+nm, [[(p[0], p[1], z), (p[0], p[2], z), (p[0], p[2], z+t), (p[0], p[1], z+t)] for p, z, t in L], 'Besi_Gelap', tutup=True, ujung=(True, True), cermin=True, sudut=35)
    silinder('Peredam_Depan', (.565, .02, .29), (.500, .03, .82), [(0, .014), (.03, .028), (.55, .028), (.57, .014), (1, .014)], 'Besi_Gelap', True); bm = bmesh.new(); pegas(bm, Vector(B(.542, .023, .475)), Vector(B(.505, .029, .78)), .058, .0075, 5); new_obj('Pegas_Depan', bm, 'Besi_Gelap', mirror=True, sharp_angle=60)
    pipa('Batang_Kemudi', [(.30, -.16, .385), (.50, -.155, .375), (.640, -.130, .370)], .010, 'Besi_Gelap', True); pipa('Knuckle_Kemudi', [(.640, -.130, .370), (.665, -.08, .365), (.690, -.01, .365)], .013, 'Besi_Gelap', True); pipa('Stabiliser', [(0, -.30, .345), (.36, -.30, .345), (.44, -.22, .345), (.57, -.03, .33)], .014, 'Besi_Gelap', True, halus=30)
    # gardan belakang: rumah bulat besar di tengah, tabung as, pelat penutup bersirip baut
    s0, z0_ = WB_, .355; R = []
    for x, rz, rs in ((-.700, .040, .040), (-.50, .042, .042), (-.30, .046, .046), (-.21, .066, .060), (-.14, .098, .088), (-.07, .122, .112), (0, .126, .120), (.07, .122, .112), (.14, .098, .088), (.21, .066, .060), (.30, .046, .046), (.50, .042, .042), (.700, .040, .040)): R.append([(x-.012, s0+rs*math.cos(t), z0_+rz*math.sin(t)) for t in np.linspace(0, math.tau, 33)[:-1]])
    loft('Gardan', R, 'Besi_Gelap', tutup=True, ujung=(True, True), sudut=50); silinder('Gardan_Tutup', (-.012, s0+.092, z0_), (-.012, s0+.150, z0_), [(0, .122), (.20, .122), (.22, .108), (.62, .092), (1, .050), (1, .001)], 'Besi_Gelap', seg=40); silinder('Gardan_Leher', (.0, s0-.09, z0_+.01), (.02, s0-.34, z0_+.03), [(0, .085), (.35, .062), (.9, .045), (1, .058), (1, .01)], 'Besi_Gelap')
    for k in range(10): t = k/10*math.tau; silinder(f'Gardan_Baut_{k+1}', (-.012+.114*math.cos(t), s0+.102, z0_+.114*math.sin(t)), (-.012+.114*math.cos(t), s0+.112, z0_+.114*math.sin(t)), [(0, .0075), (.8, .0075), (1, .006), (1, .001)], 'Baja', seg=6)
    silinder('Poros_Belakang', (.60, WB_, HB), (.790, WB_, HB), [(0, .046), (.45, .050), (.60, .044), (.60, .028), (1, .028), (1, .01)], 'Besi_Gelap', True); silinder('Kopel', (.02, WB_-.34, .385), (.06, 1.16, .455), [(0, .046), (.03, .036), (.97, .036), (1, .046), (1, .01)], 'Baja_Knalpot')
    pipa('Lengan_Belakang_Bawah', [(.47, 2.03, .365), (.50, 2.40, .325), (.52, 2.74, .295)], .021, 'Besi_Gelap', True); pipa('Batang_Panhard', [(-.43, 2.96, .47), (.10, 2.955, .445), (.45, 2.95, .415)], .014, 'Besi_Gelap'); pipa('Stabiliser_Belakang', [(0, 3.02, .335), (.38, 3.02, .335), (.47, 2.96, .34), (.49, 2.80, .355)], .011, 'Besi_Gelap', True, halus=30)
    kotak('Dudukan_Pegas', (.375, .515), (2.70, 2.84), (.392, .412), 'Besi_Gelap', .01, True); bm = bmesh.new(); pegas(bm, Vector(B(.445, 2.77, .412)), Vector(B(.450, 2.77, .60)), .058, .0075, 5); new_obj('Pegas_Belakang', bm, 'Besi_Gelap', mirror=True, sharp_angle=60)
    kotak('Dudukan_Peredam', (.418, .460), (2.86, 2.93), (.268, .375), 'Besi_Gelap', .008, True); silinder('Peredam_Belakang', (.438, 2.90, .292), (.400, 3.05, .66), [(0, .012), (.02, .026), (.55, .026), (.57, .031), (.95, .031), (1, .012)], 'Besi_Gelap', True)
def knalpot():
    pipa('Pipa_Knalpot', [(.16, .10, .48), (.25, .40, .405), (.27, .80, .395), (.27, 1.6, .395), (.27, 2.02, .400), (.30, 2.40, .47), (.32, 2.72, .535), (.40, 2.98, .54), (.445, 3.22, .53), (.450, 3.45, .47), (.447, 3.58, .437)], .0270, 'Baja_Knalpot', halus=70); silinder('Katalis', (.262, .58, .395), (.27, .98, .395), [(0, .028), (.14, .058), (.86, .058), (1, .028)], 'Baja_Knalpot'); silinder('Peredam_Suara', (.27, 1.35, .398), (.27, 1.90, .398), [(0, .028), (.05, .072), (.95, .072), (1, .028)], 'Baja_Knalpot')
    c = np.array(UJ); silinder('Ujung_Knalpot', tuple(c-[.02, .14, -.010]), tuple(c), [(0, .024), (.2, .029), (1, .029), (1, .0262), (.35, .0258), (.35, .001)], 'Besi_Gelap'); kotak('Tangki_Bensin', (-.40, -.08), (1.42, 2.18), (.345, .50), 'Plastik', .04)
UJ = (.446, 3.690, .427)
def ban_serep():
    """Ban serep ukuran penuh tergantung di bawah lantai belakang, terlihat di bawah bumper."""
    c = (0., 3.285, .528); a = Vector(B(*c)); hw = .122; pr = [(-hw+.030, .236), (-hw+.004, .262), (-hw, .300), (-hw+.004, .335), (-hw+.022, .366)]; R_ = .3795; S = 60; bm = bmesh.new(); putar(bm, a, Vector((0, 0, 1)), pr, 96, False); putar(bm, a, Vector((0, 0, 1)), [(-n, r) for n, r in pr[::-1]], 96, False)
    x = np.array([-.100, -.094, -.070, -.064, -.060, -.056, -.050, -.024, -.020, -.016, -.010, .010, .016, .020, .024, .050, .056, .060, .064, .070, .094, .100]); dl = np.array([0, 1, 1, 0, 2, 2, 0, .6, 2, 2, 0, 0, 2, 2, .6, 0, 2, 2, 0, 1, 1, 0]); G = []
    for h, k in zip(x, dl):
        r0 = R_-.0145*(abs(h)/.100)**4; br = []
        for i in range(S):
            for u, on in ((0, 0), (.02, 1), (.12, 1), (.14, 0), (.55, 0)): r = r0-(.008 if k == 2 else .006*k*on); t = (i+u+(.5 if h < 0 else 0)+abs(h)*4)/S*math.tau; br.append(bm.verts.new(a+Vector((r*math.cos(t), r*math.sin(t), h))))
        G.append(br)
    N = len(G[0])
    for p, q in zip(G, G[1:]):
        for i in range(N): bm.faces.new((p[i], p[(i+1) % N], q[(i+1) % N], q[i]))
    n0 = [f for f in bm.faces]; bmesh.ops.recalc_face_normals(bm, faces=n0); new_obj('Ban_Serep', bm, 'Ban', sharp_angle=30)
    silinder('Ban_Serep_Pelek', (c[0], c[1], c[2]-.092), (c[0], c[1], c[2]+.092), [(0, .240), (0, .228), (.18, .222), (.20, .060), (.5, .055), (.5, .001)], 'Besi_Gelap', seg=64); silinder('Ban_Serep_Rantai', (0, c[1], c[2]-.06), (0, c[1], .66), [(0, .035), (.05, .035), (.05, .008), (1, .008)], 'Besi_Gelap')
def pelumpur():
    """Pelumpur karet di belakang roda belakang, tergantung dari bibir bumper."""
    R = []
    for z, s, x0, x1 in ((.60, 3.195, .650, .878), (.50, 3.212, .642, .872), (.42, 3.226, .640, .868), (.34, 3.243, .640, .862), (.275, 3.258, .641, .857), (.256, 3.262, .648, .850), (.250, 3.264, .660, .838)): R.append([(x0, s, z), (x0+.012, s+.001, z), ((x0+x1)/2, s+.001, z), (x1-.012, s+.001, z), (x1, s-.004, z)])
    kotak('Pelumpur_Braket', (.70, .85), (3.195, 3.320), (.560, .600), 'Plastik', .004, True); loft('Pelumpur_Belakang', R, 'Karet', cermin=True, sudut=40, tebal=.005)
def bangun(): rumah_roda(); lantai(); mesin(); suspensi(); knalpot(); ban_serep(); pelumpur()
