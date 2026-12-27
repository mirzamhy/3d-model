import time
from . import bodi, muka, buntut, jendela as jd, gril, lampu, lampu_b, roda, kolong, dasbor, setir, konsol, jok, kabin
B_ = dict(dasbor=dasbor.semua, setir=setir.semua, konsol=konsol.semua, jok=jok.semua, kabin=kabin.semua, pintu=bodi.pintu, spatbor=bodi.spatbor, samping=bodi.bodi_samping, atap=bodi.atap, kap=bodi.kap, kaca=bodi.kaca, cowl=bodi.cowl, bumper=muka.bumper, bagasi=buntut.pintu_bagasi, kacab=buntut.kaca_belakang, bumperb=buntut.bumper_belakang, pelindung=buntut.pelindung, spoiler=buntut.spoiler, jendela=jd.kaca, gagang=jd.gagang, bensin=jd.bensin, spion=jd.spion, antena=jd.antena, ambang=jd.ambang, gril=gril.semua, lampu=lampu.semua, lampu_b=lampu_b.semua, roda=roda.bangun, kolong=kolong.bangun)
def rakit(bag):
    for n, f in B_.items():
        if 'semua' in bag or n in bag:
            t = time.time(); f(); t = time.time()-t
            if t > 3: print('LAMA', n, round(t, 1), 's')
