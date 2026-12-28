"""Tekstur kulit di bawah bulu: warna, normal, ORM. Hidung, kelopak, bibir, telapak, dan cakar terlihat langsung. python tekstur_kulit.py [2048|4096]
python tekstur_kulit.py 2048 ringan -> textures/ringan/ (1024): bulu pendek dilukis di kulit karena lembar bulunya sedikit."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts"))
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
from scipy import ndimage
import corak, tubuh
from bentuk import Paralel
from corak import S
from raster import ambil, derau, fbm, isi, raster

RINGAN = "ringan" in sys.argv


def helai(p):
    """Goresan bulu: derau halus yang diseret sepanjang arah tumbuh."""
    d = corak.arah(p)
    d = d + (fbm(p * 38, 2, 5)[:, None] - .5) * .6 * np.array((1.0, .4, .4))
    a = sum(derau((p + d * k * .0018) * 820, 3) for k in range(-3, 4)) / 7
    b = sum(derau((p + d * k * .005) * 300, 4) for k in range(-3, 4)) / 7
    return np.stack([(a - .5) * 3.0, (b - .5) * 2.4], 1).astype(np.float32)


def permukaan(p, bag, bulu, ao, nz):
    """Warna linear, kekasaran, dan tinggi untuk normal halus."""
    c, u = corak.warna(p)
    kep = corak.letak(p)[5][:, None]                     # di muka disamakan dengan bulu pendeknya supaya tidak berbercak
    c = c * (.95 - .25 * kep) + u * (.30 - .08 * kep)
    c = c * (1 - .55 * corak.perut(p)[:, None])
    pendek = S(.044, .030, corak.panjang(p))[:, None] if RINGAN else 0
    c = c * (1 - .26 * pendek) * (1 + pendek * np.array((.05, -.01, -.08)))      # setara warna lembar bulu di atasnya
    gundul = corak.hidung(p)
    n1, n2, bintik = fbm(p * 60, 3, 41), fbm(p * 260, 2, 42), derau(p * 700, 43)
    sel = np.abs(derau(p * 420, 44) - .5) * 2      # kulit hidung dan telapak berbintil
    sol = S(.030, .012, p[:, 2]) * S(-.55, -.85, nz) * (bag == 0)
    bibir = corak.mulut(p) * (bag == 0)
    if RINGAN:                                           # tanpa bulu pendek di atasnya, bibir di balik sudut mulut terbaca sebagai garis di pipi
        bibir = bibir * S(.136, .116, tubuh.sv(p)[0])
    kelopak = corak.garis_mata(p, .0032) * (bag == 0)
    lubang = corak.lubang(p) * (bag == 0)
    rongga, lidah = (q * (bag == 0) for q in corak.mulut_dalam(p))
    c = c * np.exp((bulu[:, 0] * .42 + bulu[:, 1] * .34)[:, None] * (1 + .7 * pendek))
    gelap = np.array((.0125, .0105, .0105)) * (.7 + .6 * n1[:, None])
    for w, t in ((bibir, gelap), (kelopak * .92, gelap * 1.1), (gundul, gelap * 1.15), (sol, np.array((.034, .025, .021)) * (.6 + .8 * n1[:, None])),
                 (rongga, np.array((.150, .040, .036)) * (.55 + .8 * n1[:, None])), (lidah, np.array((.300, .092, .085)) * (.7 + .5 * n1[:, None]))):
        c = c * (1 - w[:, None]) + t * w[:, None]
    kulit = np.clip(np.maximum.reduce([gundul, sol, bibir, kelopak, rongga]), 0, 1)
    ro = (.94 if RINGAN else .74) + .05 * bulu[:, 0]
    ro = ro * (1 - kulit) + kulit * (.54 + .10 * n1) + .16 * bibir
    ro = ro - gundul * .06 + .4 * lubang + .45 * kelopak + .08 * rongga + .30 * gundul * S(-.008, -.016, tubuh.sv(p)[1])
    c = c * (1 - .9 * lubang)[:, None]
    h = (bulu[:, 0] * .7 + bulu[:, 1] * .6) * (1 - kulit) + kulit * (.55 * sel + .4 * n2) * np.maximum(gundul, sol) * 1.5
    s, v, _ = tubuh.sv(p)
    dalam = S(.085, .150, s) * rongga                 # makin ke tenggorokan makin gelap
    c = c * (1 - .93 * dalam)[:, None]
    gi = bag >= 3
    if gi.any():
        q = p[gi]
        st, vt = tubuh.putar_rahang(s[gi], v[gi], -tubuh.BUKA)
        t = np.where(bag[gi] == 3, tubuh.bibir(s[gi]) + .010 - v[gi], vt - tubuh.bibir(st) + .012) / .034
        t = np.clip(t, 0, 1)[:, None]
        urat = derau(np.stack([q[:, 0] * 700, q[:, 1] * 700, q[:, 2] * 90], 1), 52)[:, None]
        c[gi] = (np.array((.24, .135, .052)) * (1 - t) ** 1.5 + np.array((.62, .51, .35)) * (1 - (1 - t) ** 1.5)) * (.82 + .3 * urat)
        ro[gi], h[gi] = .26 + .10 * urat[:, 0], urat[:, 0] * .3
    ku = bag == 2
    if ku.any():
        q = p[ku]
        depan = -q[:, 1] > 0
        pangkal = np.where(depan, .500, -.385)
        t = np.clip((-q[:, 1] - pangkal) / np.where(depan, .072, .044), 0, 1)
        urat = derau(np.stack([q[:, 0] * 900, q[:, 1] * 55, q[:, 2] * 500], 1), 51)
        c[ku] = (np.array((.024, .017, .013)) * (1 - t[:, None]) + np.array((.20, .150, .105)) * t[:, None]) * (.65 + .7 * urat[:, None])
        ro[ku] = .40 + .14 * urat
        h[ku] = urat * .8
    c = c * (.62 + .38 * np.clip(ao, 0, 1) ** 1.2)[:, None]
    return c.astype(np.float32), ro.astype(np.float32), h.astype(np.float32)


def _satu(a):
    return permukaan(*a)


def panggang(d, uv, tri, vt, V, bagian, rn, t0):
    """Normal dan bayangan lekuk dari medan bentuk."""
    R, C, T, B = raster(uv, tri, rn)
    p = (V[vt[T]] * B[..., None]).sum(1)
    N, G = ambil(d["N"], tri, T, B), ambil(d["T"], tri, T, B)
    N /= np.linalg.norm(N, axis=1)[:, None]
    G -= N * (N * G).sum(1)[:, None]
    G /= np.linalg.norm(G, axis=1)[:, None]
    H = np.cross(N, G) * d["S"][tri[T, 0]][:, None]
    # normal medan dan bayangan dihitung di titik mesh (muka rapat, jarak titik 1-2 mm), lalu diratakan ke teksel
    badan = np.load("data/badan.npz")
    nb, Nt, at = len(badan["V"]), np.zeros((len(V), 3)), np.ones(len(V))
    Nt[:nb] = badan["N"]
    field = Paralel(tubuh.medan, 5)
    at[:nb] = sum(w * np.clip(field(badan["V"] + badan["N"] * h) / h, 0, 1) for h, w in ((.006, .35), (.016, .35), (.045, .30)))
    field.tutup()
    M = (Nt[vt[T]] * B[..., None]).sum(1)
    M /= np.linalg.norm(M, axis=1)[:, None] + 1e-9
    pakai = (bagian[vt[T, 0]] == 0) & (p[:, 2] > .006) & ((M * N).sum(1) > .3)
    M[~pakai] = N[~pakai]
    ao = (at[vt[T]] * B).sum(1)
    print(f"normal {time.time()-t0:.0f}s teksel {len(p)}", flush=True)
    ada = np.zeros((rn, rn), bool)
    ada[R, C] = True
    peta = np.zeros((rn, rn, 5), np.float32)
    peta[R, C] = np.c_[(M * G).sum(1), (M * H).sum(1), (M * N).sum(1), ao, M[:, 2]]
    return isi(peta, ada)


def main():
    res = int(sys.argv[1]) if len(sys.argv) > 1 else 4096
    t0 = time.time()
    d = np.load("data/kulit_uv.npz")
    uv, tri, lv, V, bagian = d["uv"], d["tri"], d["lv"], d["V"].astype(np.float32), d["bagian"]
    vt, rn = lv[tri], min(res, 2048)
    simpanan = os.path.join(os.environ.get("TEMP", "."), f"beruang2_peta_{rn}_{int(os.path.getmtime('data/kulit_uv.npz'))}.npy")
    if os.path.exists(simpanan):  # bagian yang lama; hanya berubah kalau bentuknya berubah
        peta = np.load(simpanan)
    else:
        peta = panggang(d, uv, tri, vt, V, bagian, rn, t0)
        np.save(simpanan, peta)
    R, C, T, B = raster(uv, tri, res)
    if res != rn:
        peta = np.stack([ndimage.zoom(peta[..., k], res // rn, order=1, grid_mode=True, mode="nearest") for k in range(5)], -1)
    ada = np.zeros((res, res), bool)
    ada[R, C] = True
    p, bag = (V[vt[T]] * B[..., None]).sum(1).astype(np.float32), bagian[vt[T, 0]]
    ao, nz = peta[R, C, 3], peta[R, C, 4]
    n = 300000
    with ProcessPoolExecutor(5) as ex:
        bulu = np.concatenate(list(ex.map(helai, [p[i:i + n] for i in range(0, len(p), n)])))
        L = list(ex.map(_satu, [(p[i:i + n], bag[i:i + n], bulu[i:i + n], ao[i:i + n], nz[i:i + n]) for i in range(0, len(p), n)]))
    c, ro, h = (np.concatenate(x) for x in zip(*L))
    print(f"warna {time.time()-t0:.0f}s", flush=True)
    img = np.zeros((res, res, 3), np.float32)
    img[R, C] = np.clip(c, 0, 1)
    img = np.where(img <= .0031308, img * 12.92, 1.055 * np.maximum(img, 1e-6) ** (1 / 2.4) - .055)
    os.makedirs("textures/ringan", exist_ok=True)

    def simpan(a, nama, q):
        g = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)[::-1])
        if RINGAN:
            g, q = g.resize((g.width // 2, g.height // 2), Image.LANCZOS), 86
        g.save(f"textures/{'ringan/' if RINGAN else ''}{nama}", quality=q, subsampling=0)

    if RINGAN:
        g = Image.open("textures/helai.png")
        g.resize((g.width // 2, g.height // 2), Image.LANCZOS).save("textures/ringan/helai.png", optimize=True)
    simpan(isi(img, ada), "kulit_warna.jpg", 90)
    tinggi = np.zeros((res, res), np.float32)
    tinggi[R, C] = h
    gy, gx = np.gradient(isi(tinggi, ada))
    m = peta[..., :3].copy()
    m[..., 0] -= gx * .30
    m[..., 1] -= gy * .30
    m /= np.linalg.norm(m, axis=2)[..., None] + 1e-9
    simpan(m * .5 + .5, "kulit_normal.jpg", 91)
    orm = np.zeros((res, res, 3), np.float32)
    orm[R, C, 0], orm[R, C, 1] = np.clip(ao, 0, 1) ** .8, np.clip(ro, .2, 1)
    simpan(isi(orm, ada)[::2, ::2], "kulit_orm.jpg", 88)
    print(f"selesai {time.time()-t0:.0f}s, terisi {ada.mean():.1%}")


if __name__ == "__main__":
    os.makedirs("textures", exist_ok=True)
    main()
