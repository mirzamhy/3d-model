"""Kokpit RHD (Setir Kanan) JDM Nissan Skyline GT-R (BNR34 V-Spec):
- Dasbor + MFD Telemetry Display ikonik di tengah atas dasbor (`mfd_r34.png`)
- Klaster instrumen 10.000 RPM (`cluster_r34.png`) + setir sport 3-palang di sisi KANAN (`x=+0.35 m`)
- Konsol tengah + tuas 6-speed Getrag + jok bucket GT-R depan & bangku belakang + plafon kabin gelap."""
import math
import bmesh, bpy, numpy as np
from mathutils import Vector
from . import common
from .common import B, HALF_WB
from .dasar import jadi
from .muka_buntut import _box_work

def _mat_layar(nama, tex_file, emit=2.4):
    m = common.make_mat(nama, col=(25, 30, 38), rough=0.18, metal=0.0)
    if not common.STATE["CLAY"]:
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        tex_p = common.TEX / tex_file
        if tex_p.exists():
            t = nt.nodes.new("ShaderNodeTexImage")
            im = bpy.data.images.load(str(tex_p), check_existing=True)
            try: im.pack()
            except Exception: pass
            t.image = im
            nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(t.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emit
    return nama

def _panel_uv(nama, p0, p1, p2, p3, mat):
    bm = bmesh.new()
    ul = bm.loops.layers.uv.new('UVMap')
    vs = [bm.verts.new(B(*p)) for p in (p0, p1, p2, p3)]
    f = bm.faces.new(vs)
    for loop, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop[ul].uv = uv
    jadi(nama, bm, mat, cermin=False, sudut=30.0)

def bangun():
    # 1. Cangkang dalam kabin gelap (lantai dalam, doortrim, dek belakang, plafon dalam)
    bm_sh = bmesh.new()
    _box_work(bm_sh, -0.66, 0.66, 0.72, 2.55, 0.22, 0.26)   # lantai kabin
    _box_work(bm_sh, -0.72, -0.64, 0.76, 2.35, 0.26, 0.85)  # doortrim kiri
    _box_work(bm_sh,  0.64,  0.72, 0.76, 2.35, 0.26, 0.85)  # doortrim kanan
    _box_work(bm_sh, -0.62,  0.62, 2.35, 2.86, 0.86, 0.94)  # parcel shelf belakang
    _box_work(bm_sh, -0.48,  0.48, 1.32, 2.26, 1.21, 1.24)  # plafon dalam
    jadi('Kabin_Cangkang', bm_sh, 'Kulit_Kabin', cermin=False, sudut=35.0)

    # 2. Dasbor RHD BNR34 + Konsol tengah + Pod MFD tengah atas!
    bm_db = bmesh.new()
    _box_work(bm_db, -0.65, 0.65, 0.66, 1.06, 0.64, 0.86, bevel=0.025)   # dek atas dasbor
    _box_work(bm_db,  0.14, 0.56, 0.86, 1.12, 0.80, 0.94, bevel=0.022)   # tudung klaster RHD (sisi KANAN!)
    _box_work(bm_db, -0.14, 0.14, 0.84, 1.08, 0.83, 0.96, bevel=0.018)   # pod MFD tengah atas khas R34!
    _box_work(bm_db, -0.14, 0.14, 0.98, 2.10, 0.26, 0.54, bevel=0.020)   # konsol tengah transmisi
    _box_work(bm_db, -0.13, 0.13, 0.96, 1.14, 0.52, 0.84, bevel=0.015)   # stack AC / audio tengah
    jadi('Dasbor_RHD', bm_db, 'Kulit_Kabin', cermin=False, sudut=38.0)

    # Layar MFD menyala & Klaster 10.000 RPM
    m_mfd = _mat_layar("Mat_MFD", "mfd_r34.png", emit=2.6)
    _panel_uv("MFD_Display", (-0.11, 1.082, 0.848), (0.11, 1.082, 0.848), (0.11, 1.055, 0.945), (-0.11, 1.055, 0.945), m_mfd)

    m_cls = _mat_layar("Mat_Cluster", "cluster_r34.png", emit=2.0)
    _panel_uv("Klaster_GTR", (0.17, 1.122, 0.818), (0.53, 1.122, 0.818), (0.53, 1.095, 0.915), (0.17, 1.095, 0.915), m_cls)

    # 3. Setir sport 3-palang RHD (sisi KANAN x = +0.35 m, s = 1.24 m, z = 0.82 m!)
    bm_st = bmesh.new()
    cx, cs, cz = 0.350, 1.245, 0.815
    r_sw, r_tube = 0.170, 0.017
    tilt = math.radians(22.0)
    ct, st = math.cos(tilt), math.sin(tilt)
    n_u, n_v = 28, 10
    rings = []
    for i in range(n_u):
        a = i * math.tau / n_u
        ca, sa = math.cos(a), math.sin(a)
        ring = []
        for j in range(n_v):
            b = j * math.tau / n_v
            cb, sb = math.cos(b), math.sin(b)
            rad = r_sw + cb * r_tube
            lx = ca * rad
            lz_p = sa * rad
            ly_p = sb * r_tube
            # Miringkan ke atas 22 deg
            ds = ly_p * ct - lz_p * st
            dz = ly_p * st + lz_p * ct
            ring.append(bm_st.verts.new(B(cx + lx, cs + ds, cz + dz)))
        rings.append(ring)
    for i in range(n_u):
        r0, r1 = rings[i], rings[(i + 1) % n_u]
        for j in range(n_v):
            jn = (j + 1) % n_v
            bm_st.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    # Hub tengah setir + 3 palang + batang kolom
    _box_work(bm_st, cx - 0.055, cx + 0.055, cs - 0.035, cs + 0.025, cz - 0.048, cz + 0.048, bevel=0.015)
    _box_work(bm_st, cx - 0.165, cx + 0.165, cs - 0.015, cs + 0.015, cz - 0.018, cz + 0.018, bevel=0.005)
    _box_work(bm_st, cx - 0.022, cx + 0.022, cs - 0.015, cs + 0.050, cz - 0.165, cz - 0.010, bevel=0.005)
    _box_work(bm_st, cx - 0.032, cx + 0.032, 1.04, cs - 0.02, cz - 0.025, cz + 0.035, bevel=0.008)
    # Tuas transmisi 6-speed Getrag
    _box_work(bm_st, -0.012, 0.012, 1.24, 1.265, 0.54, 0.67, bevel=0.006)
    _box_work(bm_st, -0.024, 0.024, 1.23, 1.275, 0.66, 0.72, bevel=0.012)
    bmesh.ops.recalc_face_normals(bm_st, faces=bm_st.faces)
    jadi('Setir_dan_Tuas_RHD', bm_st, 'Kulit_Kabin', cermin=False, sudut=42.0)

    # 4. Dua Jok Sport Bucket GT-R Depan mulus (loft kontur ergonomis, tanpa kotak bertangga!) + Bangku Belakang
    bm_jok = bmesh.new()
    for sx in (-0.355, 0.355):
        _box_work(bm_jok, sx - 0.23, sx + 0.23, 1.32, 1.76, 0.28, 0.42, bevel=0.038)
        _box_work(bm_jok, sx - 0.25, sx - 0.17, 1.35, 1.74, 0.38, 0.47, bevel=0.025)
        _box_work(bm_jok, sx + 0.17, sx + 0.25, 1.35, 1.74, 0.38, 0.47, bevel=0.025)
        # Sandaran punggung + headrest lofted halus (10 irisan melingkar mulus)
        zs_b = [0.40, 0.50, 0.62, 0.74, 0.85, 0.93, 0.99, 1.05, 1.10]
        ss_b = [1.72, 1.75, 1.79, 1.83, 1.87, 1.90, 1.92, 1.93, 1.93]
        wx_b = [0.24, 0.25, 0.24, 0.23, 0.21, 0.14, 0.13, 0.12, 0.09]
        ds_b = [0.070, 0.072, 0.068, 0.064, 0.060, 0.052, 0.056, 0.052, 0.036]
        n_s = 16
        s_rings = []
        for zv, sv, wx, ds in zip(zs_b, ss_b, wx_b, ds_b):
            ring = []
            for j in range(n_s):
                a = j * math.tau / n_s
                ca, sa = math.cos(a), math.sin(a)
                # Cekung depan sedikit seperti bucket seat asli
                conc = -0.022 * (1.0 - ca*ca) if sa < 0 else 0.0
                ring.append(bm_jok.verts.new(B(sx + ca * wx, sv + sa * ds + conc, zv)))
            s_rings.append(ring)
        for i in range(len(s_rings) - 1):
            r0, r1 = s_rings[i], s_rings[i + 1]
            for j in range(n_s):
                jn = (j + 1) % n_s
                bm_jok.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
        bm_jok.faces.new(s_rings[0][::-1]); bm_jok.faces.new(s_rings[-1])
    # Bangku belakang (s=2.04..2.52)
    _box_work(bm_jok, -0.58, 0.58, 2.04, 2.40, 0.28, 0.44, bevel=0.038)
    _box_work(bm_jok, -0.58, 0.58, 2.34, 2.52, 0.42, 0.88, bevel=0.038)
    bmesh.ops.recalc_face_normals(bm_jok, faces=bm_jok.faces)
    jadi('Jok_Bucket_GTR', bm_jok, 'Alcantara_Abu', cermin=False, sudut=45.0)

    # Spion tengah dalam kabin (terlihat jelas di kaca depan D1!)
    bm_m = bmesh.new()
    _box_work(bm_m, -0.095, 0.095, 1.16, 1.20, 1.14, 1.20, bevel=0.010)
    jadi('Spion_Tengah', bm_m, 'Hitam', cermin=False, sudut=35.0)
