"""Susun ulang foto acuan (tangkapan browser pribadi, tidak dibagikan) ke folder sementara. python ukur/foto.py <folder keluaran>"""
import sys, os, json; from PIL import Image
F = sys.argv[1]; os.makedirs(F+'/l', exist_ok=True)
R = 'C:/Users/mirza/.claude/projects/C--Mirza-Personal-3d-studio-lab/c4ae7803-dc77-4f8b-a984-2248631d3c43/tool-results/mcp-Claude_Browser-blob-17984366'
D = {
'A0': (1707, [('14394-5x3d4z',0,0),('14394-2o5vjy',1280,0),('14394-nen656',0,853),('14394-wbeosj',1280,853)]),
'A3': (1707, [('14394-dbgt7d',0,427),('14395-g56473',1280,427),('33583-tyqr6r',0,854),('33583-rt0wwu',1280,854)]),
'A2': (1707, [('33584-rdyne7',0,300),('33584-jubtm6',1280,300),('33584-uh8041',0,854),('33584-lurvfr',1280,854)]),
'A4': (1707, [('33584-ownl6b',0,300),('33584-0mzxx8',1280,300),('33584-qym29o',0,854),('33584-pbzou0',1280,854)]),
'A1': (1707, [('35244-56ux10',0,300),('35244-pp25wh',1280,300),('35244-10caju',0,854),('35244-w52gf8',1280,854)]),
'A5': (1707, [('35244-i6iwoo',0,300),('35244-mq6mxs',1280,300),('35244-vcz6wh',0,854),('35244-lnqcco',1280,854)]),
'B7': (1795, [('37370-jgpm31',0,300),('37370-3r6sug',1280,300),('37370-lusdul',0,942),('37370-k5y6i9',1280,942)]),
'B0': (1707, [('58592-7tj6z6',0,300),('58592-fno0hm',1280,300),('58592-yt6awi',0,854),('58593-jp0owg',1280,854)]),
'A10': (1707, [('58593-2yeyrf',200,500),('58593-2j7lf4',1280,500)]),
'B11': (1581, [('58593-xtdcys',200,400),('58593-rvzvk2',1280,400)]),
'A6': (853, [('37370-t4ialt',0,0)]), 'A7': (853, [('37370-1s19u9',0,0)]), 'A8': (853, [('37370-152tft',0,0)]), 'A9': (853, [('37370-64kxgo',0,0)]),
}
I = {}
for n, (h, L) in D.items():
    w = 1280 if h == 853 else 2560; o = Image.new('RGB', (w, h))
    for f, x, y in L: o.paste(Image.open(R+f+'.jpg').convert('RGB'), (x, y))
    o.save(f'{F}/l/{n}.png'); I[n] = dict(ukuran=[w, h], pp=[w/2, h/2])
json.dump(I, open(F+'/info.json', 'w')); print(len(I), 'foto')
