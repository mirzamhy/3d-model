"""Buntut BeAT: jok, begel, tutup buntut, lampu belakang (sein bening + merah), bawah buntut, spakbor belakang, pelat."""
import math
import bmesh, numpy as np
from mathutils import Matrix, Vector
from . import common
from .common import B, new_obj, HALF_WB
from .bodi_depan import siapkan
from .tambal import panel, pot, garis as g, sambung, tS, halus, contoh, ubah, sub, L, loft
from .alat import baut, bulat
from .bantu import cor, papan, sisi
A3 = lambda *p: np.array(p, float)
def jok():
    ats = np.vstack([tS('S3', [(600,157),(700,157),(900,173),(1100,195)], 0.), tS('S4', [(0,113),(100,125),(200,148),(320,165),(440,185),(560,205),(650,212),(760,217),(850,243),(920,300),(970,375),(1000,440),(1010,478)], 0.)]); bwh = tS('S4', [(0,222),(100,262),(200,310),(400,375),(560,425),(800,503),(945,543)], .11)
    i = np.argsort(ats[:, 1]); j = np.argsort(bwh[:, 1]); zt = lambda s: np.interp(s, ats[i, 1], ats[i, 2]); s0 = ats[:, 1].min(); zb = lambda s: np.interp(s, np.r_[s0, bwh[j, 1], 1.30], np.r_[bwh[j, 2][0]+.012, bwh[j, 2], .800-.020])
    w = lambda s: np.interp(s, [s0, s0+.003, s0+.012, s0+.030, .645, .71, .85, 1.0, 1.15, 1.25, 1.30, 1.325, 1.34], [.034, .050, .064, .082, .101, .116, .120, .114, .104, .092, .070, .044, .006])
    S = np.r_[s0+np.linspace(0, 1, 14)**2*.05, np.linspace(s0+.06, 1.28, 56), 1.28+.06*np.sin(np.linspace(0, math.pi/2, 12))[1:]]; R = []
    tt = np.convolve(np.pad([zt(s) for s in np.linspace(s0, 1.34, 200)], 4, 'edge'), np.ones(9)/9, 'valid'); Zt = lambda s: np.interp(s, np.linspace(s0, 1.34, 200), tt)
    for s in S:
        a, b, ww = Zt(s)-.0055*min(1., (s-s0)/.05), zb(s), w(s); e = max(0., (s-1.28)/.06); a = a-.035*(1-math.sqrt(max(0., 1-e*e))); a = max(a, b+.004); r = []
        for t in np.linspace(-1, 1, 41):
            th = (1-abs(t))*math.pi/2; x = ww*math.copysign(math.cos(th)**.62, t) if abs(t) > 1e-9 else 0.; z = b+(a-b)*math.sin(th)**.78; r.append((x*(1-.05*(1-math.sin(th))**4), s, z))
        R.append(r)
    loft('Jok', R, 'Jok_Hitam', uv=30., sudut=60, ujung=(True, True)); d = [[(x*.985, s, z-.002) for x, s, z in (r[0], r[10], r[20], r[30], r[40])] for r in R]; dd = [[(p[0], p[1], r[0][2]+.001) for p in q] for q, r in zip(d, R)]; loft('Jok_Alas', dd, 'Plastik', sudut=60)
def begel():
    """Begel menyempit ke belakang (huruf A): muka lebar miring dari tepi luar bawah ke tepi lubang, lalu dinding dalam turun ke bawah."""
    from .garis import hitung
    G = hitung(['bgl_dlm', 'bgl_luar']); I, O = halus(G['bgl_dlm'], 200), halus(G['bgl_luar'], 200); e1, e2 = I[-1], O[-1]; O = O[O[:, 1] < e2[1]-.030]; I = I[I[:, 1] < e1[1]-.022]
    I = halus(np.vstack([I[::12], [e1+[.016, -.007, -.0024], e1+[.008, -.0016, -.0005], e1]]), 200); O = halus(np.vstack([O[::12], [e2+[.0225, -.012, -.0110], e2+[.0180, -.0040, -.0040], e2+[.009, -.0004, -.0006], e2]]), 200)
    def di(P, f): u = (P[:, 1]-P[0, 1])/(P[-1, 1]-P[0, 1]); u = np.maximum.accumulate(u+np.arange(len(u))*1e-7); return np.stack([np.interp(f, u, P[:, k]) for k in range(3)], 1)
    f = np.sin(np.linspace(0, 1, 64)*math.pi/2)**1.0; f[0] = .012; o, i = di(O, f), di(I, f); R = []; k = np.clip(f/.25, .25, 1)[:, None]
    for a, b, q in zip(i, o, k[:, 0]):
        d = b-a; n = np.cross(d, [0, 1, .3]); n /= np.linalg.norm(n)+1e-9; n = n if n[2] > 0 else -n; l = np.linalg.norm(d); g_ = min(.0020, l*.05); u = b*.42+a*.58-[0, 0, .0235*q]; w = a*.93+b*.07-[0, 0, .015*q]
        pol = [a, a*.62+b*.38+n*g_, a*.25+b*.75+n*g_*.9, b, b*.80+u*.20-[0, 0, .002], u, w]; z = []
        for m in range(7):
            p, x, y = pol[m], pol[m-1], pol[(m+1) % 7]; du, dv = x-p, y-p; e = .0022 if m in (0, 3) else .006; e = min(e, .4*np.linalg.norm(du), .4*np.linalg.norm(dv)); p1, p2 = p+du/np.linalg.norm(du)*e, p+dv/np.linalg.norm(dv)*e; z += [p1*(1-h)**2+p*2*h*(1-h)+p2*h*h for h in (0, .33, .67, 1)]
        R.append(z)
    R += [[np.array(p)*[-1, 1, 1] for p in r] for r in R[:-1]][::-1]; loft('Behel', R, 'Satin_Hitam', tutup=True, ujung=(True, True), sudut=44)
def lampu(s):
    G, p = s['G'], s['p']; ld, la = p['lb_dpn'], p['lb_ats']; ma, mb, mu, ek = p['mrh_ats'], p['mrh_bwh'], p['mrh_uj'], p['ekor_uj']; ca, cb = A3(0, ek[1]+.002, ek[2]+.004), A3(0, mu[1]+.002, mu[2]); lb = np.array(G['lampu_b'])
    sa = g(la, ma, (.004, .004, .001)); sm = g(ma, mb, (.002, -.004, 0)); sb = g(ld, mb, (.010, .006, .000)); ra = g(ma, ca, (.010, .012, .002)); rb = g(mb, cb, (.008, .008, 0)); ct = g(ca, cb, (0, .004, 0))
    bs = [dict(sisi=[lb, sa, sm, sb[::-1]], n=(25, 21), gembung=.003)]; bm_ = [dict(sisi=[ra, ct, rb[::-1], sm[::-1]], n=(17, 17), gembung=.002)]
    panel('Kaca_Sein_Belakang', bs, 'Kaca_Bening', celah=.0003, tebal=.0016, bevel=0, keluar=(1, -.5, 0)); panel('Kaca_Lampu_Belakang', bm_, 'Kaca_Merah', simetris=True, celah=.0003, tebal=.0016, bevel=0, keluar=(0, -1, 0))
    c = A3(0, 1.30, .73); k = lambda f: (lambda q: q+(c-q)*f)
    panel('Mangkuk_Sein_Belakang', ubah(bs, lambda q: q+[-.016, -.012, 0]), 'Reflektor_Rusuk', uv=42., celah=-.001, tebal=.001, bevel=0, keluar=(1, -.5, 0)); panel('Mangkuk_Lampu_Belakang', ubah(bm_, lambda q: q+[0, -.020, 0]), 'Merah_Rusuk', uv=42., simetris=True, celah=-.001, tebal=.001, bevel=0, keluar=(0, -1, 0))
    b = bmesh.new(); m = (la+ld+mb+ma)/4+[-.004, .010, -.004]; bmesh.ops.create_uvsphere(b, u_segments=20, v_segments=12, radius=.0085, matrix=Matrix.Translation(B(*m))@Matrix.Diagonal((1.0, 1.4, 1, 1))); o = new_obj('Bohlam_Sein_Belakang', b, 'Bohlam_Kuning', sharp_angle=60); cermin_ob(o)
    # rusuk mendatar di mangkuk merah + bohlam rem
    b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=20, v_segments=12, radius=.010, matrix=Matrix.Translation(B(0, 1.446, .752))); new_obj('Bohlam_Rem', b, 'Merah_Dalam', sharp_angle=60)
    for i, e in enumerate((sa, sb, sm)): e = contoh(e, 25); f = e+[-.016, -.012, 0]; panel(f'Dinding_Sein_Blk_{i}', [dict(sisi=[e, g(e[-1], f[-1]), f[::-1], g(f[0], e[0])], n=(25, 3))], 'Reflektor' if i < 2 else 'Merah_Dalam', celah=0, tebal=.0008, bevel=0)
    # tutup buntut hitam (atas) dari kaca lampu sampai bawah jok
    at = np.array(G['atas1']); a2 = pot(np.array(G['atas2']), 0, .42); tp = sambung(ra[::-1], sa[::-1], at, a2)+[0, 0, .0014]; ct = halus(tS('S3', [(288,196),(320,186),(415,188),(520,201),(640,230),(780,262),(900,300)], 0.), 41)+[0, 0, -.004]; ct[0] = ca+[0, .0005, .003]; tp[0] = ct[0]; rg = contoh(tp, 61)*[.80, 1, 1]+[0, -.004, .0060]; rg[0] = ct[1]*.6+ct[0]*.4; rg[1:6, 2] -= np.linspace(.010, .002, 5)
    ct2 = contoh(ct, 61); panel('Tutup_Buntut', [dict(sisi=[tp, g(tp[-1], rg[-1]), rg[::-1], g(rg[0], tp[0])], n=(61, 7)), dict(sisi=[rg, g(rg[-1], ct2[-1]), ct2[::-1], g(ct2[0], rg[0])], n=(61, 11))], 'Plastik', tajam=[contoh(rg, 61)], simetris=True, keluar=(0, 0, 1), celah=0)
    # bawah buntut hitam: dari bawah lampu turun ke rumah pelat
    bb = pot(np.array(G['bwh_b']), 1, .0); up = sambung(cb[None], rb[::-1], sb[::-1], bb)+[-.0012, 0, -.0010]; dn = halus(np.vstack([[0, 1.400, .674], tS('S3', [(398,398),(470,428),(600,500),(690,555),(764,583),(800,618),(870,654),(960,690)], [.030,.055,.075,.090,.105,.120,.142,.170]), bb[-1]+[-.012, -.004, -.012]]), 81); up = contoh(up, 81); up[0] = [0, 1.443, .7165]; dn[0] = [0, 1.402, .674]
    md = (up+dn)/2+[.004, 0, -.004]; md[0, 0] = 0; panel('Bawah_Buntut', [dict(sisi=[up, g(up[-1], md[-1]), md[::-1], g(md[0], up[0])], n=(61, 7)), dict(sisi=[md, g(md[-1], dn[-1]), dn[::-1], g(dn[0], md[0])], n=(61, 7))], 'Plastik', tajam=[contoh(md, 61)], simetris=True, keluar=(0, -1, -.5), celah=0)
    return dn
def cermin_ob(o):
    import bpy
    m = o.modifiers.new('M', 'MIRROR'); m.use_axis = (True, False, False); m.use_mirror_merge = False; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='M')
def catmull_nd(P, n):
    O = []; m = len(P)
    for i in range(m-1):
        a, b, c, d = P[max(i-1, 0)], P[i], P[i+1], P[min(i+2, m-1)]
        for k in range(n): t = k/n; O.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
    return O+[P[-1]]
def spakbor(dn):
    """Lidah spakbor: punggung rata bertekstur, bahu miring, sayap samping ke depan."""
    S = np.array([(*tS('S3', [a], x)[0][1:], *tS('S3', [b], x)[0][1:], x) for a, b, x in (((438,455),(700,545),.105), ((425,505),(640,560),.108), ((405,560),(560,556),.104), ((360,625),(470,625),.096), ((308,690),(395,705),.089))]+[(*tS('S5', [a], .085)[0][1:], *tS('S5', [b], .085)[0][1:], w) for a, b, w in (((140,0),(205,0),.083),((70,81),(105,118),.078),((8,155),(20,220),.073))]+[(1.606,.3720,1.578,.3500,.069),(1.622,.3400,1.603,.3240,.062)])
    R = []
    for s0, z0, s1, z1, w in catmull_nd(S, 6): r = [(w, s1, z1), (w*1.0, s0*.45+s1*.55, z0*.45+z1*.55), (w*.93, s0*.88+s1*.12, z0*.88+z1*.12), (w*.60, s0, z0+.001), (w*.34, s0+.001, z0+.002), (0, s0+.001, z0+.002)]; R.append(r+[(-x, s, z) for x, s, z in r[:-1]][::-1])
    loft('Spakbor_Belakang', R, 'Plastik', tebal=.003, sudut=16); T_ = [[(x*k, r[5][1]+.0007, r[5][2]+.0007) for k in (1, .5, 0, -.5, -1) for x in (.022,)] for r in R[12:-3]]; loft('Spakbor_Tekstur', T_, 'Plastik_Tekstur', uv=45., tebal=.001)
    # atap spakbor: dari rumah pelat ke bawah bodi, dan rumah reflektor
    f = sisi(0, 1); h = bmesh.new(); rk = tS('S3', [(466,440),(463,502)], 0.); a, b = rk; d = (b-a)[1:]; cor(h, f, bulat([(a[1]+.004, a[2]+.012), (a[1]-.050, a[2]+.026), (b[1]-.060, b[2]-.002), (b[1]+.005, b[2]-.010)], .004, 4), (), -.046, .046, .002, .002); new_obj('Rumah_Pelat', h, 'Plastik', sharp_angle=36)
    r = bmesh.new(); cor(r, f, bulat([(a[1]+.0052, a[2]-.001), (a[1]-.004, a[2]-.001), (b[1]-.004, b[2]+.002), (b[1]+.0062, b[2]+.002)], .001, 3), (), -.034, .034, .001, .001); new_obj('Reflektor_Belakang', r, 'Reflektor_Merah', sharp_angle=36)
    l = bmesh.new(); cor(l, f, bulat([(1.405, .700), (1.385, .706), (1.380, .698), (1.402, .692)], .002, 3), (), -.030, .030, .001, .001); new_obj('Lampu_Pelat', l, 'Kaca_Merah', sharp_angle=36)
    p0, p1 = (np.array(q[1:]) for q in tS('S3', [(408,556),(268,684)], .02)); d = p1-p0; n_ = np.linalg.norm(d); d /= n_; n = np.array((-d[1], d[0])); n *= np.sign(n[0]); c = (p0+p1)/2+n*.004; X = lambda u, v, k=0.: B(u, c[0]-d[0]*v+n[0]*k, c[1]-d[1]*v+n[1]*k); q = bmesh.new()
    cor(q, X, bulat([(-.095, -n_/2), (.095, -n_/2), (.095, n_/2), (-.095, n_/2)], .003, 4), (), -.0024, 0, .0006, .0006); new_obj('Pelat_Dasar', q, 'Hitam_Kilap', sharp_angle=36); papan('Pelat_Honda', lambda u, v, k=0.: X(u, v, .0006+k), .188, n_-.002, 'Pelat_Honda')
    bt = bmesh.new(); du = bmesh.new()
    for sx in (1, -1): baut(bt, X(sx*.062, n_/2-.0085, .0006), X(0, 0, 1)-X(0, 0, 0), .0042, .0024, 'plus'); cor(du, lambda a, c, k=0., sx=sx: X(sx*.062+k, a, c), bulat([(n_/2-.022, -.0022), (n_/2-.004, -.0022), (n_/2-.010, -.045), (n_/2-.034, -.045)], .002, 3), (), -.012, .012, .001, .001)
    new_obj('Baut_Pelat', bt, 'Baut_Seng', sharp_angle=30); new_obj('Dudukan_Pelat', du, 'Plastik', sharp_angle=36)
def dalam():
    """Lembar dalam di atas ban + bak bawah jok supaya tidak tembus pandang."""
    P = halus([(0,.908,.440),(0,.930,.520),(0,.985,.566),(0,1.090,.590),(0,1.200,.610),(0,1.310,.625),(0,1.385,.640)], 40); R = []
    for _, s, z in P: w = np.interp(s, [.9, 1.0, 1.2, 1.385], [.120, .122, .108, .090]); R.append([(k*w, s, z-.02*abs(k)**6) for k in np.linspace(-1, 1, 9)])
    loft('Spakbor_Dalam', R, 'Gelap', tebal=.002)
    s = siapkan(); a = contoh(np.array(s['G']['atas2'])+[-.003, 0, -.003], 40); loft('Bak_Jok', [[(x*k, y, z-.012*(1-abs(k)**6)+.0) for k in np.linspace(-1, 1, 11)] for x, y, z in a], 'Gelap', tebal=.002)
def bangun(): s = siapkan(); jok(); begel(); spakbor(lampu(s)); dalam()
