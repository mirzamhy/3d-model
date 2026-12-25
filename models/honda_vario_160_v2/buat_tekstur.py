"""Tekstur kokpit digambar dari nol: muka speedometer, muka kunci pintar, atlas ikon saklar. python buat_tekstur.py"""
import json, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
OUT = Path(__file__).resolve().parent/'textures'
def F(n, s):
    for c in (n, 'arialbd.ttf', 'arial.ttf'):
        try: return ImageFont.truetype(c, s)
        except OSError: pass
    return ImageFont.load_default()
# ---------- muka speedometer: 200 x 128 mm -> 12 px/mm. Pusat (0,0) = tengah
S = 12; W, H = 200*S, 128*S; X = lambda x: W/2+x*S; Y = lambda y: H/2-y*S
def tujuh(d, x, y, w, h, t, ch, on, off, mir=.10):
    """Angka tujuh ruas miring; x,y pojok kiri-atas dalam mm."""
    peta = {'0':'abcdef','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgedc','7':'abc','8':'abcdefg','9':'abcdfg','-':'g',' ':''}[ch]; g = t*.16; h2 = h/2
    R = dict(a=[(g+t*.5,0),(w-g-t*.5,0),(w-g-t*1.1,t),(g+t*1.1,t)], d=[(g+t*1.1,h-t),(w-g-t*1.1,h-t),(w-g-t*.5,h),(g+t*.5,h)], g=[(t*.65+g,h2),(t*1.1+g,h2-t/2),(w-t*1.1-g,h2-t/2),(w-t*.65-g,h2),(w-t*1.1-g,h2+t/2),(t*1.1+g,h2+t/2)],
        f=[(0,t*.5+g),(t,t*1.1+g),(t,h2-t*.6-g),(t*.5,h2-g),(0,h2-t*.5-g)], b=[(w,t*.5+g),(w-t,t*1.1+g),(w-t,h2-t*.6-g),(w-t*.5,h2-g),(w,h2-t*.5-g)], e=[(0,h-t*.5-g),(t,h-t*1.1-g),(t,h2+t*.6+g),(t*.5,h2+g),(0,h2+t*.5+g)], c=[(w,h-t*.5-g),(w-t,h-t*1.1-g),(w-t,h2+t*.6+g),(w-t*.5,h2+g),(w,h2+t*.5+g)])
    for k, p in R.items():
        c = on if k in peta else off
        if c: d.polygon([(X(x+a+(h-b)*mir), Y(y-b)) for a, b in p], fill=c)
def deret(d, x, y, w, h, t, sp, s, on, off):
    for ch in s:
        if ch in '.:':
            r = t*.55
            for yy in ((h-r,) if ch == '.' else (h*.32, h*.68)): d.ellipse((X(x-r*.2+(h-yy)*.1)-r*S/1.0, Y(y-yy)-r*S, X(x-r*.2+(h-yy)*.1)+r*S, Y(y-yy)+r*S), fill=on)
            x += t*1.5
        else: tujuh(d, x, y, w, h, t, ch, on, off); x += w+sp
    return x
def teks(d, x, y, s, u, c, a='mm', f='arialbd.ttf'): d.text((X(x), Y(y)), s, font=F(f, int(u*S)), fill=c, anchor=a)
def ikon(d, n, cx, cy, r, c, w):
    """Ikon di piksel. cx, cy pusat; r setengah ukuran."""
    L = lambda p, **k: d.line([(cx+a*r, cy+b*r) for a, b in p], fill=c, width=w, joint='curve', **k); P = lambda p: d.polygon([(cx+a*r, cy+b*r) for a, b in p], fill=c)
    A = lambda x0, y0, x1, y1, a, b: d.arc((cx+x0*r, cy+y0*r, cx+x1*r, cy+y1*r), a, b, fill=c, width=w)
    if n == 'kiri': P([(-1,0),(0,-.8),(0,-.32),(.95,-.32),(.95,.32),(0,.32),(0,.8)])
    elif n == 'kanan': P([(1,0),(0,-.8),(0,-.32),(-.95,-.32),(-.95,.32),(0,.32),(0,.8)])
    elif n in ('jauh', 'dekat'):
        A(-.35,-.72,1.05,.72,-90,90); L([(.35,-.70),(.1,-.70)]); L([(.35,.70),(.1,.70)]); A(-.22,-.70,.42,.70,90,270)
        for k in (-.5,-.17,.17,.5): L([(-1.0,k+(0 if n == 'jauh' else .26)),(-.36,k)])
    elif n == 'mesin': L([(-.7,-.35),(-.35,-.35),(-.35,-.6),(.35,-.6),(.35,-.35),(.62,-.1),(.95,-.1),(.95,.5),(.62,.5),(.4,.62),(-.45,.62),(-.7,.35),(-.7,-.35)]); L([(-1,-.3),(-1,.4)]); L([(-1,.05),(-.7,.05)]); L([(0,-.6),(0,-.85)]); L([(-.3,-.85),(.3,-.85)])
    elif n == 'suhu':
        L([(0,-.95),(0,.15)]); d.ellipse((cx-.24*r, cy+.05*r, cx+.24*r, cy+.53*r), fill=c)
        for k in (-.75,-.45,-.15): L([(0,k),(.35,k)])
        for y in (.55,.85): L([(-.95,y),(-.7,y-.12),(-.4,y+.08),(-.1,y-.0),(.25,y+.1),(.6,y-.1),(.95,y)])
    elif n == 'aki': L([(-.95,-.45),(.95,-.45),(.95,.65),(-.95,.65),(-.95,-.45)]); P([(-.7,-.45),(-.7,-.72),(-.3,-.72),(-.3,-.45)]); P([(.7,-.45),(.7,-.72),(.3,-.72),(.3,-.45)]); L([(-.7,.1),(-.25,.1)]); L([(.25,.1),(.7,.1)]); L([(.475,-.12),(.475,.32)])
    elif n == 'kunci': d.ellipse((cx-1*r, cy-.45*r, cx-.1*r, cy+.45*r), outline=c, width=w); L([(-.1,0),(1,0),(1,.42)]); L([(.62,0),(.62,.34)])
    elif n == 'daya': A(-.72,-.62,.72,.82,-55,235); L([(0,-.95),(0,-.1)])
    elif n == 'gembok': d.rounded_rectangle((cx-.62*r, cy-.1*r, cx+.62*r, cy+.85*r), radius=int(.12*r), fill=c); A(-.40,-.90,.40,.50,180,360)
    elif n == 'klakson': P([(-.95,-.22),(-.45,-.22),(.45,-.75),(.45,.75),(-.45,.22),(-.95,.22)]); A(.25,-.45,.85,.45,-65,65); A(.25,-.8,1.15,.8,-60,60)
    elif n == 'starter': A(-.9,-.9,.9,.9,-70,250); P([(.12,-.62),(-.38,.08),(-.03,.08),(-.14,.62),(.38,-.10),(.03,-.10)]); P([(.05,-1.12),(.55,-.86),(.12,-.58)])
    elif n == 'bensin': L([(-.6,.8),(-.6,-.8),(.2,-.8),(.2,.8)]); L([(-.85,.8),(.42,.8)]); L([(-.4,-.5),(0,-.5),(0,-.12),(-.4,-.12),(-.4,-.5)]); L([(.2,.0),(.55,.0),(.55,.55),(.85,.55),(.85,-.35),(.5,-.72)])
def meter():
    rng = np.random.default_rng(3); a = np.zeros((H, W, 3), np.float32)+np.array([27, 29, 33], np.float32)
    g = rng.normal(0, 1, (H, 1))*2.2+rng.normal(0, 1, (H, W//40+1)).repeat(40, 1)[:, :W]*1.2; a += g[..., None]      # guratan sikat mendatar
    yy = np.linspace(0, 1, H)[:, None, None]; a *= 1.25-.45*yy; im = Image.fromarray(a.clip(0, 255).astype('uint8')); d = ImageDraw.Draw(im)
    for k in range(-60, 62, 4): d.line([(0, Y(k)), (W, Y(k))], fill=(20, 21, 25), width=3); d.line([(0, Y(k)+3), (W, Y(k)+3)], fill=(46, 49, 55), width=2)
    em = Image.new('RGB', (W, H), 0); e = ImageDraw.Draw(em)                                                      # lapisan yang menyala
    # bingkai & LCD negatif 118 x 50 mm, pusat y=+4
    L0, L1, T0, T1 = -59, 59, 29, -21
    d.rounded_rectangle((X(L0-4), Y(T0+4), X(L1+4), Y(T1-4)), radius=5*S, fill=(9, 10, 12), outline=(58, 61, 68), width=5); d.rounded_rectangle((X(L0), Y(T0), X(L1), Y(T1)), radius=2*S, fill=(5, 10, 24))
    e.rounded_rectangle((X(L0), Y(T0), X(L1), Y(T1)), radius=2*S, fill=(4, 11, 30))
    ON, OFF, RD = (214, 232, 255), (10, 22, 50), (150, 178, 220)
    for q in (d, e):
        # bensin
        ikon(q, 'bensin', X(-54.5), Y(23.5), 2.7*S, ON, 5); teks(q, -48.5, 24, 'F', 3.6, ON); teks(q, -48.5, -9, 'E', 3.6, ON)
        for i in range(6):
            y = -7+i*4.9; q.polygon([(X(-57+i*.45), Y(y)), (X(-51.6+i*.28), Y(y)), (X(-51.6+i*.28), Y(y+3.9)), (X(-57+i*.45), Y(y+3.9))], fill=ON if i < 5 else OFF)
        # kecepatan: tiga angka besar (angka seratus padam)
        for x, ch in ((-40, ' '), (-23, ' '), (-3, '0')): tujuh(q, x, 25.5, 15.5, 29, 3.3, ch, ON, OFF)
        teks(q, 21.5, 1.5, 'km/h', 4.0, ON); teks(q, 40, 25.3, 'OIL CHANGE', 3.0, OFF)
        deret(q, 25.5, 20.5, 5.2, 9.4, 1.15, 1.5, '10:08', ON, OFF); teks(q, 53.8, 13, 'V', 3.2, OFF)
        for i, (t, c) in enumerate((('TOTAL', ON), ('TRIP A', OFF), ('B', OFF), ('AVG', OFF))): teks(q, (-44, -29, -18.5, -11)[i], -7.4, t, 2.7, c, 'lm')
        deret(q, -44, -10.2, 4.3, 7.6, .95, 1.25, '00160.0', ON, OFF); teks(q, -3.5, -16.6, 'km', 2.8, ON, 'lm'); deret(q, 27, -1.2, 3.7, 6.6, .85, 1.1, '12.8', RD, OFF); teks(q, 43.5, -6.2, 'V', 3.0, RD)
        # batang konsumsi 0-80 km/L
        for i in range(20): q.rectangle((X(8+i*2.4), Y(-11.5), X(9.8+i*2.4), Y(-14.6)), fill=ON if i < 12 else OFF)
        for i, t in enumerate(('0', '20', '40', '60', '80')): teks(q, 9+i*11.4, -18, t, 2.5, RD)
        teks(q, 57.8, -9.4, 'km/L', 2.4, RD, 'rm')
    # deret lampu indikator di atas LCD
    IK = [('abs', -56.0, (255, 150, 20), 1), ('kiri', -42.0, (40, 220, 90), 0), ('kunci', -28.0, (255, 150, 20), 0), ('jauh', -14.0, (60, 130, 255), 0), ('mesin', 0, (255, 150, 20), 1), ('suhu', 14.0, (255, 50, 40), 0), ('iss', 28.0, (50, 225, 95), 1), ('aki', 42.0, (255, 50, 40), 0), ('kanan', 56.0, (40, 220, 90), 0)]
    for n, x, c, nyala in IK:
        y = 41; r = 3.4*S; red = tuple(int(v*.17+16) for v in c); d.rounded_rectangle((X(x-5.4), Y(y+4.8), X(x+5.4), Y(y-4.8)), radius=14, fill=(12, 13, 15))
        for q, cc in ((d, c if nyala else red), (e, c if nyala else (0, 0, 0))):
            if n == 'abs': q.ellipse((X(x)-r*.78, Y(y)-r*.78, X(x)+r*.78, Y(y)+r*.78), outline=cc, width=5); q.arc((X(x)-r*1.12, Y(y)-r*1.12, X(x)+r*1.12, Y(y)+r*1.12), 140, 220, fill=cc, width=5); q.arc((X(x)-r*1.12, Y(y)-r*1.12, X(x)+r*1.12, Y(y)+r*1.12), -40, 40, fill=cc, width=5); teks(q, x, y, 'ABS', 2.2, cc)
            elif n == 'iss': q.arc((X(x)-r, Y(y)-r, X(x)+r, Y(y)+r), 20, 330, fill=cc, width=6); teks(q, x, y, 'A', 4.0, cc)
            else: ikon(q, n, X(x), Y(y), r, cc, 6)
    d.ellipse((X(65)-2.0*S, Y(41)-2.0*S, X(65)+2.0*S, Y(41)+2.0*S), fill=(70, 10, 10), outline=(80, 84, 90), width=4)
    teks(d, -44, -31.5, 'SELECT', 3.0, (196, 200, 206)); teks(d, 44, -31.5, 'SET', 3.0, (196, 200, 206))
    im.save(OUT/'meter.png'); gl = em.filter(ImageFilter.GaussianBlur(9)); Image.fromarray((np.asarray(em).astype(np.float32)+np.asarray(gl)*.30).clip(0, 255).astype('uint8')).save(OUT/'meter_nyala.png')
def kunci():
    """Muka rumah kunci 66 x 66 mm."""
    N = 1056; k = N/66; im = Image.new('RGB', (N, N), (17, 18, 21)); d = ImageDraw.Draw(im); c = (226, 229, 233); P = lambda x, y: (N/2+x*k, N/2-y*k)
    n = np.random.default_rng(1).normal(0, 1.6, (N, N, 1)); im = Image.fromarray((np.asarray(im)+n).clip(0, 255).astype('uint8')); d = ImageDraw.Draw(im); f = lambda s: F('arialbd.ttf', int(s*k))
    ikon(d, 'daya', *P(21.6, 22.4), 2.7*k, c, 9); d.text(P(-25.6, 3), 'I', font=f(5.2), fill=c, anchor='mm'); d.text(P(-19.5, -23.5), 'SEAT', font=f(4.0), fill=c, anchor='mm')
    x, y = P(0, -28.8); d.ellipse((x-1.7*k, y-1.7*k, x+1.7*k, y+1.7*k), outline=c, width=9); d.text(P(19.6, -26.6), 'PUSH', font=f(3.4), fill=c, anchor='mm'); ikon(d, 'gembok', *P(23.6, -20.4), 2.3*k, c, 8)
    for a in range(-140, 62, 4): q = math.radians(a); d.line([P(math.cos(q)*25.0, math.sin(q)*25.0), P(math.cos(q)*(26.2 if a % 20 else 27.2), math.sin(q)*(26.2 if a % 20 else 27.2))], fill=(120, 124, 130), width=4)
    im.save(OUT/'kunci.png')
def atlas():
    """Atlas ikon putih transparan 8 x 4 sel."""
    C = 256; im = Image.new('RGBA', (8*C, 4*C), (235, 238, 242, 0)); d = ImageDraw.Draw(im); p = (235, 238, 242, 255); K = {}
    def sel(i, n): K[n] = [(i % 8)*C/(8*C), 1-((i//8)+1)*C/(4*C), ((i % 8)+1)*C/(8*C), 1-(i//8)*C/(4*C)]; return (i % 8)*C+C/2, (i//8)*C+C/2
    i = 0
    for n in ('kiri','kanan','jauh','dekat','klakson','starter','daya','gembok','bensin'): ikon(d, n, *sel(i, n), 92, p, 17); i += 1
    for n, t, s in (('a','A',170),('off','OFF',112),('seat','SEAT',88),('abs','ABS',112),('usb','USB',104),('max','MAX 1kg',52),('lower','LOWER',62)): d.text(sel(i, n), t, font=F('arialbd.ttf', s), fill=p, anchor='mm'); i += 1
    x, y = sel(i, 'a_ring'); d.arc((x-92, y-92, x+92, y+92), 20, 330, fill=p, width=17); d.text((x, y), 'A', font=F('arialbd.ttf', 110), fill=p, anchor='mm'); i += 1
    im.save(OUT/'ikon.png'); (OUT/'ikon.json').write_text(json.dumps(K))
def lencana():
    """Tulisan VARIO 160 miring, abu gelap, 1024 x 160."""
    im = Image.new('RGBA', (1024, 160), (40, 42, 47, 0)); d = ImageDraw.Draw(im); c = (40, 42, 47, 255); d.text((60, 80), 'VARIO', font=F('ariblk.ttf', 138), fill=c, anchor='lm'); x = 60+d.textlength('VARIO', font=F('ariblk.ttf', 138))+26
    d.text((x, 84), '160', font=F('ariblk.ttf', 104), fill=(150, 126, 92, 255), anchor='lm'); im.transform(im.size, Image.AFFINE, (1, .30, -24, 0, 1, 0), Image.BICUBIC).save(OUT/'lencana.png')
if __name__ == '__main__': meter(); kunci(); atlas(); lencana(); print('tekstur kokpit jadi')
