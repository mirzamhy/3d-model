"""Bahan tambahan v2 + penyetelan warna."""
from .common import make_mat, STATE
def siapkan():
    make_mat('Paint_MatteWhite', (214, 213, 207), rough=.40, coat=.10, coat_rough=.22)
    make_mat('Satin_Hitam', (20, 21, 24), rough=.42, metal=.02, coat=.12, coat_rough=.25)
    make_mat('LED_Mata', (255, 248, 232), rough=.25, coat=1., emit=9., emit_col=(255, 246, 228))
    make_mat('Merah_Dalam', (96, 8, 12), rough=.25, coat=.5)
    make_mat('Sein_Bening', (188, 184, 176), rough=.10, coat=1., coat_rough=.02)
    make_mat('Clear_Lens', (24, 27, 31), rough=.015, coat=1., coat_rough=.01, alpha=.10, ior=1.5, spec_ior=.8, twosided=True)
    make_mat('Chrome_Reflector', (232, 235, 240), rough=.16, metal=.88, coat=.6, coat_rough=.03)
    make_mat('Reflektor_Nyala', (232, 235, 240), rough=.14, metal=.85, coat=.6, coat_rough=.03, emit=.30, emit_col=(236, 243, 255))
    make_mat('Baut_Seng', (150, 153, 158), rough=.34, metal=.9)
    make_mat('Ban_Karet', (27, 28, 31), rough=.74)
    make_mat('Cakram_Baja', (176, 179, 184), rough=.24, metal=1.)
    make_mat('Wheel_BurntTitanium', (88, 74, 58), rough=.40, metal=.78, coat=.25, coat_rough=.12)
    from .common import load_img, make_mat as mm
    def bsdf(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    m = mm('Meter', (30, 32, 36), rough=.34, metal=.25, img='meter.png')
    if not STATE['CLAY']:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = load_img('meter_nyala.png', 'sRGB'); m.node_tree.links.new(t.outputs['Color'], bsdf(m).inputs['Emission Color']); bsdf(m).inputs['Emission Strength'].default_value = .85
    mm('Kaca_Meter', (16, 18, 22), rough=.03, coat=.0, coat_rough=.02, alpha=.06, ior=1.5, spec_ior=.45, twosided=True)
    mm('Kunci_Muka', (24, 25, 28), rough=.45, img='kunci.png'); mm('Ikon', (235, 238, 242), rough=.4, img='ikon.png', alpha_tex=True, twosided=True)
    mm('Hitam_Kilap', (13, 14, 16), rough=.26, coat=.35, coat_rough=.16); mm('Mika_Tepi', (176, 182, 192), rough=.12, coat=1., alpha=.45, twosided=True); mm('Lambang_Abu', (54, 57, 62), rough=.38, metal=.35, coat=.4)
    mm('Saklar_Doff', (26, 27, 30), rough=.46, coat=.06, coat_rough=.4); mm('Klakson_Abu', (122, 122, 119), rough=.40); mm('Celah', (4, 4, 5), rough=.92); mm('Karet_Grip', (15, 16, 18), rough=.44, nrm='grip_n.png', nrm_str=1.)
    mm('Ikon_Gelap', (14, 14, 16), rough=.5, img='ikon_klakson.png', alpha_tex=True, twosided=True)
    mm('Tombol_Abu', (92, 95, 100), rough=.45); mm('Cat_Putih', (232, 234, 238), rough=.4)
    mm('Lencana', (60, 62, 68), rough=.3, metal=.4, img='lencana.png', alpha_tex=True, twosided=True)
