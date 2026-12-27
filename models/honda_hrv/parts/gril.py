"""Gril RS: bingkai hitam segi delapan, lima baris potongan krom trapesium berselang trapesium hitam berongga, emblem H biru, RS. Kisi diukur di F6: baris 43,7 mm, langkah 117 mm."""
from .bentuk import *
from .dasar import _dalam, halusi, rapat
from .tempel import *
from .alat import _luas, _geser, bulat
from .tambal import loft
from .bantu import cor
from .common import new_obj
from .lambang import lambang_h, emblem_rs, _cc
HK, HP = 'Hitam_Kilap', 'Plastik_Halus'
def _s(a, b): a = np.abs(a); return np.interp(b, [.58, .64, .683, .730, .775, .820, .850], [-.9035, -.9020, -.9060, -.9025, -.9000, -.8930, -.8860])+.17*a**2+.25*a**4   # muka kisi: F3 x F6, sisa 1-4 px
def Xg(a, b, n=0.): return Vector((a, HALF_WB-(float(_s(a, b))-n), b))
Xk = lambda a, b, n=0.: Xg(-a, b, n)                                                    # a ke kanan pembaca = kiri mobil
DALAM = [(0, .8300), (.300, .8310), (.366, .8325), (.386, .8280), (.400, .8180), (.460, .7720), (.4625, .7600), (.4540, .7000), (.4400, .6330), (.4300, .6140), (.4120, .6060), (.300, .6030), (0, .6015)]
_pn = lambda q: _cc([tuple(p) for p in q]+[(-a, b) for a, b in q[::-1] if a > 1e-6])
def _massa(nama, isi, mat, h=.02):
    """isi: (luar, lubang, t0, t1, r, miring) digabung jadi satu benda; miring = (z tengah, tangen) menengadahkan muka."""
    bm = bmesh.new()
    for L, lb, t0, t1, rr, m in isi:
        X = (lambda a, b, n, m=m: Xg(a, b, n+(m[0]-b)*m[1]*(n > t0+1e-6))) if m else Xg
        cor(bm, X, rapat(_cc(L), h), [rapat(_cc(q), h) for q in lb], t0, t1, 0, rr)
    return new_obj(nama, bm, mat, sharp_angle=35)
def _pot(q, tepi):
    """Potong poligon cembung dengan bingkai dalam (cembung)."""
    P_ = np.array(q, float); E = np.array(tepi)
    for a, b in zip(E, np.roll(E, -1, 0)):
        n = np.array([-(b-a)[1], (b-a)[0]]); d = (P_-a)@n; o = []
        for i in range(len(P_)):
            j = (i+1) % len(P_)
            if d[i] >= 0: o.append(P_[i])
            if d[i]*d[j] < 0: o.append(P_[i]+(P_[j]-P_[i])*d[i]/(d[i]-d[j]))
        if len(o) < 3: return None
        P_ = np.array(o)
    k = [p for i, p in enumerate(P_) if np.linalg.norm(p-P_[i-1]) > .0012]; return k if len(k) > 2 and abs(_luas(k)) > 1.2e-4 else None
def kisi():
    tepi = _geser(_pn(DALAM), .0035); K, H, D = [], [], []; pel = [(-.076, .690), (.076, .690), (.080, .705), (.080, .800), (.070, .816), (-.070, .816), (-.080, .800), (-.080, .705)]; e0 = np.array(pel)
    dipelat = lambda q: np.all((np.abs(np.array(q)[:, 0]) < .077) & (np.array(q)[:, 1] > .690))
    for i, (zt, off) in enumerate(((.8165, .5), (.7705, 0), (.7270, .5), (.6835, 0), (.6410, .5))):
        ln = .1172 if i else .1185; h = .0245
        for j in range(-5, 6):
            c = (j+off)*ln; a, b = .0350, .0160
            q = _pot([(c-b, zt-h), (c+b, zt-h), (c+a, zt), (c-a, zt)], tepi)
            if q and not dipelat(q) and abs(_luas(q)) > .80*h*(a+b): K.append((bulat(_cc(q), .0012, 2), [], -.034, -.0040, .0009, (zt-h/2, .22)))
            m = c+ln/2; zb = zt-h+.0005; q = _pot([(m-.0400, zb-.0035), (m+.0400, zb-.0035), (m+.0225, zt+.0015), (m-.0225, zt+.0015)], tepi)
            if q and not dipelat(q):
                L = bulat(_cc(q), .0020, 2); H.append((L, [_geser(_cc(q), .0052)], -.022, -.0062, .0012, None)); D.append((_geser(_cc(q), .0040), [], -.030, -.0225, .0003, None))
            if i < 4:                                                                     # rusuk miring di bawah tiap potongan krom
                for s in (-1, 1):
                    p0, p1 = np.array([c+s*.0165, zt-h-.0015]), np.array([c+s*.0055, zt-.0425]); d = (p1-p0)/np.linalg.norm(p1-p0); n = np.array([-d[1], d[0]])*.0011; q = _pot([tuple(p0-n), tuple(p1-n), tuple(p1+n), tuple(p0+n)], tepi) if 0 else [tuple(p0-n), tuple(p1-n), tuple(p1+n), tuple(p0+n)]
                    if _dalam(np.array(q), [np.array(tepi)]).all() and not dipelat(q): H.append((q, [], -.030, -.0100, .0004, None))
    _massa('Gril_Krom', K, 'Krom'); _massa('Gril_Rangka', H, 'Gril_Satin'); _massa('Gril_Rongga', D, 'Gelap')
    # palang mendatar gelap di antara baris + latar
    B = []
    for z in (.7830, .7395, .6960, .6525): x = float(np.interp(z, [.603, .633, .700, .760, .772, .818], [.40, .438, .452, .460, .458, .400]))-.002; B.append(([(-x, z-.0055), (x, z-.0055), (x, z+.0055), (-x, z+.0055)], [], -.045, -.0145, .0010, None))
    _massa('Gril_Palang', B, HK, .04); _massa('Gril_Latar', [(_geser(_pn(DALAM), -.004), [], -.062, -.052, .0005, None)], 'Gelap', .06)
def bingkai():
    """Bingkai hitam kilap: bibir luar menempel cat, muka miring ke dalam, bibir dalam."""
    i = dekat(GRI, (.497, -.855, .735)); g = GRI[:i+1]; g = g[g[:, 0] >= -1e-6]; g = np.vstack([[0, g[0, 1], g[0, 2]], g[g[:, 0] > .01]]); at = P((.4925, -.8375, .7640), (.4550, -.8410, .8040), (.4120, -.8340, .8430), (.3950, -.8360, .8495)); nk = NOS[::-1]-[0, 0, .0035]; nk = nk[nk[:, 0] < .370]; nk[-1, 0] = 0
    L = np.vstack([g, at, nk]); n = 170; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]; t = np.sort(np.r_[np.linspace(0, l[-1], n-3), l[len(g):len(g)+3]]); L3 = np.c_[[np.interp(t, l, L[:, k]) for k in range(3)]].T; A = L3[:, [0, 2]]
    d = np.array(DALAM)[::-1]; dd = d
    # pasangkan tiap titik luar ke tepi dalam searah pusat
    c = np.array([0, .72]); D = np.zeros_like(A)
    for k, a in enumerate(A):
        u = a-c; best = None
        for p, q in zip(dd, dd[1:]):
            M = np.array([u, -(q-p)]).T
            if abs(np.linalg.det(M)) < 1e-9: continue
            s, w = np.linalg.solve(M, p-c)
            if s > 0 and -1e-6 <= w <= 1+1e-6: best = c+u*s
        D[k] = best if best is not None else dd[np.linalg.norm(dd-a, axis=1).argmin()]
    for _ in range(1): D[1:-1] = (D[:-2]+2*D[1:-1]+D[2:])/4
    W_ = lambda f, nn: np.array([(lambda v: (v.x, HALF_WB-v.y, v.z))(Xg(*(a*(1-f)+b*f), nn)) for a, b in zip(A, D)])*[1, 1, 1]+np.c_[np.zeros(n), (L3[:, 1]-_s(A[:, 0], A[:, 1]))*max(0, 1-f*1.3), np.zeros(n)]
    loft('Gril_Bingkai', [W_(-.02, -.030), W_(.0, -.0050), W_(.03, -.0015), W_(.10, .0002), W_(.17, -.0008), W_(.55, -.0060), W_(.86, -.0085), W_(.92, -.0070), W_(.98, -.0082), W_(1., -.0110), W_(1.01, -.050)], HK, cermin=True, sudut=35)
    b = np.vstack([NOS]); loft('Gril_Bibir_Atas', [b+[0, .030, .004], b+[0, .004, -.0010], b+[0, .0005, -.0030], b+[0, .0030, -.0055], b+[0, .030, -.0060]], HK, cermin=True, sudut=40)
def emblem():
    pel = [(-.050, .6890), (.050, .6890), (.066, .6945), (.0735, .7070), (.0790, .7500), (.0800, .7950), (.0740, .8130), (.0600, .8260), (.0480, .8300), (-.0480, .8300), (-.0600, .8260), (-.0740, .8130), (-.0800, .7900), (-.0790, .7500), (-.0735, .7060), (-.066, .6935)]
    _massa('Gril_Emblem_Pelat', [(bulat(pel, .010, 4), [], -.030, .0165, .0060, None)], HK, .012); lambang_h('Emblem_H_Depan', lambda a, b, n: Xk(a, .7590+b, .0165+n), .1330); emblem_rs('Emblem_RS_Depan', lambda a, b, n: Xk(.3560+a, .7335+b, .0040+n), .1085)
def semua(): kisi(); bingkai(); emblem()
