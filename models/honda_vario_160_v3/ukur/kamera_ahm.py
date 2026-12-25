"""Uji kamera foto pabrik AHM memakai titik setang dan titik bodi sekaligus (PnP, panjang lensa bebas).
Titik 3D (x, s, z) dari sinar kamera render; titik foto dibaca manual pada fitur yang sama, skala 1600 px dengan pusat tegak 577."""
import numpy as np
from scipy.optimize import least_squares
k = 1.3212; f_ = lambda x, y: ((x)*k, (y+92)*k)
S = {'lcd_ka': ((-.0532, .378, 1.056), (646, 523)), 'lcd_kn': ((.0532, .378, 1.056), (947, 523)), 'lcd_kb': ((-.0520, .389, 1.031), (650, 593)), 'lcd_kc': ((.0500, .390, 1.031), (943, 593)),
     'tiang': ((-.011, .418, 1.024), (768, 646)), 'tiang2': ((.011, .418, 1.024), (834, 646)), 'lamb': ((-.011, .430, 1.008), (770, 704)), 'lamb2': ((.011, .430, 1.008), (834, 704))}
G = {'sekrup_kr': ((-.088, .397, .880), f_(419, 540)), 'sekrup_kn': ((.088, .397, .880), f_(790, 545)), 'telinga_kr': ((-.230, .316, .905), f_(111, 487)), 'telinga_kn': ((.232, .313, .900), f_(1111, 489)),
     'kunci_jok': ((.142, .349, .795), f_(846, 659)), 'kunci_O': ((.101, .346, .780), f_(780, 690)), 'kunci_seat': ((.086, .345, .785), f_(758, 692))}
def rot(w):
    a = np.linalg.norm(w)+1e-12; u = w/a; K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]]); return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K
f0 = 2747.; C0 = np.array([-.011, 1.2719, 1.4038]); T = np.array([0, .3899, 1.0374]); z = (T-C0)/np.linalg.norm(T-C0); x = np.array([1., 0, 0]); x -= z*(x@z); x /= np.linalg.norm(x); y = np.cross(z, x); y *= np.sign(-y[2]); R0 = np.array([x, y, z])
def proy(p, X, pu=None):
    X = np.asarray(X, float)
    if pu is not None: c = np.array([0, .36, 1.0]); X = (X-c)@rot(np.array([pu[0], 0, 0])).T+c+np.array([0, pu[1], pu[2]])
    Y = (X-C0-p[1:4])@(rot(p[4:7])@R0).T; return np.array([800, 577])+f0*np.exp(p[0])*Y[:, :2]/Y[:, 2:]
A = lambda D: (np.array([v[0] for v in D.values()]), np.array([v[1] for v in D.values()]))
def lap(nm, p, pu=None):
    print(nm, 'f %.0f' % (f0*np.exp(p[0])), 'kamera', (C0+p[1:4]).round(3), 'tunduk %.1f' % np.degrees(np.arcsin(-(rot(p[4:7])@R0)[2][2])), '' if pu is None else 'setang putar %.1f der, geser s %.0f z %.0f mm' % (np.degrees(pu[0]), pu[1]*1e3, pu[2]*1e3))
    for D, q in ((S, pu), (G, None)): X, U = A(D); e = proy(p, X, q)-U; print('   ', ' '.join(f'{n}({a:.0f},{b:.0f})' for n, (a, b) in zip(D, e)))
XS, US = A(S); XG, UG = A(G); jaga = lambda p: np.r_[p[0]*3, p[1:4]*2, p[4:7]*2]
lap('kamera lama', np.zeros(7))
r = least_squares(lambda p: np.r_[(proy(p, XS)-US).ravel(), (proy(p, XG)-UG).ravel()/3, jaga(p)*.2], np.zeros(7), x_scale=[.1, .1, .1, .1, .05, .05, .05]); lap('PnP semua', r.x)
r = least_squares(lambda p: np.r_[(proy(p, XG)-UG).ravel(), jaga(p)], np.zeros(7), x_scale=[.1, .1, .1, .1, .05, .05, .05]); lap('PnP bodi saja', r.x)
r = least_squares(lambda p: np.r_[(proy(p, XS, p[7:])-US).ravel(), (proy(p, XG)-UG).ravel()/3, jaga(p)*.2, p[7]*4, p[8:]*60], np.zeros(10), x_scale=[.1, .1, .1, .1, .05, .05, .05, .05, .01, .01]); lap('PnP + setang bebas', r.x[:7], r.x[7:])
