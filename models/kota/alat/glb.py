"""Pembaca GLB ringkas (numpy): simpul, matriks dunia, segitiga per material. Dipakai pembanding siluet dan uji fungsi."""
import json, struct
import numpy as np

TIPE = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
BANYAK = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def trs(n):
    if "matrix" in n:
        return np.array(n["matrix"], float).reshape(4, 4).T
    M = np.eye(4)
    x, y, z, w = n.get("rotation", (0, 0, 0, 1))
    M[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    M[:3, :3] *= np.array(n.get("scale", (1, 1, 1)))
    M[:3, 3] = n.get("translation", (0, 0, 0))
    return M


class Glb:
    """Koordinat keluaran sudah dikembalikan ke sumbu Blender (x kanan, y maju, z atas)."""
    B = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)

    def __init__(self, f):
        b = open(f, "rb").read()
        n = struct.unpack("<I", b[12:16])[0]
        self.j = json.loads(b[20:20 + n])
        self.bin = b[28 + n:]
        self.simpul = self.j["nodes"]
        self.induk = {c: i for i, x in enumerate(self.simpul) for c in x.get("children", [])}
        self.nama = {x.get("name", str(i)): i for i, x in enumerate(self.simpul)}

    def akses(self, i):
        a = self.j["accessors"][i]
        v = self.j["bufferViews"][a["bufferView"]]
        t, k = TIPE[a["componentType"]], BANYAK[a["type"]]
        o, st = v.get("byteOffset", 0) + a.get("byteOffset", 0), v.get("byteStride")
        if st and st != t().itemsize * k:
            r = np.frombuffer(self.bin, np.uint8, st * (a["count"] - 1) + t().itemsize * k, o)
            idx = (np.arange(a["count"])[:, None] * st + np.arange(t().itemsize * k)).ravel()
            return np.frombuffer(r[idx].tobytes(), t).reshape(-1, k)
        return np.frombuffer(self.bin, t, a["count"] * k, o).reshape(-1, k)

    def dunia(self, i, ubah=None):
        """Matriks dunia simpul i (sumbu glTF). ubah: {indeks: matriks lokal pengganti}."""
        M = (ubah or {}).get(i, None)
        M = trs(self.simpul[i]) if M is None else M
        return self.dunia(self.induk[i], ubah) @ M if i in self.induk else M

    def segitiga(self, saring=None, ubah=None, lokal=False):
        """Hasilkan (nama simpul, material, segitiga[n,3,3]) dalam sumbu Blender."""
        for i, n in enumerate(self.simpul):
            if "mesh" not in n or (saring and not saring(n.get("name", ""))):
                continue
            M = np.eye(4) if lokal else self.B @ self.dunia(i, ubah)
            for p in self.j["meshes"][n["mesh"]]["primitives"]:
                v = self.akses(p["attributes"]["POSITION"]).astype(float)
                t = self.akses(p["indices"]).astype(int).reshape(-1, 3)
                m = self.j["materials"][p["material"]]["name"] if "material" in p else ""
                yield n.get("name", ""), m, (v @ M[:3, :3].T + M[:3, 3])[t]
