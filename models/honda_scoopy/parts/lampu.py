"""Lampu depan bulat (kubah, cincin DRL, proyektor, lencana SCOOPY), sein depan, penutup atas."""
import math
import bmesh, numpy as np
from mathutils import Vector, Matrix
from . import bodi_depan as bd
from .panel import tri, halusi
from .common import B, new_obj, add_tube, ellipse_2d, rounded_rect_2d
from .permukaan import Kulit, panel, rapat, lengkung, pita, geser_uv, geser_kulit, tempel, faset, jembatan, alas
from .alat import pelat, bulat, putar, rangka3, baut
K = {}
TENGAH = [(652,509),(638,510),(618,514),(598,519),(575,527),(550,541),(520,563),(495,592),(470,628),(452,662),(438,700),(430,731)]
def siapkan():
    if not bd.K: bd.siapkan()
    c = halusi([tri(S=p, x=0) for p in TENGAH], 13); e = halusi(bd.K['G']['kaca'], 40); t = np.linspace(0, 1, 13)**.92; e = np.array([e[int(round(a*39))] if a in (0, 1) else e[int(a*39)]*(1-(a*39) % 1)+e[min(39, int(a*39)+1)]*((a*39) % 1) for a in t]); c[-1] = e[-1]*[0, 1, 1]
    R = [np.stack([e[:, 0]*math.sin(f*math.pi/2), c[:, 1]+(e[:, 1]-c[:, 1])*(1-math.cos(f*math.pi/2)), c[:, 2]+(e[:, 2]-c[:, 2])*(1-math.cos(f*math.pi/2))], 1) for f in (0, .28, .54, .78, 1.)]
    for r in R[1:]: r[-1] = e[-1]*[0, 1, 1]+(r[-1]-r[-1])   # ujung bawah bertemu di tengah
    for i, f in enumerate((0, .28, .54, .78, 1.)): R[i][-1] = e[-1]+np.array([.012*f, 0, 0])
    K['kubah'] = Kulit(R, simetris=True, ke=(0, -1, .6)); return K['kubah']
def bangun():
    k = siapkan(); V = np.linspace(0, 1, 90); kr = np.vstack([np.stack([np.ones(90), V], 1), np.stack([-np.ones(90), V[::-1]], 1), np.stack([np.linspace(-1, 1, 60)[1:-1], np.zeros(58)], 1)])
    gl = k.foto('S', [(600,519),(603,530),(607,548)]); gl = np.vstack([gl, [[1., gl[-1, 1]+.004]]]); vs = gl[0, 1]; gl[0, 0] = 0; g = lengkung(gl, 6, False); g = np.vstack([g[::-1]*[-1, 1], g[1:]]); vt = np.linspace(g[-1, 1], 1, 80)
    panel('Lampu_Kaca', k, np.vstack([g, np.stack([np.ones(80), vt], 1)[1:], np.stack([-np.ones(80), vt[::-1]], 1)[1:-1]]), 'Kaca_Lampu', celah=.0016, tebal=.0022, r=.0010, jarak=.009)
    va = np.linspace(0, g[-1, 1], 16); panel('Lampu_Tutup_Atas', k, np.vstack([np.stack([np.linspace(-1, 1, 60), np.zeros(60)], 1), np.stack([np.ones(16), va], 1)[1:], g[::-1][1:], np.stack([-np.ones(16), va[::-1]], 1)[1:-1]]), 'Kaca_Asap', celah=.0006, tebal=.003)
    # bak lampu
    kb = geser_kulit(k, lambda q: -.004-.066*np.clip((1-np.abs(q[:, 0]))/.42, 0, 1)**.6*np.clip((1-q[:, 1])/.16, .15, 1)**.7*np.clip((q[:, 1]+.03)/.25, .25, 1), 41, 41); kn = geser_uv(k, np.vstack([g, np.stack([np.ones(80), vt], 1)[1:], np.stack([-np.ones(80), vt[::-1]], 1)[1:-1]]), .002)[0]
    panel('Lampu_Bak', kb, kn, 'Dasar_Lampu', celah=0, tebal=.002, r=0, jarak=.008)
    isi(k); sein(); atas(k)
# Bidang isi lampu: hasil pencocokan 15 titik cincin ke foto G (rms 4.5 px = 2 mm)
CS, CZ, MIRING, EA, EB, LK = .1524, .8309, .6411, .0788, .0913, .0197
def ruang():
    c_, s_ = math.cos(MIRING), math.sin(MIRING); o = Vector(B(0, CS, CZ)); up = Vector((0, -s_, c_)); n = Vector((0, c_, s_)); ux = Vector((1, 0, 0))
    return lambda a, b, d=0.: o+ux*a+up*b+n*(LK*(1-(b/EB)**2)+d)
def isi(k):
    F = K['F'] = ruang()
    def pr(a_, d, n=0.):
        c_, s2 = math.sin(a_), math.cos(a_); m = Vector((c_/EA, s2/EB)).normalized(); return F(EA*c_+m.x*d, EB*s2+m.y*d, n)
    def bilah(nm, prof, A, mat, tutup, sharp=40):      # profil (radial, maju) disapu menyusuri cincin
        bm = bmesh.new(); R = [[bm.verts.new(pr(a, d, n)) for d, n in prof] for a in A]; m = len(prof)
        for r, q in (zip(R, R[1:]+R[:1]) if tutup else zip(R, R[1:])):
            for i in range(m): bm.faces.new((r[i], q[i], q[(i+1) % m], r[(i+1) % m]))
        if not tutup: bm.faces.new(R[0]); bm.faces.new(R[-1][::-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return new_obj(nm, bm, mat, sharp_angle=sharp)
    penuh = np.linspace(0, math.tau, 144, endpoint=False)
    bilah('Lampu_Cincin', [(math.cos(t)*.0122, math.sin(t)*.0080) for t in np.linspace(0, math.tau, 20, endpoint=False)], penuh, 'Cincin_LED', True, 70)
    bilah('Lampu_Cincin_Alas', [(-.0155, -.012), (.0165, -.012), (.0165, -.004), (.0128, -.0016), (.0118, -.005), (-.0118, -.005), (-.0128, -.0016), (-.0155, -.004)], penuh, 'Hitam_Kilap', True)
    kotak = lambda d0, d1, n0, n1, c=.0012: [(d0, n0), (d1, n0), (d1, n1-c), (d1-c, n1), (d0+c, n1), (d0, n1-c)]
    bilah('Lampu_Lencana', kotak(-.0135, .0095, -.008, .0105), np.linspace(-.57, .57, 36), 'Hitam_Kilap', False)
    tulis(pr)
    lb = bmesh.new()
    for sx, nm in ((1, 'Kn'), (-1, 'Kr')):
        a0 = sx*(math.pi/2+.035); bilah('Lampu_Klip_'+nm, kotak(-.0165, .0165, -.012, .0110, .0018), np.linspace(a0-.205, a0+.205, 14), 'Hitam_Kilap', False)
        for L in ([(-.150, .0010), (-.150, .0085), (-.030, .0085), (-.030, -.0010)], [(.150, -.0010), (.150, -.0085), (.030, -.0085), (.030, .0010)]):
            P = []                                      # dua jendela cahaya berbentuk C yang saling berpilin
            for (a, d), (e, f) in zip(L, L[1:]): P += [(a+(e-a)*q, d+(f-d)*q) for q in np.linspace(0, 1, 6)[:-1]]
            garis_pipih(lb, [pr(a0+a, d, .0110) for a, d in P+[L[-1]]], .0021, F)
    new_obj('Lampu_Klip_Cahaya', lb, 'Cincin_LED', sharp_angle=40)
    proyektor(F)
def garis_pipih(bm, P, w, F, tebal=.0007):
    """Garis datar bersudut runcing di bidang isi lampu."""
    n = (F(0, 0, 1)-F(0, 0, 0)).normalized(); P = [Vector(p) for p in P]; m = len(P); R = []
    for i, p in enumerate(P):
        a = (p-P[i-1]).normalized() if i else None; b = (P[i+1]-p).normalized() if i < m-1 else None; a = a or b; b = b or a; sa, sb = n.cross(a).normalized(), n.cross(b).normalized(); s = (sa+sb).normalized(); s = s*(w/2/max(.5, s.dot(sa)))
        R.append([bm.verts.new(x) for x in (p-s-n*.001, p+s-n*.001, p+s+n*tebal, p-s+n*tebal)])
    for r, q in zip(R, R[1:]):
        for i in range(4): bm.faces.new((r[i], r[(i+1) % 4], q[(i+1) % 4], q[i]))
    bm.faces.new(R[0][::-1]); bm.faces.new(R[-1])
def tulis(pr):
    """SCOOPY stensil timbul mengikuti busur cincin; dibaca dari depan, jadi berjalan dari +x ke -x."""
    h, w, jr = .0112, .86, .34; W = 6*w+5*jr; bm = bmesh.new()
    for i, kr in enumerate('SCOOPY'):
        for g in SCOOPY[kr]:
            P = []
            for (a, b), (c, d) in zip(g, g[1:]): P += [(a+(c-a)*q, b+(d-b)*q) for q in (0, .5)]
            P.append(g[-1]); garis_pipih(bm, [pr(-(((i*(w+jr)+a*w)/W-.5)*.94), -.002+h*(.5-b), .0105) for a, b in P], h*.20, K['F'])
    new_obj('Lampu_Lencana_Teks', bm, 'Cincin_LED', sharp_angle=40)
SCOOPY = {'S': [[(1,.0),(.18,0),(0,.12),(0,.34),(.14,.46),(.86,.54),(1,.66),(1,.88),(.82,1),(0,1)]], 'C': [[(1,0),(.2,0),(0,.16),(0,.84),(.2,1),(1,1)]], 'O': [[(0,.36),(0,.16),(.2,0),(.8,0),(1,.16),(1,.36)],[(0,.64),(0,.84),(.2,1),(.8,1),(1,.84),(1,.64)]],
 'P': [[(0,1),(0,0),(.82,0),(1,.14),(1,.44),(.82,.58),(.28,.58)]], 'Y': [[(0,0),(0,.36),(.2,.54),(.8,.54),(1,.36),(1,0)],[(.5,.54),(.5,1)]]}
def proyektor(F):
    """Rumah hitam bersudut dengan tiga balok kristal; ukuran dari foto G di bidang cincin."""
    lb, tg, y0 = .0495, .0165, -.0080; o = F(0, y0, 0); n = (F(0, 0, 1)-F(0, 0, 0)).normalized(); up = Vector((0, -n.z, n.y)); G = lambda a, b, d=0.: o+Vector((a, 0, 0))+up*b+n*d
    kt = lambda a, b, r: bulat([(-a, -b), (a, -b), (a, b), (-a, b)], r, 6)
    bm = bmesh.new(); putar(bm, F(0, -.004, -.052), n, [(0, .061), (.010, .0605), (.022, .057), (.032, .050), (.039, .038), (.043, .020), (.0442, .002)], 64); new_obj('Lampu_Bola', bm, 'Hitam_Kilap', sharp_angle=60)
    bm = bmesh.new(); pelat(bm, G, bulat([(-.052, -.0265), (.052, -.0265), (.058, .027), (.042, .042), (-.042, .042), (-.058, .027)], [.005, .005, .006, .008, .008, .006], 6), [kt(lb, tg, .0035)], -.022, .0050, .0016); new_obj('Lampu_Rumah', bm, 'Hitam_Kilap', sharp_angle=36)
    bm = bmesh.new(); pelat(bm, G, kt(lb+.001, tg+.001, .0035), (), -.018, -.0135, .0002); new_obj('Lampu_Reflektor', bm, 'Reflektor', sharp_angle=36)
    bl = bmesh.new(); mt = bmesh.new(); m = 16
    for i in range(3):
        x0 = -lb+(2*lb)*i/3+.0009; x1 = -lb+(2*lb)*(i+1)/3-.0009; V = [[bl.verts.new(G(x0+(x1-x0)*a/m, -tg+.0008+(2*tg-.0016)*b/m, -.0050+.0068*(1-(2*a/m-1)**4)*math.sqrt(max(0, 1-(2*b/m-1)**2)))) for b in range(m+1)] for a in range(m+1)]
        for a in range(m):
            for b in range(m): bl.faces.new((V[a][b], V[a+1][b], V[a+1][b+1], V[a][b+1]))
        bmesh.ops.create_uvsphere(mt, u_segments=20, v_segments=12, radius=.0072, matrix=Matrix.Translation(G((x0+x1)/2, 0, -.0105)))
        if i < 2: pelat(mt, G, [(x1+.0002, -tg+.001), (x1+.0016, -tg+.001), (x1+.0016, tg-.001), (x1+.0002, tg-.001)], (), -.0132, -.0020, .0001)
    bmesh.ops.recalc_face_normals(bl, faces=bl.faces); new_obj('Lampu_Kristal', bl, 'Kaca_Bening', sharp_angle=60); new_obj('Lampu_Mata', mt, 'LED_Mata', sharp_angle=40)
def sein():
    k, q = bd.K['sisi'], bd.K['sein']; q = rapat(q, k, .0025); i2 = geser_uv(k, q, .0034)[0]
    panel('Sein_Dpn_Bingkai', k, q, 'Satin_Hitam', lubang=[i2], celah=.0004, naik=.0002, tebal=.009, r=.0007, tepi=.0025, cermin=True); panel('Sein_Dpn_Kaca', k, i2, 'Kaca_Bening', celah=.0003, naik=.0012, tebal=.0018, r=.0008, tepi=.0025, jarak=.006, cermin=True)
    faset('Sein_Dpn_Reflektor', k, i2, 'Reflektor', cermin=True); panel('Sein_Dpn_Alas', k, q, 'Plastik', celah=0, naik=-.0175, tebal=.002, r=0, cermin=True)
    c, n = k.pn([i2.mean(0)]); bm = bmesh.new()
    for sx in (1, -1):
        p = (c[0]-n[0]*.0075)*[sx, 1, 1]; m = Matrix.Translation(B(*p))@Matrix.Diagonal((1., .9, 1.25, 1.)); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=.0098, matrix=m)
    new_obj('Sein_Dpn_Bohlam', bm, 'Bohlam_Kuning', sharp_angle=60)
def atas(k):
    """Kulit penutup antara lampu, leher setang, dan tepi atas dek dalam."""
    F = [(0,.2675,.9575),(.030,.268,.954),(.060,.270,.946),(.088,.273,.934),(.108,.275,.923),(.124,.275,.918),(.141,.276,.912)]; R = [(0,.4260,.8595),(.026,.4255,.8590),(.052,.4245,.8590),(.075,.4215,.8605),(.108,.3870,.8790),(.136,.3350,.8960),(.160,.2850,.9000)]
    C = []
    for f, r in zip(F, R):
        f, r = np.array(f), np.array(r); o = []
        for t in (0, .10, .22, .45, .72, 1.): z = f[2]+(r[2]-f[2])*t-.018*math.sin(math.pi*min(1, t**.55))*max(0, 1-f[0]/.12); o.append((f[0]+(r[0]-f[0])*t, f[1]+(r[1]-f[1])*t, z))
        C.append(o)
    ka = K['atas'] = Kulit(C, simetris=True, ke=(0, 0, 1)); e = np.linspace(0, 1, 40); kn = np.vstack([np.stack([np.linspace(-1, 1, 60), np.zeros(60)], 1), np.stack([np.ones(40), e], 1)[1:], np.stack([np.linspace(1, -1, 60), np.ones(60)], 1)[1:], np.stack([-np.ones(40), e[::-1]], 1)[1:-1]]); panel('Penutup_Atas', ka, kn, 'Cat', celah=.0004, r=.0010, tepi=.005)
