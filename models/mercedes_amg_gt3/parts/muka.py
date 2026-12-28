"""Muka: gril Panamericana, bintang, lampu, lubang kap, kisi spatbor, emblem, panel tutup."""
from .kecil import *
from . import bodi
from .bentuk import *
from .kulit import kulit
_ats, _bwh = np.vstack([gO1, gO2[:14]]), np.vstack([gO2[-22:], gO3[1:]])
def _di_x(L, x): i = np.argsort(L[:, 0]); return np.array([np.interp(x, L[i, 0], L[i, k]) for k in (1, 2)])
_pl = np.array([(0, .171), (.10, .173), (.274, .185), (.463, .210), (.560, .231), (.645, .258)])
def _sg(x, z): a, b = _di_x(_ats, x), _di_x(_bwh, x); t = np.clip((z-b[1])/max(.02, a[1]-b[1]), 0, 1); return b[0]+(a[0]-b[0])*t-.016*math.sin(math.pi*t)
def gril():
    C = gelung(gO1, gO2, gO3); C = np.vstack([C, gO3[-1:]]); Cc = np.vstack([C, (C*[-1, 1, 1])[::-1][1:-1]]); corong('Gril_Saluran', Cc, (0, .12, 0), 'Karbon', .93, cermin=False, h=.014)
    q = [(x, z) for x, _, z in rapat3(Cc, .02)]; c = np.mean(q, 0); q = [tuple(c+(np.array(p)-c)*.985) for p in q]; sarang('Gril_Sarang', lambda u, v, w=0.: B(u, _sg(abs(u), v)+.060-w, v), q, .0085, cermin=False)
    for i, x in enumerate((.092, .185, .276, .366, .452, .530)):
        zt = _di_x(_ats, x)[1]-.004; zb = float(np.interp(x, _pl[:, 0], _pl[:, 1]))+.004; Z = np.linspace(zb, zt, 16); f = lambda z: _sg(x, z)+.010; lof(f'Gril_Bilah_{i}', [[(x-.0055, f(z)+.004, z), (x-.0045, f(z)+.050, z), (x+.0045, f(z)+.050, z), (x+.0055, f(z)+.004, z)] for z in Z], 'Hitam_Kilap', True, sudut=30, uv=0)
        lof(f'Gril_Krom_{i}', [[(x+.0056*math.cos(t), f(z)+.003+.0048*math.sin(t), z) for t in np.linspace(math.pi, math.tau, 9)]+[(x+.0056, f(z)+.007, z), (x-.0056, f(z)+.007, z)] for z in Z], 'Krom', True, sudut=40, uv=0)
    X_ = np.linspace(-.655, .655, 45); lof('Gril_Palang', [[(x, _sg(abs(x), z)+.006+a, z+b) for a, b in ((.002, .006), (0, 0), (.002, -.007), (.045, -.006), (.045, .005))] for x in X_ for z in [float(np.interp(abs(x), _pl[:, 0], _pl[:, 1]))]], 'Hitam_Kilap', sudut=50, uv=0); kotak('Gril_Tiang', [((.311, _sg(.311, .15)+.028, .152), (.010, .040, .074)), ((.0, _sg(0, .14)+.028, .142), (.008, .040, .055))], 'Hitam', .001, True)
    o = np.array([0, -.8720, .350]); R_ = .103; pipa('Bintang_Gelang', [tuple(o+[R_*math.cos(t), 0, R_*math.sin(t)]) for t in np.linspace(0, math.tau, 65)[:-1]], .0068, 'Krom', False, 12, tutup=True, halus=False, uv=0); bm = bmesh.new(); m = bm.verts.new(B(*(o+[0, -.014, 0]))); m2 = bm.verts.new(B(*(o+[0, .010, 0]))); T = [];
    for k in range(3): t = math.pi/2+math.tau*k/3; T += [(R_*.99, t), (.0185, t+math.pi/3)]
    V = [bm.verts.new(B(*(o+[r*math.cos(t), 0, r*math.sin(t)]))) for r, t in T]
    for i in range(6): bm.faces.new((m, V[i], V[(i+1) % 6])); bm.faces.new((m2, V[(i+1) % 6], V[i]))
    jd('Bintang', bm, 'Krom', sudut=5, uv=0); kotak('Bintang_Dudukan', [((0, -.835, .350), (.030, .06, .10))], 'Hitam_Kilap', .003)
    pipa('Tali_Derek', [[(-.585, -.700, .318), (-.588, -.745, .322), (-.592, -.768, .314), (-.594, -.770, .298), (-.592, -.755, .286), (-.588, -.705, .288)]], .007, 'Merah', False, 8, uv=0)
    M = bodi.MKA['M']; X = ab(M); from .alat import _geser; q = [tuple(p) for p in M.ke(tembus(M, *pt('a4', (490, 625), (520, 605), (700, 588), (860, 585), (902, 610), (978, 740), (940, 785), (800, 812), (650, 830), (612, 805))))]; q = q if luas(q) > 0 else q[::-1]; q = [tuple(p) for p in rapat(bulat(q, .012, 4), .02)]; pel('Tutup_Bumper', X, q, 'Hitam', -.002, .0008, 0, [rapat(_geser(q, .0022), .02)], cermin=True, uv=0)
    Xe = di(bodi.CAP['M'], (0, -.795, .575), (-1, 0, 0)); pel('Emblem_Depan_Dasar', Xe, lingkar(0, 0, .030, 48), 'Krom', -.003, .0022, .001, uv=0, kisi_=.012); gambar('Emblem_Depan', Xe, .058, .058, 'T_emblem', t=.0032, bulat_=True)
def lampu():
    C = gelung(hl1, hl2, R(hb2), R(hb1)); F = muka([hl1, hl2, R(hb2), R(hb1)], (.45, -.80, .35), [(.735, -.578, .545)], halus=1e-5); kulit('Lampu_Lensa', [F], 'Lensa', h=.022, r=.0012, celah=.0022, sisip=.006); corong('Lampu_Rumah', C, (-.055, .085, -.012), 'Rumah_Lampu', .90, 'Rumah_Lampu', h=.012); M = F['M']; X = ab(M); U = lambda *T: M.ke(tembus(M, *pt('a4', *T)))
    from .alat import _geser; q = [tuple(p) for p in M.ke(rapat3(C, .012))]; q = q if luas(q) > 0 else q[::-1]; pel('Lampu_Bingkai', X, _geser(q, .002), 'Hitam_Kilap', -.012, -.004, 0, [_geser(q, .014)], cermin=True, uv=0)
    L = halusi(U((945, 105), (830, 172), (690, 252), (560, 325), (490, 372), (466, 408), (482, 442), (535, 452), (620, 434), (705, 404)), 60); d = np.gradient(L, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; n = np.c_[-d[:, 1], d[:, 0]]
    for nm, w, h, m in (('DRL', .0060, -.012, 'LED'), ('DRL_Bingkai', .0120, -.0165, 'Reflektor')): pel(f'Lampu_{nm}', X, [tuple(p) for p in np.vstack([L+n*w, (L-n*w)[::-1]])], m, h-.006, h, .0015, cermin=True, uv=0)
    for i, (u, v) in enumerate(U((735, 330), (815, 285), (890, 238), (640, 378))):
        r = (.024, .024, .022, .015)[i]/.030; a = X(u, v, -.052); N_ = X(u, v, 0)-a
        for nm, pr, m in (('Cincin', [(0, .030), (.026, .029), (.028, .026), (.014, .021)], 'Hitam_Kilap'), ('Cermin', [(.004, .0245), (.012, .0225), (.013, .0205)], 'Reflektor'), ('Proyektor', [(.010, .0205), (.018, .0180), (.023, .0115), (.0245, .0004)], 'LED_Redup')): bm = bmesh.new(); putar(bm, a, N_, [(p*.9, q*r) for p, q in pr], 20, nm != 'Cincin'); jd(f'Lampu_{nm}_{i}', bm, m, True, uv=0)
    A = U((560, 480), (700, 445), (840, 380), (920, 290), (965, 200), (940, 200), (880, 290), (800, 350), (690, 415), (560, 462)); pel('Lampu_Alis', X, [tuple(p) for p in A], 'Hitam_Kilap', -.032, -.028, .001, cermin=True, uv=0)
def lubang_kap():
    M = bodi.KAP['M']; f = lambda k, t, dz: M.X(M.ke(k))+np.array([0, t, dz]); a, b = bodi.SLOT[0], bodi.SLOT[2]; C = gelung(*bodi.SLOT); C = np.vstack([C, b[-1:]]); Cc = np.vstack([C, (C*[-1, 1, 1])[::-1][1:-1]]); 
    kk = lambda i: min(1, (23-i)/6)**.6+.02; G = [[tuple(p+np.array([0, a_, b_])*kk(i)) for a_, b_ in ((-.004, .0035), (.004, .0055), (.016, .0045), (.022, .0005))] for i, p in enumerate( M.X(M.ke(a)))]; X = ab(M)
    q = [tuple(p) for p in M.ke(C[C[:, 0] >= 0])]; qq = [tuple(p) for p in M.ke(Cc)]; qq = qq if luas(qq) > 0 else qq[::-1]; pel('Celah_Kap', X, rapat(np.array(qq), .02), 'Gelap', -.002, .0012, 0, uv=0, kisi_=.03); muka_kisi('Celah_Kap_Bibir', G, 'Karbon', .002, True)
    C = bodi.LB['kap_kisi'][:-1]; corong('Kisi_Kap', C, (0, .02, -.035), 'Karbon', .95, h=.014); q = [tuple(p) for p in M.ke(C)]; sarang('Kisi_Kap_Sarang', lambda u, v, w=0.: X(u, v, w-.010), q, .007)
    X = di(M, (.498, -.500, .642), (.45, .88, .2)); kancing('Kancing_Kap', X, .100, .050)
def spatbor():
    M = bodi.SPA['M']
    for k in range(bodi.KIS):
        C = bodi.LB[f'kisi{k}'][:-1]; corong(f'Kisi_Spatbor_{k}', C, (-.004, .012, -.030), 'Karbon', .97, h=.02)
        t0 = k/bodi.KIS*1.03; a, b = [bodi._p(L, t0+.10/bodi.KIS) for L in (bodi._I, bodi._O)]; c, d = [bodi._p(L, t0+.66/bodi.KIS) for L in (bodi._I, bodi._O)]; jt = lambda p, w: (lambda q: tuple(M.X(q)[0]+nrm(M, q[0])*w))(M.ke(p[None])); muka_kisi(f'Kisi_Spatbor_Bilah_{k}', [[jt(a*(1-t)+b*t, -.026), jt((a+c)/2*(1-t)+(b+d)/2*t, -.015), jt(c*(1-t)+d*t, -.006)] for t in np.linspace(.03, .97, 9)], 'Karbon', .002, True)
    C = gelung(gF1, gF2, gR, R(gT)); corong('Bukaan_Samping', C, (-.13, .05, .0), 'Karbon_Doff', .95, h=.02)
BAGIAN = dict(gril=gril, lampu_depan=lampu, lubang_kap=lubang_kap, kisi_spatbor=spatbor)
