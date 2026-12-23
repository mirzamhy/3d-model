"""
Writes a rigged mannequin with all its clips to a .glb file, and reads such a file back (numpy only; no bpy).

glTF is y-up: (x, y, z) here becomes (x, z, -y) there, so the figures face +z in a viewer. Every joint is a node whose
y axis runs along its bone. Reading does not use anything from the writing side, so a check on the file is a real check.
"""

import json
import os
import struct

import numpy as np

C = np.array(((1.0, 0, 0), (0, 0, 1), (0, -1, 0)))  # z-up -> y-up
TYPES = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTH = {"SCALAR": 1, "VEC3": 3, "VEC4": 4, "MAT4": 16}
COLOURS = {"stick": (0.72, 0.70, 0.66), "polos": (0.75, 0.72, 0.67), "semi": (0.75, 0.70, 0.64)}  # linear


def quaternions(R):
    """Rotation matrices (n, 3, 3) -> unit quaternions (x, y, z, w) without jumps in sign along the frames."""
    t = np.trace(R, axis1=1, axis2=2)
    d = np.stack([R[:, 0, 0], R[:, 1, 1], R[:, 2, 2], t], 1)
    q = np.zeros((len(R), 4))
    for n, k in enumerate(d.argmax(1)):  # build from the largest component
        r = R[n]
        if k == 3:
            q[n] = r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1], 1 + t[n]
        else:
            i, j = (k + 1) % 3, (k + 2) % 3
            q[n, k], q[n, i], q[n, j], q[n, 3] = 1 + 2 * r[k, k] - t[n], r[i, k] + r[k, i], r[j, k] + r[k, j], r[j, i] - r[i, j]
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    q *= np.cumprod(np.where(np.append(1, (q[1:] * q[:-1]).sum(1)) < 0, -1, 1))[:, None]
    return q


class Writer:
    def __init__(self):
        self.data, self.views, self.accessors = bytearray(), [], []

    def add(self, a, kind, target=None, bounds=False):
        a = np.ascontiguousarray(a)
        code = next(k for k, t in TYPES.items() if t == a.dtype.type)
        self.data += b"\0" * (-len(self.data) % 4)
        view = dict(buffer=0, byteOffset=len(self.data), byteLength=a.nbytes, **({"target": target} if target else {}))
        self.data += a.tobytes()
        self.views.append(view)
        out = dict(bufferView=len(self.views) - 1, componentType=code, count=a.size // WIDTH[kind], type=kind)
        if bounds:
            b = a.reshape(out["count"], -1)
            out.update(min=b.min(0).tolist(), max=b.max(0).tolist())
        self.accessors.append(out)
        return len(self.accessors) - 1


def write(path, name, rig, clips, fps):
    """clips: list of (name, G, P) with the turns and positions of all joints over the frames."""
    w, n = Writer(), len(rig.names)
    rest = np.einsum("ij,njk->nik", C, rig.axes)  # joint frames in the file
    up = np.array([max(p, 0) for p in rig.parent])
    first = [j for j in range(n) if rig.parent[j] < 0]
    turn = lambda R: np.where((np.array(rig.parent) < 0)[:, None, None], R, np.einsum("...jba,...jbc->...jac", R[..., up, :, :], R))
    offset = np.einsum("nba,nb->na", rest[up], (rig.rest - rig.rest[up]) @ C.T)
    offset[first] = rig.rest[first] @ C.T
    local = turn(rest)
    nodes = [dict(name=q, rotation=quaternions(local[j][None])[0].tolist(), translation=offset[j].tolist()) for j, q in enumerate(rig.names)]
    for j, q in enumerate(nodes):
        kids = [i for i in range(n) if rig.parent[i] == j]
        if kids:
            q["children"] = kids
    nodes += [dict(name=name + "_Mesh", mesh=0, skin=0), dict(name=name, children=[*first, n])]

    F = np.asarray(rig.F)
    F = np.stack([F[:, [0, 1, 2]], F[:, [0, 2, 3]]], 1).reshape(-1, 3) if F.shape[1] == 4 else F
    weights = rig.weights.astype(np.float32)
    weights /= weights.sum(1, keepdims=True)
    bind = np.tile(np.eye(4), (n, 1, 1))
    bind[:, :3, :3] = np.swapaxes(rest, 1, 2)
    bind[:, :3, 3] = -np.einsum("nba,nb->na", rest, rig.rest @ C.T)
    f32 = lambda a: np.asarray(a, np.float32)
    mesh = dict(POSITION=w.add(f32(rig.V @ C.T), "VEC3", 34962, True), NORMAL=w.add(f32(rig.normals() @ C.T), "VEC3", 34962),
                JOINTS_0=w.add(rig.joints.astype(np.uint8), "VEC4", 34962), WEIGHTS_0=w.add(weights, "VEC4", 34962))
    faces = w.add(F.astype(np.uint16 if len(rig.V) < 65535 else np.uint32).ravel(), "SCALAR", 34963)
    matrices = w.add(f32(np.swapaxes(bind, 1, 2)).reshape(n, 16), "MAT4")

    animations = []
    for clip, G, P in clips:
        times = w.add(f32(np.arange(len(G)) / fps), "SCALAR", bounds=True)
        one = w.add(f32([0]), "SCALAR", bounds=True)
        R = turn(np.einsum("ij,tnjk,nkl->tnil", C, G, rig.axes))
        samplers, channels = [], []

        def channel(node, what, values, kind):
            still = np.abs(values - values[0]).max() < 1e-7
            samplers.append(dict(input=one if still else times, output=w.add(f32(values[:1] if still else values), kind), interpolation="LINEAR"))
            channels.append(dict(sampler=len(samplers) - 1, target=dict(node=node, path=what)))

        for j in range(n):
            channel(j, "rotation", quaternions(R[:, j]), "VEC4")
        channel(first[0], "translation", P[:, first[0]] @ C.T, "VEC3")
        animations.append(dict(name=clip, samplers=samplers, channels=channels))

    style = name.split("_")[0].lower()
    doc = dict(asset=dict(version="2.0", generator="3d-studio-lab models/manekin/glb.py"), scene=0, scenes=[dict(name=name, nodes=[n + 1])], nodes=nodes,
               meshes=[dict(name=name, primitives=[dict(attributes=mesh, indices=faces, material=0)])],
               materials=[dict(name="Manekin_Matte", pbrMetallicRoughness=dict(baseColorFactor=[*COLOURS[style], 1], metallicFactor=0, roughnessFactor=0.62))],
               skins=[dict(name=name, joints=list(range(n)), skeleton=first[0], inverseBindMatrices=matrices)], animations=animations,
               accessors=w.accessors, bufferViews=w.views, buffers=[dict(byteLength=len(w.data) + -len(w.data) % 4)])
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    data = w.data
    data += b"\0" * (-len(data) % 4)
    with open(path + ".tmp", "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(data)))
        f.write(struct.pack("<I4s", len(text), b"JSON") + text)
        f.write(struct.pack("<I4s", len(data), b"BIN\0"))
        f.write(data)
    os.replace(path + ".tmp", path)


class File:
    """A .glb with one skinned mesh, read back in the z-up axes of this folder."""

    def __init__(self, path):
        raw = open(path, "rb").read()
        magic, version, total = struct.unpack_from("<4sII", raw)
        assert magic == b"glTF" and version == 2 and total == len(raw), "not a complete glb"
        size = struct.unpack_from("<I", raw, 12)[0]
        self.doc = d = json.loads(raw[20:20 + size])
        self.bin = raw[28 + size:]
        skin, prim = d["skins"][0], d["meshes"][0]["primitives"][0]
        self.joints = skin["joints"]
        self.names = [d["nodes"][j]["name"] for j in self.joints]
        above = {k: i for i, q in enumerate(d["nodes"]) for k in q.get("children", [])}
        self.parent = [self.joints.index(above[j]) if above.get(j) in self.joints else -1 for j in self.joints]
        self.bind = np.swapaxes(self.get(skin["inverseBindMatrices"]).reshape(-1, 4, 4), 1, 2).astype(float)
        self.rest = np.linalg.inv(self.bind)[:, :3, 3] @ C
        at = prim["attributes"]
        self.V, self.N = (self.get(at[k]).astype(float) @ C for k in ("POSITION", "NORMAL"))
        self.F, self.J, self.W = self.get(prim["indices"]).reshape(-1, 3).astype(int), self.get(at["JOINTS_0"]).astype(int), self.get(at["WEIGHTS_0"]).astype(float)
        self.clips = {a["name"]: a for a in d["animations"]}

    def get(self, i):
        a = self.doc["accessors"][i]
        v = self.doc["bufferViews"][a["bufferView"]]
        k = WIDTH[a["type"]]
        out = np.frombuffer(self.bin, TYPES[a["componentType"]], a["count"] * k, v.get("byteOffset", 0) + a.get("byteOffset", 0))
        return out.reshape(-1, k) if k > 1 else out

    def play(self, clip, fps):
        """Skin matrices (frames, joints, 3, 4) of a clip."""
        a = self.clips[clip]
        end = max(self.get(s["input"])[-1] for s in a["samplers"])
        t = np.arange(int(round(end * fps)) + 1) / fps
        moves = {(c["target"]["node"], c["target"]["path"]): a["samplers"][c["sampler"]] for c in a["channels"]}

        def track(j, what, default):
            s = moves.get((j, what))
            if s is None:
                return np.tile(np.asarray(default, float), (len(t), 1))
            x, y = self.get(s["input"]), self.get(s["output"]).astype(float)
            return np.stack([np.interp(t, x, c) for c in y.T], axis=1)

        world = [None] * len(self.joints)
        out = np.zeros((len(t), len(self.joints), 3, 4))
        for i, j in enumerate(self.joints):
            node = self.doc["nodes"][j]
            x, y, z, w = (track(j, "rotation", node["rotation"]) / 1.0).T
            T = np.zeros((len(t), 4, 4))
            s = 2 / (x * x + y * y + z * z + w * w)
            T[:, 0, 0], T[:, 0, 1], T[:, 0, 2] = 1 - s * (y * y + z * z), s * (x * y - z * w), s * (x * z + y * w)
            T[:, 1, 0], T[:, 1, 1], T[:, 1, 2] = s * (x * y + z * w), 1 - s * (x * x + z * z), s * (y * z - x * w)
            T[:, 2, 0], T[:, 2, 1], T[:, 2, 2] = s * (x * z - y * w), s * (y * z + x * w), 1 - s * (x * x + y * y)
            T[:, :3, 3], T[:, 3, 3] = track(j, "translation", node["translation"]), 1
            assert self.parent[i] < i
            world[i] = T if self.parent[i] < 0 else world[self.parent[i]] @ T
            m = (world[i] @ self.bind[i])[:, :3]
            out[:, i, :, :3], out[:, i, :, 3] = C.T @ m[:, :, :3] @ C, m[:, :, 3] @ C
        return out
