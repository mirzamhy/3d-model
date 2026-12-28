"""Susun semua bagian."""
import sys, time
G = []
def rakit(L):
    from . import bodi
    F = dict(kap=bodi.kap, jembatan=bodi.jembatan, spatbor=bodi.spatbor, bumper=bodi.bumper, pintu=bodi.pintu, samping=bodi.samping, ekor=bodi.ekor, pod=bodi.pod, bumperb=bodi.bumperb, fasia=bodi.fasia, kaca=bodi.kaca)
    for n in ('aero', 'muka', 'belakang', 'samping_', 'roda', 'kolong', 'kabin', 'dekal'):
        try: m = __import__('parts.'+n, fromlist=['x'])
        except ImportError as e: print('LEWATI', n, e); G.append(n); continue
        F.update(m.BAGIAN)
    for n in (F if L == ['semua'] else [x for q in L for x in ([q] if q in F else [k for k in F if k.startswith(q)])]):
        t = time.time()
        try: F[n]()
        except Exception as e:
            import traceback; b = [x for x in traceback.extract_tb(e.__traceback__) if 'parts' in x.filename]; print('GALAT', n, type(e).__name__, e, ' <- '.join(f'{x.name}:{x.lineno}' for x in b[::-1][:4]), flush=True); G.append(n); continue
        print(f'{n} {time.time()-t:.1f}s', flush=True)
    if G and '--ekspor' in sys.argv: raise SystemExit('ada galat: '+', '.join(G))
    if '--tanpa-corak' in sys.argv: return
    from . import corak; t = time.time(); corak.bakar(); print(f'corak {time.time()-t:.1f}s')
