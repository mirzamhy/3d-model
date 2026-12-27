import time
from . import bodi, jendela, muka, buntut, gril, lampu, lampu_b, roda, kolong, dasbor, setir, konsol, jok, kabin
B_ = dict(pintu=bodi.pintu, spatbor=bodi.spatbor, samping=bodi.samping, kap=bodi.kap, hidung=bodi.hidung, atap=bodi.atap, spoiler=bodi.spoiler, bumper=bodi.bumper, bumperb=bodi.bumperb, bagasi=bodi.bagasi, kaca=bodi.kaca, jendela=jendela.semua, lengkung=muka.lengkung, ambang=muka.ambang, bibir=muka.bibir, dinding=muka.dasar_, mulut=muka.mulut, buntut=buntut.semua, gril=gril.semua, lampu=lampu.semua, lampub=lampu_b.semua, roda=roda.bangun, kolong=kolong.bangun, dasbor=dasbor.semua, setir=setir.semua, konsol=konsol.semua, jok=jok.semua, kabin=kabin.semua)
def rakit(bag):
    for n, f in B_.items():
        if 'semua' in bag or n in bag:
            t = time.time()
            try: f()
            except Exception as e:
                import traceback; print('GAGAL', n, repr(e)[:200], [l.strip()[:110] for l in traceback.format_exc().splitlines() if 'line ' in l][-3:]); continue
            t = time.time()-t
            if t > 3: print('LAMA', n, round(t, 1), 's')
