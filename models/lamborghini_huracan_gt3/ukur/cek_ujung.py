"""cek_ujung.py : bagian mana yang menjadi titik terluar mobil (depan, belakang, samping, atas, bawah)."""
import io, contextlib, numpy as np, gambar as G
with contextlib.redirect_stdout(io.StringIO()): G.bangun()
L = {}
for n, V, F, m in G.FACES: a, b = V.min(0), V.max(0); p = L.setdefault(n, [a, b]); p[0], p[1] = np.minimum(p[0], a), np.maximum(p[1], b)
for j, k, t in (('depan s min', 0, 1), ('belakang s max', 1, 1), ('lebar x max', 1, 0), ('atas z max', 1, 2), ('bawah z min', 0, 2)): print(j, [(n, round(float(v[k][t]), 3)) for n, v in sorted(L.items(), key=lambda q: q[1][k][t]*(1 if k == 0 else -1))[:9]])
