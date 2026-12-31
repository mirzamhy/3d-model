"""Kabin lengkap 1990 BMW M3 Sport Evolution (E30 / Evo III) + interior pintu berengsel & bagasi:
- Bak lantai berkarpet abu gelap, terowongan transmisi, firewall, sill plate ///M3
- Dasbor E30 berkontur mulus miring ke pengemudi: binnacle terbuka menampilkan kluster VDO 260 km/h + oil temp,
  konsol tengah miring -10° dengan radio BMW Bavaria C + 13-button OBC & plakat perak 'Sport Evolution 1990' bebas clipping,
  ventilasi AC, laci penumpang, 3 pedal + footrest M
- Setir 3-palang suede M-Tech II berkontur + emblem BMW + badge ///M + tuas gigi suede dogleg Getrag 265 + rem tangan suede
- Sepasang jok bucket Recaro SR kulit Nappa hitam berkontur mulus (surface loft, bukan kotak bertumpuk!) + lubang harness perak & garis ///M
- Jok belakang 2+2 bucket berkontur mulus + konsol tengah + gesper ganda + SABUK PENGAMAN MERAH KHAS SPORT EVOLUTION (vertikal di pilar B & jok belakang!)
- Plafon charcoal & trim pilar A/B/C rapi di dalam kulit bodi, spion dalam, sun visor, rak belakang abu-abu ber-ventilasi & speaker
- Door card kiri/kanan kulit lipit horizontal + armrest miring E30 + bingkai dalam merah (100% di dalam kulit pintu, 0 mm tembus!) -> Engsel_Pintu_L/R
- Ruang bagasi berkarpet + lapisan dalam tutup bagasi berbentuk T melengkung aman 25 mm di balik kulit bagasi (0 mm tembus lampu!) -> Engsel_Bagasi."""
import math
import numpy as np
import bmesh
from mathutils import Vector, Matrix, Euler
from .bentuk import *
from .bodi import engsel_siap, sf, PIN_A, PIN_M, PIN_B, BAG_BLK, BAG_TOP
from .common import B, B_pt, new_obj, add_box, add_cyl, add_tube, add_grid_surface, ellipse_2d
from .alat import putar, dasar, bulat

def _quad_uv(bm, p0, p1, p2, p3, mat_idx=0):
    uv = bm.loops.layers.uv.verify()
    vs = [bm.verts.new(Vector(p)) for p in (p0, p1, p2, p3)]
    f = bm.faces.new(vs)
    f.material_index = mat_idx
    for lp, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lp[uv].uv = c
    return f

def _disk_uv_facing(bm, center, normal, up_hint, r, seg=28, mat_idx=0):
    uv = bm.loops.layers.uv.verify()
    c = Vector(center)
    n = Vector(normal).normalized()
    v = (Vector(up_hint) - n * Vector(up_hint).dot(n)).normalized()
    u = v.cross(n).normalized()
    vs = [bm.verts.new(c + (u * math.cos(k * math.tau / seg) + v * math.sin(k * math.tau / seg)) * r) for k in range(seg)]
    f = bm.faces.new(vs)
    if f.normal.dot(n) < 0:
        bmesh.ops.reverse_faces(bm, faces=[f])
    f.material_index = mat_idx
    for lp in f.loops:
        d = lp.vert.co - c
        lp[uv].uv = (0.5 + 0.5 * (d.dot(u) / r), 0.5 + 0.5 * (d.dot(v) / r))
    return f

def _loft_closed(bm, rings, mat_idx=0, cap_start=True, cap_end=True):
    """Bangun jala padat tertutup mulus dari serangkaian cincin titik (setiap cincin sama jumlah titik)."""
    V = [[bm.verts.new(Vector(p)) for p in r] for r in rings]
    nr, np_ = len(V), len(V[0])
    faces = []
    for i in range(nr - 1):
        for j in range(np_):
            jn = (j + 1) % np_
            try:
                f = bm.faces.new((V[i][j], V[i][jn], V[i + 1][jn], V[i + 1][j]))
                f.material_index = mat_idx
                faces.append(f)
            except ValueError:
                pass
    if cap_start:
        c0 = sum((v.co for v in V[0]), Vector()) / np_
        vc0 = bm.verts.new(c0)
        for j in range(np_):
            jn = (j + 1) % np_
            try:
                f = bm.faces.new((vc0, V[0][jn], V[0][j]))
                f.material_index = mat_idx
                faces.append(f)
            except ValueError:
                pass
    if cap_end:
        c1 = sum((v.co for v in V[-1]), Vector()) / np_
        vc1 = bm.verts.new(c1)
        for j in range(np_):
            jn = (j + 1) % np_
            try:
                f = bm.faces.new((vc1, V[-1][j], V[-1][jn]))
                f.material_index = mat_idx
                faces.append(f)
            except ValueError:
                pass
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces

def _bak_lantai_dan_plafon():
    bm = bmesh.new()
    # 0=Karpet, 1=Hitam_Satin, 2=Plafon, 3=Cat_Dalam, 4=Aluminium, 5=M_BiruMuda, 6=M_BiruTua, 7=M_Merah
    mats = ['Karpet', 'Hitam_Satin', 'Plafon', 'Cat_Dalam', 'Aluminium', 'M_BiruMuda', 'M_BiruTua', 'M_Merah']

    # Lantai kabin utama, firewall, terowongan transmisi, dek jok belakang & sekat belakang
    add_box(bm, B(0.0, 1.52, 0.250), (1.38, 1.88, 0.034), mat_idx=0)
    add_box(bm, B(0.0, 0.59, 0.44),  (1.34, 0.06, 0.36), rot_deg=(18, 0, 0), mat_idx=0)
    add_box(bm, B(0.0, 1.48, 0.355), (0.24, 1.78, 0.19), bev=0.038, mat_idx=0)
    add_box(bm, B(0.0, 2.26, 0.325), (1.30, 0.56, 0.12), mat_idx=0)
    add_box(bm, B(0.0, 2.56, 0.62),  (1.26, 0.05, 0.56), mat_idx=0)

    # Dinding dalam quarter belakang + sill plate ///M3 + bingkai ambang pintu rapi (persis K4_seats_L.jpg!)
    for sx in (-1.0, 1.0):
        add_box(bm, B(sx * 0.695, 2.18, 0.58), (0.040, 0.76, 0.60), mat_idx=1)
        # Ambang pintu dalam (door sill) mengikuti kelandaian bawah bodi + lis hitam + pelat perak ///M3
        add_box(bm, B(sx * 0.718, 1.20, 0.280), (0.088, 1.08, 0.040), mat_idx=3)
        add_box(bm, B(sx * 0.708, 1.20, 0.303), (0.054, 0.96, 0.010), mat_idx=1)
        add_box(bm, B(sx * 0.708, 1.20, 0.309), (0.026, 0.84, 0.004), mat_idx=4)
        for i, mi in enumerate((5, 6, 7)):
            add_box(bm, B(sx * 0.708, 1.18 + i * 0.012, 0.3115), (0.016, 0.008, 0.003), mat_idx=mi)
        # Jamb depan merah ramping & trim pilar B bagian dalam warna charcoal gelap (bukan balok merah tebal!)
        add_box(bm, B(sx * 0.700, 0.625, 0.58), (0.058, 0.050, 0.54), mat_idx=3)
        add_box(bm, B(sx * 0.725, 1.770, 0.58), (0.048, 0.052, 0.54), mat_idx=3)
        # Seal karet hitam bukaan pintu (weatherstrip melingkari ambang pintu bagian dalam, persis K4_seats_L.jpg!)
        add_tube(bm, [B(sx * 0.692, 0.65, 0.30), B(sx * 0.692, 0.64, 0.85), B(sx * 0.535, 1.10, 1.27),
                      B(sx * 0.575, 1.77, 1.27), B(sx * 0.705, 1.76, 0.86), B(sx * 0.705, 1.75, 0.31)],
                 ellipse_2d(0.011, 0.011, 8), mat_idx=1)

    # Rak belakang (rear parcel shelf abu-abu, terlihat lewat kaca belakang persis rear_wing_side.jpg!)
    add_box(bm, B(0.0, 2.75, 0.910), (1.26, 0.40, 0.030), mat_idx=0)
    for x_v in (-0.34, -0.12, 0.12, 0.34):
        add_box(bm, B(x_v, 2.86, 0.927), (0.16, 0.046, 0.007), mat_idx=1)
    for sx in (-1.0, 1.0):
        add_box(bm, B(sx * 0.46, 2.68, 0.933), (0.19, 0.13, 0.016), bev=0.006, mat_idx=1)

    # Plafon charcoal melengkung rapi di dalam atap (aman di dalam atap & jauh dari sudut kaca belakang!)
    xs_pl = np.linspace(-0.45, 0.45, 12)
    ss_pl = np.linspace(1.14, 2.28, 12)
    g_pl = []
    for s in ss_pl:
        zc = float(np.interp(s, atapC[:, 1], atapC[:, 2])) - 0.046
        g_pl.append([B(x, s, zc - 0.036 * (abs(x) / 0.45) ** 2.2) for x in xs_pl])
    add_grid_surface(bm, g_pl, mat_idx=2, outward_ref=Vector((0, 0, -1)))

    # Trim dalam pilar A, B, C (tersembunyi rapi di balik kulit luar pilar, 0 potongan sudut kaca!)
    for sx in (-1.0, 1.0):
        add_tube(bm, [B(sx * 0.645, 0.64, 0.89), B(sx * 0.500, 1.09, 1.27)], ellipse_2d(0.017, 0.017, 10), mat_idx=2)
        add_tube(bm, [B(sx * 0.708, 1.77, 0.86), B(sx * 0.555, 1.79, 1.27)], ellipse_2d(0.019, 0.022, 10), mat_idx=1)
        add_tube(bm, [B(sx * 0.665, 2.86, 0.94), B(sx * 0.515, 2.40, 1.25)], ellipse_2d(0.022, 0.024, 10), mat_idx=2)

    # Sun visor kiri & kanan + spion tengah kabin
    for sx in (-1.0, 1.0):
        add_box(bm, B(sx * 0.25, 1.15, 1.280), (0.34, 0.12, 0.015), rot_deg=(-22, 0, 0), bev=0.005, mat_idx=2)
    add_cyl(bm, B(0.0, 1.07, 1.282), B(0.0, 1.05, 1.215), 0.007, seg=10, mat_idx=1)
    add_box(bm, B(0.0, 1.045, 1.195), (0.20, 0.022, 0.054), bev=0.008, mat_idx=1)

    new_obj('Kabin_Struktur', bm, mats, sharp_angle=45.0)

def _dasbor_setir_dan_konsol():
    """Dasbor E30 berkontur mulus dengan rongga kluster VDO TERBUKA, konsol miring -10° bebas clipping, & setir suede M-Tech II."""
    bm = bmesh.new()
    # 0=Dasbor, 1=Hitam_Satin, 2=Kluster, 3=Radio_OBC, 4=Plakat_Evo, 5=Krom, 6=Kulit_Hitam, 7=Suede, 8=Shifter_Cap, 9=Aluminium, 10=Kaca
    mats = ['Dasbor', 'Hitam_Satin', 'Kluster', 'Radio_OBC', 'Plakat_Evo', 'Krom', 'Kulit_Hitam', 'Suede', 'Shifter_Cap', 'Aluminium', 'Kaca']

    # 1. Badan utama dasbor berkontur lembut (penampang loft membulat E30, x=-0.65..+0.65, persis K1_dash_wide.jpg!)
    # Penampang melintang (s, z) membungkus dari pangkal kaca depan -> puncak dasbor -> bibir membulat -> bagian bawah
    dash_prof = [
        (0.61, 0.878), (0.70, 0.888), (0.83, 0.884), (0.885, 0.865),
        (0.900, 0.825), (0.895, 0.735), (0.870, 0.640), (0.810, 0.595), (0.64, 0.595),
    ]
    rings_d = []
    for x in np.linspace(-0.655, 0.655, 16):
        # Bibir dasbor sisi penumpang agak mundur sedikit membentuk lekuk laci & tray atas
        ds_p = 0.012 if x > 0.18 else 0.0
        rings_d.append([B(x, s - ds_p * (1 if z > 0.84 else 0), z) for s, z in dash_prof])
    _loft_closed(bm, rings_d, mat_idx=0, cap_start=True, cap_end=True)

    # 2. TUDUNG BINNACLE KLUSTER VDO TERBUKA (x=-0.565..-0.125, melengkung halus membungkus rongga kluster!)
    # Bangun cangkang tudung lengkung (atas + sisi kiri + sisi kanan) yang MENYISAKAN rongga terbuka menghadap pengemudi!
    bin_arch = [
        (-0.565, 0.768), (-0.560, 0.855), (-0.530, 0.910), (-0.455, 0.938),
        (-0.345, 0.944), (-0.235, 0.938), (-0.160, 0.910), (-0.130, 0.855), (-0.125, 0.768),
    ]
    # Tebal dinding tudung 18 mm, memanjang dari s=0.72 (belakang kaca) ke bibir visor s=0.985!
    g_hood_o, g_hood_i = [], []
    for s_h, r_exp in ((0.73, 0.0), (0.84, 0.004), (0.93, 0.005), (0.985, 0.0)):
        g_hood_o.append([B(x, s_h, z + r_exp) for x, z in bin_arch])
        g_hood_i.append([B(x + (0.016 if x < -0.345 else -0.016), s_h, z - 0.018) for x, z in bin_arch])
    add_grid_surface(bm, g_hood_o, mat_idx=0, outward_ref=Vector((0, 0, 1)))
    add_grid_surface(bm, g_hood_i, mat_idx=1, outward_ref=Vector((0, 0, -1)))
    # Tutup bibir depan tudung menghadap pengemudi (s=0.985)
    add_grid_surface(bm, [g_hood_o[-1], g_hood_i[-1]], mat_idx=0, outward_ref=Vector((0, -1, 0)))
    # Pelat dasar bawah rongga kluster
    add_box(bm, B(-0.345, 0.88, 0.768), (0.42, 0.20, 0.022), mat_idx=1)

    # WAJAH KLUSTER VDO 260 km/h + OIL TEMP (terbuka 100% di s=0.918..0.934, miring ergonomis menghadap mata pengemudi!)
    _quad_uv(bm,
             B(-0.525, 0.932, 0.782),
             B(-0.165, 0.932, 0.782),
             B(-0.165, 0.914, 0.912),
             B(-0.525, 0.914, 0.912),
             mat_idx=2)
    # Kaca bening pelindung kluster (+6 mm di depan dial)
    _quad_uv(bm,
             B(-0.530, 0.942, 0.780),
             B(-0.160, 0.942, 0.780),
             B(-0.160, 0.922, 0.916),
             B(-0.530, 0.922, 0.916),
             mat_idx=10)

    # 3. KONSOL TENGAH E30 MIRING +10° KE PENGEMUDI (-X) — 100% BEBAS CLIPPING (persis K1_dash_wide & K11_console!)
    ang_c = math.radians(10.0)
    ca, sa = math.cos(ang_c), math.sin(ang_c)
    x0_c, s0_c = 0.045, 0.948
    def _pc(u_loc, d_out, z):
        # u_loc: -0.15 (kiri) .. +0.15 (kanan); d_out > 0 maju ke arah pengemudi (-X, +s)!
        return B(x0_c + u_loc * ca - d_out * sa, s0_c + u_loc * sa + d_out * ca, z)

    # Kotak badan konsol belakang dengan bahu atas membulat menyatu ke dasbor (d_out <= 0.000, 100% BEBAS clipping!)
    g_c0 = [
        [_pc(-0.162, -0.140, 0.525), _pc(0.162, -0.140, 0.525), _pc(0.162, -0.140, 0.870), _pc(-0.162, -0.140, 0.870)],
        [_pc(-0.162,  0.000, 0.525), _pc(0.162,  0.000, 0.525), _pc(0.162,  0.000, 0.858), _pc(-0.162,  0.000, 0.858)],
        [_pc(-0.156, -0.004, 0.525), _pc(0.156, -0.004, 0.525), _pc(0.156, -0.010, 0.872), _pc(-0.156, -0.010, 0.872)],
    ]
    _loft_closed(bm, g_c0[:2], mat_idx=0, cap_start=True, cap_end=True)
    # Bingkai ventilasi AC atas
    g_ac = [
        [_pc(-0.148, -0.010, 0.798), _pc(0.148, -0.010, 0.798), _pc(0.148, -0.010, 0.854), _pc(-0.148, -0.010, 0.854)],
        [_pc(-0.148,  0.006, 0.798), _pc(0.148,  0.006, 0.798), _pc(0.148,  0.006, 0.854), _pc(-0.148,  0.006, 0.854)],
    ]
    _loft_closed(bm, g_ac, mat_idx=1, cap_start=True, cap_end=True)

    # 4 kisi bilah horizontal ventilasi AC tengah (d_out = +0.009)
    for k in range(4):
        zk = 0.810 + k * 0.014
        add_tube(bm, [_pc(-0.138, 0.010, zk), _pc(0.138, 0.010, zk)],
                 [(-0.003, -0.002), (0.003, -0.002), (0.003, 0.002), (-0.003, 0.002)], cap=True, mat_idx=0)
    # Ventilasi AC samping kiri & kanan dasbor
    for sx in (-1.0, 1.0):
        add_box(bm, B(sx * 0.595, 0.902, 0.822), (0.088, 0.020, 0.056), mat_idx=1)

    # PANEL RADIO BMW BAVARIA C + 13-BUTTON OBC + KONTROL IKLIM (d_out = +0.004 — 100% DI DEPAN badan konsol!)
    _quad_uv(bm, _pc(-0.142, 0.004, 0.625), _pc(0.142, 0.004, 0.625),
             _pc(0.142, 0.004, 0.788), _pc(-0.142, 0.004, 0.788), mat_idx=3)

    # PLAKAT PERAK '///M Sport Evolution 1990 — BMW Motorsport GmbH' (d_out = +0.005 — 100% TERLIHAT JELAS!)
    _quad_uv(bm, _pc(-0.078, 0.005, 0.550), _pc(0.078, 0.005, 0.550),
             _pc(0.078, 0.005, 0.606), _pc(-0.078, 0.005, 0.606), mat_idx=4)

    # Laci penumpang kanan + gagang pembuka
    add_box(bm, B(0.415, 0.902, 0.675), (0.40, 0.028, 0.165), bev=0.010, mat_idx=0)
    add_box(bm, B(0.325, 0.918, 0.732), (0.072, 0.012, 0.020), mat_idx=1)

    # 4. Konsol lantai tengah + tuas gigi suede dogleg Getrag 265 + saklar jendela listrik + rem tangan suede!
    add_box(bm, B(0.0, 1.36, 0.452), (0.22, 0.86, 0.115), bev=0.018, mat_idx=0)
    # Bingkai gaiter & 2 saklar power window kiri/kanan tuas gigi (persis K1_dash_wide.jpg!)
    add_box(bm, B(0.0, 1.18, 0.512), (0.145, 0.165, 0.010), bev=0.004, mat_idx=1)
    for sx in (-1.0, 1.0):
        add_box(bm, B(sx * 0.088, 1.16, 0.514), (0.018, 0.032, 0.012), mat_idx=1)
    # Gaiter kulit berlipit & kenop suede + cap dogleg R-2-4/1-3-5
    add_cyl(bm, B(0.0, 1.18, 0.505), B(0.0, 1.18, 0.590), 0.064, seg=14, r2=0.019, mat_idx=6)
    p_sh0 = B(0.0, 1.18, 0.590)
    p_sh1 = B(0.0, 1.20, 0.672)
    n_prev = len(bm.faces)
    putar(bm, p_sh0, (p_sh1 - p_sh0).normalized(), [
        (0.000, 0.012), (0.032, 0.014), (0.055, 0.022), (0.078, 0.025), (0.088, 0.021), (0.090, 0.016),
    ], seg=22, tutup=True)
    for f in list(bm.faces)[n_prev:]:
        f.material_index = 7
    _disk_uv_facing(bm, p_sh1 + Vector((0, -0.001, 0.008)), Vector((0, -0.18, 0.98)), Vector((0, 1, 0)), 0.017, seg=20, mat_idx=8)

    # Rem tangan suede + kompartemen kaset kecil di belakangnya
    add_box(bm, B(-0.04, 1.48, 0.512), (0.046, 0.24, 0.042), rot_deg=(12, 0, 0), bev=0.012, mat_idx=6)
    add_cyl(bm, B(-0.04, 1.45, 0.532), B(-0.04, 1.32, 0.576), 0.0165, seg=16, r2=0.0145, mat_idx=7)
    add_cyl(bm, B(-0.04, 1.32, 0.576), B(-0.04, 1.305, 0.581), 0.0075, seg=12, mat_idx=5)
    add_box(bm, B(0.045, 1.54, 0.512), (0.072, 0.16, 0.012), mat_idx=1)

    # 5. 3 Pedal + M dead-pedal footrest di ruang kaki pengemudi (persis K15_pedals.jpg!)
    add_box(bm, B(-0.580, 0.72, 0.365), (0.066, 0.020, 0.22), rot_deg=(36, 0, 0), mat_idx=1)
    add_box(bm, B(-0.549, 0.72, 0.365), (0.008, 0.022, 0.22), rot_deg=(36, 0, 0), mat_idx=9)
    for x_p in (-0.455, -0.345):
        add_cyl(bm, B(x_p, 0.67, 0.56), B(x_p, 0.73, 0.39), 0.009, seg=10, mat_idx=1)
        add_box(bm, B(x_p, 0.74, 0.385), (0.054, 0.016, 0.066), rot_deg=(24, 0, 0), bev=0.004, mat_idx=1)
    add_box(bm, B(-0.235, 0.72, 0.375), (0.046, 0.016, 0.195), rot_deg=(28, 0, 0), bev=0.004, mat_idx=1)

    new_obj('Dasbor_dan_Konsol', bm, mats, sharp_angle=45.0)

    # 6. SETIR 3-PALANG SUEDE M-TECH II BERKONTUR (persis K1_dash_wide & K9_wheel!)
    bm_st = bmesh.new()
    mats_st = ['Suede', 'Kulit_Hitam', 'Hitam_Satin', 'Emblem_BMW', 'M_BiruMuda', 'M_BiruTua', 'M_Merah']
    c_sw = B(-0.348, 1.120, 0.790)
    n_sw = Vector((0.0, -0.935, 0.355)).normalized()
    u_sw = Vector((1.0, 0.0, 0.0))
    v_sw = n_sw.cross(u_sw).normalized()
    if v_sw.z < 0:
        v_sw = -v_sw

    # Kolom kemudi & tangkai sein/wiper
    add_cyl(bm_st, c_sw - n_sw * 0.22, c_sw - n_sw * 0.036, 0.042, seg=18, r2=0.036, mat_idx=2)
    for sgn in (-1.0, 1.0):
        add_cyl(bm_st, c_sw - n_sw * 0.08 + u_sw * (sgn * 0.035),
                c_sw - n_sw * 0.07 + u_sw * (sgn * 0.145) + v_sw * 0.018, 0.0075, seg=10, r2=0.0055, mat_idx=2)

    # Lingkar luar setir SUEDE tebal (r=0.178 m)
    r_sw = 0.178
    pts_rim = [c_sw + (u_sw * math.cos(a) + v_sw * math.sin(a)) * r_sw for a in np.linspace(0, math.tau, 48, endpoint=False)]
    add_tube(bm_st, pts_rim, ellipse_2d(0.0178, 0.0178, 16), closed=True, mat_idx=0)

    # 3 palang tebal M-Tech II berlapis suede + sambungan bantalan klakson lembut
    for dx, dy in ((-1.0, 0.0), (1.0, 0.0), (0.0, -1.0)):
        dir_sp = (u_sw * dx + v_sw * dy).normalized()
        p0 = c_sw - n_sw * 0.016 + dir_sp * 0.050
        p1 = c_sw - n_sw * 0.003 + dir_sp * (r_sw - 0.008)
        w_sp = 0.029 if dy < 0 else 0.025
        add_tube(bm_st, [p0, p1], [(-w_sp, -0.013), (w_sp, -0.013), (w_sp * 0.85, 0.013), (-w_sp * 0.85, 0.013)],
                 cap=True, mat_idx=0, up_hint=n_sw)

    # Bantalan klakson tengah M-Tech II berkontur halus (bukan kerucut polos!)
    pad_2d = bulat([(-0.072, 0.035), (0.072, 0.035), (0.068, -0.042), (0.028, -0.072), (-0.028, -0.072), (-0.068, -0.042)], 0.024, n=4)
    rings_pad = []
    for d_p, sc in ((-0.032, 0.88), (-0.012, 1.00), (0.006, 0.96), (0.016, 0.82)):
        rings_pad.append([c_sw + n_sw * d_p + (u_sw * px + v_sw * py) * sc for px, py in pad_2d])
    _loft_closed(bm_st, rings_pad, mat_idx=1, cap_start=True, cap_end=True)

    # Emblem BMW tengah (r=26 mm) + mini badge ///M pada palang bawah setir
    _disk_uv_facing(bm_st, c_sw + n_sw * 0.0185, n_sw, v_sw, 0.026, seg=24, mat_idx=3)
    for i, mi in enumerate((4, 5, 6)):
        p_m = c_sw - n_sw * 0.003 - v_sw * 0.118 + u_sw * (-0.010 + i * 0.0055)
        add_box(bm_st, p_m + n_sw * 0.015, (0.0045, 0.004, 0.013), mat_idx=mi)

    new_obj('Setir_MTech_II', bm_st, mats_st, sharp_angle=52.0)

def _buat_jok_recaro_halus(bm, x_c):
    """Jok bucket Recaro SR kulit Nappa hitam berkontur mulus (surface loft organik, BUKAN kotak bertumpuk!) persis K4_seats_L.jpg."""
    # Mat index: 0=Kulit_Hitam, 1=Hitam_Satin, 2=Aluminium, 3=M_BiruMuda, 4=M_BiruTua, 5=M_Merah
    sx = -1.0 if x_c < 0 else 1.0

    # 1. Rel jok & rangka bawah hitam
    for dx in (-0.175, 0.175):
        add_box(bm, B(x_c + dx, 1.42, 0.292), (0.030, 0.44, 0.042), mat_idx=1)
    add_box(bm, B(x_c, 1.42, 0.338), (0.40, 0.42, 0.048), mat_idx=1)

    # 2. BANTALAN DUDUK RECARO SR BERKONTUR U (surface loft 10 stasiun dari ujung paha s=1.18 -> pangkal sandaran s=1.64!)
    def _ring_pan(s, w_in, w_out, z_bot, z_mid, z_bol):
        # 14 titik penampang U berkontur lembut di bidang x-z
        pts_xz = [
            (-w_out, z_bot + 0.025), (-w_out - 0.012, z_mid + 0.02), (-w_out, z_bol),
            (-w_in - 0.022, z_bol + 0.012), (-w_in, z_mid + 0.012), (-w_in * 0.45, z_mid),
            (0.0, z_mid - 0.004), (w_in * 0.45, z_mid), (w_in, z_mid + 0.012),
            (w_in + 0.022, z_bol + 0.012), (w_out, z_bol), (w_out + 0.012, z_mid + 0.02),
            (w_out, z_bot + 0.025), (w_out * 0.65, z_bot), (-w_out * 0.65, z_bot),
        ]
        return [B(x_c + dx, s, z) for dx, z in pts_xz]

    st_pan = [
        # (s, w_in, w_out, z_bot, z_mid, z_bol)
        (1.16, 0.130, 0.205, 0.408, 0.445, 0.468),
        (1.20, 0.145, 0.242, 0.382, 0.455, 0.500),
        (1.28, 0.148, 0.254, 0.365, 0.448, 0.512),
        (1.38, 0.148, 0.258, 0.355, 0.436, 0.518),
        (1.48, 0.146, 0.256, 0.348, 0.422, 0.512),
        (1.58, 0.144, 0.248, 0.345, 0.412, 0.495),
        (1.65, 0.135, 0.228, 0.355, 0.410, 0.465),
    ]
    _loft_closed(bm, [_ring_pan(*st) for st in st_pan], mat_idx=0, cap_start=True, cap_end=True)

    # 3. SANDARAN PUNGGUNG RECARO SR + HIGH-BACK HEADREST TERINTEGRASI (loft 12 stasiun mulus dari pinggang z=0.41 -> puncak z=1.18!)
    def _ring_back(s_c, z_c, w_in, w_out, th_mid, bol_d):
        # Miring rebah ~18°: normal depan (-s), normal belakang (+s)
        # 16 titik melingkar membentuk sandaran bucket peluk samping (wing bolsters) mulus!
        pts_xs = [
            (-w_out, s_c + 0.022), (-w_out - 0.008, s_c - bol_d * 0.45), (-w_out + 0.014, s_c - bol_d),
            (-w_in - 0.015, s_c - bol_d * 0.92), (-w_in, s_c - th_mid * 0.45), (-w_in * 0.45, s_c - th_mid * 0.35),
            (0.0, s_c - th_mid * 0.32), (w_in * 0.45, s_c - th_mid * 0.35), (w_in, s_c - th_mid * 0.45),
            (w_in + 0.015, s_c - bol_d * 0.92), (w_out - 0.014, s_c - bol_d), (w_out + 0.008, s_c - bol_d * 0.45),
            (w_out, s_c + 0.022), (w_out * 0.72, s_c + 0.056), (0.0, s_c + 0.064), (-w_out * 0.72, s_c + 0.056),
        ]
        return [B(x_c + dx, s_, z_c) for dx, s_ in pts_xs]

    st_back = [
        # (s_c, z_c, w_in, w_out, th_mid, bol_d)
        (1.615, 0.415, 0.138, 0.228, 0.055, 0.075),
        (1.635, 0.490, 0.146, 0.252, 0.062, 0.118),
        (1.662, 0.585, 0.142, 0.256, 0.062, 0.132),
        (1.690, 0.685, 0.136, 0.246, 0.060, 0.125),
        (1.720, 0.790, 0.132, 0.236, 0.058, 0.108),
        (1.748, 0.895, 0.124, 0.215, 0.056, 0.088),
        (1.772, 0.985, 0.102, 0.174, 0.052, 0.064),  # penyempitan bahu di area lubang harness!
        (1.792, 1.055, 0.088, 0.142, 0.050, 0.052),  # leher headrest terintegrasi
        (1.806, 1.120, 0.082, 0.132, 0.048, 0.048),  # sandaran kepala Recaro SR
        (1.815, 1.168, 0.064, 0.108, 0.040, 0.036),  # puncak membulat
    ]
    _loft_closed(bm, [_ring_back(*st) for st in st_back], mat_idx=0, cap_start=True, cap_end=True)

    # 4. Garis jahitan lipit horizontal halus (pleat grooves tipis pada bantal duduk & sandaran)
    for s_p, z_p in ((1.28, 0.450), (1.38, 0.438), (1.48, 0.424)):
        add_tube(bm, [B(x_c - 0.135, s_p, z_p), B(x_c + 0.135, s_p, z_p)], ellipse_2d(0.004, 0.003, 6), mat_idx=1)
    for s_p, z_p in ((1.645, 0.55), (1.675, 0.65), (1.705, 0.75), (1.735, 0.85)):
        add_tube(bm, [B(x_c - 0.122, s_p - 0.022, z_p), B(x_c + 0.122, s_p - 0.022, z_p)], ellipse_2d(0.004, 0.003, 6), mat_idx=1)

    # 5. LUBANG HARNESS PERAK RECARO SR (tertanam rata rapi di bahu sandaran z=1.01, persis rear_close.jpg & K4_seats_L.jpg!)
    for dx_h in (-0.050, 0.050):
        add_box(bm, B(x_c + dx_h, 1.788, 1.012), (0.064, 0.072, 0.028), rot_deg=(-17, 0, 0), bev=0.006, mat_idx=2)
        add_box(bm, B(x_c + dx_h, 1.788, 1.012), (0.044, 0.078, 0.014), rot_deg=(-17, 0, 0), mat_idx=1)

    # 6. Pita diagonal tricolor ///M rata pada bahu luar sandaran (persis K4_seats_L.jpg!)
    for i, mi in enumerate((3, 4, 5)):
        add_box(bm, B(x_c + sx * 0.160, 1.662 + i * 0.005, 0.835 + i * 0.013),
                (0.052, 0.010, 0.009), rot_deg=(-18, sx * 26, 0), mat_idx=mi)

    # Kenop recline bundar di sisi luar engsel
    add_cyl(bm, B(x_c + sx * 0.232, 1.60, 0.41), B(x_c + sx * 0.268, 1.60, 0.41), 0.036, seg=18, mat_idx=1)

def _jok_dan_sabuk_merah():
    bm = bmesh.new()
    # 0=Kulit_Hitam, 1=Hitam_Satin, 2=Aluminium, 3=M_BiruMuda, 4=M_BiruTua, 5=M_Merah, 6=Sabuk_Merah
    mats = ['Kulit_Hitam', 'Hitam_Satin', 'Aluminium', 'M_BiruMuda', 'M_BiruTua', 'M_Merah', 'Sabuk_Merah']

    # Sepasang jok Recaro SR depan berkontur mulus!
    _buat_jok_recaro_halus(bm, -0.352)
    _buat_jok_recaro_halus(bm,  0.352)

    # Jok belakang 2+2 bucket berkontur mulus (persis K14_rear_bench.jpg!)
    for sx in (-1.0, 1.0):
        xc = sx * 0.355
        # Bantalan duduk belakang berkontur
        rings_rb = []
        for s_r, zb, zt, zbl in ((1.94, 0.40, 0.495, 0.515), (2.06, 0.38, 0.482, 0.510),
                                 (2.20, 0.37, 0.465, 0.500), (2.34, 0.37, 0.455, 0.488)):
            pts = [(-0.22, zb), (-0.23, zbl), (-0.14, zt), (0.0, zt - 0.006), (0.14, zt), (0.23, zbl), (0.22, zb)]
            rings_rb.append([B(xc + dx, s_r, z) for dx, z in pts])
        _loft_closed(bm, rings_rb, mat_idx=0, cap_start=True, cap_end=True)

        # Sandaran punggung belakang berkontur
        rings_rk = []
        for t in np.linspace(0.0, 1.0, 6):
            s_k = 2.36 + t * 0.165
            z_k = 0.47 + t * 0.425
            w_o = 0.235 - 0.015 * t
            pts = [(-w_o, s_k + 0.02), (-w_o, s_k - 0.055), (-0.13, s_k - 0.032), (0.0, s_k - 0.028),
                   (0.13, s_k - 0.032), (w_o, s_k - 0.055), (w_o, s_k + 0.02), (0.0, s_k + 0.055)]
            rings_rk.append([B(xc + dx, s_, z_k) for dx, s_ in pts])
        _loft_closed(bm, rings_rk, mat_idx=0, cap_start=True, cap_end=True)

        # Garis diagonal tricolor ///M di sudut bahu luar jok belakang (persis K14_rear_bench.jpg!)
        for i, mi in enumerate((3, 4, 5)):
            add_box(bm, B(sx * 0.495, 2.458 + i * 0.005, 0.79 + i * 0.015),
                    (0.062, 0.012, 0.010), rot_deg=(-22, sx * 26, 0), mat_idx=mi)

    # Konsol tengah jok belakang berkontur + 2 gesper sabuk dengan tombol MERAH!
    add_box(bm, B(0.0, 2.14, 0.465), (0.22, 0.40, 0.145), bev=0.038, mat_idx=0)
    add_box(bm, B(0.0, 2.43, 0.70),  (0.22, 0.13, 0.44), rot_deg=(-22, 0, 0), bev=0.038, mat_idx=0)
    for sx in (-1.0, 1.0):
        add_box(bm, B(sx * 0.132, 1.54, 0.475), (0.030, 0.052, 0.072), rot_deg=(-12, 0, 0), mat_idx=1)
        add_box(bm, B(sx * 0.132, 1.535, 0.512), (0.022, 0.026, 0.014), mat_idx=6)
        add_box(bm, B(sx * 0.055, 2.34, 0.540), (0.032, 0.048, 0.052), mat_idx=1)
        add_box(bm, B(sx * 0.055, 2.336, 0.566), (0.024, 0.026, 0.012), mat_idx=6)

    # SIGNATURE SPORT EVOLUTION BRIGHT RED SEATBELTS (vertikal rapi di pilar B & tepi luar jok belakang, persis K14_rear_bench.jpg!)
    belt_prof = [(-0.022, -0.0020), (0.022, -0.0020), (0.022, 0.0020), (-0.022, 0.0020)]
    for sx in (-1.0, 1.0):
        # Sabuk depan MERAH: turun lurus di sisi dalam pilar B
        p_anc_t = B(sx * 0.615, 1.762, 1.185)
        p_anc_m = B(sx * 0.655, 1.752, 0.820)
        p_anc_b = B(sx * 0.665, 1.745, 0.340)
        add_tube(bm, [p_anc_t, p_anc_m, p_anc_b], belt_prof, cap=True, mat_idx=6, up_hint=Vector((sx, 0, 0)))
        add_box(bm, p_anc_t + Vector((-sx * 0.01, 0, 0)), (0.024, 0.052, 0.052), mat_idx=1)
        add_box(bm, B(sx * 0.648, 1.735, 0.68), (0.012, 0.046, 0.064), mat_idx=2)

        # Sabuk belakang MERAH: turun VERTIKAL di sepanjang bolster luar jok belakang (persis K14_rear_bench.jpg!)
        p_r0 = B(sx * 0.555, 2.495, 0.905)
        p_r1 = B(sx * 0.555, 2.410, 0.700)
        p_r2 = B(sx * 0.555, 2.335, 0.505)
        add_tube(bm, [p_r0, p_r1, p_r2], belt_prof, cap=True, mat_idx=6, up_hint=Vector((0, 1, 0)))

    new_obj('Jok_dan_Sabuk_Merah', bm, mats, sharp_angle=52.0)

def _door_cards_berengsel():
    """Door card kulit Nappa hitam berlipit horizontal + armrest miring E30 + bingkai dalam merah 100% DI DALAM kulit pintu!"""
    E = engsel_siap()
    # 0=Cat_Dalam, 1=Kulit_Hitam, 2=Hitam_Satin, 3=Krom
    mats = ['Cat_Dalam', 'Kulit_Hitam', 'Hitam_Satin', 'Krom']

    def _x_door(s, z):
        """Ambil x kulit luar pintu yang tepat lalu mundurkan masuk aman agar 0.000 mm tembus keluar!"""
        F = PIN_B if z < 0.46 else (PIN_M if z < 0.77 else PIN_A)
        return float(sf(F, 0.80, s, z)[0])

    for sx, nm in ((1.0, 'R'), (-1.0, 'L')):
        piv = E[nm].location
        L = lambda p: p - piv
        bm = bmesh.new()

        # 1. Cangkang pelat dalam pintu warna merah bodi (mengikuti kontur pintu secara eksak, 18..24 mm DI DALAM kulit luar!)
        ss_d = np.linspace(0.64, 1.74, 10)
        zs_d = np.linspace(0.315, 0.855, 8)
        g_in = [[L(B(sx * (_x_door(s, z) - 0.026), s, z)) for s in ss_d] for z in zs_d]
        add_grid_surface(bm, g_in, mat_idx=0, outward_ref=Vector((-sx, 0, 0)))
        g_fr = [[L(B(sx * (_x_door(0.635, z) - 0.008), 0.635, z)), L(B(sx * (_x_door(0.640, z) - 0.026), 0.640, z))] for z in zs_d]
        g_bk = [[L(B(sx * (_x_door(1.748, z) - 0.008), 1.748, z)), L(B(sx * (_x_door(1.748, z) - 0.026), 1.740, z))] for z in zs_d]
        g_bt = [[L(B(sx * (_x_door(s, 0.305) - 0.010), s, 0.305)), L(B(sx * (_x_door(s, 0.315) - 0.026), s, 0.315))] for s in ss_d]
        add_grid_surface(bm, g_fr, mat_idx=0, outward_ref=Vector((0, 1, 0)))
        add_grid_surface(bm, g_bk, mat_idx=0, outward_ref=Vector((0, -1, 0)))
        add_grid_surface(bm, g_bt, mat_idx=0, outward_ref=Vector((0, 0, -1)))
        # Pelat kunci latch krom pada sisi belakang pintu
        add_box(bm, L(B(sx * (_x_door(1.745, 0.645) - 0.022), 1.750, 0.645)), (0.020, 0.010, 0.064), mat_idx=3)

        # 2. Panel door card kulit hitam utama (s=0.69..1.70, z=0.340..0.842, mengikuti kelandaian pintu!)
        ss_c = np.linspace(0.69, 1.70, 9)
        zs_c = np.linspace(0.340, 0.842, 7)
        g_dc = [[L(B(sx * (_x_door(s, z) - 0.044), s, z)) for s in ss_c] for z in zs_c]
        add_grid_surface(bm, g_dc, mat_idx=1, outward_ref=Vector((-sx, 0, 0)))
        # Bibir atas door card (window sill roll hitam tebal)
        pts_roll = [L(B(sx * (_x_door(s, 0.845) - 0.042), s, 0.845)) for s in ss_c]
        add_tube(bm, pts_roll, ellipse_2d(0.020, 0.020, 12), cap=True, mat_idx=1)

        # 6 baris lipitan kulit horizontal khas E30 M3 (persis K6_door_L.jpg!)
        for k in range(6):
            zk = 0.535 + k * 0.044
            pts_pl = [L(B(sx * (_x_door(s, zk) - 0.052), s, zk)) for s in np.linspace(0.75, 1.62, 8)]
            add_tube(bm, pts_pl, ellipse_2d(0.008, 0.016, 10), cap=True, mat_idx=1)

        # Sandaran tangan & pegangan tarik miring ikonik E30 + tombol spion (persis K6_door_L.jpg!)
        p_arm = [
            L(B(sx * (_x_door(0.84, 0.635) - 0.075), 0.84, 0.635)),
            L(B(sx * (_x_door(1.04, 0.590) - 0.082), 1.04, 0.590)),
            L(B(sx * (_x_door(1.32, 0.585) - 0.082), 1.32, 0.585)),
            L(B(sx * (_x_door(1.44, 0.595) - 0.068), 1.44, 0.595)),
        ]
        add_tube(bm, p_arm, ellipse_2d(0.022, 0.026, 12), cap=True, mat_idx=2)
        add_tube(bm, [L(B(sx * (_x_door(0.86, 0.635) - 0.076), 0.86, 0.635)),
                      L(B(sx * (_x_door(0.79, 0.745) - 0.060), 0.79, 0.745))],
                 ellipse_2d(0.020, 0.020, 10), cap=True, mat_idx=2)

        # Gagang pembuka pintu dalam tertanam + map pocket plastik hitam + pin kunci pintu
        add_box(bm, L(B(sx * (_x_door(1.08, 0.735) - 0.056), 1.08, 0.735)), (0.018, 0.092, 0.048), mat_idx=2)
        add_box(bm, L(B(sx * (_x_door(1.04, 0.425) - 0.074), 1.04, 0.425)), (0.050, 0.54, 0.120), bev=0.008, mat_idx=2)
        add_cyl(bm, L(B(sx * (_x_door(1.64, 0.845) - 0.045), 1.64, 0.845)),
                L(B(sx * (_x_door(1.64, 0.845) - 0.045), 1.64, 0.885)), 0.0055, seg=10, mat_idx=2)

        new_obj(f'DoorCard_{nm}', bm, mats, parent=E[nm], sharp_angle=48.0)

def _ruang_bagasi_dalam():
    """Ruang bagasi berkarpet charcoal + panel dalam tutup bagasi berbentuk T melengkung (AMAN 25 mm di balik kulit bagasi & lampu!)."""
    E = engsel_siap()
    piv = E['B'].location
    L = lambda p: p - piv

    # 1. Ruang bagasi tetap (dinding samping berhenti di z=0.87 agar rapi di bawah talang merah saat dibuka!)
    bm = bmesh.new()
    mats = ['Karpet', 'Hitam_Satin', 'Cat_Dalam']
    add_box(bm, B(0.0, 3.00, 0.365), (1.16, 0.74, 0.035), mat_idx=0)
    add_box(bm, B(0.0, 2.64, 0.62),  (1.14, 0.04, 0.50), mat_idx=0)
    add_box(bm, B(0.0, 3.34, 0.48),  (1.18, 0.04, 0.24), mat_idx=1)
    for sx in (-1.0, 1.0):
        add_box(bm, B(sx * 0.585, 2.98, 0.61), (0.036, 0.68, 0.48), mat_idx=0)
        # Talang air merah & seal karet bibir bagasi
        add_box(bm, B(sx * 0.652, 3.20, 0.916), (0.052, 0.42, 0.022), mat_idx=2)
        add_box(bm, B(sx * 0.632, 3.20, 0.930), (0.015, 0.42, 0.012), mat_idx=1)
    add_box(bm, B(0.0, 2.985, 0.930), (1.26, 0.018, 0.012), mat_idx=1)
    new_obj('Ruang_Bagasi', bm, mats, sharp_angle=45.0)

    # 2. Lapisan dalam tutup bagasi berbentuk T MELENGKUNG (mengikuti sf(BAG_BLK) - 24 mm -> 0.000 mm tembus lampu & cat!)
    bm_lid = bmesh.new()
    # A. Lapisan bawah dek atas tutup bagasi (s=3.02..3.37, |x|<=0.58, tepat 20 mm di bawah BAG_TOP!)
    xs_top = np.linspace(-0.58, 0.58, 12)
    ss_top = np.linspace(3.03, 3.37, 6)
    g_top = []
    for s_ in ss_top:
        row = []
        for x_ in xs_top:
            p = sf(BAG_TOP, abs(x_), s_, 0.95)
            row.append(L(B(math.copysign(p[0], x_) if x_ != 0 else 0.0, p[1], p[2] - 0.022)))
        g_top.append(row)
    add_grid_surface(bm_lid, g_top, mat_idx=0, outward_ref=Vector((0, 0, -1)))

    # B. Bagian belakang ATAS tutup bagasi (HANYA di atas lampu belakang: z=0.805..0.910, |x|<=0.56, mundur 26 mm ke dalam!)
    xs_u = np.linspace(-0.56, 0.56, 12)
    zs_u = np.linspace(0.805, 0.910, 4)
    g_bu = []
    for z_ in zs_u:
        row = []
        for x_ in xs_u:
            p = sf(BAG_BLK, abs(x_), 3.44, z_)
            row.append(L(B(math.copysign(p[0], x_) if x_ != 0 else 0.0, p[1] - 0.026, p[2])))
        g_bu.append(row)
    add_grid_surface(bm_lid, g_bu, mat_idx=0, outward_ref=Vector((0, 1, 0)))

    # C. Bagian belakang BAWAH tutup bagasi (HANYA di antara kedua lampu belakang: |x|<=0.275, z=0.585..0.808!)
    xs_l = np.linspace(-0.275, 0.275, 8)
    zs_l = np.linspace(0.585, 0.808, 4)
    g_bl = []
    for z_ in zs_l:
        row = []
        for x_ in xs_l:
            p = sf(BAG_BLK, abs(x_), 3.44, z_)
            row.append(L(B(math.copysign(p[0], x_) if x_ != 0 else 0.0, p[1] - 0.026, p[2])))
        g_bl.append(row)
    add_grid_surface(bm_lid, g_bl, mat_idx=0, outward_ref=Vector((0, 1, 0)))

    # Kotak tool-kit BMW klasik di sisi bawah dek tutup bagasi + 2 engsel gooseneck
    add_box(bm_lid, L(B(0.0, 3.22, 0.914)), (0.34, 0.17, 0.022), bev=0.005, mat_idx=1)
    for sx in (-1.0, 1.0):
        add_cyl(bm_lid, L(B(sx * 0.56, 2.99, 0.925)), L(B(sx * 0.56, 3.16, 0.915)), 0.0085, seg=10, mat_idx=1)
    new_obj('Lapisan_Dalam_Bagasi', bm_lid, ['Karpet', 'Hitam_Satin'], parent=E['B'], sharp_angle=45.0)

def kabin():
    _bak_lantai_dan_plafon()
    _dasbor_setir_dan_konsol()
    _jok_dan_sabuk_merah()
    _door_cards_berengsel()
    _ruang_bagasi_dalam()

BAGIAN = dict(kabin=kabin)
