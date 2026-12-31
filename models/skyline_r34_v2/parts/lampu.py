"""Optik multi-lapis Nissan Skyline GT-R (BNR34 V-Spec):
- Headlamp xenon proyektor ganda + mangkuk reflektor krom + lensa bening flush
- Lampu sein bumper depan oranye/smoked (`tsI..tsO`)
- 4 lampu belakang bulat ikonik BNR34 (luar besar Ø172 mm, dalam kecil Ø128 mm) + ring LED menyala
- Lampu mundur kiri putih, lampu kabut kanan merah (`revO`), dan lampu rem ke-3 bagasi (`brkC`)."""
import math
import bmesh, numpy as np
from mathutils import Vector
from . import bentuk as G
from .common import B, HALF_WB
from .dasar import jadi
from .bodi import _grid_mesh
from .muka_buntut import _box_work

def _lampu_depan():
    """Headlamp BNR34 multi-lapis tepat di pocket hlIT..hlOT, hlIB..hlOB."""
    # 1. Rumah lampu belakang gelap (housing dalam) + lensa bening luar flush (rapi di dalam fender x=0.402..0.742!)
    nu, nv = 14, 8
    pts_lens = np.zeros((nu, nv, 3))
    pts_back = np.zeros((nu, nv, 3))
    for i, u in enumerate(np.linspace(0.0, 1.0, nu)):
        xv = 0.402 + (0.742 - 0.402) * u
        z_top = 0.630 + 0.044 * (1.2 * u - 0.2 * u * u)
        z_bot = 0.545 + 0.012 * (u ** 1.3)
        for j, v in enumerate(np.linspace(0.0, 1.0, nv)):
            zv = z_top * (1.0 - v) + z_bot * v
            sv = float(G.s_muka_depan(xv, zv)) - 0.012
            pts_lens[i, j] = (xv, sv, zv)
            pts_back[i, j] = (xv * 0.985, sv + 0.075, zv)

    _grid_mesh('Lampu_Depan_Rumah', pts_back, 'Hitam', cermin=True, flip=False, rim_depth=0.0, rim_edges=(False, False, False, False))

    # 2. Dua mangkuk reflektor krom + proyektor xenon menyala
    bm_ref = bmesh.new()
    bm_led = bmesh.new()
    for cx, r_out, r_bulb in ((0.495, 0.036, 0.020), (0.615, 0.042, 0.025)):
        cz = 0.588 + (cx - 0.495) * 0.14
        cs = float(G.s_muka_depan(cx, cz)) + 0.032
        n_seg = 20
        r_f = [bm_ref.verts.new(B(cx + math.cos(k*math.tau/n_seg)*r_out, cs - 0.022, cz + math.sin(k*math.tau/n_seg)*r_out)) for k in range(n_seg)]
        r_b = [bm_ref.verts.new(B(cx + math.cos(k*math.tau/n_seg)*r_out*0.55, cs + 0.035, cz + math.sin(k*math.tau/n_seg)*r_out*0.55)) for k in range(n_seg)]
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            bm_ref.faces.new((r_f[k], r_f[kn], r_b[kn], r_b[k]))
        bm_ref.faces.new(r_b)
        res = bmesh.ops.create_uvsphere(bm_led, u_segments=14, v_segments=10, radius=r_bulb)
        for v in res['verts']:
            v.co += B(cx, cs - 0.005, cz)
    bmesh.ops.recalc_face_normals(bm_ref, faces=bm_ref.faces)
    jadi('Lampu_Depan_Reflektor', bm_ref, 'Krom', cermin=True, sudut=45.0)
    jadi('Lampu_Depan_Proyektor', bm_led, 'LED_Putih', cermin=True, sudut=45.0)

    # 3. Lensa bening kaca depan tanpa rim menonjol keluar
    _grid_mesh('Lampu_Depan_Lensa', pts_lens, 'Lensa_Bening', cermin=True, flip=False, rim_depth=0.0, rim_edges=(False, False, False, False))

    # 4. Lampu sein persegi bumper depan tepat di BA tsI (0.592, -0.816, 0.454) .. tsO (0.704, -0.780, 0.380)
    bm_ts = bmesh.new()
    pts_ts = np.zeros((6, 4, 3))
    for i, xv in enumerate(np.linspace(0.588, 0.692, 6)):
        for j, zv in enumerate(np.linspace(0.452, 0.394, 4)):
            sv = float(G.s_muka_depan(xv, zv)) - 0.006
            pts_ts[i, j] = (xv, sv, zv)
    _grid_mesh('Lampu_Sein_Bumper', pts_ts, 'Sein_Oranye', cermin=True, flip=False, rim_depth=0.014, rim_in=0.001)

def _lampu_belakang():
    """4 Lampu Belakang Bulat Ikonik Skyline GT-R BNR34 (Afterburner rings!)
    tepat di koordinat terukur BA: tlO = (0.638, 3.450, 0.810) Ø172mm & tlI = (0.449, 3.501, 0.796) Ø128mm."""
    bm_bezel = bmesh.new()
    bm_red = bmesh.new()
    bm_amb = bmesh.new()
    bm_glow = bmesh.new()

    specs = [
        (0.636, 0.808, 0.084, 0.068, 0.036, False),  # Lampu luar BESAR (merah penuh + cincin LED merah)
        (0.448, 0.795, 0.063, 0.050, 0.030, True),   # Lampu dalam KECIL (ring merah luar + inti sein kuning)
    ]
    n_seg = 32
    for cx, cz, r_bez, r_lens, r_ctr, is_inner in specs:
        cs = float(G.s_muka_belakang(cx, cz))
        # Sudut normal mengikuti kelengkungan sudut ekor mobil (dikit menoleh keluar untuk lampu luar)
        yaw = 0.16 if not is_inner else 0.05
        cy, sy = math.cos(yaw), math.sin(yaw)

        def pt_cyl(r, depth, k):
            a = k * math.tau / n_seg
            lx = math.cos(a) * r
            lz = math.sin(a) * r
            return B(cx + lx * cy + depth * sy, cs + depth * cy - lx * sy, cz + lz)

        # Bezel hitam tipis sekeliling lampu bulat
        r0 = [bm_bezel.verts.new(pt_cyl(r_bez, -0.012, k)) for k in range(n_seg)]
        r1 = [bm_bezel.verts.new(pt_cyl(r_bez,  0.010, k)) for k in range(n_seg)]
        r2 = [bm_bezel.verts.new(pt_cyl(r_lens, 0.010, k)) for k in range(n_seg)]
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            bm_bezel.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            bm_bezel.faces.new((r1[k], r1[kn], r2[kn], r2[k]))

        # Cincin lensa merah cembung
        rl_o = [bm_red.verts.new(pt_cyl(r_lens, 0.010, k)) for k in range(n_seg)]
        rl_m = [bm_red.verts.new(pt_cyl((r_lens + r_ctr)*0.5, 0.022, k)) for k in range(n_seg)]
        rl_i = [bm_red.verts.new(pt_cyl(r_ctr,  0.020, k)) for k in range(n_seg)]
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            bm_red.faces.new((rl_o[k], rl_o[kn], rl_m[kn], rl_m[k]))
            bm_red.faces.new((rl_m[k], rl_m[kn], rl_i[kn], rl_i[k]))

        # Cincin afterburner LED menyala di permukaan luar cincin merah agar tampak jelas ikonik!
        rg_o = [bm_glow.verts.new(pt_cyl(r_lens * 0.86, 0.023, k)) for k in range(n_seg)]
        rg_i = [bm_glow.verts.new(pt_cyl(r_lens * 0.68, 0.023, k)) for k in range(n_seg)]
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            bm_glow.faces.new((rg_o[k], rg_o[kn], rg_i[kn], rg_i[k]))

        # Inti tengah: kuning oranye (lampu dalam) atau merah (lampu luar)
        bm_tgt = bm_amb if is_inner else bm_red
        rc = [bm_tgt.verts.new(pt_cyl(r_ctr, 0.020, k)) for k in range(n_seg)]
        vc = bm_tgt.verts.new(pt_cyl(0.0, 0.024, 0))
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            bm_tgt.faces.new((rc[k], rc[kn], vc))

    for bm_, nm, mat in (
        (bm_bezel, 'Taillight_Bezel', 'Karet_Hitam'),
        (bm_red,   'Taillight_Merah', 'Lampu_Merah'),
        (bm_amb,   'Taillight_Sein',  'Lampu_Kuning'),
        (bm_glow,  'Taillight_LED',   'LED_Merah'),
    ):
        bmesh.ops.recalc_face_normals(bm_, faces=bm_.faces)
        jadi(nm, bm_, mat, cermin=True, sudut=45.0)

    # Lampu rem ke-3 di tutup bagasi (`brkC = 0.0, 3.491, 0.933`)
    bm_3 = bmesh.new()
    _box_work(bm_3, -0.095, 0.095, 3.485, 3.512, 0.916, 0.936, bevel=0.004)
    jadi('Lampu_Rem_Ketiga', bm_3, 'LED_Merah', cermin=False, sudut=35.0)

    # Lampu mundur KIRI (putih, x=-0.33..-0.20) & lampu kabut KANAN (merah, x=0.20..0.33) menonjol rapi di wajah bumper!
    s_rf = float(G.s_muka_belakang(0.27, 0.515))
    bm_bez_r = bmesh.new()
    _box_work(bm_bez_r, 0.195, 0.335, s_rf - 0.015, s_rf + 0.006, 0.486, 0.544, bevel=0.004)
    jadi('Bezel_Mundur_Kabut', bm_bez_r, 'Karet_Hitam', cermin=True, sudut=35.0)

    bm_rev = bmesh.new()
    _box_work(bm_rev, -0.328, -0.202, s_rf - 0.005, s_rf + 0.011, 0.492, 0.538, bevel=0.003)
    jadi('Lampu_Mundur_Kiri', bm_rev, 'Krom', cermin=False, sudut=35.0)

    bm_fog = bmesh.new()
    _box_work(bm_fog, 0.202, 0.328, s_rf - 0.005, s_rf + 0.011, 0.492, 0.538, bevel=0.003)
    jadi('Lampu_Kabut_Kanan', bm_fog, 'Lampu_Merah', cermin=False, sudut=35.0)

def bangun():
    _lampu_depan()
    _lampu_belakang()
