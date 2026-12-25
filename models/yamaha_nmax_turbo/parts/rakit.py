"""Urutan perakitan."""
def rakit(bag):
    s = 'semua' in bag; import importlib
    from pathlib import Path
    for b, m in (('depan','bodi_depan'),('belakang','bodi_belakang'),('dek','dek'),('kokpit','kokpit'),('lampu','lampu'),('roda','roda'),('mesin','mesin'),('ekor','ekor'),('pernik','pernik')):
        if (s or b in bag) and (Path(__file__).parent/f'{m}.py').exists(): importlib.import_module('parts.'+m).bangun()
    if s or {'dek', 'roda', 'depan'} <= set(bag): from . import ruang; ruang.lega()
    if s and (Path(__file__).parent/'pernik.py').exists(): from . import dudukan; dudukan.bangun()
