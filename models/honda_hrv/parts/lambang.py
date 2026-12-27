"""Emblem H, RS, e:HEV, HR-V. Kontur dijiplak dari F6 (gril), lalu diskalakan ke lebar terukur."""
import bmesh
from .bentuk import *
from .alat import _luas, _geser, bulat
from .bantu import teks3d, cor
from .common import new_obj
from .dasar import rapat
_cc = lambda P: (lambda Q: Q if _luas(Q) > 0 else Q[::-1])([tuple(p) for p in P])
_C = '1240,995 1275,996 1300,1000 1315,1007 1325,1018 1329,1030 1329,1050 1326,1075 1321,1097 1313,1111 1300,1120 1280,1124 1240,1126'
_D = '1240,1003 1275,1003 1297,1006.5 1310,1013 1317,1025 1318,1045 1315,1075 1309,1098 1301,1110 1286,1117 1265,1119 1240,1119.5'
_B = '1240,1010 1290,1010 1303,1017 1309,1030 1309,1050 1305,1080 1299,1098 1290,1108 1275,1113 1240,1113.5'
_H = '1240,1074 1252,1072.5 1261,1066 1266,1054 1273,1030 1280.5,1002 1297,1003.5 1295,1040 1290,1090 1287,1120 1266,1120 1261,1105 1256,1096 1249,1092 1240,1091.5'
def _pt(nama, X, L, lub, z0, z1, m, r=.0008, h=.006, parent=None):
    bm = bmesh.new(); cor(bm, X, rapat(_cc(L), h), [rapat(_cc(q), h) for q in lub], z0, z1, 0, r); return new_obj(nama, bm, m, sharp_angle=35, parent=parent)
def lambang_h(nama, X, lebar, biru=True, parent=None):
    """Lambang H bercincin krom dengan lis biru (khas e:HEV). X(a,b,n): a ke kanan pembaca, b ke atas; lebar cincin luar dalam meter."""
    kx = lebar/178; ky = kx*1.09; t = lebar*.022
    def f(s): q = [((u-1240)*kx, (1060.5-v)*ky) for u, v in r(s)]; q = q+[(-a, b) for a, b in q[::-1] if a > 1e-6]; return q
    C, D, B, H = (f(s) for s in (_C, _D, _B, _H)); C, D, B = (_cc(licin2(q)) for q in (C, D, B))
    _pt(nama+'_Alas', X, _geser(C, lebar*.012), [], -t*2, t*.2, 'Hitam_Kilap', t*.1, parent=parent)
    if biru: _pt(nama+'_Biru', X, _geser(D, -lebar*.004), [B], 0, t*.45, 'Biru_Emblem', t*.12, parent=parent)
    _pt(nama+'_Cincin', X, C, [D], 0, t*1.25, 'Krom', t*.55, parent=parent); _pt(nama+'_H', X, H, [], 0, t*1.5, 'Krom', t*.60, parent=parent)
def licin2(q, n=72):
    q = np.array(q); q = np.vstack([q, q[:1]]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; t = np.linspace(0, L[-1], n, endpoint=False); p = np.c_[np.interp(t, L, q[:, 0]), np.interp(t, L, q[:, 1])]
    for _ in range(3): p = (np.roll(p, 1, 0)+2*p+np.roll(p, -1, 0))/4
    return [tuple(v) for v in p]
_R = ('1641,1104 1657,1073 1700,1070 1709,1070.3 1713,1074 1713,1078 1710,1084 1704,1087 1693,1088.5 1703,1097.5 1690,1100 1670,1089.5 1660,1102', ['1671.5,1077.8 1691,1076.2 1694.5,1077.5 1693,1080.5 1688,1082 1669,1083.5'])
_S = ('1778,1064.5 1775,1070 1729,1074.2 1726,1076 1728,1077.5 1761,1079 1769,1081.5 1771.5,1086 1767,1093 1759,1097 1715,1099 1709,1094.5 1750,1090.3 1753.5,1087.5 1751,1084.8 1718,1082.8 1709.5,1079.5 1711,1072.5 1720,1068.3', [])
_P = '1633,1106 1636,1100 1653,1070 1708,1066.5 1716,1067.5 1724,1065.5 1784,1060 1778,1088 1770,1096 1757,1100 1690,1103 1665,1106 1640,1108'
def emblem_rs(nama, X, lebar, alas=True, parent=None):
    """Emblem RS merah berbingkai krom di atas pelat hitam; lebar huruf total."""
    k = lebar/137.; f = lambda s: _cc([((x-1709.5)*k, (1084.-(y+(x-1709.5)*.055))*k) for x, y in r(s)]); t = lebar*.012
    if alas: _pt(nama+'_Alas', X, bulat(f(_P), t*1.6, 3), [], -.0040, .0002, 'Hitam_Kilap', .0006, .02, parent); _pt(nama+'_Alas_Tepi', X, bulat(f(_P), t*1.6, 3), [_geser(bulat(f(_P), t*1.6, 3), t*.45)], -.001, .0008, 'Krom_Gelap', .0002, .02, parent)
    for h, (L, lb) in zip('RS', (_R, _S)):
        q = bulat(f(L), t*1.1, 3); g = [bulat(f(b), t*.5, 2) for b in lb]; _pt(f'{nama}_Krom_{h}', X, _geser(q, -t*.45), [_geser(b, t*.35) for b in g], .0, .0022, 'Krom', .0004, .02, parent); _pt(f'{nama}_Merah_{h}', X, _geser(q, t*.40), [_geser(b, -t*.40) for b in g], .0005, .0027, 'Merah_Emblem', .0004, .02, parent)
