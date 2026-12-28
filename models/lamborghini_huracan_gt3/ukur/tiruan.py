"""Modul Blender tiruan secukupnya: hitungan bodi dan semua bagian bisa diuji dan digambar lewat Python biasa, tanpa Blender."""
import sys, os, types, numpy as np
from unittest.mock import MagicMock
class Vector:
    __slots__ = ('v',)
    def __init__(s, v=(0, 0, 0)): s.v = np.array([float(c) for c in v])
    x = property(lambda s: s.v[0]); y = property(lambda s: s.v[1]); z = property(lambda s: s.v[2])
    def __iter__(s): return iter(s.v.tolist())
    def __len__(s): return len(s.v)
    def __getitem__(s, i): return s.v[i]
    def __add__(s, o): return Vector(s.v+np.array(list(o)))
    def __sub__(s, o): return Vector(s.v-np.array(list(o)))
    def __mul__(s, k): return Vector(s.v*k)
    __rmul__ = __mul__
    def __truediv__(s, k): return Vector(s.v/k)
    def __neg__(s): return Vector(-s.v)
    length = property(lambda s: float(np.linalg.norm(s.v)))
    def normalized(s): return Vector(s.v/max(s.length, 1e-12))
    def dot(s, o): return float(s.v@np.array(list(o)))
    def cross(s, o): return Vector(np.cross(s.v, np.array(list(o))))
    def copy(s): return Vector(s.v)
class Muka:
    __slots__ = ('verts', 'material_index', 'loops')
    def __init__(s, V): s.verts = V; s.material_index = 0; s.loops = []
    normal = property(lambda s: Vector(sum(np.cross(s.verts[i].co.v-s.verts[0].co.v, s.verts[i+1].co.v-s.verts[0].co.v) for i in range(1, len(s.verts)-1))).normalized())
    def calc_center_median(s): return Vector(sum(v.co.v for v in s.verts)/len(s.verts))
    def calc_area(s): return float(np.linalg.norm(sum(np.cross(s.verts[i].co.v-s.verts[0].co.v, s.verts[i+1].co.v-s.verts[0].co.v) for i in range(1, len(s.verts)-1))))/2
    def normal_update(s): pass
    def normal_flip(s): s.verts = s.verts[::-1]
class Titik:
    __slots__ = ('co', 'link_faces')
    def __init__(s, c): s.co = Vector(c); s.link_faces = [1]
class Daftar(list):
    def __init__(s, f): s.f = f; s.layers = MagicMock()
    def new(s, a): x = s.f(a); s.append(x); return x
    def ensure_lookup_table(s): pass
def _muka(V):
    V = list(V)
    if len(set(map(id, V))) < len(V): raise ValueError('titik ganda')
    return Muka(V)
class BM:
    def __init__(s): s.verts = Daftar(Titik); s.faces = Daftar(_muka); s.loops = MagicMock()
    def normal_update(s): pass
    def free(s): pass
def _dt(A, E, F, *k):
    from scipy.spatial import Delaunay
    P = np.array([list(a) for a in A]); T = Delaunay(P+np.random.default_rng(0).normal(0, 1e-7, P.shape)).simplices; a = P[T]; w = (a[:, 1, 0]-a[:, 0, 0])*(a[:, 2, 1]-a[:, 0, 1])-(a[:, 1, 1]-a[:, 0, 1])*(a[:, 2, 0]-a[:, 0, 0]); T = np.where((w > 0)[:, None], T, T[:, ::-1]); return [Vector(p) for p in P], [], [list(t) for t in T], [[i] for i in range(len(P))], [], []
def pasang():
    for n in ('bpy', 'bmesh', 'mathutils', 'mathutils.geometry'): sys.modules[n] = MagicMock()
    sys.modules['mathutils'].Vector = Vector; sys.modules['mathutils.geometry'].delaunay_2d_cdt = _dt; b = sys.modules['bmesh']; b.new = BM
    def balik(bm, faces): [f.normal_flip() for f in faces]
    b.ops.reverse_faces = balik; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.dirname(H)]
