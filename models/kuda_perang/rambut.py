"""Surai, ekor, dan bulu kaki sebagai lembar helai -> data/rambut.npz dan textures/helai.png. python rambut.py"""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts"))
import numpy as np
from PIL import Image
from scipy import ndimage
import tubuh
from bentuk import P, PP, Paralel, spline

KOL = 6  # jumlah variasi helai pada tekstur; dua terakhir untuk bulu kaki
rng = np.random.default_rng(23)


def tekstur(res=1024):
    """RGBA: baris atas = akar. Helai menipis dan berakhir di panjang yang berbeda."""
    w = res // KOL
    out = np.zeros((res, w * KOL, 4), np.float32)
    y = np.arange(res) / res
    for k in range(KOL):
        kaki = k >= KOL - 2
        a, c = np.zeros((res, w), np.float32), np.zeros((res, w), np.float32)
        xs = np.arange(w)[None]
        for j in range(78 if not kaki else 95):
            x0 = rng.uniform(.07, .93)
            ujung = np.clip(rng.normal(.86, .12), .45, .99)
            kumpul = (x0 - .5) * (1 - (.15 if kaki else .55) * y ** 1.5) + .5
            x = (kumpul + .035 * np.sin(y * rng.uniform(3, 9) + rng.uniform(0, 7)) * y + rng.normal(0, .05) * y ** 2) * w
            tebal = rng.uniform(1.5, 3.1) * (.62 if kaki else 1) * np.clip((ujung - y) / .35, 0, 1) ** .6
            m = np.clip(tebal[:, None] - np.abs(xs - x[:, None]) + .5, 0, 1) * (y < ujung)[:, None]
            t = rng.random()
            nada = (.55 + .75 * t) * (1 - .35 * np.abs(xs - x[:, None]) / (tebal[:, None] + .5))
            c = np.where(m > .35, nada, c)
            a = np.maximum(a, m)
        g = np.clip(y, 0, 1)[:, None]
        if kaki:
            lum = c * (.055 + .23 * g ** 1.2)
            rgb = lum[..., None] * np.array((1.0, .97, .92))
        else:
            lum = c * (.017 + .105 * g ** 1.9 + (.030 if k == 2 else 0))
            rgb = lum[..., None] * np.array((1.0, .96, .93))
        i = ndimage.distance_transform_edt(a < .3, return_distances=False, return_indices=True)
        rgb = rgb[tuple(i)]
        out[:, k * w:(k + 1) * w, :3], out[:, k * w:(k + 1) * w, 3] = rgb, a
    s = out[..., :3]
    out[..., :3] = np.where(s <= .0031308, s * 12.92, 1.055 * np.maximum(s, 1e-6) ** (1 / 2.4) - .055)
    Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)).resize((res, res), Image.LANCZOS).save("textures/helai.png")


def jatuh(field, akar, arah, panjang, n, jarak, luwes=.30, gravitasi=(0, 0, -1.0), putar=None, selip=None):
    """Alirkan helai dari akar: arah dibelokkan gravitasi, titik ditahan di luar kulit sejauh `jarak`."""
    m = len(akar)
    ds = (panjang / (n - 1))[:, None]
    p, d = akar.copy(), arah / np.linalg.norm(arah, axis=1)[:, None]
    X, G = [p.copy()], []
    g0 = np.asarray(gravitasi, float)
    for i in range(1, n):
        d = d * (1 - luwes) + g0 * luwes
        if putar is not None:
            d = d + putar(i / (n - 1))
        d /= np.linalg.norm(d, axis=1)[:, None]
        p = p + d * ds
        dekat = np.interp((i / (n - 1)) * panjang, *selip) if selip else 1e9  # diselipkan di bawah pelat leher
        for _ in range(2):
            f, g = field(p), field.gradient(p)
            g /= np.linalg.norm(g, axis=1)[:, None] + 1e-9
            naik = np.clip(np.minimum(jarak * min(1, i / 2), dekat) - f, 0, None)
            p = p + g * naik[:, None]
        q = p - X[-1]
        d = q / (np.linalg.norm(q, axis=1)[:, None] + 1e-9)
        X.append(p.copy())
    X = np.stack(X, 1)
    for _ in range(4):  # luruskan tekukan di lipatan leher dan rahang
        X[:, 2:-1] += .5 * ((X[:, 1:-2] + X[:, 3:]) / 2 - X[:, 2:-1])
    return X


def lembar(X, N, lebar, kolom, ikat, V, F, UV, NN, IK, lengkung=.18):
    """Ubah garis menjadi pita selebar `lebar`, dua kolom, sedikit melengkung."""
    m, n = X.shape[:2]
    T = np.gradient(X, axis=1)
    T /= np.linalg.norm(T, axis=2)[..., None] + 1e-9
    W = np.cross(T, N)
    W /= np.linalg.norm(W, axis=2)[..., None] + 1e-9
    U = np.cross(W, T)
    t = np.linspace(0, 1, n)
    prof = np.interp(t, [0, .12, .5, 1], [.62, .95, 1.0, .55])[None, :, None]
    b = lebar[:, None, None] * prof / 2
    base = sum(len(v) for v in V)
    P3 = np.stack([X - W * b, X + U * b * lengkung * 2, X + W * b], 2)  # (m, n, 3, 3)
    u0 = kolom[:, None, None] / KOL
    uu = u0 + np.array((.02, .5, .98))[None, None] / KOL
    V.append(P3.reshape(-1, 3))
    UV.append(np.stack([np.broadcast_to(uu, (m, n, 3)), np.broadcast_to(1 - t[None, :, None] * .985 - .006, (m, n, 3))], -1).reshape(-1, 2))
    nn = np.stack([U - W * .35, U, U + W * .35], 2)
    NN.append((nn / np.linalg.norm(nn, axis=-1)[..., None]).reshape(-1, 3))
    IK.append(np.repeat(ikat.reshape(m, 1, 1, -1) * np.ones((1, n, 3, 1)), 1, 0).reshape(-1, ikat.shape[-1]) if ikat.ndim == 2 else ikat.repeat(3, 1).reshape(-1, ikat.shape[-1]))
    i = (base + np.arange(m * n * 3)).reshape(m, n, 3)
    F.append(np.stack([i[:, :-1, :-1], i[:, 1:, :-1], i[:, 1:, 1:], i[:, :-1, 1:]], -1).reshape(-1, 4))


def surai(field, out):
    """Tumbuh dari punggung leher, jatuh ke kiri kuda (sisi foto), sebagian kecil ke kanan."""
    g = spline(PP([(.885, 2.075), (.78, 2.08), (.64, 2.03), (.50, 1.93), (.38, 1.80), (.27, 1.68), (.17, 1.60)]), 200)
    g = field.project(g, None, 8, .02)
    for lapis, (jml, jarak, pj, lb) in enumerate(((130, .004, .47, .036), (130, .010, .53, .034), (120, .019, .50, .030), (80, .030, .44, .024))):
        u = np.clip((np.arange(jml) + rng.uniform(-.6, .6, jml)) / jml, 0, 1)
        akar = np.stack([np.interp(u * 199, np.arange(200), g[:, k]) for k in range(3)], 1)
        sisi = np.where(rng.random(jml) < .93, 1.0, -1.0)
        akar[:, 0] += sisi * .006 + rng.normal(0, .003, jml)
        akar[:, 2] -= .004
        maju = rng.normal(-.10, .13, jml)
        arah = np.stack([sisi * 1.0, maju, .55 - .10 * lapis + rng.normal(0, .06, jml)], 1)
        L = pj * (1 + rng.normal(0, .13, jml)) * np.interp(u, [0, .12, .5, .85, 1], [.72, .95, 1.08, .92, .55])
        fase, amp = rng.uniform(0, 6.28, jml), rng.uniform(.03, .11, jml)
        frek = rng.uniform(5, 9, jml)
        putar = lambda t: np.stack([0 * fase, amp * np.sin(frek * t + fase + u * 22) * min(1, t * 3), 0 * fase], 1)
        X = jatuh(field, akar, arah, L, 14, jarak + rng.uniform(0, .004, jml), .30, (0, .16, -1.0), putar, ([.17, .34], [.013, .040]))
        N = np.stack([field.gradient(X[:, i]) for i in range(14)], 1)
        N /= np.linalg.norm(N, axis=2)[..., None] + 1e-9
        for _ in range(3):
            N[:, 1:-1] = (N[:, :-2] + N[:, 2:] + N[:, 1:-1]) / 3
        N[:, 0] = N[:, 1]
        N /= np.linalg.norm(N, axis=2)[..., None] + 1e-9
        T = np.diff(X, axis=1)
        T /= np.linalg.norm(T, axis=2)[..., None] + 1e-9
        baik = ((T[:, 1:] * T[:, :-1]).sum(2).min(1) > .45) & ((N[:, 1:] * N[:, :-1]).sum(2).min(1) > .5)
        X, N, u, L, jml = X[baik], N[baik], u[baik], L[baik], int(baik.sum())
        t = np.linspace(0, 1, 14)
        ik = np.stack([np.broadcast_to(np.zeros(14), (jml, 14)), np.broadcast_to(u[:, None], (jml, 14)), np.broadcast_to(t, (jml, 14))], -1)
        lembar(X, N, lb * (1 + rng.normal(0, .15, jml)), rng.integers(0, 4, jml), ik, *out)


def ekor(out):
    """Ekor lebat: helai menyebar di sekitar garis tengah yang melengkung, akarnya di sepanjang tulang ekor."""
    C = spline(PP([(-.985, 1.455), (-1.055, 1.470), (-1.130, 1.395), (-1.185, 1.20), (-1.205, .95), (-1.185, .68), (-1.150, .43), (-1.125, .26)]), 200)
    s = np.linspace(0, 1, 200)
    R = np.interp(s, [0, .06, .18, .40, .65, .85, 1], [.022, .032, .062, .098, .122, .120, .085])
    n = 20
    for lapis, (jml, k, lb) in enumerate(((90, .45, .050), (130, .78, .046), (150, 1.0, .040), (50, 1.18, .028))):
        th = (np.arange(jml) + rng.uniform(0, 1, jml)) / jml * 2 * np.pi
        t0 = rng.uniform(0, .20, jml) ** 1.0
        t1 = np.clip(rng.normal(.90, .09, jml), .6, 1.0)
        t = t0[:, None] + (t1 - t0)[:, None] * np.linspace(0, 1, n)
        c = np.stack([np.interp(t, s, C[:, a]) for a in range(3)], -1)
        T = np.gradient(C, axis=0)
        T /= np.linalg.norm(T, axis=1)[:, None]
        tt = np.stack([np.interp(t, s, T[:, a]) for a in range(3)], -1)
        X0 = np.broadcast_to(np.array((1.0, 0, 0)), tt.shape)
        Y0 = np.cross(tt, X0)
        buka = np.clip((t - t0[:, None]) / .22, 0, 1) ** .8
        r = np.interp(t, s, R) * (.35 + (k - .35) * buka) + .004
        amp, fr, fa = rng.uniform(.004, .014, jml), rng.uniform(5, 10, jml), rng.uniform(0, 6.28, jml)
        a = th[:, None] + .25 * np.sin(3 * t + fa[:, None])
        goyang = (amp[:, None] * np.sin(fr[:, None] * t * 2 + fa[:, None] + 1.3 * th[:, None]))[..., None] * buka[..., None]
        N = np.cos(a)[..., None] * X0 + np.sin(a)[..., None] * Y0
        S = np.cross(tt, N)
        X = c + N * r[..., None] * np.array((1.0, .85, .85)) + S * goyang
        ik = np.stack([np.ones_like(t), t, np.zeros_like(t)], -1)
        lembar(X, N, lb * (1 + rng.normal(0, .15, jml)), rng.integers(0, 4, jml), ik, *out)


def bulu_kaki(field, out):
    """Bulu lebat di belakang fetlock, ciri kuda berat; menutup mahkota kuku."""
    for kaki, (f0, x0, garis) in enumerate(((.378, .137, ((.30, .374), (.24, .376), (.18, .377), (.13, .388), (.095, .405))),
                                            (-.985, .138, ((.32, -.965), (.25, -.983), (.19, -.979), (.14, -.966), (.10, -.948))))):
        gz, gf = np.array(garis).T
        for sisi in (1, -1):
            for lapis, (jml, z0, z1, pj, jarak) in enumerate(((60, .10, .19, .080, .003), (66, .12, .24, .100, .008), (56, .16, .29, .115, .014))):
                th = rng.normal(0, 1.25, jml)  # 0 = belakang
                th = np.clip(th, -2.6, 2.6)
                z = rng.uniform(z0, z1, jml) - .025 * np.abs(th) / 2.6
                fz = np.interp(-z, -gz, gf)
                o = np.stack([np.full(jml, x0), -fz, z], 1)
                d = np.stack([np.sin(th), np.cos(th), np.zeros(jml)], 1)
                akar = field.project(o + d * .05, None, 6, .02)
                L = pj * (1 + rng.normal(0, .15, jml)) * (1 - .30 * np.abs(th) / 2.6)
                X = jatuh(field, akar, d * .75 + (0, 0, -.7), L, 7, jarak + rng.uniform(0, .003, jml), .22, (0, .10, -1.0))
                # di bawah mahkota, tahan helai di luar dinding kuku
                N = np.repeat(d[:, None], 7, 1)
                dekat = np.clip((.085 - X[..., 2]) / .05, 0, 1)
                pusat = np.stack([np.full(X.shape[:2], x0), -(np.full(X.shape[:2], f0 + .035 if kaki == 0 else f0 + .05)), X[..., 2]], -1)
                q = X - pusat
                j = np.linalg.norm(q[..., :2], axis=-1)
                butuh = .068 + .016 * dekat + jarak
                X[..., :2] += q[..., :2] / (j[..., None] + 1e-9) * (np.clip(butuh - j, 0, None) * (dekat > 0))[..., None]
                X[..., 2] = np.maximum(X[..., 2], .012)
                X[..., 0] *= sisi
                N = N * (sisi, 1, 1)
                ik = np.stack([np.full((jml, 7), 2 + kaki * 2 + (sisi < 0)), np.zeros((jml, 7)), np.zeros((jml, 7))], -1)
                lembar(X, N, .022 * (1 + rng.normal(0, .15, jml)), rng.integers(4, 6, jml), ik, *out)


def main():
    t = time.time()
    tekstur()
    field = Paralel(tubuh.medan)
    out = [], [], [], [], []
    surai(field, out)
    n1 = sum(map(len, out[0]))
    ekor(out)
    bulu_kaki(field, out)
    V, F, UV, N, IK = map(np.concatenate, out)
    N = np.where(np.isfinite(N), N, (0, 0, 1.0))
    # arah muka harus searah normalnya, kalau tidak helai dirender hitam
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 0]])
    balik = (fn * N[F].mean(1)).sum(1) < 0
    F[balik] = F[balik][:, ::-1]
    # ikatan: (0 surai, u di leher, jarak dari akar) | (1 ekor, t) | (2..5 kaki depan kiri/kanan, belakang kiri/kanan)
    np.savez("data/rambut.npz", V=V, F=F, uv=UV, N=N, ikat=IK)
    print(f"rambut: {len(F)} segi empat, {time.time()-t:.0f}s")


if __name__ == "__main__":
    main()
