"""Rangka beruang dan dua klip: Diam (napas, telinga) dan Jalan (di tempat, telapak menapak tepat lewat IK)."""
import math

import numpy as np
from mathutils import Matrix, Quaternion, Vector

import bpy
import rangka as alat  # alat umum dari ../kuda_perang/parts/rangka.py

P = alat.P
TULANG = {
    "Akar": (P(0, 0), P(.25, 0), None, False),
    "Pinggul": (P(-.42, .84), P(-.72, .80), "Akar", True),
    "Punggung": (P(-.42, .84), P(-.06, .85), "Pinggul", True),
    "Dada": (P(-.06, .85), P(.34, .86), "Punggung", True),
    "Leher_1": (P(.36, .86), P(.53, .86), "Dada", True),
    "Leher_2": (P(.53, .86), P(.67, .86), "Leher_1", True),
    "Kepala": (P(.67, .86), P(.975, .745), "Leher_2", True),
    "Ekor": (P(-.735, .795), P(-.80, .69), "Pinggul", False),
}
for s, x in (("L", 1), ("R", -1)):
    q = lambda f, z, k: P(f, z, k * x)
    TULANG[f"Telinga_{s}"] = (q(.675, .90, .100), q(.665, 1.00, .125), "Kepala", False)
    d = [q(.26, 1.00, .10), q(.385, .715, .165), q(.300, .470, .184), q(.348, .125, .164), q(.418, .034, .166), q(.480, .020, .166)]
    b = [q(-.520, .770, .125), q(-.425, .470, .190), q(-.560, .125, .167), q(-.375, .034, .168), q(-.315, .020, .168)]
    for kaki, titik, induk, nama in (("Depan", d, "Dada", ("Belikat", "Lengan", "Hasta", "Telapak", "Jari")),
                                     ("Belakang", b, "Pinggul", ("Paha", "Betis", "Telapak", "Jari"))):
        for i, n in enumerate(nama):
            TULANG[f"{kaki}_{n}_{s}"] = (titik[i], titik[i + 1], induk, True)
            induk = f"{kaki}_{n}_{s}"
alat.TULANG = TULANG
INDUK = {n: t[2] for n, t in TULANG.items()}
FPS, TAU = 30, 2 * math.pi


def buat():
    o = alat.buat()
    o.name = o.data.name = "Rangka_Beruang"
    return o


def ikat(o, R, W):
    """Pasang bobot; titik dikelompokkan per nilai supaya ratusan ribu titik tetap cepat."""
    urut = list(TULANG)
    for j in np.flatnonzero(W.max(0) > 0):
        g = o.vertex_groups.new(name=urut[j])
        w = np.round(W[:, j] * 200).astype(int)
        u = np.argsort(w, kind="stable")
        ws = w[u]
        batas = np.flatnonzero(np.diff(ws)) + 1
        for k in np.split(u, batas):
            if w[k[0]] > 0:
                g.add(k.tolist(), w[k[0]] / 200, "REPLACE")
    o.parent = R
    m = o.modifiers.new("Rangka", "ARMATURE")
    m.object = R


# ------------------------------------------------------------------ gerak
def rx(d):
    return np.array(Matrix.Rotation(math.radians(d), 3, "X"))


def sudut(x=0.0, y=0.0, z=0.0):
    """Putaran dunia: x + menurunkan ujung yang ada di depan sendi (tumit terangkat, hidung turun), y miring, z menoleh."""
    return np.array(Matrix.Rotation(math.radians(z), 3, "Z") @ Matrix.Rotation(math.radians(y), 3, "Y") @ Matrix.Rotation(math.radians(x), 3, "X"))


def putar_ke(a, b):
    """Putaran terpendek dari arah a ke arah b."""
    return np.array(Vector(a).rotation_difference(Vector(b)).to_matrix())


def global_(D, geser):
    """Putaran dan letak pangkal tiap tulang di dunia dari putaran relatif D."""
    G, H = {}, {}
    for n, (p, _, induk, _) in TULANG.items():
        if induk is None:
            G[n], H[n] = np.eye(3), np.array(p)
            continue
        G[n] = G[induk] @ D.get(n, np.eye(3))
        H[n] = H[induk] + G[induk] @ (p - TULANG[induk][0]) + (geser if n == "Pinggul" else 0)
    return G, H


KURANG = [0.0]  # catatan: kekurangan jangkauan kaki terbesar (m)


def kaki_ik(D, geser, atas, bawah, telapak, jari, bola, pitch, jari_abs):
    """Taruh pangkal jari di `bola` dengan telapak miring `pitch` derajat."""
    G, H = global_(D, geser)
    A, B, C, J = (TULANG[n][0] for n in (atas, bawah, telapak, jari))
    Rt = rx(pitch)
    target = bola + Rt @ (C - J)
    g0, h = G[INDUK[atas]], H[atas]
    a, b = np.linalg.norm(B - A), np.linalg.norm(C - B)
    v = target - h
    r = np.linalg.norm(v)
    batas = (a + b) * .998
    KURANG[0] = max(KURANG[0], r - batas)
    r = min(r, batas)
    sikut = lambda L: math.acos(max(-1, min(1, (a * a + b * b - L * L) / (2 * a * b))))
    beda = math.degrees(sikut(r) - sikut(np.linalg.norm(C - A)))
    # arah tekuk: lutut ke depan, siku ke belakang
    tanda = 1 if np.cross(B - A, C - B)[0] > 0 else -1
    lipat = rx(-beda * tanda)
    ujung = (B - A) + lipat @ (C - B)
    ayun = putar_ke(g0 @ ujung, v)
    Gu = ayun @ g0
    Gl = Gu @ lipat
    D[atas], D[bawah] = g0.T @ Gu, Gu.T @ Gl
    D[telapak], D[jari] = Gl.T @ Rt, Rt.T @ rx(jari_abs)


halus = alat.halus
LANGKAH, TAPAK = .84, .62          # panjang langkah (m) dan bagian waktu telapak di tanah
DETIK = 1.2


def tapak(u, angkat, tumit, tuas):
    """Lintasan satu kaki, u 0..1. tuas = jarak tumit ke pangkal jari. Kembali: maju (m), tinggi pangkal jari, miring telapak, miring jari."""
    lebar = LANGKAH * TAPAK
    if u < TAPAK:
        k = u / TAPAK
        lepas = halus(k, .66, 1.0)
        return lebar * (.5 - k), .008 * lepas, tumit * lepas, 0.0  # naik sedikit: bantalan menggelinding
    k = (u - TAPAK) / (1 - TAPAK)
    h = k * k * (3 - 2 * k)
    # kecepatan awal dan akhir disamakan dengan gerak tanah supaya tidak tersentak
    m = -lebar / TAPAK * (1 - TAPAK)
    k2, k3 = k * k, k * k * k
    maju = (2 * k3 - 3 * k2 + 1) * -lebar / 2 + (k3 - 2 * k2 + k) * m + (3 * k2 - 2 * k3) * lebar / 2 + (k3 - k2) * m
    z = angkat * math.sin(math.pi * k) ** 1.3
    miring = tumit * (1 - halus(k, .05, .62)) - 13 * math.sin(math.pi * halus(k, .45, 1.0))
    jari = tumit * .75 * math.sin(math.pi * halus(k, 0, .62)) - 13 * math.sin(math.pi * halus(k, .45, 1.0))
    # tumit yang turun dan cakar yang menunduk tidak boleh masuk tanah
    z += .008 * (1 - halus(k, .3, 1)) + max(0, tuas * math.sin(math.radians(-miring)), .11 * math.sin(math.radians(jari)))
    return maju, z, miring, jari


def jalan(t):
    """Jalan berirama empat ketuk: belakang kiri, depan kiri, belakang kanan, depan kanan."""
    s, c = math.sin, math.cos
    D = {"Pinggul": sudut(.8 * s(2 * TAU * t), 2.6 * s(TAU * t + .5), -3.5 * c(TAU * t)),
         "Punggung": sudut(0, -2.0 * s(TAU * t + .4), 3.8 * c(TAU * t)), "Dada": sudut(-.8 * s(2 * TAU * t), -1.8 * s(TAU * t - .3), 3.0 * c(TAU * t - .2)),
         "Leher_1": sudut(-2 + 1.6 * s(2 * TAU * t + .6), 0, -2.0 * c(TAU * t - .3)), "Leher_2": sudut(1.4 * s(2 * TAU * t + .2), 0, -1.6 * c(TAU * t - .4)),
         "Kepala": sudut(-2.2 * s(2 * TAU * t + .1), 1.2 * s(TAU * t), -1.4 * c(TAU * t - .5)), "Ekor": sudut(0, 5 * s(TAU * t), 0)}
    geser = np.array((.012 * s(TAU * t + .4), 0, -.020 + .010 * c(2 * TAU * t + .8)))
    for sisi, u0 in (("L", 0.0), ("R", .5)):
        u = (t + u0) % 1
        maju, z, miring, jari = tapak(u, .060, 42, .24)
        J = TULANG[f"Belakang_Jari_{sisi}"][0]
        kaki_ik(D, geser, *(f"Belakang_{n}_{sisi}" for n in ("Paha", "Betis", "Telapak", "Jari")), J + (0, -maju - .02, z), miring, jari)
        u = (t + u0 - .20) % 1
        maju, z, miring, jari = tapak(u, .075, 34, .13)
        D[f"Depan_Belikat_{sisi}"] = sudut(-maju / LANGKAH * 26)
        J = TULANG[f"Depan_Jari_{sisi}"][0]
        kaki_ik(D, geser, *(f"Depan_{n}_{sisi}" for n in ("Lengan", "Hasta", "Telapak", "Jari")), J + (0, -maju + .02, z), miring, jari)
    return D, geser


def diam(t):
    """4 detik: napas, kepala mengendus pelan, telinga bergerak; telapak tetap di tempat."""
    s = math.sin
    w = s(math.pi * t) ** 2
    D = {"Dada": sudut(.5 * s(TAU * t)), "Leher_1": sudut(-1.6 * w + .6 * s(TAU * t), 0, 3 * s(TAU * t) * w), "Leher_2": sudut(-2 * w, 0, 3 * s(TAU * t) * w),
         "Kepala": sudut(3 * w + 1.4 * s(3 * TAU * t) * w, 0, 4 * s(TAU * t) * w), "Telinga_L": sudut(0, 0, 14 * s(2 * TAU * t) * w), "Telinga_R": sudut(9 * s(3 * TAU * t) * w)}
    geser = np.array((0, 0, -.004 * (1 - math.cos(TAU * t))))
    for sisi in "LR":
        for kaki, a, b in (("Belakang", "Paha", "Betis"), ("Depan", "Lengan", "Hasta")):
            n = [f"{kaki}_{k}_{sisi}" for k in (a, b, "Telapak", "Jari")]
            kaki_ik(D, geser, *n, TULANG[n[3]][0], 0, 0)
    return D, geser


KLIP = {"Diam": (diam, 4.0), "Jalan": (jalan, DETIK)}


def pose(R, isi):
    D, geser = isi if isi else ({}, np.zeros(3))
    for pb in R.pose.bones:
        pb.rotation_mode = "QUATERNION"
        r = pb.bone.matrix_local.to_3x3()
        pb.rotation_quaternion = (r.inverted() @ Matrix(D[pb.name].tolist()) @ r).to_quaternion() if pb.name in D else Quaternion()
        pb.location = r.inverted() @ Vector(geser.tolist()) if pb.name == "Pinggul" else (0, 0, 0)


def klip(R):
    sc = bpy.context.scene
    sc.render.fps = FPS
    ad = R.animation_data_create()
    for nama, (fungsi, detik) in KLIP.items():
        n, langkah = int(round(detik * FPS)), 1 if nama == "Jalan" else 4
        ad.action = None
        ad.action = bpy.data.actions.new(nama)
        dulu = {}
        for f in range(0, n + 1, langkah):
            isi = fungsi(f / n)
            pose(R, isi)
            for pb in R.pose.bones:
                if pb.name in isi[0]:
                    q = pb.rotation_quaternion.copy()
                    if pb.name in dulu and dulu[pb.name].dot(q) < 0:
                        q.negate()
                        pb.rotation_quaternion = q
                    dulu[pb.name] = q
                    pb.keyframe_insert("rotation_quaternion", frame=f)
                if pb.name == "Pinggul":
                    pb.keyframe_insert("location", frame=f)
        a = ad.action
        tr = ad.nla_tracks.new()
        tr.name = nama
        st = tr.strips.new(nama, 0, a)
        st.name = nama
        tr.mute = True
        ad.action = None
    print(f"klip: kaki kurang jangkauan paling besar {KURANG[0] * 1000:.1f} mm")
    pose(R, None)
