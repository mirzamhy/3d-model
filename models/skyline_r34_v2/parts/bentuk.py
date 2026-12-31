"""Sumber tunggal geometri Class-A Nissan Skyline GT-R (BNR34 V-Spec).
Seluruh koordinat kunci (|x|, s, z) diturunkan langsung dari 36 landmark BA (median 3.40 px)
dan kurva terukur data/garis.json agar panel bersebelahan berbagi garis tepi identik (celah rapat)."""
import math
import numpy as np
from .dasar import KURVA, UKUR, halusi
from .common import WB

# ================================================================ 1. KONSTANTA LANDMARK TERUKUR
HUB_F = np.array([0.805, 0.000, 0.320])      # Pusat hub roda depan (track 1.480 m)
HUB_R = np.array([0.810, WB,    0.320])      # Pusat hub roda belakang (track 1.490 m)
ARCH_F_R = 0.352                             # Jari-jari lubang spatbor depan
ARCH_R_R = 0.355                             # Jari-jari lubang spatbor belakang

def _rapi_ujung(A, p0, p1):
    P = np.array(A, float).copy()
    t = np.linspace(0.0, 1.0, len(P))[:, None]
    P += (np.array(p0, float) - P[0]) * (1.0 - t) + (np.array(p1, float) - P[-1]) * t
    return P

def interp_curve(pts, n=24):
    """Interpolasi halus kurva 3D ke n titik berjarak busur merata."""
    P = np.asarray(pts, float)
    if len(P) <= 2:
        t = np.linspace(0.0, 1.0, n)[:, None]
        return P[0] * (1.0 - t) + P[-1] * t
    return halusi(P, n)

def _sm(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

# ================================================================ 2. KURVA KAP MESIN (TERVERIFIKASI 6 FOTO)
def kurva_kap():
    dg = KURVA['kapDg'].copy()
    ks = KURVA['kapS'].copy()
    kb = KURVA['kapB'].copy()
    i_dg = int(np.argmax(dg[:, 0]))
    dg = dg[:max(4, i_dg + 1)]
    dg[0, 0] = 0.0

    p_dc = np.array([0.0, float(dg[0, 1]), float(dg[0, 2]) - 0.010])
    p_dl = np.array([0.408, -0.880, 0.646])
    p_ds = np.array([float(ks[0, 0]), float(ks[0, 1]), float(ks[0, 2]) + 0.004])
    p_bs = 0.5 * (ks[-1] + kb[-1])
    p_bc = np.array([0.0, float(kb[0, 1]), float(kb[0, 2])])

    t_dg = np.linspace(0.0, 1.0, 16)
    kapDg = np.c_[
        p_dc[0] + (p_dl[0] - p_dc[0]) * t_dg,
        p_dc[1] + (p_dl[1] - p_dc[1]) * (t_dg ** 1.8),
        p_dc[2] + (p_dl[2] - p_dc[2]) * (t_dg ** 1.6),
    ]
    t_dl = np.linspace(0.0, 1.0, 16)
    kapDl = np.c_[
        p_dl[0] + (p_ds[0] - p_dl[0]) * t_dl,
        p_dl[1] + (p_ds[1] - p_dl[1]) * (0.75 * t_dl + 0.25 * t_dl ** 2),
        p_dl[2] + (p_ds[2] - p_dl[2]) * (1.25 * t_dl - 0.25 * t_dl ** 2),
    ]
    kapS = _rapi_ujung(halusi(ks, 28), p_ds, p_bs)
    kapB = _rapi_ujung(halusi(kb, 24), p_bc, p_bs)

    t = np.linspace(0.0, 1.0, 24)
    s_c = p_dc[1] + (p_bc[1] - p_dc[1]) * t
    ts = (kapS[:, 1] - kapS[0, 1]) / max(kapS[-1, 1] - kapS[0, 1], 1e-6)
    camber_s = kapS[:, 2] - (kapS[0, 2] + (kapS[-1, 2] - kapS[0, 2]) * ts)
    camber_at_t = np.interp(t, ts, camber_s)
    z_lin = p_dc[2] + (p_bc[2] - p_dc[2]) * t
    crown = 0.015 * np.sin(np.pi * t) ** 0.9
    kapC = np.c_[np.zeros_like(t), s_c, z_lin + camber_at_t + crown]

    x_k = p_dl[0] + (0.45 - p_dl[0]) * t
    s_k = p_dl[1] + (np.interp(0.45, kapB[:, 0], kapB[:, 1]) - p_dl[1]) * t
    z_b_k = float(np.interp(0.45, kapB[:, 0], kapB[:, 2]))
    z_k = p_dl[2] + (z_b_k - p_dl[2]) * t + camber_at_t * 0.95 + 0.010 * np.sin(np.pi * t) ** 0.9
    kapK = np.c_[x_k, s_k, z_k]

    return dict(kapDg=kapDg, kapDl=kapDl, kapS=kapS, kapB=kapB, kapC=kapC, kapK=kapK)

# ================================================================ 3. PROFIL GREENHOUSE (ATAP, PILAR A/C, KACA)
def kurva_greenhouse():
    """Kurva kaca depan, atap, pilar A/C, kaca belakang dari hasil triangulasi BA & garis.json."""
    K_kap = kurva_kap()
    p_bs = K_kap['kapS'][-1]  # (0.727, 0.65, 0.875)
    p_bc = K_kap['kapB'][0]   # (0.000, 0.471, 0.905)

    # Kaca depan bawah (cowl)
    ws_b_c = np.array([0.000, 0.560, 0.902])
    ws_b_o = np.array([0.715, 0.686, 0.883])  # BA wsB = [0.714, 0.687, 0.883]
    # Kaca depan atas (header)
    ws_t_c = np.array([0.000, 1.245, 1.258])
    ws_t_o = np.array([0.518, 1.296, 1.230])  # BA wsT = [0.518, 1.296, 1.230]
    # Puncak atap tengah & rel samping
    rf_m_c = np.array([0.000, 1.780, 1.310])  # Terverifikasi tepat di p5_bbox_check.jpg (D1, B2, S1)
    rf_m_o = np.array([0.542, 1.780, 1.268])
    # Kaca belakang atas (rear header)
    rf_r_c = np.array([0.000, 2.285, 1.278])
    rf_r_o = np.array([0.538, 2.315, 1.238])  # BA rfR = [0.538, 2.315, 1.238]
    # Kaca belakang bawah (rear deck junction)
    rw_b_c = np.array([0.000, 2.935, 0.988])
    rw_b_o = np.array([0.649, 2.873, 0.975])  # BA rwB = [0.649, 2.873, 0.975]

    pilarA_raw = KURVA.get('pilarA')
    if pilarA_raw is not None:
        pilarA = _rapi_ujung(halusi(pilarA_raw, 20), ws_b_o, ws_t_o)
    else:
        pilarA = interp_curve([ws_b_o, [0.615, 0.985, 1.072], ws_t_o], 20)

    pilarC_raw = KURVA.get('pilarC')
    if pilarC_raw is not None:
        pilarC = _rapi_ujung(halusi(pilarC_raw, 20), rf_r_o, rw_b_o)
    else:
        pilarC = interp_curve([rf_r_o, [0.605, 2.600, 1.100], rw_b_o], 20)

    t = np.linspace(0.0, 1.0, 18)
    ws_bot = np.c_[
        ws_b_o[0] * t,
        ws_b_c[1] + (ws_b_o[1] - ws_b_c[1]) * (t ** 1.9),
        ws_b_c[2] + (ws_b_o[2] - ws_b_c[2]) * (t ** 2.0),
    ]
    atapD = np.c_[
        ws_t_o[0] * t,
        ws_t_c[1] + (ws_t_o[1] - ws_t_c[1]) * (t ** 2.0),
        ws_t_c[2] + (ws_t_o[2] - ws_t_c[2]) * (t ** 2.0),
    ]
    atapB = np.c_[
        rf_r_o[0] * t,
        rf_r_c[1] + (rf_r_o[1] - rf_r_c[1]) * (t ** 2.0),
        rf_r_c[2] + (rf_r_o[2] - rf_r_c[2]) * (t ** 2.0),
    ]
    rw_bot = np.c_[
        rw_b_o[0] * t,
        rw_b_c[1] + (rw_b_o[1] - rw_b_c[1]) * (t ** 1.8),
        rw_b_c[2] + (rw_b_o[2] - rw_b_c[2]) * (t ** 2.0),
    ]
    atapS = interp_curve([
        ws_t_o,
        [0.535, 1.540, 1.262],
        rf_m_o,
        [0.542, 2.050, 1.262],
        rf_r_o,
    ], 24)
    atapC = interp_curve([
        ws_t_c,
        [0.000, 1.540, 1.298],
        rf_m_c,
        [0.000, 2.050, 1.302],
        rf_r_c,
    ], 24)

    # Batas kaca samping (pintu + kuarter): mengikuti lengkung bawah rel atap & garis sabuk
    dFT = np.array([0.761, 0.862, 0.858])
    dRT = np.array([0.822, 1.936, 0.926])
    qwR = np.array([0.754, 2.381, 0.956])
    side_win_bot = interp_curve([
        [0.742, 0.760, 0.865],
        dFT,
        [0.798, 1.380, 0.892],
        dRT,
        [0.790, 2.180, 0.942],
        qwR,
    ], 28)

    # Tepi atas bingkai jendela samping (sedikit di luar/bawah rel atap)
    side_win_top = interp_curve([
        [0.735, 0.770, 0.880],
        [0.648, 1.030, 1.065],
        [0.558, 1.310, 1.212],
        [0.578, 1.680, 1.242],
        [0.585, 1.980, 1.236],
        [0.618, 2.240, 1.185],
        [0.695, 2.390, 1.035],
        qwR,
    ], 32)

    return dict(
        ws_bot=ws_bot, atapD=atapD, atapS=atapS, atapC=atapC, atapB=atapB,
        pilarA=pilarA, pilarC=pilarC, rw_bot=rw_bot,
        side_win_bot=side_win_bot, side_win_top=side_win_top,
        dFT=dFT, dRT=dRT, qwR=qwR,
    )

# ================================================================ 4. FUNGSI ANALITIK SISI BODI BLISTER BNR34
def z_belt(s):
    """Tinggi garis sabuk / bahu atas sisi bodi sepanjang s (-0.65 .. 3.48)."""
    ss = np.array([-0.68, -0.45, 0.00, 0.65, 0.86, 1.40, 1.94, 2.38, 2.88, 3.33, 3.48])
    zz = np.array([ 0.678, 0.742, 0.822, 0.875, 0.862, 0.892, 0.926, 0.955, 0.962, 0.925, 0.916])
    return np.interp(s, ss, zz)

def x_belt(s):
    """Setengah lebar di garis sabuk atas (sisi atas fender/pintu/quarter)."""
    ss = np.array([-0.68, -0.45, 0.00, 0.65, 0.86, 1.40, 1.94, 2.38, 2.88, 3.33, 3.48])
    xx = np.array([ 0.695, 0.752, 0.778, 0.750, 0.768, 0.805, 0.824, 0.798, 0.772, 0.728, 0.695])
    return np.interp(s, ss, xx)

def z_rok(s):
    """Tinggi sisi bawah rocker / bumper samping."""
    ss = np.array([-0.98, -0.40, 0.36, 1.15, 1.88, 2.30, 3.05, 3.48, 3.60])
    zz = np.array([ 0.125, 0.138, 0.145, 0.148, 0.152, 0.155, 0.175, 0.185, 0.210])
    return np.interp(s, ss, zz)

def x_sisi_r34(s, z):
    """Permukaan sisi luar Nissan Skyline GT-R (BNR34) dengan blister fender depan & belakang ikonik!
    Mengembalikan setengah lebar x (meter) pada (s, z)."""
    s = np.asarray(s, float)
    z = np.asarray(z, float)
    zb = z_belt(s)
    xb = x_belt(s)
    zr = z_rok(s)

    # Profil dasar lebar maksimum bodi (sekitar z = 0.45..0.72) sebelum blister:
    # BNR34 sangat tegas & boxy di tengah pintu (~0.848 m), sedikit meruncing ke nose & ekor
    ss_w = np.array([-0.98, -0.82, -0.62, -0.35, 0.00, 0.45, 0.75, 1.35, 1.92, 2.32, 2.665, 3.05, 3.36, 3.52, 3.60])
    xx_w = np.array([ 0.560, 0.745, 0.818, 0.858, 0.862, 0.842, 0.838, 0.846, 0.854, 0.868, 0.872, 0.864, 0.828, 0.755, 0.640])
    x_mid = np.interp(s, ss_w, xx_w)

    # Variasi vertikal profil sisi BNR34 (tumblehome atas -> bahu tegak -> lipatan bawah pintu -> rocker tuck):
    # u = 0 di rocker bawah, u = 1 di sabuk atas
    u = np.clip((z - zr) / np.maximum(zb - zr, 0.15), 0.0, 1.25)

    # Kurva profil potongan melintang BNR34:
    # - u=0.00 (rocker bawah): masuk sedikit (-0.022 m) lalu keluar sedikit di side skirt (+0.005 m pada u=0.06..0.14)
    # - u=0.22 (lipatan bawah pintu / dRB z~0.32): tegak mantap (x_mid)
    # - u=0.55..0.78 (bahu samping): sedikit cembung (+0.010 m)
    # - u=1.00 (sabuk atas / tepi kap / kaca): melengkung masuk halus ke xb
    dx_prof = np.zeros_like(u)
    # Upper shoulder roll-in toward beltline
    hi = np.clip((u - 0.68) / 0.32, 0.0, 1.0)
    base_x = x_mid + 0.008 * np.sin(np.pi * np.clip(u, 0.0, 1.0)) - (x_mid - xb) * (hi ** 1.75)

    # Crisp lower door crease around z = 0.315..0.335 (hanya di area pintu & fender samping s=0.35..2.32)
    door_mask = _sm((s - 0.25) / 0.18) * _sm((2.38 - s) / 0.18)
    crease_drop = -0.014 * _sm((0.325 - z) / 0.035) * door_mask
    # Side skirt flare keluar bawah pintu (z = 0.14..0.22)
    skirt_out = 0.018 * _sm((0.235 - z) / 0.035) * _sm((z - 0.135) / 0.025) * door_mask
    # Lower rocker tuck di bawah z = 0.18
    tuck_bot = -0.024 * _sm((0.185 - z) / 0.065) * (1.0 - 0.65 * door_mask)

    # === ICONIC BNR34 BLISTER FENDERS (Front & Rear smooth stamped box flares!) ===
    rf_d = np.hypot((s - 0.000) / 0.48, np.maximum(0.0, z - 0.320) / 0.45)
    bf_s = _sm((0.56 - np.abs(s - 0.00)) / 0.24)
    bf_z = _sm((0.77 - z) / 0.09) * _sm((z - 0.16) / 0.09)
    blister_f = 0.024 * bf_s * bf_z * _sm((1.24 - rf_d) / 0.42)

    rr_d = np.hypot((s - WB) / 0.60, np.maximum(0.0, z - 0.320) / 0.50)
    br_s = _sm((0.70 - np.abs(s - (WB + 0.02))) / 0.30)
    br_z = _sm((0.86 - z) / 0.10) * _sm((z - 0.17) / 0.10)
    blister_r = 0.025 * br_s * br_z * _sm((1.28 - rr_d) / 0.45)

    # Subtle body-line shoulder crease just above the rear blister (s=1.95..3.42, z~0.83)
    hip_shelf = 0.008 * _sm((s - 1.92) / 0.25) * _sm((3.44 - s) / 0.18) * np.exp(-((z - 0.805) / 0.065) ** 2)

    x_out = base_x + crease_drop + skirt_out + tuck_bot + blister_f + blister_r + hip_shelf
    return np.clip(x_out, 0.0, 0.893)

def arch_z_front(s):
    """Tinggi tepi lubang lengkung roda depan pada s (sekitar hubF s=0.000, z=0.320)."""
    dx = np.asarray(s, float) - 0.000
    r2 = np.maximum(ARCH_F_R ** 2 - dx ** 2, 0.0)
    return 0.320 + np.sqrt(r2)

def arch_z_rear(s):
    """Tinggi tepi lubang lengkung roda belakang pada s (sekitar hubR s=2.665, z=0.320)."""
    dx = np.asarray(s, float) - WB
    r2 = np.maximum(ARCH_R_R ** 2 - dx ** 2, 0.0)
    return 0.320 + np.sqrt(r2)

def s_muka_depan(x, z):
    """Permukaan depan (s) bumper & fascia BNR34 — maju paling jauh di tengah (-0.985 m), melengkung rapi ke fender."""
    x = np.abs(np.asarray(x, float))
    z = np.asarray(z, float)
    # Plan-view curvature (tengah paling maju, membulat tajam di sudut luar x=0.60..0.85)
    t = np.clip(x / 0.865, 0.0, 1.0)
    s_plan = -0.975 + 0.045 * (t ** 2) + 0.365 * (t ** 4.8)
    # Profil vertikal:
    # - z > 0.54 (area grille/lampu): agak mundur ~55 mm dibanding bibir bumper bawah
    # - z = 0.44..0.52 (rak atas bumper depan di bawah lampu): menonjol maju (-0.985 m)
    # - z = 0.16..0.44 (wajah bumper vertikal): tegak tegas sedikit maju ke bawah
    # - z < 0.16 (OEM front diffuser lip): maju ~12 mm di tepi depan
    dz_top = 0.062 * _sm((z - 0.495) / 0.055)
    dz_nose = -0.012 * np.exp(-((z - 0.470) / 0.045) ** 2)
    dz_lip = -0.014 * _sm((0.168 - z) / 0.025)
    return s_plan + dz_top + dz_nose + dz_lip

def s_muka_belakang(x, z):
    """Permukaan belakang (s) bagasi, panel lampu bulat & bumper belakang BNR34."""
    x = np.abs(np.asarray(x, float))
    z = np.asarray(z, float)
    t = np.clip(x / 0.875, 0.0, 1.0)
    # Ekor BNR34 sangat tegas datar di tengah lalu membulat rapi di sudut luar x=0.62..0.87
    s_plan = 3.535 - 0.032 * (t ** 2) - 0.340 * (t ** 5.2)
    # Profil vertikal khas BNR34:
    # - z = 0.68..0.94 (wajah bagasi & lampu bulat): tegak sedikit condong ke depan di atas
    # - z = 0.62..0.68 (ceruk SKYLINE): masuk ~10 mm
    # - z = 0.56..0.62 (rak atas bumper belakang): menonjol keluar +65 mm ke s=3.600!
    # - z = 0.20..0.56 (wajah bumper belakang): tegak mulus sedikit masuk di bawah
    top_lean = -0.045 * _sm((z - 0.78) / 0.18)
    skyline_recess = -0.010 * _sm((0.685 - z) / 0.015) * _sm((z - 0.620) / 0.015) * _sm((0.68 - x) / 0.12)
    bumper_step = 0.065 * _sm((0.622 - z) / 0.028)
    lower_tuck = -0.032 * _sm((0.36 - z) / 0.18)
    return s_plan + top_lean + skyline_recess + bumper_step + lower_tuck
