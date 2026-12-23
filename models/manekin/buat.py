"""
Builds the mannequins:  python buat.py [stick_pria polos_wanita ...]
Writes <type>_<gender>.glb and gerakan.json (labels, floor speed, chair, box and ball of every clip) next to this file.
"""

import hashlib
import json
import os
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np

import glb
import motion
from glb import C
from pose import FPS
from rig import Rig
from skeleton import Skeleton

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = [f"{s}_{g}" for s in ("stick", "polos", "semi") for g in ("pria", "wanita")]


def mesh_of(style, gender):
    if style == "stick":
        from stick import build
        return build(gender)
    from mesh import detailed, finish, finish_detailed, plain
    return finish(plain(gender)) if style == "polos" else finish_detailed(detailed(gender))


def things(m):
    """Props of a clip in the axes of the .glb (y up), metres; the viewer draws them."""
    r = lambda v: np.round(np.asarray(v, float), 5).tolist()
    out = {}
    if "speed" in m:
        out["lantai"] = r(m["speed"])
    if "air" in m:
        out["udara"] = [int(q) for q in m["air"]]
    if "seat" in m:
        h, front, wide, deep = m["seat"]
        out["kursi"] = dict(tinggi=r(h), depan=r(-front), lebar=r(wide), dalam=r(deep))
    if "box" in m:
        out["kotak"] = dict(ukuran=r(m["box"][0, [3, 5, 4]]), pusat=r(m["box"][:, :3] @ C.T))
    if "ball" in m:
        gone, back = m["gone"]
        out["bola"] = dict(jari=m["radius"], lepas=int(m["free"]), hilang=int(gone), kembali=int(back), pusat=r(m["ball"] @ C.T))
    return out


def sources():
    """Changes when the shape or the rig changes, not when only a motion does."""
    names = [q + ".py" for q in ("bodies", "field", "mesh", "quads", "rig", "shape", "skeleton", "stick")] + ["measurements.json"]
    files = names + [f"{q}_{g}.npz" for q in ("reference", "shape") for g in ("pria", "wanita")]
    h = hashlib.sha256()
    for f in files:
        h.update(f.encode() + open(os.path.join(HERE, f), "rb").read())
    return h.hexdigest()[:16]


@lru_cache(None)
def rig_of(name, key):
    """The rig, from the temporary folder if the same sources made it before."""
    path = os.path.join(tempfile.gettempdir(), "manekin", f"{name}_{key}.npy")
    if os.path.exists(path):
        return np.load(path, allow_pickle=True)[0]
    style, gender = name.split("_")
    rig = Rig(Skeleton(gender, style), mesh_of(style, gender))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    box = np.empty(1, object)
    box[0] = rig
    np.save(path, box, allow_pickle=True)
    return rig


def shape(name, key):
    return float(rig_of(name, key).V[:, 2].max())


def clip(name, key, c):
    a = motion.perform(rig_of(name, key), c)
    return *a.joints(), things(motion.meta(a))


def main(names):
    path, key = os.path.join(HERE, "gerakan.json"), sources()
    made, order = {}, sorted(motion.CLIPS, key=lambda c: -motion.CLIPS[c]["length"])
    with ProcessPoolExecutor(4) as pool:
        tall = dict(zip(names, pool.map(shape, names, [key] * len(names))))
        jobs = [(n, c) for c in order for n in names]
        done = dict(zip(jobs, pool.map(clip, [j[0] for j in jobs], [key] * len(jobs), [j[1] for j in jobs])))
    for n in names:
        glb.write(os.path.join(HERE, n + ".glb"), n.title(), rig_of(n, key), [(c, *done[n, c][:2]) for c in motion.CLIPS], FPS)
        made[n] = dict(tinggi=round(tall[n], 4), gerakan={c: done[n, c][2] for c in motion.CLIPS})
    old = json.load(open(path, encoding="utf8"))["model"] if os.path.exists(path) else {}
    made = {n: made.get(n, old.get(n)) for n in MODELS if n in made or n in old}
    klip = [dict(nama=n, label=c["label"], detik=round((round(c["length"] * FPS)) / FPS, 4)) for n, c in motion.CLIPS.items()]
    with open(path, "w", encoding="utf8") as f:
        json.dump(dict(fps=FPS, klip=klip, model=made), f, ensure_ascii=False, separators=(",", ":"))
    for n in names:
        print(n, "%.1f MB" % (os.path.getsize(os.path.join(HERE, n + ".glb")) / 1e6), "tinggi", made[n]["tinggi"])


if __name__ == "__main__":
    main(sys.argv[1:] or MODELS)
