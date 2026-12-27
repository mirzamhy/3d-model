"""Rangka tulang, bobot kulit, dan dua klip gerak: Diam dan Hentak."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.kdtree import KDTree

P = lambda f, z, x=0.0: np.array((x, -f, z))


def K(s, v, x=0.0):  # sama dengan tubuh.K
    c = math.radians(27)
    return P(.905 + math.sin(c) * s + math.cos(c) * v, 2.005 - math.cos(c) * s + math.sin(c) * v, x)


# nama: (pangkal, ujung, induk, ikut bobot)
TULANG = {
    "Akar": (P(0, 0), P(.25, 0), None, False),
    "Pinggul": (P(-.45, 1.33), P(-.93, 1.38), "Akar", True),
    "Punggung": (P(-.45, 1.33), P(.02, 1.27), "Pinggul", True),
    "Dada": (P(.02, 1.27), P(.40, 1.25), "Punggung", True),
    "Leher_1": (P(.40, 1.36), P(.55, 1.60), "Dada", True),
    "Leher_2": (P(.55, 1.60), P(.70, 1.77), "Leher_1", True),
    "Leher_3": (P(.70, 1.77), P(.855, 1.90), "Leher_2", True),
    "Kepala": (P(.855, 1.90), K(.62, -.06), "Leher_3", True),
}
_ekor = [P(-.985, 1.455), P(-1.10, 1.43), P(-1.185, 1.20), P(-1.205, .95), P(-1.185, .66), P(-1.125, .26)]
for i in range(5):
    TULANG[f"Ekor_{i + 1}"] = (_ekor[i], _ekor[i + 1], "Pinggul" if i == 0 else f"Ekor_{i}", False)
for s, x in (("L", 1), ("R", -1)):
    q = lambda f, z, k: P(f, z, k * x)
    TULANG[f"Telinga_{s}"] = (P(*(.862, 2.02), .062 * x), P(.846, 2.18, .080 * x), "Kepala", False)
    d = [q(.40, 1.30, .13), q(.38, .93, .160), q(.392, .47, .139), q(.377, .18, .137), q(.404, .095, .137), q(.455, .012, .137)]
    b = [q(-.70, 1.30, .14), q(-.690, .98, .176), q(-.990, .555, .141), q(-.979, .185, .138), q(-.947, .098, .138), q(-.895, .012, .138)]
    for kaki, titik, induk, nama in (("Depan", d, "Dada", ("Bahu", "Lengan", "Kanon", "Pergelangan", "Kuku")),
                                     ("Belakang", b, "Pinggul", ("Paha", "Betis", "Kanon", "Pergelangan", "Kuku"))):
        for i, n in enumerate(nama):
            TULANG[f"{kaki}_{n}_{s}"] = (titik[i], titik[i + 1], induk, n != "Kuku")
            induk = f"{kaki}_{n}_{s}"


def buat():
    a = bpy.data.armatures.new("Rangka_Kuda")
    o = bpy.data.objects.new("Rangka_Kuda", a)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (p, u, induk, bobot) in TULANG.items():
        e = a.edit_bones.new(n)
        e.head, e.tail = p.tolist(), u.tolist()
        e.use_deform = bobot
        if induk:
            e.parent = a.edit_bones[induk]
    bpy.ops.object.mode_set(mode="OBJECT")
    return o


def bobot_panas(rangka, V, F):
    """Bobot badan dari difusi panas Blender. Kembali: matriks (titik, tulang)."""
    me = bpy.data.meshes.new("_bobot")
    me.from_pydata(V.tolist(), [], [tuple(f[:3]) if len(f) == 4 and f[2] == f[3] else tuple(f) for f in F.tolist()])
    o = bpy.data.objects.new("_bobot", me)
    bpy.context.scene.collection.objects.link(o)
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    rangka.select_set(True)
    bpy.context.view_layer.objects.active = rangka
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    urut = list(TULANG)
    W = np.zeros((len(V), len(urut)), np.float32)
    ke = {g.index: urut.index(g.name) for g in o.vertex_groups}
    for v in me.vertices:
        for g in v.groups:
            W[v.index, ke[g.group]] = g.weight
    bpy.data.objects.remove(o)
    bpy.data.meshes.remove(me)
    for b in rangka.data.bones:  # tulang tanpa difusi (telinga, ekor, kuku) tetap menggerakkan mesh
        b.use_deform = b.name != "Akar"
    kosong = int((W.sum(1) < 1e-4).sum())
    print(f"bobot panas: {len(V)} titik, {kosong} tanpa bobot")
    if kosong > len(V) * .02:
        raise SystemExit("bobot panas gagal")
    return rapi(W, V)


def rapi(W, V=None):
    """Paling banyak empat tulang per titik, jumlah 1."""
    if V is not None and (W.sum(1) < 1e-4).any():
        isi = np.flatnonzero(W.sum(1) >= 1e-4)
        t = pohon(V[isi])
        for i in np.flatnonzero(W.sum(1) < 1e-4):
            W[i] = W[isi[t.find(V[i])[1]]]
    batas = np.sort(W, 1)[:, -4][:, None]
    W = np.where(W >= np.maximum(batas, .004), W, 0)
    return W / W.sum(1, keepdims=True)


def pohon(V):
    t = KDTree(len(V))
    for i, v in enumerate(V.tolist()):
        t.insert(v, i)
    t.balance()
    return t


def kaku(n, nama):
    W = np.zeros((n, len(TULANG)), np.float32)
    W[:, list(TULANG).index(nama)] = 1
    return W


def ikat(o, rangka, W):
    """Pasang bobot W (titik, tulang) pada mesh."""
    urut = list(TULANG)
    for j in np.flatnonzero(W.max(0) > 0):
        g = o.vertex_groups.new(name=urut[j])
        w = np.round(W[:, j], 3)
        for x in np.unique(w[w > 0]).tolist():
            g.add(np.flatnonzero(w == np.float32(x)).tolist(), x, "REPLACE")
    o.parent = rangka
    m = o.modifiers.new("Rangka", "ARMATURE")
    m.object = rangka


# ------------------------------------------------------------------ gerak
def putar(pb, x=0.0, y=0.0, z=0.0):
    """Putaran derajat pada sumbu dunia (x: + berarti ujung bawah ke belakang)."""
    R = pb.bone.matrix_local.to_3x3()
    q = Matrix.Rotation(math.radians(z), 3, "Z") @ Matrix.Rotation(math.radians(y), 3, "Y") @ Matrix.Rotation(math.radians(x), 3, "X")
    return (R.inverted() @ q @ R).to_quaternion()


FPS = 30
TAU = 2 * math.pi


def halus(t, a, b):
    k = min(1, max(0, (t - a) / (b - a)))
    return k * k * (3 - 2 * k)


def diam(t):
    """4 detik, berulang mulus: napas, ekor mengayun, telinga bergerak. t: 0..1"""
    s = math.sin
    p = {"Leher_1": (.9 * s(TAU * t), 0, 0), "Leher_3": (.8 * s(TAU * t - .6), 0, 1.2 * s(TAU * t)), "Kepala": (1.6 * s(TAU * t - 1.0) + 1.6 * s(1.0), 0, 0),
         "Telinga_L": (9 * s(TAU * 2 * t) * s(math.pi * t) ** 2, 0, 14 * s(TAU * t) * s(math.pi * t) ** 2),
         "Telinga_R": (-7 * s(TAU * 3 * t) * s(math.pi * t) ** 2, 0, 0)}
    for i in range(5):
        a = (2.0, 3.0, 4.0, 5.0, 5.5)[i]
        p[f"Ekor_{i + 1}"] = (.35 * a * (s(TAU * 2 * t - i * .5) + s(i * .5)), a * (s(TAU * t - i * .55) + s(i * .55)), 0)
    return p


def hentak(t):
    """3 detik: leher melengkung, kaki depan kiri diangkat, ditahan, lalu dihentakkan. t: 0..1"""
    n = halus(t, .06, .30) * (1 - halus(t, .60, .72))
    g = math.sin(TAU * 2 * t) * math.sin(math.pi * t) ** 2
    l = halus(t, .02, .30) * (1 - halus(t, .70, .98))
    p = {"Depan_Bahu_L": (-10 * n, 0, 0), "Depan_Lengan_L": (-42 * n, 0, 0), "Depan_Kanon_L": (88 * n, 0, 0), "Depan_Pergelangan_L": (38 * n, 0, 0),
         "Depan_Kuku_L": (12 * n, 0, 0), "Leher_1": (-3 * l, 0, 0), "Leher_2": (3 * l, 0, 0), "Leher_3": (5 * l, 0, 0), "Kepala": (8 * l + 2 * g, 0, 0),
         "Telinga_L": (10 * l, 0, 0), "Telinga_R": (10 * l, 0, 0)}
    for i in range(5):
        p[f"Ekor_{i + 1}"] = (0, 6 * g * (.5 + .2 * i), 0)
    return p


KLIP = {"Diam": (diam, 4.0), "Hentak": (hentak, 3.0)}


def pose(rangka, p):
    for pb in rangka.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = putar(pb, *p[pb.name]) if pb.name in p else Quaternion()


def klip(rangka):
    sc = bpy.context.scene
    sc.render.fps = FPS
    ad = rangka.animation_data_create()
    for nama, (fungsi, detik) in KLIP.items():
        n = int(detik * FPS)
        ad.action = None
        ad.action = bpy.data.actions.new(nama)
        dulu = {}
        for f in range(0, n + 1, 3):
            pose(rangka, fungsi(f / n))
            for pb in rangka.pose.bones:
                if pb.name in fungsi(.37):
                    q = pb.rotation_quaternion
                    if pb.name in dulu and dulu[pb.name].dot(q) < 0:
                        q.negate()
                        pb.rotation_quaternion = q
                    dulu[pb.name] = q.copy()
                    pb.keyframe_insert("rotation_quaternion", frame=f)
        a = ad.action
        tr = ad.nla_tracks.new()
        tr.name = nama
        st = tr.strips.new(nama, 0, a)
        st.name = nama
        tr.mute = True
        ad.action = None
    pose(rangka, {})
