"""Buritan: bibir ekor, lampu, bidang karbon bertulisan, isi terbuka (knalpot, kamera, balok), sirip kap mesin, celah kap mesin."""
from .kecil import *
from . import bodi
from .bentuk import *
from .bodi import f1, f2, f3, f4, o1, o2, o3, o4, v0, v1, v2, v3, p1, p2
from .kulit import kulit
b1, b2, b3, b5 = P(.429, 3.352, .790), P(.427, 3.350, .743), P(.672, 3.196, .758), P(.634, 3.160, .694)
def lampu():
    k = lambda t: np.interp(t, (0, .454, .60, .708), (0, .454, .60, .708)); L = np.asarray(lip); D = lewat((0, 3.385, .788), (.25, 3.375, .789), b1, (.56, 3.262, .775), b3, n=len(L)); G = [[tuple(a*(1-t)+b*t+np.array([0, .006*math.sin(math.pi*t), 0])) for t in (0, .15, .5, 1)] for a, b in zip(L, D)]; muka_kisi('Bibir_Ekor', G, 'Karbon', .003, True, sudut=50)
    G = [[tuple(a*(1-t)+b*t) for t in (0, .5, 1)] for a, b in zip(tlE, tarik(np.vstack([b3, (.75, 3.145, .706), OC]), b3, OC, len(tlE)))]; muka_kisi('Bibir_Ekor_Sisi', G, 'Karbon', .002, True, sudut=50)
    a1 = lewat(b1, (.56, 3.262, .775), b3, n=16); a2 = lewat(b3, (.75, 3.145, .706), OC, n=14); a3 = lewat(OC, (.735, 3.120, .672), b5, n=14); a4 = lewat(b5, (.53, 3.262, .722), b2, n=16); F = muka([a1, a2, a3, a4, lurus(b2, b1, 5)], (.45, .88, .1), halus=2e-5); kulit('Lampu_Belakang_Lensa', [F], 'Lensa_Merah', h=.022, r=.0012, celah=.0015, sisip=.006); corong('Lampu_Belakang_Rumah', gelung(a1, a2, a3, a4, lurus(b2, b1, 5)), (-.03, -.060, 0), 'Rumah_Lampu', .90, 'Rumah_Lampu', h=.012); M = F['M']; X = di(M, (.665, 3.170, .722), (.80, -.58, -.10))
    def garis(n, L, w=.0075, h=-.010, m='LED_Merah'): L = np.array(L, float); d = L[-1]-L[0]; d /= np.linalg.norm(d); k = np.array([-d[1], d[0]]); pel(n, X, [tuple(p) for p in (L[0]+k*w, L[1]+k*w*.8, L[1]-k*w*.8, L[0]-k*w)], m, h-.005, h, .001, cermin=True, uv=0)
    garis('Lampu_Belakang_Y0', [(-.115, .012), (.020, .004)]); garis('Lampu_Belakang_Y1', [(.012, .004), (.058, .036)]); garis('Lampu_Belakang_Y2', [(.012, .004), (.112, -.044)])
    garis('Lampu_Belakang_Strip', [(-.24, .020), (-.10, .016)], .010, -.020, 'LED_Redup')
def panel():
    # ruang gelap di bawah bibir, lalu bidang karbon bertulisan yang menonjol
    sarang('Celah_Ekor_Sarang', bidang((0, 3.315, 0), (1, 0, 0), (0, 1, 0)), [(-.425, .742), (.425, .742), (.425, .790), (-.425, .790)], .0085, cermin=False, alas=.02); kotak('Celah_Ekor_Sekat', [((.215, 3.325, .765), (.006, .03, .052)), ((.0, 3.325, .765), (.10, .02, .040))], 'Karbon_Doff', .001, True)
    pr = [(3.300, .748), (3.336, .742), (3.352, .720), (3.350, .706), (3.334, .672), (3.312, .640), (3.296, .634)]; S = lambda x: -.10*(x/.45)**2*.45; G = [[(x, s+S(x)+(0 if x < .36 else -(x-.36)*.10), z+(.004 if x > .3 else 0)) for s, z in pr] for x in np.linspace(0, .43, 15)]; muka_kisi('Panel_Tulisan', G, 'Karbon', .003, True, sudut=35)
    # sayap karbon di antara lampu dan lubang samping
    a = [lewat(b2, (.53, 3.262, .722), b5, (.735, 3.120, .672), OC, n=30), lewat(o1, (.62, 3.190, .655), o4, n=30)]; muka_kisi('Panel_Lampu_Bawah', [[tuple(u*(1-t)+v*t) for t in (0, .33, .66, 1)] for u, v in zip(*a)], 'Karbon', .003, True)
    _z = [.634, .640, .672, .706, .720, .742, .748]; _s = [3.296, 3.312, 3.334, 3.350, 3.352, 3.336, 3.300]; gambar('Tulisan_Ekor', lambda u, v, w=0.: B(u, float(np.interp(.708+v, _z, _s))-.045*(u/.45)**2+.0035+w, .708+v), .20, .030, 'T_nama', 10, 6, t=.0015)
    C = gelung(lurus(o1, o2, 12), lurus(o2, o3, 10), lurus(o3, o4, 6), lurus(o4, o1, 16)); corong('Lubang_Ekor_Samping', C, (-.03, -.16, 0), 'Karbon', .80, h=.014); pipa('Lubang_Ekor_Selang', [[(.47, 3.18, .60), (.58, 3.13, .625), (.68, 3.05, .60)]], .011, 'Karet', True, 10, uv=0)
    # bilah tegak di samping bumper dan lantai gelap di bawahnya
    V = lewat(v0, v1, (.872, 3.168, .49), v2, v3, n=30); muka_kisi('Bilah_Tegak', [[tuple(p), tuple(p+[-.004, -.03, 0]), tuple(p+[-.012, -.13, 0])] for p in V], 'Karbon', .004, True)
    muka_kisi('Lantai_Ekor', [[tuple(a+(b-a)*t+np.array([0, d, 0])) for t in np.linspace(0, 1, 10)] for a, b, d in ((f2, RE3+[-.02, 0, 0], .012), (f2, RE3+[-.02, 0, 0], -.16))], 'Karbon', .006, True); kotak('Dinding_Ekor_Bawah', [((.79, 3.02, .305), (.26, .02, .14))], 'Gelap', 0, True)
def kamera_bumper():
    """Kamera bulat di bidang cat kanan dan kiri bumper; letak dibaca di foto A2."""
    M = bodi.BMP['M']; p = tembus(M, 'A2', np.array([(440+880*1520/1300, 820+245*1520/1300)]))[0]; print('kamera bumper', p.round(3).tolist()); X = di(M, tuple(p), (1, -.35, 0)); a = X(0, 0, 0); n = X(0, 0, .01)-a
    for nm, pr, m in (('Cincin', [(-.004, .041), (.003, .040), (.0045, .036), (.0035, .030)], 'Aluminium'), ('Rumah', [(.0032, .0305), (.0030, .029), (-.018, .024)], 'Hitam'), ('Lensa', [(-.004, .0235), (.004, .0215), (.0065, .015), (.0045, .011), (.0040, .0003)], 'Hitam_Kilap')): bm = bmesh.new(); putar(bm, a, n, pr, 28, nm != 'Cincin'); jd('Kamera_Bumper_'+nm, bm, m, True, uv=0)
def isi():
    pipa('Knalpot', [[(.262, 3.372, .518), (.264, 3.25, .519), (.262, 3.10, .515), (.22, 2.98, .49)]], .0355, 'Titanium_Gelap', True, 28, uv=0); bm = bmesh.new(); putar(bm, B(.262, 3.373, .518), Vector((0, 1, 0)), [(0, .0355), (0, .0325), (.10, .0320), (.101, .0003)], 28, False); jd('Knalpot_Dalam', bm, 'Gelap', True, uv=0); bm = bmesh.new()
    for x, z in ((.316, .474), (.346, .486)): putar(bm, B(x, 3.315, z), Vector((0, -1, 0)), [(0, .0135), (.010, .0135), (.012, .0105), (.024, .009), (.025, .006)], 16)
    jd('Knalpot_Dudukan', bm, 'Aluminium', True, uv=0); kotak('Kamera_Mundur', [((0, 3.31, .502), (.072, .052, .056))], 'Aluminium', .004); bm = bmesh.new(); putar(bm, B(0, 3.336, .505), Vector((0, -1, 0)), [(0, .019), (.006, .019), (.008, .014), (.004, .012)], 20); jd('Kamera_Mundur_Lensa', bm, 'Hitam_Kilap', uv=0)
    xs = [-.565, -.500, -.300, -.285, -.10, .10, .285, .300, .500, .565]; sr = [3.238, 3.280, 3.340, 3.345, 3.425, 3.425, 3.345, 3.340, 3.280, 3.238]; zt = [.400, .408, .416, .416, .432, .432, .416, .416, .408, .400]; zb = [.325, .331, .352, .352, .370, .370, .352, .352, .331, .325]; G = [[(x, s-.075, t+.012), (x, s-.004, t+.004), (x, s, t-.006), (x, s, b+.006), (x, s-.010, b), (x, s-.075, b)] for x, s, t, b in zip(xs, sr, zt, zb)]; lof('Balok_Ekor', G, 'Karbon', sudut=25)
    kotak('Lampu_Hujan', [((.0, 3.434, .427), (.076, .030, .112))], 'Karbon', .005); kotak('Lampu_Hujan_Muka', [((.0, 3.450, .427), (.060, .006, .096))], 'Hitam_Kilap', .002); bm = bmesh.new()
    for j in range(6):
        for i in range(2): putar(bm, B(-.012+.024*i, 3.4525, .465-.015*j), Vector((0, -1, 0)), [(0, .0062), (.002, .0055), (.0026, .0003)], 12)
    jd('Lampu_Hujan_LED', bm, 'LED_Merah', uv=0)
    kotak('Mesin_Gelap', [((0, 2.70, .50), (1.02, .90, .52)), ((0, 3.16, .43), (.95, .02, .40))], 'Gelap', 0); kotak('Girboks', [((0, 3.215, .505), (.20, .09, .11)), ((.13, 3.20, .56), (.09, .05, .05)), ((-.16, 3.20, .565), (.11, .05, .04))], 'Hitam', .008); kotak('Girboks_Pelat', [((.045, 3.262, .565), (.050, .003, .016))], 'Kuning', .001); pipa('Lengan_Ayun', [[(.10, 3.20, .45), (.60, 2.95, .40)], [(.10, 3.24, .56), (.60, 3.0, .52)]], .012, 'Baja', True, 10, halus=False, uv=0)
    pipa('Selang_Ekor', [[(-.12, 3.24, .56), (-.05, 3.27, .58), (.02, 3.27, .575), (.09, 3.25, .55)], [(.40, 3.28, .46), (.45, 3.24, .50), (.50, 3.16, .52)], [(-.42, 3.28, .47), (-.38, 3.24, .53), (-.33, 3.18, .56)]], .007, 'Karet', False, 8, uv=0); pipa('Derek_Belakang', [[(.60, 3.10, .255), (.60, 3.235, .235), (.60, 3.262, .218)]], .012, 'Hitam', False, 12, uv=0)
def kap_mesin():
    M = bodi.KMS['M']; WZ = 1410/1400; g = lambda uv: tembus(M, 'A2', np.array(uv, float)*WZ+[850, 250])
    for i, (a, b) in enumerate((((835, 190), (953, 220)), ((780, 217), (898, 258)), ((725, 247), (842, 290)), ((662, 280), (780, 325)))):
        p, q = g([a, b]); c = (p+q)/2; w = np.linalg.norm(q-p); X = di(M, tuple(c), tuple(q-p)); L = bulat([(-w/2, -.011), (w/2, -.011), (w/2, .011), (-w/2, .011)], .004, 3); pel(f'Celah_Mesin_{i}', X, L, 'Gelap', -.003, .0008, 0, cermin=True, uv=0, kisi_=.05); bm = bmesh.new(); kisi(bm, [[(lambda r: (r.x, common.HALF_WB-r.y, r.z))(X(u, v, h)) for v, h in ((.016, .0004), (.013, .0055), (.004, .0095), (.003, .0080), (.011, .0030))] for u in np.linspace(-w/2-.004, w/2+.004, 9)], True, True); jd(f'Celah_Mesin_Bibir_{i}', bm, 'Hitam', True, uv=0); print('celah mesin', c.round(3).tolist(), round(float(w), 3))
    for n, p, a in (('Kancing_Mesin_Depan', (.474, 2.071, 1.0), (1, .15, 0)), ('Kancing_Mesin_Belakang', (.287, 3.022, .85), (1, .15, 0))): kancing(n, di(M, p, a), .098, .054)
    z = lambda x, s: float(M.X(M.ke(np.array([[abs(x), s, 1.]])))[0][2]) if s > 1.86 else float(bodi.ATP['M'].X(bodi.ATP['M'].ke(np.array([[abs(x), s, 1.1]])))[0][2])
    T = [(1.790, 1.168, .150, .088), (1.86, 1.172, .150, .088), (2.0, 1.152, .142, .078), (2.18, 1.120, .124, .060), (2.36, 1.088, .100, .042), (2.56, 1.056, .070, .024), (2.76, 1.028, .040, .011), (2.92, 1.002, .018, .0055), (3.03, .984, .0085, .005), (3.09, .966, .0065, .004), (3.135, .915, .0055, .004)]; G = []
    for s, h, wb, wt in T: b = z(0, s); H = h-b; sk = lambda t: np.array([(-wb*1.12, -.006), (-wb, .004), (-wb*.55-wt*.45, H*.55), (-wt, H*.88), (-wt*.72, H), (0, H*1.02), (wt*.72, H), (wt, H*.88), (wb*.55+wt*.45, H*.55), (wb, .004), (wb*1.12, -.006)]); G.append([(x, s, (z(x, s) if y < .02 else b)+y) for x, y in sk(0)])
    muka_kisi('Sirip_Udara', G, 'Karbon', .003, sudut=45); f = lambda k, d: [(x*k, 1.790+d, (z(0, 1.79)+.012)+(zz-z(0, 1.79)-.012)*k) for x, _, zz in G[0][1:-1]]; bm = bmesh.new(); kisi(bm, [f(1.02, -.004), f(1.035, -.018), f(.97, -.026), f(.90, -.012), f(.86, .10)]); jd('Mulut_Atap', bm, 'Cat_Hijau', uv=0, solidify=.002); E = f(.90, .06); bm = bmesh.new(); bm.faces.new([bm.verts.new(B(*p)) for p in E]); jd('Mulut_Atap_Dalam', bm, 'Gelap', uv=0)
BAGIAN = dict(lampu_belakang=lampu, panel_ekor=panel, isi_ekor=isi, kamera_bumper=kamera_bumper, kap_mesin_detail=kap_mesin)
