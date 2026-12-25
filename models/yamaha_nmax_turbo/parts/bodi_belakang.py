"""Panel samping dan buntut abu-abu NMAX."""
import numpy as np
from .garis import G, geser, dekat, rata
from .tambal import panel, pot, garis as lurus, sambung
S = {}
def buntut():
    T1, T2, R, Bb, B2, K = (G(n) for n in ('bT1','bT2','bR','bB','bB2','bK')); a = rata(T1[0], B2[0]); m = rata(T1[-1], T2[0]); r = rata(T2[-1], R[0]); u = rata(R[-1], Bb[0]); j = rata(Bb[-1], B2[-1]); T = sambung(geser(T1, a, m), geser(T2, m, r)); R = geser(R, r, u); Bw = sambung(geser(Bb, u, j), geser(B2, a, j)[::-1]); t0, p0 = dekat(Bw, K[0]); t1, p1 = dekat(R, K[-1]); K = geser(K, p0, None); K = sambung(K, lurus(K[-1], pot(R, .12, .12, 2)[0], n=4))
    S.update(T=T, R=R, B=Bw, K=K); tr = dekat(R, K[-1])[0]
    panel('Buntut_Sisi', [dict(sisi=[T, pot(R, 0, tr), K[::-1], pot(Bw, t0, 1)], n=(41, 11), gembung=.002), dict(sisi=[K, pot(R, tr, 1), pot(Bw, 0, t0), K[:1]], n=(41, 21), gembung=.002)], 'Cat', tajam=[K], r=.006)
def samping():
    A, Bq, C, D, E, F, g1 = (G(n) for n in ('sA','sB','sC','sD','sE','sF','sG')); r1, r2 = G('sr'), G('sr2')
    q = [rata(g1[-1], A[0]), rata(A[-1], Bq[0]), rata(Bq[-1], C[0]), rata(C[-1], D[0]), rata(D[-1], E[0]), rata(E[-1], F[0]), rata(F[-1], g1[0])]
    A, Bq, C, D, E, F, g1 = geser(A, q[0], q[1]), geser(Bq, q[1], q[2]), geser(C, q[2], q[3]), geser(D, q[3], q[4]), geser(E, q[4], q[5]), geser(F, q[5], q[6]), geser(g1, q[6], q[0]); m = rata(r1[-1], r2[0]); tg, pg = dekat(g1, r1[0]-[0, .05, 0]); Rr = sambung(lurus(pg, r1[0], n=8), geser(r1, None, m), geser(r2, m, q[3]))
    S.update(sA=sambung(A, Bq), sC=C, sD=D, sF=F, sE=E, sG=g1, sR=Rr)
    panel('Panel_Samping', [dict(sisi=[sambung(A, Bq), C, Rr[::-1], pot(g1, tg, 1)], n=(61, 13), gembung=.001), dict(sisi=[Rr, D, sambung(E, F), pot(g1, 0, tg)], n=(61, 13), gembung=.001)], 'Cat_Samping', tajam=[Rr], r=.006)
def bangun(): buntut(); samping()
