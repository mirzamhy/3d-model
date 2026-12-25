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
# ---------- muka speedometer: 156 x 68 mm, 20 px/mm. (0,0) = tengah LCD, tengah gambar di v = +13 mm (lihat parts/meter.py)
S = 20; LM, TM, VM = 156, 68, 13; W, H = LM*S, TM*S; X = lambda x: W/2+x*S; Y = lambda y: H/2-(y-VM)*S
def tujuh(d, x, y, w, h, t, ch, on, off, mir=.10):
    """Angka tujuh ruas miring; x,y pojok kiri-atas dalam mm."""
    peta = {'0':'abcdef','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgedc','7':'abc','8':'abcdefg','9':'abcdfg','-':'g',' ':''}[ch]; g = t*.16; h2 = h/2
    j = max(.10, t*.075); m = t/2                                       # sambungan rapat: celah tipis serong antar ruas, seperti LCD asli
    R = dict(a=[(j,0),(w-j,0),(w-t-j,t),(t+j,t)], d=[(t+j,h-t),(w-t-j,h-t),(w-j,h),(j,h)], g=[(m+j,h2),(t+j*.6,h2-m),(w-t-j*.6,h2-m),(w-m-j,h2),(w-t-j*.6,h2+m),(t+j*.6,h2+m)],
        f=[(0,j),(t,t+j),(t,h2-m-j*.9),(m,h2-j*.9),(0,h2-m*.5-j)], b=[(w,j),(w-t,t+j),(w-t,h2-m-j*.9),(w-m,h2-j*.9),(w,h2-m*.5-j)], e=[(0,h-j),(t,h-t-j),(t,h2+m+j*.9),(m,h2+j*.9),(0,h2+m*.5+j)], c=[(w,h-j),(w-t,h-t-j),(w-t,h2+m+j*.9),(w-m,h2+j*.9),(w,h2+m*.5+j)])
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
def meter(nama='meter', uji=True):
    """Muka meter K2S-N11 (ABS). Letak tiap unsur dibaca dari foto pabrik AHM: fx, fy = piksel foto -> mm dari tengah LCD.
    uji=True: semua ruas dan lampu menyala seperti saat kunci baru diputar; False: motor diam siap jalan."""
    rng = np.random.default_rng(3); fx = lambda x: (x-601.5)/5.423; fy = lambda y: (410.5-y)/5.357
    a = np.zeros((H, W, 3), np.float32)+np.array([58, 61, 68], np.float32)                                        # aluminium sikat abu, guratan mendatar halus
    g = rng.normal(0, 1, (H//3+1, 1)).repeat(3, 0)[:H]*7+rng.normal(0, 1, (H//2+1, W//260+2)).repeat(2, 0)[:H].repeat(260, 1)[:, :W]*5; a += g[..., None]
    a *= (1.18-.42*np.linspace(0, 1, H))[:, None, None]; im = Image.fromarray(a.clip(0, 255).astype('uint8')); d = ImageDraw.Draw(im)
    em = Image.new('RGB', (W, H), 0); e = ImageDraw.Draw(em)
    # jendela lampu: hitam, dibatasi garis putih yang menekuk naik di kedua ujung
    P = [(-80, 41), (-66, 30), (-50, 18.5), (50, 18.5), (66, 30), (80, 41)]; d.polygon([(X(x), Y(y)) for x, y in P]+[(W, 0), (0, 0)], fill=(9, 10, 13))
    d.line([(X(x), Y(y)) for x, y in P[1:5]], fill=(196, 200, 210), width=int(1.15*S), joint='curve')
    for sx in (-1, 1): d.line([(X(sx*66), Y(30)), (X(sx*70), Y(32.8))], fill=(120, 124, 132), width=int(1.15*S))
    # LCD negatif 106,4 x 25,2 mm
    kotak = (X(-53.2), Y(12.6), X(53.2), Y(-12.6)); d.rectangle((kotak[0]-7, kotak[1]-7, kotak[2]+7, kotak[3]+7), fill=(24, 25, 30)); d.rectangle(kotak, fill=(25, 23, 58)); e.rectangle(kotak, fill=(9, 7, 26))
    ON, RED = (226, 225, 214), (33, 30, 72); u = (lambda ya: ON if uji or ya else RED); BI = 'arialbi.ttf'
    for q in (d, e):
        px = lambda *p: [(X(fx(x)), Y(fy(y))) for x, y in p]
        teks(q, fx(327), fy(357), 'F', 2.7, ON, f=BI); teks(q, fx(326), fy(433), 'E', 2.7, ON, f=BI); ikon(q, 'bensin', X(fx(331)), Y(fy(461)), 1.75*S, ON, 8)
        q.line(px((341, 355), (341, 431)), fill=ON, width=9)
        for i in range(6):                                                      # enam balok bensin mengecil ke bawah
            t, b = 355+i*13.3, 355+i*13.3+10.0; r = lambda y: 384-(y-355)*.36; q.polygon(px((346, t), (r(t), t), (r(b), b), (346, b)), fill=u(i > 0))
        for x, c, off in ((303, '1' if uji else ' ', None), (389, '8' if uji else ' ', RED), (489, '8' if uji else '0', RED)): tujuh(q, fx(x), fy(355), 14.6, 20.3, 2.75, c, ON, off, .19)
        teks(q, fx(633), fy(363), 'km/h', 4.7, ON, f=BI)
        q.rectangle(px((672, 367), (768, 380)), outline=u(0), width=6); teks(q, fx(720), fy(373.6), 'OIL CHANGE', 2.05, u(0), f=BI)
        cx, cy = X(fx(778)), Y(fy(357)); r = 1.35*S; q.ellipse((cx-r, cy-r, cx+r, cy+r), outline=ON, width=5); q.line([(cx, cy-r*.6), (cx, cy), (cx+r*.55, cy)], fill=ON, width=4)
        if uji: tujuh(q, fx(774), fy(351), 3.55, 5.3, .78, '1', ON, None, .19); deret(q, fx(797), fy(351), 3.55, 5.3, .78, .75, '8:88', ON, RED)
        else: deret(q, fx(782), fy(351), 3.55, 5.3, .78, .62, '10:08', ON, RED)
        teks(q, fx(689), fy(389), 'TOTAL', 2.15, ON, 'lm', BI); teks(q, fx(733), fy(389), 'TRIP', 2.15, u(0), 'lm', BI); teks(q, fx(812), fy(389), 'AVG', 2.15, u(0), 'lm', BI)
        for x, c in ((779, 'A'), (798, 'B')): q.rectangle(px((x-8, 382), (x+8, 396)), fill=u(0)); teks(q, fx(x), fy(389.2), c, 2.2, (25, 23, 58), f=BI)
        x = fx(657)
        for i, c in enumerate('888888' if uji else '  160'): tujuh(q, x, fy(400), 4.05, 5.9, .92, c, ON, RED, .19); x += 5.35
        if uji: q.ellipse((X(x-5.75)-8, Y(fy(430))-8, X(x-5.75)+8, Y(fy(430))+8), fill=ON); teks(q, fx(848), fy(405), 'V', 2.7, ON, f=BI); ikon(q, 'aki', X(fx(872)), Y(fy(405)), 1.75*S, ON, 7); teks(q, fx(853), fy(425), 'km/L', 2.3, ON, f=BI)
        else: teks(q, fx(853), fy(424), 'km', 2.7, ON, f=BI)
        # skala konsumsi 0 - 80 km/L
        q.polygon(px((594, 419), (641, 419), (637, 434), (589, 434)), fill=ON); teks(q, fx(614), fy(426.6), 'km/L', 2.3, (25, 23, 58), f=BI)
        q.line(px((581, 456), (589, 434.5), (884, 434.5), (877, 453)), fill=ON, width=8, joint='curve')
        for i in range(48): x = 588+i*6.02; w = 4.0 if i > 7 else 4.9; q.polygon(px((x+3.4, 438.5), (x+3.4+w, 438.5), (x+w, 453), (x, 453)), fill=u(0))
        for i, x in enumerate((579, 643, 716, 792, 867)): teks(q, fx(x), fy(468), str(i*20), 2.35, ON, f='arialbd.ttf')
        for x in (612, 680, 754, 830): q.ellipse((X(fx(x))-5, Y(fy(459))-5, X(fx(x))+5, Y(fy(459))+5), fill=ON)
    # sembilan lampu + titik pengaman; panah hanya garis tepi, tidak berkotak
    O, HJ, BR, MR = (255, 138, 28), (62, 232, 112), (40, 130, 255), (255, 44, 40)
    for n, x, y, c, ya in (('abs', -55, 28, O, 1), ('kiri', -40, 31, HJ, 0), ('kunci', -29.7, 30.7, O, 0), ('jauh', -17.7, 30.8, BR, 0), ('mesin', -5.8, 30.8, O, 0), ('suhu', 5.2, 30.8, MR, 0), ('iss', 16, 30.9, HJ, 1), ('aki', 28, 31.4, MR, 0), ('kanan', 40, 31, HJ, 0)):
        r = 2.75*S; cx, cy = X(x), Y(y)
        for q, cc in ((d, c if uji or ya else tuple(int(v*.10+16) for v in c)), (e, c if uji or ya else (0, 0, 0))):
            if n == 'abs':
                r = 2.45*S; q.ellipse((cx-r, cy-r, cx+r, cy+r), outline=cc, width=9); teks(q, x, y, 'ABS', 2.05, cc)
                for a0 in (142, -38): q.arc((cx-r*1.38, cy-r*1.38, cx+r*1.38, cy+r*1.38), a0, a0+76, fill=cc, width=9)
            elif n == 'iss': r = 2.7*S; q.arc((cx-r, cy-r, cx+r, cy+r), 60, 335, fill=cc, width=10); q.arc((cx-r, cy-r, cx+r, cy+r), 5, 40, fill=cc, width=10); teks(q, x, y, 'A', 3.5, cc)
            elif n in ('kiri', 'kanan'):
                m = -1 if n == 'kiri' else 1; p = [(cx+m*a*r, cy+b*r) for a, b in ((1, 0), (.05, -.92), (.05, -.38), (-.85, -.38), (-.85, .38), (.05, .38), (.05, .92), (1, 0), (.05, -.92))]; q.line(p, fill=cc, width=11, joint='curve')
            elif n == 'kunci':
                q.ellipse((cx+.35*r, cy+.02*r, cx+1.05*r, cy+.72*r), outline=cc, width=9); q.line([(cx+.35*r, cy+.40*r), (cx-1.15*r, cy+.40*r), (cx-1.15*r, cy+.72*r)], fill=cc, width=11); q.line([(cx-.75*r, cy+.40*r), (cx-.75*r, cy+.66*r)], fill=cc, width=9)
                for k in (.55, .95, 1.35): q.arc((cx+.7*r-k*r, cy+.05*r-k*r*.75, cx+.7*r+k*r*.55, cy+.05*r+k*r*.75), 205, 292, fill=cc, width=9)
            else: ikon(q, n, cx, cy, r*(.92 if n == 'suhu' else 1), cc, 9)
    for q, cc in ((d, (225, 40, 40) if uji else (46, 14, 16)), (e, (255, 46, 40) if uji else (0, 0, 0))): q.ellipse((X(54)-2.6*S, Y(28.4)-2.6*S, X(54)+2.6*S, Y(28.4)+2.6*S), fill=cc)
    im.save(OUT/f'{nama}.png'); gl = em.filter(ImageFilter.GaussianBlur(14)); t = np.asarray(em).astype(np.float32); k = (t.max(2, keepdims=True) < 70)
    Image.fromarray((t+np.asarray(gl)*np.where(k, .16, .1)).clip(0, 255).astype('uint8')).save(OUT/f'{nama}_nyala.png')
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
    # ikon garis untuk rumah saklar K2S
    for n, a in (('kiri_garis', -1), ('kanan_garis', 1)):
        x, y = sel(i, n); i += 1; P = [(x+a*q*92, y+w*92) for q, w in ((1,0),(.12,-.80),(.12,-.36),(-.9,-.36),(-.9,.36),(.12,.36),(.12,.80))]; d.line(P+P[:2], fill=p, width=15, joint='curve')
    for n in ('jauh_garis', 'dekat_garis'):
        x, y = sel(i, n); i += 1; d.line([(x+4, y-62), (x+4, y+62)], fill=p, width=14); d.arc((x-62, y-62, x+96, y+62), -92, 92, fill=p, width=14); d.line([(x+4, y-55), (x+18, y-55)], fill=p, width=14); d.line([(x+4, y+55), (x+18, y+55)], fill=p, width=14)
        if n == 'dekat_garis': d.polygon([(x-96, y-34), (x-18, y-60), (x-18, y+40), (x-96, y+66)], fill=p); continue
        for k in range(5): w = -52+k*26; d.line([(x-96, w+y), (x-18, w+y)], fill=p, width=13)
    for n in ('a_mati', 'starter_ring'):
        x, y = sel(i, n); i += 1; d.arc((x-88, y-88, x+88, y+88), 70, 390, fill=p, width=15); d.polygon([(x+52, y+92), (x+102, y+52), (x+38, y+34)], fill=p)
        if n == 'a_mati': d.text((x, y), 'A', font=F('arialbd.ttf', 118), fill=p, anchor='mm')
        else: d.line([(x+14, y-56), (x-22, y-26), (x+18, y-6), (x-20, y+20), (x+12, y+50)], fill=p, width=15, joint='curve')
    im.save(OUT/'ikon.png'); (OUT/'ikon.json').write_text(json.dumps(K))
def klakson():
    """Terompet klakson gelap 512 px: corong kiri, pipa melingkar, garis tepi seperti cetakan asli."""
    im = Image.new('RGBA', (512, 512), (14, 14, 16, 0)); d = ImageDraw.Draw(im); c = (14, 14, 16, 255)
    d.polygon([(70, 110), (100, 110), (150, 190), (230, 222), (470, 222), (470, 262), (230, 262), (150, 300), (100, 380), (70, 380)], fill=c); d.rounded_rectangle((240, 236, 430, 384), radius=72, outline=c, width=34); im.save(OUT/'ikon_klakson.png')
def grip(W=1664, H=1920):
    """Normal grip: titik intan 2 mm di pangkal sampai alur pertama, butir halus di bidang lain. u = keliling 104 mm, v = panjang 120 mm."""
    import sys; sys.path.insert(0, str(OUT.parent/'parts')); from pola_grip import PANJANG, KELILING, AWAL_TITIK, alur
    u = (np.arange(W)+.5)/W; t = (1-(np.arange(H)+.5)/H)*PANJANG; U, T = np.meshgrid(u, t); x = U*KELILING; k = 4*np.pi/(np.sqrt(3)*2.166)      # benjol segi enam jarak 2,17 mm (48 keliling), seperti foto pabrik
    z = sum(np.cos(k*(x*np.cos(q)+T*np.sin(q))) for q in (np.pi/2, np.pi/6*7, np.pi/6*11)); z = np.clip((z+1.5)/4.5, 0, 1)**.7*.34; a = alur(0, U*2*np.pi); m = np.clip((T-AWAL_TITIK-1)/.5, 0, 1)*np.clip((a-2.0-T)/.5, 0, 1)
    g = np.random.default_rng(5).normal(0, 1, (H//3+1, W//3+1)); g = np.asarray(Image.fromarray(g.astype('float32')).resize((W, H), Image.BICUBIC)); b = np.clip((T-11)/.5, 0, 1)*np.clip((108-T)/.5, 0, 1); z = z*m+g*.012*(1-m)*b
    dx = (np.roll(z, -1, 1)-np.roll(z, 1, 1))/(2*KELILING/W); dy = -(np.roll(z, -1, 0)-np.roll(z, 1, 0))/(2*PANJANG/H); n = np.dstack([-dx, -dy, np.ones_like(z)]); n /= np.linalg.norm(n, axis=2)[..., None]
    Image.fromarray(((n*.5+.5)*255).round().astype('uint8')).save(OUT/'grip_n.png')
def lencana():
    """Tulisan VARIO 160 miring, abu gelap, 1024 x 160."""
    im = Image.new('RGBA', (1024, 160), (40, 42, 47, 0)); d = ImageDraw.Draw(im); c = (40, 42, 47, 255); d.text((60, 80), 'VARIO', font=F('ariblk.ttf', 138), fill=c, anchor='lm'); x = 60+d.textlength('VARIO', font=F('ariblk.ttf', 138))+26
    d.text((x, 84), '160', font=F('ariblk.ttf', 104), fill=(150, 126, 92, 255), anchor='lm'); im.transform(im.size, Image.AFFINE, (1, .30, -24, 0, 1, 0), Image.BICUBIC).save(OUT/'lencana.png')
if __name__ == '__main__': meter(); meter('meter_jalan', False); kunci(); atlas(); klakson(); grip(); lencana(); print('tekstur kokpit jadi')
