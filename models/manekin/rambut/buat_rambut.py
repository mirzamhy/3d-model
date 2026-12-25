"""
Builds the hair on the mannequins:  python buat_rambut.py [P3 W2 ...]
With --bentuk only the shape, without the swing, goes to _coba_<code>.glb: quick, for trying things out.
Reads ../semi_<gender>.glb and writes semi_<gender>_<code>.glb here: the same mannequin and clips with hair on it.
"""

import os
import sys
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import ayun
import berkas
import glb
from gaya import STYLES
from helai import Head, cap, smooth, strips


def move(job):
    base, X, stiff, side, thick, hair, clip = job
    return clip, *ayun.swing(glb.File(os.path.join(HERE, "..", base + ".glb")), ayun.Chains(X, None, None, stiff, side), clip, thick, hair)


def on_neck(file, head, V):
    """Hair that lies on the neck goes with the skin under it when the neck bends: names of the joints, joints and weights."""
    n = len(V)
    far, near = cKDTree(file.V).query(V, k=8)
    share = 1 / (far + 0.004) ** 2
    share /= share.sum(1, keepdims=True)
    full = np.zeros((n, len(file.names)))
    for q in range(8):
        np.add.at(full, (np.arange(n)[:, None], file.J[near[:, q]]), share[:, q, None] * file.W[near[:, q]])
    head_only = V[:, 1] < head.c[1]
    full[head_only] = 0
    full[head_only, file.names.index("Head")] = 1
    J = np.argsort(-full, 1)[:, :4]
    W = np.take_along_axis(full, J, 1)
    W[W < 0.01] = 0
    W /= W.sum(1, keepdims=True)
    J[W == 0] = 0
    return list(file.names), J, W


def build(code, shape_only=False):
    base, kind = STYLES[code]
    file = glb.File(os.path.join(HERE, "..", base + ".glb"))
    head = Head(file, base.split("_")[1])
    style = kind(head)
    rng = np.random.default_rng(int(code[1:]) * 7 + ord(code[0]))
    parts, n = [], 0
    V, N, uv, F, shade = [], [], [], [], []
    layers = style.layers(rng)
    hangs = []  # which points belong to hair that hangs
    for q in layers:
        v, m, t, f, strand, s = strips(q["P"], q["U"], q["width"], q["column"], rng, **{k: q[k] for k in ("roll", "bow", "lean", "taper") if k in q})
        dark = 0.42 + 0.58 * np.clip(q["layer"][strand], 0, 1)  # hair underneath and at the roots gets less light
        V, N, uv, F = V + [v], N + [m], uv + [t], F + [f + n]
        shade.append(q["tone"][strand] * (dark + (1 - dark) * 0.5 * smooth(s / 0.5)) * (0.7 + 0.3 * smooth(s / 0.3)))
        n += len(v)
        hangs.append(np.full(len(v), q.get("tail", style.hang)))
    V, N, uv, F = map(np.concatenate, (V, N, uv, F))
    hangs = np.concatenate(hangs)
    shade = np.minimum(np.concatenate(shade), 1)
    v, m, t, dens, f, j, w = cap(head, style.cover)
    solid = f[dens[f].min(1) > 0.93]  # under thick hair the scalp is closed, so no skin shines through
    ids, solid = np.unique(solid, return_inverse=True)
    V, N, uv = np.concatenate([V, v[ids] + 0.0002 * m[ids]]), np.concatenate([N, m[ids]]), np.concatenate([uv, np.full((len(ids), 2), 0.003)])
    F, shade, n = np.concatenate([F, solid.reshape(-1, 3) + n]), np.concatenate([shade, np.full(len(ids), 0.30)]), n + len(ids)
    if hasattr(style, "solid"):
        v2, m2, f2 = style.solid()
        V, N, uv = np.concatenate([V, v2]), np.concatenate([N, m2]), np.concatenate([uv, np.full((len(v2), 2), 0.003)])
        F, shade, n = np.concatenate([F, f2 + n]), np.concatenate([shade, np.full(len(v2), 0.22)]), n + len(v2)
    names, J, W, bones, moves = ["Head"], np.zeros((n, 4), int), np.tile((1.0, 0, 0, 0), (n, 1)), (), None
    if style.nape:
        names, J, W = on_neck(file, head, V)
    if getattr(style, "chains", None) and not shape_only:
        ch = style.chains(np.concatenate([q["P"] for q in layers if q.get("tail", style.hang)]))
        thick = ayun.thickness(file, ch, np.concatenate([q["P"].reshape(-1, 3) for q in layers if q.get("tail", style.hang)]))
        print(code, "tebal (mm)", (thick.mean(0) * 1000).round(1))
        a, b = ch.weights(V[:len(hangs)][hangs])
        on = np.nonzero(hangs)[0]
        J[on], W[on] = a, b
        bones = ch.bones()
        pick = rng.choice(on, 3500, replace=False)
        hair = V[pick], J[pick], W[pick]
        names += [q[0] for q in bones]
        clips = sorted(file.clips, key=lambda c: -max(file.get(s["input"])[-1] for s in file.clips[c]["samplers"]))
        with ProcessPoolExecutor(4) as pool:
            done = list(pool.map(move, [(base, ch.X, ch.stiff, ch.side, thick, hair, c) for c in clips]))
        axes = glb.C.T @ np.linalg.inv(file.bind[file.names.index("Head")])[:3, :3]
        moves = {c: (G, R @ axes) for c, G, R, _ in done}
        print(code, "tulang", len(bones), "sambungan sebelum dirapikan (mm):", {c: round(g * 1000, 1) for c, _, _, g in done if g > 0.002})
    parts.append(dict(kind="helai", V=V, N=N, uv=uv, F=F, shade=shade, names=names, J=J, W=W))
    parts.append(dict(kind="kulit", V=v, N=m, uv=t, dens=dens, F=f, names=file.names, J=j, W=w))
    out = os.path.join(HERE, f"_coba_{code}.glb" if shape_only else f"{base}_{code}.glb")
    berkas.add(file, out, parts, style.colour, bones, moves)
    print(code, "helai", len(F), "segitiga, kulit", len(f), "segitiga, %.1f MB" % (os.path.getsize(out) / 1e6))


if __name__ == "__main__":
    for c in [a for a in sys.argv[1:] if a in STYLES] or STYLES:
        build(c, "--bentuk" in sys.argv)
