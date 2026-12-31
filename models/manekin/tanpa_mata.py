"""
Smooth eyeless face for the semi-detailed mannequins:  python tanpa_mata.py [folder]

Reads semi_<gender>.glb and writes tanpa_mata_<gender>.glb. The closed lids are gone: one smooth hollow runs from the
brow to the cheek, the brow itself is only the crisp edge above it, and small folds in the face are evened out. Only the
front of the face moves, so bones, weights, clips and the rest of the body stay the same. Needs numpy and scipy.
"""

import json
import os
import struct
import sys

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import map_coordinates
from scipy.sparse import coo_matrix, diags, eye, kron
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree

import glb
from glb import C

HERE = os.path.dirname(os.path.abspath(__file__))
STEP = 0.0005  # m, grid of the hollow seen from the front

# The hollow, read from the photo of a shop mannequin the user chose (chin to crown = 1). Under the brow lies a plane that faces
# down: its upper edge is crisp and slightly arched, it runs from the nose almost to the temple, and only at its foot, near the
# cheek, is the hollow at its deepest.
MIDDLE, TALL = 0.487, 0.075   # centre and half height of the skin that is built anew where the lids were
INNER, OUTER = 0.052, 0.262   # sideways
EDGE = ((0.05, 0.522), (0.09, 0.530), (0.17, 0.536), (0.22, 0.530), (0.27, 0.512))  # upper edge: x, height
FOOT, CHEEK = 0.468, 0.340    # deepest line, and where the cheek is reached
SIDE = (0.040, 0.105, 0.215, 0.285)  # full depth between the middle two
ROUND = 0.008                 # rounding of the upper edge
MELT = 0.14                   # and of the deepest line
DEPTH = 0.022                 # how deep, set by eye against the photo: one picture gives no depth
BROW = 0.005                  # how far the brow stands out above the edge, also by eye
EVEN = 0.026                  # m, folds in the skin shorter than this are flattened


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def neighbours(F, n):
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr()
    A.data[:] = 1
    return A


def sheet(P, xz):
    """Depth of the skin seen from the front, with its slopes in x and z: a plane through the ten nearest vertices."""
    d, i = cKDTree(P[:, [0, 2]]).query(xz, k=10)
    P = P[i]
    w = np.exp(-(d / (0.6 * d[:, -1:] + 1e-6)) ** 2)
    B = np.stack([np.ones_like(d), P[..., 0] - xz[:, :1], P[..., 2] - xz[:, 1:]], -1)
    G = np.einsum("nki,nk,nkj->nij", B, w, B) + 1e-9 * np.eye(3)
    return np.linalg.solve(G, np.einsum("nki,nk,nk->ni", B, w, P[..., 1])[..., None])[..., 0]


def even(V, F, N, H, chin, back):
    """Flattens short folds (under the eyes, cheeks, forehead) along the normal; nose, lips, ears and brow keep their form."""
    u, t = np.abs(V[:, 0]) / H, (V[:, 2] - chin) / H
    how = smooth(-V[:, 1], -back, -back + 0.03) * smooth(t, 0.06, 0.16)
    how *= 1 - smooth(u, 0.24, 0.29)                                       # ears and the edge of the jaw
    how *= smooth(np.hypot(u / 0.115, (t - 0.33) / 0.150), 1.0, 1.35)      # nose
    how *= smooth(np.hypot(u / 0.165, (t - 0.185) / 0.080), 1.0, 1.35)     # lips
    how *= 1 - 0.85 * smooth(1 - np.hypot((u - 0.15) / 0.16, (t - 0.535) / 0.05), 0, 0.5)  # edge under the brow
    i = np.nonzero(V[:, 2] > chin - 0.06)[0]
    new = -np.ones(len(V), int)
    new[i] = np.arange(len(i))
    T = new[F]
    T = T[(T >= 0).all(1)]
    P, n = V[i], len(i)
    L, area = coo_matrix((n, n)).tocsr(), np.zeros(n)
    for a, b, c in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):  # cotangent weights
        p, q = P[T[:, a]] - P[T[:, c]], P[T[:, b]] - P[T[:, c]]
        x = np.linalg.norm(np.cross(p, q), axis=1) + 1e-12
        L = L + coo_matrix((np.clip((p * q).sum(1) / x, 0.02, 20) / 2, (T[:, a], T[:, b])), shape=(n, n)).tocsr()
        np.add.at(area, T[:, a], x / 6)
    L = L + L.T
    L = diags(np.asarray(L.sum(1)).ravel()) - L
    k = (EVEN / (2 * np.pi)) ** 4
    A = diags(area) + k * diags(how[i]) @ L @ diags(1 / area) @ L
    move = spsolve(A.tocsc(), area[:, None] * P) - P
    out = V.copy()
    out[i] += (move * N[i]).sum(1)[:, None] * N[i]
    return out


def press(V, H, chin):
    """How far the clay is pushed in at every vertex of the front (m)."""
    u, t = np.abs(V[:, 0]) / H, (V[:, 2] - chin) / H
    top = CubicSpline(*np.array(EDGE).T)(np.clip(u, EDGE[0][0], EDGE[-1][0]))
    soft = lambda x, r: r * np.logaddexp(0, x / r)  # a corner with radius r
    down = soft(top - t, ROUND / 2) / (top - FOOT)
    up = soft(t - CHEEK, 0.012) / (FOOT - CHEEK)
    low = np.clip(-MELT * np.logaddexp(-down / MELT, -up / MELT), 0, None)
    ridge = BROW * np.exp(-0.5 * ((t - top - 0.014) / 0.013) ** 2)
    return H * (DEPTH * low - ridge) * smooth(u, SIDE[0], SIDE[1]) * (1 - smooth(u, SIDE[2], SIDE[3])) * (V[:, 1] < -0.06)


def lidless(V, F, H, chin):
    """Replaces the lids of the left (+x) eye by smooth skin between brow and cheek. Returns their indices and new places."""
    u, t = V[:, 0] / H, (V[:, 2] - chin) / H
    q = np.hypot((u - (INNER + OUTER) / 2) / ((OUTER - INNER) / 2), (t - MIDDLE) / TALL)
    front = V[:, 1] < -0.085 * H / 0.232
    region = front & (q < 1)
    A = neighbours(F, len(V))
    # Lids are folded: nothing that hides behind the outline may be left out.
    ins = np.nonzero(region)[0]
    edge = np.nonzero((A @ region.astype(float) > 0) & ~region)[0]

    # Spread the vertices evenly over the hollow, seen from the front (this unfolds the lids)
    L = A[ins]
    D = np.asarray(L.sum(1)).ravel()
    M = diags(D) - L[:, ins]
    xz = np.column_stack([spsolve(M.tocsc(), L[:, edge] @ V[edge, k]) for k in (0, 2)])

    # Heights on a grid: a clamped plate that is pressed in where the eye was
    lo = np.array((INNER * H, chin + (MIDDLE - TALL) * H)) - 0.006
    hi = np.array((OUTER * H, chin + (MIDDLE + TALL) * H)) + 0.006
    nx, nz = np.ceil((hi - lo) / STEP).astype(int) + 1
    X, Z = np.meshgrid(lo[0] + STEP * np.arange(nx), lo[1] + STEP * np.arange(nz), indexing="ij")
    near = np.nonzero(front & ~region & (q < 1.9))[0]
    Y = sheet(V[near], np.stack([X.ravel(), Z.ravel()], 1))[:, 0].reshape(X.shape)
    qq = np.hypot((X / H - (INNER + OUTER) / 2) / ((OUTER - INNER) / 2), ((Z - chin) / H - MIDDLE) / TALL)
    free = (qq < 1).ravel()
    lap = lambda n: diags([1.0, -2.0, 1.0], [-1, 0, 1], shape=(n, n))
    K = (kron(lap(nx), eye(nz)) + kron(eye(nx), lap(nz))).tocsr()
    K = (K @ K).tocsr()
    a = K[free][:, free].tocsc()
    y = Y.ravel().copy()
    flat = y.copy()
    flat[free] = spsolve(a, -K[free][:, ~free] @ y[~free])
    full = flat.reshape(X.shape)
    at = lambda g, p: map_coordinates(g, ((p - lo) / STEP).T, order=3, mode="nearest")
    new = np.column_stack([xz[:, 0], at(full, xz), xz[:, 1]])
    return ins, new


def normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.zeros_like(V)
    for k in range(3):
        np.add.at(N, F[:, k], n)
    return N / np.linalg.norm(N, axis=1)[:, None]


def build(gender, folder=HERE):
    f = glb.File(os.path.join(HERE, f"semi_{gender}.glb"))
    r = np.load(os.path.join(HERE, f"reference_{gender}.npz"))
    J = dict(zip(r["joints"].tolist(), r["J"]))
    chin, V = J["chin"][2], f.V.copy()
    H = V[:, 2].max() - chin
    twin = cKDTree(V).query(V * (-1, 1, 1))[1]
    i, p = lidless(V, f.F, H, chin)
    V[i], V[twin[i]] = p, p * (-1, 1, 1)
    V = even(V, f.F, normals(V, f.F), H, chin, J["head"][1] - 0.01)
    V[:, 1] += press(V, H, chin)
    V = 0.5 * (V + V[twin] * (-1, 1, 1))
    moved = np.linalg.norm(V - f.V, axis=1)
    near = neighbours(f.F, len(V)) @ (moved > 1e-7) > 0
    N = np.where(near[:, None], normals(V, f.F), f.N)

    d, w = json.loads(json.dumps(f.doc)), glb.Writer()
    w.data, w.views, w.accessors = bytearray(f.bin[:d["buffers"][0]["byteLength"]]), d["bufferViews"], d["accessors"]
    prim = d["meshes"][0]["primitives"][0]
    f32 = lambda a: np.asarray(a, np.float32)
    for key, a in (("POSITION", V), ("NORMAL", N)):
        acc = w.accessors[prim["attributes"][key]]
        o = w.views[acc["bufferView"]].get("byteOffset", 0) + acc.get("byteOffset", 0)
        b = f32(a @ C.T)
        w.data[o:o + b.nbytes] = b.tobytes()
        if "min" in acc:
            acc.update(min=b.min(0).tolist(), max=b.max(0).tolist())
    d["asset"]["generator"] = "3d-studio-lab models/manekin/tanpa_mata.py"
    w.data += b"\0" * (-len(w.data) % 4)
    d["buffers"] = [dict(byteLength=len(w.data))]
    text = json.dumps(d, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    out = os.path.join(folder, f"tanpa_mata_{gender}.glb")
    with open(out + ".tmp", "wb") as o:
        o.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(w.data)))
        o.write(struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(w.data), b"BIN\0") + w.data)
    os.replace(out + ".tmp", out)

    n = np.cross(V[f.F[:, 1]] - V[f.F[:, 0]], V[f.F[:, 2]] - V[f.F[:, 0]])
    n0 = np.cross(f.V[f.F[:, 1]] - f.V[f.F[:, 0]], f.V[f.F[:, 2]] - f.V[f.F[:, 0]])
    eye_ = np.zeros(len(V), bool)
    eye_[i] = eye_[twin[i]] = True
    on = eye_[f.F].any(1)
    bad = on & (n[:, 1] >= 0) | ~on & ((n * n0).sum(1) < 0)
    if bad.any():
        print('  terbalik di', (1e3 * V[f.F[bad]].mean(1)).round(1).tolist(), 'luas mm2', (5e5 * np.linalg.norm(n[bad], axis=1)).round(4).tolist())
    print(gender, "| cekungan %.1f mm di belakang kelopak lama" % (1e3 * (V[i, 1] - f.V[i, 1]).max()), "| segitiga terbalik", int(bad.sum()),
          "| kulit lain bergeser rata-rata %.2f, terjauh %.1f mm" % (1e3 * moved[~eye_ & (moved > 1e-5)].mean(), 1e3 * moved[~eye_].max()))


if __name__ == "__main__":
    for g in ("pria", "wanita"):
        build(g, *sys.argv[1:2])
