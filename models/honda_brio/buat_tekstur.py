"""Tekstur kabin Honda Brio RS, digambar sendiri menurut foto kabin. Jalankan: python buat_tekstur.py"""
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
def kecepatan():
    """Muka spidometer, jari-jari 50 satuan; 0 pada 205,6 derajat, 180 pada -24,7 derajat."""
    K = Kan(100, 100, 7, (17, 18, 20)); K.ling(0, 0, 50, (15, 16, 18)); K.ling(0, 0, 49.6, None, MR, 1.7); K.ling(0, 0, 36, (24, 25, 28)); K.ling(0, 0, 15, (17, 18, 20)); t = lambda v: 205.6-v*230.3/180
    for v in range(0, 181, 2):
        u = v % 10 == 0; w = v % 20 == 0; a, b = (41.5, 46.6) if w else (43, 46.6) if u else (44.8, 46.6); K.gar([kut(a, t(v)), kut(b, t(v))], (150, 176, 226) if w else PT, 1.7 if w else .8 if u else .5)
    for v in range(0, 181, 20): x, y = kut(33.5 if v < 100 else 32, t(v)); K.tx(x, y, str(v), 5.4)
    K.tx(0, 24.5, 'km/h', 3.4)
    # daerah gelap bawah dengan lampu penunjuk
    L = [(-34, -21), (-15, -13.5)]+[kut(20, a) for a in range(222, 319, 6)]+[(15, -13.5), (34, -21)]+[kut(41, a) for a in range(-32, -149, -6)]; K.pol(L, (10, 10, 12)); K.gar([(-36, -22), (-15, -13), *[kut(19.8, a) for a in range(221, 320, 6)], (15, -13), (36, -22)], (44, 45, 50), .7)
    G = (86, 88, 92)
    for sx in (-1, 1): K.pol([(sx*23, -20.5), (sx*19, -17.4), (sx*19, -19.3), (sx*16, -19.3), (sx*16, -21.7), (sx*19, -21.7), (sx*19, -23.6)], G)
    A = (246, 128, 22); K.ling(13, -28, 2.5, None, A, .6); K.tx(13, -28, '!', 3, A, 'arialbd'); [K.busur(13, -28, 3.6, a, a+80, A, .6) for a in (-40, 140)]; K.ling(23.5, -29.2, 1.2, A); K.pol([(21.6, -34.6), (25.4, -34.6), (24.6, -30.8), (22.4, -30.8)], A); K.gar([(22, -30.6), (25.6, -34)], (10, 10, 12), .5)
    K.simpan('meter_kec')
def putaran():
    """Muka takometer: 0 pada 208 derajat, 18 derajat tiap 1000 r/min; daerah merah 6,6-8."""
    K = Kan(100, 100, 5, (17, 18, 20)); K.ling(0, 0, 50, (15, 16, 18)); K.ling(0, 0, 38, (24, 25, 28)); t = lambda v: 208-18*v; K.busur(0, 0, 46.8, t(8), t(6.6), MR, 6.5)
    for i in range(0, 41): v = i/5; w = i % 5 == 0; K.gar([kut(41.5 if w else 44, t(v)), kut(46.6, t(v))], PT, 1.7 if w else .7)
    for v in range(9): x, y = kut(33, t(v)); K.tx(x, y, str(v), 7)
    K.tx(4, 18, 'x1000 r/min', 3.6); G = (92, 94, 98); K.tx(26, 0, 'ECO', 5, G); K.ling(20, 12, 3.4, None, G, .8); K.kot(-9, -36, 9, -20, (12, 13, 15), 2, PT, 1.2); K.tx(0, -28, 'P', 11, PT, 'arialbd'); K.simpan('meter_rpm')
SEG = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc', '8': 'abcdefg', '9': 'abcdfg', '-': 'g'}
def seg(K, a, b, s, h, c, t):
    w = h*.50
    for ch in s:
        if ch == ':': [K.ling(a+.4, b+q*h*.22, t*.7, c) for q in (-1, 1)]; a += h*.28; continue
        if ch == '.': K.ling(a-h*.06, b-h/2+t*.3, t*.65, c); a += h*.12; continue
        g = h*.05; B = dict(a=[(g, h/2), (w-g, h/2)], b=[(w, h/2-g), (w, g)], c=[(w, -g), (w, -h/2+g)], d=[(g, -h/2), (w-g, -h/2)], e=[(0, -h/2+g), (0, -g)], f=[(0, g), (0, h/2-g)], g=[(g, 0), (w-g, 0)])
        for z in SEG.get(ch, ''): K.gar([(a+x+y*.10, b+y) for x, y in B[z]], c, t)
        a += w+h*.20
def mid():
    """Lingkar kanan: skala konsumsi bensin sesaat di atas, layar LCD abu di bawah."""
    K = Kan(100, 100, 6, (12, 13, 15)); K.ling(0, 0, 50, (13, 14, 16)); t = lambda v: 150-v*3.6
    for v in range(0, 21): w = v % 10 == 0; K.gar([kut(39.5 if w else 42 if v % 5 else 41, t(v)), kut(46, t(v))], PT, 1.8 if w else .9)
    for v, q in ((0, '0'), (10, '10'), (20, '20 km/L')): x, y = kut(34.6 if v < 20 else 33.5, t(v)); K.tx(x-(3 if v == 20 else 0), y, q, 4.6)
    im = Image.new('L', K.im.size, 0); d = ImageDraw.Draw(im); r = 36; d.ellipse([*K.P(-r, r-6), *K.P(r, -r-6)], fill=255); y0 = K.P(0, 16)[1]; d.rectangle([0, 0, K.W, y0], fill=0); K.im.paste((122, 128, 126), mask=im); K.d = ImageDraw.Draw(K.im); D = (22, 25, 26); seg(K, -12, 8.5, '8:00', 9.5, D, 1.2); seg(K, -25, -7, '000096', 11, D, 1.4); K.tx(24.5, -11, 'km', 3.6, D, 'arialbd'); K.gar([(-30, -15.6), (30, -15.6)], D, .4); K.tx(-20, -23, 'TRIP A', 3.8, D, 'arialbd'); seg(K, -1, -23, '1.1', 9, D, 1.2); K.tx(16, -26, 'km', 3.6, D, 'arialbd')
    for i in range(6): K.kot(-15+i*5.2, -36, -11+i*5.2, -33, D if i < 4 else None, .3, D, .4)
    K.simpan('meter_mid')
def layar():
    """Layar 7 inci 154 x 87 mm: delapan kotak menu biru."""
    K = Kan(154, 87, 7, (10, 26, 62)); y = np.linspace(0, 1, K.H)[:, None]; x = np.linspace(-1, 1, K.W)[None]; g = np.zeros((K.H, K.W, 3)); v = np.exp(-((y-.95)/.5)**2)*np.exp(-(x/.9)**2)
    for c, (a, b) in enumerate(((5, 24), (12, 74), (30, 150))): g[..., c] = a+(b-a)*v
    K.im = Image.fromarray(g.astype('uint8')); K.d = ImageDraw.Draw(K.im); K.kot(-77, 35.5, 77, 43.5, (6, 9, 16)); K.tx(-73, 39.4, '08:00', 4.4, PT, 'arialbd', 'lm'); K.tx(-55.6, 38.8, 'AM', 2.6, PT, 'arial', 'lm'); K.tx(0, 39.4, 'Friday, 05 May 2023', 3.3); K.kot(66, 37.6, 73, 41.2, PT, .6); [K.kot(56+i*1.7, 37.8, 57.2+i*1.7, 38.8+i*.7, PT) for i in range(5)]; K.tx(51, 39.4, 'BT', 2.8)
    N = ('Phone', 'Smartphone|Connection', 'CarPlay', 'Android', 'Radio', 'USB', 'BT Music', 'Setting')
    for i, n in enumerate(N):
        a = -54+(i % 4)*36; b = 12.5 if i < 4 else -20.5; p0 = K.P(a-16.4, b+14.6); w, h = int(32.8*K.k), int(29.2*K.k); q = np.linspace(0, 1, h)[:, None, None]*np.ones((1, w, 1)); im = Image.fromarray(((1-q)*[74, 132, 214]+q*[22, 46, 96]).astype('uint8')); K.im.paste(im, (int(p0[0]), int(p0[1]))); K.d = ImageDraw.Draw(K.im); K.kot(a-16.4, b-14.6, a+16.4, b+14.6, None, .8, (120, 160, 214), .3); y0 = b+3.4
        if i == 0: K.gar([(a-4.5, y0+4), (a-3.4, y0-.6), (a+.6, y0-4), (a+4.8, y0-4.6)], PT, 2); K.gar([(a-5, y0+4.6), (a-3, y0+2)], PT, 3); K.gar([(a+1.8, y0-2.8), (a+4.8, y0-4.8)], PT, 3); [K.busur(a, y0-1, r, 15, 75, PT, .8) for r in (4.5, 6.6)]
        elif i == 1: K.kot(a-2, y0-2, a+7, y0+4.6, None, .8, PT, .9); K.kot(a-7, y0-4.6, a-3.6, y0+2, None, .6, PT, .9)
        elif i == 2: K.busur(a, y0, 5.6, 40, 320, PT, 1); K.pol([(a-1.6, y0+2.8), (a-1.6, y0-2.8), (a+3.6, y0)], PT)
        elif i == 3: K.pol([(a, y0+5.4), (a+5.4, y0-4.6), (a, y0-1.6), (a-5.4, y0-4.6)], PT)
        elif i == 4: K.gar([(a, y0+1), (a-2.4, y0-5)], PT, .9); K.gar([(a, y0+1), (a+2.4, y0-5)], PT, .9); K.ling(a, y0+1.4, 1.3, PT); [K.busur(a, y0+1.4, r, s, s+90, PT, .9) for r in (3.4, 5.4) for s in (-45, 135)]
        elif i == 5: K.kot(a-3, y0-5, a+3, y0+2.4, PT, .8); K.kot(a-1.9, y0+2.6, a+1.9, y0+5.4, None, .2, PT, .8)
        elif i == 6: K.gar([(a-2, y0-3.6), (a-2, y0+4), (a+3.6, y0+5), (a+3.6, y0-2.4)], PT, .9); K.ling(a-3.4, y0-3.6, 1.7, PT); K.ling(a+2.2, y0-2.4, 1.7, PT)
        else: K.ling(a, y0, 3, None, PT, 1.6); [K.gar([(a+kut(3.4, t)[0], y0+kut(3.4, t)[1]), (a+kut(5.4, t)[0], y0+kut(5.4, t)[1])], PT, 1.6) for t in range(0, 360, 45)]
        L = n.split('|'); [K.tx(a, b-8.6-(j-(len(L)-1)/2)*3, s, 2.7) for j, s in enumerate(L)]
    K.simpan('layar')
def orang(K, a, b, h, c, t): K.ling(a+h*.02, b+h*.42, h*.11, c); K.gar([(a, b+h*.24), (a-h*.06, b-h*.16), (a+h*.24, b-h*.18), (a+h*.30, b-h*.46)], c, t)
def ac():
    """Layar AC 116 x 32 mm; ikon tombol terpisah."""
    K = Kan(116, 32, 9, (9, 9, 11)); A = (214, 218, 222); [K.kot(-38, -11+i*2.9, -34.5+i*.75, -8.9+i*2.9, A) for i in range(8)]
    for t in range(0, 360, 90): K.ling(-43.5+kut(1.6, t)[0], -9.4+kut(1.6, t)[1], 1.05, A)
    K.kot(-23, 7.6, -15, 10.4, None, .5, A, .6); K.tx(-19, 9, 'AUTO', 1.7, A); orang(K, 6, -1, 17, A, 1.5); K.gar([(1, 5.4), (5, 5.4)], A, .9); K.pol([(5, 7), (5, 3.8), (7.4, 5.4)], A); K.gar([(-1, -5), (4, -7)], A, .9); K.pol([(3.4, -5.2), (4.4, -8.8), (7, -8)], A); K.tx(22, 5, 'A/C ON', 3, A); K.kot(33, 9, 42, 10.8, PT); [K.kot(43.6, -11.6+i*2.9, 48.6, -9.5+i*2.9, (34, 84, 222)) for i in range(7)]; K.simpan('ac')
    # deret bawah 116 x 12: ON/OFF kipas, kosong, muka, muka-kaki, MAX COOL, A/C
    K = Kan(116, 12, 10, KO); W_ = PT+(255,); xs = [-48, -29, -9.7, 9.7, 29, 48]; [K.ling(xs[0]-6+kut(1.3, t)[0], kut(1.3, t)[1], .9, W_) for t in range(0, 360, 90)]; K.tx(xs[0]+2, 1.6, 'ON', 2.2, W_, 'arialbd'); K.tx(xs[0]+2, -1.6, 'OFF', 2.2, W_, 'arialbd')
    for x, k in ((xs[2], 0), (xs[3], 1)): orang(K, x+1, -.4, 7.5, W_, .8); K.gar([(x-4.6, 1.8), (x-1.6, 1.8)], W_, .6); K.pol([(x-1.8, 2.8), (x-1.8, .8), (x-.2, 1.8)], W_); k and (K.gar([(x-4.6, -2.4), (x-1.6, -2.4)], W_, .6), K.pol([(x-1.8, -1.4), (x-1.8, -3.4), (x-.2, -2.4)], W_))
    K.tx(xs[4], 1.6, 'MAX', 2.2, W_, 'arialbd'); K.tx(xs[4], -1.6, 'COOL', 2.2, W_, 'arialbd'); K.tx(xs[5], 0, 'A/C', 2.9, W_, 'arialbd'); K.simpan('ac_deret')
    # tombol samping: kiri kipas naik/turun, kanan suhu; atlas 40 x 40 (kiri | kanan)
    K = Kan(40, 40, 12, KO); BR = (60, 120, 240, 255)
    for x, c in ((-10, W_), (10, BR)): K.gar([(x-3.6, 11.6), (x, 14.2), (x+3.6, 11.6)], c, .9); K.gar([(x-3.6, -11.6), (x, -14.2), (x+3.6, -11.6)], W_, .9)
    [K.ling(-10+kut(1.5, t)[0], kut(1.5, t)[1], 1., W_) for t in range(0, 360, 90)]; K.simpan('ac_samping')
def lain():
    W_ = PT+(255,); M_ = MR+(255,)
    K = Kan(14, 60, 14, (10, 10, 12)); [K.tx(0, 24-i*9.4, q, 5.6, MR if q in 'PN' else PT, 'arialbd') for i, q in enumerate('PRNDSL')]; K.simpan('gigi')
    K = Kan(40, 40, 14, (150, 12, 22)); K.ling(0, 0, 20, (168, 14, 26)); [K.tx(0, y, q, 5.0, PT, 'arialbd') for q, y in (('ENGINE', 4.6), ('START', -1.6), ('STOP', -9.4))]; K.gar([(-11, -5.4), (11, -5.4)], PT, .6); K.kot(-2.6, 10.8, 2.6, 13.2, (70, 236, 60), 1.2); K.simpan('mesin')
    K = Kan(40, 34, 14, KO); K.tx(-1, 13.4, 'MODE', 3.4, W_, 'arialbd'); K.tx(-10, -2, 'VOL', 3.2, W_, 'arialbd'); K.tx(10, -2, 'CH', 3.2, W_, 'arialbd')
    for x in (-10, 10): K.gar([(x-1.7, 5), (x+1.7, 5)], W_, .7); K.gar([(x, 3.3), (x, 6.7)], W_, .7); K.gar([(x-1.7, -9.4), (x+1.7, -9.4)], W_, .7)
    K.simpan('setir_ikon')
    K = Kan(12, 62, 12, KO); y = 25; [K.gar([(-2, y-1.8), (-2, y+.8), (0, y+2.6), (2, y+.8), (2, y-1.8), (-2, y-1.8)], W_, .5)]; K.tx(0, 21, 'MENU', 1.9, W_); K.ling(-.8, 13, 1.1, W_); K.gar([(-2.4, 9.8), (.8, 9.8), (.4, 11.6), (-2, 11.6)], W_, .5); [K.busur(0, 12, r, -40, 50, W_, .5) for r in (2, 3.2)]; K.tx(0, 0, '+', 5, W_); K.tx(0, -12, '–', 5, W_); K.tx(0, -24, 'USB', 2.4, (90, 92, 96, 255)); K.simpan('layar_tombol')
    K = Kan(20, 20, 14, (20, 20, 22)); K.pol([(0, 6), (-6.4, -4.8), (6.4, -4.8)], None, (240, 70, 60), 1.4); K.pol([(0, 2.8), (-3.6, -3), (3.6, -3)], None, (240, 70, 60), 1.0); K.simpan('hazard')
    K = Kan(26, 30, 12, KO); K.tx(0, 5, 'POWER', 3.2, W_); K.tx(0, 1, 'OUTLET', 3.2, W_); K.gar([(-8, -1.6), (8, -1.6)], W_, .3); K.tx(0, -4.4, '12V', 2.4, W_); K.tx(0, -7.6, '100W MAX', 2.4, W_); K.simpan('soket')
    # tuas: kiri wiper, kanan lampu; 44 x 40
    K = Kan(44, 40, 12, KO); y = 10; [K.pol([(x-4, y), (x-3, y+4.4), (x+3, y+4.4), (x+4, y)], None, W_, .6) for x in (-12, 4)]; [K.gar([(x+i, y-1.8), (x+i, y+6)], W_, .4) for x in (-12, 4) for i in (-1.6, 0, 1.6)]; K.tx(4, y-4.6, 'REAR', 3.2, W_, 'arialbd'); K.tx(-12, y-4.6, 'OFF', 3.2, W_, 'arialbd'); K.tx(15, y, 'INT', 3.2, W_, 'arialbd')
    y = -10; K.busur(-10, y, 3, 90, 270, W_, .8); K.gar([(-10, y+3), (-10, y-3)], W_, .8); [K.gar([(-8.6, y+q), (-5, y+q)], W_, .7) for q in (-2.4, -.8, .8, 2.4)]; K.ling(5, y, 2, None, W_, .8); [K.gar([(5+kut(3, t)[0], y+kut(3, t)[1]), (5+kut(4.4, t)[0], y+kut(4.4, t)[1])], W_, .6) for t in range(0, 360, 45)]; K.tx(15, y, 'OFF', 3.2, W_, 'arialbd'); K.simpan('tuas')
    K = Kan(44, 74, 10, KO); [K.kot(x-3.4, y-2.4, x+3.4, y+2.4, None, .6, W_, .6) for x, y in ((-10, 12), (10, 12), (-10, -10), (10, -10))]; K.tx(-10, 5, 'AUTO', 2.4, W_, 'arialbd'); K.ling(-12, 30, 2, None, W_, .7); K.gar([(-10, 30), (-4, 30)], W_, .7); K.gar([(4, 28), (10, 32)], W_, .8); K.ling(10, 30, 3, None, W_, .5); K.simpan('jendela')
    K = Kan(60, 30, 10, (240, 240, 238)); K.kot(-30, 5, 30, 15, (244, 178, 24)); D = (40, 40, 42); K.tx(3, 10, 'AIRBAG', 6, D, 'arialbd'); K.pol([(-22, 13.4), (-26, 6.6), (-18, 6.6)], D); K.tx(-22, 9, '!', 4, (244, 178, 24)); K.ling(-20, -5, 8, None, (206, 30, 36), 1.6); K.gar([(-25.6, .6), (-14.4, -10.6)], (206, 30, 36), 1.6); K.ling(-20, -1.4, 1.6, D); K.gar([(-20, -3), (-22, -7), (-17, -7), (-15.6, -10)], D, 1.2); [K.gar([(-6, 1-i*2.4), (26-(i % 3)*4, 1-i*2.4)], D, .7) for i in range(6)]; K.simpan('airbag')
def normal(h, n): gy, gx = np.gradient(h); N = np.dstack([-gx, gy, np.ones_like(h)]); N /= np.linalg.norm(N, axis=2)[..., None]; Image.fromarray(((N*.5+.5)*255).astype('uint8')).save(O+n+'.png'); print(n, h.shape)
def kain():
    """Kain bagian tengah jok: rusuk tegak rapat, benang jingga dan putih putus-putus. Ubin 1024 px = 160 mm."""
    n = 1024; r = 32; Y, X = np.mgrid[0:n, 0:n]; rg = np.random.default_rng(4); p = n/r; u = (X/p) % 1; h = np.sin(np.pi*u)**.6; b = np.floor(X/p).astype(int); w = rg.uniform(.80, 1.12, r)[b]; tn = .88+.12*np.sin(Y*2*np.pi/8+b*1.7)*np.sin(X*2*np.pi/8); c = (20+17*h)*w*tn; im = np.dstack([c*1.0, c*1.0, c*1.03])
    for i in range(7):
        k = int((i*13+3) % r); y0 = int(rg.uniform(0, n)); L = int(rg.uniform(60, 150)); m = ((Y-y0) % n < L) & (np.abs(X-(k+1)*p+1.5) < 1.1); im[m] = np.array([(118, 112, 106), (132, 92, 74), (104, 100, 96)][i % 3])*rg.uniform(.75, 1)
    Image.fromarray(im.clip(0, 255).astype('uint8')).save(O+'kain.png'); normal(h*7*tn, 'kain_n')
    # kain sisi jok: anyaman miring halus
    n = 256; Y, X = np.mgrid[0:n, 0:n]; h = np.sin((X+Y)*2*np.pi/8)*.7+np.sin((X-Y)*2*np.pi/8)*.4; c = 26+4.5*h+np.random.default_rng(2).normal(0, 1.6, (n, n)); Image.fromarray(np.dstack([c, c, c+1.2]).clip(0, 255).astype('uint8')).save(O+'kain_sisi.png'); normal(h*1.0, 'kain_sisi_n')
    # sisipan dasbor: gelombang miring seperti karbon
    n = 256; p = 32; Y, X = np.mgrid[0:n, 0:n]; f = ((X+Y*.5)/p) % 1; h = np.where(f < .5, f*2, 2-2*f)*4+np.where(((Y/16).astype(int)+(X/p).astype(int)) % 2, 1.4, 0); c = 26+7*(f < .5)+3*((Y//16+X//p) % 2); Image.fromarray(np.dstack([c, c, c+1]).clip(0, 255).astype('uint8')).save(O+'sisipan.png'); normal(h, 'sisipan_n')
if __name__ == '__main__': kecepatan(); putaran(); mid(); layar(); ac(); lain(); kain()
