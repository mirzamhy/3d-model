"""Bahan PBR."""
from .common import make_mat as mm
def siapkan():
    mm('Cat', (112, 196, 22), rough=.24, coat=1., coat_rough=.03)
    mm('Cat_Putih', (234, 236, 239), rough=.24, coat=1., coat_rough=.03); mm('Cat_Hitam', (13, 14, 16), rough=.24, coat=1., coat_rough=.03)
    mm('Cat_Hijau', (112, 196, 22), rough=.24, coat=1., coat_rough=.03); mm('Titanium_Gelap', (92, 88, 84), rough=.42, metal=.9)
    mm('Karbon', (24, 25, 27), rough=.34, metal=.05, coat=.9, coat_rough=.05, img='karbon_d.png', nrm='karbon_n.png', nrm_str=.35)
    mm('Karbon_Doff', (24, 25, 27), rough=.52, metal=.05, coat=.15, coat_rough=.3, img='karbon_d.png', nrm='karbon_n.png', nrm_str=.35)
    mm('Hitam', (15, 16, 18), rough=.5); mm('Hitam_Kilap', (9, 10, 12), rough=.12, coat=.8); mm('Gelap', (5, 5, 6), rough=.95); mm('Karet', (17, 17, 18), rough=.82)
    mm('Sarang', (30, 31, 33), rough=.5, metal=.3, img='sarang.png', alpha_tex=True, twosided=True)
    mm('Kaca_Depan', (18, 24, 28), rough=.015, alpha=.22, twosided=True); mm('Kaca', (10, 12, 15), rough=.015, alpha=.42, twosided=True); mm('Pinggir_Kaca', (9, 10, 11), rough=.42)
    mm('Lensa', (225, 232, 238), rough=.015, alpha=.08, coat=.3, twosided=True); mm('Lensa_Merah', (150, 8, 16), rough=.03, alpha=.62, coat=.6, twosided=True)
    mm('Rumah_Lampu', (7, 8, 9), rough=.42); mm('Reflektor', (205, 210, 216), rough=.12, metal=1.); mm('LED', (245, 248, 255), rough=.2, emit=5., emit_col=(236, 244, 255)); mm('LED_Merah', (235, 16, 22), rough=.2, emit=3.4, emit_col=(255, 18, 24)); mm('LED_Redup', (190, 200, 212), rough=.18, coat=.5)
    mm('Aluminium', (182, 186, 192), rough=.28, metal=.95); mm('Baja', (120, 124, 130), rough=.38, metal=.9); mm('Titanium', (168, 148, 118), rough=.24, metal=1.); mm('Emas', (190, 146, 62), rough=.3, metal=1.); mm('Krom', (225, 228, 232), rough=.07, metal=1.)
    mm('Velg', (15, 16, 18), rough=.3, metal=.55, coat=.5, coat_rough=.12); mm('Ban', (19, 19, 20), rough=.84); mm('Ban_Sisi', (22, 22, 23), rough=.74, img='ban.png'); mm('Rotor', (116, 118, 124), rough=.34, metal=.9); mm('Kaliper', (26, 28, 32), rough=.3, metal=.5, coat=.4)
    mm('Merah', (206, 22, 34), rough=.42, coat=.3); mm('Biru', (22, 136, 205), rough=.4, coat=.3); mm('Kuning', (240, 196, 24), rough=.4); mm('Kain', (34, 36, 41), rough=.9); mm('Pipa', (224, 226, 229), rough=.4, coat=.3); mm('Putih', (236, 237, 239), rough=.35, coat=.5)
    for n in ('emblem', 'nama', 'mobil', 'nomor'): mm('T_'+n, (255, 255, 255), rough=.26, coat=.8, img=n+'.png', alpha_tex=True)
    mm('T_spanduk', (255, 255, 255), rough=.26, img='spanduk.png', twosided=True); mm('T_layar', (255, 255, 255), rough=.2, img='layar.png', emit=1.6)
