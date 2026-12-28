"""cek_sayap.py : titik tiang/pelat yang menembus sisi bawah atau belakang bilah sayap."""
import io, contextlib, numpy as np, gambar as G
with contextlib.redirect_stdout(io.StringIO()): G.bangun()
for n, V, F, m in G.FACES:
    if 'Sayap' in n or 'Pelat' in n: print(f'{n:22s} {m:12s}', V.min(0).round(3).tolist(), V.max(0).round(3).tolist(), len(V))
