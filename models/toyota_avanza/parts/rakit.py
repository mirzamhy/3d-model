import time
from . import bodi, muka, buntut, jendela, lampu, lampu_b, roda, kolong, dasbor, setir, kabin, jok
B_ = dict(sisi=bodi.sisi, rangka=bodi.rangka_atap, kap=bodi.kap, cowl=bodi.cowl, kaca=bodi.kaca, bumper=muka.bumper, bumper_b=buntut.bumper, bagasi=buntut.bagasi, kaca_b=buntut.kaca_blk, spoiler=buntut.spoiler, garnis=buntut.garnis, jendela=jendela.kaca, pita=jendela.pita, talang=jendela.talang, gagang=jendela.gagang, bensin=jendela.bensin, spion=jendela.spion, antena=jendela.antena, sekirt=jendela.sekirt, lampu_d=lampu.lampu_depan, pita_d=lampu.pita, gril=lampu.gril, kabut=lampu.kabut, lidah=lampu.lidah, lampu_s=lampu_b.lampu_sisi, lampu_p=lampu_b.lampu_pintu, reflektor=lampu_b.reflektor, sensor=lampu_b.sensor, lencana=lampu_b.lencana, wiper=lampu_b.wiper, roda=roda.bangun, kolong=kolong.bangun)
B_.update(dasbor=dasbor.dasbor, setir=setir.setir, kolom=setir.kolom, pedal=setir.pedal, kabin=kabin.kabin, jok=jok.jok)
def rakit(bag):
    for n, f in B_.items():
        if 'semua' in bag or n in bag:
            t = time.time(); f(); t = time.time()-t
            if t > 3: print('LAMA', n, round(t, 1), 's')
