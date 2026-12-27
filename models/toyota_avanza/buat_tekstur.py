"""Tekstur kabin Avanza, digambar menurut foto dasbor. Jalankan: python buat_tekstur.py"""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
F = lambda n, s: ImageFont.truetype(f'C:/Windows/Fonts/{n}.ttf', max(4, int(s))); O = 'textures/'; PT = (238, 241, 244)
def kanvas(w, h, k, bg): return Kan(w, h, k, bg)
class Kan:
    """Kanvas satuan mm, pusat di tengah, y ke atas; digambar 2x lalu diperkecil."""
    def __init__(s, w, h, k, bg): s.k = k*2; s.W, s.H = int(w*k*2), int(h*k*2); s.im = Image.new('RGBA' if len(bg) == 4 else 'RGB', (s.W, s.H), bg); s.d = ImageDraw.Draw(s.im)
    def P(s, a, b): return (s.W/2+a*s.k, s.H/2-b*s.k)
    def kot(s, a0, b0, a1, b1, c=None, r=0, garis=None, t=0): s.d.rounded_rectangle([*s.P(a0, b1), *s.P(a1, b0)], r*s.k, fill=c, outline=garis, width=max(1, int(t*s.k)))
    def tx(s, a, b, q, h, c=PT, f='segoeuib', an='mm'): s.d.multiline_text(s.P(a, b), q, fill=c, font=F(f, h*s.k*1.36), anchor=an, align='center', spacing=h*s.k*.12)
    def gar(s, P, c, t): s.d.line([s.P(*p) for p in P], fill=c, width=max(1, int(t*s.k)), joint='curve')
    def pol(s, P, c, garis=None, t=0): s.d.polygon([s.P(*p) for p in P], fill=c, outline=garis, width=max(1, int(t*s.k)))
    def ling(s, a, b, r, c=None, garis=None, t=0): s.d.ellipse([*s.P(a-r, b+r), *s.P(a+r, b-r)], fill=c, outline=garis, width=max(1, int(t*s.k)))
    def busur(s, a, b, r, t0, t1, c, t): s.d.arc([*s.P(a-r, b+r), *s.P(a+r, b-r)], -t1, -t0, fill=c, width=max(1, int(t*s.k)))
    def simpan(s, n): im = s.im.resize((s.W//2, s.H//2), Image.LANCZOS); im.save(O+n+'.png'); print(n, im.size)
def meter():
    """Muka meter 330 x 110 mm: tachometer kiri, layar tengah, spidometer kanan."""
    K = kanvas(330, 110, 6, (7, 8, 9)); ABU = (92, 96, 100); pol = lambda c, r, t: (c+r*math.cos(math.radians(t)), r*math.sin(math.radians(t)))
    for cx, isi in ((-77, 'rpm'), (77, 'kmh')):
        K.ling(cx, 0, 47, (12, 13, 15)); K.ling(cx, 0, 43.5, (28, 30, 33)); K.ling(cx, 0, 35, (15, 16, 18))
        for i in range(16): K.ling(cx, 0, 33-i*1.45, None, (24+i%2*5, 25+i%2*5, 28+i%2*5), .35)
        K.busur(cx, 0, 43.5, 204, 336, (7, 8, 9), 9)
        if isi == 'rpm':
            sd = lambda v: 204-28.1*v
            for i in range(17): t = sd(i/2); K.gar([pol(cx, 42.6, t), pol(cx, 37 if i%2 == 0 else 39.6, t)], PT if i < 13 else (226, 44, 36), 1.9 if i%2 == 0 else 1.0)
            K.busur(cx, 0, 43.8, sd(8), sd(6.2), (200, 30, 26), 1.4)
            for i in range(9): K.tx(*pol(cx, 29.2, sd(i)), str(i), 6.4, PT if i < 7 else (226, 60, 50), 'segoeui')
            K.tx(cx, 13.5, 'x1000r/min', 2.6, PT, 'segoeui')
        else:
            sd = lambda v: 204-1.15*v if v <= 120 else 66-.90*(v-120)
            for i in range(23): t = sd(i*10); K.gar([pol(cx, 42.6, t), pol(cx, 37 if i%2 == 0 else 39.6, t)], PT, 1.6 if i%2 == 0 else .9)
            for v in (0, 20, 40, 60, 80, 100, 120, 140, 180, 220): K.tx(*pol(cx, 29, sd(v)), str(v), 4.3, PT, 'segoeui')
            K.tx(cx, 14, 'km/h', 3.2, PT, 'segoeui')
        # lampu isyarat di bawah jarum
    m = (226, 40, 34); ku = (240, 176, 30); K.ling(-55, -33.5, 3.4, None, m, .8); K.tx(-55, -33.5, '!', 4.2, m); K.busur(-55, -33.5, 4.8, 130, 230, m, .8); K.busur(-55, -33.5, 4.8, -50, 50, m, .8); K.kot(-103, -34, -95, -29.5, None, .6, m, .8); K.tx(-99, -31.8, '- +', 2.6, m)
    K.pol([(38, 37.5), (42.4, 30), (33.6, 30)], None, ku, .9); K.tx(38, 32.8, '!', 3.8, ku); K.tx(94, -31.5, 'ECO', 3.6, (40, 120, 70)); K.kot(58, -34.5, 65.5, -29.8, None, .8, ku, .8)
    for sx in (-1, 1): K.pol([(sx*32.5, 45), (sx*27, 49), (sx*27, 46.7), (sx*22, 46.7), (sx*22, 43.3), (sx*27, 43.3), (sx*27, 41)], (30, 92, 50))
    # layar informasi tengah
    K.kot(-23, -41, 23, 39, (12, 22, 28)); K.kot(-22, -40, 22, 38, (16, 30, 37)); K.tx(-3, 32.5, '15.0', 5.2); K.tx(9, 32, 'km/L', 2.6, PT, 'segoeui'); K.ling(0, 5, 19, (18, 36, 44), (226, 231, 234), .9); K.ling(0, 5, 15.6, None, (120, 140, 150), .3)
    for i in range(60): t = math.radians(i*6); K.gar([(18*math.cos(t), 5+18*math.sin(t)), ((15.2 if i%5 == 0 else 16.9)*math.cos(t), 5+(15.2 if i%5 == 0 else 16.9)*math.sin(t))], PT, .9 if i%15 == 0 else .35)
    K.tx(0, 17.6, '12', 3.4); K.tx(0, -7.2, '6', 3.4); K.gar([(0, 5), (-13.5, 5.3)], PT, .9); K.gar([(0, 5), (-3, 13.6)], PT, 1.3); K.ling(0, 5, 1.4, PT)
    K.kot(-20, -24.6, 20, -20.2, None, .5, (150, 170, 178), .35); K.kot(-19.4, -24, -5, -20.8, (215, 225, 230)); K.tx(-13, -32.6, 'P', 9.5); K.tx(-2.5, -29.5, 'ODO', 2.3, PT, 'segoeui'); K.tx(20.5, -29.5, '1002 km', 2.9, PT, 'segoeui', 'rm'); K.tx(20, -35.5, '26°C', 3.4, PT, 'segoeui', 'rm'); K.simpan('meter')
def layar():
    """Muka head unit 9 inci 226 x 132 mm."""
    K = kanvas(226, 132, 6, (6, 6, 8)); x0, x1, y0, y1 = -104, 88, -56, 55; g = np.zeros((int((y1-y0)*12), int((x1-x0)*12), 3)); H, W = g.shape[:2]; Y, X = np.mgrid[0:H, 0:W]; u = X/W; v = Y/H; r = np.exp(-(((u-.5)/.42)**2+((v-.62)/.20)**2)); s = np.exp(-(((u-.5)/.20)**2+((v-.60)/.14)**2))
    for c, (a, b, e) in enumerate(((6, 24, 130), (16, 84, 120), (44, 136, 80))): g[..., c] = a+b*r+e*s+8*(1-v)
    K.im.paste(Image.fromarray(np.clip(g, 0, 255).astype('uint8')), tuple(int(q) for q in K.P(x0, y1))); K.d = ImageDraw.Draw(K.im); K.kot(-101, 45, -95, 51, PT, .6); cx, cy = -8, 17
    K.ling(cx, cy, 31, (8, 22, 48), PT, 1.8)
    for i in range(60): t = math.radians(i*6); a = 29 if i%5 else 26; K.gar([(cx+a*math.cos(t), cy+a*math.sin(t)), (cx+30*math.cos(t), cy+30*math.sin(t))], PT, .9 if i%5 == 0 else .35)
    K.gar([(cx, cy), (cx+8, cy-15)], PT, 1.8); K.gar([(cx, cy), (cx+14, cy+23)], PT, 1.1); K.ling(cx, cy, 1.8, PT)
    K.tx(-72, 35, 'January', 5, PT, 'segoeui'); K.tx(-72, 18, '6', 13); K.gar([(-96, 6), (-48, 6)], (150, 190, 215), .6); K.tx(-72, 0, 'Wednesday', 5, PT, 'segoeui'); K.tx(56, 35, 'Now Playing', 4.6, PT, 'segoeui'); K.tx(56, 9.5, '98.30 MHz', 4.4, PT); K.gar([(31, 6), (81, 6)], (150, 190, 215), .6); K.tx(56, 0, 'FM1', 4.6, PT, 'segoeui'); K.gar([(56, 14), (56, 24)], (240, 210, 40), 1.4)
    for q in (4, 7): K.busur(56, 24, q, -40, 40, (240, 210, 40), 1); K.busur(56, 24, q, 140, 220, (240, 210, 40), 1)
    K.gar([(x0+2, -20.5), (x1-2, -20.5)], (225, 235, 242), 1.8)
    for i, n in enumerate(('T-Link', 'Navigation', 'USB', 'Radio', 'Bluetooth')):
        a = -96+i*36; K.kot(a, -53, a+33, -24, (36, 172, 232) if i == 3 else (16, 34, 58), 0, None if i == 3 else (170, 190, 205), .6); K.tx(a+16.5, -47.5, n, 4.2, PT, 'segoeui'); m = a+16.5
        if i == 0: K.kot(m-7, -40, m+2, -32, None, .8, PT, 1); K.kot(m-2, -42, m+8, -35, PT, .8)
        elif i == 1: K.pol([(m-8, -40), (m+8, -40), (m+3, -33), (m-3, -33)], (220, 90, 60)); K.ling(m, -36, 3, PT)
        elif i == 2: K.kot(m-3, -42, m+3, -34, (230, 215, 130), .8); K.kot(m-2, -34, m+2, -30.5, None, .2, PT, .7)
        elif i == 3:
            K.gar([(m, -42), (m, -34)], PT, 1.2)
            for q in (3, 5.5): K.busur(m, -34, q, -40, 40, PT, .9); K.busur(m, -34, q, 140, 220, PT, .9)
        else: K.kot(m-4, -42, m+4, -30, None, .8, PT, .9); K.gar([(m-2, -38), (m+2, -34), (m, -32), (m, -40), (m+2, -38), (m-2, -34)], PT, .6)
    K.tx(-8, -61, 'TOYOTA', 3.6, (150, 152, 156))
    for i, b in enumerate((47, 33, 7, -7)): K.ling(100, b, 3.4, (30, 8, 10), (236, 58, 66), .8); K.tx(100, b, ('', '', '+', '–')[i], 4, (236, 90, 96)); 
    K.tx(100, 20, 'VOL', 2.6, (170, 172, 176)); K.gar([(100, 47), (100, 50)], (236, 90, 96), .8); K.kot(98.4, 31.6, 101.6, 34, (236, 90, 96)); K.ling(100, -31, 1.4, (20, 20, 22), (110, 112, 116), .4); K.kot(94, -57, 106, -36, (16, 16, 18), .8, (52, 53, 56), .4); K.simpan('layar')
def ac():
    """Panel AC 170 x 56 mm."""
    K = kanvas(170, 56, 8, (9, 10, 12)); g = (64, 67, 72)
    for x in (-57, 57): K.gar([(x, 26), (x, -20)], g, .5)
    K.kot(-56, -19.5, 56, 25, (14, 15, 18), 1.5); K.gar([(-84, 3), (-57, 3)], g, .5); K.gar([(57, 3), (84, 3)], g, .5); K.pol([(-71, 17), (-74, 11), (-68, 11)], (90, 190, 225)); K.pol([(-71, -11), (-74, -5), (-68, -5)], PT)
    for x0, n in ((-38, 'suhu'), (29, 'kipas')):
        for i in range(8): K.kot(x0+i*2.8, 2, x0+i*2.8+2.2, 3.4+i*1.15, PT)
    kp = lambda x, y, s: [K.pol([(x+s*math.cos(t+d)*r, y+s*math.sin(t+d)*r) for r, d in ((.15, 0), (.8, -.35), (1, .1), (.75, .5), (.15, .3))], PT) for t in np.arange(4)*math.pi/2]
    kp(55, 14, 2.8); kp(71, 13, 4.4); kp(71.5, -9, 3); K.kot(-15, 9, -9, 14, None, .4, PT, .8); [K.gar([(-15+i*2, 8.4), (-15+i*2, 6)], PT, .6) for i in range(4)]; K.ling(12.5, 14, 2, PT); K.gar([(12, 11), (10, 5), (4, 5), (2, 1.5)], PT, 2); K.gar([(3, 12.5), (7.5, 12.5)], PT, 1)
    K.tx(-47.5, -11.5, 'A/C', 5.4, PT, 'segoeui'); K.tx(-32, -10.2, 'MAX\nCOOL', 3.7, PT, 'segoeui'); K.tx(48.5, -12.4, 'OFF', 5.0, PT, 'segoeui'); K.gar([(-19, -13.5), (-19, -11), (-15.5, -8.4), (-10, -8.4), (-8, -11), (-8, -13.5), (-19, -13.5)], PT, .9); K.ling(-16, -13.5, 1.6, (9, 10, 12), PT, .8); K.ling(-11, -13.5, 1.6, (9, 10, 12), PT, .8)
    for x in (-49, -15): K.kot(x-2.2, -3.8, x+2.2, -2.2, (212, 226, 90), .3)
    for x in (-50, -32, -14, 52): K.kot(x-2, -22.5, x+2, -21, (190, 194, 198), .3)
    K.simpan('ac')
def start():
    K = kanvas(32, 32, 16, (20, 21, 23)); K.ling(0, 9.2, 2, (190, 245, 120)); K.tx(0, 2.2, 'ENGINE', 3.4, (222, 226, 230)); K.tx(0, -3, 'START', 3.6, (222, 226, 230)); K.tx(0, -8, 'STOP', 3.6, (222, 226, 230)); K.simpan('start')
T0 = (255, 255, 255, 0)
def setir():
    """Ikon tombol kiri setir 72 x 58 mm (latar tembus) dan tombol kanan bawah."""
    K = kanvas(72, 58, 12, (225, 228, 232, 0)); C = (226, 229, 233, 255); K.tx(-16, 6, 'MODE', 3.3, C); K.pol([(-28.5, 6), (-26, 8), (-26, 4)], C); K.kot(-29.6, 4, -28.6, 8, C); K.pol([(-3.5, 6), (-6, 8), (-6, 4)], C); K.kot(-3.4, 4, -2.4, 8, C)
    for b, s in ((17.5, '+'), (-5.5, '–')): K.pol([(-19.5, b-1), (-18, b-1), (-16, b-2.6), (-16, b+2.6), (-18, b+1), (-19.5, b+1)], C); K.tx(-13.4, b, s, 4, C)
    K.gar([(6.5, 17.4), (9, 19.8), (11.5, 17.4)], C, .8); K.gar([(6.5, -5.4), (9, -7.8), (11.5, -5.4)], C, .8); K.tx(9, 6, 'ENTER', 3.1, C); K.busur(-18, -23.3, 3, 100, 260, C, 1.6); K.ling(-17, -21, 1.0, C); K.ling(-17, -25.6, 1.0, C); K.kot(-3.5, -23.5, -1.5, -19.8, C, 1); K.busur(-2.5, -22, 2.2, 180, 360, C, .5); K.gar([(-2.5, -24.2), (-2.5, -25.8)], C, .6); K.pol([(3.8, -22), (1.8, -25), (5.8, -25)], C); K.simpan('setir_ikon')
    K = kanvas(16, 9, 24, (225, 228, 232, 0)); K.tx(0, 0, 'TRIP', 4, C); K.simpan('trip')
def tuas():
    K = kanvas(20, 74, 12, (225, 228, 232, 0)); C = (232, 235, 238, 255)
    for i, s in enumerate('PRND'): K.tx(-3, 30-i*12.5, s, 6.4, C)
    K.tx(5, -20, 'S', 6.4, C); K.tx(-3, -32, 'B', 6.4, C); K.simpan('gigi')
    K = kanvas(56, 20, 14, (225, 228, 232, 0)); C = (232, 235, 238, 255)
    for x in (-16, -7): K.gar([(x-3, 5), (x+3, 5)], C, .7); K.busur(x, 5, 3.4, 180, 360, C, .7); K.gar([(x, 1.5), (x, -4)], C, .7)
    K.ling(6, 0, 3.2, None, C, .7); [K.gar([(6+3.8*math.cos(t), 3.8*math.sin(t)), (6+5.6*math.cos(t), 5.6*math.sin(t))], C, .7) for t in np.arange(8)*math.pi/4]; K.pol([(16, 0), (20, 3), (20, 1.2), (25, 1.2), (25, -1.2), (20, -1.2), (20, -3)], None, C, .6); K.simpan('tuas_lampu')
def airbag():
    K = kanvas(100, 66, 10, (244, 244, 242)); K.kot(-50, 17, 50, 33, (246, 214, 24)); K.pol([(-42, 19), (-34, 31.5), (-26, 19)], (20, 20, 20)); K.tx(-34, 23.4, '!', 8, (246, 214, 24)); K.tx(12, 25, 'AIRBAG', 12, (20, 20, 20)); K.ling(-24, -6, 19, (255, 255, 255), (208, 34, 32), 4.4); K.ling(-22, 4, 3.6, (30, 30, 30)); K.gar([(-22, 0), (-24, -10), (-13, -11), (-12, -18)], (30, 30, 30), 3); K.gar([(-35, 4), (-33, -14), (-18, -16)], (30, 30, 30), 2.4); K.gar([(-37, 7.5), (-11, -19.5)], (208, 34, 32), 4)
    K.gar([(4, 16), (4, -32)], (70, 70, 70), .6); K.gar([(4, -8), (49, -8)], (70, 70, 70), .6); K.pol([(14, -2), (25, 1), (25, 13), (14, 10)], None, (30, 30, 30), 1); K.pol([(36, -2), (25, 1), (25, 13), (36, 10)], None, (30, 30, 30), 1)
    for i in range(5): K.kot(12, -29+i*4, 44-(i%2)*8, -27.6+i*4, (120, 120, 122))
    K.simpan('airbag')
def _normal(h, kuat, nama):
    """Peta tinggi berulang -> peta normal."""
    dx = (np.roll(h, -1, 1)-np.roll(h, 1, 1))*kuat; dy = (np.roll(h, -1, 0)-np.roll(h, 1, 0))*kuat; n = np.stack([-dx, dy, np.ones_like(h)], 2); n /= np.linalg.norm(n, axis=2)[..., None]; Image.fromarray(((n*.5+.5)*255).round().astype('uint8')).save(O+nama+'.png'); print(nama, h.shape)
def _derau(n, s, rng): f = np.fft.fft2(rng.standard_normal((n, n))); q = np.fft.fftfreq(n)*n; g = np.exp(-(q[:, None]**2+q[None]**2)/(2*(n/s/2)**2)); h = np.real(np.fft.ifft2(f*g)); return (h-h.mean())/h.std()
def bahan():
    rng = np.random.default_rng(5); n = 512; h = _derau(n, 9, rng); h2 = _derau(n, 22, rng); k = np.maximum(np.abs(h), .12)+.25*np.abs(h2); _normal(-np.exp(-k*3), 3.2, 'bintik_n')
    # serat karbon miring: pita 45 derajat
    y, x = np.mgrid[0:n, 0:n]/n; p = ((x+y)*16) % 1; _normal(np.minimum(p, 1-p)*2, 6, 'karbon_n')
    # kain jok: garis gelombang tegak saling menyilang seperti foto
    W = 1024; y, x = np.mgrid[0:W, 0:W]/W; g = np.zeros((W, W))
    for i in range(16):
        for s, f in ((1, 3), (-1, 3)): c = (i+.5)/16+s*.017*np.sin(2*np.pi*(f*y+(i%2)*.5)); d = np.abs((x-c+.5) % 1-.5); g = np.maximum(g, np.exp(-(d/.0026)**2))
    t = rng.standard_normal((W, W)); b = np.array([66, 55, 52.])[None, None]*(1+.10*t[..., None]); im = b*(1-g[..., None]*.62)+np.array([15, 14, 15.])*g[..., None]*.62; Image.fromarray(np.clip(im, 0, 255).astype('uint8')).save(O+'kain.png'); _normal(-g*1.3+.18*t+.35*np.sin(2*np.pi*x*170)*np.sin(2*np.pi*y*170), 1.3, 'kain_n')
    t = rng.standard_normal((n, n)); y, x = np.mgrid[0:n, 0:n]/n; _normal(.5*np.sin(2*np.pi*x*64)*np.sin(2*np.pi*y*64)+.25*t, 1.1, 'tenun_n')
def isyarat():
    K = kanvas(80, 24, 14, (24, 25, 27)); C = (170, 174, 178); K.tx(-18, 0, 'PASSENGER AIRBAG', 3.1, C, 'segoeui'); K.pol([(9, -6), (13, 6), (17, -6)], None, C, .7); K.ling(13, 1, 1.4, C); m = (236, 70, 56)
    for x, y in ((22, 6), (28, 6), (34, 6), (25, -6), (31, -6)): K.ling(x, y, 1.2, m)
    K.simpan('isyarat')
def krom_teks():
    K = kanvas(70, 12, 16, (30, 32, 36)); K.pol([(-33, -4), (-25, 4), (-19, 4), (-27, -4)], (30, 120, 210)); K.tx(8, 0, 'AVANZA', 8, (205, 208, 212), 'arialbi'); K.simpan('label_avanza')
if __name__ == '__main__':
    for f in (meter, layar, ac, start, setir, tuas, airbag, bahan, isyarat, krom_teks): f()
