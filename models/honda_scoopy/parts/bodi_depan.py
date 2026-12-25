"""Topeng depan, sisi perisai kaki, sill lantai (cat bodi)."""
import numpy as np
from .panel import tri, kurva, di, halusi, T
from . import garis
from .permukaan import Kulit, panel, rapat, lengkung, pita, geser_uv
K = {}                                       # kulit induk dipakai bersama
def zdi(k, z):                               # titik lengkung pada tinggi z
    k = np.asarray(k); i = np.argsort(k[:, 2]); return np.array([np.interp(z, k[i, 2], k[i, a]) for a in range(3)])
def siapkan():
    G = garis.hitung(['kaca','sekat','lengkung','bibir','dek','sill'], False); K['G'] = G
    g = G['kaca']; G['kaca'] = np.vstack([g[:-2], [[.060, .066, .757], [.030, .0595, .7495], T['kaca_bwh']]])
    sk, kc, lk, bb = G['sekat'], G['kaca'], G['lengkung'], G['bibir']
    # tonjolan penampang sisi menurut tinggi (dari titik sein yang diukur)
    zb = [.45, .52, .57, .62, .67, .74, .80, .86, .92]; ab = [.006, .008, .020, .046, .045, .026, .016, .012, .006]
    def sisi(F, R, z, n=4):
        F, R = np.array(F, float), np.array(R, float); d = R-F; h = d*[1, 1, 0]; l = np.linalg.norm(h); m = np.array([h[1], -h[0], 0])/max(l, 1e-6); a = np.interp(z, zb, ab); o = []
        for t in np.linspace(0, 1, n+1): o.append(F+d*t+m*a*np.sin(np.pi*min(t**.80, 1.))*1.0)
        return o
    # strip sisi: tepi depan = sekat + lengkung + sill, tepi belakang = bibir + dek
    F = [di(sk, t) for t in (0, .14, .28, .42, .56, .70, .85)]+[tuple((sk[-1]+lk[0])/2)]+[di(lk, t) for t in (.10, .22, .36, .52, .68, .84)]; R = [di(bb, t) for t in (0, .09, .17, .25, .33, .41, .49, .55, .60, .66, .73, .80, .87, .935)]
    F += [T['ls_dpn']]; R += [T['ls_blk']]
    X = lambda uv, x: tri(S=uv, x=x)
    F += [X(p, x) for p, x in (((650,1270),.158),((680,1303),.156),((712,1329),.156),((760,1344),.160),((850,1343),.164),((960,1318),.170),((1050,1294),.178),((1140,1284),.190),((1220,1254),.204),((1290,1212),.212),((1352,1180),.215),((1420,1150),.215))]
    R += [X(p, x) for p, x in (((688,1202),.181),((703,1222),.177),((725,1242),.173),((770,1260),.170),((850,1255),.170),((960,1238),.171),((1050,1220),.173),((1140,1198),.180),((1195,1165),.188),((1232,1100),.196),((1300,1066),.208),((1375,1040),.213))]
    ctl = [[] for _ in range(6)]
    for i, (f, r) in enumerate(zip(F, R)):
        z = (f[2]+r[2])/2
        if i <= 14: c = sisi(f, r, z)
        else:
            f, r = np.array(f), np.array(r); c = [f+(r-f)*t+np.array([.010+.006*min(1, (i-14)/3), 0, 0])*np.sin(np.pi*t**.75) for t in np.linspace(0, 1, 5)]
        ctl[0].append(np.array(c[0])*2-np.array(c[1])+(np.array(c[2])-2*np.array(c[1])+np.array(c[0]))*.7)
        for k in range(5): ctl[k+1].append(c[k])
    K['ctl_sisi'] = ctl
    K['sisi'] = Kulit(ctl, ke=(1, -.3, 0))
    # topeng simetris: tengah, antara, tepi kaca, sekat, luar
    zs = [.905, .880, .850, .820, .795, .770, .748, .715, .680, .650, .616]; m = [[] for _ in range(6)]
    S0 = lambda uv: np.array(tri(S=uv, x=0)); tg = np.array([S0(p) for p in ((430,731),(427,760),(424,795),(420,830),(419,858),(422,874))])
    for z in zs:
        q = zdi(sk, z); lr = K['sisi'].p(K['sisi'].titik([q]))[0]; u = K['sisi'].titik([q])[0]; luar = K['sisi'].p([u+[.12, 0]])[0]
        if z > .748: k = zdi(kc, z); c = np.array([0, k[1]-.35*k[0]-.012, z])
        else: c = zdi(tg, z); c[0] = 0; k = np.array([q[0]*.62, 0, z]); k[1] = c[1]+(q[1]-c[1])*.36
        a = np.array([k[0]*.52, c[1]+(k[1]-c[1])*.26, z])
        for j, p in enumerate((c, a, k, q, luar)): m[j].append(p)
    K['topeng'] = Kulit(m[:5], simetris=True, ke=(0, -1, 0))
def bangun():
    siapkan(); G = K['G']; ks, kt = K['sisi'], K['topeng']
    hl = lambda c, n: halusi(c, n); s = ks.titik(hl(G['sekat'], 60)); u0 = ks.tu[1]; vls = ks.tv[14]
    # sisi: sekat -> tepi depan -> garis ls -> bibir
    v = np.linspace(s[-1, 1], vls, 40); dpn = np.stack([np.full(40, u0), v], 1); blk = np.stack([np.ones(60), np.linspace(vls, .0, 60)], 1)
    sn = ks.foto('S', lengkung([(492,748),(478,752),(462,766),(448,790),(441,812),(440,835),(446,852),(460,866),(472,873),(478,866),(477,845),(477,820),(482,795),(490,772),(494,757)], 4)); K['sein'] = sn
    kl = [ks.foto('A', lengkung(q, 4)) for q in ([(2834,1055),(2848,1058),(2872,1078),(2888,1096),(2891,1106),(2878,1104),(2852,1088),(2838,1070)], [(2867,1108),(2880,1110),(2890,1115),(2898,1138),(2896,1150),(2884,1149),(2873,1140),(2867,1122)])]
    panel('Perisai_Kanan', ks, np.vstack([s, dpn[1:], blk]), lubang=[sn]+kl); panel('Perisai_Kiri', ks, np.vstack([s, dpn[1:], blk]), lubang=[sn], cermin='saja')
    for i, q in enumerate(kl): panel(f'Klakson_Lubang_{i+1}', ks, geser_uv(ks, rapat(q, ks, .002), -.004)[0], 'Plastik', celah=0, naik=-.007, r=0)
    gr_ = ks.foto('S', lengkung([(654,552),(662,575),(663,598),(652,628),(632,658),(610,680),(604,680),(622,655),(641,625),(651,598),(651,575),(645,552)], 4)); panel('Garis_Perisai', ks, gr_, 'Garis_Krem', celah=0, naik=.0003, tebal=.0002, r=0, belakang=False, cermin=True)
    c_ = ks.foto('S', [(589,674),(616,674),(616,705),(589,705)]); from .permukaan import tempel; tempel('Bintang_Perisai', ks, c_, 'Bintang_Krem', naik=.0005, cermin=True)
    v = np.linspace(vls, 1, 60); vb = np.linspace(vls, ks.titik([tri(S=(1232,1100), x=.196)])[0, 1], 60); vf = np.linspace(vls, ks.titik([tri(S=(1290,1212), x=.212)])[0, 1], 60)
    uj = ks.foto('S', [(1326,1086),(1312,1108),(1298,1133),(1284,1156),(1278,1168),(1284,1176),(1300,1183),(1308,1188),(1304,1198)]); gr = ks.foto('S', [(1236,1104),(1280,1095)])
    lb = ks.foto('S', lengkung([(1245,1186),(1246,1200),(1238,1218),(1224,1238),(1213,1242),(1213,1228),(1220,1210),(1232,1192)], 4))
    panel('Sill', ks, np.vstack([np.stack([np.full(60, u0), vf], 1), uj[::-1], gr[::-1], np.stack([np.ones(60), vb[::-1]], 1)]), lubang=[lb], cermin=True)
    a = kt.titik(hl(G['sekat'], 60)); k = kt.titik(hl(G['kaca'], 60)); k[-1, 0] = 0; bw = np.stack([np.linspace(a[-1, 0], 0, 10), np.linspace(a[-1, 1], 1., 10)], 1)
    kn = np.vstack([a, bw[1:-1]]); kr = kn[::-1]*[-1, 1]; kc = np.vstack([k[::-1][1:]*1, []]) if False else k
    kontur = np.vstack([kn, [[0, 1.]], kr, kc*[-1, 1], kc[::-1][1:]])
    panel('Topeng', kt, kontur)
    from .permukaan import alas; alas('Alas_Sekat', kt, a[2:-1], cermin=True)
