"""Susun ulang foto acuan (tangkapan browser pribadi, tidak dibagikan) ke folder sementara. python ukur/foto.py <folder keluaran>"""
import sys, os, json; from PIL import Image
sys.path.insert(0, os.path.dirname(__file__)); from titik import D, UK
F = sys.argv[1]; os.makedirs(F+'/l', exist_ok=True); I = {}
R = 'C:/Users/mirza/.claude/projects/C--Mirza-Personal-3d-studio-lab/40bad111-629d-425a-b17c-910ef0a67ff6/tool-results/mcp-Claude_Browser-blob-17984415'
for n, (sk, L) in D.items():
    h = UK[n]; o = Image.new('RGB', (2560, h))
    for f, x, y in L:
        t = Image.open(R+f+'.jpg').convert('RGB'); t = t if sk == 1 else t.resize((round(t.width/sk), round(t.height/sk)), Image.LANCZOS); o.paste(t, (x, y))
    o.save(f'{F}/l/{n}.png'); I[n] = dict(ukuran=[2560, h], pp=[1280, h/2])
json.dump(I, open(F+'/info.json', 'w')); print(len(I), 'foto')
