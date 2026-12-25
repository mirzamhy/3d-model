"""buat_tekstur.py: tekstur ubin prosedural (tanpa sambungan) untuk tingkat detail. Hasil: tekstur/<nama>_d.jpg dan _n.jpg.

Tekstur netral (rata-rata terang) dikalikan warna material; tekstur berwarna sendiri dipakai apa adanya.
"""
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

KELUAR = Path(__file__).resolve().parent.parent / "tekstur"
N = 512


def bising(n, f, benih, lebar=0.5):
    """Derau periodik berpita frekuensi f (gelombang per ubin), rata-rata 0, simpangan 1."""
    w = np.fft.fft2(np.random.default_rng(benih).normal(size=(n, n)))
    k = np.fft.fftfreq(n) * n
    r = np.hypot(*np.meshgrid(k, k))
    h = np.fft.ifft2(w * np.exp(-((r - f) / (lebar * f + 0.5)) ** 2)).real
    return (h - h.mean()) / h.std()


def awan(n, f, benih, oktaf=5, turun=0.6):
    return sum(turun ** i * bising(n, f * 2 ** i, benih + i) for i in range(oktaf)) / sum(turun ** (2 * i) for i in range(oktaf)) ** 0.5


def sel(n, k, benih, acak=0.8):
    """Voronoi periodik: jarak ke tepi sel (0 di tepi) dan nomor sel."""
    rng = np.random.default_rng(benih)
    p = ((np.stack(np.meshgrid(np.arange(k), np.arange(k)), -1).reshape(-1, 2) + 0.5 + (rng.random((k * k, 2)) - 0.5) * acak) / k) % 1
    y, x = np.mgrid[0:n, 0:n] / n
    d, i = cKDTree(p, boxsize=1).query(np.c_[x.ravel(), y.ravel()], k=2)
    return ((d[:, 1] - d[:, 0]) * k).reshape(n, n), i[:, 0].reshape(n, n)


def simpan(nama, warna, tinggi, ukuran, kuat=1.0):
    """warna 0..1 [n, n, 3]; tinggi dalam meter; ukuran ubin dalam meter."""
    n = tinggi.shape[0]
    px = ukuran / n
    du = (np.roll(tinggi, -1, 1) - np.roll(tinggi, 1, 1)) / (2 * px) * kuat
    dv = -(np.roll(tinggi, -1, 0) - np.roll(tinggi, 1, 0)) / (2 * px) * kuat
    m = np.stack([-du, -dv, np.ones_like(du)], -1)
    m /= np.linalg.norm(m, axis=-1, keepdims=True)
    Image.fromarray((np.clip(warna, 0, 1) * 255).astype(np.uint8)).save(KELUAR / f"{nama}_d.jpg", quality=86)
    Image.fromarray(((m * 0.5 + 0.5) * 255).astype(np.uint8)).save(KELUAR / f"{nama}_n.jpg", quality=88)


def rgb(*h):
    return [np.array([int(x[i:i + 2], 16) for i in (1, 3, 5)]) / 255 for x in h]


def abu(v):
    return np.repeat(v[..., None], 3, -1)


def campur(a, b, f):
    return a * (1 - f[..., None]) + b * f[..., None]


def aspal():
    n = 1024
    d, i = sel(n, 150, 3, 0.95)
    rng = np.random.default_rng(1)
    v = 0.80 + 0.10 * (rng.random(150 * 150)[i] - 0.5) - 0.13 * np.clip(1 - d * 4, 0, 1) + 0.028 * awan(n, 3, 5) + 0.02 * bising(n, 160, 9)
    simpan("aspal", abu(v), 0.004 * np.clip(d * 2, 0, 1) + 0.001 * awan(n, 6, 8), 4.0, 0.7)


def beton():
    n = 1024
    pori = np.clip(bising(n, 90, 4) - 2.4, 0, 1)
    v = 0.85 + 0.022 * awan(n, 2, 1) + 0.012 * bising(n, 60, 2) - 0.25 * pori
    simpan("beton", abu(v), 0.0012 * awan(n, 8, 3) - 0.004 * pori, 3.0, 0.8)


def plester():
    n = 1024
    v = 0.90 + 0.012 * awan(n, 2, 11) + 0.008 * bising(n, 120, 12)
    simpan("plester", abu(v), 0.0012 * awan(n, 40, 13, 3), 3.0, 0.9)


def bata():
    n = 1024
    y, x = np.mgrid[0:n, 0:n] / n
    br, kl, mo = 12, 4, 0.010 / 0.96
    r = np.floor(y * br).astype(int)
    u = (x + (r % 2) * 0.5 / kl) % 1
    c = np.floor(u * kl).astype(int)
    fx, fy = u * kl - c, y * br - r
    ex, ey = np.minimum(fx, 1 - fx) / kl, np.minimum(fy, 1 - fy) / br
    t = np.clip((np.minimum(ex, ey) - mo / 2) / 0.004 + 0.25 * bising(n, 90, 7), 0, 1)
    rng = np.random.default_rng(2)
    a, b, s = rgb("#9c4a32", "#b8654a", "#b9b0a3")
    m = rng.random((br, kl))[r, c]
    w = campur(a, b, m) * (1 + 0.05 * awan(n, 20, 6))[..., None]
    simpan("bata", campur(s * (1 + 0.04 * bising(n, 80, 8))[..., None], w, t), 0.007 * t + 0.0015 * awan(n, 50, 9, 3), 0.96, 0.8)


def genteng():
    n = 512
    y, x = np.mgrid[0:n, 0:n] / n
    br, kl = 4, 4
    fy, fx = (1 - y) * br % 1, x * kl % 1
    h = 0.030 * (0.5 - 0.5 * np.cos(fx * 2 * np.pi)) + 0.026 * (1 - fy)
    r, c = np.floor((1 - y) * br).astype(int), np.floor(x * kl).astype(int)
    v = 0.84 + 0.10 * (np.random.default_rng(4).random((br, kl))[r % br, c % kl] - 0.5) + 0.02 * awan(n, 8, 3) - 0.30 * np.exp(-((1 - fy) / 0.06) ** 2) - 0.12 * np.exp(-(np.minimum(fx, 1 - fx) / 0.07) ** 2)
    simpan("genteng", abu(v), h, 0.96, 0.9)


def _genteng_kecil(nama, palet, benih):
    n = 1024
    y, x = np.mgrid[0:n, 0:n] / n
    br, kl = 10, 12
    fy, fx = (1 - y) * br % 1, x * kl % 1
    r, c = np.floor((1 - y) * br).astype(int) % br, np.floor(x * kl).astype(int) % kl
    rng = np.random.default_rng(benih)
    p_arr = np.asarray(palet, float)
    idx = rng.choice(len(p_arr), (br, kl), p=[0.36, 0.24, 0.18, 0.14, 0.08])
    jitter = rng.uniform(-0.045, 0.045, (br, kl))[r, c]
    h_jit = rng.uniform(-0.002, 0.002, (br, kl))[r, c]
    col = p_arr[idx[r, c]] * (1.0 + jitter + 0.03 * awan(n, 3, benih + 10) + 0.015 * bising(n, 110, benih + 20))[..., None]
    sorot = 1.0 + 0.04 * (1.0 - fy) * np.sin(fx * np.pi)
    bay_bawah = 1.0 - 0.17 * np.exp(-((1 - fy) / 0.065) ** 2)
    bay_sisi = 1.0 - 0.07 * np.exp(-(np.minimum(fx, 1 - fx) / 0.055) ** 2)
    col *= (sorot * bay_bawah * bay_sisi)[..., None]
    h = 0.015 * (0.5 - 0.5 * np.cos(fx * 2 * np.pi)) + 0.014 * (1 - fy) + h_jit * 0.5
    simpan(nama, col, h, 2.88, 0.65)


def genteng_kecil():
    _genteng_kecil("genteng_kecil", rgb("#c86647", "#b8583b", "#d57656", "#a84c32", "#dc8363"), 21)


def genteng_tua():
    _genteng_kecil("genteng_tua", rgb("#b65b3f", "#a34d34", "#c46a4d", "#94422c", "#cc7658"), 31)


def seng():
    n = 512
    y, x = np.mgrid[0:n, 0:n] / n
    h = 0.009 * np.cos(x * 10 * 2 * np.pi)
    simpan("seng", abu(0.86 + 0.035 * np.cos(x * 20 * np.pi) + 0.03 * awan(n, 2, 5) + 0.02 * bising(n, 30, 6)), h, 0.76)


def rumput():
    n = 1024
    w = np.fft.fft2(np.random.default_rng(3).normal(size=(n, n)))
    k = np.fft.fftfreq(n) * n
    kx, ky = np.meshgrid(k, k)
    h = np.fft.ifft2(w * np.exp(-(kx / 210) ** 2 - (ky / 90) ** 2) * (np.hypot(kx, ky) > 14)).real
    h = (h - h.min()) / (h.max() - h.min())
    a, b, c = rgb("#4c7a2c", "#7fae45", "#a6bd5e")
    f = np.clip((h - 0.32) * 2.4, 0, 1)
    v = campur(campur(a, b, f), c, np.clip(0.5 * awan(n, 3, 9) - 0.25, 0, 0.7))
    simpan("rumput", v, 0.03 * h, 4.0, 0.6)


def paving():
    n = 1024
    y, x = np.mgrid[0:n, 0:n] / n
    br, kl = 12, 6  # balok 20 x 10 cm pada ubin 1,2 m
    r = np.floor(y * br).astype(int)
    u = (x + (r % 2) * 0.5 / kl) % 1
    c = np.floor(u * kl).astype(int)
    fx, fy = u * kl - c, y * br - r
    e = np.minimum(np.minimum(fx, 1 - fx) / kl, np.minimum(fy, 1 - fy) / br)
    t = np.clip((e - 0.0016) / 0.004, 0, 1)
    m = np.random.default_rng(6).random((br, kl))[r, c]
    a, b, s = rgb("#a9a49b", "#bdb8ae", "#6f6a62")
    simpan("paving", campur(s, campur(a, b, m) * (1 + 0.035 * awan(n, 40, 2))[..., None], t), 0.006 * np.sqrt(t), 1.2, 0.8)


def ubin():
    n = 1024
    y, x = np.mgrid[0:n, 0:n] / n
    k = 4  # 40 x 40 cm pada ubin 1,6 m
    fx, fy = x * k % 1, y * k % 1
    e = np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy)) / k
    t = np.clip((e - 0.0012) / 0.0022, 0, 1)
    m = np.random.default_rng(8).random((k, k))[np.floor(y * k).astype(int), np.floor(x * k).astype(int)]
    v = (0.86 + 0.05 * (m - 0.5) + 0.018 * bising(n, 130, 3) + 0.012 * awan(n, 6, 4)) * (0.62 + 0.38 * t)
    simpan("ubin", abu(v), 0.004 * t + 0.0005 * bising(n, 100, 5), 1.6, 0.8)


def kayu():
    n = 1024
    y, x = np.mgrid[0:n, 0:n] / n
    k = 10  # papan 12 cm, serat mendatar (sepanjang x)
    r = np.floor(y * k).astype(int)
    rng = np.random.default_rng(12)
    w = np.fft.fft2(rng.normal(size=(n, n)))
    f = np.fft.fftfreq(n) * n
    kx, ky = np.meshgrid(f, f)
    h = np.fft.ifft2(w * np.exp(-(kx / 5) ** 2 - ((np.abs(ky) - 60) / 45) ** 2)).real
    h /= h.std()
    e = np.minimum(y * k % 1, 1 - y * k % 1)
    t = np.clip(e / 0.05, 0, 1)
    v = (0.84 + 0.11 * (rng.random(k)[r] - 0.5) + 0.035 * h) * (0.55 + 0.45 * t)
    simpan("kayu", np.stack([v * 1.02, v * 0.985, v * 0.93], -1), 0.004 * t + 0.0005 * h, 1.2, 0.8)


def gedek():
    n = 512
    y, x = np.mgrid[0:n, 0:n] / n
    k = 12  # bilah ~3,3 cm, pola kepang dua-dua
    cx, cy = np.floor(x * k).astype(int), np.floor(y * k).astype(int)
    fx, fy = x * k % 1, y * k % 1
    m = ((cx + cy) // 1) % 4 < 2
    s = np.where(m, np.sin(fy * np.pi), np.sin(fx * np.pi))
    p = np.where(m, np.sin((fx * 0.5 + 0.25) * np.pi), np.sin((fy * 0.5 + 0.25) * np.pi))
    h = np.sqrt(np.clip(s, 0, 1)) * p
    rng = np.random.default_rng(3)
    a, b = rgb("#b08d57", "#d3b57d")
    g = np.where(m, rng.random(k)[cy], rng.random(k)[cx])
    simpan("gedek", campur(a, b, 0.25 + 0.5 * g) * (0.55 + 0.45 * h)[..., None] * (1 + 0.05 * bising(n, 60, 4))[..., None], 0.004 * h, 0.40, 0.8)


def tanah():
    n = 1024
    a, b, c = rgb("#8a6a48", "#a98a63", "#6f5538")
    v = awan(n, 4, 21)
    kr = np.clip(bising(n, 70, 22) - 1.5, 0, 1)
    simpan("tanah", campur(campur(a, b, np.clip(0.5 + 0.28 * v, 0, 1)), c, np.clip(kr, 0, 0.7)) * (1 + 0.04 * bising(n, 160, 23))[..., None], 0.012 * v + 0.01 * kr, 4.0, 0.5)


def kerikil():
    n = 1024
    d, i = sel(n, 34, 5, 0.95)
    m = np.random.default_rng(7).random(34 * 34)[i]
    a, b, s = rgb("#7d7770", "#a9a29a", "#3a3733")
    t = np.clip(d * 2.2, 0, 1)
    simpan("kerikil", campur(s, campur(a, b, m), t) * (1 + 0.05 * awan(n, 40, 3))[..., None], 0.030 * np.sqrt(t), 2.0, 0.6)


def batu_kali():
    n = 1024
    d, i = sel(n, 8, 15, 0.85)
    m = np.random.default_rng(9).random(64)[i]
    a, b, s = rgb("#6d6a66", "#98938b", "#c3bcb0")
    t = np.clip((d - 0.10) * 9, 0, 1)
    simpan("batu_kali", campur(s * (1 + 0.04 * bising(n, 60, 2))[..., None], campur(a, b, m) * (1 + 0.06 * awan(n, 20, 5))[..., None], t), 0.035 * np.sqrt(np.clip((d - 0.1) * 2, 0, 1)), 2.0, 0.6)


def rumbia():
    n = 512
    rng = np.random.default_rng(14)
    w = np.fft.fft2(rng.normal(size=(n, n)))
    k = np.fft.fftfreq(n) * n
    kx, ky = np.meshgrid(k, k)
    h = np.fft.ifft2(w * np.exp(-((np.abs(kx) - 70) / 50) ** 2 - (ky / 7) ** 2)).real
    h /= h.std()
    y = np.mgrid[0:n, 0:n][0] / n
    lap = (1 - y) * 4 % 1
    a, b = rgb("#7b6440", "#b09a6c")
    simpan("rumbia", campur(a, b, np.clip(0.5 + 0.25 * h, 0, 1)) * (1 - 0.45 * np.exp(-((1 - lap) / 0.10) ** 2))[..., None], 0.006 * h + 0.03 * (1 - lap), 1.2, 0.6)


def keramik():
    n = 512
    y, x = np.mgrid[0:n, 0:n] / n
    fx, fy = x * 2 % 1, y * 2 % 1
    t = np.clip((np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy)) - 0.004) / 0.006, 0, 1)
    simpan("keramik", abu((0.93 + 0.008 * awan(n, 3, 2)) * (0.72 + 0.28 * t)), 0.0015 * t, 1.2, 0.7)


def ban_tapak():
    """Tapak ban otomotif: u (x) searah putar roda, v (y) melintang lebar ban."""
    n = 512
    y, x = np.mgrid[0:n, 0:n] / n
    grain = 0.025 * bising(n, 140, 41) + 0.015 * awan(n, 8, 42)
    # 4 alur air membujur sejajar arah gulir (x)
    alur = np.zeros((n, n))
    for cy, w in ((0.24, 0.022), (0.40, 0.020), (0.60, 0.020), (0.76, 0.022)):
        alur = np.maximum(alur, np.clip(1.0 - (np.abs(y - cy) / w) ** 4, 0, 1))
    # blok chevron & sipe miring simetris terhadap garis tengah (y = 0,5)
    ph = (x * 8.0 + np.abs(y - 0.5) * 2.6) % 1.0
    celah_x = np.clip(1.0 - (np.minimum(ph, 1.0 - ph) / 0.055) ** 3, 0, 1) * (alur < 0.5)
    bahu = np.clip((np.abs(y - 0.5) - 0.28) / 0.14, 0, 1)
    ph2 = (x * 16.0 - np.abs(y - 0.5) * 1.4) % 1.0
    sipe = np.clip(1.0 - (np.minimum(ph2, 1.0 - ph2) / 0.032) ** 2, 0, 1) * (0.4 + 0.6 * bahu) * (alur < 0.4)
    dalam = np.clip(alur + celah_x * 0.85 + sipe * 0.42, 0, 1)
    v = 0.125 + grain * 0.4 - 0.068 * dalam
    col = np.stack([v * 0.98, v * 1.0, v * 1.06], -1)
    h = 0.008 * (1.0 - dalam) + 0.0006 * grain
    simpan("ban_tapak", col, h, 0.42, 0.9)


def ban_sisi():
    """Dinding samping ban radial berpusat di (0.5, 0.5), r = 1 di tepi luar tapak."""
    from PIL import ImageDraw, ImageFont
    n = 512
    yy, xx = np.mgrid[0:n, 0:n]
    dx = (xx - n / 2 + 0.5) / (n / 2)
    dy = -(yy - n / 2 + 0.5) / (n / 2)
    r = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    grain = 0.015 * bising(n, 110, 43)
    h = np.zeros((n, n))
    # cincin cetakan halus dekat bibir pelek & bahu
    for cr, wr, kh in ((0.61, 0.010, 0.0012), (0.64, 0.008, 0.0010), (0.90, 0.010, 0.0012), (0.94, 0.008, 0.0010)):
        ring = np.exp(-((r - cr) / wr) ** 2)
        h += kh * ring
    # garis radial bahu
    sipe = np.clip(np.cos(ang * 48.0), 0, 1) * np.clip((r - 0.91) / 0.04, 0, 1) * (r < 0.995)
    h += 0.0014 * sipe
    # teks timbul radial KOTA RADIAL / 205/55 R16
    im_txt = Image.new("L", (n, n), 0)
    try:
        fnt = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 19)
    except OSError:
        fnt = ImageFont.load_default()
    frases = (("KOTA RADIAL", 0.0), ("205/55 R16", 180.0), ("ALL SEASON", 90.0), ("TREADWEAR", 270.0))
    rad_px = 0.77 * (n / 2)
    for teks, a0 in frases:
        span = len(teks) * 6.8
        for idx, ch in enumerate(teks):
            a_deg = a0 + span / 2 - idx * 6.8
            a_rad = np.radians(a_deg)
            ch_im = Image.new("L", (28, 28), 0)
            ImageDraw.Draw(ch_im).text((14, 14), ch, fill=255, font=fnt, anchor="mm")
            rot = ch_im.rotate(a_deg - 90.0, resample=Image.BICUBIC, expand=True)
            px = int(n / 2 + rad_px * np.cos(a_rad) - rot.width / 2)
            py = int(n / 2 - rad_px * np.sin(a_rad) - rot.height / 2)
            im_txt.paste(rot, (px, py), rot)
    tmask = np.asarray(im_txt, float) / 255.0
    base = 0.105 + grain * 0.4 + 0.015 * np.exp(-((r - 0.64) / 0.012) ** 2) + 0.012 * sipe
    base += 0.24 * tmask
    col = np.stack([base * 0.98, base, base * 1.06], -1)
    h += 0.0018 * tmask
    simpan("ban_sisi", col, h, 0.65, 0.75)


def cakram_rem():
    """Cakram rem baja berlubang & beralur radial berpusat di (0.5, 0.5)."""
    n = 512
    yy, xx = np.mgrid[0:n, 0:n]
    dx = (xx - n / 2 + 0.5) / (n / 2)
    dy = -(yy - n / 2 + 0.5) / (n / 2)
    r = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    # goresan bubut konsentris
    lathe = 0.04 * np.sin(r * 240.0) + 0.025 * np.sin(r * 520.0)
    hat = np.clip((0.50 - r) / 0.03, 0, 1)
    rim_out = np.clip((r - 0.96) / 0.02, 0, 1)
    # 6 alur melengkung
    s_ang = (ang + (r - 0.55) * 1.15) * 6.0
    slot = np.clip(1.0 - (np.abs(np.sin(s_ang * 0.5)) * r / 0.012) ** 2, 0, 1) * (r > 0.56) * (r < 0.93)
    # lubang bor berselang-seling di antara alur (tidak saling menabrak)
    holes = np.zeros((n, n))
    for k in range(6):
        a0 = k * np.pi / 3.0 + np.pi / 6.0
        for j, rr in enumerate((0.63, 0.72, 0.81, 0.89)):
            a = a0 - (rr - 0.55) * 1.15
            hx, hy = rr * np.cos(a), rr * np.sin(a)
            d = np.hypot(dx - hx, dy - hy)
            holes = np.maximum(holes, np.clip(1.0 - (d / 0.021) ** 4, 0, 1))
    gelap = np.clip(slot * 0.85 + holes * 0.95, 0, 1)
    v = (0.72 + lathe) * (1.0 - hat * 0.70) * (1.0 - rim_out * 0.25) * (1.0 - gelap * 0.88)
    col = np.stack([v * 0.99, v * 1.0, v * 1.03], -1)
    h = 0.004 * (1.0 - gelap) + 0.0004 * lathe
    simpan("cakram_rem", col, h, 0.34, 0.75)


def kisi_gril():
    """Jaring gril sarang lebah / ketupat tersambung untuk kisi udara & bumper."""
    n = 512
    y, x = np.mgrid[0:n, 0:n] / n
    nx, ny = 10.0, 18.0
    u, v = x * nx, y * ny
    d = np.minimum(np.abs(((u + v) % 1.0) - 0.5), np.abs(((u - v) % 1.0) - 0.5))
    rib = np.clip((0.125 - d) / 0.035, 0, 1)
    rad = 0.035 * (0.5 + 0.5 * np.sin(y * 84.0 * np.pi)) * (1.0 - rib)
    val = 0.035 + 0.165 * rib + rad
    col = np.stack([val * 0.97, val * 1.0, val * 1.06], -1)
    h = 0.008 * rib
    simpan("kisi_gril", col, h, 0.24, 1.0)


def kanvas():
    """Tenunan kanvas tebal untuk atap bajaj, becak, dan sisipan jok kain."""
    n = 512
    y, x = np.mgrid[0:n, 0:n] / n
    k = 64
    wx = np.sin(x * k * 2 * np.pi)
    wy = np.sin(y * k * 2 * np.pi)
    chk = ((np.floor(x * k).astype(int) + np.floor(y * k).astype(int)) % 2) * 2 - 1
    h = 0.0012 * (np.where(chk > 0, wx, wy) * 0.7 + np.where(chk > 0, wy, wx) * 0.25) + 0.0005 * awan(n, 6, 51)
    v = 0.18 + 0.032 * np.where(chk > 0, wx, wy) + 0.015 * awan(n, 4, 52)
    col = np.stack([v * 0.97, v * 0.99, v * 1.05], -1)
    simpan("kanvas", col, h, 0.25, 0.7)


def jalan(nama):
    globals()[nama]()


if __name__ == "__main__":
    KELUAR.mkdir(exist_ok=True)
    semua = [aspal, beton, plester, bata, genteng, genteng_kecil, genteng_tua, seng, rumput, paving, ubin, kayu, gedek, tanah, kerikil, batu_kali, rumbia, keramik,
             ban_tapak, ban_sisi, cakram_rem, kisi_gril, kanvas]
    with Pool(4) as pool:
        pool.map(jalan, [f.__name__ for f in semua if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]], chunksize=1)
    F = [f.__name__ for f in semua if (KELUAR / f"{f.__name__}_d.jpg").exists()]
    o = Image.new("RGB", (8 * 230, ((len(F) + 7) // 8) * 460), (20, 22, 26))
    for i, f in enumerate(F):
        for j, x in enumerate("dn"):
            o.paste(Image.open(KELUAR / f"{f}_{x}.jpg").convert("RGB").resize((228, 228)), (i % 8 * 230, i // 8 * 460 + j * 230))
    o.save(KELUAR / "_lembar.jpg", quality=85)
    print(len(F), "tekstur", sum(p.stat().st_size for p in KELUAR.glob("*.jpg")) // 1024, "KB")
