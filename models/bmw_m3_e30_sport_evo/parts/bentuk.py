"""Garis bodi 1990 BMW M3 Sport Evolution (E30 / Evo III) dalam (|x|, s, z) meter.
Seluruh simpul temu antar panel ditulis sekali dan dipakai bersama oleh setiap garis yang bertemu di sana.
Sumber angka: 44 landmark BA terkalibrasi (data/kamera_akhir.json, median 3,52 px, 13 foto),
kurva draf terukur (data/garis.json), triangulasi simpul (data/titik3.json), dan 2 putaran tindih visual ke 12 foto.
Batas lebar bodi resmi: 1,680 m (setengah lebar = 0,840 m); WB = 2,565 m."""
import json
import re
from pathlib import Path
import numpy as np

from .dasar import KURVA, UKUR, halusi, di as _foto, mulus as _mu, sinar
from .kulit import Miring, Halus, bagi

P = lambda *a: np.array(a, float)
G = KURVA
_HERE = Path(__file__).resolve().parent.parent
_T3_PATH = _HERE / 'data' / 'titik3.json'
T3 = {k: np.array(v, float) for k, v in json.loads(_T3_PATH.read_text(encoding='utf8')).items()} if _T3_PATH.exists() else {}
POT = eval(re.search(r'^POT = (dict\(.*?\n\))$', open(_HERE / 'ukur' / 'kurva.py', encoding='utf8').read(), re.S | re.M).group(1))

# ================================================================ 1. FUNGSI BANTU KURVA & MEDAN
def titik(L, p):
    return int(np.linalg.norm(np.asarray(L, float) - np.asarray(p, float), axis=1).argmin())

def lurus(a, b, n=24):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return a + (b - a) * np.linspace(0.0, 1.0, n)[:, None]

def lewat(*p, n=60):
    return halusi(np.array(p, float), n)

def tarik(L, a, b, n=60):
    """Potongan kurva draf L dari dekat a ke dekat b, ujungnya ditarik halus tepat ke simpul a dan b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.asarray(L, float)
    u = np.linspace(0, len(L) - 1, 900)
    L = np.stack([np.interp(u, np.arange(len(L)), L[:, k]) for k in range(3)], 1)
    i, j = titik(L, a), titik(L, b)
    Q = L[i:j + 1] if i < j else L[j:i + 1][::-1]
    if len(Q) < 3:
        return lurus(a, b, n)
    c = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    if c[-1] < 1e-6:
        return lurus(a, b, n)
    t = c / c[-1]
    Q = Q + (a - Q[0]) * ((1.0 - t) ** 2)[:, None] + (b - Q[-1]) * (t ** 2)[:, None]
    uu = np.linspace(0.0, c[-1], n)
    return np.stack([np.interp(uu, c, Q[:, k]) for k in range(3)], 1)

def geser(L, a=None, b=None):
    """Geser ujung kurva tepat ke a / b, melandai kuadratik ke tengah."""
    L = np.array(L, float)
    t = np.linspace(0.0, 1.0, len(L))[:, None]
    if a is not None:
        L = L + (np.asarray(a, float) - L[0]) * ((1.0 - t) ** 2)
    if b is not None:
        L = L + (np.asarray(b, float) - L[-1]) * (t ** 2)
    return L

def tengah(L):
    """Paksa kurva garis tengah tepat di x = 0."""
    L = np.array(L, float).copy()
    L[:, 0] = 0.0
    return L

def non_neg_x(L):
    """Hapus loop x < 0 pada kurva melintang yang dimulai dari x = 0."""
    L = np.array(L, float).copy()
    L[:, 0] = np.maximum(L[:, 0], 0.0)
    L[0, 0] = 0.0
    return L

def jepit(L, m=0.840):
    """Jepit lembut |x| agar tidak melewati setengah lebar bodi resmi m (0,840 m)."""
    L = np.array(L, float).copy()
    d = L[:, 0] - (m - 0.012)
    L[:, 0] = np.where(d > 0.0, m - 0.012 + 0.012 * (1.0 - np.exp(-np.maximum(d, 0.0) / 0.012)), L[:, 0])
    return L

R = lambda L: np.asarray(L)[::-1]

def pt(c, *T):
    f, x, y, s, _ = POT[c]
    return f, np.array(T, float) / s + [x, y]

def dix(c, x, *T):
    f, u = pt(c, *T)
    return _foto(f, u, POT[c][4] < 0, x=x)

def cermin(*L):
    L = np.vstack([np.atleast_2d(l) for l in L])
    return np.vstack([L, L * [-1, 1, 1]])

def muka(k, n, isi=(), genap=False, halus=1e-6, lubang=(), h=0.022, tambah=(), **kw):
    """Satu bidang panel: medan licin melewati semua tepi bersama (+ titik bantu isi)."""
    A = np.vstack([bagi(c, 0.02) for c in k] + ([np.atleast_2d(np.array(isi, float))] if len(isi) else []))
    if genap:
        A = cermin(A)
    M = Miring(n, A, halus=halus, tambah=tambah, atas=(0, -1, 0) if abs(n[2]) > 3 * max(abs(n[0]), abs(n[1])) else (0, 0, 1))
    f = dict(k=list(k), M=M, **kw)
    if len(lubang):
        f['lubang'] = lubang
    return f

def alir(k, n, isi=(), genap=False, halus=6e-4, lubang=(), h=0.07, lam=1.0, lebar=0.14, **kw):
    """Medan spline halus (pantulan mengalir) dengan koreksi tepi agar panel tetap rapat di garis bersama."""
    A = np.vstack([bagi(c, 0.02) for c in k] + ([np.atleast_2d(np.array(isi, float))] if len(isi) else []))
    M = Halus(n, A, halus=halus, atas=(0, -1, 0) if abs(n[2]) > 3 * max(abs(n[0]), abs(n[1])) else (0, 0, 1), genap=genap, h=h, lam=lam)
    E = np.vstack([bagi(c, 0.012) for c in k])
    E = E[np.abs(E[:, 0]) > 1e-6] if genap else E
    E = cermin(E) if genap else E
    Q = E @ M.R.T
    S, dl = Q[:, :2], Q[:, 2] - M.f(Q[:, :2])
    def kor(q, y):
        o = []
        for c in np.array_split(np.atleast_2d(q), len(q) // 1500 + 1):
            d2 = ((c[:, None] - S) ** 2).sum(2)
            w = 1.0 / (d2 + 4e-6) ** 2
            o.append((w @ dl) / w.sum(1) * (1.0 - _mu(np.sqrt(d2.min(1)) / lebar)))
        return y + np.concatenate(o)
    M.tambah.append(kor)
    f = dict(k=list(k), M=M, **kw)
    if len(lubang):
        f['lubang'] = lubang
    return f

# ================================================================ 2. SIMPUL BERSAMA ANTAR PANEL (DITULIS SEKALI!)
# Semua koordinat berasal langsung dari UKUR (BA kamera_akhir.json), T3 (titik3.json), KURVA (garis.json),
# dan diverifikasi ulang terhadap tindih 12 foto (Pass 2).

# ---- A. Hidung, Kap & Muka Depan
KAP_DC = P(0.000, -0.748, 0.718)      # T3 kapDC & G['kapD'][0]
EM_F   = P(0.000, -0.657, 0.757)      # BA emF (pusat emblem BMW depan)
KAP_BC = P(0.000,  0.460, 0.902)      # Tengah belakang kap mesin di cowl
HD_F   = P(0.689, -0.608, 0.697)      # BA hdF & G['kapD'][-1] / G['kapS'][0]
HD_R   = P(0.720,  0.562, 0.865)      # BA hdR & G['kapS'][-1] / G['kapB'][-1]
KAP_RF = P(0.163, -0.725, 0.718)      # Ujung depan lipatan powerdome kap (G['kapR'][0])
KAP_RR = P(0.285,  0.485, 0.892)      # Ujung belakang lipatan powerdome kap di cowl

KG_TC  = P(0.000, -0.737, 0.698)      # BA kgC (atas tengah kidney grille)
KG_BC  = P(0.000, -0.716, 0.534)      # Bawah tengah kidney grille (G['kgO'][-1])
KG_OT  = P(0.143, -0.731, 0.696)      # BA kgOT
KG_OB  = P(0.129, -0.713, 0.534)      # BA kgOB
GR_OT  = P(0.686, -0.608, 0.678)      # BA grOT
GR_OB  = P(0.706, -0.581, 0.531)      # BA grOB

# ---- B. Bumper Depan, Splitter & Lengkung Roda Depan
BMD_AC = P(0.000, -0.782, 0.514)      # Tengah bibir atas bumper depan (dinaikkan +12 mm pas garis D1/FL1/SL1)
BMD_AO = P(0.754, -0.598, 0.506)      # Sudut luar bibir atas bumper depan (rapat siluet D1!)
BMD_AS = P(0.798, -0.340, 0.488)      # Temu bibir atas bumper depan dengan arkD

BMD_SC = P(0.000, -0.788, 0.445)      # Tengah strip karet hitam bumper depan (pas rub-strip D1/FL1/SL1)
BMD_SO = P(0.756, -0.594, 0.444)      # Sudut luar strip karet hitam bumper depan
BMD_SS = P(0.800, -0.345, 0.434)      # Temu strip karet hitam bumper depan dengan arkD

BMD_BC = P(0.000, -0.782, 0.205)      # Tengah tepi bawah cat valance depan
BMD_BO = P(0.752, -0.588, 0.194)      # Sudut luar tepi bawah cat valance depan
ARK_DF = P(0.788, -0.350, 0.178)      # Sudut depan bawah lengkung roda depan (T3 arkDF + SL1/FL2)
FA_T   = P(0.816,  0.004, 0.608)      # BA faT (puncak lengkung roda depan, pas bibir arch SL1/FL2)
ARK_DR = P(0.788,  0.348, 0.185)      # Sudut belakang bawah lengkung roda depan (temu rok)

SPL_C  = P(0.000, -0.808, 0.172)      # Ujung depan tengah splitter hitam Sport Evo (pas SL1/FL1/FL2/D1)
SPL_O  = P(0.756, -0.605, 0.156)      # Sudut luar depan splitter hitam
SPL_S  = P(0.786, -0.348, 0.168)      # Ujung samping splitter di depan roda depan

# ---- C. Greenhouse: Kaca Depan, Atap, Pilar A/B/C, Kaca Belakang, Jendela Samping
WS_BC  = P(0.000,  0.583, 0.922)      # G['wsB'][0] (tengah bawah kaca depan)
WS_BO  = P(0.689,  0.602, 0.916)      # BA wsB (sudut luar bawah kaca depan)
WS_TC  = P(0.000,  1.062, 1.330)      # Tengah atas kaca depan (pas header D1/SL1/FL2)
WS_TO  = P(0.522,  1.091, 1.306)      # BA wsT (sudut luar atas kaca depan)
BP_T   = P(0.574,  1.805, 1.320)      # Atas pilar B di rel atap (rapat siluet B1/D1)
RF_R   = P(0.574,  2.265, 1.314)      # Sudut belakang atas drip-rail (transisi mulus ke pilar C!)
RW_TC  = P(0.000,  2.435, 1.318)      # Tengah atas kaca belakang (rata alur atap, bebas tonjolan SL1!)
RW_TO  = P(0.502,  2.456, 1.298)      # Sudut luar atas kaca belakang (mulus tanpa patah sudut B1!)
RW_BC  = P(0.000,  3.010, 0.968)      # Tengah bawah kaca belakang (lengkung kaca belakang E30 M3)
RW_BO  = P(0.694,  2.963, 0.960)      # BA rwB (sudut luar bawah kaca belakang)
BP_KW  = P(0.590,  1.805, 1.294)      # Temu bingkai atas kaca samping dengan pilar B

# ---- D. Pintu, Lipatan Samping, Side Skirt & Box-Flare
D_FT   = P(0.762,  0.630, 0.866)      # Atas depan pintu (garis celah pintu depan lurus rapi persis SL1!)
D_FB   = P(0.798,  0.625, 0.278)      # Bawah depan pintu (lurus sejajar side skirt, bebas cekungan -27 mm!)
D_RT   = P(0.818,  1.775, 0.883)      # Atas belakang pintu di sabuk kaca
D_RB   = P(0.834,  1.770, 0.314)      # Bawah belakang pintu di atas side skirt
QW_R   = P(0.740,  2.571, 0.924)      # BA qwR (sudut belakang bawah Hofmeister kink)

# Titik temu lipatan samping pada celah pintu & lengkung roda
LIP_SF = P(0.692, -0.595, 0.690)      # Ujung depan lipatS di belakang sudut lampu depan
LIP_SD = P(0.790,  0.626, 0.764)      # Temu lipatS dengan pintuD (lurus rapi!)
LIP_SB = P(0.832,  1.775, 0.794)      # Temu lipatS dengan pintuB (tepat di atas gagang pintu hdl!)
LIP_SR = P(0.737,  3.398, 0.776)      # BA tlOT (ujung belakang lipatS di atas lampu belakang)

FL_DF  = P(0.715, -0.575, 0.545)      # Awal bahu box-flare depan di atas bumper depan
FL_DR  = P(0.802,  0.625, 0.724)      # Akhir bahu box-flare depan tepat di pintuD

LIP_BF = P(0.800,  0.345, 0.455)      # Temu lipatB dengan arkD (garis lipatan bawah kontinu depan->belakang!)
LIP_BD = P(0.808,  0.624, 0.458)      # Temu lipatB dengan pintuD
LIP_BB = P(0.836,  1.772, 0.472)      # Temu lipatB dengan pintuB
LIP_BR = P(0.834,  2.230, 0.478)      # Temu lipatB dengan arkB

SK_TF  = P(0.796,  0.352, 0.272)      # Atas depan side skirt di belakang arkD
SK_TR  = P(0.834,  2.228, 0.314)      # Atas belakang side skirt di depan arkB
ROK_DF = P(0.792,  0.625, 0.186)      # Bawah side skirt sejajar pintuD
ROK_DR = P(0.830,  1.770, 0.200)      # Bawah side skirt sejajar pintuB

# ---- E. Quarter Belakang & Box-Flare Belakang
ARK_BF = P(0.828,  2.230, 0.205)      # Sudut depan bawah lengkung roda belakang (temu rok)
RA_T   = P(0.836,  2.557, 0.613)      # BA raT (puncak lengkung roda belakang)
ARK_BR = P(0.812,  2.875, 0.250)      # Sudut belakang bawah lengkung roda belakang (temu valance)

FL_BF  = P(0.836,  1.775, 0.735)      # Awal bahu box-flare belakang tepat di belakang pintuB
FL_BR  = P(0.742,  3.390, 0.722)      # Akhir bahu box-flare belakang di sisi lampu belakang (rapat B1!)
BAHU_R = P(0.722,  3.405, 0.885)      # Ujung belakang garis bahu fiberglass di atas tlOT

# ---- F. Bagasi Tinggi M3, Sayap Sport Evo, Lampu & Bumper Belakang
BAG_BC  = P(0.000,  3.458, 0.936)     # Tengah bibir belakang atas tutup bagasi (selaras EM_R 3.461 -> bebas bullseye!)
BAG_TR  = P(0.678,  3.415, 0.920)     # Sudut luar atas belakang tutup bagasi (pas celah tutup bagasi B1/RL1/RR1!)
EM_R    = P(0.000,  3.461, 0.865)     # BA emR (pusat emblem BMW belakang)
LP_TC   = P(0.000,  3.454, 0.756)     # BA lpTC (lubang kunci bagasi di atas pelat)
BAG_BWC = P(0.000,  3.454, 0.553)     # Tengah garis bawah panel belakang di atas bumper
BAG_BWO = P(0.746,  3.388, 0.550)     # Sudut luar garis bawah panel belakang (di bawah tlOB)

WG_F    = P(0.720,  3.162, 0.962)     # Ujung depan pangkal sayap di dek bagasi
WG_T    = P(0.576,  3.505, 1.080)     # Ujung luar belakang flap hitam sayap (pas B1/RL1/RR1/SL1)
SY_AC   = P(0.000,  3.510, 1.086)     # Tengah tepi belakang atas flap hitam sayap

TL_IT   = P(0.312,  3.450, 0.778)     # BA tlIT
TL_IB   = P(0.312,  3.450, 0.628)     # BA tlIB
TL_OT   = LIP_SR                      # BA tlOT (berbagi simpul dengan lipatS & bagSr!)
TL_OB   = P(0.748,  3.388, 0.625)     # BA tlOB

BMB_AC  = P(0.000,  3.474, 0.522)     # Tengah bibir atas bumper belakang (pas SL1/B1/RL1)
BMB_AO  = P(0.726,  3.468, 0.524)     # Sudut luar belakang bibir atas bumper (rapat siluet B1!)
BMB_AS  = P(0.812,  2.885, 0.518)     # Temu bibir atas bumper belakang dengan arkB

BMB_SC  = P(0.000,  3.480, 0.488)     # Tengah strip karet hitam bumper belakang
BMB_SO  = P(0.724,  3.480, 0.491)     # Sudut luar strip karet bumper belakang (rapat siluet B1/SL1!)
BMB_SS  = P(0.814,  2.888, 0.481)     # Temu strip karet bumper belakang dengan arkB

BMB_BC  = P(0.000,  3.452, 0.284)     # Tengah tepi bawah valance belakang
BMB_BO  = P(0.722,  3.433, 0.286)     # BA bmLB (sudut luar bawah valance belakang)
BMB_BS  = ARK_BR                      # Berbagi simpul dengan sudut belakang bawah arkB!

SIMPUL = dict(
    KAP_DC=KAP_DC, EM_F=EM_F, KAP_BC=KAP_BC, HD_F=HD_F, HD_R=HD_R, KAP_RF=KAP_RF, KAP_RR=KAP_RR,
    KG_TC=KG_TC, KG_BC=KG_BC, KG_OT=KG_OT, KG_OB=KG_OB, GR_OT=GR_OT, GR_OB=GR_OB,
    BMD_AC=BMD_AC, BMD_AO=BMD_AO, BMD_AS=BMD_AS, BMD_SC=BMD_SC, BMD_SO=BMD_SO, BMD_SS=BMD_SS,
    BMD_BC=BMD_BC, BMD_BO=BMD_BO, ARK_DF=ARK_DF, FA_T=FA_T, ARK_DR=ARK_DR,
    SPL_C=SPL_C, SPL_O=SPL_O, SPL_S=SPL_S,
    WS_BC=WS_BC, WS_BO=WS_BO, WS_TC=WS_TC, WS_TO=WS_TO, BP_T=BP_T, RF_R=RF_R,
    RW_TC=RW_TC, RW_TO=RW_TO, RW_BC=RW_BC, RW_BO=RW_BO, BP_KW=BP_KW,
    D_FT=D_FT, D_FB=D_FB, D_RT=D_RT, D_RB=D_RB, QW_R=QW_R,
    LIP_SF=LIP_SF, LIP_SD=LIP_SD, LIP_SB=LIP_SB, LIP_SR=LIP_SR,
    FL_DF=FL_DF, FL_DR=FL_DR,
    LIP_BF=LIP_BF, LIP_BD=LIP_BD, LIP_BB=LIP_BB, LIP_BR=LIP_BR,
    SK_TF=SK_TF, SK_TR=SK_TR, ROK_DF=ROK_DF, ROK_DR=ROK_DR,
    ARK_BF=ARK_BF, RA_T=RA_T, ARK_BR=ARK_BR, FL_BF=FL_BF, FL_BR=FL_BR, BAHU_R=BAHU_R,
    BAG_BC=BAG_BC, BAG_TR=BAG_TR, EM_R=EM_R, LP_TC=LP_TC, BAG_BWC=BAG_BWC, BAG_BWO=BAG_BWO,
    WG_F=WG_F, WG_T=WG_T, SY_AC=SY_AC, TL_IT=TL_IT, TL_IB=TL_IB, TL_OT=TL_OT, TL_OB=TL_OB,
    BMB_AC=BMB_AC, BMB_AO=BMB_AO, BMB_AS=BMB_AS, BMB_SC=BMB_SC, BMB_SO=BMB_SO, BMB_SS=BMB_SS,
    BMB_BC=BMB_BC, BMB_BO=BMB_BO,
)

# ================================================================ 3. GARIS BODI RAPIH (BERBAGI SIMPUL!)

# ---- A. Hidung, Kap & Muka Depan (kurva monoton mulus bebas punuk/gelombang S!)
kapD = non_neg_x(lewat(KAP_DC, P(0.220, -0.736, 0.717), P(0.470, -0.688, 0.710), HD_F, n=48))
kapS = lewat(HD_F, P(0.702, -0.340, 0.752), P(0.714, -0.040, 0.796), P(0.720, 0.260, 0.833), HD_R, n=60)
kapB = non_neg_x(lewat(KAP_BC, P(0.240, 0.476, 0.893), P(0.480, 0.514, 0.879), HD_R, n=48))
kapC = tengah(lewat(KAP_DC, EM_F, P(0.0, -0.35, 0.796), P(0.0, -0.02, 0.842), P(0.0, 0.24, 0.875), KAP_BC, n=48))
# Lipatan powerdome E30 lurus tegang & proporsional (sejajar alur kapC -> bebas gelombang!)
kapR = lewat(KAP_RF, P(0.194, -0.420, 0.778), P(0.226, -0.100, 0.822), P(0.256, 0.190, 0.858), KAP_RR, n=48)

grA  = tarik(G['grA'], KG_OT, GR_OT, 36)
grB  = lewat(KG_OB, P(0.320, -0.680, 0.533), P(0.530, -0.635, 0.532), GR_OB, n=36)
kgO  = non_neg_x(tarik(G['kgO'], KG_TC, KG_BC, 48))

# Bumper depan (monoton mulus melingkari sudut depan tanpa gelombang!)
bmDAf = lewat(BMD_AC, P(0.250, -0.776, 0.514), P(0.500, -0.742, 0.512), P(0.675, -0.680, 0.509), BMD_AO, n=44)
bmDAs = jepit(lewat(BMD_AO, P(0.782, -0.485, 0.496), BMD_AS, n=28))
bmDSf = lewat(BMD_SC, P(0.250, -0.782, 0.445), P(0.500, -0.748, 0.445), P(0.676, -0.684, 0.444), BMD_SO, n=44)
bmDSs = jepit(lewat(BMD_SO, P(0.784, -0.485, 0.439), BMD_SS, n=28))
bmDBf = lewat(BMD_BC, P(0.250, -0.777, 0.204), P(0.500, -0.744, 0.201), P(0.672, -0.678, 0.197), BMD_BO, n=44)
bmDBs = jepit(lewat(BMD_BO, P(0.778, -0.475, 0.186), ARK_DF, n=28))
splDf = lewat(SPL_C,  P(0.250, -0.802, 0.171), P(0.500, -0.766, 0.168), P(0.676, -0.698, 0.162), SPL_O,  n=44)
splDs = jepit(lewat(SPL_O,  P(0.778, -0.485, 0.162), SPL_S,  n=28))

# ---- B. Spatbor Depan & Box-Flare Depan (lengkung roda konsentris mulus persis SL1 & wheel_closeup!)
def _busur_roda(s_hub, z_hub, p0, p_top, p1, r_side_f, r_side_r, n_half=36):
    """Bangun lengkung roda semi-sirkular mulus konsentris dengan ban, bebas poligon & simetris."""
    r_top = float(p_top[2] - z_hub)
    a0 = math.atan2(p0[2] - z_hub, -(p0[1] - s_hub))
    a1 = math.atan2(p1[2] - z_hub, -(p1[1] - s_hub))
    # a0 negatif (~ -18 deg), a_top = 90 deg, a1 > 180 deg (~ 198 deg)
    a_f = np.linspace(a0, math.pi * 0.5, n_half)
    a_r = np.linspace(math.pi * 0.5, a1 + (math.tau if a1 < 0 else 0.0), n_half)
    def _eval(angs, r_end, p_end, rev=False):
        t = np.linspace(0.0, 1.0, len(angs))
        if rev:
            t = 1.0 - t
        # Transisi lembut jari-jari dari r_end (bawah) ke r_top (puncak 90°)
        w = (1.0 - t) ** 1.8
        r = r_top + (r_end - r_top) * w
        # x mengikuti lengkung box-flare mulus dari bawah ke puncak
        x = p_top[0] + (p_end[0] - p_top[0]) * ((1.0 - t) ** 1.5)
        s = s_hub - r * np.cos(angs)
        z = z_hub + r * np.sin(angs)
        pts = np.c_[x, s, z]
        pts[0 if not rev else -1] = p_end
        pts[-1 if not rev else 0] = p_top
        return pts
    r_f_end = float(np.hypot(p0[1] - s_hub, p0[2] - z_hub))
    r_r_end = float(np.hypot(p1[1] - s_hub, p1[2] - z_hub))
    f_pts = _eval(a_f, r_f_end, p0, rev=False)
    r_pts = _eval(a_r, r_r_end, p1, rev=True)
    return jepit(f_pts), jepit(r_pts)

import math
arkD_f, arkD_r = _busur_roda(0.000, 0.297, ARK_DF, FA_T, ARK_DR, 0.336, 0.336, 36)
arkD   = np.vstack([arkD_f[:-1], arkD_r])
flDA   = jepit(lewat(FL_DF, P(0.792, -0.380, 0.625), P(0.824, -0.140, 0.688), P(0.826, 0.090, 0.708), P(0.812, 0.360, 0.718), FL_DR, n=48))

# ---- C. Greenhouse: Kaca Depan, Atap, Pilar A/B/C, Kaca Belakang, Jendela Samping
wsB    = non_neg_x(lewat(WS_BC, P(0.240, 0.585, 0.921), P(0.480, 0.592, 0.919), WS_BO, n=44))
pilarA = lewat(WS_BO, P(0.635, 0.765, 1.045), P(0.578, 0.930, 1.180), WS_TO, n=44)
wsT    = non_neg_x(lewat(WS_TC, P(0.190, 1.066, 1.326), P(0.370, 1.076, 1.318), WS_TO, n=40))
atapC  = tengah(lewat(WS_TC, P(0.0, 1.38, 1.368), P(0.0, 1.78, 1.378), P(0.0, 2.15, 1.364), RW_TC, n=52))
atapS1 = lewat(WS_TO, P(0.556, 1.440, 1.320), BP_T, n=36)
atapS2 = lewat(BP_T, P(0.576, 2.040, 1.320), RF_R, n=28)
atapS  = np.vstack([atapS1[:-1], atapS2])
# Busur atas kaca belakang mulus cembung tunggal (bebas gelombang M +68 mm dari draf mentah!)
rwT    = non_neg_x(lewat(RW_TC, P(0.180, 2.438, 1.316), P(0.355, 2.445, 1.309), RW_TO, n=36))
pilarC = lewat(RW_TO, P(0.568, 2.625, 1.195), P(0.635, 2.795, 1.078), RW_BO, n=44)
rwB    = non_neg_x(lewat(RW_BC, P(0.280, 3.005, 0.967), P(0.520, 2.988, 0.964), RW_BO, n=44))

# Bingkai atas & sabuk bawah jendela samping: garis atap datar + pilar C lurus miring + HOFMEISTER KINK tegas khas E30 M3 (persis SL1.jpg!)
kcA_d  = lewat(D_FT, P(0.712, 0.805, 1.012), P(0.658, 0.965, 1.155), P(0.602, 1.125, 1.278), P(0.584, 1.320, 1.294), P(0.584, 1.560, 1.294), BP_KW, n=44)
kcA_q  = lewat(
    BP_KW,
    P(0.594, 1.985, 1.294),   # atap jendela kuarter datar & tajam
    P(0.602, 2.165, 1.290),   # ujung belakang atap jendela sebelum belok turun
    P(0.618, 2.248, 1.262),   # lengkung bahu atas pilar C tegas (bukan setengah lingkaran!)
    P(0.655, 2.345, 1.178),   # sisi miring lurus pilar C
    P(0.698, 2.455, 1.058),   # sisi miring lurus pilar C bawah
    P(0.734, 2.548, 0.955),   # awal Hofmeister kink ketat!
    QW_R,
    n=48,
)
kcA    = np.vstack([kcA_d[:-1], kcA_q])
bp     = lurus(D_RT, BP_T, 20)
sabuk_d = lewat(D_FT, P(0.790, 1.200, 0.874), D_RT, n=36)
sabuk_q = lewat(D_RT, P(0.785, 2.200, 0.902), QW_R, n=32)
sabuk   = np.vstack([sabuk_d[:-1], sabuk_q])

# ---- D. Pintu, Lipatan Samping & Side Skirt (garis celah pintu tegak mulus, side skirt bebas cekungan!)
pintuD  = jepit(lewat(D_FT, LIP_SD, FL_DR, P(0.812, 0.624, 0.585), LIP_BD, D_FB, n=44))
pintuB  = jepit(lewat(D_RT, LIP_SB, FL_BF, P(0.837, 1.774, 0.595), LIP_BB, D_RB, n=44))

lipatS_f = jepit(lewat(LIP_SF, P(0.778, -0.240, 0.728), P(0.812, 0.060, 0.746), P(0.802, 0.360, 0.758), LIP_SD, n=40))
lipatS_d = jepit(lewat(LIP_SD, P(0.812, 1.200, 0.782), LIP_SB, n=40))
lipatS_q = jepit(lewat(LIP_SB, P(0.832, 2.250, 0.796), P(0.822, 2.750, 0.794), P(0.782, 3.150, 0.786), LIP_SR, n=48))
lipatS   = np.vstack([lipatS_f[:-1], lipatS_d[:-1], lipatS_q])

lipatB_f = jepit(lurus(LIP_BF, LIP_BD, 16))
lipatB_d = jepit(lewat(LIP_BD, P(0.822, 1.200, 0.465), LIP_BB, n=36))
lipatB_q = jepit(lewat(LIP_BB, P(0.835, 2.020, 0.475), LIP_BR, n=20))
lipatB   = np.vstack([lipatB_f[:-1], lipatB_d[:-1], lipatB_q])

pintuBw_f = jepit(lurus(SK_TF, D_FB, 16))
pintuBw_d = jepit(lewat(D_FB, P(0.816, 1.200, 0.296), D_RB, n=40))
pintuBw_q = jepit(lurus(D_RB, SK_TR, 24))
pintuBw   = np.vstack([pintuBw_f[:-1], pintuBw_d[:-1], pintuBw_q])

rok_f = jepit(lurus(ARK_DR, ROK_DF, 16))
rok_d = jepit(lewat(ROK_DF, P(0.812, 1.200, 0.194), ROK_DR, n=40))
rok_q = jepit(lewat(ROK_DR, P(0.830, 2.020, 0.203), ARK_BF, n=24))
rok   = np.vstack([rok_f[:-1], rok_d[:-1], rok_q])

# ---- E. Quarter Panel Belakang & Box-Flare Belakang (busur roda konsentris mulus!)
arkB_f, arkB_r = _busur_roda(2.565, 0.297, ARK_BF, RA_T, ARK_BR, 0.330, 0.320, 36)
arkB   = np.vstack([arkB_f[:-1], arkB_r])
# Rear box-flare tapers smoothly inward behind the rear wheel so B1 silhouette stays 100% flush!
flBA   = jepit(lewat(FL_BF, P(0.838, 2.200, 0.734), P(0.838, 2.565, 0.732), P(0.816, 2.950, 0.728), P(0.776, 3.220, 0.725), FL_BR, n=48))
bahuB  = jepit(lewat(QW_R, P(0.728, 2.780, 0.910), P(0.724, 3.080, 0.896), BAHU_R, n=40))

# ---- F. Bagasi Tinggi M3, Sayap Sport Evo, Lampu & Bumper Belakang
# Punggung tengah bagasi dipecah di bibir tajam BAG_BC menjadi dek atas (bagCt) & muka belakang (bagCr)
bagCt  = tengah(lewat(RW_BC, P(0.0, 3.18, 0.955), P(0.0, 3.33, 0.946), BAG_BC, n=28))
bagCr  = tengah(lewat(BAG_BC, EM_R, LP_TC, P(0.0, 3.455, 0.650), BAG_BWC, n=28))

# Celah samping bagasi lurus mulus (aman ~35..42 mm di dalam bahuB -> bebas gelombang DEK_S di dekat sayap!)
bagSt  = lewat(RW_BO, P(0.690, 3.115, 0.950), P(0.684, 3.270, 0.936), BAG_TR, n=32)
bagSr  = lewat(BAG_TR, P(0.712, 3.408, 0.850), TL_OT, n=20)
# Bibir belakang tutup bagasi cembung monoton mulus (bebas lonjakan +41 mm dari draf mentah -> bebas bullseye!)
bagB   = non_neg_x(lewat(BAG_BC, P(0.240, 3.453, 0.934), P(0.480, 3.437, 0.929), BAG_TR, n=40))
bagBw  = non_neg_x(lewat(BAG_BWC, P(0.320, 3.448, 0.552), P(0.560, 3.425, 0.551), BAG_BWO, n=40))

syS    = tarik(G['syS'], WG_F, WG_T, 36)
syA    = non_neg_x(lewat(SY_AC, P(0.300, 3.508, 1.083), WG_T, n=36))

tlA    = lewat(TL_IT, P(0.525, 3.430, 0.777), TL_OT, n=28)
tlB    = lewat(TL_IB, P(0.530, 3.425, 0.626), TL_OB, n=28)

# Bumper belakang (monoton cembung mulus -> bebas riak zebra barber-pole + bibir flare valance bawah!)
bmBAf  = non_neg_x(lewat(BMB_AC, P(0.280, 3.473, 0.523), P(0.540, 3.470, 0.524), BMB_AO, n=40))
bmBAs  = jepit(lewat(BMB_AO, P(0.764, 3.300, 0.522), P(0.794, 3.100, 0.520), BMB_AS, n=32))
bmBSf  = non_neg_x(lewat(BMB_SC, P(0.280, 3.479, 0.489), P(0.540, 3.478, 0.490), BMB_SO, n=40))
bmBSs  = jepit(lewat(BMB_SO, P(0.766, 3.300, 0.488), P(0.796, 3.100, 0.485), BMB_SS, n=32))
bmBBf  = lewat(BMB_BC, P(0.280, 3.450, 0.285), P(0.540, 3.443, 0.286), BMB_BO, n=40)
bmBBs  = jepit(lewat(BMB_BO, P(0.762, 3.250, 0.270), P(0.794, 3.060, 0.260), BMB_BS, n=32))

# Kamus lengkap seluruh kurva rapih untuk verifikasi tindih foto & cek_garis
GARIS = dict(
    kapD=kapD, kapS=kapS, kapB=kapB, kapC=kapC, kapR=kapR,
    grA=grA, grB=grB, kgO=kgO,
    bmDAf=bmDAf, bmDAs=bmDAs, bmDSf=bmDSf, bmDSs=bmDSs, bmDBf=bmDBf, bmDBs=bmDBs, splDf=splDf, splDs=splDs,
    arkD=arkD, flDA=flDA,
    wsB=wsB, pilarA=pilarA, wsT=wsT, atapC=atapC, atapS=atapS, rwT=rwT, pilarC=pilarC, rwB=rwB,
    kcA=kcA, bp=bp, sabuk=sabuk,
    pintuD=pintuD, pintuB=pintuB, lipatS=lipatS, lipatB=lipatB, pintuBw=pintuBw, rok=rok,
    arkB=arkB, flBA=flBA, bahuB=bahuB,
    bagCt=bagCt, bagCr=bagCr, bagSt=bagSt, bagSr=bagSr, bagB=bagB, bagBw=bagBw, syS=syS, syA=syA,
    tlA=tlA, tlB=tlB,
    bmBAf=bmBAf, bmBAs=bmBAs, bmBSf=bmBSf, bmBSs=bmBSs, bmBBf=bmBBf, bmBBs=bmBBs,
)
