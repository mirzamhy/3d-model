"""Rangka beruang dan empat klip: Diam (napas berat, geram), Jalan (di tempat, telapak menapak tepat lewat IK), Mengaum, Berdiri (bangkit ke dua kaki).

Pose dasar mulut terbuka tubuh.BUKA derajat; tulang Rahang diputar negatif untuk menutup."""
import math

import numpy as np
from mathutils import Matrix, Quaternion, Vector

import bpy
import tubuh
import rangka as alat  # alat umum dari ../kuda_perang/parts/rangka.py

SK = tubuh.SK
P = lambda f, z, x=0.0: alat.P(f * SK, z * SK, x * SK)   # titik ditulis dalam satuan kerja
TENGKUK, ENGSEL, DAGU = tubuh.K(.40, .03), tubuh.K(*tubuh.ES), tubuh.J(.02, -.075)
TULANG = {
    "Akar": (P(0, 0), P(.25, 0), None, False),
    "Pinggul": (P(-.52, .88), P(-.86, .82), "Akar", True),
    "Punggung": (P(-.52, .88), P(-.10, .87), "Pinggul", True),
    "Dada": (P(-.10, .87), P(.34, .86), "Punggung", True),
    "Leher_1": (P(.34, .85), P(.47, .855), "Dada", True),
    "Leher_2": (P(.47, .855), P(*TENGKUK), "Leher_1", True),
    "Kepala": (P(*TENGKUK), P(*tubuh.K(.02, -.01)), "Leher_2", True),
    "Rahang": (P(*ENGSEL), P(*DAGU), "Kepala", True),
    "Ekor": (P(-.880, .800), P(-.942, .69), "Pinggul", False),
}
for s, x in (("L", 1), ("R", -1)):
    q = lambda f, z, k: P(f, z, k * x)
    tel, atas = np.array(tubuh.TELINGA), np.array(tubuh.TEL_ATAS)
    TULANG[f"Telinga_{s}"] = (q(*(tel - atas * .05)), q(*(tel + atas * .05)), "Kepala", False)
    d = [q(.26, 1.02, .13), q(.390, .730, .215), q(.295, .470, .232), q(.350, .130, .209), q(.440, .042, .209), q(.520, .025, .209)]
    b = [q(-.625, .790, .165), q(-.525, .470, .242), q(-.655, .135, .213), q(-.470, .042, .212), q(-.400, .025, .212)]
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


def kaki_ik(D, geser, atas, bawah, telapak, jari, bola, pitch, jari_abs, yaw=0.0, roll=0.0):
    """Taruh pangkal jari di `bola` dengan telapak miring `pitch` derajat."""
    G, H = global_(D, geser)
    A, B, C, J = (TULANG[n][0] for n in (atas, bawah, telapak, jari))
    belok = sudut(0, roll, yaw)
    Rt = belok @ rx(pitch)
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
    D[telapak], D[jari] = Gl.T @ Rt, Rt.T @ belok @ rx(jari_abs)


halus = alat.halus
LANGKAH, TAPAK = 1.30, .64          # panjang langkah (m) dan bagian waktu telapak di tanah
DETIK = 1.35
JEDA = .20                          # kaki depan menyusul kaki belakang sisi yang sama
MUNDUR_D, TUMIT_D, AYUN_BELIKAT, TURUN = .14, 75, 40, -.050      # disetel cek_sendi.py ke data grizzly (Shine dkk. 2017)
TEKUK_DALAM, GULING = 24, 11          # telapak depan menghadap ke dalam; sisi luar menyentuh tanah lebih dulu


def tapak(u, angkat, tumit, tuas):
    """Lintasan satu kaki, u 0..1. tuas = jarak tumit ke pangkal jari. Kembali: maju (m), tinggi pangkal jari, miring telapak, miring jari."""
    lebar = LANGKAH * TAPAK
    if u < TAPAK:
        k = u / TAPAK
        lepas = halus(k, .66, 1.0)
        return lebar * (.5 - k), .010 * lepas, tumit * lepas, 0.0  # naik sedikit: bantalan menggelinding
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
    z += .010 * (1 - halus(k, .3, 1)) + max(0, tuas * math.sin(math.radians(-miring)), .15 * math.sin(math.radians(jari)))
    return maju, z, miring, jari


def jalan(t):
    """Jalan berirama empat ketuk: belakang kiri, depan kiri, belakang kanan, depan kanan."""
    s, c = math.sin, math.cos
    D = {"Pinggul": sudut(.8 * s(2 * TAU * t), 3.2 * s(TAU * t + .5), -3.5 * c(TAU * t)),
         "Punggung": sudut(0, -2.4 * s(TAU * t + .4), 3.8 * c(TAU * t)), "Dada": sudut(-.8 * s(2 * TAU * t), -1.8 * s(TAU * t - .3), 3.0 * c(TAU * t - .2)),
         "Rahang": sudut(-19 + 2.5 * s(2 * TAU * t)), "Leher_1": sudut(3 + 1.8 * s(2 * TAU * t + .6), 0, -2.0 * c(TAU * t - .3)), "Leher_2": sudut(1.4 * s(2 * TAU * t + .2), 0, -1.6 * c(TAU * t - .4)),
         "Kepala": sudut(-2.2 * s(2 * TAU * t + .1), 1.2 * s(TAU * t), -1.4 * c(TAU * t - .5)), "Ekor": sudut(0, 5 * s(TAU * t), 0)}
    geser = np.array((.020 * s(TAU * t + .4), 0, TURUN + .013 * c(2 * TAU * t + .8)))
    for sisi, u0 in (("L", 0.0), ("R", .5)):
        u = (t + u0) % 1
        maju, z, miring, jari = tapak(u, .075, 40, .31)
        J = TULANG[f"Belakang_Jari_{sisi}"][0]
        kaki_ik(D, geser, *(f"Belakang_{n}_{sisi}" for n in ("Paha", "Betis", "Telapak", "Jari")), J + (0, -maju - .02, z), miring, jari)
        u = (t + u0 - JEDA) % 1
        maju, z, miring, jari = tapak(u, .095, TUMIT_D, .19)
        D[f"Depan_Belikat_{sisi}"] = sudut(-maju / LANGKAH * AYUN_BELIKAT)
        J, x = TULANG[f"Depan_Jari_{sisi}"][0], 1 if sisi == "L" else -1
        guling = GULING * (1 - halus(u / TAPAK, 0, .18) if u < TAPAK else halus((u - TAPAK) / (1 - TAPAK), .55, .95))
        z += .13 * math.sin(math.radians(guling))
        kaki_ik(D, geser, *(f"Depan_{n}_{sisi}" for n in ("Lengan", "Hasta", "Telapak", "Jari")), J + (0, -maju + MUNDUR_D, z), miring, jari,
                -TEKUK_DALAM * x, guling * x)
    return D, geser


def berdiri(D, geser):
    """Keempat telapak tetap di tempatnya."""
    for sisi in "LR":
        for kaki, a, b in (("Belakang", "Paha", "Betis"), ("Depan", "Lengan", "Hasta")):
            n = [f"{kaki}_{k}_{sisi}" for k in (a, b, "Telapak", "Jari")]
            kaki_ik(D, geser, *n, TULANG[n[3]][0], 0, 0)
    return D, geser


GERAM = -11                        # rahang saat diam: sedikit terbuka, taring kelihatan


def diam(t):
    """4 detik: napas berat, menggeram pelan, kepala menyapu, telinga bergerak."""
    s = math.sin
    w = s(math.pi * t) ** 2
    D = {"Dada": sudut(.8 * s(TAU * t)), "Leher_1": sudut(1.6 * w + .8 * s(TAU * t), 0, 3 * s(TAU * t) * w), "Leher_2": sudut(1.5 * w, 0, 3 * s(TAU * t) * w),
         "Kepala": sudut(-2 * w, 0, 4 * s(TAU * t) * w), "Rahang": sudut(GERAM + 3.5 * s(TAU * t) * w + .7 * s(9 * TAU * t) * w),
         "Telinga_L": sudut(0, 0, 12 * s(2 * TAU * t) * w), "Telinga_R": sudut(8 * s(3 * TAU * t) * w)}
    return berdiri(D, np.array((0, 0, -.006 * (1 - math.cos(TAU * t)))))


def mengaum(t):
    """3,6 detik: badan mundur mengambil napas, lalu kepala mendorong maju, rahang terbuka penuh dan bergetar, lalu kembali."""
    s = math.sin
    ambil = halus(t, 0, .18) * (1 - halus(t, .20, .34))
    aum = halus(t, .20, .34) * (1 - halus(t, .70, .96))
    getar = aum * s(TAU * 17 * t)
    ayun = aum * s(TAU * 2 * (t - .2))
    D = {"Pinggul": sudut(-.5 * aum), "Dada": sudut(1.5 * ambil - 1.2 * aum), "Leher_1": sudut(5 * ambil - 7 * aum, 0, 5 * ayun), "Leher_2": sudut(4 * ambil - 7 * aum, 0, 4 * ayun),
         "Kepala": sudut(6 * ambil - 9 * aum + .8 * getar, 3 * ayun, 4 * ayun), "Rahang": sudut(GERAM - 8 * ambil + (6 - GERAM) * aum + 1.0 * getar),
         "Telinga_L": sudut(-26 * aum), "Telinga_R": sudut(-26 * aum)}
    return berdiri(D, np.array((0, .040 * ambil - .022 * aum, -.030 * ambil - .016 * aum)))


def campur(A, B, w):
    """Slerp dua putaran 3x3."""
    a, b = Matrix(A.tolist()).to_quaternion(), Matrix(B.tolist()).to_quaternion()
    return np.array(a.slerp(b, w).to_matrix())


def bangkit(t):
    """6,4 detik: merunduk, bangkit ke dua kaki, berdiri tegak sambil mengaum dan menggoyang badan, lalu jatuh ke empat kaki."""
    s = math.sin
    ancang = halus(t, 0, .09) * (1 - halus(t, .10, .22))
    naik = halus(t, .10, .34) * (1 - halus(t, .74, .87))
    aum = halus(t, .33, .42) * (1 - halus(t, .64, .74))
    hentak = halus(t, .84, .89) * (1 - halus(t, .89, 1.0))      # badan amblas sesudah kaki depan mendarat
    getar = aum * s(TAU * 30 * t)
    ayun = naik * s(TAU * 2.5 * (t - .34)) * halus(t, .34, .44)
    D = {"Pinggul": sudut(3 * ancang - 52 * naik + 1.5 * hentak, 2.2 * ayun), "Punggung": sudut(-15 * naik, 1.5 * ayun), "Dada": sudut(3 * ancang - 13 * naik - 4 * aum, 0, 5 * ayun),
         "Leher_1": sudut(6 * ancang + 24 * naik - 7 * aum + 4 * hentak, 0, 3 * ayun), "Leher_2": sudut(4 * ancang + 22 * naik - 8 * aum + 3 * hentak, 0, 4 * ayun),
         "Kepala": sudut(-4 * ancang + 26 * naik - 10 * aum + .8 * getar, 3 * ayun, 4 * ayun), "Rahang": sudut(GERAM + (7 - GERAM) * aum - 6 * ancang + 1.0 * getar),
         "Telinga_L": sudut(-26 * aum), "Telinga_R": sudut(-26 * aum), "Ekor": sudut(-20 * naik)}
    geser = SK * np.array((.012 * ayun, .050 * ancang + .150 * halus(naik, 0, .45), -.045 * ancang - .035 * naik - .030 * hentak))
    for sisi in "LR":
        n = [f"Belakang_{k}_{sisi}" for k in ("Paha", "Betis", "Telapak", "Jari")]
        kaki_ik(D, geser, *n, TULANG[n[3]][0], 0, 0)
    # kaki depan: menapak lewat IK selagi terjangkau, lalu menggantung dengan cakar ke depan
    w = halus(naik, .02, .42)
    for sisi, x in (("L", 1), ("R", -1)):
        n = [f"Depan_{k}_{sisi}" for k in ("Lengan", "Hasta", "Telapak", "Jari")]
        catatan = KURANG[0]
        D[f"Depan_Belikat_{sisi}"] = sudut((16 - (12 if x < 0 else 4) * aum) * w)     # belikat ikut, bukan bahu saja
        kaki_ik(D, geser, *n, TULANG[n[3]][0], 0, 0)
        if w > 0:
            KURANG[0] = catatan
            kibas = aum * s(TAU * 2.5 * (t - .34) + (0 if x > 0 else 1.9))
            tinggi = aum * (14 if x < 0 else 0)               # satu cakar lebih tinggi, siap menyambar
            gaya = (sudut(30 - 8 * aum - tinggi + 10 * kibas, -x * (5 + 8 * aum)), sudut(-26 - 14 * aum + 8 * kibas), sudut(62 - 8 * aum + 6 * kibas), sudut(26 + 6 * aum))
            for nama, g in zip(n, gaya):
                D[nama] = campur(D[nama], g, w)
    return D, geser


KLIP = {"Diam": (diam, 4.0), "Jalan": (jalan, DETIK), "Mengaum": (mengaum, 3.6), "Berdiri": (bangkit, 6.4)}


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
        n, langkah = int(round(detik * FPS)), {"Jalan": 1, "Mengaum": 1, "Berdiri": 1}.get(nama, 2)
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
