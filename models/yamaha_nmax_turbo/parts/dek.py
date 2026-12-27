"""Dek dalam NMAX: dua kantong (kiri terbuka dengan colokan, kanan berlaci), lis perak V, konsol kunci pintar, kolom tengah, terowongan, bordes."""
import math
import bmesh, numpy as np
from mathutils import Vector
from . import common
from .common import B, new_obj, HALF_WB
from .alat import bulat, baut, putar, rangka3
from .bantu import cor, cekung, papan
from .garis import t3, geser, dekat
from .tambal import panel, garis as lurus, sambung, halus, loft, contoh, pot, tetap
from . import bodi_depan as bd, bodi_belakang as bb
A = lambda *p: np.array(p, float); H = lambda *P, n=31: halus(np.array(P, float), n); P_ = {}
def titik():
    if P_: return P_
    kC = bd.S['kC']; z = lambda v: np.interp(-v, -kC[:, 2], np.arange(len(kC)))
    def kc(a, b, n=25): i = np.linspace(z(a), z(b), n); return np.stack([np.interp(i, np.arange(len(kC)), kC[:, k]) for k in range(3)], 1)+[-.0015, .0005, 0]
    p = dict(tal=A(.1075,.3934,.9308), tad=A(.0831,.4044,.9297), tbl=A(.0687,.4514,.8183), tbd=A(.0492,.4560,.8258), pda=A(.1103,.4442,.8582), pds=A(.0647,.4554,.7989), pdb=A(.0611,.3854,.6851), lbl=A(.1821,.4029,.8705), lal=A(.1914,.3898,.9350), ll=A(.2043,.4037,.8996), kc=kc)
    p['Cb'] = A(.168, .318, .6850); p['Ob'] = kc(.685, .684, 2)[0]; P_.update(p); return P_
def kantong():
    p = titik(); kc = p['kc']; I = sambung(H(p['pda'], (.0850,.4530,.8290), p['pds'], n=15), H(p['pds'], (.0640,.4230,.7450), p['pdb'], n=25)); C = H(p['lbl'], (.1790,.3800,.8000), (.1730,.3480,.7400), p['Cb'], n=41)
    hb = H(p['lbl'], (.150,.432,.8600), p['pda'], n=21); lp = lurus(p['Cb'], p['pdb'], (0, .006, 0), 21); ko = kc(.8740, .685, 41); ls = lurus(ko[-1], p['Cb'], (0, .004, 0), 15); at = lurus(p['lbl'], ko[0], (0, -.002, 0), 15)
    panel('Kantong_Muka', [dict(sisi=[hb, I, lp[::-1], C[::-1]], n=(17, 33), gembung=.003), dict(sisi=[C, ls[::-1], ko[::-1], at[::-1]], n=(33, 11), gembung=.003)], 'Plastik_Kulit', tajam=[C], r=.012, sudut=40, keluar=(0, -1, 0), tebal=.0026)
    J = sambung(H((.0850,.4260,.8640), (.0640,.4390,.8290), (.0570,.4420,.7989), n=15), H((.0570,.4420,.7989), (.0560,.4090,.7450), (.0550,.3700,.6851), n=25)); panel('Kantong_Dinding', [dict(sisi=[I, lurus(I[-1], J[-1], n=5), J[::-1], lurus(J[0], I[0], n=5)], n=(33, 5))], 'Plastik_Kulit', tebal=.002, keluar=(-1, -.3, 0), sudut=40)
    o2 = kc(.921, .8740, 15); u = tetap(sambung(contoh(lurus(p['lbl'], p['ll'], n=9), 15), contoh(lurus(p['ll'], p['lal'], n=9), 15))); panel('Kantong_Tepi', [dict(sisi=[o2, at[::-1], u, lurus(p['lal'], o2[0], n=9)], n=(29, 11), gembung=.0005)], 'Plastik_Kulit', keluar=(0, -1, 0), tebal=.0026, sudut=40)
    # ceruk: kiri terbuka + colokan, kanan laci bertutup
    lub = [p['lal'], p['ll'], p['lbl'], A(.150,.432,.8600), p['pda'], A(.0950,.4180,.9000), p['tal']]; c = np.mean(lub, 0); L = np.array([(q[0], q[1], q[2]) for q in lub]); L = np.array(bulat3(L, [.008,.010,.014,.02,.016,.02,.012], 6)); n = A(-.10, -1, .06); n /= np.linalg.norm(n)
    for sg, nm in ((-1, 'Kiri'), (1, 'Kanan')):
        R = [L]+[c+(L-c)*k+n*d for k, d in ((.97, .004), (.94, .030), (.90, .074), (.82, .080))]; R = np.array(R)*[sg, 1, 1]; loft(f'Ceruk_{nm}', R, 'Gelap' if sg > 0 else 'Plastik', tutup=True, ujung=(False, True), tebal=.0015, sudut=40)
    q = c+n*.079; a = B(-(q[0]-n[0]*.02), q[1]+.02, q[2])-B(-q[0], q[1], q[2]); o = B(-c[0]-.004, q[1], c[2]-.010); b = bmesh.new(); putar(b, o, a, [(0, .0165), (.006, .0165), (.0075, .0150), (.0075, .0120), (.016, .0115), (.0175, .0100), (.0175, .0002)], 36); X = rangka3(o, (1, 0, 0), (0, 0, 1), a); cor(b, X, bulat([(-.006, .012), (.006, .012), (.004, .026), (-.004, .026)], .002, 4), (), .006, .012, .001, .001); new_obj('Colokan_Daya', b, 'Karet', sharp_angle=34)
    # laci kanan: tutup rata kulit, celah serong, pegangan cekung
    t = lambda k, d: c+(L-c)*k+n*d; T = t(.965, .0015); M = bidang_(L); xf = lambda P: np.array(P)
    up = [p['lal'], p['ll']*.75+p['lbl']*.25, A(.1700,.4180,.8790), A(.1000,.4240,.8860), p['tal']]; cc = np.mean(up, 0); up = np.array(bulat3(np.array(up), [.008,.008,.006,.005,.010], 6)); tutup_(up, cc, n, 'Laci_Tutup', -.0002)
def bidang_(L): return None
def bulat3(P, r, n):
    o = []; N = len(P)
    for i in range(N):
        q, a, b = P[i], P[i-1], P[(i+1) % N]; f = min(r[i], .48*np.linalg.norm(a-q), .48*np.linalg.norm(b-q)); da, db = (a-q)/np.linalg.norm(a-q)*f, (b-q)/np.linalg.norm(b-q)*f; o += [(q+da)*(1-t)**2+q*2*t*(1-t)+(q+db)*t*t for t in np.linspace(0, 1, n)]
    return o
def tutup_(L, c, n, nama, d):
    """Tutup cembung tipis dari kontur 3D: cincin menyusut ke pusat, tepi bulat."""
    Lp = L-((L-c)@n)[:, None]*n; w = lambda k: np.clip((k-.90)/.08, 0, 1); R = [c+(L*w(k)+Lp*(1-w(k))-c)*k+n*(d+h) for k, h in ((.975, .008), (.975, .0018), (.965, .0004), (.95, 0), (.8, 0), (.6, 0), (.4, 0), (.2, 0), (.02, 0))]; loft(nama, R, 'Plastik', tutup=True, ujung=(False, True), sudut=60)
def konsol():
    p = titik(); lu = H(p['tal'], (.0880,.4260,.8740), p['tbl'], n=31); da = H(p['tad'], (.0660,.4340,.8780), p['tbd'], n=31); ts = [lurus(p['tbl'], p['tbd'], (0, .0015, 0), 9), lurus(p['tad'], p['tal'], (0, .0015, 0), 9)]
    ka = p['kc'](.921, .920, 2)[0]; fa = sambung(lurus(p['tal'], p['lal'], n=17), lurus(p['lal'], ka, n=7)); fb = sambung(lurus(p['tad'], (.110,.3830,.9560), n=11), lurus((.110,.3830,.9560), (.190,.3720,.9610), n=13), lurus((.190,.3720,.9610), ka+[-.002, -.012, .018], n=7))
    panel('Lis_Perak', [dict(sisi=[lu, ts[0], da[::-1], ts[1]], n=(31, 7), gembung=.0025), dict(sisi=[fa, lurus(ka, fb[-1], n=9), fb[::-1], ts[1]], n=(25, 7), gembung=.002)], 'Abu_Lis', r=.004, tebal=.004, keluar=(0, -1, .3), sudut=36)
    # bibir perak dan kolom tengah
    def bus(x, s0, s1, z, n=25, e=2.6): t = np.linspace(0, math.pi/2, n); return np.stack([x*np.cos(t)**(2/e), s0+(s1-s0)*np.sin(t)**(2/e), np.full(n, z)], 1)
    b0 = bus(.0585, .4530, .4700, .8010); b0[0] = (.0665, .4515, .8150); b0[1:4, 2] += [.009, .004, .001]; bi = bus(.0425, .4470, .4590, .8070); bi[0] = (.0478, .4550, .8235); bi[1:4, 2] += [.009, .004, .001]
    panel('Bibir_Konsol', [dict(sisi=[b0, lurus(b0[-1], bi[-1], (0, 0, .001), 5), bi[::-1], lurus(bi[0], b0[0], n=5)], n=(25, 5), gembung=.0015)], 'Abu_Lis', simetris=True, tebal=.004, keluar=(0, -.3, 1), sudut=40)
    R = []
    for z, x, s0, s1 in ((.8010,.0590,.4505,.4700),(.7985,.0605,.4510,.4715),(.7930,.0605,.4490,.4692),(.7400,.0605,.4180,.4395),(.6900,.0605,.3870,.4100),(.6780,.0630,.3780,.4030),(.6700,.0690,.3640,.3955),(.6620,.0730,.3450,.3890),(.6530,.0725,.3420,.3830),(.6480,.0700,.3410,.3790)): r = bus(x, s0, s1, z); R.append(np.vstack([r*[-1, 1, 1], r[:-1][::-1]]))
    loft('Kolom_Tengah', np.array([halus(np.array(R)[:, j], 34) for j in range(49)]).transpose(1, 0, 2), 'Abu_Lis', tebal=.003, sudut=34)
    # baki hitam: lantai serong + dinding belakang
    jalur = [(.4600,.8060),(.4520,.8090),(.4470,.8100),(.4170,.8400),(.3880,.8690),(.3800,.8820),(.3740,.9100),(.3680,.9420)]; R = []
    for i, (s, z) in enumerate(jalur): f = i/(len(jalur)-1); e = pot(da[::-1], f, f, 2)[0]; w = np.interp(i, [0, 2, 4, 7], [.036, .0385, .0400, .0520]); g = np.interp(i, [0, 1, 2], [.2, .7, 1]); m = e+(A(w, s, z)-e)*A(.35, .55, .55)*g; R.append([e, m, A(w*1.04, s, z+.004*g), A(w*.94, s, z), A(0, s, z)])
    R = np.array(R); R = np.array([halus(R[:, j], 30) for j in range(5)]).transpose(1, 0, 2); R = np.array([np.vstack([r[a]*(1-t)+r[a+1]*t for a, n in ((0, 8), (1, 12), (2, 3), (3, 6)) for t in np.arange(n)/n]+[r[-1]]) for r in R]); loft('Baki_Konsol', [np.vstack([r*[-1, 1, 1], r[:-1][::-1]]) for r in R], 'Plastik_Kulit', tebal=.002, sudut=62)
    # kenop kunci pintar + tombol FUEL/SEAT
    o = B(0, .4170, .8400); v = (B(0, .3880, .8690)-B(0, .4470, .8100)).normalized(); u = Vector((1, 0, 0)); w = u.cross(v); w = w if w.dot(B(0, 1, 1)-B(0, 0, 0)) > 0 else -w; X = rangka3(o, u, v, w); P_['kunci'] = X
    b = bmesh.new(); cor(b, X, bulat([(-.0245, .034), (.0245, .034), (.0300, -.038), (.0240, -.0405), (-.0240, -.0405), (-.0300, -.038)], [.008,.008,.006,.008,.008,.006], 6), (), -.001, .0035, .001, .0016); new_obj('Kunci_Rumah', b, 'Satin_Hitam', sharp_angle=34)
    q = X(0, .0085); b = bmesh.new(); putar(b, q, w, [(.003, .0232), (.0075, .0232), (.0088, .0222), (.0088, .0212), (.0070, .0210)], 64); new_obj('Kunci_Cincin', b, 'Hitam_Kilap', sharp_angle=34)
    b = bmesh.new(); putar(b, q, w, [(.004, .0208), (.0092, .0208), (.0100, .0200), (.0100, .0142), (.0112, .0134), (.0125, .0126), (.0128, .0002)], 64); new_obj('Kunci_Piring', b, 'Perak', sharp_angle=34); papan('Kunci_Tulisan', lambda a, c, k=0.: q+u*a+v*c+w*(.01025+k), .0412, .0412, 'Kunci_Muka')
    R = []; ax = lambda t: math.radians(-28)
    d = (v*math.cos(math.radians(24))+u*math.sin(math.radians(24))).normalized(); g = d.cross(w)
    for t in np.linspace(0, 1, 18): y = .0205-.040*t; k = np.interp(t, [0, .12, .35, .6, 1], [.0048, .0068, .0050, .0036, .0024])*(1 if 0 < t < 1 else .5); h = np.interp(t, [0, .1, .3, .7, 1], [.016, .021, .0225, .0190, .0140]); R.append([(lambda z: (z.x, HALF_WB-z.y, z.z))(q+d*y+g*(k*math.cos(a))+w*(.011+(h-.011)*max(0, math.sin(a))**.8)) for a in np.linspace(math.pi, 0, 15)])
    loft('Kunci_Kenop', R, 'Perak', ujung=(True, True), sudut=46)
    for sg, tx in ((-1, 'FUEL'), (1, 'SEAT')):
        b = bmesh.new(); P = [(sg*.0022, -.0205), (sg*.0245, -.0185), (sg*.0262, -.0315), (sg*.0022, -.0345)]; cor(b, X, bulat(P, .0018, 4), (), .002, .0068, .0005, .0014); new_obj(f'Tombol_{tx}', b, 'Hitam_Kilap', sharp_angle=34); papan(f'Teks_{tx}', lambda a, c, k=0., sg=sg: X(sg*.0134+a, -.0262+c, .0070+k), .0130, .0043, f'Teks_{tx}')
def kaki():
    """Panel kaki di bawah kantong, terowongan, bordes, dinding dalam, trapesium belakang, bibir luar."""
    p = titik(); kc = p['kc']; ki = bb.S['ki'][::-1]; a2, a1 = ki[0], ki[21]; sE = bb.S['sE']; sA = bb.S['sA']; dl = A(-.004, 0, 0)
    ob = kc(.6845, .513, 41); sm = sambung(lurus(p['pdb']+[0, -.004, -.001], p['Cb']+[0, -.004, -.001], (0, .006, 0), 21), lurus(p['Cb']+[0, -.004, -.001], ob[0], (0, .004, 0), 15)); lo0, li0 = A(.2240, .1500, .5380), A(.1880, .1900, .5330)
    dlm = sambung(H((.1500,.2500,.5300), (.1480,.2600,.5600), (.1320,.3050,.5830), n=15), H((.1320,.3050,.5830), (.1000,.3560,.5980), (.0640,.3700,.6300), p['pdb']+[0, -.004, -.001], n=17)); bw = sambung(lurus(ob[-1], lo0, n=5), lurus(lo0, li0, n=9), lurus(li0, dlm[0], n=5))
    panel('Panel_Kaki', [dict(sisi=[sm, ob, bw, dlm], n=(31, 31), gembung=-.004)], 'Plastik_Kulit', tebal=.0026, keluar=(0, -1, 0), sudut=40)
    b = bmesh.new(); common.add_tube(b, [B(-q[0], q[1], q[2]) for q in bw[::2]], common.ellipse_2d(.0042, .0042, 10)); common.add_tube(b, [B(*q) for q in bw[::2]], common.ellipse_2d(.0042, .0042, 10)); new_obj('Karet_Kaki', b, 'Plastik', sharp_angle=50)
    lo = sambung(H(lo0, (.2380,.2500,.4500), (.2430,.3400,.3520), (.2390,.4000,.2750), (.2370,.4230,.2560), n=41), H((.2370,.4230,.2560), (.2420,.4700,.2510), (.2470,.6000,.2600), (.2507,.7177,.2761), (.2504,.8766,.3155), n=41)); li = sambung(H(li0, (.1720,.2900,.4320), (.1600,.3800,.3420), (.1530,.4450,.2790), (.1516,.4650,.2680), n=41), H((.1516,.4650,.2680), (.1510,.5000,.2690), (.1515,.6200,.2870), (.1587,.7541,.3155), n=41)); r1 = lurus(li[-1], lo[-1], n=9)
    be = dict(sisi=[lo, r1[::-1], li[::-1], lurus(li0, lo0, n=9)], n=(81, 9)); P_['bordes'] = be; panel('Bordes', [be], 'Plastik', tebal=.003, keluar=(0, -.2, 1), sudut=40)
    from .tambal import sub
    for i, (u0, u1) in enumerate(((.10, .405), (.590, .93))): panel(f'Bordes_Karet_{i}', [dict(sub(be, u0, u1, .10, .90, (0, .0012, .0019)), n=(31, 9))], 'Lantai_Karet', tebal=.0022, bevel=.0008, keluar=(0, -.2, 1), uv=22., celah=.0)
    at = sambung(contoh(ki[21:], 21)[:0].reshape(0, 3) if 0 else H(*(ki[21:][::3]), n=15), contoh(sE[::-1], 61))+dl; r2 = sambung(lurus(li[-1], (.2030,.8159,.3800), n=9), lurus((.2030,.8159,.3800), at[-1], n=5))
    l3 = li+[-.0015, 0, -.0040]; panel('Dinding_Dalam', [dict(sisi=[at, sambung(lurus(at[-1], (.2030,.8159,.3800), n=5), lurus((.2030,.8159,.3800), l3[-1], n=9)), l3[::-1], lurus(l3[0], at[0], n=9)], n=(75, 15), gembung=.006)], 'Plastik', tebal=.0026, sudut=44)
    bk = bb.S['sD'][::-1][:19]+[-.003, 0, 0]; b3 = bk[-1]; panel('Trapesium_Blk', [dict(sisi=[r2, bk, H(b3, (.2350,.9000,.3900), lo[-1], n=15), r1[::-1]], n=(17, 15), gembung=.002)], 'Cat_Samping', tebal=.0026, sudut=40)
    lu = lo+[.013, 0, 0]; lu[:, 2] += np.interp(lo[:, 1], [.36, .42, .55, .72, .86], [-.010, -.008, -.006, -.002, -.008]); lu[:3] = lo[:3]+(lu[3]-lo[3])*np.linspace(.2, .8, 3)[:, None]; panel('Lis_Bordes', [dict(sisi=[lo+[0, 0, .003], lurus(lo[-1]+[0, 0, .003], lu[-1], n=3), lu[::-1], lurus(lu[0], lo[0]+[0, 0, .003], n=3)], n=(81, 3), gembung=.0015)], 'Plastik', tebal=.0026, sudut=40, keluar=(1, 0, .5))
    # bibir terang di tepi atas sayap bawah, persis di bawah karet tepi
    wA = contoh(bd.S['wA'], 400); q = lu[lu[:, 1] > .235]; q = contoh(q[q[:, 1] < .726], 90); T = np.gradient(q, axis=0); T /= np.hypot(T[:, 1], T[:, 2])[:, None]; N = np.stack([0*T[:, 0], T[:, 2], -T[:, 1]], 1); X_ = np.array([1., 0, 0]); w = (np.clip((.728-q[:, 1])/.07, 0, 1)*np.clip((q[:, 1]-.233)/.06, 0, 1))[:, None]; dk = wA[np.linalg.norm(wA[None, :, 1:]-q[:, None, 1:], axis=2).argmin(1)]
    loft('Sayap_Bibir', np.stack([q-N*.002-X_*.004, q+N*.0005+X_*.0015*w, q+N*.0085*w+X_*.0040*w, q+N*(.0105*w+.0004)+X_*.0025*w, q*.45+dk*.55+N*.009*w, dk+N*.010*w-X_*.004], 1), 'Cat', cermin=True, tebal=.0016, sudut=34)
    l2 = lo[46:]+np.array([[np.interp(q[1], [.50, .64, .74], [-.050, -.030, .003]), 0, -.006] for q in lo[46:]]); bq = H((.1500,.5000,.1760), (.1580,.6000,.1830), (.1880,.7300,.2060), (.2180,.8400,.2450), (.2320,.8850,.2960), n=35); panel('Bawah_Bordes', [dict(sisi=[l2, lurus(l2[-1], bq[-1], n=9), bq[::-1], lurus(bq[0], l2[0], n=9)], n=(35, 9), gembung=.003)], 'Plastik', tebal=.0026, sudut=40)
    # terowongan
    zc = lambda s: np.interp(s, *np.array([(.340,.650),(.375,.640),(.3944,.6284),(.43,.6030),(.47,.5790),(.5184,.5638),(.56,.5680),(.60,.5800),(.66,.5960)]).T); i = np.argsort(sA[:, 1]); xe = lambda s: np.interp(s, np.r_[.28, sA[i, 1]], np.r_[.142, sA[i, 0]])-.003; ze = lambda s: np.interp(s, np.r_[.28, sA[i, 1]], np.r_[.601, sA[i, 2]])-.002; R = []
    S = np.linspace(.335, .66, 44); Z = halus(np.c_[S, [zc(s) for s in S], S*0], 44)[:, 1]; Z = np.convolve(np.pad(Z, 2, 'edge'), np.ones(5)/5, 'valid')
    for s, z in zip(S, Z): x, e = xe(s), ze(s); d = z-e; r = [(0, s, z), (.022, s, z-.0015), (.040, s, z-.0065), (.052, s, z-.013), (.052+(x-.052)*.22, s, z-.013-(d-.013)*.10), (.052+(x-.052)*.72, s, z-.013-(d-.013)*.55), (x, s, e)]; R.append([(-a, b, c) for a, b, c in r[::-1]]+r[1:])
    loft('Terowongan', R, 'Plastik', tebal=.0026, sudut=24)
def atas():
    """Penutup di bawah setang sampai tepi kowl."""
    kB = bd.S['kB']; p = titik(); ka = kB[-1]; bw = sambung(lurus((0,.3690,.9410), (.0560,.3700,.9440), n=9), lurus((.0560,.3700,.9440), (.110,.3820,.9530), n=9), lurus((.110,.3820,.9530), (.190,.3700,.9590), n=11), lurus((.190,.3700,.9590), ka+[-.004, 0, 0], n=7)); fr = lurus((0,.2450,.9520), kB[0]+[-.004, .003, -.003], (0, 0, .006), 21)
    panel('Dek_Atas', [dict(sisi=[fr, kB+[-.003, 0, -.002], bw[::-1], lurus(bw[0], fr[0], n=9)], n=(27, 13))], 'Plastik', simetris=True, tebal=.0024, keluar=(0, 0, 1), sudut=40)
def alur_laci():
    """Garis pintu laci di kantong kanan, dibaca di f11 lalu dijatuhkan ke kulit kantong."""
    import bpy
    from mathutils.bvhtree import BVHTree
    from .garis import _sinar
    o = bpy.data.objects['Kantong_Muka']; bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bv = BVHTree.FromBMesh(bm); bm.free(); uv = halus(np.array([(1131,526,0),(1150,517,0),(1175,509,0),(1204,500,0),(1217,492,0),(1222,478,0),(1222,450,0),(1220,424,0)], float), 60)[:, :2]; p, d = _sinar(11, uv); P = []
    for q in d:
        h = bv.ray_cast(B(*p), (B(*(p+q))-B(*p)).normalized())
        if h[0]: P.append(h[0]+h[1]*(.0001 if h[1].dot(B(*p)-h[0]) > 0 else -.0001))
    if len(P) > 5: b = bmesh.new(); common.add_tube(b, P, common.ellipse_2d(.0011, .0006, 6)); new_obj('Laci_Alur', b, 'Gelap', sharp_angle=60)
def bangun(): kantong(); konsol(); kaki(); atas(); alur_laci()
