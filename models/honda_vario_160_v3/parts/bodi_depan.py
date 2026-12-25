"""Bodi depan: kowl atas + pita hitam, sayap, kaca tengah, pelindung lutut, kaki bawah, sumur roda, spakbor."""
import math
from .panel import T, tri, campur, geser, panel, kulit
from . import common
W, K, G = 'Paint_MatteWhite', 'Plastic_MatteBlack', 'Piano_Black'
TEGAS = .5

def titik_depan():
    P = dict(T)
    P['kb1'] = tri(F=(566, 404), A=(828, 338), B=(291, 331), C=(380, 593))
    P['alis1'] = tri(F=(520, 541), A=(915, 459), B=(232, 441))
    P['alis2'] = tri(F=(575, 566), A=(975, 474), B=(171, 465))
    P['b1'] = tri(C=(220, 747), Cm=(120, 757)); P['b0'] = tri(x=0, C=(168, 751))
    P['b2'] = tri(x=.098, C=(300, 697)); P['b3'] = tri(x=.152, C=(437, 628))
    P['c0'] = geser(P['hidung'], 0, .002, .010); P['c1'] = tri(x=.060, C=(160, 783)); P['c2'] = tri(x=.108, C=(240, 772))
    P['rusuk_a'] = tri(F=(438, 470), S=(697, 177), A=(742, 402), B=(385, 387), C=(470, 741))
    P['rusuk_t'] = tri(F=(439, 560), S=(724, 213), A=(802, 484), B=(338, 456))
    P['d2'] = tri(C=(440, 717), x=P['rusuk_a'][0]-.022)
    P['d3'] = tri(C=(518, 712), x=.226); P['uw_atas'] = tri(C=(592, 556), x=.196); P['uw_t'] = tri(C=(655, 578), x=.228); P['uw_rsk'] = tri(C=(642, 594), x=.234)
    P['rk2'] = tri(C=(607, 729), x=.243)
    P['sy_tekuk'] = campur(T['sy_tekuk'], T['sy_rusuk_bwh'], .35)
    P['sy_blk_tgh'] = tri(S=(624, 222), A=(637, 502), B=(481, 465), x=.243)
    P['uc_blk_bwh'] = tri(S=(535, 449), A=(552, 836), B=(583, 817))
    P['uc_bwh_tgh'] = tri(S=(590, 451), A=(655, 866), B=(500, 835), x=.13)
    P['lp_ptg'] = tri(C=(440, 985), x=.200)
    return P

def pilih(P, *n): return {k: P[k] for k in n}

def bangun_depan(P):
    # 1 kowl atas: putih + pita hitam kilap, satu permukaan menerus
    a = pilih(P, 'kaca_ujung','kaca_sudut','kb1','uw_dalam','uw_atas','uw_t','uw_rsk','d3','uw_belakang_bwh','b0','b1','b2','b3','c0','c1','c2','drl_ats_luar','drl_bwh_luar','drl_ujung','d2','lampu_atas','alis1','alis2','hidung')
    kulit(a, {
        'Kowl_Atas': (W, [('kaca_ujung','kaca_sudut','b1','b0'),('kaca_sudut','kb1','b2','b1'),('kb1','uw_dalam','b3','b2'),('uw_dalam','uw_atas','drl_ats_luar','b3'),('uw_atas','uw_t','uw_rsk','drl_ats_luar'),('uw_t','uw_belakang_bwh','d3','uw_rsk'),
                          ('uw_rsk','d3','drl_bwh_luar','drl_ats_luar'),('drl_bwh_luar','d3','d2','drl_ujung'),('drl_ujung','d2','lampu_atas','c2'),
                          ('c2','lampu_atas','alis1'),('c1','c2','alis1','alis2'),('c0','c1','alis2','hidung')]),
        'Pita_Hidung': (G, [('b0','b1','c1','c0'),('b1','b2','c2','c1'),('b2','b3','drl_ujung','c2')]),
        'jendela': (None, [('b3','drl_ats_luar','drl_bwh_luar','drl_ujung')])},
        {('b1','b2'):.25,('kaca_sudut','b1'):.15,('uw_rsk','d3'):.8}, tajam=('b3','drl_ats_luar','drl_bwh_luar','drl_ujung','lampu_atas','uw_belakang_bwh','uw_t'))
    # 2 sayap samping: bidang atas tipis + bidang utama + bidang lampu
    b = pilih(P, 'lampu_atas','d2','d3','uw_belakang_bwh','sy_blk_atas','sy_telinga','rk2','rusuk_a','rusuk_t','lampu_luar','sy_blk_tgh','sy_blk_bwh','sy_ujung_bwh','sy_tekuk','sy_lampu_bwh')
    b['uw_belakang_bwh'] = geser(b['uw_belakang_bwh'], .002, 0, -.001)
    panel('Sayap_Samping', b, [('lampu_atas','d2','rusuk_a','lampu_luar'),('d2','d3','rk2','rusuk_a'),('d3','uw_belakang_bwh','sy_blk_atas','rk2'),('rk2','sy_blk_atas','sy_telinga'),
        ('rusuk_a','rk2','sy_telinga','sy_blk_tgh'),('rusuk_a','sy_blk_tgh','sy_blk_bwh','rusuk_t'),('rusuk_t','sy_blk_bwh','sy_ujung_bwh','sy_tekuk'),
        ('rusuk_a','rusuk_t','lampu_luar'),('rusuk_t','sy_tekuk','sy_lampu_bwh','lampu_luar')],
        {('rusuk_a','rusuk_t'):TEGAS,('rusuk_t','sy_tekuk'):TEGAS,('rusuk_a','rk2'):TEGAS,('rk2','sy_telinga'):TEGAS,('rusuk_a','lampu_luar'):.3}, W, celah=.0011, tajam=('uw_belakang_bwh','lampu_atas'))
    # 3 kaca tengah hitam
    c = dict(t0=P['kaca_atas_t'], l=P['kaca_atas_l'], u=P['kaca_ujung'], sd=P['kaca_sudut'], kb=P['kb1'], dl=P['uw_dalam'])
    c['m0'] = tri(x=0, S=(706, 134), A=(880, 318)); c['ml'] = campur(P['kaca_atas_l'], P['kaca_sudut'], .5, (.002, 0, .006))
    c = {k: geser(v, 0, .002, -.003) if k in ('u','sd','kb','dl') else v for k, v in c.items()}
    panel('Kaca_Tengah', c, [('t0','l','ml','m0'),('m0','ml','sd','u'),('l','dl','kb','ml'),('ml','kb','sd')], {('l','ml'):.6,('ml','sd'):.6}, G, simetris=True, keluar=(0, .6, 1))
    # 4 pelindung lutut: talang gelap + bidang utama
    d = pilih(P, 'pl_blk','uc_ats_blk','uc_ats_dpn')
    d['pk'] = tri(C=(497, 893), x=.213); d['f1'] = tri(C=(535, 927), x=.226); d['f2'] = P['lp_ptg']; d['dp'] = geser(P['sy_ujung_bwh'], -.004, .006, .008); d['bw'] = tri(C=(463, 1085), x=.178)
    d['pa'] = geser(d['pl_blk'], -.006, .004, .016)
    panel('Pelindung_Lutut', d, [('dp','pk','f1','f2'),('pk','pa','pl_blk','f1'),('f2','f1','pl_blk','uc_ats_blk'),('dp','f2','bw'),('f2','uc_ats_blk','uc_ats_dpn','bw')],
          {('f2','f1'):.7,('f1','pl_blk'):.7,('f2','bw'):.5}, K, uv=9)
    # 5 kaki bawah putih
    panel('Kaki_Bawah', pilih(P, 'uc_ats_blk','uc_ats_dpn','uc_siku','uc_tekuk','uc_bwh_dpn','uc_bwh_tgh','uc_blk_bwh','uc_ekor'),
          [('uc_ats_blk','uc_ats_dpn','uc_tekuk','uc_siku'),('uc_siku','uc_tekuk','uc_bwh_dpn','uc_bwh_tgh'),('uc_siku','uc_bwh_tgh','uc_blk_bwh','uc_ekor')], {}, W)
    # 6 sumur roda depan (hitam), dari sayap sampai bawah
    e = pilih(P, 'uc_ats_dpn','uc_tekuk','uc_bwh_dpn')
    e = {k: geser(v, -.0015, .002, 0) for k, v in e.items()}
    e.update(kf=geser(d['dp'], -.003, .010, .004), bw=geser(d['bw'], -.002, .003, 0), t1=(.122, .262, .668), t0=(0, .305, .672), h0=(0, .318, .540), h1=(.105, .262, .545), a0=(0, .10, .676), a1=(.118, .082, .668), m0=(0, .345, .400), m1=(.092, .318, .395), b0=(0, .318, .165))
    panel('Sumur_Roda', e, [('a0','a1','t1','t0'),('t0','t1','h1','h0'),('h0','h1','m1','m0'),('m0','m1','uc_bwh_dpn','b0'),('a1','kf','bw','t1'),('t1','bw','h1'),('h1','bw','uc_ats_dpn','m1'),('m1','uc_ats_dpn','uc_tekuk','uc_bwh_dpn')], {}, K, simetris=True, keluar=(0, 1, 0), celah=0, uv=9)

def bangun_spakbor(P):
    """Spakbor depan, ikut setang."""
    R0 = .2578
    def kt(x, r, g): a = math.radians(g); return (x, -r*math.cos(a), R0+r*math.sin(a))
    q = dict(c1=kt(0,.279,43), c2=kt(0,.287,60), c3=kt(0,.291,82), c4=kt(0,.291,104), c5=kt(0,.287,122),
             s1=kt(.036,.276,44), s2=kt(.052,.281,60), s3=kt(.060,.284,82), s4=kt(.066,.284,103), s5=kt(.072,.281,121),
             e1=kt(.060,.263,47), e2=kt(.080,.243,59), e3=kt(.090,.226,74), sp_blk=P['sp_blk'], bahu=geser(P['sp_bahu'], .004, 0, 0),
             takik=P['sp_takik'], k2=P['sp_kaki'], k1=(.101, .034, .342), l1=(.096, .010, .432))
    em = common.STATE['STEER_EMPTY']; tl = common.STATE.get('_x') or common.STEER_INV
    kulit(q, {'Spakbor_Depan': (W, [('c1','s1','s2','c2'),('c2','s2','s3','c3'),('s1','e1','e2','s2'),('s2','e2','e3','s3'),('s3','e3','l1','bahu'),('l1','k1','k2','takik'),('bahu','l1','takik','sp_blk')]),
              'Spakbor_Sisip': (K, [('c3','s3','s4','c4'),('c4','s4','s5','c5'),('s3','bahu','sp_blk','s4'),('s4','sp_blk','s5')])},
          {('s1','s2'):.2,('s2','s3'):.35,('s3','bahu'):.35,('bahu','l1'):.3}, parent=em, to_local=tl, keluar=(0, .3, 1))
