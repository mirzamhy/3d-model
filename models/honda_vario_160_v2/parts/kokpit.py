"""Kokpit: kowl setang, speedometer segi enam, saklar, gagang, tuas, spion, kunci pintar, dek dalam."""
import json, math
import bmesh, bpy, numpy as np
from mathutils import Vector
from .panel import AKAR, campur, geser, panel, kulit
from . import common
from .common import B, new_obj, add_tube, add_cyl, add_box, ellipse_2d, rounded_rect_2d, catmull, s_steer_axis
from .bodi_belakang import loft
from .lampu_depan import _kotak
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
         ou=(.144, .362, 1.047), v2r=(.097, .360, 1.0735), ou2=(.130, .392, 1.052), hk1=(.133, .327, 1.024), hk2=(.112, .306, 1.004), bw=(.080, .262, .982))
    kulit(q, {'Kowl_Setang_Visor': (G, [('v0','v1','f1','h0'),('h0','f1','t1','t0'),('v1','v2','nt','f1'),('f1','nt','tip','t1')]),
              'Kowl_Setang_Putih': (W, [('v2','ou','hk1','nt'),('nt','hk1','hk2'),('nt','hk2','bw','tip'),('v2','v2r','ou2','ou')])},
          {('v1','f1'):.7,('f1','t1'):.7,('v2','ou'):.7,('h0','f1'):.25}, tajam=('nt','v2','hk2','v2r'), celah=.0008, **kk())
    # penutup hitam belakang, samping, bawah
    m1, m2, mT = M(.0935, .030, -.001), M(.0465, -.0585, -.001), M(.0625, .0545, -.001)
    d = dict(m1=m1, m2=m2, mc=M(0, -.0585, -.001), ou2=geser(q['ou2'], -.001, 0, -.001), ou=geser(q['ou'], -.003, .002, -.003), sw1=(.156, .372, 1.024), sw2=(.150, .388, .986), b1=(.078, .442, .950), t1=(.031, .456, .950), t0=(0, .460, .950), hk1=geser(q['hk1'], -.0035, .003, -.001), hk2=geser(q['hk2'], -.0035, .003, -.001), v2r=geser(q['v2r'], -.001, .001, -.001))
    d.update(v0=geser(v0, 0, .002, -.001), v1=geser(v1, 0, .002, -.001), mT=mT, mT0=M(0, .0545, -.001))
    kulit(d, {'Kowl_Setang_Putih_Blk': (W, [('v2r','ou2','m1'),('m1','ou2','sw1','sw2'),('m1','sw2','b1','m2'),('m2','b1','t1')]), 'Kowl_Setang_Batang': (K, [('mc','m2','t1','t0')]),
              'Kowl_Setang_Samping': (K, [('ou','ou2','sw1','hk1'),('hk1','sw1','sw2','hk2')])}, {('m2','t1'):.6,('sw1','sw2'):.6,('ou2','sw1'):.6}, keluar=(0, -1, .3), celah=.0006, tebal=.0024, **kk())
    panel('Speedo_Tudung', {k: d[k] for k in ('v0','v1','v2r','m1','mT','mT0')}, [('v0','v1','mT','mT0'),('v1','v2r','m1','mT')], {('v1','mT'):.5}, 'Satin_Hitam', simetris=True, keluar=(0, -.4, 1), celah=0, **kk())
    e = dict(f0=(0, .222, .956), f1=(.040, .228, .957), f2=q['bw'], f3=d['hk2'], sw2=d['sw2'], b1=d['b1'], t1=d['t1'], t0=d['t0'], c0=(0, .330, .934), c1=(.070, .335, .938))
    panel('Kowl_Setang_Bawah', e, [('f0','f1','c1','c0'),('f1','f2','f3','c1'),('c1','f3','sw2','b1'),('c0','c1','t1','t0'),('c1','b1','t1')], {}, K, simetris=True, keluar=(0, 0, -1), celah=0, uv=9, **kk())
    # ---- speedometer
    hx = [(.0625, .0545), (.0935, .030), (.0465, -.0585)]; hx = hx+[(-x, y) for x, y in reversed(hx)]
    def halusi(P, r):       # bulatkan sudut segi enam
        o = []; n = len(P)
        for i in range(n):
            p, a, b = (Vector(P[(i+j)%n]) for j in (0, -1, 1)); da, db = (a-p).normalized()*r, (b-p).normalized()*r
            for t in np.linspace(0, 1, 6): o.append(tuple((p+da)*(1-t)**2+p*2*t*(1-t)+(p+db)*t*t))
        return o
    luar = halusi(hx, .010); cc = Vector((0, -.002)); sk = lambda f: [tuple(cc+(Vector(p)-cc)*f) for p in luar]
    bm = bmesh.new(); L = [[bm.verts.new(B(*M(x, y, n))) for x, y in P] for P, n in ((luar, -.012), (luar, .0045), (sk(.985), .0062), (sk(.955), .0062), (sk(.930), .0035), (sk(.922), -.0040))]; m = len(luar)
    for a, b in zip(L, L[1:]):
        for i in range(m): bm.faces.new((a[i], a[(i+1)%m], b[(i+1)%m], b[i]))
    stir('Speedo_Bingkai', bm, 'Satin_Hitam', sharp_angle=32)
    uv = lambda p: (.5+p[0]/.200, .5+p[1]/.128); dlm = sk(.930)
    bm = bmesh.new(); muka(bm, [M(x, y, -.0032) for x, y in dlm], [uv(p) for p in dlm]); stir('Speedo_Muka', bm, 'Meter', sharp_angle=180, weighted=False)
    # bingkai LCD, tombol, lensa
    bm = bmesh.new(); o, i_ = rr(.1265, .0585, .0055), rr(.1185, .0505, .0025); A = [bm.verts.new(B(*M(x, y+.004, -.0031))) for x, y in o]; C = [bm.verts.new(B(*M(x*.985, (y)*.97+.004, -.0008))) for x, y in o]; D = [bm.verts.new(B(*M(x, y+.004, -.0030))) for x, y in i_]
    for a, b in ((A, C), (C, D)):
        for j in range(len(o)): bm.faces.new((a[j], a[(j+1)%len(o)], b[(j+1)%len(o)], b[j]))
    stir('Speedo_Bingkai_LCD', bm, G, sharp_angle=30)
    bm = bmesh.new()
    for sx in (1, -1): balok(bm, M, sx*.0405, -.0430, .0175, .0085, .0024, -.0035, .0068, ch=.0010)
    stir('Speedo_Tombol', bm, 'Rubber_Grip', sharp_angle=35)
    bm = bmesh.new(); muka(bm, [M(x, y, .0030) for x, y in sk(.932)], [(0, 0)]*len(luar)); stir('Speedo_Kaca', bm, 'Kaca_Meter', sharp_angle=180, weighted=False)
    # pelat lambang sayap di batang bawah
    N = Rangka((0, .4475, .9715), (0, .90, .44)); bm = bmesh.new(); balok(bm, N, 0, 0, .026, .022, .003, -.004, .0022, ch=.0008); stir('Lambang_Pelat', bm, G, sharp_angle=30)
    bm = bmesh.new(); tempel(bm, N, 0, 0, .0205, .0205/1.243, .0026, DK['honda_wing_white'][:4]); stir('Lambang_Sayap', bm, 'Decals', sharp_angle=180, weighted=False)
    # leher setang
    r = []
    for z, a, b in ((.950, .062, .058), (.930, .056, .052), (.895, .050, .047), (.855, .046, .044)): r.append([(math.cos(t)*a, s_steer_axis(z)+math.sin(t)*b, z) for t in np.linspace(0, math.tau, 36, endpoint=False)])
    loft('Leher_Setang', r, K, sudut=40, uv=9, **kk())
    gagang(M)

def gagang(M):
    ik = bmesh.new(); hs = bmesh.new(); tb = bmesh.new(); ab = bmesh.new(); gr = bmesh.new(); ch = bmesh.new(); lv = bmesh.new(); kb = bmesh.new()
    for sx in (1, -1):
        g0, g1 = Vector((sx*.150, .345, 1.012)), Vector((sx*.335, .398, .977)); D = (g1-g0).normalized()
        S = Rangka(g0, (0, .80, .60), kanan=D*sx); T = lambda t, v, n, S=S, sx=sx: S(sx*t, v, n)
        p = lambda t, S=S, sx=sx: B(*S(sx*t, 0, 0))
        # rumah saklar dua belah + garis belah
        add_tube(hs, [p(t) for t in (.004, .010, .016, .052, .058, .062)], rounded_rect_2d(.044, .040, .012, 4), scale_list=[.84, .97, 1, 1, .95, .80], up_hint=Vector((0, 0, 1)))
        add_tube(hs, [B(*S(sx*.034, .0225*math.sin(a), .0205*math.cos(a))) for a in np.linspace(0, math.tau, 40, endpoint=False)], ellipse_2d(.0012, .0012, 6), closed=True)
        # gagang karet beralur + bandul
        r = .0168; ts = [.064, .0655, .0685, .070]; rs = [.0225, .0235, .0235, .0180]
        for i in range(9): t = .074+i*.0122; ts += [t, t+.0008, t+.0086, t+.0094]; rs += [r-.0011, r, r, r-.0011]
        ts += [.1845, .1860, .1885]; rs += [r, r-.0002, r-.0020]
        add_tube(gr, [p(t) for t in ts], ellipse_2d(1, 1, 32), scale_list=rs)
        for i in range(8):       # bintil genggam
            for a in np.linspace(0, math.tau, 18, endpoint=False):
                t = .0785+i*.0122; c = Vector(S(sx*t, math.sin(a)*r, math.cos(a)*r)); o = (c-Vector(S(sx*t, 0, 0))).normalized(); add_box(gr, B(*(c-o*.0007)), (.0046, .0020, .0020), (0, 0, 0))
        add_tube(ch, [p(t) for t in (.1885, .1895, .2000, .2020)], ellipse_2d(1, 1, 32), scale_list=[.0142, .0150, .0150, .0128]); add_cyl(tb, p(.2018), p(.2028), .0060, seg=6)
        # saklar
        F = .0224
        if sx < 0:
            balok(tb, S, -.030, .0128, .0230, .0088, .0022, F-.004, F+.0055); balok(tb, S, -.030, .0010, .0270, .0085, .0030, F-.004, F+.0022); balok(ab, S, -.030, .0010, .0075, .0070, .0022, F+.001, F+.0085, ch=.0016); balok(ab, S, -.030, -.0125, .0240, .0118, .0045, F-.004, F+.0050, ch=.0016)
            tempel(ik, S, -.0250, .0128, .0068, .0068, F+.0058, IK['jauh']); tempel(ik, S, -.0355, .0128, .0068, .0068, F+.0058, IK['dekat']); tempel(ik, S, -.0390, .0010, .0060, .0060, F+.0025, IK['kiri']); tempel(ik, S, -.0210, .0010, .0060, .0060, F+.0025, IK['kanan']); tempel(ik, S, -.030, -.0125, .0090, .0090, F+.0053, IK['klakson'])
        else:
            balok(tb, S, .030, .0120, .0240, .0100, .0024, F-.004, F+.0052); balok(tb, S, .030, -.0120, .0240, .0125, .0040, F-.004, F+.0046, ch=.0015)
            tempel(ik, S, .0245, .0120, .0076, .0076, F+.0055, IK['a_ring']); tempel(ik, S, .0360, .0120, .0088, .0088, F+.0055, IK['off']); tempel(ik, S, .030, -.0120, .0098, .0098, F+.0049, IK['starter'])
        for u, v in ((.012, -.017), (.050, -.017)): add_cyl(tb, B(*T(u, v, F-.0035)), B(*T(u, v, F-.0010)), .0030, seg=12)
        # tabung minyak rem + tuas
        Q = Rangka((sx*.152, .318, 1.030), (0, -.25, .97), kanan=D*sx); balok(hs, Q, 0, 0, .054, .036, .006, -.020, .006, ch=.0016); balok(tb, Q, 0, 0, .0565, .0385, .006, .006, .0110, ch=.0016)
        for u in (-.018, .018): add_cyl(ch, B(*Q(u, 0, .0105)), B(*Q(u, 0, .0128)), .0036, seg=20)
        add_box(hs, B(sx*.182, .316, 1.006), (.034, .040, .026), (0, 0, sx*14), bev=.005); add_cyl(ch, B(sx*.190, .296, 1.020), B(sx*.190, .296, .990), .0056, seg=6)
        add_tube(lv, catmull([B(sx*.184, .300, 1.005), B(sx*.206, .287, .999), B(sx*.246, .281, .984), B(sx*.290, .291, .964), B(sx*.322, .305, .950), B(sx*.337, .312, .944)], 7), rounded_rect_2d(.0150, .0082, .0030, 3), up_hint=Vector((0, 0, 1)), scale_list=list(np.interp(np.linspace(0, 1, 36), [0, .2, .6, .95, 1], [1.05, 1.0, .82, .66, .70])))
        bmesh.ops.create_uvsphere(lv, u_segments=20, v_segments=12, radius=.0078, matrix=common.Matrix.Translation(B(sx*.339, .313, .943)))
        # kabel
        for c, w in (([(.142, .300, 1.010), (.150, .262, .985), (.128, .250, .950), (.086, .275, .925), (.052, .318, .895)], .0040), ([(.196, .338, .988), (.190, .318, .962), (.150, .302, .944), (.100, .318, .932), (.056, .340, .905)], .0030), ([(.182, .340, .990), (.176, .322, .968), (.140, .310, .952), (.096, .326, .936), (.050, .350, .905)], .0030)):
            add_tube(kb, catmull([B(sx*x, s, z) for x, s, z in c], 8), ellipse_2d(w, w, 12))
        spion(sx)
    for n, bm, m, a in (('Saklar_Rumah', hs, 'Satin_Hitam', 36), ('Saklar_Tombol', tb, G, 34), ('Saklar_Abu', ab, 'Tombol_Abu', 34), ('Gagang_Karet', gr, 'Rubber_Grip', 34), ('Gagang_Bandul', ch, 'Dark_Steel', 34), ('Tuas_Rem', lv, 'Satin_Hitam', 45), ('Kabel_Setang', kb, 'Rubber_Grip', 60)): stir(n, bm, m, sharp_angle=a)
    stir('Saklar_Ikon', ik, 'Ikon', sharp_angle=180, weighted=False)

def spion(sx):
    bm = bmesh.new(); a, b = Vector((sx*.172, .349, 1.028)), Vector((sx*.172, .355, 1.084)); st = [(0, .0125), (.06, .0125), (.07, .0108)]
    for i in range(5): f = .12+i*.15; st += [(f, .0112), (f+.03, .0122), (f+.10, .0118), (f+.12, .0104)]
    st += [(.92, .0088), (1., .0070)]; add_tube(bm, [B(*a.lerp(b, f)) for f, _ in st], ellipse_2d(1, 1, 24), scale_list=[r for _, r in st]); stir(f'Spion_Karet_{"R" if sx > 0 else "L"}', bm, 'Rubber_Grip', sharp_angle=50)
    bm = bmesh.new(); add_tube(bm, catmull([B(sx*.172, .355, 1.078), B(sx*.174, .358, 1.098), B(sx*.186, .363, 1.116), B(sx*.212, .371, 1.134), B(sx*.246, .379, 1.153)], 8), ellipse_2d(.0054, .0054, 16)); add_cyl(bm, B(sx*.172, .3485, 1.024), B(sx*.172, .3492, 1.030), .0140, seg=6)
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
