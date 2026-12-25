"""Kepala setang BeAT: pelindung meter hitam, pita biru, muka meter, sayap bertekstur, sampul bawah, grip, tuas, spion.
Koordinat kerja = setang lurus. Garis dibaca dari foto S, D, K; muka meter dari foto M (dilihat tegak lurus)."""
import math
import bmesh, numpy as np
from mathutils import Matrix, Vector
from . import common, garis as grs
from .common import B, new_obj, add_tube, add_cyl, add_box, rounded_rect_2d, ellipse_2d, catmull
from .panel import KAM, _rodr, _AXD, _AXP, tri
from .tambal import panel, pot, garis as g, sambung, halus, contoh, sub, loft
from .bodi_depan import siapkan
from .alat import pelat, bulat, putar, baut, rangka3, karet, lingkar
from .saklar_bantu import grip
A_ = lambda *p: np.array(p, float)
def _kamera():
    """Kamera yang diputar ke rangka setang lurus, huruf kecil."""
    for v in 'SABDK':
        c = dict(KAM[v]); Q = _rodr(_AXD*c['setang']).T; c['pos'] = (_AXP+Q@(np.array(c['pos'])-_AXP)).tolist(); c['R'] = (np.array(c['R'])@Q.T).tolist(); c['setang'] = 0.; KAM[v.lower()] = c
_kamera()
def S(P, x):
    """Titik foto samping S1 pada jarak samping x (setang lurus)."""
    x = np.broadcast_to(np.array(x, float), (len(P),)); q = grs.px(('S1', P)); return np.array([tri(x=a if a else 0, h=True, S=b) for a, b in zip(x, q)])
def ST(): return dict(parent=common.STATE['STEER_EMPTY'], lokal=common.STEER_INV)
def ob(nm, bm, m, **kw):
    for v in bm.verts: v.co = common.STEER_INV@v.co
    return new_obj(nm, bm, m, parent=common.STATE['STEER_EMPTY'], **kw)
# --- bidang muka meter: titik foto M1 (px, py) -> 3D
_b, _t = S([(130,418)], 0)[0], S([(335,277)], 0)[0]; SK = np.linalg.norm(_t-_b)/655; EU = (_t-_b)/np.linalg.norm(_t-_b); EN = np.array([0, EU[2], -EU[1]]); EN *= np.sign(EN[2])
# lipatan bawah (py 810) = S1(130,418); tepi dagu (py 905) sudah turun ke S1(102,468)
def D(px, py, n=0.): return _b+A_((px-607)*SK, 0, 0)+EU*(810-py)*SK+EN*n
DV = lambda px, py, n=0.: B(*D(px, py, n))
def bangun():
    s = ST(); K = {}
    s0 = S([(102,468)], 0)[0]; A0, A1, A2, A3, A4 = s0, s0+[136*SK, 0, 0], D(1007,592,-.005), D(1010,250,-.003), D(985,188,-.002)
    vb = kv2('kaca', .074, .010, 41, 3, dict(d=('D1',[(365,245),(400,252),(445,280),(495,322),(540,355),(568,375)]), k=('K1',[(838,285),(795,290),(757,300),(722,330),(690,368),(662,408)])))
    # letak samping pita dari titik yang ditriangulasi (S+K+D), siluetnya dari foto S
    bb = halus(S([(293,308),(340,330),(388,357),(430,360),(470,368),(505,385),(530,420),(552,455),(575,478),(594,492)], [.203,.198,.184,.162,.135,.110,.096,.080,.050,.012]), 61); bu = halus(S([(293,298),(340,316),(390,335),(420,338),(445,338)], [.203,.200,.188,.160,.112]), 31)
    ib = int(np.abs(vb[:, 1]-bu[-1][1]).argmin()); bu = bu+(vb[ib]-bu[-1])*np.linspace(0, 1, 31)[:, None]**2; vd = vb[:ib+1]
    cp = S([(352,231),(400,272),(450,318),(500,362),(540,405),(570,440),(588,470)], 0); cp = halus(cp, 41); vb[-1] = [.010, cp[-1][1]+.002, cp[-1][2]-.001]
    print('  kaca', vb[::10].round(3).tolist()); print('  pita', bb[::12].round(3).tolist(), bu[::10].round(3).tolist())
    # pelindung meter hitam
    vj = vb[0]; v0, v1, xj = (cp[0]-_b)@EU/SK, (vj-_b)@EU/SK, vj[0]/SK; nA = (cp[0]-_b)@EN; nJ = (vj-_b)@EN; lp_ = halus([(0,v0,0),(xj*.12,v0-(v0-v1)*.006,0),(xj*.42,v0-(v0-v1)*.12,0),(xj*.78,v0-(v0-v1)*.54,0),(xj,v1,0)], 41); lip = np.array([D(607+x, 810-y, nA*(1-u)+nJ*u) for (x, y, _), u in zip(lp_, np.linspace(0, 1, 41))]); lip[0] = cp[0]
    panel('Pelindung_Meter', [dict(sisi=[lip, vb, g(vb[-1], cp[-1]), cp[::-1]], n=(25, 33))], 'Hitam_Kilap', simetris=True, keluar=(0, .4, 1), celah=.0002, **s)
    # pita biru dari bahu sampai hidung
    uj = S([(594,492)], .012)[0]; bb[-1] = uj; at = sambung(bu, vb[ib:]); hd = A_(0, uj[1]-.003, uj[2]); panel('Pita_Setang', [dict(sisi=[at, g(vb[-1], uj), bb[::-1], g(bb[0], bu[0])], n=(65, 9), gembung=.003), dict(sisi=[g(vb[-1], cp[-1]), g(cp[-1], hd), g(hd, uj), g(uj, vb[-1])], n=(5, 9))], 'Cat', simetris=True, keluar=(.5, .6, .6), celah=.0003, **s)
    # muka meter: bingkai luar turun, lereng dalam, lubang meter
    B0, B1, B2, B3, B4, B5 = D(607,810), D(695,812), D(775,790), D(948,590), D(898,250), D(880,150); lb = lambda a: D(607+math.cos(a)*258, 490-math.sin(a)*258, -.0045); li = np.array([lb(a) for a in np.linspace(-math.pi/2, math.pi/2, 121)])
    py = lambda q: 810-(q-_b)@EU/SK; atas = np.array([D(607+q[0]/SK*.97, py(q)+14, min(-.003, (q-_b)@EN-.004)) for q in lip]); c_ = py(lip[0])+40; print('  bibir kaca py %.0f..%.0f, tinggi %.4f %.4f' % (py(lip[0]), py(lip[-1]), nA, nJ)); ad = halus(np.array([D(607+x, c_+(155-c_)*(x/273)**2, 0) for x in (0,70,140,210,273)]), 31); A4 = atas[-1]
    ld = [g(B0, B1), sambung(g(B1, B2), g(B2, B3)), g(B3, B4), g(B4, B5), ad[::-1]]; lu = [g(A0, A1), g(A1, A2), g(A2, A3), g(A3, A4), atas[::-1]]; nn = (9, 17, 17, 7, 25); br = [dict(sisi=[b, g(b[-1], a[-1]), a[::-1], g(a[0], b[0])], n=(m, 7)) for a, b, m in zip(lu, ld, nn)]
    # lereng dalam: sudut lubang disejajarkan dengan potongan bingkai
    cut = [0, 10, 49, 86, 94, 120]; ir = [dict(sisi=[li[cut[i]:cut[i+1]+1], g(li[cut[i+1]], ld[i][-1]), ld[i][::-1], g(ld[i][0], li[cut[i]])], n=(m, 7)) for i, m in enumerate(nn)]
    panel('Muka_Meter', br+ir, 'Cat', tajam=ld, simetris=True, keluar=(0, 0, 1), celah=.0002, **s)
    # dinding samping di bawah bingkai sampai sampul bawah
    s1 = S([(112,525),(140,455),(212,395)], [.024,.044,.078]); w1 = [g(A_(0, s1[0][1], s1[0][2]), s1[0]), sambung(g(s1[0], s1[1]), g(s1[1], s1[2]))]
    panel('Dagu_Meter', [dict(sisi=[lu[0], g(A1, s1[0]), w1[0][::-1], g(w1[0][0], A0)], n=(9, 7)), dict(sisi=[lu[1], g(A2, s1[2]), w1[1][::-1], g(s1[0], A1)], n=(17, 7))], 'Cat', tajam=[lu[0], lu[1], g(A1, s1[0])], simetris=True, keluar=(0, -1, 0), celah=.0002, **s)
    # tepi belakang lengan, ceruk spion/tabung, sayap bertekstur
    bh = bu[0]; Lr = g(A3, bh, (0, 0, .002)); r2 = g(vj+[.012, .004, .002], bh+[-.022, -.014, -.003]); panel('Lengan_Setang', [dict(sisi=[Lr, g(bh, r2[-1]), r2[::-1], sambung(g(r2[0], A4), g(A4, A3))], n=(33, 9))], 'Cat', keluar=(0, 0, 1), celah=.0002, **s)
    dl = [0, 0, -.022]; dd = lambda P: P+np.array(dl); wl = lambda P, n: dict(sisi=[P, g(P[-1], P[-1]+dl), dd(P)[::-1], g(P[0]+dl, P[0])], n=(n, 5)); en = g(r2[-1], bu[0]); r3 = sambung(vb[:1], r2); m1 = np.array([-1, 1, 1.])
    bd = bu[::-1]; ka, kb = int(np.abs(r3[:, 0]-.114).argmin()), int(np.abs(bd[:, 0]-.120).argmin()); sek = g(r3[ka], bd[kb]); isi = lambda P: P+np.array([0, 0, .0004]); tutup = dict(sisi=[r3[:ka+1], sek, sambung(vd, bd[:kb+1])[::-1], vb[0]], n=(17, 9)); luar = dict(sisi=[r3[ka:], en, bd[kb:][::-1], sek[::-1]], n=(17, 9))
    kr = lambda D_: [dict(q, sisi=[np.atleast_2d(np.array(c, float))*m1 for c in q['sisi']]) for q in D_]; panel('Lengan_Isi_Kanan', [tutup], 'Cat', cermin=False, keluar=(0, 0, 1), celah=.0002, **s); panel('Lengan_Isi_Kiri', kr([tutup, luar]), 'Cat', cermin=False, keluar=(0, 0, 1), celah=.0002, **s)
    r5, b5 = r3[ka:], bd[kb:]; panel('Ceruk_Lengan', [wl(r5, 17), wl(b5, 17), wl(sek, 9), wl(en, 9), dict(sisi=[dd(r5), dd(en), dd(b5)[::-1], dd(sek)[::-1]], n=(17, 9))], 'Plastik', cermin=False, keluar=(0, 0, 1), celah=0, tebal=.0012, bevel=0, **s)
    op1, op2, op3 = S([(430,372),(465,480),(430,525)], [.151,.130,.129])
    op0 = S([(300,372)], .188)[0]; x4, x5 = S([(300,528),(232,520)], [.118,.112]); x6 = S([(228,440)], .108)[0]; e_ = s1[2]; sy = dict(sisi=[g(A3, bh, (0, 0, .002)), g(bb[0], op0), g(op0, x6, (.012, 0, 0)), sambung(g(x6, e_), g(e_, A2), g(A2, A3))], n=(21, 21))
    panel('Sayap_Setang', [sy], 'Plastik', keluar=(0, -1, .5), celah=.0003, **s); q_ = lambda u, v: sub(sy, u, u+.01, v, v+.01, (0, -.0011, .0008))['sisi'][0][0]; dr = lambda L, n=21: halus(np.array([q_(*x) for x in L]), n); tx = [dr([(.02,.05),(.25,.05),(.55,.05),(.86,.06)]), dr([(.86,.06),(.85,.09),(.84,.12)], 9), dr([(.84,.12),(.55,.30),(.28,.50),(.02,.74)]), dr([(.02,.74),(.02,.40),(.02,.05)], 9)]; panel('Sayap_Tekstur', [dict(sisi=tx, n=(17, 11))], 'Plastik_Tekstur', keluar=(0, -1, .5), tebal=.0010, bevel=.0004, uv=45., **s)
    # sampul depan-bawah hitam dengan bukaan tuas
    i1 = int(np.abs(bb[:, 1]-op1[1]).argmin()); t2 = S([(602,512),(572,528),(450,532)], [.004,.050,.118]); bw = halus([t2[0], t2[1], t2[2], op3], 31); bw[0, 0] = .010; oe = sambung(g(op3, op2), g(op2, op1)); c0 = bw*[0, 1, 1]
    panel('Sampul_Depan_Bawah', [dict(sisi=[bb[:i1+1], g(bb[i1], op1), g(op1, op0), g(op0, bb[0])], n=(21, 5)), dict(sisi=[bb[i1:], g(bb[-1], bw[0]), bw, sambung(oe, g(op1, bb[i1]))], n=(33, 21), gembung=.004), dict(sisi=[bw, g(bw[-1], c0[-1]), c0[::-1], g(c0[0], bw[0])], n=(31, 9)), dict(sisi=[g(bb[-1], bw[0]), g(bw[0], c0[0]), g(c0[0], hd), g(hd, bb[-1])], n=(5, 5))], 'Plastik', tajam=[bw, oe], simetris=True, keluar=(1, 0, -.3), celah=.0003, **s)
    # sampul bawah belakang turun ke garis celah dek
    va = siapkan()['G']['vent_a']; from .dek import A3 as dk; H = dk(.020, .402, .834)+[0, 0, .006]; Cc = va[0]+[-.006, .002, .004]; Am = dk(.075, .335, .875)+[0, 0, .008]; rg = g(s1[0]+[0, .002, -.0035], H, (0, .003, 0)); dp = sambung(g(Cc, S([(345,575)], .118)[0]), g(S([(345,575)], .118)[0], x4), g(x4, x5), g(x5, x6), g(x6, e_)); ta = w1[1]+[0, .002, -.0035]
    panel('Sampul_Belakang_Bawah', [dict(sisi=[rg, sambung(g(H, Am), g(Am, Cc)), dp, sambung(ta[::-1])], n=(25, 25)), dict(sisi=[g(rg[0]*[0, 1, 1], rg[0]), rg, g(H, H*[0, 1, 1]), rg[::-1]*[0, 1, 1]], n=(5, 25))], 'Plastik', tajam=[rg], simetris=True, keluar=(0, -1, 0), celah=.0002, **s)
    ek = sambung(g(H*[0, 1, 1], H), g(H, Am), g(Am, Cc)); pus = A_(0, .345, 0); ar = (pus-ek)*[1, 1, 0]; ar /= np.maximum(np.linalg.norm(ar, axis=1), 1e-6)[:, None]; e1 = ek+ar*.012+[0, 0, .007]; e2 = ek+ar*.036+[0, 0, -.004]; panel('Rok_Setang', [dict(sisi=[e1, g(e1[-1], e2[-1]), e2[::-1], g(e2[0], e1[0])], n=(41, 3))], 'Gelap', simetris=True, keluar=(0, -1, 0), celah=0, tebal=.001, bevel=0, **s)
    # dasar gelap di dalam bukaan + leher
    lk = contoh(sambung(g(op0, op1), g(op1, op2), g(op2, op3), g(op3, x4), g(x4, x5), g(x5, x6), g(x6, op0, (.012, 0, 0))), 60)[:-1]; m = lk.mean(0); R = [lk+[-.001, 0, 0]]+[(lk-m)*f*[0, 1, 1]+m*[0, 1, 1]+[x, 0, 0] for f, x in ((.94, .085), (.80, .050), (.4, .040))]; loft('Rongga_Setang', R, 'Gelap', tutup=True, ujung=(False, True), sudut=50, cermin=True, **s)
    R = [[(math.cos(a)*w, c_+math.sin(a)*d_, z) for a in np.linspace(0, math.tau, 40, endpoint=False)] for z, w, d_, c_ in ((.952,.080,.050,.333),(.925,.072,.046,.340),(.900,.052,.040,.350),(.872,.040,.032,.358))]; loft('Leher_Setang', R, 'Plastik', tutup=True, sudut=60, **s)
    meter(); tuas(bh); spion()
def kv2(nm, a, b, n, d, f, kaku=1.):
    P, e = grs._padu({k: grs.px(v) for k, v in f.items()}, A_(a, 0, 0), A_(b, 0, 0), n, d, kaku); print('  garis', nm, 'meleset median %.1f maks %.1f mm' % (np.median(e), e.max())); return P
def meter():
    """Cincin luar, muka jarum, lampu isyarat melengkung, lubang ECO, dan rumah layar LCD."""
    F = lambda u, v, n=0.: DV(607+u, 490-v, n-.0035); N = (F(0, 0, 1)-F(0, 0, 0)).normalized(); c = F(0, 0); k = SK
    bm = bmesh.new(); putar(bm, F(0, 0, -.010), N, [(0, 262*k), (.0075, 262*k), (.0105, 257*k), (.0114, 250*k), (.0106, 243*k), (.0070, 238*k), (.0060, 236*k)], 144, False); ob('Meter_Cincin', bm, 'Cat', sharp_angle=40); bm = bmesh.new(); putar(bm, F(0, 0, -.010), N, [(.0062, 238*k), (.0050, 233*k), (.0044, 226*k), (.0040, 220*k), (.0006, 216*k)], 144, False); ob('Meter_Cincin_Dalam', bm, 'Satin_Hitam', sharp_angle=40)
    def cakram(nm, r, n, mat, kb=0.):
        bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); G = [[bm.verts.new(F(math.cos(a)*r*q, math.sin(a)*r*q, n+kb*(1-q*q))) for a in np.linspace(0, math.tau, 96, endpoint=False)] for q in (1, .7, .35)]; ct = bm.verts.new(F(0, 0, n+kb))
        for a, b in zip(G, G[1:]):
            for i in range(96): bm.faces.new((a[i], a[(i+1) % 96], b[(i+1) % 96], b[i]))
        for i in range(96): bm.faces.new((G[-1][i], G[-1][(i+1) % 96], ct))
        U_, V_ = F(1, 0)-F(0, 0), F(0, 1)-F(0, 0)
        for fc in bm.faces:
            for l in fc.loops: w = l.vert.co-c; l[uv].uv = (.5+w.dot(U_)/U_.length_squared/660, .5+w.dot(V_)/V_.length_squared/660)
        bm.normal_update()
        if sum(fc.normal.dot(N) for fc in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        ob(nm, bm, mat, sharp_angle=180, weighted=False)
    cakram('Meter_Muka', 222, -.0098, 'Meter'); cakram('Meter_Kaca', 236, -.0060, 'Kaca_Meter', .0016)
    # jarum
    a = math.radians(244); bm = bmesh.new(); d = lambda r, t: (math.cos(a)*r-math.sin(a)*t, math.sin(a)*r+math.cos(a)*t); pelat(bm, F, [d(60, 5), d(60, -5), d(176, -2.4), d(176, 2.4)][::-1], (), -.0086, -.0078, .0002); ob('Meter_Jarum', bm, 'Jarum', sharp_angle=40)
    # jendela lampu isyarat
    P = [(math.cos(t)*262, math.sin(t)*262) for t in np.linspace(math.radians(37), math.radians(143), 40)]; Q = [(math.cos(t)*312, math.sin(t)*300) for t in np.linspace(math.radians(145), math.radians(35), 40)]; bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); V1 = [bm.verts.new(F(*p, .0022)) for p in P]; V2 = [bm.verts.new(F(*p, .0030)) for p in Q[::-1]]
    for i in range(39): bm.faces.new((V1[i], V2[i], V2[i+1], V1[i+1]))
    U_, V_ = F(1, 0)-F(0, 0), F(0, 1)-F(0, 0)
    for fc in bm.faces:
        for l in fc.loops: w = l.vert.co-c; l[uv].uv = (.5+w.dot(U_)/U_.length_squared/660, .5+w.dot(V_)/V_.length_squared/660)
    bm.normal_update()
    if sum(fc.normal.dot(N) for fc in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    ob('Meter_Isyarat', bm, 'Meter', sharp_angle=180, weighted=False); L = P+Q; bm = bmesh.new(); add_tube(bm, [F(*p, .0026) for p in L+L[:1]], rounded_rect_2d(.0022, .0018, .0005, 2)); ob('Meter_Isyarat_Tepi', bm, 'Hitam_Kilap', sharp_angle=40)
    bm = bmesh.new(); e = (248, 247); putar(bm, F(*e, .0020), N, [(.0010, 34*k), (.0026, 34*k), (.0030, 32*k), (.0026, 30*k), (.0012, 28.5*k), (.0008, 4*k)], 40); ob('Meter_ECO', bm, 'Gelap', sharp_angle=36)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); V = [bm.verts.new(F(e[0]+x*22, e[1]+y*22, .0036)) for x, y in ((-1,-1),(1,-1),(1,1),(-1,1))]; fc = bm.faces.new(V)
    for l, q in zip(fc.loops, ((0,0),(1,0),(1,1),(0,1))): l[uv].uv = q
    ob('Meter_ECO_Tulisan', bm, 'Ikon_ECO', sharp_angle=180, weighted=False)
    # rumah LCD: lidah dari tengah ke kanan
    R = [(-55,42),(0,62),(35,68),(243,76),(268,62),(395,55),(396,-80),(225,-96),(35,-88),(-20,-78),(-52,-50),(-66,-5)]; T_ = [.018,.03,.03,.008,.008,.006,.006,.01,.02,.02,.02,.02]; R = [(a, b) for a, b in bulat([(x*k, y*k) for x, y in R][::-1], .006, 6)]; W = lambda u, v, n=0.: F(u/k, v/k, n); lc = bulat([(98*k,-70*k),(323*k,-65*k),(323*k,45*k),(98*k,45*k)], .002, 4); bm = bmesh.new(); pelat(bm, W, R, [lc], -.0060, .0062, .0016); ob('Meter_Lengan', bm, 'Cat', sharp_angle=36)
    bm = bmesh.new(); putar(bm, F(0, -8, .0050), N, [(0, 52*k), (.0014, 52*k), (.0022, 46*k), (.0016, 41*k), (.0026, 36*k), (.0030, 4*k)], 56); ob('Meter_Poros', bm, 'Cat', sharp_angle=36)
    bm = bmesh.new(); pelat(bm, W, bulat([(104*k,-64*k),(317*k,-60*k),(317*k,40*k),(104*k,40*k)], .001, 3), (), -.004, .0010, .0002); ob('Meter_LCD_Dasar', bm, 'Hitam_Kilap', sharp_angle=40)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); V = [bm.verts.new(F(x, y, .0014)) for x, y in ((112,-56),(309,-52),(309,33),(112,33))]; fc = bm.faces.new(V)
    for l, q in zip(fc.loops, ((0,0),(1,0),(1,1),(0,1))): l[uv].uv = q
    ob('Meter_LCD', bm, 'Meter_LCD', sharp_angle=180, weighted=False)
    # lencana Honda di dagu
    a0, b0 = Vector(B(*_b)), Vector(B(*S([(102,468)], 0)[0])); vv = (a0-b0).normalized(); uu = Vector((1, 0, 0)); X = rangka3((a0+b0)/2, uu, vv, uu.cross(vv)); bm = bmesh.new(); pelat(bm, X, bulat([(-.0092,-.0092),(.0092,-.0092),(.0092,.0092),(-.0092,.0092)], .0014, 4), (), -.002, .0014, .0004); ob('Lencana_Dasar', bm, 'Hitam_Kilap', sharp_angle=36); bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); V = [bm.verts.new(X(x*.0086, y*.0086, .0017)) for x, y in ((-1,-1),(1,-1),(1,1),(-1,1))]; fc = bm.faces.new(V)
    for l, q in zip(fc.loops, ((0,0),(1,0),(1,1),(0,1))): l[uv].uv = q
    ob('Lencana_Setang', bm, 'Lencana', sharp_angle=180, weighted=False)
G0, G1 = S([(262,438)], .2153)[0], S([(178,465)], .3343)[0]; G0 = G0+(G1-G0)*(-.012/.12); print('  poros grip', G0.round(3), G1.round(3))   # pusat flens dan ujung bandul di foto S
def sumbu(sx):
    d = (G1-G0)/np.linalg.norm(G1-G0); v = np.array([0, 0, 1.])-d*d[2]; v /= np.linalg.norm(v); n = np.cross(d, v); n *= np.sign(n[1]); return lambda t, a=0., b=0.: tuple((G0+d*t*sx+v*a+n*b)*[sx, 1, 1])
def tuas(bh):
    kr, st, ka, ht, pr = (bmesh.new() for _ in range(5)); lp = lambda P, x: S(P, x)
    for sx in (1, -1):
        s = sumbu(sx); grip(kr, s, sx, .0085, math.radians(-30 if sx > 0 else 40)); p = lambda t: B(*s(sx*t)); add_tube(st, [p(t) for t in (-.075, .03, .118)], ellipse_2d(1, 1, 24), scale_list=[.0111]*3); d = (p(.1)-p(0)).normalized(); M = lambda q: B(q[0]*sx, q[1], q[2])
        putar(ka, p(-.012), d, [(0, .0300), (.0060, .0305), (.0090, .0290), (.0105, .0250), (.0190, .0240)], 48); putar(ka, p(-.050), d, [(0, .0210), (.0400, .0225)], 36)          # rumah saklar/gas di pangkal grip
        putar(ht, p(.1170), d, [(0, .0120), (.0010, .0165), (.0022, .0172), (.0120, .0172), (.0160, .0160), (.0180, .0130), (.0182, .0100), (.0168, .0090), (.0168, .0030)], 44); baut(st, p(.1340), d, .0052, .0022, 'plus')
        # dudukan perak, tuas, bola ujung
        a, b_, c, e = lp([(395,420),(432,425),(425,455),(380,468)], .184); ps = lp([(410,425)], .184)[0]; F = rangka3(M(ps), Vector((sx, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)))
        add_box(ka, M(lp([(372,418)], .180)[0]), (.034, .038, .030), (0, 0, sx*-20), bev=.004); pelat(pr, F, bulat([(-.016,-.012),(.012,-.016),(.020,.004),(.004,.016),(-.014,.014)], .004, 5), (), -.0150, -.0040, .0014); putar(ka, F(0, 0, -.022), Vector((0, 0, 1)), [(0, .0056), (.0330, .0056)], 24); baut(st, F(0, 0, .0110), Vector((0, 0, 1)), .0060, .0056, 'hex')
        tp = lp([(413,515)], .3245)[0]; P0 = lp([(415,440)], .190)[0]; dl = tp-P0; Q = [P0+[-.016, .002, 0], P0, P0+dl*.16+[0, -.003, .001], P0+dl*.30+[0, -.0085, .004], P0+dl*.45+[0, -.0085, .004], P0+dl*.75+[0, -.004, .002], tp]; C = catmull([M(q) for q in Q], 9); w_ = np.linspace(0, 1, len(C)); add_tube(pr, C, rounded_rect_2d(.0085, .0150, .0038, 4), scale_list=list(np.interp(w_, [0, .15, .32, .5, .8, 1], [1.25, 1.45, 1.35, 1.05, .82, .70])), up_hint=Vector((0, 0, 1))); bmesh.ops.create_uvsphere(pr, u_segments=28, v_segments=16, radius=.0094, matrix=Matrix.Translation(M(tp)))
        for i, (u, w) in enumerate((((318,470),(355,600)), ((275,490),(320,565)))): u, w = lp([u], .135)[0], lp([w], .090)[0]; add_tube(ka, catmull([M(u), M(u*.75+w*.25+[.012, 0, -.004]), M(u*.35+w*.65+[.010, .004, -.006]), M(w)], 8), ellipse_2d(.0046, .0046, 14))
    # tabung minyak rem kanan di ceruk
    c = S([(408,316)], .150)[0]; F = rangka3(B(*c), Vector((1, 0, 0)), Vector((0, -1, .10)), Vector((0, .10, 1))); pelat(ka, F, bulat([(-.026,-.0170),(.026,-.0170),(.026,.0170),(-.026,.0170)], .0050, 6), (), -.018, .0060, .0014); pelat(ka, F, bulat([(-.0280,-.0190),(.0280,-.0190),(.0280,.0190),(-.0280,.0190)], .0055, 6), (), .0050, .0100, .0012)
    for x in (-.020, .020): baut(st, F(x, 0, .0100), F(0, 0, 1)-F(0, 0, 0), .0034, .0016, 'plus')
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); V = [bm.verts.new(F(x*.014, y*.015, .0102)) for x, y in ((-1,-1),(1,-1),(1,1),(-1,1))]; fc = bm.faces.new(V)
    for l, q in zip(fc.loops, ((0,1),(1,1),(1,0),(0,0))): l[uv].uv = q
    ob('Tabung_Rem_Tulisan', bm, 'Tulisan_Rem', sharp_angle=180, weighted=False)
    saklar()
    ob('Grip', kr, 'Grip', sharp_angle=40); ob('Setang_Batang', st, 'Baut_Seng', sharp_angle=34); ob('Tuas_Dudukan', ka, 'Satin_Hitam', sharp_angle=36); ob('Tuas_Rem', pr, 'Perak', sharp_angle=36); ob('Bandul_Setang', ht, 'Satin_Hitam', sharp_angle=32)
def spion():
    """Spion segi tujuh membulat; garis luar dari foto B1 (kaca menghadap belakang), tinggi dan tebal dari foto S."""
    u = np.array([(335,198),(329,144),(304,120),(280,107),(262,112),(224,150),(227,174),(250,205),(278,227),(320,228)], float); O = S([(312,123)], .328)[0]; nn = A_(-.06, 1, .03); nn /= np.linalg.norm(nn); ex = np.cross(nn, [0, 0, 1.]); ex *= np.sign(ex[0]); ex /= np.linalg.norm(ex); ez = np.cross(ex, nn); ez *= np.sign(ez[2])
    q = np.array([O+ex*((279.5-a)/111*.152+.008)+ez*(167.5-b)/121*.088 for a, b in u]); q = halus(np.vstack([q, q[:1]]), 73)[:-1]; m = q.mean(0); print('  spion tengah', m.round(3))
    f = -nn*1; X = lambda s_, n, dz=0., dx=0.: (q-m)*s_+m+f*n+[dx, 0, dz]
    s = ST(); R = lambda pr: [X(*a) for a in pr]
    loft('Spion_Punggung', R([(.985,0),(1.0,.0015),(1.012,.005),(1.0,.0095),(.95,.0150,.001),(.85,.0205,.002),(.68,.0255,.003,-.002),(.46,.0290,.004,-.004),(.22,.0305,.004,-.005)]), 'Satin_Hitam', tutup=True, ujung=(False, True), sudut=50, cermin=True, **s); loft('Spion_Kaca', R([(.955,.0010),(.6,.0004),(.2,.0002)]), 'Cermin', tutup=True, ujung=(False, True), sudut=60, cermin=True, **s); loft('Spion_Cincin', R([(.985,0),(.970,-.0004),(.955,.0010),(.950,.0030)]), 'Plastik', tutup=True, sudut=50, cermin=True, **s)
    kr, bt = bmesh.new(), bmesh.new(); a, b_ = S([(368,318),(356,248)], .178); jn = m+f*.022+[-.050, 0, -.016]
    for sx in (1, -1):
        M = lambda p: B(p[0]*sx, p[1], p[2]); d = (M(b_)-M(a)); L = d.length; d.normalize(); putar(kr, M(a)-d*.012, d, [(0, .0128), (.006, .0142), (.012, .0146), (.018, .0136), (.024, .0112), (L*.95+.012, .0092), (L+.012, .0080)], 32); e = b_+(b_-a)*.55
        add_tube(bt, catmull([M(b_-(b_-a)*.1), M(b_+(b_-a)*.25), M(e), M(e*.55+jn*.45+[-.008, 0, .012]), M(jn)], 9), ellipse_2d(.0052, .0052, 18)); putar(kr, M(jn)-(M(jn)-M(e)).normalized()*.012, (M(jn)-M(e)).normalized(), [(0, .0068), (.004, .0085), (.020, .0100)], 28)
    ob('Spion_Karet', kr, 'Plastik', sharp_angle=36); ob('Spion_Tangkai', bt, 'Satin_Hitam', sharp_angle=50)

def saklar():
    """Rumah saklar di pangkal grip: muka rata menghadap pengendara. Letak dan urutan tombol dari foto I1, C1, Q1."""
    from .pernik import kotak_uv
    rm, tb = bmesh.new(), bmesh.new(); gb = bulat([(.024,-.022),(.023,.019),(-.029,.0305),(-.029,-.018),(-.018,-.026)], [.009, .007, .009, .010, .010], 7); ik = {}
    for sx in (1, -1):
        s = sumbu(sx); X = lambda a, b, c=0.: B(*s(sx*c, a, b)); pelat(rm, X, gb if sx > 0 else gb[::-1], (), -.054, -.0015, .0030)
        o = X(-.003, .0248, -.027); up = (X(.023, .019, 0)-X(-.029, .0305, 0)).normalized(); ax = (X(0, 0, .01)-X(0, 0, 0)).normalized()*sx; n = ax.cross(up); F = rangka3(o, ax, up, n); K_ = lambda w, h, x=0., y=0.: [(x-w, y-h), (x+w, y-h), (x+w, y+h), (x-w, y+h)]
        L = [('Ikon_Lampu', .0085, .0058, .0175, .0034, .0040), ('Ikon_Sein', .0110, .0068, .0005, .0040, .0050), ('Ikon_Klakson', .0100, .0068, -.0175, .0040, .0050)] if sx < 0 else [('Ikon_Henti', .0085, .0060, .0150, .0034, .0040), ('Ikon_Starter', .0105, .0085, -.0130, .0046, .0055)]
        for nm, w, h, y, z, r in L:
            pelat(rm, F, bulat(K_(w+.0022, h+.0022, 0, y), .0032, 6), [bulat(K_(w+.0004, h+.0004, 0, y), .0022, 6)], -.002, .0016, .0005); pelat(tb, F, bulat(K_(w, h, 0, y), .0021, 6), (), -.002, z, .0010)
            if nm == 'Ikon_Sein': pelat(tb, F, bulat(K_(.0032, .0052, 0, y), .0014, 5), (), z-.001, z+.0046, .0012)
            q = r if nm != 'Ikon_Sein' else .0036; bm = ik.setdefault(nm, bmesh.new())
            for x in ((0,) if nm != 'Ikon_Sein' else (0,)):
                yy = y if nm != 'Ikon_Sein' else y+.0; zz = z+.00015 if nm != 'Ikon_Sein' else z+.0047; kotak_uv(bm, [F(x-q, yy-q, zz), F(x+q, yy-q, zz), F(x+q, yy+q, zz), F(x-q, yy+q, zz)])
    ob('Saklar_Rumah', rm, 'Plastik', sharp_angle=36); ob('Saklar_Tombol', tb, 'Satin_Hitam', sharp_angle=36)
    for nm, bm in ik.items(): ob('Saklar_'+nm, bm, nm, sharp_angle=180, weighted=False)
