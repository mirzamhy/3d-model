"""Urutan perakitan."""
import os
import pickle

import bpy
import numpy as np
import rangka
from bahan import baru


def mesh(nama, V, F, bahan, uv=None, halus=True, koleksi=None):
    """uv: per titik (n, 2) atau per loop."""
    me = bpy.data.meshes.new(nama)
    F = [tuple(dict.fromkeys(f)) for f in np.asarray(F).tolist()]  # segitiga disimpan sebagai segi empat bertitik ganda
    me.from_pydata(np.asarray(V).tolist(), [], F)
    if uv is not None:
        uv = np.asarray(uv, np.float32)
        if len(uv) == len(V) and len(uv) != len(me.loops):
            idx = np.empty(len(me.loops), np.int32)
            me.loops.foreach_get("vertex_index", idx)
            uv = uv[idx]
        me.uv_layers.new(name="UVMap").uv.foreach_set("vector", uv.ravel())
    if halus:
        me.shade_smooth()
    me.materials.append(bahan)
    o = bpy.data.objects.new(nama, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def kulit():
    d, u = np.load("data/kulit.npz"), np.load("data/kulit_uv.npz")
    b = baru("Kulit", peta="kulit_warna.jpg", normal="kulit_normal.jpg", orm="kulit_orm.jpg", kilap=.30)
    return mesh("Kuda_Badan", d["V"], d["F"], b, u["uv"])


def rambut():
    d = np.load("data/rambut.npz")
    b = baru("Rambut", peta="helai.png", kasar=.46, alfa=True, ganda=True, kilap=.45)
    o = mesh("Rambut", d["V"], d["F"], b, d["uv"])
    o.data.normals_split_custom_set_from_vertices(d["N"].tolist())
    return o


def bahan_zirah(n):
    b = {
        "Baja": dict(peta="baja_warna.jpg", orm="baja_orm.jpg", normal="baja_normal.jpg", kuat=.5),
        "Baja_Gelap": dict(warna=(.115, .117, .130), logam=1.0, kasar=.34),
        "Baja_Terang": dict(warna=(.55, .56, .58), logam=1.0, kasar=.24),
        "Kuningan": dict(warna=(.72, .45, .16), logam=1.0, kasar=.27),
        "Kuningan_Pilin": dict(peta="pilinan_warna.jpg", logam=1.0, kasar=.29, normal="pilinan_normal.jpg"),
        "Ukiran": dict(peta="ukiran_warna.jpg", orm="ukiran_orm.jpg", normal="ukiran_normal.jpg"),
        "Samak": dict(peta="samak_warna.jpg", orm="samak_orm.jpg", normal="samak_normal.jpg"),
        "Samak_Gelap": dict(warna=(.022, .013, .010), kasar=.55, normal="samak_normal.jpg"),
        "Kain": dict(peta="kain_warna.jpg", orm="kain_orm.jpg", normal="kain_normal.jpg", ganda=True, kilap=.25),
        "Permata": dict(warna=(.45, .004, .012), kasar=.06, coat=1.0),
        "Gelap": dict(warna=(.004, .004, .005), kasar=.9, kilap=.05),
    }[n]
    return baru(n, **b)


def kelompok(q):
    n, t = q["nama"], q["tulang"]
    if n.startswith("Kain"):
        return "Kain"
    if t == "kendali" or n.startswith(("Tali_Hidung", "Tali_Pipi", "Kekang")):
        return "Kekang"
    if t == "Punggung":
        return "Pelana"
    return "Zirah_" + (t if isinstance(t, str) else "Leher")


def semua(polos=False):
    """Susun semuanya sebagai beberapa mesh yang terikat pada satu rangka."""
    urut = list(rangka.TULANG)
    kolom = lambda awal: [i for i, n in enumerate(urut) if n.startswith(awal)]
    R = rangka.buat()
    d, u = np.load("data/kulit.npz"), np.load("data/kulit_uv.npz")
    V, bag = d["V"], d["bagian"]
    badan = np.load("data/badan.npz")
    nb = len(badan["V"])
    assert (bag[:nb] == 0).all() and (bag[nb:] != 0).all()
    Wb = rangka.bobot_panas(R, badan["V"], badan["F"])
    W = np.zeros((len(V), len(urut)), np.float32)
    W[:nb] = Wb
    sisi = lambda x: "L" if x > 0 else "R"
    for i in range(nb, len(V)):
        x, y, z = V[i]
        n = f"Telinga_{sisi(x)}" if bag[i] == 1 else f"{'Depan' if y < 0 else 'Belakang'}_Kuku_{sisi(x)}"
        W[i, urut.index(n)] = 1
    # kulit di pangkal telinga ikut telinga, kulit di mahkota ikut kuku
    pohon = rangka.pohon(badan["V"])
    rangka.ikat(kulit(), R, rangka.rapi(W))

    def dekat(Q, k):
        """Rata-rata bobot k titik kulit terdekat."""
        out = np.empty((len(Q), len(urut)), np.float32)
        for i, q in enumerate(np.asarray(Q).tolist()):
            out[i] = Wb[[j for _, j, _ in pohon.find_n(q, k)]].mean(0)
        return out

    r = np.load("data/rambut.npz")
    VR, IK = r["V"], r["ikat"]
    W = np.zeros((len(VR), len(urut)), np.float32)
    jenis = np.round(IK[:, 0]).astype(int)
    m = jenis != 1
    W[m] = dekat(VR[m], 6)
    kaki = kolom("Depan") + kolom("Belakang")
    surai = jenis == 0
    dada = urut.index("Dada")
    W[np.ix_(surai, [dada])] += W[np.ix_(surai, kaki)].sum(1, keepdims=True)
    W[np.ix_(surai, kaki)] = 0
    m = jenis == 1
    e = np.clip(IK[m, 1] * 5 - .5, 0, 3.999)
    k = kolom("Ekor")
    baris = np.flatnonzero(m)
    W[baris, np.array(k)[e.astype(int)]] = 1 - e % 1
    W[baris, np.array(k)[e.astype(int) + 1]] = e % 1
    rangka.ikat(rambut(), R, rangka.rapi(W))

    t = np.load("data/tapal.npz")
    o = mesh("Tapal", t["V"], t["F"], baru("Besi_Tapal", (.20, .19, .18), 1.0, .48), halus=False)
    W = np.zeros((len(t["V"]), len(urut)), np.float32)
    for i, (x, y, z) in enumerate(t["V"]):
        W[i, urut.index(f"{'Depan' if y < 0 else 'Belakang'}_Kuku_{sisi(x)}")] = 1
    rangka.ikat(o, R, W)
    if not polos:
        zirah(R, dekat, urut, kaki)
    rangka.klip(R)
    return R


def zirah(R, dekat, urut, kaki):
    with open("data/zirah.pkl", "rb") as h:
        isi = pickle.load(h)
    grup = {}
    for q in isi:
        grup.setdefault(kelompok(q), []).append(q)
    for nama, L in grup.items():
        V = np.vstack([q["V"] for q in L])
        uv = np.vstack([q["uv"] for q in L])
        n0 = np.cumsum([0] + [len(q["V"]) for q in L])
        F = np.vstack([np.asarray(q["F"]) + n0[i] for i, q in enumerate(L)])
        bahan = list(dict.fromkeys(q["bahan"] for q in L))
        o = mesh(nama, V, F, bahan_zirah(bahan[0]), uv)
        for b in bahan[1:]:
            o.data.materials.append(bahan_zirah(b))
        o.data.polygons.foreach_set("material_index", np.concatenate([np.full(len(q["F"]), bahan.index(q["bahan"]), np.int32) for q in L]))
        o.data.polygons.foreach_set("use_smooth", np.concatenate([np.full(len(q["F"]), q["halus"], bool) for q in L]))
        if nama != "Kain":
            o.data.set_sharp_from_angle(angle=.87)
        W = []
        for q in L:
            t, v = q["tulang"], np.asarray(q["V"])
            if t == "kulit":  # kain: ikut badan, hanya sebagian ikut kaki
                w = dekat(v, 40)
                induk = urut.index("Dada" if v[:, 1].mean() < 0 else "Pinggul")
                w[:, induk] += .45 * w[:, kaki].sum(1)
                w[:, kaki] *= .55
            elif t == "kendali":
                w = np.zeros((len(v), len(urut)), np.float32)
                k = np.clip((-v[:, 1] - .32) / (.93 - .32), 0, 1)
                w[:, urut.index("Kepala")], w[:, urut.index("Dada")] = k, 1 - k
            elif isinstance(t, tuple):  # bilah leher: satu bobot untuk seluruh bilah
                w = np.repeat(dekat(v[::max(1, len(v) // 60)], 12).mean(0)[None], len(v), 0)
                w[:, kaki] = 0
            else:
                w = rangka.kaku(len(v), t)
            W.append(rangka.rapi(w))
        rangka.ikat(o, R, np.vstack(W))


def ekspor(keluar="kuda_perang.glb"):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(keluar), export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
                              export_animations=True, export_animation_mode="NLA_TRACKS", export_force_sampling=False, export_skins=True,
                              export_def_bones=False, export_image_format="AUTO", export_tangents=False, export_rest_position_armature=True)
    n = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == "MESH" for p in o.data.polygons)
    print(f"ekspor {keluar}: {n} segitiga, {os.path.getsize(keluar) / 1e6:.1f} MB")
