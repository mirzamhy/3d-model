"""Pilot Panel Tahap 4 & 5: Kap Mesin (Hood) OEM Nissan Skyline GT-R (BNR34 V-Spec)."""
import numpy as np
from .bentuk import kurva_kap
from .kulit import Halus, kulit, jatuh, gab

def bangun():
    K = kurva_kap()
    kapDg, kapDl, kapS, kapB, kapC, kapK = (
        K['kapDg'], K['kapDl'], K['kapS'], K['kapB'], K['kapC'], K['kapK']
    )

    # Bidang utama kap mesin: permukaan spline kubik tensor simetris (genap=True)
    # Arah normal miring sedikit ke depan-atas mengikuti kemiringan kap BNR34
    P_all, W_all = gab(
        (kapDg, 4e-4),
        (kapDl, 4e-4),
        (kapS,  3e-4),
        (kapB,  3e-4),
        (kapC,  6e-4),
        (kapK,  9e-4),
    )
    M_kap = Halus(n=(0.0, -0.18, 0.98), P=P_all, halus=W_all, atas=(0.0, 1.0, 0.0), genap=True, h=0.14, lam=5.0, tahan=0.003)

    # Proyeksikan tepi tepat ke medan M_kap agar sambungan & refleksi Class-A mulus
    c_dg = jatuh(M_kap, kapDg)
    c_dl = jatuh(M_kap, kapDl)
    c_s  = jatuh(M_kap, kapS)
    c_b  = jatuh(M_kap, kapB)
    c_c  = jatuh(M_kap, kapC)

    # Kunci tepat titik sudut keliling searah putaran: kapC(belakang->depan) -> kapDg -> kapDl -> kapS -> kapB(luar->tengah)
    c_dg[0, 0] = 0.0
    c_b[0, 0]  = 0.0
    c_c[:, 0]  = 0.0
    c_c[0]     = c_dg[0]
    c_c[-1]    = c_b[0]
    c_dl[0]    = c_dg[-1]
    c_s[0]     = c_dl[-1]
    c_b[-1]    = c_s[-1]

    F_kap = [dict(
        k=[c_c[::-1], c_dg, c_dl, c_s, c_b[::-1]],
        M=M_kap,
        n=(0.0, -0.18, 0.98),
        pagar=0.006,
    )]

    ob = kulit(
        'Kap_Mesin',
        F_kap,
        'Cat',
        h=0.016,
        r=0.0022,
        celah=0.0015,
        sisip=0.012,
        cermin=True,
        tepi=True,
    )
    return [ob]
