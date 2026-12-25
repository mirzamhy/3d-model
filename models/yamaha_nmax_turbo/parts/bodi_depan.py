"""Kulit depan NMAX: kowl, sayap bawah, dan tutup garpu, dibentangkan di antara garis lipatan hasil lacak."""
import numpy as np
from . import common
from .garis import G, geser, dekat, rata, t3
from .tambal import panel, pot, garis as lurus, sambung
S = {}
def siapkan():
    if S: return S
    g = {n: G(n) for n in ('kA','kB','kC','kD','kE','kF','kG','r1','r2','r2b','r3','r4')}
    a = rata(g['kA'][0], g['kG'][-1]); b = rata(g['kA'][-1], g['kB'][0]); c = rata(g['kB'][-1], g['kC'][0]); d = rata(g['kC'][-1], g['kD'][0]); e = rata(g['kD'][-1], g['kE'][0]); f = rata(g['kE'][-1], g['kF'][0]); h = rata(g['kF'][-1], g['kG'][0], g['r1'][0])
    K = dict(kA=geser(g['kA'], a, b), kB=geser(g['kB'], b, c), kC=geser(g['kC'], c, d), kD=geser(g['kD'], d, e), kE=geser(g['kE'], e, f), kF=geser(g['kF'], f, h), kG=geser(g['kG'], h, a))
    tb, pb = dekat(K['kB'], g['r1'][-1]); K['r1'] = geser(g['r1'], h, pb); K['tb'] = tb
    tf, pf = dekat(K['kF'], rata(g['r2'][0], g['r2b'][0])); n1 = rata(g['r2'][-1], g['r3'][0]); K['tf'] = tf; K['r2'] = geser(g['r2'], pf, n1); K['r3'] = geser(g['r3'], n1, d)
    tc, pc = dekat(K['r3'], g['r2b'][-1]); K['tc'] = tc; K['r2b'] = geser(g['r2b'], pf, pc); td, pd = dekat(K['r3'], g['r4'][-1]); K['td'] = td; K['r4'] = geser(g['r4'], e, pd); K['n1'] = n1; R2, Rb, R3 = pot(K['r2'], 0, 1, 61), pot(K['r2b'], 0, 1, 61), pot(K['r3'], 0, 1, 61); tt = np.linspace(0, 1, 61)
    tg = np.gradient(R2, axis=0); sm = np.array([R3[np.linalg.norm(R3-r, axis=1).argmin()] for r in R2])-R2; nn = np.cross(tg, sm); nn /= np.linalg.norm(nn, axis=1)[:, None]+1e-9; nn *= np.sign(nn[:, :1]+1e-9); nn = nn[6:55].mean(0); nn /= np.linalg.norm(nn)      # alur dangkal: 2,5 mm di bawah bidang r2-r3
    q = np.array([R2[np.linalg.norm(R2-r, axis=1).argmin()] for r in Rb]); K['r2b'] = Rb-((Rb-q)@nn)[:, None]*nn-nn*.0025*np.sin(np.pi*tt)[:, None]; K['r2b'][0], K['r2b'][-1] = pf, pc
    K['c'] = c
    S.update(K); return S
def kowl():
    k = siapkan(); r3 = k['r3']
    bid = [dict(sisi=[k['kA'], pot(k['kB'], 0, k['tb']), k['r1'][::-1], k['kG']], n=(33, 9), gembung=.002),
           dict(sisi=[k['r1'], sambung(pot(k['kB'], k['tb'], 1), lurus(k['c'], k['n1'])), k['r2'][::-1], pot(k['kF'], k['tf'], 1)], n=(33, 17), gembung=.002),
           dict(sisi=[k['r2'], pot(r3, 0, k['tc']), k['r2b'][::-1], k['r2'][:1]], n=(33, 7)),
           dict(sisi=[k['r2b'], pot(r3, k['tc'], k['td']), k['r4'][::-1], sambung(k['kE'], pot(k['kF'], 0, k['tf']))], n=(33, 25), gembung=.002),
           dict(sisi=[k['r4'], pot(r3, k['td'], 1), k['kD'], k['r4'][:1]], n=(33, 13), gembung=.001),
           ]
    kC = k['kC']; e = [0, k['tc'], k['td'], 1]; x = [lurus(pot(kC, t, t, 2)[0], pot(r3, t, t, 2)[0]) for t in e]; x[0] = lurus(k['c'], k['n1'])     # bibir belakang, jumlah titik sama dengan bidang tetangganya
    bid += [dict(sisi=[pot(r3, e[i], e[i+1]), x[i+1][::-1], pot(kC, e[i+1], e[i]), x[i]], n=(m, 4)) for i, m in enumerate((7, 25, 13))]
    panel('Kowl_Sisi', bid, 'Cat', tajam=[k['r1'], k['r2'], k['r2b'], k['r4'], r3], r=.003)
def sayap():
    a = rata(G('wC')[0], G('wA2')[0]); A2 = G('wA2'); A = G('wA'); t, p = dekat(A, A2[-1]); A = geser(pot(A, t, 1, 81), A2[-1], None); B = G('wB'); C = G('wC'); C2 = G('wC2'); e = rata(A[-1], B[0]); d = rata(C[-1], C2[-1], B[-1]); A = geser(A, None, e); B = geser(B, e, d); t2, p2 = dekat(A2, C2[0]); C = geser(C, a, d); C2 = geser(C2, p2, d)
    S.update(wA=A, wB=B, wC=C, wC2=C2, wA2=A2); i = int(np.argmax(A[:, 1]*.0-A[:, 2]+(np.arange(len(A)) < 70)*0)); ts = (np.linalg.norm(np.diff(A[:i+1], axis=0), axis=1).sum())/np.linalg.norm(np.diff(A, axis=0), axis=1).sum(); tB, pB = dekat(B, A[i]+[-.02, -.05, -.075])
    q = pot(C2, .72, .72, 2)[0]; ln = lurus(A[i], q)
    bid = [dict(sisi=[pot(A2, 0, t2), pot(C2, 0, .72), lurus(q, pot(C, .72, .72, 2)[0]), pot(C, .72, 0)], n=(5, 33)), dict(sisi=[lurus(pot(C, .72, .72, 2)[0], q), pot(C2, .72, 1), d[None], pot(C, 1, .72)], n=(5, 13)),
           dict(sisi=[pot(A2, t2, 1), pot(A, 0, ts), ln, pot(C2, .72, 0)], n=(17, 33), gembung=.002), dict(sisi=[ln[::-1], lurus(A[i], pB), pot(B, tB, 1), pot(C2, 1, .72)], n=(17, 13), gembung=.002),
           dict(sisi=[pot(A, ts, 1), A[-1:], pot(B, 0, tB), lurus(pB, A[i])], n=(33, 13))]
    panel('Sayap_Bawah', bid, 'Cat', tajam=[C2], kunci=[], r=.004)
def tutup_garpu():
    A, B, C = G('gA'), G('gB'), G('gC'); a, b, c = rata(A[0], C[-1]), rata(A[-1], B[0]), rata(B[-1], C[0]); A, B, C = geser(A, a, b), geser(B, b, c), geser(C, c, a); S.update(gA=A, gB=B, gC=C)
    panel('Tutup_Garpu', [dict(sisi=[A, B, c[None], C], n=(17, 41), gembung=.002)], 'Cat', parent=common.STATE['STEER_EMPTY'], lokal=common.STEER_INV)
def bangun(): kowl(); sayap(); tutup_garpu()
