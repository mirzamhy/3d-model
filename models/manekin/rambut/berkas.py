"""Strand textures drawn from numbers, and adding a head of hair with its own bones to a finished mannequin .glb (numpy only)."""

import json
import os
import struct
import sys
import zlib

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import glb
from glb import C, Writer, quaternions

glb.WIDTH["VEC2"] = 2


def png(a):
    a = np.asarray(np.clip(a, 0, 255), np.uint8)
    h, w, k = a.shape
    row = a.reshape(h, -1)
    raw = np.concatenate([np.full((h, 1), 1, np.uint8), row.copy()], 1)
    raw[:, 1 + k:] = row[:, k:] - row[:, :-k]  # the "sub" filter packs smooth strands better
    part = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    head = struct.pack(">IIBBBBB", w, h, 8, {3: 2, 4: 6}[k], 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", head) + part(b"IDAT", zlib.compress(raw.tobytes(), 9)) + part(b"IEND", b"")


def strands(size=(1024, 1024), seed=3):
    """
    Four bundles side by side, root at the top: 0 cut straight, 1 slightly thinned, 2 thinned, 3 a few loose hairs.
    Returns the colour with opacity, and the normal map.
    """
    h, w = size
    rng = np.random.default_rng(seed)
    wide = w // 4
    rgb, alpha, nx, top = np.zeros((h, w)), np.zeros((h, w)), np.zeros((h, w)), np.full((h, w), -9.0)
    v = np.arange(h) / h
    for col, (count, thick, first, last) in enumerate(((60, 4.6, 0.985, 1.0), (54, 4.6, 0.72, 1.0), (36, 4.2, 0.45, 1.0), (13, 3.2, 0.40, 1.0))):
        for k in range(count):
            x0, wave = rng.uniform(0.05, 0.95) * wide, rng.uniform(0.5, 4.5)
            x = x0 + wave * np.sin(2 * np.pi * (v * rng.uniform(0.4, 1.5) + rng.uniform()))
            x = col * wide + np.clip(x, 8, wide - 9)
            end = rng.uniform(first, last)
            r = thick * rng.uniform(0.7, 1.25) * np.clip((end - v) / (0.10 if col else 0.012), 0, 1) ** 0.5
            shade, z = rng.uniform(0.42, 1.0), rng.uniform(0, 1.6)
            for o in range(-7, 8):
                c = np.round(x).astype(int) + o
                q = (c - x) / np.maximum(r, 1e-6)
                on = np.nonzero((np.abs(q) < 1) & (v < end) & (r > 0.45))[0]
                height = z + np.sqrt(1 - q[on] ** 2)
                on, height = on[height > top[on, c[on]]], height[height > top[on, c[on]]]
                top[on, c[on]] = height
                rgb[on, c[on]] = shade * (0.66 + 0.34 * np.sqrt(1 - q[on] ** 2))
                nx[on, c[on]] = q[on] * 0.75
                alpha[on, c[on]] = 1
    rgb[alpha == 0] = 0.62
    rgb[:8, :8], alpha[:8, :8], nx[:8, :8] = 0.7, 1, 0  # a plain corner for the scalp under thick hair
    nz = np.sqrt(1 - nx ** 2)
    colour = np.stack([rgb, rgb, rgb, alpha], -1) * 255
    normal = np.stack([nx * 0.5 + 0.5, np.full_like(nx, 0.5), nz * 0.5 + 0.5], -1) * 255
    return png(colour), png(normal)


def stubble(n=512, seed=5):
    """Short hairs on skin, repeating at the edges; the opacity is multiplied by the density of the hair at that place."""
    rng = np.random.default_rng(seed)
    a = np.zeros((n, n))
    for _ in range(5200):
        x, y, t, m = rng.uniform(0, n), rng.uniform(0, n), rng.normal(np.pi / 2, 0.35), rng.uniform(5, 12)
        s = np.arange(0, m, 0.5)
        i, j = np.round(y + s * np.sin(t)).astype(int) % n, np.round(x + s * np.cos(t)).astype(int) % n
        a[i, j] = np.maximum(a[i, j], rng.uniform(0.6, 1))
    a = np.maximum(a, 0.45 * (np.roll(a, 1, 1) + np.roll(a, -1, 1)))
    a = 0.60 + 0.40 * np.clip(a, 0, 1)
    return png(np.stack([np.full((n, n), 0.8)] * 3 + [a], -1) * 255)


def quat(R):
    return quaternions(np.asarray(R)[None])[0].tolist()


def add(file, out, parts, colour, bones=(), moves=None, simple=False, tracks=None, cloth=None):
    """
    Writes `file` (a glb.File) again as `out` with the hair in it.
    parts: dicts with V, N, uv, F, J (names of joints per index), W, kind "helai"/"kulit" and dens for "kulit".
    bones: (name, parent name, 3x3 axes with y along the bone, start) in the rest pose; moves: clip -> (frames, bones, 3, 3) world turns
    plus the world turns of the head under the key (clip, "kepala"). tracks: clip -> (frames, bones, 4), finished turns taken from another hair file.
    cloth: for a scarf instead of hair: list of (kind, material, normal texture or None, its scale); its parts carry a tint (n, 3) as well.
    """
    d = json.loads(json.dumps(file.doc))
    w = Writer()
    w.data = bytearray(file.bin[:d["buffers"][0]["byteLength"]])
    w.views, w.accessors = d["bufferViews"], d["accessors"]
    f32 = lambda a: np.asarray(a, np.float32)

    def image(data, name):
        w.data += b"\0" * (-len(w.data) % 4)
        w.views.append(dict(buffer=0, byteOffset=len(w.data), byteLength=len(data)))
        w.data += data
        d.setdefault("images", []).append(dict(name=name, mimeType="image/png", bufferView=len(w.views) - 1))
        d.setdefault("textures", []).append(dict(source=len(d["images"]) - 1, sampler=0))
        return dict(index=len(d["textures"]) - 1)

    if not simple or cloth:
        d["samplers"] = [dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)]
    base, bump = (None, None) if simple or cloth else strands()
    first = len(d["materials"])
    if cloth:
        for kind, material, bump, scale in cloth:
            d["materials"].append(dict(material, **({} if bump is None else dict(normalTexture=dict(**image(bump, "tenunan"), scale=scale)))))
    d["materials"] += [] if cloth else [  # the simple hair is one plain colour, without strand textures
        dict(name="Rambut_Padat", pbrMetallicRoughness=dict(baseColorFactor=[*colour, 1], metallicFactor=0, roughnessFactor=0.55)),
        dict(name="Rambut_Kulit", alphaMode="BLEND", pbrMetallicRoughness=dict(baseColorFactor=[*colour, 1], metallicFactor=0, roughnessFactor=0.75))] if simple else [
        dict(name="Rambut_Helai", doubleSided=True, alphaMode="MASK", alphaCutoff=0.42, normalTexture=dict(**image(bump, "helai_normal"), scale=0.9),
             pbrMetallicRoughness=dict(baseColorFactor=[*colour, 1], baseColorTexture=image(base, "helai"), metallicFactor=0, roughnessFactor=0.52),
             extensions=dict(KHR_materials_specular=dict(specularFactor=0.55))),
        dict(name="Rambut_Kulit", alphaMode="BLEND", pbrMetallicRoughness=dict(baseColorFactor=[*colour, 1], baseColorTexture=image(stubble(), "rambut_pendek"), metallicFactor=0, roughnessFactor=0.75))]
    if not simple and not cloth:
        d["extensionsUsed"] = sorted({*d.get("extensionsUsed", []), "KHR_materials_specular"})

    old = d["skins"][0]
    names = list(dict.fromkeys(n for p in parts for n in p["names"] if n in file.names))
    joints, binds = [file.joints[file.names.index(n)] for n in names], [file.bind[file.names.index(n)] for n in names]
    world = {n: np.linalg.inv(file.bind[i]) for i, n in enumerate(file.names)}
    turns = {}
    for name, parent, axes, start in bones:
        T = np.eye(4)
        T[:3, :3], T[:3, 3] = C @ axes, C @ start
        world[name] = T
        local = np.linalg.inv(world[parent]) @ T
        d["nodes"].append(dict(name=name, rotation=quat(local[:3, :3]), translation=local[:3, 3].tolist()))
        above = file.joints[file.names.index(parent)] if parent in file.names else joints[names.index(parent)]
        d["nodes"][above].setdefault("children", []).append(len(d["nodes"]) - 1)
        names.append(name)
        joints.append(len(d["nodes"]) - 1)
        binds.append(np.linalg.inv(T))
    binds = w.add(f32(np.swapaxes(np.array(binds), 1, 2)).reshape(-1, 16), "MAT4")
    thing = "Kerudung" if cloth else "Rambut"
    d["skins"].append(dict(name=thing, joints=joints, inverseBindMatrices=binds))

    prims = []
    for p in parts:
        row = np.array([names.index(n) for n in p["names"]])
        W = np.asarray(p["W"], np.float32)
        W = W / W.sum(1, keepdims=True)
        J = np.where(W > 0, row[p["J"]], 0).astype(np.uint8)
        at = dict(POSITION=w.add(f32(p["V"] @ C.T), "VEC3", 34962, True), NORMAL=w.add(f32(p["N"] @ C.T), "VEC3", 34962), **({} if simple and not cloth else dict(TEXCOORD_0=w.add(f32(p["uv"]), "VEC2", 34962))),
                  JOINTS_0=w.add(J, "VEC4", 34962), WEIGHTS_0=w.add(W, "VEC4", 34962))
        tone = np.concatenate([p["shade"][:, None] * p["tint"], np.ones((len(W), 1))], 1) if cloth else np.concatenate([np.repeat(p["shade"][:, None], 3, 1), np.ones((len(W), 1))], 1) if p["kind"] == "helai" else np.concatenate([np.full((len(W), 3), 0.85 if simple else 0.55), p["dens"][:, None]], 1)
        at["COLOR_0"] = w.add(f32(tone), "VEC4", 34962)
        F = p["F"].astype(np.uint16 if len(W) < 65535 else np.uint32).ravel()
        prims.append(dict(attributes=at, indices=w.add(F, "SCALAR", 34963), material=first + ([q[0] for q in cloth].index(p["kind"]) if cloth else p["kind"] == "kulit")))
    d["meshes"].append(dict(name=thing, primitives=prims))
    d["nodes"].append(dict(name=thing + "_Mesh", mesh=len(d["meshes"]) - 1, skin=1))
    d["nodes"][d["scenes"][0]["nodes"][0]]["children"].append(len(d["nodes"]) - 1)

    if bones:
        index = {b[0]: k for k, b in enumerate(bones)}
        for a in d["animations"]:
            if not tracks and a["name"] not in moves:  # a trial with a few clips
                continue
            G, H = (tracks[a["name"]], None) if tracks else moves[a["name"]]
            time = w.add(f32(np.arange(len(G)) / 30), "SCALAR", bounds=True)
            for k, (name, parent, *_ ) in enumerate(bones):
                if tracks:
                    q = G[:, k]
                else:
                    up = G[:, index[parent]] if parent in index else H
                    q = quaternions(np.einsum("tba,tbc->tac", np.einsum("ij,tjk->tik", C, up), np.einsum("ij,tjk->tik", C, G[:, k])))
                a["samplers"].append(dict(input=time, output=w.add(f32(q), "VEC4"), interpolation="LINEAR"))
                a["channels"].append(dict(sampler=len(a["samplers"]) - 1, target=dict(node=joints[names.index(name)], path="rotation")))

    d["asset"]["generator"] = "3d-studio-lab models/manekin/" + thing.lower()
    w.data += b"\0" * (-len(w.data) % 4)
    d["buffers"] = [dict(byteLength=len(w.data))]
    text = json.dumps(d, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    with open(out + ".tmp", "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(w.data)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(w.data), b"BIN\0"))
        f.write(w.data)
    os.replace(out + ".tmp", out)
