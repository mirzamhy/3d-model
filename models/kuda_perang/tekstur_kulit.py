"""Tekstur kulit kuda: warna abu-abu totol, normal (otot, urat, bulu), ORM. python tekstur_kulit.py [2048|4096]"""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts"))
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree
import tubuh
from bentuk import Paralel
from raster import ambil, derau, fbm, isi, raster

L = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1)
S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(L(a, b, x))


def arah_bulu(p):
    """Arah tumbuh bulu: dari moncong ke poll, leher ke badan, badan ke belakang-bawah, kaki ke bawah."""
    f, z, x = -p[:, 1], p[:, 2], p[:, 0]
    d = np.stack([np.zeros_like(f), np.full_like(f, .9), np.full_like(f, -.35)], 1)
    kaki = S(1.0, .75, z)[:, None]
    d = d * (1 - kaki) + np.array((0, .08, -1.0)) * kaki
    q = np.stack([f, z], 1) - tubuh.POLL
    s = q @ tubuh.HD
    kepala = (S(1.55, 1.70, z + .55 * (f - .85)) * S(.80, .90, f))[:, None]
    d = d * (1 - kepala) + np.array((0, tubuh.HD[0], -tubuh.HD[1])) * kepala
    return d / (np.linalg.norm(d, axis=1)[:, None] + 1e-9)


def helai(p):
    """Goresan bulu: derau halus yang diseret sepanjang arah tumbuh."""
    d = arah_bulu(p)
    acc = 0
    goyang = (fbm(p * 38, 2, 5)[:, None] - .5) * .5
    d = d + goyang * np.array((1.0, .4, .4))
    for k in range(-4, 5):
        acc = acc + derau((p + d * k * .0021) * 780, 3)
    a = acc / 9
    acc = 0
    for k in range(-3, 4):
        acc = acc + derau((p + d * k * .005) * 300, 4)
    return np.stack([(a - .5) * 3.0, (acc / 7 - .5) * 2.4], 1).astype(np.float32)


def pecah(fn, p, ex, n=400000):
    return np.concatenate(list(ex.map(fn, [p[i:i + n] for i in range(0, len(p), n)])))


def warna(p, bag, N, ao, pohon, acak, bulu):
    f, z, x = -p[:, 1], p[:, 2], np.abs(p[:, 0])
    q = np.stack([f, z], 1) - tubuh.POLL
    s, v = q @ tubuh.HD, q @ tubuh.HN
    kepala = S(.80, .90, f + .25 * (z - 1.75)) * (z > 1.3)
    n1, n2 = fbm(p * 5.5, 4, 11), fbm(p * 24, 3, 21)
    # totol: pulau terang dipisahkan jaring gelap
    w = p + (np.stack([derau(p * 26, k) for k in (31, 32, 33)], 1) - .5)  * .012 + (np.stack([derau(p * 75, k) for k in (34, 35, 36)], 1) - .5) * .009
    d, i = pohon.query(w, k=3, workers=-1)
    jari = .0105 + .0075 * acak[i]
    totol = np.clip((np.exp(-(d / jari) ** 2) * (.45 + .55 * acak[(i * 7 + 3) % len(acak)])).sum(1), 0, 1) ** .85
    kuat = S(.62, 1.10, z) * (1 - .75 * kepala) * (1 - .55 * S(1.45, 1.75, z) * S(.3, .6, f)) * S(.30, .62, fbm(p * 3.1, 3, 61)) * 1.05
    dasar = .062 + .055 * S(.35, .7, n1) + .040 * S(1.05, 1.5, z) + .020 * (n2 - .5)
    lum = dasar * (1 - .15 * kuat) + kuat * totol * .150
    # muka lebih terang di pipi, gelap di moncong dan sekitar mata
    lum = lum * (1 - kepala) + kepala * (.095 + .10 * n1 + .03 * totol)
    lum *= 1 - .45 * S(.12, .02, x) * S(1.40, 1.55, z) * S(.2, -.2, f)        # garis punggung
    kaki = S(.98, .50, z)
    lum = lum * (1 - kaki) + kaki * (.016 + .014 * n2)
    moncong = S(.47, .585, s + .05 * (n2 - .5)) * kepala
    mata = np.exp(-(((s - .205) / .040) ** 2 + ((v + .058) / .034) ** 2)) * kepala * S(.05, .09, x)
    gelap = np.maximum(moncong, .85 * mata)
    c = lum[:, None] * np.array((1.0, .985, .975))
    c = c * (1 - .12 * kaki[:, None] * np.array((0, .5, 1.0)))
    c = c * (1 - gelap[:, None]) + gelap[:, None] * np.array((.030, .026, .027)) * (1 + .8 * (n2[:, None] - .5))
    # lubang hidung dan celah mulut kemerahan gelap, telinga dalam gelap
    c *= (.35 + .65 * np.clip(ao, 0, 1) ** 1.3)[:, None]
    c *= np.exp(bulu[:, 0] * .42 + bulu[:, 1] * .34)[:, None] ** (1 - .75 * gelap[:, None])
    rough = .64 - .16 * gelap + .06 * bulu[:, 0] + .10 * (n2 - .5)
    te = bag == 1
    if te.any():
        c[te] = (.050 + .05 * n1[te])[:, None] * np.array((1, .97, .95)) * np.exp(bulu[te, 0] * .45)[:, None]
        rough[te] = .7
    ku = bag == 2
    if ku.any():
        P = p[ku]
        a = np.arctan2(P[:, 0] - np.sign(P[:, 0]) * .1375, -P[:, 1] - np.where(P[:, 1] < 0, .43, -.92))
        urat = derau(np.stack([a * 34, P[:, 2] * 9, a * 0], 1), 51) * .6 + derau(np.stack([a * 90, P[:, 2] * 16, a * 0], 1), 52) * .4
        cincin = derau(np.stack([P[:, 2] * 210, a * 1.2, a * 0], 1), 53)
        atas = S(.050, .085, P[:, 2] - .02 * np.cos(a))
        h = .022 + .040 * urat * (1 - .4 * cincin) + .035 * atas
        c[ku] = h[:, None] * np.array((1.0, .90, .78))
        rough[ku] = .58 + .22 * cincin
    return c.astype(np.float32), rough.astype(np.float32)


def panggang(d, uv, tri, vt, V, bagian, rn, t0):
    # --- normal dan bayangan lekuk dari medan bentuk, 2048
    R, C, T, B = raster(uv, tri, rn)
    p = (V[vt[T]] * B[..., None]).sum(1)
    N, G = ambil(d["N"], tri, T, B), ambil(d["T"], tri, T, B)
    N /= np.linalg.norm(N, axis=1)[:, None]
    G -= N * (N * G).sum(1)[:, None]
    G /= np.linalg.norm(G, axis=1)[:, None]
    H = np.cross(N, G) * d["S"][tri[T, 0]][:, None]
    kulit = bagian[vt[T, 0]] == 0
    M, ao = N.copy(), np.ones(len(p), np.float32)
    field = Paralel(tubuh.medan)
    ps = field.project(p[kulit], None, 1, .004)
    g = field.gradient(ps, None, 3e-4)
    g /= np.linalg.norm(g, axis=1)[:, None] + 1e-9
    ok = (g * N[kulit]).sum(1) > .3
    g[~ok] = N[kulit][~ok]
    M[kulit] = g
    a = np.zeros(kulit.sum())
    for h, w in ((.010, .45), (.028, .35), (.065, .20)):
        a += w * np.clip(field(ps + g * h) / h, 0, 1)
    ao[kulit] = a
    field.tutup()
    print(f"normal {time.time()-t0:.0f}s teksel {len(p)}", flush=True)
    ada = np.zeros((rn, rn), bool)
    ada[R, C] = True
    peta = np.zeros((rn, rn, 4), np.float32)
    peta[R, C] = np.c_[(M * G).sum(1), (M * H).sum(1), (M * N).sum(1), ao]
    peta = isi(peta, ada)
    return peta, ada, R, C, T, B


def main():
    res = int(sys.argv[1]) if len(sys.argv) > 1 else 4096
    t0 = time.time()
    d = np.load("data/kulit_uv.npz")
    uv, tri, lv, V, bagian = d["uv"], d["tri"], d["lv"], d["V"].astype(np.float32), d["bagian"]
    vt = lv[tri]
    rn = min(res, 2048)
    simpanan = os.path.join(os.environ.get("TEMP", "."), f"kuda_peta_{rn}_{int(os.path.getmtime('data/kulit_uv.npz'))}.npy")
    if os.path.exists(simpanan):  # bagian yang lama; hanya berubah kalau bentuknya berubah
        peta = np.load(simpanan)
        R, C, T, B = raster(uv, tri, rn)
        ada = np.zeros((rn, rn), bool)
        ada[R, C] = True
    else:
        peta, ada, R, C, T, B = panggang(d, uv, tri, vt, V, bagian, rn, t0)
        np.save(simpanan, peta)
    # --- warna dan bulu, resolusi penuh
    if res != rn:
        R, C, T, B = raster(uv, tri, res)
        peta = np.stack([ndimage.zoom(peta[..., k], res // rn, order=1, grid_mode=True, mode="nearest") for k in range(4)], -1)
        ada = np.zeros((res, res), bool)
        ada[R, C] = True
    p = (V[vt[T]] * B[..., None]).sum(1).astype(np.float32)
    bag = bagian[vt[T, 0]]
    Nn = None
    rng = np.random.default_rng(7)
    benih = V[bagian == 0]
    pilih, sel = [], {}
    for i in rng.permutation(len(benih)):  # sebar titik totol berjarak minimal 30 mm
        k = tuple(np.floor(benih[i] / .026).astype(int))
        if any((k[0] + a, k[1] + b, k[2] + c) in sel and np.sum((benih[sel[(k[0] + a, k[1] + b, k[2] + c)]] - benih[i]) ** 2) < .026 ** 2
               for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1)):
            continue
        sel[k] = i
        pilih.append(i)
    pohon, acak = cKDTree(benih[pilih]), rng.random(len(pilih))
    with ProcessPoolExecutor(6) as ex:
        bulu = pecah(helai, p, ex)
    print(f"bulu {time.time()-t0:.0f}s", flush=True)
    ao = peta[R, C, 3]
    c, ro = np.empty((len(p), 3), np.float32), np.empty(len(p), np.float32)
    for i in range(0, len(p), 1000000):
        k = slice(i, i + 1000000)
        c[k], ro[k] = warna(p[k], bag[k], Nn, ao[k], pohon, acak, bulu[k])
    print(f"warna {time.time()-t0:.0f}s", flush=True)
    img = np.zeros((res, res, 3), np.float32)
    img[R, C] = np.clip(c, 0, 1)
    img = np.where(img <= .0031308, img * 12.92, 1.055 * np.maximum(img, 1e-6) ** (1 / 2.4) - .055)
    simpan = lambda a, nama, q: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)[::-1]).save(f"textures/{nama}", quality=q, subsampling=0)
    simpan(isi(img, ada), "kulit_warna.jpg", 90)
    tinggi = np.zeros((res, res), np.float32)
    kuat = np.where(bag == 2, .15, np.where(np.linalg.norm(c, axis=1) < .06, .55, 1.0))
    tinggi[R, C] = (bulu[:, 0] * .7 + bulu[:, 1] * .6) * kuat
    tinggi = isi(tinggi, ada)
    gy, gx = np.gradient(tinggi)
    n = peta[..., :3].copy()
    n[..., 0] -= gx * .30
    n[..., 1] -= gy * .30
    n /= np.linalg.norm(n, axis=2)[..., None] + 1e-9
    simpan(n * .5 + .5, "kulit_normal.jpg", 92)
    orm = np.zeros((res, res, 3), np.float32)
    orm[R, C, 0], orm[R, C, 1] = np.clip(ao, 0, 1) ** .8, np.clip(ro, .2, 1)
    orm = isi(orm, ada)[::2, ::2]
    simpan(orm, "kulit_orm.jpg", 88)
    print(f"selesai {time.time()-t0:.0f}s, terisi {ada.mean():.1%}")


if __name__ == "__main__":
    os.makedirs("textures", exist_ok=True)
    main()
