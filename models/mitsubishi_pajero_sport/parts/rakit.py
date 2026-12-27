import time
from . import bodi, muka, gril, lampu, buntut, lampu_b, jendela, roda, kolong, dasbor, setir, konsol, jok, kabin
B_ = dict(pintu=bodi.pintu, spatbor=bodi.spatbor, samping=bodi.bodi_samping, atap=bodi.atap, kap=bodi.kap, kaca=bodi.kaca, cowl=bodi.cowl, bumper=muka.bumper, gril=gril.semua, lampu=lampu.semua, bagasi=buntut.pintu_bagasi, kacab=buntut.kaca_belakang, spoiler=buntut.spoiler, bumperb=buntut.bumper_belakang, garnisb=buntut.garnis_bawah, lampub=lampu_b.semua, jendela=jendela.semua, roda=roda.bangun, kolong=kolong.bangun, dasbor=dasbor.semua, setir=setir.semua, konsol=konsol.semua, jok=jok.semua, kabin=kabin.semua)
def rakit(bag):
    for n, f in B_.items():
        if 'semua' in bag or n in bag:
            t = time.time(); f(); t = time.time()-t
            if t > 3: print('LAMA', n, round(t, 1), 's')
