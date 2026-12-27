"""Lampu belakang membungkus sudut bodi: tepi 3D dari titik ukur dan garis samping LAMA/LAMB, isi dari foto P5 dan P7."""
from .bentuk import *
from .bentuk import U_
from .kulit import Miring
from .tempel import *
from .alat import _luas, _geser
u = U_; _n = np.array([.66, .74, .12]); _n /= np.linalg.norm(_n)
_la = LAMA[LAMA[:, 1].argsort()]; _lb = LAMB[LAMB[:, 1].argsort()]
TEPI = np.vstack([_la, [u['L1']], [(.594, 3.740, 1.36)], [u['L11']], [(.589, 3.797, 1.23)], [u['L10']], [u['L9']], [u['L8']], [(.643, 3.820, 1.02)], [u['L7']], [u['L6']], [(.722, 3.816, 1.03)], _lb[::-1]])
_c = np.r_[True, np.linalg.norm(np.diff(TEPI, axis=0), axis=1) > .002]; TEPI = TEPI[_c]
MLB = Miring(_n, np.vstack([TEPI[::2], [(.755, 3.768, 1.309), (.735, 3.70, 1.38), (.665, 3.735, 1.38), (.67, 3.80, 1.22), (.70, 3.808, 1.17), (.768, 3.60, 1.30), (.785, 3.50, 1.28)]]), halus=1e-4)
def semua():
    T = Tp(MLB, 'P5'); S = Tp(MLB, 'P7'); L = [tuple(p) for p in MLB.ke(TEPI)]; L = L if _luas(L) > 0 else L[::-1]; W_ = lambda d: [tuple(p) for p in _geser(L, d)]; sL = np.array([p[1] for p in MLB.X(np.array(L))]); dv = .0045+.0125*np.clip((3.74-sL)/.06, 0, 1); g8, g17 = np.array(_geser(L, .008)), np.array(_geser(L, .017)); JD = [tuple(p) for p in g8+(g17-g8)*((dv-.008)/.009)[:, None]]; c = lambda n, t, uv, m, a, b, **k: cetak('Lampu_Belakang_'+n, t, uv, m, a, b, h=.02, **k)
    c('Flens', T, W_(-.010), 'Plastik_Halus', -.030, -.0075, rt=.001, ab=True, lubang=[W_(.004)]); c('Rumah', T, L, 'Gelap', -.050, -.044, rt=0, ab=True); c('Bibir', T, W_(-.0050), 'Hitam_Kilap', -.045, .0004, rt=.002, ab=True, lubang=[JD]); c('Alas', T, W_(.008), 'Merah_Gelap', -.044, -.026, rt=.001, ab=True); c('Lensa', T, [tuple(p) for p in np.array(JD)*.0+np.array(JD)], 'Lensa_Merah', -.0045, 0, rt=.0015, ab=True)
    # pemandu cahaya merah bersarang (dari belakang)
    for i, (uv, w, n) in enumerate((('848,346 812,347.5 795,364 772,404 848,404', .0085, -.010), ('846,357 822,358 808,369 791,395', .0060, -.012), ('848,424 777,424 788,455 802,500 803,628 815,631', .0085, -.010), ('797,431 811,470 819,500 820,612', .0055, -.013))): lis(f'Lampu_Belakang_Pemandu_{i+1}', T, uv, w, 'LED_Merah', -.030, n, rt=.0025)
    c('Palang', T, '768,408.5 850,408.5 850,416.5 768,416.5', 'Hitam_Kilap', -.030, -.007, rt=.0015)
    # kotak bening mundur/sein dengan rusuk
    for i, (uv, v0, v1, f) in enumerate((('823,371 842,368 841.5,393 808,393', 370, 393, lambda v: (823-(v-371)*.68, 841)), ('803,432 842,432 842,492 834,497 820,497', 433, 496, lambda v: (803.5+(v-432)*.27, 841)))):
        c(f'Bening_{i+1}', T, uv, 'Reflektor', -.030, -.014, rt=.002, sr=.002)
        for j, v in enumerate(np.arange(v0+2.5, v1-1, 4.4)): a, b = f(v); lis(f'Lampu_Belakang_Rusuk_{i+1}_{j+1}', T, f'{a+1.5},{v} {b-1},{v}', .0036, 'Lampu_Susu', -.018, -.0105, rt=.0014)
    # sisi samping: dua bidang merah terang dari P7
    c('Samping_Atas', S, '2146,443 2246,389 2256,389 2246,429 2160,443', 'Merah_Samping', -.030, -.011, rt=.003, sr=.002); c('Samping_Bawah', S, '2150,448 2246,433 2262,430 2283,474 2262,470 2190,460', 'Merah_Samping', -.030, -.009, rt=.003, sr=.002)
    for i, (a, b) in enumerate((('2158,441 2248,398', .0014), ('2166,441.5 2247,408', .0014), ('2176,441 2246,418', .0014), ('2168,452 2262,444', .0014), ('2185,456 2268,453', .0014))): lis(f'Lampu_Belakang_Alur_{i+1}', S, a, b, 'LED_Merah', -.014, -.0078, rt=.0005)
