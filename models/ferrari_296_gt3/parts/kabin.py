"""Kabin ringkas: hanya yang tampak lewat kaca - rangka pengaman, jok, setir, dasbor."""
from .kecil import *
from .common import kosong
from mathutils import Matrix
def rangka():
    """Rangka pengaman dalam ukuran 296: 5 cm di bawah kulit atap, berakhir di sekat belakang jok."""
    r = .0190; L = [[(.60, 1.67, .12), (.60, 1.67, .72), (.553, 1.67, .930), (.470, 1.67, 1.000), (.36, 1.67, 1.030), (0, 1.67, 1.048)], [(.468, 1.66, .998), (.458, 1.35, 1.030), (.468, 1.05, .995), (.520, .86, .925), (.605, .66, .810), (.668, .50, .670), (.680, .45, .15)]]; pipa('Rangka', L, r, 'Pipa', True, 10, k=7, uv=0)
    D = [[(-.470, 1.02, .990), (.470, 1.02, .990)], [(-.455, 1.06, .995), (.42, 1.65, 1.005)], [(-.60, 1.67, .30), (.50, 1.67, .985)], [(-.60, 1.67, .62), (.60, 1.67, .62)]]; pipa('Rangka_Silang', D, r*.92, 'Pipa', False, 10, halus=False, uv=0); pipa('Rangka_Pintu', [[(.685, .50, .54), (.700, 1.08, .41), (.610, 1.66, .26)], [(.685, .50, .26), (.705, 1.08, .41), (.610, 1.66, .57)]], r*.92, 'Pipa', True, 10, k=5, uv=0)
def jok():
    x0 = -.36; T = [(1.42, .30, .235, .10), (1.55, .275, .24, .12), (1.72, .260, .245, .13), (1.86, .30, .25, .13), (1.95, .46, .25, .12), (2.00, .64, .255, .11), (2.03, .82, .25, .10), (2.06, .96, .20, .07), (2.075, 1.06, .16, .12), (2.07, 1.13, .12, .08)]; G = []
    P = np.array(T); t = np.linspace(0, len(T)-1, 40); Q = np.stack([np.interp(t, np.arange(len(T)), P[:, k]) for k in range(4)], 1); d = np.gradient(Q[:, :2], axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
    for (s, z, w, h), (ds, dz) in zip(Q, d): n = np.array([-dz, ds]); n = n if n[0] < 0 or n[1] > 0 else -n; G.append([(x0+w*u, s+n[0]*h*abs(u)**4, z+n[1]*h*abs(u)**4) for u in np.linspace(-1, 1, 17)])
    muka_kisi('Jok', G, 'Karbon_Doff', .012, sudut=60); G2 = [[(x0+w*u*.78, s+n_[0]*(.012+.02*abs(u)**3), z+n_[1]*(.012+.02*abs(u)**3)) for u in np.linspace(-1, 1, 11)] for (s, z, w, h), n_ in [(q, (lambda n: n if n[0] < 0 or n[1] > 0 else -n)(np.array([-e[1], e[0]]))) for q, e in zip(Q[2:-3], d[2:-3])]]; muka_kisi('Jok_Bantal', G2, 'Kain', .018, sudut=70, uv=0)
    for i, x in enumerate((-.06, .06)): G = [[(x0+x+u, s-.030, z) for u in (-.036, 0, .036)] for s, z in ((2.05, .90), (2.02, .84), (1.975, .70), (1.925, .55), (1.86, .43))]; muka_kisi(f'Sabuk_{i}', G, ('Biru', 'Merah')[i], .003, uv=0)
def dasbor():
    from .bentuk import wsb; sf = lambda x: float(np.interp(abs(x), wsb[:, 0], wsb[:, 1]))+.075; k = lambda x, s, z: (x/.93, s+.455, (z-.006)/.865); G = [[k(x, sf(x)*(1-t)+(.585-.05*(x/.66)**2)*t, z-.02*(x/.66)**2) for x in np.linspace(-.655, .655, 23)] for t, z in ((0, .690), (.04, .716), (.35, .748), (.75, .776), (.94, .770), (1., .745), (.99, .69), (.93, .60), (.91, .48))]; muka_kisi('Dasbor', G, 'Kain', .004, sudut=60, uv=0); kotak('Konsol', [((0, 1.30, .36), (.16, .62, .46)), ((0, 1.12, .66), (.26, .05, .20), (18, 0, 0))], 'Karbon_Doff', .010)
    bm = bmesh.new(); rng = [(i, j) for i in range(4) for j in range(3)]; [putar(bm, B(-.09+.06*i, 1.152+.018*(1-j), .715-.05*j), Vector((0, -1, .3)), [(0, .010), (.010, .0095), (.014, .006)], 10) for i, j in rng]; jd('Konsol_Tombol', bm, ['Merah'], uv=0); X = bidang((-.36, 1.085, .945), (1, 0, 0), (0, 1, .25)); pel('Layar', X, [(-.105, -.060), (.105, -.060), (.105, .060), (-.105, .060)], 'Hitam', -.025, 0, .003, sr=.008, uv=0); gambar('Layar_Gambar', X, .19, .107, 'T_layar', 1, 1, .001)
    e = kosong('Steering_Wheel', matriks=Matrix.Translation(B(-.36, 1.34, .800))@Matrix.Rotation(math.radians(-68), 4, 'X')); n0 = len(common.STATE['ALL_OBJS']); X = lambda u, v, w=0.: Vector((u, v, w)); bm = bmesh.new(); add_tube(bm, [Vector((.145*math.copysign(abs(math.cos(t))**.75, math.cos(t)), .105*math.copysign(abs(math.sin(t))**.75, math.sin(t)), 0)) for t in np.linspace(0, math.tau, 40, endpoint=False)], ellipse_2d(.014, .016, 10), closed=True); jd('Setir_Gelang', bm, 'Karet', uv=0); pel('Setir_Tengah', X, [(-.135, -.040), (.135, -.040), (.125, .045), (.06, .075), (-.06, .075), (-.125, .045)], 'Karbon', -.012, .012, .004, sr=.012); bm = bmesh.new()
    for u, v in ((-.09, .035), (-.09, -.012), (.09, .035), (.09, -.012), (-.045, -.024), (.045, -.024)): putar(bm, Vector((u, v, .011)), Vector((0, 0, 1)), [(0, .010), (.006, .0095), (.008, .006)], 12)
    jd('Setir_Tombol', bm, 'Kuning', uv=0); gambar('Setir_Layar', X, .078, .045, 'T_layar', 1, 1, .0135)
    for o in common.STATE['ALL_OBJS'][n0:]: o.parent = e
    pipa('Setir_Batang', [[(-.36, 1.33, .797), (-.36, 1.06, .690)]], .022, 'Hitam', False, 12, halus=False, uv=0)
def kabin():
    """Dibuat di ukuran dasar, lalu digeser dan diskala ke kabin 296 yang lebih maju dan rendah."""
    import bpy
    rangka(); L = common.STATE['ALL_OBJS']; n = len(L); jok(); dasbor(); M = Matrix.Diagonal((.93, 1., .865, 1.)); M.translation = Vector((0, .455, .006))
    for o in list({id(x): x for x in L[n:]}.values()):
        if o.parent is None: o.matrix_world = M@o.matrix_world
    bpy.context.view_layer.update(); e = bpy.data.objects['Steering_Wheel']; e.matrix_world = M@e.matrix_world if (e.matrix_world.translation-M@e.matrix_world.translation).length > .3 and e not in L[n:] else e.matrix_world
BAGIAN = dict(kabin=kabin)
