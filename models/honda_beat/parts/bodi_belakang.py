"""Bodi samping belakang BeAT: bidang di antara lipatan terukur."""
import numpy as np
from .bodi_depan import siapkan
from .tambal import panel, pot, garis as lurus, sambung
def bangun():
    s = siapkan(); G, p = s['G'], s['p']; a1, a2, c1, c2, db, ba, bb, lb, lc, lp = (G[k] for k in ('atas1','atas2','c1','c2','dpn_blk','bwh_a','bwh_b','lampu_b','lekukC','lip'))
    tl = lurus(p['bdy_tip'], p['lip1']); ps = lurus(p['puncak'], p['blk_siku'], (.006, 0, 0)); pl = lurus(p['puncak'], p['lekuk_blk']); l1 = lurus(p['lip1'], p['lekuk'])
    bid = [dict(sisi=[a2, tl, lp[::-1], c1[::-1]], n=(41, 41), gembung=.004),
           dict(sisi=[c1, ps, bb, sambung(lb, a1)], n=(41, 17), gembung=.004),
           dict(sisi=[c2, p['blk_uj'], ba, ps[::-1]], n=(41, 17), gembung=.004),
           dict(sisi=[c2, p['blk_uj'], db[::-1], pl[::-1]], n=(41, 7)),
           dict(sisi=[lp, l1, lc[::-1], pl[::-1]], n=(41, 7))]
    panel('Bodi_Samping', bid, 'Cat', tajam=[c1, c2, lp])
