"""Sisi dalam perisai kaki: tulang tengah, laci kiri, ceruk kunci + kantong kanan, gantungan, karet kaki, lantai."""
import math
import bmesh, numpy as np
from mathutils import Vector
from . import garis, common
from .panel import di, tri, halusi, T
from .permukaan import Kulit, panel, rapat, lengkung, pita, geser_uv, geser_kulit, jembatan, tempel, alas
from .common import B, new_obj, add_tube, add_cyl, rounded_rect_2d, ellipse_2d, catmull
from .alat import pelat, bulat, baut, putar, rangka3, lingkar
K = {}
# z, tengah s, sambungan (x,s), tepi laci (x,s)  -- tengah dari siluet S, sambungan dari B+E, laci dari S+B
BARIS = [(.790,.4060,.074,.412,.166,.279,.004),(.760,.3925,.072,.398,.166,.265,.008),(.720,.3750,.065,.379,.170,.249,.010),(.680,.3605,.057,.360,.176,.237,.010),(.645,.3455,.052,.343,.180,.234,.001),(.605,.3445,.050,.341,.184,.230,-.015),(.565,.3520,.052,.345,.184,.226,-.021),
         (.530,.3610,.052,.347,.183,.226,-.021),(.500,.3700,.054,.348,.181,.231,-.017),(.470,.3780,.060,.345,.180,.240,-.010),(.440,.3870,.070,.330,.180,.253,-.004),(.410,.3940,.080,.319,.180,.268,0),(.380,.4010,.088,.310,.180,.285,0),(.350,.4075,.090,.312,.180,.302,0),(.315,.4120,.090,.325,.176,.318,0),(.270,.4150,.090,.340,.172,.338,0)]
def siapkan():
    G = garis.hitung(['bibir', 'dek'], False); bb = G['bibir'][1:]; i = np.argsort(bb[:, 2]); rim = lambda z: np.array([np.interp(z, bb[i, 2], bb[i, 0]), np.interp(z, bb[i, 2], bb[i, 1]), z])
    A = lambda *p: np.array(p, float)
    rows = [[A(0,.4285,.858), A(.040,.4280,.857), A(.074,.4240,.858), A(.112,.3850,.880), A(.140,.330,.898), A(.166,.276,.898)],
            [A(0,.4180,.823), A(.040,.4170,.823), A(.076,.4180,.830), A(.120,.3650,.845), A(.160,.305,.852), A(.200,.268,.850)]]
    for z, s0, xs, ss, xl, sl, dm in BARIS:
        r = rim(z); f = min(1, max(0, (z-.40)/.06)); r = r+A(-.002, .004, 0)
        a, b = A(xs, ss, z), A(xl, sl, z); m = a*.5+b*.5+A(.004 if z > .5 else 0, dm, 0); rows.append([A(0, s0, z), A(min(.040, xs*.72), s0-.0015, z), a, m, b, r])
    K['dalam'] = Kulit([[r[j] for r in rows] for j in range(6)], simetris=True, ke=(0, 1, 0)); K['baris'] = rows; K['G'] = G
def bangun():
    siapkan(); k = K['dalam']; hl = halusi; f = lambda v, p: k.foto(v, p); n = len(k.tu)//2
    vz = lambda z: float(np.interp(-z, [-r[0][2] for r in K['baris']], k.tv))
    us = k.tu[n+2]; sb = f('B', [(1497,640),(1490,700),(1484,775),(1476,800),(1479,850),(1494,905),(1505,935),(1507,957),(1492,972),(1450,1010),(1412,1062),(1397,1090)]); sb = np.vstack([[[us, 0], [us, .04]], sb]); seam = rapat(lengkung(sb, 6, False), k, .005, False)
    td = k.titik(hl([(.172,.292,.361),(.150,.303,.347),(.133,.312,.340),(.112,.325,.334),(.090,.340,.331),(.072,.355,.331),(.060,.380,.328),(.040,.402,.329),(0,.410,.331)], 40)); td[-1, 0] = 0; td[0] = [1, td[0, 1]]
    i = int(np.argmin(((td-seam[-1])**2).sum(1))); seam = np.vstack([seam, td[i:i+1]])
    kn = np.vstack([seam, td[i+1:]]); at = np.array([[us*a, 0] for a in np.linspace(-1, 1, 24)])
    ov = k.titik([(.0265*np.sign(math.cos(a))*abs(math.cos(a))**.72, .372, .712+.0335*np.sign(math.sin(a))*abs(math.sin(a))**.72) for a in np.linspace(0, math.tau, 72, endpoint=False)]); K['cekung'] = ov
    panel('Dek_Tengah', k, np.vstack([kn, (kn[:-1]*[-1, 1])[::-1], at[1:-1]]), lubang=[ov], tepi=.005, celah=.0004, r=.0008)
    kg = geser_kulit(k, lambda q: np.full(len(q), -.0135), 41, 41); e_ = np.linspace(.02, 1, 60); w_ = np.linspace(-.97, .97, 40); panel('Dalaman_Hitam', kg, np.vstack([np.stack([np.full(60, .97), e_], 1), np.stack([w_[::-1], np.ones(40)], 1)[1:-1], np.stack([np.full(60, -.97), e_[::-1]], 1), np.stack([w_, np.full(40, .02)], 1)[1:-1]]), 'Plastik', celah=0, tebal=.002, r=0, jarak=.012, tepi=.01)
    alas('Alas_Dek', k, seam[2:-1], cermin=True); alas('Alas_Bibir', k, np.stack([np.full(40, .985), np.linspace(.04, td[0, 1], 40)], 1), w=.009, naik=-.0030, cermin=True)
    r = np.stack([np.ones(90), np.linspace(td[0, 1], 0, 90)], 1); ats = np.stack([np.linspace(1, us, 24), np.zeros(24)], 1)
    sis = np.vstack([seam, td[:i][::-1], r[1:], ats[1:-1]]); m = lambda q: q*[-1, 1]
    # laci kiri (garis pintu dari S dan B, dibaca pada kulit)
    pt = f('B', lengkung([(1345,597),(1330,612),(1318,642),(1305,700),(1293,760),(1288,795),(1294,811),(1310,819),(1350,811),(1400,794),(1440,776),(1462,764),(1471,748),(1474,715),(1472,660),(1468,618),(1461,598),(1446,589),(1410,588),(1375,590)], 4))
    pt[:, 0] = np.abs(pt[:, 0]); K['laci'] = pt
    ob = panel('Dek_Kiri', k, m(sis), lubang=[m(pt)], tepi=.005, celah=.0004, r=.0008); panel('Laci_Tutup', k, m(pt), celah=.0012, naik=.0006, tepi=.004)
    # pegangan jari di bawah tutup laci
    # ceruk kanan: dari foto resmi 05 dan sisi kanan; kedalaman 0 di atas -> 52 mm di bibir kantong
    X = lambda x, z: k.titik([[x, np.interp(-z, [-q[4][2] for q in K['baris']], [q[3][1] for q in K['baris']]), z]])[0]; E = lambda p: f('E', p)
    cr = lengkung(E([(5592,1050),(5612,1028),(5645,1015),(5700,1011),(5742,1020),(5768,1046),(5786,1090),(5803,1140),(5826,1176),(5838,1190),(5790,1203),(5720,1209),(5664,1210),(5643,1195),(5622,1145),(5605,1100)]), 6)
    panel('Dek_Kanan', k, sis, lubang=[cr], tepi=.005, celah=.0004, r=.0008); K['ceruk'] = cr
    v0, v1 = cr[:, 1].min(), cr[:, 1].max(); dl = lambda q: -(.006+.046*np.clip((q[:, 1]-v0)/(v1-v0), 0, 1.15)**1.25); kd = geser_kulit(k, dl, 41, 61); K['kd'] = kd
    P, nn = k.pn(rapat(cr, k, .003)); q = rapat(cr, k, .003); D = dl(q); c = q.mean(0); qi, _ = geser_uv(k, q, .004); Pi, ni = k.pn(qi); L = [P+nn*-.0003, P+nn*-.0022]+[P*(1-t)+Pi*t+nn*(-.0022+(D+.0035)*t)[:, None] for t in (.35, .7, .92)]+[k.pn(geser_uv(k, q, .0065)[0])[0]+nn*D[:, None]]
    jembatan('Ceruk_Dinding', L, 'Cat', balik=True, sharp=60)
    # punggung ceruk (cat bodi) sampai mulut kantong; di bawahnya rongga hitam
    qe, _ = geser_uv(k, q, .0060); vk = E([(5730,1168)])[0, 1]; atas = qe[qe[:, 1] < vk]; j = int(np.argmax(np.linalg.norm(np.roll(atas, -1, 0)-atas, axis=1))); atas = np.roll(atas, -j-1, 0)
    panel('Ceruk_Punggung', kd, atas, celah=0, tebal=.002, r=.0006, tepi=.005)
    Pk = kd.p(rapat(atas[[-1, 0]], kd, .004, False)); b_ = qe[qe[:, 1] >= vk]
    b_ = np.roll(b_, -int(np.argmax(np.linalg.norm(np.roll(b_, -1, 0)-b_, axis=1)))-1, 0); R0 = kd.p(b_); tp = np.linspace(R0[-1], R0[0], 24)[1:-1]; R0 = np.vstack([R0, tp]); cc = R0.mean(0)
    dr = np.array([.012, -.030, -.055]); jembatan('Kantong_Rongga', [R0, R0*.97+cc*.03+dr*.25, R0*.93+cc*.07+dr*.7, R0*.85+cc*.15+dr, cc[None]*.97+R0*.03+dr*1.02], 'Plastik', balik=True, sharp=50)
    # kait, stiker peringatan
    modul(k, kd, X); gantungan(k); karet(k, td); lantai()
    sd = k.titik([(x, np.interp(-z, [-r_[0][2] for r_ in K['baris']], [r_[0][1] for r_ in K['baris']]), z) for x, z in ((-.036,.550),(.035,.550),(.035,.496),(-.036,.496))]); tempel('Stiker_Peringatan', k, sd, 'Stiker_Peringatan', naik=.0006)
def modul(k, kd, X):
    """Modul kunci pintar menempel di sisi tulang tengah dalam ceruk (foto resmi 05)."""
    a = k.foto('E', [(5678,1096)])[0]; p, n = kd.pn([a]); p, n = p[0], n[0]; up = np.array([0, .25, 1.]); up -= n*up@n; up /= np.linalg.norm(up); u = np.cross(up, n); u *= np.sign(u[0]); o = p+n*.018
    F = rangka3(B(*o), Vector((u[0], -u[1], u[2])), Vector((up[0], -up[1], up[2])), Vector((n[0], -n[1], n[2]))); mm = lambda L: [(x*.001, y*.001) for x, y in L]
    def ob(nm, m, L, lb=(), a=0, b=1, ch=.0008, sh=34):
        bm = bmesh.new(); pelat(bm, F, L, lb, a, b, ch); return new_obj(nm, bm, m, sharp_angle=sh)
    rm = bulat(mm([(-41,-33),(20,-40),(82,-36),(90,-28),(52,29),(42,33),(-41,31)]), [.006, .02, .008, .008, .010, .008, .008], 7); bm = bmesh.new(); L_ = []
    for n_, f_ in ((-.060, 1.12), (-.020, 1.05), (.0050, 1.0), (.0072, .985), (.0080, .96)): L_.append([bm.verts.new(F(.014+(x_-.014)*f_, y_*f_, n_)) for x_, y_ in rm])
    for r, s_ in zip(L_, L_[1:]):
        for i_ in range(len(r)): bm.faces.new((r[i_], r[(i_+1) % len(r)], s_[(i_+1) % len(r)], s_[i_]))
    bm.faces.new(L_[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); new_obj('Kunci_Rumah', bm, 'Cat', sharp_angle=50)
    luar = bulat(mm([(-37,-26),(30,-26),(38,-20),(35,25),(29,28),(-28,28),(-37,20)]), [.007, .010, .006, .006, .006, .008, .006], 7); ob('Kunci_Panel', 'Plastik', luar, (), .004, .010, .0014); isi = bulat(mm([(-31,-17),(20,-17),(23,-13),(20,17),(-20,17),(-31,9)]), .0045, 6); ob('Kunci_Bingkai', 'Satin_Hitam', isi, [], .0098, .0112, .0005)
    kn = bulat(mm([(-30,-16),(5,-16),(3,16.5),(-19.5,16.5),(-30,8.6)]), .0035, 6); ob('Kunci_Pelat', 'Satin_Hitam', kn, (), .0108, .0120, .0004)
    bm = bmesh.new(); P = [bm.verts.new(F(x*.001, y*.001, .01212)) for x, y in ((-31,-17),(6,-17),(6,17),(-31,17))]; fc = bm.faces.new(P); uv = bm.loops.layers.uv.new('UVMap')
    for l, c in zip(fc.loops, ((0,0),(1,0),(1,1),(0,1))): l[uv].uv = c
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); ob_ = new_obj('Kunci_Ikon', bm, 'Kunci_Muka', sharp_angle=180, weighted=False)
    c = (-.0145, .0005); bm = bmesh.new(); putar(bm, F(*c, .0118), F(0, 0, 1)-F(0, 0, 0), [(0, .0112), (.0016, .0112), (.0022, .0104)], 40); new_obj('Kunci_Cincin', bm, 'Hitam_Kilap', sharp_angle=30)
    bm = bmesh.new(); putar(bm, F(*c, .0130), F(0, 0, 1)-F(0, 0, 0), [(0, .0100), (.0030, .0100), (.0040, .0092)], 40); pelat(bm, lambda x, y, z: F(c[0]+x, c[1]+y, z), bulat([(-.0046,-.0092),(.0046,-.0092),(.0040,.0092),(-.0040,.0092)], .0022, 5), (), .0150, .0255, .0012); new_obj('Kunci_Kenop', bm, 'Satin_Hitam', sharp_angle=36)
    bm = bmesh.new(); pelat(bm, F, bulat([(c[0]+.0012,c[1]-.0076),(c[0]+.0030,c[1]-.0076),(c[0]+.0028,c[1]-.0022),(c[0]+.0012,c[1]-.0022)], .0003, 2), (), .0252, .0257, .0001); new_obj('Kunci_Tanda', bm, 'Hitam_Kilap', sharp_angle=40)
    # tuas jok melengkung
    bm = bmesh.new(); R = []
    for y, h in ((-13.5,.0125),(-13,.0165),(-9,.0185),(-4,.0180),(1,.0160),(6,.0150),(10,.0158),(12.6,.0165),(13,.0125)): R.append([F(x*.001, y*.001, z) for x, z in ((8.2,.0105),(8.2,h-.001),(9.2,h),(18.4,h),(19.4,h-.001),(19.4,.0105))])
    V = [[bm.verts.new(q) for q in r] for r in R]
    for r, s in zip(V, V[1:]):
        for i in range(6): bm.faces.new((r[i], r[(i+1)%6], s[(i+1)%6], s[i]))
    bm.faces.new(V[0]); bm.faces.new(V[-1][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); new_obj('Kunci_Tuas_Jok', bm, 'Plastik', sharp_angle=32)
    bm = bmesh.new(); P = [bm.verts.new(F(x*.001, y*.001, z)) for x, y, z in ((9.2,-11.2,.01785),(18.4,-11.2,.01785),(18.4,-6.0,.01875),(9.2,-6.0,.01875))]; fc = bm.faces.new(P); uv = bm.loops.layers.uv.new('UVMap')
    for l, q in zip(fc.loops, ((0,0),(1,0),(1,1),(0,1))): l[uv].uv = q
    new_obj('Kunci_Teks_Jok', bm, 'Teks_Seat', sharp_angle=180, weighted=False)
    ob('Kunci_Tutup', 'Cat', bulat(mm([(44,-24),(56,-24),(52,24),(42,24)]), .0040, 6), (), .0060, .0090, .0010)
def gantungan(k):
    """Cekungan + pelat hitam + kait lipat (foto resmi 03)."""
    q = rapat(K['cekung'], k, .003); P, nn = k.pn(q); H = .0085; f = lambda d, a: (lambda r: r[0]+r[1]*-a)(k.pn(geser_uv(k, q, d)[0]))
    jembatan('Gantungan_Cekung', [f(-.0004, .0010), f(.0004, .0026), f(.0022, H*.72), f(.0040, H*.95), f(.0065, H)], 'Cat', balik=True, sharp=70)
    kf = geser_kulit(k, lambda u: np.full(len(u), -H), 41, 41); panel('Gantungan_Lantai', kf, geser_uv(k, q, .0062)[0], celah=0, r=0, tebal=.0015)
    p, n = kf.pn([[0, k.titik([(0,.372,.712)])[0, 1]]]); p, n = p[0], n[0]; n = n*np.sign(n[1]); up = np.array([0, 0, 1.]); up -= n*up@n; up /= np.linalg.norm(up); F = rangka3(B(*p), (1, 0, 0), (up[0], -up[1], up[2]), (n[0], -n[1], n[2]))
    kt = lambda a, b, r: bulat([(-a, -b), (a, -b), (a, b), (-a, b)], r, 7)
    bm = bmesh.new(); pelat(bm, F, kt(.0190, .0262, .0085), (), -.003, .0030, .0010); pelat(bm, F, kt(.0150, .0222, .0065), (), .0026, .0052, .0010); new_obj('Gantungan_Dasar', bm, 'Plastik', sharp_angle=34)
    bm = bmesh.new(); baut(bm, F(0, .0140, .0050), F(0, 0, 1)-F(0, 0, 0), .0046, .0030, 'plus'); new_obj('Gantungan_Baut', bm, 'Baut_Seng', sharp_angle=30)
    bm = bmesh.new(); add_tube(bm, catmull([F(0,-.0030,.005), F(0,-.0045,.016), F(0,-.0110,.0250), F(0,-.0190,.0255), F(0,-.0238,.0190), F(0,-.0215,.0130)], 7), rounded_rect_2d(.0150, .0062, .0024, 3), up_hint=Vector((1, 0, 0)))
    for sx in (1, -1): pelat(bm, lambda a, b, c: F(sx*(.0084+c), a, b), bulat([(-.0090,.0046),(.0045,.0046),(.0034,.0140),(-.0068,.0140)], .0020, 4), (), 0, .0026, .0005)
    add_cyl(bm, F(-.0114, -.0027, .0100), F(.0114, -.0027, .0100), .0018, seg=14); new_obj('Gantungan_Kait', bm, 'Satin_Hitam', sharp_angle=40)
def arah(bm, u):
    """Balik tiap pulau muka secara utuh menurut suara terbanyak, supaya normal tidak belang."""
    bm.normal_update(); bm.faces.ensure_lookup_table(); sudah = set()
    for f0 in bm.faces:
        if f0 in sudah: continue
        P, T_ = [], [f0]; sudah.add(f0)
        while T_:
            f = T_.pop(); P.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g not in sudah: sudah.add(g); T_.append(g)
        if sum(f.normal.dot(u(f.calc_center_median()))*f.calc_area() for f in P) < 0: bmesh.ops.reverse_faces(bm, faces=P)
    bm.normal_update()
def karet(k, td):
    """Panel hitam di bawah garis tendang: turun sampai lantai, tepi luar berhenti di dalam bukaan sill."""
    vb = float(np.interp(-.279, [-r[0][2] for r in K['baris']], k.tv)); v0 = td[0, 1]; e = np.linspace(0, 1, 24)
    d = K['G']['dek']; d = d[(d[:, 1] < .345) & (d[:, 2] < .40)]; d = d[np.argsort(-d[:, 2])]; ku = k.titik(d); ku = ku[np.argsort(ku[:, 1])]; vr = v0+(vb-v0)*e; ur = np.minimum(np.interp(vr, ku[:, 1], ku[:, 0]), 1.)-.035*np.clip(e*4, 0, 1); ur[0] = td[0, 0]
    r = np.stack([ur, vr], 1); bw = np.stack([np.linspace(ur[-1], 0, 40), np.full(40, vb)], 1); h = np.vstack([td[::-1], r[1:], bw[1:]]); h = h[1:] if abs(h[0, 0]) < 1e-9 else h
    kn = np.vstack([h, (h[:-1]*[-1, 1])[::-1]]); kn = kn[np.r_[True, np.linalg.norm(np.diff(kn, axis=0), axis=1) > 1e-6]]; panel('Karet_Kaki', k, kn, 'Plastik', naik=.0025, tebal=.005, r=.0016, tepi=.005)
def tinggi():
    """Tinggi lantai: tengah dari S dan R (z .284 di s .42, .3205 di s .59), tepi karet dari garis S pada x .160."""
    from .bantu import baca
    d = K['G']['dek']; i = np.argsort(d[:, 1]); zd = lambda s: np.interp(s, d[i, 1], d[i, 2]); e = np.array(baca('SD', [(60,420),(140,440),(220,432),(400,410),(560,385),(700,358),(840,330),(1020,297),(1211,262)], .160)); ze = lambda s: np.where(s > e[-1, 0], zd(s)+(e[-1, 1]-zd(e[-1, 0])), np.where(s < e[0, 0], zd(s)+(e[0, 1]-zd(e[0, 0])), np.interp(s, e[:, 0], e[:, 1])))
    zc = lambda s: .286+.2147*np.maximum(np.asarray(s, float)-.42, -.03); xe = lambda s: np.interp(s, [.318, .42, .60, .70, .75, .80], [.160, .160, .161, .163, .170, .180]); return zc, ze, xe, zd
def lantai():
    """Lantai karet bertekstur yang menanjak ke belakang, bibir hitam polos sampai garis sill, lekuk ke kolom jok, lambang oval."""
    from . import bodi_belakang as bb
    zc, ze, xe, zd = tinggi(); S = [.318,.350,.390,.440,.500,.560,.620,.680,.730,.770,.800]; F_ = lambda x, s: float(zc(s)+(ze(s)-zc(s))*min(1., abs(x)/float(xe(s)))**3); K['tinggi'] = F_
    c = [[(float(xe(s))*f, s, F_(float(xe(s))*f, s)) for s in S] for f in (0, .35, .70, .90, 1.)]
    K['lantai'] = q = Kulit(c, simetris=True, ke=(0, 0, 1)); e = np.linspace(0, 1, 60); kn = np.vstack([np.stack([np.ones(60), e], 1), np.stack([np.linspace(1, -1, 24)[1:-1], np.ones(22)], 1), np.stack([-np.ones(60), e[::-1]], 1), np.stack([np.linspace(-1, 1, 24)[1:-1], np.zeros(22)], 1)])
    panel('Lantai_Karet', q, kn, 'Lantai_Karet', celah=0, tebal=.004, r=.0012, jarak=.010, tepi=.008, uvs=lambda U: np.stack([U[:, 0]*q.Lu/.12, U[:, 1]*q.Lv/.12], 1))
    d = K['G']['dek']; i = np.argsort(d[:, 1]); xd = lambda s: np.interp(s, d[i, 1], d[i, 0]); bm = bmesh.new(); ss = np.linspace(.322, .752, 90); gx, gz = [np.convolve(np.pad(np.interp(np.linspace(.300, .800, 126), d[i, 1], d[i, c_]), 7, 'edge'), np.hanning(17)[1:-1]/np.hanning(17).sum(), 'valid') for c_ in (0, 2)]; gs = np.linspace(.300, .800, 126); xd = lambda s: np.interp(s, gs, gx); zd = lambda s: np.interp(s, gs, gz)
    for sx in (1, -1):
        L = []
        for s in ss:
            w = min(1., max(0., (s-.322)/.040))*min(1., (.752-s)/.030+.05); xo, zo = float(xd(s))+.0008, float(zd(s)); X_, Z_ = xo+(float(xe(s))-xo)*max(w, .15), zo+(float(ze(s))-zo)*w
            L.append([bm.verts.new(B(sx*x, s, z)) for x, z in ((X_-.006, Z_-.0030), (X_-.0006, Z_+.0002), (X_+.0014, Z_-.0008), (X_+(xo-X_)*.45, Z_-(Z_-zo)*.35), (xo-.0018, .5*Z_+.5*zo), (xo-.0022, zo+.0004), (xo-.0060, zo-.0030))])
        for a, b in zip(L, L[1:]):
            for j in range(6): bm.faces.new((a[j], a[j+1], b[j+1], b[j]))
    arah(bm, lambda c: Vector((1 if c.x > 0 else -1, 0, 1))); new_obj('Bibir_Lantai', bm, 'Plastik', sharp_angle=50)
    # lekuk (fillet) antara panel hitam dan lantai: kolom jok dan panel depan
    def lekuk(nama, kl, us, r=.011, maks=.80):
        P = []
        for u in us:
            vs = np.linspace(.45, 1, 90); q_ = kl.p(np.stack([vs*0+u, vs], 1)); h = np.array([p[2]-F_(p[0], p[1]) for p in q_]); j = int(np.argmin(np.abs(h))); p = q_[j]; n = kl.pn([[u, vs[j]]])[1][0]; m = np.array([n[0], n[1], 0]); m /= max(np.linalg.norm(m), 1e-9)
            if abs(h[j]) > .006 or p[1] > maks: continue
            P_ = min(1., .15+.85*min(abs(u-us[0]), abs(u-us[-1]))/.10, .15+max(0., (maks-p[1]))/.05); rr = r; r_ = rr*P_
            a = p+np.array([0, 0, r_])+n*.0004; o = p+m*r_; o[2] = F_(o[0], o[1])+.0006; w = p+m*.0004+np.array([0, 0, .0006]); P.append([a*(1-t)**2+w*2*t*(1-t)+o*t*t for t in np.linspace(0, 1, 7)])
        bm = bmesh.new(); V = [[bm.verts.new(B(*x)) for x in L] for L in P]
        for a, b in zip(V, V[1:]):
            for j in range(6): bm.faces.new((a[j], a[j+1], b[j+1], b[j]))
        arah(bm, lambda c: Vector((0, 0, 1))); new_obj(nama, bm, 'Plastik', sharp_angle=60)
    lekuk('Lekuk_Kolom', bb.K['kolom'], np.linspace(-.92, .92, 120)) if 'kolom' in bb.K else None; lekuk('Lekuk_Depan', K['dalam'], np.linspace(-.90, .90, 90))
    # lambang oval di tengah + dua sumbat baut
    bm = bmesh.new(); g = lambda x, s, n: B(x, s, F_(x, s)+n)
    for a, b, h in ((.039, .0120, .0011), (.034, .0088, .0004)): V = [bm.verts.new(g(math.sin(t)*b, .507+math.cos(t)*a, h if h > .001 else .0016)) for t in np.linspace(0, math.tau, 40, endpoint=False)]; W = [bm.verts.new(g(math.sin(t)*(b+.0012), .507+math.cos(t)*(a+.0012), -.0004)) for t in np.linspace(0, math.tau, 40, endpoint=False)]; bm.faces.new(V); [bm.faces.new((V[k], V[(k+1) % 40], W[(k+1) % 40], W[k])) for k in range(40)]
    for i in range(3):
        for j in range(7): add_cyl(bm, g((i-1)*.0060, .489+j*.0060, 0), g((i-1)*.0060, .489+j*.0060, .0030), .0021, seg=10)
    for sx in (1, -1): V = [bm.verts.new(g(sx*(.098+math.sin(t)*.0050), .573+math.cos(t)*.0105, .0010)) for t in np.linspace(0, math.tau, 24, endpoint=False)]; bm.faces.new(V)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); new_obj('Lantai_Lambang', bm, 'Satin_Hitam', sharp_angle=30)
