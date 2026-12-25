"""Hitung semua garis di garis_foto.py (paralel, hasil lama dipakai ulang) -> garis.json"""
import sys, json, hashlib, time, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); os.environ.setdefault('OPENCV_NUM_THREADS', '1')
def satu(a):
    import cv2; cv2.setNumThreads(1)
    from lacak import lacak, jepit
    n, k, P, o = a; o = dict(o); P = jepit(k, P, o.pop('j', 4)); Y, c = lacak(k, P, **o); return n, Y.round(5).tolist(), c.round(3).tolist()
if __name__ == '__main__':
    from multiprocessing import Pool
    from garis_foto import G
    fp = Path(__file__).resolve().parent/'garis.json'; D = json.loads(fp.read_text()) if fp.exists() else {}; t = time.time(); K = []; import numpy as np
    for n, (k, P, o) in G.items():
        h = hashlib.md5(repr((k, P, sorted(o.items()))).encode()).hexdigest()
        if D.get(n, {}).get('h') != h: K.append((n, k, P, o)); D[n] = dict(h=h)
    for n in [n for n in D if n not in G]: del D[n]
    with Pool(min(int(os.environ.get("NP", 3)), max(1, len(K)))) as p:
        for n, Y, c in p.imap_unordered(satu, K): D[n].update(Y=Y, c=c, f=G[n][0])
    fp.write_text(json.dumps(D))
    for n in ([k[0] for k in K] if '--semua' not in sys.argv else G):
        Y, c = np.array(D[n]['Y']), np.array(D[n]['c']); i = np.linspace(0, len(Y)-1, min(5, len(Y))).astype(int); print('%-12s f%-2d cocok %.2f/%.2f |' % (n, D[n]['f'], np.median(c), c.min()), ' '.join('%.3f,%.3f,%.3f' % tuple(q) for q in Y[i]))
    print('waktu', round(time.time()-t, 1))
