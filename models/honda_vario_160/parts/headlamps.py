"""Headlamp & upper parallelogram DRL/turn optics module — aligned strictly to landmarks.json.

Replaces rows of tiny glowing LED sticks with:
- Continuous black lower Headlamp_Chin_Lip (NO white mustache below headlamp!)
- One large multi-faceted parabolic Chrome_Reflector bowl per side behind crystal Clear_Lens
- Subtle white upper LED_DRL light-guide eyebrow
- Wider parallelogram crystal upper DRL/turn windows with unlit Turn_Amber_Off reflector jewels in primary renders
"""
import math

import bmesh
import numpy as np
from mathutils import Vector

from .common import (
    B,
    add_grid_surface,
    add_loft_rings,
    build_panel_cage,
    catmull,
    lm_pt,
    new_obj,
    rounded_rect_2d,
)


def _add_closed_sheet_strip(bm, grid_front, grid_back, mat_idx=0):
    nu, nv = len(grid_front), len(grid_front[0])
    vf = [[bm.verts.new(Vector(grid_front[i][j])) for j in range(nv)] for i in range(nu)]
    vb = [[bm.verts.new(Vector(grid_back[i][j])) for j in range(nv)] for i in range(nu)]
    faces = []
    for i in range(nu - 1):
        for j in range(nv - 1):
            f1 = bm.faces.new((vf[i][j], vf[i + 1][j], vf[i + 1][j + 1], vf[i][j + 1]))
            f2 = bm.faces.new((vb[i][j], vb[i][j + 1], vb[i + 1][j + 1], vb[i + 1][j]))
            f1.material_index = mat_idx
            f2.material_index = mat_idx
            faces.extend((f1, f2))
    for i in range(nu - 1):
        for j in (0, nv - 1):
            f = bm.faces.new((vf[i][j], vb[i][j], vb[i + 1][j], vf[i + 1][j])) if j == 0 else bm.faces.new((vf[i][j], vf[i + 1][j], vb[i + 1][j], vb[i][j]))
            f.material_index = mat_idx
            faces.append(f)
    for j in range(nv - 1):
        for i in (0, nu - 1):
            f = bm.faces.new((vf[i][j], vf[i][j + 1], vb[i][j + 1], vb[i][j])) if i == 0 else bm.faces.new((vf[i][j], vb[i][j], vb[i][j + 1], vf[i][j + 1]))
            f.material_index = mat_idx
            faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces


def _hl_bounds(u: float):
    """Interpolate swept hawk-eye headlamp opening (s_front, z_bot, z_top, x_abs) across u in [0, 1]."""
    ib = lm_pt("hl_in_bot")    # (0.015, -0.105, 0.652)
    it = lm_pt("hl_in_top")    # (0.018, -0.088, 0.696)
    ob = lm_pt("hl_out_bot")   # (0.156,  0.010, 0.656)
    ot = lm_pt("hl_out_top")   # (0.158,  0.022, 0.704)
    # Sleek swept hawk-eye outer kick (+18mm rise, +14mm sweepback vs flat box!)
    kick = u ** 1.35
    bow = -0.009 * math.sin(math.pi * u)
    xa = ib[0] + (ob[0] - ib[0]) * u
    sf = ib[1] + (ob[1] - ib[1] + 0.014) * kick + bow
    zb = ib[2] + (ob[2] - ib[2] + 0.008) * kick
    zt = it[2] + (ot[2] - it[2] + 0.018) * kick
    return xa, sf, zb, zt


def build_headlamp_assembly():
    # ================================================================ 1. Black lower Headlamp_Chin_Lip (swept V-beak!)
    xa_o, sf_o, zb_o, _ = _hl_bounds(1.0)
    cl_v = [
        (0.000, -0.114, 0.648), (0.082, -0.056, 0.654), (xa_o, sf_o, zb_o),
        (0.000, -0.100, 0.626), (0.082, -0.044, 0.630), (xa_o + 0.002, sf_o + 0.012, zb_o - 0.020),
        (0.000, -0.052, 0.624), (0.082,  0.005, 0.628), (xa_o + 0.002, sf_o + 0.055, zb_o - 0.016),
    ]
    cl_q = [(0, 1, 4, 3), (1, 2, 5, 4), (3, 4, 7, 6), (4, 5, 8, 7)]
    cl_c = {(0, 1): 0.90, (1, 2): 0.90, (3, 4): 0.92, (4, 5): 0.92, (2, 5): 0.92, (5, 8): 0.85}
    build_panel_cage(
        "Headlamp_Chin_Lip", cl_v, cl_q, cl_c, "Plastic_MatteBlack",
        mirror=True, subsurf=2, solidify=0.0040, bevel=0.0010,
        outward_ref=(0.2, 0.9, -0.3),
    )

    # ================================================================ 2. Deep Piano_Black Headlamp_Housing Vault
    bm_h = bmesh.new()
    rings_h = []
    for u in np.linspace(0.0, 1.0, 14):
        xa, sf, zb, zt = _hl_bounds(float(u))
        rings_h.append([
            B(xa, sf + 0.005, zt + 0.004),
            B(xa, sf + 0.072, zt + 0.004),
            B(xa, sf + 0.072, zb - 0.004),
            B(xa, sf + 0.005, zb - 0.004),
            B(xa, sf + 0.055, zb + 0.004),
            B(xa, sf + 0.058, (zb + zt) * 0.5),
            B(xa, sf + 0.055, zt - 0.004),
        ])
    add_loft_rings(bm_h, rings_h, mat_idx=0, closed_u=True, cap_start=True, cap_end=True)
    new_obj("Headlamp_Housing", bm_h, "Piano_Black", mirror=True, sharp_angle=34.0)

    # ================================================================ 3. ONE Large Multi-Faceted Chrome Parabolic Bowl per side!
    bm_ref = bmesh.new()
    nu_r, nv_r = 16, 10
    for sx in (1.0, -1.0):
        gf, gb = [], []
        for iu in range(nu_r):
            u = iu / (nu_r - 1)
            xa, sf, zb, zt = _hl_bounds(u)
            xa = max(0.018, min(0.153, xa))
            # Wide concave horizontal arc with subtle vertical multi-reflector flutes
            flute = 0.0028 * math.cos(u * math.pi * 6.0)
            dish_u = 0.016 * (1.0 - (2.0 * u - 1.0) ** 2)
            col_f, col_b = [], []
            for iv in range(nv_r):
                v = iv / (nv_r - 1)
                zv = (zb + 0.006) + (zt - zb - 0.012) * v
                parab_v = 0.020 * (1.0 - (1.85 * v - 0.85) ** 2)
                s_pt = sf + 0.024 + dish_u + parab_v + flute
                col_f.append(B(sx * xa, s_pt, zv))
                col_b.append(B(sx * xa, sf + 0.062, zv))
            gf.append(col_f)
            gb.append(col_b)
        _add_closed_sheet_strip(bm_ref, gf, gb, mat_idx=0)
    new_obj("Headlamp_Reflectors", bm_ref, "Chrome_Reflector", sharp_angle=24.0)

    # ================================================================ 4. Subtle Upper White LED_DRL Brow Light Guide
    bm_drl = bmesh.new()
    for sx in (1.0, -1.0):
        pts_eb = []
        for u in np.linspace(0.06, 0.94, 12):
            xa, sf, zb, zt = _hl_bounds(float(u))
            pts_eb.append(B(sx * xa, sf + 0.011, zt - 0.006))
        add_tube = __import__("parts.common", fromlist=["add_tube"]).add_tube
        add_tube(bm_drl, pts_eb, rounded_rect_2d(0.0048, 0.0030, 0.001, 2))
    new_obj("Headlamp_DRL_Brow", bm_drl, "LED_DRL", sharp_angle=45.0)

    # ================================================================ 5. Crystal Clear Outer Headlamp Lens
    bm_l = bmesh.new()
    grid_l = []
    for iu in range(18):
        u = iu / 17.0
        xa, sf, zb, zt = _hl_bounds(u)
        col = []
        for iv in range(8):
            v = iv / 7.0
            zv = (zb + 0.001) + (zt - zb - 0.002) * v
            camber = -0.0026 * math.sin(math.pi * v) * math.sin(math.pi * u)
            col.append(B(xa, sf + 0.001 + camber, zv))
        grid_l.append(col)
    add_grid_surface(bm_l, grid_l, outward_ref=Vector((0.35, 0.92, 0.08)))
    new_obj("Headlamp_Lens", bm_l, "Clear_Lens", mirror=True, solidify=0.0, bevel=0.0, sharp_angle=52.0)

    # ================================================================ 6. Wider Parallelogram Crystal Upper DRL / Turn Pod
    # Driven directly by landmarks["drl_*"] with unlit Turn_Amber_Off reflector jewels!
    p_ib = Vector(lm_pt("drl_in_bot"))    # (0.095, 0.045, 0.735)
    p_ob = Vector(lm_pt("drl_out_bot"))   # (0.158, 0.155, 0.780)
    p_ot = Vector(lm_pt("drl_out_top"))   # (0.168, 0.295, 0.872)
    p_it = Vector(lm_pt("drl_in_top"))    # (0.118, 0.275, 0.865)

    def pod_pt(u, v, n_off=0.0):
        b = p_ib.lerp(p_ob, u)
        t = p_it.lerp(p_ot, u)
        p = b.lerp(t, v)
        # Outward surface normal on upper white wing slope (~up/forward/out)
        n = Vector((0.52, -0.34, 0.78)).normalized()
        return p + n * n_off

    # Recessed dark chrome housing sitting cleanly proud/flush inside Front_Upper_Wing
    bm_ph = bmesh.new()
    bm_pl = bmesh.new()
    bm_pr = bmesh.new()
    bm_pa = bmesh.new()
    bm_pd = bmesh.new()
    for sx in (1.0, -1.0):
        gf_h, gb_h, gf_r, gb_r, grid_ln = [], [], [], [], []
        for iu in range(8):
            u = iu / 7.0
            cf_h, cb_h, cf_r, cb_r, cl = [], [], [], [], []
            for iv in range(12):
                v = iv / 11.0
                ph = pod_pt(u, v, 0.012)
                pb = pod_pt(u, v, -0.010)
                pr = pod_pt(0.12 + 0.76 * u, 0.06 + 0.88 * v, 0.014 + 0.002 * math.sin(v * math.pi * 5.0))
                prb = pod_pt(0.12 + 0.76 * u, 0.06 + 0.88 * v, -0.002)
                ln = pod_pt(u, v, 0.021 + 0.003 * math.sin(math.pi * u) * math.sin(math.pi * v))
                cf_h.append(B(ph.x * sx, ph.y, ph.z))
                cb_h.append(B(pb.x * sx, pb.y, pb.z))
                cf_r.append(B(pr.x * sx, pr.y, pr.z))
                cb_r.append(B(prb.x * sx, prb.y, prb.z))
                cl.append(B(ln.x * sx, ln.y, ln.z))
            gf_h.append(cf_h); gb_h.append(cb_h)
            gf_r.append(cf_r); gb_r.append(cb_r)
            grid_ln.append(cl)
        _add_closed_sheet_strip(bm_ph, gf_h, gb_h)
        _add_closed_sheet_strip(bm_pr, gf_r, gb_r)
        add_grid_surface(bm_pl, grid_ln, outward_ref=Vector((0.52 * sx, 0.34, 0.78)))

        # Crisp unlit Turn_Amber_Off reflector jewels in upper chamber (v in 0.56..0.90)
        for v0, v1 in ((0.58, 0.72), (0.76, 0.89)):
            gaf, gab = [], []
            for u_a in (0.34, 0.80):
                cf, cb = [], []
                for v_a in (v0, v1):
                    pa = pod_pt(u_a, v_a, 0.0175)
                    pab = pod_pt(u_a, v_a, 0.012)
                    cf.append(B(pa.x * sx, pa.y, pa.z))
                    cb.append(B(pab.x * sx, pab.y, pab.z))
                gaf.append(cf); gab.append(cb)
            _add_closed_sheet_strip(bm_pa, gaf, gab)

        # Thin subtle white DRL edge guide along lower-inner edge (v in 0.08..0.88, u in 0.10..0.28)
        pts_dg = [B(pod_pt(0.19, float(v), 0.0175).x * sx, pod_pt(0.19, float(v), 0.0175).y, pod_pt(0.19, float(v), 0.0175).z)
                  for v in np.linspace(0.08, 0.88, 10)]
        from .common import add_tube
        add_tube(bm_pd, pts_dg, rounded_rect_2d(0.0045, 0.0030, 0.001, 2))

    new_obj("DRL_Blade_Housing", bm_ph, "Dark_Chrome_Bezel", sharp_angle=34.0)
    new_obj("DRL_Pod_Reflector", bm_pr, "Chrome_Reflector", sharp_angle=22.0)
    new_obj("DRL_Pod_Amber_Off", bm_pa, "Turn_Amber_Off", sharp_angle=40.0)
    new_obj("DRL_LED_Bars", bm_pd, "LED_DRL", sharp_angle=45.0)
    new_obj("DRL_Pod_Lens", bm_pl, "Clear_Lens", sharp_angle=52.0)
