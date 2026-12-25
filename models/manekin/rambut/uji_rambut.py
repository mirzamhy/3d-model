"""
Tests the finished hair files:  python uji_rambut.py [W6 ...] [--langkah 1]
The simple hair is named by its mannequin and code:  python uji_rambut.py semi/W6 polos/W6 ...  or --sederhana for all of it.
Reads each .glb back and checks: the mannequin is untouched, the hair stays out of the body and off the floor in every clip
(hair that swings: 60 poses per second and points of its whole surface, the edges of the strips too),
clips close, no jerks, no hair over the face, no broken weights. Writes hasil_uji_rambut.json.
"""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import glb
from glb import C

glb.WIDTH["VEC2"] = 2
NAMES = {c: "semi_pria" if c[0] == "P" else "semi_wanita" for c in ("P3", "P7", "P8", "P11", "P12", "P14", "W2", "W6", "W7", "W11", "W12", "W15", "W18", "W19", "W20", "W21")}
CODES = tuple(NAMES)
NAMES.update({f"{b}/{c}": NAMES[c].replace("semi", b) for b in ("semi", "polos") for c in CODES})
DEEP, SHARE, LOOP, BEND = 8.0, 0.1, 1.0, 50.0  # mm inside the skin, % of points deeper than 3 mm, mm, degrees more than at rest from one bone of a lock to the next
# shaking (getar) is measured against the mannequin's own body: hair may not shake harder than the body does in its liveliest clip


def path_of(code):
    return os.path.join(HERE, "sederhana", f"{NAMES[code]}_{code.split('/')[1]}.glb") if "/" in code else os.path.join(HERE, f"{NAMES[code]}_{code}.glb")


class HairFile(glb.File):
    """The mannequin's joints and the hair bones together, with the hair as the mesh."""

    def __init__(self, path):
        super().__init__(path)
        d = self.doc
        self.body = dict(V=self.V, N=self.N, F=self.F, J=self.J, W=self.W)
        s = d["skins"][1]
        own = [j for j in s["joints"] if j not in self.joints]
        bind = np.swapaxes(self.get(s["inverseBindMatrices"]).reshape(-1, 4, 4), 1, 2).astype(float)
        self.bind = np.concatenate([self.bind, bind[[s["joints"].index(j) for j in own]].reshape(-1, 4, 4)])
        self.joints = self.joints + own
        self.names = [d["nodes"][j]["name"] for j in self.joints]
        above = {k: i for i, q in enumerate(d["nodes"]) for k in q.get("children", [])}
        self.parent = [self.joints.index(above[j]) if above.get(j) in self.joints else -1 for j in self.joints]
        to = np.array([self.joints.index(j) for j in s["joints"]])
        p = d["meshes"][1]["primitives"][0]
        at = p["attributes"]
        self.V, self.N = (self.get(at[k]).astype(float) @ C for k in ("POSITION", "NORMAL"))
        self.F, self.J, self.W = self.get(p["indices"]).reshape(-1, 3).astype(int), to[self.get(at["JOINTS_0"]).astype(int)], self.get(at["WEIGHTS_0"]).astype(float)
        self.uv = self.get(at["TEXCOORD_0"]) if "TEXCOORD_0" in at else None


def pose(M, V, N, J, W):
    m = np.einsum("nk,nkab->nab", W, M[J])
    X = np.einsum("nab,nb->na", m[:, :, :3], V) + m[:, :, 3]
    return (X, np.einsum("nab,nb->na", m[:, :, :3], N)) if N is not None else X


def shake(path):
    """Acceleration that turns straight back on the next frame, m per frame squared: shaking, not swinging."""
    a = np.diff(path, 2, axis=0)
    return np.sqrt(np.maximum(-(a[1:] * a[:-1]).sum(2), 0)).max()


def fold(f, M):
    """Sharpest fold in a lock, degrees more than at rest, and its frame."""
    pairs = [(f.parent[i], i) for i, n in enumerate(f.names) if n.startswith("Rambut_") and f.names[f.parent[i]].startswith("Rambut_")]
    if not pairs:
        return 0.0, 0
    a, b = np.array(pairs).T
    along = np.linalg.inv(f.bind)[:, :3, 1] @ C  # the second axis of a bone points along it
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    d = np.einsum("tjab,jb->tja", M[..., :3, :3], along)
    turn = lambda x, y: np.degrees(np.arccos(np.clip((x * y).sum(-1), -1, 1)))
    more = turn(d[:, a], d[:, b]) - turn(along[a], along[b])
    return more.max(), more.max(1).argmax()


def job(a):
    code, clip, every = a
    f = HairFile(path_of(code))
    M, b = f.play(clip, 30), f.body
    head = f.names.index("Head")
    swings = np.nonzero(((f.J != head) & np.isin(f.J, [i for i, q in enumerate(f.names) if q.startswith("Rambut_")]) & (f.W > 0.01)).any(1))[0]
    fast = f.play(clip, 60) if len(swings) else M  # an arm crosses a lock between two poses of 30 per second
    if len(swings):  # its whole surface, but for what already lies on the skin at rest: the closest points and as many from everywhere
        _, i = cKDTree(b["V"]).query(f.V[swings], k=3)
        gap = ((f.V[swings][:, None] - b["V"][i]) * b["N"][i]).sum(-1).max(1)
        swings, gap = swings[gap > 0.001], gap[gap > 0.001]
        pick = np.union1d(swings[np.argsort(gap)[:5000]], np.random.default_rng(1).permutation(swings)[:7000])
    elif f.uv is None:  # simple hair: its whole surface, but for the rim that already ends in the skin at rest
        _, i = cKDTree(b["V"]).query(f.V, k=3)
        pick = np.nonzero(((f.V[:, None] - b["V"][i]) * b["N"][i]).sum(-1).max(1) > 0.0015)[0]
    else:
        pick = np.arange(1, len(f.V), 3)[::2]  # the middle line of the strips
        pick = pick[(f.uv[pick, 0] > 0.01)]
    free = f.J[pick] != head
    free = (f.W[pick] * free).sum(1) > 0.01
    if not free.any():  # hair fixed to the head: only the neck and the shoulders can come up against it, and they move slowly
        every = max(every, 4)
    low = b["V"][:, 2] > f.V[:, 2].min() - 0.25
    bV, bN, bJ, bW = (b[k][low] for k in "VNJW")
    V, J, W = f.V[pick], f.J[pick], f.W[pick]
    deep, share, floor, when, path = 0, 0, 9, 0, []
    part = ""
    for t in range(0, len(fast), every):
        X = pose(fast[t], V, None, J, W)
        P, N = pose(fast[t], bV, bN, bJ, bW)
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        d, i = cKDTree(P, balanced_tree=False, compact_nodes=False).query(X, k=3, distance_upper_bound=0.05)
        i = np.minimum(i, len(P) - 1)
        s = np.where(np.isfinite(d), ((X[:, None] - P[i]) * N[i]).sum(-1), 1).max(1)  # inside only if all three say so
        if -s.min() > deep:
            deep, when = -s.min(), t / (len(fast) - 1) * (len(M) - 1)
            part = f.names[bJ[i[s.argmin(), 0]][bW[i[s.argmin(), 0]].argmax()]]
        share = max(share, (s < -0.003).mean())
        floor = min(floor, X[:, 2].min())
    tips = pick[free][:: max(1, free.sum() // 400)] if free.any() else pick[:: len(pick) // 200]
    path = np.array([pose(m, f.V[tips], None, f.J[tips], f.W[tips]) for m in M])
    skin = np.arange(0, len(b["V"]), 40)
    own = np.array([pose(m, b["V"][skin], None, b["J"][skin], b["W"][skin]) for m in M])
    out = dict(tembus=deep * 1000, frame=round(when, 1), bagian=part, persen=share * 100, lantai=floor * 1000, sambungan=np.linalg.norm(path[-1] - path[0], axis=1).max() * 1000, tekuk=fold(f, M)[0], getar=shake(path) * 1000, getar_tubuh=shake(own) * 1000)
    return code, clip, {k: round(float(v), 2) if not isinstance(v, (str, int)) else v for k, v in out.items()}


def still(code):
    """What does not depend on a clip."""
    f = HairFile(path_of(code))
    o = glb.File(os.path.join(HERE, "..", NAMES[code] + ".glb"))
    bad = []
    if not (np.array_equal(o.V, f.body["V"]) and np.array_equal(o.F, f.body["F"]) and np.array_equal(o.W, f.body["W"]) and set(o.clips) == set(f.clips)):
        bad.append("manekin berubah")
    if not np.isfinite(f.V).all() or not np.isfinite(f.N).all() or np.abs(np.linalg.norm(f.N, axis=1) - 1).max() > 0.01 or np.abs(f.W.sum(1) - 1).max() > 1e-4 or f.F.max() >= len(f.V):
        bad.append("data rusak")
    pairs = [(a, b) for a in range(4) for b in range(a)]
    if any(((f.J[:, a] == f.J[:, b]) & (f.W[:, a] > 0) & (f.W[:, b] > 0)).any() for a, b in pairs):
        bad.append("tulang dobel di satu titik")
    top = o.V[:, 2].max()
    eyes = (np.abs(f.V[:, 0]) < 0.045) & (f.V[:, 1] < -0.09) & (f.V[:, 2] < top - 0.118) & (f.V[:, 2] > top - 0.225)  # down to the chin; hair may lie on the chest
    if eyes.any():
        bad.append("menutup wajah: %d titik" % eyes.sum())
    return code, bad, dict(titik=len(f.V), segitiga=len(f.F), tulang_rambut=len(f.joints) - len(o.joints), MB=round(os.path.getsize(path_of(code)) / 1e6, 1))


def main():
    every = int(sys.argv[sys.argv.index("--langkah") + 1]) if "--langkah" in sys.argv else 1
    codes = [a for a in sys.argv[1:] if a in NAMES] or [c for c in NAMES if ("/" in c) == ("--sederhana" in sys.argv)]
    clips = [k["nama"] for k in json.load(open(os.path.join(HERE, "..", "gerakan.json"), encoding="utf8"))["klip"]]
    path = os.path.join(HERE, "hasil_uji_rambut.json")
    result = {}
    wrong = 0
    with ProcessPoolExecutor(int(os.environ.get("PEKERJA", 6))) as pool:
        rest, runs = pool.map(still, codes), pool.map(job, [(c, k, every) for k in reversed(clips) for c in codes])
        for c, bad, o in rest:
            result[c] = dict(berkas=o, masalah=bad, gerakan={})
            wrong += len(bad)
            print(c, o, bad or "baik")
        runs = list(runs)
        limit = max(o["getar_tubuh"] for _, _, o in runs)
        print("batas getar dari tubuh: %.1f" % limit)
        for c, k, o in runs:
            say = [t for t, no in (("tembus", o["tembus"] > DEEP), ("persen", o["persen"] > SHARE), ("lantai", o["lantai"] < 0), ("sambungan", o["sambungan"] > LOOP), ("tekuk", o["tekuk"] > BEND), ("getar", o["getar"] > limit)) if no]
            result[c]["gerakan"][k] = dict(o, masalah=say)
            wrong += len(say)
            print(c, "%-13s" % k, o, "<<< " + ", ".join(say) if say else "")
    before = json.load(open(path, encoding="utf8")) if os.path.exists(path) else {}  # read as late as possible: another run may have finished
    json.dump({c: {**before, **result}[c] for c in NAMES if c in {**before, **result}}, open(path, "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print("masalah:", wrong)
    return wrong


if __name__ == "__main__":
    sys.exit(bool(main()))
