"""Kepala setang: kulit sampul, tudung meter, speedometer, saklar, tuas, spion. Semua ikut setang; koordinat kerja = setang lurus."""
import math
import bmesh, numpy as np
from mathutils import Vector
from . import common
from .common import B, new_obj, add_tube, add_cyl, add_box, rounded_rect_2d, ellipse_2d, catmull
from .permukaan import Kulit, panel, rapat, lengkung, pita, geser_uv, geser_kulit, jembatan, tempel
from .alat import pelat, bulat, putar, baut, rangka3, karet
from .saklar_bantu import grip
K = {}
# x: 14 titik (s,z) keliling, dari bawah-depan lewat hidung, atas, belakang, sampai bawah-belakang (ukuran dari uji_titik)
KERANGKA = {
 0.:   [(.345,.840),(.308,.920),(.296,.955),(.274,.976),(.2590,.994),(.2615,1.005),(.281,1.028),(.325,1.043),(.385,1.026),(.434,.996),(.4475,.984),(.441,.962),(.4305,.930),(.4285,.830)],
 .045: [(.346,.840),(.311,.920),(.298,.955),(.276,.976),(.2630,.994),(.2660,1.005),(.288,1.0285),(.330,1.042),(.385,1.030),(.427,1.004),(.4420,.985),(.436,.962),(.4275,.930),(.4275,.830)],
 .064: [(.350,.845),(.316,.920),(.300,.955),(.280,.9755),(.2672,.994),(.2705,1.005),(.294,1.0292),(.334,1.041),(.385,1.032),(.424,1.010),(.4385,.988),(.433,.962),(.4260,.928),(.426,.835)],
 .078: [(.372,.843),(.325,.917),(.303,.955),(.284,.975),(.2725,.994),(.2760,1.0045),(.302,1.030),(.340,1.040),(.385,1.035),(.421,1.016),(.4350,.990),(.430,.962),(.4240,.917),(.404,.838)],
 .087: [(.384,.850),(.336,.926),(.308,.9545),(.288,.9745),(.2765,.994),(.2800,1.0045),(.307,1.030),(.343,1.039),(.386,1.035),(.421,1.018),(.4340,.991),(.429,.964),(.4185,.926),(.388,.850)],
 .0925:[(.384,.940),(.350,.941),(.315,.954),(.292,.974),(.2805,.994),(.2840,1.0045),(.312,1.030),(.346,1.038),(.387,1.035),(.421,1.019),(.4330,.992),(.427,.966),(.4130,.948),(.386,.940)],
 .115: [(.384,.941),(.352,.943),(.319,.954),(.300,.973),(.2905,.993),(.2940,1.0040),(.322,1.029),(.353,1.036),(.391,1.035),(.424,1.021),(.4360,.995),(.431,.970),(.4190,.951),(.386,.941)],
 .145: [(.388,.941),(.356,.943),(.328,.953),(.312,.972),(.3040,.992),(.3080,1.0030),(.335,1.027),(.363,1.035),(.398,1.035),(.429,1.023),(.4420,.997),(.437,.972),(.4250,.952),(.390,.941)],
 .175: [(.396,.941),(.374,.943),(.354,.953),(.342,.971),(.3360,.992),(.3390,1.0025),(.360,1.025),(.380,1.033),(.406,1.034),(.434,1.022),(.4470,.997),(.443,.972),(.4310,.952),(.398,.941)],
 .200: [(.408,.942),(.395,.944),(.382,.953),(.373,.970),(.3690,.991),(.3710,1.0015),(.383,1.021),(.397,1.030),(.416,1.031),(.438,1.020),(.4500,.997),(.446,.972),(.4350,.953),(.410,.942)],
 .2110:[(.410,.946),(.400,.948),(.389,.956),(.381,.972),(.3775,.991),(.3790,1.0005),(.390,1.017),(.402,1.025),(.418,1.026),(.436,1.016),(.4460,.996),(.443,.975),(.4330,.957),(.412,.946)],
 .2150:[(.412,.956),(.406,.957),(.398,.963),(.392,.976),(.3890,.991),(.3900,.9985),(.398,1.010),(.407,1.016),(.418,1.017),(.431,1.010),(.4380,.995),(.436,.979),(.4290,.966),(.414,.956)]}
MO, MU, MN = np.array([0, .392, 1.032]), np.array([0, -.72, .694]), np.array([0, .694, .72])       # bidang muka meter
Mt = lambda X, Y, n=0.: MO+np.array([X, 0, 0])/1000+MU*Y/1000+MN*n/1000
def siapkan():
    X = sorted(KERANGKA); K['k'] = Kulit([[(x, s, z) for s, z in KERANGKA[x]] for x in X], simetris=True, ke=(0, 0, 0), h=True); k = K['k']; k.X = X
    P, n = k.pn([[0, k.tv[6]]]); k.tanda *= 1 if n[0][2] > 0 else -1; k._g = None; return k
def setang(): return dict(parent=common.STATE['STEER_EMPTY'], lokal=common.STEER_INV)
def ob(nm, bm, m, **kw):
    for v in bm.verts: v.co = common.STEER_INV@v.co
    return new_obj(nm, bm, m, parent=common.STATE['STEER_EMPTY'], **kw)
def bangun():
    k = siapkan(); S = setang(); n = len(k.tu)//2; ux = lambda x: float(np.interp(x, k.X, k.tu[n:])); tv = k.tv; m = lambda q: np.asarray(q)*[-1, 1]; f = lambda v, p: k.foto(v, p)
    baris = lambda a, b, v, j=40: np.stack([np.linspace(a, b, j), np.full(j, v)], 1); tegak = lambda u, a, b, j=30: np.stack([np.full(j, u), np.linspace(a, b, j)], 1); sim = lambda h: np.vstack([h, m(h[1:-1])[::-1]])
    # alas tudung meter pada kulit
    dasar = [(0,.281,1.028),(.046,.291,1.030),(.082,.322,1.034),(.099,.362,1.036),(.093,.393,1.032),(.070,.415,1.018),(.036,.428,1.002),(0,.4335,.9965)]; D = k.titik(dasar); D[0, 0] = D[-1, 0] = 0; K['alas'] = D
    lb = lengkung(np.vstack([D, m(D[1:-1])[::-1]]), 8); vf = tv[5]
    sm = f('B', lengkung([(1491,566),(1489,522),(1484,488),(1476,466),(1461,456),(1442,452),(1424,456)], 5, False)); sm[0, 1] = 1.; sm = np.vstack([sm, [[sm[-1, 0]+.02, 1.]]])
    # tepi bawah leher: bidang miring celah hitam dibaca dari foto S
    def garis(us, a, b):
        o = []
        for u in us:
            w = np.stack([np.full(80, u), np.linspace(a, b, 80)], 1); P = k.p(w); g = P[:, 2]-(.9315-(P[:, 1]-.307)*.640); i = np.where(g > 0)[0]; i = i[0] if len(i) else 79; o.append([u, w[i, 1] if i == 0 else w[i-1, 1]+(w[i, 1]-w[i-1, 1])*(-g[i-1])/(g[i]-g[i-1])])
        return np.array(o)
    uk = np.linspace(0, ux(.0925), 50); gb = garis(uk, 1., .62); gd = garis(uk, 0., .30); K['bawah'] = (gb, gd); pot = lambda q, g: np.interp(q, g[:, 0], g[:, 1])
    j_ = next(i for i in range(len(sm)) if sm[i, 1] < pot(sm[i, 0], gb)); sm = np.vstack([[[sm[j_, 0], pot(sm[j_, 0], gb)]], sm[j_:]]); gs = gb[gb[:, 0] < sm[0, 0]-1e-4]; gl = gb[gb[:, 0] > sm[0, 0]+1e-4]
    h = np.vstack([baris(0, 1, vf), tegak(1, vf, 1)[1:], baris(1, sm[-1, 0], 1)[1:], sm[::-1][1:], gs[::-1]])
    btn = tombol(k); panel('Setang_Atas', k, sim(h), lubang=[lb]+[b for b in btn['lubang']], tepi=.004, **S)
    panel('Setang_Samping', k, np.vstack([sm, baris(sm[-1, 0], gl[-1, 0], 1, 14)[1:-1], gl[::-1]]), cermin=True, **S)
    # sampul depan dengan bukaan tuas di bawah garis belah
    a, b, vb = ux(.1500), ux(.2085), tv[2]+.35*(tv[3]-tv[2]); bk = lengkung([(a, vf), (a+.004, vf-.35*(vf-vb)), (a+.012, vb+.012), (a+.05, vb), (b-.05, vb), (b-.012, vb+.012), (b, vf-.4*(vf-vb)), (b, vf)], 6, False)
    h = np.vstack([baris(0, a, vf, 30), bk[1:-1], baris(b, 1, vf, 6), tegak(1, vf, 0)[1:], baris(1, gd[-1, 0], 0)[1:-1], gd[::-1]]); q = f('G', lengkung([(3338,834),(3350,828),(3362,834),(3362,842),(3348,844),(3338,840)], 3)); panel('Setang_Depan', k, sim(h), lubang=[q, m(q)], tepi=.004, **S)
    panel('Setang_Lubang', k, q, 'Plastik', naik=-.006, r=0, cermin=True, **S)
    # rongga hitam di balik bukaan + ujung rumah
    kd = geser_kulit(k, lambda q: np.where(np.abs(q[:, 0]) > .3, -.018, -.004), 61, 41); q = np.vstack([baris(a-.05, .985, vf+.02, 20), baris(.985, a-.05, vb-.05, 20)]); panel('Setang_Rongga', kd, q, 'Plastik', celah=0, r=0, cermin=True, **S)
    R0 = k.p(tegak(1, 0, 1, 60)); c = np.array([.2150, .4175, .990]); jembatan('Setang_Ujung', [R0, c+(R0-c)*.93+[.0006, 0, 0], c+(R0-c)*.5+[.0006, 0, 0]], 'Cat', cermin=True, lantai=True, parent=S['parent'], lokal=S['lokal'])
    for s_ in (-.0011,): q = baris(0, a, vf, 40); pita('Alas_Belah', k, rapat(q, k, .008, False), [(-.006, 0), (.006, 0), (.006, -.0012), (-.006, -.0012)], 'Cat', naik=-.0027, cermin=True, parent=S['parent'], lokal=S['lokal'])
    pita('Alas_Leher', k, rapat(sm, k, .008, False), [(-.006, 0), (.006, 0), (.006, -.0012), (-.006, -.0012)], 'Cat', naik=-.0027, cermin=True, parent=S['parent'], lokal=S['lokal'])
    bm = bmesh.new()
    for sx in (1, -1): p, nn = k.pn(f('B', [(1471,540)])); p, nn = p[0]*[sx, 1, 1], nn[0]*[sx, 1, 1]; d = Vector((nn[0], -nn[1], nn[2])); putar(bm, B(*(p+nn*.0002)), d, [(0, .0068), (.0008, .0068), (.0010, .0060), (-.0010, .0056)], 28); baut(bm, B(*(p-nn*.001)), d, .0045, .0024, 'plus')
    ob('Setang_Baut', bm, 'Satin_Hitam', sharp_angle=34)
    meter(k, S); tuas(S); spion(S); kabel()
    tm = f('B', [(1545,419),(1560,419),(1569,435),(1553,436)]); c = np.array([0, tm[:, 1].mean()]); du, dv = k.turun([c]); eu, ev = .0088/np.linalg.norm(du), .0088/np.linalg.norm(dv); q = np.array([c+[-eu, -ev], c+[eu, -ev], c+[eu, ev], c+[-eu, ev]]); g = lengkung(np.vstack([q[i]*.86+q[(i+1) % 4]*.14 if j == 0 else q[i]*.14+q[(i+1) % 4]*.86 for i in range(4) for j in (0, 1)]), 3)
    panel('Lencana_Setang', k, g, 'Satin_Hitam', celah=0, naik=.0016, tebal=.003, r=.0005, tepi=.002, jarak=.004, **S); tempel('Lencana_Sayap', k, q*.92+c*.08, 'Lencana', naik=.0018, **S)
def tombol(k):
    S = setang(); L = []; f = k.foto; m = lambda q: q*[-1, 1]; o = {}
    # kiri nyata = x negatif (foto B dicerminkan); kanan nyata lewat 'Bm'
    data = {'Saklar_Lampu': ('B', [(1339,399),(1353,395),(1372,403),(1377,417),(1368,424),(1354,413)], .0016, -1), 'Saklar_Sein': ('B', [(1403,424),(1412,437),(1410,454),(1396,463),(1382,459),(1382,441),(1392,428)], .0042, -1), 'Saklar_Klakson': ('B', [(1370,479),(1394,473),(1396,492),(1372,499)], .0024, -1),
            'Saklar_Henti': ('Bm', [(1647,339),(1660,339),(1677,357),(1665,361),(1650,349)], .0016, 1), 'Saklar_Starter': ('Bm', [(1660,410),(1691,405),(1692,424),(1660,430)], .0030, 1)}
    for nm, (v, p, h, sd) in data.items():
        q = f(v, p); u = q if sd > 0 else m(q); b = lengkung(np.vstack([x for i in range(len(u)) for x in (u[i]*.72+u[(i+1) % len(u)]*.28, u[i]*.28+u[(i+1) % len(u)]*.72)]), 4) if nm != 'Saklar_Sein' else lengkung(u, 5)
        L.append(b); panel(nm+'_Alas', k, geser_uv(k, b, -.003)[0], 'Plastik', celah=0, naik=-.0050, r=0, tepi=.003, **S); panel(nm, k, b, 'Satin_Hitam', celah=.0010, naik=h, tebal=.007, r=.0013, tepi=.0025, jarak=.004, **S); o[nm] = b
    # tonjolan jari dan ikon
    for nm, ik, sk in (('Saklar_Sein', 'Ikon_Sein', .46), ('Saklar_Klakson', 'Ikon_Klakson', .60), ('Saklar_Starter', 'Ikon_Starter', .44), ('Saklar_Lampu', 'Ikon_Lampu', .40), ('Saklar_Henti', 'Ikon_Henti', .40)):
        b = o[nm]; c = b.mean(0); du, dv = k.turun([c]); r = sk*np.sqrt(np.abs(np.linalg.norm(np.cross(du, dv)))*_l(b))*.5; eu, ev = r/np.linalg.norm(du), r/np.linalg.norm(dv); h = data[nm][2]
        tempel(nm+'_Ikon', k, [c+[-eu, -ev], c+[eu, -ev], c+[eu, ev], c+[-eu, ev]], ik, naik=h+.0002, n=4, **S)
    b = o['Saklar_Sein']; c = b.mean(0); q = geser_uv(k, b, .0052)[0]; panel('Saklar_Sein_Kenop', k, q, 'Plastik', celah=0, naik=.0064, tebal=.004, r=.0016, tepi=.0025, jarak=.004, **S); return dict(lubang=L)
def _l(p): return abs(.5*float((p[:, 0]*np.roll(p[:, 1], -1)-np.roll(p[:, 0], -1)*p[:, 1]).sum()))
PUNCAK = [(0,66.5,-5),(42,61,-5),(74,44,-4),(89,18,-3),(84,-10,-2),(60,-38,-1),(29,-53,0),(0,-57,0)]; LENSA = [(0,47,-11),(35,45,-11),(60,35,-11),(71,13,-11),(66,-13,-11),(47,-34,-11),(23,-44,-11),(0,-46,-11)]
def meter(k, S):
    A = k.p(K['alas']); C = np.array([Mt(*p) for p in PUNCAK]); I = np.array([Mt(*p) for p in LENSA]); c0 = (A.mean(0)+C.mean(0))/2; R = []
    for i, (a, c) in enumerate(zip(A, C)):
        d = c-a; w = (a+c)/2-c0; w = w-d*(w@d)/max(d@d, 1e-9); w /= max(np.linalg.norm(w), 1e-6); b = np.linalg.norm(d)*(.19 if i < 3 else .16); up = np.array([0, 0, .0]); R.append([a, a+d*.33+w*b*.85, a+d*.68+w*b*.85, c])
    kt = Kulit(R, simetris=True, ke=(0, -1, .5), h=True); K['tudung'] = kt; kn = np.vstack([np.stack([np.linspace(-1, 1, 160), np.zeros(160)], 1), np.stack([np.linspace(1, -1, 160), np.ones(160)], 1)])
    bm = bmesh.new(); N = 192; L = []; us = np.linspace(-1, 1, N, endpoint=False)
    ki = Kulit([[c, c*.70+i*.30+MN*.0012, c*.30+i*.70-MN*.0006, i] for c, i in zip(C, I)], simetris=True, ke=(0, 1, 1))
    for kk, vs in ((kt, np.linspace(0, .93, 14)), (ki, (.05, .12, .25, .4, .55, .7, .85, 1.))):
        for v in vs: L.append([bm.verts.new(B(*p)) for p in kk.p(np.stack([us, np.full(N, v)], 1))])
    e = ki.p(np.stack([us, np.ones(N)], 1)); L.append([bm.verts.new(B(*p)) for p in e-MN*.007])
    for a, b in zip(L, L[1:]):
        for i in range(N): bm.faces.new((a[i], a[(i+1) % N], b[(i+1) % N], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); f0 = max(bm.faces, key=lambda f: f.calc_center_median().z)
    if f0.normal.z < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    ob('Meter_Tudung', bm, 'Hitam_Kilap', sharp_angle=50)
    # muka meter bertekstur + kaca
    for nm, d, mt, sk in (('Meter_Muka', -.0065, 'Meter', 1.02), ('Meter_Kaca', -.0006, 'Kaca_Meter', 1.005)):
        bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); q = Kulit([[p] * 2 for p in LENSA], simetris=True) if False else None; O = np.array([[ (p-MO)@np.array([1, 0, 0]), (p-MO)@MU] for p in e])*sk; kb = .0022 if nm == 'Meter_Kaca' else 0; G = []
        for r in (1., .8, .55, .28): G.append([bm.verts.new(B(*(MO+np.array([x*r, 0, 0])+MU*y*r+MN*(-.011+d+kb*(1-r*r))))) for x, y in O])
        ct = bm.verts.new(B(*(MO+MN*(-.011+d+kb))))
        for a, b in zip(G, G[1:]):
            for i in range(N): bm.faces.new((a[i], a[(i+1) % N], b[(i+1) % N], b[i]))
        for i in range(N): bm.faces.new((G[-1][i], G[-1][(i+1) % N], ct))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); nb = Vector((0, -MN[1], MN[2]))
        if next(iter(bm.faces)).normal.dot(nb) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        ub = Vector((0, -MU[1], MU[2])); o_ = B(*MO)
        for fc in bm.faces:
            for l in fc.loops: w = l.vert.co-o_; l[uv].uv = (.5+w.x/.150, .5+w.dot(ub)/.100)
        ob(nm, bm, mt, sharp_angle=180, weighted=False)
    # tombol SEL di tepi bawah
    F = rangka3(B(*Mt(9, -37, -11)), (1, 0, 0), (0, -MU[1], MU[2]), (0, -MN[1], MN[2])); bm = bmesh.new(); g = bulat([(-.0105,-.0070),(.0105,-.0070),(.0085,.0060),(-.0085,.0060)], [.001, .001, .006, .006], 7); pelat(bm, F, g, (), -.006, .0032, .0012); ob('Meter_Tombol', bm, 'Karet', sharp_angle=40)
    bm = bmesh.new(); pelat(bm, F, [(x*1.16, y*1.14+.0004) for x, y in g], (), -.006, .0012, .0006); ob('Meter_Tombol_Bingkai', bm, 'Hitam_Kilap', sharp_angle=40)
    a = kt.foto('G', [(3458,655),(3345,690),(3345,712),(3458,680)]) if False else None; vv = .20; du, dv = kt.turun([[0, vv]]); eu, ev = .0275/np.linalg.norm(du), .0070/np.linalg.norm(dv); tempel('Teks_Tudung', kt, [[eu, vv+ev], [-eu, vv+ev], [-eu, vv-ev], [eu, vv-ev]], 'Teks_Honda_Putih', naik=.0005, **S)
G0, G1 = np.array([.2125, .4190, .9905]), np.array([.3460, .4460, .9790])
def sumbu(sx):
    d = (G1-G0)/np.linalg.norm(G1-G0); v = np.array([0, 0, 1.])-d*d[2]; v /= np.linalg.norm(v); n = np.cross(d, v); n *= np.sign(n[1])
    return lambda t, a=0., b=0.: tuple((G0+d*abs(t)+v*a+n*b)*[sx, 1, 1])
def tuas(S):
    kr, st, ka, ht = (bmesh.new() for _ in range(4))
    for sx in (1, -1):
        s = sumbu(sx); grip(kr, s, sx, .0060, math.radians(-30 if sx > 0 else 40)); p = lambda t: B(*s(sx*t)); add_tube(st, [p(t) for t in (-.09, .03, .118)], ellipse_2d(1, 1, 24), scale_list=[.0111]*3); d = (p(.1)-p(0)).normalized()
        putar(ht, p(.1146), d, [(0, .0120), (.0010, .0150), (.0022, .0160), (.0120, .0160), (.0165, .0150), (.0185, .0125), (.0188, .0100), (.0176, .0092), (.0176, .0030)], 40); baut(st, p(.1318), d, .0050, .0022, 'L')
        # rumah tuas + tuas + bola ujung
        bl = lambda x, y, z: B(sx*x, y, z); add_box(ka, bl(.172, .352, .981), (.034, .034, .030), (0, 0, sx*-28), bev=.004); add_box(ka, bl(.1700, .3310, .981), (.028, .018, .020), (0, 0, sx*-20), bev=.003); add_cyl(ka, bl(.172, .333, .966), bl(.172, .333, .997), .0062, seg=20); add_cyl(st, bl(.172, .333, .997), bl(.172, .333, 1.0), .0050, seg=6)
        add_tube(ka, [bl(*q) for q in np.array(catmull([(.160,.334,.982),(.182,.329,.9815),(.215,.3245,.978),(.252,.3280,.970),(.292,.3365,.960),(.326,.3440,.9505)], 7))], rounded_rect_2d(.0085, .0145, .0038, 3), up_hint=Vector((0, 0, 1))); bmesh.ops.create_uvsphere(ka, u_segments=24, v_segments=14, radius=.0082, matrix=__import__('mathutils').Matrix.Translation(bl(.330, .3450, .9495)))
    # tabung minyak rem di atas lengan kanan
    F = rangka3(B(.1480, .3580, 1.0290), (1, -.10, .02), (.10, 1, .10), (0, -.10, 1)); pelat(ka, F, bulat([(-.0230,-.0160),(.0220,-.0190),(.0225,.0170),(-.0215,.0180)], .0050, 6), (), -.012, .0070, .0012); pelat(ka, F, bulat([(-.0245,-.0175),(.0235,-.0205),(.0240,.0185),(-.0230,.0195)], .0055, 6), (), .0035, .0085, .0010)
    for x in (-.016, .016): baut(st, F(x, 0, .0084), F(0, 0, 1)-F(0, 0, 0), .0032, .0016, 'plus')
    ob('Grip', kr, 'Grip', sharp_angle=40); ob('Setang_Batang', st, 'Baut_Seng', sharp_angle=34); ob('Tuas_Rem', ka, 'Satin_Hitam', sharp_angle=36); ob('Bandul_Setang', ht, 'Satin_Hitam', sharp_angle=32)
def spion(S):
    kr, bt, bd, cp, kc, rg = (bmesh.new() for _ in range(6))
    for sx in (1, -1):
        b = lambda x, y, z: B(sx*x, y, z); a, c = b(.1460, .4115, 1.0290), b(.1462, .4045, 1.0745); d = c-a; putar(kr, a, d, [(0, .0135), (.0010, .0142), (.0040, .0142), (.0050, .0118), (.0300, .0112), (.0445, .0104), (.0460, .0092)], 32)
        o = Vector(b(.2900, .4500, 1.1620)); nn = Vector((-sx*.20, -1, -.05)).normalized(); up = Vector((0, 0, 1)); up = (up-nn*up.dot(nn)).normalized(); ka = up.cross(nn)
        add_tube(bt, catmull([b(.1462,.4050,1.066), b(.1466,.4030,1.090), b(.1510,.4020,1.1040), b(.1660,.4040,1.1140), b(.2050,.4110,1.1310), b(.2450,.4190,1.1480), tuple(o-nn*.027-ka*sx*.018-up*.008)], 8), ellipse_2d(.0050, .0050, 16))
        rx, ry = .0530, .0555; X = lambda r, t, n, g=0.: o+ka*(math.cos(t)*rx*r-sx*g*.011)+up*(math.sin(t)*ry*r-g*.004)+nn*n; T = np.linspace(0, math.tau, 72, endpoint=False)
        def cinc(bm, prof, tutup=(False, False), g=0.):
            R = [[bm.verts.new(X(r, t, n, g)) for t in T] for r, n in prof]
            for p, q in zip(R, R[1:]):
                for i in range(72): bm.faces.new((p[i], p[(i+1) % 72], q[(i+1) % 72], q[i]))
            if tutup[0]: bm.faces.new(R[0])
            if tutup[1]: bm.faces.new(R[-1])
        cinc(kc, [(.945, .0004), (.6, .0009), (.3, .0011), (.02, .0012)], (0, 1)); cinc(rg, [(.945, 0), (.950, .0022), (.975, .0030), (1.0, .0020), (1.006, -.004), (1.0, -.0075), (.97, -.0078)])
        cinc(bd, [(.985, -.0065), (1.0, -.0090), (.985, -.0150), (.93, -.0225), (.84, -.0290), (.72, -.0340), (.60, -.0368), (.58, -.0350)]); cinc(cp, [(.660, -.0240), (.664, -.0340), (.645, -.0372), (.60, -.0400), (.50, -.0445), (.36, -.0478), (.33, -.0474), (.31, -.0484), (.15, -.0500), (.02, -.0502)], (0, 1), 1.)
        putar(cp, o-nn*.030-ka*sx*.0205-up*.0095, -nn+Vector((-sx*.75, .0, -.35)), [(0, .0105), (.010, .0100), (.020, .0078), (.026, .0062)], 24)
    for bm in (kc, rg, bd, cp): bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for bm in (kc,):
        for f in list(bm.faces):
            if f.normal.y > 0: f.normal_flip()
    ob('Spion_Karet', kr, 'Plastik', sharp_angle=36); ob('Spion_Tangkai', bt, 'Satin_Hitam', sharp_angle=50); ob('Spion_Punggung', bd, 'Cat', sharp_angle=60); ob('Spion_Tutup', cp, 'Satin_Hitam', sharp_angle=36); ob('Spion_Cincin', rg, 'Plastik', sharp_angle=50); ob('Spion_Kaca', kc, 'Cermin', sharp_angle=60)
def kabel():
    bm = bmesh.new(); t = lambda P, r: add_tube(bm, catmull([B(*p) for p in P], 8), ellipse_2d(r, r, 12))
    t([(.176,.350,.972),(.187,.354,.948),(.176,.358,.932),(.145,.360,.925),(.108,.358,.922),(.070,.350,.912),(.03,.33,.900)], .0046); t([(.206,.398,.960),(.204,.390,.940),(.184,.378,.926),(.150,.370,.917),(.105,.365,.914),(.060,.355,.905)], .0040)
    ob('Setang_Kabel', bm, 'Karet', sharp_angle=60)
