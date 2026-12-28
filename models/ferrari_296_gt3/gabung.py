"""gabung.py "a,b,c" keluar.jpg kolom : satukan renders/z_*.png"""
import sys; from PIL import Image
n, o, k = sys.argv[1].split(','), sys.argv[2], int(sys.argv[3]); a = [Image.open(f'renders/z_{x}.png').convert('RGB') for x in n]; w, h = a[0].size; O = Image.new('RGB', (w*k, h*((len(a)+k-1)//k)))
for i, x in enumerate(a): O.paste(x, (w*(i % k), h*(i//k)))
O.save('C:/Users/mirza/AppData/Local/Temp/claude/s/800474722500/scratchpad/f296/'+o, quality=88)
