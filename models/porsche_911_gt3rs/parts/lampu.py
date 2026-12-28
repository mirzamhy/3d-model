"""Multi-Layer Transparent Enclosures & Internal PDLS+ Optics for Porsche 911 GT3 RS (992) Weissach Edition:
- Iconic Tilted Oval 992 Frog-Eye PDLS+ Matrix LED Headlights (Lampu_Depan, mirrored):
  Conformed 100% flush onto the KAPM frog-eye fender barrel matching HEADLAMP_SPEC, with gloss-black outer bezel & frit,
  deep stepped smoked optical bucket, central circular bi-LED Matrix projector (metallic shroud, domed glass eyeball,
  glowing white LED core), 4 signature Porsche floating quad-point LED DRL cubes/dashes at 45/135/225/315 deg,
  and flush domed convex polycarbonate outer lens.
- Front Bumper Horizontal LED DRL / Turn-Signal Bars (Lampu_DRL_Depan, mirrored):
  Crisp slim horizontal light units tucked right above the outer front intakes conformed to DEPAN_M.
- Full-Width 992 Smoked LED Rear Light Bar (Lampu_Belakang):
  Continuous gloss-black recessed channel wrapping edge-to-edge across BELAKANG_M & forward onto SISI (s=3.165),
  razor-sharp 8 mm full-width upper glowing LED light blade (LED_Lightbar), outer smoked double-blade taillight
  clusters with vertical micro-fin optical baffles & inner red accents, sealed by a continuous wrap-around smoked lens.
"""
import math
import bmesh
import numpy as np
from mathutils import Vector

from .bodi import FENDER_TOP_M
from .common import (
    B,
    add_box,
    add_cyl,
    add_tube,
    catmull,
    ellipse_2d,
    mulus,
    new_obj,
    rounded_rect_2d,
)
from .geometri import (
    BELAKANG_M,
    DEPAN_M,
    HEADLAMP_SPEC,
    KAPM,
    SISI,
    TAILLAMP_SPEC,
    loft,
    putar,
)


def _scalar(val):
    return float(np.asarray(val, float).ravel()[0])


# ================================================================ 1. 992 FROG-EYE PDLS+ MATRIX LED HEADLIGHTS
def _headlamp_eval_factory():
    """Exact conformal frog-eye oval surface on FENDER_TOP_M matching bodi._headlamp_ellipse_xs with ZERO perimeter gap
    and ZERO pinched corner artifact!
    """
    hl = HEADLAMP_SPEC
    xc = hl["x_center"]                                          # 0.728
    sc = hl["s_center"]                                          # -0.578
    rx = hl["rx"]                                                # 0.118
    # Exact identical smooth ellipse to bodi._headlamp_ellipse_xs() — single C-inf smooth rs all 360 deg!
    rs = hl["ry"] * math.cos(math.radians(hl["tilt_deg"])) * 0.96
    yaw = math.radians(hl["yaw_out_deg"] * 0.45)
    cy, sy = math.cos(yaw), math.sin(yaw)

    def xs_oval(rn, theta):
        lx = rx * rn * math.cos(theta)
        ls = rs * rn * math.sin(theta)
        x = xc + lx * cy - ls * sy
        s = sc + lx * sy + ls * cy
        return float(x), float(s)

    def surf_pt_n(x, s):
        z0 = _scalar(FENDER_TOP_M.f([[x, s]]))
        n = FENDER_TOP_M.n([[x, s]])[0]
        return np.array([x, s, z0], float), np.array(n, float)

    def dome_pt(rn, theta, extra_n=0.0):
        """Smoothly ellipsoidal convex 992 frog-eye clear dome, 100% flush with gloss-black bezel at rn=0.992."""
        x, s = xs_oval(rn, theta)
        p0, n0 = surf_pt_n(x, s)
        rn_c = min(max(rn, 0.0), 1.0)
        # Pure smooth symmetric ellipsoidal cosine dome (zero C1 crease, zero pinched corner!)
        dome = 0.022 * (math.cos(rn_c * math.pi * 0.5) ** 1.12)
        return p0 + n0 * (dome + extra_n)

    return xs_oval, surf_pt_n, dome_pt


def _build_headlights():
    """Build Iconic Porsche 992 Frog-Eye PDLS+ Smoked-Black Matrix LED Headlights (Lampu_Depan, mirrored)."""
    xs_oval, surf_pt_n, dome_pt = _headlamp_eval_factory()

    n_th = 64
    thetas = np.linspace(0.0, math.tau, n_th, endpoint=False)

    # 1A. Flush Gloss-Black Oval Outer Trim Bezel (Cat_Hitam) seated 100% flush inside Alis_Lampu_Depan (scale=0.988..1.005)!
    bezel_prof = [
        (1.012, -0.0045),   # Tucks cleanly inside Alis_Lampu_Depan rolled fender collar
        (1.002, +0.0012),   # Flush outer lip matching fender line
        (0.986, +0.0024),   # Crisp sleek gloss-black outer bezel crown
        (0.958, +0.0016),   # Inner glass landing shelf (100% flush with Lensa_Bening outer edge!)
        (0.935, -0.0085),   # Steep glossy black inner chamfer wall
        (0.918, -0.0240),   # Deep inner gloss-black surround step
    ]
    bm_bez = bmesh.new()
    bez_rings = []
    for rn, dn in bezel_prof:
        ring = []
        for th in thetas:
            x, s = xs_oval(rn, th)
            p0, n0 = surf_pt_n(x, s)
            p = p0 + n0 * dn
            ring.append(bm_bez.verts.new(B(*p)))
        bez_rings.append(ring)
    for r0, r1 in zip(bez_rings, bez_rings[1:]):
        for j in range(n_th):
            jn = (j + 1) % n_th
            bm_bez.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bmesh.ops.recalc_face_normals(bm_bez, faces=bm_bez.faces)
    new_obj("Lampu_Depan_Bezel", bm_bez, "Cat_Hitam", mirror=True, sharp_angle=44.0)

    # Sleek gloss-black perimeter ceramic frit band cleanly under the outer glass perimeter
    bm_frit = bmesh.new()
    frit_pts = [B(*dome_pt(0.970, th, extra_n=-0.0012)) for th in thetas]
    add_tube(bm_frit, frit_pts, ellipse_2d(0.0048, 0.0026, 10), closed=True)
    bmesh.ops.recalc_face_normals(bm_frit, faces=bm_frit.faces)
    new_obj("Lampu_Depan_Frit", bm_frit, "Frit", mirror=True, sharp_angle=52.0)

    # 1B. DEEP SMOKED-BLACK SCULPTED INTERNAL OPTICAL BUCKET (Cat_Hitam + Housing_Gelap + Gelap)
    # Recessed strictly along FENDER_TOP_M inward normal (-n0) so it nests 100% cleanly inside Kantong_Lampu_Depan!
    xc = HEADLAMP_SPEC["x_center"]
    sc = HEADLAMP_SPEC["s_center"]
    p_ctr0, n_ctr0 = surf_pt_n(xc, sc)

    # Outer glossy black stepped internal architectural shroud (Cat_Hitam)
    bm_trim = bmesh.new()
    trim_steps = [
        (0.922, -0.020),
        (0.892, -0.030),
        (0.862, -0.032),   # Crisp gloss-black architectural shelf 1
        (0.848, -0.048),
    ]
    t_rings = []
    for rn, dn in trim_steps:
        ring = []
        for th in thetas:
            x, s = xs_oval(rn, th)
            p0, n0 = surf_pt_n(x, s)
            ring.append(bm_trim.verts.new(B(*(p0 + n0 * dn))))
        t_rings.append(ring)
    for r0, r1 in zip(t_rings, t_rings[1:]):
        for j in range(n_th):
            jn = (j + 1) % n_th
            bm_trim.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bmesh.ops.recalc_face_normals(bm_trim, faces=bm_trim.faces)
    new_obj("Lampu_Depan_Inner_Trim", bm_trim, "Cat_Hitam", mirror=True, sharp_angle=38.0)

    # Mid deep satin-black stepped smoked optical bucket (Housing_Gelap)
    bm_hs = bmesh.new()
    bucket_steps = [
        (0.852, -0.046),
        (0.818, -0.050),   # Crisp satin-black optical ledge 2
        (0.805, -0.068),
        (0.755, -0.072),   # Deep architectural baffle shelf 3
        (0.735, -0.088),
    ]
    h_rings = []
    for rn, dn in bucket_steps:
        ring = []
        for th in thetas:
            x, s = xs_oval(rn, th)
            p0, n0 = surf_pt_n(x, s)
            ring.append(bm_hs.verts.new(B(*(p0 + n0 * dn))))
        h_rings.append(ring)
    for r0, r1 in zip(h_rings, h_rings[1:]):
        for j in range(n_th):
            jn = (j + 1) % n_th
            bm_hs.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bmesh.ops.recalc_face_normals(bm_hs, faces=bm_hs.faces)
    new_obj("Lampu_Depan_Housing", bm_hs, "Housing_Gelap", mirror=True, sharp_angle=38.0)

    # Crisp sculpted dark-metallic stepped internal elliptical accent rings (Alumunium_Anodized)
    bm_meta = bmesh.new()
    for rn_m, dn_m, rw_m in ((0.860, -0.031, 0.0028), (0.812, -0.049, 0.0024)):
        pts_m = [B(*(surf_pt_n(*xs_oval(rn_m, th))[0] + surf_pt_n(*xs_oval(rn_m, th))[1] * dn_m)) for th in thetas]
        add_tube(bm_meta, pts_m, rounded_rect_2d(rw_m, rw_m * 1.4, rw_m * 0.28, seg=2), closed=True)

    # Pitch-black matte sealed rear light-trap cup (Gelap — kills grey studio reflection washout!)
    bm_cup = bmesh.new()
    cup_rings = []
    for rn, dn in ((0.745, -0.086), (0.580, -0.094), (0.260, -0.098)):
        ring = []
        for th in thetas:
            x, s = xs_oval(rn, th)
            p0, n0 = surf_pt_n(x, s)
            ring.append(bm_cup.verts.new(B(*(p0 + n0 * dn))))
        cup_rings.append(ring)
    for r0, r1 in zip(cup_rings, cup_rings[1:]):
        for j in range(n_th):
            jn = (j + 1) % n_th
            bm_cup.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    v_cap = bm_cup.verts.new(B(*(p_ctr0 - n_ctr0 * 0.100)))
    for j in range(n_th):
        jn = (j + 1) % n_th
        bm_cup.faces.new((cup_rings[-1][j], cup_rings[-1][jn], v_cap))
    bmesh.ops.recalc_face_normals(bm_cup, faces=bm_cup.faces)
    new_obj("Lampu_Depan_Rongga", bm_cup, "Gelap", mirror=True, sharp_angle=48.0)

    # 1C. SHARP CENTRAL CIRCULAR DARK-SHROUDED BI-LED MATRIX PROJECTOR LENS
    # Centered cleanly on the FENDER_TOP_M optical axis, recessed -44 mm deep (66 mm clear below domed glass apex!),
    # aimed forward (+Y) & gently upward (+Z) so it reads bold, dark & crisp from straight-front AND 3/4 views!
    aim_b = Vector((0.06, 0.89, 0.45)).normalized()
    proj_ws = p_ctr0 - n_ctr0 * 0.044
    c_proj = B(*proj_ws)

    bm_shroud = bmesh.new()
    bm_chrome = bmesh.new()
    bm_eye = bmesh.new()
    bm_bore = bmesh.new()
    bm_led = bmesh.new()
    bm_stan = bmesh.new()

    r_sh = 0.043
    r_ln = 0.029

    # Sculpted deep gloss-black stepped circular projector shroud (Cat_Hitam)
    shroud_prof = [
        (-0.048, r_sh * 0.94),
        (-0.040, r_sh * 1.04),
        (-0.012, r_sh * 1.05),
        (-0.002, r_sh * 0.99),
        (+0.004, r_sh * 0.89),
        (+0.002, r_ln * 1.18),
        (-0.006, r_ln * 1.06),
        (-0.022, r_ln * 1.00),
    ]
    putar(bm_shroud, c_proj, aim_b, shroud_prof, seg=40, tutup=False)

    # Stepped dark-anodized machined outer projector flange ring (Alumunium_Anodized)
    ano_prof = [
        (-0.014, r_sh * 1.05),
        (-0.003, r_sh * 1.10),
        (+0.001, r_sh * 1.04),
        (-0.003, r_sh * 0.99),
    ]
    putar(bm_meta, c_proj, aim_b, ano_prof, seg=40, tutup=False)

    # Razor-thin precision dark-chrome inner iris glint ring around the circular glass lens (Krom_Gelap)
    ring_prof = [
        (-0.004, r_ln * 1.06),
        (+0.002, r_ln * 1.13),
        (+0.003, r_ln * 1.05),
        (-0.004, r_ln * 0.99),
    ]
    putar(bm_chrome, c_proj, aim_b, ring_prof, seg=40, tutup=False)

    # Deep pitch-black optical projector barrel & dark rear chamber behind eyeball lens (Gelap — rich dark smoked lens!)
    add_cyl(bm_bore, c_proj - aim_b * 0.056, c_proj - aim_b * 0.005, r_ln * 0.98, seg=32)
    # Subtle tiny recessed dark-chrome inner lens iris micro-collar deep inside the smoked eyeball
    iris_prof = [
        (-0.016, r_ln * 0.56),
        (-0.012, r_ln * 0.62),
        (-0.011, r_ln * 0.48),
        (-0.016, r_ln * 0.44),
    ]
    putar(bm_chrome, c_proj, aim_b, iris_prof, seg=28, tutup=False)

    # Dark smoked convex domed circular glass bi-LED projector lens (Lensa_Asap — sleek Porsche PDLS+ dark eyeball!)
    dome_prof = []
    for k in range(13):
        ang = k * (math.pi * 0.48) / 12
        z_d = -0.004 + math.sin(ang) * (r_ln * 0.64)
        r_d = math.cos(ang) * r_ln
        dome_prof.append((z_d, max(r_d, 0.0005)))
    putar(bm_eye, c_proj, aim_b, dome_prof, seg=36, tutup=True)

    # Subtle secondary upper & lower Matrix LED dark-shrouded optical modules flanking projector (07_front_crop.png!)
    n_ctr_b = Vector((float(n_ctr0[0]), float(-n_ctr0[1]), float(n_ctr0[2]))).normalized()
    u_dom = n_ctr_b.cross(Vector((0.0, 1.0, 0.0))).normalized()
    if u_dom.x < 0:
        u_dom = -u_dom
    v_dom = u_dom.cross(n_ctr_b).normalized()
    if v_dom.y < 0:
        v_dom = -v_dom  # +v_dom points forward/down along dome slope, -v_dom points rearward/up

    for sign_v in (-1.0, 1.0):
        p_mod = c_proj + v_dom * (sign_v * 0.062) - n_ctr_b * 0.010
        for s_l, t_w, h_d, target_bm in (
            (0.022, 0.014, 0.012, bm_shroud),
            (0.016, 0.009, 0.014, bm_meta),
        ):
            pts_mod = [
                p_mod + u_dom * sx + v_dom * sy + n_ctr_b * sz
                for sx, sy, sz in (
                    (-s_l, -t_w, -h_d), (+s_l, -t_w, -h_d), (+s_l, +t_w, -h_d), (-s_l, +t_w, -h_d),
                    (-s_l * 0.88, -t_w * 0.88, +h_d * 0.35), (+s_l * 0.88, -t_w * 0.88, +h_d * 0.35),
                    (+s_l * 0.88, +t_w * 0.88, +h_d * 0.35), (-s_l * 0.88, +t_w * 0.88, +h_d * 0.35),
                )
            ]
            vs_m = [target_bm.verts.new(p) for p in pts_mod]
            for fi in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
                target_bm.faces.new([vs_m[k] for k in fi])

    # 1D. 4 SLEEK CRISP FLOATING PORSCHE QUAD-POINT LED DRL DASHES (45, 135, 225, 315 deg around projector!)
    # Anchored strictly on the dome-parallel recessed plane (dn = -0.036 -> guaranteed >= 42 mm clear below Lensa_Bening!)
    for deg in (45.0, 135.0, 225.0, 315.0):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        # Position on the recessed plane parallel to FENDER_TOP_M dome so all 4 points sit cleanly inside bucket
        p_cube = B(*(p_ctr0 - n_ctr0 * 0.036)) + u_dom * (ca * 0.058) + v_dom * (sa * 0.066)

        # Radial dash orientation projected cleanly perpendicular to forward aim_b
        rad_raw = u_dom * ca + v_dom * sa
        rad_dir = (rad_raw - aim_b * rad_raw.dot(aim_b)).normalized()
        tan_dir = aim_b.cross(rad_dir).normalized()

        # Sleek crisp floating Porsche PDLS+ DRL dash (18 mm radial x 5.2 mm wide x 6.4 mm deep)
        r_hl, t_hw, d_hd = 0.0092, 0.0026, 0.0032
        corners_local = [
            (-r_hl, -t_hw, -d_hd), (+r_hl, -t_hw, -d_hd), (+r_hl, +t_hw, -d_hd), (-r_hl, +t_hw, -d_hd),
            (-r_hl * 0.90, -t_hw * 0.86, +d_hd), (+r_hl * 0.90, -t_hw * 0.86, +d_hd),
            (+r_hl * 0.90, +t_hw * 0.86, +d_hd), (-r_hl * 0.90, +t_hw * 0.86, +d_hd),
        ]
        vs_c = [bm_led.verts.new(p_cube + rad_dir * lr + tan_dir * lt + aim_b * ld) for lr, lt, ld in corners_local]
        for face_idx in (
            (0, 3, 2, 1), (4, 5, 6, 7),
            (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
        ):
            bm_led.faces.new([vs_c[k] for k in face_idx])

        # Sleek gloss-black precision optical collar shrouding rear/sides of each LED dash (focuses light cleanly forward!)
        collar_local = [
            (-r_hl * 1.18, -t_hw * 1.48, -d_hd * 1.75), (+r_hl * 1.18, -t_hw * 1.48, -d_hd * 1.75),
            (+r_hl * 1.18, +t_hw * 1.48, -d_hd * 1.75), (-r_hl * 1.18, +t_hw * 1.48, -d_hd * 1.75),
            (-r_hl * 1.10, -t_hw * 1.32, +d_hd * 0.35), (+r_hl * 1.10, -t_hw * 1.32, +d_hd * 0.35),
            (+r_hl * 1.10, +t_hw * 1.32, +d_hd * 0.35), (-r_hl * 1.10, +t_hw * 1.32, +d_hd * 0.35),
        ]
        vs_cl = [bm_shroud.verts.new(p_cube + rad_dir * lr + tan_dir * lt + aim_b * ld) for lr, lt, ld in collar_local]
        for face_idx in (
            (0, 3, 2, 1), (4, 5, 6, 7),
            (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
        ):
            bm_shroud.faces.new([vs_cl[k] for k in face_idx])

        # Slim dark floating support stanchion anchoring collar smoothly back into bucket wall
        p_stalk_in = p_cube - aim_b * 0.006
        p_stalk_out = p_cube + rad_raw.normalized() * 0.028 - n_ctr_b * 0.018
        add_tube(
            bm_stan,
            [p_stalk_in, p_stalk_out],
            rounded_rect_2d(0.0085, 0.0060, 0.0018, seg=2),
            closed=False,
            cap=True,
            up_hint=n_ctr_b,
        )

    for bm_tmp, nm_tmp, mat_tmp in (
        (bm_shroud, "Lampu_Depan_Shroud", "Cat_Hitam"),
        (bm_meta, "Lampu_Depan_Stepped_Rings", "Alumunium_Anodized"),
        (bm_chrome, "Lampu_Depan_Reflektor", "Krom_Gelap"),
        (bm_bore, "Lampu_Depan_Proyektor_Bore", "Gelap"),
        (bm_stan, "Lampu_Depan_Stanchions", "Housing_Gelap"),
        (bm_led, "Lampu_Depan_LED_Putih", "LED_Putih"),
        (bm_eye, "Lampu_Depan_Proyektor_Lensa", "Lensa_Asap"),
    ):
        bmesh.ops.recalc_face_normals(bm_tmp, faces=bm_tmp.faces)
        new_obj(nm_tmp, bm_tmp, mat_tmp, mirror=True, sharp_angle=42.0)

    # 1E. Smoothly Ellipsoidal Flush Clear Polycarbonate Outer Dome (Lensa_Bening, 100% flush with Cat_Hitam bezel!)
    bm_lens = bmesh.new()
    r_levels = [0.10, 0.24, 0.38, 0.52, 0.65, 0.77, 0.87, 0.94, 0.988]
    v_center = bm_lens.verts.new(B(*dome_pt(0.0, 0.0, extra_n=0.0018)))
    l_rings = []
    for rn in r_levels:
        l_rings.append([bm_lens.verts.new(B(*dome_pt(rn, th, extra_n=0.0018))) for th in thetas])
    for j in range(n_th):
        jn = (j + 1) % n_th
        bm_lens.faces.new((v_center, l_rings[0][j], l_rings[0][jn]))
    for r0, r1 in zip(l_rings, l_rings[1:]):
        for j in range(n_th):
            jn = (j + 1) % n_th
            bm_lens.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    bmesh.ops.recalc_face_normals(bm_lens, faces=bm_lens.faces)
    new_obj("Lampu_Depan_Lensa", bm_lens, "Lensa_Bening", mirror=True, sharp_angle=60.0)


# ================================================================ 2. FRONT BUMPER HORIZONTAL LED DRL / TURN BARS
def _build_front_bumper_drl():
    """Build sleeker recessed horizontal LED DRL / turn-signal units tucked inside dark trim bezel above outer front intakes."""
    xs = np.linspace(0.496, 0.742, 16)
    z_mid = 0.405
    h_half = 0.0072  # Sleek 14.4 mm total height matching muka_buntut.py's slim bezel cutout (0.397..0.413)

    # 2A. Deep gloss-black recessed housing trough (Cat_Hitam)
    bm_h = bmesh.new()
    prof_h = [
        (0.004, -h_half),
        (0.024, -h_half * 0.85),
        (0.024, +h_half * 0.85),
        (0.004, +h_half),
    ]
    r_h = [[bm_h.verts.new(B(x, _scalar(DEPAN_M.f([[x, z_mid + pz]])) + ds, z_mid + pz)) for ds, pz in prof_h] for x in xs]
    for r0, r1 in zip(r_h, r_h[1:]):
        for j in range(4):
            jn = (j + 1) % 4
            bm_h.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm_h.faces.new(r_h[0][::-1])
    bm_h.faces.new(r_h[-1])
    bmesh.ops.recalc_face_normals(bm_h, faces=bm_h.faces)
    new_obj("Lampu_DRL_Depan_Housing", bm_h, "Cat_Hitam", mirror=True, sharp_angle=38.0)

    # 2B. Sleek slim glowing horizontal white LED light-guide blade (LED_Putih) + crisp outer amber turn accent
    bm_w = bmesh.new()
    pts_w = [B(x, _scalar(DEPAN_M.f([[x, z_mid]])) + 0.0115, z_mid) for x in np.linspace(0.502, 0.715, 14)]
    add_tube(bm_w, pts_w, rounded_rect_2d(0.0045, 0.0042, 0.0014, seg=2), closed=False, cap=True)
    bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces)
    new_obj("Lampu_DRL_Depan_LED", bm_w, "LED_Putih", mirror=True, sharp_angle=45.0)

    bm_a = bmesh.new()
    pts_a = [B(x, _scalar(DEPAN_M.f([[x, z_mid]])) + 0.0120, z_mid) for x in np.linspace(0.719, 0.738, 4)]
    add_tube(bm_a, pts_a, rounded_rect_2d(0.0040, 0.0040, 0.0012, seg=2), closed=False, cap=True)
    bmesh.ops.recalc_face_normals(bm_a, faces=bm_a.faces)
    new_obj("Lampu_DRL_Depan_Sein", bm_a, "LED_Amber", mirror=True, sharp_angle=45.0)

    # 2C. Slightly recessed smoked outer lens strip (Lensa_Asap) sitting cleanly inside the dark Cat_Hitam bezel!
    lens_rows = []
    for x in xs:
        row = []
        for pz in np.linspace(-h_half, h_half, 5):
            z = z_mid + pz
            # Slightly recessed (+0.0038 .. +0.0022) inside DEPAN_M so it reads sleek & recessed like 02_front34 & 07_front!
            recess = 0.0040 - 0.0016 * math.cos((pz / h_half) * math.pi * 0.5)
            s = _scalar(DEPAN_M.f([[x, z]])) + recess
            row.append((float(x), float(s), float(z)))
        lens_rows.append(row)
    loft("Lampu_DRL_Depan_Lensa", lens_rows, "Lensa_Asap", cermin=True, sudut=50.0, tebal=0.0)


# ================================================================ 3. FULL-WIDTH 992 SMOKED LED REAR LIGHT BAR
def _solve_belakang_sisi_z(z):
    xs = np.linspace(0.78, 0.95, 260)
    zz = np.full_like(xs, float(z))
    ss = BELAKANG_M.f(np.c_[xs, zz])
    xs_s = SISI.f(np.c_[ss, zz])
    i = int(np.argmin(np.abs(xs - xs_s)))
    return float(xs[i]), float(ss[i])


def _make_rear_lightbar_evaluator():
    """Return evaluator (pt_ws(u, v, depth_in), z_bounds(u)) parameterized continuously from:
      u = -1.0 (left outer spear at s=3.165 on SISI)
      -> u = -0.84 (left rear corner)
      -> u =  0.00 (rear tail center x=0 on BELAKANG_M)
      -> u = +0.84 (right rear corner)
      -> u = +1.00 (right outer spear at s=3.165 on SISI)
    Depth_in = 0.0 sits 100% FLUSH with the unrecessed outer Shark Blue bumper skin!
    """
    zs_c = np.linspace(0.735, 0.835, 11)
    c_xs, c_ss = [], []
    for z in zs_c:
        xc, sc = _solve_belakang_sisi_z(z)
        c_xs.append(xc)
        c_ss.append(sc)
    c_xs = np.array(c_xs)
    c_ss = np.array(c_ss)

    s_front_tip = TAILLAMP_SPEC["s_wrap_front"] - 0.002  # 3.163 — tucks 2 mm behind Bodi_Samping front wrap notch!
    u_rear_end = 0.76
    u_corner_end = 0.89

    def z_bounds(u):
        au = abs(u)
        # Center channel (|x| <= 0.44 -> au <= 0.40): z = 0.7665..0.8235
        # Outer smoked clusters (au >= 0.46): full notch height 0.7405..0.8255 all the way to s=3.163 (ZERO dark gap!)
        w_outer = mulus((au - 0.39) / 0.08)
        z_lo = (
            (TAILLAMP_SPEC["z_bar_low"] - 0.0015) * (1.0 - w_outer)
            + (TAILLAMP_SPEC["z_outer_low"] - 0.0015) * w_outer
        )
        z_hi = (
            (TAILLAMP_SPEC["z_bar_high"] + 0.0015) * (1.0 - w_outer)
            + (TAILLAMP_SPEC["z_outer_high"] + 0.0015) * w_outer
        )
        return float(z_lo), float(z_hi)

    def _half_surface_pt(au, z, flush_outer=True):
        """Evaluate right-side (x >= 0) working-space (x, s) and outward horizontal normal (nx, ns) at (au, z)."""
        xc = float(np.interp(z, zs_c, c_xs))
        sc = float(np.interp(z, zs_c, c_ss))
        # Match muka_buntut.py's lush rounded rear bumper corner radius (c_inset=0.032, s_offset=0.036)!
        x_a = xc - 0.032
        s_b = sc - 0.036

        # Restore BELAKANG_M's built-in -14 mm channel recess when computing flush outer lens skin!
        recess_comp = 0.0135 * mulus((z - 0.742) / 0.016) * mulus((0.834 - z) / 0.016) if flush_outer else 0.0

        if au <= u_rear_end:
            x = (au / u_rear_end) * x_a
            s = _scalar(BELAKANG_M.f([[x, z]])) + recess_comp
            dsdx = (_scalar(BELAKANG_M.f([[x + 0.003, z]])) - _scalar(BELAKANG_M.f([[max(0.0, x - 0.003), z]]))) / (0.003 + min(x, 0.003))
            # Outward normal perpendicular to tangent (1, dsdx): (-dsdx, 1)
            n = np.array([-dsdx, 1.0], float)
            n /= np.linalg.norm(n)
            return x, s, float(n[0]), float(n[1])
        elif au >= u_corner_end:
            t = (au - u_corner_end) / (1.0 - u_corner_end)
            s = s_b * (1.0 - t) + s_front_tip * t
            x = _scalar(SISI.f([[s, z]]))
            dxds = (_scalar(SISI.f([[s + 0.003, z]])) - _scalar(SISI.f([[s - 0.003, z]]))) / 0.006
            # Outward normal perpendicular to tangent (dxds, 1): (1, -dxds)
            n = np.array([1.0, -dxds], float)
            n /= np.linalg.norm(n)
            return x, s, float(n[0]), float(n[1])
        else:
            t = (au - u_rear_end) / (u_corner_end - u_rear_end)
            s_a = _scalar(BELAKANG_M.f([[x_a, z]])) + recess_comp
            x_b = _scalar(SISI.f([[s_b, z]]))
            dsdx = (_scalar(BELAKANG_M.f([[x_a + 0.003, z]])) - _scalar(BELAKANG_M.f([[x_a - 0.003, z]]))) / 0.006
            ta = np.array([1.0, dsdx], float)
            ta /= np.linalg.norm(ta)
            dxds = (_scalar(SISI.f([[s_b + 0.003, z]])) - _scalar(SISI.f([[s_b - 0.003, z]]))) / 0.006
            tb = np.array([-dxds, -1.0], float)
            tb /= np.linalg.norm(tb)
            p0, p1 = np.array([x_a, s_a]), np.array([x_b, s_b])
            ch = float(np.linalg.norm(p1 - p0))
            m0, m1 = ta * (ch * 0.92), tb * (ch * 0.92)
            h00 = 2 * t ** 3 - 3 * t ** 2 + 1
            h10 = t ** 3 - 2 * t ** 2 + t
            h01 = -2 * t ** 3 + 3 * t ** 2
            h11 = t ** 3 - t ** 2
            xy = h00 * p0 + h10 * m0 + h01 * p1 + h11 * m1
            # Derivative tangent for exact corner normal
            dh00 = 6 * t ** 2 - 6 * t
            dh10 = 3 * t ** 2 - 4 * t + 1
            dh01 = -6 * t ** 2 + 6 * t
            dh11 = 3 * t ** 2 - 2 * t
            tang = dh00 * p0 + dh10 * m0 + dh01 * p1 + dh11 * m1
            n = np.array([-tang[1], tang[0]], float)
            if n[0] + n[1] < 0:
                n = -n
            n /= (np.linalg.norm(n) + 1e-9)
            return float(xy[0]), float(xy[1]), float(n[0]), float(n[1])

    def pt_at_z(u, z, depth_in=0.0):
        sgn = -1.0 if u < 0.0 else 1.0
        x, s, nx, ns = _half_surface_pt(abs(u), z, flush_outer=True)
        return np.array([sgn * (x - nx * depth_in), s - ns * depth_in, float(z)], float)

    def pt_uv(u, v, depth_in=0.0):
        z_lo, z_hi = z_bounds(u)
        z = z_lo * (1.0 - v) + z_hi * v
        return pt_at_z(u, z, depth_in=depth_in)

    return pt_uv, pt_at_z, z_bounds


def _build_rear_lightbar():
    """Build Full-Width 992 Smoked LED Rear Light Bar, Outer Double-Blade Clusters & Micro-Fin Baffles."""
    pt_uv, pt_at_z, z_bounds = _make_rear_lightbar_evaluator()

    # Dense symmetric u-grid with higher resolution across the step transition (au=0.38..0.50) and rear corners!
    u_pos = np.unique(np.concatenate([
        np.linspace(0.00, 0.36, 12),
        np.linspace(0.36, 0.50, 10),
        np.linspace(0.50, 0.78, 12),
        np.linspace(0.78, 0.90, 10),
        np.linspace(0.90, 1.00, 7),
    ]))
    us_full = np.concatenate([-u_pos[:0:-1], u_pos])

    # 3A. Continuous Gloss-Black Recessed Channel Backing (Cat_Hitam) across full width
    # Cleanly supports Emblem_Porsche_Belakang (BELAKANG_M + 0.0028) at depth_in = 0.0140 center,
    # deepening cleanly to depth_in = 0.035 inside outer smoked taillight clusters & sealing tightly against Bumper_Belakang!
    ch_rows = []
    vs_ch = np.linspace(0.0, 1.0, 8)
    for u in us_full:
        au = abs(u)
        w_out = mulus((au - 0.40) / 0.08)
        d_floor = 0.0140 + 0.0215 * w_out
        row = []
        # Profile: tight outer lower/upper lip sealing cleanly behind bumper & Bodi_Samping rolled edges
        for k, v in enumerate(vs_ch):
            d = 0.0012 if (k == 0 or k == len(vs_ch) - 1) else d_floor
            row.append(tuple(pt_uv(u, v, depth_in=d)))
        ch_rows.append(row)
    loft("Lampu_Belakang_Channel", ch_rows, "Cat_Hitam", ujung=(True, True), sudut=38.0, tebal=0.003)

    # Dark anti-glare smoked internal cavity liner inside the outer clusters (|u| >= 0.42, mirrored)
    us_out = np.linspace(0.42, 0.992, 24)
    cav_rows = [[tuple(pt_uv(u, v, depth_in=0.032)) for v in np.linspace(0.04, 0.96, 6)] for u in us_out]
    loft("Lampu_Belakang_Housing_Luar", cav_rows, "Housing_Gelap", cermin=True, sudut=42.0, tebal=0.002)

    # Crisp perimeter black frit seal hugging the entire upper & lower edge of the full-width bar tightly!
    bm_fr = bmesh.new()
    top_edge = [B(*pt_uv(u, 1.0, depth_in=0.0012)) for u in us_full]
    bot_edge = [B(*pt_uv(u, 0.0, depth_in=0.0012)) for u in reversed(us_full)]
    add_tube(bm_fr, top_edge + bot_edge, ellipse_2d(0.0036, 0.0026, 8), closed=True)
    bmesh.ops.recalc_face_normals(bm_fr, faces=bm_fr.faces)
    new_obj("Lampu_Belakang_Frit", bm_fr, "Frit", sharp_angle=52.0)

    # 3B. FULL-WIDTH CRISP UPPER SLIM GLOWING LED LIGHT BLADE (7.4 mm tall at z = 0.809, edge-to-edge!)
    # Matches that signature bright crisp continuous horizontal silver-white/pale-red bar in 03, 05, 06!
    us_blade = np.linspace(-0.992, 0.992, 85)
    bm_bl = bmesh.new()
    bm_bl_ref = bmesh.new()
    pts_top_blade = []
    pts_top_ref = []
    for u in us_blade:
        z_lo, z_hi = z_bounds(u)
        z_b = min(0.809, z_hi - 0.011)
        pts_top_blade.append(B(*pt_at_z(u, z_b, depth_in=0.0052)))
        pts_top_ref.append(B(*pt_at_z(u, z_b, depth_in=0.0110)))
    # Razor-sharp 7.4 mm tall horizontal LED light blade (LED_Lightbar)
    add_tube(bm_bl, pts_top_blade, rounded_rect_2d(0.0062, 0.0074, 0.0020, seg=2), closed=False, cap=True)
    # Metallic backing reflector rail right behind the blade for realistic optical depth
    add_tube(bm_bl_ref, pts_top_ref, rounded_rect_2d(0.0048, 0.0088, 0.0014, seg=2), closed=False, cap=True)

    bmesh.ops.recalc_face_normals(bm_bl, faces=bm_bl.faces)
    bmesh.ops.recalc_face_normals(bm_bl_ref, faces=bm_bl_ref.faces)
    new_obj("Lampu_Belakang_Blade_Atas", bm_bl, "LED_Lightbar", sharp_angle=45.0)
    new_obj("Lampu_Belakang_Reflektor_Atas", bm_bl_ref, "Reflektor", sharp_angle=45.0)

    # 3C. OUTER SMOKED DOUBLE-BLADE TAILLIGHT CLUSTERS (|x| = 0.46..0.89 wrapping onto SISI, mirrored!)
    us_cl = np.linspace(0.425, 0.975, 28)
    bm_low_lb = bmesh.new()
    bm_red = bmesh.new()

    pts_low_lb = []
    pts_low_red = []
    for u in us_cl:
        z_lo, z_hi = z_bounds(u)
        # Sleek lower horizontal LED bar at z=0.762, sweeping gracefully upward into the side spear tip!
        w_tip = mulus((u - 0.88) / 0.10)
        z_l = 0.762 + 0.022 * w_tip
        z_l = max(z_lo + 0.010, min(z_l, z_hi - 0.018))
        pts_low_lb.append(B(*pt_at_z(u, z_l, depth_in=0.0075)))
        pts_low_red.append(B(*pt_at_z(u, z_l + 0.002, depth_in=0.0145)))

    # Crisp outer lower LED light-guide blade (LED_Lightbar) + glowing inner red core (LED_Merah)
    add_tube(bm_low_lb, pts_low_lb, rounded_rect_2d(0.0065, 0.0082, 0.0022, seg=2), closed=False, cap=True)
    add_tube(bm_red, pts_low_red, rounded_rect_2d(0.0055, 0.0075, 0.0020, seg=2), closed=False, cap=True)

    # Subtle recessed 3-segment Porsche red brake-light optical prisms nested between upper & lower blades!
    for u0, u1 in ((0.47, 0.56), (0.60, 0.69), (0.73, 0.82)):
        seg_pts = [B(*pt_at_z(u, 0.785, depth_in=0.021)) for u in np.linspace(u0, u1, 6)]
        add_tube(bm_red, seg_pts, rounded_rect_2d(0.006, 0.009, 0.002, seg=2), closed=False, cap=True)

    bmesh.ops.recalc_face_normals(bm_low_lb, faces=bm_low_lb.faces)
    bmesh.ops.recalc_face_normals(bm_red, faces=bm_red.faces)
    new_obj("Lampu_Belakang_Blade_Bawah", bm_low_lb, "LED_Lightbar", mirror=True, sharp_angle=45.0)
    new_obj("Lampu_Belakang_LED_Merah", bm_red, "LED_Merah", mirror=True, sharp_angle=45.0)

    # 3D. Vertical Micro-Fin Optical Baffles inside Outer Smoked Clusters (14 crisp micro-fins per side, mirrored!)
    bm_fin = bmesh.new()
    for u_f in np.linspace(0.45, 0.93, 14):
        z_lo, z_hi = z_bounds(u_f)
        za = max(0.768, z_lo + 0.014)
        zb = min(0.802, z_hi - 0.014)
        if zb - za < 0.012:
            continue
        p_bot_f = B(*pt_at_z(u_f, za, depth_in=0.011))
        p_top_f = B(*pt_at_z(u_f, zb, depth_in=0.011))
        p_bot_b = B(*pt_at_z(u_f, za, depth_in=0.029))
        p_top_b = B(*pt_at_z(u_f, zb, depth_in=0.029))
        # Extrude thin 2.4 mm optical baffle fin along lateral tangent
        p_ref = B(*pt_at_z(min(0.99, u_f + 0.012), 0.5 * (za + zb), depth_in=0.011))
        t_lat = (p_ref - 0.5 * (p_bot_f + p_top_f)).normalized() * 0.0012
        vf = [bm_fin.verts.new(p + t_lat) for p in (p_bot_f, p_top_f, p_top_b, p_bot_b)]
        vb = [bm_fin.verts.new(p - t_lat) for p in (p_bot_f, p_top_f, p_top_b, p_bot_b)]
        bm_fin.faces.new((vf[0], vf[1], vf[2], vf[3]))
        bm_fin.faces.new((vb[3], vb[2], vb[1], vb[0]))
        for k in range(4):
            kn = (k + 1) % 4
            bm_fin.faces.new((vf[k], vb[k], vb[kn], vf[kn]))
    bmesh.ops.recalc_face_normals(bm_fin, faces=bm_fin.faces)
    new_obj("Lampu_Belakang_Sirip_Optik", bm_fin, "Housing_Gelap", mirror=True, sharp_angle=38.0)

    # 3E. Flush Continuous Wrap-Around Smoked Polycarbonate Outer Lens (Lensa_Asap, single-sided twosided=True!)
    lens_rows = []
    vs_l = np.linspace(0.0, 1.0, 7)
    for u in us_full:
        row = []
        for v in vs_l:
            # Gentle 2.5 mm convex vertical crown across the lens height for crisp studio reflection strip
            crown = -0.0025 * math.sin(v * math.pi)
            row.append(tuple(pt_uv(u, v, depth_in=crown)))
        lens_rows.append(row)
    loft("Lampu_Belakang_Lensa", lens_rows, "Lensa_Asap", sudut=52.0, tebal=0.0)


# ================================================================ 4. ENTRY POINT
def semua():
    _build_headlights()
    _build_front_bumper_drl()
    _build_rear_lightbar()
