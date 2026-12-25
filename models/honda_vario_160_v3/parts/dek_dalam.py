"""Dek dalam (komponen 81142-K2S + legshield bawah). Garis tampak belakang dari foto lurus komponen (0,655 mm/px),
kedalaman s dari foto belakang-kanan yang kameranya dihitung di ukur/kedalaman_dek.py. Kanan: bak terbuka berisi modul kunci. Kiri: laci bertutup."""
import math
import bmesh, bpy, numpy as np
from mathutils import Vector
from .panel import campur, geser, panel, kulit
from . import common
from .common import B, new_obj, add_tube, rounded_rect_2d, catmull
from .bodi_belakang import loft
from .kokpit import Rangka, balok, muka, rr, tempel, IK, W, K, G
from .alat import pelat, bulat, putar, baut

class Skala:
    """Rangka dengan skala lokal."""
    def __init__(s, R, k): s.R, s.k = R, k; s.U, s.V, s.N, s.O = R.U, R.V, R.N, R.O
    def __call__(s, u, v, n=0): return s.R(u*s.k, v*s.k, n*s.k)

def titik(P):
    q = dict(
        # tulang tengah: maju mengikuti sudut komstir
        n0=(0,.437,.850), nm=(.034,.4355,.8485), n1=(.060,.431,.8425), m0=(0,.421,.832), m1=(.036,.418,.832), w1=(.0645,.418,.829), e1=(.0685,.392,.796), k1=(.077,.352,.745),
        d0=(0,.366,.7665), d1=(.029,.364,.7665), H2=(.0355,.353,.736), H3=(.0295,.341,.682), H4=(.0180,.3365,.6545), H5=(0,.3355,.6525),
        f0=(0,.3380,.7520), f1=(.0220,.3370,.7520), f2=(.0285,.3280,.732), f3=(.0235,.3160,.686), f4=(.0140,.3140,.6620), f5=(0,.3138,.6610), fc=(0,.3240,.710),
        # lidah: berbalik mundur ke arah pengendara
        T0=(0,.3405,.642), Tq=(.030,.3400,.642), T1=(.057,.334,.6375), U0=(0,.369,.575), Uq=(.030,.367,.575), U1=(.056,.356,.574), V0=(0,.390,.533), Vq=(.0235,.387,.533), V1=(.0418,.3785,.5137), W0=(0,.414,.4875), W1=(.0210,.4055,.4915),
        # boks: bibir rak paling mundur, muka bawahnya miring masuk
        r1=(.0855,.363,.7070), rm=(.156,.365,.7185), r2=(.2280,.364,.7290), b1=(.0995,.3500,.7370), bm=(.156,.3515,.7480), b2=(.2110,.3510,.7580),
        q1=(.0960,.291,.5750), q3=(.168,.270,.5900), q2=(.193,.261,.6050), g1=(.0670,.342,.5400), g2=(.0535,.362,.5260), V2=(.0305,.3935,.5015),
        # sayap
        tb=(.0730,.396,.8900), tm=(.128,.381,.8830), wm=(.140,.3700,.8530), w2=(.2165,.2920,.8570), j1=(.1320,.3140,.8250), w3=(.190,.2260,.7970), wb=(.1290,.2640,.7850), i1=(.0670,.3500,.8210), i2=(.0715,.3300,.7900), i3=(.0770,.3040,.7560), eb=(.2240,.300,.7770))
    q.update(ut=geser(P['uw_t'], -.0025, .0005, -.0015), U2=(.2225,.275,.852), UB=geser(P['uw_belakang_bwh'], -.0072, .001, -.001), E0=geser(P['sy_blk_atas'], -.0062, .000, -.003), E1=geser(P['sy_telinga'], -.0030, .0005, -.002), E2=geser(P['sy_blk_tgh'], -.0028, .0010, 0), E3=geser(P['sy_blk_bwh'], -.0028, .0010, .001))
    return q

def bangun_dek_dalam(P):
    q = titik(P); t = {}
    for n, (x, s, z) in q.items(): t['R'+n] = (x, s, z); t['L'+n] = (-x, s, z)
    for n in [n for n in q if q[n][0] == 0]: t['L'+n] = t['R'+n]
    sama = [n for n in q if q[n][0] == 0]
    def nm(g, n): return ('R' if n in sama else g)+n
    putih = 'n0 nm m1 m0|nm n1 w1 m1|m0 m1 d1 d0|m1 w1 e1 d1|d1 e1 k1 H2|H2 k1 r1 H3|H3 r1 T1 H4|H4 T1 Tq|H4 Tq T0 H5|d0 d1 f1 f0|d1 H2 f2 f1|H2 H3 f3 f2|H3 H4 f4 f3|H4 H5 f5 f4|f0 f1 f2 fc|fc f2 f3 f4|fc f4 f5|'\
            'T0 Tq Uq U0|Tq T1 U1 Uq|U0 Uq Vq V0|Uq U1 V1 Vq|V0 Vq W1 W0|Vq V1 V2 W1|T1 q1 g1 U1|U1 g1 g2 V1|r1 rm q1 T1|rm r2 q3 q1|r2 q2 q3|r2 E1 E2|r2 E2 E3 q2|'\
            'n1 tb tm|n1 tm wm w1|tm ut w2 wm|ut U2 w2|w2 U2 UB|w2 UB w3|wm w2 w3 j1|j1 w3 wb|w1 wm j1 i1|w1 e1 i2 i1|e1 k1 i3 i2|eb w3 UB E0'
    rak = 'k1 b1 r1|b1 bm rm r1|bm b2 r2 rm|b2 E1 r2|b2 eb E0 E1'
    tutup = 'k1 i3 b1|i3 wb bm b1|wb w3 b2 bm|w3 eb b2'
    belakang = 'i1 j1 wb i2|i2 wb i3'
    f = lambda T, g: [tuple(nm(g, n) for n in p.split()) for p in T.strip('|').split('|')]
    # di kiri, pita rak ikut tutup laci (foto suku cadang 81130-K2S)
    rakL = 'b1 bm rm r1|bm b2 r2 rm'; sisaL = 'k1 b1 r1|b2 E1 r2|b2 eb E0 E1'
    D = {'Dek_Dalam_Putih': (W, f(putih, 'R')+f(putih, 'L')+f(rak, 'R')+f(sisaL, 'L')+f(belakang, 'L')), 'Laci_Kiri': (W, f(tutup, 'L')+f(rakL, 'L')), 'bak': (None, f(tutup, 'R')+f(belakang, 'R'))}
    keras = {1.: 'n0 nm n1|n1 w1 e1 k1|k1 r1|r1 T1|r1 rm r2|b1 bm b2|k1 b1|r2 E1|r2 q2|T1 U1|w1 wm w2|n1 tm ut|n1 tb tm|f0 f1 f2 f3 f4 f5|i1 i2 i3|i1 j1|w3 wb i3|j1 wb|E1 b2|b2 eb w3|eb E0|T1 q1|w2 w3|i3 b1|b1 r1|b2 r2|d0 d1 H2 H3 H4 H5|T0 Tq T1|d1 e1|d1 m1|H2 k1|H3 r1|H4 T1|q1 q3 q2|T1 r1', .6: 'E1 E2 E3|m0 d0|U1 V1'}
    cr = {}
    for w, T in keras.items():
        for r in T.split('|'):
            r = r.split()
            for a, b in zip(r, r[1:]):
                for g in 'RL': cr[nm(g, a), nm(g, b)] = w
    ada = {frozenset((p[i], p[(i+1)%len(p)])) for _, L in D.values() for p in L for i in range(len(p))}; hl = {k for k in cr if frozenset(k) not in ada}; print('lipat bukan tepi:', sorted(hl)) if hl else None; cr = {k: w for k, w in cr.items() if k not in hl}
    tj = [nm(g, n) for g in 'RL' for n in 'k1 b1 b2 eb w3 wb i3 i2 i1 j1 r1 r2 n1 ut tb q3 q2 T1 d1 H2 H3 H4 f1 f2 f3 f4 e1 w1 E3 UB q1'.split()]
    kulit(t, D, cr, simetris=False, keluar=(0, -1, .1), tajam=tj, celah=.0005, tebal=.0028, bevel=.0006, sudut=13.)
    # bibir dalam: menutup celah pandang antara dek dan sayap
    bm = bmesh.new()
    for g in (1, -1):
        U = [('E1', 'E2'), ('E2', 'E3')]
        lr = lambda n: .0030 if n in ('E0', 'UB') else .0020
        for a, b in (('ut', 'U2'), ('U2', 'UB'), ('UB', 'E0'), ('E0', 'E1')):      # alas gelap di celah sayap atas
            L_ = [np.array(q[a]), np.array(q[b])]; bm.faces.new([bm.verts.new(B(g*(v[0]+dx), v[1]+ds, v[2])) for v, dx, ds in ((L_[0], lr(a), -.0125), (L_[1], lr(b), -.0125), (L_[1], -.003, -.0065), (L_[0], -.003, -.0065))])
        for a, b in U:
            A_, B_ = np.array(q[a]), np.array(q[b]); m = lambda v, dx, ds: B(g*(v[0]+dx), v[1]+ds, v[2]); bm.faces.new([bm.verts.new(m(A_, .0004, -.0045)), bm.verts.new(m(B_, .0004, -.0045)), bm.verts.new(m(B_, -.010, -.016)), bm.verts.new(m(A_, -.010, -.016))])
    new_obj('Dek_Bibir', bm, K, sharp_angle=40)
    bak(q); hitam_bawah(P, q); modul_kunci(); gantungan(); leher(P, q)
    # cekungan jari pada tutup laci (foto suku cadang)
    c, e, h = (np.array(t[k]) for k in ('Lbm', 'Lb2', 'Lwb')); a = c*.35+e*.65; R = Rangka(a+(h-c)*.12+np.array([0, .0005, .0004]), np.cross(e-c, h-c)*(1 if np.cross(e-c, h-c)[1] > 0 else -1)); bm = bmesh.new(); balok(bm, R, 0, 0, .026, .0055, .0024, -.002, .0010, ch=.0007); new_obj('Laci_Pengait', bm, W, sharp_angle=34)

def bak(q):
    """Bak kanan: dinding, lantai, dan punggung hitam yang naik di belakang modul kunci."""
    A = lambda *p: np.array(p, float); off = lambda n, dx=0, ds=0, dz=0: A(q[n][0]+dx, q[n][1]+ds, q[n][2]+dz)
    t = dict(a0=off('b1', .001, -.004, -.004), a1=off('bm', 0, -.004, -.004), a2=off('b2', .002, -.004, -.004), a3=off('eb', .003, -.002, -.003), a4=off('w3', .003, -.004, .004), a5=off('wb', 0, -.005, .004), a6=off('j1', .004, -.006, .004), a7=off('i1', -.002, -.004, .004), a8=off('i2', -.002, 0, 0), a9=off('i3', -.002, 0, 0), a10=off('k1', -.001, -.004, -.004),
             l0=A(.088,.302,.652), l1=A(.150,.300,.654), l2=A(.200,.288,.662), l3=A(.206,.235,.682), l4=A(.180,.205,.684), l5=A(.120,.205,.684), l6=A(.080,.215,.684), l7=A(.076,.274,.662),
             p4=A(.186,.212,.800), p5=A(.128,.222,.800), p6=A(.132,.262,.838), p7=A(.062,.262,.838), p8=A(.066,.228,.790))
    Q = 'a10 a0 l0 l7|a0 a1 l1 l0|a1 a2 l2 l1|a2 a3 l3 l2|a3 a4 p4 l3|l3 p4 l4|l4 p4 p5 l5|l5 p5 p8 l6|l6 p8 a9 l7|a9 a10 l7|p8 p7 a7 a8|p8 a8 a9|p5 p6 p7 p8|p7 p6 a6 a7|a6 p6 p5 a5|a5 p5 p4 a4|l0 l1 l5 l6|l0 l6 l7|l1 l2 l3 l4|l1 l4 l5'
    bm = bmesh.new(); V = {k: bm.verts.new(B(*v)) for k, v in t.items()}
    for p in Q.split('|'): bm.faces.new([V[k] for k in p.split()])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); tepi = {frozenset((V[f'a{i}'], V[f'a{(i+1)%11}'])) for i in range(11)}
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if not e.is_boundary and frozenset(e.verts) not in tepi and e.calc_face_angle(0) > .25], offset=.006, segments=3, profile=.5, affect='EDGES', clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); c = B(.14, .29, .72); s = sum((1 if (c-f.calc_center_median()).dot(f.normal) > 0 else -1)*f.calc_area() for f in bm.faces)
    if s < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    ex = bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=.0022); new_obj('Bak_Kanan', bm, K, sharp_angle=38)
    # rusuk alas dan sekat lantai bak
    bm = bmesh.new()
    for i in range(4): add_tube(bm, [B(.098+i*.026, .290, .6562+i*.0016), B(.098+i*.026, .222, .6800)], rounded_rect_2d(.0030, .0030, .0010, 2))
    new_obj('Bak_Rusuk', bm, K, sharp_angle=40)

def hitam_bawah(P, q):
    """Legshield bawah hitam: punuk tengah dengan dua bahu, masuk ke bawah boks dan lidah."""
    e = lambda n, *d: geser(P[n], *d)
    d = dict(a0=(0,.402,.500), a1=(.034,.366,.514), a2=(.064,.296,.552), a3=(.098,.262,.588), a4=(.168,.250,.594), a5=(.194,.246,.610), a6=e('sy_blk_bwh', -.006, .001, -.006), pl=e('pl_blk', -.003, .002, -.004),
             b0=(0,.428,.462), b1=(.036,.416,.462), b2=(.066,.346,.474), b3=(.104,.328,.500), b4=(.165,.327,.520), c0=(0,.440,.385), c1=(.043,.434,.385), c2=(.074,.392,.385), c3=(.112,.352,.390), c4=(.172,.342,.400), uc=e('uc_ats_blk', -.003, .002, 0),
             f0=(0,.412,.262), f1=(.050,.406,.262), f2=(.086,.372,.262), f3=(.126,.340,.262), f4=(.170,.330,.264), us=e('uc_siku', -.003, .004, 0))
    kulit(d, {'Dek_Dalam_Hitam': (K, [('a0','a1','b1','b0'),('a1','a2','b2','b1'),('a2','a3','b3','b2'),('a3','a4','b4','b3'),('a4','a5','pl','b4'),('a5','a6','pl'),('b0','b1','c1','c0'),('b1','b2','c2','c1'),('b2','b3','c3','c2'),('b3','b4','c4','c3'),('b4','pl','uc','c4'),('c0','c1','f1','f0'),('c1','c2','f2','f1'),('c2','c3','f3','f2'),('c3','c4','f4','f3'),('c4','uc','us','f4')])},
          {('b1','c1'):.75,('c1','f1'):.75,('a1','b1'):.6,('b3','c3'):.7,('c3','f3'):.7,('b2','b3'):.4,('b3','b4'):.6,('b4','pl'):.7,('b4','c4'):.6,('c4','f4'):.6}, simetris=True, keluar=(0, -1, .1), celah=0, tebal=.0028)
    R = Rangka((0, .4318, .428), (0, .99, .12)); bm = bmesh.new(); balok(bm, R, 0, 0, .062, .044, .004, -.004, .0042, ch=.0006); new_obj('Dek_Label', bm, G, sharp_angle=34)

def modul_kunci():
    """Rumah kunci pintar di dalam bak: cangkang hitam tebal, muka kenop, sakelar jok, tutup kecil di kanan."""
    A = Skala(Rangka((.1010, .3270, .8010), (.02, .955, .27)), .86); S_, k = 'Satin_Hitam', .86
    luar = bulat([(-.046, -.026), (-.034, -.041), (.066, -.041), (.084, -.026), (.090, .020), (.080, .041), (-.026, .041), (-.046, .024)], [.008, .008, .012, .010, .010, .012, .012, .008], 6); c = np.mean(luar, 0)
    r = lambda f, n: [A(c[0]+(x-c[0])*f, c[1]+(y-c[1])*f, n) for x, y in luar]
    loft('Kunci_Rumah', [r(1.10, -.075), r(1.07, -.030), r(1.02, .0), r(1.0, .0060), r(.975, .0095), r(.93, .0105)], S_, sudut=34)
    hk = bmesh.new(); balok(hk, A, .0135, 0, .0960, .0680, .0100, .0060, .0125, ch=.0016, k=7); balok(hk, A, .0740, 0, .0200, .0600, .0045, .0050, .0118, ch=.0014); new_obj('Kunci_Bingkai', hk, K, sharp_angle=34)
    hk = bmesh.new(); balok(hk, A, 0, 0, .0640, .0640, .0095, .0100, .0142, ch=.0010, k=7); new_obj('Kunci_Pelat', hk, S_, sharp_angle=34)
    bm = bmesh.new(); P2 = rr(.0625, .0625, .0095, 7); muka(bm, [A(x, y, .01445) for x, y in P2], [(.5+x/.066, .5+y/.066) for x, y in P2]); new_obj('Kunci_Muka', bm, 'Kunci_Muka', sharp_angle=180, weighted=False)
    lk = lambda r, n, k=48: [A(math.cos(a)*r, math.sin(a)*r, n+.0052) for a in np.linspace(0, math.tau, k, endpoint=False)]
    loft('Kunci_Cincin', [lk(.0242, .0090), lk(.0242, .0108), lk(.0234, .0116), lk(.0224, .0112), lk(.0216, .0098)], 'Dark_Chrome_Bezel', sudut=30)
    loft('Kunci_Kenop', [lk(.0212, .0095), lk(.0212, .0118), lk(.0204, .0128)], S_, sudut=30)
    kb = bmesh.new(); balok(kb, A, 0, 0, .0105, .0395, .0046, .0174, .0314, ch=.0030, k=6); new_obj('Kunci_Sirip', kb, S_, sharp_angle=36)
    bm = bmesh.new(); balok(bm, A, 0, -.0145, .0016, .0080, .0006, .0312, .0316, ch=.0001); new_obj('Kunci_Tanda', bm, 'Cat_Putih', sharp_angle=40)
    # sakelar jok melengkung (foto dekat): dua lereng bertemu di punggung
    X = lambda v, n: [A(x, v, n) for x in (.0375, .0385, .0565, .0575)]; L = []
    for v, n in ((-.0270, .010), (-.0265, .0190), (-.0200, .0230), (-.0080, .0225), (.0060, .0200), (.0160, .0180), (.0250, .0178), (.0268, .010)):
        L.append([A(.0375, v, n-.0012), A(.0390, v, n), A(.0560, v, n), A(.0575, v, n-.0012), A(.0575, v, .008), A(.0375, v, .008)])
    loft('Kunci_Tombol_Jok', L, K, sudut=36)
    bm = bmesh.new(); tempel(bm, A, .0475, -.0140, .0130, .0130, .0236, IK['seat']); new_obj('Dek_Ikon', bm, 'Ikon', sharp_angle=180, weighted=False)

def gantungan():
    """Gantungan barang di dalam ceruk segi enam."""
    H = Rangka((0, .3222, .7010), (0, .97, .24)); bm = bmesh.new(); balok(bm, H, 0, -.002, .0215, .046, .0095, -.010, .0016, ch=.0010, k=7); new_obj('Gantungan_Dasar', bm, 'Satin_Hitam', sharp_angle=34)
    bm = bmesh.new(); add_tube(bm, catmull([B(0, .318, .712), B(0, .3340, .708), B(0, .3440, .694), B(0, .3440, .679), B(0, .3370, .6715), B(0, .3300, .675)], 6), rounded_rect_2d(.012, .0060, .0022, 3), up_hint=Vector((1, 0, 0))); new_obj('Gantungan_Kait', bm, 'Satin_Hitam', sharp_angle=45)

def leher(P, q):
    """Penutup hitam antara kaca tengah, komstir, dan tepi atas dek putih."""
    n = dict(k0=geser(P['kaca_atas_t'], 0, .004, -.004), k1=geser(P['kaca_atas_l'], 0, .004, -.004), k2=geser(P['uw_dalam'], 0, .004, -.003), k3=geser(P['uw_atas'], -.004, .002, -.004), n0=(0, .300, .902), n1=(.050, .318, .898), n2=(.090, .335, .897),
             d0=geser(q['n0'], 0, -.016, -.004), d1=geser(q['nm'], 0, -.016, -.004), d2=geser(q['n1'], -.004, -.016, -.004), d3=geser(q['tb'], 0, -.0006, 0), d5=geser(q['tm'], 0, -.0006, 0), d4=geser(q['ut'], -.0005, -.0010, 0), s0=(0, .372, .892), s1=(.052, .372, .890))
    # bagian luar putih sampai tepi kowl, bagian tengah hitam (foto pabrik)
    kulit(n, {'Tutup_Leher': (K, [('k0','k1','n1','n0'),('k1','k2','n2','n1'),('n0','n1','s1','s0'),('n1','n2','d3','s1'),('s0','s1','d1','d0'),('s1','d3','d2','d1')]), 'Dek_Atas_Putih': (W, [('k2','k3','d5','n2'),('k3','d4','d5'),('n2','d5','d3')])}, {}, simetris=True, keluar=(0, 0, 1), celah=.0004, tajam=('k2','k3','d4','d5','d3','n2'))
