"""Sisi kiri mesin dari foto B: kotak filter udara bersudut dan penutup CVT dua bagian."""
import bmesh, bpy, numpy as np
from .panel import tri, kulit, campur, geser
from .common import B, new_obj, add_tube, add_cyl, add_box, ellipse_2d, catmull
K, SH = 'Plastic_MatteBlack', 'Satin_Hitam'
def f(cx, cy, x):
    """Titik di foto B (piksel potongan 4x) pada jarak x dari tengah; hasil di sisi kiri (x negatif)."""
    p = tri(B=(740+cx/4, 480+cy/4), x=x); return (-x, float(p[1]), float(p[2]))
def bangun_sisi_kiri():
    for n in ('CVT_Cover', 'CVT_Bolts', 'Airbox_eSP'): bpy.data.objects.remove(bpy.data.objects[n])
    h = bpy.data.objects['CVT_Housing']
    for v in h.data.vertices: v.co.x = max(v.co.x, -.150)
    # ---- kotak filter udara
    a = dict(t0=f(275, 400, .150), t1=f(500, 300, .140), t2=f(760, 264, .134), r1=f(530, 428, .190), r2=f(900, 328, .172), tp=f(1005, 440, .150), m2=f(985, 545, .166), m1=f(650, 592, .194),
             b2=f(870, 690, .142), b1=f(745, 650, .152), f1=f(415, 595, .172), f0=f(300, 540, .160))
    q = [('t0','t1','r1','f0'),('t1','t2','r2','r1'),('r1','r2','m2','m1'),('r2','tp','m2'),('f0','r1','f1'),('r1','m1','f1'),('m1','m2','b2','b1'),('f1','m1','b1')]
    lp = ['t0','t1','t2','r2','tp','m2','b2','b1','f1','f0']; dl = {k+'_': (-.086, a[k][1]*.985+.018, a[k][2]*.97+.0135) for k in lp}; a.update(dl)
    dd = [(lp[i], lp[(i+1)%len(lp)], lp[(i+1)%len(lp)]+'_', lp[i]+'_') for i in range(len(lp))]
    tp = [('t0_','t1_','f1_','f0_'),('t1_','t2_','b1_','f1_'),('t2_','r2_','b2_','b1_'),('r2_','tp_','m2_','b2_')]
    cr = {(u, v): .62 for u, v in (('r1','r2'),('r1','f1'),('m1','m2'),('m1','r1'),('r1','t1'),('m1','f1'),('m1','b1'))}; cr.update({(lp[i], lp[(i+1)%len(lp)]): .72 for i in range(len(lp))}); cr.update({(lp[i]+'_', lp[(i+1)%len(lp)]+'_'): .8 for i in range(len(lp))})
    kulit(a, {'Filter_Udara': (K, q), 'Filter_Udara_Dalam': (K, dd+tp)}, cr, simetris=False, keluar=(-1, 0, 0), celah=0, tebal=.0024)
    bm = bmesh.new(); u = [geser(a[k], 0, 0, .004) for k in ('t0','t1','t2')]; add_tube(bm, catmull([B(*p) for p in u], 6), ellipse_2d(.0055, .0045, 12)); w = campur(u[1], u[2], .05); add_box(bm, B(*w), (.018, .016, .016), (0, 0, 0), bev=.003)
    add_tube(bm, catmull([B(-.115, .985, .470), B(-.100, .930, .468), B(-.075, .870, .440), B(-.050, .825, .400)], 6), ellipse_2d(.024, .024, 20))
    for cx, cy in ((390, 668), (595, 682)):
        p = f(cx, cy, .130); add_box(bm, B(*geser(p, .012, 0, .006)), (.030, .030, .022), (0, 0, 0), bev=.004)
    new_obj('Filter_Pipa', bm, 'Rubber_Grip', sharp_angle=40)
    # ---- penutup CVT plastik, dua bagian dengan garis sambung
    c = dict(a1=f(292, 742, .160), a2=f(480, 716, .166), a3=f(650, 746, .168), a4=f(765, 820, .158), tp=f(786, 905, .154), e1=f(768, 990, .154), e2=f(640, 1100, .158), e3=f(440, 1130, .160), e4=f(180, 1080, .162), g1=f(30, 1040, .156), g2=f(18, 960, .160), g3=f(160, 800, .164),
             c1=f(436, 838, .186), c2=f(330, 958, .189), k1=f(690, 890, .180), k2=f(485, 985, .190))
    bk = [('a1','a2','c1'),('a2','a3','k1','c1'),('a3','a4','tp','k1'),('c1','k1','k2','c2'),('k1','tp','e1'),('k2','k1','e1','e2'),('k2','e2','e3'),('c2','k2','e3','e4')]; dp = [('g3','a1','c1','c2'),('g3','c2','e4','g2'),('g2','e4','g1')]
    o = kulit(c, {'CVT_Tutup_Belakang': (SH, bk), 'CVT_Tutup_Depan': (SH, dp)}, {('c1','c2'):.35,('c2','e4'):.35,('a1','c1'):.35,('k2','e3'):.5,('k1','k2'):.4,('c2','k2'):.4}, simetris=False, keluar=(-1, 0, 0), celah=.0010, tebal=.0030)
    lp = ['a1','a2','a3','a4','tp','e1','e2','e3','e4','g1','g2','g3']; d = {k: geser(c[k], .001, 0, 0) for k in lp}; d.update({k+'_': (-.120, c[k][1], c[k][2]) for k in lp})
    kulit(d, {'CVT_Tutup_Dinding': (K, [(lp[i], lp[(i+1)%12], lp[(i+1)%12]+'_', lp[i]+'_') for i in range(12)])}, {(lp[i], lp[(i+1)%12]): 0. for i in range(0)}, simetris=False, keluar=(-1, 0, 0), celah=0, tebal=.0026)
    # baut: hitam cekung di penutup, perak di tepi rumah
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    hb = bmesh.new(); pr = bmesh.new()
    for cx, cy, n in ((443, 905, 'CVT_Tutup_Belakang'), (262, 802, 'CVT_Tutup_Depan'), (226, 992, 'CVT_Tutup_Depan')):
        g = f(cx, cy, .18); m = bpy.data.objects[n]; bv = BVHTree.FromPolygons([v.co for v in m.data.vertices], [p.vertices for p in m.data.polygons]); r = bv.ray_cast(B(-.30, g[1], g[2]), Vector((1, 0, 0)))
        if r[0]: add_cyl(hb, r[0]-Vector((.0012, 0, 0)), r[0]+Vector((.006, 0, 0)), .0092, seg=28); add_cyl(pr, r[0]-Vector((.0016, 0, 0)), r[0], .0045, seg=6)
    for cx, cy in ((112, 1096), (275, 1126), (520, 1150)):
        g = f(cx, cy, .150); add_cyl(hb, B(-.120, g[1], g[2]), B(-.150, g[1], g[2]), .0105, seg=24); add_cyl(pr, B(-.149, g[1], g[2]), B(-.156, g[1], g[2]), .0068, seg=6)
    for cx, cy in ((390, 668), (595, 682)): g = f(cx, cy, .130); add_cyl(pr, B(-.126, g[1], g[2]), B(-.140, g[1], g[2]), .0068, seg=6)
    new_obj('CVT_Baut_Dudukan', hb, 'Exhaust_Bore', sharp_angle=40); new_obj('CVT_Baut', pr, 'Chrome', sharp_angle=30)
    return f(880, 408, .172)
