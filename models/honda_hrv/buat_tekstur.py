"""Tekstur kabin Honda HR-V RS e:HEV, digambar sendiri menurut foto kabin. Jalankan: python buat_tekstur.py"""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFont
O = 'textures/'; PT = (238, 241, 244); MR = (228, 34, 26); KO = (0, 0, 0, 0); F = lambda n, s: ImageFont.truetype(f'C:/Windows/Fonts/{n}.ttf', max(4, int(s)))
class Kan:
    """Kanvas satuan mm, pusat di tengah, y ke atas; digambar 2x lalu diperkecil."""
    def __init__(s, w, h, k, bg): s.k = k*2; s.W, s.H = int(w*k*2), int(h*k*2); s.im = Image.new('RGBA' if len(bg) == 4 else 'RGB', (s.W, s.H), bg); s.d = ImageDraw.Draw(s.im)
    def P(s, a, b): return (s.W/2+a*s.k, s.H/2-b*s.k)
    def kot(s, a0, b0, a1, b1, c=None, r=0, garis=None, t=0): s.d.rounded_rectangle([*s.P(a0, b1), *s.P(a1, b0)], r*s.k, fill=c, outline=garis, width=max(1, int(t*s.k)))
    def tx(s, a, b, q, h, c=PT, f='arial', an='mm'): s.d.text(s.P(a, b), q, fill=c, font=F(f, h*s.k*1.36), anchor=an)
    def gar(s, P, c, t): s.d.line([s.P(*p) for p in P], fill=c, width=max(1, int(t*s.k)), joint='curve')
    def pol(s, P, c, garis=None, t=0): s.d.polygon([s.P(*p) for p in P], fill=c, outline=garis, width=max(1, int(t*s.k)))
    def ling(s, a, b, r, c=None, garis=None, t=0): s.d.ellipse([*s.P(a-r, b+r), *s.P(a+r, b-r)], fill=c, outline=garis, width=max(1, int(t*s.k)))
    def busur(s, a, b, r, t0, t1, c, t): s.d.arc([*s.P(a-r, b+r), *s.P(a+r, b-r)], -t1, -t0, fill=c, width=max(1, int(t*s.k)))
    def simpan(s, n): im = s.im.resize((s.W//2, s.H//2), Image.LANCZOS); im.save(O+n+'.png'); print(n, im.size)
kut = lambda r, t: (r*math.cos(math.radians(t)), r*math.sin(math.radians(t)))
def orang(K, a, b, h, c, t): K.ling(a+h*.02, b+h*.42, h*.11, c); K.gar([(a, b+h*.24), (a-h*.06, b-h*.16), (a+h*.24, b-h*.18), (a+h*.30, b-h*.46)], c, t)
def ikon_mobil(K, a, b, k, c, t=.7):
    """Siluet mobil dari samping, lebar 14k."""
    K.gar([(a+x*k, b+y*k) for x, y in ((-7, -2), (-7, .6), (-5.4, 1), (-3.4, 3.6), (3, 3.6), (5, 1), (7, .4), (7, -2), (5.6, -2))], c, t); K.gar([(a-3*k, b-2*k), (a+3*k, b-2*k)], c, t); K.gar([(a-7*k, b-2*k), (a-5.6*k, b-2*k)], c, t); [K.ling(a+x*k, b-2*k, 1.3*k, None, c, t) for x in (-4.3, 4.3)]
def depan(K, a, b, k, c, t=.7):
    """Mobil dari depan."""
    K.gar([(a+x*k, b+y*k) for x, y in ((-3, 3), (3, 3), (4, .4), (4, -2.4), (-4, -2.4), (-4, .4), (-3, 3))], c, t); K.gar([(a-4*k, b+.4*k), (a+4*k, b+.4*k)], c, t*.7); [K.kot(a+x*k-.8*k, b-3.8*k, a+x*k+.8*k, b-2.4*k, c) for x in (-3, 3)]; [K.ling(a+x*k, b-1*k, .55*k, c) for x in (-2.6, 2.6)]
GR = (70, 214, 70)
def meter():
    """Panel meter 330 x 155 mm: layar TFT 7 inci (kiri dan tengah) dan spidometer jarum di kanan; letak dari gambar resmi, skala 0,486 mm per piksel."""
    K = Kan(330, 155, 6, (4, 4, 6)); y0 = 5.; A = lambda x, y: ((x-478)*.486, (290-y)*.486-y0); LB = 'ARIALN'; W_ = (236, 239, 244)
    # lingkaran aliran tenaga
    a, b = A(316, 300); K.busur(a, b, 47, -47, 226, (205, 212, 224), .75); BL = (120, 142, 214); AB = (92, 98, 116)
    for x, y in ((-17, 14), (17, 14), (-21.5, -11), (21.5, -11)): w = 2.6 if y > 0 else 3.3; K.kot(a+x-w, b+y-5.4, a+x+w, b+y+5.4, (46, 50, 62), 1.6, AB, .5)
    K.gar([(a-14, b+14), (a+14, b+14)], BL, 1.6); K.gar([(a, b+23), (a, b+2)], BL, 2.4); K.kot(a-5.4, b+17, a+5.4, b+25, (86, 92, 112), 1.4, (150, 156, 176), .5); K.kot(a-7, b+10.6, a+7, b+16.4, (62, 78, 140), 1.2, (140, 158, 226), .5); [K.gar([(a-19, b+q), (a+19, b+q)], AB, .6) for q in (-11,)]; [K.gar([(a+q*8, b+9), (a+q*12, b-4), (a+q*18, b-10)], AB, .6) for q in (-1, 1)]
    K.kot(a-11.5, b-9, a+11.5, b-1, (20, 24, 30), .8, (150, 156, 170), .5); [K.kot(a-10.4+i*2.65, b-8, a-8.6+i*2.65, b-2, GR if i < 4 else (54, 60, 70)) for i in range(8)]
    K.tx(*A(391, 216), 'READY', 4.4, GR, 'arialbd'); K.tx(*A(265, 376), 'EV', 5.2, GR, 'arialbi'); K.tx(*A(319, 375), '3:17', 6.6, W_)
    # tengah
    K.tx(*A(476, 232), '52', 14, W_, LB); K.tx(*A(476, 257), 'km/h', 4.4, W_); x, y = A(450, 303); depan(K, x-1, y, .85, W_, .6); K.gar([(x+3.4, y+1.6), (x+5.4, y-1.4), (x+3.6, y-3.4)], W_, .6); x, y = A(505, 303); K.ling(x, y-.6, 2.5, None, W_, .7); [K.gar([(x+q*3, y+3.6), (x+q*4.6, y-3.6)], W_, .7) for q in (-1, 1)]; K.gar([(x-2.4, y-.6), (x+2.4, y-.6)], W_, .6)
    K.tx(*A(478, 322), 'NORMAL', 4.2, W_); K.tx(*A(478, 342), 'D', 9.5, W_, 'arialbd'); x, y = A(428, 342); K.ling(x, y, 3, None, GR, .7); K.tx(x, y, 'S', 3.6, GR, 'arialbd'); K.tx(*A(428, 361), '28', 6, W_); K.tx(*A(443, 362), '°C', 3, W_); K.tx(*A(476, 361), '000518', 5.6, W_, LB); K.tx(*A(507, 362), 'km', 3.2, W_)
    x, y = A(402, 393); K.kot(x-2, y-2.6, x+1.4, y+2.8, None, .4, W_, .6); K.kot(x-1.2, y+.4, x+.6, y+2, W_); K.gar([(x+1.6, y+1), (x+2.8, y), (x+2.8, y-2)], W_, .5); K.tx(*A(416, 393), 'E', 4.4, W_, 'arialbd'); K.tx(*A(541, 393), 'F', 4.4, W_, 'arialbd')
    for i in range(8): p, q = A(427+i*13.2, 395); K.kot(p, q-1, p+5.4, q+1, W_)
    K.gar([A(427, 385), A(532, 385)], (150, 156, 170), .5); K.kot(*A(427, 387), *A(434, 383), (230, 40, 34)); K.kot(*A(525, 387), *A(532, 383), W_); K.gar([A(478, 388), A(478, 382)], W_, .5)
    # spidometer 0-220
    a, b = A(639, 298); t = lambda v: 226-270*v/220; e = lambda r, v: (a+kut(r, t(v))[0], b+kut(r, t(v))[1]); K.ling(a, b, 48.5, (7, 7, 9)); K.busur(a, b, 47.4, -44, 226, W_, .8)
    for v in range(0, 221, 10):
        if v % 20 == 0: K.gar([e(43, v), e(47, v)], W_, 1.1)
        else: K.ling(*e(43.6, v), .75, W_)
    for v in range(0, 221, 20): K.tx(*e(36.8 if v < 100 or v > 120 else 37.6, v), str(v), 7.4, W_, LB)
    K.tx(a, b+29.6, 'km/h', 3.7, W_); K.simpan('meter')
def layar():
    """Layar 8 inci: beranda dengan jam, seperti gambar resmi."""
    K = Kan(177, 100, 7, (20, 24, 36)); y = np.linspace(0, 1, K.H)[:, None]; x = np.linspace(0, 1, K.W)[None]; g = np.zeros((K.H, K.W, 3)); m = np.clip(.15+.95*x-.55*y, 0, 1); u = np.clip(y*1.1-.2*x, 0, 1)
    for c, (p, q, r) in enumerate(((92, 176, 20), (84, 52, 74), (100, 58, 116))): g[..., c] = (p*(1-m)+q*m)*(1-u)+r*u
    K.im = Image.fromarray(g.clip(0, 255).astype('uint8')); K.d = ImageDraw.Draw(K.im); K.tx(-80, 43, 'Home', 5, PT, 'arial', 'lm'); [K.kot(62+i*2.2, 41.4, 63.4+i*2.2, 42.8+i*.9, PT) for i in range(4)]; K.kot(74, 41.4, 81, 45, None, .8, PT, .5); K.kot(74.8, 42.2, 79, 44.2, PT)
    K.tx(0, 22, '18:36', 25, PT, 'ARIALN'); K.tx(0, 1.5, '12 / 06 / 2025', 5.4, PT); K.tx(0, -7, 'Thursday', 5.8, PT); N = ('Phone', 'Messages', 'Audio', 'Navigation', 'Vehicle', 'Settings')
    for i, n in enumerate(N):
        a, b = -70+i*28, -28; K.ling(a, b, 9, ((204, 44, 52) if i == 2 else (22, 128, 150)), (226, 240, 244), .6); K.tx(a, b-13.4, n, 4, PT)
        if i == 0: K.gar([(a-4, b+4), (a-3, b), (a, b-3), (a+4, b-4)], PT, 2.2)
        elif i == 1: K.kot(a-4.6, b-2.8, a+4.6, b+3.6, None, 1, PT, 1); K.pol([(a-2, b-2.6), (a-2, b-5.4), (a+1, b-2.6)], PT)
        elif i == 2: K.gar([(a-2.4, b-3.4), (a-2.4, b+3.6), (a+3.4, b+4.6), (a+3.4, b-2.4)], PT, 1.1); K.ling(a-3.6, b-3.4, 1.6, PT); K.ling(a+2.2, b-2.4, 1.6, PT)
        elif i == 3: K.pol([(a, b+5), (a+4.4, b-4.4), (a, b-2), (a-4.4, b-4.4)], PT)
        elif i == 4: depan(K, a, b+.4, 1.1, PT, .9)
        else: K.ling(a, b, 2.8, None, PT, 1.4); [K.gar([(a+kut(3.4, t)[0], b+kut(3.4, t)[1]), (a+kut(5.2, t)[0], b+kut(5.2, t)[1])], PT, 1.4) for t in range(0, 360, 45)]
    K.simpan('layar')
def kipas(K, a, b, k, c): [K.ling(a+kut(1.7*k, t)[0], b+kut(1.7*k, t)[1], 1.1*k, c) for t in range(20, 380, 90)]
def kaca_uap(K, a, b, c, belakang=False):
    if belakang: K.kot(a-3.4, b-2, a+3.4, b+2.4, None, .5, c, .5)
    else: K.pol([(a-4, b+2.2), (a+4, b+2.2), (a+2.8, b-2), (a-2.8, b-2)], None, c, .5)
    for x in (-1.6, 0, 1.6): K.gar([(a+x, b-3.8), (a+x+.5, b-2.4), (a+x-.5, b-.8), (a+x, b+.8)], c, .45)
def ac():
    """Lajur tampilan suhu 210 x 13 mm dan lajur tombol 240 x 13 mm."""
    W_ = PT+(255,); K = Kan(210, 13, 9, (6, 6, 8)); BB = (120, 176, 238)
    for x in (-78, 78): K.busur(x, -9, 14.6, 40, 140, BB if x < 0 else (226, 92, 70), .7)
    for x in (-44, 44): K.tx(x, -.4, '21.0', 7.4, PT, 'ARIALN'); K.ling(x+11, 2, .7, None, PT, .4); K.tx(x+13.4, .6, 'C', 3, PT)
    kipas(K, -20, 0, 1.2, PT); [K.kot(-14+i*3.6, -3, -11.6+i*3.6, -1.6+i*.8, PT if i < 4 else (52, 56, 62)) for i in range(7)]; orang(K, 20, 0, 9, PT, .8); K.gar([(13.6, 2.4), (17.4, 2.4)], PT, .6); K.tx(-60, 0, 'AUTO', 3, PT); K.tx(20, 60, 'SYNC', 3, PT); K.simpan('ac')
    K = Kan(240, 13, 9, KO); K.tx(-50, 0, 'A/C', 5, W_); x = -27.5; ikon_mobil(K, x, 0, .72, W_, .7); K.gar([(x-2, .3), (x+1.6, .3), (x+1.6, 1.5), (x-1, 1.5)], W_, .5); K.tx(29, 4.4, 'FRONT', 2.2, W_); kaca_uap(K, 29, -.6, W_); K.tx(52, 4.4, 'REAR', 2.2, W_); kaca_uap(K, 52, -.6, W_, True); K.tx(109, 1.9, 'MAX', 3.2, W_); K.tx(109, -2.1, 'COOL', 3.2, W_); [K.gar([(x, 5), (x, -5)], (70, 72, 78, 255), .25) for x in (-38.6, 40.6)]; K.simpan('ac_deret')
    K = Kan(96, 32, 9, KO); kipas(K, -37.4, 0, 1.25, W_); K.tx(-28.2, 2, 'ON/', 4.2, W_); K.tx(-28.2, -2.4, 'OFF', 4.2, W_); orang(K, 0, -.4, 10, W_, .8); K.gar([(-7, 2.4), (-3, 2.4)], W_, .6); K.pol([(-3.2, 3.6), (-3.2, 1.2), (-1.4, 2.4)], W_); K.gar([(-6, -3.4), (-3.2, -3.4)], W_, .6); K.pol([(-3.4, -2.4), (-3.4, -4.4), (-1.6, -3.4)], W_); K.tx(32, 0, 'AUTO', 5.4, W_, 'arialbd'); K.simpan('ac_kenop')
def ikon():
    """Atlas 4 x 4 kotak 20 mm: saklar kanan dasbor, konsol, USB, kisi."""
    K = Kan(80, 80, 12, KO); W_ = PT+(255,); C = lambda i: (-30+(i % 4)*20, 30-(i//4)*20)
    a, b = C(0); ikon_mobil(K, a, b-1, .9, W_, .8); K.gar([(a+3, b+2.4), (a+7, b+6)], W_, .8)
    a, b = C(1); K.tx(a-3, b, 'P', 8, W_, 'arialbd'); [K.busur(a+1, b-2, r, 10, 70, W_, .8) for r in (3, 5, 7)]
    a, b = C(2); ikon_mobil(K, a-1.4, b+2.4, .72, W_, .7); [K.busur(a+4, b+2, r, -40, 40, W_, .6) for r in (2.4, 4)]; K.tx(a, b-4.4, 'OFF', 4.6, W_)
    a, b = C(3); depan(K, a, b+3, .85, W_, .7); [K.gar([(a+x, b-1), (a+x+1, b-2), (a+x-.6, b-3)], W_, .6) for x in (-2.4, 2)]; K.tx(a, b-6.6, 'OFF', 4.4, W_)
    a, b = C(4); ikon_mobil(K, a, b+.6, .85, W_, .8); K.gar([(a-7.4, b-3.6), (a+7.4, b-2.4)], W_, .7)
    a, b = C(5); K.tx(a, b, 'DRIVE MODE', 2.3, W_); K.pol([(a, b+5), (a-1.3, b+2.8), (a+1.3, b+2.8)], W_); K.pol([(a, b-5), (a-1.3, b-2.8), (a+1.3, b-2.8)], W_)
    a, b = C(6); K.ling(a, b, 3.3, None, W_, .8); K.tx(a, b, 'P', 4.6, W_, 'arialbd'); [K.busur(a, b, 4.9, s, s+100, W_, .8) for s in (-50, 130)]
    a, b = C(7); K.tx(a, b+2.4, 'BRAKE', 3.9, W_, 'arialbd'); K.tx(a, b-2.4, 'HOLD', 3.9, W_, 'arialbd')
    a, b = C(8); K.kot(a-5, b+2.4, a+4, b+6.4, None, .7, W_, .6); K.kot(a+4.2, b+3.6, a+5, b+5.2, W_); K.gar([(a+.6, b+6), (a-1, b+4.4), (a+.6, b+4.4), (a-1, b+2.8)], W_, .6); K.kot(a-6, b-6, a+6, b-.6, None, 1.4, W_, .9)
    a, b = C(9); K.gar([(a-5, b+4.6), (a+4.4, b+4.6)], W_, .6); K.ling(a-5, b+4.6, 1, W_); K.pol([(a+4, b+5.6), (a+4, b+3.6), (a+6, b+4.6)], W_); K.gar([(a-2.6, b+4.6), (a-.6, b+6.4), (a+1.4, b+6.4)], W_, .5); K.gar([(a-1, b+4.6), (a+1, b+2.8), (a+2.6, b+2.8)], W_, .5); K.kot(a-6.4, b-6, a+6.4, b-.6, None, .5, W_, .9); K.kot(a-5, b-3, a+5, b-1.8, W_)
    a, b = C(10); K.kot(a-3, b-5, a+3, b+5, None, 1.2, W_, .8); K.gar([(a+.8, b+2.6), (a-1.2, b), (a+1.2, b), (a-.8, b-2.6)], W_, .7); [K.busur(a, b, r, s, s+70, W_, .6) for r in (6.6,) for s in (-35, 145)]
    a, b = C(11); K.busur(a, b+1, 3.6, 125, 415, W_, 1); K.gar([(a, b+1), (a, b+5.6)], W_, 1); K.tx(a, b-5.6, 'POWER', 3, W_, 'arialbd')
    a, b = C(12); [K.gar([(a+x, b-4), (a+x+.9, b-1.4), (a+x-.9, b+1.4), (a+x, b+4)], W_, .9) for x in (-3, 0, 3)]
    a, b = C(13); K.kot(a-4, b-3.4, a+4, b+3.4, None, .3, W_, .8); K.gar([(a-4, b-3.4), (a+4, b+3.4)], W_, .8); K.gar([(a-4, b+3.4), (a+4, b-3.4)], W_, .8)
    a, b = C(14); [K.gar([(a-5+i*3, b-4), (a-3+i*3, b+4)], W_, .9) for i in range(3)]; K.gar([(a+3, b-4), (a+5.6, b-1), (a+2, b+1), (a+5, b+4)], W_, .8)
    a, b = C(15); [K.ling(a, b, r, None, W_, .9) for r in (5,)]; [K.gar([(a+kut(5, t)[0], b+kut(5, t)[1]), (a+kut(7, t)[0], b+kut(7, t)[1])], W_, .9) for t in range(0, 360, 45)]
    K.simpan('ikon')
def setir():
    """Huruf tombol setir; satuan kanvas = piksel foto K0, tiga potong: blok kiri, blok kanan, tiga tombol telepon."""
    W_ = PT+(255,)
    def buat(n, x0, y0, x1, y1): K = Kan(x1-x0, y1-y0, 5, KO); return K, (lambda x, y: (x-(x0+x1)/2, (y0+y1)/2-y))
    K, A = buat('kiri', 1812, 712, 1958, 842); K.tx(*A(1867, 742), 'VOL +', 6.0, W_); K.tx(*A(1913, 742), 'SOURCE', 5.4, W_); a, b = A(1864, 771); K.pol([(a, b+5), (a-5.4, b), (a-3.6, b), (a-3.6, b-4.4), (a+3.6, b-4.4), (a+3.6, b), (a+5.4, b)], W_); K.tx(*A(1861, 801), 'VOL –', 6.0, W_)
    for x, q in ((1901, -1), (1929, 1)): a, b = A(x, 807); [K.pol([(a+q*(p-3), b+3.4), (a+q*(p-3), b-3.4), (a+q*(p+2), b)], W_) for p in (-1.6, 3.4)]; K.gar([(a+q*6, b+3.4), (a+q*6, b-3.4)], W_, 1.4)
    K.simpan('setir_kiri')
    K, A = buat('kanan', 2305, 716, 2492, 868); K.tx(*A(2430, 751), 'RES / +', 6.0, W_); K.tx(*A(2433, 780), 'CANCEL', 5.8, W_, 'arialbd'); K.tx(*A(2455, 810), 'SET / –', 6.0, W_); a, b = A(2383, 781); depan(K, a, b, 1.3, W_, 1.1); a, b = A(2384, 817); [K.gar([(a-3-i*1.2, b+5-i*3), (a+3+i*1.2, b+5-i*3)], W_, 1.5) for i in range(4)]; a, b = A(2411, 817); K.ling(a, b-1, 4, None, W_, 1.2); [K.gar([(a+q*4.6, b+6), (a+q*7.4, b-6)], W_, 1.2) for q in (-1, 1)]; K.simpan('setir_kanan')
    K, A = buat('telepon', 1848, 834, 1968, 894); a, b = A(1876, 850); K.gar([(a-4.6, b+3.4), (a-3, b-1), (a+1, b-4), (a+4.6, b-4)], W_, 2.2); a, b = A(1911, 862); K.gar([(a-5, b-3.4), (a+4, b-3.4), (a+4, b+1.4), (a-4, b+1.4)], W_, 1.3); K.pol([(a-2.6, b+4), (a-2.6, b-1.2), (a-6.4, b+1.4)], W_); a, b = A(1941, 869); K.ling(a+3, b+2, 2.6, W_); K.gar([(a+3, b-.4), (a+3, b-5)], W_, 3); [K.gar([(a-2, b+q), (a-6, b+q*1.8)], W_, 1.1) for q in (-2, 0, 2)]; K.simpan('setir_telepon')
def lain():
    W_ = PT+(255,); K = Kan(14, 56, 14, KO); [K.tx(0, 19-i*12.6, q, 4.6, (236, 60, 48, 255) if q == 'N' else W_, 'arialbd') for i, q in enumerate('RNDB')]; K.simpan('gigi')
    K = Kan(46, 32, 14, (22, 22, 24)); K.pol([(0, 9), (-9.4, -6.8), (9.4, -6.8)], None, (240, 62, 52), 2.0); K.pol([(0, 4.2), (-5.2, -4.4), (5.2, -4.4)], None, (240, 62, 52), 1.5); K.simpan('hazard')
    # tuas: kiri wiper, kanan lampu; 44 x 40
    K = Kan(44, 40, 12, KO); y = 10; [K.pol([(x-4, y), (x-3, y+4.4), (x+3, y+4.4), (x+4, y)], None, W_, .6) for x in (-12, 4)]; [K.gar([(x+i, y-1.8), (x+i, y+6)], W_, .4) for x in (-12, 4) for i in (-1.6, 0, 1.6)]; K.tx(4, y-4.6, 'REAR', 3.2, W_, 'arialbd'); K.tx(-12, y-4.6, 'OFF', 3.2, W_, 'arialbd'); K.tx(15, y, 'INT', 3.2, W_, 'arialbd')
    y = -10; K.busur(-10, y, 3, 90, 270, W_, .8); K.gar([(-10, y+3), (-10, y-3)], W_, .8); [K.gar([(-8.6, y+q), (-5, y+q)], W_, .7) for q in (-2.4, -.8, .8, 2.4)]; K.ling(5, y, 2, None, W_, .8); [K.gar([(5+kut(3, t)[0], y+kut(3, t)[1]), (5+kut(4.4, t)[0], y+kut(4.4, t)[1])], W_, .6) for t in range(0, 360, 45)]; K.tx(15, y, 'OFF', 3.2, W_, 'arialbd'); K.simpan('tuas')
    K = Kan(44, 74, 10, KO); [K.kot(x-3.4, y-2.4, x+3.4, y+2.4, None, .6, W_, .6) for x, y in ((-10, 12), (10, 12), (-10, -10), (10, -10))]; K.tx(-10, 5, 'AUTO', 2.4, W_, 'arialbd'); K.ling(-12, 30, 2, None, W_, .7); K.gar([(-10, 30), (-4, 30)], W_, .7); K.gar([(4, 28), (10, 32)], W_, .8); K.ling(10, 30, 3, None, W_, .5); K.simpan('jendela')
    K = Kan(60, 30, 10, (240, 240, 238)); K.kot(-30, 5, 30, 15, (244, 178, 24)); D = (40, 40, 42); K.tx(3, 10, 'AIRBAG', 6, D, 'arialbd'); K.pol([(-22, 13.4), (-26, 6.6), (-18, 6.6)], D); K.tx(-22, 9, '!', 4, (244, 178, 24)); K.ling(-20, -5, 8, None, (206, 30, 36), 1.6); K.gar([(-25.6, .6), (-14.4, -10.6)], (206, 30, 36), 1.6); K.ling(-20, -1.4, 1.6, D); K.gar([(-20, -3), (-22, -7), (-17, -7), (-15.6, -10)], D, 1.2); [K.gar([(-6, 1-i*2.4), (26-(i % 3)*4, 1-i*2.4)], D, .7) for i in range(6)]; K.simpan('airbag')
def normal(h, n): gy, gx = np.gradient(h); N = np.dstack([-gx, gy, np.ones_like(h)]); N /= np.linalg.norm(N, axis=2)[..., None]; Image.fromarray(((N*.5+.5)*255).astype('uint8')).save(O+n+'.png'); print(n, h.shape)
def kain():
    """Kulit sintetis berlubang (bagian tengah jok) dan kulit polos (sisi). Ubin 1024 px = 160 mm."""
    n = 1024; Y, X = np.mgrid[0:n, 0:n].astype(float); rg = np.random.default_rng(7); f = np.fft.fft2(rg.normal(size=(n, n))); ky, kx = np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n), indexing='ij'); k = np.hypot(kx, ky); kasar = np.real(np.fft.ifft2(f*np.exp(-((k-.085)/.03)**2))); kasar /= kasar.std(); g = np.clip(kasar, -1.6, 1.6)
    p = n/32.; q = np.minimum(np.hypot((X % p)-p/2, (Y % p)-p/2), np.hypot(((X+p/2) % p)-p/2, ((Y+p/2) % p)-p/2)); L = 1/(1+np.exp((q-4.2)/.7))
    c = 33+1.7*g; im = np.dstack([c, c, c+1.5])*(1-.82*L[..., None]); Image.fromarray(im.clip(0, 255).astype('uint8')).save(O+'kain.png'); normal(g*.55-L*3.2, 'kain_n'); Image.fromarray(np.dstack([c, c, c+1.5]).clip(0, 255).astype('uint8')).save(O+'kain_sisi.png'); normal(g*.65, 'kain_sisi_n')
def _normal(h, kuat, nama):
    """Peta tinggi berulang -> peta normal."""
    dx = (np.roll(h, -1, 1)-np.roll(h, 1, 1))*kuat; dy = (np.roll(h, -1, 0)-np.roll(h, 1, 0))*kuat; n = np.stack([-dx, dy, np.ones_like(h)], 2); n /= np.linalg.norm(n, axis=2)[..., None]; Image.fromarray(((n*.5+.5)*255).round().astype('uint8')).save(O+nama+'.png'); print(nama, h.shape)
def _derau(n, s, rng): f = np.fft.fft2(rng.standard_normal((n, n))); q = np.fft.fftfreq(n)*n; g = np.exp(-(q[:, None]**2+q[None]**2)/(2*(n/s/2)**2)); h = np.real(np.fft.ifft2(f*g)); return (h-h.mean())/h.std()
def halus():
    """Peta normal umum: bintik plastik, serat karbon, dan tenunan plafon."""
    rng = np.random.default_rng(5); n = 512; h = _derau(n, 9, rng); h2 = _derau(n, 22, rng); k = np.maximum(np.abs(h), .12)+.25*np.abs(h2); _normal(-np.exp(-k*3), 3.2, 'bintik_n')
    y, x = np.mgrid[0:n, 0:n]/n; p = ((x+y)*16) % 1; _normal(np.minimum(p, 1-p)*2, 6, 'karbon_n')
    _normal(.5*np.sin(2*np.pi*x*64)*np.sin(2*np.pi*y*64)+.25*rng.standard_normal((n, n)), 1.1, 'tenun_n')
if __name__ == '__main__': meter(); layar(); ac(); ikon(); setir(); lain(); kain(); halus()
