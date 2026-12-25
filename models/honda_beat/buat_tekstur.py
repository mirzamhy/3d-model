"""Tekstur BeAT: stiker, ikon, lantai karet, kulit jok. Semuanya digambar sendiri."""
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
def simpan(im, n, k=1): (im if k == 1 else im.resize((im.width//k, im.height//k), Image.LANCZOS)).save(O/n)
# stiker peringatan
im, d = kanvas(1024, 680, (14, 15, 18, 255)); w = (225, 228, 232, 255); b = (38, 110, 190, 255); d.rectangle((14, 14, 1009, 665), outline=w, width=6); d.line((14, 350, 1010, 350), fill=w, width=5); d.line((340, 14, 340, 350), fill=w, width=5); d.line((670, 14, 670, 350), fill=w, width=5); d.line((500, 350, 500, 665), fill=w, width=5)
for cx in (177, 505): d.ellipse((cx-118, 64, cx+118, 300), fill=b, outline=w, width=8)
d.polygon([(110,140),(172,158),(172,240),(110,222)], fill=w); d.polygon([(244,140),(182,158),(182,240),(244,222)], fill=w); d.ellipse((455, 110, 555, 210), fill=w); d.rectangle((440, 176, 570, 200), fill=b); d.polygon([(445,214),(565,214),(585,262),(425,262)], fill=w)
for i in range(4): d.rounded_rectangle((700+i*72, 70+(i%2)*30, 752+i*72, 300), 10, outline=w, width=7)
d.polygon([(250,385),(330,450),(170,450)], fill=w); d.rectangle((190, 450, 310, 500), fill=w); d.rounded_rectangle((140, 540, 230, 630), 12, outline=w, width=8); tulis(d, (330, 590), '1.5 kg', F(TB, 56), w); d.rounded_rectangle((590, 430, 760, 610), 20, outline=w, width=8); tulis(d, (870, 520), 'MAX', F(TB, 60), w); simpan(im, 'peringatan.png', 2)
# teks
im, d = kanvas(1200, 260); tulis(d, (600, 130), 'HONDA', F(CL, 210), (18, 18, 20, 255)); bb = im.getbbox(); im.crop(bb).save(O/'honda_hitam.png'); g = Image.new('RGBA', im.size, (235, 237, 240, 255)); g.putalpha(im.split()[3]); g.crop(bb).save(O/'honda_putih.png')
# lantai karet: garis lengkung melingkar seperti alur asli (12 cm ulang)
N = 1024; y, x = np.mgrid[0:N, 0:N]/N; h = np.zeros((N, N))
for cx, cy in ((.25, .25), (.75, .75)):
    dx = (x-cx+.5) % 1-.5; dy = (y-cy+.5) % 1-.5; r = np.hypot(dx, dy); m = r < .345; g = np.abs(((r*16) % 1)-.5) < .16; h = np.maximum(h, (g & m & (r > .05))*1.)
rng = np.random.default_rng(3); h += rng.random((N, N))*.05; h = np.asarray(Image.fromarray((h*200).astype('u1')).filter(ImageFilter.GaussianBlur(1.6)), float)/200; normal(h, 7.).save(O/'lantai_n.png')
# kulit jok halus
N = 512; q = np.random.default_rng(5).random((N, N)); f1 = np.fft.fft2(q); kx = np.fft.fftfreq(N)[:, None]; ky = np.fft.fftfreq(N)[None]; k = np.hypot(kx, ky); h = np.real(np.fft.ifft2(f1*np.exp(-((k-.075)/.028)**2))); h = (h-h.min())/(h.max()-h.min()); normal(np.abs(h-.5)*2, 5.).save(O/'jok_n.png')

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
    """Tulisan dinding ban (80/90-14 depan, 90/90-14 belakang, data AHM)."""
    import importlib.util
    q = Path(__file__).resolve().parent.parent/'honda_vario_160'/'make_livery.py'; sp = importlib.util.spec_from_file_location('mliv', q); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); m.OUT = Path(__file__).resolve().parent/'textures'
    m.make_tyre_sidewall('ban_f', '80/90-14  40P', 'TUBELESS'); m.make_tyre_sidewall('ban_r', '90/90-14  46P', 'TUBELESS')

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

# serat karbon 2x2, rusuk mika, pola intan plastik
n = 512; s = n//8; y, x = np.mgrid[0:n, 0:n]; w_ = ((x//s+y//s) % 4) < 2; u = (x % s)/s-.5; v = (y % s)/s-.5; nx = np.where(w_, 0, u*1.1); ny = np.where(w_, v*1.1, 0); nz = np.sqrt(1-np.clip(nx**2+ny**2, 0, .9)); Image.fromarray(np.uint8(np.stack([nx*.5+.5, ny*.5+.5, nz*.5+.5], -1)*255)).save(O/'karbon_n.png'); c = np.where(w_, 46, 24); Image.fromarray(np.uint8(np.stack([c, c, c+2], -1))).save(O/'karbon.png')
h = np.abs(((np.mgrid[0:256, 0:256][1]/256*8) % 1)-.5)*2; normal(h, 9.).save(O/'rusuk_n.png')
# speedometer 660 px foto M1 = 2048 px. Sudut angka: 0 di 244 derajat, 140 di 52 derajat (dari garis skala foto)
Z = 2048/660; im, d = kanvas(2048, 2048, (12, 13, 15, 255)); C = 1024; P = lambda r, a: (C+math.cos(math.radians(a))*r*Z, C-math.sin(math.radians(a))*r*Z); A = lambda k: 244-192*k/140; pt = (240, 242, 245, 255); mr = (226, 40, 44, 255); FI = 'arialbi.ttf'
d.arc((C-207*Z, C-207*Z, C+207*Z, C+207*Z), -244, -52, fill=pt, width=int(4*Z))
for k in range(0, 1401, 25):
    k /= 10; a = A(k); b = k % 10 == 0; r0 = 168 if k % 20 == 0 else 176 if b else 188; d.line((*P(r0, a), *P(204, a)), fill=pt, width=int((7 if k % 20 == 0 else 5 if b else 2.4)*Z))
AK = {'0': [[(0,.12),(.12,0),(.88,0),(1,.12),(1,.88),(.88,1),(.12,1),(0,.88),(0,.12)]], '1': [[(.15,0),(.6,0),(.6,1)]], '2': [[(0,0),(.88,0),(1,.12),(1,.5),(0,.5),(0,1),(1,1)]], '4': [[(.1,0),(.1,.62),(1,.62)],[(.78,0),(.78,1)]], '6': [[(.9,0),(.12,0),(0,.12),(0,1),(1,1),(1,.46),(0,.46)]], '8': [[(.1,0),(.9,0),(.9,.46),(.1,.46),(.1,0)],[(0,.46),(1,.46),(1,1),(0,1),(0,.46)]]}
def angka(cx, cy, s, h, lw):   # angka kotak miring seperti di foto M1
    w_, j_ = h*.78, h*.30; L = len(s)*w_+(len(s)-1)*j_; x = cx-L/2
    for c in s:
        for g in AK[c]: d.line([(x+a*w_+(.5-b)*h*.16, cy+(b-.5)*h) for a, b in g], fill=pt, width=lw, joint='curve')
        x += w_+j_
for k in range(0, 141, 20): x_, y_ = P(134, A(k)); angka(x_, y_, str(k), 18*Z, int(5.2*Z))
tulis(d, (C, C-97*Z), 'km/h', F(FI, int(13*Z)), pt); d.arc((C-88*Z, C-88*Z, C+88*Z, C+88*Z), 100, 250, fill=mr, width=int(5*Z)); d.arc((C-88*Z, C-88*Z, C+88*Z, C+88*Z), 250, 320, fill=pt, width=int(5*Z)); d.arc((C-80*Z, C-80*Z, C+80*Z, C+80*Z), 90, 320, fill=(120, 124, 130, 255), width=int(1.5*Z))
tulis(d, (C+48*Z, C+121*Z), 'PGM-FI', F(FI, int(27*Z)), pt); tulis(d, (C+46*Z, C+140*Z), 'FUEL INJECTION', F(FI, int(11*Z)), pt); d.line((C-26*Z, C+131*Z, C+120*Z, C+131*Z), fill=pt, width=int(1.4*Z))
hj, kn, bi = (58, 232, 128, 255), (255, 176, 40, 255), (70, 130, 255, 255); R_ = 284; g_ = int(3*Z)
def di(a): return P(R_, a)
x_, y_ = di(137); d.ellipse((x_-13*Z, y_-13*Z, x_+13*Z, y_+13*Z), outline=hj, width=g_); tulis(d, (x_, y_), 'A', F(TB, int(17*Z)), hj)
x_, y_ = di(121); d.rounded_rectangle((x_-14*Z, y_-9*Z, x_+14*Z, y_+10*Z), 8, outline=mr, width=g_); [d.rectangle((x_+q*Z-3*Z, y_-13*Z, x_+q*Z+3*Z, y_-9*Z), fill=mr) for q in (-8, 8)]
x_, y_ = di(106); d.pieslice((x_-2*Z, y_-10*Z, x_+20*Z, y_+10*Z), -90, 90, fill=bi); [d.line((x_-16*Z, y_+q*Z, x_+4*Z, y_+q*Z), fill=bi, width=g_) for q in (-8, -3, 3, 8)]
x_, y_ = di(91); [d.polygon([(x_+e*20*Z, y_), (x_+e*8*Z, y_-10*Z), (x_+e*8*Z, y_-4*Z), (x_+e*1*Z, y_-4*Z), (x_+e*1*Z, y_+4*Z), (x_+e*8*Z, y_+4*Z), (x_+e*8*Z, y_+10*Z)], fill=hj) for e in (-1, 1)]
x_, y_ = di(76); d.line([(x_-14*Z, y_-2*Z), (x_-8*Z, y_-8*Z), (x_+6*Z, y_-8*Z), (x_+13*Z, y_-2*Z), (x_+13*Z, y_+7*Z), (x_-10*Z, y_+7*Z), (x_-14*Z, y_+2*Z), (x_-14*Z, y_-2*Z)], fill=kn, width=g_, joint='curve'); d.line((x_-5*Z, y_-13*Z, x_+5*Z, y_-13*Z), fill=kn, width=g_)
x_, y_ = di(61); d.ellipse((x_-8*Z, y_-8*Z, x_+8*Z, y_+8*Z), fill=(255, 60, 50, 255)); x_, y_ = di(47); d.line((x_, y_-13*Z, x_, y_+3*Z), fill=kn, width=int(5*Z)); d.ellipse((x_-6*Z, y_, x_+6*Z, y_+11*Z), fill=kn); [d.line((x_+7*Z, y_+q*Z, x_+15*Z, y_+q*Z), fill=kn, width=g_) for q in (-9, -2, 5)]
simpan(im, 'meter.png', 2)
# LCD biru: angka tujuh ruas dan penunjuk bensin
im, d = kanvas(1024, 462, (18, 112, 178, 255)); hx = (14, 26, 38, 255); RU = dict(zip('0123456789', ('abcdef', 'bc', 'abged', 'abgcd', 'fgbc', 'afgcd', 'afgecd', 'abc', 'abcdefg', 'abcdfg')))
def ruas(x, y, h, c, lw):
    w = h*.52; g = dict(a=((x,y),(x+w,y)), b=((x+w,y),(x+w,y+h/2)), c=((x+w,y+h/2),(x+w,y+h)), d=((x,y+h),(x+w,y+h)), e=((x,y+h/2),(x,y+h)), f=((x,y),(x,y+h/2)), g=((x,y+h/2),(x+w,y+h/2)))
    for q in RU[c]: (a, b), (e, f_) = g[q]; d.line((a+(e-a)*.08, b+(f_-b)*.08, e-(e-a)*.08, f_-(f_-b)*.08), fill=hx, width=lw)
for i, c in enumerate('000000'): ruas(80+i*145, 60, 170, c, 20)
tulis(d, (965, 215), 'km', F(TB, 52), hx); tulis(d, (70, 370), 'E', F(TB, 80), hx); tulis(d, (960, 370), 'F', F(TB, 80), hx); [d.rectangle((130+i*128, 335, 238+i*128, 405), fill=hx) for i in range(6)]; simpan(im, 'lcd.png')
# tulisan tutup tabung rem, emblem BeAT, muka kunci
im, d = kanvas(900, 600); w = (225, 228, 232, 255); [tulis(d, (450, 90+i*105), q, F(TB, 62), w) for i, q in enumerate(('WARNING', 'CLEAN FILLER CAP', 'BEFORE REMOVING', 'USE ONLY DOT 3 OR', 'DOT 4 BRAKE FLUID'))]; simpan(im, 'rem.png', 2)
def beat(d, x, y, h, c, lw):
    """BeAT miring: B dan A bersudut, garis tengah e memanjang."""
    M = lambda a, b: (x+a*h+(1-b)*h*.34, y+b*h); G = lambda P: d.line([M(*q) for q in P], fill=c, width=lw, joint='curve')
    G([(0,0),(.82,0),(.98,.14),(.90,.44),(.74,.5),(.18,.5)]); G([(.74,.5),(.92,.60),(.84,.88),(.68,1),(0,1),(0,.28)]); G([(1.22,.62),(1.96,.62),(1.96,.40),(1.84,.28),(1.34,.28),(1.22,.42),(1.22,.88),(1.34,1),(1.96,1)]); G([(2.22,1),(2.22,.22),(2.44,0),(3.10,0),(3.10,1)]); G([(2.22,.60),(3.10,.60)]); G([(3.30,0),(4.34,0)]); G([(3.82,0),(3.82,1)])
im, d = kanvas(2600, 640); beat(d, 110, 110, 420, (225, 229, 234, 255), 92); bb = im.getbbox(); im.crop(bb).resize(((bb[2]-bb[0])//2, (bb[3]-bb[1])//2), Image.LANCZOS).save(O/'beat.png'); print('beat', (bb[2]-bb[0])/(bb[3]-bb[1]))
# muka kunci 48 x 54 mm, pusat kenop (0,0), letak tanda dari foto resmi
im, d = kanvas(1440, 1620); m_ = lambda x, y: ((x+24)*30, (24-y)*30); x, y = m_(18.6, 20.2); d.arc((x-62, y-62, x+62, y+62), -55, 235, fill=w, width=18); d.line((x, y-80, x, y-6), fill=w, width=18); x, y = m_(21.0, -7.0); d.ellipse((x-9, y-9, x+9, y+9), fill=w)
x, y = m_(19.5, -13.8); d.rounded_rectangle((x-42, y-8, x+42, y+62), 10, fill=w); d.arc((x-30, y-62, x+30, y+20), 180, 360, fill=w, width=15); x, y = m_(-1, -27); d.ellipse((x-54, y-54, x+54, y+54), outline=w, width=17); d.ellipse((x-8, y-92, x+8, y-76), fill=w)
x, y = m_(-19.8, -14.7); d.line((x, y-52, x, y+56), fill=w, width=15); d.ellipse((x-9, y-94, x+9, y-76), fill=w); x, y = m_(-13.6, -23.2); tulis(d, (x, y), 'SEAT', F('arialbd.ttf', 82), w); d.polygon([(x+10, y-82), (x+44, y-82), (x+44, y-48)], fill=w)
q = Image.new('RGBA', (340, 190)); e = ImageDraw.Draw(q); e.text((170, 120), 'PUSH', font=F(TB, 82), fill=w, anchor='mm'); e.line((70, 44, 270, 44), fill=w, width=10); e.polygon([(70, 26), (40, 44), (70, 62)], fill=w); e.polygon([(270, 26), (300, 44), (270, 62)], fill=w); q = q.rotate(27, expand=True, resample=Image.BICUBIC); x, y = m_(12.6, -20.0); im.alpha_composite(q, (int(x-q.width/2), int(y-q.height/2))); simpan(im, 'kunci.png')
ban_samping(); esp(); pelat_honda()
im, d = kanvas(256, 256); tulis(d, (128, 128), 'ECO', F(FI, 104), hj); simpan(im, 'ik_eco.png')
