"""Susun ulang foto acuan (tangkapan browser pribadi, tidak dibagikan) ke folder sementara, lalu luruskan lensa. python ukur/foto.py <folder keluaran>"""
import sys, os; AK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F = sys.argv[1]; os.makedirs(F+"/l", exist_ok=True); os.chdir(F)
from PIL import Image
import numpy as np, json
R='C:/Users/mirza/.claude/projects/C--Mirza-Personal-3d-studio-lab/c4ae7803-dc77-4f8b-a984-2248631d3c43/tool-results/mcp-Claude_Browser-blob-17983006'
s=2/3
D={'F1':(s,(3840,2560),[('82451-bupu6k',0,0),('82452-l2pm2w',1920,0),('82452-kidgqd',0,1279.5),('82452-qrlhkk',1920,1279.5)]),
'F2':(s,(3840,2560),[('84146-itm7qu',0,0),('84147-2h5j0j',1920,0),('84147-a0j1e2',0,1279.5),('84147-f5y9gk',1920,1279.5)]),
'F3':(s,(3840,2304),[('85310-scoznu',0,0),('85310-djsty7',1920,0),('85311-5phwb1',0,1023),('85311-dgc49y',1920,1023)]),
'F9':(.75,(3840,2880),[('86548-x09ldq',450,850),('86549-x3ippw',1450,850)]),
'F0':(.62,(3840,2880),[('86549-k4cnjd',300,560),('86549-avln98',1700,560)]),
'F4':(.36,(3840,2880),[('88581-bybzrn',100,300)]),'F5':(.36,(3840,2880),[('88581-7f2844',300,200)]),'F6':(.36,(3840,2880),[('88581-jypm3h',300,150)]),
'F7':(.4,(3840,2875),[('88581-mog9z3',500,200)]),'F8':(.4,(3840,2875),[('88581-dxfglf',500,200)])}
I={}
for n,(k,(W,H),L) in D.items():
    x0,y0=min(q[1] for q in L),min(q[2] for q in L);im=[(Image.open(R+f+'.jpg').convert('RGB'),round((x-x0)*k),round((y-y0)*k)) for f,x,y in L]
    w=max(a.width+x for a,x,y in im);h=max(a.height+y for a,x,y in im);o=Image.new('RGB',(w,h))
    for a,x,y in im:
        o.paste(a,(x,y))
    o.save(n+'.png');I[n]=dict(ukuran=[w,h],pp=[(W/2-x0)*k,(H/2-y0)*k]);print(n,w,h,I[n]['pp'])
json.dump(I,open('info.json','w'))
T=R[:-8]
o=Image.new('RGB',(1860,1240))
for n,x,y in(('1798304147532-789zy3',0,0),('1798304147532-dclr1h',580,0),('1798304147532-oy25jn',0,387),('1798304147533-w74tkj',580,387)): o.paste(Image.open(T+n+'.jpg').convert('RGB').resize((1280,853),Image.LANCZOS),(x,y))
o.save('K0.png');o.save('l/K0.png');i=Image.open(T+'1798304147533-tc8nue.jpg').convert('RGB').resize((1280,853),Image.LANCZOS);i.save('K3.png');i.save('l/K3.png')
i=Image.open(T+'1798304034173-9ey06a.jpg').convert('RGB');i.save('K1.png');i.crop((0,0,1134,850)).save('l/K1.png')
from scipy.ndimage import map_coordinates
D=json.load(open(AK+'/data/kamera.json'))['kamera']
for k,v in D.items():
    if k[0]!='F': continue
    a=np.asarray(Image.open(k+'.png').convert('RGB'),float);H,W=a.shape[:2];y,x=np.mgrid[0:H,0:W];h=np.stack([x-v['pp'][0],y-v['pp'][1]],-1)/v['f'];c=v['pp']+v['f']*h*(1+v.get('k1',0)*(h**2).sum(-1))[...,None]
    Image.fromarray(np.stack([map_coordinates(a[...,i],[c[...,1],c[...,0]],order=1,mode='nearest') for i in range(3)],-1).clip(0,255).astype(np.uint8)).save(f'l/{k}.png');print(k,W,H,round(v.get('k1',0),3))
