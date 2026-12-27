"""Urutan perakitan beruang."""
import os

import bpy
import numpy as np

import bahan
import kerangka
import rangka as alat
import rakit
import tubuh

SK = tubuh.SK                          # data ditulis dalam satuan kerja, model dirakit dalam meter

bahan.TEX = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "textures")


def bahan_bulu():
    m = bahan.baru("Bulu", kasar=.78, ganda=True, kilap=.10)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    t = bahan._img(m, "helai.png")
    c = N.new("ShaderNodeVertexColor")
    c.layer_name = "Warna"
    x = N.new("ShaderNodeMix")
    x.data_type, x.blend_type = "RGBA", "MULTIPLY"
    f, a, d = (next(s for s in x.inputs if s.identifier == i) for i in ("Factor_Float", "A_Color", "B_Color"))
    f.default_value = 1
    L.new(t.outputs["Color"], a)
    L.new(c.outputs["Color"], d)
    L.new(next(s for s in x.outputs if s.identifier == "Result_Color"), b.inputs["Base Color"])
    # 1 - (alfa < 0,25): dibaca pengekspor glTF sebagai alphaCutoff 0,25, supaya bulu pendek tidak lenyap dari jauh
    k, r = N.new("ShaderNodeMath"), N.new("ShaderNodeMath")
    k.operation, r.operation = "LESS_THAN", "SUBTRACT"
    k.inputs[1].default_value, r.inputs[0].default_value = .25, 1
    L.new(t.outputs["Alpha"], k.inputs[0])
    L.new(k.outputs[0], r.inputs[1])
    L.new(r.outputs[0], b.inputs["Alpha"])
    return m


def semua(bulu=True):
    urut = list(kerangka.TULANG)
    R = kerangka.buat()
    d, u = np.load("data/kulit.npz"), np.load("data/kulit_uv.npz")
    V, bag, badan = d["V"], d["bagian"], np.load("data/badan.npz")
    nb = len(badan["V"])
    W = np.zeros((len(V), len(urut)), np.float32)
    W[:nb] = alat.bobot_panas(R, badan["V"] * SK, badan["F"])
    kol = urut.index
    # rahang bawah: batasnya ditentukan sudut di sekitar engsel, bukan difusi panas
    W[:nb, kol("Kepala")] += W[:nb, kol("Rahang")]
    W[:nb, kol("Rahang")] = 0
    k = tubuh.ikut_rahang(V[:nb])
    W[:nb] *= 1 - k[:, None]
    W[:nb, kol("Rahang")] += k
    W[bag == 3, kol("Kepala")] = 1
    W[bag == 4, kol("Rahang")] = 1
    for sisi, x in (("L", 1), ("R", -1)):              # daun telinga dan ekor kaku pada tulangnya
        g = V[:nb] - tubuh.P(*tubuh.TELINGA) * (x, 1, 1)
        atas = g @ (tubuh.unit(tubuh.P(*tubuh.TEL_ATAS)) * (x, 1, 1))
        k = np.clip((.072 - np.linalg.norm(g, axis=1)) / .02, 0, 1) * np.clip((atas + .035) / .025, 0, 1)
        W[:nb] *= 1 - k[:, None]
        W[:nb, kol(f"Telinga_{sisi}")] += k
        m = (bag == 2) & (np.sign(V[:, 0]) == x)
        W[m & (V[:, 1] < 0), kol(f"Depan_Jari_{sisi}")] = 1
        W[m & (V[:, 1] > 0), kol(f"Belakang_Jari_{sisi}")] = 1
    k = np.clip((-.890 + V[:nb, 1]) / .04 + .5, 0, 1) * np.clip((.045 - np.abs(V[:nb, 0])) / .015, 0, 1) * (V[:nb, 2] > .64)
    W[:nb] *= 1 - k[:, None]
    W[:nb, kol("Ekor")] += k
    W = alat.rapi(W)
    kulit = bahan.baru("Kulit", peta="kulit_warna.jpg", normal="kulit_normal.jpg", orm="kulit_orm.jpg", kilap=.32)
    kerangka.ikat(rakit.mesh("Beruang_Kulit", V * SK, d["F"], kulit, u["uv"]), R, W)
    if bulu:
        b = np.load("data/bulu.npz")
        # tiap ruas ikut kulit di bawahnya supaya perut yang meregang tidak menelan bulu; kedua tepi ruas berbobot sama
        # (tidak robek), dan bedanya dari akar dibatasi supaya lembar di ketiak tidak terentang ke lengan
        Wk = W[np.load("data/bulu_ikat.npz")["i"]].mean(2)
        beda = Wk - Wk[:, :1]
        batas = np.where(b["kepala"] > .5, 0, .8)[:, None, None]
        Wk = Wk[:, :1] + beda * np.minimum(1, batas / (np.abs(beda).sum(2, keepdims=True) + 1e-9))
        Wk = np.repeat(alat.rapi(Wk.reshape(-1, len(urut))), 2, 0)
        muka = np.repeat(b["kepala"] > .5, 8)
        for nama, m in (("Bulu_Badan", ~muka), ("Bulu_Kepala", muka)):
            idx = np.flatnonzero(m)
            ke = np.full(len(m), -1)
            ke[idx] = np.arange(len(idx))
            F = b["F"][m[b["F"][:, 0]]]
            o = rakit.mesh(nama, b["V"][idx] * SK, ke[F], bahan_bulu() if "Bulu" not in bpy.data.materials else bpy.data.materials["Bulu"], b["uv"][idx])
            a = o.data.color_attributes.new("Warna", "FLOAT_COLOR", "POINT")
            a.data.foreach_set("color", np.c_[b["warna"][idx], np.ones(len(idx))].astype(np.float32).ravel())
            o.data.color_attributes.active_color = a
            o.data.normals_split_custom_set_from_vertices(b["N"][idx].tolist())
            kerangka.ikat(o, R, Wk[idx])
    kerangka.klip(R)
    return R
