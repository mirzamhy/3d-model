"""
Tests the finished files:  python uji.py [stick_pria ...] [--langkah 1] [--klip Jalan,Lari]
Reads every .glb back and checks the skin in every frame of every clip, plus the mesh itself. Writes hasil_uji.json.
"""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import check
from glb import C, File

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
# Clips in which the body stands still enough that its centre has to stay above the feet or hands
STEADY = ("Diam", "Jongkok", "Ambil_Barang", "Push_Up", "Melambai", "Tepuk_Tangan", "Genggam", "Uji_Kepala", "Uji_Lengan", "Uji_Tangan", "Uji_Badan", "Uji_Kaki")
# Limits: millimetres, millimetres per frame, degrees
FLOOR, SLIP, LOOP, POP, HARD, FINGER, SOFT, PROP = -2.0, 5.5, 1.0, 5.0, 3.0, 4.0, 20.0, 5.0
RANGE = {"siku": 145, "lutut": 140, "bahu": 175, "pinggul": 120, "pergelangan tangan": 90, "pergelangan kaki": 55, "kepala": 80, "badan": 80}


def info(name):
    d = json.load(open(os.path.join(HERE, "gerakan.json"), encoding="utf8"))
    return d["model"][name.replace("tanpa_mata", "semi")], [k["nama"] for k in d["klip"]]  # the eyeless face moves like the semi-detailed one


def back(q):
    """Props of a clip from gerakan.json -> what check.play wants (z up)."""
    out = {}
    if "lantai" in q:
        out["speed"] = q["lantai"]
    if "udara" in q:
        out["air"] = q["udara"]
    if "kursi" in q:
        s = q["kursi"]
        out["seat"] = s["tinggi"], -s["depan"], s["lebar"], s["dalam"]
    if "kotak" in q:
        size, at = np.array(q["kotak"]["ukuran"])[[0, 2, 1]], np.array(q["kotak"]["pusat"]) @ C
        out["box"] = np.concatenate([at, np.broadcast_to(size, at.shape)], axis=1)
        moving = np.nonzero(np.linalg.norm(at - at[0], axis=1) > 0.001)[0]
        out["held"] = moving[0], moving[-1]
    if "bola" in q:
        s = q["bola"]
        out.update(ball=np.array(s["pusat"]) @ C, radius=s["jari"], free=s["lepas"], gone=(s["hilang"], s["kembali"]))
    return out


def judge(clip, o):
    bad = []
    say = lambda wrong, text: bad.append(text) if wrong else None
    say(o["low"][0] < FLOOR, "lantai %.1f mm @%d" % o["low"])
    say(o["slip"][0] > SLIP, "geser %.1f mm @%d" % o["slip"][:2])
    say(o["loop"] > LOOP, "sambungan %.1f mm" % o["loop"])
    say(o["pop"][0] > POP, "hentak %.1f mm @%d" % o["pop"])
    if clip in STEADY and np.isfinite(o["lean"]).any():
        say(np.nanmax(o["lean"]) > 0, "imbang %.0f mm @%d" % (np.nanmax(o["lean"]), np.nanargmax(o["lean"])))
    for q, v in o["bends"].items():
        say(v > RANGE[q], "sudut %s %.0f" % (q, v))
    for (p, q), (d, t, _) in o["hits"].items():
        digit = any(f in p + q for f in check.FINGERS)
        say(d > (SOFT if check.soft((p, q)) else FINGER if digit else HARD), "tembus %s-%s %.1f mm @%d" % (p, q, d, t))
    for q, v in o["props"].items():
        v = np.atleast_1d(v)
        say(np.abs(v).max() > PROP if q in ("bokong", "tangan_kotak", "bola_lepas") else v.max() > PROP, "%s %s" % (q, np.round(v, 1).tolist()))
    return bad


def clip_job(job):
    name, clip, every = job
    f = File(os.path.join(HERE, name + ".glb"))
    b = check.Body(f.names, f.parent, f.rest, f.V, f.F, f.J, f.W)
    o = check.play(b, f.play(clip, FPS), back(info(name)[0]["gerakan"][clip]), every)
    hard = max((v[0] for k, v in o["hits"].items() if not check.soft(k)), default=0)
    return name, clip, judge(clip, o), dict(frame=o["frames"], lantai=o["low"][0], geser=o["slip"][0], sambungan=o["loop"], hentak=o["pop"][0], mendarat=o["land"], tembus=hard,
                                            tekan=max((v[0] for k, v in o["hits"].items() if check.soft(k)), default=0), benda={k: np.round(v, 1).tolist() for k, v in o["props"].items()},
                                            volume=o["volume"], sudut=o["bends"])


def mesh(name):
    """The mesh by itself: closed, every edge shared by two faces, no inverted or empty faces, left = right, feet on the floor."""
    f = File(os.path.join(HERE, name + ".glb"))
    e = np.concatenate([f.F[:, [0, 1]], f.F[:, [1, 2]], f.F[:, [2, 0]]])
    _, count = np.unique(e @ (len(f.V), 1), return_counts=True)
    _, both = np.unique(np.sort(e, 1) @ (len(f.V), 1), return_counts=True)
    T = f.V[f.F]
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    from scipy.spatial import cKDTree
    d, i = cKDTree(f.V).query(f.V * (-1, 1, 1))
    lead = f.J[np.arange(len(f.V)), f.W.argmax(1)]
    left = np.array([q.startswith("Left") for q in f.names])[lead] & (f.V[:, 0] < -0.004)
    right = np.array([q.startswith("Right") for q in f.names])[lead] & (f.V[:, 0] > 0.004)
    inside = (n * f.N[f.F].sum(1)).sum(1) < 0
    out = dict(titik=len(f.V), segitiga=len(f.F), tulang=len(f.names), klip=len(f.clips), tepi_salah=int((both != 2).sum() + (count != 1).sum()), muka_kosong=int((np.linalg.norm(n, axis=1) < 1e-14).sum()),
               muka_terbalik=int(inside.sum()), terbalik_cm2=float(0.5e4 * np.linalg.norm(n[inside], axis=1).sum()), cermin_mm=float(1e3 * d.max()), dasar_mm=float(1e3 * f.V[:, 2].min()), tinggi=float(f.V[:, 2].max()),
               volume_liter=float(1e3 * np.einsum("ij,ij->", T[:, 0], n) / 6), bobot_salah=float(np.abs(f.W.sum(1) - 1).max()), kiri_kanan_tertukar=int((left | right).sum()))
    bad = [k for k in ("tepi_salah", "muka_kosong", "kiri_kanan_tertukar") if out[k]] + [k for k, top in (("cermin_mm", 0.01), ("bobot_salah", 1e-5)) if out[k] > top]
    bad += ["dasar_mm"] if abs(out["dasar_mm"]) > 0.05 else []
    return name, bad, out


def main():
    arg = sys.argv[1:]
    take = lambda key, other: arg[arg.index(key) + 1] if key in arg else other
    every, only = int(take("--langkah", 1)), take("--klip", None)
    names = [a for a in arg if a.split("_")[0] in ("stick", "polos", "semi", "tanpa")] or sorted(json.load(open(os.path.join(HERE, "gerakan.json"), encoding="utf8"))["model"])
    jobs = [(n, c, every) for n in names for c in (only.split(",") if only else info(n)[1])]
    length = {k["nama"]: k["detik"] for k in json.load(open(os.path.join(HERE, "gerakan.json"), encoding="utf8"))["klip"]}
    jobs.sort(key=lambda j: -length[j[1]] * (1 if j[0].startswith("stick") else 3))
    good, found = 0, {}
    with ProcessPoolExecutor(int(take("--proses", 5))) as pool:
        for name, bad, out in pool.map(mesh, names):
            found.setdefault(name, {})["mesh"] = dict(out, salah=bad)
            print("MESH", name, "OK" if not bad else bad, {k: round(v, 4) for k, v in out.items()}, flush=True)
        for name, clip, bad, out in pool.map(clip_job, jobs):
            found[name].setdefault("klip", {})[clip] = dict(out, salah=bad)
            good += not bad
            if bad:
                print("GAGAL", name, clip, "; ".join(bad), flush=True)
    print(f"{good} dari {len(jobs)} klip lolos, {sum(found[n]['klip'][c]['frame'] for n, c, _ in jobs)} frame, tabrakan dicek tiap {every} frame")
    if not only and every == 1 and len(names) == 6:
        json.dump(found, open(os.path.join(HERE, "hasil_uji.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
