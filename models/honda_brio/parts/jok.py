"""Jok Brio RS: jok depan bersandaran kepala menyatu, bangku belakang satu badan dengan dua sandaran kepala kecil. Bentuk dari foto K3, letak dudukan dari K0 dan K1."""
import math
import bmesh, numpy as np
from .ruang import *
from .kolong import kotak, pipa
from mathutils import Vector
NM = lambda a: np.array([0, math.cos(math.radians(a)), math.sin(math.radians(a))])
def rusuk(p=.0105, d=.0011): return lambda x, v: -d*(.5+.5*np.cos(x/p*math.tau))**2
def _sisi_jok(Q, G, N_):
    """Titik sisi membulat dan punggung tiap baris, dari tepi kanan muka memutar ke tepi kiri."""
    O = []; ks = (.08, .22, .40, .60, .78, .91)
    for i, (s, z, a, xa, xb, t, hl, hr) in enumerate(Q):
        N = N_[i]; P = lambda x, k: np.array([x, s, z])+N*k; r0, r1 = (G[i, -1]-[0, s, z])@N, (G[i, 0]-[0, s, z])@N; d = min(.045, (xb-xa)*.2); bg = min(.010, t*.08); si = lambda x, r, sg: [P(x+sg*(bg*math.sin(math.pi*min(1, k*1.05))-d*.55*max(0, (k-.55)/.45)**2.2), r-(t+r)*k) for k in ks]; O.append(si(xb, r0, 1)+[P(xb-d*1.1, -t*.99), P(xb-d*2, -t*1.02), P((xa+xb)/2, -t*1.03), P(xa+d*2, -t*1.02), P(xa+d*1.1, -t*.99)]+si(xa, r1, -1)[::-1])
    return O
def bantal(nama, st, hitam=None, pola=None, vh=None, dx=.0050, dv=.0056, tepi=.13, luar='Kain_Sisi', punggung='Kain_Sisi', tutup=True, alur=(), dalam='Kain', rata=(0, 0), lekuk=None):
    """st = [(s, z, sudut normal, x kiri, x kanan, tebal, naik kiri, naik kanan)]; hitam(v) = (xa, xb) batas zona tengah, vh = (v0, v1) panjang zona hitam; kolom dan baris jatuh tepat di batas zona."""
    st = np.array(st, float); S = halusi(st[:, :3]*[1, 1, .001], 240); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(st[:, :2], axis=0), axis=1))]; l0 = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S[:, :2], axis=0), axis=1))]; k_ = L[-1]/l0[-1]; hz = hitam or (lambda v, c=(st[:, 3]+st[:, 4]).mean()/2, w=(st[:, 4]-st[:, 3]).mean(): (c-w*.3, c+w*.3))
    vb = [0, L[-1]] if not vh else sorted({0, max(0, vh[0]), min(L[-1], vh[1]), L[-1]}); l = np.concatenate([np.linspace(a, b, max(3, int((b-a)/dv)+1))[(i > 0):] for i, (a, b) in enumerate(zip(vb, vb[1:]))]); n = len(l); ha = np.interp(l, L, st[:, 2]); wd = lambda y: np.convolve(np.pad(y, 6, 'edge'), np.hanning(13)/np.hanning(13).sum(), 'valid')
    fk = lambda k: wd(np.interp(l, L, st[:, k])); Q = np.stack([np.interp(l, l0*k_, S[:, 0]), np.interp(l, l0*k_, S[:, 1])]+[fk(k) for k in range(2, 8)], 1); lb = (Q[:, 4]-Q[:, 3]).max(); G, N_, X_ = [], [], []
    b0 = np.array([hz(v) for v in l]); nc = max(9, int((b0[:, 1]-b0[:, 0]).max()/dx)); nl = max(7, int((b0[:, 0]-Q[:, 3]).max()/dx*.6)); nr = max(7, int((Q[:, 4]-b0[:, 1]).max()/dx*.6)); ul = 1-(1-np.linspace(0, 1, nl+1))**.62; ul = np.linspace(0, 1, nl+1)**1.35; ur = 1-np.linspace(1, 0, nr+1)**1.35
    for (s, z, a, xa, xb, t, hl, hr), b in zip(Q, b0):
        x = np.r_[xa+(b[0]-xa)*ul, b[0]+(b[1]-b[0])*np.linspace(0, 1, nc+1)[1:], b[1]+(xb-b[1])*ur[1:]]; N = NM(a); W_ = xb-xa; e = np.minimum(x-xa+9*rata[0], xb-x+9*rata[1]); yl = np.clip((b[0]-x)/max(b[0]-xa, .02), 0, 1); yr = np.clip((x-b[1])/max(xb-b[1], .02), 0, 1); y = hl*mulus(yl*1.5)+hr*mulus(yr*1.5); R_ = min(tepi*W_/.5, .06); y = y-(t*.42+max(hl, hr)*.4)*np.maximum(0, 1-e/R_)**2.4; G.append(np.c_[x, np.full(len(x), s), np.full(len(x), z)]+N*y[:, None]); N_.append(N); X_.append(x)
    G, X_, N_ = np.array(G), np.array(X_), np.array(N_); m = X_.shape[1]; V = np.repeat(l[:, None], m, 1); h = np.zeros_like(X_); H = np.zeros_like(X_, bool)
    if vh:
        i0, i1 = (int(np.argmin(abs(l-v))) for v in vh); H[i0:i1+1, nl:nl+nc+1] = True; t_ = np.clip(np.minimum(l-vh[0], vh[1]-l)/.01+1, 0, 1)[:, None]; h -= .0045*np.exp(-(np.minimum(abs(X_-b0[:, :1]), abs(X_-b0[:, 1:]))/.0045)**2)*t_
        if pola: h += np.where(H, pola(X_, V), 0)
        for v in vh:
            if .02 < v < L[-1]-.03: h -= .0045*np.exp(-((V-v)/.0045)**2)*H.any(0)
    for x0, x1, v in alur: h -= .005*np.exp(-((V-v)/.004)**2)*((X_ > x0) & (X_ < x1))
    if lekuk is not None: h = h+lekuk(X_, V)
    G = G+h[..., None]*N_[:, None]; fh = H[:-1, :-1] & H[1:, 1:]
    SS = _sisi_jok(Q, G, N_)
    for mt, F in ((luar, ~fh), (dalam, fh)):
        if not F.any(): continue
        bm = bmesh.new(); C = {}; g = lambda i, j: C.setdefault((i, j), None) or C.__setitem__((i, j), bm.verts.new(B(*G[i, j]))) or C[i, j]; [bm.faces.new((g(i, j), g(i, j+1), g(i+1, j+1), g(i+1, j))) for i, j in np.argwhere(F)]; bm.normal_update(); q = sum((f.normal for f in bm.faces), Vector()); nn = N_.mean(0)
        if q.dot(Vector((0, -nn[1], nn[2]))) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        if mt == luar:
            W_ = [[g(i, m-1)]+[bm.verts.new(B(*p)) for p in r]+[g(i, 0)] for i, r in enumerate(SS)]; [bm.faces.new((W_[i][j], W_[i][j+1], W_[i+1][j+1], W_[i+1][j])) for i in range(n-1) for j in range(len(W_[0])-1) if punggung == luar or not 6 <= j <= 11]
            if punggung != luar: bp = bmesh.new(); vp = {}; vv = lambda i, j: vp.setdefault((i, j), None) or vp.__setitem__((i, j), bp.verts.new(B(*SS[i][j-1]))) or vp[i, j]; [bp.faces.new((vv(i, j), vv(i, j+1), vv(i+1, j+1), vv(i+1, j))) for i in range(n-1) for j in range(6, 12)]; bmesh.ops.recalc_face_normals(bp, faces=bp.faces); new_obj(nama+'_Punggung', bp, punggung, sharp_angle=60, box_uv_scale=6.25)
            if tutup:
                for i in (0, n-1): K_ = [g(i, j) for j in range(m)]+W_[i][1:-1]; o = bm.verts.new(sum((v.co for v in K_), Vector())/len(K_)); [bm.faces.new((K_[a], K_[(a+1) % len(K_)], o)) for a in range(len(K_))]
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        new_obj(f'{nama}_{"Tengah" if mt == dalam else "Muka"}', bm, mt, sharp_angle=70, box_uv_scale=6.25)
    return G, N_, l, X_
def jahit_kolom(nama, G, N_, X_, x, i0, i1, mat='Jahitan_Oranye'):
    """Jahitan membujur pada x tetap/fungsi baris."""
    P = [[np.interp(x(i) if callable(x) else x, X_[i], G[i, :, k]) for k in range(3)] for i in range(i0, i1)]; jahit(nama, P, N_[i0:i1], mat, w=.0013, p=.0055, jarak=.0085, t=.0010)
def kepala(nama, cx, s, z, w, h, t=.105, tiang=True, miring=3., kot=5., cip=.16):
    """Sandaran kepala: penampang samping lonjong (pusat s,z; tinggi h, tebal t) dilofting melintang dengan sisi membulat."""
    F = np.linspace(0, math.tau, 56, endpoint=False); m = math.radians(miring); sg = lambda q, k: np.sign(q)*np.abs(q)**k; R = []; J = []
    for u in np.r_[-1, -.995, -.98, -.95, -.90, -.82, np.linspace(-.7, .7, 9), .82, .90, .95, .98, .995, 1]:
        k = (1-abs(u)**kot)**(1/2.6); q = []; J.append(u)
        for f in F: a = t/2*sg(math.cos(f), .92)*(.05+.95*k); b = h/2*sg(math.sin(f), .80)*(.22+.78*k); x = cx+u*w*(1-cip*max(0, b/(h/2))**1.6-.05*max(0, -b/(h/2))**2); q.append((x, s+a*math.cos(m)-b*math.sin(m)*-1*-1, z+b*math.cos(m)+a*math.sin(m)))
        R.append(q)
    R = np.array(R); loft(nama, R, 'Kain_Sisi', tutup=True, ujung=(True, True), uv=6.25, sudut=65)
    for q, i in (('L', 5), ('R', -6)): P = np.vstack([R[i], R[i][:1]]); c = R[i].mean(0); N = P-c; jahit(f'{nama}_Jahitan_{q}', P, N/np.linalg.norm(N, axis=1)[:, None], 'Jahitan', w=.0013, p=.0050, jarak=.0080, t=.0009)
    if tiang:
        for d, q in ((-.05, 'A'), (.05, 'B')): bm = bmesh.new(); putar(bm, B(cx+d, s+.004, z-h/2-.06), (0, 0, 1), [(0, .0055), (.08, .0055)], 14); new_obj(f'{nama}_Tiang_{q}', bm, 'Plastik_Halus')
def depan():
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')):
        cx = sx*.340; q = lambda s, z, a, w, tb, h: (s-.015, z, a, cx-w, cx+w, tb, h, h); zn = lambda v, cx=cx: (lambda w: (cx-w, cx+w))(.158-.020*float(mulus((v-.10)/.45)))
        G, N, l, X = bantal(f'Jok_Depan_{t}_Dudukan', [q(.925, .455, 203, .205, .05, 0), q(.898, .505, 184, .222, .09, .002), q(.902, .556, 142, .232, .12, .004), q(.945, .584, 105, .240, .13, .010), q(1.05, .582, 88, .250, .13, .024), q(1.18, .562, 82, .254, .13, .032), q(1.30, .545, 84, .250, .13, .028), q(1.42, .545, 92, .236, .12, .012)], zn, None, (.105, .60), dx=.0060, dv=.0062)
        for j, k in enumerate((0, 1)): jahit_kolom(f'Jok_Depan_{t}_Dudukan_Jahitan_{j+1}', G, N, X, lambda i, k=k: zn(l[i])[k]+(-.007 if k == 0 else .007), 18, len(l)-12, 'Jahitan_Oranye')
        # sandaran: bahu melandai ke kepala yang mengecil; jahitan melengkung di pangkal kepala dan setinggi bahu
        st = [q(1.372, .548, 154, .218, .15, .010), q(1.412, .640, 156, .240, .165, .030), q(1.450, .735, 157, .252, .160, .040), q(1.490, .835, 158, .256, .145, .040), q(1.528, .930, 159, .252, .130, .032), q(1.553, .995, 160, .236, .118, .018), q(1.574, 1.050, 161, .194, .108, .006), q(1.590, 1.092, 162, .160, .102, .002), q(1.612, 1.150, 163, .143, .098, .0), q(1.630, 1.200, 160, .130, .088, 0), q(1.645, 1.238, 150, .114, .070, 0), q(1.662, 1.262, 128, .090, .050, 0), q(1.692, 1.272, 95, .062, .030, 0)]
        L_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(st)[:, :2], axis=0), axis=1))]; vk, vs = L_[5]+.018, L_[4]-.015; zs = lambda v, cx=cx: (lambda w: (cx-w, cx+w))(float(np.interp(v, (0, .15, vs, vs+.04, vk), (.138, .156, .160, .146, .106))))
        def lekuk(x, v, cx=cx):
            a = np.abs(x-cx); g = lambda d, w=.0042: np.exp(-(d/w)**2); w = np.interp(v, (0, .15, vs, vs+.04, vk), (.138, .156, .160, .146, .106)); bahu = g(v-(vs+.05*mulus((a-.15)/.10)))*(a > w); kp = vk+.055*mulus((a-.10)/.075); leher = g(v-kp)*(a > .10); lipat = .016*np.exp(-((v-kp-.012)/.030)**2)*mulus((a-.05)/.06)
            return -.0052*np.maximum(bahu, leher)-lipat*.35
        G, N, l, X = bantal(f'Jok_Depan_{t}_Sandaran', st, zs, lambda x, v: -.0052*np.exp(-((v-vs-.006*(1-((x-cx)/.15)**2))/.0042)**2), (.0, vk), dx=.0060, dv=.0060, lekuk=lekuk)
        K = Bid((cx, 1.618, .80), -13.6); duri(f'Jok_Depan_{t}_Saku', K.X, bulat([(-.16, -.15), (.16, -.15), (.165, .11), (-.165, .11)], .025), 'Kain_Sisi', -.02, .008, .005, box=6.25)
        for d in (-.17, .17): u = 'AB'[d > 0]; kotak(f'Rel_Jok_{t}_{u}', tuple(sorted((cx+d-.020, cx+d+.020))), (.92, 1.42), (.228, .262), 'Besi_Gelap', .004); kotak(f'Rangka_Jok_{t}_{u}', tuple(sorted((cx+d-.014, cx+d+.014))), (.96, 1.40), (.255, .46), 'Plastik', .006)
        for sg, u in ((1, 'Luar'), (-1, 'Dalam')): xo = cx+sx*sg*.243; kotak(f'Penutup_Jok_{t}_{u}', tuple(sorted((xo-.010, xo+.012))), (1.10 if sg > 0 else 1.24, 1.46), (.375, .485), 'Plastik', .008)
        xo = cx+sx*.257; X_ = lambda a, b, h, xo=xo, sx=sx: B(xo+sx*h, 1.33+a, .455+b); duri(f'Tuas_Jok_{t}', X_, bulat([(-.11, -.012), (.045, -.012), (.055, .012), (-.09, .010)], .008), 'Plastik_Halus', -.006, .014, .005)
        if sx > 0: duri('Tuas_Jok_Tinggi', X_, bulat([(-.215, .008), (-.13, .002), (-.13, .024), (-.205, .030)], .008), 'Plastik_Halus', -.006, .016, .005)
        pipa(f'Tuas_Geser_Jok_{t}', [(cx-.10, .99, .262), (cx-.10, .925, .275), (cx+.10, .925, .275), (cx+.10, .99, .262)], .007, 'Besi_Gelap')
def belakang():
    """Bangku satu badan (dua paruh bertemu rata di tengah)."""
    P0 = [(1.865, .420, 203, .05), (1.842, .475, 183, .09), (1.848, .530, 140, .10), (1.895, .560, 103, .11), (2.02, .556, 86, .11), (2.17, .535, 82, .11), (2.32, .520, 88, .09)]; W = (.575, .595, .605, .610, .600, .575, .555); S0 = [(2.262, .545, 158, .08), (2.300, .650, 160, .09), (2.340, .760, 161, .09), (2.375, .860, 162, .09), (2.405, .945, 161, .08), (2.425, .995, 150, .07), (2.448, 1.020, 122, .05), (2.480, 1.028, 95, .03)]
    lu = lambda z: interp(z, (.545, .76, .90, 1.0, 1.028), (.565, .590, .610, .600, .570)); L_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(S0)[:, :2], axis=0), axis=1))]; vt = L_[4]+.012; rb = .085; bl_ = lambda v: rb*(1-math.sqrt(max(0, 1-max(0, 1-max(vt-v, 0)/rb)**2))); zb = lambda v: (.170+.012*float(mulus((v-.1)/.3))+bl_(v), .480-.075*float(mulus((v-.22)/.22))-bl_(v)); zd = lambda v: (.160, .478)
    for sx, t in ((1, 'Kanan'), (-1, 'Kiri')):
        f = (lambda a, b: (a, b)) if sx > 0 else (lambda a, b: (-b, -a)); h = (lambda k: (0, k)) if sx > 0 else (lambda k: (k, 0)); r_ = (1, 0) if sx > 0 else (0, 1)
        bantal(f'Jok_Belakang_{t}_Dudukan', [(s, z, a, *f(0., w), tb, *h(.016 if i > 2 else 0)) for i, ((s, z, a, tb), w) in enumerate(zip(P0, W))], lambda v: f(*zd(v)), None, (.12, 9.), dx=.0075, dv=.0075, rata=r_); hl = (0, .008, .016, .018, .012, .004, 0, 0)
        G, N, l, X = bantal(f'Jok_Belakang_{t}_Sandaran', [(s, z, a, *f(0., lu(z)), tb, *h(k)) for (s, z, a, tb), k in zip(S0, hl)], lambda v: f(*zb(v)), None, (0., vt), dx=.0070, dv=.0070, punggung='Karpet_Alas', rata=r_)
        kepala(f'Jok_Belakang_{t}_Kepala', sx*.325, 2.440, 1.090, .122, .112, .080, miring=-12, kot=9., cip=.10)
        for i, d in enumerate((.18, .47)): K = Bid((sx*d, 2.262, .565), 20.); knop(f'Isofix_{t}_{i+1}', K.X, 0, 0, .0085, .010, 'Krom_Satin', 24)
    kotak('Rangka_Jok_Belakang', (-.55, .55), (1.92, 2.20), (.40, .47), 'Plastik', .02)
    for i, (x, s) in enumerate(((.115, 2.225), (.070, 2.222), (-.115, 2.225), (-.070, 2.222))): D = lambda a, b, h, x=x, s=s: B(x+a, s+b, .530+h); duri(f'Gesper_Belakang_{i+1}', D, bulat([(-.0125, -.026), (.0125, -.026), (.0125, .018), (-.0125, .018)], .004), 'Plastik_Halus', -.012, .016, .003); duri(f'Gesper_Belakang_{i+1}_Tombol', D, bulat([(-.0085, -.020), (.0085, -.020), (.0085, -.004), (-.0085, -.004)], .002), 'Tombol_Gesper', .010, .0172, .0010)
def semua(): depan(); belakang()
