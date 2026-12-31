"""
Expressions for the eyeless mannequins:  python ekspresi.py [folder]

Reads tanpa_mata_<gender>.glb and writes ekspresi_<gender>.glb: the same body, bones and clips, with a brow raised from the
skin, a mouth that can open (pocket and teeth behind the lips) and one morph target per expression. How the skin moves comes
from the expression units of the MakeHuman base mesh (CC0), the mesh the mannequins are built on; the mix of units per
expression follows the muscle groups usually given for it (FACS). There are no eyes, so no unit that moves lids is used.

    python ekspresi.py --data      writes ekspresi_data.npz (needs the MPFB add-on, only when units are added)
"""

import json
import os
import struct
import sys

import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree

import glb
from glb import C
from bodies import polos_field
from mesh import HERE, LIDS, LIPS, flat_sole, near_crotch, seal
from quads import FLIP, Topology, orient, subdivide, symmetrise
from shape import through
from tanpa_mata import EDGE, neighbours, smooth

UNITS = {  # name here: unit in the data; * is done for both sides. With a folder: a shape of the base mesh that a unit lacks
    "alis_turun": "eyebrows-*-down", "alis_naik": "eyebrows-*-up", "alis_dalam": "eyebrows-*-inner-up", "alis_luar": "eyebrows-*-extern-up",
    "senyum": "mouth-corner-puller", "sudut_turun": "mouth-depression", "tekan": "mouth-compression", "tarik": "mouth-retraction",
    "tarik_atas": "mouth-upward-retraction", "tarik_bawah": "mouth-depression-retraction", "dagu_naik": "mouth-elevation",
    "buka": "mouth-open", "renggang": "mouth-part-later", "hidung": "nose-*-elevation", "cuping": "nose-*-dilatation",
    "pipi_naik": "cheek/*-cheek-trans-up", "pipi_isi": "cheek/*-cheek-volume-incr",
    "lebar": "mouth/mouth-scale-horiz-incr", "bibir_tipis": "mouth/mouth-lowerlip-volume-decr"}
MIX = {  # share of every unit, and how the head turns (degrees: nod down, tilt aside)
    # lip corners 45 degrees up from sideways and the mouth a quarter wider (people: about 40 degrees, 23 to 29 percent); without the cheeks it is a smirk
    "Senyum": (dict(senyum=0.55, tarik=0.2, lebar=0.55, bibir_tipis=0.5, pipi_naik=0.7, pipi_isi=0.4, alis_naik=0.2), (-2, 3)),
    "Marah": (dict(alis_turun=1.0, tekan=0.55, hidung=0.45, cuping=1.0), (8, 0)),
    "Sedih": (dict(alis_dalam=2.0, alis_luar=-0.45, sudut_turun=0.75, dagu_naik=0.25), (12, 5)),
    "Kaget": (dict(alis_naik=1.0, alis_luar=0.5, alis_dalam=1.5, buka=0.5), (-5, 0)),
    "Kesakitan": (dict(alis_turun=0.85, hidung=0.9, tarik_atas=0.55, renggang=0.45), (6, 9)),
    "Teriak": (dict(alis_turun=0.9, hidung=0.45, buka=0.85), (-6, 0)),
}
# Raised brow, seen from the front (chin to crown = 1): inner end, outer end, thickness inside and outside, height above the skin in m
BROWS = {"pria": (0.090, 0.226, 0.046, 0.022, 0.0017), "wanita": (0.094, 0.226, 0.036, 0.016, 0.0014)}
TEETH = (0.82, -0.003), (0.74, -0.004)  # width and height, upper and lower: the row of the base mesh is 72 mm wide, a real one about 60


# --- data from the base mesh -------------------------------------------------------------------------

def collect():
    import reference as r
    out = {}
    for g in ("pria", "wanita"):
        fit, ref = r.Fit(g), np.load(os.path.join(HERE, f"reference_{g}.npz"))
        mh, V = fit.mh, fit.shape(ref["sliders"])
        head = np.nonzero((ref["part"] == "head") | (ref["part"] == "skull"))[0]
        head = head[ref["V"][head, 2] > ref["J"][list(ref["joints"]).index("chin"), 2] - 0.01]
        a, b = V[head], ref["V"][head]
        k = np.linalg.norm(b - b.mean(0)) / np.linalg.norm(a - a.mean(0))
        move = np.median(b - k * a, axis=0)
        off = np.linalg.norm(k * a + move - b, axis=1)
        print(g, "kepala ke acuan: skala %.4f, meleset median %.3f mm" % (k, 1e3 * np.median(off)))
        teeth = np.concatenate([mh.group["helper-upper-teeth"], mh.group["helper-lower-teeth"]])
        out[f"gigi_{g}"], out[f"skala_{g}"] = k * V[teeth] + move, k
    new = {int(t): i for i, t in enumerate(teeth)}
    faces = []
    for line in open(os.path.join(mh.dir, "3dobjs", "base.obj"), encoding="utf8"):
        if line.startswith("f "):
            f = [int(c.split("/")[0]) - 1 for c in line.split()[1:]]
            if all(i in new for i in f):
                faces.append([new[i] for i in f])
    out["gigi_F"] = np.array(faces)
    for name, unit in UNITS.items():
        if "/" in unit:
            d = sum(mh.target(unit.replace("*", side)) for side in ("lr" if "*" in unit else " "))
        else:
            d = sum(mh.target(f"expression/units/{race}/{unit.replace('*', side)}") for race in ("asian", "caucasian", "african")
                    for side in (("left", "right") if "*" in unit else ("",))) / 3
        out["u_" + name] = np.concatenate([d[:r.NBODY], d[teeth]]).astype(np.float32)
    np.savez_compressed(os.path.join(HERE, "ekspresi_data.npz"), **out)


SMOOTH = 12  # rounds of smoothing of the units around the mouth
SOFT = {"Senyum": 400}  # and of the skin next to it, which would fold like wrinkles where the lip corners push it together


def normals(V, T):
    N, c = np.zeros_like(V), np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    for k in range(3):
        np.add.at(N, T[:, k], c)
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-20)[:, None]


# --- mesh --------------------------------------------------------------------------------------------

def open_mouth(gender, units):
    """The cage of the semi-detailed mannequin with its mouth pocket kept, one subdivision step, and the units carried along.
    Returns the vertices, quads, units (name -> displacement) and which vertices and faces belong to the pocket."""
    ref = np.load(os.path.join(HERE, f"reference_{gender}.npz"))
    V, F, twin = ref["V"].copy(), ref["F"], ref["twin"]
    topo, gone, fills = Topology(F), set(), []
    for start, inside, size in ((*LIDS, 28), (*twin[list(LIDS)], 28)):
        g, fill = seal(V, F, topo, int(start), int(inside), size)
        gone |= g
        fills.append(fill)
    pocket, _ = seal(V, F, topo, *LIPS, 38)  # presses the lips together; the pocket behind them stays
    V = 0.5 * (V + V[twin] * FLIP)
    mark = np.zeros(len(F), bool)
    mark[list(pocket)] = True
    keep = np.array([i not in gone for i in range(len(F))])
    F, mark = np.concatenate([F[keep]] + fills), np.concatenate([mark[keep], np.zeros(sum(map(len, fills)), bool)])
    used = np.unique(F)
    new = -np.ones(len(V), int)
    new[used] = np.arange(len(used))
    V, F, tw = V[used], orient(new[F], V[used]), new[twin[used]]
    w = near_crotch(V)
    i = np.nonzero(w > 0)[0]
    V[i] += (polos_field(gender).project(V[i], None, 6, 0.01) - V[i]) * np.minimum(1, 1.5 * w[i, None])
    V = symmetrise(V, tw)

    def fine(A):
        P, Q, _, _, t = subdivide(through(A, F, 1)[2], F, np.zeros(len(V)), np.zeros((len(V), 1)), tw)
        return P, Q, t
    P, Q, t = fine(V)
    out = {}
    for n, d in units.items():
        d = d[used]
        out[n] = fine(0.5 * (d + d[tw] * FLIP))[0]
    P = symmetrise(P, t)
    P[t == np.arange(len(P)), 0] = 0
    P[:, 2] = flat_sole(P[:, 2], 0.0010, 0.0050)
    return P, Q, out, np.tile(mark, 4)


def refine(T, near, A):
    """Split the triangles in `near` into four and their neighbours to fit. A: values per vertex, averaged onto new ones."""
    e = np.sort(np.concatenate([T[near][:, [0, 1]], T[near][:, [1, 2]], T[near][:, [2, 0]]]), axis=1)
    e = np.unique(e, axis=0)
    n = len(A)
    mid = {(int(a), int(b)): n + i for i, (a, b) in enumerate(e)}
    out, src = [], []
    for k, (a, b, c) in enumerate(T.tolist()):
        m = [mid.get((min(p, q), max(p, q))) for p, q in ((a, b), (b, c), (c, a))]
        have = sum(x is not None for x in m)
        if have == 0:
            new = [(a, b, c)]
        elif have == 3:
            new = [(a, m[0], m[2]), (m[0], b, m[1]), (m[2], m[1], c), (m[0], m[1], m[2])]
        else:
            while m[0] is None or (have == 2 and m[1] is None):
                a, b, c, m = b, c, a, m[1:] + m[:1]
            new = [(a, m[0], c), (m[0], b, c)] if have == 1 else [(m[0], b, m[1]), (a, m[0], m[1]), (a, m[1], c)]
        out += new
        src += [k] * len(new)
    return np.array(out), np.array(src), np.concatenate([A, 0.5 * (A[e[:, 0]] + A[e[:, 1]])]), e


def brow(V, H, chin, gender, wide_=False):
    """Height of the raised brow above the skin at every vertex (m), or the skin in and around it that gets smaller triangles."""
    a, b, wide, thin, high = BROWS[gender]
    u, t = np.abs(V[:, 0]) / H, (V[:, 2] - chin) / H
    s = np.clip((u - a) / (b - a), 0, 1)
    x, y = np.array(EDGE).T
    mid = np.interp(u, x, y) + 0.020 - 0.004 * s
    half = 0.5 * (wide + (thin - wide) * smooth(s, 0.35, 1.0))
    along = np.maximum(a - u, u - b).clip(0)
    r = np.hypot((t - mid) / half, along / 0.030)
    if wide_:
        return (np.hypot((t - mid) / (half + 0.026), along / 0.045) < 1) & (V[:, 1] < -0.05)
    return high * np.exp(-1.9 * r ** 2) * (1 - smooth(r, 0.9, 1.7)) * (0.55 + 0.45 * smooth(s, 0, 0.3)) * smooth(-V[:, 1], 0.05, 0.06)


def J_mouth(P, Q, inside):
    """Middle of the line where the lips meet."""
    return P[np.intersect1d(np.unique(Q[inside]), np.unique(Q[~inside]))].mean(0)


def build(gender, folder=HERE, raised=True):
    data = np.load(os.path.join(HERE, "ekspresi_data.npz"))
    f, semi = (glb.File(os.path.join(HERE, f"{s}_{gender}.glb")) for s in ("tanpa_mata", "semi"))
    r = np.load(os.path.join(HERE, f"reference_{gender}.npz"))
    J = dict(zip(r["joints"].tolist(), r["J"]))
    chin = J["chin"][2]
    H = f.V[:, 2].max() - chin
    n0, k = len(r["V"]), float(data[f"skala_{gender}"])
    P, Q, units, inside = open_mouth(gender, {n: k * data["u_" + n][:n0] for n in UNITS})

    # Same places as in the finished file: take over the smooth face, bones and weights
    skin = np.unique(Q[~inside])
    d, i = cKDTree(semi.V).query(P)
    same = np.isin(np.arange(len(P)), skin) & (d < 3e-4)
    V = P.copy()
    V[same] = f.V[i[same]]
    joints, weights = f.J[i].copy(), f.W[i].copy()
    head = f.names.index("Head")
    joints[~same], weights[~same] = (head, 0, 0, 0), (1, 0, 0, 0)

    T = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    inner = np.tile(inside, 2)
    # The lids are gone, so their skin moves along with what surrounds it
    u, t = np.abs(P[:, 0]) / H, (P[:, 2] - chin) / H
    lid = (np.linalg.norm(V - P, axis=1) > 1e-6) & (np.hypot((u - 0.157) / 0.085, (t - 0.470) / 0.040) < 1) & (P[:, 1] < -0.05)
    A = neighbours(T, len(P))
    L = (diags(np.asarray(A.sum(1)).ravel()) - A).tocsr()
    B = (L @ L).tocsr()
    a = np.nonzero(lid)[0]
    for n, m in units.items():
        if np.abs(m).max() > 0:
            m[a] = spsolve(B[a][:, a].tocsc(), -(B[a][:, ~lid] @ m[~lid]))

    calm = np.exp(-0.5 * (np.hypot(P[:, 0], P[:, 2] - J_mouth(P, Q, inside)[2]) / 0.022) ** 2) * (P[:, 1] < -0.04)
    calm = np.maximum(calm, 0.35 * (1 - smooth(np.hypot((u - 0.155) / 0.16, (t - 0.550) / 0.075), 0.6, 1)) * (P[:, 1] < -0.05))
    D = diags(1 / np.asarray(A.sum(1)).ravel()) @ A  # the units are a little ragged around the lips and brows
    for n, m in units.items():
        for _ in range(SMOOTH):
            m += 0.5 * calm[:, None] * (D @ m - m)

    names = list(MIX)
    move = np.stack([sum(w * units[n] for n, w in MIX[e][0].items()) for e in names], 1)
    lips = P[np.intersect1d(np.unique(Q[inside]), np.unique(Q[~inside]))]
    free = smooth(cKDTree(lips).query(P)[0], 0.003, 0.012) * (1 - smooth(np.hypot(P[:, 0], P[:, 2] - lips[:, 2].mean()), 0.065, 0.090)) * (P[:, 1] < -0.04)
    for e, rounds in SOFT.items():
        if e in names:
            for _ in range(rounds):
                move[:, names.index(e)] += 0.5 * free[:, None] * (D @ move[:, names.index(e)] - move[:, names.index(e)])
    if raised:
        for step in range(2):
            N = normals(V, T)
            z = brow(V, H, chin, gender, True)
            near = z[T].any(1) & ~inner
            T, src, V2, e = refine(T, near, V)
            q = V[e[:, 1]] - V[e[:, 0]]  # keep the skin round between the old vertices
            bow = ((q * N[e[:, 0]]).sum(1)[:, None] * N[e[:, 0]] - (q * N[e[:, 1]]).sum(1)[:, None] * N[e[:, 1]]) / 8
            V2[len(V):] += bow
            inner = inner[src]
            move = np.concatenate([move, 0.5 * (move[e[:, 0]] + move[e[:, 1]])])
            joints, weights = np.concatenate([joints, np.tile((head, 0, 0, 0), (len(e), 1))]), np.concatenate([weights, np.tile((1.0, 0, 0, 0), (len(e), 1))])
            V = V2
        z = brow(V, H, chin, gender)
        A = neighbours(T, len(V))
        D = diags(1 / np.asarray(A.sum(1)).ravel()) @ A
        near = D @ (D @ brow(V, H, chin, gender, True).astype(float))
        for _ in range(4):
            near = D @ near
        near, z = (near ** 2)[:, None], z[:, None]
        for _ in range(12):  # even out the steps between the old, larger triangles
            V = V + 0.5 * near * (D @ V - V)
        for _ in range(8):
            for j in range(len(names)):
                move[:, j] += 0.5 * near * (D @ move[:, j] - move[:, j])
        V = V + z * normals(V, T)

    # The pocket stays behind the skin, also where the cheeks stretch over it
    skin = np.unique(T[~inner])
    line = np.intersect1d(np.unique(T[inner]), skin)
    pocket = np.setdiff1d(np.unique(T[inner]), skin)
    A = neighbours(T[inner], len(V))[pocket][:, pocket]
    D = diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    room = np.clip(0.5 * (cKDTree(V[line]).query(V[pocket])[0] - 0.002), 0, 0.003)

    def tuck(W):
        n = normals(W, T[~inner])[skin]
        tree = cKDTree(W[skin])
        for _ in range(12):
            _, i = tree.query(W[pocket])
            out = np.maximum(((W[pocket] - W[skin[i]]) * n[i]).sum(1) + room, 0) * (room > 0)
            if out.max() < 1e-5:
                break
            push = -out[:, None] * n[i]
            for _ in range(3):
                push = np.where(out[:, None] > 0, push, D @ push * (room > 0)[:, None])
            W[pocket] += push
        return W
    rest = tuck(V.copy())
    move = np.stack([tuck(V + move[:, j]) - rest for j in range(len(names))], 1)
    V = rest

    # Teeth, moved by the same units
    g, gF = data[f"gigi_{gender}"].copy(), data["gigi_F"]
    for row, (wide, up) in zip((slice(0, len(g) // 2), slice(len(g) // 2, None)), TEETH):
        g[row] = g[row] * (wide, 1, 1) + (0, 0, up)
    deep = g[:, 1] - g[:, 1].min()
    gF = gF[(deep[gF] < 0.034).all(1)]  # no molars: they would show as blocks in the corners of an open mouth
    gT = np.concatenate([gF[:, [0, 1, 2]], gF[:, [0, 2, 3]]])
    shade = (1 - 0.85 * smooth(deep, 0.008, 0.030))[:, None] * np.ones(3)  # and the row sinks into the dark
    gmove = np.stack([sum(w * k * data["u_" + n][n0:] for n, w in MIX[e][0].items()) for e in names], 1)
    write(gender, folder, f, names, [("Manekin_Matte", None, V, T, inner, False, move, joints, weights),
                                     ("Manekin_Mulut", (0.16, 0.105, 0.09), V, T, inner, True, move, joints, weights),
                                     ("Manekin_Gigi", (0.80, 0.77, 0.71), g, gT, np.zeros(len(gT), bool), False, gmove,
                                      np.tile((head, 0, 0, 0), (len(g), 1)), np.tile((1.0, 0, 0, 0), (len(g), 1)), shade)])
    for j, e in enumerate(names):
        print("  %-10s kulit bergerak paling jauh %.1f mm" % (e, 1e3 * np.linalg.norm(move[np.unique(T[~inner]), j], axis=1).max()))
    return V, T, inner, move


def write(gender, folder, f, names, parts):
    d, w = json.loads(json.dumps(f.doc)), glb.Writer()
    old = d["meshes"][0]["primitives"][0]
    drop = {*old["attributes"].values(), old["indices"]}
    new = {}
    for i, a in enumerate(d["accessors"]):  # bones and clips are copied as they are
        if i not in drop:
            v = d["bufferViews"][a["bufferView"]]
            o = v.get("byteOffset", 0)
            w.data += b"\0" * (-len(w.data) % 4)
            w.views.append(dict(v, byteOffset=len(w.data)))
            w.data += f.bin[o:o + v["byteLength"]]
            w.accessors.append(dict(a, bufferView=len(w.views) - 1))
            new[i] = len(w.accessors) - 1
    for s in d["skins"]:
        s["inverseBindMatrices"] = new[s["inverseBindMatrices"]]
    for a in d["animations"]:
        for s in a["samplers"]:
            s.update(input=new[s["input"]], output=new[s["output"]])
    f32 = lambda a: np.asarray(a, np.float32)

    def sparse(a):
        """Only the vertices that move are stored."""
        i = np.nonzero(np.abs(a).max(1) > 1e-6)[0]
        if not len(i):
            i = np.array([0])
        at, val = w.add(i.astype(np.uint32), "SCALAR"), w.add(f32(a[i]), "VEC3")
        at, val = w.accessors[at]["bufferView"], w.accessors[val]["bufferView"]
        del w.accessors[-2:]
        w.accessors.append(dict(componentType=5126, count=len(a), type="VEC3", min=np.minimum(f32(a).min(0), 0).tolist(), max=np.maximum(f32(a).max(0), 0).tolist(),
                                sparse=dict(count=len(i), indices=dict(bufferView=at, componentType=5125), values=dict(bufferView=val))))
        return len(w.accessors) - 1

    prims, mats = [], []
    for name, colour, V, T, inner, want, move, joints, weights, *shade in parts:
        N = normals(V, T)
        F = T[inner == want]
        used, F = np.unique(F, return_inverse=True)
        at = dict(POSITION=w.add(f32(V[used] @ C.T), "VEC3", 34962, True), NORMAL=w.add(f32(N[used] @ C.T), "VEC3", 34962),
                  JOINTS_0=w.add(joints[used].astype(np.uint8), "VEC4", 34962), WEIGHTS_0=w.add(f32(weights[used]), "VEC4", 34962))
        if shade:
            at["COLOR_0"] = w.add(f32(shade[0][used]), "VEC3", 34962)
        targets = [dict(POSITION=sparse(move[used, j] @ C.T), NORMAL=sparse((normals(V + move[:, j], T) - N)[used] @ C.T)) for j in range(len(names))]
        prims.append(dict(attributes=at, indices=w.add(F.ravel().astype(np.uint16 if len(used) < 65535 else np.uint32), "SCALAR", 34963), material=len(mats), targets=targets))
        m = json.loads(json.dumps(d["materials"][0]))
        m["name"] = name
        if colour:
            m["pbrMetallicRoughness"]["baseColorFactor"] = [*colour, 1]
        mats.append(m)
    d["meshes"][0].update(primitives=prims, weights=[0] * len(names),
                          extras=dict(targetNames=names, kepala={n: MIX[n][1] for n in names}))
    d.update(materials=mats, accessors=w.accessors, bufferViews=w.views)
    d["asset"]["generator"] = "3d-studio-lab models/manekin/ekspresi.py"
    w.data += b"\0" * (-len(w.data) % 4)
    d["buffers"] = [dict(byteLength=len(w.data))]
    text = json.dumps(d, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    out = os.path.join(folder, f"ekspresi_{gender}.glb")
    with open(out + ".tmp", "wb") as o:
        o.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(w.data)))
        o.write(struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(w.data), b"BIN\0") + w.data)
    os.replace(out + ".tmp", out)
    print(gender, "%.1f MB" % (os.path.getsize(out) / 1e6), [len(p[2]) for p in parts])


if __name__ == "__main__":
    if "--data" in sys.argv:
        collect()
    else:
        for g in ("pria", "wanita"):
            build(g, *[a for a in sys.argv[1:2]])
