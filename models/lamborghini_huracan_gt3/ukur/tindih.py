"""tindih.py keluar.jpg awalan foto[,foto] [lebar]: foto dan render dari kamera yang sama, berdampingan (atas foto, bawah render ditindih tipis)."""
import sys; from PIL import Image
S = 'C:/Users/mirza/AppData/Local/Temp/claude/s/763344579194/scratchpad/huracan/'; o, aw, fs = sys.argv[1:4]; w = int(sys.argv[4]) if len(sys.argv) > 4 else 1000; K = []
for f in fs.split(','):
    r = Image.open(f'renders/{aw}cocok_{f}.png').convert('RGBA'); p = Image.open(S+f'l/{f}.png').convert('RGB'); h = int(p.height*w/p.width); r = r.resize((w, h), 3); p = p.resize((w, h), 3); p = p.point(lambda v: int(255*(v/255)**.7)); g = Image.new('RGBA', r.size, (90, 95, 105, 255)); g.alpha_composite(r); t = p.copy().convert('RGBA'); r2 = r.copy(); r2.putalpha(r.getchannel('A').point(lambda v: v*6//10)); t.alpha_composite(r2)
    bb = r.getchannel('A').getbbox(); m = 25; bb = (max(0, bb[0]-m), max(0, bb[1]-m), min(w, bb[2]+m), min(h, bb[3]+m)); k = [x.convert('RGB').crop(bb) for x in (p, g, t)]; a = Image.new('RGB', (k[0].width, sum(x.height for x in k))); y = 0
    for x in k: a.paste(x, (0, y)); y += x.height
    K.append(a)
a = Image.new('RGB', (sum(k.width for k in K), max(k.height for k in K))); x = 0
for k in K: a.paste(k, (x, 0)); x += k.width
a.save(S+o, quality=88); print(a.size)
