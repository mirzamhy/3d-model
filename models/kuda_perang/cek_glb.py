"""Periksa isi GLB langsung dari berkasnya. python cek_glb.py [kuda_perang.glb]"""
import json, struct, sys
import numpy as np

b = open(sys.argv[1] if len(sys.argv) > 1 else "kuda_perang.glb", "rb").read()
n = struct.unpack("<I", b[12:16])[0]
g, isi = json.loads(b[20:20 + n]), b[28 + n:]
TIPE = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}


def baca(i):
    a = g["accessors"][i]
    v = g["bufferViews"][a["bufferView"]]
    k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
    return np.frombuffer(isi, TIPE[a["componentType"]], a["count"] * k, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, k)


lo, hi, tri, salah = np.full(3, 9.0), np.full(3, -9.0), 0, []
for m in g["meshes"]:
    for p in m["primitives"]:
        A = p["attributes"]
        V, N, I = baca(A["POSITION"]), baca(A["NORMAL"]), baca(p["indices"]).reshape(-1, 3)
        W = baca(A["WEIGHTS_0"])
        lo, hi, tri = np.minimum(lo, V.min(0)), np.maximum(hi, V.max(0)), tri + len(I)
        luas = np.linalg.norm(np.cross(V[I[:, 1]] - V[I[:, 0]], V[I[:, 2]] - V[I[:, 0]]), axis=1)
        for nama, buruk in (("NaN", ~np.isfinite(V).all() or not np.isfinite(N).all()), ("normal nol", int((np.linalg.norm(N, axis=1) < .9).sum())),
                            ("bobot bukan 1", int((abs(W.sum(1) - 1) > .01).sum())), ("segitiga nol", int((luas < 1e-12).sum()))):
            if buruk:
                salah.append((m["name"], g["materials"][p["material"]]["name"], nama, int(buruk)))
print(f"segitiga {tri}, draw call {sum(len(m['primitives']) for m in g['meshes'])}, tulang {len(g['skins'][0]['joints'])}")
print(f"tinggi terendah {lo[1]:.5f} m, kotak {np.round(hi - lo, 3).tolist()} m (lebar, tinggi, panjang)")
print("klip:", [a["name"] for a in g["animations"]], "| AO:", [m["name"] for m in g["materials"] if "occlusionTexture" in m])
print("MASALAH:" if salah else "bersih", salah or "")
