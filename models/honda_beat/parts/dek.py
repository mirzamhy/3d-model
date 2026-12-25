"""Dalaman BeAT: konsol kunci segi enam (kanan), kantong terbuka (kiri), laci bertutup, pelat tengah, bingkai hitam, sill, lantai, kolom jok."""
import numpy as np
from .bodi_depan import siapkan
from .tambal import panel, pot, garis as lurus, sambung, tS, halus, contoh, ubah, sub, kotakan, L
K = {}; g = lurus
N3 = lambda *p: np.array(p, float)
def A3(x, s, z):
    """Titik dek diukur dengan kamera S lama (4,5 m). Pergeseran ke kamera 7,5 m ini cocok ke 24 titik bersama, sisa rata-rata 0,5 mm."""
    a = abs(x); return np.array([x*(1+(12.9+33*s+14.4*z)/1000), s+(1.2-10.4*a+4.3*s+1.5*z)/1000, z+(-4.3-3.7*a-1.4*s+13.9*z)/1000])
m1 = np.array([-1, 1, 1.])
def cermin(bid): return [dict(b, sisi=[np.atleast_2d(np.array(c, float))*m1 for c in b['sisi']]) for b in bid]
def bangun():
    s = siapkan(); G, p = s['G'], s['p']; va = G['vent_a']+[-.0045, .002, -.003]; vd, vb = va[-1], p['vent_bwh']+[-.0045, .002, .001]; t1 = .30; v1 = pot(va, t1, t1, 2)[0]
    H, C0, L1 = A3(.020, .402, .834), A3(0, .4045, .831), A3(.038, .349, .716); A, Ab, C = A3(.075, .335, .875), A3(.068, .3235, .838), va[0]+[0, .002, 0]
    TA = A3(.171, .285, .742); tul, rD, rL = A3(.044, .324, .621), A3(.076, .296, .575), A3(.158, .301, .624); N_, M_, K_ = A3(.045, .356, .704), A3(.110, .322, .664), A3(.163, .325, .690)
    # --- tulang tengah (muka belakang sempit)
    cH = lurus(H, L1); c0 = lurus(C0, A3(0, .351, .716)); plb = A3(.047, .430, .288); t0, p0 = A3(0, .326, .622), A3(0, .433, .286)
    panel('Dek_Tulang', [dict(sisi=[c0, lurus(c0[-1], L1), cH[::-1], lurus(H, C0)], n=(17, 7))], 'Plastik', tajam=[], simetris=True, keluar=(0, -1, 0), celah=0)
    # --- konsol kanan
    P = [Ab, A3(.136, .290, .835), A3(.134, .303, .772), A3(.110, .315, .766), A3(.062, .345, .766), A3(.055, .350, .777), A3(.056, .343, .816)]; Hm = cH[7]; h1, h2 = cH[:8], cH[7:]; B1, B2 = A3(.074, .322, .735), A3(.128, .304, .736); g = lurus
    ga = g(H, A, (0, 0, .002)); kon = [dict(sisi=[ga, sambung(g(A, P[0]), g(P[0], P[6]), g(P[6], P[5])), g(P[5], Hm), h1[::-1]], n=(11, 17)),
        dict(sisi=[g(Hm, P[5]), g(P[5], P[4]), g(P[4], B1), sambung(g(B1, L1), h2[::-1])], n=(11, 9)),
        dict(sisi=[sambung(g(P[4], P[3]), g(P[3], P[2])), g(P[2], B2), g(B2, B1), g(B1, P[4])], n=(13, 11)),
        dict(sisi=[sambung(g(P[1], P[2]), g(P[2], B2)), sambung(g(B2, TA), g(TA, vb), g(vb, vd)), pot(va, 1, t1), g(v1, P[1])], n=(17, 17)),
        dict(sisi=[g(A, C), pot(va, 0, t1), g(v1, P[1]), sambung(g(P[1], P[0]), g(P[0], A))], n=(13, 13))]
    pl = dict(sisi=[g(P[0], P[1]), g(P[1], P[2]), sambung(g(P[2], P[3]), g(P[3], P[4])), sambung(g(P[4], P[5]), g(P[5], P[6]), g(P[6], P[0]))], n=(13, 13)); nrm = np.cross(P[1]-P[0], P[2]-P[1]); nrm /= np.linalg.norm(nrm); nrm *= np.sign(nrm[1]); K['pelat'] = (np.mean(P[:3]+[P[4]], 0), nrm)
    plk = L(*P); tut = plk.mean(0)
    naik = ubah([pl], lambda q: q+(tut-q)*.05+nrm*.0035); kc = [g(P[i], P[(i+1) % 7]) for i in range(7)]
    panel('Konsol_Kanan', kon, 'Plastik', tajam=kc+[g(A, P[0]), g(v1, P[1])], cermin=False, keluar=(0, 1, 0), celah=0); panel('Konsol_Pelat', naik, 'Plastik', cermin=False, keluar=(0, 1, 0), celah=0, r=0)
    rk = [dict(sisi=[g(a, b), g(b, b+(tut-b)*.05+nrm*.0035), g(b+(tut-b)*.05+nrm*.0035, a+(tut-a)*.05+nrm*.0035), g(a+(tut-a)*.05+nrm*.0035, a)], n=(7, 3)) for a, b in zip(P, P[1:]+P[:1])]; panel('Konsol_Pelat_Tepi', rk, 'Plastik', cermin=False, keluar=(0, 1, 0), celah=0, tebal=.001, bevel=0)
    # tutup servis segi lima di kanan konsol
    b4 = kon[3]; panel('Tutup_Servis', [sub(b4, .22, .80, .22, .58, (0, .0014, .0004))], 'Plastik', cermin=False, keluar=(0, 1, 0), tebal=.0016)
    # --- laci bertutup kanan
    ats = sambung(g(L1, B1), g(B1, B2), g(B2, TA)); md = sambung(g(N_, A3(.080, .328, .697)), g(A3(.080, .328, .697), K_)); bwh = sambung(g(tul, rD), g(rD, rL)); lc = [dict(sisi=[ats, g(TA, K_), md[::-1], g(N_, L1)], n=(33, 9)), dict(sisi=[md, g(K_, rL), bwh[::-1], g(tul, N_)], n=(33, 13))]
    panel('Laci_Muka', lc, 'Plastik', tajam=[md], cermin=False, keluar=(0, 1, 0), celah=0)
    n0 = (0, .0018, .0008); lid = [sub(lc[0], .26, .93, .22, 1, n0), sub(lc[1], .26, .93, 0, .62, n0)]; panel('Laci_Tutup', lid, 'Plastik', tajam=[lid[0]['sisi'][2]], cermin=False, keluar=(0, 1, 0), tebal=.0020); panel('Laci_Tombol', [sub(lid[0], .60, .84, .22, .86, (0, .0012, .0008))], 'Satin_Hitam', cermin=False, keluar=(0, 1, 0), tebal=.0022)
    # --- kantong kiri
    kB, bM, bB, bK = A3(.100, .207, .742), A3(.048, .305, .610), A3(.088, .205, .622), A3(.160, .262, .640); rK, rT, rM = A3(.166, .297, .723), A3(.114, .300, .678), A3(.045, .346, .714); rm = sambung(g(rK, rT), g(rT, rM)); jl = sambung(g(vd, vb), g(vb, p['bahu2']+[-.006, .002, .002]), g(p['bahu2']+[-.006, .002, .002], rK))
    kr = [dict(sisi=[ga, g(A, Ab), g(Ab, L1), cH[::-1]], n=(11, 17)), dict(sisi=[g(A, C), pot(va, 0, t1), g(v1, Ab), g(Ab, A)], n=(13, 9)), dict(sisi=[g(Ab, v1), pot(va, t1, 1), g(vd, kB, (0, 0, .004)), g(kB, Ab)], n=(13, 17)),
        dict(sisi=[g(Ab, L1), g(L1, bM), g(bM, bB), sambung(g(bB, kB), g(kB, Ab))], n=(17, 17)), dict(sisi=[jl, g(rK, bK), g(bK, bB), sambung(g(bB, kB), g(kB, vd))], n=(17, 17)),
        dict(sisi=[rm, g(rM, bM), g(bM, bK, (0, -.004, 0)), g(bK, rK)], n=(25, 9)), dict(sisi=[g(bM, bK, (0, -.004, 0)), g(bK, bB), g(bB, bM), bM], n=(9, 9))]
    panel('Kantong_Kiri', cermin(kr[:5]), 'Plastik', tajam=[g(A, Ab)*m1, g(Ab, v1)*m1, g(Ab, L1)*m1, g(vd, kB, (0, 0, .004))*m1, g(kB, Ab)*m1], cermin=False, keluar=(0, 1, 0), celah=0); panel('Kantong_Dasar', cermin(kr[5:]), 'Plastik', cermin=False, keluar=(0, 0, 1), celah=0)
    km = sambung(g(K_, M_), g(M_, N_)); bb = bwh[::-1]; rim = [dict(sisi=[rm, g(rM, N_), km[::-1], g(K_, rK)], n=(33, 5)), dict(sisi=[km, g(N_, tul), bwh, g(rL, K_)], n=(33, 13))]; panel('Bibir_Kantong', cermin(rim), 'Plastik', tajam=[km*m1], cermin=False, keluar=(0, 1, .3), celah=0)
    # muka tengah tempat kait + pelat berbahan tekstur
    panel('Dek_Tengah', [dict(sisi=[lurus(A3(0, .358, .704), N_), g(N_, tul), g(tul, t0), g(t0, A3(0, .358, .704))], n=(7, 13)), dict(sisi=[g(A3(0, .351, .716), L1), g(L1, N_), g(N_, A3(0, .358, .704)), g(A3(0, .358, .704), A3(0, .351, .716))], n=(7, 5))], 'Plastik', simetris=True, keluar=(0, -1, 0), celah=0)
    # --- pelat tengah bawah, ceruk kaki, bingkai
    st = A3(.040, .3585, .503); pls = sambung(g(tul, st), g(st, plb)); c1 = g(t0, p0); r2 = A3(.082, .388, .288); r3 = A3(.150, .372, .288); bl = np.array(G['blk_a']); sb = p['siku_b']; S1, S2, S3 = A3(.195, .300, .345), A3(.198, .312, .287), A3(.200, .339, .259)
    TOa = sambung(g(p['bahu2'], p['bahu']), bl)+[-.0015, .0035, 0]; TOb = sambung(g(sb+[-.0015, .0035, 0], S1), g(S1, S2), g(S2, S3)); ti = contoh(bl, 30)+[-.032, .027, 0]; ti = halus(np.vstack([K_, ti[4::5], A3(.166, .322, .345), A3(.172, .338, .292)]), 50); TIa = np.vstack([g(TA, K_, (0, .006, 0)), ti[1:]])
    TO = sambung(TOa, TOb); panel('Bingkai_Dek', [dict(sisi=[TO, g(S3, ti[-1]), TIa[::-1], g(TA, TO[0])], n=(61, 7))], 'Plastik', celah=0, keluar=(0, -1, 0))
    dj = sambung(rL[None], ti[2:]); rb = g(rL, r3, (0, -.010, 0)); cd = g(rD, r2, (0, -.006, 0))
    panel('Dek_Ceruk', [dict(sisi=[c1, g(p0, plb), pls[::-1], g(tul, t0)], n=(33, 7)), dict(sisi=[pls, g(plb, r2), cd[::-1], g(rD, tul)], n=(33, 7)), dict(sisi=[cd, g(r2, r3), rb[::-1], g(rL, rD)], n=(33, 13)), dict(sisi=[rb, g(r3, ti[-1]), dj[::-1], rL], n=(33, 7))], 'Plastik', tajam=[pls, cd, rb], simetris=True, keluar=(0, -1, 0), celah=0)
    tx = sub(dict(sisi=[cd, g(r2, r3), rb[::-1], g(rL, rD)], n=(17, 9)), .42, .97, .10, .90, (0, .0008, 0)); panel('Ceruk_Tekstur', [tx], 'Plastik_Tekstur', tebal=.0012, bevel=.0004, uv=45., keluar=(0, -1, 0))
    K.update(p0=p0, S3=S3, S2=S2, tI=ti[-1]); sill(p, S1, S2, S3, sb, G); kolom(p, G); pernik(p, lid)
def sill(p, S1, S2, S3, sb, G):
    fu = p['fair_uj']+[-.002, .003, 0]; fr = sambung(lurus(fu, A3(.180, .266, .340)), lurus(A3(.180, .266, .340), A3(.120, .268, .178))); br = A3(.150, .288, .1775)
    dl = sambung(lurus(sb, S1), lurus(S1, S2), lurus(S2, S3)); fd = lurus(S3, br); panel('Sill_Depan', [dict(sisi=[dl, fd, lurus(br, A3(.120, .268, .178)), sambung(fr[::-1], lurus(fu, sb))], n=(33, 13))], 'Plastik', celah=.0004)
    # dinding belakang roda depan + penutup atas roda
    tg = halus([(0,.060,.600),(0,.140,.583),(0,.215,.520),(0,.258,.430),(0,.270,.340)], 40); tb = lurus(tg[-1], A3(0, .272, .185)); dp = np.array(G['dpn'])[::-1]+[-.003, .002, 0]; dg = np.array(G['dagu'])+[-.003, 0, .001]; tepi = sambung(dg[::-1], dp+(dg[0]-dp[0]), lurus(dp[-1]+(dg[0]-dp[0]), fu))
    panel('Penutup_Roda', [dict(sisi=[tg, lurus(tg[-1], fr[len(fr)//2-1], (0, -.004, 0)), sambung(tepi, fr[:len(fr)//2])[::-1], lurus(tepi[0], tg[0], (0, 0, .004))], n=(97, 41)), dict(sisi=[tb, lurus(tb[-1], fr[-1]), fr[len(fr)//2-1:][::-1], lurus(fr[len(fr)//2-1], tg[-1], (0, -.004, 0))], n=(17, 41))], 'Plastik', simetris=True, keluar=(0, 1, -.5), celah=-.002)
    # sill samping: kanan panjang, kiri lebih pendek (dudukan standar)
    a = halus(tS('S6', [(1012,512),(1000,488),(800,440),(600,405),(420,376),(290,352),(75,341)], [.206,.206,.206,.206,.206,.206,.204]), 61); a[0] = S3; mid = halus(tS('S6', [(1040,560),(850,500),(500,462),(230,440),(118,418)], [.196,.210,.212,.211,.209]), 61); b = halus(tS('S6', [(1110,645),(1010,667),(800,668),(500,667),(290,664)], [.154,.136,.134,.134,.134]), 61); b[0] = br; mid[0] = (S3+br)/2+[.006, 0, 0]
    uj = [a[-1], mid[-1], b[-1]]
    def bagi(f):
        me, be = pot(mid, f, f, 2)[0], pot(b, f, f, 2)[0]; F_ = (mid[0]+b[0])/2; q = tS('S6', [(830,612)], .176)[0]; e = lambda k: me*(1-k)+be*k; P0, P1 = e(.16), e(.62); K['lekuk'] = [g(P0, q), g(q, P1)]; pi = g(P0, P1, (-.007, .001, 0)); fq = g(F_, q)
        h = .24; mh, ah, bh = (pot(c_, h, h, 2)[0] for c_ in (mid, a, b)); af, mf = pot(a, f, f, 2)[0], me      # semua bidang bertemu di q dengan jumlah titik sama
        return [dict(sisi=[pot(a, 0, h, 41), g(ah, mh), pot(mid, h, 0, 41), g(mid[0], a[0])], n=(13, 9)), dict(sisi=[pot(a, h, f, 41), g(af, mf), pot(mid, f, h, 41), g(mh, ah)], n=(31, 9)),
            dict(sisi=[pot(mid, 0, h, 41), g(mh, q), fq[::-1], g(F_, mid[0])], n=(13, 9)), dict(sisi=[pot(mid, h, f, 41), g(me, P0), g(P0, q), g(q, mh)], n=(31, 9)),
            dict(sisi=[pi, g(P1, q), q, g(q, P0)], n=(13, 31)), dict(sisi=[fq, g(q, bh), pot(b, h, 0, 41), g(b[0], F_)], n=(13, 9)), dict(sisi=[g(q, P1), g(P1, be), pot(b, f, h, 41), g(bh, q)], n=(31, 9))]
    kn = bagi(1.); panel('Sill_Kanan', kn, 'Plastik', tajam=[mid]+K['lekuk'], cermin=False, celah=.0004); kl = bagi(.86); panel('Sill_Kiri', cermin(kl), 'Plastik', tajam=[pot(mid, 0, .86)*m1]+[x*m1 for x in K['lekuk']], cermin=False, keluar=(-1, 0, 0), celah=.0004); K['sill'] = (a, mid, b)
    q = [A3(0, .285, .176), A3(0, .720, .160)]; bb = np.vstack([A3(.120, .268, .178), b]); panel('Kolong', [dict(sisi=[lurus(q[0], q[1]), lurus(q[1], b[-1]), bb[::-1], lurus(bb[0], q[0])], n=(41, 9))], 'Plastik', simetris=True, keluar=(0, 0, -1), celah=0)
    # lantai karet + bibir
    fl = a+[-.026, 0, -.006]; fl = np.vstack([K['tI']+[-.004, .006, -.002], fl[(fl[:, 1] > .37)]]); cs = np.linspace(.425, .822, 61); cz = np.interp(cs, a[np.argsort(a[:, 1]), 1], a[np.argsort(a[:, 1]), 2])-.007; c = np.stack([cs*0, cs, cz], 1); panel('Lantai_Karet', [dict(sisi=[c, lurus(c[-1], fl[-1]), fl[::-1], lurus(fl[0], c[0])], n=(49, 17))], 'Lantai_Karet', simetris=True, keluar=(0, 0, 1), celah=0, tebal=.004, uv=8.)
    ab = a[a[:, 1] > .335]; fb = contoh(fl, 61); panel('Bibir_Lantai', [dict(sisi=[a, lurus(a[-1], fb[-1]), fb[::-1], lurus(fb[0], a[0])], n=(49, 5))], 'Plastik', keluar=(0, 0, 1), celah=-.0006)
def kolom(p, G):
    """Kolom di bawah jok. Jahitan, garis tekstur, dan siluet kanan-kiri diukur dari foto S dan D."""
    c = halus([(0,.6135,.583),(0,.618,.566),(0,.618,.550),(0,.622,.530),(0,.635,.505),(0,.644,.483),(0,.646,.468),(0,.642,.443),(0,.632,.414),(0,.617,.367),(0,.603,.324),(0,.598,.302)], 61)
    w = np.interp(c[:, 2], [.302, .33, .36, .40, .43, .486, .516, .55, .583], [.040, .042, .045, .046, .044, .032, .024, .022, .016]); w = np.convolve(np.pad(w, 5, 'edge'), np.ones(11)/11, 'valid'); m = c+np.stack([w, w*.055, w*0], 1)
    sm = halus([(.045,.612,.583),(.062,.6125,.580),(.090,.628,.566),(.102,.645,.552),(.110,.673,.508),(.117,.679,.469),(.129,.677,.440)], 41); te = halus([(.129,.677,.440),(.110,.655,.436),(.088,.642,.414),(.073,.622,.365),(.066,.608,.328),(.064,.603,.302)], 41); tb = g(te[0], te[8]); K['jahit'] = sm
    ka = pot(m, 0, .60); kb = pot(m, .60, 1); cs = contoh(np.vstack([sm, te[1:9]]), 41); te2 = te[8:]
    panel('Kolom_Jok', [dict(sisi=[c, g(c[-1], m[-1]), m[::-1], g(m[0], c[0])], n=(41, 7)), dict(sisi=[ka, g(ka[-1], te2[0]), cs[::-1], g(sm[0], ka[0])], n=(33, 13), gembung=.003), dict(sisi=[kb, g(kb[-1], te2[-1]), te2[::-1], g(te2[0], kb[0])], n=(21, 13), gembung=.002)], 'Plastik', simetris=True, keluar=(0, -1, 0), celah=0)
    j = [-.003, .001, 0]; db = np.array(G['dpn_blk'])+j; lc = np.array(G['lekukC'])+[-.008, 0, .002]; tp = N3(.140, .684, .5665); tE = p['bdy_tip']+[-.004, 0, -.002]; i0 = int(np.linalg.norm(db-tS('S4', [(443,672)], .19)[0], axis=1).argmin()); ln = g(tp, db[i0], (.003, 0, -.003)); i6 = 24; dk = N3(.123, .637, .3205); da = db[i6]
    panel('Samping_Tekstur', [dict(sisi=[lc, g(lc[-1], tp), ln, db[:i0+1][::-1]], n=(25, 13))], 'Plastik_Tekstur', uv=45., celah=-.0008)
    # jalur di bawah jok (garis lipat bertemu jahitan di .104,.644,.549)
    bj = sambung(g(sm[0], N3(.100, .660, .592)), g(N3(.100, .660, .592), tE)); lk = contoh(np.vstack([sm[:16]]), 21); ls = g(sm[15], tp, (0, 0, .002)); sb = np.vstack([sm[15:], te[1:3]]); sb = halus(sm[15:], 41); bt = halus([te[0], (.150, .668, .400) if False else (te[0]*.5+da*.5+[.004, 0, .004]), da], 21)
    panel('Samping_Jok', [dict(sisi=[bj, g(tE, tp), ls[::-1], lk[::-1]], n=(25, 11)), dict(sisi=[ls, sambung(ln, db[i0:i6+1]), bt[::-1], sb[::-1]], n=(25, 41), gembung=-.007)], 'Plastik', tajam=[ls], celah=-.0006)
    # panel tekstur di bawah garis lipat, menyambung sampai kaki kolom
    dw = sambung(db[i6:], g(db[-1], dk)); kk = g(dk, te[-1]); pt = dict(sisi=[bt, dw, kk, te[::-1]], n=(17, 33)); panel('Kolom_Bawah', [pt], 'Plastik', celah=0); q = sub(pt, .18, .90, .07, .93, (.0010, -.0009, 0)); panel('Kolom_Bawah_Tekstur', [q], 'Plastik_Tekstur', uv=45., tebal=.0012, cermin=True)
    # panel hitam bertekstur di bawah bodi
    ba = np.array(G['bwh_a'])[::-1]+[-.003, 0, .002]; bw = halus(tS('S11', [(20,112),(88,172),(160,280),(240,388),(330,452),(640,462),(880,500),(1118,586)], [.196,.194,.190,.186,.180,.170,.155,.124]), 61); bd = dict(sisi=[ba, lurus(ba[-1], bw[-1]), bw[::-1], lurus(bw[0], ba[0])], n=(49, 11)); panel('Samping_Bawah', [bd], 'Plastik', celah=0)
    panel('Samping_Bawah_Tekstur', [sub(bd, .10, .60, .16, .84, (.0009, 0, 0))], 'Plastik_Tekstur', uv=45., tebal=.0012)
def pernik(p, lid):
    from .common import B, new_obj, bmesh, Vector
    from .alat import baut
    bt = bmesh.new()
    for sx in (1, -1): q = p['lubang']; baut(bt, B(sx*(q[0]+.0045), q[1], q[2]), Vector((sx, 0, .1)), .0062, .0024, 'plus')
    new_obj('Baut_Sill', bt, 'Satin_Hitam', sharp_angle=30)
