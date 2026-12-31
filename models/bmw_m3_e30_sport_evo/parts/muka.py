"""Muka depan 1990 BMW M3 Sport Evolution (E30 / Evo III):
- Gril hitam bilah horizontal penuh & 4 lampu bulat kembar E30 (lampu luar ellipsoid 'smiley' + dalam high-beam)
- Twin kidney grille krom legendaris + bilah vertikal hitam
- Badge ///M3 di gril kiri (asimetris sesuai D1 / front_hl_L.jpg!) + emblem BMW depan pada hidung kap
- Strip karet hitam bumper depan + lampu sein oranye tertanam + saluran pendingin rem Sport Evo (brake ducts)
- Splitter dagu hitam adjustable khas Sport Evolution + pelat Euro Spanyol M·6269·LW."""
import math
import numpy as np
import bmesh
from mathutils import Vector, Matrix
from .bentuk import *
from .bodi import sf, BMD_F2, _bmDS_c, _bmDS_s, _bmDA_c, _bmDA_s, _bmDB_f, _bmDB_c, _bmDB_s
from .dasar import UKUR
from .common import B, B_pt, new_obj, add_box, add_cyl, add_tube, add_grid_surface, ellipse_2d, rounded_rect_2d
from .alat import putar, dasar, rangka3, pelat, bulat, lingkar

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
    # Pastikan v menunjuk ke atas (+Z) agar huruf BMW tegak!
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

def _s_muka(x):
    """Interpolasi kedalaman s muka gril sepanjang x (menyesuaikan lengkung hidung E30!)."""
    ax = abs(x)
    return float(np.interp(ax, [0.0, 0.14, 0.42, 0.60, 0.70], [-0.725, -0.718, -0.660, -0.620, -0.592]))

def _s_bumper(x):
    """Interpolasi s permukaan depan bumper sepanjang x."""
    ax = abs(x)
    return float(np.interp(ax, [0.0, 0.25, 0.50, 0.67, 0.755], [-0.788, -0.782, -0.748, -0.684, -0.594]))

def _gril_dan_kidney():
    # 1. Kotak belakang gelap & panel gril hitam bilah horizontal (kiri & kanan dari kidney hingga lampu luar)
    bm_g = bmesh.new()
    # Dinding belakang hitam penuh menutup rongga gril (z=0.525..0.715, x=-0.70..+0.70)
    xs = np.linspace(-0.705, 0.705, 24)
    zs = np.linspace(0.528, 0.702, 6)
    grid = [[B(x, _s_muka(x) + 0.055, z) for x in xs] for z in zs]
    add_grid_surface(bm_g, grid, outward_ref=Vector((0, 1, 0)))

    # Bingkai atas & bawah gril hitam (mengikuti lengkung hidung)
    for z_b, dz in ((0.692, 0.012), (0.538, 0.011)):
        for sx in (-1.0, 1.0):
            pts = [B(sx * x, _s_muka(x) + 0.008, z_b) for x in np.linspace(0.138, 0.692, 16)]
            add_tube(bm_g, pts, [(-0.014, -dz * 0.5), (0.014, -dz * 0.5), (0.014, dz * 0.5), (-0.014, dz * 0.5)], cap=True)

    # 8 bilah horizontal gril matte hitam di kedua sisi (x=0.145..0.685)
    for z_slat in np.linspace(0.550, 0.678, 8):
        for sx in (-1.0, 1.0):
            pts = [B(sx * x, _s_muka(x) + 0.016, z_slat) for x in np.linspace(0.142, 0.688, 16)]
            add_tube(bm_g, pts, [(-0.016, -0.0032), (0.012, -0.0032), (0.012, 0.0032), (-0.016, 0.0032)], cap=True)

    # Dinding samping penutup sudut luar gril (tertanam rapih di balik sudut spatbor!)
    for sx in (-1.0, 1.0):
        add_box(bm_g, B(sx * 0.684, -0.566, 0.612), (0.018, 0.044, 0.156))

    # 9 bilah vertikal hitam satin di dalam masing-masing ginjal kidney grille (tampak jelas di D1!)
    for sx in (-1.0, 1.0):
        for x_v in np.linspace(0.022, 0.120, 9):
            a = B(sx * x_v, -0.731, 0.688)
            b = B(sx * x_v, -0.713, 0.542)
            add_tube(bm_g, [a, b], [(-0.0024, -0.010), (0.0024, -0.010), (0.0024, 0.010), (-0.0024, 0.010)], mat_idx=1, up_hint=Vector((1, 0, 0)))
    # Pelat pemisah tengah kidney
    add_box(bm_g, B(0.0, -0.715, 0.616), (0.022, 0.045, 0.165))
    new_obj('Gril_Depan', bm_g, ['Hitam', 'Hitam_Satin'], sharp_angle=45.0)

    # 2. Bingkai Twin Kidney Grille KROM legendaris E30!
    bm_k = bmesh.new()
    prof_k = ellipse_2d(0.0085, 0.0105, 14)
    for sx in (-1.0, 1.0):
        # Kontur ginjal (lebar atas 0.132, bawah 0.120, tinggi 0.162, miring shark-nose -0.737 atas -> -0.715 bawah)
        c2d = bulat([
            (0.012, 0.694), (0.134, 0.692),
            (0.124, 0.538), (0.012, 0.538),
        ], [0.016, 0.022, 0.022, 0.016], n=5)
        pts3 = []
        for x_loc, z_loc in c2d:
            t_z = (z_loc - 0.538) / (0.694 - 0.538)
            s_loc = -0.714 - 0.024 * t_z + 0.008 * (x_loc / 0.134) ** 2
            pts3.append(B(sx * x_loc, s_loc, z_loc))
        add_tube(bm_k, pts3, prof_k, closed=True)
    new_obj('Kidney_Grille_Krom', bm_k, 'Krom', sharp_angle=60.0)

def _lampu_depan():
    """4 lampu bulat E30 kembar: outer ellipsoid 'smiley' + inner high-beam dengan reflektor krom & lensa kaca bening."""
    bm_rumah = bmesh.new()
    bm_ref   = bmesh.new()
    bm_lensa = bmesh.new()
    bm_boh   = bmesh.new()

    r_l = 0.068  # 136 mm diameter E30 round headlights
    specs = [
        # (x_abs, s, z, is_outer)
        (float(UKUR['hlIC'][0]), float(UKUR['hlIC'][1]), float(UKUR['hlIC'][2]), False),
        (float(UKUR['hlOC'][0]), float(UKUR['hlOC'][1]), float(UKUR['hlOC'][2]), True),
    ]
    for sx in (-1.0, 1.0):
        for xa, s0, z0, is_outer in specs:
            c_w = B(sx * xa, s0, z0)
            # Arah normal lampu sedikit menyamping mengikuti lengkung muka E30
            yaw = sx * (0.14 if is_outer else 0.09)
            arah = Vector((math.sin(yaw), math.cos(yaw), 0.0)).normalized()

            # Bezel cincin hitam luar (menonjol sedikit dari bilah gril)
            putar(bm_rumah, c_w - arah * 0.035, arah, [
                (0.000, r_l + 0.011), (0.040, r_l + 0.011), (0.046, r_l + 0.005),
                (0.046, r_l - 0.002), (0.032, r_l - 0.004), (0.000, r_l - 0.004),
            ], seg=36, tutup=False)
            # Penutup belakang gelap
            add_cyl(bm_rumah, c_w - arah * 0.042, c_w - arah * 0.032, r_l + 0.005, seg=28)

            # Cincin krom dalam + mangkuk reflektor parabolik krom mengkilap (khas Hella E30 di D1 & front_splitter!)
            putar(bm_ref, c_w - arah * 0.032, arah, [
                (0.000, 0.012), (0.008, 0.034), (0.020, 0.054),
                (0.036, r_l - 0.003), (0.044, r_l - 0.0005), (0.044, r_l - 0.0055),
            ], seg=36, tutup=False)

            u, v, n = dasar(arah)
            if v.z < 0: u, v = -u, -v
            if is_outer:
                # Optik ellipsoid Hella 'smiley': cincin krom luar + proyektor kaca tengah + bulan sabit hitam bawah!
                add_cyl(bm_ref,   c_w - arah * 0.014, c_w + arah * 0.001, 0.031, seg=24)
                add_cyl(bm_rumah, c_w - arah * 0.004, c_w + arah * 0.003, 0.028, seg=24)
                # Kubah lensa proyektor kaca jernih di tengah
                putar(bm_boh, c_w + arah * 0.001, arah, [
                    (0.000, 0.023), (0.005, 0.021), (0.009, 0.014), (0.011, 0.002),
                ], seg=24, tutup=False)
                # Bulan sabit gelap 'smiley' di bagian bawah antara proyektor & reflektor bawah (persis front_splitter.jpg!)
                arc_s = [c_w + arah * 0.003 + (u * math.cos(a) + v * math.sin(a)) * 0.046
                         for a in np.linspace(math.radians(-152), math.radians(-28), 16)]
                add_tube(bm_rumah, arc_s, ellipse_2d(0.0055, 0.0045, 8))
            else:
                # High-beam reflektor penuh + tutup bohlam krom kecil di tengah
                add_cyl(bm_ref, c_w - arah * 0.024, c_w - arah * 0.002, 0.013, seg=20, r2=0.009)
                add_cyl(bm_boh, c_w - arah * 0.002, c_w + arah * 0.003, 0.009, seg=18, r2=0.005)

            # Lensa kaca depan cembung halus + 5 garis alur optik vertikal lembut (fluted glass E30)
            putar(bm_lensa, c_w + arah * 0.006, arah, [
                (0.000, r_l - 0.002), (0.006, r_l - 0.005), (0.012, r_l * 0.72),
                (0.016, r_l * 0.36), (0.018, 0.002),
            ], seg=36, tutup=False)
            for du in (-0.036, -0.018, 0.018, 0.036):
                h_rib = math.sqrt(max(0.0001, (r_l - 0.008) ** 2 - du * du))
                add_tube(bm_lensa, [c_w + arah * 0.010 + u * du - v * h_rib * 0.85,
                                    c_w + arah * 0.012 + u * du,
                                    c_w + arah * 0.010 + u * du + v * h_rib * 0.85],
                         ellipse_2d(0.0009, 0.0009, 6))

    new_obj('Rumah_Lampu_Depan', bm_rumah, 'Hitam_Satin', sharp_angle=45.0)
    new_obj('Reflektor_Depan',   bm_ref,   'Reflektor',   sharp_angle=50.0)
    new_obj('Bohlam_Depan',      bm_boh,   'Bohlam',      sharp_angle=50.0)
    new_obj('Lensa_Lampu_Depan', bm_lensa, 'Lensa_Bening', sharp_angle=55.0)

def _badge_dan_emblem_depan():
    # 1. Emblem BMW bulat di hidung kap (EM_F = (0, -0.657, 0.757)), huruf BMW tegak dibaca dari depan!
    bm_bezel = bmesh.new()
    bm_logo  = bmesh.new()
    c_em = B(0.0, -0.657, 0.761)
    n_em = Vector((0.0, 0.24, 0.97)).normalized()
    putar(bm_bezel, c_em - n_em * 0.002, n_em, [(0.0, 0.042), (0.0035, 0.042), (0.005, 0.039)], seg=32)
    # Buat cakram UV dengan u = (-1, 0, 0) [kiri->kanan saat melihat dari depan] dan v = (-Y/+Z) [bawah->atas]!
    uv = bm_logo.loops.layers.uv.verify()
    u_ax = Vector((-1.0, 0.0, 0.0))
    v_ax = n_em.cross(u_ax).normalized()
    if v_ax.y > 0:
        v_ax = -v_ax
    seg = 32
    c_top = c_em + n_em * 0.0046
    vs = [bm_logo.verts.new(c_top + (u_ax * math.cos(k * math.tau / seg) + v_ax * math.sin(k * math.tau / seg)) * 0.039) for k in range(seg)]
    f = bm_logo.faces.new(vs)
    for k, lp in enumerate(f.loops):
        ang = k * math.tau / seg
        lp[uv].uv = (0.5 + 0.5 * math.cos(ang), 0.5 + 0.5 * math.sin(ang))
    bmesh.ops.recalc_face_normals(bm_logo, faces=bm_logo.faces)
    if bm_logo.faces[0].normal.dot(n_em) < 0:
        bmesh.ops.reverse_faces(bm_logo, faces=bm_logo.faces)
    new_obj('Bezel_Emblem_Depan', bm_bezel, 'Krom', sharp_angle=50.0)
    new_obj('Emblem_BMW_Depan',   bm_logo,  'Emblem_BMW', sharp_angle=60.0)

    # 2. Badge ///M3 di gril KIRI (driver side = x < 0, persis front_hl_L.jpg — pakai tekstur crisp UV pada pelat 3D!)
    bm_m = bmesh.new()
    s_b = _s_muka(0.26) - 0.006
    add_box(bm_m, B(-0.260, s_b + 0.007, 0.608), (0.118, 0.014, 0.032), rot_deg=(0, 0, -8), mat_idx=0)
    # Wajah depan ber-UV tekstur badge_m3.png (menghadap +Y: kiri=+X=-0.203, kanan=-X=-0.317)
    ang_r = math.radians(-8.0)
    ca, sa = math.cos(ang_r), math.sin(ang_r)
    def _pt_m(dx, dz):
        # dx positif = ke kanan saat melihat dari depan (arah -X)
        return B(-0.260 - dx * ca, s_b - 0.002 + dx * sa, 0.608 + dz)
    _quad_uv(bm_m, _pt_m(-0.056, -0.014), _pt_m(0.056, -0.014), _pt_m(0.056, 0.014), _pt_m(-0.056, 0.014), mat_idx=1)
    new_obj('Badge_M3_Depan', bm_m, ['Hitam', 'Badge_M3'], sharp_angle=45.0)

def _bumper_detail_dan_splitter():
    # 1. Strip karet hitam horizontal mengelilingi sudut bumper membulat + gasket karet atas bumper!
    bm_rub = bmesh.new()
    prof_r = [(-0.007, -0.010), (0.007, -0.010), (0.007, 0.010), (-0.007, 0.010)]
    for sx in (-1.0, 1.0):
        pts_m = [B(sx * x, _s_bumper(x) - 0.005, 0.445) for x in np.linspace(0.24, 0.495, 10)]
        add_tube(bm_rub, pts_m, prof_r, cap=True)
        # Mengikuti persis busur sudut membulat _bmDS_c + _bmDS_s hingga lengkung roda depan!
        pts_s = [B(sx * p[0] * 1.005, p[1] - 0.004, p[2]) for p in _bmDS_c] + \
                [B(sx * p[0] * 1.005, p[1], p[2]) for p in _bmDS_s[1:]]
        add_tube(bm_rub, pts_s, prof_r, cap=True)
        pts_top = [B(sx * p[0], p[1] + 0.002, p[2] + 0.002) for p in np.vstack([_bmDA_c, _bmDA_s[1:]])]
        add_tube(bm_rub, pts_top, [(-0.003, -0.003), (0.003, -0.003), (0.003, 0.003), (-0.003, 0.003)], cap=True)
    new_obj('RubStrip_Bumper_Depan', bm_rub, 'Hitam', sharp_angle=45.0)

    # 2. Lampu sein oranye tertanam di bumper depan (tsI -> tsO: x=±0.51..±0.66, z=0.425)
    bm_ts_r = bmesh.new()
    bm_ts_l = bmesh.new()
    for sx in (-1.0, 1.0):
        p_in  = B(sx * 0.505, _s_bumper(0.505) - 0.006, 0.426)
        p_out = B(sx * 0.658, _s_bumper(0.658) - 0.006, 0.424)
        mid   = (p_in + p_out) * 0.5
        tang  = (p_out - p_in)
        L_ts  = tang.length
        yaw   = math.degrees(math.atan2(tang.y, tang.x))
        add_box(bm_ts_r, mid - Vector((0, 0.006, 0)), (L_ts + 0.010, 0.018, 0.056), rot_deg=(0, 0, yaw), mat_idx=0)
        add_box(bm_ts_l, mid + Vector((0, 0.004, 0)), (L_ts, 0.012, 0.048), rot_deg=(0, 0, yaw), bev=0.002)
    new_obj('Rumah_Sein_Depan', bm_ts_r, 'Hitam', sharp_angle=45.0)
    new_obj('Lensa_Sein_Depan', bm_ts_l, 'Lensa_Sein', sharp_angle=45.0)

    # 3. ISI TEROWONGAN NYATA DI BALIK 5 LUBANG BUMPER DEPAN (3 slot intake pendingin oli + 2 terowongan brake duct Sport Evo!)
    bm_duct = bmesh.new()
    # A. Kotak & inti radiator / oil cooler gelap 40 mm DI BALIK 3 slot intake tengah (x=-0.24..+0.24, z=0.24..0.31)
    add_box(bm_duct, B(0.0, -0.735, 0.274), (0.48, 0.06, 0.085), mat_idx=0)
    # 5 sirip pendingin horizontal lembut di dalam rongga oil cooler (terlihat lewat 3 bukaan!)
    for z_f in np.linspace(0.256, 0.292, 5):
        add_box(bm_duct, B(0.0, -0.752, z_f), (0.44, 0.025, 0.003), mat_idx=1)

    # B. Terowongan pendingin rem Sport Evolution (brake-cooling ducts) nyata di balik bukaan kiri/kanan (persis D1 & front_splitter!)
    for sx in (-1.0, 1.0):
        # Ambil 4 sudut bukaan tepat pada permukaan BMD_F2 lalu tarik 95 mm ke dalam menuju roda!
        c_front = [sf(BMD_F2, x_, -0.72, z_) for x_, z_ in ((0.496, 0.304), (0.638, 0.305), (0.638, 0.372), (0.496, 0.370))]
        c_back  = [p + np.array([0.0, 0.095, -0.004]) for p in c_front]
        # 4 dinding terowongan: dalam gelap pekat di ujung + dinding bibir merah-gelap di bagian depan
        for i in range(4):
            j = (i + 1) % 4
            p0 = B(sx * c_front[i][0], c_front[i][1] + 0.006, c_front[i][2])
            p1 = B(sx * c_front[j][0], c_front[j][1] + 0.006, c_front[j][2])
            p2 = B(sx * c_back[j][0],  c_back[j][1],          c_back[j][2])
            p3 = B(sx * c_back[i][0],  c_back[i][1],          c_back[i][2])
            g_w = [[p0, p1], [p3, p2]]
            add_grid_surface(bm_duct, g_w, mat_idx=0)
        # Tutup lubang pipa gelap di ujung belakang terowongan rem
        vs_b = [bm_duct.verts.new(B(sx * p[0], p[1], p[2])) for p in c_back]
        try:
            bm_duct.faces.new(vs_b if sx > 0 else vs_b[::-1]).material_index = 0
        except ValueError:
            pass
        # Garis sambungan halus (hairline panel seam) tutup tow-hook & fog-light delete (Cat_Dalam tipis, persis front_splitter.jpg!)
        for x0, x1, z0, z1 in ((0.295, 0.445, 0.312, 0.368), (0.372, 0.422, 0.388, 0.426)):
            ring = [sf(BMD_F2, x_, -0.76, z_) for x_, z_ in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
            pts_seam = [B(sx * p[0], p[1] - 0.0006, p[2]) for p in ring]
            add_tube(bm_duct, pts_seam, [(-0.0008, -0.0008), (0.0008, -0.0008), (0.0008, 0.0008), (-0.0008, 0.0008)], closed=True, mat_idx=2)

    new_obj('Saluran_Rem_Depan', bm_duct, ['Gelap', 'Hitam', 'Cat_Dalam'], sharp_angle=45.0)

    # 4. SPLITTER DAGU HITAM ADJUSTABLE SPORT EVOLUTION (mengikuti sudut membulat bumper & panjang resmi 4.345 m!)
    bm_spl = bmesh.new()
    outer_r = np.vstack([_bmDB_f, _bmDB_c[1:], _bmDB_s[1:]]).copy()
    outer_r[:, 1] -= 0.042
    outer_r[:, 0] *= 1.015
    outer_r[:, 2] -= 0.030
    outer_r[0, 0] = 0.0
    outer_l = outer_r[:0:-1] * np.array([-1.0, 1.0, 1.0])
    outer   = np.vstack([outer_l, outer_r])

    inner = outer.copy()
    inner[:, 1] += 0.165
    inner[:, 0] *= 0.90

    # Buat ketebalan 22 mm dengan bevel depan aerodinamis (4 lapisan grid tertutup atas-depan-bawah)
    g_top = [[B_pt(p + [0, 0, 0.014]) for p in outer], [B_pt(p + [0, 0, 0.022]) for p in inner]]
    g_bot = [[B_pt(p + [0, 0, -0.008]) for p in outer], [B_pt(p + [0, 0, -0.004]) for p in inner]]
    g_frt = [[B_pt(p + [0, 0, 0.014]) for p in outer],
             [B_pt(p + [0, -0.006, 0.004]) for p in outer],
             [B_pt(p + [0, 0, -0.008]) for p in outer]]
    add_grid_surface(bm_spl, g_top, outward_ref=Vector((0, 0, 1)))
    add_grid_surface(bm_spl, g_bot, outward_ref=Vector((0, 0, -1)))
    add_grid_surface(bm_spl, g_frt, outward_ref=Vector((0, 1, 0)))
    # Tutup ujung belakang kiri/kanan splitter
    for k in (0, len(outer) - 1):
        p0, p1 = outer[k], inner[k]
        vs = [bm_spl.verts.new(B_pt(q)) for q in (p0 + [0, 0, 0.014], p1 + [0, 0, 0.022], p1 + [0, 0, -0.004], p0 + [0, 0, -0.008])]
        try:
            bm_spl.faces.new(vs if k == 0 else vs[::-1])
        except ValueError:
            pass
    new_obj('Splitter_Depan', bm_spl, 'Hitam_Satin', sharp_angle=42.0)

    # 5. Pelat nomor depan Euro Spanyol (M · 6269 · LW) tepat di tinggi foto D1 (z=0.432)!
    bm_pl = bmesh.new()
    add_box(bm_pl, B(0.0, -0.794, 0.432), (0.512, 0.014, 0.118), mat_idx=0)
    s_p = -0.802
    _quad_uv(bm_pl,
             B( 0.252, s_p, 0.377),
             B(-0.252, s_p, 0.377),
             B(-0.252, s_p, 0.487),
             B( 0.252, s_p, 0.487),
             mat_idx=1)
    new_obj('Plat_Nomor_Depan', bm_pl, ['Hitam', 'Plat_Depan'], sharp_angle=45.0)

def muka():
    _gril_dan_kidney()
    _lampu_depan()
    _badge_dan_emblem_depan()
    _bumper_detail_dan_splitter()

BAGIAN = dict(muka=muka)
