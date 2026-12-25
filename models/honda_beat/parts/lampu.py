"""Lampu depan (sein + lampu utama LED jadi satu kaca) dan lampu belakang BeAT."""
import math
import bmesh, bpy, numpy as np
from . import common
from .bodi_depan import siapkan
from .tambal import panel, pot, garis as lurus, sambung, tS, halus, contoh, ubah, sub
from .common import HALF_WB
def dalam(p, d=.030, k=.97): return np.array([p[0]*k, p[1]+d, p[2]])
def lampu_depan():
    s = siapkan(); G, p = s['G'], s['p']; LL = G['lampu_luar']; ld, ja, jb = G['lampu_dlm'], G['jari_ats'], G['jari_bwh']
    d = np.linalg.norm(contoh(LL, 200)-p['jari'], axis=1); a = d.argmin()/199; m = pot(LL, a, a, 2)[0]; t = lurus(m, p['jari'])
    prof = halus(tS('S2', [(735,438),(724,478),(700,515),(672,548),(645,566)], 0.), 20); prof[:, 0] = 0; prof[0] = p['cowl_dpn']
    li = lurus(p['lamp_sdt'], p['cowl_dpn'], (.004, -.014, 0)); bw = lurus(prof[-1], p['lamp_btm'], (.006, -.012, 0)); sm = lurus(p['lamp_sdt'], p['lamp_btm'])
    atas = [dict(sisi=[pot(LL, 0, a), t, ja, ld[::-1]], n=(25, 25))]
    bwh = [dict(sisi=[pot(LL, a, 1), li, jb[::-1], t[::-1]], n=(25, 17), gembung=.002), dict(sisi=[li, prof, bw, sm[::-1]], n=(17, 17), gembung=.003)]
    g = lambda P: P+np.array([-.0012, .0024, -.0012])
    panel('Kaca_Sein_Depan', ubah(atas, g), 'Kaca_Lampu', celah=-.0012, tebal=.0014, bevel=0, keluar=(.6, 1, .5)); panel('Kaca_Lampu_Depan', ubah(bwh, g), 'Kaca_Lampu', celah=-.0012, tebal=.0014, bevel=0, simetris=True, keluar=(0, 1, .2))
    tk = ubah(atas, lambda P: dalam(P, .012, .980)-[0, 0, .003]); panel('Lensa_Sein_Depan', [sub(tk[0], .05, .95, .08, .50)], 'Kaca_Sein', celah=0, tebal=.0012, bevel=0, keluar=(.6, 1, .5))
    # mangkuk belakang krom
    panel('Mangkuk_Sein', ubah(atas, lambda P: dalam(P, .026, .965)-[0, 0, .012]), 'Reflektor', celah=-.004, tebal=.0015, bevel=0, keluar=(.6, 1, .5)); panel('Mangkuk_Lampu', ubah(bwh, lambda P: dalam(P, .046, .95)), 'Dasar_Lampu', celah=-.006, tebal=.002, bevel=0, simetris=True, keluar=(0, 1, .2))
    for nm, bid, f in (('Dinding_Sein', atas, lambda P: dalam(P, .026, .965)-[0, 0, .012]), ('Dinding_Lampu', bwh, None)):
        if f is None:
            tp = [sambung(LL[int(a*len(LL)):], sm[1:]), sambung(bw), np.array(jb)]; f = lambda P: dalam(P, .046, .95)
        else: tp = [pot(LL, 0, a), t, np.array(ja), np.array(ld)]
        for i, c in enumerate(tp): c = contoh(np.array([g(q) for q in c]), 41); e = np.array([f(q) for q in c]); panel(f'{nm}_{i}', [dict(sisi=[c, lurus(c[-1], e[-1]), e[::-1], lurus(e[0], c[0])], n=(41, 5))], 'Reflektor', celah=0, tebal=.0008, bevel=0)
    reflektor(li, bw, prof, p); sein(LL, ld, ja, p, a)
    # alur gelap di antara jari dan lampu utama
    nb = np.array(jb); c = contoh(nb+[-.001, .004, -.003], 41); e = contoh(nb+[.002, .012, -.007], 41); panel('Bingkai_Lampu', [dict(sisi=[c, lurus(c[-1], e[-1]), e[::-1], lurus(e[0], c[0])], n=(41, 3))], 'Hitam_Kilap', celah=0, tebal=.001, bevel=0)
def reflektor(li, bw, prof, p):
    """Mangkuk utama: sirip tegak berfaset cekung, LED dan bilah penutupnya."""
    N, M = 8, 10; bm = bmesh.new(); atas = contoh(li, 60); bwh = contoh(bw[::-1], 60)
    def pt(u, v):
        a = atas[int(u*59)]; b = bwh[int(u*59)]; q = a+(b-a)*v; q = q*[.93, 1, 1]; q[1] += .024+.016*(1-abs(2*v-1)**2); return q
    for sg in (1, -1):
        for k in range(N):
            g = []
            for i in range(7):
                f = i/6; u = (k+f)/N; r = []
                for j in range(M+1): q = pt(min(u, 1), j/M); q[1] += .0065*math.sin(math.pi*f); r.append(bm.verts.new((q[0]*sg, HALF_WB-q[1], q[2])))
                g.append(r)
            for i in range(6):
                for j in range(M): bm.faces.new((g[i][j], g[i+1][j], g[i+1][j+1], g[i][j+1]) if sg > 0 else (g[i][j+1], g[i+1][j+1], g[i+1][j], g[i][j]))
    ob = common.mesh_obj('Reflektor_Utama', bm, 'Reflektor') if hasattr(common, 'mesh_obj') else _obj('Reflektor_Utama', bm, 'Reflektor')
    c = atas[-1]
    for sg, n_ in ((-1, 'L'), (1, 'R')): kotak('Kap_LED_'+n_, (sg*.045, c[1]+.058, c[2]-.012), (.034, .026, .008), 'Hitam_Kilap', bevel=.002); kotak('Ulir_LED_'+n_, (sg*.045, c[1]+.058, c[2]-.0172), (.026, .018, .0030), 'LED_Mata')
    for x in (-.074, .074): kotak('LED_Senja'+('_L' if x < 0 else '_R'), (x, c[1]+.076, c[2]+.010), (.026, .005, .005), 'Kaca_Susu'); kotak('Bingkai_Senja'+('_L' if x < 0 else '_R'), (x, c[1]+.0795, c[2]+.010), (.034, .004, .012), 'Krom')
def _obj(nama, bm, mat, sudut=34, bevel=0, cermin=False):
    from .panel import _akhiri
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces) if bevel else None; me = bpy.data.meshes.new(nama); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(nama, me); common.STATE['ROOT_COL'].objects.link(ob); return _akhiri(ob, mat, cermin, 0, bevel, sudut)
def kotak(nama, c, u, mat, cermin=False, putar=0., bevel=.0012):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    from mathutils import Matrix
    R = Matrix.Rotation(putar, 4, 'X'); bm.transform(Matrix.Translation((c[0], HALF_WB-c[1], c[2]))@R@Matrix.Diagonal((*u, 1))); return _obj(nama, bm, mat, bevel=bevel, cermin=cermin)
def sein(LL, ld, ja, p, a):
    """Bohlam kuning, reflektor berusuk, dan lampu senja memanjang."""
    q = (pot(LL, .22, .22, 2)[0]+pot(ld, .20, .20, 2)[0])/2; q = dalam(q, .013, .985); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=.0085)
    from mathutils import Matrix
    bm.transform(Matrix.Translation((q[0], HALF_WB-q[1], q[2]-.004))@Matrix.Diagonal((1, 1.5, 1, 1))); o = _obj('Bohlam_Sein_Depan', bm, 'Bohlam_Kuning', cermin=True)
    A = contoh(pot(LL, .06, a*.98), 25); B_ = contoh(sambung(pot(ld, .10, .72)), 25); bm = bmesh.new(); g = []
    for i in range(25):
        r = []
        for j in range(9): t = j/8; z = A[i]*(1-t)+B_[i]*t; z = dalam(z, .020+.003*math.sin(math.pi*t), .972)-[0, 0, .008]; z = z+np.array([.0, .0022 if i % 2 else 0, 0]); r.append(bm.verts.new((z[0], HALF_WB-z[1], z[2])))
        g.append(r)
    for i in range(24):
        for j in range(8): bm.faces.new((g[i][j], g[i][j+1], g[i+1][j+1], g[i+1][j]))
    _obj('Rusuk_Sein', bm, 'Reflektor', sudut=20, cermin=True)
def bangun(): lampu_depan()
