"""Bulu grizzly sebagai lembar jambul berujung runcing -> data/bulu.npz dan textures/helai.png. python rambut.py [pengali kerapatan]
python rambut.py ringan -> data/bulu_ringan.npz: lembar lebih sedikit, lebih lebar, dan dua ruas saja."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts"))
import numpy as np
from PIL import Image
from scipy import ndimage
import corak, tubuh
from bentuk import Paralel
from corak import S
from raster import fbm

RINGAN = "ringan" in sys.argv
KOL = 8  # kolom 0-4 jambul badan, 5-7 bulu pendek lurus untuk muka
rng = np.random.default_rng(31)


def tekstur(res=1024):
    """Keabuan + alfa: baris atas = akar. Warna sebenarnya datang dari warna titik."""
    w = 2 * res // KOL
    out = np.zeros((res, w * KOL, 2), np.float32)
    y, xs = np.arange(res) / res, np.arange(w)[None]
    for k in range(KOL):
        pendek = k >= 5
        a, c = np.zeros((res, w), np.float32), np.full((res, w), .6, np.float32)
        ikal = rng.uniform(-.07, .07)
        pusat = rng.uniform(.30, .70, 3)               # jambul terbelah menjadi beberapa ujung
        for j in range(44 if pendek else 74):
            x0 = rng.uniform(.06, .94)
            q = pusat[np.argmin(np.abs(pusat - x0) + rng.uniform(0, .12, 3))] + rng.normal(0, .035)
            ujung = np.clip(rng.normal(.70, .22) if pendek else rng.normal(.70, .20), .22, .99) * (1 - .22 * abs(x0 - .5))
            kumpul = x0 + (q - x0) * (.12 if pendek else .38) * y ** 1.4
            x = (kumpul + ikal * y ** 2 + .020 * np.sin(y * rng.uniform(3, 8) + rng.uniform(0, 7)) * y + rng.normal(0, .035) * y ** 2) * w
            tebal = rng.uniform(1.5, 3.4) * np.clip((ujung - y) / .75, 0, 1) ** .9 * (1.1 if pendek else 1)
            m = np.clip(tebal[:, None] - np.abs(xs - x[:, None]) + .5, 0, 1) * (y < ujung)[:, None]
            nada = (.52 + .58 * rng.random()) * (1 - .30 * np.abs(xs - x[:, None]) / (tebal[:, None] + .5))
            c = np.where(m > .35, nada, c)
            a = np.maximum(a, m)
        c = c * ((.74 + .26 * np.clip(y / .5, 0, 1)) if pendek else (.66 + .34 * np.clip(y / .5, 0, 1) ** .8))[:, None]
        i = ndimage.distance_transform_edt(a < .3, return_distances=False, return_indices=True)
        out[:, k * w:(k + 1) * w, 0], out[:, k * w:(k + 1) * w, 1] = c[tuple(i)], a
    s = np.clip(out[..., 0], 0, 1)
    s = np.where(s <= .0031308, s * 12.92, 1.055 * np.maximum(s, 1e-6) ** (1 / 2.4) - .055)
    Image.fromarray((np.stack([s, s, s, out[..., 1]], -1) * 255 + .5).astype(np.uint8)).save("textures/helai.png")


lebih_lebar = lambda h: np.interp(h, [.010, .045], [2.3, 2.1])
lebih_panjang = lambda h: np.interp(h, [.010, .045], [1.4, 1.12])


def sebar(V, F, N, kali):
    """Akar bulu: acak di permukaan, kerapatan mengikuti ukuran lembar, lalu yang terlalu berimpit dibuang."""
    T = np.vstack([F[:, [0, 1, 2]], F[F[:, 2] != F[:, 3]][:, [0, 2, 3]]])
    luas = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1) / 2
    c = V[T].mean(1)
    h = corak.panjang(c)
    lebar = np.interp(h, [.004, .010, .020, .045, .090], [.0036, .0052, .0082, .0170, .0260])
    lapis = np.interp(h, [.004, .010, .020, .045, .090], [4.0, 5.4, 6.8, 9.6, 9.8]) * kali
    if RINGAN:
        lebar, h = lebar * lebih_lebar(h), h * lebih_panjang(h)
        lapis = np.interp(h, [.004, .010, .020, .045, .090], [2.2, 2.6, 3.2, 4.8, 5.2]) * kali
    n = luas * lapis / (lebar * h)
    jml = rng.poisson(n)
    i = np.repeat(np.arange(len(T)), jml)
    r = rng.random((len(i), 2))
    b = r.sum(1) > 1
    r[b] = 1 - r[b]
    w = np.stack([1 - r.sum(1), r[:, 0], r[:, 1]], 1)
    p, nn = (V[T[i]] * w[..., None]).sum(1), (N[T[i]] * w[..., None]).sum(1)
    return p, nn / np.linalg.norm(nn, axis=1)[:, None]


def main():
    global rng
    t0 = time.time()
    if not RINGAN:
        tekstur()
    d = np.load("data/badan.npz")
    V, F, N = d["V"], d["F"], d["N"]
    A = lembar(*sebar(V, F, N, float(sys.argv[1]) if len(sys.argv) > 1 and not RINGAN else 1.0))
    # lapisan tambahan di perut, dengan acakan sendiri supaya bulu lain tidak berubah
    rng = np.random.default_rng(77)
    p, n = sebar(V, F, N, 1.6)
    k = rng.random(len(p)) < corak.perut(p) * S(.25, -.15, n[:, 2])
    B = lembar(p[k], n[k])
    B["F"] = B["F"] + len(A["V"])
    np.savez("data/bulu_ringan.npz" if RINGAN else "data/bulu.npz", **{q: np.concatenate([A[q], B[q]]) for q in A})
    print(f"bulu: {len(A['akar'])} lembar + {len(B['akar'])} di perut, {(len(A['F']) + len(B['F'])) * 2} segitiga, {time.time()-t0:.0f}s")


def lembar(p, N):
    larang = (corak.hidung(p, .036) > .05) | (corak.mulut(p) > .55) | (corak.mulut_dalam(p)[0] > .05) | ((p[:, 2] < .016) | (p[:, 2] < .038) & (N[:, 2] < -.35))
    larang |= corak.garis_mata(p, .0028) > .45
    if RINGAN:                                         # moncong dan jari cukup dari tekstur; sisanya harus rapat supaya tidak belang
        muka = corak.letak(p)[5]
        larang |= rng.random(len(p)) > S(.018, .030, corak.panjang(p)) * (1 - muka) + S(.0085, .0125, corak.panjang(p)) * muka
    p, N = p[~larang], N[~larang]
    m = len(p)
    L = corak.panjang(p) * np.clip(1 + rng.normal(0, .16, m), .6, 1.5)
    lebar = np.interp(L, [.004, .010, .020, .045, .090], [.0036, .0052, .0082, .0170, .0260]) * (1 + rng.normal(0, .15, m))
    if RINGAN:
        L0 = corak.panjang(p)
        L, lebar = L * lebih_panjang(L0), lebar * lebih_lebar(L0)
    D = corak.arah(p, N)
    W0 = np.cross(N, D)
    # belokan kecil yang bersama-sama dalam satu gerombol, plus acak per lembar
    z = (fbm(p * 11, 3, 71) - .5) * 1.25 + rng.normal(0, .16, m)
    D = D * np.cos(z)[:, None] + W0 * np.sin(z)[:, None]
    n = 3 if RINGAN else 4
    t = np.array((0, .45, 1.0) if RINGAN else (0, .30, .66, 1.0))
    angkat = np.interp(L, [.004, .012, .03, .06, .09], [.12, .14, .20, .27, .31]) * np.clip(1 + rng.normal(0, .25, m), .4, 1.6)
    angkat = angkat * (.55 + 1.0 * fbm(p * 9, 2, 72))
    tel, at = corak.telinga(p)                         # pinggir telinga: bulu berdiri, bukan terlipat
    angkat = angkat + tel * .42 * S(.026, .046, at)
    prof = np.array((0, .72, 1.0) if RINGAN else (0, .55, .92, 1.0))                # tegak di akar, rebah di ujung
    X = p[:, None] + D[:, None] * (L[:, None] * t)[..., None] + N[:, None] * ((angkat * L)[:, None] * prof)[..., None]
    X[..., 2] -= (L[:, None] * .16 * t ** 2) * (1 - np.abs(N[:, 2]))[:, None]
    X[:, 0] -= N * .0015
    field = Paralel(tubuh.medan)
    for j in range(1, n):                              # ikuti lengkung badan: tinggi di atas kulit dijaga
        q = X[:, j]
        for _ in range(2):
            f, g = field(q), field.gradient(q)
            g /= np.linalg.norm(g, axis=1)[:, None] + 1e-9
            q = q + g * (np.clip(angkat * L * prof[j], .0008, None) - f)[:, None] * .9
        X[:, j] = q
    X[..., 2] = np.maximum(X[..., 2], .0015 + .004 * rng.random((m, 1)))
    field.tutup()
    T = np.gradient(X, axis=1)
    T /= np.linalg.norm(T, axis=2)[..., None] + 1e-9
    seg = np.diff(X, axis=1)
    seg /= np.linalg.norm(seg, axis=2)[..., None] + 1e-9
    baik = (seg[:, 1:] * seg[:, :-1]).sum(2).min(1) > .2
    X, T, N, p, L, lebar = X[baik], T[baik], N[baik], p[baik], L[baik], lebar[baik]
    m = len(p)
    W = np.cross(T, N[:, None])
    W /= np.linalg.norm(W, axis=2)[..., None] + 1e-9
    U = np.cross(W, T)
    miring = rng.normal(0, .22, m)[:, None, None]
    W, U = W * np.cos(miring) + U * np.sin(miring), U * np.cos(miring) - W * np.sin(miring)
    U *= np.sign((U * N[:, None]).sum(2))[..., None]
    b = (lebar[:, None] * np.array((.85, 1.0, .85) if RINGAN else (.85, 1.0, 1.0, .85)) / 2)[..., None]
    P = np.stack([X - W * b, X + W * b], 2)            # (m, 4, 2, 3)
    pendek = L < .036
    kol = np.where(pendek, rng.integers(5, KOL, m), rng.integers(0, 5, m))
    balik = rng.random(m) < .5
    u = np.stack([np.where(balik, .97, .03), np.where(balik, .03, .97)], 1)
    uv = np.stack([np.broadcast_to(((kol[:, None] + u) / KOL)[:, None], (m, n, 2)), np.broadcast_to((1 - t * .985 - .006)[None, :, None], (m, n, 2))], -1)
    # normal: kebanyakan normal badan supaya cahaya jatuh lembut, sedikit condong per lembar
    NN = N[:, None, None] * 1.0 + U[:, :, None] * (.24 * S(.004, .03, L))[:, None, None, None] + np.stack([-W, W], 2) * .16
    NN /= np.linalg.norm(NN, axis=-1)[..., None]
    c0, c1 = corak.warna(p)
    beda = np.exp((rng.normal(0, .07, m) + .60 * (fbm(p * 16, 3, 73) - .5)) * (.25 + .75 * S(.010, .04, L)))[:, None]
    # bulu sangat pendek di moncong berwarna rata supaya ujungnya tidak tampak seperti serpihan
    k = np.array((0, .40, 1.0) if RINGAN else (0, .22, .62, 1.0))[None, :, None] * (.18 + .82 * S(.014, .046, L))[:, None, None]
    c = ((c0 * 1.52)[:, None] * (1 - k) + (c1 * 1.55)[:, None] * k) * beda[:, None]
    c = np.repeat(c[:, :, None], 2, 2)
    i = np.arange(m * n * 2).reshape(m, n, 2)
    F = np.stack([i[:, :-1, 0], i[:, 1:, 0], i[:, 1:, 1], i[:, :-1, 1]], -1).reshape(-1, 4)
    V, NN = P.reshape(-1, 3), NN.reshape(-1, 3)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 0]])
    s = (fn * NN[F].mean(1)).sum(1) < 0
    F[s] = F[s][:, ::-1]
    return dict(V=V.astype(np.float32), F=F.astype(np.int32), uv=uv.reshape(-1, 2).astype(np.float32), N=NN.astype(np.float32),
                warna=np.clip(c, 0, 1).reshape(-1, 3).astype(np.float32), akar=p.astype(np.float32), kepala=corak.letak(p)[5].astype(np.float32))


if __name__ == "__main__":
    main()
