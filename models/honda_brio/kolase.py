"""kolase.py keluar.jpg lebar foto1 [foto2..]: susun hasil banding menurun."""
import sys
from PIL import Image
o,w=sys.argv[1],int(sys.argv[2]);a=[Image.open(f) for f in sys.argv[3:]];a=[x.resize((w,round(x.height*w/x.width)),3) for x in a];Z=Image.new('RGB',(w,sum(x.height for x in a)));y=0
for x in a:Z.paste(x,(0,y));y+=x.height
Z.save(o,quality=88);print(Z.size)
