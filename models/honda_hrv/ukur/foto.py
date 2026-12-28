"""Susun ulang foto acuan (tangkapan browser pribadi, tidak dibagikan) ke folder sementara, lalu luruskan lensa. python ukur/foto.py <folder keluaran>"""
import sys, os, json; AK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F = sys.argv[1]; os.makedirs(F+"/l", exist_ok=True); os.chdir(F)
from PIL import Image
import numpy as np
R='C:/Users/mirza/.claude/projects/C--Mirza-Personal-3d-studio-lab/c4ae7803-dc77-4f8b-a984-2248631d3c43/tool-results/mcp-Claude_Browser-blob-17983'
u=lambda *n,y=853:list(zip(n,(0,1280,0,1280),(0,0,y,y)))
D={'F1':((1280,853.5),(2560,1707),u('15164749-mmcw74','15164749-ugjibg','15164750-e0h3r4','15164750-wc8hr2')),
'F2':((1280,853.5),(2560,1707),u('15181861-iziejg','15181862-eresfa','15181862-1ed62u','15181862-gnj2nn')),
'F3':((1280,720),(2560,1439),u('15204933-3lfzda','15204934-8y3yl7','15204934-uhgwm2','15204934-v0pf0t',y=586)),
'F4':((1280,720),(2560,1439),u('15212185-dztdmb','15212185-sgr5aj','15212185-csv4w8','15212185-ejvbnw',y=586)),
'F5':((1280,720),(2560,1439),u('15300129-85nwuv','15300129-4ti641','15300129-wbfr4e','15300130-90aeav',y=586)),
'F6':((1280,860),(2560,1706),u('15185124-8scf7p','15185124-kiqdnq','15185125-cf8myr','15185125-fhodni')),
'F7':((1280,860),(2560,1706),u('15188233-5x5zoc','15188233-3qpcs8','15188233-hgrwkl','15188233-wn3wml')),
'F8':((640,430),(1280,853),u('15300130-vrodbj')),'F9':((640,430),(1280,853),u('15300130-1ovt3q')),
'G1':((640,430),(1280,853),u('15300130-a0qwow')),'G2':((640,430),(1280,853),u('15300130-44t1xl')),
'F0':((640,293),(1280,586),u('15212186-lvuuxr'))}
I={}
for n,(pp,wh,L) in D.items():
    o=Image.new('RGB',wh)
    for f,x,y in L:o.paste(Image.open(R+f+'.jpg').convert('RGB'),(x,y))
    o.save(n+'.png');I[n]=dict(ukuran=list(wh),pp=list(pp))
json.dump(I,open('info.json','w'));print(len(I),'foto')
