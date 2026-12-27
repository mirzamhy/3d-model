"""Bumper depan putih: beberapa bidang yang bertemu tepat di garis lipat terukur (P1 untuk letak x/z, titik sudut 3 foto untuk kedalaman)."""
from .bentuk import *
from .tambal import loft
from .dasar import satu_sisi
N = {k: np.array(v) for k, v in UKUR.items()}
N.update(c3=P(.494, -.897, .560), c4=P(0, -.912, .552), k2=P(.472, -.860, .524), k3=P(0, -.884, .519), g1=P(.495, -.846, .638), g2=P(.386, -.873, .599), g3=P(0, -.888, .594), w4=P(.840, -.449, .351))
def kv(foto, uv, *nama, n=None):
    """Garis foto -> 3D: koordinat dalam (s untuk P1, |x| untuk P7) diambil dari titik sudut yang dilewati, sisanya dari piksel."""
    uv = r(uv) if isinstance(uv, str) else np.atleast_2d(uv); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(uv, axis=0), axis=1))]; ax, c = ('s', 1) if foto in ('P1', 'P5') else ('x', 0)
    T = np.array([N[a] if isinstance(a, str) else a for a in nama]); q = proy(foto, T*([1, 1, 1] if foto in ('P1', 'P5') else [-1, 1, 1])); i = [int(np.linalg.norm(uv-p, axis=1).argmin()) for p in q]; i[0], i[-1] = 0, len(uv)-1; Li = L[i]
    v = np.interp(L, Li, T[:, c]) if len(T) < 3 else pchip_(Li, T[:, c], L); Q = di(foto, uv, **{ax: v}, **({'kiri': False} if foto in ('P1', 'P5') else {})); e = T-Q[i]; Q = Q+np.stack([np.interp(L, Li, e[:, k]) for k in range(3)], 1); return Q if n is None else halusi(Q, n)
def pchip_(X, Y, x):
    """Hermite monoton satu peubah."""
    X, Y, x = np.asarray(X, float), np.asarray(Y, float), np.atleast_1d(x); h = np.diff(X); d = np.diff(Y)/h; m = np.r_[d[0], [0 if a*b <= 0 else 2*a*b/(a+b) for a, b in zip(d[:-1], d[1:])], d[-1]]
    i = np.clip(np.searchsorted(X, x, 'right')-1, 0, len(h)-1); t = (x-X[i])/h[i]; return (2*t**3-3*t*t+1)*Y[i]+(t**3-2*t*t+t)*h[i]*m[i]+(3*t*t-2*t**3)*Y[i+1]+(t**3-t*t)*h[i]*m[i+1]
sb = lambda *L: np.vstack([L[0]]+[l[1:] for l in L[1:]])
LB = kv('P1', '911,623 900,620.5 880,615 860,609 840,603 820,597 800,591 780,585.5 768,581.8 761,580', 'm3', 'm1')
T01 = kv('P1', '758,584 765,589 780,595 800,602.5 820,610 840,618 860,626 878,632 890,636', 'T0', 'T1')
T12 = halusi(kv('P1', '890,636 897,642.5 903,650 906,657', 'T1', 'T2'), 8)
T23 = halusi(kv('P1', '906,657 905,672 900,695 890,725 881,748 878.5,757 877,765', 'T2', 'T3'), 24)
T34 = halusi(kv('P1', '877,765 873,771 867,775 858,777', 'T3', 'T4'), 8); T45 = kv('P1', '858,777 820,783 780,789.5 738,797', 'T4', 'T5', n=12)
F01 = halusi(kv('P1', '911,623 921,629 935,640 945,652 953,663', 'm3', 'F0', 'F1'), 14); F12 = halusi(kv('P1', '953,663 950,680 943,710 934,740 926,768', 'F1', 'F2'), 16)
F24 = halusi(kv('P1', '926,768 921,785 915,797 911,804.5 905,810 898,813', 'F2', 'F3', (N['F4']+[.012, .006, 0])), 14); F45 = kv('P1', '898,813 880,813.5 840,814 746,815', F24[-1], 'F5', n=12)
QL = halusi(kv('P1', '890,636 880,636.5 860,637 820,635 790,633.3 770,634 755,637 742,645 733,655 729,665 725.5,700 724.5,750 726,790 726,815 727,832 729,845', 'T1', 'q1', 'q2', 'q3', 'c1'), 60)
CL = halusi(kv('P1', '729,845 740,849.3 760,855 790,861 830,866.5 855,869 872,868.5 885,864 905,855.5 917,850.5 928,848.3 945,848 1000,848.3', 'c1', 'c2', 'c3', (.355, -.905, .5575)), 50); CC = halusi([CL[-1], (.18, -.911, .5535), (0, -.912, .552)], 10)
KL_ = kv('P1', '1200,868 1100,868 1000,868 945,868 937,868.4 927,870.5 915,878 900,888.5 880,903 868,914 861,922 859.5,926 860,930', 'k3', 'k2', 'k1')
G15 = kv('P1', '898,813 906,811.5 915,808.5 925,803', F24[-1], 'g1', n=6); GL = halusi(kv('P1', '925,803 940,808 960,818 975,825.3 985,828 1000,829', 'g1', 'g2', (.352, -.8745, .597)), 16); GC = halusi([GL[-1], (.18, -.885, .5945), (0, -.888, .594)], 10)
LD = kv('P1', '906,657 890,655 860,652 830,649.8 812,648', 'T2', (.7045, -.727, .919)); LDL = halusi(np.vstack([LD[-1:], [(.755, -.690, .926), (.800, -.655, .925), (.828, -.625, .912), (.843, -.608, .890), (.849, -.601, .85), (.8515, -.600, .78), (.851, -.603, .70)], N['fC'][None]]), 40)
PLS = kv('P1', '812,648 812,654 811,680 809,700 807,722 805.5,736 802,745 794,752.5 770,768 741,787', LD[-1], 'fA', 'fB', 'fC')
AR = np.vstack([ARD[(ARD[:, 1] < -.25) & (ARD[:, 2] > .47)], [N['w3']]]); AR = AR[AR[:, 2].argsort()]; SE = di_sisi(SEMD); SE = SE[SE[:, 2].argsort()]
AR = AR[(AR[:, 2] < SE[0, 2]-.004)]
_dekat = P(*[(SISI.f([(s, z)])[0], s, z) for s, z in ((-.38, .95), (-.42, .88), (-.36, 1.0), (-.44, .80), (-.46, .70), (-.47, .60), (-.47, .50), (-.33, .87))])
_cer = lambda Q: Q[Q[:, 0] > .01]*[-1, 1, 1]
_isi = np.vstack([_dekat, _cer(CC)[::3], _cer(KL_)[:2]])
MS1 = Miring((.72, -.72, .0), np.vstack([T01[::3], QL[::3], CL[::4], CC[::4], KL_[::2], AR[::3], SE[::4], _isi]), halus=2e-6)
BL_ = tembus(MS1, '938,929.5 944,931 960,930.8 1000,930 1040,928.3 1080,925 1110,921.5 1135,918.5', 'P8', .78, 1.0); BL = halusi(np.vstack([N['k1'][None], BL_, N['w3'][None]]), 30)
W1 = kv('P1', '860,930 880,943 906,958', 'k1', 'w1', n=6); W2 = halusi(kv('P1', '906,958 880,961.5 850,960.5 800,957 775,953 760,945', 'w1', 'w2'), 20); W3 = halusi([N['w2'], (.838, -.470, .3505), N['w4']], 6); W4 = halusi([N['w4'], (.866, -.447, .368), N['w3']], 5)
m1T0 = P(N['m1'], N['T0'])
def bumper():
    seT = np.vstack([N['T0'][None], E1[None], SE[::-1]]); T5F = np.vstack([T45[-1:], F45[-1:]]); FC = np.vstack([F45[-1:], [(.860, -.612, .590)], CL[:1]]); hl = dict(halus=1e-6)
    kulit('Bumper_Depan', [
        dict(k=[T01, QL, CL, CC, np.vstack([CC[-1:], KL_[:1]]), KL_, BL, AR, np.vstack([AR[-1:], seT[::-1]])], M=MS1),
        dict(k=[T12, LD, LDL, np.vstack([LDL[-1:], T45[-1:]]), T5F, FC, QL[::-1]], n=(-.25, -1, 0), **hl),
        dict(k=[FC, CL, CC, np.vstack([CC[-1:], GC[-1:]]), GC[::-1], GL[::-1], G15[::-1], F45], n=(.2, -.7, .75), **hl),
        dict(k=[T23, T34, T45, np.vstack([T45[-1:], LDL[-1:]]), PLS[::-1], LD[::-1]], n=(.5, -.85, .05), **hl),
        dict(k=[BL, W4[::-1], W3[::-1], W2[::-1], W1[::-1]], n=(.45, -.45, -.8), **hl)], 'Cat', h=.018, celah=.0009, r=.0014, sisip=.010)
    tf = np.vstack([T12[-1:], F01[-1:]])
    kulit('Bingkai_Muka', [dict(k=[LB, m1T0, T01, T12, tf, F01[::-1]], n=(.35, -.75, .55)), dict(k=[T23, T34, T45, T5F, F45[::-1], F24[::-1], F12[::-1], tf[::-1]], n=(.1, -.95, .2), **hl)], 'Cat', h=.016, celah=.0009, r=.0014, sisip=.014)
