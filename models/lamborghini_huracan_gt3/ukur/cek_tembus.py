"""cek_tembus.py : bagian mana yang menyembul 1,5 - 40 mm di luar kulit cat (titik per bidang)."""
import io, contextlib, numpy as np, gambar as G
with contextlib.redirect_stdout(io.StringIO()): G.bangun()
from parts import bodi; from parts.kulit import bagi; from parts.dasar import _dalam
P = {n: v for n, v in vars(bodi).items() if isinstance(v, dict) and 'k' in v and 'M' in v and n not in ('KACAD', 'KSP')}
A = {}
for n, V, F, m in G.FACES:
    if n in ('Kap_Depan', 'Spatbor_Depan', 'Bumper_Depan', 'Pintu_Kulit', 'Bodi_Samping', 'Kap_Mesin', 'Bumper_Belakang', 'Rangka_Belakang'): continue
    q = np.vstack([V[f].mean(0) for f in F]+[V]); A.setdefault((n, m), []).append(q[q[:, 0] > -1e-6])
for pn, f in P.items():
    M = f['M']; L = [M.ke(np.vstack([bagi(c, .02) for c in f['k']]))]+[M.ke(np.vstack([bagi(c, .02) for c in g])) for g in f.get('lubang', [])]; nz = np.sign(1)
    for (n, m), Q in A.items():
        q = np.vstack(Q); 
        if not len(q): continue
        k = M.ke(q); X = M.X(k); N = M.n(k); d = ((q-X)*N).sum(1); ok = (d > .0015) & (d < .04)
        if ok.any(): i = np.where(ok)[0]; i = i[_dalam(k[i], L)]; 
        else: continue
        if len(i): j = i[np.argmax(d[i])]; print(f'{pn:5s} {n:24s} {m:14s} titik {len(i):4d} terjauh {d[j]*1e3:5.1f} mm di', q[j].round(3).tolist())
