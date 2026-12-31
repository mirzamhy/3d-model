"""Class-A primary exterior body panels for Toyota GR86 (ZN8) Custom Widebody.

Panels built strictly on locked master analytical fields (SISI, KAPM, ATAP, BAGASI_M, BELAKANG_M)
with physical shut-line gaps (celah=0.0018), rolled bevel fillets (r=0.0020), inner return flanges
(sisip=0.012), and split custom Class-A normals.
"""
import math
import bmesh
import bpy
import numpy as np
from mathutils import Vector

from . import common, geometri as G
from .common import (
    B, HALF_WB, WB, Z_AS, R_ARCH_F, R_ARCH_R,
    new_obj, add_tube, add_cyl, ellipse_2d, rounded_rect_2d, mulus, clamp,
)
from .geometri import (
    SISI, KAPM, ATAP, BAGASI_M, DEPAN_M, BELAKANG_M, MedanFunc,
    ARCH_F_SZ, ARCH_R_SZ, DOOR_FRONT_SZ, DOOR_REAR_SZ, HOOD_EDGE_XS,
    DLO_DOOR_SZ, DLO_QUARTER_SZ, HEADLAMP_SPEC, TAILLAMP_SPEC,
    z_belt, z_roof_rail, x_roof_rail, headlamp_boundary_curves,
    lembar, loft, cor, bulat, halusi, lingkar, dasar_frame, rangka3, teks3d,
)


# ================================================================ HELPERS
def _scalar(val):
    arr = np.asarray(val, float).ravel()
    return float(arr[0])


def _x_hood_edge(s):
    """Interpolate right-side hood outer seam x(s) for s in [-0.65, 0.475]."""
    pts = HOOD_EDGE_XS[3:]  # (0.575, -0.650) .. (0.720, 0.475)
    ss = [p[1] for p in pts]
    xs = [p[0] for p in pts]
    return float(np.interp(s, ss, xs))


def _s_intersect_depan_sisi(z):
    """Exact intersection s where DEPAN_M meets SISI at height z."""
    s = -0.64
    for _ in range(16):
        x = _scalar(SISI.f([[s, z]]))
        s = _scalar(DEPAN_M.f([[x, z]]))
    return s


def _s_intersect_belakang_sisi(z):
    """Exact intersection s where BELAKANG_M meets SISI at height z."""
    s = 3.18
    for _ in range(16):
        x = _scalar(SISI.f([[s, z]]))
        s = _scalar(BELAKANG_M.f([[x, z]]))
    return s


def _mirror_obj_to_left_only(obj):
    """Mirror a single +X Class-A object to -X only while preserving exact analytical split normals."""
    me = obj.data
    me.calc_loop_triangles()
    # Read per-loop normals BEFORE modifying geometry and key by (poly_index, vertex_index)
    # so reversing face winding in bmesh never causes an off-by-one loop normal shift!
    cn = np.empty(len(me.loops) * 3, float)
    me.corner_normals.foreach_get("vector", cn)
    cn = cn.reshape(-1, 3)

    norm_map = {}
    for p_idx, poly in enumerate(me.polygons):
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            norm_map[(p_idx, vi)] = (-float(cn[li, 0]), float(cn[li, 1]), float(cn[li, 2]))

    bm = bmesh.new()
    bm.from_mesh(me)
    for v in bm.verts:
        v.co.x = -v.co.x
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()

    # Reapply exact mirrored analytical split normals matched by (poly_index, vertex_index)
    new_norms = []
    for p_idx, poly in enumerate(me.polygons):
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            new_norms.append(norm_map.get((p_idx, vi), (0.0, 0.0, 1.0)))
    if len(new_norms) == len(me.loops):
        me.normals_split_custom_set(new_norms)
    me.update()
    return obj


def _build_toyota_emblem(nama, center_xyz, normal_vec, up_vec, width=0.088, height=0.058, depth=0.0045):
    """Sculpted 3D Chrome Toyota Three-Oval Emblem with gloss-black oval backing plate."""
    n = Vector(normal_vec).normalized()
    v_up = (Vector(up_vec) - n * Vector(up_vec).dot(n)).normalized()
    u_rt = v_up.cross(n).normalized()
    X = rangka3(center_xyz, u_rt, v_up, n)

    rx, ry = width * 0.5, height * 0.5

    # Gloss-black recessed oval backing disc
    bm_bg = bmesh.new()
    cor(bm_bg, X, ellipse_2d(rx * 1.02, ry * 1.02, 36), (), t0=-0.0015, t1=depth * 0.32, r0=0.0004, r1=0.0010, n=3)
    new_obj(f"{nama}_Alas", bm_bg, "Cat_Hitam", sharp_angle=45.0)

    # 3D Chrome three-ellipse Toyota logo:
    # 1) Outer horizontal oval ring
    bm_ch = bmesh.new()
    ring_w = min(rx, ry) * 0.165
    cor(
        bm_ch, X,
        ellipse_2d(rx, ry, 36),
        [ellipse_2d(rx - ring_w, ry - ring_w * 0.92, 32)],
        t0=depth * 0.20, t1=depth, r0=0.0004, r1=0.0012, n=3,
    )
    # 2) Inner vertical oval (centered, touching inner top/bottom of outer ring)
    vrx = rx * 0.30
    vry = ry - ring_w * 0.55
    vt = ring_w * 0.88
    cor(
        bm_ch, X,
        ellipse_2d(vrx, vry, 28),
        [ellipse_2d(max(vrx - vt, 0.002), max(vry - vt * 1.15, 0.002), 24)],
        t0=depth * 0.22, t1=depth * 1.04, r0=0.0004, r1=0.0010, n=3,
    )
    # 3) Inner upper horizontal oval (forming the 'T' crown inside the outer ring)
    hrx = rx - ring_w * 0.55
    hry = ry * 0.29
    hy = ry * 0.38
    ht = ring_w * 0.85
    outer_h = [(x, y + hy) for x, y in ellipse_2d(hrx, hry, 28)]
    inner_h = [(x, y + hy) for x, y in ellipse_2d(max(hrx - ht * 1.1, 0.002), max(hry - ht * 0.88, 0.002), 24)]
    cor(bm_ch, X, outer_h, [inner_h], t0=depth * 0.22, t1=depth * 1.06, r0=0.0004, r1=0.0010, n=3)
    new_obj(nama, bm_ch, "Krom", sharp_angle=45.0)


def _hood_vent_poly_right():
    """Rounded trapezoid heat-extractor hood vent opening on +X side in (x, s)."""
    pts = [
        (0.245, -0.215),
        (0.432, -0.185),
        (0.458,  0.075),
        (0.256,  0.068),
    ]
    return bulat(pts, r=0.022, n=5)


# ================================================================ 1. KAP MESIN (HOOD + CARBON HEAT EXTRACTORS)
def kap_mesin():
    # Build full symmetrical hood contour from HOOD_EDGE_XS mirrored across x=0
    right_edge = list(HOOD_EDGE_XS)  # (0.0, -0.785) -> ... -> (0.720, 0.475)
    # Smooth cowl trailing edge curve from +0.720 back across x=0 to -0.720
    rear_cowl = [
        ( 0.720, 0.475),
        ( 0.480, 0.488),
        ( 0.220, 0.494),
        ( 0.000, 0.496),
        (-0.220, 0.494),
        (-0.480, 0.488),
        (-0.720, 0.475),
    ]
    left_edge = [(-x, s) for x, s in reversed(right_edge[1:-1])]

    # Smooth right & left curved nose-to-cowl flanks via halusi
    r_smooth = [tuple(p) for p in halusi(right_edge, 28)]
    l_smooth = [(-x, s) for x, s in reversed(r_smooth[1:-1])]
    c_smooth = [tuple(p) for p in halusi(rear_cowl, 14)][1:-1]
    contour = r_smooth + c_smooth + l_smooth

    # Twin symmetrical heat-extractor carbon hood vent cutouts
    vent_r = _hood_vent_poly_right()
    vent_l = [(-x, s) for x, s in reversed(vent_r)]

    lembar(
        "Kap_Mesin", KAPM, contour,
        lubang=[vent_r, vent_l],
        mat="Cat",
        celah=0.0018, r=0.0020, sisip=0.012, h=0.022,
        cermin=False,
    )

    # Dark recessed backing pan + walls behind each hood vent (cermin=True)
    # Slightly expanded beyond the cutout so walls tuck cleanly under the hood lip
    p_in = np.array(vent_r, float)
    cen = p_in.mean(0)
    p_tray = cen + (p_in - cen) * 1.07

    # Recessed tray floor
    lembar(
        "Kap_Vent_Tray", KAPM, [tuple(p) for p in p_tray],
        mat="Gelap",
        naik=-0.026, r=0.0, celah=0.0, sisip=0.0, h=0.024,
        cermin=True,
    )
    # Perimeter side walls rising from tray floor (-0.026) up under hood lip (-0.003)
    ring_bot = [tuple(KAPM.X([p], -0.026)[0]) for p in p_tray]
    ring_top = [tuple(KAPM.X([p], -0.003)[0]) for p in p_tray]
    loft("Kap_Vent_Dinding", [ring_bot, ring_top], "Gelap", tutup=True, cermin=True, sudut=38.0)

    # Slim flush dry-carbon perimeter bezel around hood vent opening
    p_bez_out = cen + (p_in - cen) * 1.02
    p_bez_in = cen + (p_in - cen) * 0.90
    lembar(
        "Kap_Vent_Bingkai_Carbon", KAPM,
        [tuple(p) for p in p_bez_out],
        lubang=[[tuple(p) for p in reversed(p_bez_in)]],
        mat="Carbon",
        naik=-0.0025, r=0.0012, celah=0.0, sisip=0.006, h=0.018,
        cermin=True, uv=6.0,
    )

    # 4 sculpted angled Carbon louver slats per side inside the cutout
    s_slats = np.linspace(-0.165, 0.032, 4)
    for idx, sc in enumerate(s_slats):
        # Compute local inner/outer x limits matching the angled trapezoid vent edges
        t_s = clamp((sc - (-0.215)) / (0.075 - (-0.215)), 0.0, 1.0)
        x_in = 0.256 + 0.012 * t_s
        x_out = 0.422 + 0.026 * t_s
        chord = 0.044
        thick = 0.0042

        # Build airfoil-like beveled louver blade pitched down at front (-0.017) & flush at rear (-0.002)
        xs_span = np.linspace(x_in, x_out, 10)
        # Closed 8-point cross-section profile along chord (ds, dn)
        prof = [
            (-0.50 * chord, -0.0165),
            (-0.18 * chord, -0.0100 + thick * 0.55),
            ( 0.22 * chord, -0.0045 + thick * 0.55),
            ( 0.50 * chord, -0.0018),
            ( 0.45 * chord, -0.0018 - thick * 0.65),
            ( 0.15 * chord, -0.0060 - thick * 0.60),
            (-0.22 * chord, -0.0120 - thick * 0.50),
            (-0.48 * chord, -0.0178),
        ]
        rings = []
        for x in xs_span:
            ring = []
            # Slight rake matching front edge tilt
            s_rake = (x - x_in) * 0.08
            for ds, dn in prof:
                pt = KAPM.X([[x, sc + s_rake + ds]], dn)[0]
                ring.append(tuple(pt))
            rings.append(ring)
        loft(
            f"Kap_Vent_Sirip_{idx + 1}", rings, "Carbon",
            tutup=True, ujung=(True, True), uv=6.0, cermin=True, sudut=35.0,
        )

    # 3D Chrome Toyota Oval Emblem on front nose hood edge (s = -0.735, x = 0)
    s_emb = -0.735
    p_emb = KAPM.X([[0.0, s_emb]], 0.0005)[0]
    n_emb = KAPM.n([[0.0, s_emb]])[0]
    # Convert working (x, s, z) -> Blender (x, HALF_WB - s, z) and normal (nx, -ns, nz)
    p_bl = B(p_emb[0], p_emb[1], p_emb[2])
    n_bl = Vector((n_emb[0], -n_emb[1], n_emb[2])).normalized()
    # Up along hood surface points rearward (-Y in Blender)
    up_bl = Vector((0.0, -1.0, 0.35)).normalized()
    _build_toyota_emblem("Emblem_Toyota_Depan", p_bl, n_bl, up_bl, width=0.088, height=0.058, depth=0.0042)


# ================================================================ 2. SPATBOR DEPAN + SPATBOR ATAS + VENT & GILL
def _z_fender_top(s):
    """Taut athletic front fender top shoulder curve: matches z_belt(s) behind s=-0.10 and tapers
    sleekly down toward z ~ 0.708 at the headlight outer-rear tip (s = -0.265) so zero overhanging cave forms!
    """
    s_arr = np.asarray(s, float)
    zb = z_belt(s_arr)
    drop = 0.024 * (mulus((-0.08 - s_arr) / 0.22) ** 1.35)
    return zb - drop


def _fender_crown_z(x, s):
    """Smooth analytical crown surface bridging hood seam KAPM(x_hood, s) to SISI(s, _z_fender_top(s))."""
    x = np.asarray(x, float)
    s = np.asarray(s, float)
    pts = HOOD_EDGE_XS[3:]
    x0 = np.interp(s, [p[1] for p in pts], [p[0] for p in pts])
    z0 = KAPM.f(np.c_[x0, s])
    z1 = _z_fender_top(s)
    x1 = SISI.f(np.c_[s, z1])

    span = np.maximum(x1 - x0, 0.045)
    u = np.clip((x - x0) / span, 0.0, 1.0)
    # Sculpted GR86 raised fender shoulder crown peaking subtly over front axle (s ~ 0.0),
    # tapering cleanly to zero near the headlight brow (s < -0.20) for a tight wedge fit!
    hump_s = (0.012 * np.exp(-((s - 0.02) / 0.34) ** 2) + 0.0025) * mulus((s + 0.32) / 0.16)
    crown = hump_s * (np.sin(u * math.pi) ** 1.2)
    return z0 * (1.0 - u) + z1 * u + crown


FENDER_TOP_M = MedanFunc("T", _fender_crown_z)


def _side_gill_poly_sz():
    """Boomerang front fender air-outlet gill cutout behind front wheel arch (s=0.28..0.41, z=0.24..0.56).
    Follows ARCH_F_SZ curvature so there is clean structural fender margin on both front & rear.
    """
    pts = [
        (0.288, 0.555),
        (0.404, 0.548),
        (0.412, 0.425),
        (0.405, 0.315),
        (0.398, 0.245),
        (0.365, 0.245),
        (0.372, 0.315),
        (0.362, 0.405),
        (0.332, 0.482),
    ]
    return bulat(pts, r=0.012, n=4)


def spatbor_depan():
    # Front corner seam matching exact DEPAN_M ∩ SISI intersection (z = 0.120 .. 0.514)
    front_seam = [(_s_intersect_depan_sisi(z), z) for z in np.linspace(0.120, 0.514, 8)]

    # Consume SINGLE SOURCE OF TRUTH headlamp curves from geometri.py so bodi & lampu match to <1mm!
    c_low, c_high = headlamp_boundary_curves()
    x_tip, s_tip, z_tip = float(c_low[-1, 0]), float(c_low[-1, 1]), float(c_low[-1, 2])

    # Extract side-fender segment of c_low (s >= front_seam top s) up to exact (s_tip, z_tip)
    s_front_top = front_seam[-1][0]
    side_hl = [(float(p[1]), float(p[2])) for p in c_low if p[1] > s_front_top + 0.005]
    hl_smooth = [(s_front_top, 0.514)] + side_hl[::3] + [(s_tip, z_tip)]

    # Top beltline behind headlamp tip to top of DOOR_FRONT_SZ
    s_top = np.linspace(s_tip, 0.470, 16)
    top_edge = [(float(s), _scalar(_z_fender_top(s))) for s in s_top]
    top_edge[0] = (s_tip, z_tip)
    top_edge[-1] = DOOR_FRONT_SZ[0]

    # Rear edge along DOOR_FRONT_SZ down to lower rocker sill
    rear_edge = list(DOOR_FRONT_SZ[1:])

    # Lower sill + front wheel arch ARCH_F_SZ (reversed: rear bottom -> top -> front bottom)
    arch_rev = list(reversed(ARCH_F_SZ))  # (0.278, 0.112) -> top -> (-0.278, 0.112)

    contour_fender = front_seam[:-1] + hl_smooth + top_edge[1:] + rear_edge + arch_rev

    gill_hole = _side_gill_poly_sz()

    lembar(
        "Spatbor_Depan", SISI, contour_fender,
        lubang=[gill_hole],
        mat="Cat",
        celah=0.0018, r=0.0020, sisip=0.012, h=0.022,
        cermin=True,
    )

    # --- Side Fender Gill Pocket behind Front Wheel (Gelap recess + Cat_Hitam bezel + 3 Carbon aero strakes) ---
    g_arr = np.array(gill_hole, float)
    g_cen = g_arr.mean(0)
    g_tray = g_cen + (g_arr - g_cen) * 1.09
    lembar(
        "Spatbor_Insang_Kantong", SISI, [tuple(p) for p in g_tray],
        mat="Gelap",
        naik=-0.025, r=0.0, celah=0.0, sisip=0.0, h=0.020,
        cermin=True,
    )
    r_in = [tuple(SISI.X([p], -0.025)[0]) for p in g_tray]
    r_out = [tuple(SISI.X([p], -0.002)[0]) for p in g_tray]
    loft("Spatbor_Insang_Dinding", [r_in, r_out], "Gelap", tutup=True, cermin=True, sudut=38.0)

    # Gloss-black boomerang trim bezel framing the gill opening
    g_bez_out = g_cen + (g_arr - g_cen) * 1.02
    g_bez_in = g_cen + (g_arr - g_cen) * 0.86
    lembar(
        "Spatbor_Insang_Bezel", SISI,
        [tuple(p) for p in g_bez_out],
        lubang=[[tuple(p) for p in reversed(g_bez_in)]],
        mat="Cat_Hitam",
        naik=0.0015, r=0.0014, celah=0.0, sisip=0.007, h=0.016,
        cermin=True,
    )

    # 3 crisp Carbon horizontal aero strake fins inside the fender side gill
    for idx, z_fin in enumerate((0.305, 0.395, 0.482)):
        s_a = 0.368 if z_fin < 0.35 else (0.356 if z_fin < 0.44 else 0.325)
        s_b = 0.404
        # Thin beveled horizontal fin protruding from recessed pocket out flush with SISI
        prof_dn_dz = [
            (-0.022, -0.0030),
            (-0.002, -0.0022),
            ( 0.002,  0.0000),
            (-0.002,  0.0028),
            (-0.022,  0.0032),
        ]
        rings = []
        for s_v in np.linspace(s_a, s_b, 6):
            ring = [tuple(SISI.X([[s_v, z_fin + dz]], dn)[0]) for dn, dz in prof_dn_dz]
            rings.append(ring)
        loft(
            f"Spatbor_Insang_Sirip_{idx + 1}", rings, "Carbon",
            tutup=True, ujung=(True, True), uv=7.0, cermin=True, sudut=35.0,
        )

    # --- Deep Recessed Dark Headlamp Backing (-0.115m behind rim, strictly BEHIND lampu.py's twin projectors & housing!) ---
    hl_back_s = np.linspace(-0.560, -0.270, 10)
    hl_rings = []
    for sv in hl_back_s:
        t = (sv - (-0.560)) / (-0.270 - (-0.560))
        z_lo = 0.520 + 0.155 * (t ** 1.45)
        z_hi = _scalar(_z_fender_top(sv)) - 0.018
        xh = _x_hood_edge(max(sv, -0.65)) - 0.045
        ring = []
        for u in np.linspace(0.0, 1.0, 6):
            zv = z_lo + (z_hi - z_lo) * u
            xs = _scalar(SISI.f([[sv, zv]])) - 0.118
            xv = xs * (1.0 - 0.50 * u) + xh * (0.50 * u)
            ring.append((xv, float(sv + 0.085), float(zv)))
        hl_rings.append(ring)
    loft("Kantong_Lampu_Depan", hl_rings, "Gelap", cermin=True, sudut=45.0)

    # --- Spatbor_Atas: Smooth Transition Bridge between KAPM outer edge & SISI top edge ---
    # Swept leading edge uses the EXACT SAME shared c_high rear-brow segment from geometri.headlamp_boundary_curves()!
    s_main = np.linspace(s_tip, 0.476, 20)
    inner_main = [(_x_hood_edge(s), float(s)) for s in s_main]
    outer_main = [(_scalar(SISI.f([[s, _scalar(_z_fender_top(s))]])), float(s)) for s in s_main]
    outer_main[0] = (x_tip, s_tip)

    # Extract rear upper brow segment from c_high (s >= -0.420 up to exact (x_tip, s_tip))
    brow_pts_3d = [p for p in c_high if p[1] >= -0.421]
    hl_rim_smooth = [(float(p[0]), float(p[1])) for p in brow_pts_3d[::2]]
    if math.hypot(hl_rim_smooth[-1][0] - x_tip, hl_rim_smooth[-1][1] - s_tip) > 0.002:
        hl_rim_smooth.append((x_tip, s_tip))
    inner_ext = [(_x_hood_edge(s), float(s)) for s in np.linspace(hl_rim_smooth[0][1], s_tip, 6)[1:-1]]

    contour_top = [hl_rim_smooth[0]] + inner_ext + inner_main + list(reversed(outer_main)) + list(reversed(hl_rim_smooth[1:-1]))

    # Signature GR86 Upper Fender Top Louver Vent cutout (above front wheel arch, s = -0.10..0.14)
    top_vent_pts = [
        (0.706, -0.098),
        (0.794, -0.088),
        (0.802,  0.135),
        (0.722,  0.132),
    ]
    top_vent = bulat(top_vent_pts, r=0.014, n=4)

    lembar(
        "Spatbor_Atas", FENDER_TOP_M, contour_top,
        lubang=[top_vent],
        mat="Cat",
        celah=0.0010, r=0.0014, sisip=0.009, h=0.018,
        cermin=True,
    )

    # --- Alis_Lampu_Depan: Sculpted Painted Upper-Rear Headlamp Brow Closing the Seam to 0.0 mm! ---
    # Rolls smoothly from Spatbor_Atas leading edge directly onto the EXACT shared c_high 3D rim!
    rim_3d = [tuple(p) for p in brow_pts_3d]
    brow_rings = []
    for k, (xr, sr, zr) in enumerate(rim_3d):
        t = k / max(1, len(rim_3d) - 1)
        s_up = sr + 0.006
        x_up = xr + 0.002 * t
        z_up = _scalar(FENDER_TOP_M.f([[x_up, s_up]])) - 0.0008
        if z_up < zr + 0.0015:
            z_up = zr + 0.0015
        ring = []
        for j, frac in enumerate((0.0, 0.30, 0.62, 0.92, 1.0)):
            ang = frac * math.pi * 0.5
            zv = zr + (z_up - zr) * math.cos(ang)
            sv = s_up + (sr - s_up) * math.sin(ang)
            xv = x_up * (1.0 - frac) + xr * frac
            if j == 4:
                sv += 0.005
                zv -= 0.004
            ring.append((float(xv), float(sv), float(zv)))
        brow_rings.append(ring)
    loft("Alis_Lampu_Depan", brow_rings, "Cat", cermin=True, sudut=58.0)

    # Dark recessed tray + 3 sculpted angled Carbon louver slats in the upper fender vent!
    tv_arr = np.array(top_vent, float)
    tv_cen = tv_arr.mean(0)
    tv_tray = tv_cen + (tv_arr - tv_cen) * 1.09
    lembar(
        "Spatbor_Vent_Tray", FENDER_TOP_M, [tuple(p) for p in tv_tray],
        mat="Gelap",
        naik=-0.022, r=0.0, celah=0.0, sisip=0.0, h=0.018,
        cermin=True,
    )
    tv_bot = [tuple(FENDER_TOP_M.X([p], -0.022)[0]) for p in tv_tray]
    tv_top = [tuple(FENDER_TOP_M.X([p], -0.002)[0]) for p in tv_tray]
    loft("Spatbor_Vent_Dinding", [tv_bot, tv_top], "Gelap", tutup=True, cermin=True, sudut=38.0)

    # Slim Carbon surround frame
    tv_bo = tv_cen + (tv_arr - tv_cen) * 1.03
    tv_bi = tv_cen + (tv_arr - tv_cen) * 0.87
    lembar(
        "Spatbor_Vent_Bingkai", FENDER_TOP_M,
        [tuple(p) for p in tv_bo],
        lubang=[[tuple(p) for p in reversed(tv_bi)]],
        mat="Carbon",
        naik=-0.0015, r=0.0010, celah=0.0, sisip=0.005, h=0.016,
        cermin=True, uv=7.0,
    )

    # 3 sculpted angled Carbon louver slats venting front wheel-well air rearward
    for idx, sc in enumerate(np.linspace(-0.056, 0.088, 3)):
        t_s = clamp((sc + 0.10) / 0.24, 0.0, 1.0)
        x_in = 0.713 + 0.012 * t_s
        x_out = 0.790 + 0.006 * t_s
        chord = 0.042
        thick = 0.0038
        prof = [
            (-0.50 * chord, -0.0145),
            (-0.15 * chord, -0.0085 + thick * 0.55),
            ( 0.25 * chord, -0.0032 + thick * 0.55),
            ( 0.50 * chord, -0.0008),
            ( 0.45 * chord, -0.0008 - thick * 0.65),
            ( 0.12 * chord, -0.0048 - thick * 0.60),
            (-0.22 * chord, -0.0102 - thick * 0.50),
            (-0.48 * chord, -0.0158),
        ]
        rings = []
        for x in np.linspace(x_in, x_out, 8):
            ring = [tuple(FENDER_TOP_M.X([[x, sc + ds]], dn)[0]) for ds, dn in prof]
            rings.append(ring)
        loft(
            f"Spatbor_Vent_Sirip_{idx + 1}", rings, "Carbon",
            tutup=True, ujung=(True, True), uv=7.0, cermin=True, sudut=35.0,
        )


# ================================================================ 3. PINTU (FRAMELESS COUPE DOORS + HANDLES)
def pintu():
    # Top beltline edge smoothly connecting DOOR_FRONT_SZ[0] to DOOR_REAR_SZ[0]
    s_top = np.linspace(DOOR_FRONT_SZ[0][0], DOOR_REAR_SZ[0][0], 18)
    z0_err = DOOR_FRONT_SZ[0][1] - _scalar(z_belt(DOOR_FRONT_SZ[0][0]))
    z1_err = DOOR_REAR_SZ[0][1] - _scalar(z_belt(DOOR_REAR_SZ[0][0]))
    top_edge = []
    for k, s in enumerate(s_top):
        t = k / (len(s_top) - 1)
        z = _scalar(z_belt(s)) + z0_err * (1.0 - t) + z1_err * t
        top_edge.append((float(s), z))

    rear_edge = list(DOOR_REAR_SZ[1:])  # down to (1.650, 0.118)
    # Keep rocker bottom strictly at z = 0.125 per spec
    rear_edge[-1] = (1.650, 0.125)
    front_edge = list(reversed(DOOR_FRONT_SZ[1:]))  # (0.425, 0.118) up to (0.458, 0.650)
    front_edge[0] = (0.425, 0.125)

    door_contour = top_edge + rear_edge + front_edge

    # Recessed finger-cup cutout for 3D flush-pull coupe door handle (s = 1.44..1.60, z = 0.745)
    handle_hole = bulat(
        [(1.448, 0.720), (1.592, 0.722), (1.592, 0.768), (1.448, 0.766)],
        r=0.018, n=5,
    )

    lembar(
        "Pintu", SISI, door_contour,
        lubang=[handle_hole],
        mat="Cat",
        celah=0.0018, r=0.0020, sisip=0.012, h=0.022,
        cermin=True,
    )

    # Dark recessed finger-cup pocket behind door handle
    h_arr = np.array(handle_hole, float)
    h_cen = h_arr.mean(0)
    h_tray = h_cen + (h_arr - h_cen) * 1.12
    lembar(
        "Pintu_Kantong_Handle", SISI, [tuple(p) for p in h_tray],
        mat="Gelap",
        naik=-0.022, r=0.0, celah=0.0, sisip=0.0, h=0.018,
        cermin=True,
    )
    hr_in = [tuple(SISI.X([p], -0.022)[0]) for p in h_tray]
    hr_out = [tuple(SISI.X([p], -0.002)[0]) for p in h_tray]
    loft("Pintu_Dinding_Handle", [hr_in, hr_out], "Gelap", tutup=True, cermin=True, sudut=38.0)

    # Sculpted 3D flush-pull coupe door handle bar ("Cat") spanning across recessed pocket
    s_bar = np.linspace(1.442, 1.598, 16)
    bar_rings = []
    for k, sv in enumerate(s_bar):
        t = k / (len(s_bar) - 1)
        # Smooth arch rising proud +0.020m in grip zone, tapering into front & rear pivot caps
        arch = math.sin(t * math.pi) ** 0.70
        n_out = 0.003 + 0.0185 * arch
        n_in = -0.004 + 0.0105 * (arch ** 1.35)
        hz = 0.0125 + 0.0025 * arch
        zc = 0.745 + 0.002 * t
        # Rounded elliptical ergonomic grip cross-section in (dn, dz)
        prof = []
        for a in np.linspace(0.0, math.tau, 12, endpoint=False):
            ca, sa = math.cos(a), math.sin(a)
            dn = 0.5 * (n_out + n_in) + 0.5 * (n_out - n_in) * ca
            dz = hz * sa
            pt = SISI.X([[sv, zc + dz]], dn)[0]
            prof.append(tuple(pt))
        bar_rings.append(prof)
    loft("Handle_Pintu", bar_rings, "Cat", tutup=True, ujung=(True, True), cermin=True, sudut=42.0)

    # Tiny chrome keyhole escutcheon dot on rear fixed cap of handle
    bm_kh = bmesh.new()
    pk = SISI.X([[1.586, 0.746]], 0.0045)[0]
    nk = SISI.n([[1.586, 0.746]])[0]
    p_bl = B(pk[0], pk[1], pk[2])
    n_bl = Vector((nk[0], -nk[1], nk[2])).normalized()
    add_cyl(bm_kh, p_bl - n_bl * 0.002, p_bl + n_bl * 0.0012, 0.0042, seg=14)
    new_obj("Handle_Kunci", bm_kh, "Krom", mirror=True, sharp_angle=45.0)


# ================================================================ 4. BODI SAMPING + FUEL DOOR + BAHU BELAKANG
def _z_rear_shoulder(s):
    """Smoothly tapered GR86 rear quarter upper shoulder height: stays muscular through s=2.84,
    then rolls organically downward into the rounded tail corner above the taillight (s=3.10 -> z=0.878)
    with ZERO boxy square shelf!
    """
    s_arr = np.asarray(s, float)
    zb = z_belt(s_arr)
    t_roll = mulus((s_arr - 2.840) / 0.265)
    return zb - 0.056 * (t_roll ** 1.65)


def _bodi_samping_contour():
    """Outer 2D (s, z) contour of continuous A-pillar, cant rail, C-pillar & muscular rear quarter panel."""
    # Exact SISI ∩ BELAKANG_M rear corner coordinates so quarter wraps organically around taillight!
    s_tl_hi = _s_intersect_belakang_sisi(0.870)     # ~3.106
    s_tl_lo = _s_intersect_belakang_sisi(0.740)     # matches upward-swept Bumper_Belakang corner!
    s_bm_mid = _s_intersect_belakang_sisi(0.510)    # ~3.192
    s_bm_lo = _s_intersect_belakang_sisi(0.340)     # ~3.201

    # 1) Upper outer profile: A-pillar -> roof cant rail -> C-pillar -> smoothly rounded rear quarter tail!
    s_arc1 = np.linspace(0.470, 2.770, 38)
    upper = [(0.470, 0.806)]
    for s in s_arc1[1:]:
        z = max(_scalar(z_roof_rail(s)), _scalar(z_belt(s)))
        upper.append((float(s), z))
    s_arc2 = np.linspace(2.770, s_tl_hi, 14)[1:]
    for s in s_arc2:
        upper.append((float(s), _scalar(_z_rear_shoulder(s))))

    # 2) Rear corner edge with sleek swept GR86 notch for pinched wrap-around taillight (s = 2.990 at tip!)
    rear_edge = [
        (3.058, 0.858),
        (2.990, 0.840),
        (3.035, 0.798),
        (3.078, 0.752),
        (s_tl_lo, 0.740),
        (s_bm_mid, 0.515),
        (s_bm_lo, 0.340),
    ]

    # 3) Lower rear bumper cut line sloping gently forward to rear edge of ARCH_R_SZ (around z=0.22)
    arch_rev = list(reversed(ARCH_R_SZ))
    arch_cut = []
    passed_top = False
    for s, z in arch_rev:
        if s <= 2.575:
            passed_top = True
        if passed_top or z >= 0.215:
            arch_cut.append((s, z))
    bumper_lower = [
        (3.055, 0.285),
        (2.945, 0.235),
    ]

    # 4) Lower rocker sill forward from rear arch bottom to DOOR_REAR_SZ[-1], then up DOOR_REAR_SZ
    door_rear_up = list(reversed(DOOR_REAR_SZ))
    door_rear_up[0] = (1.650, 0.120)

    # 5) Continuous frameless greenhouse cutout tracing DLO_QUARTER_SZ bottom -> rear kink -> C-pillar ->
    #    cant rail -> DLO_DOOR_SZ top -> A-pillar inner edge back to (0.470, 0.806)
    dlo_inner = [
        (1.748, 0.878),
        (2.080, 0.910),
        (2.365, 0.945),
        (2.355, 0.992),
        (2.190, 1.078),
        (1.980, 1.152),
        (1.748, 1.180),
        (1.715, 1.182),
        (1.460, 1.196),
        (1.095, 1.158),
        (0.840, 1.015),
        (0.555, 0.822),
    ]

    return upper + rear_edge + bumper_lower + arch_cut + door_rear_up + dlo_inner


def bodi_samping():
    contour = _bodi_samping_contour()

    # Recessed rounded fuel filler door on RIGHT rear quarter (+X ONLY: s=2.48..2.64, z=0.78..0.89)
    fuel_poly = bulat(
        [(2.482, 0.782), (2.638, 0.786), (2.638, 0.888), (2.482, 0.884)],
        r=0.022, n=5,
    )

    # Right side (+X) with real fuel filler door cutout
    lembar(
        "Bodi_Samping_Kanan", SISI, contour,
        lubang=[fuel_poly],
        mat="Cat",
        celah=0.0018, r=0.0020, sisip=0.012, h=0.022,
        cermin=False,
    )

    # Flush painted fuel filler lid + dark recessed groove pocket (+X ONLY)
    lembar(
        "Tutup_Bensin", SISI, fuel_poly,
        mat="Cat",
        celah=0.0018, r=0.0016, sisip=0.010, h=0.018,
        cermin=False,
    )
    f_arr = np.array(fuel_poly, float)
    f_cen = f_arr.mean(0)
    f_tray = f_cen + (f_arr - f_cen) * 1.10
    lembar(
        "Kantong_Bensin", SISI, [tuple(p) for p in f_tray],
        mat="Gelap",
        naik=-0.012, r=0.0, celah=0.0, sisip=0.0, h=0.020,
        cermin=False,
    )

    # Left side (-X) cleanly mirrored without fuel filler cutout, preserving exact analytical normals
    kiri = lembar(
        "Bodi_Samping_Kiri", SISI, contour,
        lubang=(),
        mat="Cat",
        celah=0.0018, r=0.0020, sisip=0.012, h=0.022,
        cermin=False,
    )
    _mirror_obj_to_left_only(kiri)

    # --- Jembatan_Pilar_Atap: Continuous Full-Length A-Pillar / Cant Rail / C-Pillar Bridge (s=0.472..2.792) ---
    # Completely eliminates the see-through triangular gaps between ATAP (Kaca_Depan/Atap/Kaca_Belakang)
    # and SISI (Bodi_Samping A/C-pillars) across the ENTIRE greenhouse!
    s_ap = np.linspace(0.472, 2.792, 64)
    ap_rings = []
    for sv in s_ap:
        xr = _scalar(x_roof_rail(sv)) - 0.003  # 3 mm overlap under ATAP/Kaca_Depan/Atap/Kaca_Belakang
        zr = _scalar(ATAP.f([[xr, sv]])) - 0.001
        zb = _scalar(z_belt(sv))
        z_top = max(_scalar(z_roof_rail(sv)), zb)
        xs = _scalar(SISI.f([[sv, z_top]])) + 0.002  # 2 mm overlap into Bodi_Samping upper edge
        if xs < xr + 0.004:
            xs = xr + 0.004
        ring = []
        for u in np.linspace(0.0, 1.0, 8):
            xv = xr * (1.0 - u) + xs * u
            zv = zr * (1.0 - u) + z_top * u + 0.0025 * math.sin(u * math.pi)
            ring.append((float(xv), float(sv), float(zv)))
        ap_rings.append(ring)
    loft("Jembatan_Pilar_Atap", ap_rings, "Cat", cermin=True, sudut=60.0)

    # --- Bahu_Belakang: Smoothly tapered curved rear shoulder sweeping organically into rounded GR86 tail ---
    # Follows the exact curved BELAKANG_M plan-view wrap & rolls gently downward toward the taillight top edge
    # so overhead (`atas`) and rear-3/4 (`belakang34`) show ZERO protruding boxy square corner shelves!
    s_in_end = _trunk_rear_s(0.540)
    s_out_end = _s_intersect_belakang_sisi(0.872)  # ~3.106 (curved forward & smoothly rounded!)
    n_v = 36
    n_u = 14
    vs = np.linspace(0.0, 1.0, n_v)
    bahu_rings = []
    for v in vs:
        s_in = 2.500 + (s_in_end - 2.500) * v
        s_out = 2.500 + (s_out_end - 2.500) * v

        # Smooth inner curve from rear glass edge (x_roof_rail) into trunk edge (0.62 -> 0.54)
        w_tr = float(mulus((s_in - 2.700) / 0.180))
        x_gl = _scalar(x_roof_rail(min(s_in, 2.820)))
        z_gl = _scalar(ATAP.f([[x_gl, min(s_in, 2.820)]]))
        t_tr = clamp((s_in - 2.790) / max(s_in_end - 2.790, 0.01), 0.0, 1.0)
        x_tr = 0.620 * (1.0 - t_tr) + 0.540 * t_tr + 0.0018
        z_tr = _scalar(BAGASI_M.f([[x_tr, max(s_in, 2.720)]]))
        x_in = x_gl * (1.0 - w_tr) + x_tr * w_tr
        z_in = z_gl * (1.0 - w_tr) + z_tr * w_tr

        # Outer curve follows _z_rear_shoulder(s_out) (rolls organically downward into rear corner!)
        z_out = max(_scalar(z_roof_rail(min(s_out, 2.820))) if s_out < 2.78 else 0.0, _scalar(_z_rear_shoulder(s_out)))
        x_out = _scalar(SISI.f([[s_out, z_out]]))

        ring = []
        for j in range(n_u):
            u = j / (n_u - 1)
            xv = x_in * (1.0 - u) + x_out * u
            # Smooth plan-view wrap toward BELAKANG_M as v approaches 1.0 (zero straight boxy cutoff!)
            sv_lin = s_in * (1.0 - u) + s_out * u
            w_rear = float(mulus((v - 0.55) / 0.45))
            z_est = z_in * (1.0 - u) + z_out * u
            s_bm = _scalar(BELAKANG_M.f([[xv, z_est]])) - 0.004
            sv = sv_lin * (1.0 - w_rear) + min(sv_lin, s_bm) * w_rear
            # Generous rounded plan-view outer-rear corner taper at high (u, v)
            corner_taper = float(mulus((v - 0.68) / 0.32)) * (u ** 1.8)
            sv -= 0.018 * corner_taper
            # Re-evaluate outer x cleanly on SISI at final sv when near outer edge
            span = max(x_out - x_in, 0.0)
            dome = 0.008 * math.sin(u * math.pi) * clamp(span / 0.20, 0.0, 1.0) * (1.0 - 0.65 * float(mulus((v - 0.72) / 0.28)))
            zv = z_in * (1.0 - u) + z_out * u + dome
            if j == n_u - 1 and span > 0.02:
                zv -= 0.003
                xv = _scalar(SISI.f([[sv, zv]]))
            elif j >= n_u - 3 and corner_taper > 0.01:
                x_lim = _scalar(SISI.f([[sv, zv]]))
                xv = min(xv, x_lim)
            ring.append((float(xv), float(sv), float(zv)))
        bahu_rings.append(ring)
    loft("Bahu_Belakang", bahu_rings, "Cat", cermin=True, sudut=60.0)

    # Smooth 6-station curved waterfall transition closing rear edge of Bahu_Belakang cleanly onto taillight top!
    rear_top_pts = bahu_rings[-1]
    ey_rings = []
    for k, (xv, sv_top, zv_top) in enumerate(rear_top_pts):
        u = k / (len(rear_top_pts) - 1)
        # Match lampu.py's exact taillight top curve z_hi (~0.872 -> 0.866)
        z_bot = 0.8715 * (1.0 - u) + 0.8655 * u
        s_bot = _scalar(BELAKANG_M.f([[xv, z_bot]])) - 0.001
        ring = []
        for frac in np.linspace(0.0, 1.0, 6):
            ang = frac * math.pi * 0.5
            zv = z_bot + (zv_top - z_bot) * math.cos(ang)
            sv = sv_top + (s_bot - sv_top) * math.sin(ang)
            # Keep outer edge strictly inside SISI wrap
            x_lim = _scalar(SISI.f([[sv, zv]]))
            ring.append((min(float(xv), x_lim), float(sv), float(zv)))
        ey_rings.append(ring)
    loft("Bahu_Pojok_Belakang", ey_rings, "Cat", cermin=True, sudut=60.0)

    # Deep Recessed Taillamp Backing (-0.085m inward, strictly behind lampu.py's internal housing!)
    tl_x = np.linspace(0.425, 0.785, 10)
    tl_rings = []
    for xv in tl_x:
        ring = []
        for zv in np.linspace(0.705, 0.865, 5):
            sb = _scalar(BELAKANG_M.f([[xv, zv]])) - 0.088
            xs_max = _scalar(SISI.f([[sb, zv]])) - 0.055
            ring.append((min(float(xv), xs_max), sb, float(zv)))
        tl_rings.append(ring)
    loft("Kantong_Lampu_Belakang", tl_rings, "Gelap", cermin=True, sudut=45.0)


# ================================================================ 5. ATAP (DOUBLE-BUBBLE ROOF + MOLDING + SHARK FIN)
def atap():
    # Double-bubble roof from windshield header (s=1.070) to rear fastback glass seam (s=2.080)
    s_side = np.linspace(1.070, 2.080, 18)
    r_edge = [(_scalar(x_roof_rail(s)), float(s)) for s in s_side]
    l_edge = [(-_scalar(x_roof_rail(s)), float(s)) for s in reversed(s_side)]
    roof_contour = r_edge + l_edge

    lembar(
        "Atap", ATAP, roof_contour,
        mat="Cat",
        celah=0.0018, r=0.0020, sisip=0.012, h=0.020,
        cermin=False,
    )

    # Gloss-black roof drip-channel molding strips along ±x_roof_rail(s)
    bm_m = bmesh.new()
    pts_m = []
    for s in np.linspace(1.068, 2.082, 24):
        xr = _scalar(x_roof_rail(s)) - 0.002
        p = ATAP.X([[xr, s]], 0.0012)[0]
        pts_m.append(B(p[0], p[1], p[2]))
    prof_m = rounded_rect_2d(0.013, 0.0045, 0.0016, seg=3)
    add_tube(bm_m, pts_m, prof_m, closed=False, cap=True)
    new_obj("Lis_Atap", bm_m, "Cat_Hitam", mirror=True, sharp_angle=45.0)

    # Iconic Aerodynamic Shark-Fin Antenna (Cat_Hitam, x=0, s=1.88..2.03, height ~62 mm above roof)
    # Smooth multi-station teardrop fin lofted directly off ATAP curvature
    s_fin = np.linspace(1.878, 2.032, 16)
    fin_rings = []
    for k, sv in enumerate(s_fin):
        t = k / (len(s_fin) - 1)  # 0 at leading tip, 1 at trailing edge
        # Swept dorsal fin height profile: rises gracefully to 62 mm peak at t=0.90, slight rear bevel at t=1.0
        h_fin = 0.062 * (math.sin(min(t / 0.90, 1.0) * math.pi * 0.5) ** 1.15)
        if t > 0.90:
            h_fin *= (1.0 - 0.14 * ((t - 0.90) / 0.10) ** 1.5)
        # Base half-width: sharp nose -> sleek teardrop body (14.5 mm half-width = 29 mm wide) -> 9 mm tail
        w_base = 0.0025 + 0.0130 * (math.sin(t * math.pi) ** 0.72) + 0.0055 * (t ** 1.8) * (1.0 - 0.35 * t)
        w_top = 0.0016 + 0.0020 * (math.sin(t * math.pi) ** 0.8)

        # Build closed symmetric teardrop cross-section ring (14 points around perimeter)
        z0 = _scalar(ATAP.f([[0.0, sv]])) - 0.004  # embed 4 mm into roof for zero gap
        z_peak = _scalar(ATAP.f([[0.0, sv]])) + max(h_fin, 0.003)

        # Profile fractions from bottom-center -> right side -> top crest -> left side
        ring = []
        n_side = 7
        for i in range(n_side):
            v = i / (n_side - 1)  # 0=base, 1=crest
            # Concave-to-convex aerodynamic flare tapering smoothly toward narrow crest
            w = w_base * ((1.0 - v) ** 1.25) + w_top * (v ** 0.85)
            # Slight outward fullness near lower body
            w += 0.0022 * math.sin(v * math.pi) * math.sin(t * math.pi)
            zv = z0 + (z_peak - z0) * (v ** 0.95)
            ring.append((w, float(sv), zv))
        for i in range(n_side - 2, 0, -1):
            v = i / (n_side - 1)
            w = w_base * ((1.0 - v) ** 1.25) + w_top * (v ** 0.85)
            w += 0.0022 * math.sin(v * math.pi) * math.sin(t * math.pi)
            zv = z0 + (z_peak - z0) * (v ** 0.95)
            ring.append((-w, float(sv), zv))
        fin_rings.append(ring)

    loft("Antena_Sirip", fin_rings, "Cat_Hitam", tutup=True, ujung=(True, True), cermin=False, sudut=42.0)


# ================================================================ 6. BAGASI (TRUNK DECKLID + GARNISH + BADGES)
def _trunk_rear_s(x):
    """Curved trailing deck edge s(x) aligned exactly with BELAKANG_M at trunk lip height."""
    z_est = _scalar(BAGASI_M.f([[x, 3.27]]))
    return _scalar(BELAKANG_M.f([[x, z_est]])) - 0.003


def bagasi():
    # 1) Upper Trunk Decklid on BAGASI_M (s = 2.790 to curved rear trailing edge matching BELAKANG_M)
    s_side = np.linspace(2.790, _trunk_rear_s(0.540), 14)
    x_side = [0.620 * (1.0 - k / (len(s_side) - 1)) + 0.540 * (k / (len(s_side) - 1)) for k in range(len(s_side))]
    right_side = [(x_side[k], float(s_side[k])) for k in range(len(s_side))]

    x_rear = np.linspace(0.540, -0.540, 19)[1:-1]
    rear_arc = [(float(x), _trunk_rear_s(x)) for x in x_rear]

    left_side = [(-x, s) for x, s in reversed(right_side)]
    front_arc = [(float(x), 2.790) for x in np.linspace(-0.620, 0.620, 13)[1:-1]]

    deck_contour = right_side + rear_arc + left_side + front_arc

    lembar(
        "Bagasi", BAGASI_M, deck_contour,
        mat="Cat",
        celah=0.0018, r=0.0020, sisip=0.012, h=0.020,
        cermin=False,
    )

    # 2) Curved Trunk Drop-Down Vertical Rear Face on BELAKANG_M (down to z = 0.708)
    x_top_m = np.linspace(-0.536, 0.536, 19)
    top_m = [(float(x), _scalar(BAGASI_M.f([[x, _trunk_rear_s(x)]])) - 0.008) for x in x_top_m]
    right_m = [
        (0.536, 0.878),
        (0.460, 0.872),
        (0.456, 0.855),
        (0.413, 0.712),
    ]
    left_m = [(-x, z) for x, z in reversed(right_m)]
    bot_m = [(float(x), 0.710) for x in np.linspace(0.413, -0.413, 11)[1:-1]]

    face_contour = top_m + right_m + bot_m + left_m

    lembar(
        "Bagasi_Muka", BELAKANG_M, face_contour,
        mat="Cat",
        celah=0.0018, r=0.0020, sisip=0.012, h=0.014,
        cermin=False,
    )

    # 3) Smoothly Rolled 5-station Trunk Trailing Lip bridging Bagasi deck edge into Bagasi_Muka
    x_lip = np.linspace(-0.536, 0.536, 25)
    lip_rings = []
    for xv in x_lip:
        s0 = _trunk_rear_s(xv) - 0.004
        z0 = _scalar(BAGASI_M.f([[xv, s0]]))
        z1 = z0 - 0.012
        s1 = _scalar(BELAKANG_M.f([[xv, z1]]))
        s_c = max(s0, s1) + 0.0025
        lip_rings.append([
            (float(xv), s0 - 0.003, z0),
            (float(xv), 0.5 * (s0 + s_c), z0 - 0.0015),
            (float(xv), s_c, 0.5 * (z0 + z1)),
            (float(xv), 0.5 * (s_c + s1), z1 + 0.0025),
            (float(xv), s1, z1 - 0.002),
        ])
    loft("Bagasi_Bibir", lip_rings, "Cat", cermin=False, sudut=58.0)

    # 4) Iconic GR86 Slim Gloss-Black Rear Trunk Garnish Strip (x = ±0.455, z = 0.812..0.854)
    # Matches real GR86 (ZN8) proportions: slim black blade connecting the upper-inner corners of both taillights,
    # with the Toyota emblem positioned cleanly BELOW the black garnish on the painted trunk face!
    garnish_pts = bulat(
        [(-0.455, 0.812), (0.455, 0.812), (0.452, 0.854), (-0.452, 0.854)],
        r=0.006, n=4,
    )
    lembar(
        "Garnish_Belakang", BELAKANG_M, garnish_pts,
        mat="Cat_Hitam",
        naik=0.0045, r=0.0020, celah=0.0, sisip=0.009, h=0.018,
        cermin=False,
    )

    # 5) 3D Chrome Toyota Oval Emblem centered cleanly BELOW the black garnish bar (real GR86 ZN8 layout: z = 0.768!)
    p_rb = BELAKANG_M.X([[0.0, 0.768]], 0.0034)[0]
    n_rb = BELAKANG_M.n([[0.0, 0.768]])[0]
    p_rb_bl = B(p_rb[0], p_rb[1], p_rb[2])
    n_rb_bl = Vector((n_rb[0], -n_rb[1], n_rb[2])).normalized()
    _build_toyota_emblem(
        "Emblem_Toyota_Belakang", p_rb_bl, n_rb_bl, Vector((0.0, 0.0, 1.0)),
        width=0.090, height=0.058, depth=0.0055,
    )

    # 6) Single Crisp 3D GR86 Badge neatly on lower-right trunk face (x = 0.305, z = 0.730)
    x_badge = 0.305
    z_badge = 0.730
    p_gr = BELAKANG_M.X([[x_badge, z_badge]], 0.0022)[0]
    n_gr = BELAKANG_M.n([[x_badge, z_badge]])[0]
    n_gr_bl = Vector((n_gr[0], -n_gr[1], n_gr[2])).normalized()
    up_gr = (Vector((0.0, 0.0, 1.0)) - n_gr_bl * n_gr_bl.z).normalized()
    rt_gr = up_gr.cross(n_gr_bl).normalized()
    X_badge = rangka3(B(p_gr[0], p_gr[1], p_gr[2]), rt_gr, up_gr, n_gr_bl)

    # Left half (u = -0.050..-0.004): Gazoo Racing GR plaque (dark backing + white "GR" + red slanted square!)
    bm_blk = bmesh.new()
    cor(
        bm_blk, X_badge,
        bulat([(-0.050, -0.0155), (-0.004, -0.0155), (-0.004, 0.0155), (-0.050, 0.0155)], r=0.0022, n=3),
        (), t0=-0.001, t1=0.0025, r0=0.0003, r1=0.0006, n=2,
    )
    new_obj("Emblem_GR_Alas", bm_blk, "Cat_Hitam", sharp_angle=45.0)

    # Iconic slanted GR Gazoo Racing Red Flag square on right side of GR plaque
    bm_red = bmesh.new()
    cor(
        bm_red, X_badge,
        [(-0.024, -0.014), (-0.005, -0.014), (-0.002, 0.014), (-0.021, 0.014)],
        (), t0=0.0012, t1=0.0034, r0=0.0002, r1=0.0005, n=2,
    )
    new_obj("Emblem_GR_Merah", bm_red, "GR_Merah", sharp_angle=45.0)

    # Crisp 3D "GR" white lettering on left plaque
    X_gr_txt = rangka3(X_badge(-0.035, 0.0, 0.0026), rt_gr, up_gr, n_gr_bl)
    teks3d("Emblem_GR_Teks", "GR", X_gr_txt, 0.024, "GR_Putih", tebal=0.0016)

    # Crisp 3D Chrome "86" badge on right half (u = +0.002..+0.050)
    X_86_txt = rangka3(X_badge(0.026, 0.0, 0.0026), rt_gr, up_gr, n_gr_bl)
    teks3d("Emblem_86_Teks", "86", X_86_txt, 0.046, "Krom", tebal=0.0034)


# ================================================================ ENTRY POINT
def semua():
    kap_mesin()
    spatbor_depan()
    pintu()
    bodi_samping()
    atap()
    bagasi()
