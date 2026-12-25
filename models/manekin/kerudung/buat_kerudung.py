"""
Builds the headscarves:  python buat_kerudung.py [K1 K3 ...] [--badan semi,polos] [--bentuk] [--detail | --sederhana]
Reads ../<body>_wanita.glb and writes semi_wanita_<code>.glb (detailed) and sederhana/<body>_wanita_<code>.glb here.
With --bentuk only the shape, without the swing, goes to _coba_<code>.glb.
"""

import os
import sys
import tempfile
import zlib
from concurrent.futures import ProcessPoolExecutor, as_completed

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "rambut"), os.path.join(HERE, "..")]
import ayun
import berkas
import glb
import kain
from helai import Head, smooth
from model import SCARVES

NAMES = ["Hips", "Spine", "Spine1", "Spine2", "Neck", "Head", "LeftShoulder", "RightShoulder"]  # what the cloth on the neck and the shoulders follows
CHAINS = 30
WORKERS = int(os.environ.get("PEKERJA", 6))  # clips at the same time
START = 0.085  # length along the cloth from the upper edge where it begins to hang by itself


def weave(kind, n=512):
    """Normal texture that repeats without a seam."""
    rng = np.random.default_rng(4)
    y, x = np.mgrid[:n, :n] / n * 2 * np.pi
    if kind == "kusut":  # the fine lengthwise crinkles of viscose
        h = 1.0 * gaussian_filter(rng.normal(0, 1, (n, n)), (26, 2.4), mode="wrap") * 20 + 5 * gaussian_filter(rng.normal(0, 1, (n, n)), (10, 5), mode="wrap")
        h += 0.10 * (np.sin(128 * x) + np.sin(128 * y))
    elif kind == "voal":
        h = 0.35 * (np.sin(128 * x) * np.sign(np.sin(64 * y)) + np.sin(128 * y))
    elif kind == "satin":
        h = 0.12 * np.sin(64 * (x + 2 * y)) + 3 * gaussian_filter(rng.normal(0, 1, (n, n)), (12, 12), mode="wrap")
    else:  # knitted: small ribs
        h = 0.45 * np.abs(np.sin(48 * x)) + 0.12 * np.sin(96 * y + 2 * np.sin(48 * x))
    g = [(np.roll(h, -1, a) - np.roll(h, 1, a)) / 2 for a in (1, 0)]
    N = np.stack([-g[0], g[1], np.ones_like(h) * 1.0], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    return berkas.png(N * 127.5 + 127.5)


def follow(file, V, soft=0.012):
    """Weights of the cloth on the neck and the shoulders: a wide average of the skin near it."""
    ids = [file.names.index(n) for n in NAMES]
    low = file.V[:, 2] > file.V[:, 2].max() - 0.75
    W = np.zeros((low.sum(), len(ids)))
    J, w = file.J[low], file.W[low]
    for k, i in enumerate(ids):
        W[:, k] = (w * (J == i)).sum(1)
    d, i = cKDTree(file.V[low]).query(V, k=60)
    q = 1 / (d + soft) ** 2
    out = (q[..., None] * W[i]).sum(1)
    out[:, NAMES.index("Spine2")] += 1e-6  # next to the arms the cloth belongs to the chest
    return out / out.sum(1, keepdims=True)


def four(full):
    J = np.argsort(-full, 1)[:, :5]
    W = np.take_along_axis(full, J, 1)
    J, W = J[:, :4], np.maximum(W[:, :4] - W[:, 4:], 0)  # a bone fades out before it is dropped, or the cloth tears between two points
    W /= W.sum(1, keepdims=True)
    J[W == 0] = 0
    return J, W


def grade(file, ch, clip, G, hair):
    """How good a clip came out, 1 is what the test allows: the deepest point under the skin (8 mm) or the hardest jerk (0.12 m), whichever is worse."""
    V, J, W = hair
    M = file.play(clip, ayun.FPS)
    A = M[:, file.names.index(ch.parent)]
    skin = ayun.Skin(ayun.Body(file, ch.X[..., 2].min() - 0.35), M, True)
    deep, at = 0, []
    for t in range(len(M) - 1):
        Q = G[t].reshape(ch.c, ch.k, 3, 3) @ np.linalg.inv(ch.axes)
        x = np.concatenate([np.zeros((ch.c, 1, 3)), np.cumsum(np.einsum("cjab,cjb->cja", Q, ch.seg), 1)], 1) + (ch.X[:, 0] @ A[t, :3, :3].T + A[t, :3, 3])[:, None]
        B = np.concatenate([A[t, None, :3, :3], Q.reshape(-1, 3, 3)])
        o = np.concatenate([A[t, None, :3, 3], (x[:, :-1] - np.einsum("cjab,cjb->cja", Q, ch.X[:, :-1])).reshape(-1, 3)])
        y = (W[..., None] * (np.einsum("nkab,nb->nka", B[J], V) + o[J])).sum(1)
        tree, P, N = skin[t]
        d, i = tree.query(y, k=3, distance_upper_bound=0.05)
        i = np.minimum(i, len(P) - 1)
        deep = max(deep, -np.where(np.isfinite(d), ((y[:, None] - P[i]) * N[i]).sum(-1), 1).max(1).min())
        at.append(x)
    a = np.diff(np.concatenate([at, at[:3]]), 2, axis=0)
    jerk = np.sqrt(np.maximum(-(a[1:] * a[:-1]).sum(-1), 0)).max()
    return max(deep / 0.008, jerk / 0.12)


def move(job):
    base, X, stiff, side, thick, hair, clip = job
    ch = ayun.Chains(X, None, None, stiff, side, True, "Spine2", "Kerudung")
    file, best = glb.File(os.path.join(HERE, "..", base + ".glb")), None
    for more in (1, 0.8, 1.2, 0.6):  # which side of an arm a tail falls on is chance: when it went wrong, a slightly thicker or thinner cloth falls another way
        out = ayun.swing(file, ch, clip, thick * more, hair)
        bad = grade(file, ch, clip, out[0], hair)
        if best is None or bad < best[0]:
            best = bad, out
        if bad < 0.95:
            break
    return clip, *best[1]


def chains(style, k):
    """Chains of bones all round, from the shoulders to the hem, in the middle of the folds."""
    phi0, D, step = style.sheet
    a = np.arange(CHAINS) * 360 / CHAINS - 180
    L = kain.around(style.HEM, a)
    s = START + (L - START)[:, None] * np.linspace(0, 1, k + 1)[None]
    X = kain.lookup(D, (a[:, None] + 180) / 360 * len(phi0) + 0 * s, s / step)
    stiff = np.interp(np.linspace(0, 1, k), (0, 0.3, 1), (0.05, 0.012, 0.004))
    return ayun.Chains(X, None, None, stiff, 0.8, True, "Spine2", "Kerudung")


def hanging(style, p):
    """Chain and node number of every point of the drape p."""
    return (p["phi"] + 180) / 360 * CHAINS, (p["along"] - START) / np.maximum(p["length"] - START, 0.01) * style.POINTS


def swings(code, body, file, style, ch, only):
    """World turns of the bones in every clip. Kept in the temp folder: the detailed and the simple scarf of one mannequin share them."""
    pieces = [style.build(np.random.default_rng(int(code[1:])), 84, 30, (64, 20))[0]] + ([style.build(np.random.default_rng(int(code[1:])))[0]] if body == "semi" else [])
    V, J, W = [], [], []
    for p in pieces:
        on = np.nonzero(p["along"] > START + 0.01)[0]
        pick = np.random.default_rng(1).choice(on, min(14000 // len(pieces), len(on)), replace=False)
        a, t = hanging(style, p)
        ch.across, ch.down = (lambda _: a[pick]), (lambda _: t[pick])
        j, w = ch.weights(p["V"][pick])
        V.append(p["V"][pick]), J.append(j), W.append(w)
    mix = np.random.default_rng(2).permutation(sum(map(len, V)))  # ayun.settle begins with the first ones
    hair = tuple(np.concatenate(q)[mix] for q in (V, J, W))
    clips = sorted(file.clips, key=lambda c: -max(file.get(s["input"])[-1] for s in file.clips[c]["samplers"]))
    clips = [c for c in clips if not only or c in only]
    key = zlib.crc32(b"".join([open(ayun.__file__, "rb").read(), file.V.tobytes(), ch.X.tobytes(), hair[0].tobytes(), ch.stiff.tobytes()]))
    store = os.path.join(tempfile.gettempdir(), "manekin", "ayun_%s_%s_%08x_%%s.npz" % (code, body, key))
    os.makedirs(os.path.dirname(store), exist_ok=True)
    thick = np.full(ch.X.shape[:2], 0.011)
    with ProcessPoolExecutor(WORKERS) as pool:
        for done in as_completed([pool.submit(move, (f"{body}_wanita", ch.X, ch.stiff, ch.side, thick, hair, c)) for c in clips if not os.path.exists(store % c)]):
            c, G, R, _ = done.result()
            np.savez(store % c, tulang=G.astype(np.float32), dada=R)
    out = {}
    for c in clips:
        with np.load(store % c) as d:
            out[c] = d["tulang"].astype(float), d["dada"]
    return out


def build(code, body="semi", simple=False, shape_only=False, only=None):
    base = f"{body}_wanita"
    file = glb.File(os.path.join(HERE, "..", base + ".glb"))
    head = Head(file, "wanita", ears=body != "polos")
    style = SCARVES[code](head)
    rng = np.random.default_rng(int(code[1:]))
    parts = style.build(rng, 84, 30, (64, 20)) if simple else style.build(rng)
    names, bones, moves = list(NAMES), (), None
    k = style.POINTS
    hang = k > 0 and not shape_only
    if hang:
        ch = chains(style, k)
        bones = ch.bones()
        names += [b[0] for b in bones]
    for p in parts:
        full = np.zeros((len(p["V"]), len(names)))
        full[:, :len(NAMES)] = follow(file, p["V"])
        if not p["drape"]:  # the hood goes with the head; only its lower end gives way to the neck
            z = head.top - p["V"][:, 2]
            h = smooth((z - 0.17) / 0.07) * np.maximum(smooth((p["V"][:, 1] + 0.10) / 0.06), smooth((z - 0.218) / 0.020))
            full[:, :len(NAMES)] *= h[:, None]
            full[:, NAMES.index("Head")] += 1 - h
        elif hang:
            a, t = hanging(style, p)
            ch.across, ch.down = (lambda V: a), (lambda V: t)
            J, W = ch.weights(p["V"])
            for q in range(4):
                np.add.at(full, (np.arange(len(J)), np.where(J[:, q] > 0, len(NAMES) + J[:, q] - 1, 0)), np.where(J[:, q] > 0, W[:, q], 0))
            free = np.where(J > 0, W, 0).sum(1)
            full[:, :len(NAMES)] *= 1 - free[:, None]
        p["J"], p["W"] = four(full)
        p["names"], p["tint"] = names, style.tint(p["V"], p["kind"])
    if hang:
        done = swings(code, body, file, style, ch, only)
        axes = glb.C.T @ np.linalg.inv(file.bind[file.names.index("Spine2")])[:3, :3]
        moves = {c: (G, R @ axes) for c, (G, R) in done.items()}
    cloth = [("kain", dict(name="Kerudung_Kain", doubleSided=True, pbrMetallicRoughness=dict(baseColorFactor=[*style.colour, 1], metallicFactor=0, roughnessFactor=style.rough)), None if simple else weave(style.weave), 0.6)]
    if style.inner:
        cloth.append(("ciput", dict(name="Kerudung_Ciput", doubleSided=True, pbrMetallicRoughness=dict(baseColorFactor=[*(0.72 * np.array(style.colour)), 1], metallicFactor=0, roughnessFactor=0.9)), None if simple else weave("rajut"), 0.5))
    for p in parts:
        p["uv"] = p["uv"] * 12  # one piece of the texture is about 8 cm of cloth
    if simple:
        os.makedirs(os.path.join(HERE, "sederhana"), exist_ok=True)
    out = os.path.join(HERE, "sederhana" if simple and not (shape_only or only) else "", (f"_coba_{body}_{code}.glb" if simple else f"_coba_{code}.glb") if shape_only or only else f"{base}_{code}.glb")
    berkas.add(file, out, parts, style.colour, bones, moves, simple=simple, cloth=cloth)
    print(code, body, "sederhana" if simple else "detail", sum(len(p["F"]) for p in parts), "segitiga, tulang", len(bones), "%.1f MB" % (os.path.getsize(out) / 1e6), flush=True)


if __name__ == "__main__":
    bodies = sys.argv[sys.argv.index("--badan") + 1].split(",") if "--badan" in sys.argv else ("semi", "polos")
    only = sys.argv[sys.argv.index("--klip") + 1].split(",") if "--klip" in sys.argv else None  # a trial with a few clips, to _coba_<code>.glb
    for c in [a for a in sys.argv[1:] if a in SCARVES] or SCARVES:
        if "--sederhana" not in sys.argv:
            build(c, shape_only="--bentuk" in sys.argv, only=only)
        if "--detail" not in sys.argv:
            for b in bodies:
                build(c, b, True, "--bentuk" in sys.argv, only)
