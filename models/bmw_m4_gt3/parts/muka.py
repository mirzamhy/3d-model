"""Muka: gril ginjal, lubang bawah, lampu, lubang kap, kisi spatbor, emblem."""
from .kecil import *
from . import bodi
from .bentuk import *
from .bentuk import kO1, kO2, kI, liF, itk
from .kulit import kulit
_kO = np.vstack([kO1, kO2[1:]])
def _di_z(L, z): i = np.argsort(L[:, 2]); return np.array([np.interp(z, L[i, 2], L[i, k]) for k in (0, 1)])
def _bilah(nama, z, prof, mat='Karbon', masuk=.012):
    """Bilah melintang gril: prof [(ds, dz)] penampang tertutup, dari sisi dalam ke sisi luar gril."""
    a, b = _di_z(kI, z), _di_z(_kO, z); G = []
    for t in np.linspace(-.02, 1.02, 14):
        x = a[0]+(b[0]-a[0])*t; s = a[1]+(b[1]-a[1])*t+masuk-.012*math.sin(math.pi*min(1, max(0, t))); G.append([(x, s+ds, z+dz) for ds, dz in prof])
    lof(nama, G, mat, True, sudut=55); return a, b
def gril():
    C = gelung(R(kT), kO1, kO2, lurus(K3, K4, 12), R(kI)) if np.linalg.norm(kT[0]-K1) > .05 else gelung(kO1, kO2, lurus(K3, K4, 12), R(kI), R(bodi.kT)); corong('Ginjal_Saluran', C, (0, .17, 0), 'Karbon', .90, h=.012)
    pr = lambda L: [tuple(q) for q in halusi(np.array(L+[L[0]]), 28)[:-1]]
    _bilah('Ginjal_Bilah_Atas', .545, pr([(0, 0), (.018, .012), (.060, .017), (.095, .012), (.060, .006), (.018, -.006)])); a, b = _bilah('Ginjal_Sayap', .388, pr([(-.004, .004), (.008, .030), (.045, .046), (.110, .042), (.130, .010), (.105, -.030), (.045, -.044), (.008, -.028)]))
    q = np.array([(x, z) for x, _, z in C]); c = q.mean(0); q = c+(q-c)*.955; sarang('Ginjal_Sarang', bidang((0, -.735, 0), (1, 0, 0), (0, -1, 0)), [tuple(p) for p in rapat(q, .02)], .0085)
    C2 = gelung(itk, liF, lurus(B0, K3, 12), R(kO2)); corong('Lubang_Bawah', C2, (0, .13, .0), 'Karbon', .92, h=.012); q = np.array([(x, z) for x, _, z in C2]); c = q.mean(0); q = c+(q-c)*.955; sarang('Lubang_Bawah_Sarang', bidang((0, -.700, 0), (1, 0, 0), (0, -1, 0)), [tuple(p) for p in rapat(q, .02)], .0085)
    pipa('Tali_Derek', [[(.400, -.795, .385), (.402, -.835, .372), (.404, -.855, .320), (.404, -.858, .250), (.402, -.850, .200), (.400, -.838, .190), (.398, -.842, .215), (.396, -.846, .270), (.394, -.836, .335), (.394, -.795, .372)]], .0125, 'Merah', False, 8)
    M = bodi.MKA['M']; X = ab(M); q = [tuple(p) for p in M.ke(np.array([(.391, -.809, .446), (.474, -.785, .452), (.512, -.774, .402), (.512, -.774, .356), (.389, -.804, .354)]))]
    L = rapat(bulat(q, .008, 4), .01); L = [tuple(p) for p in L]; L = L if luas(L) > 0 else L[::-1]; from .alat import _geser; pel('Tutup_Derek', X, L, 'Hitam', -.002, .0012, 0, [rapat(_geser(L, .0022), .01)], cermin=True, uv=0); bm = bmesh.new(); p = M.X(M.ke(np.array([[.402, -.806, .392]])))[0]; n = nrm(M, M.ke(p[None])[0]); bauts('Tutup_Derek_Baut', [(p, n)], r=.006)
    Xe = di(bodi.CAP['M'], (0, -.772, .633), (-1, 0, 0)); pel('Emblem_Depan_Dasar', Xe, lingkar(0, 0, .0415, 48), 'Krom', -.003, .0022, .001, uv=0, kisi_=.012); gambar('Emblem_Depan', Xe, .080, .080, 'T_emblem', t=.0032, bulat_=True)
def _lingkup(): 
    C = gelung(bodi.hl1, hl2, hl3, R(hlB)); return C, muka([bodi.hl1, hl2, hl3, R(hlB)], (.52, -.72, .42), [(.70, -.622, .592)])
def lampu():
    C, F = _lingkup(); kulit('Lampu_Lensa', [F], 'Lensa', h=.022, r=.0012, celah=.0022, sisip=.006); corong('Lampu_Rumah', C, (-.055, .085, -.012), 'Rumah_Lampu', .90, 'Rumah_Lampu', h=.012); M = F['M']; X = di(M, (.705, -.612, .588), (.581, .396, .085)); W = lambda L, w: [(lambda p: (p.x, common.HALF_WB-p.y, p.z))(X(u, v, w)) for u, v in L]
    lis = [[(-.215, .014), (-.198, -.012), (-.170, -.026), (-.085, -.024), (-.055, -.006), (-.040, .024)], [(-.028, .008), (-.008, -.014), (.018, -.022), (.105, -.012), (.140, .008), (.158, .040)]]
    for i, L in enumerate(lis):
        L = halusi(np.array(L), 26); d = np.gradient(L, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; n = np.c_[-d[:, 1], d[:, 0]]
        for nm, w, h, m, o in (('DRL', .0065, -.015, 'LED', 0), ('DRL_Bingkai', .0115, -.0185, 'LED_Redup', 0)): P = [tuple(p) for p in np.vstack([L+n*w, (L-n*w)[::-1]])]; pel(f'Lampu_{nm}_{i}', X, P, m, h-.006, h, .0015, cermin=True, uv=0)
        pipa(f'Lampu_Pandu_{i}', [W([(u*.96-.002, v+.014) for u, v in L[4:-3]], -.028)], .0022, 'Biru', True, 6, halus=False, uv=0)
    for i, (u, v) in enumerate(((-.128, .004), (.062, .014))):
        a = X(u, v, -.050); n = X(u, v, 0)-a
        for nm, pr, m in (('Cincin', [(0, .030), (.026, .029), (.028, .026), (.014, .021)], 'Hitam_Kilap'), ('Cermin', [(.004, .0245), (.012, .0225), (.013, .0205)], 'Reflektor'), ('Proyektor', [(.010, .0205), (.018, .0180), (.023, .0115), (.0245, .0004)], 'LED_Redup')): bm = bmesh.new(); putar(bm, a, n, pr, 24, nm != 'Cincin'); jd(f'Lampu_{nm}_{i}', bm, m, True, uv=0)
    pel('Lampu_Alis', X, [(-.24, .030), (-.05, .046), (.12, .058), (.235, .072), (.225, .058), (.10, .040), (-.05, .029), (-.22, .018)], 'Reflektor', -.030, -.026, .001, cermin=True, uv=0, sr=.004); pel('Lampu_Sudut', X, [(.175, .000), (.250, .046), (.262, .078), (.244, .070), (.190, .030)], 'LED_Redup', -.026, -.020, .002, cermin=True, uv=0, sr=.004)
    Mf = bodi.MKA['M']; Lp = bodi._lp[:-1]; corong('Lampu_Kabut_Rumah', Lp, (-.030, .055, 0), 'Rumah_Lampu', .92, 'Rumah_Lampu', h=.010); q = [tuple(p) for p in Mf.ke(Lp)]; q = q if luas(q) > 0 else q[::-1]; from .alat import _geser; Xf = ab(Mf); lr, dl = _geser(q, -.004), _geser(q, .013); pel('Lampu_Kabut_Bingkai', Xf, lr, 'Hitam', -.003, .0035, .0012, [dl], cermin=True, uv=0); pel('Lampu_Kabut_Lensa', Xf, _geser(q, .010), 'Lensa', .0008, .0022, 0, cermin=True, uv=0, kisi_=.05)
    _c = tembus(Mf, 'B7', [(1222, 1268)])[0]; Xk = di(Mf, _c, (.55, .83, .05))
    for i, u in enumerate((-.030, .030)): a = Xk(u, 0, -.040); n = Xk(u, 0, 0)-a; bm = bmesh.new(); putar(bm, a, n, [(0, .010), (.010, .020), (.028, .026), (.029, .024), (.012, .008)], 20); jd(f'Lampu_Kabut_Cermin_{i}', bm, 'Reflektor', True, uv=0); bm = bmesh.new(); putar(bm, a, n, [(.008, .010), (.016, .009), (.020, .0003)], 16); jd(f'Lampu_Kabut_LED_{i}', bm, 'LED', True, uv=0)
    I = tembus(Mf, 'B7', [(1085, 1301), (1235, 1323), (1284, 1335), (1306, 1360), (1331, 1412)]); O_ = tembus(Mf, 'B7', [(1086, 1287), (1240, 1306), (1296, 1318), (1318, 1350), (1345, 1410)]); pel('Lampu_Kabut_Bawah', Xf, [tuple(p) for p in np.vstack([Mf.ke(I), Mf.ke(O_)[::-1]])], 'LED_Redup', -.020, -.014, .001, cermin=True, uv=0, sr=.004); m_ = np.array(_geser(q, .0045)); P = np.vstack([m_, m_[:1]]); c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; T = [(np.interp(t, c, P[:, 0]), np.interp(t, c, P[:, 1])) for t in np.linspace(0, c[-1], 9)[:-1]]; bauts('Lampu_Kabut_Baut', [(Mf.X(np.array([t]))[0]+nrm(Mf, t)*.0032, nrm(Mf, t)) for t in T], r=.0036, h=.0012)
def lubang_kap():
    M = bodi.KAP['M']; C = gelung(*bodi.lbK); C = rapat3(C, .02); dl = lambda s: .012+.135*np.clip((.256-s)/.60, 0, 1)**.8; D = C.copy(); c0 = C.mean(0); D = C+(c0-C)*.03; D[:, 2] = [float(M.X(M.ke(p[None]))[0][2])-dl(p[1]) for p in D]; bm = bmesh.new(); kisi(bm, [C, C*.5+D*.5, D], True); bm.normal_update()
    if sum(f.normal.dot(B(*c0)-f.calc_center_median()) for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    jd('Lubang_Kap_Dinding', bm, 'Karbon', True, pas=False); q = [tuple(p) for p in np.asarray(D)[:, :2]]; lantai = lambda u, v, w=0.: B(u, v, float(M.X(M.ke(np.array([[u, v, .85]])))[0][2])-dl(v)+w); pel('Lubang_Kap_Dasar', lantai, q, 'Karbon_Doff', -.004, 0, 0, cermin=True, kisi_=.035)
    a, b = np.array(oI_), np.array(oM_); X = lambda u, v, w=0.: B(*(a+(b-a)*u+np.array([0, .018+.03*v, -.012-.125*v+w])))
    sarang('Lubang_Kap_Radiator', X, [(0.02, 0), (.98, 0), (.98, 1), (.02, 1)], .06, alas=.0); bpy_obj('Lubang_Kap_Radiator_Alas')
    E = np.vstack([bodi.lbK[1], bodi.lbK[2][1:]]); G = [[p+[0, -.012, .0025], p+[0, 0, .0085], p+[0, .016, .010], p+[0, .018, .004]] for p in E]; muka_kisi('Lubang_Kap_Bibir', [[tuple(q) for q in g] for g in G], 'Karbon', .002, True)
    for n, (L, R_, A) in enumerate(((bodi.v1L, bodi.v1R, bodi.v1A), (bodi.v2L, bodi.v2R, bodi.v2A))):
        d = np.array([0, 0, -.034]); Q = [A, L, R_]; bm = bmesh.new(); f = lambda *p: bm.faces.new([bm.verts.new(B(*q)) for q in p]); m = [np.array(q)*[-1, 1, 1] for q in Q]; f(A, L+d, m[1]+d); f(A, L, L+d); f(A, m[1]+d, m[1]); f(L+d, L, R_, m[1], m[1]+d); bm.normal_update(); c = B(*(np.array(R_)*.6+np.array(A)*.4+[0, 0, .05])); [x.normal_flip() for x in bm.faces if x.normal.dot(c-x.calc_center_median()) < 0]; jd(f'Lubang_Tengah_{n}', bm, 'Karbon', False, pas=False)
    X = di(M, (.474, -.582, .698), (.35, .9, .2)); kancing('Kancing_Kap', X, .115, .052)
oI_, oM_ = bodi.oI, bodi.oM
def bpy_obj(n):
    import bpy
    o = bpy.data.objects[n]; common.STATE['ALL_OBJS'].remove(o); bpy.data.objects.remove(o)
def spatbor():
    M = bodi.SPA['M']; xo = lambda s: np.interp(s, (-.20, .0, .28), (.945, .952, .945)); xi = lambda s: np.interp(s, (-.20, .28), (.795, .835)); f = lambda x, s, w: (lambda q: tuple(M.X(q[None])[0]+nrm(M, q)*w))(M.ke(np.array([[x, s, .79]]))[0]); S = np.linspace(-.205, .275, 14)
    muka_kisi('Kisi_Spatbor_Alas', [[f(x, s, .0012) for x in np.linspace(xi(s), xo(s), 7)] for s in np.linspace(-.225, .295, 20)], 'Karbon', .001, True); bm = bmesh.new()
    for s in S: kisi(bm, [[f(x, s+d, w) for d, w in ((-.004, .0015), (.004, .0050), (.020, .0095), (.0225, .0092), (.0225, .0070), (.006, .0015))] for x in np.linspace(xi(s)+.012, xo(s)-.012, 6)], True, True)
    jd('Kisi_Spatbor', bm, 'Hitam', True); bauts('Kisi_Spatbor_Baut', [((f(x(s)+d, s, .0022)), (0, 0, 1)) for s in (-.215, .035, .285) for x, d in ((xi, .006), (xo, -.006))], r=.0035, h=.0012)
    X = di(bodi.MKA['M'], (.985, -.372, .560), (.2, .3, 1)); kancing('Kancing_Spatbor', X, .080, .036)
    X = lambda u, v, w=0.: B(*(np.array([.955, .640, .215])+np.array([0, 0, 1])*v+np.array([-.155, .085, 0])*u+np.array([.35, .9, 0])*w)); sarang('Saluran_Spatbor', X, [(0, 0), (1, 0), (1, .56), (.2, .50), (0, .44)], .06, alas=.02)
BAGIAN = dict(gril=gril, lampu_depan=lampu, lubang_kap=lubang_kap, kisi_spatbor=spatbor)
