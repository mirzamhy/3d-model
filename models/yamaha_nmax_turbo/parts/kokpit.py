"""Kokpit NMAX: sampul setang, tudung dan layar ganda, saklar, grip, tuas, spion. Koordinat = setang lurus, titik ditriangulasi dari f8/f11/f14/f19/f23/f32."""
import math
import bmesh, numpy as np
from mathutils import Vector
from . import common
from .common import B, new_obj, add_tube, add_box, rounded_rect_2d, ellipse_2d, catmull
from .tambal import panel, garis as g, sambung, halus, loft
from .alat import pelat, bulat, putar, baut, rangka3, karet
from .bantu import cor, cekung
from .garis import _sinar
from .lambang import garpu, ikon
A = lambda *p: np.array(p, float); H = lambda *P, n=31: halus(np.array(P, float), n)
def ST(): return dict(parent=common.STATE['STEER_EMPTY'], lokal=common.STEER_INV)
def ob(nm, bm, m, **kw):
    for v in bm.verts: v.co = common.STEER_INV@v.co
    return new_obj(nm, bm, m, parent=common.STATE['STEER_EMPTY'], **kw)
def sampul():
    s = ST(); kw = dict(simetris=True, celah=.0003, tebal=.0024, sudut=34, **s); m0 = A(0, 1, 1)
    L, Af, U = A(.1133,.4867,1.0716), A(.1112,.4755,1.0757), A(.1219,.4520,1.0800); Bf, C, D = A(.0625,.4745,1.0365), A(.0600,.4815,1.0287), A(.0680,.4408,1.0678); Vf, Vb, V0 = A(.0340,.4790,1.0122), A(.0340,.4900,.9985), A(.1082,.5020,1.0454)
    E0, E1, E2, E3, Ef = A(.1668,.5050,1.0680), A(.1668,.5120,1.0455), A(.1667,.5050,1.0020), A(.1667,.4600,1.0000), A(.1668,.4560,1.0700); K, Kb, W = A(.0360,.4780,.9840), A(.0340,.4410,.9400), A(.0750,.3950,.9580); c0, c1, c2 = A(0,.4720,1.0280), A(0,.4250,1.0555), A(0,.3260,1.0020)
    t1 = H(c0, (0,.4432,1.0458), c1, n=17); hid = H(c1, (0,.3850,1.0640), (0,.3500,1.0350), c2, n=21); F = H(c2, (.0450,.3330,1.0080), (.0850,.3720,1.0330), (.1100,.4200,1.0600), U, n=33); LC, CV = g(L, C, n=25), g(C, Vf, n=13); cb = g(c0, C, (0, .002, 0), 17)
    panel('Setang_Tengah', [dict(sisi=[cb, g(C, D, (0, 0, .002), 17), g(D, c1, (0, 0, -.001), 17), t1[::-1]], n=(17, 17), gembung=.002)], 'Plastik_Kulit', keluar=(0, .3, 1), r=.002, **kw)
    panel('Setang_Sayap', [dict(sisi=[g(Af, Bf, n=25), g(Bf, C, n=5), g(C, D, (0, 0, .002), 17), g(D, Af, (0, 0, .002), 9)], n=(25, 9))], 'Plastik_Kulit', keluar=(0, .3, 1), celah=.0003, tebal=.0024, sudut=34, **s)
    panel('Setang_Atas', [dict(sisi=[sambung(g(c1, D, (0, 0, -.001), 17), g(D, Af, (0, 0, .002), 9)), g(Af, U, n=5), F[::-1], hid[::-1]], n=(33, 21))], 'Plastik_Kulit', keluar=(0, -.2, 1), **kw)
    panel('Setang_Strip', [dict(sisi=[LC, g(C, Bf, n=5), g(Bf, Af, n=25), g(Af, L, n=5)], n=(25, 5), gembung=.0012)], 'Perak', keluar=(0, .5, 1), celah=.0004, tebal=.0024, sudut=34, **s)
    a_ = dict(celah=.0002, tebal=.0024, sudut=30, r=.004, **s); le = [g(L, E0, n=17), g(V0, E1, n=17), g(E2, K, (0, 0, -.003), 17)]
    panel('Setang_Lengan', [dict(sisi=[le[0], g(E0, Ef, (0, 0, .002), 9), g(Ef, U, (0, 0, .002), 17), sambung(g(U, Af, n=5), g(Af, L, n=5))], n=(17, 9)), dict(sisi=[le[0], g(E0, E1, n=9), le[1][::-1], g(V0, L, n=9)], n=(17, 9)), dict(sisi=[le[1], g(E1, E2, (0, .003, 0), 13), le[2], sambung(g(K, Vb, n=5), g(Vb, V0, n=17))], n=(17, 13), gembung=.002),
        dict(sisi=[g(Ef, E0, (0, 0, .002), 9), sambung(g(E0, E1, n=9), g(E1, E2, (0, .003, 0), 13)), g(E2, E3, n=9), g(E3, Ef, n=21)], n=(9, 21))], 'Plastik', tajam=[le[0], le[1]], keluar=(0, 1, .4), **a_)
    panel('Setang_Pita', [dict(sisi=[LC, sambung(CV, g(Vf, Vf*m0, n=9)), g(Vf*m0, Vb*m0, n=5), sambung(g(Vb*m0, Vb, n=9), g(Vb, V0, n=17), g(V0, L, n=9))], n=(25, 9))], 'Plastik_Kulit', keluar=(0, 1, .4), **kw) if 0 else None
    pv = H(Vf, Vf*A(.5, 1, 1), Vf*m0, n=9); panel('Setang_Pita', [dict(sisi=[g(V0, Vb, n=25), g(Vb, Vf, n=5), sambung(CV[::-1], LC[::-1]), g(L, V0, n=9)], n=(25, 7)), dict(sisi=[g(Vb, Vb*m0, n=9), g(Vb*m0, Vf*m0, n=5), pv[::-1], g(Vf, Vb, n=5)], n=(9, 7))], 'Satin_Hitam', keluar=(0, 1, .4), **kw)
    panel('Setang_Bawah_Emblem', [dict(sisi=[cb, CV, pv, g(Vf*m0, c0, n=9)], n=(17, 9))], 'Plastik_Kulit', keluar=(0, 1, .4), **kw)
    ko = g(Vb*m0, Vb, n=9); kb = g(Kb*m0, Kb, n=9); wb = g(W*m0+[0, -.002, .001], W, n=13); KKb = H(K, (.0355,.4620,.9620), Kb, n=17)
    panel('Setang_Leher', [dict(sisi=[ko, sambung(g(Vb, K, n=5), KKb), kb[::-1], g(Kb*m0, Vb*m0, n=17)], n=(9, 17)), dict(sisi=[le[2][::-1], g(E2, E3, n=9), g(E3, W, (0, 0, -.004), 17), sambung(g(W, Kb, n=9), KKb[::-1])], n=(17, 13)), dict(sisi=[kb, g(Kb, W, n=9), wb[::-1], g(W*m0+[0, -.002, .001], Kb*m0, n=9)], n=(9, 9)), dict(sisi=[sambung(F, g(U, Ef, (0, 0, .002), 17)), g(Ef, E3, n=21), sambung(g(E3, W, (0, 0, -.004), 17), wb[::-1]), g(wb[0], c2, n=21)], n=(41, 17))], 'Plastik', tajam=[ko, KKb], keluar=(0, 0, -1), **kw)
    # lencana garpu tala di tengah
    n = Vector(B(0, .57, .82)-B(0, 0, 0)).normalized(); u = Vector((1, 0, 0)); v = n.cross(u); v = v if v.z > 0 else -v; q = B(0, .4432, 1.0462); X0 = rangka3(q, u, v, n); X = lambda a, b, c=0.: common.STEER_INV@X0(a, b, c); garpu(X, .0150, 'Emblem_Setang', parent=common.STATE['STEER_EMPTY'])
def _bidang():
    o = A(0, .2865, 1.0610); V = A(0, -.4210, .9070); V /= np.linalg.norm(V); N = A(0, V[2], -V[1]); return lambda a, b, n=0.: o+A(a, 0, 0)+V*b+N*n
def layar():
    P = _bidang(); K = np.array(bulat([(.0790,.0560), (.1175,-.0060), (.1140,-.0300), (.0850,-.0640), (-.0850,-.0640), (-.1140,-.0300), (-.1175,-.0060), (-.0790,.0560)], [.030, .018, .014, .016, .016, .014, .018, .030], 8)); K[:, 1] += np.where(K[:, 1] > .05, .0115*np.sqrt(np.clip(1-(K[:, 0]/.085)**2, 0, 1)), 0)
    sk = lambda d: K*[1-d/.112, 1-d/.062]; dl = lambda b: -(.016+.036*(b+.058)/.112); R = []
    for d, n in ((.0125, None), (.0105, -.012), (.0085, -.0012), (.0072, .0006), (.0045, .0012), (.0018, .0006), (.0002, -.0016), (0, -.006), (.0015, -.022), (.006, -.045), (.016, -.066), (.030, -.074)): R.append([P(a, b, dl(b) if n is None else (n if n > -.01 or d < .01 else (n*.4+dl(b)*.5))) for a, b in sk(d)])
    loft('Layar_Tudung', R, 'Plastik', tutup=True, ujung=(False, True), sudut=32)
    X = lambda a, b, c=0.: B(*P(a, b, dl(b)+c)); T = sk(.0123); bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); V = [bm.verts.new(X(a, b, .0004)) for a, b in T]; c = bm.verts.new(X(0, 0, .0004)); Q = {v: q for v, q in zip(V, T)}; Q[c] = (0, 0)
    for i in range(len(V)): bm.faces.new((V[i], V[(i+1) % len(V)], c))
    bm.normal_update()
    if bm.faces[:][0].normal.dot(X(0, 0, 1)-X(0, 0, 0)) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    for f in bm.faces:
        for l in f.loops: a, b = Q[l.vert]; l[uv].uv = (a/.214+.5, (b+.002)/.115+.5)
    new_obj('Layar_Muka', bm, 'Layar', sharp_angle=180, weighted=False)
    b = bmesh.new(); kt = lambda a0, b0, a1, b1: [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]; pelat(b, X, bulat(kt(-.0540,-.0420,.0540,.0530), .003, 4), [bulat(kt(-.0465,-.0355,.0465,.0152), .0012, 3), bulat(kt(-.0465,.0195,.0465,.0485), .0012, 3)], 0, .0048, .0012)
    for sg in (-1, 1): pelat(b, X, [(sg*.0540, .0170), (sg*.0920, .0170), (sg*.0905, .0195), (sg*.0540, .0195)], (), 0, .0030, .0006)
    new_obj('Layar_Bingkai', b, 'Satin_Hitam', sharp_angle=36)
    R = []
    for z, x, s0, s1 in ((1.004,.084,.262,.306),(.990,.088,.255,.312),(.965,.100,.242,.324),(.940,.108,.235,.332)): R.append([(a, b_, z) for a, b_ in bulat([(-x, s0), (x, s0), (x, s1), (-x, s1)], .016, 5)])
    loft('Layar_Kaki', R, 'Plastik_Kulit', tutup=True, sudut=40)
G0, G1 = A(.2310,.5378,1.0346), A(.3500,.5626,1.0247)
def sumbu(sx):
    d = (G1-G0)/np.linalg.norm(G1-G0); v = A(0, 0, 1)-d*d[2]; v /= np.linalg.norm(v); n = np.cross(d, v); n *= np.sign(n[1]); return lambda t, a=0., b=0.: tuple((G0+d*t*sx+v*a+n*b)*[sx, 1, 1])
def grip(bm, S, sx):
    """Karet grip Yamaha: flens, gelang pelat bordes, alur bersudut, bibir ujung."""
    pr = [(0, 19.), (.4, 23.5), (1.6, 24.4), (3.2, 24.), (4.2, 21.), (5.4, 18.4), (6., 17.8), (20.4, 17.6), (21., 16.6), (60, 16.3), (106.6, 16.2), (107.4, 17.), (109, 17.6), (111, 17.4), (112, 16.)]; T = np.array(sorted(set([t for t, _ in pr]+list(np.arange(6.5, 106.5, .85))))); N = 108; F = np.linspace(0, math.tau, N, endpoint=False); uv = bm.loops.layers.uv.verify()
    t, f = np.meshgrid(T, F, indexing='ij'); r = np.interp(t, *zip(*pr)); y = f*16.5; per = math.tau*16.5/3
    m = (t > 7) & (t < 20); c = 4.4; k = round(math.tau*17/c); u, w = (t-7)/c, f/math.tau*k; i, j = np.floor(u), np.floor(w); du, dw = (u-i-.5)*c, (w-j-.5)*c; sg = np.where((i+j) % 2 == 0, 1, -1); p, q = (du+sg*dw)*.7071, (du-sg*dw)*.7071; r = r+m*.75*np.exp(-(p/1.6)**4-(q/.62)**2)
    LN = [[(26,3),(38,9.5),(62,9.5),(70,15),(100,15)], [(26,8),(36,14),(56,14),(64,20),(88,20)], [(30,25),(44,31),(74,31),(82,26),(102,26)]]; dst = np.full(t.shape, 1e9)
    for L in LN:
        for (x0, y0), (x1, y1) in zip(L, L[1:]):
            for o in (-1, 0, 1, 2, 3): e = np.array([x1-x0, y1-y0]); a = t-x0; b = y-(y0+o*per); h = np.clip((a*e[0]+b*e[1])/(e@e), 0, 1); dst = np.minimum(dst, np.hypot(a-h*e[0], b-h*e[1]))
    r = r-.95*np.exp(-(dst/.85)**2)*(t > 22)*(t < 106); ph = math.radians(20)*sx; V = [[bm.verts.new(B(*S(sx*(.002+T[a]/1000), math.sin(F[b]*sx+ph)*r[a, b]/1000, math.cos(F[b]*sx+ph)*r[a, b]/1000))) for b in range(N)] for a in range(len(T))]; fs = []
    for a in range(len(T)-1):
        for b in range(N): fs.append(bm.faces.new((V[a][b], V[a][(b+1) % N], V[a+1][(b+1) % N], V[a+1][b])))
    fs += [bm.faces.new(V[0]), bm.faces.new(V[-1])]; bmesh.ops.recalc_face_normals(bm, faces=fs)
def kendali():
    kr, ht, st, ka, tu, kb, hs = (bmesh.new() for _ in range(7)); rm, kp, sl, ik = (bmesh.new() for _ in range(4))
    for sx in (1, -1):
        S = sumbu(sx); X = lambda a, b, c=0., S=S, sx=sx: B(*S(sx*c, a, b)); p = lambda t: X(0, 0, t); d = (p(.1)-p(0)).normalized(); M = lambda *q: B(q[0]*sx, q[1], q[2]); grip(kr, S, sx)
        add_tube(st, [p(-.060), p(.03), p(.116)], ellipse_2d(1, 1, 24), scale_list=[.0111]*3); putar(ka, p(-.0085), d, [(0, .0250), (.0010, .0292), (.0050, .0298), (.0085, .0280), (.0105, .0235)], 56); putar(ht, p(.1145), d, [(0, .0140), (.0010, .0163), (.0050, .0166), (.0062, .0158), (.0074, .0166), (.0140, .0164), (.0180, .0145), (.0200, .0110), (.0204, .0075), (.0190, .0068), (.0190, .0002)], 48)
        # rumah saklar: muka atas miring dan muka bawah tegak, terbelah di tengah
        ab = -.040 if sx > 0 else -.062; Q = bulat([(.0335,-.030), (.0335,.000), (.0060,.0245), (ab+.006,.0260), (ab,.0190), (ab,-.0230), (-.0200,-.0340)], [.008,.006,.007,.006,.006,.010,.012], 6)
        for t0, t1 in ((-.0610, -.0355), (-.0349, -.0085)) if sx < 0 else ((-.0610, -.0085),): pelat(rm, X, Q if sx > 0 else Q[::-1], (), t0, t1, .0024)
        ax = d; e1, e2 = X(.0060, .0245), X(.0335, 0.); up1 = (e2-e1).normalized(); n1 = ax.cross(up1); n1 = n1 if n1.dot(X(0, 1)-X(0, 0)) > 0 else -n1; o1 = (e1+e2)/2; w1, w2 = X(ab+.006, .0260), e1; up2 = (w2-w1).normalized(); n2 = ax.cross(up2); n2 = n2 if n2.dot(X(0, 1)-X(0, 0)) > 0 else -n2; o2 = (w1+w2)/2; us = Vector((1, 0, 0)); us = (us-up2*us.dot(up2)).normalized() if 0 else ax*sx
        F1, F2 = (lambda a, b, c=0., o=o, uu=uu, n=n: o+us*a+uu*b+n*c for o, uu, n in ((o1, up1, n1), (o2, up2, n2))); kt = lambda x, y, w, h: [(x-w/2, y-h/2), (x+w/2, y-h/2), (x+w/2, y+h/2), (x-w/2, y+h/2)]; ar = lambda t: t*sx     # t = jarak poros, ar(t) = sumbu pembaca
        def goyang(F, x, y, w, h, z=.0052): cor(kp, F, bulat(kt(x, y, w, h), .0024, 6), (), -.002, z, .0002, .0016)
        def kotak(F, x, y, w, h): pelat(sl, F, bulat(kt(x, y, w, h), .0026, 5), [bulat(kt(x, y, w-.0022, h-.0022), .0018, 5)], -.001, .0014, .0004)
        if sx > 0:
            goyang(F1, ar(-.0480), .0010, .0170, .0270, .0066); ikon(ik, F1, 4, ar(-.0270), .0080, .0120); ikon(ik, F1, 5, ar(-.0300), -.0060, .0085); ikon(ik, F2, 6, ar(-.0420), .0150, .0085); ikon(ik, F2, 7, ar(-.0260), .0145, .0085)
            kotak(F2, ar(-.0350), -.0060, .0460, .0330); goyang(F2, ar(-.0385), .0020, .0290, .0110, .0036); cor(kp, F2, bulat(kt(ar(-.0385), .0020, .0070, .0098), .0016, 5), (), .002, .0088, .0002, .0016); cor(sl, F2, bulat(kt(ar(-.0430), -.0130, .0190, .0100), .0044, 7), (), -.002, .0054, .0002, .0022); ikon(ik, F2, 8, ar(-.0240), -.0130, .0085)
        else:
            goyang(F1, ar(-.0225), .0020, .0165, .0210, .0062); ikon(ik, F1, 0, ar(-.0225), .0075, .0070, n=.0064); ikon(ik, F1, 1, ar(-.0225), -.0035, .0070, n=.0064); goyang(F1, ar(-.0480), .0000, .0140, .0280, .0050)
            for i, y in ((9, .0090), (10, 0.), (11, -.0090)): ikon(ik, F1, i, ar(-.0480), y, .0058, n=.0052)
            y0 = .0135; kotak(F2, ar(-.0225), y0, .0215, .0140); goyang(F2, ar(-.0225), y0, .0180, .0105, .0032); cor(kp, F2, bulat(kt(ar(-.0225), y0, .0066, .0096), .0016, 5), (), .002, .0086, .0002, .0016); ikon(ik, F2, 2, ar(-.0225), y0-.0106, .0080); cor(sl, F2, bulat(kt(ar(-.0225), -.0085, .0170, .0110), .0052, 8), (), -.002, .0056, .0002, .0024); ikon(ik, F2, 3, ar(-.0225), -.0180, .0070)
            putar(sl, F2(ar(-.0480), .0125, -.002), n2, [(0, .0062), (.0058, .0062), (.0072, .0050), (.0074, .0002)], 32); ikon(ik, F2, 12, ar(-.0480), .0125, .0066, n=.0056); goyang(F2, ar(-.0480), -.0075, .0165, .0120, .0050); ikon(ik, F2, 13, ar(-.0480), -.0075, .0120, n=.0052)
        # dudukan tuas, tabung minyak rem, tuas, bola ujung
        add_box(ka, M(.1960,.4870,1.0230), (.036, .050, .026), (0, 0, sx*8), bev=.005); add_box(ka, M(.1940,.4560,1.0180), (.044, .026, .024), (0, 0, 0), bev=.005); F = rangka3(M(.1930,.4440,1.0620), Vector((1, 0, 0)), Vector((0, -1, .06)).normalized(), Vector((0, .06, 1)).normalized()); cor(ka, F, bulat(kt(0, 0, .0440, .0440), .009, 7), (), -.0200, .0040, .003, .0004); cor(ka, F, bulat(kt(0, 0, .0470, .0470), .010, 7), (), .0040, .0090, .0004, .0016)
        for a, b in ((-.0165, -.0165), (.0165, .0165)): baut(st, F(a, b, .0088), F(0, 0, 1)-F(0, 0, 0), .0032, .0014, 'plus')
        T = catmull([M(.1880,.4540,1.0120), M(.2080,.4450,1.0110), M(.2380,.4430,1.0095), M(.2750,.4480,1.0070), M(.3200,.4560,1.0030), M(.3605,.4610,1.0000)], 9); w = np.linspace(0, 1, len(T)); add_tube(tu, T, rounded_rect_2d(.0090, .0165, .0040, 4), scale_list=list(np.interp(w, [0, .15, .35, .7, 1], [1.3, 1.35, 1.12, .92, .72])), up_hint=Vector((0, 0, 1))); from mathutils import Matrix; bmesh.ops.create_uvsphere(tu, u_segments=28, v_segments=16, radius=.0098, matrix=Matrix.Translation(M(.3605,.4610,1.0000)))
        pv = M(.2040,.4460,1.0110); putar(ka, pv+Vector((0, 0, -.017)), Vector((0, 0, 1)), [(0, .0075), (.0340, .0075)], 24); baut(st, pv+Vector((0, 0, .017)), Vector((0, 0, 1)), .0055, .0050, 'hex')
        add_tube(hs, catmull([M(.176,.452,1.022), M(.150,.438,1.004), M(.115,.415,.972), M(.080,.385,.955), M(.062,.360,.935)], 8), ellipse_2d(.0050, .0050, 14)); putar(st, M(.182,.455,1.024), (M(.150,.438,1.004)-M(.176,.452,1.022)).normalized(), [(0, .0062), (.0120, .0062)], 20)
        for k, (y0, dx) in enumerate(((-.010, 0.), (.004, .012)) if sx > 0 else ((-.004, .004),)): q0 = X(ab+.004, y0, -.018-dx); q1 = X(ab-.010, y0, -.018-dx); z = q1.z; putar(ka, q0, q1-q0, [(0, .0058), (.010, .0056), (.013, .0040)], 20); xm = abs(q1.x); add_tube(hs, catmull([q0, q1, M(xm-.006, .512+y0*.5, z-.008-dx*.5), M(xm-.030, .500, z-.008-dx*.4), M(.140, .478, .968), M(.088, .440, .962), M(.055, .400, .950)], 8), ellipse_2d(.0034, .0034, 12))
    ob('Grip', kr, 'Karet', sharp_angle=50); ob('Bandul_Setang', ht, 'Satin_Hitam', sharp_angle=32); ob('Setang_Batang', st, 'Baut_Seng', sharp_angle=34); ob('Tuas_Dudukan', ka, 'Satin_Hitam', sharp_angle=36); ob('Tuas_Rem', tu, 'Satin_Hitam', sharp_angle=36); ob('Kabel_Setang', hs, 'Karet', sharp_angle=50); kb.free()
    ob('Saklar_Rumah', rm, 'Plastik', sharp_angle=34); ob('Saklar_Tombol', kp, 'Hitam_Kilap', sharp_angle=36); ob('Saklar_Bingkai', sl, 'Satin_Hitam', sharp_angle=36); ob('Saklar_Ikon', ik, 'Ikon', sharp_angle=180, weighted=False)
def spion():
    s = ST(); O = A(.3723, .6000, 1.2518); n = A(-.22, 1, .03); n /= np.linalg.norm(n); m1 = A(-1, 1, 1); p, d = _sinar(32, [(1172,204),(1182,200),(1205,198),(1229,196.5),(1236.5,200),(1235,212),(1229,230),(1212,243),(1192,254),(1178,253),(1158,246),(1155,232),(1163,216)]); p, d = p*m1, d*m1
    if (p+d[0]*(((O-p)@n)/(d[0]@n)))[0] < 0: p, d = p*m1, d*m1
    q = np.array([p+e*(((O-p)@n)/(e@n)) for e in d]); q = halus(np.vstack([q, q[:1]]), 97)[:-1]; pu = A(.2560, 0, 1.1800); pu[1] = O[1]-((pu-O)*[1, 0, 1]@n)/n[1]; ez = np.cross(n, [1, 0, 0]); ez *= np.sign(ez[2]); tip = O; jj = (tip-pu)/np.linalg.norm(tip-pu); sam = np.cross(n, jj); print('  spion lebar %.3f tinggi %.3f' % (np.ptp(q[:, 0]), np.ptp(q[:, 2])))
    def X(k, h, rusuk=0.):
        r = pu+(q-pu)*k; y = (r-pu)@sam; return r-n*(h+rusuk*np.clip(1-np.abs(y-.004)/.012, 0, 1)-rusuk*.6*np.clip(1-np.abs(y+.020)/.010, 0, 1))[:, None] if rusuk else r-n*h
    loft('Spion_Punggung', [X(.985, -.0010), X(1., .0006), X(1.006, .005), X(1.0, .011), X(.965, .0180), X(.88, .0250, .002), X(.74, .0320, .005), X(.56, .0385, .006), X(.36, .0430, .005), X(.18, .0450, .002), X(.05, .0455)], 'Satin_Hitam', tutup=True, ujung=(False, True), sudut=26, cermin=True, **s); loft('Spion_Cincin', [X(.985, -.0010), X(.972, -.0014), X(.958, -.0002), X(.955, .0014)], 'Plastik', tutup=True, sudut=40, cermin=True, **s); loft('Spion_Kaca', [X(.958, .0006), X(.6, .0002), X(.2, 0.)], 'Cermin', tutup=True, ujung=(False, True), sudut=60, cermin=True, **s)
    kr, bt = bmesh.new(), bmesh.new(); a, b, c = A(.1640,.4960,1.0660), A(.1668,.4950,1.1150), A(.1755,.4950,1.1430); e = pu-n*.030
    for sx in (1, -1):
        M = lambda p: B(p[0]*sx, p[1], p[2]); D = (M(b)-M(a)); L = D.length; putar(kr, M(a), D, [(0, .0112), (.006, .0112), (.0075, .0096), (L-.006, .0088), (L-.001, .0080), (L, .0058)], 32); add_tube(bt, catmull([M(a), M(b), M(b*.35+c*.65), M(c*.86+e*.14+A(0, 0, .002)), M(c*.45+e*.55), M(e)], 9), ellipse_2d(.0046, .0046, 18)); w = (M(e)-M(c)).normalized(); putar(kr, M(e)-w*.018, w, [(0, .0062), (.004, .0088), (.020, .0120), (.030, .0120)], 28)
    ob('Spion_Karet', kr, 'Plastik', sharp_angle=36); ob('Spion_Tangkai', bt, 'Satin_Hitam', sharp_angle=50)
def bangun(): sampul(); layar(); kendali(); spion()
