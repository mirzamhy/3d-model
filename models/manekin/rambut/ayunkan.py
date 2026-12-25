"""
Gives finished hair a new swing (luwes.py, 60 poses per second):  python ayunkan.py [W21 semi/W21 polos/W21 ...] [--gerakan Jalan,Lompat] [--coba]
Without names: all hair that hangs, on every mannequin. Only the turns of the hair bones in the file change; its mesh, colours and weights and the
mannequin itself stay the same. With --coba the result goes to _coba_<file> next to it.
"""

import json
import os
import struct
import sys
import time
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import ayun
import glb
import luwes
from gaya import STYLES
from helai import Head
from uji_rambut import NAMES, HairFile, path_of


def parts(name):
    """The locks as chains, the hair points that hang on them, and the names of the bones."""
    code = name.split("/")[-1]
    base, kind = STYLES[code]
    style = kind(Head(glb.File(os.path.join(HERE, "..", base + ".glb")), base.split("_")[1]))
    layers = style.layers(np.random.default_rng(int(code[1:]) * 7 + ord(code[0])))
    ch = style.chains(np.concatenate([q["P"] for q in layers if q.get("tail", style.hang)]))
    f = HairFile(path_of(name))
    bones = [b[0] for b in ch.bones()]
    for b, _, _, start in ch.bones():
        assert np.linalg.norm(np.linalg.inv(f.bind[f.names.index(b)])[:3, 3] @ glb.C - start) < 1e-4, f"{name}: {b} bukan tulang gaya ini"
    to = np.zeros(len(f.names), int)
    to[[f.names.index(b) for b in bones]] = np.arange(len(bones)) + 1
    body = (f.J != f.names.index("Head")) & (to[f.J] == 0)
    on = np.nonzero((((to[f.J] > 0) * f.W).sum(1) > 0.01) & ((body * f.W).sum(1) < 0.01))[0]  # what goes with the neck (nape) is no longer moved by the swing alone
    return ayun.Chains(ch.X, None, None, ch.stiff, ch.side), (f.V[on], to[f.J[on]], f.W[on]), bones  # plain numbers only, other processes have to get them


def nape(path, ch, bones, out):
    """The underside of the hair close to the neck goes with the skin there: held by the head it gets swallowed when the neck bends. Rest pose unchanged."""
    f = HairFile(path)
    d, b = f.doc, f.body
    own = [i for i, q in enumerate(f.names) if q == "Head" or q.startswith("Rambut_")]
    if (~np.isin(f.J, own) & (f.W > 0)).any():  # done before
        return 0
    far, near = cKDTree(b["V"]).query(f.V, k=6)
    gap = ((f.V[:, None] - b["V"][near]) * b["N"][near]).sum(-1).max(1)
    share = 1 / (far + 0.004) ** 2
    share /= share.sum(1, keepdims=True)
    n, m = len(f.V), len(f.names)
    full, skin = np.zeros((n, m)), np.zeros((n, m))
    at = np.arange(n)[:, None]
    np.add.at(full, (at, f.J), f.W)
    for q in range(6):
        np.add.at(skin, (at, b["J"][near[:, q]]), share[:, q, None] * b["W"][near[:, q]])
    down = np.zeros(n)  # how many bones down the lock a point hangs
    for i, name in enumerate(bones):
        c, j = divmod(i, ch.k)
        u = np.clip(((f.V - ch.X[c, j]) * ch.axes[c, j][:, 1]).sum(1) / ch.len[c, j], 0, 1)
        down += full[:, f.names.index(name)] * (j + u)
    a = ayun.smooth((0.012 - gap) / 0.008) * ayun.smooth((1.0 - down) / 0.5) * ayun.smooth((f.V[:, 1] + 0.03) / 0.02)
    a *= skin[:, [i for i, q in enumerate(f.names) if q not in ("Head",)]].sum(1) > 0.05
    full = (1 - a)[:, None] * full + a[:, None] * skin
    J = np.argsort(-full, 1, kind="stable")[:, :4]
    W = np.take_along_axis(full, J, 1)
    W[W < 0.005] = 0
    W /= W.sum(1, keepdims=True)
    J[W == 0] = 0
    on = a > 0.001
    s = d["skins"][1]["joints"]
    to = np.array([s.index(j) if j in s else 0 for j in f.joints])
    data = bytearray(open(path, "rb").read())
    start = 28 + struct.unpack_from("<I", data, 12)[0]
    p = d["meshes"][1]["primitives"][0]["attributes"]
    for key, new in (("JOINTS_0", to[J].astype(np.uint8)), ("WEIGHTS_0", W.astype("<f4"))):
        o = d["accessors"][p[key]]
        v = d["bufferViews"][o["bufferView"]]
        assert o["componentType"] == (5121 if key == "JOINTS_0" else 5126) and "byteStride" not in v or v.get("byteStride") == new.strides[0]
        old = np.frombuffer(data, new.dtype, new.size, start + v.get("byteOffset", 0) + o.get("byteOffset", 0)).reshape(new.shape)
        old[on] = new[on]
    with open(out + ".tmp", "wb") as g:
        g.write(data)
    os.replace(out + ".tmp", out)
    return int(on.sum())


def floor(name, clip):
    """How fast the floor slides under a clip on the spot, metres per second; buat.py measured it from the standing foot."""
    d = json.load(open(os.path.join(HERE, "..", "gerakan.json"), encoding="utf8"))
    return d["model"][NAMES[name]]["gerakan"][clip].get("lantai", 0.0)


def one(job):
    """Turns of the bones of a clip, each against the one above it, as quaternions."""
    name, ch, hair, clip = job
    file = glb.File(os.path.join(HERE, "..", NAMES[name] + ".glb"))
    G, R = luwes.swing(file, ch, clip, hair, floor(name, clip))
    axes = glb.C.T @ np.linalg.inv(file.bind[file.names.index("Head")])[:3, :3]
    above = np.where((np.arange(G.shape[1]) % ch.k == 0)[None, :, None, None], (R @ axes)[:, None], np.roll(G, 1, 1))
    new = np.swapaxes(above, 2, 3) @ G
    return name, clip, np.stack([glb.quaternions(new[:, i]) for i in range(new.shape[1])], 1)


def write(path, bones, clips, out):
    """The file again with new turns for the bones in these clips; what nothing points to any more is left out."""
    f = HairFile(path)
    d = json.loads(json.dumps(f.doc))
    data = bytearray(f.bin[:d["buffers"][0]["byteLength"]])
    node = {b: f.joints[f.names.index(b)] for b in bones}

    def put(a, kind, **more):
        a = np.asarray(a, "<f4")
        data.extend(b"\0" * (-len(data) % 4))
        d["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=a.nbytes))
        data.extend(a.tobytes())
        d["accessors"].append(dict(bufferView=len(d["bufferViews"]) - 1, componentType=5126, count=len(a), type=kind, **more))
        return len(d["accessors"]) - 1

    for a in d["animations"]:
        if a["name"] not in clips:
            continue
        q = clips[a["name"]]
        end = (len(q) - 1) / luwes.FPS
        when = put(np.arange(len(q)) / luwes.FPS, "SCALAR", min=[0.0], max=[float(np.float32(end))])
        for c in a["channels"]:
            if c["target"]["node"] in node.values() and c["target"]["path"] == "rotation":
                i = [node[b] for b in bones].index(c["target"]["node"])
                a["samplers"][c["sampler"]] = dict(input=when, output=put(q[:, i], "VEC4"), interpolation="LINEAR")

    used = []  # accessors in the order they are first needed
    refs = []
    for m in d["meshes"]:
        for p in m["primitives"]:
            refs += [(p["attributes"], k) for k in p["attributes"]] + [(p, "indices")]
    refs += [(s, "inverseBindMatrices") for s in d["skins"]] + [(s, k) for a in d["animations"] for s in a["samplers"] for k in ("input", "output")]
    new = {}
    for o, k in refs:
        if o[k] not in new:
            new[o[k]] = len(used)
            used.append(o[k])
        o[k] = new[o[k]]
    pack, views, moved = bytearray(), [], {}

    def view(i):
        if i not in moved:
            v = dict(d["bufferViews"][i])
            pack.extend(b"\0" * (-len(pack) % 4))
            p = v.get("byteOffset", 0)
            v["byteOffset"] = len(pack)
            pack.extend(data[p:p + v["byteLength"]])
            moved[i] = len(views)
            views.append(v)
        return moved[i]

    d["accessors"] = [dict(d["accessors"][i], bufferView=view(d["accessors"][i]["bufferView"])) for i in used]
    for q in d.get("images", []):
        q["bufferView"] = view(q["bufferView"])
    pack.extend(b"\0" * (-len(pack) % 4))
    d["bufferViews"], d["buffers"] = views, [dict(byteLength=len(pack))]
    text = json.dumps(d, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    with open(out + ".tmp", "wb") as g:
        g.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(pack)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(pack), b"BIN\0"))
        g.write(pack)
    os.replace(out + ".tmp", out)


NAPE = ("semi/W20", "polos/W20", "semi/W21", "polos/W21")  # one closed surface that also has an underside on the neck
HANG = ("W2", "W6", "W7", "W11", "W12", "W18", "W19", "W20", "W21")


if __name__ == "__main__":
    args, skip = sys.argv[1:], [sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a == "--gerakan"]
    names = [a for a in args if a in NAMES] or [b + c for c in HANG for b in ("", "semi/", "polos/")]
    for name in names:
        start = time.time()
        ch, hair, bones = parts(name)
        if name in NAPE and "--coba" not in args and nape(path_of(name), ch, bones, path_of(name)):
            ch, hair, bones = parts(name)
        f = HairFile(path_of(name))
        clips = sorted(skip[0].split(",") if skip else f.clips, key=lambda c: -max(f.get(s["input"])[-1] for s in f.clips[c]["samplers"]))
        with ProcessPoolExecutor(int(os.environ.get("PEKERJA", 5))) as pool:
            done = {c: q for _, c, q in pool.map(one, [(name, ch, hair, c) for c in clips])}
        path = path_of(name)
        out = os.path.join(os.path.dirname(path), "_coba_" + os.path.basename(path)) if "--coba" in args else path
        write(path, bones, done, out)
        print(name, len(done), "gerakan, %.1f MB, %.0f detik" % (os.path.getsize(out) / 1e6, time.time() - start), flush=True)
