"""Kulit depan NMAX: kowl, sayap bawah, dan tutup garpu, dibentangkan di antara garis lipatan hasil lacak."""
import numpy as np
from . import common
from .garis import G, geser, dekat, rata, t3, pasang, serasi
from .tambal import panel, pot, garis as lurus, sambung, contoh, tetap
S = {}
def siapkan():
    if S: return S
    V = {n: t3(f29=a, f25=b) for n, a, b in (('e',(859,611),(619,603)),('k',(885,600),(638,593)),('pd',(937,646),(685,641)),('f',(841,558),(623,553)),('d',(922,694),(677,688)))}      # titik sudut, terbaca tajam di dua foto
    g = {n: G(n) for n in ('kA','kB','kC','kF','kG','r3')}
    # depan (f32) dan samping (f25) beda sudut 70 derajat: kedalaman terkunci kuat
    r1 = pasang(32, [(1133,457),(1138,445),(1143,425),(1147,403),(1149.5,376)], 25, [(677,458),(700,443),(730,424),(760,406),(790,387),(811,375)], der=3)
    r2 = pasang(32, [(1086,561),(1098,558),(1109,552),(1115,542),(1121,527),(1128,512),(1133,498),(1139,481),(1145,462),(1149,448),(1152,432),(1154,418),(1155,406)], 25, [(636,551),(650,547),(680,522),(700,504),(720,486),(740,463),(760,448),(780,436),(800,424),(820,411),(835,402)], der=5)
    r5 = pasang(32, [(1122,601),(1128,585),(1133,565),(1138.5,545),(1142.5,520),(1147,500),(1150,480),(1153.5,458),(1160,444),(1167,430)], 25, [(638,593),(650,574),(664,554),(690,524),(715,497),(740,470),(757,454),(780,443),(800,435),(818,429)], der=5)
    r3a = pot(g['r3'], 0, dekat(g['r3'], V['pd'])[0], 61)
    q = serasi(dict(kA=g['kA'], kB=g['kB'], kF=g['kF'], kG=g['kG'], r1=r1, r2=r2, r5=r5, r3=r3a), dict(kA=.6, kB=1, kF=.5, kG=.7, r1=1, r2=1.5, r5=1.5, r3=1), lam=2e-4, sisa=.3)
    r1, r2 = q['r1'], q['r2']; g.update(kA=q['kA'], kB=q['kB'], kF=q['kF'], kG=q['kG'], r3=sambung(geser(q['r3'], None, V['pd'], .8), lurus(V['pd'], V['d'])))
    e, k, pd, f, d = (V[n] for n in ('e', 'k', 'pd', 'f', 'd')); a = rata(g['kA'][0], g['kG'][-1]); b = rata(g['kA'][-1], g['kB'][0]); n1 = rata(r2[-1], g['r3'][0]); c = rata(g['kB'][-1], g['kC'][0]); h = rata(g['kF'][-1], g['kG'][0], r1[0]); g['kF'][:, 0] = g['kF'][:, 0]
    K = dict(kA=geser(g['kA'], a, b), kB=geser(g['kB'], b, c), kC=geser(g['kC'], c, d), kF=geser(g['kF'], f, h), kG=geser(g['kG'], h, a), kE=lurus(e, f, n=31), kD=lurus(d, e, n=31), n1=n1, c=c)
    tb, pb = dekat(K['kB'], r1[-1]); K['r1'] = geser(r1, h, pb); K['tb'] = tb; tf, pf = dekat(K['kF'], r2[0]); K['tf'] = tf; K['r2'] = geser(r2, pf, n1)
    R3 = geser(g['r3'], n1, None); t, _ = dekat(R3, pd); R3 = sambung(geser(pot(R3, 0, t, 61), None, pd), lurus(pd, d)[1:]); K['r3'] = R3; tc, pc = dekat(R3, r5[-1]); K['tc'] = tc; K['td'] = dekat(R3, pd)[0]; K['r5'] = geser(r5, k, pc, .7); K['r4a'] = lurus(e, k, n=9); K['r4b'] = lurus(k, pd, n=21); K['e'] = e; K['k'] = k
    # jalur sempit antara r2 dan r5: beda kedalaman dua garis itu dibuat mulus, titik digeser di sepanjang sinar f25 supaya letak di foto tetap
    from .garis import _sinar
    q = K['r5']; o = _sinar(25, np.zeros((1, 2)))[0]*[np.sign(q[0, 0])*np.sign(_sinar(25, np.zeros((1, 2)))[0][0]), 1, 1]; D = np.linalg.norm(q[:, None]-K['r2'][None], axis=2); j = D.argmin(1); u = np.linspace(-1, 1, len(q)); de = q[:, 0]-K['r2'][j, 0]
    c5 = np.polyfit(u, de, 3); xt = q[:, 0]+(np.polyval(c5, u)-de)*np.clip((1-np.abs(u))/.12, 0, 1); K['r5'] = o+(q-o)*((xt-o[0])/(q[:, 0]-o[0]))[:, None]; print('r5 digeser maks mm', round(1000*np.linalg.norm(K['r5']-q, axis=1).max(), 1), 'jarak r2-r5 mm', np.round(1000*D.min(1)[::12]).tolist())
    S.update(K); return S
def kowl():
    k = siapkan(); r3 = k['r3']; r4 = tetap(sambung(contoh(k['r4a'], 9), contoh(k['r4b'], 41)))
    # pasangan titik r2 - r5 lewat titik terdekat (urut), supaya jala di jalur sempit tidak miring
    a2 = contoh(k['r2'], 41); R = contoh(k['r5'], 801); f = np.linalg.norm(a2[:, None]-R[None], axis=2).argmin(1)/800.; u = np.linspace(0, 1, 41); f = f-f[0]*(1-u)**4+(1-f[-1])*u**4; f = np.maximum.accumulate(np.convolve(np.pad(f, 7, 'reflect', reflect_type='odd'), np.ones(15)/15, 'valid')); f = np.cumsum(np.r_[0, np.maximum(np.diff(f), .5/40)]); f /= f[-1]
    r5 = tetap(np.stack([np.interp(f, np.linspace(0, 1, 801), R[:, c]) for c in range(3)], 1)); r5[0], r5[-1] = k['r5'][0], k['r5'][-1]; r2 = tetap(a2)
    dpn = tetap(sambung(contoh(k['r4a'], 9)[::-1], contoh(k['kE'], 5), contoh(pot(k['kF'], 0, k['tf']), 5))); blk = tetap(sambung(contoh(pot(k['kB'], k['tb'], 1), 14), contoh(lurus(k['c'], k['n1']), 4)))
    bid = [dict(sisi=[k['kA'], pot(k['kB'], 0, k['tb']), k['r1'][::-1], k['kG']], n=(41, 9), gembung=.0015),
           dict(sisi=[k['r1'], blk, r2[::-1], pot(k['kF'], k['tf'], 1)], n=(41, 17), gembung=.001),
           dict(sisi=[r2, pot(r3, 0, k['tc']), r5[::-1], dpn], n=(41, 17)),
           dict(sisi=[r5, pot(r3, k['tc'], k['td']), k['r4b'][::-1], k['k'][None]], n=(41, 25), gembung=.0008),
           dict(sisi=[r4, pot(r3, k['td'], 1), k['kD'], k['e'][None]], n=(49, 13), gembung=.0005)]
    kC = k['kC']; e = [0, k['tc'], k['td'], 1]; x = [lurus(pot(kC, t, t, 2)[0], pot(r3, t, t, 2)[0]) for t in e]; x[0] = lurus(k['c'], k['n1'])     # bibir belakang, jumlah titik sama dengan bidang tetangganya
    bid += [dict(sisi=[pot(r3, e[i], e[i+1]), x[i+1][::-1], pot(kC, e[i+1], e[i]), x[i]], n=(m, 4)) for i, m in enumerate((17, 25, 13))]
    panel('Kowl_Sisi', bid, 'Cat', tajam=[k['r1'], r4, r3], r=.0020)
def sayap():
    rendah = lambda P: P-np.array([0, 0, .008])*np.clip((P[:, 1:2]-.56)/.165, 0, 1)     # ekor sayap tepat di bawah karet tepi
    a = rata(G('wC')[0], G('wA2')[0]); A2 = G('wA2'); A = rendah(np.array(G('wA'))); t, p = dekat(A, A2[-1]); A = geser(pot(A, t, 1, 81), A2[-1], None); B = rendah(np.array(G('wB'))); C = G('wC'); C2 = G('wC2'); e = rata(A[-1], B[0]); d = rata(C[-1], C2[-1], B[-1]); A = geser(A, None, e); B = geser(B, e, d); t2, p2 = dekat(A2, C2[0]); C = geser(C, a, d); C2 = geser(C2, p2, d)
    S.update(wA=A, wB=B, wC=C, wC2=C2, wA2=A2); i = int(np.argmax(A[:, 1]*.0-A[:, 2]+(np.arange(len(A)) < 70)*0)); ts = (np.linalg.norm(np.diff(A[:i+1], axis=0), axis=1).sum())/np.linalg.norm(np.diff(A, axis=0), axis=1).sum(); tB, pB = dekat(B, A[i]+[-.02, -.05, -.075])
    q = pot(C2, .72, .72, 2)[0]; ln = lurus(A[i], q)
    bid = [dict(sisi=[pot(A2, 0, t2), pot(C2, 0, .72), lurus(q, pot(C, .72, .72, 2)[0]), pot(C, .72, 0)], n=(5, 33)), dict(sisi=[lurus(pot(C, .72, .72, 2)[0], q), pot(C2, .72, 1), d[None], pot(C, 1, .72)], n=(5, 13)),
           dict(sisi=[pot(A2, t2, 1), pot(A, 0, ts), ln, pot(C2, .72, 0)], n=(17, 33), gembung=.002), dict(sisi=[ln[::-1], lurus(A[i], pB), pot(B, tB, 1), pot(C2, 1, .72)], n=(17, 13), gembung=.002),
           dict(sisi=[pot(A, ts, 1), A[-1:], pot(B, 0, tB), lurus(pB, A[i])], n=(33, 13))]
    panel('Sayap_Bawah', bid, 'Cat', tajam=[C2], kunci=[], r=.004)
def tutup_garpu():
    A, B, C = G('gA'), G('gB'), G('gC'); a, b, c = rata(A[0], C[-1]), rata(A[-1], B[0]), rata(B[-1], C[0]); A, B, C = geser(A, a, b), geser(B, b, c), geser(C, c, a); S.update(gA=A, gB=B, gC=C)
    panel('Tutup_Garpu', [dict(sisi=[A, B, c[None], C], n=(17, 41), gembung=.002)], 'Cat', parent=common.STATE['STEER_EMPTY'], lokal=common.STEER_INV)
def spakbor():
    """Spakbor depan: punggung tengah, lipatan samping, dinding samping gelap, sayap ke tutup garpu."""
    from .garis import bidang
    from .tambal import halus
    C0 = halus(np.array([(0,.066,.5270),(0,.030,.5330),(0,-.0110,.5290),(0,-.0414,.5185),(0,-.0733,.5000),(0,-.1052,.4761),(0,-.153,.4458),(0,-.1817,.4283)]), 61); tip = C0[-1]
    C1 = halus(np.array([(.0747,.0600,.5405),(.0800,.0250,.5240),(.0836,.0079,.5110),(.0780,-.0340,.4950),(.0707,-.0700,.4766),(.0640,-.1100,.4540),(.0589,-.1409,.4346)]), 61)
    lp = halus(np.array([tip,(.022,-.178,.4287),(.042,-.164,.4310),C1[-1]]), 21); ls = halus(np.array([C1[-1],(.075,-.100,.4380),(.092,-.055,.4405),(.102,-.0247,.4416)]), 41); rm = halus(np.array([C1[0],(.0500,.0640,.5390),(.0250,.0650,.5310),C0[0]]), 15); bk = halus(np.array([ls[-1],(.0960,.0060,.4850),C1[0]]), 21)
    panel('Spakbor_Depan', [dict(sisi=[C0, lp, C1[::-1], rm], n=(45, 13), gembung=.002), dict(sisi=[C1[::-1], C1[:1], bk[::-1], ls[::-1]] if 0 else [ls, bk, C1, C1[-1:]], n=(45, 13), gembung=.001)], 'Cat_Gelap', tajam=[C1], r=.005, simetris=True, tebal=.0026, keluar=(0, -.2, 1), parent=common.STATE['STEER_EMPTY'], lokal=common.STEER_INV)
def bangun(): kowl(); sayap(); tutup_garpu(); spakbor()
