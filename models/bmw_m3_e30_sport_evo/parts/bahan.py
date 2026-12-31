"""Bahan PBR 1990 BMW M3 Sport Evolution (E30 / Evo III) — Brilliant Red (308), Shadowline, Nappa Black & Red Seatbelts."""
from pathlib import Path
from .common import make_mat as mm, TEX

def siapkan():
    # Pastikan tekstur PNG prosedural sudah tersedia
    if not (TEX / 'plat_depan.png').exists():
        try:
            from . import textures
            textures.siapkan()
        except Exception:
            pass

    # Cat bodi utama: BMW Brilliant Red 308 (solid glossy automotive lacquer with deep clearcoat)
    mm('Cat', (198, 22, 16), rough=0.14, metal=0.04, coat=1.0, coat_rough=0.025)
    mm('Cat_Dalam', (148, 16, 12), rough=0.32, metal=0.02, coat=0.45, coat_rough=0.08)

    # Trim luar Shadowline, karet, plastik hitam
    mm('Hitam', (18, 19, 21), rough=0.48)                          # plastik matte grille / bumper rub strip / flap
    mm('Hitam_Satin', (22, 23, 25), rough=0.34, coat=0.25)         # Shadowline window trim, B-pillar, splitter
    mm('Hitam_Kilap', (10, 11, 13), rough=0.10, coat=0.85)         # bingkai kaca / glossy trim
    mm('Karet', (16, 17, 18), rough=0.80)                          # seal karet kaca, wiper, bumper strip
    mm('Gelap', (6, 6, 7), rough=0.95)                             # rongga gelap, wheel well, kolong

    # Kaca & lensa lampu
    mm('Kaca_Depan', (18, 28, 30), rough=0.015, alpha=0.20, coat=0.6, twosided=True)
    mm('Kaca', (14, 22, 24), rough=0.015, alpha=0.26, coat=0.6, twosided=True)
    mm('Frit', (8, 9, 10), rough=0.35)
    mm('Lensa_Bening', (232, 238, 242), rough=0.02, alpha=0.16, coat=0.8, twosided=True)
    mm('Lensa_Sein', (218, 105, 8), rough=0.06, alpha=0.68, coat=0.8, twosided=True)
    mm('Lensa_Merah', (155, 12, 10), rough=0.04, alpha=0.64, coat=0.85, twosided=True)
    mm('Lensa_Mundur', (225, 228, 232), rough=0.08, alpha=0.52, coat=0.7, twosided=True)
    mm('Rumah_Lampu', (10, 11, 12), rough=0.40)
    mm('Reflektor', (224, 228, 234), rough=0.05, metal=1.0)
    mm('Bohlam', (198, 206, 214), rough=0.08, metal=0.65, coat=0.9)  # siang hari lampu mati, optik kaca proyektor jernih!
    mm('Defrost', (72, 42, 24), rough=0.55)                          # garis tembaga pemanas kaca belakang E30

    # Logam, krom kidney grille, knalpot, velg Style 5 Nogaro Silver & rem
    mm('Krom', (228, 232, 236), rough=0.06, metal=1.0)
    mm('Aluminium', (214, 218, 224), rough=0.14, metal=0.96)         # polished outer rim lip Style 5
    mm('Nogaro', (126, 130, 140), rough=0.22, metal=0.86, coat=0.48, coat_rough=0.10)  # Nogaro Silver basketweave center
    mm('Knalpot', (78, 80, 86), rough=0.20, metal=0.94)            # dark-chrome Sport Evo exhaust tips
    mm('Baja', (120, 124, 130), rough=0.38, metal=0.90)
    mm('Rotor', (148, 150, 154), rough=0.30, metal=0.92)
    mm('Kaliper', (52, 54, 58), rough=0.36, metal=0.55)
    mm('Ban', (20, 20, 22), rough=0.84)
    mm('Ban_Sisi', (24, 24, 26), rough=0.74)

    # Interior Sport Evolution: kulit Nappa hitam, suede Alcantara abu gelap, sabuk MERAH khas Evo III!
    mm('Kulit_Hitam', (24, 25, 28), rough=0.46, coat=0.14, coat_rough=0.35)
    mm('Suede', (42, 44, 48), rough=0.88)                          # setir M-Tech II, tuas gigi, rem tangan
    mm('Dasbor', (28, 29, 32), rough=0.60)
    mm('Karpet', (56, 58, 62), rough=0.94)                         # karpet abu gelap E30 M3
    mm('Plafon', (40, 42, 45), rough=0.90)                         # headliner charcoal
    mm('Sabuk_Merah', (208, 28, 20), rough=0.72)                   # signature Sport Evolution red seatbelts!
    mm('Plakat', (198, 202, 208), rough=0.25, metal=0.88)

    # Warna emblem M tricolor & BMW roundel
    mm('M_BiruMuda', (42, 154, 218), rough=0.22, coat=0.6)
    mm('M_BiruTua', (22, 46, 126), rough=0.22, coat=0.6)
    mm('M_Merah', (214, 28, 28), rough=0.22, coat=0.6)
    mm('Putih', (236, 238, 240), rough=0.22, coat=0.6)
    mm('Kaca_Spion', (215, 222, 228), rough=0.02, metal=1.0)

    # Tekstur ber-UV (pelat nomor, emblem BMW, kluster VDO, plakat Sport Evo, radio/OBC)
    def tex_opt(fname):
        return fname if (TEX / fname).exists() else None
    mm('Plat_Depan',    (235, 235, 235), rough=0.28, coat=0.45, img=tex_opt('plat_depan.png'))
    mm('Plat_Belakang', (235, 235, 235), rough=0.28, coat=0.45, img=tex_opt('plat_belakang.png'))
    mm('Emblem_BMW',    (235, 235, 235), rough=0.14, coat=0.90, img=tex_opt('emblem_bmw.png'))
    mm('Kluster',       (220, 220, 220), rough=0.35, emit=0.35, img=tex_opt('cluster.png'))
    mm('Plakat_Evo',    (220, 222, 226), rough=0.26, metal=0.78, img=tex_opt('plakat_evo.png'))
    mm('Radio_OBC',     (210, 210, 210), rough=0.42, emit=0.18, img=tex_opt('radio_obc.png'))
    mm('Badge_M3',      (235, 235, 235), rough=0.20, coat=0.75, img=tex_opt('badge_m3.png'))
    mm('Badge_M3_B',    (235, 235, 235), rough=0.18, coat=0.80, img=tex_opt('badge_m3_b.png'), alpha_tex=True)
    mm('Shifter_Cap',   (230, 230, 230), rough=0.16, coat=0.85, img=tex_opt('shifter_dogleg.png'))
