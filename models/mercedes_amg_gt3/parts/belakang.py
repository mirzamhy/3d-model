"""Buritan: lampu, bibir ekor bebek, lampu rem, kunci, bintang, saluran sudut."""
from .kecil import *
from . import bodi
from .bentuk import *
from .kulit import kulit
def lampu():
    C = gelung(tU1, tU2, R(tD2), R(tD1)); F = muka([tU1, tU2, R(tD2), R(tD1)], (.50, .86, .05), [(.62, 3.485, .728), (.76, 3.36, .728)], halus=1e-5); kulit('Lampu_Belakang_Lensa', [F], 'Lensa_Merah', h=.022, r=.0012, celah=.0022, sisip=.006); corong('Lampu_Belakang_Rumah', C, (-.03, -.075, 0), 'Rumah_Lampu', .88, 'Rumah_Lampu', h=.012); M = F['M']; X = ab(M); U = lambda *T: M.ke(tembus(M, *pt('h1', *T)))
    def garis(n, L, w=.0032, h=-.012, m='LED_Merah'): L = halusi(np.array(L), 48); d = np.gradient(L, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; k = np.c_[-d[:, 1], d[:, 0]]; pel(n, X, [tuple(p) for p in np.vstack([L+k*w, (L-k*w)[::-1]])], m, h-.005, h, .001, cermin=True, uv=0)
    garis('Lampu_Belakang_LED_0', U((560, 603), (640, 640), (800, 655), (1000, 657), (1190, 647), (1300, 625), (1360, 580), (1385, 540)), .0042); garis('Lampu_Belakang_LED_1', U((640, 560), (800, 545), (1000, 540), (1200, 536), (1340, 535)), .0026, -.020, 'LED_Redup'); T = np.array(U((600, 592), (760, 600), (900, 602), (1080, 600), (1230, 592))); T = halusi(T, 60)[::5]; bm = bmesh.new()
    for u, v in T: a = X(u, v, -.024); putar(bm, a, X(u, v, 0)-a, [(0, .0105), (.006, .0095), (.009, .006), (.010, .0003)], 14)
    jd('Lampu_Belakang_Titik', bm, 'LED_Merah', True, uv=0)
    C = gelung(spB, lurus(SE, OE, 12), R(oI)); corong('Saluran_Sudut', C, (-.05, -.24, 0), 'Karbon_Doff', .90, h=.018)
    for i, (x, s) in enumerate(((.835, 3.375), (.880, 3.345), (.925, 3.300))): pel(f'Saluran_Sudut_Sirip_{i}', sisi_x(x), [(3.12, .19), (s-.015, .19), (s-.030, .30), (s-.055, .44), (s-.085, .495), (3.12, .495)], 'Hitam', -.0015, .0015, .0005, cermin=True, uv=0)
def bagasi():
    M = bodi.MBG['M']; X = di(M, (0, 3.575, .793), (1, 0, 0)); pipa('Bintang_Belakang_Gelang', [(lambda p: (p.x, common.HALF_WB-p.y, p.z))(X(.037*math.cos(t), .037*math.sin(t), .004)) for t in np.linspace(0, math.tau, 49)[:-1]], .0028, 'Krom', False, 8, tutup=True, halus=False, uv=0); bm = bmesh.new(); m = bm.verts.new(X(0, 0, .009)); V = []
    for k in range(3): t = math.pi/2+math.tau*k/3; V += [bm.verts.new(X(.0365*math.cos(t), .0365*math.sin(t), .003)), bm.verts.new(X(.0068*math.cos(t+math.pi/3), .0068*math.sin(t+math.pi/3), .003))]
    [bm.faces.new((m, V[i], V[(i+1) % 6])) for i in range(6)]; bm.faces.new(V[::-1]); jd('Bintang_Belakang', bm, 'Krom', sudut=5, uv=0)
    kancing('Kancing_Bagasi', di(M, (.290, 3.560, .770), (1, -.1, 0)), .105, .056); kancing('Kancing_Dek', di(bodi.DEK['M'], (.40, 3.10, .92), (1, .1, 0)), .085, .036)
    kotak('Lampu_Rem_Rumah', [((0, 3.538, .851), (.330, .034, .024))], 'Hitam_Kilap', .008); kotak('Lampu_Rem', [((0, 3.556, .851), (.312, .006, .014))], 'Lensa_Merah', .003, uv=0); kotak('Lampu_Rem_LED', [((-.140+.02*i, 3.5575, .851), (.012, .006, .008)) for i in range(15)], 'LED_Merah', .001, uv=0)
    L = np.vstack([lip[:-1], [LP]]); L = L[L[:, 0] < .515]; w = lambda x: 1-.55*mulus(np.clip((x-.36)/.16, 0, 1)); from .kulit import bagi; L = bagi(L, .03); G = []
    for x, s, z in L: k = w(x); G.append([(x, s-.060, z+.0035), (x, s-.030*k, z+.0045), (x, s+.012*k, z+.010*k), (x, s+.022*k, z+.006*k), (x, s+.018*k, z-.004), (x, s-.002, z-.012)])
    muka_kisi('Bibir_Bagasi', G, 'Karbon', .003, True, sudut=50)
from .dasar import mulus
BAGIAN = dict(lampu_belakang=lampu, buritan=bagasi)
