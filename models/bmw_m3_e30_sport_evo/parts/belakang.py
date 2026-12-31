"""Bagian belakang & sayap Sport Evolution 1990 BMW M3 (E30 / Evo III):
- Lampu belakang 5-kompartemen E30 M3 (dalam: mundur bening, tengah: 3 kolom rem/ekor merah dengan sekat horizontal, luar: sein oranye)
- Sayap pedestal Sport Evolution ber-flap hitam adjustable (diparent ke Engsel_Bagasi -> ikut terangkat!)
- Emblem BMW belakang, kunci bagasi, ceruk pelat + MONTANA S14B25, badge ///M3 kanan (semua diparent ke Engsel_Bagasi!)
- Rub-strip bumper belakang, ceruk tow-hook merah kanan, knalpot ganda miring/staggered kiri + muffler + gardan kolong."""
import math
import numpy as np
import bmesh
from mathutils import Vector, Matrix
from .bentuk import *
from .bodi import engsel_siap, sf, BAG_BLK, BMB_F2, _bmBS_f, _bmBS_c, _bmBS_s
from .common import B, B_pt, new_obj, add_box, add_cyl, add_tube, add_grid_surface, ellipse_2d
from .alat import putar, dasar

def _quad_uv(bm, p0, p1, p2, p3, mat_idx=0):
    uv = bm.loops.layers.uv.verify()
    vs = [bm.verts.new(Vector(p)) for p in (p0, p1, p2, p3)]
    f = bm.faces.new(vs)
    f.material_index = mat_idx
    for lp, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lp[uv].uv = c
    return f

def _disk_uv(bm, center, arah, r, seg=32, mat_idx=0, flip_u=False):
    uv = bm.loops.layers.uv.verify()
    c = Vector(center)
    u, v, n = dasar(arah)
    if v.z < 0:
        u, v = -u, -v
    vs = [bm.verts.new(c + (u * math.cos(k * math.tau / seg) + v * math.sin(k * math.tau / seg)) * r) for k in range(seg)]
    f = bm.faces.new(vs)
    f.material_index = mat_idx
    for k, lp in enumerate(f.loops):
        ang = k * math.tau / seg
        uu = 0.5 + 0.5 * math.cos(ang)
        vv = 0.5 + 0.5 * math.sin(ang)
        lp[uv].uv = (1.0 - uu if flip_u else uu, vv)
    return f

def _s_tl(xa):
    """Kedalaman s permukaan lensa lampu belakang sepanjang x (mengikuti lengkung tlA/tlB)."""
    return float(np.interp(xa, [0.312, 0.530, 0.742], [3.449, 3.428, 3.393]))

def _lampu_belakang():
    bm_rumah = bmesh.new()
    bm_ref   = bmesh.new()
    bm_lensa = bmesh.new()
    # Multi-material lensa: 0=Lensa_Mundur, 1=Lensa_Merah, 2=Lensa_Sein, 3=Hitam (sekat grid tipis!)
    mats_l = ['Lensa_Mundur', 'Lensa_Merah', 'Lensa_Sein', 'Hitam']

    z_b, z_m, z_t = 0.628, 0.703, 0.777
    # 5 kolom dari dalam ke luar (sesuai rear_tl_R.jpg & rear_close.jpg!):
    # Col 0: x=0.316..0.382 (Mundur putih/bening)
    # Col 1,2,3: x=0.382..0.668 (3 kolom merah rem/ekor)
    # Col 4: x=0.668..0.742 (Sein oranye luar)
    cols = [
        (0.318, 0.382, 0),
        (0.384, 0.478, 1),
        (0.480, 0.574, 1),
        (0.576, 0.668, 1),
        (0.670, 0.735, 2),
    ]

    for sx in (-1.0, 1.0):
        # 1. Rumah kotak gelap & bingkai luar lampu belakang
        xs_f = np.linspace(0.314, 0.738, 12)
        g_back = [[B(sx * x, _s_tl(x) - 0.055, z) for x in xs_f] for z in (z_b, z_t)]
        add_grid_surface(bm_rumah, g_back, outward_ref=Vector((0, -1, 0)))
        # Dinding atas, bawah, dalam, luar rumah lampu
        for z_w in (z_b, z_t):
            g_w = [[B(sx * x, _s_tl(x) - 0.055, z_w) for x in xs_f], [B(sx * x, _s_tl(x) + 0.001, z_w) for x in xs_f]]
            add_grid_surface(bm_rumah, g_w, outward_ref=Vector((0, 0, 1 if z_w == z_t else -1)))
        for x_w in (0.314, 0.738):
            g_sw = [[B(sx * x_w, _s_tl(x_w) - 0.055, z) for z in (z_b, z_t)],
                    [B(sx * x_w, _s_tl(x_w) + 0.001, z) for z in (z_b, z_t)]]
            add_grid_surface(bm_rumah, g_sw, outward_ref=Vector((-sx if x_w < 0.5 else sx, 0, 0)))

        # 2. Reflektor krom bagian dalam di balik lensa
        g_ref = [[B(sx * x, _s_tl(x) - 0.022, z) for x in np.linspace(0.324, 0.728, 10)] for z in (z_b + 0.010, z_t - 0.010)]
        add_grid_surface(bm_ref, g_ref, outward_ref=Vector((0, -1, 0)))

        # 3. 5 kolom lensa (baris atas & bawah dipisah sekat horizontal khas E30!)
        for x0, x1, mi in cols:
            for za, zb in ((z_b + 0.004, z_m - 0.002), (z_m + 0.002, z_t - 0.004)):
                xs_c = np.linspace(x0, x1, 4)
                g_l = [[B(sx * x, _s_tl(x) + 0.001, z) for x in xs_c] for z in (za, zb)]
                add_grid_surface(bm_lensa, g_l, mat_idx=mi, outward_ref=Vector((0, -1, 0)))
                # Sisi tebal lensa (3 mm)
                g_in = [[B(sx * x, _s_tl(x) - 0.004, z) for x in xs_c] for z in (za, zb)]
                add_grid_surface(bm_lensa, g_in, mat_idx=mi, outward_ref=Vector((0, 1, 0)))

        # 4. Sekat hitam horizontal tengah & vertikal antar kolom (bikin tampilan E30 super tajam!)
        pts_h = [B(sx * x, _s_tl(x) + 0.002, z_m) for x in np.linspace(0.315, 0.737, 12)]
        add_tube(bm_lensa, pts_h, [(-0.0025, -0.002), (0.0025, -0.002), (0.0025, 0.002), (-0.0025, 0.002)], mat_idx=3)
        for x_d in (0.383, 0.479, 0.575, 0.669):
            add_tube(bm_lensa, [B(sx * x_d, _s_tl(x_d) + 0.002, z_b + 0.003), B(sx * x_d, _s_tl(x_d) + 0.002, z_t - 0.003)],
                     [(-0.0022, -0.002), (0.0022, -0.002), (0.0022, 0.002), (-0.0022, 0.002)], mat_idx=3, up_hint=Vector((1, 0, 0)))

    new_obj('Rumah_Lampu_Belakang',     bm_rumah, 'Rumah_Lampu', sharp_angle=45.0)
    new_obj('Reflektor_Lampu_Belakang', bm_ref,   'Reflektor',   sharp_angle=45.0)
    new_obj('Lensa_Lampu_Belakang',     bm_lensa, mats_l,        sharp_angle=45.0)

def _sayap_dan_detail_bagasi():
    """Sayap pedestal Sport Evolution + flap hitam adjustable + emblem BMW + pelat MONTANA + ///M3, semua diparent ke Engsel_Bagasi!"""
    E = engsel_siap()
    piv = E['B'].location
    L = lambda p: p - piv  # konversi posisi dunia Blender -> lokal Engsel_Bagasi

    # 1. SAYAP SPORT EVOLUTION (kaki pedestal merah kiri/kanan + bilah airfoil merah + GURNEY FLAP HITAM adjustable!)
    bm_wing = bmesh.new()
    # Endplate / pedestal kiri & kanan (mengikuti syS dari dek bagasi WG_F naik ke ujung sayap!)
    for sx in (-1.0, 1.0):
        # 5 irisan penampang pedestal dari bawah (dek bagasi z=0.935) naik ke atas (z=1.062)
        g_out = []
        g_in  = []
        for t in np.linspace(0.0, 1.0, 7):
            z_k = 0.936 + t * (1.055 - 0.936)
            x_out = 0.682 - t * (0.682 - 0.625)
            x_in  = x_out - (0.048 - 0.016 * t)
            s_f   = 3.165 + t * (3.275 - 3.165)
            s_r   = 3.418 + t * (3.488 - 3.418)
            g_out.append([L(B(sx * x_out, s_f, z_k)), L(B(sx * x_out, s_r, z_k))])
            g_in.append([L(B(sx * x_in, s_f + 0.010, z_k)), L(B(sx * x_in, s_r, z_k))])
        add_grid_surface(bm_wing, g_out, mat_idx=0, outward_ref=Vector((sx, 0, 0)))
        add_grid_surface(bm_wing, g_in,  mat_idx=0, outward_ref=Vector((-sx, 0, 0)))
        # Tutup depan, belakang, atas pedestal
        g_frt = [[g_out[i][0], g_in[i][0]] for i in range(len(g_out))]
        g_bak = [[g_out[i][1], g_in[i][1]] for i in range(len(g_out))]
        add_grid_surface(bm_wing, g_frt, mat_idx=0, outward_ref=Vector((0, 1, 0)))
        add_grid_surface(bm_wing, g_bak, mat_idx=0, outward_ref=Vector((0, -1, 0)))
        add_grid_surface(bm_wing, [g_out[-1], g_in[-1]], mat_idx=0, outward_ref=Vector((0, 0, 1)))

    # Bilah airfoil utama merah (membentang x=-0.625..+0.625, s=3.29..3.47, z=1.015..1.055)
    xs_w = np.linspace(-0.625, 0.625, 24)
    # Profil airfoil tertutup (10 titik melingkar di bidang s-z)
    prof_sz = [
        (3.285, 1.032), (3.310, 1.046), (3.370, 1.053), (3.440, 1.054), (3.475, 1.050),
        (3.475, 1.036), (3.435, 1.030), (3.365, 1.024), (3.305, 1.022), (3.285, 1.032),
    ]
    g_air = []
    for s_p, z_p in prof_sz:
        row = []
        for x in xs_w:
            # Sedikit melengkung mengikuti kontur bagasi (~5 mm di ujung luar)
            ds = -0.012 * (x / 0.625) ** 2
            dz = -0.005 * (x / 0.625) ** 2
            row.append(L(B(x, s_p + ds, z_p + dz)))
        g_air.append(row)
    add_grid_surface(bm_wing, g_air, mat_idx=0, outward_ref=Vector((0, 0, 1)))

    # FLAP HITAM ADJUSTABLE SPORT EVOLUTION (penuh & tegas tampak belakang persis B1.jpg & rear_close.jpg!)
    xs_f = np.linspace(-0.598, 0.598, 24)
    flap_sz = [
        (3.430, 1.044), (3.475, 1.078), (3.514, 1.089),
        (3.514, 1.052), (3.478, 1.042), (3.435, 1.036), (3.430, 1.044),
    ]
    g_flp = []
    for s_p, z_p in flap_sz:
        row = []
        for x in xs_f:
            ds = -0.010 * (x / 0.595) ** 2
            dz = -0.005 * (x / 0.595) ** 2
            row.append(L(B(x, s_p + ds, z_p + dz)))
        g_flp.append(row)
    add_grid_surface(bm_wing, g_flp, mat_idx=1, outward_ref=Vector((0, -0.4, 0.9)))
    # Tutup ujung kiri/kanan flap hitam
    for k in (0, len(xs_f) - 1):
        vs = [bm_wing.verts.new(g_flp[i][k]) for i in range(len(flap_sz) - 1)]
        try:
            bm_wing.faces.new(vs if k == 0 else vs[::-1]).material_index = 1
        except ValueError:
            pass

    new_obj('Sayap_Sport_Evo', bm_wing, ['Cat', 'Hitam'], parent=E['B'], sharp_angle=42.0)

    # 2. Emblem BMW belakang + kunci bagasi + pelat nomor MONTANA S14B25 + badge ///M3 kanan (semua di Engsel_Bagasi!)
    bm_det = bmesh.new()
    mats_d = ['Krom', 'Emblem_BMW', 'Hitam', 'Plat_Belakang', 'Badge_M3_B']

    # Emblem BMW belakang (EM_R = (0, 3.461, 0.865))
    c_er = L(B(0.0, 3.462, 0.865))
    n_er = Vector((0.0, -0.99, 0.10)).normalized()
    putar(bm_det, c_er - n_er * 0.002, n_er, [(0.0, 0.042), (0.004, 0.042), (0.0055, 0.039)], seg=32)
    _disk_uv(bm_det, c_er + n_er * 0.0052, n_er, 0.039, seg=32, mat_idx=1)

    # Rumah kunci bagasi hitam + silinder krom (LP_TC = (0, 3.454, 0.756))
    add_box(bm_det, L(B(0.0, 3.458, 0.758)), (0.068, 0.016, 0.024), mat_idx=2)
    add_cyl(bm_det, L(B(0.0, 3.458, 0.758)), L(B(0.0, 3.468, 0.758)), 0.0085, seg=18, mat_idx=0)

    # Pelat nomor belakang MONTANA S14B25 (0.305 m x 0.154 m standar US/Montana!)
    add_box(bm_det, L(B(0.0, 3.461, 0.662)), (0.312, 0.010, 0.160), mat_idx=2)
    s_pb = 3.468
    _quad_uv(bm_det,
             L(B(-0.152, s_pb, 0.585)),
             L(B( 0.152, s_pb, 0.585)),
             L(B( 0.152, s_pb, 0.739)),
             L(B(-0.152, s_pb, 0.739)),
             mat_idx=3)

    # Badge ///M3 di sisi KANAN tutup bagasi (terkunci pas posisi foto B1: x=0.480..0.620, z=0.790..0.822!)
    xs_m3 = np.linspace(0.480, 0.620, 6)
    uv = bm_det.loops.layers.uv.verify()
    row_b, row_t = [], []
    for x_ in xs_m3:
        pb = sf(BAG_BLK, x_, 3.44, 0.790)
        pt = sf(BAG_BLK, x_, 3.44, 0.822)
        row_b.append(bm_det.verts.new(L(B(pb[0], pb[1] + 0.0025, pb[2]))))
        row_t.append(bm_det.verts.new(L(B(pt[0], pt[1] + 0.0025, pt[2]))))
    for i in range(len(xs_m3) - 1):
        u0, u1 = i / (len(xs_m3) - 1), (i + 1) / (len(xs_m3) - 1)
        f = bm_det.faces.new((row_b[i], row_b[i + 1], row_t[i + 1], row_t[i]))
        f.material_index = 4
        for lp, c in zip(f.loops, ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0))):
            lp[uv].uv = c

    new_obj('Detail_Bagasi', bm_det, mats_d, parent=E['B'], sharp_angle=45.0)

def _bumper_belakang_dan_knalpot():
    # 1. Strip karet hitam penuh mengelilingi bumper belakang (mengikuti sudut membulat _bmBS_f + _bmBS_c + _bmBS_s!)
    bm_r = bmesh.new()
    prof_r = [(-0.008, -0.011), (0.008, -0.011), (0.008, 0.011), (-0.008, 0.011)]
    r_half = np.vstack([_bmBS_f, _bmBS_c[1:], _bmBS_s[1:]])
    r_half[:, 1] += 0.004
    r_half[:, 0] *= 1.005
    r_half[0, 0] = 0.0
    l_half = r_half[:0:-1] * np.array([-1.0, 1.0, 1.0])
    pts_full = [B_pt(p) for p in np.vstack([l_half, r_half])]
    add_tube(bm_r, pts_full, prof_r, cap=True)
    new_obj('RubStrip_Bumper_Belakang', bm_r, 'Hitam', sharp_angle=45.0)

    # 2. Ceruk tow-hook kanan berbingkai merah dengan kait derek MERAH + 2 garis tutup kotak tow-cover (persis rear_close.jpg!)
    bm_tow = bmesh.new()
    # Bingkai merah-dalam tipis melingkari rongga tow-hook kanan (rata permukaan BMB_F2!)
    p_tc = sf(BMB_F2, 0.415, 3.46, 0.348)
    add_box(bm_tow, B(p_tc[0], p_tc[1] + 0.002, p_tc[2]), (0.128, 0.010, 0.052), bev=0.003, mat_idx=2)
    add_box(bm_tow, B(p_tc[0], p_tc[1] + 0.005, p_tc[2]), (0.114, 0.008, 0.038), mat_idx=0)
    # Kait derek merah oval di dalam ceruk
    pts_ring = [B(p_tc[0] + 0.030 * math.cos(a), p_tc[1] + 0.006 + 0.014 * math.sin(a), p_tc[2]) for a in np.linspace(0, math.tau, 20)]
    add_tube(bm_tow, pts_ring, ellipse_2d(0.0055, 0.0055, 10), closed=True, mat_idx=1)
    # 2 garis halus tutup kotak kecil di atas bumper belakang kiri & kanan (hairline Cat_Dalam tipis persis rear_close.jpg!)
    for sx in (-1.0, 1.0):
        sq = [sf(BMB_F2, x_, 3.46, z_) for x_, z_ in ((0.482, 0.416), (0.518, 0.416), (0.518, 0.452), (0.482, 0.452))]
        pts_sq = [B(sx * p[0], p[1] + 0.0006, p[2]) for p in sq]
        add_tube(bm_tow, pts_sq, [(-0.0008, -0.0008), (0.0008, -0.0008), (0.0008, 0.0008), (-0.0008, 0.0008)], closed=True, mat_idx=2)
    new_obj('TowHook_Belakang', bm_tow, ['Gelap', 'Cat', 'Cat_Dalam'], sharp_angle=45.0)

    # 3. Knalpot ganda staggered kiri (sesuai rear_exhaust.jpg & rear_close.jpg!) + muffler tersembunyi rapi + gardan kolong
    bm_ex = bmesh.new()
    # Ceruk hitam kecil di valance kiri untuk knalpot (x=-0.435..-0.295, z=0.25..0.33)
    add_box(bm_ex, B(-0.370, 3.432, 0.285), (0.155, 0.045, 0.072), mat_idx=2)
    # Dua ujung pipa knalpot dark-chrome (staggered: pipa luar kiri sedikit lebih maju ~20 mm mengikuti lengkung bumper!)
    for x_p, s_end in ((-0.408, 3.495), (-0.336, 3.515)):
        p_in = B(x_p, 3.240, 0.262)
        p_ex = B(x_p, s_end, 0.264)
        putar(bm_ex, p_in, (p_ex - p_in).normalized(), [
            (0.000, 0.030), (0.245, 0.031), (0.252, 0.031), (0.252, 0.027), (0.180, 0.027),
        ], seg=28, tutup=False)
        add_cyl(bm_ex, B(x_p, 3.36, 0.263), B(x_p, 3.38, 0.263), 0.027, seg=20, mat_idx=2)
    # Tabung muffler terangkat rapih di balik valance (z=0.335 agar tidak nongol ke bawah di belakang.png!)
    add_box(bm_ex, B(-0.36, 3.04, 0.340), (0.26, 0.40, 0.11), bev=0.022, mat_idx=1)
    add_cyl(bm_ex, B(-0.24, 2.86, 0.31), B(-0.14, 2.25, 0.27), 0.025, seg=14, mat_idx=1)
    add_box(bm_ex, B(0.00, 2.565, 0.295), (0.22, 0.22, 0.15), bev=0.02, mat_idx=1)  # rear differential housing
    for sx in (-1.0, 1.0):
        add_cyl(bm_ex, B(sx * 0.10, 2.565, 0.295), B(sx * 0.56, 2.565, 0.300), 0.020, seg=12, mat_idx=1)  # half-shafts
    new_obj('Knalpot_dan_Gardan', bm_ex, ['Knalpot', 'Baja', 'Gelap'], sharp_angle=45.0)

def belakang():
    _lampu_belakang()
    _sayap_dan_detail_bagasi()
    _bumper_belakang_dan_knalpot()

BAGIAN = dict(belakang=belakang)
