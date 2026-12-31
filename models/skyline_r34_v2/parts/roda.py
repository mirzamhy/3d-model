"""Roda Forged OEM 18" 6-spoke Nissan Skyline GT-R (BNR34 V-Spec), ban 245/40ZR18 (z_min=0.0000 m),
rotor rem berventilasi & kaliper Brembo Emas terpisah pivot (Steering_FL/FR, Wheel_*, Brake_*)."""
import math
import bmesh, bpy, numpy as np
from mathutils import Vector
from . import common
from .common import HALF_WB, WB, R_BAN, W_BAN, Z_AS
from .dasar import jadi

def _kosong(nama, lokasi, parent=None):
    o = bpy.data.objects.new(nama, None)
    o.empty_display_size = 0.12
    o.location = Vector(lokasi)
    if parent is not None:
        o.parent = parent
    common.STATE['ROOT_COL'].objects.link(o)
    return o

def _revolve_x(bm, prof_rx, seg=48):
    """Putar profil 2D [(r, x_lokal)] mengelilingi sumbu X lokal (as roda)."""
    rings = []
    for r, xl in prof_rx:
        ring = []
        for j in range(seg):
            a = j * math.tau / seg
            ring.append(bm.verts.new(Vector((xl, math.cos(a) * r, math.sin(a) * r))))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(seg):
            jn = (j + 1) % seg
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return rings

def _bangun_satu_roda(kode, sx, s_ax, is_front):
    """Bangun 1 rakitan roda lengkap di sisi sx (-1 kiri, +1 kanan) pada s_ax."""
    # Posisi tengah velg: track depan 1.490 / belakang 1.500 -> sisi luar ban ~0.870 m (rapi masuk fender blister)
    x_ctr = sx * (0.746 if is_front else 0.752)
    y_ctr = HALF_WB - s_ax
    z_ctr = Z_AS  # 0.320 m -> dengan R_BAN = 0.320 m menjamin z_min = 0.0000 m eksak!

    pivot_top = _kosong(f"Steering_{kode}" if is_front else f"Axle_{kode}", (x_ctr, y_ctr, z_ctr))
    pivot_whl = _kosong(f"Wheel_{kode}", (0.0, 0.0, 0.0), parent=pivot_top)

    hw = W_BAN * 0.5  # 0.1225 m
    r_rim = 0.236     # velg 18" (~472 mm luar lip)
    r_out = R_BAN     # 0.3200 m -> z_min = 0.0000 m!

    # 1. BAN 245/40ZR18 (kontur bahu membulat realistis + 4 alur tapak melingkar!)
    bm_ban = bmesh.new()
    prof_ban = [
        (r_rim - 0.004, -hw * 0.88),
        (r_rim + 0.015, -hw * 0.96),
        (r_rim + 0.048, -hw * 1.00),
        (r_out - 0.016, -hw * 0.96),
        (r_out - 0.003, -hw * 0.82),
        (r_out,         -hw * 0.58),
        (r_out - 0.004, -hw * 0.52),  # alur tapak 1
        (r_out,         -hw * 0.46),
        (r_out,         -hw * 0.18),
        (r_out - 0.004, -hw * 0.12),  # alur tapak 2
        (r_out,         -hw * 0.06),
        (r_out,          hw * 0.06),
        (r_out - 0.004,  hw * 0.12),  # alur tapak 3
        (r_out,          hw * 0.18),
        (r_out,          hw * 0.46),
        (r_out - 0.004,  hw * 0.52),  # alur tapak 4
        (r_out,          hw * 0.58),
        (r_out - 0.003,  hw * 0.82),
        (r_out - 0.016,  hw * 0.96),
        (r_rim + 0.048,  hw * 1.00),
        (r_rim + 0.015,  hw * 0.96),
        (r_rim - 0.004,  hw * 0.88),
        (r_rim - 0.012,  hw * 0.72),
        (r_rim - 0.012, -hw * 0.72),
        (r_rim - 0.004, -hw * 0.88),
    ]
    _revolve_x(bm_ban, prof_ban, seg=52)
    jadi(f"Ban_{kode}", bm_ban, "Ban", cermin=False, parent=pivot_whl, sudut=45.0)

    # 2. VELG OEM FORGED 18" 6-SPOKE BNR34 (barrel + 6 palang cekung + mangkuk baut + dop tengah)
    bm_velg = bmesh.new()
    # Sisi luar velg ada di +sx * hw
    o = sx
    prof_rim = [
        (r_rim + 0.002,  o * (hw * 0.86)),
        (r_rim + 0.002,  o * (hw * 0.94)),
        (r_rim - 0.012,  o * (hw * 0.94)),
        (r_rim - 0.016,  o * (hw * 0.65)),
        (r_rim - 0.022,  o * (hw * 0.20)),
        (r_rim - 0.022, -o * (hw * 0.78)),
        (r_rim - 0.006, -o * (hw * 0.88)),
        (r_rim + 0.001, -o * (hw * 0.88)),
        (r_rim - 0.010, -o * (hw * 0.78)),
        (r_rim - 0.012,  o * (hw * 0.75)),
        (r_rim + 0.002,  o * (hw * 0.86)),
    ]
    _revolve_x(bm_velg, prof_rim, seg=48)

    # Mangkuk tengah hub velg (concave center hub)
    prof_hub = [
        (0.002, o * (hw * 0.42)),
        (0.036, o * (hw * 0.42)),
        (0.042, o * (hw * 0.36)),
        (0.072, o * (hw * 0.34)),
        (0.078, o * (hw * 0.48)),
        (0.072, o * (hw * 0.15)),
        (0.002, o * (hw * 0.15)),
    ]
    _revolve_x(bm_velg, prof_hub, seg=30)

    # 6 Palang ikonik BNR34 Forged (cekung dari bibir luar ke mangkuk tengah!)
    for k in range(6):
        ang = k * math.tau / 6.0
        ca, sa = math.cos(ang), math.sin(ang)
        tx, ty = -sa, ca  # arah tangensial lebar palang
        # 5 irisan sepanjang jari-jari dari r=0.068 ke r=0.226
        rs = [0.066, 0.105, 0.155, 0.198, 0.225]
        ws = [0.022, 0.019, 0.017, 0.019, 0.024]  # sedikit melebar ke tepi seperti velg R34 asli
        xf = [hw*0.46, hw*0.56, hw*0.68, hw*0.76, hw*0.80]
        xb = [hw*0.24, hw*0.36, hw*0.48, hw*0.58, hw*0.64]
        s_rings = []
        for rv, wv, x_front, x_back in zip(rs, ws, xf, xb):
            cy, cz = ca * rv, sa * rv
            ring = [
                bm_velg.verts.new(Vector((o * x_front, cy + tx*wv*0.82, cz + ty*wv*0.82))),
                bm_velg.verts.new(Vector((o * x_front, cy - tx*wv*0.82, cz - ty*wv*0.82))),
                bm_velg.verts.new(Vector((o * x_back,  cy - tx*wv,      cz - ty*wv))),
                bm_velg.verts.new(Vector((o * x_back,  cy + tx*wv,      cz + ty*wv))),
            ]
            s_rings.append(ring)
        for i in range(len(s_rings) - 1):
            r0, r1 = s_rings[i], s_rings[i + 1]
            for j in range(4):
                jn = (j + 1) % 4
                bm_velg.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
        bm_velg.faces.new(s_rings[0][::-1]); bm_velg.faces.new(s_rings[-1])
    bmesh.ops.recalc_face_normals(bm_velg, faces=bm_velg.faces)
    jadi(f"Velg_{kode}", bm_velg, "Velg_OEM", cermin=False, parent=pivot_whl, sudut=42.0)

    # 5 Baut roda krom di mangkuk velg
    bm_lug = bmesh.new()
    for k in range(5):
        a = k * math.tau / 5.0
        res = bmesh.ops.create_cone(bm_lug, cap_ends=True, cap_tris=False, segments=6, radius1=0.0085, radius2=0.0085, depth=0.022)
        for v in res['verts']:
            # Putar agar sejajar sumbu X
            vx, vy, vz = v.co.x, v.co.y, v.co.z
            v.co = Vector((o * (hw * 0.44 + vz), math.cos(a) * 0.056 + vx, math.sin(a) * 0.056 + vy))
    bmesh.ops.recalc_face_normals(bm_lug, faces=bm_lug.faces)
    jadi(f"Baut_Roda_{kode}", bm_lug, "Krom", cermin=False, parent=pivot_whl, sudut=30.0)

    # 3. ROTOR REM BAJA BER-VENTILASI (324 mm depan / 300 mm belakang — ikut berputar bersama velg)
    r_rot = 0.165 if is_front else 0.152
    bm_rot = bmesh.new()
    x_rot = o * (hw * 0.05)
    prof_rot = [
        (0.068, x_rot + o*0.022),
        (0.088, x_rot + o*0.020),
        (0.092, x_rot + o*0.008),
        (r_rot, x_rot + o*0.008),
        (r_rot, x_rot - o*0.018),
        (0.085, x_rot - o*0.018),
        (0.068, x_rot - o*0.012),
        (0.068, x_rot + o*0.022),
    ]
    _revolve_x(bm_rot, prof_rot, seg=40)
    jadi(f"Rotor_Rem_{kode}", bm_rot, "Rotor_Baja", cermin=False, parent=pivot_whl, sudut=38.0)

    # 4. KALIPER BREMBO EMAS BNR34 (di-parent ke Steering/Axle, TIDAK ikut berputar saat roda berputar!)
    bm_cal = bmesh.new()
    # Depan: kaliper di belakang rotor (sumbu -Y Blender -> belakang); Belakang: di depan rotor (+Y Blender)
    a0, a1 = (math.radians(142), math.radians(218)) if is_front else (math.radians(-32), math.radians(32))
    r_in_c = r_rot - 0.048
    r_ou_c = r_rot + 0.024
    x_c0 = x_rot - o * 0.036
    x_c1 = x_rot + o * 0.036
    n_arc = 10
    rings_c = []
    for k in range(n_arc):
        a = a0 + (a1 - a0) * (k / (n_arc - 1))
        ca, sa = math.cos(a), math.sin(a)
        rings_c.append([
            bm_cal.verts.new(Vector((x_c0, ca*r_in_c, sa*r_in_c))),
            bm_cal.verts.new(Vector((x_c1, ca*r_in_c, sa*r_in_c))),
            bm_cal.verts.new(Vector((x_c1, ca*r_ou_c, sa*r_ou_c))),
            bm_cal.verts.new(Vector((x_c0, ca*r_ou_c, sa*r_ou_c))),
        ])
    for i in range(n_arc - 1):
        r0, r1 = rings_c[i], rings_c[i + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm_cal.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm_cal.faces.new(rings_c[0][::-1]); bm_cal.faces.new(rings_c[-1])
    bmesh.ops.bevel(bm_cal, geom=list(bm_cal.edges), offset=0.006, segments=2, affect='EDGES', clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm_cal, faces=bm_cal.faces)
    jadi(f"Kaliper_Brembo_{kode}", bm_cal, "Brembo_Emas", cermin=False, parent=pivot_top, sudut=42.0)

def bangun():
    _bangun_satu_roda("FL", -1.0, 0.0, True)
    _bangun_satu_roda("FR",  1.0, 0.0, True)
    _bangun_satu_roda("RL", -1.0, WB,  False)
    _bangun_satu_roda("RR",  1.0, WB,  False)
