"""Tekstur zirah: baja, ukiran bintang delapan, kulit samak, kain bermotif parang. python tekstur_zirah.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts"))
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

rng = np.random.default_rng(5)
srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - .055)


def simpan(a, nama, q=90):
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(f"textures/{nama}", quality=q, subsampling=0)


def derau(n, sigma, m=None):
    """Derau halus yang bisa diulang, simpangan 1."""
    m = m or n
    a = ndimage.gaussian_filter(rng.standard_normal((m, n)), sigma, mode="wrap")
    return (a - a.mean()) / a.std()


def normal(h, kuat, nama):
    gy, gx = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2, (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2
    n = np.stack([-gx * kuat, gy * kuat, np.ones_like(h)], -1)
    simpan(n / np.linalg.norm(n, axis=2)[..., None] * .5 + .5, nama, 92)


def goresan(n, jumlah, panjang, sudut=None):
    im = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(im)
    for _ in range(jumlah):
        x, y = rng.uniform(0, n, 2)
        a = rng.uniform(0, np.pi) if sudut is None else rng.normal(sudut, .35)
        r = rng.exponential(panjang)
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                d.line([x + ox, y + oy, x + ox + r * np.cos(a), y + oy + r * np.sin(a)], fill=int(rng.uniform(60, 255)), width=1)
    return np.asarray(im, float) / 255


def baja(n=1024):
    besar, sedang, kecil = derau(n, 70), derau(n, 16), derau(n, 1.2)
    g = goresan(n, 900, 60) * .8 + goresan(n, 90, 220)
    palu = derau(n, 11)
    noda = np.clip(derau(n, 34) * .6 + derau(n, 7) * .4 - 1.35, 0, 1.4) / 1.4
    lum = .23 + .006 * besar + .005 * sedang + .05 * g - .10 * noda
    c = lum[..., None] * np.array((.96, .98, 1.03))
    c = c * (1 - .5 * noda[..., None]) + .5 * noda[..., None] * np.array((.16, .115, .085))
    simpan(srgb(np.clip(c, 0, 1)), "baja_warna.jpg")
    r = np.clip(.25 + .012 * besar + .010 * sedang + .015 * kecil + .10 * g + .32 * noda, .14, .9)
    simpan(np.stack([np.ones_like(r), r, 1 - .55 * noda], -1), "baja_orm.jpg")
    normal(palu * .07 - g * .35 + kecil * .05 - noda * .5, .55, "baja_normal.jpg")


def pilinan(n=128):
    """Jalinan tambang kuningan: tiap ubin satu lilitan miring."""
    y, x = np.mgrid[0:n, 0:n] / n
    h = np.abs(np.cos(np.pi * (x + (y - .5) * .5))) ** .7
    # tepi atas dan bawah dicerminkan, jadi cukup berulang mendatar
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2
    dy = np.gradient(h, axis=0)
    k = n * .16
    m = np.stack([-dx * k, dy * k, np.ones_like(h)], -1)
    simpan(m / np.linalg.norm(m, axis=2)[..., None] * .5 + .5, "pilinan_normal.jpg", 93)
    simpan(srgb(np.array((.72, .45, .16)) * (.30 + .75 * h[..., None])), "pilinan_warna.jpg", 93)


def bintang8(x, y, r):
    """Jarak ke bintang delapan (gabungan dua bujur sangkar). Negatif = di dalam."""
    a = np.maximum(np.abs(x), np.abs(y))
    b = (np.abs(x) + np.abs(y)) / np.sqrt(2)
    return np.minimum(a, b) - r


def ukiran(w=512, h=256):
    """Pita ukir yang berulang mendatar: bintang delapan dan sulur di antaranya."""
    S = 3
    y, x = np.mgrid[0:h * S, 0:w * S] / (h * S)  # y 0..1, x 0..2
    x = x + .5 / (h * S)
    L = lambda d, t: np.clip((t - np.abs(d)) * h * .7, 0, 1)
    I = lambda d: np.clip(-d * h * .7, 0, 1)
    u = (x % 1) - .5
    v = y - .5
    m = np.maximum(L(bintang8(u, v, .185), .022), I(bintang8(u, v, .085)))
    m = np.maximum(m, L(np.hypot(u, v) - .335, .012) * (np.abs(u) < .42))
    q = np.abs(np.abs(u) - .5)
    for s in (1, -1):
        m = np.maximum(m, L(v - s * .20 * np.cos(np.clip(q / .22, 0, 1) * np.pi), .017) * (q < .22))
    m = np.maximum(m, I(np.abs(q) + np.abs(v) * .9 - .050))
    for s in (-.455, .455):
        m = np.maximum(m, L(v - s, .017))
    m = np.maximum(m, L(np.abs(v) - .395, .008))
    m = m.reshape(h, S, w, S).mean((1, 3))
    noda = np.clip(derau(w, 14, h) * .5 + .5, 0, 1)
    dasar = np.array((.030, .029, .034))
    emas = np.array((.78, .50, .19)) * (.80 + .25 * noda[..., None])
    simpan(srgb(dasar * (1 - m[..., None]) + emas * m[..., None]), "ukiran_warna.jpg")
    simpan(np.stack([.75 + .25 * m, .58 - .30 * m + .07 * noda, .75 + .25 * m], -1), "ukiran_orm.jpg")
    normal(ndimage.gaussian_filter(m, 1.0, mode="wrap") * 3, .8, "ukiran_normal.jpg")


def kulit_samak(n=512):
    from scipy.spatial import cKDTree
    p = rng.uniform(0, n, (5200, 2))
    P = np.vstack([p + (a * n, b * n) for a in (-1, 0, 1) for b in (-1, 0, 1)])
    P = P[((P > -20) & (P < n + 20)).all(1)]
    g = np.stack(np.mgrid[0:n, 0:n], -1).reshape(-1, 2)
    d, _ = cKDTree(P).query(g, k=2)
    sel = np.clip((d[:, 1] - d[:, 0]).reshape(n, n) / 2.2, 0, 1)
    b, k = derau(n, 40), derau(n, 5)
    aus = np.clip(derau(n, 24) * .5 - .2, 0, 1)
    c = (np.array((.052, .026, .015)) * (1 + .18 * b + .10 * k)[..., None] * (.55 + .45 * sel[..., None])
         + aus[..., None] * np.array((.055, .030, .016)))
    simpan(srgb(np.clip(c, 0, 1)), "samak_warna.jpg")
    simpan(np.stack([.6 + .4 * sel, np.clip(.52 + .05 * b + .12 * (1 - sel) - .08 * aus, .2, 1), 0 * sel], -1), "samak_orm.jpg")
    normal(sel * 1.6 + k * .12, .8, "samak_normal.jpg")


def kain(w=1024, h=2048):
    """0,5 m x 1,0 m. Dari bawah: jumbai emas, pita bintang, lalu bidang parang di atas merah tua."""
    S = 2
    W, H = w * S, h * S
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    x, y = xx / W, (H - 1 - yy) / W  # y dari tepi bawah, satuan 0,5 m
    I = lambda d, k=w * .7: np.clip(-d * k, 0, 1)
    L = lambda d, t, k=w * .7: np.clip((t - np.abs(d)) * k, 0, 1)
    # parang: jalur miring 45 derajat berisi lengkung S berulang
    n = 4  # jalur per lebar tekstur supaya bisa diulang
    a = (x + y) * n       # melintang jalur
    b = (x - y) * n       # sepanjang jalur
    j = np.floor(a)
    v = a - j - .5        # -0,5..0,5 di dalam jalur
    u = b * 2 + j * .5 + .30 * np.sin(v * 2 * np.pi)
    fu = np.abs((u % 1) - .5)
    lebar = .27 * np.cos(v * np.pi * .93) ** .55
    pedang = I(fu - lebar, 90) * (np.abs(v) < .47)
    inti = I(fu - lebar * .42, 90) * (np.abs(v) < .36)
    mata = I(np.hypot(((u % 1) - .5) * .5, np.abs(v) - .27) - .035, 260)
    jalur = L(np.abs(v) - .485, .018, 240)
    # mlinjon: belah ketupat kecil pada garis jalur
    ml = np.abs(((b * 4) % 1) - .5) / 4 + np.abs(np.abs(v) - .5)
    ml = I(ml - .042, 260)
    emas = np.clip(np.maximum.reduce([pedang * (1 - inti), mata, jalur, ml]), 0, 1)
    merah = np.array((.165, .010, .014))
    gelap = np.array((.070, .006, .010))
    ems = np.array((.50, .285, .075))
    m = lambda A, B, t: A * (1 - t[..., None]) + B * t[..., None]
    c = m(np.broadcast_to(merah, (H, W, 3)), gelap, inti * .8)
    c = m(c, ems, emas * .92)
    logam = emas.copy()
    # pita tepi setinggi 7 cm (0,14 satuan)
    t = .15
    pita = y < t
    k = 8
    uu, vv = ((x * k) % 1 - .5) / k, y - .085
    bin = np.maximum(L(bintang8(uu, vv, .026), .0035, 700), I(bintang8(uu, vv, .011), 700))
    titik = I(np.hypot(((x * k + .5) % 1 - .5) / k, vv) - .008, 700)
    g = np.maximum.reduce([bin, titik, L(y - .142, .0045, 700), L(y - .131, .0018, 700), L(y - .037, .0040, 700)])
    c2 = m(np.broadcast_to(np.array((.020, .018, .028)), (H, W, 3)), ems, g)
    jum = y < .030  # jumbai: benang emas tegak
    ben = .55 + .45 * np.abs(np.sin(x * W / S * np.pi / 7))
    c2 = np.where(jum[..., None], ems * ben[..., None] * .95, c2)
    c = np.where(pita[..., None], c2, c)
    logam = np.where(pita, np.where(jum, 1, g), logam)
    turun = lambda A: A.reshape(h, S, w, S, -1).mean((1, 3))
    c, logam = turun(c), turun(logam[..., None])[..., 0]
    yy, xx = np.mgrid[0:h, 0:w]
    tenun = .5 + .25 * np.sin(xx * np.pi / 2) * np.where((yy // 2) % 2, 1, -1) + .25 * np.sin(yy * np.pi / 2)
    kusam = derau(w, 60, h) * .10 + derau(w, 9, h) * .05
    kotor = np.clip(1 - np.linspace(1, -9, h)[::-1], 0, 1)  # tepi bawah lebih kotor
    c = c * (1 + kusam)[..., None] * (.82 + .18 * tenun[..., None])
    simpan(srgb(np.clip(c, 0, 1)), "kain_warna.jpg", 88)
    simpan(np.stack([.85 + .15 * tenun, np.clip(.86 - .34 * logam + .05 * kusam, 0, 1), .55 * logam], -1)[::2, ::2], "kain_orm.jpg", 88)
    normal(ndimage.gaussian_filter(logam, 1.2) * 1.6 + tenun * .30, .8, "kain_normal.jpg")


if __name__ == "__main__":
    os.makedirs("textures", exist_ok=True)
    baja(); pilinan(); ukiran(); kulit_samak(); kain()
