"""Susun semua bagian 1990 BMW M3 Sport Evolution (E30 / Evo III)."""
import sys, time
G = []

def rakit(L):
    from . import bodi
    F = dict(
        kap=bodi.kap,
        cowl=bodi.cowl,
        spatbor=bodi.spatbor,
        bumper=bodi.bumper,
        pintu=bodi.pintu,
        rok=bodi.rok_samping,
        atap=bodi.atap,
        quarter=bodi.quarter,
        bagasi=bodi.bagasi,
        ekor=bodi.panel_ekor,
        bumperb=bodi.bumperb,
        kaca=bodi.kaca,
        rangka=bodi.rangka_dalam,
    )
    for n in ('muka', 'belakang', 'roda', 'trim', 'kabin'):
        try:
            m = __import__('parts.' + n, fromlist=['BAGIAN'])
        except ImportError:
            continue
        if hasattr(m, 'BAGIAN'):
            F.update(m.BAGIAN)
    daftar = list(F.keys()) if L == ['semua'] else [x for q in L for x in ([q] if q in F else [k for k in F if k.startswith(q)])]
    for n in daftar:
        t = time.time()
        try:
            F[n]()
        except Exception as e:
            import traceback
            b = [x for x in traceback.extract_tb(e.__traceback__) if 'parts' in x.filename]
            print('GALAT', n, type(e).__name__, e, ' <- '.join(f'{x.name}:{x.lineno}' for x in b[::-1][:4]), flush=True)
            G.append(n)
            continue
        print(f'{n} {time.time()-t:.1f}s', flush=True)
    if G and '--ekspor' in sys.argv:
        raise SystemExit('ada galat: ' + ', '.join(G))
