"""Generator tekstur prosedural resolusi tinggi (PIL) untuk 1990 BMW M3 Sport Evolution (E30 / Evo III).
Menghasilkan pelat nomor asli (M·6269·LW & MONTANA S14B25), emblem BMW, kluster VDO 260 km/h + oil temp,
plakat perak 'Sport Evolution 1990', dan konsol radio BMW Bavaria C + OBC."""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = Path(__file__).resolve().parent.parent / 'textures'

def _font(size, bold=True):
    cands = (
        ['C:/Windows/Fonts/arialbd.ttf', 'C:/Windows/Fonts/segoeuib.ttf', 'C:/Windows/Fonts/calibrib.ttf']
        if bold else
        ['C:/Windows/Fonts/arial.ttf', 'C:/Windows/Fonts/segoeui.ttf', 'C:/Windows/Fonts/calibri.ttf']
    )
    for fp in cands:
        if Path(fp).exists():
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()

def _draw_m_stripes(d, x0, y0, h, w_stripe=10, slant=12):
    cols = [(48, 162, 224), (24, 52, 138), (218, 30, 26)]
    for i, c in enumerate(cols):
        xa = x0 + i * (w_stripe + 2)
        d.polygon([(xa + slant, y0), (xa + slant + w_stripe, y0), (xa + w_stripe, y0 + h), (xa, y0 + h)], fill=c)

def buat_plat_depan():
    W, H = 1024, 224
    im = Image.new('RGB', (W, H), (236, 238, 240))
    d = ImageDraw.Draw(im)
    # Border hitam pelat Euro Spanyol lama (M · 6269 · LW)
    d.rounded_rectangle([8, 8, W - 9, H - 9], radius=16, outline=(22, 24, 26), width=9)
    d.rounded_rectangle([18, 18, W - 19, H - 19], radius=10, outline=(210, 212, 216), width=2)
    # Teks tebal gaya DIN
    f_big = _font(148, True)
    txt = 'M · 6269 · LW'
    bb = d.textbbox((0, 0), txt, font=f_big)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text(((W - tw) // 2 - bb[0], (H - th) // 2 - bb[1] - 4), txt, fill=(18, 20, 22), font=f_big)
    # Dua baut kecil di kiri/kanan atas
    for bx in (170, W - 170):
        d.ellipse([bx - 8, 28, bx + 8, 44], fill=(160, 165, 170), outline=(80, 82, 86), width=2)
    im.save(TEX_DIR / 'plat_depan.png')

def buat_plat_belakang():
    W, H = 1024, 512
    im = Image.new('RGB', (W, H), (234, 236, 240))
    d = ImageDraw.Draw(im)
    # Gradasi putih kebiruan halus pelat Montana
    for y in range(H):
        t = y / H
        c = (int(238 - 10 * t), int(241 - 8 * t), int(246 - 4 * t))
        d.line([(0, y), (W, y)], fill=c)
    d.rounded_rectangle([10, 10, W - 11, H - 11], radius=24, outline=(185, 195, 210), width=8)
    # Header MONTANA biru
    f_hdr = _font(72, True)
    hb = d.textbbox((0, 0), 'MONTANA', font=f_hdr)
    d.text(((W - (hb[2] - hb[0])) // 2, 34), 'MONTANA', fill=(46, 118, 178), font=f_hdr)
    # Stiker PERM di kanan atas
    d.rounded_rectangle([W - 185, 36, W - 52, 98], radius=8, fill=(242, 244, 248), outline=(90, 100, 115), width=3)
    f_sm = _font(32, True)
    d.text((W - 165, 48), 'PERM', fill=(42, 52, 68), font=f_sm)
    # Kode S14B25 besar (kode mesin 2.5L Sport Evolution!)
    f_code = _font(210, True)
    cb = d.textbbox((0, 0), 'S14B25', font=f_code)
    cw, ch = cb[2] - cb[0], cb[3] - cb[1]
    d.text(((W - cw) // 2 - cb[0], 175), 'S14B25', fill=(28, 72, 134), font=f_code)
    # 4 lubang baut
    for bx in (210, W - 210):
        for by in (60, H - 56):
            d.ellipse([bx - 11, by - 11, bx + 11, by + 11], fill=(170, 175, 182), outline=(95, 100, 108), width=2)
    im.save(TEX_DIR / 'plat_belakang.png')

def buat_emblem_bmw():
    S = 512
    im = Image.new('RGB', (S, S), (18, 20, 22))
    d = ImageDraw.Draw(im)
    c = S // 2
    # Cincin krom luar
    d.ellipse([8, 8, S - 9, S - 9], fill=(215, 220, 226), outline=(145, 150, 158), width=6)
    # Cincin hitam huruf BMW
    d.ellipse([26, 26, S - 27, S - 27], fill=(14, 15, 18))
    # Cincin krom dalam
    d.ellipse([104, 104, S - 105, S - 105], fill=(218, 222, 228))
    # Empat kuadran Bavaria (kiri atas & kanan bawah biru, kanan atas & kiri bawah putih)
    r_in = 142
    box = [c - r_in, c - r_in, c + r_in, c + r_in]
    d.pieslice(box, 180, 270, fill=(14, 114, 198))
    d.pieslice(box, 270, 360, fill=(242, 245, 248))
    d.pieslice(box, 0, 90, fill=(14, 114, 198))
    d.pieslice(box, 90, 180, fill=(242, 245, 248))
    # Garis silang perak
    d.line([(c - r_in, c), (c + r_in, c)], fill=(215, 220, 226), width=5)
    d.line([(c, c - r_in), (c, c + r_in)], fill=(215, 220, 226), width=5)
    # Huruf B M W
    f_bmw = _font(56, True)
    for ch, ang in (('B', -132), ('M', -90), ('W', -48)):
        rad = math.radians(ang)
        tx = c + math.cos(rad) * 190
        ty = c + math.sin(rad) * 190
        bb = d.textbbox((0, 0), ch, font=f_bmw)
        d.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 4), ch, fill=(238, 240, 244), font=f_bmw)
    im.save(TEX_DIR / 'emblem_bmw.png')

def buat_kluster():
    W, H = 1024, 384
    im = Image.new('RGB', (W, H), (22, 23, 26))
    d = ImageDraw.Draw(im)
    f_n = _font(22, True)
    f_s = _font(15, True)
    f_t = _font(12, True)

    def dial(cx, cy, r):
        d.ellipse([cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6], fill=(32, 34, 38), outline=(52, 54, 58), width=3)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(14, 15, 18))

    def jarum(cx, cy, ang_deg, r_len, r_back=22):
        rad = math.radians(ang_deg)
        x1 = cx + math.cos(rad) * r_len
        y1 = cy + math.sin(rad) * r_len
        x0 = cx - math.cos(rad) * r_back
        y0 = cy - math.sin(rad) * r_back
        d.line([(x0, y0), (x1, y1)], fill=(235, 62, 24), width=6)
        d.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], fill=(28, 30, 34), outline=(12, 12, 14), width=2)

    # 1. Fuel gauge (kiri kecil)
    dial(110, 224, 72)
    for k, lbl in enumerate(('R', '20', '30', '40', '50', '60')):
        a = math.radians(-155 + k * 26)
        d.line([(110 + math.cos(a) * 52, 224 + math.sin(a) * 52), (110 + math.cos(a) * 64, 224 + math.sin(a) * 64)], fill=(230, 232, 235), width=3)
        d.text((110 + math.cos(a) * 40 - 7, 224 + math.sin(a) * 40 - 7), lbl, fill=(225, 228, 232), font=f_t)
    jarum(110, 224, -142, 54, 12)

    # 2. Speedometer 20..260 km/h (kiri besar)
    sx, sy, sr = 345, 184, 142
    dial(sx, sy, sr)
    for i in range(25):
        v = 20 + i * 10
        a = math.radians(140 + i * (260.0 / 24.0))
        r0 = sr - (22 if i % 2 == 0 else 13)
        d.line([(sx + math.cos(a) * r0, sy + math.sin(a) * r0), (sx + math.cos(a) * (sr - 5), sy + math.sin(a) * (sr - 5))], fill=(235, 238, 240), width=3 if i % 2 == 0 else 2)
        if i % 2 == 0:
            tx = sx + math.cos(a) * (sr - 40)
            ty = sy + math.sin(a) * (sr - 40)
            bb = d.textbbox((0, 0), str(v), font=f_n)
            d.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), str(v), fill=(235, 238, 240), font=f_n)
    d.rectangle([sx - 56, sy - 42, sx + 56, sy - 20], fill=(28, 30, 34), outline=(72, 74, 78))
    d.text((sx - 46, sy - 39), '1 3 2 6 5 7', fill=(215, 218, 222), font=f_s)
    d.text((sx - 18, sy + 64), 'VDO', fill=(210, 212, 216), font=f_s)
    d.text((sx - 24, sy + 82), 'km/h', fill=(210, 212, 216), font=f_s)
    jarum(sx, sy, 146, 118)

    # 3. Tengah: indikator & ///M logo
    d.rectangle([498, 268, 558, 294], fill=(14, 15, 18), outline=(70, 74, 80), width=2)
    _draw_m_stripes(d, 504, 272, 18, w_stripe=6, slant=7)
    d.text((533, 271), 'M', fill=(236, 238, 242), font=f_s)
    # Lampu sein & high beam
    d.rectangle([494, 52, 562, 78], fill=(28, 32, 34), outline=(70, 74, 78))
    d.text((504, 56), '<   >', fill=(86, 195, 108), font=f_s)

    # 4. Tachometer 0..8000 rpm + Oil Temp bawah (kanan besar, khas E30 M3!)
    tx, ty, tr = 710, 184, 142
    dial(tx, ty, tr)
    for i in range(17):
        v = i * 0.5
        a = math.radians(160 + i * (215.0 / 16.0))
        red = v >= 7.0
        col = (224, 42, 32) if red else (235, 238, 240)
        r0 = tr - (24 if i % 2 == 0 else 14)
        d.line([(tx + math.cos(a) * r0, ty + math.sin(a) * r0), (tx + math.cos(a) * (tr - 5), ty + math.sin(a) * (tr - 5))], fill=col, width=4 if red else (3 if i % 2 == 0 else 2))
        if i % 2 == 0:
            nx = tx + math.cos(a) * (tr - 42)
            ny = ty + math.sin(a) * (tr - 42)
            s_v = str(int(v))
            bb = d.textbbox((0, 0), s_v, font=f_n)
            d.text((nx - (bb[2] - bb[0]) / 2, ny - (bb[3] - bb[1]) / 2), s_v, fill=col, font=f_n)
    d.text((tx - 24, ty - 62), '1/min', fill=(215, 218, 222), font=f_s)
    d.text((tx - 24, ty - 45), 'x1000', fill=(215, 218, 222), font=f_t)
    # Inset oil temp 50-100-150
    d.pieslice([tx - 78, ty + 32, tx + 78, ty + 188], 225, 315, fill=(24, 26, 30), outline=(95, 98, 104), width=2)
    d.text((tx - 48, ty + 88), '50   100   150', fill=(225, 228, 232), font=f_t)
    jarum(tx, ty, 166, 118)

    # 5. Coolant temp (kanan kecil)
    dial(922, 224, 72)
    d.pieslice([922 - 64, 224 - 64, 922 + 64, 224 + 64], -155, -135, fill=(38, 118, 206))
    d.pieslice([922 - 64, 224 - 64, 922 + 64, 224 + 64], -45, -25, fill=(218, 38, 32))
    d.ellipse([922 - 50, 224 - 50, 922 + 50, 224 + 50], fill=(14, 15, 18))
    jarum(922, 224, -138, 54, 12)

    # Bar indikator bawah
    d.rectangle([24, 342, W - 24, 372], fill=(16, 17, 20), outline=(64, 68, 74), width=2)
    im.save(TEX_DIR / 'cluster.png')

def buat_plakat_evo():
    W, H = 768, 256
    im = Image.new('RGB', (W, H), (212, 215, 220))
    d = ImageDraw.Draw(im)
    # Brushed metal horizontal streaks
    for y in range(H):
        v = 208 + int(8 * math.sin(y * 0.65))
        d.line([(0, y), (W, y)], fill=(v, v + 2, v + 5))
    d.rounded_rectangle([6, 6, W - 7, H - 7], radius=18, outline=(140, 144, 150), width=4)
    # Garis-garis horizontal mengapit logo ///M (sama persis K12_plaque.jpg!)
    for y in (26, 36, 46, 56, 66, 76):
        d.line([(28, y), (300, y)], fill=(128, 132, 138), width=3)
        d.line([(468, y), (W - 28, y)], fill=(128, 132, 138), width=3)
    _draw_m_stripes(d, 314, 24, 56, w_stripe=16, slant=20)
    f_m = _font(66, True)
    d.text((386, 16), 'M', fill=(122, 126, 132), font=f_m)
    f_title = _font(54, True)
    t1 = 'Sport Evolution 1990'
    bb1 = d.textbbox((0, 0), t1, font=f_title)
    d.text(((W - (bb1[2] - bb1[0])) // 2, 102), t1, fill=(96, 100, 106), font=f_title)
    f_sub = _font(36, True)
    t2 = 'BMW Motorsport GmbH'
    bb2 = d.textbbox((0, 0), t2, font=f_sub)
    d.text(((W - (bb2[2] - bb2[0])) // 2, 182), t2, fill=(98, 102, 108), font=f_sub)
    im.save(TEX_DIR / 'plakat_evo.png')

def buat_radio_obc():
    W, H = 1024, 512
    im = Image.new('RGB', (W, H), (22, 23, 25))
    d = ImageDraw.Draw(im)
    f_sm = _font(22, True)
    f_lcd = _font(34, True)
    # Baris saklar atas (defrost, hazard merah!)
    d.rounded_rectangle([380, 22, 480, 74], radius=6, fill=(32, 34, 38), outline=(72, 74, 78), width=2)
    d.rounded_rectangle([510, 22, 610, 74], radius=6, fill=(182, 28, 34), outline=(235, 92, 92), width=3)
    # Radio BMW Bavaria C Reverse RDS (kiri tengah)
    d.rounded_rectangle([30, 96, 650, 268], radius=8, fill=(18, 19, 22), outline=(58, 60, 65), width=3)
    # Slot kaset
    d.rectangle([140, 114, 410, 146], fill=(10, 11, 13), outline=(48, 50, 54), width=2)
    # Layar LCD oranye khas BMW E30!
    d.rectangle([442, 112, 628, 174], fill=(125, 42, 14), outline=(52, 54, 58), width=2)
    d.text((454, 124), 'WSPY-FM', fill=(255, 132, 46), font=f_lcd)
    d.text((195, 162), 'BMW BAVARIA C REVERSE RDS', fill=(205, 208, 212), font=_font(18, True))
    # Tombol preset radio
    for i in range(6):
        bx = 165 + i * 74
        d.rounded_rectangle([bx, 204, bx + 58, 244], radius=4, fill=(30, 32, 36), outline=(66, 68, 72), width=2)
        d.text((bx + 20, 212), str(i + 1), fill=(228, 185, 135), font=f_sm)
    # Knob volume kiri
    d.ellipse([54, 186, 124, 256], fill=(24, 25, 28), outline=(220, 74, 34), width=4)

    # 13-Button OBC (kanan tengah)
    d.rounded_rectangle([676, 96, 994, 268], radius=8, fill=(18, 19, 22), outline=(58, 60, 65), width=3)
    d.rectangle([700, 114, 970, 158], fill=(95, 26, 12), outline=(50, 52, 56), width=2)
    d.text((835, 119), 'UHR', fill=(255, 108, 42), font=f_lcd)
    for r in range(2):
        for c in range(4):
            bx = 696 + c * 70
            by = 174 + r * 42
            d.rounded_rectangle([bx, by, bx + 60, by + 32], radius=4, fill=(28, 30, 34), outline=(64, 66, 70), width=2)

    # Panel kontrol iklim bawah (dial suhu biru-merah + 3 slider + dial kipas)
    d.rounded_rectangle([30, 294, 994, 484], radius=10, fill=(18, 19, 22), outline=(56, 58, 62), width=3)
    d.arc([78, 316, 232, 470], 110, 250, fill=(46, 148, 222), width=14)
    d.arc([78, 316, 232, 470], -70, 70, fill=(224, 42, 34), width=14)
    d.ellipse([102, 340, 208, 446], fill=(26, 28, 32), outline=(64, 66, 70), width=3)
    d.line([(125, 422), (185, 362)], fill=(12, 13, 15), width=16)
    for k in range(3):
        sy = 330 + k * 52
        d.rectangle([300, sy, 660, sy + 14], fill=(8, 9, 11), outline=(48, 50, 54), width=2)
        sx = 340 if k < 2 else 570
        d.rounded_rectangle([sx, sy - 10, sx + 22, sy + 24], radius=4, fill=(38, 40, 44), outline=(245, 160, 90), width=2)
    # Dial kipas kanan
    d.ellipse([802, 336, 922, 456], fill=(26, 28, 32), outline=(74, 76, 80), width=3)
    d.line([(862, 396), (906, 368)], fill=(235, 145, 68), width=6)
    im.save(TEX_DIR / 'radio_obc.png')

def buat_badge_m3():
    """Buat 2 tekstur crisp ///M3: satu berlatar hitam untuk gril depan, satu transparan RGBA (alpha) untuk bagasi belakang + dogleg shift cap!"""
    for nama, bg_rgba in (('badge_m3.png', (16, 17, 19, 255)), ('badge_m3_b.png', (0, 0, 0, 0))):
        W, H = 512, 128
        im = Image.new('RGBA', (W, H), bg_rgba)
        d = ImageDraw.Draw(im)
        # 3 garis miring tricolor /// (kiri ke kanan: biru muda, biru tua, merah)
        cols = [(44, 162, 226, 255), (22, 50, 138, 255), (218, 28, 24, 255)]
        for i, c in enumerate(cols):
            x0 = 26 + i * 38
            d.polygon([(x0 + 36, 18), (x0 + 68, 18), (x0 + 32, 110), (x0, 110)], fill=c)
        # Huruf M & angka 3 krom tajam bergaya BMW Motorsport!
        f_m3 = _font(104, True)
        # Outline gelap tipis + isi perak mengkilap
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
            d.text((178 + dx, 8 + dy), 'M 3', fill=(40, 42, 46, 255), font=f_m3)
        d.text((178, 8), 'M 3', fill=(224, 228, 234, 255), font=f_m3)
        im.save(TEX_DIR / nama)

    # Tutup atas tuas gigi dogleg Getrag 265 (R-2-4 / 1-3-5 dengan garis ///M, persis K13_shifter.jpg!)
    S = 256
    im = Image.new('RGB', (S, S), (14, 15, 18))
    d = ImageDraw.Draw(im)
    d.ellipse([6, 6, S - 7, S - 7], fill=(16, 17, 20), outline=(145, 150, 158), width=4)
    # 3 garis diagonal tricolor /// di pojok kiri atas
    for i, c in enumerate(((44, 162, 226), (22, 50, 138), (218, 28, 24))):
        off = i * 16
        d.line([(20, 110 + off), (110 + off, 20)], fill=c, width=12)
    # Skema H-pattern dogleg (R-1 kiri, 2-3 tengah, 4-5 kanan)
    d.line([(72, 128), (184, 128)], fill=(235, 238, 242), width=5)
    for x in (72, 128, 184):
        d.line([(x, 96), (x, 160)], fill=(235, 238, 242), width=5)
    f_g = _font(36, True)
    for ch, px, py in (('R', 58, 52), ('2', 116, 52), ('4', 172, 52), ('1', 58, 166), ('3', 116, 166), ('5', 172, 166)):
        d.text((px, py), ch, fill=(240, 242, 245), font=f_g)
    im.save(TEX_DIR / 'shifter_dogleg.png')

def siapkan():
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    buat_plat_depan()
    buat_plat_belakang()
    buat_emblem_bmw()
    buat_kluster()
    buat_plakat_evo()
    buat_radio_obc()
    buat_badge_m3()

if __name__ == '__main__':
    siapkan()
    print('Tekstur selesai dibuat di', TEX_DIR)
