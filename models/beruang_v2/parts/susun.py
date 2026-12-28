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


S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def ke_ruas(p, a, b):
    """Jarak titik ke ruas garis a-b."""
    d = b - a
    t = np.clip((p - a) @ d / (d @ d), 0, 1)
    return np.linalg.norm(p - a - t[:, None] * d, axis=1)


def anatomi(W, V, F, kol):
    """Difusi panas memberi perut ke tulang kaki karena tulang punggung lebih jauh. Di hewan asli perut dan dada ikut rusuk dan panggul:
    pengaruh kaki dibatasi pada tebal kakinya, sisanya dikembalikan ke batang tubuh, lalu batasnya dihaluskan."""
    T = {n: (t[0] / SK, t[1] / SK) for n, t in kerangka.TULANG.items()}
    f = -V[:, 1]
    batang = np.zeros((len(V), 3))
    batang[:, 0], batang[:, 2] = 1 - S(-.70, -.34, f), S(-.28, .10, f)
    batang[:, 1] = 1 - batang[:, 0] - batang[:, 2]
    k3 = [kol("Pinggul"), kol("Punggung"), kol("Dada")]
    for s in "LR":
        for kaki, ruas, r0, r1 in (("Depan", ("Lengan", "Hasta"), .13, .23), ("Belakang", ("Paha", "Betis"), .13, .36)):
            jarak = np.min([ke_ruas(V, *T[f"{kaki}_{n}_{s}"]) for n in ruas + ("Telapak", "Jari")], 0)
            luar = S(r0, r1, jarak)
            if kaki == "Belakang":        # paha gemuk dan jauh dari tulangnya: yang bukan paha hanya perut di depannya dan sela di tengah
                luar = np.maximum(S(-.44, -.22, f), 1 - S(.02, .10, np.abs(V[:, 0])))
            boleh = 1 - luar * S(.24, .36, V[:, 2])
            for n in ruas + (("Belikat",) if kaki == "Depan" else ()):
                j = kol(f"{kaki}_{n}_{s}")
                b = 1 - S(.16, .30, ke_ruas(V, *T[f"{kaki}_{n}_{s}"])) if n == "Belikat" else boleh
                lebih = W[:, j] * (1 - b)
                W[:, j] -= lebih
                W[:, k3] += lebih[:, None] * batang
    E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]])
    E = E[E[:, 0] != E[:, 1]]
    n = np.bincount(E.ravel(), minlength=len(V))[:, None]
    ruang = (S(.26, .40, V[:, 2]) * (1 - S(.44, .56, f)))[:, None]      # telapak dan kepala tidak ikut dihaluskan
    pakai = np.flatnonzero(W.max(0) > 0)
    for _ in range(50):
        R = np.stack([np.bincount(E[:, 0], W[E[:, 1], j], len(V)) + np.bincount(E[:, 1], W[E[:, 0], j], len(V)) for j in pakai], 1) / n
        W[:, pakai] += (R - W[:, pakai]) * .6 * ruang
    return jepit(W)


def jepit(W):
    """Paling banyak empat tulang per titik tanpa loncatan: semua bobot dikurangi bobot kelima terbesar."""
    W = np.maximum(W - np.sort(W, 1)[:, -5][:, None], 0)
    return W / W.sum(1, keepdims=True)


def sederhanakan(o, V, nb):
    """Versi ringan: kurangi segitiga kulit. Muka, telapak, cakar, dan gigi dijaga lebih rapat; badan tertutup bulu."""
    g = o.vertex_groups.new(name="_jarang")
    muka = S(.50, .62, -V[:, 1])
    kaki = 1 - S(.10, .20, V[:, 2])
    w = np.round((1 - .80 * np.maximum(muka, kaki * .8)) * 20) / 20
    for x in np.unique(w).tolist():
        g.add(np.flatnonzero(w == x).tolist(), x, "REPLACE")
    m = o.modifiers.new("Jarang", "DECIMATE")
    m.ratio, m.vertex_group, m.vertex_group_factor, m.use_collapse_triangulate = RASIO, "_jarang", 1.0, True
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_move_to_index(modifier=m.name, index=0)
    bpy.ops.object.modifier_apply(modifier=m.name)
    o.vertex_groups.remove(o.vertex_groups["_jarang"])
    for v in o.data.vertices:                              # penyederhanaan bisa menurunkan telapak sepersekian mm
        v.co.z = max(v.co.z, 0)


RASIO = .27


def semua(bulu=True, ringan=False):
    urut = list(kerangka.TULANG)
    R = kerangka.buat()
    d, u = np.load("data/kulit.npz"), np.load("data/kulit_uv.npz")
    V, bag, badan = d["V"], d["bagian"], np.load("data/badan.npz")
    nb = len(badan["V"])
    W = np.zeros((len(V), len(urut)), np.float32)
    W[:nb] = alat.bobot_panas(R, badan["V"] * SK, badan["F"])
    kol = urut.index
    W[:nb] = anatomi(W[:nb].astype(np.float64), badan["V"], badan["F"], kol)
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
    kulit = bahan.baru("Kulit", peta="kulit_warna.jpg", normal="kulit_normal.jpg", orm="kulit_orm.jpg", kilap=.18 if ringan else .32)
    o = rakit.mesh("Beruang_Kulit", V * SK, d["F"], kulit, u["uv"])
    kerangka.ikat(o, R, W)
    r = "_ringan" if ringan else ""
    if ringan:
        sederhanakan(o, V, nb)
    if bulu:
        b = np.load(f"data/bulu{r}.npz")
        # tiap ruas ikut kulit di bawahnya supaya perut yang meregang tidak menelan bulu; kedua tepi ruas berbobot sama
        # (tidak robek), dan bedanya dari akar dibatasi supaya lembar di ketiak tidak terentang ke lengan
        Wk = W[np.load(f"data/bulu_ikat{r}.npz")["i"]].mean(2)
        beda = Wk - Wk[:, :1]
        batas = np.where(b["kepala"] > .5, 0, .8)[:, None, None]
        Wk = Wk[:, :1] + beda * np.minimum(1, batas / (np.abs(beda).sum(2, keepdims=True) + 1e-9))
        Wk = np.repeat(alat.rapi(Wk.reshape(-1, len(urut))), 2, 0)
        muka = np.repeat(b["kepala"] > .5, len(b["V"]) // len(b["akar"]))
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
