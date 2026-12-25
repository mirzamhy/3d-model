"""
Builds the simple hair on the detailed mannequins (one smooth body) and the low poly hair on the plain ones (helai_besar.py):  python buat_sederhana.py [P3 W7 ...] [--badan polos,semi]
Reads ../<body>_<gender>.glb and writes sederhana/<body>_<gender>_<code>.glb. With --bentuk only the shape, without the swing,
goes to sederhana/_coba_<body>_<code>.glb. The swing comes from the detailed hair, so buat_rambut.py has to have made that first.
"""

import os
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np
from scipy.spatial.transform import Rotation

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import ayun
import berkas
import glb
import helai_besar
import sederhana
from buat_rambut import on_neck
from gaya import STYLES
from helai import Head, cap


@lru_cache(None)
def swing_of(code):
    """The chains of the detailed hair and their finished turns per clip, read from its file: the simple hair hangs on the same bones and moves the same."""
    base, kind = STYLES[code]
    path = os.path.join(HERE, f"{base}_{code}.glb")
    if not os.path.exists(path):
        raise SystemExit(f"{path} belum ada. Jalankan dulu: python buat_rambut.py {code}")
    style = kind(Head(glb.File(os.path.join(HERE, "..", base + ".glb")), base.split("_")[1]))
    layers = style.layers(np.random.default_rng(int(code[1:]) * 7 + ord(code[0])))
    ch = style.chains(np.concatenate([q["P"] for q in layers if q.get("tail", style.hang)]))
    f = glb.File(path)
    node = {n.get("name"): i for i, n in enumerate(f.doc["nodes"])}
    bones = ch.bones()
    for name, parent, axes, start in bones[1:]:  # the bones must still be those of the file
        if parent != "Head":
            step = np.linalg.norm(start - next(b[3] for b in bones if b[0] == parent))
            assert abs(np.linalg.norm(f.doc["nodes"][node[name]]["translation"]) - step) < 1e-4, name
    tracks = {}
    for a in f.doc["animations"]:
        at = {c["target"]["node"]: c["sampler"] for c in a["channels"] if c["target"]["path"] == "rotation"}
        when = f.get(a["samplers"][at[node[bones[0][0]]]]["input"])
        every = max(1, round(1 / 30 / float(when[1] - when[0])))  # ayunkan.py writes 60 poses per second, the lifting here works with 30
        tracks[a["name"]] = np.stack([f.get(a["samplers"][at[node[b[0]]]]["output"]) for b in bones], 1)[::every]
    return ch, tracks


def fit(job):
    """Quaternions of one clip after the simple hair on this body has been lifted off the skin."""
    base, X, stiff, side, clip, q, hair = job
    file = glb.File(os.path.join(HERE, "..", base + ".glb"))
    ch = ayun.Chains(X, None, None, stiff, side)
    if ch.c == 2:  # a pigtail is one thick lock: a little at every joint already rolls it up like a snail, so all joints together have a limit
        ayun.BEND = np.radians(70 / (ch.k - 1))
    axes = glb.C.T @ np.linalg.inv(file.bind[file.names.index("Head")])[:3, :3]
    old = Rotation.from_quat(q.reshape(-1, 4)).as_matrix().reshape(q.shape[:2] + (3, 3))
    G, R = ayun.refit(file, ch, clip, old, axes, hair)
    above = np.where((np.arange(G.shape[1]) % ch.k == 0)[None, :, None, None], (R @ axes)[:, None], np.roll(G, 1, 1))
    new = np.swapaxes(above, 2, 3) @ G
    return clip, np.stack([glb.quaternions(new[:, i]) for i in range(new.shape[1])], 1)


def build(code, body, shape_only=False):
    base, kind = STYLES[code]
    base = f"{body}_{base.split('_')[1]}"
    file = glb.File(os.path.join(HERE, "..", base + ".glb"))
    head = Head(file, base.split("_")[1], ears=body != "polos")
    style = kind(head)
    rng = np.random.default_rng(int(code[1:]) * 7 + ord(code[0]))
    V, N, F, shade, hanging, mid, cell, layers = helai_besar.body(head, style, code, rng) if body == "polos" else sederhana.body(head, style, rng)
    n = len(V)
    hanging = np.nonzero(hanging)[0]
    if hasattr(style, "solid") and not style.FILLING:  # the elastics
        v, m, f = style.solid()
        V, N, F, shade = np.concatenate([V, v]), np.concatenate([N, m]), np.concatenate([F, f + n]), np.concatenate([shade, np.full(len(v), 0.22)])
    names, J, W, bones, tracks = ["Head"], np.zeros((len(V), 4), int), np.tile((1.0, 0, 0, 0), (len(V), 1)), (), None
    if style.nape:
        names, J, W = on_neck(file, head, V)
    if len(hanging) and not shape_only:
        ch, tracks = swing_of(code)
        J[hanging], W[hanging] = ch.weights(mid[hanging])
        pick = rng.choice(hanging, min(3500, len(hanging)), replace=False)
        if body == "polos":  # every point counts here: the end of a single lock is easily missed
            pick = rng.permutation(hanging[np.unique(np.round(V[hanging], 4), axis=0, return_index=True)[1]])
        jobs = [(base, ch.X, ch.stiff, ch.side, c, q, (V[pick], J[pick], W[pick])) for c, q in tracks.items()]
        with ProcessPoolExecutor(int(os.environ.get("PEKERJA", 4))) as pool:
            tracks = dict(pool.map(fit, sorted(jobs, key=lambda j: -len(j[5]))))
        bones = ch.bones()
        names += [q[0] for q in bones]
    v, m, _, dens, f, j, w = cap(head, style.cover, levels=1)
    parts = [dict(kind="helai", V=V, N=N, F=F, shade=shade, names=names, J=J, W=W), dict(kind="kulit", V=v, N=m, dens=dens, F=f, names=file.names, J=j, W=w)]
    os.makedirs(os.path.join(HERE, "sederhana"), exist_ok=True)
    out = os.path.join(HERE, "sederhana", f"_coba_{body}_{code}.glb" if shape_only else f"{base}_{code}.glb")
    berkas.add(file, out, parts, style.colour, bones, simple=True, tracks=tracks)
    print(code, body, "rambut", len(F), "segitiga, petak %.1f mm, kulit" % (cell * 1000), len(f), "segitiga, tulang", len(bones), "%.1f MB" % (os.path.getsize(out) / 1e6), flush=True)


if __name__ == "__main__":
    bodies = sys.argv[sys.argv.index("--badan") + 1].split(",") if "--badan" in sys.argv else ("semi", "polos")
    for c in [a for a in sys.argv[1:] if a in STYLES] or STYLES:
        for b in bodies:
            build(c, b, "--bentuk" in sys.argv)
