"""Urutan perakitan."""
def rakit(bag):
    s = 'semua' in bag
    if s or 'depan' in bag: from . import bodi_depan; bodi_depan.bangun()
    if s or 'belakang' in bag: from . import bodi_belakang; bodi_belakang.bangun()
    if s or 'dek' in bag: from . import dek; dek.bangun()
    if s or 'kokpit' in bag: from . import kokpit; kokpit.bangun()
    if s or 'lampu' in bag: from . import lampu; lampu.bangun()
    if s or 'roda' in bag: from . import roda; roda.bangun()
    if s or 'mesin' in bag: from . import mesin; mesin.bangun()
    if s or 'ekor' in bag: from . import ekor; ekor.bangun()
    if s or 'pernik' in bag: from . import pernik; pernik.bangun()
    if s or {'dek', 'roda', 'depan'} <= set(bag): from . import ruang; ruang.lega()
    if s: from . import dudukan; dudukan.bangun()
