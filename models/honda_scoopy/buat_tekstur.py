"""Tekstur Scoopy: stiker, ikon, lantai karet, kulit jok. Semuanya digambar sendiri."""
from pathlib import Path
import math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
O = Path(__file__).resolve().parent/'textures'; O.mkdir(exist_ok=True); W = 'C:/Windows/Fonts/'
F = lambda n, s: ImageFont.truetype(W+n, s); TB, TR, CL = 'arialbd.ttf', 'arial.ttf', 'rockb.ttf'
CL = CL if Path(W+CL).exists() else 'georgiab.ttf'
def kanvas(w, h, c=(0, 0, 0, 0)): im = Image.new('RGBA', (w, h), c); return im, ImageDraw.Draw(im)
def tulis(d, xy, s, f, c, a='mm'): d.text(xy, s, font=f, fill=c, anchor=a)
def normal(h, k):
    gy, gx = np.gradient(np.pad(h, 4, mode='wrap')); gx, gy = gx[4:-4, 4:-4]*k, gy[4:-4, 4:-4]*k; n = np.stack([-gx, gy, np.ones_like(gx)], 2); n /= np.linalg.norm(n, axis=2)[..., None]; return Image.fromarray(((n*.5+.5)*255).astype('u1'))
SC = {  # huruf SCOOPY khas: kotak membulat dengan celah stensil
 'S': [[(1,.0),(.18,0),(0,.12),(0,.34),(.14,.46)],[(.86,.54),(1,.66),(1,.88),(.82,1),(0,1)],[(.14,.46),(.86,.54)]], 'C': [[(1,0),(.2,0),(0,.16),(0,.84),(.2,1),(1,1)]], 'O': [[(0,.36),(0,.16),(.2,0),(.8,0),(1,.16),(1,.36)],[(0,.64),(0,.84),(.2,1),(.8,1),(1,.84),(1,.64)]],
 'P': [[(0,1),(0,0),(.82,0),(1,.14),(1,.44),(.82,.58),(.28,.58)]], 'Y': [[(0,0),(0,.36),(.2,.54),(.8,.54),(1,.36),(1,0)],[(.5,.54),(.5,1)]]}
def scoopy(d, x, y, h, c, tb=.20, w=.86, jr=.36):
    for k in 'SCOOPY':
        for g in SC[k]: p = [(x+a*h*w, y+b*h) for a, b in g]; d.line(p, fill=c, width=int(h*tb), joint='curve')
        x += h*(w+jr)
    return x
def simpan(im, n, k=1): (im if k == 1 else im.resize((im.width//k, im.height//k), Image.LANCZOS)).save(O/n)
# stiker peringatan
im, d = kanvas(1024, 680, (14, 15, 18, 255)); w = (225, 228, 232, 255); b = (38, 110, 190, 255); d.rectangle((14, 14, 1009, 665), outline=w, width=6); d.line((14, 350, 1010, 350), fill=w, width=5); d.line((340, 14, 340, 350), fill=w, width=5); d.line((670, 14, 670, 350), fill=w, width=5); d.line((500, 350, 500, 665), fill=w, width=5)
for cx in (177, 505): d.ellipse((cx-118, 64, cx+118, 300), fill=b, outline=w, width=8)
d.polygon([(110,140),(172,158),(172,240),(110,222)], fill=w); d.polygon([(244,140),(182,158),(182,240),(244,222)], fill=w); d.ellipse((455, 110, 555, 210), fill=w); d.rectangle((440, 176, 570, 200), fill=b); d.polygon([(445,214),(565,214),(585,262),(425,262)], fill=w)
for i in range(4): d.rounded_rectangle((700+i*72, 70+(i%2)*30, 752+i*72, 300), 10, outline=w, width=7)
d.polygon([(250,385),(330,450),(170,450)], fill=w); d.rectangle((190, 450, 310, 500), fill=w); d.rounded_rectangle((140, 540, 230, 630), 12, outline=w, width=8); tulis(d, (330, 590), '1.5 kg', F(TB, 56), w); d.rounded_rectangle((590, 430, 760, 610), 20, outline=w, width=8); tulis(d, (870, 520), 'MAX', F(TB, 60), w); simpan(im, 'peringatan.png', 2)
# muka kunci (37 x 34 mm)
im, d = kanvas(1110, 1020); w = (232, 235, 238, 255); s = 30; mm = lambda x, y: ((x+31)*s, (17-y)*s); f = F(TB, 78)
x, y = mm(-1.5, 13); d.arc((x-34, y-34, x+34, y+34), -60, 240, fill=w, width=9); d.line((x, y-46, x, y-4), fill=w, width=9)
x, y = mm(1.2, -6); d.rounded_rectangle((x-26, y-8, x+26, y+34), 6, fill=w); d.arc((x-18, y-38, x+18, y+10), 180, 360, fill=w, width=9)
x, y = mm(-27.8, -7.5); d.line((x, y-34, x, y+34), fill=w, width=10); x, y = mm(-24.5, -13.3); tulis(d, (x, y), 'SEAT', F(TB, 58), w); x, y = mm(-13.5, -13.2); d.ellipse((x-30, y-30, x+30, y+30), outline=w, width=9)
t = Image.new('RGBA', (260, 90)); ImageDraw.Draw(t).text((130, 45), 'PUSH', font=F(TB, 58), fill=w, anchor='mm'); t = t.rotate(38, expand=True, resample=Image.BICUBIC); x, y = mm(-3.2, -11.6); im.alpha_composite(t, (int(x-t.width/2), int(y-t.height/2))); simpan(im, 'kunci.png', 2)
im, d = kanvas(400, 226); tulis(d, (200, 113), 'SEAT', F(TB, 130), w); simpan(im, 'seat.png')
# teks
im, d = kanvas(1400, 260); e = scoopy(d, 40, 40, 170, (250, 246, 240, 255), .19, .86, .36); print('lebar scoopy', e); im = im.crop((0, 0, int(e), 260)); simpan(im, 'scoopy.png'); g = Image.new('RGBA', im.size, (20, 20, 22, 255)); g.putalpha(im.split()[3]); g.save(O/'scoopy_hitam.png')
im, d = kanvas(1200, 260); tulis(d, (600, 130), 'HONDA', F(CL, 210), (18, 18, 20, 255)); bb = im.getbbox(); im.crop(bb).save(O/'honda_hitam.png'); g = Image.new('RGBA', im.size, (235, 237, 240, 255)); g.putalpha(im.split()[3]); g.crop(bb).save(O/'honda_putih.png')
# pita kilau samping: 1400 x 260 (panjang : tinggi ~ 5.4)
im, d = kanvas(2800, 520); pt = (222, 196, 170, 255); d.polygon([(0,300),(130,130),(2600,130),(2800,300)], fill=pt); d.polygon([(0,330),(2760,330),(2500,372),(120,372)], fill=(236, 214, 190, 235))
def bintang(cx, cy, r, c):
    p = []
    for k in range(64): a = k*math.tau/64; q = r/((abs(math.cos(a))**.5+abs(math.sin(a))**.5)**2); p.append((cx+math.cos(a)*q, cy+math.sin(a)*q*1.15))
    d.polygon(p, fill=c)
simpan(im, 'pita.png', 2)
im, d = kanvas(512, 512); bintang(256, 256, 250, (240, 222, 200, 255)); simpan(im, 'bintang.png')
# lantai karet: garis lengkung melingkar seperti alur asli (12 cm ulang)
N = 1024; y, x = np.mgrid[0:N, 0:N]/N; h = np.zeros((N, N))
for cx, cy in ((.25, .25), (.75, .75)):
    dx = (x-cx+.5) % 1-.5; dy = (y-cy+.5) % 1-.5; r = np.hypot(dx, dy); m = r < .345; g = np.abs(((r*16) % 1)-.5) < .16; h = np.maximum(h, (g & m & (r > .05))*1.)
rng = np.random.default_rng(3); h += rng.random((N, N))*.05; h = np.asarray(Image.fromarray((h*200).astype('u1')).filter(ImageFilter.GaussianBlur(1.6)), float)/200; normal(h, 7.).save(O/'lantai_n.png')
# kulit jok halus
N = 512; q = np.random.default_rng(5).random((N, N)); f1 = np.fft.fft2(q); kx = np.fft.fftfreq(N)[:, None]; ky = np.fft.fftfreq(N)[None]; k = np.hypot(kx, ky); h = np.real(np.fft.ifft2(f1*np.exp(-((k-.075)/.028)**2))); h = (h-h.min())/(h.max()-h.min()); normal(np.abs(h-.5)*2, 5.).save(O/'jok_n.png')

# speedometer: 150 x 100 mm, 16 px/mm (tata letak dari foto resmi 06)
S = 16; im, d = kanvas(2400, 1600, (13, 14, 17, 255)); X = lambda x: (75+x)*S; Y = lambda y: (50-y)*S; hj, pt, kn, mr = (58, 232, 128, 255), (238, 241, 244, 255), (255, 176, 40, 255), (255, 74, 56, 255)
f = lambda n, u: F(n, int(u*S)); p = lambda L: [(X(a), Y(b)) for a, b in L]
d.polygon(p([(-26,41.2),(-18,42.6),(0,43.2),(18,42.6),(26,41.2),(25,40.2),(6,40.4),(0,38.6),(-6,40.4),(-25,40.2)]), fill=hj); tulis(d, (X(0), Y(35.6)), 'ECO', f(TB, 4.6), hj)
c = (28, 36); d.ellipse((X(c[0]-3.6), Y(c[1]+3.6), X(c[0]+3.6), Y(c[1]-3.6)), outline=hj, width=9); tulis(d, (X(c[0]), Y(c[1])), 'A', f(TB, 5), hj)
bx, by = -26, 33; bl = (70, 120, 200, 255); d.pieslice((X(bx-1), Y(by+3), X(bx+6), Y(by-3)), -90, 90, fill=bl); [d.line((X(bx-5), Y(by+2.4-i*1.6), X(bx-1), Y(by+2.4-i*1.6)), fill=bl, width=9) for i in range(4)]
q = Image.new('RGBA', (1400, 260)); e = scoopy(ImageDraw.Draw(q), 20, 40, 170, pt, .20, .92, .30); q = q.crop((0, 0, int(e), 260)).resize((int(34*S), int(34*S*260/e)), Image.LANCZOS); im.alpha_composite(q, (int(X(-17)), int(Y(29.8)-q.height/2)))
ex, ey = 44, 24; d.rounded_rectangle((X(ex-3.6), Y(ey+2), X(ex+3), Y(ey-2.6)), 14, outline=kn, width=9); d.line((X(ex-1.6), Y(ey+3.6), X(ex+1.6), Y(ey+3.6)), fill=kn, width=9); d.line((X(ex), Y(ey+3.6), X(ex), Y(ey+2)), fill=kn, width=9); d.rectangle((X(ex+3), Y(ey+1), X(ex+4.6), Y(ey-2)), outline=kn, width=8); d.line((X(ex-5), Y(ey+1), X(ex-5), Y(ey-2)), fill=kn, width=9)
d.ellipse((X(-40), Y(20.5), X(-35.4), Y(15.9)), fill=mr)
for sx in (1, -1):
    d.polygon(p([(sx*(52-abs(t)*.02-(t*t)*.022), t+4) for t in np.linspace(-11, 11, 30)]+[(sx*50, -7), (sx*46.6, -2.6), (sx*43.6, 4), (sx*46.6, 10.6), (sx*50, 15)][::1]), fill=hj); d.polygon(p([(sx*51, 4), (sx*47.6, 7), (sx*47.6, 5.2), (sx*45.2, 5.2), (sx*45.2, 2.8), (sx*47.6, 2.8), (sx*47.6, 1)]), fill=(8, 30, 18, 255))
d.rounded_rectangle((X(41), Y(-14.5), X(48), Y(-19.6)), 8, outline=mr, width=9); d.line((X(42.6), Y(-13.4), X(44), Y(-13.4)), fill=mr, width=12); d.line((X(45.2), Y(-13.4), X(46.6), Y(-13.4)), fill=mr, width=12); tulis(d, (X(43), Y(-17)), '-', f(TB, 4), mr); tulis(d, (X(46), Y(-17)), '+', f(TB, 3.6), mr)
d.line((X(-41), Y(-20), X(-35), Y(-17.6)), fill=kn, width=18); d.ellipse((X(-43), Y(-18.4), X(-39.4), Y(-22)), outline=kn, width=9); [d.arc((X(-36-r), Y(-15+r), X(-36+r), Y(-15-r)), 200, 320, fill=kn, width=8) for r in (2, 3.6, 5.2)]
# LCD lonjong
lc = Image.new('L', im.size); k = [(37.5*np.sign(math.cos(a))*abs(math.cos(a))**.72, -7+27.5*np.sign(math.sin(a))*abs(math.sin(a))**.80) for a in np.linspace(0, math.tau, 200)]; ImageDraw.Draw(lc).polygon(p(k), fill=255)
g = np.linspace(0, 1, im.height)[:, None]; w = np.stack([np.repeat(a+(b-a)*g, im.width, 1) for a, b in ((122, 98), (142, 122), (134, 116))]+[np.full((im.height, im.width), 255.)], 2).astype('u1'); im.paste(Image.fromarray(w), (0, 0), lc); d = ImageDraw.Draw(im); tk = (24, 32, 30, 255)
SG = {'0': 'abcdef'}
def digit(x, y, w_, h_, t_):
    for s in 'abcdef':
        a = {'a': [(x, y+h_), (x+w_, y+h_)], 'd': [(x, y), (x+w_, y)], 'f': [(x, y+h_), (x, y+h_/2)], 'e': [(x, y+h_/2), (x, y)], 'b': [(x+w_, y+h_), (x+w_, y+h_/2)], 'c': [(x+w_, y+h_/2), (x+w_, y)]}[s]
        (x0, y0), (x1, y1) = a; g_ = t_*.62; hor = abs(y0-y1) < 1e-6
        if hor: L = [(x0+g_, y0), (x0+g_+t_/2, y0+t_/2), (x1-g_-t_/2, y0+t_/2), (x1-g_, y0), (x1-g_-t_/2, y0-t_/2), (x0+g_+t_/2, y0-t_/2)]
        else: L = [(x0, y0-g_), (x0+t_/2, y0-g_-t_/2), (x0+t_/2, y1+g_+t_/2), (x0, y1+g_), (x0-t_/2, y1+g_+t_/2), (x0-t_/2, y0-g_-t_/2)]
        d.polygon(p(L), fill=tk)
digit(5, -1.5, 9.5, 16, 2.7); x = -13
d.ellipse((X(-19.4), Y(14.6), X(-16.2), Y(11.4)), outline=tk, width=6); d.line((X(-17.8), Y(14), X(-17.8), Y(13), X(-16.8), Y(13)), fill=tk, width=5)
for x in (-13.6, -7, -3): digit(x, 11.2, 2.2, 3.8, .75)
[d.rectangle((X(-9.3), Y(y+.35), X(-8.6), Y(y-.35)), fill=tk) for y in (12.2, 14)]
d.line((X(-36.5), Y(-6.6), X(36), Y(-6.6)), fill=tk, width=9); d.rounded_rectangle((X(11), Y(-4.2), X(26), Y(-9)), 34, fill=(110, 131, 124, 255), outline=tk, width=7); tulis(d, (X(18.5), Y(-6.6)), 'km/h', f(TB, 4), tk)
tulis(d, (X(-14), Y(-11.6)), 'TOTAL TRIP AVG.', f(TB, 3.3), tk); d.rounded_rectangle((X(5.5), Y(-9.6), X(28.5), Y(-13.6)), 28, fill=tk); tulis(d, (X(17), Y(-11.6)), 'OIL CHANGE', f(TB, 3), (122, 142, 134, 255))
digit(-2, -20, 3.4, 5, 1.0); digit(4.4, -20, 3.4, 5, 1.0); d.rectangle((X(2.4), Y(-19.7), X(3), Y(-20.4)), fill=tk); tulis(d, (X(17.5), Y(-17.6)), 'km/L', f(TB, 4), tk)
tulis(d, (X(-18), Y(-26)), 'E', f(TB, 4.4), tk); tulis(d, (X(18), Y(-26)), 'F', f(TB, 4.4), tk); [d.rounded_rectangle((X(-14+i*4.7), Y(-24.2), X(-10.6+i*4.7), Y(-27.8)), 14, fill=tk) for i in range(6)]
simpan(im, 'meter.png', 2)
# lencana sayap sederhana + ikon saklar
def ikon(n, fn, s=256): im, d = kanvas(s, s); fn(d, s); simpan(im, n)
def sayap(d, s):
    for i in range(6): t = i/5; d.polygon([(s*(.86-.02*i), s*(.14+.085*i)), (s*(.30+.05*i), s*(.40+.055*i)), (s*(.18+.05*i), s*(.62+.02*i)), (s*(.36+.05*i), s*(.50+.05*i)), (s*(.84-.02*i), s*(.185+.085*i))], fill=(214, 217, 222, 255))
    tulis(d, (s/2, s*.86), 'HONDA', F(CL, int(s*.21)), (214, 217, 222, 255))
w = (228, 231, 235, 255); ikon('lencana.png', sayap, 512)
ikon('ik_sein.png', lambda d, s: (d.polygon([(s*.02, s*.5), (s*.26, s*.28), (s*.26, s*.72)], fill=w), d.polygon([(s*.98, s*.5), (s*.74, s*.28), (s*.74, s*.72)], fill=w)))
ikon('ik_klakson.png', lambda d, s: (d.polygon([(s*.15, s*.42), (s*.4, s*.42), (s*.75, s*.2), (s*.75, s*.8), (s*.4, s*.58), (s*.15, s*.58)], outline=w, width=14), [d.line((s*.82, s*y, s*.98, s*(y+(y-.5)*.3)), fill=w, width=12) for y in (.35, .5, .65)]))
ikon('ik_starter.png', lambda d, s: (d.arc((s*.16, s*.16, s*.84, s*.84), 20, 330, fill=w, width=18), d.polygon([(s*.9, s*.42), (s*.98, s*.66), (s*.72, s*.62)], fill=w), d.polygon([(s*.54, s*.28), (s*.36, s*.54), (s*.5, s*.54), (s*.44, s*.74), (s*.64, s*.46), (s*.5, s*.46)], fill=w)))
ikon('ik_lampu.png', lambda d, s: (d.pieslice((s*.4, s*.2, s*1.0, s*.8), -90, 90, outline=w, width=14), [d.line((s*.08, s*y, s*.6, s*y), fill=w, width=14) for y in (.26, .42, .58, .74)]))
ikon('ik_henti.png', lambda d, s: (d.arc((s*.12, s*.12, s*.88, s*.88), 0, 360, fill=w, width=16), tulis(d, (s/2, s/2), 'A', F(TB, int(s*.55)), w)))

def ban_samping():
    """Tulisan dinding ban (100/90-12 depan, 110/90-12 belakang)."""
    import importlib.util
    q = Path(__file__).resolve().parent.parent/'honda_vario_160'/'make_livery.py'; sp = importlib.util.spec_from_file_location('mliv', q); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); m.OUT = Path(__file__).resolve().parent/'textures'
    m.make_tyre_sidewall('ban_f', '100/90-12  59J', 'MB86  TUBELESS'); m.make_tyre_sidewall('ban_r', '110/90-12  64J', 'MB86  TUBELESS')

def esp():
    """Lencana eSP: huruf perak bergaya kotak di dasar hitam."""
    im, d = kanvas(1000, 300, (12, 13, 15, 255)); c = (214, 217, 222, 255); w = 40
    d.rounded_rectangle((30, 24, 970, 204), 44, fill=c); h = (12, 13, 15, 255)
    d.rounded_rectangle((52, 44, 330, 184), 34, fill=c); d.rounded_rectangle((104, 72, 276, 100), 12, fill=h); d.rectangle((104, 128, 340, 156), fill=h)
    d.rectangle((318, 24, 336, 204), fill=h); d.rectangle((410, 72, 640, 96), fill=h); d.rectangle((336, 132, 560, 156), fill=h); d.rectangle((622, 24, 640, 204), fill=h); d.rounded_rectangle((716, 72, 900, 124), 14, fill=h); d.rectangle((716, 160, 970, 204), fill=h)
    tulis(d, (500, 250), 'ENHANCED SMART POWER', F(TB, 58), c); im.save(O/'esp.png')
def pelat_honda():
    """Pelat pajangan 188 x 55 mm: lambang sayap bergaris + HONDA."""
    im, d = kanvas(1880, 550, (14, 15, 17, 255)); c = (206, 209, 214, 255); tulis(d, (1090, 275), 'HONDA', F(CL, 300), c)
    for i in range(6): y = 130+i*48; x0 = 150+i*26; x1 = 455-i*4; d.polygon([(x0, y), (x1-60, y+4), (x1, y-26+i*6), (x1-20, y+30), (x0+40, y+32)], fill=c)
    im.save(O/'pelat.png')
def pita_samping():
    """Pita samping 363 x 31 satuan foto: pita utama, garis tipis, dua bintang berlubang, ujung depan memudar."""
    k = 8; w, h = 363*k, 44*k; o = 6*k; im, d = kanvas(w, h); c = (214, 184, 162, 255); q = lambda L: [(a*k, b*k+o) for a, b in L]
    d.polygon(q([(0, 0), (328, 0), (352, 18.6), (24, 19.2)]), fill=c); d.polygon(q([(28, 25), (361, 25), (350, 30), (36, 30)]), fill=(226, 200, 180, 255))
    a = np.asarray(im).copy(); x = np.arange(w)/k; a[..., 3] = (a[..., 3]*np.clip((x-2)/34, 0, 1)**.7).astype('u1'); im = Image.fromarray(a); d = ImageDraw.Draw(im)
    for cx, cy, r in ((67, 20.5, 17), (132, 23.5, 11)):
        for s, f in ((1.0, (236, 214, 192, 255)), (.86, (0, 0, 0, 0))):
            p = []
            for i in range(96): g = i*math.tau/96; z = r*s/((abs(math.cos(g))**.62+abs(math.sin(g))**.62)**(1/.62)); p.append(((cx+math.cos(g)*z)*k, (cy+math.sin(g)*z)*k+o))
            d.polygon(p, fill=f)
    simpan(im, 'pita_samping.png', 2)
def scoopy_sisi():
    im, d = kanvas(2400, 260); e = scoopy(d, 30, 40, 170, (252, 249, 244, 255), .23, .98, .62); im.crop((0, 0, int(e-.62*170+30), 260)).save(O/'scoopy_sisi.png'); print('scoopy_sisi', int(e-.62*170+30))
