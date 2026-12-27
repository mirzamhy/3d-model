"""Jok tiga baris: kulit maron dengan bagian tengah kulit hitam berjahit belah ketupat; letak dari K_bawah, K_belakang, K_kiri."""
import math
import bmesh, numpy as np
from .ruang import *
from .kolong import kotak
from mathutils import Vector
NM = lambda a: np.array([0, math.cos(math.radians(a)), math.sin(math.radians(a))])
def ketupat(px, pv, x0=0., v0=0., dalam=.0068, lebar=.0052):
    """Dua kelompok alur miring: jarak mendatar px, tinggi ketupat pv."""
    k = 1/math.hypot(1/px, 1/pv); j = lambda t: np.abs(t-np.round(t))*k
    def h(x, v): a, b = (x-x0)/px, (v-v0)/pv; d = np.minimum(j(a+b), j(a-b)); return -dalam*np.exp(-(d/lebar)**1.6)
    return h
def _sisi_jok(Q, G, N_):
    """Titik sisi membulat dan punggung tiap baris, dari tepi kanan muka memutar ke tepi kiri."""
    O = []; ks = (.08, .22, .40, .60, .78, .91)
    for i, (s, z, a, xa, xb, t, hl, hr) in enumerate(Q):
        N = N_[i]; P = lambda x, k: np.array([x, s, z])+N*k; r0, r1 = (G[i, -1]-[0, s, z])@N, (G[i, 0]-[0, s, z])@N; d = min(.045, (xb-xa)*.2); bg = min(.010, t*.08); si = lambda x, r, sg: [P(x+sg*(bg*math.sin(math.pi*min(1, k*1.05))-d*.55*max(0, (k-.55)/.45)**2.2), r-(t+r)*k) for k in ks]; O.append(si(xb, r0, 1)+[P(xb-d*1.1, -t*.99), P(xb-d*2, -t*1.02), P((xa+xb)/2, -t*1.03), P(xa+d*2, -t*1.02), P(xa+d*1.1, -t*.99)]+si(xa, r1, -1)[::-1])
    return O
def bantal(nama, st, hitam=None, pola=None, vh=None, dx=.0050, dv=.0056, tepi=.13, luar='Maron', punggung='Maron', tutup=True, alur=()):
    """st = [(s, z, sudut normal, x kiri, x kanan, tebal, naik kiri, naik kanan)]; hitam(v) = (xa, xb) batas zona tengah, vh = (v0, v1) panjang zona hitam; kolom dan baris jatuh tepat di batas zona."""
    st = np.array(st, float); S = halusi(st[:, :3]*[1, 1, .001], 240); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(st[:, :2], axis=0), axis=1))]; l0 = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S[:, :2], axis=0), axis=1))]; k_ = L[-1]/l0[-1]; hz = hitam or (lambda v, c=(st[:, 3]+st[:, 4]).mean()/2, w=(st[:, 4]-st[:, 3]).mean(): (c-w*.3, c+w*.3))
    vb = [0, L[-1]] if not vh else sorted({0, max(0, vh[0]), min(L[-1], vh[1]), L[-1]}); l = np.concatenate([np.linspace(a, b, max(3, int((b-a)/dv)+1))[(i > 0):] for i, (a, b) in enumerate(zip(vb, vb[1:]))]); n = len(l); ha = np.interp(l, L, st[:, 2]); wd = lambda y: np.convolve(np.pad(y, 6, 'edge'), np.hanning(13)/np.hanning(13).sum(), 'valid')
    fk = lambda k: wd(np.interp(l, L, st[:, k])); Q = np.stack([np.interp(l, l0*k_, S[:, 0]), np.interp(l, l0*k_, S[:, 1])]+[fk(k) for k in range(2, 8)], 1); lb = (Q[:, 4]-Q[:, 3]).max(); G, N_, X_ = [], [], []
    b0 = np.array([hz(v) for v in l]); nc = max(9, int((b0[:, 1]-b0[:, 0]).max()/dx)); nl = max(7, int((b0[:, 0]-Q[:, 3]).max()/dx*.6)); nr = max(7, int((Q[:, 4]-b0[:, 1]).max()/dx*.6)); ul = 1-(1-np.linspace(0, 1, nl+1))**.62; ul = np.linspace(0, 1, nl+1)**1.35; ur = 1-np.linspace(1, 0, nr+1)**1.35
    for (s, z, a, xa, xb, t, hl, hr), b in zip(Q, b0):
        x = np.r_[xa+(b[0]-xa)*ul, b[0]+(b[1]-b[0])*np.linspace(0, 1, nc+1)[1:], b[1]+(xb-b[1])*ur[1:]]; N = NM(a); W_ = xb-xa; e = np.minimum(x-xa, xb-x); yl = np.clip((b[0]-x)/max(b[0]-xa, .02), 0, 1); yr = np.clip((x-b[1])/max(xb-b[1], .02), 0, 1); y = hl*mulus(yl*1.5)+hr*mulus(yr*1.5); R_ = min(tepi*W_/.5, .06); y = y-(t*.42+max(hl, hr)*.4)*np.maximum(0, 1-e/R_)**2.4; G.append(np.c_[x, np.full(len(x), s), np.full(len(x), z)]+N*y[:, None]); N_.append(N); X_.append(x)
    G, X_, N_ = np.array(G), np.array(X_), np.array(N_); m = X_.shape[1]; V = np.repeat(l[:, None], m, 1); h = np.zeros_like(X_); H = np.zeros_like(X_, bool)
    if vh:
        i0, i1 = (int(np.argmin(abs(l-v))) for v in vh); H[i0:i1+1, nl:nl+nc+1] = True; t_ = np.clip(np.minimum(l-vh[0], vh[1]-l)/.01+1, 0, 1)[:, None]; h -= .0045*np.exp(-(np.minimum(abs(X_-b0[:, :1]), abs(X_-b0[:, 1:]))/.0045)**2)*t_
        if pola: h += np.where(H, pola(X_, V), 0)
        for v in vh:
            if .02 < v < L[-1]-.03: h -= .0045*np.exp(-((V-v)/.0045)**2)*H.any(0)
    for x0, x1, v in alur: h -= .005*np.exp(-((V-v)/.004)**2)*((X_ > x0) & (X_ < x1))
    G = G+h[..., None]*N_[:, None]; fh = H[:-1, :-1] & H[1:, 1:]
    SS = _sisi_jok(Q, G, N_)
    for mt, F in ((luar, ~fh), ('Kulit', fh)):
        if not F.any(): continue
        bm = bmesh.new(); C = {}; g = lambda i, j: C.setdefault((i, j), None) or C.__setitem__((i, j), bm.verts.new(B(*G[i, j]))) or C[i, j]; [bm.faces.new((g(i, j), g(i, j+1), g(i+1, j+1), g(i+1, j))) for i, j in np.argwhere(F)]; bm.normal_update(); q = sum((f.normal for f in bm.faces), Vector()); nn = N_.mean(0)
        if q.dot(Vector((0, -nn[1], nn[2]))) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        if mt == luar:
            W_ = [[g(i, m-1)]+[bm.verts.new(B(*p)) for p in r]+[g(i, 0)] for i, r in enumerate(SS)]; [bm.faces.new((W_[i][j], W_[i][j+1], W_[i+1][j+1], W_[i+1][j])) for i in range(n-1) for j in range(len(W_[0])-1) if punggung == luar or not 6 <= j <= 11]
            if punggung != luar: bp = bmesh.new(); vp = {}; vv = lambda i, j: vp.setdefault((i, j), None) or vp.__setitem__((i, j), bp.verts.new(B(*SS[i][j-1]))) or vp[i, j]; [bp.faces.new((vv(i, j), vv(i, j+1), vv(i+1, j+1), vv(i+1, j))) for i in range(n-1) for j in range(6, 12)]; bmesh.ops.recalc_face_normals(bp, faces=bp.faces); new_obj(nama+'_Punggung', bp, punggung, sharp_angle=60, box_uv_scale=12.)
            if tutup:
                for i in (0, n-1): K_ = [g(i, j) for j in range(m)]+W_[i][1:-1]; o = bm.verts.new(sum((v.co for v in K_), Vector())/len(K_)); [bm.faces.new((K_[a], K_[(a+1) % len(K_)], o)) for a in range(len(K_))]
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        new_obj(f'{nama}_{"Hitam" if mt == "Kulit" else "Muka"}', bm, mt, sharp_angle=70, box_uv_scale=14.)
    return G, N_, l, X_
def jahit_kolom(nama, G, N_, X_, x, i0, i1, mat='Jahitan_Maron'):
    """Jahitan membujur pada x tetap/fungsi baris."""
    P = [[np.interp(x(i) if callable(x) else x, X_[i], G[i, :, k]) for k in range(3)] for i in range(i0, i1)]; jahit(nama, P, N_[i0:i1], mat, w=.0013, p=.0055, jarak=.0085, t=.0010)
def kepala(nama, cx, s, z, w, h, t=.105, tiang=True, miring=3., kot=5., cip=.16):
    """Sandaran kepala: penampang samping lonjong (pusat s,z; tinggi h, tebal t) dilofting melintang dengan sisi membulat."""
    F = np.linspace(0, math.tau, 56, endpoint=False); m = math.radians(miring); sg = lambda q, k: np.sign(q)*np.abs(q)**k; R = []; J = []
    for u in np.r_[-1, -.995, -.98, -.95, -.90, -.82, np.linspace(-.7, .7, 9), .82, .90, .95, .98, .995, 1]:
        k = (1-abs(u)**kot)**(1/2.6); q = []; J.append(u)
        for f in F: a = t/2*sg(math.cos(f), .92)*(.05+.95*k); b = h/2*sg(math.sin(f), .80)*(.22+.78*k); x = cx+u*w*(1-cip*max(0, b/(h/2))**1.6-.05*max(0, -b/(h/2))**2); q.append((x, s+a*math.cos(m)-b*math.sin(m)*-1*-1, z+b*math.cos(m)+a*math.sin(m)))
        R.append(q)
    R = np.array(R); loft(nama, R, 'Maron', tutup=True, ujung=(True, True), uv=14., sudut=65)
    for q, i in (('L', 5), ('R', -6)): P = np.vstack([R[i], R[i][:1]]); c = R[i].mean(0); N = P-c; jahit(f'{nama}_Jahitan_{q}', P, N/np.linalg.norm(N, axis=1)[:, None], 'Jahitan_Maron', w=.0013, p=.0050, jarak=.0080, t=.0009)
    if tiang:
        for d, q in ((-.05, 'A'), (.05, 'B')): bm = bmesh.new(); putar(bm, B(cx+d, s+.004, z-h/2-.06), (0, 0, 1), [(0, .0055), (.08, .0055)], 14); new_obj(f'{nama}_Tiang_{q}', bm, 'Krom')
def muka(c, th):
    """Bidang menghadap depan mobil (muka sandaran jok), dilihat dari depan: a = ke kiri pandangan -> kanan."""
    t = math.radians(th); K = Bid(c); K.a = np.array([-1., 0, 0]); K.b = np.array([0, math.sin(t), math.cos(t)]); K.n = np.array([0, -math.cos(t), math.sin(t)]); K.foto = 'K_belakang'; return K
def depan():
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')):
        cx = sx*.408; q = lambda s, z, a, w, tb, h: (s, z, a, cx-w, cx+w, tb, h, h); VS = .335
        zona = lambda v, cx=cx: (lambda w: (cx-w, cx+w))(.150+.055*float(mulus((v-.05)/.30))-.012*float(mulus((v-.4)/.3))); p1, p2 = ketupat(.066, .62, cx, VS, .0050, .0058), ketupat(.066, .22, cx, VS+.05); pola = lambda x, v: np.where(v < VS+.05, p1(x, v)*np.clip(v/.16, .25, 1), p2(x, v))
        G, N, l, X = bantal(f'Jok_Depan_{t}_Dudukan', [q(.930, .655, 203, .195, .05, 0), q(.905, .715, 180, .212, .10, .003), q(.922, .772, 132, .226, .14, .008), q(.975, .800, 100, .246, .15, .018), q(1.10, .797, 87, .286, .15, .038), q(1.27, .782, 86, .291, .15, .046), q(1.42, .772, 90, .284, .15, .040), q(1.53, .776, 94, .262, .14, .020)], zona, pola, (.05, .69), alur=[(cx-.21, cx+.21, VS+.05)])
        for j, d in enumerate((-.222, .222)): jahit_kolom(f'Jok_Depan_{t}_Dudukan_Jahitan_{j+1}', G, N, X, lambda i, d=d: zona(l[i])[0 if d < 0 else 1]+math.copysign(.014, d), 10, len(l)-8)
        cx = sx*.392; q = lambda s, z, a, w, tb, h: (s, z, a, cx-w, cx+w, tb, h, h); zona = lambda v, cx=cx: (cx-.165-.02*float(mulus((v-.05)/.2)), cx+.165+.02*float(mulus((v-.05)/.2))); pola = ketupat(.055, .24, cx, .37)
        G, N, l, X = bantal(f'Jok_Depan_{t}_Sandaran', [q(1.470, .775, 154, .250, .19, .02), q(1.522, .880, 155, .276, .215, .046), q(1.570, .985, 156, .290, .19, .056), q(1.616, 1.090, 157, .290, .165, .052), q(1.655, 1.180, 158, .280, .138, .036), q(1.680, 1.242, 156, .264, .115, .018), q(1.700, 1.283, 138, .240, .09, .004), q(1.732, 1.303, 105, .205, .06, 0)], zona, pola, (.0, .37))
        for j, d in enumerate((-.200, .200)): jahit_kolom(f'Jok_Depan_{t}_Sandaran_Jahitan_{j+1}', G, N, X, cx+d, 6, len(l)-14)
        kepala(f'Jok_Depan_{t}_Kepala', cx, 1.712, 1.437, .140, .318, .116, miring=5)
        # punggung sandaran: panel hitam dan saku
        K = Bid((cx, 1.742, 1.00), -13.); duri(f'Jok_Depan_{t}_Panel_Belakang', K.X, bulat([(-.195, -.20), (.195, -.20), (.205, .16), (.16, .20), (-.16, .20), (-.205, .16)], .03), 'Kulit', -.012, .008, .005, box=14.); duri(f'Jok_Depan_{t}_Saku', K.X, bulat([(-.17, -.17), (.17, -.17), (.175, .05), (-.175, .05)], .025), 'Kulit', .004, .017, .005, box=14.)
        for d in (-.20, .20): kotak(f'Rel_Jok_{t}_{"AB"[d > 0]}', tuple(sorted((sx*.408+d-.022, sx*.408+d+.022))), (.94, 1.55), (.470, .515), 'Besi_Gelap', .004); kotak(f'Rangka_Jok_{t}_{"AB"[d > 0]}', tuple(sorted((sx*.408+d-.014, sx*.408+d+.014))), (.98, 1.52), (.51, .67), 'Plastik', .006)
        xo = sx*(.408+.276); kotak(f'Penutup_Jok_{t}', tuple(sorted((xo-.012, xo+.014))), (.98, 1.56), (.565, .705), 'Plastik', .008); X_ = lambda a, b, h, xo=xo, sx=sx: B(xo+sx*(.014+h), 1.25+a, .635+b)
        duri(f'Saklar_Jok_{t}_1', X_, bulat([(-.12, -.010), (.02, -.012), (.02, .010), (-.12, .012)], .008), 'Plastik_Tombol', -.003, .011, .004); duri(f'Saklar_Jok_{t}_2', X_, bulat([(.045, -.020), (.068, -.020), (.075, .035), (.052, .035)], .008), 'Plastik_Tombol', -.003, .011, .004)
def tengah():
    """Baris kedua 60/40: kanan (x>0) sempit, kiri lebar berikut sandaran tangan lipat."""
    P0 = [(1.985, .700, 205), (1.955, .765, 182), (1.965, .825, 138), (2.015, .862, 102), (2.15, .858, 87), (2.32, .842, 86), (2.45, .838, 90)]; S0 = [(2.405, .840, 162), (2.440, .930, 160), (2.475, 1.030, 160), (2.515, 1.140, 160), (2.552, 1.240, 159), (2.574, 1.300, 154), (2.594, 1.330, 125), (2.628, 1.342, 95)]
    tebal = (.05, .09, .13, .14, .14, .13, .12); W = (.95, .98, 1, 1, 1, 1, .98); pj = ketupat(.0565, .25, .335, .01); pk = lambda x, v: pj(np.abs(x), v); zd = lambda v: (.245, .568); zdm = lambda v: (-.568, -.245)
    G, N, l, X = bantal('Jok_Tengah_Kanan_Dudukan', [(s, z, a, .157, .655*w, t, 0, .046*(t > .08)) for (s, z, a), t, w in zip(P0, tebal, W)], zd, pk, (.05, 9.)); G, N, l, X = bantal('Jok_Tengah_Kiri_Dudukan', [(s, z, a, -.655*w, .147, t, .046*(t > .08), 0) for (s, z, a), t, w in zip(P0, tebal, W)], zdm, pk, (.05, 9.))
    lu = lambda z: interp(z, (.84, .93, .99, 1.05, 1.24, 1.30, 1.342), (.515, .520, .575, .645, .645, .640, .618)); tb = (.09, .11, .12, .12, .11, .09, .06, .03); hl = (.0, .004, .018, .026, .020, .010, 0, 0); vt = .375; sk = ketupat(.0565, .25, .335, vt); pk = lambda x, v: sk(np.abs(x), v)
    zr = lambda v: (.198+.012*min(v, .4)/.33, .485+.022*min(v, .4)/.33); zl = lambda v: (-(.485+.022*min(v, .4)/.33), -(.182+.012*min(v, .4)/.33))
    G, N, l, X = bantal('Jok_Tengah_Kanan_Sandaran', [(s, z, a, .157, lu(z), t, 0, h) for (s, z, a), t, h in zip(S0, tb, hl)], zr, pk, (0., vt), punggung='Karpet_Alas'); kj = lambda i: .500+.125*float(np.clip((l[i]-.35)/.12, 0, 1)); ij = [int(np.argmin(abs(l-v))) for v in (.35, .47)]; jahit_kolom('Jok_Tengah_Kanan_Jahitan', G, N, X, kj, *ij); G, N, l, X = bantal('Jok_Tengah_Kiri_Sandaran', [(s, z, a, -lu(z), .147, t, h, 0) for (s, z, a), t, h in zip(S0, tb, hl)], zl, pk, (0., vt), punggung='Karpet_Alas'); jahit_kolom('Jok_Tengah_Kiri_Jahitan', G, N, X, lambda i: -kj(i), *ij)
    kepala('Jok_Tengah_Kanan_Kepala', .322, 2.600, 1.408, .114, .160, .105, miring=-14, kot=10., cip=.20); kepala('Jok_Tengah_Kiri_Kepala', -.322, 2.600, 1.408, .114, .160, .105, miring=-14, kot=10., cip=.20); kepala('Jok_Tengah_Mid_Kepala', -.030, 2.578, 1.360, .090, .142, .095, miring=-14, kot=10., cip=.14)
    # sandaran tangan lipat di tengah sandaran
    K = muka((-.03, 2.503, 1.108), 20.); p = lambda s: K.px(uv(s)); L = bulat(p('556,444 700,444 702,520 704,555 692,615 690,690 577,690 572,615 558,555 556,520'), .010, 5); duri('Jok_Tengah_Sandaran_Tangan', K.X, L, 'Maron', -.02, .012, .009, sudut=60, box=14.); c = np.mean(L, 0); jl = [K.P(*(c+(np.array(q)-c)*[.93, .97]), .0122) for q in contoh2(np.array(L+[L[0]]), 160)]; jahit('Jok_Tengah_Sandaran_Tangan_Jahitan', jl, K.n, 'Jahitan_Maron', w=.0012, p=.005, jarak=.008); bm = bmesh.new(); cekung(bm, K.X, L, .0005, .0) if 0 else None
    for i, v in enumerate((467, 491)): strip(f'Jok_Tengah_Pita_{i+1}', [K.P(*q, .0120) for q in p(f'560,{v} 698,{v}')], .0022, .0012, 'Jahitan_Maron', K.n)
    a = np.array(p('661,466 690,466 690,491 661,491')); kartu('Label_Isofix', K.geser(.0136).X, a[:, 0].min(), a[:, 0].max(), a[:, 1].min(), a[:, 1].max(), 'Label_Isofix')
    if a[0][0] > a[1][0]: pass
    for i, q in enumerate(('277,725', '473,730', '725,733', '920,726')): o = muka((0, 2.420, .88), 20.); b = o.px(uv(q))[0]; knop(f'Isofix_{i+1}', o.geser(-.004).X, b[0], b[1], .0085, .0075, 'Krom_Satin', 28)
    # gesper merah
    for i, (x, s, m) in enumerate(((.140, 2.305, 8), (.103, 2.268, -4), (-.118, 2.306, -6))): D = lambda a, b, h, x=x, s=s, m=m: B(x+a+b*math.sin(math.radians(m)), s+b, .846+h+.012); duri(f'Gesper_Tengah_{i+1}_Lubang', D, bulat([(-.022, -.042), (.022, -.042), (.022, .040), (-.022, .040)], .010), 'Gelap', -.012, -.0015, .001); duri(f'Gesper_Tengah_{i+1}', D, bulat([(-.0115, -.032), (.0115, -.032), (.0115, .022), (-.0115, .022)], .004), 'Tombol_Gesper', -.010, .016, .003); duri(f'Gesper_Tengah_{i+1}_Logam', D, [(-.010, .022), (.010, .022), (.010, .034), (-.010, .034)], 'Krom_Satin', -.004, .004, .001)
    kotak('Rangka_Jok_Tengah', (-.58, .58), (2.05, 2.42), (.47, .72), 'Plastik', .02)
def belakang():
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')):
        cx = sx*.262; q = lambda s, z, a, w, tb, h: (s, z, a, cx-w, cx+w, tb, h, h); z1 = lambda v: (cx-.135, cx+.135) ; pola = ketupat(.054, .22, cx, .0)
        bantal(f'Jok_Belakang_{t}_Dudukan', [(s, z-.05, *r) for s, z, *r in [q(2.945, .800, 205, .215, .05, 0), q(2.925, .850, 180, .228, .08, .004), q(2.940, .895, 132, .236, .10, .008), q(3.00, .918, 98, .238, .11, .014), q(3.14, .908, 87, .238, .11, .016), q(3.30, .900, 90, .230, .10, .010)]], z1, pola, (.05, 9.), dx=.0065, dv=.007)
        z2 = lambda v: (cx-.135, cx+.135) ; bantal(f'Jok_Belakang_{t}_Sandaran', [(s, z-.06, *r) for s, z, *r in [q(3.260, .905, 164, .222, .08, .006), q(3.288, 1.000, 163, .232, .09, .016), q(3.322, 1.110, 163, .232, .09, .016), q(3.350, 1.200, 162, .228, .08, .010), q(3.368, 1.255, 150, .220, .07, .003), q(3.390, 1.282, 116, .208, .05, 0), q(3.415, 1.288, 92, .195, .03, 0)]], z2, ketupat(.054, .22, cx, .25), (0., .25), dx=.0065, dv=.007, punggung='Karpet_Alas')
        kepala(f'Jok_Belakang_{t}_Kepala', cx, 3.398, 1.268, .105, .110, .085, miring=-14); kotak(f'Rangka_Jok_Belakang_{t}', tuple(sorted((cx-.20, cx+.20))), (3.0, 3.32), (.70, .80), 'Plastik', .015)
def semua(): depan(); tengah(); belakang()
