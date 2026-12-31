"""Panel kulit bodi Class-A 1990 BMW M3 Sport Evolution (E30 / Evo III).
Semua panel bersebelahan memakai garis tepi identik dari parts/bentuk.py dengan celah 1,8 mm & lipatan pelat 12 mm.
Pintu kiri/kanan & tutup bagasi dibangun sebagai objek berengsel terpisah agar bisa dibuka.
Revisi lengkungan Class-A: sudut bumper depan/belakang membulat mulus, lipatan bawah kontinu depan-belakang,
tutup bagasi & bahu quarter bebas bullseye/gelombang, slot intake tengah 0% V-notch, & lengkung roda konsentris."""
import os, math
import numpy as np
import bmesh
from mathutils import Matrix, Vector
from .bentuk import *
from .kulit import kulit
from .alat import bulat as _bl, _luas
from . import common
from .common import B, B_pt, HALF_WB, kosong, new_obj, add_box, add_grid_surface

KW = dict(h=float(os.environ.get('M3_H', '0.022')), r=0.0020, celah=0.0018, sisip=0.012)

def sf(F, x, s, z):
    """Jatuhkan titik (x, s, z) tepat ke permukaan medan panel F['M'] (hasil akurat ~0.1 mm)."""
    M = F['M']
    q = np.array([[x, s, z]], float) @ M.R.T
    return M.X(q[:, :2])[0]

def lubangi(F, nama, P3, r=0.005, n=4):
    """Buat bukaan berlubang sungguhan (tanpa boolean!) pada medan panel F['M'] dengan sudut membulat & tepi lipat."""
    M = F['M']
    q = [tuple(p) for p in M.ke(np.asarray(P3, float))]
    q = q if _luas(q) > 0 else q[::-1]
    q = _bl(q, r, n) if r else q
    L = M.X(np.array(q))
    L = np.vstack([L, L[:1]])
    m = len(L) // 2
    F.setdefault('lubang', []).append([L[:m + 1], L[m:]])
    return L

def _simetris_x0(c, n=None):
    """Paksa tangen kurva melintang (dimulai di x=0) datar di sumbu simetri x=0 agar bebas lekukan V."""
    c = np.asarray(c, float)
    n = n or len(c)
    if abs(c[0, 0]) > 1e-4 or len(c) < 5:
        return c
    idx = np.linspace(0, len(c) - 1, 5).round().astype(int)
    pos = [c[i] for i in idx]
    neg = [np.array([-p[0], p[1], p[2]]) for p in pos[:0:-1]]
    f = lewat(*(neg + pos), n=2 * n - 1)
    h = f[n - 1:].copy()
    h[0, 0] = 0.0
    h[-1] = c[-1]
    return h

def _pecah_tepat(c, target):
    """Pecah polyline c tepat pada titik terdekat di atas c (0.000 mm deviasi antar panel!)."""
    idx = int(np.argmin(np.linalg.norm(c - target, axis=1)))
    idx = max(2, min(len(c) - 3, idx))
    return c[:idx + 1].copy(), c[idx:].copy(), c[idx].copy()

def _pecah_x(c, x_split, n1=32, n2=16):
    """Pecah kurva melintang tepat pada x = x_split (halus tanpa lonjakan)."""
    c = np.asarray(c, float)
    idx = int(np.argmin(np.abs(c[:, 0] - x_split)))
    idx = max(2, min(len(c) - 3, idx))
    return c[:idx + 1].copy(), c[idx:].copy(), c[idx].copy()

# Engsel bukaan (disimpan agar dipakai bersama oleh pintu, kaca pintu, spion, gagang, door card, sayap & emblem!)
ENGSEL = {}

def engsel_siap():
    if 'L' not in ENGSEL or ENGSEL['L'].name not in __import__('bpy').data.objects:
        ENGSEL['L'] = kosong('Engsel_Pintu_L', lokasi=B(-0.785, 0.620, 0.560))
        ENGSEL['R'] = kosong('Engsel_Pintu_R', lokasi=B( 0.785, 0.620, 0.560))
        ENGSEL['B'] = kosong('Engsel_Bagasi',  lokasi=B( 0.000, 2.980, 0.945))
    return ENGSEL

# ================================================================ 0. GARIS SEAM PINTU TERPADU (0.000 mm JOG!)
_pD_top, _pD_rem1, _PD_LIP_S = _pecah_tepat(pintuD, LIP_SD)
_pD_rak, _pD_rem2, _PD_FL    = _pecah_tepat(_pD_rem1, FL_DR)
_pD_mid_l, _pD_bot, _PD_LIP_B = _pecah_tepat(_pD_rem2, LIP_BD)
_pD_mid = np.vstack([_pD_rak[:-1], _pD_mid_l])

_pB_top, _pB_rem1, _PB_LIP_S = _pecah_tepat(pintuB, LIP_SB)
_pB_rak, _pB_rem2, _PB_FL    = _pecah_tepat(_pB_rem1, FL_BF)
_pB_mid_l, _pB_bot, _PB_LIP_B = _pecah_tepat(_pB_rem2, LIP_BB)
_pB_mid = np.vstack([_pB_rak[:-1], _pB_mid_l])

# Re-tarik garis lipatan agar ujungnya mengunci persis ke titik seam pintu (_PD_*, _PB_*)
_lipS_f = tarik(lipatS_f, LIP_SF, _PD_LIP_S, 40)
_lipS_d = lewat(_PD_LIP_S, P(0.812, 1.200, 0.782), _PB_LIP_S, n=40)
_lipS_q = tarik(lipatS_q, _PB_LIP_S, LIP_SR, 48)

_flDA   = tarik(flDA, FL_DF, _PD_FL, 48)
_flBA   = tarik(flBA, _PB_FL, FL_BR, 48)

# Pecah lengkung roda belakang & depan tepat pada ketinggian garis lipatan bawah (kontinuitas lipatB 100%!)
_arkD_r_u, _arkD_r_l, _ARKD_LB = _pecah_tepat(arkD_r, LIP_BF)
_arkB_f_l, _arkB_f_u, _ARKB_LB = _pecah_tepat(arkB_f, LIP_BR)
_lipB_f = lurus(_ARKD_LB, _PD_LIP_B, 16)
_lipB_d = lewat(_PD_LIP_B, P(0.822, 1.200, 0.465), _PB_LIP_B, n=36)
_lipB_q = lewat(_PB_LIP_B, P(0.835, 2.010, 0.475), _ARKB_LB, n=20)

# ================================================================ 1. KAP MESIN (POWERDOME E30 TEGANG & LICIN!)
_kapD_sym = _simetris_x0(kapD, 48)
_kapB_sym = _simetris_x0(kapB, 48)
_kapD_in,  _kapD_out, _K_RF = _pecah_tepat(_kapD_sym, KAP_RF)
_kapB_in,  _kapB_out, _K_RR = _pecah_tepat(_kapB_sym, KAP_RR)

# Lipatan powerdome lurus tegang naik lembut +5.5 mm agar pantulan zebra mengalir datar & tajam seperti D1.jpg
_kapR_naik = tarik(kapR, _K_RF, _K_RR, 48)
_kapR_naik[:, 2] += 0.0055 * np.sin(np.linspace(0.0, np.pi, len(_kapR_naik))) ** 0.90
_kapR_naik[0] = _K_RF; _kapR_naik[-1] = _K_RR

# Titik bantu isi dihitung selaras dengan garis tepi (bebas gelombang S!)
_kt_isi = []
_kl_isi = []
for t_i in (0.25, 0.50, 0.75):
    ic = int(round(t_i * (len(kapC) - 1)))
    ir = int(round(t_i * (len(_kapR_naik) - 1)))
    is_ = int(round(t_i * (len(kapS) - 1)))
    pm_t = 0.5 * (kapC[ic] + _kapR_naik[ir]) + np.array([0.0, 0.0, 0.0020])
    pm_l = 0.5 * (_kapR_naik[ir] + kapS[is_]) + np.array([0.0, 0.0, 0.0025])
    _kt_isi.append(tuple(pm_t))
    _kl_isi.append(tuple(pm_l))

KAP_T = alir([_kapD_in, _kapR_naik, R(_kapB_in), R(kapC)], (0, -0.18, 1.0), _kt_isi, genap=True, halus=1.2e-3, lam=2.8, pagar=0.003)
KAP_L = alir([_kapD_out, kapS, R(_kapB_out), R(_kapR_naik)], (0.14, -0.16, 1.0), _kl_isi, halus=1.4e-3, lam=2.8, pagar=0.003)

def kap():
    kulit('Kap_Mesin', [KAP_T, KAP_L], 'Cat', **KW)

# ================================================================ 1B. PANEL COWL (MENUTUP CELAH KAP -> KACA DEPAN!)
_wsB_sym  = _simetris_x0(wsB, 44)
_cowl_c   = tengah(lurus(KAP_BC, WS_BC, 14))
_spa_cowl = lurus(HD_R, D_FT, 10)
_pa_bot   = lewat(WS_BO, P(0.728, 0.618, 0.892), D_FT, n=10)
_cowl_s   = np.vstack([_spa_cowl[:-1], R(_pa_bot)])

COWL_F = alir([_kapB_sym, _cowl_s, R(_wsB_sym), R(_cowl_c)], (0.0, -0.25, 0.96), [(0.32, 0.52, 0.902)], genap=True, halus=1.2e-3, lam=2.2)

def cowl():
    kulit('Panel_Cowl', [COWL_F], 'Cat', **KW)

# ================================================================ 2. SPATBOR DEPAN + BOX-FLARE DEPAN E30 M3
# Siapkan kurva sudut membulat bumper depan lebih dulu agar SPA_SISI_U & BMD_RAK berbagi tepi 0.000 mm!
_bmDAf_s = _simetris_x0(bmDAf, 44)
_bmDSf_s = _simetris_x0(bmDSf, 44)
_bmDBf_s = _simetris_x0(bmDBf, 44)
_bmd_gr  = _simetris_x0(lewat(KG_BC, P(0.22, -0.706, 0.533), P(0.46, -0.658, 0.532), GR_OB, n=36), 36)

_bmDA_f, _, _BMD_CFA = _pecah_x(_bmDAf_s, 0.675)
_bmDS_f, _, _BMD_CFS = _pecah_x(_bmDSf_s, 0.676)
_bmDB_f, _, _BMD_CFB = _pecah_x(_bmDBf_s, 0.672)

_bmDA_cs, _bmDA_s, _BMD_CSA = _pecah_tepat(bmDAs, P(0.778, -0.505, 0.498))
_bmDS_cs, _bmDS_s, _BMD_CSS = _pecah_tepat(bmDSs, P(0.780, -0.505, 0.440))
_bmDB_cs, _bmDB_s, _BMD_CSB = _pecah_tepat(bmDBs, P(0.774, -0.500, 0.188))

_bmDA_c = lewat(_BMD_CFA, P(0.742, -0.625, 0.505), P(0.768, -0.568, 0.501), _BMD_CSA, n=18)
_bmDS_c = lewat(_BMD_CFS, P(0.746, -0.622, 0.443), P(0.772, -0.565, 0.441), _BMD_CSS, n=18)
_bmDB_c = lewat(_BMD_CFB, P(0.740, -0.616, 0.194), P(0.766, -0.560, 0.191), _BMD_CSB, n=18)
_bmDA_c_f, _bmDA_c_s, _BMD_SPA = _pecah_tepat(_bmDA_c, P(0.746, -0.615, 0.505))
_bmDA_spa = np.vstack([_bmDA_c_s[:-1], _bmDA_s])

_spa_dpn_a = lurus(HD_F, LIP_SF, 8)
_spa_dpn_r = lewat(LIP_SF, P(0.708, -0.588, 0.625), FL_DF, n=12)
_spa_dpn_b = lurus(FL_DF, _BMD_SPA, 10)
_spa_bwh_r = lurus(ARK_DR, SK_TF, 10)

SPA_ATAS = alir(
    [kapS, _spa_cowl, _pD_top, R(_lipS_f), R(_spa_dpn_a)],
    (0.42, -0.05, 0.90),
    [(0.752, 0.05, 0.775)],
    halus=1.4e-3, lam=2.8,
)
SPA_RAK = alir(
    [_lipS_f, _pD_rak, R(_flDA), R(_spa_dpn_r)],
    (0.82, -0.05, 0.56),
    [(0.818, 0.02, 0.722)],
    halus=1.4e-3, lam=2.8, pagar=0.004,
)
# Pisah SPA_SISI pada garis lipatan bawah (_lipB_f) agar lipatan bawah mengalir mulus tanpa tekukan zebra ke pintu!
SPA_SISI_U = alir(
    [_flDA, _pD_mid_l, R(_lipB_f), R(_arkD_r_u), R(arkD_f), R(_bmDA_spa), R(_spa_dpn_b)],
    (1.0, -0.05, 0.05),
    [(0.816, -0.28, 0.615), (0.816, 0.28, 0.618), (0.810, 0.48, 0.575)],
    halus=1.5e-3, lam=3.0, pagar=0.004,
)
SPA_SISI_L = alir(
    [_lipB_f, _pD_bot, R(pintuBw_f), R(_spa_bwh_r), R(_arkD_r_l)],
    (1.0, 0.0, -0.12),
    [(0.802, 0.48, 0.365)],
    halus=1.4e-3, lam=2.8, pagar=0.003,
)

def spatbor():
    kulit('Spatbor_Depan', [SPA_ATAS, SPA_RAK, SPA_SISI_U, SPA_SISI_L], 'Cat', **KW)

# ================================================================ 3. BUMPER DEPAN & VALANCE SPORT EVO (SUDUT MEMBULAT + 5 LUBANG BERSIH!)
_bmd_c_t  = lurus(KG_BC, BMD_AC, 8)
_bmd_c_m  = lurus(BMD_AC, BMD_SC, 10)
_bmd_c_b0 = lurus(BMD_SC, BMD_BC, 18)
_bmd_ark1 = tarik(arkD_f, BMD_AS, BMD_SS, 10)
_bmd_ark2 = tarik(arkD_f, BMD_SS, ARK_DF, 20)
_bmd_sud  = lurus(GR_OB, _BMD_SPA, 10)
_bmd_cf1  = lurus(_BMD_CFA, _BMD_CFS, 10)
_bmd_cf2  = lurus(_BMD_CFS, _BMD_CFB, 18)
_bmd_cs1  = lurus(_BMD_CSA, _BMD_CSS, 10)
_bmd_cs2  = lurus(_BMD_CSS, _BMD_CSB, 18)

# Rak atas bumper depan berbagi tepi persis di _BMD_SPA (pagar=0 -> bebas lekukan V di bawah kidney grille!)
_bmDA_rak = np.vstack([_bmDA_f[:-1], _bmDA_c_f])
BMD_RAK = alir([_bmd_gr, _bmd_sud, R(_bmDA_rak), R(_bmd_c_t)], (0, -0.55, 0.85), [(0.35, -0.74, 0.525)], genap=True, halus=1.2e-3, lam=2.4, pagar=0.0)
BMD_F1  = alir([_bmDA_f, _bmd_cf1, R(_bmDS_f), R(_bmd_c_m)], (0, -1.0, 0.05), [(0.35, -0.774, 0.480)], genap=True, halus=1.4e-3, lam=2.6, pagar=0.0)
BMD_C1  = alir([_bmDA_c, _bmd_cs1, R(_bmDS_c), R(_bmd_cf1)], (0.65, -0.76, 0.02), [(0.752, -0.598, 0.472)], halus=1.2e-3, lam=2.4, pagar=0.0)
BMD_S1  = alir([_bmDA_s, _bmd_ark1, R(_bmDS_s), R(_bmd_cs1)], (0.98, -0.18, 0.0), [(0.790, -0.425, 0.465)], halus=1.4e-3, lam=2.4, pagar=0.0)

# Muka bawah valance depan (BMD_F2): bangun 1 medan mulus tak terganggu, lalu potong menjadi 4 faset ko-permukaan
# (ATAS + STRUT PEMISAH + LUAR + DAGU BAWAH) -> 3 slot intake tengah 100% LURUS BEBAS V-NOTCH + 2 brake duct berlubang!
BMD_F2  = alir([_bmDS_f, _bmd_cf2, R(_bmDB_f), R(_bmd_c_b0)], (0, -1.0, -0.05), [(0.35, -0.768, 0.315)], genap=True, halus=1.8e-3, lam=2.8, pagar=0.0)
_M_bf2  = BMD_F2['M']
def _pbf2(pts):
    arr = _M_bf2.X(_M_bf2.ke(np.asarray(pts, float)))
    for i, p in enumerate(pts):
        if abs(p[0]) < 1e-6:
            arr[i, 0] = 0.0
    return arr

_z_it_t, _z_it_b = 0.298, 0.252
_x_d0, _x_d1, _x_s1 = 0.066, 0.082, 0.214
_p_cf_t = sf(BMD_F2, _BMD_CFS[0], _BMD_CFS[1], _z_it_t)
_p_cf_b = sf(BMD_F2, _BMD_CFB[0], _BMD_CFB[1], _z_it_b)
# Proyeksikan _bmd_cf2 ke _M_bf2 & pakai persis 3 sub-tepi identik pada BMD_F2_* DAN BMD_C2 -> 0.000 mm garis celah sudut!
_bmd_cf2_m = _pbf2(lurus(_BMD_CFS, _BMD_CFB, 18))
_bmd_cf2_m[0], _bmd_cf2_m[-1] = _BMD_CFS, _BMD_CFB
_cf2_t, _cf2_rem, _CF_IT_T = _pecah_tepat(_bmd_cf2_m, _p_cf_t)
_cf2_m, _cf2_b,   _CF_IT_B = _pecah_tepat(_cf2_rem, _p_cf_b)

_h_t0 = _pbf2([(x_, -0.784, _z_it_t) for x_ in np.linspace(0.0, _x_d0, 8)])
_h_td = _pbf2([(x_, -0.784, _z_it_t) for x_ in np.linspace(_x_d0, _x_d1, 4)])
_h_t1 = _pbf2([(x_, -0.783, _z_it_t) for x_ in np.linspace(_x_d1, _x_s1, 10)])
_h_to = _pbf2([(x_, float(np.interp(x_, [0.214, 0.675], [-0.782, _CF_IT_T[1]])), _z_it_t) for x_ in np.linspace(_x_s1, _CF_IT_T[0], 24)])
_h_to[-1] = _CF_IT_T

_h_b0 = _pbf2([(x_, -0.783, _z_it_b) for x_ in np.linspace(0.0, _x_d0, 8)])
_h_bd = _pbf2([(x_, -0.783, _z_it_b) for x_ in np.linspace(_x_d0, _x_d1, 4)])
_h_b1 = _pbf2([(x_, -0.782, _z_it_b) for x_ in np.linspace(_x_d1, _x_s1, 10)])
_h_bo = _pbf2([(x_, float(np.interp(x_, [0.214, 0.675], [-0.781, _CF_IT_B[1]])), _z_it_b) for x_ in np.linspace(_x_s1, _CF_IT_B[0], 24)])
_h_bo[-1] = _CF_IT_B

_v_d0 = _pbf2([(_x_d0, -0.784, z_) for z_ in np.linspace(_z_it_t, _z_it_b, 6)])
_v_d1 = _pbf2([(_x_d1, -0.784, z_) for z_ in np.linspace(_z_it_t, _z_it_b, 6)])
_v_s1 = _pbf2([(_x_s1, -0.782, z_) for z_ in np.linspace(_z_it_t, _z_it_b, 6)])
_v_d0[0], _v_d0[-1] = _h_t0[-1], _h_b0[-1]
_v_d1[0], _v_d1[-1] = _h_td[-1], _h_bd[-1]
_v_s1[0], _v_s1[-1] = _h_t1[-1], _h_b1[-1]

_v_c_t = _pbf2([(0.0, -0.785, z_) for z_ in np.linspace(BMD_SC[2], _z_it_t, 10)])
_v_c_t[0], _v_c_t[-1] = BMD_SC, _h_t0[0]
_v_c_b = _pbf2([(0.0, -0.782, z_) for z_ in np.linspace(_z_it_b, BMD_BC[2], 6)])
_v_c_b[0], _v_c_b[-1] = _h_b0[0], BMD_BC

BMD_F2_TOP = dict(k=[_bmDS_f, _cf2_t, R(_h_to), R(_h_t1), R(_h_td), R(_h_t0), R(_v_c_t)], M=_M_bf2, pagar=0.0)
# Lubang saluran pendingin rem Sport Evo tepat di dalam BMD_F2_TOP (z=0.308..0.372 > 0.298!)
lubangi(BMD_F2_TOP, 'brake_duct', [(0.496, -0.750, 0.308), (0.635, -0.690, 0.308), (0.635, -0.691, 0.372), (0.496, -0.749, 0.370)], r=0.006, n=3)
BMD_F2_DIV = dict(k=[_h_td, _v_d1, R(_h_bd), R(_v_d0)], M=_M_bf2, pagar=0.0)
BMD_F2_OUT = dict(k=[_h_to, _cf2_m, R(_h_bo), R(_v_s1)], M=_M_bf2, pagar=0.0)
BMD_F2_BOT = dict(k=[_h_b0, _h_bd, _h_b1, _h_bo, _cf2_b, R(_bmDB_f), R(_v_c_b)], M=_M_bf2, pagar=0.0)

BMD_C2 = alir([_bmDS_c, _bmd_cs2, R(_bmDB_c), R(_cf2_b), R(_cf2_m), R(_cf2_t)], (0.65, -0.76, -0.02), [(0.748, -0.594, 0.315)], halus=1.4e-3, lam=2.6, pagar=0.0)
BMD_S2 = alir([_bmDS_s, _bmd_ark2, R(_bmDB_s), R(_bmd_cs2)], (0.98, -0.18, -0.02), [(0.786, -0.425, 0.315)], halus=1.6e-3, lam=2.4, pagar=0.0)

def bumper():
    kulit('Bumper_Depan', [BMD_RAK, BMD_F1, BMD_C1, BMD_S1, BMD_F2_TOP, BMD_F2_DIV, BMD_F2_OUT, BMD_F2_BOT, BMD_C2, BMD_S2], 'Cat', **KW)

# ================================================================ 4. PINTU KIRI & KANAN (BERENGSEL, BISA DIBUKA!)
PIN_A = alir([sabuk_d, _pB_top, R(_lipS_d), R(_pD_top)], (1.0, 0.0, 0.25), [(0.802, 1.20, 0.828)], halus=1.4e-3, lam=2.8, pagar=0.004)
PIN_M = alir([_lipS_d, _pB_mid, R(_lipB_d), R(_pD_mid)], (1.0, 0.0, 0.0),  [(0.822, 1.20, 0.625)], halus=1.6e-3, lam=2.8, pagar=0.004)
PIN_B = alir([_lipB_d, _pB_bot, R(pintuBw_d), R(_pD_bot)], (1.0, 0.0, -0.15), [(0.818, 1.20, 0.375)], halus=1.5e-3, lam=2.8, pagar=0.004)

def pintu():
    E = engsel_siap()
    for sd, nm in ((1, 'R'), (-1, 'L')):
        piv = E[nm].location
        lok = Matrix.Translation(-piv)
        kulit(f'Pintu_{nm}', [PIN_A, PIN_M, PIN_B], 'Cat', cermin=False, parent=E[nm], lokal=lok, sisi=sd, **KW)

# ================================================================ 5. SIDE SKIRT AERODINAMIS M3
_rok_dpn = lurus(SK_TF, ARK_DR, 10)
_rok_blk = lurus(SK_TR, ARK_BF, 10)
SKIRT = alir(
    [pintuBw, _rok_blk, R(rok), R(_rok_dpn)],
    (0.95, 0.0, -0.30),
    [(0.814, 1.20, 0.245), (0.832, 1.95, 0.258)],
    halus=1.4e-3, lam=2.8,
)

def rok_samping():
    kulit('Side_Skirt', [SKIRT], 'Cat', **KW)

# ================================================================ 6. ATAP, PILAR A & PILAR C FIBERGLASS M3 (ALUR MULUS!)
def _lengkung_atap(s, u):
    i = np.argsort(atapS[:, 1])
    xe = float(np.interp(s, atapS[i, 1], atapS[i, 0]))
    ze = float(np.interp(s, atapS[i, 1], atapS[i, 2]))
    zc = float(np.interp(s, atapC[:, 1], atapC[:, 2]))
    return (u * xe, s, zc - (zc - ze) * (u ** 2.4))

_wsT_sym = _simetris_x0(wsT, 40)
_rwT_sym = _simetris_x0(rwT, 36)
_ATP_ISI = [_lengkung_atap(s, u) for s in (1.30, 1.65, 2.00, 2.25) for u in (0.35, 0.72)]
# Bahu belakang atap melengkung lembut ke sudut atas kaca belakang (bebas langkah sudut di SL1 & B1!)
_rf_rw = lewat(RF_R, P(0.542, 2.362, 1.308), RW_TO, n=14)

ATAP_F = alir([_wsT_sym, atapS, _rf_rw, R(_rwT_sym), R(atapC)], (0.0, 0.0, 1.0), _ATP_ISI, genap=True, halus=1.4e-3, lam=2.6)

# Pecah kcA_d & kcA_q TEPAT di atas titik kurva aslinya agar 0.000 mm celah dengan Kaca_Pintu & Kaca_Kuarter!
_kcA_pA, _kcA_hd, _KC_AF = _pecah_tepat(kcA_d, P(0.594, 1.150, 1.284))
_kcA_hq, _kcA_pC, _KC_CR = _pecah_tepat(kcA_q, P(0.606, 2.195, 1.286))
_kcA_h  = np.vstack([_kcA_hd[:-1], _kcA_hq])

_pa_top = lurus(WS_TO, _KC_AF, 8)
PILA_F  = alir([pilarA, _pa_top, R(_kcA_pA), R(_pa_bot)], (0.70, -0.45, 0.55), [(0.640, 0.85, 1.095)], halus=1.2e-3, lam=2.4)

_pc_top = lurus(RF_R, _KC_CR, 10)
_pc_bwh = lewat(QW_R, P(0.718, 2.780, 0.942), RW_BO, n=18)
PILC_F  = alir([_rf_rw, pilarC, R(_pc_bwh), R(_kcA_pC), R(_pc_top)], (0.75, 0.35, 0.55), [(0.655, 2.66, 1.125), (0.695, 2.78, 1.030)], halus=1.4e-3, lam=2.6)

HDR_S  = alir([atapS, _pc_top, R(_kcA_h), R(_pa_top)], (0.85, 0.0, 0.52), [(0.588, 1.65, 1.306)], halus=1.0e-3, lam=2.4)

_dek_r = lurus(BAG_TR, BAHU_R, 10)
DEK_S  = alir([_pc_bwh, bagSt, _dek_r, R(bahuB)], (0.35, 0.05, 0.94), [(0.708, 3.18, 0.922)], halus=1.2e-3, lam=2.6)

def atap():
    kulit('Atap_dan_Pilar', [ATAP_F, PILA_F, HDR_S, PILC_F, DEK_S], 'Cat', **KW)

# ================================================================ 7. QUARTER PANEL BELAKANG + BOX-FLARE (BEBAS CEKUNGAN ZEBRA!)
# Siapkan kurva sudut membulat bumper belakang lebih dulu agar QUA_SISI_U & BMB_RAK berbagi tepi 0.000 mm!
_bmBAf_s = _simetris_x0(bmBAf, 40)
_bmBSf_s = _simetris_x0(bmBSf, 40)
_bmBBf_s = _simetris_x0(bmBBf, 40)

_bmBA_f, _, _BMB_CFA = _pecah_x(_bmBAf_s, 0.648)
_bmBS_f, _, _BMB_CFS = _pecah_x(_bmBSf_s, 0.648)
_bmBB_f, _, _BMB_CFB = _pecah_x(_bmBBf_s, 0.645)

_bmBA_cs, _bmBA_s, _BMB_CSA = _pecah_tepat(bmBAs, P(0.764, 3.310, 0.522))
_bmBS_cs, _bmBS_s, _BMB_CSS = _pecah_tepat(bmBSs, P(0.766, 3.310, 0.488))
_bmBB_cs, _bmBB_s, _BMB_CSB = _pecah_tepat(bmBBs, P(0.760, 3.275, 0.272))

_bmBA_c = lewat(_BMB_CFA, P(0.718, 3.452, 0.523), P(0.748, 3.395, 0.523), _BMB_CSA, n=18)
_bmBS_c = lewat(_BMB_CFS, P(0.720, 3.462, 0.490), P(0.750, 3.402, 0.489), _BMB_CSS, n=18)
_bmBB_c = lewat(_BMB_CFB, P(0.718, 3.428, 0.285), P(0.748, 3.368, 0.280), _BMB_CSB, n=18)
_bmBA_c_f, _bmBA_c_s, _BMB_QUA = _pecah_tepat(_bmBA_c, P(0.735, 3.425, 0.523))
_bmBA_qua = np.vstack([_bmBA_c_s[:-1], _bmBA_s])

_q_blk_a = lurus(BAHU_R, TL_OT, 12)
_q_blk_r = lurus(TL_OT, FL_BR, 8)
_q_blk_b = lewat(FL_BR, TL_OB, P(0.748, 3.398, 0.560), _BMB_QUA, n=18)
_arkB_u  = tarik(arkB_r, RA_T, BMB_AS, 20)

QUA_ATAS = alir(
    [sabuk_q, bahuB, _q_blk_a, R(_lipS_q), R(_pB_top)],
    (0.85, 0.05, 0.52),
    [(0.785, 2.45, 0.852), (0.756, 3.15, 0.838)],
    halus=1.4e-3, lam=2.8,
)
QUA_RAK = alir(
    [_lipS_q, _q_blk_r, R(_flBA), R(_pB_rak)],
    (0.85, 0.05, 0.52),
    [(0.834, 2.55, 0.762), (0.798, 3.12, 0.756)],
    halus=1.4e-3, lam=2.8, pagar=0.004,
)
# Pisah QUA_SISI pada _lipB_q (garis lipatan bawah kontinu dari pintu ke lengkung roda belakang -> 0% cekungan zebra!)
QUA_SISI_U = alir(
    [_flBA, _q_blk_b, _bmBA_qua, R(_arkB_u), R(_arkB_f_u), R(_lipB_q), R(_pB_mid_l)],
    (1.0, 0.05, 0.05),
    [(0.836, 2.02, 0.600), (0.836, 2.55, 0.675), (0.816, 3.05, 0.635)],
    halus=1.6e-3, lam=3.0, pagar=0.004,
)
QUA_SISI_L = alir(
    [_lipB_q, R(_arkB_f_l), R(_rok_blk), R(pintuBw_q), R(_pB_bot)],
    (1.0, 0.0, -0.10),
    [(0.835, 2.01, 0.390)],
    halus=1.4e-3, lam=2.8, pagar=0.003,
)

def quarter():
    kulit('Quarter_Belakang', [QUA_ATAS, QUA_RAK, QUA_SISI_U, QUA_SISI_L], 'Cat', **KW)

# ================================================================ 8. TUTUP BAGASI TINGGI M3 (SILKY CLASS-A, 0% BULLSEYE!)
_rwB_sym   = _simetris_x0(rwB, 44)
_bagB_sym  = _simetris_x0(bagB, 40)
_bagBw_sym = _simetris_x0(bagBw, 40)
_bag_in_b, _bagBw_out, _BAG_IN_E = _pecah_tepat(_bagBw_sym, P(0.312, 3.450, 0.552))
_tl_in_v  = lurus(TL_IT, TL_IB, 12)
_bag_in_s = lurus(TL_IB, _BAG_IN_E, 8)

BAG_TOP = alir([_rwB_sym, bagSt, R(_bagB_sym), R(bagCt)], (0.0, 0.12, 1.0), [(0.34, 3.22, 0.950)], genap=True, halus=1.2e-3, lam=2.6)
# Tanpa titik isi menonjol! Semua titik batas cembung monoton -> muka tutup bagasi rata licin 100% bebas bullseye!
BAG_BLK = alir(
    [_bagB_sym, bagSr, R(tlA), _tl_in_v, _bag_in_s, R(_bag_in_b), R(bagCr)],
    (0.0, 1.0, 0.04),
    [(0.35, 3.446, 0.855), (0.55, 3.428, 0.850), (0.16, 3.454, 0.680)],
    genap=True, halus=1.5e-3, lam=3.2, pagar=0.003,
)

def bagasi():
    E = engsel_siap()
    piv = E['B'].location
    lok = Matrix.Translation(-piv)
    kulit('Bagasi', [BAG_TOP, BAG_BLK], 'Cat', parent=E['B'], lokal=lok, **KW)

# ================================================================ 9. PANEL EKOR TETAP & BUMPER BELAKANG (SUDUT MEMBULAT + FLARE LIP!)
_ekor_s = lurus(TL_OB, BAG_BWO, 8)
EKOR_L = alir([tlB, _ekor_s, R(_bagBw_out), R(_bag_in_s)], (0.10, 1.0, 0.0), [(0.54, 3.42, 0.588)], halus=1.0e-3, lam=2.2)

def panel_ekor():
    kulit('Panel_Ekor', [EKOR_L], 'Cat', **KW)

# Valance belakang satu bidang kontinu mulus (tanpa strip sempit 28 mm -> 0% pantulan gerigi!)
_bmBB_f_fl = _bmBB_f.copy(); _bmBB_f_fl[:, 1] += 0.010
_bmBB_c_fl = _bmBB_c.copy(); _bmBB_c_fl[:, 1] += 0.008; _bmBB_c_fl[:, 0] += 0.005
_bmBB_s_fl = _bmBB_s.copy(); _bmBB_s_fl[:, 0] += 0.006
_bmBB_s_fl[-1] = BMB_BS
_bmBB_c_fl[0], _bmBB_c_fl[-1] = _bmBB_f_fl[-1], _bmBB_s_fl[0]

_bmb_c_r  = lurus(BAG_BWC, BMB_AC, 8)
_bmb_c_1  = lurus(BMB_AC, BMB_SC, 8)
_bmb_c_2  = lewat(BMB_SC, P(0.0, 3.470, 0.390), P(0.0, 3.457, 0.320), _bmBB_f_fl[0], n=18)
_bmb_sud  = lurus(BAG_BWO, _BMB_QUA, 8)
_bmb_ark1 = tarik(arkB_r, BMB_AS, BMB_SS, 8)
_bmb_ark2 = tarik(arkB_r, BMB_SS, ARK_BR, 20)

_bmb_cf1  = lurus(_BMB_CFA, _BMB_CFS, 8)
_bmb_cf2  = lewat(_BMB_CFS, P(0.647, 3.462, 0.390), P(0.646, 3.448, 0.320), _bmBB_f_fl[-1], n=18)
_bmb_cs1  = lurus(_BMB_CSA, _BMB_CSS, 8)
_bmb_cs2  = lewat(_BMB_CSS, P(0.763, 3.298, 0.390), P(0.761, 3.284, 0.320), _bmBB_s_fl[0], n=18)

_bmBA_rak = np.vstack([_bmBA_f[:-1], _bmBA_c_f])
BMB_RAK  = alir([_bagBw_sym, _bmb_sud, R(_bmBA_rak), R(_bmb_c_r)], (0.0, 0.35, 0.94), [(0.35, 3.458, 0.540)], genap=True, halus=1.4e-3, lam=3.0, pagar=0.0)
BMB_F1   = alir([_bmBA_f, _bmb_cf1, R(_bmBS_f), R(_bmb_c_1)], (0.0, 1.0, 0.0), [(0.32, 3.476, 0.506)], genap=True, halus=1.2e-3, lam=2.6, pagar=0.0)
BMB_C1   = alir([_bmBA_c, _bmb_cs1, R(_bmBS_c), R(_bmb_cf1)], (0.65, 0.76, 0.0), [(0.734, 3.430, 0.506)], halus=1.2e-3, lam=2.4, pagar=0.0)
BMB_S1   = alir([_bmBA_s, _bmb_ark1, R(_bmBS_s), R(_bmb_cs1)], (0.98, 0.18, 0.0), [(0.790, 3.12, 0.504)], halus=1.2e-3, lam=2.4, pagar=0.0)

BMB_F2   = alir([_bmBS_f, _bmb_cf2, R(_bmBB_f_fl), R(_bmb_c_2)], (0.0, 1.0, -0.02), [(0.32, 3.467, 0.400), (0.32, 3.454, 0.325)], genap=True, halus=1.6e-3, lam=3.0, pagar=0.0)
BMB_C2   = alir([_bmBS_c, _bmb_cs2, R(_bmBB_c_fl), R(_bmb_cf2)], (0.65, 0.76, -0.02), [(0.734, 3.420, 0.390), (0.732, 3.410, 0.320)], halus=1.4e-3, lam=2.8, pagar=0.0)
BMB_S2   = alir([_bmBS_s, _bmb_ark2, R(_bmBB_s_fl), R(_bmb_cs2)], (0.98, 0.18, -0.02), [(0.788, 3.10, 0.390), (0.786, 3.10, 0.315)], halus=1.4e-3, lam=2.8, pagar=0.0)

def bumperb():
    kulit('Bumper_Belakang', [BMB_RAK, BMB_F1, BMB_C1, BMB_S1, BMB_F2, BMB_C2, BMB_S2], 'Cat', **KW)

# ================================================================ 10. KACA DEPAN, BELAKANG, KUARTER & PINTU
_ws_c = tengah(lewat(WS_BC, P(0.0, 0.820, 1.132), WS_TC, n=32))
_rw_c = tengah(lewat(RW_TC, P(0.0, 2.730, 1.148), RW_BC, n=32))
_bp_k = lurus(D_RT, BP_KW, 20)

KACA_D = alir([_wsB_sym, pilarA, R(_wsT_sym), R(_ws_c)], (0.0, -0.62, 0.78), [(0.32, 0.83, 1.128)], genap=True, halus=1.0e-3, lam=2.4)
KACA_B = alir([_rwT_sym, pilarC, R(_rwB_sym), R(_rw_c)], (0.0,  0.60, 0.80), [(0.30, 2.73, 1.142)], genap=True, halus=1.0e-3, lam=2.4)
KACA_P = alir([sabuk_d, _bp_k, R(kcA_d)], (0.92, 0.0, 0.38), [(0.700, 1.38, 1.095)], halus=1.0e-3, lam=2.4)
KACA_Q = alir([sabuk_q, R(kcA_q), R(_bp_k)], (0.92, 0.0, 0.38), [(0.700, 2.18, 1.095)], halus=1.0e-3, lam=2.4)

def kaca():
    E = engsel_siap()
    kw_k = dict(h=0.032, r=0.0010, celah=0.0010, sisip=0.005)
    kulit('Kaca_Depan',    [KACA_D], 'Kaca_Depan', **kw_k)
    kulit('Kaca_Belakang', [KACA_B], 'Kaca',       **kw_k)
    kulit('Kaca_Kuarter',  [KACA_Q], 'Kaca',       **kw_k)
    for sd, nm in ((1, 'R'), (-1, 'L')):
        piv = E[nm].location
        lok = Matrix.Translation(-piv)
        kulit(f'Kaca_Pintu_{nm}', [KACA_P], 'Kaca', cermin=False, parent=E[nm], lokal=lok, sisi=sd, **kw_k)

# ================================================================ 11. RANGKA GELAP & SPAKBOR DALAM (0% MENGGANTUNG DI BAWAH ARCH!)
def rangka_dalam():
    bm = bmesh.new()
    add_box(bm, B(0.0, 1.28, 0.215), (1.36, 1.84, 0.035))
    add_box(bm, B(0.0, -0.10, 0.235), (0.94, 0.96, 0.035))
    add_box(bm, B(0.0, -0.54, 0.44), (1.28, 0.08, 0.44))
    add_box(bm, B(0.0, 0.45, 0.54), (1.32, 0.06, 0.58))
    add_box(bm, B(0.0, 2.62, 0.58), (0.96, 0.06, 0.56))
    add_box(bm, B(0.0, 2.62, 0.305), (0.96, 0.72, 0.035))
    add_box(bm, B(0.0, 3.12, 0.335), (1.26, 0.44, 0.035))
    for sx in (-1.0, 1.0):
        add_box(bm, B(sx * 0.68, 3.12, 0.55), (0.04, 0.42, 0.44))
    # Lengkungan spakbor dalam berhenti rapih pada z>=0.22 (ang=-8..188 deg -> 0% lidah hitam menggantung di bawah arch!)
    for s_hub, r_w, x_in, x_out in ((0.0, 0.336, 0.470, 0.778), (2.565, 0.332, 0.480, 0.802)):
        for sx in (-1.0, 1.0):
            ang = np.linspace(math.radians(-6), math.radians(186), 32)
            g = []
            for x_off in (x_in, x_out):
                row = [B(sx * x_off, s_hub - r_w * math.cos(a), 0.297 + r_w * math.sin(a)) for a in ang]
                g.append(row)
            add_grid_surface(bm, g, outward_ref=Vector((0, 0, -1)))
            pts_in = [B(sx * x_in, s_hub - r_w * math.cos(a), 0.297 + r_w * math.sin(a)) for a in ang]
            vs = [bm.verts.new(p) for p in pts_in]
            try:
                bm.faces.new(vs if sx > 0 else vs[::-1])
            except ValueError:
                pass
    # Penutup kolong pojok aman DI DALAM kulit bumper
    for sx in (-1.0, 1.0):
        add_box(bm, B(sx * 0.55, -0.42, 0.255), (0.20, 0.20, 0.14))
        add_box(bm, B(sx * 0.60, 3.04, 0.335), (0.22, 0.26, 0.16))
    new_obj('Rangka_Dalam', bm, 'Gelap', sharp_angle=45.0)
