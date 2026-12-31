"""Trim eksterior Shadowline 1990 BMW M3 Sport Evolution (E30 / Evo III):
- Seal karet Shadowline mengelilingi kaca depan, kaca belakang, kaca kuarter & drip-rail atap
- Bingkai kaca pintu penuh (framed coupe doors!) + spion aerodinamis E30 M3 + gagang pintu & lubang kunci (diparent ke Engsel_Pintu_L/R!)
- Wiper kaca depan ganda + kisi ventilasi cowl + sunroof seam atap + antena atap depan + tutup tangki bensin kanan."""
import math
import numpy as np
import bmesh
from mathutils import Vector, Matrix
from .bentuk import *
from .bodi import engsel_siap, sf, ATAP_F, COWL_F, QUA_SISI_U, KACA_B, _wsB_sym, _wsT_sym, _rwT_sym, _rwB_sym
from .dasar import UKUR
from .common import B, B_pt, new_obj, add_box, add_cyl, add_tube, add_grid_surface, ellipse_2d
from .alat import putar, bulat

def _mir(c, sx):
    return [B(sx * p[0], p[1], p[2]) for p in c]

def _trim_kaca_tetap():
    """Seal karet hitam Shadowline untuk kaca depan, kaca belakang, kaca kuarter, drip-rail atap & sunroof."""
    bm = bmesh.new()
    prof_ws = [(-0.0075, -0.0055), (0.0075, -0.0055), (0.0075, 0.0055), (-0.0075, 0.0055)]
    prof_sm = [(-0.0065, -0.0055), (0.0065, -0.0055), (0.0065, 0.0055), (-0.0065, 0.0055)]

    # 1. Seal kaca depan penuh (kurva simetris _wsB_sym/_wsT_sym, tanpa duplikat di x=0!)
    ws_loop_r = np.vstack([_wsB_sym, pilarA[1:], R(_wsT_sym)[1:]])
    ws_loop_l = ws_loop_r[-2:0:-1] * np.array([-1.0, 1.0, 1.0])
    pts_ws = [B_pt(p) + Vector((0, 0.003, 0.002)) for p in np.vstack([ws_loop_r, ws_loop_l])]
    add_tube(bm, pts_ws, prof_ws, closed=True, mat_idx=0, up_hint=Vector((0, 1, 0)))

    # 2. Seal kaca belakang penuh (kurva simetris _rwT_sym/_rwB_sym, tanpa twist di x=0!)
    rw_loop_r = np.vstack([_rwT_sym, pilarC[1:], R(_rwB_sym)[1:]])
    rw_loop_l = rw_loop_r[-2:0:-1] * np.array([-1.0, 1.0, 1.0])
    pts_rw = [B_pt(p) + Vector((0, -0.003, 0.002)) for p in np.vstack([rw_loop_r, rw_loop_l])]
    add_tube(bm, pts_rw, prof_ws, closed=True, mat_idx=0, up_hint=Vector((0, -1, 0)))

    # 2b. 11 garis pemanas kaca belakang tipis horizontal (rear defroster grid, persis rear_wing_side.jpg!)
    for t_df in np.linspace(0.12, 0.88, 11):
        s_d = 2.48 + t_df * (2.97 - 2.48)
        z_d = 1.30 - t_df * (1.30 - 0.98)
        x_lim = 0.45 + t_df * (0.64 - 0.45)
        pts_df = []
        for x_ in np.linspace(-x_lim, x_lim, 14):
            p = sf(KACA_B, abs(x_), s_d, z_d)
            pts_df.append(B(math.copysign(p[0], x_) if x_ != 0 else 0.0, p[1] - 0.001, p[2] - 0.001))
        add_tube(bm, pts_df, [(-0.0008, -0.0006), (0.0008, -0.0006), (0.0008, 0.0006), (-0.0008, 0.0006)], cap=False, mat_idx=2)

    # 3. Trim Shadowline jendela kuarter belakang & pilar B luar + rel talang air atap (drip-rail)
    for sx in (-1.0, 1.0):
        # Jendela kuarter: sabuk_q + R(kcA_q) + pilar B belakang
        pts_q = _mir(sabuk_q, sx) + _mir(R(kcA_q)[1:], sx)
        pts_q = [p + Vector((sx * 0.003, 0, 0)) for p in pts_q]
        add_tube(bm, pts_q, prof_sm, closed=True, mat_idx=1)

        # Drip-rail (talang atap tipis Shadowline sepanjang pilarA + atapS + ujung belakang melandai halus)
        pts_dr = _mir(pilarA, sx) + _mir(atapS[1:], sx)
        pts_dr = [p + Vector((sx * 0.004, 0, 0.002)) for p in pts_dr]
        add_tube(bm, pts_dr, [(-0.005, -0.0045), (0.005, -0.0045), (0.005, 0.0045), (-0.005, 0.0045)], cap=True, mat_idx=1)

        # Pilar B tengah hitam Shadowline (lebar ~44 mm di antara pintu & kuarter)
        p_b0 = B(sx * D_RT[0] * 0.996, D_RT[1] + 0.005, D_RT[2])
        p_b1 = B(sx * BP_KW[0] * 1.005, BP_KW[1] + 0.005, BP_KW[2] + 0.005)
        add_tube(bm, [p_b0, p_b1], [(-0.018, -0.008), (0.018, -0.008), (0.018, 0.008), (-0.018, 0.008)],
                 mat_idx=1, up_hint=Vector((sx, 0, 0)))

    # 4. Sunroof rubber gasket di atap — dirapatkan setiap 25 mm lalu dijatuhkan ke ATAP_F (ke-4 sisi rata +1.8 mm persis sunroof.jpg!)
    sr_2d = bulat([(-0.39, 1.24), (0.39, 1.24), (0.39, 1.72), (-0.39, 1.72)], 0.036, n=5)
    sr_dense = []
    for i in range(len(sr_2d)):
        a, b = np.array(sr_2d[i], float), np.array(sr_2d[(i + 1) % len(sr_2d)], float)
        n_seg = max(1, int(round(np.linalg.norm(b - a) / 0.025)))
        for t in np.linspace(0.0, 1.0, n_seg, endpoint=False):
            sr_dense.append(a + (b - a) * t)
    sr_pts = []
    for x, s in sr_dense:
        p = sf(ATAP_F, abs(x), s, 1.36)
        sr_pts.append(B(math.copysign(p[0], x) if x != 0 else 0.0, p[1], p[2] + 0.0018))
    add_tube(bm, sr_pts, [(-0.0038, -0.0022), (0.0038, -0.0022), (0.0038, 0.0022), (-0.0038, 0.0022)], closed=True, mat_idx=0, up_hint=Vector((0, 0, 1)))

    # 5. Antena atap pendek depan-tengah (duduk persis di atas ATAP_F pada s=1.135!)
    p_a_s = sf(ATAP_F, 0.0, 1.135, 1.35)
    p_ant0 = B(0.0, p_a_s[1], p_a_s[2])
    add_cyl(bm, p_ant0 - Vector((0, 0, 0.004)), p_ant0 + Vector((0, 0, 0.010)), 0.018, seg=16, r2=0.014, mat_idx=0)
    arah_a = Vector((0.0, -0.78, 0.62)).normalized()
    add_cyl(bm, p_ant0 + Vector((0, 0, 0.006)), p_ant0 + arah_a * 0.052, 0.008, seg=12, r2=0.0045, mat_idx=0)
    add_cyl(bm, p_ant0 + arah_a * 0.050, p_ant0 + arah_a * 0.360, 0.0024, seg=10, r2=0.0014, mat_idx=1)
    add_cyl(bm, p_ant0 + arah_a * 0.355, p_ant0 + arah_a * 0.372, 0.0035, seg=10, mat_idx=0)

    # 6. Kisi ventilasi cowl menempel persis di atas lengkung COWL_F (2 blok kisi kiri/kanan + 2 wiper E30!)
    for sx in (-1.0, 1.0):
        for k in range(8):
            s_v = 0.500 + k * 0.0082
            pts_sl = []
            for x_ in np.linspace(0.08, 0.44, 10):
                p = sf(COWL_F, x_, s_v, 0.90)
                pts_sl.append(B(sx * p[0], p[1], p[2] + 0.0016))
            add_tube(bm, pts_sl, [(-0.0026, -0.0018), (0.0026, -0.0018), (0.0026, 0.0018), (-0.0026, 0.0018)], cap=True, mat_idx=0, up_hint=Vector((0, 0, 1)))

    # Wiper kiri (driver) & kanan (passenger) istirahat datar di pangkal kaca depan
    for x_piv, x_tip, z_w in ((-0.04, -0.56, 0.935), (0.48, -0.02, 0.932)):
        p_pv = B(x_piv, 0.565, z_w - 0.012)
        p_md = B(0.5 * (x_piv + x_tip), 0.612, z_w + 0.006)
        p_tp = B(x_tip, 0.635, z_w + 0.008)
        add_cyl(bm, p_pv - Vector((0, 0, 0.012)), p_pv + Vector((0, 0, 0.010)), 0.011, seg=12, mat_idx=1)
        add_tube(bm, [p_pv + Vector((0, 0, 0.005)), p_md, p_tp],
                 [(-0.006, -0.004), (0.006, -0.004), (0.006, 0.004), (-0.006, 0.004)], cap=True, mat_idx=1)
        b0 = B(x_tip - 0.08 * np.sign(x_tip - x_piv), 0.632, z_w + 0.004)
        b1 = B(x_tip + 0.14 * np.sign(x_tip - x_piv), 0.638, z_w + 0.002)
        add_tube(bm, [b0, p_tp, b1], [(-0.004, -0.006), (0.004, -0.006), (0.004, 0.006), (-0.004, 0.006)], cap=True, mat_idx=0)

    # 7. Garis halus tutup tangki bensin di sisi KANAN quarter belakang — menempel hairline di atas QUA_SISI_U!
    tf_2d = bulat([(2.84, 0.68), (2.99, 0.68), (2.99, 0.80), (2.84, 0.80)], 0.012, n=3)
    pts_tf = []
    for s_, z_ in tf_2d:
        p = sf(QUA_SISI_U, 0.82, s_, z_)
        pts_tf.append(B(p[0] + 0.0005, p[1], p[2]))
    add_tube(bm, pts_tf, [(-0.0008, -0.0008), (0.0008, -0.0008), (0.0008, 0.0008), (-0.0008, 0.0008)], closed=True, mat_idx=3, up_hint=Vector((1, 0, 0)))

    new_obj('Trim_Eksterior', bm, ['Karet', 'Hitam_Satin', 'Defrost', 'Cat_Dalam'], sharp_angle=45.0)

def _trim_pintu_berengsel():
    """Bingkai kaca pintu penuh + spion aerodinamis E30 M3 + gagang pintu & lubang kunci — diparent ke Engsel_Pintu_L/R!"""
    E = engsel_siap()
    prof_fr = [(-0.011, -0.009), (0.011, -0.009), (0.011, 0.009), (-0.011, 0.009)]

    for sx, nm in ((1.0, 'R'), (-1.0, 'L')):
        piv = E[nm].location
        L = lambda p: p - piv

        # 1. Bingkai kaca pintu penuh Shadowline (berayun ikut pintu saat dibuka, persis open_all_R.jpg!)
        bm_fr = bmesh.new()
        pts_d = [L(B(sx * p[0] * 1.003, p[1], p[2])) for p in sabuk_d] + \
                [L(B(sx * p[0] * 1.003, p[1], p[2])) for p in R(kcA_d)[1:]]
        add_tube(bm_fr, pts_d, prof_fr, closed=True, mat_idx=0)
        # Strip karet sabuk luar pintu (weatherstrip)
        pts_sb = [L(B(sx * (p[0] + 0.004), p[1], p[2] - 0.004)) for p in sabuk_d]
        add_tube(bm_fr, pts_sb, [(-0.008, -0.007), (0.008, -0.007), (0.008, 0.007), (-0.008, 0.007)], cap=True, mat_idx=1)

        # Gagang pintu luar hitam + lubang kunci bulat (hdl = (±0.831, 1.655, 0.782), persis handle_L.jpg!)
        xh = float(UKUR['hdl'][0])
        sh = float(UKUR['hdl'][1])
        zh = float(UKUR['hdl'][2]) - 0.022  # tepat di bawah garis lipatan atas!
        # Ceruk gagang & badan gagang plastik hitam
        add_box(bm_fr, L(B(sx * (xh + 0.006), sh, zh)), (0.024, 0.148, 0.032), bev=0.005, mat_idx=0)
        # Tangkai pangkal depan & belakang gagang
        add_box(bm_fr, L(B(sx * (xh + 0.002), sh - 0.064, zh)), (0.022, 0.024, 0.030), bev=0.003, mat_idx=0)
        add_box(bm_fr, L(B(sx * (xh + 0.002), sh + 0.064, zh)), (0.022, 0.024, 0.030), bev=0.003, mat_idx=0)
        # Lubang kunci bundar tepat di bawah ujung belakang gagang
        c_key = L(B(sx * (xh + 0.001), sh + 0.056, zh - 0.044))
        add_cyl(bm_fr, c_key - Vector((sx * 0.005, 0, 0)), c_key + Vector((sx * 0.005, 0, 0)), 0.012, seg=18, mat_idx=0)
        add_cyl(bm_fr, c_key + Vector((sx * 0.004, 0, 0)), c_key + Vector((sx * 0.007, 0, 0)), 0.0075, seg=16, mat_idx=2)

        new_obj(f'Bingkai_dan_Gagang_Pintu_{nm}', bm_fr, ['Hitam_Satin', 'Karet', 'Krom'], parent=E[nm], sharp_angle=45.0)

        # 2. Spion samping aerodinamis E30 M3 (merah sewarna bodi + segitiga pangkal merah/hitam + cermin, sesuai mirror_L.jpg!)
        bm_sp = bmesh.new()
        # Multi-mat: 0=Cat (rumah spion Brilliant Red!), 1=Hitam_Satin (bingkai dalam), 2=Kaca_Spion (cermin!)
        # Segitiga pangkal (sail mount) terkunci rapi di pojok depan bingkai kaca pintu (persis mirror_L.jpg & open_all_R.jpg!)
        sail_out = [L(B(sx * 0.766, 0.685, 0.870)), L(B(sx * 0.778, 0.840, 0.874)), L(B(sx * 0.718, 0.838, 0.990))]
        sail_in  = [L(B(sx * 0.746, 0.690, 0.872)), L(B(sx * 0.752, 0.840, 0.876)), L(B(sx * 0.700, 0.838, 0.988))]
        vo = [bm_sp.verts.new(p) for p in sail_out]
        vi = [bm_sp.verts.new(p) for p in sail_in]
        bm_sp.faces.new(vo if sx > 0 else vo[::-1]).material_index = 0
        bm_sp.faces.new(vi[::-1] if sx > 0 else vi).material_index = 1
        for i in range(3):
            j = (i + 1) % 3
            quad = (vo[i], vo[j], vi[j], vi[i])
            bm_sp.faces.new(quad if sx > 0 else quad[::-1]).material_index = 0

        # Rumah spion kotak membulat keluar hingga mirO (x=±0.935, s=0.84..0.93, z=0.895..1.005)
        # Bangun loft 5 stasiun dari leher (x=0.775) ke ujung luar (x=0.938) agar aerodinamis persis mirror_L.jpg!
        st_sp = [
            # (x_abs, s_front, s_back, z_bot, z_top)
            (0.768, 0.795, 0.858, 0.888, 0.968),
            (0.802, 0.788, 0.872, 0.892, 0.988),
            (0.855, 0.796, 0.890, 0.896, 1.004),
            (0.915, 0.818, 0.902, 0.902, 1.002),
            (0.936, 0.842, 0.904, 0.914, 0.990),
        ]
        g_sp = []
        for x_s, sf, sb, zb, zt in st_sp:
            c2 = bulat([(sf, zb), (sb, zb), (sb, zt), (sf, zt)], 0.016, n=3)
            g_sp.append([L(B(sx * x_s, s_, z_)) for s_, z_ in c2])
        # Tutup permukaan keliling rumah spion
        n_st = len(g_sp)
        n_pt = len(g_sp[0])
        V_sp = [[bm_sp.verts.new(p) for p in row] for row in g_sp]
        for i in range(n_st - 1):
            for j in range(n_pt):
                jn = (j + 1) % n_pt
                q = (V_sp[i][j], V_sp[i][jn], V_sp[i + 1][jn], V_sp[i + 1][j])
                bm_sp.faces.new(q if sx > 0 else q[::-1]).material_index = 0
        # Tutup ujung luar rumah spion
        bm_sp.faces.new(V_sp[-1] if sx > 0 else V_sp[-1][::-1]).material_index = 0

        # Kaca cermin datar menghadap belakang di belakang rumah spion!
        add_box(bm_sp, L(B(sx * 0.864, 0.894, 0.950)), (0.128, 0.008, 0.088), rot_deg=(0, 0, sx * -10), mat_idx=1)
        add_box(bm_sp, L(B(sx * 0.864, 0.900, 0.950)), (0.118, 0.004, 0.078), rot_deg=(0, 0, sx * -10), mat_idx=2)

        bmesh.ops.recalc_face_normals(bm_sp, faces=bm_sp.faces)
        new_obj(f'Spion_{nm}', bm_sp, ['Cat', 'Hitam_Satin', 'Kaca_Spion'], parent=E[nm], sharp_angle=45.0)

def trim():
    _trim_kaca_tetap()
    _trim_pintu_berengsel()

BAGIAN = dict(trim=trim)
