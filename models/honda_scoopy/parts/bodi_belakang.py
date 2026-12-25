"""Bodi belakang, kolom jok, jok."""
import math
import numpy as np
from .panel import tri, halusi, T
from . import garis
from .permukaan import Kulit, panel, rapat, lengkung, pita, geser_uv, tempel, tempel_foto, faset
from .common import ellipse_2d, rounded_rect_2d
K = {}
X = lambda u, v, x: np.array(tri(S=(u, v), x=x))
def siapkan():
    G = garis.hitung(['gp','ekor','ekor_bwh','kolom_bwh'], False); K['G'] = G
    tl = [(1772,752,.055),(1812,768,.055),(1858,797,.055),(1897,843,.055),(1930,882,.055),(1926,923,.055)]
    r1 = [X(*p) for p in tl]; r0 = [p*[0, 1, 1]+[0, .010, 0] for p in r1]
    R = [[(1735,767,.096),(1795,787,.099),(1842,818,.101),(1876,856,.102),(1899,890,.100),(1918,923,.095)],
      [(1690,775,.128),(1735,795,.139),(1775,826,.148),(1797,860,.152),(1815,900,.148),(1835,939,.133)],
      [(1600,779,.157),(1640,805,.176),(1680,845,.193),(1710,885,.199),(1725,925,.194),(1740,960,.176)],
      [(1500,781,.172),(1530,815,.195),(1560,860,.211),(1590,905,.217),(1600,945,.215),(1610,973,.200)],
      [(1400,795,.180),(1420,830,.205),(1440,880,.218),(1460,925,.222),(1475,965,.220),(1490,993,.212)],
      [(1300,823,.181),(1318,860,.204),(1338,905,.216),(1358,950,.220),(1372,985,.219),(1390,1010,.213)],
      [(1235,862,.176),(1250,905,.200),(1275,950,.212),(1300,1000,.216),(1318,1045,.215),(1326,1086,.214)],
      [(1170,903,.158),(1178,935,.176),(1195,970,.190),(1215,1010,.200),(1235,1055,.203),(1250,1102,.203)],
      [(1090,912,.130),(1102,945,.150),(1120,975,.169),(1148,1003,.186),(1172,1045,.194),(1195,1105,.196)],
      [(1020,916,.110),(1030,945,.122),(1045,975,.142),(1070,1010,.160),(1090,1050,.170),(1110,1105,.174)]]
    K['blk'] = Kulit([r0, r1]+[[X(*p) for p in r] for r in R], simetris=True, ke=(0, 1, .3))
    c0 = [(985,922),(987,945),(993,970),(1001,1000),(1003,1040),(999,1085),(994,1142),(990,1238)]
    # denah depan dari S+R+A: muka sempit +-36 mm, sudut di x .05, lalu miring ke x .133 pada s0+.051
    r0 = [X(*p, 0) for p in c0]; r1 = [p+[.036, .004, 0] for p in r0]; r2 = [p+[.053, .013, 0] for p in r0]; r3 = [p+[.088, .032, 0] for p in r0]
    C = [[(1040,919,.111),(1045,945,.119),(1052,975,.126),(1060,1008,.132),(1064,1050,.137),(1064,1095,.138),(1060,1142,.137),(1060,1236,.135)],
      [(1090,914,.130),(1100,945,.146),(1118,975,.162),(1130,1005,.173),(1136,1045,.179),(1130,1085,.177),(1112,1130,.168),(1108,1226,.163)],
      [(1170,903,.158),(1178,940,.177),(1188,972,.189),(1200,1005,.197),(1213,1041,.198),(1226,1075,.196),(1212,1135,.186),(1165,1190,.172)]]
    K['kolom'] = Kulit([r0, r1, r2, r3]+[[X(*p) for p in r] for r in C], simetris=True, ke=(0, -1, 0))
    # jok: garis tengah x tepi bawah, bentuk bahu superelips
    tp = [(985,903),(990,858),(1026,784),(1080,742),(1150,731),(1250,731),(1350,720),(1450,698),(1540,686),(1650,681),(1720,683),(1762,700),(1783,724)]
    bw = [(.045,.586,.584),(.085,.604,.590),(.112,.640,.597),(.133,.690,.605),(.154,.745,.614),(.172,.832,.666),(.180,.920,.704),(.179,1.0,.717),(.172,1.09,.7245),(.157,1.18,.727),(.139,1.25,.728),(.112,1.310,.729),(.060,1.345,.731)]
    global BW; BW = bw
    J = [[] for _ in range(8)]
    for i, (a, b) in enumerate(zip(tp, bw)):
        a = X(*a, 0); b = np.array(b); f = min(1., i/3.) if i < 6 else min(1., (12-i)/2.5+.25)
        for j, g in enumerate(np.linspace(0, 1, 8)):
            t = g*math.pi/2; e = 1.0-(.10+.20*min(i/9, 1))*f; cx = math.sin(t)**(1.0-.06*f); cz = max(math.cos(t), 0)**e; J[j].append(np.array([b[0]*cx*(1+.03*f*math.sin(2*t)), a[1]+(b[1]-a[1])*(1-math.cos(t))**1.15, b[2]+(a[2]-b[2])*cz]))
    K['jok'] = Kulit(J, simetris=True, ke=(0, 0, 1))
def bangun():
    siapkan(); G = K['G']; kb, kk, kj = K['blk'], K['kolom'], K['jok']; hl = halusi
    nb = len(kb.tu); ub = lambda i: kb.tu[nb//2+i]
    f = lambda px: kb.foto('S', px)
    # potongan panel di satu kulit induk
    gp = kb.titik(hl(G['gp'], 40)); ek = kb.titik(hl(G['ekor'], 30)); eb = kb.titik(hl(G['ekor_bwh'], 12))
    sn = f(lengkung([(1792,854),(1800,843),(1826,821),(1832,820),(1850,826),(1868,840),(1885,862),(1897,884),(1893,888),(1870,890),(1845,891),(1836,889),(1815,877),(1800,865)], 3)); K['sein_uv'] = sn
    tipis = f([(1700,775),(1740,784),(1790,802),(1826,820)])
    bw = np.stack([np.linspace(eb[-1, 0], ub(8), 90), np.ones(90)], 1)
    gr = f([(1326,1086),(1280,1095),(1229,1105)]); at = np.stack([np.linspace(gp[0, 0], tipis[0, 0], 60), np.zeros(60)], 1); gp0 = gp.copy(); gp0[0, 1] = 0
    gpb = f([(1213,1045),(1226,1056),(1234,1078),(1231,1100)])
    # sisi: atas -> garis tipis -> sein -> ekor bawah -> tepi bawah -> gr -> dek -> gp
    i0 = int(np.argmin(((sn-tipis[-1])**2).sum(1))); i1 = int(np.argmin(((sn-eb[0])**2).sum(1))); n = len(sn); a, b = i0, i1; j1 = [k % n for k in range(a, a+n) if (k-a) <= (b-a) % n]; j2 = [k % n for k in range(a, a-n, -1) if (a-k) <= (a-b) % n]
    dpn = lambda j: kb.p(sn[j])[:, 1].mean(); sd, sb = (j1, j2) if dpn(j1) < dpn(j2) else (j2, j1)
    panel('Bodi_Samping', kb, np.vstack([at[:-1], tipis[:-1], sn[sd], eb, bw[1:-1], gr, gpb[::-1], gp0[::-1][:-1]]), cermin=True, tepi=.005)
    # ekor bawah: cincin di sekitar lampu, simetris
    lp = bentuk_lampu(kb); kn = np.vstack([tipis[::1], sn[sb], eb, [[eb[-1, 0]*.5, 1.]]]); ekk = ek[::1]
    lw = lp['bwh_luar']; isi = np.vstack([ek[-1:], lw]);  # tepi bawah lampu bawah dari sudut kanan ke tengah
    ks = np.vstack([kn, [[0, 1.]], kn[::-1]*[-1, 1], ekk*[-1, 1], lw*[-1, 1], lw[::-1][1:], ekk[::-1]])
    panel('Ekor_Bawah', kb, ks, tepi=.004)
    # penutup ekor tengah sampai garis ekor, dengan jendela sabit
    at = np.stack([np.linspace(ek[0, 0], 0, 14), np.linspace(ek[0, 1], .0, 14)**1.0], 1); sk = lp['sekat_atas']
    panel('Ekor_Atas', kb, np.vstack([ek[::-1], at[1:], (at[:-1]*[-1, 1])[::-1], ek[1:]*[-1, 1], sk[::1]*[-1, 1], sk[::-1][1:]]), lubang=[lp['sabit']], tepi=.004)
    lampu_belakang(kb, lp); from .permukaan import alas; alas('Alas_Sambungan', kb, gp0[1:-1], w=.012, cermin=True); alas('Alas_Ekor', kb, ek[1:-1], w=.008, cermin=True); alas('Alas_Ekor_Bawah', kb, eb[1:-1], w=.008, cermin=True)
    # kolom jok
    g = kk.titik(hl(G['gp'], 40)); kbw = kk.foto('S', hl([(1211,1040),(1195,1047),(1165,1070),(1130,1105),(1112,1129),(1094,1136),(1056,1140),(1030,1141.5),(1009,1142)], 40)); g[0, 1] = 0; g = np.vstack([g, kbw[:1]])
    dw = np.stack([np.linspace(kbw[-1, 0], 0, 20), np.full(20, kbw[-1, 1])], 1); K['kbw'] = kbw
    h = np.vstack([[[0, 0]], np.stack([np.linspace(.05, g[0, 0], 20), np.zeros(20)], 1), g[1:], kbw[1:], dw[1:]]); panel('Kolom_Jok', kk, np.vstack([h, (h[1:-1]*[-1, 1])[::-1]]), tepi=.005)
    sm = np.stack([np.ones(40), np.linspace(kbw[0, 1], 1, 40)], 1); hb = np.vstack([dw[::-1][:-1], kbw[::-1][:-1], sm]); hb = np.vstack([hb, [[0, 1.]], (hb[1:]*[-1, 1])[::-1]]); panel('Kolom_Hitam', kk, hb, 'Plastik', naik=-.0012, tepi=.005)
    from .permukaan import alas, geser_kulit; alas('Alas_Kolom', kk, kbw[:-1], 'Plastik', w=.012, naik=-.0034, cermin=True); alas('Alas_Kolom_GP', kk, g[1:-1], 'Plastik', w=.012, naik=-.0034, cermin=True)
    for nm, kl, lo, hi in (('Inti_Gelap_Kolom', kk, .03, .97), ('Inti_Gelap_Bodi', kb, .06, .93)): ki = geser_kulit(kl, lambda q: np.full(len(q), -.0170), 41, 41); o = np.linspace(-.97, .97, 50); v_ = np.linspace(lo, hi, 40); panel(nm, ki, np.vstack([np.stack([o, np.full(50, lo)], 1), np.stack([np.full(40, .97), v_], 1)[1:-1], np.stack([o[::-1], np.full(50, hi)], 1), np.stack([np.full(40, -.97), v_[::-1]], 1)[1:-1]]), 'Gelap', celah=0, tebal=.0015, r=0, jarak=.02, tepi=.015)
    jok(kj)
def bentuk_lampu(kb):
    """Garis lampu belakang bulat (dibaca dari foto B4 dan E1): sabit atas + bola bawah."""
    B = lambda px: kb.foto('B', px)
    sab = B([(2568,903),(2561,880),(2560,855),(2567,833),(2580,820),(2595,815),(2620,823),(2645,843)]); dal = B([(2598,893),(2598,875),(2604,858),(2616,844),(2632,840)])
    bw = B([(2581,923),(2595,942),(2615,960),(2640,977),(2667,988),(2690,992),(2708,986)]); sk = B([(2581,923),(2600,911),(2620,903),(2622,888),(2636,873),(2655,859)])
    def simp(q):           # lengkung setengah berakhir datar di garis tengah
        q = q[q[:, 0] > .012]; e = np.array([[0, q[-1, 1]+(q[-1, 1]-q[-2, 1])*.25*0]]); return lengkung(np.vstack([q, e]), 5, False)
    s, d, b, k = simp(sab), simp(dal), simp(bw), simp(sk); m = lambda q: q*[-1, 1]
    return dict(sabit=np.vstack([s, m(s)[::-1][1:], m(d), d[::-1][1:]]), bwh_luar=b[1:], sekat_atas=k, bawah=np.vstack([k, m(k)[::-1][1:], m(b)[1:-1], b[::-1][:-1]]), k=k)
def lampu_belakang(kb, lp):
    """Kaca merah, reflektor bertitik, mangkuk berfaset, dan batang tiga blok (foto resmi 01)."""
    uvb = np.array(lp['bawah']); tg = np.abs(uvb[:, 0]).max(); v0 = uvb[np.abs(uvb[:, 0]) < tg*.12][:, 1].min(); v1 = uvb[:, 1].max(); vv = lambda f: v0+(v1-v0)*f
    kot = lambda x0, x1, f0, f1, r=.2: np.array([(tg*(x0+(x1-x0)*(.5+a)), vv(f0+(f1-f0)*(.5+b))) for a, b in rounded_rect_2d(1, 1, r, 5)])
    mk = np.array([(tg*.62*math.cos(a), vv(.335)+(vv(.665)-vv(.335))*math.sin(a)*(1. if math.sin(a) > 0 else .84)) for a in np.linspace(0, math.tau, 56, endpoint=False)])
    for nm, c, lb in (('Sabit', lp['sabit'], ()), ('Bulat', uvb, [mk])):
        panel('Lampu_Blk_'+nm, kb, c, 'Kaca_Merah', celah=.0012, naik=.0012, tebal=.003, r=.0014, tepi=.003, jarak=.006); panel('Lampu_Blk_Dasar_'+nm, kb, c, 'Merah_Dalam', lubang=lb, celah=.0015, naik=-.012, tebal=.002, r=0, belakang=True, tepi=.004)
    faset('Lampu_Blk_Mangkuk', kb, mk, 'Merah_Dalam', dalam=.016, sel=.0052, tonjol=.0022, tepi=.014, naik=-.0105)
    panel('Lampu_Blk_Batang', kb, kot(-.55, .55, .02, .44, .24), 'Merah_Dalam', naik=-.0078, tebal=.010, r=.0012, tepi=.003, jarak=.005)
    for i, x in enumerate((-.42, -.13, .16)): panel('Lampu_Blk_Blok_%d' % (i+1), kb, kot(x, x+.26, .12, .39, .12), 'Merah_Nyala', naik=-.0062, tebal=.004, r=.0008, tepi=.002, jarak=.004)
    du, dv = kb.turun([[0, .5]]); h = kb.titik([(0, 1.3917, .7229)])[0]; du, dv = kb.turun([[0, h[1]]]); eu, ev = .0290/np.linalg.norm(du), .0054/np.linalg.norm(dv); s = 1 if du[0][0] > 0 else -1
    tempel('Teks_Honda_Ekor', kb, [(eu*s, h[1]-ev), (-eu*s, h[1]-ev), (-eu*s, h[1]+ev), (eu*s, h[1]+ev)][::1] if False else [(-eu*s, h[1]-ev), (eu*s, h[1]-ev), (eu*s, h[1]+ev), (-eu*s, h[1]+ev)], 'Teks_Honda_Hitam', naik=.0005)
    # pita samping dan tulisan SCOOPY
    tempel_foto('Pita_Samping', kb, 'S', [(1452, 918), (1815, 866), (1815, 904), (1452, 956)], 'Pita_Samping', n=36); tempel_foto('Teks_Scoopy_Samping', kb, 'S', [(1650, 893.5), (1758, 878), (1760, 897), (1652, 912.5)], 'Teks_Scoopy_Sisi', naik=.0008, balik=True)
    q = np.array(K['sein_uv']); panel('Sein_Blk_Kaca', kb, q, 'Kaca_Bening', celah=.0045, naik=.0005, tebal=.002, cermin=True, tepi=.003, jarak=.006); sein_dalam(kb, q)
    g, _ = geser_uv(kb, rapat(q, kb, .003), .0045); panel('Sein_Blk_Bingkai', kb, q, 'Hitam_Kilap', lubang=[g[::1]], celah=.0004, tebal=.008, naik=.0008, cermin=True, tepi=.003)
def sein_dalam(kb, q):
    """Isi sein belakang: reflektor berfaset, lensa susu di tengah, bohlam oranye di baliknya."""
    import bmesh
    from mathutils import Matrix
    from .common import B, new_obj
    g, _ = geser_uv(kb, rapat(q, kb, .003), .0050); faset('Sein_Blk_Reflektor', kb, g, 'Reflektor', dalam=.016, sel=.0050, tonjol=.0016, tepi=.014, naik=-.0030, cermin=True); panel('Sein_Blk_Dasar', kb, q, 'Plastik', celah=.0030, naik=-.0205, tebal=.002, r=0, cermin=True, tepi=.003)
    c = g.mean(0); i = c+(g-c)*.60; panel('Sein_Blk_Lensa', kb, i, 'Kaca_Susu', naik=-.0070, tebal=.0016, r=.0007, cermin=True, tepi=.003, jarak=.005); P, n = kb.pn((c+(q[0]-c)*.12)[None]); bm = bmesh.new()
    for s in (1, -1): p = P[0]-n[0]*.0135; bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=.0065, matrix=Matrix.Translation(B(p[0]*s, p[1], p[2])))
    new_obj('Sein_Blk_Bohlam', bm, 'Bohlam_Kuning', sharp_angle=60)
def jok(kj):
    n = 160; a = np.stack([np.ones(n), np.linspace(0, 1, n)], 1); d = np.stack([np.linspace(1, -1, 40), np.ones(40)], 1); kn = np.vstack([a, d[1:-1], (a*[-1, 1])[::-1], (d*[-1, 0])[1:-1]*[1, 1]])
    panel('Jok', kj, kn, 'Jok_Cokelat', celah=0, r=.004, tebal=.010, jarak=.007, tepi=.006, uvs=lambda U: np.stack([U[:, 0]*kj.Lu*6, U[:, 1]*kj.Lv*6], 1))
    b = np.stack([np.full(100, .985), np.linspace(.0, 1, 100)], 1)
    dp = kj.foto('S', [(1080,743),(1060,770),(1035,800),(1013,840),(1001,872),(998,900)]); tg = kj.foto('S', [(1538,689),(1534,705),(1523,727),(1507,750),(1491,769)]); bl = kj.foto('S', [(1765,699),(1735,700),(1700,702),(1665,708),(1635,720),(1612,737),(1598,753),(1590,766)])
    ln = lambda q: rapat(lengkung(q, 8, False), kj, .004, False)
    dpn = np.vstack([[[0, dp[0, 1]-.0012]], [[dp[0, 0]*.5, dp[0, 1]-.0010]], dp])
    for nm, q in (('Depan', dpn), ('Tengah', np.vstack([[[0, tg[0, 1]+.012]], [[tg[0, 0]*.5, tg[0, 1]+.008]], tg])), ('Belakang', bl)): pita('Jahit_'+nm, kj, ln(q), ellipse_2d(.0011, .0008, 8), 'Benang', cermin=True, naik=.0004)
