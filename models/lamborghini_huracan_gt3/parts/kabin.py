"""Kabin ringkas: hanya yang tampak lewat kaca - rangka pengaman, jok, setir, dasbor."""
from .kecil import *
from .common import kosong
from mathutils import Matrix
from .kecil import pipa as pipa_, nrm
def rangka():
    from . import bodi; dorong = []
    def T(P):
        """Titik rancangan -> kabin Huracan, lalu didorong masuk sampai 38 mm di bawah atap, kaca, dan penutup mesin."""
        P = np.array(P, float); P = np.c_[P[:, 0]*.90, .52+.84*(P[:, 1]-1.04), P[:, 2]*.84+.072]
        for i, p in enumerate(P):
            q = np.array([abs(p[0]), p[1], p[2]])
            for _ in range(3):
                for M, ok in ((bodi.ATP['M'], .78 < q[1] < 1.85), (bodi.KACAD['M'], q[1] < .92), (bodi.KMS['M'], q[1] > 1.80), (bodi.KSP['M'], .3 < q[1] < 1.9 and q[2] > .80)):
                    if not ok: continue
                    k = M.ke(q[None])[0]; X = M.X(k[None])[0]; n = nrm(M, k); n = n if n[2]+n[0] > 0 else -n; d = float((X-q)@n)
                    if d < .038: q = q-n*(.038-d); dorong.append(.038-d)
            P[i] = (q[0]*(1 if p[0] >= 0 else -1), q[1], q[2])
        return P
    def pipa(nama, L, r, mat, cermin, n, halus=True, k=10, **kw): return pipa_(nama, [T(halusi(np.array(P, float), max(len(P)*k, 2)) if halus and len(P) > 2 else np.linspace(P[0], P[-1], 24)) for P in L], r*.9, mat, cermin, n, halus=False, **kw)
    r = .0195; L = [[(.60, 2.06, .12), (.60, 2.06, .80), (.565, 2.06, 1.08), (.500, 2.06, 1.195), (.40, 2.06, 1.232), (0, 2.06, 1.245)], [(.545, 2.05, 1.150), (.525, 1.75, 1.195), (.515, 1.48, 1.180), (.560, 1.25, 1.080), (.655, .96, .865), (.680, .90, .70), (.680, .88, .15)], [(.46, 2.08, 1.19), (.45, 2.60, 1.02), (.44, 3.10, .70)]]; pipa('Rangka', L, r, 'Pipa', True, 10, k=7, uv=0)
    D = [[(-.515, 1.47, 1.175), (.515, 1.47, 1.175)], [(-.50, 1.50, 1.18), (.46, 2.04, 1.20)], [(-.46, 2.05, 1.20), (.44, 3.10, .70)], [(-.60, 2.06, .35), (.52, 2.06, 1.16)], [(-.60, 2.06, .72), (.60, 2.06, .72)]]; pipa('Rangka_Silang', D, r*.92, 'Pipa', False, 10, halus=False, uv=0); pipa('Rangka_Pintu', [[(.685, .92, .62), (.700, 1.5, .47), (.610, 2.05, .30)], [(.685, .92, .30), (.705, 1.5, .47), (.610, 2.05, .66)]], r*.92, 'Pipa', True, 10, k=5, uv=0)
def jok():
    x0 = -.36; T = [(1.42, .30, .235, .10), (1.55, .275, .24, .12), (1.72, .260, .245, .13), (1.86, .30, .25, .13), (1.95, .46, .25, .12), (2.00, .64, .255, .11), (2.03, .82, .25, .10), (2.06, .96, .20, .07), (2.075, 1.06, .16, .12), (2.07, 1.13, .12, .08)]; G = []
    P = np.array(T); t = np.linspace(0, len(T)-1, 40); Q = np.stack([np.interp(t, np.arange(len(T)), P[:, k]) for k in range(4)], 1); d = np.gradient(Q[:, :2], axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
    for (s, z, w, h), (ds, dz) in zip(Q, d): n = np.array([-dz, ds]); n = n if n[0] < 0 or n[1] > 0 else -n; G.append([(x0+w*u, s+n[0]*h*abs(u)**4, z+n[1]*h*abs(u)**4) for u in np.linspace(-1, 1, 17)])
    muka_kisi('Jok', G, 'Karbon_Doff', .012, sudut=60); G2 = [[(x0+w*u*.78, s+n_[0]*(.012+.02*abs(u)**3), z+n_[1]*(.012+.02*abs(u)**3)) for u in np.linspace(-1, 1, 11)] for (s, z, w, h), n_ in [(q, (lambda n: n if n[0] < 0 or n[1] > 0 else -n)(np.array([-e[1], e[0]]))) for q, e in zip(Q[2:-3], d[2:-3])]]; muka_kisi('Jok_Bantal', G2, 'Kain', .018, sudut=70, uv=0)
    for i, x in enumerate((-.06, .06)): G = [[(x0+x+u, s-.030, z) for u in (-.036, 0, .036)] for s, z in ((2.05, .90), (2.02, .84), (1.975, .70), (1.925, .55), (1.86, .43))]; muka_kisi(f'Sabuk_{i}', G, ('Biru', 'Merah')[i], .003, uv=0)
def dasbor():
    G = [[(x, s-.05*(abs(x)/.70)**2, z-.03*(abs(x)/.70)**2) for x in np.linspace(-.70, .70, 21)] for s, z in ((.52, .885), (.72, .895), (.92, .905), (1.04, .895), (1.075, .865), (1.07, .80), (1.04, .70), (1.03, .55))]; muka_kisi('Dasbor', G, 'Kain', .004, sudut=60, uv=0); kotak('Konsol', [((0, 1.30, .36), (.16, .62, .46)), ((0, 1.12, .66), (.26, .05, .20), (18, 0, 0))], 'Karbon_Doff', .010)
    bm = bmesh.new(); rng = [(i, j) for i in range(4) for j in range(3)]; [putar(bm, B(-.09+.06*i, 1.152+.018*(1-j), .715-.05*j), Vector((0, -1, .3)), [(0, .010), (.010, .0095), (.014, .006)], 10) for i, j in rng]; jd('Konsol_Tombol', bm, ['Merah'], uv=0); X = bidang((-.36, 1.085, .945), (1, 0, 0), (0, 1, .25)); pel('Layar', X, [(-.105, -.060), (.105, -.060), (.105, .060), (-.105, .060)], 'Hitam', -.025, 0, .003, sr=.008, uv=0); gambar('Layar_Gambar', X, .19, .107, 'T_layar', 1, 1, .001)
    e = kosong('Steering_Wheel', matriks=Matrix.Translation(B(-.36, 1.34, .800))@Matrix.Rotation(math.radians(-68), 4, 'X')); n0 = len(common.STATE['ALL_OBJS']); X = lambda u, v, w=0.: Vector((u, v, w)); bm = bmesh.new(); add_tube(bm, [Vector((.145*math.copysign(abs(math.cos(t))**.75, math.cos(t)), .105*math.copysign(abs(math.sin(t))**.75, math.sin(t)), 0)) for t in np.linspace(0, math.tau, 40, endpoint=False)], ellipse_2d(.014, .016, 10), closed=True); jd('Setir_Gelang', bm, 'Karet', uv=0); pel('Setir_Tengah', X, [(-.135, -.040), (.135, -.040), (.125, .045), (.06, .075), (-.06, .075), (-.125, .045)], 'Karbon', -.012, .012, .004, sr=.012); bm = bmesh.new()
    for u, v in ((-.09, .035), (-.09, -.012), (.09, .035), (.09, -.012), (-.045, -.024), (.045, -.024)): putar(bm, Vector((u, v, .011)), Vector((0, 0, 1)), [(0, .010), (.006, .0095), (.008, .006)], 12)
    jd('Setir_Tombol', bm, 'Kuning', uv=0); gambar('Setir_Layar', X, .078, .045, 'T_layar', 1, 1, .0135)
    for o in common.STATE['ALL_OBJS'][n0:]: o.parent = e
    pipa('Setir_Batang', [[(-.36, 1.33, .797), (-.36, 1.06, .690)]], .022, 'Hitam', False, 12, halus=False, uv=0)
def _ubah(F):
    """Kabin dirancang di ukuran sedan; di sini dirapatkan ke kabin Huracan yang rendah dan maju."""
    def g():
        n0 = len(common.STATE['ALL_OBJS']); h = common.HALF_WB; A = Matrix(((.90, 0, 0, 0), (0, .84, 0, h-.52-.84*(h-1.04)), (0, 0, .84, .072), (0, 0, 0, 1))); import bpy; E = [o for o in common.STATE['ROOT_COL'].objects if o.type == 'EMPTY']; F()
        for o in common.STATE['ALL_OBJS'][n0:]:
            if o.type == 'MESH' and o.parent is None: o.data.transform(A)
        for o in common.STATE['ROOT_COL'].objects:
            if o.type == 'EMPTY' and o not in E: l, r, s = o.matrix_basis.decompose(); o.matrix_basis = Matrix.LocRotScale(A@l, r, s*.90)
    return g
BAGIAN = dict(rangka=rangka, jok=_ubah(jok), dasbor=_ubah(dasbor))
