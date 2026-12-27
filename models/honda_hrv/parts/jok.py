"""Jok HR-V RS e:HEV: kulit hitam berjahitan merah, bagian tengah berlubang halus, huruf RS timbul, sandaran kepala terpisah.
Tepi depan dudukan dari K0 dan K1, sandaran kepala depan dan belakang dari kaca belakang F7, bentuk kampuh dari gambar resmi Honda."""
import math
import bmesh, numpy as np
from .ruang import *
from . import kolong as _kl
kotak, pipa = _kl.datar(_kl.kotak), _kl.datar(_kl.pipa)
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
            if punggung != luar: bp = bmesh.new(); vp = {}; vv = lambda i, j: vp.setdefault((i, j), None) or vp.__setitem__((i, j), bp.verts.new(B(*SS[i][j-1]))) or vp[i, j]; [bp.faces.new((vv(i, j), vv(i, j+1), vv(i+1, j+1), vv(i+1, j))) for i in range(n-1) for j in range(6, 12)]; bmesh.ops.recalc_face_normals(bp, faces=bp.faces); new_obj(nama+'_Punggung', bp, punggung, sharp_angle=60, box_uv_scale=9.5)
            if tutup:
                for i in (0, n-1): K_ = [g(i, j) for j in range(m)]+W_[i][1:-1]; o = bm.verts.new(sum((v.co for v in K_), Vector())/len(K_)); [bm.faces.new((K_[a], K_[(a+1) % len(K_)], o)) for a in range(len(K_))]
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        new_obj(f'{nama}_{"Tengah" if mt == dalam else "Muka"}', bm, mt, sharp_angle=70, box_uv_scale=9.5)
    return G, N_, l, X_
def jahit_kolom(nama, G, N_, X_, x, i0, i1, mat='Jahitan_Merah'):
    """Jahitan membujur pada x tetap/fungsi baris."""
    P = [[np.interp(x(i) if callable(x) else x, X_[i], G[i, :, k]) for k in range(3)] for i in range(i0, i1)]; jahit(nama, P, N_[i0:i1], mat, w=.0013, p=.0055, jarak=.0085, t=.0010)
def kepala(nama, cx, s, z, w, h, t=.105, tiang=True, miring=3., kot=5., cip=.16):
    """Sandaran kepala: penampang samping lonjong (pusat s,z; tinggi h, tebal t) dilofting melintang dengan sisi membulat."""
    F = np.linspace(0, math.tau, 56, endpoint=False); m = math.radians(miring); sg = lambda q, k: np.sign(q)*np.abs(q)**k; R = []; J = []
    for u in np.r_[-1, -.995, -.98, -.95, -.90, -.82, np.linspace(-.7, .7, 9), .82, .90, .95, .98, .995, 1]:
        k = (1-abs(u)**kot)**(1/2.6); q = []; J.append(u)
        for f in F: a = t/2*sg(math.cos(f), .92)*(.05+.95*k); b = h/2*sg(math.sin(f), .80)*(.22+.78*k); x = cx+u*w*(1-cip*max(0, b/(h/2))**1.6-.05*max(0, -b/(h/2))**2); q.append((x, s+a*math.cos(m)-b*math.sin(m)*-1*-1, z+b*math.cos(m)+a*math.sin(m)))
        R.append(q)
    R = np.array(R); loft(nama, R, 'Kain_Sisi', tutup=True, ujung=(True, True), uv=9.5, sudut=65)
    for q, i in (('L', 7), ('R', -8)): P = np.vstack([R[i], R[i][:1]]); c = R[i].mean(0); N = P-c; jahit(f'{nama}_Jahitan_{q}', P, N/np.linalg.norm(N, axis=1)[:, None], 'Jahitan_Merah', w=.0012, p=.0050, jarak=.0080, t=.0009)
    if tiang:
        for d, q in ((-.05, 'A'), (.05, 'B')): bm = bmesh.new(); putar(bm, B(cx+d, s+.004, z-h/2-.06), (0, 0, 1), [(0, .0055), (.08, .0055)], 14); new_obj(f'{nama}_Tiang_{q}', bm, 'Plastik_Halus')
XJ = .372
_lr = lambda v: np.interp(v, (0, .15, .30, .40, .47, .53), (.186, .192, .200, .212, .226, .244))   # kampuh luar, makin ke atas makin ke tepi
def lapis(G, N, X, l, cx):
    """Titik permukaan jok pada (x, jarak v) beserta normalnya."""
    def f(x, v): i = np.interp(v, l, np.arange(len(l))); a = int(min(i, len(l)-2)); w = i-a; p = [np.array([np.interp(x, X[k], G[k, :, j]) for j in range(3)]) for k in (a, a+1)]; return p[0]*(1-w)+p[1]*w, N[a]
    return f
def depan():
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')):
        cx = sx*XJ; q = lambda s, z, a, w, tb, h: (s, z, a, cx-w, cx+w, tb, h, h); zn = lambda v, cx=cx: (lambda w: (cx-w, cx+w))(.172-.026*float(mulus((v-.12)/.40)))
        G, N, l, X = bantal(f'Jok_Depan_{t}_Dudukan', [q(.800, .440, 203, .205, .05, 0), q(.772, .492, 186, .222, .09, .001), q(.776, .540, 146, .235, .12, .003), q(.815, .570, 108, .245, .13, .008), q(.920, .572, 90, .252, .13, .020), q(1.05, .556, 83, .256, .13, .032), q(1.18, .540, 84, .254, .13, .034), q(1.30, .538, 92, .240, .12, .016)], zn, None, (.085, .585), dx=.0060, dv=.0062)
        for j, k in enumerate((0, 1)): jahit_kolom(f'Jok_Depan_{t}_Dudukan_Jahitan_{j+1}', G, N, X, lambda i, k=k: zn(l[i])[k]+(-1 if k == 0 else 1)*(.030+.020*float(mulus((l[i]-.10)/.25))), 14, len(l)-10)
        # sandaran: kampuh tengah melebar ke bahu lalu menutup di bawah sandaran kepala
        st = [q(1.232, .545, 154, .218, .15, .010), q(1.270, .640, 156, .242, .165, .032), q(1.312, .745, 157, .254, .160, .042), q(1.355, .850, 158, .256, .150, .042), q(1.396, .950, 159, .250, .135, .034), q(1.430, 1.035, 160, .232, .122, .020), q(1.457, 1.105, 161, .204, .110, .008), q(1.477, 1.160, 160, .172, .100, .002), q(1.496, 1.196, 146, .146, .080, 0), q(1.522, 1.214, 118, .120, .050, 0), q(1.552, 1.218, 92, .092, .030, 0)]
        L_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(st)[:, :2], axis=0), axis=1))]; vb, ve = .300, L_[7]+.010; vw, ww = (0, .12, .30, .44, .54, .60, ve-.045, ve-.018, ve-.005, ve), (.138, .148, .152, .152, .150, .146, .136, .122, .108, .094); wz = lambda v: np.interp(v, vw, ww); zs = lambda v, cx=cx: (cx-float(wz(v)), cx+float(wz(v)))
        def lekuk(x, v, cx=cx):
            d = np.abs(x-cx); g = lambda e, w=.0040: np.exp(-(e/w)**2); at = mulus((v-vb+.012)/.012)*mulus((ve-v+.004)/.012); samping = -.0050*g(d-wz(v))*at; luar = -.0034*g(d-_lr(v))*(v > .07)*(v < .475); tutup = -.0045*g(v-ve)*(d < .096); return samping+luar+tutup
        G, N, l, X = bantal(f'Jok_Depan_{t}_Sandaran', st, zs, None, (.0, vb), dx=.0060, dv=.0060, lekuk=lekuk); i0, i1 = 6, int(np.argmin(abs(l-ve)))
        for j, sg in enumerate((-1, 1)): jahit_kolom(f'Jok_Depan_{t}_Sandaran_Jahitan_{j+1}', G, N, X, lambda i, sg=sg: cx+sg*(float(wz(l[i]))+.0075), i0, i1)
        f = lapis(G, N, X, l, cx); P = [f(x, ve+.0070) for x in np.linspace(cx-.090, cx+.090, 26)]; jahit(f'Jok_Depan_{t}_Sandaran_Jahitan_3', [p[0]+p[1]*.0004 for p in P], [p[1] for p in P], 'Jahitan_Merah', w=.0013, p=.0055, jarak=.0085, t=.0010)
        for j, sg in enumerate((-1, 1)): vv = np.linspace(.09, .455, 56); P = [f(cx+sg*(float(_lr(v))+.0070), v) for v in vv]; jahit(f'Jok_Depan_{t}_Sandaran_Jahitan_{j+4}', [p[0]+p[1]*.0004 for p in P], [p[1] for p in P], 'Jahitan_Merah', w=.0013, p=.0055, jarak=.0085, t=.0010)
        vr = .515; from .lambang import _R, _S, _cc; from .bantu import cor; m_ = .074/137.; pf = lambda t_: _cc([((x-1709.5)*m_, (1084.-(y+(x-1709.5)*.055))*m_) for x, y in r(t_)]); XR = lambda a, b, h: (lambda p: B(*(p[0]+p[1]*(h-.0006))))(f(cx-a, vr+b))
        for hf, (Lr, lb) in zip('RS', (_R, _S)): bm = bmesh.new(); cor(bm, XR, bulat(pf(Lr), .0008, 3), [bulat(pf(q_), .0004, 2) for q_ in lb], -.002, .0020, 0., .0008); new_obj(f'Jok_Depan_{t}_Timbul_{hf}', bm, 'Kain_Sisi', sharp_angle=60)
        kepala(f'Jok_Depan_{t}_Kepala', cx, 1.528, 1.340, .119, .182, .118, miring=-12, kot=7., cip=.10)
        K = Bid((cx, 1.478, .80), -21.5); duri(f'Jok_Depan_{t}_Saku', K.X, bulat([(-.17, -.17), (.17, -.17), (.175, .13), (-.175, .13)], .025), 'Kain_Sisi', -.02, .008, .005, box=9.5)
        for d in (-.18, .18): u = 'AB'[d > 0]; kotak(f'Rel_Jok_{t}_{u}', tuple(sorted((cx+d-.020, cx+d+.020))), (.80, 1.32), (.268, .300), 'Besi_Gelap', .004); kotak(f'Rangka_Jok_{t}_{u}', tuple(sorted((cx+d-.014, cx+d+.014))), (.84, 1.28), (.292, .45), 'Plastik', .006)
        for sg, u in ((1, 'Luar'), (-1, 'Dalam')): xo = cx+sx*sg*.246; kotak(f'Penutup_Jok_{t}_{u}', tuple(sorted((xo-.010, xo+.012))), (.98 if sg > 0 else 1.12, 1.34), (.365, .475), 'Plastik', .008)
        # sakelar jok: pengemudi berpenggerak listrik 8 arah (dua tombol), penumpang tuas manual
        xo = cx+sx*.260; X_ = lambda a, b, h, xo=xo, sx=sx: B(xo+sx*h, 1.18+a, .430+b)
        if sx > 0: duri('Sakelar_Jok_Dudukan', X_, bulat([(-.115, -.007), (-.020, -.011), (-.018, .006), (-.110, .010)], .007), 'Plastik_Tombol', -.006, .012, .004); duri('Sakelar_Jok_Sandaran', X_, bulat([(.004, -.012), (.022, -.012), (.030, .038), (.012, .040)], .007), 'Plastik_Tombol', -.006, .012, .004)
        else: duri('Tuas_Jok', X_, bulat([(-.11, -.012), (.045, -.012), (.055, .012), (-.09, .010)], .008), 'Plastik_Halus', -.006, .014, .005); pipa('Tuas_Geser_Jok', [(cx-.18, .87, .285), (cx-.165, .770, .335), (cx+.165, .770, .335), (cx+.18, .87, .285)], .007, 'Besi_Gelap')
def belakang():
    """Bangku belakang (Ultra Seat) terbagi 60:40, tiga sandaran kepala, sandaran tangan tengah."""
    P0 = [(1.800, .430, 203, .05), (1.775, .490, 185, .09), (1.780, .545, 143, .10), (1.825, .575, 105, .11), (1.95, .572, 87, .11), (2.10, .550, 82, .11), (2.27, .532, 88, .09)]; W = (.590, .610, .622, .628, .622, .600, .575); S0 = [(2.210, .555, 156, .08), (2.252, .665, 158, .09), (2.296, .780, 159, .09), (2.338, .890, 160, .09), (2.374, .985, 160, .09), (2.400, 1.055, 158, .08), (2.420, 1.105, 146, .06), (2.446, 1.130, 120, .045), (2.480, 1.138, 95, .03)]
    lu = lambda z: interp(z, (.555, .78, .95, 1.06, 1.138), (.575, .600, .612, .590, .545)); L_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(S0)[:, :2], axis=0), axis=1))]; vt = L_[5]+.004; zd = lambda v: (.150, .455); zb = lambda v: (.140, .445-.030*float(mulus((v-.25)/.25)))
    for sx, t in ((1, 'Kanan'), (-1, 'Kiri')):
        f = (lambda a, b: (a, b)) if sx > 0 else (lambda a, b: (-b, -a)); h = (lambda k: (0, k)) if sx > 0 else (lambda k: (k, 0)); r_ = (1, 0) if sx > 0 else (0, 1)
        G, N, l, X = bantal(f'Jok_Belakang_{t}_Dudukan', [(s, z, a, *f(0., w), tb, *h(.014 if i > 2 else 0)) for i, ((s, z, a, tb), w) in enumerate(zip(P0, W))], lambda v: f(*zd(v)), None, (.10, 9.), dx=.0075, dv=.0075, rata=r_)
        for j, k in enumerate((0, 1)): jahit_kolom(f'Jok_Belakang_{t}_Dudukan_Jahitan_{j+1}', G, N, X, lambda i, k=k: f(*zd(l[i]))[k]+(-.007 if k == 0 else .007), 13, len(l)-14)
        hl = (0, .008, .016, .020, .016, .008, 0, 0, 0); G, N, l, X = bantal(f'Jok_Belakang_{t}_Sandaran', [(s, z, a, *f(0., lu(z)), tb, *h(k)) for (s, z, a, tb), k in zip(S0, hl)], lambda v: f(*zb(v)), None, (0., vt), dx=.0070, dv=.0070, punggung='Karpet_Alas', rata=r_)
        for j, k in enumerate((0, 1)): jahit_kolom(f'Jok_Belakang_{t}_Sandaran_Jahitan_{j+1}', G, N, X, lambda i, k=k: f(*zb(l[i]))[k]+(-.007 if k == 0 else .007), 10, int(np.argmin(abs(l-vt))))
        kepala(f'Jok_Belakang_{t}_Kepala', sx*.345, 2.418, 1.215, .128, .150, .090, miring=-14, kot=9., cip=.10)
        for i, d in enumerate((.18, .47)): K = Bid((sx*d, 2.212, .575), 22.); knop(f'Isofix_{t}_{i+1}', K.X, 0, 0, .0085, .010, 'Krom_Satin', 24)
    kepala('Jok_Belakang_Tengah_Kepala', 0, 2.424, 1.190, .105, .120, .070, miring=-14, kot=9., cip=.10)
    # sandaran tangan lipat di tengah bangku belakang
    K = Bid((0, 2.306, .800), -21.); duri('Sandaran_Belakang', lambda a, b, h: B(a, 2.306+(b*.375)-h*.93, .800+b*.927+h*.36), bulat([(-.100, -.185), (.100, -.185), (.100, .165), (-.100, .165)], .022, 6), 'Kain_Sisi', -.05, .022, .012, box=9.5); strip('Sandaran_Belakang_Tali', [(0, 2.306+.150*.375-.0215, .800+.150*.927+.0080), (0, 2.306+.176*.375-.0215, .800+.176*.927+.0080)], .022, .002, 'Kain_Sisi', (0, -.93, .36))
    kotak('Rangka_Jok_Belakang', (-.56, .56), (1.86, 2.15), (.40, .48), 'Plastik', .02)
    for i, (x, s) in enumerate(((.115, 2.180), (.070, 2.177), (-.115, 2.180), (-.070, 2.177))): D = lambda a, b, h, x=x, s=s: B(x+a, s+b, .545+h); duri(f'Gesper_Belakang_{i+1}', D, bulat([(-.0125, -.026), (.0125, -.026), (.0125, .018), (-.0125, .018)], .004), 'Plastik_Halus', -.012, .016, .003); duri(f'Gesper_Belakang_{i+1}_Tombol', D, bulat([(-.0085, -.020), (.0085, -.020), (.0085, -.004), (-.0085, -.004)], .002), 'Tombol_Gesper', .010, .0172, .0010)
def semua(): depan(); belakang()
