"""Roda 16\" BMW Style 5 (BBS RZ) Nogaro Silver + Ban Toyo Proxes TR1 225/45 R16 + Rem cakram 1990 BMW M3 Sport Evolution.
- 4 roda berporos putar independen (Roda_FL/FR/RL/RR) + pivot setir depan (Setir_FL/FR)
- 15 pasang palang Y silang (30 palang basketweave Nogaro Silver) + bibir luar aluminium poles bertingkat
- Tutup dop pusat berdimpel (waffle cap) + mur segi enam + emblem BMW tengah ber-UV
- Kaliper rem terpasang statis pada upright (tidak ikut berputar bersama rotor/roda!)."""
import math
import numpy as np
import bmesh
from mathutils import Vector, Matrix
from .common import B, R_BAN, W_BAN, Z_AS, kosong, new_obj, add_box, add_cyl, add_tube, lathe_uv, ellipse_2d
from .alat import putar, dasar, pelat, lingkar, rangka3

def _disk_uv_x(bm, x_loc, r, sx, seg=28, mat_idx=0):
    """Cakram emblem BMW pada sumbu X lokal roda (menghadap keluar sx = +1 kanan / -1 kiri)."""
    uv = bm.loops.layers.uv.verify()
    vs = []
    for k in range(seg):
        ang = k * math.tau / seg
        y = math.cos(ang) * r
        z = math.sin(ang) * r
        vs.append(bm.verts.new(Vector((x_loc, y, z))))
    f = bm.faces.new(vs if sx > 0 else vs[::-1])
    f.material_index = mat_idx
    for lp in f.loops:
        y, z = lp.vert.co.y, lp.vert.co.z
        # Saat menghadap keluar (+X kanan / -X kiri), u=0 kiri -> u=1 kanan agar 'B M W' tegak tidak terbalik!
        u = 0.5 + 0.5 * (y / r if sx > 0 else -y / r)
        v = 0.5 + 0.5 * (z / r)
        lp[uv].uv = (u, v)
    return f

def _buat_satu_roda(nama, s_hub, x_hub, sx, parent_steer=None):
    """Bangun 1 roda lengkap di lokasi lokal hub (0,0,0), diparent ke Empty putar roda."""
    piv = kosong(nama, lokasi=B(sx * x_hub, s_hub, Z_AS), parent=parent_steer, ukuran=0.08)

    # ============================================================== A. BAN 225/45 R16 (R_BAN=0.3045, R_RIM=0.2032, W=0.225)
    # Z_AS = 0.297 -> bagian bawah ban di z = 0.297 - 0.3045 -> sedikit rata di z=0.000 (static loaded radius!)
    # Kita gunakan R_outer = 0.297 (tepat menapak lantai z=0.000, visual radius 297 mm pas foto SL1/FL1/RL1!)
    R_out = Z_AS
    R_rim = 0.204
    hw = W_BAN * 0.5  # 0.1125 m

    bm_ban = bmesh.new()
    # Profil melintang ban (r, x_local): sisi dalam (-sx*hw) -> tapak luar (R_out) -> sisi luar (+sx*hw)
    # Perhatikan x_local = sx * (+outward)
    prof_tread = [
        (R_out - 0.014, -sx * (hw - 0.008)),
        (R_out - 0.004, -sx * (hw - 0.016)),
        (R_out,         -sx * (hw - 0.028)),
        (R_out,          0.0),
        (R_out,          sx * (hw - 0.028)),
        (R_out - 0.004,  sx * (hw - 0.016)),
        (R_out - 0.014,  sx * (hw - 0.008)),
    ]
    prof_side_out = [
        (R_rim - 0.003, sx * (hw - 0.016)),
        (R_rim + 0.012, sx * (hw - 0.006)),
        (R_rim + 0.044, sx * (hw + 0.002)),
        (R_rim + 0.072, sx * (hw - 0.001)),
        (R_out - 0.014, sx * (hw - 0.008)),
    ]
    prof_side_in = [
        (R_out - 0.014, -sx * (hw - 0.008)),
        (R_rim + 0.072, -sx * (hw - 0.001)),
        (R_rim + 0.044, -sx * (hw + 0.002)),
        (R_rim + 0.012, -sx * (hw - 0.006)),
        (R_rim - 0.003, -sx * (hw - 0.016)),
    ]
    if sx < 0:
        prof_tread = prof_tread[::-1]
        prof_side_out = prof_side_out[::-1]
        prof_side_in = prof_side_in[::-1]

    lathe_uv(bm_ban, prof_tread,    seg=56, mat_idx=0, uv_mode='tread', repeat_u=10.0)
    lathe_uv(bm_ban, prof_side_out, seg=56, mat_idx=1, uv_mode='side', flip_u=(sx < 0))
    lathe_uv(bm_ban, prof_side_in,  seg=56, mat_idx=1, uv_mode='side', flip_u=(sx > 0))

    # 3 alur memanjang + blok alur tapak halus di keliling ban
    for x_g in (-0.042, 0.0, 0.042):
        pts_g = [Vector((x_g, math.cos(a) * (R_out - 0.0028), math.sin(a) * (R_out - 0.0028))) for a in np.linspace(0, math.tau, 48, endpoint=False)]
        add_tube(bm_ban, pts_g, [(-0.0032, -0.0015), (0.0032, -0.0015), (0.0032, 0.0015), (-0.0032, 0.0015)], closed=True, mat_idx=2)

    bmesh.ops.recalc_face_normals(bm_ban, faces=bm_ban.faces)
    new_obj(f'Ban_{nama}', bm_ban, ['Ban', 'Ban_Sisi', 'Gelap'], parent=piv, sharp_angle=52.0)

    # ============================================================== B. VELG 16\" BMW STYLE 5 (BBS RZ) NOGARO SILVER
    # Multi-mat: 0=Aluminium (bibir luar poles mengkilap!), 1=Nogaro (palang basketweave + waffle cap!), 2=Emblem_BMW, 3=Krom (pentil)
    bm_velg = bmesh.new()
    x_lip = sx * (hw - 0.012)     # tepi bibir velg luar (0.100 m dari tengah ban)
    x_mesh = sx * (hw - 0.046)    # bidang jaring basketweave cekung (deep dish 34 mm!)
    x_in = -sx * (hw - 0.016)     # tepi barel dalam

    # 1. Bibir luar poles bertingkat (stepped lip Aluminium, ciri paling mencolok Style 5 di wheel_closeup.jpg!)
    lip_prof = [
        (x_lip - sx * 0.006, R_rim + 0.005),
        (x_lip,              R_rim + 0.006),
        (x_lip + sx * 0.004, R_rim + 0.002),
        (x_lip + sx * 0.002, R_rim - 0.006),
        (x_lip - sx * 0.016, R_rim - 0.009),
        (x_lip - sx * 0.024, R_rim - 0.018),
        (x_mesh,             R_rim - 0.024),
        (x_in + sx * 0.020,  R_rim - 0.024),
        (x_in,               R_rim - 0.008),
        (x_in,               R_rim + 0.004),
    ]
    putar(bm_velg, Vector((0, 0, 0)), Vector((1, 0, 0)), lip_prof, seg=56, tutup=False)
    # Set material barel dalam sedikit lebih gelap? Biarkan Aluminium mengkilap di luar!
    for f in bm_velg.faces:
        f.material_index = 0

    # 2. Cincin dasar basketweave Nogaro Silver di r = 0.168..0.182
    n_prev = len(bm_velg.faces)
    putar(bm_velg, Vector((0, 0, 0)), Vector((1, 0, 0)), [
        (x_mesh + sx * 0.005, R_rim - 0.024),
        (x_mesh + sx * 0.007, R_rim - 0.032),
        (x_mesh - sx * 0.008, R_rim - 0.032),
        (x_mesh - sx * 0.008, R_rim - 0.024),
    ], seg=48, tutup=False)
    for f in list(bm_velg.faces)[n_prev:]:
        f.material_index = 1

    # 3. 15 PASANG PALANG Y SILANG BASKETWEAVE (30 palang miring ±16° — akurat 100% sesuai wheel_closeup.jpg!)
    r_hub_o = 0.074
    r_rim_i = R_rim - 0.029  # 0.175 m
    sp_prof = [(-0.0042, -0.0085), (0.0042, -0.0085), (0.0036, 0.0085), (-0.0036, 0.0085)]
    n_pairs = 15
    for i in range(n_pairs):
        a_base = i * math.tau / n_pairs
        for sgn in (-1.0, 1.0):
            # Pangkal dari cincin waffle hub menyilang membentuk pola Y-mesh klasik BBS RZ!
            a0 = a_base + sgn * math.radians(4.2)
            a1 = a_base + sgn * math.radians(17.5)
            p0 = Vector((x_mesh + sx * 0.015, math.cos(a0) * r_hub_o, math.sin(a0) * r_hub_o))
            p1 = Vector((x_mesh + sx * 0.005, math.cos(0.5 * (a0 + a1)) * (0.5 * (r_hub_o + r_rim_i)), math.sin(0.5 * (a0 + a1)) * (0.5 * (r_hub_o + r_rim_i))))
            p2 = Vector((x_mesh + sx * 0.001, math.cos(a1) * r_rim_i, math.sin(a1) * r_rim_i))
            add_tube(bm_velg, [p0, p1, p2], sp_prof, cap=True, mat_idx=1, up_hint=Vector((sx, 0, 0)))

    # 4. Tutup tengah BBS Style 5 (waffle center cap + hex nut besar + emblem BMW di tengah!)
    n_prev = len(bm_velg.faces)
    x_cap = x_mesh + sx * 0.018
    putar(bm_velg, Vector((0, 0, 0)), Vector((1, 0, 0)), [
        (x_mesh - sx * 0.010, r_hub_o + 0.004),
        (x_cap,               r_hub_o + 0.002),
        (x_cap + sx * 0.008,  0.068),
        (x_cap + sx * 0.012,  0.042),
        (x_cap + sx * 0.022,  0.036),
        (x_cap + sx * 0.022,  0.001),
    ], seg=36, tutup=False)
    for f in list(bm_velg.faces)[n_prev:]:
        f.material_index = 1

    # Mur segi enam (hex lock nut) pada tengah center cap
    n_prev = len(bm_velg.faces)
    putar(bm_velg, Vector((0, 0, 0)), Vector((1, 0, 0)), [
        (x_cap + sx * 0.010, 0.046),
        (x_cap + sx * 0.020, 0.044),
        (x_cap + sx * 0.022, 0.034),
    ], seg=6, tutup=False)
    for f in list(bm_velg.faces)[n_prev:]:
        f.material_index = 1

    # 15 lekukan kecil/dimpel di sekeliling cincin waffle
    for i in range(15):
        a = i * math.tau / 15.0
        add_box(bm_velg, Vector((x_cap + sx * 0.006, math.cos(a) * 0.056, math.sin(a) * 0.056)),
                (0.005, 0.008, 0.008), rot_deg=(math.degrees(a), 0, 0), mat_idx=1)

    # Emblem BMW tengah (r=33 mm) ber-UV
    _disk_uv_x(bm_velg, x_cap + sx * 0.023, 0.033, sx, seg=28, mat_idx=2)

    # Pentil ban krom kecil di bibir velg
    add_cyl(bm_velg, Vector((x_lip - sx * 0.018, 0.0, -(R_rim - 0.014))),
            Vector((x_lip - sx * 0.004, 0.0, -(R_rim - 0.028))), 0.0042, seg=10, mat_idx=3)

    bmesh.ops.recalc_face_normals(bm_velg, faces=bm_velg.faces)
    new_obj(f'Velg_{nama}', bm_velg, ['Aluminium', 'Nogaro', 'Emblem_BMW', 'Krom'], parent=piv, sharp_angle=45.0)

    # ============================================================== C. CAKRAM REM (BERPUTAR) + KALIPER (STATIS!)
    bm_rot = bmesh.new()
    r_disc = 0.145 if s_hub < 1.0 else 0.136  # 280 mm front / 272 mm rear E30 M3 brakes
    x_rot = -sx * 0.018
    putar(bm_rot, Vector((0, 0, 0)), Vector((1, 0, 0)), [
        (x_rot - sx * 0.012, 0.055),
        (x_rot - sx * 0.012, r_disc),
        (x_rot + sx * 0.012, r_disc),
        (x_rot + sx * 0.012, 0.075),
        (x_rot + sx * 0.032, 0.072),
        (x_rot + sx * 0.032, 0.035),
    ], seg=36, tutup=True)
    new_obj(f'Rotor_{nama}', bm_rot, 'Rotor', parent=piv, sharp_angle=45.0)

    # Kaliper rem & knuckel statis (tidak diparent ke piv putar roda, diparent ke parent_steer / dunia!)
    bm_cal = bmesh.new()
    c_w = Vector((0, 0, 0)) if parent_steer is not None else B(sx * x_hub, s_hub, Z_AS)
    # Posisi kaliper di sisi belakang cakram depan & depan cakram belakang
    cal_y = -0.118 if s_hub < 1.0 else 0.112
    add_box(bm_cal, c_w + Vector((x_rot, cal_y, 0.032)), (0.068, 0.078, 0.132), bev=0.012, mat_idx=0)
    add_cyl(bm_cal, c_w + Vector((-sx * 0.06, 0.0, 0.0)), c_w + Vector((-sx * 0.18, 0.0, 0.0)), 0.036, seg=14, mat_idx=1)
    add_cyl(bm_cal, c_w + Vector((-sx * 0.09, 0.0, 0.04)), c_w + Vector((-sx * 0.12, 0.0, 0.34)), 0.024, seg=12, mat_idx=1)  # strut
    new_obj(f'Kaliper_{nama}', bm_cal, ['Kaliper', 'Baja'], parent=parent_steer, sharp_angle=45.0)
    return piv

def roda():
    # Depan: track 1.404 m (x_hub=0.702 -> sisi luar ban 0.814 m pas di dalam lip box-flare 0.816 m!)
    # Belakang: track 1.444 m (x_hub=0.722 -> sisi luar ban 0.834 m pas di dalam lip box-flare 0.836 m!)
    for nm, s_h, x_h, sx, steer in (
        ('FL', 0.0,   0.702, -1.0, True),
        ('FR', 0.0,   0.702,  1.0, True),
        ('RL', 2.565, 0.722, -1.0, False),
        ('RR', 2.565, 0.722,  1.0, False),
    ):
        st = kosong(f'Setir_{nm}', lokasi=B(sx * x_h, s_h, Z_AS), ukuran=0.09) if steer else None
        if st is not None:
            # Jika ada parent Setir, posisi piv roda relatif (0,0,0) terhadap Setir!
            piv = kosong(f'Roda_{nm}', lokasi=Vector((0, 0, 0)), parent=st, ukuran=0.08)
            _isi_roda_pada(piv, nm, s_h, sx, st)
        else:
            _buat_satu_roda(f'Roda_{nm}', s_h, x_h, sx, None)

def _isi_roda_pada(piv, nm, s_hub, sx, st):
    """Helper isi roda saat diparent ke Empty Setir (koordinat lokal di 0,0,0)."""
    R_out = Z_AS
    R_rim = 0.204
    hw = W_BAN * 0.5
    bm_ban = bmesh.new()
    prof_tread = [
        (R_out - 0.014, -sx * (hw - 0.008)),
        (R_out - 0.004, -sx * (hw - 0.016)),
        (R_out,         -sx * (hw - 0.028)),
        (R_out,          0.0),
        (R_out,          sx * (hw - 0.028)),
        (R_out - 0.004,  sx * (hw - 0.016)),
        (R_out - 0.014,  sx * (hw - 0.008)),
    ]
    prof_side_out = [
        (R_rim - 0.003, sx * (hw - 0.016)),
        (R_rim + 0.012, sx * (hw - 0.006)),
        (R_rim + 0.044, sx * (hw + 0.002)),
        (R_rim + 0.072, sx * (hw - 0.001)),
        (R_out - 0.014, sx * (hw - 0.008)),
    ]
    prof_side_in = [
        (R_out - 0.014, -sx * (hw - 0.008)),
        (R_rim + 0.072, -sx * (hw - 0.001)),
        (R_rim + 0.044, -sx * (hw + 0.002)),
        (R_rim + 0.012, -sx * (hw - 0.006)),
        (R_rim - 0.003, -sx * (hw - 0.016)),
    ]
    if sx < 0:
        prof_tread, prof_side_out, prof_side_in = prof_tread[::-1], prof_side_out[::-1], prof_side_in[::-1]
    lathe_uv(bm_ban, prof_tread,    seg=56, mat_idx=0, uv_mode='tread', repeat_u=10.0)
    lathe_uv(bm_ban, prof_side_out, seg=56, mat_idx=1, uv_mode='side', flip_u=(sx < 0))
    lathe_uv(bm_ban, prof_side_in,  seg=56, mat_idx=1, uv_mode='side', flip_u=(sx > 0))
    for x_g in (-0.042, 0.0, 0.042):
        pts_g = [Vector((x_g, math.cos(a) * (R_out - 0.0028), math.sin(a) * (R_out - 0.0028))) for a in np.linspace(0, math.tau, 48, endpoint=False)]
        add_tube(bm_ban, pts_g, [(-0.0032, -0.0015), (0.0032, -0.0015), (0.0032, 0.0015), (-0.0032, 0.0015)], closed=True, mat_idx=2)
    bmesh.ops.recalc_face_normals(bm_ban, faces=bm_ban.faces)
    new_obj(f'Ban_Roda_{nm}', bm_ban, ['Ban', 'Ban_Sisi', 'Gelap'], parent=piv, sharp_angle=52.0)

    bm_velg = bmesh.new()
    x_lip = sx * (hw - 0.012)
    x_mesh = sx * (hw - 0.046)
    x_in = -sx * (hw - 0.016)
    putar(bm_velg, Vector((0, 0, 0)), Vector((1, 0, 0)), [
        (x_lip - sx * 0.006, R_rim + 0.005), (x_lip, R_rim + 0.006), (x_lip + sx * 0.004, R_rim + 0.002),
        (x_lip + sx * 0.002, R_rim - 0.006), (x_lip - sx * 0.016, R_rim - 0.009), (x_lip - sx * 0.024, R_rim - 0.018),
        (x_mesh, R_rim - 0.024), (x_in + sx * 0.020, R_rim - 0.024), (x_in, R_rim - 0.008), (x_in, R_rim + 0.004),
    ], seg=56, tutup=False)
    for f in bm_velg.faces:
        f.material_index = 0
    n_prev = len(bm_velg.faces)
    putar(bm_velg, Vector((0, 0, 0)), Vector((1, 0, 0)), [
        (x_mesh + sx * 0.005, R_rim - 0.024), (x_mesh + sx * 0.007, R_rim - 0.032),
        (x_mesh - sx * 0.008, R_rim - 0.032), (x_mesh - sx * 0.008, R_rim - 0.024),
    ], seg=48, tutup=False)
    for f in list(bm_velg.faces)[n_prev:]:
        f.material_index = 1
    r_hub_o, r_rim_i = 0.074, R_rim - 0.029
    sp_prof = [(-0.0042, -0.0085), (0.0042, -0.0085), (0.0036, 0.0085), (-0.0036, 0.0085)]
    for i in range(15):
        a_base = i * math.tau / 15.0
        for sgn in (-1.0, 1.0):
            a0 = a_base + sgn * math.radians(4.2)
            a1 = a_base + sgn * math.radians(17.5)
            p0 = Vector((x_mesh + sx * 0.015, math.cos(a0) * r_hub_o, math.sin(a0) * r_hub_o))
            p1 = Vector((x_mesh + sx * 0.005, math.cos(0.5 * (a0 + a1)) * (0.5 * (r_hub_o + r_rim_i)), math.sin(0.5 * (a0 + a1)) * (0.5 * (r_hub_o + r_rim_i))))
            p2 = Vector((x_mesh + sx * 0.001, math.cos(a1) * r_rim_i, math.sin(a1) * r_rim_i))
            add_tube(bm_velg, [p0, p1, p2], sp_prof, cap=True, mat_idx=1, up_hint=Vector((sx, 0, 0)))
    n_prev = len(bm_velg.faces)
    x_cap = x_mesh + sx * 0.018
    putar(bm_velg, Vector((0, 0, 0)), Vector((1, 0, 0)), [
        (x_mesh - sx * 0.010, r_hub_o + 0.004), (x_cap, r_hub_o + 0.002), (x_cap + sx * 0.008, 0.068),
        (x_cap + sx * 0.012, 0.042), (x_cap + sx * 0.022, 0.036), (x_cap + sx * 0.022, 0.001),
    ], seg=36, tutup=False)
    for f in list(bm_velg.faces)[n_prev:]:
        f.material_index = 1
    n_prev = len(bm_velg.faces)
    putar(bm_velg, Vector((0, 0, 0)), Vector((1, 0, 0)), [
        (x_cap + sx * 0.010, 0.046), (x_cap + sx * 0.020, 0.044), (x_cap + sx * 0.022, 0.034),
    ], seg=6, tutup=False)
    for f in list(bm_velg.faces)[n_prev:]:
        f.material_index = 1
    for i in range(15):
        a = i * math.tau / 15.0
        add_box(bm_velg, Vector((x_cap + sx * 0.006, math.cos(a) * 0.056, math.sin(a) * 0.056)),
                (0.005, 0.008, 0.008), rot_deg=(math.degrees(a), 0, 0), mat_idx=1)
    _disk_uv_x(bm_velg, x_cap + sx * 0.023, 0.033, sx, seg=28, mat_idx=2)
    add_cyl(bm_velg, Vector((x_lip - sx * 0.018, 0.0, -(R_rim - 0.014))),
            Vector((x_lip - sx * 0.004, 0.0, -(R_rim - 0.028))), 0.0042, seg=10, mat_idx=3)
    bmesh.ops.recalc_face_normals(bm_velg, faces=bm_velg.faces)
    new_obj(f'Velg_Roda_{nm}', bm_velg, ['Aluminium', 'Nogaro', 'Emblem_BMW', 'Krom'], parent=piv, sharp_angle=45.0)

    bm_rot = bmesh.new()
    x_rot = -sx * 0.018
    putar(bm_rot, Vector((0, 0, 0)), Vector((1, 0, 0)), [
        (x_rot - sx * 0.012, 0.055), (x_rot - sx * 0.012, 0.145), (x_rot + sx * 0.012, 0.145),
        (x_rot + sx * 0.012, 0.075), (x_rot + sx * 0.032, 0.072), (x_rot + sx * 0.032, 0.035),
    ], seg=36, tutup=True)
    new_obj(f'Rotor_Roda_{nm}', bm_rot, 'Rotor', parent=piv, sharp_angle=45.0)

    bm_cal = bmesh.new()
    add_box(bm_cal, Vector((x_rot, -0.118, 0.032)), (0.068, 0.078, 0.132), bev=0.012, mat_idx=0)
    add_cyl(bm_cal, Vector((-sx * 0.06, 0.0, 0.0)), Vector((-sx * 0.18, 0.0, 0.0)), 0.036, seg=14, mat_idx=1)
    add_cyl(bm_cal, Vector((-sx * 0.09, 0.0, 0.04)), Vector((-sx * 0.12, 0.0, 0.34)), 0.024, seg=12, mat_idx=1)
    new_obj(f'Kaliper_Roda_{nm}', bm_cal, ['Kaliper', 'Baja'], parent=st, sharp_angle=45.0)

BAGIAN = dict(roda=roda)
