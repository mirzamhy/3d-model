"""Muka NMAX: lampu V dengan DRL huruf L dan dua proyektor, moncong, paruh, kaca depan. Titik kedalaman: ukur/muka_ukur.json."""
import json, math
from pathlib import Path
import bmesh, numpy as np
from . import common
from .common import B, new_obj
from .alat import bulat, baut, putar
from .garis import G
from .medan import Medan, lembar, penuh
U = json.loads((Path(__file__).resolve().parent.parent/'ukur'/'muka_ukur.json').read_text()); v = lambda *n: [U[a][b] for a, b in (q.split('.') for q in n)]
SIL = np.array([(0, s, z) for s, z in U['siluet_tengah']]); j = lambda n, k=6: list(G(n)[::k]); mundur = lambda P, d: [np.array(p)+[0, d, 0] for p in P]
_C = {}
def medan():
    if _C: return _C
    _C['lampu'] = Medan([(0, a, z) for a, z in U['siluet_tengah'][6:12]]+v('lampu.cor', 'lampu.sein_in')+[(.0905, .0723, .7975), (.0460, .0398, .7777), (.0711, .0555, .7368), (.1353, .1000, .8203), (.030, .0215, .7146)]+j('lB', 10)+j('lA', 10)[3:], 1.5e-5)      # lC dan lD terlacak ke pantulan kaca: tidak dipakai
    _C['kaca'] = Medan(list(U['kaca'].values())[:9]+list(SIL[:7])+v('kaca.baut_atas', 'kaca.baut_bawah', 'kaca.puncak_bwh'), 2e-6)
    K = _C['kaca']; q = [(x, z) for z in (.93, .98, 1.03, 1.08, 1.12) for x in (0, .05, .10, .15) if x < .10+(1.12-z)*.4]
    _C['moncong'] = Medan(mundur(K.X(q), .014)+mundur(j('lA', 8), .004)+j('pL', 12)+[(0, .0230, .853), (0, .040, .875), (.05, .040, .855)], 4e-6)
    _C['paruh'] = Medan(v('paruh.st_c', 'paruh.st_r', 'paruh.pr_r', 'paruh.bt_c', 'paruh.bt_r')+mundur(v('lampu.cor', 'lampu.sein_in', 'lampu.lens_bot', 'lampu.lens_br'), .008), 4e-6)
    return _C
LENSA = [(1000,461),(1012,463.5),(1023,471),(1029,482),(1027,500),(1028.5,507),(1034,507),(1060,494),(1090,478),(1119,457),(1123,459),(1117,490),(1109,520),(1101,539),(1093,547),(1073,555),(1071,549),(1071,528),(1060,531),(1030,543),(1025,547),(1021,556),(1011,561.5),(1000,563)]
def lampu():
    M = medan()['lampu']; L = penuh(M.f32(LENSA)); r = [.0001, .002, .003, .0025, .001, .002, .002, .008, .008, .003, .003, .01, .01, .006, .005, .003, .002, .003, .01, .003, .003, .004, .005, .0001]; L = bulat(L, r+r[1:-1][::-1], 5)
    from .alat import _geser, _luas
    L = L if _luas(L) > 0 else L[::-1]; o = lambda d: _geser(L, d)
    lembar('Kaca_Lampu_Depan', M, o(.0012), (), 'Kaca_Lampu', -.0016, 0, .0005, .006); lembar('Bingkai_Lampu', M, o(-.0016), [o(.0030)], 'Hitam_Kilap', -.0300, .0006, .0008, .006); lembar('Rumah_Lampu', M, o(-.0010), (), 'Hitam_Kilap', -.0340, -.0300, 0, .008)
    P = lambda uv: M.f32(uv); drl = [(1101,476),(1093,480),(1083,497),(1070,510),(1042,519.5),(1012,521.5),(1032,527),(1043,529),(1071,518.5),(1086,504)]
    b = bulat([tuple(p) for p in P(drl)], [.002,.003,.008,.008,.006,.001,.004,.008,.008,.008], 5); lembar('DRL', M, b, (), 'Cincin_LED', -.0150, -.0085, .0014, .004, cermin=True)
    d2 = [(1109,470),(1088,480),(1060,496),(1034,508.5),(1010,517),(1012,527),(1036,533),(1062,526),(1080,517),(1096,497)]; b2 = bulat([tuple(p) for p in P(d2)], .004, 4); lembar('Rumah_DRL', M, b2, (), 'Abu_Lampu', -.0215, -.0155, .0015, .006, cermin=True)
    s = [(1117,482),(1110,515),(1102,534),(1093,541),(1081,544.5),(1080,527),(1095,511)]; b3 = bulat([tuple(p) for p in P(s)], .002, 3); lembar('Reflektor_Sein_Depan', M, b3, (), 'Reflektor_Rusuk', -.0160, -.0110, .0010, .005, cermin=True, uv=42.); lembar('Lensa_Sein_Depan', M, b3, (), 'Kaca_Sein', -.0075, -.0062, .0004, .006, cermin=True)
    k = [(1080,524),(1076,524),(1075,549),(1080,548),(1080,545.5),(1077.8,546),(1078.4,527),(1080,527)]; lembar('Lis_Sein', M, [tuple(p) for p in P(k)], (), 'Krom', -.0110, -.0040, .0004, .004, cermin=True)
    # dua proyektor: kubah kaca, cincin krom, corong hitam
    a = B(0, 0, 0)-B(0, 1, 0)
    kc, cr, ht, mt = (bmesh.new() for _ in range(4))
    for y, R in ((494, .0135), (536, .0160)):
        x, z = M.f32([(1000, y)])[0]; s0 = float(M.s([(0, z)])[0])+.0085; p = B(0, s0+R*.75, z); t = np.linspace(0, math.pi/2, 12)
        putar(kc, p, a, [(R*.72*math.sin(q), R*math.cos(q)+1e-5) for q in t], 48); putar(cr, p-a*.004, a, [(0, R*1.02), (0, R*1.16), (.0042, R*1.16), (.0050, R*1.10), (.0050, R*1.02)], 48); putar(ht, p-a*.012, a, [(0, R*1.17), (.011, R*1.17), (.013, R*1.30), (.0125, R*1.42), (0, R*1.42)], 48); putar(mt, p-a*.006, a, [(0, R*.6), (.0045, R*.6), (.0048, R*.2)], 32)
    for n, m_, mt_ in (('Proyektor_Lensa', kc, 'Kaca_Proyektor'), ('Proyektor_Cincin', cr, 'Abu_Lampu'), ('Proyektor_Corong', ht, 'Hitam_Kilap'), ('Proyektor_LED', mt, 'LED_Mata')): new_obj(n, m_, mt_, sharp_angle=40)
    # lis lengkung terang di atas DRL (bibir kaca)
    q = P([(1000,518),(1012,516.5),(1030,510),(1060,496.5),(1090,482),(1117,466)]); X = M.X(q, .0004); X[0, 0] = 0; Y = np.vstack([X[1:][::-1]*[-1, 1, 1], X]); bm = bmesh.new(); common.add_tube(bm, common.catmull([B(*p) for p in Y], 8), common.ellipse_2d(.0011, .0009, 8)); new_obj('Lis_Lampu', bm, 'Krom_Gelap', sharp_angle=60)
def moncong():
    M = medan()['moncong']; H = [(1000,277),(1040,280),(1058,286),(1072,300),(1092,335),(1116,372),(1111,412),(1103,440),(1093,474),(1060,493),(1033,508),(1024,500),(1023,482),(1016,474),(1000,470)]
    lembar('Moncong', M, bulat(penuh(M.f32(H)), [.0001]+[.006]*13+[.0001]+[.006]*13, 4), (), 'Satin_Hitam', -.0024, 0, .0008, .007)
    # pita celah hitam di bawah kaca
    q = [(1117,368),(1112,378),(1103,414),(1092,437),(1038,471),(1016,461),(1014,455),(1037,464),(1089,431),(1099,410),(1112,366)]; lembar('Pita_Moncong', M, bulat([tuple(p) for p in M.f32(q)], .002, 3), (), 'Hitam_Kilap', -.001, .0022, .0008, .006, cermin=True)
def paruh():
    M = medan()['paruh']; H = [(1000,556),(1012,555),(1019,549),(1025,541),(1060,526),(1072,524),(1075,553),(1082,565),(1096,598),(1064,603.5),(1000,611)]
    lembar('Paruh', M, bulat(penuh(M.f32(H)), [.0001]+[.003]*9+[.0001]+[.003]*9, 4), (), 'Plastik', -.0026, 0, .0010, .006)
    b = [(1000,594),(1050,585),(1056,586),(1066,595),(1064,603.5),(1000,611)]; lembar('Paruh_Bibir', M, bulat(penuh(M.f32(b)), [.0001, .006, .004, .003, .004, .0001, .004, .003, .004, .006], 5), (), 'Plastik', -.003, .0070, .0040, .005)
    g = [(1012,570),(1036,560),(1062,541),(1066,566),(1040,579),(1010,586)]; lembar('Paruh_Muka', M, bulat([tuple(p) for p in M.f32(g)], .006, 5), (), 'Plastik', -.002, .0030, .0026, .005, cermin=True)
KACA = [(1000,224),(1040,228),(1074,236.5),(1086,244),(1092,255),(1103,285),(1119,335),(1121,345),(1118,357),(1100,413),(1090,432),(1037,466.5),(1018,456),(1000,449)]
def kaca():
    M = medan()['kaca']; K = bulat(penuh(M.f32(KACA)), [.0001, .02, .012, .012, .012, .03, .03, .010, .012, .02, .02, .012, .012, .0001]+[.012, .012, .02, .02, .012, .010, .03, .03, .012, .012, .012, .02], 6); lembar('Kaca_Depan', M, K, (), 'Kaca_Asap', -.0030, 0, .0010, .008); bt, kr = bmesh.new(), bmesh.new()
    for n in ('baut_atas', 'baut_bawah'):
        x, s, z = U['kaca'][n]
        for sg in (1, -1):
            c = M.X([(sg*x, z)])[0]; d = M.n([(sg*x, z)])[0]; p = B(*c); a = B(*(c+d))-p; putar(kr, p-a*.016, a, [(0, .0075), (.0125, .0075), (.0155, .0100), (.0178, .0098), (.0184, .0085)], 28); baut(bt, p+a*.0020, a, .0062, .0030, 'L', ring=False)
    new_obj('Kaca_Baut', bt, 'Baut_Hitam', sharp_angle=30); new_obj('Kaca_Karet', kr, 'Karet', sharp_angle=40)
def bangun(): lampu(); moncong(); paruh(); kaca()
