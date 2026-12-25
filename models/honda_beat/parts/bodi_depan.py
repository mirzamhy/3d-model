"""Tameng depan BeAT: sisi kanan/kiri dan moncong tengah, dibangun di antara garis lipatan yang diukur."""
import numpy as np
from .panel import T
from . import common
from .garis import hitung
from .tambal import panel, pot, garis as lurus, sambung, tS, halus, contoh
B = {}
def siapkan():
    if B: return B
    G = {k: np.array(v) for k, v in hitung().items()}; B['G'] = G; p = {k: np.array(v, float) for k, v in T.items()}; B['p'] = p
    return B
def bangun():
    s = siapkan(); G, p = s['G'], s['p']; LL = G['lampu_luar']; a = .46; m = pot(LL, a, a, 2)[0]
    atas = lurus(p['cowl_ats'], p['sekat0'], (0, 0, .003)); sek = lurus(p['sekat0'], p['lamp_ats'], (.006, 0, 0)); i1 = lurus(p['vent_dpn'], m, (.010, 0, 0)); i2 = lurus(p['bahu'], p['siku_bwh'], (.012, 0, 0))
    va = G['vent_a']; l0, la, lb = G['lip_a0'], G['lip_a'], G['lip_b']; kn = lurus(p['vent_dpn'], p['vent_bwh']); k2 = lurus(p['vent_bwh'], p['bahu2']); k3 = lurus(p['bahu2'], p['bahu']); j1 = lurus(p['lamp_sdt'], p['ab']); j2 = lurus(p['ab'], p['lamp_btm']); j3 = lurus(p['lamp_sdt'], p['lamp_btm'])
    dg = G['dagu']; dp = G['dpn']; bw = lurus(p['siku_b'], p['fair_uj'], (0, 0, -.004)); bl = G['blk_a']
    bid = [dict(sisi=[sambung(atas, sek, pot(LL, 0, a)), i1[::-1], va[::-1], atas[:1]], n=(41, 25)),
           dict(sisi=[i1, pot(LL, a, 1), l0[::-1], kn[::-1]], n=(25, 25), gembung=.002),
           dict(sisi=[l0, j1, la[::-1], k2[::-1]], n=(25, 11), gembung=-.004),
           dict(sisi=[la, p['ab'], lb[::-1], k3[::-1]], n=(25, 9), gembung=-.004),
           dict(sisi=[j3, j2[::-1], j1[::-1], p['lamp_sdt']], n=(9, 11)),
           dict(sisi=[lb, j2, dg[::-1], i2[::-1]], n=(25, 11), gembung=.004),
           dict(sisi=[i2, dp[::-1], bw[::-1], bl[::-1]], n=(11, 25), gembung=.004)]
    bid[0]['sisi'] = [atas, sambung(sek, pot(LL, 0, a)), i1[::-1], va[::-1]]; bid[0]['n'] = (25, 25); bid[0]['gembung'] = .007
    bid[2]['n'] = (25, 11); bid[4]['sisi'] = [j1, j2, j3[::-1], p['lamp_sdt']]; bid[4]['n'] = (11, 11)
    panel('Tameng_Sisi', bid, 'Cat', tajam=[l0, la, lb])
    bb = G['bibir']; vs = G['visor']; tgh = lurus(p['visor_uj'], p['cowl_dpn'], (0, -.010, .006)); ld = G['lampu_dlm']; ja, jb = G['jari_ats'], G['jari_bwh']; uj = lurus(p['lipat'], p['cowl_dpn']); BB = sambung(bb, uj); c = .6; d = .42
    kl = pot(BB, c, c, 2)[0]; kj = pot(jb, d, d, 2)[0]; t1 = lurus(p['sein_uj'], kl); t2 = lurus(p['sein_uj'], kj); ats = lurus(p['sekat0'], p['visor0'], (0, 0, .002))
    bid = [dict(sisi=[vs, tgh, BB[::-1], sambung(sek[::-1], ats)], n=(41, 17), gembung=.003),
           dict(sisi=[pot(BB, 0, c), t1[::-1], ld[::-1], p['lamp_ats']], n=(33, 11), gembung=.001),
           dict(sisi=[pot(BB, c, 1), pot(jb, 1, d), t2[::-1], t1], n=(19, 11), gembung=.001),
           dict(sisi=[ja, t2, pot(jb, d, 0), p['jari']], n=(17, 11), gembung=.001)]
    bid[1]['n'] = (25, 11); bid[2]['n'] = (17, 11); bid[3]['n'] = (17, 17)
    panel('Moncong', bid, 'Cat', tajam=[BB], simetris=True, keluar=(0, 1, .4))
    # visor hitam huruf V: bidang tengah lebih tinggi, bidang sisi miring ke moncong
    ct = halus(tS('S1', [(490,574),(515,566),(575,590),(650,638),(740,693),(830,748),(915,811)], 0.), 41); ct[:, 0] = 0; ct[-1] = p['visor_uj']+[0, 0, .001]
    V = contoh(vs, 41); w = np.sin(np.pi*np.linspace(0, 1, 41)**1.3)[:, None]; rg = V+(ct-V)*.42; rg[:, 2] = V[:, 2]+(ct[:, 2]-V[:, 2])*.92; rg[-1] = ct[-1]; bw = V-[.003, 0, .004]; bw[-1] = ct[-1]-[0, 0, .003]
    panel('Visor', [dict(sisi=[ct, ct[-1:], rg[::-1], lurus(rg[0], ct[0])], n=(41, 9)), dict(sisi=[rg, lurus(rg[-1], bw[-1]), bw[::-1], lurus(bw[0], rg[0])], n=(41, 9))], 'Plastik', tajam=[rg], simetris=True, keluar=(0, .5, 1), celah=0)
    # pelat nama dealer + braketnya
    from .bantu import papan
    a, b = tS('S2', [(328,3),(408,50)], 0.); 
    kiri = lambda q, x: (x, q[1], q[2]); W = .098; quad = [kiri(a, -W), kiri(a, W), kiri(b, W-.012), kiri(b, -W+.012)]
    panel('Pelat_Nama', [dict(sisi=[lurus(quad[0], quad[1]), lurus(quad[1], quad[2]), lurus(quad[2], quad[3]), lurus(quad[3], quad[0])], n=(9, 5))], 'Hitam_Kilap', celah=0, tebal=.002, keluar=(0, .6, 1), cermin=False)
    s['pelat_nama'] = quad; k0, k1 = tS('S2', [(305,40),(385,75)], 0.)
    m = (a+b)/2; panel('Braket_Pelat', [dict(sisi=[lurus(kiri(k0, x0), kiri(a*.72+b*.28, x0)), lurus(kiri(a*.72+b*.28, x0), kiri(a*.25+b*.75, x0)), lurus(kiri(a*.25+b*.75, x0), kiri(k1, x0)), lurus(kiri(k1, x0), kiri(k0, x0))], n=(5, 5)) for x0 in (.022,)], 'Plastik', celah=0, tebal=.004)
    spakbor()
def spakbor():
    """Spakbor depan runcing dengan lipatan samping."""
    rg = halus(tS('S2', [(1040,807),(960,741),(850,676),(750,626),(660,589),(560,638),(440,686),(368,742)], [.010,.035,.056,.072,.092,.114,.122,.120]), 61); lw = halus(tS('S2', [(1040,812),(900,792),(750,779),(680,775),(590,787),(480,830),(408,816),(375,752)], [.010,.056,.084,.098,.124,.147,.146,.125]), 61); rg[:, 2] -= .007*np.exp(-((rg[:, 1]-.022)/.030)**2)
    c = rg*[0, 1, 1]+[0, 0, 0]; c[:, 2] += .004*np.sin(np.pi*np.linspace(0, 1, 61))-.016*np.exp(-((c[:, 1]-.022)/.028)**2); md = halus(tS('S2', [(1040,810),(900,745),(805,748),(700,724),(510,697),(400,730),(371,748)], [.010,.058,.086,.108,.138,.140,.123]), 61)
    panel('Spakbor_Depan', [dict(sisi=[c, lurus(c[-1], rg[-1]), rg[::-1], lurus(rg[0], c[0])], n=(61, 13), gembung=.002), dict(sisi=[rg, lurus(rg[-1], md[-1]), md[::-1], lurus(md[0], rg[0])], n=(61, 9)), dict(sisi=[md, lurus(md[-1], lw[-1]), lw[::-1], lurus(lw[0], md[0])], n=(61, 9))], 'Cat', tajam=[rg, md], simetris=True, keluar=(0, .2, 1), celah=0, parent=common.STATE['STEER_EMPTY'], lokal=common.STEER_INV)
