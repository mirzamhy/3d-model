"""cek_glb.py berkas.glb : segitiga GLB yang menembus keluar kulit cat (dibaca langsung dari berkas akhir), selain bagian yang memang di luar."""
import sys, json, struct, io, contextlib, numpy as np, tiruan; tiruan.pasang()
with contextlib.redirect_stdout(io.StringIO()): from parts import bodi
from parts.kulit import bagi; from parts.dasar import _dalam
import parts.common as C
b = open(sys.argv[1], 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20+n]); B = b[28+n:]
def acc(i): a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; t = {5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}[a['componentType']]; w = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; o = v.get('byteOffset', 0)+a.get('byteOffset', 0); return np.frombuffer(B, t, a['count']*w, o).reshape(-1, w)
T = []
for nd in J['nodes']:
    if 'mesh' not in nd or any(k in nd for k in ('rotation',)): continue
    if nd['name'].startswith(('Wheel', 'Brake')): continue
    for p in J['meshes'][nd['mesh']]['primitives']: V = acc(p['attributes']['POSITION'])+np.array(nd.get('translation', [0, 0, 0])); I = acc(p['indices']).ravel().reshape(-1, 3); T.append((J['materials'][p['material']]['name'], V[I]))
for pn, f in {n: v for n, v in vars(bodi).items() if isinstance(v, dict) and 'k' in v and 'M' in v and n not in ('KACAD', 'KSP')}.items():
    M = f['M']; L = [M.ke(np.vstack([bagi(c, .02) for c in f['k']]))]+[M.ke(np.vstack([bagi(c, .02) for c in g])) for g in f.get('lubang', [])]
    for m, t in T:
        if m.startswith(('Cat', 'Kaca', 'Lensa', 'T_')): continue
        q = t.mean(1); q = np.c_[np.abs(q[:, 0]), C.HALF_WB+q[:, 2], q[:, 1]]; k = M.ke(q); d = ((q-M.X(k))*M.n(k)).sum(1); i = np.where((d > .002) & (d < .03))[0]; i = i[_dalam(k[i], L)] if len(i) else i
        if len(i): j = i[np.argmax(d[i])]; print(f'{pn} {m:14s} {len(i):4d} terjauh {d[j]*1e3:5.1f} mm', q[j].round(3).tolist())
