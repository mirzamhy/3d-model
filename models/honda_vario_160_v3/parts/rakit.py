"""Urutan perakitan."""
def rakit(bag):
    s = 'semua' in bag
    from .bodi_depan import titik_depan, bangun_depan, bangun_spakbor
    P = titik_depan()
    if s or 'depan' in bag: bangun_depan(P); bangun_spakbor(P); from .lampu_depan import bangun_lampu, bangun_pod; bangun_lampu(P); bangun_pod(P)
    if s or 'belakang' in bag:
        from .bodi_belakang import titik_belakang, bangun_belakang, bangun_jok, bangun_buntut, bangun_knalpot
        titik_belakang(P); bangun_belakang(P); bangun_jok(); bangun_buntut(P); bangun_knalpot()
    if s or 'mesin' in bag:
        from .frame_and_engine import build_frame_and_engine
        from .powertrain import build_powertrain_and_stands
        build_frame_and_engine(); build_powertrain_and_stands()
        from .sisi_kiri import bangun_sisi_kiri; bangun_sisi_kiri()
    if s or 'roda' in bag:
        from .roda import bangun_roda; bangun_roda()
    if s: from .roda_detail import detail_roda; detail_roda(); from .mesin_detail import detail_mesin; detail_mesin()
    if s or 'kokpit' in bag:
        from .kokpit import bangun_setang; from .dek_dalam import bangun_dek_dalam; bangun_setang(); bangun_dek_dalam(P)
    if s:
        from .bodi_detail import detail_bodi; detail_bodi()
        from .stiker import tempel_semua; tempel_semua()
