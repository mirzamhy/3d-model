"""Susun foto acuan (tangkapan browser pribadi, tidak dibagikan) ke folder sementara. python ukur/foto.py <folder keluaran>"""
import sys, os, json; from PIL import Image

R = 'C:/Users/mirza/.claude/projects/C--Mirza-Personal-3d-studio-lab/5b6c2cdb-8427-49fa-a8f0-5f0c9ca72884/tool-results/mcp-Claude_Browser-blob-17984412'
# nama: tinggi (lebar 2560), skala tangkapan, [(berkas, x, y)]
D = {
'A0': (1708, 1, [('41503-x1uoet',60,340),('41503-3fgv9l',1240,340),('41504-1hd4oc',60,730),('41504-vx7vqd',1240,730)]),
'A2': (1707, 1, [('41504-r9fflr',340,290),('41504-zixdhh',1230,290),('41504-79muot',340,740),('41504-nw6nfx',1230,740)]),
'B0': (1159, .9, [('43631-5e2fax',130,170),('43631-9y09o9',1130,170)]),
'B1': (1081, 1, [('43632-jjpg9v',190,170),('43632-kvbuse',1230,170)]),
'S0': (1714, 1, [('43632-xumowg',40,480),('43632-mfq8v2',1000,480)]),
'S2': (1440, .9, [('83226-78l2v7',70,250),('43632-qlbh0h',1010,250)]),
'O1': (1920, 1, [('45302-5my886',360,260),('45302-nhbkjf',1010,260),('45302-7mieax',360,730),('45302-4vauic',1010,730)]),
'O2': (1920, 1, [('45302-pajyon',50,320),('45302-egedpc',1270,320),('45302-6uhfum',50,760),('45302-6gm0vm',1270,760)]),
'V0': (1920, .9, [('47469-js0m6k',100,210),('47470-4hau7j',1130,210),('47470-jjs8wg',100,740),('47470-mwzi50',1130,740)]),
'R0': (1927, .7, [('47471-rbq57w',0,330),('47471-x6cfwl',730,330)]),
'F0': (1706, .7, [('83227-x4wsik',210,540)]), 'V1': (1920, .7, [('47471-gi8gmu',20,350)]), 'T0': (4552, .85, [('83227-13fryd',350,1300)]),
}
if __name__ == "__main__":
    F = sys.argv[1]; os.makedirs(F+"/l", exist_ok=True)
    I = {}
    for n, (h, s, L) in D.items():
        o = Image.new('RGB', (2560, h))
        for f, x, y in L:
            a = Image.open(R+f+'.jpg').convert('RGB'); a = a.resize((round(1280/s), round(853/s)), 3); o.paste(a, (x, y))
        o.save(f'{F}/l/{n}.png'); I[n] = dict(ukuran=[2560, h], pp=[1280, h/2])
    json.dump(I, open(F+'/info.json', 'w')); print(len(I), 'foto')
