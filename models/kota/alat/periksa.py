"""Uji numerik tiap GLB kota: hal-hal yang luput dari mata di gambar kecil.

    python models/kota/alat/periksa.py [objek ...] [--dalam glb_v2] [--j 6]

tanah     titik terendah = 0
roda      bulat, berpusat di porosnya, dan roda kiri-kanan saling cermin
pelat     pelat nomor terlihat dari luar (tidak tenggelam, tidak tertutup)
poros     simpul "putar" berada di dekat geometri yang diputarnya
melayang  bagian yang tidak tersambung ke tanah lewat bagian lain (celah > 2 cm)
terbalik  benda tertutup yang mukanya menghadap ke dalam
"""
import collections, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from glb import Glb

K = Path(__file__).resolve().parent.parent


def bagian(T):
    """Label komponen tersambung (titik dilas 0,1 mm) untuk segitiga T[n,3,3]."""
    _, i = np.unique(np.round(T.reshape(-1, 3) * 1e4).astype(np.int64), axis=0, return_inverse=True)
    i = i.reshape(-1, 3)
    n = i.max() + 1
    g = coo_matrix((np.ones(2 * len(i)), (np.r_[i[:, 0], i[:, 1]], np.r_[i[:, 1], i[:, 2]])), (n, n))
    return connected_components(g, directed=False)[1][i[:, 0]], i


def cuplik(T, langkah):
    """Titik cuplikan di permukaan. Segitiga pipih hanya dicuplik sepanjang sisi panjangnya, jadi jumlah titik tidak meledak."""
    s = np.linalg.norm(np.roll(T, -1, 1) - T, axis=2)
    m = s.argmax(1)
    i = np.arange(len(T))
    A, B, C = T[i, m], T[i, (m + 1) % 3], T[i, (m + 2) % 3]
    L = s[i, m]
    tinggi = np.linalg.norm(np.cross(B - A, C - A), axis=1) / np.maximum(L, 1e-9)
    ku, kv = np.clip(np.ceil(L / langkah), 1, 400).astype(int), np.clip(np.ceil(tinggi / langkah), 1, 400).astype(int)
    out, idx = [], []
    for x in np.unique(ku * 1000 + kv):
        q = np.where(ku * 1000 + kv == x)[0]
        u, v = (w.ravel().astype(np.float32) for w in np.meshgrid(np.linspace(0, 1, x // 1000 + 1), np.linspace(0, 1, x % 1000 + 1), indexing="ij"))
        out.append(((A[q, None] * (1 - u[:, None]) + B[q, None] * u[:, None]) * (1 - v[:, None]) + C[q, None] * v[:, None]).reshape(-1, 3).astype(np.float32))
        idx.append(np.repeat(q, len(u)))
    return np.vstack(out), np.concatenate(idx)


def sambung(c, lab, n):
    """Kelompokkan komponen yang berbagi sel grid atau sel bertetangga."""
    c = c.astype(np.int64) + 1
    w = c.max(0) + 2
    kunci = np.unique(np.c_[(c[:, 0] * w[1] + c[:, 1]) * w[2] + c[:, 2], lab], axis=0)
    v, L = kunci[:, 0], kunci[:, 1]
    A, B = [], []
    for o in [(x, y, z) for x in (0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) >= (0, 0, 0)]:
        t = v + (o[0] * w[1] + o[1]) * w[2] + o[2]
        i = np.searchsorted(v, t)
        ok = (i < len(v)) & (v[np.minimum(i, len(v) - 1)] == t)
        A.append(L[ok]), B.append(L[i[ok]])
        i = np.searchsorted(v, t, "right") - 1
        A.append(L[ok]), B.append(L[i[ok]])
    A, B = np.concatenate(A), np.concatenate(B)
    s = np.where(v[1:] == v[:-1])[0]
    A, B = np.r_[A, L[s]], np.r_[B, L[s + 1]]
    return connected_components(coo_matrix((np.ones(len(A)), (A, B)), (n, n)), directed=False)[1]


rapi = lambda v: [round(float(x), 2) for x in v]


def sinar(o, d, T, maks=9.0):
    """Jarak kena terdekat satu sinar terhadap segitiga T, atau inf."""
    a, e1, e2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    h = np.cross(d, e2)
    det = (e1 * h).sum(1)
    with np.errstate(divide="ignore", invalid="ignore"):
        s = o - a
        u = (s * h).sum(1) / det
        q = np.cross(s, e1)
        v, r = (q @ d) / det, (e2 * q).sum(1) / det
        ok = (np.abs(det) > 1e-12) & (u >= 0) & (v >= 0) & (u + v <= 1) & (r > 0.008) & (r < maks)
    return r[ok].min() if ok.any() else np.inf


def periksa(f):
    f = Path(f)
    g, h = Glb(f), []
    objek, tingkat = f.stem.rsplit("_", 1)
    S = list(g.segitiga())
    T = np.concatenate([t for _, _, t in S]).astype(np.float32)
    kode, MT = np.repeat(np.arange(len(S), dtype=np.int32), [len(t) for *_, t in S]), [m for _, m, _ in S]
    S = [(n, m, None) for n, m, _ in S]
    nama = lambda o: "/".join(S[kode[np.argmax(o)]][:2])
    z = T[..., 2].min()
    if abs(z) > 0.002:
        h.append(("tanah", f"z terendah {z:+.3f} m"))
    # roda
    roda = {}
    for n, m, t in g.segitiga(lambda s: s.startswith(("Wheel_", "Roda_", "Ban_")), lokal=True):
        roda.setdefault(n, []).append((m, t))
    for n, q in roda.items():
        v = np.concatenate([t.reshape(-1, 3) for _, t in q])  # sumbu glTF: poros roda = X
        a, b = v.min(0), v.max(0)
        ry, rz = (b - a)[1] / 2, (b - a)[2] / 2
        if abs(ry - rz) > 0.01 * max(1, ry / 0.4):
            h.append(("roda", f"{n} tidak bulat ({ry:.3f} x {rz:.3f})"))
        if max(abs(a + b)[1:]) / 2 > 0.006 * max(1, ry / 0.4):
            h.append(("roda", f"{n} meleset {max(abs(a + b)[1:]) / 2:.3f} m dari poros"))
    sisi = lambda q: {m: (np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2, np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 0] / 2) for m, t in ((m, np.concatenate([t for x, t in q if x == m])) for m in {m for m, _ in q})}
    for n in roda:
        k = n[:-1] + "R"
        if n.endswith("L") and k in roda:
            L, R = sisi(roda[n]), sisi(roda[k])
            for m in set(L) | set(R):
                x, y = (np.clip(-L[m][1], 0, None).sum() if m in L else 0), (np.clip(R[m][1], 0, None).sum() if m in R else 0)
                if abs(x - y) > 0.12 * max(x, y) + 1e-3:
                    h.append(("roda", f"{n}/{k} beda di muka luar, {m}: {x:.3f} lawan {y:.3f} m2"))
    # pelat nomor
    p = np.array([m.startswith("KT_Plat") for m in MT])[kode]
    if p.any():
        l, _ = bagian(T[p])
        a, b = np.full((l.max() + 1, 3), 9e9), np.full((l.max() + 1, 3), -9e9)
        np.minimum.at(a, l, T[p].min(1)), np.maximum.at(b, l, T[p].max(1))
        d = b - a
        ok = (d[:, 0] > 0.2) & (d[:, 0] < 0.6) & (d[:, 2] > 0.06) & (d[:, 2] < 0.2)
        p[np.where(p)[0][~ok[l]]] = False
    if p.any():
        tg = (T[..., 1].max() + T[..., 1].min()) / 2
        for s in (1, -1):
            nrm = np.cross(T[p][:, 1] - T[p][:, 0], T[p][:, 2] - T[p][:, 0])
            q = T[p][nrm[:, 1] * s > 0.5 * np.linalg.norm(nrm, axis=1)]
            q = q[(q.mean(1)[:, 1] - tg) * s > 0]
            if not len(q) :
                continue
            c = q.mean(1)
            w = np.abs(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 1])
            c = c[np.argsort(-w)[:24]]
            tutup = [sinar(o, np.array([0, s, 0.0]), T, 6) for o in c]
            n = np.isfinite(tutup).mean()
            if n > 0.34:
                h.append(("pelat", f"{'depan' if s > 0 else 'belakang'} tertutup {n:.0%} (penghalang {np.min(tutup):.3f} m di depannya)"))
    # poros putar
    anak = collections.defaultdict(list)
    for i, j in g.induk.items():
        anak[j].append(i)
    kotak = {}
    for n in {n for n, *_ in S}:
        o = np.array([x[0] == n for x in S])[kode]
        kotak[n] = (T[o].min((0, 1)), T[o].max((0, 1)))
    for i, n in enumerate(g.simpul):
        e = n.get("extras", {})
        if e.get("gerak") != "putar":
            continue
        q, turun = [i], []
        while q:
            x = q.pop()
            turun.append(x), q.extend(anak[x])
        B = [kotak[g.simpul[x]["name"]] for x in turun if g.simpul[x].get("name") in kotak]
        if B:
            a, b = np.min([x for x, _ in B], 0), np.max([x for _, x in B], 0)
            c = (g.B @ g.dunia(i))[:3, 3]
            if "poros" in e:
                c = np.asarray(e["poros"], float)
            q = np.maximum(0, np.maximum(a - c, c - b))
            s = e.get("sumbu_gerak") or {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}.get(e.get("sumbu"), (0, 0, 0))
            s = np.asarray(s, float)
            d = np.linalg.norm(q - s * (q @ s))  # jarak ke garis sumbu; geser sepanjang sumbu tidak masalah
            if d > 0.05 + 0.04 * np.linalg.norm(b - a):
                h.append(("poros", f"{n['name']} berjarak {d:.2f} m dari geometrinya"))
    # melayang dan terbalik
    lab, idx = bagian(T)
    n = lab.max() + 1
    uk = np.linalg.norm(T.max((0, 1)) - T.min((0, 1)))
    lk = float(np.clip(uk / 260, 0.012, 0.35))
    if n > 1:
        sel, V, Q = max(lk, 0.02), [], []
        o0 = T.min((0, 1))
        for q in np.array_split(np.arange(len(T)), len(T) // 20000 + 1):  # per potong, sel ganda dibuang supaya hemat memori
            P, it = cuplik(T[q], sel * 0.9)
            c = np.unique(np.c_[np.floor((P - o0) / sel).astype(np.int32), lab[q][it]], axis=0)
            V.append(c[:, :3]), Q.append(c[:, 3])
        G = sambung(np.vstack(V), np.concatenate(Q), n)
        rendah = np.full(n, 9e9)
        np.minimum.at(rendah, lab, T[..., 2].min(1))
        dasar = {G[i] for i in range(n) if rendah[i] < 0.03}
        for k in sorted(set(G) - dasar):
            c = np.where(G == k)[0]
            o = np.isin(lab, c)
            a, b = T[o].min((0, 1)), T[o].max((0, 1))
            if (b - a).max() > 0.04:
                dekat = ~o & ((T.min(1) < b + 1.5) & (T.max(1) > a - 1.5)).all(1)
                P, Q2 = cuplik(T[o][:4000], sel)[0], cuplik(T[dekat][:60000], max(sel, 0.04))[0] if dekat.any() else None
                jr = cKDTree(Q2).query(P[:: len(P) // 3000 + 1])[0].min() if Q2 is not None else 9.0
                if jr > (0.25 if "/alam/" in f.as_posix() and "Daun" in nama(o) else 0.03):
                    h.append(("melayang", f"{nama(o)} celah {jr:.2f} m, ukuran {rapi(b - a)} di {rapi((a + b) / 2)}"))
    e = np.sort(np.stack([idx, np.roll(idx, -1, 1)], -1).reshape(-1, 2), 1)
    _, inv, cnt = np.unique(e, axis=0, return_inverse=True, return_counts=True)
    genap = np.ones(n, bool)
    np.logical_and.at(genap, np.repeat(lab, 3), (cnt[inv.ravel()] % 2 == 0))
    ref = np.zeros((n, 3))
    np.add.at(ref, lab, T.mean(1))
    ref /= np.bincount(lab, minlength=n)[:, None]
    D = T - ref[lab][:, None]
    vol = np.bincount(lab, np.einsum("ij,ij->i", D[:, 0], np.cross(D[:, 1], D[:, 2])) / 6, n)
    for k in np.where(genap & (vol < -1e-6))[0]:
        o = lab == k
        a, b = T[o].min((0, 1)), T[o].max((0, 1))
        if (b - a).max() > 0.02 * uk:
            h.append(("terbalik", f"{nama(o)} ukuran {rapi(b - a)} di {rapi((a + b) / 2)}"))
    return f.relative_to(K).as_posix(), len(T), h


if __name__ == "__main__":
    a = sys.argv[1:]
    ambil = lambda k, d: a.pop(a.index(k) + 1) if k in a else d
    dalam, j = ambil("--dalam", "glb_v2"), int(ambil("--j", 4))
    ulang = "--ulang" in a  # periksa lagi walau berkas tidak berubah
    a = [x for x in a if not x.startswith("--")]
    F = [f for f in sorted((K / dalam).glob("*/*.glb")) if not a or f.stem.rsplit("_", 1)[0] in a]
    arsip = K / dalam / "info" / "_periksa.json"
    arsip.parent.mkdir(exist_ok=True)
    semua = json.loads(arsip.read_text("utf-8")) if arsip.exists() else {}
    kunci = {f.relative_to(K).as_posix(): f.stat().st_mtime for f in F}
    kerja = [f for f in F if ulang or semua.get(f.relative_to(K).as_posix(), {}).get("waktu") != kunci[f.relative_to(K).as_posix()]]
    simpan = lambda: arsip.write_text(json.dumps(semua, ensure_ascii=False, indent=0), "utf-8")
    with ProcessPoolExecutor(j) as ex:
        for i, (n, tri, h) in enumerate(ex.map(periksa, sorted(kerja, key=lambda f: -f.stat().st_size))):
            semua[n] = dict(waktu=kunci[n], tri=tri, temuan=h)
            if i % 20 == 19:
                simpan()
    simpan()
    hasil = {n: semua[n]["temuan"] for n in kunci}
    jenis = collections.Counter(k for h in hasil.values() for k, _ in h)
    print(f"{len(hasil)} GLB ({len(kerja)} baru diperiksa), bersih {sum(not h for h in hasil.values())}, temuan {dict(jenis)}")
