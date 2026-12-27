"""Multi-Layer Transparent Enclosures over 3D Internal Optics for Toyota GR86 (ZN8) Custom Widebody:
- Signature GR86 Front Headlights: Flush-fitted polycarbonate canopy hugging Kap_Mesin/Spatbor_Depan/Spatbor_Atas/Bumper_Depan
  with zero overhang gap, aggressive squinted dark upper brow bezel, smoked internal bucket, twin 3D bi-LED projectors
  (metallic shrouds, domed glass eyeballs, glowing white LED cores), and sharp J-shaped glowing amber DRL blade.
- Signature GR86 Rear Taillights: Sleek tapered C-shaped wrap-around lamp strictly within z=0.700..0.862 (cleanly below ducktail),
  dark smoked internal housing, bold thick sculpted 3D glowing red C-shaped light guide opening inward toward the black garnish,
  with 1 recessed slim amber turn strip and 1 recessed slim white reverse bar.
"""
import math
import bmesh
import numpy as np
from mathutils import Vector

from .common import B, add_cyl, add_tube, catmull, ellipse_2d, mulus, new_obj, rounded_rect_2d
from .geometri import (
    BELAKANG_M,
    DEPAN_M,
    KAPM,
    SISI,
    TAILLAMP_SPEC,
    loft,
    putar,
    z_belt,
)


def _scalar(val):
    return float(np.asarray(val, float).ravel()[0])


def _interp_curve(C, u):
    idx = np.clip(u, 0.0, 1.0) * (len(C) - 1)
    i0 = int(math.floor(idx))
    i1 = min(len(C) - 1, i0 + 1)
    f = idx - i0
    return C[i0] * (1.0 - f) + C[i1] * f


# ================================================================ 1. FLUSH GR86 WEDGE FRONT HEADLIGHTS (RIGHT, MIRRORED)
def _headlamp_boundary_curves():
    """Return dense smooth lower and upper 3D boundary curves (x, s, z) matching bodi.py's EXACT headlamp pocket:
    - Lower/outer edge follows Bumper_Depan top -> Spatbor_Depan headlamp_notch on SISI up to (-0.238, z_belt(-0.238))
    - Upper/inner edge follows HOOD_EDGE_XS on KAPM -> Spatbor_Atas lead_arc to (-0.238, z_belt(-0.238))
    Guarantees 100% flush fit with ZERO dark overhang cavity above or beside the lens!
    """
    z_rear_top = _scalar(z_belt(-0.238))          # 0.7378
    x_rear_top = _scalar(SISI.f([[-0.238, z_rear_top]]))  # 0.8187

    # Lower brow (Bumper_Depan, cleanly clearing bumper corner lip!) -> outer swept fender rim (Spatbor_Depan on SISI)
    low_ctrl = [
        (0.456, _scalar(DEPAN_M.f([[0.456, 0.530]])), 0.530),
        (0.540, _scalar(DEPAN_M.f([[0.540, 0.504]])), 0.504),
        (0.675, _scalar(DEPAN_M.f([[0.675, 0.504]])), 0.504),
        (_scalar(SISI.f([[-0.598, 0.506]])), -0.598, 0.506),
        (_scalar(SISI.f([[-0.485, 0.520]])), -0.485, 0.520),
        (_scalar(SISI.f([[-0.372, 0.562]])), -0.372, 0.562),
        (_scalar(SISI.f([[-0.288, 0.624]])), -0.288, 0.624),
        (_scalar(SISI.f([[-0.246, 0.692]])), -0.246, 0.692),
        (x_rear_top, -0.238, z_rear_top),
    ]
    # Upper/inner hood seam (HOOD_EDGE_XS on KAPM) -> rear-top Spatbor_Atas lead_arc
    high_ctrl = [
        (0.456, -0.732, _scalar(KAPM.f([[0.456, -0.732]]))),
        (0.518, -0.692, _scalar(KAPM.f([[0.518, -0.692]]))),
        (0.575, -0.650, _scalar(KAPM.f([[0.575, -0.650]]))),
        (0.606, -0.540, _scalar(KAPM.f([[0.606, -0.540]]))),
        (0.640, -0.420, _scalar(KAPM.f([[0.640, -0.420]]))),
        (0.652, -0.340, _scalar(KAPM.f([[0.652, -0.340]]))),
        (0.736, -0.295, 0.728),
        (x_rear_top, -0.238, z_rear_top),
    ]
    c_low = np.array([tuple(p) for p in catmull(low_ctrl, n=10)], float)
    c_high = np.array([tuple(p) for p in catmull(high_ctrl, n=10)], float)
    return c_low, c_high


def _make_headlamp_canopy():
    """Return evaluator (pt_ws(u, v, inset), out_normal_ws(u, v)) for sleek, convex corner-wrapping GR86 lens canopy.
    Stays 100% flush on c_low (v=0) and c_high (v=1) while bowing smoothly outward around the front-fender corner
    so the lens is genuinely convex (zero concave dip!) and clears bodi.py's Kantong_Lampu_Depan by > 55 mm!
    """
    c_low, c_high = _headlamp_boundary_curves()

    def base_pt(u, v):
        p0 = _interp_curve(c_low, u)
        p1 = _interp_curve(c_high, u)
        # Smooth convex corner wrap bridging DEPAN_M/SISI (v=0) into KAPM (v=1) without concave dip
        bulge_v = math.sin(v * math.pi)
        bulge_u = math.sin(u * math.pi) ** 0.62
        b = bulge_v * bulge_u
        pt = p0 * (1.0 - v) + p1 * v
        # Bow outward (+x) along fender shoulder, forward (-s) along front wrap, gently up (+z)
        dx = 0.046 * b * (0.45 + 0.65 * math.sin(u * math.pi))
        ds = -0.036 * b * (1.0 - 0.55 * u)
        dz = 0.012 * b
        return pt + np.array([dx, ds, dz], float)

    def out_normal(u, v):
        eps = 0.006
        u0, u1 = max(0.002, u - eps), min(0.998, u + eps)
        v0, v1 = max(0.002, v - eps), min(0.998, v + eps)
        du = base_pt(u1, v) - base_pt(u0, v)
        dv = base_pt(u, v1) - base_pt(u, v0)
        n = np.cross(dv, du)
        if n[0] - n[1] < 0:
            n = -n
        L = np.linalg.norm(n)
        return n / L if L > 1e-9 else np.array([0.55, -0.78, 0.30])

    def pt_ws(u, v, inset=0.0):
        return base_pt(u, v) - out_normal(u, v) * inset

    return pt_ws, out_normal


def _build_headlights():
    """Build flush, aggressively squinted GR86 (ZN8) wedge Front Headlights (Lampu_Depan, mirrored)."""
    pt_ws, _ = _make_headlamp_canopy()

    nu, nv = 26, 14
    us = np.linspace(0.0, 1.0, nu)
    vs = np.linspace(0.0, 1.0, nv)

    # 1A. Flush Convex Curved Outer Polycarbonate Lens (single-sided Lensa_Bening is twosided=True -> crystal clear!)
    lens_rows = [[tuple(pt_ws(u, v, inset=-0.001)) for v in vs] for u in us]
    loft("Lampu_Depan_Lensa", lens_rows, "Lensa_Bening", cermin=True, sudut=55.0, tebal=0.0)

    # 1B. Flush OEM Black Perimeter Frit Sealant Gasket hugging the exact body pocket edge (zero gaps!)
    rim_pts = (
        [pt_ws(u, 0.0, inset=0.001) for u in np.linspace(0.0, 1.0, 22)]
        + [pt_ws(u, 1.0, inset=0.001) for u in np.linspace(0.96, 0.04, 22)]
    )
    bm_frit = bmesh.new()
    add_tube(bm_frit, [B(*p) for p in rim_pts], ellipse_2d(0.0065, 0.0048, 10), closed=True)
    bmesh.ops.recalc_face_normals(bm_frit, faces=bm_frit.faces)
    new_obj("Lampu_Depan_Frit", bm_frit, "Frit", mirror=True, sharp_angle=55.0)

    # 1C. Watertight Deep Recessed Smoked Internal Housing Bucket ("Gelap" matte anti-glare)
    # Completely encloses rear & sides cleanly behind all optics so overhead softbox never washes interior grey!
    bm_h = bmesh.new()
    rim_dense = (
        [pt_ws(u, 0.0, inset=0.004) for u in np.linspace(0.0, 1.0, 20)]
        + [pt_ws(u, 1.0, inset=0.004) for u in np.linspace(0.95, 0.05, 20)]
    )
    center_back = np.mean(rim_dense, axis=0) + np.array([-0.065, 0.130, -0.020])

    h_rings = []
    for depth_s, depth_x, shrink in ((0.000, 0.000, 1.00), (0.036, -0.018, 0.94), (0.092, -0.048, 0.78), (0.125, -0.062, 0.30)):
        ring = []
        for p in rim_dense:
            q = center_back * (1.0 - shrink) + (p + np.array([depth_x, depth_s, -0.006 * (1.0 - shrink)])) * shrink
            ring.append(bm_h.verts.new(B(*q)))
        h_rings.append(ring)
    m_r = len(rim_dense)
    for r0, r1 in zip(h_rings, h_rings[1:]):
        for j in range(m_r):
            jn = (j + 1) % m_r
            bm_h.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    v_cap = bm_h.verts.new(B(*center_back))
    for j in range(m_r):
        jn = (j + 1) % m_r
        bm_h.faces.new((h_rings[-1][j], h_rings[-1][jn], v_cap))
    bmesh.ops.recalc_face_normals(bm_h, faces=bm_h.faces)
    new_obj("Lampu_Depan_Housing", bm_h, "Gelap", mirror=True, sharp_angle=40.0)

    # Smooth dark smoked inner stepped shroud strictly behind projectors (inset=0.054..0.072 -> zero clipping!)
    # Gently rises closer to lens along the upper-rear fender tail (u > 0.65) for a fierce squinted GR86 wedge!
    bm_m = bmesh.new()
    mask_rows = []
    for v_s in np.linspace(0.05, 0.95, 10):
        row = []
        for u_s in np.linspace(0.03, 0.97, 18):
            bay = math.sin(min(u_s / 0.72, 1.0) * math.pi) * math.sin(v_s * math.pi)
            tail_close = mulus((u_s - 0.64) / 0.28)
            ins_m = 0.052 + 0.022 * bay - 0.028 * tail_close
            p = pt_ws(u_s, v_s, inset=ins_m)
            row.append(bm_m.verts.new(B(*p)))
        mask_rows.append(row)
    for r0, r1 in zip(mask_rows, mask_rows[1:]):
        for j in range(len(r0) - 1):
            bm_m.faces.new((r0[j], r0[j + 1], r1[j + 1], r1[j]))
    bmesh.ops.recalc_face_normals(bm_m, faces=bm_m.faces)
    new_obj("Lampu_Depan_Mask_Gelap", bm_m, "Gelap", mirror=True, sharp_angle=45.0)

    # 1D. Twin 3D Bi-LED Projectors — positioned cleanly in prime forward-facing zone (100% clear of Kantong_Lampu_Depan!)
    bm_ref = bmesh.new()
    bm_led = bmesh.new()
    bm_eye = bmesh.new()
    bm_bar = bmesh.new()

    aim_b = Vector((0.02, 1.0, -0.025)).normalized()

    projector_specs = [
        # (u_center, v_center, inset_front, r_shroud, r_lens)
        (0.22, 0.44, 0.024, 0.028, 0.020),   # Inner high-beam LED projector (s ~ -0.68, x ~ 0.59)
        (0.41, 0.44, 0.026, 0.035, 0.025),   # Outer primary bi-LED low-beam projector (s ~ -0.58, x ~ 0.73)
    ]
    for up, vp, ins, r_sh, r_ln in projector_specs:
        p_front_ws = pt_ws(up, vp, inset=ins)
        c_front = B(*p_front_ws)

        shroud_prof = [
            (-0.044, r_sh * 0.84),
            (-0.040, r_sh * 1.06),
            (-0.012, r_sh * 1.08),
            (-0.002, r_sh * 1.02),
            ( 0.003, r_sh * 0.90),
            (-0.005, r_ln * 1.04),
            (-0.022, r_ln * 0.98),
        ]
        putar(bm_ref, c_front, aim_b, shroud_prof, seg=28, tutup=False)
        add_cyl(bm_bar, c_front - aim_b * 0.054, c_front - aim_b * 0.012, r_sh * 0.92, seg=24)
        add_cyl(bm_led, c_front - aim_b * 0.017, c_front - aim_b * 0.007, r_ln * 0.88, seg=22)

        dome_prof = []
        for k in range(10):
            ang = k * (math.pi * 0.48) / 9
            z_d = -0.006 + math.sin(ang) * (r_ln * 0.72)
            r_d = math.cos(ang) * r_ln
            dome_prof.append((z_d, max(r_d, 0.0005)))
        putar(bm_eye, c_front, aim_b, dome_prof, seg=24, tutup=True)

    # Sleek crisp metallic optical eyebrow accent slash arching above BOTH projectors
    brow_accent = [B(*pt_ws(u, 0.76 - 0.08 * u, inset=0.018)) for u in np.linspace(0.12, 0.64, 14)]
    add_tube(bm_ref, brow_accent, rounded_rect_2d(0.006, 0.0036, 0.0014, seg=2), closed=False, cap=True)

    for bm_tmp, name_tmp, mat_tmp in (
        (bm_ref, "Lampu_Depan_Reflektor", "Reflektor"),
        (bm_bar, "Lampu_Depan_Barrel", "Housing_Gelap"),
        (bm_led, "Lampu_Depan_LED_Putih", "LED_Putih"),
        (bm_eye, "Lampu_Depan_Proyektor_Lensa", "Lensa_Bening"),
    ):
        bmesh.ops.recalc_face_normals(bm_tmp, faces=bm_tmp.faces)
        new_obj(name_tmp, bm_tmp, mat_tmp, mirror=True, sharp_angle=45.0)

    # 1E. Fierce, Low-Slung Predatory GR86 J-Shaped Glowing Amber DRL Blade (DRL_Amber)
    # Sharp inner nose fang -> razor-low baseline under BOTH projectors -> sleek outer corner sweep ending around z~0.63!
    drl_uv = [
        (0.10, 0.60),   # Sharp inner nose spear hook
        (0.06, 0.30),   # Inner angled vertical fang
        (0.09, 0.11),   # Crisp lower-inner elbow
        (0.22, 0.09),   # Flat low baseline under inner projector
        (0.38, 0.09),   # Mid baseline under outer projector
        (0.52, 0.11),   # Outer front corner turn
        (0.62, 0.16),   # Sweeping back along lower-outer fender cheek
        (0.71, 0.25),   # Fierce outer winglet sweep (stays low & wedgy!)
        (0.76, 0.36),   # Razor-sharp outer DRL tip!
    ]
    drl_ctrl_3d = [B(*pt_ws(u, v, inset=0.013)) for u, v in drl_uv]
    drl_smooth = catmull(drl_ctrl_3d, n=6)
    n_drl = len(drl_smooth)
    scales_drl = []
    for i in range(n_drl):
        t = i / max(1, n_drl - 1)
        sc = 0.60 + 0.50 * math.sin(t * math.pi) ** 0.50
        scales_drl.append((sc, sc))

    bm_drl = bmesh.new()
    add_tube(bm_drl, drl_smooth, rounded_rect_2d(0.012, 0.009, 0.0030, seg=3), closed=False, cap=True, scale_list=scales_drl)

    # 3 crisp glowing amber side-marker slash fins along the outer fender wedge
    for u_m in (0.66, 0.72, 0.78):
        m_pts = [B(*pt_ws(u_m, v_m, inset=0.015)) for v_m in (0.42, 0.50, 0.58)]
        add_tube(bm_drl, m_pts, rounded_rect_2d(0.0055, 0.0040, 0.0014, seg=2), closed=False, cap=True)

    bmesh.ops.recalc_face_normals(bm_drl, faces=bm_drl.faces)
    new_obj("Lampu_Depan_DRL_Amber", bm_drl, "DRL_Amber", mirror=True, sharp_angle=45.0)


# ================================================================ 2. ICONIC SLEEK GR86 C-SHAPED TAILLIGHTS (MIRRORED)
def _solve_belakang_sisi_z(z):
    xs = np.linspace(0.68, 0.90, 240)
    zz = np.full_like(xs, z)
    ss = BELAKANG_M.f(np.c_[xs, zz])
    xs_s = SISI.f(np.c_[ss, zz])
    i = int(np.argmin(np.abs(xs - xs_s)))
    return float(xs[i]), float(ss[i])


def _make_taillamp_canopy():
    """Return evaluator (pt_ws(u, v, inset), out_normal_ws(u, v)) for the iconic sleek Toyota GR86 (ZN8) tapered C-lamp.
    Strictly within z = 0.700..0.862 (cleanly clearing the carbon ducktail!) and meeting bodi.py's gloss-black garnish
    cleanly at x = 0.425 while wrapping seamlessly into Bodi_Samping's side notch at s = 3.074!
    """
    zs_c = np.linspace(0.695, 0.870, 16)
    corner_xs = []
    corner_ss = []
    for z in zs_c:
        xc, sc = _solve_belakang_sisi_z(z)
        corner_xs.append(xc)
        corner_ss.append(sc)
    corner_xs = np.array(corner_xs)
    corner_ss = np.array(corner_ss)

    x_in = 0.425              # Meets bodi.py's Garnish_Belakang (x=±0.432) cleanly!
    s_side_front = 3.074      # Meets bodi.py's Bodi_Samping rear notch (s=3.066..3.080) with zero gap!

    def base_pt(u, v):
        # Iconic GR86 tapered wedge silhouette strictly inside z = 0.700..0.862:
        # - Narrower sleek inner end meeting black garnish (z = 0.722..0.844)
        # - Sweeping wider & bolder toward the rear corner (z = 0.701..0.860)
        # - Subtle angled lower-outer chamfer sweeping cleanly up onto the rear fender side (z = 0.734..0.854)
        w_inner = 1.0 - mulus(u / 0.45)
        w_outer = mulus((u - 0.74) / 0.26)
        z_lo = 0.702 + 0.020 * w_inner + 0.032 * w_outer
        z_hi = 0.860 - 0.016 * w_inner - 0.008 * w_outer
        z = z_lo * (1.0 - v) + z_hi * v

        xc = float(np.interp(z, zs_c, corner_xs))
        sc = float(np.interp(z, zs_c, corner_ss))

        # Segment A: u in [0, 0.66] on BELAKANG_M
        # Segment B: u in [0.66, 0.85] smooth C1 cubic Hermite wrap around rear corner
        # Segment C: u in [0.85, 1.00] on SISI forward to s_side_front
        u_a, u_b = 0.66, 0.85
        x_a = xc - 0.018
        s_a = _scalar(BELAKANG_M.f([[x_a, z]]))
        s_b = sc - 0.018
        x_b = _scalar(SISI.f([[s_b, z]]))

        if u <= u_a:
            t = u / u_a
            x = x_in * (1.0 - t) + x_a * t
            s = _scalar(BELAKANG_M.f([[x, z]]))
        elif u >= u_b:
            t = (u - u_b) / (1.0 - u_b)
            s = s_b * (1.0 - t) + s_side_front * t
            x = _scalar(SISI.f([[s, z]]))
        else:
            t = (u - u_a) / (u_b - u_a)
            dsdx = (_scalar(BELAKANG_M.f([[x_a + 0.003, z]])) - _scalar(BELAKANG_M.f([[x_a - 0.003, z]]))) / 0.006
            ta = np.array([1.0, dsdx])
            ta /= np.linalg.norm(ta)
            dxds = (_scalar(SISI.f([[s_b + 0.003, z]])) - _scalar(SISI.f([[s_b - 0.003, z]]))) / 0.006
            tb = np.array([-dxds, -1.0])
            tb /= np.linalg.norm(tb)
            p0 = np.array([x_a, s_a])
            p1 = np.array([x_b, s_b])
            ch = float(np.linalg.norm(p1 - p0))
            m0 = ta * (ch * 0.95)
            m1 = tb * (ch * 0.95)
            h00 = 2 * t ** 3 - 3 * t ** 2 + 1
            h10 = t ** 3 - 2 * t ** 2 + t
            h01 = -2 * t ** 3 + 3 * t ** 2
            h11 = t ** 3 - t ** 2
            xy = h00 * p0 + h10 * m0 + h01 * p1 + h11 * m1
            x, s = float(xy[0]), float(xy[1])

        # Subtle sculpted 3D convex polycarbonate lens crown (+5 mm)
        bulge = 0.0050 * math.sin(v * math.pi) * math.sin(u * math.pi) ** 0.55
        nx = 0.35 + 0.62 * mulus((u - 0.55) / 0.35)
        ns = 0.94 - 0.72 * mulus((u - 0.62) / 0.32)
        nlen = math.hypot(nx, ns)
        return np.array([x + bulge * (nx / nlen), s + bulge * (ns / nlen), z], float)

    def out_normal(u, v):
        eps = 0.005
        u0, u1 = max(0.002, u - eps), min(0.998, u + eps)
        v0, v1 = max(0.002, v - eps), min(0.998, v + eps)
        du = base_pt(u1, v) - base_pt(u0, v)
        dv = base_pt(u, v1) - base_pt(u, v0)
        n = np.cross(du, dv)
        if n[0] + n[1] < 0:
            n = -n
        L = np.linalg.norm(n)
        return n / L if L > 1e-9 else np.array([0.5, 0.85, 0.0])

    def pt_ws(u, v, inset=0.0):
        return base_pt(u, v) - out_normal(u, v) * inset

    return pt_ws, out_normal


def _build_taillights():
    """Build Iconic Sleek GR86 (ZN8) Wrap-Around C-Shaped LED Taillights (Lampu_Belakang, mirrored).
    Note: Rear trunk garnish bar & rear GR86/Toyota emblems are owned exclusively by parts/bodi.py!
    """
    pt_ws, _ = _make_taillamp_canopy()

    nu, nv = 28, 12
    us = np.linspace(0.0, 1.0, nu)
    vs = np.linspace(0.0, 1.0, nv)

    # 2A. Flush Curved Smoked Outer Polycarbonate Lens (single-sided Lensa_Asap is twosided=True!)
    lens_rows = [[tuple(pt_ws(u, v, inset=-0.0012)) for v in vs] for u in us]
    loft("Lampu_Belakang_Lensa", lens_rows, "Lensa_Asap", cermin=True, sudut=52.0, tebal=0.0)

    # 2B. Sleek Perimeter Black Frit Sealant Gasket (strictly within z=0.699..0.862!)
    rim_pts = (
        [pt_ws(u, 0.0, inset=0.002) for u in np.linspace(0.0, 1.0, 22)]
        + [pt_ws(1.0, v, inset=0.002) for v in np.linspace(0.10, 0.90, 5)]
        + [pt_ws(u, 1.0, inset=0.002) for u in np.linspace(1.0, 0.0, 22)]
        + [pt_ws(0.0, v, inset=0.002) for v in np.linspace(0.90, 0.10, 5)]
    )
    bm_fr = bmesh.new()
    add_tube(bm_fr, [B(*p) for p in rim_pts], ellipse_2d(0.0042, 0.0032, 10), closed=True)
    bmesh.ops.recalc_face_normals(bm_fr, faces=bm_fr.faces)
    new_obj("Lampu_Belakang_Frit", bm_fr, "Frit", mirror=True, sharp_angle=55.0)

    # 2C. Deep Watertight Smoked Internal Housing Bucket ("Housing_Gelap" + anti-glare "Gelap" inner C-cavity)
    bm_h = bmesh.new()
    rim_dense = (
        [pt_ws(u, 0.0, inset=0.004) for u in np.linspace(0.0, 1.0, 20)]
        + [pt_ws(1.0, v, inset=0.004) for v in np.linspace(0.14, 0.86, 5)]
        + [pt_ws(u, 1.0, inset=0.004) for u in np.linspace(1.0, 0.0, 20)]
        + [pt_ws(0.0, v, inset=0.004) for v in np.linspace(0.86, 0.14, 5)]
    )
    center_in = np.mean(rim_dense, axis=0) + np.array([-0.032, -0.068, 0.0])

    h_rings = []
    for ds_in, dx_in, shrink in ((0.000, 0.000, 1.00), (-0.018, -0.010, 0.95), (-0.052, -0.025, 0.80), (-0.066, -0.032, 0.35)):
        ring = []
        for p in rim_dense:
            q = center_in * (1.0 - shrink) + (p + np.array([dx_in, ds_in, 0.0])) * shrink
            ring.append(bm_h.verts.new(B(*q)))
        h_rings.append(ring)
    m_r = len(rim_dense)
    for r0, r1 in zip(h_rings, h_rings[1:]):
        for j in range(m_r):
            jn = (j + 1) % m_r
            bm_h.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    v_tcap = bm_h.verts.new(B(*center_in))
    for j in range(m_r):
        jn = (j + 1) % m_r
        bm_h.faces.new((h_rings[-1][j], h_rings[-1][jn], v_tcap))
    bmesh.ops.recalc_face_normals(bm_h, faces=bm_h.faces)
    new_obj("Lampu_Belakang_Housing", bm_h, "Housing_Gelap", mirror=True, sharp_angle=40.0)

    # Deep matte dark smoked optical recess inside the hollow C so the bold red C-blade pops dramatically!
    bm_cav = bmesh.new()
    cav_rows = [
        [bm_cav.verts.new(B(*pt_ws(u, v, inset=0.038))) for v in np.linspace(0.06, 0.94, 7)]
        for u in np.linspace(0.03, 0.96, 16)
    ]
    for r0, r1 in zip(cav_rows, cav_rows[1:]):
        for j in range(len(r0) - 1):
            bm_cav.faces.new((r0[j], r0[j + 1], r1[j + 1], r1[j]))
    bmesh.ops.recalc_face_normals(bm_cav, faces=bm_cav.faces)
    new_obj("Lampu_Belakang_Rongga_Gelap", bm_cav, "Gelap", mirror=True, sharp_angle=45.0)

    # 2D. BOLD, THICK, SCULPTED 3D GLOWING RED C-SHAPED LIGHT GUIDE (LED_Merah) — PURE GR86 ZN8 SIGNATURE!
    # Opens inward cleanly toward the gloss-black trunk garnish bar; NO extra horizontal ladder bars!
    c_uv = [
        (0.04, 0.85),   # Upper inner tip meeting black garnish
        (0.24, 0.86),   # Upper sweeping arm
        (0.50, 0.87),   # Upper arch crest
        (0.74, 0.86),   # Outer upper sweep
        (0.87, 0.82),   # Sharp outer-upper C elbow
        (0.92, 0.68),   # Bold vertical corner spine (upper)
        (0.92, 0.48),   # Bold vertical corner spine (mid)
        (0.90, 0.28),   # Bold vertical corner spine (lower)
        (0.83, 0.16),   # Sharp outer-lower C elbow
        (0.64, 0.14),   # Lower sweeping arm
        (0.38, 0.14),   # Lower mid sweep
        (0.18, 0.15),   # Lower inner sweep
        (0.04, 0.17),   # Lower inner tip opening cleanly toward black garnish
    ]
    c_ctrl_3d = [B(*pt_ws(u, v, inset=0.011)) for u, v in c_uv]
    c_smooth = catmull(c_ctrl_3d, n=5)
    # Sculpted thicker profile around the dramatic outer C-elbow, slightly sleeker at inner tips
    n_c = len(c_smooth)
    c_scales = []
    for i in range(n_c):
        t = i / max(1, n_c - 1)
        sc = 0.82 + 0.30 * math.sin(t * math.pi) ** 0.75
        c_scales.append((sc, sc))

    bm_red = bmesh.new()
    add_tube(bm_red, c_smooth, rounded_rect_2d(0.018, 0.020, 0.0055, seg=3), closed=False, cap=True, scale_list=c_scales)
    bmesh.ops.recalc_face_normals(bm_red, faces=bm_red.faces)
    new_obj("Lampu_Belakang_C_Blade", bm_red, "LED_Merah", mirror=True, sharp_angle=45.0)

    # 2E. Single Slim Recessed Sequential Amber Turn Strip nested neatly inside the hollow center of the C
    bm_amb = bmesh.new()
    amb_pts = [B(*pt_ws(u, 0.56, inset=0.028)) for u in np.linspace(0.10, 0.70, 14)]
    add_tube(bm_amb, amb_pts, rounded_rect_2d(0.0068, 0.0055, 0.0018, seg=2), closed=False, cap=True)
    bmesh.ops.recalc_face_normals(bm_amb, faces=bm_amb.faces)
    new_obj("Lampu_Belakang_Sein", bm_amb, "DRL_Amber", mirror=True, sharp_angle=45.0)

    # 2F. Single Slim Recessed White LED Reverse Bar nested cleanly beneath the turn strip inside the C
    bm_rev = bmesh.new()
    rev_pts = [B(*pt_ws(u, 0.37, inset=0.029)) for u in np.linspace(0.08, 0.44, 10)]
    add_tube(bm_rev, rev_pts, rounded_rect_2d(0.0072, 0.0058, 0.0018, seg=2), closed=False, cap=True)
    bmesh.ops.recalc_face_normals(bm_rev, faces=bm_rev.faces)
    new_obj("Lampu_Belakang_Mundur", bm_rev, "LED_Putih", mirror=True, sharp_angle=45.0)


# ================================================================ 3. ENTRY POINT
def semua():
    _build_headlights()
    _build_taillights()
