"""lembar.py keluar.jpg kolom gambar...  -> gabung render jadi satu lembar."""
import sys; from PIL import Image
o, k, *f = sys.argv[1:]; k = int(k); im = [Image.open(x).convert('RGB') for x in f]; w, h = im[0].size; b = -(-len(im)//k); L = Image.new('RGB', (w*k, h*b))
for i, x in enumerate(im): L.paste(x.resize((w, h)), ((i % k)*w, (i//k)*h))
L.save(o, quality=90)
