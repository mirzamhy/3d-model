"""Lampu utama (rumah hitam V + LED multi-reflektor + strip DRL) dan pod sein/lampu senja."""
import bmesh, bpy, numpy as np
from mathutils import Vector
from .panel import tri, campur, geser, kulit, sinar, panel
from .common import new_obj, B, add_tube, ellipse_2d, add_cyl, catmull
G, K = 'Piano_Black', 'Plastic_MatteBlack'

def _bil(q, u, v):
    a, b, c, d = (np.array(x, float) for x in q); return (a*(1-u)+b*u)*(1-v)+(d*(1-u)+c*u)*v
def _arah(q):
    a, b, c, d = (np.array(x, float) for x in q); n = np.cross(b-a+c-d, d-a+c-b); n /= np.linalg.norm(n); return n
def _kotak(bm, q, ke, dalam, tirus=.86, nu=1):
    """Dinding + dasar cekung di belakang jendela segi empat q (arah 'ke')."""
    n = _arah(q); n = n if np.dot(n, ke) > 0 else -n; t = np.mean(q, axis=0)
    dp = [np.array(p, float) for p in q]; bl = [t+(p-t)*tirus+n*dalam for p in dp]
    A = [bm.verts.new(B(*p)) for p in dp]; C = [bm.verts.new(B(*p)) for p in bl]
    for i in range(4): bm.faces.new((A[i], A[(i+1)%4], C[(i+1)%4], C[i]))
    bm.faces.new(C); return n, bl
def _mangkuk(bm, q, n, dalam, nu, nv, alur=.0012):
    """Reflektor banyak bidang: tiap ubin datar sendiri, jadi pantulannya pecah seperti reflektor asli."""
    for i in range(nu):
        for j in range(nv):
            pts = []
            for a, b in ((0,0),(1,0),(1,1),(0,1)):
                u, v = (i+a)/nu, (j+b)/nv; r = ((2*u-1)**2*.9+(2*v-1)**2*.8)
                pts.append(_bil(q, u, v)+n*(dalam*(1-min(r, 1.25)/1.25*.86)+alur*((i+j)%2)))
            bm.faces.new([bm.verts.new(B(*p)) for p in pts])
def _cermin(bm):
    g = bmesh.ops.duplicate(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:]); vs = [x for x in g['geom'] if isinstance(x, bmesh.types.BMVert)]; fs = [x for x in g['geom'] if isinstance(x, bmesh.types.BMFace)]
    for v in vs: v.co.x *= -1
    bmesh.ops.reverse_faces(bm, faces=fs)

def bangun_lampu(P):
    # ---------- rumah V hitam kilap
    q = dict(t0=geser(P['paruh'], 0, .004, .002), t1=geser(P['alis2'], 0, .003, -.004), t2=geser(P['alis1'], 0, .003, -.004), t3=geser(P['lampu_atas'], -.002, .003, -.003), t4=geser(P['lampu_luar'], -.002, .003, 0),
             a0=(0, -.099, .656), a1=tri(C=(143, 818), x=.050), a2=tri(C=(262, 806), x=.118), b0=(0, -.090, .636), b1=tri(C=(152, 850), x=.052), b2=tri(C=(250, 870), x=.112),
             c0=P['dagu'], c1=tri(C=(120, 873), x=.030), c2=tri(C=(200, 897), x=.092), c3=geser(P['sy_lampu_bwh'], -.003, .003, .002))
    q['b3'] = campur(q['t4'], q['c3'], .60, (-.001, .001, .001)); q['c1'] = geser(q['c1'], 0, 0, .001)
    kulit(q, {'Lampu_Rumah': (G, [('t0','t1','a1','a0'),('t1','t2','a2','a1'),('t2','t3','t4','a2'),('a0','a1','b1','b0'),('b0','b1','c1','c0'),('b1','b2','c2','c1'),('b2','b3','c3','c2')]),
              'jendela': (None, [('a1','a2','b2','b1'),('a2','t4','b3','b2')])}, {('t0','a0'):.5,('b0','c0'):.3}, celah=.0006, tebal=.004, keluar=(0, 1, 0), tajam=('a1','b1','t4','b3'))
    # lensa bening (1 mm di dalam rumah)
    lz = {k: geser(q[k], -.0006, .0012, 0) for k in ('a1','a2','b2','b1','t4','b3')}
    panel('Lampu_Lensa', lz, [('a1','a2','b2','b1'),('a2','t4','b3','b2')], {}, 'Clear_Lens', celah=-.0015, tebal=.0018, bevel=0, tajam=('a1','b1','t4','b3'), keluar=(.4, 1, 0))
    # isi: kotak gelap, dua reflektor banyak bidang, LED, sirip pembagi
    kd = bmesh.new(); rf = bmesh.new(); ld = bmesh.new(); sr = bmesh.new()
    ke = np.array([-.25, 1, 0.]); W1 = [q['a1'], q['a2'], q['b2'], q['b1']]; W2 = [q['a2'], q['t4'], q['b3'], q['b2']]
    W1 = [geser(p, 0, .004, 0) for p in W1]; W2 = [geser(p, -.002, .004, 0) for p in W2]
    _kotak(kd, W1, ke, .052, .92); _kotak(kd, W2, ke, .034, .80)
    for u0, u1, v0, v1 in ((.03, .47, .06, .94), (.53, .985, .06, .94)):
        w = [_bil(W1, u0, v0), _bil(W1, u1, v0), _bil(W1, u1, v1), _bil(W1, u0, v1)]; n = _arah(w); n = n if np.dot(n, ke) > 0 else -n
        _mangkuk(rf, w, n, .042, 9, 7); m = np.mean(w, axis=0); add_cyl(ld, B(*(m+n*.0332)), B(*(m+n*.0352)), .0062, seg=20)
        add_cyl(sr, B(*(m+n*.0350)), B(*(m+n*.0420)), .0085, seg=24)
    # sirip pembagi & bibir bawah
    for u in (.0, .50, 1.):
        a, b = _bil(W1, u, .03), _bil(W1, u, .97); add_tube(sr, [B(*(a+ke*.010)), B(*(b+ke*.010))], [(-.0016,-.010),(.0016,-.010),(.0016,.010),(-.0016,.010)])
    for i in range(5):     # rusuk hias di sisi luar yang gelap
        u = .12+i*.17; a, b = _bil(W2, u, .10), _bil(W2, u, .90); add_tube(sr, [B(*(a+ke*.014)), B(*(b+ke*.014))], ellipse_2d(.0011, .0011, 6))
    for bm in (kd, rf, ld, sr): _cermin(bm)
    new_obj('Lampu_Kotak', kd, 'Exhaust_Bore', sharp_angle=20); new_obj('Lampu_Reflektor', rf, 'Reflektor_Nyala', sharp_angle=1.0, weighted=False)
    new_obj('Lampu_LED', ld, 'LED_Mata', sharp_angle=30); new_obj('Lampu_Sirip', sr, 'Dark_Chrome_Bezel', sharp_angle=30)
    # ---------- strip DRL di alis (dibaca dari foto C, ditempel ke rumah)
    R = ['Lampu_Rumah']; f = lambda u, w: sinar('C', u, w, R, .0012)
    d = dict(a=f(150, 804), b=f(200, 797), c=f(250, 791), e=f(292, 778), f=f(290, 784), g=f(252, 803), h=f(202, 806), i=f(152, 808))
    panel('Lampu_DRL', d, [('a','b','h','i'),('b','c','g','h'),('c','e','f','g')], {}, 'LED_DRL', celah=0, tebal=-.0022, bevel=.0006, keluar=(0, 1, 0))

def bangun_pod(P):
    """Pod segitiga di atas: lampu senja (strip) + sein, di bawah lensa bening."""
    q0 = [P['b3'], P['drl_ats_luar'], P['drl_bwh_luar'], P['drl_ujung']]; q = [geser(p, 0, .001, -.001) for p in q0]
    ke = np.array([-.35, 1, -.55]); kd = bmesh.new(); kr = bmesh.new(); st = bmesh.new(); am = bmesh.new(); bz = bmesh.new()
    n, dasar = _kotak(kd, q, ke, .026, .90)
    # lantai kristal: piramida kecil berkilau
    nu, nv = 7, 16; D = lambda u, v, t: _bil(q, .10+.86*u, .05+.90*v)+n*t
    for i in range(2, nu):
        for j in range(nv):
            c = [D((i+a)/nu, (j+b)/nv, .020) for a, b in ((0,0),(1,0),(1,1),(0,1))]; t = D((i+.5)/nu, (j+.5)/nv, .0145); vs = [kr.verts.new(B(*p)) for p in c]; vt = kr.verts.new(B(*t))
            for k in range(4): kr.faces.new((vs[k], vs[(k+1)%4], vt))
    # dua strip pemandu cahaya sepanjang tepi dalam
    for u, r in ((.085, .0030), (.215, .0021)):
        add_tube(st, [B(*(_bil(q, u, v)+n*.009)) for v in np.linspace(.04, .95, 14)], ellipse_2d(r, r, 10))
    add_tube(bz, [B(*(_bil(q, .150, v)+n*.013)) for v in np.linspace(.03, .96, 8)], [(-.0030,-.007),(.0030,-.007),(.0030,.007),(-.0030,.007)])
    m = _bil(q, .55, .30)+n*.015; add_cyl(am, B(*m), B(*(m+n*.010)), .0085, seg=20, r2=.0065)
    for bm in (kd, kr, st, am, bz): _cermin(bm)
    new_obj('Pod_Kotak', kd, 'Dark_Chrome_Bezel', sharp_angle=20); new_obj('Pod_Kristal', kr, 'Chrome_Reflector', sharp_angle=1., weighted=False)
    new_obj('Pod_Senja', st, 'LED_DRL', sharp_angle=40); new_obj('Pod_Sein', am, 'Turn_Amber_Off', sharp_angle=40); new_obj('Pod_Sekat', bz, G, sharp_angle=30)
    panel('Pod_Lensa', dict(zip('abcd', q)), [tuple('abcd')], {}, 'Clear_Lens', celah=.0002, tebal=.0016, bevel=0, keluar=(.3, .6, .6))
