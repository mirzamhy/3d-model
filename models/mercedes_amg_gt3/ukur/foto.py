"""Susun ulang foto acuan (tangkapan browser pribadi, tidak dibagikan) ke folder sementara. python ukur/foto.py <folder keluaran>"""
import sys, os, json; from PIL import Image
F = sys.argv[1]; os.makedirs(F+'/l', exist_ok=True)
R = 'C:/Users/mirza/.claude/projects/C--Mirza-Personal-3d-studio-lab/c4ae7803-dc77-4f8b-a984-2248631d3c43/tool-results/mcp-Claude_Browser-blob-17984411'
D = {                                                                  # nama: (tinggi foto pada lebar 2560, [(berkas, x, y, skala)])
'Y2': (1668, [('26417-miwjt1',195,500,1),('26418-zr7kb3',1250,500,1)]),
'Y1': (1714, [('26418-yd6k2b',280,170,1),('26418-qm6rre',980,170,1),('26418-1hsiff',280,850,1),('26418-26caoo',980,850,1)]),
'E2': (1928, [('31679-bapm6j',190,300,1),('31680-i6xg2u',1200,300,1),('31680-rz1jnq',190,900,1),('31680-0qk9jp',1200,900,1)]),
'E1': (1927, [('31680-xd4ewz',140,270,1),('31680-6rf719',1060,250,1),('31681-9umj00',140,850,1),('31681-znmi3z',1060,850,1)]),
'E3': (1927, [('37112-0nluql',0,320,1),('37112-035tp8',1180,320,1),('37112-tv5f5m',200,900,1),('37113-rw06wb',900,900,1)]),
'C2': (1439, [('37113-hpgyo9',0,420,1),('37113-4uhi9b',1280,420,1)]),
'C3': (1440, [('37113-18dc05',505,330,.8)]),
'D1': (1920, [('45598-vhxaf0',0,370,1),('45598-fczsqi',1270,370,1),('45598-oxklga',400,800,1)]),
'D3': (1920, [('45599-8077bm',0,430,1),('45599-v0gcua',1270,430,1),('45599-wry3hh',340,800,1)]),
'W1': (1309, [('45599-d8y9cf',120,170,.8),('45600-2quipd',960,170,.8)]),
'G1': (1920, [('45600-3cgolb',80,550,.8),('45600-zwbqrh',940,550,.8)]),
}
I = {}
for n, (h, L) in D.items():
    w = 2560; o = Image.new('RGB', (w, h))
    for f, x, y, s in L:
        p = Image.open(R+f+'.jpg').convert('RGB'); p = p if s == 1 else p.resize((round(p.width/s), round(p.height/s)), 3); o.paste(p, (x, y))
    o.save(f'{F}/l/{n}.png'); I[n] = dict(ukuran=[w, h], pp=[w/2, h/2])
json.dump(I, open(F+'/info.json', 'w')); print(len(I), 'foto')
