"""Kokpit: kowl setang, speedometer segi enam, saklar, gagang, tuas, spion, kunci pintar, dek dalam."""
import json, math
import bmesh, bpy, numpy as np
from mathutils import Vector
from .panel import AKAR, campur, geser, panel, kulit
from . import common
from .common import B, new_obj, add_tube, add_cyl, add_box, ellipse_2d, rounded_rect_2d, catmull, s_steer_axis
from .bodi_belakang import loft
from .lampu_depan import _kotak
from .meter import bangun_meter
from .saklar import bangun_saklar, dudukan_spion
W, K, G = 'Paint_MatteWhite', 'Plastic_MatteBlack', 'Piano_Black'
IK = json.loads((AKAR/'textures'/'ikon.json').read_text()); DK = json.loads((AKAR/'textures'/'decals.json').read_text())

class Rangka:
    """Sistem sumbu lokal: u kanan, v atas, n menghadap pengendara."""
    def __init__(s, O, N, kanan=(1, 0, 0)):
        s.O = Vector(O); s.N = Vector(N).normalized(); k = Vector(kanan); s.U = (k-s.N*k.dot(s.N)).normalized(); z = Vector((0, 0, 1)); s.V = (z-s.N*z.dot(s.N)-s.U*z.dot(s.U)).normalized()
    def __call__(s, u, v, n=0): return tuple(s.O+s.U*u+s.V*v+s.N*n)

def stir(nama, bm, mat, **k):
    for v in bm.verts: v.co = common.STEER_INV@v.co
    return new_obj(nama, bm, mat, parent=common.STATE['STEER_EMPTY'], **k)
def kk(): return dict(parent=common.STATE['STEER_EMPTY'], to_local=common.STEER_INV)
def muka(bm, pts, uvs):
    uv = bm.loops.layers.uv.verify(); vs = [bm.verts.new(B(*p)) for p in pts]; f = bm.faces.new(vs)
    for l, t in zip(f.loops, uvs): l[uv].uv = t
    return f
def tempel(bm, R, u, v, w, h, n, kotak):
    a, b, c, d = kotak; muka(bm, [R(u-w/2, v-h/2, n), R(u+w/2, v-h/2, n), R(u+w/2, v+h/2, n), R(u-w/2, v+h/2, n)], [(a, b), (c, b), (c, d), (a, d)])
def rr(w, h, r, k=5):
    P = []
    for cx, cy, a0 in ((w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180), (w/2-r, -h/2+r, 270)):
        for i in range(k+1): a = math.radians(a0+90*i/k); P.append((cx+math.cos(a)*r, cy+math.sin(a)*r))
    return P
def balok(bm, R, u, v, w, h, r, n0, n1, ch=.0012, k=5, dv=0):
    """Balok sudut membulat dengan talang di muka depan."""
    L = [[bm.verts.new(B(*R(u+x, v+y, n))) for x, y in rr(a, b, max(r-c, .0004), k)] for a, b, n, c in ((w, h, n0, 0), (w, h, n1-ch, 0), (w-2*ch, h-2*ch, n1, ch))]; m = len(L[0])
    for a, b in zip(L, L[1:]):
        for i in range(m): bm.faces.new((a[i], a[(i+1)%m], b[(i+1)%m], b[i]))
    bm.faces.new(L[-1]); bm.faces.new(L[0][::-1])

def bangun_setang():
    M = Rangka((0, .385, 1.0436), (0, .785, .620))
    v0, v1 = (0, .328, 1.0875), (.050, .333, 1.0850); q = dict(v0=v0, v1=v1, v2=(.099, .332, 1.069), h0=(0, .288, 1.050), f1=(.046, .272, 1.032), nt=(.100, .270, 1.028), t0=(0, .206, .970), t1=(.015, .210, .967), tip=(.036, .219, .963),
         ou=(.144, .362, 1.047), s0=M(.0785, .0572, -.0190), h2=M(.097, .031, -.004), ou2=M(.142, .023, -.006), hk1=(.133, .327, 1.024), hk2=(.112, .306, 1.004), bw=(.080, .262, .982))
    kulit(q, {'Kowl_Setang_Visor': (G, [('v0','v1','f1','h0'),('h0','f1','t1','t0'),('v1','v2','nt','f1'),('f1','nt','tip','t1')]),
              'Kowl_Setang_Putih': (W, [('v2','ou','hk1','nt'),('nt','hk1','hk2'),('nt','hk2','bw','tip'),('v2','h2','ou2','ou'),('s0','h2','v2')])},
          {('v1','f1'):.7,('f1','t1'):.7,('v2','ou'):.7,('h0','f1'):.25}, tajam=('nt','v2','hk2','h2','s0','ou2'), celah=.0008, **kk())
    # rumah meter, tiang lambang, lengan hitam (parts/meter.py), lalu tudung atas, samping, bawah
    d = bangun_meter(M, stir, kk)
    d.update(hk1=geser(q['hk1'], -.0035, .003, -.001), hk2=geser(q['hk2'], -.0035, .003, -.001), ou=geser(q['ou'], -.003, .002, -.003), v0=geser(v0, 0, .002, -.001), v1=geser(v1, 0, .002, -.001), m1=M(.0930, .0318, -.0045), s0=q['s0'], mD=M(.0790, .0420, -.0040), mT=M(.0522, .0600, .0010), mT0=M(0, .0616, .0020))
    kulit(d, {'Kowl_Setang_Samping': (K, [('ou','ou2','w2','sw1'),('ou','sw1','hk1'),('hk1','sw1','sm','fs'),('hk1','fs','sw2','hk2')])}, {('sw1','sm'):.6,('sm','fs'):.6}, keluar=(1, -.2, 0), celah=.0006, tebal=.0024, **kk())
    panel('Speedo_Tudung', {k: d[k] for k in ('v0','v1','s0','h2','m1','mD','mT','mT0')}, [('v0','v1','mT','mT0'),('v1','s0','mD','mT'),('s0','h2','m1','mD')], {('v1','mT'):.5}, 'Satin_Hitam', simetris=True, keluar=(0, -.4, 1), celah=0, **kk())
    e = dict(f0=(0, .222, .956), f1=(.040, .228, .957), f2=q['bw'], f3=d['hk2'], **{k: (d[k][0], d[k][1]-.0032, d[k][2]+.0016) for k in ('g1', 'g2', 'g3', 'g4', 'g5')},      # masuk sedikit supaya tidak nyembul di tepi sayap
             b1=d['b1'], t1=d['t1'], t0=d['t0'], c0=(0, .330, .934), c1=(.070, .335, .938))
    panel('Kowl_Setang_Bawah', e, [('f0','f1','c1','c0'),('f1','f2','f3','c1'),('f3','g1','g2','g3'),('c1','f3','g3','g4'),('c1','g4','g5','b1'),('c0','c1','t1','t0'),('c1','b1','t1')], {}, K, simetris=True, keluar=(0, 0, -1), celah=0, uv=9, **kk())
    # pelat lambang sayap di batang bawah
    N = Rangka(M(0, -.0472, .0119), Vector(M(0, -.092, 1))-Vector(M(0, 0, 0))); bm = bmesh.new(); balok(bm, N, 0, 0, .0252, .0220, .0014, -.004, .0010, ch=.0004); stir('Lambang_Lekuk', bm, 'Satin_Hitam', sharp_angle=30)
    bm = bmesh.new(); balok(bm, N, 0, 0, .0226, .0194, .0010, -.002, .0019, ch=.0004); stir('Lambang_Pelat', bm, 'Lambang_Abu', sharp_angle=30)
    bm = bmesh.new(); a_, b_ = rr(.0214, .0182, .0008), rr(.0208, .0176, .0006); A, D = ([bm.verts.new(B(*N(x, y, .00195))) for x, y in c] for c in (a_, b_))
    for i in range(len(A)): bm.faces.new((A[i], A[(i+1) % len(A)], D[(i+1) % len(A)], D[i]))
    stir('Lambang_Garis', bm, 'Cat_Putih', sharp_angle=180, weighted=False)
    bm = bmesh.new(); tempel(bm, N, 0, 0, .0190, .0190/1.243, .0020, DK['honda_wing_white'][:4]); stir('Lambang_Sayap', bm, 'Decals', sharp_angle=180, weighted=False)
    # leher setang
    r = []
    for z, a, b in ((.950, .062, .058), (.930, .056, .052), (.895, .050, .047), (.855, .046, .044)): r.append([(math.cos(t)*a, s_steer_axis(z)+math.sin(t)*b, z) for t in np.linspace(0, math.tau, 36, endpoint=False)])
    loft('Leher_Setang', r, K, sudut=40, uv=9, **kk())
    gagang(M)

def pangkal_tuas(hs, tb, ch, bz, sx, g0, g1, gB):
    """Silinder master: klem dua baut, garpu engsel, baut engsel, sakelar lampu rem, banjo."""
    from .alat import pelat, bulat, baut, putar, rangka3, karet, lingkar, klem
    D = (g1-g0).normalized(); up = Vector((0, 0, 1)); up = (up-D*up.dot(D)).normalized(); fw = up.cross(D)*(1 if up.cross(D).y > 0 else -1); X = rangka3(B(sx*.182, .316, 1.006)+gB, D, fw, up)
    pelat(hs, X, bulat([(-.026, -.018), (.013, -.018), (.017, .000), (.010, .013), (-.010, .017), (-.026, .010)], .005, 5), (), -.0115, .0115, .0022)
    putar(hs, X(-.036, .006, -.001), D, [(0, .0085), (.002, .0100), (.030, .0100), (.032, .0085)], 24)
    for z0, z1 in ((.0088, .0128), (-.0128, -.0088)): pelat(hs, X, bulat([(-.010, -.002), (.014, -.004), (.019, .014), (.011, .026), (-.003, .026), (-.010, .016)], .005, 5), (), z0, z1, .0008)
    pv = X(.004, .016, 0); putar(tb, pv+up*.0120, up, [(0, .0088), (.0100, .0088), (.0110, .0084), (.0114, .0078)], 40); putar(ch, pv+up*.0233, up, [(0, .0077), (.0004, .0077), (.0006, .0075)], 40); baut(bz, pv-up*.0128, -up, .0054, .0050, 'hex')
    for z in (.0062, -.0062): baut(bz, X(-.014, -.0175, z), -fw, .0034, .0032, 'L')
    putar(ch, X(.0150, -.003, 0), D*.4+fw, [(0, .0036), (.016, .0036), (.018, .0028)], 16)                      # piston pendorong
    pelat(tb, rangka3(X(-.014, .012, -.0120), D, fw, -up), bulat([(-.009, -.006), (.009, -.006), (.009, .006), (-.009, .006)], .0015, 3), (), 0, .0085, .0008); baut(bz, X(-.014, .012, -.0205), -up, .0022, .0018, 'plus', ring=False)
    q = X(-.038, .006, -.001); putar(bz, q, -D, [(0, .0070), (.0048, .0070)], 24); baut(bz, q-D*.0050, -D, .0056, .0042, 'hex'); return pv+up*.004

def gagang(M):
    BK = {k: bmesh.new() for k in ('rumah', 'kilap', 'klakson', 'celah', 'ikon', 'gelap', 'grip', 'setang', 'bandul', 'kabel', 'sein')}; hs = bmesh.new(); tb = bmesh.new(); ch = bmesh.new(); lv = bmesh.new(); kb = bmesh.new(); bz = bmesh.new()
    for sx in (1, -1):
        g0, g1 = Vector((sx*.150, .345, 1.012)), Vector((sx*.335, .398, .977)); D = (g1-g0).normalized()
        S0 = Rangka(g0, (0, .80, .60), kanan=D*sx); gs = Vector(S0(0, -.006, 0))-g0; g0 = g0+gs; g1 = g1+gs      # poros 6 mm lebih rendah, dari foto pabrik
        S = Rangka(g0, (0, .80, .60), kanan=D*sx); bangun_saklar(S, sx, BK, IK); gB = B(*gs)-B(0, 0, 0)
        # tabung minyak rem + tuas
        Q = Rangka((sx*.139, .318, 1.030), (0, -.25, .97), kanan=D*sx); balok(hs, Q, 0, 0, .054, .036, .006, -.020, .006, ch=.0016); balok(hs, Q, 0, 0, .0565, .0385, .006, .0062, .0110, ch=.0016)
        for u in (-.018, .018): add_cyl(ch, B(*Q(u, 0, .0105)), B(*Q(u, 0, .0128)), .0036, seg=20)
        tiang = pangkal_tuas(hs, tb, ch, bz, sx, B(*g0), B(*g1), gB)
        add_tube(lv, catmull([B(sx*a, b, c)+gB for a, b, c in ((.184, .300, 1.005), (.206, .287, .999), (.246, .281, .984), (.290, .291, .964), (.318, .304, .951), (.330, .311, .945))], 7), rounded_rect_2d(.0150, .0082, .0030, 3), up_hint=Vector((0, 0, 1)), scale_list=list(np.interp(np.linspace(0, 1, 36), [0, .2, .6, .95, 1], [1.05, 1.0, .82, .66, .70])))
        bmesh.ops.create_uvsphere(lv, u_segments=20, v_segments=12, radius=.0078, matrix=common.Matrix.Translation(B(sx*.332, .312, .944)+gB))
        # kabel
        for c, w in (([(.142, .300, 1.010), (.150, .262, .985), (.128, .250, .950), (.086, .275, .925), (.052, .318, .895)], .0040), )+((([(.176, .345, .985), (.164, .338, .975), (.140, .330, .955), (.100, .326, .932), (.056, .340, .905)], .0034), ([(.176, .352, .990), (.160, .346, .980), (.136, .336, .960), (.096, .332, .938), (.050, .350, .905)], .0030)) if sx < 0 else ()):
            add_tube(kb, catmull([B(sx*x, s, z) for x, s, z in c], 8), ellipse_2d(w, w, 12))
        spion(sx, S, BK, tiang)
    for n, bm, m, a in (('Master_Rem', hs, 'Satin_Hitam', 36), ('Master_Rem_Hitam', tb, 'Hitam_Kilap', 34), ('Master_Rem_Baja', ch, 'Dark_Steel', 34), ('Tuas_Rem', lv, 'Satin_Hitam', 45), ('Kabel_Setang', kb, 'Rubber_Grip', 60), ('Tuas_Baut', bz, 'Baut_Seng', 28),
                        ('Saklar_Rumah', BK['rumah'], 'Saklar_Doff', 38), ('Saklar_Tombol', BK['kilap'], 'Hitam_Kilap', 40), ('Saklar_Klakson', BK['klakson'], 'Klakson_Abu', 50), ('Saklar_Celah', BK['celah'], 'Celah', 40),
                        ('Gagang_Karet', BK['grip'], 'Karet_Grip', 60), ('Gagang_Bandul', BK['bandul'], 'Satin_Hitam', 34), ('Setang_Pipa', BK['setang'], 'Hitam_Kilap', 40), ('Saklar_Sein', BK['sein'], 'Satin_Hitam', 34), ('Kabel_Gas', BK['kabel'], 'Rubber_Grip', 40)): stir(n, bm, m, sharp_angle=a)
    stir('Saklar_Ikon', BK['ikon'], 'Ikon', sharp_angle=180, weighted=False); stir('Saklar_Ikon_Klakson', BK['gelap'], 'Ikon_Gelap', sharp_angle=180, weighted=False)

def spion(sx, S, BK, tiang):
    bm = bmesh.new(); a, b = Vector((sx*.164, .327, 1.022)), Vector((sx*.172, .355, 1.088)); ab = B(*b)-B(*a); dudukan_spion(S, sx, B(*a.lerp(b, .06)), ab, tiang, BK['kilap'], None); st = [(.205, .0104), (.206, .0128), (.216, .0133), (.27, .0132), (.60, .0118), (.84, .0098), (.90, .0088), (.965, .0066), (1., .0062)]; add_tube(bm, [B(*a.lerp(b, f)) for f, _ in st], ellipse_2d(1, 1, 24), scale_list=[r for _, r in st]); stir(f'Spion_Karet_{"R" if sx > 0 else "L"}', bm, 'Rubber_Grip', sharp_angle=30)
    bm = bmesh.new(); add_tube(bm, catmull([B(sx*.172, .355, 1.078), B(sx*.174, .358, 1.098), B(sx*.186, .363, 1.116), B(sx*.212, .371, 1.134), B(sx*.246, .379, 1.153)], 8), ellipse_2d(.0054, .0054, 16))
    stir(f'Spion_Batang_{"R" if sx > 0 else "L"}', bm, 'Satin_Hitam', sharp_angle=40)
    R = Rangka((sx*.246, .3795, 1.152), (-sx*.17, .97, .10)); P = [(-.008, -.004), (.018, -.015), (.095, -.016), (.140, .012), (.150, .040), (.128, .066), (.070, .074), (.018, .044), (-.006, .016)]
    P = [(sx*x*1.08, y*1.08) for x, y in P]; o = []; n = len(P)
    for i in range(n):
        p, q, r = (Vector(P[(i+j)%n]) for j in (0, -1, 1)); f = min(.0065, (q-p).length*.35, (r-p).length*.35); da, db = (q-p).normalized()*f, (r-p).normalized()*f
        for t in np.linspace(0, 1, 5): o.append((p+da)*(1-t)**2+p*2*t*(1-t)+(p+db)*t*t)
    c = Vector((sx*.074, .030)); sk = lambda f: [c+(p-c)*f for p in o]
    loft(f'Spion_Rumah_{"R" if sx > 0 else "L"}', [[R(p.x, p.y, h) for p in sk(f)] for f, h in ((.925, .0035), (.945, .0062), (.985, .0062), (1., .0040), (1., -.0040), (.965, -.0120), (.86, -.0200), (.66, -.0262), (.38, -.0296), (.12, -.0305))], 'Satin_Hitam', sudut=42, **kk())
    bm = bmesh.new(); bm.faces.new([bm.verts.new(B(*R(p.x, p.y, .0038))) for p in (sk(.935) if sx > 0 else sk(.935)[::-1])]); stir(f'Spion_Kaca_{"R" if sx > 0 else "L"}', bm, 'Mirror_Glass', sharp_angle=180, weighted=False)

def bangun_dek_dalam(P):
    zz = [(.885, .888, .900, .912), .850, .800, .752, .668, .600, .560, .395, .268]; X = [0, .052, .112, .196]
    S = [(.418,.405,.365,.338),(.436,.430,.408,.345),(.444,.440,.425,.365),(.447,.444,.427,.372),(.445,.442,.430,.385),(.436,.433,.420,.368),(.430,.427,.412,.362),(.398,.395,.380,.330),(.352,.350,.345,.320)]
    ed = [geser(P['uw_t'], -.004, .002, -.003), (.2225, .275, .852), (.2190, .249, .7975), geser(P['sy_telinga'], -.004, .001, -.004), geser(P['sy_blk_tgh'], -.004, .002, 0), geser(P['sy_blk_bwh'], -.004, .004, -.012), geser(P['pl_blk'], -.003, .002, -.004), geser(P['uc_ats_blk'], -.003, .002, 0), geser(P['uc_siku'], -.003, .004, 0)]
    t = {}
    for r in range(9):
        for c in range(-4, 5):
            a = abs(c); g = 1 if c >= 0 else -1
            if a == 4: e = ed[r]; t[f'{r},{c}'] = (g*e[0], e[1], e[2])
            else: z = zz[r][a] if r == 0 else zz[r]; t[f'{r},{c}'] = (g*X[a], S[r][a], z)
    qd = lambda r, c: (f'{r},{c}', f'{r},{c+1}', f'{r+1},{c+1}', f'{r+1},{c}'); pt, ht, lk, kn = [], [], [], []
    for r in range(8):
        for c in range(-4, 4):
            if r in (2, 3) and c == 2: kn.append(qd(r, c))
            elif r in (2, 3) and c == -3: lk.append(qd(r, c))
            elif r < 5: pt.append(qd(r, c))
            else: ht.append(qd(r, c))
    cr = {}
    for r in range(8): cr[(f'{r},3', f'{r+1},3')] = .25; cr[(f'{r},-3', f'{r+1},-3')] = .25
    for c in range(-4, 4): cr[(f'5,{c}', f'5,{c+1}')] = .3
    for g in (1, -1):
        for a, b in ((f'2,{2*g}', f'3,{2*g}'), (f'3,{2*g}', f'4,{2*g}'), (f'2,{3*g}', f'3,{3*g}'), (f'3,{3*g}', f'4,{3*g}')): cr[(a, b)] = 1.
    tj = [f'{r},{c}' for r in (2, 4) for c in (2, 3, -2, -3)]
    kulit(t, {'Dek_Dalam_Putih': (W, pt), 'Dek_Dalam_Hitam': (K, ht), 'Laci_Kiri': (W, lk), 'lubang': (None, kn)}, cr, simetris=False, keluar=(0, -1, .1), tajam=tj, celah=.0010, tebal=.0030)
    # kantong kanan terbuka: kotak dalam + bibir + lubang laci kiri (belakang tutup)
    q = [t['2,2'], t['2,3'], t['4,3'], t['4,2']]; bm = bmesh.new(); _kotak(bm, q, np.array([0, -1, 0.]), .062, .86); new_obj('Kantong_Kanan', bm, K, sharp_angle=30)
    bm = bmesh.new(); c_ = [geser(p, 0, .002, 0) for p in q]; bw = [c_[3], c_[2]]; add_tube(bm, [B(*c_[0]), B(*c_[1]), B(*c_[2]), B(*c_[3])], rounded_rect_2d(.006, .006, .002, 2), closed=True)
    a, b = campur(c_[3], c_[0], .46), campur(c_[2], c_[1], .46); lo, hi = np.array(c_[3]), np.array(c_[2]); f = [lo, hi, np.array(b), np.array(a)]
    vs = [bm.verts.new(B(*(p+np.array([0, .002, 0])))) for p in f]+[bm.verts.new(B(*(p-np.array([0, .003, 0])))) for p in f]
    for i in ((0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)): bm.faces.new([vs[k] for k in i])
    new_obj('Kantong_Bibir', bm, K, sharp_angle=35)
    # pengait laci kiri + tutup USB
    L = Rangka(campur(campur(t['2,-3'], t['2,-2'], .5), campur(t['4,-3'], t['4,-2'], .5), .10), (0, .97, .05)); bm = bmesh.new(); balok(bm, L, 0, -.004, .034, .013, .004, -.004, .0065, ch=.002); new_obj('Laci_Pengait', bm, 'Satin_Hitam', sharp_angle=34)
    # ---- kunci pintar
    A = Rangka((.082, .4215, .8450), (.16, .97, .10)); hk = bmesh.new(); balok(hk, A, 0, 0, .070, .070, .013, -.022, .0090, ch=.0030, k=7); balok(hk, A, .0475, 0, .0225, .056, .008, -.022, .0070, ch=.0022); new_obj('Kunci_Rumah', hk, 'Satin_Hitam', sharp_angle=34)
    bm = bmesh.new(); P2 = rr(.0625, .0625, .0095, 7); muka(bm, [A(x, y, .00925) for x, y in P2], [(.5+x/.066, .5+y/.066) for x, y in P2]); new_obj('Kunci_Muka', bm, 'Kunci_Muka', sharp_angle=180, weighted=False)
    lk_ = lambda r, n, k=48: [A(math.cos(a)*r, math.sin(a)*r, n) for a in np.linspace(0, math.tau, k, endpoint=False)]
    loft('Kunci_Cincin', [lk_(.0242, .0090), lk_(.0242, .0108), lk_(.0234, .0116), lk_(.0224, .0112), lk_(.0216, .0098)], 'Dark_Chrome_Bezel', sudut=30)
    kb = bmesh.new(); new = [lk_(.0212, .0095), lk_(.0212, .0118), lk_(.0204, .0128)]; loft('Kunci_Kenop', new, 'Satin_Hitam', sudut=30)
    balok(kb, A, 0, 0, .0105, .0395, .0046, .0122, .0262, ch=.0030, k=6); new_obj('Kunci_Sirip', kb, 'Satin_Hitam', sharp_angle=36)
    bm = bmesh.new(); balok(bm, A, 0, -.0145, .0016, .0080, .0006, .0260, .0264, ch=.0001); new_obj('Kunci_Tanda', bm, 'Cat_Putih', sharp_angle=40)
    bm = bmesh.new(); balok(bm, A, .0475, 0, .0150, .0440, .0040, .005, .0096, ch=.0016); new_obj('Kunci_Tombol_Jok', bm, G, sharp_angle=36)
    bm = bmesh.new(); tempel(bm, A, .0475, 0, .0136, .0136, .0099, IK['seat'])
    R2 = Rangka(geser(campur(campur(a, lo, .5), campur(b, hi, .5), .5), 0, .0085, 0), (0, 1, 0)); tempel(bm, R2, 0, -.010, .030, .030, .001, IK['max']); new_obj('Dek_Ikon', bm, 'Ikon', sharp_angle=180, weighted=False)
    # gantungan barang
    bm = bmesh.new(); H_ = Rangka((0, .4470, .716), (0, 1, 0)); balok(bm, H_, 0, 0, .034, .046, .007, -.006, .0050, ch=.002); new_obj('Gantungan_Dasar', bm, 'Satin_Hitam', sharp_angle=34)
    bm = bmesh.new(); add_tube(bm, catmull([B(0, .450, .728), B(0, .468, .722), B(0, .478, .706), B(0, .474, .690), B(0, .464, .688), B(0, .460, .696)], 6), rounded_rect_2d(.012, .0060, .0022, 3), up_hint=Vector((1, 0, 0))); new_obj('Gantungan_Kait', bm, 'Chrome', sharp_angle=45)
    bm = bmesh.new(); add_box(bm, B(0, .345, .862), (.150, .100, .006), (0, 0, 0)); new_obj('Tutup_Leher_Dasar', bm, K, sharp_angle=30)
    # penutup leher (antara kaca tengah dan dek dalam)
    n = dict(k0=geser(P['kaca_atas_t'], 0, .004, -.004), k1=geser(P['kaca_atas_l'], 0, .004, -.004), k2=geser(P['uw_dalam'], 0, .004, -.003), k3=geser(P['uw_atas'], -.004, .002, -.004), n0=(0, .300, .902), n1=(.050, .318, .898), n2=(.112, .345, .900), d1=geser(t['0,1'], 0, -.006, -.007), d2=geser(t['0,2'], 0, -.006, -.007), d3=geser(t['0,3'], -.002, -.006, -.007), d4=geser(t['0,4'], -.005, -.004, -.007), d0=t['0,0'], s1=(.062, .364, .892))
    panel('Tutup_Leher', n, [('k0','k1','n1','n0'),('k1','k2','n2','n1'),('k2','k3','d3','n2'),('k3','d4','d3'),('n2','d3','d2'),('n1','n2','d2','s1'),('s1','d2','d1')], {}, K, simetris=True, keluar=(0, 0, 1), celah=0, uv=9)
