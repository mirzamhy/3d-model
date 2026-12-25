"""
Tests the finished headscarves:  python uji_kerudung.py [K1 semi/K1 polos/K3 ...] [--sederhana] [--langkah 1]
K1 is the detailed file, semi/K1 and polos/K1 the simple ones. Reads each .glb back and checks: the mannequin is untouched, the cloth
stays out of the body and off the floor in every clip, clips close, it does not shake, the face stays free. Writes hasil_uji_kerudung.json.
"""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "rambut"), os.path.join(HERE, "..")]
import glb
from glb import C
from uji_rambut import DEEP, LOOP, HairFile, pose, shake

SHARE = 1.0  # percent of the points deeper than 3 mm
CRUSHED = 2.0  # percent of the edges that fold more than 100 degrees further than at rest; the crumpled first K3 had 2.2 with its arms up
CODES = ("K1", "K2", "K3", "K4", "K5")
NAMES = {**{c: "semi_wanita" for c in CODES}, **{f"{b}/{c}": b + "_wanita" for b in ("semi", "polos") for c in CODES}}


def path_of(code):
    return os.path.join(HERE, "sederhana", f"{NAMES[code]}_{code.split('/')[1]}.glb") if "/" in code else os.path.join(HERE, f"{NAMES[code]}_{code}.glb")


class ScarfFile(HairFile):
    """All pieces of the scarf together."""

    def __init__(self, path):
        super().__init__(path)
        d = self.doc
        to = np.array([self.joints.index(j) for j in d["skins"][1]["joints"]])
        V, N, F, J, W, n = [], [], [], [], [], 0
        for p in d["meshes"][1]["primitives"]:
            at = p["attributes"]
            V.append(self.get(at["POSITION"]).astype(float) @ C)
            N.append(self.get(at["NORMAL"]).astype(float) @ C)
            F.append(self.get(p["indices"]).reshape(-1, 3).astype(int) + n)
            J.append(to[self.get(at["JOINTS_0"]).astype(int)])
            W.append(self.get(at["WEIGHTS_0"]).astype(float))
            n += len(V[-1])
        self.V, self.N, self.F, self.J, self.W = map(np.concatenate, (V, N, F, J, W))


def pairs(V, F):
    """Triangles that share an edge."""
    w = np.unique(np.round(V, 5), axis=0, return_inverse=True)[1].ravel()[F]
    e = np.sort(np.concatenate([w[:, [0, 1]], w[:, [1, 2]], w[:, [2, 0]]]), 1)
    key, f = e[:, 0].astype(np.int64) * len(V) + e[:, 1], np.tile(np.arange(len(F)), 3)
    o = np.argsort(key, kind="stable")
    m = np.nonzero(np.diff(key[o]) == 0)[0]
    return np.stack([f[o[m]], f[o[m + 1]]], 1)


def between(X, F, p):
    """Angle between those triangles, in degrees."""
    n = np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    return np.degrees(np.arccos(np.clip((n[p[:, 0]] * n[p[:, 1]]).sum(1), -1, 1)))


def job(a):
    code, clip, every = a
    f = ScarfFile(path_of(code))
    M, b = f.play(clip, 30), f.body
    pick = np.arange(0, len(f.V), max(1, len(f.V) // 14000))
    low = b["V"][:, 2] > f.V[:, 2].min() - 0.35
    bV, bN, bJ, bW = (b[k][low] for k in "VNJW")
    V, J, W = f.V[pick], f.J[pick], f.W[pick]
    deep, share, floor, when, part = 0, 0, 9, 0, ""
    for t in range(0, len(M), every):
        X = pose(M[t], V, None, J, W)
        P, N = pose(M[t], bV, bN, bJ, bW)
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        d, i = cKDTree(P, balanced_tree=False, compact_nodes=False).query(X, k=3, distance_upper_bound=0.05)
        i = np.minimum(i, len(P) - 1)
        s = np.where(np.isfinite(d), ((X[:, None] - P[i]) * N[i]).sum(-1), 1).max(1)
        if -s.min() > deep:
            deep, when = -s.min(), t
            part = f.names[bJ[i[s.argmin(), 0]][bW[i[s.argmin(), 0]].argmax()]]
        share = max(share, (s < -0.003).mean())
        floor = min(floor, X[:, 2].min())
    crushed = 0
    if len(f.F) < 20000:  # the simple files hang from the same bones and are quicker to look at
        p = pairs(f.V, f.F)
        rest = between(f.V, f.F, p)
        crushed = max(((between(pose(M[t], f.V, None, f.J, f.W), f.F, p) - rest) > 100).mean() for t in range(0, len(M), 3))
    tips = pick[:: max(1, len(pick) // 500)]
    path = np.array([pose(m, f.V[tips], None, f.J[tips], f.W[tips]) for m in M])
    skin = np.arange(0, len(b["V"]), 40)
    own = np.array([pose(m, b["V"][skin], None, b["J"][skin], b["W"][skin]) for m in M])
    out = dict(remuk=crushed * 100, tembus=deep * 1000, frame=int(when), bagian=part, persen=share * 100, lantai=floor * 1000, sambungan=np.linalg.norm(path[-1] - path[0], axis=1).max() * 1000, getar=shake(path) * 1000, getar_tubuh=shake(own) * 1000)
    return code, clip, {k: round(float(v), 2) if not isinstance(v, (str, int)) else v for k, v in out.items()}


def still(code):
    f = ScarfFile(path_of(code))
    o = glb.File(os.path.join(HERE, "..", NAMES[code] + ".glb"))
    bad = []
    if not (np.array_equal(o.V, f.body["V"]) and np.array_equal(o.F, f.body["F"]) and np.array_equal(o.W, f.body["W"]) and set(o.clips) == set(f.clips)):
        bad.append("manekin berubah")
    if not np.isfinite(f.V).all() or not np.isfinite(f.N).all() or np.abs(np.linalg.norm(f.N, axis=1) - 1).max() > 0.01 or np.abs(f.W.sum(1) - 1).max() > 1e-4 or f.F.max() >= len(f.V):
        bad.append("data rusak")
    if any(((f.J[:, a] == f.J[:, b]) & (f.W[:, a] > 0) & (f.W[:, b] > 0)).any() for a in range(4) for b in range(a)):
        bad.append("tulang dobel di satu titik")
    h = o.V[:, 2].max() - f.V[:, 2]
    face = (np.abs(f.V[:, 0]) < 0.045) & (f.V[:, 1] < -0.09) & (h > 0.070) & (h < 0.195)
    if face.any():
        bad.append("menutup wajah: %d titik" % face.sum())
    return code, bad, dict(titik=len(f.V), segitiga=len(f.F), tulang_kerudung=len(f.joints) - len(o.joints), MB=round(os.path.getsize(path_of(code)) / 1e6, 1))


def main():
    every = int(sys.argv[sys.argv.index("--langkah") + 1]) if "--langkah" in sys.argv else 1
    codes = [a for a in sys.argv[1:] if a in NAMES] or [c for c in NAMES if ("/" in c) == ("--sederhana" in sys.argv)]
    clips = [k["nama"] for k in json.load(open(os.path.join(HERE, "..", "gerakan.json"), encoding="utf8"))["klip"]]
    path, result, wrong = os.path.join(HERE, "hasil_uji_kerudung.json"), {}, 0
    with ProcessPoolExecutor(8) as pool:
        rest, runs = pool.map(still, codes), pool.map(job, [(c, k, every) for k in reversed(clips) for c in codes])
        for c, bad, o in rest:
            result[c] = dict(berkas=o, masalah=bad, gerakan={})
            wrong += len(bad)
            print(c, o, bad or "baik")
        runs = list(runs)
        limit = max(o["getar_tubuh"] for _, _, o in runs)
        for c, k, o in runs:
            say = [t for t, no in (("tembus", o["tembus"] > DEEP), ("persen", o["persen"] > SHARE), ("lantai", o["lantai"] < 0), ("sambungan", o["sambungan"] > LOOP), ("getar", o["getar"] > limit), ("remuk", o["remuk"] > CRUSHED)) if no]
            result[c]["gerakan"][k] = dict(o, masalah=say)
            wrong += len(say)
            print(c, "%-13s" % k, o, "<<< " + ", ".join(say) if say else "")
    before = json.load(open(path, encoding="utf8")) if os.path.exists(path) else {}
    json.dump({c: {**before, **result}[c] for c in NAMES if c in {**before, **result}}, open(path, "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print("masalah:", wrong)
    return wrong


if __name__ == "__main__":
    sys.exit(bool(main()))
