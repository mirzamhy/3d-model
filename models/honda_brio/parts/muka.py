"""Bumper depan: bidang-bidang yang bertemu di garis lipat terukur (garisb.json), satu kulit bersama."""
from .bentuk import *
from .dasar import _dalam
from .tambal import loft
def pchip_(X, Y, x):
    """Hermite monoton satu peubah."""
    X, Y, x = np.asarray(X, float), np.asarray(Y, float), np.atleast_1d(x); h = np.diff(X); d = np.diff(Y)/h; m = np.r_[d[0], [0 if a*b <= 0 else 2*a*b/(a+b) for a, b in zip(d[:-1], d[1:])], d[-1]]
    i = np.clip(np.searchsorted(X, x, 'right')-1, 0, len(h)-1); t = (x-X[i])/h[i]; return (2*t**3-3*t*t+1)*Y[i]+(t**3-2*t*t+t)*h[i]*m[i]+(3*t*t-2*t**3)*Y[i+1]+(t**3-t*t)*h[i]*m[i+1]
sb = lambda *L: np.vstack([L[0]]+[l[1:] for l in L[1:]])
J = lambda a, b: np.vstack([np.atleast_2d(a)[-1:], np.atleast_2d(b)[:1]])                  # ruas lurus penghubung
LPI, KL_, FGB = U_['lpI'], U_['kL'], U_['fgB']
LB = licin(K('lpB'), 1.5, 50); LB[0], LB[-1] = LPI, SEMD[0]
_g = K('grB'); GR = licin(_g, .8, 60); GR[0] = LPI; GR[-1, 0] = 0
FA = halusi(P(FGB, (.749, -.529, .38), (.744, -.534, .45), (.738, -.539, .492), U_['fa'], (.708, -.562, .517), U_['fb']), 40)
FC = halusi(P(U_['fb'], (.655, -.602, .489), (.627, -.614, .457), U_['fc'], (.565, -.647, .424), (.52, -.675, .4205), (.46, -.705, .4165), (.38, -.722, .404), (.26, -.726, .390), (.13, -.727, .384), (0, -.727, .383)), 60)
FB = licin(K('foB'), .6, 40); FB[0], FB[-1] = FGB, U_['blT']
BI = licin(K('blI'), .8, 20); BI[0] = FB[-1]; BW = licin(K('blW'), 1.5, 40); BW[0] = BI[-1]; BA = licin(K('blA'), 2, 40)
_ar = ARD[ARD[:, 1] < -.05]; _ar = _ar[_ar[:, 1].argsort()] if 0 else ARD[:np.abs(ARD[:, 1]+.10).argmin()]
AR = _ar[(_ar[:, 2] > .30)]; AR = AR[AR[:, 2].argsort()]; AR = np.vstack([[(.806, -.374, .222), (.808, -.371, .262)], AR]); BW[-1] = AR[0]; BA[-1] = AR[1]
i_ = int(np.abs(BI[:, 2]-BA[0, 2]).argmin()); BI[i_] = BA[0]
BV = licin(K('bvl'), 1., 50); BV[-1, 0] = 0
kA = int(np.abs(BA[:, 1]+.51).argmin()); SD = SEMD.copy(); kS = int(np.abs(AR[:, 2]-SD[-1, 2]).argmin()); AR = AR[:kS+1]; AR[-1] = SD[-1]
_MP, _mh = gab((LB[::4], 5e-3), (SD[::2], 3e-4), (AR[3::4], 2e-3), (AR[:3], 6e-3), (FA[::4], 3e-3), (FC[::4], 4e-3), (BV[::4], 5e-3), (BA[kA::3], 6e-3), (P(*[(SISI.f([(s, z)])[0]-.012, s, z) for s, z in ((-.05, .66), (-.02, .70))]), 3e-3))
MU = Licin((.70, -.72, .05), _MP, d=4, halus=_mh); LB, SD, AR, FA, FC, BV = (jatuh(MU, L) for L in (LB, SD, AR, FA, FC, BV)); BA[kA:] = jatuh(MU, BA[kA:]); SD[-1] = AR[-1]; LB[-1] = SD[0]; FC[0] = FA[-1]; FC[-1, 0] = BV[-1, 0] = 0
FB[0] = FA[0]; FGB = FA[0]; GR[0] = LB[0]; BW[-1] = AR[0]; BA[-1] = AR[1]
def _cekungan(q, y):
    """Bidang di sekitar lampu kabut turun satu tingkat; tepinya melengkung (terlihat di foto F1, F3, F6)."""
    Q = np.c_[q, y]@MU.R; return y-.011*mulus(.5+np.where(_dalam(Q[:, [0, 2]], [_CK]), 1, -1)*jarak_garis(Q[:, [0, 2]], np.vstack([_CK, _CK[:1]]))[0]/.030)
_CK = halusi(P((.385, .462), (.43, .495), (.50, .520), (.58, .537), (.66, .555), (.72, .563), (.768, .553), (.783, .50), (.788, .40), (.788, .30), (.780, .215)), 60); _CK = np.vstack([_CK, [(.5, .10), (.3, .30), (.33, .42)]])
MU.tambah = [_cekungan]
def bumper():
    hl = dict(halus=1e-6); BA2 = BA[kA:]
    kulit('Bumper_Depan', [
        dict(k=[LB, SD, AR[1:][::-1], BA2[::-1], J(BA2[:1], FA), FA, FC, J(FC, BV[::-1]), BV[::-1], J(BV[:1], LB)], M=MU, baris=[MU.X(MU.ke(np.c_[_CK[:52, 0], np.interp(_CK[:52, 0], [.38, .5, .6, .7, .79], [-.72, -.68, -.62, -.555, -.40]), _CK[:52, 1]]))]),
        dict(k=[J(LB[:1], BV), BV, J(BV, GR[::-1]), GR[::-1]], n=(0, -.45, .9), **hl),
        dict(k=[FB, BI[:i_+1], BA[:kA+1], J(BA[kA:kA+1], FB)], n=(.25, -.45, .85), **hl),
        dict(k=[BA, J(BA, BW[::-1]), BW[::-1], BI[i_:][::-1]], n=(.6, -.75, -.15), **hl)], 'Cat', h=.018, celah=.0009, r=.0014, sisip=.012)
