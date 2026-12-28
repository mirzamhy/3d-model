"""Class-A primary exterior body panels for Porsche 911 GT3 RS (992) Weissach Edition.

All panels are sculpted strictly on the locked master analytical fields (SISI, KAPM, ATAP,
DECK_M, DEPAN_M, BELAKANG_M) with physical shut-line gaps, rolled fillets, inner return
flanges, and split custom Class-A normals.

Owned components:
  1. Kap_Mesin       : Weissach two-tone gloss Carbon + Shark Blue frunk hood, deep twin
                       central-radiator exit nostrils + radiator mesh + Matte-Carbon aero
                       flow guide vanes + flush Porsche Stuttgart crest.
  2. Spatbor_Depan & : Proud frog-eye 911 front fenders, open trailing wheel-well aero wake
     Spatbor_Atas      channel (opening cleanly behind front wheel below z=0.64), elliptical
                       PDLS+ headlamp opening & rolled collar, 5-slat top-of-fender Carbon
                       arch louvers, and right-side (+X) flush fuel filler lid.
  3. Pintu           : Concave aero doors, flush 992 horizontal pull handles, and left-to-right
                       conformal `GT3 RS` lower-door & sill decals on both sides.
  4. Bodi_Samping    : Continuous A-pillar, cant rail, iconic 911 teardrop C-pillar, muscular
                       rear hips, hollow rear-quarter side air intake scoop + matte-carbon
                       protruding lip, smooth rear haunch shoulder loft, and integrated
                       Shark Blue rear ducktail spoiler lip.
  5. Atap_Carbon     : Exposed 2x2 Weissach gloss carbon roof framed by Shark Blue cant rails
                       + twin matte-carbon roof aero flow-diverter fins.
  6. Decklid_Belakang: Louvered matte-black longitudinal engine deck grille, twin bright
                       metallic central vertical intake strakes, and twin red outer accent bars.
"""
import math
import bmesh
import bpy
import numpy as np
from mathutils import Vector

from . import common, geometri as G
from .common import (
    B, HALF_WB, WB, Z_AS_F, Z_AS_R, R_ARCH_F, R_ARCH_R,
    new_obj, add_tube, add_cyl, ellipse_2d, rounded_rect_2d, mulus, clamp,
)
from .geometri import (
    SISI, KAPM, ATAP, DECK_M, DEPAN_M, BELAKANG_M, MedanFunc,
    ARCH_F_SZ, ARCH_R_SZ, DOOR_FRONT_SZ, DOOR_REAR_SZ, HOOD_EDGE_XS,
    DLO_DOOR_SZ, DLO_QUARTER_SZ, SIDE_INTAKE_SZ, HEADLAMP_SPEC, TAILLAMP_SPEC,
    z_belt, z_roof_rail, x_roof_rail,
    lembar, loft, cor, bulat, halusi, lingkar, dasar_frame, rangka3,
)


# ================================================================ HELPERS
def _scalar(val):
    arr = np.asarray(val, float).ravel()
    return float(arr[0])


def _x_hood_edge(s):
    """Interpolate right-side hood outer seam x(s) for s in [-0.918, 0.375]."""
    ss = [p[1] for p in HOOD_EDGE_XS]
    xs = [p[0] for p in HOOD_EDGE_XS]
    return float(np.interp(s, ss, xs))


def _s_hood_cowl(x):
    """Gently bowed hood rear cowl seam s(x) meeting HOOD_EDGE_XS[-1]=(0.735, 0.375)."""
    return 0.368 + 0.007 * ((abs(float(x)) / 0.735) ** 2)


def _x_hood_spine(s):
    """Weissach central gloss-carbon hood spine half-width x(s) from nostril front to cowl."""
    t = clamp((float(s) + 0.575) / 0.945, 0.0, 1.0)
    return 0.100 + 0.024 * float(mulus(t))


def _x_hood_stripe_in(s):
    """Inner boundary of the ~60 mm Weissach outer gloss-carbon hood border stripe."""
    return _x_hood_edge(s) - 0.060


def _s_intersect_depan_sisi(z):
    """Exact intersection s where DEPAN_M meets SISI at height z."""
    s = -0.74
    for _ in range(18):
        x = _scalar(SISI.f([[s, z]]))
        s = _scalar(DEPAN_M.f([[x, z]]))
    return s


def _s_intersect_belakang_sisi(z):
    """Exact intersection s where BELAKANG_M meets SISI at height z."""
    s = 3.29
    for _ in range(18):
        x = _scalar(SISI.f([[s, z]]))
        s = _scalar(BELAKANG_M.f([[x, z]]))
    return s


def _s_intersect_depan_kapm(x):
    """Exact intersection s where DEPAN_M meets KAPM at lateral x."""
    s = -0.82
    for _ in range(18):
        z = _scalar(KAPM.f([[x, s]]))
        s = _scalar(DEPAN_M.f([[x, z]]))
    return s


def _mirror_obj_to_left_only(obj):
    """Mirror a single +X Class-A object to -X only while preserving exact analytical split normals."""
    me = obj.data
    me.calc_loop_triangles()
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

    new_norms = []
    for p_idx, poly in enumerate(me.polygons):
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            new_norms.append(norm_map.get((p_idx, vi), (0.0, 0.0, 1.0)))
    if len(new_norms) == len(me.loops):
        me.normals_split_custom_set(new_norms)
    me.update()
    return obj


# ================================================================ 1. KAP MESIN (WEISSACH TWO-TONE HOOD + NOSTRILS + VANES + CREST)
def _build_porsche_crest():
    """Flush Porsche Stuttgart shield crest on front black carbon hood nose at (x=0, s=-0.765).
    Oriented strictly right-side-up when viewed from the front (wide gold top toward windshield +s,
    pointed bottom tip toward front bumper -s, viewer-right -> car-left -X).
    """
    s_c = -0.765
    w_c = 0.068
    h_c = 0.082

    # 1) Thin sculpted metallic shield bezel conforming tightly to KAPM curvature
    # Shield profile in normalized (u in [-1, 1] across width, v in [-1, 1] front-to-rear)
    shield_2d = []
    # Top flat arched edge (v = +0.50 -> rear/windshield side)
    for u in np.linspace(-0.43, 0.43, 7):
        shield_2d.append((u * w_c, (0.46 + 0.02 * (1.0 - (u / 0.43) ** 2)) * h_c))
    # Right side curving down to pointed bottom tip (v = -0.50 -> front nose side)
    for v in np.linspace(0.42, -0.50, 9)[1:]:
        t = clamp((0.12 - v) / 0.62, 0.0, 1.0)
        hw = (0.43 - 0.03 * clamp((0.46 - v) / 0.34, 0.0, 1.0)) * (1.0 - t ** 1.55)
        shield_2d.append((hw * w_c, v * h_c))
    # Left side back up to top-left corner
    for v in np.linspace(-0.42, 0.42, 8):
        t = clamp((0.12 - v) / 0.62, 0.0, 1.0)
        hw = (0.43 - 0.03 * clamp((0.46 - v) / 0.34, 0.0, 1.0)) * (1.0 - t ** 1.55)
        shield_2d.append((-hw * w_c, v * h_c))

    # Map bezel directly onto KAPM in (x, s)
    bez_xs = [(px, s_c + ps) for px, ps in shield_2d]
    lembar(
        "Emblem_Porsche_Bezel", KAPM, bez_xs,
        mat="Krom_Gelap",
        naik=0.0022, r=0.0008, celah=0.0, sisip=0.003, h=0.012,
        cermin=False,
    )

    # 2) Conformal 5x5 curved quad patch carrying the RGBA Crest_Porsche texture right on top of bezel
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    nu, nv = 6, 6
    # UVs: u=0 is viewer-LEFT = car-RIGHT (+X); u=1 is viewer-RIGHT = car-LEFT (-X)
    #      v=0 is shield-BOTTOM = FRONT (-s);   v=1 is shield-TOP = REAR (+s)
    grid_v = []
    for j in range(nv):
        v_t = j / (nv - 1)
        sv = s_c + (v_t - 0.5) * h_c
        row = []
        for i in range(nu):
            u_t = i / (nu - 1)
            xv = (0.5 - u_t) * w_c  # u=0 -> +w/2 (+X), u=1 -> -w/2 (-X)
            p = KAPM.X([[xv, sv]], 0.0028)[0]
            row.append((bm.verts.new(B(p[0], p[1], p[2])), u_t, v_t))
        grid_v.append(row)

    for j in range(nv - 1):
        for i in range(nu - 1):
            v00, u00, w00 = grid_v[j][i]
            v10, u10, w10 = grid_v[j][i + 1]
            v11, u11, w11 = grid_v[j + 1][i + 1]
            v01, u01, w01 = grid_v[j + 1][i]
            # Edge1 (v00->v10) is -X; Edge2 (v00->v01) is +s = (-Y, +Z)
            # (-1, 0, 0) x (0, -ny, +nz) = (0, +nz, +ny) -> STRICTLY OUTWARD (+Y/+Z above hood)!
            f = bm.faces.new((v00, v10, v11, v01))
            for loop, uv_pt in zip(f.loops, ((u00, w00), (u10, w10), (u11, w11), (u01, w01))):
                loop[uv_layer].uv = uv_pt
            f.smooth = True

    bm.normal_update()
    # Final outward normal safety check against KAPM normal at center
    n_k = KAPM.n([[0.0, s_c]])[0]
    n_ref = Vector((n_k[0], -n_k[1], n_k[2])).normalized()
    if sum(f.normal.dot(n_ref) for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)

    new_obj("Crest_Porsche", bm, "Crest_Porsche", sharp_angle=60.0)


def kap_mesin():
    """Weissach two-tone gloss Carbon + Shark Blue hood with deep twin radiator nostrils & Matte-Carbon flow vanes."""
    # Smooth right outer hood contour from nose center (0, -0.918) to cowl outer corner (0.735, 0.375)
    r_outer = [tuple(p) for p in halusi(list(HOOD_EDGE_XS), 32)]
    l_outer = [(-x, s) for x, s in reversed(r_outer[1:])]

    s_nos_f = -0.575
    s_nos_r = -0.180

    # Inner edge of right outer carbon stripe (s from cowl down to nostril front)
    s_st_dn = np.linspace(0.374, s_nos_f, 18)
    r_stripe_in = [(_x_hood_stripe_in(s), float(s)) for s in s_st_dn]
    l_stripe_in = [(-x, s) for x, s in reversed(r_stripe_in)]

    # Right side of central gloss-carbon spine (s from nostril front up to cowl)
    s_sp_up = np.linspace(s_nos_f, _s_hood_cowl(0.124), 18)
    r_spine = [(_x_hood_spine(s), float(s)) for s in s_sp_up]
    l_spine = [(-x, s) for x, s in reversed(r_spine)]

    # Center cowl span across central carbon spine
    cowl_mid = [(float(x), _s_hood_cowl(x)) for x in np.linspace(0.124, -0.124, 7)[1:-1]]

    # 1) Continuous Weissach Exposed Gloss-Carbon Hood Skeleton (front nose + central spine + twin outer edge stripes)
    carbon_contour = (
        r_outer
        + r_stripe_in
        + r_spine
        + cowl_mid
        + l_spine
        + l_stripe_in
        + l_outer[:-1]
    )
    lembar(
        "Kap_Mesin_Carbon", KAPM, carbon_contour,
        mat="Carbon",
        celah=0.0009, r=0.0014, sisip=0.010, h=0.020,
        cermin=False, uv=6.0,
    )

    # 2) Complementary Shark Blue Painted Hood Islands (left & right mirrored, wrapping outside & behind nostrils)
    # Nostril outer edge runs from (0.375, -0.575) -> (0.392, -0.180) with smooth rounded rear-outer corner
    s_sp_blue = np.linspace(s_nos_r, _s_hood_cowl(0.124), 12)
    blue_spine = [(_x_hood_spine(s), float(s)) for s in s_sp_blue]

    x_cowl_r = _x_hood_stripe_in(0.374)
    blue_cowl = [(float(x), _s_hood_cowl(x)) for x in np.linspace(0.124, x_cowl_r, 12)[1:-1]]

    blue_outer_in = [(_x_hood_stripe_in(s), float(s)) for s in np.linspace(0.374, s_nos_f, 18)]

    # Crisp rounded rear-outer nostril corner inside the Shark Blue island
    nos_corner = bulat(
        [(0.375, s_nos_f), (0.392, s_nos_r), (_x_hood_spine(s_nos_r), s_nos_r)],
        r=[0.0, 0.026, 0.0], n=5,
    )
    blue_contour = blue_spine + blue_cowl + blue_outer_in + nos_corner[:-1]
    lembar(
        "Kap_Mesin_Biru", KAPM, blue_contour,
        mat="Cat",
        celah=0.0009, r=0.0014, sisip=0.010, h=0.020,
        cermin=True,
    )

    # 3) Deep Twin Central-Radiator Exit Nostrils (|x|=0.100..0.392, s=-0.575..-0.180, plunging -0.078 m deep!)
    nos_raw = [
        (_x_hood_spine(s_nos_f), s_nos_f),
        (0.375, s_nos_f),
        (0.392, s_nos_r),
        (_x_hood_spine(s_nos_r), s_nos_r),
    ]
    nos_poly = bulat(nos_raw, r=0.020, n=5)
    p_in = np.array(nos_poly, float)
    cen = p_in.mean(0)
    # Slightly expanded wall perimeter tucked cleanly under hood lip so ZERO edge leak
    p_wall = cen + (p_in - cen) * 1.045

    # Deep dark side walls plunging -0.092 m into the frunk
    wall_rings = []
    for frac, dn, shrink in (
        (0.0, -0.004, 1.045),
        (0.25, -0.028, 1.020),
        (0.65, -0.066, 0.990),
        (1.0, -0.092, 0.955),
    ):
        pts_lvl = cen + (p_in - cen) * shrink
        wall_rings.append([tuple(KAPM.X([p], dn)[0]) for p in pts_lvl])
    loft("Kap_Nostril_Dinding", wall_rings, "Gelap", tutup=True, cermin=True, sudut=38.0)

    # Dark recessed radiator bay floor
    p_floor = cen + (p_in - cen) * 0.960
    lembar(
        "Kap_Nostril_Lantai", KAPM, [tuple(p) for p in p_floor],
        mat="Gelap",
        naik=-0.092, r=0.0, celah=0.0, sisip=0.0, h=0.024,
        cermin=True,
    )

    # Angled central-radiator core mesh & metallic cooling fins inside the deep recess
    bm_rad = bmesh.new()
    # Transverse radiator fins sloping from dn=-0.056 at front down to dn=-0.082 at rear
    for sc in np.linspace(s_nos_f + 0.028, s_nos_r - 0.028, 13):
        t_s = (sc - s_nos_f) / (s_nos_r - s_nos_f)
        dn_fin = -0.056 - 0.024 * t_s
        xa = _x_hood_spine(sc) + 0.010
        xb = 0.375 + 0.014 * t_s - 0.010
        pts = [B(*KAPM.X([[x, sc]], dn_fin)[0]) for x in np.linspace(xa, xb, 6)]
        add_tube(bm_rad, pts, rounded_rect_2d(0.0045, 0.0085, 0.001, seg=2), closed=False, cap=True)
    # Longitudinal radiator core divider bars
    for frac_x in (0.25, 0.50, 0.75):
        pts = []
        for sc in np.linspace(s_nos_f + 0.024, s_nos_r - 0.024, 8):
            t_s = (sc - s_nos_f) / (s_nos_r - s_nos_f)
            dn_fin = -0.059 - 0.024 * t_s
            xa = _x_hood_spine(sc) + 0.010
            xb = 0.375 + 0.014 * t_s - 0.010
            xv = xa + (xb - xa) * frac_x
            pts.append(B(*KAPM.X([[xv, sc]], dn_fin)[0]))
        add_tube(bm_rad, pts, rounded_rect_2d(0.0038, 0.0055, 0.001, seg=2), closed=False, cap=True)
    new_obj("Kap_Nostril_Gril", bm_rad, "Kisi_Gril", mirror=True, sharp_angle=45.0)

    # 4) Iconic 992 GT3 RS Matte-Carbon Aerodynamic Hood Flow Vanes / Guide Blades (Carbon_Matte)
    # Matching 04_front_high_crop.png & 07_front_crop.png:
    # (a) Deep recessed curved Matte-Carbon aero exit ramp (starts deep in rear 62% so dark radiator cavity reads clearly!)
    ramp_rings = []
    for k, sv in enumerate(np.linspace(s_nos_f + 0.135, s_nos_r - 0.006, 12)):
        t = k / 11.0
        t_full = (sv - s_nos_f) / (s_nos_r - s_nos_f)
        xa = _x_hood_spine(sv) + 0.004
        xb = 0.375 + 0.016 * t_full - 0.004
        # Steep deep motorsport exit chute rising from -0.072 up to flush rear exit lip (-0.005)
        dn_top = -0.072 * ((1.0 - t) ** 1.25) - 0.005
        dn_bot = dn_top - 0.010
        ring = []
        xs_r = np.linspace(xa, xb, 10)
        for xv in xs_r:
            u = (xv - xa) / max(xb - xa, 1e-4)
            dish = -0.008 * math.sin(u * math.pi) * (0.4 + 0.6 * t)
            ring.append(tuple(KAPM.X([[xv, sv]], dn_top + dish)[0]))
        for xv in reversed(xs_r):
            u = (xv - xa) / max(xb - xa, 1e-4)
            dish = -0.008 * math.sin(u * math.pi) * (0.4 + 0.6 * t)
            ring.append(tuple(KAPM.X([[xv, sv]], dn_bot + dish)[0]))
        ramp_rings.append(ring)
    loft(
        "Kap_Nostril_Ramp_Carbon", ramp_rings, "Carbon_Matte",
        tutup=True, ujung=(True, True), uv=6.0, cermin=True, sudut=38.0,
    )

    # (b) Tall Sculpted Inner Curved Matte-Carbon Flow Guide Vane (clearly proud & visible in 04_front_high & 07_front!)
    # Sweeps from deep front-inner nostril corner upward & outward/rearward, curving +28 mm above hood!
    vane_in_rings = []
    for k, sv in enumerate(np.linspace(s_nos_f + 0.045, s_nos_r + 0.014, 16)):
        t = k / 15.0
        # Base hugs inner nostril wall; top curls slightly outward to channel hot air away from roof intake!
        x_base = _x_hood_spine(sv) + 0.008 + 0.018 * (t ** 1.6)
        h_top = -0.042 * ((1.0 - t) ** 1.5) + 0.028 * (math.sin(t * math.pi * 0.82) ** 1.15)
        h_bot = -0.072 * (1.0 - t) - 0.014 * t
        # Curving winglet lean outward at top
        lean_x = 0.026 * (t ** 1.25)
        thick = 0.0065 + 0.0055 * math.sin(t * math.pi)

        # 10-point smooth airfoil cross-section from base -> crest -> base
        ring = []
        n_v = 6
        for i in range(n_v):
            v = i / (n_v - 1)
            dn = h_bot + (h_top - h_bot) * v
            xc = x_base + lean_x * (v ** 1.45)
            # Thicker sculpted aero foot tapering to crisp rounded upper edge
            half_w = thick * (0.85 * (1.0 - 0.55 * v) + 0.15)
            ring.append(tuple(KAPM.X([[xc + half_w, sv]], dn)[0]))
        for i in range(n_v - 1, -1, -1):
            v = i / (n_v - 1)
            dn = h_bot + (h_top - h_bot) * v
            xc = x_base + lean_x * (v ** 1.45)
            half_w = thick * (0.85 * (1.0 - 0.55 * v) + 0.15)
            ring.append(tuple(KAPM.X([[xc - half_w, sv]], dn)[0]))
        vane_in_rings.append(ring)
    loft(
        "Kap_Nostril_Vane_Dalam", vane_in_rings, "Carbon_Matte",
        tutup=True, ujung=(True, True), uv=6.0, cermin=True, sudut=38.0,
    )

    # (c) Sculpted Outer Curved Matte-Carbon Flow Guide Vane hugging the outer wall of each nostril
    vane_out_rings = []
    for k, sv in enumerate(np.linspace(s_nos_f + 0.055, s_nos_r + 0.004, 14)):
        t = k / 13.0
        x_base = 0.366 + 0.018 * t
        h_top = -0.032 * ((1.0 - t) ** 1.4) + 0.013 * (math.sin(t * math.pi * 0.85) ** 1.1)
        h_bot = -0.052 * (1.0 - t) - 0.012 * t
        lean_x = -0.016 * (t ** 1.3)
        thick = 0.0055 + 0.0035 * math.sin(t * math.pi)
        ring = []
        n_v = 5
        for i in range(n_v):
            v = i / (n_v - 1)
            dn = h_bot + (h_top - h_bot) * v
            xc = x_base + lean_x * (v ** 1.35)
            half_w = thick * (0.85 * (1.0 - 0.50 * v) + 0.15)
            ring.append(tuple(KAPM.X([[xc + half_w, sv]], dn)[0]))
        for i in range(n_v - 1, -1, -1):
            v = i / (n_v - 1)
            dn = h_bot + (h_top - h_bot) * v
            xc = x_base + lean_x * (v ** 1.35)
            half_w = thick * (0.85 * (1.0 - 0.50 * v) + 0.15)
            ring.append(tuple(KAPM.X([[xc - half_w, sv]], dn)[0]))
        vane_out_rings.append(ring)
    loft(
        "Kap_Nostril_Vane_Luar", vane_out_rings, "Carbon_Matte",
        tutup=True, ujung=(True, True), uv=6.0, cermin=True, sudut=38.0,
    )

    # 5) Flush Porsche Stuttgart Crest on front carbon nose
    _build_porsche_crest()


# ================================================================ 2. SPATBOR DEPAN + SPATBOR ATAS (FROG-EYE BARREL + OPEN WAKE + ARCH LOUVERS)
def _z_fender_outer(s):
    """Outer top shoulder curve z(s) of Spatbor_Depan on SISI:
    Rises smoothly from DEPAN_M front cheek (s=-0.68, z=0.585) over the frog-eye barrel
    and front wheel arch brow (z~0.805) cleanly into DOOR_FRONT_SZ[0]=(0.425, 0.822).
    """
    s_arr = np.asarray(s, float)
    sk = [-0.72, -0.68, -0.58, -0.44, -0.25, -0.05,  0.15,  0.32,  0.425]
    zk = [ 0.555, 0.585, 0.652, 0.728, 0.782, 0.805, 0.814, 0.819, 0.822]
    return common.pchip(sk, zk, s_arr)


def _fender_crown_z(x, s):
    """Smooth analytical 911 frog-eye front fender barrel bridging KAPM(x_hood, s) to SISI(s, _z_fender_outer(s))."""
    x = np.asarray(x, float)
    s = np.asarray(s, float)
    x0 = np.interp(s, [p[1] for p in HOOD_EDGE_XS], [p[0] for p in HOOD_EDGE_XS])
    z0 = KAPM.f(np.c_[x0, s])
    z1 = _z_fender_outer(s)
    x1 = SISI.f(np.c_[s, z1])

    span = np.maximum(x1 - x0, 0.05)
    u = np.clip((x - x0) / span, 0.0, 1.0)

    # Iconic Porsche 911 raised rounded frog-eye fender tube crown!
    # Peaks strongly around headlamp rear-top (s=-0.45) and crowns smoothly above the front wheel louvers (s=0.0),
    # tapering seamlessly to zero at the cowl/door beltline (s=0.40) and nose front (s=-0.76).
    s_env = (
        0.070 * np.exp(-((s + 0.44) / 0.24) ** 2)
        + 0.036 * np.exp(-((s - 0.02) / 0.28) ** 2)
    ) * mulus((s + 0.82) / 0.14) * mulus((0.43 - s) / 0.16)
    crown = s_env * (np.sin(u * math.pi) ** 1.12)
    return z0 * (1.0 - u) + z1 * u + crown


FENDER_TOP_M = MedanFunc("T", _fender_crown_z)


def _headlamp_ellipse_xs(n=36, scale=1.0):
    """Canonical elliptical headlamp opening in (x, s) matching HEADLAMP_SPEC."""
    hl = HEADLAMP_SPEC
    xc = hl["x_center"]
    sc = hl["s_center"]
    rx = hl["rx"] * scale
    # Projected plan-view semi-axis along tilted frog-eye barrel (ry * cos(38 deg) ~ 0.132)
    rs = hl["ry"] * math.cos(math.radians(hl["tilt_deg"])) * 0.96 * scale
    yaw = math.radians(hl["yaw_out_deg"] * 0.45)
    cy, sy = math.cos(yaw), math.sin(yaw)
    pts = []
    for k in range(n):
        a = k * math.tau / n
        lx = math.cos(a) * rx
        ls = math.sin(a) * rs
        # Slight outward yaw following front fender plan-view wrap
        x = xc + lx * cy - ls * sy
        s = sc + lx * sy + ls * cy
        pts.append((x, s))
    return pts


def _arch_f_s_rear(z):
    """Rear edge s of ARCH_F_SZ at height z."""
    dz = clamp(z - Z_AS_F, -R_ARCH_F * 0.99, R_ARCH_F * 0.99)
    return math.sqrt(max(R_ARCH_F * R_ARCH_F - dz * dz, 0.0))


def spatbor_depan():
    """Proud frog-eye front fenders with OPEN trailing wheel-well channel + elliptical headlamp collar + 5-slat top louvers."""
    # --- 1) Spatbor_Depan on SISI: wraps front & top of ARCH_F_SZ, OPENING CLEANLY behind front wheel below z=0.635! ---
    z_front_top = _scalar(_z_fender_outer(-0.680))  # 0.585
    front_seam = [(_s_intersect_depan_sisi(z), float(z)) for z in np.linspace(0.115, z_front_top, 10)]

    # Upper fender outer shoulder sweeping smoothly back to DOOR_FRONT_SZ[0]=(0.425, 0.822)
    s_top_start = front_seam[-1][0]
    s_top = np.linspace(s_top_start, DOOR_FRONT_SZ[0][0], 20)
    top_edge = [(float(s), _scalar(_z_fender_outer(s))) for s in s_top]
    top_edge[-1] = DOOR_FRONT_SZ[0]

    # Upper trailing bridge behind wheel arch ONLY down to z = 0.635 (opening cleanly into aero wake channel below!)
    z_open = 0.635
    s_door_open = float(np.interp(z_open, [p[1] for p in reversed(DOOR_FRONT_SZ)], [p[0] for p in reversed(DOOR_FRONT_SZ)]))
    s_arch_open = _arch_f_s_rear(z_open)  # ~0.240 (right in 0.24..0.28!)

    upper_bridge_rear = [
        (0.419, 0.735),
        (s_door_open, z_open),
    ]
    # Clean horizontal aero-wake soffit edge going forward to top-rear of ARCH_F_SZ
    wake_soffit = [
        (0.5 * (s_door_open + s_arch_open), z_open + 0.002),
        (s_arch_open, z_open),
    ]

    # Follow ARCH_F_SZ forward (reversed) from (s_arch_open, z_open) -> top -> front bottom (-0.293, 0.110)
    arch_rev = list(reversed(ARCH_F_SZ))
    arch_keep = [(s, z) for s, z in arch_rev if not (s > s_arch_open and z < z_open)]

    contour_fender = front_seam[:-1] + top_edge + upper_bridge_rear + wake_soffit + arch_keep

    lembar(
        "Spatbor_Depan", SISI, contour_fender,
        mat="Cat",
        celah=0.0018, r=0.0020, sisip=0.012, h=0.020,
        cermin=True,
    )

    # --- Dark Inner Wheel-Arch Bulkhead & Wake Channel Return Cap (Gelap, zero hollow backfaces!) ---
    # (a) Underside return flange under the z=0.635 upper fender bridge
    so_rings = []
    for sv in np.linspace(s_arch_open - 0.012, s_door_open + 0.004, 10):
        xs = _scalar(SISI.f([[sv, z_open]]))
        so_rings.append([
            (xs - 0.004, float(sv), z_open + 0.004),
            (xs - 0.008, float(sv), z_open - 0.006),
            (xs - 0.065, float(sv), z_open - 0.012),
            (xs - 0.115, float(sv), z_open - 0.002),
        ])
    loft("Spatbor_Soffit_Belakang", so_rings, "Gelap", cermin=True, sudut=45.0)

    # (b) Dark recessed inner wheelhouse / A-pillar bulkhead wall behind front wheel (s=0.33..0.405, z=0.12..0.64)
    # Tucks strictly behind Agent 2's vertical aero side-blade & meets front door jamb cleanly!
    bh_rings = []
    for zv in np.linspace(0.122, z_open + 0.010, 14):
        s_door = float(np.interp(zv, [p[1] for p in reversed(DOOR_FRONT_SZ)], [p[0] for p in reversed(DOOR_FRONT_SZ)]))
        x_door = _scalar(SISI.f([[s_door, zv]]))
        bh_rings.append([
            (x_door - 0.140, s_door - 0.085, float(zv)),
            (x_door - 0.085, s_door - 0.060, float(zv)),
            (x_door - 0.042, s_door - 0.025, float(zv)),
            (x_door - 0.008, s_door + 0.004, float(zv)),
        ])
    loft("Spatbor_Sekat_Belakang", bh_rings, "Gelap", cermin=True, sudut=45.0)

    # --- 2) Spatbor_Atas on FENDER_TOP_M: Bridges HOOD_EDGE_XS -> SISI with Headlamp Oval & 5-Slat Arch Louvers ---
    # Exact analytical DEPAN_M x FENDER_TOP_M front edge so ZERO triangular gap exists below headlamps!
    def _solve_depan_ft(x_val):
        zs_g = np.linspace(0.42, 0.66, 260)
        xx = np.full_like(zs_g, float(x_val))
        ss_d = DEPAN_M.f(np.c_[xx, zs_g])
        zs_f = FENDER_TOP_M.f(np.c_[xx, ss_d])
        idx = int(np.argmin(np.abs(zs_g - zs_f)))
        return float(ss_d[idx]), float(zs_g[idx])

    # Inner hood seam all the way forward to (0.455, -0.888) meeting Kap_Mesin nose corner cleanly!
    s_in = np.linspace(-0.888, 0.375, 28)
    inner_edge = [(_x_hood_edge(s), float(s)) for s in s_in]

    # Outer SISI shoulder edge from s=-0.680 back to s=0.425
    s_out = np.linspace(-0.680, 0.425, 24)
    outer_edge = [(_scalar(SISI.f([[s, _scalar(_z_fender_outer(s))]])), float(s)) for s in s_out]

    # Front nose seam tracing EXACT DEPAN_M x FENDER_TOP_M intersection from hood corner (0.455, -0.888) -> SISI corner!
    x_ft_end = outer_edge[0][0]
    front_top_edge = [inner_edge[0]]
    for xv in np.linspace(0.505, x_ft_end, 14):
        s_hit, _ = _solve_depan_ft(xv)
        # Keep strictly on or behind DEPAN_M nose cap while smoothly joining (0.455, -0.888)
        front_top_edge.append((float(xv), float(s_hit)))
    front_top_edge[-1] = outer_edge[0]

    # Rear seam connecting hood rear corner (0.735, 0.375) cleanly to door top corner (x_out_end, 0.425)
    rear_top_edge = [
        inner_edge[-1],
        (0.5 * (inner_edge[-1][0] + outer_edge[-1][0]), 0.400),
        outer_edge[-1],
    ]

    contour_top = inner_edge + rear_top_edge[1:-1] + list(reversed(outer_edge)) + list(reversed(front_top_edge[1:-1]))

    # Smooth Shark Blue front-nose bridge lip sealing the 2-3 cm nose seam between Bumper_Depan and Kap_Mesin/Spatbor_Atas
    # (Eliminates any remaining dark crescent under the outer hood corner & below headlamps!)
    nose_bridge_rows = []
    for xv in np.linspace(0.415, x_ft_end - 0.008, 16):
        # Front edge on Bumper_Depan upper ridge (matching muka_buntut._solve_front_upper_ridge)
        zs_g = np.linspace(0.40, 0.64, 220)
        xx = np.full_like(zs_g, float(xv))
        ss_d = DEPAN_M.f(np.c_[xx, zs_g])
        zk_g = KAPM.f(np.c_[xx, ss_d])
        zf_g = FENDER_TOP_M.f(np.c_[xx, ss_d])
        ik = int(np.argmin(np.abs(zs_g - zk_g)))
        ifn = int(np.argmin(np.abs(zs_g - zf_g)))
        w_b = float(mulus((xv - 0.455) / 0.105))
        z_front = float(zs_g[ik]) * (1.0 - w_b) + float(zs_g[ifn]) * w_b
        z_front = min(z_front, 0.585)
        s_front = _scalar(DEPAN_M.f([[xv, z_front]]))

        # Rear edge tucked 18 mm cleanly under Kap_Mesin / Spatbor_Atas surface
        s_back = s_front + 0.048
        z_back = _scalar(KAPM.f([[xv, s_back]])) * (1.0 - w_b) + _scalar(FENDER_TOP_M.f([[xv, s_back]])) * w_b

        row = []
        for u in np.linspace(0.0, 1.0, 6):
            sv = s_front + (s_back - s_front) * u
            # Slight downward roll at front edge to blend flush into Bumper_Depan top fillet
            zv = z_front * (1.0 - u) + z_back * u - 0.003 * (1.0 - u) - 0.004 * u + 0.003 * math.sin(u * math.pi)
            row.append((float(xv), float(sv), float(zv)))
        nose_bridge_rows.append(row)
    loft("Spatbor_Hidung_Jembatan", nose_bridge_rows, "Cat", cermin=True, sudut=58.0, tebal=0.003)

    # Hole A: Clean elliptical opening matching HEADLAMP_SPEC
    hl_hole = _headlamp_ellipse_xs(n=36, scale=1.00)

    # Hole B: Iconic Top-of-Fender Carbon Arch Louver cutout above front wheel (s=-0.175..+0.235, x=0.725..0.888)
    louver_raw = [
        (0.725, -0.175),
        (0.875, -0.165),
        (0.888,  0.030),
        (0.876,  0.228),
        (0.752,  0.235),
        (0.732,  0.030),
    ]
    louver_hole = bulat(louver_raw, r=0.018, n=4)

    # Hole C (RIGHT +X ONLY): Subtle Porsche 911 flush fuel filler door between headlamp and louvers (s=-0.39..-0.24)
    fuel_poly = bulat(
        [(0.662, -0.388), (0.788, -0.380), (0.796, -0.248), (0.674, -0.252)],
        r=0.020, n=4,
    )

    # Right (+X) Spatbor_Atas with headlamp + arch louver + fuel door cutout
    lembar(
        "Spatbor_Atas_Kanan", FENDER_TOP_M, contour_top,
        lubang=[hl_hole, louver_hole, fuel_poly],
        mat="Cat",
        celah=0.0014, r=0.0018, sisip=0.010, h=0.018,
        cermin=False,
    )
    # Flush painted fuel filler lid + dark recessed groove pocket (+X ONLY)
    lembar(
        "Tutup_Bensin", FENDER_TOP_M, fuel_poly,
        mat="Cat",
        celah=0.0018, r=0.0015, sisip=0.008, h=0.016,
        cermin=False,
    )
    fp_arr = np.array(fuel_poly, float)
    fp_cen = fp_arr.mean(0)
    fp_tray = fp_cen + (fp_arr - fp_cen) * 1.09
    lembar(
        "Kantong_Bensin", FENDER_TOP_M, [tuple(p) for p in fp_tray],
        mat="Gelap",
        naik=-0.012, r=0.0, celah=0.0, sisip=0.0, h=0.018,
        cermin=False,
    )

    # Left (-X) Spatbor_Atas cleanly mirrored without fuel door, preserving exact analytical normals
    atas_kiri = lembar(
        "Spatbor_Atas_Kiri", FENDER_TOP_M, contour_top,
        lubang=[hl_hole, louver_hole],
        mat="Cat",
        celah=0.0014, r=0.0018, sisip=0.010, h=0.018,
        cermin=False,
    )
    _mirror_obj_to_left_only(atas_kiri)

    # --- Alis_Lampu_Depan: Sculpted Rolled Perimeter Collar Hugging Oval PDLS+ Headlamp (ZERO gap!) ---
    collar_rings = []
    for sc_r, dn in (
        (1.030,  0.0002),
        (1.005,  0.0010),
        (0.988, -0.0030),
        (0.976, -0.0110),
        (0.968, -0.0240),
    ):
        pts_e = _headlamp_ellipse_xs(n=40, scale=sc_r)
        collar_rings.append([tuple(FENDER_TOP_M.X([p], dn)[0]) for p in pts_e])
    loft("Alis_Lampu_Depan", collar_rings, "Cat", tutup=True, cermin=True, sudut=52.0)

    # Slim black rubber perimeter seal tucked cleanly inside oval collar
    bm_gs = bmesh.new()
    pts_gs = [B(*FENDER_TOP_M.X([p], -0.0055)[0]) for p in _headlamp_ellipse_xs(n=40, scale=0.980)]
    add_tube(bm_gs, pts_gs, ellipse_2d(0.0045, 0.0045, 8), closed=True)
    new_obj("Karet_Lampu_Depan", bm_gs, "Karet", mirror=True, sharp_angle=45.0)

    # Deep recessed dark oval headlamp bucket backing (-0.115 m below FENDER_TOP_M, strictly behind Agent 3's optics!)
    bucket_rings = []
    for sc_r, dn in ((0.975, -0.022), (0.940, -0.068), (0.860, -0.115)):
        pts_e = _headlamp_ellipse_xs(n=32, scale=sc_r)
        bucket_rings.append([tuple(FENDER_TOP_M.X([p], dn)[0]) for p in pts_e])
    loft("Kantong_Lampu_Depan", bucket_rings, "Gelap", tutup=True, ujung=(False, True), cermin=True, sudut=45.0)

    # --- 3) Iconic 5-Slat Top-of-Fender Matte-Carbon Arch Louvers (above front wheel!) ---
    lv_arr = np.array(louver_hole, float)
    lv_cen = lv_arr.mean(0)
    lv_tray = lv_cen + (lv_arr - lv_cen) * 1.07

    # Deep dark wheel-well vent pocket & walls
    lembar(
        "Spatbor_Louver_Tray", FENDER_TOP_M, [tuple(p) for p in lv_tray],
        mat="Gelap",
        naik=-0.044, r=0.0, celah=0.0, sisip=0.0, h=0.020,
        cermin=True,
    )
    lv_bot = [tuple(FENDER_TOP_M.X([p], -0.044)[0]) for p in lv_tray]
    lv_top = [tuple(FENDER_TOP_M.X([p], -0.002)[0]) for p in lv_tray]
    loft("Spatbor_Louver_Dinding", [lv_bot, lv_top], "Gelap", tutup=True, cermin=True, sudut=38.0)

    # Slim sculpted Matte-Carbon perimeter surround bezel (proud +4.5 mm so curved black eyebrow pops in side view!)
    lv_bo = lv_cen + (lv_arr - lv_cen) * 1.045
    lv_bi = lv_cen + (lv_arr - lv_cen) * 0.905
    lembar(
        "Spatbor_Louver_Bezel", FENDER_TOP_M,
        [tuple(p) for p in lv_bo],
        lubang=[[tuple(p) for p in reversed(lv_bi)]],
        mat="Carbon_Matte",
        naik=0.0042, r=0.0020, celah=0.0, sisip=0.010, h=0.016,
        cermin=True, uv=7.0,
    )

    # 5 crisp angled Matte-Carbon louver slats venting air straight up & rearward out of front wheel arch
    s_slats = np.linspace(-0.125, 0.175, 5)
    for idx, sc in enumerate(s_slats):
        t_s = clamp((sc + 0.175) / 0.410, 0.0, 1.0)
        x_in = 0.733 + 0.022 * t_s
        x_out = 0.870 + 0.012 * math.sin(t_s * math.pi)
        chord = 0.052
        thick = 0.0046
        # Airfoil louver pitched open rearward: front edge low (-0.024) -> trailing lip proud (+0.0085)!
        prof = [
            (-0.50 * chord, -0.0240),
            (-0.18 * chord, -0.0110 + thick * 0.55),
            ( 0.22 * chord,  0.0010 + thick * 0.55),
            ( 0.50 * chord,  0.0085),
            ( 0.46 * chord,  0.0080 - thick * 0.65),
            ( 0.16 * chord, -0.0020 - thick * 0.60),
            (-0.22 * chord, -0.0145 - thick * 0.55),
            (-0.48 * chord, -0.0255),
        ]
        rings = []
        for x in np.linspace(x_in, x_out, 10):
            ring = [tuple(FENDER_TOP_M.X([[x, sc + ds]], dn)[0]) for ds, dn in prof]
            rings.append(ring)
        loft(
            f"Spatbor_Louver_Sirip_{idx + 1}", rings, "Carbon_Matte",
            tutup=True, ujung=(True, True), uv=7.0, cermin=True, sudut=36.0,
        )


# ================================================================ 3. PINTU (CONCAVE DOORS + FLUSH 992 HANDLES + GT3 RS SIDE DECAL)
def _build_gt3rs_side_decals():
    """Conformal left-to-right `GT3 RS` side decals on +X (right) and -X (left) conforming to SISI(+0.0018)."""
    s_front, s_rear = 0.440, 2.020
    z_bot, z_top = 0.165, 0.375
    ns, nz = 48, 12

    # --- RIGHT SIDE (+X): viewed from +X, visual-LEFT is REAR (s=2.02 -> u=0), visual-RIGHT is FRONT (s=0.44 -> u=1) ---
    bm_r = bmesh.new()
    uv_r = bm_r.loops.layers.uv.new("UVMap")
    s_vals_r = np.linspace(s_rear, s_front, ns)
    z_vals = np.linspace(z_bot, z_top, nz)
    grid_r = []
    for j, zv in enumerate(z_vals):
        v_t = j / (nz - 1)
        row = []
        for i, sv in enumerate(s_vals_r):
            u_t = i / (ns - 1)
            p = SISI.X([[sv, zv]], 0.0018)[0]
            row.append((bm_r.verts.new(B(p[0], p[1], p[2])), u_t, v_t))
        grid_r.append(row)

    for j in range(nz - 1):
        for i in range(ns - 1):
            v00, u00, w00 = grid_r[j][i]
            v10, u10, w10 = grid_r[j][i + 1]
            v11, u11, w11 = grid_r[j + 1][i + 1]
            v01, u01, w01 = grid_r[j + 1][i]
            # Edge1 (s decreasing -> +Y), Edge2 (+Z) -> normal (+1, 0, 0) = strictly +X outward!
            f = bm_r.faces.new((v00, v10, v11, v01))
            for loop, uv_pt in zip(f.loops, ((u00, w00), (u10, w10), (u11, w11), (u01, w01))):
                loop[uv_r].uv = uv_pt
            f.smooth = True
    bm_r.normal_update()
    if sum(f.normal.x for f in bm_r.faces) < 0:
        bmesh.ops.reverse_faces(bm_r, faces=bm_r.faces)
    new_obj("Decal_GT3RS_Kanan", bm_r, "Decal_GT3RS", sharp_angle=60.0)

    # --- LEFT SIDE (-X): viewed from -X, visual-LEFT is FRONT (s=0.44 -> u=0), visual-RIGHT is REAR (s=2.02 -> u=1) ---
    bm_l = bmesh.new()
    uv_l = bm_l.loops.layers.uv.new("UVMap")
    s_vals_l = np.linspace(s_front, s_rear, ns)
    grid_l = []
    for j, zv in enumerate(z_vals):
        v_t = j / (nz - 1)
        row = []
        for i, sv in enumerate(s_vals_l):
            u_t = i / (ns - 1)
            p = SISI.X([[sv, zv]], 0.0018)[0]
            # Mirror x -> -p[0] for left side (-X)
            row.append((bm_l.verts.new(B(-p[0], p[1], p[2])), u_t, v_t))
        grid_l.append(row)

    for j in range(nz - 1):
        for i in range(ns - 1):
            v00, u00, w00 = grid_l[j][i]
            v10, u10, w10 = grid_l[j][i + 1]
            v11, u11, w11 = grid_l[j + 1][i + 1]
            v01, u01, w01 = grid_l[j + 1][i]
            # Edge1 (s increasing -> -Y), Edge2 (+Z) -> normal (-1, 0, 0) = strictly -X outward!
            f = bm_l.faces.new((v00, v10, v11, v01))
            for loop, uv_pt in zip(f.loops, ((u00, w00), (u10, w10), (u11, w11), (u01, w01))):
                loop[uv_l].uv = uv_pt
            f.smooth = True
    bm_l.normal_update()
    if sum(f.normal.x for f in bm_l.faces) > 0:
        bmesh.ops.reverse_faces(bm_l, faces=bm_l.faces)
    new_obj("Decal_GT3RS_Kiri", bm_l, "Decal_GT3RS", sharp_angle=60.0)


def pintu():
    """Class-A sculpted concave doors + flush 992 horizontal pull handles + GT3 RS side graphics."""
    s_top = np.linspace(DOOR_FRONT_SZ[0][0], DOOR_REAR_SZ[0][0], 20)
    z0_err = DOOR_FRONT_SZ[0][1] - _scalar(z_belt(DOOR_FRONT_SZ[0][0]))
    z1_err = DOOR_REAR_SZ[0][1] - _scalar(z_belt(DOOR_REAR_SZ[0][0]))
    top_edge = [
        (float(s), _scalar(z_belt(s)) + z0_err * (1.0 - k / 19.0) + z1_err * (k / 19.0))
        for k, s in enumerate(s_top)
    ]

    rear_edge = list(DOOR_REAR_SZ[1:])
    front_edge = list(reversed(DOOR_FRONT_SZ[1:]))
    door_contour = top_edge + rear_edge + front_edge

    # Crisp 992 flush horizontal pull-bar door handle recess (s=1.36..1.52, z=0.755)
    handle_hole = bulat(
        [(1.360, 0.740), (1.520, 0.742), (1.520, 0.770), (1.360, 0.768)],
        r=0.008, n=4,
    )

    lembar(
        "Pintu", SISI, door_contour,
        lubang=[handle_hole],
        mat="Cat",
        celah=0.0018, r=0.0020, sisip=0.012, h=0.022,
        cermin=True,
    )

    # Dark recessed slot behind flush 992 handle
    h_arr = np.array(handle_hole, float)
    h_cen = h_arr.mean(0)
    h_tray = h_cen + (h_arr - h_cen) * 1.12
    lembar(
        "Pintu_Kantong_Handle", SISI, [tuple(p) for p in h_tray],
        mat="Gelap",
        naik=-0.016, r=0.0, celah=0.0, sisip=0.0, h=0.016,
        cermin=True,
    )
    hr_in = [tuple(SISI.X([p], -0.016)[0]) for p in h_tray]
    hr_out = [tuple(SISI.X([p], -0.002)[0]) for p in h_tray]
    loft("Pintu_Dinding_Handle", [hr_in, hr_out], "Gelap", tutup=True, cermin=True, sudut=38.0)

    # Sleek flush-fitting 992 horizontal painted pull bar ("Cat")
    s_bar = np.linspace(1.364, 1.516, 14)
    bar_rings = []
    for k, sv in enumerate(s_bar):
        t = k / 13.0
        arch = math.sin(t * math.pi) ** 0.45
        n_out = 0.0025 + 0.0038 * arch
        n_in = -0.0065 + 0.0020 * arch
        hz = 0.0110 + 0.0012 * arch
        zc = 0.7545 + 0.0015 * t
        ring = []
        for a in np.linspace(0.0, math.tau, 12, endpoint=False):
            ca, sa = math.cos(a), math.sin(a)
            sq_z = math.copysign(abs(sa) ** 0.78, sa)
            dn = 0.5 * (n_out + n_in) + 0.5 * (n_out - n_in) * ca
            dz = hz * sq_z
            ring.append(tuple(SISI.X([[sv, zc + dz]], dn)[0]))
        bar_rings.append(ring)
    loft("Handle_Pintu", bar_rings, "Cat", tutup=True, ujung=(True, True), cermin=True, sudut=42.0)

    # Conformal `GT3 RS` side decals (both +X and -X, reading left-to-right on both sides!)
    _build_gt3rs_side_decals()


# ================================================================ 4. BODI SAMPING + SIDE INTAKE SCOOP + BAHU BELAKANG + DUCKTAIL
def _z_rear_shoulder(s):
    """Smoothly rolling 911 widebody rear quarter upper shoulder height tapering gracefully to rear tail."""
    s_arr = np.asarray(s, float)
    zb = z_belt(s_arr)
    t_roll = mulus((s_arr - 2.98) / 0.32)
    return zb - 0.022 * (t_roll ** 1.45)


def _bodi_samping_contour():
    """Continuous Class-A A-pillar, cant rail, iconic 911 teardrop C-pillar, and muscular rear quarter panel."""
    tl = TAILLAMP_SPEC
    s_tl_top = _s_intersect_belakang_sisi(0.882)     # ~3.289
    s_tl_hi = _s_intersect_belakang_sisi(tl["z_outer_high"])  # ~3.293
    s_tl_lo = _s_intersect_belakang_sisi(tl["z_outer_low"])   # ~3.315
    s_wrap = tl["s_wrap_front"]                               # 3.165

    # 1) Upper outer profile: A-pillar -> arched roof cant rail -> sweeping 911 fastback C-pillar -> rear quarter top
    upper = [DOOR_FRONT_SZ[0]]  # (0.425, 0.822)
    for s in np.linspace(0.450, 2.920, 42):
        z = max(_scalar(z_roof_rail(min(s, 3.04))), _scalar(z_belt(s)))
        upper.append((float(s), z))
    for s in np.linspace(2.920, s_tl_top, 12)[1:]:
        upper.append((float(s), _scalar(_z_rear_shoulder(s))))

    # 2) Rear corner edge hugging TAILLAMP_SPEC notch, then cutting cleanly behind rear wheel (s=2.95..3.16)
    rear_edge = [
        (s_tl_hi, tl["z_outer_high"]),
        (s_wrap, tl["z_outer_high"]),
        (s_wrap, 0.5 * (tl["z_outer_high"] + tl["z_outer_low"])),
        (s_wrap, tl["z_outer_low"]),
        (s_tl_lo, tl["z_outer_low"]),
        (3.155, 0.720),
        (3.120, 0.630),
        (2.990, 0.545),
        (2.955, 0.360),
        (2.860, 0.220),
    ]

    # 3) Rear wheel arch ARCH_R_SZ (reversed: rear -> top -> front bottom)
    arch_rev = list(reversed(ARCH_R_SZ))
    arch_cut = []
    passed_top = False
    for s, z in arch_rev:
        if s <= WB:
            passed_top = True
        if passed_top or z >= 0.215:
            arch_cut.append((s, z))

    # 4) Lower sill forward to DOOR_REAR_SZ[-1], then up DOOR_REAR_SZ
    door_rear_up = list(reversed(DOOR_REAR_SZ))

    # 5) Continuous iconic 911 teardrop DLO cutout tracing DLO_QUARTER_SZ + DLO_DOOR_SZ back to A-pillar base
    dlo_inner = [
        (1.688, 0.880),
        (2.055, 0.914),
        (2.385, 0.948),
        (2.425, 0.985),
        (2.345, 1.046),
        (2.165, 1.132),
        (1.940, 1.202),
        (1.688, 1.234),
        (1.655, 1.236),
        (1.415, 1.248),
        (1.065, 1.210),
        (0.790, 1.055),
        (0.515, 0.836),
    ]

    return upper + rear_edge + arch_cut + door_rear_up + dlo_inner


def _build_side_intake_scoop(intake_hole):
    """Hollow rear-quarter side air intake duct + dark mesh + protruding Matte-Carbon scoop lip."""
    i_arr = np.array(intake_hole, float)
    i_cen = i_arr.mean(0)
    i_tray = i_cen + (i_arr - i_cen) * 1.07

    # Deep dark recessed intake duct walls plunging -0.068 m inward
    w_rings = []
    for dn, sc_f in ((-0.003, 1.06), (-0.028, 1.02), (-0.068, 0.94)):
        pts_l = i_cen + (i_arr - i_cen) * sc_f
        w_rings.append([tuple(SISI.X([p], dn)[0]) for p in pts_l])
    loft("Intake_Samping_Dinding", w_rings, "Gelap", tutup=True, cermin=True, sudut=38.0)

    # Dark intake duct back floor
    lembar(
        "Intake_Samping_Lantai", SISI, [tuple(p) for p in (i_cen + (i_arr - i_cen) * 0.95)],
        mat="Gelap",
        naik=-0.068, r=0.0, celah=0.0, sisip=0.0, h=0.020,
        cermin=True,
    )

    # Recessed metallic dark grille bars inside intake duct (dn=-0.026)
    bm_gr = bmesh.new()
    for zv in np.linspace(0.585, 0.780, 7):
        t = (zv - 0.56) / 0.25
        sa = 1.732 + 0.065 * t
        sb = 1.860 + 0.065 * t
        pts = [B(*SISI.X([[sv, zv]], -0.026)[0]) for sv in np.linspace(sa, sb, 6)]
        add_tube(bm_gr, pts, rounded_rect_2d(0.0040, 0.0065, 0.001, seg=2), closed=False, cap=True)
    for sv_off in (0.045, 0.090):
        pts = [B(*SISI.X([[1.735 + 0.065 * t + sv_off, 0.575 + 0.215 * t]], -0.030)[0]) for t in np.linspace(0.0, 1.0, 6)]
        add_tube(bm_gr, pts, rounded_rect_2d(0.0035, 0.0045, 0.001, seg=2), closed=False, cap=True)
    new_obj("Intake_Samping_Gril", bm_gr, "Kisi_Gril", mirror=True, sharp_angle=45.0)

    # Sculpted Protruding Matte-Carbon Air Scoop Frame Lip (Carbon_Matte, uv=7.0)
    # Flares proudly outward (+18 mm) along rear catching edge to scoop high-pressure side airflow,
    # tapering flush into SISI along front leading lip!
    s_min = float(i_arr[:, 0].min())
    s_max = float(i_arr[:, 0].max())
    lip_rings = []
    # 5 cross-section stations from inner duct throat -> outer flared lip -> body-flush outer flange
    for sc_xy, dn_base, dn_rear_flare in (
        (0.95, -0.020, 0.000),
        (0.97, -0.004, 0.012),
        (1.01,  0.003, 0.019),
        (1.07,  0.002, 0.015),
        (1.13, -0.002, 0.000),
    ):
        ring = []
        for p in i_arr:
            u_rear = clamp((p[0] - s_min) / max(s_max - s_min, 1e-4), 0.0, 1.0)
            # Rear half flares proudly outward like a motorsport air scoop
            flare = dn_rear_flare * (float(mulus((u_rear - 0.18) / 0.72)) ** 1.15)
            q = i_cen + (p - i_cen) * sc_xy
            # Pull outer rear edge slightly further rearward (+s) for sleek sculpted wrap
            q_s = q[0] + 0.012 * (sc_xy - 0.95) * u_rear
            ring.append(tuple(SISI.X([[q_s, q[1]]], dn_base + flare)[0]))
        lip_rings.append(ring)
    loft(
        "Intake_Samping_Bingkai", lip_rings, "Carbon_Matte",
        tutup=True, cermin=True, uv=7.0, sudut=42.0,
    )


def _build_ducktail_992():
    """Integrated solid Shark Blue upturned rear ducktail spoiler lip seamlessly rooted into DECK_M & rear tail cap
    (s=3.24..BELAKANG_M x DECK_M, |x|<=0.68, ~36 mm upturned kick, ZERO hollow underside air slot!).
    """
    nx = 31
    xs = np.linspace(-0.685, 0.685, nx)
    duck_rings = []
    for xv in xs:
        ax = abs(xv)
        u_end = clamp(ax / 0.685, 0.0, 1.0)
        # Smooth end taper blending organically into Bahu_Belakang rear haunches
        end_env = float(mulus((1.0 - u_end) / 0.24)) ** 0.78
        # Match BELAKANG_M x DECK_M trailing edge (3.475 center -> 3.363 at |x|=0.68)
        s0 = 3.242 - 0.032 * (u_end ** 2)
        s1 = 3.474 - 0.112 * (u_end ** 2)
        lift = 0.036 * (0.18 + 0.82 * end_env)

        z0 = _scalar(DECK_M.f([[xv, s0]]))
        z1_base = _scalar(DECK_M.f([[xv, s1]]))
        z_tip = z1_base + lift

        # Upper concave ski-jump aerodynamic ramp kicking cleanly upward to crisp trailing lip
        top_pts = []
        for k in range(6):
            t = k / 5.0
            sv = s0 + (s1 - s0) * t
            z_deck = _scalar(DECK_M.f([[xv, sv]]))
            zv = z_deck + lift * (t ** 1.65) + 0.003 * math.sin(t * math.pi) * end_env
            top_pts.append((float(xv), float(sv), float(zv)))

        # Solid integrated rear drop wall descending flush into Bumper_Belakang_Atas & rooted below DECK_M (NO gap!)
        s_mid = s0 + (s1 - s0) * 0.55
        z_mid_base = _scalar(DECK_M.f([[xv, s_mid]]))
        bot_pts = [
            (float(xv), float(s1 + 0.004), float(z_tip - 0.006 * (0.4 + 0.6 * end_env))),
            (float(xv), float(s1 + 0.002), float(z_tip - 0.015 * (0.4 + 0.6 * end_env))),
            (float(xv), float(s1 - 0.004), float(z1_base - 0.006)),
            (float(xv), float(s1 - 0.016), float(z1_base - 0.018)),
            (float(xv), float(s_mid),      float(z_mid_base - 0.016)),
            (float(xv), float(s0 + 0.004), float(z0 - 0.012)),
        ]
        duck_rings.append(top_pts + bot_pts)

    loft("Ducktail_992", duck_rings, "Cat", tutup=True, ujung=(True, True), cermin=False, sudut=42.0)


def bodi_samping():
    """Continuous A-pillar, cant rail, 911 teardrop C-pillar, wide rear hips, side intake, haunch shoulder & ducktail."""
    contour = _bodi_samping_contour()
    intake_hole = bulat(SIDE_INTAKE_SZ, r=0.016, n=4)

    # Right side (+X)
    lembar(
        "Bodi_Samping_Kanan", SISI, contour,
        lubang=[intake_hole],
        mat="Cat",
        celah=0.0018, r=0.0020, sisip=0.012, h=0.022,
        cermin=False,
    )
    # Left side (-X) cleanly mirrored preserving exact analytical split normals
    kiri = lembar(
        "Bodi_Samping_Kiri", SISI, contour,
        lubang=[intake_hole],
        mat="Cat",
        celah=0.0018, r=0.0020, sisip=0.012, h=0.022,
        cermin=False,
    )
    _mirror_obj_to_left_only(kiri)

    # Hollow rear quarter side intake duct, mesh & Matte-Carbon protruding scoop bezel
    _build_side_intake_scoop(intake_hole)

    # Dark inner rear wheelhouse lip return flange (prevents hollow backface behind rear arch!)
    rh_rings = []
    for zv in np.linspace(0.22, 0.65, 10):
        s_edge = float(np.interp(zv, [0.22, 0.36, 0.545, 0.63], [2.86, 2.955, 2.990, 3.120]))
        xs = _scalar(SISI.f([[s_edge, zv]]))
        rh_rings.append([
            (xs - 0.004, s_edge + 0.002, float(zv)),
            (xs - 0.065, s_edge - 0.025, float(zv)),
            (xs - 0.130, s_edge - 0.055, float(zv)),
        ])
    loft("Spatbor_Belakang_Sekat", rh_rings, "Gelap", cermin=True, sudut=45.0)

    # --- Pangkal_Pilar_A: Smoothly closes A-pillar base transition between SISI and ATAP (s=0.375..0.520) ---
    ap_rings = []
    for k, sv in enumerate(np.linspace(0.375, 0.520, 14)):
        t = k / 13.0
        xr = _scalar(x_roof_rail(sv))
        zr = _scalar(z_roof_rail(sv))
        zb = _scalar(z_belt(sv))
        z_top = max(zr, zb)
        xs = _scalar(SISI.f([[sv, z_top]]))
        ring = []
        for u in np.linspace(0.0, 1.0, 10):
            xv = xr * (1.0 - u) + xs * u
            zv = zr * (1.0 - u) + z_top * u + 0.003 * math.sin(u * math.pi) * (1.0 - t)
            ring.append((float(xv), float(sv), float(zv)))
        ap_rings.append(ring)
    loft("Pangkal_Pilar_A", ap_rings, "Cat", cermin=True, sudut=58.0)

    # --- Bahu_Belakang: Smoothly sculpted 911 rear fastback-to-haunch shoulder loft (ZERO boxy corners!) ---
    s_in_end = 3.360
    s_out_end = _s_intersect_belakang_sisi(0.882)  # ~3.289
    n_v, n_u = 34, 14
    bahu_rings = []
    for iv in range(n_v):
        v = iv / (n_v - 1)
        s_in = 2.420 + (s_in_end - 2.420) * v
        s_out = 2.420 + (s_out_end - 2.420) * v

        # Inner boundary transitions cleanly from rear glass edge (x_roof_rail) to louvered engine deck edge (0.565->0.515)
        w_dk = float(mulus((s_in - 2.680) / 0.160))
        x_gl = _scalar(x_roof_rail(min(s_in, 3.040)))
        z_gl = _scalar(ATAP.f([[x_gl, min(s_in, 2.860)]]))
        t_dk = clamp((s_in - 2.740) / max(s_in_end - 2.740, 0.01), 0.0, 1.0)
        x_dk = 0.568 * (1.0 - t_dk) + 0.510 * t_dk
        z_dk = _scalar(DECK_M.f([[x_dk, max(s_in, 2.660)]]))
        x_in = x_gl * (1.0 - w_dk) + x_dk * w_dk
        z_in = z_gl * (1.0 - w_dk) + z_dk * w_dk

        # Outer boundary hugs SISI muscular rear haunch shoulder
        z_out = max(_scalar(z_roof_rail(min(s_out, 3.04))) if s_out < 2.92 else 0.0, _scalar(_z_rear_shoulder(s_out)))
        x_out = _scalar(SISI.f([[s_out, z_out]]))

        ring = []
        for j in range(n_u):
            u = j / (n_u - 1)
            xv = x_in * (1.0 - u) + x_out * u
            sv_lin = s_in * (1.0 - u) + s_out * u
            w_rear = float(mulus((v - 0.62) / 0.38))
            z_est = z_in * (1.0 - u) + z_out * u
            s_bm = _scalar(BELAKANG_M.f([[xv, z_est]])) - 0.003
            sv = sv_lin * (1.0 - w_rear) + min(sv_lin, s_bm) * w_rear
            # Generous rounded rear-outer corner wrap
            corner_taper = float(mulus((v - 0.70) / 0.30)) * (u ** 1.75)
            sv -= 0.014 * corner_taper
            span = max(x_out - x_in, 0.0)
            dome = 0.011 * math.sin(u * math.pi) * clamp(span / 0.24, 0.0, 1.0) * (1.0 - 0.55 * float(mulus((v - 0.75) / 0.25)))
            zv = z_in * (1.0 - u) + z_out * u + dome
            if j == n_u - 1 and span > 0.02:
                zv -= 0.002
                xv = _scalar(SISI.f([[sv, zv]]))
            elif j >= n_u - 3 and corner_taper > 0.01:
                xv = min(xv, _scalar(SISI.f([[sv, zv]])))
            ring.append((float(xv), float(sv), float(zv)))
        bahu_rings.append(ring)
    loft("Bahu_Belakang", bahu_rings, "Cat", cermin=True, sudut=58.0)

    # Smooth curved waterfall fillet closing rear trailing edge of Bahu_Belakang down to taillight top (z=0.824)!
    rear_top_pts = bahu_rings[-1]
    ey_rings = []
    for k, (xv, sv_top, zv_top) in enumerate(rear_top_pts):
        z_bot = TAILLAMP_SPEC["z_outer_high"]  # 0.824
        s_bot = _scalar(BELAKANG_M.f([[xv, z_bot]])) - 0.001
        ring = []
        for frac in np.linspace(0.0, 1.0, 6):
            ang = frac * math.pi * 0.5
            zv = z_bot + (zv_top - z_bot) * math.cos(ang)
            sv = sv_top + (s_bot - sv_top) * math.sin(ang)
            x_lim = _scalar(SISI.f([[sv, zv]]))
            ring.append((min(float(xv), x_lim), float(sv), float(zv)))
        ey_rings.append(ring)
    loft("Bahu_Pojok_Belakang", ey_rings, "Cat", cermin=True, sudut=58.0)

    # Dark recessed backing strictly behind Agent 3's full-width 992 lightbar (-0.085 m inward!)
    tl_rings = []
    for xv in np.linspace(0.0, 0.855, 16):
        ring = []
        for zv in np.linspace(0.740, 0.830, 5):
            sb = _scalar(BELAKANG_M.f([[xv, zv]])) - 0.085
            xs_max = _scalar(SISI.f([[sb, zv]])) - 0.045
            ring.append((min(float(xv), xs_max), float(sb), float(zv)))
        tl_rings.append(ring)
    loft("Kantong_Lampu_Belakang", tl_rings, "Gelap", cermin=True, sudut=45.0)

    # Integrated Shark Blue Rear Ducktail Spoiler Lip
    _build_ducktail_992()


# ================================================================ 5. ATAP CARBON + CANT RAILS + TWIN ROOF AERO FINS
def atap():
    """Exposed 2x2 Weissach gloss Carbon roof framed by Shark Blue cant rails + twin Matte-Carbon roof aero fins."""
    s0, s1 = 1.045, 1.945
    s_side = np.linspace(s0, s1, 20)
    rail_w = 0.045

    # 1) Exposed Gloss 2x2 Weissach Carbon Roof Panel (|x| <= x_roof_rail(s) - 0.045, uv=6.0)
    r_carbon = [(_scalar(x_roof_rail(s)) - rail_w, float(s)) for s in s_side]
    l_carbon = [(-_scalar(x_roof_rail(s)) + rail_w, float(s)) for s in reversed(s_side)]
    lembar(
        "Atap_Carbon", ATAP, r_carbon + l_carbon,
        mat="Carbon",
        celah=0.0014, r=0.0018, sisip=0.010, h=0.020,
        cermin=False, uv=6.0,
    )

    # 2) Painted Shark Blue Cant Rails flanking the carbon roof cleanly out to SISI (x_roof_rail)
    r_inner = [(_scalar(x_roof_rail(s)) - rail_w, float(s)) for s in s_side]
    r_outer = [(_scalar(x_roof_rail(s)) + 0.002, float(s)) for s in reversed(s_side)]
    lembar(
        "Rel_Atap", ATAP, r_inner + r_outer,
        mat="Cat",
        celah=0.0012, r=0.0016, sisip=0.010, h=0.018,
        cermin=True,
    )

    # Slim gloss-black roof parting drip molding along the Carbon/Cant-Rail seam
    bm_m = bmesh.new()
    pts_m = [B(*ATAP.X([[_scalar(x_roof_rail(s)) - rail_w, s]], 0.0010)[0]) for s in np.linspace(s0, s1, 22)]
    add_tube(bm_m, pts_m, rounded_rect_2d(0.009, 0.0038, 0.0014, seg=2), closed=False, cap=True)
    new_obj("Lis_Atap", bm_m, "Cat_Hitam", mirror=True, sharp_angle=45.0)

    # 3) Twin 992 GT3 RS Matte-Carbon Roof Aero Flow-Diverter Fins (|x|=0.49, s=1.60..1.98, h up to 28 mm!)
    s_fin = np.linspace(1.600, 1.980, 18)
    x_fin = 0.488
    fin_rings = []
    for k, sv in enumerate(s_fin):
        t = k / 17.0
        # Sleek motorsport strake height: smoothly rises to 28 mm peak at t=0.82, crisp rear taper!
        if t < 0.82:
            h_f = 0.028 * (math.sin((t / 0.82) * math.pi * 0.5) ** 1.18)
        else:
            h_f = 0.028 * (1.0 - 0.72 * ((t - 0.82) / 0.18) ** 1.6)
        h_f = max(h_f, 0.0025)
        w_base = 0.0055 * (0.45 + 0.55 * math.sin(t * math.pi) ** 0.55)
        w_top = 0.0024 * (0.45 + 0.55 * math.sin(t * math.pi) ** 0.60)

        # Follow ATAP surface closely & embed -4 mm into roof for zero gap
        z0 = _scalar(ATAP.f([[x_fin, sv]])) - 0.004
        z_pk = _scalar(ATAP.f([[x_fin, sv]])) + h_f

        ring = []
        n_s = 6
        for i in range(n_s):
            v = i / (n_s - 1)
            hw = w_base * (1.0 - v) + w_top * v
            # Subtle inward cant matching 992 roof curvature
            x_shift = -0.004 * v
            zv = z0 + (z_pk - z0) * v
            ring.append((x_fin + x_shift + hw, float(sv), float(zv)))
        for i in range(n_s - 2, 0, -1):
            v = i / (n_s - 1)
            hw = w_base * (1.0 - v) + w_top * v
            x_shift = -0.004 * v
            zv = z0 + (z_pk - z0) * v
            ring.append((x_fin + x_shift - hw, float(sv), float(zv)))
        fin_rings.append(ring)

    loft(
        "Sirip_Atap", fin_rings, "Carbon_Matte",
        tutup=True, ujung=(True, True), uv=7.0, cermin=True, sudut=38.0,
    )


# ================================================================ 6. DECKLID BELAKANG (LOUVERED ENGINE GRILLE + SILVER STRAKES + RED ACCENTS)
def decklid_belakang():
    """Louvered matte-black engine deck grille between rear glass (s=2.74) and ducktail (s=3.26)
    with twin metallic central intake strakes (|x|=0.032) and twin red outer vertical accent bars (|x|=0.44).
    """
    s0, s1 = 2.745, 3.258

    def _x_deck_w(s):
        t = clamp((float(s) - s0) / (s1 - s0), 0.0, 1.0)
        return 0.572 * (1.0 - t) + 0.520 * t

    s_side = np.linspace(s0, s1, 14)
    r_out = [(_x_deck_w(s), float(s)) for s in s_side]
    l_out = [(-_x_deck_w(s), float(s)) for s in reversed(s_side)]
    deck_outer = bulat(r_out + l_out, r=0.024, n=4)

    # Inner louvered opening cutout (inset ~28 mm inside matte-black perimeter surround bezel)
    s_in = np.linspace(s0 + 0.024, s1 - 0.024, 12)
    r_in = [(_x_deck_w(s) - 0.032, float(s)) for s in s_in]
    l_in = [(-_x_deck_w(s) + 0.032, float(s)) for s in reversed(s_in)]
    deck_inner = bulat(r_in + l_in, r=0.020, n=4)

    # 1) Matte-black outer perimeter decklid surround bezel on DECK_M
    lembar(
        "Decklid_Bingkai", DECK_M, deck_outer,
        lubang=[deck_inner],
        mat="Plastik_Aero",
        naik=0.0010, r=0.0020, celah=0.0012, sisip=0.012, h=0.020,
        cermin=False,
    )

    # 2) Deep dark recessed engine bay floor + perimeter walls (-0.044 m below DECK_M)
    lembar(
        "Decklid_Lantai", DECK_M, deck_outer,
        mat="Gelap",
        naik=-0.044, r=0.0, celah=0.0, sisip=0.0, h=0.026,
        cermin=False,
    )
    dk_bot = [tuple(DECK_M.X([p], -0.044)[0]) for p in deck_inner]
    dk_top = [tuple(DECK_M.X([p], -0.003)[0]) for p in deck_inner]
    loft("Decklid_Dinding", [dk_bot, dk_top], "Gelap", tutup=True, cermin=False, sudut=38.0)

    # Recessed dark mesh bars underneath the longitudinal grille slats (dn=-0.026)
    bm_mesh = bmesh.new()
    for sv in np.linspace(s0 + 0.045, s1 - 0.045, 9):
        xm = _x_deck_w(sv) - 0.036
        pts = [B(*DECK_M.X([[x, sv]], -0.026)[0]) for x in np.linspace(-xm, xm, 14)]
        add_tube(bm_mesh, pts, rounded_rect_2d(0.005, 0.004, 0.001, seg=2), closed=False, cap=True)
    new_obj("Decklid_Mesh", bm_mesh, "Kisi_Gril", sharp_angle=45.0)

    # 3) Sculpted Longitudinal Matte-Black Louvered Grille Slats (matching 05_rear & 06_rear34_high!)
    # Placed symmetrically across |x| = 0.075 .. 0.495 (skipping central silver strake & red accent slots)
    slat_xs = [0.082, 0.132, 0.182, 0.232, 0.282, 0.332, 0.382, 0.486]
    bm_slats = bmesh.new()
    for xv in slat_xs:
        s_a = s0 + 0.026
        # Trim outer slats slightly so they fit comfortably inside the tapered rear deck width
        s_b = s1 - 0.026 if xv < 0.46 else s1 - 0.068
        prof = rounded_rect_2d(0.015, 0.020, 0.0035, seg=2)
        pts = [B(*DECK_M.X([[xv, sv]], -0.009)[0]) for sv in np.linspace(s_a, s_b, 12)]
        add_tube(bm_slats, pts, prof, closed=False, cap=True)
    new_obj("Decklid_Sirip", bm_slats, "Plastik_Aero", mirror=True, sharp_angle=42.0)

    # Central matte-black divider spine right at x=0 between the twin metallic silver strakes
    bm_ctr = bmesh.new()
    pts_c = [B(*DECK_M.X([[0.0, sv]], -0.008)[0]) for sv in np.linspace(s0 + 0.024, s1 - 0.024, 12)]
    add_tube(bm_ctr, pts_c, rounded_rect_2d(0.018, 0.018, 0.003, seg=2), closed=False, cap=True)
    new_obj("Decklid_Spine_Tengah", bm_ctr, "Plastik_Aero", sharp_angle=42.0)

    # 4) Twin Bright Metallic Central Vertical Intake Strakes (|x|=0.032, Silver_Strake — unmistakable 992 cue!)
    x_st = 0.032
    strake_rings = []
    for k, sv in enumerate(np.linspace(2.835, 3.215, 14)):
        t = k / 13.0
        h_top = 0.0065 * (0.55 + 0.45 * math.sin(t * math.pi))
        h_bot = -0.018
        hw = 0.0068
        ring = [
            tuple(DECK_M.X([[x_st - hw, sv]], h_bot)[0]),
            tuple(DECK_M.X([[x_st + hw, sv]], h_bot)[0]),
            tuple(DECK_M.X([[x_st + hw * 0.85, sv]], h_top)[0]),
            tuple(DECK_M.X([[x_st - hw * 0.85, sv]], h_top)[0]),
        ]
        strake_rings.append(ring)
    loft(
        "Decklid_Strake_Silver", strake_rings, "Silver_Strake",
        tutup=True, ujung=(True, True), cermin=True, sudut=38.0,
    )

    # 5) Twin Subtle Red Vertical Outer Deck Accent Bars (|x|=0.440, Reflektor_Merah — matching 05_rear & 06_rear34_high!)
    x_rd = 0.438
    red_rings = []
    for k, sv in enumerate(np.linspace(2.935, 3.190, 12)):
        t = k / 11.0
        h_top = 0.0045 * (0.60 + 0.40 * math.sin(t * math.pi))
        h_bot = -0.014
        hw = 0.0085
        ring = [
            tuple(DECK_M.X([[x_rd - hw, sv]], h_bot)[0]),
            tuple(DECK_M.X([[x_rd + hw, sv]], h_bot)[0]),
            tuple(DECK_M.X([[x_rd + hw * 0.82, sv]], h_top)[0]),
            tuple(DECK_M.X([[x_rd - hw * 0.82, sv]], h_top)[0]),
        ]
        red_rings.append(ring)
    loft(
        "Decklid_Aksen_Merah", red_rings, "Reflektor_Merah",
        tutup=True, ujung=(True, True), cermin=True, sudut=38.0,
    )

    # Flush Shark Blue decklid rear bridge strip between decklid rear bezel (s=3.25) and lightbar top
    s_br = np.linspace(3.245, 3.395, 8)
    x_br = np.linspace(-0.565, 0.565, 18)
    br_rings = []
    for sv in s_br:
        ring = [tuple(DECK_M.X([[xv, sv]], -0.002)[0]) for xv in x_br]
        br_rings.append(ring)
    loft("Decklid_Bibir_Belakang", br_rings, "Cat", cermin=False, sudut=52.0)


# ================================================================ ENTRY POINT
def semua():
    kap_mesin()
    spatbor_depan()
    pintu()
    bodi_samping()
    atap()
    decklid_belakang()
