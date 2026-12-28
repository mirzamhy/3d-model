"""l.py keluar.jpg kolom nama ... : gabungkan render z_*.png menjadi satu lembar."""
import sys; from PIL import Image
o, k = sys.argv[1], int(sys.argv[2]); a = [Image.open(f'renders/z_{x}.png').convert('RGB') for x in sys.argv[3:]]; w, h = a[0].size; O = Image.new('RGB', (w*k, h*((len(a)+k-1)//k)))
for i, x in enumerate(a): O.paste(x, (w*(i % k), h*(i//k)))
O.save('C:/Users/mirza/AppData/Local/Temp/claude/s/763344579194/scratchpad/huracan/'+o, quality=88)
