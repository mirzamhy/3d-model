"""Tekstur kabin Pajero Sport, digambar menurut foto kabin. Jalankan: python buat_tekstur.py (memakai render mobil sendiri renders/tex_cocok_*.png untuk gambar di layar)."""
import math, os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
O = 'textures/'; PT = (240, 243, 246); MR = (236, 44, 30); F = lambda n, s: ImageFont.truetype(f'C:/Windows/Fonts/{n}.ttf', max(4, int(s)))
class Kan:
    """Kanvas satuan mm, pusat di tengah, y ke atas; digambar 2x lalu diperkecil."""
    def __init__(s, w, h, k, bg): s.k = k*2; s.W, s.H = int(w*k*2), int(h*k*2); s.im = Image.new('RGBA' if len(bg) == 4 else 'RGB', (s.W, s.H), bg); s.d = ImageDraw.Draw(s.im)
    def P(s, a, b): return (s.W/2+a*s.k, s.H/2-b*s.k)
    def kot(s, a0, b0, a1, b1, c=None, r=0, garis=None, t=0): s.d.rounded_rectangle([*s.P(a0, b1), *s.P(a1, b0)], r*s.k, fill=c, outline=garis, width=max(1, int(t*s.k)))
    def tx(s, a, b, q, h, c=PT, f='segoeuib', an='mm'): s.d.text(s.P(a, b), q, fill=c, font=F(f, h*s.k*1.36), anchor=an)
    def gar(s, P, c, t): s.d.line([s.P(*p) for p in P], fill=c, width=max(1, int(t*s.k)), joint='curve')
    def pol(s, P, c, garis=None, t=0): s.d.polygon([s.P(*p) for p in P], fill=c, outline=garis, width=max(1, int(t*s.k)))
    def ling(s, a, b, r, c=None, garis=None, t=0): s.d.ellipse([*s.P(a-r, b+r), *s.P(a+r, b-r)], fill=c, outline=garis, width=max(1, int(t*s.k)))
    def busur(s, a, b, r, t0, t1, c, t): s.d.arc([*s.P(a-r, b+r), *s.P(a+r, b-r)], -t1, -t0, fill=c, width=max(1, int(t*s.k)))
    def tempel(s, im, a, b, w): h = im.height/im.width*w; q = im.resize((int(w*s.k), int(h*s.k)), Image.LANCZOS); p = s.P(a-w/2, b+h/2); s.im.paste(q, (int(p[0]), int(p[1])), q); s.d = ImageDraw.Draw(s.im)
    def simpan(s, n): im = s.im.resize((s.W//2, s.H//2), Image.LANCZOS); im.save(O+n+'.png'); print(n, im.size)
def mobil(n):
    im = Image.open(f'renders/tex_cocok_{n}.png').convert('RGBA'); return im.crop(im.getchannel('A').point(lambda v: 255*(v > 20)).getbbox())
def derau(w, h, sx, sy, sd): g = np.random.default_rng(sd).normal(size=(h//sy+2, w//sx+2)); im = Image.fromarray(((g-g.min())/np.ptp(g)*255).astype('uint8')).resize((w, h), Image.BICUBIC); return np.asarray(im, float)/255
def mobilkecil(K, a, b, w, c, t=.5): h = w*.42; K.gar([(a-w/2, b-h*.2), (a-w/2, b+h*.1), (a-w*.36, b+h*.18), (a-w*.2, b+h*.6), (a+w*.12, b+h*.6), (a+w*.3, b+h*.18), (a+w/2, b+h*.08), (a+w/2, b-h*.2), (a-w/2, b-h*.2)], c, t); [K.ling(a+q*w, b-h*.22, w*.085, None, c, t) for q in (-.28, .28)]
def layar():
    """Muka layar 200 x 246 mm: danau malam, mobil, radio, tiga kartu, baris ikon."""
    K = Kan(200, 246, 5, (200, 226, 238)); W, H = K.W, K.H; y = np.linspace(0, 1, H)[:, None]; g = np.zeros((H, W, 3))
    for c, S in enumerate(([20, 34, 120, 176, 150, 176, 60, 40], [42, 72, 178, 218, 200, 220, 130, 104], [84, 122, 214, 238, 226, 238, 176, 160])): g[..., c] = np.interp(y, [0, .15, .24, .42, .62, .78, .94, 1], S)
    r1 = derau(W, H, 90, 5, 3); r2 = derau(W, H, 40, 3, 5); m = np.clip((y-.17)/.05, 0, 1)*np.clip((.85-y)/.2, .15, 1); g += ((r1-.5)*90+(r2-.5)*60)[..., None]*m[..., None]*[1, .9, .7]
    K.im = Image.fromarray(np.clip(g, 0, 255).astype('uint8')); K.d = ImageDraw.Draw(K.im); rn = np.random.default_rng(1)
    bk = [(-100, 88)]+[(a, 100+9*math.sin(a*.045+1)+4*math.sin(a*.13)+(9 if a > 40 else 0)*math.exp(-((a-62)/22)**2)) for a in range(-100, 101, 4)]+[(100, 88)]; K.pol(bk, (22, 42, 78)); a = -100
    while a < 100: w = rn.uniform(3, 8); h = rn.uniform(3, 14); K.kot(a, 86, a+w, 88+h, (10, 20, 40)); [K.kot(a+rn.uniform(0, w-.8), 88+rn.uniform(0, h), a+rn.uniform(0, w-.8)+.9, 89+rn.uniform(0, h), (190, 180, 120)) for _ in range(3) if 0]; a += w
    for _ in range(170): a, b = rn.uniform(-99, 98), rn.uniform(87, 97); K.kot(a, b, a+.7, b+.7, (206, 188, 128) if rn.random() < .6 else (120, 160, 200))
    K.kot(-100, 84, 100, 87, (8, 18, 36))
    c = ImageEnhance.Brightness(mobil('P2')).enhance(1.12); p = c.transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(5)); p = ImageEnhance.Brightness(p).enhance(.45); p.putalpha(p.getchannel('A').point(lambda v: int(v*.72))); h = c.height/c.width*132; K.tempel(p, 3, 27-h*.86, 132); K.tempel(c, 3, 27, 132)
    K.tx(-92, 101, '14:42', 13.5, PT, 'segoeuib', 'lm'); K.tx(-92, 89.5, 'Monday, September 28', 4.3, PT, 'segoeui', 'lm'); K.kot(-16, 116, 15, 117, (120, 140, 165), .4); K.tx(91, 114.5, '14:42', 5, PT, 'segoeui', 'rm'); K.kot(43, 112.6, 49, 116.6, None, .6, PT, .6); K.gar([(59, 111.8), (62, 116.2), (60.5, 117.6), (60.5, 111), (62, 112.6), (59, 117)], PT, .5); [K.busur(72, 111.8, q, 45, 135, PT, .7) for q in (2, 3.8, 5.6)]
    K.kot(-94, -49, 91, -27, (226, 239, 245), 2.5); K.kot(-88.5, -46, -73, -30, (14, 16, 20), 1.2); K.ling(-80.7, -38, 5.6, None, (110, 116, 126), .4); K.tx(-80.7, -38, '♪', 6, PT, 'seguisym'); K.tx(-68.5, -34.5, '88.00 FM', 4.5, (18, 24, 30), 'segoeuib', 'lm'); K.tx(-68.5, -41, 'FM Radio', 3, (40, 48, 56), 'segoeuib', 'lm'); D = (16, 20, 26)
    K.pol([(43.5, -34), (43.5, -42), (37.5, -38)], D); K.kot(36, -42, 37.4, -34, D); K.kot(53.5, -42, 56, -34, D, .3); K.kot(58, -42, 60.5, -34, D, .3); K.pol([(71.5, -34), (71.5, -42), (77.5, -38)], D); K.kot(77.6, -42, 79, -34, D)
    for i, (n, x) in enumerate((('M-Assist', -66), ('M-Connect', -2), ('M-Lifestyle', 62))):
        K.kot(x-29, -103, x+29, -54, (250, 252, 253), 2); q = Image.new('RGB', (int(58*K.k), int(32*K.k))); gg = np.zeros((q.height, q.width, 3)); Y, X = np.mgrid[0:q.height, 0:q.width]; u = X/q.width; v = Y/q.height
        t = {0: np.exp(-((v-.55-.12*np.sin(u*7))/(.03+.35*abs(u-.5)))**2), 1: ((np.floor(u*6+v*3)+np.floor(v*5-u*2)) % 2)*.35+.15*v, 2: np.clip((v-.55+.25*np.sin(u*3.2+.5))*3, 0, 1)*.8+.1*np.sin(u*14+v*9)}[i]
        for c_, (a, b) in enumerate(((222, 40), (238, 156), (244, 190))): gg[..., c_] = a+(b-a)*np.clip(t, 0, 1)
        q = Image.fromarray(gg.astype('uint8')); mk = Image.new('L', q.size, 0); ImageDraw.Draw(mk).rounded_rectangle([0, 0, q.width, q.height*1.2], 2*K.k, fill=255); pp = K.P(x-29, -54); K.im.paste(q, (int(pp[0]), int(pp[1])), mk); K.d = ImageDraw.Draw(K.im)
        K.ling(x, -87, 5.6, (250, 252, 253)); K.tx(x, -97, n, 5, (20, 24, 30), 'segoeuib')
        if i == 0: K.ling(x, -87, 3.4, D); K.pol([(x-1.6, -86), (x+1.8, -85.2), (x+.4, -88.8), (x-.2, -87.2)], PT)
        elif i == 1: K.kot(x-3.2, -89.4, x+3.2, -84.6, None, .4, D, .7); K.busur(x-3, -89.4, 2.6, 0, 90, D, .7)
        else: K.pol([(x-2.2, -83.6), (x+2.2, -83.6), (x+2.2, -90), (x, -88.2), (x-2.2, -90)], D); K.tx(x, -86, '★', 2.2, PT, 'seguisym')
    I = (28, 54, 72); K.pol([(-88, -118), (-88, -111.5), (-84.5, -108.5), (-81, -111.5), (-81, -118)], None, I, .9); K.pol([(-52+4.6*math.cos(math.radians(q)), -113.5+4.6*math.sin(math.radians(q))) for q in range(30, 390, 60)], None, I, .9); K.ling(-52, -113.5, 1.7, None, I, .9)
    [K.ling(-19+a*2.1, -113.5+b*2.1, 1.7, None, I, .9) for a in (-1, 1) for b in (-1, 1)]
    for x, q in ((14, '+'), (47, '–'), (80, '×')): K.pol([(x-5, -112), (x-3, -112), (x, -109.4), (x, -117.6), (x-3, -115), (x-5, -115)], None, I, .8); K.tx(x+4.4, -113.2, q, 6, I, 'segoeuib')
    K.simpan('layar')
def meter():
    """Panel instrumen digital 350 x 150 mm: jalan, mobil dari belakang, 0 km/h, suhu kiri, bensin kanan."""
    K = Kan(350, 150, 4, (5, 6, 9)); W, H = K.W, K.H; Y, X = np.mgrid[0:H, 0:W]; a = (X-W/2)/K.k; b = (H/2-Y)/K.k; g = np.zeros((H, W, 3))+[5, 6, 9]; dal = np.clip((92-abs(a+2))/8, 0, 1); hz = np.exp(-((b-28)/3.6)**2)*np.clip(1-abs(a+4)/88, 0, 1)**.7; g += (hz*dal)[..., None]*[90, 120, 230]; g += (np.clip((28-b)/70, 0, 1)*np.clip(1-abs(a)/105, 0, 1)*dal*(b < 28))[..., None]*[14, 22, 60]; g += (np.exp(-((b-44)/16)**2)*np.exp(-((a+2)/50)**2)*.35)[..., None]*[20, 40, 90]
    K.im = Image.fromarray(np.clip(g, 0, 255).astype('uint8')); K.d = ImageDraw.Draw(K.im); B_ = (112, 152, 236)
    for q0, q1, t in (((-12, 27), (-65, -30), 1.7), ((-16, 27), (-82, -30), .6), ((12, 27), (65, -30), 1.7), ((16, 27), (82, -30), .6)): K.gar([q0, q1], (176, 200, 250) if t > 1 else B_, t)
    c = ImageEnhance.Brightness(mobil('P5')).enhance(.62); v = np.asarray(c, float).copy(); v[..., :3] = v[..., :3]*[.62, .74, 1.12]; K.tempel(Image.fromarray(np.clip(v, 0, 255).astype('uint8'), 'RGBA'), 0, -7, 50)
    K.tx(46, 46.5, '0', 15, PT); K.tx(72, 43, 'km/h', 6, PT); K.tx(79, 54, '26°C', 5, PT); K.tx(82, 36.4, '0', 3.8, PT); K.tx(83, 32.4, 'MPH', 3.2, PT)
    ik = [-29, -19.6, -10.2, -.8, 8.6, 18]; y = 45; mobilkecil(K, ik[0], y, 6.4, PT, .6); K.pol([(ik[1]-2.4, y-2.8), (ik[1], y+2.8), (ik[1]+2.4, y-2.8), (ik[1], y-1.2)], None, PT, .6); K.tx(ik[2], y, '♫', 5.6, PT, 'seguisym'); K.ling(ik[3], y, 2.8, (150, 190, 250)); K.gar([(ik[3]-3.2, y-4.6), (ik[3]+3.2, y-4.6)], (120, 170, 250), .8); K.pol([(ik[4], y+3), (ik[4]-3.2, y-2.7), (ik[4]+3.2, y-2.7)], None, PT, .6); K.tx(ik[4], y-.8, '!', 3.2); K.ling(ik[5], y, 2.8, None, PT, .6); K.ling(ik[5], y, .9, PT)
    K.tx(-36, -25.6, '×1000r/min', 2.8, PT, 'segoeui'); K.kot(-43, -40, -31, -36.6, PT); q = lambda i: -43+i*14.3
    for i in range(7): c = PT if i < 4 else (226, 40, 40); K.tx(q(i), -31.4, str(i), 4.8, c); K.gar([(q(i), -35.6), (q(i), -40)], c, .8)
    K.gar([(-43, -40.6), (q(6), -40.6)], (120, 130, 150), .5)
    for sx in (1, -1):
        L = [(sx*92, 42), (sx*106, 41), (sx*129, 14), (sx*137, -10), (sx*138, -36)]; K.gar(L, B_, .9); q = lambda t: (sx*(119+13*t-2*t*t), 24-42*t)
        for i in range(12): t = i/12; a_, b_ = q(t); on = sx > 0 or i > 9; K.kot(min(a_-4*sx, a_+2.5*sx), b_-2.8, max(a_-4*sx, a_+2.5*sx), b_, (104, 176, 236) if on else (22, 30, 44))
        a_, b_ = q(0); K.gar([(a_-9*sx, b_+1), (a_, b_+1)], PT if sx > 0 else (230, 40, 40), .9); K.tx(a_-12*sx, b_+1, '1' if sx > 0 else 'H', 5, PT if sx > 0 else (230, 40, 40)); K.gar([(sx*121, -10), (sx*130, -10)], (104, 176, 236), .9)
    K.kot(110, -13.6, 114.6, -7.4, PT, .5); K.kot(111, -9.6, 113.6, -8, (5, 6, 9)); K.gar([(114.6, -9), (116.4, -10), (116.4, -13)], PT, .7); K.pol([(107, -10.4), (109, -9), (109, -11.8)], PT); K.gar([(-113, -7), (-113, -12.5)], PT, 1.1); K.ling(-113, -13, 1.4, PT); K.gar([(-117, -15.4), (-109, -15.4)], PT, .6)
    K.simpan('meter')
def ac():
    """Panel AC 190 x 50 mm."""
    K = Kan(190, 50, 8, (9, 9, 11)); I = Image.new('L', (1, 1))
    def seg(a, b, s, h):
        T = {'0': 'abcdef', '1': 'bc', '2': 'abged', '9': 'abcdfg'}; w = h*.52
        for ch in s:
            if ch == '.': K.ling(a-.75, b-h/2+.3, .75, MR); a += .9; continue
            for z, L in dict(a=[(0, h/2), (w, h/2)], b=[(w, h/2), (w, 0)], c=[(w, 0), (w, -h/2)], d=[(0, -h/2), (w, -h/2)], e=[(0, -h/2), (0, 0)], f=[(0, 0), (0, h/2)], g=[(0, 0), (w, 0)]).items():
                if z in T[ch]: K.gar([(a+x+(b+y-b)*.12, b+y) for x, y in L], MR, 1.15)
            a += w+1.9
    seg(-48, 5, '19.0', 8.6); seg(36, 5, '22.0', 8.6); K.ling(-25, 6.6, 2.6, (250, 110, 30)); K.gar([(-30, 3), (-26, 4.4), (-22, 3), (-18, 3)], MR, .8); K.gar([(-30, 1.4), (-18, 1.4)], MR, .6)
    K.ling(-3, 8, 1.6, MR); K.gar([(-4, 6), (-7, 1), (-3, 1), (-1.4, -1.6)], MR, 1.5); K.gar([(-12, 6), (-8, 4), (-9.4, 5.6)], MR, .8); [K.kot(2+i*3.4, 1, 4.2+i*3.4, 2.6+i*1.5, MR) for i in range(4)]; K.gar([(18, 1), (22, 1), (22, 9)], MR, .5)
    for x in (4, 8): K.busur(x, 7, 1.8, 0, 300, MR, .7)
    for x, q in ((-84, 'REAR'), (-61, 'MODE'), (21, 'SYNC'), (87, 'OFF')): K.tx(x, -15.5, q, 3.4, MR)
    def kaca(x, blk): K.pol([(x-3.6, -17), (x-2.8, -13.6), (x+2.8, -13.6), (x+3.6, -17)], None, MR, .6); [K.gar([(x+i*1.6, -18.6), (x+i*1.6+.4, -14.6)], MR, .5) for i in (-1, 0, 1)]
    kaca(-39, 0); kaca(42, 1)
    for x in (-18, 1.5): K.ling(x, -15.4, .8, MR); [K.busur(x+1.5*math.cos(t), -15.4+1.5*math.sin(t), 1.4, math.degrees(t)-30, math.degrees(t)+130, MR, .8) for t in np.arange(4)*math.pi/2]
    mobilkecil(K, 65, -15.6, 8, MR, .6); K.busur(65, -15.2, 1.5, 30, 320, MR, .5)
    for i in range(9): x = -84.5+i*21.1; K.kot(x-9.6, -21.4, x+9.6, -19.6, (196, 198, 202), .3)
    K.simpan('ac')
def knopac():
    for n, q in (('ac_kiri', 'A/C'), ('ac_kanan', 'AUTO')):
        K = Kan(24, 24, 14, (10, 10, 12)); K.busur(0, 0, 9, 100, 215, (44, 96, 220), 1.6); K.busur(0, 0, 9, -35, 80, MR, 1.6); K.tx(0, -1.6, q, 4.2, MR); K.kot(-3, 2.6, 3, 4, (255, 60, 40), .3); K.simpan(n)
def pita_tombol():
    """Deret tombol 186 x 25 mm: kosong, hazard, pintu bagasi, PASSENGER AIRBAG."""
    K = Kan(186, 25, 8, (20, 20, 22)); g = (44, 45, 48)
    for x in (-35, 0, 35): K.gar([(x, -12.5), (x, 12.5)], (4, 4, 5), .9)
    K.pol([(-17.5, 6.4), (-24, -4.6), (-11, -4.6)], None, MR, 1.3); K.pol([(-17.5, 2.9), (-21, -2.7), (-14, -2.7)], None, MR, 1); mobilkecil(K, 17, -1.6, 11, MR, .9); K.gar([(12, 1.4), (10, 5), (13, 4.4)], MR, .8); K.kot(35.6, -12.5, 93, 12.5, (30, 30, 32)); a = (120, 122, 126)
    K.tx(66, 6.4, 'PASSENGER  AIRBAG', 3.7, a, 'arial'); K.ling(43, 0-1.6, 2.2, (60, 61, 64)); K.tx(53, -1.8, 'ON', 3, g, 'arial'); K.ling(61, -1.8, 3.4, None, g, .7); K.gar([(58.6, .6), (63.4, -4.2)], g, .7); K.tx(74, -1.8, 'OFF', 3, g, 'arial'); K.ling(82, -1.8, 3.2, None, g, .7); K.gar([(79, 1), (85, -4.6)], g, .7); K.simpan('pita_tombol')
KO = (0, 0, 0, 0)
def gigi():
    K = Kan(22, 92, 10, KO); M_ = MR+(255,)
    for y, q in ((32, 'P'), (12, 'R'), (-9, 'N'), (-31, 'D')): K.tx(2 if q != 'D' else 4, y, q, 6.4, M_)
    K.kot(-3, 7, 7, 17, None, 1.6, M_, .9); K.tx(-5, -26, '+', 5, M_); K.tx(-5, -36, '–', 5, M_); K.ling(-5, -31, .8, M_); K.simpan('gigi')
def dial():
    K = Kan(60, 60, 12, KO); M_ = MR+(255,)
    for t, q in ((143, '2H'), (118, '4H'), (88, '4HLc'), (55, '4LLc')):
        a = math.radians(t); I = Image.new('RGBA', (int(16*K.k), int(9*K.k)), KO); ImageDraw.Draw(I).text((I.width/2, I.height/2), q, fill=M_, font=F('arialbd', 5*K.k), anchor='mm'); I = I.rotate((t-90)*.9, expand=True, resample=Image.BICUBIC); p = K.P(21*math.cos(a), 21*math.sin(a)); K.im.alpha_composite(I, (int(p[0]-I.width/2), int(p[1]-I.height/2)))
    K.d = ImageDraw.Draw(K.im); K.tx(9, 9.6, 'PUSH', 2.9, M_, 'arialbd'); K.busur(9, 14, 8.6, 235, 300, M_, .7); K.pol([(14.6, 7.6), (12.4, 5.4), (15.6, 5.2)], M_); K.pol([(-27, 13.6), (-22.6, 12.4), (-25.6, 9.6)], M_); K.simpan('dial')
def epb():
    """Tombol rem parkir + AUTO HOLD 32 x 54, dan dua tombol mode 66 x 24 digabung 100 x 60."""
    K = Kan(100, 60, 10, KO); M_ = MR+(255,); K.kot(26, 17, 36, 19.6, (255, 150, 30, 255), .4); K.ling(31, 9, 4, None, M_, .8); K.tx(31, 9, 'P', 4.6, M_); [K.busur(31, 9, 5.6, a, a+70, M_, .8) for a in (-35, 145)]
    K.ling(31, -13, 2.4, None, M_, .8); [K.busur(31, -13, 4, a, a+70, M_, .7) for a in (-35, 145)]; K.tx(31, -19.6, 'AUTO HOLD', 3.4, M_, 'arialbd')
    mobilkecil(K, -29, 14, 11, M_, .8); K.gar([(-40, 12), (-22, 18)], M_, .7); K.busur(-39, 17, 2.4, 20, 320, M_, .8); mobilkecil(K, 0, 14, 11, M_, .8); K.gar([(-7, 10.6), (-3, 10.6), (0, 9), (4, 10.6), (8, 10.6)], M_, .8); K.simpan('epb')
def setir_ikon():
    """Kiri 66 x 44 dan kanan 66 x 44 (tumpuk tegak 66 x 88)."""
    K = Kan(66, 88, 14, KO); W_ = (226, 229, 232, 255); y = 22; _t = K.tx; K.tx = lambda x, y, s, u, *a: _t(x, y, s, u*.70, *a); K.tx(-24, y+12.6, '+', 6, W_); K.tx(-24, y-7, '–', 6, W_); K.pol([(-26.4, y+4.2), (-24.6, y+4.2), (-22, y+6.6), (-22, y-1), (-24.6, y+1.4), (-26.4, y+1.4)], None, W_, .6); K.tx(1, y+4, 'ENTER', 4.6, W_, 'arialbd')
    for p in ([(-1.6, y+14), (1.6, y+14), (0, y+16.4)], [(-1.6, y-6), (1.6, y-6), (0, y-8.4)], [(-15, y+5.6), (-15, y+2.4), (-17.4, y+4)], [(17, y+5.6), (17, y+2.4), (19.4, y+4)]): K.pol([(a+0, b) for a, b in p], W_)
    for x, q in ((-23, '|◀◀'), (-7, '▶▶|'), (8, '♪'), (23, '↩')): K.tx(x, y-16.6, q, 4 if len(q) > 1 else 5.6, W_, 'seguisym')
    y = -22; K.tx(-6, y+14, 'RES+', 4.2, W_, 'arialbd'); K.tx(-4, y+4.6, 'CANCEL', 4.4, W_, 'arialbd'); K.tx(-3, y-4.6, 'SET-', 4.2, W_, 'arialbd'); mobilkecil(K, 14, y+8, 7, W_, .6); [K.gar([(11, y+4-i*1.7), (17, y+4-i*1.7)], W_, .6) for i in range(3)]; mobilkecil(K, 27, y+7, 6, W_, .6); K.gar([(24.6, y+3.4), (23.6, y)], W_, .6); K.gar([(29, y+3.4), (30, y)], W_, .6)
    K.kot(-26, y-17.6, -20, y-13.4, None, .6, W_, .6); K.tx(-9, y-15, '⦿', 4.6, W_, 'seguisym'); K.gar([(6, y-17.4), (8, y-13.6)], W_, 1.4); K.busur(24, y-18.6, 4, 40, 140, W_, 1.4); K.simpan('setir_ikon')
def lain():
    K = Kan(60, 24, 10, KO); M_ = MR+(255,)
    for x in (-15, 15): mobilkecil(K, x, 3, 10, M_, .8); K.gar([(x-6, 7), (x-3, 9.4), (x, 7.6)], M_, .8)
    K.tx(-15, -5, 'OFF', 5, M_, 'arialbd'); K.simpan('lutut')
    K = Kan(60, 30, 10, (240, 240, 238)); K.kot(-30, 5, 30, 15, (244, 178, 24)); K.tx(3, 10, 'AIRBAG', 6, (30, 28, 24), 'arialbd'); K.pol([(-22, 13.4), (-26, 6.6), (-18, 6.6)], (30, 28, 24)); K.tx(-22, 9, '!', 4, (244, 178, 24)); K.ling(-20, -5, 8, None, (206, 30, 36), 1.6); K.gar([(-25.6, .6), (-14.4, -10.6)], (206, 30, 36), 1.6); D = (40, 40, 42)
    K.ling(-20, -1.4, 1.6, D); K.gar([(-20, -3), (-22, -7), (-17, -7), (-15.6, -10)], D, 1.2); [K.kot(x-7.6, -13, x+7.6, 3, None, .6, D, .5) for x in (0, 17)]; K.ling(-1, -1, 1.7, D); K.gar([(-1, -3), (-2, -8), (4, -8)], D, 1.4); K.ling(17, -.8, 1.7, D); [K.gar([(12, -5-i*2), (22, -5-i*2)], D, .6) for i in range(4)]; K.simpan('airbag')
    W_ = (222, 225, 228, 255); K = Kan(44, 20, 12, KO); K.tx(-2, -2, '▹', 5, W_, 'seguisym'); mobilkecil(K, -8, 3, 0.1, W_, .1); [K.pol([(x-4, 1), (x-3, 5), (x+3, 5), (x+4, 1)], None, W_, .6) for x in (-10, 6)]; [K.gar([(x+i, -.6), (x+i, 6)], W_, .4) for x in (-10, 6) for i in (-1.6, 0, 1.6)]; K.tx(6, -4.4, 'REAR', 3.8, W_, 'arialbd'); K.ling(16, 0, .8, W_); K.simpan('tuas')
    K = Kan(26, 34, 12, KO); K.tx(0, -11, 'HDMI', 5, W_, 'arialbd'); K.simpan('hdmi')
    K = Kan(44, 74, 10, KO); [K.kot(x-3.4, y-2.4, x+3.4, y+2.4, None, .6, W_, .6) for x, y in ((-10, 12), (10, 12), (-10, -10), (10, -10))]; K.ling(-12, 30, 2, None, W_, .7); K.gar([(-10, 30), (-4, 30)], W_, .7); K.gar([(4, 28), (10, 32)], W_, .8); K.ling(10, 30, 3, None, W_, .5); K.simpan('jendela')
    K = Kan(40, 36, 8, (18, 18, 20)); [K.ling(x, -2, 6.6, None, PT, 1) for x in (-9,)]; K.gar([(-13.6, 2.6), (-4.4, -6.6)], PT, 1); K.gar([(6, 6), (6, -4), (12, -8)], PT, 1.4); K.ling(8, 9, 2, PT); K.simpan('label_jok')
def pori():
    """Kulit berlubang halus untuk lingkar setir (warna + normal)."""
    n = 256; k = 16; Y, X = np.mgrid[0:n, 0:n]; h = np.zeros((n, n))
    for oy, ox in ((0, 0), (.5, .5)): dx = ((X/k+ox) % 1-.5)*k; dy = ((Y/k+oy) % 1-.5)*k; h = np.maximum(h, np.exp(-((dx**2+dy**2)/7.)**2))
    c = 40-26*h; Image.fromarray(np.dstack([c, c+1, c+3]).clip(0, 255).astype('uint8')).save(O+'pori.png'); gy, gx = np.gradient(-h*3); N = np.dstack([-gx, gy, np.ones_like(h)]); N /= np.linalg.norm(N, axis=2)[..., None]; Image.fromarray(((N*.5+.5)*255).astype('uint8')).save(O+'pori_n.png')
if __name__ == '__main__': layar(); meter(); ac(); knopac(); pita_tombol(); gigi(); dial(); epb(); setir_ikon(); lain(); pori()
