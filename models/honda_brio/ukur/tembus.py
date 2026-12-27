"""Cari titik kabin yang keluar dari kulit luar: dari tiap titik tarik sinar ke samping dan ke atas; kalau tidak mengenai kulit, titik itu di luar.
blender -b brio.blend --python ukur/tembus.py"""
import bpy, re
from collections import defaultdict
from mathutils import Vector
from mathutils.bvhtree import BVHTree
LUAR = r'(Bodi_Samping|Pintu_(Depan|Belakang)_Kulit|Atap|Spoiler|Pintu_Bagasi|Bumper|Kaca_|Spatbor|Kap_Mesin|Bingkai_(Jendela|Pintu|Seperempat)|Pilar_B_(Depan|Belakang)|Karet_Kaca|Segitiga_(Depan|Spion(_[LR])?$)|Lampu_(Depan|Belakang)_(Lensa|Dinding|Rumah)|Lis_Sabuk|Pembatas|Kisi_Kaca|Pelindung_Belakang|Gril|Ceruk|Pelapis|Tutup_B)'
KABIN = r'(Pilar_[AC]|Pilar_B_(Atas|Bawah)|Plafon|Trim_|Rak_|Bagasi_Dalam|Bukaan_Bagasi|Karet_Bagasi|Lantai_Bagasi|Karpet|Isi_|Jok_Belakang|Sabuk|Dasbor|Panel_|Bingkai_Dalam|Pintu_(Depan|Belakang)_(?!Kulit)|Segitiga_Spion_K|Ambang_|Pegangan|Pelindung_(Matahari|Batang)|Speaker|Saklar_Pintu|Rumah_Roda|Lampu_Belakang_Rumah|Penopang)'
V, F = [], []; M = [o for o in bpy.data.objects if o.type == 'MESH']
for o in M:
    if re.match(LUAR, o.name): k = len(V); V += [o.matrix_world@v.co for v in o.data.vertices]; F += [[i+k for i in p.vertices] for p in o.data.polygons]
T = BVHTree.FromPolygons(V, F); H = 1.2025
for o in sorted(M, key=lambda o: o.name):
    if not re.match(KABIN, o.name): continue
    b = []; P = [o.matrix_world@v.co for v in o.data.vertices]
    for p in P[::max(1, len(P)//3000)]:
        sx = 1 if p.x > 0 else -1; a = T.ray_cast(p, Vector((sx, .013, .017)))[0]; c = T.ray_cast(p, Vector((.011, .013, 1)))[0]
        if abs(p.x) > .30 and p.z > .30 and a is None or p.z > 1.0 and c is None: d = T.find_nearest(p)[3]; b.append((d, p))
    b = [q for q in b if q[0] > .0008]
    if b: w = max(b, key=lambda q: q[0]); xs = [q[1] for q in b]; print('KELUAR %-28s %4d titik, terjauh %.1f mm di x %.3f s %.3f z %.3f | s %.2f..%.2f z %.2f..%.2f' % (o.name, len(b), w[0]*1e3, w[1].x, H-w[1].y, w[1].z, H-max(p.y for p in xs), H-min(p.y for p in xs), min(p.z for p in xs), max(p.z for p in xs)))
