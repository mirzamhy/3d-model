"""Bahan NMAX Turbo (biru-abu doff, pelek perunggu)."""
from .common import make_mat as mm, STATE
def siapkan():
    mm('Cor_Hitam', (32, 33, 36), rough=.46, metal=.45, coat=.15, coat_rough=.3); mm('Perunggu', (150, 100, 56), rough=.26, metal=.9, coat=.4, coat_rough=.1); mm('Knalpot_Hitam', (24, 25, 27), rough=.50, metal=.35); mm('Cat_Gelap', (36, 38, 41), rough=.46, metal=.2, coat=.12, coat_rough=.35); mm('Hitam_Lubang', (4, 4, 5), rough=1., spec_ior=.1); mm('Emblem_NMAX', rough=.28, metal=.6, img='nmax.png', alpha_tex=True); mm('Emblem_Turbo', rough=.3, metal=.5, img='techmax.png', alpha_tex=True); mm('Emblem_YECVT', rough=.35, metal=.4, img='yecvt.png', alpha_tex=True); mm('Kaliper', (24, 25, 28), rough=.36, metal=.35, coat=.3, coat_rough=.2); mm('Layar', rough=.12, coat=.6, img='layar.png', emit=.9, emit_col=(255, 255, 255)); mm('Ikon', rough=.4, img='ikon.png', alpha_tex=True)
    mm('Plastik_Kulit', (26, 27, 30), rough=.60, nrm='kulit_n.png', nrm_str=.35); mm('Teks_FUEL', rough=.4, img='fuel.png', alpha_tex=True); mm('Teks_SEAT', rough=.4, img='seat.png', alpha_tex=True); mm('Abu_Lis', (92, 96, 102), rough=.40, metal=.55, coat=.2, coat_rough=.3); 
    mm("Cat", (112, 126, 138), rough=.40, metal=.45, coat=.30, coat_rough=.28); mm("Cat_Samping", (58, 62, 67), rough=.42, metal=.35, coat=.2, coat_rough=.3)
    mm('Plastik', (27, 28, 31), rough=.58, metal=.02); mm('Satin_Hitam', (20, 21, 24), rough=.42, coat=.12, coat_rough=.25); mm('Hitam_Kilap', (12, 13, 15), rough=.16, coat=.8, coat_rough=.05)
    mm('Kaca_Lampu', (120, 128, 136), rough=.02, coat=1., coat_rough=.01, alpha=.08, ior=1.5, spec_ior=.7, twosided=True)
    mm('Cincin_LED', (250, 252, 255), rough=.25, emit=1.6, emit_col=(236, 244, 255)); mm('LED_Mata', (255, 252, 244), rough=.2, emit=5., emit_col=(255, 250, 240)); 
    mm('Krom', (228, 231, 236), rough=.10, metal=1.); mm('Reflektor', (230, 233, 238), rough=.16, metal=.9); mm('Kaca_Bening', (225, 230, 235), rough=.02, coat=1., alpha=.22, ior=1.5, twosided=True)
    mm('Benang', (196, 152, 84), rough=.7); mm('Jok_Hitam', (22, 23, 25), rough=.62, nrm='jok_n.png', nrm_str=.55); mm('Karet', (18, 19, 21), rough=.72); mm('Perak', (190, 193, 198), rough=.30, metal=.85); mm('Baut_Seng', (160, 163, 168), rough=.32, metal=.9)
    mm('Lantai_Karet', (20, 21, 23), rough=.74, spec_ior=.35, nrm='lantai_n.png', nrm_str=1.)
    for n, f, r in (('Stiker_Peringatan', 'peringatan.png', .35), ('Kunci_Muka', 'kunci.png', .4), ): mm(n, rough=r, img=f, alpha_tex=True)
    mm('Grip', (18, 19, 21), rough=.62, nrm='grip_n.png', nrm_str=1.); mm('Cermin', (215, 222, 230), rough=.03, metal=1.); mm('Meter', rough=.35, img='meter.png', emit=.55, emit_col=(255, 255, 255)); 
    mm('Kaca_Asap', (10, 11, 13), rough=.04, coat=1., coat_rough=.02, alpha=.64, twosided=True)
    mm('Ban_Karet', (17, 18, 19), rough=.80); mm('Ban_F', rough=.78, img='ban_f.png', nrm='ban_f_n.png', nrm_str=.9); mm('Ban_R', rough=.78, img='ban_r.png', nrm='ban_r_n.png', nrm_str=.9); mm('Pelek', (134, 92, 56), rough=.34, metal=.82, coat=.35, coat_rough=.2); mm('Pegas_Hitam', (16, 17, 19), rough=.28, coat=.5); mm('Cakram', (150, 152, 156), rough=.30, metal=1.); mm('Alu_Cor', (158, 160, 164), rough=.46, metal=.85); 
    mm('Alu_CVT', (172, 174, 178), rough=.42, metal=.72, coat=.15, coat_rough=.3); mm('Gelap', (10, 10, 11), rough=.8)
    mm('Reflektor_Merah', (170, 10, 16), rough=.12, coat=1., emit=.08, emit_col=(200, 10, 14))
    mm('Kaca_Susu', (232, 234, 238), rough=.30, coat=.4, alpha=.62, twosided=True)
    mm('Merah_Rusuk', (190, 14, 20), rough=.25, coat=.5, emit=.30, emit_col=(230, 16, 20), nrm='rusuk_n.png', nrm_str=.8); mm('Reflektor_Rusuk', (230, 233, 238), rough=.16, metal=.9, nrm='rusuk_n.png', nrm_str=.8)
    mm('Kaca_Sein', (255, 196, 128), rough=.04, coat=1., alpha=.26, twosided=True)
    mm('Abu_Lampu', (96, 100, 106), rough=.28, metal=.55, coat=.4); mm('Krom_Gelap', (120, 124, 130), rough=.18, metal=.9); mm('Baut_Hitam', (30, 31, 34), rough=.30, metal=.6); mm('Kaca_Proyektor', (58, 66, 78), rough=.02, coat=1., coat_rough=.01, alpha=.46, ior=1.5, twosided=True)
    mm('Merah_Gelap', (52, 5, 8), rough=.35, coat=.4); mm('Kaca_Rem', (70, 24, 28), rough=.02, coat=1., coat_rough=.01, alpha=.30, twosided=True)
    mm('Reflektor_Jingga', (255, 112, 12), rough=.14, coat=1., emit=.12, emit_col=(255, 110, 10), nrm='wajik_n.png', nrm_str=.4)
