"""Tekstur khusus NMAX: layar, ikon saklar, muka kunci pintar, tulisan tombol, lencana. Jalankan: python buat_tekstur.py"""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFont
F = lambda n, s: ImageFont.truetype(f'C:/Windows/Fonts/{n}.ttf', int(s)); O = 'textures/'
def layar():
    k = 10; W, H = 2140, 1150; im = Image.new('RGB', (W, H), (5, 6, 7)); d = ImageDraw.Draw(im); P = lambda a, b: (W/2+a*k, H/2-b*k)
    def kot(a0, b0, a1, b1, c): d.rectangle([*P(a0, b1), *P(a1, b0)], fill=c)
    def tx(a, b, s, h, c, f='segoeui', an='mm'): d.text(P(a, b), s, fill=c, font=F(f, h*k), anchor=an)
    # LCD atas: angka tujuh ruas, bensin, odometer
    kot(-46, 22, 46, 50, (16, 18, 19)); A = (196, 205, 200); x0, x1, y0, y1, t = -17, -5, 25, 48, 2.6
    for q in ([(x0,y1),(x1,y1),(x1-t,y1-t),(x0+t,y1-t)], [(x0,y0),(x1,y0),(x1-t,y0+t),(x0+t,y0+t)], [(x0,y1-.8),(x0+t,y1-t-.5),(x0+t,37.6),(x0,36.9)], [(x0,y0+.8),(x0+t,y0+t+.5),(x0+t,35.4),(x0,36.1)], [(x1,y1-.8),(x1-t,y1-t-.5),(x1-t,37.6),(x1,36.9)], [(x1,y0+.8),(x1-t,y0+t+.5),(x1-t,35.4),(x1,36.1)]): d.polygon([P(*p) for p in q], fill=A)
    tx(1.5, 26.5, 'km/h', 3.4, A); kot(9, 38, 43, 47, A)
    for i in range(6): kot(13+i*4.6, 39.2, 16.9+i*4.6, 45.8, (28, 32, 32))
    tx(11, 42.5, 'E', 4, (20,22,22), 'segoeuib'); tx(41.6, 42.5, 'F', 3.6, (20,22,22), 'segoeuib'); tx(13, 29, 'ODO', 4.4, A, 'consola'); tx(33, 29, '0', 6.5, A, 'consolab'); tx(39.5, 28, 'km', 3, A)
    # TFT: baris status, peta, nama jalan
    kot(-46, -33, 46, 17, (8, 9, 11)); C = (238, 240, 242); tx(-44, 13.2, '2:46', 6, C, 'segoeui', 'lm')
    for i in range(4): kot(4+i*1.4, 11, 5+i*1.4, 12.4+i*1.1, C)
    d.rectangle([*P(12, 16), *P(15, 10.8)], outline=C, width=5); kot(12.6, 11.4, 14.4, 14.4, C); d.rounded_rectangle([*P(18, 16), *P(24, 10.8)], 8, fill=C); tx(21, 13.3, 'App', 3, (10,10,12), 'segoeuib'); d.arc([*P(28, 16), *P(33, 11)], 60, 220, fill=C, width=9); d.rounded_rectangle([*P(36, 16), *P(42, 11.6)], 10, fill=C)
    m = Image.new('RGB', (920, 390), (222, 224, 206)); g = ImageDraw.Draw(m); r = np.random.default_rng(12); hz = lambda x, y: (460+(x-460)*(1.0+y/390*.9), y)
    for _ in range(9): x, y = r.uniform(0, 920), r.uniform(20, 370); w, h = r.uniform(30, 90), r.uniform(14, 40); g.polygon([hz(x, y), hz(x+w, y-8), hz(x+w*.9, y+h), hz(x-6, y+h*.9)], fill=(112, 178, 92))
    for i in range(-14, 30): g.line([hz(i*48, 0), hz(i*48+120, 390)], fill=(255, 255, 252), width=6)
    y = 6
    while y < 390: g.line([(0, y), (920, y-46)], fill=(255, 255, 252), width=int(4+y/90)); y += 22+y*.10
    for L in ([(0, 80), (260, 120), (470, 60), (920, 100)], [(380, 390), (470, 200), (440, 60), (520, 0)], [(470, 200), (700, 170), (920, 330)], [(0, 300), (210, 200), (260, 120)]): g.line(L, fill=(196, 142, 28), width=17, joint='curve'); g.line(L, fill=(250, 196, 62), width=11, joint='curve')
    im.paste(m, tuple(int(v) for v in P(-46, 9))); x, y = P(-1, -21)
    d.polygon([(x, y-44), (x+32, y+34), (x, y+16), (x-32, y+34)], fill=(20, 70, 170), outline=(255, 255, 255)); d.polygon([(x, y-34), (x, y+10), (x-24, y+26)], fill=(70, 150, 245)); kot(28, -6, 46, 9, (240, 240, 236)); tx(41, 6, '32°C', 3.6, (30,30,32)); d.ellipse([*P(31, 7.5), *P(35, 3.5)], fill=(240, 170, 40)); tx(37, 0, 'Current', 2.9, (30,30,32)); tx(37, -3.4, 'Location', 2.9, (30,30,32))
    for s, b in (('+', -8), ('–', -15)): d.rounded_rectangle([*P(-45, b+3), *P(-39, b-3)], 8, fill=(240, 240, 238)); tx(-42, b+.3, s, 5.5, (30,30,32), 'segoeuib')
    kot(-46, -33, 46, -29.9, (8, 9, 11)); tx(0, -31.6, 'Road', 3.4, C)
    # lampu isyarat kiri dan kanan
    R = (52, 55, 60)
    for s in (-1, 1): d.polygon([P(s*78, 36), P(s*69, 43), P(s*69, 39), P(s*60, 39), P(s*60, 33), P(s*69, 33), P(s*69, 29)], fill=(30, 38, 34))
    d.pieslice([*P(-74, 14), *P(-62, 4)], 90, 270, fill=R)
    for i in range(4): d.line([P(-66.5, 13-i*2.6), P(-59, 13-i*2.6)], fill=R, width=9)
    tx(-68, -5, 'TCS', 8, R, 'segoeuib'); d.ellipse([*P(-88, -5), *P(-80, -13)], fill=(120, 14, 14)); d.ellipse([*P(-73, -17), *P(-67, -23)], outline=R, width=10); d.line([P(-67, -20), P(-58, -20)], fill=R, width=10); d.line([P(-60, -20), P(-60, -23)], fill=R, width=10)
    d.rounded_rectangle([*P(60, 16), *P(74, 7)], 16, outline=R, width=10); kot(64, 16, 70, 18, R); d.arc([*P(61, 3), *P(73, -5)], 0, 180, fill=R, width=10); d.line([P(67, 4), P(67, -3)], fill=R, width=10)
    J = (255, 122, 26); d.ellipse([*P(62.5, -8), *P(71.5, -17)], outline=J, width=9); d.arc([*P(59.5, -5), *P(74.5, -20)], 130, 230, fill=J, width=9); d.arc([*P(59.5, -5), *P(74.5, -20)], -50, 50, fill=J, width=9); tx(67, -12.4, 'ABS', 3.9, J, 'segoeuib'); d.ellipse([*P(62.5, -24), *P(71.5, -33)], outline=R, width=9); tx(67, -28.4, 'A', 6.5, R, 'segoeuib')
    im.save(O+'layar.png')
def ikon():
    n = 512; im = Image.new('RGBA', (n*4, n*4), (255, 255, 255, 0)); d = ImageDraw.Draw(im); w = (240, 242, 245, 255)
    def sel(i): return (i % 4)*n+n/2, (i//4)*n+n/2
    def L(i, P, t=34): x, y = sel(i); d.line([(x+a, y+b) for a, b in P], fill=w, width=t, joint='curve')
    def G(i, P): x, y = sel(i); d.polygon([(x+a, y+b) for a, b in P], fill=w)
    def T(i, s, h, dy=0, f='segoeuib'): x, y = sel(i); d.text((x, y+dy), s, fill=w, font=F(f, h), anchor='mm')
    def A(i, r, a, b, t=34, dy=0): x, y = sel(i); d.arc([x-r, y-r+dy, x+r, y+r+dy], a, b, fill=w, width=t)
    for i, m in ((0, 0), (1, 60)):
        x, y = sel(i); d.pieslice([x-60, y-150, x+240, y+150], -90, 90, fill=w)
        for j in range(4): L(i, [(40, -120+j*80), (-200, -120+j*80+m)], 30)
    G(2, [(-230, 0), (-110, -110), (-110, -45), (-30, -45), (-30, 45), (-110, 45), (-110, 110)]); G(2, [(230, 0), (110, -110), (110, -45), (30, -45), (30, 45), (110, 45), (110, 110)])
    G(3, [(-200, -40), (-120, -40), (120, -140), (120, 140), (-120, 40), (-200, 40)]); A(3, 190, -28, 28)
    A(4, 130, -230, 50, 28, -60); T(4, 'A', 190, -62); T(4, 'OFF', 150, 150); A(5, 190, -230, 50, 36); T(5, 'A', 270)
    L(6, [(0, -190), (210, 170), (-210, 170), (0, -190), (60, -90)], 34); L(6, [(0, -70), (100, 105), (-100, 105), (0, -70), (30, -20)], 28); T(7, 'OFF', 250)
    A(8, 190, -40, 260, 36); G(8, [(40, -130), (-80, 20), (-5, 20), (-40, 140), (85, -20), (5, -20)]); G(9, [(0, -150), (170, 110), (-170, 110)]); L(10, [(-160, 10), (-40, 130), (180, -130)], 56); G(11, [(0, 150), (170, -110), (-170, -110)])
    L(12, [(-190, 10), (0, -170), (190, 10)], 40); L(12, [(-120, 0), (-120, 160), (120, 160), (120, 0)], 40); T(13, 'SHIFT', 190); T(14, 'MENU', 170); T(15, 'YECVT', 170)
    im.resize((1024, 1024), Image.LANCZOS).save(O+'ikon.png')
def kecil():
    for s, f in (('FUEL', 'fuel'), ('SEAT', 'seat')): im = Image.new('RGBA', (768, 256), (255, 255, 255, 0)); ImageDraw.Draw(im).text((384, 128), s, fill=(236, 238, 240, 255), font=F('segoeuib', 210), anchor='mm'); im.resize((384, 128), Image.LANCZOS).save(O+f+'.png')
    n = 1024; im = Image.new('RGBA', (n, n), (176, 180, 186, 0)); d = ImageDraw.Draw(im); d.ellipse([4, 4, n-4, n-4], fill=(178, 182, 188, 255))
    for s, a in (('IGNITION ON', 90), ('OPEN', 168), ('OFF', 22), ('LOCK', -28)):
        f = F('segoeuib', 66); L = [f.getlength(c)+6 for c in s]; t = math.radians(a)+sum(L)/2/430
        for c, l in zip(s, L):
            t -= l/2/430; q = Image.new('RGBA', (120, 120), (20, 22, 26, 0)); ImageDraw.Draw(q).text((60, 60), c, fill=(20, 22, 26, 255), font=f, anchor='mm'); q = q.rotate(math.degrees(t)-90, Image.BICUBIC); im.alpha_composite(q, (int(n/2+math.cos(t)*430-60), int(n/2-math.sin(t)*430-60))); t -= l/2/430
    im.resize((512, 512), Image.LANCZOS).save(O+'kunci.png')
def lencana():
    for nama, s, c, ind in (('nmax', 'NMAX', (214, 172, 92, 255), .30), ('techmax', 'TURBO', (226, 229, 233, 255), .30), ('yamaha', 'YAMAHA', (232, 234, 238, 255), 0), ('yecvt', 'YECVT', (232, 234, 238, 255), .2), ('bluecore', 'BLUE CORE', (150, 190, 232, 255), 0)):
        f = F('ariblk', 300); w = int(f.getlength(s)); im = Image.new('RGBA', (w+260, 420), c[:3]+(0,)); ImageDraw.Draw(im).text((130, 210), s, fill=c, font=f, anchor='lm'); im = im.transform(im.size, Image.AFFINE, (1, ind, -ind*210, 0, 1, 0), Image.BICUBIC); im = im.crop(im.getbbox()); im.resize((1024, max(1, int(1024*im.size[1]/im.size[0]))), Image.LANCZOS).save(O+nama+'.png'); print(nama, im.size)
if __name__ == '__main__': layar(); ikon(); kecil(); lencana()
