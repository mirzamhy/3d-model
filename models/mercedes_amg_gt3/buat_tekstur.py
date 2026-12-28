"""Tekstur prosedural: karbon, sarang lebah, emblem, tulisan, nomor. Corak cat dibakar terpisah oleh parts/corak.py saat membangun."""
import os, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'textures/'); F = lambda n, s: ImageFont.truetype(f'C:/Windows/Fonts/{n}.ttf', int(s))
KU, HT = (226, 236, 32), (14, 15, 17)                                       # kuning limau, hitam
def simpan(a, n): (a if isinstance(a, Image.Image) else Image.fromarray(np.uint8(np.clip(a, 0, 255)))).save(O+n+'.png', optimize=True); print(n)
def normal(h, k): gy, gx = (np.roll(h, -1, 0)-np.roll(h, 1, 0))/2*k, (np.roll(h, -1, 1)-np.roll(h, 1, 1))/2*k; N = np.dstack([-gx, gy, np.ones_like(h)]); return (N/np.linalg.norm(N, axis=2)[..., None]*.5+.5)*255
def karbon(n=512, m=8):
    """Anyaman kepar 2x2."""
    y, x = np.mgrid[0:n, 0:n]; w = n/m; i, j = (x//w).astype(int), (y//w).astype(int); u, v = (x % w)/w, (y % w)/w; atas = ((i-j) % 4) < 2; prof = np.where(atas, np.sin(np.pi*u), np.sin(np.pi*v))**.5; pos = np.where(atas, ((j-i) % 4 % 2+v)/2, ((i-j) % 4 % 2+u)/2); h = prof*.7+.3*np.sin(np.pi*pos); serat = np.where(atas, np.sin(x*2*np.pi/w*7), np.sin(y*2*np.pi/w*7))*.035
    d = np.where(atas, 31, 17)+prof*9+serat*60; simpan(np.dstack([d, d*1.01, d*1.05]), 'karbon_d'); simpan(normal(h+serat, w*.16), 'karbon_n')
def sarang(n=512):
    """Sarang lebah tembus: RGBA, dinding sel terang tipis."""
    k = 4; W, H = n*k, int(n*k*math.sqrt(3)/2*8/7); W = 1536*2; a = W/6/3; H = int(round(a*math.sqrt(3)*4)); im = Image.new('L', (W, H), 255); d = ImageDraw.Draw(im); t = a*.20
    for c in range(-1, 14):
        for r in range(-1, 6): cx = c*1.5*a; cy = (r+(c % 2)*.5)*a*math.sqrt(3); d.polygon([(cx+(a-t)*math.cos(q*math.pi/3), cy+(a-t)*math.sin(q*math.pi/3)) for q in range(6)], fill=0)
    A = np.asarray(im.resize((512, int(round(512*H/W))), 3), float); g = np.asarray(im.filter(ImageFilter.GaussianBlur(9)).resize((512, A.shape[0]), 3), float); simpan(np.dstack([20+g*.18]*3+[A]), 'sarang'); print('rasio sarang', A.shape)
def bintang(d, c, R, w, f): 
    for k in range(3):
        t = math.radians(-90+120*k); u = (math.cos(t), math.sin(t)); n = (-u[1], u[0]); d.polygon([(c+u[0]*R, c+u[1]*R), (c+n[0]*w-u[0]*w*.58, c+n[1]*w-u[1]*w*.58), (c-n[0]*w-u[0]*w*.58, c-n[1]*w-u[1]*w*.58)], fill=f)
def emblem(n=512):
    """Lencana hidung: cincin krom, gelang hitam, bintang tiga."""
    im = Image.new('RGBA', (n*2, n*2), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = n; R = n*.985; L = lambda r, f: d.ellipse([c-r, c-r, c+r, c+r], fill=f); L(R, (208, 211, 215, 255)); L(R*.94, (16, 18, 22, 255)); L(R*.68, (208, 211, 215, 255)); L(R*.62, (24, 27, 33, 255)); bintang(d, c, R*.64, R*.085, (225, 228, 232, 255))
    for k in range(48): t = math.tau*k/48; r = R*.81; d.ellipse([c+r*math.cos(t)-9, c+r*math.sin(t)-9, c+r*math.cos(t)+9, c+r*math.sin(t)+9], fill=(170, 174, 180, 255)) if k % 4 else None
    simpan(im.resize((n, n), 3), 'emblem')
def miring(d, x, y, w, h, c, k=.32): d.polygon([(x+h*k, y), (x+w+h*k, y), (x+w, y+h), (x, y+h)], fill=c)
def tulis(s, h, c, garis=0, font='ariblk', miringk=.30, rapat=0):
    """Tulisan miring dengan lebar pas."""
    f = F(font, h*1.38); b = f.getbbox(s); im = Image.new('RGBA', (b[2]-b[0]+20, b[3]-b[1]+20), (0, 0, 0, 0)); ImageDraw.Draw(im).text((10-b[0], 10-b[1]), s, font=f, fill=c); W = im.width+int(im.height*miringk); return im.transform((W, im.height), Image.AFFINE, (1, miringk, -im.height*miringk, 0, 1, 0), 3).crop((0, 8, W, im.height-8))
def nama(n, c):
    """Garis miring + 'AMG GT3'."""
    h = 150; t = tulis('AMG GT3', h, c); g = t.height; im = Image.new('RGBA', (t.width+230, g+20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, w in enumerate((40, 26, 14)): miring(d, 14+i*60, 10, w, g, KU+(255,), .30)
    im.alpha_composite(t, (190, 10)); simpan(im, n); print(n, round(im.width/im.height, 3))
def nomor(n, s, c, latar):
    im = Image.new('RGBA', (512, 512), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([4, 4, 508, 508], 46, fill=latar); t = tulis(s, 250, c, font='ariblk', miringk=.12); k = min(410/t.width, 300/t.height); t = t.resize((int(t.width*k), int(t.height*k)), 3); im.alpha_composite(t, ((512-t.width)//2, (512-t.height)//2-28)); d.rectangle([60, 428, 452, 450], fill=KU+(255,)); simpan(im, n)
def spanduk():
    im = Image.new('RGBA', (2048, 256), (10, 11, 13, 255)); d = ImageDraw.Draw(im); t = tulis('AMG GT3', 120, (240, 242, 245, 255)); x = 1024-t.width//2+70; im.alpha_composite(t, (x, 128-t.height//2))
    for i, w in enumerate((44, 28, 14)): miring(d, x-180+i*58, 128-t.height//2, w, t.height, KU+(255,), .30)
    simpan(im, 'spanduk')
def ban(n=1024):
    """Dinding ban dilihat dari samping: alur halus dan tulisan melingkar."""
    k = 2; N = n*k; im = Image.new('RGB', (N, N), (22, 22, 23)); d = ImageDraw.Draw(im); c = N/2; R = c
    for r in np.linspace(.70, .985, 9): d.ellipse([c-R*r, c-R*r, c+R*r, c+R*r], outline=(28, 28, 29), width=3)
    f = F('ariblk', N*.052)
    for s, a0, w in (('RACING SLICK', -90, (226, 226, 60)), ('RACING SLICK', 90, (226, 226, 60)), ('AMG GT3', 0, (225, 226, 228)), ('AMG GT3', 180, (225, 226, 228))):
        L = [f.getlength(q) for q in s]; tot = sum(L); p = -tot/2
        for q, l in zip(s, L): a = a0+math.degrees((p+l/2)/(R*.84)); p += l; t = Image.new('RGBA', (int(N*.09),)*2, (0, 0, 0, 0)); ImageDraw.Draw(t).text((t.width/2,)*2, q, font=f, fill=w+(255,), anchor='mm'); t = t.rotate(-a-90, resample=3); im.paste(t, (int(c+R*.84*math.cos(math.radians(a))-t.width/2), int(c+R*.84*math.sin(math.radians(a))-t.height/2)), t)
    simpan(im.resize((n, n), 3), 'ban')
def layar():
    im = Image.new('RGB', (512, 288), (6, 8, 10)); d = ImageDraw.Draw(im); [d.rectangle([20+i*47, 14, 60+i*47, 40], fill=((30, 200, 70) if i < 4 else (240, 190, 20) if i < 7 else (220, 30, 30))) for i in range(10)]; d.text((256, 140), '4', font=F('bahnschrift', 130), fill=(245, 245, 245), anchor='mm')
    for x, y, a, b in ((90, 110, '247', 'km/h'), (420, 110, '1:42.8', 'LAP'), (90, 220, '98', 'OIL C'), (420, 220, '-0.31', 'DELTA')): d.text((x, y), a, font=F('bahnschrift', 44), fill=(90, 220, 255), anchor='mm'); d.text((x, y+34), b, font=F('bahnschrift', 20), fill=(160, 165, 170), anchor='mm')
    simpan(im, 'layar')
if __name__ == '__main__':
    karbon(); sarang(); emblem(); nama('nama_terang', (238, 240, 243, 255)); nama('nama_gelap', (16, 17, 19, 255)); nomor('nomor', '21', (14, 15, 17, 255), (242, 243, 245, 255)); spanduk(); ban(); layar()
