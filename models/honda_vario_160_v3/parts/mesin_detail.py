"""Detail mekanis: sokbreker, silinder bersirip, bak mesin, lengan ayun, radiator, CVT, knalpot, footstep, standar.
Acuan: foto knalpot dan sisi kanan belakang Vario 160; tingkat kepadatan detail disetarakan dengan model Vario 150 pembanding."""
import math
import bmesh, bpy, numpy as np
from mathutils import Matrix, Vector, Euler
from . import common
from .common import B, new_obj, add_tube, add_cyl, add_box, ellipse_2d, rounded_rect_2d, catmull, R_F, R_R, WB
from .panel import kulit
from .alat import *
from .roda_detail import buang
K, SH, DS, CR, AL, KA = 'Plastic_MatteBlack', 'Satin_Hitam', 'Dark_Steel', 'Baut_Seng', 'Cast_Alu', 'Rubber_Grip'
def sisi(x0, sx):
    """Bidang samping: u = s (ke belakang), v = z, n = keluar."""
    return lambda s, z, n=0.: B(x0+sx*n, s, z)
def rusuk(bm, X, P, w, t0, t1):
    """Rusuk cor sepanjang garis P di bidang X."""
    for (a, b), (c, d) in zip(P, P[1:]):
        e = Vector((c-a, d-b)); l = e.length; e /= l; f = Vector((-e.y, e.x)); q = [(0, -w/2), (l, -w/2), (l, w/2), (0, w/2)]; pelat(bm, X, bulat([(a+e.x*i+f.x*j, b+e.y*i+f.y*j) for i, j in q], w*.4, 3), (), t0, t1, min(.0008, w*.25))
def sokbreker():
    buang('Rear_Shock_Damper', 'Rear_Shock_Spring'); a, b = B(-.1095, 1.322, .374), B(-.1115, 1.135, .620); d = (b-a).normalized(); L = (b-a).length; p = lambda f: a+(b-a)*f
    t = bmesh.new(); h = bmesh.new(); r = bmesh.new(); s = bmesh.new(); c = bmesh.new()
    putar(h, p(.045), d, [(0, .0130), (.006, .0165), (.030, .0175), (.034, .0205), (.040, .0205), (.044, .0175), (.125, .0175), (.129, .0160)], 36)           # tabung bawah
    putar(h, p(.150), d, [(0, .0190), (.0015, .0330), (.0065, .0345), (.0085, .0330), (.0085, .0200)], 40)                                                     # dudukan per bawah
    for k in range(4):                                                                                                                                       # tangga setelan
        putar(t, p(.105)+d*(k*.0034), d, [(0, .0176), (.0004, .0215-.0006*k), (.0026, .0215-.0006*k), (.0030, .0176)], 6 if k % 2 else 36)
    putar(c, p(.42), d, [(0, .0062), (L*.42, .0062)], 24)                                                                                                    # batang krom
    putar(r, p(.700), d, [(0, .0080), (.004, .0125), (.012, .0130), (.016, .0100), (.020, .0135), (.030, .0138), (.034, .0105), (.038, .0145), (.050, .0148)], 28)   # karet benturan
    putar(h, p(.840), d, [(0, .0200), (0.0005, .0335), (.0035, .0350), (.0080, .0340), (.0120, .0240), (.0240, .0215), (.0280, .0130)], 40)                     # mangkuk atas
    pegas(s, p(.176), p(.840), .0274, .0044, 8.0)
    for q, n in ((a, 'b'), (b, 'a')):
        putar(h, q-Vector((.0150, 0, 0)), (1, 0, 0), [(0, .0145), (.0010, .0158), (.0290, .0158), (.0300, .0145)], 32); putar(r, q-Vector((.0168, 0, 0)), (1, 0, 0), [(0, .0095), (.0008, .0118), (.0328, .0118), (.0336, .0095)], 28)
        baut(c, q-Vector((.0170, 0, 0)), (-1, 0, 0), .0072, .0060, 'hex')
    for sx in (-1, 1): pelat(h, sisi(-.1095+sx*.0205, sx), bulat([(1.290, .345), (1.352, .345), (1.340, .380), (1.322, .391), (1.304, .380)], .008, 5), (), 0, .0055, .0010)          # kuping dudukan di bak CVT
    add_tube(h, [a, p(.05)], ellipse_2d(.0125, .0125, 20)); add_tube(h, [p(.93), b], ellipse_2d(.0125, .0125, 20))
    for n, bm, m in (('Sok_Tabung', h, SH), ('Sok_Setelan', t, CR), ('Sok_Karet', r, KA), ('Sok_Per', s, 'Shock_Black'), ('Sok_Krom', c, CR)): new_obj(n, bm, m, sharp_angle=34)
def mesin():
    buang('Engine_Cylinder_Block', 'Right_Swingarm_Engine', 'Engine_Hoses', 'Engine_Head_Hardware', 'Powertrain_Hardware'); al = bmesh.new(); bt = bmesh.new(); hi = bmesh.new(); ka = bmesh.new(); gm = bmesh.new()
    # bak mesin: kotak cor bertalang + penutup kanan bertulang
    add_box(al, B(0, .905, .275), (.168, .182, .145), (0, 0, 0), bev=.018)
    X = sisi(.082, 1); P = bulat([(.818, .200), (.985, .196), (1.030, .235), (1.035, .330), (.990, .372), (.880, .376), (.822, .340)], .020, 6); pelat(al, X, P, (), -.004, .012, .0025)
    X2 = sisi(.094, 1); pelat(al, X2, _isi(P, .013), (), 0, .012, .0040)
    for i in range(10): j = int(i*len(P)/10); c = Vector((.927, .285)); q = Vector(P[j]); q = q+(c-q).normalized()*.0065; putar(al, X(q.x, q.y, .010), (1, 0, 0), [(0, .0070), (.0050, .0066)], 20); baut(bt, X(q.x, q.y, .015), (1, 0, 0), .0036, .0034, 'hex')
    rusuk(al, X2, [(.850, .230), (.900, .285), (.850, .335)], .0050, .010, .0150); rusuk(al, X2, [(.900, .285), (.985, .290)], .0050, .010, .0150)
    putar(hi, X2(.965, .345, .006), (1, 0, 0), [(0, .0120), (.010, .0120), (.010, .0150), (.018, .0150), (.0195, .0135)], 20); putar(bt, X2(.945, .222, .010), (1, 0, 0), [(0, .0105), (.002, .0105)], 24); baut(bt, X2(.945, .222, .012), (1, 0, 0), .0070, .0050, 'hex')
    # silinder mendatar bersirip
    putar(gm, B(0, .872, .272), B(0, .7, .285)-B(0, .872, .272), [(0, .058), (.115, .058)], 40); d = (B(0, .7, .285)-B(0, .872, .272)).normalized(); u = Vector((1, 0, 0)); v = d.cross(u); v = v if v.z > 0 else -v
    for i in range(10): f = rangka3(B(0, .872, .272)+d*(.012+i*.0104), u, v, d); g = .070+.004*(i%2); pelat(al, f, bulat([(-g, -.062), (g, -.062), (g, .062), (-g, .062)], .014, 5), (), 0, .0030, .0007)
    f = rangka3(B(0, .872, .272)+d*.116, u, v, d); pelat(al, f, bulat([(-.076, -.066), (.076, -.066), (.076, .066), (-.076, .066)], .014, 5), (), 0, .040, .0030); pelat(gm, f, bulat([(-.066, -.055), (.066, -.055), (.066, .055), (-.066, .055)], .016, 5), (), .0405, .070, .0070)
    for x in (-.056, .056):
        for z in (-.044, 0, .044): baut(bt, f(x, z, .0660) if abs(z) > .01 else f(x, z, .0690), d, .0044, .0040, 'hex')
    putar(hi, B(-.074, .735, .295), (-1, 0, .1), [(0, .0100), (.012, .0100), (.013, .0075), (.026, .0075), (.028, .0055)], 20); add_tube(ka, catmull([B(-.100, .735, .298), B(-.112, .770, .335), B(-.080, .840, .400), B(-.050, .900, .430)], 8), ellipse_2d(.0034, .0034, 10))
    # saluran masuk, bodi throttle, injektor
    add_tube(al, catmull([B(0, .745, .345), B(-.008, .775, .378), B(-.018, .812, .396)], 6), ellipse_2d(.019, .019, 20)); q0, q1 = B(-.018, .812, .396), B(-.040, .862, .416); putar(al, q0, q1-q0, [(0, .0255), (.004, .0255), (.004, .0215), (.040, .0215), (.040, .0265), (.046, .0265)], 32); karet(ka, q1+(q1-q0)*.0, B(-.096, .965, .436), .0270, 5, 28); add_tube(ka, catmull([B(-.094, .961, .4355), B(-.122, .996, .438), B(-.146, 1.020, .432)], 6), ellipse_2d(.0235, .0235, 22)); klem(bt, B(-.047, .876, .4186), B(-.096, .965, .436)-q1, .0268)
    add_box(hi, B(.006, .838, .412), (.022, .034, .030), (0, 0, -20), bev=.003); putar(hi, B(-.012, .800, .418), B(0, -.4, 1)-B(0, 0, 0), [(0, .0070), (.016, .0070), (.018, .0055), (.030, .0055)], 18)
    add_box(gm, B(0, .962, .300), (.100, .080, .110), (0, 0, 0), bev=.016)
    # lengan ayun kanan: cor bertulang, naf, mur roda
    A = sisi(.100, 1); P = bulat([(.930, .245), (.930, .320), (1.040, .312), (1.170, .288), (WB-.030, R_R+.030), (WB+.022, R_R+.026), (WB+.034, R_R), (WB+.022, R_R-.026), (WB-.030, R_R-.030), (1.160, .235), (1.040, .240)], [.012, .012, .03, .03, .012, .014, .014, .014, .012, .03, .03], 5)
    pelat(al, A, P, [bulat([(1.075, .258), (1.075, .292), (1.160, .277), (1.205, .262), (1.160, .250)], .008, 5)], -.004, .012, .0022); tp = _isi(P, .004); add_tube(al, [A(*q, .0125) for q in tp], rounded_rect_2d(.0060, .0075, .0018, 3), closed=True, up_hint=Vector((1, 0, 0)))
    rusuk(al, A, [(.955, .282), (1.065, .275)], .0060, .010, .0165); rusuk(al, A, [(1.210, .262), (WB-.026, R_R)], .0060, .010, .0165)
    putar(al, B(.076, WB, R_R), (1, 0, 0), [(0, .0230), (.030, .0245), (.046, .0245), (.049, .0225)], 36); putar(bt, B(.125, WB, R_R), (1, 0, 0), [(0, .0180), (.0025, .0180)], 32); pelat(bt, sisi(.1275, 1), lingkar(WB, R_R, .0135, 6), (), 0, .0110, .0012); putar(bt, B(.1385, WB, R_R), (1, 0, 0), [(0, .0078), (.008, .0078), (.009, .0068)], 24)
    for i in range(3): putar(bt, B(.1398+i*.0020, WB, R_R), (1, 0, 0), [(0, .0078), (.0006, .0085), (.0012, .0078)], 24)
    add_tube(bt, [B(.1420, WB, R_R+.0115), B(.1420, WB, R_R-.0125)], ellipse_2d(.0012, .0012, 8))
    putar(gm, B(-.060, WB, R_R), (-1, 0, 0), [(0, .046), (.020, .052), (.030, .052)], 40)
    for i in range(8): g = i*math.pi/4; c = B(-.075, WB+math.cos(g)*.050, R_R+math.sin(g)*.050); add_tube(gm, [c, c+Vector((-.020, 0, 0))], ellipse_2d(.0050, .0050, 12))
    add_box(gm, B(.092, WB-.052, R_R+.046), (.012, .060, .030), (38, 0, 0), bev=.003)
    # selang pendingin + klem
    for P_, r in (([(.068, .745, .315), (.112, .820, .340), (.130, .920, .362), (.134, .990, .372)], .0115), ([(.060, .770, .232), (.104, .840, .216), (.128, .930, .222), (.132, 1.000, .238)], .0115)):
        c = catmull([B(*x) for x in P_], 8); add_tube(ka, c, ellipse_2d(r, r, 18)); c = [Vector(x) for x in c]; klem(bt, c[2], c[3]-c[1], r); klem(bt, c[-3], c[-2]-c[-4], r)
    add_tube(ka, catmull([B(.050, .700, .330), B(.030, .740, .372), B(.050, .830, .392), B(.080, .930, .400)], 8), ellipse_2d(.0050, .0050, 12))
    for n, bm, m, a in (('Mesin_Cor', al, AL, 32), ('Mesin_Baut', bt, CR, 28), ('Mesin_Hitam', hi, SH, 32), ('Mesin_Selang', ka, KA, 50), ('Mesin_Gelap', gm, 'Gunmetal_CVT', 34)): new_obj(n, bm, m, sharp_angle=a)
def _isi(P, d):
    from .alat import _geser, _luas
    P = P if _luas(P) > 0 else P[::-1]; return _geser(P, d)
def radiator():
    buang('Radiator_Core', 'Radiator_Core_Backing', 'Radiator_Shroud_Louvers'); M = Matrix.Translation(B(.145, 1.00, .312))@Euler((math.radians(-20), 0, 0), 'XYZ').to_matrix().to_4x4()
    X = lambda u, v, n=0.: M@Vector((n, u, v)); f = bmesh.new(); c = bmesh.new(); k = bmesh.new(); b = bmesh.new()
    pelat(k, X, bulat([(-.072, -.078), (.072, -.078), (.072, .078), (-.072, .078)], .006, 4), (), -.026, -.022, .0008)
    for i in range(13): pelat(c, X, [(-.066, -.0610+i*.0102-.0011), (.066, -.0610+i*.0102-.0011), (.066, -.0610+i*.0102+.0011), (-.066, -.0610+i*.0102+.0011)], (), -.022, -.0030, .0003)       # pipa pipih
    for i in range(46): u = -.0640+i*.00285; w = .0007*(1 if i%2 else -1); pelat(c, X, [(u-.00025+w, -.061), (u+.00025+w, -.061), (u+.00025-w, .061), (u-.00025-w, .061)], (), -.0210, -.0042, .0001)     # sirip
    for s in (1, -1):
        pelat(c, X, bulat([(-.070, s*.0640), (.070, s*.0640), (.066, s*.0790), (-.066, s*.0790)], .004, 4), (), -.0260, -.0010, .0020)
        for i in range(9): pelat(c, X, [(-.060+i*.015-.0010, s*.0655), (-.060+i*.015+.0010, s*.0655), (-.060+i*.015+.0010, s*.0775), (-.060+i*.015-.0010, s*.0775)], (), -.0015, .0004, .0003)
    # kisi "<" bersarang; tipis, tepi depan terang seperti foto
    fr = bulat([(-.078, -.050), (-.050, -.086), (.076, -.086), (.076, .084), (-.040, .084), (-.078, .056)], .010, 5); pelat(f, X, fr, [_isi(fr, .0075)[::1]], -.020, .0160, .0014)
    n = 7
    for i in range(n):
        o = i*.0185; q = [(min(-.030+o*1.05, .071), .079-o*.05), (-.064+o, .050-o*.32), (-.012+o*.98, -.079)]; q[2] = q[2] if q[2][0] <= .068 else (.068, q[1][1]-(.068-q[1][0])*((q[1][1]+.079)/(q[2][0]-q[1][0]))); add_tube(f, [X(a, z, .0085) for a, z in _halus(q, .008)], rounded_rect_2d(.0040, .0200, .0012, 2), up_hint=M.to_3x3()@Vector((1, 0, 0)))
    for z in (.050, .012, -.030): pelat(f, X, [(-.070, z-.0014), (.072, z-.0014), (.072, z+.0014), (-.070, z+.0014)], (), .0000, .0060, .0005)
    for u, v in ((-.066, .060), (.066, .074), (.066, -.076), (-.044, -.076)): putar(f, X(u, v, .012), X(0, 0, 1)-X(0, 0, 0), [(0, .0088), (.0055, .0082)], 24); baut(b, X(u, v, .0172), X(0, 0, 1)-X(0, 0, 0), .0046, .0040, 'hex')
    # leher pengisi + tutup
    h = X(.030, .088, -.012); d = X(0, 1, 0)-X(0, 0, 0); putar(c, h-d*.010, d, [(0, .0120), (.014, .0120), (.014, .0165), (.017, .0165)], 28); putar(b, h+d*.007, d, [(0, .0185), (.0025, .0185), (.0045, .0150), (.0065, .0150), (.0075, .0130)], 32); pelat(b, rangka3(h+d*.013, X(1, 0, 0)-X(0, 0, 0), X(0, 0, 1)-X(0, 0, 0), d), bulat([(-.024, -.005), (.024, -.005), (.024, .005), (-.024, .005)], .004, 4), (), 0, .0025, .0006)
    # penutup perak di belakang kisi (foto: pelat cor terang di antara knalpot dan radiator)
    Y = sisi(.112, 1); pl = bulat([(1.045, .392), (1.110, .372), (1.128, .330), (1.092, .300), (1.030, .345)], .010, 5); pelat(c, Y, pl, [], -.004, .010, .0022); baut(b, Y(1.104, .352, .010), (1, 0, 0), .0044, .0040, 'hex'); baut(b, Y(1.055, .372, .010), (1, 0, 0), .0044, .0040, 'hex')
    for nm, bm, m, a in (('Radiator_Rangka', f, K, 32), ('Radiator_Inti', c, AL, 30), ('Radiator_Belakang', k, DS, 40), ('Radiator_Baut', b, CR, 28)): new_obj(nm, bm, m, sharp_angle=a)
def _halus(P, r=.012, n=6):
    o = [P[0]]
    for a, p, b in zip(P, P[1:], P[2:]):
        a, p, b = Vector(a), Vector(p), Vector(b); f = min(r, (a-p).length*.45, (b-p).length*.45); da, db = (a-p).normalized()*f, (b-p).normalized()*f
        for t in np.linspace(0, 1, n): o.append(tuple((p+da)*(1-t)**2+p*2*t*(1-t)+(p+db)*t*t))
    return o+[P[-1]]
def cvt():
    """Rumah CVT cor di belakang penutup plastik: flens, rusuk, baut, rumah gigi akhir."""
    buang('CVT_Housing'); g = bmesh.new(); b = bmesh.new(); X = sisi(-.088, -1); q = [(.84+math.cos(a)*.096, R_R+.055+math.sin(a)*.096) for a in np.linspace(math.pi/2, 3*math.pi/2, 22)]+[(WB+math.cos(a)*.100, R_R+math.sin(a)*.100) for a in np.linspace(-math.pi/2, math.pi/2, 22)]
    pelat(g, X, q, (), 0, .040, .0030); pelat(g, X, _isi(q, -.0060), (), .0400, .0480, .0016); pelat(g, X, _isi(q, .0100), (), .0480, .0610, .0040)
    n = len(q); C = Vector((1.06, R_R+.028))
    for i in range(0, n, 4):
        p = Vector(q[i]); m = (C-p).normalized(); p = p+m*.001; putar(g, X(p.x, p.y, .020), (-1, 0, 0), [(0, .0095), (.0300, .0090), (.0325, .0080)], 22); baut(b, X(p.x, p.y, .0520), (-1, 0, 0), .0048, .0042, 'hex')
    for s in np.linspace(.86, WB-.02, 9): 
        zt = R_R+.055+.096+(s-.84)/(WB-.84)*(-.055+.004); add_box(g, B(-.108, s, zt-.004), (.041, .0040, .014), (0, 0, 0), bev=.0010); zb = R_R+.055-.096+(s-.84)/(WB-.84)*(-.055-.004); add_box(g, B(-.108, s, zb+.004), (.041, .0040, .014), (0, 0, 0), bev=.0010)
    # rumah gigi akhir
    P = bulat([(WB-.090, R_R+.030), (WB-.030, R_R+.074), (WB+.050, R_R+.066), (WB+.078, R_R+.010), (WB+.058, R_R-.056), (WB-.030, R_R-.066), (WB-.088, R_R-.030)], .024, 6); Y = sisi(-.149, -1); pelat(g, Y, P, (), -.004, .0060, .0024)
    for i in range(3, len(P), 9): p = Vector(P[i]); p += (Vector((WB-.01, R_R))-p).normalized()*.008; dekat = min((p-Vector(k)).length for k in q[::4]) < .017; None if dekat else baut(b, Y(p.x, p.y, .0060), (-1, 0, 0), .0044, .0040, 'hex')
    for a in range(6): t = a*math.pi/3+.3; rusuk(g, Y, [(WB-.008+math.cos(t)*.018, R_R+.002+math.sin(t)*.018), (WB-.008+math.cos(t)*.046, R_R+.002+math.sin(t)*.046)], .0045, .004, .0095)
    putar(g, Y(WB-.008, R_R+.002, .004), (-1, 0, 0), [(0, .0200), (.0060, .0190), (.0075, .0170)], 32); putar(b, Y(WB+.034, R_R-.040, .0060), (-1, 0, 0), [(0, .0110), (.0020, .0110)], 24); baut(b, Y(WB+.034, R_R-.040, .0080), (-1, 0, 0), .0075, .0050, 'hex')
    new_obj('CVT_Rumah', g, 'Gunmetal_CVT', sharp_angle=32); new_obj('CVT_Baut_Rumah', b, CR, sharp_angle=28)
def knalpot():
    """Pelindung panas dengan jendela dan celah (foto knalpot), klem, dudukan, baut cekung."""
    from .bodi_belakang import halus
    buang('Knalpot_Pelindung', 'Knalpot_Baut', 'Knalpot_Ring', 'Exhaust_Header_Pipe'); ax = [(.150,1.135,.236,.030,.034),(.158,1.170,.258,.052,.062),(.164,1.235,.296,.088,.118),(.168,1.330,.345,.104,.150),(.170,1.440,.392,.104,.140),(.170,1.530,.428,.096,.112),(.170,1.556,.439,.084,.096)]; k = np.linspace(0, 1, len(ax))
    def T(a, g, naik=.006):
        q = halus(k, ax, a)[0]; q2 = halus(k, ax, min(a+.02, 1))[0]; q0 = halus(k, ax, max(a-.02, 0))[0]; dd = Vector(q2[:3]-q0[:3]).normalized(); u = Vector((1, 0, 0)).cross(dd).normalized(); u = u if u.z > 0 else -u
        g = math.radians(g); e = 2/4.6; x = abs(math.cos(g))**e*(q[3]/2+naik); y = math.copysign(abs(math.sin(g))**e, math.sin(g))*(q[4]/2+naik*.7); return Vector(q[:3])+Vector((1, 0, 0))*x+u*y, u
    tt = [.215, .335, .375, .46, .60, .80, .905, .965]; vv = [-50, -20, 8, 24, 50, 74]; M = {(i, j): tuple(T(a, g, .0065+(.0035 if i in (5,) and j in (1, 2) else 0))[0]) for i, a in enumerate(tt) for j, g in enumerate(vv)}
    # miringkan tepi celah dan jendela seperti foto
    def ganti(i, j, a, g, n=.0065): M[i, j] = tuple(T(a, g, n)[0])
    ganti(1, 1, .315, -24); ganti(2, 1, .350, -24); ganti(1, 3, .355, 26); ganti(2, 3, .395, 24); ganti(3, 3, .475, 6); ganti(3, 4, .440, 34); ganti(4, 3, .640, 12); ganti(4, 4, .590, 40); ganti(5, 3, .80, 14); ganti(5, 4, .80, 42)
    jd = {(1, 1), (1, 2)}; jw = {(3, 3)}; T_ = {f'{i}_{j}': v for (i, j), v in M.items()}; Q = {'p': [], 'c': [], 'w': []}
    for i in range(len(tt)-1):
        for j in range(len(vv)-1): Q['c' if (i, j) in jd else 'w' if (i, j) in jw else 'p'].append((f'{i}_{j}', f'{i+1}_{j}', f'{i+1}_{j+1}', f'{i}_{j+1}'))
    lp = {}
    for S in (jd, jw):
        for i, j in S:
            for a, b, q in (((i, j), (i+1, j), (i, j-1)), ((i, j+1), (i+1, j+1), (i, j+1)), ((i, j), (i, j+1), (i-1, j)), ((i+1, j), (i+1, j+1), (i+1, j))):
                if q not in S: lp[f'{a[0]}_{a[1]}', f'{b[0]}_{b[1]}'] = .75
    for i in range(3, 7): lp[f'{i}_1', f'{i+1}_1'] = .55
    for j in range(5): lp[f'5_{j}', f'5_{j+1}'] = .45
    kulit(T_, {'Knalpot_Pelindung': (SH, Q['p']), '_c': (None, Q['c']), '_w': (None, Q['w'])}, lp, simetris=False, keluar=(1, 0, 0), celah=.0004, tebal=.0042, bevel=.0012)
    r = bmesh.new(); b = bmesh.new(); d = bmesh.new(); p = bmesh.new()
    for a, g in ((.44, -6), (.885, 4)):
        o, u = T(a, g, .0065); o = B(*o); putar(r, o-Vector((.003, 0, 0)), (1, 0, 0), [(0, .0145), (.0042, .0145), (.0050, .0135), (.0050, .0105), (.0030, .0100)], 32); baut(b, o+Vector((.0005, 0, 0)), (1, 0, 0), .0070, .0045, 'L')
    # pipa leher + flens + klem + sensor O2
    H = catmull([B(.010, .740, .215), B(.028, .770, .172), B(.070, .840, .166), B(.118, .945, .170), B(.140, 1.030, .184), B(.156, 1.090, .206), B(.150, 1.140, .238)], 8); add_tube(p, H, ellipse_2d(.0155, .0155, 24)); pelat(d, rangka3(B(.010, .740, .232), (1, 0, 0), (0, 1, 0), (0, 0, -1)), bulat([(-.038, -.012), (.038, -.012), (.038, .012), (-.038, .012)], .011, 6), (), 0, .008, .001)
    for x in (-.028, .048): baut(b, B(x, .740, .224), (0, 0, -1), .0055, .0060, 'hex')
    c = [Vector(x) for x in H]; w = (c[-3]-c[-6]).normalized(); putar(d, c[-6], w, [(0, .0165), (.0015, .0205), (.020, .0205), (.0215, .0170)], 32); X = rangka3(c[-5]-Vector((0, 0, .0175)), w, (1, 0, 0), (0, 0, -1)); pelat(d, X, [(-.009, -.006), (.009, -.006), (.009, .006), (-.009, .006)], (), -.002, .010, .0008); add_cyl(b, X(0, -.013, .005), X(0, .013, .005), .0030, seg=14); baut(b, X(0, .006, .005), X(0, 1, 0)-X(0, 0, 0), .0050, .0045, 'hex')
    # dudukan tabung ke lengan
    Y = sisi(.112, 1); pelat(d, Y, bulat([(1.196, .262), (1.330, .306), (1.345, .345), (1.312, .352), (1.180, .300)], .010, 5), [lonjong(1.262, .305, .040, .014, .35)], -.004, .004, .0010)
    for s, z in ((1.206, .281), (1.324, .330)): baut(b, Y(s, z, .004), (1, 0, 0), .0066, .0058, 'hex')
    for n, bm, m, a in (('Knalpot_Ring', r, 'Exhaust_Bore', 34), ('Knalpot_Baut', b, CR, 28), ('Knalpot_Dudukan', d, DS, 32), ('Knalpot_Leher', p, DS, 45)): new_obj(n, bm, m, sharp_angle=a)
def footstep():
    """Footstep belakang perak bergerigi (foto): bilah, tulang, gerigi tepi, engsel."""
    buang('Footstep_Belakang'); f = bmesh.new(); b = bmesh.new()
    for sx in (1, -1):
        e = (B(0, 1.022, .302)-B(0, .938, .402)); L = e.length; e /= L; n = Vector((sx, 0, 0)); w = n.cross(e); X = rangka3(B(sx*.198, .938, .402), e, w, n)
        sg = 1 if (w.y > 0) else -1; out = [(0, -.008), (.010, -.015), (.060, -.0155), (.078, -.011), (.090, -.008), (L-.004, -.008), (L, 0), (L-.004, .008), (.090, .008), (.078, .012), (.060, .0165), (.010, .015), (0, .008)]
        pelat(f, X, bulat(out, .004, 4), [lonjong(.046+.0, 0, .018, .0065, 0.)], -.006, .010, .0015)
        for s in (-1, 1):
            for i in range(9): u = .010+i*.0063; pelat(f, X, [(u-.0022, s*.0140), (u+.0022, s*.0140), (u+.0010, s*.0172), (u-.0010, s*.0172)], (), -.004, .0125, .0005)
        for i in range(7): u = .014+i*.0085; pelat(f, X, [(u-.0010, -.0125), (u+.0010, -.0125), (u+.0010, .0125), (u-.0010, .0125)], (), .0095, .0122, .0005)
        q = B(sx*.198, 1.016, .309); add_cyl(f, B(sx*.080, .948, .390), B(sx*.200, .948, .390), .0095, seg=24); putar(b, q+Vector((sx*.010, 0, 0)), (sx, 0, 0), [(0, .0075), (.002, .0075)], 24); baut(b, q+Vector((sx*.012, 0, 0)), (sx, 0, 0), .0046, .0040, 'L')
    new_obj('Footstep_Belakang', f, 'Brushed_Alu', sharp_angle=30); new_obj('Footstep_Baut', b, CR, sharp_angle=28)
def detail_mesin(): sokbreker(); mesin(); radiator(); cvt(); knalpot(); footstep()
